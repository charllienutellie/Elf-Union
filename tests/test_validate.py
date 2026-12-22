"""Regression tests for model decision corrections enforced by the validator."""

from datetime import date, datetime
from elf_union.config import TZ
from elf_union.models import Decision, NightResult, Slot
from elf_union.validate import validate_decision


def night(state: str = "strike") -> NightResult:
    """Return a compact representative engine result for validator cases."""
    return NightResult(date(2027, 1, 14), 495, 285, 420, 135, state, 0, False, [])


def decision(action: str, **changes) -> Decision:
    """Return a valid friend-tone decision with caller-selected fields."""
    values = {"action": action, "slot_id": None, "question": None, "question_options": [], "tone": "friend",
              "pip_line": "Pip checked your week.", "reply_text": "Maybe another time.", "reason": "This is a real conflict."}
    values.update(changes)
    return Decision(**values)


def test_unapproved_slot_is_replaced():
    """Counter-offers are changed to an engine-approved slot ID."""
    slot = Slot("S1", datetime(2027, 1, 16, 19, tzinfo=TZ), datetime(2027, 1, 16, 21, tzinfo=TZ), 705)
    result = validate_decision(decision("decline_counter", slot_id="S9"), night(), [slot])
    assert (result.action, result.slot_id) == ("decline_counter", "S1")


def test_accept_on_strike_becomes_counter_offer():
    """A non-overridden strike cannot be accepted without a safe alternative."""
    slot = Slot("S1", datetime(2027, 1, 16, 19, tzinfo=TZ), datetime(2027, 1, 16, 21, tzinfo=TZ), 705)
    result = validate_decision(decision("accept"), night(), [slot])
    assert (result.action, result.slot_id) == ("decline_counter", "S1")


def test_sleep_numbers_are_removed_from_draft():
    """Draft text containing private engine values is replaced with a safe template."""
    result = validate_decision(decision("decline", reply_text="I only got 4h 45min last night."), night(), [])
    assert "4h 45min" not in result.reply_text
    assert result.reply_text == "Thanks for asking! I can't make it this time, but hope you have fun."


def test_empty_question_gets_template():
    """An ask action always has a usable short question."""
    result = validate_decision(decision("ask", question=""), night("fine"), [])
    assert result.question == "What day and time is it?"


def test_no_private_durations_or_orphaned_counter_text() -> None:
    """Reject compact and worded durations and replace stale draft times."""
    for value in ("4h45m", "4 hours 45 minutes", "7h", "285 minutes"):
        result = validate_decision(decision("decline", reply_text=f"I need {value} of sleep."), night(), [])
        assert value not in result.reply_text
    fake = decision("decline_counter", slot_id="S9", reply_text="Sunday at 9?")
    assert "Sunday" not in validate_decision(fake, night(), []).reply_text
