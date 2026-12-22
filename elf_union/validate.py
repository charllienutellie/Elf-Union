"""Check model decisions against engine options and remove unsafe draft content."""

import re
from .engine import format_minutes
from .logging_setup import get_logger, log_stage, new_correlation_id
from .models import Decision, NightResult, Slot
from .texts import fallback_decline, fallback_question

LOGGER = get_logger(__name__)


def _contains_sleep_number(text: str, night: NightResult) -> bool:
    """Check for engine sleep durations in compact or prose forms."""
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
