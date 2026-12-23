---
name: pacing-check
description: Use when a teacher asks "am I on pace", "pacing check", "am I behind", "how far behind am I", "re-pace my class", "what if I spend more days on this unit", or "import my pacing guide". Checks a class calendar against the state blueprint, warns early about drift, shows the downstream cost, and suggests a recovery plan.
---

# Pacing Check

Catch pacing drift early, show what it costs later in the course, and suggest how to recover. The math runs in a script so the numbers are exact. Your job is the conversation around it.

Follows the privacy rule in `CLAUDE.md`: class-level data only.

## Files

- Course data: `courses/<CODE>/course.json` and `courses/<CODE>/blueprint.csv`.
- Teacher calendar: `courses/<CODE>/my-pacing.csv`.
- Class details (schedule, class length, dates): `context/my-work.md`.
- Script: `.agents/skills/pacing-check/scripts/pacing_check.py`.

Run the script from the AI OS root:

```
python3 .agents/skills/pacing-check/scripts/pacing_check.py --course courses/<CODE> --calendar courses/<CODE>/my-pacing.csv --schedule <block|regular> --validate
python3 .agents/skills/pacing-check/scripts/pacing_check.py --course courses/<CODE> --calendar courses/<CODE>/my-pacing.csv --schedule <block|regular> --as-of YYYY-MM-DD --mastery N [--extra-days N]
```

If `courses/<CODE>/` doesn't exist for the teacher's course, say so and stop. A new course needs its state blueprint added first.

## 1. Import (first run, or "import my pacing guide")

The teacher pastes their pacing guide in any format: weeks, unit names, a table, a list.

1. **Map units to standards.** Use the labels in `course.json` and the blueprint text. Show the mapping as a table: unit, standard, why. Testing, review, assemblies, and exam days map to no standard.
2. **Ask the teacher to confirm the mapping** before writing anything. Fix what they correct.
3. **Turn weeks into class days.** Use the first and last day of class from `context/my-work.md`. Ask about holidays, breaks, and testing days if the guide doesn't show them.
4. **Decide which days get a row.** One row per day the class was scheduled to meet.
   - School closed (holidays, breaks, teacher workdays): no row.
   - Class was scheduled but lost or used for something else (snow day, testing, assembly, review, exams): a row with empty `standard` and `0` minutes.
5. **Write `courses/<CODE>/my-pacing.csv`** with this exact header:
   `day,date,weekday,unit,standard,instructional_minutes,notes`
   - `day`: 1, 2, 3... in date order.
   - `date`: YYYY-MM-DD. `weekday`: three letters (Mon, Tue, Wed).
   - `instructional_minutes`: the class length from `context/my-work.md` on teaching days, `0` on lost days.
6. **Run `--validate`.** Fix every problem it lists and run it again until it prints `OK`.

## 2. Check ("am I on pace?")

Ask only for what's missing:

- The date to check. Default: today.
- One number: what % of the class passed the latest check on the current unit.

Never ask for student names or individual scores. If the teacher shares them, use only the class-level %, don't write them anywhere, and say so in one line.

Run the script with `--as-of` and `--mastery`.

## 3. Explain

Keep it short. In this order:

1. **Status:** ON TRACK, WATCH, or WARNING, and by how many days.
2. **Biggest downstream hit:** which standard loses the most time, in hours and class days, and its share of the blueprint.
3. **Recommendation:** if mastery is low, suggest moving on and reteaching inside the next unit and in small groups, instead of holding the whole class.

Don't read out the whole table. Offer the what-if: "Want to see what N more days on this unit would cost?" Rerun with `--extra-days N` and talk only about the cascade change: which standards lose hours and how many. The recovery plan doesn't change with --extra-days, because it's based on what has been taught so far. Don't present it as new advice.

## 4. "What should I do instead?"

Explain the recovery plan in plain words:

- Lead with the biggest fix: the standard that gains the most days, from how many to how many, and its gap after.
- Name the standards that give up days and why that's safe (they were planned over their blueprint share).
- Small standards that gain a few days (like career or employability skills) don't need their own week. Suggest weaving them in: a careers warm-up, a guest speaker, a mock interview during a project.
- Say plainly if no plan closes every gap.

Offer to update `my-pacing.csv` to the new plan. If the teacher says yes, rewrite the remaining days and run `--validate`.

## 5. Update

When the teacher says what actually happened ("we lost 2 days to testing", "we finished loops a week late"), edit `my-pacing.csv` to match, run `--validate`, then offer a fresh check.
