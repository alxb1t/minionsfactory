"""Spell the commit subjects and trailers the line writes and reads, once.

A reader compares a subject with a builder's text; it runs no git and loads `layout.py`.
Why: 0176-subjects design D1, D2, D3 and D4.
"""

import re

from . import layout

# The release subject, read whole: it takes a `vX.Y.Z` tag and no other word.
RELEASE = re.compile(r"chore\(release\): (v\d+\.\d+\.\d+)")
# The subject of the upgrade step's commit, built from the run state's folders.
MOVE = f"chore(factory): move the run state to {layout.FACTORY}/{layout.LOCAL}"
# The marker of a merge body's `<path>: test fixed — …` line.
TEST_FIXED = ": test fixed"
CHANGE = "Change"
RESCUE = "Rescue"
SUPERVISOR = "Supervisor"
DECIDED = "Decided-by"
PLAN_TEXT = "Plan-text"
BY_RESCUE = "rescue"
BY_SUPERVISOR = "supervisor"
DECIDED_BY = (BY_RESCUE, BY_SUPERVISOR)
SHORT_SHA = 7


def amend(change: str) -> str:
    """Return the subject of a commit that amends the change directory.

    e.g. "0001-todo" → "docs(0001-todo): amend the change directory"
    """
    return f"docs({change}): amend the change directory"


def land(change: str) -> str:
    """Return the subject of the commit that lands the change directory.

    e.g. "0001-todo" → "docs(0001-todo): land the change directory"
    """
    return f"docs({change}): land the change directory"


def release(tag: str) -> str:
    """Return the subject of a release commit.

    e.g. "v0.2.0" → "chore(release): v0.2.0"
    """
    return f"chore(release): {tag}"


def integrate(default: str, change: str) -> str:
    """Return the subject of the commit that merges the default branch into a version.

    e.g. ("main", "0001-todo") → "chore(integrate): merge main into 0001-todo"
    """
    return f"chore(integrate): merge {default} into {change}"


def stack(stacked: str, sha: str, change: str) -> str:
    """Return the subject of the commit that merges a dependency's head into a version.

    e.g. ("0001-a", "abc1234def", "0001-todo") → "…merge 0001-a at abc1234 into …"
    """
    return f"chore(stack): merge {stacked} at {sha[:SHORT_SHA]} into {change}"


def debt(change: str) -> str:
    """Return the subject of the commit that files the debt cards.

    e.g. "0001-todo" → "chore(0001-todo): file the debt cards"
    """
    return f"chore({change}): file the debt cards"


def simplify(change: str) -> str:
    """Return the subject of the build's simplify commit.

    e.g. "0001-todo" → "refactor(0001-todo): simplify"
    """
    return f"refactor({change}): simplify"


def trailer(key: str, value: str) -> str:
    """Return a trailer line.

    e.g. (CHANGE, "0001-todo") → "Change: 0001-todo"
    """
    return f"{key}: {value}"


def trailers(*keys: str, valueonly: bool = False, separator: str = "") -> str:
    """Return the git `--format=` argument that prints the trailers of each key.

    e.g. (CHANGE, valueonly=True) → "--format=%(trailers:key=Change,valueonly)"
    """
    options = [
        *(["valueonly"] if valueonly else []),
        *([f"separator={separator}"] if separator else []),
    ]
    tail = "".join(f",{option}" for option in options)
    return "--format=" + "".join(f"%(trailers:key={key}{tail})" for key in keys)
