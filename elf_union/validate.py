"""Check model decisions against engine options and remove unsafe draft content."""

import re
from typing import TYPE_CHECKING
from . import texts
from .engine import format_minutes
from .logging_setup import get_logger, log_stage, new_correlation_id
from .models import DayReview, Decision, NightResult, Slot
from .texts import fallback_decline, fallback_question

if TYPE_CHECKING:
    from .game import SafeMove

LOGGER = get_logger(__name__)


def _contains_sleep_number(text: str, night: NightResult) -> bool:
    """Check for engine sleep durations in compact or prose forms."""
    if re.search(r"\b\d+(?:\.\d+)?\s*(?:hours?|hrs?|h|minutes?|mins?|m)(?=\b|\d)", text, re.I):
        return True
    values = {night.sleep_before_minutes, night.sleep_after_minutes, night.floor_minutes, night.shortfall_minutes}
    for minutes in values:
        if minutes <= 0:
            continue
        hours, remainder = divmod(minutes, 60)
        formats = {format_minutes(minutes), f"{hours}h {remainder}min", f"{minutes} min", f"{minutes} mins"}
        if any(re.search(rf"(?<!\w){re.escape(value)}(?!\w)", text, re.IGNORECASE) for value in formats):
            return True
    return False


def validate_decision(decision: Decision, night: NightResult, slots: list[Slot], user_override: bool = False) -> Decision:
    """Correct unapproved options, unsafe strike acceptance, and leaking draft text."""
    result = decision.model_copy(deep=True)
    changed = False
    slot_ids = {slot.id for slot in slots}
    if result.action == "decline_counter" and result.slot_id not in slot_ids:
        # RULE 2: a counter-offer can only use a slot returned by the engine.
        result.slot_id = slots[0].id if slots else None
        result.action = "decline_counter" if slots else "decline"
        changed = True
    if night.state == "strike" and result.action == "accept" and not user_override:
        # RULE 1: a non-overridden strike is redirected to an approved alternative.
        result.action = "decline_counter" if slots else "decline"
        result.slot_id = slots[0].id if slots else None
        changed = True
    if changed:
        # The original words could still accept or suggest the rejected time.
        if result.slot_id:
            result.reply_text = texts.COUNTER.format(slot=slots[0].start.strftime("%a %H:%M"))
        else:
            result.reply_text = fallback_decline()
    if _contains_sleep_number(result.reply_text, night):
        # RULE 4: drafts for other people never disclose the user's sleep numbers.
        result.reply_text = fallback_decline()
        changed = True
    if result.action == "ask" and not (result.question or "").strip():
        result.question = fallback_question()
        changed = True
    if changed:
        log_stage(LOGGER, "validator_corrected", new_correlation_id(), corrections=1)
    return result


# Match whole quantities. For example 8h 45m is neither 8:45 nor 45h.
_QUANTITY = re.compile(
    r"\d+(?:[.:]\d+)?(?:\s*(?:[ap]m|h(?:\s*\d+\s*m)?|m)\b)?"
    r"|\b(?:noon|midnight)\b", re.IGNORECASE
)


def _quantities(text: str) -> set[str]:
    """Read times and numbers regardless of spacing or capitalisation."""
    return {re.sub(r"\s+", "", value.lower()) for value in _QUANTITY.findall(text)}


def validate_review(review: DayReview, breakdown: list[str], safe_moves: list["SafeMove"]) -> DayReview:
    """Allow only checked moves and figures from the breakdown or selected move."""
    result = review.model_copy()
    # RULE 2: an unknown ID cannot authorise a move or justify a time in the tip.
    chosen = next((move for move in safe_moves if move.id == result.chosen_move_id), None)
    allowed = _quantities("\n".join(breakdown))
    if chosen is None:
        result.chosen_move_id = None
    else:
        for stamp in (chosen.start, chosen.end):
            allowed.add(stamp.strftime("%H:%M"))
            allowed.add(stamp.strftime("%I:%M%p").lower().lstrip("0"))
            if stamp.minute == 0:
                allowed.add(stamp.strftime("%I%p").lower().lstrip("0"))

    # RULE 1: both lines are visible to the user, so check both for inventions.
    for field, fallback in (("tip", texts.REVIEW_TIP), ("verdict_line", texts.REVIEW_VERDICT)):
        line = getattr(result, field).strip()
        if not line or re.search(r"[<>\r\n]|://", line) or not _quantities(line) <= allowed:
            line = fallback
        setattr(result, field, line)
    if result != review:
        log_stage(LOGGER, "validator_corrected", new_correlation_id(), corrections=1)
    return result
