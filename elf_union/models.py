"""Typed event and AI data models shared across the Elf Union pipeline."""

from dataclasses import dataclass
from datetime import date, datetime, time
from typing import Literal
from pydantic import BaseModel, Field

LocationType = Literal["campus", "offsite", "home", "online"]
NightState = Literal["fine", "tight", "strike", "already_short"]


def require_aware(value: datetime, field_name: str = "datetime") -> None:
    """Raise a clear error when a timestamp has no timezone information."""
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{field_name} must be timezone-aware (Asia/Singapore)")


@dataclass(frozen=True)
class UserSettings:
    """Sleep preferences used by the deterministic engine."""
    floor_minutes: int = 420
    commute_minutes: int = 60
    wake_free_day: time = time(9, 0)
    usual_bedtime: time = time(23, 0)
    wind_down_minutes: int = 30
    prep_minutes: int = 45


@dataclass(frozen=True)
class Commitment:
    """Structured calendar event; it never contains the original message."""
    id: str
    category: str
    start: datetime
    end: datetime
    location_type: LocationType
    all_day: bool = False
    status: Literal["accepted", "tentative"] = "accepted"
    source: str = "seed"
    title: str = ""


@dataclass(frozen=True)
class NightResult:
    """Engine outcome before and after a proposed invite."""
    night_of: date
    sleep_before_minutes: int
    sleep_after_minutes: int
    floor_minutes: int
    shortfall_minutes: int
    state: NightState
    extra_loss_minutes: int
    conflict: bool
    breakdown: list[str]


@dataclass(frozen=True)
class Slot:
    """An engine-approved alternative event time."""
    id: str
    start: datetime
    end: datetime
    sleep_that_night_minutes: int


class Invite(BaseModel):
    """Structured event details returned by a future AI extraction step."""
    category: str
    start: datetime | None
    end: datetime | None
    duration_minutes_guess: int | None
    location_label: str
    location_type: LocationType
    formality: Literal["casual", "formal"]
    compulsory: Literal["yes", "no", "unknown"]
    confidence: float = Field(ge=0, le=1)
    missing: list[Literal["date", "time", "duration", "compulsory"]]
    summary_for_confirm: str


class Decision(BaseModel):
    """Structured response selected by a future AI decision step."""
    action: Literal["accept", "decline_counter", "decline", "ask"]
    slot_id: str | None
    question: str | None
    question_options: list[str] = Field(max_length=3)
    tone: Literal["friend", "formal"]
    pip_line: str
    reply_text: str
    reason: str


class DayReview(BaseModel):
    """Private advice for tomorrow. Only game.py owns the score and label."""

    verdict_line: str
    tip: str
    chosen_move_id: str | None
