"""Environment-backed settings and the shared Singapore demo clock."""

from dataclasses import dataclass
from datetime import datetime
import os
from pathlib import Path
from zoneinfo import ZoneInfo
from dotenv import load_dotenv

TZ = ZoneInfo("Asia/Singapore")
SGT = TZ
ROOT = Path(__file__).resolve().parents[1]


def db_path() -> Path:
    """Return the SQLite file shared with the pipeline."""
    return Path(get_settings().db_path)


def real_now() -> datetime:
    """Use real Singapore time for the shop even during the demo."""
    return datetime.now(TZ)


def use_fixtures() -> bool:
    """Fall back to saved responses without an API key."""
    return get_settings().fixtures or not os.getenv("OPENAI_API_KEY")

# The app can load public and secret configuration at runtime. Agent tooling
# must not inspect the file itself; only this application code reads it.
if Path(".env").is_file():
    load_dotenv(dotenv_path=Path(".env"), override=False)


@dataclass(frozen=True)
class Settings:
    """Safe application settings. Secret values are deliberately excluded."""
    db_path: str = "data/elf_union.db"
    openai_model: str | None = None
    fixtures: bool = False
    demo_now: datetime | None = None
    web_url: str = "http://127.0.0.1:8000"


def _parse_aware(value: str | None) -> datetime | None:
    """Parse an optional ISO timestamp and reject timezone-free values."""
    if not value:
        return None
    result = datetime.fromisoformat(value)
    if result.tzinfo is None or result.utcoffset() is None:
        raise ValueError("ELF_DEMO_NOW must include a timezone offset")
    return result.astimezone(TZ)


def get_settings() -> Settings:
    """Read public configuration from the environment, never returning secrets."""
    return Settings(
        db_path=os.getenv("ELF_DB_PATH", "data/elf_union.db"),
        openai_model=os.getenv("OPENAI_MODEL") or None,
        fixtures=os.getenv("ELF_FIXTURES", "0") == "1",
        demo_now=_parse_aware(os.getenv("ELF_DEMO_NOW")),
        web_url=os.getenv("WEB_URL", "http://127.0.0.1:8000"),
    )


def clock() -> datetime:
    """Return current Singapore time, or the optional fixed demo time."""
    fixed = _parse_aware(os.getenv("ELF_DEMO_NOW"))
    return fixed if fixed is not None else datetime.now(TZ)
