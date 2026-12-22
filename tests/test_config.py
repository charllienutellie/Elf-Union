"""Tests for environment-driven settings and the timezone-aware demo clock."""

from datetime import datetime
import importlib
from pathlib import Path
import pytest
from elf_union.config import TZ, clock, get_settings


def test_clock_honours_demo_environment(monkeypatch):
    """The fixed demo timestamp is read at call time and converted to Singapore."""
    monkeypatch.setenv("ELF_DEMO_NOW", "2027-01-14T16:00:00+08:00")
    assert clock() == datetime(2027, 1, 14, 16, tzinfo=TZ)
    assert clock().tzinfo is TZ
    assert get_settings().demo_now == clock()


def test_naive_demo_timestamp_is_rejected(monkeypatch):
    """A fixed timestamp without an offset is rejected instead of guessed."""
    monkeypatch.setenv("ELF_DEMO_NOW", "2027-01-14T16:00:00")
    with pytest.raises(ValueError, match="timezone offset"):
        clock()


def test_dotenv_file_is_loaded_at_runtime(tmp_path: Path, monkeypatch):
    """Application config loads a temporary dotenv file without exposing its contents."""
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("OPENAI_MODEL", raising=False)
    monkeypatch.delenv("ELF_DB_PATH", raising=False)
    (tmp_path / ".env").write_text("OPENAI_MODEL=test-model\nELF_DB_PATH=local-test.db\n", encoding="utf-8")
    from elf_union import config
    importlib.reload(config)
    assert get_settings().openai_model == "test-model"
    assert get_settings().db_path == "local-test.db"
