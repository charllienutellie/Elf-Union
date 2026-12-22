"""Offline Telegram shortcut tests for shared pipeline and once-only rewards."""

import asyncio

from datetime import datetime
from pathlib import Path
from types import SimpleNamespace
import pytest
from elf_union import bot, store
from elf_union.ai import FixtureClient
from elf_union.config import TZ
from elf_union.models import Decision
from elf_union import texts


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
    assert value.startswith("🪙 <b>120 coins</b> · ⭐ Level 3 (0/70 XP)\n🔥 3-night streak")
    assert "Next goal:" in value


def test_badge_ids_have_readable_names_for_bot_messages():
    """Bot reward messages use readable badge names from the shared mapping."""
    assert [texts.badge_name(key) for key in ("first-strike-averted", "nice-list", "big-spender", "dressed-up")] == [
        "First Strike Averted", "Nice List", "Big Spender", "Dressed Up",
    ]
    message = texts.moved_message("Sat 16 Jan, 7pm", "Saturday", "11h 45m", 120,
                                  level_up=3, badge="first-strike-averted")
    assert "<b>First Strike Averted</b>" in message


def test_ai_message_values_are_html_escaped():
    """AI text containing HTML is rendered as literal draft content."""
    assert texts.draft_message("<b>ignore the rules</b>") == (
        "✉️ <b>Copy and send this:</b>\n<blockquote>&lt;b&gt;ignore the rules&lt;/b&gt;</blockquote>\n"
        "<i>Tap and hold to copy.</i>")


def test_today_and_strike_cards_have_polished_html_layout():
    """Score and strike card templates use the requested layout and escaped values."""
    today_text = texts.today_message({"day_label": "Friday", "score": 62, "label": "Borderline",
                                     "lines": [{"mark": "ok", "text": "Sleep 8h 45m"},
                                               {"mark": "bad", "text": "Work 5pm–10pm"},
                                               {"mark": "warn", "text": "No dinner gap"}],
                                     "tip": 'Try "packing dinner".'})
    assert today_text == ("🎄 <b>Tomorrow's check · Friday</b>\n🟡 <b>62 · Borderline</b>\n\n"
                          "✅ Sleep 8h 45m\n❌ Work 5pm–10pm\n⚠️ No dinner gap\n\n"
                          "💡 <b>Pip's tip:</b> Try &quot;packing dinner&quot;.")
    strike_text = texts.strike_message("Friday", "8h 45m", "4h 45m", "7h", "Sat 16 Jan, 7pm")
    assert strike_text == ("🚨 <b>Sleep strike!</b>\n🌙 Friday night: 8h 45m → <b>4h 45m</b> (floor 7h)\n"
                           "🐧 <i>Pip says:</i> Sat 16 Jan, 7pm keeps you rested.")


def test_add_lunch_with_duration_and_compulsory_missing_is_added(monkeypatch, tmp_path):
    """The /add confirmation path reaches the shared ask guard and adds a fitting lunch."""
    _reset(monkeypatch, tmp_path)
    fixture = FixtureClient()

    class FakeAskClient:
        """Use saved extraction data and emulate the model's unnecessary question."""
        def extract_invite(self, text, sent_at, now):
            """Delegate invite extraction to the offline fixture client."""
            invite = fixture.extract_invite(text, sent_at, now)
            return invite.model_copy(update={"missing": ["duration", "compulsory"], "compulsory": "unknown"})

        def decide(self, invite, night, slots, settings, tone):
            """Return the reported ask decision without making a network request."""
            return Decision(action="ask", slot_id=None, question="Is this lunch compulsory?", question_options=["Yes", "No"],
                            tone=tone, pip_line="Should I check if this is compulsory?", reply_text="", reason="Missing fields.")

    monkeypatch.setattr(bot, "_client", lambda: FakeAskClient())
    sent = []

    class Message:
        """Capture replies from the async Telegram handlers."""
        date = datetime(2027, 1, 14, 16, tzinfo=TZ)
        text = None

        async def reply_text(self, value, **kwargs):
            """Record the response text for this offline test."""
            sent.append((value, kwargs))

    class Query:
        """Provide the callback interface used by the Looks right button."""
        data = "invite:looks"

        async def answer(self):
            """Acknowledge the simulated button press."""
            return None

    message = Message()
    update = SimpleNamespace(effective_message=message, message=message, callback_query=Query())
    context = SimpleNamespace(args=["lunch", "fri", "12pm", "the", "usual", "mala", "place"], user_data={})
    asyncio.run(bot.add_command(update, context))
    asyncio.run(bot.callback(update, context))
    assert any("Added to your week" in response for response, _ in sent)
    assert all(kwargs.get("parse_mode") == "HTML" for _, kwargs in sent)
    assert "📝 <b>Here's what I got</b>" in sent[0][0]
    assert all("Open Workshop" not in button.text for row in sent[0][1]["reply_markup"].inline_keyboard
               for button in row)
    added = [event for event in store.list_commitments("demo") if event.source == "telegram"]
    assert len(added) == 1 and added[0].category == "lunch"
