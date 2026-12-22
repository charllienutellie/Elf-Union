# Elf Union API contract

The backend (`elf_union/web.py`, Prompt 3A) and the front end (`elf_union/static/`, Prompt 3B) are built in parallel by different people. Both MUST follow these shapes exactly. All times are ISO 8601 with `+08:00`. All responses are JSON. Errors are always:

```json
{ "ok": false, "error": "not_enough_coins", "message": "You need 10 more coins." }
```

Error codes: `not_enough_coins`, `level_too_low`, `not_available`, `already_owned`, `not_owned`, `slot_required`, `bad_request`, `ai_unavailable`, `calendar_failed`.

## Shared objects

`Profile`
```json
{
  "companion": "penguin",
  "mood": "cosy",
  "coins": 110,
  "xp": 70,
  "level": 2,
  "xp_into_level": 40,
  "xp_for_next_level": 50,
  "streak": 2,
  "equipped": { "companion": "penguin", "background": "winter-workshop", "hat": "santa-hat", "body": null, "neck": null },
  "scarf_colour": "red",
  "owned": ["penguin", "red-panda", "otter", "cosy-room", "winter-workshop", "starter-scarf", "santa-hat"],
  "badges": [],
  "calendar_connected": false
}
```
`mood` is one of `cosy`, `yawning`, `grumpy`. `level` thresholds: 1 = 0 XP, 2 = 30, 3 = 80, 4 = 150.

`Reward` (returned by any action that can award coins)
```json
{ "coins_awarded": 10, "xp_awarded": 10, "level_up": true, "new_level": 3, "badge": "first-strike-averted" }
```
`coins_awarded` and `xp_awarded` are 0, `level_up` is false and `badge` is null when nothing was awarded.

`Event`
```json
{ "id": "seed-thu-cca", "title": "CCA", "category": "cca", "start": "2027-01-14T18:00:00+08:00", "end": "2027-01-14T21:00:00+08:00", "location_type": "campus", "source": "seed" }
```
`source` is one of `seed`, `google`, `app`, `telegram`.

`Slot`
```json
{ "id": "S1", "start": "2027-01-16T19:00:00+08:00", "end": "2027-01-16T21:00:00+08:00", "label": "Sat 7pm", "sleep_minutes": 705, "sleep_label": "11h 45m", "reward_coins": 10 }
```

## Endpoints

### `GET /api/profile` → `{ "ok": true, "profile": Profile }`

### `POST /api/profile/animal`
Body `{ "companion": "otter", "scarf_colour": "green" }` → `{ "ok": true, "profile": Profile }`

### `POST /api/understand`
Body `{ "text": "supper after cca thurs 1030 prata w jh" }` →
```json
{
  "ok": true,
  "invite": {
    "category": "supper", "title": "Prata supper",
    "start": "2027-01-14T22:30:00+08:00", "end": "2027-01-15T00:30:00+08:00",
    "location_label": "Prata place", "location_type": "offsite",
    "missing": [], "summary_for_confirm": "Prata supper · Thu 14 Jan · 10:30pm–12:30am"
  }
}
```
The front end shows `summary_for_confirm` with **Looks right** / **Fix**. Fix lets the user edit title, date, start, end and place, then calls `/api/check` with the edited invite.

### `POST /api/check`
Body `{ "invite": <invite from /api/understand, possibly edited> }` →
```json
{
  "ok": true,
  "check_id": "c_8f2a1b",
  "night_label": "Thursday night",
  "sleep_before_minutes": 495, "sleep_before_label": "8h 15m",
  "sleep_after_minutes": 285, "sleep_after_label": "4h 45m",
  "floor_minutes": 420, "floor_label": "7h",
  "state": "strike",
  "conflict": false,
  "mood": "grumpy",
  "companion_line": "That's under your 7h floor. I've found better times.",
  "slots": [Slot, Slot],
  "recommended_slot_id": "S1",
  "action": "decline_counter",
  "question": null, "question_options": [],
  "draft_reply": "Can't do tonight, I'm over capacity! Sat 7pm instead?",
  "draft_reply_formal": "Sorry, I can't make it tonight. Would Saturday at 7pm work?",
  "why_lines": ["Bedtime: CCA ends 21:00 + 60 min travel + 30 min wind-down = 22:30", "..."]
}
```
`state` is `fine`, `tight`, `strike` or `already_short`. `action` is `accept`, `decline_counter`, `decline` or `ask`. When `action` is `ask`, show `question` with `question_options` as buttons and send the answer to `/api/answer`.

### `POST /api/answer`
Body `{ "check_id": "c_8f2a1b", "answer": "Yes, it's compulsory" }` → same shape as `/api/check`, plus `"reward": Reward`.

### `POST /api/accept`
Body `{ "check_id": "c_8f2a1b", "choice": "S1" }` (or `"choice": "original"` to keep the original time) →
```json
{ "ok": true, "event": Event, "reward": Reward, "profile": Profile, "gcal_link": "https://calendar.google.com/calendar/render?action=TEMPLATE&..." }
```
Choosing a slot that keeps the floor gives +10; accepting an original invite that is `fine` or `tight` gives +5; keeping a `strike` gives 0.

### `GET /api/week` → `{ "ok": true, "days": [Day, ...] }` (7 days starting today by `clock()`)
`Day`
```json
{ "date": "2027-01-14", "label": "Thu", "events": [Event], "sleep_minutes": 495, "sleep_label": "8h 15m", "state": "fine", "fuel": 1.0 }
```
`fuel` is sleep ÷ floor, capped at 1.0 (the bar height).

### `POST /api/review` → tomorrow's daily check
```json
{
  "ok": true,
  "date": "2027-01-15", "day_label": "Friday",
  "score": 62, "label": "Borderline",
  "lines": [
    { "mark": "ok", "text": "Sleep Friday night 8h 45m (floor 7h)" },
    { "mark": "bad", "text": "Work 5pm–10pm with no break" },
    { "mark": "warn", "text": "No dinner gap between 5pm and 9pm" },
    { "mark": "ok", "text": "7h booked: within your limit" }
  ],
  "verdict_line": "Friday's a bit naughty to you.",
  "tip": "Pack dinner to eat on your work break.",
  "move": null,
  "reward": Reward
}
```
`label` is `Nice`, `Borderline` or `Naughty`. `mark` is `ok`, `bad` or `warn`. `move` is null or `{ "id": "M1", "event_id": "...", "to_start": "...", "to_end": "...", "label": "Move essay to Wed 6pm" }`; show **Apply fix · +5** only when it isn't null.

### `POST /api/review/apply`
Body `{ "move_id": "M1" }` → `{ "ok": true, "reward": Reward, "profile": Profile }`

### `GET /api/shop`
```json
{
  "ok": true,
  "now": "2026-12-22T12:45:00+08:00",
  "seasons": [{ "id": "christmas-2026", "name": "Christmas Collection 2026", "ends": "2026-12-31T23:59:00+08:00", "days_left": 9, "banner": "Christmas Collection 2026 · limited time", "status": "active" }],
  "items": [
    { "id": "reindeer", "name": "Rudy the Reindeer", "slot": "companion", "price": 120, "season": "christmas-2026", "limited": true, "min_level": 1,
      "state": "need_coins", "coins_needed": 10, "description": "Christmas 2026 only. Yours forever once bought.",
      "art": { "still": "/static/assets/companions/reindeer/cosy.png" } }
  ],
  "profile": Profile
}
```
`state` is one of `equipped`, `owned`, `claimable`, `buyable`, `need_coins`, `locked_level`, `coming_soon` (expired items are not returned). Art paths: companions `/static/assets/companions/<id>/cosy.png`; outfits `/static/assets/outfits/<id>/<companion>.png` (the front end fills in the current companion; the starter scarf uses `starter-scarf-<colour>`); backgrounds `/static/assets/backgrounds/<id>.jpg`; coming-soon items have `"art": null`.

### `POST /api/shop/buy` and `POST /api/shop/claim`
Body `{ "item_id": "reindeer" }` → `{ "ok": true, "profile": Profile, "reward": Reward }`

### `POST /api/shop/equip` → Body `{ "item_id": "elf-hat" }` · `POST /api/shop/unequip` → Body `{ "slot": "hat" }`
Both return `{ "ok": true, "profile": Profile }`.

### `POST /api/calendar/import`
Body `{ "url": "<secret iCal link>" }` or `{ "ics_text": "BEGIN:VCALENDAR..." }` or `{ "demo": true }` (imports `data/demo_calendar.ics`) →
`{ "ok": true, "imported": 9, "skipped_duplicates": 4, "profile": Profile }`. The URL is never returned.

### `POST /api/demo/reset` → `{ "ok": true, "profile": Profile }`

## Front-end mock mode
Until the backend is merged, the front end runs with `?mock=1` in the URL, using the example responses above saved in `elf_union/static/mock/*.json` (one file per endpoint, e.g. `check.json`, `shop.json`). The real API is used whenever `?mock=1` is absent. Mock mode stays in the code for the demo backup.
