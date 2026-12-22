"""SQLite persistence for settings and structured commitments; no raw text is stored."""

from contextlib import closing
from datetime import datetime, time
import json
from pathlib import Path
import sqlite3
from .models import Commitment, UserSettings


def _connect(path: str | Path) -> sqlite3.Connection:
    """Open a row-aware SQLite connection and ensure its parent directory exists."""
    db_path = Path(path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(db_path)
    connection.row_factory = sqlite3.Row
    return connection


def init_db(path: str | Path = "data/elf_union.db") -> None:
    """Create the minimal users and commitments tables when absent."""
    with closing(_connect(path)) as connection:
        connection.executescript("""
            CREATE TABLE IF NOT EXISTS users (user_id TEXT PRIMARY KEY, settings_json TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS commitments (
                id TEXT PRIMARY KEY, user_id TEXT NOT NULL, category TEXT NOT NULL,
                start TEXT NOT NULL, end TEXT NOT NULL, location_type TEXT NOT NULL,
                all_day INTEGER NOT NULL, status TEXT NOT NULL, source TEXT NOT NULL
            );
        """)
        connection.commit()


def get_settings(user_id: str, path: str | Path = "data/elf_union.db") -> UserSettings:
    """Load a user's settings or return the documented defaults."""
    init_db(path)
    with closing(_connect(path)) as connection:
        row = connection.execute("SELECT settings_json FROM users WHERE user_id=?", (user_id,)).fetchone()
    if row is None:
        return UserSettings()
    values = json.loads(row["settings_json"])
    values["wake_free_day"] = time.fromisoformat(values["wake_free_day"])
    values["usual_bedtime"] = time.fromisoformat(values["usual_bedtime"])
    return UserSettings(**values)


def save_settings(user_id: str, settings: UserSettings, path: str | Path = "data/elf_union.db") -> None:
    """Persist the structured settings as JSON, replacing any previous row."""
    init_db(path)
    values = {**settings.__dict__, "wake_free_day": settings.wake_free_day.isoformat(), "usual_bedtime": settings.usual_bedtime.isoformat()}
    with closing(_connect(path)) as connection:
        connection.execute("INSERT OR REPLACE INTO users VALUES (?, ?)", (user_id, json.dumps(values)))
        connection.commit()


def list_commitments(user_id: str, path: str | Path = "data/elf_union.db") -> list[Commitment]:
    """Return a user's commitments in chronological order."""
    init_db(path)
    with closing(_connect(path)) as connection:
        rows = connection.execute("SELECT * FROM commitments WHERE user_id=? ORDER BY start", (user_id,)).fetchall()
    return [Commitment(row["id"], row["category"], datetime.fromisoformat(row["start"]), datetime.fromisoformat(row["end"]),
                       row["location_type"], bool(row["all_day"]), row["status"], row["source"]) for row in rows]


def add_commitment(user_id: str, commitment: Commitment, path: str | Path = "data/elf_union.db") -> None:
    """Insert or replace a structured commitment for one user."""
    init_db(path)
    with closing(_connect(path)) as connection:
        connection.execute("INSERT OR REPLACE INTO commitments VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                           (commitment.id, user_id, commitment.category, commitment.start.isoformat(), commitment.end.isoformat(),
                            commitment.location_type, int(commitment.all_day), commitment.status, commitment.source))
        connection.commit()


def load_seed_week(user_id: str, path: str | Path = "data/elf_union.db", seed_path: str | Path = "data/seed_week.json") -> None:
    """Replace a user's commitments with the repository's structured demo week."""
    init_db(path)
    payload = json.loads(Path(seed_path).read_text(encoding="utf-8"))
    settings_data = payload["settings"]
    save_settings(user_id, UserSettings(floor_minutes=settings_data["floor_minutes"], commute_minutes=settings_data["commute_minutes"],
                                        wake_free_day=time.fromisoformat(settings_data["wake_free_day"])), path)
    with closing(_connect(path)) as connection:
        connection.execute("DELETE FROM commitments WHERE user_id=?", (user_id,))
        for item in payload["commitments"]:
            event = Commitment(item["id"], item["category"], datetime.fromisoformat(item["start"]), datetime.fromisoformat(item["end"]),
                               item["location_type"], item.get("all_day", False), item.get("status", "accepted"), "seed")
            connection.execute("INSERT INTO commitments VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                               (event.id, user_id, event.category, event.start.isoformat(), event.end.isoformat(), event.location_type,
                                int(event.all_day), event.status, "seed"))
        connection.commit()


def reset_user(user_id: str, path: str | Path = "data/elf_union.db") -> None:
    """Delete one user's settings and commitments while preserving other users."""
    init_db(path)
    with closing(_connect(path)) as connection:
        connection.execute("DELETE FROM commitments WHERE user_id=?", (user_id,))
        connection.execute("DELETE FROM users WHERE user_id=?", (user_id,))
        connection.commit()
