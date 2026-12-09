# Subjects — design

Each commit subject and trailer the prose writes and a script reads is spelt once in `skills/mflib/commits.py`, and a test holds the prose equal to it. Verdict: ready to build, in the phases of [tasks](tasks.md).

## Context

A commit subject is a format the prose and the scripts share: a skill tells a worker to write it, and a script matches it by an exact `==` on an f-string. Nothing holds the prose equal to a script, and the release regexes differ (audit finding C2). [D96](../../../docs/decisions.md#d96--the-lines-own-words-live-once-in-skillsmflibline-py) did this for the line's lists; this change does it for subjects and trailers.

```
  skills' prose ──┐
                  ├──▶ one text in skills/mflib/commits.py ◀── tests/test_contracts.py
  scripts ────────┘        (builders, RELEASE, trailer keys)    holds the prose equal
```

## Goals / Non-Goals

- Goal: each subject and trailer has one spelling, in `commits.py`; no script outside `skills/mflib/` spells a subject head or `trailers:key=`.
- Goal: Q143's sites leave the conductor: the integrate note's text and the probe's seeded spec.
- Goal: behaviour is unchanged, save the release subject's agreed drift ([D2](#d2)).
- Non-goal: halt kinds, the cause table and the marks' writer command (6b2).
- Non-goal: a matcher function per subject, a reader for `Decided-by: rescue`, the build's tick and repair subjects.

## Decisions

| id | decision | because | rejected |
|---|---|---|---|
| [D1](#d1) | `skills/mflib/commits.py` holds a builder per subject, `MOVE` and `TEST_FIXED`; a reader's equality against the builder is the matcher | Q310, Q318, Q320. A subject is a format with a builder, as `marks.py`'s text builders are | a matcher function per subject; extending `line.py` |
| [D2](#d2) | The release subject has one strict pattern, `RELEASE`, which `release.py`, the conductor and `integrate.py` each bind | Q311. `next_tag.py` makes only `vX.Y.Z`; `release.py` and a test already read it strictly | the readers' differing patterns; a looser pattern for them |
| [D3](#d3) | The trailer keys, the `Decided-by` values and the trailer builders live in the home | Q313, Q321. The kind of [D6](#d6) bars `trailers:key=` outside the home, so a format builder is needed | a key spelt at each reader; a reader of `Decided-by: rescue` |
| [D4](#d4) | `MOVE` replaces `layout.MOVE_SUBJECT`; `commits.py` loads `layout.py` and `layout.py` loads nothing | Q312, Q319. No cycle; its test sites change their import, not the value asserted | a copy of the folder names in `commits.py` |
| [D5](#d5) | The integrate note's text becomes `marks.note_text`; the probe's seeded spec becomes `skills/mf-ship/assets/probe-spec.md` | Q315. The `- **` sites leave the conductor | the note's text kept in the conductor |
| [D6](#d6) | `tests/test_structure.py` gains a subjects kind: no string or f-string part outside `skills/mflib/` holds a subject head or `trailers:key=`; its list starts with today's sites and is empty after the readers' phase | Q322. As the other kinds hold their lists | a phrase scan of the scripts |
| [D7](#d7) | `tests/test_contracts.py` holds a table of (skill file, text) pairs equal to the home's builders at the prose's placeholders | Q314, Q320. A contract held by a test is no phrase scan | review alone |
| [D8](#d8) | The phases are pins, the home, the readers, the prose and its test, the record; the release cases of the conductor and `integrate.py` land in the readers' phase | Q317, Q326–Q328. A case red before the strict pattern cannot be a pin: each phase ends green | one phase for the readers and the prose |
| [D9](#d9) | D98 and fix notes record the home; the delta adds one requirement and modifies the two that state a rule this change changes | Q323. Review binds a spec ([D36](../../../docs/decisions.md#d36--specs-are-bound-by-review-not-by-a-checker)); a requirement that only spells `<id>` is no contract | a modified requirement for each `<id>` spelling |

### D1

`commits.py` is a home module: it loads `layout.py` and nothing else, and each name has a type and a docstring. It holds these names:

| name | text at `0001-todo` |
|---|---|
| `amend(change)` | `docs(0001-todo): amend the change directory` |
| `land(change)` | `docs(0001-todo): land the change directory` |
| `release(tag)` | `chore(release): v0.2.0` at `v0.2.0` |
| `integrate(default, change)` | `chore(integrate): merge main into 0001-todo` |
| `stack(stacked, sha, change)` | `chore(stack): merge 0001-a at abc1234 into 0001-todo`, `sha` cut to its short form |
| `debt(change)` | `chore(0001-todo): file the debt cards` |
| `simplify(change)` | `refactor(0001-todo): simplify` |
| `MOVE` | `chore(factory): move the run state to .factory/local` |
| `TEST_FIXED` | `: test fixed`, the marker of a merge body's `<path>: test fixed — …` line |

A reader compares a subject with the builder's text: `_subject(tree, sha) == mflib.commits.amend(change)`. The module offers no matcher function.

### D2

`RELEASE` is `re.compile(r"chore\(release\): (v\d+\.\d+\.\d+)")`, read with `fullmatch`; `release(tag)` is its builder. `release.py` binds `RELEASE_SUBJECT` to it, the conductor binds its `RELEASE_SUBJECT` and `integrate.py` its `RELEASE`, so each keeps its name and loses its own pattern. A tip that says `chore(release): next` is no release commit to any reader. The conductor's `_release_commits` reads the tag by `RELEASE_SUBJECT.fullmatch` in place of its prefix strip and `TAG` test; `TAG` stays for the tag listing.

### D3

| name | text |
|---|---|
| `CHANGE`, `RESCUE`, `SUPERVISOR`, `DECIDED`, `PLAN_TEXT` | `Change`, `Rescue`, `Supervisor`, `Decided-by`, `Plan-text` |
| `BY_RESCUE`, `BY_SUPERVISOR` | `rescue`, `supervisor` |
| `DECIDED_BY` | `(BY_RESCUE, BY_SUPERVISOR)` |
| `trailer(key, value)` | `Change: 0001-todo` at `CHANGE`, `"0001-todo"` |
| `trailers(*keys, valueonly=False, separator="")` | the git `--format=` argument that prints each key's trailers: `--format=%(trailers:key=Change,valueonly)` at `CHANGE`, `valueonly=True` |

`converge.PLAN_TEXT` binds `mflib.commits.PLAN_TEXT`. `Decided-by: rescue` keeps its value in `DECIDED_BY`, held to the prose by [D7](#d7); no script reads it.

### D4

`layout.py` holds `FACTORY` and `LOCAL` and `MOVE_SUBJECT` beside them. `MOVE` is built from `FACTORY` and `LOCAL` in `commits.py`, and `layout.MOVE_SUBJECT` is deleted with its readers' use of it: the conductor's `_upgrade_commit` and the tests of `tests/test_layout.py`, `tests/test_conduct.py` and `tests/test_upgrade.py`.

### D5

`marks.note_text(change, heading, designs)` returns one section of the integrate note: the `## <heading>` line and its bullets, the designs joined by `, ` as archive paths, or `no `Change:` trailer` for none. The conductor's `_note` keeps its git reads, its `NOTE_BOUND` and the pointer line, and calls it. `checker_fixture` reads `probe-spec.md`, which holds the `## ADDED Requirements` text of the probe's spec, byte for byte.

### D6

`SUBJECT_HEADS` holds `amend the change directory`, `land the change directory`, `chore(release): `, `chore(integrate): merge`, `chore(stack): merge`, `): simplify`, `file the debt cards` and `trailers:key=`. `check_subjects(root, listed=SUBJECT_SITES)` reports `<file> spells <head>` for each string constant outside `skills/mflib/` and outside docstrings that contains a head, through `_against`; tests are not scanned. `MOVE` and `TEST_FIXED` are no heads: each has one reader, which the pins of phase 1 hold. `SUBJECT_SITES` starts with these pairs and each task of the readers' phase removes its own:

| file | heads |
|---|---|
| `conduct.py` | all but `file the debt cards` |
| `converge.py` | `amend the change directory`, `file the debt cards`, `trailers:key=` |
| `gate_check.py` | `amend the change directory` |
| `release.py` | `chore(release): ` |
| `conformance.py` | `amend the change directory`, `trailers:key=` |
| `run.py` | `land the change directory` |

### D7

The table pairs a skill file with the builder text it holds, at the prose's own placeholders:

| file | holds |
|---|---|
| `skills/mf-cut-change/SKILL.md` | `amend("<change-id>")`, `land("<change-id>")`, `trailer(CHANGE, "<change-id>")` |
| `skills/mf-rescue/SKILL.md` | `amend("<change-id>")`, `trailer(CHANGE, "<change-id>")`, `trailer(RESCUE, "<sub-task>")`, `trailer(DECIDED, BY_RESCUE)` |
| `skills/mf-supervise/SKILL.md` | `amend("<change-id>")`, `trailer(CHANGE, "<change-id>")`, `trailer(SUPERVISOR, "<sub-task, or the stage>")`, `trailer(DECIDED, BY_SUPERVISOR)` |
| `skills/mf-release/SKILL.md` | `amend("<change-id>")`, `release("<tag>")`, `trailer(CHANGE, "<change-id>")` |
| `skills/mf-integrate/SKILL.md` | `integrate("<default-branch>", "<branch>")`, `trailer(CHANGE, "<change-id>")`, `<path>` + `TEST_FIXED` + ` — ` |
| `skills/mf-simplify/SKILL.md`, `skills/mf-build/SKILL.md` | `simplify("<change-id>")`, `trailer(CHANGE, "<change-id>")` |
| `skills/mf-converge/references/generic-conformance.md` | `simplify("<change-id>")` |
| `skills/mf-converge/references/fix.md` | `trailer(PLAN_TEXT, "<card ids>")`, `trailer(CHANGE, "<change-id>")` |
| `skills/mf-converge/references/worker.md` | `trailer(PLAN_TEXT, "<card ids>")` |

The one `<id>` placeholder in a skill's prose, `Change: <id>` in `skills/mf-integrate/SKILL.md`, becomes `<change-id>`. The stack, debt and `MOVE` subjects have no prose; phase 1's pins hold them.

### D8

Phase 1 pins each subject and trailer through the code that writes or reads it, and the cases of the mutation run at `b62abeb0`:

- S1: `converge.amended` refuses a merge, another subject and a path outside the change folder.
- S2: the debt commit's message is exactly `chore(<id>): file the debt cards`, its trailer `Change: <id>`.
- S3: `_note` joins the designs with `", "`, names a design once that several commits carry, and splits the heading on `": "`.
- S4: the integrate check names HEAD's subject after `: `, and reads HEAD's own subject when HEAD is no merge.
- S5: `integrate.py`'s `_holds` reads `chore(release): next` as no release commit; it lands in the readers' phase.
- S6: `_amend` returns `(None, "", False)` for no commit, and refuses a second commit.
- S7: `_supervised` refuses a commit under another subject.
- S8: `_amends` gives none for a halted head that is no ancestor of `HEAD`.

Q327's lines that did not run — the `test fixed` parse, the rescued-trailer check, the integrate message's write, the amend-only check, the simplify reset and the conductor's release pattern — are held by the literal pins. The conductor's and `integrate.py`'s release cases fail before [D2](#d2), so they land with it, test first. Q328's equivalent survivors are recorded on the results page, not cased.

### D9

The delta adds *One module spells the commit subjects and trailers* and modifies *The gate holds the structure rules* and *The release assigns the version*; it is in this change directory, so no task writes it. D98 records the home. Fix notes close D21, D53, D60 and D61 (the module holds the subjects and trailers), D42 (a contract held by a test is no phrase scan) and D83 (the subjects kind).

## Tests

The change adds unit and git-fixture tests and no end-to-end run: a subject is text, held at the lowest layer ([T1](../../../skills/mf-build/SKILL.md)). A pin that starts the conductor's `Run` is `slow`, as the repo marks a test over 1 s.

| layer | file | adds |
|---|---|---|
| unit | `tests/test_commits.py` | each builder's literal at `0001-todo`, `RELEASE`'s readings, the trailer builders, `DECIDED_BY`, `MOVE` |
| unit | `tests/test_contracts.py` | the table of [D7](#d7) against the tree, and a planted prose that differs |
| unit | `tests/test_structure.py` | `check_subjects`: holds on the tree, a planted head, a stale listed site, the home, a docstring, an f-string part |
| git fixture | `tests/test_subject_pins.py` | a pin per subject and trailer, S1–S4 and S6–S8 |
| git fixture | `tests/test_integrate.py` | S5, in the readers' phase |
| unit | `tests/test_marks.py` | `note_text` |
| unit | `tests/test_conduct.py` | `checker_fixture`'s spec equals the asset; `_tag_of` reads no tag from `chore(release): next` |

Counts after the build: `uv run pytest tests/test_commits.py tests/test_contracts.py tests/test_structure.py tests/test_subject_pins.py --collect-only -q` lists each test it names. End-to-end runs added: none.

This change deletes and merges no test. `tests/test_layout.py`, `tests/test_conduct.py` and `tests/test_upgrade.py` change the import of `MOVE_SUBJECT` and no assertion.

## Dependencies

None.

## Risks / Trade-offs

- A reader that took `chore(release): <anything>` now takes only `vX.Y.Z`. `next_tag.py` makes nothing else, and `release.py` and a test already read it so.
- The `trailers` format moves into `trailers(...)`; each builder's text is pinned in phase 1 against the old spelling, so a slip fails a test.
- `scripts/metrics/conformance.py` gains a load of the home and its seed line; it runs by `uv run` from this checkout as `run.py` does.
- `skills/mf-ship/assets/` is a folder the standard allows and `mf-bootstrap` already has; `make install-skills` exports it with the skill.

## Verdict

Ready to build in the phases of [tasks](tasks.md): the pins hold today's text, the home and the kind come next, the readers move one script at a time under the kind's shrinking list, the prose and its test follow, the record last. Each phase ends on a green `make check`, the change on a green `make gate`.
