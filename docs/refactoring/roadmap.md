# The refactoring line — the roadmap

The versions still to ship, in order. A row is done when `openspec/changes/archive/` holds `<number>-<slug>` on the default branch; `skills/mf-plan/scripts/roadmap.py next` prints the first row not done, or `done`. The state is derived and never written here. [The plan](plan.md) holds the rules.

| # | slug | bump | what | draft |
|---|---|---|---|---|
| 7a | brief | minor | the brief's one schema in one home module: its sections, item head, models line, phases, dependency rows and facts, parsed once; the plan check checks every part the cut reads; cycle B broken | `.factory/refactoring/drafts/brief.md` |
| 7b | plan-files | minor | `tasks.md`'s `## Progress` and the proposal's frontmatter, each read and written by one module | — |
| 8 | git-runner | minor | one hardened runner for git in place of fifteen | — |
| 9 | executor-adapter | minor | claude and codex behind one interface; the worker host out of the conductor | — |
| 10 | station-table | minor | a station is one row; one gate decides a hold | — |
| 11 | release-scripts | minor | the release's fixed rules and each station's preamble as scripts; prose that restates a script goes | — |
| 12 | shared-tools | minor | converge's shared checkers move to the home; JSON between scripts, one meaning per exit code; every exceptions list empty | — |
| 13 | minions-names | patch | the debt card `0000·U1`: each tracked file that still names `.minions` names the run directory's new path, and the `.minions/` line leaves `.gitignore` | — |
| 14 | small-cards | patch | the debt cards of one fix each, paid in one patch | — |
