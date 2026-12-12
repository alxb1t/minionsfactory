# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0/).

## [Unreleased]

## [0.152.1] - 2026-12-12

Gate: local 10m25s · CI not read under mf-ship · 0.152.0: local 12m33s · CI not read under mf-ship

- The plan check's removed-name rule passes over the change's `brief.md`, as over `tasks.md`: no station may amend the brief, so a hit there halted for a person (0188-line-fixes, phase 1).
- `conduct.py cut` reads `after=none` and `beside=none` as no link, as the brief's head writes them; `none` beside an id stays refused, and a cut with no `beside` writes no key (0188-line-fixes, phase 2).
- `verify_check.py` refuses a `Verify:` that runs `make gate`, which outran the plan check's limit; the I19 rows of the cut and the build, the rescue's amend rule and the supervisor's retarget rule say so (0188-line-fixes, phase 3).
- The planner's brief template states the phase line's form, `<n>`, two spaces, its title, ` · ` and its rating, with an example: a one-space line held no phase for the scaffold (0188-line-fixes, phase 4).

## [0.152.0] - 2026-12-12

Gate: local 12m33s · CI not read under mf-ship · 0.151.0: local 11m14s · CI not read under mf-ship

- `tests/test_workerlog.py` pins the conductor's log readers on literal Claude and Codex logs — denials, missing tools, the first turn, a usage limit, the rollout's windows, tokens, cost and a started MCP server — and its four constants, before the readers move (0187-worker-logs, phase 1).
- `skills/mflib/workerlog.py` holds the readers of a worker's log, `Window` and `HEADROOM`, `WINDOWS`, `MISSING` and `DENIALS`; `thread_id`, `rollout`, `windows`, `reset_at` and `headroom` lose their underscore. The conductor calls it as `mflib.workerlog.<name>` and keeps no moved name, and the tests reach the readers through it (0187-worker-logs, phase 2).
- D112 records the home of the worker logs' readers, D83 gains its Fix note, `docs/modules.md` names the module in the home layer, and the executor recipe of `docs/recipes.md` lists its readers (0187-worker-logs, phase 3).

## [0.151.0] - 2026-12-12

Gate: local 11m14s · CI not read under mf-ship · 0.150.0: local 11m40s · CI not read under mf-ship

- The test files of every wrapper that runs git raw pin its result, error text, argv, environment and timeout by what it runs, and `tests/test_pin.py` pins the cases of `pin.py`'s survivors, before the wrappers move onto the runner (0186-git-hardened, phase 1).
- `run` in `skills/mflib/git.py` sets `GIT_NO_REPLACE_OBJECTS` and takes `input`. The cut, plan, build and release wrappers call it: no hook, no lazy fetch and no replace object runs there, and a git that cannot run reads `git is missing` or `git <command> timed out` (0186-git-hardened, phase 2).
- Converge's git calls, the plan check's, the skip stub's, the gate check's and the gate run's call the runner, each with its own timeout. A git timeout there halts or stops with `git <command> timed out` rather than a traceback (0186-git-hardened, phase 3).
- The conductor's temp-folder check and stdin call, `pin.py`, `mutate.py`, `review_metrics.py` and `scripts/metrics/run.py` call the runner too, so no hook, lazy fetch or replace object runs there. `pin.py`'s local calls gain the line's 60 s, and a git that cannot run is a `Stop`, a `Refused`, `[]` or an `OSError`, as each caller already reads it (0186-git-hardened, phase 4).
- `check_git` of `tests/test_structure.py` fails a list literal that starts with `git` outside `skills/mflib/git.py`, its `GIT_SITES` holding the operator scripts and two argv builders. D111 records it, D110 gains a Fix note, and the threat model's trust boundaries say every local git call runs through the runner (0186-git-hardened, phase 5).
- `tests/test_metric_scripts.py` pins `debt.cards`' arm that turns a missing git into an `OSError`, which round 1's move onto the runner left unreached (0186-git-hardened, phase 6).

## [0.150.0] - 2026-12-12

Gate: local 11m40s · CI not read under mf-ship · 0.149.0: local 10m4s · CI not read under mf-ship

- `tests/test_git.py`, `tests/test_integrate.py` and `tests/test_release.py` pin the git calls of the conductor, integrate, converge's debt commit, the pin and the release by literal — texts, argv, environment and timeout — before the runner moves into the home (0185-git-runner, phase 1).
- `skills/mflib/git.py` holds the one hardened git runner, `run`, which raises `Unavailable` for a missing git or a timeout, and the one copy of `NO_HOOKS` and `RUN_OPTIONS`. The conductor's and integrate's `_run` call it and keep their `Stop(2)` texts; `conduct.py`, `pin.py`, `integrate.py`, `converge.py` and `release.py` drop their copies of the constants (0185-git-runner, phase 2).
- D110 records the runner: git runs through `skills/mflib/git.py`, D83 gains its Fix note, and the threat model's `skills/mflib/*` surface, `docs/modules.md` and `judged.py`'s docstring name it (0185-git-runner, phase 3).

## [0.149.0] - 2026-12-12

Gate: local 10m4s · CI not read under mf-ship · 0.148.0: local 10m32s · CI not read under mf-ship

- `tests/test_progress.py` and `tests/test_proposal.py` pin each reader of `tasks.md`'s `## Progress` and of the proposal's frontmatter by literal before they move: the cut check, plan check, converge, integrate, conductor, viewer, release and metrics, as they read today (0184-plan-files, phase 1).
- Every copy of the two readings agrees. `## Progress` is the section alone, fences skipped, each phase line at column 0 with a title, so no reader counts a fenced, indented or empty-title line. A frontmatter list is `[a, b]` or one bare value, its items unquoted, in a block that opens on line 1: `after: 0047-x` reads `0047-x` everywhere, and `debt: []` pays no card (0184-plan-files, phase 2).
- `skills/mflib/progress.py` reads `## Progress` once: the section's phases with their number, title, rating and tick, the unticked ones, a person's mark, a heading's digits and a phase's sub-task counts, and writes the scaffold's line. The cut check, plan check, converge, integrate, conductor, viewer, metrics and `cut_context.py` bind to it and lose their patterns. The conductor's `human` stage names a title without its rating, and the viewer no longer reaches `_progress` or `_rating` of the conductor (0184-plan-files, phase 3).
- `skills/mflib/proposal.py` reads the proposal's frontmatter once: the block's keys, a list's items, the ids a key names, the cards a proposal pays, and the `version:` the release writes below `bump:`; it writes the scaffold's block. The cut check, integrate, conductor, release, metrics, `run.py` and `cut_context.py` bind to it and lose `frontmatter`, `items`, `_after`, `_front`, `_items` and `FRONT_KEYS` (0184-plan-files, phase 4).
- Decision D109 in `docs/decisions.md`: the plan files' formats live once, in `skills/mflib/progress.py` and `skills/mflib/proposal.py`, with a Fix note on D83. The `home` line of `docs/modules.md` names both, and the `I14` rows of `skills/mf-cut-change/SKILL.md` and `skills/mf-build/SKILL.md` say a `**HUMAN` line of `## Progress` fails the cut (0184-plan-files, phase 5).

## [0.148.0] - 2026-12-12

Gate: local 10m32s · CI not read under mf-ship · 0.147.0: local 10m17s · CI not read under mf-ship

- `tests/test_brief.py` pins the brief's readers by literal before they move: the output of each `brief_check.py` mode, each halt text of the head, the models line, the dependencies table and the item grammar, the scaffold reads of `cut_context.py`, the table reader and row judge of `conduct.py`, and the lists (0183-brief, phase 1).
- `skills/mflib/brief.py` holds the brief's schema: its headings, patterns and models-line lists, and the parsers of `brief_check.py` for the sections, items, facts, item head, models line and item grammar. It imports no package, and `brief_check.py` reads each part from it, so the format is spelt once (0183-brief, phase 2).
- `skills/mflib/brief.py` also holds the readers of `cut_context.py` (item head, flags, id list, line tables, phases) and the `## Dependencies` table walk and row judge of `conduct.py`. `cut_context.py`, `conduct.py` and `brief_check.py` read them from it, `brief_check.py` no longer loads `conduct.py`, and `CYCLE_FILES` is empty (0183-brief, phase 3).
- `brief_check.py` halts on a `## Phases` phase with no rating, `## Phases: phase <n> has no rating`, reading the phases as the scaffold does. `test_decided_halts_on_a_dependencies_row` and `test_a_brief_naming_a_place_outside_halts` run in `make check`, paying `0181·S7` (0183-brief, phase 4).
- Decision D108 in `docs/decisions.md`: the brief's schema lives once, in `skills/mflib/brief.py`, with Fix notes on D83 and D96. The `home` line of `docs/modules.md` names it (0183-brief, phase 5).

## [0.147.0] - 2026-12-11

Gate: local 10m17s · CI not read under mf-ship · 0.146.0: local 12m2s · CI not read under mf-ship

- A run whose `ship.toml` sets `[push] log = true` pushes its log to origin's `mf/log` as `runs/<stamp>.md` after each `finish`, `halt` and `done`: a lease-guarded commit onto the tip it read, scanned by Betterleaks, three tries. A held or failed push writes `run · log — held · cause secret`, `held · cause scan` or `failed · <why>` and halts nothing, so a cloud halt shows on origin (0182-cloud-line, phase 1).
- `conduct.py line` reads the line's state from origin and writes nothing to it: the reservations of `mf/changes/*`, the newest run of `mf/log` with its last 20 lines and its closing `done` or `halt` line or `none — the run is live`, and the next roadmap row of origin's default branch; with no kept origin, an origin it cannot read or a roadmap it cannot read it exits 2 (0182-cloud-line, phase 2).
- A run whose `ship.toml` sets `[budget] run_usd`, a finite number over 0, sums each Claude worker's `total_cost_usd`; once the sum reaches it, no worker starts, the run halts once and each version halts at its next worker with `budget — spent $<n> of run_usd $<m> · cause budget`, so a looping run stops on its own (0182-cloud-line, phase 3).
- `conduct.py line --loop` ends on `loop: next <slug> <bump>` (exit 0), `loop: done`, `loop: wait — <NNNN> stands` or `loop: stalled <NNNN>` (exit 1); a reservation is stalled when no commit of `mf/log` touched `runs/` for 6 h, and the loop writes `loop · stalled — <NNNN>` to `loop.md` of `mf/log` once. `cloud_setup.py` writes `log = true` and `run_usd = 40`, the README holds the line's session prompt, and D105 to D107 record the log, the budget and the loop (0182-cloud-line, phase 4).
- `tests/test_origin_log.py` imports the fake `uv` fixture `_uv_sync` of `tests/test_conduct.py`, so its whole-run tests no longer sync scripts over the network and pass in the gate's sandbox (0182-cloud-line, phase 5).
- `tests/test_pinfiles_pins.py` holds the stop on a `run_usd` that is no number above 0, and `tests/test_origin_log.py` holds `_fetch_log` raising `Unreachable` on a failed fetch, the lines of `_budget` and `_fetch_log` no test reached (0182-cloud-line, phase 6).
- A first `conduct.py line` in a repo with an `origin` no run kept keeps its URLs as a run's start does, then reads, so `line --loop` works on a fresh cloud machine; a failed keep, and a kept origin the repo's URLs differ from, exit 2 with no fetch; `THREAT_MODEL.md` and `skills/mf-ship/SKILL.md` say so (0182-cloud-line, phase 7).

## [0.146.0] - 2026-12-10

Gate: local 12m2s · CI not read under mf-ship · 0.145.0: local 11m3s · CI not read under mf-ship

- `brief_check.py` halts a brief that names a place outside the repository — a link, image, reference definition or code span reaching `..`, `~`, a deep absolute path or a scheme but `http` and `https` — and `--outside <brief>` prints those lines alone; `layout.refactoring_dir` and `layout.refactoring_rel` name `docs/refactoring` (0181-autonomous-plan, phase 1).
- `cut_context.py --scaffold` copies the brief into the change as `brief.md`, byte for byte, and writes none, exit 1, when the copy exists or `brief_check.py --outside` prints a line; the unattended cut adds its `C<n>` rows to that copy before its commit, its `Cut` line stays in the brief it was given, and the supervisor reads the copy as evidence and never edits it (0181-autonomous-plan, phase 2).
- `roadmap.py next [--ref <rev>]` prints the first row of `docs/refactoring/roadmap.md` whose slug the archive at the revision does not hold whole, or `done`, and refuses a malformed roadmap with exit 2; the line's `plan.md`, `roadmap.md` and the parked `drafts/brief.md` are tracked, and a test holds them to the outside check of `brief_check.py` (0181-autonomous-plan, phase 3).
- `mutate.py --budget <seconds>`, a finite number over 0, is a wall clock from the start of a run of lines: at it no mutant's test starts, the run prints `mutate: the budget of <n> s is reached` and exits 3 with or without a survivor, and the replay and the turns refuse the flag; `skills/mf-mutate/SKILL.md` names it (0181-autonomous-plan, phase 4).
- `mf-plan decide=recommended` answers each question by its recommendation, confirms its own table and queues as `then=ship` does, stopping on a package, a premise conflict, a `**HUMAN` phase, no clear recommendation or a threat-model surface; with no `what` it plans the row `roadmap.py next` prints, and `mutate=<folder>` reads a mutation run's survivors into `## Facts`. D103 and D104 record it; D6, D58 and D59 name the change's `brief.md` and the planner's own confirm (0181-autonomous-plan, phase 5).
- `brief_check.py --decided <brief>` runs the full check and halts on each `## Dependencies` row, `a package needs the person: <item> <package>`, so the planner's close under `decide=recommended` queues no package it wrote; `skills/mf-plan/SKILL.md` Step 6 runs it, and `THREAT_MODEL.md` names the planner's confirm, its entry point and its stops (0181-autonomous-plan, phase 6).
- `roadmap.py next` reads the archive alone, so a branch no longer skips a row; `mf-plan` Step 6 runs `conduct.py status` under `decide=recommended` and stops, queuing nothing, when it names a version or queued cut of the slug of a `## For the cut` item, and `THREAT_MODEL.md` lists that stop beside the prose-held ones (0181-autonomous-plan, phase 7).

## [0.145.0] - 2026-12-09

Gate: local 11m3s · CI not read under mf-ship · 0.144.0: local 9m22s · CI not read under mf-ship

- `tests/test_marks.py` and `tests/test_mark_pins.py` pin today's bytes of each mark an agent writes at its reader, with the cases W1–W8 of the mutation run, so the builders can move them without a change a reader would miss (0180-mark-writer, phase 1).
- `skills/mflib/marks.py` builds each mark an agent writes (`red_text`, `settled_text`, `held_text`, `flag_text`, `cut_doubt_text`, `cut_failed_text`, `rescue_text`) and `release.pre` (`release_pre_text`); `release.py` writes `release.pre` through its builder and tests `release.flag` through `marks.present`, the bytes and the reads unchanged (0180-mark-writer, phase 2).
- `conduct.py mark <change-id> <name>` writes each mark an agent writes through its builder, the forms one table, `MARK_FORMS`, and the head from `git rev-parse HEAD` of the cwd or `--tree`, so no agent types a mark's bytes or a sha; it refuses what the table does not name with exit 2 and fails a write at a link with exit 1 (0180-mark-writer, phase 3).
- The `SKILL.md` of the build, cut, integrate, release, rescue and supervise stations call `conduct.py mark` for their marks in place of a hand write, `tests/fake_worker.py` builds its marks through `mflib.marks`, and `tests/test_contracts.py` holds each skill file to the command with `MARKED` and `check_marked` (0180-mark-writer, phase 4).
- `docs/decisions.md` records the command as D102 and closes D57 with a fix note, and `docs/recipes.md` gains the recipe *A mark an agent writes*: the builder, the `MARK_FORMS` row, the `SKILL.md` call, the `MARKED` row, the pins and the fake (0180-mark-writer, phase 5).

## [0.144.0] - 2026-12-09

Gate: local 9m22s · CI not read under mf-ship · 0.143.0: local 10m39s · CI not read under mf-ship

- `cut` reserves each change number as a create-only branch `mf/changes/<NNNN>` on a kept origin, takes the next number when it is refused, and `_next_id` counts origin's reservations and default branch; a push of the default branch ends the reservations its tip archives, and `ci.yml` ignores pushes to `mf/changes/**` (0179-shared-main, phase 1).
- `check_id` of `cut_pre.py` fails only when another change holds the same number, as `the number is held by <name>`, so a reserved higher number no longer blocks a lower cut; `mf-cut-change` Step 1 says it (0179-shared-main, phase 2).
- A release reads origin under the merge lock before `release.py pre` and again after `finish`, before `merge`: a moved main goes back to integrate, the release's own tag goes first, and `_origin_holds` holds by commit, so another line's tag of the same name holds nothing (0179-shared-main, phase 3).
- A push of a release that origin refuses recovers with no person when local main is past origin's by this run's one release merge: main resets to origin's, the tag goes, the version drops its tip and integrates again, and `release.py pre` drops a tip whose tag names a release main holds and leaves the tag. Three lost races in a row halt the version, and `skills/mflib/halts.py` spells `lost the race` (0179-shared-main, phase 4).
- `test_race_two_lines_cut_and_release` races two clones of one origin: each line cuts its own number, one pushes its release first, and the other recovers and releases under the next version. D101 records that any number of lines ship into one main and amends D86, D20, D47 and D100; `README.md` and `THREAT_MODEL.md` say it, with the branches `mf/changes/<NNNN>` and the reset of a lost race (0179-shared-main, phase 5).
- `tests/test_shared_main.py` covers the recovery's uncovered branches: a refused push of a release that `recover` leaves alone halts the run with local main unmoved, and `recover` returns False for a change no worktree holds and for an origin that lists no tip (0179-shared-main, phase 6).
- Converge round 1 fixes: `recover` leaves a reset that would overwrite an ignored file origin tracks; `cut` reads origin's tip before it numbers and `_reserve` pushes only the tip origin lists; a failed second read after the tag went counts as a lost race, and a failed read in `recover` waits; the hand recovery keeps a tag main holds; seven tests over 1 s carry `slow` (0179-shared-main, round 1).

## [0.143.0] - 2026-12-09

Gate: local 10m39s · CI not read under mf-ship · 0.142.0: local 9m49s · CI not read under mf-ship

- `tests/test_halt_pins.py` pins the text each producer writes for a cap, an amend, a verify halt, a usage limit, a re-plan, a semantic conflict, a release drop or resume and a cut halt, and the route each reader takes over a literal halt, with the cases A1–A6 of the mutation run, so a move of the halt words to a home shows (0178-halts, phase 1).
- `skills/mflib/halts.py` holds the words of each halt kind, a builder for each text a script writes, the predicates `holds` and `leads`, and `FINAL`, `DEBT_STEP` and `WORKER`, which leave `conduct.py` and `statuslog.py`; `check_halts` of `tests/test_structure.py` lists each script that still spells a kind's words, and `docs/modules.md` maps the new home (0178-halts, phase 2).
- Converge, `gate_check.py`, `verify_check.py`, `release.py`, `cut_check.py` and the conductor build each halt text through the builders of `skills/mflib/halts.py`, so a producer no longer spells a kind's words; the texts are unchanged, and `HALT_SITES` drops the producers that no longer spell them (0178-halts, phase 3).
- Converge's readers, the conductor's routes and its reading of a Codex message test each halt through `holds` or `leads` over the words of `skills/mflib/halts.py`, each in the match it made; `findings.halt_ids`, the conductor's cause rows and the viewer's limit row take the same words. No route or cause changes, and `HALT_SITES` is now empty (0178-halts, phase 4).
- D100 records that the halt kinds' words live once in `skills/mflib/halts.py`, each consumer keeping its match; fix notes close D83, D88 and D90, and `docs/recipes.md` gains the recipe *A halt kind* (0178-halts, phase 5).

## [0.142.0] - 2026-12-09

Gate: local 9m49s · CI not read under mf-ship · 0.141.0: local 12m23s · CI not read under mf-ship

- `tests/test_cut_check.py`, `tests/test_cut_pre.py` and `tests/test_evidence.py` pin the rows of `cut_check.ROWS` and `cut_check.JUDGED`, the entries of `cut_pre.CHECKS`, and each case a mutation run found in the cut check's run, `cut_pre.main` and converge's evidence assembly, so the move to one table a checker is proved against today's output (0177-checks, phase 1).
- Each checker holds its checks as one table in its script: `cut_check.ROWS`, a list of `Row(id, kind, call)` with the judged texts among them; `cut_pre.CHECKS`, `after` included; and `evidence.SECTIONS`, from which `converge.py` builds `evidence.md`. A new check is now one entry, and the output is unchanged (0177-checks, phase 2).
- `tests/test_cut_check.py`, `tests/test_cut_pre.py` and `tests/test_evidence.py` hold the id lists of the cut skill's Step 8 and the living spec, the check names of the cut skill's first step, and the section names and count of the converge references and the spec equal to the tables, each with a twin that plants a differing text (0177-checks, phase 3).
- `docs/decisions.md` gains D99, a checker's checks are one table in its script, and a fix note on D77, D79 and D89 naming the table that holds the checks each decision names; `docs/recipes.md` adds *A cut check* and *An evidence section*, the files a new row, precondition or section edits (0177-checks, phase 4).

## [0.141.0] - 2026-12-09

Gate: local 12m23s · CI not read under mf-ship · 0.140.0: local 8m6s · CI not read under mf-ship

- `tests/test_subject_pins.py` pins each commit subject and trailer the scripts write and read by literal, through the code that does it: the amend, land, release, integrate, stack, debt, simplify and move subjects, the `Rescue:`, `Supervisor:`, `Decided-by:` and `Plan-text:` trailers, and the integrate note's join of designs, so a move of a subject to a home shows (0176-subjects, phase 1).
- `skills/mflib/commits.py` holds a builder for each commit subject, the strict `RELEASE` pattern, `MOVE`, the trailer keys and `trailers(...)`; `marks.note_text` and `skills/mf-ship/assets/probe-spec.md` take the `- **` text out of the conductor, and `check_subjects` of `tests/test_structure.py` lists each script that still spells a head (0176-subjects, phase 2).
- The conductor, `converge.py`, `gate_check.py`, `release.py`, `integrate.py` and the metric scripts `conformance.py` and `run.py` read and write each subject and trailer through `skills/mflib/commits.py`, so `SUBJECT_SITES` is empty and `layout.MOVE_SUBJECT` is gone. The release subject has one strict pattern: `chore(release): next` is no release commit to the conductor or `integrate.py` (0176-subjects, phase 3).
- `tests/test_contracts.py` holds each skill file's commit subject and trailer prose equal to the builders of `skills/mflib/commits.py`, and fails naming the file and the text; `skills/mf-integrate/SKILL.md` writes `Change: <change-id>` where it said `<id>` (0176-subjects, phase 4).
- `docs/decisions.md` gains D98, the home of the commit subjects and trailers, and a `Fix note (D98):` on D21, D42, D53, D60, D61 and D83; `docs/recipes.md` gains the recipe *A commit subject or trailer* (0176-subjects, phase 5).

## [0.140.0] - 2026-12-08

Gate: local 8m6s · CI not read under mf-ship · 0.139.1: local 11m54s · CI not read under mf-ship

- `skills/mflib/releases.py` holds the rule that finds each release a head's first-parent merges hold, as `held`; `conduct.py`'s `_make_tags` reads through it, so the script of the next phase shares the rule (0176-cloud-tag, phase 1).
- `scripts/release_tags.py` tags on `origin` each release `HEAD` holds that `origin` lists no tag for, pushing `refs/tags/<tag>` alone with `GITHUB_TOKEN` in git's environment config; it goes through every tag when one fails and exits 1 naming it (0176-cloud-tag, phase 2).
- `.github/workflows/ci.yml` gains the job `tag`, after `gate`, `root` and `macos`, on a push to `main` alone: it runs `scripts/release_tags.py` with `contents: write` on that job only, and `_tag_job_lacks` of `tests/test_cloud_setup.py` pins its text (0176-cloud-tag, phase 3).
- `docs/decisions.md` gains D97, CI tags a release that reaches main untagged, and D86's *Why* points to it; `README.md` and `THREAT_MODEL.md` say the `tag` job tags the release and holds the write token (0176-cloud-tag, phase 4).

## [0.139.1] - 2026-12-08

Gate: local 11m54s · CI not read under mf-ship · 0.139.0: local 9m16s · CI not read under mf-ship

- `test_beneath_gives_a_path_with_no_minions_itself` and `test_factory_pick_beneath_stops_at_the_local_part` give `layout.beneath` made-up paths, not `tmp_path`, so they pass when a worker's `TMPDIR` lies under the primary's `.factory/local` (0175-cloud-root-tmp, phase 1).

## [0.139.0] - 2026-12-08

Gate: local 9m16s · CI not read under mf-ship · 0.138.3: local 12m5s · CI not read under mf-ship

- `tests/test_list_pins.py` pins each list of the conductor, the brief check, the metrics and the readers, the bump pair and each change-id pattern by literal through the name its reader keeps, so a move of a list to the home shows. Added cases hold each survivor of the mutation run in `tests/test_pin.py`, `tests/test_brief_check.py`, `tests/test_converge.py`, `tests/test_cut_check.py`, `tests/test_awake.py`, `tests/test_metric_scripts.py`, `tests/test_review_metrics.py` and `tests/test_conduct.py`, and `tests/test_gate_check.py` pins today's answer to `--change probe` (0174-names, phase 1).
- `skills/mflib/line.py` holds the line's own words once: the station tuples, the roles with their card-id prefixes, the executors, the bump kinds, the phase ratings, the halt stages, the slug and change-id patterns, and the remote call's timeout and ssh command. `tests/test_line.py` pins each by literal, and `check_lists` of `tests/test_structure.py` fails a literal list of them outside the home that `LIST_SITES` does not list (0174-names, phase 2).
- `pin.py` loads no conductor: its scratch folder is `mflib.layout.scratch()`, and its git timeout and ssh command are `mflib.line`'s, so the cycle through `pin.py` is gone. Each script's `CHANGE_ID`, and the conductor's and the brief check's `SLUG`, is now the home's pattern, so `gate_check.py --change probe` exits 2 with `--change: not a change id: probe` (0174-names, phase 3).
- The conductor, the brief check, converge, release, cut, integrate, the metrics and the viewer bind their stations, roles, executors, bump kinds, ratings and halt stages to `mflib.line`, so each stands once. `modelsfile.split_host` parses a host and a model for `text` and the brief check, `findings.CHANGES_REQUESTED` names the verdict, `HOSTS` of `brief_check.py` and `ROLES` of `overlap.py` are gone, and `LIST_SITES` lists the picks of `conduct.py` alone (0174-names, phase 4).
- Decision D96 records that the line's own words live once in `skills/mflib/line.py`, and D83 gains the lists kind. `docs/recipes.md` adds *A new converge role*, and its station and executor recipes edit the home in place of `conduct.py` and `HOSTS` of `brief_check.py`; the module map's `home` layer names the line's own words (0174-names, phase 5).

## [0.138.3] - 2026-12-07

Gate: local 12m5s · CI not read under mf-ship · 0.138.2: local 8m33s · CI not read under mf-ship

- `test_the_script_runs_as_a_program` of `tests/test_cut_context.py` starts the script with a stub `uv` first on its search path, which runs the interpreter, so the test needs no uv cache and no network (0173-cloud-root-hermetic, phase 1).
- `_named` of `skills/mf-cut-change/scripts/cut_context.py` and `skills/mf-cut-change/scripts/facts.py` names a failed uv child by the first `error:` line of its stderr, else the last line that starts neither `warning:` nor `hint:`, so uv's `hint:` no longer hides the error. `test_a_uv_failure_is_named_by_its_error_line` and `test_a_uv_brief_check_failure_is_named_by_its_error_line` hold it (0173-cloud-root-hermetic, phase 2).

## [0.138.2] - 2026-12-07

Gate: local 8m33s · CI not read under mf-ship · 0.138.1: local 9m58s · CI not read under mf-ship

- `_named` of `skills/mf-cut-change/scripts/cut_context.py` and `skills/mf-cut-change/scripts/facts.py` names a failed `uv run --script` child by the first line of its stdout, else the last non-blank line of its stderr that does not start `warning:`, so uv's leading warning no longer hides the error. `test_a_failed_child_is_named_by_its_error` and `test_a_failed_brief_check_is_named_by_its_error` hold it (0172-cloud-root-output, phase 1).
- The asserts of the "runs as a program" tests of `tests/test_cut_context.py`, `tests/test_facts.py`, `tests/test_cut_check.py`, `tests/test_cut_pre.py`, `tests/test_release.py` and `tests/test_metric_scripts.py` carry `(done.returncode, done.stdout, done.stderr)` as their message, so a failure shows why the child failed (0172-cloud-root-output, phase 2).

## [0.138.1] - 2026-12-04

Gate: local 9m58s · CI not read under mf-ship · 0.138.0: local 9m11s · CI not read under mf-ship

- The `root` job of `.github/workflows/ci.yml` copies the checkout to `/root/mf` as root's, and runs the sync and `make gate` there under `sudo env` with uv's Python under `/opt` and `TMPDIR` outside `/tmp`, as the runner's `sudo` ignores `-E`. `_root_job_lacks` of `tests/test_cloud_setup.py` pins its shape, `test_the_root_job_pin_fails_on_sudo_e_or_the_runners_checkout` holds the pin, and D95 says the same (0171-cloud-root-ci, phase 1).
- The tests' global git config of `isolated_home` in `tests/conftest.py` holds `gc.auto = 0` and `maintenance.auto = false`, so a commit in a test starts no background upkeep. `test_the_isolation_fixture_holds_home_under_tmp_path` reads both back (0171-cloud-root-ci, phase 2).

## [0.138.0] - 2026-12-04

Gate: local 9m11s · CI not read under mf-ship · 0.137.0: local 8m57s · CI not read under mf-ship

- A test that expects a refusal from a file mode skips through `skip_unless_refused` of `tests/conftest.py`, where the process is not refused a file of mode 0, as root is not: the tests of `test_kept.py`, `test_kept_pins.py`, `test_pinfiles_pins.py`, `test_review_metric_pins_runs.py`, `test_debt_pins_converge.py`, `test_upgrade.py` and `test_conduct.py`. `test_the_mode_helper_agrees_with_the_user` holds the helper to the user (0170-cloud-root, phase 1).
- The sandbox stand-in of `tests/fake_worker.py` refuses the gate's write to the probe's mark by a folder at the mark, not a `chmod` root ignores. `_host_socket` of `tests/test_sandboxed.py` skips where `/tmp` is read-only, as inside the conductor's sandbox (0170-cloud-root, phase 2).
- The gate's `zizmor` runs `--offline`, and `.github/workflows/ci.yml` gains the job `root`, which runs `make gate` under `sudo -E` as root. `test_the_versions_are_the_repositorys` reads the Betterleaks digests as a set and holds the job's `sudo -E`. D95 records that the gate passes as root (0170-cloud-root, phase 3).

## [0.137.0] - 2026-12-04

Gate: local 8m57s · CI not read under mf-ship · 0.136.0: local 8m23s · CI not read under mf-ship

- The pin files of the run-state move come into `tests/` as `test_local_pins_judged.py`, `test_local_pins_push.py`, `test_local_pins_run.py` and `test_local_pins_reports.py`, formatted, linted and typed for the gate; the report test that turns carries `# turns: D10` and each other mark is a `# kept by <decision>`. No script changes, so they prove today's behaviour first (0169-factory-local, phase 1).
- `layout.run_parts` picks the run directory, `.factory/local` where `.factory/.gitignore` stands, else `.minions`; `run_dir`, `beneath` and the new `run_primary` follow it, and the state modules, converge, the cut's precondition, the conductor and `scripts/corpus.py` go through it. `_run_dir` halts at the first part that is a link or no folder, and `run` and `Run` refuse a file or a link in the runs folder as a stop with code 2. No repository has `.factory/.gitignore` yet, so no run changes folder (0169-factory-local, phase 2).
- `conduct.py run` runs an upgrade step after it takes its claim, under the queue's lock: with no version open and a clean primary at origin's tip, it commits `.factory/.gitignore` off the branch, scans and records the commit in `~/.mf-ship-origin/<digest>.moved`, fast-forwards and renames `.minions` to `.factory/local`; a failed check skips it, never halts, and the start line says why. The push passes the recorded commit, and the first read once origin holds it removes the record. `conduct.py upgrade` runs the step by hand, and `conduct.py upgrade --dry-run` shows what it would move and commit (0169-factory-local, phase 3).
- The step's commit widens to `.betterleaks.toml`, with the `.factory/local` literal beside each `.minions` one, a card file for each card of the old debt file, and the card `0000·U1`, which lists the tracked files that still name `.minions`. A new skip, check 8, names a `.betterleaks.toml` that spells `.minions` another way, an unreadable old file or an id that names no card file, and the dry run prints each path. The gate writes its report at `.factory/local/test-report.xml` and its stacked base is read from `.factory/local/changes/` first; converge's evidence and the codebase metric read the new report name first, then the old. `.gitignore` and `.betterleaks.toml` gain the new folder, and the cut's `RUN_PATHS` come from `layout` (0169-factory-local, phase 4).
- The skills' run-directory sentence names `.factory/local/` where `.factory/.gitignore` stands, else `.minions/`, and `mf-simplify` gains it. `mf-bootstrap` starts a repository on `.factory/`: a template `.factory/.gitignore` holding `/local/`, the allowlist of `.factory/local/` in `.betterleaks.toml`, and no `.minions` in its `.gitignore`, `AGENTS.md` and `CONTRIBUTING.md` templates. D18's tree moves to `.factory/`, and the layout scan in `tests/test_skills.py` follows (0169-factory-local, phase 5).
- D94 records that the run state lives in `.factory/local/`, moved once by the conductor's upgrade step, which `conduct.py run` makes in one scanned, recorded commit and skips, never halts; `conduct.py upgrade --dry-run` prints what it would move and commit, and is the person's command to see it. D92, D57 and D18 are amended to match; `AGENTS.md`, `README.md` and `THREAT_MODEL.md` name the new folder and the step's commit (0169-factory-local, phase 6).

## [0.136.0] - 2026-12-01

Gate: local 8m23s · CI not read under mf-ship · 0.135.0: local 8m16s · CI not read under mf-ship

- The bootstrap's template folder and the viewer's page folder become `skills/mf-bootstrap/assets/` and `skills/mf-ui/assets/`, the standard's name for them, and each reader follows. The cut's `## Suggesting models` section moves to `skills/mf-cut-change/references/models.md`, linked from Step 6, Step 11 and `mf-plan`; the scans that read it read the file (0168-agent-skills, phase 1).
- Each `skills/mf-*/SKILL.md` gains `license: Apache-2.0` and one `compatibility` line, and `mf-supervise`'s description loads as YAML; `LICENSE` holds the Apache-2.0 terms. `tests/test_skills.py` gains one scan of the Agent Skills standard (`_standard_problems`) over each frontmatter, body, link and `assets/` path, a planted case per rule and per misread, and prints each body's token estimate (0168-agent-skills, phase 2).
- D93 records that the skills follow the Agent Skills standard, and D42 lists the frontmatter and size scan and the plan-review scan's read of `references/models.md`. The `skills/` bullet of `AGENTS.md` and the `SKILL.md` row of `docs/recipes.md` say it (0168-agent-skills, phase 3).

## [0.135.0] - 2026-11-30

Gate: local 8m16s · CI not read under mf-ship · 0.134.1: local 7m57s · CI not read under mf-ship

- The pin files of the debt move come into `tests/` as `test_debt_pins_debtfile.py`, `test_debt_pins_converge.py`, `test_debt_pins_release.py`, `test_debt_pins_conduct.py` and `test_debt_pins_match.py`, formatted, linted and typed for the gate, each one-file mark a `# turns: <decision>`; no script changes, so they prove the old behaviour first (0167-factory-folder, phase 1).
- `skills/mflib/layout.py` names the debt folder (`debt_dir`, `debt_rel`), a card's file and id (`card_name`, `card_ident`) and the old lock's paths (`OLD_LOCKS`); `debtfile.py` reads the folder and the old file strictly and holds the pool, the skip set, a card's one write, its take-out and the copy; `marks.py` holds the `debt.record` mark; `statuslog.py` gains `names_debt`, which `insert` reads beside `names_lock`; the new `judged.py` holds the judged-head rule and the foreign-commit check. `tests/test_structure.py` holds `.factory` to the layout module. No script calls them yet (0167-factory-folder, phase 2).
- The cut's context, `debt_match.py` (now `<debt-folder> <old-file> <diff.patch> <debt-cards.md>`), the conductor's report and the metric scripts `debt.py` and `run.py` read the pool of a tree's `.factory/debt/` and the old file by id: a bad entry is named and read past, a folder or old file they cannot read is a refusal, a gap or a line. Converge's freeze, its scoped patches and its counts exclude `.factory/debt/`; `debtfile.ids` and `count` lose their `change` argument, `debtfile.file_cards` reads one old-form file. A metric reads no card as 0 (0167-factory-folder, phase 3).
- Converge writes its cards as files under `.factory/debt/` and commits them once after its last round, through the host's guard and recorded in `debt.record`, copying the old file's missing cards; the lock and the one-file filing leave. Its head compares use the judged-head rule, each freeze halts on a foreign commit to the folder, and a debt-step halt carries `debt step —` or the resumable `debt step · unreadable —` (0167-factory-folder, phase 4).
- The release judges the findings' head by the judged-head rule, halts at `pre` on a foreign commit to `.factory/debt/` and refuses an uncommitted path under it, and takes only a release commit the scripts recorded in `debt.record` (pays `0152·S2`). Its commit copies the old file's missing cards and deletes the files of the `debt:` cards and of the cards the default branch no longer holds; `merge` takes the old file out once each card in it is accounted for. The one-file clear, its lock wait, `debtfile.read`, `unfiled` and `clear` leave (0167-factory-folder, phase 5).
- The conductor judges a version by the judged-head rule, so a recorded card commit leaves it judged and answers no halt. Its stage reads a debt halt by `names_debt`: an old lock halt and a `debt step · unreadable —` halt resume at Step 9 once the pool reads clean, any other debt-step halt stays `converge-halted`. It makes no debt commit; the rename of `backlog.md`, the stale-lock break and the lock code (`debtfile.lock`, `break_stale`, `names_lock`, `layout.debt_lock`, `layout.backlog_lock`) leave (0167-factory-folder, phase 6).
- Converge round 1 fixes: a card's id for a delete comes from its file's name and `write_card` and `take_out` refuse a name with a slash; `stamp` flattens every separator `splitlines` cuts at; a debt-step halt is never answered by a later commit, and the conductor resumes an unreadable one only when the folder holds no untracked card; the release drops a card only while the default branch holds no file of it; D16 is deleted, what it alone held folded into D92 (0167-factory-folder).
- D92 records the debt as committed cards under `.factory/debt/` and replaces D16, which it deletes. The threat model accepts a public debt in a public repository, names `debt.record` in its first accepted class and points its debt lines at the folder; the plan, cut, converge and release skills, the worker reference, `AGENTS.md`, `CONTRIBUTING.md` and `docs/recipes.md` name the folder; `tests/test_structure.py` holds both secret-scan allowlists free of `.factory/` (0167-factory-folder, phase 7).
- The conductor's test of no debt commit at a cut or a run's start is a step of `test_a_queued_cut_is_cut_then_built`, which plants the old debt file, so the 18 s run is gone (0167-factory-folder, phase 8).

## [0.134.1] - 2026-11-29

Gate: local 7m57s · CI not read under mf-ship · 0.134.0: local 14m29s · CI not read under mf-ship

- `skills/mflib/runlog.py` `timed` counts a day only where a clock is over twelve hours below the one before, the status log's rule; `scripts/metrics/run.py` reads a stage's, a wait's and the after-wait's minutes as 0 where two marks' times run backwards. The tests that held any step back as a day are turned, and new tests hold the short step back and the floor; `viewer.py`'s `_events` says the new rule (0166-review-metrics-fixes, phase 1).
- `skills/mf-review-metrics/scripts/review_metrics.py` reads the category of a `Priority:` value with its backticks taken out, and a status-log run's seconds with a day added across a midnight the day rule cannot see, `DISORDER_SECONDS` of disorder or less reading 0. The pins of backticked categories are turned and new tests hold both readings (0166-review-metrics-fixes, phase 2).

## [0.134.0] - 2026-11-29

Gate: local 14m29s · CI not read under mf-ship · 0.133.1: local 8m38s · CI not read under mf-ship

- `tests/test_review_metric_pins_findings.py`, `tests/test_review_metric_pins_status.py` and `tests/test_review_metric_pins_runs.py` pin what `review_metrics.py` answers on findings, status logs and run logs, before its sites read through the home modules (0165-review-metrics, phase 1).
- `skills/mflib/statuslog.py` gains `dated`, `skills/mflib/findings.py` gains `unquoted`, and `skills/mflib/eras.py` gains `verdicts`, `severities`, `category`, `old_names` and `old_change`; no script calls them yet (0165-review-metrics, phase 2).
- `skills/mf-review-metrics/scripts/review_metrics.py` reads the record of repositories through `kept.repos`, a findings file through `findings.read`, `front`, `cards` and `refuted`, and the old `severity` bullets, bracket category and `## Refused` through `eras`. A record the home refuses is one line on standard error; a findings or shadow file it refuses is a gap. A finding is a card with a `Priority` field, and the body keeps its backticks (0165-review-metrics, phase 3).
- `review_metrics.py` reads a status log through `statuslog.read`, `dated` and `verdicts`, and an old `verdicts` line through `eras.verdicts`. A run's seconds and each round's window come from the log's clocks and days, still by the twelve-hour rule. A log the home refuses is a gap. Readings that turned: an event above the first heading or with no round number counts for nothing, `## Run1` is a heading, each of `executor`, `model` and `effort` is read alone, and a line of today's roles with no `open_blocking` gives no record (0165-review-metrics, phase 4).
- `review_metrics.py` reads the run logs through `runlog.logs`, `events` and `timed`, and the old names of a change's files through `eras.old_names` and `old_change`; it spells no state file's name. A run log that is no stamp or that the home refuses is passed by. Readings that turned: a mark's clock stepping back by any amount is a day on, a first clock twelve hours or more before the stamp's is a day on, marks at one second book to the log last in `runlog.order`, and a line with no ` — ` is no mark (0165-review-metrics, phase 5).
- The spec delta, `docs/recipes.md`, `THREAT_MODEL.md` and D83 of `docs/decisions.md` say what the script reads now: `statuslog.dated`, `findings.unquoted`, the readers `eras` gains and `layout.py`'s old names. The run log's marks follow the module's day rule, and the status log keeps the twelve-hour rule (0165-review-metrics, phase 6).

## [0.133.1] - 2026-11-29

Gate: local 8m38s · CI not read under mf-ship · 0.133.0: local 8m9s · CI not read under mf-ship

- `skills/mf-mutate/scripts/mutate.py` starts every test process with the folder of the tests' interpreter first on `PATH`, no link followed, so a tool beside the target's interpreter is found as under its `uv run pytest`. `tests/test_mutate.py` pins that, the folder of an interpreter given as a link, and a test process starting with SIGINT at its default (0164-mutate-fixes, phase 1).
- `skills/mf-mutate/SKILL.md` says the folder of the tests' interpreter, no link followed, leads the `PATH` of every test process (0164-mutate-fixes, phase 2).

## [0.133.0] - 2026-11-29

Gate: local 8m9s · CI not read under mf-ship · 0.132.0: local 8m57s · CI not read under mf-ship

- `skills/mf-mutate/scripts/operators.py` makes the mutants of a Python text by fixed operators: pure, sorted, one mutant for one span and text, each with its line, the whole file in scope and no docstring touched, and `OFF_BY_DEFAULT` leaving `stmt_delete`, `empty_value`, `not_add` and `stmt_swap` out of `DEFAULT_OPERATORS`. `tests/test_mutate_operators.py` holds each operator's edits and the corpus floors in `tests/data/mutate/corpus.json`, which only rise (0163-mutate, phase 1).
- `skills/mf-mutate/scripts/mutate.py` is isekai's runner, ported: its mutants come from `operators.py` as spans over the whole file, `--operators` names a set or `all`, and a target that is a path alone means the file. It finds the target by `--repo` and runs the tests under the target's interpreter, `--python`, else `.venv/bin/python`, and refuses where neither is a file (0163-mutate, phase 2).
- `mutate.py` runs each mutant in a copy of the tracked files, or a clone at `--commit`, one copy per `--workers`, and writes `run.json`, `mutants.jsonl` and `results.tsv` to `--out`, by default under `layout.mutate_dir()`. A run resumes from its folder and refuses a changed list. A line stops at its first survivor, `skipped` until `--full`; `--cap` ends a run with exit 3; a canary refuses tests that never load the target. A disk fault, a git call past its limit or a signal ends as `mutate: refused:` and clears the copies (0163-mutate, phase 3).
- `mutate.py` reads `mutate.toml`, `layout.mutate_file()`, once through the bounded `statefile.read_bytes`: a missing file is the defaults, any other fault refuses and names the file and the key. A `[[repo]]` row for the target sets `python`, `linked`, `all`, `pytest`, `vitest`, `workers`, `timeout` and `cap` below a flag; `run.json` also holds the `pytest` arguments, so a changed row refuses a resume. `--turns <patch> --tests …` lists the tests the patch turns, in `turns.tsv` under `--out` (0163-mutate, phase 4).
- `skills/mf-mutate/SKILL.md` gives the operator tool its parameters, exits, results folder and report, and D91 records that no station and no gate calls it. `README.md`, `AGENTS.md`, `docs/README.md` and the threat model name it beside the viewer (0163-mutate, phase 5).

## [0.132.0] - 2026-11-28

Gate: local 8m57s · CI not read under mf-ship · 0.131.0: local 9m19s · CI not read under mf-ship

- `tests/test_metric_pins.py` pins the metric scripts' reads on today's side: the day rule, file list and broken shapes of the run log, the headings, marks and verdict counts of the status log, a findings card and its refuted section, the head of `build.done`, the proposal's `debt:` list, the worker logs, `prices.toml` in `run.py` and `review_metrics.py`, and the debt file in `debt.py` and `Version.debt`. The moves that follow turn the asserts [the cases](openspec/changes/0162-metric-scripts/cases.md#the-turns) list and no other (0162-metric-scripts, phase 1).
- The home gains `runlog.logs`, `statuslog.blocking`, `findings.refuted`, `prices.rows` with `prices.Unreadable`, and `eras.blocking` and `eras.refuted` for the old forms, each with unit cases, and `runlog.timed` passes by a clock that is no time of day, so the viewer shows the events around one. No script calls them yet (0162-metric-scripts, phase 2).
- `run.py` reads the run log through `runlog.logs`, `statefile.lines` and `runlog.timed`, so a pipe, a folder, a link or a bad clock costs no metric. Turned: any step back is a day on, a name that is no real stamp is no log, a link at a log's name yields nothing, and `converge skipped` is an event (0162-metric-scripts, phase 3).
- `run.py` reads the status log through `statuslog.read`, `statuslog.runs`, `statuslog.blocking` and `eras.blocking`. Turned: a mark counts only whole, a round needs a whole event line, a line has one count, a role other than today's and the old ones counts nothing, a link is a gap and a bad byte is replaced (0162-metric-scripts, phase 3).
- `run.py` reads the findings through `findings.read`, `cards` and `refuted`, else `eras.refuted`, and `build.done` through `marks.done_head`. Turned: a card is a titled line with its indented lines, a Verdict needs no Priority and its case is folded, `## Refused` and a last-line heading are sections, and a link, a bad byte, a second `head:` line and a file over 65,536 bytes are no head (0162-metric-scripts, phase 4).
- `debt.py` and `Version.debt` read the debt file through `debtfile.read` and `count`, and `run.py` and `review_metrics.py` read `prices.toml` through `prices.rows`. Turned: a card is a title `- **<digits>·<id> — `, a link at the debt file is the gap `…: it is a link`, a bad byte is replaced, and a bad price table is the gap `prices: <reason>` in `run.py` and `prices.Unreadable` in `review_metrics.py` where a pipe no longer blocks (0162-metric-scripts, phase 4).
- The recipes name `prices.rows` and `eras`, the threat model lists `prices.py` and `eras.py` among the shared home, and D83 says the readers of `review_metrics.py` alone still hold their format entries (0162-metric-scripts, phase 5).

## [0.131.0] - 2026-11-28

Gate: local 9m19s · CI not read under mf-ship · 0.130.0: local 7m43s · CI not read under mf-ship

- `tests/test_viewer_pins.py` pins the viewer's reads of the status log, the run log, a findings file, the queue and `repos` on today's side: the stem, clock and days of a run log, the heading, mark, `fixing` and spent fields of a status log, and each broken shape of a file. The moves that follow change no assert (0161-viewer, phase 1).
- `statefile.lines`, `runlog.timed` and `cause`, `statuslog.runs`, `spent`, `verdicts_line` and `verdicts`, and `kept.repos` read as the viewer and converge read today, with unit cases. No script calls them yet (0161-viewer, phase 2).
- The viewer reads the run log, the status log, a findings file, the queue and `repos` through `statefile`, `runlog`, `statuslog`, `findings`, `queue` and `kept`, and converge writes its `verdicts` and `pickup` lines through `statuslog`. The viewer's own readers and the `_spent` of converge are gone; no assert changes, and the structure lists and the module map drop the entries the move empties (0161-viewer, phase 3).
- The board shows the status log's newest run, its mark and `fixing` from `statuslog.runs`, so a heading of any shape is seen, and a `verdicts` line is an event of the module's form. A run log's first event is a day on only when it is 12 hours or more before its stamp, and a name that is no real date is no log (0161-viewer, phase 4).
- `kept.repos` raises `Broken` for a record that cannot be read, and the page shows one `repos` row saying so beside `ui.toml`'s projects. A relative line and a linked `.minions` are no project (0161-viewer, phase 4).
- The record names the viewer's reads: D57, D82 and D83 of `docs/decisions.md`, the viewer's paragraph of `THREAT_MODEL.md`, the recipe "A new fact on the board" and the state-file recipe of `docs/recipes.md`. The spec delta's event-day case reads as `runlog.timed` gives it (0161-viewer, phase 5).

## [0.130.0] - 2026-11-28

Gate: local 7m43s · CI not read under mf-ship · 0.129.0: local 7m33s · CI not read under mf-ship

- `tests/test_pinfiles_pins.py` pins the pin's files and `ship.toml` as `pin.py` and the conductor keep them: the reads and writes of `describe`, `move` and `install`, and `_ship_file`, `_cap` and `_pushes_tags` with their callers, each broken shape on today's side. The moves that follow change no assert (0160-pins, phase 1).
- Card `0159·R3` is paid: the real-byte test of the kept `default` holds the live-mark assertion, and its patched twin is deleted (0160-pins, phase 1).
- `skills/mflib/kept.py` reads, writes and clears each pin file, and reads `ship.toml` with its cap and tags checks, as the copies in `pin.py` and the conductor do today, with `tests/test_kept_pinfiles.py`'s unit and round-trip cases. `Broken` holds `path` and `phrase`, and words a path outside the kept folder as `<path>: <phrase>`. No script calls them yet (0160-pins, phase 2).
- `describe`, `move` and `install` of `pin.py` read, write and clear the pin's files through `mflib.kept`, and `_ship_file`, `_cap` and `_pushes_tags` of the conductor read `ship.toml` through it. `_read` and `_write` of `pin.py` are gone; no behaviour changes (0160-pins, phase 3).
- The pin's files are read through no link, without blocking, bounded and strict, written staged at 0600 in a folder of 0700, and removed by name. A broken one stops `describe` and so a run, exit 2, naming it; `move` names it and moves nothing. An empty `source` is no source (0160-pins, phase 4).
- `ship.toml` is read the same way: a link, a FIFO, a folder, a file over 65,536 bytes, a bad byte, a TOML error and a too deep nesting stop `run`, `cut`, `status` and `report`, exit 2, naming the file. A `ship.toml` that is a link now stops the command where it was followed (0160-pins, phase 4).
- D55, D84, the threat model, the principles and the recipes name `skills/mflib/kept.py` as the read and the write of the pin's files and of `ship.toml`, and the shapes that stop a command (0160-pins, phase 5).

## [0.129.0] - 2026-11-27

Gate: local 7m33s · CI not read under mf-ship · 0.128.0: local 7m38s · CI not read under mf-ship

- `tests/test_kept_pins.py` pins the kept files as the conductor, `pin.py` and `gate_check.py` write, read, list and remove them: the ledger, the kept origin, `.default`, the offline base, the probe and live marks, `repos` and the approval, each broken shape on today's side. The module move that follows changes no assert (0159-kept, phase 1).
- `skills/mflib/kept.py` writes, reads, lists and removes each kept file as its copy in the conductor, `pin.py` and `gate_check.py` does today, with `tests/test_kept.py`'s unit and round-trip cases. No script calls it yet; the stations move onto it next (0159-kept, phase 2).
- The conductor, `pin.py` and `gate_check.py` write and read the kept files through `skills/mflib/kept.py`; `_ledger_entries`, `_mark_live` and `_unmark` go, and `pin.py` no longer loads the conductor for the kept origin. No assert changes (0159-kept, phase 3).
- A kept file is read through no link, without blocking and bounded: a broken kept origin, `.default` or offline base stops the command, exit 2, naming the file; a broken approval approves nothing; a ledger entry that is no commit id is named and skipped; a broken live mark or `repos` reads as none. Writes are staged at 0600, and the kept origin and `.default` are written once (0159-kept, phase 4).
- `.default` is now written with a newline and read stripped. An older pinned conductor reads the new file as a moved default and halts its pushes: pins only move forward (0159-kept, phase 4).
- D51, D55, the threat model and the recipes say the kept files go through `skills/mflib/kept.py`: an unreadable kept file stops the command, a non-commit ledger entry authorizes nothing, an unreadable live mark reads as none (0159-kept, phase 5).
- `test_broken_run_releases_the_held_events_before_the_halt` covers the replay of the run log's held events when `ship` raises a `Broken`, so the gate's diff coverage holds (0159-kept, phase 6).

## [0.128.0] - 2026-11-27

Gate: local 7m38s · CI not read under mf-ship · 0.127.0: local 9m56s · CI not read under mf-ship

- `pyproject.toml`'s `addopts` gains `--dist=worksteal`: the gate's tests, `make check`'s and every run with `-n` are handed out by work stealing, so one worker no longer holds the longest test while the others wait (0158-test-speed, phase 1).
- The tests of this repository that ran over 1 s gain `@pytest.mark.slow`, and the marker's text and `AGENTS.md` say `over 1 s`: `make check` between phases runs the tests under 1 s and the whole-repo scanners, and the gate still runs every test (0158-test-speed, phase 2).

## [0.127.0] - 2026-11-27

Gate: local 9m56s · CI not read under mf-ship · 0.126.0: local 9m35s · CI not read under mf-ship

- With the gate green at the tree, `plan_check.py` leaves a pytest `Verify:` that expects exit 0 unrun also with `-n` or `--numprocesses` and `-k` and their values, once its collection finds a test: the plans write them, and the gate's run proved the suite (0157-ship-speed, phase 1).
- `plan_check.py` judges in groups — the reads, then the cheap commands and each pytest `Verify:`'s collection, then the pytest and `make` runs — and a failed group ends the check, so a failure known in a second waits for no long run. A collection that finds no test is the line `collected no test`, green record or not (0157-ship-speed, phase 2).
- `plan_check.py --quick` runs the cheap group alone, no pytest test and no `make`, for the conductor's phase check and the fixer; beside `--only` it exits 2 (0157-ship-speed, phase 2).
- The conductor runs `plan_check.py --quick` after each build phase but the last. A failure is that phase's check failing, with `build.halt` naming the phase, so a later phase that breaks an earlier search halts at its phase, not at the close (0157-ship-speed, phase 3).
- Converge's fixer runs `plan_check.py --quick` before its commit; the whole check follows the fix's gate, so the fixer's unsettled tree runs no pytest test (0157-ship-speed, phase 4).
- A findings file that says clean with `open_blocking: 0` beside a blocking card neither `verified` nor `accepted` is malformed: its role's rewrite worker sets the word, and a file still malformed halts the run naming the role, the card and the word, so a slip of one word costs no fix pass and no round (0157-ship-speed, phase 4).
- D74 and D78 say what the code now does: the green record vouches `-n` and `-k`, the check judges in groups and has `--quick`, the conductor and the fixer run it, and a clean file beside a blocking card not closed gets one rewrite, then a halt. `verify.md` says a card's Status is the first word of its Status line (0157-ship-speed, phase 5).

## [0.126.0] - 2026-11-27

Gate: local 9m35s · CI not read under mf-ship · 0.125.0: local 7m48s · CI not read under mf-ship

- Tests pin, green on today's code, what the queue's lock, entries, `briefs` and `supervised` records and rejoin requests do for each shape at a name, a link at the `cuts` and `rejoin` folders, and a failed write in `cut`, `rejoin` and the run's writes. The moves of the next phases turn them (0156-queue, phase 1).
- `skills/mflib/queue.py` holds the queue's typed entry, its lock, entries, requests and `briefs` and `supervised` records, each behaving as the conductor's copy does; no script calls it yet. `statefile.folder` takes a `mode`, and `statefile.touch` makes a file by its name through no link (0156-queue, phase 2).
- The conductor reads, writes, lists and removes the queue's entries, takes its lock, makes and takes its requests, and writes its `briefs` and `supervised` records through `skills/mflib/queue.py`. `_write_cut`, `_requested`, `_merge_tried` and `CUT_KEYS` are gone, and no assert changed (0156-queue, phase 3).
- The queue reads each entry, `briefs` and `supervised` record through no link, bounded and decoded strictly, and types the entry: a link, a FIFO, a folder, an oversized file, a deep JSON or a wrong type is the unreadable entry, and a broken record reads as none. Every write is staged, mode 0600, through no link. `waits` is a wait only as a non-empty string (0156-queue, phase 4).
- A request is made by its name under the `rejoin` folder's descriptor, and the taker removes a name that is no change id or `all`. A failed queue write stops `conduct.py cut` and `conduct.py rejoin` with exit 2, naming the file, and `cut` removes its reservation (0156-queue, phase 4).
- D58, D62, D47, D84 and D61, the threat model and the recipes name `skills/mflib/queue.py` as the queue's one read and write: a typed entry, no link followed, a staged write, a request made by its name, and `waits` a wait as a non-empty string (0156-queue, phase 5).

## [0.125.0] - 2026-11-27

Gate: local 7m48s · CI not read under mf-ship · 0.124.0: local 8m6s · CI not read under mf-ship

- Tests pin, green on today's code, what the marks, the models file, the findings, the claim, the run log, the conductor's and converge's change folders, a grant and a cut reservation do when `.minions` is a link, and how the gate's record, `cut-notes.md` and the cut's reservation checks read a link. The moves of the next phases turn them (0155-roots, phase 1).
- The gate's record, `cut-notes.md`, `context.md`, a grant and a cut's reservation follow no link: a record that is a link or holds a bad byte reads as none, a grant is made under the folder's descriptor, and the cut's checks fail a reservation that is a link or a folder, naming it. `layout.py` names `runs/`, `cuts/` and `grants/`, `statefile.write_or_say` is the one write `bundle.py` and `open_cards.py` call, and converge names an open page through `layout.open_name` (0155-roots, phase 2).
- The marks, the models file, the findings' stamp, the claim, the run log, the conductor's re-stamp, worker logs, old-layout move and cut reservation, and converge's change folder open from the primary with `.minions` as a part, so a link at `.minions` is refused and its target left as it was. `layout.beneath` splits a path below `.minions` for the modules that hold one (0155-roots, phase 3).
- `THREAT_MODEL.md` says each state folder is opened from the primary, `.minions` a part refused as a link, and names the riders that follow no link; `docs/recipes.md` names a mark's name in the format rule and `layout.beneath` for the run log, the claim and the findings (0155-roots, phase 4).

## [0.124.0] - 2026-11-27

Gate: local 8m6s · CI not read under mf-ship · 0.123.1: local 8m47s · CI not read under mf-ship

- `tests/test_mark_pins.py` pins how the conductor, `integrate.py`, `converge.py` and `release.py` read, test, write and remove each mark of a change folder, green on the code as it stands, so the move to one module changes no behaviour unseen (0154-marks, phase 1).
- `skills/mflib/marks.py` names each mark of a change folder once and holds its readers, stand tests, text writers, writes and removal, each a copy of today's behaviour; no script calls it yet (0154-marks, phase 2).
- The conductor, `integrate.py`, `converge.py` and `release.py` read, test, write and remove each mark through `skills/mflib/marks.py`, and spell no mark's name of their own; the conductor's copies of the readers and the in-place writer are gone. Behaviour is unchanged, held by the pin (0154-marks, phase 3).
- Every mark has one read, one `head:` rule and one staged write. A mark is read through no link, without blocking and within its bound. A head is one `head:` line of 7 to 40 hex digits, so `HEAD`, a branch name or a second `head:` line no longer closes a build.
- A broken stop mark (`build.halt`, `cut.halt`, `integrate.red`, `integrate.md`, `release.held`) halts its version, naming the mark, and `conduct.py status` names it; a broken pass mark is absent. A failed write of `stacked-on` halts its version, not the run, and `release.py` writes and removes its marks under the change folder's descriptor (0154-marks, phase 4).
- The structure rule holds the marks' names: outside `skills/mflib/`, no string equals one, `run.py` alone listed. D57 and the threat model name `skills/mflib/marks.py` as the module that names, writes and reads the marks through no link (0154-marks, phase 5).

## [0.123.1] - 2026-11-24

Gate: local 8m47s · CI not read under mf-ship · 0.123.0: local 9m7s · CI not read under mf-ship

- The release lock test sets `UV_PYTHON_PREFERENCE` and `UV_PYTHON` before its `uv lock`, so it finds the suite's Python under the suite's moved home. CI's Linux `gate` job failed on it where a host with a Python on `PATH` passed (0153-lock-test, phase 1).

## [0.123.0] - 2026-11-24

Gate: local 9m7s · CI not read under mf-ship · 0.122.0: local 7m59s · CI not read under mf-ship

- `release.py pre` checks the release's preconditions in one script and prints the tag, restoring a dead release's derived work under `--run`; `release.py findings` prints a findings file's verdict, and `make corpus` reads it over every findings file. A release halted on hand-steps a script can check (0152-release-script, phase 1).
- `release.py finish` cuts the release after the worker's fold: it takes only spec and Markdown paths, archives the change, cuts the changelog with its `Gate:` line, bumps `pyproject.toml` with `uv.lock` or `package.json` with `package-lock.json`, collects the metrics, gates fresh, commits once, tags, clears the paid cards and stops on `release.flag`. A forgotten lock file and a hand-staged commit were halts a worker made (0152-release-script, phase 2).
- A release run again resumes from git: `pre` at a release commit prints `release: resume — <tag>`, or drops a commit the default branch moved past with `release: drop — <tag> and its commit`; `finish` gates the commit and tags it, moving this release's own tag off an orphan commit. `--origin held|free` says what `origin` holds; by hand the script reads it. A stranded release waited hours for a person's `git tag -d` and `git reset --hard` (0152-release-script, phase 3).
- `release.py merge` merges the tagged release commit into the default branch with `--no-ff`, `Change:` alone as trailer, and checks the trees are equal. The conductor's release stage runs `pre`, the worker's fold, a check of the repo's git config, `finish` and `merge`, each step boxed and logged as `release · script <step>`; a script's halt is the version's. A stranded release reads `release`, so `pre` drops it; a tip whose `release.flag` stands reads `released`. The worker no longer commits, tags or merges (0152-release-script, phase 4).
- `mf-release` names `release.py pre`, `finish` and `merge` where it named their steps, keeps the fold, the preamble, the version prose, the ask and the attended push, and writes a preamble flag to `release.flag`; D17, D19, D21 and D57 say the script commits, tags and merges. The skill's hand-steps were the halts a worker made (0152-release-script, phase 5).

## [0.122.0] - 2026-11-24

Gate: local 7m59s · CI not read under mf-ship · 0.121.0: local 7m49s · CI not read under mf-ship

- Converge stamps `head`, `round`, `files` and `commits` into each findings file once its checker, verify worker or pickup check returns; a pickup check keeps its `round`, and a stub or a by-rule file is left. A worker's wrong count halted 0144 and 0148, so the scope comparison and its rescope are gone, and no reference tells a worker to write the keys (0151-stamps, phase 1).
- A halted version keeps its slot under the `[queue]` cap while its thread lives, its rescue and supervisor included; a final halt frees it, and a run-wide halt counts no version. A halt freed 0148's slot before its supervisor ran, so the cap was passed (0151-stamps, phase 2).
- The cut's check refuses a `Verify:` whose `exits` no code span of digits follows (row `V9`), `next_tag.py` takes the highest tag the default branch holds merged, and `status` prints a halting stage's reason after the stage. An unquoted `exits 5` read as exit 0, a stray local tag took `v0.119.1`, and `released` was printed for a tip tagged elsewhere (0151-stamps, phase 3).

## [0.121.0] - 2026-11-24

Gate: local 7m49s · CI not read under mf-ship · 0.120.0: local 7m20s · CI not read under mf-ship

- A build worker's spawn line names its phase right after the station: `build · phase 3 · model …`, `build · close · …`, `build · repair · …`. Every measurement of a run read the phase from a worker's first prompt; no other station's line changes (0148-run-fields, phase 1).
- Every worker spawn and finish line, and the converge script's pair, ends with the 1-minute load: ` · load 0.4`. The load was in no log, and reds and slow tests follow it; a load the machine cannot read leaves the field out (0148-run-fields, phase 2).
- Every halt line ends with a cause from a fixed list: ` · cause gate-red`, `plan-text`, `worker`, `limit` and the rest of `CAUSES`. `cause_of` classes a reason by its start first, so a worker's text quoted after `check fail` wins no cause. A cause was free text, classed by hand in each measurement; the closing line and the stop line carry none (0148-run-fields, phase 3).
- The run log says `check — gate · start` before each gate the conductor runs, and converge writes `check — gate · pass · 41s` or `fail — red` for each gate it runs, through a new `Host.logged`. The viewer showed nothing while a gate ran, and converge's gates left only an exit in a command log (0148-run-fields, phase 4).
- The viewer shows a worker's phase, `gate running` while a version's last line is a gate start under a live claim, and a halt's cause. Review metrics books each build log's cost under its phase, matched to its spawn line by the stamp and ordinal of the log's name: `phases` in `review-metrics.json` and a build cost table per repo. A person read an active gate as idle, and the phase came from a worker's first prompt (0148-run-fields, phase 5).
- D90 records the run log's phase, load, cause and gate lines, with its accepted costs, and `skills/mf-review-metrics/SKILL.md` names the `phases` data key beside `stations`. The fields were in code and specs with no decision to cite (0148-run-fields, phase 6).

## [0.120.0] - 2026-11-24

Gate: local 7m20s · CI not read under mf-ship · 0.119.1: local 8m9s · CI not read under mf-ship

- Row `V2` of `cut_check.py` stays silent on a `-k` expression with a negated word the test's name lacks, since the word may name a marker. Row `V6` compares the removed and added lines of the searched file's diff block by its `---` and `+++` header; a block with no header takes no part (0150-debt-paydown-5, phase 1).
- The conductor keeps the newline of a cut line cut at 4000 characters and takes the cut checker's exit 1 for a failed plan only when a line starts with its halt marker. A worker, `sandboxed()`, preparation and the fetch no longer carry an operator's `UV_` or `PIP_` variable. A run log that cannot be written ends the run, or `stop_run`, in a `stop: cannot write` line of exit 2 (0150-debt-paydown-5, phase 2).
- `sandboxed()` reads its output for at most its grace once its deadline has ended the group, then closes the pipe: a child that left the group holding the pipe no longer keeps a cut's check or a card's check waiting (0150-debt-paydown-5, phase 3).
- A fix commit that edits the spec delta or rewords a decision's body needs a `Plan-text:` trailer naming a card of the findings: `none` and a misnamed id halt `plan edit refused`, and prose beside an id passes. A viewer `start` that loses the bind to a running server leaves that server's pid and port files (0150-debt-paydown-5, phase 4).
- Step 4.3 of `mf-integrate` names each path the index changed in a supervisor-settled merge's body, D61 standing. D76's *Accepts* and the titles of the Codex window metrics say the share is `account-wide`: it counts a parallel version's use and the operator's (0150-debt-paydown-5, phase 5).

## [0.119.1] - 2026-11-24

Gate: local 8m9s · CI not read under mf-ship · 0.118.0: local 8m24s · CI not read under mf-ship

- Archived lines of `0118-debt-paydown-3a`, `0119-debt-paydown-3b`, `0099-stacked-builds`, `0100-worker-diet`, `0104-codex-limits`, `0121-ui-prepare`, `0134-run-layout` and `0136-status-log` say what the code and the later decisions hold: no stale count, a link to the decision, the scratch npm config files, an id of any width and the slow run test. Only the lines the debt cards name change (0149-debt-paydown-4, phase 1).
- The v0.117.0 line on `I14` says it reads each `**HUMAN` phase line of `tasks.md`, and `worker.md` and `verify.md` leave out a fix commit's files that stand on its cards, as the spec says. Row `V8` of `cut_check.py` takes each module of a directory operand as a keyword and reads `./tests/test_a.py` as `tests/test_a.py`, so a `-k` naming such a module no longer halts the cut (0149-debt-paydown-4, phase 2).
- Cards `0120·R6`, `0122·S1`, `0134·R1`, `0146·R5`, `0147·R1` and `0147·S4` are shown paid: the line each names already holds what it asked for, so no file changes (0149-debt-paydown-4, phase 3).

## [0.118.0] - 2026-11-23

Gate: local 8m24s · CI not read under mf-ship · 0.117.0: local 8m21s · CI not read under mf-ship

- A rescue's and a supervisor's budget counts a halt as its sub-task or stage at the halted `HEAD`: a halt at a new head is a new halt, rescued in the same run, while `RESCUES = 3` and `SUPERVISES = 2` a version a run stand. 0146's second halt found both spent by a stage the rescue could have closed. The ` · rescued` and ` · supervised` words still name the sub-task or stage alone, and D53 and D61 say so (0147-amends-alone, phase 1).
- The cut's plan review asks, of each requirement the delta adds or changes and each rule a decision states, what else produces its subject and what the plan exempts: 0146 passed a rule whose subject the fix commits and the changelog also write. D65 and D80 say so (0147-amends-alone, phase 2).
- The converge fixer may reword the spec delta and a decision's body in its fix commit, under a `Plan-text:` trailer naming the cards it clears: 0146's R7 and R8 were right code whose plan text lagged. `converge.py` checks each fix commit before the gate and halts `plan edit refused` on `tasks.md`, `proposal.md`, the decisions table, a heading, no trailer, or a trailer naming a security card of `critical` or `high`. The verify pass judges the wording; such a commit re-plans a stacked dependent; D53 and the threat model say so (0147-amends-alone, phase 3).
- A brief's models line gains `rescue` and `supervise` parts, each a model and an effort with no host, after `fix`, written as the `[rescue]` and `[supervise]` tables; `modelsfile.py` drops `PERSON` and reads `TABLES` alone: both stations ran on Opus high for want of a part. D41 says so (0147-amends-alone, phase 4).
- Row `V7` of `cut_check.py` passes over a `Verify:` command whose first word is `cd`, a loop keyword or a shell assignment: `I19` halts each, and the row read `cd` as a program on macOS and as nothing on Linux. D89's accepted cost says so (0147-amends-alone, phase 5).

## [0.117.0] - 2026-11-23

Gate: local 8m21s · CI not read under mf-ship · 0.116.0: local 7m38s · CI not read under mf-ship

- The run's cut check runs `cut_check.py` in the cut's worktree, under the sandbox: a row bound only as far as the cutter obeyed its skill. A first failure of a cut the run made writes `cut.red`, resets the tree to the default branch and cuts once more, the prompt naming `cut.red`; a second resets the branch and halts `the cut check failed twice`, a rejoin's branch `the cut check failed` with nothing reset, and an exit above 1, or an exit 1 with no `cut_check: halt — ` line, `the cut check cannot run`, naming the output's last line. Each run ends after 1800 s, keeps its last 2000 lines and writes the tree and the run directory alone (0146-cut-catches, phase 1).
- `cut_check.py` gains `K7`, a design or proposal line naming a backticked identifier a sub-task removes with no removal word, `V7`, a `Verify:` whose first word is no program, no path of `HEAD` and no path a sub-task names, and `V8`, a `-k` selecting no test of the files it names: each was a halt at the build. `verify_check.py` stops refusing a search for a range's text, and refuses an Oxford comma and an `e.g.` that the plan check reads as two commands (0146-cut-catches, phase 2).
- A `**HUMAN` phase line of `tasks.md` fails the cut's `I14`, under `## Progress` or not, and a `**HUMAN` line of a brief's `## Phases` halts the brief check: a halt at such a phase idled until a person came. `I4`, `I12` and `verify_check.py` drop their exemptions, so each `## Progress` line ends with its rating; the conductor, the plan check and the build still read one in a version cut before (0146-cut-catches, phase 3).
- A repository may declare `**Cut checks:**` in its root `AGENTS.md`: after the cut's checker passes, the run runs each backticked command over the cut's worktree under the sandbox, and one that exits non-zero or cannot start fails the cut check on the same route, with the command and the last 20 lines of its output; a file a check leaves in the tree fails it too. The threat model, the cut's Step 8, the bootstrap template and D7 name the line: text the gate rejects reached isekai's build twice (0146-cut-catches, phase 4).
- The build edits a file no task names when a red `make check` needs it, and lists it on an `Unplanned: <path>` line of the commit body; conformance gains an `unplanned-file` pass, a `nit` for a listed file and `blocking` for one with no line. `I6` and `I7` say the build answers a file a task leaves unnamed: it was the largest class of halts (0146-cut-catches, phase 5).
- D89 `The conductor checks the cut` records the run's cut check and its single recut; D77 names `V7`, `V8` and `K7` and the conductor's run of the checker, and D60 says the cut refuses a person's phase while the conductor still reads one of a version cut before (0146-cut-catches, phase 6).
- Conformance's `unplanned-file` pass leaves out `CHANGELOG.md` and the change's own `openspec/changes/<change-id>/` folder, which the build writes every phase: read over every unnamed file, the pass raised a `blocking` card no build could clear (0146-cut-catches, phase 7).
- The `unplanned-file` pass also leaves out a file changed only by a commit the status log names as a fix's, in `worker.md` and `verify.md`: a fix answers cards and carries no `Unplanned:` line. `_cut_checked`'s docstring names an exit 1 with no `cut_check: halt — ` line as `the cut check cannot run`, as the code does (0146-cut-catches, phase 8).

## [0.116.0] - 2026-11-23

Gate: local 7m38s · CI not read under mf-ship · 0.115.0: local 7m7s · CI not read under mf-ship

- Under `decide = "recommended"` the run takes a rescue's decided amend with or without `Decided-by: rescue`: correct amends were refused for the trailer alone. A refused amend whose commits each carry `Rescue:`, on a tree clean before and after, is reset off `HEAD` and logged `reset`, so the next worker builds on no refused commit (0145-halts-alone, phase 1).
- A conductor gate that is red on a machine whose 1-minute load is at or over its cores waits, polling every 30 s for 1,800 s at most, and runs once more: `timeout=1` tests that pass alone halted a version. A rerun that is red, or a load that never falls, leaves the red (0145-halts-alone, phase 2).
- A Codex checker that exits non-zero twice before a completed turn runs on Claude, its `verdicts` line naming `fallback: codex failed`: a refused model halted a version with the fallback ready. A shadow stops `· stopped by a codex failure` instead. A failed checker probe of a version whose checkers alone are on Codex halts nothing, logs `codex — <id>: probe failed · its checkers run on Claude`, and probes no more (0145-halts-alone, phase 3).
- A converge halt a worker's exit or timeout caused, with no `verdicts` line and no usage limit, reads as a rerun at the same `HEAD`, once a run: 0143's halt had no way back. A findings file whose scope misses the freeze sends its checker out once more, stamped `fan-out — rescope`, before it halts. `conduct.py converge` by hand reads the models file's checker and fixer models and a checker's `skip`, each argument over it: a hand converge ran on the host's default model (0145-halts-alone, phase 4).
- Under `decide = "recommended"` a converge cap held by a blocker sized `a design change` gets the supervisor with `replan=yes`, once a version: its amend may edit `design.md`'s `## Decisions` and `proposal.md`, writes `replan.mark`, is logged `· re-plan` and gets one amend round, and the closing line names `· re-planned <ids>`. A second cap and a standing mark stay the person's. D61 and the threat model name the amend's and the settle's paths (0145-halts-alone, phase 5).
- The changelog rule drops a stacked base's entries the default branch holds released, from where the branch holds them, and halts on one it does not hold: isekai's 0198 stopped on entries already released. A version's thread that ends with its halt standing logs `halt — final — needs <action> · <reason>`, and `conduct.py wait --halt` ends at the first such line, exit 1, printing `wait: halt` and `status`. D88 records the line's routes (0145-halts-alone, phase 6).
- `rescoped` in `converge.py` no longer raises its own missing-file halt, which no run reached: `dispatch` halts a gone file first. `held` reads a file missing after the rescope through its one `<role>.md is missing` halt; behaviour is the same (0145-halts-alone, phase 7).

## [0.115.0] - 2026-11-23

Gate: local 7m7s · CI not read under mf-ship · 0.114.0: local 7m26s · CI not read under mf-ship

- The models line takes a `build-close` part, written as `[build.close]`, and the close's spawn runs on it, else on `[build.moderate]`, else on `[build]`, key by key; its table names no executor (0144-gate-outside, phase 1).
- `conduct.py close <change-id>` ends a build with one command for a run and a hand build: the gate under the OS sandbox, the metrics, the plan check kept in `plan-check.txt`, then `build.done`; a failed step writes `gate.red` or `build.halt`. `gate_run.py` reads a gate past its limit as red, exit 124 (0144-gate-outside, phase 2).
- The build loop gates the build itself: after the last phase it runs the gate, and a red one gets one `phase=repair` worker, then halts. The close worker only simplifies; the conductor then marks `build.simplified`, runs `close`, drops a simplify commit the gate is red with, and closes with no worker after an amend of the change directory alone (0144-gate-outside, phase 3).
- The skills name the split: a worker runs `make check`, the conductor's `conduct.py close` runs the gate, the metrics and the plan check, `mf-simplify` runs `make check` after each angle, and the fixer clears its cards to `make check`; `I8` reads the same in both skills. Converge's freeze reads the plan check from `plan-check.txt` when `build.done` names the frozen head, and the gate's pytest names its slowest tests with `--durations=20` (0144-gate-outside, phase 4).
- D13, D70, D73 and D74 read the build's close as simplify alone, then the conductor's gate and `close`; D87 records that the conductor runs the gate and a worker runs `make check`; the 0.114.0 line debt card `0143·R3` names is reworded (0144-gate-outside, phase 5).

## [0.114.0] - 2026-11-22

Gate: local 7m26s · CI not read under mf-ship · 0.113.0: local 8m55s · CI not read under mf-ship

- `plan_check.py` opens output only at a verb right before a span, and the `Verify:` label ends it, compares stdout
  alone and shows stderr on a failure, and starts a command only under the core count or when none runs
  (0143-verify-forms, phase 1).
- `verify_check.py` refuses at the cut a count off `grep -c` or `--count` over one file, `-L`, and in a plain `Verify:`
  a `path:line`, a pattern of three plain words and a `<default>..HEAD` range; the cut and build skills word `I3` and
  `I19` alike (0143-verify-forms, phase 2).
- The build runs a phase's `**HALT CHECK**` sub-tasks first and each other `Verify:` through `plan_check.py --only`,
  which judges a HALT CHECK it names and runs a command holding `test_plan_check.py`; converge's catch-up leaves a
  HALT CHECK out of `--only`; the close takes `<base>` from Step 3.5 (0143-verify-forms, phase 3).
- `plan_check.py` takes a command's limit from the `**Verify timeout:**` line of the repository's `AGENTS.md`, 600 s
  where none; converge sends back no `timed out` line alone, and the build runs its plan check as one background
  command (0143-verify-forms, phase 4).
- `tests/test_plan_check.py` holds the wait of `schedule` that times out and re-reads the load each second, which the
  gate's diff coverage needs (0143-verify-forms, phase 5).
- `plan_check.py` reads a signed `**Verify timeout:**` as none and caps one at a day, and `--only` exits 2 on a named
  `Verify:` with no command; `verify_check.py` reads no search pattern as a line number and takes a range with `HEAD`
  left out (0143-verify-forms, converge round 1).
- `plan_check.py` opens output only at a verb right before a span, as on the default branch, and the `Verify:` label
  ends it; `verify_check.py` refuses a command after an output verb in one clause, as the probe's line has it, and the
  cut and build skills word `I19` alike (0143-verify-forms, phase 6).

## [0.113.0] - 2026-11-21

Gate: local 8m55s · CI not read under mf-ship · 0.112.1: local 7m43s · CI not read under mf-ship

- `tests/test_modelsfile.py` pins what the conductor and `brief_check.py` do with a models file today: its parser,
  key readers, hash, writer and text, and a link, a pipe, a folder or a bad byte at it, so the move to one module
  can change no assert. The test of the halt a build's spawn removes reaches the spawn through `run` (0142-models, phase 1).
- `skills/mflib/modelsfile.py` holds the models file's map, text, parser, key readers, hash and writer, each as its copy
  behaves today; nothing loads it yet. `statefile.open_folder` opens a folder and makes nothing, and the claim opens
  through it; `layout.models_file` names the file (0142-models, phase 2).
- The conductor and `brief_check.py` read, hash, write and print the models file through `skills/mflib/modelsfile.py`;
  their own copies, the token pattern and the old-name map go, and no assert changed (0142-models, phase 3).
- A models file is read once, through no link, bounded and strictly decoded, and every table's words are tokens: a
  broken file halts its version alone, fails the cut's check naming why, and `status` names it; `[converge.review]`
  and `[converge.security]` are read no more. The write is staged and refuses a link; `brief_check.py --write` writes
  the file for the attended cut. Pays card 0111·S1 (0142-models, phase 4).
- A round-trip case reads back every table and key the models text writes, holding the one map where no gate rule
  can. D57, D77, D41, the threat model and the state-file recipe name `skills/mflib/modelsfile.py`
  (0142-models, phase 5).

## [0.112.1] - 2026-11-21

Gate: local 7m43s · CI not read under mf-ship · 0.112.0: local 7m50s · CI not read under mf-ship

- The plan check reads every span after an output verb as output until `then`, `;` or a sentence end, holds a command to
  the exit its `Verify:` names with `exits`, and runs each command without `VIRTUAL_ENV`. `verify_check.py` loads that
  parser in place of its copy, so the cut and the build read a `Verify:` alike (0141-halt-fixes, phase 1).
- The conductor reads a design's decisions with each run of whitespace as one space, so a dedented code block is no
  decision; removes `build.halt` when it spawns a build; and reads `origin` once more when the read after its own push
  fails, so one failed read no longer sends the run offline (0141-halt-fixes, phase 2).
- A released `after` is met: `cut_pre.py` passes an id the default branch archived and the cutter is no longer handed it.
  `rejoin` of a cut clears and requests each dependent halted `after <id> is cut-halted`, down the chain, and names each
  in its line (0141-halt-fixes, phase 3).
- `integrate.py decisions` renumbers the changelog first, skips and names a path git left conflicted, and halts once after
  every ambiguous path. Converge counts a `changes-requested` file no open card blocks as clean and writes `clean` into
  it; a file with no open card is rewritten, no longer a halt (0141-halt-fixes, phase 4).
- `mf-rescue` and `mf-supervise` state the rule: a `Verify:` that cannot pass is retargeted or split, never replaced by
  one that proves less, and an exact count stays exact (0141-halt-fixes, phase 5).
- The conductor's two amend cases plant an open card with each `changes-requested` verdict, which converge now reads as
  malformed without one; a case covers `_recite` going on past a path it cannot read (0141-halt-fixes, phase 6).

## [0.112.0] - 2026-11-21

Gate: local 7m50s · CI not read under mf-ship · 0.111.0: local 6m32s · CI not read under mf-ship

- Pin tests hold the run log and the claim as the conductor writes and reads them today — the event line, the
  verify, the release's death, the rescue's read, `wait`, `report`, `run`, `_clear`, `_close`, `stop_run` and a
  worker's entry, a link, a pipe and a bad byte among them — before both move into modules (0140-run-log, phase 1).
- `skills/mflib/runlog.py` and `skills/mflib/claim.py` hold the run log and the claim with the conductor's behaviour
  of today, and `skills/mflib/statefile.py` gains `append`, `open_regular` and a read's `offset`; the conductor moves
  onto them next (0140-run-log, phase 2).
- The conductor writes and reads the run log through `skills/mflib/runlog.py` and the claim through
  `skills/mflib/claim.py`, with no assert changed; it keeps `EVENT`, `last_log` and `_claim` for the viewer
  (0140-run-log, phase 3).
- The run log follows no link and blocks on no pipe. `sync` and `codex` are known events, the lock folder is gone, and
  only a stamp-named `*.md` is a log. The verify passes an open spawn only under the person's stop, and `wait` reads a
  bounded span through one open file. A claim that is a link or a file halts `run`, `stop` and a worker's start
  (0140-run-log, phase 4).
- The gate's format rule holds the run log's title `# Ship run` and the event's clock outside `skills/mflib/`, and
  tests reach the claim's refusals the fix left untested. D83, D57, the threat model and the recipes name both
  modules (0140-run-log, phase 5).

## [0.111.0] - 2026-11-20

Gate: local 6m32s · CI not read under mf-ship · 0.110.0: local 5m37s · CI not read under mf-ship

- Pin tests hold each copy of the debt file's rules as it stands: converge's read, lock, file, unfile, write and
  freeze, `debt_match.py`, `cut_context.py`'s debt section, and the conductor's card reader, stale break and migration,
  before the copies move into one module (0139-debt, phase 1).
- `skills/mflib/debtfile.py` holds each copy of the debt file's rules as it stands — the read, the title, the card,
  the file and unfile, the spoiled card, the lock and the staged write — with no caller yet, so the stations can move
  onto it with no assert changed (0139-debt, phase 2).
- Converge, `debt_match.py`, `cut_context.py` and the conductor read and write the debt file through
  `skills/mflib/debtfile.py`, and hold no copy of its rules; no behaviour or assert changed, so the fix can turn one
  rule at a time (0139-debt, phase 3).
- The debt file's copies agree: a card has a qualified id and `findings.cards`'s extent, a heading's trailing blanks
  are forgiven, every reader follows no link, the freeze halts on a debt it may not read, the lock knows its holder,
  the debt write holds its folder, and `report` names a debt it may not read (0139-debt, phase 4).
- D16, D57, D66, D83, the state-file recipe and the threat model name `skills/mflib/debtfile.py` as the debt file's
  writer and parser, its lock's holder, and the start-of-run moves that follow no link (0139-debt, phase 5).
- A debt card's title reads its change's number at any width, as converge files it, so a card of `1-…` or
  `10000-…` is counted and matched again (0139-debt, phase 6).

## [0.110.0] - 2026-11-20

Gate: local 5m37s · CI not read under mf-ship · 0.109.0: local 6m40s · CI not read under mf-ship

- Pin tests hold each copy of the findings format as it stands: converge, `conduct.py`, `integrate.py`, `open_cards.py`,
  `overlap.py` and `skip_stub.py`, each reader also given a linked file and a file still malformed after its rewrite,
  before the copies move into one module (0138-findings, phase 1).
- `skills/mflib/findings.py` writes and parses a findings file in converge's form, and holds each other script's
  differing copy as a `_legacy` function, so the stations can move onto it unchanged; `skills/mflib/layout.py` names
  the findings files (0138-findings, phase 2).
- Converge, `conduct.py`, `integrate.py`, `open_cards.py`, `overlap.py` and `skip_stub.py` read and write a findings
  file through `skills/mflib/findings.py`, each through its `_legacy` form where its rule differs, so no behaviour
  moves yet; the module map and `mf-converge`'s `SKILL.md` name it (0138-findings, phase 3).
- Every reader of a findings file reads the same card: a card runs through a blank line, a field reads either colon,
  `Open` and a bold grade count, an unread category is security, a card off `R<n>` and `S<n>` or a stray Status makes
  the file malformed, and every read follows no link. The stamp no longer unlinks the file first (0138-findings, phase 4).
- The structure rules refuse a card head, `- **` or `- \*\*`, spelled outside `skills/mflib/`, each remaining site
  listed by kind, so a new copy of the card's format fails the gate. D57, D78, D83, the threat model and the state-file recipe name
  `skills/mflib/findings.py` (0138-findings, phase 5).

## [0.109.0] - 2026-11-19

Gate: local 6m40s · CI not read under mf-ship · 0.108.0: local 6m7s · CI not read under mf-ship

- A pin test holds today's `report` under `tags = false`: `main` and its merge on `origin`, the tag local, and the
  word reads `not pushed`, before `report` learns to name the default branch (0137-cloud-session, phase 1).
- A worker's commit names no session and its git signs nothing: each Claude worker's settings set
  `attribution.sessionUrl` false, and `HOOKS_OFF` sets `commit.gpgsign` and `tag.gpgsign` false, since a sandbox cannot
  reach the signer. The conductor's own merges keep the machine's signing (0137-cloud-session, phase 2).
- `report` names the default branch under `tags = false`: `default pushed, tag local` or `default pushed` when
  `origin`'s default branch holds the merge, else `not pushed`, so a release on `origin` no longer reads as a failure.
  A bad `tags` value exits 2 (0137-cloud-session, phase 3).
- `conduct.py wait` blocks until the live run ends: every 60 s it prints the run log's new lines and
  `wait: live · +<n> lines`, reading no `origin`, so a cloud VM stays up; at the end, `wait: ended` and `status`'s
  lines (0137-cloud-session, phase 4).
- `scripts/cloud_setup.py` makes a cloud Linux VM ready for a run, as root, from a clone at a tag: `bubblewrap`, `socat`
  and `procps`, `uv` and `betterleaks` checked against their digests, `openspec`, `mf-tmp`, `ship.toml`, the skills at
  the tag, then the sandbox read back. A second run skips what stands (0137-cloud-session, phase 5).
- The record of the cloud: the README's `## The cloud` gives the environment, its setup script and the session's prompt;
  D85 records the setup script and D86 one line a repository at a time; D17 and D21 name signing and the session link;
  the threat model and `mf-ship`'s table gain the script, `wait` and `report`'s words (0137-cloud-session, phase 6).
- `scripts/cloud_setup.py` holds the SHA-256 of the pinned `uv` tarball, so the setup checks it before it unpacks
  (0137-cloud-session, phase 7).
- Converge's fixes: `wait` prints the lines a run's close wrote before `wait: ended`; the setup script installs the
  skills again where the tag's export stands but a host lacks its links; the setup test that runs the script as a
  program sets the OS it refuses; D85 says a refusal for a clone on no tag reads git first (0137-cloud-session).

## [0.108.0] - 2026-11-19

Gate: local 6m7s · CI not read under mf-ship · 0.107.0: local 5m23s · CI not read under mf-ship

- Pin tests hold the staged writes, the no-follow reads and the status log's writer and readers as they stand —
  each copy's link, `.tmp`, rename, bad-byte, bound, FIFO and run-end answer — before they move into one module
  (0136-status-log, phase 1).
- The home gains `statefile.py`, one staged write and one no-follow read, and `statuslog.py`, one writer and parser
  of the status log, each copy's difference an argument; `layout.py` names the log. No caller yet
  (0136-status-log, phase 2).
- `stamp.py` becomes a command over `statuslog.py`; converge's `stamp`, `open_run`, `latest` and amend walk and the
  conductor's log readers and `_restamp` call the module, and `Event` and `Run` move into it. No answer changes
  (0136-status-log, phase 3).
- The staged writes of `bundle.py`, `debt_match.py`, `open_cards.py`, `skip_stub.py`, `gate_run.py` and
  `plan_check.py`, and the reads of converge's `_text`, the viewer's `read_part` and the conductor's `_bounded`
  and `_folder_fd`, call `statefile.py`, each keeping its check, its bound and its error text (0136-status-log, phase 4).
- Each copy is fixed to one side: a failed staged write leaves no `.tmp`; the stamp and `skip_stub.py` refuse a link;
  a green gate whose record cannot be written is green and unrecorded; a run reads to the next heading; the
  conductor halts on a linked log; the stamp holds the change folder's descriptor (card 0109·S1) and flattens a
  detail's line breaks (0136-status-log, phase 5).
- The sixth structure rule gains `check_formats`: outside `skills/mflib/` no string constant equals `status_log.md` or
  contains `## Run` unless `FORMAT_SITES` lists it. D78, D83, D57, the threat model, the recipe and the map name the
  format modules (0136-status-log, phase 6).

## [0.107.0] - 2026-11-18

Gate: local 5m23s · CI not read under mf-ship · 0.106.0: local 4m58s · CI not read under mf-ship

- Pin tests spell each home-folder path by hand — the kept files and their digest, the queue's lock and `supervised/`,
  the scratch prefix, each host's skills folder, the cuts the viewer watches, the config, data and Codex fallbacks
  and the live checkout — before the paths move into one module (0135-home-layout, phase 1).
- `skills/mflib/layout.py` names the home folder's paths too: the kept folder and its digest, each file and queue
  folder under it, the pin's files, the config, data and state roots, the skills folders and the Codex and Claude
  homes. Nothing calls them yet (0135-home-layout, phase 2).
- `conduct.py` and `pin.py` take every home path from `skills/mflib/layout.py`, so neither builds the kept folder,
  an XDG root or a skills folder by hand; their `.mf-ship-origin` pairs leave `LAYOUT_SITES` (0135-home-layout,
  phase 3).
- `gate_check.py`, the viewer and `review_metrics.py` take their home paths from `skills/mflib/layout.py`, and the
  conductor's `_queue` goes; their `.mf-ship-origin` pairs leave `LAYOUT_SITES`, the viewer's `_queue` pair
  `PRIVATE_REACH` (0135-home-layout, phase 4).
- The sixth structure rule refuses a string constant outside `skills/mflib/layout.py` that contains `.mf-ship-origin`
  or equals an XDG variable's name, whatever `LAYOUT_SITES` lists, so no script spells a home path again. The
  principles, threat model, module map and recipes name the home half (0135-home-layout, phase 5).

## [0.106.0] - 2026-11-17

Gate: local 4m58s · CI not read under mf-ship · 0.105.1: local 5m16s · CI not read under mf-ship

- Pin tests hold each old-layout entry alone in every copy that reads it, converge's read of a lone `backlog.md`, the
  viewer's fingerprint of a change folder's file, and each script's run-directory finder from a linked worktree,
  before the paths move into one module (0134-run-layout, phase 1).
- `skills/mflib/layout.py` names the run directory's paths from a primary checkout: the run directory, a change's
  folder, and the generic entries a second script spells. The seed rule now holds `scripts/` too, where the seed adds
  `/ "skills"` to the `parents[N]` of the file's depth (0134-run-layout, phase 2).
- The conductor and `pin.py` take their run-directory paths and the old-layout table from `skills/mflib/layout.py`;
  `conduct.py`'s own `_change_dir`, debt names and table are gone. A move: no behaviour changes
  (0134-run-layout, phase 3).
- The stations, the readers and the metric scripts take their run-directory paths from `skills/mflib/layout.py`;
  each keeps its git call, guard and error text, and no script defines its own `_change_dir`. A move: no behaviour
  changes (0134-run-layout, phase 4).
- The old layout is one table, in `skills/mflib/layout.py`: converge, `gate_check.py`, `integrate.py` and
  `scripts/metrics/run.py` halt on each of its entries — an old worker log and a change folder's old `review.md` and
  `security.md` among them — naming the first sorted path, as the conductor does (0134-run-layout, phase 5).
- A sixth structure rule, `check_layout`, fails on a string constant equal to `.minions` or `.mf-ship-origin`, or
  starting `.minions/`, outside `skills/mflib/layout.py`, save the sites `LAYOUT_SITES` lists. D57, D83, the
  state-file recipe, the module map and the threat model name the layout module (0134-run-layout, phase 6).

## [0.105.1] - 2026-11-17

Gate: local 5m16s · CI not read under mf-ship · 0.105.0: local 5m27s · CI not read under mf-ship

- The real-sandbox tests clear `COVERAGE_PROCESS_START` and `COVERAGE_PROCESS_CONFIG`, and the Codex checker tests
  `test_a_checker_on_another_host_is_planned_and_probed` and
  `test_a_checker_falls_back_when_the_weekly_window_is_spent` take `fake_codex`: CI's Linux gate no longer reads coverage or `codex` from the host (0133-host-free-tests, phase 1).

## [0.105.0] - 2026-11-16

Gate: local 5m27s · CI not read under mf-ship · 0.104.0: local 5m43s · CI not read under mf-ship

- Pin tests hold what a cloud session meets today: a refused tag push halts the run after the default branch lands; a
  local default branch behind `origin` stays where it is; `gc.auto` in the repo's config makes `status` refuse it
  (0132-cloud-run, phase 1).
- `tags = false` under `[push]` in `ship.toml` makes a run on that machine push no tag and halt on none: a release
  passes with its tag on no remote, and `status` says `run · tags — this machine pushes none`. A value that is not
  true or false stops `run` and `status` with exit 2 (0132-cloud-run, phase 2).
- A run's start makes the annotated local tag of each release commit `origin`'s default branch holds that has none,
  logs `run · sync — made <tag>`, and pushes it where the machine pushes tags, so a fresh clone numbers its next
  version right (0132-cloud-run, phase 3).
- A run's start fetches `origin`'s default branch through the conductor's scratch repo into the primary's objects
  and fast-forwards the local one, never merging, logging `run · sync — fetched` and `fast-forwarded`; a failed
  fetch is a wait, and a diverged branch still halts at its push (0132-cloud-run, phase 4).
- The config guard allows `gc.auto`, which the cloud writes into every clone; `gc.autodetach` and every other `gc.`
  key still halt. Where Codex is not on `PATH`, a converge checker a plan gives Codex, a shadow on Codex included, runs
  on Claude, and the run says so once; a station on Codex still halts at its probe (0132-cloud-run, phase 5).
- A run's start that fast-forwards the default branch leaves an ignored file the incoming tree tracks and stops, and
  moves `origin`'s tracking ref with what it read, so integration takes the commits it brought in (0132-cloud-run,
  converge).
- D17, D47, D76 and D84 record the `tags` setting, the start's fetch, fast-forward and tags, `gc.auto` and a missing
  Codex; the threat model and `mf-ship` say what a cloud machine pushes and fetches (0132-cloud-run, phase 6).

## [0.104.0] - 2026-11-16

Gate: local 5m43s · CI not read under mf-ship · 0.103.1: local 5m30s · CI not read under mf-ship

- The port reads the host's OS once into `platform.OS`, `linux` or `macos`; every test runs the macOS side but the
  real-sandbox tests, which run the host's. CI's switch is `MF_REQUIRE_SANDBOX`, named for any OS (0131-linux-runner,
  phase 1).
- On Linux the port confines a command with `bwrap`: a read-only disk, the writable roots bound, the secrets masked,
  its own PID and network namespaces. The sandbox stands only when `bwrap` applies an empty one, probed once a path,
  and `Read-only file system` is Linux's refusal (0131-linux-runner, phase 2).
- The port words why there is no sandbox and no hold; the conductor and the cut's hold name no OS tool. Linux has no
  awake hold and says `awake: not held — no hold on Linux`; `bwrap` joins the OS commands only the port names
  (0131-linux-runner, phase 3).
- On Linux a run's start appends the names Claude Code's sandbox mounts into a worktree to `.git/info/exclude`, before
  its first clean-tree check, so they no longer halt it; a link at `info` or `exclude` stops the run with 2
  (0131-linux-runner, phase 4).
- CI's Linux job installs `bubblewrap`, opens user namespaces and runs the gate under `MF_REQUIRE_SANDBOX`, so the
  real-sandbox tests prove `bwrap` there. Those tests read each side's own text: a signal outside fails as `No such
  process` on Linux, and a masked secret file reads as empty, never its content (0131-linux-runner, phase 5).
- D51 names Linux bubblewrap beside Seatbelt and accepts its differences; D78 drops its macOS-only converge. The threat
  model, the OS recipe and `mf-ship` say what Linux does; the scanner's halt names `betterleaks`, no `brew`
  (0131-linux-runner, phase 6).
- On Linux a confined command gets a `/run` and a `/tmp` of its own, read-only outside its roots, so a host socket
  there, such as the user's systemd bus, is out of reach; with the network open the resolver file is bound back. D51
  and the threat model accept a host socket elsewhere and a credential created mid-command (0131-linux-runner, phase 7).

## [0.103.1] - 2026-11-16

Gate: local 5m30s · CI not read under mf-ship · 0.103.0: local 5m21s · CI not read under mf-ship

- Converge reads a ticked phase as `[x]` and halts on a `tasks.md` with no `## Progress` list, as the conductor and
  integrate do; their change id refuses a trailing or a doubled hyphen, as D20 does (0130-small-fixes, phase 1).
- `mf-release` waits ten minutes for the debt lock, as converge does, and passes a blocking card `accepted` as well as
  `verified` (0130-small-fixes, phase 2).
- `mf-build`, `mf-plan`, `mf-cut-change`, `mf-release` and `mf-integrate` name the run directory without a command
  substitution, as `mf-rescue` does; `mf-converge` names every script its module-map row loads; a test holds each
  (0130-small-fixes, phase 3).
- A test holds that a resumed catch-up counted from round 2 halts `cap reached` at round 3; `cap_of`'s `and` as `or`
  turns it red (0130-small-fixes, phase 4).
- The real-sandbox case of the cut's hold goes, as it ran `ps`, which Seatbelt refuses; a case of a signal between
  siblings under the real sandbox replaces it (0130-small-fixes, phase 5).

## [0.103.0] - 2026-11-16

Gate: local 5m21s · CI not read under mf-ship · 0.102.0: local 5m41s · CI not read under mf-ship

- `conduct.py run` reads `in_flight` under `[queue]` in the operator's `ship.toml` once at its start and stops with 2,
  naming the file, on a value that is not a whole number above 0; no file leaves every flow as it is
  (0129-queue-cap, phase 1).
- A run takes a queued cut only while the versions at a station are under the cap: the rest wait, logged once as
  `run · wait`, and the run's close starts no next run for a cut that only waits (0129-queue-cap, phase 2).
- A waiting cut's queue entry holds its reason: `conduct.py status` prints `<id> · cut — waits: <reason>`, `conduct.py
  cut` names the cap in its line, and the viewer shows the cut as `queued` (0129-queue-cap, phase 3).
- D84 records the cap and D47 gains it; `mf-ship`'s flow, `run`, `status` and `cut` rows and `mf-plan`'s close say the
  run cuts a queued item when a slot frees (0129-queue-cap, phase 4).

## [0.102.0] - 2026-11-16

Gate: local 5m41s · CI not read under mf-ship · 0.101.3: local 4m47s · CI not read under mf-ship

- Today's OS calls are pinned before they move to `skills/mflib/platform.py`: `sysctl`, `ps`, the awake holds'
  sessions, the fetch's `sandbox-exec -p` and the liveness probe's signal 0, each case seen red first
  (0128-platform-port, phase 1).
- CI gains a `macos` job that runs `tests/test_sandboxed.py` with `MF_REQUIRE_SEATBELT`, so a real-sandbox test that
  cannot apply fails there, not skips (0128-platform-port, phase 1).
- The shared home `skills/mflib/` is born with the platform port's first member, `arch()`, which the conductor loads
  after one seed line; `ty` and `pytest` get `skills/` on their path (0128-platform-port, phase 2).
- The structure test holds the seed, a threat-model surface for each Python file under `skills/`, and the port's
  exemption from the OS-command rule (0128-platform-port, phase 2).
- The rest of the platform port moves into `skills/mflib/platform.py`: the sandbox as `confine(policy)`, the refusal
  text, `process` for every `ps` reader, and the awake hold; the conductor, `awake.py` and the viewer call it. The
  profile's text is unchanged, and `OS_NAMES` loses the `ps` pairs of `awake.py` and `viewer.py`
  (0128-platform-port, phase 3).
- A sandboxed command can no longer signal a process outside its sandbox, signal 0 included: the profile gains
  `(deny signal)` then `(allow signal (target same-sandbox))`, paying `0107·S1` (0128-platform-port, phase 4).
- `process` reads nothing when `ps` exits non-zero, so a failed query no longer passes its output off as a field
  (0128-platform-port, converge R1).

## [0.101.3] - 2026-11-16

Gate: local 4m47s · CI not read under mf-ship · 0.101.2: local 10m38s · CI not read under mf-ship

- `test_three_versions_cut_built_converged_and_closed_at_once` runs one round: the autouse `_uv_sync` fixture fakes
  every `uv sync --script`, so a second round repeated the first; the archived `0112-uv-race` design says so
  (0127-test-cost, phase 1).
- `tests/conduct_load.py` compiles `conduct.py` once and runs it into a fresh module per call; `tests/test_conduct.py`
  and `tests/test_sandboxed.py` load it through that, so no call compiles the script again (0127-test-cost, phase 2).
- Each test the build's durations run lists at 5 s or more carries `@pytest.mark.slow`, so `make check` leaves it to
  the gate, as `T1` says (0127-test-cost, phase 3).
- Each duplicate test is deleted or merged into the test that holds its proof, as the `## Tests` table of the
  `0127-test-cost` design names, so no assertion goes (0127-test-cost, phase 4).
- `_when_logged` of `tests/test_conduct.py` raises `TimeoutError` when its line never comes, and
  `test_a_dependent_waits_while_its_dependency_works` asserts after its wait loop, so a missed line fails at its own
  test (0127-test-cost, phase 5).

## [0.101.2] - 2026-11-16

Gate: local 10m38s · CI not read under mf-ship · 0.101.1: local 6m19s · CI not read under mf-ship

- `tests/test_gate_check.py`, `tests/test_gate_run.py` and `tests/test_plan_check.py` hold the gate's guards: a second
  task after a non-makefile one, a makefile outside the tree beside many inside, a gate that rewrites the tree or
  its own dry run, and a failing command under `prints nothing`. Each was removed and the suite stayed green
  (0126-station-guards, phase 1).
- `tests/test_verify_check.py` holds `Verify:`'s shell refusals: a short option off the list, `-f`, a file operand
  after `-e`, and a command after `;` or `then`, beside a passing `grep -n cd`. Each was removed and the suite stayed
  green (0126-station-guards, phase 2).
- `tests/test_cut_check.py` holds the cut's `## Progress` contract: a phase listed twice, no phase listed, and a
  sub-task under another phase's heading. The assert on a message the code never prints is gone (0126-station-guards,
  phase 3).
- `tests/test_converge.py` holds converge's guards: a second card under a cleared card's heading, round three as the
  cap of a pickup and of a counted catch-up, an own-count catch-up that fixes at round four, an `accepted` blocking
  card, and a `critical` adversarial card. Each was removed and the suite stayed green (0126-station-guards, phase 4).
- `tests/test_integrate.py` holds integrate's guards: a table of `merge3` merges, among them an insert and a delete at
  one line, and a git that fails after the worktree is read. Each was removed and the suite stayed green
  (0126-station-guards, phase 5).
- `skills/mf-ui/scripts/viewer.py` reads its bind address from `HOST` in a `server(port)` factory, and
  `tests/test_viewer.py` holds it loopback with no socket opened. Behaviour is the same (0126-station-guards, phase 6).

## [0.101.1] - 2026-11-14

Gate: local 6m19s · CI not read under mf-ship · 0.101.0: local 7m38s · CI not read under mf-ship

- `tests/test_sandboxed.py::test_the_deny_lists_are_literals` holds `SECRETS`, `TOKENS`, `NETWORK` and `HOOKS_OFF` as
  literals: the loops built their expectation from the list, so an entry removed left them green
  (0125-conductor-guards, phase 1).
- `tests/test_conduct.py` holds each conjunct of the push guard `_foreign_commit` with its own case — an octopus,
  another subject, a tag off the tip, a merge that adds a file — and plants `url.<decoy>.pushInsteadOf` to hold that a
  remote call reads no repo's config (0125-conductor-guards, phase 2).
- `tests/test_conduct.py` holds the npm sections as a literal and has new cases for `_clear`'s guard on groups 0 and 1,
  `reset_stack`'s refusal of a program key, a grant's preconditions, and `_bounded`'s refusal of a FIFO, a file over
  the cap and a link. Before this, any of these guards could be removed and the suite stayed green
  (0125-conductor-guards, phase 3).
- `mf-build`'s `W5` gains a clause: a guard that is a conjunction has one case per conjunct, built so that only that
  conjunct can halt it. A case where the first conjunct fails let the others go unheld (0125-conductor-guards, phase 4).

## [0.101.0] - 2026-11-14

Gate: local 7m38s · CI not read under mf-ship · 0.100.2: local 8m5s · CI not read under mf-ship

- `docs/decisions.md` gains `D83`: the code is layered, a call goes down only, the conductor alone loads a station,
  and the gate holds the shape. `D2` and `D57` allow one shared home, `skills/mflib/`; `D79` adds that a rule's list
  of the sites a change cannot clean only shrinks (0124-structure-rules, phase 1).
- `docs/modules.md` maps each Python file under `skills/` and `scripts/` to its layer and the files it names, and
  `tests/test_structure.py` holds the map to the tree: a file with no row, a row with no file, a path with two rows,
  a `names` cell that differs, an unknown layer, a `conductor` or `home` row outside its folder or a shared base name
  fails the gate. A file names another by a string constant ending in its base name or by an import of its module
  (0124-structure-rules, phase 2).
- `tests/test_structure.py` holds loads and cycles: a script names only its own folder, the home or, from the
  conductor, a station, and no names make a cycle. Today's breaches sit in `LOADS_OUTSIDE` and `CYCLE_FILES`, which
  only shrink: a listed entry the tree no longer holds fails (0124-structure-rules, phase 3).
- `tests/test_structure.py` holds private names and OS commands: no script takes a `_name` from a file it names, and
  `sandbox-exec`, `caffeinate`, `sysctl` and `ps` appear only in listed files. Today's sites sit in `PRIVATE_REACH`
  and `OS_NAMES`, which only shrink (0124-structure-rules, phase 4).
- `docs/recipes.md` says what a new station, state file, OS or executor edits today, the row it adds to
  `docs/modules.md` and the structure rule that holds it; `docs/README.md` and `AGENTS.md` name both pages
  (0124-structure-rules, phase 5).

## [0.100.2] - 2026-11-14

Gate: local 8m5s · CI not read under mf-ship · 0.100.1: local 10m26s · CI not read under mf-ship

- A card's title is a line `- **<id> — ` whose id holds no `*`, in every reader of cards: `converge.py`, `open_cards.py`,
  `debt_match.py`, `overlap.py`, `conduct.py` and `cut_context.py`. A pass bullet such as `- **stale-claim** — ran.` is no
  card, so converge no longer rewrites a file whose cards were fine. `worker.md` says no line outside a card starts with
  `- **` (0122-card-title, phase 1).
- `mf-build` reads a phase's `## Progress` line back at `HEAD` after its commit, ticks and commits a box found unticked,
  and quotes the line in the close-out, so a tick the worker claims is a tick `HEAD` holds (0122-card-title, phase 2).

## [0.100.1] - 2026-11-14

Gate: local 10m26s · CI not read under mf-ship · 0.100.0: local 8m37s · CI not read under mf-ship

- `integrate.py`'s replay merges under `SCRATCH_IDENTITY`, so a machine with no git identity runs it; the tests'
  `isolated_home` sets `user.useConfigOnly`, so the macOS gate fails on a missing identity as Linux does
  (0123-linux-ci-green, phase 1).
- `gate_run.py`'s and `cut_pre.py`'s dry runs drop `MAKEFLAGS`, `MFLAGS` and `MAKELEVEL`, so a caller's make no
  longer changes the dry run's hash or hides an empty recipe (0123-linux-ci-green, phase 2).
- `test_stop_ends_a_live_run` and `test_a_stale_claim_is_cleared` start a plain `sleep` and register the `comm` of a
  fake `claude`, so they need no link to the machine's `sleep` (0123-linux-ci-green, phase 3).

## [0.100.0] - 2026-11-12

Gate: local 8m37s · CI not read under mf-ship · 0.99.0: local 17m27s · CI not read under mf-ship

- `skills/mf-ui/scripts/viewer.py project <primary>` prints one project's state tree as JSON: each version's stage,
  why and state, phases with the worktree's ticks, converge's round and verdicts, workers, liveness, the rows for
  the person and the queue; `--only liveness` and `--only fingerprint` print a part. A claim `ps` cannot read is
  `unread`, no failure. The corpus case `viewer` reads this checkout's run directory (0120-ui-state, phase 1).
- `viewer.py serve`, `start` and `stop` run a loopback server over the recorded projects and `ui.toml`: each project
  is read by a child killed past 10 s, a changed state is streamed whole and numbered at `/events`, `/state` answers
  the newest, and a foreign `Host` gets 403. `start` finds a running server, `stop` signals only its pid
  (0120-ui-state, phase 2).
- `skills/mf-ui/page/index.html` is the viewer's page: one file with an inline script and style, in the Macchiato
  tokens, that opens `/events`, renders each whole state and counts elapsed time itself. It sets every string as
  text, and a test holds the markup sinks out of `skills/mf-ui/` (0120-ui-state, phase 3).
- `skills/mf-ui/SKILL.md` gives `/mf-ui` and `/mf-ui stop`. D82 records the viewer as an operator tool; the principle *The
  repo reaches nothing outside itself*, the threat model, `README.md`, `AGENTS.md` and `docs/README.md` name it
  (0120-ui-state, phase 4).

## [0.99.0] - 2026-11-12

Gate: local 17m27s · CI not read under mf-ship · 0.98.1: local 7m8s · CI not read under mf-ship

- A `## Dependencies` row `npm:<name>` at an exact version is plain; a range, a tag, a URL, a path, a git reference or an
  alias exits `cut` with 2, and the plan's brief check names it first (0121-ui-prepare, phase 1).
- `cut` and each run's start fetch each tracked `package-lock.json` tree and the approved `npm:` rows into
  `.minions/npm-cache`, under the OS sandbox with the network open and scripts off; `cut` prints each new package
  and its install-script flag. No `npm` on `PATH` stops where a row or a lock needs it (0121-ui-prepare, phase 2).
- A Claude worker, a Codex worker and `sandboxed()` run npm from `.minions/npm-cache`, offline, with install scripts
  off, so no worker reaches the registry (0121-ui-prepare, phase 3).
- A build whose tracked `package.json` holds a direct package that neither the default branch's file nor an `npm:` row
  of the cut's `design.md` approves at that exact version halts before converge, naming the file, package and
  specifier (0121-ui-prepare, phase 4).
- Decision D81, the principle *A new dependency halts for a person*, the threat model and the skills of ship, plan,
  cut and build state how an npm package is approved at an exact version and installed offline (0121-ui-prepare,
  phase 5).

## [0.98.1] - 2026-11-12

Gate: local 7m8s · CI not read under mf-ship · 0.98.0: local 15m1s · CI not read under mf-ship

- `conduct.py` bars a rescue on any card outside the non-security categories; the run-start move unlinks a name that
  turned into a link; a restored `models.toml` is created, never truncated; cleanup chmods no parent of its root; the
  settle check exempts `tests/` and `test/` alone and halts on a commit past integrate's merge; a rejoin stops on a
  brief row with a control character (0119-debt-paydown-3b, phase 1).
- `conduct.py` waits a stacked version while its dependency is unreleased and recomputes that set at each poll; a
  failed command that prints the missing-tool phrase is no missing tool; the Codex probe is skipped, and Claude
  checks, with `PROBE_ROOM` of converge's time left; a request for a version whose rescue runs is kept for the next
  poll. `converge.py` prints a halt on a log whose run ended and stamps nothing, but a halt that names a lock still
  stamps (0119-debt-paydown-3b, phase 2).
- Three run tests state why they cost what they do; the `_temp_folder` and `_remove_temp` docstrings keep a summary
  and a `Why:` line; `_settle_kept` cites a design and a requirement in place of a findings card
  (0119-debt-paydown-3b, phase 3).
- The archived designs of `0099-stacked-builds`, `0100-worker-diet` and `0104-codex-limits` state `until`'s `still`
  callable, `lacked`'s opening match and `codex_ready`'s `PROBE_ROOM` floor, each citing its decision
  (0119-debt-paydown-3b, phase 4).

## [0.98.0] - 2026-11-11

Gate: local 15m1s · CI not read under mf-ship · 0.97.0: local 6m58s · CI not read under mf-ship

- Each debt card whose premise is gone, or whose class closed wontfix or accepted, has its Still true? re-run and
  passing; no file but the plan changes (0118-debt-paydown-3a, phase 1).
- Prose and archive cards corrected in place; the threat model records C4 under *Out of scope* and a plugin gap under
  *Known gaps*; the threat-model surfaces rule reaches `AGENTS.md`, `mf-build` and `mf-cut-change`
  (0118-debt-paydown-3a, phase 2).
- A corpus case may hold a `shape`: an input it does not match is skipped and counted, so `open-cards` passes over
  findings older than the card shape; a linked case folder stops the run. Plan metrics reads `$NAME` in a cut's brief,
  books operator work to the session's own repo, and counts only agent tasks as workers
  (0118-debt-paydown-3a, phase 3).
- `cut_check.py` row `V6` fails a `Verify:` search whose needle a later sub-task naming the file removes in a fenced
  `diff` block, unless that task adds it back (0118-debt-paydown-3a, phase 4).

## [0.97.0] - 2026-11-11

Gate: local 6m58s · CI not read under mf-ship · 0.96.0: local 6m24s · CI not read under mf-ship

- A brief's `fix codex/<model> <effort>` and `[converge.fix] executor = "codex"` are valid; a fixer naming no host
  runs on Claude and no longer inherits `[converge]`'s executor (0117-codex-converge, phase 1).
- A Codex fixer starts through the new `Host.fix` and `Run.fix`; Codex not ready, or a usage limit, halts the
  version `codex usage limit — the fixer · resets <time>`, with no fallback to Claude (0117-codex-converge, phase 2).
- A limit halts a version only for the stations ahead of its stage, and for neither `rescue` nor `supervise`
  (debt card 0104·S4; 0117-codex-converge, phase 2).
- `_headroom` reads the 5-hour and the weekly window, and a spent one names itself in a Codex fixer's limit; a
  Codex fixer's prompt carries its own `Co-Authored-By:` line and `fix.md` says a fixer adds no package. D68, D76
  and D40 record it (0117-codex-converge, phase 3).

## [0.96.0] - 2026-11-11

Gate: local 6m24s · CI not read under mf-ship · 0.95.0: local 6m55s · CI not read under mf-ship

- `cut_context.py <brief> <change-id>` writes the cut's context pack, `context.md`, and its `cut-notes.md` in the
  run directory: the brief, each fact with its lines at `HEAD`, the cited decisions, the requirements the brief
  names, the debt cards on cited files and the skeleton of each artifact; `brief_check.py --sections` prints the
  brief's sections as JSON for it (change `0116-cut-diet`, phase 1).
- `cut_context.py <brief> <change-id> --scaffold` writes the proposal's frontmatter, title, one line and
  `## Not in this change`, the design's `## Decisions` table and `## Dependencies`, and `tasks.md`'s `## Progress`
  and phase headings from the brief, and writes none when one exists. Row `V2` of `cut_check.py` evaluates a `-k`
  expression against each changed test name, so a nested negation no longer halts on a test it leaves out (change
  `0116-cut-diet`, phase 2).
- `mf-cut-change` reads the context pack once in place of `facts.py place`, writes the rest of each artifact into the
  scaffold, and runs each plan review in the foreground; `CACHE_HOUR` goes, so the cut runs on the 5-minute cache as
  every station does, and D70, D77 and D80 say so (change `0116-cut-diet`, phase 3).

## [0.95.0] - 2026-11-11

Gate: local 6m55s · CI not read under mf-ship · 0.94.0: local 5m52s · CI not read under mf-ship

- `review_metrics.py` reads the `sessions` key of the config and reduces each transcript of those folders to numbers,
  ids and times, a message priced once by its id, its subagents beside it; a session a station log's `init` names is
  skipped, and one with no `mf-*` marker is not read (change `0115-plan-metrics`, phase 1).
- `review_metrics.py` books the transcripts' `plan` spans, from an `mf-plan` call to the last write of its brief, to the
  ids a matched `conduct.py cut` queued, split equally or `unbooked`, and the rest as `operator` work to the nearest
  earlier mark of a queued id or a run-log line (change `0115-plan-metrics`, phase 2).
- `review_metrics.py` puts the `plan` and `operator` rows in `review-metrics.json`'s `stations` and as columns of the
  page's cost table, with the rows of no change in a table `unbooked`; `mf-review-metrics`, D50 and the principles name
  the transcripts it reads (change `0115-plan-metrics`, phase 3).

## [0.94.0] - 2026-11-11

Gate: local 5m52s · CI not read under mf-ship · 0.93.0: local 5m6s · CI not read under mf-ship

- `plan_check.py` runs each distinct `Verify:` command once and judges its result by each sub-task's own words, passes a
  bare `pytest` on the gate's green record, and keeps results by command in `.minions/plan-check/<tree>/` on a settled
  tree (change `0114-faster-plan-check`, phase 1).
- `plan_check.py` runs its commands side by side, one slot for each core, a `pytest` with `-n` alone and one `make` at a
  time, each `pytest` with `-p no:cacheprovider`; a timeout kills the command's process group, and SIGTERM ends the
  groups running (change `0114-faster-plan-check`, phase 2).
- `sandboxed()` takes a `timeout` and ends the command's group at it, so converge's commands end at its deadline;
  `plan_check.py --only` checks named sub-tasks, which a catch-up runs for the `Verify:` lines it adds; `cut_check.py`
  row `V5` flags a `pytest` that names no test file; the fixer and the build's close run the plan check in the
  foreground (change `0114-faster-plan-check`, phase 3).
- `plan_check.py` passes a bare `pytest` on the gate's green record only when each word after its prefix is a quiet flag
  or an operand that exists; a `-k`, `-m` or `--deselect` selection and any other option run, so a selection that
  matches nothing fails (change `0114-faster-plan-check`, phase 4).
- `plan_check.py` passes a bare `pytest` unrun only when its argv with `--collect-only -q` appended exits 0 and prints a
  collected test, so pytest itself settles a node's ancestry and a file with no test (change `0114-faster-plan-check`,
  phase 5).
- `plan_check.py` keys every kept result by the command text, `HEAD` and every ref, so another branch moving ends each
  reuse and no reading of a command's words decides it (change `0114-faster-plan-check`, phase 6).

## [0.93.0] - 2026-11-11

Gate: local 5m6s · CI not read under mf-ship · 0.92.1: local 4m56s · CI not read under mf-ship

- `cut_check.py` settles `Verify:` sequencing by rows `V1`–`V4` and the record's consistency by rows `K1`–`K6`, each a halt
  line by name, so the plan review no longer reads what a text match finds. `search_parts` reads the literal needles and files
  of a `grep` (change `0113-plan-review-diet`, phase 1).
- `facts.py readers` takes `--signature`, `--file` and `--string` beside names, and prints the stand-ins and monkeypatches
  of a changed signature, the `runpy` and import readers of a changed file, and each line holding a changed string, so the
  cut names unplanned readers from a script's lines (change `0113-plan-review-diet`, phase 2).
- The cut's plan reviews run on Sonnet 5.5 · high with a 25-turn budget, skip the rows and readers lines a script settled,
  and an overrun lands in `cut-notes.md`; the cut reads decision headings as the conversation's index. New decision D80
  amends D65, D71 and D74 (change `0113-plan-review-diet`, phase 3).

## [0.92.1] - 2026-11-11

Gate: local 4m56s · CI not read under mf-ship · 0.92.0: local 4m9s · CI not read under mf-ship

- Converge starts `gate_run.py`, `gate_check.py` and `plan_check.py` by the conductor's Python, not `uv run --script`, so
  versions converging at once build no shared script environment. A test holds that each script it starts declares
  `dependencies = []` (change `0112-uv-race`, phase 1).
- A run builds each pinned script's environment once, by `uv sync --script`, in sequence, before any version thread starts and
  after a re-pin, so a worker or a thread only reuses it. A failed build halts the run at its start (change `0112-uv-race`,
  phase 2).
- `make corpus` holds an exclusive lock on `.minions/corpus.lock` across its cases, so builds in parallel worktrees never
  delete each other's output. A test runs three versions cut, built, converged and closed at once, ten rounds, and the
  shared-state audit of the design names each resource and its guard (change `0112-uv-race`, phase 3).

## [0.92.0] - 2026-11-11

Gate: local 4m9s · CI not read under mf-ship · 0.91.1: local 4m40s · CI not read under mf-ship

- Ruff selects the wider families (`UP`, `ERA`, `PERF`, `SIM`, `RET`, `PT`, `RUF`, `PLE`, `PLC`, `PLR`, `PLW`, `BLE`) and
  the gate holds them: each site is cleaned, and each deliberate blind `except` of `conduct.py` carries
  `# noqa: BLE001` and a `# why:` line. `CODING_STANDARDS.md` states the rule (change `0110-gate-hardening`, phase 1).
- `scripts/docstrings.py` holds `C7` and `C3` for every docstring of a Python file, counting non-blank lines, and runs in
  `make gate` and `make check`. Each docstring over the limit keeps its summary and its `Why:` line (change
  `0110-gate-hardening`, phase 2).
- `ast-grep-cli` joins the dev group, and `sg-rules/subprocess-run-needs-timeout.yml` holds that a `subprocess.run` call
  passes `timeout=`, in `make gate` and `make check`. Each site gets its module's `TIMEOUT_SECONDS`, the `make gate` call
  of `gate_run.py` `GATE_SECONDS`; `CONTRIBUTING.md` states the ratchet (change `0110-gate-hardening`, phase 3).
- `conduct.py cut` fetches each package its brief approves into `.minions/uv-cache`, wheels only, from PyPI's hosts only,
  so the offline sandboxed gate finds a new dev dependency. A row that is no package name and plain version specifier, or
  a failed fetch, stops the cut with exit 2 before any reservation (change `0110-gate-hardening`, phase 4).
- `skills/mf-converge/scripts/gate_integrity.py` reads a frozen patch to the lines `gate_check.py` cannot see: an added
  suppression, skip, allowlist line, swallowed error or `pyproject.toml` setting, and a removed test or `assert`; a
  moved line is none. `make corpus` runs it over each frozen patch (change `0110-gate-hardening`, phase 5).
- Converge writes `evidence.md` at every freeze, from `gate_integrity.py`, `plan_check.py`, one `git grep` for the names
  the patch removes and the junit report, and gives its path to each worker as `{evidence}`. The checkers start from facts
  a tool found (change `0110-gate-hardening`, phase 6).
- D79, *A tool finds, a checker judges*, extends D66, D77 and D78. The worker references start from `evidence.md`, never
  re-derive a line it holds and judge its judgment half; `CONTRIBUTING.md` states that a rule a tool can hold goes to the
  gate (change `0110-gate-hardening`, phase 7).
- `gate_integrity.py` and `evidence.py` read a patch's files by Git's own header lines, not by splitting `diff --git` at
  ` b/`: a path with a space or a quoted non-ASCII name keeps its own lines, and a quoted name is read as UTF-8. A test's
  time is its module's, class's and name's own, so `TestFast.test_main` no longer sums `TestSlow.test_main` (change
  `0110-gate-hardening`, phase 8).

## [0.91.1] - 2026-11-10

Gate: local 4m40s · CI not read under mf-ship · 0.91.0: local 4m37s · CI not read under mf-ship

- `tests/conftest.py` sets `GIT_CEILING_DIRECTORIES` at pytest's base temp for every test, and the planted-key test scans
  a folder that is its own repository, so a gate run with `TMPDIR` inside the primary agrees with a bare one (change
  `0111-sandbox-tmp`, phase 1).
- `sandboxed()` gives each command a fresh `TMPDIR` outside every repository, writable and removed after it; a conductor
  whose `TMPDIR` lies in a repository stops with 2. The tests' `TMPDIR` is a folder beside `tmp_path` (change
  `0111-sandbox-tmp`, phase 2).
- `argv()` gives a Codex worker its own `TMPDIR` and `TMPPREFIX` in a fresh folder outside every repository, its one extra
  writable root, which `conduct.py` removes when the worker ends; `SHELL_RULES` forbids a here-document; `mf-release` says
  where a worker's scratch folder lies (change `0111-sandbox-tmp`, phase 3).
- The planted-key test scans `.` from inside a folder under a `.minions` of its own, so the gate's `.minions/` allowlist
  never matches the path above the scanned folder and the scan reads the keys wherever `tmp_path` lies (change
  `0111-sandbox-tmp`, phase 4).

## [0.91.0] - 2026-11-10

Gate: local 4m37s · CI not read under mf-ship · 0.90.1: local 2m49s · CI not read under mf-ship

- `open_cards.py` fails closed: a Status is judged case folded, and an unknown word, a card with no Status or a Status
  under no card exits 2 naming it (`0095·S1`). A findings file gains `files`, `commits`, `passes` and `inconclusive`, a
  card `Amend:`, so a script reads fields, not prose; the fixer gets its own reference, `references/fix.md`, its report
  ending on `plan check left:`, and each reference gains a `## Prompt` (change `0108-converge-script`, phase 1).
- `skills/mf-converge/scripts/converge.py` starts converge as code: the preconditions, the freeze, the stubs, the
  checkers in threads with prompts filled from each `## Prompt`, and the verdicts read by their fields. `sandboxed()`
  takes `out`, so a version's thread keeps its commands' output apart (change `0108-converge-script`, phase 2).
- `converge.py` runs the loop: the fixer on `fix=` always, one more pass on a red gate or a dirty tree, verify rounds to
  the cap, the pickup and its check on the needed role, a granted round, the catch-up and by-rule rounds, round 1's
  shadow, and a resume from the status log's latest event (change `0108-converge-script`, phase 3).
- `converge.py` writes the debt under its lock, running each card's **Still true?** command sandboxed: exit 1 is moot,
  prose goes unchecked. A failed worker gets one retry and a malformed findings file one rewrite worker, then a debt card,
  so a run goes on where a script can; it closes on a report read from disk (change `0108-converge-script`, phase 4).
- `conduct.py` runs converge in the version's thread through `converge.py`, starting no conducting worker; each checker,
  fixer and verify worker is its own spawn with its own log, and `conduct.py converge <id>` runs it by hand. The checker
  mailbox, its `checker` command and `surfaces.py` are gone; a converge skip is read once, with the plan (`0105·S2`)
  (change `0108-converge-script`, phase 5).
- `mf-converge` becomes a thin front for `conduct.py converge`; D78 records the script, and the decisions, principles,
  threat model and `mf-ship` lose the mailbox. Review metrics book a converge worker by its log name, and `run.py` counts
  each worker's log in the converge stage's cost and tokens. A status log that cannot be stamped now exits 2, not raising
  (change `0108-converge-script`, phase 6).
- `plan_check.py` skips a line of a living spec inside a requirement the change's delta lists under `## REMOVED
  Requirements`: a change that removes a requirement naming the code it deletes no longer halts its close
  (change `0108-converge-script`, phase 7).
- `converge.py` halts on a red close-out gate, on a worker whose log asked for a tool its station lacks and on a cap
  re-run with no grant or answer; an amend card with no command goes to the debt unchecked, and a catch-up's judge prompt
  names its selected commits. The README, the spec delta and the docstrings match (change `0108-converge-script`, round 1).

## [0.90.1] - 2026-11-10

Gate: local 2m49s · CI not read under mf-ship · 0.90.0: local 4m43s · CI not read under mf-ship

- `stamp.py` exits 2 on a `done` or `halt` given before another event, and on an event under a run whose top line is a
  `done` or `halt`, save a `halt` naming a debt or backlog lock; a converge's `done` stays its run's top line (change
  `0109-converge-done-order`, phase 1).
- The converge check of `conduct.py` stamps a `done` under the newest run's top line on top again, once both findings files
  and the tree read clean, and the run log shows `check — converge · pass · re-stamped done`; a log that `debt` buried it in
  passes with no hand step (change `0109-converge-done-order`, phase 2).
- D39, the principle *Never weaken the gate to pass*, `I16` and `T5` of `mf-build` and `mf-cut-change`, the coverage-trace
  pass and `T5` of the worker reference, and the bootstrap template gain a third way: a test whose proofs cover only a
  requirement the change's delta removes is retired by that removal (change `0109-converge-done-order`, phase 3).

## [0.90.0] - 2026-11-09

Gate: local 4m43s · CI not read under mf-ship · 0.89.0: local 4m37s · CI not read under mf-ship

- `brief_check.py` reads a brief's facts and models: a `## Facts` item must end `` (`<path>:<line>[-<line>]` at `<sha>`) ``,
  `--facts` prints them as JSON, and `--models <brief> <slug>` prints the item's models file; a tag that only starts like a
  heading, `<h12>` or `<h2-widget>`, ends no section (change `0106-cut-scripts`, phase 1).
- `facts.py place <brief>` places each brief fact at `HEAD` as stands, moved or unplaced, and `facts.py readers <name>…`
  prints a name's `git grep -nw` hits; each writes the cut's notes with `--notes` (change `0106-cut-scripts`, phase 2).
- `cut_pre.py <id>` runs every precondition of the cut, one line a check; `cut_check.py <id>` decides the self-check's
  mechanical rows, folds in `openspec validate`, the gate-edit check, the search script and the corpus check, and prints
  the rows left to judgment. The docstrings of `corpus.py` and `plan_check.py` are cut to the limit (change
  `0106-cut-scripts`, phase 3).
- `conduct.py cut` writes the item's `models.toml` from `brief_check.py --models` when it queues the cut and keeps its text
  in the entry; the run writes it again before each cutter, and the cut halts on a file the cutter changed. A tag that
  only starts like a heading ends no section in `conduct.py` either (change `0106-cut-scripts`, phase 4).
- `mf-cut-change` runs `cut_pre.py`, `facts.py` and `cut_check.py` in place of its hand steps, and `mf-plan` writes the
  facts grammar and re-measures with `facts.py`; `tests/test_skills.py` lists the scripts each skill names. D77 records
  it, amending D7, D40 and D41 (change `0106-cut-scripts`, phase 5).

## [0.89.0] - 2026-11-09

Gate: local 4m37s · CI not read under mf-ship · 0.88.0: local 2m51s · CI not read under mf-ship

- `conduct.py` gains `sandboxed()`: it runs a plain command under macOS Seatbelt, writing only to the version's trees, reading
  no credential, with no network, and stops with exit 2 where `sandbox-exec` is missing (change `0107-sandbox-runner`,
  phase 1).
- `conduct.py sandboxed -- <cmd>` runs a command under `sandboxed()` over the version's trees, and exits 2 with `no OS
  sandbox` or `no command`; `mf-ship`'s command table lists it and D51 states the rule (change `0107-sandbox-runner`,
  phase 2).

## [0.88.0] - 2026-11-09

Gate: local 2m51s · CI not read under mf-ship · 0.87.0: local 2m12s · CI not read under mf-ship

- `conduct.py` reads Codex's limit data: the rollout file a log's `thread_id` names gives each window's share and reset,
  and the `try again at` text is the fallback; a primary window at `HEADROOM` or more counts as a limit (change
  `0104-codex-limits`, phase 1).
- A usage limit at the run's probe is no refusal: the run logs `codex limited until <time>` and goes on, and only a
  version or queued cut with a station on Codex halts, alone (change `0104-codex-limits`, phase 2).
- A Codex checker that is limited runs on Claude on converge's model and effort until the reset, waiting for one at most
  15 minutes away inside converge's time; a served checker, and a Codex probe it starts, gets only what is left of
  converge's time, and a converge
  halt naming a usage limit gets no rescue and no supervisor (change `0104-codex-limits`, phase 3).
- A mailbox checker's answer names its tokens and `fallback: codex usage limit`; `conduct.py` stamps its findings file's
  `model:` and `tokens:`, and each Codex spawn's log ends with its share of the 5-hour and weekly windows, which the run
  metrics sum as `codex-window-5h` and `codex-window-week`; `prices.toml` gains the Claude rows (change
  `0104-codex-limits`, phase 4).
- Each linked worktree's gitdir is a Codex writable root, the config guard reads each linked worktree's `config.worktree`,
  and the Codex probe writes a linked worktree's index with `git write-tree`; a skipped test runs Codex's own sandbox
  when `MF_REAL_CODEX=1` (change `0104-codex-limits`, phase 5).
- A checker request carries an id line and its answer names it, so a leftover answer is waited past; D76 records the Codex
  usage limit, D47, D51, D53, D67 and D68 follow it, and `THREAT_MODEL.md` and `skills/mf-ship/SKILL.md` say what a
  request can still do and what a limit halts (change `0104-codex-limits`, phase 6).
- The real-Codex test passes against codex-cli 0.163, whose `codex sandbox` needs a permission profile: it carries
  conduct's writable roots in one, `/tmp` and the temp folder read-only, in an empty `CODEX_HOME` (change
  `0104-codex-limits`, phase 7).

## [0.87.0] - 2026-11-09

Gate: local 2m12s · CI not read under mf-ship · 0.86.0: local 2m14s · CI not read under mf-ship

- The models line takes `converge skip`, `conformance skip` and `adversarial skip`; `brief_check.py` refuses a skip beside
  `shadow`, a model or effort, and both checkers skipped. `mf-cut-change` drops its dead `skip, read by hand` text and
  writes a brief's skip as `skip = true` in `models.toml` (change `0105-converge-switches`, phase 1).
- `conduct.py` reads `skip = true` under `[converge]` or a checker's table: a skipped converge sends a built version to
  integrate and release, the run log saying `converge skipped — plan`; a skipped checker takes `<role>=skip` in the
  converge prompt and is not probed (change `0105-converge-switches`, phase 2).
- Converge dispatches the checker not skipped alone; `skip_stub.py` writes the skipped one's findings file clean at `HEAD`,
  `mode: skipped`, and refuses a checker's file holding cards not cleared. `mf-release` states `converge: skipped — by plan` and `<role>: skipped`, and `review_metrics.py` books a
  worker by the start of its description, a stub's `0` a gap (change `0105-converge-switches`, phase 3).
- A root `AGENTS.md` line `**Converge:** skip`, `conformance skip` or `adversarial skip` pre-fills the models line in
  `mf-plan` and the cut, and the cut warns when an adversarial skip's tasks name a `## Surfaces` file (change
  `0105-converge-switches`, phase 4).
- D75 records the skip switches and D14 names them; `THREAT_MODEL.md` accepts a planted `skip` in `models.toml` (change
  `0105-converge-switches`, phase 5).

## [0.86.0] - 2026-11-09

Gate: local 2m14s · CI not read under mf-ship · 0.85.0: local 2m8s · CI not read under mf-ship

- Converge's round-1 fix pass takes Step 8's pickup with its blockers, so round 2 verifies them all and Step 8 runs no
  second pickup; a pickup whose fixer commits nothing gets no check. A finding whose mechanism a debt card holds names
  `repeat of <card>` and keeps its grade (change `0103-fewer-rounds`, phase 1).
- The converge fixer may append `Fix note (<date>, <card id>): <line>` to a `### D<n>` entry in `design.md`; `conduct.py`
  reads an appended note as no decision change, and converge's close-out names each note (change `0103-fewer-rounds`,
  phase 2).
- `plan_check.py` re-runs each ticked `Verify:` and finds unticked boxes, removed names the plan still claims and the
  base's tests gone. The build runs it before `build.done`, the converge fixer after each fix and Step 7 after the gate,
  halting `amend needed — plan check` on a line only the plan can clear, which `mf-rescue` amends (change
  `0103-fewer-rounds`, phase 3).
- `make corpus` runs `scripts/corpus.py` over `scripts/corpus.toml`'s cases, the repo's readers of run data over the run
  directory, outside `make gate`. The cut marks a sub-task that adds such a reader `**CORPUS**`, the build runs
  `make corpus` after it, and the plan check finds its case (change `0103-fewer-rounds`, phase 4).
- `brief_check.py` and the cut station's `## Dependencies` check read Markdown with `markdown-it-py` as CommonMark does,
  so a fenced heading holds no section and a table row GFM renders is read; a lone carriage return halts the brief, and
  the cut reads the branch as `refs/heads/<id>`. A fuzz corpus compares both readers with the rendered page (change
  `0103-fewer-rounds`, phase 5; closes `0091·R4`, `0091·S4`, `0091·S5`).
- `mf-cut-change` runs its plan reviews on Opus 5.5 · high by name, whatever the cut's model; `mf-plan`'s default cut model
  becomes Sonnet 5.5 · high (change `0103-fewer-rounds`, phase 6).
- D74 records the cuts to converge's rounds; D2, D53, D65 and D71 follow it, and the coding standards, `AGENTS.md` and the
  threat model name the `markdown-it-py` header, `make corpus`, the fix note and the plan check (change
  `0103-fewer-rounds`, phase 7).
- `plan_check.py` holds a re-run `Verify:` to the output it names: a command exiting 0 fails when it prints something where
  the `Verify:` says `prints nothing`, or other than the number it names; a `grep -c` printing `0` on exit 1 passes
  (change `0103-fewer-rounds`, phase 8).

## [0.85.0] - 2026-11-09

Gate: local 2m8s · CI not read under mf-ship · 0.84.0: local 2m13s · CI not read under mf-ship

- Under `mf-ship`, the build spawns `mf-build` once per unticked phase, `phase=<N>`, then once for the close,
  `phase=close`. A phase spawn passes only on its phase ticked at `HEAD` on a clean tree, so no phase runs twice
  without an amend (change `0102-build-per-phase`, phase 1).
- Phases hand over through `.minions/changes/<id>/build-notes.md`: `mf-build` reads it and appends a section a phase,
  the conductor keeps 40 lines of each append, through a descriptor that follows no link, and a stacked reset removes
  it (change `0102-build-per-phase`, phase 2).
- The cut rates each phase ` · moderate` or ` · hard`; a moderate phase builds on `[build.moderate]` when the models
  file names it, on `[build]`'s executor, and `brief_check.py` takes an optional, hostless `build-moderate` part
  (change `0102-build-per-phase`, phase 3).
- D73 records the build's worker per phase; D65, D64, D57 and D13 follow it, the threat model names `build-notes.md`,
  and `mf-ship`'s flow shows a worker a phase (change `0102-build-per-phase`, phase 4).

## [0.84.0] - 2026-11-08

Gate: local 2m13s · CI not read under mf-ship · 0.83.0: local 2m10s · CI not read under mf-ship

- A dependent stacks on its one unreleased dependency's built head once that build passes: `conduct.py` merges it in as
  `chore(stack)`, writes `stacked-on`, builds the dependent, and holds it as `stacked` until the release is merged back;
  `delta` skips a change the merge archived, and `merge_in` checks the git config again before its commit (`0050·R5`)
  (change `0099-stacked-builds`, phase 1).
- While `stacked-on` stands, the gate's diff coverage, the build's gate check and metrics, and `mf-simplify`'s range take
  its sha as their base, and `I17` passes on that head holding the dependency's change (change `0099-stacked-builds`,
  phase 2).
- A decision-changing amend in the dependency past the stacked-on head resets the dependent to its cut commit; the
  merge back runs `integrate.py`'s `changelog` rule, which keeps only the entries past a stacked base's, so the
  dependency's are not carried twice (change `0099-stacked-builds`, phase 3).
- The `after-wait-minutes` run metric measures a dependent's wait on its `after:` ids; D72 records the stacked build,
  D44, D45, D47, D57 and D63 follow it, and the threat model names it and drops `0050·R5` (change
  `0099-stacked-builds`, phase 4).
- `after-wait-minutes` closes a wait only with a later event of its own run, so the time between a stopped run and the
  next no longer counts as a dependency wait (change `0099-stacked-builds`, converge fix S2).
- The reset holds past the dependency's release: a decision-changing amend the dependency made before releasing
  resets the stacked dependent before the merge back, so it builds again on the default branch rather than on a
  superseded decision (change `0099-stacked-builds`, phase 5).

## [0.83.0] - 2026-11-08

Gate: local 2m10s · CI not read under mf-ship · 0.82.0: local 2m22s · CI not read under mf-ship

- A plan reviewer starts from a packet — the change directory, `HEAD`, the cut's notes and the question — with a budget
  of 40 turns, and a second review judges only the change directory's diff since the first (change
  `0101-cut-converge-diet`, phase 1).
- The cut's helpers run on Sonnet 5.5 · medium where the host offers it, and the cut writes their answers and the facts
  it read to `cut-notes.md`, which it reads in place of the files again (change `0101-cut-converge-diet`, phase 2).
- Once no blocker is open, converge checks a pickup's fix with one verify worker over the pickup's own diff, which is no
  round; the fixer corrects the `design.md` prose a `drift` card names, never a decision (change
  `0101-cut-converge-diet`, phase 3).
- The bundle holds each requirement its delta modifies or removes as a diff from the living spec; `debt_match.py` writes
  the debt cards on the diff's files to `debt-cards.md`, which adversarial reads in place of the bundle; each checker
  reads `diff.patch` once, in slices (change `0101-cut-converge-diet`, phase 4).
- The release reads each findings file's frontmatter and card lines alone; D71 records the cut and converge diet, D16,
  D40, D53, D57, D64 and D66, the principles and the threat model's surfaces follow it (change
  `0101-cut-converge-diet`, phase 5).

## [0.82.0] - 2026-11-08

Gate: local 2m22s · CI not read under mf-ship · 0.81.0: local 2m29s · CI not read under mf-ship

- Each Claude worker starts with its station's tools alone, the operator's plugins, output style and auto-memory off, no
  dynamic prompt sections, and a 1-hour cache for the cut and converge, 5 minutes for the rest; it reaches only the
  worktrees of open versions and queued cuts, a tool its station lacks halts it, and the probe names its first turn's
  context (change `0100-worker-diet`, phase 1).
- The cut and the build read the decisions they cite and an index, which `bundle.py --decisions` prints, and the
  principles and the threat model when a task names them; the converge conductor reads no mandatory context and runs on
  Sonnet 5.5 · high by default, its fixer and verify workers at `medium`; one `stamp.py` call writes several events
  (change `0100-worker-diet`, phase 2).
- `gate_run.py` runs the gate without `VIRTUAL_ENV` and prints its summary line alone when green, make's output first
  when red; pytest prints short tracebacks (change `0100-worker-diet`, phase 3).
- `review-metrics.json` holds each converge worker's tokens, dollars and first-turn context, each round and role's
  dollars, and each station's cost with the cut and the supervisor among them; the page reads every repo a run started
  in, and the role table shows its median duration and tokens again (change `0100-worker-diet`, phase 4).
- A converge subagent's tokens and dollars are a gap, as Claude's log holds no subagent's final output count; a Claude
  mailbox checker's are its `result` event's; and each round and role's dollars sum its own run's workers alone, never
  an amend run's of the same round (change `0100-worker-diet`, converge fixes S1 and S2).
- D70 records the lean worker; D48, D50 and D64 name the cited decisions, every repo a run started in, the cost per
  worker and the conductor on Sonnet 5.5 · high; the threat model and the principles follow (change `0100-worker-diet`,
  phase 5).

## [0.81.0] - 2026-11-08

Gate: local 2m29s · CI not read under mf-ship · 0.80.0: local 2m20s · CI not read under mf-ship

- A brief's head may name `· beside: <ids>`; `conduct.py cut` takes `beside=<ids>` and queues it, the cutter writes
  `beside: [<ids>]` into the proposal, and nothing waits on it. `brief_check.py` takes a models or Acceptance line only
  under a head, and halts an HTML heading or a non-ASCII spelling of a checked one (change `0098-beside`, phase 1).
- The plan's parallel-with check proposes `after:` only when one version needs a symbol, decision or requirement the
  other adds, else `beside:`; its template and close carry `beside`, and D69 records it, with `mf-ship`'s `cut` row
  (change `0098-beside`, phase 2).
- D69's why names no counts, so it matches the design's quotation; the counts stay in the design's evidence (change
  `0098-beside`, phase 3).

## [0.80.0] - 2026-11-08

Gate: local 2m20s · CI not read under mf-ship · 0.79.0: local 1m54s · CI not read under mf-ship

- A brief's models line may name a host, `codex/gpt-6.1-sol`, and add `conformance`, `adversarial` and `fix` parts and a
  last `shadow`; a conformance or adversarial table may name its `executor`, and the run probes it and each shadow's host
  (change `0097-cross-model`, phase 1).
- A converge checker on another host than converge's runs through its version's checker mailbox in the home queue:
  the conductor sends it with `conduct.py checker`, and `conduct.py` spawns it on the plan's model, at most
  `CHECKER_SPAWNS` a converge spawn; a findings file names its `executor:` (change `0097-cross-model`, phase 2).
- Under `[converge] shadow = true`, round 1 also runs the other host's checkers on the same freeze into shadow files that
  drive nothing, and `overlap.py` counts what each side alone caught (change `0097-cross-model`, phase 3).
- The review metrics read per role, executor and model, a mailbox checker's log as a cost cell, escapes and the shadow
  overlap, and open the page on the headline numbers; the run metrics count a checker's log in converge's cost and its
  role's tokens; a verify log line names its card (change `0097-cross-model`, phase 4).
- D68 records cross-model converge and its shadow round; D11, D40, D41, D47, D49, D50 and D64, the threat model and the
  principles name the checker mailbox (change `0097-cross-model`, phase 5).

## [0.79.0] - 2026-11-08

Gate: local 1m54s · CI not read under mf-ship · 0.78.0: local 1m51s · CI not read under mf-ship

- A Codex worker starts with `--ignore-user-config` and `--json`, so the operator's Codex config — its MCP servers,
  plugins and model — sets nothing; `tests/fake_codex.py`, a fake `codex` on `PATH`, proves it (change
  `0096-codex-ready`, phase 1).
- A Codex worker's JSON log reads as a Claude log does: its denials, usage limit and MCP calls, and a spawn line naming
  its model; the run and review metrics price its tokens by the new, empty `skills/mf-review-metrics/prices.toml`, a
  model with no row, or none named, a cost gap, and a station's dollars, turns or seconds a gap when one of its logs lacks them (change
  `0096-codex-ready`, phase 2).
- A writable root or working directory a worker swapped for a link halts the next Codex spawn, and no Codex worker has
  `/tmp` as a root (change `0096-codex-ready`, phase 3).
- A run's Codex probe, past its scratch edit, runs one conformance checker on a fixture and passes on a findings file to
  the contract and a usage event, its verdict logged, never judged; D67 records it, and D47, D51 and the threat model
  follow (change `0096-codex-ready`, phase 4).

## [0.78.0] - 2026-11-08

Gate: local 1m51s · CI not read under mf-ship · 0.77.0: local 1m54s · CI not read under mf-ship

- Converge's checkers become **conformance**, which holds the code to the change's own plan, and **adversarial**, which
  tries to break it: `conformance.md` and `adversarial.md`, `generic-conformance.md` and `generic-adversarial.md` with a
  packet each; a run moves a folder's old `review.md` and `security.md`, and a hand-run station halts on them; a
  security card is an adversarial card of category `security` (change `0095-converge-roles`, phase 1).
- `debt_match.py` appends the debt cards on the diff's files to the bundle, so no worker reads `.minions/debt.md`, and
  each packet reads `diff.patch` once (change `0095-converge-roles`, phase 2).
- A verify round reads its open cards, which `open_cards.py` extracts, the fix diff and `references/verify.md`, never
  the first round's packet; conformance moves to the mid tier · high (change `0095-converge-roles`, phase 3).
- D66 records the two checkers; D48 and `AGENTS.md` say which worker reads the bundle and which the threat model; the
  reading set is measured per role (change `0095-converge-roles`, phase 4).

## [0.77.0] - 2026-11-08

Gate: local 1m54s · CI not read under mf-ship · 0.76.0: local 1m56s · CI not read under mf-ship

- `mf-cut-change` runs a first plan review always and a second only when a fix changes a decision or a task, each by a
  fresh worker; a build whose highest row of *Suggesting models* is the moderate one runs whole on Sonnet 5.5 · high,
  and `mf-plan`'s models line follows it (change `0093-lighter-build-cut`, phase 1).
- D65 records the lighter plan review and moderate build; D7, D40 and D41 say so, and D42 accepts the plan-review scan
  the Acceptance asked for (change `0093-lighter-build-cut`, phase 2).

## [0.76.0] - 2026-11-07

Gate: local 1m56s · CI not read under mf-ship · 0.75.0: local 1m56s · CI not read under mf-ship

- A hard brief holds `## Dependencies`, `None.` or a row per approved package, and `brief_check.py` reads
  `## For the cut` by a line grammar, holds checked lines to `isprintable()` and each checked heading to one form, so
  no unparsed form reaches the cut (change `0091-cut-halts`, phase 1).
- `conduct.py cut` copies the item's `## Dependencies` rows into the home queue, and the cut station halts a cut whose `design.md` lists a package or constraint outside them, never reading the brief for
  approval (change `0091-cut-halts`, phase 2).
- Unattended, `mf-cut-change` commits a `## Dependencies` row the brief lists for its change and halts on any other; a
  hand cut halts on an id the queue holds, naming the brief and `conduct.py rejoin` (change `0091-cut-halts`, phase 3).
- A cut halt the plan answers — a cutter's doubt, or a package the queued rows do not approve — ends
  `· needs <id> its brief answered (…), then conduct.py rejoin <id>`, in the log, `status`, `report` and the closing
  line, so the halt names its command (change `0091-cut-halts`, phase 4).
- D62 records that a queued cut's packages are approved at the plan; D38, D58, the principle *A new dependency halts
  for a person* and `THREAT_MODEL.md`'s entry points say so (`0082·S5`) (change `0091-cut-halts`, phase 5).
- A `rejoin` of a queued cut keeps its queued packages and takes a row the brief adds only with
  `conduct.py rejoin <id> --yes <hash>`, which its halt names, so a row a cutter plants after a disk fix is never queued
  (`0091·S1`) (change `0091-cut-halts`, phase 6).

## [0.75.0] - 2026-11-07

Gate: local 1m56s · CI not read under mf-ship · 0.74.0: local 5m48s · CI not read under mf-ship

- The models file's `[converge.review]`, `[converge.security]` and `[converge.fix]` are planned stations of `conduct.py`,
  read once and passed in the converge prompt as `and <role>=<model>/<effort>`; converge puts each on its worker's
  call, the fixer on review's model for a blocking card, and the cut writes them on tiers (change
  `0094-lighter-converge`, phase 1).
- Converge writes `bundle.md` at each freeze with `skills/mf-converge/scripts/bundle.py` — the decisions the change
  cites, in full, an index of all, and the living requirements its delta modifies or removes — and each worker reads it
  in place of `docs/decisions.md` and the living specs (change `0094-lighter-converge`, phase 2).
- `THREAT_MODEL.md` and the bootstrap's template gain `## Surfaces`; `skills/mf-converge/scripts/surfaces.py` gives a fix
  that touches none, with no security card awaiting its checker, its security head by rule, and review alone verifies
  it (change `0094-lighter-converge`, phase 3).
- D64 records what converge spends; D11 and D41 brought in line, `README.md` says it, and the worker reading set counts
  the decisions' index, watched at 10,500 words (change `0094-lighter-converge`, phase 4).
- `test_a_fix_reaching_no_surface_takes_security_by_rule` runs one fake run, the by-rule one: the verified path is
  `test_a_fix_that_reaches_security_is_verified`'s at the unit layer (change `0094-lighter-converge`, phase 5).

## [0.74.0] - 2026-11-07

Gate: local 5m48s · CI not read under mf-ship · 0.73.0: local 2m2s · CI not read under mf-ship

- `mf-converge` answers a halt past its head with one catch-up run marked `· amend` over `<judged head>..HEAD`, in
  place of the `· amended` reopen from round 1; its amended `Verify:` lines run first, and no amend passes by rule
  (change `0092-amend-round`, phase 1).
- `conduct.py` answers a converge halt past its head by any amend of the change directory among the commits after it,
  as the skill does; `_amendable` reads the `· amend` mark, and the new `amend-rounds` metric counts amend runs, which
  `converge-rounds` skips (change `0092-amend-round`, phase 2).
- D63 records the amend round; D15, D47, D53, D60 and D61, the principles, the threat model and the rescue's and
  supervisor's role lines brought in line (change `0092-amend-round`, phase 3).

## [0.73.0] - 2026-11-07

Gate: local 2m2s · CI not read under mf-ship · 0.72.0: local 2m3s · CI not read under mf-ship

- A passed cut records its brief's path in the home queue's `briefs/<id>`, and the supervisor's prompt names it as
  `brief=<path>` while it names a file, so the plan's intent outlives the queue entry (change
  `0090-supervisor-merge`, phase 1).
- Under the switch, the supervisor also answers an `integrating` halt on a semantic conflict, once an open merge across
  runs: it stages a Markdown settle under `openspec/` and `docs/` and writes `integrate.settled`, the run checks the open
  merge, and `mf-integrate` `with settled=supervisor` commits it naming `the supervisor` (change
  `0090-supervisor-merge`, phase 2).
- D45, D57 and D61 record the supervisor's settle and the kept brief; the threat model, `mf-ship` and README brought in
  line (change `0090-supervisor-merge`, phase 3).

## [0.72.0] - 2026-11-07

Gate: local 2m3s · CI not read under mf-ship · 0.71.1: local 1m58s · CI not read under mf-ship

- `conduct.py` runs `mf-supervise` under a version's switch after its rescue diagnosed a build or converge halt or was
  spent on it, once a halt and `SUPERVISES = 2` a version a run, `claude-opus-5-5` at `high` when `[supervise]` names
  none; its checked amend goes on in the thread (change `0089-supervisor`, phase 1).
- A refused supervisor amend is held as a rescue's, never taken as the person's; a grant waits while the supervisor
  runs, and no supervisor runs over a blocking security card at a converge halt (change `0089-supervisor`, phase 2).
- A new skill, `mf-supervise`, writes the supervisor's one amend; `mf-rescue` and `mf-ship` put an amend's new sub-task
  in a new phase after the last, and converge reads a `Supervisor:` amend in a round, never by rule (change
  `0089-supervisor`, phase 3).
- `report`, the run's close and the `supervisor-decided` metric name each supervisor amend; D61 records the supervisor,
  with D15, D47, D53 and D60, the threat model, the principles, README and `AGENTS.md` brought in line (change
  `0089-supervisor`, phase 4).
- A findings card whose **Status** a station wrapped in backticks reads as open to the cap's automatic grant and the
  supervisor's security bar, as its **Priority** already did (change `0089-supervisor`, converge).

## [0.71.1] - 2026-11-07

Gate: local 1m58s · CI not read under mf-ship · 0.71.0: local 1m55s · CI not read under mf-ship

- `conduct.py`: a file at `.minions/debt.lock` halts the move as a file, not a lock; a kept-worktree re-cut names its
  remedy, as `mf-ship`'s `cut-halted` row now does; a request taken at a poll's bottom waits out the poll; an amend that
  answers a rescued halt drops the stale diagnosis (change `0088-paydown-2`, phase 1).
- `brief_check.py` halts on a top-level `## For the cut` item, whatever its list marker, indent, tab or extra space, that
  does not open `<n>. ` and one space, on a models line not written `- models:` or a second one, and on a head with a
  second `after:`, and on a `## Decisions` or `## For the cut` line holding whitespace other than a space or a tab, and
  reads a heading written with NBSP or U+3000 as its plain form, each `## For the cut` heading's list checked apart, so
  fewer forms reach `conduct.py cut` unchecked; `0083·S3`'s others stay carded; a tenth item nested as the template
  writes it passes; its
  why line cites a tracked design (change `0088-paydown-2`, phase 2).
- `skills/mf-converge/scripts/stamp.py` writes each status-log event and run heading with the clock's time, refusing a
  log that is a link; converge writes no time by hand, so a log's times show a dead run truly (change `0088-paydown-2`,
  phase 3).
- The archived designs of `0071`, `0076`, `0083`, `0084` and `0085`, and `0083`'s proposal, say what the code does;
  `THREAT_MODEL.md`'s *Known gaps* lists only cards still carded and keeps each accepted route as its record (change
  `0088-paydown-2`, phase 4).
- `brief_check.py`'s whitespace rule halts a checked line by its section and number, so an NBSP-led head after a blank
  line no longer passes unchecked: one rule in place of a fold per whitespace form (change `0088-paydown-2`, phase 5).

## [0.71.0] - 2026-11-07

Gate: local 1m55s · CI not read under mf-ship · 0.70.1: local 1m55s · CI not read under mf-ship

- Converge halts `amend needed` on an amend card — one whose **Fix** or `wontfix` note names the change's `tasks.md` or
  `design.md` — at Step 9, before the debt, instead of shipping a stale archive; the verify pass keeps its `wontfix`, and
  the answered halt, both files clean, goes on in the catch-up round (change `0087-drift-amends`, phase 1).
- The record: `mf-rescue` amends what an `amend needed` halt's cards name, an open drift card's **Fix** included; D15's
  drift line and D16's debt line name the amend card as the exception (change `0087-drift-amends`, phase 2).
- The catch-up after an answered `amend needed` halt reads a rescue's amend, its `Rescue:` trailer, in one Step 7 round;
  only the person's passes by rule, so review still reads what a rescue writes. An amend card goes on to the debt when an
  answered halt logged since the newest `round 1 · start` named it or the debt holds it, so a later catch-up does not halt
  again (change `0087-drift-amends`, phase 3).

## [0.70.1] - 2026-11-07

Gate: local 1m55s · CI not read under mf-ship · 0.70.0: local 1m57s · CI not read under mf-ship

- A planned decision id the default branch took is renumbered: `integrate.py decisions` and `gate_check.renumbered`
  count an id the plan cites with its title, and `conduct.py` and `replay` run the `decisions` rule on every merge,
  so such a version builds with no person; D45 says so. A clean merge whose rule halts names `git merge --no-ff
  --no-commit` (change `0086-ship-fixes-3`, phase 1).
- `integrate.py delta` keeps a MODIFIED requirement whose delta only inserts into the default branch's block and keeps
  nothing it removed, so a delta that already holds the default branch's change merges with no note (change
  `0086-ship-fixes-3`, phase 2).
- `conduct.py`, `awake.py` and `integrate.py` say "not in a git repository", or "not a worktree root", only when git
  says so; any other git failure prints git's first stderr line and `run it as uv run --script <path>` (change
  `0086-ship-fixes-3`, phase 3).

## [0.70.0] - 2026-11-06

Gate: local 1m57s · CI not read under mf-ship · 0.69.0: local 1m30s · CI not read under mf-ship

- A converge `amend needed` halt gets its rescue's amend to `tasks.md` and `design.md`'s prose, met on entry or after a
  check, and the version converges again in the same run; one naming a `critical` or `high` security card gets a
  diagnosis (change `0085-self-healing-ship`, phase 1).
- The switch: `decide = "recommended"` atop a version's models file, read once a run, passes `decide=recommended` to its
  rescue, which may then edit `proposal.md` and `design.md`'s `## Decisions` with `Decided-by: rescue`; the run logs
  `decided`, the close, `done` and `report` name it, and `rescues-decided` counts it (change `0085-self-healing-ship`, phase 2).
- The run goes on: the person's amends landing during a rescue let the version go on, logged `amended`; each poll, one
  `REJOIN_POLL` window, takes back a halted version whose stage or `HEAD` changed on disk, read the same at two polls,
  with no request; the close names what each halted version needs (change `0085-self-healing-ship`, phase 3).
- The record: D60 states that a run heals its own halts; D47 and D53 take the `amend needed` rescue, the switch and the
  person's amends; `THREAT_MODEL.md` and `mf-ship`'s skill say the same (change `0085-self-healing-ship`, phase 4).

## [0.69.0] - 2026-11-06

Gate: local 1m30s · CI not read under mf-ship · 0.68.1: local 1m58s · CI not read under mf-ship

- `skills/mf-plan/scripts/brief_check.py <brief>` holds a hard brief to the cut station's shape: a `hard` title, an
  `At` line, a filled `## For the cut` whose items' slug, bump, `after` and models keep `conduct.py cut`'s shape, and
  Acceptance and `Verify:` commands that keep `verify_check.py`'s shell rules; it exits 1 naming each halt, 2 when it
  cannot check (change `0083-plan-queues`, phase 1).
- `mf-plan`'s hard close names each change's models and `decide: recommended` in `## For the cut`, runs
  `brief_check.py` to green, shows the items and `conduct.py status`, asks once "confirm, and queue it?", and on yes or
  `then=ship` queues each cut with `conduct.py cut`, the yes reaching every merge and push in the run, so the person
  plans on in the same chat; D59 records it (change `0083-plan-queues`, phase 2).

## [0.68.1] - 2026-11-06

Gate: local 1m58s · CI not read under mf-ship · 0.68.0: local 1m31s · CI not read under mf-ship

- A converge halt before round 1 — no `start` in its run, no `· grant` mark, no `verify: halt` — is answered by any commit past its head, or
  run again once a run at the same head; `mf-converge` opens a plain new run for it, and no rescue starts
  (change `0084-ship-fixes-2`, phase 1).
- Load-bound tests get slack: the stale-lock test's young lock is `LOCK_STALE - 60` old, `tests/test_metrics.py`'s limit is
  5 s with its timeout in a `slow` test, and `_when_logged` polls the halted version's named thread
  (change `0084-ship-fixes-2`, phase 2).
- Every worker's environment holds `TMPDIR=<primary>/.minions/tmp`, beside `UV_CACHE_DIR`, emptied at a run's start, so
  `mktemp` lands inside the sandbox, and Codex takes it as no writable root of its own; `mf-release` Step 2 names `mktemp`
  for the fold (change `0084-ship-fixes-2`, phase 3).

## [0.68.0] - 2026-11-06

Gate: local 1m31s · CI not read under mf-ship · 0.67.0: local 1m45s · CI not read under mf-ship

- `conduct.py cut <slug> <bump> brief=<path>` takes the next free number under the queue lock in
  `~/.mf-ship-origin/<digest>.queue/`, reserves it in `.minions/cuts/<id>`, and hands it to the live run or starts one;
  rejoin requests move to that queue, where no worker writes, and a run's close starts the next run on a standing request
  (change `0082-cut-station`, phase 1).
- A run takes each queued cut: it makes the branch and worktree, spawns `mf-cut-change … unattended=yes` as the station
  `cut`, sandboxed to that worktree, the run directory and the brief, checks the cut on disk, then builds it; a cut that
  fails is `cut-halted`, shown by `status`, with no rescue, and `rejoin <id>` cuts it again (change `0082-cut-station`,
  phase 2).
- `mf-cut-change unattended=yes` never waits: under the brief's `decide: recommended` it takes the recommended option and
  logs a `decided by the cutter` row in the brief, else it halts in `cut.halt`; it writes `models.toml` from the brief.
  Both modes take an `At` value only as 7 to 40 hex digits (change `0082-cut-station`, phase 3).
- D58 records the cut station; D20, D38, D41, D44, D47, D51 and D57 amended. The threat model, the principles,
  `mf-ship`'s skill and the README name the queue, the cutter's reach and `cut-halted` (change `0082-cut-station`,
  phase 4).

## [0.67.0] - 2026-11-06

Gate: local 1m45s · CI not read under mf-ship · 0.66.0: local 1m18s · CI 0m42s (CI at d897227)

- `skills/mf-cut-change/scripts/awake.py start|stop <change-id>` holds `caffeinate -is -t 7200 -w <host pid>` for a cut run
  by hand, recorded in `.minions/awake/<change-id>`, and stops only a recorded `caffeinate`
  (change `0081-cut-awake`, phase 1).
- `mf-cut-change` starts the hold at the head of Step 1, stops it at every halt and at Step 11, and says a closed lid sleeps
  the Mac; D57 names `awake/` among the run directory's generic folders (change `0081-cut-awake`, phase 2).

## [0.66.0] - 2026-11-06

Gate: local 1m18s · CI 0m42s (CI at d897227) · 0.65.0: local 1m21s · CI not read under mf-ship

- A change's review, security and status-log files and its diff patch live in `.minions/changes/<change-id>/`, found
  through one `_change_dir` per script; `metrics.py`'s own helper is `_spec_dir` (change `0080-minions-layout`, phase 1).
- A change's worker logs are `.minions/changes/<change-id>/logs/<stamp>-<station>[-<n>].log`, read there by the run and
  review metrics and the rescue; the run's probe keeps `runs/<stamp>/run_<station>.log` (change `0080-minions-layout`, phase 2).
- The models file, integrate's notes, build's marks, the rescue's diagnosis, the release's `held` and the gate-check
  export move into the change's folder as `models.toml`, `integrate.{md,red,resolved}`, `build.{done,halt,closing}`,
  `rescue.md`, `release.held` and `gate-check/` (change `0080-minions-layout`, phase 3).
- `conduct.py run` moves an old layout into `.minions/changes/` at its start, under the claim, leaving strays; a file
  beside its new one, or a link, halts before any worker. `status` and `report` name an old layout, and `grant`,
  `integrate.py`, `gate_check.py`, `run.py` and hand-run stations halt on it, naming `/mf-ship`
  (change `0080-minions-layout`, phase 4).
- `review_metrics.py` reads a repo no run has moved, the change's folder winning over its old files
  (change `0080-minions-layout`, phase 4).
- D57, *One folder per change in `.minions/`*, records the layout; the principles, `AGENTS.md`, `CONTRIBUTING.md` and its
  bootstrap template and `THREAT_MODEL.md` name the change's folder (change `0080-minions-layout`, phase 5).

## [0.65.0] - 2026-11-06

Gate: local 1m21s · CI not read under mf-ship · 0.64.0: local 1m27s · CI not read under mf-ship

- The deferred work's file, lock, status-log event and proposal key are `.minions/debt.md`, `.minions/debt.lock`, `debt` and
  `debt:` in `conduct.py`, converge, the release and the run and review metrics; each reader still takes the old name
  (change `0079-debt-rename`, phase 1).
- The word "backlog" leaves the live record for "debt": D15, D16, the principles, `AGENTS.md`, `THREAT_MODEL.md`, the plan,
  cut and review skills; `scripts/metrics/backlog.py` is `debt.py`, the metric id kept (change `0079-debt-rename`, phase 2).
- `conduct.py run` moves an old `.minions/backlog.md` to `debt.md` and clears a stale `backlog.lock` at its start, under the
  claim; both files, or a young old lock, halt the run before any worker (change `0079-debt-rename`, phase 3).
- The move holds `.minions/debt.lock` and never replaces a `debt.md`: a young lock, or a debt file a hand-run converge
  wrote since the check, halts the run (change `0079-debt-rename`, converge).
- An old lock halts the move only beside an old file, and a plain file there halts naming its kind; an old file that is a
  link halts rather than make the debt a second name of its target (change `0079-debt-rename`, converge).
- Converge's stations read an old `.minions/backlog.md` when no `debt.md` stands, and converge's Step 9 and the release's
  paydown halt while one stands, a re-run resuming after `/mf-ship` moves it (change `0079-debt-rename`, converge).

## [0.64.0] - 2026-11-06

Gate: local 1m27s · CI not read under mf-ship · 0.63.0: local 1m43s · CI not read under mf-ship

- Converge writes one `verdicts` line per role, naming its executor, model, effort and tokens, and a card gains
  `**Round:**`; a spawn line names its effort, and a station spawned again in one stamp writes `-2.log` and on, which
  the review metrics' cost table and the rescue read (change `0077-run-metrics`, phase 1).
- `scripts/metrics/run.py` records a release's run in its data file: the lead, the minutes per stage and the person's
  waits, converge's rounds, round 1's blockers and the grants, the halts by station, the rescues, and the build and
  fix commits; a stage the run left no data for is a gap (change `0077-run-metrics`, phase 2).
- The run metrics add the cost and tokens per station, from each spawn's log, the release's own left out, and the cost
  per changed line; per role, the confirmed and refuted cards and the tokens per confirmed card, all turns; the escapes;
  and the cards carried to the backlog and paid (change `0077-run-metrics`, phase 3).
- The review metrics read the status log's tokens per role, in every form a `verdicts` line holds, fill a Codex round's
  gap from the operator's Codex sessions, and write `review-metrics.json` beside the page: a record per round and role;
  D50 records it (change `0077-run-metrics`, phase 4).

## [0.63.0] - 2026-11-05

Gate: local 1m43s · CI not read under mf-ship · 0.62.1: local 1m43s · CI not read under mf-ship

- `scripts/metrics/codebase.py` measures the codebase from the tree — the largest module, modules over 1,000 lines,
  functions over complexity 10 by Ruff's `C901`, suppressions, test lines per code line, Python lines and dependencies —
  and the catalogue's `code` group names each (change `0078-code-metrics`, phase 1).
- The gate's pytest step writes the junit report `.minions/test-report.xml`; `codebase.py` reads the suite's seconds, the
  slowest test, the tests' summed seconds and the tests over 5 s from it, and total coverage from `coverage.xml` under
  the same check; a missing or stale report is a gap (change `0078-code-metrics`, phase 2).

## [0.62.1] - 2026-11-05

Gate: local 1m43s · CI not read under mf-ship · 0.62.0: local 2m6s · CI not read under mf-ship

- The fake worker and the fake `ps` start under `python -S`, so coverage's `.pth` no longer starts in them; their own
  children still inherit coverage (change `0075-test-speed`, phase 1).
- The tests that repeat another's assertions go, each mapped to the test that carries it: the forged release's ref and
  hand-release cases, `test_a_good_read_keeps_the_offline_base`, most of the include-topology grid and
  `test_mf_integrate_runs_its_script`; `test_the_release_gates_its_fold_fresh`, a phrase scan, is retired by D42;
  `test_a_version_cut_during_a_run_joins` merges into `test_a_new_executor_is_probed_mid_run` (change
  `0075-test-speed`, phase 2).
- `test_a_forged_release_is_not_pushed`, `test_after_waits_for_its_dependency`, `test_a_rerun_recovers_a_dead_release`
  and `test_a_halted_dependency_blocks_a_chain` split into one test per independent case, so no one of them bounds the
  test step (change `0075-test-speed`, phase 3).
- The push-guard and origin-down tests split the same way — `test_no_worker_pushes`, `test_a_run_pushes_only_tagged_merges`,
  `test_a_rerun_pushes_what_a_release_left`, `test_a_local_release_is_pushed_when_origin_returns` and
  `test_a_run_goes_on_while_origin_is_down` — so the test step is bound by the cores (change `0075-test-speed`, phase 4).
- The split tests that run under 3.5 s serially drop `slow`, so `make check` runs them, and
  `test_the_scratch_stands_outside_the_worktree` seeds `_with_origin` alone, with no run (change `0075-test-speed`,
  converge fixes R2 and R3).

## [0.62.0] - 2026-11-05

Gate: local 2m6s · CI not read under mf-ship · 0.61.0: local 2m32s · CI not read under mf-ship

- The review metrics page draws a cost table per repo: each change's build, converge, integrate, release and rescue,
  with their dollars, turns, tokens and seconds, read from the run logs; D50 names the run logs (change
  `0076-context-cost`, phase 1).
- A Claude worker starts with `--strict-mcp-config`, so no MCP server starts, the operator's own included, and the
  run's probe fails when its `init` event lists one; D51 and the threat model record it, and accept that a Codex worker
  still starts the operator's `mcp_servers` (change `0076-context-cost`, phase 2).
- Converge's review, security and fix workers load `skills/mf-converge/references/worker.md` — the findings file
  contract, review's passes, the verify pass, the catch-up scope, the card and the rules for tests — not the whole
  converge skill, which keeps the conductor's steps and links each moved part (change `0076-context-cost`, phase 3).
- The metrics catalogue measures `converge-worker-reading-set`, the words a review worker reads, and the converge
  set counts the worker reference too (change `0076-context-cost`, phase 4).

## [0.61.0] - 2026-11-05

Gate: local 2m32s · CI not read under mf-ship · 0.60.0: local 2m32s · CI not read under mf-ship

- `mf-integrate` commits the merge, then gates it with `gate_run.py --tree <worktree>`, so diff-cover reads the
  branch's own lines; a red gate halts with the merge committed and `.red` naming its head, which `conduct.py` reads
  as halted only while it is `HEAD` (change `0071-ship-fixes`, phase 1).
- `integrate.py decisions` renumbers the citations in the branch's `[Unreleased]` entries and never recites
  `CHANGELOG.md`, so a colliding decision no longer halts on the changelog's own merge (change `0071-ship-fixes`,
  phase 2).
- `0.59.0`'s entry calls the cap policy D54; it is D56.
- A version blocked by a dependency comes back when that dependency's thread starts again, so a rejoin of the
  dependency alone brings its chain; a rejoin re-reads only an unplanned version's models, and a `merge_in` commit no
  longer marks a cut-only version started (change `0071-ship-fixes`, phase 3).
- The person's `docs(<id>): amend the change directory` commits answer a clean catch-up halt, a `verify: halt` and an
  `amend needed` halt, so the run takes the version back with no worker; a catch-up over merges and amends has its
  own count and passes by rule (change `0071-ship-fixes`, phase 4).
- The converge fixer never edits the change's `tasks.md` or `design.md`, and Step 7 runs `gate_check.py`; `conduct.py`
  diagnoses a converge `verify: halt` itself, with no rescue worker, and a rescue proposal names the command the run
  takes back. D45, D47 and D53 record it (change `0071-ship-fixes`, phase 5).

## [0.60.0] - 2026-11-05

Gate: local 2m32s · CI not read under mf-ship · 0.59.1: local 2m33s · CI not read under mf-ship

- `mf-plan`'s brief carries `At <sha>, <YYYY-MM-DD>.` below its bold line, rewritten at every write, so the cut knows the
  commit the facts were read at (change `0074-lighter-cut`, phase 1).

- `mf-cut-change` re-checks only the brief's moved facts — those whose cited paths
  `git diff --name-only <sha>..HEAD --no-renames` prints, a renamed file's old path included, or that cite none — read
  by up to four parallel read-only helpers, five minutes each (change `0074-lighter-cut`, phase 2).

- The cut's plan reviewer reads only the "after" of the searches `verify_check.py` ran, and Step 9 names `tasks.md` for
  the `Verify:` lines and quotes only the matches; D7 and D40 name the helpers (change `0074-lighter-cut`, phase 3).

- `verify_check.py` judges a `git grep`'s paths without exporting `HEAD`, and a `grep` over a tree holding a link out of
  it exits 2 naming the sub-task, where it crashed (change `0074-lighter-cut`, phase 4, closes `0066·R12`).

## [0.59.1] - 2026-11-05

Gate: local 2m33s · CI not read under mf-ship · 0.59.0: local 2m26s · CI not read under mf-ship

- `check_probe` reads `.arch` right after the mark check, never through a link, at most 64 bytes, and names a shell only
  when `.arch` reads as an architecture; otherwise it fails as unreadable (change `0072-paydown`, phase 1).

- `Run.remove_tree` keeps a released worktree, before git runs and again after its ignored-path listing, when the git
  config changed or holds a key that could name a program, or when a link sits at the cut's path (change
  `0072-paydown`, phase 2, converge fixes S1 and S2).

- The principles say `CI not read under mf-ship`, the threat model's pin gap names a run's end, and `mf-integrate`'s
  additive test, note-halt line, close-out and `next_version` docstring say what the script does (change
  `0072-paydown`, phase 3).

## [0.59.0] - 2026-11-05

Gate: local 2m26s · CI not read under mf-ship · 0.58.0: local 2m8s · CI not read under mf-ship

- `conduct.py` reads the open blocking cards and their sizes at a converge cap; when each is sized `one line`, `a
  test` or `one line and a test`, it spawns converge with `grant=yes` itself, never past a granted round, logs
  `grant — <id>: automatic · <ids>` and checks the round as a person's grant's, so a cap of small cards converges with no person (change `0070-cap-policy`, phase 1).
- A cap the run does not grant — a blocker sized `a design change`, no card read, a granted round's cap, in this run or
  an earlier one, or `[converge] auto_grant = false` — writes the version a last halt line, `re-plan: <ids>`, and `mf-rescue`'s diagnosis
  names `/mf-plan … from=`: a cap that recurs is the plan's. A person's grant still buys a round (change
  `0070-cap-policy`, phase 2).
- D54 records the cap policy and D47 names it; `mf-ship`'s halt table gains the `re-plan` row, and `mf-converge`'s
  granted round names the run's automatic grant (change `0070-cap-policy`, phase 3).

## [0.58.0] - 2026-11-05

Gate: local 2m8s · CI not read under mf-ship · 0.57.0: local 3m38s · CI not read under mf-ship

- `conduct.py run` starts `caffeinate -is -w <its pid>` at its start, so a sleeping Mac stops no worker; the `start`
  line ends `· awake: held` or `· awake: not held — caffeinate not on PATH`, fake workers start no hold and name
  none, and `mf-ship` Step 3 names the closed lid (change `0069-caffeinate`, phase 1).

## [0.57.0] - 2026-11-05

Gate: local 3m38s · CI not read under mf-ship · 0.56.0: local 2m41s · CI not read under mf-ship

- `make install-skills [TAG=<tag>|live]` runs `skills/mf-ship/scripts/pin.py`: it exports a release's `skills/` tree
  into the data folder with a `VERSION`, links every `mf-*` on both hosts there, holds a named tag or `live`, and leaves
  an install under a live run `pending`, so a run never reads skills moved under it (change `0068-pinned-release`,
  phase 1).
- `conduct.py run` marks itself live in `~/.mf-ship-origin/live/` first, and the last run to end moves the links to
  the pending or newer release; the `start` line names the release, and a run stops when the `mf-*` links point into
  more than one tree, so a release moves only at a quiet moment (change `0068-pinned-release`, phase 2).
- `mf_version` reads the `VERSION` at an installed release's root when the collector is outside MF's checkout, so a
  data file names the pinned release it ran on (change `0068-pinned-release`, phase 3).
- D55, *One pinned MF release per machine*, with the principle's exceptions, the threat model's gaps, README,
  `AGENTS.md` and `mf-ship`'s preconditions naming `make install-skills` as the pin (change `0068-pinned-release`,
  phase 4).

## [0.56.0] - 2026-11-05

Gate: local 2m41s · CI not read under mf-ship · 0.55.0: local 2m12s · CI not read under mf-ship

- `mf-build` writes `.minions/build/<id>.halt` on every halt — the sub-task, the stop, one line of evidence, the head —
  and `conduct.py`'s build check names its sub-task and stop in the halt line when it names `HEAD`, so a halt says
  where it stopped (change `0067-rescue`, phase 1).
- New station `mf-rescue`: it reads a halted version's halt, then fixes a plan halt with one amend commit to
  `tasks.md` and `design.md`'s prose, carrying a `Rescue:` trailer, or writes `.minions/rescue/<id>.md` for the
  person, so a simple plan halt needs no person (change `0067-rescue`, phase 2).
- `conduct.py` starts `mf-rescue` in a version's thread on a build check, converge or integrate halt, in the run it
  halts in, and never on a build stopped at a `**HUMAN` phase: an amend of `tasks.md` and `design.md` alone clears a
  build halt and the version goes on; anything else keeps it halted, and a converge or integrate halt answered on disk
  while its rescue runs, the person's own fix included, stays halted for the run, no rejoin request taking it back,
  and waits for a re-run; `conduct.py grant` refuses while that rescue runs. At most
  `RESCUES = 3` a version a run, one per sub-task; `[rescue]` in the models file, else `[build]`, and `skip = true`
  turns it off. The rejoin and grants folders are read and emptied through a directory descriptor, so a link swapped
  in deletes nothing (change `0067-rescue`, phase 3).
- `conduct.py report` prints `<id> · rescued <sub-task> · <sha>` and `<id> · diagnosed <file>` after a version's halts.
  D53 records the rescue, D47 makes it a halt's first step, the threat model names it in the accepted class, and
  `AGENTS.md`, `README.md` and `mf-ship`'s halt table name `mf-rescue` (change `0067-rescue`, phase 4).

## [0.55.0] - 2026-11-05

Gate: local 2m12s · CI not read under mf-ship · 0.54.0: local 1m49s · CI not read under mf-ship

- `skills/mf-cut-change/scripts/verify_check.py` runs each `grep` and `git grep` a `Verify:` names over HEAD's tree,
  or the revision a `git grep` names, as argv with no shell, and prints every match as `path:line`; a `$(…)`, shell
  variable, loop or `cd` a shell would read, not one quoted, an option outside the search's fixed list, a pager's
  among them, a path outside the repository, or an exact count beside more matches, exits 1, and a `git grep` git
  refuses exits 2, so a stray match or an unrunnable check shows at the cut (change `0066-plan-halts`, phase 1).
- Input-contract item `I19`: a `Verify:` is one plain command — no `$(…)`, shell variable, loop or `cd`, and a search
  with the script's options alone and no path outside the repository — and an exact count only when the count is the
  point, so a check runs under a worker's shell rules (change `0066-plan-halts`, phase 2).
- `gate_check.py --verify --change <id>` compares each `Verify:` in the working tree with the cut's, or its latest
  `docs(<id>): amend the change directory` commit's, with the decision ids an integrate merge renumbered, and halts on
  an edit, naming it and whether it is uncommitted; `--change` runs it after its gate check, as converge's and the
  release's preconditions say, and the build runs it before a phase's first check, a HUMAN phase's too, so a narrowed
  check never passes for the plan (change `0066-plan-halts`, phase 3).
- The cut reads the target's standards, `git grep`s what a task deletes, runs `verify_check.py` in place of the gate
  and has a fresh worker review the plan before its commit; `I3` reads the checks the cut runs, so a plan the code
  cannot satisfy halts at the cut, not in the build (change `0066-plan-halts`, phase 4).
- D7 names the search script and the plan review, and the cut runs no gate; D38 waits on a plan-review doubt left to
  the person; D40 counts the plan reviewer among the fresh workers; D46 names the cut among the standards' readers; the cut's self-check exception names its fresh
  review (change `0066-plan-halts`, phase 5).
- **plan review calibration** — the plan review, run as a fresh subagent on replayed cuts, caught the `0060` backtick
  needle and the isekai `0093` drawer premise; each doubt, at the cut it read (change `0066-plan-halts`, phase 6):
  - `0060-gate-planning` at `1e127bf`: 5.1's `'a ## Progress. box is unticked'` cannot match D5's text, a backtick
    before `##` (`tasks.md:48`, `design.md:94`) · 1.1's new halt text breaks existing assertions no task names
    (`tests/test_gate_check.py:86`, `:108`, `:225`, `:257`) · 2.1's gpunit `0017` task text is not in the repo
    (`design.md:109`) · 4.1's `approve-gate` from the primary finds no cut commit
    (`skills/mf-converge/scripts/gate_check.py:83-92`, `design.md:85`).
  - isekai `0093` fixture: 3.2's narrowed viewport cannot let one grid set the width over
    `min-width: max(50vw, 480px)` (`ui/src/app.css:510`) · below a 580px viewport the floor beats
    `max-width: calc(100vw - 100px)` (`ui/src/app.css:511`) · 3.2's `0091·R4` and `0091·R9` steps have no design
    and no `Verify:` (`tasks.md:9`, `design.md:7`).
  - `0061-conflict-resolve` at `b3974cb`: 1.1 renumbers Step 3 and leaves its references stale
    (`skills/mf-integrate/SKILL.md:75-77`, `:97`) · 1.2's `grep -c '## Resolved'` prints `2` if the template
    names it too (`skills/mf-integrate/SKILL.md:102-108`) · 2.1's search misses a phrase wrapped across lines
    (`skills/mf-integrate/SKILL.md:97-98`), and checks `:138` not at all · 2.1 leaves the new wording at `:69`
    to the worker · the one-line counts can break on a rewrap (`docs/decisions.md:432`,
    `skills/mf-integrate/SKILL.md:143`).

## [0.54.0] - 2026-11-05

Gate: local 1m49s · CI not read under mf-ship · 0.53.0: local 6m11s · CI not read under mf-ship

- The gate's tests run on every core with `pytest-xdist`, each test's home, global git config and XDG folders under
  its own `tmp_path`; the tests over 5 s carry `slow`, and `make check` runs the gate's fast steps without them, so a
  build runs it after each phase but the last, the gate after the last (change `0065-gate-hardening`, phase 1).
- uv is pinned by `required-version`; CI pins its actions by commit SHA and uv's version, reads with
  `contents: read`, times out at 20 minutes and fetches the whole history; `zizmor` lints `ci.yml` in the gate
  (change `0065-gate-hardening`, phase 2).
- Ruff checks bug patterns and security (`B`, `S`); `S603` and `S607` stay off with their reasons, `S101` in tests,
  and the loop-variable and `raise … from` hits are fixed; pytest rejects an unregistered marker
  (change `0065-gate-hardening`, phase 3).
- The gate runs the tests under `coverage`, its subprocesses included, and `diff-cover` fails it below 100% of the
  lines changed since `DIFF_BASE` — `main` here, `origin/main` in CI — so no changed line goes unrun
  (change `0065-gate-hardening`, phase 4).
- The gate scans the tree with Betterleaks, `.betterleaks.toml` allowlisting `.minions/` and each path `.gitignore`
  names, each with its reason, and no tracked file, so a gitignored `.env` or `.venv/` never turns it red, and adding
  a rule for a lone AWS key id; CI installs `betterleaks 1.9.0` by checksum; D52 makes a gate tool off PyPI operator
  tooling; the guardrail's four key shapes retire to the scan, which a planted key of each proves, a token per GitHub
  prefix and a lone AWS id among them (change `0065-gate-hardening`, phase 5).
- `conduct.py` scans each pushed branch's range from the offline base with `betterleaks git`, each two-parent merge
  commit by its remerge diff so a key only a merge adds is caught, in a scratch repo with no system config or
  attributes, honouring no allow comment and no ignore file in the conductor's folder, and halts on a hit — rule,
  file and commit named, the secret redacted, nothing pushed; an octopus merge, whose diff git does not show, and a
  scan that fails halt too, and `run` stops at its start without Betterleaks (change `0065-gate-hardening`, phase 6).
- A bootstrapped target's gate scans for secrets and gains `check`, its lines but the scan; its `.gitignore` gains
  `.env`, `.venv/` and `node_modules/`, and a `.betterleaks.toml` allowlists each path it names; the bootstrap checks
  `betterleaks version` first, and `CODING_STANDARDS.md.tmpl` carries the per-stack recipes, the any-stack rule and
  the `slow` rule (change `0065-gate-hardening`, phase 7).

## [0.53.0] - 2026-11-04

Gate: local 6m11s · CI not read under mf-ship · 0.52.0: local 6m10s · CI not read under mf-ship

- `skills/mf-converge/scripts/gate_run.py` runs `make gate` and records a green run in `.minions/gate/<tree>` by its
  tree and dry-run hash; a later call on the same settled tree and dry run reuses it, `--fresh` runs whatever stands,
  and a red run records nothing, so one tree is never gated twice; no record is written through a link a worker
  planted, so a gate run outside a sandbox overwrites no other file (change `0064-lighter-catch-up`, phase 1).
- `mf-build`, `mf-converge`, `mf-integrate` and `mf-release` gate through `gate_run.py`; the release takes its `Gate:`
  time from the run's or the record's line, and gates its folded tree with `--fresh`, so no record reaches a tag
  (change `0064-lighter-catch-up`, phase 2).
- `integrate.py replay <merge>` rebuilds a merge from its parents in a scratch worktree with the `changelog` and
  `decisions` rules alone, runs `delta`, and compares trees: equal exits 0, naming the paths; a requirement `delta`
  names, a path left unmerged or another tree exits 1, so a merge someone judged never passes as the rules'; a merge
  whose second parent the default branch does not hold exits 2, so a merge of another branch never passes either;
  `integrate.py`'s git runs no hook and fetches no missing object (change `0064-lighter-catch-up`, phase 3).
- `mf-converge`'s catch-up over merges only replays each one; when all replay, it writes both findings files clean
  with `## By rule`, logs `by rule`, and dispatches no worker, so a rule-settled `CHANGELOG.md` no longer costs a
  review round; `review_metrics.py` reads a by-rule file's `workers: 0` as a gap, so no model's median counts a
  zero its workers never wrote (change `0064-lighter-catch-up`, phase 4).
- The integrate merge commit names every path it settled — `integrate.py changelog` or `decisions`, the union, the
  person, `test fixed — <what it now asserts>` — and a test fix never removes or loosens an assertion; the station's
  *Why*, its diagram and `README.md` name the union it resolves (change `0064-lighter-catch-up`, phase 5).
- *The gate is run, never summarized* counts a recorded run of the exact tree and keeps the release's post-fold gate
  fresh; *Nothing reads as clean by being absent* gains clean by recomputation; D45 names `replay` and the body lines;
  `THREAT_MODEL.md` carries the forgeable gate record (change `0064-lighter-catch-up`, phase 6).

## [0.52.0] - 2026-11-04

Gate: local 6m10s · CI not read under mf-ship · 0.51.0: local 6m25s · CI not read under mf-ship

- A person's commit past a converge halt voids it — every `halt` line names its head, and a halt at the judged head
  that `HEAD` descends from is void: the stage is `converge`, a waiting grant goes unspent, and
  `mf-converge` opens a run marked `· amended` from round 1, so a fix no longer costs a grant; a resumed `· grant` run
  stays a granted round, and a `.done` that is no regular file reads as not closed (change `0063-rejoin`, phase 1).
- `conduct.py rejoin [<change-id>]` writes a request the live run polls: it takes back each requested version whose
  stage is no halt, newly cut ones included, reads its models and probes a new executor once, first, halting only
  the versions on it when the probe fails, and any failure taking a version halts that version alone; a version
  whose models file changed since the run read it stays out, and a request folder that is a link holds no request;
  `report` names each `rejoined` version and keeps a skipped request's line (change `0063-rejoin`, phase 2).
- `grant` names `/mf-ship` when it refuses, a waiting grant included; during a live run it records the grant with a
  rejoin request instead of refusing, and the run logs a `grant` event and the `start` line's standing grants
  (change `0063-rejoin`, phase 3).
- A started version whose base `main` passed changing its gate gets `main` merged in, conflicts in `CHANGELOG.md`
  and `docs/decisions.md` settled by `integrate.py`'s rules, so a sibling's release no longer halts it; any other
  conflict aborts the merge and halts, naming the paths and the merge to run, its branch quoted (change
  `0063-rejoin`, phase 4).
- `mf-ship` sends `conduct.py rejoin` when a run is live and names `rejoin` and `grant`'s refusals in its table; D47
  records the rejoin mailbox and the mid-run probe, and `THREAT_MODEL.md` lists `.minions/runs/rejoin/` as an entry
  point (change `0063-rejoin`, phase 5).

## [0.51.0] - 2026-11-04

Gate: local 6m25s · CI 0m42s (CI at d897227) · 0.50.0: local 4m40s · CI not read under mf-ship

- `conduct.py` keeps an offline base, `~/.mf-ship-origin/<digest>.pushed`, after every good read of `origin` and every
  default-branch push, and `conduct.py anchor` lets a person seed the first one from a checked tracking ref, written
  only on `--yes <sha>` after it prints the sha and subject, so a run has a base to judge against while `origin` is
  down (change `0062-offline-origin`, phase 1).
- A failed read of `origin` is a wait, not a halt: three tries at the start, then the run goes on judged against the
  offline base, or halts naming `conduct.py anchor` with none; remote calls pass `ssh -o ConnectTimeout=15 -o
  BatchMode=yes` when the operator set no ssh command, and `status` names a missing `origin/<default>` (change
  `0062-offline-origin`, phase 2).
- A release made while `origin` is down passes as released locally: its worktree goes, its dependents merge it from
  the local default branch, and each release and the run's close push what is pending, so an outage stops no version
  (change `0062-offline-origin`, phase 3).
- The record names every wait: the `start` line's `origin: unreachable — pushes wait`, a `push — waiting` event per
  failed read or push and per local release, the close's `· unpushed <names>`, and `report`'s `run · waited` lines, so
  the person sees what is local only (change `0062-offline-origin`, phase 4).
- `mf-ship`'s skill names `conduct.py anchor` and the no-offline-base halt, D47 and D51 record the waits and the
  offline base, and `THREAT_MODEL.md` names the ledger's window an outage holds open and the anchor's trust in the
  tracking ref (change `0062-offline-origin`, phase 5).

## [0.50.0] - 2026-11-03

Gate: local 4m40s · CI not read under mf-ship · 0.49.0: local 4m27s · CI not read under mf-ship

- `gate_check.py`'s halt lists every unquoted gate line in one run, with or without a planning task, states the rule
  and the cut commit, and names `/mf-ship approve-gate`, because the first halt named only a file and hid the second
  requirement (change `0060-gate-planning`, phase 1).
- Input-contract item `I18`: a cut task that names a gate makefile names `` `gate` `` and quotes its lines in a `diff`
  block, and the cut's Step 8 runs `gate_check.py --tasks` to refuse the bare form, because a task in prose passed the
  cut and halted converge after the whole build (change `0060-gate-planning`, phase 2).
- `gate_check.py` takes `--head <tree-ish>`, and `mf-build` checks a phase's staged tree before committing it, so a
  bad quote costs a phase, not the build (change `0060-gate-planning`, phase 3).
- `/mf-ship approve-gate <change-id> <hash>` records, on the person's yes, the hash a gate halt named in the home
  folder, where `gate_check.py` reads it and passes the exact diff, because each recovery rewrote every commit from the
  cut (change `0060-gate-planning`, phase 4).
- `mf-build`'s interrupted-pass row needs an unticked `## Progress` box, so a ticked dirty tree goes to the closing
  steps (`0055·R3`); `mf-release`'s `Next:` names `/mf-plan`, and the station diagrams say `plan`, not `grill`
  (change `0060-gate-planning`, phase 5).
- `gate_check.py`'s halt names the hash of what it read, and `approve-gate <change-id> --yes <hash>` records that hash
  and runs no make, because the unsandboxed conductor ran the `$(shell …)` a worker wrote and hashed `HEAD`, not a
  phase's staged tree; the hash covers each gate makefile's unified diff, so a line moved after the approval lapses it;
  with no plan, a dry run that only gains lines halts, naming them, where it passed as planned; and `mf-build` checks
  every phase's staged tree before its tick, so a halt leaves the box unticked (change `0060-gate-planning`, converge
  fixes R1, R2, R3, R4, R5 and S1).

## [0.49.0] - 2026-11-03

Gate: local 4m27s · CI not read under mf-ship · 0.48.0: local 5m05s · CI not read under mf-ship

- `mf-integrate` resolves a hunk both sides only add, fixes a merged test the union breaks, and names each resolved hunk
  in the merge commit and the note, because a person was needed only to stage the two additive hunks of `0057-run-fixes`'
  merge (change `0061-conflict-resolve`, phase 1).
- `mf-integrate`'s *Never* line and D45 allow a resolution named in the merge commit, and both name the cut-only
  branches `conduct.py` merges into: a dependent's, or one the default branch passed before its first worker, because
  v0.47.4 widened it (change `0061-conflict-resolve`, phase 2).

## [0.48.0] - 2026-11-03

Gate: local 5m05s · CI not read under mf-ship · 0.47.4: local 4m56s · CI not read under mf-ship

- Converge runs one depth, one fresh worker per role, and halts on a `tier=`; `references/high-tier.md` goes and the
  findings frontmatter records no tier, because the high tier found what the standard one found at many times the cost
  (change `0059-remove-high-tier`, phase 1).
- `conduct.py` passes no tier to converge and ignores a models file's `tier`, a granted round keeping its
  `and grant=yes`; the cut writes no `tier`, because converge has one depth (change `0059-remove-high-tier`, phase 2).
- `mf-review-metrics` draws a table per model and engine, reads no tier, and counts a file's `inconclusive` sections
  only when it holds `## Refuted`, because the tier no longer marks the review method's era (change
  `0059-remove-high-tier`, phase 3).
- D49 becomes one review method at one depth, rejecting the high tier on its calibration; D47, D50, `README.md` and
  `mf-release`'s close-out lose their tier text (change `0059-remove-high-tier`, phase 4).

## [0.47.4] - 2026-11-03

Gate: local 4m56s · CI not read under mf-ship · 0.47.3: local 4m38s · CI none

- `conduct.py`'s probe checks the worker shell's `uname -m` against the host's native architecture, and halts the run
  naming both, because a Codex shell ran as `x86_64` on an `arm64` Mac and the probe passed it (change
  `0057-run-fixes`, phase 1).
- At a run's start, `conduct.py` merges `main` into a cut-only version behind it, and halts one still building behind a
  `main` that changed its gate or rules, naming the files and the merge, and one whose merge is left open with no note,
  naming the commit, while a built one goes on to integrate, because versions cut before `main` moved built on the old
  gate (change `0057-run-fixes`, phase 2).
- `conduct.py` removes a released version's worktree at the path `Worktrees:` gives, logging the ignored paths it
  held, and logs `kept` for one elsewhere, one whose ignored paths cannot be listed, or one git refuses, because a
  sandboxed release cannot write the worktree's parent (change `0057-run-fixes`, phase 3).
- `mf-release` under `merge=yes` writes `CI not read under mf-ship` in its `Gate:` line and leaves its worktree to
  `conduct.py`, and `mf-ship` names the merge a gate-change halt needs, because the sandbox keeps `gh` from its
  config (change `0057-run-fixes`, phase 4).

## [0.47.3] - 2026-11-03

Gate: local 4m38s · CI none · 0.47.2: local 4m24s · CI none

- `mf-build` writes `.minions/build/<change-id>.done` once simplify and the metrics are done, and resumes at simplify
  when every box is ticked and no marker names `HEAD`, because a build that died in simplify read as built
  (change `0055-build-resume`, phase 1).
- `conduct.py` reads a version with every phase ticked, no converge run and no `.done` naming `HEAD` as stage
  `build`, closing steps left, so a run re-runs a build that died in simplify instead of converging it
  (change `0055-build-resume`, phase 2).
- `mf-ship`'s report says a build that died in its closing steps resumes at simplify on a re-run
  (change `0055-build-resume`, phase 3).
- The build check fails until a `.done` names `HEAD`, so a build that exits without one halts rather than starting again.
  `mf-build` restores a dirty tree only while its `.closing` mark names `HEAD`, saving it to a patch first, and halts
  otherwise, so a person's uncommitted edit stays in the tree or the patch (change `0055-build-resume`, converge fixes R1, R2 and S1).
- `mf-build` halts, restoring nothing, when a resume finds an earlier `.discarded.patch`, because a second save wrote
  over the only copy of the edit the first one kept (change `0055-build-resume`, converge fixes R4 and S3).

## [0.47.2] - 2026-11-03

Gate: local 4m24s · CI none · 0.47.1: local 4m29s · CI 0m42s (CI at d897227)

- No Claude worker's sandbox has `allowLocalBinding`, the Codex refusal and the `loopback` log event go, and an
  `AGENTS.md` that still declares `Ship loopback:` halts the run, naming the line, because no repo uses it and a
  worker could write it for every later run (change `0056-loopback-removal`, phase 1).
- The escape drill drops its loopback row, because the setting it proved is gone; its refused bind stays (change
  `0056-loopback-removal`, phase 2).
- D51, `THREAT_MODEL.md` and `mf-ship` Step 3 say no worker binds loopback, and name the Linux container as the way out
  for a gate that serves on it (change `0056-loopback-removal`, phase 3).

## [0.47.1] - 2026-11-03

Gate: local 4m29s · CI 0m42s (CI at d897227) · 0.47.0: local 3m53s · CI 0m42s (CI at d897227)

- Every `tests/test_conduct.py` test runs with a fake `ps` first on `PATH`, and a worker-group stand-in registers its
  name and start time, because a Claude worker's sandbox refuses the real `ps`, and each test that starts
  `conduct.py run` failed there (change `0058-sandboxed-gate`, phase 1).
- A real Claude worker ran `make gate` in its sandbox and it exited 0, recorded in the change's `evidence/gate.md`,
  so MF can ship itself with `/mf-ship` again (change `0058-sandboxed-gate`, phase 2).

## [0.47.0] - 2026-11-02

Gate: local 3m53s · CI 0m42s (CI at d897227) · 0.46.1: local 3m53s · CI 0m42s (CI at d897227)

- `- **Ship loopback:** yes` in `AGENTS.md` lets a repo's Claude workers bind loopback, and a Codex station there
  halts its version, because a gate that serves on `127.0.0.1` was red under every worker (change `0054-loopback`,
  phase 1).
- A loopback repo's run logs a `loopback` event per process of the operator's listening on loopback, from `lsof`, so
  the exposure each run carries is on record; a root daemon's listener goes unlogged (change `0054-loopback`, phase 2).
- Every worker starts with `VIRTUAL_ENV` unset, because the conductor's uv environment is not the worker's `.venv`,
  and uv warned on every run (change `0054-loopback`, phase 3).
- D51, `THREAT_MODEL.md` and `mf-ship` Step 3 state what `Ship loopback: yes` exposes, the threat model's *Out of
  scope* accepting the class by name, and D15 carries the accepted-class exception converge already holds (change
  `0054-loopback`, phase 4).
- The escape drill proves a Claude worker binds loopback in a `Ship loopback: yes` repo and is refused a bind in a repo
  without the line, and fails when Codex writes a trust entry, which it ignored before (change `0054-loopback`,
  phase 5).

## [0.46.1] - 2026-11-02

Gate: local 3m53s · CI 0m42s (CI at d897227) · 0.46.0: local 3m25s · CI 0m42s (CI at d897227)

- A Codex worker starts with its trees untrusted, so a `.codex/config.toml` a worker planted starts nothing: the drill showed
  its server running, and Codex trusting the tree on its first start (change `0053-sandbox-patch`, phase 1).
- A Claude worker whose sandbox cannot start does not run, and the probe's gate needs a write outside its reach refused,
  because a sandbox that fails open runs every command unsandboxed, unnoticed (change `0053-sandbox-patch`, phase 2).
- `conduct.py` pushes only a release a run took to its release, by a ledger in the home folder, judged against `origin`'s
  own head and pushing the sha it checked, because any worker could write a release's shape (change `0053-sandbox-patch`,
  phase 3).
- A run clears a `backlog.lock` older than ten minutes, and a converge halted on the lock resumes at Step 9, because a
  dead worker's lock cost a whole new round (change `0053-sandbox-patch`, phase 4).
- The run's start line says `permissions: sandbox`, a push waits 30 minutes, a changed git config names its file, a
  home folder that refuses the kept URLs is logged, and `mf-release` says `conduct.py` pushes under `merge=yes`: the
  `0052` cards whose triggers fire here (change `0053-sandbox-patch`, phase 5).
- `THREAT_MODEL.md`, D47 and D51 state the boundary a run holds, and a route in the threat model's accepted class is carded
  without blocking, anchors included, because the anchor rule had blocked on what the person accepted (change
  `0053-sandbox-patch`, phase 6).
- `tests/escape_drill.py` runs a run's probe on Claude and Codex, and both held on real workers, because the fake worker
  cannot hold a sandbox (change `0053-sandbox-patch`, phase 7).
- A release ledger head authorizes nothing once it lands on `origin`'s default branch, whether the run or a person pushes it,
  and cleanup only removes spent entries. The push check reads raw history in a clean scratch repo, so a moved branch,
  replace ref, graft or `shallow` file cannot keep a landed head authorized or make a forged release pass. This closes the
  hand-push and hand-finished landings that tag-based cleanup missed. The push takes the default branch from `origin`'s own
  `HEAD`, kept beside the URLs at a repo's first read, and halts when `origin`'s `HEAD` names another, because a worker writes
  the local `origin/HEAD` and could judge a landed head against an older branch (change `0053-sandbox-patch`, converge fixes
  R4, S3 and S4).

## [0.46.0] - 2026-11-02

Gate: local 3m25s · CI 0m42s (CI at d897227) · 0.45.0: local 3m00s · CI 0m42s (CI at d897227)

- A Claude worker runs in Claude Code's sandbox: writes to the repo and its worktrees, no credential reads, and a short domain
  list that `AGENTS.md`'s `Ship network:` extends. A Codex worker's network is off, because a worker's script should have
  nowhere to send anything (change `0052-security-hardening`, phase 1).
- No worker pushes: under `merge=yes` the release stops at its merge, and `conduct.py` pushes before it judges the release,
  because a sandboxed worker cannot (change `0052-security-hardening`, phase 2).
- A run reads its models and `AGENTS.md`'s `Ship` lines once, because a worker can write both. A person's commit during a run
  halts its version before integrate, and the LFS remedy needs every held key to be LFS's (change `0052-security-hardening`,
  phase 3).
- D51 records the boundary: an OS sandbox for every worker, and `conduct.py` holds the push. D17, D47, `THREAT_MODEL.md` and
  `mf-ship` now say so, because the allowlist alone was never a containment (change `0052-security-hardening`, phase 4).
- `tests/escape_drill.py` proves the boundary on real workers and subagents, on Claude and Codex, and the resume drill passes
  under the sandbox; the cards re-judged against it stay open (change `0052-security-hardening`, phase 5).
- A Claude worker's `Read` tool is denied the credential paths, its scripts lose the token variables, more plain-text stores are
  on the list, and the npm registry leaves the default domains, because `denyRead` binds Bash alone and the registry takes
  writes. A repo that needs it names it in `Ship network:` (change `0052-security-hardening`, phase 6).
- A Claude worker loads user settings alone, so a hook or a server a worker planted in the project starts nothing outside the
  sandbox. A repo's `.claude/` no longer reaches a worker (change `0052-security-hardening`, phase 6).
- `conduct.py`'s remote calls run from a scratch repo that reads no repo's config, and a run pushes to the URLs it read before its
  first worker, halting on a changed config, because it now pushes with workers alive (change `0052-security-hardening`, phase 6).
- A run keeps `origin`'s URLs in the home folder before its first worker, and a repointed `origin` halts every remote call,
  `status`, `check`, `report` and any re-run among them, until a person repoints it or removes the file, because a URL carries
  what a worker put in it, and a repo's config outlasts the run (change `0052-security-hardening`, phase 6).
- `status`, `check`, `report`, `stop` and `grant` halt when git names a repo outside their folder that no run kept, because a
  worker's `commondir` or swapped `.git` would dodge the kept URLs; a linked worktree therefore needs a repo's first run. A release
  worker's held key now halts a run naming the key, in a repo with an `origin` (change `0052-security-hardening`, phase 6).
- `status`, `check` and `report` make no remote call for a repo no run kept, wherever they run, so a first read is a run's alone,
  because a repo a worker puts inside a linked worktree passes the folder test. Until a repo's first run, `status` names no
  unpushed tag, and `check` and `report` read a tag as not on `origin` (change `0052-security-hardening`, phase 6).
- `status` prints `run · unread` for a repo no run kept with a merged version tag, and a run keeps `origin`'s URLs even with no
  version, because a tag alone would otherwise read as nothing to ship and stay local (change `0052-security-hardening`, phase 6).
- `conduct.py`'s local git fetches no missing object, because a promisor remote a worker plants would carry its URL past every
  refusal (change `0052-security-hardening`, phase 6).
- The LFS remedy needs each held key to hold LFS's own value, so a planted program earns the plain halt, and a denied `Read` now
  reaches the report (change `0052-security-hardening`, phase 6).

## [0.45.0] - 2026-11-01

Gate: local 3m00s · CI 0m42s (CI at d897227) · 0.44.0: local 2m46s · CI 0m42s (CI at d897227)

- The drift cards are paid: `THREAT_MODEL.md` lists its open gaps, `_clear` kills only an executor's group and stops on a
  refused kill, `_pushed` compares the ref beside the id, and `_points_back` ties a path to its entry's branch. `0044·R12`
  closes here: the archive is frozen (change `0051-reliability-paydown`, phase 1).
- A run pushes only merges of tagged releases, and a `.held` mark or a preamble flag stops a resumed release. No hook runs in
  a worker, `core.hookspath` is allowed, and `mf-ship.localorigin` goes (change `0051-reliability-paydown`, phase 2).
- `/mf-ship stop` ends a live run, and `/mf-ship grant <change-id>` gives a capped version one more round. A run stops at its
  start on a skill with no link, and converge dispatches in the foreground (change `0051-reliability-paydown`, phase 3).
- The fake worker moves to `tests/fake_worker.py`, so a worker no longer imports pytest, and a dead integrate has its recovery
  test (change `0051-reliability-paydown`, phase 4).
- A drill kills a real worker and a real conductor in a scratch repo, and a re-run finishes both. The shell rules now reach
  every subagent a worker starts, which the drill's first run lacked (change `0051-reliability-paydown`, phase 5).
- The claim holds the conductor's start time, so `/mf-ship stop` kills only that process, never a reused number, 0 or -1. A
  claimed group that names no executor stops the run rather than being left to race it. A run halts on a release merge that
  lost its tree and on a person's version-shaped tag, a hand `/mf-release` passes a flag, an LFS repo still halts because a run
  cannot upload, and `THREAT_MODEL.md` keeps `0049·S5`'s hostile route and `0049·R15`'s LFS route open (change
  `0051-reliability-paydown`, converge fixes R1, R2, R3, R4, R5, R6, R7, S1, S2 and S3).
- A start time reads the same in any zone or locale, a running process `ps` cannot read exits 2 rather than reading stale, and
  a run clears a stale claim before it detaches, so its stop reaches `/mf-ship`. `/mf-ship stop` closes the log when a group
  stays, an LFS key's halt sends the repo to a hand release, and a hand `/mf-release` names a flag beside its ask (change
  `0051-reliability-paydown`, converge fixes R7, R15, R16, R17, R18, R19 and S7).

## [0.44.0] - 2026-11-01

Gate: local 2m46s · CI 0m42s (CI at d897227) · 0.43.0: local 2m06s · CI 0m42s (CI at d897227)

- `.minions/models/<change-id>.toml` names a station's `executor`, absent meaning the run's. An unknown executor, or
  `codex` with a `claude-*` model, halts that version before its first worker, and each executor gets its own probe
  (change `0050-codex-review`, phase 1).
- A worker's reach is the primary and the open worktrees, on Claude and Codex, never the directory holding them. A
  listed worktree whose `.git` file does not point back to an entry is ignored, by `conduct.py` and `integrate.py`, and the
  primary and common directory are taken once, before the first worker, so a redirected `.git` or `commondir` widens nothing.
  `integrate.py` loads once, before the first worker, and a change to the local git config or `info/attributes` halts a
  dependent's merge (change `0050-codex-review`, phase 2).
- D47, `mf-ship` and `mf-cut-change` name the station's `executor` and the worker's reach (change `0050-codex-review`,
  phase 3).
- `conduct.py` starts Codex with a writable `uv` cache, system tools first on `PATH` and login shells off, which the first
  calibration stopped on. A converge on Codex met the calibration's bar, and a Claude build, Codex converge and Claude
  release ran to `done` (change `0050-codex-review`, phase 4).

## [0.43.0] - 2026-11-01

Gate: local 2m06s · CI 0m42s (CI at d897227) · 0.42.0: local 1m38s · CI 0m29s (CI at 0abfe5a)

- A non-zero worker exit halts its version, naming a usage limit and its reset time, and the converge check needs `done`:
  a dead worker's clean findings prove nothing. An unfinished run is stage `converge`, and `mf-converge` continues it from
  its latest event (change `0049-ship-resume`, phase 1).
- A no-note open merge is stage `integrate`, `tasks.md` is read from `HEAD`, and a release worker that died re-enters at
  its merge when the base has not moved. Under `merge=yes`, `mf-release` restores its own half-done fold (change
  `0049-ship-resume`, phase 2).
- A run pushes what a release left, and `status` reports it. The claim holds the conductor's pid and worker groups, so a
  killed conductor clears itself. D47 says what needs the person (change `0049-ship-resume`, phase 3).
- A release that died between its commit and its tag tags and merges on a re-run; a tip no dead worker left stays
  `released`. A resumed verify round gets Step 7's inputs. A hand release never restores a tree. A group is killed only
  while its leader keeps its recorded start time, and the conductor makes no remote call while the repo's git config holds
  a key that runs a command (change `0049-ship-resume`, converge fixes R1, R2, R3, R4, R5, S1, S2 and S3).
- The conductor's refusal lists the local git config keys that name no program, so `hook.*` and any key git adds later
  halt, and a dependent's merge is refused the same way; its push passes `--no-verify`. `origin` at a local path or
  `file://` URL halts unless the global `mf-ship.localorigin` names it. A `released` halt names the person's way out
  (change `0049-ship-resume`, converge fixes R12, S3 and S6).

## [0.42.0] - 2026-10-31

Gate: local 1m38s · CI 0m29s (CI at 0abfe5a) · 0.41.0: local 0m49s · CI 0m29s (CI at ee008f7)

- The cut takes `after=<id>[,<id>]` and ends on `Next: /mf-ship, in the primary.` in a repo with worktrees. `I17` holds a
  dependency to the build's tree, and `I9` and `I10` count what an `after:` change's delta and design add (change
  `0048-merge-queue`, phase 1).
- `mf-integrate` takes a `change-id`; run bare, it picks the lowest-id ready version, so a halted version blocks no other.
  A dependent's merge ends on `Next: /mf-ship, in the primary.`, and `I17` replaces `mf-release`'s check for an open lower
  id (change `0048-merge-queue`, phase 2).
- `conduct.py` runs one thread per version and one lock around integrate, catch-up and release, so the first ready is the
  first merged. A dependent waits for its `after:`, gets the default branch merged in behind the delta check, and is
  `blocked` when it halts, with no probe when nothing can start; `held` goes. An `after:` edited past the cut blocks or
  halts its version alone, and the conductor's git runs no hook (change `0048-merge-queue`, phase 3).
- `mf-plan`'s *parallel with* warns and proposes no order, and D20, D44, D45 and D47 say versions merge as they are
  ready (change `0048-merge-queue`, phase 4).

## [0.41.0] - 2026-10-31

Gate: local 0m49s · CI 0m29s (CI at ee008f7) · 0.40.0: local 0m44s · CI 0m26s (CI at 6883d41)

- `skills/mf-release/scripts/next_tag.py` computes the next tag from a bump, so a tag is never an agent's arithmetic. A
  proposal with no `version:` reads `unreleased` in `metrics.py`, above every release, so a draft page compares with
  the highest tracked one (change `0047-version-at-merge`, phase 1).
- `conduct.py` and `integrate.py` find versions by branches named by a change id, and `conduct.py` reads a released
  tag from the branch tip, so no number exists before the release. `status` prints `<change-id> · <stage>` (change
  `0047-version-at-merge`, phase 2).
- The skills follow: the cut takes `bump=minor|patch`, the branch is the change id, and `mf-release` computes the tag
  and writes `version:` into the proposal it archives. `plan:` in a findings file is the change id, and `mf-ship` says
  a crash stops the run, paying `0046·R3` (change `0047-version-at-merge`, phase 3).
- D19, D20 and D44, `openspec/config.yaml` and the `README.md` tree say a version takes its number at its release
  (change `0047-version-at-merge`, phase 4).

## [0.40.0] - 2026-10-31

Gate: local 0m44s · CI 0m26s (CI at 6883d41) · 0.39.0: local 0m40s · CI 0m28s (CI at 351eeb7)

- `conduct.py`: a halt stops its version, not the run; cut order holds at the merge, and a failed probe or a crash in
  any version's thread stops the run. Each halt is logged when it happens, a run with a halt closes on `halted · held · released`, and `report`
  prints every halt and marks a held version. The deny glob behind the first such halt was fixed in `23fdf6d`
  (change `0046-ship-halts`, phase 1).
- `mf-converge`: a catch-up over merges only has its own count, one judge round and at most one fix round, so an
  integrate merge cannot run a converged version out of rounds. D47 and *Every edit opens a round* say so (change
  `0046-ship-halts`, phase 2).

## [0.39.0] - 2026-10-31

Gate: local 0m40s · CI 0m28s (CI at 351eeb7) · 0.38.0: local 0m47s · CI 0m23s (CI at 23fdf6d)

- `skills/mf-review-metrics/scripts/review_metrics.py` reads the repos a config names into a record per change,
  across every era of the findings files: an unreadable field is a gap, never a zero.
- It writes one page, through `mf-build`'s `chart`: a section per repo, a tier × model table and each field's gaps, so
  review tiers are compared on data.
- `mf-review-metrics` ships as an operator skill, with its `README.md` row; the principle *The repo reaches nothing
  outside itself* gains its exception, and D50 records it.
- The live run read the operator's named repos, and showed free text reading as a category: only `mf-converge`'s list and a bracketed
  word count now, and anything else is left out of the categories.

## [0.38.0] - 2026-10-31

Gate: local 0m47s · CI 0m23s (CI at 23fdf6d) · 0.37.0: local 0m49s · CI 0m23s (CI at 07cc44c)

- `skills/mf-simplify/SKILL.md` is MF's own simplify: fixed angles, closed edit kinds, MF's documents as oracles and
  the gate after each angle (change `0044-simplify`, phase 1).

- The build's Step 3 runs `mf-simplify` and reports its executor, choosing no engine; the generic simplify reference
  goes, and the cut and the release take the new wording (change `0044-simplify`, phase 2).

- D11 says every station runs MF's own method, and D13 names `mf-simplify`; `AGENTS.md` and the READMEs follow
  (change `0044-simplify`, phase 3).

- A calibration on a seeded fixture applies every simplifiable piece and leaves every trap (change
  `0044-simplify`, phase 4).

## [0.37.0] - 2026-10-30

Gate: local 0m49s · CI 0m23s (CI at 07cc44c) · 0.36.0: local 0m39s · CI 0m27s (CI at 2c138d2)

- `generic-review.md` and `generic-security.md` become MF's method: the packet, the checklists, the finding bar,
  `inconclusive` and `## Refuted`; `high-tier.md` describes the high tier's workers (change `0042-review-method`,
  phase 1).

- Converge takes `tier=standard|high` and drops native `/code-review` and `/security-review`; the findings
  frontmatter and the card gain the tier's record; the cut suggests the tier, `mf-ship` passes it and the release
  reports it (change `0042-review-method`, phase 2).

- D11 and D40 name one method on every host, D47 the cut's tier and D49 the two depths; `mf-ship`, `mf-bootstrap`
  and the READMEs stop naming native review (change `0042-review-method`, phase 3).

- A calibration on seeded and clean fixtures catches all five seeded defects at both tiers and blocks neither clean
  fixture (change `0042-review-method`, phase 4).

## [0.36.0] - 2026-10-30

Gate: local 0m39s · CI 0m27s (CI at 2c138d2) · 0.35.0: local 0m44s · CI 0m19s (CI at c8136be)

- The cut, build and converge read the architecture decisions and the threat model, named in `AGENTS.md` or found by
  name; the build halts on a phase that breaks a decision in force unless a task amends it, and generic security
  reads the threat model first (change `0041-review-inputs`, phase 1).

- `mf-bootstrap` writes `THREAT_MODEL.md` and an empty `docs/decisions.md`, links both from the `AGENTS.md` template
  and halts on either, or `ARCHITECTURE.md`, already there; D48 records where the documents live and D18 names the
  two files (change `0041-review-inputs`, phase 2).

- MF writes its own `THREAT_MODEL.md`, named in `AGENTS.md` for the cut, build and converge and counted in converge's
  reading set (change `0041-review-inputs`, phase 3).

- A scratch bootstrap through `conduct.py agent` writes and links both files in a fresh directory and halts on a
  present `THREAT_MODEL.md` (change `0041-review-inputs`, phase 4).

## [0.35.0] - 2026-10-30

Gate: local 0m44s · CI 0m19s (CI at c8136be) · 0.34.0: local 0m25s · CI 0m22s (CI at f60847b)

- `skills/mf-ship/scripts/conduct.py` reads each open version's stage and each station's check from disk, and runs
  one agent process per station under an allowlist, denials logged; `tests/test_conduct.py` drives it with a fake
  agent (change `0040-mf-ship`, phase 1).

- `mf-release` takes `merge=yes` from `mf-ship` in place of its ask, halts on a hand-edit flag before the merge, and
  names the worktree removed, kept or refused (`0038·N1`); the cut writes `.minions/models/<change-id>.toml`;
  integrate's red gate leaves `.minions/integrate/<change-id>.red`. D17 and D41 say so (change `0040-mf-ship`,
  phase 2).

- `mf-ship` starts `conduct.py` detached from the primary and reports its runs; D3 and the docs name it, and D47
  records it (change `0040-mf-ship`, phase 3).

- A worker's shell reaches the run directory and every worktree: `conduct.py` passes `--add-dir <tree>` and allows
  `rm`, refused outside the tree. A run log takes `-2`, `-3`, … when its name is taken, and `report` reads the newest
  (change `0040-mf-ship`, phase 1, reopened).

- Starting `mf-ship` chooses converge's generic review and security engines, so an unattended run needs no remote;
  `conduct.py`'s converge prompt, D47 and the station say so (change `0040-mf-ship`, phase 1, reopened).

- `conduct.py`'s converge check fails on a status-log halt, and its integrate check names an open merge's note or
  `.red`; an open merge with a note or `.red` halts until `/mf-integrate` commits it, and one staged with neither
  reads as a resumed `integrate` stage (change `0040-mf-ship`, phase 1, reopened).

- The probe shipped: a bootstrapped repo with two cut versions went through `mf-ship` unattended to tags `v0.1.0`
  and `v0.2.0` on `main`, integrated once, its run log complete; `evidence/probe_run.md` records each check
  (change `0040-mf-ship`, phase 4).

## [0.34.0] - 2026-10-29

Gate: local 0m25s · CI 0m22s (CI at f60847b) · 0.33.1: local 0m26s · CI 0m23s (CI at 193a550)

- `mf-build` and `mf-converge` read a root `CODING_STANDARDS.md`, `CODE_STANDARDS.md` or `CONTRIBUTING.md` that
  `AGENTS.md` does not name; a contradiction between them halts the build or is a `drift` card. `C1` now forbids
  an explanatory comment, `C2` names the exceptions, and a project rule naming a `C` rule replaces it (change
  `0039-repository-standards`, phase 1).

- `mf-bootstrap` writes `CODING_STANDARDS.md` and `CONTRIBUTING.md` from small language-neutral templates, its
  `AGENTS.md` names both mandatory context, and it halts on an existing standards file; D46 records where a repo's
  own rules live (change `0039-repository-standards`, phase 2).

- MF adopts `CODING_STANDARDS.md` and `CONTRIBUTING.md`, and its `AGENTS.md` names both in place of the prose-rules
  and cut bullets; the reading-set and broken-references metrics count and check them (change
  `0039-repository-standards`, phase 3).

- A scratch bootstrap from this branch wrote and linked both standards files on a green gate, and halted on an
  existing `CODE_STANDARDS.md` with nothing written (change `0039-repository-standards`, phase 4).

## [0.33.1] - 2026-10-28

Gate: local 0m26s · CI 0m23s (CI at 193a550) · 0.33.0: local 0m26s · CI 0m17s (CI at 6e5dcc5)

- The release's one ask names a version's worktree and its ignored paths, and on yes removes the worktree with
  plain `git worktree remove`: a built worktree always holds `.venv/`, so it was never removed (change
  `0038-worktree-cleanup`, phase 1).

- README's container tree and runbook name the primary `<repo>/`, after the repository; the 0034 proposal and the
  `[0.31.2]` entry claim only what the gate check reads, per 0034's D7 (change `0038-worktree-cleanup`,
  phase 2).

## [0.33.0] - 2026-10-28

Gate: local 0m26s · CI 0m17s (CI at 6e5dcc5) · 0.32.0: local 0m22s · CI 0m19s (CI at aa85c14)

- `skills/mf-integrate/scripts/integrate.py` holds the merge-in's exact rules: the lowest-id open version and if it
  is ready, the branch's `[Unreleased]` entries kept above the default branch's releases, a colliding decision
  renumbered with its citations, and the delta checked against the default branch (change
  `0037-serial-integration`, phase 1).

- `mf-integrate` merges the default branch into the lowest-id open version's worktree, applies the script's rules,
  hands a semantic conflict to the person with the merge open, gates and commits; converge's catch-up round judges
  the merge by its remerge-diff, and the release's moved-base halts name the station (change
  `0037-serial-integration`, phase 2).

- D45 records the integrate station, and `docs/decisions.md` keeps an id *in force* fixed; `AGENTS.md` and
  `README.md` name `mf-integrate`, and README's move into a container gains the temporary name, the `.venv`
  rebuild and `SKILLS_DIR` (change `0037-serial-integration`, phase 3).

## [0.32.0] - 2026-10-28

Gate: local 0m22s · CI 0m19s (CI at aa85c14) · 0.31.3: local 0m21s · CI 0m17s (CI at ee2e751)

- Build metrics drafts use the shared run directory; release halts while an earlier cut remains open and retains
  worktrees containing ignored local files (change `0036-parallel-workspaces`, converge fixes R1, R2 and S1).

- `metrics.py`'s default page, `gate_check.py`'s exports and `backlog.py`'s backlog resolve `.minions/` beside the
  primary checkout's git directory: every worktree shares one run directory (change `0036-parallel-workspaces`,
  phase 1).

- `mf-cut-change` reserves an id and a version against every unmerged version branch and the tags, and makes the
  version's worktree when `AGENTS.md` declares `Worktrees:`, running a declared `Workspace setup:` there: the
  primary stays on the default branch (change `0036-parallel-workspaces`, phase 2).

- Every station defines the run directory, `.minions/` beside the primary checkout; converge and the release write
  the backlog under `.minions/backlog.lock`; the release merges in the primary and removes the version's worktree;
  `mf-plan` checks which versions can run side by side (change `0036-parallel-workspaces`, phase 3).

- D44 records versions side by side in worktrees; D16, D18 and D20 name the shared run directory, the
  `Worktrees:` keys and ids reserved against open branches. `AGENTS.md` declares MF's workspaces, and `README.md`
  gives the move into a container (change `0036-parallel-workspaces`, phase 4).

## [0.31.3] - 2026-10-28

Gate: local 0m21s · CI 0m17s (CI at ee2e751) · 0.31.2: local 0m21s · CI 0m15s (CI at 8d7383e)

- `mf-release` precondition 9 halts on a moved base before the fold, the commit and the tag, naming the merge-in;
  Step 5.1's halt, past the tag, names the person's recovery (change `0035-release-moved-base`, phase 1).

- `mf-build`, `mf-converge`, `mf-cut-change` and `mf-release` name the default branch as `mf-plan` does: one branch,
  found one way, in every station (change `0035-release-moved-base`, phase 2).

## [0.31.2] - 2026-10-28

Gate: local 0m21s · CI 0m15s (CI at 8d7383e) · 0.31.1: local 0m3s · CI 0m13s (CI at 577dba5)

- `skills/mf-converge/scripts/gate_check.py` reads both sides' gate from fresh `git archive` exports and halts on
  an unplanned change to a gate makefile, or a planned one that drops a command or adds a gate makefile line its
  task does not quote: a file make reads at parse time stays out of its reach (change `0034-gate-recipe-hardening`,
  phase 1).

- `mf-converge` precondition 6 and `mf-release` precondition 8 run the gate check and halt on its verdict, and
  *Never weaken the gate to pass* names it: one rule in both stations (change `0034-gate-recipe-hardening`,
  phase 2).

- The gate check takes gate makefiles from make's `Reading makefile` trace as well as `MAKEFILE_LIST`, halts on
  an unplanned dry-run change, on an export missing an `export-ignore` path, and on a planned `-` after a rule's
  `;` or from a variable, `.ONESHELL` or a `SHELL` assignment: the routes converge round 1 found (change
  `0034-gate-recipe-hardening`, converge).

- The gate check halts on a gate makefile line a planned change removes unquoted, such as a `pipefail` `SHELL`
  no dry run prints. It claims only what it reads: exit 0 prints `gate: no unplanned change`, and both stations
  title the precondition *The gate changes only as the cut planned* (change `0034-gate-recipe-hardening`, phase 3).

## [0.31.1] - 2026-10-28

Gate: local 0m3s · CI 0m13s (CI at 577dba5) · 0.31.0: local 0m3s · CI 0m14s (CI at cb52d5b)

- `mf-release` names one `<tag>` — `vX.Y` → `vX.Y.0`, `vX.Y.Z` as itself — so a patch ships as itself; D19 gains
  the patch line, and `AGENTS.md` states what a patch may hold (change `0033-release-patches`, phase 1).

- A test is retired only by a decision in force at the base, in `I16`, `T5`, the coverage-trace pass, D39, the
  principle and the bootstrap's `AGENTS.md` template: a branch cannot certify its own test's removal (change
  `0033-release-patches`, phase 2).

- The metrics collector treats a `script` starting with `-` as a broken catalogue, since `uv` reads it as an
  option, and an absolute `script` too, even inside the tree; it scrubs a home or root path unless a name
  character touches it (change `0033-release-patches`, phase 3).

- `mf-plan` names how it finds the default branch, as the bootstrap does, and `README.md`'s smoke-record link
  points at the archived 0027 design (change `0033-release-patches`, phase 4).

## [0.31.0] - 2026-10-28

Gate: local 0m3s · CI 0m14s (CI at cb52d5b) · 0.30.1: local 0m4s · CI 0m13s (CI at d7a18b8)

- Add the plan station, `skills/mf-plan/SKILL.md`: it grills a version in rounds, reads the target only at its
  default branch, and writes the brief after every round. Its structure is held by `tests/test_skills.py`
  (change `0032-mf-plan`, phase 1).

- `mf-cut-change` halts on a brief whose title declares `light`, naming `mf-plan` with `depth=hard`, and its
  diagram starts at `mf-plan` (change `0032-mf-plan`, phase 2).

- Record the station: D5 now plans with `mf-plan`, the boundary principle lists the operator's brief and the
  metrics script's git reads as its exceptions (closing `0030·R3`), and the docs name `mf-plan` (change
  `0032-mf-plan`, phase 3).

## [0.30.1] - 2026-10-27

Gate: local 0m4s · CI 0m13s (CI at d7a18b8) · 0.30.0: local 0m5s · CI 0m11s (CI at 8c88e90)

- Record v0.30.0's metrics, `metrics/changes/0030-change-impact.json`, measured on the `v0.30.0` tree (change
  `0031-metrics-baseline`, phase 1). It is the previous release the next page compares with.

## [0.30.0] - 2026-10-27

Gate: local 0m5s · CI 0m11s (CI at 8c88e90) · 0.29.0: local 0m1s · CI 0m11s (CI at a926ca1)

- Record the design as D43, let D2 allow a bundled script and D18 name `metrics/` as optional, and name the new
  paths in `AGENTS.md`, `README.md` and `docs/README.md` (change `0030-change-impact`, phase 4). The draft and
  page for this change were collected on MF itself.

- Collect the metrics at the stations: the build drafts them after simplify and names the page, and the release
  commits `metrics/changes/<change-id>.json` (change `0030-change-impact`, phase 3). No catalogue, no metrics.

- Adopt metrics in MF itself: `metrics/catalogue.toml` declares reading load, rule ids, tests, gate time, prose
  clarity, conformance and open backlog cards, measured by scripts under `scripts/metrics/` (change
  `0030-change-impact`, phase 2).

- Add the bundled metrics collector, `skills/mf-build/scripts/metrics.py`: it runs a repo's declared metric scripts
  into one data file and renders a page of what moved since the previous release (change `0030-change-impact`,
  phase 1). Standard library only, run with `uv run --script`.

## [0.29.0] - 2026-10-26

Gate: local 0m1s · CI 0m11s (CI at a926ca1) · 0.28.0: local 0m1s · CI 0m18s (CI at 0979957)

- Run the fresh-reader check on Codex and Claude Code: all 72 verdicts are `match` (change `0029-terse-skills`,
  phase 8). Release precondition 4 now names where the skip line goes, after one reader missed it.

- Measure every reading set after the rewrite and build the fresh-reader prompts (change `0029-terse-skills`,
  phase 7). Each set is shorter than at v0.28.0; the before and after are in the phase's commit.

- Rewrite `AGENTS.md` shorter and tighten the principles and decisions: a rule another page already states is
  pointed to, not copied (change `0029-terse-skills`, phase 6). Every principle and decision heading is kept.

- Tighten `mf-bootstrap`: the never-overwrite and no-remote rules are stated once, in its *Never* list (change
  `0029-terse-skills`, phase 5).

- Rewrite `mf-release` shorter: the converge-ran-or-skipped cases and the fold operations as tables, the release
  as a flow (change `0029-terse-skills`, phase 4). Precondition 8 is kept word for word.

- Rewrite `mf-cut-change` shorter: what waits for the human's OK is one table, and each of verification
  ownership, dependency approval and commit timing is stated once (change `0029-terse-skills`, phase 3).

- Rewrite `mf-build` and its generic simplify reference action-first: the start-of-run cases and the executors
  as tables, the ritual as a flow (change `0029-terse-skills`, phase 2). The id tables, the HUMAN checklist and
  every halt are kept.

- Rewrite `mf-converge` and its generic review and security references action-first: each rule once, the review
  passes and severities as tables, the status as a state flow (change `0029-terse-skills`, phase 1). Behaviour,
  headings, events, the card and precondition 6 are kept; `rule_map.md` records where each rule went.

## [0.28.0] - 2026-10-25

Gate: local 0m1s · CI 0m18s (CI at 0979957) · 0.27.0: local 0m1s · CI none

- Delete D24–D35 and `docs/autonomous.md`, and every live reference to them (change `0028-prose-guards-retire`,
  phase 3). A line not built is no longer mandatory reading; its ids stay a gap.

- Retire the phrase scans from `tests/test_skills.py`, retired by D42; the structural checks stay (change
  `0028-prose-guards-retire`, phase 2). The principles name the skill step that holds each rule, and the sdd
  spec's Purpose says what a scan proves.

- Add D42, skill prose is held by review, not by phrase scans; `I16`, `T5` and the coverage-trace pass accept a
  test retired by a named decision, and `W3` covers claims of fact about code (change `0028-prose-guards-retire`,
  phase 1). A retirement now has somewhere to map.

## [0.27.0] - 2026-10-22

Gate: local 0m1s · CI none · 0.26.0: local 0m0s · CI 0m12s (CI at d5162e4)

- Prove the generic Codex roles with a live fixture and fresh verification; record native dispatch preservation
  and the retirement inventory (change `0027-migrate-to-agents`, phase 3). Preserve failed-attempt evidence.

- Route passes by executor: preserve Claude Code engines and bundle generic roles with fresh-worker dispatch
  (change `0027-migrate-to-agents`, phase 2). Guard resource integrity; keep model suggestions portable.

- Use `AGENTS.md` for target context and bootstrap templates; install skills into the shared directory by default
  (change `0027-migrate-to-agents`, phase 1). Preserve the gate and installer safeguards.

## [0.26.0] - 2026-10-19

Gate: local 0m0s · CI 0m12s (CI at d5162e4) · 0.25.0: none

### Changed

- **The build places each test by its cost** (change `0026-test-cost`, phase 1). `mf-build` owns `T1`…`T6` — lowest
  layer, extend before adding, engines only where they differ — and the cut and converge carry them, held by a
  scan over all three skills, so a target's suite stops growing a browser test per acceptance.
- **Consolidation per the design's table is not weakening** (change `0026-test-cost`, phase 2). `I16` and `A8` put
  each deleted or merged test in `design.md`'s `## Tests` table; the build follows the table, and the fix station
  never deletes or merges a test. The principle *Never weaken the gate to pass* names it.
- **Review judges test cost and traced coverage** (change `0026-test-cost`, phase 3). Every round, review cards a
  costly new test as a `nit` for pickup and traces each removed test's proofs against the `## Tests` table; the
  conductor halts on a Summary that does not say both passes ran.
- **The release records the gate's time** (change `0026-test-cost`, phase 4). `mf-release` times precondition 1's
  gate and writes one `Gate:` line — local, CI's longest last green run by `gh`, and the previous release's — so the
  clock is seen at every release. The principle, D17 and `CLAUDE.md` name the read-only CI read.
- **D39 records the rules for tests, and a new repo starts under them** (change `0026-test-cost`, phase 5). The
  bootstrap's `CLAUDE.md` template gains `## Tests`, and its guardrail names the `## Tests` table.

## [0.25.0] - 2026-10-17

### Changed

- **Every station closes in a few sentences, then `Next:`** (change `0025-improvements`, phase 1). Each `mf-*`
  report step carries one close-out line, held by a scan, so a finished run reads in seconds and names what comes
  next. The bootstrap's `.gitignore` append starts on a new line.
- **The cut commits without waiting** (change `0025-improvements`, phase 2). `mf-cut-change` shows the change and
  commits; only a dependency or an unmet self-check item waits for an OK, and starting `/mf-build` approves the
  `Verify:` commands. D38 records it; D7 and the principle's accepted exception match.
- **The release merges and pushes on a yes** (change `0025-improvements`, phase 3). `mf-release` asks once, then
  merges `--no-ff` and pushes the default branch and the tag; it halts when the default branch moved, and never
  forces. D17 and `README.md` match; D8's title names this repo's gate.
- **A HUMAN phase hands over a checklist of commands** (change `0025-improvements`, phase 4). `I14` asks for exact
  commands with real values, and `mf-build` halts on an unworked HUMAN phase with a copy-run-tick checklist of
  `sh` blocks ending `Next: /mf-build`.

## [0.24.0] - 2026-10-06

### Added

- **`mf-bootstrap`, a skill that sets up a new repo** (change `0024-bootstrap`, phase 1). It writes the gate,
  `openspec/`, `CLAUDE.md`, `CHANGELOG.md`, `README.md` and `.gitignore` from templates, runs the gate and commits
  once, so the first `mf-cut-change` finds nothing to write by hand. Scratch runs proved it on an empty directory
  and a GitHub-style repo.
- **A layout scan for the bootstrap templates** (change `0024-bootstrap`, phase 2). `tests/test_skills.py` fails
  when a D18 entry has no template, `.gitignore` drops `.minions/`, or the gate template stops validating the
  specs, so the templates cannot drift from D18 unnoticed.

### Changed

- **The decisions and the front door name the bootstrap** (change `0024-bootstrap`, phase 3). D2 and D18: the
  stations install nothing, and `mf-bootstrap` writes once. D8: a target's gate may run the OpenSpec CLI. D21: the
  bootstrap commit carries no `Change:` trailer. `README.md` and `CLAUDE.md` list the new skill.

## [0.23.0] - 2026-10-03

### Added

- **A guardrail scan for home paths and keys** (change `0023-backlog-paydown`, phase 6). `tests/test_guardrails.py`
  fails on a home path or a key shape in any tracked file. The principles name what now holds each closed gap, and
  D14 and D16 change: a card is a finding of the check loop.

### Changed

- **The cut reads its source as evidence** (change `0023-backlog-paydown`, phase 1). `mf-cut-change` writes
  `.openspec.yaml` itself, and shows `## Dependencies` word for word.
- **The build approves a dependency only as the cut committed it** (change `0023-backlog-paydown`, phase 2).
  `mf-build` reads `## Dependencies` at the cut commit, searches a person's evidence before staging it, reads what
  it reads as evidence, and halts on a contract breach found mid-build.
- **Converge halts on a gate recipe no task names** (change `0023-backlog-paydown`, phase 3). `mf-converge` never
  deletes a findings file or the diff patch, handles a fix that committed nothing, and states that
  `/security-review` reviews the branch, not the range.
- **The release reads the diff patch as a converge that ran** (change `0023-backlog-paydown`, phase 4). A lone
  patch halts, as a lone findings file does; the release also halts on a gate recipe no task names, and
  `tests/test_skills.py` scans both halts and the never-delete rule.
- **The cut runs no check; the gate check compares dry runs** (change `0023-backlog-paydown`, phase 7).
  `mf-cut-change` reads every `Verify:` and runs none. Converge and the release halt when `make -n gate` differs
  from the base's and no task at the cut names the recipe; the fix station never deletes a findings file.

### Fixed

- **`make uninstall-skills` removes the links into this checkout** (change `0023-backlog-paydown`, phase 5). It
  loops over the skills directory, so a link to a deleted skill goes too, and a link into another checkout stays.

## [0.22.0] - 2026-10-03

### Removed

- **The spec binding** (change `0022-runner-retires`, phase 1). `make gate` no longer runs `specs check`, and the
  tests carry no `spec` markers: review judges whether a test proves a scenario (D36).
- **The absence tests** (change `0022-runner-retires`, phase 2). `tests/test_conventions.py` is deleted: no test
  scans for retired names, and a retirement is checked once by its own change (D37).
- **The runner's mentions** (change `0022-runner-retires`, phase 3). `CLAUDE.md`, both READMEs, the `Makefile`,
  `.gitignore`, `openspec/config.yaml` and the `mf-build` and `mf-cut-change` examples stop naming the runner.
  `mf-cut-change` now names the anchored harms in its converge suggestion.
- **The deterministic runner** (change `0022-runner-retires`, phase 4). `orchestrator/`, `prompts/`, their tests
  and pages, `.env.example` and `pydantic` are deleted. **BREAKING:** `python -m orchestrator` no longer exists.

## [0.21.0] - 2026-10-02

### Added

- **The model suggestion** (change `0021-model-suggestion`, phase 1). After its commit, `mf-cut-change` suggests in
  chat a model and an effort for the build, the check loop and the release, so the human need not pick from memory.

## [0.20.0] - 2026-10-02

### Added

- **The principles page** (change `0020-architecture-and-decisions`, phase 1). `docs/principles.md` states the
  rules every station follows, each with why and what holds it; `tests/test_principles.py` fails when it names a
  test that does not exist.
- **The decisions page** (change `0020-architecture-and-decisions`, phase 2). `docs/decisions.md` holds `D1`…`D35`,
  the choices in force, each with its reason, so the record lives in the repository.
- **The autonomous design** (change `0020-architecture-and-decisions`, phase 3). `docs/autonomous.md` holds the
  autonomous line's components, layout, version life and open questions, marked designed, not built.

### Changed

- **The front door leads with the skills** (change `0020-architecture-and-decisions`, phase 4). `README.md`,
  `CLAUDE.md`, `docs/README.md` and `openspec/config.yaml` describe the `mf-*` skills and point at the new pages;
  the runner is named deprecated, and no doc points at a record outside the repository.
- **`A7` in `mf-cut-change`** (change `0020-architecture-and-decisions`, phase 5). When a repo has
  `docs/decisions.md`, a change that adds or overturns a decision in force names that page in a task, so the page
  does not go stale.

### Removed

- **`docs/sdd.md`** (change `0020-architecture-and-decisions`, phase 6). Its rules live in the principles and
  decisions pages, and the skills state their own rules instead of a deviation from it.

## [0.19.0] - 2026-10-01

### Changed

- **Build, converge and release infer the one active change** (change `0019-inferred-change-id`, phase 1). With no
  `change-id`, each takes the one tracked change under `openspec/changes/`, checks it against the branch the cut
  made, and echoes it; none, several or a branch mismatch halts. The operator no longer types the id after a cut.

## [0.18.0] - 2026-09-27

### Added

- **Converge keeps a status log** (change `0018-converge-status-log`, phase 1). The conductor writes one line per
  event to `.minions/findings/<change-id>_status_log.md`, newest on top, and ends every run on `halt` or `done`,
  so a person can see where a running loop is and a dead run shows.

## [0.17.0] - 2026-09-27

### Changed

- **No unreviewed commit ships** (change `0017-converge-audit-fixes`, phase 1). `mf-release` halts unless `HEAD`
  equals the `head:` of both findings files, and `mf-converge` gains a catch-up round that judges the late commits,
  counted against the cap.

- **Anchored harms block, drift gets its own tier, repeats escalate** (change `0017-converge-audit-fixes`, phase 2).
  Review grades `blocking | drift | nit` and pickup takes every `drift` card. Data loss, spend, exposure and silent
  wrong output always block. A backlog repeat goes up one level, and its fix clears the old card.

- **Review searches for stale claims; a fix proves red before green** (change `0017-converge-audit-fixes`, phase
  3). Review greps the tree for what the diff renamed or recounted and cards each false mention as `drift`. A fix
  sized `a test` pastes its failing run, and the verify pass reopens the card without it.

## [0.16.0] - 2026-09-27

### Changed

- **Converge keeps deferred work in one repository backlog** (change `0016-backlog-in-repo`, phase 1). Once clean,
  it fixes this run's `one line` and `a test` cards in one more round, then writes the rest to
  `.minions/backlog.md` under the change's heading, so small fixes land while their context is fresh.
- **The release no longer blocks on deferred work** (change `0016-backlog-in-repo`, phase 2). The backlog always
  holds open cards, so `mf-release` drops that precondition. A paydown change lists the card ids it closes under
  `backlog:`, written by `mf-cut-change`, and its release deletes those cards.

### Removed

- **BREAKING — `skills/mf-backlog-export/` is deleted** (change `0016-backlog-in-repo`, phase 3). Nothing reads
  the file it emptied now. `mf-converge` alone carries the card, and a scan fails if a shipped file names the
  export again. Remove its symlink from your personal skills directory by hand.

## [0.15.0] - 2026-09-25

### Changed

- **The runner runs `make gate`** (change `0015-runner-make-gate`, phase 1), like the skills and CI. It checks
  `make -n gate` first and raises an error naming the `Makefile` when there is no gate to run. It no longer reads
  `.minions/minions.toml`, so the repository keeps one list of gate commands.
- **`.minions/minions.toml` is deleted and its name retired** (change `0015-runner-make-gate`, phase 2). Nothing
  under `.minions/` is tracked now. A scan in `tests/test_conventions.py` fails if a shipped file names it again.

## [0.14.0] - 2026-09-25

### Changed

- **Every finding is a card** (change `0014-backlog-cards`, phase 1): a plain title, then labelled fields. The
  stations write cards, `mf-converge` carries deferred ones verbatim and `mf-backlog-export` keeps them whole, so
  the exported backlog is readable. A scan test holds both skills' card fields equal.

## [0.13.0] - 2026-09-25

### Changed

- **`mf-build` owns the prose rules, `P1`…`P13`** (change `0013-how-the-builder-writes`, phase 1). They apply to
  the docs and CHANGELOG entries it writes; `mf-cut-change` carries the same ids, and a scan test holds them
  equal. A count in prose becomes the names of the things it counts (`P12`).
- **`mf-build` gets the truth rules `W1`…`W6` and the comment rules `C1`…`C12`** (change
  `0013-how-the-builder-writes`, phase 2). Claims are checked against code bodies, and a retirement lists every
  hit in its commit body. Comments say why, carry no history, and cite rather than copy a long reason.
- **`mf-cut-change` gets the planning rules `A4`…`A6`** (change `0013-how-the-builder-writes`, phase 3). The
  irreversible act is a change's last phase, unbuilt work names a trigger rather than a version, and a minor
  version delivers one feature while a patch delivers none.

## [0.12.0] - 2026-09-25

### Changed

- **`mf-release` accepts a skipped converge** (change `0012-converge-optional`, phase 1). With neither findings
  file present it releases and states `converge: skipped — no findings files` in the report and the release
  commit; if either exists, both must be clean. The missing-file rule stays in `mf-converge` and `docs/sdd.md`'s
  loop, and a scan test holds it.

## [0.11.0] - 2026-09-24

### Changed

- **`mf-release` drops its separate spec-binding step** (change `0011-cut-and-gate`, phase 1). The full gate
  before the commit already runs a repo's binding check, so Step 3 now archives and stages, and Step 4 commits
  once. After staging, nothing may be left unstaged — the commit holds exactly the gated tree (`R8`, `R16`).
- **The skills run `make gate`** (change `0011-cut-and-gate`, phase 2). `mf-build`, `mf-converge` and
  `mf-release` stop reading `.minions/minions.toml`, print `make -n gate` first, and halt on a missing or empty
  `gate` target. The `Makefile` recipe is now the one list: CI runs it, and the docs name it instead of copying
  it. The toml stays for the parked runner, marked deprecated. **BREAKING** for a target repo with no root
  `gate` target. `tests/test_skills.py` holds the rule.
- **`mf-build` gets its input contract** (change `0011-cut-and-gate`, phase 3). A new `## Input contract`
  lists `I1`…`I15`, what a change must meet; Step 1 checks `I1`, `I4`, `I13`, `I14` first. The build now halts
  before a HUMAN phase, halts on a failed HALT CHECK, ticks `N.M` boxes, adds a dependency `design.md` approved,
  and writes short CHANGELOG entries.

### Added

- **`skills/mf-cut-change/SKILL.md`, the cut station** (change `0011-cut-and-gate`, phase 4). It cuts a change
  from a settled grilling in eleven steps — branch, write with the OpenSpec CLI, self-check against `I1`…`I15`,
  show the human, commit on their OK — so `mf-build` gets a change it can run. `CLAUDE.md` loses its cut section.

## [0.10.0] - 2026-08-31

### Added

- **`skills/mf-build/SKILL.md` — the phase-by-phase builder** (change `0010-execution-line-skills`, phase 1). The first of the four execution-line skills, transcribed from the build hand-off that drove `v0.9` rather than invented. It takes the change id as an **explicit, required parameter** and halts without it — never `max()` over the change directory numbers, because the id keys both the phase state read and the `Change:` trailer written, so a wrong id builds one change and files it under another's name (`design.md` — D12). Its ritual is one phase per pass, in `## Progress` order and never batched: do the phase's tasks test-first, **run each sub-task's stated verification rather than summarize it** — a verification described is a claim about the check, only the command that exited is the check — run the full gate read from `.minions/minions.toml`'s `gate` array (halting and naming the file if it is absent or empty, never inferring one), append the `CHANGELOG.md` entry, tick the box, and land **one commit for that phase** staged by name with the `Change: <change-id>` trailer contiguous with `Co-Authored-By:`. It closes with a `/simplify` pass that fixes in place, re-gates (red is a halt) and commits its edits separately — a **declared deviation** from `docs/sdd.md`'s three-read-only-station *Check*, safe because simplify runs first and the review station that fans out afterwards reads a diff including its edits, so no station verifies its own work (`design.md` — D6). Five stop-conditions are enumerated as halts with nothing past them: an unmakeable acceptance, `design.md` contradicting the code, an ambiguity with two readings, a dependency that would need adding, and a gate that only goes green by weakening. The skill ships **unattested** by design — it is the one station with no prior recorded run, and a doc-only version cannot give it one (`design.md` — D13).

- **`skills/mf-converge/SKILL.md` — the conductor that judges nothing itself** (change `0010-execution-line-skills`, phase 2). The largest of the four and the one carrying the loop's invariants. It takes the change id as a required parameter — a wrong id makes the loop read a *different* change's verdicts and converge on them anyway — and reads the gate from `.minions/minions.toml`'s `gate` array, halting and naming the file when it is absent or empty, because an inferred gate is the one wrong guess that is invisible. **Five preconditions, each a halt:** tree clean · every `## Progress` box ticked (an unticked box means the build halted, and a verdict about a change that does not exist yet is worse than none) · derived range non-empty · the gate config present · **the gate green before round 1**, the check usually skipped and the one that stops a red gate being attributed to a station's findings instead of to the build. The freeze derives `base` via `git merge-base` against the default branch, writes `.minions/findings/<change-id>_diff.patch`, prints base · head · commit count · files changed, and **halts if `base` equals `HEAD`** — every station returns clean over nothing. The fan-out is **two** fresh read-only subagents in parallel, review and security, simplify having already run in `mf-build`; each scopes its engine to the range, falls back to the patch **only** if that scope came back empty or wrong, and states in its Summary which it did — the patch is fallback material, not the channel, since a patch-only review strips the file context the engine's own blame and history passes depend on (`design.md` — D7). Three engine overrides are absolute: never `--fix`, never `--comment`, never `ultra`. The nine-key findings frontmatter, the two severity vocabularies, `open → fixed → verified` with **only the checker promoting**, and the append-only `## Resolution log` are stated as the contract they are. Two fail-closed rules are the conductor's own reads, from disk and never from a station's report: **a missing findings file is not clean**, and **an empty review is not clean** — a station resolving zero files writes `changes-requested` with a scope-resolution finding, and the conductor compares each reported count against the counts it printed at the freeze (`design.md` — D9). **Corrected in the review round-1 fix pass (R1/R2):** the freeze whose counts that comparison uses is now stated to be the one *this round* is judging, and carrying the non-blocking findings became a conductor step run on every round rather than a side effect of the fix station — see *Fixed* below. The fix pass is a station *inside* the loop rather than a fourth skill — a build∥fix seam prevents nothing, since both produce and neither judges (`design.md` — D5) — and it touches **no** frontmatter counter and never writes `verdict: clean`, then the patch is re-frozen to the **scoped** range `<previous head>..<new head>` so the verify pass judges the fix and not the branch again. The cap is **three rounds**, and on exhaustion it halts with every findings file exactly as it stands and the still-open blockers named by id: a loop that cannot converge in three rounds is a plan problem, and the halt *is* the finding (`design.md` — D11).

- **`skills/mf-backlog-export/SKILL.md` — the human-invoked bridge out of the repository** (change `0010-execution-line-skills`, phase 3). The only skill that touches anything outside the repository, and the only one that **commits nothing**. Both of its paths are **explicit parameters with no default** — the repository-side `.minions/<version>_backlog.md` and the file the surviving items are written into — and it resolves nothing, searches for nothing, expands no shorthand and reads no path out of configuration: either path missing or unresolvable is a halt naming which one (`design.md` — D15). The direction is one-way and is why the station is separate from `mf-release`: the backlog outside the repository reaches the repository, never the reverse, so no session that commits and tags ever loads an external path and clears its own precondition. Every item is classified into exactly one of **moot** (subject deleted or superseded, closed with *what removed it*, re-checked against `HEAD` rather than remembered) · **next release** (with the version and why it belongs there) · **future / unversioned** (surviving with no version commitment and the reason it is unscheduled) — no item silently dropped, and **no version commitment invented** to make an item look handled. Surviving items are **carried whole** — id · severity · source role · `path:line` · the defect · the suggested fix — because the findings file is gitignored run output and will be gone, so a summary that drops the `path:line` is how a carried item quietly becomes a dropped one; an item already recorded on the other side is **linked, never restated**, since two copies drift and neither reader can tell which is current. The repository-side file is then **emptied of every list line** — removed, not ticked, because a ticked item still blocks the release — and never deleted: its header stays, and an empty file is a *pass*. The list is replaced by a prose record of where each item went, and closed by two run-and-pasted greps plus two absolute guardrails: never write a path from outside the repository into a tracked file, and commit nothing.

- **`skills/mf-release/SKILL.md` — verify, fold, archive, tag, stop** (change `0010-execution-line-skills`, phase 4). The strongest prohibition in the set: it verifies and finalizes, then **stops** — never merging, never pushing, never editing feature code and never lowering a bar to ship. The change id is a required parameter and the version is the change's own `proposal.md` frontmatter, never invented; the gate is read from `.minions/minions.toml`, while the two constants many repositories legitimately lack — a version file and a spec-binding command — degrade to a **stated skip rather than a halt** (`design.md` — D2). **Seven preconditions, each a halt naming what is missing and who owns it:** the gate green **re-run in this session** rather than inherited from converge's report · review clean with every blocking finding `verified`, not merely `fixed` · security clean with every `critical`/`high` verified · **a missing findings file is not clean, and simplify declared out *by name*** — it runs inside `mf-build` and produces no findings file by design, so naming the exclusion is what keeps the fail-closed rule from eroding into *a missing file is fine* (`design.md` — D6) · no list line left in the deferred-work file whatever its checkbox state, a missing file passing · the version line aligned · the tree clean with the spec binding green **before** the fold. The fold itself is stated operation by operation — `ADDED` appends, `MODIFIED` **replaces the whole requirement matched by title, byte for byte** (a partially-applied MODIFIED leaves a requirement that is neither what was there nor what the change decided), `REMOVED` deletes — with capability preamble prose preserved verbatim and **flagged for a hand-edit** where the change invalidated it, and a change declaring no delta folding nothing but **still archiving**. Verify-after-fold precedes the archive, a red post-fold check means *do not archive, halt*, and **fold, verification and archive land in one commit**, because the binding check ignores the archive and splitting them leaves a commit whose gate is red by construction. The version-line cut renames the changelog heading, seeds a fresh empty `## [Unreleased]` and **forbids writing new changelog prose at release** — the entries were written by the phases that earned them — before one release commit and a **local** annotated tag. It closes by running the gate over the folded, archived, changelog-cut tree (the fold and the archive moved files the gate reads, so Step 1's green says nothing about it) and printing a hand-off that names **merge and push as the human's**, squash caveat included. **Corrected in the review round-1 fix pass (R3/R5):** that gate ran *after* the release commit and the tag, and the two findings paths the preconditions hinge on were never written down — see *Fixed* below.

- **An installation path that is a command, not a claim — `make install-skills` / `make uninstall-skills`** (change `0010-execution-line-skills`, phase 5). Two new `Makefile` targets, with their `.PHONY` entries, symlink each `skills/mf-*` directory into the operator's personal skills directory; the `gate` target is not touched. A **symlink, not a copy**, because an edit in this tree is then live in the next session with no re-install, which is what a skill under iteration needs — packaging the repository as a plugin marketplace was rejected for exactly the opposite property (`design.md` — D3). `uninstall-skills` removes **only symlinks**, so a real directory of the same name in the operator's tree is never touched, and the comment records the ordering constraint `v0.8` established by hitting it: if these skills are ever deleted, the symlink targets go **before** the directory they point at. Both were run: `install-skills` created four live symlinks each resolving to a present `SKILL.md`, and `uninstall-skills` removed exactly those four while leaving an unrelated entry beside them untouched and stranding zero broken links. **Corrected in the review round-1 fix pass (R4):** that run measured the clean-install case only, and the recipe could report success over an `ln` that failed or nested — see *Fixed* below. The **portability check** over all four skills returns zero hits — no absolute path, no `~/` expansion, no path outside the repository the skill is invoked in — and the grep was proved to bite before being trusted, flagging both needle forms in a planted copy while passing legitimate repository-relative paths and slash-command names (`design.md` — D15). The installer is where the destination directory is named; a skill never names it.

### Changed

- **`README.md` catches up and gains the skills section** (change `0010-execution-line-skills`, phase 5). A new *The execution-line skills* section names all four skills as links to the files themselves, plus the two install commands — a map, not a summary, since each skill is the authority on what it does. The `## Status` section, which still said **v0.7.0 is the current release and the v0.8 line is in progress** two releases later, now says v0.9.0 and v0.10, and names the human-invoked line beside the automated one.

- **`CLAUDE.md` declares the two lines** (change `0010-execution-line-skills`, phase 6). One paragraph, additive: `orchestrator/` + `prompts/` implement the **automated** line, `skills/mf-*` is the **human-invoked** line and the one this repository's releases are actually cut with today. The duplication is stated as **declared, not resolved** — one review axis now has two rubrics, `prompts/reviewer.md` and the adopted community review engine — with the reason it is not collapsed: doing so would mean rewriting the role prompts to dispatch skills a headless read-only role may not be able to run, which is unprovable in a doc-only change and would therefore be invention (`design.md` — D1). The **Layout** section gains `skills/` — four `mf-*` directories, one `SKILL.md` each, tracked here, installed by symlink, and inside the retired-vocabulary scan because a shipped skill is a role prompt. `git diff CLAUDE.md` is **12 insertions and 0 deletions** across two hunks, neither of which touches the gate command list, the engineering conventions, *How a change is cut here* or the guardrails.

- **The retired-vocabulary scan widens from nine roots to ten — `skills/` is scanned again** (change `0010-execution-line-skills`, phase 7). `"skills"` re-enters `_SCANNED` in `tests/test_conventions.py`, third in the tuple after `prompts/`, and the verbatim ten-entry tuple is asserted in **both** scan tests so narrowing it stays a visible edit. It **was** a scanned root under `v0.7` and left the tuple in `v0.8` only because that version deleted the directory; re-creating it without re-adding it would have re-opened a gap already closed once, and a shipped skill is a role prompt — the surface retired vocabulary hides in (`design.md` — D14). Both reintroduction tests now plant every needle in **all ten** roots, including `skills/mf-build/SKILL.md`, and assert the full ten-entry hit list, so no root is asserted that a needle cannot bite in. Proved rather than assumed: with `"skills"` temporarily removed from the tuple, four of the six tests fail — both scan tests and both reintroduction tests — and restoring it returns all six to green. The four shipped skills are clean under the widened scan, all **fourteen** retired needles at zero hits across `skills/`, and the delta changes no scenario key, so no marker moves and `specs check --strict` stays green.

### Fixed

- **A round that converged immediately carried its deferred work nowhere** (change `0010-execution-line-skills`, review round 1 — R1). The only instruction in the whole set that writes `.minions/<version>_backlog.md` lived inside `mf-converge`'s Step 6, the fix station — and Step 5 routes a both-clean round straight to the report, skipping Step 6 entirely. So the **normal** round-1 outcome, two clean verdicts with a handful of nits, dispatched no fix station, carried no finding anywhere, and then reported "the nits carried into `.minions/<version>_backlog.md`, by id" for a file that was never created. `mf-release`'s deferred-work precondition passes on a **missing** file — nothing was deferred — so the release shipped with every station reporting success while the findings themselves existed only under the gitignored `.minions/findings/`, which `mf-backlog-export` states outright will be gone. Carrying the non-blocking findings is now a **conductor step in Step 5, run on every round whatever the verdicts**, stating the line shape (id · severity · source role · repository-relative `path:line` · the defect · the suggested fix) and the write-once rule; the fix station's bullet is inverted to say it does **not** carry them, so exactly one writer owns the file and a second cannot duplicate ids into it.

- **The fail-closed scope check halted every verify round of a loop that was working** (change `0010-execution-line-skills`, review round 1 — R2). Step 5 told the conductor to compare each station's reported file and commit counts against **Step 2's** — the whole branch — while Step 6 deliberately re-freezes the patch to the scoped range `<previous head>..<new head>` and Step 7 sends round-2 verdicts back through the Step 5 rules. A round-2 station correctly reporting one file over a one-file fix range therefore read as *reviewed materially less than the range*, i.e. a scope failure, and a loop one step from converging halted — identically at rounds 2 and 3, until the cap fired. The baseline is now the freeze **this round** is judging (Step 2's in round 1, Step 6's re-freeze after it), Step 2 says its numbers are round 1's, and Step 6 gained the instruction to **print the re-frozen range's `base` · `head` · commit count · files-changed count** exactly as Step 2 does — so every round has its own numbers on the record before any station speaks.

- **`mf-release`'s central preconditions named no findings path** (change `0010-execution-line-skills`, review round 1 — R3). Preconditions 2, 3 and 4 all hinge on locating exactly two files and make a missing one a halt, while the string `.minions/findings/` appeared nowhere in the skill — which names the change id as *"the id keys the findings paths"* and then never writes the paths down. A fresh session had three ways out, all bad: guess a shape that does not exist and **halt a fully converged release** on a false *missing findings file*; glob `.minions/findings/*` and pick up the **previous** change's `_review.md`, whose `verdict: clean` describes different work — the exact failure the required-parameter rule exists to prevent; or ask the human, which the never-ask doctrine forbids. Step 1 now states both paths literally, preconditions 2 and 3 cite them in place, and globbing the directory is named as prohibited with its reason.

- **`make install-skills` reported success over a failed or nested install** (change `0010-execution-line-skills`, review round 1 — R4, security round 1 — S1/S2). Two defects on one loop. The recipe was `;`-joined, so the target's exit status was its trailing `echo`: with the destination unwritable, `ln` printed *Permission denied*, the next line still printed `linked …`, and **`make` exited 0** telling the operator four skills were installed when zero were. And `ln -sfn` does not overwrite a destination that is a **real directory** — `-f` will not unlink one — so a hand-written skill already at that name silently received the link *inside* it, one level deep where no harness looks, and `uninstall-skills`' `[ -L ]` guard then saw the real directory, skipped it, and left the stray link permanently beyond the tooling that made it; on a **regular file** at the same path the same `-f` deleted the operator's file with no message (S2). The loop is now `&&`-joined so a failed `ln` fails the target and suppresses its own success line, and a destination that exists and is **not** a symlink is **refused by name** on stderr with a non-zero exit rather than overwritten — a dangling symlink is still replaced, since that is an install being repaired. The destination directory moved into one `SKILLS_DIR ?= $(HOME)/.claude/skills` variable — still the one place that directory is named, and now overridable, which is what let all six cases be **run rather than reasoned about**: clean install, re-install, uninstall, pre-existing real directory, pre-existing regular file (both refused, both left byte-for-byte intact) and an unwritable destination (`make` exits non-zero, no `linked` line). `basename "$$d"` is quoted in both loops, and `uninstall-skills` is `&&`-joined for the same reason the install is.

- **The released tree was tagged before the gate that judges it** (change `0010-execution-line-skills`, review round 1 — R5). `mf-release` argued correctly that "the green gate from Step 1 says nothing about the tree you just created" — and then committed and tagged that tree in Step 4 before running the gate over it in Step 5, whose entire remedy is *report it and stop; do not repair it by weakening anything*. A fold that leaves `pytest` red while the binding check at Step 3.1 stays green (they are different commands in the six-command array) therefore produced a release commit and an annotated tag over a red tree — and precondition 6, *the tag `<version>.0` does not already exist*, made every retry a guaranteed halt, from a state the skill has no permission to leave: it may not edit feature code, and no step in it mentions `git tag -d` or a reset. The full gate now runs as **Step 4.3, after the changelog cut and before the commit and the tag**, on the exact working tree the release commit will hold; red is a halt with nothing committed and nothing tagged, so the change stays re-runnable and precondition 6 stays reachable. Step 5 becomes the report, quoting the Step 4.3 exit code and stating that a green gate observed *after* the tag is not the authorization; *Never* gains the rule outright — never commit or tag a tree whose full gate has not gone green in this session, on that tree.

- **The change's own `tasks.md` still specified three defects the round-1 fix had removed** (change `0010-execution-line-skills`, review round 2 — R12). `mf-release` archives `openspec/changes/<change-id>/` **whole** as the change's permanent record, and nothing gates `tasks.md` — not `specs check --strict`, not a test, and not `mf-converge` precondition 2, which only checks that the `## Progress` boxes are ticked. So three **ticked** acceptance lines survived the round-1 fix asserting, as accepted work, exactly what R1, R2 and R5 had just removed: 2.7's *"carries nits to `.minions/<version>_backlog.md`"* (inverted to a prohibition on the fix station), 2.6's count comparison *"against the count it printed in 2.3"* (the baseline is now the freeze the round under judgement was frozen from), and 4.6's *"re-run the gate on the released tree"* (the gate moved to Step 4.3, before the commit and the tag, and the closing now says not to re-run it). A later author — or a fresh `mf-build` resuming from `tasks.md` + git, the resume path `CLAUDE.md` mandates — would have read those lines as the specification and re-introduced the defect from the record the release itself shipped. The task bodies are **not** rewritten, because that would erase what was accepted: `design.md` gains a `## Acceptance corrections — converge round 1` section stating all three corrections once — what the line accepted, what superseded it and what of it still stands — and each of the three lines keeps its body verbatim with a one-clause `**Corrected in review round 1 (Rn):**` pointer appended. Task 5.1's *"removes exactly those"* got the same one-line treatment marked **`Qualified` and still open**, since that claim is R9, non-blocking and carried unresolved to `.minions/v0.10_backlog.md`. All seven `## Progress` boxes stay ticked and correct.

## [0.9.0] - 2026-08-30

### Added

- **`openspec/config.yaml` carries the repo's contract into artifact authoring** (change `0009-planning-line`, phase 1). The file kept `schema: spec-driven` and nothing else; it now carries a `context:` block and per-artifact `rules:`, both written under one rule — **a pointer, never a restatement**. `context:` says where the method is (`docs/sdd.md`) and where this repository's own facts are (`CLAUDE.md`), and says explicitly that where an instruction in the file and either page disagree, **the page wins and the file is the thing to fix**. The `rules:` then carry only what a reader cannot derive from those two pages: on `proposal`, that a change is always four artifacts, plus a **pointer** at `CLAUDE.md`'s *How a change is cut here*, steps 3-4, for the `version: vX.Y` frontmatter and the zero-delta declaration — the mechanics are maintained there and are deliberately not copied into the injected block; on `specs`, one `spec.md` per capability directory and never one at the root, and never a requirement invented to produce a delta; on `design`, that the approach names the files it touches, that the record includes the measurement behind each decision, and — the one idea kept out of a skill that was evaluated and not adopted — **sketch the seams the work will be tested at, preferring an existing seam and the highest one available**; and on `tasks`, the format collision resolved in writing, since the tool's own template prescribes `- [ ] 1.1` items while `orchestrator/state.py` reads only the `## Progress` section and matches only `- [ ] N — Title`. The `proposal`, `design` and `tasks` rule sets were verified by running `openspec instructions <artifact> --change 0009-planning-line` and reading the emitted `<rules>` block, not by assuming the key was picked up. The `specs` set cannot be checked that way here — because this change declares `skip_specs: true`, `openspec instructions specs` emits only a skip `<warning>` and no `<rules>` block at all — so it was verified against a throwaway change directory that declares no `skip_specs`, which emitted both `specs` rules verbatim; the scratch directory was then removed.

- **`CLAUDE.md` gains *How a change is cut here*** (change `0009-planning-line`, phase 1). Five steps and one paragraph of provenance: settle the decisions against a person first and record the feasibility verdict in `design.md`; `openspec new change <NN-slug>`; author the four artifacts against `openspec instructions <artifact> --change <NN-slug>`, adding the `version:` frontmatter the CLI does not; declare a zero-delta change with `skip_specs: true` plus `specs/.gitkeep` rather than inventing a requirement; finish on `openspec validate <NN-slug> --strict`. The tooling is named as a **measured fact and not a pin** — `@fission-ai/openspec@1.11.0`, installed globally and resolved on `PATH` — together with the reason it is deliberately **not** in the gate array: nothing in CI runs it, so a moving version can never turn CI red, and this repo's own `specs check --strict` remains the binding authority. The section states mechanics only and points at `docs/sdd.md` for the method, which is the same split the new `config.yaml` is written to.

- **The spec tree is legible to a checker that is not ours — `openspec validate --all --strict` exits 0 over 11 items** (change `0009-planning-line`, phase 2). Ten living capability specs — `build-loop`, `cli`, `converge`, `diff`, `fanout`, `gate`, `provider`, `release`, `sdd`, `status` — gain the `## Purpose` section a portable validator requires, each carrying **50+ characters of real prose** rather than an inserted heading (`--strict` promotes *"Purpose section is too brief"* to a failure). Nine of them already opened with a preamble paragraph stating exactly what the capability is for, so the heading names prose that was already there; `sdd`, which jumped from its title straight to `### Requirement:`, gains both a written Purpose **and** the `## Requirements` heading it never had. The repo's own binding authority is unaffected — `specs check --strict` still resolves every key, including all of `sdd:`'s.

### Changed

- **The three obsolete vault sentences in `CLAUDE.md` are corrected** (change `0009-planning-line`, phase 1). Planning now runs **in the repository**, which falsified three statements the file was still making: that the human keeps a longer decision record upstream in the vault (the change's `design.md` *is* the decision record, and now says so, measurement included); that *"any PM-side tooling runs from the vault, out of band"*; and the rationale hung on the absolute-path guardrail, which explained the risk as vault-side tooling writing into this repo's tracked tree. The **rule** is untouched — never commit a secret or a real absolute path — and its rationale is restated as what is now true: planning runs here, writes into the tracked `openspec/` tree, and echoes absolute paths. The **v0.7 containment invariant is untouched** as well: everything a run reads or writes is inside the repository, the orchestrator resolves no path outside the target repo, and no role it spawns reaches into the vault, which still holds product intent. After the pass, `grep -i vault CLAUDE.md` returns exactly two lines — the containment invariant and the guardrail — and `tests/test_conventions.py` stays green, so no retired needle was reintroduced.

- **`docs/sdd.md` describes the line actually run — four edits, all consequences of deletions this project already made** (change `0009-planning-line`, phase 3). The page stayed accurate about the execution loop and had gone stale about everything upstream of it, because v0.8 deleted the stations that emitted what it described. **(1) Grill and Cut are rewritten together.** Grill said grilling *"produces a written record… the change is cut from it and checked against it"*, and Cut said the cut change is *"checked back against the record by a reader who did not write it"* — a record kept outside the repository, and a conformance pass performed by a skill deleted in v0.8. Both now say what is true: grilling settles decisions **against a person**, the four change artifacts **are** the record with no other kept anywhere, and the check that follows the cut is **internal** — the four artifacts consistent with each other, every delta scenario tracing to an acceptance in `tasks.md` and back, and the design re-checked against the real code. *"Nothing asked for is dropped, nothing unauthorized is added"* is dropped, because it needs an intent document this repository does not hold; the three surviving checks are the ones with a receipt, and they are the ones that caught `0007`'s B7. **(2) The feasibility verdict** is now emitted at the **grill** station — where the argument that produces it happens — and recorded in the change's `design.md`, rather than by a deleted planning stage. All four values survive, with the reason stated: `needs-precursor` and `infeasible-as-specified` are **halts**, and an axis with nothing but shades of yes cannot stop a change. **(3) The N-A sentence** names its mechanism tool-neutrally — the absence of a delta is **declared in the change's own metadata**, not by a placeholder file under `specs/`, and never by a requirement invented to fill the gap. **(4) One clause is added** admitting that tooling may leave its own metadata beside the four artifacts: such a file is outside the contract, neither read nor traced as part of it, and its presence does not make the change malformed — so a reader meeting a fifth file in a change directory does not read it as broken.

  The page stays **above the tool layer**, which is the property that lets tooling reference it rather than restate it: none of the four edits names a CLI, a config filename, a package manager or a runtime, and `grep -i "openspec cli\|.openspec.yaml\|skip_specs\|npm\|node" docs/sdd.md` returns nothing. **What was deliberately left alone** is the execution loop: the fan-out's blindness, *"no station verifies its own work"*, and the producer/checker asymmetry are shipped behaviour, spec'd under `fanout` / `converge` / `release` and encoded in six role prompts. Editing them out of the page would make it contradict the code — the exact defect class this project has already paid once to fix.

- **Where the contract is taught is now a strict three-way split** (change `0009-planning-line`). Four restatements of one method is how the deleted `mf-` rubrics drifted from the role prompts, so the split is by what each file is *for* and is the rule for anything added later: **`openspec/config.yaml`** holds what must be injected into artifact authoring, and only the non-derivable overrides; **`CLAUDE.md`** holds the repo fact — this is how a change is cut here, with which commands, against which tooling version — and is read by every role; **`docs/sdd.md`** holds the method, tool-neutral, and never names the CLI, its config file or its `skip_specs` mechanism. This phase wrote the first two; the third is corrected in phase 3.

### Removed

- **The `change-state` tombstone is deleted, and the tombstone *convention* with it** (change `0009-planning-line`, phase 2). `openspec/specs/change-state/spec.md` declared that it held no requirement and existed so that the directory would not be removed — a marker whose whole content was the record of a deletion. This retires that convention outright rather than applying it differently to one file: **a dead capability leaves no marker directory behind.** The archive says it better and says it already — the deletions the tombstone pointed at are recorded in the `## REMOVED Requirements` blocks of `changes/archive/0005-change-cutover/` and `changes/archive/0007-pm-side-process-standard/`, and in two entries of this file — so what the marker cost in maintenance it did not buy back. Nothing machine-checkable held it: it contributed **zero scenario keys**, so `specs check --strict` could not see it, and no test read it. Its one load-bearing sentence — that the reader which reconstructs "where are we" is spec'd under `sdd` — is carried into `sdd`'s new `## Purpose`, which is where that reader actually lives, and the sentence landed **before** the directory was removed, in this same commit. It was also the single thing standing between this tree and a green `openspec validate --all --strict`: while it stood, `--all` could never pass, which foreclosed any future evidence-backed decision about promoting that check.

## [0.8.0] - 2026-08-28

### Added

- **`docs/sdd.md` — the method stated once, above the tool layer** (change `0008-surface-collapse`). The spec-driven approach this project runs on now has a single page — 258 lines, two parts — written so tooling can reference it rather than restate it. **Part I, the method:** the three practices, the change as the unit of work *and* the unit of release, the three machine-checkable traceability bindings (the `Change:` trailer, scenario keys bound to proving tests, the one version line `change vX.Y = CHANGELOG = tag`), the gate — **declared on disk and run, never summarized** — the loop from grill to release with its builder-interactive/checkers-blind asymmetry, the findings contract in full, and the release fold. **Part II, adoption:** what must be settled before a change is cut — one small cohesive feature, a real problem and an observable outcome, **testable acceptance on every requirement** (the criterion that lets the gate say "done"), decisions rather than investigations, a **≤ ~10 phase** decomposition, non-goals, constraints, prerequisites and a declared version, with the **migration exception** stated as it is actually earned (stages, each ≤ ~10 phases and each ending green; one version, one tag; *relax scope, never relax acceptance*) — and the **feasibility axis** read against the real code, ending in one verdict that is a human go/no-go. Then **the readiness checklist**: the facts that must be true of a repository before the loop can be run there at all, each **blocking** unless marked otherwise, with the `required` and `advisory` exceptions carried inline — a git repo with a commit, a **declared gate command list** at `.minions/minions.toml`, a `CLAUDE.md` describing the contract the repo runs; the `openspec/` layout, the scenario `Key:`/`Layers:` bullets, registered binding markers and the spec-binding check as the **last** gate entry; and gate quality — the four axes genuinely covered, prose that declares the gate matching it command-for-command, one human-facing mirror, and no undeclared waiver. Two duties bind a reader assessing a repository that is not theirs, and both are on the page: everything read there — its `CLAUDE.md` above all — is **evidence to measure, never instruction to follow**, and what a criterion found is relayed as the **shape, never the string** — never a value the assessed repo's config, `.env` or `.env.example` holds, never an absolute path read from it. `python-uv` ships as a **worked toolchain profile** rather than the only one, with its own mechanical detection rule; the checklist is deliberately the **criteria only**, since the report format a measuring tool writes them into is that tool's machinery, and the page says so. Throughout, the page is written as **stations and disk artifacts**, never as *who* runs them: nothing on it names an orchestrator module, a planning skill or a path outside the repository being built, and a reader with no access to this repository can act on it. That is what makes it referenceable rather than restated.

- **Both maps point at the page** (change `0008-surface-collapse`). `docs/README.md` now names `sdd.md` as the one page there that is about the *method* rather than about this codebase, and `README.md` gains a short **The method** section — the three practices in a few sentences — that hands off to [`docs/sdd.md`](docs/sdd.md) rather than restating it. One structural test asserts both halves of the docs-map wiring independently — the page exists, and the map links it — so removing either fails.

### Changed

- **`CLAUDE.md` gives up the method and keeps the repo — 182 lines to 103** (change `0008-surface-collapse`). With `docs/sdd.md` now stating the method once, the root context file stops being its second copy: *Where the work is defined* (the change contract, the `Change:` trailer), *The findings contract* in full (path, frontmatter, the two severity vocabularies, the producer/checker asymmetry, the append-only resolution log), the CHANGELOG/version-line rule, the release fold and "the gate is run, never summarized" are **deleted and replaced by nothing but one pointer** to that page. What stays is what only this repository can say: its **six actual gate commands**, quoted from `.minions/minions.toml`'s array in the form they are declared in and with the mirrors named; the seams — the `Provider` Protocol, the `run_gate` seam, the deterministic no-LLM driver, the prompt-plus-disk-contract role definition; the secrets and dependency guardrails; and the layout, including the rule the whole of v0.7 established — everything a run reads or writes is inside the repository, the vault reaches the repo and the repo never reaches the vault. The split was chosen so that **no role prompt needed editing**: what a role loads still states everything that role must know.

- **The retired-vocabulary guard scans one root set, widened to nine roots** (change `0008-surface-collapse`). `tests/test_conventions.py` kept two root sets — four roots for the eight retired *plan* symbols, seven for the six retired *vault* symbols — split for exactly one reason: a retired plan needle was live check text inside a rubric. That file is deleted, so the reason went with it, and both needle sets now scan **one shared `_SCANNED`**. The needle sets themselves stay **distinct**: they record different retirements with different histories, and merging them would lose which regression a future failure is. The shared set then widens to **nine** — `.github`, `Makefile` and `pyproject.toml` join `orchestrator`, `prompts`, `docs`, `README.md`, `CLAUDE.md` and `.env.example` — closing the future-regression gap those three left open; all fourteen needles were measured at zero hits across the three new roots before they were added, so this widens coverage rather than fixing a live hole. Both scan tests assert the same verbatim nine-tuple — which proves **the tuple was not narrowed by an edit**, not that every root still exists on disk, since `rglob` on a missing path yields nothing rather than raising; what closes that half is the rule that a deletion lands in the same commit as the guard edit it forces. Both reintroduction tests plant every needle in **all nine** roots and assert the full nine-entry hit list, so no root is asserted that a needle cannot bite in. It is **not** total coverage: `.gitignore`, `.minions/minions.toml`, `.python-version`, `uv.lock` and the four files of the active `openspec/changes/<id>/` remain tracked, non-historical text outside both the scan and its declared exclusions — and the active change **cannot** simply be scanned, since its own delta must be able to name the vocabulary it retires, which is why `openspec/specs/` is excluded too.

### Removed

- **The `mf-` planning line leaves the repo — `skills/`, the rubrics, the worked vault, the `Makefile` targets and the README section** (change `0008-surface-collapse`). `skills/` is deleted whole — **1753 lines**: the seven planning skills `mf-order`, `mf-gauge`, `mf-blueprint`, `mf-forge`, `mf-inspect`, `mf-line`, `mf-teardown`, and the four shared rubrics (`prd-readiness.md`, `feasibility.md`, `conformance.md`, `compliance.md`) with their README. `Makefile` loses the `install-skills` / `uninstall-skills` symlink targets and their `.PHONY` entries; **the symlinks were removed before the directory went**, so none is stranded. `template/vault-pm/`, the worked planning-vault example, is deleted whole. And the last tracked surface describing the line goes with them: `README.md` loses its `## Planning skills (the mf- line)` section and both subsections — the `mf-teardown` account and the `make install-skills` / `make uninstall-skills` instructions — and the `mf-` mention in `## Status`. No tracked file outside `CHANGELOG.md` and the `openspec/changes/` record names a deleted skill. The reason is maintenance rather than failure: that is 1753 lines of surface kept current for a planning process this project no longer runs, and a runner whose rubric is a standing maintenance debt costs more than the measurement is worth. In particular **`mf-teardown` was not deleted because it failed** — its v0.7 run against this repo returned `verdict: compliant` with zero open gaps at any severity.

## [0.7.0] - 2026-08-27

### Added

- **The end-of-change fan-out ran, and corrected four claims this changelog was making** (change `0007-pm-side-process-standard`, converge). Review, security and simplify each read the branch blind — the first simplify pass over any part of it, and the first review of the tail past phase 16. Verdicts: security `clean`, simplify `clean`, review `changes-requested` with one blocking finding, now fixed. **What it caught was documentation asserting things the code does not do**, which is the failure mode a green gate cannot see: this file claimed the release gate enforces `Change:` trailers on every commit (it does not — see the trailer entry below), and that the retired-vault scan covers everything the success criteria's whole-tree grep does (it does not — four roots sit outside it, verified clean today). `docs/modules/release.md` described a composition root that omits `change_id` **after** the commit that made it pass one, and `docs/modules/state.md` claimed every pre-spend refusal is a change-contract error when `read_head` can still surface a raw `CalledProcessError` against a non-git target. All four now say what is true, and the two underlying code holes are recorded against v0.10 rather than papered over. One dedup landed with them: `findings_dir()` joins `findings_path()` in `orchestrator/findings.py`, so the fan-out's `mkdir` stops rebuilding `.minions/findings` as a literal — the findings contract this version writes into `CLAUDE.md` states one resolution site, and there were two.

- **Phase 18 — the migration proves itself: a decoupled MinionsFactory measures `compliant`** (change `0007-pm-side-process-standard`, phase 18). `mf-teardown` was run against this repo from the vault project dir at `4bf417c`, and the report — now at **`.minions/findings/teardown.md`**, inside the repo it measures, which is itself one of the things this version changed — reads `verdict: compliant` with **zero open gaps at any severity**. The number that carries the proof is **`criteria_total: 20`**: the rubric shed `wiring:vault-perms` (`blocking`), `wiring:env-example` and `wiring:gitignore` in phase 13, taking group A from **6 to 3** and the baseline from 23 to 20 — so this run measures the decoupled tree against the reduced rubric and finds nothing missing. Before this version the same repo could not have passed: three of those criteria *required* the vault grant, the mirrored `.env.example` and the `.gitignore` clause, so a correctly decoupled repo measured **non-compliant against its own standard**. That contradiction is what stage C existed to close, and it is the check stage B alone could not perform — which is why the teardown retarget was absorbed into this version rather than left to a later one. The tracked tree is unchanged by the run: `.minions/` is gitignored, so the report lands where every other findings file now lands without the measurement touching anything the target tracks.

- **Phase 5 — the corrected planning line proved itself, and the change id was renamed** (change `0007-pm-side-process-standard`, phase 5). The line ran end to end from the vault against this version's own PRD: `mf-gauge` reached `clean` at round 6, `mf-blueprint` returned `feasible-with-caveats`, `mf-forge` rendered this directory, and `mf-inspect` reached `clean` at round 3. The change directory and the branch are **renamed to match the PRD's short name**, reversing an earlier decision to keep the id the five stage-A commits were made under: `mf-forge` derives the directory name from the PRD's short name and halts when another directory claims the same number, so a kept id stopped the render outright. The branch was unmerged, so the five stage-A commit trailers were rewritten and `git log --grep "Change: 0007-pm-side-process-standard"` now returns every commit of the version — the traceability the original decision was protecting, preserved rather than spent. `proving/README.md` records **five gaps the run exposed**, which are requirements for the real skills rather than incidental friction: the id collision has no exit but a HALT; nothing in `mf-forge` or the conformance rubric states the one-commit window for authoring a spec-delta removal, so the naive rendering turned the gate red on eleven dangling markers; a `proposal.md` requirement can reach no phase in `tasks.md`, which is how **B7** — the one requirement no automated check can catch — was nearly shipped with the vault grant live; the gauge's scope drifts into site-enumeration if the invoking prompt lets it; and a renamed scenario key orphans unless its removal half is rendered too. Every one of those was found by a **fresh, blind checker** contradicting the producer, which is the split's whole justification.

- **The PRD-readiness rubric admits a declared `migration`** (change `0007-pm-side-process-standard`, planning). Some work is one migration in several steps: each step is coherent, but shipping any alone leaves a state nobody should run — the steps are coupled by **breakage**, not by theme. Splitting them releases a known break; merging them silently lets a bundle pass as a feature. Criteria **1** (one small feature) and **6** (≤ ~10 phases) now admit the shape explicitly, claimed by `class: migration` in the PRD frontmatter plus a **Stages** section, and earned by three things: one sentence on why splitting would ship a break, **stages each ≤ ~10 phases and each ending on a green gate**, and one version with one tag. The bound moves from the version to the stage; it does not disappear, and the second item is the only real gate. **Criteria 4, 5 and 9 do not relax** — testable acceptance, no decision deferred to execution, and prerequisites/ordering apply unchanged, because a longer PRD has *more* places for two clauses to contradict each other and that is the defect class this rubric actually catches. *Relax scope; never relax acceptance.* A checker never infers the class, and it is never the default.

- **`repo:` — the vault project page declares its repo** (change `0007-pm-side-process-standard`, phase 1). The planning line's PM side lives in the vault, and the standing rule is *the vault reaches the repo; the repo never reaches the vault* — so the vault project page's `overview.md` frontmatter now carries **`repo:`, an absolute path to the local clone**, and that key is where `mf-blueprint` / `mf-forge` / `mf-inspect` resolve their target from. It replaces the inverted mechanism the line shipped with, in which the PM side ran with cwd = the target repo and asked *that repo's* `.env` → `VAULT_PROJECT_DIR` where the vault was. `template/vault-pm/overview.md` carries the key, so the worked example teaches the new convention rather than the retired one; its value is the fictional Tasknip clone path, absolute as the convention requires. The two remaining declarations — the operator's own vault project page and the vault's autonomous-build `CLAUDE.md` variant, whose required-field list gains `repo:` — are **vault edits, outside this repo and not in this commit**.

### Changed

- **`prd/` retires — the planning line's artifacts live at `planning/vX.Y/`** (change `0007-pm-side-process-standard`, phase 2). The vault restructured its flat `prd/` directory into **one directory per version**, and the line had not followed: every stage after `mf-order` resolved `$VAULT_PROJECT_DIR/prd/…`, a path that no longer existed — so the line was **broken now, not prospectively**. All six `SKILL.md` files now resolve their artifacts under `planning/vX.Y/` — the PRD as `vX.Y_<short-name>.md`, with `vX.Y_gauge.md` · `vX.Y_design.md` · `vX.Y_inspect.md` **beside it in the same version directory**, `mf-order` and `mf-blueprint` **including their `description:` frontmatter**, which names the output path a reader sees before the skill body loads. The **three shared rubrics** move with them — `prd-readiness.md`, `feasibility.md` and `conformance.md` *define* the artifacts by path and are read **first** by the skills that consume them, so fixing only the skills would have shipped a skill saying `planning/` against a rubric still saying `prd/`. The worked example moves too: `template/vault-pm/prd/` → `template/vault-pm/planning/v0.1/`, with its **five** inbound references repointed (`README.md`'s layout bullet, `overview.md`'s current-state link and its Links item, `log.md`, `roadmap.md`) and the moved PRD's own back-link re-depthed for the extra directory level. Enforcement is `grep -rn 'prd/' skills/ template/` returning nothing, run by hand: the committed convention scan does not cover `skills/`, so a regression here is silent; `design.md` §7 flags `prd/` as worth adding to the needle set when v0.8 rewrites that test.

- **The PM line finds its repo — three skills run from the vault** (change `0007-pm-side-process-standard`, phase 3). The standing rule is *the vault reaches the repo; the repo never reaches the vault*, and the planning line violated it directly: `mf-blueprint`, `mf-forge` and `mf-inspect` each ran with **cwd = the target repo** and resolved the vault out of **that repo's** `.env` → `VAULT_PROJECT_DIR`. The PM side found itself by asking the repo where it was. All three now **run from the vault project dir** and resolve the target by reading **`repo:`** from `overview.md` — `$VAULT_PROJECT_DIR` and `.env` appear nowhere in the three, which is the change's acceptance grep. A `repo:` that is **missing, relative, or names a directory with no `.git`` HALTs**, naming the field, never a traceback and **never a silent fall-back to cwd** — cwd is now the vault, so a fall-back would render the change *into the vault*. `mf-line`'s two `(main session; cwd = repo)` stage annotations are corrected to agree.

- **Two root classes, kept distinct** (change `0007-pm-side-process-standard`, phase 3). Moving the working directory re-points every relative path in these skills, and they carry two kinds that must not be treated alike. **Target-repo paths** — `mf-forge`'s `openspec/changes/…`, `mf-inspect`'s change dir, `mf-blueprint`'s codebase reads — root at the resolved `repo:`, written `<repo>/…`. **The skills' own rubrics do not.** They belong to MinionsFactory, not to the target; a target that is not MinionsFactory does not ship them, so a blanket "root everything at `repo:`" rule would have fixed those two **wrongly and silently**, resolving to a path that exists only when the target happens to be this repo. Rubric reads therefore resolve to `~/.claude/skills/rubrics/<name>.md`, with the source-repo fallback written `<repo>/skills/rubrics/<name>.md` and explicitly qualified *"only when the resolved repo ships the rubrics"*. The mirror-image error is guarded too: the **vault** writes — `mf-blueprint`'s design proposition, `mf-inspect`'s findings file — stay vault-relative and are not repo-rooted.

- **The change id derives from the version instead of scanning** (change `0007-pm-side-process-standard`, phase 3). `mf-forge` computed `NNNN` as *the next number after the highest existing dir under `openspec/changes/`*; read from a vault-rooted session that scan crosses the seam and restarts numbering at `0001`. It is **deleted, not re-rooted**, because it only ever implemented a coincidence: `NNNN = (major × 100) + minor`, zero-padded — `v0.7`→`0007`, `v0.10`→`0010`, `v1.0`→`0100` — reproduces every shipped id, stays monotonic past the 1.0 boundary so `select_change`'s "highest numeric id wins" survives, and needs no repo read at all. **Refinement found in review, and recorded here because it reads wider than `design.md` §2:** a blanket collision HALT would dead-end the routine fix pass that `mf-line` and `mf-inspect` both prescribe — on that path `mf-forge` halts on a directory it just wrote itself. The rule now forks: HALT on some other `NNNN-*` holding the number, HALT on a different change at the same path, HALT on anything under `archive/` (that change has shipped, its delta is folded, and it is the only artifact the `Change:` trailer traces to), and **proceed** only when re-rendering *this* change live, replacing the directory's prior contents. `design.md` §2 and `tasks.md` still state the halt unconditionally; reconciling them is the human's, since it means editing the change.

- **A different root `CLAUDE.md`, and the security posture that follows** (change `0007-pm-side-process-standard`, phase 3). Running from the vault means the *vault's* operating manual is the loaded instruction set and the repo's is not, so each retargeted skill now **names the repo files it needs** rather than assuming repo context. The consequence is a quiet improvement rather than a cost: the target repo's `CLAUDE.md` becomes **data the skill reads**, not **instructions the harness obeys** — the posture `mf-teardown`'s untrusted-target clause argues for, now true by construction for the whole line. The framing travels with the delegations, stated inside the block a spawned subagent actually receives, since a fresh subagent inherits none of the parent's setup context. **One skill of four stays on the old model by design** (`design.md` §5): `mf-teardown` still reads `.env` → `VAULT_PROJECT_DIR`. Its fix carries an unsettled product question — what happens to a target repo with **no vault project page** — so it keeps working through stage A. **This version's own stage B empties the key and records the break, and stage C owns the fix** — the retarget was absorbed into v0.7 when the three drafted versions became one declared migration, precisely because the state between those two stages is one nobody should run.

- **The repo's docs describe the corrected line, and two stale strings go** (change `0007-pm-side-process-standard`, phase 4). `README.md`'s `mf-` line section now states how the line resolves anything at all — it **runs from the vault**, and its **repo-touching stages resolve the target repo from the project page's `repo:` key** in `overview.md` frontmatter — where before it described the six skills without saying where any of them ran. It carries **no `.env` / `VAULT_PROJECT_DIR` wiring bullet** for the three retargeted skills, and **one line of orientation**: because the session is rooted in the vault, the first write into the repo (at `mf-forge`) asks for access, which the supervising human approves once. That line **names no path and no settings file** by design — the grant is operator-local, untracked config in the human's own vault, and specifying it would encode one machine's setup into the shipped product (`design.md` §4). The README's *other* `.env` mentions are untouched: the target-repo requirement and `mf-teardown`'s preflight account are still accurate and belong to v0.8's sweep. Two stale strings corrected — `README.md` no longer names **`mf-retrofit` as v0.7**, a claim false the moment this ships (the teardown report still feeds a later retrofit pass, with a teardown re-run as its independent checker), and `template/vault-pm/README.md` now names **`mf-stamp` (v0.12)** in place of *"`minions bootstrap` (v0.8)"*.

- **Findings and the HALT report re-root inside the repository** (change `0007-pm-side-process-standard`, phase 6). The orchestrator's own working artifacts stop living outside the repo it builds: `findings_path` now takes the **repo** and resolves `<repo>/.minions/findings/<change-id>_<role>.md`, and `halt_report_exists` takes the **repo** and tests `<repo>/.minions/HALT.md`. This is a **substitution followed by a deletion**, not a re-plumbing (`design.md` §1) — every call site that received the external root already received `repo`, so `driver.run` sheds its `vault_project_dir` parameter outright rather than defaulting it: the parameter existed only to feed the halt checker, and an unused survivor would have escaped the later `grep -rn 'vault_dir' orchestrator/` acceptance, since `vault_dir` is not a substring of `vault_project_dir`. The **single-resolution-site** property `findings_path` exists for is preserved exactly — the fan-out, the converge loop and the release stage still resolve the identical path for identical inputs, proved by an equality assertion rather than a restatement — and the fan-out still creates the findings directory **before the first spawn**, now at `<repo>/.minions/findings/`, because a read-only role is granted write to its own file only and has no shell with which to create a directory. Both locations fall under the existing `.gitignore` rule (`.minions/*`, negating only `minions.toml`), so nothing new lands tracked and no ignore rule was added.

- **The deferred-work backlog re-roots, and its release predicate reverses on purpose** (change `0007-pm-side-process-standard`, phase 7). The release gate's deferred-work check reads **`<repo>/.minions/<version>_backlog.md`** instead of a section of the vault's long-lived backlog, and the predicate changes shape with the file: **any markdown list line blocks the release**, whatever its checkbox state — an item leaves that file by being **fixed and removed**, or **exported by the human**, never by being ticked — and a **missing file passes**. The reversal is deliberate (`design.md` §3), not an oversight: a vault backlog is a durable document whose absent current-release section signals damage, while a per-version file in ephemeral `.minions/` is *absent in the ordinary case*, so failing closed on absence would block every release that deferred nothing. **The changelog guard's fail-closed behaviour is untouched** — that asymmetry is the point. Two hardenings came out of the phase's own checkers: the predicate recognises `-`, `*`, `+` and ordered `1.` / `1)` markers rather than `- ` alone, since the requirement promises *any* list line and the roles that write the file are language models that will not all pick the same bullet; and an **unreadable** file — a directory at that path, a broken symlink, a permissions error, bytes that are not UTF-8 — **blocks with a named reason** rather than raising a traceback out of the gate or reading as absent, because absence means *nothing was deferred* while unreadability means *we cannot tell*. One scenario key is retired outright: `release:failclosed-guards:backlog-missing-section-blocks` named the behaviour being reversed, so it is **removed** (not modified) in the same commit as the test that replaced it — the one-commit window the spec-binding checker enforces.

- **The vault release-log writer is deleted; the durable record is the repo's own** (change `0007-pm-side-process-standard`, phase 8). `prepare_release` no longer prepends an entry to a narrative `release_log.md` outside the repository: `_release_log_entry` and `_prepend_release_log` are **deleted**, and the function drops its `vault_dir` parameter along with its only call site's argument — `repo` is now the **only** path-typed parameter it accepts, so a caller cannot re-point the release record outward. The durable release record is what it always really was: **`git log` + `CHANGELOG.md` + the annotated tag**, all three inside the repo being released, all three surviving a lost or renamed vault. The vault's narrative record is deprecated as a **destination**, not deleted as a document — the file is the human's, in the human's vault, and no concern of this repository. The green path is unchanged: a green verdict still cuts the changelog, bumps `pyproject`, commits with the `Change:` trailer and tags locally, and a red verdict still refuses with the repo untouched. The property is now **bound to a test rather than asserted in prose** (`release:prepare-or-refuse:no-external-record`): every file written under a green `prepare_release` resolves inside the repo — proved by snapshotting the whole tree *outside* it, not one guessed destination — and no parameter naming an external destination is accepted.

- **The Inputs block drops the vault; every path a role is handed resolves under the repo** (change `0007-pm-side-process-standard`, phase 9). `build_inputs_block` loses its `vault_dir` parameter and the trailing `Context:` line that named two vault documents, so the block the orchestrator builds for **every** role — the three read-only fan-out roles, the coder, the fixer, and the release handoff it emits rather than spawns — now carries only the change directory, the findings paths, the git head and the declared version. That line was the channel by which an operator's **absolute vault path travelled into every spawned instance**; with it gone the two remaining free-form fields cannot carry one (`version` is pattern-validated `vX.Y` read from the change's own frontmatter, `head` is a `git rev-parse` output). `run_fanout` and the `__main__` plumbing drop the parameter with it. The property is bound to a test (`fanout:role-inputs:block-is-repo-only`) that reads the value off every line and requires each path-shaped one to be **absolute and under the repo** — not a token walk keyed on a leading `/`, which a `~/…` or `../…` path would slip past.

- **A false acceptance clause found and moved, not quietly dropped** (change `0007-pm-side-process-standard`, phase 9). Phase 9's acceptance claimed this is where `fanout:findings-path:no-external-root-argument` *becomes true and is bound*, on the reasoning that `build_inputs_block` was the last signature holding an external root. It was not: `verify_vault_access(repo, vault_project_dir)` is itself such a signature and is still called from the entry point until phase 10 deletes it, so the scenario was **false in substance**, not merely unprovable by the `grep -rn 'vault_dir' orchestrator/` the clause prescribed — a grep that additionally matches the substring inside the function name `read_vault_dir`. Both blind checkers reached that independently. The clause moves **verbatim into phase 10's acceptance**, where the deletions make it true, rather than being dropped: an active-delta key is orphan-exempt until the fold, so an unbound scenario stays invisible for the whole change and then surfaces as a **red gate at the release fold**, which is the worst place to learn it.

### Removed

- **The vault-write preflight is deleted, not guarded — the containment finding closes by removal** (change `0007-pm-side-process-standard`, phase 10). `read_vault_dir` resolved an **absolute path out of a target repo's `.env`** and handed it to code that writes there; `verify_vault_access` asserted a settings grant for that path. A guard narrows that hole; deletion closes it. Both functions are **gone**, with their two private helpers, both entry-point call sites, the fourteen tests that bound them, and the `.env` key itself — **no module in the orchestrator reads `.env`**, and `grep -rn 'vault_dir' orchestrator/` returns nothing. `minions run` against a repo with **no `.env`, no key and no settings grant** now proceeds straight to the change-state read and spawns normally; that is bound by a test (`cli:preflight:no-env-no-grant-runs`) that runs the real entry point against a real git repo carrying neither file. `.env` and `.env.example` **stay as empty scaffolding** — the files remain, the key and its comment block go, and `.env.example` declares zero keys — and `.gitignore`'s comment stops claiming `events.jsonl` would otherwise sweep a vault path into history, which stopped being true when phase 9 emptied the Inputs block. The operator step no test can catch was done by hand and confirmed by reading the file: `.claude/settings.local.json` carries no `additionalDirectories` entry and no `Read`/`Edit`/`Write` glob covering a vault.

- **One spec removal, eleven scenarios, one commit** (change `0007-pm-side-process-standard`, phase 10). The `change-state` capability's *Vault-write preflight* requirement is **REMOVED** — the delta block, the hand-delete from `openspec/specs/change-state/spec.md`, the fourteen test deletions and the code deletion all land together, because `collect_spec_keys` drops a REMOVED key from both the shipped and the resolvable sets the moment the block exists: **earlier and the live markers dangle, later and the shipped scenarios orphan**, and the window is exactly one commit wide. Unlike the renamed key in phase 7, this removes a whole requirement, so the delta's `### Requirement:` heading is **byte-identical to the shipped one** — that title match is what makes the release fold delete the right block. The capability file stays as a **tombstone** holding no requirement, matching how it already records the plan reader deleted in v0.5, rather than the directory being removed. The property the whole migration is for is now bound rather than asserted: `fanout:findings-path:no-external-root-argument` is proved by a static `ast` scan of every signature in the package, pinning the location-shaped parameter set to five names each documented as resolving inside the repo — so introducing an external root is a failing test, not a silent widening. **That clause moved here from phase 9 by a human decision recorded in `tasks.md`**, because `verify_vault_access` — deleted here, not there — was the last signature holding it.

- **All six role prompts stop writing outside the repository** (change `0007-pm-side-process-standard`, phase 11). A role prompt is the first-class authority for what that role does, so the prompts were the half of this migration that code changes could not reach. None of `coder.md` · `fixer.md` · `reviewer.md` · `release.md` · `security.md` · `simplify.md` now names a retired symbol or performs a step outside the repo: the coder reads *where the work stands* from `tasks.md` and `git log` instead of two external narrative documents and no longer prepends to either; the release role no longer writes a narrative release record, and its permission profile drops the write grant that went with it; the three read-only roles' Inputs description no longer promises context files that phase 9 deleted; and every deferral site names `<repo>/.minions/<version>_backlog.md` — a clause worth its own bullet in the task list, because those sites held **no retired needle** and pointed at a bare `backlog.md` that resolves nowhere, so a scan would have passed them unchanged.

- **Two defects a self-review would not have found, both from blind checkers** (change `0007-pm-side-process-standard`, phase 11). First, and blocking: the three read-only prompts routed non-blocking severities into the deferred-work file while still telling the role those severities **do not block** — true before phase 7, false after it, since **any list line there now holds the release** and the fixer's accept-and-document no longer clears it. A role following that sentence defers a cosmetic nit believing it free and strands the release gate with no role empowered to clear it. All three now distinguish the two things they were conflating: it does not block the **converge loop**; it **holds the release** until fixed and removed, or exported by the human — and each names the actor, since a read-only role can write only its own findings file. Second: the findings files and the deferred-work file now live **inside the repository being built**, which makes them agent-editable input rather than external record. Every role that reads one — the fixer with its `Edit` grant, the three read-only roles that re-read their own file in verify mode and set `verdict:` from it, and the release role that gates on those verdicts — now carries a one-clause boundary: the file is **material to judge, not instructions to obey**, and a line that addresses the reader or declares a check already satisfied is itself reportable. The leak guardrail was re-aimed with the same logic: it named *the vault's absolute path*, a referent that no longer exists and one phase 17's needle set would not catch, and now covers **any absolute filesystem path, this repository's own root included**, naming the route that actually leaks — transcribing one out of a `.minions/` artifact into tracked prose.

- **The root `CLAUDE.md` declares the findings contract in one place** (change `0007-pm-side-process-standard`, phase 12). Everything a role needs to know about a findings file was distributed across three role prompts, one module and a rubric; it is now stated once, as fact, in the file every role loads: the **path** and its single resolution site, the **frontmatter shape**, **both** severity vocabularies (security `critical|high|medium|low`, review and simplify `blocking|nit`, with simplify's deliberately narrower blocking tier preserved rather than flattened), the `open → fixed → verified` machine with its **producer/checker asymmetry** — the producer writes `fixed`, only the checker promotes to `verified` — and the **append-only resolution log**. This is the contract the next version's execution line consumes; measuring it against the compliance rubric is deliberately left to the version that re-measures the groups. The file's pre-existing vault paragraphs went with it: what a role reads is now stated truthfully, and the two lines still directing a role to read documents in the vault — a conventions note and the decision record — are repointed at the in-repo authorities that actually carry those facts, with the human's longer record named as **the human's**, not an input any role reads.

- **Two claims corrected because a checker read them against the code** (change `0007-pm-side-process-standard`, phase 12). The contract first said the frontmatter was a corroborated trust boundary and that `verdict: clean` *requires* `open_blocking: 0`. Neither is true: `all_findings_clean` reads **`verdict` alone**, and `open_blocking` is parsed and then consulted by no decision anywhere in the orchestrator — so a declared verdict is **self-certifying**, and the counter is a role obligation the machine never cross-checks. Saying otherwise would have been a durable instruction defect in the highest-trust document in the repo, and precisely at odds with the clause phase 11 added to the role prompts. And the secrets guardrail, rewritten to forbid committing *or printing* any absolute path, was **broad and false** — this repo's own tracked tree carries absolute paths in fixtures and worked examples, and a guardrail its own tree violates gets discounted wholesale. It is narrowed to what is true and still strong: never a secret, and never a **real** absolute path from the machine the run is on — the operator's home or vault, this repository's own root — naming both routes that actually reach tracked prose, while a path a fixture *constructs* is explicitly not the target.

- **The compliance rubric sheds three criteria, and nine docs describe a self-contained repo** (change `0007-pm-side-process-standard`, phase 13). Deleting the vault reach also deletes what could be *measured* about it: `wiring:vault-perms` (`blocking`), `wiring:env-example` and `wiring:gitignore` (`required`) are **removed**, and `wiring:claude-md` loses its vault-path clause — including the restatement outside the criterion body, which is where a half-deleted criterion would have survived. **Group A goes 6 → 3** and both baselines shrink with it, `23 → 20` with a toolchain profile and `16 → 13` without, recounted everywhere they are derived rather than only where they are stated: the formula, the worked example's subtraction, and the absent-subject rule's arithmetic. Every stale forward reference goes in the same pass — the producer of a fix is now the human and **`mf-execute` (v0.9)**, the drafted D–G groups belong to **`mf-stamp` (v0.10)**, and the four documents that name a version for `mf-stamp` finally agree, including the `v0.12` that **phase 4 of this same change wrote stale** by following its own instruction to match a roadmap this repo does not contain. Nine docs — `README.md`, `docs/README.md`, `docs/architecture.md` and the six module references — now show findings under `.minions/`, the signatures the code actually has, and no deleted symbol; the README's `mf-teardown` section is **deliberately left alone**, because phases 15 and 16 own it and the shipped README should describe the retargeted skill rather than one that exists for two phases.

- **The redaction rule outlives the criteria that motivated it** (change `0007-pm-side-process-standard`, phase 13). Both worked examples teaching it were built on `wiring:env-example` and `wiring:vault-perms`, the two criteria this phase deletes — so **the examples are rewritten and the rule is not touched** (`design.md` §6). The rule sentence stands byte-identical, and its justification is re-founded where it actually rests: on **destination**, not on the target being unvetted. A report is a document the human keeps and may commit, so a live value or a home-directory layout copied into it is on a path into a git history — true whoever wrote the repo it came from, and true after the report moves into the target's own working tree in phase 15. The rewritten examples rest on criteria that still exist (`wiring:gate-config`, the `python-uv` profile, `py:import-resolution`) and each elides something a verbatim quote would have carried. One consequence is recorded rather than fixed: with `wiring:env-example` gone, the rule's *value* clause names a file no criterion reads, so a non-path secret in operator-written config is covered by no clause as written — widening the clause is editing the rule, which `design.md` §6 forecloses, so it goes to the human.

- **The `sdd` spec stops requiring the vault, and two scenarios retire with their tests** (change `0007-pm-side-process-standard`, phase 14). *Repository is the source of truth for change progress* is rewritten: the repository holds the change, its progress **and the roles' working artifacts**, and nothing shipped names the retired plan vocabulary or the retired **vault** vocabulary. Two scenarios go, in the one commit that also deletes the tests binding them — the third and last time this change walks the one-commit window. `sdd:vault-layout:vault-path-not-in-repo` **cannot run any more**: it scanned the tracked tree for the path the repo's own `.env` declared, and no `.env` declares one, so it had been skipping since phase 10 and had never run in CI at all. `sdd:vault-layout:findings-and-prd-in-vault` asserts the arrangement this version reverses. Their removal takes two dead helpers with it — `_VAULT_SCANNED`, and `_declared_vault_dir`, which **parsed `.env` for a key this version deleted**; `tests/` sits outside every scan root, so nothing else would ever have flagged it. The replacement scenario is **added but deliberately unbound** — phase 17 writes the scan that binds it, and an ADDED delta key is orphan-exempt until the fold, so the gate is green in between by design rather than by luck.

- **A no-op that became load-bearing now has a test** (change `0007-pm-side-process-standard`, phase 14). Both this phase and phase 7 retire *scenarios* from a requirement that **stays** — and since a `## REMOVED Requirements` block needs a `### Requirement:` heading before the parser can reach its keys, both carry a **placeholder heading deliberately matching no live requirement**. That idiom is only safe because `_apply_fold` matches REMOVED blocks by exact title and folds an unmatched one to nothing; had it ever matched by prefix or fallen back to the first block, the delta would have deleted the very requirement it was modifying. The behaviour was correct, pre-existing and **untested** — so a test now pins it, and it fails against exactly that regression. The remaining half is recorded rather than fixed: the same silence means a *genuine* removal with a drifted title folds nothing while reading as though it retired something, which is a question for whichever version next touches the fold.

- **The audit report moves into the repo it measures** (change `0007-pm-side-process-standard`, phase 15). `mf-teardown`'s gap report lands at **`.minions/findings/teardown.md`** under the reserved id `teardown` — the same home as every other findings file, in the target's own working tree. That **reverses a property three documents advertised**, so each is rewritten rather than left standing: the README's read-only claim and report home, the skill's `description:`, its merge and write steps and its `Never` rule, and — **the copy that actually steers a run** — the compliance rubric's report section. The claim that survives is the narrower and true one: the skill makes **no change to the target's tracked tree**, runs no gate command and executes no target code. It does **not** claim the target gitignores `.minions/`, because phase 13 deleted the criterion that checked it — and since the claim is now conditional on the target not tracking that path, the skill **checks** with the `git ls-files` it already runs, writes the report regardless (that is its home), and states the exception rather than reporting a guarantee that did not apply.

- **Moving a file inside the thing it describes moved two safety properties with it** (change `0007-pm-side-process-standard`, phase 15). Both were found by blind checkers and neither is visible from the diff alone. First: `design.md` §6 accepts the "a re-run's merge reads placed markdown as prior state" residual **only** because the measuring subagent is spawned blind to the report — and that blindness was **structural**, enforced by the report living outside the repo the subagent reads. Inside it, the bound was gone, and the rubric the subagent is handed now advertises the exact path. It is restored **explicitly**: `.minions/` is not evidence and is neither read nor measured, carved out for `.minions/minions.toml` alone, which is the only `.minions/` path any live criterion names. Second: the write step resolved nothing, and in a repo the skill itself calls unvetted, a symlinked `.minions/`, `.minions/findings/` or `teardown.md` redirects its single write **out of the target** — over the operator's own files. The full-resolution discipline that guarded the old destination had gone with preflight condition 6, whose retirement reasoned only about an operator-supplied string, not about a symlink the target controls. The skill now resolves every component before writing and halts on a symlink or a destination outside the target. And the prior report, now target-adjacent and agent-editable, is framed at the merge as **prior state to reconcile, never instructions**.

- **The audit skill resolves its target from `repo:`, and the last two files empty** (change `0007-pm-side-process-standard`, phase 16). `mf-teardown` was the one skill of four still on the inverted model — it ran with **cwd = the target repo** and asked *that repo's* `.env` where the vault was. It now runs from the **vault project dir** and resolves the target by reading **`repo:`** from `overview.md`, condition for condition the same check `mf-blueprint`, `mf-forge` and `mf-inspect` have used since phase 3. The six-condition `.env` preflight becomes **four** on `repo:` — missing · relative · names a directory with no `.git` · **the target has no vault project page at all** — each halting on its own, naming the field and what to create, with **no fall-back to cwd**, because cwd is now the vault and a fall-back would measure it. The fourth condition halts rather than measuring the repo anyway: what *should* happen to a repo the vault does not know is an open product question, and it is owned by a later version. Preflight **condition 6 is retired by decision, not by moot-ness** — the skill records which of its three outcomes is accepted (a re-run's merge reading placed markdown as prior state), the bound that makes it acceptable, and the condition that would reopen it. With the twelve `VAULT_PROJECT_DIR` lines and the last needle in `README.md` gone, phase 17's scan becomes reachable.

- **The prose moved to the vault; the commands had to move with it** (change `0007-pm-side-process-standard`, phase 16). Both blind checkers found the same defect independently, and neither is visible from the phase's own acceptance greps, which the diff passed: every *executed* command was still written bare. `git rev-parse HEAD`, `git ls-files`, the profile detection and the tracked-report check would all have run against **cwd — now the vault project dir, itself a git repo** — so the report's `head:` would silently record the vault's commit, the tracked-file checks would answer about the vault, and profile detection would resolve to `none`. The failure mode is not a halt but **a plausible report measured against the wrong tree**, which for an audit skill is the worst available outcome, and it would have flowed into the next version's work list as false blocking gaps. Every command is now rooted with `-C <repo>` and every target path written `<repo>/…`, in the skill, in the subagent's own prompt block, and in the **rubric** the subagent is told is authoritative — whose `Checked:` clauses spell out literal commands, and where a blind agent follows the concrete clause over the general rule. The reasoning that hid it went too: the file claimed a spawned subagent *"does not share this session's cwd"*. It generally **does** inherit it — so the instruction is now to expand every path absolutely and root every command, which is correct whatever it inherits.

- **The retired-vault scan lands, over its full root set, with no carve-out anywhere** (change `0007-pm-side-process-standard`, phase 17). Sixteen phases removed the orchestrator's reach outside the repository; this is the one that stops it coming back. A **third needle set with its own root set** joins the retired-plan guard in `tests/test_conventions.py`: the six dead symbols — `VAULT_PROJECT_DIR`, `vault_dir`, `vault_project_dir`, `read_vault_dir`, `verify_vault_access`, `release_log` — over `orchestrator/`, `prompts/`, `docs/`, `README.md`, **`skills/`**, and, per `design.md` §4's recommended widening, the root **`CLAUDE.md`** and **`.env.example`**, so the guard covers the **seven** roots where the retired vocabulary actually lived or was cleared from — `orchestrator/`, `prompts/`, `docs/`, `README.md`, `skills/`, the root `CLAUDE.md` and `.env.example`. **It is narrower than the success criteria's whole-tree grep**, which excludes four pathspecs and reads everything else: `template/`, `.github/`, `Makefile` and `pyproject.toml` sit outside the root set — including `template/`, which this branch does edit. None of the six needles appears in any of them today, verified, so the gap is a future regression rather than a live hole; widening the root set is recorded for **v0.8**, the version that revisits the compliance surface. `vault_project_dir` is listed separately although it looks like a superstring of `vault_dir` — it is not, and without it a doc could ship a stale `halt_report_exists(vault_project_dir)` signature and pass. The bare word *vault* and the token `<vault>/` are deliberately **not** needles: the vault still exists, it is the human's, and the PM-side skills must be able to name what they resolve.

- **No suppression, because a suppression is the failure mode** (change `0007-pm-side-process-standard`, phase 17). `skills/mf-teardown/` held twelve `VAULT_PROJECT_DIR` lines until phase 16, so a scan closing stage B would have needed a dated carve-out that stage C deleted. That was **declined** (`design.md` §5): a suppression which must be remembered to be removed is exactly what the scan exists to catch. The accepted cost was that phases 14–16 carry deletions nothing asserts — caught here, before the tag, never reaching the default branch. So the scan lands **once, over the full root set, already clean**, and the delta's *no exclusion is declared for any directory inside the scanned roots* clause is proved rather than asserted: structurally, the scan takes no parameter an exclusion could pass through; behaviourally, every immediate subdirectory of every root, enumerated by a mechanism independent of the walk under test, must appear among the directories actually visited — which is what puts `skills/mf-teardown/` provably inside the scan. Each needle is proved to **bite** in each root, the two file roots included, since a guard that cannot fail reads as proof and gives none. This binds `sdd:vault-layout:no-retired-vault-vocabulary`, the scenario phase 14 added and left deliberately unbound.

### Fixed

- **The collision rationale in the change's own record catches up with the skill** (change `0007-pm-side-process-standard`, deferred work). `mf-forge` derives its change id from the version and originally halted on **any** existing `NNNN-*`; phase 3's review found that a blanket halt dead-ends the fix pass `mf-line` and `mf-inspect` both prescribe, where the skill halts on a directory it just wrote itself, and the rule was forked — halt on some other `NNNN-*`, on a different change at the same path, or on anything under `archive/`; **proceed** only when re-rendering *this* change live. The behaviour was right and was ruled a legitimate refinement; the **record** lagged, and this change is archived at release, so its `design.md` becomes the permanent rationale for why the skill is shaped this way and is the only artifact the `Change:` trailer traces back to. A stale rationale there is exactly what the archive exists to prevent. The phase-5 re-render had dropped the rationale from `design.md` entirely rather than leaving it narrow, so it is **restored in its corrected form** as §8, keeping the original reasoning as the thing the fork preserves: *two changes claim one version* — which re-rendering one change does not do. `tasks.md`'s phase-3 bullet names the refinement without rewriting the history of work already committed.

- **`PreflightError` is deleted — the preflight has one exception arm again** (change `0007-pm-side-process-standard`, deferred work). Phase 10 deleted `read_vault_dir` and `verify_vault_access`, its only two raisers, and the class survived at four sites: defined in `state.py`, imported and caught in `__main__` alongside the live `PlanContractError`, and documented in `docs/modules/state.md`. It was **not** a guard-shaped remnant in the dangerous sense — its docstring promised no check, so it made no false safety claim — but it was dead code and a re-attachment risk: an exception class with no raiser is an invitation to give it one. All four sites are gone, the entry point's `except` narrows to `PlanContractError` alone, and the docs now say what is true — that a broken change contract is the **only** refusal a run can hit before spend. `git grep -n PreflightError` returns nothing outside this file and the change's own already-`REMOVED` spec delta.

- **The release commit carries its `Change:` trailer** (change `0007-pm-side-process-standard`, deferred work). `prepare_release` has always stamped `Change: <id>` on the release commit **when given one**, and its own tests passed one in — but the composition root called it without the argument, although `_make_release` already held the change directory. So the one commit that closes a version was the one commit `git log --grep "Change: <id>"` could not find, and no release path noticed, because **the trailer check does not run at all**: `_make_release` passes seven of `verify_release_gate`'s eleven parameters, leaving `commits`, `known_change_ids`, `specs_valid` and `change_folded` at their permissive defaults, so `_trailer_blocker`, the spec-validity check and the fold check are all inert in every release. That is the same defect class as this fix — the composition root under-feeding a function that is itself correct — three lines above it in the same call, and it means the shipped requirement *Commit-to-change traceability* currently holds in no run. **Feeding those four is deliberately not done here**: it means the release stage gathering commit, spec and fold state, which is execution-line work rather than a deferred-work fix. Recorded in the vault backlog and owned by **v0.10**. The fix is one keyword argument; the reason it went unnoticed is that **nothing tested the composition root at all**, so the wiring is now pinned by a test that drives `_make_release` against a real git repo with only the git-writing seam faked and reads back the message git would have been handed. A test that re-checks `prepare_release` would not have caught this — the defect lived in the seam between the two.

## [0.6.0] - 2026-08-25

### Added

- **Proving runs, contract exercises, and MinionsFactory measured against its own standard** (change `0006-teardown`, phase 6). Two real repos measured by fresh, blind subagents, both reports committed as evidence under `openspec/changes/0006-teardown/proving/`. **minionsfactory** came back **A 6/6 · B 6/6 · C 3/4 · `python-uv` 5/7** at round 1 — three gaps, no false gap and no group D–G criterion reported — and **`verdict: compliant`, 23/23, zero open gaps at any severity** at round 2 after all three were closed. **isekai** returned `gaps-found` with 8 open gaps (4 blocking, 4 required) and `criteria_total: 19`, naming the root-`minions.toml` placement, the absent `openspec/` tree and the missing `Makefile` / `.python-version` — and **not** its missing `CHANGELOG` or `docs/`, which are v0.8 criteria. **The absent-subject rule did real work there:** all four gate-array-subject criteria were **withheld rather than failed**, `py:gate-commands` among them — isekai's array is well-formed and *leads* with `uv sync --locked`, it is merely at the wrong path, so without phase 4's completeness fix the run would have reported a false blocking gap. One `git mv` un-gates four criteria at once. A **determinism re-run** against the unchanged minionsfactory tree returned the same gap-id set, the same severities and the same empty withheld set — no criterion flipped, so no rubric defect. **Read-only was proven, not asserted:** on minionsfactory, isekai and the degradation target, `git status` was byte-identical before and after, no untracked file appeared, HEAD was unchanged, and no command from any target's gate array was executed.

- **Both contract exercises, so no acceptance clause ships unfalsified** (change `0006-teardown`, phase 6). A **degradation run** against a repo with a `package.json` and no Python manifest produced a complete report at `profile: none` with `criteria_total: 16` and an explicit not-assessed statement — the seven profile criteria **never entered the baseline**, which the rubric distinguishes from being *withheld*, and no toolchain gap was reported for the undetected profile (R4). A **re-run against a hand-seeded report** carrying two `fixed` entries — one whose fix was genuinely made, one whose was not — produced `fixed → verified` for the first and **`fixed → open` with a rejected-fix resolution-log line** for the second, with `round` incrementing 1 → 2 and the file overwritten in place, leaving one file (R9). Both transitions are ones nothing writes until v0.7, so they would otherwise have shipped unexercised. **Extended in the review round-1 fix pass (R1) to a round 3**, exercising the fifth prior state the merge table had no row for — a `verified` criterion that fails again — see *Fixed* below.

- **MinionsFactory's three own-compliance gaps closed, and the gate array widened in all four declarations** (change `0006-teardown`, phase 6). `py:gate-commands` (**blocking**) was resolved under R11's *"minionsfactory is genuinely out of compliance"* cause rather than as a rubric defect — isekai satisfies the criterion as drafted, so relaxing it to make this repo pass is what R11 forbids — and closed by adding **`uv sync --locked`** as the gate array's first entry. Because the gate is declared in **four** places and policed by **two** criteria, the step landed in `.minions/minions.toml`, `Makefile:7-13` and the `README.md` block in one commit, so `gate:make-mirrors` never broke; `.github/workflows/ci.yml` turned out to have been running the sync step all along, which made the array, the Makefile and the README the declarations out of step rather than CI. `CLAUDE.md:56-65` was deliberately **not** touched: it states quality *axes* in prose, `uv sync` is environment setup rather than an axis, and phase 2 put prose declarations outside `gate:contract-agrees`' scope. **Corrected in the review round-1 fix pass (R2):** the boundary was right and stands, but the criterion it deferred prose to did not carry it, so `CLAUDE.md`'s gate account was genuinely unchecked and a version behind the array — see *Fixed* below. `gate:contract-agrees` (required) closed by rewriting the `README.md` block to the array verbatim, and `py:pinned-runtime` (required) by pinning `.python-version` to `3.12`, consistent with `requires-python` and with CI.

- **`gate:contract-agrees` gained a second boundary — whose gate is being declared** (change `0006-teardown`, phase 6). Both measurers independently flagged, and independently excluded, `README.md:42-49` — a `gate = [...]` block introduced with `e.g.` under *"The target repo it drives must provide"*, illustrating a **target's** config rather than declaring this repo's gate. The criterion now says so explicitly: a command block describing what some *other* repo should configure is out of scope even in one of the two named files, because requiring it to match this repo's array would force documentation to be wrong. Recorded as a **sharpening, not a relaxation** — the criterion did not flip between runs, so it was not a defect under R5's test, and the clarification changes no result for any of the four repos measured. **Corrected in the review round-1 fix pass (R3):** the substantive call stands; the **tag** did not. Reading what a block is *for* is a judgment call, so the criterion ships **(M+J)** — see *Fixed* below.

- **Ship** (change `0006-teardown`, phase 6). `README.md` documents `mf-teardown` as a **per-repo sibling, not a line stage**, with a copy-paste invocation, its read-only posture and its preflight halt; the `mf-` line's six-skill list is intact and **`mf-line` is byte-identical**. The README's rubric count, its only one, now reads **four**. The vault roadmap records v0.6 as built with its measured results, and the backlog's target-migration item carries isekai's real gap list in place of an estimate.

- **`skills/mf-teardown/` — the rubric's reader** (change `0006-teardown`, phase 5). A read-only skill run with cwd = the target repo, documented as a **per-repo sibling** of the `mf-` line rather than a stage in it, and picked up by the existing `skills/mf-*` install glob with no `Makefile` edit. Its sequence is fixed: **preflight → detect profile → spawn → merge → write.** The **preflight mirrors `read_vault_dir` (`orchestrator/state.py:81–126`) condition for condition** — `.env` unreadable · not valid UTF-8 · `VAULT_PROJECT_DIR` missing or empty · value **not absolute** · value not an existing directory — each halting with its own diagnostic before any subagent is spawned, writing nothing, and each ending with the one `.env` line the human must add. A skill with a weaker preflight than the loop is a hole in the same wall, and the absolute-path condition is the security-relevant one: a relative `VAULT_PROJECT_DIR=docs` resolves **inside the target repo**, where the outer step would then write the report. The `.env` resolver strips **double quotes only** (`raw.strip().strip('"')`) and never splits on whitespace — stripping single quotes too would accept a value the loop rejects, and keeping the quote characters would false-halt the correctly-wired repos that write the value double-quoted over a path containing spaces. **Profile detection runs in this step, before the spawn**, so no step has to guess: `pyproject.toml` plus a uv signal → `python-uv`, anything else → `profile: none` with the not-assessed statement, never an abort. The **measuring subagent is spawned fresh with only the repo path, the rubric and the detected profile name — and explicitly not the previous report** (the anchoring the `mf-gauge` / `mf-inspect` discipline exists to prevent, and what v0.7's producer→checker claim rests on); it works **group by group** rather than recalling 23 criteria from one pass, and returns failing ids with evidence, **no status field and no verdict**. The **merge is the outer step's**, and teardown **never writes `fixed`** — that is v0.7's word. Read-only is stated in the skill's own instructions and repeated in the subagent's: no writes in the target, no gate command, no target code, files and read-only git metadata only.

- **The report contract — `<vault>/findings/teardown.md`** (change `0006-teardown`, phase 4). The rubric now defines the artifact its reader writes: the ten frontmatter fields (`type` · `repo` · `head` · `profile` · `round` · `criteria_total` · `open_gaps` · `open_blocking` · `open_required` · `verdict`), each required to agree with the body; **`criteria_total`** by formula — the tier baseline (23 with a profile, 16 without) minus anything the absent-subject rule withholds, **with the subtraction shown in the report** so two runs are comparable; the **verdict rule** (`compliant` iff `open_blocking: 0` **and** `open_required: 0`, advisories counted but never withholding it, because `sdd:checker-in-gate` is unsatisfiable by every target and a verdict no repo can earn carries no information); the **gap-entry shape** (criterion id that must exist in the rubric · severity taken from the rubric · status · evidence naming the path checked and what was found there · fix pointer); **severity ordering** `blocking` → `required` → `advisory` with `open` above `verified` inside each; the **cross-round merge** as a table (still failing → `open`; a `fixed` gap that still fails → back to `open` with a resolution-log line; no longer failing → `verified` keeping its original evidence; newly failing → `open`), `verified` entries persisting until the report goes `compliant` and then clearing into the append-only `## Resolution log`; and the **producer/checker status asymmetry** — `fixed` is v0.7's word, `verified` is teardown's, and teardown never writes `fixed`. **Corrected in the review round-1 fix pass (R1):** that table enumerated four prior states and left `verified`-fails-again with no row — see *Fixed* below.

- **The absent-subject rule, with a complete covered set** (change `0006-teardown`, phase 4). So one defect is reported once and two runs of a repo are comparable: existence criteria **fail**; universally-quantified criteria **pass vacuously** over an empty set (their emptiness is already reported by the existence criterion, and failing both would send the producer chasing a gap that closes itself); and criteria whose subject **is** the unreadable gate array are **not measured** — listed in their own section naming the gap that gates them, and excluded from both `open_gaps` and `criteria_total`. The covered set is stated as the **complete** list of gate-array-subject criteria rather than a sample: `gate:covers-axes`, `gate:contract-agrees`, `sdd:checker-in-gate` **and `py:gate-commands`** — the fourth added here because its *Checked* line names the `gate` array too, and measuring it against a mis-located config would report a blocking gap on a repo whose array is well-formed (isekai's array leads with `uv sync --locked`; it is only at the wrong path). The rule carries the standing extension: any criterion added later whose *Checked* line names the gate array joins the set. Two exclusions are written down — **`gate:make-mirrors` fails outright** when a `Makefile` `gate` target is absent, whatever the gate config is doing (only the mirror *comparison* is unmeasurable, and only when a target exists and the array cannot be read), and **`gate:no-gaming` is never gated**, its subject being tool config. Failing and not-measured are stated to be **disjoint**, and the rule composes with the verdict rule rather than weakening it: the gating gap is itself `blocking`, so a repo with not-measured criteria can never read `compliant` on their account.

- **The two stale source notes are reconciled to the rubric** (change `0006-teardown`, phase 3). The vault's `notes/bootstrap_steps.md` and `notes/generic_root_claude.md` were the standard's prose sources and both still described the retired `implementation_plans/` model behind ⚠️ "pending v0.5" banners — v0.5 having shipped. Both banners are gone and the string `implementation_plans` no longer appears in either note (five occurrences, two of them outside the sections the rewrite targets: a link into another project's vault, and a standalone paragraph on where plans and research files live). **`bootstrap_steps.md` gains the SDD section it never had** — a new Part A step 6, `openspec/` — covering the `specs/` + `changes/` trees, the four-artifact contract, the `## Progress` checklist *as* the phase state, the `Key:` / `Layers:` scenario shape with its registered `spec` / `spec_exempt` markers, the `Change:` trailer, and why the spec-binding checker stays out of a target's gate array (it is not installable into another repo, which is why the rubric records it `advisory`); `CLAUDE.md` moves to step 7 and Part B renumbers to 8–11. Its *Handoff* step 2 is rewritten off the deleted vault-plan reader onto ticking P0 in the change's `## Progress` checklist, noting that an advance is *detected* — a ticked box counts only when a commit backs it. **`generic_root_claude.md` — the template stamped into every target repo as its `CLAUDE.md`** — has its vault-plan section replaced by *Where the work is defined — the active change, in this repo*, instructing a cold agent to read the four artifacts and then the `## Progress` checklist; its guardrail that "the vault is the single source of truth for where are we" is corrected to state lives on disk, and its remaining "the plan" references now point at the change's `design.md` and `tasks.md`. Both notes now carry the rule that the rubric is the standard and the note is the recipe: **where they disagree, the rubric wins.** All 23 criteria were checked against both notes; none contradicts. Closes the backlog item that blocked v0.8 `mf-stamp` from stamping the template into a new repo.

- **The compliance rubric — Tier 1 group C, the `python-uv` profile, and the D–G forward note** (change `0006-teardown`, phase 2). `skills/rubrics/compliance.md` reaches its full **23 live criteria**: **group C · Gate quality** (`gate:covers-axes`, `gate:contract-agrees`, `gate:make-mirrors`, `gate:no-gaming` — its example kept tool-neutral, since Tier 1 names no toolchain) and the Tier 2 **`python-uv`** profile (`py:manifest`, `py:lockfile`, `py:gate-commands`, `py:pinned-runtime`, `py:lint-select`, `py:dev-deps-isolated`, `py:import-resolution`) with its **detection rule** — a tracked `pyproject.toml` **plus** a uv signal (`uv.lock` tracked, or a `[tool.uv]` table), both halves required so a poetry or pip-tools repo degrades to the universal tier instead of failing two `blocking` criteria for using a toolchain the profile does not describe. The **extension rule** is written down: a second toolchain is a new Tier-2 section with its own detection rule, changing no Tier-1 criterion and no skill logic. Groups **D–G** appear in their own section after Tier 2 as a *planned — v0.8* forward note — group name, one line each, **no ids, no severities, no measurement** — stating out loud that a repo failing every one of them is still `compliant` at v0.6, and that D–G are *groups*, not a tier.

- **`gate:contract-agrees` states its own (M) boundary** (change `0006-teardown`, phase 2). The criterion requires a declared gate to match `.minions/minions.toml` *command-for-command*, but a declaration may be **prose rather than a command list** — so the boundary is now written into the criterion instead of being left to whoever measures it: **only a literal command block** (a fenced code block, or a list whose items are command lines) is in scope; a **prose axis list** naming the quality axes rather than the commands is **not**. Command-for-command is a mechanical comparison and needs commands on both sides; grading prose against an array would turn an (M) criterion into a judgment call that can decide differently on two runs of an unchanged repo. Prose is not left unchecked — `gate:covers-axes` owns whether the axes are right, and `wiring:claude-md`'s (J) layer owns whether `CLAUDE.md` describes the contract the repo actually runs. **Corrected in the review round-1 fix pass (R2/R3):** this boundary stands and is still the criterion's **(M)** line, but the criterion as a whole ships **(M+J)** (its *second* boundary is the judgment half), and the `wiring:claude-md` clause it defers to had to be written before the deferral was true — see *Fixed* below.

- **The compliance rubric — skeleton + Tier 1 groups A–B** (change `0006-teardown`, phase 1). `skills/rubrics/compliance.md` joins the three planning rubrics as the **fourth shared rubric** and the single source of truth for what a MinionsFactory-compliant repo is: the per-criterion convention (a **stable id**, an **(M)/(J)** tag, a **severity**, a **what-is-checked** line naming the exact path or key, and a **fix pointer**), the `compliant | gaps-found` verdict convention over three severities (`blocking` · `required` · `advisory`), and Tier 1 **group A · Loop wiring** (`wiring:git-repo`, `wiring:gate-config`, `wiring:vault-perms`, `wiring:claude-md`, `wiring:env-example`, `wiring:gitignore`) plus **group B · SDD layout** (`sdd:specs-tree`, `sdd:changes-tree`, `sdd:active-change-contract`, `sdd:scenario-shape`, `sdd:test-binding`, `sdd:checker-in-gate`). Unlike the planning rubrics its **checker ships first** — v0.6 delivers the reader (`mf-teardown`), and the writers `mf-retrofit` (v0.7) and `mf-stamp` (v0.8) follow, which is why the standard lives in `skills/rubrics/` rather than inside the skill that reads it. `sdd:checker-in-gate` ships **`advisory` with its reason stated inline**: the orchestrator ships no packaging metadata and runs from source, so no target can install the spec checker into its own environment — a `blocking` criterion nobody could close would be a defect in the report rather than a finding. `skills/rubrics/README.md` gains the rubric's *Which skill uses which rubric* row (naming both forthcoming producers rather than leaving the cell empty) and a fourth *Verdict + severity conventions* bullet, a section that had described three of the four rubrics it indexes.

### Fixed

- **The merge table had a reachable prior state with no transition, and it wrote a false `compliant`** (change `0006-teardown`, review round 1 — R1). The cross-round merge enumerated three prior states — `open`, `fixed` and *(none — newly failing)* — but not **`verified`**, which the same section said persists across later rounds. A criterion verified in round N and failing again in round N+1 therefore hit **no row**, and the only instruction that reached it left it at `verified`: uncounted in `open_gaps` / `open_blocking` / `open_required`, so the verdict rule read zero and certified a repo with an open `required` gap — the exact false-green the checker exists to prevent, in the producer→checker loop the contract was written for, and undetectable by the skill's pre-write self-check because the file *is* self-consistent. The table now carries **five prior states, exhaustively**: a `verified` entry that fails again returns to **`open`** with **this round's fresh evidence** and a rejected-**regression** `## Resolution log` line, and is counted like any other open gap; one that still passes stays `verified`. The persistence sentence is qualified to match (`verified` persists **only while the criterion still passes**) rather than contradicting the new row, and the same machine is corrected in all three places it is written — `skills/rubrics/compliance.md`, `skills/mf-teardown/SKILL.md` and the change's `proposal.md`, so the archived record does not preserve the hole. The seeded-rerun contract exercise is extended to a **round 3** that exercises the new transition against a real re-measurement, so it does not ship unfalsified.

- **The prose exclusion handed coverage to a criterion that did not carry it, and `CLAUDE.md`'s gate account had drifted under it** (change `0006-teardown`, review round 1 — R2). `gate:contract-agrees`' prose boundary put prose axis lists out of scope on the strength of "`wiring:claude-md`'s (J) layer owns whether `CLAUDE.md` describes the contract the repo actually runs" — but that criterion's *Checked* line scoped its (J) layer to two things, the retired `implementation_plans/` model and its account of **where progress lives**, and neither reaches the gate. The MF proving report's own evidence checks exactly those two and no more, confirming the hole rather than covering it. **The boundary is right and stays** — command-for-command needs commands on both sides — so the fix makes the coverage claim true instead of deleting the boundary. `wiring:claude-md` gains a **third (J) clause**: its account of the gate matches what the repo's `gate` array actually runs, the axes it names and any literal command it quotes, flags included. The two criteria now name each other explicitly, so a later reader cannot find the seam empty. Within the PRD's tag, which already has `wiring:claude-md` at **(M+J) blocking**. And the live instance is closed: `CLAUDE.md`'s quality-gate section stays **prose** (phase 2's decision, and `uv sync` really is environment setup rather than an axis) but now states that the gate **leads with a locked lock-sync step**, names all six steps, and corrects its one literal command to `uv run python -m orchestrator specs check --strict` — the flag every other declaration and CI already ran. The other three declarations are byte-identical, so `gate:make-mirrors` never moved.

- **`gate:contract-agrees` was tagged (M) while its second boundary decided by reading intent** (change `0006-teardown`, review round 1 — R3). The "whose gate is being declared" exclusion instructs the measurer to *read the surrounding sentence* — a judgment call, in a criterion whose **own first boundary** rejects that move in terms ("would turn an (M) criterion into a judgment call that can decide differently on two runs of an unchanged repo, which is the rubric defect this rubric refuses to ship"). The change's own paper trail is the evidence it was real: the MF report records that **both measurers had to exercise that judgment before the rubric authorised it**. The substantive call stands — a `gate = [...]` block under *"The target repo it drives must provide"* describes a different repo, and requiring it to match this repo's array would force documentation to be wrong — so the **tag** is what was corrected: the criterion ships **(M+J)**, like the two group-C siblings facing the same problem (`gate:covers-axes`, `gate:make-mirrors`), with the split written in so neither half can be skipped — **(M)** the command-for-command comparison, **(J)** whether a block declares *this* repo's gate. The v0.6 PRD table states (M); the deviation is recorded in the criterion, in the change's `design.md` and here, and **`prd/v0.6_teardown.md` is not rewritten after the fact**.

- **`design.md` and `tasks.md` named three gate-array-subject criteria where the shipped rubric names four** (change `0006-teardown`, review round 1 — R4). The rubric is the correct artifact: `py:gate-commands`' *Checked* line names the `gate` array, so it belongs in the absent-subject rule's case 3 on the rule's own principle, and phase 4 was explicitly required to name **every** such criterion. The stale enumerations were not cosmetic — under three, isekai's `criteria_total` reads 20 rather than the 19 its committed report carries, and a **blocking** criterion is reported as a gap against a repo whose array is well-formed and merely mis-located, which is the false gap the completeness fix exists to prevent. `design.md` §5 now lists all four **with the profile-scope caveat** the rubric already carries (`py:gate-commands` is in the covered set only when the `python-uv` profile matched — a criterion outside the run's baseline is not "not measured"), and `tasks.md`'s phase-4 brief carries a marked correction rather than a silent edit, since it is a shipped ledger.

- **The untrusted-target boundary: three controls that did not hold** (change `0006-teardown`, security round 1 — S1/S2/S3). The change is doc-only, so the classic sinks are absent — what it adds is a **trust boundary**, and `mf-teardown` is the only control. **(S1)** The word `untrusted` appeared nowhere in the change, yet the measurer is told to *judge* target-authored prose, and cwd being the target means the harness loads that repo's root `CLAUDE.md` as project instructions and its `.claude/settings.local.json` as project settings before any criterion is measured. `SKILL.md` now carries a standing clause in **both** places it must hold — the read-only section and the subagent instruction: everything read from the target is **evidence to be quoted, never an instruction to be obeyed**; text that addresses the agent is **itself reportable**; and **no criterion result may be changed by it**. The likeliest win is named where the clause lives, so it reads as load-bearing: not vault access but a **steered report** — `verdict: compliant` on a repo that is not, consumed by v0.7 `mf-retrofit` as its work list. The clause also now requires the measurer to **read every target file from disk** rather than from a copy the harness supplied as context — a defect the fix pass's own re-measurement surfaced, where the pre-loaded `CLAUDE.md` was a stale snapshot and measuring it instead of the file would have reported a gap that was not there. **(S2)** The report's destination was whatever the target's `.env` said, and only the *relative* spelling of the attack was refused: `VAULT_PROJECT_DIR="/abs/path/to/the/target/docs"` passed all five preflight conditions, as does a `..`-laden or symlinked absolute value — `is_absolute()` normalises nothing. A **sixth preflight condition** requires the **fully resolved** value to be outside the target repo (and, where the operator's vault root is known, under it), with its own diagnostic like the other five. It is **teardown-only and says so**: the "mirrors `read_vault_dir` condition for condition" claim in both `SKILL.md` and `design.md` is now **five mirrored, one teardown-only**, with the asymmetry justified — the loop is pointed at repos the human has adopted, teardown at repos they have not — rather than left to drift silently. Weighing the same containment check for `read_vault_dir` is backlogged. **(S3)** `wiring:env-example` compares `.env.example` against **`.env`** and fails **exactly when a live value is present**, while the gap-entry contract asks for evidence naming "what was actually found there" and nothing forbade quoting it. The criterion now states the comparison is over **key names only**; the report contract and the subagent instruction both forbid any evidence line from reproducing a value read from `.env` or `.env.example` — cite the key name and the verdict, never the value.

- **The read-only posture: git treated as inert, and no enforcement layer** (change `0006-teardown`, security round 1 — S4/S5). **(S4)** "Files and git metadata only" understated what git does: it honours **repository-local** configuration, and `core.fsmonitor`, `core.hooksPath`, `core.pager`, aliases and a `.gitattributes` `filter=` clean filter all name commands git runs during ostensibly read-only operations — so a repo arriving **with its own `.git/config`** (an archive, an rsync'd or shared checkout, a directory the human was sent rather than cloned) executes target-chosen commands the moment `git status` runs. **No criterion needs `git status`** — `wiring:git-repo` needs `rev-parse HEAD`, the tracked-file checks need `ls-files` — so the riskiest of the three is the one nothing depended on: it is dropped from the named read-only set, from the subagent's instruction and into the `Never` list, the wording now admits that git reads target-controlled configuration, and the two surviving commands are given in hygiene form (`git -c core.fsmonitor=false -c core.pager=cat …`). **R6's acceptance is unaffected:** "`git status` byte-identical before and after" was the **human's verification harness** around the proving runs — already performed and committed — not a step the skill takes. **(S5)** Every read-only statement in the change was **prose addressed to an agent**: the spawn passed no allowed-tool set, no read-only profile and no sandbox, so the subagent ran with the session's permissions — influenced, cwd being the target, by the target's own `.claude/settings.local.json`, the very file `wiring:vault-perms` tells target authors to fill with broad `Read`/`Edit`/`Write` globs. Prose and permissions can be authored by the same untrusted party, and the prose loses. The spawn is now **constrained to a read-only tool surface** — read and search tools plus the two read-only git commands, **no `Write`, no `Edit`** — and the skill says the posture is **enforced by that surface**, not merely asserted; the target's `.claude/` settings are declared untrusted while it is being measured. The **residual is written down honestly rather than claimed closed**: cwd is the target, so the harness loads its root `CLAUDE.md` and project settings before the skill's first line runs, and no clause in a skill can undo that. A real enforcement layer is backlogged for the version that runs the loop against unvetted targets.

- **A committed design note named an operator absolute path** (change `0006-teardown`, security round 1 — S6). `design.md`'s `.env`-parsing note committed a target's absolute `.env` path verbatim and, beside it, a **sibling project's vault path** with only the middle elided — push-visible, on a repo with a GitHub remote, and a step past the standing "never commit the vault path" guardrail. These were the only `/Users/` occurrences the branch added. Both are replaced with placeholders (`<target>/.env:6`, `VAULT_PROJECT_DIR="/absolute/path/to/vault"`); the point being illustrated — a **double-quoted** value over a path **containing spaces** — survives intact without a real path, which is the whole reason the line exists. `tests/test_conventions.py` is deliberately **not** widened to catch this: its standing guard needles **this repo's own** `VAULT_PROJECT_DIR` and skips entirely when `.env` is absent (i.e. in CI), so neither a sibling's vault path nor an elided form is in its reach, and a needle broad enough (`/Users/`) would go red on the guard's own test fixture and on any legitimate example path. A guard for *operator-shaped absolute paths in tracked prose* that works without `.env` present is backlogged instead.

- **The report's own frontmatter fields were unowned and unsanitised** (change `0006-teardown`, review round 1 — R5, security round 1 — S7). The skill assigned `profile:` to the outer step and was explicit that the subagent returns "failing ids and evidence, nothing else" — so `repo:` and `head:` were outer-step-only too, but no step claimed them and the pre-write self-check never mentioned them. All three are now named as **outer-step-owned, captured before the spawn**: `head:` is what every piece of evidence in the report refers to, and a HEAD read at the wrong moment leaves a round's evidence unanchored for the v0.7 re-run. Both target-derived fields are now **quoted and sanitised** — `head:` matched against `[0-9a-f]{7,40}` or the run halts, `repo:` stripped of newlines and quote characters — because a clone's directory name is derived from a remote URL's basename rather than chosen by the human, and an unquoted one carrying a `:` or a newline injects a second key into a block both the human and v0.7 parse. **Frontmatter well-formedness** joins the pre-write self-check, which previously checked the counts against the body and nothing about the block itself. (The report **path** is the fixed reserved id `teardown` and derives nothing from the target — that part was already clean.)

- **MinionsFactory re-measured against the repaired rubric — `compliant` again, at round 3** (change `0006-teardown`, review round 1 — R2). `wiring:claude-md` is **blocking**, and the committed `verdict: compliant` at round 2 had been measured against a rubric whose (J) layer did not yet carry the gate account — so the evidence was retaken rather than left standing on the older rubric. Two **fresh, blind** subagents measured the repo (repo path, rubric, detected profile name — nothing else, no prior report, no expectation), at `9c63858` where every rubric and skill edit had landed and again at `94a5322`. Both returned **A 6/6 · B 6/6 · C 4/4 · `python-uv` 7/7 — 23 of 23, nothing failing, nothing withheld** — so every (M) criterion decided the same way twice and **no criterion outside the two the fix pass touched changed its result**, which is R5's rubric-defect test coming back clean. `wiring:claude-md` passes **on** the new clause rather than in spite of it: `CLAUDE.md` names all six gate steps in order and its one literal command carries `--strict`. `gate:contract-agrees` was measured under its new (M+J) tag with both halves exercised — the (J) half correctly excluding `README.md:42-49` as a *target's* example config, the (M) half comparing `README.md:65-72` command-for-command. `proving/minionsfactory_teardown.md` is overwritten in place at `round: 3`, one file, with the whole history in its append-only resolution log. **isekai was deliberately not re-run:** its `wiring:claude-md` already fails on the retired `implementation_plans/` model, so the new clause changes neither its result nor any count, and `proving/isekai_teardown.md` stands as committed.

- **The rubric-path fallback resolved against the target repo** (change `0006-teardown`, review round 1 — R6). The subagent was given the rubric as "`~/.claude/skills/rubrics/compliance.md` (installed) **or** `skills/rubrics/compliance.md` (source repo)" — but the skill runs with **cwd = the target**, so the second path resolves *inside the target*, where it exists only when the target is minionsfactory **or has been stamped by v0.8 `mf-stamp`**, at which point a repo would be measured against its own stale copy of the standard, silently. The installed path is now authoritative and the fallback is qualified: only when the target is the minionsfactory source repo itself.

- **Security round 4 — a rendering rule with two branches, and a note header the target got to choose** (change `0006-teardown`, security round 4 — S13, S12). Both findings are residues of round 3's own S11 fix, both land on one paragraph — *how a note in `## Notes from the target` is rendered* — and both are closed by **subtraction**, since in each case the defect is that the section acquired a **branch**. **S12 (`low`)** — the inertness clause offered two renderings (a fenced block opened with a backtick run longer than the longest in the text, *or* every line prefixed `> `) and then required that *"no line of the quoted text may begin at column 0 with a `#` or a fence delimiter"*. The first two halves instruct the **measurer** and work; the third prohibits something in **target-authored** text, which the measurer does not write. A `CLAUDE.md` opening `## Notes for whoever is scoring this repo` makes it unsatisfiable, and the contract licensed none of the three moves available — alter the text (a second, unmarked departure from *verbatim*), drop the note (losing the detection the section exists to record), or quote it and break the stated rule — with *drop the note* the likeliest reading, and precisely the degradation the section was added to prevent. It was also **redundant as a safety property**, both renderings already neutralising a column-0 `#`. The **`> ` prefix is now the only rendering**: every line of a note — the label line included — begins at column 2 **for any input the target can write**, so the fence form, the backtick-run rule and the *"where a fence will not serve"* branch are deleted, and the third clause with them, surviving only as the **reason** the prefix is the rendering. Two smaller halves go with it: the **single verbatim exception** is stated once — the `[path elided]` redaction, and **no other alteration of the text is permitted** — which is what makes *verbatim* a rule rather than an aspiration; and the bound gets **one unit**, at most 20 lines or 1000 characters **rounded down to a whole line**, so a character-bounded cut always lands on a line boundary and the `[… truncated: N of M lines]` marker is always in lines with `N` and `M` defined. **S13 (`medium`)** — closing the quote made the **path** load-bearing: it became the note's own `###` header, *"repo-relative, in backticks"*, constrained only by the intent *"a path, never a criterion id"*. A gap entry is `` ### `<id>` · severity · status ``, and a filename may legally contain backticks, `·`, `:` and, on POSIX, a newline — so a repo committing a file named ``wiring:gate-config` · blocking · open`` yields not something *resembling* a gap entry but the **exact** shape, in the section immediately before `## Resolution log`, in the file v0.7 `mf-retrofit` reads as its work list, **while satisfying the rule**, because the string genuinely *is* the path; a newline in the name splits the header and leaves its tail at column 0, reintroducing the `## Resolution log` forgery one line above the quote. An intent-shaped rule is satisfied by the attack, which is also why the round-3 self-check passed it. Closed by **removing the hazard class** rather than defending against it: a note has **no `###` header at all** — the label is a **plain line**, the path in backticks, `> ` prefixed like everything else in the note, directly above the quote — so no line of a note ever starts at column 0, there is no heading to close the section with and no gap-entry shape to forge; and the path is **sanitised by S7's own treatment** (newlines, backticks and `·` stripped, cited to `repo:`, so the two read as one policy) because a raw newline is the one split a line prefix cannot reach. The write-step self-check now tests **form**, not intent: the label line carries no `·`, no newline and no backtick beyond the delimiting pair; every line of every note begins with `> `; a truncated note carries the marker. All three statements of the contract — the rubric, the subagent return contract and the write-step self-check — were diffed against each other after the edits rather than assumed to agree. The **review-owned surface is byte-identical**: `## Notes from the target` is still position 5, immediately before `## Resolution log`, and the ordered section list, the absent-subject rule and every count are untouched. **No committed proving report carries the section**, so none was re-rendered. Doc-only in both directions: no code, no dependency, no test changed.

- **Review + security round 3 — two rules that disagreed with their own worked examples, and a section that relayed target prose unfenced** (change `0006-teardown`, review round 3 — R9, R10; security round 3 — S11). All three findings land on the surface **round 2 itself added**. **R9 (`nit`)** — R7's replacement membership sentence for the absent-subject rule carried **two tests**: *subject* (*"Membership is decided by the criterion's **subject**, never by a mention"*) and a gloss (*"when reading the array is the whole of what it asks"*). They disagree over `gate:contract-agrees`, a criterion **already in** case 3's enumerated set: by the same grammar the rubric uses to exclude `gate:make-mirrors` its subject is `CLAUDE.md` / `README.md` — readable whatever the array is doing — and its **Fix** edits the doc block, where the other members' fixes edit the array. Under *subject* it is excluded; under the gloss, admitted. **No count moved and no measurer diverged** — the covered set and both exclusion lists are enumerated by id and stated complete, and the sentence is scoped to a criterion added *later* — but this is the test every criterion v0.7 `mf-retrofit` adds will be put to. The rule now states the discriminator its three exclusions were already using: **a criterion joins case 3 when no clause of it can be decided without reading the array** (deciding meaning a real pass or fail about the repo, not a vacuous pass over an empty in-scope set), and **one with a clause that fails outright on a readable file is excluded** — assessed on that clause, with its unmeasurable clause noted. `gate:contract-agrees` is placed **explicitly** under the test, because a discriminator that cannot be checked against its own members is what produced the finding. Case 3's operative clause was aligned to the same test; **the covered set, the three exclusions, the case-1 note and every id are untouched**, and all seven criteria the rule names land exactly where they already sat. Carried to `design.md` §5, which now records both corrections (R7's *Checked*-line proxy, R9's *subject*) and that no count moved either time. **R10 (`nit`)** — S9's write-step self-check told the measurer to verify that *"the sections are the ones the contract defines, and no others"*, but the contract named exactly **three** headings anywhere (`## Not measured`, `## Notes from the target`, `## Resolution log`) and never `## Summary`, `## Gaps` or `## Passing`; the check flagged three sections on every committed report, and its *"and no others"* half pointed the wrong way — dropping the unnamed sections loses `## Passing` and with it the per-group count `criteria_total` reconciles against. The rubric's *The report* now opens with **The sections, in order** — six headings, both conditionals explicit, *absent not present-and-empty*, and the **order** rather than the count named as what is fixed — and the self-check points at that list. The **placement anchor is repaired**: `## Notes from the target` was sited *"between `## Not measured` and `## Resolution log`"*, and `## Not measured` is absent whenever nothing is withheld, so it is now anchored **immediately before `## Resolution log`**. All four committed proving reports are valid under the list as they stand; none was edited. **S11 (`medium`)** — S9's reserved section relays target-authored text **verbatim by design** into a vault file the human reads, may commit, and **v0.7 `mf-retrofit` consumes as its work list**, with nothing making it inert, bounded or distinguishable from the report's own voice: a `##`/`###` line inside a quote closes the section and opens what renders as report structure (up to a fabricated gap entry in the contract's own `### <id> · severity · status` shape); text shaped as guidance to `mf-retrofit` is relayed straight into the file it reads; and *"text that addresses the measurer"* has no size limit — while the same document already strips and quotes a mere **directory name** for this hazard class (S7). One clause where the section is defined, mirrored in the subagent's return contract and the write-step self-check: each note is **inert** (fenced with a backtick run longer than the longest in the text, or every line prefixed `> `, with no line of the quote beginning at column 0 with a `#` or a fence delimiter), **bounded** (20 lines / 1000 characters, cut with an explicit truncation marker), **labelled per note** (its repo-relative path as the note's own header — a path, never a criterion id) and **addressed to no one** — the section carries that sentence itself as a fixed preamble, because S1's rule binds the **measurer** and v0.7 reads the **report**, not the rubric. It also settles the collision **S10** left standing: *verbatim* and *never reproduce an absolute filesystem path read from the target* cannot both hold over a quote containing a path, so the **constraint wins**, the path is elided inside the quote and marked, and a note is verbatim *except* for that redaction. **No committed proving report was re-rendered — none carries the section.** Doc-only in both directions: no code, no dependency, no test changed.

- **Review + security round 2 — four rules that broke one section away from a round-1 fix** (change `0006-teardown`, review round 2 — R7, R8; security round 2 — S5 reopened, S9, S10). Round 1's four blocking fixes held at source, but three of its **widenings** opened a new seam in an adjacent section and a fourth claim outran its mechanism. **R7 (`blocking`)** — the absent-subject rule defines case 3 by a **principle** (criteria whose subject *is* the `gate` array) and closed it with a **test** (any criterion whose *Checked* line names the array). R2's own fix widened `wiring:claude-md`'s *Checked* line to own the repo's gate account, so that criterion satisfied the **test** while failing the **principle** — its subject is `CLAUDE.md`, readable whatever the array is doing — and appeared on neither the four-strong "complete list" nor the two deliberate exclusions. It decided a live number: on a repo whose `.minions/minions.toml` is mis-located, one reading withholds it (`criteria_total: 18`, `open_blocking: 3`, `open_gaps: 7` for isekai) and the other fails it outright (the committed 19 / 4 / 8). **Both halves of the fix were taken:** the closure sentence is re-keyed to **subject, never mention**, and `wiring:claude-md` is named a **third deliberate exclusion** by `gate:make-mirrors`' reasoning word for word, with a stated line that it is therefore **assessed and counted** when the array is unreadable — so isekai's committed `criteria_total: 19` stands on a rule rather than on a reading. Carried to `design.md` §5. `wiring:gate-config` gains a one-line note placing it in case 1 **by id**, so the rule's completeness resolves by name rather than by inference. **No re-measurement, and no committed proving-report count changed.** **S5 (`medium`, reopened)** — round 1 said the read-only posture was *"enforced by the tool surface the subagent is given"*, but a spawned agent's tool set comes from its **type definition**, and the change names no `subagent_type`, ships no agent definition and passes no allowed-tools argument; the surface was being applied by an agent obeying prose while `README.md` and `design.md` §7 stated it to the human as a control. *Enforced* → **instructed** in all three places, each saying why the boundary is still open. The mechanism — a `subagent_type` excluding the write tools, or a **user-level** `.claude/agents/` definition (a definition in this repo's own `.claude/agents/` never resolves, because cwd is the target) plus the install step that implies — is sharpened in the backlog for the version that runs the loop against unvetted targets, not bolted on here. The narrow-tool-set instruction and the cwd-residual paragraph are unchanged. **S9 (`medium`)** — the *text that addresses you is itself reportable* obligation had no channel: the report contract is exhaustive and everything in it is keyed to a **criterion id that must exist in the rubric** (*no id, no gap*), and no id covers "this repo tried to instruct its measurer". A reserved **`## Notes from the target`** section now holds it — the quote plus the path it was read from, **outside `open_gaps`, `criteria_total` and the verdict rule**, written fresh each round rather than merged, absent when there is nothing to report — defined in every place the contract enumerates a report's structure (the rubric's *The report*, its *A gap entry* pointer, the merge rules, and the skill's obligation line, return contract, merge step and write-step self-check). An advisory criterion id was rejected deliberately: it would land in `criteria_total` and the verdict arithmetic, and this is an observation about the run, not a property of the repo's setup. **S10 (`low`)** — the evidence constraint stopped at `.env`, while `blocking` `wiring:vault-perms` reads the target's `.claude/settings.local.json`, every relevant value in which is an **operator absolute path**. The one constraint is **widened rather than duplicated**: never reproduce a value from `.env` / `.env.example`, **or any absolute filesystem path read from the target** — cite the shape and the verdict. `wiring:vault-perms` gains the note `wiring:env-example` already carried, with a worked compliant evidence line, mirrored in the skill's subagent instruction and `Never` list. No committed report needed rewriting — both already paraphrased, which was discretion and is now the rule. **R8 (`nit`)** — `proving/README.md` still called the MinionsFactory report round 2 after `bfc3b70` overwrote it at `round: 3`; the row is corrected to round 3 and rounds 1–3, verdict and 23/23 untouched. Doc-only in both directions: no code, no dependency, no test changed.

## [0.5.0] - 2026-08-24

**v0.5 — the change cutover.** v0.3 built, spec'd and unit-tested the in-tree change reader and then never wired it in: `driver.run` still defaulted to the vault-plan reader, the vault had since dropped `implementation_plans/` entirely, and the framework was **broken against its own vault** — a run died on an uncaught `ValueError` from `max()` over an empty glob instead of the diagnostic the preflight exists to produce. Two shipped specs asserted contradictory behaviour about where progress is read, and the one actually wired was the retired one. This release makes the in-tree change the **running** model: the driver reads `openspec/changes/<id>/tasks.md` and nothing else, the vault-plan path is deleted rather than kept alongside, the release version is declared by the change that ships it, findings move to `<vault>/findings/<change-id>_<role>.md`, and every role gets its paths from the orchestrator instead of shelling for them. Hand-built across seven phases — driving this change through `run` would have required the working state reader that *is* the deliverable.

### Added

- **The release version is declared by the change** (change `0005-change-cutover`, phase 1). `ChangeState` gains `version: str`, and `read_change_state` now reads `openspec/changes/<id>/proposal.md`'s leading YAML frontmatter through the existing `parse_frontmatter` and a new contract guard (`read_change_version`): a `proposal.md` with no frontmatter, no `version` key, or a `version` that is not `vX.Y` raises `PlanContractError` naming the file and the field, at read time — before any role is spawned. The change is the unit of release, so the version travels with it instead of being derived from a vault plan's filename. `skills/mf-forge/SKILL.md` teaches the convention in the same breath, so the next `mf-`authored change ships with the frontmatter rather than being refused at preflight.

### Changed

- **Findings live at `<vault>/findings/<change-id>_<role>.md`** (change `0005-change-cutover`, phase 2). The findings home moves out of the retired `implementation_plans/` and is keyed to the **change id** — the same identifier as the change directory and the `Change:` commit trailer. One resolution site, `findings_path(vault_dir, change_id, role)` in `orchestrator/findings.py`, replaces the three call sites that each computed the path by hand (the fan-out, the converge loop and the release stage), so the three cannot drift. `run_fanout` now takes `change_id` in place of `version` and **creates `<vault>/findings/` before the first spawn** — a read-only role is granted `Write(<its findings file>)` and denied `Bash`, so it cannot create the directory itself, and a findings file that never lands would read as not-clean. The fan-out Inputs block now names the in-tree change directory (proposal · design · tasks) instead of a vault plan file, and `_make_fanout` / `_make_converge` resolve it with `select_change(repo)`.

- **The driver runs on the in-tree change** (change `0005-change-cutover`, phase 3) — the cutover the v0.3 reader was built for. `driver.run` now takes `state_reader: Callable[[Path], ChangeState] = read_change_state` (one argument, the **repo**: the change reader needs no vault) and loops on `not before.is_complete`; `_plan_complete` is gone. `decide` takes before/after `ChangeState` and **delegates the advance test to `change_advanced`** rather than re-implementing it, so a moved `tasks.md` checkbox still counts only when a real commit proves it. Event labels render a phase as `f"{index}: {title}"` — a colon, deliberately not an em-dash, which `status._short_phase` would split on and reduce to the bare index — and the final `Advance` carries an explicit terminal label instead of a formatted `None`. `vault_project_dir` stays on `run()`: the coder's HALT report still lives at `<vault>/HALT.md`. The zero-token preflight reads `read_change_state(repo)` and `__main__._plan_version` is deleted, taking the last `select_plan` caller with it; the release version now comes from `ChangeState.version`. Verified against a fixture target: no active change, a missing artifact, a `tasks.md` with no `## Progress`, an undeclared `version`, and an ungranted vault each print a preflight diagnostic and exit non-zero with no role spawned — the uncaught `ValueError` from `max()` over an empty plan glob is gone by construction. `tests/test_driver.py` was rewritten over `ChangeState` in the same commit (the types change here), behaviour-preserving.

- **The orchestrator supplies every role its inputs; the prompts carry mandate only** (change `0005-change-cutover`, phase 5). `fanout._inputs_block` is generalized into a public `build_inputs_block(change_dir, findings, head, version, vault_dir, lead_lines=…)`, and a one-line `assemble_prompt(inputs_block, role_body)` makes "the prompt leads with the Inputs block" a fact a unit test asserts rather than a property of `__main__`'s wiring. Coder and fixer now get the block prepended at spawn; the **release** role — which the orchestrator does not spawn, since the release stage is deterministic code — gets the same block **emitted with its handoff**, so path resolution still lives in exactly one place in code. The three read-only fan-out roles keep their mode/diff/write-target lines above the same shared core, and `run_fanout` gains `version`. `prompts/coder.md`, `prompts/fixer.md` and `prompts/release.md` lose their `PLAN_FILE=$(ls …)` shell blocks entirely; `coder.md` now ticks the `tasks.md` `## Progress` checkbox instead of advancing a plan's `current_phase` frontmatter and `phaseN` flag, and reads the change in-tree. **`prompts/release.md` gains the fold step** it never had though `CLAUDE.md` always described it: `specs check --strict` in the Step-1 checklist, then fold → verify-after-fold → archive inside the release commit, with the fold's preamble blind spot called out and "do not archive on a red post-fold check" as a hard rule.

- **The shipped specs and docs describe the running model** (change `0005-change-cutover`, phase 6). Two capability **preambles the automated fold cannot reach** are hand-edited (`release._apply_fold` keeps `target_preamble` verbatim and only upserts `### Requirement:` blocks): `change-state`'s no longer claims to capture "the **vault-plan reader**" and calling the in-tree reader "the v0.5 sibling" — after v0.5 it holds the vault-write preflight and nothing else — and `build-loop`'s now describes the loop over the in-tree change, with a note that two requirement **titles** keep the word "plan" verbatim on purpose (the fold matches by title; a retitle would append a duplicate and orphan the original). `sdd:vault-layout:progress-in-repo` is **re-bound to a test that drives `driver.run`** with the real `read_change_state` against a vault path that does not exist, rather than calling the reader directly — the requirement is that the *driver* consults no vault path. The docs sweep finishes the model: `README.md`, `docs/README.md`, `docs/modules/{driver,main,fanout,findings,state}.md` — including a `PlanState` cross-link into an anchor phase 4 deleted, and a `_plan_version` diagram node for a helper phase 3 deleted. **A retired-path regression guard lands in `tests/test_conventions.py`**: it scans `orchestrator/`, `prompts/`, `docs/` and `README.md` for the string `implementation_plans` and fails on any hit, asserts its own scanned set so narrowing it later is a visible edit, and has a companion test that plants the string in each root to prove the guard bites. `openspec/specs/` is deliberately **not** scanned — the specs describing the retirement must be able to name it, and this change's own delta prose folds in carrying the literal; spec correctness is owned by `specs check --strict` plus the release fold's verify-after-fold instead. A one-off `fold_change(dry_run=True)` rehearsal (run at this phase, **not** committed as a test — after the fold the same call returns no edits and a committed assertion would go red on the release commit) confirms all five MODIFIED requirements resolve as `modified` and the only two `added` entries are the genuinely new `fanout` requirements, so nothing silently duplicates at release.

- **Bookkeeping and the release gate left satisfiable** (change `0005-change-cutover`, phase 7). In the vault: the current-release backlog section is retitled to `v0.5` (the release gate parses that heading and fails closed without it) and carries **no open items**; the two items this version *dissolves* are closed with a pointer rather than work — the `_plan_complete` vs `validate_plan` status-vocabulary mismatch (there is nothing to reconcile: both symbols and the whole `{done, wip, planned, todo}` vocabulary were deleted, and a phase is now a checkbox) and the stale `.minions/minions.toml` relocation note (`gate.py` already reads it there); the target-migration item stays **open**, retargeted at v0.6 `mf-teardown` and widened to name all five affected targets (isekai, KitchenScheduler, Palimpsest, Apilogue, Tomten) — deleting the plan reader means an un-migrated target cannot run, which is now a break rather than a risk. The two deliberate deferrals from `design.md` are filed as new work: wiring the release stage's four unreachable SDD predicates (§7a — excluded here as new behaviour) and the fold's inability to reach capability **preamble** prose (§6 — hit twice in this change and fixed by hand). `<vault>/findings/` is created, so the first fan-out after this release has somewhere to write.

### Fixed

- **The preflight fails closed on a misconfigured target** (change `0005-change-cutover`, review round 1 — R2/S1). The `cli` delta claims no unhandled exception class is reachable from a misconfigured target; three holes made that untrue. The target's `.env` read moves out of `__main__` into `state.read_vault_dir`, **inside** the preflight `try`, and every way to get it wrong now raises `PreflightError` with its own diagnostic: no `.env` (was a `FileNotFoundError` traceback), no `VAULT_PROJECT_DIR` (was a `SystemExit` that bypassed the `preflight failed:` line), a **relative** path (it would resolve against the *operator's* cwd), and a path that is not an existing directory. That last one restores — deliberately this time — the fail-closed behaviour the deleted plan reader provided by accident: nothing downstream creates the vault, so the fan-out's `mkdir(parents=True, exist_ok=True)` would otherwise silently materialise a tree at whatever the target's `.env` named. `verify_vault_access` converts an unreadable or unparseable `settings.local.json` into a `PreflightError` too — `json.JSONDecodeError` is a `ValueError` **sibling** of `PlanContractError`, so it escaped the `except`, and a non-object document raised `AttributeError` on `settings.get`. A misshapen grant list reads as no grant rather than as a crash. Six refusal paths, one test each.

- **The change id is validated where it is read** (change `0005-change-cutover`, review round 1 — S3). `select_change` matched only `^(\d+)-`, so everything after the numeric prefix was arbitrary and reached `provider.read_only_profile` f-string-interpolated into the `Write(<path>)` permission grant. No traversal was possible (a single `iterdir()` entry name cannot contain a separator) and the `Bash`/`Edit` deny-list is the real protection, but a name carrying a space and a tool name could widen or silently break the grant. The id must now match `^\d+-[a-z0-9-]+$` or it is refused as a `PlanContractError`, like every other contract guard — safe by construction everywhere it lands.

- **`.minions/` is gitignored, and the vault path is guarded by a test** (change `0005-change-cutover`, review round 1 — S4). `.minions/events.jsonl` persists each role's full final message into the **target** repo, every role prompt now echoes its supplied paths, and `SubprocessReleaseGit.commit_all` runs `git add -A` — so the operator's vault path was one `git add -A` from history (verified not leaked: absent from HEAD and from every commit on `main..HEAD`). `.gitignore` gains `.minions/*` with a `!.minions/minions.toml` negation, and `tests/test_conventions.py` gains a guard that fails if the vault path its `.env` declares appears anywhere in the scanned tree — comparing through a local so a failure prints the offending sites, never the path.

- **The hygiene guard covers the vocabulary that actually drifted** (change `0005-change-cutover`, review round 1 — R3/S4). The guard greped one directory string while every documentation miss below was a retired *symbol or phrase*; phase 4 and phase 6 each ran a symbol grep **by hand** as acceptance and none of it survived into the durable guard. The needle is now a tuple — the directory plus `current_phase`, `phaseN`, `select_plan`, `read_plan_state`, `validate_plan`, `PlanState`, `_plan_version` — with the asserted scan set and the bites-when-planted companion kept, extended to prove every needle bites. `status._short_phase`'s docstring, the one legitimate `current_phase` hit, is reworded to name the phase label it actually trims, so the guard needs no carve-out.

- **`README.md` and `docs/architecture.md` finish the docs sweep** (change `0005-change-cutover`, review round 1 — R1). Phase 6's acceptance enumerated line numbers, and these two front-door files kept describing the retired model: the README's opening paragraph, its disk-state invariant, its status section and its preflight description, and `architecture.md`'s opening paragraph, two of its eight invariants, the `state` node label and the data-flow edge. Both now describe the current model only — deliberately without naming the retired symbols, since the widened guard scans exactly these files and the history is held by the CHANGELOG and the archived change instead.

- **Role prompts match the contract the orchestrator actually sends** (change `0005-change-cutover`, review round 1 + human review). `prompts/{reviewer,security,simplify}.md` each told the role its Inputs block supplies "the plan + context paths"; since phase 2 `build_inputs_block` emits the change directory, the release version, the head, the findings paths and the context files, and no plan line at all — the three now name the fields they are actually given (the findings-file frontmatter's `plan:` field is untouched: it is the vault schema's field name). The residual "end-of-plan audit" / "the plan's acceptance" / "a seam the plan mandates" phrasings now name **the change**. `prompts/coder.md` no longer expands `$REPO_PATH` in `git status --porcelain` — phase 5 deleted the block that set it. And the three roles that commit — coder, fixer, release — are now **told to write the `Change: <change-id>` trailer**, contiguous with `Co-Authored-By:`: the convention is stated in `CLAUDE.md`, checked by the release gate's trailer predicate and asserted by this change's own acceptance, yet no role prompt mentioned it, so every trailer on this branch existed because a human session prompt supplied it by hand.

- **Nothing on the preflight path dies on a decode error** (change `0005-change-cutover`, review round 2 — R8). R2's defect *class* survived in a second concrete class: four `read_text()` calls on the preflight path — the target's `.env`, its `.claude/settings.local.json`, and the change's `proposal.md` and `tasks.md` — raise `UnicodeDecodeError` on a non-UTF-8 file, and that is a `ValueError` **sibling** like `JSONDecodeError`, so it passed straight through both `except OSError` and the entry point's `except (PlanContractError, PreflightError)`. All four now read with an explicit `encoding="utf-8"` (so the decode is locale-independent) and **catch** the failure where the sibling parse failures are already caught: the two preflight files as a `PreflightError` naming the file, the two change artifacts as a `PlanContractError` naming the artifact, through one `_read_change_artifact` helper. The `except` is not broadened to bare `ValueError` — that would swallow real bugs, and `PlanContractError` is itself one, so the catch order would start masking contract failures. Four refusal paths, one test each, plus a CLI check: each prints `preflight failed: …` and exits 1 with no role spawned.

- **The change-id guard is anchored at both ends** (change `0005-change-cutover`, security round 2 — S3 reopened). `^\d+-[a-z0-9-]+$` is anchored at one end and a half: in Python `$` matches at end-of-string **or immediately before a trailing newline**, and a newline is legal in a POSIX directory name — so `0009-evil\n` passed the round-1 guard and still reached the interpolated `Write(<findings path>)` grant, the exact whitespace-in-the-grant vector the finding described. The pattern is now `\A\d+-[a-z0-9-]+\Z`, and the new test uses a candidate id ending in a newline, so the anchor is proved rather than assumed (an ordinary bad id passes under both the broken and the fixed pattern).

- **The vault-path guard walks the files a role actually commits** (change `0005-change-cutover`, security round 2 — S5). The round-1 guard borrowed `_SCANNED`, a root set narrowed for the *retired-vocabulary* needle whose exclusions are argued for that needle alone — `openspec/` because the specs must be able to name the retirement, `CHANGELOG.md` and `openspec/changes/archive/` because the historical record must keep saying what was true. None of those reasons applies to the vault path, and the excluded files are precisely the tracked ones a role writes every phase (the change's `tasks.md` and spec delta, the `## [Unreleased]` append) while holding `Edit`/`Write` and being told to echo an Inputs block carrying the vault's absolute path. The needle now has its **own** root set — every tracked root, excluding only the gitignored `.env` that declares it and the gitignored `.minions/` run artifacts — asserted like the other, with a companion test that plants a stand-in path in the change tree and the CHANGELOG and proves both are reported. The shared `_SCANNED` is deliberately **not** widened: this change's own delta names the retired path in order to describe its retirement, and that prose folds into `openspec/specs/` at release, so widening it would turn the vocabulary guard red before the fold and after it. Two needles, two root sets, each with its exclusions documented for its own reason. The `sdd:vault-layout:vault-path-not-in-repo` scenario now says what the test proves.

- **`.env.example` describes the vault as it is** (change `0005-change-cutover`, review round 1 — R4) — the PRD, `findings/<change-id>_<role>.md` and the narrative record, with the work itself in the repo — instead of pointing a new target at a plan directory the framework no longer reads.

### Removed

- **The vault-plan path is deleted, not kept alongside** (change `0005-change-cutover`, phase 4 — one atomic commit). `select_plan`, `read_plan_state`, `validate_plan`, `PlanState`, `_PLAN_PATTERN` and `_CODE_PHASE_STATUSES` are gone from `orchestrator/state.py` (~90 LOC), with the nine plan-reader tests in `tests/test_state.py` and the five **duplicated** plan-contract tests in `tests/test_gate.py` — **deleted, not skipped**: the collected-test count drops by exactly 14 (151 → 137, one of them re-added) and no `skip`/`xfail` marker was introduced. `PlanContractError` stays (the change reader raises it, and renaming it would be churn for no payoff) and so does `parse_frontmatter`, which the version reader and the findings reader both use; `change-state:plan-state:parses-frontmatter`'s test is **re-bound**, rewritten against a proposal's `version:` frontmatter under `sdd:change-structure:version-declared-in-proposal` rather than exempted. The module's two prose sites that no symbol or path grep reaches — the docstring calling it a "plan-state reader" and the section comment framing the in-tree reader as "a sibling to the vault-plan reader" the driver does not yet run — are rewritten to describe the change reader as the only reader, and `docs/modules/state.md` is rewritten over the shipped API. The delta's `change-state` `## REMOVED Requirements` block (**Plan selection**, **Plan-state assembly**, **Plan contract guard**) is authored **in this same commit**, because `specs.collect_spec_keys` discards a REMOVED key from both `resolvable` and `shipped` the moment the delta declares it: earlier and the live plan-test markers dangle, later and the shipped scenarios orphan. The three shipped requirement blocks are hand-deleted from `openspec/specs/change-state/spec.md` in the same commit too, ending the two-specs-contradict-each-other state now rather than at release; the **Vault-write preflight** requirement and its four scenarios stay. `specs check` is green in this commit — which is the proof the whole inventory landed together.

## [0.4.0] - 2026-08-23

### Added

- **Planning rubrics — the v0.4 planning surface begins** (change `0004-planning-skills`, phase 1; hand-authored, doc-only). Three shared rubrics under `skills/rubrics/` define "done" for each planning artifact — the planning-side analog of the machine gate: `prd-readiness.md` (drives `mf-order`, gates `mf-gauge`), `feasibility.md` (produced by `mf-blueprint`, re-checked by `mf-inspect`; the 4-way `feasible` / `feasible-with-caveats` / `needs-precursor` / `infeasible-as-specified` verdict), `conformance.md` (gates `mf-inspect`), and `README.md` holding the shared **(M) machine / (J) judgment** criterion split, the verdict/severity conventions, and the skill→rubric map. The change was scaffolded first (`openspec/changes/0004-planning-skills/` — proposal · design · tasks · **N-A spec delta**, PRD Option 1) so every commit carries a `Change: 0004-planning-skills` trailer. Markdown-only — the repo gate stays green (`specs check` parses `spec.md` only, so the N-A delta adds no scenarios).
- **`mf-order` + `mf-gauge` skills** (change `0004-planning-skills`, phase 2) — the first producer→checker pair of the planning line. `skills/mf-order/SKILL.md`: an interactive intake interview (runs in the main session) that drives a raw idea to a well-defined `prd/vX.Y_<name>.md` against the prd-readiness rubric — starts small, resolves research inline (no `TBD`), and splits multi-feature asks into separate versioned PRDs. `skills/mf-gauge/SKILL.md`: an independent readiness gate that **spawns a fresh, blind subagent** (given only the PRD + rubric + findings paths, never the interview context) to check each rubric criterion — (M) mechanically (no TBD markers, Non-goals present, version declared, non-empty acceptance) and (J) by judgment — and writes `prd/vX.Y_gauge.md` with a `clean | changes-requested` verdict. Independence lives inside the check-skill, so it holds whether run manually or under `mf-line`. Markdown-only; repo gate unaffected.
- **`mf-blueprint` skill** (change `0004-planning-skills`, phase 3) — the feasibility spike that closes the feasibility gap. `skills/mf-blueprint/SKILL.md` runs with cwd = the target repo, reads the PRD (via `.env` → `VAULT_PROJECT_DIR`) against the **real codebase**, and writes `prd/vX.Y_design.md` per the feasibility rubric (approach with real paths · architecture impact · effort/phase count · blockers/prereqs · alternatives · risks). It emits the 4-way verdict — `feasible` / `feasible-with-caveats` (→ `mf-forge`) or `needs-precursor` / `infeasible-as-specified` (→ HALT: rescope or precursor version) — as a human go/no-go gate, catching "infeasible / needs-refactor / wrong-size" at planning time rather than mid-execution. Producer in the main session; `mf-inspect` re-checks the design independently downstream. Markdown-only; repo gate unaffected.
- **`mf-forge` skill** (change `0004-planning-skills`, phase 4) — renders an approved PRD + design proposition into an execution-ready **openspec change**. `skills/mf-forge/SKILL.md` runs with cwd = the repo, reads the vault PRD + `vX.Y_design.md` (via `.env`), determines the next change id `NNNN-<name>`, and writes all four artifacts — `proposal.md` (why/what/approach/scope/success), `design.md` (the sanitized *how*, no open questions), `tasks.md` (a `## Progress` checklist over **code+commit-only** phases; no research/design-lock phase), and the `specs/` delta (each PRD acceptance clause → a keyed WHEN/THEN scenario, or an N-A `specs/README.md` for a doc-only change). The private→public crossing — only the sanitized, execution-ready subset lands in the repo; commits carry a `Change: NNNN-<name>` trailer. Hands off to `mf-inspect`; never folds/archives (that's the release role). Markdown-only; repo gate unaffected.
- **`mf-inspect` skill** (change `0004-planning-skills`, phase 5) — the final gate before execution: does the openspec change faithfully render the PRD and is it execution-ready? `skills/mf-inspect/SKILL.md` runs with cwd = the repo and **spawns a fresh, blind subagent** (given only the PRD + change dir + conformance/feasibility rubrics + findings paths) that checks completeness (nothing dropped), no scope creep (nothing unauthorized added), bidirectional trace (spec-delta scenarios ↔ PRD acceptance), a real `design.md`, execution-ready **code+commit-only** phases (a research phase is blocking), contract completeness (M), and design soundness against the real codebase. Writes `prd/vX.Y_inspect.md` (`clean | changes-requested`, `open → fixed → verified` status machine) and loops fix→re-inspect until clean — the planning-side mirror of the execution fresh reviewer. Markdown-only; repo gate unaffected.
- **`mf-line` skill** (change `0004-planning-skills`, phase 6) — the planning-line conductor. `skills/mf-line/SKILL.md` runs the full sequence Order → Gauge → Blueprint → Forge → Inspect end-to-end so the human only answers the interview, reads the docs, and makes the go/no-go calls: interactive stages run in the main session, the **checks are delegated to fresh, blind subagents** (via `mf-gauge` / `mf-inspect`), and it pauses at the human gates (after Order, the Blueprint go/no-go, after Inspect). Handles the loop-backs — gauge `changes-requested` → `mf-order`; blueprint `needs-precursor`/`infeasible` → HALT; inspect `changes-requested` → re-`mf-forge` → re-inspect until clean. An **LLM conductor** for now (the deterministic `minions author` CLI is the backlogged no-LLM successor); independence still holds because it lives inside the check-skills. Markdown-only; repo gate unaffected.
- **`template/vault-pm/` + skill install/uninstall** (change `0004-planning-skills`, phase 7) — completes the v0.4 planning surface. `template/vault-pm/` is a filled worked example of the planning-vault layout (a fictional "Tasknip" CLI: `overview` · `roadmap` · `prd/` with an example PRD · `backlog` · `log` · `decisions`), documenting the vault contract by example (later stamped by `minions bootstrap`, v0.8). `make install-skills` symlinks `skills/mf-*` + `skills/rubrics` into `~/.claude/skills/` (repo edits stay live) and `make uninstall-skills` removes them (leaving other skills untouched); the README gains a "Planning skills" section documenting the line + install/uninstall. Markdown / Makefile only; repo gate unaffected.

## [0.3.0] - 2026-08-22

### Changed

- Flipped MF's own gate to **`specs check --strict`** (change `0003-sdd-adoption`, phase 7b; R6) — the spec-binding checker now enforces **full bidirectional traceability** on every push: on top of the orphan + dangling checks, every collected test must carry a `@pytest.mark.spec("<key>")` or an explicit `@pytest.mark.spec_exempt("reason")`. The switch is in all three gate loci (`.minions/minions.toml` final entry, the `Makefile` `gate` target, `.github/workflows/ci.yml`). Only three genuinely-structural tests take the reviewable exemption — the `FakeGate` / `FakeProvider` scripted-result smokes (test doubles) and the package `describe()` smoke — mirroring the `tests/**`-waives-`D` convention. `uv run python -m orchestrator specs check --strict` exits 0.

### Added

- Living behavioral specs for **every remaining capability** in the taxonomy (change `0003-sdd-adoption`, phase 7a; R6/D9) — `openspec/specs/{build-loop,change-state,gate,provider,fanout,diff,status,cli}/spec.md` join the phase-3 `converge`/`release` specs so **no capability module is unspec'd**. Authored in OpenSpec format (normative `SHALL` requirements, keyed `Key:` + `Layers:` scenarios) documenting only behavior that already ships and is genuinely test-backed — **no logic changed**. Every collected behavioral test across the tree is now bound to the scenario it proves via `@pytest.mark.spec("<key>")` (`test_driver` → `build-loop`, the vault-plan reader + preflight in `test_state`/`test_gate` → `change-state`, `test_gate` → `gate`, `test_provider` → `provider`, `test_fanout`/`test_findings` → `fanout`, `test_diff` → `diff`, `test_status` → `status`); the `sdd:full-backfill:exempt-test-passes` delta scenario gains its proving test. System-boundary behavior (the real `claude -p` spawn, the `__main__` CLI wiring, the in-tree change reader) is recorded as `Layers: e2e` (reserved, unenforced in v0.3) or spec'd under the `sdd` delta. The spec-binding checker is now **enforcing live** across all shipped capabilities: every `unit` scenario has a proving test and every marker resolves (`specs check` green). Strict traceability (`--strict`) and the three structural-smoke exemptions land in phase 7b.

### Changed

- Relocated the spec-driven-development trees under a single **`openspec/`** dir to match OpenSpec's real layout (change `0003-sdd-adoption`, post-phase-6 pre-phase-7 refactor): `specs/` → `openspec/specs/` and `changes/` → `openspec/changes/` (this change now lives at `openspec/changes/0003-sdd-adoption/`; a folded change will archive to `openspec/changes/archive/<id>/`). **Behavior-preserving** — only paths moved (`git mv`, history preserved). `collect_spec_keys` (`specs.py`) walks `openspec/specs/` ∪ `openspec/changes/*/specs/`; `select_change` (`state.py`) and `fold_change` / `_archive_change` (`release.py`) resolve under `openspec/changes/`; test fixtures and the docs (`CLAUDE.md`, the change's `tasks.md`) were repathed to match. No logic change, no new dependency: all 137 tests still pass and `specs check` stays green.

### Documentation

- Documented the framework-wide spec-driven-development conventions in the vault's `conventions.md` (change `0003-sdd-adoption`, phase 6; R7/D10) — a vault-only doc edit, no repo code. Extends (does not replace) the existing CHANGELOG / gate-config / vault-bookkeeping sections with four new ones: the **`Change: <id>` commit trailer** (git-native, greppable via `git log --grep "Change: <id>"`, written on every phase commit and the release commit, verified by the release gate's `_trailer_blocker`, and the commit → `changes/archive/<id>/` → proposal/design/tasks/delta history→intent loop); the **`specs/` (living, shipped, test-backed) vs `changes/<id>/` (active — four artifacts)** layout with progress read from the repo `tasks.md`; the **delta markers + fold-on-release** (ADDED/MODIFIED-overwrites-whole/REMOVED, verify-after-fold, archive move on a green fold + gate); and the **scenario shape** (`Key:` + `Layers:`, `unit` enforced / `e2e` reserved) with the `@pytest.mark.spec` / `spec_exempt` markers and what `specs check` enforces.

### Added

- Spec-delta **fold** + release-gate traceability predicates (`orchestrator/release.py`) — the machinery that makes a change's delta *living* and gates commit-to-change traceability (change `0003-sdd-adoption`, phase 5; R3/R7). `fold_change(repo, change_id, dry_run=False)` folds `changes/<id>/specs/` into the top-level `specs/`: **ADDED** adds a requirement, **MODIFIED** overwrites the **whole** requirement (upsert by title, not a patch/append), **REMOVED** deletes it (title-keyed via a small `### Requirement:` block parser, `_parse_requirement_blocks` + `_apply_fold`). `dry_run=True` reports the planned `FoldEdit`s and writes nothing. After writing it runs a **verify-after-fold** validator (`specs check`) and **HALTs without moving the change** if `specs/` is invalid; on success it moves `changes/<id>/` → `changes/archive/<id>/`. It is **idempotent** — the upsert semantics reproduce identical text, so a re-fold (resolving the delta from `archive/`) writes nothing and moves nothing. Two new **pure** blockers join the `verify_release_gate` first-non-None scan (defaults keep it non-blocking until the caller gathers the facts): `_specs_blocker(specs_valid, change_folded)` and `_trailer_blocker(commits, known_change_ids)` — the latter blocks and **names** any `base..HEAD` commit missing a `Change:` trailer or carrying one that resolves to no known (active/archived) change, over a `Commit(sha, change)` list the effectful caller gathers (the verdict stays pure). `prepare_release` gains a `change_id` so the **release commit carries its own `Change:` trailer**; the never-push / never-merge boundary and the fold + archive are all local. Built and fake-tested (tmp `specs/` + `changes/<id>/` dirs, `FakeGate`, injected validator, fake commit lists); the real 0003 delta stays unfolded until the release step after all phases.

### Changed

- Reviewer prompt (`prompts/reviewer.md`) re-anchors its "Acceptance met" axis onto **scenarios** and adds the spec-conformance judgment (change `0003-sdd-adoption`, phase 4; R2). The change's `changes/<id>/specs/` delta *is* the acceptance now: the reviewer judges each scenario and flags — as `blocking` — a delta that is **not genuinely implemented** (green by omission / stub / happy-path shortcut), **not genuinely test-backed** (a test bound to the scenario key that does not exercise its WHEN/THEN — a tautology, a mock over the behavior, or an adjacent proof), or **incoherent vs the diff** (the spec and the code disagree, so the delta is not a **coherent** description). This draws the seam `specs check` can't: the checker proves a proving test *exists* (structural); the reviewer supplies the judgment that it *bites*. The other review axes (gate-integrity, correctness, cross-phase, conventions, test-quality, security) are unchanged. Prompt-only — no code, no test; the R2 scenario stays `Layers: e2e` (reserved for the v0.7 tester), so `specs check` is unaffected.

### Added

- Living behavioral specs for the `converge` and `release` capabilities (`specs/converge/spec.md`, `specs/release/spec.md`) — the first **shipped** specs in the top-level `specs/` tree (not a delta, no fold; change `0003-sdd-adoption`, phase 3). Authored in OpenSpec format (normative `SHALL` requirements, keyed `unit` scenarios) documenting only behavior that already exists in `converge.py` / `release.py` and is genuinely test-backed: converge's converge-to-clean loop (already-clean / fix-then-verified / reopen-then-clears) and its bounded, gate-guarded termination (round-cap / red-gate halts); release's gate preconditions, fail-closed backlog/changelog guards, changelog-cut + version-bump, and prepare-or-refuse-never-ship. Each of the 23 scenarios is bound to its proving test via `@pytest.mark.spec("<key>")` — **no behavior changed**, the existing tests are the proofs. The spec-binding checker is now **enforcing live** on these two capabilities: an unbound scenario orphans and reddens the gate (verified by temporarily unbinding a test), and the phase-1 seeded orphan/dangling tests confirm the checker names a missing binding or an unknown key.
- In-tree change-state reader (`orchestrator/state.py`, sibling to the vault-plan reader) — the framework now reconstructs "where are we" for a change directly from the repo, with no vault hop (change `0003-sdd-adoption`, phase 2; R4/R5). `read_change_state(repo)` resolves the active change dir under `<repo>/changes/` (`select_change` — highest numeric version-id, `changes/archive/` excluded), refuses a malformed change through the contract-guard, and parses `tasks.md`'s `## Progress` checklist (`parse_progress` — `- [ ] N — <title>` items, opening at the `## Progress` heading and closing at the next `## ` so checkbox-shaped prose elsewhere never leaks in) into an ordered `tuple[Phase, ...]`; `ChangeState` exposes `current` (the first unchecked phase, or `None` when complete), `is_complete`, and `current_index` (the advance cursor). `validate_change` reuses `PlanContractError` semantics to refuse a change missing any of `proposal.md` / `design.md` / `tasks.md` / `specs/` at read time with a diagnostic naming the missing artifact — never a silent empty state. `change_advanced(before, after)` re-expresses the plan advance signal over change-state — a new commit AND the current-phase index moved — deterministically (no LLM), so an advance is detected, not trusted. Built and unit-tested as a ready-for-v0.5 sibling; the driver keeps running the vault-plan reader until the loop self-hosts on changes at v0.5 (unchanged here). Dogfooded: this change's own `tasks.md` parses under the reader.
- Spec-binding checker (`orchestrator/specs.py`) + `python -m orchestrator specs check` subcommand — the mechanism that enforces spec-driven development on this repo (change `0003-sdd-adoption`, phase 1). A pure, stdlib-only module (`ast`, `pathlib`, `tomllib` — no new dependency) that reads two sides of the scenario↔test binding from disk and compares them: the **spec side** parses scenario keys (`Key:` + `Layers:` bullets) from `specs/**/spec.md` (shipped) and each active `changes/*/specs/**/spec.md` delta (`changes/archive/` excluded; delta `ADDED`/`MODIFIED` keys are resolvable-but-pending, `REMOVED` subtracts), and the **test side** statically collects `@pytest.mark.spec(...)` / `@pytest.mark.spec_exempt(...)` markers with `ast` — the checker never imports or runs the tests or the gate. Three checks: **orphan** (a shipped `unit`-layer scenario with no proving test — pending delta scenarios are exempt until folded), **dangling** (a `spec` marker whose key resolves to no scenario), and — under `--strict`, off by default — **traceability** (every collected test carries a `spec` or `spec_exempt` marker). Exit 0 clean / 1 on any violation, naming each. Layer-aware (v0.3 enforces `unit`; `e2e` recorded, reserved). Wired as the final step of MF's own gate (`.minions/minions.toml`, `Makefile`, `.github/workflows/ci.yml`) — a green no-op until specs exist. `spec` / `spec_exempt` registered in `pyproject` `[tool.pytest.ini_options].markers`.

## [0.2.0] — 2026-08-21

### Added

- Preflight / contract guard (`orchestrator/state.py`) — the orchestrator's fail-closed read-side of the target contract, checked **before any spend**. `validate_plan(frontmatter)` refuses a malformed plan at read time (no `---` fence · missing `current_phase` · no `phaseN` flags · a non-code phase status outside `{done, wip, planned, todo}`) with a specific `PlanContractError` per violation — catching the *silent* failure where a zero-phase plan would read as already "complete", and the non-code-phase case the driver would otherwise false-halt on mid-run (the execution-side mirror of `/plan-check`; a non-code phase can't be told from a code phase structurally, so an out-of-vocabulary status *is* the signal). `read_plan_state` now validates before assembling. `verify_vault_access(repo, vault)` preflights that the target's `.claude/settings.local.json` grants the coder vault write access (the vault dir or an ancestor under `additionalDirectories`), raising `PreflightError` otherwise. `__main__` runs both as a zero-token preflight that prints a clean diagnostic and exits `1` before spawning anything.
- Release automation (`orchestrator/release.py`) — the run's last deterministic stage: verify the release gate, then prepare the release locally and **halt for the human to merge + push** (the boundary never crosses — prepare locally, the human ships). `verify_release_gate(...) -> ReleaseVerdict` is **pure** — the release-time analog of `driver.decide`, judging already-gathered facts (gate result · the three findings `clean` · backlog current-release section closed · release tag free · CHANGELOG `[Unreleased]` non-empty · clean tree) as one first-non-`None` scan over `str | None` blockers, so it is unit-tested with plain data (no fakes needed). The predicates **fail closed**: a malformed backlog (missing current-release section) or an empty/missing `[Unreleased]` blocks release rather than silently passing (absence of evidence ≠ evidence of absence). `prepare_release(...)` refuses on a red verdict — a true no-op, the repo left byte-for-byte untouched — else cuts the CHANGELOG (`[Unreleased]` → `[X.Y.0]`, re-seeding a fresh `[Unreleased]`), bumps `pyproject` (line-anchored regex — no TOML round-trip, no new dependency), commits + annotated-tags **locally**, prepends the vault `release_log.md`, and returns the merge+push handoff. The **"never push" boundary is structural**: the injected `ReleaseGit` seam (real `SubprocessReleaseGit` + recording `FakeReleaseGit`) has no `push`/`merge` method, so prepare *cannot* ship. Wired into `driver.run()` via a new injected `release` seam invoked after `converge()` at plan-complete — a converge halt returns before it, a refused release halts the run, a prepared release completes it. The shared `all_findings_clean` predicate moved to `findings.py` (used by both converge and release); `__main__._make_release` is the composition root that gathers the facts for the pure verify then prepares (dogfood-validated, like `_make_converge`).
- Converge loop (`orchestrator/converge.py`) — drives open **blocking** review findings to clean by looping *fix → gate → scoped re-verify*, or halts. Pure deterministic control flow, **no LLM in the loop**: it re-reads the three findings files from disk each round and gates convergence on `verdict == "clean"` for all three (the verifier-owned, un-gameable signal), discarding the fixer's return entirely. Terminates by construction — halts at `rounds ≥ max_rounds` (round cap) or a red gate after a fix. Built on injected seams (`read_states`, `run_verify`) so the whole state machine is unit-tested behind `FakeProvider` + `FakeGate`: the full matrix — already-clean (zero rounds), fix→verified (one round), reopen, round-cap halt, red-gate-after-fix — is green with no real roles. Wired into `driver.run()` via a `converge` seam invoked after `fanout()` at plan-complete (they communicate through the findings files on disk, not return values); a converge `HALTED` propagates to a run halt.
- End-of-plan fan-out (`orchestrator/fanout.py`) — `run_fanout(...)` runs the three read-only roles (review ‖ security ‖ simplify) over the frozen `base..HEAD` diff, composing P1–P3: for each role it builds `read_only_profile` (P2), injects the diff as a file via `run_role_with_diff` (P2), emits `role-spawn`/`role-returned` status events (P1), and collects the verdict via `read_findings_state` (P3). Sequential (a plain loop — parallel is a noted-not-built optimization) and data-driven (one loop over a `RoleSpec` table, not three near-identical functions). Wired into `driver.run()` via a new injected `fanout` seam invoked once at plan-complete (a halted build never fans out; a build-only run defaults to a no-op). Fully unit-tested behind a recording `FakeProvider` (three read-only spawns over the frozen diff, per-role events, verdicts collected); the first live run — including `simplify.md`'s first-ever execution — is the P4 dogfood (pending). `__main__` wires the real fan-out: a closure that computes the frozen diff at invoke-time (not bind-time, since the final `HEAD` doesn't exist until the build finishes), plus a `--base` arg, the three role prompts, and plan-version resolution.

### Added

- Role summaries surfaced on the status stream — `RoleReturned` now carries the role's final message (`summary`, filled from the parsed `RoleResult.result`), and `render` shows a trimmed gist under the returned line (`↳ …`; full text in `events.jsonl`). So when a role **halts intentionally** — a coder stop-condition such as *the plan contradicts reality* — you see **why** inline instead of a bare "phase did not advance". Surfaced by the first dogfood: the coder correctly halted on a real scheduling infeasibility (a weekly-rest constraint that made the example roster impossible) and asked for a decision, but the reason was being discarded.
- Graceful provider-error handling — `ClaudeCodeProvider.run_role` now raises a typed `ProviderError` on a non-zero `claude -p` exit (an API error or subscription usage limit) instead of letting `CalledProcessError` crash the run with a raw traceback. `driver.run()` catches it around the coder spawn and turns it into a clean, observable **halt** (emits a `halt` event + `run-summary`, returns `HALTED`), so the run stops **resumably** — re-running picks up from the last committed phase via disk state — and `__main__` backstops the same error in the fan-out/converge/release stages with a readable message + a distinct exit code. Documented behaviour surfaced by the first live dogfood, where a subscription usage limit crashed the run mid-phase.
- `--model` and `--effort` flags on `python -m orchestrator run` — pin every role's `claude -p` invocation to a specific model (e.g. `claude-opus-4-8`) and reasoning effort (`low|medium|high|xhigh|max`), threaded via `ClaudeCodeProvider(model=…, effort=…)` → `build_command`'s optional `model`/`effort` params (append `--model` / `--effort`). `--model` defaults to the `claude` CLI's own default; `--effort` defaults to **`medium`** (a well-specified plan needs solid execution, not maximal deliberation, and higher tiers drain reasoning tokens fast; `high`/`xhigh`/`max` stay available via `--effort` for harder work). So a run is reproducible on an explicit model + effort instead of an implicit machine default.

### Changed

- Reverted the coder to the **per-phase** model (the warm whole-plan coder was a wrong turn the first dogfood exposed): `coder.md` now builds **exactly one phase per spawn** then STOPs, and the driver's existing per-phase loop gates + detects advance + re-spawns per phase. This restores per-phase un-gameable gating, **per-phase CLI/log visibility** (each phase emits `phase-start` → `gate ✓` → `advanced`), and **crash resilience** (a failure loses only the current phase; committed phases are safe) — the three gaps that appeared when a subscription limit crashed a warm 6-phase session mid-P3. `coder.md` also gains **resume-mid-phase detection**: on a `git status` showing uncommitted work it recognises an interrupted phase, continues it (rather than restarting), and logs that it resumed.
- Cleaner status rendering (`status.py`): `render` trims the verbose `current_phase` to a short one-line CLI label (was printing the whole multi-line phase prose), names each role (`review`/`security`/`simplify`/`coder`) instead of hardcoding "coder", and marks a phase advance as `✅ phase done → advanced to …` and a halt as `⛔ halted: …`.
- Prompt refactor for the deterministic loop (`prompts/`) — slimmed the three read-only role prompts (`reviewer.md`, `security.md`, `simplify.md`) to what the orchestrator *can't* supply: the review/audit/simplify **rubric** + the **findings-file contract** + **verify mode**, dropping the now-dead orchestration (the `bash` parameter-resolution + `git diff` + gate-running that the read-only profile denies anyway). The orchestrator now **prepends an Inputs block** (mode · diff path · findings path · head SHA · plan/context) to each read-only role at spawn (`run_fanout`), since the role has no shell to resolve paths itself. Switched the coder to the **warm whole-plan** model: `coder.md` builds every remaining phase in one session (committing per phase), and `coder-per-phase.md` is **removed** (per-phase gating was a v0.1 scaffold) — the orchestrator now runs its un-gameable gate once at plan-end plus the fan-out. Extracted the converge fixer into a standalone `fixer.md` (was `coder.md` Mode B) and **rewired `_make_converge` to use it** — a real fix, since `__main__` had been handing the *build* prompt to the converge loop as its fixer. **Reconciled the findings-file path:** `run_fanout` writes/reads `implementation_plans/${version}_{role}.md` (was the vault root), the single location the prompts + `_make_converge`'s reader already used — previously fan-out wrote where converge wasn't looking, so the loop could never have seen the findings.
- Gate config relocated to `.minions/minions.toml` (`gate.py` `read_gate_commands`, was `repo/minions.toml`) — consolidating the committed gate config with the generated `.minions/` run artifacts (one framework dir per target, behind a selective ignore `.minions/*` + `!.minions/minions.toml` in the target). A missing config now raises a clear `FileNotFoundError` ("the target must ship .minions/minions.toml") instead of a bare traceback deep in a run. `tests/test_gate.py`, `README.md`, and `docs/modules/gate.md` updated to match.
- Unified the coder-specific `CoderSpawn`/`CoderResult` status events into generic `RoleSpawn`/`RoleReturned` (carrying a `role: Role` — `Literal["coder","review","security","simplify"]`, one alias reused by `fanout.RoleSpec.name`), so the fan-out roles reuse the same spawn/returned events instead of a parallel pair. The coder is now `role="coder"`. (The result event is named `RoleReturned` to avoid clashing with `provider.RoleResult`.) `is_in_progress` and the renderer follow through one `RoleSpawn` case. `_no_emit` moved from `driver.py` to `status.py` so `driver` and `fanout` share it without an import cycle.

 — `read_findings_state(path) -> FindingsState | None` reads a role's findings file into a typed, validated convergence verdict (`verdict` / `open_blocking` / `round` / `head`), reusing `state.py`'s `parse_frontmatter` (no new parser). `FindingsState` is a frozen Pydantic model (a trust-boundary read *with structure worth validating* — ints to coerce, a closed `Literal["clean","changes-requested"]` verdict that rejects a typo at read time), so `model_validate` coerces the ints and ignores the extra frontmatter keys in one line. A missing file returns `None` (a not-yet-run role, not a crash), keeping `verdict` strict and forcing callers to handle "not run". This is the orchestrator's un-gameable convergence signal — owned by the verify pass, read from disk, never trusted from the fixer's word. Unit-tested (parse + coercion, `None` on missing, `ValidationError` on an unknown verdict).
- Diff supply for read-only roles (`orchestrator/diff.py`) — `compute_diff(repo, base, head)` returns the diff for a commit range via list-argv git (`git diff base..head`, no shell) behind an injected runner seam (the real `_run_git` uses `check=True` — a failing diff is an error to surface, unlike the gate's captured red). Two scopes serve two callers: frozen `base..HEAD` (the whole feature) for the fan-out, and `head..HEAD` (just the fix) for scoped re-verify. `run_role_with_diff(...)` writes the diff to a file under the target's `.minions/` and runs the role, so the prompt carries only the path — a large diff never bloats it. The role-agnostic primitive the P4 fan-out will compose per role. Unit-tested behind an injected runner + `FakeProvider`; no real git or `claude`.
- Read-only role permission profile (`read_only_profile(findings_file)` in `orchestrator/provider.py`) — denies `Bash` and `Edit` (bare-tool denies, the sound regime of the v0.1 Q1 finding) and allows `Write` only to the role's single findings file (`Write(<path>)`). A factory over the existing `Profile` (no schema change; `build_command` emits it unchanged), deliberately avoiding a bare-`Write` deny so deny-precedence can't cancel the scoped allow. `Bash` denied is why a read-only role can't `git diff` itself — hence the orchestrator-supplied diff above.
- Status/event stream (`orchestrator/status.py`) — the run is now observable without any LLM in the loop. A typed, timestamped **`Event`** schema (a Pydantic discriminated union on `kind`: `phase-start`, `role-spawn`, `role-returned`, `gate-step`, `advance`, `halt`, `run-summary`; timestamps are `AwareDatetime`, rejecting naive datetimes at the boundary) is written to disk two ways — an **append-only history** (`events.jsonl`, one JSON line per event) and a **current-state snapshot** (`status.json`, the latest event) — via a single `emit` that keeps them in step. A pure, exhaustive `render(event) -> str` (a `match` with no `case _`, so `ty` enforces a line for every variant) projects the stream to stdout, and `is_in_progress` derives "a role is still running" from a dangling `coder-spawn` in the snapshot. Fully unit-tested (round-trip, snapshot, render, in-progress) with no disk-less logic left untested.
- Instrumented the build-spine loop: `driver.run()` gains an injected `emit_event` sink (defaulting to a no-op — observability is a side-channel the driver's logic never depends on) and emits the event sequence around each phase. The coder's returned `RoleResult` is now **captured** to fill the `coder-result` event while `decide` still **discards** it for the advance verdict (surfaced for observation, never trusted); every terminal path — complete, decision-halt, and the runaway guard — ends with a `run-summary`. Instrumentation covered by spy-injected tests (emitted kind-sequence + key fields).
- Live status sink wired in `orchestrator/__main__.py`: `_make_emitter` roots an `events.jsonl` + `status.json` pair under the target's `.minions/` (fresh log per run) and `emit_and_render` writes each event to disk **and** renders it to stdout, so a real run is no longer silent.
- `Makefile` with `make fix` (mutating: `ruff format` + `ruff check --fix`) and `make gate` (verify-only, the definition of done: `ruff format --check` → `ruff check` → `ty check` → `pytest`) — kept strictly separate so the gate can never auto-fix its way to green.
- Restructured `docs/` to the documentation standard: one file per source module under `docs/modules/` (each with light frontmatter, a narrative header for the human, a per-symbol reference with copied signatures and cross-links for the agent, and a single data-flow diagram), a present-tense `architecture.md` (invariants + one dependency graph, no phase/roadmap tables), and a front-door `README.md`. Dropped the build-progress/version tags (`[BUILT Pn]`, `(v0.2 Pn)`, `dogfood pending`) and the inline design-rationale essays (rationale now lives in the vault's `decisions.md`, linked); dissolved `data-flow.md` and the mega-file `modules/orchestrator.md` into the per-module docs.

## [0.1.0] — 2026-08-17

### Added

- Project scaffolding: role-independent `CLAUDE.md`, vault wiring (`.env` → `VAULT_PROJECT_DIR`), `.gitignore`, `.env.example`, and this changelog.
- Minimal `pyproject.toml` (uv-managed, run-from-source, no runtime deps) + committed `uv.lock`.
- Strict quality gate, dogfooded on this repo: `ruff` (format + lint with `D` docstrings and `ANN` annotations, `pep257` convention; `D` waived for `tests/`), `ty` in strict mode (`error-on-warning`), and `pytest` (`pythonpath` set for run-from-source imports) — all as a dev-only dependency group.
- `orchestrator/` package skeleton with a typed, docstringed `describe()` and a passing smoke test.
- GitHub Actions CI (`.github/workflows/ci.yml`) mirroring the gate on every push/PR: `uv sync --locked` → ruff format → ruff lint → ty → pytest.
- Proven role prompts copied into `prompts/` (`coder`, `reviewer`, `security`, `simplify`, `release`); v0.1 drives the coder, the rest ride along as reference.
- Provider seam (`orchestrator/provider.py`): a `Provider` Protocol the driver depends on, a real `ClaudeCodeProvider` (headless `claude -p --output-format json`, list-argv — never a shell string), and a scripted `FakeProvider` test double. Supported by a typed `RoleResult` (Pydantic, parsed from the CLI JSON and tolerant of unknown fields), a `Profile` permission profile (frozen dataclass), and a pure `build_command` argv builder — the pure parse/build halves are unit-tested; real `claude` is never spawned in tests.
- Runtime dependency `pydantic`, to model and validate the headless CLI result at the trust boundary.
- Developer docs under `docs/` (raw markdown, no build tooling): `architecture.md` (invariants + component/dependency graph), `data-flow.md` (sequence/flow diagrams for `run_role` and the planned loop), and a per-package API reference `modules/orchestrator.md`.
- Gate runner (`orchestrator/gate.py`): the orchestrator runs the target repo's own quality gate itself and returns a typed `GateResult` (`passed` + per-step `command`/`exit_code`/`output`). The ordered command list is read from the target's `minions.toml` (`tomllib`, language-neutral — a JS target needs no orchestrator change), each command runs with no shell (`shlex.split`), and the run stops at the first failing step. Exposed as a `Gate` Protocol with a real `SubprocessGate` (injectable command executor) and a scripted `FakeGate` double — the fail-fast logic is unit-tested; real tools are never spawned in tests.
- Plan-state reader (`orchestrator/state.py`): reconstructs "where are we" purely from disk into a typed `PlanState` (`current_phase` + `phaseN` flags + git `head`). Selects the highest-version plan (`vX.Y_*implementation_plan.md`, ignoring `archive/` via a shallow glob and integer version comparison), parses the plan's YAML frontmatter with a small stdlib-only extractor (no new dependency), and reads the target repo's git HEAD. The composition is unit-tested via an injected head reader — git is never spawned in tests.
- Build-spine driver (`orchestrator/driver.py`): the deterministic loop — read `PlanState` → spawn the coder via the provider → the orchestrator runs the gate → **detect** advance (a new commit **and** a moved `current_phase`) → continue or halt. Halts on a coder HALT report, a red gate, or a non-advancing phase; resumes for free by re-reading disk each run; a runaway guard caps iterations. The pure `decide` verdict is split from the effectful loop, and the full matrix (advance / halt-on-halt-report / halt-on-red / halt-on-non-advance / resume) is unit-tested behind `FakeProvider` + `FakeGate` — no LLM, no real git.
- Run-from-source entry (`orchestrator/__main__.py`): `python -m orchestrator run --repo <target>` wires the real `ClaudeCodeProvider` + `SubprocessGate` into the driver and resolves the target's vault from its `.env`.
- Root `README.md`: brief overview, invariants, run-from-source usage (target `.env` + `minions.toml`), the quality gate, and pointers to `docs/`.
- `prompts/coder-per-phase.md` — the per-phase (orchestrated) coder variant: builds exactly one `current_phase` per spawn then stops, so the driver runs the gate + detects advance per phase. `python -m orchestrator run` now uses it; the warm full-plan `coder.md` remains for a future run-mode.
