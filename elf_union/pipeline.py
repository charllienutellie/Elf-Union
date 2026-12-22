"""Shared extraction, deterministic evaluation, decision, and validation pipeline."""

from dataclasses import dataclass
from datetime import datetime, timedelta
from .ai import AIClient
from .config import TZ, get_settings
from .engine import evaluate_invite, find_slots, format_minutes
from .logging_setup import get_logger, log_stage, new_correlation_id
from .models import Decision, Invite, NightResult, Slot
from .store import get_settings as load_user_settings, list_commitments
from .texts import fallback_question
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


def check_and_decide(invite: Invite, user: str, ai: AIClient, now: datetime, tone: str = "friend",
                     user_override: bool = False) -> PipelineResult:
    """Evaluate a confirmed invite, ask the AI to choose, then validate its decision."""
    if invite.start is None:
        decision = Decision(action="ask", slot_id=None, question=fallback_question(), question_options=[], tone=tone,
                            pip_line="I need one detail before I can check.", reply_text="",
                            reason="The event date or time is missing.")
        return PipelineResult(invite, None, [], decision, "A date and time are needed before I can check this event.")
    settings = load_user_settings(user, get_settings().db_path)
    commitments = list_commitments(user, get_settings().db_path)
    night = evaluate_invite(invite.start, invite.end, invite.location_type, commitments, settings, invite.duration_minutes_guess)
    duration = int((invite.end - invite.start).total_seconds() // 60) if invite.end else invite.duration_minutes_guess or 120
    slots = find_slots(duration, invite.location_type, invite.start, commitments, settings, now)
    correlation_id = new_correlation_id()
    log_stage(LOGGER, "engine_done", correlation_id, state=night.state, slot_count=len(slots))
    decision = ai.decide(invite, night, slots, settings, tone)
    decision = validate_decision(decision, night, slots, user_override)
    log_stage(LOGGER, "decision_validated", correlation_id, action=decision.action)
    return PipelineResult(invite, night, slots, decision, _why_text(night, slots))
