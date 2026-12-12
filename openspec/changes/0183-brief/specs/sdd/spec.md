## ADDED Requirements

### Requirement: One module holds the brief's schema

`skills/mflib/brief.py` SHALL hold the brief's schema and read it, and SHALL import no package: its section names, item head, models line, `## Phases` lines, `## Dependencies` rows and `## Facts` grammar, each spelt there once. `brief_check.py`, `cut_context.py` and `conduct.py` SHALL read a brief through it. A caller that declares `markdown-it-py` SHALL make the tokens and hand the module its lines and tokens; the module SHALL make none. `brief_check.py` SHALL not load `conduct.py`. The child runs `brief_check.py --sections`, `--facts` and `--models` SHALL stay, each printing what it printed before.

#### Scenario: The module imports no package
- **WHEN** `skills/mflib/brief.py` is read
- **THEN** it holds no import of `markdown_it`, and no script header gains a dependency

#### Scenario: The check loads no conductor
- **WHEN** `brief_check.py` runs on a hard brief
- **THEN** it loads `verify_check.py` alone, and `tests/test_structure.py` lists no cycle file

#### Scenario: The scaffold and the check read one head
- **WHEN** `cut_context.py` reads the `## For the cut` item of a slug and `brief_check.py` checks the same head
- **THEN** both match that head with `brief.HEAD`, the one pattern of the home

## MODIFIED Requirements

### Requirement: A hard brief is checked before it is queued

`skills/mf-plan/scripts/brief_check.py <brief>` SHALL exit 1, printing one line per problem, when the brief's title does not
say `hard`, when it has no `At <sha>, <YYYY-MM-DD>.` line with a sha of 7 to 40 lowercase hex digits, when its
`## For the cut` holds no line, or when a command of an `**Acceptance:**` or `Verify:` item in its `## Decisions` or
`## For the cut` breaks the shell rules of `skills/mf-cut-change/scripts/verify_check.py`: one plain command, no `$(…)`, shell
variable, loop or `cd`. A command is a backticked span that holds a space and is no output, as `verify_check.py` reads one.
It SHALL read the brief as CommonMark does: a section opens at the ATX heading written `## Decisions`, `## Dependencies` or
`## For the cut`, and runs to the next heading of level one or two, in any form, or HTML heading of those levels; a section's
lines split at a newline. A carriage return not before a newline SHALL exit 1, naming its line. It SHALL also exit 1 when a
line of `## For the cut` is none of: a blank line; a head, opening
`<n>. ` and one space at the line's start; under a head, a `- models: ` or `- **Acceptance:** ` line indented three spaces or
as far as its head's text; a line indented at least two spaces past its Acceptance line, after that line or its
continuation; or the cut's `Cut <YYYY-MM-DD> as <id> at <sha>.` line. It SHALL also exit 1 when a head names a slug, an
`after` entry or a `beside` entry that the home's `SLUG` of `skills/mflib/line.py` refuses, a bump other than `minor` or `patch`, no `after:` or
more than one, or more than one `beside:`, or when an item has no `models:` line, more
than one, or one not naming the build, converge, release and cut station in order, then any of the build-moderate,
build-close, conformance, adversarial and fix parts in that order, each with a model and effort of `[A-Za-z0-9._-]` alone, then at most a
last `shadow`. The converge, conformance and adversarial part MAY instead be the word `skip` alone, in place of its model and
effort. It SHALL exit 1, naming the item, on a skip beside `shadow`, on `converge skip` beside a conformance, adversarial or
fix part, and on `conformance skip` and `adversarial skip` together. A head MAY
omit `beside:`. A build,
converge, release, conformance or adversarial model MAY open with a host, `claude/` or `codex/`; a host it does not know, or a
host on the cut, fix, build-moderate or build-close model, SHALL exit 1, naming it. It SHALL also exit 1 when a line of `## Decisions`, `## Dependencies` or
`## For the cut` holds a character for which `str.isprintable()` is false, printing `brief: halt — <section> line <n>: a
character isprintable() refuses`; when a heading of any form, a line of an HTML block, or a line holding an inline `<h1>`…`<h6>`
tag, that is not `## Decisions`, `## Dependencies` or `## For the cut` as written, reads as one of them once its `<h1>`…`<h6>`
tags and every character but a letter or a digit are dropped and case is folded,
a letter or digit outside ASCII standing for any one, and at least one ASCII letter left, or a second heading is
one of them as written; a line inside a fenced or indented code block SHALL be none of these; when the brief has no
`## Dependencies`; and when that section is neither `None.` nor a table of item,
package, constraint and why whose every row names a `## For the cut` item's slug, a package and a constraint. It SHALL also
exit 1, naming the fact, when an item of `## Facts` does not end ``(`<path>:<line>[-<line>]`[, …] at `<sha>`)``, each path
repository-relative with a `/` or a leading `./`, none absolute or holding `..`, each sha 7 to 40 lowercase hex digits: a
basename, a bare line number and a legend are refused. It SHALL also exit 1, printing `brief: halt — ## Phases: phase <n> has no
rating`, for each phase of `## Phases` that carries neither ` · hard` nor ` · moderate`, the phase read as `mflib.brief.phases`
reads it for the scaffold; a brief with no phase line SHALL halt nothing here.
It SHALL exit 0 printing `brief: ready for the cut` when none holds, and 2 when the brief cannot be read or a span cannot
be parsed. It SHALL run no command it reads.
`brief_check.py --facts <brief>` SHALL print each fact of `## Facts` as JSON — its text, each cited path with its first and
last line, and its sha — or the lines of a fact out of grammar and exit 1. `brief_check.py --models <brief> <slug>` SHALL print
the models file of the `## For the cut` item named `<slug>` as TOML, in the form `conduct.py` reads, exit 1 printing the item's
halts when its line is out of shape, and exit 2 when no item has that slug.

#### Scenario: A brief out of shape
- **WHEN** a brief's title says `light`, or it has no `At` line, or a `Verify:` in its `## For the cut` holds `$(…)`, or an
  item's slug or cut effort holds `$(…)` or `;`
- **THEN** `brief_check.py` exits 1, naming each
- **AND WHEN** a `## For the cut` line opens `- ` where `<n>. ` is due, a `| ` line sits under a head, an unindented line
  follows a head, or a head holds a second `after:`, or an item has a second models line
- **THEN** `brief_check.py` exits 1, naming the line or the item
- **AND WHEN** a head holds a second `beside:`, or a `beside` entry holding `;`
- **THEN** `brief_check.py` exits 1, naming the item

#### Scenario: A models or Acceptance line with no head
- **WHEN** a brief's `## For the cut` holds a `- models: ` or `- **Acceptance:** ` line three spaces in before any head
- **THEN** `brief_check.py` exits 1, naming the line as outside the item grammar

#### Scenario: A models line naming hosts
- **WHEN** an item's models line reads `build claude-opus-5-5 high · converge claude-opus-5-5 high · release
  claude-sonnet-5-5 medium · cut claude-opus-5-5 high · conformance codex/gpt-6.1-sol high · adversarial codex/gpt-6.1-sol
  high · fix claude-opus-5-5 high · shadow`
- **THEN** that line halts nothing
- **AND WHEN** a part names `gemini/x`, or the fix or cut model opens with a host
- **THEN** `brief_check.py` exits 1, naming the item and the word

#### Scenario: A models line naming a skip
- **WHEN** an item's models line reads `build claude-opus-5-5 high · converge claude-opus-5-5 high · release
  claude-sonnet-5-5 medium · cut claude-opus-5-5 high · conformance claude-opus-5-5 high · adversarial skip`, or its converge
  part reads `converge skip` with no conformance, adversarial, fix or shadow part
- **THEN** that line halts nothing
- **AND WHEN** a skip stands beside `shadow`, `converge skip` beside a `fix` part, or `conformance skip` beside `adversarial
  skip`
- **THEN** `brief_check.py` exits 1, naming the item
- **AND WHEN** a skip part names a model, as `adversarial skip claude-opus-5-5`
- **THEN** `brief_check.py` exits 1, naming the item

#### Scenario: A models line naming a moderate build
- **WHEN** an item's models line reads `build claude-opus-5-5 high · converge claude-opus-5-5 high · release
  claude-sonnet-5-5 medium · cut claude-opus-5-5 high · build-moderate claude-sonnet-5-5 high`
- **THEN** that line halts nothing
- **AND WHEN** the `build-moderate` part comes after `conformance`, or its model opens with `claude/`
- **THEN** `brief_check.py` exits 1, naming the item

#### Scenario: A models line naming a close build
- **WHEN** an item's models line reads `build claude-opus-5-5 high · converge claude-opus-5-5 high · release
  claude-sonnet-5-5 medium · cut claude-opus-5-5 high · build-moderate claude-sonnet-5-5 high · build-close claude-sonnet-5-5 high`
- **THEN** that line halts nothing
- **AND WHEN** the `build-close` part comes before `build-moderate` or after `conformance`, or its model opens with `claude/` or `codex/`
- **THEN** `brief_check.py` exits 1, naming the item

#### Scenario: A checked line holds other whitespace
- **WHEN** a line of a brief's `## For the cut`, `## Dependencies` or `## Decisions` holds a no-break space, an ideographic
  space, a tab, a vertical tab, a form feed, U+200B or U+2060
- **THEN** `brief_check.py` exits 1, printing `brief: halt — <section> line <n>: a character isprintable() refuses` for that line

#### Scenario: A For the cut heading in another form
- **WHEN** a brief holds ` ## For the cut`, `##<tab>For the cut`, `## For the cut ##`, `## For the cut` followed by U+200B,
  `For the cut` underlined `---`, `<h2>For the cut</h2>`, or `## For the cut` with a Cyrillic `о` for its `o`, besides its
  `## For the cut`, or that heading twice
- **THEN** `brief_check.py` exits 1, naming each such line

#### Scenario: A For the cut heading in a fenced block
- **WHEN** a brief holds `## For the cut` inside a fenced code block, besides its own `## For the cut`
- **THEN** that line halts nothing and opens no section, as CommonMark reads it

#### Scenario: A lone carriage return
- **WHEN** a brief's line holds a carriage return not before a newline
- **THEN** `brief_check.py` exits 1, naming that line

#### Scenario: A brief's packages
- **WHEN** a hard brief has no `## Dependencies`, or one that is prose, or a row naming no `## For the cut` item
- **THEN** `brief_check.py` exits 1, naming each
- **AND WHEN** it reads `None.`, or each row names an item, a package and a constraint
- **THEN** that section halts nothing

#### Scenario: A hard brief
- **WHEN** a hard brief has its `At` line, its `## Dependencies`, a filled `## For the cut` and plain commands
- **THEN** `brief_check.py` exits 0 and prints `brief: ready for the cut`
- **AND WHEN** a head also carries `· beside: 0097-cross-model`
- **THEN** that head halts nothing

#### Scenario: A fact in the citation form
- **WHEN** a brief's `## Facts` item ends ``(`skills/x/a.py:12-14`, `docs/b.md:3` at `ccfa6a1`)``
- **THEN** `brief_check.py` accepts it, and `--facts` prints its text, its two paths with their lines, and `ccfa6a1`

#### Scenario: A fact out of the citation form
- **WHEN** an item cites a basename `a.py:12`, a bare `:12`, a legend `C:4357-4406`, a path holding `..`, or ends with no
  `at <sha>`
- **THEN** `brief_check.py` exits 1, naming that fact, and `--facts` prints no JSON

#### Scenario: A brief's models file
- **WHEN** an item's models line holds `build-moderate`, a `codex/` checker, a `skip` and a last `shadow`, and its head says
  `decide: recommended`
- **THEN** `--models <brief> <slug>` prints `decide = "recommended"`, a table per station and part with `executor` where a host
  is named, `skip = true` where the part skips, and `shadow = true` under `[converge]`
- **AND WHEN** `<slug>` names no item
- **THEN** it exits 2

#### Scenario: A phase with no rating
- **WHEN** a brief's `## Phases` holds a phase line `2  the module` that carries neither ` · hard` nor ` · moderate`
- **THEN** `brief_check.py` exits 1, printing `brief: halt — ## Phases: phase 2 has no rating`
- **AND WHEN** every phase carries a rating, or `## Phases` holds no phase line
- **THEN** that section halts nothing

### Requirement: One module writes and parses the models file

`skills/mflib/modelsfile.py` SHALL be the one writer and parser of `.minions/changes/<change-id>/models.toml`: the map of its tables and keys, the text `brief_check.py --models` prints, the parser, each key's reader, the token rule, the hash and the write. `brief_check.py` and `conduct.py` SHALL go through it; `conduct.py` SHALL keep each station's executor, model and effort defaults, the comparison with the plan and its child run of `brief_check.py`. The module SHALL find the file through `skills/mflib/layout.py`. The models line's grammar SHALL stay in `skills/mflib/brief.py`, and its `cut` part SHALL write no table: the cut's model goes on `conduct.py cut`'s own arguments.

The module's one map SHALL name `rescue` and `supervise`, each a model and an effort with no host, among the parts a models line writes, after `fix`, as the `[rescue]` and `[supervise]` tables; it SHALL name `auto_grant` as the person's key, which a tool reads and never writes. A key the map does not name SHALL be ignored, `tier` among them, and `[converge.review]` and `[converge.security]` SHALL be read no more. Every `model` and `effort` of every table of the map SHALL be letters, digits, `.`, `_` and `-` alone, and a table that holds another word SHALL halt its version, naming the table and the word. `brief_check.py` SHALL take `rescue` and `supervise` as optional parts, after `fix` and before an optional last `shadow`, each of three words and with no host, and SHALL halt a part out of that order or with a host.

The module's read SHALL follow no link, not block, take a regular file alone, read at most `65,536` bytes and decode them strictly. A missing file SHALL be no file, and a version with none SHALL run on the defaults; a link, a dangling link, a pipe, a folder, a file over the bound, a byte that is not UTF-8 and text that is not TOML SHALL each be a broken file. A broken file SHALL halt its version alone, wherever the run plans or takes it, naming the file and why, and SHALL fail the cut's check naming it. `conduct.py status` SHALL name it after the version's line and go on, and the viewer SHALL read no skip from it. The hash the cut's check compares SHALL be taken over the bytes of that read.

The module's write SHALL go through the staged write under the change folder's descriptor and refuse a link; a failed write SHALL stop `conduct.py cut` with exit 2. `brief_check.py --models <brief> <slug> --write <change-id>` SHALL run the parse `--models` runs, then write its text through the module in the current directory's repository, and print `brief: wrote .minions/changes/<change-id>/models.toml`; its exits SHALL be `--models`', and 2 for a failed write.

#### Scenario: A bad byte in a models file
- **WHEN** a version's models file holds a byte that is not UTF-8 and another version is open
- **THEN** the run halts the first version, naming the file, and the other version goes on

#### Scenario: Text that is not TOML
- **WHEN** a version's models file holds `[converge`
- **THEN** the run halts that version at its take, and the plan reads no skip from it

#### Scenario: A link, a pipe or a folder at the file
- **WHEN** a link, a pipe or a folder stands at `.minions/changes/<id>/models.toml`
- **THEN** the version halts naming the file, no read blocks, and a cut's check fails naming it

#### Scenario: A file over the bound
- **WHEN** a version's models file is `65,537` bytes
- **THEN** the version halts naming the file, and the file is not parsed

#### Scenario: No models file
- **WHEN** a change's folder holds no `models.toml`
- **THEN** each station of the version runs on the defaults, and the cut's check fails as no models file

#### Scenario: A word that is no token
- **WHEN** a version's `[build]` table holds `model = "TMPDIR=/tmp/mf-codex-x"`
- **THEN** the version halts naming `build` and the word, and no worker starts on it

#### Scenario: An old checker table
- **WHEN** a version's models file holds `[converge.review]` and no `[converge.conformance]`
- **THEN** conformance runs on the checkers' defaults, and `[converge.review]` is read for nothing

#### Scenario: A key the map does not name
- **WHEN** a version's `[converge]` table holds `tier = "high"`
- **THEN** the key is ignored, and no table of the file is refused for it

#### Scenario: A rescue and a supervise part
- **WHEN** a brief's models line ends `… · fix claude-sonnet-5-5 medium · rescue claude-sonnet-5-5 high · supervise claude-opus-5-5 high`
- **THEN** `brief_check.py --models` prints `[rescue]` and `[supervise]` tables, each with `model` and `effort` and no `executor`, after `[converge.fix]`

#### Scenario: A rescue part before fix
- **WHEN** a models line names `rescue` before `fix`
- **THEN** `brief_check.py` halts the line out of shape

#### Scenario: A supervise part with a host
- **WHEN** a models line names `supervise codex/gpt-6.1-sol high`
- **THEN** `brief_check.py` halts, naming that `supervise` takes no host

#### Scenario: A line with neither part
- **WHEN** a models line names no `rescue` and no `supervise`
- **THEN** the file holds neither table, and the rescue runs on `[build]`'s models and the supervisor on its defaults, as before

#### Scenario: A status read of a broken file
- **WHEN** `conduct.py status` runs and a version's models file is not UTF-8
- **THEN** that version's line keeps its stage and gains ` — changes/<id>/models.toml: it is not UTF-8`, and the command exits 0

#### Scenario: A link where the write lands
- **WHEN** a link stands at `.minions/changes/<id>/models.toml` and the run writes the entry's text
- **THEN** the cut stops with exit 2 naming the file, and the link's target is unchanged

#### Scenario: A hard link at the file
- **WHEN** the file has a second name and the run writes the entry's text
- **THEN** the name holds the new text and the other name keeps its old bytes

#### Scenario: The attended cut's writer
- **WHEN** `brief_check.py --models <brief> a --write 0001-a` runs on a brief whose item `a` names its models
- **THEN** `.minions/changes/0001-a/models.toml` holds what `--models` prints, and the command prints `brief: wrote .minions/changes/0001-a/models.toml`

#### Scenario: The writer's flag beside no `--models`
- **WHEN** `brief_check.py <brief> --write 0001-a` runs
- **THEN** it exits 2 and writes nothing
