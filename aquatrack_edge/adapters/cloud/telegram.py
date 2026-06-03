import asyncio
import logging
import threading
from typing import Coroutine

from telegram import Bot
from telegram.error import TelegramError

from aquatrack_edge.config.settings import TelegramSettings, is_placeholder_value


logger = logging.getLogger("AquaTrack.Telegram")
IMPORTANT_SEVERITIES = {"medium", "high", "critical"}


class TelegramNotifier:
    def __init__(self, settings: TelegramSettings):
        self.settings = settings

    def configured(self) -> bool:
        return (
            self.settings.enabled
            and not is_placeholder_value(self.settings.bot_token)
            and not is_placeholder_value(self.settings.primary_admin_chat_id)
        )

    def send_incident(self, incident_type: str, severity: str, message: str) -> bool:
        if severity not in IMPORTANT_SEVERITIES:
            return False

        if not self.settings.enabled:
            logger.info("Telegram alert skipped because TELEGRAM_ENABLED is false.")
            return False

        if not self.configured():
            logger.warning("Telegram alert skipped because token or chat ID is missing.")
            return False

        try:
            _run_coroutine(
                _send_message(
                    self.settings.bot_token,
                    self.settings.primary_admin_chat_id,
                    format_incident_message(incident_type, severity, message),
                    self.settings.timeout,
                ),
                self.settings.timeout,
            )
            logger.info("Telegram alert sent.")
            return True
        except TelegramError as exc:
            logger.error(f"Telegram alert failed: {exc}")
            return False
        except Exception as exc:
            logger.error(f"Telegram alert failed unexpectedly: {exc}")
            return False


def format_incident_message(incident_type: str, severity: str, message: str) -> str:
    return "\n".join([
        "AquaTrack Alert",
        f"Severity: {severity}",
        f"Type: {incident_type}",
        f"Message: {message}",
    ])


async def _send_message(bot_token: str, chat_id: str, text: str, timeout: float) -> None:
    bot = Bot(token=bot_token)
    await bot.send_message(
        chat_id=chat_id,
        text=text,
        disable_web_page_preview=True,
        connect_timeout=timeout,
        read_timeout=timeout,
        write_timeout=timeout,
        pool_timeout=timeout,
    )


def _run_coroutine(coro: Coroutine, timeout: float):
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(coro)

    result = {"error": None}

    def runner():
        try:
            asyncio.run(coro)
        except Exception as exc:
            result["error"] = exc

    thread = threading.Thread(target=runner, daemon=True)
    thread.start()
    thread.join(timeout=timeout + 5)

    if thread.is_alive():
        raise TimeoutError("Telegram send timed out")
    if result["error"]:
        raise result["error"]
