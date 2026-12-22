"""Regression tests for deterministic date and time text in pipeline decisions."""

from datetime import datetime
from pathlib import Path
from elf_union.ai import FixtureClient
from elf_union.config import TZ
from elf_union.models import Decision, Slot
from elf_union.pipeline import check_and_decide, understand
from elf_union.store import load_seed_week
from elf_union.texts import slot_label


class FixedDecisionClient:
    """Return one supplied model decision while the pipeline runs its real checks."""
    def __init__(self, decision: Decision) -> None:
        """Keep the canned decision for one pipeline test."""
        self.decision = decision

    def decide(self, invite, night, slots, settings, tone) -> Decision:
        """Return the canned output as if it came from the language model."""
        return self.decision


def _decision(pip_line: str, reply_text: str, tone: str = "friend") -> Decision:
    """Create a valid counter-offer decision for the supper fixture."""
    return Decision(action="decline_counter", slot_id="S1", question=None, question_options=[], tone=tone,
                    pip_line=pip_line, reply_text=reply_text, reason="The original time is over capacity.")


def _run_supper(monkeypatch, tmp_path: Path, decision: Decision):
    """Run a supplied model decision through engine calculation, validation, and date guard."""
    db_path = tmp_path / "date-guard.db"
    monkeypatch.setenv("ELF_DB_PATH", str(db_path))
    load_seed_week("demo", db_path)
    fixture = FixtureClient("supper")
    invite = understand("supper after cca thurs 1030 prata", None, "demo", fixture)
    client = FixedDecisionClient(decision)
    return check_and_decide(invite, "demo", client, datetime(2027, 1, 14, 16, tzinfo=TZ))


def test_wrong_weekday_date_and_times_are_replaced(monkeypatch, tmp_path):
    """The reported Friday text is replaced with the real Saturday engine slot."""
    bad = _decision(
        "Tonight is too tight for me, but I can do Fri 16 Jan 7:00–9:00 PM instead.",
        "Can’t make tonight, but I’m free Fri 16 Jan 7:00–9:00 PM if you’re up for it.",
    )
    result = _run_supper(monkeypatch, tmp_path, bad)
    assert "Sat 16 Jan, 7pm" in result.decision.pip_line
    assert "Sat 16 Jan, 7pm" in result.decision.reply_text
    assert "Fri 16 Jan" not in result.decision.pip_line + result.decision.reply_text


def test_correct_slot_date_and_time_are_kept(monkeypatch, tmp_path):
    """Correct model-written temporal details remain untouched."""
    pip_line = "Sat 16 Jan at 7pm works and keeps you rested."
    reply = "Can't make tonight, but Sat 16 Jan at 7pm works for me."
    result = _run_supper(monkeypatch, tmp_path, _decision(pip_line, reply))
    assert result.decision.pip_line == pip_line
    assert result.decision.reply_text == reply


def test_correct_24_hour_slot_time_is_kept(monkeypatch, tmp_path):
    """The guard accepts a correct 24-hour time as well as the app's 12-hour label."""
    pip_line = "Sat 16 Jan at 19:00 works and keeps you rested."
    reply = "Can't make tonight, but Sat 16 Jan at 19:00 works for me."
    result = _run_supper(monkeypatch, tmp_path, _decision(pip_line, reply))
    assert result.decision.pip_line == pip_line
    assert result.decision.reply_text == reply


def test_text_without_dates_or_times_is_kept(monkeypatch, tmp_path):
    """Date-free model wording does not trigger replacement."""
    pip_line = "That's too tight tonight. Want me to suggest another time?"
    reply = "Can't make tonight, but I'm free if you're up for it."
    result = _run_supper(monkeypatch, tmp_path, _decision(pip_line, reply))
    assert result.decision.pip_line == pip_line
    assert result.decision.reply_text == reply


def test_wrong_date_without_a_slot_uses_fallbacks(monkeypatch, tmp_path):
    """Without an engine slot, model-written dates outside the invite are removed."""
    bad = Decision(action="decline", slot_id=None, question=None, question_options=[], tone="friend",
                   pip_line="Let's do Sunday 18 Jan at 7pm.", reply_text="I'm free Sunday 18 Jan at 7pm.",
                   reason="The original time is over capacity.")
    result = _run_supper(monkeypatch, tmp_path, bad)
    assert result.decision.pip_line == "This one puts you over capacity."
    assert result.decision.reply_text == "Thanks for asking! I can't make it this time, but hope you have fun."


def test_slot_label_formats_weekday_date_and_12_hour_start():
    """The formatting helper derives weekday and compact 12-hour labels from slots."""
    saturday = Slot("S1", datetime(2027, 1, 16, 19, tzinfo=TZ), datetime(2027, 1, 16, 21, tzinfo=TZ), 705)
    sunday = Slot("S2", datetime(2027, 1, 17, 19, 30, tzinfo=TZ), datetime(2027, 1, 17, 21, 30, tzinfo=TZ), 600)
    assert slot_label(saturday) == "Sat 16 Jan, 7pm"
    assert slot_label(sunday) == "Sun 17 Jan, 7:30pm"
