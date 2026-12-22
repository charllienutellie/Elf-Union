"""Workshop HTTP adapter for the shared pipeline, calendar and game."""

from dataclasses import asdict, dataclass
from datetime import datetime, timedelta
from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from openai import OpenAIError
from starlette.exceptions import HTTPException
from starlette.middleware.base import RequestResponseEndpoint
from starlette.responses import Response

from . import ai, calendar_sync, config, daily, engine, game, notice, pipeline, store, texts
from .models import Commitment, Invite, Slot, require_aware

app = FastAPI(title="Elf Union")
STATIC = config.ROOT / "elf_union/static"
app.mount("/static", StaticFiles(directory=STATIC))
USER = "demo"
Payload = dict[str, object]


@app.exception_handler(RequestValidationError)
@app.exception_handler(HTTPException)
@app.exception_handler(ValueError)
@app.exception_handler(KeyError)
@app.exception_handler(OpenAIError)
def error(request: Request, exc: Exception) -> JSONResponse:
    """Return only known error codes. Never reflect request text or URLs."""
    code = str(exc)
    if isinstance(exc, OpenAIError) or code.startswith(("OpenAI", "OPENAI_")):
        code = "ai_unavailable"
    if code not in texts.ERROR_MESSAGES:
        code = "bad_request"
    return JSONResponse({"ok": False, "error": code, "message": texts.ERROR_MESSAGES[code]},
                        status_code=503 if code == "ai_unavailable" else 400)


@app.middleware("http")
async def fallback(request: Request, call_next: RequestResponseEndpoint) -> Response:
    """Keep unexpected failures private, including those from external APIs."""
    try:
        return await call_next(request)
    except Exception:
        return JSONResponse({"ok": False, "error": "bad_request", "message": texts.ERROR}, status_code=500)


def _client() -> ai.AIClient:
    """Choose the offline client when configured or no key is present."""
    return ai.FixtureClient() if config.use_fixtures() else ai.OpenAIClient()


def _reward(result: game.Result) -> Payload:
    """Serialize an award, including zero-value actions."""
    return dict(coins_awarded=result.earned, xp_awarded=result.earned, level_up=result.level_up,
                new_level=game.level(result.profile.xp), badge=result.badge)


def _event(event: Commitment) -> Payload:
    """Expose only public structured event fields."""
    return dict(id=event.id, title=event.title or event.category.capitalize(), category=event.category,
                start=event.start, end=event.end, location_type=event.location_type, source=event.source)


def _days(count: int) -> list[Payload]:
    """Read the current week without triggering rewards."""
    events = store.list_commitments(USER)
    settings = store.get_settings(USER)
    today = config.clock().date()
    days = []
    for offset in range(count):
        day = today + timedelta(days=offset)
        sleep, _ = engine.sleep_for_night(day, events, settings)
        floor = settings.floor_minutes
        state = "strike" if sleep < floor else "tight" if sleep < floor + 30 else "fine"
        days.append(dict(date=day, label=day.strftime("%a"), sleep_minutes=sleep,
                         sleep_label=game.duration_label(sleep), state=state, fuel=min(1.0, sleep / floor),
                         events=[_event(e) for e in events if e.start.date() == day and e.status == "accepted"]))
    return days


def _profile(player: game.Profile) -> Payload:
    """Attach level progress and read-only calendar status to a player."""
    level = game.level(player.xp)
    base = game.LEVELS[level - 1]
    span = game.LEVELS[level] - base if level < len(game.LEVELS) else 0
    return dict(**asdict(player), level=level, xp_into_level=player.xp - base, xp_for_next_level=span,
                mood=game.mood(str(_days(1)[0]["state"])), calendar_connected=store.calendar_connected(USER))


@app.get("/")
def home() -> FileResponse:
    """Serve the Workshop from the shared static directory."""
    return FileResponse(STATIC / "index.html")


@app.get("/api/week")
def week() -> Payload:
    """Include new Telegram commitments on each refresh."""
    return dict(ok=True, days=_days(7))


@app.get("/api/profile")
def profile() -> Payload:
    """Read the current demo player."""
    return dict(ok=True, profile=_profile(store.get_profile(USER)))


@app.post("/api/profile/animal")
def animal(body: dict[str, str]) -> Payload:
    """Pick an owned companion and scarf colour."""
    result = store.shop(USER, "animal", body["companion"], body.get("scarf_colour"))
    return dict(ok=True, profile=_profile(result.profile))


@app.get("/api/shop")
def shop() -> Payload:
    """Use the real date for availability and countdowns."""
    player = store.get_profile(USER)
    now = config.real_now()
    return dict(ok=True, now=now, profile=_profile(player), **game.shop_view(player, game.CATALOG, now))


@app.post("/api/shop/{action}")
def shop_action(action: str, body: dict[str, str]) -> Payload:
    """Run one purchase, claim or equipment change."""
    if action not in {"buy", "claim", "equip", "unequip"}:
        raise ValueError
    result = store.shop(USER, action, body["slot" if action == "unequip" else "item_id"])
    response = dict(ok=True, profile=_profile(result.profile))
    if action in {"buy", "claim"}:
        response["reward"] = _reward(result)
    return response


@app.post("/api/calendar/import")
def calendar(body: dict[str, str | bool]) -> Payload:
    """Read a calendar without ever echoing a connection string."""
    if len(body) != 1:
        raise ValueError("calendar_failed")
    data = body.get("url") or body.get("ics_text")
    if body.get("demo") is True:
        data = (config.ROOT / "data/demo_calendar.ics").read_text()
    if not isinstance(data, str):
        raise ValueError("calendar_failed")
    added, duplicates = calendar_sync.import_counts(data, USER)
    return dict(imported=added, skipped_duplicates=duplicates, **profile())


@app.post("/api/review")
def review() -> Payload:
    """Check tomorrow and serialize its once-per-date award."""
    response = daily.review(USER, _client())
    response["reward"] = _reward(response["reward"])
    return response


@app.post("/api/review/apply")
def apply_fix(body: dict[str, str]) -> Payload:
    """Apply only a move from the latest review."""
    result = daily.apply(USER, body["move_id"])
    return dict(ok=True, reward=_reward(result), profile=_profile(result.profile))


@dataclass
class Pending:
    """Hold one checked decision in memory until acceptance or replacement."""

    result: pipeline.PipelineResult
    events: list[Commitment]
    title: str
    answer_key: str


checks: dict[str, Pending] = {}
confirmations: dict[tuple[str, str], Invite] = {}


@app.post("/api/demo/reset")
def reset() -> Payload:
    """Clear pending choices and restore the catalog's demo week."""
    checks.clear()
    confirmations.clear()
    daily.clear(USER)
    store.reset_demo(USER)
    return profile()


@app.get("/api/notice.png")
def grievance() -> Response:
    """RULE 4: pass only a day and an approved time to the public renderer."""
    pending = next(iter(checks.values()), None)
    if not pending or not pending.result.night:
        raise ValueError
    result = pending.result
    chosen = next((s for s in result.slots if s.id == result.decision.slot_id), None)
    if result.decision.action not in ("decline", "decline_counter"):
        raise ValueError
    label = str(_slot(chosen)["label"]) if chosen else ""
    png = notice.render_notice(label, result.night.night_of.strftime("%A"))
    return Response(png, media_type="image/png", headers={"Cache-Control": "no-store"})


@app.post("/api/understand")
def understand(body: dict[str, str]) -> Payload:
    """Send only the labelled input through the shared extraction pipeline."""
    invite = pipeline.understand(body["text"], None, USER, _client())
    # The public card omits compulsory status, confidence and assumed duration.
    # Keep one structured extraction in memory for this single demo user.
    confirmations.clear()
    confirmations[(invite.category, invite.summary_for_confirm)] = invite
    title = invite.summary_for_confirm.split(" - ")[0].split(" · ")[0]
    return dict(ok=True, invite=dict(category=invite.category, title=title[:60], start=invite.start,
                end=invite.end, location_label=invite.location_label, location_type=invite.location_type,
                missing=invite.missing, summary_for_confirm=invite.summary_for_confirm))


def _slot(slot: Slot) -> Payload:
    """Label an engine-approved option without changing its time."""
    return dict(id=slot.id, start=slot.start, end=slot.end,
                label=f"{slot.start:%a} {game._hour(slot.start)}",
                sleep_minutes=slot.sleep_that_night_minutes,
                sleep_label=game.duration_label(slot.sleep_that_night_minutes),
                reward_coins=game.REWARDS["better_time"])


def _check(invite: Invite, title: str, answer_key: str | None = None) -> Payload:
    """Keep the engine-approved choices server-side until the user acts."""
    if invite.start:
        require_aware(invite.start)
    if invite.end:
        require_aware(invite.end)
        if not invite.start or invite.end <= invite.start:
            raise ValueError
    client = _client()
    events = store.list_commitments(USER)
    result = pipeline.check_and_decide(invite, USER, client, config.clock(),
                                       user_override=invite.compulsory == "yes")
    decision, night = result.decision, result.night
    check_id = "c_" + uuid4().hex
    checks.clear()
    key = answer_key or f"{invite.category}:{invite.start or config.clock().date()}"
    checks[check_id] = Pending(result, events, title, key)
    slots = [_slot(s) for s in result.slots]
    selected = next((s for s in slots if s["id"] == decision.slot_id), None)
    response = dict(ok=True, check_id=check_id, action=decision.action, slots=slots,
                    recommended_slot_id=decision.slot_id if selected else None,
                    question=decision.question, question_options=decision.question_options,
                    companion_line=decision.pip_line, draft_reply=decision.reply_text,
                    draft_reply_formal=texts.FORMAL[decision.action].format(slot=selected and selected["label"]),
                    why_lines=result.why_text.splitlines())
    if night:
        response.update(night_label=texts.NIGHT.format(day=night.night_of), state=night.state,
                        mood=game.mood(night.state), conflict=night.conflict)
        for key, minutes in (("sleep_before", night.sleep_before_minutes),
                             ("sleep_after", night.sleep_after_minutes), ("floor", night.floor_minutes)):
            response[key + "_minutes"] = minutes
            response[key + "_label"] = game.duration_label(minutes)
    return response


@app.post("/api/check")
def check(body: dict[str, Payload]) -> Payload:
    """Accept a corrected confirmation card and return its private verdict."""
    data = body["invite"]
    title = str(data.get("title") or data["category"])
    if len(title) > 60 or len(str(data["category"])) > 32 or "://" in title + str(data["category"]):
        raise ValueError
    defaults = dict(duration_minutes_guess=None, formality="casual", compulsory="unknown",
                    confidence=1, missing=[], location_label="", summary_for_confirm=title)
    original = confirmations.get((str(data["category"]), str(data.get("summary_for_confirm", ""))))
    if original:
        defaults.update(original.model_dump())
    invite = Invite.model_validate({**defaults, **data})
    if invite.start and (original is None or invite.start != original.start):
        # Preserve an extraction's unknown-time flag until Pip asks the user to clarify it.
        invite.missing = [field for field in invite.missing if field not in ("date", "time")]
    if invite.end:
        invite.missing = [field for field in invite.missing if field != "duration"]
    return _check(invite, title)


@app.post("/api/answer")
def answer(body: dict[str, str]) -> Payload:
    """Apply one clarification and credit it once for this event."""
    pending = checks[body["check_id"]]
    if pending.result.decision.action != "ask":
        raise ValueError
    invite = pending.result.invite.model_copy(deep=True)
    value = body["answer"].strip()
    if value.lower().startswith(("yes", "no")):
        invite.compulsory = "yes" if value.lower().startswith("yes") else "no"
        resolved = {"compulsory"}
    elif invite.start and value.isdigit() and 0 < int(value) <= 1440:
        invite.duration_minutes_guess = int(value)
        resolved = {"duration"}
    else:
        invite.start = datetime.fromisoformat(value)
        resolved = {"date", "time"}
    invite.missing = [key for key in invite.missing if key not in resolved]
    response = _check(invite, pending.title, pending.answer_key)
    response["reward"] = _reward(store.award(USER, "answer", pending.answer_key))
    return response


@app.post("/api/accept")
def accept(body: dict[str, str]) -> Payload:
    """Commit only the original or an approved slot from this exact check."""
    pending = checks[body["check_id"]]
    result = pending.result
    invite = result.invite
    if not result.night or not invite.start or result.decision.action == "ask":
        raise ValueError
    if body["choice"] == "original":
        start = invite.start
        end = invite.end or start + timedelta(minutes=invite.duration_minutes_guess or 120)
        reason = "fits" if result.night.state in ("fine", "tight") else "keep"
    else:
        # RULE 2: the browser cannot provide its own replacement time.
        slot = next((s for s in result.slots if s.id == body["choice"]), None)
        if not slot or slot.start <= config.clock():
            raise ValueError
        start, end, reason = slot.start, slot.end, "better_time"
    key = f"{invite.category}:{invite.start.astimezone(config.TZ).isoformat()}"
    event = Commitment(key, invite.category, start.astimezone(config.TZ), end.astimezone(config.TZ),
                       invite.location_type, source="app", title=pending.title)
    reward = store.commit_choice(USER, pending.events, event, reason, key)
    checks.pop(body["check_id"], None)
    return dict(ok=True, event=_event(event), reward=_reward(reward), profile=_profile(reward.profile),
                gcal_link=calendar_sync.gcal_add_link(event))
