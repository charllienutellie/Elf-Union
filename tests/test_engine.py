"""Regression tests for deterministic sleep arithmetic and safe alternatives."""

from dataclasses import replace
from datetime import datetime, timedelta
import pytest
from elf_union.config import TZ
from elf_union.engine import evaluate_invite, find_slots, format_minutes, night_of, overlaps, sleep_for_night
from elf_union.models import Commitment, UserSettings


@pytest.mark.parametrize("day, expected", [(17, 495), (18, 600)])
def test_early_finish_uses_usual_bedtime(
    seed_commitments: list[Commitment], settings: UserSettings, day: int, expected: int
) -> None:
    """Sunday lunch and Monday lecture leave the evening free."""
    minutes, lines = sleep_for_night(datetime(2027, 1, day, tzinfo=TZ).date(), seed_commitments, settings)
    assert minutes == expected
    assert lines[0] == "Bedtime: nothing in the evening, usual bedtime 23:00"


def test_bedtime_at_six_is_not_replaced(settings: UserSettings, demo_now: datetime) -> None:
    """The cutoff is strict and includes travel and wind-down."""
    event = Commitment("work", "work", demo_now, demo_now.replace(minute=30), "offsite")
    _, lines = sleep_for_night(demo_now.date(), [event], settings)
    assert lines[0].endswith("= 18:00")


def test_demo_night_and_supper(seed_commitments, settings):
    """The Thursday demo night and late supper match the published arithmetic."""
    night = datetime(2027, 1, 14).date()
    minutes, lines = sleep_for_night(night, seed_commitments, settings)
    assert minutes == 495
    assert "22:30" in lines[0] and "06:45" in lines[1]
    start = datetime(2027, 1, 14, 22, 30, tzinfo=TZ)
    result = evaluate_invite(start, start + timedelta(hours=2), "offsite", seed_commitments, settings)
    assert (result.sleep_before_minutes, result.sleep_after_minutes, result.state, result.shortfall_minutes) == (495, 285, "strike", 135)


def test_supper_slots_rank_evenings_and_keep_expected_times(seed_commitments, settings, demo_now):
    """Evening alternatives are ranked first and the blocked Friday is absent."""
    start = datetime(2027, 1, 14, 22, 30, tzinfo=TZ)
    slots = find_slots(120, "offsite", start, seed_commitments, settings, demo_now)
    assert [(slot.id, slot.start, slot.sleep_that_night_minutes) for slot in slots] == [
        ("S1", datetime(2027, 1, 16, 19, tzinfo=TZ), 705),
        ("S2", datetime(2027, 1, 17, 19, tzinfo=TZ), 525),
        ("S3", datetime(2027, 1, 18, 19, tzinfo=TZ), 630),
        ("S4", datetime(2027, 1, 19, 19, tzinfo=TZ), 630),
        ("S5", datetime(2027, 1, 20, 19, tzinfo=TZ), 630),
    ]
    assert not any(slot.start.date() == datetime(2027, 1, 15).date() and slot.start.hour >= 17 for slot in slots)


def test_lunch_overlap_and_night_assignment(seed_commitments, settings):
    """Lunch is safe, overlap is detected, and events before six belong to yesterday."""
    start = datetime(2027, 1, 15, 12, tzinfo=TZ)
    lunch = evaluate_invite(start, start + timedelta(hours=1), "offsite", seed_commitments, settings)
    assert (lunch.sleep_after_minutes, lunch.state, lunch.conflict) == (525, "fine", False)
    overlap = evaluate_invite(datetime(2027, 1, 14, 19, tzinfo=TZ), datetime(2027, 1, 14, 20, tzinfo=TZ), "campus", seed_commitments, settings)
    assert overlap.conflict is True
    assert night_of(datetime(2027, 1, 14, 20, tzinfo=TZ)) == datetime(2027, 1, 14).date()
    assert night_of(datetime(2027, 1, 15, 0, 30, tzinfo=TZ)) == datetime(2027, 1, 14).date()


def test_already_short_and_default_sleep_times(settings):
    """Already-short nights report loss; empty nights use the configured defaults."""
    event = Commitment("late", "work", datetime(2027, 1, 14, 20, tzinfo=TZ), datetime(2027, 1, 15, 5, tzinfo=TZ), "home")
    start = datetime(2027, 1, 14, 22, tzinfo=TZ)
    result = evaluate_invite(start, datetime(2027, 1, 15, 6, tzinfo=TZ), "home", [event], settings)
    assert result.state == "already_short"
    assert result.extra_loss_minutes == result.sleep_before_minutes - result.sleep_after_minutes
    assert result.extra_loss_minutes == 60
    minutes, lines = sleep_for_night(datetime(2027, 1, 14).date(), [], settings)
    assert minutes == 600
    assert "23:00" in lines[0] and "09:00" in lines[1]


def test_noon_wake_inclusive_and_all_day_blocks_slots(seed_commitments, settings, demo_now):
    """A noon commitment defines wake, and all-day events reject every slot that date."""
    noon = Commitment("noon", "class", datetime(2027, 1, 15, 12, tzinfo=TZ), datetime(2027, 1, 15, 13, tzinfo=TZ), "home")
    _, lines = sleep_for_night(datetime(2027, 1, 14).date(), [noon], settings)
    assert "Wake: class 12:00" in lines[1]
    all_day = Commitment("day", "holiday", datetime(2027, 1, 16, 0, tzinfo=TZ), datetime(2027, 1, 17, 0, tzinfo=TZ), "home", True)
    slots = find_slots(60, "home", datetime(2027, 1, 14, 22, tzinfo=TZ), [all_day], settings, demo_now)
    assert all(slot.start.date() != datetime(2027, 1, 16).date() for slot in slots)
    before, _ = sleep_for_night(datetime(2027, 1, 16).date(), [], settings)
    ignored, _ = sleep_for_night(datetime(2027, 1, 16).date(), [all_day], settings)
    assert before == ignored


def test_slots_are_safe_and_tentative_events_are_ignored(seed_commitments, settings, demo_now):
    """Every suggested slot passes gap and sleep checks; tentative events do not count."""
    tentative = Commitment("tentative", "party", datetime(2027, 1, 16, 19, tzinfo=TZ), datetime(2027, 1, 16, 21, tzinfo=TZ), "offsite", status="tentative")
    slots = find_slots(120, "offsite", datetime(2027, 1, 14, 22, 30, tzinfo=TZ), [*seed_commitments, tentative], settings, demo_now)
    assert len(seed_commitments) == 13
    assert slots[0].start == datetime(2027, 1, 16, 19, tzinfo=TZ)
    for slot in slots:
        assert slot.start > demo_now
        assert all(not overlaps(slot.start, slot.end, event.start, event.end,
                                settings.commute_minutes if "offsite" in (event.location_type, "offsite") else 0)
                   for event in seed_commitments if not event.all_day and event.status == "accepted")
        assert sleep_for_night(night_of(slot.start), [*seed_commitments, tentative,
                               Commitment("check", "invite", slot.start, slot.end, "offsite")], settings)[0] >= settings.floor_minutes
        assert sleep_for_night(night_of(slot.start) - timedelta(days=1), [*seed_commitments, tentative,
                               Commitment("check", "invite", slot.start, slot.end, "offsite")], settings)[0] >= settings.floor_minutes
    assert sleep_for_night(datetime(2027, 1, 16).date(), seed_commitments, settings)[0] == sleep_for_night(
        datetime(2027, 1, 16).date(), [*seed_commitments, tentative], settings)[0]


def test_no_slots_and_format_validation(seed_commitments, settings, demo_now):
    """Impossible sleep floors yield no slots and naive timestamps are rejected."""
    impossible = replace(settings, floor_minutes=1440)
    assert find_slots(120, "offsite", datetime(2027, 1, 14, 22, 30, tzinfo=TZ), seed_commitments, impossible, demo_now) == []
    assert [format_minutes(value) for value in (495, 285, 420, 30)] == ["8h 15m", "4h 45m", "7h 0m", "0h 30m"]
    with pytest.raises(ValueError, match="timezone-aware"):
        night_of(datetime(2027, 1, 14, 20))
    with pytest.raises(ValueError, match="timezone-aware"):
        find_slots(60, "home", datetime(2027, 1, 14, 12, tzinfo=TZ), [], settings, datetime(2027, 1, 14, 16))


def test_multiday_block(settings: UserSettings, demo_now: datetime) -> None:
    """An imported all-day absence blocks every covered date, end exclusive."""
    start = demo_now.replace(hour=0)
    away = Commitment("away", "holiday", start, start + timedelta(days=3), "home", all_day=True)
    slots = find_slots(60, "home", demo_now, [away], settings, demo_now)
    assert slots and all(s.start >= away.end for s in slots)
