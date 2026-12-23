#!/usr/bin/env python3
"""Pacing check: early warning, cascade, and recovery against a state blueprint.

Reads a course folder (course.json + blueprint.csv) and a teacher's day-by-day
calendar CSV, then answers, as of a date:

  1. Early warning: is the current unit running past its blueprint share?
  2. Cascade: if the plan holds (or the teacher adds N more days), which
     later standards lose time?
  3. Recovery: how should the remaining class days be re-split?

Target hours = blueprint weight x course hours for the schedule type.
Class-level data only: one mastery % for the whole class.

Usage:
  pacing_check.py --course courses/CP10 --calendar my-pacing.csv --validate
  pacing_check.py --course courses/CP10 --calendar my-pacing.csv \
      --as-of 2027-02-10 --mastery 55 [--extra-days 5] [--schedule block|regular]
"""
import argparse
import csv
import json
import re
import sys
from collections import OrderedDict
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

HEADER = ["day", "date", "weekday", "unit", "standard", "instructional_minutes", "notes"]
WATCH_DAYS = 1.0   # over target by up to this many days -> WATCH
MASTERY_OK = 70    # class mastery % considered ready to move on


@dataclass
class Course:
    code: str
    title: str
    course_hours: float
    labels: dict = field(default_factory=dict)
    blueprint: OrderedDict = field(default_factory=OrderedDict)


# ---------- loading ----------

def load_course(course_dir, schedule="block"):
    course_dir = Path(course_dir)
    cfg_path, bp_path = course_dir / "course.json", course_dir / "blueprint.csv"
    for p in (cfg_path, bp_path):
        if not p.is_file():
            raise FileNotFoundError(f"Course folder is missing {p}")
    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    hours = cfg["course_hours"]
    if schedule not in hours:
        raise ValueError(f"Schedule '{schedule}' not in course.json (choose: {', '.join(hours)})")
    blueprint = OrderedDict()
    with open(bp_path, encoding="utf-8-sig", newline="") as f:
        for row in csv.reader(f):
            if len(row) >= 3 and re.fullmatch(r"\d+\.00", row[0].strip()):
                blueprint[row[0].strip()] = {
                    "title": row[1].strip(),
                    "weight": float(row[2].strip().rstrip("%")) / 100,
                }
    if not blueprint:
        raise ValueError(f"No essential standards found in {bp_path}")
    return Course(cfg["code"], cfg["title"], float(hours[schedule]), cfg.get("labels", {}), blueprint)


def load_calendar(path):
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(f"Calendar not found: {path}")
    rows = []
    with open(path, encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != HEADER:
            raise ValueError(f"Calendar header must be exactly: {','.join(HEADER)}")
        for n, r in enumerate(reader, start=1):
            try:
                rows.append({
                    "day": int(r["day"]),
                    "date": date.fromisoformat(r["date"]),
                    "unit": r["unit"],
                    "standard": r["standard"].strip() or None,
                    "hours": int(r["instructional_minutes"]) / 60,
                })
            except (TypeError, ValueError) as e:
                raise ValueError(f"Calendar row {n} can't be read ({e})") from None
    if not rows:
        raise ValueError(f"Calendar has no days: {path}")
    return rows


def typical_day_hours(rows):
    """Most common length of a teaching day, in hours (ignores one-off long or short days)."""
    counts = {}
    for r in rows:
        if r["standard"]:
            counts[r["hours"]] = counts.get(r["hours"], 0) + 1
    if not counts:
        raise ValueError("Calendar has no teaching days")
    return max(counts, key=lambda h: (counts[h], h))


def validate_calendar(rows, course):
    """Return a list of problems; empty means the calendar is valid."""
    probs = []
    valid = ", ".join(course.blueprint)
    for i, r in enumerate(rows):
        n = i + 1
        if r["day"] != n:
            probs.append(f"day {r['day']}: day numbers must run 1, 2, 3... (expected {n})")
        if i and r["date"] <= rows[i - 1]["date"]:
            probs.append(f"day {n}: date {r['date']} is not after the previous day's date")
        if r["standard"] and r["standard"] not in course.blueprint:
            probs.append(f"day {n}: standard {r['standard']} is not in the blueprint (valid: {valid})")
        minutes = r["hours"] * 60
        if not 0 <= minutes <= 600:
            probs.append(f"day {n}: instructional_minutes must be 0-600")
        elif (minutes == 0) != (r["standard"] is None):
            probs.append(f"day {n}: use 0 minutes exactly when standard is empty")
    if not any(r["standard"] for r in rows):
        probs.append("calendar has no instructional days")
    return probs


# ---------- core math ----------

def targets(course):
    return {s: b["weight"] * course.course_hours for s, b in course.blueprint.items()}


def hours_by_standard(rows, course):
    h = {s: 0.0 for s in course.blueprint}
    for r in rows:
        if r["standard"] in h:
            h[r["standard"]] += r["hours"]
    return h


def apply_extra_days(rows, as_of, extra_days):
    """Teacher stays `extra_days` more days on the current unit.

    End-of-course dates are fixed, so the remaining instructional sequence
    shifts later and its last `extra_days` days fall off the end.
    """
    if extra_days <= 0:
        return [dict(r) for r in rows]
    done = [r for r in rows if r["date"] <= as_of]
    current = next((r for r in reversed(done) if r["standard"]), None)
    if current is None:
        raise ValueError("No class day on or before --as-of")
    future = [dict(r) for r in rows if r["date"] > as_of]
    instr_idx = [i for i, r in enumerate(future) if r["standard"]]
    if extra_days > len(instr_idx):
        raise ValueError("More extra days than class days left")
    original = [(future[i]["unit"], future[i]["standard"]) for i in instr_idx]
    shifted = [(current["unit"], current["standard"])] * extra_days + original
    for k, i in enumerate(instr_idx):
        future[i]["unit"], future[i]["standard"] = shifted[k]
    return [dict(r) for r in done] + future


def recovery_plan(course, done_hours, remaining_days, hours_per_day, current_std):
    """Split remaining class days in proportion to each standard's unmet need.

    An over-target current standard gets 1 wrap-up day. Largest-remainder rounding.
    """
    tgt = targets(course)
    need = {s: max(0.0, tgt[s] - done_hours.get(s, 0.0)) for s in course.blueprint}
    alloc = {s: 0 for s in course.blueprint}
    days_left = remaining_days
    if current_std in need and need[current_std] == 0 and days_left > 0:
        alloc[current_std] = 1
        days_left -= 1
    total_need = sum(need.values())
    if total_need == 0 or days_left <= 0:
        return alloc, need
    raw = {s: days_left * need[s] / total_need for s in course.blueprint}
    for s in course.blueprint:
        alloc[s] += int(raw[s])
    leftover = days_left - sum(int(raw[s]) for s in course.blueprint)
    for s in sorted(course.blueprint, key=lambda s: raw[s] - int(raw[s]), reverse=True)[:leftover]:
        alloc[s] += 1
    return alloc, need


# ---------- report ----------

def label(course, std, n=30):
    t = course.labels.get(std, course.blueprint[std]["title"].rstrip("."))
    return t if len(t) <= n else t[: n - 1] + "…"


def report(course, rows, as_of, mastery, extra_days):
    tgt = targets(course)
    done = [r for r in rows if r["date"] <= as_of]
    if not done:
        raise ValueError(f"{as_of} is before the first class day ({rows[0]['date']})")
    hpd = typical_day_hours(rows)  # hours in a normal class day
    current = next((r for r in reversed(done) if r["standard"]), None)
    if current is None:
        raise ValueError("No class day on or before that date yet")
    cur = current["standard"]
    done_h = hours_by_standard(done, course)
    future = [r for r in rows if r["date"] > as_of]
    remaining_days = sum(1 for r in future if r["standard"])
    out = []
    p = out.append

    p(f"PACING CHECK  |  {course.code} {course.title}  |  as of {as_of.isoformat()}")
    p(f"Class day {done[-1]['day']} of {len(rows)}. Current unit: {current['unit']}  [std {cur}]")
    p(f"Class mastery on current unit: {mastery}%")
    p("")

    # 1. Early warning
    over = (done_h[cur] - tgt[cur]) / hpd
    plan_final = hours_by_standard(rows, course)[cur]
    p("1) EARLY WARNING")
    p(f"   Std {cur} so far: {done_h[cur]:.1f} hrs  |  blueprint share: {tgt[cur]:.1f} hrs")
    if remaining_days == 0:
        p("   Status: course complete. See final gaps below.")
    elif over <= 0 and tgt[cur] - plan_final >= hpd / 2:
        short = tgt[cur] - plan_final
        p(f"   Status: SHORT. The plan ends this standard {short:.1f} hrs (about "
          f"{short/hpd:.0f} class days) under its share, with {remaining_days} class days left.")
    elif over <= 0:
        p(f"   Status: ON TRACK. {-over:.1f} days left in this standard's share.")
    else:
        level = "WATCH" if over <= WATCH_DAYS else "WARNING"
        p(f"   Status: {level}. {over:.1f} days past this standard's share.")
        if mastery < MASTERY_OK:
            p(f"   Mastery is {mastery}% (under {MASTERY_OK}%). Holding the whole class longer")
            p("   squeezes later standards (see cascade). Recommended: move on, spiral")
            p("   these skills into the next unit, and reteach in small groups.")
        else:
            p(f"   Mastery is {mastery}%. Class is ready: wrap up and move on.")
    p("")

    # 2. Cascade
    extra_days = min(extra_days, remaining_days)
    scen = [0] + ([extra_days] if extra_days else [])
    finals = [hours_by_standard(apply_extra_days(rows, as_of, n), course) for n in scen]
    p("2) CASCADE: end-of-semester hours vs target, by standard")
    cols = ["Gap*"] if len(scen) == 1 else ["Plan", f"+{extra_days}d"]
    p(f"   {'Std':<5}{'Topic':<32}{'Weight':>7}{'Target':>8}" + "".join(f"{c:>8}" for c in cols))
    for s, b in course.blueprint.items():
        line = f"   {s:<5}{label(course, s):<32}{b['weight']*100:>6.0f}%{tgt[s]:>8.1f}"
        line += "".join(f"{fh[s] - tgt[s]:>+8.1f}" for fh in finals)
        p(line)
    p("   * gap = planned hrs minus target hrs. Negative = short.")
    worst = min(course.blueprint, key=lambda s: finals[-1][s] - tgt[s])
    wgap = finals[-1][worst] - tgt[worst]
    if wgap < 0:
        p(f"   Biggest hit: std {worst} ({label(course, worst)}, "
          f"{course.blueprint[worst]['weight']*100:.0f}% of the blueprint) is "
          f"{-wgap:.1f} hrs short, about {-wgap/hpd:.0f} class days.")
    if extra_days:
        lost = {s: finals[0][s] - finals[1][s] for s in course.blueprint if finals[0][s] > finals[1][s]}
        if lost:
            parts = ", ".join(f"std {s} loses {h:.1f} hrs" for s, h in lost.items())
            p(f"   Cost of +{extra_days} days: {parts}. End-of-course test dates don't move.")
    p("")

    # 3. Recovery
    if remaining_days == 0:
        p("Course complete. Final gaps above.")
        return "\n".join(out)
    planned = {s: 0 for s in course.blueprint}
    for r in future:
        if r["standard"]:
            planned[r["standard"]] += 1
    alloc, _ = recovery_plan(course, done_h, remaining_days, hpd, cur)
    avg_left = sum(r["hours"] for r in future if r["standard"]) / remaining_days
    p(f"3) RECOVERY PLAN: re-split the {remaining_days} remaining class days")
    p(f"   {'Std':<5}{'Topic':<32}{'Planned':>8}{'Recommend':>10}{'End gap':>9}")
    for s in course.blueprint:
        end_gap = done_h[s] + alloc[s] * avg_left - tgt[s]
        p(f"   {s:<5}{label(course, s):<32}{planned[s]:>8}{alloc[s]:>10}{end_gap:>+9.1f}")
    instr = sum(r["hours"] for r in rows if r["standard"])
    if instr < course.course_hours:
        p(f"   Only {instr:.0f} of {course.course_hours:.0f} hrs are class time, so no plan closes every gap.")
    p("   Days already spent can't be taken back. Spiral over-target skills into later units.")
    return "\n".join(out)


# ---------- CLI ----------

def _run(argv):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--course", required=True, help="course folder, e.g. courses/CP10")
    ap.add_argument("--calendar", required=True, help="teacher calendar CSV")
    ap.add_argument("--schedule", default="block", help="block or regular")
    ap.add_argument("--validate", action="store_true", help="check the calendar and stop")
    ap.add_argument("--as-of", help="YYYY-MM-DD")
    ap.add_argument("--mastery", type=int, help="class-level %% passing the current unit check")
    ap.add_argument("--extra-days", type=int, default=0, help="what-if: more days on the current unit")
    a = ap.parse_args(argv)

    course = load_course(a.course, a.schedule)
    rows = load_calendar(a.calendar)
    if a.validate:
        probs = validate_calendar(rows, course)
        if probs:
            print("\n".join(probs))
            return 1
        print(f"OK: {len(rows)} days, {sum(1 for r in rows if r['standard'])} instructional")
        return 0
    if a.as_of is None or a.mastery is None:
        raise ValueError("--as-of and --mastery are required unless --validate")
    if not 0 <= a.mastery <= 100:
        raise ValueError("--mastery must be between 0 and 100")
    if a.extra_days < 0:
        raise ValueError("--extra-days can't be negative")
    try:
        as_of = date.fromisoformat(a.as_of)
    except ValueError:
        raise ValueError(f"--as-of must be YYYY-MM-DD, got {a.as_of}") from None
    print(report(course, rows, as_of, a.mastery, a.extra_days))
    return 0


def main(argv=None):
    try:
        return _run(argv)
    except (ValueError, FileNotFoundError, KeyError, json.JSONDecodeError) as e:
        print(f"Error: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
