"""Central home for user-facing confirmations, decisions, and safe fallbacks."""

from datetime import datetime, timedelta
from html import escape
import re

from .models import Slot


def confirm_card(invite) -> str:
    """Format a Telegram confirmation card from structured invite values."""
    title = escape((invite.category or "event").strip().title())
    start = invite.start
    if start is None:
        schedule = "Date and time needed"
    else:
        end = invite.end or (start + timedelta(minutes=invite.duration_minutes_guess or 120))
        schedule = f"{start:%a %d %b}, {_clock(start)}–{_clock(end)}"
    place = f"\n📍 {escape(invite.location_label)}" if invite.location_label else ""
    return f"📝 <b>Here's what I got</b>\n{category_emoji(invite.category)} {title} · <b>{escape(schedule)}</b>{place}"


def _clock(value: datetime) -> str:
    """Format an aware event time in the app's compact 12-hour style."""
    hour = value.hour % 12 or 12
    minute = f":{value.minute:02d}" if value.minute else ""
    return f"{hour}{minute}{'am' if value.hour < 12 else 'pm'}"


def category_emoji(category: str) -> str:
    """Return the requested visual marker for an event category."""
    value = category.strip().lower()
    if value in {"supper", "dinner", "meal"}:
        return "🍜"
    if value == "lunch":
        return "🍱"
    if value in {"breakfast", "brunch"}:
        return "🥞"
    if value == "party":
        return "🎉"
    if value == "movie":
        return "🎬"
    if value in {"study", "essay"}:
        return "📚"
    if value == "project":
        return "🧩"
    if value == "meeting":
        return "👥"
    if value in {"work", "shift"}:
        return "💼"
    if value in {"cca", "training"}:
        return "🏸"
    if value in {"lecture", "tutorial", "class"}:
        return "🎓"
    if value == "family":
        return "❤️"
    return "📅"


def start_message() -> str:
    """Return the short Telegram welcome and command guide."""
    return ("🎄 <b>Welcome to Elf Union!</b>\n"
            "I'm Pip, your companion. Before you say yes to a plan, I check what it does to your sleep.\n\n"
            "➕ /add <i>supper fri 7pm prata</i> to check a plan\n"
            "🗓️ /today for tomorrow's Naughty or Nice check\n"
            "🪙 /coins for your coins and level")


def help_message() -> str:
    """Return the compact shortcut command guide."""
    return "➕ /add <i>&lt;invite&gt;</i> checks a plan. 🗓️ /today checks tomorrow. 🪙 /coins shows your profile."


def add_hint() -> str:
    """Prompt the user to send an invite after an empty /add command."""
    return "📝 Send the invite or type its details in one line."


def fix_hint() -> str:
    """Prompt the user for corrected invite details."""
    return "✏️ Type the corrected invite details in one line."


def time_hint() -> str:
    """Ask the user to supply an exact date and start time."""
    return "🕒 Please send the exact date and start time so Pip can check it safely."


def added_message(night_name: str, sleep: str, total: int, earned: int = 5) -> str:
    """Format the final accepted event message using engine sleep and game totals."""
    return (f"✅ <b>Added to your week!</b>\n😴 {escape(night_name)} night stays at <b>{escape(sleep)}</b>\n"
            f"🪙 +{earned} coins · <b>{total}</b> total")


def strike_message(night_name: str, before: str, after: str, floor: str, label: str) -> str:
    """Format a sleep strike card with engine-provided values and slot label."""
    return (f"🚨 <b>Sleep strike!</b>\n🌙 {escape(night_name)} night: {escape(before)} → <b>{escape(after)}</b> "
            f"(floor {escape(floor)})\n🐧 <i>Pip says:</i> {escape(label)} keeps you rested.")


def slot_button(label: str) -> str:
    """Format the safe counter-offer button label."""
    return f"🗓️ Use {escape(label)} · +10 🪙"


BADGE_NAMES = {
    "first-strike-averted": "First Strike Averted",
    "nice-list": "Nice List",
    "big-spender": "Big Spender",
    "dressed-up": "Dressed Up",
}


def badge_name(badge_id: str) -> str:
    """Return a readable label for a stored badge id."""
    return BADGE_NAMES.get(badge_id, badge_id.replace("-", " ").title())


def moved_message(label: str, night_name: str, sleep: str, total: int, level_up: int | None = None,
                  badge: str | None = None) -> str:
    """Format the result after accepting an engine-approved time."""
    message = (f"🎉 <b>Moved to {escape(label)}!</b>\n😴 {escape(night_name)} night: <b>{escape(sleep)}</b>\n"
               f"🪙 +10 coins · <b>{total}</b> total")
    if level_up is not None:
        message += f"\n⭐ <b>Level {level_up} unlocked!</b>"
    if badge:
        message += f"\n🏅 <b>{escape(badge_name(badge))}</b>"
    return message


def kept_message() -> str:
    """Return the final confirmation for keeping an over-capacity event."""
    return "👍 <b>Added anyway.</b> I'll keep an eye on your sleep this week."


def fix_applied_message(earned: int, total: int) -> str:
    """Confirm a daily fix using the reward and profile total from game logic."""
    return f"✅ <b>Fix applied!</b>\n🪙 +{earned} coins · <b>{total}</b> total"


def draft_message(draft: str) -> str:
    """Format a copyable reply draft, escaping all AI-provided content."""
    return f"✉️ <b>Copy and send this:</b>\n<blockquote>{escape(draft)}</blockquote>\n<i>Tap and hold to copy.</i>"


def question_message(question: str) -> str:
    """Format one escaped clarification question from the AI or fallback."""
    return f"🤔 <b>Quick question</b>\n{escape(question)}"


def today_message(report: dict) -> str:
    """Format tomorrow's score, validated breakdown, and escaped Pip tip."""
    label = str(report["label"])
    mood = {"Nice": "🟢", "Borderline": "🟡", "Naughty": "🔴"}.get(label, "⚪")
    marks = {"ok": "✅", "bad": "❌", "warn": "⚠️"}
    lines = [f"🎄 <b>Tomorrow's check · {escape(str(report['day_label']))}</b>",
             f"{mood} <b>{report['score']} · {escape(label)}</b>", ""]
    lines.extend(f"{marks.get(line['mark'], '⚠️')} {escape(str(line['text']))}" for line in report["lines"])
    tip = str(report["tip"]).strip().strip("'\"“”‘’")
    tip = re.sub(r'["“”](\d{1,2}(?::\d{2})?\s*(?:am|pm))["“”]', r"\1", tip, flags=re.IGNORECASE)
    lines.extend(["", f"💡 <b>Pip's tip:</b> {escape(tip)}"])
    return "\n".join(lines)


def coins_message(coins: int, level: int, xp_into: int, xp_for_next: str, streak: int,
                  goal_name: str | None = None, goal_more: int = 0) -> str:
    """Format the user's balance, progress, streak, and optional shop goal."""
    message = (f"🪙 <b>{coins} coins</b> · ⭐ Level {level} ({xp_into}/{xp_for_next} XP)\n"
               f"🔥 {streak}-night streak")
    if goal_name:
        message += f"\n🎁 Next goal: {escape(goal_name)} · {goal_more} more coins"
    return message


def error_card() -> str:
    """Return the friendly HTML error message used by Telegram handlers."""
    return "😅 <b>Oops, something went wrong.</b> Please try again in a moment."


def grievance_line() -> str:
    """Return Pip's private warning when an event would break the sleep floor."""
    return "This one puts you over capacity."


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
