# Factory folder — design

The debt becomes committed card files under `.factory/debt/`, written by the scripts and read by strict rules, with one judged-head rule and a record of the scripts' own commits. Verdict: ready to build, in the phases of [tasks](tasks.md).

## Context

The debt is `.minions/debt.md`, one git-ignored file with a lock beside it, so it lives on one machine ([D16](../../../docs/decisions.md) names its own end). Converge files cards once, in `finish`, after the last round; the release clears the paid ones after its tag. A second machine and a cloud line need to read the cards.

```
before   converge ──write under lock──▶ .minions/debt.md   (ignored, one machine)
after    converge ──one commit──────▶ .factory/debt/<id>.md  (on the version's branch)
         release  ──delete paid files in the release commit
         readers  ──pool = folder ∪ old file, the folder's card winning
```

The mutation run on the debt module and the writers gave the pin files. They move into `tests/` in phase 1, before any script changes, and prove the old behaviour first.

## Goals / Non-Goals

Goals:

- Every card is a file, committed, a security card too, in a public repository too.
- A card file is written once by a script, read strictly, and deleted only by the release, converge's still-true check and the default-branch rule.
- `0152·S2` is paid: the release commit is the scripts' own, and only it resumes.

Non-Goals: see [proposal](proposal.md#not-in-this-change). In particular there is no commit at the cut, no local pool and no setting.

## Decisions

| id | decision | because | rejected |
|---|---|---|---|
| [D1](#d1) | The pins come through the change directory, held by a checksum | pins proven against the tool are safer copied than typed | typing the tests anew |
| [D2](#d2) | A test turns only where a phase's list names it | a typed table of turns was wrong before | one table of values |
| [D3](#d3) | `.factory` is spelled in `skills/mflib/layout.py` alone | the structure test holds `.minions` the same way | a literal in each script |
| [D4](#d4) | A card is read by `marks.read`'s rules, a bad entry named | a bad byte must not become a replacement character | the lossy `statefile` read |
| [D5](#d5) | The pool is the folder and the old file, by id; a writer skips ids already taken | parallel versions copy the same cards and a paid card must stay paid | a one-off move |
| [D6](#d6) | A bad path is a refusal, a bad card a line | a writer never pays over a card it cannot read; a reader goes on | one answer for both |
| [D7](#d7) | The scripts record their commits in `debt.record` | a trailer alone is no proof, a worker can write one | a trailer |
| [D8](#d8) | One judged-head rule in `skills/mflib/judged.py` | the compares of heads must agree on a card commit | a compare at each site |
| [D9](#d9) | A foreign commit to `.factory/` halts the version | only scripts write cards | trusting the builder |
| [D10](#d10) | No checker judges a card | the folder's writers are scripts alone | cards in the catch-up patch |
| [D11](#d11) | Converge makes one guarded, recorded commit in `finish` | one commit holds the net set | a commit a round |
| [D12](#d12) | The release deletes the paid files in its commit, and takes only a recorded commit as its own | pays `0152·S2` | the clear after the tag |
| [D13](#d13) | The copy brings the old file's cards in, at converge or the release | no commit at the cut can pass `cut_pre.py` | a move commit before the cutter |
| [D14](#d14) | A name leaves in the phase of its last caller | a phase must stay green | one phase of deletions |
| [D15](#d15) | A debt halt is read by `statuslog.names_debt`; a clean pool resumes it | a halted run must go on after the person moves a card | a hard-coded lock path |
| [D16](#d16) | The settled frame, G1 to G31 | the person settled each at the plan | none |

### D1

**The pins.** The cut copied five files into `cases/test_cases_<X>.py.txt` of this change directory; neither ruff nor pytest reads a `.txt`. Their `shasum -a 256` at the cut:

| file | sha-256 |
|---|---|
| `cases/test_cases_A.py.txt` | `14f663a186c6dac66822f3c7eceaa58d1a63002b3568da8cbaf6ab39f3ed54c9` |
| `cases/test_cases_B.py.txt` | `6bfbd53f6c78f9a6e49e1b9bcec16919d6d013f7e94e4949f9a47419661c8a94` |
| `cases/test_cases_C.py.txt` | `706b8d6d7ab268616c65ab33004da4aea1a5cb89192009fc6aedaff0778bb6ff` |
| `cases/test_cases_D.py.txt` | `597af59a5d7854308630ab8dd6be3b0c2b32417c95fe994fe2e2a48a8194ac33` |
| `cases/test_cases_E.py.txt` | `20436d98e4d1e568b773edff756596d0664a3adeccece5a5d5782928166eaa9a` |

Phase 1 moves each with `git mv` to `tests/test_debt_pins_debtfile.py` (A), `tests/test_debt_pins_converge.py` (B), `tests/test_debt_pins_release.py` (C), `tests/test_debt_pins_conduct.py` (D) and `tests/test_debt_pins_match.py` (E).

Phase 1 changes only what `ruff format` and `ruff check --fix` change, line wraps, `# noqa: F811` on a fixture re-import as `tests/test_mark_pins.py:21` has it, `# ty: ignore[<rule>]` on a line `ty` refuses, a module docstring, and each `turns with the move` mark, which becomes `# turns: <decision>` naming the row its phase's list gives. Example: C's `test_debt_held_names_whole_minutes` carries `# turns: G5`. It exempts every other test.

### D2

**A test turns only where the tasks name it.** From phase 2 on, an assert changes only in a test that a task of the phase names, under the decision and reading given there. The new value is what the moved code returns, and the build notes give the test, the reading and the value before and after.

- A pin's own helper (`_files`, `_plant`, `_pay`) and a helper a pin imports (`test_debt_match`'s `_DEBT`, `_HEADING` and `_run`; `test_converge`'s `_pin_context` and `_plant`; `test_conduct`'s `_primary`) may be re-pointed in the phase that moves its subject.
- `test_converge`'s `_git` and host set a repository-local name and email, as `tests/test_release.py:133-134` does.
- A test that fails with no listed reason is marked `# turns: new`, with its reason on the line, and listed apart with both values; more than five over the version halt it for the person.
- A test keeps its name.

### D3

**The layout.** `layout.debt_dir(tree)` is the tree's `.factory/debt/`. One function gives a card's file name from its id, the middle dot read as a hyphen and `.md` after it, and one gives the id from a name. `layout.debt_rel()` gives the folder's relative path, the one text `judged.py`, converge's exclude pathspec and the release's check build from. `layout.debt_file` and `layout.backlog_file` stay as the old file's names until the version that moves the run state, and the old lock's relative paths become data of the old layout, `layout.OLD_LOCKS`, which `statuslog.names_debt` reads; `layout.debt_lock` and `layout.backlog_lock` leave in phase 6. No string constant outside `layout.py` contains `.factory`, and a halt that names the folder builds its text from `layout`, never from a literal.

### D4

**The card reader.** The folder is opened from the tree through one descriptor, `.factory` and `debt` each refused as a link.

- An entry whose name starts with a dot is passed by.
- An entry with a card's name (`<digits>-<capital letters><digits>.md`, case-exact) is read by `marks.read`'s rules: one descriptor, no link, a regular file, at most `kept.BOUND` bytes, strict UTF-8.
- Any other name, and a card that fails a rule, is a bad entry, named by its path under `.factory/debt/`.
- A missing folder holds no card.

Example: `.DS_Store` beside two cards is passed by; `0162-s3.md` is a bad entry. The script writes a card once, LF and UTF-8, and afterwards only deletes it, so today's lossy whole-file rewrites end.

### D5

**The old file, the pool and each reader's tree.** The old file is `.minions/debt.md`, else `.minions/backlog.md`, read by D4's rules under `kept.REPOS_BOUND`; both standing make a bad old file. Its cards are split as `blocks` splits them. The pool is the union of a tree's cards and the old file's, by id, the tree's text winning. A change's cards are those whose id's number, before the middle dot, is the change's number.

A **writer's skip set** holds the ids the branch's history ever added under the folder (`git log --diff-filter=A HEAD -- .factory/debt/`), the ids the default branch held and deleted, and the ids a record names as taken out, by a commit that landed (its sha line follows, or its parent and tree match a commit on the branch) or by a `cleared` line ([D7](#d7)).

For a writer the old file counts only for an id outside its skip set. The home runs no git: each writer runs the git and passes the ids. A reader takes the plain union.

| reader | tree it reads |
|---|---|
| the cut's context | the cut's worktree |
| `debt_match.py` | converge's `context.tree` |
| the conductor's report | each version's worktree |
| `scripts/metrics/run.py` | the tree it runs in (`Version.root`, the release's worktree) |
| `scripts/metrics/debt.py` | the primary checkout |

Each takes the old file from the primary's run directory. The `backlog:` key of an archived proposal stays read beside `debt:`. Example: `0157·S2` in both reads the committed file's text; once converge clears `0000·R1`'s file, the release's pool does not read it from the old file.

### D6

**A bad path is a refusal, a bad card a line.** Every `OSError` and `ValueError` on the debt's path is caught and named by its path: the folder, an entry, the old file, a card write and the git of a debt commit.

- A writer halts on any bad entry or bad old file.
- A reader names each bad entry in its output and goes on.
- A folder or old file a reader cannot open or read is that reader's own refusal: the cut's context and `debt_match.py` exit 2, a metric gives a gap, and the report says it in its line.
- `debt_match.py` takes `<debt-folder> <old-file> <diff.patch> <debt-cards.md>`, and the corpus passes the primary's `.factory/debt` and the run directory's `debt.md`. Its patch and cards-page arguments keep today's answers.

Example: a NUL in the debt folder's path stops `debt_match.py` with exit 2 and its line. A link among three cards leaves the cards page with two cards and a line naming the link.

### D7

**The record.** A mark `debt.record` of the change folder, read by `marks.read`'s rules and appended one line per write.

- Before a commit, a script appends its name, the commit's parent, the tree `git write-tree` gives once the commit's own paths are staged, and the card ids the commit writes and takes out.
- After the commit, it appends the sha.
- A commit is the scripts' when a record names its sha, or names its parent and its tree. Every change folder's record counts, so a stacked version's base commits count.
- Merges and the cutter's, rescue's and supervisor's commits are recorded by no script.
- A `cleared` line (script, ids) needs no commit: converge writes it when it clears an id only the old file holds, which changes no file. It writes the line after its commit step has finished (after the `debt` event when the step makes no commit), so a halt before that leaves the id uncounted; from then on the id counts as taken out and the next copy does not bring it back. Readers take the plain union, so such an id still reads as open until the old file goes, as a paid card does. Decided by the cutter at the plan review, under the switch.

Example: a converge that dies after `git commit` and before the sha line resumes with its commit taken as the scripts' by its parent and its tree. A hostile worker may write the run directory, so the record stops a confused worker only; the threat model's first accepted class names it beside `models.toml`.

### D8

**The judged-head rule**, one function of the new `skills/mflib/judged.py`. It runs no git: it gives the git arguments it needs and reads their output. A head is judged when it is the findings' `head:`, or when that head is its ancestor and every commit past it is no merge, is the scripts' ([D7](#d7)), and changes paths under `.factory/debt/` alone, compared case-exactly.

- A site resolves a short sha, a tag or a branch in `head:` to a full sha first, and two findings files at two heads stay unjudged.
- At `_answered` and `answered` the scripts' card-only commits past the halt's head neither answer it nor stop an answer.
- `converge.select`, which lists the commits a catch-up round judges, passes over the scripts' card-only commits and reads the first-parent chain through them: a card commit between the findings' head and an integrate merge leaves the selection merges only. Decided by the cutter at the plan review, under the switch; [D10](#d10) already keeps cards out of what a checker judges.
- It serves `release._converge`, `conduct._unjudged`, `conduct._answered`, `converge.unlocked`, `converge.answered` and `converge.behind`. It exempts `release.pre`'s head (`_mark`) and `converge.frozen_of`.

Example: findings at `a1`, converge's recorded card commit `b2` on top, the release at `b2` passes its converge check; `_mark` still halts when `HEAD` moved past `release.pre`'s head.

### D9

**The foreign-commit check**, in `judged.py`. It walks each commit of `<default>..HEAD`: a non-merge's paths against its parent, a merge's paths that differ from every parent. It reads paths with `git diff-tree -r -z --no-renames --no-commit-id --name-only <parent> <commit>`, once per parent, a merge's paths being those every parent's call lists, so a quoted name or a path moved out of the folder cannot hide, and builds the folder's text from `layout.debt_rel()`.

A path whose case-folded text is `.factory` or `.factory/debt`, or lies under either, in a commit that is not the scripts', halts the version, naming the commit and the path. The halt says a person drops the commit from the branch (a merge: makes it again, taking each card file whole from one parent), and that a revert does not answer it.

Converge runs it at each freeze and the release at `pre`. The release's `_workers` refuses an uncommitted path under `.factory/`. A merge's paths taken whole from one parent pass, as integrate brings another release's cards. Example: a builder's commit that deletes `0157-S2.md` halts converge at its freeze; `chore(integrate): merge main` bringing `0166-R1.md` passes.

### D10

**No checker judges a card.** Every diff and count converge makes of a range carries the pathspec `:(exclude).factory/debt/`: `freeze`'s `git diff`, `scoped`'s `git show` patches and paths, and `counts`. The gate's tree and the release's paths are exempt. Example: an integrate merge bringing `0166-R1.md` puts no line in the catch-up patch.

### D11

**Converge's commit.** In `finish`, after the last round, the debt step runs in this order:

1. Delete the untracked card files whose ids it files or copies, left by an earlier try: its own qualified ids, its `·M` ids and the old file's ids outside the skip set.
2. Read the pool as a writer ([D5](#d5)); any other untracked card is a bad entry.
3. Write its new cards and the copy ([D13](#d13)), each once, LF and UTF-8, created only where no file stands.
4. Delete a cleared card's file; a cleared id only the old file holds gets no file, and a `cleared` line of the record, written after step 6 has finished, names it as taken out ([D7](#d7)).
5. Stamp the `debt` event.
6. Commit the card paths alone, once, recorded ([D7](#d7)). No commit when nothing changed.

The commit runs git with the release's options (`release.py:52-56`: no hooks, no fsmonitor, no signer), takes the repository's identity as the release commit does, and runs `git commit --only -- <paths>`; an index holding any other path halts. Immediately before its `git add`, converge calls a guard its host gives (`Context.host`): the conductor's host runs `_config_changed` and `_refuse_config_commands(tree)`, as `finish_release` does right before the release, and `converge_by_hand` passes the same; a hand run's host with no guard is refused.

A resume at the `debt` event runs the write and the commit again; it finds the cards `HEAD` holds and the record, so it makes nothing twice, and the `done` line reads `written` from the event. Cases: a catch-up round that files nothing makes no commit; a crash between the `debt` event and the commit commits on the resume with no round run over it; a crash after the copy's writes and before the event leaves untracked copies the next try deletes and writes again; a repo config key planted by a fix worker mid-run halts the commit before `git add`.

### D12

**The release.** In `_cut`, after the archive, the copy runs ([D13](#d13)) as a backstop. Then the files of the `debt:` cards the branch holds, and the card files the default branch held and has deleted, leave in the release commit, staged with the other paths before the fresh gate; each is named in the report. A `debt:` id with no file is a `not found` line, as today.

- `_restore`, which a dead release's next `pre` runs, also removes the untracked card files whose ids the old file holds, so the backstop's copies never leave `pre` dirty or `_workers` refusing them.
- The release commit is recorded ([D7](#d7)). `_released` takes a release commit only when the scripts made it; an unrecorded one halts, and its text says a person resets it by hand. This pays `0152·S2`.
- The merge step deletes the old file once every card it holds is accounted for: a file on the default branch, one the default branch held and deleted, or an id a record names as taken out. Otherwise it names the ids that keep the file.

Example: a worker's `chore(release)` commit whose parent is `release.pre`'s head halts as no release commit the scripts made. A release made by v0.134.1 and resumed after the pin is unrecorded, so `_released` halts; a test names that halt.

### D13

**The copy.** One home step that converge's commit and the release commit run: the old file's cards whose ids are on no file of the tree and outside the writer's skip set are written into the tree's folder, once, LF and UTF-8. The commit that runs it stages and records them. The conductor makes no debt commit: not at the cut, not at a run's start.

Reason: a move commit before the cutter fails `cut_pre.py`, which wants `HEAD` to be an ancestor of the default branch, a recut too; a commit on open branches at a run's start would move `HEAD` past `build.done`, answer a cap halt and land in an open integrate merge. A project's cards so move at its first converge or release after the pin. Example: after integrate brings `0152-S2.md`'s deletion from the default branch, the next copy does not bring it back.

### D14

**A name leaves with its last caller.** Phase 3 takes out the `change` argument of `ids` and `count`. Phases 4, 5 and 6 each take out the names of the write path, the clear and the lock that their last caller leaves, the names listed in tasks 4.5, 5.7 and 6.5; the design names none of them, which the diff removes.

`debtfile.write`, `debtfile.Unreadable` and `converge.unlocked` stay. After phase 4 the conductor still reads a lock halt through `names_lock`, and it leaves in phase 6 with that last caller.

### D15

**A debt halt and its resume.** Phase 2 adds `statuslog.names_debt`. It is true for a halt of converge's debt step, whose detail opens `debt step —`, or `debt step · unreadable —` for the resumable kind below, and for a halt naming the old lock's paths, read from `layout.OLD_LOCKS`, so a run halted on the lock under the version before this one goes on. `statuslog.insert` reads it from phase 2. Converge's dispatch and its `halt` read it from phase 4. The conductor's stage reads it from phase 6: an old lock halt is `converge`, resumed at Step 9.

Only a debt-step halt naming a bad entry or a bad old file carries the resumable lead, and the conductor resumes it when that entry is gone and the pool reads clean as a writer reads it; while the entry stands the version is `converge-halted`, naming it. A debt-step halt of any other kind — a failed git, a card write that failed, an index holding another path — carries no resumable lead and stays `converge-halted` for the person. Converge's `amend needed` halt keeps its own answer.

### D16

**The settled frame**, the person's decisions at the plan, which the rules above carry out.

- **G1** — This version moves the debt only, to `.factory/debt/`.
- **G2** — One card a file, the card's text as it is today, named by its id (`0162-S3.md`). No new format.
- **G3** — Every card is committed, a security card too, in a public repository too: security cards are closed first, and an attacker does not need the list. No local pool and no setting.
- **G4** — Converge commits the cards on the version's branch after its last round, touching only `.factory/debt/`; the release accepts the commit as judged.
- **G5** — The release commit deletes the files of the cards the version's `debt:` list names. The lock code goes.
- **G7** — The secret scan covers `.factory/`; the prose and markdown checks do not.
- **G9** — Only the scripts write card files. A worker's commit that touches `.factory/debt/` halts the version.
- **G10** — The threat model gains one line under `## Out of scope`: the debt is public in a public repository, security cards included, accepted by the person on 2026-11-29.
- **G11** — This version pays `0152·S2`, so the move publishes no security card.
- **G13** — The move copies: `.minions/debt.md` stays, readers read both by id, the committed card winning; the release carrying the move deletes it.
- **G16** — Converge keeps a round's cards in the run folder; one commit after the last round writes the net set. A version halted for good publishes nothing.
- **G17** — The fallback to `.minions/debt.md` ends with the version that moves the run state, once each pinned repository has moved.
- **G18** — Converge may delete another change's card its still-true check proves gone.
- **G22** — Other repositories' gates that run no secret scan are not changed here.
- **G23** — One bad card: the writers halt naming its file; the readers name it and go on.
- **G24** — A card file is read as `statefile` reads a state file, plus a size cap; a bad byte makes the card unreadable.
- **G25** — Every `OSError` and `ValueError` on the debt's path in new code is a halt naming the path.
- **G26** — Halts name the card file or `.factory/debt/`, not a hard-coded `.minions/debt.md`; during the fallback, whichever was read.
- **G27** — A CRLF findings file reading as "no verdict" in the conductor is not this version's.
- **G28** — The release commit also deletes each card file on its branch that the default branch once held and has since deleted, naming each; the copy skips an id the default branch deleted.
- **G29** — No commit at the cut. Converge's one commit copies the old file's missing cards with its new ones; the release commit does the same as a backstop.
- **G30** — The record is named in the threat model's first accepted class: it stops a confused worker, not a hostile one.
- **G31** — After a debt halt, the conductor resumes once the pool reads clean, and leaves the version halted otherwise.

## Tests

This change adds tests and removes tests at the unit and integration layers only; it adds no end-to-end run and no browser test ([T1](../../../CODING_STANDARDS.md)).

| measure | count | command |
|---|---|---|
| pin tests moved in phase 1: A, B, C, D, E | 21, 28, 15, 17, 11 | `grep -c '^def test_' cases/test_cases_A.py.txt` and its four siblings, in the change directory at the cut |
| end-to-end tests added | 0 | none: every new test runs a function, or a script on a `tmp_path` git repository |
| engines per end-to-end test | none | no browser |

- New tests, by layer: unit in `tests/test_debtfile.py`, `tests/test_marks.py`, `tests/test_judged.py`, `tests/test_layout.py`, `tests/test_statuslog.py`; integration in `tests/test_converge.py`, `tests/test_release.py`, `tests/test_conduct.py`, `tests/test_cut_context.py`, `tests/test_debt_match.py`, `tests/test_metric_scripts.py` and `tests/test_structure.py` ([T1](../../../CODING_STANDARDS.md): the lowest layer that can fail).
- The structure rule of [D3](#d3) has its own test, with a planted root: `tests/test_structure.py::test_a_string_constant_outside_the_layout_that_contains_the_folders_name_fails`.
- The pin files move in phase 1 and turn in later phases: `tests/test_debt_pins_debtfile.py`, `tests/test_debt_pins_converge.py`, `tests/test_debt_pins_release.py`, `tests/test_debt_pins_conduct.py` and `tests/test_debt_pins_match.py`. `tests/test_mark_pins.py` is the model of a re-imported fixture and stays; `tests/test_metric_pins.py` turns in phase 3.
- Two of the moved D pins run a FIFO in a child and are `slow` ([T1](../../../CODING_STANDARDS.md)): `make check` skips them.
- The twin of each guard ([T6](../../../CODING_STANDARDS.md)) is a unit test of the guard in `tests/test_judged.py` or `tests/test_debtfile.py`.

The tests the change adds that carry a deleted test, each named in a task of its phase:

| new test | carries |
|---|---|
| `tests/test_debtfile.py::test_the_old_file_is_read_strictly` | the old file's shapes, from the conductor's move pins |
| `tests/test_debtfile.py::test_the_pool_is_the_union_by_id_the_folders_card_winning` | the pool of the folder and the old file |
| `tests/test_debtfile.py::test_a_changes_cards_are_those_of_its_number` | a change's cards, from the section form |
| `tests/test_debtfile.py::test_the_skip_set_keeps_a_taken_id_out_of_a_writers_old_file` | the skip set of a writer |
| `tests/test_debtfile.py::test_a_card_is_written_once` | the one write of a card |
| `tests/test_debtfile.py::test_a_card_file_is_taken_out_by_its_id` | the take-out of a card by id |
| `tests/test_debtfile.py::test_the_copy_writes_the_missing_cards_once` | the copy step |
| `tests/test_statuslog.py::test_names_debt_reads_a_debt_step_and_the_old_lock` | the old lock's halt, read through `names_debt` |
| `tests/test_converge.py::test_the_debt_step_commits_the_cards_once` | the debt write of converge |
| `tests/test_converge.py::test_a_config_key_planted_mid_run_halts_the_commit_before_git_add` | the guard before the commit |

Each test the change deletes or merges, and what carries it ([T5](../../../CODING_STANDARDS.md)). A **carried by** row names a test above; a **retired by removing** row names a requirement the [delta](specs/sdd/spec.md) removes: its tests prove the lock, the rename or the one-file form, which have no successor ([D14](#d14)).

| deleted test | carried by, or retired by |
|---|---|
| `tests/test_debt_pins_debtfile.py::test_ids_heading_is_read_whole` | carried by `tests/test_debtfile.py::test_a_changes_cards_are_those_of_its_number` |
| `tests/test_debt_pins_debtfile.py::test_ids_and_blocks_over_crlf`, its section asserts | carried by `tests/test_debtfile.py::test_a_changes_cards_are_those_of_its_number` |
| `tests/test_debt_pins_converge.py::test_write_debt_lets_an_error_that_is_no_os_or_write_error_through`, the case of a text given as a number | retired by removing `Converge keeps deferred work in one repository debt file` |
| `tests/test_converge.py::test_the_debt_is_written_once_under_its_lock` | carried by `tests/test_converge.py::test_the_debt_step_commits_the_cards_once` |
| `tests/test_converge.py::test_debt_pin_lock` | retired by removing `Every worktree shares the primary's run directory` |
| `tests/test_converge.py::test_debt_pin_filed` | carried by `tests/test_converge.py::test_the_debt_step_commits_the_cards_once` |
| `tests/test_debtfile.py::test_debtfile_filed` | retired by removing `One module writes and parses the debt file` |
| `tests/test_debt_pins_debtfile.py::test_filed_a_heading_is_the_whole_line` | carried by `tests/test_debtfile.py::test_a_card_is_written_once` |
| `tests/test_debt_pins_debtfile.py::test_filed_keeps_the_text_before_a_new_heading` | carried by `tests/test_debtfile.py::test_a_card_is_written_once` |
| `tests/test_debt_pins_debtfile.py::test_filed_into_a_section_with_nothing_under_its_heading` | carried by `tests/test_debtfile.py::test_a_card_is_written_once` |
| `tests/test_debt_pins_debtfile.py::test_filed_over_blank_lines_ends` | carried by `tests/test_debtfile.py::test_a_card_is_written_once` |
| `tests/test_debt_pins_debtfile.py::test_filed_lines_that_splitlines_splits` | carried by `tests/test_debtfile.py::test_a_card_is_written_once` |
| `tests/test_debt_pins_release.py::test_debt_clears_through_the_lock_it_names` | retired by removing `Every worktree shares the primary's run directory` |
| `tests/test_debt_pins_release.py::test_debt_held_names_whole_minutes` | retired by removing `Every worktree shares the primary's run directory` |
| `tests/test_debt_pins_debtfile.py::test_unfiled_takes_the_whole_id` | carried by `tests/test_debtfile.py::test_a_card_file_is_taken_out_by_its_id` |
| `tests/test_debt_pins_debtfile.py::test_unfiled_a_note_is_no_section_heading` | carried by `tests/test_debtfile.py::test_a_card_file_is_taken_out_by_its_id` |
| `tests/test_debt_pins_debtfile.py::test_unfiled_keeps_a_heading_over_the_line_after_it` | carried by `tests/test_debtfile.py::test_a_card_file_is_taken_out_by_its_id` |
| `tests/test_debt_pins_debtfile.py::test_unfiled_among_sections` | carried by `tests/test_debtfile.py::test_a_card_file_is_taken_out_by_its_id` |
| `tests/test_debt_pins_debtfile.py::test_unfiled_the_title_needs_its_dash_and_space` | carried by `tests/test_debtfile.py::test_a_card_file_is_taken_out_by_its_id` |
| `tests/test_debt_pins_debtfile.py::test_unfiled_a_form_feed_inside_a_card_leaves_its_tail` | carried by `tests/test_debtfile.py::test_a_card_file_is_taken_out_by_its_id` |
| `tests/test_debt_pins_debtfile.py::test_card_with_two_dashes_in_the_title`, its `unfiled` and `clear` asserts | carried by `tests/test_debtfile.py::test_a_card_file_is_taken_out_by_its_id` |
| `tests/test_debtfile.py::test_debtfile_unfiled` | carried by `tests/test_debtfile.py::test_a_card_file_is_taken_out_by_its_id` |
| `tests/test_debtfile.py::test_debtfile_clear` | carried by `tests/test_debtfile.py::test_a_card_file_is_taken_out_by_its_id` |
| `tests/test_debt_pins_conduct.py::test_migrate_a_folder_at_the_old_name_is_no_regular_file` | carried by `tests/test_debtfile.py::test_the_old_file_is_read_strictly`; the rename is retired by removing `Every worktree shares the primary's run directory` |
| `tests/test_debt_pins_conduct.py::test_migrate_the_link_failing_otherwise_escapes` | carried by `tests/test_debtfile.py::test_the_old_file_is_read_strictly`; the rename is retired by removing `Every worktree shares the primary's run directory` |
| `tests/test_debt_pins_conduct.py::test_migrate_a_pipe_at_a_name_is_no_file` | carried by `tests/test_debtfile.py::test_the_old_file_is_read_strictly`; the rename is retired by removing `Every worktree shares the primary's run directory` |
| `tests/test_debt_pins_conduct.py::test_migrate_shapes_of_the_old_file` | carried by `tests/test_debtfile.py::test_the_old_file_is_read_strictly`; the rename is retired by removing `Every worktree shares the primary's run directory` |
| `tests/test_debt_pins_conduct.py::test_migrate_a_folder_at_the_debt_name_still_stands_both` | carried by `tests/test_debtfile.py::test_the_old_file_is_read_strictly`; the rename is retired by removing `Every worktree shares the primary's run directory` |
| `tests/test_debt_pins_conduct.py::test_migrate_a_live_debt_lock_is_held_not_a_file` | retired by removing `Every worktree shares the primary's run directory` |
| `tests/test_conduct.py::test_a_run_moves_an_old_backlog_to_the_debt` | retired by removing `Every worktree shares the primary's run directory` |
| `tests/test_conduct.py::test_debt_pin_migration` | retired by removing `Every worktree shares the primary's run directory` |
| `tests/test_conduct.py::test_debt_pin_stale_lock` | retired by removing `Every worktree shares the primary's run directory` |
| `tests/test_conduct.py::test_a_stale_lock_is_cleared_and_converge_resumes` | retired by removing `Every worktree shares the primary's run directory` |
| `tests/test_debtfile.py::test_debtfile_lock` | retired by removing `One module writes and parses the debt file` |
| `tests/test_debtfile.py::test_debtfile_token` | retired by removing `One module writes and parses the debt file` |
| `tests/test_debtfile.py::test_debtfile_token_break_stale` | retired by removing `One module writes and parses the debt file` |
| `tests/test_statuslog.py::test_names_lock_needs_the_run_folder` | carried by `tests/test_statuslog.py::test_names_debt_reads_a_debt_step_and_the_old_lock` |
| `tests/test_layout.py::test_a_generic_entry_is_its_spelled_path`, the debt lock's rows | retired by removing `Every worktree shares the primary's run directory` |
| `tests/test_conduct.py::test_a_run_starts_and_cuts_with_no_debt_commit`, added by task 6.3 and merged in phase 8 | carried by `tests/test_conduct.py::test_a_queued_cut_is_cut_then_built`, which gains its steps with the old debt file planted: [T2](../../../CODING_STANDARDS.md), an existing test reaches the same state (`_queued` and the conductor's run of the cut), so no 18 s end-to-end run is added |

## Dependencies

None.

## Risks / Trade-offs

- **The judged-head rule.** It reads no clock. Its path test is case-exact, the strict side; only the Linux CI job turns a lower-case `"head"` that a case-insensitive file system hides. Another release's cards reach a branch in integrate's merge, which is no recorded commit, so a catch-up round judges it as today. A branch rebased by a person leaves the recorded shas off the branch, the head unjudged, and [D9](#d9) halts on the rewritten card commit; integrate merges and never rebases. A red gate after converge's card commit leaves a halt whose head is the card commit; the rule reads the findings as judging it, and the card commit never answers the halt by itself.
- **The record.** It reads no clock. A release dropped by `pre` leaves its sha in the record and off the branch, and its next commit is recorded anew. A hostile worker may write the record; [G30](#d16) accepts it.
- **The copy.** A stray `0162-s3.md` makes the create of `0162-S3.md` fail on a case-insensitive file system, a halt naming it; the reader matches names case-exactly. A version halted for good copies nothing. Where converge is skipped, the release commit copies. Before any converge after the pin, the cut's context reads the old file through the plain union. A person editing the old file between copies makes them differ, and integrate hands the conflict to the person, who settles it by taking each card file whole from one parent; a hand-merged mix of the two halts at the next freeze or `pre` under [D9](#d9).
- **The card reader.** A card in another encoding, or over `kept.BOUND`, halts converge and the release where it was once read with a replacement character; the readers name it and go on. A committed link at `.factory` or at a card is a bad path or a bad entry.
- **The secret scan now reads the cards.** A finding whose evidence has a token's shape turns converge's close red where `.minions/` was on the allowlist; the gate's line names the card file.
- **A mistyped `debt:` id** still releases clean, with a `not found` line, as today.
- **A release made by the version before this one**, resumed after the pin, is unrecorded, so `_released` halts and its text tells the person to reset it by hand.

## Migration Plan

No card moves at this release. The first converge or release after the pin copies the old file's cards ([D13](#d13)), and the release that carries the move deletes `.minions/debt.md` once every card it holds is accounted for. The fallback ends with the version that moves the run state.

## Verdict

Ready to build, in the phases of [tasks](tasks.md). Phase 4, converge's write path, is the hard one; the other phases are moderate.
