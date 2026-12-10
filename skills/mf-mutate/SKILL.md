---
name: mf-mutate
description: Say which lines of a Python region no test notices — make the mutants of a file or a line range by fixed operators, run each in a scratch copy against the tests named, and list the survivors, or replay an edits file, or list the tests a patch turns; no model anywhere in it. Use to probe a suite before a refactor or after a change; an operator tool, never part of a run.
license: Apache-2.0
compatibility: Part of the MinionsFactory suite, installed whole by make install-skills and never alone. Needs uv, git, and Claude Code or Codex.
---

# mf-mutate — which lines no test notices

> **Your role is OPERATOR.** You run the script, read its tally and pass on the survivors. You write into no target,
> change no run and judge no survivor equivalent.

## Parameters

| given | does |
|---|---|
| `<path>[:<lo>[-<hi>]] … --tests <tests>` | mutate the file, or the lines, and run the tests named on each mutant |
| `… --all` | the same, with the settings' `all` as the tests, by default `tests` |
| `--edits <json> …` | replay the edits file in one copy; any language, `pytest` or `vitest` |
| `--turns <patch> --tests <tests>` | list the tests a patch turns |

Flags: `--repo <dir>`, `--python <path>`, `--commit <ref>`, `--out <dir>`, `--workers <n>`, `--operators <names>` or `all`,
`--full`, `--cap <n>`, `--budget <seconds>`, `--timeout <seconds>`, `--no-canary`. The settings are the optional `mutate.toml`, in
`$XDG_CONFIG_HOME/minionsfactory/`, else `~/.config/minionsfactory/`: rows `[[repo]]` of `path` and the keys `python`, `linked`,
`all`, `pytest`, `vitest`, `workers`, `timeout` and `cap`, per [D91](../../docs/decisions.md#d91--mf-mutate-is-an-operator-tool-that-makes-mutants-by-fixed-operators).
A flag wins over the row, the row over the default.

## Run

`/mf-mutate <arguments>` runs `uv run --script <this package>/scripts/mutate.py <arguments>` from the target repository, or
with `--repo`. The tests run under the target's interpreter: `--python`, else the settings' `python`, else `.venv/bin/python`.
The folder of that interpreter, no link followed, leads the `PATH` of every test process. A tool there that runs the target's installed code reads the original, not the
scratch copy, so a mutant it alone exercises survives unseen.

| exit | means |
|---|---|
| 0 | the run ended and no mutant survived |
| 1 | a mutant survived |
| 2 | refused: one line `mutate: refused: <reason>` on stderr, and the run did nothing |
| 3 | the run ended at its cap with no survivor, or at its `--budget`, a survivor possible; part of the region was not tried |

`--budget` is a wall clock from the run's start, a finite number over 0. At it no mutant's test starts, the report lists the
survivors so far, and a caller reads the report for survivors, not the exit alone. The replay and the turns refuse it.

A run holds a folder, `--out`, else a new one by the moment under `mutate/<the target's folder name>/` in
`$XDG_STATE_HOME/minionsfactory/`, else `~/.local/state/minionsfactory/`. It holds `run.json`, `mutants.jsonl` — the list the run
generated, one object a line with an id — and `results.tsv`, one line for each ending of a mutant. A run given a folder that
holds them runs only the ids with no line, and refuses a changed list or value. The edits file is the JSON array `--edits`
replays: each entry has `finding`, `path`, `find`, `replace` and `tests`. The replay and the turns write `results.tsv` or `turns.tsv`
only where `--out` is given.

The verdicts are `killed`, `survived`, `invalid`, `timeout` and `skipped`. A `timeout` is no kill and no survivor. The canary
refuses a run whose tests do not load the target from the copy; `--no-canary` leaves it out for a target the tests read as text.

## Report

**Close-out:** the tally, then each survivor by its path, line, operator and variant, and the timeouts. Say which operators were
off: the default set leaves out `stmt_delete`, `empty_value`, `not_add` and `stmt_swap`, and the first line printed names the
set. A thinned run — the tally counts `skipped` — shows one survivor a line: `--full` shows all. A survivor is a line no test
pins, and the tool decides nothing about whether it is equivalent. No station and no gate calls this tool.

The runner is isekai's, ported here with its tests and its saved mutants. The model steps are a later version.
