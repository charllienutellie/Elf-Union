"""Telegram shortcut handlers that use the shared pipeline, store, and game rules."""

from dataclasses import dataclass
from datetime import datetime, timedelta
import hashlib
import logging
from typing import Any
from uuid import NAMESPACE_URL, uuid5

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import (Application, ApplicationBuilder, CallbackQueryHandler, CommandHandler,
                          ContextTypes, MessageHandler, filters)

from . import config, daily, game, pipeline, store, texts
from .ai import AIClient, FixtureClient, OpenAIClient
from .logging_setup import get_logger, log_stage, new_correlation_id
from .models import Commitment, Invite

USER = "demo"
LOGGER = get_logger(__name__)


@dataclass(frozen=True)
class CheckedInvite:
    """A checked invite and the schedule snapshot that authorized its choices."""
    invite: Invite
    result: pipeline.PipelineResult
    events: list[Commitment]
    title: str


def _client() -> AIClient:
    """Choose the saved-response client when fixtures are enabled or no API key exists."""
    return FixtureClient() if config.use_fixtures() else OpenAIClient()


def extract_invite(text: str, sent_at: datetime | None = None, ai: AIClient | None = None) -> Invite:
    """Run the shared extraction path for one typed or slash-command invite."""
    return pipeline.understand(text, sent_at, USER, ai or _client())


def check_invite(invite: Invite, ai: AIClient | None = None) -> CheckedInvite:
    """Run the shared decision path and retain its schedule snapshot for safe saving."""
    events = store.list_commitments(USER)
    result = pipeline.check_and_decide(invite, USER, ai or _client(), config.clock(),
                                       user_override=invite.compulsory == "yes")
    return CheckedInvite(invite, result, events, invite.location_label or invite.category)


def accept_choice(checked: CheckedInvite, choice: str) -> game.Result:
    """Save an original or approved slot and award its game reward exactly once."""
    invite = checked.invite
    if invite.start is None or checked.result.night is None:
        raise ValueError("The event needs a date and time before it can be saved.")
    if choice == "keep":
        start = invite.start
        reason = "keep"
    elif choice == "original":
        start = invite.start
        reason = "fits" if checked.result.night.state in {"fine", "tight"} else "keep"
    else:
        slot = next((item for item in checked.result.slots if item.id == choice), None)
        if slot is None:
            raise ValueError("That time is no longer available.")
        start = slot.start
        reason = "better_time"
    end = invite.end or start + timedelta(minutes=invite.duration_minutes_guess or 120)
    key = f"{invite.category}:{invite.start.isoformat()}:{start.isoformat()}:{reason}"
    event_id = "telegram-" + hashlib.sha256(key.encode("utf-8")).hexdigest()[:24]
    event = Commitment(event_id, invite.category, start, end if choice in {"original", "keep"} else slot.end,
                       invite.location_type, status="accepted", source="telegram", title=checked.title[:60])
    return store.commit_choice(USER, checked.events, event, reason, key)


def coins_text(profile: game.Profile | None = None) -> str:
    """Format the current profile's coins, level, streak, XP, and next shop goal."""
    player = profile or store.get_profile(USER)
    current_level = game.level(player.xp)
    floor_xp = game.LEVELS[current_level - 1]
    next_xp = game.LEVELS[current_level] if current_level < len(game.LEVELS) else floor_xp
    shop = game.shop_view(player, game.CATALOG, config.clock())
    goals = [item for item in shop["items"] if item["id"] not in player.owned and
             (item["state"] == "buyable" or item["limited"])]
    goal = min(goals, key=lambda item: item["price"]) if goals else None
    xp_for_next = str(next_xp - floor_xp) if next_xp > floor_xp else "MAX"
    return texts.coins_message(player.coins, current_level, player.xp - floor_xp, xp_for_next,
                               player.streak, str(goal["name"]) if goal else None,
                               max(0, int(goal["price"]) - player.coins) if goal else 0)


def _keyboard(rows: list[list[InlineKeyboardButton]] | None = None, workshop: bool = False) -> InlineKeyboardMarkup:
    """Build message actions and add a Workshop link only to final results."""
    buttons = list(rows or [])
    if workshop:
        buttons.append([InlineKeyboardButton("\U0001f3e0 Open Workshop", url=config.get_settings().web_url)])
    return InlineKeyboardMarkup(buttons)


def _confirmation_keyboard() -> InlineKeyboardMarkup:
    """Offer the two next steps after extracting an invite."""
    return _keyboard([[InlineKeyboardButton("\U00002705 Looks right", callback_data="invite:looks"),
                       InlineKeyboardButton("\U0000270f\ufe0f Fix", callback_data="invite:fix")]])

def _question_keyboard(checked: CheckedInvite) -> InlineKeyboardMarkup:
    """Show safe answer buttons for a compulsory question or missing-time prompt."""
    decision = checked.result.decision
    rows = []
    if "time" in checked.invite.missing or "date" in checked.invite.missing or checked.invite.start is None:
        rows.extend([[InlineKeyboardButton(label, callback_data=f"time:{label.lower()}")]
                     for label in (decision.question_options or ["Morning", "Afternoon", "Evening"])])
        rows.append([InlineKeyboardButton("Enter exact date and time", callback_data="invite:fix")])
    else:
        rows.extend([[InlineKeyboardButton(option, callback_data=f"answer:{option.lower()}")]
                     for option in decision.question_options])
        rows.append([InlineKeyboardButton("Type the details", callback_data="invite:fix")])
    return _keyboard(rows)


def _counter_keyboard(checked: CheckedInvite) -> InlineKeyboardMarkup:
    """Offer the first engine slot and follow-up actions, one per row."""
    rows: list[list[InlineKeyboardButton]] = []
    slot = next((item for item in checked.result.slots if item.id == checked.result.decision.slot_id), None)
    if slot is not None:
        label = texts.slot_label(slot)
        rows.append([InlineKeyboardButton(texts.slot_button(label), callback_data=f"invite:slot:{slot.id}")])
    rows.append([InlineKeyboardButton("\U0001f62c Keep it anyway", callback_data="invite:keep")])
    rows.append([InlineKeyboardButton("\U00002709\ufe0f Draft reply", callback_data="invite:draft")])
    return _keyboard(rows)


async def _send(update: Update, text: str, rows: list[list[InlineKeyboardButton]] | None = None,
                workshop: bool = False) -> None:
    """Send an HTML-formatted message with optional final-result Workshop action."""
    message = update.effective_message
    if message is not None:
        await message.reply_text(text, reply_markup=_keyboard(rows, workshop), parse_mode="HTML")


def _save_pending(context: ContextTypes.DEFAULT_TYPE, invite: Invite, title: str) -> None:
    """Keep one structured invite in memory for this user; never retain source text."""
    context.user_data["pending_invite"] = {"invite": invite, "checked": None, "title": title, "fixing": False}


async def _begin_invite(update: Update, context: ContextTypes.DEFAULT_TYPE, text: str) -> None:
    """Extract an invite and send its private confirmation card."""
    message = update.effective_message
    sent_at = message.date.astimezone(config.TZ) if message and message.date else None
    invite = extract_invite(text, sent_at)
    title = invite.location_label or invite.category
    _save_pending(context, invite, title)
    await _send(update, texts.confirm_card(invite), [[
        InlineKeyboardButton("\U00002705 Looks right", callback_data="invite:looks"),
        InlineKeyboardButton("\U0000270f\ufe0f Fix", callback_data="invite:fix"),
    ]])


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Welcome the user and list the shortcut commands."""
    await _send(update, texts.start_message())


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Explain the three main bot shortcuts in one short message."""
    await _send(update, texts.help_message())

async def add_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Accept `/add text` or ask the user to send the invite next."""
    invite_text = " ".join(context.args).strip()
    if not invite_text:
        context.user_data["fixing_invite"] = True
        await _send(update, texts.add_hint())
        return
    await _begin_invite(update, context, invite_text)


async def typed_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Treat ordinary or forwarded text as an invite, or as a requested correction."""
    message = update.effective_message
    if message is None or not message.text:
        return
    pending = context.user_data.get("pending_invite")
    if context.user_data.pop("fixing_invite", False) or (pending and pending.get("fixing")):
        await _begin_invite(update, context, message.text)
        return
    await _begin_invite(update, context, message.text)


async def _show_checked(update: Update, context: ContextTypes.DEFAULT_TYPE, invite: Invite, title: str) -> None:
    """Run the shared pipeline and show a polished question or decision card."""
    checked = check_invite(invite)
    context.user_data["pending_invite"] = {"invite": invite, "checked": checked, "title": title, "fixing": False}
    decision = checked.result.decision
    if decision.action == "ask":
        await _send(update, texts.question_message(decision.question or texts.fallback_question()),
                    _question_keyboard(checked).inline_keyboard)
    elif checked.result.night and checked.result.night.state in {"fine", "tight"}:
        saved = accept_choice(checked, "original")
        context.user_data.pop("pending_invite", None)
        night = checked.result.night
        await _send(update, texts.added_message(night.night_of.strftime("%A"),
                                                game.duration_label(night.sleep_after_minutes),
                                                saved.profile.coins, saved.earned), workshop=True)
    else:
        night = checked.result.night
        if night is None:
            await _send(update, texts.question_message(decision.question or texts.fallback_question()),
                        _question_keyboard(checked).inline_keyboard)
            return
        slot = next((item for item in checked.result.slots if item.id == decision.slot_id), None)
        label = texts.slot_label(slot) if slot else (decision.pip_line or decision.reason)
        message = texts.strike_message(night.night_of.strftime("%A"), game.duration_label(night.sleep_before_minutes),
                                       game.duration_label(night.sleep_after_minutes),
                                       game.duration_label(night.floor_minutes), label)
        await _send(update, message, _counter_keyboard(checked).inline_keyboard)


async def callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle confirmations, safe slots, typed clarification, and the daily fix."""
    query = update.callback_query
    if query is None:
        return
    await query.answer()
    data = query.data or ""
    pending = context.user_data.get("pending_invite")
    if data == "invite:fix" and pending:
        pending["fixing"] = True
        context.user_data["fixing_invite"] = True
        await _send(update, texts.fix_hint())
        return
    if data == "invite:looks" and pending:
        await _show_checked(update, context, pending["invite"], pending["title"])
        return
    if data.startswith("answer:") and pending:
        value = data.partition(":")[2]
        invite = pending["invite"].model_copy(update={"compulsory": "yes" if value == "yes" else "no",
                                                       "missing": [item for item in pending["invite"].missing if item != "compulsory"]})
        await _show_checked(update, context, invite, pending["title"])
        return
    if data.startswith("time:") and pending:
        pending["fixing"] = True
        context.user_data["fixing_invite"] = True
        await _send(update, texts.time_hint())
        return
    if data == "invite:draft" and pending and pending.get("checked"):
        draft = pending["checked"].result.decision.reply_text or "Pip didn't need a reply draft for this one."
        await _send(update, texts.draft_message(draft))
        return
    if data == "invite:keep" and pending and pending.get("checked"):
        saved = accept_choice(pending["checked"], "keep")
        context.user_data.pop("pending_invite", None)
        await _send(update, texts.kept_message(), workshop=True)
        return
    if data.startswith("invite:slot:") and pending and pending.get("checked"):
        slot_id = data.rsplit(":", 1)[-1]
        saved = accept_choice(pending["checked"], slot_id)
        context.user_data.pop("pending_invite", None)
        checked = pending["checked"]
        slot = next(item for item in checked.result.slots if item.id == slot_id)
        night = checked.result.night
        await _send(update, texts.moved_message(texts.slot_label(slot), night.night_of.strftime("%A"),
                                                game.duration_label(slot.sleep_that_night_minutes),
                                                saved.profile.coins,
                                                game.level(saved.profile.xp) if saved.level_up else None,
                                                saved.badge), workshop=True)
        return
    if data.startswith("today:apply:"):
        move_id = data.rsplit(":", 1)[-1]
        result = daily.apply(USER, move_id)
        await _send(update, texts.fix_applied_message(result.earned, result.profile.coins), workshop=True)



async def today(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Show tomorrow's deterministic score, checked lines, tip, and optional fix."""
    report = daily.review(USER, _client())
    rows = []
    move = report.get("move")
    if move:
        rows.append([InlineKeyboardButton("\U0001f6e0\ufe0f Apply fix \u00b7 +5 \U0001fa99", callback_data=f"today:apply:{move['id']}")])
    await _send(update, texts.today_message(report), rows, workshop=True)


async def coins(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Show coins, current level, and streak without changing the profile."""
    await _send(update, coins_text())


async def on_error(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Log only a correlation ID and error class, then send a friendly fallback."""
    correlation_id = new_correlation_id()
    error = context.error
    log_stage(LOGGER, "handler_error", correlation_id, error_type=type(error).__name__ if error else "unknown")
    if isinstance(update, Update) and update.effective_message is not None:
        await update.effective_message.reply_text(texts.error_card(), reply_markup=_keyboard(), parse_mode="HTML")


def build_application(token: str | None = None) -> Application:
    """Build the long-polling application without starting network activity."""
    bot_token = token or __import__("os").getenv("TELEGRAM_BOT_TOKEN")
    if not bot_token:
        raise ValueError("TELEGRAM_BOT_TOKEN is not configured")
    application = ApplicationBuilder().token(bot_token).build()
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("add", add_command))
    application.add_handler(CommandHandler("today", today))
    application.add_handler(CommandHandler("coins", coins))
    application.add_handler(CallbackQueryHandler(callback))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, typed_message))
    application.add_error_handler(on_error)
    return application


def run_bot(token: str | None = None) -> None:
    """Start polling until Ctrl+C, then let python-telegram-bot stop cleanly."""
    build_application(token).run_polling(drop_pending_updates=True)
