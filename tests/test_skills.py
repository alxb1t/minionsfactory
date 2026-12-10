"""Skill-text structure checks: what a reader cannot check by eye in `skills/mf-*`.

Why no check holds a sentence: docs/decisions.md D42.
"""

import re
from pathlib import Path
from typing import NamedTuple

_REPO = Path(__file__).resolve().parent.parent


# The shared lists: `mf-build` owns each, `mf-cut-change` carries the same ids, and a
# scan holds their labels equal and each id run unbroken. An id is the bold first cell
# of a table row in the named `## ` section, up to the next `## ` heading.
# Why: 0011-cut-and-gate design D5, 0013-how-the-builder-writes design D3.
_SHARED_OWNERS = ("mf-build", "mf-cut-change")
_CONTRACT = "## Input contract"


def _skill_file(name: str) -> str:
    """Return a carrier's file under `skills/`: a skill's `SKILL.md`, or the path named.

    e.g. "mf-build" → "mf-build/SKILL.md", "mf-converge/references/worker.md" → itself
    """
    return name if name.endswith(".md") else f"{name}/SKILL.md"


def _section_labels(
    path: Path, heading: str, cell: str = r"\*\*(.+?)\*\*"
) -> list[str]:
    """Return the first cells of the table rows in `path`'s `heading` section.

    The section runs up to the next `## ` heading. A cell matches `cell`, bold by
    default: e.g. "| **I1** | …" → "I1".
    """
    row = re.compile(rf"^\| {cell} \|")
    labels: list[str] = []
    inside = False
    for line in path.read_text().splitlines():
        if line.startswith("## "):
            inside = line == heading
        elif inside and (match := row.match(line)):
            labels.append(match.group(1))
    return labels


def _section_ids(path: Path, heading: str, letter: str) -> list[int]:
    """Return the `letter` ids in `path`'s `heading` section, in order.

    e.g. labels "I1", "I2", "Note" → [1, 2]
    """
    return [
        int(match.group(1))
        for label in _section_labels(path, heading)
        if (match := re.fullmatch(rf"{letter}(\d+)", label))
    ]


def _shared_label_problems(
    base: Path, heading: str, owners: tuple[str, ...] = _SHARED_OWNERS
) -> list[str]:
    """Return one line per breach of the `heading` labels the `owners` carry.

    The first of `owners` owns the list; each carrier is compared with it.
    """
    problems: list[str] = []
    sets: dict[str, set[str]] = {}
    for name in owners:
        path = base / "skills" / _skill_file(name)
        if not path.is_file():
            problems.append(f"skills/{_skill_file(name)}: does not exist")
            continue
        labels = _section_labels(path, heading)
        if not labels:
            problems.append(f"skills/{_skill_file(name)}: no labels in `{heading}`")
        sets[name] = set(labels)
    first = sets.get(owners[0])
    for name in owners[1:]:
        carried = sets.get(name)
        if first and carried and first != carried:
            problems.append(
                f"labels differ: only in {owners[0]} {sorted(first - carried)}, "
                f"only in {name.split('/')[0]} {sorted(carried - first)}"
            )
    return problems


def _shared_id_problems(
    base: Path, heading: str, letter: str, owners: tuple[str, ...] = _SHARED_OWNERS
) -> list[str]:
    """Return one line per breach of the shared `heading` list in `base`'s skills."""
    problems = _shared_label_problems(base, heading, owners)
    for name in owners:
        file = _skill_file(name)
        path = base / "skills" / file
        ids = _section_ids(path, heading, letter) if path.is_file() else []
        if ids and sorted(ids) != list(range(1, max(ids) + 1)):
            problems.append(
                f"skills/{file}: ids do not run {letter}1…{letter}{max(ids)}"
            )
    return problems


def _table_text(heading: str, *labels: str) -> str:
    """Return a skill text whose `heading` table holds one row per label."""
    rows = "".join(f"| **{label}** | — |\n" for label in labels)
    return f"{heading}\n\n| label | holds |\n|---|---|\n{rows}"


def _plant(base: Path, texts: dict[str, str]) -> Path:
    """Write each named carrier's text under `base`, and return `base`."""
    for name, text in texts.items():
        path = base / "skills" / _skill_file(name)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
    return base


def _planted_problems(
    base: Path, heading: str, letter: str, owners: tuple[str, ...] = _SHARED_OWNERS
) -> list[str]:
    """Return what the scan reports for planted owners that disagree."""
    outside = f"\n## Never\n\n| **{letter}9** | outside |\n"
    ids = [(1, 2, 3), (1, 3)] + [(1, 2)] * (len(owners) - 2)
    texts = {
        name: _table_text(heading, *(f"{letter}{n}" for n in held)) + outside
        for name, held in zip(owners, ids, strict=True)
    }
    _plant(base, texts)
    return _shared_id_problems(base, heading, letter, owners)


def test_the_cut_and_the_build_carry_the_same_contract_ids() -> None:
    assert _shared_id_problems(_REPO, _CONTRACT, "I") == []


def test_the_contract_scan_reports_a_differing_id_and_a_gap(tmp_path: Path) -> None:
    assert _planted_problems(tmp_path, _CONTRACT, "I") == [
        "labels differ: only in mf-build ['I2'], only in mf-cut-change []",
        "skills/mf-cut-change/SKILL.md: ids do not run I1…I3",
    ]


def test_the_cut_and_the_build_carry_the_same_prose_rule_ids() -> None:
    assert _shared_id_problems(_REPO, "## Prose rules", "P") == []


def test_the_prose_scan_reports_a_differing_id_and_a_gap(tmp_path: Path) -> None:
    assert _planted_problems(tmp_path, "## Prose rules", "P") == [
        "labels differ: only in mf-build ['P2'], only in mf-cut-change []",
        "skills/mf-cut-change/SKILL.md: ids do not run P1…P3",
    ]


# The rules for tests: `mf-build` owns them, and the cut and converge's worker reference
# carry the same ids, since the fix station runs in a target repo and cannot be told to
# read the build. Why: 0026-test-cost design B2; 0076-context-cost design D3.
_TEST_RULE_CARRIERS = ("mf-build", "mf-cut-change", "mf-converge/references/worker.md")
_TEST_RULES = "## Rules for tests"


def test_the_build_the_cut_and_converge_carry_the_same_test_rule_ids() -> None:
    assert _shared_id_problems(_REPO, _TEST_RULES, "T", _TEST_RULE_CARRIERS) == []


def test_the_test_rule_scan_reports_each_differing_carrier_and_a_gap(
    tmp_path: Path,
) -> None:
    assert _planted_problems(tmp_path, _TEST_RULES, "T", _TEST_RULE_CARRIERS) == [
        "labels differ: only in mf-build ['T2'], only in mf-cut-change []",
        "labels differ: only in mf-build ['T3'], only in mf-converge []",
        "skills/mf-cut-change/SKILL.md: ids do not run T1…T3",
    ]


# The card: converge's worker reference owns it, and no skill carries a copy that could
# drift. A label is the bold first cell of a table row.
# Why: 0016-backlog-in-repo design D8; 0076-context-cost design D3.
_CARD_OWNER = "mf-converge/references/worker.md"
_CARD_HEADING = "## The card"


def _card_owner_problems(base: Path) -> list[str]:
    """Return one line per breach of the one-card-owner rule in `base`'s skills."""
    owner = base / "skills" / _CARD_OWNER
    problems: list[str] = []
    if not owner.is_file():
        problems.append(f"skills/{_CARD_OWNER}: does not exist")
    elif not _section_labels(owner, _CARD_HEADING):
        problems.append(f"skills/{_CARD_OWNER}: no labels in `{_CARD_HEADING}`")
    problems.extend(
        f"skills/{path.parent.name}/SKILL.md: carries `{_CARD_HEADING}`"
        for path in sorted((base / "skills").glob("*/SKILL.md"))
        if path != owner and _CARD_HEADING in path.read_text().splitlines()
    )
    return problems


def test_only_converge_carries_the_card() -> None:
    assert _card_owner_problems(_REPO) == []


def test_the_card_scan_reports_an_empty_owner_and_a_second_carrier(
    tmp_path: Path,
) -> None:
    # The owner's row past `## Never` must not count as a card field, and converge's own
    # `SKILL.md` is a skill like any other.
    _plant(
        tmp_path,
        {
            _CARD_OWNER: f"{_CARD_HEADING}\n\n## Never\n\n| **Title** | — |\n",
            "mf-converge": _table_text(_CARD_HEADING, "Title"),
            "mf-other": _table_text(_CARD_HEADING, "Title"),
        },
    )

    assert _card_owner_problems(tmp_path) == [
        f"skills/{_CARD_OWNER}: no labels in `{_CARD_HEADING}`",
        f"skills/mf-converge/SKILL.md: carries `{_CARD_HEADING}`",
        f"skills/mf-other/SKILL.md: carries `{_CARD_HEADING}`",
    ]


# A new repo starts under the rules for tests and reads its standards: the bootstrap's
# `AGENTS.md` states the one and links the other.
# Why: 0026-test-cost design B13; 0039-repository-standards design D5.
_AGENTS_TEMPLATE = "skills/mf-bootstrap/assets/AGENTS.md.tmpl"
_TEMPLATE_TESTS = "## Tests"
_TEMPLATE_LINKS = (
    "(CODING_STANDARDS.md)",
    "(CONTRIBUTING.md)",
    "(docs/decisions.md)",
    "(THREAT_MODEL.md)",
)


def _template_tests_problems(base: Path) -> list[str]:
    """Return a line per missing `## Tests` or standards link in the template."""
    text = (base / _AGENTS_TEMPLATE).read_text()
    problems = (
        []
        if _TEMPLATE_TESTS in text.splitlines()
        else [f"{_AGENTS_TEMPLATE}: no `{_TEMPLATE_TESTS}` line"]
    )
    return problems + [
        f"{_AGENTS_TEMPLATE}: no link `{link}`"
        for link in _TEMPLATE_LINKS
        if link not in text
    ]


def test_the_bootstrap_holds_its_template_tests_section() -> None:
    assert _template_tests_problems(_REPO) == []


def test_the_template_tests_scan_reports_a_wrong_heading(tmp_path: Path) -> None:
    # A heading one level down is not the section.
    (tmp_path / _AGENTS_TEMPLATE).parent.mkdir(parents=True)
    (tmp_path / _AGENTS_TEMPLATE).write_text("# <name>\n\n### Tests\n")

    assert _template_tests_problems(tmp_path) == [
        f"{_AGENTS_TEMPLATE}: no `{_TEMPLATE_TESTS}` line",
        f"{_AGENTS_TEMPLATE}: no link `(CODING_STANDARDS.md)`",
        f"{_AGENTS_TEMPLATE}: no link `(CONTRIBUTING.md)`",
        f"{_AGENTS_TEMPLATE}: no link `(docs/decisions.md)`",
        f"{_AGENTS_TEMPLATE}: no link `(THREAT_MODEL.md)`",
    ]


# The bootstrap's templates cover D18's target layout, with `/local/` a line of
# `.factory/.gitignore`, and the gate template validates the specs.
# Why: 0024-bootstrap design B11.
_TEMPLATES = "skills/mf-bootstrap/assets"
_LAYOUT_ENTRY = re.compile(r"^[├└]── (\S+)")
_RUN_OUTPUT = ".factory/"
_RUN_IGNORE = f"{_RUN_OUTPUT}.gitignore"
_LOCAL = "/local/"
_ALSO_WRITTEN = (
    "CHANGELOG.md",
    "README.md",
    "CODING_STANDARDS.md",
    "CONTRIBUTING.md",
    "THREAT_MODEL.md",
    "docs/decisions.md",
    ".betterleaks.toml",
)
_VALIDATE = "openspec validate --all --strict --no-interactive"


def _layout_entries(base: Path) -> list[str]:
    """Return the entries of D18's tree in `base`'s decisions, in order.

    e.g. "├── openspec/specs/      the living spec" → "openspec/specs/"
    """
    entries: list[str] = []
    inside = False
    for line in (base / "docs" / "decisions.md").read_text().splitlines():
        if line.startswith("### "):
            inside = line.startswith("### D18 ")
        elif inside and (match := _LAYOUT_ENTRY.match(line)):
            entries.append(match.group(1))
    return entries


def _layout_problems(base: Path) -> list[str]:
    """Return one line per breach of B11 by `base`'s bootstrap templates.

    e.g. no `AGENTS.md.tmpl` → "…/assets: no template for `AGENTS.md`"
    """
    root = base / _TEMPLATES
    targets = {
        path.relative_to(root).as_posix().removesuffix(".tmpl"): path
        for path in root.rglob("*.tmpl")
    }
    entries = _layout_entries(base)
    problems = [] if entries else ["docs/decisions.md: no tree under `### D18`"]
    for entry in [*entries, *_ALSO_WRITTEN]:
        if entry.endswith("/"):
            if not any(t.startswith(entry) for t in targets):
                problems.append(f"{_TEMPLATES}: no template under `{entry}`")
        elif entry not in targets:
            problems.append(f"{_TEMPLATES}: no template for `{entry}`")
    ignore = targets.get(_RUN_IGNORE)
    if ignore is None or _LOCAL not in ignore.read_text().splitlines():
        problems.append(f"{_TEMPLATES}: `{_RUN_IGNORE}` does not name `{_LOCAL}`")
    makefile = targets.get("Makefile")
    if makefile is None or _VALIDATE not in makefile.read_text():
        problems.append(f"{_TEMPLATES}: `Makefile` does not name `{_VALIDATE}`")
    return problems


def test_the_bootstrap_templates_cover_the_target_layout() -> None:
    assert _layout_problems(_REPO) == []

    # The gate scans for secrets; `check` is the gate's lines but the scan.
    makefile = (_REPO / _TEMPLATES / "Makefile.tmpl").read_text()
    gate, _, check = makefile.partition("\ncheck:\n")
    scan = "betterleaks dir . --no-banner --redact"
    assert _VALIDATE in gate and scan in gate
    assert _VALIDATE in check and scan not in check


def test_the_layout_scan_reports_every_breach(tmp_path: Path) -> None:
    # A D18 tree, and a later decision's tree entry that must not count.
    decisions = (
        "### D18 · The layout\n\n"
        "├── openspec/specs/      the living spec\n"
        "├── openspec/changes/    the changes\n"
        "├── Makefile             the gate\n"
        "├── AGENTS.md            what is true\n"
        "└── .factory/            the run state\n\n"
        "### D19 · Another\n\n"
        "└── docs/                outside D18\n"
    )
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "decisions.md").write_text(decisions)
    # Templates with no `openspec/changes/`, `AGENTS.md`, `README.md` or standards
    # files, a `.factory/.gitignore` that only mentions `/local/` in a comment, and a
    # gate that validates nothing.
    root = tmp_path / _TEMPLATES
    (root / "openspec" / "specs").mkdir(parents=True)
    (root / "openspec" / "specs" / ".gitkeep.tmpl").write_text("")
    (root / "Makefile.tmpl").write_text("gate:\n\ttrue\n")
    (root / "CHANGELOG.md.tmpl").write_text("## [Unreleased]\n")
    (root / ".factory").mkdir()
    (root / ".factory" / ".gitignore.tmpl").write_text("# not /local/\n*.pyc\n")

    assert _layout_problems(tmp_path) == [
        f"{_TEMPLATES}: no template under `openspec/changes/`",
        f"{_TEMPLATES}: no template for `AGENTS.md`",
        f"{_TEMPLATES}: no template for `README.md`",
        f"{_TEMPLATES}: no template for `CODING_STANDARDS.md`",
        f"{_TEMPLATES}: no template for `CONTRIBUTING.md`",
        f"{_TEMPLATES}: no template for `THREAT_MODEL.md`",
        f"{_TEMPLATES}: no template for `docs/decisions.md`",
        f"{_TEMPLATES}: no template for `.betterleaks.toml`",
        f"{_TEMPLATES}: `{_RUN_IGNORE}` does not name `{_LOCAL}`",
        f"{_TEMPLATES}: `Makefile` does not name `{_VALIDATE}`",
    ]

    # A D18 with no tree is reported, not read as clean.
    (tmp_path / "docs" / "decisions.md").write_text("### D18 · The layout\n")
    assert _layout_problems(tmp_path)[0] == "docs/decisions.md: no tree under `### D18`"


def _file_problem(path: Path) -> str | None:
    """Return `missing file` or `empty file` for a bad bundled file, else None."""
    if not path.is_file():
        return "missing file"
    return None if path.read_text().strip() else "empty file"


def _resource_problems(base: Path) -> list[str]:
    """Return missing, empty or escaping local skill-resource targets."""
    problems: list[str] = []
    for skill in sorted((base / "skills").glob("*/SKILL.md")):
        package = skill.parent.resolve()
        for target in re.findall(
            r"\[[^\]]*\]\((references/[^)\s]+)\)", skill.read_text()
        ):
            resolved = (package / target.partition("#")[0]).resolve()
            prefix = f"{skill.relative_to(base)}: {target}"
            if not resolved.is_relative_to(package):
                problems.append(f"{prefix}: outside skill package")
            elif problem := _file_problem(resolved):
                problems.append(f"{prefix}: {problem}")
    return problems


def test_bundled_role_references_resolve() -> None:
    assert _resource_problems(_REPO) == []

    # why: the build's Step 3 links a sibling skill, a target the scan cannot match.
    build = _REPO / "skills" / "mf-build" / "SKILL.md"
    assert "](../mf-simplify/SKILL.md)" in build.read_text()
    assert _file_problem(build.parent / "../mf-simplify/SKILL.md") is None

    # why: mf-plan links the cut's models file by a sibling path the scan cannot match.
    plan = _REPO / "skills" / "mf-plan" / "SKILL.md"
    assert "](../mf-cut-change/references/models.md)" in plan.read_text()
    assert _file_problem(plan.parent / "../mf-cut-change/references/models.md") is None


def _packet(path: Path) -> list[str]:
    """Return the first cell of each `## The packet` row, its backticks dropped.

    e.g. "| `diff.patch` | the patch |" → "diff.patch"
    """
    rows = _section_labels(path, "## The packet", r"([^|]+?)")
    return [cell.replace("`", "") for cell in rows[1:]]


# Each role's packet is structure a test reads, never a sentence it holds.
# Why: 0095-converge-roles design D5, C7.
def test_the_packets_hold_what_each_role_reads() -> None:
    references = _REPO / "skills" / "mf-converge" / "references"
    assert _packet(references / "generic-conformance.md") == [
        "<base>..<head>",
        "diff.patch",
        "refactor(<change-id>): simplify",
        "proposal.md",
        "design.md",
        "tasks.md",
        "specs/",
        "bundle.md",
        "debt-cards.md",
        "AGENTS.md",
        "CODING_STANDARDS.md",
        "CODE_STANDARDS.md",
        "CONTRIBUTING.md",
        "ARCHITECTURE.md",
        "docs/adr/*.md",
    ]
    adversarial = _packet(references / "generic-adversarial.md")
    assert "THREAT_MODEL.md" in adversarial and "debt-cards.md" in adversarial
    assert "bundle.md" not in adversarial


def test_resource_scan_reports_missing_empty_and_escaping_targets(
    tmp_path: Path,
) -> None:
    _plant(
        tmp_path,
        {
            "mf-example": (
                "[valid](references/valid.md)\n"
                "[section](references/valid.md#a-heading)\n"
                "[missing](references/missing.md)\n"
                "[missing section](references/missing.md#a-heading)\n"
                "[empty](references/empty.md)\n"
                "[escape](references/../../outside.md)\n"
                "[symlink](references/linked.md)\n"
                "[design](design.md)\n"
                "[external](https://example.invalid/reference.md)\n"
            )
        },
    )
    skill = tmp_path / "skills" / "mf-example"
    references = skill / "references"
    references.mkdir()
    (references / "valid.md").write_text("Read the role.\n")
    (references / "empty.md").write_text(" \n\t")
    outside = tmp_path / "skills" / "outside.md"
    outside.write_text("Readable, but outside the package.\n")
    (references / "linked.md").symlink_to(outside)

    assert _resource_problems(tmp_path) == [
        "skills/mf-example/SKILL.md: references/missing.md: missing file",
        "skills/mf-example/SKILL.md: references/missing.md#a-heading: missing file",
        "skills/mf-example/SKILL.md: references/empty.md: empty file",
        "skills/mf-example/SKILL.md: references/../../outside.md: "
        "outside skill package",
        "skills/mf-example/SKILL.md: references/linked.md: outside skill package",
    ]


# The stations run each bundled script from its owner's package: the owner by its own
# path, the release through `../<owner>/`. Why: 0030-change-impact design D6;
# 0034-gate-recipe-hardening design D5; 0037-serial-integration design Tests;
# 0040-mf-ship design D6; 0064-lighter-catch-up design D2; 0066-plan-halts design D1;
# 0081-cut-awake design D4; 0083-plan-queues design D4; 0088-paydown-2 design D7;
# 0094-lighter-converge design D5, D8; 0095-converge-roles design D8, D10;
# 0097-cross-model design D8; 0100-worker-diet design D7; 0106-cut-scripts design D9;
# 0108-converge-script design D10.
_METRICS_SCRIPTS = [
    ("mf-build", "scripts/metrics.py"),
    ("mf-release", "scripts/release.py"),
    ("mf-converge", "scripts/converge.py"),
    ("mf-build", "../mf-converge/scripts/gate_run.py"),
    ("mf-integrate", "../mf-converge/scripts/gate_run.py"),
    ("mf-integrate", "scripts/integrate.py"),
    ("mf-ship", "scripts/conduct.py"),
    ("mf-cut-change", "scripts/verify_check.py"),
    ("mf-cut-change", "scripts/awake.py"),
    ("mf-plan", "scripts/brief_check.py"),
    ("mf-plan", "../mf-ship/scripts/conduct.py"),
    ("mf-converge", "../mf-ship/scripts/conduct.py"),
    ("mf-build", "../mf-converge/scripts/bundle.py"),
    ("mf-cut-change", "../mf-converge/scripts/bundle.py"),
    ("mf-cut-change", "../mf-converge/scripts/gate_check.py"),
    ("mf-cut-change", "scripts/cut_pre.py"),
    ("mf-cut-change", "scripts/cut_check.py"),
    ("mf-cut-change", "scripts/facts.py"),
    ("mf-cut-change", "scripts/cut_context.py"),
    ("mf-plan", "../mf-cut-change/scripts/facts.py"),
    ("mf-plan", "scripts/roadmap.py"),
]
_BUNDLE_UNNAMED = [
    "skills/mf-build/SKILL.md: ../mf-converge/scripts/bundle.py: not named",
    "skills/mf-cut-change/SKILL.md: ../mf-converge/scripts/bundle.py: not named",
]
_CUT_UNNAMED = [
    "skills/mf-cut-change/SKILL.md: ../mf-converge/scripts/gate_check.py: not named",
    "skills/mf-cut-change/SKILL.md: scripts/cut_pre.py: not named",
    "skills/mf-cut-change/SKILL.md: scripts/cut_check.py: not named",
    "skills/mf-cut-change/SKILL.md: scripts/facts.py: not named",
    "skills/mf-cut-change/SKILL.md: scripts/cut_context.py: not named",
    "skills/mf-plan/SKILL.md: ../mf-cut-change/scripts/facts.py: not named",
    "skills/mf-plan/SKILL.md: scripts/roadmap.py: not named",
]


def _metrics_script_problems(base: Path) -> list[str]:
    """Return each station that does not name its script, or names a bad file."""
    problems: list[str] = []
    for name, target in _METRICS_SCRIPTS:
        skill = base / "skills" / name / "SKILL.md"
        prefix = f"skills/{name}/SKILL.md: {target}"
        if not skill.is_file() or target not in skill.read_text():
            problems.append(f"{prefix}: not named")
        elif problem := _file_problem(skill.parent / target):
            problems.append(f"{prefix}: {problem}")
    return problems


def test_the_stations_run_the_bundled_metrics_script() -> None:
    assert _metrics_script_problems(_REPO) == []


_GATE_RUN_UNNAMED = [
    "skills/mf-build/SKILL.md: ../mf-converge/scripts/gate_run.py: not named",
    "skills/mf-integrate/SKILL.md: ../mf-converge/scripts/gate_run.py: not named",
]


def test_the_metrics_script_scan_reports_a_missing_script(tmp_path: Path) -> None:
    _plant(
        tmp_path,
        {
            "mf-build": "Run `<this package>/scripts/metrics.py collect`.\n",
            "mf-converge": "Run `<this package>/scripts/converge.py`.\n",
            "mf-release": "Run `scripts/release.py pre`.\n",
        },
    )
    assert _metrics_script_problems(tmp_path) == [
        "skills/mf-build/SKILL.md: scripts/metrics.py: missing file",
        "skills/mf-release/SKILL.md: scripts/release.py: missing file",
        "skills/mf-converge/SKILL.md: scripts/converge.py: missing file",
        *_GATE_RUN_UNNAMED,
        "skills/mf-integrate/SKILL.md: scripts/integrate.py: not named",
        "skills/mf-ship/SKILL.md: scripts/conduct.py: not named",
        "skills/mf-cut-change/SKILL.md: scripts/verify_check.py: not named",
        "skills/mf-cut-change/SKILL.md: scripts/awake.py: not named",
        "skills/mf-plan/SKILL.md: scripts/brief_check.py: not named",
        "skills/mf-plan/SKILL.md: ../mf-ship/scripts/conduct.py: not named",
        "skills/mf-converge/SKILL.md: ../mf-ship/scripts/conduct.py: not named",
        *_BUNDLE_UNNAMED,
        *_CUT_UNNAMED,
    ]

    script = tmp_path / "skills" / "mf-build" / "scripts" / "metrics.py"
    script.parent.mkdir()
    script.write_text(" \n")
    (tmp_path / "skills" / "mf-release" / "SKILL.md").write_text("No metrics.\n")
    assert _metrics_script_problems(tmp_path) == [
        "skills/mf-build/SKILL.md: scripts/metrics.py: empty file",
        "skills/mf-release/SKILL.md: scripts/release.py: not named",
        "skills/mf-converge/SKILL.md: scripts/converge.py: missing file",
        *_GATE_RUN_UNNAMED,
        "skills/mf-integrate/SKILL.md: scripts/integrate.py: not named",
        "skills/mf-ship/SKILL.md: scripts/conduct.py: not named",
        "skills/mf-cut-change/SKILL.md: scripts/verify_check.py: not named",
        "skills/mf-cut-change/SKILL.md: scripts/awake.py: not named",
        "skills/mf-plan/SKILL.md: scripts/brief_check.py: not named",
        "skills/mf-plan/SKILL.md: ../mf-ship/scripts/conduct.py: not named",
        "skills/mf-converge/SKILL.md: ../mf-ship/scripts/conduct.py: not named",
        *_BUNDLE_UNNAMED,
        *_CUT_UNNAMED,
    ]


# The plan station holds its parameters, naming the required brief, and its forbidden
# acts. Why: 0032-mf-plan design D7.
_PLAN = "mf-plan"
_PLAN_PARAMETERS = "## Parameters"
_PLAN_NEVER = "## Never"


def _plan_problems(base: Path) -> list[str]:
    """Return one line per section `base`'s plan station is missing."""
    prefix = f"skills/{_PLAN}/SKILL.md"
    path = base / prefix
    if not path.is_file():
        return [f"{prefix}: does not exist"]
    problems: list[str] = []
    if "brief" not in _section_labels(path, _PLAN_PARAMETERS, cell=r"`(.+?)`"):
        problems.append(f"{prefix}: `{_PLAN_PARAMETERS}` names no `brief`")
    if _PLAN_NEVER not in path.read_text().splitlines():
        problems.append(f"{prefix}: no `{_PLAN_NEVER}`")
    return problems


def test_mf_plan_holds_its_parameters_and_never() -> None:
    assert _plan_problems(_REPO) == []


def test_the_plan_scan_reports_a_missing_section(tmp_path: Path) -> None:
    # A `brief` row past the parameters' section must not count.
    _plant(tmp_path, {_PLAN: "## Parameters\n\n## Step 1\n\n| `brief` | yes |\n"})

    assert _plan_problems(tmp_path) == [
        f"skills/{_PLAN}/SKILL.md: `{_PLAN_PARAMETERS}` names no `brief`",
        f"skills/{_PLAN}/SKILL.md: no `{_PLAN_NEVER}`",
    ]


# The cut's plan review is a fresh worker each time, a second one conditional, and a
# moderate build names one model. The scan reads the opening words of cells, the one D42
# accepts. Why: 0093-lighter-build-cut design D5.
_CUT = "mf-cut-change"
_REVIEW = "## Step 8.5 — Plan review"
_MODELS = "## Suggesting models"
_CUT_MODELS = f"{_CUT}/references/models.md"
_MODELS_FILE = f"skills/{_CUT_MODELS}"


def _section_rows(path: Path, heading: str) -> list[list[str]]:
    """Return the stripped cells of each table row in `path`'s `heading` section.

    The section runs up to the next `## ` heading: e.g. "| **first** | always |" →
    ["**first**", "always"].
    """
    rows: list[list[str]] = []
    inside = False
    for line in path.read_text().splitlines():
        if line.startswith("## "):
            inside = line == heading
        elif inside and line.startswith("|") and line.endswith("|"):
            rows.append([cell.strip() for cell in line[1:-1].split("|")])
    return rows


def _cut_review_problems(base: Path) -> list[str]:
    """Return one line per breach of the cut's plan review and moderate build."""
    prefix = f"skills/{_CUT}/SKILL.md"
    path = base / prefix
    if not path.is_file():
        return [f"{prefix}: does not exist"]
    problems: list[str] = []
    reviews = {row[0]: row for row in _section_rows(path, _REVIEW)}
    for label in ("first", "second"):
        row = reviews.get(f"**{label}**")
        if row is None:
            problems.append(f"{prefix}: `{_REVIEW}` has no **{label}** row")
            continue
        if not row[-1].startswith("a fresh worker"):
            problems.append(f"{prefix}: the **{label}** review is not a fresh worker")
        if label == "second" and not row[1].startswith("only when"):
            problems.append(f"{prefix}: the **second** review is not conditional")
    models_path = base / _MODELS_FILE
    if not models_path.is_file():
        return [*problems, f"{_MODELS_FILE}: does not exist"]
    models = _section_rows(models_path, _MODELS)
    if not any(row[-1].startswith("Sonnet 5.5 · high") for row in models):
        problems.append(f"{_MODELS_FILE}: `{_MODELS}` names no Sonnet 5.5 · high build")
    return problems


def test_the_cut_holds_its_plan_review_and_moderate_build() -> None:
    assert _cut_review_problems(_REPO) == []


def test_the_plan_review_scan_reports_each_breach(tmp_path: Path) -> None:
    prefix = f"skills/{_CUT}/SKILL.md"
    _plant(
        tmp_path,
        {
            _CUT: f"{_REVIEW}\n\n| review | runs | reviewer |\n|---|---|---|\n"
            "| **first** | always | the cutter |\n"
            "| **second** | always | a message to the first |\n",
            _CUT_MODELS: f"{_MODELS}\n\n| the change holds | build with |\n|---|---|\n"
            "| prose | the strongest tier · medium |\n",
        },
    )

    assert _cut_review_problems(tmp_path) == [
        f"{prefix}: the **first** review is not a fresh worker",
        f"{prefix}: the **second** review is not a fresh worker",
        f"{prefix}: the **second** review is not conditional",
        f"{_MODELS_FILE}: `{_MODELS}` names no Sonnet 5.5 · high build",
    ]

    # A row past its section's end must not count.
    _plant(
        tmp_path,
        {
            _CUT: f"{_REVIEW}\n\n## Step 9\n\n"
            "| **second** | only when | a fresh worker |\n",
            _CUT_MODELS: f"{_MODELS}\n\n## Never\n\n| x | Sonnet 5.5 · high |\n",
        },
    )

    assert _cut_review_problems(tmp_path) == [
        f"{prefix}: `{_REVIEW}` has no **first** row",
        f"{prefix}: `{_REVIEW}` has no **second** row",
        f"{_MODELS_FILE}: `{_MODELS}` names no Sonnet 5.5 · high build",
    ]

    # A body with no reference file is reported, not read as clean.
    (tmp_path / _MODELS_FILE).unlink()

    assert _cut_review_problems(tmp_path) == [
        f"{prefix}: `{_REVIEW}` has no **first** row",
        f"{prefix}: `{_REVIEW}` has no **second** row",
        f"{_MODELS_FILE}: does not exist",
    ]


_OLD_QUESTION = "can each task be built as written"
_NEW_QUESTION = "what else produces the thing it judges"


def _review_question_problems(base: Path) -> list[str]:
    """Return one line per part the plan review's question lacks.

    e.g. a section with only the old question → ["... has no `what else produces ...`"].
    """
    prefix = f"skills/{_CUT}/SKILL.md"
    path = base / prefix
    if not path.is_file():
        return [f"{prefix}: does not exist"]
    section = path.read_text().partition(f"{_REVIEW}\n")[2].partition("\n## ")[0]
    words = " ".join(section.split())
    return [
        f"{prefix}: `{_REVIEW}` has no `{part}`"
        for part in (
            _OLD_QUESTION,
            _NEW_QUESTION,
            "A plan that adds or changes no requirement",
        )
        if part not in words
    ]


def test_the_plan_review_asks_what_else_produces_a_rule_subject(tmp_path: Path) -> None:
    assert _review_question_problems(_REPO) == []

    prefix = f"skills/{_CUT}/SKILL.md"
    _plant(tmp_path, {_CUT: f"{_REVIEW}\n\ncan each task be built as written?\n"})

    assert _review_question_problems(tmp_path) == [
        f"{prefix}: `{_REVIEW}` has no `{_NEW_QUESTION}`",
        f"{prefix}: `{_REVIEW}` has no `A plan that adds or changes no requirement`",
    ]

    # A part past the section's end must not count.
    _plant(
        tmp_path,
        {_CUT: f"{_REVIEW}\n\n## Step 9\n\n{_OLD_QUESTION} {_NEW_QUESTION}\n"},
    )

    assert len(_review_question_problems(tmp_path)) == 3


_MODELS = "## Suggesting models"
_PARTS = ("`[rescue]`", "`[supervise]`", "[rescue]  #", "[supervise]  #")


def _models_parts_problems(base: Path) -> list[str]:
    """Return one line per rescue or supervise mention *Suggesting models* lacks.

    e.g. a section with no `[supervise]` → ["... has no `[supervise]`"].
    """
    path = base / _MODELS_FILE
    if not path.is_file():
        return [f"{_MODELS_FILE}: does not exist"]
    section = path.read_text().partition(f"{_MODELS}\n")[2].partition("\n## ")[0]
    return [
        f"{_MODELS_FILE}: `{_MODELS}` has no `{part}`"
        for part in _PARTS
        if part not in section
    ]


def test_the_skills_name_the_rescue_and_supervise_parts(tmp_path: Path) -> None:
    assert _models_parts_problems(_REPO) == []
    plan = (_REPO / "skills" / "mf-plan" / "SKILL.md").read_text()
    assert "rescue <model> <effort> · supervise <model> <effort> · shadow" in plan

    _plant(tmp_path, {_CUT_MODELS: f"{_MODELS}\n\n`[rescue]` [rescue]  # a\n"})

    assert _models_parts_problems(tmp_path) == [
        f"{_MODELS_FILE}: `{_MODELS}` has no `{part}`"
        for part in ("`[supervise]`", "[supervise]  #")
    ]

    # A part past the section's end must not count.
    _plant(tmp_path, {_CUT_MODELS: f"{_MODELS}\n\n## Never\n\n{' '.join(_PARTS)}\n"})

    assert len(_models_parts_problems(tmp_path)) == len(_PARTS)

    # A body with no reference file is reported, not read as clean.
    _plant(tmp_path, {_CUT: f"{_MODELS}\n\n{' '.join(_PARTS)}\n"})
    (tmp_path / _MODELS_FILE).unlink()

    assert _models_parts_problems(tmp_path) == [f"{_MODELS_FILE}: does not exist"]


# No skill tells a worker to run a command substitution: the conductor's shell rules
# refuse one. `$(shell …)` and `$(MAKE)` in a rule's prose are not one.
# Why: 0130-small-fixes design D5.
_SUBSTITUTION = re.compile(r"\$\((?!shell\b)[a-z]")


def _substitution_problems(base: Path) -> list[str]:
    """Return one line per `SKILL.md` line that names a command substitution."""
    return [
        f"skills/{path.parent.name}/SKILL.md:{number}: a command substitution"
        for path in sorted((base / "skills").glob("*/SKILL.md"))
        for number, line in enumerate(path.read_text().splitlines(), 1)
        if _SUBSTITUTION.search(line)
    ]


def test_no_skill_names_a_command_substitution() -> None:
    assert _substitution_problems(_REPO) == []


def test_the_substitution_scan_reports_each_line(tmp_path: Path) -> None:
    _plant(
        tmp_path,
        {"mf-x": "a\n`$(git rev-parse HEAD)`\n`$(shell …)`\n`$(MAKE)`\n"},
    )

    assert _substitution_problems(tmp_path) == [
        "skills/mf-x/SKILL.md:2: a command substitution"
    ]


# `mf-converge`'s text names each script the module map says converge loads.
# Why: 0130-small-fixes design D6.
_CONVERGE_ROW = re.compile(
    r"^\| `skills/mf-converge/scripts/converge\.py` \| [^|]+ \| ([^|]+) \|",
    re.MULTILINE,
)


def _loads_problems(base: Path) -> list[str]:
    """Return one line per script converge's map row names that its text does not.

    e.g. a row cell "a.py, b.py" and a text naming `a.py` → one line for b.py
    """
    row = _CONVERGE_ROW.search((base / "docs" / "modules.md").read_text())
    assert row, "docs/modules.md has no converge row"
    text = (base / "skills" / "mf-converge" / "SKILL.md").read_text()
    return [
        f"skills/mf-converge/SKILL.md: {name}: not named"
        for name in (cell.strip() for cell in row.group(1).split(","))
        if name not in text
    ]


def test_mf_converge_names_each_script_the_map_says_it_loads() -> None:
    assert _loads_problems(_REPO) == []


def test_the_loads_scan_reports_a_script_the_text_lacks(tmp_path: Path) -> None:
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "modules.md").write_text(
        "| `skills/mf-converge/scripts/converge.py` | station | a.py, b.py |\n"
    )
    _plant(tmp_path, {"mf-converge": "It loads `a.py`.\n"})

    assert _loads_problems(tmp_path) == ["skills/mf-converge/SKILL.md: b.py: not named"]


# One scan holds each skill to the Agent Skills standard. It reads the one-line,
# plain-valued subset of YAML that MF writes and refuses every other shape.
# Why: 0168-agent-skills design D1, D2, D7.
_LIBRARY = "mflib"
_SKILL_FIELDS = (
    "name",
    "description",
    "license",
    "compatibility",
    "metadata",
    "allowed-tools",
)
_REQUIRED_FIELDS = ("name", "description", "license", "compatibility")
_FIELD_LIMITS = {"description": 1024, "compatibility": 500}
_LICENSE = "Apache-2.0"
_NAME_LIMIT = 64
_BODY_LIMIT = 500
_NAME = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
_FRONT_LINE = re.compile(r"(?P<indent> *)(?P<key>[A-Za-z0-9_-]+):(?: +(?P<value>.*))?")
_INDICATOR = re.compile(r"""["'`\[{>|*&!%@#?,]|-(?: |$)""")
_FENCED = re.compile(
    r"^[ \t]*(`{3,}|~{3,}).*?^[ \t]*\1[ \t]*$", re.MULTILINE | re.DOTALL
)
_NON_TEXT = re.compile(
    r"true|false|yes|no|on|off|y|n|null|~|[-+]?(?:\d[\d_]*\.?\d*|\.\d+)(?:e[-+]?\d+)?"
    r"|0x[0-9a-f]+|0o[0-7]+|[-+]?\.(?:inf|nan)|\d{4}-\d\d-\d\d(?:[ tT].*)?",
    re.IGNORECASE,
)
_SPAN = re.compile(r"`([^`\n]+)`")
_LINK = re.compile(
    r"\[(?:[^\[\]]|\[[^\]]*\])*\]\(\s*<?([^)\s>]+)>?(?:\s+[\"'][^)]*)?\)"
    r"|^ {0,3}\[[^\]]+\]:[ \t]*<?(\S+?)>?(?:[ \t].*)?$",
    re.MULTILINE,
)
_PLACEHOLDER = re.compile(r"<[^<>]+>")
_PACKAGED = ("references/", "scripts/", "assets/")


class _Skill(NamedTuple):
    """A SKILL.md read: its fields, its body lines and one line per refusal."""

    fields: dict[str, tuple[int, str | None]] | None
    body: list[str]
    problems: list[str]


def _plain_problem(value: str) -> str | None:
    """Return why `value` is no plain one-line YAML value, else None.

    e.g. "a: b" → "holds a colon and a space"
    """
    if _INDICATOR.match(value):
        return "opens with a YAML indicator"
    if ": " in value:
        return "holds a colon and a space"
    if value.endswith(":"):
        return "ends in a colon"
    if " #" in value:
        return "holds a space and `#`"
    if "---" in value:
        return "holds `---`"
    return None


def _top_problem(key: str, value: str) -> str | None:
    """Return why a top-level `key: value` line is refused, else None."""
    if key not in _SKILL_FIELDS:
        return "not a field of the standard"
    if key == "metadata":
        return "a map of indented `key: value` lines, not a value" if value else None
    if _NON_TEXT.fullmatch(value):
        return "reads as a YAML bool, null, number or date"
    return _plain_problem(value)


def _read_frontmatter(path: Path, label: str) -> _Skill:
    """Return `path`'s fields and body lines, and a line per frontmatter refusal.

    e.g. "name: a" on line 2 → fields {"name": (2, "a")}; a refused value reads None
    """
    lines = path.read_text(encoding="utf-8").splitlines()
    if lines[:1] != ["---"]:
        return _Skill(
            None, [], [f"{label}:1: frontmatter: the first line is not `---`"]
        )
    close = next((n for n, line in enumerate(lines) if n and line == "---"), None)
    if close is None:
        return _Skill(None, [], [f"{label}: frontmatter: no closing `---` line"])
    problems: list[str] = []
    fields: dict[str, tuple[int, str | None]] = {}
    in_metadata, child_indent, children = False, 0, set[str]()
    for number, line in enumerate(lines[1:close], 2):
        at = f"{label}:{number}"
        match = _FRONT_LINE.fullmatch(line)
        if "\t" in line:
            problems.append(f"{at}: frontmatter: a tab")
        elif not line.strip():
            continue
        elif line.lstrip().startswith("#"):
            problems.append(f"{at}: frontmatter: a comment line")
        elif match is None:
            problems.append(f"{at}: frontmatter: not a `key: value` line")
        elif not match["indent"]:
            key, value = match["key"], (match["value"] or "").strip()
            in_metadata = key == "metadata" and not value
            child_indent, children = 0, set()
            if key in fields:
                problems.append(f"{at}: {key}: given twice")
                continue
            why = _top_problem(key, value)
            if why:
                problems.append(f"{at}: {key}: {why}")
            fields[key] = (number, None if why else value)
        elif not in_metadata:
            problems.append(f"{at}: frontmatter: an indented line outside `metadata`")
        elif child_indent not in (0, len(match["indent"])):
            problems.append(f"{at}: metadata: indented unlike its first key")
        else:
            child_indent = len(match["indent"])
            key = match["key"]
            if key in children:
                problems.append(f"{at}: metadata.{key}: given twice")
            elif why := _plain_problem((match["value"] or "").strip()):
                problems.append(f"{at}: metadata.{key}: {why}")
            children.add(key)
    return _Skill(fields, lines[close + 1 :], problems)


def _field_problems(
    label: str, folder: str, fields: dict[str, tuple[int, str | None]]
) -> list[str]:
    """Return one line per missing field, length breach or wrong `name`."""
    problems = [
        f"{label}: {key}: missing" for key in _REQUIRED_FIELDS if key not in fields
    ]
    for key, limit in _FIELD_LIMITS.items():
        number, value = fields.get(key, (0, None))
        if value is not None and not 1 <= len(value) <= limit:
            problems.append(
                f"{label}:{number}: {key}: {len(value)} characters, "
                f"1 to {limit:,} wanted"
            )
    number, value = fields.get("license", (0, None))
    if value is not None and value != _LICENSE:
        problems.append(f"{label}:{number}: license: `{value}` is not `{_LICENSE}`")
    number, name = fields.get("name", (0, None))
    if name is not None and (not _NAME.fullmatch(name) or len(name) > _NAME_LIMIT):
        problems.append(
            f"{label}:{number}: name: `{name}` is not 1 to {_NAME_LIMIT} characters "
            "of a-z, 0-9 and single inner hyphens"
        )
    elif name is not None and name != folder:
        problems.append(
            f"{label}:{number}: name: `{name}` is not its folder's name `{folder}`"
        )
    return problems


def _links(text: str) -> list[str]:
    """Return the Markdown link targets of `text` outside code, anchors kept.

    e.g. '[x](./references/a.md "t")' → ["references/a.md"]
    """
    found = _LINK.findall(_SPAN.sub("", _FENCED.sub("", text)))
    return [re.sub(r"^(?:\./)+", "", inline or ref) for inline, ref in found]


def _body_problems(base: Path, folder: Path, body: list[str]) -> list[str]:
    """Return one line per body breach: its length, links and `assets/` spans."""
    label = (folder / "SKILL.md").relative_to(base).as_posix()
    text = "\n".join(body)
    problems: list[str] = []
    if len(body) > _BODY_LIMIT:
        problems.append(
            f"{label}: body: {len(body)} lines, at most {_BODY_LIMIT} wanted"
        )
    linked: set[Path] = set()
    for target in _links(text):
        path = target.partition("#")[0]
        if not path.startswith(_PACKAGED):
            continue
        if len(path.split("/")) != 2 or not (folder / path).is_file():
            problems.append(
                f"{label}: {target}: not a file one folder below the skill's root"
            )
        else:
            linked.add((folder / path).resolve())
    references = (folder / "references").resolve()
    for file in sorted((folder / "references").glob("*.md")):
        for target in _links(file.read_text(encoding="utf-8")):
            resolved = (file.parent / target.partition("#")[0]).resolve()
            if resolved.parent == references and resolved not in linked:
                problems.append(
                    f"{file.relative_to(base).as_posix()}: {target}: "
                    "the body does not link it"
                )
    problems.extend(
        f"{label}: {span}: no such path in the skill"
        for span in _SPAN.findall(_FENCED.sub("", text))
        if span.startswith("assets/")
        and not _PLACEHOLDER.search(span)
        and not (folder / span).exists()
    )
    return problems


def _skill_folders(base: Path) -> list[Path]:
    """Return the folders directly under `base/skills`, the library left out."""
    return sorted(
        path
        for path in (base / "skills").iterdir()
        if path.is_dir() and path.name != _LIBRARY
    )


def _standard_problems(base: Path) -> list[str]:
    """Return one line per breach of the Agent Skills standard under `base/skills`.

    e.g. "skills/mf-x/SKILL.md:3: name: `mf-y` is not its folder's name `mf-x`"
    """
    problems: list[str] = []
    for folder in _skill_folders(base):
        file = folder / "SKILL.md"
        label = file.relative_to(base).as_posix()
        if not file.is_file():
            problems.append(f"{folder.relative_to(base).as_posix()}: SKILL.md: missing")
            continue
        skill = _read_frontmatter(file, label)
        problems += skill.problems
        if skill.fields is not None:
            problems += _field_problems(label, folder.name, skill.fields)
            problems += _body_problems(base, folder, skill.body)
    return problems


def test_every_skill_follows_the_agent_skills_standard() -> None:
    assert _standard_problems(_REPO) == []

    # The estimate informs a later split and fails nothing: `pytest -s` shows it.
    for folder in _skill_folders(_REPO):
        body = _read_frontmatter(folder / "SKILL.md", folder.name).body
        estimate = len("\n".join(body)) // 4
        print(f"{folder.name}: ~{estimate} tokens")


_WHERE = "skills/mf-x/SKILL.md"


def _front(**fields: str | None) -> str:
    """Return a valid frontmatter's four lines, `fields` replacing or dropping one."""
    held = {
        "name": "mf-x",
        "description": "Do x.",
        "license": "Apache-2.0",
        "compatibility": "Part of the suite.",
        **fields,
    }
    return "".join(
        f"{key}: {value}\n" for key, value in held.items() if value is not None
    )


def _doc(front: str, body: str = "Body.\n") -> str:
    """Return a `SKILL.md` text of `front` between fences, then `body`."""
    return f"---\n{front}---\n{body}"


def _plant_skill(
    base: Path, case: str, text: str | bytes, folder: str = "mf-x"
) -> Path:
    """Write one `SKILL.md` under `base/case`, and return that case's root."""
    root = base / case
    path = root / "skills" / folder / "SKILL.md"
    path.parent.mkdir(parents=True)
    if isinstance(text, bytes):
        path.write_bytes(text)
    else:
        path.write_text(text, encoding="utf-8")
    return root


def _scan(
    base: Path, case: str, front: str, body: str = "Body.\n", folder: str = "mf-x"
) -> list[str]:
    """Return what the standard scan reports for one planted skill."""
    return _standard_problems(_plant_skill(base, case, _doc(front, body), folder))


def _plant_files(root: Path, files: dict[str, str]) -> None:
    """Write each named file under the planted `mf-x` skill of `root`."""
    for name, text in files.items():
        path = root / "skills" / "mf-x" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")


def test_the_standard_scan_reports_each_breach(tmp_path: Path) -> None:
    assert _scan(tmp_path, "valid", _front()) == []

    # Each folder is a skill: the library and a file are no skill.
    root = _plant_skill(tmp_path, "folders", _doc(_front()))
    (root / "skills" / "mf-noskill" / "scripts").mkdir(parents=True)
    (root / "skills" / "mflib").mkdir()
    (root / "skills" / "README.md").write_text("A file, no skill.\n")
    assert _standard_problems(root) == ["skills/mf-noskill: SKILL.md: missing"]

    # The frontmatter is fenced.
    blank = _plant_skill(tmp_path, "blank", "\n" + _doc(_front()))
    assert _standard_problems(blank) == [
        f"{_WHERE}:1: frontmatter: the first line is not `---`"
    ]
    unclosed = _plant_skill(tmp_path, "unclosed", "---\n" + _front())
    assert _standard_problems(unclosed) == [
        f"{_WHERE}: frontmatter: no closing `---` line"
    ]

    # Each line is one the reader reads, and a blank line passes.
    assert _scan(tmp_path, "folded", _front(description=">\n  folded")) == [
        f"{_WHERE}:3: description: opens with a YAML indicator",
        f"{_WHERE}:4: frontmatter: not a `key: value` line",
    ]
    lines = {
        "- item\n": "not a `key: value` line",
        "\tkey: x\n": "a tab",
        "# note\n": "a comment line",
    }
    for n, (line, why) in enumerate(lines.items()):
        assert _scan(tmp_path, f"line-{n}", _front() + line) == [
            f"{_WHERE}:6: frontmatter: {why}"
        ], line
    deeper = _front() + "metadata:\n  a: 1\n    b: 2\n"
    assert _scan(tmp_path, "deeper", deeper) == [
        f"{_WHERE}:8: metadata: indented unlike its first key"
    ]
    assert _scan(tmp_path, "blank-line", _front() + "\n") == []

    # A value is plain: a colon, `https://agentskills.io`, `decide=recommended` and `-x`
    # inside a value pass.
    plain = {
        "- x": "opens with a YAML indicator",
        '"x"': "opens with a YAML indicator",
        "a: b": "holds a colon and a space",
        "a:": "ends in a colon",
        "a #b": "holds a space and `#`",
        "a --- b": "holds `---`",
    }
    for n, (value, why) in enumerate(plain.items()):
        assert _scan(tmp_path, f"plain-{n}", _front(description=value)) == [
            f"{_WHERE}:3: description: {why}"
        ], value
    ok = "see https://agentskills.io, decide=recommended and -x"
    assert _scan(tmp_path, "plain-ok", _front(description=ok)) == []

    # The fields are the spec's.
    fields = {
        "version: 1\n": "version: not a field of the standard",
        "name: mf-x\n": "name: given twice",
    }
    for n, (line, why) in enumerate(fields.items()):
        assert _scan(tmp_path, f"field-{n}", _front() + line) == [
            f"{_WHERE}:6: {why}"
        ], line
    assert _scan(tmp_path, "no-compat", _front(compatibility=None)) == [
        f"{_WHERE}: compatibility: missing"
    ]
    spare = _front() + "allowed-tools: Bash\nmetadata:\n  version: 1.0\n"
    assert _scan(tmp_path, "spare", spare) == []

    # The license is Apache-2.0, as D93 says.
    for n, value in enumerate(("MIT", "")):
        assert _scan(tmp_path, f"license-{n}", _front(license=value)) == [
            f"{_WHERE}:4: license: `{value}` is not `Apache-2.0`"
        ], value

    # A top-level value that YAML loads as a bool, null, number or date is no text.
    for n, value in enumerate(("true", "No", "null", "~", "123", "1.5", "2026-12-01")):
        assert _scan(tmp_path, f"nontext-{n}", _front(description=value)) == [
            f"{_WHERE}:3: description: reads as a YAML bool, null, number or date"
        ], value
    assert _scan(tmp_path, "nontext-ok", _front(description="Null of 2026")) == []

    # The name is a pattern and its folder's.
    shape = "is not 1 to 64 characters of a-z, 0-9 and single inner hyphens"
    names = {
        "mf--x": shape,
        "-mf": shape,
        "MF-x": shape,
        "mf-ü": shape,
        "m" * 65: shape,
        "mf-y": "is not its folder's name `mf-x`",
    }
    for n, (name, why) in enumerate(names.items()):
        assert _scan(tmp_path, f"name-{n}", _front(name=name)) == [
            f"{_WHERE}:2: name: `{name}` {why}"
        ], name
    assert _scan(tmp_path, "mf-ui", _front(name="mf-ui"), folder="mf-ui") == []

    # The lengths: the limit passes and one past it gives a line.
    assert _scan(tmp_path, "d-limit", _front(description="a" * 1024)) == []
    assert _scan(tmp_path, "d-over", _front(description="—" * 1025)) == [
        f"{_WHERE}:3: description: 1025 characters, 1 to 1,024 wanted"
    ]
    assert _scan(tmp_path, "d-empty", _front(description="")) == [
        f"{_WHERE}:3: description: 0 characters, 1 to 1,024 wanted"
    ]
    assert _scan(tmp_path, "c-limit", _front(compatibility="a" * 500)) == []
    assert _scan(tmp_path, "c-over", _front(compatibility="a" * 501)) == [
        f"{_WHERE}:5: compatibility: 501 characters, 1 to 500 wanted"
    ]
    assert _scan(tmp_path, "c-empty", _front(compatibility="")) == [
        f"{_WHERE}:5: compatibility: 0 characters, 1 to 500 wanted"
    ]

    # Metadata maps strings to strings.
    meta = {
        "metadata: x\n": [
            f"{_WHERE}:6: metadata: a map of indented `key: value` lines, not a value"
        ],
        'metadata:\n  a: "q"\n': [
            f"{_WHERE}:7: metadata.a: opens with a YAML indicator"
        ],
        "metadata:\n  a: 1\n  a: 2\n": [f"{_WHERE}:8: metadata.a: given twice"],
        "metadata: x\n  a: 1\n": [
            f"{_WHERE}:6: metadata: a map of indented `key: value` lines, not a value",
            f"{_WHERE}:7: frontmatter: an indented line outside `metadata`",
        ],
        "metadata:\n  a: 1\nallowed-tools: x\n  b: 2\n": [
            f"{_WHERE}:9: frontmatter: an indented line outside `metadata`"
        ],
    }
    for n, (lines_, problems) in enumerate(meta.items()):
        assert _scan(tmp_path, f"meta-{n}", _front() + lines_) == problems, lines_

    # The body: 500 lines pass, 501 give a line, the frontmatter's lines uncounted.
    assert _scan(tmp_path, "b-limit", _front(), "line\n" * 500) == []
    assert _scan(tmp_path, "b-over", _front(), "line\n" * 501) == [
        f"{_WHERE}: body: 501 lines, at most 500 wanted"
    ]

    # References and assets, one level deep.
    deep = "not a file one folder below the skill's root"

    # A body link reaches a file one folder below the root, and a file of
    # `references/` that links another needs the body's link to it too.
    body = "[a](references/a.md)\n[d](references/sub/d.md)\n[g](references/g.md#x)\n"
    root = _plant_skill(tmp_path, "links", _doc(_front(), body))
    _plant_files(root, {"references/a.md": "[b](b.md)\n", "references/b.md": "B\n"})
    assert _standard_problems(root) == [
        f"{_WHERE}: references/sub/d.md: {deep}",
        f"{_WHERE}: references/g.md#x: {deep}",
        "skills/mf-x/references/a.md: b.md: the body does not link it",
    ]

    # A titled link, a nested-bracket label, a reference-style link and a `./` path
    # are read as the plain form is.
    forms = (
        '[x](references/sub/t.md "title")\n[a [b]](references/sub/n.md)\n'
        "[r]: references/sub/r.md\n[d](./references/sub/p.md)\n"
    )
    root = _plant_skill(tmp_path, "forms", _doc(_front(), forms))
    assert _standard_problems(root) == [
        f"{_WHERE}: references/sub/{name}: {deep}"
        for name in ("t.md", "n.md", "r.md", "p.md")
    ]

    linked = body.splitlines()[0] + "\n[b](references/b.md#top)\n"
    root = _plant_skill(tmp_path, "linked", _doc(_front(), linked))
    _plant_files(root, {"references/a.md": "[b](b.md)\n", "references/b.md": "B\n"})
    assert _standard_problems(root) == []

    # A link that leaves the skill, to its own SKILL.md, to an anchor, or to a bare
    # name, and a path in code, pass.
    outside = (
        "[a](references/a.md)\n[w](worker.md)\n[o](../mf-y/SKILL.md)\n"
        "[web](https://example.invalid/references/x.md)\n"
        "`references/zzz.md` and `[c](references/nope.md)`\n"
        "```\n[d](references/nope.md)\n```\n"
    )
    root = _plant_skill(tmp_path, "exempt", _doc(_front(), outside))
    back = "[s](../SKILL.md)\n[h](#a-heading)\n[o](../../outside.md)\n"
    _plant_files(
        root,
        {"references/a.md": back + "[web](https://example.invalid/b.md)\n"},
    )
    assert _standard_problems(root) == []

    # An `assets/` path a body names exists: a link, and a code span.
    spans = (
        "[t](assets/nope.tmpl)\n[r](scripts/run.py)\n"
        "`assets/missing.tmpl` `assets/<name>.tmpl` `assets/there.tmpl` `assets/`\n"
        "`scripts/none.py`\n"
    )
    root = _plant_skill(tmp_path, "assets", _doc(_front(), spans))
    _plant_files(root, {"assets/there.tmpl": "T\n", "scripts/run.py": "R\n"})
    assert _standard_problems(root) == [
        f"{_WHERE}: assets/nope.tmpl: {deep}",
        f"{_WHERE}: assets/missing.tmpl: no such path in the skill",
    ]


def test_the_standard_scan_reads_each_shape_as_yaml_does(tmp_path: Path) -> None:
    fold = [
        f"{_WHERE}:3: description: opens with a YAML indicator",
        f"{_WHERE}:4: frontmatter: not a `key: value` line",
    ]
    crlf = _doc(_front()).replace("\n", "\r\n").encode()
    bom = b"\xef\xbb\xbf" + _doc(_front()).encode()

    # A CRLF line reads as an LF line; a byte-order mark stays and fails the fence.
    assert _standard_problems(_plant_skill(tmp_path, "crlf", crlf)) == []
    assert _standard_problems(_plant_skill(tmp_path, "bom", bom)) == [
        f"{_WHERE}:1: frontmatter: the first line is not `---`"
    ]

    # A folded value is refused, and a quoted name once, never twice.
    assert _scan(tmp_path, "pipe", _front(description="|\n  folded")) == fold
    assert _scan(tmp_path, "quoted", _front(name='"mf-x"')) == [
        f"{_WHERE}:2: name: opens with a YAML indicator"
    ]

    # The colon and space of `mf-supervise`'s old description fails; a colon with no
    # space after it, and a dash inside a value, do not.
    supervise = "carrying Supervisor: and Decided-by: supervisor trailers"
    assert _scan(tmp_path, "colon", _front(description=supervise)) == [
        f"{_WHERE}:3: description: holds a colon and a space"
    ]
    assert _scan(tmp_path, "bare-colon", _front(description="a:b -x")) == []
    assert _scan(tmp_path, "dash", _front(description="- x")) == [
        f"{_WHERE}:3: description: opens with a YAML indicator"
    ]

    # A space and `#` cuts the value, and `---` splits the file.
    assert _scan(tmp_path, "hash", _front(description="a #b")) == [
        f"{_WHERE}:3: description: holds a space and `#`"
    ]
    assert _scan(tmp_path, "rule", _front(description="a --- b")) == [
        f"{_WHERE}:3: description: holds `---`"
    ]

    # A non-ASCII name fails; an em dash counts as one character, not three bytes.
    assert _scan(tmp_path, "umlaut", _front(name="mf-ü")) == [
        f"{_WHERE}:2: name: `mf-ü` is not 1 to 64 characters of a-z, 0-9 and "
        "single inner hyphens"
    ]
    assert _scan(tmp_path, "dashes", _front(description="—" * 1024)) == []

    # `metadata` is optional, and a nested map fails.
    assert _scan(tmp_path, "no-meta", _front()) == []
    nested = _front() + "metadata:\n  a:\n    b: c\n"
    assert _scan(tmp_path, "nested", nested) == [
        f"{_WHERE}:8: metadata: indented unlike its first key"
    ]

    # Blanks at either end of a value go before a length rule.
    padded = " " * 3 + "a" * 1024 + " " * 3
    assert _scan(tmp_path, "padded", _front(description=padded)) == []
    assert _scan(tmp_path, "blanks", _front(compatibility="   ")) == [
        f"{_WHERE}:5: compatibility: 0 characters, 1 to 500 wanted"
    ]
