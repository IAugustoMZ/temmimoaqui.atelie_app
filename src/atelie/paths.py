"""Onde ficam o banco local e as preferências. Nunca dentro do repositório."""
import os
from pathlib import Path

APP_DIR = "tem-mimo-aqui"


def _xdg(var: str, default: str) -> Path:
    base = os.environ.get(var)
    return Path(base) if base else Path.home() / default


def db_path() -> Path:
    custom = os.environ.get("ATELIE_DB_PATH")
    return Path(custom).expanduser() if custom else _xdg("XDG_DATA_HOME", ".local/share") / APP_DIR / "atelie.db"


def config_dir() -> Path:
    custom = os.environ.get("ATELIE_CONFIG_DIR")
    return Path(custom).expanduser() if custom else _xdg("XDG_CONFIG_HOME", ".config") / APP_DIR
