import logging
from multiprocessing import Process

import uvicorn

from aquatrack_edge.adapters.cloud.telegram_commands import run_telegram_command_bot
from aquatrack_edge.config.settings import load_settings
from aquatrack_edge.infrastructure.composition.edge_stack import build_edge_controller
from aquatrack_edge.infrastructure.runtime.edge_controller import configure_logging


logger = logging.getLogger("AquaTrack.Stack")


def _run_http_api() -> None:
    configure_logging()
    settings = load_settings()
    uvicorn.run("aquatrack_edge.adapters.http.api:app", host=settings.http.host, port=settings.http.port)


def _run_telegram_commands() -> None:
    configure_logging()
    run_telegram_command_bot()


def run_edge_stack() -> None:
    configure_logging()
    api_process = Process(target=_run_http_api, name="aquatrack-edge-api")
    telegram_process = Process(target=_run_telegram_commands, name="aquatrack-telegram-commands")
    api_process.start()
    logger.info("AquaTrack HTTP adapter started.")
    telegram_process.start()
    logger.info("AquaTrack Telegram command adapter started.")

    try:
        build_edge_controller(load_settings()).run()
    finally:
        if api_process.is_alive():
            logger.info("Stopping AquaTrack HTTP adapter.")
            api_process.terminate()
            api_process.join(timeout=5)
        if telegram_process.is_alive():
            logger.info("Stopping AquaTrack Telegram command adapter.")
            telegram_process.terminate()
            telegram_process.join(timeout=5)
