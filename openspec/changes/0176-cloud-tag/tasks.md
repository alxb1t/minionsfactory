# CI tags a release that reaches main untagged — tasks

The phases build the rule in the home, the script, the CI job and the record, in that order; each ends on a green gate.

## Progress

- [ ] 1 — rule · moderate
- [ ] 2 — script · moderate
- [ ] 3 — job · moderate
- [ ] 4 — record · moderate

## 1 — rule

The release rule moves into the home and `conduct.py`'s start uses it, so the script of the next phase shares it ([D2](design.md#d2)).

- [ ] 1.1 Add `skills/mflib/releases.py` with `held(git: judged.Git, base: str) -> dict[str, str]`: the body of `_release_commits` of `conduct.py`, reading through `git`. `releases.py` checks the runner's exit itself and raises `judged.GitFailed` on a non-zero one; it reaches no private name of `judged.py`. The docstring ends `Why: 0176-cloud-tag design D2.`
  Verify: `grep -n "^def held" skills/mflib/releases.py` prints the line.
- [ ] 1.2 In `skills/mf-ship/scripts/conduct.py` import `mflib.releases` as the file imports its other `mflib` modules, and make `_make_tags` call `mflib.releases.held` with a runner returning `(0, _history(primary, *args))`, so the halt of `_history` stands.
  Verify: `git grep -n "mflib.releases.held" -- skills/mf-ship/scripts/conduct.py` prints a line.
- [ ] 1.3 In `skills/mf-ship/scripts/conduct.py` delete the function that starts `def _release_commits`, which nothing reads once 1.2 stands.
  Verify: `git grep -c "def _release_commits" -- skills/mf-ship/scripts/conduct.py` prints nothing.
- [ ] 1.4 Add `tests/test_release_tags.py` with a helper that builds a repo whose `main` holds release merges, and the tests of `held` listed in [Tests](design.md#tests). `test_the_tags_origin_holds_are_made_locally` of `tests/test_conduct.py` calls `_make_tags` and stays as it is.
  Verify: `uv run pytest -q tests/test_release_tags.py` exits `0`.
- [ ] 1.5 In `docs/modules.md` add the row of `skills/mflib/releases.py`, layer `home`, and add `releases.py` to the `names` cell of the row of `skills/mf-ship/scripts/conduct.py` in its order, each cell as `check_map` of `tests/test_structure.py` reads it (card 0169·R3).
  Verify: `uv run pytest -q tests/test_structure.py -k check_map_holds_on_the_tree` exits `0`.
- [ ] 1.6 Hold the move to the run's own proof: the existing test of `_make_tags` passes over the home's rule.
  Verify: `uv run pytest -q tests/test_conduct.py -k the_tags_origin_holds` exits `0`.

## 2 — script

`scripts/release_tags.py` tags on origin each release `HEAD` holds that origin lists no tag for ([D3](design.md#d3), [D4](design.md#d4)).

- [ ] 2.1 Add `scripts/release_tags.py` with the `uv` script header of [the coding standards](../../../CODING_STANDARDS.md), the `sys.path.insert` seed line of `scripts/cloud_setup.py` before its first `mflib` import, and `main(argv: list[str]) -> int`: it lists the tags of `origin` under `origin_env`, takes `mflib.releases.held` of `HEAD` through its own git runner, and ends with the exits and the lines of [D3](design.md#d3).
  Verify: `grep -n "^def main" scripts/release_tags.py` prints the line.
- [ ] 2.2 In the same file add `tag_and_push`: the annotated tag with the bot's identity where no local tag stands, the push of `refs/tags/<tag>` alone under `origin_env`, never forced, the `kept` line for a local tag that is not the release's annotated tag, the `failed` line for a tag git cannot make or push, and the run through every tag after one fails, per [D3](design.md#d3).
  Verify: `grep -n "^def tag_and_push" scripts/release_tags.py` prints the line.
- [ ] 2.3 In the same file add `origin_env(token: str | None) -> dict[str, str]`, which lays the config keys of [D4](design.md#d4) over the process environment for each call that reaches `origin`, and gives the process environment unchanged for `None`.
  Verify: `grep -n "^def origin_env" scripts/release_tags.py` prints the line.
- [ ] 2.4 Extend `tests/test_release_tags.py` with the cases of the script listed in [Tests](design.md#tests), each against a bare `origin` and a clone in `tmp_path`, and the script run as a program with `runpy`.
  Verify: `grep -n "runpy" tests/test_release_tags.py` prints a line.
- [ ] 2.5 Hold the cases of 1.4 and 2.4 to the file's own run.
  Verify: `uv run pytest -q tests/test_release_tags.py` exits `0`.
- [ ] 2.6 In `docs/modules.md` add the row of `scripts/release_tags.py`, layer `gate`, its `names` cell as `check_map` reads it, and extend the `gate` layer's line with the script CI's `tag` job runs (card 0169·R3).
  Verify: `uv run pytest -q tests/test_structure.py -k check_map_holds_on_the_tree` exits `0`.

## 3 — job

`ci.yml` gains the `tag` job and a test pins its text ([D5](design.md#d5), [D6](design.md#d6)).

- [ ] 3.1 In `.github/workflows/ci.yml` add the job `tag` after `macos`, as the sketch of [D5](design.md#d5) shows, with `contents: write` on the job alone, and the checkout and `uv` steps pinned to the SHAs and the version the other jobs use.
  Verify: `grep -c "contents: write" .github/workflows/ci.yml` prints `1`.
- [ ] 3.2 In `tests/test_cloud_setup.py` add `_tag_job_lacks(ci)` beside `_root_job_lacks`, and a test that it names what a copy of the file lacks: a copy whose `needs` omits a job, a copy without the `if`, a copy whose grant sits at the workflow, a copy with `persist-credentials: true`, a copy with a second `contents: write`, a copy with `fetch-depth` unset, a copy with `enable-cache: false` gone, a copy whose `GITHUB_TOKEN: ${{ github.token }}` is another value and a copy without the step `uv run --script scripts/release_tags.py`. The file's own text lacks nothing.
  Verify: `grep -n "_tag_job_lacks" tests/test_cloud_setup.py` prints a line.
- [ ] 3.3 Hold the file to the gate's lint. A finding on the grant is handled as [D5](design.md#d5) says.
  Verify: `uv run zizmor --offline .github/workflows/ci.yml` exits `0`.
- [ ] 3.4 Hold the phase to the plan's acceptance: the script's tests and the cloud setup's tests pass together.
  Verify: `uv run pytest -q tests/test_release_tags.py tests/test_cloud_setup.py` exits `0`.

## 4 — record

The record says what the job changes, where a reader looks ([D7](design.md#d7)).

- [ ] 4.1 In `docs/decisions.md` add D97, *CI tags a release that reaches main untagged*, after D95, in the form of D95: the statement, *Why*, *Accepts*, *Rejected* and **Amends:** D86. *Accepts* names the merge shaped like a release, which gets a tag, a tag deleted from `origin` that comes back until a revert takes its merge out of the first-parent history, and the one write grant.
  Verify: `git grep -n "D97" docs/decisions.md` prints a line.
- [ ] 4.2 In `docs/decisions.md` rewrite the end of D86's *Why* line, "a cloud machine's tags never reach `origin`", to say a cloud machine pushes none and CI tags its release, with a link to D97, `decisions.md#d97--ci-tags-a-release-that-reaches-main-untagged`.
  Verify: `git grep -c -F "tags never" -- docs/decisions.md` prints nothing.
- [ ] 4.3 In `README.md` rewrite the *The tag* bullet of the cloud section: the cloud pushes no tag, CI's `tag` job tags the release on `origin`, and `report` on the cloud still reads `default pushed, tag local`. Link `docs/decisions.md#d97--ci-tags-a-release-that-reaches-main-untagged`.
  Verify: `grep -n -F "#d97--" README.md` prints a line.
- [ ] 4.4 In `THREAT_MODEL.md` extend the `.github/*` line of the surfaces with the `tag` job's write token and the one ref it pushes, and the `tags = false` lines of the cloud section with the job's tag and the merge shaped like a release that gets one. Link `docs/decisions.md#d97--ci-tags-a-release-that-reaches-main-untagged`.
  Verify: `grep -n -F "#d97--" THREAT_MODEL.md` prints a line.
