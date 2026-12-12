"""The readers of `proposal.md`'s frontmatter, each pinned as it reads today.

Why: 0184-plan-files design D8.
"""

import importlib.util
import runpy
import subprocess
from pathlib import Path
from types import ModuleType, SimpleNamespace
from typing import Any

import pytest
from conduct_load import conduct as _conduct
from mflib import proposal

_REPO = Path(__file__).resolve().parent.parent
_SKILLS = _REPO / "skills"
_CUT_CHECK = _SKILLS / "mf-cut-change" / "scripts" / "cut_check.py"
_INTEGRATE = _SKILLS / "mf-integrate" / "scripts" / "integrate.py"
_RELEASE = _SKILLS / "mf-release" / "scripts" / "release.py"
_METRICS = _SKILLS / "mf-build" / "scripts" / "metrics.py"

_OPEN = "---\nbump: minor\n"
_TEXTS = {
    "bracketed": f"{_OPEN}after: [0047-x, 0048-y]\n---\n\n# T\n",
    "bare": f"{_OPEN}after: 0047-x\n---\n\n# T\n",
    "quoted": f"{_OPEN}after: ['0047-x', \"0048-y\"]\n---\n\n# T\n",
    "empty": f"{_OPEN}after: []\n---\n\n# T\n",
    "debt-and-backlog": f"{_OPEN}debt: [A]\nbacklog: [B, C]\n---\n\n# T\n",
    "no-opening": "bump: minor\nafter: [0047-x]\n---\n\n# T\n",
    "no-closing": f"{_OPEN}after: [0047-x]\n\n# T\n",
    "indented": f"{_OPEN}  after: [0047-x]\n---\n\n# T\n",
}


def _load(name: str, path: Path) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _git(root: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-c", "user.name=mf", "-c", "user.email=mf@example.invalid"]
        + ["-c", "commit.gpgsign=false", *args],
        cwd=root,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()


def _folder(root: Path, change: str, text: str) -> Path:
    """Write the change's `proposal.md` and a ticked `tasks.md`; return its folder."""
    folder = root / "openspec" / "changes" / change
    folder.mkdir(parents=True)
    (folder / "proposal.md").write_text(text)
    (folder / "tasks.md").write_text("# T\n\n## Progress\n\n- [x] 1 — A · hard\n")
    return folder


def _branch(root: Path, change: str, text: str) -> None:
    """Commit the change's folder, in a new repository on a branch of its name."""
    _folder(root, change, text)
    _git(root, "init", "-q", "-b", change)
    _git(root, "add", ".")
    _git(root, "commit", "-q", "-m", "base")


def test_the_cut_check_pins_the_frontmatter() -> None:
    cut = _load("cut_check", _CUT_CHECK)

    def change(text: str) -> Any:  # noqa: ANN401
        return cut.Change("0184-x", Path("x"), text, "", "")

    bumps = {name: cut.row_i13(change(text), None) for name, text in _TEXTS.items()}
    lacking = "proposal.md opens no frontmatter with `bump: minor` or `bump: patch`"
    assert {name for name, said in bumps.items() if said} == {"no-opening"}
    assert bumps["no-opening"] == lacking

    asked: list[tuple[str, list[str], str]] = []

    def after_problem(ident: str, ids: list[str], default: str) -> str:
        asked.append((ident, ids, default))
        return "problem"

    pre = {"after_problem": after_problem, "default_branch": lambda: "main"}
    said = {name: cut.row_i17(change(text), pre) for name, text in _TEXTS.items()}
    assert {name for name, row in said.items() if row} == {
        "bracketed",
        "bare",
        "quoted",
        "no-closing",
        "indented",
    }
    assert [ids for _, ids, _ in asked] == [
        ["0047-x", "0048-y"],
        ["0047-x"],
        ["0047-x", "0048-y"],
        ["0047-x"],
        ["0047-x"],
    ]
    assert {(ident, default) for ident, _, default in asked} == {("0184-x", "main")}


@pytest.mark.slow
def test_integrate_conductor_and_release_pin_the_frontmatter(tmp_path: Path) -> None:
    integrate = runpy.run_path(str(_INTEGRATE))
    conduct = _conduct()
    wanted = {
        "bracketed": ["0047-x", "0048-y"],
        "bare": ["0047-x"],
        "quoted": ["0047-x", "0048-y"],
        "empty": [],
        "debt-and-backlog": [],
        "no-opening": [],
        "no-closing": ["0047-x"],
        "indented": ["0047-x"],
    }
    for name, text in _TEXTS.items():
        root = tmp_path / name
        root.mkdir()
        _branch(root, "0184-x", text)
        assert conduct["_dependencies"](root, "0184-x") == wanted[name]
        held = integrate["unready"](root, "0184-x", root)
        assert held == (f"after {wanted[name][0]}" if wanted[name] else None)

    release = _load("release_under_test", _RELEASE)
    kept: dict[str, tuple[list[str], list[str]]] = {}
    for name, text in _TEXTS.items():
        root = tmp_path / f"released-{name}"
        root.mkdir()
        _folder(root, "0184-x", text)
        keys = release._proposal(SimpleNamespace(cwd=root), "0184-x")
        assert keys == proposal.front(text)
        kept[name] = (
            list(proposal.items(keys.get("after", ""))),
            list(proposal.paid(keys)),
        )
    assert kept == {
        "bracketed": (["0047-x", "0048-y"], []),
        "bare": (["0047-x"], []),
        "quoted": (["0047-x", "0048-y"], []),
        "empty": ([], []),
        "debt-and-backlog": ([], ["A"]),
        "no-opening": ([], []),
        "no-closing": (["0047-x"], []),
        "indented": (["0047-x"], []),
    }


def test_the_collector_pins_the_version(tmp_path: Path) -> None:
    metrics = _load("metrics", _METRICS)
    unreleased = metrics.UNRELEASED
    versions = {
        "after-bump": (f"{_OPEN}version: v0.5\n---\n\n# T\n", "v0.5"),
        "before-bump": ("---\nversion: v0.5\nbump: minor\n---\n\n# T\n", "v0.5"),
        "none": (f"{_OPEN}---\n\n# T\n", unreleased),
        "in-body": (f"{_OPEN}---\n\nversion: v0.5\n", unreleased),
        "no-opening": ("bump: minor\nversion: v0.5\n---\n\n# T\n", unreleased),
        "no-closing": (f"{_OPEN}version: v0.5\n\n# T\n", "v0.5"),
        "indented": (f"{_OPEN}  version: v0.5\n---\n\n# T\n", "v0.5"),
        "spaced-key": (f"{_OPEN}version : v0.5\n---\n\n# T\n", "v0.5"),
        "dashes-spaced": (f"{_OPEN}version: v0.5\n--- \n\nversion: v0.6\n", "v0.5"),
        "empty": (f"{_OPEN}version:\n---\n\n# T\n", unreleased),
    }
    for name, (text, _) in versions.items():
        root = tmp_path / name
        root.mkdir()
        _folder(root, "0184-x", text)
    found = {
        name: metrics.change_version(tmp_path / name, "0184-x") for name in versions
    }
    assert found == {name: wanted for name, (_, wanted) in versions.items()}


def test_the_block_is_the_keys_between_the_dashes() -> None:
    assert {name: proposal.front(text) for name, text in _TEXTS.items()} == {
        "bracketed": {"bump": "minor", "after": "[0047-x, 0048-y]"},
        "bare": {"bump": "minor", "after": "0047-x"},
        "quoted": {"bump": "minor", "after": "['0047-x', \"0048-y\"]"},
        "empty": {"bump": "minor", "after": "[]"},
        "debt-and-backlog": {"bump": "minor", "debt": "[A]", "backlog": "[B, C]"},
        "no-opening": {},
        "no-closing": {"bump": "minor", "after": "[0047-x]"},
        "indented": {"bump": "minor", "after": "[0047-x]"},
    }
    assert proposal.front("") == {}
    assert proposal.front("---\n---\nbump: minor\n") == {}
    assert proposal.front("---\nbump: minor\n --- \nafter: [a]\n") == {"bump": "minor"}
    assert proposal.front("---\nno colon\nnote : a: b\n---\n") == {"note": "a: b"}
    assert proposal.front("---\r\nbump: minor\r\n---\r\n") == {"bump": "minor"}
    # Only a line feed ends a line: a form feed or U+2028 forges no key.
    for mark in ("\x0b", "\x0c", "\x1c", "\x85", " ", " "):
        assert proposal.front(f"---\nnote: a{mark}debt: [R1]\n---\n") == {
            "note": f"a{mark}debt: [R1]"
        }


@pytest.mark.parametrize(
    ("value", "found"),
    [
        ("[0047-x, 0048-y]", ("0047-x", "0048-y")),
        ("0047-x", ("0047-x",)),
        ("['0047-x', \"0048-y\"]", ("0047-x", "0048-y")),
        ("[`0047-x`, , 0048-y]", ("0047-x", "0048-y")),
        ("0047-x, 0048-y", ("0047-x, 0048-y",)),
        ("[A] a note", ("[A] a note",)),
        ("none", ("none",)),
        ("[]", ()),
        ("[ ]", ()),
        ("", ()),
    ],
)
def test_a_list_reads_as_the_one_reading_of_the_frontmatter(
    value: str, found: tuple[str, ...]
) -> None:
    assert proposal.items(value) == found


def test_a_key_is_named_by_the_block_alone() -> None:
    assert proposal.named(_TEXTS["bracketed"], "after") == ("0047-x", "0048-y")
    assert proposal.named(_TEXTS["bare"], "after") == ("0047-x",)
    assert proposal.named(_TEXTS["bracketed"], "debt") == ()
    assert proposal.named(_TEXTS["no-opening"], "after") == ()
    assert proposal.named(f"{_OPEN}---\n\nafter: [0047-x]\n", "after") == ()


def test_the_paid_cards_are_debt_before_backlog_by_the_keys_presence() -> None:
    assert proposal.paid({"debt": "[A]", "backlog": "[B, C]"}) == ("A",)
    assert proposal.paid({"backlog": "[B, C]"}) == ("B", "C")
    assert proposal.paid({"debt": "[]", "backlog": "[B]"}) == ()
    assert proposal.paid({"after": "[0047-x]"}) == ()
    assert proposal.paid({}) == ()


def test_the_scaffold_block_leaves_out_a_key_with_no_ids() -> None:
    assert proposal.KEYS == ("after", "beside", "debt")
    assert proposal.lines("minor", {}) == ["---", "bump: minor", "---"]
    assert proposal.lines(
        "patch", {"debt": ["A", "B"], "beside": [], "after": ["0047-x"]}
    ) == ["---", "bump: patch", "after: [0047-x]", "debt: [A, B]", "---"]


def test_the_scaffold_block_reads_back_as_its_keys() -> None:
    lists = {"after": ["0047-x", "0048-y"], "beside": ["0049-z"], "debt": ["A"]}
    text = "\n".join([*proposal.lines("minor", lists), "", "# T", ""])
    assert proposal.front(text) == {
        "bump": "minor",
        "after": "[0047-x, 0048-y]",
        "beside": "[0049-z]",
        "debt": "[A]",
    }
    assert proposal.named(text, "after") == ("0047-x", "0048-y")


def test_the_version_goes_below_the_first_bump_line() -> None:
    assert proposal.versioned(_TEXTS["empty"], "v0.5") == (
        "---\nbump: minor\nversion: v0.5\nafter: []\n---\n\n# T\n"
    )
    twice = "bump: minor\n\nbump: patch\n"
    assert proposal.versioned(twice, "v0.5") == (
        "bump: minor\nversion: v0.5\n\nbump: patch\n"
    )
    assert proposal.versioned("---\n  bump: minor\n---\n", "v0.5") is None
    assert proposal.versioned("# T\n", "v0.5") is None
    assert proposal.versioned("bump: minor", "v0.5") is None
