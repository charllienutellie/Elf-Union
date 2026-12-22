# Elf Union: Codex prompts (final)

Submission deadline 4:25pm; aim to be ready by 4:10pm. Budget: about $100 of Codex credit.

## Before prompt 1 (Driver, about 10 minutes, no credits used)

1. On GitHub: **+ → New repository** → name `elf-union` → Private for now → tick **Add a README** → .gitignore template **Python** → Create. Add teammates under Settings → Collaborators.
2. **Add file → Upload files** and upload the whole kit, keeping folders:
   - `AGENTS.md`, `requirements.txt`, `.env.example`, `.gitignore` (replace GitHub's)
   - `docs/SPEC.md` and `docs/screens/01` to `10` `.png`
   - `.agents/skills/sleep-engine-auditor/SKILL.md` (GitHub's uploader hides dot-folders: if it won't upload, create the file by hand with **Add file → Create new file** and paste its contents)
   - `assets/pip.png` later, once the Showrunner generates Pip (optional)
3. Clone the repo on the Driver's laptop, open it in Codex.
4. Optional, 3 minutes: add the OpenAI Docs MCP (`codex mcp add openaiDeveloperDocs --url https://developers.openai.com/mcp`; if the flag differs, run `codex mcp --help`).
5. In BotFather on Telegram: create **one dev bot** and **one demo bot**, keep both tokens. Create `.env` from `.env.example` on the laptop only. Never commit it.

## Credit-saving rules

- Use **normal speed** and **medium reasoning**. Do not use Fast mode or the highest reasoning setting.
- Run one prompt at a time, in order. Commit after each one passes (`git add -A && git commit -m "..."`).
- If something breaks, use the **Fix template** at the bottom with the exact error, not "fix everything".
- Run `pytest -q` and the bot yourself in the terminal; only ask Codex when something fails.
- For explanations ("what does this function do?"), ask GitHub Copilot's **Ask** box or ChatGPT instead of Codex.

---

## Prompt 1: foundation, engine and tests (about 10:15)

```
Read AGENTS.md and docs/SPEC.md fully before writing code. SPEC.md is the source of truth; follow it exactly.

TASK: build the foundation of the Elf Union repo. Only the parts listed here. Do not build the AI, bot or notice yet.

Create:
1. Package layout from SPEC section 4: elf_union/__init__.py and empty-but-documented stubs for every module listed (each stub has a module docstring explaining its job and a TODO naming the later prompt that fills it).
2. elf_union/config.py: load .env with python-dotenv; expose settings (DB path, model name, fixtures flag) and a clock() function returning timezone-aware "now" in Asia/Singapore, honouring ELF_DEMO_NOW when set.
3. elf_union/models.py: every model in SPEC section 5. Dataclasses for engine types; pydantic v2 models for Invite and Decision (they will be used as Structured Outputs schemas later, so keep fields simple and JSON-friendly).
4. elf_union/engine.py: implement SPEC section 6 completely: night assignment, sleep_for_night, evaluate_invite, find_slots, plus a helper that formats minutes as "4h 45m". Pure functions, no network, no AI. Build the human-readable breakdown lines used by the Why? view (see docs/screens/06-why-breakdown.png).
5. elf_union/store.py: SPEC section 10, SQLite via sqlite3, including load_seed_week(user_id) and reset_user(user_id). No raw text columns.
6. data/seed_week.json: exactly the week in SPEC section 14.
7. elf_union/logging_setup.py: SPEC section 13.
8. tests/test_engine.py: every engine test in SPEC section 17, including the exact demo numbers in SPEC section 16 (8h 15m before, 4h 45m after, strike; Sat 19:00 offered with 11h 45m; lunch fine with 8h 45m).
9. README.md: what Elf Union is (2 lines), setup on Windows and macOS (venv, pip install -r requirements.txt, copy .env.example to .env), how to run tests. Leave placeholders for the bot and demo commands.

CODE COMMENTS: follow the code style in AGENTS.md and SPEC section 18. The team is new to Python, so every module, class and function needs a docstring, and the engine needs step-by-step comments showing the formula with the demo example worked through (e.g. "# Example: CCA ends 21:00 + 60 travel + 30 wind-down = bedtime 22:30").

FINISH: run pytest -q until everything passes. Then report: files created, tests passed/failed, anything in SPEC you could not follow and why.
```

Commit: `git commit -am "Foundation: engine, store, seed week, tests"`

---

## Prompt 2: AI layer, validator, pipeline, demo (about 11:00)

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

Docstrings and comments as in AGENTS.md. Run pytest -q until all tests pass, then run `python demo.py --scenario supper --fixtures` and paste its output in your report.
```

Commit: `git commit -am "AI layer, validator, pipeline, demo"`

---

## Prompt 3: Telegram bot and Grievance Notice (about 12:00)

```
Read AGENTS.md and docs/SPEC.md sections 2, 11 and 12, and look at every image in docs/screens/ (01 to 10). The bot must look and behave like those screens. pipeline.py, engine.py and validate.py are done and tested: reuse them, do not duplicate their logic.

TASK:
1. elf_union/bot.py with python-telegram-bot v21 (async, long polling, Application builder), following SPEC section 11 step by step:
   - /start onboarding with three inline-keyboard questions, then "Meet Pip" (screens 01, 02). Save settings via store.py.
   - /demo loads the seed week; /reset clears the user's data; /help.
   - Text or forwarded messages: send "Pip is reading…" immediately; combine messages that arrive within 2 seconds (typed fragments); use forward_origin.date as sent_at when present, else now; call pipeline.understand; edit the placeholder into the confirm card with Looks right / Fix (screen 03).
   - Fix flow, Looks right flow, strike / fine / ask branches, Draft my reply, Attach Notice, Why?, I'll go anyway, Formal tone, Another time, Add to Google Calendar (calendar template URL, no API) — as in screens 04 to 08 and SPEC section 11.
   - One pending invite per user in context.user_data; sequential processing.
   - Every handler wrapped so errors are logged with the correlation ID and the user gets a friendly fallback from texts.py. Never log message text or the token.
   - Entry point: `python -m elf_union.bot` reads TELEGRAM_BOT_TOKEN from .env.
2. elf_union/notice.py (SPEC section 12) producing a PNG like docs/screens/10-grievance-notice.png. Use assets/pip.png if it exists, otherwise draw a simple elf face with Pillow shapes. Use a default font that exists on Windows and macOS, with a fallback to Pillow's default font. No sleep numbers unless show_numbers=True (RULE 4).
3. tests/test_notice.py: render_notice returns valid PNG bytes and never includes the numbers text when show_numbers is False (check by passing a sentinel string and confirming the function never receives or draws it).
4. Update README: how to create a bot in BotFather, set the token, run the bot, and the demo script order.

Docstrings and beginner comments as in AGENTS.md, especially explaining each Telegram handler and callback. Run pytest -q; all tests must pass. Report what to test manually in Telegram, as a numbered checklist.
```

Commit: `git commit -am "Telegram bot and Grievance Notice"`

---

## Prompt 4: audit and demo polish (about 2:30, only if credits allow)

```
Use the sleep-engine-auditor skill (in .agents/skills; if Codex expects skills elsewhere, check the docs and tell me) to audit elf_union/engine.py against docs/SPEC.md sections 6 and 16. Separate confirmed bugs from possible edge cases. For each confirmed bug: write a failing test first, then the smallest fix.

Then, without changing behaviour, review bot.py, ai.py and validate.py as a strict reviewer for: unhandled exceptions in handlers, model output that could bypass validate.py, sleep numbers leaking into reply_text or the notice, raw text being logged or stored, and prompt injection through invite text. Fix only HIGH-severity issues; list the rest.

Run pytest -q (all must pass) and `python demo.py --scenario supper --fixtures`. Report: bugs found, fixes made, tests added, remaining risks.
```

Commit: `git commit -am "Audit fixes"`

---

## Fix template (use whenever something breaks)

```
Read AGENTS.md. Something is broken; fix only this, with the smallest change.

What I did: <command or Telegram action>
What I expected: <expected>
What happened: <paste the exact error or wrong output, trimmed to the relevant lines>
Relevant file(s): <file names>

Write a test that reproduces it first if it is a logic bug. Run pytest -q. Report the cause in one line and what you changed.
```

## Small tweak template

```
Read AGENTS.md. Change only <file>: <exact change, e.g. "make Pip's go-enjoy line say 'Go, enjoy 🎄'">. Do not touch other files. Run pytest -q.
```

## Using GitHub Copilot (the box on your GitHub home page)

Use Copilot **Ask** for free-form questions about the repo ("explain engine.find_slots", "why is this test failing?") to save Codex credits. Keep building with Codex, because the hackathon is about Codex and the judges may ask how you used it.

## Submission checklist (ready by 4:10pm)

- [ ] Repo public, README has a 3-line description, setup, how to run the bot and `demo.py`
- [ ] `pytest -q` passes; screenshot of the passing run
- [ ] 60 to 90 second demo video (backup recorded at 2:30, final at 3:30 if better)
- [ ] Codex log: what Codex built, where it failed, what we fixed by hand
- [ ] `.env` NOT in the repo; tokens and keys not in any commit
