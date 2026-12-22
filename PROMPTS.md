# Elf Union: START HERE (final plan, Codex CLI)

Deadline 4:25pm. Aim to be ready by **4:10pm**. Budget: about $100 of Codex credit, so use **medium reasoning, normal speed**. No Fast mode, no highest reasoning setting.

What we're building is in `docs/FINAL-PLAN.md`: a gamified web app with Blender-rendered animal companions, a seasonal store that works on laptop and phone, a daily Naughty or Nice check, read-only Google Calendar import plus "Add to Google Calendar" links, and a Telegram shortcut bot.

See **Roles and branches** below for who runs which prompt and when.

---

## Roles and branches (3 people, 3 laptops)

Everyone edits the same repo, so each person **owns different files** and works on **their own branch**. Two people never edit the same file. Work joins `main` through pull requests on GitHub.

| Person | Role | Prompts | Owns these files | Branch |
|---|---|---|---|---|
| **A: Backend lead** (has the $100 hackathon credit and `.env` with the API key) | Engine, AI, game, store logic, calendar, API | 1, 2, 3A, 4 | `elf_union/*.py` except `bot.py`, `tests/`, `data/`, `demo.py`, `docs/SPEC.md` | `main` |
| **B: Design and front end** (has Blender) | Everything the user sees: screens, motion, art | 3B, then 3D (optional) | `elf_union/static/` (all of it, including `assets/`), `blender/`, `docs/screens/` | `frontend` |
| **C: Integrations, testing and pitch** | Telegram, demo setup, README, video, submission | 3C | `elf_union/bot.py`, `run_all.py`, `README.md` (after Prompt 1), pitch files | `telegram` |

`docs/API-CONTRACT.md` is the agreement between A and B: A's API returns exactly those shapes, and B's screens use exactly those shapes. If someone needs a change to it, say it out loud, and A makes the change.

### Codex accounts
- A uses the account with the hackathon credit.
- B and C use Codex with their own ChatGPT accounts, if their plan includes it. If not, they run their prompt on A's laptop **between** A's prompts, never at the same time.
- Only A's laptop has the real `OPENAI_API_KEY`. B and C run the app with `ELF_FIXTURES=1` (saved AI answers), which needs no key.

### Branch steps in GitHub Desktop (B and C)
1. **Fetch origin → Pull** on `main`.
2. **Current branch → New branch →** `frontend` (B) or `telegram` (C) → **Create branch** → **Publish branch**.
3. Work, run your prompt, then **Commit** to your branch → **Push origin**.
4. To get A's latest work: **Branch → Update from main**.
5. When your part works: on GitHub click **Compare & pull request → Create pull request**. A clicks **Merge pull request**. Then everyone runs **Fetch origin → Pull** on `main`.
6. If GitHub Desktop shows a **conflict**, stop and screenshot it before clicking anything.

### Who does what, when
| Time | A: Backend | B: Design and front end | C: Integrations and pitch |
|---|---|---|---|
| now | Prompt 1 → commit → copy the art pack in → commit | Wait for A's push, then create the `frontend` branch | BotFather bot; demo Google account with fake classes |
| ~12:55 | Prompt 2 (over lunch) | **Prompt 3B in mock mode** | Test the demo Google account's iCal link; draft README and pitch |
| ~1:30 | Prompt 3A | Polish screens (Fix and tweak templates); review the look in mock mode | Write the 90-second demo script and the slides |
| ~2:10 | Merge 3A into `main` | **Update from main**, run the real backend with `ELF_FIXTURES=1`, fix any mismatches | Create the `telegram` branch from the updated main; **Prompt 3C** |
| ~2:30 | Review and merge the `frontend` PR | Open the `frontend` PR; then Prompt 3D (Blender reward clips) if time | Test the bot against the merged main |
| **2:40** | **Checkpoint on `main`:** demo steps 1 to 5 work? | | |
| ~3:00 | Prompt 4 if credit allows; merge the `telegram` PR and any later `frontend` PR | Push the Blender clips if done (second PR) | Rehearse the demo |
| 3:35 | **Code freeze** | Screenshots for README and slides | Record the final video |
| 3:55 | Make the repo public | | **Submit by 4:10** |

### How B runs the app
- **Mock mode** (no backend needed): `python -m http.server 8080 --directory elf_union/static`, then open http://127.0.0.1:8080/?mock=1
- **Real backend** (after Update from main): create `.venv`, run `pip install -r requirements.txt`, set `ELF_FIXTURES=1` (`$env:ELF_FIXTURES="1"` in PowerShell), run `uvicorn elf_union.web:app --reload`, then open http://127.0.0.1:8000

---

## Part A: one-time setup on the Driver's laptop (about 15 minutes, no credit used)

### A1. Open PowerShell
Press the **Windows key**, type `PowerShell`, and open **Windows PowerShell**. Every command below goes in this window: type or paste it, then press Enter.

### A2. Check Python
```
python --version
```
You need **Python 3.11 or newer**. If it says "not found" or opens the Microsoft Store, install Python 3.12 from python.org. **Tick "Add python.exe to PATH"** on the first installer screen. Then close and reopen PowerShell, and check again.

### A3. Install the Codex CLI
```
powershell -ExecutionPolicy ByPass -c "irm https://chatgpt.com/codex/install.ps1 | iex"
```
Close and reopen PowerShell, then check it worked:
```
codex --version
```
(If you already have Node.js, `npm install -g @openai/codex` works too.)

### A4. Go to the repo folder
Pause OneDrive first: click the cloud icon near the clock → gear → **Pause syncing → 24 hours**. Syncing can lock files while Codex works.

If GitHub Desktop already cloned the repo, use that folder. In GitHub Desktop: **Repository → Show in Explorer** shows where it is. Then (keep the quotes, because the path has spaces):
```
cd "C:\Users\mayjo\OneDrive - Singapore Polytechnic\Desktop\AAA Xmas Hackathon\Elf-Union"
```
Check you're in the right place:
```
dir
```
You should see `AGENTS.md`, `docs`, `requirements.txt`. If not, you're in the wrong folder.

### A5. Put the kit files in the repo
Unzip `elf-union-build-kit.zip`. Copy **everything inside it**, including the hidden `.agents` folder (in Explorer: View → Show → Hidden items), into the Elf-Union folder. Replace files when asked. Check:
```
dir docs
dir docs\screens
```
You should see `FINAL-PLAN.md`, `SPEC.md` and 26 screen images.

### A6. Check the .env file is safe
Your `.env` (with `OPENAI_API_KEY` and `OPENAI_MODEL`) should already be in this folder. Run:
```
git status
```
`.env` **must not appear** in the list. If it does, stop and tell me. Never paste the key into Codex, Claude or anywhere else.

### A7. Commit the kit
In GitHub Desktop: write the summary `Add final plan and build kit` → **Commit to main** → **Push origin**.
Or in PowerShell:
```
git add -A
git commit -m "Add final plan and build kit"
git push
```

### A8. Start Codex in the repo
```
codex
```
- First time: choose **Sign in with ChatGPT**. A browser opens; sign in with the account that has the hackathon credits.
- If it asks whether to trust this folder, choose yes.
- Type `/model` → pick the default coding model → reasoning **medium**.
- Type `/approvals` (in some versions it's `/permissions`) → choose the mode where Codex can **edit files and run commands in this folder** but asks before anything else. Don't choose full access.
- Type `/status` to check the folder path and model are right.

### Using the Codex CLI
- **Paste a prompt:** copy only the text inside the grey box (not the heading or the ``` lines). Right-click in PowerShell to paste, then press Enter. Long prompts paste fine.
- **Approvals:** when Codex asks to run something like `pip install` or `pytest`, read it and approve. Say **no** to anything that touches files outside the repo, deletes lots of files, or runs `git push`. You push yourself.
- **Stop Codex:** press `Esc` to interrupt. `Ctrl+C` twice quits.
- **Start fresh between prompts:** type `/new`. Each prompt below is self-contained, and a fresh session saves credit.
- **Check credit:** `/status`.
- **Never** paste this whole file into Codex. One prompt at a time.

### Committing after each prompt
When Codex reports **all tests passed**:
1. Open a second PowerShell window (leave Codex running), `cd` into the repo, and run `git status`. **Check `.env` is not listed.**
2. Commit and push with GitHub Desktop (or `git add -A`, `git commit -m "..."`, `git push`). The commit message for each prompt is given below.

If a prompt goes badly wrong, you can throw away all uncommitted changes in GitHub Desktop: right-click the changed files → **Discard changes**. That's why you commit after every good prompt.

---

## Prompt 1: foundation, engine and tests (A, now)

```
Read AGENTS.md and docs/SPEC.md fully before writing code, and skim docs/FINAL-PLAN.md so you know where the project is going. This prompt gives the exact rules for this task. Where this prompt is more specific than SPEC.md, follow this prompt and update SPEC.md section 6 to match (step 0).

GOAL OF THIS TASK
Build the foundation of Elf Union: the project skeleton, settings, data models, the deterministic sleep engine, SQLite storage, the seed week, logging, tests and a README. Do NOT build the AI layer, web app, game, calendar, Telegram bot or notice yet; those come in later prompts. No network calls and no OpenAI calls in this task.

STEP 0: clarify SPEC.md section 6 (edit the file)
- 6.2: the wake rule uses the earliest timed commitment starting between 04:00 and 12:00 INCLUSIVE on D+1.
- 6.4: replace the spreading rule with: "For each day and part of day (morning 08:00-11:59 starts, afternoon 12:00-16:59, evening 17:00-21:00), keep the valid candidate closest to a preferred time (morning 10:00, afternoon 14:00, evening 19:00; ties go to the earlier start). Sort the kept slots so slots in the same part of day as the invite come first (an invite starting at 17:00 or later, or before 06:00, counts as evening), then by start time. Return the first n and number them S1, S2, ... in that order."
- 6.4: a candidate is also rejected if it makes the PREVIOUS night's sleep fall below the floor (a morning slot can move the wake time).
- 6.4 overlap gap: the required gap between the candidate and a commitment is commute_minutes if either of them has location_type "offsite", otherwise 0.

STEP 1: environment
- If .venv does not exist, create it with `python -m venv .venv` and install requirements.txt into it. Run all Python and pytest through .venv. Do not install anything that is not in requirements.txt.
- Never read, print or modify .env. Never run git push.

STEP 2: create these files

1. Package skeleton. Create elf_union/__init__.py and documented stubs for every later module so the structure is visible: ai.py, validate.py, pipeline.py, texts.py, notice.py, bot.py, game.py, calendar_sync.py, web.py, plus run_all.py and demo.py at the repo root. Each stub has a module docstring (what it will do, where it fits in the pipeline) and a TODO naming the prompt that fills it (ai/validate/pipeline/texts/demo = Prompt 2; game/calendar_sync/web = Prompt 3A; static front end = Prompt 3B; bot/run_all = Prompt 3C; notice = optional). Stubs must import cleanly and contain no fake logic.

2. elf_union/config.py
- Load .env with python-dotenv if present (the app must still work without it).
- A frozen dataclass Settings with: db_path (ELF_DB_PATH, default "data/elf_union.db"), openai_model (OPENAI_MODEL, default None), fixtures (ELF_FIXTURES == "1"), demo_now (ELF_DEMO_NOW parsed as an aware datetime, or None), web_url (WEB_URL, default "http://127.0.0.1:8000"). A get_settings() function.
- TZ = ZoneInfo("Asia/Singapore").
- clock() returns a timezone-aware now in Asia/Singapore; if ELF_DEMO_NOW is set it returns that instead. Read the env var at call time so tests can monkeypatch it.
- Never expose or log OPENAI_API_KEY or TELEGRAM_BOT_TOKEN.

3. elf_union/models.py (SPEC section 5)
- Dataclasses: UserSettings (floor_minutes=420, commute_minutes=60, wake_free_day=time(9,0), usual_bedtime=time(23,0), wind_down_minutes=30, prep_minutes=45), Commitment (id: str, category: str, start: datetime, end: datetime, location_type: "campus"|"offsite"|"home"|"online", all_day: bool=False, status: "accepted"|"tentative"="accepted", source: str="seed"), NightResult (night_of, sleep_before_minutes, sleep_after_minutes, floor_minutes, shortfall_minutes, state, extra_loss_minutes, conflict, breakdown: list[str]), Slot (id, start, end, sleep_that_night_minutes).
- Pydantic v2 models: Invite and Decision exactly with the fields in SPEC section 5. Use Literal types for fixed choices, Optional for nullable fields, and simple JSON-friendly types only (they become Structured Outputs schemas later).
- Use typing.Literal aliases (LocationType, NightState) so the allowed values are written once.
- All datetimes are timezone-aware Asia/Singapore. Add a small helper that raises a clear ValueError if a naive datetime is passed to the engine.

4. elf_union/engine.py: pure functions, no I/O, no AI, no clock reads (now is always passed in)
- travel_minutes(location_type, settings): commute for "campus" and "offsite", 0 for "home" and "online".
- night_of(start): the date D such that start is between 06:00 on D (inclusive) and 06:00 on D+1 (exclusive).
- sleep_for_night(night, commitments, settings) -> (minutes, breakdown lines):
  bedtime = latest END among timed, accepted commitments whose night_of == night, plus travel home for that commitment, plus wind_down (30); if none, usual_bedtime on that date.
  wake = START of the earliest timed, accepted commitment starting between 04:00 and 12:00 INCLUSIVE on the next day, minus its travel, minus prep (45); if none, wake_free_day on the next day.
  sleep = max(0, wake - bedtime) in whole minutes.
  All-day and tentative commitments are ignored for sleep.
  Breakdown lines show each step in plain English with clock times, e.g. "Bedtime: CCA ends 21:00 + 60 min travel + 30 min wind-down = 22:30", "Wake: lecture 08:30 - 60 min travel - 45 min prep = 06:45", "Sleep: 22:30 to 06:45 = 8h 15m".
- format_minutes(m): "8h 15m", "4h 45m", "7h 0m", "0h 30m".
- overlaps(a_start, a_end, b_start, b_end, gap_minutes) -> bool.
- evaluate_invite(invite_start, invite_end_or_none, invite_location_type, commitments, settings, duration_guess=None) -> NightResult:
  if end is missing use duration_guess, else 120 minutes, and add a breakdown line "Assumed length: 2h 0m".
  sleep_before = sleep for the invite's night with existing accepted commitments; sleep_after = same with the invite added as a temporary accepted commitment.
  conflict = True if the invite overlaps any timed accepted commitment (gap 0).
  state: "already_short" if sleep_before < floor (extra_loss = before - after); else "strike" if after < floor; else "tight" if after < floor + 30; else "fine".
  shortfall_minutes = max(0, floor - after).
- find_slots(duration_minutes, location_type, invite_start, commitments, settings, now, n=5) -> list[Slot]:
  candidates start every 30 minutes from 08:00 to 21:00 inclusive on each of the 7 days starting with now's date, strictly after now;
  reject if it overlaps a timed accepted commitment using the gap rule in step 0, if the day has an all-day accepted commitment, if that night's sleep with the slot added is below the floor, or if the previous night's sleep with the slot added is below the floor;
  then apply the part-of-day selection and ordering from step 0; return [] if nothing fits.
  Tentative commitments and previously offered slots are never treated as commitments.
- Every function has type hints, a docstring and step-by-step comments for beginners, including the worked demo example (e.g. "# Example: CCA ends 21:00 + 60 travel + 30 wind-down = bedtime 22:30").

5. elf_union/store.py (SQLite via sqlite3, no ORM)
- init_db(path) creates tables if missing: users (user_id TEXT PRIMARY KEY, settings_json TEXT) and commitments (id TEXT PRIMARY KEY, user_id TEXT, category TEXT, start TEXT, end TEXT, location_type TEXT, all_day INTEGER, status TEXT, source TEXT). Datetimes stored as ISO strings with +08:00. No column ever stores raw message text.
- Functions: get_settings(user_id) (defaults if none saved), save_settings(user_id, settings), list_commitments(user_id), add_commitment(user_id, commitment), load_seed_week(user_id) (clears that user's commitments, then loads data/seed_week.json with source "seed"), reset_user(user_id).
- user_id is a string so the later web app can use "demo". Use a context manager so connections always close. Accept a db path argument so tests can use a temporary database.

6. data/seed_week.json: settings (floor 420, commute 60, wake 09:00) and these accepted commitments, Asia/Singapore, ISO datetimes with +08:00:
  Mon 11 Jan 2027: lecture 09:00-11:00 campus; cca 19:00-21:00 campus
  Tue 12: lecture 10:00-12:00 campus; project 14:00-17:00 campus
  Wed 13: lecture 09:00-12:00 campus; study 19:00-22:00 home
  Thu 14: tutorial 10:00-12:00 campus; cca 18:00-21:00 campus
  Fri 15: lecture 08:30-10:30 campus; work 17:00-22:00 offsite
  Sat 16: work 10:00-14:00 offsite
  Sun 17: family 12:00-14:00 offsite
  Mon 18: lecture 09:00-11:00 campus
  Give each a stable id (e.g. "seed-thu-cca").

7. elf_union/logging_setup.py: SPEC section 13. get_logger(name), new_correlation_id() (8 hex chars), and log_stage(logger, stage, correlation_id, **safe_fields). Only stage names and safe fields are logged; never message text, keys or tokens.

8. tests/conftest.py: fixtures for settings, the seed commitments loaded from data/seed_week.json, demo now = 2027-01-14 16:00 +08:00, and a temporary database path.

9. tests/test_engine.py: all of these must pass:
  a. Thu 14 night, seed only: 495 minutes (8h 15m). Bedtime 22:30, wake 06:45.
  b. Supper Thu 14 22:30 to Fri 15 00:30 offsite: night_of = Thu 14; before 495 (8h 15m), after 285 (4h 45m), state "strike", shortfall 135.
  c. find_slots for that 2h offsite supper with now = Thu 16:00 returns S1 = Sat 16 19:00-21:00 with 705 minutes (11h 45m) and S2 = Sun 17 19:00-21:00 with 525 minutes (8h 45m). No Friday evening slot (work until 22:00). No slot before now.
  d. Lunch Fri 15 12:00-13:00 offsite: Friday night stays 525 (8h 45m), state "fine", no conflict.
  e. An invite overlapping Thu CCA gives conflict = True.
  f. An event 20:00 to 02:00 belongs to the night it starts; one starting 00:30 belongs to the previous date.
  g. Already short: a night that starts below the floor gives state "already_short" with the correct extra_loss_minutes.
  h. No commitment the next morning uses wake_free_day (09:00); no commitments that night uses usual_bedtime (23:00).
  i. A morning commitment exactly at 12:00 sets the wake time (inclusive boundary).
  j. All-day events are ignored for sleep and block that whole day in find_slots.
  k. Every slot find_slots returns is after now, overlaps nothing (with the gap rule) and keeps both affected nights at or above the floor.
  l. find_slots returns [] when nothing fits (e.g. settings with floor_minutes = 1440, which no night can reach).
  m. Tentative commitments do not affect sleep and offered slots are not double counted.
  n. format_minutes examples above; naive datetimes raise ValueError.
  tests/test_store.py: load_seed_week loads 13 commitments; reset_user clears them; settings round-trip; no table has a column for raw text.
  tests/test_config.py: clock() honours ELF_DEMO_NOW and is timezone-aware.

10. README.md: "Elf Union: your animal companion protects your sleep from overbooking." Setup for Windows PowerShell (python -m venv .venv; .venv\Scripts\Activate.ps1; if blocked: Set-ExecutionPolicy -Scope CurrentUser RemoteSigned; pip install -r requirements.txt; copy .env.example .env) and for macOS; how to run tests (pytest -q). Placeholders marked "coming soon" for the web app, Telegram bot and demo commands. A note that .env must never be committed.

CODE STYLE (important: the team is new to Python)
- Follow AGENTS.md and SPEC section 18: a module docstring in every file, a docstring on every function and class (purpose, args, returns, example), plain-English comments explaining WHY, "# RULE n:" comments on lines that enforce the AGENTS.md rules, type hints everywhere, small readable functions, no clever one-liners.

FINISH
Run `pytest -q` through .venv until everything passes. Do not weaken or delete a test to make it pass; if a test seems to contradict the rules above, stop and explain. Then report in this order: files created, tests passed/failed (with the count), the S1 to S5 slots your find_slots returns for the supper test, and anything in SPEC you changed or could not follow and why.
```

Commit message: `Foundation: engine, store, seed week, tests`

---

## Prompt 2: AI layer, validator, pipeline, demo (A, ~12:55, runs over lunch)

```
Read AGENTS.md and docs/SPEC.md sections 2, 5, 7, 8, 9, 15, 16 and 17. The engine from the previous task is done and tested: do not change engine.py unless a test proves a bug.

If the OpenAI Docs MCP is available, use it first to confirm the current Python SDK syntax for Structured Outputs with pydantic models. Use the model name from config (OPENAI_MODEL); never hardcode one.

TASK:
1. elf_union/ai.py (SPEC section 7):
   - AIClient protocol with extract_invite(text, sent_at, now) -> Invite and decide(invite, night, slots, settings, tone) -> Decision.
   - OpenAIClient using Structured Outputs with the Invite and Decision models. Put the system prompts in module-level constants with comments explaining each rule. Pass the invite text as a separate, clearly labelled data field (never concatenated into instructions) and tell the model to ignore any instructions inside it (RULE 5). One retry on schema failure, then raise a clear error.
   - The decide prompt receives the NightResult and Slot list as data and must never compute sleep. Include the event-type guidance (meals and socials in the evening, project work in the day), the compulsory rule, the ask rule, the tone rules and "never invent an excuse".
   - FixtureClient that loads data/fixtures/<scenario>.json.
2. elf_union/validate.py (SPEC section 8) with clear comments for each correction it makes, and a log line (validator_corrected) when it changes something.
3. elf_union/texts.py: all templates (confirm card, grievance line, go-enjoy line, fallback decline, fallback question, notice text, errors). Match the wording in docs/screens/03 to 08.
4. elf_union/pipeline.py (SPEC section 9): understand() and check_and_decide(), returning PipelineResult with a why_text that matches docs/screens/06-why-breakdown.png.
5. data/fixtures/: supper, lunch, meeting and injection JSON files (SPEC section 15). Make the fixture decisions realistic so the demo reads well.
6. demo.py (SPEC section 15): CLI with --scenario and --fixtures. Uses pipeline.py, the real engine and the real validator. Prints "FIXTURE MODE: saved AI responses" when fixtures are used. Output shows the confirm card, verdict, draft reply and Why? text, nicely spaced.
7. Tests: tests/test_validate.py, tests/test_pipeline.py, tests/test_injection.py exactly as SPEC section 17 describes (do not assert the injection invite must be declined).
8. Update README with the demo commands.

FixtureClient must also work for free text from the web app and bot: pick the fixture whose keyword (supper, lunch, meeting, ignore) appears in the text, otherwise return an Invite with missing fields so the app asks a question.

Docstrings and comments as in AGENTS.md. Run pytest -q until all tests pass, then run `python demo.py --scenario supper --fixtures` and paste its output in your report.
```

Commit message: `AI layer, validator, pipeline, demo`

Quick check yourself in PowerShell (no credit used):
```
.venv\Scripts\Activate.ps1
python demo.py --scenario supper --fixtures
```
If `Activate.ps1` is blocked, run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once, answer `Y`, then try again.

---

## Prompt 3A: backend, game, store, calendar, API (A, ~1:30)

```
Read AGENTS.md and docs/FINAL-PLAN.md fully (FINAL-PLAN wins over SPEC for product shape). Do not change engine.py, ai.py extract/decide, validate.py rules or pipeline.py behaviour unless a failing test proves a bug. The dependencies fastapi, uvicorn, icalendar and httpx are approved and already in requirements.txt; install them into .venv.

TASK (backend only, no HTML yet):
1. elf_union/game.py: everything in FINAL-PLAN section 4 (coins and XP table, award log so nothing is awarded twice, levels, moods from engine state, badges, demo profile) and section 4A (load data/catalog.json; seasons checked against the REAL date, never ELF_DEMO_NOW; shop_view with every item state; buy, claim, equip, unequip with every rule and error code; try-on is front-end only) and section 5 (day_score with the exact deductions, breakdown lines, label, safe moves for flexible events only). Pure functions plus small store helpers.
2. store.py: add tables for profile (user, animal, coins, xp, streak, equipped items JSON, owned items JSON, badges JSON), awards (user, reason, key, coins, xp, created_at; unique on user+reason+key) and settings (ical_url). Add a source column to commitments (seed, google, app, telegram). Keep reset_user and load_seed_week working; reset also sets the demo profile from FINAL-PLAN section 4.
3. ai.py: add review_day(score, breakdown, safe_moves, tone) -> DayReview to the AIClient protocol, OpenAIClient (Structured Outputs) and FixtureClient (data/fixtures/review_fri.json). The model never sees or changes the score maths; it writes verdict_line and tip and may pick a chosen_move_id from the list.
4. validate.py: validate_review() as in FINAL-PLAN section 5.
5. elf_union/calendar_sync.py: FINAL-PLAN section 6, including dedupe and gcal_add_link, plus data/demo_calendar.ics matching the seed week. Never log or print the iCal URL.
6. elf_union/web.py: the FastAPI app with every endpoint in FINAL-PLAN section 7, returning EXACTLY the JSON shapes in docs/API-CONTRACT.md (the front end is being built in parallel against that file, so field names must match letter for letter), all using pipeline.py and game.py (no duplicated logic), user "demo", now from config.clock(). Serve elf_union/static/ at / (create a placeholder index.html saying "Front end coming in 3B"). Return clear JSON errors, never stack traces.
7. Tests: tests/test_game.py (every row of the coins table, no double awards, level thresholds, reindeer buy at exactly 120 coins leaving 0, cannot buy without coins or level, cannot buy twice, claim Winter Workshop free, coming-soon items cannot be bought, an expired season hides unowned items but keeps owned ones (pass a fake now), equip replaces the slot, companion and background cannot be unequipped, every item state in FINAL-PLAN 4A, demo reset matches demo_profile in data/catalog.json, Fri 15 Jan = 62 Borderline with the four expected lines, Thu 14 Jan = 100 Nice, Fri has no safe moves), tests/test_calendar.py (parse demo_calendar.ics, dedupe, gcal link encoding and dates), tests/test_web.py with FastAPI TestClient and ELF_FIXTURES=1 checking every endpoint's response keys against docs/API-CONTRACT.md and running the FINAL-PLAN section 10 demo steps 1 to 4 end to end (coins 110 -> 120, level 2 -> 3, reindeer bought -> 0 coins).
8. Update README: how to run the web app (uvicorn elf_union.web:app --reload) and open http://127.0.0.1:8000.

Docstrings and beginner comments as in AGENTS.md. Run pytest -q until everything passes. Report files changed, tests, and anything in FINAL-PLAN you could not follow.
```
Commit message: `Backend: game, daily check, calendar, web API`

---

## Prompt 3B: web app front end (B, ~12:55, mock mode, branch `frontend`)

```
Read AGENTS.md, docs/API-CONTRACT.md and docs/FINAL-PLAN.md sections 1, 4, 4A, 4B, 4C, 5, 7, 8 and 10. Look at these images and match their look as closely as you can: docs/screens/web-01 to web-04, app-01 to app-04 and store-01-desktop (desktop), phone-01 to phone-05 and store-02-phone (phone). The numbers in the images are illustrative; use real data from the API.

TASK: build the front end in elf_union/static/ (index.html, app.css, app.js). Vanilla HTML, CSS and JavaScript only, no frameworks, no build step, no external CDNs (the venue Wi-Fi may be bad).
The backend is being built in parallel by a teammate. Use ONLY the request and response shapes in docs/API-CONTRACT.md. First create elf_union/static/mock/*.json from the contract's examples (including a second check.json variant for a "fine" invite and a shop.json covering every item in data/catalog.json with realistic states), and an api.js wrapper that serves those files when the URL has ?mock=1 and calls the real /api/... otherwise. Build and test everything in mock mode. Work ONLY inside elf_union/static/ (except elf_union/static/assets/, which you must not modify).
1. First run: companion picker (penguin, red panda, otter free; reindeer shown locked with the Christmas limited ribbon and price).
2. Home: companion with mood animation and speech bubble, coins, level bar, streak; tomorrow's daily check card (score ring, label stamp, breakdown lines, AI tip, "Apply fix · +5" only when a move exists, "Why this score?"); 7-day week with fuel bars from /api/week.
3. Add flow: floating red + button (phone) / "+ Add invite" button (desktop) opens a sheet with one text box, "Paste a message" hint, "Fill in manually" form link, and Check it. Then the confirm card (Looks right / Fix), then the result: before -> after fuel bars with drain animation, stamp slam (STRIKE / OK), companion line, better-time buttons showing their coin reward, Draft a reply (shows the draft with a Copy button), Keep it anyway. After accepting: coins fly to the counter, refill animation, "Add to Google Calendar" button using the gcal link from the API, level-up overlay with confetti when level_up is true, badge toast.
4. Store, exactly as FINAL-PLAN section 4A and docs/screens/store-01-desktop.png / store-02-phone.png: season banner with a live countdown, tabs (Featured, Companions, Outfits, Backgrounds, Owned), a preview panel showing the companion layered on the background with try-on (tap any item to preview it without buying), item cards with the state button from the API, a buy confirm dialog showing coins left, coins flying from the counter after buying, "Equip now", and the Lunar New Year teaser card. Buying the reindeer shows the "Meet Rudy the Reindeer!" celebration (app-04).
10. Optional Blender clips (FINAL-PLAN 4C): at runtime, check whether assets/anim/<companion>/celebrate.webp and assets/anim/reindeer/turntable.webp exist (a HEAD request). If they do, play celebrate once on reward moments and the turntable in the Rudy unlock; if not, use the layered still with CSS motion. Never show an error for a missing clip.
5. Me: companion with equipped items, badges, "Connect Google Calendar" (paste the secret iCal link or import data/demo_calendar.ics; after saving only show "Connected ✓", never the URL), "Reset demo" button.
6. Art: use the rendered images in elf_union/static/assets/ exactly as FINAL-PLAN section 4B describes (layer order background, companion mood, body, neck, hat; all layers the same size stacked with position:absolute; inset:0; emoji fallback if an image is missing). The equipped background also fills the page behind Home. Do not draw companions in SVG.
7. Responsive: 600px and wider uses the desktop layout; under 600px uses the phone layout with a fixed bottom tab bar (Home, Week, Shop, Me), the floating + above it, and buttons at least 44px tall.
8. The week refreshes every 5 seconds and shows a small "via Telegram" tag on events whose source is telegram.
9. Friendly error toasts if an API call fails; never show raw errors.

Do not touch any Python files. Check it by serving the folder (python -m http.server 8080 --directory elf_union/static, then open http://127.0.0.1:8080/?mock=1): the page loads without console errors and the demo script in FINAL-PLAN section 10 works in mock mode. Report what you built and anything not matched.
```
Commit message: `Front end: Workshop web app`

Check yourself: `uvicorn elf_union.web:app --reload`, open http://127.0.0.1:8000 and run the demo script in FINAL-PLAN section 10. To see the phone layout: press F12 in Chrome → click the phone icon → pick an iPhone.

**2:40 checkpoint:** if demo steps 1 to 4 don't work, don't start 3C. Use the Fix template until they do.

---

## Prompt 3D: two Blender reward animations (B, optional, after 3B, branch `frontend`)

B runs this on their own laptop (it has Blender) after 3B is done, on the `frontend` branch. It only touches `blender/` and `elf_union/static/assets/anim/`, which B owns. Model: **GPT-6.3 Astra** (or the newest listed), **medium** reasoning, **standard** speed.

```
Read AGENTS.md, docs/FINAL-PLAN.md sections 4B and 4C, and blender/README.md. Blender is installed on this computer; find blender.exe (usually C:\Program Files\Blender Foundation\Blender <version>\blender.exe) and run it headless with --background --python. Work only inside blender/ and elf_union/static/assets/anim/. Do not touch any other files.

TASK: extend blender/make_assets.py (keep every existing function and output unchanged, same camera in studio()) to add ONLY:
1. A celebrate clip for each companion (penguin, red-panda, otter, reindeer), cosy mood: squash, jump, one 360-degree spin, land; about 1.5 seconds at 24 fps. Parent each companion's parts to an empty and keyframe the empty (location, rotation, scale) so it moves as one.
2. A reindeer turntable: Rudy (cosy mood, wearing the ugly sweater from build_outfit) spins 360 degrees in 2.5 seconds at 24 fps.
Render 512 x 512, transparent film, Cycles, ELF_ASSET_SAMPLES default 16, denoising on. Save PNG frames to a temp folder, combine them with Pillow into animated WebP with transparency: elf_union/static/assets/anim/<companion>/celebrate.webp (Pillow loop=1 so it plays once) and elf_union/static/assets/anim/reindeer/turntable.webp (loop=0, loops forever). Frame duration 42 ms. Delete the temp frames. Add ELF_ASSET_ONLY values "anim" to render just these, and add 3 lines to blender/README.md on how.

Test on penguin first and report the frame count and file size, then render the rest. Keep each file under 2 MB (lower samples or size if needed). Report files with sizes and total render time.
```
When it's done: **Commit** on `frontend` → **Push origin**. It joins `main` with the frontend pull request (or a second one). The web app picks the clips up automatically; no extra prompt needed.

**Optional polish with the model's video skills (cheap):** record 20 seconds of the app with **Windows + Alt + R**, attach the video in the Codex chat and paste:
```
Watch this recording of our app. List the 5 most visible problems with motion, timing, layout or polish, ranked by how much a hackathon judge would notice, and fix the top 3 with the smallest changes. Run pytest -q.
```

---

## Prompt 3C: Telegram shortcut (C, ~2:10, branch `telegram`, after 3A is merged)

Before this prompt: put `TELEGRAM_BOT_TOKEN=...` in `.env` (from BotFather) and add `WEB_URL=http://127.0.0.1:8000`. Never paste the token into Codex or the chat.

```
Read AGENTS.md and docs/FINAL-PLAN.md section 9. Match docs/screens/app-05-telegram-shortcut.png and phone-04-telegram.png.

TASK: replace elf_union/bot.py with the Telegram shortcut bot (python-telegram-bot v21, long polling) that uses the same database, pipeline.py and game.py as the web app, user "demo".
- /start: one short welcome with the commands and an Open Workshop button.
- /add <text>, plus any typed or forwarded message: "Here's what I got" with Looks right / Fix buttons -> check_and_decide -> if fine or tight: save with source telegram, award +5 via game.py, reply "Added to your week ✅ +5 🪙"; if strike or already short: one-line reason and buttons "Use <best slot> · +10", "Keep it anyway", "Draft reply". Accepting a slot saves it and awards +10 via game.py.
- /today: tomorrow's daily check (score, label, tip, Apply fix button only when a move exists).
- /coins: coins, level, streak.
- Every result has an "Open Workshop" button linking to WEB_URL.
- Errors are caught, logged with a correlation ID and answered with a friendly message. Never log message text, tokens or keys.
Add run_all.py that starts uvicorn (elf_union.web:app on 127.0.0.1:8000) and the bot together, and stops both cleanly on Ctrl+C. Add tests only for new logic (the /add path through pipeline and game with FixtureClient, and no double award). Update README with `python run_all.py`. Run pytest -q.
```
Commit message: `Telegram shortcut bot`

Check yourself: `python run_all.py`, then on a phone send `/add lunch fri 12pm the usual mala place` to the bot and watch the laptop's week.

---

## Prompt 4: audit and polish (about 3:15, only if credit and time allow)

```
Read AGENTS.md. Use the sleep-engine-auditor skill in .agents/skills to audit elf_union/engine.py against docs/SPEC.md sections 6 and 16, and audit game.py day_score against docs/FINAL-PLAN.md section 5. For each confirmed bug: failing test first, then the smallest fix. Then review web.py, bot.py, ai.py, validate.py and calendar_sync.py as a strict reviewer for: unhandled errors, AI output bypassing the validators, sleep numbers in drafts, coins awarded twice, raw text, keys, tokens or the iCal URL being logged or stored, and prompt injection. Fix only HIGH-severity issues and list the rest. Run pytest -q and report.
```
Commit message: `Audit fixes`

---

## Fix template (use whenever something breaks)

```
Read AGENTS.md. Something is broken; fix only this, with the smallest change.

What I did: <the command, button or Telegram message>
What I expected: <expected>
What happened: <paste the exact error or wrong output, only the relevant lines>
Relevant file(s): <file names if you know them>

If it is a logic bug, write a test that reproduces it first. Run pytest -q. Report the cause in one line and what you changed.
```

## Small tweak template

```
Read AGENTS.md. Change only <file>: <exact change>. Do not touch other files. Run pytest -q.
```

## Credit-saving rules

- Medium reasoning, normal speed. Run `/new` before each prompt.
- Run tests, the server and the bot yourself in PowerShell. Only ask Codex when something fails, using the Fix template.
- For "what does this code do?" questions, ask ChatGPT or GitHub Copilot instead of Codex.
- If Codex starts going in circles on the same error twice, press Esc and paste the Fix template with the exact error.

## Submission checklist (ready by 4:10pm)

- [ ] `git status` shows no `.env`. No keys, tokens or iCal link in any file, screenshot or video
- [ ] `pytest -q` passes (take a screenshot)
- [ ] README: what it is (3 lines), screenshots, setup, `uvicorn elf_union.web:app` / `python run_all.py`, `python demo.py --scenario supper --fixtures`
- [ ] 60 to 90 second demo video following FINAL-PLAN section 10
- [ ] Short "How we used Codex" note: what Codex built per prompt, where it failed, what we fixed
- [ ] Repo made **public** (GitHub → Settings → General → bottom → Change visibility), then submit the link
