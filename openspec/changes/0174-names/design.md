# Names — design

The line's own lists live once, in `skills/mflib/line.py`; every reader binds to them, and a gate rule holds it. Verdict: ready to build, in the phases of [tasks](tasks.md).

## Context

The conductor, `brief_check.py`, `run.py` and `review_metrics.py` each list stations of their own. The role pair, the executor pair, the bump pair and the change-id pattern are spelt again in each script that reads them.

`pin.py` loads `conduct.py` for `_scratch`, `SSH_COMMAND` and `GIT_TIMEOUT`, and `conduct.py` loads `pin.py`. `CYCLE_FILES` lists that cycle beside the pair of `brief_check.py` and `conduct.py`.

The home holds no module of the line's lists. Pieces sit in `layout.py`, `eras.py`, `findings.py`, `runlog.py` and `modelsfile.py`, and the structure rule of [D83](../../../docs/decisions.md#d83--the-code-is-layered-with-named-seams-held-by-the-gate) has no kind for a list.

- The base was read at `b62abeb0`.
- The card `0156·S1` fires on this change.
- The card `0169·R3` fires on any edit of the module map, and the release closes it as won't-fix: a nit on that change's task list.
- A mutation run over the lines this change moves left survivors, which the first phase pins.

## Goals / Non-Goals

- **Goals:** each list of the line once; no script loads the conductor but `brief_check.py`; the gate fails a fifth copy; behaviour unchanged, save the strict `--change` of `gate_check.py`.
- **Non-Goals:** the dependency table's parsers of `brief_check.py`; the `executor == "codex"` branches; commit subjects, trailers and halt kinds; a list of efforts; the readings named in the proposal.

## Decisions

| id | decision | because | rejected |
|---|---|---|---|
| [D1](#d1) | One module, `skills/mflib/line.py`, holds the tables, the patterns and the remote-call settings | Q291: the home has no module of the line's words | one module per list |
| [D2](#d2) | The stations are one ordered tuple and a named subset per reader | Q292: the readers' lists are subsets, not drift | one list and a filter per reader |
| [D3](#d3) | A script keeps its local name and binds it to the home's table | Q295: readers and tests stay as they read; the structure rule holds the rest | a rename in each reader |
| [D4](#d4) | `pin.py` loads no conductor: scratch to `layout.py`, timeout and ssh options to `line.py` | Q293: breaks the cycle with no new module | a module for git calls |
| [D5](#d5) | `EXECUTORS` of the home serves each executor check, and `modelsfile.split_host` parses a host and a model once | Q294 | a port per executor |
| [D6](#d6) | A role's card prefix is a map of the home, read for a card id | Q295: converge and the metrics reader spell the `S` | a helper function |
| [D7](#d7) | Bump kinds, phase ratings and halt stages are tables; `findings.CHANGES_REQUESTED` names the verdict | Q296 | a list of efforts |
| [D8](#d8) | One slug and one change-id pattern; `gate_check.py` reads them and so refuses `probe` | Q304: pays `0156·S1`; every caller passes a change id | a looser pattern kept for `gate_check.py` |
| [D9](#d9) | The structure rules gain the lists kind, with a list of today's sites that only shrinks | Q297: a fifth `STATIONS` comes back unseen otherwise | a rule per table |
| [D10](#d10) | `brief_check.py` and `run.py` keep the lists of their own grammar, built from the home's names | Q305: the models line's grammar is another change's | moving `PARTS` and `STAGES` |
| [D11](#d11) | Phases in order: pins, home, cycle and change id, readers, record | Q300 and Q306: a list moves only once its readers are pinned | one phase per list |
| [D12](#d12) | A new decision D96, an edit of D83, the recipes and the module map; the spec delta adds one requirement and modifies one | Q301 | a decision per rule |

### D1

`line.py` imports `re` and `types` and nothing of the home. A tuple is frozen, a map is a `types.MappingProxyType`, and each name carries a one-line attribute docstring.

| name | holds | read by |
|---|---|---|
| `STATIONS` | `build`, `converge`, `integrate`, `release`, `rescue`, `cut`, `supervise` | `review_metrics.py`, which follows them by `MAILBOX_CHECKERS` |
| `CONDUCTOR_STATIONS` | `build`, `converge`, `integrate`, `release` | `conduct.py` |
| `BRIEF_STATIONS` | `build`, `converge`, `release`, `cut` | `brief_check.py` |
| `METRIC_STATIONS` | `build`, `converge`, `integrate`, `release`, `rescue`, `supervise` | `run.py` |
| `MAILBOX_CHECKERS` | `converge-conformance`, `converge-adversarial`, `converge-shadow-conformance`, `converge-shadow-adversarial` | `run.py`, `review_metrics.py` |
| `ROLES` | `conformance`, `adversarial` | each site of the role pair |
| `PREFIXES`, `ROLE_OF` | role to card prefix, `R` and `S`, and its inverse | `converge.py`, `review_metrics.py` |
| `EXECUTORS` | `claude`, `codex` | `conduct.py`, `brief_check.py` |
| `BUMPS` | `minor`, `patch` | `brief_check.py`, `cut_check.py`, `release.py`, `next_tag.py`, `conduct.py` |
| `RATINGS` | `hard`, `moderate` | `conduct.py`, `viewer.py`, `cut_check.py`, `cut_context.py` |
| `HALTS` | `integrating`, `released`, `human`, `converge-halted` | `conduct.py` |
| `NEEDS_YOU` | `human`, `integrating`, `released`, a subset of `HALTS` | `viewer.py` |
| `SLUG`, `CHANGE_ID` | the patterns of D8 | each copy of them |
| `GIT_TIMEOUT`, `SSH_COMMAND` | `60` and `ssh -o ConnectTimeout=15 -o BatchMode=yes` | `conduct.py`, `pin.py`, `brief_check.py` |

### D2

Each subset equals the contents its reader holds today, in the same order. `run.py` lacks `cut` and stays so: that is a reading for the pool, not a decision here. The `brief_check.py` word `"hard"` in `depth()` is the brief's depth, not a phase rating, and stays.

### D3

`ROLES = mflib.line.ROLES` is no copy of the words, so the structure rule of D9 lets it stand. `HOSTS` of `brief_check.py` goes, because its reader can read `EXECUTORS` of the home. `ROLES` of `overlap.py` goes, because its reader takes `mflib.findings.BLOCKS`, which stays where it is.

### D4

`layout.scratch()` holds the body of the conductor's `_scratch`, beside `scratch_parent` and `SCRATCH_PREFIX`. `conduct.py` keeps `GIT_TIMEOUT` and `SSH_COMMAND` as bindings, so the tests that set `GIT_TIMEOUT` in its namespace still reach its calls. `CYCLE_FILES` keeps the pair `brief_check.py` and `conduct.py`, because the dependency table's names stay until the brief has a module of its own.

### D5

The four `choices=("claude", "codex")` of the conductor read `mflib.line.EXECUTORS`. `modelsfile.split_host(word)` returns the host, empty when the word has no `/`, and the model; `modelsfile.text` and `brief_check.models` both call it. The `executor == "codex"` branches stay.

### D6

`PREFIXES` is `conformance` to `R` and `adversarial` to `S`; `ROLE_OF` is its inverse. A card id names its role as `ROLE_OF.get(id[:1])`, and an id with an unknown prefix reads as conformance, as its sites read it today.

### D7

`HALTS` and `NEEDS_YOU` sit in the home, and `NEEDS_YOU` is a literal in the viewer's order. `findings.py` binds `CLEAN` and `CHANGES_REQUESTED` from `VERDICTS`, and `converge.py` reads the second. No list of efforts is added: none exists today, and adding one is a new rule.

### D8

`SLUG` is `[a-z0-9]+(?:-[a-z0-9]+)*` and `CHANGE_ID` is `(\d+)-(SLUG)`, both from the conductor's text, and every use is a `fullmatch`. `gate_check.py` took `[a-z0-9][a-z0-9-]*`; its callers pass a change id, so only `probe` and its like change: they are refused, with exit 2 and `--change: not a change id`. This is the one behaviour change: the first phase pins today's answer, and the third flips it.

### D9

The lists kind runs over every file under `skills/` and `scripts/` outside `skills/mflib/`; tests are not under those folders.

- **Found:** a literal tuple, set or list of several strings, all values of one tuple table of `line.py`.
- **Held:** it fails unless `LIST_SITES` lists the file and the items.
- **Shrinks:** a listed site that is gone fails the test, as in the other lists.
- **Not judged:** a map, such as `PREFIXES` or `findings.BLOCKS`, and the patterns and settings. The identity case of the third phase holds the change-id pattern to the home's object.

### D10

`PARTS`, `HOSTLESS`, `SKIPPABLE` and `CHECKS` of `brief_check.py` read the home's names: `CHECKS = (*mflib.line.ROLES, "fix")`. `STAGES` and `SPENT` of `run.py` stay, because `STAGES` holds `catch-up`, which is no station.

### D11

- **First:** each list pinned by a literal, through the name its reader keeps, and each survivor of the mutation run by a case.
- **Second:** the home and the rule, with today's sites listed.
- **Third:** the cycle broken and the change id taken; the one phase rated hard.
- **Fourth:** the readers moved, each list's sites shrinking.
- **Fifth:** the record.

### D12

D96 is titled *The line's own words live once, in `skills/mflib/line.py`*.

- **Says:** the stations, roles, executors, bump kinds, phase ratings, halt stages, the change-id patterns and the remote call's settings stand once in the home. A script binds its list to the home's table, and `tests/test_structure.py` fails a literal list of them outside the home.
- **Accepts:** a binding of the same name in each reader; the lists of `brief_check.py` and `run.py` that hold a word of their own; the sites `LIST_SITES` lists.
- **Rejected:** a module per list; a rename in each reader; a list of efforts.
- **Amends:** D83, which gains the lists kind.

The recipes lose the edits the home removes and gain *A new converge role*. The threat model is untouched: `skills/mflib/*` is already a surface.

## Tests

The change adds unit tests only, and no end-to-end test. Counts are read from the command beside each row. No test is deleted or merged, so no table of retired tests applies.

| file | layer | holds | counted by |
|---|---|---|---|
| `tests/test_list_pins.py` | unit | a literal pin per list, through the name its reader keeps; the change-id patterns of each script | `uv run pytest tests/test_list_pins.py --collect-only -q` |
| `tests/test_line.py` | unit | each table of the home by literal, the subsets, the inverse map | `uv run pytest tests/test_line.py --collect-only -q` |
| `tests/test_structure.py` | unit | the lists kind: planted, listed, stale, exempt; the lists the phases shrink | `uv run pytest tests/test_structure.py --collect-only -q` |
| `tests/test_pin.py` | unit | the remote call: scratch as `GIT_DIR`, the operator's `core.sshCommand`, the timeout | `uv run pytest tests/test_pin.py --collect-only -q` |
| `tests/test_conduct.py` | unit | the foreign `--executor` and bump refused; the scratch call | `uv run pytest tests/test_conduct.py --collect-only -q` |
| `tests/test_brief_check.py` | unit | `--write` refuses trailing text; a later host after a skip's error | `uv run pytest tests/test_brief_check.py --collect-only -q` |
| `tests/test_converge.py` | unit | a pick of an `R` and an `S` id; a changes-requested file with no open card | `uv run pytest tests/test_converge.py --collect-only -q` |
| `tests/test_cut_check.py` | unit | row I13 passes `bump: patch` | `uv run pytest tests/test_cut_check.py --collect-only -q` |
| `tests/test_awake.py` | unit | the id `-slug` refused | `uv run pytest tests/test_awake.py --collect-only -q` |
| `tests/test_gate_check.py` | unit | `--change probe`: taken today, refused after | `uv run pytest tests/test_gate_check.py --collect-only -q` |
| `tests/test_layout.py` | unit | `scratch()` | `uv run pytest tests/test_layout.py --collect-only -q` |
| `tests/test_modelsfile.py` | unit | `split_host` | `uv run pytest tests/test_modelsfile.py --collect-only -q` |
| `tests/test_metric_scripts.py` | unit | a shadow checker's spend counts as a checker's | `uv run pytest tests/test_metric_scripts.py --collect-only -q` |
| `tests/test_review_metrics.py` | unit | the shadow checker; an old-era role names its repeat's executor | `uv run pytest tests/test_review_metrics.py --collect-only -q` |

Each pin sits at the lowest layer that can fail for it ([T1](../../../skills/mf-build/SKILL.md)): a name read from a loaded namespace, never a subprocess. The new cases extend the file of the script they pin, per T2, and the literal pins share one new file because no earlier test spans the scripts.

## Dependencies

None.

## Risks / Trade-offs

- A binding holds one word where a literal held four, so a reader that mutates its list would now mutate the home's: every table is a frozen tuple or a read-only map.
- The lists rule can flag a literal that only looks like a table, such as a pair of stations in a message. Such a site goes on `LIST_SITES` with its reason, or reads the home.
- The strict `--change` of `gate_check.py` refuses a value a caller once passed. Every caller passes a change id, and the first phase pins today's answer so the flip of the third is seen.
- `next_tag.py` loads the home for the first time, so it gains the seed line, and its row of `docs/modules.md` gains `line.py`.
- A task of the fourth phase can leave a site the lists rule would find. The rule's own run in each phase's check finds it before the phase ends.

## Verdict

Ready to build in the phases of [tasks](tasks.md). Each phase ends on a green `make check`, and the last on a green gate. The one change of behaviour is the strict `--change` of `gate_check.py`, the payment of `0156·S1`.
