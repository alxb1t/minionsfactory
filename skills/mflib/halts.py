"""Spell the words of each halt kind the line routes on, once.

A producer builds a text with a builder; a consumer tests it with `holds` or `leads`.
Why: 0178-halts design D1, D2.
"""

import re

CAP = "cap reached"
AMEND = "amend needed"
AMEND_LEAD = f"{AMEND} — "
VERIFY = "verify: halt"
LIMIT = "usage limit"
LIMITED = f"a {LIMIT}"
REPLAN = "re-plan"
REPLAN_LEAD = f"{REPLAN}: "
CONFLICT = "semantic conflict"
DROP = "release: drop — "
RESUME = "release: resume — "
CUT = "cut_check: halt — "
RACE = "lost the race"
FINAL = "final — "
DEBT_STEP = ("debt step —", "debt step · unreadable —")
WORKER = re.compile(r" worker exit -?\d+| timed out after ")


def holds(word: str, text: str) -> bool:
    """Return whether `text` holds `word` anywhere.

    e.g. "cap", "the cap" → True
    """
    return word in text


def leads(word: str, text: str) -> bool:
    """Return whether `text` starts with `word`.

    e.g. "cap", "the cap" → False
    """
    return text.startswith(word)


def cap_blockers(left: list[str], security: list[str], picked: list[str]) -> str:
    """Return the text of a cap that names its blockers, security ids and pickup.

    e.g. ["R1"], ["S1"], ["R2"] → "cap reached, R1 open · security S1 · pickup R2"
    """
    text = f"{CAP}, {', '.join(left)} open"
    if security:
        text += f" · security {', '.join(security)}"
    if picked:
        text += f" · pickup {', '.join(picked)}"
    return text


def cap_fix(why: str) -> str:
    """Return the text of a cap reached with the fix pass's gate still red.

    e.g. "the gate is red" → "cap reached — the gate is red after one more fix pass"
    """
    return f"{CAP} — {why} after one more fix pass"


def amend_needed(tail: str) -> str:
    """Return the text of a halt that needs an amend of the plan.

    e.g. "R1, S2" → "amend needed — R1, S2"
    """
    return f"{AMEND_LEAD}{tail}"


def verify_halt(tail: str) -> str:
    """Return the text of a halt on a `Verify:` check.

    e.g. "1.1, 1.2" → "verify: halt — 1.1, 1.2"
    """
    return f"{VERIFY} — {tail}"


def stopped(cause: str, named: str = "") -> str:
    """Return the text that says a worker was stopped by `cause`, then `named`.

    e.g. "a usage limit", " · resets 5 PM" → " · stopped by a usage limit · resets 5 PM"
    """
    return f" · stopped by {cause}{named}"


def fixer_limited(when: str, window: str = "") -> str:
    """Return the text of a Codex fixer that a usage limit holds until `when`.

    `window` is the whole piece, as the caller builds it.
    e.g. "5 PM", "" → "codex usage limit — the fixer · resets 5 PM"
    """
    return f"codex {LIMIT} — the fixer · resets {when}{window}"


def replan(refused: str) -> str:
    """Return the text of a halt that names the cards a re-plan refused.

    e.g. "R1 S1" → "re-plan: R1 S1"
    """
    return f"{REPLAN_LEAD}{refused}"


def conflict(note: str) -> str:
    """Return the reason of a version held on a semantic conflict, at its note.

    e.g. "integrate" → "semantic conflict: integrate.md"
    """
    return f"{CONFLICT}: {note}.md"


def conflict_held(note: str) -> str:
    """Return the text of an integrate halt that names its conflict note.

    e.g. "integrate" → "integrate halted — semantic conflict, see integrate.md"
    """
    return f"integrate halted — {CONFLICT}, see {note}.md"


def drop(tag: str) -> str:
    """Return the line that says a release drops its commit.

    e.g. "v0.2.0" → "release: drop — v0.2.0 and its commit"
    """
    return f"{DROP}{tag} and its commit"


def resume(tag: str) -> str:
    """Return the line that says a release resumes at its tag.

    e.g. "v0.2.0" → "release: resume — v0.2.0"
    """
    return f"{RESUME}{tag}"


def cut_halt(text: str) -> str:
    """Return a line of the cut check that halts.

    e.g. "I4 — why" → "cut_check: halt — I4 — why"
    """
    return f"{CUT}{text}"


def raced(tag: str) -> str:
    """Return the line that says a release lost the race and goes back to integrate.

    e.g. "v0.2.0" → "lost the race — v0.2.0 dropped, back to integrate"
    """
    return f"{RACE} — {tag} dropped, back to integrate"


def race_limit(tag: str, limit: int) -> str:
    """Return the text of a version halted after `limit` lost races in a row.

    e.g. "v0.2.0", 3 → "lost the race 3 times in a row — v0.2.0: a person reads …"
    """
    return f"{RACE} {limit} times in a row — {tag}: a person reads the version"
