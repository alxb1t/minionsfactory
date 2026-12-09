# mark-writer — design

One command, `conduct.py mark`, writes each fixed-shape mark an agent writes, through a builder in `skills/mflib/marks.py`; `release.pre` gets its builder; no reader changes. Verdict: ready to build, in the phases of [tasks](tasks.md).

## Context

The `SKILL.md` of the build, cut, integrate, release, rescue and supervise stations tell an agent to write a mark file by hand. Each mark has a reader in `skills/mflib/marks.py`, and that reader takes less than the prose asks for: `head_of` reads one `head:` line of 7 to 40 hex digits, `cutter_halt` keeps the first line cut to 300 characters, `integrate.settled` and `rescue.md` are read by mtime, `release.held` and `release.flag` by presence. Drift between prose and reader is undetected, and every head an agent types is a sha it may get wrong.

```
now:    SKILL.md prose ──agent types──▶ mark file ◀── marks.py reader
after:  SKILL.md ──▶ conduct.py mark ──▶ marks.py builder ──▶ marks.write ──▶ mark file ◀── reader
```

D10 of the archived 0154-marks refused a command until a version's prose first called one. This version's prose does. Series rule 5 holds: drift is settled by pinning today's bytes, and no reader changes.

## Goals / Non-Goals

- **Goals:** each mark an agent writes from a fixed shape has one builder and one command; the head comes from git, never from the agent; the prose and the fakes are held to the builders; `release.pre` has a builder.
- **Non-goals:** a reader's change; `build-notes.md`, `integrate.md`, `integrate.resolved` and `build.discarded.patch` (free prose); a bound on a mark's writer (`0154·S2`); a command in any module of `skills/mflib/`.

## Decisions

| id | decision | because | rejected |
|---|---|---|---|
| [D1](#d1) | One command, `conduct.py mark <change-id> <name> [options]`, in the conductor | Q355: every skill already resolves `../mf-ship/scripts/conduct.py`, and `mf-build` calls `close` there | a CLI in `marks.py`; a script of its own |
| [D2](#d2) | The names and forms are one table, `MARK_FORMS`, in `conduct.py` | Q354, Q357: the marks of fixed shape; free prose stays a prose write | one subcommand a mark; a form per skill |
| [D3](#d3) | A builder in `marks.py` for each form; `diagnosis_text` and `halt_text` reuse them | Q357: the bytes of a mark have one home, and today's bytes are pinned | builders in `conduct.py`; changing a reader to fit the prose |
| [D4](#d4) | The command fills `head:` from `git -C <tree> rev-parse HEAD`, the tree the cwd unless `--tree` | Q356: every head an agent writes is its worktree's `HEAD` | an agent-typed sha, checked by the command |
| [D5](#d5) | Refusals exit 2, a failed write exits 1, a written mark exits 0, each printing `mark: <word> — …` | the shape of `close`: exits 0, 1 and 2 | exceptions out of `main` |
| [D6](#d6) | Phase 1 pins each commanded mark's bytes at its reader and the cases W1–W8, green before the builders move | Q367, Q369: a real survivor is a case the refactor keeps; `_red` and `_halt_build` were refused by the mutation run | pinning after the move |
| [D7](#d7) | `release.pre` gets `release_pre_text`; `release.py` tests `release.flag` through `marks.present` | Q358: `present` is the same `lexists` of the same path, a pure move | leaving the f-string |
| [D8](#d8) | `tests/test_contracts.py` holds each `SKILL.md` to the command, and the fakes write through the builders | Q359: the prose and the fakes answer to one source | a phrase scan of the prose (D42) |
| [D9](#d9) | D102 records the command; D57 gets a fix note; the delta modifies the marks requirement and each requirement that spells a commanded write | Q360: a decision is edited where it lives, `docs/decisions.md` (A7) | a new decision with no edit of D57 |

### D1

`main` gains the subparser `mark`: `change-id`, `name`, then the options of the forms, run in the version's worktree or the primary and finding the primary through `primary_of(cwd)`, as `close_command` does. It prints `mark: ok — <name> written`, `mark: fail — <why>` or `mark: cannot run — <why>`. The prose gives each option as `--name=<value>`, so a value that starts with `-` is a value to argparse.

### D2

`MARK_FORMS` maps a mark's name to the options its form takes. The command takes a form when the options given are exactly that form's.

| name | options | builder |
|---|---|---|
| `build.halt` | `--sub-task`, `--stop`, `--evidence` | `halt_text` |
| `build.closing` | none | `head_text` |
| `cut.halt` | `--doubt` and `--at`, or `--failed` | `cut_doubt_text`, `cut_failed_text` |
| `integrate.red` | none | `red_text` |
| `integrate.settled` | `--keeps`, once a note heading | `settled_text` |
| `release.held` | `--reason` | `held_text` |
| `release.flag` | `--prose` | `flag_text` |
| `rescue.md` | `--halt`, `--sub-task`, `--cause`, `--proposal` | `rescue_text` |

`--tree` is allowed on every form. A name not in the table, `build-notes.md` and `integrate.md` among them, is refused.

### D3

Each builder returns one string, the bytes of the mark, and takes every value as an argument: no builder reads the clock, git or the disk. The new ones, at today's bytes ([D6](#d6)):

| builder | text |
|---|---|
| `red_text(day, head)` | `gate red`, `<day>` and `head: <head>`, one line each |
| `settled_text(lines)` | each line of `<heading>: <what the resolution keeps>` |
| `held_text(reason)`, `flag_text(prose)` | the words on one line |
| `cut_doubt_text(change, doubt, at)` | `<change> waits on one doubt: <doubt> · <at>` |
| `cut_failed_text(change, check)` | `<change> failed: <check>` |
| `rescue_text(change, halt, sub_task, cause, proposal)` | the heading and keys of `rescue.md` |
| `release_pre_text(tag, version, seconds, head)` | the keys of `release.pre` |

A value is put on one line by a shared `_one_line`, which `halt_text` already does inline. `diagnosis_text` calls `rescue_text` with `sub-task: none`, its bytes unchanged. `build.closing` takes the existing `head_text`.

### D4

`head:` is `_git(tree, "rev-parse", "HEAD").strip()`; a tree that is no repository, or has no commit, stops the command with exit 2. The forms with a head are `build.halt`, `build.closing` and `integrate.red`. The integrate station runs in the primary, so its prose gives `--tree=<worktree>`; a build gives none.

### D5

| exit | line | when |
|---|---|---|
| 0 | `mark: ok — <name> written` | the mark is written |
| 1 | `mark: fail — <why>` | `marks.write` raised `Unwritten`, a link at the mark among its causes |
| 2 | `mark: cannot run — <why>` | a change id that is no `<digits>-<slug>`, the old layout, a name not in the table, options that are no form of the name, a value empty after trimming, a tree git cannot read |

A refusal writes nothing.

### D6

Phase 1 adds to `tests/test_marks.py` a test for each case of W1–W8. It adds to `tests/test_mark_pins.py` the literal bytes of each commanded mark, read by its reader.

| mark | reader |
|---|---|
| `build.halt` | `build_halt` |
| `integrate.red` | `red_head` |
| `cut.halt`, both forms | `cutter_halt` |
| `integrate.settled`, `rescue.md` | `mtime` |
| `release.held` | `standing` |
| `release.flag` | `present` |

Each passes on the code as it stands.

### D7

`release_pre_text` returns `tag: <tag>\nversion: <version>\ngate: <seconds>\nhead: <head>\n`. `release.py pre` writes it through `marks.write` and keeps its `cannot` answer for `Unwritten`. The reads of `release.flag` in `finish` and `merge` call `mflib.marks.present`; the path stays for the halt's message.

### D8

`tests/test_contracts.py` gains rows of a `SKILL.md` and the marks it commands: a row fails a file that lacks `conduct.py mark <change-id> <name>` for a mark of its row, or that holds the whole word `write`, in any case, then whitespace, then `.minions/changes/<change-id>/<name>` in backticks. That is a rule D102 holds, so it is no scan of a retired name (D37), and the lead-in of `mf-build`'s halt block is reworded with its block. `tests/fake_worker.py` builds the text of `build.halt`, `cut.halt`, `rescue.md` and `integrate.settled` through `mflib.marks`.

### D9

D102 states that the agent-written marks are written by `conduct.py mark`, through the builders of `marks.py`, the readers unchanged. D57 gets a fix note naming it. The spec delta reads the marks requirement as: the module holds no command line of its own and builds each mark an agent writes, so the brief's Q355, "no CLI in `mflib`", and Q360, "no longer offers no command", both hold. `docs/recipes.md` gains the recipe *A mark an agent writes*.

## Tests

Tests are added at the lowest layer. None is end-to-end, none starts a worker, none is deleted or merged.

| layer | adds | counted by |
|---|---|---|
| unit | W1–W8 and the builders' literals, in `tests/test_marks.py` | `uv run pytest tests/test_marks.py --collect-only -q` |
| unit | the literal pins at each reader, in `tests/test_mark_pins.py` | `uv run pytest tests/test_mark_pins.py --collect-only -q` |
| integration | the command over a temporary repository, in `tests/test_mark_command.py` | `uv run pytest tests/test_mark_command.py --collect-only -q` |
| unit | the contract rows and the checker's planted cases, in `tests/test_contracts.py` | `uv run pytest tests/test_contracts.py --collect-only -q` |
| none | `tests/fake_worker.py` changes how it writes its marks and adds no test | `git diff --stat -- tests/fake_worker.py` |

No end-to-end test is added, and none is removed or merged, so the I16 table is empty. T1 and T2 place each pin at its reader and the refusals in one parametrized test.

## Dependencies

None.

## Risks / Trade-offs

- A prose that still says "write `<mark>`" lets an agent write by hand: the contract rows of [D8](#d8) fail it, and a reader still takes any text it takes today.
- `integrate.red`'s date is the clock's day: a test reads it with a pattern, not a fixed day.
- The command is a new surface every station's agent calls. It takes its change id and name from fixed shapes, writes through `marks.write`, which refuses a link, and runs git with the conductor's `NO_HOOKS`.
- A halt written by hand with the old prose still reads: the readers are unchanged.
- A well-formed id that names no version makes an empty folder under the run directory, as a hand-made folder does. The command does not look for a version branch: a cut halt is written before its branch holds a commit.

## Verdict

Ready to build, in the phases of [tasks](tasks.md): pins first, builders next, then the command, the prose and the record.
