# MinionsFactory — the module map

The declared shape of the scripts: each Python file under `skills/` and `scripts/`, its layer and the files it names.
`tests/test_structure.py` holds this table to the tree, per [D83](decisions.md#d83--the-code-is-layered-with-named-seams-held-by-the-gate).

The layers:

- **`conductor`** — the scripts under `skills/mf-ship/scripts/` that run a version's line and load a station in process.
- **`station`** — a station's own scripts.
- **`reader`** — the operator's readers of run data, and the metric scripts.
- **`gate`** — the scripts `make gate` and `make corpus` run, the setup script a cloud environment runs, and the script CI's `tag` job runs.
- **`home`** — the shared home, `skills/mflib/`: the port to the OS, the layout of the run directory and of the home folder, the formats of the state files, the line's own words, in `line.py`, the commit subjects and trailers, in `commits.py`, the halt kinds' words, in `halts.py`, the git runner, in `git.py`, the brief's schema, in `brief.py`, the plan files' formats, in `progress.py` and `proposal.py`, and the worker logs' readers, in workerlog.py.

A row gives a path once, and `check_map` fails on a `conductor` or `home` row outside its folder.

A file **names** another when a string constant outside its docstrings ends in the other's base name, after its last
`/`, or when an import loads the other's module by name: `"mf-integrate/scripts/integrate.py"` and `import integrate`
name `integrate.py`, `"run integrate.py"` names nothing. The `names` cell lists those base names in order, `—` for none.

| path | layer | names |
|---|---|---|
| `scripts/cloud_setup.py` | gate | layout.py, platform.py |
| `scripts/corpus.py` | gate | layout.py |
| `scripts/docstrings.py` | gate | — |
| `scripts/metrics/codebase.py` | reader | layout.py |
| `scripts/metrics/conformance.py` | reader | commits.py, git.py |
| `scripts/metrics/debt.py` | reader | debtfile.py, git.py, layout.py |
| `scripts/metrics/prose.py` | reader | — |
| `scripts/metrics/reading_set.py` | reader | — |
| `scripts/metrics/references.py` | reader | — |
| `scripts/metrics/rule_ids.py` | reader | — |
| `scripts/metrics/run.py` | reader | commits.py, debtfile.py, eras.py, findings.py, git.py, layout.py, line.py, marks.py, prices.py, proposal.py, runlog.py, statefile.py, statuslog.py |
| `scripts/metrics/tests_collected.py` | reader | — |
| `scripts/release_tags.py` | gate | judged.py, releases.py |
| `skills/mf-build/scripts/metrics.py` | station | git.py, layout.py, progress.py, proposal.py |
| `skills/mf-converge/scripts/bundle.py` | station | statefile.py |
| `skills/mf-converge/scripts/converge.py` | station | bundle.py, commits.py, debt_match.py, debtfile.py, evidence.py, findings.py, gate_check.py, gate_integrity.py, gate_run.py, git.py, halts.py, integrate.py, judged.py, layout.py, line.py, marks.py, open_cards.py, overlap.py, plan_check.py, progress.py, skip_stub.py, statefile.py, statuslog.py |
| `skills/mf-converge/scripts/debt_match.py` | station | debtfile.py, layout.py, statefile.py |
| `skills/mf-converge/scripts/evidence.py` | station | — |
| `skills/mf-converge/scripts/gate_check.py` | station | commits.py, git.py, halts.py, kept.py, layout.py, line.py |
| `skills/mf-converge/scripts/gate_integrity.py` | station | — |
| `skills/mf-converge/scripts/gate_run.py` | station | git.py, layout.py, statefile.py |
| `skills/mf-converge/scripts/open_cards.py` | station | findings.py, statefile.py |
| `skills/mf-converge/scripts/overlap.py` | station | findings.py |
| `skills/mf-converge/scripts/plan_check.py` | station | gate_run.py, git.py, progress.py, statefile.py |
| `skills/mf-converge/scripts/skip_stub.py` | station | findings.py, git.py, line.py, statefile.py |
| `skills/mf-converge/scripts/stamp.py` | station | statuslog.py |
| `skills/mf-cut-change/scripts/awake.py` | station | git.py, layout.py, line.py, platform.py |
| `skills/mf-cut-change/scripts/cut_check.py` | station | cut_pre.py, gate_check.py, git.py, halts.py, layout.py, line.py, plan_check.py, progress.py, proposal.py, verify_check.py |
| `skills/mf-cut-change/scripts/cut_context.py` | station | brief.py, brief_check.py, bundle.py, debtfile.py, facts.py, git.py, layout.py, line.py, progress.py, proposal.py, statefile.py |
| `skills/mf-cut-change/scripts/cut_pre.py` | station | git.py, layout.py, line.py, statefile.py |
| `skills/mf-cut-change/scripts/facts.py` | station | brief_check.py, git.py, statefile.py |
| `skills/mf-cut-change/scripts/verify_check.py` | station | cut_pre.py, git.py, halts.py, plan_check.py |
| `skills/mf-integrate/scripts/integrate.py` | station | commits.py, findings.py, git.py, layout.py, line.py, marks.py, progress.py, proposal.py |
| `skills/mf-mutate/scripts/mutate.py` | reader | git.py, layout.py, operators.py, statefile.py |
| `skills/mf-mutate/scripts/operators.py` | reader | — |
| `skills/mf-plan/scripts/brief_check.py` | station | brief.py, git.py, layout.py, line.py, modelsfile.py, verify_check.py |
| `skills/mf-plan/scripts/roadmap.py` | station | git.py, layout.py, line.py |
| `skills/mf-release/scripts/next_tag.py` | station | git.py, line.py |
| `skills/mf-release/scripts/release.py` | station | commits.py, debtfile.py, findings.py, gate_check.py, gate_run.py, git.py, halts.py, judged.py, layout.py, line.py, marks.py, metrics.py, modelsfile.py, next_tag.py, proposal.py, statefile.py |
| `skills/mf-review-metrics/scripts/review_metrics.py` | reader | conduct.py, eras.py, findings.py, git.py, kept.py, layout.py, line.py, metrics.py, overlap.py, prices.py, runlog.py, statuslog.py |
| `skills/mf-ship/scripts/conduct.py` | conductor | brief.py, brief_check.py, claim.py, commits.py, converge.py, cut_check.py, debtfile.py, findings.py, gate_run.py, git.py, halts.py, integrate.py, judged.py, kept.py, layout.py, line.py, marks.py, metrics.py, modelsfile.py, pin.py, plan_check.py, platform.py, progress.py, proposal.py, queue.py, release.py, releases.py, roadmap.py, runlog.py, statefile.py, statuslog.py, workerlog.py |
| `skills/mf-ship/scripts/pin.py` | conductor | git.py, kept.py, layout.py, line.py |
| `skills/mf-ui/scripts/viewer.py` | reader | conduct.py, converge.py, findings.py, halts.py, kept.py, layout.py, line.py, platform.py, progress.py, queue.py, runlog.py, statefile.py, statuslog.py |
| `skills/mflib/__init__.py` | home | — |
| `skills/mflib/brief.py` | home | line.py, modelsfile.py |
| `skills/mflib/claim.py` | home | layout.py, statefile.py |
| `skills/mflib/commits.py` | home | layout.py |
| `skills/mflib/debtfile.py` | home | findings.py, kept.py, layout.py, statefile.py |
| `skills/mflib/eras.py` | home | layout.py, statuslog.py |
| `skills/mflib/findings.py` | home | halts.py, layout.py, statefile.py |
| `skills/mflib/git.py` | home | line.py |
| `skills/mflib/halts.py` | home | — |
| `skills/mflib/judged.py` | home | layout.py, marks.py |
| `skills/mflib/kept.py` | home | layout.py, statefile.py |
| `skills/mflib/layout.py` | home | — |
| `skills/mflib/line.py` | home | — |
| `skills/mflib/marks.py` | home | commits.py, layout.py, statefile.py |
| `skills/mflib/modelsfile.py` | home | layout.py, statefile.py |
| `skills/mflib/platform.py` | home | — |
| `skills/mflib/prices.py` | home | statefile.py |
| `skills/mflib/progress.py` | home | line.py |
| `skills/mflib/proposal.py` | home | — |
| `skills/mflib/queue.py` | home | layout.py, line.py, statefile.py |
| `skills/mflib/releases.py` | home | commits.py, judged.py |
| `skills/mflib/runlog.py` | home | layout.py, statefile.py |
| `skills/mflib/statefile.py` | home | — |
| `skills/mflib/statuslog.py` | home | halts.py, layout.py, statefile.py |
| `skills/mflib/workerlog.py` | home | halts.py, layout.py, platform.py |
