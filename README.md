# agent-skill-meeting-notes

A portable agent skill for turning raw meeting notes into decisions,
owned action items, and a short recap. It parses the notes, pulls out
decisions, action items with an owner and a due date, and open
questions, then writes a one-page recap with warnings for anything
unassigned or undated. It works in Claude Code, Codex, and Gemini
CLI as a skill, and in ChatGPT or Gemini chat as a pasted playbook.

A meeting that ends with a wall of raw notes ends with nothing
decided and nothing owned.

## Install

```bash
git clone https://github.com/Gamttae/agent-skill-meeting-notes.git
```

Then copy the directory into your agent's skills folder (same `SKILL.md`
format works in all of them):

| Tool | Skills folder |
| --- | --- |
| Claude Code | `~/.claude/skills/meeting-notes` |
| Codex | `~/.codex/skills/meeting-notes` |
| Gemini CLI | `~/.gemini/skills/meeting-notes` |
| ChatGPT / Gemini chat | paste `SKILL.md` into a Custom GPT's or Gem's instructions, or attach it and say "follow this skill" |

`SKILL.md` at the repo root is the skill; `scripts/` holds its tool.

## Use the script directly

No Claude needed — the script is plain Python 3.9+, zero dependencies.

```bash
python scripts/notes_to_recap.py notes.md
python scripts/notes_to_recap.py notes.md --stdout
```

It writes `notes-recap.md` next to the notes file. Exit codes: `0`
recap written, `1` usage error, `2` the notes contain no decisions
and no action items.

## Before and after

Raw notes:

```markdown
# Sprint planning 2026-12-07

- Decided: ship the quiz page on Friday
- [ ] @tae write the quiz questions by 2026-12-09
- TODO: book the demo room
- Which database should we use for production?
```

Recap:

```markdown
# Recap: Sprint planning 2026-12-07 (2026-12-07)

## Decisions
- ship the quiz page on Friday

## Action items
| Item | Owner | Due |
| --- | --- | --- |
| write the quiz questions | tae | 2026-12-09 |
| book the demo room | unassigned | no date |

## Open questions
- Which database should we use for production?

## Warnings
- Unassigned: book the demo room
- No due date: book the demo room
```

## The five follow-up questions

1. What was decided?
2. Who does what by when?
3. What is still open?
4. What did we explicitly not decide?
5. Who needs to see this?

## Development

Tests need pytest (`pip install pytest`); `python -m unittest` finds
0 tests because the suite is plain test functions, not unittest.TestCase classes.

```bash
python -m pytest          # 19 tests
```

## License

MIT
