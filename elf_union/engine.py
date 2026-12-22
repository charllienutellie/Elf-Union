"""Pure deterministic sleep calculations and safe alternative slot search."""

from datetime import date, datetime, time, timedelta
from .config import TZ
from .models import Commitment, LocationType, NightResult, NightState, Slot, UserSettings, require_aware


def travel_minutes(location_type: LocationType, settings: UserSettings) -> int:
    """Return commute time for campus/offsite events, otherwise zero."""
    return settings.commute_minutes if location_type in ("campus", "offsite") else 0


def night_of(start: datetime) -> date:
    """Return the 06:00-to-06:00 night containing a timezone-aware start."""
    require_aware(start, "start")
    local = start.astimezone(TZ)
    return local.date() if local.time() >= time(6) else local.date() - timedelta(days=1)


def format_minutes(minutes: int) -> str:
    """Format a nonnegative minute count as hours and remaining minutes."""
    hours, remainder = divmod(max(0, minutes), 60)
    return f"{hours}h {remainder}m"


def _clock(value: datetime) -> str:
    """Format a local clock time without seconds."""
    return value.astimezone(TZ).strftime("%H:%M")


def _accepted_timed(commitments: list[Commitment]) -> list[Commitment]:
    """Keep only accepted events with a real time range."""
    return [event for event in commitments if not event.all_day and event.status == "accepted"]


def sleep_for_night(night: date, commitments: list[Commitment], settings: UserSettings) -> tuple[int, list[str]]:
    """Calculate sleep opportunity and plain-language arithmetic for one night."""
    events = _accepted_timed(commitments)
    night_events = [event for event in events if night_of(event.start) == night]
    lines: list[str] = []
    if night_events:
        last = max(night_events, key=lambda event: event.end)
        travel = travel_minutes(last.location_type, settings)
        bedtime = last.end.astimezone(TZ) + timedelta(minutes=travel + settings.wind_down_minutes)
        # Compare full dates so an after-midnight finish still counts as a late night.
        if bedtime < datetime.combine(night, time(18), TZ):
            bedtime = datetime.combine(night, settings.usual_bedtime, TZ)
            lines.append(f"Bedtime: nothing in the evening, usual bedtime {_clock(bedtime)}")
        else:
            lines.append(f"Bedtime: {last.category} ends {_clock(last.end)} + {travel} min travel + {settings.wind_down_minutes} min wind-down = {_clock(bedtime)}")
    else:
        bedtime = datetime.combine(night, settings.usual_bedtime, TZ)
        lines.append(f"Bedtime: usual bedtime {_clock(bedtime)} (no timed commitments that night)")

    next_day = night + timedelta(days=1)
    morning = [event for event in events if event.start.astimezone(TZ).date() == next_day
               and time(4) <= event.start.astimezone(TZ).time() <= time(12)]
    if morning:
        first = min(morning, key=lambda event: event.start)
        travel = travel_minutes(first.location_type, settings)
        wake = first.start.astimezone(TZ) - timedelta(minutes=travel + settings.prep_minutes)
        lines.append(f"Wake: {first.category} {_clock(first.start)} - {travel} min travel - {settings.prep_minutes} min prep = {_clock(wake)}")
    else:
        wake = datetime.combine(next_day, settings.wake_free_day, TZ)
        lines.append(f"Wake: free-day wake {_clock(wake)} (no morning commitment)")
    minutes = max(0, int((wake - bedtime).total_seconds() // 60))
    lines.append(f"Sleep: {_clock(bedtime)} to {_clock(wake)} = {format_minutes(minutes)}")
    return minutes, lines


def overlaps(a_start: datetime, a_end: datetime, b_start: datetime, b_end: datetime, gap_minutes: int) -> bool:
    """Return whether two ranges overlap after applying a required gap."""
    for value in (a_start, a_end, b_start, b_end):
        require_aware(value)
    gap = timedelta(minutes=gap_minutes)
    return a_start < b_end + gap and b_start < a_end + gap


def evaluate_invite(invite_start: datetime, invite_end_or_none: datetime | None, invite_location_type: LocationType,
                    commitments: list[Commitment], settings: UserSettings, duration_guess: int | None = None) -> NightResult:
    """Measure an invite's sleep impact, conflict, and floor state."""
    require_aware(invite_start, "invite_start")
    assumed = invite_end_or_none is None
    duration = duration_guess or 120
    end = invite_end_or_none or invite_start + timedelta(minutes=duration)
    require_aware(end, "invite_end")
    target = night_of(invite_start)
    before, lines = sleep_for_night(target, commitments, settings)
    temp = Commitment("temporary-invite", "invite", invite_start, end, invite_location_type)
    after, after_lines = sleep_for_night(target, [*commitments, temp], settings)
    conflict = any(overlaps(invite_start, end, event.start, event.end, 0) for event in _accepted_timed(commitments))
    if assumed:
        lines.append(f"Assumed length: {format_minutes(duration)}")
    lines.extend(after_lines)
    if before < settings.floor_minutes:
        state: NightState = "already_short"
    elif after < settings.floor_minutes:
        state = "strike"
    elif after < settings.floor_minutes + 30:
        state = "tight"
    else:
        state = "fine"
    return NightResult(target, before, after, settings.floor_minutes, max(0, settings.floor_minutes-after), state,
                       before-after if before < settings.floor_minutes else 0, conflict, lines)


def _part(value: datetime) -> str:
    """Return the named part of day for one local start time."""
    hour = value.astimezone(TZ).hour
    return "morning" if 8 <= hour < 12 else "afternoon" if 12 <= hour < 17 else "evening"


def find_slots(duration_minutes: int, location_type: LocationType, invite_start: datetime, commitments: list[Commitment],
               settings: UserSettings, now: datetime, n: int = 5) -> list[Slot]:
    """Find safe event times, select one near each preferred daily time, then rank them."""
    require_aware(invite_start, "invite_start")
    require_aware(now, "now")
    local_now = now.astimezone(TZ)
    accepted = _accepted_timed(commitments)
    all_day = [event for event in commitments if event.all_day and event.status == "accepted"]
    preferred = {"morning": 10, "afternoon": 14, "evening": 19}
    best: dict[tuple[date, str], tuple[int, datetime]] = {}
    for day_offset in range(7):
        day = local_now.date() + timedelta(days=day_offset)
        for minute in range(8 * 60, 21 * 60 + 1, 30):
            start = datetime.combine(day, time(minute // 60, minute % 60), TZ)
            if start <= local_now:
                continue
            end = start + timedelta(minutes=duration_minutes)
            # Calendar end dates are exclusive. Check the full interval, even across midnight.
            if any(overlaps(start, end, event.start, event.end, 0) for event in all_day):
                continue
            blocked = False
            for event in accepted:
                gap = settings.commute_minutes if "offsite" in (location_type, event.location_type) else 0
                if overlaps(start, end, event.start, event.end, gap):
                    blocked = True
                    break
            if blocked:
                continue
            candidate = Commitment("candidate", "invite", start, end, location_type)
            all_events = [*commitments, candidate]
            same_sleep, _ = sleep_for_night(night_of(start), all_events, settings)
            previous_sleep, _ = sleep_for_night(night_of(start) - timedelta(days=1), all_events, settings)
            if same_sleep < settings.floor_minutes or previous_sleep < settings.floor_minutes:
                continue
            part = _part(start)
            key = (day, part)
            distance = abs(start.hour * 60 + start.minute - preferred[part] * 60)
            old = best.get(key)
            if old is None or (distance, start) < (old[0], old[1]):
                best[key] = (distance, start)
    invite_part = "evening" if invite_start.astimezone(TZ).time() >= time(17) or invite_start.astimezone(TZ).time() < time(6) else _part(invite_start)
    kept = [value[1] for value in best.values()]
    kept.sort(key=lambda start: (0 if _part(start) == invite_part else 1, start))
    slots = []
    for index, start in enumerate(kept[:max(0, n)], 1):
        end = start + timedelta(minutes=duration_minutes)
        sleep, _ = sleep_for_night(night_of(start), [*commitments, Commitment(f"slot-{index}", "invite", start, end, location_type)], settings)
        slots.append(Slot(f"S{index}", start, end, sleep))
    return slots
