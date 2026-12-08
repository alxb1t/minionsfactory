---
bump: minor
version: v0.139
debt: [0156·S1]
---

# Names

The line's own lists — stations, roles, executors, bump kinds, phase ratings, halt stages, the change id — each stand once, in `skills/mflib/line.py`, and the cycle through `pin.py` is broken. Behaviour is unchanged, save one named fix.

Reading map: [design](design.md) holds the tables of `line.py`, each reader's binding and the new structure rule, [tasks](tasks.md) holds the phases: pins, the home, the cycle and the change id, the readers, the record.

## Why

The line's words are spelt where they are read. The conductor, `brief_check.py`, `run.py` and `review_metrics.py` each hold a list of stations, and the role pair is written again in each reader. Another copy comes back with the next feature, and no gate sees it.

`pin.py` loads `conduct.py` for a scratch folder, a timeout and ssh options, while `conduct.py` loads `pin.py`. The change-id pattern is spelt in each script, and the loosest spelling, in `gate_check.py`, takes `probe`. The card `0156·S1` records the drift of the queue's copy.

## What Changes

- `skills/mflib/line.py` is new. It holds the station tuples, the roles with their card-id prefixes, the executors, the bump kinds, the phase ratings, the halt stages, the slug and change-id patterns, the git timeout and the ssh options.
- Each script binds its list to the home's table, and keeps its local name. `HOSTS` of `brief_check.py` and `ROLES` of `overlap.py` give way to the home's reads.
- `pin.py` loads no conductor: the scratch folder is `layout.scratch()`, and the timeout and ssh options are `line.py`'s. The pair `brief_check.py` and `conduct.py` stays on `CYCLE_FILES`.
- The host and model of a models word have one parser, `modelsfile.split_host`.
- `gate_check.py --change` refuses a value that is no change id, as the pattern of the home reads one. This pays `0156·S1`.
- `tests/test_structure.py` gains the lists rule: outside `skills/mflib/` no literal tuple, set or list of strings that are all names of one table of `line.py`, with a list of today's sites that only shrinks.
- Tests: a literal pin per list, one case per survivor of the mutation run, and `tests/test_line.py`.
- Docs: decision D96, an edit of D83, the recipes and the module map.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `sdd`: the requirement *The line's own words live once in the home* is added, and *The gate holds the structure rules* gains the lists rule.

## Impact

- Home: `skills/mflib/line.py`, `skills/mflib/layout.py`, `skills/mflib/modelsfile.py`, `skills/mflib/findings.py`, `skills/mflib/queue.py`.
- Conductor: `skills/mf-ship/scripts/conduct.py`, `skills/mf-ship/scripts/pin.py`.
- Stations: `skills/mf-plan/scripts/brief_check.py`, `skills/mf-converge/scripts/converge.py`, `skills/mf-converge/scripts/skip_stub.py`, `skills/mf-converge/scripts/overlap.py`, `skills/mf-converge/scripts/gate_check.py`, `skills/mf-release/scripts/release.py`, `skills/mf-release/scripts/next_tag.py`, `skills/mf-integrate/scripts/integrate.py`, `skills/mf-cut-change/scripts/cut_check.py`, `skills/mf-cut-change/scripts/cut_context.py`, `skills/mf-cut-change/scripts/cut_pre.py`, `skills/mf-cut-change/scripts/awake.py`.
- Readers: `skills/mf-review-metrics/scripts/review_metrics.py`, `skills/mf-ui/scripts/viewer.py`, `scripts/metrics/run.py`.
- Docs: `docs/decisions.md`, `docs/recipes.md`, `docs/modules.md`.
- Tests: `tests/test_list_pins.py`, `tests/test_line.py`, `tests/test_structure.py`, `tests/test_pin.py`, `tests/test_conduct.py`, `tests/test_brief_check.py`, `tests/test_converge.py`, `tests/test_cut_check.py`, `tests/test_awake.py`, `tests/test_gate_check.py`, `tests/test_layout.py`, `tests/test_modelsfile.py`, `tests/test_metric_scripts.py`, `tests/test_review_metrics.py`.

## Not in this change

- The viewer's loads of `conduct.py` and `converge.py` and its borrowed station logic: when the viewer is cut from the conductor.
- The bare `executor == "codex"` branches: when the executor adapter lands.
- The brief's grammar, its dependency table's parsers and `depth()` of `brief_check.py`: when the brief becomes a module.
- Commit subjects, trailers, halt kinds, the marks' writer command, the integrate note's bullets and the probe's `- **WHEN**`: when a change holds the text contracts between the prose and the scripts.
- The check tables of the cut, the plan check and the evidence: when a change holds the checks as tables.
- Readings left for the refactoring pool: the missing `cut` station of `run.py`, the bare `git init` of the scratch repo, the rescue keys of `run.py`, `READ_EVENTS` of `viewer.py`, `CLEARED` of `cut_pre.py`.
