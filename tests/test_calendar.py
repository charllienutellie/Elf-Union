"""Exercise read-only calendar import and Google templates with no network."""

import logging
from datetime import datetime, timedelta
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import httpx
import pytest

from elf_union import calendar_sync, config, store
from elf_union.models import Commitment


@pytest.fixture(autouse=True)
def isolated_week(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Give every test its own database and the Thursday demo clock."""
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("ELF_DB_PATH", str(tmp_path / "calendar.db"))
    monkeypatch.setenv("ELF_DEMO_NOW", "2027-01-14T16:00:00+08:00")


def calendar(*events: str) -> str:
    """Wrap VEVENT fields in an offline calendar for import."""
    body = "".join(f"BEGIN:VEVENT\n{fields}\nEND:VEVENT\n" for fields in events)
    return f"BEGIN:VCALENDAR\nVERSION:2.0\n{body}END:VCALENDAR"


def test_demo_matches_seed_and_reimport_adds_nothing(monkeypatch: pytest.MonkeyPatch) -> None:
    """Start on Monday to compare the full 13-event demo against the seed."""
    monkeypatch.setenv("ELF_DEMO_NOW", "2027-01-11T00:00:00+08:00")
    demo = (config.ROOT / "data/demo_calendar.ics").read_text(encoding="utf-8")
    store.load_seed_week("seeded")
    assert calendar_sync.import_counts(demo, "new") == (13, 0)
    assert calendar_sync.import_ical(demo, "new") == 0
    assert calendar_sync.import_counts(demo, "seeded") == (0, 13)
    assert not store.calendar_connected("new")
    imported = store.list_commitments("new")
    assert {e.source for e in imported} == {"google"}
    assert sorted((e.title.casefold(), e.start, e.end, e.location_type) for e in imported) == sorted(
        (e.category, e.start, e.end, e.location_type) for e in store.list_commitments("seeded")
    )
    assert all(e.category == e.title.casefold() for e in imported)


def test_demo_clock_skips_only_in_window_duplicates() -> None:
    """Thursday has seven seeded events ahead, including Thursday morning."""
    demo = (config.ROOT / "data/demo_calendar.ics").read_text(encoding="utf-8")
    store.reset_demo("demo")
    assert calendar_sync.import_counts(demo, "demo") == (0, 7)


def test_title_and_five_minute_deduplication() -> None:
    """Case differences and a five-minute shift match, a six-minute shift stays."""
    start = config.clock()
    store.add_commitment("user", Commitment(
        "id", "work", start, start + timedelta(hours=1), "campus", title="Work",
    ))
    feed = calendar(
        "SUMMARY:WORK\nDTSTART:20270114T160500\nDURATION:PT1H",
        "SUMMARY:work\nDTSTART:20270114T160600\nDURATION:PT1H",
        "SUMMARY:Study\nDTSTART:20270114T160000\nDURATION:PT1H",
        "SUMMARY:study\nDTSTART:20270114T160100\nDURATION:PT1H",
    )
    assert calendar_sync.import_counts(feed, "user") == (2, 2)
    assert sorted(e.start.minute for e in store.list_commitments("user")) == [0, 0, 6]


def test_recurrence_is_bounded_and_honours_exceptions() -> None:
    """Include today, exclude day 14 and respect cancellations and moved meetings."""
    feed = calendar(
        "UID:series\nSUMMARY:Study\nDTSTART:20270101T010000Z\nDURATION:PT1H\n"
        "RRULE:FREQ=WEEKLY;BYDAY=TH,WE\nEXDATE:20270120T010000Z\nRDATE:20270115T010000Z",
        "UID:series\nRECURRENCE-ID:20270121T010000Z\nSTATUS:CANCELLED",
        "UID:series\nRECURRENCE-ID:20270127T010000Z\nSUMMARY:Study\n"
        "DTSTART;TZID=Asia/Tokyo:20270127T120000\nDURATION:PT1H\nLOCATION:Online",
    )
    assert calendar_sync.import_ical(feed, "user") == 3
    events = sorted(store.list_commitments("user"), key=lambda e: e.start)
    assert [(e.start.day, e.start.hour) for e in events] == [(14, 9), (15, 9), (27, 11)]
    assert [e.location_type for e in events] == ["campus", "campus", "online"]


def test_all_day_and_short_title() -> None:
    """All-day dates stay local and use the exclusive end date."""
    feed = calendar(
        "SUMMARY:" + "a" * 70 + "\nDTSTART;VALUE=DATE:20270113\nRRULE:FREQ=DAILY;UNTIL=20270115",
        "SUMMARY:Break\nDTSTART;VALUE=DATE:20270117\nDTEND;VALUE=DATE:20270119",
    )
    assert calendar_sync.import_ical(feed, "user") == 3
    events = sorted(store.list_commitments("user"), key=lambda e: e.start)
    assert all(e.all_day and e.start.hour == 0 and len(e.title) <= 60 for e in events)
    assert [(e.start.day, e.end.day) for e in events] == [(14, 15), (15, 16), (17, 19)]
    query = parse_qs(urlsplit(calendar_sync.gcal_add_link(events[-1])).query)
    assert query["dates"] == ["20270117/20270119"]


def test_private_calendar_address_in_summary_never_becomes_an_event_label() -> None:
    """Even a feed accidentally pasted as a summary must not reappear in the UI."""
    feed = calendar(
        "SUMMARY:Study https://calendar.google.com/calendar/ical/mock.ics\n"
        "DTSTART:20270115T110000\nDURATION:PT2H",
    )
    assert calendar_sync.import_ical(feed, "user") == 1
    [event] = store.list_commitments("user")
    assert event.title == "Study"


def test_invalid_calendar_does_not_save_partial_events() -> None:
    """Reject invalid recurrence intervals and hide malformed feed contents."""
    feed = calendar(
        "SUMMARY:Lecture\nDTSTART:20270115T100000\nDURATION:PT1H",
        "SUMMARY:Private notes\nDTSTART:20270116T110000\nDURATION:PT2H\n"
        "RRULE:FREQ=DAILY;INTERVAL=0",
    )
    with pytest.raises(ValueError, match="calendar_failed") as error:
        calendar_sync.import_ical(feed, "user")
    assert error.value.__context__ is None
    assert store.list_commitments("user") == []


@pytest.mark.parametrize("status", [200, 302, 404])
def test_google_import_is_read_only_and_private(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture, status: int,
) -> None:
    """Exercise HTTPX's real logging and response handling with a fake transport."""
    caplog.set_level(logging.DEBUG)
    calls: list[httpx.Request] = []
    marker = "mock-feed-marker"
    url = f"https://calendar.google.com/calendar/ical/example/{marker}/basic.ics"

    def receive(self: httpx.HTTPTransport, request: httpx.Request) -> httpx.Response:
        """Collect the outgoing request locally and simulate Google's response."""
        calls.append(request)
        return httpx.Response(status, headers={"Location": "https://example.invalid"},
                              text=calendar("SUMMARY:Lecture\nDTSTART:20270115T100000\nDURATION:PT2H"))

    monkeypatch.setattr(httpx.HTTPTransport, "handle_request", receive)
    if status == 200:
        assert calendar_sync.import_ical(url, "user") == 1
    else:
        with pytest.raises(ValueError) as error:
            calendar_sync.import_ical(url, "user")
        assert marker not in str(error.value)
    assert len(calls) == 1 and calls[0].method == "GET"
    assert calls[0].extensions["timeout"]["read"] == 10
    assert store.calendar_connected("user") == (status == 200)
    assert marker not in caplog.text


@pytest.mark.parametrize("value", [
    "malformed calendar", "http://calendar.google.com/calendar/ical/mock.ics",
    "https://example.invalid/mock.ics", "https://calendar.google.com:1234/calendar/ical/mock.ics",
    "https://user@calendar.google.com/calendar/ical/mock.ics",
])
def test_invalid_inputs_never_fetch_or_connect(value: str, monkeypatch: pytest.MonkeyPatch) -> None:
    """Reject untrusted inputs before any external request or storage."""
    def reject(self: httpx.HTTPTransport, request: httpx.Request) -> httpx.Response:
        """Fail the test if HTTPX receives an unsafe request."""
        pytest.fail("Unexpected request")

    monkeypatch.setattr(httpx.HTTPTransport, "handle_request", reject)
    with pytest.raises(ValueError):
        calendar_sync.import_ical(value, "user")
    assert not store.calendar_connected("user")


def test_gcal_link_encodes_fields_and_uses_singapore_time() -> None:
    """The link pre-fills an overnight event including punctuation and Unicode."""
    start = datetime.fromisoformat("2027-01-14T14:30:00+00:00")
    event = Commitment("id", "supper", start, start + timedelta(hours=2), "offsite",
                       title="R&D + 茶 #1")
    link = calendar_sync.gcal_add_link(event)
    assert link.startswith("https://calendar.google.com/calendar/render?")
    assert "Added%20by%20Elf%20Union" in link
    assert parse_qs(urlsplit(link).query) == {
        "action": ["TEMPLATE"], "text": ["R&D + 茶 #1"],
        "dates": ["20270114T223000/20270115T003000"],
        "ctz": ["Asia/Singapore"], "details": ["Added by Elf Union"], "location": ["offsite"],
    }

def test_export_with_bom_and_windows_lines() -> None:
    """An exported calendar uploaded twice only adds the event once."""
    data = calendar("UID:lesson\nDTSTART:20270115T090000\nDTEND:20270115T100000\nSUMMARY:Class")
    exported = "\ufeff" + data.replace("\n", "\r\n")
    assert calendar_sync.import_counts(exported, "student") == (1, 0)
    assert calendar_sync.import_counts(exported, "student") == (0, 1)
