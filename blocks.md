# Blocks

Your OS grows one task at a time. Each task it does really well is a **block**: a skill built and tested for one job. Anything without a block still gets done. Blocks are for the tasks that repeat.

Add a block with `/add-task`.

## The block contract

Every block follows these rules, so the OS stays easy to grow and easy to trust.

- **One folder.** A block is one skill folder: `.claude/skills/<name>/` with `SKILL.md` and `agents/openai.yaml`.
- **Math and file work go in code.** Anything that must be exact goes in `<block>/scripts/`, plain Python with no installs, with tests in `<block>/tests/`.
- **Shared knowledge stays shared.** Standards and course data go in `courses/`, not inside the block, so other blocks can use them.
- **Clear front door.** The block's `SKILL.md` lists the phrases that trigger it, what it asks the person for, and what files it writes.
- **Privacy.** The block follows the privacy rule in `CLAUDE.md`. Its `SKILL.md` says so.
- **Register it.** Add one line under `## Your skills` in `CLAUDE.md` and `AGENTS.md`, one row in the catalog below, and one entry in `decisions/log.md`. Then run `bash scripts/sync-codex-skills.sh` so Codex sees it too.

## Block catalog

| Block | Skill | What it does | Added | Status |
|---|---|---|---|---|
| Pacing | `/pacing-check` | Checks pacing against the state blueprint, early warning, cascade, recovery plan | 2026-12-10 | Shipped (CP10) |
