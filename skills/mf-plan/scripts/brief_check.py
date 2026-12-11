# /// script
# requires-python = ">=3.12"
# dependencies = ["markdown-it-py>=3,<4"]
# ///
"""Check a hard brief has the shape the cut station needs, before its cut is queued.

Why: 0083-plan-queues D1; 0088-paydown-2 D5; 0091-cut-halts D2; 0097-cross-model D1;
0098-beside D1, D2, security S1; 0103-fewer-rounds D6; 0106-cut-scripts D1, D2, D3.
"""

import argparse
import html
import json
import re
import runpy
import subprocess
import sys
from pathlib import Path
from typing import Any
from urllib.parse import unquote

from markdown_it import MarkdownIt

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import mflib.brief
import mflib.layout
import mflib.line
import mflib.modelsfile

VERIFY_CHECK = (
    Path(__file__).resolve().parents[2]
    / "mf-cut-change"
    / "scripts"
    / "verify_check.py"
)
TAG = re.compile(r"<[^>]*>")
LONE = re.compile(r"\r(?!\n)")
SLUG = mflib.line.SLUG
CHANGE_ID = mflib.line.CHANGE_ID
INLINE_HEADING = re.compile(r"<h[1-6](?:[\s/>]|$)", re.IGNORECASE)
# The parser the brief is read with: CommonMark, and GFM's tables.
# Why: 0103-fewer-rounds design D6.
MARKDOWN = MarkdownIt("commonmark").enable("table")
# The places a brief may name. Why: 0181-autonomous-plan design D27, D32.
URL = re.compile(r"([A-Za-z][A-Za-z0-9+.-]*)://")
DEFINITION = re.compile(r" {0,3}\[[^\]]+\]:\s*(?:<([^>]*)>|(\S+))")
# A link markdown-it refuses, such as `file:`, stays text: its target is read from it.
REFUSED = re.compile(r"\]\(<?([^\s)>]+)|<([A-Za-z][A-Za-z0-9+.-]*:[^\s<>]*)>")
CODE = ("fence", "code_block", "html_block")
LIGHT = "the title says light: /mf-plan <what> depth=hard from=<brief>"
NEITHER = (
    "## Dependencies is neither None. nor a table of item · package · constraint · why"
)


def depth(brief: str) -> str | None:
    """Return the depth check's halt, or None when the title says `hard`."""
    title = next((line for line in brief.splitlines() if line.startswith("# ")), "")
    parts = [part.strip() for part in title[2:].split(" · ")]
    if "hard" in parts:
        return None
    return LIGHT if "light" in parts else "the title names no depth"


def parsed(brief: str) -> tuple[list[str], list[Any]]:
    """Return the brief's lines and its CommonMark tokens.

    Why: 0103-fewer-rounds design D6.
    """
    text = LONE.sub(" ", brief)
    return text.split("\n"), MARKDOWN.parse(text)


def headed(brief: str) -> list[tuple[str, list[str]]]:
    """Return each section's key and the lines under it, in order, per the home."""
    return mflib.brief.headed(*parsed(brief))


def sections(brief: str) -> dict[str, list[str]]:
    """Return the lines under each `# ` or `## ` heading, per the home."""
    return mflib.brief.sections(*parsed(brief))


def halts(heading: str, lines: list[str], rules: dict[str, Any]) -> list[str]:
    """Return a halt for each command of a section's items that breaks `I19`.

    `rules` is `verify_check.py`'s namespace; its `Unparsed` is raised to the caller.
    """
    found: list[str] = []
    for item in mflib.brief.items(lines):
        hidden = rules["SPAN"].sub(lambda span: " " * len(span[0]), item)
        if (label := mflib.brief.LABEL.search(hidden)) is None:
            continue
        for command in rules["commands"](item[label.end() :]):
            text = command.text
            if " " not in text:
                continue
            # Masking hides an unclosed quote; the raw text raises the cut's Unparsed.
            rules["tokens"](text)
            if broken := rules["breaks"](text, rules["tokens"](rules["masked"](text))):
                found.append(f"{heading}: I19 — {' · '.join(broken)}: `{text}`")
    return found


def packages(brief: str, lines: list[str]) -> list[str]:
    """Return a halt for each way `## Dependencies` is out of shape.

    `lines` are `## For the cut`'s, whose heads name the items a row may name.
    """
    rows = mflib.brief.table(*parsed(brief), mflib.brief.DEPENDENCIES)
    if not mflib.brief.shaped(rows):
        return [NEITHER]
    slugs = {
        opened[2].split(" · ")[0].strip("*` ")
        for line in lines
        if (opened := mflib.brief.HEAD.match(line))
    }
    found: list[str] = []
    for number, (item, package, constraint, _) in enumerate(rows[1:], 1):
        if item not in slugs:
            found.append(
                f"## Dependencies row {number} — not an item of ## For the cut:"
                f" `{item}`"
            )
        if not package or not constraint:
            found.append(f"## Dependencies row {number} — no package or constraint")
        elif package.startswith(mflib.brief.NPM_PREFIX) and not mflib.brief.plain_row(
            package, constraint
        ):
            found.append(
                f"## Dependencies row {number} — not an npm package at an exact"
                f" version: {package} {constraint}"
            )
    return found


def unapproved(brief: str) -> list[str]:
    """Return a halt for each `## Dependencies` row: a package needs the person.

    e.g. a row `x · left-pad` → ["a package needs the person: x left-pad"]
    Why: 0181-autonomous-plan design D6.
    """
    rows = mflib.brief.table(*parsed(brief), mflib.brief.DEPENDENCIES) or []
    return [
        f"a package needs the person: {item} {package}"
        for item, package, *_ in rows[1:]
    ]


def is_outside(target: str) -> bool:
    """Return whether a link target or span names a place outside the repository.

    e.g. "../x" → True; "docs/x.md" → False; "/mf-plan" → False
    Why: 0181-autonomous-plan design D27.
    """
    text = unquote(target.strip())
    if url := URL.match(text):
        return url[1].casefold() not in ("http", "https")
    parts = text.split("/")
    return (
        text.startswith("~")
        or text.casefold().startswith("file:")
        or ".." in parts
        or (text.startswith("/") and len([part for part in parts if part]) > 1)
    )


def places(brief: str) -> list[tuple[int, str]]:
    """Return the line and text of each link, image, definition and span, in order.

    A fenced, indented or HTML block holds none. Why: 0181 design D27, D32.
    """
    lines, tokens = parsed(brief)
    found: list[tuple[int, str]] = []
    code: set[int] = set()
    block = (0, 0)
    for token in tokens:
        if token.type in CODE:
            code.update(range(*token.map))
        at = (token.map or block)[0] + 1
        for child in token.children or []:
            if child.type == "link_open":
                found.append((at, child.attrs["href"]))
            elif child.type == "image":
                found.append((at, child.attrs["src"]))
            elif child.type == "code_inline":
                found.append((at, child.content))
            elif child.type == "text":
                found += [(at, m[1] or m[2]) for m in REFUSED.finditer(child.content)]
        block = token.map or block
    for number, line in enumerate(lines):
        if number not in code and (defined := DEFINITION.match(line)):
            found.append((number + 1, defined[1] or defined[2]))
    return sorted(found)


def outside(brief: str) -> list[str]:
    """Return a halt for each place the brief names outside the repository.

    e.g. "[a](../x)" on line 3 → ["line 3: names a place outside the repository: ../x"]
    Why: 0181-autonomous-plan design D27.
    """
    return [
        f"line {number}: names a place outside the repository: {text}"
        for number, text in places(brief)
        if is_outside(text)
    ]


def printable(heading: str, lines: list[str]) -> list[str]:
    r"""Return a halt for each line of a section holding a character not printable.

    Lines count from 1 under the heading.
    e.g. "## Decisions", ["| 1 |\ta |"] → ["## Decisions line 1: a character …"]
    """
    return [
        f"{heading} line {number}: a character isprintable() refuses"
        for number, line in enumerate(lines, 1)
        if not line.isprintable()
    ]


def fold(text: str) -> str:
    r"""Return the letters and digits `text` renders as, case-folded.

    Why: 0098-beside design D1, D2; 0098-beside security S1.
    """
    text = html.unescape(TAG.sub("", text))
    return "".join(char for char in text if char.isalnum()).casefold()


def alike(line: str, heading: str) -> bool:
    """Return whether a folded line reads as a folded heading."""
    return (
        len(line) == len(heading)
        and any(char.isascii() and char.isalpha() for char in line)
        and all(
            ours == theirs or not ours.isascii()
            for ours, theirs in zip(line, heading, strict=True)
        )
    )


def headings(brief: str) -> list[str]:
    """Return a halt per line reading as a checked heading not written so, or twice.

    Why: 0098-beside design D1, D2; 0103-fewer-rounds design D6.
    """
    lines, tokens = parsed(brief)
    checked: set[int] = set()
    atx: set[int] = set()
    block = (0, 0)
    for token in tokens:
        if token.type == "heading_open":
            checked.update(range(*token.map))
            if token.tag == "h2" and token.markup == "##":
                atx.add(token.map[0])
        elif token.type == "html_block":
            checked.update(range(*token.map))
        elif token.map:
            block = token.map
        if token.type == "inline" and any(
            child.type == "html_inline" and INLINE_HEADING.match(child.content)
            for child in token.children or []
        ):
            checked.update(range(*(token.map or block)))
    found: list[str] = []
    seen: set[str] = set()
    for number in sorted(checked):
        for heading in mflib.brief.HEADINGS:
            if number in atx and lines[number] == heading:
                if heading in seen:
                    found.append(f"line {number + 1}: a second `{heading}`")
                seen.add(heading)
            elif alike(fold(lines[number]), fold(heading)):
                found.append(
                    f"line {number + 1} reads as `{heading}` but is not written so"
                )
    return found


def person_steps(brief: str) -> list[str]:
    """Return a halt per `## Phases` line marking a phase for a person.

    A person's step comes after the release. Why: 0146-cut-catches design D5.
    """
    return [
        f"## Phases marks a person's phase: {line.strip()}"
        for line in sections(brief).get(mflib.brief.PHASES, [])
        if "**HUMAN" in line
    ]


def unrated(brief: str) -> list[str]:
    """Return a halt per `## Phases` phase with no rating.

    e.g. a phase `2  b` → ["## Phases: phase 2 has no rating"]
    """
    return [
        f"{mflib.brief.PHASES}: phase {number} has no rating"
        for number, _, rating in mflib.brief.phases(
            sections(brief).get(mflib.brief.PHASES, [])
        )
        if rating is None
    ]


def carriage(brief: str) -> list[str]:
    r"""Return a halt per line holding a carriage return not before a newline.

    Lines count from 1, split at a newline alone. Why: 0103-fewer-rounds design D6.
    e.g. "a\rb\n" → ["line 1: a carriage return not before a newline"]
    """
    numbers = sorted(
        {brief.count("\n", 0, lone.start()) + 1 for lone in LONE.finditer(brief)}
    )
    return [
        f"line {number}: a carriage return not before a newline" for number in numbers
    ]


def write(change: str, text: str) -> int:
    """Write `text` as the change's models file in this directory's repository.

    Return the exit code: 0 written, 2 not. Why: 0142-models design D9.
    """
    if not CHANGE_ID.fullmatch(change):
        print(f"brief: cannot write — not a change id: `{change}`")
        return 2
    shown = mflib.layout.models_file(Path(), change)
    try:
        common = subprocess.run(
            ["git", "rev-parse", "--path-format=absolute", "--git-common-dir"],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            check=True,
            timeout=mflib.line.GIT_TIMEOUT,
        ).stdout.strip()
        mflib.modelsfile.write(mflib.layout.primary_of(common), change, text)
    except subprocess.CalledProcessError as error:
        why = next(iter(error.stderr.splitlines()), f"git exit {error.returncode}")
    except (OSError, subprocess.TimeoutExpired) as error:
        why = str(error)
    except mflib.modelsfile.statefile.WriteFailed as error:
        why = f"{shown}: {error.error.strerror}"
    else:
        print(f"brief: wrote {shown}")
        return 0
    print(f"brief: cannot write — {why}")
    return 2


def main(argv: list[str] | None = None) -> int:
    """Check a brief; return the exit code."""
    parser = argparse.ArgumentParser(
        description="Check a hard brief before its cut is queued."
    )
    parser.add_argument("brief", type=Path, help="the brief to check")
    parser.add_argument("slug", nargs="?", help="the item `--models` prints")
    form = parser.add_mutually_exclusive_group()
    form.add_argument("--facts", action="store_true", help="print the facts as JSON")
    form.add_argument(
        "--sections", action="store_true", help="print the sections as JSON"
    )
    form.add_argument(
        "--outside",
        action="store_true",
        help="print each place outside the repository the brief names, alone",
    )
    form.add_argument(
        "--models", action="store_true", help="print the item's models file as TOML"
    )
    parser.add_argument(
        "--decided",
        action="store_true",
        help="with the full check, halt on each ## Dependencies row",
    )
    parser.add_argument(
        "--write",
        metavar="CHANGE_ID",
        help="with --models, write the item's models file for the change",
    )
    args = parser.parse_args(argv)
    if args.models != (args.slug is not None):
        parser.error("--models takes a brief and a slug, and a slug only --models")
    if args.write is not None and not args.models:
        parser.error("--write goes beside --models alone")
    path = args.brief
    try:
        with path.open(newline="") as handle:
            raw = handle.read()
    except OSError as error:
        print(f"brief: cannot check — {path}: {error.strerror}")
        return 2
    brief = re.sub(r"\r\n?", lambda end: "\n" if end[0] == "\r\n" else " ", raw)
    if args.facts:
        found, halted = mflib.brief.facts(sections(brief).get(mflib.brief.FACTS, []))
        for line in halted:
            print(f"brief: halt — {line}")
        if not halted:
            print(json.dumps(found))
        return 1 if halted else 0
    if args.sections:
        print(json.dumps(sections(brief)))
        return 0
    if args.outside:
        for line in (named := outside(brief)):
            print(f"brief: halt — {line}")
        return 1 if named else 0
    if not VERIFY_CHECK.is_file():
        print(f"brief: cannot check — no {VERIFY_CHECK.name} beside this skill")
        return 2
    rules = runpy.run_path(str(VERIFY_CHECK))
    parts = sections(brief)
    cut = parts.get(mflib.brief.FOR_THE_CUT, [])
    if args.models:
        if (item := mflib.brief.chosen(cut, args.slug)) is None:
            print(
                f"brief: cannot check — no item named `{args.slug}` in ## For the cut"
            )
            return 2
        for line in (broken := mflib.brief.fields(item[1], SLUG)):
            print(f"brief: halt — {line}")
        if broken:
            return 1
        text = mflib.modelsfile.text(*mflib.brief.models_of(*item))
        if args.write is not None:
            return write(args.write, text)
        print(text, end="")
        return 0
    found: list[str] = []
    if title := depth(brief):
        found.append(title)
    if not any(mflib.brief.AT.fullmatch(line) for line in brief.splitlines()):
        found.append("no At <sha>, <YYYY-MM-DD>. line")
    if not any(line.strip() for line in cut):
        found.append("## For the cut is empty")
    found += carriage(raw)
    found += headings(brief)
    found += person_steps(brief)
    found += unrated(brief)
    found += mflib.brief.facts(parts.get(mflib.brief.FACTS, []))[1]
    found += outside(brief)
    if mflib.brief.DEPENDENCIES not in parts:
        found.append("no ## Dependencies section")
    else:
        found += packages(brief, cut)
        if args.decided:
            found += unapproved(brief)
    for heading in mflib.brief.HEADINGS:
        found += printable(heading, parts.get(heading, []))
    found += mflib.brief.grammar(cut)
    for heading, lines in headed(brief):
        if heading == mflib.brief.FOR_THE_CUT:
            found += mflib.brief.fields(lines, SLUG)
    for line in found:
        print(f"brief: halt — {line}")
    for heading in mflib.brief.CHECKED:
        try:
            broken = halts(heading, parts.get(heading, []), rules)
        except rules["Unparsed"] as error:
            print(f"brief: cannot check — {heading}: {error}")
            return 2
        for line in broken:
            print(f"brief: halt — {line}")
        found += broken
    if found:
        return 1
    print("brief: ready for the cut")
    return 0


if __name__ == "__main__":
    sys.exit(main())
