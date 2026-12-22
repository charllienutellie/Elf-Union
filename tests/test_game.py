"""Verify Workshop rewards and shop rules separately from the web API."""

from dataclasses import asdict, replace
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

from elf_union import engine, game, store
from elf_union.models import Commitment, UserSettings

SG = ZoneInfo("Asia/Singapore")
CHRISTMAS = datetime(2026, 12, 25, tzinfo=SG)
JANUARY = datetime(2027, 1, 1, tzinfo=SG)


@pytest.mark.parametrize("xp, level", [(0, 1), (29, 1), (30, 2), (79, 2), (80, 3), (149, 3), (150, 4)])
def test_level_thresholds(xp: int, level: int) -> None:
    """Level increases on the exact XP threshold, never one point early."""
    assert game.level(xp) == level


@pytest.mark.parametrize("reason, amount", [
    ("better_time", 10), ("fits", 5), ("fix", 5), ("answer", 3),
    ("nice", 8), ("decline", 0), ("keep", 0),
])
def test_rewards(reason: str, amount: int) -> None:
    """Only successful actions earn coins and XP in equal amounts."""
    profile = game.demo_profile()
    result = game.reward(profile, reason)
    assert (result.profile.coins, result.profile.xp) == (110 + amount, 70 + amount)
    assert result.level_up == (amount == 10)
    assert profile.coins == 110


def test_demo_purchase() -> None:
    """The first strike averted pays exactly enough for the holiday animal."""
    demo = game.demo_profile()
    assert asdict(demo) == {**game.CATALOG["demo_profile"], "badges": []}
    earned = game.reward(demo, "better_time")
    assert earned.badge == "first-strike-averted"
    assert game.reward(earned.profile, "better_time").badge is None
    assert game.reward(demo, "nice").badge == "nice-list"
    bought = game.shop_action(earned.profile, "buy", "reindeer", CHRISTMAS)
    assert bought.profile.coins == 0
    assert bought.profile.xp == 80
    assert bought.badge == "big-spender"
    assert bought.profile.companion == "otter"
    assert game.shop_action(bought.profile, "equip", "reindeer", JANUARY).profile.companion == "reindeer"
    with pytest.raises(ValueError, match="^already_owned$"):
        game.shop_action(bought.profile, "buy", "reindeer", CHRISTMAS)


def test_persistent_rewards_and_reset(db_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Repeating one acceptance or purchase must not pay or charge twice."""
    monkeypatch.setenv("ELF_DB_PATH", str(db_path))
    monkeypatch.setattr("elf_union.config.real_now", lambda: CHRISTMAS)
    store.reset_demo("demo")
    assert store.award("demo", "better_time", "a").earned == 10
    assert store.award("demo", "better_time", "a").earned == 0
    store.shop("demo", "buy", "reindeer")
    with pytest.raises(ValueError, match="^already_owned$"):
        store.shop("demo", "buy", "reindeer")
    assert store.get_profile("demo").coins == 0
    store.reset_demo("demo")
    assert asdict(store.get_profile("demo")) == {**game.CATALOG["demo_profile"], "badges": []}


def test_picker_validates_companion_and_colour() -> None:
    """The first-run picker cannot equip an unowned animal or an unknown colour."""
    profile = game.Profile()
    for companion, colour in [("reindeer", "navy"), ("starter-scarf", "green"), ("otter", "blue")]:
        with pytest.raises(ValueError):
            game.choose_companion(profile, companion, colour)


@pytest.mark.parametrize(("action", "value", "code"), [
    ("buy", "reindeer", "not_enough_coins"),
    ("buy", "golden-bell", "level_too_low"),
    ("buy", "dragon", "not_available"),
    ("claim", "dragon", "not_available"),
    ("claim", "beanie", "not_available"),
    ("buy", "unknown", "not_available"),
    ("equip", "reindeer", "not_owned"),
    ("unequip", "companion", "slot_required"),
    ("unequip", "background", "slot_required"),
    ("unequip", "unknown", "bad_request"),
    ("unknown", "reindeer", "bad_request"),
])
def test_catalog_constraints(action: str, value: str, code: str) -> None:
    """All blocked actions raise a stable error and leave the profile intact."""
    profile = game.demo_profile()
    with pytest.raises(ValueError, match=f"^{code}$"):
        game.shop_action(profile, action, value, CHRISTMAS)
    assert profile == game.demo_profile()


def test_free_claim() -> None:
    """A seasonal free item needs a claim and never earns a spending badge."""
    profile = game.Profile()
    shop = game.shop_view(profile, game.CATALOG, CHRISTMAS)
    items = {item["id"]: item for item in shop["items"]}
    assert items["winter-workshop"]["state"] == "claimable"
    result = game.shop_action(profile, "claim", "winter-workshop", CHRISTMAS)
    assert result.profile.coins == 0 and result.badge is None
    assert "winter-workshop" in result.profile.owned
    assert result.profile.equipped["background"] == "cosy-room"
    with pytest.raises(ValueError, match="^already_owned$"):
        game.shop_action(result.profile, "claim", "winter-workshop", CHRISTMAS)


def test_shop_states_and_art() -> None:
    """Check the sale countdown, every demo state and the expected artwork."""
    profile = game.choose_companion(game.demo_profile(), "otter", "navy")
    assert profile.companion == profile.equipped["companion"] == "otter"
    shop = game.shop_view(profile, game.CATALOG, CHRISTMAS.replace(day=22))
    seasons = {s["id"]: s for s in shop["seasons"]}
    assert seasons["christmas-2026"]["days_left"] == 9
    assert seasons["christmas-2026"]["status"] == "active"
    assert seasons["lny-2027"]["status"] == "coming_soon"
    items = {item["id"]: item for item in shop["items"]}
    assert items["santa-hat"]["state"] == "equipped"
    assert items["otter"]["state"] == "equipped"
    assert items["penguin"]["state"] == "buyable"
    assert items["hoodie"]["state"] == "buyable"
    assert items["reindeer"]["state"] == "need_coins"
    assert items["reindeer"]["coins_needed"] == 10
    assert items["golden-bell"]["state"] == "locked_level"
    assert items["dragon"]["state"] == "coming_soon"
    assert items["dragon"]["art"] is None
    assert items["reindeer"]["art"] == {"still": "/static/assets/companions/reindeer/cosy.png"}
    assert items["starter-scarf"]["art"] == {"still": "/static/assets/outfits/starter-scarf-navy/otter.png"}
    assert items["cosy-room"]["art"] == {"still": "/static/assets/backgrounds/cosy-room.jpg"}


def test_season_window() -> None:
    """Respect the exact last minute and retain already-owned seasonal items."""
    rich = game.reward(game.demo_profile(), "better_time").profile
    last = datetime(2026, 12, 31, 23, 59, tzinfo=SG)
    assert game.shop_action(rich, "buy", "reindeer", last).profile.coins == 0
    for now in [JANUARY, CHRISTMAS.replace(month=11)]:
        with pytest.raises(ValueError, match="^not_available$"):
            game.shop_action(rich, "buy", "reindeer", now)
    shop = game.shop_view(rich, game.CATALOG, JANUARY)
    items = {item["id"]: item for item in shop["items"]}
    assert "reindeer" not in items
    assert items["santa-hat"]["state"] == "equipped"
    assert items["hoodie"]["state"] == "buyable"


def test_equip_replaces_only_matching_slot() -> None:
    """A bell replaces a scarf without hiding the hat or discarding the scarf."""
    rich = game.reward(game.demo_profile(), "better_time").profile
    scarf = game.shop_action(rich, "equip", "starter-scarf", CHRISTMAS).profile
    bought = game.shop_action(scarf, "buy", "golden-bell", CHRISTMAS)
    dressed = game.shop_action(bought.profile, "equip", "golden-bell", CHRISTMAS).profile
    assert dressed.equipped == {**rich.equipped, "neck": "golden-bell"}
    assert "starter-scarf" in dressed.owned and dressed.coins == 60
    hoodie = game.shop_action(dressed, "buy", "hoodie", CHRISTMAS).profile
    full = game.shop_action(hoodie, "equip", "hoodie", CHRISTMAS)
    assert full.badge == "dressed-up"
    bare = game.shop_action(full.profile, "unequip", "neck", CHRISTMAS).profile
    assert bare.equipped["neck"] is None
    assert game.shop_action(bare, "equip", "golden-bell", CHRISTMAS).badge is None


def test_moods() -> None:
    """Mood mirrors the engine verdict."""
    assert [game.mood(state) for state in ("fine", "tight", "strike", "already_short")] == [
        "cosy", "yawning", "grumpy", "grumpy",
    ]


def test_daily_scores(seed_commitments: list[Commitment]) -> None:
    """The seed Friday loses only work and dinner points. Thursday is Nice."""
    events = seed_commitments
    fri = date(2027, 1, 15)
    score = game.day_score(fri, events, UserSettings())
    assert (score.score, score.label) == (62, "Borderline")
    assert score.breakdown == [
        "✓ Sleep Friday night 8h 45m (floor 7h)",
        "✗ Work 5pm–10pm with no break",
        "! No dinner gap between 5pm and 9pm",
        "✓ 7h booked: within your limit",
    ]
    assert game.safe_moves(fri, events, UserSettings()) == []
    thu = game.day_score(fri.replace(day=14), events, UserSettings())
    assert (thu.score, thu.label) == (100, "Nice")


def test_tracked_streak() -> None:
    """Start at the first accepted timed event and stop at a short night."""
    start = CHRISTMAS.replace(hour=17)
    study = Commitment("a", "study", start, start.replace(hour=21), "home")
    late = Commitment("b", "work", start + timedelta(days=1), start + timedelta(days=1, hours=10), "home")
    latest = start.date() + timedelta(days=3)
    assert game.streak(latest, [], UserSettings()) == 0
    assert game.streak(latest, [study], UserSettings()) == 4
    assert game.streak(latest, [study, late], UserSettings()) == 2


def test_booked_and_sleep_boundaries() -> None:
    """Never double-count overlaps. Penalise over ten booked hours and short sleep."""
    day = CHRISTMAS.date()
    long = Commitment("a", "work", CHRISTMAS.replace(hour=10), CHRISTMAS.replace(hour=20), "home")
    overlap = replace(long, id="b", start=CHRISTMAS.replace(hour=11))
    score = game.day_score(day, [long, overlap], UserSettings())
    assert score.score == 80 and score.breakdown[-1].startswith("✓ 10h")
    shift = replace(long, end=CHRISTMAS.replace(hour=23, minute=30))
    morning = Commitment("c", "work", CHRISTMAS + timedelta(days=1, hours=7, minutes=45),
                         CHRISTMAS + timedelta(days=1, hours=9), "home")
    tight = game.day_score(day, [shift, morning], UserSettings())
    assert (tight.score, tight.label) == (37, "Naughty")
    assert tight.breakdown[0].startswith("!")
    short = replace(morning, start=morning.start - timedelta(minutes=1))
    assert game.day_score(day, [shift, short], UserSettings()).score == 12


def test_dinner_and_busy_thresholds() -> None:
    """A 30-minute pause breaks a stretch. A 45-minute gap is enough for dinner."""
    day = CHRISTMAS.date()
    first = Commitment("1", "class", CHRISTMAS.replace(hour=6), CHRISTMAS.replace(hour=10), "home")
    second = Commitment("2", "class", CHRISTMAS.replace(hour=10, minute=30),
                        CHRISTMAS.replace(hour=12), "home")
    evening = Commitment("3", "work", CHRISTMAS.replace(hour=17, minute=45),
                         CHRISTMAS.replace(hour=21), "home")
    score = game.day_score(day, [evening, first, second], UserSettings())
    assert score.score == 100
    earlier = replace(second, start=second.start - timedelta(minutes=1))
    assert game.day_score(day, [first, earlier], UserSettings()).score == 80
    less_dinner = replace(evening, start=evening.start - timedelta(minutes=1))
    assert game.day_score(day, [less_dinner], UserSettings()).score == 82
    assert game.day_score(day, [replace(less_dinner, status="tentative")], UserSettings()).score == 100


def test_flexible_move() -> None:
    """A study session can move to restore dinner time."""
    start = datetime(2027, 1, 15, 17, tzinfo=SG)
    event = Commitment("study", "study", start, start.replace(hour=21), "home")
    moves = game.safe_moves(start.date(), [event], UserSettings())
    assert [move.id for move in moves] == ["M1", "M2", "M3"]
    assert all(m.event_id == "study" for m in moves)
    for move in moves:
        changed = [replace(event, start=move.start, end=move.end)]
        assert move.end - move.start == timedelta(hours=4)
        assert game.day_score(start.date(), changed, UserSettings()).score > 62
        for day in (move.start.date(), move.start.date() - timedelta(days=1)):
            assert engine.sleep_for_night(day, changed, UserSettings())[0] >= 420


def test_move_requires_every_night_to_meet_floor() -> None:
    """A later fixed shift still below the floor disqualifies a proposed weekly fix."""
    start = CHRISTMAS.replace(hour=17)
    study = Commitment("a", "study", start, start.replace(hour=21), "home")
    # Even a noon start the next morning cannot recover seven hours after 05:00.
    shift = Commitment("b", "work", start + timedelta(days=3), start + timedelta(days=3, hours=12), "home")
    assert game.safe_moves(start.date(), [study, shift], UserSettings()) == []
