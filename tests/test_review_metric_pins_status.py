"""Pins on how `review_metrics.py` reads a change's status log, by entry point.

A case marked `turns` names the row of the facts whose reading it turns on.
"""

import importlib.util
import json
import subprocess
from pathlib import Path
from types import ModuleType
from typing import Any, cast

import pytest

_ROOT = Path(__file__).resolve().parent.parent
_SCRIPT = _ROOT / "skills" / "mf-review-metrics" / "scripts" / "review_metrics.py"
_URL = "git@example.invalid:o/r.git"
_NONE = "tokens unavailable"


def _load(path: Path) -> ModuleType:
    spec = importlib.util.spec_from_file_location("review_metrics_status", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


review_metrics = _load(_SCRIPT)


@pytest.fixture(autouse=True)
def _no_codex_sessions(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Read Codex sessions from an empty folder, never the operator's."""
    monkeypatch.setenv("CODEX_HOME", str(tmp_path / "codex-home"))


def _put(root: Path, change: str, name: str, text: str | bytes) -> Path:
    """Write a file of a change's folder under `.minions/changes/`."""
    path = root / ".minions" / "changes" / change / name
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(text, bytes):
        path.write_bytes(text)
    else:
        path.write_text(text, encoding="utf-8")
    return path


def _log(root: Path, text: str, change: str = "0001-x") -> None:
    """Write a change's status log under its title."""
    _put(root, change, "status_log.md", f"# {change} — converge status\n\n{text}")


def _record(root: Path, change: str = "0001-x") -> dict[str, object]:
    return next(r for r in review_metrics.read_repo(root) if r["change"] == change)


def _status(root: Path, text: str) -> tuple[object, ...]:
    """Return a status log's engine, duration, tokens, cap and cards to backlog."""
    _log(root, text)
    found = _record(root)
    keys = ("engine", "duration", "tokens", "capped", "to_backlog")
    return tuple(found[key] for key in keys)


def _rows(root: Path) -> list[tuple[object, ...]]:
    """Return each row's run, round, role, executor, model, effort and tokens."""
    keys = ("run", "round", "role", "executor", "model", "effort", "tokens")
    return [tuple(row[key] for key in keys) for row in review_metrics.round_data(root)]


def _held(root: Path, text: str) -> list[tuple[object, ...]]:
    _log(root, text)
    return _rows(root)


def _verdict(
    clock: str, role: str, tokens: str = _NONE, round_: int = 1, tail: str = ""
) -> str:
    """Return a current `verdicts` line, its tokens and optional tail."""
    body = f"{role} clean · open_blocking 0 · {tail}{tokens}"
    return f"{clock} · round {round_} · verdicts — {body}\n"


# ---- the event line and the run's duration --------------------------------------


def test_a_status_log_gives_its_engine_duration_tokens_cap_and_cards(
    tmp_path: Path,
) -> None:
    log = (
        "## Run 1 — 2026-11-05 10:00\n"
        "10:30:00 · round 2 · done — converged in 2 rounds · 3 cards to debt\n"
        "10:20:00 · round 2 · halt — cap reached\n"
        + _verdict("10:10:00", "conformance", "tokens 70")
        + "10:00:00 · round 1 · start — base a · head b · engine: codex-x\n"
    )
    found = _status(tmp_path, log)
    assert found == ("codex-x", 1800, 70, 1, 3)


def test_a_run_adds_its_own_span_and_an_empty_run_adds_nothing(tmp_path: Path) -> None:
    # 11:22:33 less 10:10:10 weighs hours, minutes and seconds each: 4343 seconds.
    log = (
        "## Run 4 — 2026-11-05 12:00\n"
        "## Run 3 — 2026-11-05 11:00\n"
        "11:22:33 · round 1 · done — converged in 1 round\n"
        "10:10:10 · round 1 · start — base a · head b · engine x\n"
        "## Run 2 — 2026-11-05 09:00\n"
        "09:00:07 · round 1 · start — base a · head b · engine y\n"
    )
    assert _status(tmp_path, log)[:2] == ("x", 4343)


def test_a_log_with_no_event_in_any_run_has_no_duration(tmp_path: Path) -> None:
    assert _status(tmp_path, "## Run 1 — 2026-11-05 10:00\nnotes\n")[:3] == (
        None,
        None,
        None,
    )


# turns: new — the home's runs drop events before the first heading
def test_a_log_with_no_run_has_no_duration_and_its_events_still_count(
    tmp_path: Path,
) -> None:
    log = (
        "10:00:00 · round 1 · start — engine x\n"
        "10:30:00 · round 1 · done — 2 cards to debt\n"
    )
    assert _status(tmp_path, log) == (None, None, None, 0, None)


def test_a_run_with_one_event_took_no_time(tmp_path: Path) -> None:
    log = "## Run 1 — 2026-11-05 10:00\n10:00:00 · round 1 · start — engine x\n"
    assert _status(tmp_path, log)[:2] == ("x", 0)


# turns: new — the home's runs drop events before the first heading
def test_events_before_the_first_run_add_to_no_duration(tmp_path: Path) -> None:
    log = (
        "11:00:00 · round 1 · start — engine early\n"
        "10:00:00 · round 1 · start — engine earlier\n"
        "## Run 1 — 2026-11-05 10:00\n"
        "10:20:00 · round 1 · done — converged in 1 round\n"
        "10:10:00 · round 1 · start — engine x\n"
    )
    assert _status(tmp_path, log)[:2] == ("x", 600)


def test_an_event_must_open_its_line(tmp_path: Path) -> None:
    log = (
        "## Run 1 — 2026-11-05 10:00\n"
        "note 10:50:00 · round 1 · halt — cap\n"
        "10:40:00 · round 1 · done — 4 cards to debt\n"
        "see 10:30:00 · round 1 · done — 9 cards to backlog\n"
        "x 10:20:00 · round 1 · start — engine bad\n"
        "10:10:00 · round 1 · start — engine ok\n"
    )
    assert _status(tmp_path, log) == ("ok", 1800, None, 0, 4)


def test_a_bad_byte_in_the_log_is_replaced(tmp_path: Path) -> None:
    lines = [
        "## Run 1 — 2026-11-05 10:00",
        "10:10:00 · round 1 · done — converged in 1 round",
        "10:00:00 · round 1 · start — engine x",
    ]
    _put(tmp_path, "0001-x", "status_log.md", "\n".join(lines).encode() + b"\n\xff\n")
    assert _record(tmp_path)["duration"] == 600
    assert _rows(tmp_path) == []


# era: R16  # noqa: ERA001
def test_a_missing_status_log_gives_a_gap_in_each_field(tmp_path: Path) -> None:
    _put(tmp_path, "0001-x", "review.md", "---\nverdict: clean\n---\n")
    found = _record(tmp_path)
    for key in ("engine", "duration", "tokens", "to_backlog"):
        assert key in found
        assert found[key] is None
    assert found["capped"] is None


# turns: R5  # noqa: ERA001
def test_a_status_log_that_is_a_folder_gives_a_gap_in_each_field(
    tmp_path: Path,
) -> None:
    _put(tmp_path, "0001-x", "review.md", "---\nverdict: clean\n---\n")
    (tmp_path / ".minions" / "changes" / "0001-x" / "status_log.md").mkdir()
    found = _record(tmp_path)
    assert [found[k] for k in ("engine", "duration", "tokens", "capped")] == [None] * 4
    assert _rows(tmp_path) == []


# ---- a verdicts line's tokens and tail ------------------------------------------


def test_each_current_role_takes_its_tokens_and_a_gap_stays_a_gap(
    tmp_path: Path,
) -> None:
    log = (
        "## Run 1 — 2026-11-05 10:00\n"
        + _verdict("10:04:00", "adversarial", "tokens 98765", 2)
        + _verdict("10:03:00", "conformance", "tokens 12", 2)
        + _verdict("10:02:00", "adversarial", _NONE)
        + _verdict("10:01:00", "conformance", "tokens 4")
    )
    assert _held(tmp_path, log) == [
        (1, 2, "adversarial", None, None, None, 98765),
        (1, 2, "conformance", None, None, None, 12),
        (1, 1, "adversarial", None, None, None, None),
        (1, 1, "conformance", None, None, None, 4),
    ]
    assert _record(tmp_path)["tokens"] == 98765 + 12 + 4


def test_a_tokens_figure_ends_at_a_space_or_the_line(tmp_path: Path) -> None:
    log = (
        "## Run 1 — 2026-11-05 10:00\n"
        + _verdict("10:03:00", "conformance", "tokens 12k", 3)
        + _verdict("10:02:00", "conformance", "tokens 12 and more", 2)
        + _verdict("10:01:00", "conformance", "tokens 12")
    )
    assert [r[-1] for r in _held(tmp_path, log)] == [None, 12, 12]


def test_a_tail_names_the_executor_model_and_effort(tmp_path: Path) -> None:
    log = (
        "## Run 1 — 2026-11-05 10:00\n"
        + _verdict(
            "10:02:00",
            "adversarial",
            "tokens 5",
            1,
            "executor codex · model gpt-x · effort low · ",
        )
        + _verdict(
            "10:01:00",
            "conformance",
            "tokens 6",
            1,
            "executor claude · model opus · effort high · ",
        )
    )
    assert _held(tmp_path, log) == [
        (1, 1, "adversarial", "codex", "gpt-x", "low", 5),
        (1, 1, "conformance", "claude", "opus", "high", 6),
    ]


# turns: S14  # noqa: ERA001
def test_a_tail_needs_all_three_words_in_order(tmp_path: Path) -> None:
    log = (
        "## Run 1 — 2026-11-05 10:00\n"
        + _verdict(
            "10:03:00", "conformance", "tokens 1", 3, "executor claude · model opus · "
        )
        + _verdict(
            "10:02:00",
            "conformance",
            "tokens 2",
            2,
            "model opus · executor claude · effort high · ",
        )
        + _verdict(
            "10:01:00",
            "conformance",
            "tokens 3",
            1,
            "executor claude model opus effort high · ",
        )
    )
    assert [r[3:6] for r in _held(tmp_path, log)] == [
        ("claude", "opus", None),
        ("claude", "opus", "high"),
        ("claude", "opus", "high"),
    ]


# era: N10  # noqa: ERA001
def test_an_old_era_line_names_both_roles_in_one_of_four_forms(
    tmp_path: Path,
) -> None:
    both = "verdicts — review clean · security clean · "
    log = (
        "## Run 1 — 2026-11-05 10:00\n"
        f"10:04:00 · round 4 · {both}tokens 7 review, 8 security\n"
        f"10:03:00 · round 3 · {both}tokens (review 63k, security 52k)\n"
        f"10:02:00 · round 2 · {both}tokens 128126 + 115356\n"
        f"10:01:00 · round 1 · {both}tokens review 45426, security 41346\n"
    )
    assert [(r[1], r[2], r[-1]) for r in _held(tmp_path, log)] == [
        (4, "review", 7),
        (4, "security", 8),
        (3, "review", 63000),
        (3, "security", 52000),
        (2, "review", 128126),
        (2, "security", 115356),
        (1, "review", 45426),
        (1, "security", 41346),
    ]


# ---- run headings and the executor a role's round 1 names ------------------------


def test_a_run_takes_its_number_from_its_heading(tmp_path: Path) -> None:
    log = (
        "## Run 12 — 2026-11-05 12:00\n"
        + _verdict("12:01:00", "conformance", "tokens 3")
        + "## Run — an amend\n"
        + _verdict("11:01:00", "conformance", "tokens 2")
        + "## Run 2 · mark\n"
        + _verdict("10:01:00", "conformance", "tokens 1")
    )
    assert [(r[0], r[-1]) for r in _held(tmp_path, log)] == [(12, 3), (None, 2), (2, 1)]


# turns: R3  # noqa: ERA001
def test_a_heading_of_a_run_needs_a_word_end_after_run(tmp_path: Path) -> None:
    log = (
        "## Run 2 — 2026-11-05 12:00\n"
        + _verdict("12:01:00", "conformance", "tokens 3")
        + "## Running 1\n"
        + _verdict("11:01:00", "conformance", "tokens 2")
        + "## Run1\n"
        + _verdict("10:01:00", "conformance", "tokens 1")
    )
    assert [(r[0], r[-1]) for r in _held(tmp_path, log)] == [
        (2, 3),
        (None, 2),
        (None, 1),
    ]
    assert _record(tmp_path)["duration"] == 0


def test_a_heading_is_taken_at_the_start_of_its_line_alone(tmp_path: Path) -> None:
    log = (
        "## Run 2 — 2026-11-05 12:00\n"
        + _verdict("12:01:00", "conformance", "tokens 3")
        + "see ## Run 5 here\n"
        + _verdict("11:01:00", "conformance", "tokens 2")
    )
    assert [(r[0], r[-1]) for r in _held(tmp_path, log)] == [(2, 3), (2, 2)]
    assert _record(tmp_path)["duration"] == 3600


# turns: R3  # noqa: ERA001
def test_a_heading_names_its_number_where_the_pattern_first_finds_one(
    tmp_path: Path,
) -> None:
    log = "## Run x ## Run 5 — 2026-11-05 10:00\n" + _verdict("10:01:00", "conformance")
    assert [r[0] for r in _held(tmp_path, log)] == [None]


def _roles(root: Path) -> list[tuple[object, object]]:
    """Return the role and executor of each role record of the change."""
    roles = cast("list[dict[str, object]]", _record(root)["roles"])
    return [(r["role"], r["executor"]) for r in roles]


def _executors(root: Path, text: str, name: str = "conformance.md") -> object:
    _put(root, "0001-x", name, "---\nverdict: clean\nround: 1\n---\n")
    _log(root, text)
    return _roles(root)


def test_a_role_takes_its_executor_from_the_oldest_runs_round_1_line(
    tmp_path: Path,
) -> None:
    named = "executor codex · model m · effort low · "
    other = "executor claude · model m · effort low · "
    log = (
        "## Run 3 — 2026-11-05 12:00\n"
        + _verdict("12:00:00", "conformance", "tokens 1", 1, other)
        + "## Run 2 — 2026-11-05 11:00\n"
        + _verdict("11:00:00", "conformance", "tokens 1", 1, other)
        + "## Run 1 — 2026-11-05 10:00\n"
        + _verdict("10:00:00", "conformance", "tokens 1", 1, named)
    )
    assert _executors(tmp_path, log) == [("conformance", "codex")]


def test_a_roles_executor_skips_other_rounds_roles_and_unnamed_lines(
    tmp_path: Path,
) -> None:
    named = "executor codex · model m · effort low · "
    log = (
        "## Run 2 — 2026-11-05 11:00\n"
        + _verdict("11:00:00", "conformance", "tokens 1", 2, named)
        + "## Run 1 — 2026-11-05 10:00\n"
        + _verdict(
            "10:02:00",
            "adversarial",
            "tokens 1",
            1,
            "executor claude · model m · effort low · ",
        )
        + _verdict("10:01:00", "conformance", "tokens 1", 1)
    )
    assert _executors(tmp_path, log) == [("conformance", None)]


def test_a_role_with_no_status_log_names_no_executor(tmp_path: Path) -> None:
    _put(tmp_path, "0001-x", "conformance.md", "---\nverdict: clean\nround: 1\n---\n")
    assert _roles(tmp_path) == [("conformance", None)]


# turns: R5  # noqa: ERA001
def test_a_role_whose_status_log_is_a_folder_names_no_executor(tmp_path: Path) -> None:
    _put(tmp_path, "0001-x", "conformance.md", "---\nverdict: clean\nround: 1\n---\n")
    (tmp_path / ".minions" / "changes" / "0001-x" / "status_log.md").mkdir()
    assert _roles(tmp_path) == [("conformance", None)]


# ---- a round's window, read through the Codex workers that fill it ---------------


def _origin(root: Path) -> None:
    """Make `root` a git repository whose origin is the workers' URL."""
    root.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "init", "-q"], cwd=root, check=True)
    subprocess.run(["git", "remote", "add", "origin", _URL], cwd=root, check=True)


def _worker(root: Path, name: str, role: str, started: str, tokens: int) -> None:
    """Write a Codex worker of `role`, begun at `[day ]clock` UTC."""
    folder = root / "codex-home" / "sessions" / "2026" / "11" / "05"
    folder.mkdir(parents=True, exist_ok=True)
    day, clock = started.split() if " " in started else ("05", started)
    spawn = {"parent_thread_id": "P", "agent_path": f"/root/{role}_r1"}
    meta = {
        "id": name,
        "timestamp": f"2026-11-{day}T{clock}Z",
        "cwd": "/w",
        "source": {"subagent": {"thread_spawn": spawn}},
        "git": {"repository_url": _URL},
    }
    context = {"type": "turn_context", "payload": {"model": "g", "effort": "low"}}
    info = {"total_token_usage": {"total_tokens": tokens}}
    count = {"type": "event_msg", "payload": {"type": "token_count", "info": info}}
    lines = [{"type": "session_meta", "payload": meta}, context, count]
    text = "".join(json.dumps(line) + "\n" for line in lines)
    (folder / f"{name}.jsonl").write_text(text, encoding="utf-8")


def _conductor(root: Path, repo: Path) -> None:
    """Write the session of the conductor in the version's own worktree folder."""
    folder = root / "codex-home" / "sessions" / "2026" / "11" / "05"
    folder.mkdir(parents=True, exist_ok=True)
    meta: dict[str, Any] = {"id": "P", "timestamp": "2026-11-05T00:00:00Z"}
    meta |= {"cwd": str(repo), "git": {"repository_url": _URL}}
    line = json.dumps({"type": "session_meta", "payload": meta})
    (folder / "000-conductor.jsonl").write_text(line + "\n", encoding="utf-8")


def _filled(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, log: str, *workers: tuple
) -> list[tuple[object, ...]]:
    """Return each row's run, round, role, tokens and sessions after the fill."""
    monkeypatch.setenv("TZ", "UTC")
    repo = tmp_path / "repo"
    _origin(repo)
    _conductor(tmp_path, tmp_path / "0001-x")
    for n, (role, started, tokens) in enumerate(workers):
        _worker(tmp_path, f"w{n:02}", role, started, tokens)
    _log(repo, log)
    rows = review_metrics.round_data(repo)
    keys = ("run", "round", "role", "tokens", "sessions")
    return [tuple(row[key] for key in keys) for row in rows]


def test_a_round_holds_the_workers_from_its_freeze_to_a_minute_after_its_verdicts(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    log = (
        "## Run 1 — 2026-11-05 10:00\n"
        + _verdict("10:50:00", "conformance", round_=2)
        + "10:40:00 · round 2 · fan-out — conformance dispatched · 1 worker\n"
        + "10:40:00 · round 2 · freeze — b..c · 1 commit · 1 file\n"
        + _verdict("10:30:00", "adversarial")
        + _verdict("10:20:00", "conformance")
        + "10:10:00 · round 1 · fan-out — both dispatched · 2 workers\n"
        + "10:00:30 · round 1 · freeze — a..b · 1 commit · 1 file\n"
    )
    found = _filled(
        tmp_path,
        monkeypatch,
        log,
        ("conformance", "10:00:29", 1),
        ("conformance", "10:00:30", 2),
        ("conformance", "10:15:00", 16),
        ("conformance", "10:31:00", 4),
        ("conformance", "10:31:01", 8),
        ("adversarial", "10:05:00", 32),
        ("conformance", "10:39:59", 64),
        ("conformance", "10:40:00", 128),
        ("conformance", "10:51:00", 256),
        ("conformance", "10:51:01", 512),
    )
    assert found == [
        (1, 2, "conformance", 128 + 256, 2),
        (1, 1, "adversarial", 32, 1),
        (1, 1, "conformance", 2 + 16 + 4, 3),
    ]


def test_a_round_takes_the_latest_freeze_before_its_fan_out_whatever_its_round(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    log = (
        "## Run 1 — 2026-11-05 10:00\n"
        + _verdict("10:30:00", "conformance", round_=3)
        + "10:25:00 · round 3 · fan-out — conformance dispatched · 1 worker\n"
        + _verdict("10:20:00", "conformance", round_=2)
        + "10:15:00 · round 2 · freeze — b..c · 1 commit · 1 file\n"
        + _verdict("10:10:00", "conformance")
        + "10:05:00 · round 1 · fan-out — conformance dispatched · 1 worker\n"
        + "10:01:00 · round 1 · freeze — a..b · 1 commit · 1 file\n"
    )
    found = _filled(
        tmp_path,
        monkeypatch,
        log,
        ("conformance", "10:02:00", 1),
        ("conformance", "10:16:00", 2),
        ("conformance", "10:26:00", 4),
    )
    assert [r[2:] for r in found] == [
        ("conformance", 6, 2),
        ("conformance", None, None),
        ("conformance", 1, 1),
    ]


_VERDICTS = "10:10:00 · round 1 · verdicts — conformance clean · open_blocking 0 · "
_FREEZE = "round 1 · freeze — a..b · 1 commit · 1 file"
_FAN = "round 1 · fan-out — conformance dispatched · 1 worker"


@pytest.mark.parametrize(
    ("events", "workers", "tokens"),
    [
        ((f"10:05:00 · {_FAN}",), ("10:06:00",), None),
        ((f"10:01:00 · {_FREEZE}",), ("10:06:00",), None),
        (
            ("10:05:00 · round 2 · fan-out — x", f"10:01:00 · {_FREEZE}"),
            ("10:06:00",),
            None,
        ),
        (
            ("10:05:00 · round 1 · fan-out — x", f"10:01:00 · {_FREEZE}"),
            ("10:06:00",),
            1,
        ),
        (
            (f"10:07:00 · {_FREEZE}", f"10:05:00 · {_FAN}", f"10:01:00 · {_FREEZE}"),
            ("10:03:00", "10:08:00"),
            1 + 2,
        ),
        ((f"10:05:00 · {_FAN}", f"10:05:00 · {_FREEZE}"), ("10:04:59", "10:05:00"), 2),
        ((f"10:10:00 · {_FAN}", f"10:01:00 · {_FREEZE}"), ("10:06:00",), 1),
    ],
    ids=[
        "no freeze",
        "no fan-out",
        "a fan-out of another round",
        "a fan-out, a freeze",
        "a freeze after the fan-out starts nothing",
        "a freeze at the fan-out's clock",
        "a fan-out at the verdicts' clock",
    ],
)
def test_a_round_needs_a_freeze_and_a_fan_out_before_its_verdicts(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    events: tuple[str, ...],
    workers: tuple[str, ...],
    tokens: int | None,
) -> None:
    log = "## Run 1 — 2026-11-05 10:00\n" + _VERDICTS + _NONE + "\n"
    log += "".join(f"{line}\n" for line in events)
    found = _filled(
        tmp_path,
        monkeypatch,
        log,
        *(("conformance", at, 1 << n) for n, at in enumerate(workers)),
    )
    assert [r[3] for r in found] == [tokens]


def test_a_heading_with_a_mark_after_its_date_still_dates_the_round(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    log = "## Run 1 — 2026-11-05 10:00 · amend\n" + _VERDICTS + _NONE + "\n"
    log += f"10:05:00 · {_FAN}\n10:01:00 · {_FREEZE}\n"
    found = _filled(tmp_path, monkeypatch, log, ("conformance", "10:06:00", 3))
    assert [r[3] for r in found] == [3]


def test_a_heading_with_no_date_gives_its_rounds_no_window(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    log = "## Run 1\n" + _VERDICTS + _NONE + "\n"
    log += f"10:05:00 · {_FAN}\n10:01:00 · {_FREEZE}\n"
    found = _filled(tmp_path, monkeypatch, log, ("conformance", "10:06:00", 3))
    assert [r[3] for r in found] == [None]


# turns: N8  # noqa: ERA001
def test_a_clock_back_over_twelve_hours_is_the_next_day(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    log = "## Run 1 — 2026-11-05 23:50\n"
    log += "00:10:00 · round 1 · verdicts — conformance clean · open_blocking 0 · "
    log += f"{_NONE}\n00:05:00 · {_FAN}\n23:59:00 · {_FREEZE}\n"
    workers = [("conformance", "06 00:03:00", 5), ("conformance", "06 12:00:00", 9)]
    found = _filled(tmp_path, monkeypatch, log, *workers)
    assert [r[3] for r in found] == [5]


# turns: N8  # noqa: ERA001
@pytest.mark.parametrize(
    ("freeze", "tokens"),
    [("22:00:00", None), ("22:30:00", 5)],
    ids=["exactly twelve hours is no day", "twelve hours and a half is a day"],
)
def test_a_clock_back_twelve_hours_is_a_day_only_over_twelve(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, freeze: str, tokens: int | None
) -> None:
    log = "## Run 1 — 2026-11-05 21:50\n"
    log += "10:05:00 · round 1 · verdicts — conformance clean · open_blocking 0 · "
    log += f"{_NONE}\n10:00:00 · {_FAN}\n{freeze} · {_FREEZE}\n"
    found = _filled(tmp_path, monkeypatch, log, ("conformance", "06 10:02:00", 5))
    assert [r[3] for r in found] == [tokens]


# turns: N8  # noqa: ERA001
def test_a_fan_out_dated_after_the_verdicts_that_follow_it_in_the_log_opens_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    log = "## Run 1 — 2026-11-05 10:00\n" + _VERDICTS + _NONE + "\n"
    log += f"10:12:00 · {_FAN}\n10:01:00 · {_FREEZE}\n"
    found = _filled(tmp_path, monkeypatch, log, ("conformance", "10:06:00", 2))
    assert [r[3] for r in found] == [None]


# ---- a converge worker's run, placed by the status log's windows -----------------


def _workers(
    root: Path, monkeypatch: pytest.MonkeyPatch, log: str | None
) -> list[tuple[object, ...]]:
    """Return each converge worker's role, round and run the JSON of `main` holds."""
    monkeypatch.setenv("TZ", "UTC")
    repo = root / "repo"
    if log is not None:
        _log(repo, log)
    task = {"type": "system", "subtype": "task_started", "tool_use_id": "t1"}
    task["description"] = "conformance round 1"
    held = {"id": "m1", "model": "claude-sonnet-5-5", "stop_reason": None}
    held["usage"] = {"input_tokens": 1}
    said = {"type": "assistant", "parent_tool_use_id": "t1", "message": held}
    said["timestamp"] = "2026-11-05T10:05:00Z"
    text = "".join(json.dumps(line) + "\n" for line in (task, said))
    _put(repo, "0001-x", "logs/A-converge.log", text)
    _put(repo, "0001-x", "review.md", "---\nverdict: clean\n---\n")
    out = root / "site" / "page.html"
    assert review_metrics.main(["--repo", str(repo), "--out", str(out)]) == 0
    data = json.loads(out.with_name("review-metrics.json").read_text())
    return [(w["role"], w["round"], w["run"]) for w in data["workers"]]


def test_a_worker_takes_the_run_whose_window_holds_its_start(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    log = (
        "## Run 2\n"
        + _verdict("12:10:00", "conformance")
        + f"12:05:00 · {_FAN}\n12:01:00 · {_FREEZE}\n"
        + "## Run 1 — 2026-11-05 10:00\n"
        + _verdict("10:10:00", "conformance")
        + f"10:05:00 · {_FAN}\n10:01:00 · {_FREEZE}\n"
    )
    assert _workers(tmp_path, monkeypatch, log) == [("conformance", 1, 1)]


def test_a_worker_of_a_change_with_no_status_log_has_no_run(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    assert _workers(tmp_path, monkeypatch, None) == [("conformance", 1, None)]


# turns: R5  # noqa: ERA001
def test_a_worker_of_a_change_whose_status_log_is_a_folder_has_no_run(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (tmp_path / "repo" / ".minions" / "changes" / "0001-x").mkdir(parents=True)
    (tmp_path / "repo/.minions/changes/0001-x/status_log.md").mkdir()
    assert _workers(tmp_path, monkeypatch, None) == [("conformance", 1, None)]


# ---- the words a verdicts detail is read by ---------------------------------------


def _detail(root: Path, detail: str, role: str = "conformance") -> list[tuple]:
    """Return each row's role and tokens for one `verdicts` line's detail."""
    log = f"## Run 1 — 2026-11-05 10:00\n10:01:00 · round 1 · verdicts — {detail}\n"
    _log(root, log)
    return [(r["role"], r["tokens"]) for r in review_metrics.round_data(root)]


@pytest.mark.parametrize(
    "word", ["prereview", "reviewed", "Review", "presecurity", "adversarial2"]
)
def test_a_word_holding_another_roles_name_names_no_role(
    tmp_path: Path, word: str
) -> None:
    head = "conformance clean · open_blocking 0 · "
    assert _detail(tmp_path, f"{head}tokens 5 · {word}") == [("conformance", 5)]
    assert _detail(tmp_path, f"{head}tokens unavailable · {word}") == [
        ("conformance", None)
    ]


@pytest.mark.parametrize(
    ("figure", "tokens"),
    [
        # turns: S14  # noqa: ERA001
        ("mytokens 7", 7),
        ("tokens  7", None),
        ("Tokens 7", None),
        ("TOKENS 7", None),
    ],
)
def test_a_figure_needs_the_word_tokens_a_space_and_digits(
    tmp_path: Path, figure: str, tokens: int | None
) -> None:
    detail = f"conformance clean · open_blocking 0 · {figure}"
    assert _detail(tmp_path, detail) == [("conformance", tokens)]


_OLD = "review clean · security clean · "
_BOTH_GAPS = [("review", None), ("security", None)]


# era: N10  # noqa: ERA001
@pytest.mark.parametrize(
    "form",
    [
        "xtokens review 5, security 6",
        "tokens review , security 6",
        "tokens review 5, security ",
        "TOKENS REVIEW 5, SECURITY 6",
        "xtokens 5 + 6",
        "tokens  + 6",
        "TOKENS 5 + 6",
        "(review k, security 6k)",
        "(review 5k, security k)",
        "(REVIEW 5k, SECURITY 6k)",
        "xtokens 5 review, 6 security",
        "tokens  review, 6 security",
        "TOKENS 5 REVIEW, 6 SECURITY",
    ],
)
def test_a_form_of_the_old_era_must_be_written_whole(tmp_path: Path, form: str) -> None:
    assert _detail(tmp_path, _OLD + form) == _BOTH_GAPS


# era: N10  # noqa: ERA001
def test_a_form_of_the_old_era_with_a_cut_second_role_is_a_shared_figure(
    tmp_path: Path,
) -> None:
    assert _detail(tmp_path, _OLD + "tokens 5 review, 6 securit") == [("both", 5)]
    assert _detail(tmp_path, _OLD + "tokens 5 review,  security") == [("both", 5)]
    assert _detail(tmp_path, _OLD + "tokens 5 + ") == [("both", 5)]


@pytest.mark.parametrize(
    ("tail", "names"),
    [
        # turns: S14  # noqa: ERA001
        ("xecutor claude · model opus · effort high", (None, "opus", "high")),
        # turns: S14  # noqa: ERA001
        ("executor  · model opus · effort high", (None, "opus", "high")),
        # turns: S14  # noqa: ERA001
        ("executor claude · model  · effort high", ("claude", None, "high")),
        # turns: S14  # noqa: ERA001
        ("executor claude · model opus · effort ", ("claude", "opus", None)),
        ("EXECUTOR claude · MODEL opus · EFFORT high", (None, None, None)),
    ],
)
def test_a_tail_missing_a_word_names_nothing(
    tmp_path: Path, tail: str, names: tuple[str | None, ...]
) -> None:
    detail = f"conformance clean · open_blocking 0 · {tail} · tokens 5"
    _log(
        tmp_path,
        f"## Run 1 — 2026-11-05 10:00\n10:01:00 · round 1 · verdicts — {detail}\n",
    )
    assert _rows(tmp_path) == [(1, 1, "conformance", *names, 5)]


# ---- the event line's own shape ---------------------------------------------------


def _newest(root: Path, line: str) -> tuple[object, ...]:
    """Return a status log's duration and cap after `line` is its newest event."""
    log = (
        "## Run 1 — 2026-11-05 10:00\n"
        f"{line}\n"
        "10:30:00 · round 1 · done — converged in 1 round\n"
        "10:00:00 · round 1 · start — engine x\n"
    )
    found = _status(root, log)
    return found[1], found[3]


# turns: R1  # noqa: ERA001
@pytest.mark.parametrize(
    ("line", "seen"),
    [
        ("10:50:00 · halt — cap", (1800, 0)),
        ("10:50:00 · round x · halt — cap", (1800, 0)),
        ("10:50:00 · round  · halt — cap", (1800, 0)),
    ],
    ids=["no round", "a round that is no number", "an empty round"],
)
def test_an_event_may_name_no_round_or_any_word_for_it(
    tmp_path: Path, line: str, seen: tuple[int, int]
) -> None:
    assert _newest(tmp_path, line) == seen


@pytest.mark.parametrize(
    ("line", "seen"),
    [
        ("10:50:00 · round 1 · done — ", (3000, 0)),
        ("10:50:00 · round 1 ·  — nothing", (1800, 0)),
        ("10:50:00 · round 1 · wait-it — nothing", (3000, 0)),
    ],
    ids=["no detail", "no name", "a name with a hyphen"],
)
def test_an_event_needs_a_name_and_may_hold_no_detail(
    tmp_path: Path, line: str, seen: tuple[int, int]
) -> None:
    assert _newest(tmp_path, line) == seen


def test_a_verdicts_line_must_open_its_line_and_name_its_round(tmp_path: Path) -> None:
    body = "conformance clean · open_blocking 0 · tokens 9"
    log = (
        "## Run 1 — 2026-11-05 10:00\n"
        f"note 10:03:00 · round 1 · verdicts — {body}\n"
        f"10:02:00 · round  · verdicts — {body}\n"
        f"10:01:00 · verdicts — {body}\n"
        f"10:00:00 · round 1 · verdicts — {body}\n"
    )
    _log(tmp_path, log)
    assert _rows(tmp_path) == [(1, 1, "conformance", None, None, None, 9)]


# ---- what the status log's fields count -------------------------------------------


def test_only_a_verdicts_line_gives_tokens_and_the_cap_is_a_whole_number(
    tmp_path: Path,
) -> None:
    log = (
        "## Run 1 — 2026-11-05 10:00\n"
        "10:30:00 · round 2 · halt — cap reached · tokens 99\n"
        "10:20:00 · round 2 · done — converged · tokens 77\n"
        + _verdict("10:10:00", "conformance", "tokens 5")
        + "10:00:00 · round 1 · start — engine x\n"
    )
    found = _status(tmp_path, log)
    assert found == ("x", 1800, 5, 1, None)
    assert type(found[3]) is int
    assert type(_status(tmp_path, "## Run 1\n")[3]) is int


@pytest.mark.parametrize(
    "start", ["Engine x", "xengine x", "engine  x", "engine: -x", "engines x"]
)
def test_an_engine_is_the_word_engine_alone_and_a_name(
    tmp_path: Path, start: str
) -> None:
    log = f"## Run 1 — 2026-11-05 10:00\n10:00:00 · round 1 · start — {start}\n"
    assert _status(tmp_path, log)[0] is None


# turns: S14  # noqa: ERA001
def test_a_single_role_named_after_the_start_of_the_detail_shares_its_figure(
    tmp_path: Path,
) -> None:
    detail = "clean for conformance · tokens 5"
    assert _detail(tmp_path, detail) == []
    assert _detail(tmp_path, "conformance clean · tokens 5") == []


def test_a_fan_out_with_no_detail_still_opens_the_window(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    log = "## Run 1 — 2026-11-05 10:00\n" + _VERDICTS + _NONE + "\n"
    log += f"10:05:00 · round 1 · fan-out — \n10:01:00 · {_FREEZE}\n"
    found = _filled(tmp_path, monkeypatch, log, ("conformance", "10:06:00", 3))
    assert [r[3] for r in found] == [3]


# turns: N8  # noqa: ERA001
def test_an_event_with_no_name_still_carries_the_clock_for_the_next_one(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    log = "## Run 1 — 2026-11-05 10:00\n" + _VERDICTS + _NONE + "\n"
    log += f"23:00:00 · round 1 ·  — nothing\n10:05:00 · {_FAN}\n10:01:00 · {_FREEZE}\n"
    found = _filled(tmp_path, monkeypatch, log, ("conformance", "06 10:05:00", 3))
    assert [r[3] for r in found] == [None]


# turns: new — an undated heading gives no moments
def test_a_heading_of_the_bare_word_run_is_a_run_with_no_number(
    tmp_path: Path,
) -> None:
    log = "## Run\n" + _verdict("10:30:00", "conformance", "tokens 4")
    log += "10:00:00 · round 1 · start — engine x\n"
    assert [(r[0], r[-1]) for r in _held(tmp_path, log)] == [(None, 4)]
    assert _record(tmp_path)["duration"] == 1800
    # The same words under a heading that is no heading make no run at all.
    assert _status(tmp_path, "see ## Run 5\n" + log.split("\n", 1)[1])[1] is None


# turns: R3  # noqa: ERA001
@pytest.mark.parametrize(
    "heading",
    [
        "## Run x ## Run 5 — 2026-11-05 10:00",
        "## Run  — 2026-11-05 10:00",
        "## Run 1 — 12026-11-05 10:00",
    ],
    ids=["a number late", "no number", "five digits of year"],
)
def test_a_heading_dates_its_round_only_by_its_own_number_and_date(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, heading: str
) -> None:
    log = heading + "\n" + _VERDICTS + _NONE + "\n"
    log += f"10:05:00 · {_FAN}\n10:01:00 · {_FREEZE}\n"
    found = _filled(tmp_path, monkeypatch, log, ("conformance", "10:06:00", 3))
    assert [r[3] for r in found] == [None]


def test_a_heading_with_an_instant_dates_its_window_whatever_follows_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    log = "## Run 1 — 2026-11-05 10:00:00 x\n" + _VERDICTS + _NONE + "\n"
    log += f"10:05:00 · {_FAN}\n10:01:00 · {_FREEZE}\n"
    found = _filled(tmp_path, monkeypatch, log, ("conformance", "10:06:00", 3))
    assert [r[3] for r in found] == [3]


def test_a_round_fanned_out_twice_opens_at_the_freeze_before_the_last(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    log = "## Run 1 — 2026-11-05 10:00\n"
    log += _verdict("10:30:00", "conformance")
    log += f"10:25:00 · {_FAN}\n10:20:00 · {_FREEZE}\n"
    log += f"10:05:00 · {_FAN}\n10:01:00 · {_FREEZE}\n"
    workers = [
        ("conformance", at, 1 << n) for n, at in enumerate(("10:03:00", "10:22:00"))
    ]
    found = _filled(tmp_path, monkeypatch, log, *workers)
    assert [r[3] for r in found] == [2]


def test_only_a_start_event_names_the_engine_a_halt_the_cap_and_a_done_the_cards(
    tmp_path: Path,
) -> None:
    log = (
        "## Run 1 — 2026-11-05 10:00\n"
        "10:50:00 · round 3 · done — under the cap · engine z\n"
        "10:40:00 · round 3 · halt — 9 cards to backlog\n"
        "10:30:00 · round 2 · start — switched\n"
        "10:20:00 · round 2 · halt — reached engine y\n"
        "10:10:00 · round 1 · done — 2 cards to debt\n"
        "10:00:00 · round 1 · start — engine x\n"
    )
    assert _status(tmp_path, log) == ("x", 3000, None, 0, 2)


def _runs(root: Path, *runs: tuple[str, str]) -> object:
    """Return the executor named for the role by logs of runs, newest first."""
    log = ""
    for n, (heading, executor) in enumerate(runs):
        tail = f"executor {executor} · model m · effort low · "
        log += f"## Run {heading}\n" + _verdict(
            f"{12 - n}:00:00", "conformance", "tokens 1", 1, tail
        )
    return _executors(root, log)


def test_a_round_1_line_naming_no_executor_leaves_the_choice_to_the_others(
    tmp_path: Path,
) -> None:
    log = (
        "## Run 2 — 2026-11-05 11:00\n"
        + _verdict(
            "11:00:00",
            "conformance",
            "tokens 1",
            1,
            "executor codex · model m · effort low · ",
        )
        + "## Run 1 — 2026-11-05 10:00\n"
        + _verdict("10:00:00", "conformance", "tokens 1", 1)
    )
    assert _executors(tmp_path, log) == [("conformance", "codex")]


@pytest.mark.parametrize(
    ("headings", "want"),
    [
        (("1", "—", "2"), "b"),
        (("0", "—"), "a"),
        (("2", "1", "3"), "b"),
    ],
)
def test_the_oldest_run_is_the_lowest_number_and_a_run_with_none_is_zero(
    tmp_path: Path, headings: tuple[str, ...], want: str
) -> None:
    names = ["a", "b", "c"]
    runs = [(h, names[n]) for n, h in enumerate(headings)]
    assert _runs(tmp_path, *runs) == [("conformance", want)]
