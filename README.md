# AI OS for Schools

An AI operating system for one person at a school or district: teachers, front office, and administrators. It runs in Claude (desktop app or Claude Code) or Codex.

It learns who you are, how you write, and what eats your time. Then it helps with any task, and grows one repeat task at a time. Each task it does really well is a **block**.

It works in any state and any subject. Your standards and course data are inputs you add.

## How it works

1. **It knows you.** `/onboard` asks six questions and saves your role, your work, your writing style and your time sinks as plain files you can read and edit.
2. **It does any task.** Drafts, plans, bulletins, reports. No special skill needed. You see a draft before anything goes out.
3. **It grows.** When a task keeps repeating, `/add-task` turns it into a block.
4. **Judgment stays with you.** It drafts and does the math. You decide.

**Privacy rule:** class-level data only. The instructions tell the AI never to store student names, IDs, or individual scores. Use an AI tool your district approves.

## Get started

1. Download or clone this repo. Make one copy per person, and keep that copy private once it has your answers in it.
2. Open the folder in the Claude desktop app, Claude Code, or Codex.
3. Run `/onboard`. It takes about 15 minutes.
4. Ask for something you'd normally do by hand.
5. When something repeats, run `/add-task`.

## What's inside

| Path | What it is |
|---|---|
| `CLAUDE.md` / `AGENTS.md` | Your operating manual (identical files) |
| `intake.md` | Six onboarding questions, for teachers or staff |
| `.claude/skills/onboard/` | Runs the intake and writes `context/` |
| `.claude/skills/add-task/` | Turns one repeat task into a new block |
| `.claude/skills/pacing-check/` | Sample block for teachers: pacing against state standards |
| `.agents/skills/` | Codex copy of the skills (generated, don't edit) |
| `blocks.md` | How blocks are built, and the list so far |
| `courses/` | Standards and course data. `CP10` is a sample. |
| `examples/` | Made-up pacing guide and class calendar to try |
| `decisions/log.md` | Why each block was added |

## Try the sample block

```
python3 .claude/skills/pacing-check/scripts/pacing_check.py --course courses/CP10 --calendar examples/cp10-pacing-spring-2027.csv --schedule block --as-of 2027-02-10 --mastery 55
```

## Add a course

Works for any state and subject.

1. Get the course's standards from the state education department or the district: a test blueprint with weights if one exists, otherwise the standards list, course framework, or district curriculum map. Any format (PDF, web page, spreadsheet) is fine.
2. Convert it to `courses/<CODE>/blueprint.csv`, one row per top-level standard: `1.00,"Standard text",15%`. Weights must add up to 100%. If the state publishes no weights, set them with the teacher or curriculum lead (for example, by planned share of class time) and say so in `course.json`.
3. Write `courses/<CODE>/course.json`, using `courses/CP10/course.json` as the model: `code`, `title`, `state`, `course_hours` for `block` and `regular`, and short `labels` per standard. Add `"weights_source"` if the weights are not from the state.

## Add a block

Run `/add-task`, or build it by hand following `blocks.md`. After any skill change, run:

```
bash scripts/sync-codex-skills.sh
python3 -m unittest discover -s tests
```

## Tests

```
python3 -m unittest discover -s tests
python3 -m unittest discover -s .claude/skills/pacing-check/tests
```

## Credit

Parts are based on [AIS-OS](https://github.com/nateherkai/AIS-OS) by Nate Herk, used under the MIT License. See `THIRD-PARTY-NOTICES.md`.
