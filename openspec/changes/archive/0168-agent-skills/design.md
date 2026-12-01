# Agent skills — design

MF's skills follow the Agent Skills open standard, and one scan of `tests/test_skills.py` holds them to it. Verdict: ready to build, in the phases of [tasks](tasks.md).

## Context

The standard (agentskills.io) says a skill is a folder with a `SKILL.md`: YAML frontmatter, then a Markdown body.

- The folder may hold `scripts/`, `references/` and `assets/`.
- The frontmatter has `name` and `description`, and may have `license`, `compatibility`, `metadata` and `allowed-tools`.
- The body stays under `500` lines, and a file it links sits one level below the skill's root.

The tree misses it in these places.

| gap | evidence | command |
|---|---|---|
| Each frontmatter holds `name` and `description` alone | no `license` or `compatibility` key | `git grep -c -e '^license:' -e '^compatibility:' -- skills` |
| The bootstrap's template folder and the viewer's page folder use names the standard does not | the folders sit beside `SKILL.md` | `git ls-files skills/mf-bootstrap skills/mf-ui` |
| The cut's body runs over `500` lines | `530` lines with its frontmatter at `HEAD` | `wc -l skills/mf-cut-change/SKILL.md` |
| One description is not YAML | `mf-supervise` holds a colon and a space in a plain value | `sed -n 3p skills/mf-supervise/SKILL.md` |
| The repository has no license | no `LICENSE` at the root | `git ls-files LICENSE` |

No scan reads a frontmatter field today: `test_no_skill_names_a_command_substitution` reads each line and asserts none. The suite installs whole ([D55](../../../docs/decisions.md)): every installed skill links into one pinned tree, so a skill that names a sibling's path still runs. That stays.

## Goals / Non-Goals

- **Goals:** each `mf-*` skill passes the standard's rules; a scan in the gate holds them; the repository carries one license; no station changes behaviour.
- **Non-goals:** `skills-ref` as a package or a gate step; `metadata.version` and `allowed-tools`; a skill that runs alone, and `mflib`'s home; splitting `mf-build` or `mf-ship`; a license in the repositories `mf-bootstrap` writes; the bodies' links into `docs/`, which the pinned tree does not carry.

## Decisions

| id | decision | because | rejected |
|---|---|---|---|
| [D1](#d1) | One scan of `tests/test_skills.py` holds the standard, by the rules of D1's table | the form of every scan in the file ([D42](../../../docs/decisions.md)); no new package | `skills-ref` as a package or a gate step |
| [D2](#d2) | The scan reads the one-line, plain-valued subset of YAML, and refuses every other shape | all frontmatters use plain values; it closes the trap `mf-supervise` fell into | a YAML package; a reader looser than `skills-ref` |
| [D3](#d3) | Every skill says `license: Apache-2.0` and one `compatibility` text; `mf-supervise`'s description loads as YAML | the suite installs as one; the license is permissive with a patent grant | `metadata.version`; `allowed-tools`; a license per skill folder |
| [D4](#d4) | Root `LICENSE` holds the Apache-2.0 terms through `END OF TERMS AND CONDITIONS`, copied from a locked package | apache.org is off a worker's network | the appendix on applying the license; MIT; a copy under `skills/` |
| [D5](#d5) | The bootstrap's template folder and the viewer's page folder become `assets/`, by `git mv`, each reader edited in its own sub-task | the standard names `assets/` for templates and data | leaving the old names |
| [D6](#d6) | The cut's `## Suggesting models` section sits whole in `references/models.md`; the body links it | the one part the body reads from Step 6 and from Step 11 | splitting `mf-build` or `mf-ship`; moving the shared tables out of the cut's body |
| [D7](#d7) | The real-tree test prints each body's estimate and never fails on it; the scan skips `mflib` by name | the estimate informs a later split; `mflib` is a library, no skill | a failing token limit; a skip by a missing `SKILL.md` |
| [D8](#d8) | The record is D93, an edit of D42, the layout bullet and the recipe row | a decision in force is edited where it lives | none |
| [D9](#d9) | Phases in this order: the folders, the standard, the record | each phase ends green: the scan cannot pass before the frontmatter, the colon and the split | the scan first |

### D1

One scan: `_standard_problems` in `tests/test_skills.py`. It returns one line per breach: `<repository path of the SKILL.md>[:<line of the frontmatter at fault>]: <field or part>: <why>`.

- A real-tree test asserts the list empty, so a breach prints in pytest's assertion.
- A planted test per rule asserts its line names its field.

The file is read as text with `encoding="utf-8"`, never `utf-8-sig`: a CRLF line reads as an LF line, and a byte-order mark stays. A value is read with its blanks at both ends stripped, before any length rule.

| rule | covers | exempts | a case |
|---|---|---|---|
| **Each folder is a skill** | each folder directly under `skills/` | `mflib` by name; a file | a planted `skills/mf-x/` holding only `scripts/` gives a line; `skills/mflib/` none |
| **The frontmatter is fenced** | each `SKILL.md`: its first line is `---`, and the next line that is exactly `---` closes it | nothing | a first line that is blank, or a byte-order mark, gives a line |
| **Each line is one the reader reads** ([D2](#d2)) | every line inside the fence: `key: value` at column 0, or under a `metadata:` with no value, `key: value` indented alike; a blank line passes | nothing | `description: >` with an indented line under it gives a line; so do a list item, a tab, a comment line, and a `metadata` line indented deeper than the one before |
| **A value is plain** | every value, `metadata`'s too: it opens with none of a quote, a backtick, `[`, `{`, `>`, `\|`, `*`, `&`, `!`, `%`, `@`, `#`, `?`, `,`, or a dash and a space; holds no colon and a space, no space and `#`, no `---`; ends in no colon | a colon with no space after it; a dash with none after it | `description: - x` gives a line; `https://agentskills.io`, `decide=recommended` and `-x` in a value pass |
| **The fields are the spec's** | the top-level keys: each is `name`, `description`, `license`, `compatibility`, `metadata` or `allowed-tools`, at most once; `name`, `description`, `license` and `compatibility` are present | `metadata`'s own keys | a planted `version:` gives a line; so do a second `name:` and a skill with no `compatibility` |
| **The name** | `name`: `1` to `64` characters of `a-z`, `0-9` and `-`, no hyphen first or last, no `--`, equal to its folder's name | nothing | `mf--x`, `-mf`, `MF-x`, `mf-ü` and `mf-y` in `skills/mf-x/` each give a line; `mf-ui` in `skills/mf-ui/` none |
| **The lengths** | `description`: `1` to `1,024` characters; `compatibility`: `1` to `500`; Python characters, never bytes | the other fields | a description of `1,024` characters holding em dashes passes; one of `1,025` gives a line; an empty `compatibility:` gives one |
| **`metadata` maps strings to strings** | `metadata`'s indented lines, each a plain key and a plain value, read as text | a skill with no `metadata` | `version: 1.0` under it reads as the text `1.0` and passes; a key with a further indented line under it gives a line |
| **The body** | the lines after the closing `---`, counted as `str.splitlines` counts: at most `500` | the frontmatter's lines | a body of `500` lines passes; `501` gives a line |
| **References one level deep** | each Markdown link of a body whose target starts `references/`, `scripts/` or `assets/` names a file one folder below the skill's root; each link of a file in `references/` that resolves to another file in `references/` needs the body's link too; a target is resolved against its own file's folder, its anchor stripped first | a link that leaves the skill; a link back to the skill's own `SKILL.md`; an anchor-only link, which names its own file; a bare file name; a path in a code span | `mf-converge`'s `fix.md` linking `worker.md` passes, its body linking `worker.md`; `fix.md` linking `../SKILL.md` passes; `](#your-report)` in a file of `references/` passes; a planted `references/a.md` linking `b.md` that the body never links gives a line |
| **An `assets/` path a body names exists** | each code span of a body that starts `assets/` names a file or folder under the skill's `assets/` | a span with a placeholder in angle brackets; every span not starting `assets/` | `mf-bootstrap`'s spans `assets/openspec/config.yaml.tmpl` and `assets/` pass; a planted `assets/missing.tmpl` gives a line |
| **The estimate** | each body: its characters over four, printed ([D7](#d7)) | every body from a breach | the cut's estimate prints and the test passes |

### D2

The reader takes the subset of YAML that MF writes and refuses every other shape with a line.

- Each shape it accepts loads in `strictyaml` to the value it reads.
- It is stricter than `skills-ref`, never looser.
- Each shape below is planted in `test_the_standard_scan_reads_each_shape_as_yaml_does`.

| shape | the scan | because |
|---|---|---|
| a CRLF line, written with `write_bytes` | reads as an LF line, passes | `skills-ref` reads text the same way |
| a `description` folded over lines with `>` or `\|`, or an indented continuation | a line | valid YAML the reader refuses: the strict side |
| a quoted value, `name: "mf-x"` | a line | YAML reads `mf-x`; the reader will not compare a quoted name with its folder |
| a colon and a space in a value | a line | YAML fails too: the shape `mf-supervise` holds today |
| a colon with no space after it | passes | YAML reads it as text |
| a space and `#` in a value | a line | YAML cuts the value there as a comment |
| a non-ASCII name | a line | `skills-ref` takes it after NFKC: the strict side |
| an em dash in a description | counted as one character | Python characters |
| `metadata` absent | no line | it is optional and no MF skill has it |
| `metadata` with a nested map | a line | a map of strings only |
| `---` inside a value | a line | `skills-ref` splits the file at it |
| a byte-order mark before the first `---` | a line: no frontmatter | the read is `utf-8` and keeps the mark |
| blanks at either end of a value | stripped before a length rule | YAML reads a plain value so |
| a value opening with a dash and a space | a line | a sequence entry YAML refuses |

### D3

Each `skills/mf-*/SKILL.md` gains these lines after `description:`:

```
license: Apache-2.0
compatibility: Part of the MinionsFactory suite, installed whole by make install-skills and never alone. Needs uv, git, and Claude Code or Codex.
```

`mf-supervise`'s description changes at the spots of a colon and a space alone: the words `Supervisor: and Decided-by: supervisor trailers` read `the Supervisor trailer and the Decided-by trailer of supervisor`. Every other word stays, its never-list and its closing trigger sentence (`Use when mf-ship's conductor starts it …`) included, at most `1,024` characters. The conductor's refusal text and its test keep their words: they are no frontmatter.

### D4

`LICENSE` at the root is the Apache-2.0 terms through `END OF TERMS AND CONDITIONS`, byte for byte the file `.venv/lib/python3.12/site-packages/coverage-7.17.2.dist-info/licenses/LICENSE.txt` of the worktree, once a `uv run` has synced `.venv`. `git hash-object LICENSE` prints `f433b1a53f5b830a205fd2df78e2b34974656c7b`. No skill folder holds a copy: the pin exports `skills/` alone, and `license` names the license.

### D5

The bootstrap's template folder and the viewer's page folder take the name `assets/`, by `git mv`, their files' bytes unchanged.

- Each path that names either, found at the cut by `facts.py readers --string`, is edited in a sub-task of [tasks](tasks.md).
- The constants that hold them keep their names.
- History keeps its paths: the archive, the changelog's released entries and change directories.
- The phase's last sub-task searches again; a hit that is a line still to edit is edited there.

A body's `assets/` paths are proved by the scan's rule *An `assets/` path a body names exists* ([D1](#d1)), added in phase 2.

### D6

The cut's `## Suggesting models` section, its heading and rows word for word, sits in `skills/mf-cut-change/references/models.md` under a title and one line saying what the cut reads it for and that its paths run from the skill's root. The body links it where it reads it: Step 6's rating bullet and Step 11's suggestion. `mf-plan` links it where it names the table, by `../mf-cut-change/references/models.md`; `test_bundled_role_references_resolve` asserts that link.

The input contract, the prose rules, the rules for tests and the rules for the artifacts stay in the body: the spec and the shared-id scans name the body as their carrier. The body ends near `440` lines. The scans that read the models section read it in the reference; the plan review's part is still read from the body.

### D7

The real-tree test prints each body's estimate, its characters over four, one line a skill, with `print`.

- Pytest shows it under `-s` or `-rP`; the gate's output stays as it is. It never fails.
- The scan skips `skills/mflib/` by its name, held in one constant, and a file directly under `skills/`.
- Any other folder with no `SKILL.md` is a breach.

### D8

D93, in Repo conventions and its line of the page's diagram:

```
### D93 · The skills follow the Agent Skills standard

**Each folder under `skills/`, save `skills/mflib/`, is a skill by the Agent Skills open standard: a `SKILL.md` with `name`, `description`, `license: Apache-2.0` and `compatibility`, a body of at most 500 lines, and it may hold `scripts/`, `references/`, `assets/` and other files. `tests/test_skills.py` holds it; `skills-ref validate` is run once, at this release, never as a package. `mflib` is the suite's library and no skill.**

- **Why:** the hosts read the standard; one scan in the gate keeps each skill's file from drifting, and one description held a colon and a space no YAML parser loads.
- **Accepts:** a reader stricter than `skills-ref`: a quoted or folded value is refused · a body over the limit splits, by the author · no skill runs alone: the suite installs whole ([D55](#d55--one-pinned-mf-release-per-machine)).
- **Rejected:** `skills-ref` as a package or a gate step · a YAML package · `metadata.version` · `allowed-tools` · a license text in each skill folder.
```

D42 gains in its list the skills' frontmatter and size by the standard, and its *Accepts* line says the plan-review scan reads *Suggesting models* in `references/models.md`. `AGENTS.md`'s Layout bullet and the recipe's `SKILL.md` row say a skill's frontmatter and the standard. The spec delta of this change adds the requirements, and modifies each that names a path a phase moves: the template folder's, and the cut's models section's.

### D9

- Phase 1 is the folders ([D5](#d5), [D6](#d6)): behaviour stays, paths and a section's place change.
- Phase 2 is the standard ([D1](#d1) to [D4](#d4), [D7](#d7)): it needs the tree of phase 1 to pass its own scan. It is `hard`: new logic with a case per rule and per misread.
- Phase 3 is the record ([D8](#d8)): settled text placed.

## Tests

The scan is a unit test of text. The change adds no end-to-end run, and deletes or merges no test, so no `I16` table stands.

| layer | tests added | tests deleted or merged | command |
|---|---|---|---|
| unit | `test_every_skill_follows_the_agent_skills_standard`, `test_the_standard_scan_reports_each_breach` and `test_the_standard_scan_reads_each_shape_as_yaml_does` in `tests/test_skills.py` | none | `uv run pytest tests/test_skills.py --collect-only -q` |
| end-to-end | none | none | `uv run pytest tests/test_viewer.py --collect-only -q` |

Tests that turn keep their file and name; a test not named here that goes red stops the builder.

| phase | file | tests |
|---|---|---|
| 1 | `tests/test_skills.py` | `test_the_bootstrap_holds_its_template_tests_section`, `test_the_template_tests_scan_reports_a_wrong_heading`, `test_the_bootstrap_templates_cover_the_target_layout` and `test_the_layout_scan_reports_every_breach`, through the template constants; `test_the_cut_holds_its_plan_review_and_moderate_build`, `test_the_plan_review_scan_reports_each_breach` and `test_the_skills_name_the_rescue_and_supervise_parts`, whose models part is read from, and planted in, the reference file; `test_bundled_role_references_resolve`, which gains the link of `mf-plan` |
| 1 | `tests/test_guardrails.py` | `test_the_gate_scan_skips_what_git_ignores`, its template case |
| 1 | `tests/test_structure.py` | `test_the_secret_scan_allowlists_no_path_under_the_debt_folder`, its template case |
| 1 | `tests/test_viewer.py` | `test_the_page_sets_text_only` |
| 2 | `tests/test_skills.py` | none turns; `test_no_skill_names_a_command_substitution` passes untouched, though every frontmatter gains lines |
| 3 | `tests/test_skills.py` | none turns: no test reads the record's files |

## Dependencies

None.

## Risks / Trade-offs

- **A stricter reader than the validator.** A future skill wanting a quoted or folded value is refused, and its author rewords. A looser reader would pass what `skills-ref` refuses, as `mf-supervise` shows.
- **The hosts read the new fields.** Claude Code and Codex read the standard; a host that refused `license` or `compatibility` would drop the skill. The person tests after the release, and the planner's `skills-ref` run is the format's proof.
- **The cut worker misses the moved table.** Step 6 rates by it and Step 11 suggests by it; each links the file, and the file's opening line says its paths run from the skill's root. The plan review reads the rating. Unattended, Step 11 writes no models, so Step 6 is the read that matters.
- **The body limit binds `mf-build`** at `80` lines' growth: a version that passes `500` splits it.
- **D93 is taken.** Another version released first takes D93; the build reads the next free id at `HEAD`, and integrate renumbers a clash.
- **The folder walk.** A stray untracked folder directly under `skills/` gives a line on that machine; none exists, since `mflib`'s cache sits inside it.
- **A path in a code span of a body** is no link and is read by no depth rule; only an `assets/` span is read, by the existence rule.

## Verdict

Ready to build in the phases of [tasks](tasks.md): the folders, the standard, the record. The cut read each fact at `HEAD`; each reader of the old folder names is named in a sub-task.
