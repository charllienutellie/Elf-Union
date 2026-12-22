"""Shared extraction, deterministic evaluation, decision, and validation pipeline."""

from dataclasses import dataclass, replace
from datetime import datetime
import re
from .ai import AIClient
from .config import TZ, get_settings
from .engine import evaluate_invite, find_slots, format_minutes
from .logging_setup import get_logger, log_stage, new_correlation_id
from .models import Decision, Invite, NightResult, Slot
from .store import get_settings as load_user_settings, list_commitments
from .texts import (accept_pip_line, ask_pip_line, category_time_question, decline_pip_line,
                    fallback_accept_reply, fallback_decline, fallback_question, go_enjoy_line,
                    grievance_line, missing_time_pip, missing_time_why, slot_label,
                    slot_pip_line, slot_reply_text, counter_pip_line)
from .validate import validate_decision

LOGGER = get_logger(__name__)


@dataclass(frozen=True)
class PipelineResult:
    """One invite's structured fields, engine result, approved slots, and decision."""
    invite: Invite
    night: NightResult | None
    slots: list[Slot]
    decision: Decision
    why_text: str


def understand(text: str, sent_at: datetime | None, user: str, ai: AIClient) -> Invite:
    """Extract an invite while logging stage names only."""
    correlation_id = new_correlation_id()
    log_stage(LOGGER, "invite_received", correlation_id, user=user)
    result = ai.extract_invite(text, sent_at, get_settings().demo_now or datetime.now(TZ))
    log_stage(LOGGER, "extraction_done", correlation_id, has_start=result.start is not None)
    return result


def _why_text(night: NightResult, slots: list[Slot]) -> str:
    """Build the private explanation from engine breakdown and candidate slots."""
    lines = [*night.breakdown, "", "Slots checked:"]
    if slots:
        lines.extend(f"{slot.id}: {slot.start:%a %d %b %H:%M} to {slot.end:%H:%M} ({format_minutes(slot.sleep_that_night_minutes)} sleep)" for slot in slots)
    else:
        lines.append("No safe times found in the next seven days.")
    return "\n".join(lines)


_WEEKDAYS = {
    "mon": 0, "monday": 0, "tue": 1, "tues": 1, "tuesday": 1,
    "wed": 2, "wednesday": 2, "thu": 3, "thur": 3, "thurs": 3, "thursday": 3,
    "fri": 4, "friday": 4, "sat": 5, "saturday": 5, "sun": 6, "sunday": 6,
}
_MONTHS = {"jan": 1, "january": 1, "feb": 2, "february": 2, "mar": 3, "march": 3,
           "apr": 4, "april": 4, "may": 5, "jun": 6, "june": 6, "jul": 7, "july": 7,
           "aug": 8, "august": 8, "sep": 9, "sept": 9, "september": 9, "oct": 10,
           "october": 10, "nov": 11, "november": 11, "dec": 12, "december": 12}
_MONTH_WORD = "jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?"


def _date_tokens(text: str) -> tuple[list[tuple[int, int, int | None]], str]:
    """Find day-month dates and return text with dates removed before time scanning."""
    tokens: list[tuple[int, int, int | None]] = []
    month_first = re.compile(rf"\b(?P<month>{_MONTH_WORD})\s+(?P<day>\d{{1,2}})(?:,?\s+(?P<year>\d{{4}}))?\b", re.IGNORECASE)
    day_first = re.compile(rf"\b(?P<day>\d{{1,2}})\s+(?P<month>{_MONTH_WORD})(?:,?\s+(?P<year>\d{{4}}))?\b", re.IGNORECASE)
    numeric = re.compile(r"\b(?P<day>\d{1,2})/(?P<month>\d{1,2})(?:/(?P<year>\d{2,4}))?\b")
    cleaned = text
    for pattern in (month_first, day_first, numeric):
        def collect(match: re.Match[str]) -> str:
            """Save a recognized day-month tuple while removing its digits from time scan."""
            month_text = match.group("month").lower()
            month = int(month_text) if month_text.isdigit() else _MONTHS[month_text]
            year_text = match.group("year")
            year = int(year_text) if year_text else None
            if year is not None and year < 100:
                year += 2000
            tokens.append((int(match.group("day")), month, year))
            return " "
        cleaned = pattern.sub(collect, cleaned)
    return tokens, cleaned


def _time_values(text: str) -> list[set[int]]:
    """Find explicit or colon-formatted clock times as minute-of-day values."""
    values: list[set[int]] = []
    covered: list[tuple[int, int]] = []
    explicit = re.compile(r"(?<!\w)(?P<hour>\d{1,2})(?::(?P<minute>\d{2}))?\s*(?P<period>a\.?m\.?|p\.?m\.?)(?!\w)", re.IGNORECASE)
    for match in explicit.finditer(text):
        hour = int(match.group("hour")) % 12
        if match.group("period").lower().startswith("p"):
            hour += 12
        minute = int(match.group("minute") or 0)
        values.append({hour * 60 + minute})
        covered.append(match.span())
    bare = re.compile(r"(?<![\w/])(?P<hour>\d{1,2}):(?P<minute>[0-5]\d)(?!\w)")
    for match in bare.finditer(text):
        if any(start <= match.start() and match.end() <= end for start, end in covered):
            continue
        hour = int(match.group("hour"))
        minute = int(match.group("minute"))
        possible = {hour * 60 + minute}
        if 1 <= hour <= 12:
            possible.add((hour % 12 + 12) * 60 + minute)
        values.append(possible)
    return values


def _has_temporal_mismatch(text: str, weekdays: set[int], dates: set[tuple[int, int, int]], times: set[int]) -> bool:
    """Check every model-written weekday, date, and clock time against allowed values."""
    found_weekdays = [value for word, value in _WEEKDAYS.items() if re.search(rf"\b{word}\b", text, re.IGNORECASE)]
    date_tokens, without_dates = _date_tokens(text)
    found_times = _time_values(without_dates)
    if any(value not in weekdays for value in found_weekdays):
        return True
    if any(not any(day == allowed_day and month == allowed_month and (year is None or year == allowed_year)
                   for allowed_day, allowed_month, allowed_year in dates)
           for day, month, year in date_tokens):
        return True
    return any(not (possible & times) for possible in found_times)


def _date_guard(decision: Decision, invite: Invite, slots: list[Slot], correlation_id: str) -> Decision:
    """Replace model-written date or time claims unless they match engine data."""
    result = decision.model_copy(deep=True)
    chosen = next((slot for slot in slots if slot.id == result.slot_id), None)
    if chosen is not None:
        start = chosen.start
        allowed_weekdays = {start.weekday()}
        allowed_dates = {(start.day, start.month, start.year)}
        allowed_times = {start.hour * 60 + start.minute, chosen.end.hour * 60 + chosen.end.minute}
        valid = all(not _has_temporal_mismatch(text, allowed_weekdays, allowed_dates, allowed_times)
                    for text in (result.pip_line, result.reply_text))
        if not valid:
            # RULE 1: user-visible counter-offer date and time come from the engine Slot.
            label = slot_label(chosen)
            result.pip_line = slot_pip_line(label)
            result.reply_text = slot_reply_text(result.tone, label)
            log_stage(LOGGER, "date_guard_corrected", correlation_id, corrections=1)
        return result

    allowed_weekdays: set[int] = set()
    allowed_dates: set[tuple[int, int, int]] = set()
    allowed_times: set[int] = set()
    for value in (invite.start, invite.end):
        if value is not None:
            allowed_weekdays.add(value.weekday())
            allowed_dates.add((value.day, value.month, value.year))
            allowed_times.add(value.hour * 60 + value.minute)
    if any(_has_temporal_mismatch(text, allowed_weekdays, allowed_dates, allowed_times)
           for text in (result.pip_line, result.reply_text)):
        # Keep fallback language short and date-free when the model adds unverified details.
        if result.action == "accept":
            result.pip_line = go_enjoy_line()
            result.reply_text = fallback_accept_reply()
        elif result.action == "ask":
            result.pip_line = fallback_question()
            result.reply_text = ""
        else:
            result.pip_line = grievance_line()
            result.reply_text = fallback_decline()
        log_stage(LOGGER, "date_guard_corrected", correlation_id, corrections=1)
    return result


_SCHOOL_WORK_CATEGORIES = {"lecture", "tutorial", "class", "lab", "exam", "test", "work", "shift",
                           "meeting", "project", "cca", "training"}
_FIRST_PERSON_REPLY = re.compile(
    r"\b(?:i\s+can|i\s+can't|i\s+cannot|i['’]m\s+free|i\s+am\s+free|i['’]ll\s+be\s+there|"
    r"thanks\s+for\s+the\s+invite|count\s+me\s+in)\b",
    re.IGNORECASE,
)


def _ask_guard(result: PipelineResult, correlation_id: str) -> PipelineResult:
    """Resolve non-school asks when only assumed duration or compulsory status is missing."""
    missing = set(result.invite.missing)
    if (result.decision.action != "ask" or not missing or
            not missing <= {"compulsory", "duration"}):
        return result
    if result.invite.category.strip().lower() in _SCHOOL_WORK_CATEGORIES or result.night is None:
        return result

    decision = result.decision.model_copy(deep=True)
    if result.night.state in {"fine", "tight"}:
        decision.action = "accept"
        decision.slot_id = None
        decision.pip_line = go_enjoy_line()
        decision.reply_text = fallback_accept_reply()
    elif result.slots:
        slot = result.slots[0]
        label = slot_label(slot)
        decision.action = "decline_counter"
        decision.slot_id = slot.id
        decision.pip_line = slot_pip_line(label)
        decision.reply_text = slot_reply_text(decision.tone, label)
    else:
        decision.action = "decline"
        decision.slot_id = None
        decision.pip_line = grievance_line()
        decision.reply_text = fallback_decline()
    decision.question = None
    decision.question_options = []
    log_stage(LOGGER, "ask_guard_corrected", correlation_id, corrections=1)
    return replace(result, decision=decision)


def _missing_time_guard(result: PipelineResult, correlation_id: str) -> PipelineResult:
    """Require date and time before using an engine result or showing its sleep math."""
    if result.invite.start is not None and not ({"date", "time"} & set(result.invite.missing)):
        return result
    decision = result.decision.model_copy(deep=True)
    decision.action = "ask"
    decision.slot_id = None
    decision.question = category_time_question(result.invite.category)
    decision.question_options = ["Morning", "Afternoon", "Evening"]
    decision.pip_line = missing_time_pip()
    decision.reply_text = ""
    decision.reason = "The event date or time is missing."
    changed = decision != result.decision or result.why_text != missing_time_why()
    if changed:
        log_stage(LOGGER, "missing_time_guard", correlation_id, corrections=1)
    return replace(result, decision=decision, why_text=missing_time_why())


def _voice_guard(result: PipelineResult, correlation_id: str) -> PipelineResult:
    """Keep Pip's private line in Pip's voice while leaving the user's reply draft alone."""
    if not _FIRST_PERSON_REPLY.search(result.decision.pip_line):
        return result
    decision = result.decision.model_copy(deep=True)
    if result.night is None:
        decision.pip_line = ask_pip_line(decision.question or fallback_question())
    else:
        sleep_after = format_minutes(result.night.sleep_after_minutes)
        if decision.action == "accept":
            decision.pip_line = accept_pip_line(sleep_after)
        elif decision.action == "decline_counter":
            sleep_before = format_minutes(result.night.sleep_before_minutes)
            slot = next((item for item in result.slots if item.id == decision.slot_id), None)
            if slot is not None:
                decision.pip_line = counter_pip_line(sleep_after, sleep_before, slot_label(slot))
            else:
                decision.pip_line = decline_pip_line(sleep_after)
        elif decision.action == "decline":
            decision.pip_line = decline_pip_line(sleep_after)
        else:
            decision.pip_line = ask_pip_line(decision.question or fallback_question())
    log_stage(LOGGER, "voice_guard_corrected", correlation_id, corrections=1)
    return replace(result, decision=decision)


def check_and_decide(invite: Invite, user: str, ai: AIClient, now: datetime, tone: str = "friend",
                     user_override: bool = False) -> PipelineResult:
    """Evaluate a confirmed invite, ask the AI to choose, then validate its decision."""
    correlation_id = new_correlation_id()
    if invite.start is None:
        decision = Decision(action="ask", slot_id=None, question=fallback_question(), question_options=[], tone=tone,
                            pip_line="I need one detail before I can check.", reply_text="",
                            reason="The event date or time is missing.")
        result = PipelineResult(invite, None, [], decision, "A date and time are needed before I can check this event.")
        result = _missing_time_guard(result, correlation_id)
        return _voice_guard(result, correlation_id)
    settings = load_user_settings(user, get_settings().db_path)
    commitments = list_commitments(user, get_settings().db_path)
    night = evaluate_invite(invite.start, invite.end, invite.location_type, commitments, settings, invite.duration_minutes_guess)
    duration = int((invite.end - invite.start).total_seconds() // 60) if invite.end else invite.duration_minutes_guess or 120
    slots = find_slots(duration, invite.location_type, invite.start, commitments, settings, now)
    log_stage(LOGGER, "engine_done", correlation_id, state=night.state, slot_count=len(slots))
    decision = ai.decide(invite, night, slots, settings, tone)
    decision = validate_decision(decision, night, slots, user_override)
    log_stage(LOGGER, "decision_validated", correlation_id, action=decision.action)
    decision = _date_guard(decision, invite, slots, correlation_id)
    result = PipelineResult(invite, night, slots, decision, _why_text(night, slots))
    result = _ask_guard(result, correlation_id)
    result = _missing_time_guard(result, correlation_id)
    return _voice_guard(result, correlation_id)
