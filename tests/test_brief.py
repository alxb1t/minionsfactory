"""The brief's readers pinned by literal, each at the name its home or script gives it.

Why: 0183-brief design D10.
"""

import ast
import importlib.util
import json
import runpy
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest
from mflib import brief as schema
from mflib import line, modelsfile

_REPO = Path(__file__).resolve().parent.parent
_SKILLS = _REPO / "skills"
_BRIEF = _SKILLS / "mf-plan" / "scripts" / "brief_check.py"
_CUT = _SKILLS / "mf-cut-change" / "scripts" / "cut_context.py"
_CONDUCT = _SKILLS / "mf-ship" / "scripts" / "conduct.py"
_STATIONS = "build a b · converge a b · release a b · cut a b"
_TABLE = "## Dependencies\n\n| item | package | constraint | why |\n|---|---|---|---|\n"
_MODELS = (
    "   - models: build m1 high · converge m2 high · release m3 low"
    " · cut m4 high · conformance codex/m5 high · shadow"
)
_FULL = f"""\
# Brief · a minor · hard · 2026-12-01

At 74122e26, 2026-12-01.

## Facts
- the reader (`skills/x.py:12-14` at `74122e26`)

## Decisions
| # | decision | because |
|---|---|---|
| Q1 | a check | P11 |

## Dependencies

| item | package | constraint | why |
|---|---|---|---|
| a-b | left-pad | >=1.3 | a pad |

## Phases

```
1  pins · moderate
2  the module · hard
```

## For the cut
1. **`a-b`** · `minor` · after: none · debt: [0181·S7] · decide: recommended
{_MODELS}
   - **Acceptance:** a check; Verify: `ls` exits `0`.

## Not in this

- row 7b
"""


def _load(path: Path, name: str) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


brief_check = _load(_BRIEF, "brief_check")
cut_context = _load(_CUT, "cut_context")
conduct = runpy.run_path(str(_CONDUCT))


def _write(tmp_path: Path, text: str) -> Path:
    brief = tmp_path / "brief.md"
    brief.write_text(text)
    return brief


def _models(text: str) -> list[str]:
    return schema.models("1", text)


def test_the_outputs_of_each_mode_hold(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    brief = str(_write(tmp_path, _FULL))

    assert brief_check.main(["--sections", brief]) == 0
    assert (
        capsys.readouterr().out
        == json.dumps(
            {
                "# Brief · a minor · hard · 2026-12-01": [
                    "",
                    "At 74122e26, 2026-12-01.",
                    "",
                ],
                "## Facts": ["- the reader (`skills/x.py:12-14` at `74122e26`)", ""],
                "## Decisions": [
                    "| # | decision | because |",
                    "|---|---|---|",
                    "| Q1 | a check | P11 |",
                    "",
                ],
                "## Dependencies": [
                    "",
                    "| item | package | constraint | why |",
                    "|---|---|---|---|",
                    "| a-b | left-pad | >=1.3 | a pad |",
                    "",
                ],
                "## Phases": [
                    "",
                    "```",
                    "1  pins · moderate",
                    "2  the module · hard",
                    "```",
                    "",
                ],
                "## For the cut": [
                    "1. **`a-b`** · `minor` · after: none · debt: [0181·S7]"
                    " · decide: recommended",
                    "   - models: build m1 high · converge m2 high · release m3 low"
                    " · cut m4 high · conformance codex/m5 high · shadow",
                    "   - **Acceptance:** a check; Verify: `ls` exits `0`.",
                    "",
                ],
                "## Not in this": ["", "- row 7b", ""],
            }
        )
        + "\n"
    )

    assert brief_check.main(["--facts", brief]) == 0
    assert capsys.readouterr().out == (
        '[{"fact": "the reader", "cites": [{"path": "skills/x.py", "start": 12,'
        ' "end": 14}], "sha": "74122e26"}]\n'
    )

    parts = brief_check.sections(_FULL)["## For the cut"]
    chosen = schema.chosen(parts, "a-b")
    assert chosen is not None
    assert schema.fields(chosen[1], line.SLUG) == []
    assert modelsfile.text(*schema.models_of(*chosen)) == (
        'decide = "recommended"\n\n'
        '[build]\nmodel = "m1"\neffort = "high"\n\n'
        '[converge]\nmodel = "m2"\neffort = "high"\nshadow = true\n\n'
        '[converge.conformance]\nmodel = "m5"\neffort = "high"\nexecutor = "codex"\n\n'
        '[release]\nmodel = "m3"\neffort = "low"\n'
    )
    assert schema.chosen(parts, "other") is None


def test_each_head_halt_holds_its_text() -> None:
    slug = line.SLUG

    assert schema.ids("1", "a beside", " [x, a;b]", slug) == [
        "item 1 — not a beside id: `a;b`"
    ]
    assert schema.ids("1", "an after", "none", slug) == []
    assert schema.ids("1", "an after", "[`none`]", slug) == []
    assert schema.head("1", ["**`a-b`**", "`minor`", "after: none"], slug) == []
    assert schema.head("1", ["**`A_b`**"], slug) == [
        "item 1 — not a slug: `A_b`",
        "item 1 — not a bump: ``",
        "item 1 — no after:",
    ]
    assert schema.head("2", ["a", "major", "after: none", "after: none"], slug) == [
        "item 2 — not a bump: `major`",
        "item 2 — more than one after:",
    ]
    assert schema.head(
        "3", ["a", "patch", "after: a", "beside: b", "beside: c"], slug
    ) == ["item 3 — more than one beside:"]
    assert schema.head(
        "4", ["a", "patch", "after: [b, c;d]", "beside: [e F]"], slug
    ) == [
        "item 4 — not an after id: `c;d`",
        "item 4 — not a beside id: `e F`",
    ]


def test_each_models_halt_holds_its_text() -> None:
    order = (
        "item 1 — the models line is not build · converge · release · cut, then any of"
        " build-moderate · build-close · conformance · adversarial · fix · rescue ·"
        " supervise, each <model> <effort>, or skip for converge, conformance and"
        " adversarial, then shadow"
    )

    assert _models(_STATIONS) == []
    assert _models(f"{_STATIONS} · fix a b · shadow") == []
    assert _models(f"{_STATIONS} · conformance skip · adversarial a b") == []
    assert _models("converge a b · build a b · release a b · cut a b") == [order]
    assert _models("build a b · converge a b · release a b") == [order]
    assert _models(f"{_STATIONS} · fix a b · conformance a b") == [order]
    assert _models("build a · converge a b · release a b · cut a b") == [order]
    assert _models("build a b · converge a b · release skip · cut a b") == [order]
    assert _models(f"{_STATIONS} · rescue skip") == [order]
    assert _models("build skip high · converge a b · release a b · cut a b") == [
        "item 1 — a skip takes no model or effort"
    ]
    assert _models("build a b · converge skip · release a b · cut a b · shadow") == [
        "item 1 — a skip is not beside shadow"
    ]
    assert _models("build a b · converge skip · release a b · cut a b · fix a b") == [
        "item 1 — converge skip takes no conformance, adversarial or fix part"
    ]
    assert _models(f"{_STATIONS} · conformance skip · adversarial skip") == [
        "item 1 — conformance skip and adversarial skip together: write converge skip"
    ]
    assert _models("build a b · converge skip · release a b · cut a b") == []
    assert (
        _models("build codex/a b · converge claude/a b · release a b · cut a b") == []
    )
    assert _models("build a b · converge a b · release codex/a b · cut a b") == []
    assert _models("build a b · converge a b · release a b · cut codex/a b") == [
        "item 1 — cut takes no host: `codex/a`"
    ]
    assert _models(f"{_STATIONS} · rescue claude/a b") == [
        "item 1 — rescue takes no host: `claude/a`"
    ]
    assert _models("build other/a b · converge a b · release a b · cut a b") == [
        "item 1 — not a host: `other`"
    ]
    assert _models("build a;b c d · converge a b · release a b · cut a b") == [order]
    assert _models("build a;b c · converge a b · release a b · cut a b") == [
        "item 1 — not a model or effort: `a;b`"
    ]
    assert _models("build x y;z · converge a b · release a b · cut a b") == [
        "item 1 — not a model or effort: `y;z`"
    ]
    assert _models("build codex/x;y z;w · converge a b · release a b · cut a b") == [
        "item 1 — not a model or effort: `x;y`",
        "item 1 — not a model or effort: `z;w`",
    ]


def test_each_dependencies_halt_holds_its_text() -> None:
    cut = ["1. **`a-b`** · `minor` · after: none", "2. **`c-d`** · `patch`"]
    neither = (
        "## Dependencies is neither None. nor a table of item · package · constraint"
        " · why"
    )

    def packages(text: str) -> list[str]:
        return brief_check.packages(text, cut, conduct)

    assert packages("## Dependencies\n\nNone.\n") == []
    assert packages("# T\n") == []
    assert packages(f"{_TABLE}| a-b | left-pad | >=1.3 | a pad |\n") == []
    assert packages(f"{_TABLE}| a-b | npm:vue | 3.5.43 | a view |\n") == []
    assert packages("## Dependencies\n\nsome words\n") == [neither]
    assert packages("## Dependencies\n") == [neither]
    assert packages("## Dependencies\n\n| a | b |\n|---|---|\n| 1 | 2 |\n") == [neither]
    assert packages(f"{_TABLE}| zz | left-pad | >=1.3 | a pad |\n") == [
        "## Dependencies row 1 — not an item of ## For the cut: `zz`"
    ]
    assert packages(
        f"{_TABLE}| a-b | left-pad | >=1.3 | a pad |\n| c-d |  | x | y |\n"
    ) == ["## Dependencies row 2 — no package or constraint"]
    assert packages(f"{_TABLE}| a-b | left-pad |  | a pad |\n") == [
        "## Dependencies row 1 — no package or constraint"
    ]
    assert packages(f"{_TABLE}| a-b | npm:vue | ^3.5.43 | a view |\n") == [
        "## Dependencies row 1 — not an npm package at an exact version:"
        " npm:vue ^3.5.43"
    ]
    assert brief_check.unapproved("# T\n", conduct) == []
    assert brief_check.unapproved("## Dependencies\n\nNone.\n", conduct) == []
    assert brief_check.unapproved("## Dependencies\n\nsome words\n", conduct) == []
    assert brief_check.unapproved(
        f"{_TABLE}| a-b | left-pad | >=1.3 | a pad |\n| c-d | npm:vue | 3.5.43 | v |\n",
        conduct,
    ) == [
        "a package needs the person: a-b left-pad",
        "a package needs the person: c-d npm:vue",
    ]


def test_each_grammar_halt_holds_its_text() -> None:
    held = "## For the cut line {}: outside the item grammar: `{}`"

    assert schema.grammar(["stray"]) == [held.format(1, "stray")]
    assert schema.grammar(["1. **`a`** · `minor`", "| x |"]) == [
        held.format(2, "| x |")
    ]
    assert schema.grammar(["1. **`a`** · `minor`", "unindented"]) == [
        held.format(2, "unindented")
    ]
    assert (
        schema.grammar(
            [
                "1. **`a`** · `minor`",
                "   - models: build a b",
                "   - **Acceptance:** one",
                "     two",
                "Cut 2026-12-01 as 0183-brief at 74122e26.",
                "10. **`b`** · `minor`",
                "    - models: build a b",
                "",
            ]
        )
        == []
    )


def test_the_scaffold_reads_hold() -> None:
    sections = {
        "## For the cut": [
            "1. **`a-b`** · `minor` · after: none · debt: [0113·S4, 0114·S1]",
            "2. **`c-d`** · `patch`",
        ],
        "## Phases": [
            "",
            "```",
            "1  pins · moderate",
            "2  the module",
            "   · hard",
            "3 not a head",
            "```",
        ],
        "## Decisions": [
            "| # | decision | because |",
            "|---|---|---|",
            "| Q1 | a check | P11 |",
            "| **C2** | | a reason |",
            "| Q3 | — | gone |",
            "| X4 | not a decision | no |",
            "| Q5 | short |",
            "not a row",
        ],
        "## Dependencies": [
            "| item | package | constraint | why |",
            "|---|---|---|---|",
            "| a-b | left-pad | >=1.3 | a pad |",
            "| c-d | other | >=2 | an other |",
        ],
    }

    assert cut_context.item_parts(sections, "a-b") == [
        "**`a-b`**",
        "`minor`",
        "after: none",
        "debt: [0113·S4, 0114·S1]",
    ]
    assert cut_context.item_parts(sections, "c-d") == ["**`c-d`**", "`patch`"]
    assert cut_context.item_parts(sections, "e-f") is None
    assert cut_context.item_parts({}, "a-b") is None
    assert cut_context.item_flags(["**`a-b`**", "`minor`"]) == {}
    assert cut_context.item_flags(
        ["**`a-b`**", "`minor`", "after: none", "debt: [0113·S4, 0114·S1]"]
    ) == {"after": "none", "debt": "[0113·S4, 0114·S1]"}
    assert cut_context._ids("[0113·S4, 0114·S1]") == ["0113·S4", "0114·S1"]
    assert cut_context._ids("`a`") == ["a"]
    assert cut_context._ids("none") == ["none"]
    assert cut_context._ids("") == []
    assert cut_context._cells("| a | `b | c` |") == ["a", "`b | c`"]
    assert cut_context._cells("| a \\| b | c |") == ["a \\| b", "c"]
    assert cut_context._cells("  | x |  ") == ["x"]
    assert cut_context._rows(["| a | b |", "text", "  | c | d |", "|---|---|"]) == [
        ["a", "b"],
        ["c", "d"],
        ["---", "---"],
    ]
    assert cut_context.phases(sections) == [
        ("1", "pins", "moderate"),
        ("2", "the module", "hard"),
    ]
    assert cut_context.phases({}) == []
    with pytest.raises(cut_context.Stop) as stop:
        cut_context.phases({"## Phases": ["1  a · hard", "2  b"]})
    assert stop.value.code == 1
    assert str(stop.value) == "cut_context: scaffold — phase 2 has no rating"

    assert cut_context.design_text(sections, "a-b") == (
        "# A b — design\n\n## Decisions\n\n"
        "| id | decision | because | rejected |\n|---|---|---|---|\n"
        "| [D1](#d1) | a check | P11 | — |\n"
        "| [D2](#d2) | — | a reason | — |\n"
        "\n## Dependencies\n\n"
        "| package | constraint | why |\n|---|---|---|\n"
        "| left-pad | >=1.3 | a pad |\n"
    )
    assert cut_context.design_text({}, "a-b") == (
        "# A b — design\n\n## Decisions\n\n"
        "| id | decision | because | rejected |\n|---|---|---|---|\n"
        "\n## Dependencies\n\nNone.\n"
    )


def test_the_table_reader_holds_its_cases() -> None:
    heading = "## Dependencies"
    rows = conduct["_rows"]

    assert rows(f"{heading}\n\nNone.\n", heading) == []
    assert rows("# T\n\n## Other\n\nNone.\n", heading) == []
    assert rows(
        f"{_TABLE}| a-b | `left-pad` | >=1.3 | a pad |\n\n## Next\n", heading
    ) == [
        ["item", "package", "constraint", "why"],
        ["a-b", "left-pad", ">=1.3", "a pad"],
    ]
    assert (
        rows(f"{_TABLE}| a-b | left-pad | >=1.3 | a pad | extra |\n", heading) is None
    )
    assert rows(f"{_TABLE}| a-b | left-pad | >=1.3 |\n", heading) == [
        ["item", "package", "constraint", "why"],
        ["a-b", "left-pad", ">=1.3", ""],
    ]
    assert rows(f"{heading}\n\nNone.\n\nMore words.\n", heading) is None
    assert (
        rows(f"{_TABLE}| a-b | left-pad | >=1.3 | a pad |\n\nMore.\n", heading) is None
    )
    assert rows(f"{heading}\n", heading) is None
    assert rows(f"{heading}\n\nsome words\n", heading) is None


def test_an_approved_row_and_a_plain_row_hold() -> None:
    approved = conduct["_approved"]
    plain = conduct["_plain_row"]
    table = (
        f"{_TABLE}| a-b | left-pad | >=1.3 | a pad |\n| c-d | npm:vue | 3.5.43 | v |\n"
    )

    assert approved(table, "a-b") == [["left-pad", ">=1.3"]]
    assert approved(table, "c-d") == [["npm:vue", "3.5.43"]]
    assert approved(table, "zz") == []
    assert approved("## Dependencies\n\nNone.\n", "a-b") == []
    assert approved("# T\n", "a-b") == []
    assert approved("## Dependencies\n\n| a | b |\n|---|---|\n| 1 | 2 |\n", "1") is None
    assert approved("## Dependencies\n\nsome words\n", "a-b") is None

    assert plain("npm:vue", "3.5.43") is True
    assert plain("npm:@scope/vue", "3.5.43-rc.1") is True
    assert plain("npm:vue", "^3.5.43") is False
    assert plain("npm:vue", "3.5") is False
    assert plain("npm:Vue", "3.5.43") is False
    assert plain("left-pad", ">=1.3") is True
    assert plain("left-pad", "1.3") is False
    assert plain("-pad", ">=1.3") is False


def test_the_lists_hold_as_literals() -> None:
    expected: dict[str, Any] = {
        "CHECKED": ("## Decisions", "## For the cut"),
        "HEADINGS": ("## Decisions", "## Dependencies", "## For the cut"),
    }

    assert {name: getattr(schema, name) for name in expected} == expected
    assert conduct["APPROVED"] == ["item", "package", "constraint", "why"]


def _absolute(source: str) -> set[str]:
    found: set[str] = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            found.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            found.add(node.module)
    return found


def test_the_module_imports_no_package() -> None:
    module = (_SKILLS / "mflib" / "brief.py").read_text(encoding="utf-8")

    assert _absolute(module) == {"re", "typing"}
    assert _absolute(f"{module}\nimport markdown_it\n") == {
        "markdown_it",
        "re",
        "typing",
    }
    assert _absolute(f"{module}\nfrom markdown_it import MarkdownIt\n") == {
        "markdown_it",
        "re",
        "typing",
    }
