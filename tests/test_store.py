"""Tests for seed loading, settings persistence, and private structured storage."""

import sqlite3
from elf_union.models import UserSettings
from elf_union.store import get_settings, init_db, list_commitments, load_seed_week, reset_user, save_settings


def test_seed_reset_and_settings_round_trip(db_path):
    """Seed loading inserts 13 events and reset removes user data."""
    load_seed_week("demo", db_path)
    assert len(list_commitments("demo", db_path)) == 13
    changed = UserSettings(floor_minutes=480, commute_minutes=30)
    save_settings("demo", changed, db_path)
    assert get_settings("demo", db_path) == changed
    reset_user("demo", db_path)
    assert list_commitments("demo", db_path) == []
    assert get_settings("demo", db_path) == UserSettings()


def test_schema_has_no_raw_text_column(db_path):
    """The persisted schema contains only structured user and event fields."""
    init_db(db_path)
    with sqlite3.connect(db_path) as connection:
        tables = [row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type='table'")]
        columns = {table: [row[1] for row in connection.execute(f"PRAGMA table_info({table})")] for table in tables}
    assert set(columns) == {"users", "commitments", "profile", "awards", "calendar"}
    assert not any("text" in column.lower() or "message" in column.lower() for values in columns.values() for column in values)
