---
bump: minor
version: v0.146
---

# Autonomous plan

The first of two versions that run the refactoring line unattended: a planner that answers its own rounds by its recommendations, the line's plan and roadmap tracked under `docs/refactoring/`, the brief shipped with its change, and a wall-clock budget for mutation runs.

Reading map: [design](design.md) holds the decisions, the tracked files' text and the tests, [tasks](tasks.md) holds the phases.

## Why

The refactoring line is one version after another, each planned by a person who answers each round with the recommendation. Nothing tracked says which version is next, so a session that starts cold cannot take it. A brief the cutter edits lives outside the tree, so its change does not carry the decisions the cutter added; a mutation run has a cap of mutants and no wall-clock bound.

## What Changes

- `mf-plan decide=recommended`: the planner answers each question by its recommendation, confirms its own settled table, implies `then=ship`, and stops, queuing nothing, on a package, a premise conflict, a `**HUMAN` phase, a question with no clear recommendation or a change to the threat model's surfaces.
- `docs/refactoring/plan.md`, `roadmap.md` and `drafts/brief.md` are tracked; `skills/mf-plan/scripts/roadmap.py next` prints the first roadmap row whose change is not archived, or `done`; `layout.REFACTORING` names the folder.
- `cut_context.py --scaffold` copies the brief into the change as `brief.md`; the unattended cut adds its `C<n>` rows to the copy; the copy ships and archives with the change.
- `brief_check.py` fails a link or path of a brief that points outside the repository.
- `mutate.py --budget <seconds>` stops a run at the budget, lists the survivors so far and exits 3, its line saying `budget`.
- D103 the planner decides by its recommendations, and D104 the line's plan is tracked and the brief ships with its change, each with its requirement in `sdd/spec.md`.

Requirements the delta touches:

- MODIFIED `A cut starts from a scaffold of what the brief says`: `brief.md`, the copy, joins its files.
- MODIFIED `An unattended cut decides by the brief's switch`: the `C<n>` rows go to the copy.
- ADDED `A brief names nothing outside the repository`.
- ADDED `The line's plan is tracked and its roadmap names the next version`.
- ADDED `A mutation run stops at its wall-clock budget`.
- ADDED `A planner under the switch decides by its recommendations`.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `sdd`: the requirements above.

## Impact

- Code: `skills/mflib/layout.py`, `skills/mf-plan/scripts/brief_check.py`, `skills/mf-plan/scripts/roadmap.py` (new), `skills/mf-cut-change/scripts/cut_context.py`, `skills/mf-mutate/scripts/mutate.py`.
- Skill text: `skills/mf-plan/SKILL.md`, `skills/mf-cut-change/SKILL.md`, `skills/mf-mutate/SKILL.md`, `skills/mf-supervise/SKILL.md`.
- Tracked record: `docs/refactoring/`, `docs/decisions.md`, `docs/modules.md`, `docs/README.md`; the release folds the delta into the living spec.
- Tests: `tests/test_brief_check.py`, `tests/test_cut_context.py`, `tests/test_mutate.py`, `tests/test_layout.py`, `tests/test_structure.py`, `tests/test_skills.py`, `tests/test_roadmap.py` (new).
- No new package.

## Not in this change

- Feature versions on the line: the switch is for the refactoring line, whose versions move behaviour-preservingly.
- The run log on origin, the budget, the reader and the loop: `cloud-line`.
