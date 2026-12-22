"""Compute game rewards and daily checks for the Workshop and bot."""

import json
from copy import deepcopy
from dataclasses import dataclass, field, replace
from datetime import date, datetime, time, timedelta
from typing import Any

from . import config, engine, texts
from .models import Commitment, UserSettings

CATALOG = json.loads((config.ROOT / "data/catalog.json").read_text(encoding="utf-8"))
ITEMS = {item["id"]: item for item in CATALOG["items"]}
STARTERS = [item["id"] for item in CATALOG["items"] if item["starter"]]
OUTFITS = ("hat", "body", "neck")
LEVELS = (0, 30, 80, 150)

# RULE 9: Only code determines the size of each award.
REWARDS = {"better_time": 10, "fits": 5, "fix": 5, "answer": 3, "nice": 8, "decline": 0, "keep": 0}


def _starter_slots() -> dict[str, str | None]:
    """Give each new profile its own set of required and optional slots."""
    return {"companion": "penguin", "background": "cosy-room", "hat": None, "body": None, "neck": None}


@dataclass(frozen=True)
class Profile:
    """Persistent player state. XP is never spent in the shop."""

    companion: str = "penguin"
    coins: int = 0
    xp: int = 0
    streak: int = 0
    equipped: dict[str, str | None] = field(default_factory=_starter_slots)
    owned: list[str] = field(default_factory=STARTERS.copy)
    badges: list[str] = field(default_factory=list)
    scarf_colour: str = "red"


@dataclass(frozen=True)
class Result:
    """A new profile and the celebrations triggered by just this action."""

    profile: Profile
    level_up: bool = False
    badge: str | None = None
    earned: int = 0


@dataclass(frozen=True)
class SafeMove:
    """An engine-checked replacement for a flexible commitment."""

    id: str
    event_id: str
    category: str
    start: datetime
    end: datetime


def demo_profile() -> Profile:
    """Return the demo starting ten XP short of level three."""
    return Profile(**deepcopy(CATALOG["demo_profile"]))


def level(xp: int) -> int:
    """Compute the level from lifetime XP, including threshold values."""
    return 1 + sum(xp >= threshold for threshold in LEVELS[1:])


def mood(state: str) -> str:
    """Map an engine verdict to the companion's mood."""
    return {"fine": "cosy", "tight": "yawning", "strike": "grumpy", "already_short": "grumpy"}[state]


def streak(last_night: date, commitments: list[Commitment], settings: UserSettings) -> int:
    """Count safe nights back to the first tracked event without issuing rewards."""
    tracked = [engine.night_of(event.start) for event in commitments
               if event.status == "accepted" and not event.all_day]
    if not tracked:
        return 0
    first = min(tracked)
    count = 0
    while last_night >= first:
        minutes, _ = engine.sleep_for_night(last_night, commitments, settings)
        if minutes < settings.floor_minutes:
            break
        count += 1
        last_night -= timedelta(days=1)
    return count


def _badge(profile: Profile, name: str | None, level_up: bool = False, earned: int = 0) -> Result:
    """Only celebrate a badge on the first action that earns it."""
    if name and name not in profile.badges:
        return Result(replace(profile, badges=[*profile.badges, name]), level_up, name, earned)
    return Result(profile, level_up, None, earned)


def reward(profile: Profile, reason: str) -> Result:
    """Compute an award. Storage applies it only for a new event or date key."""
    amount = REWARDS[reason]
    updated = replace(profile, coins=profile.coins + amount, xp=profile.xp + amount)
    badge = {"nice": "nice-list", "better_time": "first-strike-averted"}.get(reason)
    return _badge(updated, badge, level_up=level(updated.xp) > level(profile.xp), earned=amount)


def choose_companion(profile: Profile, companion: str, scarf_colour: str) -> Profile:
    """Choose an owned companion and a valid starter scarf colour."""
    if companion not in ITEMS or ITEMS[companion]["slot"] != "companion":
        raise ValueError("bad_request")
    if companion not in profile.owned:
        raise ValueError("not_owned")
    if scarf_colour not in ITEMS["starter-scarf"]["colours"]:
        raise ValueError("bad_request")
    equipped = {**profile.equipped, "companion": companion}
    return replace(profile, companion=companion, equipped=equipped, scarf_colour=scarf_colour)


def _seasons(catalog: dict[str, Any], now: datetime) -> dict[str, dict[str, Any]]:
    """Resolve availability and countdowns using the supplied real Singapore time."""
    seasons = {}
    for season in catalog["seasons"]:
        status = season.get("status", "active")
        days_left = None
        if "starts" in season and now < datetime.fromisoformat(season["starts"]):
            status = "coming_soon"
        if "ends" in season:
            end = datetime.fromisoformat(season["ends"])
            if now > end:
                status = "expired"
            days_left = max(0, (end.date() - now.astimezone(config.SGT).date()).days)
        seasons[season["id"]] = {
            "id": season["id"], "name": season["name"], "ends": season.get("ends"),
            "days_left": days_left, "banner": season.get("banner"), "status": status,
        }
    return seasons


def _state(profile: Profile, item: dict[str, Any], season_status: str) -> str:
    """Share the same sale checks between the catalogue and the purchase button."""
    # Once unlocked an item stays usable after its collection leaves the store.
    if item["id"] in profile.owned:
        if profile.equipped.get(item["slot"]) == item["id"]:
            return "equipped"
        return "owned"
    if season_status != "active":
        return season_status
    if item["status"] == "coming_soon":
        return "coming_soon"
    if level(profile.xp) < item["min_level"]:
        return "locked_level"
    if item["price"] == 0:
        return "claimable"
    if profile.coins < item["price"]:
        return "need_coins"
    return "buyable"


def _art(profile: Profile, item: dict[str, Any]) -> dict[str, str]:
    """Link to the chosen animal's outfit layer or the item's own still image."""
    if item["slot"] not in OUTFITS:
        return {"still": "/static/" + item["art"]["png"]}
    name = item["id"]
    if name == "starter-scarf":
        name = f"{name}-{profile.scarf_colour}"
    return {"still": f"/static/assets/outfits/{name}/{profile.companion}.png"}


def shop_view(profile: Profile, catalog: dict[str, Any], now: datetime) -> dict[str, list[dict[str, Any]]]:
    """Return visible seasons and items without changing the catalogue or player."""
    seasons = _seasons(catalog, now)
    banners = [s for s in seasons.values() if s["id"] != "always" and s["status"] != "expired"]
    items = []
    for item in catalog["items"]:
        state = _state(profile, item, seasons[item["season"]]["status"])
        if state == "expired":
            continue
        fields = ("id", "name", "slot", "price", "season", "limited", "min_level", "description")
        card = {key: item[key] for key in fields}
        card["state"] = state
        card["coins_needed"] = item["price"] - profile.coins if state == "need_coins" else 0
        card["art"] = None if state == "coming_soon" else _art(profile, item)
        items.append(card)
    return {"seasons": banners, "items": items}


def _purchase(profile: Profile, action: str, item: dict[str, Any], now: datetime) -> Result:
    """Add a claim or purchase to inventory, charging only for buyable items."""
    season = _seasons(CATALOG, now)[item["season"]]
    state = _state(profile, item, season["status"])
    if state in ("owned", "equipped"):
        raise ValueError("already_owned")
    if state == "locked_level":
        raise ValueError("level_too_low")
    if action == "buy" and state == "need_coins":
        raise ValueError("not_enough_coins")
    required = "buyable" if action == "buy" else "claimable"
    if state != required:
        raise ValueError("not_available")
    coins = profile.coins - item["price"]
    updated = replace(profile, coins=coins, owned=[*profile.owned, item["id"]])
    badge = "big-spender" if item["limited"] and action == "buy" else None
    return _badge(updated, badge)


def shop_action(profile: Profile, action: str, value: str, now: datetime) -> Result:
    """Apply one item action or unequip a slot, returning a new player or an API error."""
    if action == "unequip":
        if value in ("companion", "background"):
            raise ValueError("slot_required")
        if value not in OUTFITS:
            raise ValueError("bad_request")
        return Result(replace(profile, equipped={**profile.equipped, value: None}))
    if action not in ("buy", "claim", "equip"):
        raise ValueError("bad_request")
    if value not in ITEMS:
        raise ValueError("not_available")
    item = ITEMS[value]
    if action in ("buy", "claim"):
        return _purchase(profile, action, item, now)
    if value not in profile.owned:
        raise ValueError("not_owned")
    if item["slot"] == "companion":
        return Result(choose_companion(profile, value, profile.scarf_colour))
    equipped = {**profile.equipped, item["slot"]: value}
    dressed = all(equipped.get(slot) for slot in OUTFITS)
    return _badge(replace(profile, equipped=equipped), "dressed-up" if dressed else None)


@dataclass(frozen=True)
class DayScore:
    """The four daily checks, before the AI writes any advice."""

    score: int
    label: str
    breakdown: list[str]


def _hour(value: datetime) -> str:
    """Format a Singapore time for a daily check, for example 5pm."""
    pattern = "%I:%M%p" if value.minute else "%I%p"
    return value.astimezone(config.SGT).strftime(pattern).lower().lstrip("0")


def duration_label(minutes: int) -> str:
    """Format an engine duration for the Workshop, e.g. 7h or 8h 45m."""
    return engine.format_minutes(minutes).removesuffix(" 0m")


def day_score(day: date, commitments: list[Commitment], settings: UserSettings) -> DayScore:
    """Score sleep, breaks, dinner and total time using accepted events only."""
    midnight = datetime.combine(day, time(), config.SGT)
    tomorrow = midnight + timedelta(days=1)
    morning = midnight.replace(hour=8)
    dinner = midnight.replace(hour=17)
    evening = midnight.replace(hour=21)
    # RULE 1: The engine alone computes the sleep opportunity.
    sleep, _ = engine.sleep_for_night(day, commitments, settings)
    floor = settings.floor_minutes
    penalty = 40 if sleep < floor else 15 if sleep < floor + 30 else 0
    mark = {40: "✗", 15: "!", 0: "✓"}[penalty]
    lines = [texts.SLEEP_LINE.format(mark=mark, day=day, sleep=duration_label(sleep),
                                     floor=duration_label(floor))]
    booked = timedelta()
    last_end = midnight
    longest_gap = timedelta()
    busy = None
    name = ""
    block_start = midnight
    for event in sorted(commitments, key=lambda item: item.start):
        if event.all_day or event.status != "accepted":
            continue
        start, end = max(midnight, event.start), min(tomorrow, event.end)
        if end <= start:
            continue
        # Count overlaps once, and count short gaps only for the break test.
        booked += max(timedelta(), end - max(start, last_end))
        longest_gap = max(longest_gap, min(start, evening) - max(last_end, dinner))
        if not name or start - last_end >= timedelta(minutes=30):
            block_start, name = start, event.category.capitalize()
        last_end = max(last_end, end)
        if min(last_end, evening) - max(block_start, morning) >= timedelta(hours=4):
            busy = texts.BREAK_LINE.format(name=name, start=_hour(block_start), end=_hour(last_end))
    dinner_ok = max(longest_gap, evening - max(last_end, dinner)) >= timedelta(minutes=45)
    over = booked > timedelta(hours=10)
    lines.extend([busy or texts.BREAK_OK, texts.DINNER[dinner_ok],
                  texts.BOOKED[over].format(hours=duration_label(booked // timedelta(minutes=1)))])
    score = 100 - penalty - (20 if busy else 0) - (0 if dinner_ok else 18) - (10 if over else 0)
    label = texts.LABELS[0 if score >= 70 else 1 if score >= 40 else 2]
    return DayScore(score, label, lines)


FLEXIBLE = {"study", "project", "group project", "social", "meal", "lunch", "supper", "dinner"}


def safe_moves(day: date, commitments: list[Commitment], settings: UserSettings) -> list[SafeMove]:
    """Return up to three improvements that keep every night in the search week safe."""
    score = day_score(day, commitments, settings).score
    moves: list[SafeMove] = []
    if score == 100:
        return moves
    midnight = datetime.combine(day, time(), config.SGT)
    # Include the preceding night because a morning move may change its wake time.
    nights = [day + timedelta(days=offset) for offset in range(-1, 7)]
    for event in commitments:
        if event.start.astimezone(config.SGT).date() != day or event.all_day or event.status != "accepted":
            continue
        if event.category.casefold() not in FLEXIBLE:
            continue
        rest = [other for other in commitments if other.id != event.id]
        duration = (event.end - event.start) // timedelta(minutes=1)
        # RULE 2: Only suggest times the engine approved, up to three parts per day.
        slots = engine.find_slots(duration, event.location_type, event.start, rest, settings, midnight, n=21)
        for slot in slots:
            changed = rest + [replace(event, start=slot.start, end=slot.end)]
            if day_score(day, changed, settings).score <= score:
                continue
            if any(engine.sleep_for_night(d, changed, settings)[0] < settings.floor_minutes for d in nights):
                continue
            moves.append(SafeMove(f"M{len(moves)+1}", event.id, event.category, slot.start, slot.end))
            if len(moves) == 3:
                return moves
    return moves
