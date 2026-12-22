"""Regression tests for unnecessary asks, missing event times, and Pip's voice."""

from datetime import datetime
from pathlib import Path
import pytest
from elf_union.ai import FixtureClient
from elf_union.config import TZ
from elf_union.models import Decision
from elf_union.pipeline import check_and_decide, understand
from elf_union.store import load_seed_week


class FixedDecisionClient:
    """Return a canned model decision while the real engine and pipeline guards run."""
    def __init__(self, decision: Decision) -> None:
        """Keep one fake AI decision for a test case."""
        self.decision = decision

    def decide(self, invite, night, slots, settings, tone) -> Decision:
        """Return the canned decision without changing it."""
        return self.decision


def _decision(action: str, pip_line: str, reply_text: str = "I can't make it tonight.",
              slot_id: str | None = None, question: str | None = None) -> Decision:
    """Build a complete fixture-style decision for a pipeline guard test."""
    return Decision(action=action, slot_id=slot_id, question=question, question_options=[], tone="friend",
                    pip_line=pip_line, reply_text=reply_text, reason="The model chose this action.")


def _run(monkeypatch, tmp_path: Path, scenario: str, decision: Decision, invite_updates: dict | None = None):
    """Run an invite through the engine, validator, and all pipeline guards."""
    db_path = tmp_path / "ai-guards.db"
    monkeypatch.setenv("ELF_DB_PATH", str(db_path))
    load_seed_week("demo", db_path)
    fixture = FixtureClient(scenario)
    invite = understand(scenario, None, "demo", fixture)
    if invite_updates:
        invite = invite.model_copy(update=invite_updates)
    return check_and_decide(invite, "demo", FixedDecisionClient(decision),
                            datetime(2027, 1, 14, 16, tzinfo=TZ))


def test_lunch_compulsory_only_ask_becomes_accept(monkeypatch, tmp_path):
    """A casual lunch does not need a compulsory-status question when it fits."""
    result = _run(monkeypatch, tmp_path, "lunch",
                  _decision("ask", "I can do it if it's required, but should I check?", question="Is it compulsory?"),
                  {"missing": ["compulsory"]})
    assert result.decision.action == "accept"
    assert result.decision.reply_text == "Sure, sounds good to me!"
    assert "I can" not in result.decision.pip_line


def test_shift_with_compulsory_missing_still_asks(monkeypatch, tmp_path):
    """Work shifts retain the compulsory check and Pip gets a private question line."""
    bad_line = "I can do it if it's required, but I need to know whether it's compulsory first."
    result = _run(monkeypatch, tmp_path, "lunch",
                  _decision("ask", bad_line, question="Is it compulsory?"),
                  {"category": "shift", "missing": ["compulsory"]})
    assert result.decision.action == "ask"
    assert result.decision.question == "Is it compulsory?"
    assert "I can" not in result.decision.pip_line


def test_lunch_duration_and_compulsory_missing_becomes_accept(monkeypatch, tmp_path):
    """Assumed duration and social compulsory status do not block a lunch."""
    result = _run(monkeypatch, tmp_path, "lunch",
                  _decision("ask", "Should I check if this is compulsory?", question="Is it compulsory?"),
                  {"missing": ["duration", "compulsory"]})
    assert result.decision.action == "accept"
    assert result.decision.reply_text == "Sure, sounds good to me!"


def test_shift_duration_and_compulsory_missing_still_asks(monkeypatch, tmp_path):
    """A shift still requires compulsory status even with assumed duration."""
    result = _run(monkeypatch, tmp_path, "lunch",
                  _decision("ask", "Should I check if this is compulsory?", question="Is it compulsory?"),
                  {"category": "shift", "missing": ["duration", "compulsory"]})
    assert result.decision.action == "ask"
    assert result.decision.question == "Is it compulsory?"


def test_meeting_missing_time_asks_and_hides_engine_sleep(monkeypatch, tmp_path):
    """A placeholder start cannot leak midnight-based sleep math in the explanation."""
    result = _run(monkeypatch, tmp_path, "meeting",
                  _decision("accept", "I can make the meeting at midnight."),
                  {"start": datetime(2027, 1, 15, 0, tzinfo=TZ), "missing": ["time"]})
    assert result.night is not None
    assert result.decision.action == "ask"
    assert result.decision.question == "What day and time is the meeting?"
    assert result.decision.question_options == ["Morning", "Afternoon", "Evening"]
    assert result.why_text == "Pip needs the date and time before checking your sleep."
    assert "h " not in result.why_text


@pytest.mark.parametrize("pip_line,scenario,updates,action,slot_id", [
    ("Tonight is too tight for me, but I can do Fri 16 Jan 7:00–9:00 PM instead.", "supper", None, "decline_counter", "S1"),
    ("Thanks for the invite — I can't make supper tonight, but I'm free on 16 Jan at 7pm.", "supper", None, "decline_counter", "S1"),
    ("I can make the party at 11pm.", "injection", None, "accept", None),
    ("I can do it if it's required, but I need to know whether it's compulsory first.", "lunch",
     {"category": "shift", "missing": ["compulsory"]}, "ask", None),
])
def test_bad_pip_voice_is_replaced(monkeypatch, tmp_path, pip_line, scenario, updates, action, slot_id):
    """Each reported user-voice line becomes Pip's own safe private wording."""
    result = _run(monkeypatch, tmp_path, scenario,
                  _decision(action, pip_line, slot_id=slot_id, question="Is it compulsory?" if action == "ask" else None),
                  updates)
    lowered = result.decision.pip_line.lower()
    assert "i can" not in lowered
    assert "i'm free" not in lowered
    if action == "decline_counter":
        assert "Sat 16 Jan, 7pm" in result.decision.pip_line


def test_good_pip_line_and_reply_draft_are_kept(monkeypatch, tmp_path):
    """A Pip-voiced line stays intact and the guard never rewrites the user's draft."""
    pip_line = "Saturday 7pm keeps you rested."
    reply_text = "I'm free Saturday if you're still keen."
    result = _run(monkeypatch, tmp_path, "supper",
                  _decision("decline_counter", pip_line, reply_text, "S1"))
    assert result.decision.pip_line == pip_line
    assert result.decision.reply_text == reply_text
