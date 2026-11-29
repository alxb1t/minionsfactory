"""Pins of how review-metrics reads run logs, recorded repos and layouts.

A `# turns:` line names the row where the shared side reads the input differently.
"""

import importlib.util
import json
import os
from pathlib import Path
from types import ModuleType

import pytest
from mflib import layout

_ROOT = Path(__file__).resolve().parent.parent
_SCRIPT = _ROOT / "skills" / "mf-review-metrics" / "scripts" / "review_metrics.py"


def _load(path: Path) -> ModuleType:
    spec = importlib.util.spec_from_file_location("review_metrics_runs", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


review_metrics = _load(_SCRIPT)


@pytest.fixture(autouse=True)
def _no_codex_sessions(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Read Codex sessions from an empty folder, never the operator's."""
    monkeypatch.setenv("CODEX_HOME", str(tmp_path / "codex-home"))
    monkeypatch.setenv("TZ", "UTC")


def _put(path: Path, *lines: object) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = "".join(
        (line if isinstance(line, str) else json.dumps(line)) + "\n" for line in lines
    )
    path.write_text(text, encoding="utf-8")
    return path


def _front(verdict: str = "clean") -> str:
    return f"---\nverdict: {verdict}\nreviewed: 2026-10-01\nround: 1\n---\n\n"


def _runs(repo: Path, name: str, *lines: str) -> Path:
    return _put(repo / ".minions" / "runs" / name, *lines)


def _changes(repo: Path) -> list[str]:
    return sorted(str(record["change"]) for record in review_metrics.read_repo(repo))


def _config(tmp_path: Path, *repos: Path) -> Path:
    config = tmp_path / "config.toml"
    named = ", ".join(f'"{repo}"' for repo in repos)
    config.write_text(f'repos = [{named}]\nout = "page.html"\n', encoding="utf-8")
    return config


def _recorded(tmp_path: Path, content: bytes) -> list[Path]:
    """Return the repos `settings` reads when the record holds `content`."""
    named = tmp_path / "named"
    (named / ".minions").mkdir(parents=True, exist_ok=True)
    record = layout.repos_file()
    record.parent.mkdir(parents=True, exist_ok=True)
    record.write_bytes(content)
    repos, _ = review_metrics.settings(_config(tmp_path, named), [], None)
    return [repo for repo in repos if repo != named.resolve()]


def _result(cost: float, turns: int, ms: int) -> dict[str, object]:
    return {
        "type": "result",
        "total_cost_usd": cost,
        "num_turns": turns,
        "duration_ms": ms,
        "modelUsage": {"m": {"inputTokens": 10}},
    }


def _stamp(clock: str) -> str:
    return f"2026-11-05T{clock}Z"


def _bookings(
    tmp_path: Path,
    logs: dict[str, list[str]],
    clocks: list[str],
    raw: dict[str, bytes] | None = None,
) -> dict[str | None, list[int]]:
    """Return, per change, which messages book to it; message `n` is at `clocks[n]`.

    A message outside every mark books to `None`.
    """
    repo = tmp_path / "repo"
    for name, lines in logs.items():
        _runs(repo, name, *lines)
    (repo / ".minions" / "runs").mkdir(parents=True, exist_ok=True)
    for name, content in (raw or {}).items():
        (repo / ".minions" / "runs" / name).write_bytes(content)
    messages = [
        {
            "type": "assistant",
            "timestamp": clock if "T" in clock else _stamp(clock),
            "message": {
                "id": f"m{n}",
                "model": "claude-sonnet-5-5",
                "usage": {"input_tokens": 2**n},
            },
        }
        for n, clock in enumerate(clocks)
    ]
    marker = {
        "type": "assistant",
        "timestamp": _stamp("00:00:00"),
        "message": {
            "id": "msg-t",
            "content": [
                {
                    "type": "tool_use",
                    "id": "t",
                    "name": "Bash",
                    "input": {"command": "conduct.py status"},
                }
            ],
        },
    }
    _put(tmp_path / "sessions" / "s.jsonl", marker, *messages)
    rows = review_metrics.booked([repo], [tmp_path / "sessions"])
    return {
        row["change"]: [n for n in range(len(clocks)) if int(row["tokens"]) >> n & 1]
        for row in rows
        if row["station"] == "operator" and row["tokens"]
    }


def test_a_record_of_paths_names_the_repos_that_hold_a_minions_folder(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    padded, plain, bare, flagged, aside = (
        tmp_path / name for name in ("padded", "plain", "bare", "flagged", "aside")
    )
    for repo in (padded, plain, aside):
        (repo / ".minions").mkdir(parents=True)
    bare.mkdir()
    (flagged / ".minions").parent.mkdir()
    (flagged / ".minions").write_text("a file, no folder", encoding="utf-8")
    (tmp_path / "elsewhere").mkdir()
    (tmp_path / "elsewhere" / "link").symlink_to(plain)
    monkeypatch.chdir(aside)
    content = (
        f"  {padded}  \n\t\n\n   \n{plain}\n{bare}\n{flagged}\n"
        f"{tmp_path}/elsewhere/../plain\n{tmp_path}/elsewhere/link\n{tmp_path}/gone\n"
    )

    found = _recorded(tmp_path, content.encode())

    assert found == [padded.resolve(), plain.resolve()]


def test_a_record_of_relative_paths_reads_them_from_the_working_folder(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (tmp_path / "here" / "one" / ".minions").mkdir(parents=True)
    monkeypatch.chdir(tmp_path / "here")

    found = _recorded(tmp_path, b"one\n./one\n../here/one\n")

    assert found == [(tmp_path / "here" / "one").resolve()]


def test_no_record_names_no_repo_beyond_the_config(tmp_path: Path) -> None:
    named = tmp_path / "named"
    (named / ".minions").mkdir(parents=True)

    repos, _ = review_metrics.settings(_config(tmp_path, named), [], None)

    assert repos == [named.resolve()]


# turns: R14  # noqa: ERA001
def test_a_record_with_a_bad_byte_is_read_past_it(tmp_path: Path) -> None:
    good = tmp_path / "good"
    (good / ".minions").mkdir(parents=True)

    found = _recorded(tmp_path, b"\xff junk\n" + str(good).encode() + b"\n")

    assert found == []


# turns: R14  # noqa: ERA001
def test_a_record_that_is_a_folder_names_nothing(tmp_path: Path) -> None:
    named = tmp_path / "named"
    (named / ".minions").mkdir(parents=True)
    record = layout.repos_file()
    record.mkdir(parents=True)

    repos, _ = review_metrics.settings(_config(tmp_path, named), [], None)

    assert repos == [named.resolve()]


# turns: R14  # noqa: ERA001
def test_a_record_that_is_a_link_is_read(tmp_path: Path) -> None:
    named, good = tmp_path / "named", tmp_path / "good"
    for repo in (named, good):
        (repo / ".minions").mkdir(parents=True)
    real = tmp_path / "real-record"
    real.write_text(f"{good}\n", encoding="utf-8")
    record = layout.repos_file()
    record.parent.mkdir(parents=True)
    record.symlink_to(real)

    repos, _ = review_metrics.settings(_config(tmp_path, named), [], None)

    assert repos == [named.resolve()]


# turns: R14  # noqa: ERA001
def test_a_record_nobody_can_read_names_nothing(tmp_path: Path) -> None:
    named = tmp_path / "named"
    (named / ".minions").mkdir(parents=True)
    other = tmp_path / "other"
    (other / ".minions").mkdir(parents=True)
    record = layout.repos_file()
    record.parent.mkdir(parents=True)
    record.write_text(f"{other}\n", encoding="utf-8")
    record.chmod(0)
    try:
        if os.access(record, os.R_OK):
            pytest.skip("the record can be read despite mode 0")
        repos, _ = review_metrics.settings(_config(tmp_path, named), [], None)
    finally:
        record.chmod(0o600)

    assert repos == [named.resolve()]


# era: R16  # noqa: ERA001
def test_each_file_of_a_change_folder_alone_makes_the_change(tmp_path: Path) -> None:
    names = ("conformance", "adversarial", "review", "security", "status_log")
    for n, name in enumerate(names):
        folder = tmp_path / ".minions" / "changes" / f"000{n}-{name[:3]}"
        _put(folder / f"{name}.md", _front())
    # A folder with other files, or none of the five as a file, is no change.
    _put(tmp_path / ".minions" / "changes" / "0007-logs" / "logs" / "a.log", "x")
    _put(tmp_path / ".minions" / "changes" / "0008-done" / "build.done", "x")
    (tmp_path / ".minions" / "changes" / "0009-dir" / "review.md").mkdir(parents=True)
    (tmp_path / ".minions" / "changes" / "0010-dir" / "status_log.md").mkdir(
        parents=True
    )
    (tmp_path / ".minions" / "changes" / "0011-dir" / "security.md").mkdir(parents=True)

    assert _changes(tmp_path) == [
        "0000-con",
        "0001-adv",
        "0002-rev",
        "0003-sec",
        "0004-sta",
    ]


# era: R16  # noqa: ERA001
def test_an_old_findings_folder_names_a_change_by_three_file_names(
    tmp_path: Path,
) -> None:
    old = tmp_path / ".minions" / "findings"
    for name in ("0001-a_review", "0002-b_security", "0003-c_status_log"):
        _put(old / f"{name}.md", _front())
    # The checkers' new names, other endings, other case and an empty id are none.
    for name in (
        "0004-d_conformance.md",
        "0005-e_adversarial.md",
        "0006-f_REVIEW.md",
        "0007-g_Security.md",
        "0008-h_status_log.md.md",
        "0009-i_review.md.md",
        "0010-j_reviewmd",
        "0011-k_.md",
        "_review.md",
        "_status_log.md",
        "notes.md",
    ):
        _put(old / name, _front())

    assert _changes(tmp_path) == ["0001-a", "0002-b", "0003-c"]


# era: R16  # noqa: ERA001
def test_a_changes_path_that_is_a_file_leaves_the_old_findings_read(
    tmp_path: Path,
) -> None:
    _put(tmp_path / ".minions" / "changes", "a file where the folder should be")
    _put(tmp_path / ".minions" / "findings" / "0001-a_review.md", _front())

    assert _changes(tmp_path) == ["0001-a"]


# era: R16  # noqa: ERA001
def test_a_checker_file_that_is_a_folder_leaves_the_old_name_read(
    tmp_path: Path,
) -> None:
    folder = tmp_path / ".minions" / "changes" / "0001-a"
    (folder / "conformance.md").mkdir(parents=True)
    (folder / "adversarial.md").mkdir()
    _put(folder / "review.md", _front("changes-requested"))
    _put(folder / "security.md", _front("clean"))

    (record,) = review_metrics.read_repo(tmp_path)

    assert (record["change"], record["reviewed"], record["rounds"]) == (
        "0001-a",
        "2026-10-01",
        1,
    )
    assert [(r["role"], r["findings"]) for r in record["roles"]] == [
        ("review", None),
        ("security", 0),
    ]


def _spawns(repo: Path, change: str) -> dict[str, object]:
    record = next(r for r in review_metrics.read_repo(repo) if r["change"] == change)
    return {
        key.removeprefix("spawns_"): value
        for key, value in record.items()
        if key.startswith("spawns_") and value
    }


# era: R16  # noqa: ERA001
def test_a_spawn_line_counts_for_its_change_and_its_station_alone(
    tmp_path: Path,
) -> None:
    for change in ("0050-x", "0050-xy", "0050.x"):
        _put(tmp_path / ".minions" / "changes" / change / "review.md", _front())
    _runs(
        tmp_path,
        "20261105-100000.md",
        "10:00:00 · run · start — executor claude",
        "10:00:01 · 0050-x · spawn — converge · model m",
        "10:00:02 · 0050-x · spawn — converge",
        "10:00:03 · 0050-xy · spawn — converge · model m",
        "10:00:04 · 0050-x · spawn — converge-x · model m",
        "10:00:05 · 0050-x · spawn — converge-conformance · model m",
        "10:00:06 · 0050-x · spawn — build · phase 1 · model m",
        "x 10:00:07 · 0050-x · spawn — rescue",
        "10:00:08 · 0050-x · SPAWN — cut",
        "10:00:09 · 0050-x · spawn — cut · model m",
        "10:00:10 · 0050-x · spawn —  integrate",
        "10:00:11 · 0050-x · finish — build · exit 0 · 3s",
        "10:00:12 · 0050-x · spawn — supervise",
        "10:00:13 · 0050.x · spawn — release",
        "10:00:14 · 0050xx · spawn — release",
        "10:00:15 · 0050-x · spawn — release-x",
    )
    # A bad byte in a run log is read past.
    (tmp_path / ".minions" / "runs" / "20261105-110000.md").write_bytes(
        b"11:00:00 \xc2\xb7 0050-x \xc2\xb7 spawn \xe2\x80\x94 converge\n\xff\xfe\n"
        b"11:00:01 \xc2\xb7 0050-x \xc2\xb7 spawn \xe2\x80\x94 converge-adversarial\n"
    )

    assert _spawns(tmp_path, "0050-x") == {
        "build": 1,
        "converge": 3,
        "converge-adversarial": 1,
        "converge-conformance": 1,
        "cut": 1,
        "supervise": 1,
    }
    assert _spawns(tmp_path, "0050-xy") == {"converge": 1}
    assert _spawns(tmp_path, "0050.x") == {"release": 1}


def _phases(repo: Path, change: str) -> list[tuple[object, object, object]]:
    record = next(r for r in review_metrics.read_repo(repo) if r["change"] == change)
    return [(row["phase"], row["dollars"], row["turns"]) for row in record["phases"]]


# era: R16  # noqa: ERA001
def test_a_build_log_takes_its_phase_from_the_spawn_line_of_its_stamp(
    tmp_path: Path,
) -> None:
    _put(tmp_path / ".minions" / "changes" / "0050-x" / "review.md", _front())
    logs = tmp_path / ".minions" / "changes" / "0050-x" / "logs"
    for name, cost in (
        ("20261105-100000-build.log", 1.0),
        ("20261105-100000-build-2.log", 2.0),
        ("20261105-100000-build-3.log", 3.0),
        ("20261105-100000-build-4.log", 4.0),
        ("20261105-100000-build-2x.log", 5.0),
        ("20261105-110000-build.log", 6.0),
        ("20261105-120000-build.log", 7.0),
    ):
        _put(logs / name, _result(cost, 1, 1000))
    _runs(
        tmp_path,
        "20261105-100000.md",
        "10:00:00 · 0050-x · spawn — build · phase 1 · model m",
        "10:00:01 · 0050-xy · spawn — build · phase 9 · model m",
        "10:00:02 · 0050-x · spawn — build · close · model m",
        "10:00:03 · 0050-x · spawn — build",
        "x 10:00:04 · 0050-x · spawn — build · repair",
        "10:00:05 · 0050-x · spawn — build · phase 12 · model m",
        "10:00:06 · 0050-x · spawn — rescue · phase 3",
    )
    _runs(
        tmp_path,
        "20261105-110000.md",
        "11:00:00 · 0050-x · spawn — build · repair",
    )

    assert _phases(tmp_path, "0050-x") == [
        ("phase 1", 1.0, 1),
        ("repair", 6.0, 1),
        (None, 7.0, 1),
        ("close", 2.0, 1),
        ("phase 1", 5.0, 1),
        (None, 3.0, 1),
        ("phase 12", 4.0, 1),
    ]


# era: R16  # noqa: ERA001
def test_a_build_log_of_an_unmoved_change_takes_its_phase_from_its_folders_stamp(
    tmp_path: Path,
) -> None:
    _put(tmp_path / ".minions" / "findings" / "0060-y_review.md", _front())
    for stamp, name, cost in (
        ("20261105-100000", "0060-y_build.log", 1.0),
        ("20261105-100000", "0060-y_build-2.log", 2.0),
        ("20261105-110000", "0060-y_build.log", 3.0),
        ("20261105-120000", "0060-y_build.log", 4.0),
    ):
        _put(tmp_path / ".minions" / "runs" / stamp / name, _result(cost, 2, 1000))
    _runs(
        tmp_path,
        "20261105-100000.md",
        "10:00:00 · 0060-y · spawn — build · phase 4 · model m",
        "10:01:00 · 0060-y · spawn — build · repair · model m",
    )
    _runs(tmp_path, "20261105-110000.md", "11:00:00 · 0060-y · spawn — build · close")

    assert _phases(tmp_path, "0060-y") == [
        ("phase 4", 1.0, 2),
        ("repair", 2.0, 2),
        ("close", 3.0, 2),
        (None, 4.0, 2),
    ]


# turns: R13  # noqa: ERA001
def test_only_a_line_of_the_log_shape_marks_a_change(tmp_path: Path) -> None:
    lines = [
        "10:00:00 · 0001-aa · spawn — build · model m",
        "x 10:01:00 · 0002-bb · spawn — build",
        "10:02:00 · 0003-cc · — build",
        "10:03:00 · 0004-dd_x · spawn — build",
        "10:04:00 · x0005-ee · spawn — build",
        "10:05:00 · 0006-FF · spawn — build",
        "10:06:00 · 006-gg · spawn — build",
        "10:07:00 · 00007-hh · spawn — build",
        "10:08:00 · 0008- · spawn — build",
        "10:09:00 · 0009-ii- · spawn — build",
        "10:10:00 · 0010-jj · SPAWN — build",
        "10:11:00 · 0011-kk · spawn — build",
        "10:12:00 · 0012-ll · removed",
        "10:13:00 · 0013-mm · removed — a worktree",
        "10:14:00 · 0014-nn · converge skipped — plan",
        "10:15:00 · 0015-oo ·  spawn — build",
        "10:16 · 0016-pp · spawn — build",
        "10:17:00 · run · start — executor claude",
        "  10:18:00 · 0018-rr · spawn — build",
    ]
    clocks = [f"10:{minute:02d}:30" for minute in range(len(lines))]

    booked = _bookings(tmp_path, {"20261105-100000.md": lines}, clocks)

    assert booked == {
        None: [13],
        "0001-aa": list(range(9)),
        "0009-ii-": [9],
        "0010-jj": [10],
        "0011-kk": [11, 12],
        "0014-nn": [14, 15, 16, 17, 18],
    }


# turns: N7  # noqa: ERA001
def test_a_clock_stepping_back_over_half_a_day_marks_the_next_day(
    tmp_path: Path,
) -> None:
    lines = [
        "20:00:00 · 0001-aa · spawn — build",
        "02:00:00 · 0002-bb · spawn — build",
        "03:00:00 · 0003-cc · spawn — build",
        "25:61:61 · 0004-dd · spawn — build",
        "04:00:00 · 0005-ee · spawn — build",
        "18:00:00 · 0006-ff · spawn — build",
        "05:00:00 · 0007-gg · spawn — build",
        "06:00:00 · 0008-hh · spawn — build",
    ]
    clocks = [
        "2026-11-05T20:30:00Z",
        "2026-11-06T02:30:00Z",
        "2026-11-06T03:30:00Z",
        "2026-11-06T03:45:00Z",
        "2026-11-06T04:30:00Z",
        "2026-11-06T18:30:00Z",
        "2026-11-07T05:30:00Z",
        "2026-11-07T06:30:00Z",
    ]

    booked = _bookings(tmp_path, {"20261105-200000.md": lines}, clocks)

    assert booked == {
        "0001-aa": [0],
        "0002-bb": [1],
        "0003-cc": [2, 3],
        "0005-ee": [4],
        "0006-ff": [5],
        "0007-gg": [6],
        "0008-hh": [7],
    }


def test_a_clock_stepping_back_by_exactly_half_a_day_stays_on_its_day(
    tmp_path: Path,
) -> None:
    lines = [
        "12:00:00 · 0001-aa · spawn — build",
        "00:00:00 · 0002-bb · spawn — build",
        "00:30:00 · 0003-cc · spawn — build",
    ]
    clocks = [
        "2026-11-05T00:15:00Z",
        "2026-11-05T00:45:00Z",
        "2026-11-05T12:30:00Z",
        "2026-11-06T00:15:00Z",
    ]

    booked = _bookings(tmp_path, {"20261105-100000.md": lines}, clocks)

    assert booked == {"0002-bb": [0], "0003-cc": [1], "0001-aa": [2, 3]}


def test_a_clock_stepping_back_by_under_half_a_day_stays_on_its_day(
    tmp_path: Path,
) -> None:
    lines = [
        "10:00:00 · 0003-cc · spawn — build",
        "09:00:00 · 0004-dd · spawn — build",
        "11:00:00 · 0005-ee · spawn — build",
        "23:00:00 · 0006-ff · spawn — build",
        "11:30:00 · 0007-gg · spawn — build",
    ]
    clocks = [
        "2026-11-06T09:30:00Z",
        "2026-11-06T10:30:00Z",
        "2026-11-06T11:15:00Z",
        "2026-11-06T11:45:00Z",
        "2026-11-06T23:30:00Z",
        "2026-11-07T11:45:00Z",
    ]

    booked = _bookings(tmp_path, {"20261106-100000.md": lines}, clocks)

    assert booked == {
        "0004-dd": [0],
        "0003-cc": [1],
        "0005-ee": [2],
        "0007-gg": [3],
        "0006-ff": [4, 5],
    }


def test_a_message_between_two_marks_an_hour_apart_backwards_is_booked_by_time(
    tmp_path: Path,
) -> None:
    lines = [
        "10:00:00 · 0001-aa · spawn — build",
        "09:00:00 · 0002-bb · spawn — build",
    ]
    clocks = [
        "2026-11-05T08:30:00Z",
        "2026-11-05T09:30:00Z",
        "2026-11-05T10:30:00Z",
    ]

    booked = _bookings(tmp_path, {"20261105-100000.md": lines}, clocks)

    assert booked == {None: [0], "0002-bb": [1], "0001-aa": [2]}


# turns: N7  # noqa: ERA001
def test_the_first_clock_of_a_log_is_on_the_day_of_its_stamp(tmp_path: Path) -> None:
    lines = [
        "10:00:00 · 0006-ff · spawn — build",
        "11:00:00 · 0007-gg · spawn — build",
    ]
    clocks = [
        "2026-11-07T10:30:00Z",
        "2026-11-07T11:30:00Z",
        "2026-11-08T10:30:00Z",
    ]

    booked = _bookings(tmp_path, {"20261107-230000.md": lines}, clocks)

    assert booked == {None: [0, 1], "0006-ff": [2]}


# turns: R12  # noqa: ERA001
def test_marks_at_one_second_book_to_the_log_last_in_name_order(
    tmp_path: Path,
) -> None:
    names = ["20261105-100000.md"] + [
        f"20261105-100000-{n}.md" for n in (10, 2, 3, 4, 5, 6, 7, 8, 9)
    ]
    logs = {
        name: [f"10:00:00 · {n:04d}-aa · spawn — build"]
        for n, name in reversed(list(enumerate(names, 1)))
    }

    booked = _bookings(tmp_path, logs, ["10:00:30"])

    assert booked == {"0002-aa": [0]}


def test_a_bad_byte_in_a_run_log_is_read_past_by_the_marks(tmp_path: Path) -> None:
    raw = {
        "20261105-100000.md": (
            "10:00:00 · 0001-aa · spawn — build\n".encode()
            + b"\xff\xfe bad \xc3\n"
            + "10:05:00 · 0002-bb · spawn — build\n".encode()
        )
    }

    booked = _bookings(tmp_path, {}, ["10:00:30", "10:05:30"], raw)

    assert booked == {"0001-aa": [0], "0002-bb": [1]}


# era: R16  # noqa: ERA001
def test_a_phase_is_named_by_the_spawn_lines_of_its_own_change_id(
    tmp_path: Path,
) -> None:
    for change in ("0050.x", "0050-x"):
        _put(tmp_path / ".minions" / "changes" / change / "review.md", _front())
    logs = tmp_path / ".minions" / "changes" / "0050.x" / "logs"
    _put(logs / "20261105-100000-build.log", _result(1.0, 1, 1000))
    _put(logs / "20261105-110000-build.log", _result(2.0, 1, 1000))
    _runs(
        tmp_path,
        "20261105-100000.md",
        "10:00:00 · 0050-x · spawn — build · phase 7 · model m",
        "10:00:01 · 0050.x · spawn — build · phase 1 · model m",
    )
    # A bad byte in a run log is read past.
    (tmp_path / ".minions" / "runs" / "20261105-110000.md").write_bytes(
        b"\xff\n11:00:00 \xc2\xb7 0050.x \xc2\xb7 spawn \xe2\x80\x94 build"
        b" \xc2\xb7 close\n"
    )

    assert _phases(tmp_path, "0050.x") == [("phase 1", 1.0, 1), ("close", 2.0, 1)]
