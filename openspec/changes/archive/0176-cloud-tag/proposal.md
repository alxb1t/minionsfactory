---
bump: minor
version: v0.140
debt: [0169·R3]
---

# CI tags a release that reaches main untagged

A CI job, `tag`, gives each release on `main` that origin lists no tag for its annotated tag, so a version shipped from the cloud ends tagged on GitHub.

Reading map: [design](design.md) holds the decisions, the tests and the risks, [tasks](tasks.md) holds the phases `rule`, `script`, `job` and `record`.

## Why

A cloud machine pushes no tag: its `ship.toml` says `tags = false`, and a tag push from the cloud was refused (HTTP 403). A version shipped there reaches `main` with its tag only on the cloud VM, and a person tags it later by hand. The pin takes the newest tag origin lists ([pin.py](../../../skills/mf-ship/scripts/pin.py)), so an untagged release is not installable.

## What Changes

- `skills/mflib/releases.py` is new: the rule that finds each release commit a head holds, moved out of `conduct.py`, which still uses it at a run's start.
- `scripts/release_tags.py` is new: it tags on origin each release commit that origin lists no tag for.
- `.github/workflows/ci.yml` gains the job `tag`, after `gate`, `root` and `macos`, on a push to `main` alone, holding `contents: write` on that job alone.
- `docs/decisions.md` gains D97 and D86 points to it; `README.md` and `THREAT_MODEL.md` say what the job does.
- Requirement added, `sdd`: *CI tags a release that reaches the default branch untagged*.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `sdd`: a requirement is added, [the delta](specs/sdd/spec.md).

## Impact

- Code: `skills/mflib/releases.py`, `skills/mf-ship/scripts/conduct.py`, `scripts/release_tags.py`, which takes its seed line from `scripts/cloud_setup.py`, read and not edited.
- CI: `.github/workflows/ci.yml`, whose `tag` job holds the only write token of the workflow.
- Tests: `tests/test_release_tags.py`, `tests/test_cloud_setup.py`; `tests/test_conduct.py` and `tests/test_structure.py` are read, not edited.
- Docs: `docs/decisions.md`, `docs/modules.md`, `README.md`, `THREAT_MODEL.md`, whose `.github/*` surface names the job's token.
- Debt: card 0169·R3 is paid, by naming `docs/modules.md` in the tasks.

## Not in this change

- The run kit: the session that cuts and ships this version, its results file and the MacBook's chain script. They are the operator's; no phase builds them.
- Card 0000·U1: its fix is a design change.
- A CI run on a tag the job makes: GitHub starts none for a tag pushed with the workflow's token, and the job uses no other token and starts no run.
- A local tag the MacBook's start made before the job's tag reached origin differs in object, and `git fetch --tags` would refuse to replace it. Runs fetch `--no-tags`; it is left as it is.
