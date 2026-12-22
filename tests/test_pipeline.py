"""Integration tests for fixture extraction, the real engine, and validation."""

from datetime import datetime
from elf_union.ai import FixtureClient
from elf_union.config import TZ
from elf_union.pipeline import check_and_decide, understand


def test_supper_fixture_returns_expected_engine_numbers_and_counter_offer(monkeypatch, tmp_path):
    """Fixture AI output passes through real engine math and chooses Saturday 19:00."""
    monkeypatch.setenv("ELF_DB_PATH", str(tmp_path / "demo.db"))
    from elf_union.store import load_seed_week
    load_seed_week("demo", tmp_path / "demo.db")
    client = FixtureClient()
    invite = understand("wei ling and jh asking supper tonight maybe 10.30?? prata wala", None, "demo", client)
    result = check_and_decide(invite, "demo", client, datetime(2027, 1, 14, 16, tzinfo=TZ))
    assert result.night is not None
    assert (result.night.sleep_before_minutes, result.night.sleep_after_minutes, result.night.state) == (495, 285, "strike")
    assert result.decision.action == "decline_counter"
    assert result.decision.slot_id == "S1"
    assert result.slots[0].start == datetime(2027, 1, 16, 19, tzinfo=TZ)
    assert result.decision.pip_line == "This one puts you over capacity."
    assert "Sat 16 Jan, 7pm" in result.decision.reply_text
