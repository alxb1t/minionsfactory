# Halts — design

Each halt kind's words are spelt once in `skills/mflib/halts.py`: a producer builds its text through the home, a consumer tests it through the home and keeps its match, and the cause table reads the same words. Verdict: ready to build, in the phases of [tasks](tasks.md).

## Context

A converge halt reaches the conductor as free text in the status log's `halt — <reason> · head <sha>` line. Producers spell a kind and consumers match it by their own spelling, at the start of the text or anywhere in it. [D96](../../../docs/decisions.md#d96--the-lines-own-words-live-once-in-skillsmflibline-py) and [D98](../../../docs/decisions.md#d98--commit-subjects-and-trailers-live-once-in-skillsmflibcommitspy) did this for the line's lists and the commit subjects; this change does it for halts.

```
  converge · release · cut_check ──┐
  gate_check · verify_check        ├─ build ─▶ one text in skills/mflib/halts.py ◀─ test ── conduct.py · converge.py
  conduct.py (limit, re-plan, …) ──┘            (words · builders · holds · leads)          findings.halt_ids · viewer
                                                        ▲
                                          cause_of's rows read the words
```

## Goals / Non-Goals

- Goal: each routed kind's words have one spelling, in `halts.py`; no script outside `skills/mflib/` spells them.
- Goal: no halt changes its route or its cause: each consumer keeps the match it made, `startswith` or `in`.
- Non-goal: the drift between readings of [D7](#d7), each of which would change a route or a cause.
- Non-goal: the commit subjects (6b1) and the marks' writer command (6b3).

## Decisions

| id | decision | because | rejected |
|---|---|---|---|
| [D1](#d1) | `skills/mflib/halts.py` holds the words of each kind, a builder for each text a script writes, the predicates `holds` and `leads`, and the constants `FINAL`, `DEBT_STEP` and `WORKER`, which replace those of `conduct.py` and `statuslog.py` | Q341. A text spelt where it is written and again where it is read drifts | a matcher function per kind; extending `statuslog.py` |
| [D2](#d2) | A consumer tests a halt with `holds` or `leads` over the home's word, in the mode it tested in before | Q341. A predicate per mode keeps every site's semantics | one mode for all; a regex per kind |
| [D3](#d3) | The conductor's cause rows for the kinds are built from the home's words; `runlog.CAUSES` keeps the cause words; `findings.halt_ids` partitions at the home's lead | Q342. The same words, the same routes | a cause table in the home |
| [D4](#d4) | `tests/test_structure.py` gains a halts kind: outside `skills/mflib/`, no string or f-string part holds a kind's words; its list starts with today's sites and is empty after phase 4 | Q344. As the other kinds hold their lists | a phrase scan of the scripts |
| [D5](#d5) | Phase 1 pins each producer's text and each consumer's route by a literal halt, and the cases A1–A6 of the mutation run | Q345, Q350–Q352. A refactor that moves words keeps what its tests do not name | a refactor first, tests after |
| [D6](#d6) | `verify_check.py`, the viewer and the conductor's Codex message tests take the home's words too | Q344. The list empties only when every site holds the home | a permanent list for those sites |
| [D7](#d7) | Drift between readings is recorded, not settled | Q343. Each would change a halt's route or cause | an agreed drift without the person |
| [D8](#d8) | D100 records the home; fix notes close D83, D88 and D90; the delta adds one requirement and modifies two | Q347. The brief's D99 was taken by `0177-checks`, so the record takes D100 | a modified requirement for each halt word |
| [D9](#d9) | The phases are pins, the home, the producers, the consumers, the record | Q346. Each phase ends green; a case red before the move cannot be a pin | one phase for producers and consumers |

### D1

`halts.py` is a home module: it names no other file of the home, loads `re` alone, and gives each name a type and a docstring. A kind has a stem and, where a producer adds punctuation, a lead built from it, so a consumer that tested the stem alone keeps testing it.

| name | text |
|---|---|
| `CAP` | `cap reached` |
| `AMEND`, `AMEND_LEAD` | `amend needed`, `amend needed — ` |
| `VERIFY` | `verify: halt` |
| `LIMIT`, `LIMITED` | `usage limit`, `a usage limit` |
| `REPLAN`, `REPLAN_LEAD` | `re-plan`, `re-plan: ` |
| `CONFLICT` | `semantic conflict` |
| `DROP`, `RESUME` | `release: drop — `, `release: resume — ` |
| `CUT` | `cut_check: halt — ` |
| `FINAL` | `final — `, replacing the literal of `conduct.py` |
| `DEBT_STEP`, `WORKER` | the tuple and the pattern, deleted from `statuslog.py` |

| builder | text |
|---|---|
| `cap_blockers(left, security, picked)` | `cap reached, R1, S1 open · security S1 · pickup R2`, the lists joined by `, `; the parts after `open` only when their list holds an id |
| `cap_fix(why)` | `cap reached — the gate is red, exit 1 after one more fix pass` at `the gate is red, exit 1` |
| `amend_needed(tail)` | `amend needed — R1, S2` at `R1, S2` |
| `verify_halt(tail)` | `verify: halt — 1.1, 1.2` at `1.1, 1.2` |
| `stopped(cause, named="")` | ` · stopped by a usage limit · resets 5:50 PM` at `LIMITED`, ` · resets 5:50 PM` |
| `fixer_limited(when, window="")` | `codex usage limit — the fixer · resets 5:50 PM · the 5h window` at `5:50 PM`, ` · the 5h window`; `window` is the whole piece, as the caller builds it |
| `replan(refused)` | `re-plan: R1 S1` at `R1 S1` |
| `conflict(note)` | `semantic conflict: integrate.md` at `integrate`, the note's path without its suffix |
| `conflict_held(note)` | `integrate halted — semantic conflict, see integrate.md` |
| `drop(tag)`, `resume(tag)` | `release: drop — v0.2.0 and its commit`, `release: resume — v0.2.0` |
| `cut_halt(text)` | `cut_check: halt — I4 — why` at `I4 — why` |

`holds(word, text)` is `word in text`; `leads(word, text)` is `text.startswith(word)`.

### D2

Each row names the function that tests, the predicate it takes and the words, as the function tests today.

| consumer | predicate | words |
|---|---|---|
| `converge.gated` | `leads`, per line | `VERIFY` |
| `converge.before_round` | `holds`, negated | `LIMIT`, `VERIFY` |
| `converge.unanswered` | `leads` | `CAP` |
| `converge.answered_amends` | `leads`, then `removeprefix` | `AMEND_LEAD` |
| `conduct._before_round` | `holds`, negated | `LIMIT`, `VERIFY` |
| `conduct._amendable` | `holds` | `VERIFY`, `AMEND` |
| `conduct._rescue_amends` | `holds` | `AMEND` |
| `conduct.stage_of`, `conduct._is_cap`, `conduct.grant` | `holds` | `CAP` |
| `conduct.Run.rescue` | `holds` | `VERIFY`, `LIMIT` |
| `conduct.Run.design_cap` | `holds`, negated · `leads` | `CAP` · `REPLAN_LEAD` |
| `conduct.Run.supervise` | `holds` · `leads` | `LIMIT` · `CONFLICT` |
| `conduct.Run.stage` | `leads` | `CONFLICT` |
| `conduct.Run.advance` | `leads` | `DROP`, `RESUME` |
| `conduct._cut_checked` | `leads` | `CUT` |
| `conduct._codex_limit`, `conduct.usage_limit` | `holds` over the lowercased text | `LIMIT` |

`conduct.py` keeps the names `CUT_HALT` and `FINAL`, bound to `halts.CUT` and `halts.FINAL`: `tests/test_conduct.py` reads `CUT_HALT`.

### D3

`_ANCHORED` names no kind, so it stays. The `_HELD` rows of `limit`, `amend`, `cap` and `plan-text` are built from the home's words with `re.escape`, each matching what it matched: `limit` from `LIMIT` and `limited until`, `amend` from `AMEND`, `cap` from `CAP` and `^` + `REPLAN`, `plan-text` from `VERIFY`. The row for a worker, `gate-red` and the other `_ANCHORED` rows keep their regexes: no kind of [D1](#d1) is theirs. `findings.halt_ids` partitions at `halts.AMEND_LEAD`; `runlog.CAUSES` is unchanged.

### D4

`HALT_WORDS` holds `cap reached`, `amend needed`, `verify: halt`, `usage limit`, `re-plan: `, `semantic conflict`, `release: drop — `, `release: resume — ` and `cut_check: halt — `. `check_halts(root, listed=HALT_SITES)` reports `<file> spells <words>` for each string constant outside `skills/mflib/` and outside docstrings that contains them, through `_against`; tests are not scanned. `re-plan: ` carries its colon: `re-planned` and `a re-plan` are no kind. `HALT_SITES` starts with these pairs, and the tasks of the producers' and the consumers' phases remove them:

| file | words |
|---|---|
| `conduct.py` | all nine |
| `converge.py` | `cap reached`, `amend needed`, `verify: halt`, `usage limit` |
| `gate_check.py`, `verify_check.py` | `verify: halt` |
| `release.py` | `release: drop — `, `release: resume — ` |
| `cut_check.py` | `cut_check: halt — ` |
| `viewer.py` | `usage limit` |

### D5

Phase 1 pins, on today's code, the text each producer writes and the route each consumer takes by a literal halt. It adds the cases of the mutation run, each a test at its call:

- A1: a build or integrate hold over a `verify: halt` converge halt is not diagnosed.
- A2: a non-converge hold over a `usage limit` converge halt is rescued.
- A3: `design_cap` counts only this change's `re-plan:` halts.
- A4: a blocker `R1` does not match a named `R12`.
- A5: `design_cap` on an unread card file returns False and raises nothing.
- A6: an integrate halt that is no semantic conflict is not supervised.

The survivors recorded as equivalent get no case: `return False` read for truth only, the `named` and `blockers` swap, and the first-character drops of the substring tests, which the pins of each producer's exact text hold once the words move. The converge-halt and cap routes, the head and worker readings, `cause_of`'s rows and converge's readers had no mutation run; the literal pins and `_CAUSE_CASES` of `tests/test_conduct.py` hold them.

### D6

These sites outside the brief's list of producers hold a kind's words, and take the home's:

- `verify_check.py` prints `verify: halt — I19: …` through `halts.verify_halt` and loads the home after its folder's seed line.
- The viewer's `usage limit` row takes `halts.LIMIT`, its text unchanged.
- The conductor's tests of a Codex message, `"usage limit" in message.lower()` and its twin in `usage_limit`, take `holds(LIMIT, …)`.

### D7

Readings left as they are: the cause table's worker row against the worker pattern; `HALT_HEAD` against `HALTED`; `cap reached, …` against `cap reached — …`; `amend needed` against `amend needed — `, each consumer keeping its own; `verify failed` and `plan edit refused`, routed nowhere and caused `other`. A later version settles one with the person's word.

### D8

`docs/decisions.md` gains `### D100` after D98 and in the index line of *The shape*; D83, D88 and D90 each close with a `Fix note (D100):`. `docs/recipes.md` gains *A halt kind*; `docs/modules.md` gains the `halts.py` row and the loads of each script that imports it.

The delta adds *One module spells the halt kinds' words* and modifies *The gate holds the structure rules* and *The run log's lines carry a build's phase, the load and a halt's cause*. It is in this change directory, so no task writes it. The threat model is not touched: `skills/mflib/*` is a surface already.

### D9

| phase | holds |
|---|---|
| 1 pins | the producers' texts, the consumers' routes, A1–A6 |
| 2 the home | `halts.py`, its tests, the moved constants, the module map, the kind with its full list |
| 3 the producers | converge, `gate_check.py`, `verify_check.py`, `release.py`, `cut_check.py`, the conductor |
| 4 the consumers | converge's readers, `halt_ids`, the conductor's routes and cause table, the viewer; the list empties |
| 5 the record | D100, fix notes, the recipe |

## Tests

The change adds unit tests and fake-host pins and no end-to-end run: a halt is text, held at the lowest layer ([T1](../../../skills/mf-build/SKILL.md)). A pin that starts the conductor's `Run` and passes 1 s is `slow`, as the repo marks a test over 1 s.

| layer | file | adds |
|---|---|---|
| unit | `tests/test_halts.py` | each builder's literal, `holds`, `leads`, the moved `DEBT_STEP`, `WORKER` and `FINAL` |
| unit | `tests/test_structure.py` | `check_halts`: holds on the tree, a planted word for each, an f-string part, a stale site, the home, a docstring |
| fake host | `tests/test_halt_pins.py` | a pin for each producer's text and each consumer's route, and A1–A6 |

Counts after the build: `uv run pytest tests/test_halt_pins.py tests/test_halts.py tests/test_structure.py --collect-only -q` lists each test it names. End-to-end runs added: none.

This change deletes and merges no test. `tests/test_debt_pins_converge.py` changes the import of `DEBT_STEP`, and no value it asserts.

## Dependencies

None.

## Risks / Trade-offs

- The cause rows are regexes built from words with `re.escape`: a slip changes a cause. `_CAUSE_CASES` and `test_a_converge_halt_is_classed_by_its_words` hold each row's cause before and after.
- A predicate per mode keeps today's asymmetry: `cap reached` after other words is a cap to the conductor and none to converge ([D7](#d7)).
- `verify_check.py` gains a load of the home and its seed line; it runs by `uv run` from this checkout, as `cut_pre.py` does, and `brief_check.py` and `cut_check.py` load it by its path, from which the seed line resolves.
- Debt cards stand on files this change edits: `0000·U1` on `.minions` names, `0176·S1` on the debt step of `converge.py`. Neither is paid here.

## Verdict

Ready to build in the phases of [tasks](tasks.md): the pins hold today's text and routes, the home and its kind come next, the producers move one script at a time under the kind's list, the consumers follow until the list is empty, the record last. Each phase ends on a green `make check`, the change on a green `make gate`.
