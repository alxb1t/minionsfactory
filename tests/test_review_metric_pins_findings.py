"""The findings file's reads, pinned on the side the script reads today.

A case writes a change folder and holds the record `read_change` returns for it.
Why: 5e3 pins.
"""

import importlib.util
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

_REPO = Path(__file__).resolve().parent.parent
_SCRIPT = _REPO / "skills" / "mf-review-metrics" / "scripts" / "review_metrics.py"


def _load(path: Path) -> ModuleType:
    spec = importlib.util.spec_from_file_location("review_metrics", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


review_metrics = _load(_SCRIPT)
_KEYS = (
    "reviewed",
    "model",
    "mode",
    "rounds",
    "workers",
    "packet_included",
    "packet_skipped",
    "severity",
    "categories",
    "findings",
    "blocking",
    "inconclusive",
    "confirmed",
    "plausible",
    "plausible_verified",
    "refuted",
    "verified",
    "reopened",
    "repeats",
    "shadow",
)
_SKIPPED = ("duration", "tokens")
_FILES: dict[str, dict[str, str | bytes | None]] = {}


def _clean(value: Any) -> Any:  # noqa: ANN401
    """Return `value` with every gap and empty count left out."""
    if isinstance(value, dict):
        return {k: _clean(v) for k, v in value.items() if v is not None}
    if isinstance(value, list):
        return [_clean(item) for item in value]
    return value


def _view(record: dict[str, Any]) -> dict[str, Any]:
    """Return the findings-side keys of a change's record and its roles' own."""
    held = {k: record[k] for k in _KEYS if record[k] not in (None, [], {})}
    roles = [
        {k: v for k, v in role.items() if v not in (None, {}) and k not in _SKIPPED}
        for role in record["roles"]
    ]
    return _clean(held | {"roles": roles})


def _read(root: Path, name: str) -> dict[str, Any]:
    """Write the case's findings files into a change folder and read the change."""
    folder = root / ".minions" / "changes" / "0001-x"
    folder.mkdir(parents=True)
    for file, text in _FILES[name].items():
        if text is None:
            (folder / f"{file}.md").mkdir()
            continue
        data = text.encode("utf-8") if isinstance(text, str) else text
        (folder / f"{file}.md").write_bytes(data)
    return _view(review_metrics.read_change(root, "0001-x"))


def card(n: int, priority: str, *fields: str, title: str = "A defect") -> str:
    lines = [
        f"- **R{n} — {title}**",
        "  - **Why:** a harm.",
        f"  - **Priority:** {priority}",
        *(f"  - {f}" for f in fields),
    ]
    return "\n".join(lines) + "\n\n"


def acard(n: int, priority: str, *fields: str) -> str:
    lines = [
        f"- **S{n} — A hole**",
        f"  - **Priority:** {priority}",
        *(f"  - {f}" for f in fields),
    ]
    return "\n".join(lines) + "\n\n"


FRONT = "---\nverdict: changes-requested\nreviewed: 2026-10-01\nround: 1\n---\n\n"


def case(name: str, turns: str | None = None, **files: str | bytes | None) -> None:
    _FILES[name] = {k.replace("_", "-"): v for k, v in files.items()}


case(
    "front quotes and spaces",
    conformance=(
        '---\nverdict: "clean"\nreviewed: 2026-10-01   \n'
        "model: \"gpt 5\"\nexecutor: 'codex'\n"
        "mode: plain\nworkers: 3\nround: 2\npacket: a.md, b.md; skipped: c.md\n---\n"
    ),
)
# turns: R7 — the home takes the indented `executor` as a key
case(
    "front mismatched quote and indented key",
    conformance=(
        "---\nverdict: clean\nmodel: \"x'\n  executor: claude\nfull-name: y\n---\n"
    ),
)
# turns: R7 — the home splits the front by lines, so `\x0b` cuts the value
case(
    "front control characters",
    conformance=(
        "---\nverdict: clean\nmodel: a\x00b\x08c\td\x0be\x0cf\x1fg h\x7fi~j\x80k\n---\n"
    ),
)
case(
    "front by rule drops workers",
    conformance=("---\nverdict: clean\nmode: by-rule\nworkers: 4\n---\n"),
    adversarial="---\nverdict: clean\nmode: skipped\nworkers: 2\n---\n",
)
case(
    "front closes without a final newline",
    turns="R7",
    conformance="---\nverdict: clean\nmodel: m\n---",
)
case(
    "front fence followed by text",
    turns="R7",
    conformance="---\nverdict: clean\nmodel: m\n---x\n",
)
case(
    "front lazy close and later rule",
    conformance=(
        "---\nverdict: clean\nmodel: m\n---\n\nprose\n\n---\nmode: late\n---\n"
    ),
)
case("front not at the start", conformance="\n---\nverdict: clean\nmodel: m\n---\n")
case("front missing and no card", conformance="nothing here\n")
case("front unreadable verdict", conformance="---\nverdict: Clean\n---\n")
case(
    "front two files first model wins",
    conformance="---\nverdict: clean\nmodel: a\n---\n",
    adversarial="---\nverdict: clean\nmodel: b\nreviewed: 2026-10-05\n---\n",
)
# turns: R9 — the home reads the category by other forms; N2 the grade word
case(
    "priority forms",
    conformance=FRONT + "- **R1 — a**\n  - **Priority:** Blocking · "
    "security · stability — why · maintainability\n\n"
    "- **R2 — b**\n  - **Priority:** nit · review · data integrity — x\n\n"
    "- **R3 — c**\n  - **Priority:** medium · functional correctness — x\n\n"
    "- **R4 — d**\n  - **Priority:** low·security·PERFORMANCE — x\n\n"
    "- **R5 — e**\n  - **Priority:** low · security (Integrity) · weird\n\n"
    "- **R6 — f**\n  - **Priority:** low · security (data-integrity) — x\n\n"
    "- **R7 — g**\n  - **Priority:** low · security (a1) · `maintainability`\n\n"
    "- **R8 — h**\n  - **Priority:** low · security (aa) · Security\n\n"
    "- **R9 — i**\n  - **Priority:** non-blocking\n\n"
    "- **R10 — j**\n  - **Priority:** **Blocking** — why · security · stability\n\n"
    "- **R11 — k**\n  - **Priority:** low · security · stability — why\n\n",
)
case(
    "priority all six categories",
    conformance=FRONT
    + "".join(
        f"- **R{i} — t**\n  - **Priority:** nit · x · {c} — w\n\n"
        for i, c in enumerate(
            [
                "security",
                "stability",
                "data integrity",
                "functional correctness",
                "performance",
                "maintainability",
            ],
            1,
        )
    ),
)
# turns: R8 — the home reads indented bold fields alone; N3 colon outside the bold
case(
    "priority bullet spellings",
    conformance=FRONT + "- **R1 — a**\n  - **Priority:** nit\n\n"
    "- **R2 — b**\n  - Priority: nit\n\n"
    "- **R3 — c**\n  - *Priority:* low\n\n"
    "- **R4 — d**\n\t- **Priority:**blocking\n\n"
    "- **R5 — e**\n- **Priority:** medium\n\n"
    "- **R6 — f**\n  - **Priority:* high\n\n"
    "- **R7 — g**\n  - *Priority:** critical\n\n"
    "- **R8 — h**\n  - ***Priority:*** blocking\n\n"
    "- **R9 — i**\n  - **Priority**: blocking\n\n"
    "- **R10 — j**\n  - **Priority:**\n\n"
    "- **R11 — k**\n   \t - **priority:** blocking\n\n"
    "- **R12 — l**\n  x - **Priority:** blocking\n\n",
)
case(
    "two priorities in one card",
    turns="R8",
    conformance=FRONT + "- **R1 — a**\n  - **Priority:** nit · x · security\n  - "
    "**Priority:** blocking · x · stability\n"
    "  - **Verdict:** confirmed\n\n",
)
case(
    "blocking scales",
    conformance=FRONT
    + card(1, "blocking")
    + card(2, "nit")
    + card(3, "high")
    + card(4, "critical"),
    adversarial=FRONT
    + acard(1, "critical")
    + acard(2, "high")
    + acard(3, "medium")
    + acard(4, "blocking")
    + acard(5, "low"),
)
# turns: N3 — a `Verdict:` or `Status:` with no bold is no field for the home
case(
    "verdict and status",
    conformance=FRONT
    + card(1, "blocking", "**Verdict:** confirmed — proven")
    + card(2, "blocking", "**Verdict:** Plausible", "**Status:** verified")
    + card(3, "nit", "**Verdict:** plausible", "**Status:** open")
    + card(4, "nit", "Verdict: plausible", "Status: Verified.")
    + card(5, "blocking", "**Verdict:** plausible")
    + card(6, "blocking", "**Verdict:** refuted — no")
    + card(7, "blocking")
    + card(8, "nit", "**Verdict:** confirmed")
    + "## Refuted\n\n- R6 — gone\n  - indented\n-x\n- R9 — also\n\n"
    "## Next\n\n- not counted\n",
)
case(
    "verdict none confirmed",
    conformance=FRONT
    + card(1, "nit", "**Verdict:** plausible")
    + card(2, "blocking", "**Verdict:** plausible"),
)
case(
    "verdict adversarial scale",
    adversarial=FRONT
    + acard(1, "critical", "**Verdict:** confirmed")
    + acard(2, "high", "**Verdict:** confirmed")
    + acard(3, "medium", "**Verdict:** confirmed")
    + acard(4, "blocking", "**Verdict:** confirmed")
    + acard(5, "low", "**Verdict:** plausible"),
)
# turns: new — the home takes the first of two `Status` lines
case(
    "verdict status on two lines",
    turns="defect",
    conformance=FRONT
    + card(
        1, "nit", "**Verdict:** plausible", "**Status:** verified", "**Status:** open"
    ),
)
case(
    "verdict words with backticks",
    conformance=FRONT + card(1, "nit", "**Verdict:** `confirmed`"),
)
# turns: N6 — the home spells the heading `## Refuted` exactly
case(
    "refuted heading spellings",
    conformance=FRONT
    + card(1, "nit", "**Verdict:** plausible")
    + "## REFUTED (3)\n- a\n- b\n- c\n## Other\n",
)
case(
    "refuted heading two spaces",
    turns="N6",
    conformance=FRONT + card(1, "nit", "**Verdict:** plausible") + "##  Refuted\n- a\n",
)
case(
    "refuted heading lower case",
    turns="N6",
    conformance=FRONT
    + card(1, "nit", "**Verdict:** plausible")
    + "## refuted\n- a\n- b\n",
)
# turns: new — the home reads `## Refuted` at the very end as a section
case(
    "refuted heading at end without newline",
    conformance=FRONT + card(1, "nit", "**Verdict:** plausible") + "## Refuted",
)
case(
    "refuted heading empty",
    conformance=FRONT + card(1, "nit", "**Verdict:** plausible") + "## Refuted\n",
)
case(
    "refuted section to the end",
    conformance=FRONT
    + card(1, "nit", "**Verdict:** plausible")
    + "## Refuted\n- a\n- b",
)
case(
    "refuted deeper heading",
    conformance=FRONT + card(1, "nit", "**Verdict:** plausible") + "### Refuted\n- a\n",
)
case(
    "refuted heading prefix",
    conformance=FRONT
    + card(1, "nit", "**Verdict:** plausible")
    + "## Refutedly\n- a\n",
)
case(
    "refuted without a verdict card",
    conformance=FRONT + card(1, "nit") + "## Refuted\n- a\n- b\n",
)
# era: R10 — the old `- **severity:**` bullets
case(
    "severity bullets",
    conformance="---\nverdict: changes-requested\n---\n\n"
    "- **severity:** High\n- severity: medium\n"
    "  - *severity:* low\n- **Severity:** critical\n"
    "- **severity:**\n\n"
    "Some prose.\n",
    adversarial="---\nverdict: changes-requested\n---\n\n"
    "- **severity:** critical\n- **severity:** `high` · x\n"
    "- **severity:** non-high\n",
)
# era: R10 — the old `- **severity:**` bullets
case(
    "severity bullets ignored beside cards",
    conformance=FRONT + card(1, "nit") + "- **severity:** blocking\n",
)
# era: R10 — the old `- **severity:**` bullets
case(
    "severity bullets under a clean file",
    conformance="---\nverdict: clean\n---\n\n- **severity:** blocking\n",
)
# era: R10 — the old `- **severity:**` bullets
case(
    "severity bullets with none and no clean verdict",
    conformance="---\nverdict: changes-requested\n---\n\nnothing\n",
)
# turns: N4 — the home ends a card at an unindented line and takes no `#` card
case(
    "repeats",
    conformance=FRONT
    + card(1, "blocking", "Repeat of `0003·R2` and repeat of 0004·S1")
    + card(2, "nit", "repeat of 0007·R9")
    + card(3, "nit", "Repeat of 0007·R9, repeats 0008·R1")
    + "# Heading card\n  - **Priority:** nit\n  - repeat of 0001·R1\n\n"
    "Prose first repeat of 0002·R2\n",
    adversarial=FRONT + acard(1, "high", "repeat of `0005·S3`", "repeat of 0006·"),
)
# turns: R8 — a `- Priority:` piece with no bold title is no card for the home
case(
    "repeats first piece",
    conformance="- Priority: nit · x · security\n  - repeat of 0002·R2\n"
    "- **R2 — t**\n  - **Priority:** nit\n  - repeat of 0003·R3\n",
)
# turns: R7 — the home keeps the backticks of the body
case(
    "backticks in the body",
    conformance=FRONT
    + card(1, "nit · `security` · `stability` — w", "Verdict: `plausible`"),
)
case(
    "resolution log",
    conformance=FRONT
    + card(1, "nit")
    + "## Resolution log\n\n- 2026-10-02 · R1 open → fixed\n"
    "- 2026-10-03 · R1 fixed → verified\n"
    "- 2026-10-04 · R2 fixed → open\n"
    "- 2026-10-05 · R2 fixed → verified\n"
    "- 2026-10-06 · R3 wontfix → open\n"
    "- 2026-10-06 · R4 fixed → fixed\n"
    "  - 2026-10-07 · R5 fixed → verified\n"
    "- 2026-10-8 · R6 fixed → verified\n",
)
case(
    "resolution log heading spellings",
    conformance=FRONT
    + card(1, "nit")
    + "## resolution LOG (2)\n- 2026-10-03 · R1 fixed → verified\n"
    "## Z\n- 2026-10-04 · R2 fixed → verified\n",
)
case(
    "inconclusive lines",
    conformance=FRONT + card(1, "nit", "inconclusive here is in a card") + "## Notes\n"
    "intro inconclusive one\n"
    "no inconclusive cards\n"
    "NOT inconclusive either\n"
    "none was inconclusive\n"
    "never inconclusive\n"
    "without being inconclusive\n"
    "nothing inconclusive\n"
    "know inconclusive\n"
    "nonexistent inconclusive\n"
    "notable inconclusive\n"
    "no, but inconclusive\n"
    "no. inconclusive\n"
    "no; inconclusive\n"
    "no: inconclusive\n"
    "no - inconclusive\n"
    "no (really) inconclusive\n"
    "Inconclusive capital\n"
    "inconclusive\n"
    "casino inconclusive\n"
    "inconclusiv only\n"
    "the inconclusive were no\n"
    "## Refuted\n- inconclusive in refuted\n",
)
case(
    "inconclusive without a refuted section",
    conformance=FRONT + card(1, "nit") + "inconclusive line\n",
)
case(
    "inconclusive under headings",
    conformance=FRONT
    + card(1, "nit")
    + "## Notes\ninconclusive a\n# Top\ninconclusive b\n"
    "- **Aside**\n  inconclusive c\n## Refuted\n",
)
case(
    "outside text of cards",
    conformance=FRONT + "## Refuted\n- a\n" + card(1, "nit", "**Verdict:** plausible"),
)
case(
    "verdict clean with no cards",
    conformance="---\nverdict: clean\n---\n\n## Refuted\n- a\n",
)
case(
    "a card piece cut at a heading",
    turns="N4",
    conformance=FRONT + "- **R1 — t**\n  - **Priority:** nit\n"
    "  - **Verdict:** confirmed\n## Later\n"
    "  - **Priority:** blocking\n",
)
case(
    "a heading holds a priority",
    turns="N4",
    conformance=FRONT + "## R1 heading\n  - **Priority:** blocking · x · security\n"
    "  - **Verdict:** confirmed\n\n",
)
case(
    "an unindented line inside a card",
    turns="N4",
    conformance=FRONT
    + "- **R1 — t**\n  - **Priority:** nit\nprose line\n  - **Verdict:** confirmed\n\n",
)
case(
    "a card with no bold title",
    turns="R8",
    conformance=FRONT + "- Priority: blocking · review\n",
)
case(
    "tab and CRLF",
    turns="R8",
    conformance=FRONT.replace("\n", "\r\n")
    + "- **R1 — t**\r\n  - **Priority:** blocking\r\n",
)


def aff(n: int, where: str, grade: str, *fields: str, role: str = "R") -> str:
    lines = [
        f"- **{role}{n} — A defect**",
        f"  - **What it affects:** `{where}`",
        f"  - **Priority:** {grade} · x · stability — why.",
        *(f"  - {f}" for f in fields),
    ]
    return "\n".join(lines) + "\n\n"


P = (
    "---\nverdict: changes-requested\nreviewed: 2026-10-01\nround: 1\n"
    "executor: codex\n---\n\n"
)
H = "---\nverdict: changes-requested\nexecutor: claude\n---\n\n"
case(
    "shadows both roles",
    conformance=P
    + aff(1, "a.py:10", "blocking", "**Round:** 1")
    + aff(2, "b.py:5", "blocking", "**Round:** 2")
    + aff(3, "c.py:1", "nit")
    + aff(4, "e.py:1", "nit", "**Round:** 1"),
    shadow_conformance=H
    + aff(1, "a.py:12", "nit")
    + aff(4, "c.py:3", "blocking")
    + aff(5, "d.py:1", "blocking")
    + aff(6, "b.py:5", "blocking"),
    adversarial="---\nverdict: changes-requested\nexecutor: codex\n---\n\n"
    + aff(1, "x.py:1", "high", role="S")
    + aff(2, "z.py:1", "medium", role="S"),
    shadow_adversarial="---\nverdict: changes-requested\n---\n\n"
    + aff(1, "x.py:3", "critical", role="S")
    + aff(2, "y.py:1", "low", role="S")
    + aff(3, "z.py:99", "high", role="S"),
)
case(
    "shadow of the adversarial role alone",
    conformance=P,
    adversarial=H + aff(1, "x.py:1", "nit", role="S"),
    shadow_adversarial=P + aff(1, "x.py:1", "high", role="S"),
)
case(
    "shadow of the conformance role alone",
    conformance=H + aff(1, "x.py:1", "blocking"),
    adversarial=P,
    shadow_conformance=P + aff(2, "q.py:1", "nit"),
)
case(
    "a shadow with no primary",
    adversarial=P,
    shadow_conformance=H + aff(1, "x.py:1", "nit"),
)
case("a primary with no shadow", conformance=P + aff(1, "x.py:1", "nit"), adversarial=P)
case(
    "shadow files with a bad byte",
    conformance=(P + aff(1, "x.py:1", "blocking")).encode() + b"\xff\n",
    shadow_conformance=H.encode() + b"\xff\n" + aff(1, "x.py:1", "nit").encode(),
)

case(
    "front line counted as outside text",
    conformance="---\nverdict: clean\nnote: inconclusive\n---\n\n## Refuted\n- a\n",
)
case(
    "front empty block and keys without a space",
    conformance="---\n\n---\nmodel: m\n---\n",
)
case(
    "front key without a space after the colon",
    conformance="---\nverdict: clean\nmodel:m\nexecutor:'e'\n---\n",
)
case(
    "front later empty key overwrites",
    conformance="---\nverdict: clean\nmodel: m\nmodel:\nexecutor: e\n"
    'executor: ""\n---\n',
)
case(
    "front followed at once by a card",
    conformance="---\nverdict: changes-requested\n---\n- **R1 — t**\n"
    "  - **Priority:** blocking\n  - repeat of 0002·R2\n",
)
case(
    "front fence closed on the card line",
    turns="R7",
    conformance="---\nverdict: changes-requested\n---- **R1 — t**\n"
    "  - **Priority:** blocking\n  - repeat of 0002·R2\n",
)
case(
    "priority value with trailing spaces",
    conformance=FRONT + "- **R1 — t**\n  - **Priority:** nit · x · stability  \n\n",
)
case(
    "priority dash spacing",
    conformance=FRONT + "- **R1 — t**\n  - **Priority:** nit · x · stability —why\n\n"
    "- **R2 — t**\n  - **Priority:** nit · x · security— why\n\n"
    "- **R3 — t**\n  - "
    "**Priority:** nit · x · stability — why — more\n\n",
)
case(
    "refuted after an earlier section",
    conformance=FRONT
    + card(1, "nit", "**Verdict:** plausible")
    + "## Notes\n- x\n- y\n- z\n## Refuted\n- a\n",
)
case(
    "refute heading without the d",
    conformance=FRONT
    + card(1, "nit", "**Verdict:** plausible")
    + "## Refute\n- a\n- b\ninconclusive line\n",
)
case(
    "two verdict lines in a card",
    conformance=FRONT
    + card(1, "blocking", "**Verdict:** confirmed", "**Verdict:** plausible"),
)
case(
    "a card with a verdict and no priority",
    conformance=FRONT
    + card(1, "blocking", "**Verdict:** confirmed")
    + "- **R2 — t**\n  - **Verdict:** confirmed\n\n",
)
# turns: R8 — the home reads the title `- **<id> — ` alone, not `- ** — untitled`
case(
    "repeats with a missing part",
    conformance=FRONT
    + "- ** — untitled\n  - **Priority:** nit\n  - repeat of 0002·R2\n\n"
    + card(1, "nit", "repeat of ·R2", "repeat of 0003·", "repeat of 0004·R4"),
)
case(
    "resolution log malformed lines",
    conformance=FRONT
    + card(1, "nit")
    + "## Resolution log\n- 26-10-02 · R7 fixed → verified\n"
    "- 12026-10-02 · R8 fixed → verified\n"
    "- 2026-10-09 ·  fixed → verified\n"
    "- 2026-10-09 · R9 fixed → open\n",
)
# era: R16 — the old file name `review.md`
case("a directory in place of the old checker file", adversarial=P, review=None)
# era: R16 — the old file name `review.md`
case(
    "shadow beside a directory primary",
    adversarial=P,
    review=None,
    shadow_conformance=H + aff(1, "x.py:1", "nit"),
)
case(
    "shadow directory beside a primary",
    conformance=P + aff(1, "x.py:1", "nit"),
    adversarial=P,
    shadow_conformance=None,
)
# era: R16 — the old file name `review.md`
case(
    "shadow with both a new and an old primary",
    conformance=P + aff(1, "x.py:1", "nit"),
    review=P + aff(1, "q.py:1", "blocking"),
    shadow_conformance=H + aff(1, "x.py:1", "nit"),
)


_EXPECTED: dict[str, dict[str, Any]] = {
    "front quotes and spaces": {
        "reviewed": "2026-10-01",
        "model": "gpt 5",
        "mode": "plain",
        "rounds": 2,
        "workers": 3,
        "packet_included": 2,
        "packet_skipped": 1,
        "findings": 0,
        "blocking": 0,
        "roles": [
            {
                "role": "conformance",
                "executor": "codex",
                "model": "gpt 5",
                "rounds": 2,
                "workers": 3,
                "packet_included": 2,
                "packet_skipped": 1,
                "findings": 0,
                "blocking": 0,
            }
        ],
    },
    "front mismatched quote and indented key": {
        "model": "\"x'",
        "findings": 0,
        "blocking": 0,
        "roles": [
            {"role": "conformance", "model": "\"x'", "findings": 0, "blocking": 0}
        ],
    },
    "front control characters": {
        "model": "abc\tdefg hi~j\x80k",
        "findings": 0,
        "blocking": 0,
        "roles": [
            {
                "role": "conformance",
                "model": "abc\tdefg hi~j\x80k",
                "findings": 0,
                "blocking": 0,
            }
        ],
    },
    "front by rule drops workers": {
        "mode": "by-rule",
        "findings": 0,
        "blocking": 0,
        "roles": [
            {"role": "conformance", "findings": 0, "blocking": 0},
            {"role": "adversarial", "findings": 0, "blocking": 0},
        ],
    },
    "front closes without a final newline": {
        "model": "m",
        "findings": 0,
        "blocking": 0,
        "roles": [{"role": "conformance", "model": "m", "findings": 0, "blocking": 0}],
    },
    "front fence followed by text": {
        "model": "m",
        "findings": 0,
        "blocking": 0,
        "roles": [{"role": "conformance", "model": "m", "findings": 0, "blocking": 0}],
    },
    "front lazy close and later rule": {
        "model": "m",
        "findings": 0,
        "blocking": 0,
        "roles": [{"role": "conformance", "model": "m", "findings": 0, "blocking": 0}],
    },
    "front not at the start": {"roles": [{"role": "conformance"}]},
    "front missing and no card": {"roles": [{"role": "conformance"}]},
    "front unreadable verdict": {"roles": [{"role": "conformance"}]},
    "front two files first model wins": {
        "reviewed": "2026-10-05",
        "model": "a",
        "findings": 0,
        "blocking": 0,
        "roles": [
            {"role": "conformance", "model": "a", "findings": 0, "blocking": 0},
            {"role": "adversarial", "model": "b", "findings": 0, "blocking": 0},
        ],
    },
    "priority forms": {
        "reviewed": "2026-10-01",
        "rounds": 1,
        "severity": {"blocking": 2, "nit": 1, "medium": 1, "low": 6, "non": 1},
        "categories": {
            "stability": 2,
            "data integrity": 1,
            "performance": 1,
            "integrity": 1,
            "maintainability": 1,
            "security": 1,
        },
        "findings": 11,
        "blocking": 2,
        "roles": [
            {
                "role": "conformance",
                "rounds": 1,
                "findings": 11,
                "blocking": 2,
                "categories": {
                    "stability": 2,
                    "data integrity": 1,
                    "performance": 1,
                    "integrity": 1,
                    "maintainability": 1,
                    "security": 1,
                },
            }
        ],
    },
    "priority all six categories": {
        "reviewed": "2026-10-01",
        "rounds": 1,
        "severity": {"nit": 6},
        "categories": {
            "security": 1,
            "stability": 1,
            "data integrity": 1,
            "functional correctness": 1,
            "performance": 1,
            "maintainability": 1,
        },
        "findings": 6,
        "blocking": 0,
        "roles": [
            {
                "role": "conformance",
                "rounds": 1,
                "findings": 6,
                "blocking": 0,
                "categories": {
                    "security": 1,
                    "stability": 1,
                    "data integrity": 1,
                    "functional correctness": 1,
                    "performance": 1,
                    "maintainability": 1,
                },
            }
        ],
    },
    "priority bullet spellings": {
        "reviewed": "2026-10-01",
        "rounds": 1,
        "severity": {
            "nit": 2,
            "low": 1,
            "blocking": 1,
            "medium": 1,
            "high": 1,
            "critical": 1,
            "unknown": 1,
        },
        "findings": 8,
        "blocking": 1,
        "roles": [{"role": "conformance", "rounds": 1, "findings": 8, "blocking": 1}],
    },
    "two priorities in one card": {
        "reviewed": "2026-10-01",
        "rounds": 1,
        "severity": {"nit": 1, "blocking": 1},
        "categories": {"security": 1, "stability": 1},
        "findings": 2,
        "blocking": 1,
        "confirmed": 1,
        "plausible": 0,
        "plausible_verified": 0,
        "refuted": 0,
        "roles": [
            {
                "role": "conformance",
                "rounds": 1,
                "findings": 2,
                "blocking": 1,
                "confirmed": 1,
                "plausible": 0,
                "plausible_verified": 0,
                "refuted": 0,
                "confirmed_blockers": 0,
                "categories": {"security": 1, "stability": 1},
            }
        ],
    },
    "blocking scales": {
        "reviewed": "2026-10-01",
        "rounds": 1,
        "severity": {
            "blocking": 2,
            "nit": 1,
            "high": 2,
            "critical": 2,
            "medium": 1,
            "low": 1,
        },
        "findings": 9,
        "blocking": 3,
        "roles": [
            {"role": "conformance", "rounds": 1, "findings": 4, "blocking": 1},
            {"role": "adversarial", "rounds": 1, "findings": 5, "blocking": 2},
        ],
    },
    "verdict and status": {
        "reviewed": "2026-10-01",
        "rounds": 1,
        "severity": {"blocking": 5, "nit": 3},
        "findings": 8,
        "blocking": 5,
        "inconclusive": 0,
        "confirmed": 2,
        "plausible": 4,
        "plausible_verified": 2,
        "refuted": 2,
        "roles": [
            {
                "role": "conformance",
                "rounds": 1,
                "findings": 8,
                "blocking": 5,
                "confirmed": 2,
                "plausible": 4,
                "plausible_verified": 2,
                "refuted": 2,
                "inconclusive": 0,
                "confirmed_blockers": 1,
            }
        ],
    },
    "verdict none confirmed": {
        "reviewed": "2026-10-01",
        "rounds": 1,
        "severity": {"nit": 1, "blocking": 1},
        "findings": 2,
        "blocking": 1,
        "confirmed": 0,
        "plausible": 2,
        "plausible_verified": 0,
        "refuted": 0,
        "roles": [
            {
                "role": "conformance",
                "rounds": 1,
                "findings": 2,
                "blocking": 1,
                "confirmed": 0,
                "plausible": 2,
                "plausible_verified": 0,
                "refuted": 0,
                "confirmed_blockers": 0,
            }
        ],
    },
    "verdict adversarial scale": {
        "reviewed": "2026-10-01",
        "rounds": 1,
        "severity": {"critical": 1, "high": 1, "medium": 1, "blocking": 1, "low": 1},
        "findings": 5,
        "blocking": 2,
        "confirmed": 4,
        "plausible": 1,
        "plausible_verified": 0,
        "refuted": 0,
        "roles": [
            {
                "role": "adversarial",
                "rounds": 1,
                "findings": 5,
                "blocking": 2,
                "confirmed": 4,
                "plausible": 1,
                "plausible_verified": 0,
                "refuted": 0,
                "confirmed_blockers": 2,
            }
        ],
    },
    "verdict status on two lines": {
        "reviewed": "2026-10-01",
        "rounds": 1,
        "severity": {"nit": 1},
        "findings": 1,
        "blocking": 0,
        "confirmed": 0,
        "plausible": 1,
        "plausible_verified": 0,
        "refuted": 0,
        "roles": [
            {
                "role": "conformance",
                "rounds": 1,
                "findings": 1,
                "blocking": 0,
                "confirmed": 0,
                "plausible": 1,
                "plausible_verified": 0,
                "refuted": 0,
                "confirmed_blockers": 0,
            }
        ],
    },
    "verdict words with backticks": {
        "reviewed": "2026-10-01",
        "rounds": 1,
        "severity": {"nit": 1},
        "findings": 1,
        "blocking": 0,
        "confirmed": 1,
        "plausible": 0,
        "plausible_verified": 0,
        "refuted": 0,
        "roles": [
            {
                "role": "conformance",
                "rounds": 1,
                "findings": 1,
                "blocking": 0,
                "confirmed": 1,
                "plausible": 0,
                "plausible_verified": 0,
                "refuted": 0,
                "confirmed_blockers": 0,
            }
        ],
    },
    "refuted heading spellings": {
        "reviewed": "2026-10-01",
        "rounds": 1,
        "severity": {"nit": 1},
        "findings": 1,
        "blocking": 0,
        "inconclusive": 0,
        "confirmed": 0,
        "plausible": 1,
        "plausible_verified": 0,
        "refuted": 3,
        "roles": [
            {
                "role": "conformance",
                "rounds": 1,
                "findings": 1,
                "blocking": 0,
                "confirmed": 0,
                "plausible": 1,
                "plausible_verified": 0,
                "refuted": 3,
                "inconclusive": 0,
                "confirmed_blockers": 0,
            }
        ],
    },
    "refuted heading two spaces": {
        "reviewed": "2026-10-01",
        "rounds": 1,
        "severity": {"nit": 1},
        "findings": 1,
        "blocking": 0,
        "inconclusive": 0,
        "confirmed": 0,
        "plausible": 1,
        "plausible_verified": 0,
        "refuted": 1,
        "roles": [
            {
                "role": "conformance",
                "rounds": 1,
                "findings": 1,
                "blocking": 0,
                "confirmed": 0,
                "plausible": 1,
                "plausible_verified": 0,
                "refuted": 1,
                "inconclusive": 0,
                "confirmed_blockers": 0,
            }
        ],
    },
    "refuted heading lower case": {
        "reviewed": "2026-10-01",
        "rounds": 1,
        "severity": {"nit": 1},
        "findings": 1,
        "blocking": 0,
        "inconclusive": 0,
        "confirmed": 0,
        "plausible": 1,
        "plausible_verified": 0,
        "refuted": 2,
        "roles": [
            {
                "role": "conformance",
                "rounds": 1,
                "findings": 1,
                "blocking": 0,
                "confirmed": 0,
                "plausible": 1,
                "plausible_verified": 0,
                "refuted": 2,
                "inconclusive": 0,
                "confirmed_blockers": 0,
            }
        ],
    },
    "refuted heading at end without newline": {
        "reviewed": "2026-10-01",
        "rounds": 1,
        "severity": {"nit": 1},
        "findings": 1,
        "blocking": 0,
        "confirmed": 0,
        "plausible": 1,
        "plausible_verified": 0,
        "refuted": 0,
        "roles": [
            {
                "role": "conformance",
                "rounds": 1,
                "findings": 1,
                "blocking": 0,
                "confirmed": 0,
                "plausible": 1,
                "plausible_verified": 0,
                "refuted": 0,
                "confirmed_blockers": 0,
            }
        ],
    },
    "refuted heading empty": {
        "reviewed": "2026-10-01",
        "rounds": 1,
        "severity": {"nit": 1},
        "findings": 1,
        "blocking": 0,
        "inconclusive": 0,
        "confirmed": 0,
        "plausible": 1,
        "plausible_verified": 0,
        "refuted": 0,
        "roles": [
            {
                "role": "conformance",
                "rounds": 1,
                "findings": 1,
                "blocking": 0,
                "confirmed": 0,
                "plausible": 1,
                "plausible_verified": 0,
                "refuted": 0,
                "inconclusive": 0,
                "confirmed_blockers": 0,
            }
        ],
    },
    "refuted section to the end": {
        "reviewed": "2026-10-01",
        "rounds": 1,
        "severity": {"nit": 1},
        "findings": 1,
        "blocking": 0,
        "inconclusive": 0,
        "confirmed": 0,
        "plausible": 1,
        "plausible_verified": 0,
        "refuted": 2,
        "roles": [
            {
                "role": "conformance",
                "rounds": 1,
                "findings": 1,
                "blocking": 0,
                "confirmed": 0,
                "plausible": 1,
                "plausible_verified": 0,
                "refuted": 2,
                "inconclusive": 0,
                "confirmed_blockers": 0,
            }
        ],
    },
    "refuted deeper heading": {
        "reviewed": "2026-10-01",
        "rounds": 1,
        "severity": {"nit": 1},
        "findings": 1,
        "blocking": 0,
        "confirmed": 0,
        "plausible": 1,
        "plausible_verified": 0,
        "refuted": 0,
        "roles": [
            {
                "role": "conformance",
                "rounds": 1,
                "findings": 1,
                "blocking": 0,
                "confirmed": 0,
                "plausible": 1,
                "plausible_verified": 0,
                "refuted": 0,
                "confirmed_blockers": 0,
            }
        ],
    },
    "refuted heading prefix": {
        "reviewed": "2026-10-01",
        "rounds": 1,
        "severity": {"nit": 1},
        "findings": 1,
        "blocking": 0,
        "inconclusive": 0,
        "confirmed": 0,
        "plausible": 1,
        "plausible_verified": 0,
        "refuted": 1,
        "roles": [
            {
                "role": "conformance",
                "rounds": 1,
                "findings": 1,
                "blocking": 0,
                "confirmed": 0,
                "plausible": 1,
                "plausible_verified": 0,
                "refuted": 1,
                "inconclusive": 0,
                "confirmed_blockers": 0,
            }
        ],
    },
    "refuted without a verdict card": {
        "reviewed": "2026-10-01",
        "rounds": 1,
        "severity": {"nit": 1},
        "findings": 1,
        "blocking": 0,
        "inconclusive": 0,
        "roles": [
            {
                "role": "conformance",
                "rounds": 1,
                "findings": 1,
                "blocking": 0,
                "inconclusive": 0,
            }
        ],
    },
    "severity bullets": {
        "severity": {
            "high": 2,
            "medium": 1,
            "low": 1,
            "unknown": 1,
            "critical": 1,
            "non": 1,
        },
        "findings": 7,
        "blocking": 2,
        "roles": [
            {"role": "conformance", "findings": 4, "blocking": 0},
            {"role": "adversarial", "findings": 3, "blocking": 2},
        ],
    },
    "severity bullets ignored beside cards": {
        "reviewed": "2026-10-01",
        "rounds": 1,
        "severity": {"nit": 1},
        "findings": 1,
        "blocking": 0,
        "roles": [{"role": "conformance", "rounds": 1, "findings": 1, "blocking": 0}],
    },
    "severity bullets under a clean file": {
        "severity": {"blocking": 1},
        "findings": 1,
        "blocking": 1,
        "roles": [{"role": "conformance", "findings": 1, "blocking": 1}],
    },
    "severity bullets with none and no clean verdict": {
        "roles": [{"role": "conformance"}]
    },
    "repeats": {
        "reviewed": "2026-10-01",
        "rounds": 1,
        "severity": {"blocking": 1, "nit": 3, "high": 1},
        "findings": 5,
        "blocking": 2,
        "repeats": [("R1", "0004", "S1"), ("R2", "0007", "R9"), ("S1", "0005", "S3")],
        "roles": [
            {"role": "conformance", "rounds": 1, "findings": 4, "blocking": 1},
            {"role": "adversarial", "rounds": 1, "findings": 1, "blocking": 1},
        ],
    },
    "repeats first piece": {
        "severity": {"nit": 2},
        "categories": {"security": 1},
        "findings": 2,
        "blocking": 0,
        "repeats": [("R2", "0003", "R3")],
        "roles": [
            {
                "role": "conformance",
                "findings": 2,
                "blocking": 0,
                "categories": {"security": 1},
            }
        ],
    },
    "backticks in the body": {
        "reviewed": "2026-10-01",
        "rounds": 1,
        "severity": {"nit": 1},
        "categories": {"stability": 1},
        "findings": 1,
        "blocking": 0,
        "confirmed": 0,
        "plausible": 1,
        "plausible_verified": 0,
        "refuted": 0,
        "roles": [
            {
                "role": "conformance",
                "rounds": 1,
                "findings": 1,
                "blocking": 0,
                "confirmed": 0,
                "plausible": 1,
                "plausible_verified": 0,
                "refuted": 0,
                "confirmed_blockers": 0,
                "categories": {"stability": 1},
            }
        ],
    },
    "resolution log": {
        "reviewed": "2026-10-01",
        "rounds": 1,
        "severity": {"nit": 1},
        "findings": 1,
        "blocking": 0,
        "verified": 4,
        "reopened": 2,
        "roles": [
            {
                "role": "conformance",
                "rounds": 1,
                "findings": 1,
                "blocking": 0,
                "first_verified": 1,
                "first_reopened": 1,
            }
        ],
    },
    "resolution log heading spellings": {
        "reviewed": "2026-10-01",
        "rounds": 1,
        "severity": {"nit": 1},
        "findings": 1,
        "blocking": 0,
        "verified": 1,
        "reopened": 0,
        "roles": [
            {
                "role": "conformance",
                "rounds": 1,
                "findings": 1,
                "blocking": 0,
                "first_verified": 1,
                "first_reopened": 0,
            }
        ],
    },
    "inconclusive lines": {
        "reviewed": "2026-10-01",
        "rounds": 1,
        "severity": {"nit": 1},
        "findings": 1,
        "blocking": 0,
        "inconclusive": 12,
        "roles": [
            {
                "role": "conformance",
                "rounds": 1,
                "findings": 1,
                "blocking": 0,
                "inconclusive": 12,
            }
        ],
    },
    "inconclusive without a refuted section": {
        "reviewed": "2026-10-01",
        "rounds": 1,
        "severity": {"nit": 1},
        "findings": 1,
        "blocking": 0,
        "roles": [{"role": "conformance", "rounds": 1, "findings": 1, "blocking": 0}],
    },
    "inconclusive under headings": {
        "reviewed": "2026-10-01",
        "rounds": 1,
        "severity": {"nit": 1},
        "findings": 1,
        "blocking": 0,
        "inconclusive": 3,
        "roles": [
            {
                "role": "conformance",
                "rounds": 1,
                "findings": 1,
                "blocking": 0,
                "inconclusive": 3,
            }
        ],
    },
    "outside text of cards": {
        "reviewed": "2026-10-01",
        "rounds": 1,
        "severity": {"nit": 1},
        "findings": 1,
        "blocking": 0,
        "inconclusive": 0,
        "confirmed": 0,
        "plausible": 1,
        "plausible_verified": 0,
        "refuted": 2,
        "roles": [
            {
                "role": "conformance",
                "rounds": 1,
                "findings": 1,
                "blocking": 0,
                "confirmed": 0,
                "plausible": 1,
                "plausible_verified": 0,
                "refuted": 2,
                "inconclusive": 0,
                "confirmed_blockers": 0,
            }
        ],
    },
    "verdict clean with no cards": {
        "findings": 0,
        "blocking": 0,
        "inconclusive": 0,
        "roles": [
            {"role": "conformance", "findings": 0, "blocking": 0, "inconclusive": 0}
        ],
    },
    "a card piece cut at a heading": {
        "reviewed": "2026-10-01",
        "rounds": 1,
        "severity": {"nit": 1, "blocking": 1},
        "findings": 2,
        "blocking": 1,
        "confirmed": 1,
        "plausible": 0,
        "plausible_verified": 0,
        "refuted": 0,
        "roles": [
            {
                "role": "conformance",
                "rounds": 1,
                "findings": 2,
                "blocking": 1,
                "confirmed": 1,
                "plausible": 0,
                "plausible_verified": 0,
                "refuted": 0,
                "confirmed_blockers": 0,
            }
        ],
    },
    "a heading holds a priority": {
        "reviewed": "2026-10-01",
        "rounds": 1,
        "severity": {"blocking": 1},
        "categories": {"security": 1},
        "findings": 1,
        "blocking": 1,
        "confirmed": 1,
        "plausible": 0,
        "plausible_verified": 0,
        "refuted": 0,
        "roles": [
            {
                "role": "conformance",
                "rounds": 1,
                "findings": 1,
                "blocking": 1,
                "confirmed": 1,
                "plausible": 0,
                "plausible_verified": 0,
                "refuted": 0,
                "confirmed_blockers": 1,
                "categories": {"security": 1},
            }
        ],
    },
    "an unindented line inside a card": {
        "reviewed": "2026-10-01",
        "rounds": 1,
        "severity": {"nit": 1},
        "findings": 1,
        "blocking": 0,
        "confirmed": 1,
        "plausible": 0,
        "plausible_verified": 0,
        "refuted": 0,
        "roles": [
            {
                "role": "conformance",
                "rounds": 1,
                "findings": 1,
                "blocking": 0,
                "confirmed": 1,
                "plausible": 0,
                "plausible_verified": 0,
                "refuted": 0,
                "confirmed_blockers": 0,
            }
        ],
    },
    "a card with no bold title": {
        "reviewed": "2026-10-01",
        "rounds": 1,
        "severity": {"blocking": 1},
        "findings": 1,
        "blocking": 1,
        "roles": [{"role": "conformance", "rounds": 1, "findings": 1, "blocking": 1}],
    },
    "tab and CRLF": {
        "reviewed": "2026-10-01",
        "rounds": 1,
        "severity": {"blocking": 1},
        "findings": 1,
        "blocking": 1,
        "roles": [{"role": "conformance", "rounds": 1, "findings": 1, "blocking": 1}],
    },
    "shadows both roles": {
        "reviewed": "2026-10-01",
        "rounds": 1,
        "severity": {"blocking": 2, "nit": 2, "high": 1, "medium": 1},
        "categories": {"stability": 6},
        "findings": 6,
        "blocking": 3,
        "shadow": [
            {
                "role": "conformance",
                "shared": 2,
                "primary_alone": 1,
                "shadow_alone": 2,
                "shared_blockers": 2,
                "primary_blockers": 0,
                "shadow_blockers": 2,
                "primary_executor": "codex",
                "shadow_executor": "claude",
            },
            {
                "role": "adversarial",
                "shared": 1,
                "primary_alone": 1,
                "shadow_alone": 2,
                "shared_blockers": 1,
                "primary_blockers": 0,
                "shadow_blockers": 1,
                "primary_executor": "codex",
                "shadow_executor": "unknown",
            },
        ],
        "roles": [
            {
                "role": "conformance",
                "executor": "codex",
                "rounds": 1,
                "findings": 4,
                "blocking": 2,
                "categories": {"stability": 4},
            },
            {
                "role": "adversarial",
                "executor": "codex",
                "findings": 2,
                "blocking": 1,
                "categories": {"stability": 2},
            },
        ],
    },
    "shadow of the adversarial role alone": {
        "reviewed": "2026-10-01",
        "rounds": 1,
        "severity": {"nit": 1},
        "categories": {"stability": 1},
        "shadow": [
            {
                "role": "adversarial",
                "shared": 1,
                "primary_alone": 0,
                "shadow_alone": 0,
                "shared_blockers": 1,
                "primary_blockers": 0,
                "shadow_blockers": 0,
                "primary_executor": "claude",
                "shadow_executor": "codex",
            }
        ],
        "roles": [
            {"role": "conformance", "executor": "codex", "rounds": 1},
            {
                "role": "adversarial",
                "executor": "claude",
                "findings": 1,
                "blocking": 0,
                "categories": {"stability": 1},
            },
        ],
    },
    "shadow of the conformance role alone": {
        "reviewed": "2026-10-01",
        "rounds": 1,
        "severity": {"blocking": 1},
        "categories": {"stability": 1},
        "shadow": [
            {
                "role": "conformance",
                "shared": 0,
                "primary_alone": 1,
                "shadow_alone": 1,
                "shared_blockers": 0,
                "primary_blockers": 1,
                "shadow_blockers": 0,
                "primary_executor": "claude",
                "shadow_executor": "codex",
            }
        ],
        "roles": [
            {
                "role": "conformance",
                "executor": "claude",
                "findings": 1,
                "blocking": 1,
                "categories": {"stability": 1},
            },
            {"role": "adversarial", "executor": "codex", "rounds": 1},
        ],
    },
    "a shadow with no primary": {
        "reviewed": "2026-10-01",
        "rounds": 1,
        "roles": [{"role": "adversarial", "executor": "codex", "rounds": 1}],
    },
    "a primary with no shadow": {
        "reviewed": "2026-10-01",
        "rounds": 1,
        "severity": {"nit": 1},
        "categories": {"stability": 1},
        "roles": [
            {
                "role": "conformance",
                "executor": "codex",
                "rounds": 1,
                "findings": 1,
                "blocking": 0,
                "categories": {"stability": 1},
            },
            {"role": "adversarial", "executor": "codex", "rounds": 1},
        ],
    },
    "shadow files with a bad byte": {
        "reviewed": "2026-10-01",
        "rounds": 1,
        "severity": {"blocking": 1},
        "categories": {"stability": 1},
        "findings": 1,
        "blocking": 1,
        "shadow": [
            {
                "role": "conformance",
                "shared": 1,
                "primary_alone": 0,
                "shadow_alone": 0,
                "shared_blockers": 1,
                "primary_blockers": 0,
                "shadow_blockers": 0,
                "primary_executor": "codex",
                "shadow_executor": "claude",
            }
        ],
        "roles": [
            {
                "role": "conformance",
                "executor": "codex",
                "rounds": 1,
                "findings": 1,
                "blocking": 1,
                "categories": {"stability": 1},
            }
        ],
    },
    "front line counted as outside text": {
        "findings": 0,
        "blocking": 0,
        "inconclusive": 0,
        "roles": [
            {"role": "conformance", "findings": 0, "blocking": 0, "inconclusive": 0}
        ],
    },
    "front empty block and keys without a space": {"roles": [{"role": "conformance"}]},
    "front key without a space after the colon": {
        "model": "m",
        "findings": 0,
        "blocking": 0,
        "roles": [
            {
                "role": "conformance",
                "executor": "e",
                "model": "m",
                "findings": 0,
                "blocking": 0,
            }
        ],
    },
    "front later empty key overwrites": {
        "findings": 0,
        "blocking": 0,
        "roles": [{"role": "conformance", "findings": 0, "blocking": 0}],
    },
    "front followed at once by a card": {
        "severity": {"blocking": 1},
        "findings": 1,
        "blocking": 1,
        "repeats": [("R1", "0002", "R2")],
        "roles": [{"role": "conformance", "findings": 1, "blocking": 1}],
    },
    "front fence closed on the card line": {
        "severity": {"blocking": 1},
        "findings": 1,
        "blocking": 1,
        "repeats": [("R1", "0002", "R2")],
        "roles": [{"role": "conformance", "findings": 1, "blocking": 1}],
    },
    "priority value with trailing spaces": {
        "reviewed": "2026-10-01",
        "rounds": 1,
        "severity": {"nit": 1},
        "categories": {"stability": 1},
        "findings": 1,
        "blocking": 0,
        "roles": [
            {
                "role": "conformance",
                "rounds": 1,
                "findings": 1,
                "blocking": 0,
                "categories": {"stability": 1},
            }
        ],
    },
    "priority dash spacing": {
        "reviewed": "2026-10-01",
        "rounds": 1,
        "severity": {"nit": 3},
        "categories": {"stability": 1},
        "findings": 3,
        "blocking": 0,
        "roles": [
            {
                "role": "conformance",
                "rounds": 1,
                "findings": 3,
                "blocking": 0,
                "categories": {"stability": 1},
            }
        ],
    },
    "refuted after an earlier section": {
        "reviewed": "2026-10-01",
        "rounds": 1,
        "severity": {"nit": 1},
        "findings": 1,
        "blocking": 0,
        "inconclusive": 0,
        "confirmed": 0,
        "plausible": 1,
        "plausible_verified": 0,
        "refuted": 1,
        "roles": [
            {
                "role": "conformance",
                "rounds": 1,
                "findings": 1,
                "blocking": 0,
                "confirmed": 0,
                "plausible": 1,
                "plausible_verified": 0,
                "refuted": 1,
                "inconclusive": 0,
                "confirmed_blockers": 0,
            }
        ],
    },
    "refute heading without the d": {
        "reviewed": "2026-10-01",
        "rounds": 1,
        "severity": {"nit": 1},
        "findings": 1,
        "blocking": 0,
        "confirmed": 0,
        "plausible": 1,
        "plausible_verified": 0,
        "refuted": 0,
        "roles": [
            {
                "role": "conformance",
                "rounds": 1,
                "findings": 1,
                "blocking": 0,
                "confirmed": 0,
                "plausible": 1,
                "plausible_verified": 0,
                "refuted": 0,
                "confirmed_blockers": 0,
            }
        ],
    },
    "two verdict lines in a card": {
        "reviewed": "2026-10-01",
        "rounds": 1,
        "severity": {"blocking": 1},
        "findings": 1,
        "blocking": 1,
        "confirmed": 1,
        "plausible": 0,
        "plausible_verified": 0,
        "refuted": 0,
        "roles": [
            {
                "role": "conformance",
                "rounds": 1,
                "findings": 1,
                "blocking": 1,
                "confirmed": 1,
                "plausible": 0,
                "plausible_verified": 0,
                "refuted": 0,
                "confirmed_blockers": 1,
            }
        ],
    },
    "a card with a verdict and no priority": {
        "reviewed": "2026-10-01",
        "rounds": 1,
        "severity": {"blocking": 1},
        "findings": 1,
        "blocking": 1,
        "confirmed": 1,
        "plausible": 0,
        "plausible_verified": 0,
        "refuted": 0,
        "roles": [
            {
                "role": "conformance",
                "rounds": 1,
                "findings": 1,
                "blocking": 1,
                "confirmed": 1,
                "plausible": 0,
                "plausible_verified": 0,
                "refuted": 0,
                "confirmed_blockers": 1,
            }
        ],
    },
    "repeats with a missing part": {
        "reviewed": "2026-10-01",
        "rounds": 1,
        "severity": {"nit": 2},
        "findings": 2,
        "blocking": 0,
        "repeats": [("R1", "0004", "R4")],
        "roles": [{"role": "conformance", "rounds": 1, "findings": 2, "blocking": 0}],
    },
    "resolution log malformed lines": {
        "reviewed": "2026-10-01",
        "rounds": 1,
        "severity": {"nit": 1},
        "findings": 1,
        "blocking": 0,
        "verified": 3,
        "reopened": 1,
        "roles": [
            {
                "role": "conformance",
                "rounds": 1,
                "findings": 1,
                "blocking": 0,
                "first_verified": 0,
                "first_reopened": 1,
            }
        ],
    },
    "a directory in place of the old checker file": {
        "reviewed": "2026-10-01",
        "rounds": 1,
        "roles": [{"role": "adversarial", "executor": "codex", "rounds": 1}],
    },
    "shadow beside a directory primary": {
        "reviewed": "2026-10-01",
        "rounds": 1,
        "roles": [{"role": "adversarial", "executor": "codex", "rounds": 1}],
    },
    "shadow directory beside a primary": {
        "reviewed": "2026-10-01",
        "rounds": 1,
        "severity": {"nit": 1},
        "categories": {"stability": 1},
        "roles": [
            {
                "role": "conformance",
                "executor": "codex",
                "rounds": 1,
                "findings": 1,
                "blocking": 0,
                "categories": {"stability": 1},
            },
            {"role": "adversarial", "executor": "codex", "rounds": 1},
        ],
    },
    "shadow with both a new and an old primary": {
        "reviewed": "2026-10-01",
        "rounds": 1,
        "severity": {"nit": 1},
        "categories": {"stability": 1},
        "findings": 1,
        "blocking": 0,
        "shadow": [
            {
                "role": "conformance",
                "shared": 1,
                "primary_alone": 0,
                "shadow_alone": 0,
                "shared_blockers": 0,
                "primary_blockers": 0,
                "shadow_blockers": 0,
                "primary_executor": "codex",
                "shadow_executor": "claude",
            }
        ],
        "roles": [
            {
                "role": "conformance",
                "executor": "codex",
                "rounds": 1,
                "findings": 1,
                "blocking": 0,
                "categories": {"stability": 1},
            }
        ],
    },
}


@pytest.mark.parametrize(
    "name",
    [
        "front quotes and spaces",
        "front mismatched quote and indented key",
        "front control characters",
        "front by rule drops workers",
        "front lazy close and later rule",
        "front not at the start",
        "front missing and no card",
        "front unreadable verdict",
        "front two files first model wins",
        "front line counted as outside text",
        "front empty block and keys without a space",
        "front key without a space after the colon",
        "front later empty key overwrites",
        "front followed at once by a card",
    ],
)
def test_front_frontmatter_is_read_as_today(tmp_path: Path, name: str) -> None:
    assert _read(tmp_path, name) == _EXPECTED[name]


@pytest.mark.parametrize(
    "name",
    [
        "priority forms",
        "priority all six categories",
        "priority bullet spellings",
        "priority value with trailing spaces",
        "priority dash spacing",
    ],
)
def test_priority_a_priority_line_gives_the_grade_and_the_category_as_today(
    tmp_path: Path, name: str
) -> None:
    assert _read(tmp_path, name) == _EXPECTED[name]


@pytest.mark.parametrize("name", ["blocking scales"])
def test_blocking_the_blocking_grades_are_each_role_s_own(
    tmp_path: Path, name: str
) -> None:
    assert _read(tmp_path, name) == _EXPECTED[name]


@pytest.mark.parametrize(
    "name",
    [
        "verdict and status",
        "verdict none confirmed",
        "verdict adversarial scale",
        "verdict status on two lines",
        "verdict words with backticks",
    ],
)
def test_verdict_verdicts_and_statuses_count_as_today(
    tmp_path: Path, name: str
) -> None:
    assert _read(tmp_path, name) == _EXPECTED[name]


@pytest.mark.parametrize(
    "name",
    [
        "refuted heading spellings",
        "refuted heading at end without newline",
        "refuted heading empty",
        "refuted section to the end",
        "refuted deeper heading",
        "refuted heading prefix",
        "refuted without a verdict card",
        "refuted after an earlier section",
    ],
)
def test_refuted_the_refuted_section_counts_as_today(tmp_path: Path, name: str) -> None:
    assert _read(tmp_path, name) == _EXPECTED[name]


@pytest.mark.parametrize(
    "name",
    [
        "severity bullets",
        "severity bullets ignored beside cards",
        "severity bullets under a clean file",
        "severity bullets with none and no clean verdict",
    ],
)
def test_severity_old_severity_bullets_grade_as_today(
    tmp_path: Path, name: str
) -> None:
    assert _read(tmp_path, name) == _EXPECTED[name]


@pytest.mark.parametrize(
    "name", ["repeats", "repeats first piece", "repeats with a missing part"]
)
def test_repeats_repeated_cards_are_traced_as_today(tmp_path: Path, name: str) -> None:
    assert _read(tmp_path, name) == _EXPECTED[name]


@pytest.mark.parametrize("name", ["backticks in the body"])
def test_backticks_backticks_in_the_body_are_stripped_before_reading(
    tmp_path: Path, name: str
) -> None:
    assert _read(tmp_path, name) == _EXPECTED[name]


@pytest.mark.parametrize("name", ["a directory in place of the old checker file"])
def test_a_directory_a_directory_is_no_findings_file(tmp_path: Path, name: str) -> None:
    assert _read(tmp_path, name) == _EXPECTED[name]


@pytest.mark.parametrize(
    "name",
    [
        "resolution log",
        "resolution log heading spellings",
        "resolution log malformed lines",
    ],
)
def test_resolution_the_resolution_log_s_section_is_cut_as_today(
    tmp_path: Path, name: str
) -> None:
    assert _read(tmp_path, name) == _EXPECTED[name]


@pytest.mark.parametrize(
    "name",
    [
        "inconclusive lines",
        "inconclusive without a refuted section",
        "inconclusive under headings",
    ],
)
def test_inconclusive_inconclusive_lines_count_as_today(
    tmp_path: Path, name: str
) -> None:
    assert _read(tmp_path, name) == _EXPECTED[name]


@pytest.mark.parametrize(
    "name",
    [
        "outside text of cards",
        "shadows both roles",
        "a shadow with no primary",
        "a primary with no shadow",
        "refute heading without the d",
        "two verdict lines in a card",
        "a card with a verdict and no priority",
    ],
)
def test_outside_text_outside_a_card_is_not_a_card(tmp_path: Path, name: str) -> None:
    assert _read(tmp_path, name) == _EXPECTED[name]


@pytest.mark.parametrize("name", ["verdict clean with no cards"])
def test_verdict_clean_a_clean_file_with_no_card_reads_as_zero_findings(
    tmp_path: Path, name: str
) -> None:
    assert _read(tmp_path, name) == _EXPECTED[name]


@pytest.mark.parametrize(
    "name",
    [
        "shadow of the adversarial role alone",
        "shadow of the conformance role alone",
        "shadow files with a bad byte",
        "shadow beside a directory primary",
        "shadow directory beside a primary",
        "shadow with both a new and an old primary",
    ],
)
def test_shadow_shadows_are_counted_against_their_primary_as_today(
    tmp_path: Path, name: str
) -> None:
    assert _read(tmp_path, name) == _EXPECTED[name]


# turns: R7 — the home reads the front otherwise
def test_front_closes_without_a_final_newline_reads_as_today(tmp_path: Path) -> None:
    assert (
        _read(tmp_path, "front closes without a final newline")
        == _EXPECTED["front closes without a final newline"]
    )


# turns: R7 — the home reads the front otherwise
def test_front_fence_followed_by_text_reads_as_today(tmp_path: Path) -> None:
    assert (
        _read(tmp_path, "front fence followed by text")
        == _EXPECTED["front fence followed by text"]
    )


# turns: R8 — the home reads cards by indented fields
def test_two_priorities_in_one_card_reads_as_today(tmp_path: Path) -> None:
    assert (
        _read(tmp_path, "two priorities in one card")
        == _EXPECTED["two priorities in one card"]
    )


# turns: N6 — the home spells the heading exactly
def test_refuted_heading_two_spaces_reads_as_today(tmp_path: Path) -> None:
    assert (
        _read(tmp_path, "refuted heading two spaces")
        == _EXPECTED["refuted heading two spaces"]
    )


# turns: N6 — the home spells the heading exactly
def test_refuted_heading_lower_case_reads_as_today(tmp_path: Path) -> None:
    assert (
        _read(tmp_path, "refuted heading lower case")
        == _EXPECTED["refuted heading lower case"]
    )


# turns: N4 — the home ends a card at an unindented line
def test_a_card_piece_cut_at_a_heading_reads_as_today(tmp_path: Path) -> None:
    assert (
        _read(tmp_path, "a card piece cut at a heading")
        == _EXPECTED["a card piece cut at a heading"]
    )


# turns: N4 — the home ends a card at an unindented line
def test_a_heading_holds_a_priority_reads_as_today(tmp_path: Path) -> None:
    assert (
        _read(tmp_path, "a heading holds a priority")
        == _EXPECTED["a heading holds a priority"]
    )


# turns: N4 — the home ends a card at an unindented line
def test_an_unindented_line_inside_a_card_reads_as_today(tmp_path: Path) -> None:
    assert (
        _read(tmp_path, "an unindented line inside a card")
        == _EXPECTED["an unindented line inside a card"]
    )


# turns: R8 — the home reads cards by indented fields
def test_a_card_with_no_bold_title_reads_as_today(tmp_path: Path) -> None:
    assert (
        _read(tmp_path, "a card with no bold title")
        == _EXPECTED["a card with no bold title"]
    )


# turns: R8 — the home reads cards by indented fields
def test_tab_and_crlf_reads_as_today(tmp_path: Path) -> None:
    assert _read(tmp_path, "tab and CRLF") == _EXPECTED["tab and CRLF"]


# turns: R7 — the home reads the front otherwise
def test_front_fence_closed_on_the_card_line_reads_as_today(tmp_path: Path) -> None:
    assert (
        _read(tmp_path, "front fence closed on the card line")
        == _EXPECTED["front fence closed on the card line"]
    )
