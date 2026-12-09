## ADDED Requirements

### Requirement: CI tags a release that reaches the default branch untagged

CI's `tag` job SHALL run on a push to the default branch alone, after the `gate`, `root` and `macos` jobs pass, and SHALL hold `contents: write` on that job alone. It SHALL run `scripts/release_tags.py` in a checkout of the pushed head with its full history, and pass the workflow's own token, no other. The script SHALL give each release commit the head holds, where `origin` lists no tag of that name, an annotated tag, its message the tag, and push `refs/tags/<tag>` alone: a release commit is the second parent of a first-parent merge whose tree is the commit's own, its subject `chore(release): <tag>`, `<tag>` a `vX.Y.Z`. It SHALL never force a push, SHALL leave a tag `origin` lists as it is, wherever it points, and SHALL make no tag for a commit that only says it is a release. A local tag of the name that is not annotated with the tag as its message, or does not point at the release commit, SHALL be left unpushed. A tag the script cannot make, or whose push `origin` refuses or does not complete, SHALL not stop the other tags, and SHALL end the script with exit 1, naming each failed tag.

#### Scenario: A release with no tag on origin
- **WHEN** a push to the default branch brings the merge of a release whose subject is `chore(release): v0.1.0`, and `origin` lists no `v0.1.0`
- **THEN** `origin` lists an annotated `v0.1.0` on the release commit, with `v0.1.0` as its message
- **AND** no other ref is pushed

#### Scenario: A tag origin already lists
- **WHEN** `origin` lists `v0.1.0`, on the release commit or on another
- **THEN** the job pushes nothing and exits 0, and the tag stays where it is

#### Scenario: Several tags missing
- **WHEN** the head holds the release merges of `v0.1.0` and `v0.2.0` and `origin` lists neither
- **THEN** each is pushed, on its own release commit

#### Scenario: A commit that only says it is a release
- **WHEN** a commit of the default branch says `chore(release): v0.9.0` and is not the second parent of a first-parent merge with its tree
- **THEN** the job makes no tag for it

#### Scenario: A merge shaped like a release
- **WHEN** a first-parent merge of the default branch has a second parent that says `chore(release): v0.9.0` and has the merge's own tree, whoever made the branch, and `origin` lists no `v0.9.0`
- **THEN** the job tags it, and a tag a person deletes from `origin` while that merge stays comes back with the next push

#### Scenario: A local tag that is not the release's annotated tag
- **WHEN** the checkout holds a `v0.1.0` that points at another commit, a lightweight `v0.1.0`, or an annotated one with another message, and `origin` lists none
- **THEN** the script pushes nothing for it and reports that it kept it

#### Scenario: Origin refuses the push
- **WHEN** `origin` refuses the push of `v0.1.0` and accepts `v0.2.0`
- **THEN** `v0.2.0` is pushed, the script exits 1 naming `v0.1.0`, and the job fails

#### Scenario: A push or a pull request elsewhere
- **WHEN** CI runs for a pull request or a push to another branch or to a tag
- **THEN** the `tag` job does not run

#### Scenario: The one write grant
- **WHEN** `.github/workflows/ci.yml` is read
- **THEN** `contents: write` stands once, in the `tag` job, and the workflow's own grant is `contents: read`
