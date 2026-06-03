import logging

from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes

from aquatrack_edge.adapters.db.mysql_repository import MySqlRepository
from aquatrack_edge.application.remote_control import RemoteControlApplication
from aquatrack_edge.config.settings import TelegramSettings, load_settings, is_placeholder_value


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

        application = Application.builder().token(self.settings.bot_token).build()
        for command in COMMANDS:
            application.add_handler(CommandHandler(command, self._handle_command))

        logger.info("Telegram command listener started.")
        application.run_polling(
            allowed_updates=Update.ALL_TYPES,
            close_loop=False,
        )

    async def _handle_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        if update.effective_chat is None or update.message is None:
            return

        chat_id = str(update.effective_chat.id)
        text = update.message.text or ""
        remote_control = None
        try:
            settings = load_settings()
            repository = MySqlRepository(settings.database).connect()
            remote_control = RemoteControlApplication(repository, settings.telegram)
            result = remote_control.handle(chat_id, text)
        except Exception as exc:
            logger.error(f"Telegram command failed: {exc}")
            result_text = "*AquaTrack command failed*\nCheck the edge logs\\."
        else:
            result_text = result.text
        finally:
            if remote_control:
                remote_control.close()

        await update.message.reply_text(
            result_text,
            parse_mode="MarkdownV2",
            disable_web_page_preview=True,
        )


def run_telegram_command_bot() -> None:
    settings = load_settings()
    TelegramCommandBot(settings.telegram).run()
