"""Pin the readers of a worker's log on literal logs of each format.

Each case spells the log as a literal and passes on the readers as they stand.
Why: 0187-worker-logs design D5.
"""

import json
import os
import time
from collections.abc import Callable
from pathlib import Path

import pytest
from conduct_load import conduct as _conduct
from mflib import platform

_REFUSED = f"rm: ~/x: {platform.REFUSALS[platform.OS]}"
_DENIAL_TEXTS = (
    "Permission to use Read has been denied.",
    "Bash needs approval before it runs.",
    "Read of ~/.ssh/key was denied by your permission settings.",
)


def _events(path: Path, *events: object) -> Path:
    """Write each event as a JSON line, and each string as the raw line it is."""
    path.write_text(
        "".join(f"{e if isinstance(e, str) else json.dumps(e)}\n" for e in events)
    )
    return path


def _use(name: str, key: str, value: str, ident: str = "u1") -> dict[str, object]:
    block = {"type": "tool_use", "id": ident, "name": name, "input": {key: value}}
    return {"type": "assistant", "message": {"content": [block]}}


def _result(
    content: object, ident: str = "u1", error: bool = True
) -> dict[str, object]:
    block = {
        "type": "tool_result",
        "tool_use_id": ident,
        "is_error": error,
        "content": content,
    }
    return {"type": "user", "message": {"content": [block]}}


def _command(code: int, output: str) -> dict[str, object]:
    item = {
        "type": "command_execution",
        "command": "rm -rf ~/x",
        "aggregated_output": output,
        "exit_code": code,
        "status": "failed",
    }
    return {"type": "item.completed", "item": item}


def _failed(message: str) -> dict[str, object]:
    return {"type": "turn.failed", "error": {"message": message}}


def _stopped(text: str) -> dict[str, object]:
    return {
        "type": "result",
        "is_error": True,
        "api_error_status": 429,
        "result": text,
    }


def test_constants() -> None:
    conduct = _conduct()

    assert conduct["HEADROOM"] == 90
    assert conduct["WINDOWS"] == {"primary": "5-hour", "secondary": "weekly"}
    assert conduct["MISSING"] == "No such tool available"
    assert conduct["DENIALS"] == (
        "has been denied",
        "needs approval",
        "denied by your permission settings",
    )


@pytest.mark.parametrize("text", _DENIAL_TEXTS)
def test_denials_claude_names_the_use(tmp_path: Path, text: str) -> None:
    denials = _conduct()["denials"]
    log = _events(
        tmp_path / "claude.log", _use("Read", "file_path", "~/.ssh/key"), _result(text)
    )

    assert denials(log) == ["Read(~/.ssh/key)"]


def test_denials_claude_reads_each_shape_of_a_result(tmp_path: Path) -> None:
    denials = _conduct()["denials"]
    text = _DENIAL_TEXTS[0]
    log = tmp_path / "claude.log"

    # A use is named by its command, pattern or nothing; a result with no use, by text.
    _events(log, _use("Bash", "command", "rm -rf build"), _result(text))
    assert denials(log) == ["Bash(rm -rf build)"]
    _events(log, _use("Grep", "pattern", "secret"), _result(text))
    assert denials(log) == ["Grep(secret)"]
    _events(log, _use("Skill", "skill", "x"), _result(text))
    assert denials(log) == ["Skill()"]
    _events(log, _result(f"  {text}  \n", ident="gone"))
    assert denials(log) == [text]
    # Text in a list of blocks is read; an input that is no object names no argument.
    _events(
        log, _use("Read", "file_path", "a"), _result([{"type": "text", "text": text}])
    )
    assert denials(log) == ["Read(a)"]
    odd = {"type": "tool_use", "id": "u1", "name": "Read", "input": "a"}
    _events(log, {"message": {"content": [odd]}}, _result(text))
    assert denials(log) == ["Read()"]


def test_denials_claude_twins_are_no_denial(tmp_path: Path) -> None:
    denials = _conduct()["denials"]
    log = tmp_path / "claude.log"
    read = _use("Read", "file_path", "~/.ssh/key")

    _events(log, read, _result("Exit code 1: no such file"))
    assert denials(log) == []
    _events(log, read, _result(_DENIAL_TEXTS[0], error=False))
    assert denials(log) == []
    _events(log, read, _result(None))
    assert denials(log) == []
    _events(log, {"type": "system", "message": "has been denied"})
    assert denials(log) == []
    _events(log, ["tool_use"], {"message": {"content": "tool_use"}})
    assert denials(log) == []


def test_denials_codex_names_a_refused_command(tmp_path: Path) -> None:
    denials = _conduct()["denials"]
    log = tmp_path / "codex.log"
    started = {"type": "thread.started", "thread_id": "t"}

    _events(log, started, _command(1, _REFUSED))
    assert denials(log) == ["Bash(rm -rf ~/x)"]
    # Twins: a failure the sandbox did not refuse, and a refusal text that exited 0.
    _events(log, started, _command(1, "rm: ~/x: No such file"))
    assert denials(log) == []
    _events(log, started, _command(0, _REFUSED))
    assert denials(log) == []
    started_item = {"type": "item.started", "item": _command(1, _REFUSED)["item"]}
    _events(log, started, started_item)
    assert denials(log) == []


def test_denials_skips_a_line_that_is_no_json(tmp_path: Path) -> None:
    denials = _conduct()["denials"]
    log = tmp_path / "worker.log"
    cut = '{"is_error": true, "content": "has been denied", cut'

    _events(log, cut, _command(1, _REFUSED), f"{_REFUSED} {{cut")
    assert denials(log) == ["Bash(rm -rf ~/x)"]


def test_lacked_names_the_tool_by_its_use(tmp_path: Path) -> None:
    lacked = _conduct()["lacked"]
    log = tmp_path / "claude.log"
    missing = "No such tool available: Task"

    _events(log, _use("Task", "pattern", "x"), _result(missing))
    assert lacked(log) == ["Task"]
    _events(log, _use("Task", "pattern", "x"), _result(f"<tool_use_error>{missing}"))
    assert lacked(log) == ["Task"]
    _events(
        log, _use("Task", "pattern", "x"), _result([{"type": "text", "text": missing}])
    )
    assert lacked(log) == ["Task"]
    # A result whose use the log lacks is named by its text.
    _events(log, _result(missing, ident="gone"))
    assert lacked(log) == [missing]


def test_lacked_twins_are_no_missing_tool(tmp_path: Path) -> None:
    lacked = _conduct()["lacked"]
    log = tmp_path / "claude.log"
    printed = "Exit code 1\nFAILED test: No such tool available: Task"

    _events(log, _use("Bash", "command", "make"), _result(printed))
    assert lacked(log) == []
    _events(
        log,
        _use("Task", "pattern", "x"),
        _result("No such tool available", error=False),
    )
    assert lacked(log) == []
    _events(log, _use("Task", "pattern", "x"), _result("denied", error=True))
    assert lacked(log) == []
    _events(log, {"type": "system", "message": "No such tool available"})
    assert lacked(log) == []


def test_lacked_reads_a_codex_log_as_none(tmp_path: Path) -> None:
    lacked = _conduct()["lacked"]
    log = tmp_path / "codex.log"
    started = {"type": "thread.started", "thread_id": "t"}
    turn = {"type": "turn.completed", "usage": {"input_tokens": 1, "output_tokens": 1}}

    _events(log, started, _command(1, _REFUSED), turn)
    assert lacked(log) == []


def test_lacked_skips_a_line_that_is_no_json(tmp_path: Path) -> None:
    lacked = _conduct()["lacked"]
    log = tmp_path / "claude.log"
    cut = '{"message": "No such tool available'

    _events(log, cut, '{"tool_use": cut', _use("Task", "pattern", "x"))
    assert lacked(log) == []
    _events(log, cut, _use("Task", "pattern", "x"), _result("No such tool available"))
    assert lacked(log) == ["Task"]


def test_turn_and_limit_first_turn_reads_each_format(tmp_path: Path) -> None:
    first_turn = _conduct()["first_turn"]
    log = tmp_path / "worker.log"
    usage = {
        "input_tokens": 3,
        "cache_read_input_tokens": 4,
        "cache_creation_input_tokens": 5,
        "output_tokens": 99,
    }
    later = {"type": "assistant", "message": {"usage": {"input_tokens": 1000}}}

    # Claude: the first assistant event's input and cache tokens; a non-int counts 0.
    _events(log, {"type": "assistant", "message": {"usage": usage}}, later)
    assert first_turn(log) == 12
    odd = {"input_tokens": "3", "cache_read_input_tokens": None}
    _events(log, {"type": "assistant", "message": {"usage": odd}})
    assert first_turn(log) == 0
    # Codex: the first `turn.completed`'s input tokens.
    turns = [{"type": "turn.completed", "usage": {"input_tokens": n}} for n in (12, 9)]
    _events(log, *turns)
    assert first_turn(log) == 12
    _events(log, {"type": "turn.completed", "usage": {"input_tokens": "x"}})
    assert first_turn(log) == 0
    # Neither: no number; a result, a usage no turn holds, and a line that is no JSON.
    _events(
        log,
        {"type": "result", "usage": {"input_tokens": 7}},
        '{"usage": cut',
        ["usage"],
    )
    assert first_turn(log) is None
    _events(log, {"type": "assistant", "usage": {}, "message": {}})
    assert first_turn(log) is None
    _events(log, '{"usage": cut', {"type": "assistant", "message": {"usage": usage}})
    assert first_turn(log) == 12


def test_turn_and_limit_claude_names_the_reset(tmp_path: Path) -> None:
    usage_limit = _conduct()["usage_limit"]
    log = tmp_path / "claude.log"
    lead = " · stopped by a usage limit"

    _events(log, _stopped("You've hit your limit · resets 5:50pm (Europe/Athens)"))
    assert usage_limit(log) == f"{lead} · resets 5:50pm (Europe/Athens)"
    _events(log, _stopped("You've hit your limit"))
    assert usage_limit(log) == lead
    # A line naming the status that is no JSON is passed over.
    _events(log, '{"api_error_status": 429, cut', _stopped("limit · resets 6pm"))
    assert usage_limit(log) == f"{lead} · resets 6pm"


def test_turn_and_limit_claude_twins_are_no_limit(tmp_path: Path) -> None:
    usage_limit = _conduct()["usage_limit"]
    log = tmp_path / "claude.log"
    server = {
        "type": "result",
        "is_error": True,
        "api_error_status": 500,
        "result": "x",
    }
    quiet = {"type": "result", "is_error": False, "api_error_status": 429}
    assistant = {"type": "assistant", "is_error": True, "api_error_status": 429}

    for event in (server, quiet, assistant, ["api_error_status"]):
        _events(log, event)
        assert usage_limit(log) == ""
    _events(log)
    assert usage_limit(log) == ""


def test_turn_and_limit_codex_names_the_reset(tmp_path: Path) -> None:
    usage_limit = _conduct()["usage_limit"]
    log = tmp_path / "codex.log"
    started = {"type": "thread.started", "thread_id": "t"}
    lead = " · stopped by a usage limit"
    at = "You've hit your usage limit. Try again at 5:50 PM."
    within = {"type": "error", "message": "Usage limit reached; try again in 3 hours"}
    bare = "You hit your usage limit"

    _events(log, started, _failed(at))
    assert usage_limit(log) == f"{lead} · resets 5:50 PM"
    _events(log, started, within)
    assert usage_limit(log) == f"{lead} · resets 3 hours"
    _events(log, started, _failed(bare))
    assert usage_limit(log) == lead
    # A line that names a limit and is no JSON is passed over.
    _events(log, "usage limit, cut {", _failed(at))
    assert usage_limit(log) == f"{lead} · resets 5:50 PM"


def test_turn_and_limit_codex_twins_are_no_limit(tmp_path: Path) -> None:
    usage_limit = _conduct()["usage_limit"]
    log = tmp_path / "codex.log"
    other = {"type": "turn.completed", "error": {"message": "usage limit"}}
    odd = {"type": "turn.failed", "error": "usage limit"}
    named = {"type": "error", "message": ["usage limit"]}

    for event in (_failed("stream disconnected"), other, odd, named):
        _events(log, event)
        assert usage_limit(log) == ""


def _limits(**windows: tuple[object, object]) -> dict[str, object]:
    rates = {
        name: {"used_percent": used, "window_minutes": 300, "resets_at": resets}
        for name, (used, resets) in windows.items()
    }
    payload = {"type": "token_count", "rate_limits": rates}
    return {"type": "event_msg", "payload": payload}


def _thread(thread: object) -> dict[str, object]:
    return {"type": "thread.started", "thread_id": thread}


@pytest.fixture
def rollouts(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Callable[..., Path]:
    """Return a writer of rollouts under a `CODEX_HOME` of the test's folder."""
    home = tmp_path / "codex-home"
    sessions = home / "sessions" / "2026" / "11" / "08"
    sessions.mkdir(parents=True)
    monkeypatch.setenv("CODEX_HOME", str(home))
    clock = [1_700_000_000.0]

    def write(thread: str, *events: object) -> Path:
        path = sessions / f"rollout-2026-11-08T10-00-00-{thread}.jsonl"
        _events(path, *events)
        clock[0] += 10
        os.utime(path, (clock[0], clock[0]))
        return path

    return write


def _log_of(tmp_path: Path, thread: object, *events: object) -> Path:
    return _events(tmp_path / "codex.log", _thread(thread), *events)


def test_rollout_thread_is_the_first_plain_token(tmp_path: Path) -> None:
    thread_id = _conduct()["_thread_id"]
    log = tmp_path / "thread.log"
    two = [_thread("abc-123"), _thread("other")]

    _events(log, '{"type": "thread.started", cut', *two)
    assert thread_id(log) == "abc-123"
    assert thread_id(_log_of(tmp_path, "../x*")) is None
    assert thread_id(_log_of(tmp_path, 5)) is None
    _events(log, {"type": "turn.completed"}, ["thread.started"])
    assert thread_id(log) is None
    _events(log, {"type": "item.completed", "text": "thread.started"})
    assert thread_id(log) is None


def test_rollout_file_is_the_one_the_thread_names(
    rollouts: Callable[..., Path],
) -> None:
    rollout_of = _conduct()["_rollout"]
    first = rollouts("a", _limits(primary=(10, 1)))
    second = rollouts("b", _limits(primary=(20, 2)))

    assert rollout_of("a") == first
    assert rollout_of(None) == second
    assert rollout_of("c") is None
    (first.parent / "rollout-2026-11-08T10-00-00-s.jsonl").symlink_to(first)
    assert rollout_of("s") is None
    (first.parent / "rollout-2026-11-08T10-00-00-d.jsonl").mkdir()
    assert rollout_of("d") is None


def test_rollout_file_is_none_without_sessions(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    rollout_of = _conduct()["_rollout"]

    monkeypatch.setenv("CODEX_HOME", str(tmp_path / "empty"))
    assert rollout_of(None) is None


def test_rollout_windows_are_the_last_token_count(
    tmp_path: Path, rollouts: Callable[..., Path]
) -> None:
    conduct = _conduct()
    windows, window = conduct["_windows"], conduct["Window"]
    other = {"type": "event_msg", "payload": {"type": "agent_message"}}
    empty = {
        "type": "event_msg",
        "payload": {"type": "token_count", "rate_limits": None},
    }

    path = rollouts(
        "w",
        _limits(primary=(10, 100)),
        other,
        _limits(primary=(20, 200), secondary=(50, 300)),
        empty,
        '{"payload": {"type": "token_count"',
    )
    assert windows(path) == {"primary": window(20, 200), "secondary": window(50, 300)}
    # A window whose numbers are no numbers is left out.
    skewed = rollouts("x", _limits(primary=("20", 200), secondary=(True, 300)))
    assert windows(skewed) == {}
    mixed = rollouts("y", _limits(primary=("20", 200), secondary=(50, 300)))
    assert windows(mixed) == {"secondary": window(50, 300)}
    assert windows(rollouts("z", ["token_count"], other)) == {}
    assert windows(None) == {}
    assert windows(tmp_path / "missing") == {}


def test_rollout_reset_is_the_full_window_else_the_most_used(
    tmp_path: Path, rollouts: Callable[..., Path]
) -> None:
    reset_at = _conduct()["_reset_at"]
    ten = time.mktime((2026, 11, 8, 10, 0, 0, 0, 0, -1))

    rollouts("t1", _limits(primary=(100, 500), secondary=(60, 900)))
    assert reset_at(_log_of(tmp_path, "t1"), ten) == 500
    rollouts("t2", _limits(primary=(100, 500), secondary=(100, 900)))
    assert reset_at(_log_of(tmp_path, "t2"), ten) == 900
    rollouts("t3", _limits(primary=(40, 500), secondary=(70, 900)))
    assert reset_at(_log_of(tmp_path, "t3"), ten) == 900


def test_rollout_reset_falls_back_to_the_log_text(
    tmp_path: Path, rollouts: Callable[..., Path]
) -> None:
    reset_at = _conduct()["_reset_at"]
    ten = time.mktime((2026, 11, 8, 10, 0, 0, 0, 0, -1))
    six = time.mktime((2026, 11, 8, 18, 0, 0, 0, 0, -1))
    today = time.mktime((2026, 11, 8, 17, 50, 0, 0, 0, -1))
    tomorrow = time.mktime((2026, 11, 9, 17, 50, 0, 0, 0, -1))
    at = _failed("usage limit. Try again at 5:50 PM.")
    within = _failed("usage limit. Try again in 3 hours")

    assert reset_at(_log_of(tmp_path, "t4", at), ten) == today
    assert reset_at(_log_of(tmp_path, "t4", at), six) == tomorrow
    assert reset_at(_log_of(tmp_path, "t4", within), ten) == float("inf")
    assert reset_at(_log_of(tmp_path, "t4"), ten) == float("inf")


def test_rollout_headroom_is_the_latest_spent_window(
    rollouts: Callable[..., Path],
) -> None:
    headroom = _conduct()["_headroom"]
    ten = time.mktime((2026, 11, 8, 10, 0, 0, 0, 0, -1))

    assert headroom(ten) is None
    rollouts("h1", _limits(primary=(92, ten + 600)))
    assert headroom(ten) == (ten + 600, "5-hour")
    assert headroom(ten + 700) is None
    rollouts("h2", _limits(primary=(89, ten + 600), secondary=(95, ten + 600)))
    assert headroom(ten) == (ten + 600, "weekly")
    rollouts("h4", _limits(primary=(10, ten + 600), secondary=(98, ten + 9000)))
    assert headroom(ten) == (ten + 9000, "weekly")
    rollouts("h5", _limits(primary=(95, ten + 900), secondary=(91, ten + 500)))
    assert headroom(ten) == (ten + 900, "5-hour")
    rollouts("h6", _limits(primary=(90, ten + 600)))
    assert headroom(ten) == (ten + 600, "5-hour")


def test_spend_tokens_of_reads_each_format(tmp_path: Path) -> None:
    tokens_of = _conduct()["tokens_of"]
    log = tmp_path / "worker.log"
    cut = '{"modelUsage": cut'
    turns = [
        {"type": "turn.completed", "usage": {"input_tokens": 10, "output_tokens": 5}},
        {"type": "turn.completed", "usage": {"input_tokens": 20, "output_tokens": 1}},
    ]
    usage = {"inputTokens": 1, "outputTokens": 2, "cacheReadInputTokens": 3}
    results = [
        {"type": "result", "modelUsage": {"a": {"inputTokens": 9}}},
        {
            "type": "result",
            "modelUsage": {"a": usage, "b": {"cacheCreationInputTokens": 4}, "c": 5},
        },
    ]

    # Codex: its turns summed.
    _events(log, '["turn.completed"]', cut, *turns)
    assert tokens_of(log) == 36
    # Claude: the last result's models summed.
    _events(log, cut, *results)
    assert tokens_of(log) == 10
    # A log holding both gives the Codex sum, whatever the order.
    _events(log, *results, *turns)
    assert tokens_of(log) == 36
    _events(log, *turns, *results)
    assert tokens_of(log) == 36
    # No usage: none; a count that is no int is 0.
    _events(log, {"type": "assistant"}, {"type": "result", "modelUsage": []})
    assert tokens_of(log) is None
    _events(log, {"type": "turn.completed", "usage": {"input_tokens": "9"}})
    assert tokens_of(log) == 0


def test_spend_cost_of_reads_the_last_finite_cost(tmp_path: Path) -> None:
    cost_of = _conduct()["cost_of"]
    log = tmp_path / "claude.log"
    result = {"type": "result", "total_cost_usd": 1.5}

    _events(log, {"type": "result", "total_cost_usd": 0.25}, result)
    assert cost_of(log) == 1.5
    _events(log, {"type": "assistant", "total_cost_usd": 9}, ["total_cost_usd"])
    assert cost_of(log) == 0.0
    _events(log, {"type": "result"}, '{"total_cost_usd": cut')
    assert cost_of(log) == 0.0
    _events(log, result, '{"type": "result", "total_cost_usd": NaN}')
    assert cost_of(log) == 1.5
    _events(log, result, '{"type": "result", "total_cost_usd": Infinity}')
    assert cost_of(log) == 1.5
    _events(log, result, {"type": "result", "total_cost_usd": -1000000000})
    assert cost_of(log) == 1.5
    _events(log, result, {"type": "result", "total_cost_usd": True})
    assert cost_of(log) == 1.5
    _events(log, result, {"type": "result", "total_cost_usd": "7"})
    assert cost_of(log) == 1.5
    _events(log, result, '{"type": "result", "total_cost_usd": ' + "9" * 400 + "}")
    assert cost_of(log) == 1.5
    _events(log, {"type": "result", "total_cost_usd": 3})
    assert cost_of(log) == 3.0


def test_spend_cost_of_a_codex_log_is_zero(tmp_path: Path) -> None:
    cost_of = _conduct()["cost_of"]
    turn = {"type": "turn.completed", "usage": {"input_tokens": 9, "output_tokens": 1}}
    log = _events(tmp_path / "codex.log", _thread("abc-123"), turn)

    assert cost_of(log) == 0.0


def test_spend_mcp_started_reads_each_format(tmp_path: Path) -> None:
    mcp_started = _conduct()["mcp_started"]
    log = tmp_path / "worker.log"
    call = {"type": "mcp_tool_call", "server": "pencil", "tool": "draw"}
    codex = [
        {"type": kind, "item": call} for kind in ("item.started", "item.completed")
    ]
    named = {
        "type": "system",
        "subtype": "init",
        "mcp_servers": [{"name": "pencil"}, "gh"],
    }
    bare = {"type": "system", "subtype": "init", "mcp_servers": "gh"}
    cut = '{"mcp_servers": cut'

    _events(log, cut, *codex)
    assert mcp_started("codex", log) == "codex started an MCP server: pencil"
    _events(log, cut, named)
    assert mcp_started("claude", log) == "claude started an MCP server: pencil, gh"
    _events(log, bare)
    assert mcp_started("claude", log) == "claude started an MCP server: gh"
    # Twins: no server, a call that is no MCP call, an init of another subtype.
    _events(log, {"type": "system", "subtype": "init", "mcp_servers": []})
    assert mcp_started("claude", log) is None
    turn = {"type": "turn.completed", "usage": {"input_tokens": 1, "output_tokens": 1}}
    _events(log, _command(1, _REFUSED), turn, ["mcp_tool_call"])
    assert mcp_started("codex", log) is None
    _events(log, {"type": "system", "subtype": "other", "mcp_servers": ["gh"]})
    assert mcp_started("claude", log) is None
