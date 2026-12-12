"""Read a worker's log: its denials, its first turn, its limit, its tokens and its cost.

Why: 0187-worker-logs design D2.
"""

import contextlib
import json
import math
import os
import re
import time
from pathlib import Path
from typing import NamedTuple

from . import halts, layout, platform

# A window's share that counts as a limit. Why: 0104-codex-limits design D1.
HEADROOM = 90
WINDOWS = {"primary": "5-hour", "secondary": "weekly"}
# A Claude worker's error for a tool its station lacks. Why: 0100-worker-diet design D5.
MISSING = "No such tool available"
DENIALS = ("has been denied", "needs approval", "denied by your permission settings")


def _text(content: object) -> str:
    """Return a tool result's text, from a string or a list of text blocks."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return " ".join(
            str(block.get("text", "")) for block in content if isinstance(block, dict)
        )
    return ""


def _call(block: dict[str, object]) -> str:
    """Return a tool use as `Name(argument)`.

    e.g. a Bash use of `rm -rf build` → "Bash(rm -rf build)"
    """
    given = block.get("input")
    fields = given if isinstance(given, dict) else {}
    argument = next(
        (
            str(fields[key])
            for key in ("command", "file_path", "pattern")
            if key in fields
        ),
        "",
    )
    return f"{block.get('name')}({argument})"


def _item(event: object, *kinds: str) -> dict[str, object]:
    """Return a Codex event's item when the event is one of `kinds`, else {}."""
    if not isinstance(event, dict) or event.get("type") not in kinds:
        return {}
    item = event.get("item")
    return item if isinstance(item, dict) else {}


def _codex_denied(item: dict[str, object]) -> str | None:
    """Return a Codex command the sandbox refused as `Bash(<command>)`, else None.

    Why: 0096-codex-ready design D3.
    """
    code = item.get("exit_code")
    if (
        item.get("type") == "command_execution"
        and isinstance(code, int)
        and code != 0
        and platform.refused(str(item.get("aggregated_output")))
    ):
        return f"Bash({item.get('command')})"
    return None


def denials(log: Path) -> list[str]:
    """Return each tool use a worker's stream-json or Codex JSON log shows denied."""
    uses: dict[str, str] = {}
    found: list[str] = []
    with log.open(errors="replace") as lines:
        for line in lines:
            if not (
                platform.refused(line)
                or any(key in line for key in ('"tool_use"', '"is_error"'))
            ):
                continue
            try:
                event = json.loads(line)
            except ValueError:
                continue
            if denied := _codex_denied(_item(event, "item.completed")):
                found.append(denied)
                continue
            for block in _blocks(event):
                if block.get("type") == "tool_use":
                    uses[str(block.get("id"))] = _call(block)
                elif block.get("type") == "tool_result" and block.get("is_error"):
                    text = _text(block.get("content"))
                    if any(denial in text for denial in DENIALS):
                        use = uses.get(str(block.get("tool_use_id")))
                        found.append(use or text.strip())
    return found


def _blocks(event: object) -> list[dict[str, object]]:
    """Return a Claude event's message content blocks; any other event's, none."""
    message = event.get("message") if isinstance(event, dict) else None
    content = message.get("content") if isinstance(message, dict) else None
    listed = content if isinstance(content, list) else []
    return [block for block in listed if isinstance(block, dict)]


def lacked(log: Path) -> list[str]:
    """Return each tool a worker's log asked for and its station lacks.

    A result whose use the log lacks is named by its text. Why: 0100-worker-diet
    design D5.
    """
    names: dict[str, str] = {}
    found: list[str] = []
    with log.open(errors="replace") as lines:
        for line in lines:
            if '"tool_use"' not in line and MISSING not in line:
                continue
            try:
                event = json.loads(line)
            except ValueError:
                continue
            for block in _blocks(event):
                if block.get("type") == "tool_use":
                    names[str(block.get("id"))] = str(block.get("name"))
                elif block.get("type") == "tool_result" and block.get("is_error"):
                    text = _text(block.get("content"))
                    if (
                        text.removeprefix("<tool_use_error>")
                        .lstrip()
                        .startswith(MISSING)
                    ):
                        name = names.get(str(block.get("tool_use_id")))
                        found.append(name or text.strip())
    return found


def first_turn(log: Path) -> int | None:
    """Return the context a worker's first turn read: its input and cache tokens.

    Why: 0100-worker-diet design D6.
    """
    kinds = ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")
    codex = None
    with log.open(errors="replace") as lines:
        for line in lines:
            try:
                event = json.loads(line) if '"usage"' in line else None
            except ValueError:
                continue
            if not isinstance(event, dict):
                continue
            message = event.get("message")
            usage = message.get("usage") if isinstance(message, dict) else None
            if event.get("type") == "assistant" and isinstance(usage, dict):
                return sum(_count(usage.get(kind)) for kind in kinds)
            usage = event.get("usage")
            if isinstance(usage, dict) and event.get("type") == "turn.completed":
                codex = _count(usage.get("input_tokens")) if codex is None else codex
    return codex


def _count(value: object) -> int:
    """Return a usage count, 0 when it is no whole number."""
    return value if isinstance(value, int) else 0


def _codex_limit(event: dict[str, object]) -> str | None:
    """Return a Codex failed turn's or error's message naming a usage limit, else None.

    Why: 0096-codex-ready design D4.
    """
    error = event.get("error")
    message = {
        "turn.failed": error.get("message") if isinstance(error, dict) else None,
        "error": event.get("message"),
    }.get(str(event.get("type")))
    if isinstance(message, str) and halts.holds(halts.LIMIT, message.lower()):
        return message
    return None


def usage_limit(log: Path) -> str:
    """Return the stop text of a usage limit and its reset, or "" for any other exit.

    e.g. a `result` event with `api_error_status: 429`, its text naming `resets 5:50pm`;
    a Codex `turn.failed` whose message says `Try again at 5:50 PM.` → `resets 5:50 PM`
    """
    with log.open(errors="replace") as lines:
        for line in lines:
            limited = halts.holds(halts.LIMIT, line.lower())
            if '"api_error_status"' not in line and not limited:
                continue
            try:
                event = json.loads(line)
            except ValueError:
                continue
            if isinstance(event, dict) and (message := _codex_limit(event)):
                resets = re.search(r"try again (?:at|in) ([^.]+)", message, re.I)
                named = f" · resets {resets[1].strip()}" if resets else ""
                return halts.stopped(halts.LIMITED, named)
            if (
                isinstance(event, dict)
                and event.get("type") == "result"
                and event.get("is_error")
                and event.get("api_error_status") == 429
            ):
                resets = re.search(r"resets (.+)", str(event.get("result")))
                named = f" · resets {resets[1]}" if resets else ""
                return halts.stopped(halts.LIMITED, named)
    return ""


class Window(NamedTuple):
    """A Codex rate-limit window: the share used and the epoch second it resets."""

    used: float
    resets: float


def thread_id(log: Path) -> str | None:
    """Return the first `thread.started` event's `thread_id`, or None if not a token.

    The log is worker-written: the pattern keeps a glob out of `rollout`.
    e.g. `{"type": "thread.started", "thread_id": "019a-b"}` → `019a-b`
    """
    with log.open(errors="replace") as lines:
        for line in lines:
            if '"thread.started"' not in line:
                continue
            try:
                event = json.loads(line)
            except ValueError:
                continue
            if isinstance(event, dict) and event.get("type") == "thread.started":
                thread = event.get("thread_id")
                if isinstance(thread, str) and re.fullmatch(r"[0-9A-Za-z-]+", thread):
                    return thread
                return None
    return None


def rollout(thread: str | None) -> Path | None:
    """Return the Codex rollout file `thread` names, or the newest one for None.

    e.g. `rollout-2026-11-08T10-00-00-<thread>.jsonl` under `sessions/YYYY/MM/DD/`
    """
    pattern = (
        "*/*/*/rollout-*.jsonl" if thread is None else f"*/*/*/rollout-*-{thread}.jsonl"
    )
    files = [
        path
        for path in (layout.codex_home() / "sessions").glob(pattern)
        if path.is_file() and not path.is_symlink()
    ]
    return max(files, key=os.path.getmtime, default=None)


def _number(value: object) -> float | None:
    """Return `value` as a float when it is a number, else None; a bool is no number."""
    if isinstance(value, int | float) and not isinstance(value, bool):
        return float(value)
    return None


def windows(rollout: Path | None) -> dict[str, Window]:
    """Return the `primary` and `secondary` windows of a rollout's last `token_count`.

    A window whose `used_percent` or `resets_at` is no number is left out; a missing or
    unreadable rollout gives `{}`.
    """
    if rollout is None:
        return {}
    limits: dict[str, object] = {}
    try:
        with rollout.open(errors="replace") as lines:
            for line in lines:
                if '"token_count"' not in line:
                    continue
                try:
                    event = json.loads(line)
                except ValueError:
                    continue
                payload = event.get("payload") if isinstance(event, dict) else None
                if isinstance(payload, dict) and payload.get("type") == "token_count":
                    rates = payload.get("rate_limits")
                    limits = rates if isinstance(rates, dict) else limits
    except OSError:
        return {}
    windows: dict[str, Window] = {}
    for name in ("primary", "secondary"):
        rate = limits.get(name)
        if not isinstance(rate, dict):
            continue
        used, resets = _number(rate.get("used_percent")), _number(rate.get("resets_at"))
        if used is not None and resets is not None:
            windows[name] = Window(used, resets)
    return windows


def _next_clock(text: str, now: float) -> float | None:
    """Return the epoch of the next local time `text` names after `now`, or None.

    e.g. `5:50 PM` at 10:00 → today 17:50; at 18:00 → tomorrow 17:50
    """
    try:
        clock = time.strptime(text.strip(), "%I:%M %p")
    except ValueError:
        return None
    today = time.localtime(now)
    day = (*today[:3], clock.tm_hour, clock.tm_min, 0, 0, 0, -1)
    ahead = time.mktime(day)
    if ahead > now:
        return ahead
    return time.mktime((*today[:2], today.tm_mday + 1, *day[3:]))


def reset_at(log: Path, now: float) -> float:
    """Return the epoch second a Codex limit lifts: the rollout, the text, else never.

    The rollout is the one the log's `thread_id` names; its latest window at 100%, else
    its most used, gives the reset. The log's `try again at` time is the fallback.
    """
    held = windows(rollout(thread_id(log)))
    if held:
        full = [window.resets for window in held.values() if window.used >= 100]
        return max(full) if full else max(held.values(), key=lambda w: w.used).resets
    named = re.search(r"resets (.+)$", usage_limit(log))
    clock = _next_clock(named[1], now) if named else None
    return math.inf if clock is None else clock


def headroom(now: float) -> tuple[float, str] | None:
    """Return the reset and name of the latest-resetting spent window, else None.

    A window is spent at `HEADROOM` or more with its reset ahead.
    """
    spent = [
        (window.resets, WINDOWS[name])
        for name, window in windows(rollout(None)).items()
        if name in WINDOWS and window.used >= HEADROOM and window.resets > now
    ]
    return max(spent, default=None)


def tokens_of(log: Path) -> int | None:
    """Return a worker log's tokens, or None when it holds no usage.

    Why: 0104-codex-limits design D5.
    """
    codex: int | None = None
    claude: int | None = None
    kinds = ("inputTokens", "outputTokens", "cacheReadInputTokens")
    kinds += ("cacheCreationInputTokens",)
    with log.open(errors="replace") as lines:
        for line in lines:
            if '"turn.completed"' not in line and '"modelUsage"' not in line:
                continue
            try:
                event = json.loads(line)
            except ValueError:
                continue
            if not isinstance(event, dict):
                continue
            usage = event.get("usage")
            if event.get("type") == "turn.completed" and isinstance(usage, dict):
                turn = _count(usage.get("input_tokens")) + _count(
                    usage.get("output_tokens")
                )
                codex = (codex or 0) + turn
            models = event.get("modelUsage")
            if event.get("type") == "result" and isinstance(models, dict):
                claude = sum(
                    _count(model.get(kind))
                    for model in models.values()
                    if isinstance(model, dict)
                    for kind in kinds
                )
    return codex if codex is not None else claude


def cost_of(log: Path) -> float:
    """Return the last `total_cost_usd` of a `result` event in a worker's log, else 0.

    A Codex log holds none. Why: 0182-cloud-line design D29.
    """
    cost = 0.0
    with log.open(errors="replace") as lines:
        for line in lines:
            if '"total_cost_usd"' not in line:
                continue
            try:
                event = json.loads(line)
            except ValueError:
                continue
            if not isinstance(event, dict) or event.get("type") != "result":
                continue
            value = event.get("total_cost_usd")
            # By comparison, as `math.isfinite` raises on an integer past a float.
            if (
                isinstance(value, int | float)
                and not isinstance(value, bool)
                and 0 <= value < math.inf
            ):
                with contextlib.suppress(OverflowError):
                    cost = float(value)
    return cost


def mcp_started(executor: str, log: Path) -> str | None:
    """Return why a worker's start fails the probe, or None when no MCP server started.

    Why: D51; 0096-codex-ready design D3.
    """
    names: list[str] = []
    with log.open(errors="replace") as lines:
        for line in lines:
            if '"mcp_servers"' not in line and '"mcp_tool_call"' not in line:
                continue
            try:
                event = json.loads(line)
            except ValueError:
                continue
            item = _item(event, "item.started", "item.completed")
            if item.get("type") == "mcp_tool_call":
                names.append(str(item.get("server")))
                continue
            if not isinstance(event, dict) or event.get("subtype") != "init":
                continue
            servers = event.get("mcp_servers")
            for server in servers if isinstance(servers, list) else [servers]:
                name = server.get("name") if isinstance(server, dict) else server
                names.append(str(name))
    shown = ", ".join(dict.fromkeys(names))
    return f"{executor} started an MCP server: {shown}" if names else None
