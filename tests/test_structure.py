"""The structure rules over the scripts, per 0124 design D1."""

import ast
import fnmatch
import re
import tomllib
from collections import Counter
from pathlib import Path

import pytest
from mflib import line as _line
from mflib import marks

_REPO = Path(__file__).resolve().parent.parent
_FOLDERS = ("skills", "scripts")
_OWNERS = (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)
_MAP = "docs/modules.md"
_LAYERS = ("conductor", "station", "reader", "gate", "home")
_SEATS = {"conductor": "skills/mf-ship/scripts/", "home": "skills/mflib/"}

LOADS_OUTSIDE: frozenset[tuple[str, str]] = frozenset(
    {
        ("brief_check.py", "verify_check.py"),
        ("converge.py", "integrate.py"),
        ("cut_check.py", "gate_check.py"),
        ("cut_check.py", "plan_check.py"),
        ("cut_context.py", "brief_check.py"),
        ("cut_context.py", "bundle.py"),
        ("facts.py", "brief_check.py"),
        ("release.py", "gate_check.py"),
        ("release.py", "gate_run.py"),
        ("release.py", "metrics.py"),
        ("review_metrics.py", "conduct.py"),
        ("review_metrics.py", "metrics.py"),
        ("review_metrics.py", "overlap.py"),
        ("verify_check.py", "plan_check.py"),
        ("viewer.py", "conduct.py"),
        ("viewer.py", "converge.py"),
    }
)
CYCLE_FILES: frozenset[str] = frozenset()
PRIVATE_REACH: frozenset[tuple[str, str]] = frozenset(
    {
        ("review_metrics.py", "_STYLE"),
        ("viewer.py", "_build_halt"),
        ("viewer.py", "_claim"),
        ("viewer.py", "_maybe"),
    }
)
OS_NAMES: frozenset[tuple[str, str]] = frozenset(
    {
        ("conduct.py", "ps"),
    }
)
LAYOUT_SITES: frozenset[tuple[str, str]] = frozenset(
    {
        ("conduct.py", ".minions/"),
        ("conformance.py", ".minions"),
        ("converge.py", ".minions/"),
        ("gate_run.py", ".minions/"),
    }
)
FORMAT_SITES: frozenset[tuple[str, str]] = frozenset(
    {
        # the spec template, no card
        ("cut_context.py", "- **"),
    }
)
SUBJECT_HEADS: tuple[str, ...] = (
    "amend the change directory",
    "land the change directory",
    "chore(release): ",
    "chore(integrate): merge",
    "chore(stack): merge",
    "): simplify",
    "file the debt cards",
    "trailers:key=",
)
SUBJECT_SITES: frozenset[tuple[str, str]] = frozenset()
HALT_WORDS: tuple[str, ...] = (
    "cap reached",
    "amend needed",
    "verify: halt",
    "usage limit",
    "re-plan: ",
    "semantic conflict",
    "release: drop — ",
    "release: resume — ",
    "cut_check: halt — ",
    "lost the race",
)
HALT_SITES: frozenset[tuple[str, str]] = frozenset()
LIST_SITES: frozenset[tuple[str, tuple[str, ...]]] = frozenset(
    {
        # a pick of stations or stages at one branch, which no table names
        ("conduct.py", ("converge", "integrate")),
        ("conduct.py", ("converge", "release")),
        ("conduct.py", ("converge-halted", "integrating")),
        ("conduct.py", ("integrate", "release")),
        ("conduct.py", ("rescue", "build")),
        ("conduct.py", ("rescue", "supervise")),
    }
)
GIT_SITES: frozenset[tuple[str, str]] = frozenset(
    {
        # the operator scripts, which run at the operator's rights
        ("cloud_setup.py", "clone_tag"),
        ("conformance.py", "_git"),
        ("corpus.py", "_git"),
        ("debt.py", "cards"),
        ("docstrings.py", "main"),
        ("release_tags.py", "run"),
        # an argv built for another runner
        ("converge.py", "_evidence"),
        ("verify_check.py", "search"),
    }
)
_TABLES = [value for value in vars(_line).values() if isinstance(value, tuple)]
_OS_WORDS = re.compile(r"\b(sandbox-exec|bwrap|caffeinate|sysctl|ps)\b")
_PORT = "skills/mflib/platform.py"
_LAYOUT = "skills/mflib/layout.py"
_STATE = ".minions"
_STATE_PREFIX = ".minions/"
_FACTORY = ".factory"
_KEPT = ".mf-ship-origin"
_XDG = ("XDG_CONFIG_HOME", "XDG_DATA_HOME", "XDG_STATE_HOME")
_HOME = "skills/mflib/"
_RUNNER = "skills/mflib/git.py"
_LOG = "status_log.md"
_RUN = "## Run"
_CARD = "- **"
_CARD_PATTERN = r"- \*\*"
_TITLE = "# Ship run"
_CLOCK = r"\d\d:\d\d:\d\d"
_CLOCK_GROUPS = r"(\d\d):(\d\d):(\d\d)"
_MARKS = frozenset(
    value
    for name, value in vars(marks).items()
    if name.isupper() and isinstance(value, str)
)
SEED = "sys.path.insert(0, str(Path(__file__).resolve().parents[2]))"
SCRIPTS_SEED = (
    'sys.path.insert(0, str(Path(__file__).resolve().parents[{}] / "skills"))'
)
_THREATS = "THREAT_MODEL.md"
_PLAIN = ("self", "cls")


def python_files(root: Path) -> list[str]:
    """Return the sorted repo-relative path of each `*.py` under the script folders.

    e.g. `["scripts/corpus.py", "skills/mf-ship/scripts/conduct.py"]`
    """
    return sorted(
        path.relative_to(root).as_posix()
        for folder in _FOLDERS
        for path in (root / folder).rglob("*.py")
    )


def _docstrings(tree: ast.Module) -> set[int]:
    """Return the ids of the module, class and function docstring nodes in `tree`."""
    found: set[int] = set()
    for node in ast.walk(tree):
        if not isinstance(node, _OWNERS) or not node.body:
            continue
        first = node.body[0]
        if (
            isinstance(first, ast.Expr)
            and isinstance(first.value, ast.Constant)
            and isinstance(first.value.value, str)
        ):
            found.add(id(first.value))
    return found


def _strings(tree: ast.Module) -> list[str]:
    """Return each string constant in `tree` outside its docstrings."""
    skip = _docstrings(tree)
    return [
        node.value
        for node in ast.walk(tree)
        if isinstance(node, ast.Constant)
        and isinstance(node.value, str)
        and id(node) not in skip
    ]


def _imported(tree: ast.Module) -> set[str]:
    """Return the base name `<module>.py` of each module an import in `tree` loads.

    e.g. `import a.y`, `from .y import z` and `from . import y` → `{"y.py"}`
    """
    found: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            found.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            found.update(
                [node.module] if node.module else (alias.name for alias in node.names)
            )
    return {f"{name.rpartition('.')[2]}.py" for name in found}


def _parse(root: Path) -> dict[str, ast.Module]:
    """Return each script's path mapped to its syntax tree."""
    return {
        path: ast.parse((root / path).read_text(encoding="utf-8"))
        for path in python_files(root)
    }


def edges(root: Path) -> dict[str, list[str]]:
    """Return each script's path mapped to the sorted paths of the scripts it names.

    e.g. `"b/y.py"` in `a/x.py` → `{"a/x.py": ["b/y.py"], "b/y.py": []}`
    """
    return _edges(_parse(root))


def _edges(trees: dict[str, ast.Module]) -> dict[str, list[str]]:
    """Return each path of `trees` mapped to the sorted paths it names or imports."""
    by_base: dict[str, list[str]] = {}
    for path in trees:
        by_base.setdefault(path.rpartition("/")[2], []).append(path)
    found: dict[str, list[str]] = {}
    for path, tree in trees.items():
        bases = {text.rpartition("/")[2] for text in _strings(tree)} | _imported(tree)
        found[path] = sorted(
            other for base in bases for other in by_base.get(base, []) if other != path
        )
    return found


def _map_lines(root: Path) -> list[tuple[str, str, str]]:
    """Return the path, layer and `names` cell of each row of the map's table, in order.

    e.g. `[("skills/mf-ship/scripts/pin.py", "conductor", "conduct.py")]`
    """
    lines: list[tuple[str, str, str]] = []
    for line in (root / _MAP).read_text(encoding="utf-8").splitlines():
        if not line.startswith("| `"):
            continue
        path, layer, names = (cell.strip() for cell in line.strip("|").split("|"))
        lines.append((path.strip("`"), layer, names))
    return lines


def map_rows(root: Path) -> dict[str, tuple[str, str]]:
    """Return each path in the map's table mapped to its layer and `names` cell.

    e.g. `{"skills/mf-ship/scripts/pin.py": ("conductor", "conduct.py")}`
    """
    return {path: (layer, names) for path, layer, names in _map_lines(root)}


def check_map(root: Path) -> list[str]:
    """Return a breach line for each way the map and the tree differ — rule 5.

    e.g. `["scripts/x.py: no row in docs/modules.md"]`
    """
    found = edges(root)
    lines = _map_lines(root)
    rows = dict.fromkeys(path for path, _, _ in lines)
    breaches = [f"{path}: no row in {_MAP}" for path in found if path not in rows]
    breaches += [f"{path}: a row with no file" for path in rows if path not in found]
    breaches += [
        f"{path}: {count} rows in {_MAP}"
        for path, count in Counter(path for path, _, _ in lines).items()
        if count > 1
    ]
    by_base: dict[str, list[str]] = {}
    for path in found:
        by_base.setdefault(path.rpartition("/")[2], []).append(path)
    breaches += [
        f"{base}: a base name held by {', '.join(paths)}"
        for base, paths in by_base.items()
        if len(paths) > 1
    ]
    for path, layer, names in lines:
        if layer not in _LAYERS:
            breaches.append(f"{path}: layer {layer!r} is none of {', '.join(_LAYERS)}")
        seat = _SEATS.get(layer, "")
        if not path.startswith(seat):
            breaches.append(f"{path}: layer {layer!r} outside {seat}")
        if path in found:
            named = ", ".join(sorted(other.rpartition("/")[2] for other in found[path]))
            if names != (named or "—"):
                breaches.append(
                    f"{path}: the map names {names!r}, the file {named or '—'!r}"
                )
    return breaches


def _against(found: set[str], listed: set[str], what: str, name: str) -> list[str]:
    """Return a line for each entry found and not listed, and each listed, not found.

    e.g. `["x.py: in a cycle, not listed in CYCLE_FILES"]`
    """
    new = [f"{entry}: {what}, not listed in {name}" for entry in sorted(found - listed)]
    gone = [f"{entry}: listed in {name}, not found" for entry in sorted(listed - found)]
    return new + gone


def _allowed(path: str, other: str, layer: dict[str, str]) -> bool:
    """Return whether rule 1 lets the script at `path` name the one at `other`."""
    return (
        path.rpartition("/")[0] == other.rpartition("/")[0]
        or layer.get(other) == "home"
        or (layer.get(path) == "conductor" and layer.get(other) == "station")
    )


def check_loads(
    root: Path, listed: frozenset[tuple[str, str]] = LOADS_OUTSIDE
) -> list[str]:
    """Return a breach line for each name the layers do not allow — rule 1.

    e.g. `["converge.py → integrate.py: a load the layers do not allow, …"]`
    """
    layer = {path: cells[0] for path, cells in map_rows(root).items()}
    found = {
        f"{path.rpartition('/')[2]} → {other.rpartition('/')[2]}"
        for path, named in edges(root).items()
        for other in named
        if not _allowed(path, other, layer)
    }
    shown = {" → ".join(pair) for pair in listed}
    return _against(found, shown, "a load the layers do not allow", "LOADS_OUTSIDE")


def _reach(found: dict[str, list[str]], start: str) -> set[str]:
    """Return the paths reachable from `start` by one edge or more."""
    seen: set[str] = set()
    todo = list(found[start])
    while todo:
        path = todo.pop()
        if path not in seen:
            seen.add(path)
            todo.extend(found[path])
    return seen


def check_cycles(root: Path, listed: frozenset[str] = CYCLE_FILES) -> list[str]:
    """Return a breach line for each file in a cycle and not listed — rule 3.

    e.g. `["pin.py: in a cycle, not listed in CYCLE_FILES"]`
    """
    found = edges(root)
    cyclic = {path.rpartition("/")[2] for path in found if path in _reach(found, path)}
    return _against(cyclic, set(listed), "in a cycle", "CYCLE_FILES")


def _top_names(tree: ast.Module) -> set[str]:
    """Return the names `tree` binds at its top by `def`, `class`, assignment or import.

    A top-level `if` or `try` binds at the top too, in each of its branches.
    """
    found: set[str] = set()
    todo: list[ast.stmt] = list(tree.body)
    while todo:
        node = todo.pop()
        if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef):
            found.add(node.name)
        elif isinstance(node, ast.Assign | ast.AnnAssign):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            found.update(
                name.id
                for target in targets
                for name in ast.walk(target)
                if isinstance(name, ast.Name)
            )
        elif isinstance(node, ast.Import | ast.ImportFrom):
            found.update(
                (alias.asname or alias.name).partition(".")[0] for alias in node.names
            )
        elif isinstance(node, ast.If):
            todo += node.body + node.orelse
        elif isinstance(node, ast.Try | ast.TryStar):
            todo += node.body + node.orelse + node.finalbody
            todo += [stmt for handler in node.handlers for stmt in handler.body]
    return found


def _text(node: ast.expr) -> str:
    """Return the text of a string constant, or `""` for any other node."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    return ""


def _taken(tree: ast.Module) -> set[str]:
    """Return each private name `tree` reads by key, `getattr`, attribute or import.

    e.g. `ns["_rows"]`, `ns.get("_rows")`, `mod._STYLE`, `from y import _z`
    """
    found: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Subscript):
            found.add(_text(node.slice))
        elif isinstance(node, ast.Call) and node.args:
            func = node.func
            if isinstance(func, ast.Attribute) and func.attr == "get":
                found.add(_text(node.args[0]))
            elif isinstance(func, ast.Name) and func.id == "getattr":
                found.add(_text(node.args[1]) if len(node.args) > 1 else "")
        elif (
            isinstance(node, ast.Attribute)
            and isinstance(node.value, ast.Name)
            and node.value.id not in _PLAIN
        ):
            found.add(node.attr)
        elif isinstance(node, ast.ImportFrom):
            found.update(alias.name for alias in node.names)
    return {name for name in found if name[:1] == "_" and name[:2] != "__"}


def check_names(
    root: Path, listed: frozenset[tuple[str, str]] = PRIVATE_REACH
) -> list[str]:
    """Return a breach line for each private name taken from a named file — rule 2.

    e.g. `["viewer.py takes _claim: a private name of a file it names, …"]`
    """
    trees = _parse(root)
    defined = {path: _top_names(tree) for path, tree in trees.items()}
    found = {
        f"{path.rpartition('/')[2]} takes {name}"
        for path, named in _edges(trees).items()
        for name in _taken(trees[path])
        if any(name in defined[other] for other in named)
    }
    shown = {f"{file} takes {name}" for file, name in listed}
    return _against(found, shown, "a private name of a file it names", "PRIVATE_REACH")


def check_os(root: Path, listed: frozenset[tuple[str, str]] = OS_NAMES) -> list[str]:
    """Return a breach line for each OS command named outside its files — rule 4.

    e.g. `["awake.py names caffeinate: an OS command, not listed in OS_NAMES"]`
    """
    found = {
        f"{path.rpartition('/')[2]} names {word}"
        for path, tree in _parse(root).items()
        if path != _PORT
        for text in _strings(tree)
        for word in _OS_WORDS.findall(text)
    }
    shown = {f"{file} names {word}" for file, word in listed}
    return _against(found, shown, "an OS command", "OS_NAMES")


def _state_name(text: str) -> str:
    """Return the state name the string `text` spells, or `""` for none.

    e.g. `".minions/debt.md"` → `".minions/"`, `"no .minions"` → `""`
    """
    if text == _STATE:
        return text
    return _STATE_PREFIX if text.startswith(_STATE_PREFIX) else ""


def _home_name(text: str) -> str:
    """Return the home-folder name the string `text` spells, or `""` for none.

    e.g. `"~/.mf-ship-origin/x"` → `".mf-ship-origin"`, `"XDG_DATA_HOME"` → itself
    """
    if _KEPT in text:
        return _KEPT
    return text if text in _XDG else ""


def check_layout(
    root: Path, listed: frozenset[tuple[str, str]] = LAYOUT_SITES
) -> list[str]:
    """Return a breach line for each state name spelled outside `layout.py` — rule 6.

    e.g. `["x.py spells XDG_DATA_HOME: a home-folder name outside layout.py"]`
    Why: 0134-run-layout design D8; a home name, whatever is listed: 0135 design D7.
    """
    spelled = {
        (path.rpartition("/")[2], text)
        for path, tree in _parse(root).items()
        if path != _LAYOUT
        for text in _strings(tree)
    }
    home = {
        f"{file} spells {name}: a home-folder name outside layout.py"
        for file, text in spelled
        if (name := _home_name(text))
    }
    folder = {
        f"{file} spells {_FACTORY}: the debt folder's name outside layout.py"
        for file, text in spelled
        if _FACTORY in text
    }
    found = {
        f"{file} spells {name}" for file, text in spelled if (name := _state_name(text))
    }
    shown = {f"{file} spells {name}" for file, name in listed if not _home_name(name)}
    state = _against(found, shown, "a state path outside layout.py", "LAYOUT_SITES")
    return sorted(home) + sorted(folder) + state


def _format_name(text: str) -> str:
    """Return the format name the string `text` spells, or `""` for none.

    e.g. `"status_log.md"` → itself, `"^(## Run\\b.*)$"` → `"## Run"`,
    `"^- \\*\\*"` → `"- **"`, `"(\\d\\d):(\\d\\d):(\\d\\d)"` → `"\\d\\d:\\d\\d:\\d\\d"`
    """
    if text == _LOG or text in _MARKS:
        return text
    if _CARD in text or _CARD_PATTERN in text:
        return _CARD
    if _RUN in text:
        return _RUN
    if _TITLE in text:
        return _TITLE
    return _CLOCK if _CLOCK in text or _CLOCK_GROUPS in text else ""


def check_formats(
    root: Path, listed: frozenset[tuple[str, str]] = FORMAT_SITES
) -> list[str]:
    """Return a breach line for each format name spelled outside the home — rule 6.

    e.g. `["x.py spells ## Run: a format name outside skills/mflib/, not listed …"]`
    Why: 0136-status-log design D9; a mark's name: 0154-marks design D9.
    """
    found = {
        f"{path.rpartition('/')[2]} spells {name}"
        for path, tree in _parse(root).items()
        if not path.startswith(_HOME)
        for text in _strings(tree)
        if (name := _format_name(text))
    }
    shown = {f"{file} spells {name}" for file, name in listed}
    return _against(found, shown, "a format name outside skills/mflib/", "FORMAT_SITES")


def check_subjects(
    root: Path, listed: frozenset[tuple[str, str]] = SUBJECT_SITES
) -> list[str]:
    """Return a breach line for each commit subject head spelled outside the home.

    e.g. `["x.py spells ): simplify: a commit subject outside skills/mflib/, …"]`
    Why: 0176-subjects design D6.
    """
    found = {
        f"{path.rpartition('/')[2]} spells {head}"
        for path, tree in _parse(root).items()
        if not path.startswith(_HOME)
        for text in _strings(tree)
        for head in SUBJECT_HEADS
        if head in text
    }
    shown = {f"{file} spells {head}" for file, head in listed}
    return _against(
        found, shown, "a commit subject outside skills/mflib/", "SUBJECT_SITES"
    )


def check_halts(
    root: Path, listed: frozenset[tuple[str, str]] = HALT_SITES
) -> list[str]:
    """Return a breach line for each halt kind's words spelled outside the home.

    e.g. `["x.py spells cap reached: a halt kind's words outside skills/mflib/, …"]`
    Why: 0178-halts design D4.
    """
    found = {
        f"{path.rpartition('/')[2]} spells {word}"
        for path, tree in _parse(root).items()
        if not path.startswith(_HOME)
        for text in _strings(tree)
        for word in HALT_WORDS
        if word in text
    }
    shown = {f"{file} spells {word}" for file, word in listed}
    return _against(
        found, shown, "a halt kind's words outside skills/mflib/", "HALT_SITES"
    )


def _words(node: ast.AST) -> tuple[str, ...]:
    """Return the strings of a literal tuple, set or list of strings, else `()`.

    e.g. `("a", "b")` → `("a", "b")`, `("a", *rest)` → `()`
    """
    if not isinstance(node, ast.Tuple | ast.Set | ast.List):
        return ()
    words = tuple(
        item.value
        for item in node.elts
        if isinstance(item, ast.Constant) and isinstance(item.value, str)
    )
    return words if len(words) == len(node.elts) else ()


def check_lists(
    root: Path, listed: frozenset[tuple[str, tuple[str, ...]]] = LIST_SITES
) -> list[str]:
    """Return a breach line for each literal list of the line's words outside the home.

    e.g. `["x.py lists ('claude', 'codex'): a literal list of one table of line.py, …"]`
    Why: 0174-names design D9.
    """
    found = {
        f"{path.rpartition('/')[2]} lists {words}"
        for path, tree in _parse(root).items()
        if not path.startswith(_HOME)
        for node in ast.walk(tree)
        if len(words := _words(node)) > 1
        and any(set(words) <= set(table) for table in _TABLES)
    }
    shown = {f"{file} lists {words}" for file, words in listed}
    return _against(
        found, shown, "a literal list of one table of line.py", "LIST_SITES"
    )


def _git_owners(tree: ast.Module) -> set[str]:
    """Return the function of each list literal in `tree` whose first item is `git`.

    A list on either side of a comparison is no argv. e.g. `["git", *args]` in
    `def run` → `{"run"}`, `words[:2] == ["git", "grep"]` → `set()`
    """
    found: set[str] = set()

    def visit(node: ast.AST, owner: str, compared: bool) -> None:
        if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
            owner = node.name
        if (
            isinstance(node, ast.List)
            and not compared
            and node.elts
            and isinstance(node.elts[0], ast.Constant)
            and node.elts[0].value == "git"
        ):
            found.add(owner)
        for child in ast.iter_child_nodes(node):
            visit(child, owner, isinstance(node, ast.Compare))

    visit(tree, "<module>", False)
    return found


def check_git(root: Path, listed: frozenset[tuple[str, str]] = GIT_SITES) -> list[str]:
    """Return a breach line for each raw git argv list outside the runner.

    e.g. `["x.py runs git in f: a git argv outside skills/mflib/git.py, …"]`
    Why: 0186-git-hardened design D4 and D11.
    """
    found = {
        f"{path.rpartition('/')[2]} runs git in {owner}"
        for path, tree in _parse(root).items()
        if path != _RUNNER
        for owner in _git_owners(tree)
    }
    shown = {f"{file} runs git in {owner}" for file, owner in listed}
    return _against(found, shown, "a git argv outside skills/mflib/git.py", "GIT_SITES")


def _loads_home(node: ast.stmt) -> bool:
    """Return whether the statement `node` imports `mflib` or a module of it."""
    if isinstance(node, ast.Import):
        return any(alias.name.partition(".")[0] == "mflib" for alias in node.names)
    return (
        isinstance(node, ast.ImportFrom)
        and (node.module or "").partition(".")[0] == "mflib"
    )


def seed(path: str) -> str:
    """Return the seed line the script at `path` takes, as `ast.unparse` writes it.

    e.g. `"scripts/metrics/run.py"` → `…resolve().parents[2] / 'skills'))`
    Why: 0134-run-layout design D7.
    """
    if path.startswith("skills/"):
        return SEED
    return ast.unparse(ast.parse(SCRIPTS_SEED.format(path.count("/"))))


def check_seed(root: Path) -> list[str]:
    """Return a breach line for each script outside the home that loads it unseeded.

    e.g. `["skills/mf-a/scripts/x.py: imports mflib with no seed line before it"]`
    """
    breaches: list[str] = []
    for path, tree in _parse(root).items():
        if path.startswith(_HOME):
            continue
        for index, node in enumerate(tree.body):
            if _loads_home(node):
                if seed(path) not in {ast.unparse(stmt) for stmt in tree.body[:index]}:
                    breaches.append(
                        f"{path}: imports mflib with no seed line before it"
                    )
                break
    return breaches


def surfaces(root: Path) -> list[str]:
    """Return the glob of each bullet under the threat model's `## Surfaces`, in order.

    e.g. `["skills/*/scripts/*", "scripts/*"]`
    """
    globs: list[str] = []
    inside = False
    for line in (root / _THREATS).read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            inside = line == "## Surfaces"
        elif inside and line.startswith("- `"):
            globs.append(line[3:].partition("`")[0])
    return globs


def check_surfaces(root: Path) -> list[str]:
    """Return a breach line for each Python file under `skills/` no surface matches.

    e.g. `["skills/mflib/x.py: matches no surface of THREAT_MODEL.md"]`
    """
    globs = surfaces(root)
    return [
        f"{path}: matches no surface of THREAT_MODEL.md"
        for path in python_files(root)
        if path.startswith("skills/")
        and not any(fnmatch.fnmatch(path, glob) for glob in globs)
    ]


def _plant(root: Path, files: dict[str, str]) -> Path:
    """Write each repo-relative file under `root` and return `root`."""
    for name, text in files.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return root


def test_edges_finds_a_path_to_another_script(tmp_path: Path) -> None:
    root = _plant(
        tmp_path,
        {
            "skills/mf-a/scripts/x.py": 'HERE = "mf-b/scripts/y.py"\n',
            "skills/mf-b/scripts/y.py": "",
        },
    )
    assert edges(root) == {
        "skills/mf-a/scripts/x.py": ["skills/mf-b/scripts/y.py"],
        "skills/mf-b/scripts/y.py": [],
    }


def test_edges_finds_a_bare_base_name(tmp_path: Path) -> None:
    root = _plant(
        tmp_path,
        {
            "scripts/x.py": 'import runpy\nrunpy.run_path("y.py")\n',
            "scripts/y.py": "",
        },
    )
    assert edges(root)["scripts/x.py"] == ["scripts/y.py"]


def test_edges_skip_a_name_in_a_docstring(tmp_path: Path) -> None:
    source = (
        '"""Run y.py."""\n'
        "class C:\n"
        '    """mf-b/scripts/y.py"""\n'
        "def f() -> None:\n"
        '    """y.py"""\n'
    )
    root = _plant(tmp_path, {"scripts/x.py": source, "scripts/y.py": ""})
    assert edges(root)["scripts/x.py"] == []


def test_edges_skip_a_self_name(tmp_path: Path) -> None:
    root = _plant(tmp_path, {"scripts/x.py": 'ME = "scripts/x.py"\n'})
    assert edges(root) == {"scripts/x.py": []}


def test_edges_skip_a_name_inside_longer_text(tmp_path: Path) -> None:
    root = _plant(
        tmp_path,
        {"scripts/x.py": 'SAY = "run y.py"\nTOO = "y.py now"\n', "scripts/y.py": ""},
    )
    assert edges(root)["scripts/x.py"] == []


@pytest.mark.parametrize(
    "source",
    [
        "import y\n",
        "import y as w\n",
        "from y import _z\n",
        "from . import y\n",
        "from .y import z\n",
    ],
    ids=["import", "import-as", "from-import", "relative", "relative-from"],
)
def test_edges_find_an_import_of_another_script(tmp_path: Path, source: str) -> None:
    root = _plant(tmp_path, {"scripts/x.py": source, "scripts/y.py": ""})
    assert edges(root)["scripts/x.py"] == ["scripts/y.py"]


def test_edges_skip_an_import_of_no_script(tmp_path: Path) -> None:
    source = "import yy\nimport os.path\nfrom os import y\n"
    root = _plant(tmp_path, {"scripts/x.py": source, "scripts/y.py": ""})
    assert edges(root)["scripts/x.py"] == []


def test_edges_cover_each_python_file_of_the_tree() -> None:
    assert sorted(edges(_REPO)) == python_files(_REPO)
    assert "skills/mf-ship/scripts/conduct.py" in python_files(_REPO)


_HEAD = "| path | layer | names |\n|---|---|---|\n"
_X = 'Y = "y.py"\n'


def _mapped(root: Path, files: dict[str, str], rows: str) -> Path:
    """Plant `files` and a map holding `rows` under `root`, and return `root`."""
    return _plant(root, {**files, _MAP: "# map\n\n" + _HEAD + rows})


def test_check_map_holds_on_the_tree() -> None:
    assert check_map(_REPO) == []


def test_check_map_holds_on_a_planted_tree(tmp_path: Path) -> None:
    rows = "| `scripts/x.py` | gate | y.py |\n| `scripts/y.py` | gate | — |\n"
    root = _mapped(tmp_path, {"scripts/x.py": _X, "scripts/y.py": ""}, rows)
    assert check_map(root) == []


def test_check_map_fails_on_a_file_with_no_row(tmp_path: Path) -> None:
    root = _mapped(tmp_path, {"scripts/x.py": ""}, "")
    assert check_map(root) == ["scripts/x.py: no row in docs/modules.md"]


def test_check_map_fails_on_a_row_with_no_file(tmp_path: Path) -> None:
    root = _mapped(tmp_path, {}, "| `scripts/gone.py` | gate | — |\n")
    assert check_map(root) == ["scripts/gone.py: a row with no file"]


def test_check_map_fails_on_a_names_cell_that_differs(tmp_path: Path) -> None:
    rows = "| `scripts/x.py` | gate | — |\n| `scripts/y.py` | gate | — |\n"
    root = _mapped(tmp_path, {"scripts/x.py": _X, "scripts/y.py": ""}, rows)
    assert check_map(root) == ["scripts/x.py: the map names '—', the file 'y.py'"]


def test_check_map_fails_on_a_layer_outside_the_list(tmp_path: Path) -> None:
    root = _mapped(tmp_path, {"scripts/x.py": ""}, "| `scripts/x.py` | helper | — |\n")
    assert check_map(root) == [
        "scripts/x.py: layer 'helper' is none of conductor, station, reader, gate, home"
    ]


def test_check_map_fails_on_a_base_name_two_files_hold(tmp_path: Path) -> None:
    rows = (
        "| `scripts/y.py` | gate | — |\n| `skills/mf-a/scripts/y.py` | station | — |\n"
    )
    root = _mapped(tmp_path, {"scripts/y.py": "", "skills/mf-a/scripts/y.py": ""}, rows)
    assert check_map(root) == [
        "y.py: a base name held by scripts/y.py, skills/mf-a/scripts/y.py"
    ]


@pytest.mark.parametrize(
    ("layer", "folder"),
    [("conductor", "skills/mf-ship/scripts/"), ("home", "skills/mflib/")],
    ids=["conductor", "home"],
)
def test_check_map_fails_on_a_layer_outside_its_folder(
    tmp_path: Path, layer: str, folder: str
) -> None:
    path = "skills/mf-a/scripts/x.py"
    root = _mapped(tmp_path, {path: ""}, f"| `{path}` | {layer} | — |\n")
    assert check_map(root) == [f"{path}: layer {layer!r} outside {folder}"]


def test_check_map_fails_on_a_path_with_two_rows(tmp_path: Path) -> None:
    rows = "| `scripts/x.py` | gate | — |\n| `scripts/x.py` | reader | — |\n"
    root = _mapped(tmp_path, {"scripts/x.py": ""}, rows)
    assert check_map(root) == ["scripts/x.py: 2 rows in docs/modules.md"]


_STATIONS = (
    "| `skills/mf-a/scripts/x.py` | station | y.py |\n"
    "| `skills/mf-b/scripts/y.py` | station | — |\n"
)
_STATION_LOAD = {
    "skills/mf-a/scripts/x.py": 'Y = "mf-b/scripts/y.py"\n',
    "skills/mf-b/scripts/y.py": "",
}


def test_check_loads_holds_on_the_tree() -> None:
    assert check_loads(_REPO) == []


def test_check_loads_fails_on_a_station_naming_another_station(
    tmp_path: Path,
) -> None:
    root = _mapped(tmp_path, _STATION_LOAD, _STATIONS)
    assert check_loads(root, listed=frozenset()) == [
        "x.py → y.py: a load the layers do not allow, not listed in LOADS_OUTSIDE"
    ]


def test_check_loads_passes_a_listed_pair(tmp_path: Path) -> None:
    root = _mapped(tmp_path, _STATION_LOAD, _STATIONS)
    assert check_loads(root, listed=frozenset({("x.py", "y.py")})) == []


def test_check_loads_passes_the_folder_the_home_and_the_conductor(
    tmp_path: Path,
) -> None:
    files = {
        "skills/mf-a/scripts/x.py": 'W = "w.py"\nH = "mflib/h.py"\n',
        "skills/mf-a/scripts/w.py": "",
        "skills/mflib/h.py": "",
        "skills/mf-ship/scripts/c.py": 'X = "mf-a/scripts/x.py"\n',
    }
    rows = (
        "| `skills/mf-a/scripts/x.py` | station | h.py, w.py |\n"
        "| `skills/mf-a/scripts/w.py` | station | — |\n"
        "| `skills/mflib/h.py` | home | — |\n"
        "| `skills/mf-ship/scripts/c.py` | conductor | x.py |\n"
    )
    root = _mapped(tmp_path, files, rows)
    assert check_loads(root, listed=frozenset()) == []


def test_check_loads_fails_on_a_listed_pair_the_tree_no_longer_holds(
    tmp_path: Path,
) -> None:
    files = {**_STATION_LOAD, "skills/mf-a/scripts/x.py": ""}
    root = _mapped(tmp_path, files, _STATIONS)
    assert check_loads(root, listed=frozenset({("x.py", "y.py")})) == [
        "x.py → y.py: listed in LOADS_OUTSIDE, not found"
    ]


_CYCLE = {"scripts/x.py": 'Y = "y.py"\n', "scripts/y.py": 'X = "x.py"\n'}


def test_check_cycles_holds_on_the_tree() -> None:
    assert check_cycles(_REPO) == []


def test_check_cycles_fails_on_a_planted_cycle(tmp_path: Path) -> None:
    root = _plant(tmp_path, {**_CYCLE, "scripts/z.py": 'X = "x.py"\n'})
    assert check_cycles(root, listed=frozenset()) == [
        "x.py: in a cycle, not listed in CYCLE_FILES",
        "y.py: in a cycle, not listed in CYCLE_FILES",
    ]


def test_check_cycles_passes_a_listed_cycle(tmp_path: Path) -> None:
    root = _plant(tmp_path, _CYCLE)
    assert check_cycles(root, listed=frozenset({"x.py", "y.py"})) == []


def test_check_cycles_fails_on_a_listed_file_in_no_cycle(tmp_path: Path) -> None:
    root = _plant(tmp_path, {**_CYCLE, "scripts/y.py": ""})
    assert check_cycles(root, listed=frozenset({"x.py", "y.py"})) == [
        "x.py: listed in CYCLE_FILES, not found",
        "y.py: listed in CYCLE_FILES, not found",
    ]


_Y = 'z = 1\n_z: int = 1\n__all__ = ["z"]\n'
_REACH = 'Y = "y.py"\nns["_z"]\n'


def _named(root: Path, source: str) -> Path:
    """Plant `scripts/x.py` holding `source` beside `scripts/y.py`; return `root`."""
    return _plant(root, {"scripts/x.py": source, "scripts/y.py": _Y})


def test_check_names_holds_on_the_tree() -> None:
    assert check_names(_REPO) == []


@pytest.mark.parametrize(
    "source",
    [
        _REACH,
        'Y = "y.py"\nns.get("_z")\n',
        'Y = "y.py"\ngetattr(ns, "_z")\n',
        'Y = "y.py"\nns._z\n',
        'Y = "y.py"\nfrom y import _z\n',
        "from y import _z\n",
        "import y\ny._z()\n",
    ],
    ids=[
        "subscript",
        "get",
        "getattr",
        "attribute",
        "from-import",
        "from-import-only",
        "import-attribute",
    ],
)
def test_check_names_fails_on_a_private_reach(tmp_path: Path, source: str) -> None:
    root = _named(tmp_path, source)
    assert check_names(root, listed=frozenset()) == [
        "x.py takes _z: a private name of a file it names, not listed in PRIVATE_REACH"
    ]


@pytest.mark.parametrize(
    "target",
    [
        'import sys\nif sys.platform == "darwin":\n    def _z() -> None: ...\n',
        "if True:\n    pass\nelse:\n    _z = 1\n",
        "try:\n    _z = 1\nexcept ImportError:\n    pass\n",
        "try:\n    pass\nexcept ImportError:\n    _z = 1\n",
        "import os as _z\n",
        "from os import path as _z\n",
    ],
    ids=["if", "else", "try", "except", "import-as", "from-import-as"],
)
def test_check_names_fails_on_a_private_name_defined_below_the_top(
    tmp_path: Path, target: str
) -> None:
    root = _plant(tmp_path, {"scripts/x.py": _REACH, "scripts/y.py": target})
    assert check_names(root, listed=frozenset()) == [
        "x.py takes _z: a private name of a file it names, not listed in PRIVATE_REACH"
    ]


@pytest.mark.parametrize(
    "source",
    [
        'Y = "y.py"\nns["z"]\n',
        'Y = "y.py"\nself._z\ncls._z\n',
        'Y = "y.py"\nns["__all__"]\n',
        'Y = "y.py"\nns["_w"]\ngetattr(ns)\n',
        'ns["_z"]\n',
    ],
    ids=["public", "self-and-cls", "dunder", "undefined", "unnamed-file"],
)
def test_check_names_passes_a_name_that_is_no_reach(
    tmp_path: Path, source: str
) -> None:
    assert check_names(_named(tmp_path, source), listed=frozenset()) == []


def test_check_names_passes_a_listed_pair(tmp_path: Path) -> None:
    root = _named(tmp_path, _REACH)
    assert check_names(root, listed=frozenset({("x.py", "_z")})) == []


def test_check_names_fails_on_a_listed_pair_the_tree_no_longer_holds(
    tmp_path: Path,
) -> None:
    root = _named(tmp_path, 'Y = "y.py"\n')
    assert check_names(root, listed=frozenset({("x.py", "_z")})) == [
        "x.py takes _z: listed in PRIVATE_REACH, not found"
    ]


_AWAKE = 'RUN = ["caffeinate", "-i"]\n'


def test_check_os_holds_on_the_tree() -> None:
    assert check_os(_REPO) == []


def test_check_os_fails_on_caffeinate_in_an_unlisted_file(tmp_path: Path) -> None:
    root = _plant(tmp_path, {"scripts/x.py": _AWAKE})
    assert check_os(root, listed=frozenset()) == [
        "x.py names caffeinate: an OS command, not listed in OS_NAMES"
    ]


def test_check_os_fails_on_bwrap_in_an_unlisted_file(tmp_path: Path) -> None:
    root = _plant(tmp_path, {"scripts/x.py": 'RUN = ["bwrap", "--"]\n'})
    assert check_os(root, listed=frozenset()) == [
        "x.py names bwrap: an OS command, not listed in OS_NAMES"
    ]


@pytest.mark.parametrize(
    "source",
    ['"""Keep awake with caffeinate."""\n', 'U = "https://x"\nW = "caffeinated"\n'],
    ids=["docstring", "longer-word"],
)
def test_check_os_passes_a_word_that_names_no_command(
    tmp_path: Path, source: str
) -> None:
    root = _plant(tmp_path, {"scripts/x.py": source})
    assert check_os(root, listed=frozenset()) == []


def test_check_os_passes_a_listed_pair(tmp_path: Path) -> None:
    root = _plant(tmp_path, {"scripts/x.py": _AWAKE})
    assert check_os(root, listed=frozenset({("x.py", "caffeinate")})) == []


def test_check_os_fails_on_a_listed_pair_the_tree_no_longer_holds(
    tmp_path: Path,
) -> None:
    root = _plant(tmp_path, {"scripts/x.py": ""})
    assert check_os(root, listed=frozenset({("x.py", "caffeinate")})) == [
        "x.py names caffeinate: listed in OS_NAMES, not found"
    ]


def test_check_os_passes_the_port_file(tmp_path: Path) -> None:
    root = _plant(tmp_path, {_PORT: _AWAKE})
    assert check_os(root, listed=frozenset()) == []


def test_check_os_fails_on_a_file_that_is_no_port(tmp_path: Path) -> None:
    root = _plant(tmp_path, {_PORT: _AWAKE, "skills/mf-a/scripts/platform.py": _AWAKE})
    assert check_os(root, listed=frozenset()) == [
        "platform.py names caffeinate: an OS command, not listed in OS_NAMES"
    ]


def test_check_layout_holds_on_the_tree() -> None:
    assert check_layout(_REPO) == []


@pytest.mark.parametrize("name", [".minions"])
def test_check_layout_fails_on_a_planted_constant(tmp_path: Path, name: str) -> None:
    root = _plant(tmp_path, {"scripts/x.py": f'R = "{name}"\n'})
    assert check_layout(root, listed=frozenset()) == [
        f"x.py spells {name}: a state path outside layout.py, "
        "not listed in LAYOUT_SITES"
    ]


@pytest.mark.parametrize("text", [".mf-ship-origin", "~/.mf-ship-origin/x"])
def test_check_layout_fails_on_a_home_folder_name(tmp_path: Path, text: str) -> None:
    root = _plant(tmp_path, {"scripts/x.py": f'R = "{text}"\n'})
    assert check_layout(root, listed=frozenset()) == [
        "x.py spells .mf-ship-origin: a home-folder name outside layout.py"
    ]


@pytest.mark.parametrize("name", ["XDG_CONFIG_HOME", "XDG_DATA_HOME", "XDG_STATE_HOME"])
def test_check_layout_fails_on_an_xdg_name(tmp_path: Path, name: str) -> None:
    root = _plant(tmp_path, {"scripts/x.py": f'R = "{name}"\n'})
    assert check_layout(root, listed=frozenset()) == [
        f"x.py spells {name}: a home-folder name outside layout.py"
    ]


@pytest.mark.parametrize("name", [".mf-ship-origin", "XDG_DATA_HOME"])
def test_check_layout_ignores_a_list_for_a_home_name(tmp_path: Path, name: str) -> None:
    root = _plant(tmp_path, {"scripts/x.py": f'R = "{name}"\n'})
    assert check_layout(root, listed=frozenset({("x.py", name)})) == [
        f"x.py spells {name}: a home-folder name outside layout.py"
    ]


def test_layout_sites_name_no_home_folder_name() -> None:
    assert [pair for pair in LAYOUT_SITES if _home_name(pair[1])] == []


def test_check_layout_fails_on_a_planted_prefix(tmp_path: Path) -> None:
    root = _plant(tmp_path, {"scripts/x.py": 'R = ".minions/debt.md"\n'})
    assert check_layout(root, listed=frozenset()) == [
        "x.py spells .minions/: a state path outside layout.py, "
        "not listed in LAYOUT_SITES"
    ]


@pytest.mark.parametrize("text", [".factory", "x/.factory/debt/", "a.factoryb"])
def test_a_string_constant_outside_the_layout_that_contains_the_folders_name_fails(
    tmp_path: Path, text: str
) -> None:
    root = _plant(tmp_path, {"scripts/x.py": f'R = "{text}"\n'})
    breach = ["x.py spells .factory: the debt folder's name outside layout.py"]
    assert check_layout(root, listed=frozenset()) == breach
    listed = check_layout(root, listed=frozenset({("x.py", ".factory")}))
    assert breach[0] in listed


def test_the_folders_name_is_free_in_the_layout_module_and_in_a_docstring(
    tmp_path: Path,
) -> None:
    root = _plant(
        tmp_path,
        {
            _LAYOUT: 'F = ".factory"\nD = ".factory/debt"\n',
            "scripts/x.py": '""".factory"""\nX = "factory"\n',
        },
    )
    assert check_layout(root, listed=frozenset()) == []


def test_check_layout_passes_the_layout_module(tmp_path: Path) -> None:
    root = _plant(
        tmp_path,
        {
            _LAYOUT: 'M = ".minions"\nD = ".minions/debt.md"\n'
            'K = ".mf-ship-origin"\nX = "XDG_STATE_HOME"\n'
        },
    )
    assert check_layout(root, listed=frozenset()) == []


def test_check_layout_fails_on_a_listed_site_that_is_gone(tmp_path: Path) -> None:
    root = _plant(tmp_path, {"scripts/x.py": ""})
    assert check_layout(root, listed=frozenset({("x.py", ".minions")})) == [
        "x.py spells .minions: listed in LAYOUT_SITES, not found"
    ]


@pytest.mark.parametrize(
    "source",
    [
        '""".minions"""\ndef f() -> None:\n    """.minions/debt.md"""\n',
        'SAY = "no .minions/debt.md"\nTOO = ".minionsx"\n',
    ],
    ids=["docstring", "longer-text"],
)
def test_check_layout_passes_a_docstring(tmp_path: Path, source: str) -> None:
    root = _plant(tmp_path, {"scripts/x.py": source})
    assert check_layout(root, listed=frozenset()) == []


def test_check_formats_holds_on_the_tree() -> None:
    assert check_formats(_REPO) == []


def test_check_formats_fails_on_a_planted_log_name(tmp_path: Path) -> None:
    root = _plant(tmp_path, {"scripts/x.py": 'LOG = "status_log.md"\n'})
    assert check_formats(root, listed=frozenset()) == [
        "x.py spells status_log.md: a format name outside skills/mflib/, "
        "not listed in FORMAT_SITES"
    ]


def test_check_formats_fails_on_a_heading_in_a_longer_string(tmp_path: Path) -> None:
    root = _plant(tmp_path, {"scripts/x.py": 'RUN = r"^(## Run\\b.*)$"\n'})
    assert check_formats(root, listed=frozenset()) == [
        "x.py spells ## Run: a format name outside skills/mflib/, "
        "not listed in FORMAT_SITES"
    ]


def test_check_formats_fails_on_a_listed_site_that_is_gone(tmp_path: Path) -> None:
    root = _plant(tmp_path, {"scripts/x.py": ""})
    assert check_formats(root, listed=frozenset({("x.py", "## Run")})) == [
        "x.py spells ## Run: listed in FORMAT_SITES, not found"
    ]


def test_check_formats_passes_the_home_modules(tmp_path: Path) -> None:
    root = _plant(
        tmp_path,
        {
            _LAYOUT: 'LOG = "status_log.md"\n',
            "skills/mflib/statuslog.py": 'HEADING = "## Run"\n',
        },
    )
    assert check_formats(root, listed=frozenset()) == []


def test_check_formats_fails_on_a_planted_mark_name(tmp_path: Path) -> None:
    root = _plant(tmp_path, {"scripts/x.py": f'MARK = "{marks.BUILD_DONE}"\n'})
    assert check_formats(root, listed=frozenset()) == [
        "x.py spells build.done: a format name outside skills/mflib/, "
        "not listed in FORMAT_SITES"
    ]


def test_check_formats_fails_on_a_listed_mark_name_that_is_gone(
    tmp_path: Path,
) -> None:
    root = _plant(tmp_path, {"scripts/x.py": ""})
    assert check_formats(root, listed=frozenset({("x.py", "build.done")})) == [
        "x.py spells build.done: listed in FORMAT_SITES, not found"
    ]


def test_check_formats_passes_a_mark_name_in_the_marks_module(tmp_path: Path) -> None:
    root = _plant(tmp_path, {"skills/mflib/marks.py": 'DONE = "build.done"\n'})
    assert check_formats(root, listed=frozenset()) == []


@pytest.mark.parametrize(
    "source",
    ['TITLE = "- **R1 — a title**"\n', 'TITLE = r"^- \\*\\*(R\\d+) — "\n'],
    ids=["plain", "escaped"],
)
def test_check_formats_card_head_fails_when_planted(
    tmp_path: Path, source: str
) -> None:
    root = _plant(tmp_path, {"scripts/x.py": source})
    assert check_formats(root, listed=frozenset()) == [
        "x.py spells - **: a format name outside skills/mflib/, "
        "not listed in FORMAT_SITES"
    ]


def test_check_formats_card_head_fails_on_a_listed_site_that_is_gone(
    tmp_path: Path,
) -> None:
    root = _plant(tmp_path, {"scripts/x.py": ""})
    assert check_formats(root, listed=frozenset({("x.py", "- **")})) == [
        "x.py spells - **: listed in FORMAT_SITES, not found"
    ]


def test_check_formats_run_log_title_fails_when_planted(tmp_path: Path) -> None:
    root = _plant(tmp_path, {"scripts/x.py": 'TITLE = "# Ship run {}"\n'})
    assert check_formats(root, listed=frozenset()) == [
        "x.py spells # Ship run: a format name outside skills/mflib/, "
        "not listed in FORMAT_SITES"
    ]


@pytest.mark.parametrize(
    "source",
    [
        'EVENT = r"^\\d\\d:\\d\\d:\\d\\d · (\\S+)"\n',
        'EVENT = r"^(\\d\\d):(\\d\\d):(\\d\\d) · (\\S+)"\n',
    ],
    ids=["plain", "grouped"],
)
def test_check_formats_run_log_clock_fails_when_planted(
    tmp_path: Path, source: str
) -> None:
    root = _plant(tmp_path, {"scripts/x.py": source})
    assert check_formats(root, listed=frozenset()) == [
        "x.py spells \\d\\d:\\d\\d:\\d\\d: a format name outside skills/mflib/, "
        "not listed in FORMAT_SITES"
    ]


def test_check_formats_run_log_fails_on_a_listed_site_that_is_gone(
    tmp_path: Path,
) -> None:
    root = _plant(tmp_path, {"scripts/x.py": ""})
    assert check_formats(root, listed=frozenset({("x.py", _CLOCK)})) == [
        "x.py spells \\d\\d:\\d\\d:\\d\\d: listed in FORMAT_SITES, not found"
    ]


def test_check_formats_run_log_passes_the_runlog_module(tmp_path: Path) -> None:
    root = _plant(
        tmp_path,
        {
            "skills/mflib/runlog.py": 'TITLE = "# Ship run {}"\n'
            'EVENT = r"^\\d\\d:\\d\\d:\\d\\d · "\n'
        },
    )
    assert check_formats(root, listed=frozenset()) == []


def test_check_formats_card_head_passes_the_findings_module(tmp_path: Path) -> None:
    root = _plant(
        tmp_path,
        {"skills/mflib/findings.py": 'HEAD = "- **"\nTITLE = r"^- \\*\\*(R\\d+)"\n'},
    )
    assert check_formats(root, listed=frozenset()) == []


@pytest.mark.parametrize(
    "source",
    [
        '"""status_log.md"""\ndef f() -> None:\n    """## Run 2 — d"""\n',
        'SAY = "the status_log.md"\nTOO = "## Ru"\n',
        'SAY = "wrote build.done"\nTOO = "build.done.x"\n',
    ],
    ids=["docstring", "no-name", "a-message-with-a-mark-name"],
)
def test_check_formats_passes_a_docstring(tmp_path: Path, source: str) -> None:
    root = _plant(tmp_path, {"scripts/x.py": source})
    assert check_formats(root, listed=frozenset()) == []


_SUBJECT_NOTE = "a commit subject outside skills/mflib/, not listed in SUBJECT_SITES"


def test_check_subjects_holds_on_the_tree() -> None:
    assert check_subjects(_REPO) == []


@pytest.mark.parametrize("head", SUBJECT_HEADS)
def test_check_subjects_fails_on_a_planted_head(tmp_path: Path, head: str) -> None:
    root = _plant(tmp_path, {"scripts/x.py": f'SAY = "docs(x): {head}"\n'})
    assert check_subjects(root, listed=frozenset()) == [
        f"x.py spells {head}: {_SUBJECT_NOTE}"
    ]


def test_check_subjects_fails_on_an_f_string_part(tmp_path: Path) -> None:
    root = _plant(tmp_path, {"scripts/x.py": 'SAY = f"refactor({1}): simplify"\n'})
    assert check_subjects(root, listed=frozenset()) == [
        f"x.py spells ): simplify: {_SUBJECT_NOTE}"
    ]


def test_check_subjects_fails_on_a_listed_site_that_is_gone(tmp_path: Path) -> None:
    root = _plant(tmp_path, {"scripts/x.py": ""})
    stale = frozenset({("x.py", "): simplify")})
    assert check_subjects(root, listed=stale) == [
        "x.py spells ): simplify: listed in SUBJECT_SITES, not found"
    ]


def test_check_subjects_passes_a_listed_site(tmp_path: Path) -> None:
    root = _plant(tmp_path, {"scripts/x.py": 'SAY = "): simplify"\n'})
    assert check_subjects(root, listed=frozenset({("x.py", "): simplify")})) == []


def test_check_subjects_passes_the_home(tmp_path: Path) -> None:
    root = _plant(tmp_path, {"skills/mflib/commits.py": 'SAY = "): simplify"\n'})
    assert check_subjects(root, listed=frozenset()) == []


def test_check_subjects_passes_a_docstring_and_a_test(tmp_path: Path) -> None:
    root = _plant(
        tmp_path,
        {
            "scripts/x.py": '"""): simplify"""\n'
            'def f() -> None:\n    """trailers:key="""\n',
            "tests/test_x.py": 'SAY = "): simplify"\n',
        },
    )
    assert check_subjects(root, listed=frozenset()) == []


_HALT_NOTE = "a halt kind's words outside skills/mflib/, not listed in HALT_SITES"


def test_check_halts_holds_on_the_tree() -> None:
    assert check_halts(_REPO) == []


@pytest.mark.parametrize("word", HALT_WORDS)
def test_check_halts_fails_on_a_planted_word(tmp_path: Path, word: str) -> None:
    root = _plant(tmp_path, {"scripts/x.py": f'SAY = "the {word}x"\n'})
    assert check_halts(root, listed=frozenset()) == [
        f"x.py spells {word}: {_HALT_NOTE}"
    ]


def test_check_halts_fails_on_an_f_string_part(tmp_path: Path) -> None:
    root = _plant(tmp_path, {"scripts/x.py": 'SAY = f"re-plan: {1}"\n'})
    assert check_halts(root, listed=frozenset()) == [
        f"x.py spells re-plan: : {_HALT_NOTE}"
    ]


def test_check_halts_passes_a_word_that_is_no_kind(tmp_path: Path) -> None:
    root = _plant(tmp_path, {"scripts/x.py": 'SAY = "a re-plan, re-planned"\n'})
    assert check_halts(root, listed=frozenset()) == []


def test_check_halts_fails_on_a_listed_site_that_is_gone(tmp_path: Path) -> None:
    root = _plant(tmp_path, {"scripts/x.py": ""})
    stale = frozenset({("x.py", "cap reached")})
    assert check_halts(root, listed=stale) == [
        "x.py spells cap reached: listed in HALT_SITES, not found"
    ]


def test_check_halts_passes_a_listed_site(tmp_path: Path) -> None:
    root = _plant(tmp_path, {"scripts/x.py": 'SAY = "cap reached"\n'})
    assert check_halts(root, listed=frozenset({("x.py", "cap reached")})) == []


def test_check_halts_passes_the_home(tmp_path: Path) -> None:
    root = _plant(tmp_path, {"skills/mflib/halts.py": 'CAP = "cap reached"\n'})
    assert check_halts(root, listed=frozenset()) == []


def test_check_halts_passes_a_docstring_and_a_test(tmp_path: Path) -> None:
    root = _plant(
        tmp_path,
        {
            "scripts/x.py": '"""cap reached"""\n'
            'def f() -> None:\n    """amend needed"""\n',
            "tests/test_x.py": 'SAY = "cap reached"\n',
        },
    )
    assert check_halts(root, listed=frozenset()) == []


_PAIR = ("claude", "codex")


def test_check_lists_holds_on_the_tree() -> None:
    assert check_lists(_REPO) == []


def test_check_lists_fails_on_a_planted_tuple(tmp_path: Path) -> None:
    root = _plant(tmp_path, {"scripts/x.py": 'X = ("hard", "moderate")\n'})
    assert check_lists(root, listed=frozenset()) == [
        "x.py lists ('hard', 'moderate'): a literal list of one table of line.py,"
        " not listed in LIST_SITES"
    ]


def test_check_lists_fails_on_a_planted_set(tmp_path: Path) -> None:
    root = _plant(tmp_path, {"skills/mf-a/scripts/x.py": 'X = {"human", "released"}\n'})
    assert check_lists(root, listed=frozenset()) == [
        "x.py lists ('human', 'released'): a literal list of one table of line.py,"
        " not listed in LIST_SITES"
    ]


def test_check_lists_fails_on_a_planted_list(tmp_path: Path) -> None:
    root = _plant(tmp_path, {"scripts/x.py": 'X = ["minor", "patch"]\n'})
    assert check_lists(root, listed=frozenset()) == [
        "x.py lists ('minor', 'patch'): a literal list of one table of line.py,"
        " not listed in LIST_SITES"
    ]


def test_check_lists_passes_a_listed_site(tmp_path: Path) -> None:
    root = _plant(tmp_path, {"scripts/x.py": 'X = ("claude", "codex")\n'})
    assert check_lists(root, listed=frozenset({("x.py", _PAIR)})) == []


def test_check_lists_fails_on_a_listed_site_that_is_gone(tmp_path: Path) -> None:
    root = _plant(tmp_path, {"scripts/x.py": ""})
    assert check_lists(root, listed=frozenset({("x.py", _PAIR)})) == [
        "x.py lists ('claude', 'codex'): listed in LIST_SITES, not found"
    ]


_MIXED = """\
A = ("build", "fix")
B = ("build", *OTHERS)
C = ("build", 1)
D = ("build",)
E = {"build": "converge"}
F = ("build", "claude")
"""


def test_check_lists_passes_a_mixed_tuple_and_the_home(tmp_path: Path) -> None:
    root = _plant(
        tmp_path,
        {"scripts/x.py": _MIXED, "skills/mflib/y.py": 'Z = ("claude", "codex")\n'},
    )
    assert check_lists(root, listed=frozenset()) == []


_GIT_NOTE = "a git argv outside skills/mflib/git.py, not listed in GIT_SITES"


def test_check_git_holds_on_the_tree() -> None:
    assert check_git(_REPO) == []


@pytest.mark.parametrize(
    ("source", "owner"),
    [
        ('def f() -> None:\n    run(["git", "status"])\n', "f"),
        ('def f(args: list[str]) -> None:\n    argv = ["git", *args]\n', "f"),
        ('async def g() -> None:\n    run(["git", "log"])\n', "g"),
        ('def f() -> None:\n    def g() -> None:\n        run(["git"])\n', "g"),
        ('RUN = ["git", "status"]\n', "<module>"),
    ],
    ids=["call", "head", "async", "nested", "module"],
)
def test_check_git_fails_on_a_planted_raw_call(
    tmp_path: Path, source: str, owner: str
) -> None:
    root = _plant(tmp_path, {"scripts/x.py": source})
    assert check_git(root, listed=frozenset()) == [
        f"x.py runs git in {owner}: {_GIT_NOTE}"
    ]


def test_check_git_fails_on_a_raw_call_in_a_station(tmp_path: Path) -> None:
    root = _plant(
        tmp_path,
        {"skills/mf-a/scripts/x.py": 'def f() -> None:\n    run(["git", "show"])\n'},
    )
    assert check_git(root, listed=frozenset()) == [f"x.py runs git in f: {_GIT_NOTE}"]


def test_check_git_fails_on_a_listed_site_that_is_gone(tmp_path: Path) -> None:
    root = _plant(tmp_path, {"scripts/x.py": 'def f() -> None:\n    run(["ls"])\n'})
    stale = frozenset({("x.py", "f")})
    assert check_git(root, listed=stale) == [
        "x.py runs git in f: listed in GIT_SITES, not found"
    ]


def test_check_git_passes_a_listed_site(tmp_path: Path) -> None:
    root = _plant(
        tmp_path, {"scripts/x.py": 'def f() -> None:\n    run(["git", "status"])\n'}
    )
    assert check_git(root, listed=frozenset({("x.py", "f")})) == []


def test_check_git_passes_the_runner(tmp_path: Path) -> None:
    root = _plant(
        tmp_path,
        {"skills/mflib/git.py": 'def run() -> None:\n    go(["git", *HEAD])\n'},
    )
    assert check_git(root, listed=frozenset()) == []


_NO_ARGV = """\
\"\"\"A docstring: ["git", "diff"].\"\"\"
TOOLS = ("git", "uv")
A = ["grep", "git"]
B = []
C = [1, "git"]
D = {"git": "grep"}
E = "git" in ["git", "grep"]
F = words[:2] == ["git", "grep"]
G = words[:2] != ["git", "grep"]
"""


def test_check_git_passes_what_is_no_argv(tmp_path: Path) -> None:
    root = _plant(tmp_path, {"scripts/x.py": _NO_ARGV})
    assert check_git(root, listed=frozenset()) == []


_SEEDED = f"import sys\nfrom pathlib import Path\n\n{SEED}\nimport mflib.platform\n"
_STATION = "skills/mf-a/scripts/x.py"


def test_check_seed_holds_on_the_tree() -> None:
    assert check_seed(_REPO) == []


@pytest.mark.parametrize(
    ("path", "source"),
    [
        (_STATION, "import mflib.platform\n"),
        (_STATION, _SEEDED.replace("parents[2]", "parents[1]")),
        (_STATION, "from mflib import platform\n"),
        (
            _STATION,
            f"import sys\nfrom pathlib import Path\n\nimport mflib.platform\n{SEED}\n",
        ),
        ("scripts/x.py", "import mflib.platform\n"),
    ],
    ids=["no-seed", "wrong-seed", "from-import", "seed-after", "scripts"],
)
def test_check_seed_fails_on_an_unseeded_import(
    tmp_path: Path, path: str, source: str
) -> None:
    root = _plant(tmp_path, {path: source})
    assert check_seed(root) == [f"{path}: imports mflib with no seed line before it"]


@pytest.mark.parametrize(
    ("path", "source"),
    [
        (_STATION, _SEEDED),
        ("skills/mflib/x.py", "import mflib.platform\n"),
        (_STATION, "def f() -> None:\n    import mflib.platform\n"),
    ],
    ids=["the-seed", "a-home-file", "not-top-level"],
)
def test_check_seed_passes_a_seeded_or_exempt_import(
    tmp_path: Path, path: str, source: str
) -> None:
    assert check_seed(_plant(tmp_path, {path: source})) == []


def _scripts_seeded(depth: int) -> str:
    """Return a script that imports the home after the `scripts/` seed of `depth`."""
    line = SCRIPTS_SEED.format(depth)
    return f"import sys\nfrom pathlib import Path\n\n{line}\nimport mflib.layout\n"


@pytest.mark.parametrize(
    ("path", "depth"),
    [("scripts/x.py", 1), ("scripts/metrics/x.py", 2)],
    ids=["scripts", "scripts-metrics"],
)
def test_check_seed_passes_a_scripts_seed_of_its_depth(
    tmp_path: Path, path: str, depth: int
) -> None:
    assert check_seed(_plant(tmp_path, {path: _scripts_seeded(depth)})) == []


def test_check_seed_fails_on_no_scripts_seed(tmp_path: Path) -> None:
    path = "scripts/metrics/x.py"
    root = _plant(tmp_path, {path: _SEEDED})
    assert check_seed(root) == [f"{path}: imports mflib with no seed line before it"]


@pytest.mark.parametrize(
    ("path", "depth"),
    [("scripts/x.py", 2), ("scripts/metrics/x.py", 1)],
    ids=["too-deep", "too-shallow"],
)
def test_check_seed_fails_on_a_scripts_seed_of_the_wrong_depth(
    tmp_path: Path, path: str, depth: int
) -> None:
    root = _plant(tmp_path, {path: _scripts_seeded(depth)})
    assert check_seed(root) == [f"{path}: imports mflib with no seed line before it"]


_SURFACES = (
    "# threats\n\n## Surfaces\n\n- `skills/*/scripts/*` — the scripts.\n"
    "- `Makefile` — the gate.\n\n## Out of scope\n\n- `skills/mflib/*` — no surface.\n"
)


def test_check_surfaces_holds_on_the_tree() -> None:
    assert check_surfaces(_REPO) == []


def test_check_surfaces_fails_on_a_file_no_surface_matches(tmp_path: Path) -> None:
    files = {
        _THREATS: _SURFACES,
        _STATION: "",
        "skills/mflib/h.py": "",
        "scripts/y.py": "",
    }
    assert check_surfaces(_plant(tmp_path, files)) == [
        "skills/mflib/h.py: matches no surface of THREAT_MODEL.md"
    ]


def test_check_surfaces_passes_a_file_a_surface_matches(tmp_path: Path) -> None:
    threats = _SURFACES.replace(
        "- `Makefile`", "- `skills/mflib/*` — home.\n- `Makefile`"
    )
    files = {_THREATS: threats, _STATION: "", "skills/mflib/h.py": ""}
    assert check_surfaces(_plant(tmp_path, files)) == []


_SCANS = (".betterleaks.toml", "skills/mf-bootstrap/assets/.betterleaks.toml.tmpl")
_CARD_PATH = ".factory/debt/0162-S3.md"
_PLANTED = r"""[[allowlists]]
description = "planted"
paths = ['''(?:^|/)\.factory/''']
"""


def _allowlisted(text: str, path: str) -> list[str]:
    """Return the descriptions of the allowlists whose path patterns match `path`."""
    lists = tomllib.loads(text).get("allowlists", [])
    return [
        entry["description"]
        for entry in lists
        if any(re.search(pattern, path) for pattern in entry.get("paths", []))
    ]


@pytest.mark.parametrize("name", _SCANS)
def test_the_secret_scan_allowlists_no_path_under_the_debt_folder(name: str) -> None:
    assert _allowlisted((_REPO / name).read_text(encoding="utf-8"), _CARD_PATH) == []


def test_an_allowlist_of_the_debt_folder_is_found() -> None:
    assert _allowlisted(_PLANTED, _CARD_PATH) == ["planted"]
