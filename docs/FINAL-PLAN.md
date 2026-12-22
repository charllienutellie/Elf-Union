# Elf Union: final product plan (overrides SPEC where they differ)

SPEC.md still defines the engine, AI layer, validator, pipeline, storage rules and tests (sections 2 and 5 to 10, 13 to 18). This file defines the final product shape: a gamified web app ("the Workshop") that works on laptop and phone, with Google Calendar read-only import and a Telegram shortcut bot. If this file and SPEC disagree about the product, this file wins.

Reference screens in `docs/screens/`:
- Desktop: `web-01` to `web-04`, `app-01` to `app-05`
- Phone: `phone-01` to `phone-05`
- Telegram: `app-05-telegram-shortcut`, `phone-04-telegram`

## 1. Product in one paragraph

Elf Union is a web app where your animal companion protects your sleep. You add an invite by tapping **+** and typing or pasting it in your own words. The AI reads it, you confirm, and the deterministic engine shows what saying yes does to your sleep. If it breaks your sleep floor, the companion offers engine-checked better times and can draft a reply. Good choices earn coins and XP, which buy limited seasonal companions and outfits (Christmas: the reindeer). Every day the app gives a Naughty or Nice check of your schedule with one fix. Your Google Calendar is read through its private iCal link, and agreed plans are added back with a one-tap "Add to Google Calendar" link. A Telegram bot is a shortcut for adding invites; it uses the same database, so changes appear in the web app.

Pitch line: "Elf Union reads your Google Calendar so it knows your real week, but it never touches your calendar without you."

## 2. Extra rules (on top of SPEC section 2)

1. Code computes every score, coin and XP amount. The AI only writes words and picks from engine-checked options.
2. The app never writes to Google Calendar. It only reads the iCal feed and offers a pre-filled "Add to Google Calendar" link.
3. The iCal URL is a secret: store it only in the local database, never log, print, commit or display it after saving (show "Connected ✓" instead).
4. Single demo user (`user_id = "demo"`) shared by the web app and the bot. Account linking is future work.

## 3. Extra stack

FastAPI + uvicorn (web server and JSON API), icalendar (parse the feed), vanilla HTML, CSS and JavaScript served from `elf_union/static/` (no build step, no framework). Add `fastapi`, `uvicorn`, `icalendar`, `httpx` to requirements.txt.

## 4. Game rules (`elf_union/game.py`, pure functions, fully tested)

Coins and XP (code awards these, never the AI; each award is stored with a reason so it is never given twice for the same event or day):
| Action | Coins | XP |
|---|---|---|
| Accept an engine-suggested better time that keeps the sleep floor | +10 | +10 |
| Accept an invite that already fits (state fine or tight) | +5 | +5 |
| Apply the daily check's fix | +5 | +5 |
| Answer the companion's question | +3 | +3 |
| Daily check comes out Nice (70+), at most once per date | +8 | +8 |
| Declining, or "Keep it anyway" on a strike | 0 | 0 |

Streak: the number of nights in a row at or above the floor. It is display-only today (no automatic bonus), so opening pages never changes coins. A +15 streak bonus is future work.

Levels by total XP: L1 0, L2 30, L3 80, L4 150. Any award that crosses a threshold returns `level_up=True` so the UI can celebrate.

Companions: penguin, red panda, otter are free (pick one at the start). Reindeer: 120 coins, `season="christmas-2026"`, `available_until=2026-12-31T23:59:00+08:00` (checked against the real date, not ELF_DEMO_NOW), `limited=True`; once bought it is yours forever. Lunar New Year dragon: shown as "coming soon", not buyable. Buying needs enough coins and the required level; coins never go below 0.

Shop items (slot, price, rule): Santa hat (hat, 20, limited), Ugly Xmas sweater (body, 40, limited), Candy-cane scarf (neck, 15, limited), Snow-globe room (room, 50, limited), Golden bell (neck, 60, needs Level 3). One item per slot equipped; equipping a new item in a slot unequips the old one.

Moods (from the next night's engine state): fine → "cosy", tight → "yawning", strike or already_short → "grumpy".

Badges: First Strike Averted (first accepted better time), Nice List (first Nice daily check), Big Spender (first limited item bought).

Demo profile after `POST /api/demo/reset` (also reloads the seed week and clears added events): penguin, Santa hat owned and equipped, 110 coins, 70 XP (Level 2, 10 XP from Level 3), streak 2. So in the demo, accepting Sat 7pm (+10 coins, +10 XP) gives exactly 120 coins and Level 3, and the reindeer can be bought live.

## 5. Daily Naughty or Nice check

It checks **tomorrow** (the evening-planning check), based on `clock()`. With demo now Thu 14 Jan 16:00 it checks **Fri 15 Jan**.

`game.day_score(day, commitments, settings) -> DayScore`. Start at 100 and subtract:
- that night's sleep (engine) below the floor: −40; tight (below floor + 30 min): −15
- a continuous busy stretch of commitments (gaps under 30 min count as busy) whose part inside 08:00–21:00 is 4h or more: −20 (once per day)
- no free gap of 45 min or more between commitments inside 17:00–21:00 for dinner: −18

Only commitments count as busy here; travel time is ignored for the day score (it already counts in the sleep engine).
- more than 10h of commitments that day: −10

Label: Nice 70+, Borderline 40 to 69, Naughty under 40. Every check, passed or failed, produces one breakdown line (✓, ✗ or !).

Expected results with the seed week (must be covered by tests):
- **Fri 15 Jan = 62 Borderline.** Lines: "✓ Sleep Friday night 8h 45m (floor 7h)", "✗ Work 5pm–10pm with no break" (17:00–21:00 inside the window = 4h), "! No dinner gap between 5pm and 9pm", "✓ 7h booked: within your limit". (100 − 20 − 18 = 62)
- Thu 14 Jan = 100 Nice (tutorial and CCA only; 60-minute dinner gap 17:00–18:00).

Safe moves: code builds up to 3 candidate fixes by moving one **flexible** event (study, project, social, meal; never lecture, tutorial, work, cca) to an engine-checked slot that keeps every night at or above the floor and removes a deduction. Fri 15 has no flexible events, so its safe-move list is empty: the AI writes a practical tip with no move (for example packing dinner for the work break) and the UI hides "Apply fix". When a move exists, the UI shows "Apply fix · +5".

`ai.review_day(score, breakdown, safe_moves, tone) -> DayReview(verdict_line, tip, chosen_move_id | None)`. The AI never changes the score or label. The validator sets `chosen_move_id` to None if it is not in the list, and replaces the tip with a template if it contains a time or number that is not in the breakdown or the chosen move. FixtureClient has a `review_fri` fixture so the demo works without the API.

Note: the mock-up screens show a Thursday check scoring 62 with different lines. They show the layout only. The numbers and lines in this file are the ones to build and test.

## 6. Calendar (`elf_union/calendar_sync.py`)

- `import_ical(url_or_text, user_id)`: fetch with httpx (10 s timeout) or accept pasted .ics text, parse with icalendar, convert to structured events (title kept only as a short label, category, start, end, location type unknown → campus). Expand only the next 14 days. Skip any event matching an existing one by title (case-insensitive) and start within 5 minutes.
- `gcal_add_link(event) -> str`: `https://calendar.google.com/calendar/render?action=TEMPLATE&text=...&dates=YYYYMMDDTHHMMSS/YYYYMMDDTHHMMSS&ctz=Asia/Singapore&details=Added%20by%20Elf%20Union&location=...` (URL-encode every field).
- For the demo, also ship `data/demo_calendar.ics` matching the seed week so import works with no Google account.

## 7. Web API (`elf_union/web.py`, FastAPI)

- `POST /api/understand {text}` → Invite + confirm card
- `POST /api/check {invite}` → before/after sleep, state, slots, AI decision, draft reply, why text, mood
- `POST /api/answer {answer}`, `POST /api/accept {choice: "original" | slot_id}` → saves event, awards coins/XP, returns new profile, level-up flag, badge, gcal link
- `GET /api/week` → 7 days with events (with `source`: seed, google, app, telegram) and nightly fuel
- `POST /api/review`, `POST /api/review/apply`
- `GET /api/profile`, `POST /api/profile/animal`
- `GET /api/shop`, `POST /api/shop/buy`, `POST /api/shop/equip`
- `POST /api/calendar/import {url | ics_text}`
- `GET /api/notice.png` (optional Grievance Notice)
- `POST /api/demo/reset`
- `GET /` serves the front end.

## 8. Front end (`elf_union/static/index.html`, `app.css`, `app.js`)

Screens: companion picker (first run), Home (companion + speech bubble + mood, daily check card, week fuel bars), + Add sheet (text box, paste hint, "Fill in manually", Check it), invite result (confirm card, before → after fuel bars, companion line, better-time buttons with coin rewards, Draft a reply, Keep it anyway, Add to Google Calendar after accepting), Shop, Me (companion, badges, Connect Google Calendar, demo reset).

Companions and outfits are inline SVG layers (copy the shapes from the screens: body, then room, body item, neck item, hat). Animations: fuel bar drain and refill, stamp slam on the verdict, coins flying to the counter, confetti and "Level up!" on level-up, companion bob/yawn by mood.

Responsive: at 600px and wider use the desktop layout (`web-01` to `web-04`, `app-01` to `app-04`); under 600px use the phone layout (`phone-01` to `phone-05`): single column, fixed bottom tab bar (Home, Week, Shop, Me), floating red + button above it, buttons at least 44px tall. The week view refreshes `/api/week` every 5 seconds so Telegram additions appear with a "via Telegram" tag.

## 9. Telegram shortcut (`elf_union/bot.py`)

Replaces SPEC section 11. Same database, `pipeline.py` and `game.py`, user `demo`. `/add <text>` and forwarded or typed messages → confirm buttons → engine check → "Added to your week ✅ +5 🪙" or clash + "Use <better time> · +10", "Keep it anyway", "Draft reply". `/today` → daily check + "Apply fix". `/coins` → coins, level, streak. Every result has an "Open Workshop" button to `WEB_URL` (default `http://127.0.0.1:8000`). `run_all.py` starts uvicorn and the bot together.

## 10. Demo script (90 seconds, every number checked against the engine)

1. Reset demo. Home: penguin in a Santa hat, 110 coins, Level 2. Tomorrow's check: Friday 62 Borderline with the work-without-a-break tip.
2. Tap +, type `supper after cca thurs 1030 prata w jh`, confirm "Prata supper · Thu 14 Jan · 10:30pm–12:30am". Fuel drains 8h 15m → 4h 45m, STRIKE stamp, companion grumpy.
3. Tap "Sat 7pm · +10" (Sat night 11h 45m). Fuel refills, coins fly 110 → 120, "Level up! Level 3", badge First Strike Averted, "Add to Google Calendar" appears. Optionally show "Draft a reply".
4. Shop: buy the reindeer (120 → 0 coins), confetti, "Yours forever".
5. Phone: `/add lunch fri 12pm the usual mala place` in Telegram → confirm → "Added to your week ✅ +5 🪙" (Friday night stays 8h 45m) → the laptop's Workshop week shows it "via Telegram" within 5 seconds.
