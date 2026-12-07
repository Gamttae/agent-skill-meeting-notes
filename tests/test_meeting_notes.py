"""Tests for notes-to-recap: extraction, warnings, recap output."""

import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from notes_to_recap import parse_notes, render_recap  # noqa: E402

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"

SAMPLE = """# Sprint planning 2026-12-07

We agreed to freeze the API for this release.

- Decided: ship the quiz page on Friday
- Decision: use SQLite for the demo
- [ ] @tae write the quiz questions by 2026-12-09
- Action: @kim review the questions by 2026-12-10
- TODO: book the demo room
- Which database should we use for production?
- Question: who presents the demo?

Notes: the API freeze was unanimous.
"""


def test_action_checkbox_owner_and_date():
    actions = parse_notes(SAMPLE)["actions"]
    assert actions[0] == {
        "item": "write the quiz questions",
        "owner": "tae",
        "due": "2026-12-09",
    }


def test_action_prefix_owner_and_date():
    actions = parse_notes(SAMPLE)["actions"]
    assert actions[1] == {
        "item": "review the questions",
        "owner": "kim",
        "due": "2026-12-10",
    }


def test_todo_action_is_unassigned_and_undated():
    actions = parse_notes(SAMPLE)["actions"]
    assert actions[2] == {
        "item": "book the demo room",
        "owner": "unassigned",
        "due": "no date",
    }


def test_decisions_both_spellings():
    assert parse_notes(SAMPLE)["decisions"] == [
        "ship the quiz page on Friday",
        "use SQLite for the demo",
    ]


def test_decision_case_insensitive():
    notes = parse_notes("- decided: go with plan B\n- DECISION: keep the old logo\n")
    assert notes["decisions"] == ["go with plan B", "keep the old logo"]


def test_open_questions_both_forms():
    assert parse_notes(SAMPLE)["questions"] == [
        "Which database should we use for production?",
        "who presents the demo?",
    ]


def test_title_and_date():
    recap = parse_notes(SAMPLE)
    assert recap["title"] == "Sprint planning 2026-12-07"
    assert recap["date"] == "2026-12-07"


def test_warnings_list_unassigned_and_undated():
    warnings = parse_notes(SAMPLE)["warnings"]
    assert "Unassigned: book the demo room" in warnings
    assert "No due date: book the demo room" in warnings
    assert not any("write the quiz questions" in w for w in warnings)


def test_context_keeps_other_lines():
    context = parse_notes(SAMPLE)["context"]
    assert "We agreed to freeze the API for this release." in context
    assert "Notes: the API freeze was unanimous." in context
    assert not any("Decided" in c for c in context)


def test_plain_line_action_prefix():
    actions = parse_notes("Action: @lee send the invite by 2026-12-08\n- Decided: go\n")["actions"]
    assert actions == [{"item": "send the invite", "owner": "lee", "due": "2026-12-08"}]


def test_action_wins_over_question():
    recap = parse_notes("- [ ] Should we ship Friday?\n- Decided: ship\n")
    assert len(recap["actions"]) == 1
    assert recap["questions"] == []


def test_render_recap_shape():
    recap = render_recap(parse_notes(SAMPLE))
    assert recap.startswith("# Recap: Sprint planning 2026-12-07 (2026-12-07)")
    assert "| write the quiz questions | tae | 2026-12-09 |" in recap
    assert "## Warnings" in recap
    assert "## Open questions" in recap


def test_render_recap_no_none_when_sections_filled():
    recap = render_recap(parse_notes(SAMPLE))
    assert "- None." not in recap


def test_render_recap_no_warnings_section_when_clean():
    notes = "- Decided: go\n- [ ] @tae ship it by 2026-12-09\n"
    assert "## Warnings" not in render_recap(parse_notes(notes))


def run_cli(notes_path, *extra):
    return subprocess.run(
        [sys.executable, str(SCRIPTS / "notes_to_recap.py"), str(notes_path), *extra],
        capture_output=True,
        text=True,
    )


def test_cli_writes_default_recap_file(tmp_path):
    notes = tmp_path / "notes.md"
    notes.write_text(SAMPLE)
    result = run_cli(notes)
    assert result.returncode == 0
    recap = tmp_path / "notes-recap.md"
    assert recap.is_file()
    assert "## Action items" in recap.read_text()
    assert "Recap written to" in result.stdout


def test_cli_stdout(tmp_path):
    notes = tmp_path / "notes.md"
    notes.write_text(SAMPLE)
    result = run_cli(notes, "--stdout")
    assert result.returncode == 0
    assert "# Recap:" in result.stdout
    assert not (tmp_path / "notes-recap.md").exists()


def test_cli_json_output(tmp_path):
    notes = tmp_path / "notes.md"
    notes.write_text(SAMPLE)
    result = run_cli(notes, "--format", "json")
    assert result.returncode == 0
    data = json.loads(result.stdout)
    assert data["title"] == "Sprint planning 2026-12-07"
    assert len(data["actions"]) == 3
    assert len(data["decisions"]) == 2
    assert len(data["questions"]) == 2
    assert len(data["warnings"]) == 2


def test_cli_empty_notes_exit_two(tmp_path):
    notes = tmp_path / "notes.md"
    notes.write_text("# Weekly sync\n\nJust catching up, no decisions today.\n")
    result = run_cli(notes)
    assert result.returncode == 2


def test_cli_missing_file_exit_one(tmp_path):
    result = run_cli(tmp_path / "nope.md")
    assert result.returncode == 1
