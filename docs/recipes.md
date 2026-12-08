# MinionsFactory — the recipes

What an extension edits today: a station, a state file, a new fact on the board, an OS, an executor, a converge role. Each section names the files, the row it
adds to [the module map](modules.md) and the structure rule of `tests/test_structure.py` that holds it, per
[D83](decisions.md#d83--the-code-is-layered-with-named-seams-held-by-the-gate).

```
  the map says what exists ──▶ modules.md
  a recipe says what an extension edits ──▶ recipes.md
  the rules hold both ──▶ tests/test_structure.py ──▶ make gate / make check
```

## A station

A new `mf-*` skill, with or without scripts.

| file | edit |
|---|---|
| `skills/mf-<name>/SKILL.md` | the station's instructions; its frontmatter follows the Agent Skills standard, with `name`, `description`, `license` and `compatibility`; `pin.py` exports the `skills/` tree and links each `mf-*` folder, so the pin needs no edit |
| `skills/mf-<name>/scripts/<script>.py` | each script, a `uv` script per [the coding standards](../CODING_STANDARDS.md) |
| `tests/test_<script>.py` | each script's tests |
| `skills/mflib/line.py` | the station's name in `STATIONS`, and in each subset its reader holds: `CONDUCTOR_STATIONS` for the conductor, `BRIEF_STATIONS` for the brief's model pick, `METRIC_STATIONS` for the metrics |
| `skills/mf-ship/scripts/conduct.py` | when `mf-ship` starts it: `PLANNED`, and its prompt in `PROMPTS` |
| `AGENTS.md`, `README.md` | the station in the `skills/` bullet of *Layout*, and a row in the README's table of skills |

- **Row:** one per script, layer `station`, its `names` cell the base names it names, `—` for none.
- **Base name:** a script's base name must be held by one file under `skills/` and `scripts/`: an edge finds its file
  by base name, and `check_map` fails on a base name that more than one file holds.
- **Rules:** `check_map` holds the row. `check_loads` lets the script name a file of its own folder or of the shared
  home, never another station's script or `conduct.py`. `check_cycles` and `check_names` hold no cycle and no `_name`
  taken from a named file. `check_lists` fails a literal list of station names outside `skills/mflib/line.py`: a reader
  binds the home's table.

## A state file

A new file in `.minions/changes/<change-id>/`, per
[D57](decisions.md#d57--one-folder-per-change-in-minions).

| file | edit |
|---|---|
| `docs/decisions.md` | the file's name in `D57`'s list |
| the writer's `SKILL.md` or script | where it is written, and its lines |
| `skills/mf-ship/scripts/conduct.py` | when the run reads it: through `change_dir` |
| `skills/mf-ui/scripts/viewer.py` | when the page shows it |
| `scripts/metrics/run.py`, `skills/mf-review-metrics/scripts/review_metrics.py` | when a metric reads it, through `change_dir` |

A reader takes `change_dir(primary, change)` from `skills/mflib/layout.py`, the home's run-directory layout. It keeps
its own git call for the primary, and `layout.primary_of` maps git's answer to it. It takes what a module parses —
`statuslog.runs` for a status log's runs, `statuslog.dated` for a run's date and each event's clock and day,
`runlog.timed` for an event's moment, `findings.unquoted` for a frontmatter value's quotes, `prices.rows` for the price
table, `kept.repos` for the record of projects — and writes no regex of a format a module owns. An old run's form is
read through `skills/mflib/eras.py`, which no station loads: `verdicts`, `severities`, `category`, `old_names` and
`old_change` beside `blocking` and `refuted`. The metric scripts read each state file through the module that owns it.

A writer stages the file through `write` of `skills/mflib/statefile.py`, which renames `<name>.tmp` over it and raises
`WriteFailed` for the writer to word; a reader takes `statefile.read`, which follows no link. The status log is
written and parsed through `skills/mflib/statuslog.py`, its path `layout.status_log(primary, change)`. The findings
files are written and parsed through `skills/mflib/findings.py`, their paths `layout.findings_file(primary, change, role)`,
their folder found through `layout.beneath`. The debt is the cards under `.factory/debt/`, written through
`skills/mflib/debtfile.py`, their folder `layout.debt_dir(tree)`, and no lock. The run log is written and parsed through `skills/mflib/runlog.py`, its folder
`layout.runs_dir(primary)`, and the claim through `skills/mflib/claim.py`, its path `layout.claim_file(primary)`; each
finds its folder through `layout.beneath`, which splits the path into the primary and the parts, `.minions` the first. The
models file is written and parsed through `skills/mflib/modelsfile.py`, its path `layout.models_file(primary, change)`. The
queue is written and parsed through `skills/mflib/queue.py`, its folder `layout.queue_dir(primary)`. The kept files of
the home folder, the pin's files among them, are written and parsed through `skills/mflib/kept.py`, as is the read of
the operator's `ship.toml`; their paths are `layout.kept_file(primary)` and its neighbours in the layout module.

- **Row:** none, unless the extension adds a script; then a row as for a station, its `names` cell holding `layout.py`.
- **Rules:** `check_layout` holds that `.minions` is joined in `skills/mflib/layout.py` alone: a string constant
  elsewhere equal to `.minions`, or starting `.minions/`, fails unless `LAYOUT_SITES` lists the pair. It holds the home
  folder's names there too: a string constant elsewhere that contains `.mf-ship-origin`, or equals `XDG_CONFIG_HOME`,
  `XDG_DATA_HOME` or `XDG_STATE_HOME`, fails whatever the list holds, and `LAYOUT_SITES` lists neither.
  `check_formats` holds the format names in `skills/mflib/`: a string constant elsewhere equal to `status_log.md` or a mark's name,
  or containing `## Run`, `# Ship run`, the card head `- **` or `- \*\*`, or the run log's clock `\d\d:\d\d:\d\d` or
  `(\d\d):(\d\d):(\d\d)`, fails unless `FORMAT_SITES` lists the pair.

## A new fact on the board

A fact the page shows that a state file holds, per [D82](decisions.md#d82--the-viewer-is-an-operator-tool).

| file | edit |
|---|---|
| the format's module under `skills/mflib/` | the parser, beside the writer: it takes the text and gives a typed value |
| `skills/mf-ui/scripts/viewer.py` | the projector: read the file through `statefile` and the module, add the value to `project`'s tree |
| `skills/mf-ui/assets/index.html` | the page: set the value as text |
| `tests/test_<module>.py` | the parser's cases, each shape of the file |
| `tests/test_viewer.py`, `tests/test_viewer_pins.py` | the projector's cases, through `project`, `projects` or `read_part` |

- **Row:** none, unless the extension adds a script; then a row as for a station.
- **Rules:** `check_formats` fails on a format name the viewer spells; `check_loads` lists the viewer's loads of
  `conduct.py` and `converge.py`, and a new one needs a decision.

## An OS

A platform other than macOS or Linux. Today's OS commands are `sandbox-exec`, `bwrap`, `caffeinate`, `sysctl` and `ps`.

| file | edit |
|---|---|
| `skills/mflib/platform.py` | `OS` and `side`, the host's side, read once; `Policy`, `profile`, `confine` and `has_sandbox`, the sandbox, `confine` and `has_sandbox` on Linux through `bwrap`; `no_sandbox`, why no sandbox stands; `refused`, its refusal per `OS`; `arch`, the host's architecture; `process`, a process's `ps` field; `has_hold`, `hold_awake`, `no_hold` and `CAFFEINATE`, the awake hold; `marks`, the worker sandbox's names |

- **Row:** none, unless the extension adds a script; then a row as for a station.
- **Rules:** `check_os` fails on an OS command a file other than the port, `skills/mflib/platform.py`, names unless
  `OS_NAMES` lists the pair; the port needs no pair. A new command joins `_OS_WORDS`, so the rule finds it.

## An executor

A worker host beside `claude` and `codex`.

| file | edit |
|---|---|
| `skills/mflib/line.py` | `EXECUTORS`, which the conductor's `--executor` choices and the brief's host check read |
| `skills/mf-ship/scripts/conduct.py` | `argv`, its command line and sandbox flags; `_executor_missing`; its log readers beside `_codex_denied`, `_codex_limit` and `usage_limit` |
| `skills/mflib/layout.py` | `SKILLS`, each host's skills folder, which the conductor checks and the pin links |
| `skills/mf-converge/scripts/converge.py` | `fixer`, its attribution line; `Host`, when it needs a call the conductor does not give |
| `skills/mf-review-metrics/scripts/review_metrics.py` | its session reader beside `_codex_sessions`, `_codex_spent` and `_codex_usage` |
| `tests/escape_drill.py` | the sandbox-escape drill for it |

Until the home holds the executor port, an executor is a branch in each of these. When the home holds the port, it is
one module there.

- **Row:** none, unless the extension adds a script; then a row as for a station.
- **Rules:** `check_loads` holds that `converge.py` reaches an executor through the `Host` the conductor hands it,
  never by naming `conduct.py`. `check_names` holds that no reader takes a new `_name` from `conduct.py`.

## A new converge role

A checker beside `conformance` and `adversarial`, whose cards a worker writes under its own prefix.

| file | edit |
|---|---|
| `skills/mflib/line.py` | the role in `ROLES`, and its card-id prefix in `PREFIXES`; `ROLE_OF` is the inverse and needs no edit |
| `skills/mflib/findings.py` | the role's blocking grades in `BLOCKS` |
| `skills/mflib/eras.py` | the role's old name in `ROLES`: `CHECKED` of `skills/mf-review-metrics/scripts/review_metrics.py` pairs it with the home's roles by position, and fails on import when the two differ in length |
| `skills/mf-converge/scripts/converge.py` | the pickup check's `conformance, adversarial = ROLES`, which unpacks exactly two roles |
| `tests/test_line.py`, `tests/test_list_pins.py` | the literals that pin the roles, the prefixes and the grades |

- **Row:** none, unless the extension adds a script; then a row as for a station.
- **Rules:** `check_lists` fails a literal list of the roles outside `skills/mflib/line.py`: each reader binds
  `ROLES` and names a card's role through `ROLE_OF`, per
  [D96](decisions.md#d96--the-lines-own-words-live-once-in-skillsmflibline-py).

## A commit subject or trailer

A new subject a script writes or reads, or a new trailer key, per
[D97](decisions.md#d97--commit-subjects-and-trailers-live-once-in-skillsmflibcommitspy).

| file | edit |
|---|---|
| `skills/mflib/commits.py` | the builder, typed and documented, or the key beside `CHANGE`; a subject read by a pattern takes a compiled pattern as `RELEASE` does |
| the writer and each reader | the call of the builder, and `mflib.commits.trailers` for a `trailers:key=` format; a reader compares a subject with the builder's text |
| the skill's `SKILL.md` or reference | the example, written at the prose's placeholders, as `docs(<change-id>): amend the change directory` |
| `tests/test_contracts.py` | a row of `CONTRACTS`: the skill file and the builder text at the placeholders |
| `tests/test_commits.py` | the builder's literal at `0001-todo` |
| `tests/test_structure.py` | the head in `SUBJECT_HEADS`, when a script would otherwise spell it |

- **Row:** none, unless the extension adds a script; a script that imports `mflib.commits` gains `commits.py` in the `names` cell of its row.
- **Rules:** `check_subjects` fails a string constant outside `skills/mflib/` that holds a head of `SUBJECT_HEADS` or
  `trailers:key=`, unless `SUBJECT_SITES` lists the pair. `check_contracts` fails a skill file that lacks a builder's text.
