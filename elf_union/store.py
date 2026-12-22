"""SQLite boundary shared by the Workshop, invite pipeline and bot."""

import json
import sqlite3
from pathlib import Path
from collections.abc import Iterator
from contextlib import closing, contextmanager
from dataclasses import asdict
from datetime import datetime, time

from . import config, game, texts
from .models import Commitment, UserSettings

SCHEMA = """
CREATE TABLE IF NOT EXISTS users(user_id TEXT PRIMARY KEY, settings_json TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS calendar(user_id TEXT PRIMARY KEY, ical_url TEXT);
CREATE TABLE IF NOT EXISTS commitments(
 user_id TEXT, id TEXT, category TEXT, start TEXT, end TEXT, location_type TEXT,
 all_day INTEGER, status TEXT, source TEXT, title TEXT, PRIMARY KEY(user_id,id));
CREATE TABLE IF NOT EXISTS profile(
 user_id TEXT PRIMARY KEY, animal TEXT, coins INTEGER CHECK(coins>=0), xp INTEGER,
 streak INTEGER, equipped TEXT, owned TEXT, badges TEXT, scarf_colour TEXT);
CREATE TABLE IF NOT EXISTS awards(
 user_id TEXT, reason TEXT, key TEXT, coins INTEGER, xp INTEGER, created_at TEXT,
 PRIMARY KEY(user_id,reason,key));
"""


@contextmanager
def _db(write: bool = False, path: str | Path | None = None) -> Iterator[sqlite3.Connection]:
    """Open the configured database. Serialize changes before reading balances."""
    path = Path(path) if path else config.db_path()
    path.parent.mkdir(exist_ok=True, parents=True)
    with closing(sqlite3.connect(path)) as db, db:
        db.row_factory = sqlite3.Row
        db.executescript(SCHEMA)
        if "title" not in {row[1] for row in db.execute("PRAGMA table_info(commitments)")}:
            db.execute("ALTER TABLE commitments ADD COLUMN title TEXT DEFAULT ''")
        if write:
            db.execute("BEGIN IMMEDIATE")
        yield db


def init_db(path: str | Path | None = None) -> None:
    """Create or upgrade the original foundation database."""
    with _db(path=path):
        pass


def get_settings(user_id: str, path: str | Path | None = None) -> UserSettings:
    """Retrieve a user's settings or the default sleep preferences."""
    with _db(path=path) as db:
        row = db.execute("SELECT settings_json FROM users WHERE user_id=?", (user_id,)).fetchone()
    if not row or not row[0]:
        return UserSettings()
    values = json.loads(row[0])
    for key in ("wake_free_day", "usual_bedtime"):
        values[key] = time.fromisoformat(values[key])
    return UserSettings(**values)


def save_settings(user_id: str, settings: UserSettings, path: str | Path | None = None) -> None:
    """Save preferences without touching the private feed."""
    with _db(True, path) as db:
        db.execute("""INSERT INTO users(user_id,settings_json) VALUES(?,?)
                   ON CONFLICT(user_id) DO UPDATE SET settings_json=excluded.settings_json""",
                   (user_id, json.dumps(asdict(settings), default=str)))


def _events(db: sqlite3.Connection, user: str) -> list[Commitment]:
    """Read structured events in calendar order."""
    rows = db.execute("SELECT * FROM commitments WHERE user_id=? ORDER BY start,id", (user,))
    result = []
    for row in rows:
        values = dict(row)
        del values["user_id"]
        for key in ("start", "end"):
            values[key] = datetime.fromisoformat(values[key]).astimezone(config.SGT)
        values["all_day"] = bool(values["all_day"])
        result.append(Commitment(**values))
    return result


def list_commitments(user_id: str, path: str | Path | None = None) -> list[Commitment]:
    """Return this user's calendar including each event's origin."""
    with _db(path=path) as db:
        return _events(db, user_id)


def _insert(db: sqlite3.Connection, user: str, event: Commitment) -> None:
    """RULE 6: Store only the approved fields, never an invite or AI response."""
    db.execute("INSERT OR REPLACE INTO commitments(user_id,id,category,start,end,location_type,all_day,status,source,title) VALUES(?,?,?,?,?,?,?,?,?,?)",
               (user, event.id, event.category, event.start.isoformat(), event.end.isoformat(),
                event.location_type, event.all_day, event.status, event.source, event.title[:60]))


def add_commitment(user_id: str, event: Commitment, path: str | Path | None = None) -> None:
    """Add one structured event for the bot or app."""
    with _db(True, path) as db:
        _insert(db, user_id, event)


def import_events(user_id: str, events: list[Commitment], url: str | None = None) -> int:
    """Deduplicate a parsed feed against the week and itself, returning added count."""
    with _db(True) as db:
        existing = _events(db, user_id)
        count = 0
        for event in events:
            label = (event.title or event.category).casefold()
            if any((old.title or old.category).casefold() == label
                   and abs((old.start - event.start).total_seconds()) <= 300 for old in existing):
                continue
            _insert(db, user_id, event)
            existing.append(event)
            count += 1
        if url:
            db.execute("""INSERT INTO calendar(user_id,ical_url) VALUES(?,?)
                       ON CONFLICT(user_id) DO UPDATE SET ical_url=excluded.ical_url""", (user_id, url))
        return count


def calendar_connected(user_id: str) -> bool:
    """RULE 9: Return only connection status, never the saved URL."""
    with _db() as db:
        return bool(db.execute("SELECT 1 FROM calendar WHERE user_id=? AND ical_url IS NOT NULL",
                               (user_id,)).fetchone())


def _profile(db: sqlite3.Connection, user: str) -> game.Profile:
    """Read the player within a transaction, defaulting to the companion picker."""
    row = db.execute("SELECT * FROM profile WHERE user_id=?", (user,)).fetchone()
    if not row:
        return game.Profile()
    return game.Profile(row["animal"], row["coins"], row["xp"], row["streak"],
                        json.loads(row["equipped"]), json.loads(row["owned"]), json.loads(row["badges"]), row["scarf_colour"])


def get_profile(user_id: str) -> game.Profile:
    """Read profile without awarding points."""
    with _db() as db:
        return _profile(db, user_id)


def _save(db: sqlite3.Connection, user: str, p: game.Profile) -> None:
    """Persist the result of a game action."""
    db.execute("INSERT OR REPLACE INTO profile VALUES(?,?,?,?,?,?,?,?,?)",
               (user, p.companion, p.coins, p.xp, p.streak, json.dumps(p.equipped),
                json.dumps(p.owned), json.dumps(p.badges), p.scarf_colour))


def shop(user_id: str, action: str, item: str, colour: str | None = None) -> game.Result:
    """Buy or equip atomically, checking sale dates against the real clock."""
    with _db(True) as db:
        profile = _profile(db, user_id)
        if action == "animal":
            chosen = game.choose_companion(profile, item, colour or profile.scarf_colour)
            result = game.Result(chosen)
        else:
            result = game.shop_action(profile, action, item, config.real_now())
        _save(db, user_id, result.profile)
        return result


def _award(db: sqlite3.Connection, user: str, reason: str, key: str) -> game.Result:
    """Credit a reason once per stable event or date key."""
    profile = _profile(db, user)
    result = game.reward(profile, reason)
    inserted = db.execute("INSERT OR IGNORE INTO awards VALUES(?,?,?,?,?,?)",
                          (user, reason, key, result.earned, result.earned, config.real_now().isoformat()))
    if not inserted.rowcount:
        return game.Result(profile)
    _save(db, user, result.profile)
    return result


def award(user_id: str, reason: str, key: str) -> game.Result:
    """Apply a daily check or answer award exactly once."""
    with _db(True) as db:
        return _award(db, user_id, reason, key)


def commit_choice(user_id: str, expected: list[Commitment], event: Commitment,
                  reason: str, key: str) -> game.Result:
    """Save an acceptance or move with its award only if the week still matches."""
    with _db(True) as db:
        if _events(db, user_id) != expected:
            raise ValueError(texts.STALE)
        if reason == "fix":
            db.execute("DELETE FROM commitments WHERE user_id=? AND id=?", (user_id, event.id))
        elif any(old.id == event.id for old in expected):
            raise ValueError(texts.STALE)
        _insert(db, user_id, event)
        return _award(db, user_id, reason, key)


def _seed(db: sqlite3.Connection, user: str) -> None:
    """Reload the demo week without duplicating events."""
    db.execute("DELETE FROM commitments WHERE user_id=?", (user,))
    for row in json.loads((config.ROOT / "data/seed_week.json").read_text())["commitments"]:
        for key in ("start", "end"):
            row[key] = datetime.fromisoformat(row[key]).astimezone(config.SGT)
        row["source"] = "seed"
        _insert(db, user, Commitment(**row))


def load_seed_week(user_id: str, path: str | Path | None = None) -> None:
    """Load the example week for the chosen user."""
    with _db(True, path) as db:
        _seed(db, user_id)


def reset_user(user_id: str, path: str | Path | None = None) -> None:
    """Clear the user's calendar and restore the starting profile and settings."""
    with _db(True, path) as db:
        for table in ("users", "profile", "commitments", "awards", "calendar"):
            db.execute(f"DELETE FROM {table} WHERE user_id=?", (user_id,))
        _save(db, user_id, game.demo_profile())


def reset_demo(user_id: str) -> None:
    """Reset the game and reload seed events for the demo."""
    with _db(True) as db:
        for table in ("users", "awards", "calendar"):
            db.execute(f"DELETE FROM {table} WHERE user_id=?", (user_id,))
        _save(db, user_id, game.demo_profile())
        _seed(db, user_id)
