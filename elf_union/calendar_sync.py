"""Read a fortnight of Google or pasted iCal events and build add-event links."""

import logging
import re
from datetime import UTC, date, datetime, time, timedelta
from threading import get_ident
from urllib.parse import quote, urlencode
from uuid import uuid4

import httpx
from dateutil.rrule import rrulestr
from icalendar import Calendar, Event

from . import config, store, texts
from .models import Commitment, LocationType


def _fetch(url: str) -> bytes:
    """Read a Google iCal feed over HTTPS without sending credentials elsewhere."""
    address = httpx.URL(url)
    if (
        address.scheme != "https"
        or address.host != "calendar.google.com"
        or address.userinfo
        or address.port is not None
        or not address.path.startswith("/calendar/ical/")
        or not address.path.endswith(".ics")
    ):
        raise ValueError("invalid_feed")

    # RULE 9: HTTPX logs even successful GET URLs. Suppress only the current
    # request's records, so simultaneous unrelated requests still log normally.
    thread = get_ident()

    def other_requests(record: logging.LogRecord) -> bool:
        """Allow records outside the private download's thread."""
        return record.thread != thread

    names = ("httpx", "httpcore.http11", "httpcore.connection", "httpcore.proxy")
    loggers = [logging.getLogger(name) for name in names]
    for logger in loggers:
        logger.addFilter(other_requests)
    try:
        response = httpx.get(address, timeout=10, follow_redirects=False)
        response.raise_for_status()
        return response.content
    finally:
        for logger in loggers:
            logger.removeFilter(other_requests)


def _instant(value: datetime | date) -> datetime:
    """Keep a series in its original zone and interpret floating dates in Singapore."""
    if not isinstance(value, datetime):
        return datetime.combine(value, time.min, config.TZ)
    return value if value.tzinfo else value.replace(tzinfo=config.TZ)


def _extra_dates(event: Event, field: str) -> set[datetime]:
    """Read all added or excluded dates, including repeated iCal fields."""
    groups = event.get(field, [])
    if not isinstance(groups, list):
        groups = [groups]
    return {_instant(item.dt) for group in groups for item in group.dts}


def _starts(event: Event, start: datetime, today: datetime, stop: datetime) -> set[datetime]:
    """Expand local recurrence starts in the half-open Singapore calendar window."""
    starts = {start} | _extra_dates(event, "RDATE")
    if "RRULE" in event:
        rule = event["RRULE"]
        if rule.get("INTERVAL", [1])[0] <= 0:
            raise ValueError("invalid_interval")
        # A date-only UNTIL means the final local day, inclusive. dateutil
        # expects a UTC end for a timezone-aware series.
        if "UNTIL" in rule:
            rule["UNTIL"] = [_instant(rule["UNTIL"][0]).astimezone(UTC)]
        series = rrulestr(rule.to_ical().decode("ascii"), dtstart=start)
        starts.update(series.between(today, stop, inc=True))
    starts -= _extra_dates(event, "EXDATE")
    return {value for value in starts if today <= value < stop}


def _label(summary: str) -> str:
    """Return a short single-line label without links, including private feeds."""
    # RULE 9: a calendar summary can itself contain a private iCal link.
    plain = re.sub(r"https?://\S+", "", summary, flags=re.IGNORECASE)
    return " ".join(plain.split())[:60]


def _category(title: str) -> str:
    """Map known calendar labels to broad categories, leaving unknown events fixed."""
    words = set(re.findall(r"\w+", title.casefold()))
    for category in ("lecture", "tutorial", "cca", "work", "family", "study", "project",
                     "social", "meal", "supper", "lunch", "dinner", "meeting"):
        if category in words:
            return category
    return "event"


def _location(event: Event) -> LocationType:
    """Keep only the travel category, using campus when the place is unknown."""
    place = str(event.get("LOCATION", "")).strip().casefold()
    if place in ("online", "zoom", "google meet") or "meet.google.com/" in place:
        return "online"
    if place == "home":
        return "home"
    if place == "offsite":
        return "offsite"
    return "campus"


def _parse(data: bytes) -> list[Commitment]:
    """Convert VEVENTs to structured commitments for today and the next 13 days."""
    calendar = Calendar.from_ical(data)
    if calendar.name != "VCALENDAR":
        raise ValueError("invalid_calendar")
    today = datetime.combine(config.clock().date(), time.min, config.TZ)
    stop = today + timedelta(days=14)
    events = calendar.walk("VEVENT")
    # A changed or cancelled instance replaces one start in the parent series.
    overrides = {
        (event.get("UID"), _instant(event.decoded("RECURRENCE-ID")))
        for event in events if "RECURRENCE-ID" in event
    }
    commitments = []
    for event in events:
        status = str(event.get("STATUS", "")).upper()
        if status == "CANCELLED":
            continue
        raw_start = event.decoded("DTSTART")
        start = _instant(raw_start)
        all_day = not isinstance(raw_start, datetime)
        if "DTEND" in event:
            duration = _instant(event.decoded("DTEND")) - start
        elif "DURATION" in event:
            duration = event.decoded("DURATION")
        elif all_day:
            duration = timedelta(days=1)
        else:
            # RULE 7: a zero-length reminder has no busy interval to infer.
            continue
        if duration <= timedelta(0):
            continue
        # RULE 6: discard notes, attendees, addresses, and the external UID.
        title = _label(str(event.get("SUMMARY", "")))
        for occurrence in sorted(_starts(event, start, today, stop)):
            if "RECURRENCE-ID" not in event and (event.get("UID"), occurrence) in overrides:
                continue
            commitments.append(Commitment(
                id=uuid4().hex, title=title, category=_category(title),
                start=occurrence.astimezone(config.TZ),
                end=(occurrence + duration).astimezone(config.TZ), all_day=all_day,
                location_type=_location(event), source="google",
                status="tentative" if status == "TENTATIVE" else "accepted",
            ))
    return commitments


def import_counts(url_or_text: str, user_id: str) -> tuple[int, int]:
    """Read a URL or pasted calendar and return added and duplicate event counts."""
    value = url_or_text.strip().lstrip("\ufeff")
    url = None if value.upper().startswith("BEGIN:VCALENDAR") else value
    try:
        data = _fetch(url) if url is not None else value.encode("utf-8")
        events = _parse(data)
    except Exception:
        # RULE 9: HTTP and parser errors can contain the private URL or feed.
        # Raise outside the handler so the original exception is never chained.
        events = None
    if events is None:
        raise ValueError("calendar_failed")
    imported = store.import_events(user_id, events, url)
    return imported, len(events) - imported


def import_ical(url_or_text: str, user_id: str) -> int:
    """Return just the number of events newly added for this calendar owner."""
    imported, _ = import_counts(url_or_text, user_id)
    return imported


def gcal_add_link(event: Commitment) -> str:
    """Build a Singapore Google template link that the user can choose to save."""
    date_format = "%Y%m%d" if event.all_day else "%Y%m%dT%H%M%S"
    dates = "/".join(value.astimezone(config.TZ).strftime(date_format)
                     for value in (event.start, event.end))
    # RULE 9: the app prepares a link and never writes to Google Calendar.
    fields = {
        "action": "TEMPLATE", "text": _label(event.title) or event.category,
        "dates": dates, "ctz": config.TZ.key, "details": texts.GCAL_DETAILS,
        "location": event.location_type,
    }
    return "https://calendar.google.com/calendar/render?" + urlencode(fields, quote_via=quote)
