# MinionsFactory

**Disciplined feature development with coding agents, shipped as skills.** Each station of the line is an `mf-*`
skill, and a person conducts them. The skills carry these practices: **grill** an idea until its decisions are
settled, write it as a **spec-driven change** with checkable acceptance, and close it with a **check loop** of
fresh readers before it is released.

## The line

One change goes from an idea to a tag on the default branch.

```
   plan ────▶ cut ───────────▶ build ────▶ converge ──────────▶ release      the stations
     │         │                 │            │                    │
  mf-plan    mf-cut-change    mf-build     mf-converge          mf-release    the skills
                                     conformance ‖ adversarial

   conducted by a person, or by mf-ship: a script that starts each station as a fresh agent process
```

Each skill is the authority on what it does; this table is a map, not a summary.

| skill | what it is for |
| --- | --- |
| [`mf-plan`](skills/mf-plan/SKILL.md) | grill a version to settled decisions and write the brief the cut reads |
| [`mf-bootstrap`](skills/mf-bootstrap/SKILL.md) | write a new repo's starting files and commit them, once, before the first cut |
| [`mf-cut-change`](skills/mf-cut-change/SKILL.md) | cut a change from a settled grilling, written to `mf-build`'s input contract |
| [`mf-build`](skills/mf-build/SKILL.md) | build the active change, one phase per pass, to a green gate |
| [`mf-simplify`](skills/mf-simplify/SKILL.md) | simplify a built change's own lines, gated per angle, before review |
| [`mf-converge`](skills/mf-converge/SKILL.md) | conduct the end-of-change conformance ‖ adversarial loop, judging nothing itself |
| [`mf-integrate`](skills/mf-integrate/SKILL.md) | merge the default branch into the next version by fixed rules and the union of what both sides only add, when its base moved |
| [`mf-release`](skills/mf-release/SKILL.md) | verify, fold, archive, cut the changelog, tag — then, on a yes, merge and push |
| [`mf-ship`](skills/mf-ship/SKILL.md) | take every cut version to the default branch unattended — build, converge, integrate, release — and each brief queued with `conduct.py cut` |
| [`mf-rescue`](skills/mf-rescue/SKILL.md) | read a halted version's halt under `mf-ship`, then amend its plan or write a diagnosis for the person |
| [`mf-supervise`](skills/mf-supervise/SKILL.md) | answer, under a version's switch, a halt its rescue diagnosed or was spent on, with one checked amend of its plan, or a settle of an integrate note for integrate to commit |
| [`mf-review-metrics`](skills/mf-review-metrics/SKILL.md) | draw one page of review metrics across repos — per role, executor and model — from past findings; an operator tool |
| [`mf-ui`](skills/mf-ui/SKILL.md) | show every project's versions, stages, workers and what needs you as one live page on loopback; an operator tool |
| [`mf-mutate`](skills/mf-mutate/SKILL.md) | make the mutants of a Python region by fixed operators, run each in a scratch copy against the tests named, and list the survivors; an operator tool |

## Install

One MF release is pinned per machine ([D55](docs/decisions.md#d55--one-pinned-mf-release-per-machine)): run in this
checkout, `make install-skills` exports a tag's `skills/` into `~/.local/share/minionsfactory/<tag>/` and links every
`mf-*` on `~/.claude/skills` and `~/.agents/skills` there. While a run is live the links stay; the last run to end moves
them to the pending or newer release.

```bash
make install-skills              # the newest tag origin holds, then each newer one
make install-skills TAG=v0.55.0  # hold this tag
make install-skills TAG=live     # hold this checkout, to work on the skills
make uninstall-skills            # remove the links into a release or this checkout
```

A bare install reads the `origin` URLs a run kept: run `/mf-ship` once first, or install with `TAG=<tag>`.

## Execution

Every host runs MF's own method: `mf-simplify` in the build, conformance and adversarial at one depth.
The host must support instruction loading and, for convergence, fresh subagents or fresh agent processes whose
completion and findings the conductor can read. Workers may run sequentially over the same frozen head and need no
remote review service. Converge's conductor is a script and judges nothing; conformance runs on the mid tier,
adversarial on the strongest, conformance reading a bundle of what the change cites; the fixer always runs on the mid
tier, and every fix is verified by the checkers the plan keeps
([D64](docs/decisions.md#d64--converge-spends-where-judgment-is)).

Use each host's syntax to load the `mf-*` instructions.
Authentication and provider configuration belong to the operator. Model suggestions use offered menus and
supported controls; they do not change configuration.

Compatibility evidence belongs in the change's [smoke record](openspec/changes/archive/0027-migrate-to-agents/design.md#smoke-evidence).
Hosts without live evidence are described by required capabilities, not labeled tested.

## What a target repo needs

A layout on disk, and nothing else
([D18](docs/decisions.md#d18--the-contract-with-a-target-repo-is-a-layout-on-disk)). `mf-bootstrap` writes
it into a new repo; the other skills install nothing.

```
<target>/
├── openspec/specs/      the living spec
├── openspec/changes/    the active change, and the archive
├── Makefile             with a `gate` target
├── AGENTS.md            what is true of this repo
└── .minions/            run output, gitignored
```

`mf-bootstrap` also writes `CHANGELOG.md`, `README.md`, `CODING_STANDARDS.md`, `CONTRIBUTING.md`, `THREAT_MODEL.md`
and `docs/decisions.md`; a repo without them still works
([D46](docs/decisions.md#d46--a-repos-own-rules-live-in-its-coding-standards-and-contribution-guide),
[D48](docs/decisions.md#d48--a-repos-architecture-decisions-and-threat-model-have-a-known-home)).

`metrics/catalogue.toml` is optional: a repo that declares it gets its metrics measured at every change, and one
that does not is told so ([D43](docs/decisions.md#d43--project-health-is-measured-per-change-from-the-repos-own-catalogue)).

## Parallel workspaces

Versions are built side by side, each in its own worktree beside a primary checkout that stays on the default
branch ([D44](docs/decisions.md#d44--versions-run-side-by-side-in-worktrees-one-primary-merges-them)). A repo opts
in by declaring `Worktrees:` in `AGENTS.md`; every worktree shares the primary's run directory, `.factory/local/` (`.minions/` before a repo's first run moves it),
save the gate's own junit report, which sits in the checkout that ran it, and the release merges in the primary.

```
<container>/
├── <repo>/            the primary checkout, named after the repository, on the default branch; .factory/local/ lives here
├── 0033-<slug>/       a version's worktree, made by mf-cut-change, or by the run for a cut queued with
│                      conduct.py cut; its gate writes .factory/local/test-report.xml here
└── 0034-<slug>/       another, built side by side
```

MF declares `Worktrees: ../`, which names the folder holding its checkout. Move it into a container before the next
cut:

1. Move the checkout to `<container>/<repo>` through a temporary name, since the container takes the checkout's
   name: `mv <repo> <repo>.tmp && mkdir <repo> && mv <repo>.tmp <repo>/<repo>`.
2. Rebuild the environment from `<container>/<repo>`, since `.venv` records the old path:
   `rm -rf .venv && uv sync --locked`.
3. Re-pin the skills from `<container>/<repo>`, since the install's `source` still names the old path:
   `make install-skills TAG=<tag>`, the tag linked now. This holds the tag; once a run at the new path has kept
   `origin`'s URLs, a bare `make install-skills` follows releases again.
4. Update the planning side's path to the repo.

A version whose base moved is brought onto the default branch by `mf-integrate`, run in the primary
([D45](docs/decisions.md#d45--one-station-merges-the-default-branch-into-the-next-version)).

## The cloud

A cloud session ships a version with `mf-ship`, once its environment's setup script has made the machine ready
([D85](docs/decisions.md#d85--a-cloud-environments-setup-script-is-a-script-of-this-repository)).

The environment:

- **Network:** Limited, with package managers allowed.
- **Variables:** `TMPDIR=<home>/mf-tmp`, the session user's home. The conductor stops where `TMPDIR` lies in a
  repository, and the setup script cannot set it.
- **Setup script:** clone MinionsFactory at a tag, then run `python3 scripts/cloud_setup.py` in the clone. It runs as
  root:

  ```bash
  git clone --depth 1 --branch <tag> <MinionsFactory's URL> mf
  cd mf && python3 scripts/cloud_setup.py
  ```

The script installs `bubblewrap`, `socat` and `procps`, `uv`, `betterleaks` and `openspec`, makes `mf-tmp`, writes
`ship.toml` with `tags = false`, `log = true` and `run_usd = 40`, installs the skills at the tag, and reads back that the
OS sandbox applies. Its last
line is `cloud_setup: ready`; `cloud_setup: failed — <step>: …` exits 1, and `cloud_setup: refused — <reason>` exits 2
for a machine that is not Linux, a user that is not root or a clone at no tag. A second run says each step stands.

The session's prompt cuts the version, then waits on the run in the background:

```
Queue the brief <path>: run `uv run --script ~/.claude/skills/mf-ship/scripts/conduct.py cut <slug> <bump>
brief=<path> --executor claude`. Then run `uv run --script ~/.claude/skills/mf-ship/scripts/conduct.py wait`
in the background, and report its last lines when it ends.
```

`wait` prints the run log's new lines and `wait: live · +<n> lines` at every poll, which keeps the VM up, then
the lines the run's close wrote, `wait: ended` and `status`'s lines.

The line's session prompt, which a routine starts a session with, takes the next version of the roadmap
([D107](docs/decisions.md#d107--the-line-runs-itself-one-session-a-version)):

```
Run `uv run --script ~/.claude/skills/mf-ship/scripts/conduct.py line --loop`. If its exit is not 0, stop and say
its last line. Else run `mf-plan decide=recommended` for the row it names. Then run
`uv run --script ~/.claude/skills/mf-ship/scripts/conduct.py wait` in the background, and when origin lists the
release's tag, run `make install-skills TAG=<tag>`.
```

`log = true` pushes the run log to the branch `mf/log` of `origin`, and `line` reads it from there; `run_usd = 40`
stops a run, with the cause `budget`, once its workers have cost that many dollars. A `ship.toml` that stands is kept:
add both keys to it by hand. A reservation whose run line is 6 h old is stalled: `line --loop` says `loop: stalled
<NNNN>` and stops. End it with `git push origin :refs/heads/mf/changes/<NNNN>`; the next loop plans the row again.

- **The tag:** the cloud pushes the default branch and no tag, so `report` reads `default pushed, tag local`. CI's `tag`
  job tags the release on `origin` once the gate passes on the merge
  ([D97](docs/decisions.md#d97--ci-tags-a-release-that-reaches-main-untagged)). The next run on a machine that pushes
  tags finds it listed.
- **Any number of lines ship into one `main`**, across machines: a cut reserves its number on `origin` as the branch
  `mf/changes/<NNNN>`, a release reads `origin` before its merge, and a release that loses the race goes back through
  integrate ([D101](docs/decisions.md#d101--any-number-of-lines-ship-into-one-main)).

## This repo's gate

**`make gate`**: lock sync · format · lint (`D` docstrings + `ANN` annotations) · strict type-check · tests. The
`Makefile` recipe is the one list of its commands, so this page names the target and does not copy them. CI
(`.github/workflows/ci.yml`) runs `make gate` on every push.

## Docs

Start at the [docs map](docs/README.md). It links [the principles](docs/principles.md) and [the
decisions](docs/decisions.md). What shipped, per version, is in [`CHANGELOG.md`](CHANGELOG.md).
