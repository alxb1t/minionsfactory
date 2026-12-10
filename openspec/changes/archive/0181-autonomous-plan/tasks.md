# Autonomous plan — tasks

The phases: the pins and the check, the brief ships, the roadmap, the mutation budget, the planner, the package stop, the archive alone. Each is green on its own.

## Progress

- [x] 1 — pins and the check · moderate
- [x] 2 — the brief ships · hard
- [x] 3 — the roadmap · moderate
- [x] 4 — the mutation budget · moderate
- [x] 5 — the planner · hard
- [x] 6 — the package stop · moderate
- [x] 7 — the archive alone · moderate

## 1 — pins and the check

- [x] 1.1 Pin first: add `test_a_brief_with_inside_links_stays_ready` to `tests/test_brief_check.py`. A brief built from its `_READY` holds `[a](docs/x.md)`, `<https://example.org>`, a `#` anchor, a fenced block holding `../x` and an indented block holding `[x]: ../y`, and prints `brief: ready for the cut`.
  Verify: `uv run pytest tests/test_brief_check.py -k inside_links -q` exits `0`.
- [x] 1.2 Pin first: add `test_a_slash_command_and_a_gitignore_line_are_no_path` to `tests/test_brief_check.py`: the spans `/mf-plan`, `/local/`, `decide: recommended` and `facts.py:24` leave the same brief ready ([D27](design.md#d27)).
  Verify: `uv run pytest tests/test_brief_check.py -k slash_command -q` exits `0`.
- [x] 1.3 Add `REFACTORING = "refactoring"`, `refactoring_dir(tree)` and `refactoring_rel()` to `skills/mflib/layout.py` beside `debt_dir` and `debt_rel` ([D13](design.md#d13)), and `test_the_refactoring_folder_is_named_in_layout` to `tests/test_layout.py`.
  Verify: `uv run pytest tests/test_layout.py -k refactoring -q` exits `0`.
- [x] 1.4 Add to `skills/mf-plan/scripts/brief_check.py` the outside check of [D27](design.md#d27): link and image targets, reference definitions and inline code spans, read from the markdown-it tokens it already holds, joined to `found` in `main` as `brief: halt — line <n>: names a place outside the repository: <text>`. Add `test_a_brief_naming_a_place_outside_halts` to `tests/test_brief_check.py` for `[a](../x)`, a span of a home path of three components, built from parts as `tests/test_guardrails.py` builds its needles, `[a](file:///x)` and `[x]: ../y`. Its `test_a_fact_out_of_grammar_halts` cases `../x/y.py:1` and `/etc/passwd:1` now print the outside line beside the fact's: edit their expected output ([D33](design.md#d33)).
  Verify: `uv run pytest tests/test_brief_check.py -k outside_halts -q` exits `0`.
- [x] 1.5 Add to `skills/mf-plan/scripts/brief_check.py` the mode `--outside <brief>`, which prints those lines alone and exits 1 when it prints one, and `test_the_outside_flag_prints_those_lines_alone` to `tests/test_brief_check.py`.
  Verify: `uv run pytest tests/test_brief_check.py -k outside_flag -q` exits `0`.
- [x] 1.6 Run the test files this phase edits, with the structure rules, which hold the layout module's strings.
  Verify: `uv run pytest tests/test_brief_check.py tests/test_layout.py tests/test_structure.py -n auto -q` exits `0`.

## 2 — the brief ships

- [x] 2.1 In `skills/mf-cut-change/scripts/cut_context.py`, make `scaffold` write `brief.md`, the text of `brief` as read, beside the other files ([D24](design.md#d24)): refused with the others when it exists, named in the printed line, and in the module docstring. It first runs `brief_check.py --outside` and writes none, exit 1, when that prints a line.
  Verify: `git grep -n -F 'brief.md' -- skills/mf-cut-change/scripts/cut_context.py` prints a line.
- [x] 2.2 Add `test_the_scaffold_copies_the_brief` (byte for byte), `test_the_scaffold_refuses_a_brief_copy_that_exists` and `test_the_scaffold_refuses_a_brief_naming_a_place_outside` to `tests/test_cut_context.py`; its `test_the_scaffold_refuses_a_file_that_exists` and `test_the_tasks_scaffold_lists_each_phase` take `brief.md` into what they expect.
  Verify: `uv run pytest tests/test_cut_context.py -n auto -q` exits `0`.
- [x] 2.3 In `skills/mf-cut-change/SKILL.md`: Step 6 names the files the scaffold writes, `brief.md` as the brief's copy; the unattended switch adds its `C<n>` rows to `openspec/changes/<change-id>/brief.md` before the commit, `<n>` one above that copy's last `C` row, naming nothing outside the repository; the `Cut` line stays in the brief it was given, after the commit; *Never* names each.
  Verify: `git grep -n -F 'openspec/changes/<change-id>/brief.md' -- skills/mf-cut-change/SKILL.md` prints a line.
- [x] 2.4 In `skills/mf-supervise/SKILL.md` add to the table of what the supervisor may not do: edit the change's `brief.md`, which is the cut's record, read as evidence.
  Verify: `git grep -n -F 'brief.md' -- skills/mf-supervise/SKILL.md` prints a line.
- [x] 2.5 Run the skill tests, which read both skills' text.
  Verify: `uv run pytest tests/test_skills.py tests/test_cut_context.py -n auto -q` exits `0`.

## 3 — the roadmap

- [x] 3.1 Write `skills/mf-plan/scripts/roadmap.py`, a `uv` script with `dependencies = []` and the seed of `brief_check.py`: `next [--ref <rev>]` by [D25](design.md#d25) and [D26](design.md#d26), the folder from `mflib.layout.refactoring_rel()`, the archive from `git ls-tree --name-only`, an absent archive none.
  Verify: `uv run --script skills/mf-plan/scripts/roadmap.py --help` exits `0`.
- [x] 3.2 Add `tests/test_roadmap.py` with `test_next_prints_the_first_row_not_archived`, `test_a_suffix_is_no_archive_of_a_slug`, `test_next_prints_done`, `test_a_draft_is_printed`, `test_a_malformed_roadmap_is_refused` and `test_ref_names_the_revision`, each on a repository it makes in `tmp_path`.
  Verify: `uv run pytest tests/test_roadmap.py -n auto -q` exits `0`.
- [x] 3.3 Add the row of `skills/mf-plan/scripts/roadmap.py` to `docs/modules.md`, layer `station`, the files it names after the table's rule; `tests/test_structure.py` fails without it.
  Verify: `git grep -n -F 'skills/mf-plan/scripts/roadmap.py' -- docs/modules.md` prints a line.
- [x] 3.4 Write `docs/refactoring/plan.md`, `docs/refactoring/roadmap.md` and `docs/refactoring/drafts/brief.md` as the blocks of [the tracked files](design.md#the-tracked-files), word for word, and add `test_the_tracked_plan_files_name_nothing_outside` to `tests/test_roadmap.py`, which runs the outside check of `brief_check.py` over `plan.md`, `roadmap.md` and each file of `drafts/`.
  Verify: `grep -n -F 'drafts/brief.md' docs/refactoring/roadmap.md` prints a line.
- [x] 3.5 Add to the table of `docs/README.md` a row for `docs/refactoring/`, the line's plan, its roadmap and its parked drafts.
  Verify: `git grep -n -F 'docs/refactoring' -- docs/README.md` prints a line.
- [x] 3.6 Run the tests the phase touches, with the structure rules and the guardrails over the new tracked files.
  Verify: `uv run pytest tests/test_roadmap.py tests/test_structure.py tests/test_guardrails.py -n auto -q` exits `0`.

## 4 — the mutation budget

- [x] 4.1 In `skills/mf-mutate/scripts/mutate.py` add `--budget <seconds>`, a finite float over 0 (`nan` and `inf` refused), by [D28](design.md#d28) and [D31](design.md#d31): `run_lines` takes the deadline first, before the copies and the baseline, `Run` holds it, `claim` starts no test past it and marks the run out of time, `run_lines` prints the budget line and returns 3 before it looks for a survivor, and `refuse_lines_flags` refuses the flag in the replay and the turns.
  Verify: `uv run --script skills/mf-mutate/scripts/mutate.py --help` prints `--budget`.
- [x] 4.2 Add to `tests/test_mutate.py`, beside `test_the_cap_stops_a_run_and_exits_three`: `test_the_budget_stops_a_run_and_exits_three`, `test_a_budget_with_a_survivor_still_exits_three`, `test_the_replay_and_the_turns_refuse_the_budget`, `test_a_budget_of_zero_or_less_is_refused` and `test_the_settings_file_refuses_a_budget_key`. A test stands in the clock; it sleeps nowhere.
  Verify: `uv run pytest tests/test_mutate.py -k budget -n auto -q` exits `0`.
- [x] 4.3 In `skills/mf-mutate/SKILL.md` add `--budget <seconds>` to the flags and say exit 3 means the cap or the budget ended the run, a survivor possible under a budget.
  Verify: `git grep -n -F -e '--budget' -- skills/mf-mutate/SKILL.md` prints a line.
- [x] 4.4 Run the whole mutate suite, which the existing cap and refusal tests are in.
  Verify: `uv run pytest tests/test_mutate.py -n auto -q` exits `0`.

## 5 — the planner

- [x] 5.1 In `skills/mf-plan/SKILL.md` add the parameters `decide` and `mutate` (`mutate=<folder>`), with `what` optional under the switch ([D29](design.md#d29), [D30](design.md#d30)). Step 1 runs `roadmap.py next` when `what` is absent and halts on `done`; Step 3 reads the folder's survivors into `## Facts`.
  Verify: `git grep -n -F 'mutate=<folder>' -- skills/mf-plan/SKILL.md` prints a line.
- [x] 5.2 In `skills/mf-plan/SKILL.md` put [D6](design.md#d6) as `decide=recommended` into Steps 4 and 6 and *Never*. Step 4 answers each question by its recommendation and stops on a package, a premise conflict, a `**HUMAN` phase, no clear recommendation or a surface of the threat model, the question under `## Open`; Step 6 confirms its own table and queues as `then=ship`; *Never* adds that the plan runs no mutation.
  Verify: `git grep -n -F 'decide=recommended' -- skills/mf-plan/SKILL.md` prints a line.
- [x] 5.3 Add `("mf-plan", "scripts/roadmap.py")` to `_METRICS_SCRIPTS` in `tests/test_skills.py`, so the plan skill must name the script.
  Verify: `uv run pytest tests/test_skills.py -n auto -q` exits `0`.
- [x] 5.4 Edit D58 in `docs/decisions.md` where it lives: the unattended switch's `C<n>` rows are logged in the change's `brief.md`, not in the brief outside the tree.
  Verify: `git grep -n -F 'brief.md' -- docs/decisions.md` prints a line.
- [x] 5.5 Edit D59 in `docs/decisions.md` where it lives: under `decide=recommended` the person's yes at the close is the planner's own confirm, and the planner queues as `then=ship` does.
  Verify: `git grep -n -F 'own confirm' -- docs/decisions.md` prints a line.
- [x] 5.6 In `docs/decisions.md` add `### D103`, the planner decides by its recommendations and a mutation run has a wall budget, and `### D104`, the line's plan is tracked and the brief ships with its change, in *Planning* after D80, each with *Why*, *Accepts*, *Rejected* and *Amends* (D59 for D103, D58 and D6 for D104), and add both ids to the index lines of the page's head. Edit D6 in `docs/decisions.md` where it lives, as D58 is: a change's record is `proposal.md`, `design.md`, `tasks.md`, the spec delta and `brief.md`, the brief the cut copied into it; no other planning document is kept beside them.
  Verify: `git grep -n -F '### D104' -- docs/decisions.md` prints a line.
- [x] 5.7 Run the record's tests: the skills' text, the structure rules and the guardrails.
  Verify: `uv run pytest tests/test_skills.py tests/test_structure.py tests/test_guardrails.py -n auto -q` exits `0`.

## 6 — the package stop

- [x] 6.1 Pin first: add `test_decided_halts_on_a_dependencies_row` to `tests/test_brief_check.py`. A brief built from its `_READY` with one `## Dependencies` row, checked with `--decided`, prints `brief: halt — a package needs the person: <item> <package>` and exits `1`; the same brief with `None.` prints `brief: ready for the cut` ([D6](design.md#d6)).
  Verify: `uv run pytest tests/test_brief_check.py -n auto -q -k decided` exits `0`.
- [x] 6.2 Add the flag `--decided` to `skills/mf-plan/scripts/brief_check.py`, beside the full check and outside its modes: each `## Dependencies` row prints `brief: halt — a package needs the person: <item> <package>`, joined to `found` in `main`, so the check exits `1` ([D6](design.md#d6)).
  Verify: `uv run --script skills/mf-plan/scripts/brief_check.py --help` prints `--decided`.
- [x] 6.3 In `skills/mf-plan/SKILL.md`, Step 6's check under `decide=recommended` runs `brief_check.py --decided <brief>`; exit 1 is the package stop: nothing is queued, the row stays under `## Open`, and the close-out names the package.
  Verify: `git grep -n -F 'brief_check.py --decided' -- skills/mf-plan/SKILL.md` prints a line.
- [x] 6.4 In `THREAT_MODEL.md`: *Trust boundaries* says that under `decide=recommended` the planner's own confirm is the yes that queues its cut and joins a run's merges and pushes, never a package's approval, which `brief_check.py --decided` holds; *Entry points* names the planner under the switch, which reads the target's text as evidence; *Surfaces* names the stops of `skills/mf-plan/SKILL.md`, the package stop held by a script and the premise conflict, no clear recommendation and a threat-model surface held by prose.
  Verify: `git grep -n -F 'decide=recommended' -- THREAT_MODEL.md` prints a line.
- [x] 6.5 Run the tests this phase reaches: the brief check, the skills' text, the structure rules and the guardrails.
  Verify: `uv run pytest tests/test_brief_check.py tests/test_skills.py tests/test_structure.py tests/test_guardrails.py -n auto -q` exits `0`.

## 7 — the archive alone

- [x] 7.1 In `skills/mf-plan/scripts/roadmap.py` take `open_versions` out: `next_row` reads `archived(ref)` alone, as [D5](design.md#d5), [D25](design.md#d25) and [D26](design.md#d26) say, and the docstrings of `done` and `next_row` say "archived" and no longer "or open" or "nor on a branch". Delete `test_a_version_open_on_a_branch_is_no_next_row` from `tests/test_roadmap.py`, the test the round-1 fix added and the `## Tests` table never named.
  Verify: `grep -c open_versions skills/mf-plan/scripts/roadmap.py` prints `0`.
- [x] 7.2 In `skills/mf-plan/SKILL.md`, Step 6's item 3 runs `conduct.py status` under `decide=recommended` too and asks nothing there: when it names a version or a queued cut whose id is `<digits>-<slug>` for the slug of a `## For the cut` item, that is the same slug stop ([D6](design.md#d6)): queue nothing, leave the row under `## Open` and name the entry in the close-out.
  Verify: `git grep -n -F 'same slug' -- skills/mf-plan/SKILL.md` prints a line.
- [x] 7.3 In `THREAT_MODEL.md`, *Surfaces* adds the same slug stop to the stops of `skills/mf-plan/SKILL.md` held by prose, beside the premise conflict and the surface of the threat model.
  Verify: `git grep -n -F 'same slug' -- THREAT_MODEL.md` prints a line.
- [x] 7.4 Run the tests this phase reaches: the roadmap, the skills' text, the structure rules and the guardrails.
  Verify: `uv run pytest tests/test_roadmap.py tests/test_skills.py tests/test_structure.py tests/test_guardrails.py -n auto -q` exits `0`.
