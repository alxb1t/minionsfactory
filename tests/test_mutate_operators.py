"""The operators of `mf-mutate`: edits, order, scope and benchmark, per 0163 D4."""

import ast
import hashlib
import json
import runpy
from pathlib import Path
from typing import Protocol

import pytest


class _Mutant(Protocol):
    """The fields of `operators.Mut` a test reads."""

    op: str
    variant: str
    start: int
    end: int
    repl: str


_REPO = Path(__file__).resolve().parent.parent
_SCRIPT = _REPO / "skills/mf-mutate/scripts/operators.py"
_CORPUS = _REPO / "tests/data/mutate/corpus.json"
_SHA256 = "a78cb82432e06d3d8e600bd69f7e24c869eebf9ef9280382311b66e4a84cdefc"
_BANNED = ("mflib", "subprocess", "os", "pathlib", "shutil", "open")

# A floor is raised, never lowered: 0163-mutate design D16.
FLOOR_PAIRS = 320
FLOOR_SURVIVORS = 70
FLOOR_DEFAULT_PAIRS = 285
FLOOR_DEFAULT_SURVIVORS = 65

OPS = runpy.run_path(str(_SCRIPT))

CASES: dict[str, tuple[str, str, str]] = {
    "cmp": ("x = a < b\n", "<", "x = a >= b\n"),
    "bool": ("x = a and b\n", "and", "x = a or b\n"),
    "not": ("x = not a\n", "remove", "x = a\n"),
    "const": ("x = True\n", "bool", "x = False\n"),
    "raise": ("def f():\n    raise E\n", "pass", "def f():\n    pass\n"),
    "ret": ("def f():\n    return 1\n", "none", "def f():\n    return None\n"),
    "call": ("f(x)\n", "pass", "pass\n"),
    "arith": ("x = a + b\n", "+", "x = a - b\n"),
    "cmp_boundary": ("x = a < b\n", "<<=", "x = a <= b\n"),
    "not_add": ("if a:\n    pass\n", "test", "if not a:\n    pass\n"),
    "number": ("x = 2\n", "int+1", "x = 3\n"),
    "operand_drop": ("x = a or b\n", "operand", "x = b\n"),
    "branch_pass": ("if a:\n    f()\n", "body", "if a:\n    pass\n"),
    "if_test": ("if a:\n    f()\n", "True", "if True:\n    f()\n"),
    "call_args": ("f(a, b)\n", "swap", "f(b, a)\n"),
    "default": ("def f(a=1):\n    pass\n", "none", "def f(a=None):\n    pass\n"),
    "stmt_delete": (
        "def f():\n    a = 1\n    b = 2\n",
        "remove",
        "def f():\n    b = 2\n",
    ),
    "loopctl": ("for a in b:\n    break\n", "break", "for a in b:\n    continue\n"),
    "empty_value": ("x = [a]\n", "kind", "x = []\n"),
    "str_edit": ("x = 'ab'\n", "first", "x = 'b'\n"),
    "regex_pat": ("re.match(r'a+', s)\n", "quant", "re.match(r'a*', s)\n"),
    "regex_call": ("re.match(r'a', s)\n", "func", "re.search(r'a', s)\n"),
    "slice_index": ("x = a[0]\n", "0to-1", "x = a[-1]\n"),
    "unwrap": ("x = sorted(a)\n", "sorted", "x = a\n"),
    "sibling": ("x = any(a)\n", "any", "x = all(a)\n"),
    "except": (
        "try:\n    f()\nexcept ValueError:\n    pass\n",
        "widen",
        "try:\n    f()\nexcept Exception:\n    pass\n",
    ),
    "stmt_swap": ("a = 1\nb = 2\n", "adjacent", "b = 2\na = 1\n"),
}

# One text that reaches every form the operators read, the rare ones among them.
WIDE = '''\
"""A module docstring."""
import re
from x import y

PATTERN = r"^(?P<a>\\d{2,3})|b{1}|c{,4}(?:d|e)[^]x]?$\\Z\\b"
LITERAL = "a\\x41\\N{BULLET}{{}}é"


class C:
    """A class docstring."""

    y: int
    z: int = 1

    async def g(self, a=None, *, k=2, **kw):
        """A method docstring."""
        return [b for b in a if b if not b]


def f(a, b=-1, c=1.5, d=0.0):
    if not a and b or (c := 1):
        x = (a if b else c) + 1 - 2 * 3 // 4 | 5
        del x
        assert a < b <= c > d >= a == b != c
        assert a in b and a not in b and a is b and a is not b
    elif b:
        pass
    else:
        raise ValueError("no")
    "a statement of one string"
    if c:
        a = 1; b = 2
        x = 0x10 + 1j + "a" * 2  # a comment
    while a:
        a -= 1
        continue
    while True:
        break
    for i in b:
        break
    try:
        f(*a, a, a)
        g(a, b, k=c, j=d)
        h(a, k=b)
        h(k=b)
        k(a,  # a note
          b)
    except Exception:
        raise
    except (TypeError, KeyError) as error:
        print(error)
        print(error)
    finally:
        pass
    s = a[0] + a[-1] + a[1:b] + a[:b or c] + a[c > d :] + a[x:]
    t = sorted(*a), reversed(a), a.strip(), max(a), a.startswith(b), a.exists()
    u = re.match(PATTERN, s) or re.search(PATTERN, s, re.I) or re.fullmatch("a", s)
    v = re.sub(r"(a|b)c)", "", s, flags=re.I | re.M) or re.findall("a\\\\d", s)
    w = re.compile("a" "b") or re.split(r"[ab]+x*", s, 0, re.S) or re.escape(s)
    z = re.subn(r"a", "b", s, 1, re.I | re.X) or pat.match(s)
    q = rf"x{a}y" f"{b}z" "" r"x\\\\" f"a{{b"
    e = {a: b}, {a}, (a,), {a: b for a in b}, {a for a in b}, "", b""
    e0 = f"{a}"
    e1 = "s"
    e2 = b"x"
    e3 = 2
    e4 = [a]
    e5 = {a: b}
    e6 = {a}
    e7 = None
    m = lambda n=None: n
    n: int
    if a:
        return
    if b:
        return None
    return -2 if a else f"{a!r}text"
'''


def _apply(text: str, mut: _Mutant) -> str:
    """Return `text` with the mutant `mut` applied."""
    return text[: mut.start] + mut.repl + text[mut.end :]


def _key(mut: _Mutant) -> tuple[int, int, int, str, str]:
    """Return the order key the design gives a mutant."""
    return (mut.start, mut.end, OPS["OPERATORS"].index(mut.op), mut.variant, mut.repl)


def _docstrings(text: str) -> list[tuple[int, int]]:
    """Return the character span of each docstring of `text`."""
    owners = (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)
    starts = [0]
    for line in text.split("\n"):
        starts.append(starts[-1] + len(line) + 1)
    spans: list[tuple[int, int]] = []
    for node in ast.walk(ast.parse(text)):
        if isinstance(node, owners) and ast.get_docstring(node) is not None:
            first = node.body[0]
            end_line, end_col = first.end_lineno or 0, first.end_col_offset or 0
            spans.append(
                (
                    starts[first.lineno - 1] + first.col_offset,
                    starts[end_line - 1] + end_col,
                )
            )
    return spans


def _banned(source: str) -> list[str]:
    """Return each banned import and each call of `open` in `source`, in order."""
    found: list[str] = []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            found += [alias.name for alias in node.names]
        elif isinstance(node, ast.ImportFrom):
            found.append(node.module or "")
        elif (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id == "open"
        ):
            found.append("open")
    return [name for name in found if name.partition(".")[0] in _BANNED]


@pytest.mark.parametrize("name", sorted(CASES))
def test_each_operator_makes_its_edits(name: str) -> None:
    assert set(CASES) == set(OPS["OPERATORS"])
    text, variant, after = CASES[name]
    made = OPS["generate"](text, {name})
    assert (variant, after) in {(m.variant, _apply(text, m)) for m in made}
    assert {m.op for m in made} == {name}


def test_the_list_is_sorted_and_one_span_holds_one_text() -> None:
    text = "def f(a, b):\n    if a < b:\n        raise E\n    return [a]\n"
    made = OPS["generate"](text)
    assert made == sorted(made, key=_key)
    spans = [(m.start, m.end, m.repl) for m in made]
    assert len(spans) == len(set(spans))
    assert all(m.line == text.count("\n", 0, m.start) + 1 for m in made)
    raised = text.index("raise E")
    assert [m.op for m in made if (m.start, m.repl) == (raised, "pass")] == ["raise"]
    alone = OPS["generate"](text, {"branch_pass"})
    assert [(m.start, m.repl) for m in alone] == [(raised, "pass")]


def test_two_calls_give_the_same_list() -> None:
    for text in (WIDE, _SCRIPT.read_text(encoding="utf-8")):
        first = OPS["generate"](text)
        assert first
        assert OPS["generate"](text) == first


def test_a_text_that_does_not_tokenize_is_refused() -> None:
    with pytest.raises(ValueError, match="does not parse"):
        OPS["generate"]("f(a,\n")


def test_module_class_and_multiline_nodes_are_mutated() -> None:
    text = (
        "X = 1\nclass C:\n    y = a < b\n"
        "def f():\n    return g(\n        a,\n        b,\n    )\n"
    )
    made = OPS["generate"](text)
    assert {m.line for m in made if m.op == "number"} == {1}
    assert {m.line for m in made if m.op == "cmp"} == {3}
    (ret,) = [m for m in made if m.op == "ret"]
    assert (ret.line, text.count("\n", 0, ret.end) + 1) == (5, 8)
    swapped = [_apply(text, m) for m in made if m.variant == "swap"]
    assert swapped == [text.replace("a,\n        b", "b,\n        a")]


def test_a_docstring_is_never_mutated() -> None:
    text = WIDE + 'def h():\n    """Doc."""\n    x = 1\n'
    docs = _docstrings(text)
    assert len(docs) == 4
    made = OPS["generate"](text)
    assert not [m for m in made if any(m.start < e and s < m.end for s, e in docs)]
    swaps = OPS["op_stmt_swap"](OPS["Src"](text))
    assert [e for e in swaps if any(e[2] < de and ds < e[3] for ds, de in docs)]


def test_the_default_set_leaves_the_off_operators_out() -> None:
    off = {"stmt_delete", "empty_value", "not_add", "stmt_swap"}
    assert off == OPS["OFF_BY_DEFAULT"]
    kept = tuple(name for name in OPS["OPERATORS"] if name not in off)
    assert kept == OPS["DEFAULT_OPERATORS"]
    default = {m.op for m in OPS["generate"](WIDE, OPS["DEFAULT_OPERATORS"])}
    assert not default & off
    assert off <= {m.op for m in OPS["generate"](WIDE)}


def test_the_corpus_reach_holds_its_floors() -> None:
    corpus = json.loads(_CORPUS.read_text(encoding="utf-8"))

    def reach(only: tuple[str, ...] | None) -> tuple[int, int]:
        pairs = survivors = 0
        for item in corpus:
            before = item["before"]
            made = OPS["generate"](before, only)
            if any(_apply(before, m) == item["after"] for m in made):
                pairs += 1
                survivors += item["survivor"]
        return pairs, survivors

    pairs, survivors = reach(None)
    assert pairs >= FLOOR_PAIRS
    assert survivors >= FLOOR_SURVIVORS
    pairs, survivors = reach(OPS["DEFAULT_OPERATORS"])
    assert pairs >= FLOOR_DEFAULT_PAIRS
    assert survivors >= FLOOR_DEFAULT_SURVIVORS


def test_the_corpus_file_is_unchanged() -> None:
    assert hashlib.sha256(_CORPUS.read_bytes()).hexdigest() == _SHA256


def test_operators_takes_no_process_or_file_module() -> None:
    assert _banned(_SCRIPT.read_text(encoding="utf-8")) == []
    planted = "import os.path\nfrom mflib import layout\nimport re\nopen('x')\n"
    assert _banned(planted) == ["os.path", "mflib", "open"]
