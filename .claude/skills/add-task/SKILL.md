---
name: add-task
description: Use when a teacher or staff member says "add a task", "make this a skill", "I keep doing this", "can you do this every time", or when a task has repeated 3+ times. Scopes one repeat task and builds it as a new block that follows blocks.md.
---

# Add a Task

Turn one repeat task into a block. One task per run. Small and working beats big and half done.

## Step 1: Pick one task

- Read `context/time-sinks.md` and think about what the teacher has asked for lately.
- Propose the single best candidate: the one that repeats most and costs the most time. Say why in one line.
- The teacher confirms or picks another. Lock in one.

## Step 2: Scope it

Ask, one at a time, and write the answers down:

1. What goes in? (files, pasted text, a date, a class)
2. What comes out? (a draft, a table, a plan, a file)
3. What does "done really well" look like? Ask for a real past example if there is one.
4. What must never happen? Always include the privacy rule in `CLAUDE.md`.

## Step 3: Pick the lightest build

- **Saved prompt:** if a good set of instructions is enough, the block is just a `SKILL.md`.
- **Script:** if it needs exact math, dates, or file checks, add a script in the block's `scripts/` folder with tests.

Choose the lighter option when both work.

## Step 4: Build it

Follow `blocks.md` exactly:

1. Create `.claude/skills/<name>/SKILL.md` and `agents/openai.yaml`. Always build here (the canonical folder), even when running in Codex. Step 6 copies it for Codex.
2. Add scripts and tests if Step 3 called for them. Run the tests.
3. Put any standards or course data in `courses/`.

## Step 5: Try it with the teacher

Run the new block on a real example from the teacher. Fix what they don't like. Repeat until they say it's right.

## Step 6: Register it

- One line under `## Your skills` in `CLAUDE.md` and `AGENTS.md` (keep them identical).
- One row in the `## Block catalog` table in `blocks.md`.
- One entry in `decisions/log.md`: what it does, why this task, and what would change it.
- Run `bash scripts/sync-codex-skills.sh`.

## Step 7: Close

One line: what was added and how to call it. Example: "Added `/parent-update`. Say 'write this week's parent update' to use it."
