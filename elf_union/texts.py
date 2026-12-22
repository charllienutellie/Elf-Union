"""Central home for user-facing confirmations, decisions, and safe fallbacks."""

from .models import Slot


def confirm_card(invite) -> str:
    """Format the extracted invite summary for a confirmation screen."""
    return f"Here's what I got:\n{invite.summary_for_confirm}"


def grievance_line() -> str:
    """Return Pip's private warning when an event would break the sleep floor."""
    return "Pip says this one puts you over capacity."


def go_enjoy_line() -> str:
    """Return the friendly fine-or-tight verdict."""
    return "Go, enjoy! Pip has checked your week."


def fallback_decline() -> str:
    """Return a truthful reusable decline with no invented excuse or sleep figure."""
    return "Thanks for asking! I can't make it this time, but hope you have fun."


def fallback_question() -> str:
    """Return one short clarification when a model question is missing."""
    return "What day and time is it?"


def notice_text() -> str:
    """Return the short headline used by the optional grievance image."""
    return "Member is over capacity tonight."


def error_message() -> str:
    """Return a friendly generic error without exposing technical details."""
    return "Pip hit a little snag. Please try again."


def slot_label(slot: Slot) -> str:
    """Build a weekday, date, and 12-hour start-time label from an engine slot."""
    start = slot.start
    hour = start.hour % 12 or 12
    minute = f":{start.minute:02d}" if start.minute else ""
    period = "am" if start.hour < 12 else "pm"
    return f"{start:%a %d %b}, {hour}{minute}{period}"


def slot_reply_text(tone: str, label: str) -> str:
    """Build a short, date-safe reply using a verified engine slot label."""
    if tone == "formal":
        return f"Sorry, I can't make it tonight. Would {label} work instead?"
    return f"Can't make tonight, but I'm free {label} if you're up for it!"


def slot_pip_line(label: str) -> str:
    """Build Pip's private explanation using a verified engine slot label."""
    return f"That's past your sleep floor tonight. {label} keeps you rested. Want me to suggest that?"


def fallback_accept_reply() -> str:
    """Return a simple acceptance draft with no unverified date or time."""
    return "Sure, sounds good to me!"


def category_time_question(category: str) -> str:
    """Ask for an event's day and time using its category label."""
    event_name = category.strip() or "event"
    return f"What day and time is the {event_name}?"


def missing_time_why() -> str:
    """Explain why sleep was not checked when the invite time is incomplete."""
    return "Pip needs the date and time before checking your sleep."


def missing_time_pip() -> str:
    """Give Pip a short private line when event timing is incomplete."""
    return "Pip needs the date and time before checking your sleep."


def accept_pip_line(sleep_after: str) -> str:
    """Build Pip's safe acceptance line using an engine-formatted sleep value."""
    return f"Go, enjoy! You'll still get {sleep_after} tonight."


def counter_pip_line(sleep_after: str, sleep_before: str, label: str) -> str:
    """Build Pip's counter-offer line from engine sleep values and a slot label."""
    return f"That's past your sleep floor tonight ({sleep_after} instead of {sleep_before}). {label} keeps you rested."


def decline_pip_line(sleep_after: str) -> str:
    """Build Pip's decline line from the engine's sleep-after value."""
    return f"That would leave you with {sleep_after} tonight. Want me to draft a polite no?"


def ask_pip_line(question: str) -> str:
    """Build Pip's private clarification line from the chosen question."""
    return f"Quick check before I decide: {question}"


ASK_DETAIL = {
    "date": "When does it start? Enter the date and time with the Singapore offset +08:00.",
    "time": "When does it start? Enter the date and time with the Singapore offset +08:00.",
    "duration": "How many minutes will it last?",
    "compulsory": "Do you have to attend?",
}
YES_NO = ["Yes", "No"]
COUNTER = "I can't make it then. Would {slot} work instead?"
ACCEPT = "Sounds good, see you then!"
UNAVAILABLE = "This item is unavailable."
LEVEL_LOCKED = "Reach the required level first."
LOW_BALANCE = "You need more coins."
NOT_OWNED = "Unlock this item first."
ALREADY_OWNED = "You already own this item."
REVIEW_VERDICT = "Here's how tomorrow looks."
REVIEW_TIP = "Leave room to rest when you can."
REVIEW_MOVE_TIP = "Try moving a flexible plan to the suggested time."
MOVE_LABEL = "Move {name} to {day:%a} {time}"

GCAL_DETAILS = "Added by Elf Union"
STALE = "Your week changed. Check again."
ERROR = "Couldn't complete that. Please check the details and try again."
LABELS = ("Nice", "Borderline", "Naughty")
SLEEP_LINE = "{mark} Sleep {day:%A} night {sleep} (floor {floor})"
BREAK_LINE = "✗ {name} {start}–{end} with no break"
BREAK_OK = "✓ Regular breaks"
DINNER = ("! No dinner gap between 5pm and 9pm", "✓ Time for dinner")
BOOKED = ("✓ {hours} booked: within your limit", "✗ {hours} booked: over your limit")

ERROR_MESSAGES = {
    "not_enough_coins": LOW_BALANCE, "level_too_low": LEVEL_LOCKED,
    "not_available": UNAVAILABLE, "already_owned": ALREADY_OWNED, "not_owned": NOT_OWNED,
    "slot_required": "Keep a companion and background equipped.", "bad_request": ERROR,
    "ai_unavailable": "Pip couldn't check that just now. Please try again.",
    "calendar_failed": "Couldn't import that calendar. Check the link or file.",
}
FORMAL = {
    "accept": "Thank you for the invitation. I'll be there.",
    "decline": "Thank you for asking. Unfortunately I can't make it.",
    "decline_counter": "Unfortunately I can't make it then. Would {slot} work instead?",
    "ask": "",
}
NIGHT = "{day:%A} night"
NOTICE_LOCAL = "ELF UNION  ·  NORTH POLE LOCAL"
NOTICE_STAMP = "OFFICIAL GRIEVANCE NOTICE"
NOTICE_HEAD = "Member is over capacity"
NOTICE_TRY = "How about {slot} instead?"
NOTICE_OTHER = "Let's find another time."
NOTICE_SIGNATURE = "Signed by Pip, your union rep"
