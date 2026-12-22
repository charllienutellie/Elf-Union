# Elf Union: START HERE (final plan, Codex CLI)

Deadline 4:25pm. Aim to be ready by **4:10pm**. Budget: about $100 of Codex credit, so use **medium reasoning, normal speed**. No Fast mode, no highest reasoning setting.

What we're building is in `docs/FINAL-PLAN.md`: a gamified web app with animal companions that works on laptop and phone, a daily Naughty or Nice check, read-only Google Calendar import plus "Add to Google Calendar" links, and a Telegram shortcut bot.

## Timeline

| Time | Driver (laptop) | Teammates |
|---|---|---|
| 11:50 | Part A: set up the Codex CLI, Python, and the repo | Read FINAL-PLAN.md; make a demo Google account with fake classes |
| 12:05 | Prompt 1: engine and tests | BotFather: create the bot; write the pitch |
| 12:35 | Prompt 2: AI layer (runs over lunch) | Lunch |
| 1:10 | Prompt 3A: backend, game, calendar | Draft README text and the submission write-up |
| 1:50 | Prompt 3B: web app front end | Test each screen as it appears; note bugs exactly |
| **2:40** | **Checkpoint:** do demo steps 1 to 4 work? Yes → Prompt 3C. No → Fix template only, skip Telegram | |
| 2:40 | Prompt 3C: Telegram shortcut | Rehearse the 90-second demo |
| 3:15 | Prompt 4: audit (only if credit and time allow) | Record a backup demo video |
| 3:35 | **Code freeze.** Record the final video, take screenshots | |
| 3:55 | Make the repo public, then submit | |
| 4:10 | Done (deadline 4:25) | |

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
You should see `FINAL-PLAN.md`, `SPEC.md` and 24 screen images.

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

## Prompt 1: foundation, engine and tests (start about 12:05)

```
Read AGENTS.md and docs/SPEC.md fully before writing code, and skim docs/FINAL-PLAN.md so you know where the project is going. For this task SPEC.md is the source of truth; follow it exactly.

TASK: build the foundation of the Elf Union repo. Only the parts listed here. Do not build the AI, web app, game, calendar, bot or notice yet.

Create:
1. Package layout from SPEC section 4 plus elf_union/game.py, elf_union/calendar_sync.py, elf_union/web.py and run_all.py from docs/FINAL-PLAN.md: elf_union/__init__.py and empty-but-documented stubs for every module listed (each stub has a module docstring explaining its job and a TODO naming the later prompt that fills it).
2. elf_union/config.py: load .env with python-dotenv; expose settings (DB path, model name, fixtures flag) and a clock() function returning timezone-aware "now" in Asia/Singapore, honouring ELF_DEMO_NOW when set.
3. elf_union/models.py: every model in SPEC section 5. Dataclasses for engine types; pydantic v2 models for Invite and Decision (they will be used as Structured Outputs schemas later, so keep fields simple and JSON-friendly).
4. elf_union/engine.py: implement SPEC section 6 completely: night assignment, sleep_for_night, evaluate_invite, find_slots, plus a helper that formats minutes as "4h 45m". Pure functions, no network, no AI. Build the human-readable breakdown lines used by the Why? view (see docs/screens/06-why-breakdown.png).
5. elf_union/store.py: SPEC section 10, SQLite via sqlite3, including load_seed_week(user_id) and reset_user(user_id). No raw text columns.
6. data/seed_week.json: exactly the week in SPEC section 14.
7. elf_union/logging_setup.py: SPEC section 13.
8. tests/test_engine.py: every engine test in SPEC section 17, including the exact demo numbers in SPEC section 16 (8h 15m before, 4h 45m after, strike; Sat 19:00 offered with 11h 45m; lunch fine with 8h 45m).
9. README.md: what Elf Union is (2 lines), setup on Windows PowerShell and macOS (python -m venv .venv, activate it, pip install -r requirements.txt, copy .env.example to .env), how to run tests. Leave placeholders for the web app, bot and demo commands.

Create and use a virtual environment at .venv if it does not exist, and install requirements.txt into it before running tests.

CODE COMMENTS: follow the code style in AGENTS.md and SPEC section 18. The team is new to Python, so every module, class and function needs a docstring, and the engine needs step-by-step comments showing the formula with the demo example worked through (e.g. "# Example: CCA ends 21:00 + 60 travel + 30 wind-down = bedtime 22:30").

FINISH: run pytest -q until everything passes. Then report: files created, tests passed/failed, anything in SPEC you could not follow and why.
```

Commit message: `Foundation: engine, store, seed week, tests`

---

## Prompt 2: AI layer, validator, pipeline, demo (start about 12:35, runs over lunch)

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

## Prompt 3A: backend, game, calendar (start about 1:10)

```
Read AGENTS.md and docs/FINAL-PLAN.md fully (FINAL-PLAN wins over SPEC for product shape). Do not change engine.py, ai.py extract/decide, validate.py rules or pipeline.py behaviour unless a failing test proves a bug. The dependencies fastapi, uvicorn, icalendar and httpx are approved and already in requirements.txt; install them into .venv.

TASK (backend only, no HTML yet):
1. elf_union/game.py: everything in FINAL-PLAN section 4 (coins and XP table, award log so nothing is awarded twice, levels, companions, seasonal reindeer with available_until checked against the real date, shop catalogue, buy/equip with level and coin checks, moods from engine state, badges, demo profile) and section 5 (day_score with the exact deductions, breakdown lines, label, safe moves for flexible events only). Pure functions plus small store helpers.
2. store.py: add tables for profile (user, animal, coins, xp, streak, equipped items JSON, owned items JSON, badges JSON), awards (user, reason, key, coins, xp, created_at; unique on user+reason+key) and settings (ical_url). Add a source column to commitments (seed, google, app, telegram). Keep reset_user and load_seed_week working; reset also sets the demo profile from FINAL-PLAN section 4.
3. ai.py: add review_day(score, breakdown, safe_moves, tone) -> DayReview to the AIClient protocol, OpenAIClient (Structured Outputs) and FixtureClient (data/fixtures/review_fri.json). The model never sees or changes the score maths; it writes verdict_line and tip and may pick a chosen_move_id from the list.
4. validate.py: validate_review() as in FINAL-PLAN section 5.
5. elf_union/calendar_sync.py: FINAL-PLAN section 6, including dedupe and gcal_add_link, plus data/demo_calendar.ics matching the seed week. Never log or print the iCal URL.
6. elf_union/web.py: the FastAPI app with every endpoint in FINAL-PLAN section 7, all using pipeline.py and game.py (no duplicated logic), user "demo", now from config.clock(). Serve elf_union/static/ at / (create a placeholder index.html saying "Front end coming in 3B"). Return clear JSON errors, never stack traces.
7. Tests: tests/test_game.py (every row of the coins table, no double awards, level thresholds, reindeer buy at exactly 120 coins, cannot buy without coins or level, equip replaces slot, demo reset values, Fri 15 Jan = 62 Borderline with the four expected lines, Thu 14 Jan = 100 Nice, Fri has no safe moves), tests/test_calendar.py (parse demo_calendar.ics, dedupe, gcal link encoding and dates), tests/test_web.py with FastAPI TestClient and ELF_FIXTURES=1 running the FINAL-PLAN section 10 demo steps 1 to 4 end to end (coins 110 -> 120, level 2 -> 3, reindeer bought -> 0 coins).
8. Update README: how to run the web app (uvicorn elf_union.web:app --reload) and open http://127.0.0.1:8000.

Docstrings and beginner comments as in AGENTS.md. Run pytest -q until everything passes. Report files changed, tests, and anything in FINAL-PLAN you could not follow.
```
Commit message: `Backend: game, daily check, calendar, web API`

---

## Prompt 3B: web app front end (start about 1:50)

```
Read AGENTS.md and docs/FINAL-PLAN.md sections 1, 4, 5, 7, 8 and 10. Look at these images and match their look as closely as you can: docs/screens/web-01 to web-04 and app-01 to app-04 (desktop), phone-01 to phone-05 (phone). The numbers in the images are illustrative; use real data from the API.

TASK: build the front end in elf_union/static/ (index.html, app.css, app.js). Vanilla HTML, CSS and JavaScript only, no frameworks, no build step, no external CDNs (the venue Wi-Fi may be bad).
1. First run: companion picker (penguin, red panda, otter free; reindeer shown locked with the Christmas limited ribbon and price).
2. Home: companion with mood animation and speech bubble, coins, level bar, streak; tomorrow's daily check card (score ring, label stamp, breakdown lines, AI tip, "Apply fix · +5" only when a move exists, "Why this score?"); 7-day week with fuel bars from /api/week.
3. Add flow: floating red + button (phone) / "+ Add invite" button (desktop) opens a sheet with one text box, "Paste a message" hint, "Fill in manually" form link, and Check it. Then the confirm card (Looks right / Fix), then the result: before -> after fuel bars with drain animation, stamp slam (STRIKE / OK), companion line, better-time buttons showing their coin reward, Draft a reply (shows the draft with a Copy button), Keep it anyway. After accepting: coins fly to the counter, refill animation, "Add to Google Calendar" button using the gcal link from the API, level-up overlay with confetti when level_up is true, badge toast.
4. Shop: Christmas Collection banner with a countdown to available_until, reindeer hero card ("Need N more coins" when short), item grid with Buy / Equip / Equipped / level lock, Lunar New Year "coming soon" card. Buying the reindeer shows the "Meet Rudy the Reindeer!" celebration (app-04).
5. Me: companion with equipped items, badges, "Connect Google Calendar" (paste the secret iCal link or import data/demo_calendar.ics; after saving only show "Connected ✓", never the URL), "Reset demo" button.
6. Companions and items are inline SVG layers (room, body, body item, neck item, hat) so outfits really change on the companion everywhere.
7. Responsive: 600px and wider uses the desktop layout; under 600px uses the phone layout with a fixed bottom tab bar (Home, Week, Shop, Me), the floating + above it, and buttons at least 44px tall.
8. The week refreshes every 5 seconds and shows a small "via Telegram" tag on events whose source is telegram.
9. Friendly error toasts if an API call fails; never show raw errors.

Do not change backend logic; if the API is missing something small, add it to web.py with a test. Run pytest -q. Then start the server and check the page loads without console errors. Report what you built and anything not matched.
```
Commit message: `Front end: Workshop web app`

Check yourself: `uvicorn elf_union.web:app --reload`, open http://127.0.0.1:8000 and run the demo script in FINAL-PLAN section 10. To see the phone layout: press F12 in Chrome → click the phone icon → pick an iPhone.

**2:40 checkpoint:** if demo steps 1 to 4 don't work, don't start 3C. Use the Fix template until they do.

---

## Prompt 3C: Telegram shortcut (start about 2:40, only if the checkpoint passed)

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
