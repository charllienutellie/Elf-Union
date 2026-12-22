"""Shared fixtures for engine, configuration, and SQLite foundation tests."""

from datetime import datetime
import json
from pathlib import Path
import shutil
import uuid
import pytest
from elf_union.config import TZ
from elf_union.models import Commitment, UserSettings

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def settings() -> UserSettings:
    """Return the documented demo sleep preferences."""
    return UserSettings()


@pytest.fixture
def seed_commitments() -> list[Commitment]:
    """Load the structured demo commitments with their stable identifiers."""
    data = json.loads((ROOT / "data" / "seed_week.json").read_text(encoding="utf-8"))
    return [Commitment(item["id"], item["category"], datetime.fromisoformat(item["start"]), datetime.fromisoformat(item["end"]),
                       item["location_type"], item.get("all_day", False), item.get("status", "accepted"), "seed")
            for item in data["commitments"]]


@pytest.fixture
def demo_now() -> datetime:
    """Return the fixed demo clock in Asia/Singapore."""
    return datetime(2027, 1, 14, 16, 0, tzinfo=TZ)


@pytest.fixture
def db_path() -> Path:
    """Return an isolated SQLite filename inside the writable project tree."""
    folder = ROOT / ".pytest-tmp" / uuid.uuid4().hex
    folder.mkdir(parents=True)
    yield folder / "elf-test.db"
    shutil.rmtree(folder, ignore_errors=True)


@pytest.fixture(autouse=True)
def offline_test_environment(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """Keep every test on fixtures and an isolated temporary database."""
    monkeypatch.setenv("ELF_FIXTURES", "1")
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("TELEGRAM_BOT_TOKEN", raising=False)
    monkeypatch.setenv("ELF_DB_PATH", str(tmp_path / "test.db"))
