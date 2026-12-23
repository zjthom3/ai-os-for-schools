"""Tests for the pacing-check block engine."""
import subprocess
import sys
import unittest
from datetime import date
from pathlib import Path

BLOCK = Path(__file__).resolve().parent.parent
ROOT = BLOCK.parent.parent.parent  # repo root
SCRIPT = BLOCK / "scripts" / "pacing_check.py"
sys.path.insert(0, str(BLOCK / "scripts"))
import pacing_check as pc  # noqa: E402

COURSE_DIR = ROOT / "courses" / "CP10"
CAL_PATH = BLOCK / "tests" / "fixtures" / "cp10-sample.csv"
COURSE = pc.load_course(COURSE_DIR)
CAL = pc.load_calendar(CAL_PATH)


def run_cli(args):
    base = {"--course": str(COURSE_DIR), "--calendar": str(CAL_PATH),
            "--as-of": "2027-02-10", "--mastery": "55"}
    for i in range(0, len(args), 2):
        base[args[i]] = args[i + 1]
    argv = [sys.executable, str(SCRIPT)]
    for k, v in base.items():
        argv += [k, v]
    return subprocess.run(argv, capture_output=True, text=True)


class TestEngine(unittest.TestCase):
    def test_fixture_lives_inside_the_block(self):
        self.assertTrue(str(CAL_PATH).startswith(str(BLOCK)), CAL_PATH)

    def test_blueprint_weights_sum_to_100(self):
        self.assertEqual(len(COURSE.blueprint), 6)
        self.assertAlmostEqual(sum(b["weight"] for b in COURSE.blueprint.values()), 1.0)

    def test_targets_block(self):
        t = pc.targets(COURSE)
        self.assertAlmostEqual(t["3.00"], 20.25)
        self.assertAlmostEqual(t["6.00"], 35.1)

    def test_course_hours_by_schedule(self):
        c = pc.load_course(COURSE_DIR, schedule="regular")
        self.assertEqual(c.course_hours, 150)
        self.assertAlmostEqual(pc.targets(c)["6.00"], 39.0)

    def test_full_plan_hours(self):
        h = pc.hours_by_standard(CAL, COURSE)
        self.assertAlmostEqual(h["3.00"], 33.0)
        self.assertAlmostEqual(h["6.00"], 18.0)
        self.assertAlmostEqual(sum(h.values()), 123.0)

    def test_extra_days_preserve_total_and_cut_the_end(self):
        as_of = date(2027, 2, 12)
        base = pc.hours_by_standard(CAL, COURSE)
        new_rows = pc.apply_extra_days(CAL, as_of, 5)
        shifted = pc.hours_by_standard(new_rows, COURSE)
        self.assertAlmostEqual(sum(base.values()), sum(shifted.values()))
        self.assertAlmostEqual(shifted["3.00"] - base["3.00"], 7.5)
        self.assertLess(shifted["6.00"], base["6.00"])
        self.assertEqual([r["standard"] for r in new_rows if r["date"] <= as_of],
                         [r["standard"] for r in CAL if r["date"] <= as_of])

    def test_recovery_uses_all_remaining_days(self):
        as_of = date(2027, 2, 12)
        done = [r for r in CAL if r["date"] <= as_of]
        remaining = sum(1 for r in CAL if r["date"] > as_of and r["standard"])
        alloc, _ = pc.recovery_plan(COURSE, pc.hours_by_standard(done, COURSE), remaining, 1.5, "3.00")
        self.assertEqual(sum(alloc.values()), remaining)
        self.assertEqual(alloc["3.00"], 1)
        self.assertGreater(alloc["6.00"], 12)

    def test_demo_numbers(self):
        out = pc.report(COURSE, CAL, date(2027, 2, 10), 55, 5)
        self.assertIn("WARNING", out)
        self.assertIn("-17.1", out)
        self.assertIn("-23.1", out)

    def test_labels_come_from_course_json(self):
        out = pc.report(COURSE, CAL, date(2027, 2, 10), 55, 0)
        self.assertIn("Functions & exceptions", out)

    def test_validate(self):
        self.assertEqual(pc.validate_calendar(CAL, COURSE), [])
        bad = [dict(r) for r in CAL]
        bad[3]["standard"] = "7.00"
        self.assertTrue(any("7.00" in p and "day 4" in p for p in pc.validate_calendar(bad, COURSE)))

    def test_validate_out_of_order_dates(self):
        bad = [dict(r) for r in CAL]
        bad[5]["date"], bad[6]["date"] = bad[6]["date"], bad[5]["date"]
        self.assertTrue(pc.validate_calendar(bad, COURSE))

    def test_validate_cli_ok(self):
        r = subprocess.run([sys.executable, str(SCRIPT), "--course", str(COURSE_DIR),
                            "--calendar", str(CAL_PATH), "--validate"], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.strip(), "OK: 90 days, 82 instructional")

    def test_weekend_as_of_uses_last_class_day(self):
        sat = pc.report(COURSE, CAL, date(2027, 2, 13), 55, 0)
        fri = pc.report(COURSE, CAL, date(2027, 2, 12), 55, 0)
        self.assertEqual(sat.splitlines()[1:], fri.splitlines()[1:])

    def test_after_end_reports_final_state(self):
        out = pc.report(COURSE, CAL, date(2027, 7, 1), 80, 0)
        self.assertIn("day 90 of 90", out)
        self.assertIn("Course complete", out)
        self.assertNotIn("RECOVERY PLAN", out)
        self.assertNotIn("days left", out)

    def test_cli_errors_are_one_line(self):
        for args in (["--mastery", "550"], ["--as-of", "2026-01-01"], ["--course", "courses/NOPE"]):
            r = run_cli(args)
            self.assertEqual(r.returncode, 2, args)
            self.assertTrue(r.stderr.startswith("Error:"), r.stderr)
            self.assertNotIn("Traceback", r.stderr)


class TestReviewFixes(unittest.TestCase):
    def _long_day_cal(self):
        rows = [dict(r) for r in CAL]
        rows[1]["hours"] = 3.0  # one double block
        return rows

    def test_typical_day_ignores_one_long_day(self):
        self.assertAlmostEqual(pc.typical_day_hours(self._long_day_cal()), 1.5)

    def test_recovery_end_gaps_stay_honest_with_long_day(self):
        out = pc.report(COURSE, self._long_day_cal(), date(2027, 2, 13), 55, 0)
        rec = out.split("RECOVERY PLAN", 1)[1]
        gaps = [float(l.split()[-1]) for l in rec.splitlines() if l.strip()[:4] in {"1.00", "2.00", "3.00", "4.00", "5.00", "6.00"}]
        self.assertEqual(len(gaps), 6)
        self.assertTrue(any(g < 0 for g in gaps), gaps)

    def test_not_on_track_when_plan_leaves_standard_short(self):
        out = pc.report(COURSE, CAL, date(2027, 5, 24), 80, 0)
        self.assertNotIn("ON TRACK", out)
        self.assertIn("SHORT", out)

    def test_empty_calendar_is_one_line_error(self):
        import tempfile
        with tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False) as f:
            f.write(",".join(pc.HEADER) + "\n")
        r = subprocess.run([sys.executable, str(SCRIPT), "--course", str(COURSE_DIR), "--calendar", f.name,
                            "--as-of", "2027-02-10", "--mastery", "55"], capture_output=True, text=True)
        self.assertEqual(r.returncode, 2)
        self.assertTrue(r.stderr.startswith("Error:"), r.stderr)


if __name__ == "__main__":
    unittest.main()
