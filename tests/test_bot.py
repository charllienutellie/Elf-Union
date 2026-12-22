"""Offline Telegram shortcut tests for shared pipeline and once-only rewards."""

from datetime import datetime
from pathlib import Path
import pytest
from elf_union import bot, store
from elf_union.ai import FixtureClient
from elf_union.config import TZ


def _reset(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """Point storage at this test's database and load the demo profile and week."""
    monkeypatch.setenv("ELF_DB_PATH", str(tmp_path / "telegram.db"))
    monkeypatch.setenv("ELF_DEMO_NOW", "2027-01-14T16:00:00+08:00")
    store.reset_demo("demo")


def test_add_fitting_lunch_saves_telegram_event_and_rewards_once(monkeypatch, tmp_path):
    """The /add helpers use the pipeline, save source telegram, and award five once."""
    _reset(monkeypatch, tmp_path)
    client = FixtureClient()
    invite = bot.extract_invite("lunch fri 12? the usual mala place", None, client)
    checked = bot.check_invite(invite, client)
    assert checked.result.night is not None and checked.result.night.state == "fine"
    reward = bot.accept_choice(checked, "original")
    events = store.list_commitments("demo")
    added = next(event for event in events if event.source == "telegram")
    assert added.category == "lunch"
    assert reward.earned == 5 and store.get_profile("demo").coins == 115
    with pytest.raises(ValueError):
        bot.accept_choice(checked, "original")
    assert store.get_profile("demo").coins == 115
    assert len([event for event in store.list_commitments("demo") if event.source == "telegram"]) == 1


def test_strike_offers_engine_slot_and_awards_ten_once(monkeypatch, tmp_path):
    """A strike counter-offer saves the best engine slot and awards ten exactly once."""
    _reset(monkeypatch, tmp_path)
    client = FixtureClient()
    invite = bot.extract_invite("supper after cca thurs 1030 prata w jh", None, client)
    checked = bot.check_invite(invite, client)
    assert checked.result.decision.action == "decline_counter"
    assert checked.result.decision.slot_id == "S1"
    reward = bot.accept_choice(checked, "S1")
    added = next(event for event in store.list_commitments("demo") if event.source == "telegram")
    assert added.start == datetime(2027, 1, 16, 19, tzinfo=TZ)
    assert reward.earned == 10 and store.get_profile("demo").coins == 120
    with pytest.raises(ValueError):
        bot.accept_choice(checked, "S1")
    assert store.get_profile("demo").coins == 120


def test_coins_text_shows_profile_values():
    """The /coins formatter reports the actual profile balance, level, and streak."""
    from elf_union.game import Profile

    value = bot.coins_text(Profile(coins=120, xp=80, streak=3))
    assert value == "Coins: 120 🪙\nLevel: 3\nStreak: 3 nights"
