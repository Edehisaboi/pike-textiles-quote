import socket
import sys
import threading
import time
import webbrowser
from pathlib import Path

import uvicorn
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app.api import STATIC_DIR, router
from app.config import ConfigError, ConfigRepository, YamlConfigRepository


def create_app(repository: ConfigRepository) -> FastAPI:
    repository.get()  # fail at start-up if a config file is missing or wrong
    app = FastAPI(title="Pike Textiles Quote Tool")
    app.state.repository = repository
    app.include_router(router)
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

    @app.exception_handler(ConfigError)
    def config_error(request: Request, error: ConfigError):
        # A config file was edited into a bad state while the app is running.
        return JSONResponse(status_code=500, content={"detail": f"Configuration problem: {error}"})

    return app


def free_port(port: int = 8000) -> int:
    while True:
        with socket.socket() as s:
            try:
                s.bind(("localhost", port))
                return port
            except OSError:
                port += 1


def open_browser_when_ready(server: uvicorn.Server, url: str):
    while not server.started:
        time.sleep(0.1)
    webbrowser.open(url)


def main():
    # The config folder sits next to main.py or PikeQuote.exe, so prices stay editable.
    config_dir = Path(sys.argv[0]).resolve().parent / "config"
    try:
        app = create_app(YamlConfigRepository(config_dir))
    except ConfigError as e:
        input(f"Configuration problem:\n{e}\n\nPress Enter to close.")
        return

    port = free_port()
    url = f"http://localhost:{port}"
    print(f"Pike Quote is running at {url}. Close this window to stop it.")
    server = uvicorn.Server(uvicorn.Config(app, host="localhost", port=port, log_level="warning"))
    threading.Thread(target=open_browser_when_ready, args=(server, url), daemon=True).start()
    server.run()


if __name__ == "__main__":
    main()
