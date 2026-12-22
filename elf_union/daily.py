"""Run tomorrow's check and apply a reviewed change for the Workshop or bot."""

from dataclasses import dataclass, replace
from datetime import date, timedelta
from typing import Any
from uuid import uuid4

from . import config, game, store, texts
from .ai import AIClient
from .models import Commitment, UserSettings
from .validate import validate_review


@dataclass(frozen=True)
class _Offer:
    """The checked move and the schedule it was calculated against."""

    day: date
    events: list[Commitment]
    settings: UserSettings
    move: game.SafeMove
    public_id: str


# The demo runs in one process. After a restart the user can run the check again.
_offers: dict[str, _Offer] = {}
_marks = {"✓": "ok", "✗": "bad", "!": "warn"}


def clear(user: str) -> None:
    """Forget this user's previous offer when the demo resets."""
    _offers.pop(user, None)


def _move_card(offer: _Offer) -> dict[str, str]:
    """Expose only the chosen move's identifiers, destination and button text."""
    move = offer.move
    label = texts.MOVE_LABEL.format(name=move.category, day=move.start, time=game._hour(move.start))
    return {"id": offer.public_id, "event_id": move.event_id, "to_start": move.start.isoformat(),
            "to_end": move.end.isoformat(), "label": label}


def review(user: str, client: AIClient) -> dict[str, Any]:
    """Check tomorrow for this user, validating the client's advice before display."""
    day = config.clock().date() + timedelta(days=1)
    events = store.list_commitments(user)
    settings = store.get_settings(user)
    check = game.day_score(day, events, settings)
    moves = game.safe_moves(day, events, settings)
    advice = client.review_day(check.score, check.breakdown, moves, "friend")
    advice = validate_review(advice, check.breakdown, moves)
    chosen = next((move for move in moves if move.id == advice.chosen_move_id), None)
    card = None
    if chosen:
        # The engine reuses M1 across reviews. An old button must never apply a new M1.
        offer = _Offer(day, events, settings, chosen, f"M{uuid4().int}")
        _offers[user] = offer
        card = _move_card(offer)
    else:
        clear(user)

    # RULE 9: only the game's result qualifies a date for a Nice award.
    if check.label == texts.LABELS[0]:
        reward = store.award(user, "nice", day.isoformat())
    else:
        reward = game.Result(store.get_profile(user))
    return {
        "ok": True, "date": day.isoformat(), "day_label": day.strftime("%A"),
        "score": check.score, "label": check.label,
        "lines": [{"mark": _marks[line[0]], "text": line[2:]} for line in check.breakdown],
        "verdict_line": advice.verdict_line, "tip": advice.tip,
        "move": card, "reward": reward,
    }


def apply(user: str, move_id: str) -> game.Result:
    """Move a reviewed event in place and credit its fix once, or reject a stale offer."""
    offer = _offers.get(user)
    tomorrow = config.clock().date() + timedelta(days=1)
    # RULE 2: use the stored checked destination, never times from a request.
    if not offer or offer.public_id != move_id or offer.day != tomorrow:
        raise ValueError(texts.STALE)
    if offer.settings != store.get_settings(user):
        raise ValueError(texts.STALE)
    original = next(event for event in offer.events if event.id == offer.move.event_id)
    moved = replace(original, start=offer.move.start, end=offer.move.end)
    # The database verifies the schedule snapshot in the same transaction as the move.
    return store.commit_choice(user, offer.events, moved, "fix", original.id)
