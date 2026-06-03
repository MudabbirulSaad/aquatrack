import logging
from time import monotonic

from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes, MessageHandler, filters

from aquatrack_edge.adapters.cloud.telegram_formatter import (
    format_assistant_message,
    format_command_failure,
    format_remote_command_result,
)
from aquatrack_edge.config.settings import TelegramSettings, load_settings, is_placeholder_value
from aquatrack_edge.infrastructure.composition.applications import (
    build_assistant_application,
    build_remote_control_application,
)
from aquatrack_edge.infrastructure.composition.db import build_persistence


logger = logging.getLogger("AquaTrack.TelegramCommands")
COMMANDS = [
    "help",
    "status",
    "settings",
    "incidents",
    "history",
    "manual",
    "auto",
    "led_on",
    "led_off",
    "buzzer_on",
    "buzzer_off",
    "set_temp",
    "set_water",
    "approve",
    "pin",
]


class TelegramCommandBot:
    def __init__(self, settings: TelegramSettings):
        self.settings = settings
        self.runtime_settings = None
        self.persistence = None
        self.remote_control = None
        self.assistant = None

    def configured(self) -> bool:
        return self.settings.enabled and not is_placeholder_value(self.settings.bot_token)

    def run(self) -> None:
        if not self.settings.enabled:
            logger.info("Telegram command listener disabled by configuration.")
            return
        if is_placeholder_value(self.settings.bot_token):
            logger.warning("Telegram command listener skipped because bot token is missing.")
            return
        if is_placeholder_value(self.settings.primary_admin_chat_id):
            logger.warning("Telegram command listener has no primary admin configured.")

        self.runtime_settings = load_settings()
        self.persistence = build_persistence(self.runtime_settings.database, owner="telegram-command-bot")
        self.remote_control = build_remote_control_application(self.persistence, self.runtime_settings)
        self.assistant = build_assistant_application(self.persistence, self.runtime_settings)

        try:
            application = Application.builder().token(self.settings.bot_token).build()
            for command in COMMANDS:
                application.add_handler(CommandHandler(command, self._handle_command))
            application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, self._handle_assistant_message))

            logger.info("Telegram command listener started.")
            application.run_polling(
                allowed_updates=Update.ALL_TYPES,
                close_loop=False,
            )
        finally:
            self.close()

    def close(self) -> None:
        if self.persistence:
            self.persistence.close()
        self.persistence = None
        self.remote_control = None
        self.assistant = None

    async def _handle_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        if update.effective_chat is None or update.message is None:
            return

        chat_id = str(update.effective_chat.id)
        text = update.message.text or ""
        try:
            self.persistence.ensure_connected()
            result = self.remote_control.handle(chat_id, text)
            result_text = format_remote_command_result(result)
        except Exception as exc:
            logger.error(f"Telegram command failed: {exc}")
            result_text = format_command_failure()

        await update.message.reply_text(
            result_text,
            parse_mode="MarkdownV2",
            disable_web_page_preview=True,
        )

    async def _handle_assistant_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        if update.effective_chat is None or update.message is None:
            return

        chat_id = str(update.effective_chat.id)
        text = update.message.text or ""
        reply_message = None
        try:
            self.persistence.ensure_connected()
            reply_message = await update.message.reply_text(
                format_assistant_message("Thinking..."),
                parse_mode="MarkdownV2",
                disable_web_page_preview=True,
            )
            reasoning: list[str] = []
            body = "Thinking..."
            last_edit = 0.0

            async def edit_progress(force: bool = False) -> None:
                nonlocal last_edit
                now = monotonic()
                if not force and now - last_edit < 1.2:
                    return
                last_edit = now
                await reply_message.edit_text(
                    format_assistant_message(_render_assistant_stream_message(reasoning, body)),
                    parse_mode="MarkdownV2",
                    disable_web_page_preview=True,
                )

            for event in self.assistant.stream_telegram_message(chat_id, text):
                if event.kind == "reasoning":
                    reasoning.append(event.message)
                elif event.kind == "delta":
                    body = f"{body if body != 'Thinking...' else ''}{event.message}"
                elif event.kind in {"confirmation", "final", "error"}:
                    body = event.message
                await edit_progress()

            await edit_progress(force=True)
        except Exception as exc:
            logger.error(f"Telegram assistant failed: {exc}")
            result_text = format_command_failure()
            if reply_message:
                await reply_message.edit_text(
                    result_text,
                    parse_mode="MarkdownV2",
                    disable_web_page_preview=True,
                )
            else:
                await update.message.reply_text(
                    result_text,
                    parse_mode="MarkdownV2",
                    disable_web_page_preview=True,
                )


def run_telegram_command_bot() -> None:
    settings = load_settings()
    TelegramCommandBot(settings.telegram).run()


def _render_assistant_stream_message(reasoning: list[str], body: str) -> str:
    if not reasoning:
        return body
    lines = ["Reasoning trace"]
    lines.extend(f"- {item}" for item in reasoning)
    lines.append("")
    lines.append(body)
    return "\n".join(lines)
