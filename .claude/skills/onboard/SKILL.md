---
name: onboard
description: Use when a teacher or staff member says "set me up", "onboard me", "let's get started", or has just opened their AI OS for the first time. Runs the 6-question intake and writes the context files. Re-run any time to refresh.
---

# Onboard

Learn who the person is (a teacher, or school or district staff) so every later task starts with context. One flow: interview, then write files.

## Step 1: Read the intake

Read `intake.md`. Check which of Q1-Q6 still show `[Your answer here]` or other bracket placeholders.

- **All answered:** skip to Step 3.
- **Some answered:** say which are done and ask: fill the rest now, or set up from what's there?
- **None answered:** run Step 2.

## Step 2: The interview

Ask one question at a time, Q1 to Q6, using the wording in `intake.md`. Write each answer into `intake.md` right away so the teacher can stop and resume.

- **Q2:** get dates as real dates. Teachers: if they only know "the semester", ask for first and last day of class. Staff: ask for the next real deadline for each responsibility.
- **Q3:** samples must be pasted as sent. If the teacher starts typing a new one, stop them kindly: "Paste one you already sent. Typing a fresh one here changes how it sounds."
- **Q4:** push for specifics, once. "Grading" becomes "grading 120 essays every two weeks." "Paperwork" becomes "reconciling 40 purchase orders every month." If the answer is already specific, move on.
- Follow the privacy rule in `CLAUDE.md`. If a student name comes up, leave it out of the file and say so in one line.
- Six questions is the cap. Don't add more.

## Step 3: Write the context files

In one batch. If any of these files or `CLAUDE.md` and `AGENTS.md` already have content, copy them to `context/archive/<YYYY-MM-DD-HHMM>/` first.

1. `context/about-me.md`: Q1, plus Q5 (allowed AI tools).
2. `context/my-work.md`: Q2. Teachers: one section per class with these fields: course, course code, schedule (`block` or `regular`), class length (minutes), first day, last day. If the course code matches a folder in `courses/`, note the path. Staff: one section per responsibility with its cycle and next deadline.
3. `context/voice.md`: Q3 samples verbatim, with a short list of patterns (greeting, length, sign-off, tone).
4. `context/time-sinks.md`: Q4 as a numbered list. This is where `/add-task` looks first.
5. `context/priorities.md`: Q6.
6. `CLAUDE.md` and `AGENTS.md`: replace `{{Name}}`, `{{Role}}`, `{{School}}`, `{{District}}`, `{{Work}}` (courses for a teacher, main responsibilities for staff). On a re-run the placeholders are already filled: update the title and the first paragraph with the new name, role, school, district, and work instead. Keep both files identical. Change nothing else.

## Step 4: Close

Print three lines, nothing else:

```
Done. Your OS knows you, your work, and how you write.
Try it: ask me anything you'd normally do by hand.
When something repeats, say "add a task."
```
