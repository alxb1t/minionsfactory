"""The readers of `proposal.md`'s frontmatter, each pinned as it reads today.

Why: 0184-plan-files design D8.
"""

import importlib.util
import runpy
import subprocess
from pathlib import Path
from types import ModuleType, SimpleNamespace
from typing import Any

from conduct_load import conduct as _conduct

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
    read = {name: cut.frontmatter(text) for name, text in _TEXTS.items()}
    assert read == {
        "bracketed": {"bump": "minor", "after": "[0047-x, 0048-y]"},
        "bare": {"bump": "minor", "after": "0047-x"},
        "quoted": {"bump": "minor", "after": "['0047-x', \"0048-y\"]"},
        "empty": {"bump": "minor", "after": "[]"},
        "debt-and-backlog": {"bump": "minor", "debt": "[A]", "backlog": "[B, C]"},
        "no-opening": {},
        "no-closing": {"bump": "minor", "after": "[0047-x]"},
        "indented": {"bump": "minor", "after": "[0047-x]"},
    }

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
    assert cut.items("[`0047-x`, , 0048-y]") == ["0047-x", "0048-y"]
    assert cut.items("0047-x, 0048-y") == ["0047-x, 0048-y"]
    assert cut.items("[ ]") == []
    assert {(ident, default) for ident, _, default in asked} == {("0184-x", "main")}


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
    for ns in (integrate, conduct):
        assert {name: ns["_after"](text) for name, text in _TEXTS.items()} == wanted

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
        assert keys == release._front(text)
        named = keys["debt"] if "debt" in keys else keys.get("backlog")
        kept[name] = (
            release._items(keys.get("after", "")),
            release._items(named or ""),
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
