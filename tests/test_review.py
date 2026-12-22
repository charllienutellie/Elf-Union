"""Check the review clients and guard against invented moves or times."""

import json
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

import pytest

from elf_union import ai, config, daily, store, texts
from elf_union.game import SafeMove
from elf_union.models import Commitment, DayReview
from elf_union.validate import validate_review

FRIDAY = [
    "✓ Sleep Friday night 8h 45m (floor 7h)",
    "✗ Work 5pm–10pm with no break",
    "! No dinner gap between 5pm and 9pm",
    "✓ 7h booked: within your limit",
]
MOVE = SafeMove(
    "M1", "private-id", "study",
    datetime(2027, 1, 16, 13, tzinfo=config.SGT),
    datetime(2027, 1, 16, 14, tzinfo=config.SGT),
)


def test_offline_review() -> None:
    """Give a dinner tip on Friday and offer a fix only if it exists."""
    client = ai.FixtureClient()
    review = client.review_day(62, FRIDAY, [], "friend")
    assert review.chosen_move_id is None
    assert "dinner" in review.tip.lower()
    assert validate_review(review, FRIDAY, []) == review
    assert client.review_day(75, [], [MOVE], "friend").chosen_move_id == MOVE.id
    assert "dinner" not in client.review_day(100, [], [], "friend").tip.lower()


def test_reject_unknown_move_and_unrelated_time() -> None:
    """Another move's time must not be suggested, even if it is safe."""
    review = DayReview(verdict_line="Looks busy.", tip="Try 1pm.", chosen_move_id="M2")
    checked = validate_review(review, FRIDAY, [MOVE])
    assert checked.chosen_move_id is None
    assert checked.tip == texts.REVIEW_TIP


@pytest.mark.parametrize("tip", ["Try 13:00.", "Try 1 pm.", "Eat before 5pm.", "Keep 8h 45m."])
def test_allow_known_values(tip: str) -> None:
    """Keep times and durations copied from a selected move or breakdown."""
    review = DayReview(verdict_line="Looks busy.", tip=tip, chosen_move_id=MOVE.id)
    assert validate_review(review, FRIDAY, [MOVE]) == review


@pytest.mark.parametrize("tip", ["Try 5am.", "Try 8:45.", "Rest 45h.", "Add 2 breaks.", ""])
def test_reject_invented_values(tip: str) -> None:
    """Check whole quantities including units and reject empty advice."""
    review = DayReview(verdict_line="Score 99!", tip=tip, chosen_move_id=None)
    checked = validate_review(review, FRIDAY, [MOVE])
    assert checked.tip == texts.REVIEW_TIP
    assert checked.verdict_line == texts.REVIEW_VERDICT


def test_live_schema_offline(monkeypatch: pytest.MonkeyPatch) -> None:
    """Send only private review facts as data and retry a missing result once."""
    monkeypatch.setenv("OPENAI_MODEL", "test-model")
    review = DayReview(verdict_line="Busy day.", tip="Try 1pm.", chosen_move_id=MOVE.id)
    with patch.object(ai, "OpenAI") as sdk:
        parse = sdk.return_value.responses.parse
        parse.return_value.output_parsed = review
        client = ai.OpenAIClient()
        assert client.review_day(62, FRIDAY, [MOVE], "friend") == review
        args = parse.call_args.kwargs
        assert args["text_format"] is DayReview and args["model"] == "test-model"
        assert args["store"] is False
        payload = json.loads(args["input"][1]["content"])
        assert "private-id" not in str(payload)
        assert payload["breakdown"] == FRIDAY
        assert payload["safe_moves"][0]["id"] == MOVE.id
        parse.reset_mock()
        parse.return_value.output_parsed = None
        with pytest.raises(ValueError, match="after one retry"):
            client.review_day(62, FRIDAY, [], "friend")
        assert parse.call_count == 2


@pytest.fixture
def study(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Commitment:
    """Set up tomorrow's dinner clash in an isolated test database."""
    monkeypatch.setenv("ELF_DB_PATH", str(tmp_path / "daily.db"))
    monkeypatch.setenv("ELF_DEMO_NOW", "2027-01-14T16:00:00+08:00")
    start = datetime(2027, 1, 15, 17, tzinfo=config.TZ)
    event = Commitment("essay", "study", start, start.replace(hour=21), "home", source="app")
    store.add_commitment("demo", event)
    return event


def test_apply_flexible_fix_once(study: Commitment) -> None:
    """Only the offered move improves Friday and pays each reward once."""
    client = ai.FixtureClient()
    initial = daily.review("demo", client)
    assert initial["date"] == "2027-01-15" and initial["day_label"] == "Friday"
    assert initial["score"] == 62 and initial["reward"].earned == 0
    assert [line["mark"] for line in initial["lines"]] == ["ok", "bad", "warn", "ok"]
    move = initial["move"]
    assert set(move) == {"id", "event_id", "to_start", "to_end", "label"}
    assert move["event_id"] == study.id
    with pytest.raises(ValueError):
        daily.apply("demo", "invented")
    assert daily.apply("demo", move["id"]).earned == 5
    with pytest.raises(ValueError):
        daily.apply("demo", move["id"])
    event, = store.list_commitments("demo")
    assert event.start.isoformat() == move["to_start"] and event.end.isoformat() == move["to_end"]
    assert (event.id, event.source) == (study.id, study.source)
    updated = daily.review("demo", client)
    assert updated["score"] > initial["score"] and updated["reward"].earned == 8
    assert daily.review("demo", client)["reward"].earned == 0
    assert store.get_profile("demo").coins == 13


def test_stale_fix(study: Commitment) -> None:
    """Do not move the wrong event if the week changes before applying."""
    move = daily.review("demo", ai.FixtureClient())["move"]
    start = study.start.replace(hour=10)
    store.add_commitment("demo", Commitment("new", "work", start, start.replace(hour=11), "home"))
    with pytest.raises(ValueError):
        daily.apply("demo", move["id"])
    assert study in store.list_commitments("demo")
    assert store.get_profile("demo").coins == 0


def test_new_review_and_reset_expire_previous_offer(study: Commitment) -> None:
    """Another tab or a demo reset must not redirect a stale Apply button."""
    client = ai.FixtureClient()
    first = daily.review("demo", client)["move"]
    second = daily.review("demo", client)["move"]
    assert first["id"] != second["id"]
    with pytest.raises(ValueError):
        daily.apply("demo", first["id"])
    daily.clear("demo")
    with pytest.raises(ValueError):
        daily.apply("demo", second["id"])
    assert store.list_commitments("demo") == [study]
