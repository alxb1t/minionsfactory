---
bump: minor
version: v0.137
---

# Factory local

The run state moves from `.minions/` to `.factory/local/`, by an upgrade step in the conductor that runs at a repository's first run after the pin with no version open.

Reading map: [design](design.md) holds the decisions, the test cost and the risks, [tasks](tasks.md) its phases: the pins, the seam, the step, the edges, the prose and the record.

## Why

`.minions/` is a second dot-folder beside `.factory/`, which already holds the committed debt. One folder, `.factory/`, with `local/` ignored inside it, gives a repository one place for the line's files. The move touches every repository the line runs in, so it is a step the conductor runs once per repository, not a manual migration: `factory-folder` left the old debt file "until the version that moves the run state".

## What Changes

- `skills/mflib/layout.py` picks the run directory: `.factory/local` where `.factory/.gitignore` stands, else `.minions`. Every site that spelled the old folder, and every rebuild of the primary from a run directory, goes through the pick.
- `conduct.py run` runs an upgrade step, after it holds its claim and the queue's lock, that commits `.factory/.gitignore`, the allowlist line, the old debt file's cards as files and a card for the tracked files that still name `.minions`, then fast-forwards and moves the folder in one system call. It skips, never halts, and says why in the start line.
- `conduct.py upgrade` runs the step by hand; `conduct.py upgrade --dry-run` prints what would move and be committed, and writes nothing.
- The step's commit is recorded in the home folder and passed by the push's check of the default branch.
- The gate's junit report is written to `.factory/local/test-report.xml` and read new first, then old.
- The skills' run-directory prose and the `mf-bootstrap` templates name the new folder; D92, D57 and D18 are amended and D94 is added.
- Requirements, in the delta of [sdd](specs/sdd/spec.md):
  - ADDED: the folder pick by `.factory/.gitignore`.
  - ADDED: the part-wise refusal of a run folder that is no folder.
  - ADDED: the upgrade step, its order and its skips.
  - ADDED: the claim and the lock the step runs under.
  - ADDED: the record of the step's commit and the push's reading of it.
  - ADDED: the dry run.
  - ADDED: the gate's report read under the new name first, then the old.
  - MODIFIED: The bootstrap writes the target layout.
  - MODIFIED: Each release records its codebase.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `sdd`: the delta above.

## Impact

- Code: `skills/mflib/layout.py`, `skills/mflib/kept.py`, `skills/mflib/modelsfile.py`, `skills/mflib/marks.py`, `skills/mf-cut-change/scripts/cut_pre.py`, `skills/mf-ship/scripts/conduct.py`, `skills/mf-converge/scripts/converge.py`, `skills/mf-cut-change/scripts/cut_check.py`, `scripts/metrics/codebase.py`, `scripts/corpus.py`, the `Makefile`, `.gitignore` and `.betterleaks.toml`.
- Skills' prose: the run-directory sentence of `skills/mf-build/SKILL.md`, `skills/mf-cut-change/SKILL.md`, `skills/mf-integrate/SKILL.md`, `skills/mf-plan/SKILL.md`, `skills/mf-release/SKILL.md`, `skills/mf-rescue/SKILL.md`, `skills/mf-supervise/SKILL.md` and `skills/mf-ship/SKILL.md`, then `skills/mf-simplify/SKILL.md`, `skills/mf-cut-change/references/models.md`, `mf-build`'s staging line and the templates of `skills/mf-bootstrap/`.
- Docs: `docs/decisions.md`, `AGENTS.md`, `README.md`, `THREAT_MODEL.md`.
- Tests: the pin files and `tests/test_upgrade.py` are new; `tests/test_layout.py`, `tests/test_conduct.py`, `tests/test_plan_check.py`, `tests/test_kept.py`, `tests/test_evidence.py`, `tests/test_metric_scripts.py`, `tests/test_structure.py`, `tests/test_skills.py` and the tests [design](design.md#tests) names turn or grow.
- The `Makefile` is a gate makefile: the run needs the person's approval of its edited lines before the build.
- A repository that adopts the move gains `.factory/` content by the step's commit: `.factory/.gitignore` and a card file for each old debt card.

## Not in this change

- The other repositories' move itself: each moves at its own first run after the pin, isekai by the planner's hand with `conduct.py upgrade` when its line is idle.
- The removal of the upgrade step, and of the old debt file's fallback with it: a later version, when no repository is left on `.minions`.
- The messages, docstrings and comments that spell `.minions`, the docs' and specs' lines that only spell the folder's name, and the test literals that assert them: the patch that follows this version.
- `scripts/metrics/conformance.py`'s `minions` metric and its name.
- conciera-factory and the cn fork's repositories: no step runs there until the person reads the dry run.
