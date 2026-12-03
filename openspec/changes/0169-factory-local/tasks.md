# Factory local — tasks

The phases move the run state to `.factory/local/`: the pins, the seam, the step, the edges, the prose and the record. Decisions are in [design](design.md); the tests each task adds are named in [Tests](design.md#tests).

## Progress

- [x] 1 — The pins · moderate
- [x] 2 — The seam · moderate
- [x] 3 — The step · hard
- [ ] 4 — The edges · moderate
- [ ] 5 — The prose · moderate
- [ ] 6 — The record · moderate

## 1 — The pins

- [x] 1.1 With `git mv` move `test_cases_AC.py.txt`, `test_cases_B1.py.txt`, `test_cases_B2.py.txt` and `test_cases_D.py.txt` of `openspec/changes/0169-factory-local/cases/` to `tests/test_local_pins_judged.py`, `tests/test_local_pins_push.py`, `tests/test_local_pins_run.py` and `tests/test_local_pins_reports.py`, in that order, per [D15](design.md#d15).
  Verify: `uv run pytest tests/test_local_pins_judged.py tests/test_local_pins_push.py tests/test_local_pins_run.py tests/test_local_pins_reports.py --collect-only -q` exits `0`.
- [x] 1.2 Run `uv run ruff format` and `uv run ruff check --fix` on the pin files, then answer what stays only by the edits [D15](design.md#d15) allows: a `# noqa: <rule>`, a wrap, a leading `_`, a reworded comment, a `# ty: ignore[<rule>]`, the docstring.
  Verify: `uv run ruff format --check tests/test_local_pins_judged.py tests/test_local_pins_push.py tests/test_local_pins_run.py tests/test_local_pins_reports.py` exits `0`, and `uv run ruff check tests/test_local_pins_judged.py tests/test_local_pins_push.py tests/test_local_pins_run.py tests/test_local_pins_reports.py` exits `0`.
- [x] 1.3 In `tests/test_local_pins_run.py` add the autouse fixture `ps` and its `_FAKE_PS` text, copied whole from `tests/test_conduct.py`, per [D15](design.md#d15). In the pins give `test_ev_the_evidence_reads_the_report_and_the_design_and_writes_evidence_md` the mark `# turns: D10`; in place of each other `# turns:` mark write the line `# kept by <decision>` that [Tests](design.md#tests) names.
  Verify: `uv run pytest tests/test_local_pins_judged.py tests/test_local_pins_push.py tests/test_local_pins_run.py tests/test_local_pins_reports.py -n auto -q` exits `0`, and `uv run ty check` exits `0`.

## 2 — The seam

- [x] 2.1 In `skills/mflib/layout.py` add `LOCAL`, `run_parts(primary)` and `run_primary(run)`; make `run_dir` join `run_parts`, and `beneath` stop at the nearest `.minions` part or a `.factory` part followed by `local`; the docstring says `run_parts` reads the disk ([D2](design.md#d2), [D3](design.md#d3)).
  Verify: `uv run pytest tests/test_layout.py -n auto -q` exits `0`.
- [x] 2.2 Add to `tests/test_layout.py` the tests `test_factory_pick_*`: `run_parts` for a file, a folder, a link and no name at `.factory/.gitignore`, `run_primary` of either folder, `beneath` at the `local` part, a claim and a run log under `.factory/local/runs`.
  Verify: `uv run pytest tests/test_layout.py -k factory_pick -n auto -q` exits `0`.
- [x] 2.3 In `skills/mflib/modelsfile.py` and `skills/mflib/marks.py` pass `*layout.run_parts(primary)` instead of `layout.MINIONS` to each `statefile.folder` and `statefile.open_folder` call ([D3](design.md#d3)).
  Verify: `uv run pytest tests/test_modelsfile.py tests/test_marks.py -n auto -q` exits `0`.
- [x] 2.4 In `skills/mf-cut-change/scripts/cut_pre.py` and `skills/mf-converge/scripts/converge.py` build each parts tuple that starts with `layout.MINIONS` from `*layout.run_parts(primary)` instead.
  Verify: `uv run pytest tests/test_cut_pre.py tests/test_converge.py -n auto -q` exits `0`.
- [x] 2.5 In `skills/mf-ship/scripts/conduct.py` pass `*mflib.layout.run_parts(primary)` instead of `mflib.layout.MINIONS` at each `_folder_fd`, `_remove_in` and `statefile.folder` call and parts tuple, `migrate_layout`'s `held` among them, and open `layout.RUNS` in `run()` through them ([D3](design.md#d3)).
  Verify: `uv run pytest tests/test_conduct.py tests/test_sandboxed.py -n auto -q` exits `0`.
- [x] 2.6 In `skills/mf-ship/scripts/conduct.py` read `mflib.layout.run_primary(runs)` where `runs.parent` rebuilt the primary, and in `scripts/corpus.py` where `minions.parent` did.
  Leave `skills/mf-converge/scripts/plan_check.py` as it is, per [D3](design.md#d3).
  Verify: `uv run pytest tests/test_conduct.py tests/test_corpus.py tests/test_run_dir_finders.py -n auto -q` exits `0`.
- [x] 2.7 In `_run_dir` of `skills/mf-ship/scripts/conduct.py` check each part of `run_parts` by `lstat`, no link followed, and halt naming the first part that is a link or no folder; in `Run.__init__` and `run()` open the runs folder part by part and refuse a file or a link as `Stop` code 2 ([D4](design.md#d4)).
  Verify: `uv run pytest tests/test_conduct.py tests/test_runlog.py -n auto -q` exits `0`.
- [x] 2.8 Add the tests `test_factory_refusal_*` to `tests/test_conduct.py` and `tests/test_plan_check.py`: a link at `.factory` halts the cutter's command, a file at `.minions/runs` is a `Stop`, each layout makes its runs folder, findings and plan check read the moved folder.
  Verify: `uv run pytest tests/test_conduct.py tests/test_plan_check.py -k factory_refusal -n auto -q` exits `0`, and `uv run pytest tests/test_layout.py tests/test_structure.py tests/test_conduct.py tests/test_converge.py tests/test_marks.py tests/test_modelsfile.py tests/test_cut_pre.py tests/test_claim.py tests/test_findings.py tests/test_runlog.py tests/test_corpus.py tests/test_run_dir_finders.py tests/test_sandboxed.py tests/test_mark_pins.py tests/test_plan_check.py tests/test_local_pins_judged.py tests/test_local_pins_push.py tests/test_local_pins_run.py tests/test_local_pins_reports.py -n auto -q` exits `0`.

## 3 — The step

- [x] 3.1 In `skills/mflib/layout.py` add `MOVE_SUBJECT`, `chore(factory): move the run state to .factory/local`, and `moved_file(primary)`, `kept_dir()` joined with `<digest>.moved` ([D7](design.md#d7)); add `test_move_layout_*` to `tests/test_layout.py`.
  Verify: `uv run pytest tests/test_layout.py -k move_layout -n auto -q` exits `0`.
- [x] 3.2 In `skills/mflib/kept.py` add `Moved`, `keep_moved(primary, commit, parent, paths)`, `moved(primary)` and `clear_moved(primary)`: an overwriting write and a bounded strict read that raises `Broken` on a stray line ([D7](design.md#d7)); add `test_moved_record_*` to `tests/test_kept.py`.
  Verify: `uv run pytest tests/test_kept.py -k moved_record -n auto -q` exits `0`.
- [x] 3.3 In `skills/mf-ship/scripts/conduct.py` make `_foreign_commit` pass the first-parent commit `kept.moved` names, make `_local_releases` and `_unpushed`'s tags pass over a one-parent commit, and clear the record at the first read once origin holds it ([D7](design.md#d7)); create `tests/test_upgrade.py` with `test_upgrade_foreign_*`.
  Verify: `uv run pytest tests/test_upgrade.py -k upgrade_foreign -n auto -q` exits `0`, and `uv run pytest tests/test_conduct.py tests/test_local_pins_push.py -n auto -q` exits `0`.
- [x] 3.4 In `skills/mf-ship/scripts/conduct.py` add `_upgrade_skip(primary)`, the checks of [D6](design.md#d6) numbered 4 to 7 in order, `_move_wanted(primary)` and `_state_parts(primary)` ([D5](design.md#d5)); add `test_upgrade_skips_*` to `tests/test_upgrade.py`.
  Verify: `uv run pytest tests/test_upgrade.py -k upgrade_skips -n auto -q` exits `0`.
- [x] 3.5 In `skills/mf-ship/scripts/conduct.py` add `_upgrade_commit(primary)` per [D7](design.md#d7): scratch index, `git hash-object -w --stdin`, `commit-tree` on `HEAD`, `_scan`, then `kept.keep_moved`; its set is `.factory/.gitignore` alone, built from `layout.FACTORY` and `layout.LOCAL`; add `test_upgrade_commit_*` to `tests/test_upgrade.py`.
  Verify: `uv run pytest tests/test_upgrade.py -k upgrade_commit -n auto -q` exits `0`.
- [x] 3.6 In `skills/mf-ship/scripts/conduct.py` add `_upgrade_move(primary, sha)` per [D8](design.md#d8): fast-forward, one system call that moves `.minions` to `.factory/local`, `git worktree repair`, a put-back with `reset --keep` on a failed move; add `test_upgrade_moves_*` to `tests/test_upgrade.py`.
  Verify: `uv run pytest tests/test_upgrade.py -k upgrade_moves -n auto -q` exits `0`.
- [x] 3.7 In `skills/mf-ship/scripts/conduct.py` add `_upgrade(primary, notes)`: the folder moved alone first where `.factory/.gitignore` stands, then the checks of [D6](design.md#d6) in order with origin read at check 2, returning the start line's part; every text is built from `layout` names; add `test_upgrade_step_*` to `tests/test_upgrade.py`.
  Verify: `uv run pytest tests/test_upgrade.py -k upgrade_step -n auto -q` exits `0`, and `uv run pytest tests/test_structure.py -n auto -q` exits `0`.
- [x] 3.8 In `skills/mf-ship/scripts/conduct.py` open the runs folder of `run()`, `run --detach` and `_detach` through `_state_parts`; in `run()` after `claim.mark`, inside the `try` that closes the run, take `_queue_lock`, call `_upgrade`, rebind the claim through `run_parts` ([D5](design.md#d5)); turn the tests [Tests](design.md#tests) lists for phase 3; add `test_upgrade_run_*`.
  Verify: `uv run pytest tests/test_upgrade.py -k upgrade_run -n auto -q` exits `0`, and `uv run pytest tests/test_claim.py tests/test_conduct.py tests/test_sandboxed.py tests/test_local_pins_run.py tests/test_local_pins_push.py -n auto -q` exits `0`.
- [x] 3.9 In `_start_run` of `skills/mf-ship/scripts/conduct.py` make and read `detached.log` through `_state_parts` each time, since its child may have moved the folder; add `test_upgrade_log_*` to `tests/test_upgrade.py`.
  Verify: `uv run pytest tests/test_upgrade.py -k upgrade_log -n auto -q` exits `0`.
- [x] 3.10 In `skills/mf-ship/scripts/conduct.py` add the `upgrade` command, its claim taken through `_state_parts`, and its `--dry-run` per [D9](design.md#d9), every text built from `layout` names; add `test_upgrade_command_*` to `tests/test_upgrade.py`.
  Verify: `uv run pytest tests/test_upgrade.py -k upgrade_command -n auto -q` exits `0`, and `uv run pytest tests/test_upgrade.py tests/test_conduct.py tests/test_converge.py tests/test_claim.py tests/test_kept.py tests/test_layout.py tests/test_structure.py tests/test_local_pins_push.py tests/test_local_pins_run.py -n auto -q` exits `0`.

## 4 — The edges

- [ ] 4.1 In `_upgrade_commit` and `_upgrade_skip` of `skills/mf-ship/scripts/conduct.py` widen the set to [D7](design.md#d7)'s and add check 8 of [D6](design.md#d6), the skip set built as `release.py` of `mf-release` builds its own; add `test_upgrade_set_*` to `tests/test_upgrade.py`.
  Verify: `uv run pytest tests/test_upgrade.py -k upgrade_set -n auto -q` exits `0`, and `uv run pytest tests/test_structure.py -n auto -q` exits `0`.
- [ ] 4.2 In `skills/mflib/layout.py` add `U1_ID` and `u1_card(files)`, the text of [D11](design.md#d11) built from `MINIONS`, `FACTORY` and `DEBT`; add the card to `_upgrade_commit`; add `test_upgrade_card_*` to `tests/test_upgrade.py`.
  Verify: `uv run pytest tests/test_upgrade.py -k upgrade_card -n auto -q` exits `0`.
- [ ] 4.3 In `skills/mflib/layout.py` add `test_reports(tree)`; make `skills/mf-converge/scripts/converge.py` and `scripts/metrics/codebase.py` read the first report that stands ([D10](design.md#d10)); add `test_report_read_*` to `tests/test_layout.py`, `tests/test_evidence.py` and `tests/test_metric_scripts.py`.
  Verify: `uv run pytest tests/test_layout.py tests/test_evidence.py tests/test_metric_scripts.py -k report_read -n auto -q` exits `0`.
- [ ] 4.4 Edit the `gate` recipe and the `STACKED_ON` line of `Makefile` so the report is written at the new name and the stacked base is read
  from `.factory/local/changes/` first, with `grep -h`:
  ```diff
  - STACKED_ON = $(shell git rev-parse --verify --quiet "$$(grep -sxE '[0-9a-f]{40}' "$$(git rev-parse --path-format=absolute --git-common-dir)/../.minions/changes/$$(git branch --show-current)/stacked-on")^{commit}")
  + STACKED_ON = $(shell git rev-parse --verify --quiet "$$(grep -shxE '[0-9a-f]{40}' "$$(git rev-parse --path-format=absolute --git-common-dir)/../.factory/local/changes/$$(git branch --show-current)/stacked-on" "$$(git rev-parse --path-format=absolute --git-common-dir)/../.minions/changes/$$(git branch --show-current)/stacked-on" | head -n 1)^{commit}")
  - uv run coverage run -m pytest -q -n auto --durations=20 --junitxml=.minions/test-report.xml
  + uv run coverage run -m pytest -q -n auto --durations=20 --junitxml=.factory/local/test-report.xml
  ```
  Verify: `uv run pytest tests/test_guardrails.py tests/test_gate_integrity.py -n auto -q` exits `0`.
- [ ] 4.5 In `.gitignore` add `.factory/local/` beside `.minions/`, and in `.betterleaks.toml` add `'''(?:^|/)\.factory/local/'''` beside the old literal, in one commit with 4.4 ([D10](design.md#d10)).
  Verify: `uv run pytest tests/test_guardrails.py tests/test_structure.py -n auto -q` exits `0`.
- [ ] 4.6 In `skills/mf-cut-change/scripts/cut_check.py` build `RUN_PATHS` from `layout.MINIONS`, `layout.FACTORY` and `layout.LOCAL`, and in `tests/test_structure.py` take the pairs `("codebase.py", ".minions/")`, `("converge.py", ".minions")` and `("cut_check.py", ".minions/")` out of `LAYOUT_SITES`.
  Verify: `uv run pytest tests/test_cut_check.py tests/test_structure.py -n auto -q` exits `0`.
- [ ] 4.7 Turn `test_ev_the_evidence_reads_the_report_and_the_design_and_writes_evidence_md` in `tests/test_local_pins_reports.py` under [D10](design.md#d10), and the tests phase 3 turned where the wider commit reaches an assert.
  Verify: `uv run pytest tests/test_upgrade.py tests/test_conduct.py tests/test_converge.py tests/test_evidence.py tests/test_metric_scripts.py tests/test_cut_check.py tests/test_guardrails.py tests/test_gate_integrity.py tests/test_structure.py tests/test_layout.py tests/test_debtfile.py tests/test_local_pins_reports.py tests/test_local_pins_judged.py -n auto -q` exits `0`.

## 5 — The prose

- [ ] 5.1 In the run-directory sentence of `skills/mf-build/SKILL.md`, `skills/mf-cut-change/SKILL.md`, `skills/mf-integrate/SKILL.md`, `skills/mf-plan/SKILL.md`, `skills/mf-release/SKILL.md`, `skills/mf-rescue/SKILL.md`, `skills/mf-supervise/SKILL.md` and `skills/mf-ship/SKILL.md` write: the run directory is `.factory/local/` beside the primary where `.factory/.gitignore` stands there, else `.minions/`; every `.minions/` path below names that path in it.
  Verify: `uv run pytest tests/test_skills.py -n auto -q` exits `0`.
- [ ] 5.2 Add the same sentence to `skills/mf-simplify/SKILL.md`; in `skills/mf-cut-change/references/models.md` name "the run directory's `changes/<change-id>/models.toml`"; in `skills/mf-build/SKILL.md` word the reason not to `git add -A` as the run directory, ignored by `.factory/.gitignore` or `.gitignore`.
  Verify: `uv run pytest tests/test_skills.py tests/test_guardrails.py -n auto -q` exits `0`.
- [ ] 5.3 In `skills/mf-bootstrap/` add `assets/.factory/.gitignore.tmpl` holding `/local/`; allowlist `'''(?:^|/)\.factory/local/'''` in `assets/.betterleaks.toml.tmpl` instead of the old literal; name no `.minions` in `assets/.gitignore.tmpl`, `assets/AGENTS.md.tmpl` and `assets/CONTRIBUTING.md.tmpl`; give `.factory/.gitignore` in `SKILL.md`'s table the rule "append `/local/` when no line reads it" ([D14](design.md#d14)).
  Verify: `uv run pytest tests/test_guardrails.py tests/test_structure.py -n auto -q` exits `0`.
- [ ] 5.4 In D18 of `docs/decisions.md` move the tree block to `.factory/` with `.gitignore` and `local/`, in the commit of 5.3, and re-point `_layout_problems` and `_RUN_OUTPUT` of `tests/test_skills.py` at `.factory/`, so `test_the_layout_scan_reports_every_breach` turns and `test_the_bootstrap_templates_cover_the_target_layout` keeps its value ([D14](design.md#d14)).
  Verify: `uv run pytest tests/test_skills.py tests/test_guardrails.py tests/test_structure.py tests/test_upgrade.py tests/test_conduct.py tests/test_converge.py -n auto -q` exits `0`.

## 6 — The record

- [ ] 6.1 In `docs/decisions.md` amend D92: its clause "until the version that moves the run state" and its Accepts line become the text of [D17](design.md#d17).
  Verify: `uv run pytest tests/test_structure.py -n auto -q` exits `0`.
- [ ] 6.2 In `docs/decisions.md` amend D57's body to name the run directory as `.factory/local/` where `.factory/.gitignore` stands, else `.minions/`, take "a one-off migration of other repos" out of its Rejected line and link D94; keep the title.
  Verify: `uv run pytest tests/test_structure.py tests/test_skills.py -n auto -q` exits `0`.
- [ ] 6.3 In `docs/decisions.md` amend D18's prose as [D17](design.md#d17) says, and add the decision D94, The run state lives in `.factory/local/`, moved once by the conductor, with the text of [D17](design.md#d17) and its place in the map beside D57.
  Verify: `uv run pytest tests/test_structure.py tests/test_skills.py -n auto -q` exits `0`.
- [ ] 6.4 In `AGENTS.md` word the run artefacts as `.factory/local/`, ignored by `.factory/.gitignore`, or `.minions/` in a repository not yet moved, the old `debt.md` as read beside the folder until the version that takes the step out, and the gate's report as `.factory/local/test-report.xml`; in `README.md` word the worktree's gate line likewise.
  Verify: `uv run pytest tests/test_guardrails.py tests/test_structure.py -n auto -q` exits `0`.
- [ ] 6.5 In `THREAT_MODEL.md` word the cutter's reach as the run directory alone, `.factory/local`, whose parent `.factory` holds tracked files, with `_run_dir` refusing a link at any part, and add under the accepted classes the step's commit and its record ([D17](design.md#d17)).
  Verify: `uv run pytest tests/test_structure.py tests/test_skills.py tests/test_upgrade.py tests/test_conduct.py tests/test_converge.py tests/test_release.py -n auto -q` exits `0`.
