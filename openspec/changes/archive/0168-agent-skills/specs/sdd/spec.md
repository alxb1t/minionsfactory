## ADDED Requirements

### Requirement: Every skill follows the Agent Skills standard

Each folder directly under `skills/`, save `skills/mflib/` and a file, SHALL be a skill of the Agent Skills open standard: a `SKILL.md` of a fenced frontmatter and a body, and it MAY hold `scripts/`, `references/`, `assets/` and other files. `tests/test_skills.py` SHALL hold each skill to the standard in one scan, the gate running it, and SHALL return one line per breach: the `SKILL.md`'s repository path, the frontmatter line at fault where there is one, the field or part, and why. The scan SHALL read each file as `utf-8`, and read the one-line, plain-valued subset of YAML that MF writes, refusing every other shape with a line: a quoted, folded or multi-line value, a colon and a space or a space and `#` in a value, `---` in a value, a value opening with a YAML indicator, a nested `metadata`, and a non-ASCII `name`. It SHALL hold the top-level keys to `name`, `description`, `license`, `compatibility`, `metadata` and `allowed-tools`, each at most once, with `name`, `description`, `license` and `compatibility` present; `name` to 1 to 64 characters of `a-z`, `0-9` and `-`, no hyphen first or last, no `--`, and equal to its folder's name; `description` to 1 to 1,024 characters and `compatibility` to 1 to 500, counted as Python characters; the body to at most 500 lines; each Markdown link of a body that targets `references/`, `scripts/` or `assets/` to a file one folder below the skill's root, and a link between files of `references/` to a file the body links too, an anchor-only link and a link back to the skill's own `SKILL.md` passing; and each code span of a body that starts `assets/` to an existing path. It SHALL print each body's token estimate, its characters over four, and fail on none.

#### Scenario: A folder holds no SKILL.md
- **WHEN** a folder directly under `skills/` other than `skills/mflib/` holds no `SKILL.md`
- **THEN** the scan returns a line naming it
- **AND** `skills/mflib/` and a file directly under `skills/` return none

#### Scenario: The frontmatter is not fenced
- **WHEN** a `SKILL.md` opens with a blank line or a byte-order mark
- **THEN** the scan returns a line for its missing fence

#### Scenario: A line the reader does not read
- **WHEN** a frontmatter holds `description: >` with an indented line under it, a list item, a tab, a comment line, or a `metadata` line indented deeper than the one before
- **THEN** the scan returns a line naming it

#### Scenario: A value is not plain
- **WHEN** a value opens with a quote or a dash and a space, holds a colon and a space, a space and `#` or `---`, or ends in a colon
- **THEN** the scan returns a line naming its field
- **AND** a value holding `https://agentskills.io`, `decide=recommended` or `-x` passes

#### Scenario: A field outside the spec's
- **WHEN** a frontmatter holds `version:`, a second `name:`, or no `compatibility:`
- **THEN** the scan returns a line naming the key

#### Scenario: A name outside the spec's pattern
- **WHEN** a skill in `skills/mf-x/` is named `mf--x`, `-mf`, `MF-x`, `mf-ü` or `mf-y`
- **THEN** the scan returns a line for each
- **AND** `mf-ui` in `skills/mf-ui/` returns none

#### Scenario: A length over its limit
- **WHEN** a description holds 1,025 characters, or a `compatibility:` is empty
- **THEN** the scan returns a line naming the field
- **AND** a description of 1,024 characters holding em dashes passes

#### Scenario: A metadata that maps no strings to strings
- **WHEN** a `metadata` key holds a further indented line under it
- **THEN** the scan returns a line
- **AND** `version: 1.0` under `metadata` reads as the text `1.0` and passes

#### Scenario: A body over the limit
- **WHEN** a body holds 501 lines
- **THEN** the scan returns a line
- **AND** a body of 500 lines passes

#### Scenario: A reference deeper than one level
- **WHEN** a file of `references/` links another file of `references/` the body never links
- **THEN** the scan returns a line
- **AND** a link to the skill's own `SKILL.md`, an anchor-only link, a link that leaves the skill, and a path in a code span return none

#### Scenario: An assets path that does not exist
- **WHEN** a body holds a code span `assets/missing.tmpl` and no such file stands
- **THEN** the scan returns a line
- **AND** a span with a placeholder in angle brackets passes

#### Scenario: The estimate prints and fails nothing
- **WHEN** the real-tree test runs under `pytest -s`
- **THEN** it prints one estimate line a skill
- **AND** the test passes whatever each estimate is

### Requirement: The repository carries the Apache-2.0 terms

`LICENSE` at the repository root SHALL hold the Apache-2.0 terms through `END OF TERMS AND CONDITIONS`, without the appendix on applying the license. Each `SKILL.md` frontmatter SHALL say `license: Apache-2.0` and one `compatibility` text saying the skill is part of the MinionsFactory suite, installed whole by `make install-skills`. No skill folder SHALL hold a copy of the terms.

#### Scenario: The license file
- **WHEN** `git hash-object LICENSE` runs
- **THEN** it prints `f433b1a53f5b830a205fd2df78e2b34974656c7b`

#### Scenario: Each skill names the license
- **WHEN** each skill's frontmatter is read
- **THEN** it holds `license: Apache-2.0` and the one `compatibility` text
- **AND** `mf-supervise`'s description holds no colon and a space, and still ends with its trigger sentence

## MODIFIED Requirements

### Requirement: The bootstrap writes the target layout

`skills/mf-bootstrap/assets/` SHALL hold a template for every entry of the target layout that D18 in
`docs/decisions.md` draws: for a directory, a template under it; for a file, the file. `.minions/` SHALL be a line
of the `.gitignore` template, not a template under it. The templates SHALL also hold `CHANGELOG.md`, `README.md`,
`CODING_STANDARDS.md`, `CONTRIBUTING.md`, `THREAT_MODEL.md`, `docs/decisions.md` and `.betterleaks.toml`. A template's
target path SHALL be its path under `assets/` without the `.tmpl` suffix. The `Makefile` template's `gate` recipe SHALL run
`openspec validate --all --strict --no-interactive` and `betterleaks dir . --no-banner --redact`, and its `check` recipe the
same lines but the scan. The `.betterleaks.toml` template SHALL allowlist each path the `.gitignore` template names, so the
scan reads what git can track.

#### Scenario: Every entry of D18's tree has a template
- **WHEN** D18's tree is read from `docs/decisions.md` and the templates are listed
- **THEN** each directory entry other than `.minions/` has a template under it
- **AND** each file entry has a template
- **AND** the `.gitignore` template holds the line `.minions/`
- **AND** `CHANGELOG.md`, `README.md`, `CODING_STANDARDS.md`, `CONTRIBUTING.md`, `THREAT_MODEL.md`,
  `docs/decisions.md` and `.betterleaks.toml` have templates

#### Scenario: The gate template validates the specs
- **WHEN** the `Makefile` template is read
- **THEN** it names `openspec validate --all --strict --no-interactive` and `betterleaks dir . --no-banner --redact`
- **AND** it holds a `check` target

#### Scenario: The gate's scan skips what git ignores
- **WHEN** a key sits in each path the `.gitignore` template names, and in a file git would track
- **THEN** the scan, under the `.betterleaks.toml` template, reports the tracked file alone

### Requirement: The bootstrap's `AGENTS.md` states the rules for tests

`skills/mf-bootstrap/assets/AGENTS.md.tmpl` SHALL hold a `## Tests` section stating where a test goes, that a
step in an existing test comes before a new one, which engines a test runs on, and that a test is deleted or merged
only as a change's `## Tests` table names it.

#### Scenario: The template has the section
- **WHEN** `skills/mf-bootstrap/assets/AGENTS.md.tmpl` is read
- **THEN** one of its lines is `## Tests`

### Requirement: A repository declares the checks a cut passes

A repository MAY declare `**Cut checks:**` in its root `AGENTS.md`: a line of backticked commands. After `cut_check.py` passes, the station SHALL read the line from the primary checkout's `AGENTS.md`, never the cut's, and run each command, split into words and with no shell, in the cut's worktree under the sandbox runner. A command that exits non-zero, or cannot start, SHALL fail the cut check, its command and the last 20 lines of its output going to `cut.red`, on the route of *A run checks each cut with the cut's checker*. A file the checker or a declared command leaves in the cut's worktree SHALL fail the cut check too, `cut.red` naming the files, on the same route. A repository that declares no line SHALL run none. `skills/mf-cut-change/SKILL.md` SHALL say that the conductor runs these commands and the cut runs none; `skills/mf-bootstrap/assets/AGENTS.md.tmpl` SHALL name the line; MF's own `AGENTS.md` SHALL declare none. The cut SHALL still run no gate.

#### Scenario: A declared command passes
- **WHEN** `AGENTS.md` declares `**Cut checks:** `true`` and the checker passes
- **THEN** the cut passes

#### Scenario: A declared command fails
- **WHEN** a declared command exits 1 printing a line
- **THEN** the cut check fails, `cut.red` holds the command and the line, and the route of a failed check runs

#### Scenario: A declared command leaves a file
- **WHEN** a declared command exits 0 and writes `junk.txt` in the cut's worktree
- **THEN** the cut check fails, `cut.red` names `junk.txt`, and the route of a failed check runs

#### Scenario: A repository declares none
- **WHEN** root `AGENTS.md` holds no `**Cut checks:**`
- **THEN** the station runs no command beyond the checker

### Requirement: The plan and the cut take a repo's converge default

`skills/mf-plan/SKILL.md` SHALL, when root `AGENTS.md` holds a `**Converge:**` line whose value is `skip`, `conformance skip` or
`adversarial skip`, pre-fill each version's suggested models line with `converge skip`, `conformance skip` or `adversarial
skip` as the value says, for the person to confirm or change. `skills/mf-cut-change/references/models.md` SHALL, when the cut's source names no
models for the change and root `AGENTS.md` holds that line, say to write the matching `skip = true` into the change's `models.toml`.
Neither SHALL read the line for any other purpose, and `conduct.py` SHALL NOT read it: a run reads `models.toml` alone. The cut
SHALL warn, in its show and in `cut-notes.md`, when a change's models skip adversarial or converge and a file its tasks name
matches a glob of `THREAT_MODEL.md`'s `## Surfaces`. The release SHALL name the skip whether or not the cut warned.

#### Scenario: A repo defaults to a skip
- **WHEN** root `AGENTS.md` holds `**Converge:** skip` and `mf-plan` suggests models for a version
- **THEN** the suggested line reads `converge skip`, and the person may change it

#### Scenario: The cut warns
- **WHEN** a change's models skip adversarial, and a task names a file a `## Surfaces` glob matches
- **THEN** the cut's show and `cut-notes.md` carry a warning naming the file and the glob, and the cut commits as before
