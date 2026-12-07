"""Turn raw meeting notes into decisions, owned action items, and a recap.

Parses a Markdown notes file and pulls out what a follow-up needs:
decisions, action items with an owner and a due date, and open
questions. Everything else becomes context. The recap is one page:
title and date, decisions, an action-item table, open questions,
and a warnings section for items with no owner or no date.

Action items are list items containing TODO, "action:", or "- [ ]"
(plus plain lines starting with "TODO:" or "Action:"). The owner is
the first @name in the line, or "unassigned"; the due date is the
first YYYY-MM-DD in the line, or "no date". Decisions are lines
starting with "Decided:" or "Decision:" (case-insensitive). Open
questions are list items ending with "?" or lines starting with
"Question:".

Exit codes: 0 = recap written, 1 = usage error, 2 = the notes contain
no decisions and no action items (nothing to recap).
"""

from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys

HEADING_RE = re.compile(r"^(#{1,6})\s+(.*)$")
LIST_ITEM_RE = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+(.*)$")
CHECKBOX_RE = re.compile(r"^\[.\]\s+")
OWNER_RE = re.compile(r"@([A-Za-z0-9_][A-Za-z0-9_.-]*)")
DATE_RE = re.compile(r"\b(\d{4}-\d{2}-\d{2})\b")
DECISION_RE = re.compile(r"^(?:decided|decision)\s*:\s*(.*)$", re.IGNORECASE)
QUESTION_PREFIX_RE = re.compile(r"^question\s*:\s*(.*)$", re.IGNORECASE)
ACTION_PREFIX_RE = re.compile(r"^(?:todo|action)\s*:\s*(.*)$", re.IGNORECASE)


def _clean_action_text(text: str) -> str:
    """Strip the marker, the TODO/Action prefix, @owner, and dates."""
    text = CHECKBOX_RE.sub("", text).strip()
    prefix = ACTION_PREFIX_RE.match(text)
    if prefix:
        text = prefix.group(1).strip()
    text = OWNER_RE.sub("", text)
    text = DATE_RE.sub("", text)
    text = re.sub(r"\s+(by|before)\s*$", "", text)
    return re.sub(r"\s+", " ", text).strip(" -")


def _parse_action(content: str) -> dict | None:
    lowered = content.lower()
    is_action = (
        "[ ]" in content
        or "todo" in lowered.split()
        or "todo:" in lowered
        or "action:" in lowered
    )
    if not is_action:
        return None
    owner = OWNER_RE.search(content)
    due = DATE_RE.search(content)
    return {
        "item": _clean_action_text(content),
        "owner": owner.group(1) if owner else "unassigned",
        "due": due.group(1) if due else "no date",
    }


def parse_notes(text: str) -> dict:
    decisions: list[str] = []
    actions: list[dict] = []
    questions: list[str] = []
    context: list[str] = []
    title = "Meeting recap"

    for line in text.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        heading = HEADING_RE.match(stripped)
        if heading:
            if heading.group(1) == "#" and title == "Meeting recap":
                title = heading.group(2).strip()
            continue

        item = LIST_ITEM_RE.match(stripped)
        content = item.group(1).strip() if item else stripped

        decision = DECISION_RE.match(content)
        if decision:
            decisions.append(decision.group(1).strip())
            continue

        if item:
            action = _parse_action(content)
            if action:
                actions.append(action)
                continue
            question = QUESTION_PREFIX_RE.match(content)
            if question:
                questions.append(question.group(1).strip())
                continue
            if content.endswith("?"):
                questions.append(content)
                continue
        else:
            action = None
            if ACTION_PREFIX_RE.match(content):
                action = _parse_action(content)
            if action:
                actions.append(action)
                continue
            question = QUESTION_PREFIX_RE.match(content)
            if question:
                questions.append(question.group(1).strip())
                continue

        context.append(stripped)

    first_date = DATE_RE.search(text)
    warnings = [
        f"Unassigned: {a['item']}" for a in actions if a["owner"] == "unassigned"
    ] + [f"No due date: {a['item']}" for a in actions if a["due"] == "no date"]
    return {
        "title": title,
        "date": first_date.group(1) if first_date else "no date",
        "decisions": decisions,
        "actions": actions,
        "questions": questions,
        "context": context,
        "warnings": warnings,
    }


def render_recap(recap: dict) -> str:
    lines = [f"# Recap: {recap['title']} ({recap['date']})", "", "## Decisions"]
    if recap["decisions"]:
        lines.extend(f"- {d}" for d in recap["decisions"])
    else:
        lines.append("- None.")
    lines += ["", "## Action items"]
    if recap["actions"]:
        lines += ["| Item | Owner | Due |", "| --- | --- | --- |"]
        lines.extend(
            f"| {a['item']} | {a['owner']} | {a['due']} |" for a in recap["actions"]
        )
    else:
        lines.append("- None.")
    lines += ["", "## Open questions"]
    if recap["questions"]:
        lines.extend(f"- {q}" for q in recap["questions"])
    else:
        lines.append("- None.")
    if recap["warnings"]:
        lines += ["", "## Warnings"]
        lines.extend(f"- {w}" for w in recap["warnings"])
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="notes-to-recap",
        description="Turn raw meeting notes into a short recap.",
    )
    parser.add_argument("notes", help="path to the raw notes Markdown file")
    parser.add_argument("--out", help="where to write the recap (default: <notes>-recap.md)")
    parser.add_argument("--stdout", action="store_true", help="print the recap instead of writing it")
    parser.add_argument("--format", choices=["text", "json"], default="text")
    args = parser.parse_args(argv)

    path = pathlib.Path(args.notes)
    if not path.is_file():
        print(f"notes-to-recap: not a file: {args.notes}", file=sys.stderr)
        return 1
    recap = parse_notes(path.read_text(errors="ignore"))
    if not recap["decisions"] and not recap["actions"]:
        print("notes-to-recap: no decisions and no action items found", file=sys.stderr)
        return 2

    if args.format == "json":
        output = json.dumps(recap, indent=2) + "\n"
        if args.out:
            pathlib.Path(args.out).write_text(output)
            print(f"Recap written to {args.out}")
        else:
            print(output, end="")
        return 0

    output = render_recap(recap)
    if args.stdout:
        print(output, end="")
        return 0
    out = pathlib.Path(args.out) if args.out else path.with_name(f"{path.stem}-recap.md")
    out.write_text(output)
    print(f"Recap written to {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
