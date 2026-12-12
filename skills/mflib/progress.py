"""Read the `## Progress` list of a `tasks.md` and write the scaffold's line.

e.g. "- [ ] 2 — Open · moderate" → Phase("2", "Open", "moderate", False)
Why: 0184-plan-files design D1, D2.
"""

import re
from typing import NamedTuple

from . import line as words

PHASE = re.compile(rf"- \[([ x])\] (\d+) — (.+?)(?: · ({'|'.join(words.RATINGS)}))?")
HEADING = re.compile(r"(\d+) — ")
LINES = re.compile(r"\r?\n")
SUBTASK = re.compile(r"^- \[([ x])\] (\d+)\.\d+ ", re.MULTILINE)
PERSON = "**HUMAN"
SECTION = "Progress"


class Phase(NamedTuple):
    """A phase line: its number, title without the rating, rating and tick."""

    number: str
    title: str
    rating: str | None
    ticked: bool


def phases(tasks: str) -> list[Phase]:
    """Return the phase of each line of the `## Progress` section, in order.

    The section runs to the next `## ` heading, a fenced block skipped.
    """
    found: list[Phase] = []
    inside = fenced = False
    for line in LINES.split(tasks):
        if line.lstrip().startswith("```"):
            fenced = not fenced
        elif fenced:
            continue
        elif line.startswith("## "):
            if inside:
                break
            inside = line[3:].strip() == SECTION
        elif inside and (match := PHASE.fullmatch(line.rstrip())):
            found.append(Phase(match[2], match[3], match[4], match[1] == "x"))
    return found


def unticked(found: list[Phase]) -> list[Phase]:
    """Return the phases not ticked, in order."""
    return [phase for phase in found if not phase.ticked]


def rating(phase: Phase) -> str:
    """Return a phase's rating, `hard` when its line has none."""
    hard, _ = words.RATINGS
    return phase.rating or hard


def by_person(phase: Phase) -> bool:
    """Return whether a phase's title marks it as a person's."""
    return PERSON in phase.title


def heading(text: str) -> str | None:
    """Return the digits a heading's text `N — Title` starts with, else None.

    e.g. "3 — the module" → "3"; "Progress" → None
    """
    match = HEADING.match(text)
    return match[1] if match else None


def counts(tasks: str, number: str) -> tuple[int, int]:
    """Return the ticked and all `- [ ] N.M` lines of phase `number`.

    e.g. phase "1" holding `- [x] 1.1` and `- [ ] 1.2` → (1, 2)
    """
    marks = [mark for mark, phase in SUBTASK.findall(tasks) if phase == number]
    return marks.count("x"), len(marks)


def render(number: str, title: str, rating: str) -> str:
    """Return the scaffold's phase line, unticked.

    e.g. ("1", "pins", "moderate") → "- [ ] 1 — pins · moderate"
    """
    return f"- [ ] {number} — {title} · {rating}"
