---
name: meeting-notes
description: Turn raw meeting notes into decisions, owned action items and a short recap. Parses the notes, pulls out decisions, action items with an owner and a due date, and open questions, then writes a one-page recap with warnings for anything unassigned or undated. Works in Claude Code, Codex, and Gemini CLI as a skill, and in ChatGPT or Gemini chat as a pasted playbook. Use after any meeting, when the notes are a wall of text, or before sending a follow-up.
---

# Meeting notes

A meeting that ends with a wall of raw notes ends with nothing
decided and nothing owned. This skill turns the wall into the
follow-up: what was decided, who does what by when, and what is
still open -- on one page.

## When to use it

- After any meeting, before anyone forgets what was said.
- When the notes are a wall of text nobody will re-read.
- Before sending a follow-up email or message.
- When action items keep slipping because nobody owned them.

## How it works

### 1. Paste the raw notes

One Markdown file, no formatting rules. Write decisions as
`Decided: ...`, actions as `- [ ] @name do the thing by 2026-12-09`,
`Action: ...`, or `TODO: ...`, and questions as list items ending
with `?` or `Question: ...`. Everything else is context.

```markdown
# Sprint planning 2026-12-07

- Decided: ship the quiz page on Friday
- [ ] @tae write the quiz questions by 2026-12-09
- Action: @kim review the questions by 2026-12-10
- TODO: book the demo room
- Which database should we use for production?
```

### 2. Run the script

```bash
python scripts/notes_to_recap.py notes.md
```

It writes `notes-recap.md` next to the notes file. `--out` picks a
different path, `--stdout` prints instead of writing, and
`--format json` prints the parsed recap as JSON.

The recap has five parts: title and date, decisions, an action-item
table (`Item | Owner | Due`), open questions, and a warnings section
listing every unassigned action item and every item without a date.

Exit codes: `0` recap written, `1` usage error, `2` the notes
contain no decisions and no action items (nothing to recap).

### 3. Assign every unassigned item and date every undated one

The warnings section is the work. For each warning, either give the
item an owner and a date, or delete it -- an item with no owner and
no date is a wish, not a commitment. Re-run the script until the
warnings section is empty.

### 4. Send the recap

Send the recap, not the raw notes. The recap fits on one page and
answers the only questions a follow-up needs to answer.

## The five follow-up questions

The script extracts what is written. These questions catch what is
not. Answer each in one line before sending:

1. **What was decided?** If it is not written down, it did not happen.
2. **Who does what by when?** Every action needs an owner and a date.
3. **What is still open?** The questions nobody answered yet.
4. **What did we explicitly not decide?** The things deferred on purpose.
5. **Who needs to see this?** The people who were not in the room.

## Rules

- An action item without an owner is a wish. Assign it or delete it.
- A decision not written down did not happen. Write it in the
  `Decided:` form so the next recap finds it.
- The recap fits on one page. If it does not, the meeting had too
  many decisions -- split it or cut it.
- Never send raw notes as the follow-up. Nobody re-reads them, and
  the decisions get lost in them.
- A question that stays open across two recaps is a decision being
  avoided. Name it as one.

## Scripts

- `scripts/notes_to_recap.py` -- stdlib-only notes parser and recap
  writer, `--out`, `--stdout`, `--format json`, exit `0`/`1`/`2`.

Runs on Python 3.9+ with no dependencies. Tests live in `tests/`
and use pytest.

## Using this skill outside Claude Code

The skill is plain Markdown plus one standalone script, so it works
anywhere:

- **Claude Code:** copy this directory to `~/.claude/skills/meeting-notes/`
- **Codex:** copy it to `~/.codex/skills/meeting-notes/`
- **Gemini CLI:** copy it to `~/.gemini/skills/meeting-notes/`
- **ChatGPT / Gemini chat:** paste this file into a Custom GPT's or a
  Gem's instructions (or attach it and say "follow this skill"), then
  run the script in a terminal.
