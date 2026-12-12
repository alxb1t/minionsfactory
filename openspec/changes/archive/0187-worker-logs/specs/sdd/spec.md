## ADDED Requirements

### Requirement: One module holds the conductor's readers of a worker's log

`skills/mflib/workerlog.py` SHALL hold the readers of a worker's log that the conductor runs: `denials`, `lacked`, `first_turn`, `usage_limit`, `tokens_of`, `cost_of`, `mcp_started`, `thread_id`, `rollout`, `windows`, `reset_at` and `headroom`, the `Window` type, and the constants `HEADROOM`, `WINDOWS`, `MISSING` and `DENIALS`. It SHALL import the standard library and `skills/mflib/halts.py`, `skills/mflib/layout.py` and `skills/mflib/platform.py` alone. `denials`, `lacked`, `first_turn`, `usage_limit`, `tokens_of`, `cost_of` and `mcp_started` SHALL read a Claude stream-json log and a Codex JSON log as the conductor read them before, and SHALL pass over a line that is no JSON. The conductor SHALL call each reader as `mflib.workerlog.<name>` and hold no copy of one; it SHALL keep `_stamp`, which sets a findings file's `model:` and `tokens:`, `_quota`, which appends a Codex log's `mf.quota` line, and `_until`.

#### Scenario: A denied tool use in a Claude log
- **WHEN** a log holds a `tool_use` of `Read` on `~/.ssh/key` and its `tool_result` error says `denied by your permission settings`
- **THEN** `denials` returns `Read(~/.ssh/key)`

#### Scenario: A command a Codex sandbox refused
- **WHEN** a Codex log holds a failed `command_execution` whose output is a sandbox refusal
- **THEN** `denials` returns `Bash(<command>)`

#### Scenario: A usage limit and its reset
- **WHEN** a Codex log holds a `turn.failed` whose message says `You've hit your usage limit. Try again at 5:50 PM.`
- **THEN** `usage_limit` returns ` · stopped by a usage limit · resets 5:50 PM`

#### Scenario: A Codex log costs nothing
- **WHEN** `cost_of` reads a Codex log
- **THEN** it returns `0.0`

#### Scenario: A reader no longer stands in the conductor
- **WHEN** `skills/mf-ship/scripts/conduct.py` is searched for the definition of `denials`, `lacked`, `first_turn`, `usage_limit`, `tokens_of`, `cost_of` or `mcp_started`
- **THEN** none is found, and the conductor calls each through `mflib.workerlog`
