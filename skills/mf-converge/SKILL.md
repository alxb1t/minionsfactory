---
name: mf-converge
description: Converge a built change through its conductor script — `conduct.py converge` freezes the diff, fans out conformance and adversarial as fresh read-only workers, reads their verdicts from disk, runs one fix pass and re-verifies, to a cap of three rounds. Use when every phase of a change is built and committed and the branch needs converging before release.
license: Apache-2.0
compatibility: Part of the MinionsFactory suite, installed whole by make install-skills and never alone. Needs uv, git, and Claude Code or Codex.
---

# mf-converge — run the converge script

> **You start the script and relay what it prints. You judge nothing.** [`converge.py`](scripts/converge.py) conducts the
> loop; its checkers, its fixer and its verify workers are fresh processes it starts. You do not review, fix or release:
> `mf-release` finalizes, in a separate session.

`mf-ship` calls the same script in-process; this skill is its other front, per D78 in `docs/decisions.md`.

```
  preconditions ─▶ freeze ─▶ checkers ─▶ verdicts ── clean ─▶ pickup ─▶ debt ─▶ report
                                 ▲           │ a blocker
                                 └─ verify ◀─ fix              cap three rounds
```

## Parameters

| parameter | holds | none given |
|---|---|---|
| `change-id` | the change to converge | inferred, as below |
| `conformance=`, `adversarial=` | `<model>/<effort>`, `default` for none; or `skip`, which stubs that checker | the models file's table, else the executor's default |
| `fix=` | `<model>/<effort>`: the fixer's, whatever card it is sent; it runs on the executor its table names, Claude when it names none, and a Codex fixer at a limit halts the version | the models file's table, else the executor's default |
| `grant=yes` | one round past the cap, for a cap the person granted | no grant |
| `--executor` | `claude` or `codex`: the host every worker runs on | `claude` |

Without a `change-id`, the candidates are the directories `git ls-files openspec/changes/ ':!openspec/changes/archive/'`
lists, and the candidate's branch is its id. None, several, or a current branch that differs → **halt**, naming them. Echo
`change-id: <id> (inferred: the one active change; branch <branch> agrees)`.

## Run it

From the primary checkout, in the foreground, and wait — never end your turn while it runs:

```sh
uv run --script <this package>/../mf-ship/scripts/conduct.py converge <change-id> [conformance=…] [adversarial=…] [fix=…] [grant=yes]
```

`<this package>` is this installed skill's folder. `uv` missing → **halt**, naming it.

## What it prints

Each status-log event as it writes it, `HH:MM:SS · round N · <event> — <detail>`, to
`.minions/changes/<change-id>/status_log.md` in the run directory; then its last lines:

| exit | last lines | means |
|---|---|---|
| 0 | the close-out: verdicts and rounds, each blocking card's end state, each `inconclusive` section and fix note, the debt, the gate's exit; then `Next: /mf-release, in a fresh session.` | converged |
| 1 | `converge: halt — <reason>`; the log's `halt` line ends ` · head <sha>` | halted: a cap, an amend, a red gate, a worker that failed twice |
| 2 | `converge: cannot run — <why>` | no OS sandbox, no worktree, an executor not on `PATH`, a bad argument |

The Steps its functions name: 1 preconditions · 2 freeze · 3 dispatch · 5 verdicts · 6 fix · 7 verify and the cap · 8 pickup ·
9 debt · 10 report. It loads `bundle.py`, `debt_match.py`, `skip_stub.py`, `open_cards.py`,
`plan_check.py`, `evidence.py`, `gate_integrity.py` and `overlap.py` from its folder, `../../mf-integrate/scripts/integrate.py` for `replay`,
`../../mflib/layout.py` for the run directory's paths, `../../mflib/line.py` for the roles and their card prefixes,
`../../mflib/progress.py` for the `## Progress` list, `../../mflib/marks.py` for its reads of `plan-check.txt` and
`build.done` and its lines of `debt.record`, `../../mflib/statuslog.py` for each status-log event,
`../../mflib/findings.py` for its reads and writes of a findings file, `../../mflib/debtfile.py` for its reads and
writes of the debt cards, `../../mflib/judged.py` for the judged-head rule and the foreign-commit check,
`../../mflib/commits.py` for the amend and debt subjects and the trailers,
`../../mflib/halts.py` for the debt step's halt leads, `../../mflib/git.py` for the debt commit's git options, and
`../../mflib/statefile.py` for its reads that follow no link; it runs
`gate_run.py`, `gate_check.py`, `plan_check.py`, `make -n gate`, each `Verify:` a catch-up's range adds and each card's
**Still true?** command under the host's sandbox. The events, each halt and each worker's inputs are in `converge.py`'s
functions' docstrings. What a worker reads is in [the worker reference](references/worker.md), [fix](references/fix.md) and [verify](references/verify.md).

## Report, then stop

Relay the close-out as printed, or the halt in full, and the exit code. On a halt, the last line names its answer — an amend
commit, a fixed gate, `/mf-ship grant <change-id>` — then `/mf-converge` again: a re-run resumes from the status log.
A halt a worker's exit or timeout caused, with no verdict read, needs no answer: the conductor runs it again at the same
`HEAD`, once a run. A hand converge reads the version's `models.toml`: each checker's and the fixer's models, and a
checker's `skip`, each argument over the file.

## Never

- **Never review, fix or judge in your own context**, and never report a verdict the script did not print.
- **Never edit a findings file, the status log or a card file under `.factory/debt/`.** The script and its workers own
  them; a commit of yours that touches the folder halts the version.
- **Never weaken the gate**, archive, fold, tag, merge or push.
- **Never write a secret or a real absolute path from the machine the run is on** into a tracked file.
