"""Spell a brief's format once, and read its parts from a caller's lines and tokens.

Why: 0183-brief design D3.
"""

import re
from typing import Any, TypeGuard

from . import line as words
from . import modelsfile

FACTS = "## Facts"
DECISIONS = "## Decisions"
DEPENDENCIES = "## Dependencies"
PHASES = "## Phases"
NOT_IN_THIS = "## Not in this"
FOR_THE_CUT = "## For the cut"
CHECKED = (DECISIONS, FOR_THE_CUT)
HEADINGS = (DECISIONS, DEPENDENCIES, FOR_THE_CUT)
AT = re.compile(r"At ([0-9a-f]{7,40}), (\d{4}-\d{2}-\d{2})\.")
ITEM = re.compile(r"- |\d+\. |\| ")
HEAD = re.compile(r"(\d+)\. (\S.*)")
MARKER = re.compile(r"(?:[-*+]|\d+[.)])(?:\s|$)|\|")
ACCEPTANCE = "- **Acceptance:** "
CUT = re.compile(r"Cut \d{4}-\d{2}-\d{2} as \d+-[a-z0-9-]+ at [0-9a-f]{7,40}\.")
LABEL = re.compile(r"\*\*Acceptance:\*\*|Verify:")
BLOCK_HEADING = re.compile(r"<h[12](?:[\s/>]|$)", re.IGNORECASE)
# A path is components of `[A-Za-z0-9._-]`, none `.` or `..`, with a `/` or a leading
# `./`: a basename is no path. Why: 0106-cut-scripts design D1.
COMPONENT = r"(?!\.{1,2}(?=[/:]))[A-Za-z0-9._-]+"
PATH = rf"(?:\./{COMPONENT}(?:/{COMPONENT})*|{COMPONENT}(?:/{COMPONENT})+)"
LINES = r"\d+(?:-\d+)?"
FACT = re.compile(
    rf" \((?P<cites>`{PATH}:{LINES}`(?:, `{PATH}:{LINES}`)*)"
    r" at `(?P<sha>[0-9a-f]{7,40})`\)$"
)
CITE = re.compile(rf"`(?P<path>{PATH}):(?P<start>\d+)(?:-(?P<end>\d+))?`")
BUMPS = words.BUMPS
STATIONS = words.BRIEF_STATIONS
EXECUTORS = words.EXECUTORS
ROLES = words.ROLES
CHECKS = (*ROLES, "fix")
# The optional parts, in order. Why: 0102-build-per-phase design D6.
PARTS = ("build-moderate", "build-close", *CHECKS, "rescue", "supervise")
HOSTLESS = ("cut", "build-moderate", "build-close", "rescue", "supervise")
SKIPPABLE = ("converge", *ROLES)
SHADOW = ["shadow"]
MODELS = (
    "the models line is not build · converge · release · cut, then any of"
    " build-moderate · build-close · conformance · adversarial · fix · rescue ·"
    " supervise, each <model> <effort>, or skip for converge, conformance and"
    " adversarial, then shadow"
)
PHASE_HEAD = re.compile(r"(\d+) {2,}(\S.*)")
RATED = re.compile(rf"(.*) · ({'|'.join(words.RATINGS)})\b")
FENCE_OPENERS = ("```", "~~~")
APPROVED = ["item", "package", "constraint", "why"]
NPM_PREFIX = "npm:"
PACKAGE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")
SPECIFIER = re.compile(r"[<>=!~][<>=!~,.0-9A-Za-z*+ -]*")
NPM_NAME = re.compile(r"(?:@[a-z0-9][a-z0-9._-]*/)?[a-z0-9][a-z0-9._-]*")
NPM_VERSION = re.compile(r"\d+\.\d+\.\d+(?:-[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?")


def headed(lines: list[str], tokens: list[Any]) -> list[tuple[str, list[str]]]:
    """Return each section's key and the lines under it, in order.

    An `h1` or `h2` heading or HTML block opens one. Why: 0103-fewer-rounds design D6.
    """
    starts = sorted(
        {
            token.map[0]
            for token in tokens
            if (token.type == "heading_open" and token.tag in ("h1", "h2"))
            or (
                token.type == "html_block"
                and BLOCK_HEADING.match(token.content.lstrip())
            )
        }
    )
    ends = [*starts[1:], len(lines)]
    return [(lines[a], lines[a + 1 : b]) for a, b in zip(starts, ends, strict=True)]


def sections(lines: list[str], tokens: list[Any]) -> dict[str, list[str]]:
    """Return the lines under each `# ` or `## ` heading, keyed by the heading.

    A heading written twice keys one section, its lines in order, per `headed`.
    """
    found: dict[str, list[str]] = {}
    for heading, under in headed(lines, tokens):
        found.setdefault(heading, []).extend(under)
    return found


def items(lines: list[str]) -> list[str]:
    """Return each item of a section: its lines, stripped, joined by a space."""
    found: list[str] = []
    indent: int | None = None
    for line in lines:
        text = line.lstrip(" \t")
        at = len(line) - len(text)
        if ITEM.match(text):
            found.append(text.strip())
            indent = at
        elif indent is not None and text and (at > indent or not MARKER.match(text)):
            found[-1] += " " + text.strip()
        else:
            indent = None
    return found


def facts(lines: list[str]) -> tuple[list[dict[str, Any]], list[str]]:
    """Return the `## Facts` items as facts, and a halt for each out of grammar.

    A fact is its text, its cites (`./` dropped) and its sha. Why: 0106 design D1.
    """
    found: list[dict[str, Any]] = []
    halted: list[str] = []
    for number, item in enumerate(items(lines), 1):
        text = ITEM.sub("", item, count=1)
        if (tail := FACT.search(text)) is None:
            halted.append(f"## Facts: fact {number} — {text}")
            continue
        cites = [
            {
                "path": cite["path"].removeprefix("./"),
                "start": int(cite["start"]),
                "end": int(cite["end"] or cite["start"]),
            }
            for cite in CITE.finditer(tail["cites"])
        ]
        found.append({"fact": text[: tail.start()], "cites": cites, "sha": tail["sha"]})
    return found, halted


def ids(number: str, kind: str, value: str, slug: re.Pattern[str]) -> list[str]:
    """Return a halt for each entry of a head's `after` or `beside` part `slug` refuses.

    `kind` names the entry; `none` names none.
    e.g. "1", "a beside", " [x, a;b]" → ["item 1 — not a beside id: `a;b`"]
    """
    if (value := value.strip("[] `")) == "none":
        return []
    return [
        f"item {number} — not {kind} id: `{named}`"
        for named in (entry.strip("` ") for entry in value.split(","))
        if not slug.fullmatch(named)
    ]


def head(number: str, parts: list[str], slug: re.Pattern[str]) -> list[str]:
    """Return a halt for each field of an item's head out of shape."""
    found: list[str] = []
    if not slug.fullmatch(name := parts[0].strip("*` ")):
        found.append(f"item {number} — not a slug: `{name}`")
    if (bump := "".join(parts[1:2]).strip("` ")) not in BUMPS:
        found.append(f"item {number} — not a bump: `{bump}`")
    afters = [part[6:] for part in parts if part.startswith("after:")]
    if len(afters) > 1:
        found.append(f"item {number} — more than one after:")
    elif not afters:
        found.append(f"item {number} — no after:")
    else:
        found += ids(number, "an after", afters[0], slug)
    besides = [part[7:] for part in parts if part.startswith("beside:")]
    if len(besides) > 1:
        found.append(f"item {number} — more than one beside:")
    elif besides:
        found += ids(number, "a beside", besides[0], slug)
    return found


def models(number: str, text: str) -> list[str]:
    """Return a halt for each word of an item's `models:` line out of shape."""
    parts = [part.split() for part in text.split(" · ")]
    shadowed = parts[-1:] == [SHADOW]
    if shadowed:
        parts.pop()
    # A part's name is read from three words, or from a skip of a checker or converge.
    # Why: 0105-converge-switches design D1.
    names = [
        part[0]
        if len(part) == 3 or (part[1:] == ["skip"] and part[0] in SKIPPABLE)
        else None
        for part in parts
    ]
    optional = names[len(STATIONS) :]
    if names[: len(STATIONS)] != list(STATIONS) or optional != [
        part for part in PARTS if part in optional
    ]:
        return [f"item {number} — {MODELS}"]
    found: list[str] = []
    skipped = {part[0] for part in parts if part[1:] == ["skip"]}
    for name, *rest in parts:
        if rest == ["skip"]:
            continue
        model, effort = rest
        if model == "skip":
            found.append(f"item {number} — a skip takes no model or effort")
            continue
        host, word = modelsfile.split_host(model)
        slash = "/" in model
        if slash and name in HOSTLESS:
            found.append(f"item {number} — {name} takes no host: `{model}`")
        elif slash and host not in EXECUTORS:
            found.append(f"item {number} — not a host: `{host}`")
        found += [
            f"item {number} — not a model or effort: `{token}`"
            for token in (word, effort)
            if not modelsfile.TOKEN.fullmatch(token)
        ]
    if shadowed and skipped:
        found.append(f"item {number} — a skip is not beside shadow")
    if "converge" in skipped and any(part[0] in CHECKS for part in parts):
        found.append(
            f"item {number} — converge skip takes no conformance, adversarial or fix"
            " part"
        )
    elif set(ROLES) <= skipped:
        found.append(
            f"item {number} — conformance skip and adversarial skip together:"
            " write converge skip"
        )
    return found


def modelled(line: str, column: int) -> bool:
    """Return whether a line is an item's `- models: ` line, as `grammar` places one."""
    text = line.lstrip(" ")
    return len(line) - len(text) in (3, column) and text.startswith("- models: ")


def chosen(lines: list[str], name: str) -> tuple[re.Match[str], list[str]] | None:
    """Return the head and lines of the `## For the cut` item `name` heads, or None.

    The item runs from its head to the next one. Why: 0106 design D2.
    """
    heads = [
        (number, opened)
        for number, line in enumerate(lines)
        if (opened := HEAD.match(line))
        and opened[2].split(" · ")[0].strip("*` ") == name
    ]
    if not heads:
        return None
    start, opened = heads[0]
    rest = lines[start + 1 :]
    stop = next((n for n, line in enumerate(rest) if HEAD.match(line)), len(rest))
    return opened, lines[start : start + 1 + stop]


def models_of(
    opened: re.Match[str], item: list[str]
) -> tuple[bool, dict[str, list[str]], bool]:
    """Return a checked `## For the cut` item's switch, its parts' words and its shadow.

    e.g. `- models: build m e · … · shadow` → (False, {"build": ["m", "e"], …}, True)
    Why: 0106 design D2; 0142-models design D9.
    """
    line = next(line for line in item if modelled(line, len(opened[1]) + 2))
    parts = [part.split() for part in line.lstrip(" ")[len("- models:") :].split(" · ")]
    named = {name: rest for name, *rest in parts}
    shadowed = parts[-1:] == [SHADOW]
    decided = "decide: recommended" in opened[2].rstrip().split(" · ")
    return decided, named, shadowed


def fields(lines: list[str], slug: re.Pattern[str]) -> list[str]:
    """Return a halt per misshapen `## For the cut` field `conduct.py cut` takes."""
    found: list[str] = []
    numbers: list[str] = []
    named: set[str] = set()
    column = 3
    for line in lines:
        text = line.lstrip(" ")
        if opened := HEAD.match(line):
            numbers.append(opened[1])
            column = len(opened[1]) + 2
            found += head(opened[1], opened[2].split(" · "), slug)
        elif numbers and modelled(line, column):
            if numbers[-1] in named:
                found.append(f"item {numbers[-1]} — more than one models line")
            named.add(numbers[-1])
            found += models(numbers[-1], text.removeprefix("- models:"))
    found += [
        f"item {number} — no models line" for number in numbers if number not in named
    ]
    return [f"## For the cut: {line}" for line in found]


def grammar(lines: list[str]) -> list[str]:
    """Return a halt for each `## For the cut` line outside the item grammar.

    Why: 0098-beside design D1, D2.
    """
    found: list[str] = []
    column = 3
    seen_head = False
    accepted: int | None = None
    for number, line in enumerate(lines, 1):
        text = line.lstrip(" ")
        at = len(line) - len(text)
        nested = None
        if opened := HEAD.match(line):
            column = len(opened[1]) + 2
            seen_head = True
        elif (
            seen_head
            and at in (3, column)
            and text.startswith(("- models: ", ACCEPTANCE))
        ):
            nested = at if text.startswith(ACCEPTANCE) else None
        elif accepted is not None and at >= accepted + 2 and text:
            nested = accepted
        elif text and not CUT.fullmatch(line):
            found.append(
                f"## For the cut line {number}: outside the item grammar: `{line}`"
            )
        accepted = nested
    return found


def item_parts(by_heading: dict[str, list[str]], slug: str) -> list[str] | None:
    """Return the ` · ` parts of the `## For the cut` item `slug` heads, or None.

    e.g. "1. **`a-b`** · `minor`" → ["**`a-b`**", "`minor`"]
    """
    for line in by_heading.get(FOR_THE_CUT, []):
        if opened := HEAD.match(line):
            parts = [part.strip() for part in opened[2].split(" · ")]
            if parts[0].strip("*` ") == slug:
                return parts
    return None


def item_flags(parts: list[str]) -> dict[str, str]:
    """Return each `key: value` part of an item, from its third part on.

    e.g. ["**`a`**", "`minor`", "after: none", "debt: [x]"] → {"after": "none", ...}
    """
    flags = (part.partition(":") for part in parts[2:])
    return {key.strip(): value.strip() for key, _, value in flags}


def id_list(value: str) -> list[str]:
    """Return the ids of a `[a, b]` list, a bare one or `none`.

    e.g. "[0113·S4, 0114·S1]" → ["0113·S4", "0114·S1"]
    """
    return [one for entry in value.split(",") if (one := entry.strip("[]` "))]


def cells(line: str) -> list[str]:
    """Return a table row's cells, split on `|` outside code spans and escapes.

    e.g. "| a | `b | c` |" → ["a", "`b | c`"]
    """
    found: list[str] = []
    current, code, previous = "", False, ""
    for char in line.strip():
        code ^= char == "`"
        if char == "|" and not code and previous != "\\":
            found.append(current.strip())
            current = ""
        else:
            current += char
        previous = char
    return found[1:]


def line_rows(lines: list[str]) -> list[list[str]]:
    """Return the cells of each table row among `lines`."""
    return [cells(line) for line in lines if line.lstrip().startswith("|")]


def phases(lines: list[str]) -> list[tuple[str, str, str | None]]:
    """Return `(number, title, rating)` of each phase of the brief's `## Phases`.

    A phase starts at `<n>  <text>` and runs over the lines indented below it; one
    with no ` · hard` or ` · moderate` has the rating None.
    """
    body = [
        line
        for line in lines
        if line.strip() and not line.lstrip().startswith(FENCE_OPENERS)
    ]
    margin = min((len(line) - len(line.lstrip()) for line in body), default=0)
    found: list[list[str]] = []
    for line in body:
        indent = len(line) - len(line.lstrip())
        opened = PHASE_HEAD.fullmatch(line.strip()) if indent == margin else None
        if opened:
            found.append([opened[1], opened[2]])
        elif found and indent > margin:
            found[-1].append(line.strip())
    done: list[tuple[str, str, str | None]] = []
    for number, *rest in found:
        text = " ".join(" ".join(rest).split())
        rated = RATED.match(text)
        done.append((number, rated[1], rated[2]) if rated else (number, text, None))
    return done


def plain_row(package: str, constraint: str) -> bool:
    """Return whether a `## Dependencies` row is plain, as its ecosystem reads it.

    e.g. `("npm:vue", "3.5.43")` is plain, `("npm:vue", "^3.5.43")` is not.
    Why: 0121-ui-prepare design D1.
    """
    if package.startswith(NPM_PREFIX):
        return bool(
            NPM_NAME.fullmatch(package.removeprefix(NPM_PREFIX))
            and NPM_VERSION.fullmatch(constraint)
        )
    return bool(PACKAGE.fullmatch(package) and SPECIFIER.fullmatch(constraint))


def cell_count(line: str) -> int:
    r"""Return how many cells a table row's source line holds, GFM's way.

    Why: 0103-fewer-rounds design D6.
    """
    parts = re.split(r"(?<!\\)\|", line.strip())
    return len(parts) - (parts[0] == "") - (len(parts) > 1 and parts[-1] == "")


def boundary(token: Any) -> bool:  # noqa: ANN401
    """Return whether a token ends a section: an `h1` or `h2`, or HTML opening one."""
    if token.type == "heading_open":
        return token.tag in ("h1", "h2")
    return token.type == "html_block" and bool(
        BLOCK_HEADING.match(token.content.lstrip())
    )


def span(token: Any) -> range:  # noqa: ANN401
    """Return the source lines a block token spans, none for a token with no map."""
    start, end = token.map or (0, 0)
    return range(start, end)


def table(lines: list[str], tokens: list[Any], heading: str) -> list[list[str]] | None:
    """Return `heading`'s table, header first; [] for no section or one `None.`.

    Anything else, an empty section too, is None. Why: 0103-fewer-rounds design D6.
    """
    start = next(
        (
            i
            for i, token in enumerate(tokens)
            if token.type == "heading_open"
            and token.level == 0
            and token.tag == "h2"
            and token.markup == "##"
            and lines[span(token).start] == heading
        ),
        None,
    )
    if start is None:
        return []
    blocks: list[int] = []
    for i, token in enumerate(tokens[start + 3 :], start + 3):
        if token.level or token.nesting < 0:
            continue
        if boundary(token):
            break
        blocks.append(i)
    if len(blocks) != 1:
        return None
    first = tokens[blocks[0]]
    if first.type == "paragraph_open":
        return [] if tokens[blocks[0] + 1].content == "None." else None
    if first.type != "table_open":
        return None
    rows: list[list[str]] = []
    starts: list[int] = []
    for token in tokens[blocks[0] :]:
        if token.type == "table_close":
            break
        if token.type == "tr_open":
            rows.append([])
            starts.append(span(token).start)
        elif token.type == "inline":
            rows[-1].append(token.content.strip(" `"))
    wide = any(
        len(row) != len(rows[0]) or cell_count(lines[at]) > len(rows[0])
        for row, at in zip(rows, starts, strict=True)
    )
    return None if wide else rows


def shaped(rows: list[list[str]] | None) -> TypeGuard[list[list[str]]]:
    """Return whether a `## Dependencies` table is `None.` or headed `APPROVED`."""
    return rows is not None and rows[:1] in ([], [APPROVED])
