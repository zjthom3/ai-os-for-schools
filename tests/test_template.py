"""Structural tests for the AI OS template."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


PRIVACY = "Class-level data only. Never store student names, IDs, or individual scores."


class TestCore(unittest.TestCase):
    def test_manuals_identical_and_have_privacy_rule(self):
        a, c = read("AGENTS.md"), read("CLAUDE.md")
        self.assertEqual(a, c)
        self.assertIn(PRIVACY, c)
        self.assertIn("## Your skills", c)

    def test_core_is_task_agnostic(self):
        manual = read("CLAUDE.md")
        head, rest = manual.split("## Your skills", 1)
        tail = rest.split("\n## ", 1)[1] if "\n## " in rest else ""
        core = {"CLAUDE.md (outside Your skills)": head + tail,
                "intake.md": re.sub(r"```.*?```", "", read("intake.md"), flags=re.S),
                "onboard": read(".claude/skills/onboard/SKILL.md")}
        for name, text in core.items():
            self.assertNotIn("pacing", text.lower(), name)

    def test_agnostic_check_ignores_teacher_answers(self):
        answered = "## Q4\n\n```\n1. Re-planning my pacing\n```\n"
        self.assertNotIn("pacing", re.sub(r"```.*?```", "", answered, flags=re.S))

    def test_core_is_role_and_state_agnostic(self):
        intake = read("intake.md")
        self.assertIn("Staff and admins", intake)
        self.assertIn("{{Role}}", read("CLAUDE.md"))
        for name in ("CLAUDE.md", "intake.md", "README.md", ".claude/skills/onboard/SKILL.md"):
            self.assertIsNone(re.search(r"\bNC\b|North Carolina", read(name)), name)

    def test_intake_has_six_questions(self):
        self.assertEqual(len(re.findall(r"^## Q\d", read("intake.md"), re.M)), 6)


class TestGrowth(unittest.TestCase):
    def test_block_contract_and_catalog(self):
        b = read("blocks.md")
        self.assertIn("## Block catalog", b)
        for must in ("SKILL.md", "scripts/", "courses/", "privacy", "sync-codex-skills.sh"):
            self.assertIn(must, b)

    def test_add_task_skill_follows_contract(self):
        s = read(".claude/skills/add-task/SKILL.md")
        self.assertTrue(s.startswith("---\nname: add-task\n"))
        self.assertIn("blocks.md", s)
        self.assertIn("One task per run", s)


class TestPacingBlock(unittest.TestCase):
    def test_pacing_block_follows_contract(self):
        s = read(".claude/skills/pacing-check/SKILL.md")
        self.assertTrue(s.startswith("---\nname: pacing-check\n"))
        for must in ("--validate", "my-pacing.csv", "confirm", "privacy rule"):
            self.assertIn(must, s)
        self.assertNotIn("\u2014", s)
        self.assertIn("pacing-check", read("blocks.md"))
        self.assertIn("/pacing-check", read("CLAUDE.md"))
        self.assertIn("pacing-check", read("decisions/log.md"))

    def test_pacing_skill_answers_dry_run_questions(self):
        s = read(".claude/skills/pacing-check/SKILL.md")
        for must in ("no row", "class length", "Mon, Tue", "What should I do instead",
                     "doesn't change with --extra-days"):
            self.assertIn(must, s)

    def test_onboard_rerun_updates_names(self):
        s = read(".claude/skills/onboard/SKILL.md")
        self.assertIn("On a re-run", s)
        self.assertIn("CLAUDE.md", s.split("## Step 3", 1)[1].split("1.", 1)[0])

    @unittest.skipUnless((ROOT / "examples").is_dir(), "examples/ removed from this copy")
    def test_sample_calendar_skips_school_holidays(self):
        cal = read("examples/cp10-pacing-spring-2027.csv")
        for holiday in ("2027-02-15", "2027-03-26", "2027-05-31"):
            self.assertNotIn(holiday, cal)


def skills():
    return sorted(p.name for p in (ROOT / ".claude/skills").iterdir() if p.is_dir())


CORE_SKILLS = ("onboard", "add-task")


class TestRegistry(unittest.TestCase):
    def test_every_skill_registered_and_mirrored(self):
        manual = read("CLAUDE.md").split("## Your skills", 1)[1].split("\n## ", 1)[0]
        for s in skills():
            self.assertIn(f"/{s}", manual, f"{s} not in Your skills")
            src = "".join(l if "canonical" in l else l.replace(".claude/skills/", ".agents/skills/")
                          for l in read(f".claude/skills/{s}/SKILL.md").splitlines(keepends=True))
            self.assertEqual(read(f".agents/skills/{s}/SKILL.md"), src, f"{s} mirror stale")

    def test_codex_add_task_builds_in_canonical_folder(self):
        step = read(".agents/skills/add-task/SKILL.md").split("## Step 4", 1)[1].split("## Step 5", 1)[0]
        self.assertIn(".claude/skills/<name>/", step)

    def test_mirror_has_no_orphans(self):
        mirror = sorted(p.name for p in (ROOT / ".agents/skills").iterdir() if p.is_dir())
        self.assertEqual(mirror, skills())

    def test_every_block_references_privacy_rule(self):
        for s in skills():
            if s not in CORE_SKILLS:
                self.assertIn("privacy rule", read(f".claude/skills/{s}/SKILL.md"), s)



class TestExamples(unittest.TestCase):
    def test_readme_explains_pilot_setup(self):
        r = read("README.md")
        for must in ("/onboard", "courses/", "/add-task", "blocks.md"):
            self.assertIn(must, r)


if __name__ == "__main__":
    unittest.main()
