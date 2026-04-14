import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


@dataclass(frozen=True)
class Settings:
    bot_token: str
    db_path: Path
    admin_ids: set[int]


def _parse_admin_ids(raw: str) -> set[int]:
    if not raw.strip():
        return set()
    ids: set[int] = set()
    for part in raw.split(","):
        value = part.strip()
        if value:
            ids.add(int(value))
    return ids


def get_settings() -> Settings:
    token = os.getenv("BOT_TOKEN", "").strip()
    if not token:
        raise RuntimeError("BOT_TOKEN is required in .env")

    db_path = BASE_DIR / "database" / os.getenv("DB_FILE", "database.db")
    admin_ids = _parse_admin_ids(os.getenv("ADMIN_IDS", ""))
    return Settings(bot_token=token, db_path=db_path, admin_ids=admin_ids)
