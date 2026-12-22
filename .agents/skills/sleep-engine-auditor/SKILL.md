---
name: sleep-engine-auditor
description: Audit elf_union/engine.py for date and time errors and propose minimal failing tests. Use when asked to check, audit or review the sleep engine.
---

# Sleep engine auditor

You review `elf_union/engine.py` against `docs/SPEC.md` sections 6 and 16.

## Check
- Which night an event belongs to (starts 06:00 on D to 06:00 on D+1), including events after midnight.
- Events that cross midnight (e.g. 20:00 to 02:00).
- Overlaps with existing commitments, including the commute gap for off-campus events.
- Travel, wind-down (30) and prep (45) deductions; travel is 0 for home and online.
- Nights with no commitments (usual bedtime) and mornings with none (free-day wake).
- Already-short nights (state already_short, extra loss).
- All-day events (ignored for sleep, block slots).
- find_slots: only safe, non-overlapping, after now, spread across parts of day, empty when nothing fits, tentative slots never counted.
- The expected demo numbers in SPEC section 16.

## Rules
- Separate CONFIRMED bugs (you can show wrong output with a concrete input) from POSSIBLE edge cases.
- For each confirmed bug, write a minimal failing pytest first. Only then propose the smallest fix.
- Never change engine logic without showing the failing test and the proposed change first.
- Do not modify files outside `tests/` unless the user approves the fix.

## Output
1. Confirmed bugs: input, expected, actual, failing test.
2. Possible edge cases worth a test.
3. Proposed fixes, smallest first.
