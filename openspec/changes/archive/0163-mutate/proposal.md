---
bump: minor
version: v0.133
---

# Mutate

MinionsFactory gains its first refactoring tool: `mf-mutate`, an operator skill whose script makes the mutants of a region by fixed operators, runs each in a scratch copy against the tests named, and says which survive — no model anywhere in it.

Reading map: [design](design.md) holds the files, the command line, the operators, the copy, the results, the settings and the test plan; [tasks](tasks.md) holds the phases: the operators, the port, the runner, the settings with the turns, and the record.

## Why

A suite that passes says little about the lines it does not pin. A run of fixed operators over a region lists the lines no test notices, each mutant tried in a copy. The hand runs left survivors, and the operators reach most of them as the same text ([D16](design.md#d16)); being a script, the tool gives the same list each time at no model's cost.

## What Changes

- **The skill** `mf-mutate` is a folder with `SKILL.md` and its scripts, an operator tool no station calls ([D1](design.md#d1), [D19](design.md#d19)).
- **The operators** are pure: text in, mutants out, the same list for the same text, the default set leaving four out ([D4](design.md#d4)).
- **The runner** keeps its command line and its edits-file format, runs under the target's interpreter, and refuses outside a repository ([D3](design.md#d3), [D6](design.md#d6)).
- **The copy** is the tracked files, or a clone at a commit, one for each worker, and the target is never written ([D8](design.md#d8)).
- **The results** are a folder: `run.json`, `mutants.jsonl`, `results.tsv`; a run resumes from it ([D9](design.md#d9)).
- **Thinning, the cap and the canary** stop a line at its first survivor, a run at its cap, and a run whose tests never load the target ([D7](design.md#d7), [D10](design.md#d10), [D11](design.md#d11)).
- **The settings** are `mutate.toml` in the config folder, read through the shared bounded read ([D13](design.md#d13), [D14](design.md#d14)).
- **The turns** list the tests a patch turns ([D15](design.md#d15)).
- **The benchmark** holds the share of the saved mutants the operators reach, and the floors only rise ([D16](design.md#d16)).
- **The record** names the skill in `README.md`, `AGENTS.md`, `docs/README.md`, the threat model and `docs/decisions.md` ([D18](design.md#d18)).

Requirements added to the one spec `sdd`, one line each:

- **Mutants come from fixed operators** and the same text gives the same list.
- **Each mutant runs in a scratch copy** and no file of the target is written.
- **An edits file is replayed** in one copy.
- **A run resumes from its folder** and refuses a changed list or value.
- **A line stops at its first survivor**, and `--full` runs the rest.
- **A cap ends a run** and has its own exit.
- **A canary refuses** a run whose tests do not load the target.
- **The settings refuse** each bad file, and a missing file is the defaults.
- **The turns list** the tests a patch turns.
- **`mf-mutate` is an operator tool** that no station calls and no gate runs.

## Capabilities

### New Capabilities

None. The requirements join the one spec `sdd`.

### Modified Capabilities

- `sdd`: the requirements above are added; none is changed.

## Impact

- New: `skills/mf-mutate/SKILL.md`, `skills/mf-mutate/scripts/operators.py`, `skills/mf-mutate/scripts/mutate.py`.
- New tests and data: `tests/test_mutate_operators.py`, `tests/test_mutate.py`, `tests/data/mutate/corpus.json`.
- Edited code and its test: `skills/mflib/layout.py`, `tests/test_layout.py`.
- Edited record: `docs/modules.md`, `README.md`, `AGENTS.md`, `docs/README.md`, `THREAT_MODEL.md`, `docs/decisions.md`.
- Used as they stand: `tests/fake_worker.py` for its commit helpers, `skills/mf-ui/SKILL.md` for the shape of the operator tools' `SKILL.md`.

## Not in this change

- The model steps: mutants no operator makes, pinning cases, readings, spend rows, the dollar cap — a later version, `mutate-cases`. The worker-starting code stays in the conductor.
- Operators for any language but Python; a runner beyond `pytest` and `vitest`.
- The origin repository's own copy of the runner: nothing there changes.
- The proof's replays, run by the planner after the release.
- A rule in the gate, a station's call, a `make` target.
- A judgement of equivalence: the tool lists survivors and decides nothing about them.
- Operators beyond the set: `elif` to `if`, a regex inside an f-string, a narrowed `except`.
- `read_config` of the viewer and the config reader of `review_metrics.py`: each stays as it is.
- Debt: no open card names a file this version touches.
