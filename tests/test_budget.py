"""Pin the run's budget: each Claude worker's cost summed, and past `run_usd` no spawn.

The whole-version cases drive the fake worker with `FAKE_COST` and `run_usd` under one
worker's cost. Why: 0182-cloud-line design D29, D30, Tests.
"""

import json
from pathlib import Path

import pytest
from conduct_load import conduct as _conduct
from mflib import workerlog
from test_conduct import (
    _calls,
    _idle_machine,  # noqa: F401  (a fixture)
    _log,
    _main,
    _no_codex_sessions,  # noqa: F401  (a fixture)
    _primary,
    _sandbox,  # noqa: F401  (a fixture)
    _ship_toml,
    _uv_sync,  # noqa: F401  (a fixture)
    _version,
    fake,  # noqa: F401  (a fixture)
    ps,  # noqa: F401  (a fixture)
)

_SPENT = "budget — spent $1.00 of run_usd $0.50"
# Each worker is the fake; its calls land in `calls.txt` of the test's folder.
pytestmark = pytest.mark.usefixtures("fake")


def _events(path: Path, *events: dict[str, object]) -> Path:
    path.write_text("".join(f"{json.dumps(event)}\n" for event in events))
    return path


def test_cost_of_reads_the_last_result_event(tmp_path: Path) -> None:
    cost_of = workerlog.cost_of
    log = _events(
        tmp_path / "claude.log",
        {"type": "system", "subtype": "init"},
        {"type": "result", "total_cost_usd": 0.25},
        {"type": "assistant", "total_cost_usd": 9},
        {"type": "result", "total_cost_usd": 1.5},
    )
    with log.open("a") as more:
        more.write('{"type": "result", "total_cost_usd": \n')
        more.write('{"type": "result", "total_cost_usd": true}\n')
        more.write('{"type": "result", "total_cost_usd": "7"}\n')
        more.write('{"type": "result", "total_cost_usd": NaN}\n')
        more.write('["total_cost_usd"]\n')
        # A negative cost lowers no sum, and an integer past a float's range is no cost.
        more.write('{"type": "result", "total_cost_usd": -1000000000}\n')
        more.write('{"type": "result", "total_cost_usd": ' + "9" * 400 + "}\n")

    # mutant: take the first `result` event, or any event's cost
    assert cost_of(log) == 1.5
    assert cost_of(_events(tmp_path / "none.log", {"type": "result"})) == 0.0


def test_a_codex_log_costs_nothing(tmp_path: Path) -> None:
    log = _events(
        tmp_path / "codex.log",
        {"type": "mf.spawn", "executor": "codex", "model": None, "effort": None},
        {"type": "thread.started", "thread_id": "abc-123"},
        {"type": "turn.completed", "usage": {"input_tokens": 9, "output_tokens": 1}},
    )

    assert workerlog.cost_of(log) == 0.0


def test_cause_of_names_a_budget_halt() -> None:
    cause_of = _conduct()["cause_of"]

    assert cause_of("0001-a", _SPENT) == "budget"
    assert cause_of("run", _SPENT) == "budget"
    # The budget's row comes before the probe's, which a probe's halt would match.
    assert cause_of("run", f"probe — {_SPENT}") == "budget"
    assert cause_of("run", "probe — budget is not on PATH") == "probe"


def _over(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    run_usd: str,
    progress: str,
) -> tuple[list[str], list[str]]:
    """Run a version whose every worker costs $1 under `run_usd`; return calls, log."""
    monkeypatch.setenv("FAKE_COST", "1")
    _ship_toml(f"[budget]\nrun_usd = {run_usd}\n")
    root = _primary(tmp_path)
    _version(root, "0001-todo", progress)
    conduct = _conduct()

    said = _main(conduct, root, "run", "--executor", "claude", monkeypatch=monkeypatch)

    assert said == 1
    return _calls(tmp_path / "calls.txt"), _log(root)


@pytest.mark.slow
def test_a_run_past_the_cap_starts_no_worker(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls, lines = _over(tmp_path, monkeypatch, "0.5", "- [ ] 1 — One\n")

    # The probe ran and finished; the build it would have spawned did not start.
    assert calls == ["probe"]
    spawns = [line for line in lines if " · spawn — " in line]
    assert [line.split(" · ", 2)[2] for line in spawns] == [
        "spawn — probe · model default · load 0.0"
    ]
    assert any(" · run · finish — probe · exit 0 · " in line for line in lines)


@pytest.mark.slow
def test_the_budget_halt_ends_cause_budget(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _, lines = _over(tmp_path, monkeypatch, "0.5", "- [ ] 1 — One\n")

    halts = [line.split(" · ", 1)[1] for line in lines if " · halt — " in line]
    # The first trip halts the run once; the version halts with the same text.
    assert halts[:2] == [
        f"run · halt — {_SPENT} · cause budget",
        f"0001-todo · halt — {_SPENT} · cause budget",
    ]
    assert [line for line in halts if line.startswith("run · ")][:-1] == [halts[0]]
    # The closing line carries no cause.
    assert " · cause " not in halts[-1]
    assert halts[-1].startswith("run · halt — halted")


@pytest.mark.slow
def test_an_over_in_converge_halts_its_version(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # The probe and the build's close spend $2: converge's first checker is refused.
    calls, lines = _over(tmp_path, monkeypatch, "2", "- [x] 1 — One\n")

    assert calls == ["probe", "build 0001-todo with phase=close"]
    spent = "budget — spent $2.00 of run_usd $2.00"
    assert any(
        line.endswith(f" · 0001-todo · halt — {spent} · cause budget") for line in lines
    )
    converge = [line for line in lines if " — converge · script" in line]
    assert [line.split(" · ", 2)[2].split(" — ")[0] for line in converge] == ["spawn"]
