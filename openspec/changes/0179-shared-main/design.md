# Shared main — design

Any number of lines ship into one `main`: a number is reserved on origin, a release reads origin twice, and a lost race recovers by itself in the one case a run can prove. Verdict: ready to build, in the phases of [tasks](tasks.md).

## Context

On 2026-12-08 a local line and a cloud line both took 0176 and both released v0.140.0. The cloud pushed first. The local push was refused (10 ahead, 9 behind) and halted the run all night, and a person reset main and a tip by hand.

These facts of the code made the clash possible:

- `_next_id` in `skills/mf-ship/scripts/conduct.py` reads local state alone.
- `check_id` in `skills/mf-cut-change/scripts/cut_pre.py` wants a number strictly above every other.
- A release reads origin only at a run's start, and `_origin_holds` counts a tag by its name.
- A refused push halts the run, and `release.py pre` halts on a tag that names another commit.

```
cut ──▶ build ──▶ converge ──▶ [read 1] pre ──▶ fold ──▶ finish(gate) ──▶ [read 2] merge ──▶ push ──▶ delete mf/changes/N
 │                                │                                          │                  │
 reserve mf/changes/N             moved: integrate                           moved: drop tip,   refused, own release only:
 on origin, create-only                                                      integrate          reset main, drop tip, integrate
```

## Goals / Non-Goals

Goals:

- Lines cut, build and release into one `main` with no person between them.
- A lost race costs one more integrate and release, not a night.

Non-Goals:

- A lock server, or a queue shared across machines.
- A local main holding more than this run's one release past origin: it halts as now.
- A cloud machine pushing tags: CI's `tag` job still tags ([D97](../../../docs/decisions.md#d97--ci-tags-a-release-that-reaches-main-untagged)).

## Decisions

| id | decision | because | rejected |
|---|---|---|---|
| [D1](#d1) | Any number of lines ship into one `main`; a new decision D101 says so and amends D86, D20, D47 and D100 | the person runs a cloud line and a local line, and more to come | keeping D86's one line, which nothing enforced |
| [D2](#d2) | A number is reserved by a create-only branch `mf/changes/<NNNN>` on origin, pushed in `cut` under the queue lock | the cloud proxy refuses a push that is not a branch, the empty lease makes origin refuse a branch that stands at another commit, and the push reads one at this commit as up to date, which counts as refused | a tag, a plain push (it takes a fast-forward), a file on `main` |
| [D3](#d3) | The cut check asks the number be unique, not strictly above | a reserved lower number is legal once lines run side by side | keeping "above", which makes a cloud 0190 fail a local queue's cuts |
| [D4](#d4) | The release reads origin under the merge lock before `release.py pre`, and again after `finish`'s gate before `merge` | the gate holds a release for minutes, so the window must close at the merge | one read at the start |
| [D5](#d5) | A refused push recovers with no person when local main is past origin by exactly this run's one release merge; `RACES` lost races in a row halt the version | the narrow case is the one a run can prove its own, and lines must not loop | recovering any divergence, a person for every refusal |
| [D6](#d6) | `_origin_holds` holds by commit, and `release.py pre` drops a tip whose tag names a release the default branch holds | another line's tag of the same name blocked the drop | holding by name |
| [D7](#d7) | The two new halt texts are spelled in `skills/mflib/halts.py` | the structure test refuses halt words outside `skills/mflib/` | spelling them in `conduct.py` |
| [D8](#d8) | `ci.yml` ignores pushes to `mf/changes/**`; the reservation points at a commit origin already holds | every branch push runs CI, and macOS runners are scarce | a reservation commit of its own |
| [D9](#d9) | Integrate and the card ids need no work | integrate renumbers a branch's new decision ids and their citations, and a card id follows its change's number | a rule for change numbers in integrate |

### D1

D101 states the rule and its limits: any number of lines, one origin, the reservation, the reads before `pre` and before `merge`, the narrow recovery. D86 keeps its heading and says it is amended; D20 says a number is reserved, unique and not in cut order across machines; D47 says a release reads origin before its merge and a refused push of one release recovers; D100 gains the race words. The edits are where the decisions live, per A7.

### D2

New names in `conduct.py`: `RESERVE` is the ref prefix `refs/heads/mf/changes/`, `RESERVE_TRIES` is 8, `_origin_numbers` lists origin's reservations, `_reserve` pushes one and `_unreserve` deletes one. The push is `git push --no-verify --porcelain --force-with-lease=<ref>: -- <url> <sha>:<ref>` through `_remote`, and `<sha>` is what `refs/remotes/origin/<default>` names, a commit origin holds. Every line at one origin tip pushes that same `<sha>`, and git reads a ref already at `<sha>` as up to date and exits 0 before it tests the lease, so the number is taken only when the push's porcelain line for `<ref>` flags `*`, a new ref; a `=` line, up to date, is a refusal like a `!` line.

- **Kept origin only.** A first read is a run's alone ([D51](../../../docs/decisions.md#d51--a-worker-runs-in-an-os-sandbox-and-no-worker-pushes), and `_read_url(primary, first_read=False)`). A repository with no `origin`, or one no run kept, makes no remote call and reserves nothing, as today.
- **A kept origin that cannot be read** stops `cut` with `Stop(2, …)` before any reservation, models file or queue entry.
- **A refusal** is read back: when `ls-remote` lists the branch, `_next_id` runs again, now counting it, and the push is tried again. A refusal with no such branch, or a missing `refs/remotes/origin/<default>`, stops `cut` with exit 2.
- **Never forced.** The empty lease expects the ref absent, so the push creates a branch and never moves one that stands at another commit; one that stands at `<sha>` is read back as taken, through the `=` flag, so the number is never taken twice.
- **The end of a reservation** is in `Run.push`, after a push of the default branch lands: each `mf/changes/<NNNN>` that origin lists and whose number the pushed tip's `openspec/changes/archive/` holds is ended. The pushed tree is the source, so no old tip is needed, and the push of `advance`, of a run's start and of its close all end it. `_unreserve` lists the refs first and pushes `:<ref>` only for one that stands, so a change cut by hand logs nothing. A failure is logged as a `sync` event and halts nothing; a number is the key, so a hand-cut twin of a reserved number can end its reservation, which the risks name.

`_next_id` also counts the trees of `refs/remotes/origin/<default>`, so a number another line already released is seen without a remote call. It cannot see a release pushed since the last read: see [Risks](#risks--trade-offs).

### D3

`check_id` fails only when another change holds the same number: on the default branch, on an open version, in the archive or in `cuts/`, the change's own id apart. `_held` takes the change id and skips that name. The failure text is `the number is held by <name>`, `<name>` the first holder in name order.

### D4

`Run.read_origin(change, tree=None)` is new and runs only under `self.merging`. It first fetches origin's default tip through `_fetch_tip`, which `_fetch_default` calls and which moves no branch. Given a `tree` whose `HEAD` has that tip as no ancestor, and only after that fetch succeeded, it removes the local tag `_tag_of(primary, change)` names when that tag is on the tree's `HEAD`.

It then reads origin as a run's start does (`_unpushed` with `first_read=True` and `start=True`): fast-forward local main when behind, make the local tag of each release origin holds.

It returns True when local main moved, False when not, and None when origin cannot be read (the run goes offline, as `ask` does at its `Unreachable`). A `Stop` of `_unpushed`, as for a foreign commit past origin's tip, halts the version through `advance`'s own `except Stop`. With no `origin` it returns False and calls nothing.

- **Read 1** runs in `advance` at `stage == "release"`, before `released_by(…, "pre", …)`. True sends the loop back to `self.stage`, which reads `integrate`.
- **Read 2** runs between `finish` and `merge` in `finish_release`, as `read_origin(tree)`. When origin's default branch is no ancestor of the release tip, the tag goes first, then the fast-forward and the tags, and `finish_release` returns None. `advance` reads `False` as a failed step and `None` as a lost race: it counts it in `Run.races` and goes back to `self.stage`.
- **The tag first.** A tag made from origin's release before our own is deleted would name a commit that is not ours, and the next `next_tag.py` would pick the taken version.

### D5

`Raced` is an exception of `conduct.py` that is no `Stop`. `Run.push` raises it after a recovery, and `Run.advance` catches it around `push_left` and goes back to `self.stage`. `Run.races` maps a change to its lost races, cleared at its release.

`Run.recover(change, url)` runs only while `Run.racing` names a change, which is `advance`'s push of a release, when a push of `refs/heads/<default>` is refused and `ls-remote` reads. The start's push and the close's push never recover. `Run.push_left` fetches origin's default tip through `_fetch_tip` before its `_unpushed` while `Run.racing` names a change, so a tip this repo lacks no longer halts before the push. `Run.recover` fetches again, and recovers only when all of these hold; any other case halts the run as now:

- Origin's tip is no ancestor of local main: origin moved past what the run last read.
- The first-parent commits of local main past its merge-base with origin's tip are exactly one, a merge whose second parent is the tip the version's worktree holds, and `_merges_a_release` says it merges a release.
- The primary and that worktree are clean.

Then, in this order: `git reset --hard <origin tip>` in the primary, `git tag -d <tag>`, the tags of origin's releases, and one `sync` event with `halts.raced`. A loss that makes `Run.races` reach `RACES` raises `Stop` with `halts.race_limit`, which halts the version and not the run. A lost race at the read before `merge` counts the same. `RACES` is 3.

### D6

`_origin_holds` keeps its reads and changes its test: a listed tag line holds only when its sha is this release commit, a `^{}` line or a lightweight tag. The default-branch test stays: the tip is an ancestor of origin's default. `release.py _again` calls `_tag_commit` and, when the tag names a commit that is an ancestor of the default branch, drops the tip and leaves the tag. `_release_tip` routes that case to `release`, not to "tagged on another commit". `Origin.holds` of a release run by hand still reads by name.

### D7

`RACE` is `lost the race`. `raced(tag)` returns `lost the race — <tag> dropped, back to integrate`. `race_limit(tag, limit)` returns `lost the race <limit> times in a row — <tag>: a person reads the version`. `HALT_WORDS` of `tests/test_structure.py` gains `lost the race`, per the recipe *A halt kind* of `docs/recipes.md`.

### D8

`ci.yml`'s `push:` becomes `branches-ignore: ['mf/changes/**']` with `tags: ['**']`, since a trigger that names only branches stops running for a tag push. The `tag` job's `if` is unchanged.

### D9

A change number is held by one change after its reservation, so integrate renumbers nothing for it. A card's id and file are `<NNNN>-<id>`, so lines no longer share a card file.

## Tests

The change adds tests at one layer, unit and integration over local git, and no browser run.

| layer | added | command |
|---|---|---|
| unit | the reservation, check, read, recovery and halt-text cases of `tests/test_shared_main.py` | `uv run pytest --collect-only -q tests/test_shared_main.py` |
| integration | the two-clone race of `tests/test_shared_main.py`, marked `slow` | `uv run pytest --collect-only -q -m slow tests/test_shared_main.py` |
| end-to-end | none | `git grep -c playwright -- tests` prints nothing |

- **The race test is integration** ([T1](../../../CODING_STANDARDS.md)): a bare origin and a clone for each line are the least that can fail for an interleaving of lines. No test reaches that state, so none can be extended ([T2](../../../CODING_STANDARDS.md)).
- **`tests/test_cut_pre.py`** edits the case of `check_id` that expects "not above 4" and the case row `_lower_than_a_reservation`; neither is deleted.
- **`tests/test_structure.py`** gains the word in `HALT_WORDS`, and `tests/test_halt_pins.py` pins the new texts.
- **Existing cases the new reads and the recovery can turn red**, each fixed in its own file: `tests/test_queue_pins.py`, `tests/test_conduct.py`, `tests/test_local_pins_run.py`, `tests/test_local_pins_push.py`, `tests/test_mark_pins.py` and `tests/test_release.py`.

No test is deleted or merged, so there is no table of retired tests.

## Dependencies

None.

## Risks / Trade-offs

- **A release pushed since the last read.** A line that released and deleted its reservation after another machine's last read leaves the number free to that machine, until its next release read. The release's reads narrow it; nothing closes it.
- **The first cut of a repository no run kept** reserves nothing on origin. A run's start keeps origin, so only that first cut is open.
- **`reset --hard` in the primary** is the conductor's, never a worker's, and only in D5's case. A clean tree and one release merge are its guards.
- **A person who can push a branch** can squat a number with `mf/changes/<NNNN>`. Origin's write access is already the trust root ([THREAT_MODEL](../../../THREAT_MODEL.md)).
- **A stale reservation branch** stays when a delete fails or the run is offline at the push. It blocks that number only, and a person deletes it.
- **A hand-cut twin.** A change cut by hand reserves nothing, and `check_id` reads no remote. If it shares a number with a reserved change, the release of the one ends the other's reservation; the number is still unique among reserved changes.
- **A push by hand** of a release, `/mf-release` or the remedy of a halt, goes through no `Run.push`, so its reservation stands until a person ends it. It blocks that number only.

## Verdict

Ready to build in the phases of [tasks](tasks.md). Each is rated `moderate`; the gate runs at the close. The reservation comes before its check, the reads before the recovery, and the race test and the record last.
