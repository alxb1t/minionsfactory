"""Converge's debt match: the debt cards on the diff's files go to their own file.

Each file written under `tmp_path`. Why: 0095-converge-roles design D8;
0101-cut-converge-diet design D4.
"""

import importlib.util
import subprocess
import sys
from pathlib import Path
from types import ModuleType

import pytest
from mflib import debtfile, layout

_REPO = Path(__file__).resolve().parent.parent
_SCRIPT = _REPO / "skills" / "mf-converge" / "scripts" / "debt_match.py"


def _load(path: Path) -> ModuleType:
    spec = importlib.util.spec_from_file_location("debt_match", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


debt_match = _load(_SCRIPT)

_HEADING = "# Debt cards on the diff's files"


def _card(card: str, affects: str) -> str:
    return (
        f"- **{card} — a finding**\n"
        "  - **Why it's a problem:** a harm.\n"
        f"  - **What it affects:** {affects}.\n"
        "  - **Status:** open\n"
    )


_A = _card("0001·R1", "`save()` in `src/a.py` (`src/a.py:12`)")
_B = _card("0001·R2", "`src/b.py`")
_X = _card("0002·S1", "the intro (`docs/x.md:3-9`)")
_DEBT = f"# Debt\n\nDeferred work.\n\n## 0001-a\n\n{_A}{_B}\n## 0002-b\n\n{_X}"
_PATCH = (
    "diff --git a/src/a.py b/src/a.py\n--- a/src/a.py\n+++ b/src/a.py\n@@ -1 +1 @@\n"
    "diff --git a/docs/old.md b/docs/x.md\nrename from docs/old.md\n"
)


def _folder_of(old: Path) -> Path:
    """Return the debt folder of the tree that holds the old file's run directory."""
    return layout.debt_dir(old.parent.parent)


def _old(tmp_path: Path, text: str = _DEBT) -> Path:
    """Write the old file under a run directory of `tmp_path`; return its path."""
    old = tmp_path / ".minions" / "debt.md"
    old.parent.mkdir(exist_ok=True)
    old.write_text(text)
    return old


def _run_with(
    capsys: pytest.CaptureFixture[str],
    folder: Path,
    debt: Path,
    patch: Path,
    cards: Path,
) -> tuple[int, str]:
    code = debt_match.main([str(folder), str(debt), str(patch), str(cards)])
    return code, capsys.readouterr().out


def _run(
    capsys: pytest.CaptureFixture[str], debt: Path, patch: Path, cards: Path
) -> tuple[int, str]:
    return _run_with(capsys, _folder_of(debt), debt, patch, cards)


def test_debt_match_bundles_the_cards_on_the_diffs_files(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    patch, cards = tmp_path / "diff.patch", tmp_path / "debt-cards.md"
    debt = _old(tmp_path)
    patch.write_text(_PATCH)

    assert _run(capsys, debt, patch, cards) == (
        0,
        "debt: 2 cards on the diff's files\n",
    )
    text = cards.read_text()
    assert text == f"{_HEADING}\n\n{_A}{_X}"
    assert "0001·R2" not in text

    # A second run, as the conductor runs it, writes the same.
    done = subprocess.run(
        [
            *(sys.executable, str(_SCRIPT), str(_folder_of(debt)), str(debt)),
            *(str(patch), str(cards)),
        ],
        capture_output=True,
        text=True,
    )
    assert (done.returncode, done.stdout) == (0, "debt: 2 cards on the diff's files\n")
    assert cards.read_text() == text

    # A stale file is replaced whole.
    cards.write_text("# t\n\nstale\n\n## After\n\nkept\n")
    assert _run(capsys, debt, patch, cards)[0] == 0
    assert cards.read_text() == text

    # The folder's cards join the old file's, the folder's text winning by id.
    folder = _folder_of(debt)
    folder.mkdir(parents=True)
    won = _card("0001·R1", "`src/a.py`").replace("a finding", "the folder's")
    (folder / "0001-R1.md").write_text(won)
    (folder / "0003-S1.md").write_text(_card("0003·S1", "`src/a.py`"))
    (folder / "0004-S1.md").write_text(_card("0004·S1", "`src/c.py`"))
    (folder / "0005-s1.md").write_text("x\n")
    (folder / ".DS_Store").write_bytes(b"\xff")
    assert _run(capsys, debt, patch, cards) == (
        0,
        "debt: bad entry, read past — .factory/debt/0005-s1.md: "
        "it is not a card's name\n"
        "debt: 3 cards on the diff's files\n",
    )
    assert cards.read_text() == (
        f"{_HEADING}\n\n{won}{_X}{_card('0003·S1', '`src/a.py`')}"
    )

    # No debt file and no folder match none.
    for entry in folder.iterdir():
        entry.unlink()
    folder.rmdir()
    debt.unlink()
    assert _run(capsys, debt, patch, cards) == (
        0,
        "debt: 0 cards on the diff's files\n",
    )
    assert cards.read_text() == f"{_HEADING}\n\nNone.\n"


def test_debt_match_refuses_what_it_cannot_read(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    patch, cards = tmp_path / "diff.patch", tmp_path / "debt-cards.md"
    debt = _old(tmp_path)
    patch.write_text(_PATCH)

    target = tmp_path / "elsewhere.md"
    target.write_text("theirs\n")
    cards.symlink_to(target)
    assert _run(capsys, debt, patch, cards) == (
        2,
        f"debt: cannot match — {cards} is a link\n",
    )
    assert target.read_text() == "theirs\n"
    cards.unlink()

    # A missing cards file is written.
    assert _run(capsys, debt, patch, cards) == (
        0,
        "debt: 2 cards on the diff's files\n",
    )
    assert cards.read_text() == f"{_HEADING}\n\n{_A}{_X}"
    cards.write_text("# t\n")
    patch.unlink()
    assert _run(capsys, debt, patch, cards) == (
        2,
        f"debt: cannot match — {patch}: No such file or directory\n",
    )
    assert cards.read_text() == "# t\n"
    # A debt file that cannot be read is no missing one.
    patch.write_text(_PATCH)
    debt.unlink()
    debt.mkdir()
    assert _run(capsys, debt, patch, cards) == (
        2,
        f"debt: cannot match — {debt}: it is not a file\n",
    )
    assert cards.read_text() == "# t\n"
    debt.rmdir()
    # A folder that cannot be opened is refused by its part; so is a NUL in its path.
    (tmp_path / ".factory").write_text("a file\n")
    assert _run(capsys, debt, patch, cards) == (
        2,
        "debt: cannot match — .factory: Not a directory\n",
    )
    assert cards.read_text() == "# t\n"
    (tmp_path / ".factory").unlink()
    nul = tmp_path / "a\0b" / ".factory" / "debt"
    code = debt_match.main([str(nul), str(debt), str(patch), str(cards)])
    assert code == 2 and "null" in capsys.readouterr().out
    # A folder argument that is no tree's debt folder is refused.
    loose = tmp_path / "debt"
    assert _run_with(capsys, loose, debt, patch, cards) == (
        2,
        f"debt: cannot match — {loose}: it is no tree's debt folder\n",
    )
    # A staged file that cannot be written leaves the cards file as it stood.
    debt.write_text(_DEBT)
    (tmp_path / "debt-cards.md.tmp").mkdir()
    code, said = _run(capsys, debt, patch, cards)
    assert code == 2 and said.startswith(f"debt: cannot match — {cards}: ")
    assert cards.read_text() == "# t\n"


def test_debt_pin_match(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    # Why: 0139-debt design D1, the pin of `debt_match.py` as it stands.
    assert debtfile.paths(
        "diff --git a/old.md b/new.md\n diff --git a/no.md b/no.md\n"
        "diff --git a/src/a.py b/src/a.py\n"
    ) == {"old.md", "new.md", "src/a.py"}
    # A blank line does not end a card; a line at column 0 does.
    debt = (
        "# Debt\n\n## 0001-a\n\n- **0001·R1 — one**\n  - **Fix:** x\n\n"
        "  - **What it affects:** `a.py`\nloose prose\n  - **Round:** 1\n"
        "- **R2 — two**\n  - **What it affects:** `b.py`\n### a note\n"
        "  - **Status:** open\n"
    )
    assert debtfile.blocks(debt) == [
        "- **0001·R1 — one**\n  - **Fix:** x\n\n  - **What it affects:** `a.py`\n",
    ]
    assert debtfile.matched(debtfile.blocks(debt)[0], {"a.py"})
    card = (
        "- **0001·R1 — a**\n"
        "  - **What it affects:** `save()` in `src/a.py:12`, `docs/x.md:3-9`\n"
        "  - **Fix:** `src/c.py`\n"
    )
    for changed in ({"src/a.py"}, {"docs/x.md"}, {"save()"}):
        assert debtfile.matched(card, changed), changed
    assert not debtfile.matched(card, {"src/c.py"})
    flat = "- **0001·R1 — a**\n- **What it affects:** `src/a.py`\n"
    assert not debtfile.matched(flat, {"src/a.py"})

    patch, cards = tmp_path / "diff.patch", tmp_path / "debt-cards.md"
    patch.write_text(_PATCH)
    # A link halts, dangling or not, and is never followed.
    linked, target = tmp_path / ".minions" / "debt.md", tmp_path / "target.md"
    linked.parent.mkdir()
    linked.symlink_to(target)
    refused = (2, f"debt: cannot match — {linked}: it is a link\n")
    assert _run(capsys, linked, patch, cards) == refused
    assert not cards.exists()
    target.write_text(_DEBT)
    assert _run(capsys, linked, patch, cards) == refused
    assert not cards.exists()
    linked.unlink()
    # turns: G24 — a bad byte makes the old file unreadable, no card is matched.
    linked.write_bytes(_DEBT.encode() + b"\xff\n")
    assert _run(capsys, linked, patch, cards) == (
        2,
        f"debt: cannot match — {linked}: it is not UTF-8\n",
    )
    assert not cards.exists()
