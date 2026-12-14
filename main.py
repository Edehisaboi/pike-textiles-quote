import sys
import webbrowser
from pathlib import Path

import uvicorn
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.api import STATIC_DIR, router
from app.config import ConfigError, ConfigRepository, YamlConfigRepository


def create_app(repository: ConfigRepository) -> FastAPI:
    repository.get()  # fail at start-up if a config file is missing or wrong
    app = FastAPI(title="Pike Textiles Quote Tool")
    app.state.repository = repository
    app.include_router(router)
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
    return app


def main():
    # The config folder sits next to main.py or PikeQuote.exe, so prices stay editable.
    config_dir = Path(sys.argv[0]).resolve().parent / "config"
    try:
        app = create_app(YamlConfigRepository(config_dir))
    except ConfigError as e:
        input(f"Configuration problem:\n{e}\n\nPress Enter to close.")
        return

    webbrowser.open("http://localhost:8000")
    uvicorn.run(app, host="localhost", port=8000)


if __name__ == "__main__":
    main()
