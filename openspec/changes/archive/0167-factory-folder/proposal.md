---
bump: minor
version: v0.135
debt: [0152·S2]
---

# Factory folder

The tech debt moves from one git-ignored file on one machine to committed card files under `.factory/debt/`, so a second machine and a cloud line can read and pay it.

Reading map: [design](design.md) holds the rules of the move and the test cost, [tasks](tasks.md) holds the phases: the pins, the home, the readers, converge, the release, the conductor and the record.

## Why

[D16 of the decisions in force](../../../docs/decisions.md) accepts a debt that lives on one machine and names its own end: reopen it when a second person or a cloud run needs to read it. That need is here. A cloud line has no `.minions/debt.md`, and the lock beside the file is a third of `skills/mflib/debtfile.py`, kept only because the file has two writers.

The version also pays `0152·S2`, the one open security card of this repository. A worker-made `chore(release): <tag>` commit passes as the release commit today, so its Markdown-only bound and its fresh gate are skipped. The move publishes the cards, so the card must be paid first, in the release code the move changes.

## What Changes

- Each card is one file under `.factory/debt/`, named by its id (`0162-S3.md`), the card's text as it is today. Every card is committed, a security card too, in a public repository too.
- Converge writes the cards, and commits them once on the version's branch after its last round. The release commit deletes the files of the cards the change's `debt:` list names.
- The old `.minions/debt.md` stays as a fallback: readers read both by id, the committed card winning, and the copy brings the old file's cards into the folder at the first converge or release after the pin. The release that carries the move deletes the old file.
- A new module `skills/mflib/judged.py` holds one judged-head rule and one foreign-commit check. A commit that touches `.factory/debt/` and is no commit of the scripts halts the version.
- The scripts record the shas of their own commits in a mark of the change folder. `release._released` takes only a release commit the scripts made, which pays `0152·S2`.
- The lock code, the one-file filing code and the conductor's rename of `backlog.md` leave.
- The secret scan covers `.factory/`. The threat model says the debt is public in a public repository.

Requirements the delta touches, one line each:

- MODIFIED `Converge keeps a status log`: a halt of the debt step, or one naming the old lock, takes the next event.
- MODIFIED `The plan station reads the target without moving it`: it reads the cards by `git ls-tree` and `git show`, and the old file from disk.
- REMOVED `Every worktree shares the primary's run directory`, ADDED `Every worktree resolves one run directory`: the lock, its break and the run's rename of `backlog.md` leave.
- MODIFIED `A halt stops only its version, and a re-run resumes`: a debt halt needs the person only while its entry stands.
- MODIFIED `Converge continues an unfinished run`: a debt halt is continued at Step 9 when the pool reads clean.
- MODIFIED `The release ships only a reviewed head`: the head is judged by the judged-head rule.
- MODIFIED `An answered converge halt gets one amend round`: a card commit of the scripts neither answers a halt nor stops an answer.
- MODIFIED `Converge bundles the debt cards on the diff's files`: `debt_match.py` reads the folder and the old file, and a bad entry is named.
- MODIFIED `The release does not read the debt`: the paid cards' files leave in the release commit.
- MODIFIED `The release reads the findings files' frontmatter and card lines`: `head:` is judged by the judged-head rule.
- REMOVED `Converge keeps deferred work in one repository debt file`, ADDED `Converge keeps deferred work as cards under .factory/debt/`.
- REMOVED `One module writes and parses the debt file`, ADDED `One module reads and writes the debt cards`.
- ADDED `A debt card is a committed file read by strict rules`, `Converge commits the cards once`, `The release commit pays the cards and the copy backs it`, `The scripts record their debt commits`, `One rule judges a head`, `A foreign commit to the debt halts the version`, `No checker judges a card`, `The folder's name is spelled in the layout module alone` and `A debt halt names its entry and a clean pool resumes it`.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `sdd`: the requirements above.

## Impact

- `skills/mflib/`: `layout.py`, `debtfile.py`, `marks.py`, `statuslog.py` and the new `judged.py`.
- The stations: `skills/mf-converge/scripts/converge.py`, `skills/mf-converge/scripts/debt_match.py`, `skills/mf-release/scripts/release.py`, `skills/mf-ship/scripts/conduct.py`; the cut's `skills/mf-cut-change/scripts/cut_context.py`; the metric scripts `scripts/metrics/debt.py` and `scripts/metrics/run.py`; the corpus `scripts/corpus.toml`.
- Tests: the pin files move into `tests/`, and the tests that touch the debt turn only where [design](design.md#d2) names them.
- Docs and prose: `docs/decisions.md`, `docs/modules.md`, `THREAT_MODEL.md`, `AGENTS.md`, `CONTRIBUTING.md`, `docs/recipes.md`; the skills' prose in `skills/mf-cut-change/SKILL.md`, `skills/mf-plan/SKILL.md`, `skills/mf-release/SKILL.md`, `skills/mf-converge/SKILL.md` and `skills/mf-converge/references/worker.md`; the secret scan's allowlists `.betterleaks.toml` and `skills/mf-bootstrap/templates/.betterleaks.toml.tmpl`, which a test holds free of `.factory/`.
- The living spec and the changelog are the release's and the build's: the delta folds at the release, and each phase writes its entry.
- A project's own cards move at its first converge or release after the pin, not at this release. This version's own code moves no card until the pin after its release.

## Not in this change

- The refactor tickets and their folder.
- The run state's move to `.factory/local/`, the end of the fallback to `.minions/debt.md` and the other repositories' upgrade: these wait for the version that moves the run state.
- A secret scan in the gates of other repositories that run none, and the CRLF findings file in the conductor.
- A card format beyond today's text, and the order the drain takes cards in.
- Another repository's accepted security card, which that repository's first converge after the pin publishes.
- The `cn-` fork and a clone of this line that is not pinned.
