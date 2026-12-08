# CI tags a release that reaches main untagged — design

A `tag` job in CI runs one script that tags on origin each release `main` holds without its tag; the release rule it needs moves into the home, where the run's start uses it too. Verdict: ready to build, in the phases of [tasks](tasks.md).

## Context

A release tag is made locally by `release.py`, an annotated `vX.Y.Z` on the `chore(release): vX.Y.Z` commit. The merge into `main` has that commit as its second parent and its tree. A cloud machine sets `tags = false` in `ship.toml` and pushes no tag.

A run's start already makes each missing local tag on the releases origin's `main` holds, in `conduct.py`, reading history in the conductor's scratch repo. A machine that pushes tags then pushes them, so a cloud version is tagged on GitHub only when a MacBook runs next.

CI runs on every push and pull request with `contents: read`, in the jobs `gate`, `root` and `macos`; the gate lints `ci.yml` alone with zizmor, and `tests/test_cloud_setup.py` pins the `root` job's text. GitHub starts no workflow run for a tag pushed with the workflow's token.

## Goals / Non-Goals

Goals:
- A release that reaches `main` without a tag on origin gets its tag from CI, after the gate passes on the merge.
- One rule finds the release commits: the run's start and the script share it.

Non-goals:
- CI on the made tag; a personal access token; a dispatch.
- The run kit: the session, its results file and the MacBook's chain script, which the operator owns.
- Card 0000·U1.

## Decisions

| id | decision | because | rejected |
|---|---|---|---|
| [D1](#d1) | A minor: D97 and a requirement; D86 amended | it adds a decision and a requirement | a patch, which adds neither |
| [D2](#d2) | The rule is `held` of `skills/mflib/releases.py`, reading through the caller's git | one rule, not two; the home runs no git | a copy in the script; the script loading `conduct.py` |
| [D3](#d3) | `scripts/release_tags.py` tags on origin what lacks a tag, the full scan of `HEAD` | the scan heals a tag a run missed | a scan of the pushed range only |
| [D4](#d4) | The token reaches the push alone, through git's environment config | no token in argv or in `.git/config` | `persist-credentials: true`; the token in a URL |
| [D5](#d5) | The `tag` job: after the three, on a push to `main`, `contents: write` on that job alone | a tag only on a green tree; the grant stays small | a grant on the workflow; a job on every push |
| [D6](#d6) | No CI run on an Action-made tag; no PAT, no dispatch | the gate passed on the merge, whose tree is the release commit's | a PAT; a dispatch |
| [D7](#d7) | The record: D97, D86 amended, the delta, README, THREAT_MODEL | what the job changes, said where a reader looks | a spec edit in the build |
| [D8](#d8) | Card 0169·R3 is paid; card 0000·U1 is not | R3's fix is naming `docs/modules.md` in a task; U1's is a design change | taking U1 |
| [D9](#d9) | The phases `rule`, `script`, `job`, `record`, each moderate | the rule before its second user, the job after its script, the record last | a single phase |

### D1

A minor, because the change adds the decision D97 and a requirement. The delta is [specs/sdd/spec.md](specs/sdd/spec.md).

### D2

`held(git, base)` returns `{tag: commit}` for each first-parent merge of `base` whose second parent says `chore(release): <tag>`, `<tag>` a full match of `vX.Y.Z`, and whose tree is the merge's own. It is the rule `conduct.py` holds today with the git call lifted out. `git` is `judged.Git`, the home's type for a caller's runner, as `judged.commits` takes it. `releases.py` checks the runner's exit itself and raises `judged.GitFailed` on a non-zero one; `judged._run` is private and stays so, and `judged.py` is not edited. The few lines of that check are a deliberate copy; making `_run` public is a change of its own.

`_make_tags` keeps its name and its callers. It passes a runner that returns `(0, _history(primary, *args))`, so a failed read still halts with exit 2 and the run's scratch repo still reads the history. The home runs no git and a script loads no conductor ([D83](../../../docs/decisions.md#d83--the-code-is-layered-with-named-seams-held-by-the-gate)).

```
conduct.py _make_tags ──▶ mflib.releases.held(runner over _history, base)
scripts/release_tags.py ─▶ mflib.releases.held(runner over git, "HEAD")
```

### D3

The script runs in a checkout, as the job does, in the current directory. It lists `refs/tags/` on `origin` with `git ls-remote --tags --refs origin`, takes `held` of `HEAD`, and for each tag origin does not list:

1. makes the annotated tag, `git tag -a -m <tag> <tag> <commit>`, with `-c user.name` and `-c user.email` of the Actions bot, when no local tag of the name stands;
2. pushes `refs/tags/<tag>:refs/tags/<tag>`, no other refspec, no force, when the local tag is annotated, its message is the tag, and it peels to the release commit;
3. leaves any other local tag of the name unpushed, a lightweight one, one with another message or one that peels elsewhere, and says so.

It prints one line a tag: `release_tags: pushed <tag>`, `release_tags: stands <tag>` for a tag origin lists, `release_tags: kept <tag> — a local tag is not the release's annotated tag`, or `release_tags: failed <tag> — <why>`.

A tag that fails does not stop the others: the script goes on through every tag. A tag fails when git cannot make it, or when the push is refused or does not complete.

Exit 0 when nothing failed, 1 when a tag failed, naming each failed tag, 2 when `origin` or `HEAD` cannot be read. A tag origin lists is never moved, so a MacBook's tag pushed minutes before makes the job a no-op.

### D4

The job's checkout keeps `persist-credentials: false`. The script reads `GITHUB_TOKEN` from the environment. When it is set, `origin_env` returns the process environment with these laid over it, for each call that reaches `origin`, the listing and the push:

```
GIT_CONFIG_COUNT=1
GIT_CONFIG_KEY_0=http.https://github.com/.extraheader
GIT_CONFIG_VALUE_0=AUTHORIZATION: basic <base64 of x-access-token:<token>>
```

The token is in no argument and in no file git writes. Unset, `origin_env` adds nothing, which is how a test reaches a local origin.

### D5

```
  tag:
    needs: [gate, root, macos]
    if: github.event_name == 'push' && github.ref == 'refs/heads/main'
    runs-on: ubuntu-latest
    timeout-minutes: 10
    permissions:
      contents: write
    steps: checkout (fetch-depth 0, persist-credentials false)
           uv at the version of the other jobs, enable-cache false
           uv run --script scripts/release_tags.py, env GITHUB_TOKEN: ${{ github.token }}
```

The workflow's own grant stays `contents: read`; `contents: write` stands once. Actions are pinned by the SHAs the other jobs use. `enable-cache: false` keeps a cache from a pull request out of a job that holds a write token.

If zizmor flags the grant as `excessive-permissions`, that line alone carries `# zizmor: ignore[excessive-permissions]` and a `# why:` line above it naming this decision; no other finding is suppressed. A test pins the job's text, as the test of the `root` job does.

### D6

A tag pushed with the workflow's token starts no run, so the made tag has no CI run of its own. The job tags only after `gate`, `root` and `macos` passed on the merge, whose tree is the release commit's, so the tag stands on a tree CI has run. The job uses no personal access token and sends no dispatch.

### D7

D97 is placed after D95, in the cloud group of *Repo conventions*, with **Amends:** D86; D86's *Why* line points to D97. `README.md`'s tag lines say CI tags the release and the next run on a machine that pushes tags finds it listed. `THREAT_MODEL.md` names the job's write token under the `.github/*` surface and the CI tag beside `tags = false`. The living spec is folded from the delta at the release, not edited in the build.

### D8

Card 0169·R3 fires on the next change that edits the module map: this change edits it, and its tasks name `docs/modules.md`. The release pays the card. Card 0000·U1 fires on a version that opens README, THREAT_MODEL or the decisions, and its fix is a design change: left open.

### D9

```
1 rule    ── mflib.releases.held; conduct.py's start uses it
2 script  ── scripts/release_tags.py, bare-origin tests, the module map
3 job     ── ci.yml's tag job, its text pinned
4 record  ── D97, D86, README, THREAT_MODEL
```

Each phase is moderate: settled text and logic with a model to follow. The irreversible act, a tag pushed, is first made by CI after the merge, outside every phase.

## Tests

Tests added, by layer; none removed or merged.

| layer | test | why |
|---|---|---|
| unit | `held` on a git repo of release merges in `tests/test_release_tags.py` | the rule, at the lowest layer that can fail ([T1](../../../skills/mf-build/SKILL.md)) |
| unit | `origin_env` with and without a token | the token's shape, with no origin |
| integration | the script against a bare origin and a clone, in `tests/test_release_tags.py` | the tag on origin, the tag left, the refusal |
| unit | the `tag` job's text in `tests/test_cloud_setup.py` | the one write grant, the gate, the branch |
| unit | `check_map` of `tests/test_structure.py` over the new rows of `docs/modules.md` | an existing test; no case is added |

Cases of `held`, each on a repo built in `tmp_path`:

- a release merge gives its tag on the release commit;
- several merges each give theirs;
- a subject that is no release's (`chore(release): v0.4.0-rc`, `v0.4.0`) gives none;
- a merge whose tree differs from the release commit's gives none;
- a history with no merge gives none;
- a runner that exits non-zero raises `judged.GitFailed`.

Cases of the script, each on a bare `origin` and a clone:

- a missing tag is pushed, annotated, with the tag as its message, on the release commit;
- several missing tags are each pushed;
- a tag `origin` lists is left, whether it points at the release commit or at another;
- a local tag that points elsewhere, a lightweight local tag on the release commit and an annotated one with another message are not pushed, and each line says `kept`;
- a `pre-receive` hook that refuses one tag by name leaves the other missing tag pushed, and the script exits 1 naming the refused one;
- a commit that only says it is a release gets none;
- an unreadable `origin` ends it with exit 2;
- the script run as a program exits with the code of `main`;
- `origin_env` with a token holds the config keys of [D4](#d4) and the base64 of `x-access-token:<token>`, and without one gives the process environment unchanged.

End-to-end runs added: none; the repo has no browser layer. The existing `test_the_tags_origin_holds_are_made_locally` of `tests/test_conduct.py` stays and now proves `_make_tags` over the home's rule. A test of `tests/test_release_tags.py` that builds a repo carries the `slow` marker where it runs over 1 s.

## Dependencies

None.

## Risks / Trade-offs

- The job's first run tags each release origin lists no tag for, however old; a tag a person deleted on purpose comes back.
- Pushes to `main` in quick succession run a job each; a later one may find its push refused, fails, and the next push heals it. The run is idempotent, and a tag is never moved.
- A failed job leaves the version untagged: the fallback is a tag pushed by hand from a MacBook, as before.
- A zizmor finding on the write grant is suppressed on its line ([D5](#d5)); the lint stays on for the rest of the file.
- A merge shaped like a release gets a tag: a first-parent merge of a branch whose tip says `chore(release): vX.Y.Z` and has the merge's own tree, which a branch up to date with `main` makes. The rule is the run's start rule, settled in the plan; the push guard of the run's start does not stand in the job. The merge needs a person with write access, and the tag moves nothing, but the pin takes the newest tag origin lists. D97 accepts this, and the threat model says it.
- A tag a person deletes from `origin` while its merge stays on `main` comes back with the next push to `main`: the scan keeps no record of a deletion. The remedy is a revert that takes the merge out of the first-parent history, and D97 says so.
- The job holds a write token and runs repository code, only after the gate, only on `main`, and never for a pull request. The script pushes `refs/tags/vX.Y.Z` alone.

## Verdict

Ready to build in the phases of [tasks](tasks.md). The rule moves first, the script follows, the job pins its text, and the record says it.
