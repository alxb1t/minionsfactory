"""Make the mutants of a Python text by fixed rules on syntax forms and tokens.

Pure: no file, no process, no `mflib`; `mutate.py` loads it by its path.
Why: 0163-mutate design D4.
"""

import ast
import bisect
import io
import itertools
import re
import tokenize
from collections.abc import Callable, Collection, Iterator
from dataclasses import dataclass, field
from typing import cast

SKIP_TOK = {
    tokenize.NL,
    tokenize.NEWLINE,
    tokenize.COMMENT,
    tokenize.INDENT,
    tokenize.DEDENT,
    tokenize.ENDMARKER,
}

# The runner's operators first, in their order, then the rest.
OPERATORS = (
    "cmp", "bool", "not", "const", "raise", "ret", "call", "arith",
    "cmp_boundary", "not_add", "number", "operand_drop", "branch_pass", "if_test",
    "call_args", "default", "stmt_delete", "loopctl", "empty_value", "str_edit",
    "regex_pat", "regex_call", "slice_index", "unwrap", "sibling", "except",
    "stmt_swap",
)  # fmt: skip
OFF_BY_DEFAULT = frozenset({"stmt_delete", "empty_value", "not_add", "stmt_swap"})
DEFAULT_OPERATORS = tuple(name for name in OPERATORS if name not in OFF_BY_DEFAULT)

Located = ast.expr | ast.stmt | ast.keyword | ast.excepthandler
Tok = tuple[int, int, int, str]
Edit = tuple[str, str, int, int, str]


@dataclass(frozen=True)
class Mut:
    """A span of the text, its new text, the operator, its variant and its line."""

    op: str
    variant: str
    start: int
    end: int
    repl: str
    line: int


class Src:
    """A parsed text with its tokens, parents and docstrings, in character offsets."""

    def __init__(self, text: str) -> None:
        """Parse `text`; raise what `ast.parse` or `tokenize` raises."""
        self.text = text
        self.tree = ast.parse(text)
        self.lines = text.split("\n")
        self.line_start = [0]
        for line in self.lines:
            self.line_start.append(self.line_start[-1] + len(line) + 1)
        self.ascii = text.isascii()
        self.blines = [] if self.ascii else text.encode().split(b"\n")
        self.toks: list[Tok] = [
            (self.off(t.start), self.off(t.end), t.type, t.string)
            for t in tokenize.generate_tokens(io.StringIO(text).readline)
            if t.type not in SKIP_TOK
        ]
        self.tstarts = [t[0] for t in self.toks]
        self.parent: dict[ast.AST, ast.AST] = {}
        self.field: dict[ast.AST, list[object] | None] = {}
        for node in ast.walk(self.tree):
            for value in (v for _, v in ast.iter_fields(node)):
                if isinstance(value, list):
                    for item in value:
                        if isinstance(item, ast.AST):
                            self.parent[item] = node
                            self.field[item] = value
                elif isinstance(value, ast.AST):
                    self.parent[value] = node
                    self.field[value] = None
        self.doc_spans: set[tuple[int, int]] = {
            (self.s(node), self.e(node))
            for node in ast.walk(self.tree)
            if isinstance(node, ast.Expr)
            and isinstance(node.value, ast.Constant)
            and isinstance(node.value.value, str)
        }
        self.docstrings = [
            (self.s(node.body[0]), self.e(node.body[0]))
            for node in ast.walk(self.tree)
            if isinstance(
                node, ast.Module | ast.ClassDef | ast.FunctionDef | ast.AsyncFunctionDef
            )
            and ast.get_docstring(node, clean=False) is not None
        ]

    def off(self, rc: tuple[int, int]) -> int:
        """Return the offset of a token's row and column."""
        row, col = rc
        return self.line_start[row - 1] + col

    def char(self, lineno: int, col: int) -> int:
        """Return the offset of a node's line and byte column."""
        if self.ascii:
            return self.line_start[lineno - 1] + col
        return self.line_start[lineno - 1] + len(self.blines[lineno - 1][:col].decode())

    def s(self, node: Located) -> int:
        """Return the offset `node` starts at."""
        return self.char(node.lineno, node.col_offset)

    def e(self, node: Located) -> int:
        """Return the offset `node` ends at."""
        return self.char(cast(int, node.end_lineno), cast(int, node.end_col_offset))

    def tok_in(self, a: int, b: int) -> Iterator[Tok]:
        """Yield the tokens that start at `a` or after and end by `b`."""
        i = bisect.bisect_left(self.tstarts, a)
        while i < len(self.toks) and self.toks[i][1] <= b:
            yield self.toks[i]
            i += 1

    def find_words(self, a: int, b: int, words: list[str]) -> tuple[int, int] | None:
        """Return the span of the first run of tokens spelling `words` in `[a, b)`."""
        toks = list(self.tok_in(a, b))
        n = len(words)
        runs = (
            (toks[i][0], toks[i + n - 1][1])
            for i in range(len(toks) - n + 1)
            if all(toks[i + j][3] == words[j] for j in range(n))
        )
        return next(runs, None)

    def tok_at(self, pos: int) -> Tok | None:
        """Return the token that starts at `pos`, or `None`."""
        i = bisect.bisect_left(self.tstarts, pos)
        return self.toks[i] if i < len(self.toks) and self.toks[i][0] == pos else None

    def line_of(self, pos: int) -> int:
        """Return the line, from 1, that the offset `pos` stands on."""
        return bisect.bisect_right(self.line_start, pos)

    def in_docstring(self, start: int, end: int) -> bool:
        """Return whether the span `[start, end)` overlaps a docstring."""
        return any(start < de and ds < end for ds, de in self.docstrings)


Rule = Callable[[Src], Iterator[Edit]]
REGISTRY: list[tuple[str, Rule]] = []


def op(name: str) -> Callable[[Rule], Rule]:
    """Return a decorator that registers a rule under the operator `name`."""

    def deco(fn: Rule) -> Rule:
        REGISTRY.append((name, fn))
        return fn

    return deco


def M(name: str, variant: str, s: int, e: int, r: str) -> Edit:
    """Return the edit of operator `name` and `variant` that puts `r` over `[s, e)`."""
    return name, variant, s, e, r


CMP_SWAP = {
    "==": "!=", "!=": "==", "<": ">=", "<=": ">", ">": "<=", ">=": "<",
    "in": "not in", "not in": "in", "is": "is not", "is not": "is",
}  # fmt: skip
CMP_WORDS: dict[type[ast.cmpop], list[str]] = {
    ast.Eq: ["=="], ast.NotEq: ["!="], ast.Lt: ["<"], ast.LtE: ["<="], ast.Gt: [">"],
    ast.GtE: [">="], ast.In: ["in"], ast.NotIn: ["not", "in"], ast.Is: ["is"],
    ast.IsNot: ["is", "not"],
}  # fmt: skip


def cmp_spans(src: Src, node: ast.Compare) -> Iterator[tuple[tuple[int, int], str]]:
    """Yield the span and the words of each operator of a comparison."""
    operands = [node.left, *node.comparators]
    for i, o in enumerate(node.ops):
        words = CMP_WORDS[type(o)]
        found = src.find_words(src.e(operands[i]), src.s(operands[i + 1]), words)
        if found:
            yield found, " ".join(words)


@op("cmp")
def op_cmp(src: Src) -> Iterator[Edit]:
    """Yield each comparison operator swapped for its negation."""
    for node in ast.walk(src.tree):
        if isinstance(node, ast.Compare):
            for (s, e), word in cmp_spans(src, node):
                yield M("cmp", word, s, e, CMP_SWAP[word])


@op("cmp_boundary")
def op_cmp_boundary(src: Src) -> Iterator[Edit]:
    """Yield each order comparison moved across its boundary."""
    table = {"<": ["<=", ">"], "<=": ["<", ">="], ">": [">=", "<"], ">=": [">", "<="]}
    for node in ast.walk(src.tree):
        if isinstance(node, ast.Compare):
            for (s, e), word in cmp_spans(src, node):
                for new in table.get(word, []):
                    yield M("cmp_boundary", word + new, s, e, new)


@op("bool")
def op_bool(src: Src) -> Iterator[Edit]:
    """Yield each `and` swapped for `or`, and each `or` for `and`."""
    swap = {"and": "or", "or": "and"}
    for node in ast.walk(src.tree):
        if isinstance(node, ast.BoolOp):
            word = "and" if isinstance(node.op, ast.And) else "or"
            for a, b in itertools.pairwise(node.values):
                found = src.find_words(src.e(a), src.s(b), [word])
                if found:
                    yield M("bool", word, *found, swap[word])


@op("not")
def op_not(src: Src) -> Iterator[Edit]:
    """Yield each `not` taken out."""
    for node in ast.walk(src.tree):
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
            s = src.s(node)
            tok = src.tok_at(s)
            if tok and tok[3] == "not":
                nxt = bisect.bisect_right(src.tstarts, s)
                end = src.toks[nxt][0] if nxt < len(src.toks) else tok[1]
                yield M("not", "remove", s, end, "")


PAREN_NEEDED = (
    ast.BoolOp,
    ast.IfExp,
    ast.Lambda,
    ast.NamedExpr,
    ast.Yield,
    ast.YieldFrom,
    ast.Starred,
)


@op("not_add")
def op_not_add(src: Src) -> Iterator[Edit]:
    """Yield each test, operand and comprehension condition given a `not`."""
    tests: list[tuple[ast.expr, str]] = []
    for node in ast.walk(src.tree):
        if isinstance(node, ast.If | ast.While | ast.IfExp | ast.Assert):
            tests.append((node.test, "test"))
        elif isinstance(node, ast.BoolOp):
            tests += [(v, "operand") for v in node.values]
        elif isinstance(node, ast.comprehension):
            tests += [(v, "compif") for v in node.ifs]
    for t, kind in tests:
        if isinstance(t, ast.UnaryOp) and isinstance(t.op, ast.Not):
            continue
        s, e = src.s(t), src.e(t)
        if isinstance(t, PAREN_NEEDED):
            yield M("not_add", kind, s, e, "not (" + src.text[s:e] + ")")
        else:
            yield M("not_add", kind, s, s, "not ")


@op("const")
def op_const(src: Src) -> Iterator[Edit]:
    """Yield each boolean flipped and each integer plus one."""
    for node in ast.walk(src.tree):
        if isinstance(node, ast.Constant):
            s, e = src.s(node), src.e(node)
            if node.value is True:
                yield M("const", "bool", s, e, "False")
            elif node.value is False:
                yield M("const", "bool", s, e, "True")
            elif type(node.value) is int:
                yield M("const", "plus1", s, e, "(" + src.text[s:e] + " + 1)")


def is_text(n: ast.expr) -> bool:
    """Return whether `n` is a string, bytes or f-string literal."""
    return isinstance(n, ast.JoinedStr) or (
        isinstance(n, ast.Constant) and isinstance(n.value, str | bytes)
    )


@op("arith")
def op_arith(src: Src) -> Iterator[Edit]:
    """Yield each `+`, `-`, `*` and `//` of numbers swapped for its partner."""
    swap = {"+": "-", "-": "+", "*": "//", "//": "*"}
    sym: dict[type[ast.operator], str] = {
        ast.Add: "+",
        ast.Sub: "-",
        ast.Mult: "*",
        ast.FloorDiv: "//",
    }
    for node in ast.walk(src.tree):
        if isinstance(node, ast.BinOp) and type(node.op) in sym:
            if any(is_text(x) for x in (node.left, node.right)):
                continue
            word = sym[type(node.op)]
            found = src.find_words(src.e(node.left), src.s(node.right), [word])
            if found:
                yield M("arith", word, *found, swap[word])


@op("raise")
def op_raise(src: Src) -> Iterator[Edit]:
    """Yield each `raise` replaced by `pass`."""
    for node in ast.walk(src.tree):
        if isinstance(node, ast.Raise):
            yield M("raise", "pass", src.s(node), src.e(node), "pass")


@op("ret")
def op_ret(src: Src) -> Iterator[Edit]:
    """Yield each `return` of a value made `return None`."""
    for node in ast.walk(src.tree):
        if isinstance(node, ast.Return) and node.value is not None:
            if isinstance(node.value, ast.Constant) and node.value.value is None:
                continue
            yield M("ret", "none", src.s(node), src.e(node), "return None")


@op("call")
def op_call(src: Src) -> Iterator[Edit]:
    """Yield each call statement replaced by `pass`."""
    for node in ast.walk(src.tree):
        if isinstance(node, ast.Expr) and isinstance(node.value, ast.Call):
            yield M("call", "pass", src.s(node), src.e(node), "pass")


@op("number")
def op_number(src: Src) -> Iterator[Edit]:
    """Yield each number moved by one, and each float made zero."""
    for node in ast.walk(src.tree):
        if not isinstance(node, ast.Constant) or isinstance(node.value, bool):
            continue
        value = node.value
        if not isinstance(value, int | float):
            continue
        par = src.parent.get(node)
        sign = 1
        target: ast.expr = node
        if isinstance(par, ast.UnaryOp) and isinstance(par.op, ast.USub):
            sign, target = -1, par
        s, e = src.s(target), src.e(target)
        raw = src.text[src.s(node) : src.e(node)]
        if isinstance(value, int):
            if not raw.isdigit():
                continue
            v = sign * value
            yield M("number", "int+1", s, e, str(v + 1))
            yield M("number", "int-1", s, e, str(v - 1))
        else:
            f = sign * value
            yield M("number", "float+1", s, e, repr(f + 1))
            if f != 0.0:
                yield M("number", "float0", s, e, "0.0")


@op("operand_drop")
def op_operand_drop(src: Src) -> Iterator[Edit]:
    """Yield each operand of `and`, `or`, `+`, `-`, `|` and each `if` filter dropped."""
    syms: dict[type[ast.operator], str] = {ast.Add: "+", ast.Sub: "-", ast.BitOr: "|"}
    for node in ast.walk(src.tree):
        if not isinstance(node, ast.BoolOp):
            continue
        vs = node.values
        for i, v in enumerate(vs):
            if i < len(vs) - 1:
                gap = src.text[src.e(v) : src.s(vs[i + 1])]
                if re.fullmatch(r"\s*(and|or)\s*", gap):
                    yield M("operand_drop", "operand", src.s(v), src.s(vs[i + 1]), "")
            else:
                gap = src.text[src.e(vs[i - 1]) : src.s(v)]
                if re.fullmatch(r"\s*(and|or)\s*", gap):
                    yield M("operand_drop", "operand", src.e(vs[i - 1]), src.e(v), "")
    for node in ast.walk(src.tree):
        if isinstance(node, ast.comprehension):
            for cond in node.ifs:
                s0 = src.s(cond)
                toks = [t for t in src.tok_in(src.e(node.iter), s0) if t[3] == "if"]
                if toks:
                    yield M("operand_drop", "compif", toks[-1][0], src.e(cond), "")
        elif isinstance(node, ast.BinOp) and type(node.op) in syms:
            sym = syms[type(node.op)]
            gap = src.text[src.e(node.left) : src.s(node.right)]
            if re.fullmatch(r"\s*" + re.escape(sym) + r"\s*", gap):
                left, right = src.e(node.left), src.e(node.right)
                yield M("operand_drop", "binop_right", left, right, "")
                left, right = src.s(node.left), src.s(node.right)
                yield M("operand_drop", "binop_left", left, right, "")


@op("branch_pass")
def op_branch_pass(src: Src) -> Iterator[Edit]:
    """Yield each body and `else` of an `if` replaced by `pass`."""
    for node in ast.walk(src.tree):
        if not isinstance(node, ast.If):
            continue
        for kind, body in (("body", node.body), ("else", node.orelse)):
            if not body:
                continue
            if kind == "else":
                first = src.tok_at(src.s(body[0]))
                if (
                    len(body) == 1
                    and isinstance(body[0], ast.If)
                    and first
                    and first[3] == "elif"
                ):
                    continue
            if len(body) == 1 and isinstance(body[0], ast.Pass):
                continue
            yield M("branch_pass", kind, src.s(body[0]), src.e(body[-1]), "pass")


@op("if_test")
def op_if_test(src: Src) -> Iterator[Edit]:
    """Yield each test of an `if`, `while` and conditional made `True` and `False`."""
    for node in ast.walk(src.tree):
        if isinstance(node, ast.If | ast.While | ast.IfExp):
            t = node.test
            for new in ("True", "False"):
                if isinstance(t, ast.Constant) and t.value is (new == "True"):
                    continue
                yield M("if_test", new, src.s(t), src.e(t), new)


def call_elems(call: ast.Call) -> list[ast.expr | ast.keyword]:
    """Return the arguments and keywords of a call, in the order they stand."""
    elems: list[ast.expr | ast.keyword] = [*call.args, *call.keywords]
    return sorted(elems, key=lambda n: (n.lineno, n.col_offset))


def elem_span(src: Src, n: ast.expr | ast.keyword) -> tuple[int, int]:
    """Return the span of an argument, or of a keyword with its value."""
    if isinstance(n, ast.keyword):
        return src.s(n), src.e(n.value)
    return src.s(n), src.e(n)


def drop_elem(src: Src, call: ast.Call, n: ast.expr | ast.keyword) -> tuple[int, int]:
    """Return the span that drops the argument `n` and one comma beside it."""
    elems = call_elems(call)
    i = elems.index(n)
    s, e = elem_span(src, n)
    if i < len(elems) - 1:
        return s, elem_span(src, elems[i + 1])[0]
    if i > 0:
        pe = elem_span(src, elems[i - 1])[1]
        commas = [t for t in src.tok_in(pe, s) if t[3] == ","]
        if commas:
            return commas[-1][0], e
    return s, e


@op("call_args")
def op_call_args(src: Src) -> Iterator[Edit]:
    """Yield each keyword argument dropped and each pair of arguments swapped."""
    for node in ast.walk(src.tree):
        if not isinstance(node, ast.Call):
            continue
        for k in node.keywords:
            if k.arg is not None:
                s, e = drop_elem(src, node, k)
                yield M("call_args", "kwarg_drop", s, e, "")
        for a, b in itertools.pairwise(node.args):
            if isinstance(a, ast.Starred) or isinstance(b, ast.Starred):
                continue
            gap = src.text[src.e(a) : src.s(b)]
            if not re.fullmatch(r"\s*,\s*", gap):
                continue
            ta, tb = src.text[src.s(a) : src.e(a)], src.text[src.s(b) : src.e(b)]
            if ta == tb:
                continue
            yield M("call_args", "swap", src.s(a), src.e(b), tb + gap + ta)


@op("default")
def op_default(src: Src) -> Iterator[Edit]:
    """Yield each default of a parameter made `None`, or `0` where it is `None`."""
    for node in ast.walk(src.tree):
        if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef | ast.Lambda):
            a = node.args
            for d in [*a.defaults, *[x for x in a.kw_defaults if x is not None]]:
                is_none = isinstance(d, ast.Constant) and d.value is None
                new = "0" if is_none else "None"
                yield M(
                    "default", "zero" if is_none else "none", src.s(d), src.e(d), new
                )


def own_line(src: Src, node: ast.stmt) -> bool:
    """Return whether a statement has its lines to itself, save a comment."""
    s, e = src.s(node), src.e(node)
    ls = src.line_start[node.lineno - 1]
    if src.text[ls:s].strip():
        return False
    le = src.line_start[cast(int, node.end_lineno)] - 1
    rest = src.text[e:le].strip()
    return rest == "" or rest.startswith("#")


@op("stmt_delete")
def op_stmt_delete(src: Src) -> Iterator[Edit]:
    """Yield each simple statement replaced by `pass`, and removed with its lines."""
    pass_types = (
        ast.Assign,
        ast.AugAssign,
        ast.AnnAssign,
        ast.Return,
        ast.Delete,
        ast.Assert,
    )
    for node in ast.walk(src.tree):
        if isinstance(node, ast.AnnAssign) and node.value is None:
            continue
        if isinstance(node, ast.Return) and node.value is None:
            continue
        if not isinstance(node, (*pass_types, ast.Raise, ast.Expr)):
            continue
        if isinstance(node, ast.Expr) and not isinstance(node.value, ast.Call):
            continue
        if isinstance(node, pass_types):
            yield M("stmt_delete", "pass", src.s(node), src.e(node), "pass")
        body = src.field.get(node)
        if body is not None and len(body) > 1 and own_line(src, node):
            a = src.line_start[node.lineno - 1]
            b = src.line_start[cast(int, node.end_lineno)]
            yield M("stmt_delete", "remove", a, b, "")


@op("loopctl")
def op_loopctl(src: Src) -> Iterator[Edit]:
    """Yield each `continue` swapped for `break`, and each `break` for `continue`."""
    for node in ast.walk(src.tree):
        if isinstance(node, ast.Continue):
            yield M("loopctl", "continue", src.s(node), src.e(node), "break")
        elif isinstance(node, ast.Break):
            yield M("loopctl", "break", src.s(node), src.e(node), "continue")


@op("empty_value")
def op_empty_value(src: Src) -> Iterator[Edit]:
    """Yield each returned and assigned value made empty of its kind, and `None`."""
    for node in ast.walk(src.tree):
        if not isinstance(node, ast.Return | ast.Assign | ast.AnnAssign):
            continue
        v = node.value
        if v is None:
            continue
        s, e = src.s(v), src.e(v)
        kind = None
        if isinstance(v, ast.JoinedStr) or (
            isinstance(v, ast.Constant) and isinstance(v.value, str)
        ):
            kind = '""'
        elif isinstance(v, ast.Constant) and isinstance(v.value, bytes):
            kind = 'b""'
        elif isinstance(v, ast.Constant) and type(v.value) in (int, float):
            kind = "0"
        elif isinstance(v, ast.List | ast.ListComp):
            kind = "[]"
        elif isinstance(v, ast.Dict | ast.DictComp):
            kind = "{}"
        elif isinstance(v, ast.Tuple):
            kind = "()"
        elif isinstance(v, ast.Set | ast.SetComp):
            kind = "set()"
        text = src.text[s:e]
        if kind and kind != text:
            yield M("empty_value", "kind", s, e, kind)
        if not (isinstance(v, ast.Constant) and v.value is None):
            yield M("empty_value", "none", s, e, "None")


UNIT = re.compile(r"\\(?:x..|N\{[^}]*\}|u....|U........|.)|\{\{|\}\}|.", re.S)
RAW_UNIT = re.compile(r"\{\{|\}\}|.", re.S)


def str_variants(body: str, raw: bool) -> list[tuple[str, str]]:
    """Return the variant and new body of each edit of a string's body."""
    units = (RAW_UNIT if raw else UNIT).findall(body)
    out: list[tuple[str, str]] = []
    if not units:
        return out
    out.append(("empty", ""))
    if len(units) > 1:
        out.append(("first", "".join(units[1:])))
        out.append(("last", "".join(units[:-1])))
    flipped = "".join(u.swapcase() if len(u) == 1 else u for u in units)
    if flipped != body:
        out.append(("case", flipped))
    return out


STRING_HEAD = re.compile(r"([A-Za-z]*)('''|\"\"\"|'|\")")


def string_head(string: str) -> tuple[str, str]:
    """Return the prefix, in lower case, and the quote a string token opens with."""
    m = STRING_HEAD.match(string)
    return (m.group(1).lower(), m.group(2)) if m else ("", "")


def string_tokens(src: Src) -> Iterator[tuple[int, int, str, int, int]]:
    """Yield the span, prefix and body span of each plain string and f-string part."""
    for s, e, typ, string in src.toks:
        if typ == tokenize.STRING:
            if (s, e) in src.doc_spans:
                continue
            prefix, q = string_head(string)
            if "b" in prefix or "f" in prefix:
                continue
            yield s, e, prefix, s + len(prefix) + len(q), e - len(q)
        elif typ == tokenize.FSTRING_MIDDLE:
            if "{" in string or "}" in string or src.text[s:e] != string:
                continue
            yield s, e, "", s, e


@op("str_edit")
def op_str_edit(src: Src) -> Iterator[Edit]:
    """Yield each string's body made empty, cut at an end, and case-flipped."""
    for _, _, prefix, bs, be in string_tokens(src):
        body = src.text[bs:be]
        for name, new in str_variants(body, "r" in prefix):
            # why: a trailing lone backslash escapes the closing quote
            if (len(new) - len(new.rstrip("\\"))) % 2:
                continue
            yield M("str_edit", name, bs, be, new)


REFUNCS = {
    "compile",
    "match",
    "search",
    "fullmatch",
    "sub",
    "subn",
    "findall",
    "finditer",
    "split",
}
RE_SWAP = {
    "match": ["search", "fullmatch"],
    "search": ["match", "fullmatch"],
    "fullmatch": ["match", "search"],
}


def regex_literals(src: Src) -> Iterator[tuple[int, int]]:
    """Yield the span of each string literal that is a `re` pattern."""
    mod_consts: dict[str, ast.Constant] = {}
    for node in src.tree.body:
        if (
            isinstance(node, ast.Assign)
            and len(node.targets) == 1
            and isinstance(node.targets[0], ast.Name)
            and isinstance(node.value, ast.Constant)
            and isinstance(node.value.value, str)
        ):
            mod_consts[node.targets[0].id] = node.value
    seen: set[tuple[int, int]] = set()
    for node in ast.walk(src.tree):
        if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)):
            continue
        if not (isinstance(node.func.value, ast.Name) and node.func.value.id == "re"):
            continue
        if node.func.attr not in REFUNCS or not node.args:
            continue
        a = node.args[0]
        if isinstance(a, ast.Name) and a.id in mod_consts:
            a = mod_consts[a.id]
        if isinstance(a, ast.Constant) and isinstance(a.value, str):
            span = (src.s(a), src.e(a))
            if span not in seen:
                seen.add(span)
                yield span


GROUP_PREFIX = re.compile(r"\?(?:P<[^>]*>|P=\w+|[:=!]|<[=!]|#[^)]*)?")
BRACES = re.compile(r"\{(\d*)(,?)(\d*)\}")


@dataclass
class Group:
    """The branch starts, the bars and the end of one group of a pattern."""

    starts: list[int]
    bars: list[int] = field(default_factory=list)
    end: int = 0


def regex_edits(body: str) -> Iterator[tuple[str, int, int, str]]:
    """Yield the variant, span and new text of each edit of a raw pattern body."""
    n = len(body)
    i = 0
    in_class = False
    groups: list[Group] = []
    cur = Group([0])
    stack: list[Group] = []
    prev = ""
    while i < n:
        c = body[i]
        if c == "\\" and i + 1 < n:
            two = body[i : i + 2]
            if two in ("\\Z", "\\A", "\\b"):
                yield ("anchor", i, i + 2, "")
            i += 2
            prev = "esc"
            continue
        if in_class:
            if c == "]":
                in_class = False
            i += 1
            prev = "c"
            continue
        if c == "[":
            in_class = True
            i += 1
            if i < n and body[i] == "^":
                i += 1
            if i < n and body[i] == "]":
                i += 1
            prev = "c"
            continue
        if c == "(":
            stack.append(cur)
            m = GROUP_PREFIX.match(body, i + 1)
            start = m.end() if m else i + 1
            cur = Group([start])
            i = start
            prev = "("
            continue
        if c == ")":
            cur.end = i
            groups.append(cur)
            cur = stack.pop() if stack else Group([0])
            i += 1
            prev = ")"
            continue
        if c == "|":
            cur.bars.append(i)
            cur.starts.append(i + 1)
            i += 1
            prev = "|"
            continue
        if c in "^$":
            yield ("anchor", i, i + 1, "")
        elif c == "*":
            yield ("quant", i, i + 1, "+")
        elif c == "+":
            yield ("quant", i, i + 1, "*")
        elif c == "{" and (mm := BRACES.match(body, i)):
            lo, comma, hi = mm.groups()
            j = mm.end()
            yield ("quant", i, j, "+")
            yield ("quant", i, j, "*")
            if lo:
                for d in (-1, 1):
                    if int(lo) + d >= 0:
                        yield ("quant", i + 1, i + 1 + len(lo), str(int(lo) + d))
            if hi:
                hs = i + 1 + len(lo) + len(comma)
                for d in (-1, 1):
                    yield ("quant", hs, hs + len(hi), str(int(hi) + d))
            i = j
            prev = "}"
            continue
        elif c == "?" and prev not in ("(", "|", ""):
            yield ("quant", i, i + 1, "")
        i += 1
        prev = c
    cur.end = n
    groups.append(cur)
    for g in groups:
        if not g.bars:
            continue
        for k, b0 in enumerate(g.starts):
            if k < len(g.bars):
                yield ("alt", b0, g.bars[k] + 1, "")
            else:
                yield ("alt", g.bars[k - 1], g.end, "")


def is_flags(n: ast.expr) -> bool:
    """Return whether `n` is a `re` flag or an `|` of them."""
    if isinstance(n, ast.BinOp) and isinstance(n.op, ast.BitOr):
        return is_flags(n.left) and is_flags(n.right)
    return (
        isinstance(n, ast.Attribute)
        and isinstance(n.value, ast.Name)
        and n.value.id == "re"
        and n.attr.isupper()
    )


def flag_exprs(call: ast.Call) -> Iterator[tuple[ast.expr, ast.keyword | None]]:
    """Yield each flags argument of a `re` call, with its keyword or `None`."""
    for a in call.args[1:]:
        if is_flags(a):
            yield a, None
    for k in call.keywords:
        if k.arg is not None and is_flags(k.value):
            yield k.value, k


def or_leaves(n: ast.expr) -> list[ast.expr]:
    """Return the operands of a chain of `|`, left to right."""
    if isinstance(n, ast.BinOp) and isinstance(n.op, ast.BitOr):
        return or_leaves(n.left) + or_leaves(n.right)
    return [n]


@op("regex_pat")
def op_regex_pat(src: Src) -> Iterator[Edit]:
    """Yield each edit of the anchors, quantifiers and branches of a pattern."""
    for s, e in regex_literals(src):
        toks = [
            t for t in src.toks if t[0] == s and t[1] == e and t[2] == tokenize.STRING
        ]
        if not toks:
            continue
        prefix, q = string_head(toks[0][3])
        bs, be = s + len(prefix) + len(q), e - len(q)
        body = src.text[bs:be]
        if "r" not in prefix and "\\" in body:
            continue
        for var, i, j, r in regex_edits(body):
            yield M("regex_pat", var, bs + i, bs + j, r)


@op("regex_call")
def op_regex_call(src: Src) -> Iterator[Edit]:
    """Yield each `re` function swapped, and each flag added or dropped."""
    for node in ast.walk(src.tree):
        if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Attribute):
            continue
        fn = node.func
        if fn.attr in RE_SWAP:
            e = src.e(fn)
            for new in RE_SWAP[fn.attr]:
                yield M("regex_call", "func", e - len(fn.attr), e, new)
        if not (
            isinstance(fn.value, ast.Name)
            and fn.value.id == "re"
            and fn.attr in REFUNCS
            and node.args
        ):
            continue
        flags = list(flag_exprs(node))
        if not flags:
            e = elem_span(src, call_elems(node)[-1])[1]
            yield M("regex_call", "flag_add", e, e, ", flags=re.IGNORECASE")
        for fexpr, kw in flags:
            leaves = or_leaves(fexpr)
            if len(leaves) > 1:
                for i, leaf in enumerate(leaves):
                    if i < len(leaves) - 1:
                        s, e = src.s(leaf), src.s(leaves[i + 1])
                    else:
                        s, e = src.e(leaves[i - 1]), src.e(leaf)
                    yield M("regex_call", "flag_drop", s, e, "")
            else:
                target = kw if kw is not None else fexpr
                s, e = drop_elem(src, node, target)
                yield M("regex_call", "flag_drop", s, e, "")


def signed(n: ast.expr | None) -> int | None:
    """Return the value of an integer literal, signed, or `None` for any other node."""
    if isinstance(n, ast.Constant) and type(n.value) is int:
        return n.value
    if (
        isinstance(n, ast.UnaryOp)
        and isinstance(n.op, ast.USub)
        and isinstance(n.operand, ast.Constant)
        and type(n.operand.value) is int
    ):
        return -n.operand.value
    return None


@op("slice_index")
def op_slice_index(src: Src) -> Iterator[Edit]:
    """Yield each index `0` and `-1` swapped, and each slice bound dropped and moved."""
    for node in ast.walk(src.tree):
        if not isinstance(node, ast.Subscript):
            continue
        sl = node.slice
        v = signed(sl)
        if v == 0:
            yield M("slice_index", "0to-1", src.s(sl), src.e(sl), "-1")
        elif v == -1:
            yield M("slice_index", "-1to0", src.s(sl), src.e(sl), "0")
        if not isinstance(sl, ast.Slice):
            continue
        for b in (sl.lower, sl.upper):
            if b is None:
                continue
            s, e = src.s(b), src.e(b)
            yield M("slice_index", "bound_drop", s, e, "")
            if signed(b) is None:
                text = src.text[s:e]
                if isinstance(b, (*PAREN_NEEDED, ast.Compare)):
                    text = "(" + text + ")"
                yield M("slice_index", "bound+1", s, e, text + " + 1")
                yield M("slice_index", "bound-1", s, e, text + " - 1")


@op("unwrap")
def op_unwrap(src: Src) -> Iterator[Edit]:
    """Yield each call of one argument, and each method call of none, unwrapped."""
    for node in ast.walk(src.tree):
        if not isinstance(node, ast.Call):
            continue
        f = node.func
        one = (
            len(node.args) == 1
            and not node.keywords
            and not isinstance(node.args[0], ast.Starred)
        )
        if isinstance(f, ast.Name) and f.id in ("reversed", "sorted") and node.args:
            a = node.args[0]
            if not isinstance(a, ast.Starred):
                inner = src.text[src.s(a) : src.e(a)]
                yield M("unwrap", f.id, src.s(node), src.e(node), inner)
        elif one:
            a = node.args[0]
            inner = src.text[src.s(a) : src.e(a)]
            yield M("unwrap", "call1", src.s(node), src.e(node), inner)
        if isinstance(f, ast.Attribute) and not node.args and not node.keywords:
            inner = src.text[src.s(f.value) : src.e(f.value)]
            yield M("unwrap", "method0", src.s(node), src.e(node), inner)


NAME_SIBLING = {"any": "all", "all": "any", "min": "max", "max": "min"}
ATTR_SIBLING = {
    "startswith": ["endswith"], "endswith": ["startswith"], "is_file": ["exists"],
    "exists": ["is_file"], "is_dir": ["exists"], "strip": ["lstrip", "rstrip"],
    "lstrip": ["strip"], "rstrip": ["strip"],
}  # fmt: skip


@op("sibling")
def op_sibling(src: Src) -> Iterator[Edit]:
    """Yield each call of a function or method swapped for its sibling."""
    for node in ast.walk(src.tree):
        if not isinstance(node, ast.Call):
            continue
        f = node.func
        if isinstance(f, ast.Name) and f.id in NAME_SIBLING:
            yield M("sibling", f.id, src.s(f), src.e(f), NAME_SIBLING[f.id])
        elif isinstance(f, ast.Attribute) and f.attr in ATTR_SIBLING:
            e = src.e(f)
            for new in ATTR_SIBLING[f.attr]:
                yield M("sibling", f.attr, e - len(f.attr), e, new)


@op("except")
def op_except(src: Src) -> Iterator[Edit]:
    """Yield each handler's type widened, and its body made a bare `raise`."""
    for node in ast.walk(src.tree):
        if not isinstance(node, ast.ExceptHandler):
            continue
        if node.type is not None:
            t = src.text[src.s(node.type) : src.e(node.type)]
            new = "BaseException" if t == "Exception" else "Exception"
            yield M("except", "widen", src.s(node.type), src.e(node.type), new)
        b = node.body
        if not (len(b) == 1 and isinstance(b[0], ast.Raise)):
            yield M("except", "raise", src.s(b[0]), src.e(b[-1]), "raise")


@op("stmt_swap")
def op_stmt_swap(src: Src) -> Iterator[Edit]:
    """Yield each pair of simple statements on lines of their own swapped."""
    simple = (
        ast.Assign,
        ast.AugAssign,
        ast.AnnAssign,
        ast.Return,
        ast.Expr,
        ast.Delete,
        ast.Assert,
        ast.Raise,
        ast.Pass,
        ast.Import,
        ast.ImportFrom,
    )
    for node in ast.walk(src.tree):
        for name in ("body", "orelse", "finalbody"):
            stmts = getattr(node, name, None)
            if not isinstance(stmts, list):
                continue
            for a, b in itertools.pairwise(stmts):
                if not (isinstance(a, simple) and isinstance(b, simple)):
                    continue
                if cast(int, a.end_lineno) >= b.lineno:
                    continue
                sa, ea, sb, eb = src.s(a), src.e(a), src.s(b), src.e(b)
                ta, tb = src.text[sa:ea], src.text[sb:eb]
                if ta == tb:
                    continue
                yield M("stmt_swap", "adjacent", sa, eb, tb + src.text[ea:sb] + ta)


def generate(text: str, only: Collection[str] | None = None) -> list[Mut]:
    """Return the sorted mutants of `text` by the operators `only` names, else by all.

    Raise `ValueError` for a text that `ast.parse` or `tokenize` rejects.
    """
    try:
        src = Src(text)
    except (SyntaxError, ValueError, tokenize.TokenError) as error:
        raise ValueError(f"the text does not parse: {error}") from error
    place = {name: i for i, name in enumerate(OPERATORS)}
    found = sorted(
        (start, end, place[name], variant, repl, name)
        for registered, rule in REGISTRY
        if only is None or registered in only
        for name, variant, start, end, repl in rule(src)
        if repl != text[start:end] and not src.in_docstring(start, end)
    )
    seen: set[tuple[int, int, str]] = set()
    out: list[Mut] = []
    for start, end, _, variant, repl, name in found:
        if (start, end, repl) in seen:
            continue
        seen.add((start, end, repl))
        out.append(Mut(name, variant, start, end, repl, src.line_of(start)))
    return out
