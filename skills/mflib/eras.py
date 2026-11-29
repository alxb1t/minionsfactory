"""Read the forms an old run left: an old role's verdicts, `severity` bullets, names.

It reads and writes no disk and no station loads it; the old names are `layout`'s.
Why: 0162-metric-scripts design D5; 0165-review-metrics design D3.
"""

import itertools
import re
from typing import NamedTuple

from . import layout, statuslog

REFUSED = "## Refused"
_OLD_ROLES = ("review ", "security ")
_OPEN = " · open_blocking "
_COUNT = re.compile(r"[0-9]{1,18}(?![0-9])")
_COLON = re.compile(r"open_blocking: ([0-9]{1,18})(?![0-9])")
ROLES = ("review", "security")
# The forms a `verdicts` line names both roles' tokens in, and each one's scale.
_TWO_ROLES = (
    (re.compile(r"\btokens review (\d+), security (\d+)"), 1),
    (re.compile(r"\btokens (\d+) \+ (\d+)"), 1),
    (re.compile(r"\(review (\d+)k, security (\d+)k\)"), 1000),
    (re.compile(r"\btokens (\d+) review, (\d+) security"), 1),
)
_TAIL = re.compile(r"executor (\S+) · model (\S+) · effort (\S+)")
_SEVERITY = re.compile(r"^[ \t]*- \*{0,2}severity:\*{0,2}[ \t]*(.+)$", re.MULTILINE)
_BRACKET = re.compile(r"\(([a-zA-Z]+)\)")
_WORD = re.compile(r"\w+")
_OLD_FINDINGS = tuple(
    re.compile(re.escape(name).replace(re.escape("{}"), "(.+)"))
    for folder, name in (old.split("/") for old in layout.OLD_LAYOUT)
    if folder == "findings" and name.endswith(".md")
)


class Spent(NamedTuple):
    """What an old `verdicts` line says: tokens per role, and the executor's names."""

    tokens: list[tuple[str, int | None]]
    executor: str | None
    model: str | None
    effort: str | None


def blocking(event: statuslog.Event) -> int | None:
    """Return the count a `verdicts` event of an old form holds, or None.

    e.g. detail "review changes-requested · open_blocking 2 (R1, R2)" → 2
    e.g. detail "review verdict: clean; open_blocking: 0; scope 3" → 0
    """
    if event.name != "verdicts":
        return None
    old = event.detail.startswith(_OLD_ROLES)
    if old and (found := _COUNT.match(event.detail.partition(_OPEN)[2])):
        return int(found[0])
    colon = _COLON.search(event.detail)
    return int(colon[1]) if colon else None


def _tokens(detail: str) -> list[tuple[str, int | None]] | None:
    """Return each old role's tokens in a `verdicts` detail, None for no old role."""
    for pattern, scale in _TWO_ROLES:
        if found := pattern.search(detail):
            return [(role, int(found[n]) * scale) for n, role in enumerate(ROLES, 1)]
    named = [role for role in ROLES if re.search(rf"\b{role}\b", detail)]
    if not named:
        return None
    if found := re.search(r"\btokens (\d+)(?:\s|$)", detail):
        one = len(named) == 1 and detail.startswith(named[0])
        return [(named[0] if one else "both", int(found[1]))]
    return [(role, None) for role in named]


def verdicts(event: statuslog.Event) -> Spent | None:
    """Return what a `verdicts` event of an old form spent, or None.

    A figure two roles share is read under `both`; today's roles give None.
    e.g. "tokens (review 63k, security 52k)" → [("review", 63000), ("security", 52000)]
    """
    tokens = _tokens(event.detail) if event.name == "verdicts" else None
    if tokens is None:
        return None
    tail = _TAIL.search(event.detail)
    return Spent(tokens, *(tail.groups() if tail else (None, None, None)))


def severities(text: str) -> list[str]:
    """Return the grade of each old `severity` bullet: its first word, lowered.

    e.g. "- severity: High — why" → ["high"]; a bullet with no word gives "unknown"
    """
    return [
        found[0].lower() if (found := _WORD.search(value)) else "unknown"
        for value in _SEVERITY.findall(text)
    ]


def category(value: str) -> str | None:
    """Return the word in the parentheses of a priority value's second field, lowered.

    e.g. "medium · security (integrity) — why" → "integrity"; "high · security" → None
    """
    fields = [field.strip() for field in value.partition(" — ")[0].split("·")]
    bracket = _BRACKET.search(fields[1]) if len(fields) > 1 else None
    return bracket[1].lower() if bracket else None


def old_names(change: str, name: str) -> list[str]:
    """Return the old paths of a change's file, relative to the run directory.

    The old role file of the change's folder is first, then the old findings path.
    e.g. "0001-x", "status_log.md" → ["findings/0001-x_status_log.md"]
    """
    roles = [
        f"{layout.CHANGES}/{change}/{old}"
        for old, new in layout.OLD_ROLES.items()
        if new == name
    ]
    flat = [old.format(change) for old, new in layout.OLD_LAYOUT.items() if new == name]
    return roles + flat


def old_change(file: str) -> str | None:
    """Return the change an old findings file name belongs to, else None.

    e.g. "0001-x_review.md" → "0001-x"; "conformance.md" → None
    """
    for pattern in _OLD_FINDINGS:
        if found := pattern.fullmatch(file):
            return found[1]
    return None


def refuted(text: str) -> list[str] | None:
    r"""Return the top-level `- ` lines of the `## Refused` section, None without one.

    e.g. "## Refused\n- a\n## Next\n" → ["- a"]
    """
    lines = re.split(r"\r?\n", text)
    at = next((i for i, line in enumerate(lines) if line.startswith(REFUSED)), None)
    if at is None:
        return None
    rest = itertools.takewhile(lambda line: not line.startswith("## "), lines[at + 1 :])
    return [line for line in rest if line.startswith("- ")]
