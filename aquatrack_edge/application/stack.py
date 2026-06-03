import logging
from multiprocessing import Process

import uvicorn

from aquatrack_edge.application.controller import run_edge_controller
from aquatrack_edge.config.settings import load_settings


logger = logging.getLogger("AquaTrack.Stack")


def _run_http_api() -> None:
    settings = load_settings()
    uvicorn.run("aquatrack_edge.adapters.http.api:app", host=settings.http.host, port=settings.http.port)


def run_edge_stack() -> None:
    api_process = Process(target=_run_http_api, name="aquatrack-edge-api")
    api_process.start()
    logger.info("AquaTrack HTTP adapter started.")

    try:
        run_edge_controller()
    finally:
        if api_process.is_alive():
            logger.info("Stopping AquaTrack HTTP adapter.")
            api_process.terminate()
            api_process.join(timeout=5)
