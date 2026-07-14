from __future__ import annotations

import os
import sys
import threading


def _ensure_stdio() -> None:
    """Windowed PyInstaller builds leave stdout/stderr as None; uvicorn logging needs streams."""
    if sys.stdout is None:
        sys.stdout = open(os.devnull, "w", encoding="utf-8")
    if sys.stderr is None:
        sys.stderr = open(os.devnull, "w", encoding="utf-8")


_ensure_stdio()

import uvicorn

from app.config import HOST, PORT
from app.gui import AppGUI
from app.server import create_app
from app.storage import Storage

# Avoid uvicorn ColourizedFormatter (calls isatty) in frozen windowed apps.
_UVICORN_LOG_CONFIG = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "default": {"format": "%(levelname)s: %(message)s"},
        "access": {"format": "%(levelname)s: %(message)s"},
    },
    "handlers": {
        "default": {
            "formatter": "default",
            "class": "logging.NullHandler",
        },
        "access": {
            "formatter": "access",
            "class": "logging.NullHandler",
        },
    },
    "loggers": {
        "uvicorn": {"handlers": ["default"], "level": "WARNING", "propagate": False},
        "uvicorn.error": {"handlers": ["default"], "level": "WARNING", "propagate": False},
        "uvicorn.access": {"handlers": ["access"], "level": "WARNING", "propagate": False},
    },
}


def main() -> None:
    from app.injector import Injector

    storage = Storage()
    injector = Injector()

    gui = AppGUI(port=PORT, storage=storage)

    def on_history(item, notice):
        gui.append_history(item, notice)

    def on_clients(count: int):
        gui.set_client_count(count)

    app = create_app(storage, injector, on_history=on_history, on_clients=on_clients)
    config = uvicorn.Config(
        app,
        host=HOST,
        port=PORT,
        log_config=_UVICORN_LOG_CONFIG,
        access_log=False,
    )
    server = uvicorn.Server(config)

    def run_server() -> None:
        server.run()

    thread = threading.Thread(target=run_server, daemon=True)
    thread.start()

    def on_close() -> None:
        server.should_exit = True

    gui._on_close = on_close
    gui.mainloop()


if __name__ == "__main__":
    main()
