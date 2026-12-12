# Decisions

The choices in force today, each with its reason. A decision states a choice that could have gone another way; a
rule whose breach is a defect is a [principle](principles.md). An entry is written in the present tense and holds
no history: when a change adds or overturns one, it edits this page in one of its phases, and its own
`design.md` keeps how that came about.

An id in force is never reused or renumbered. A new decision takes the next number, in the group it belongs to.

```
  plan ────▶ cut ───▶ build ───▶ converge ───▶ release
    └─ Planning ─┘       └─ The check loop and the release ─┘
     D5…D10, D38, D58, D59, D62, D81, D65, D69, D77, D80, D103, D104  D11…D17, D40, D43, D49, D50, D82, D63, D64, D66, D68, D71, D73, D74, D75, D78, D79, D92

  The shape D1…D4, D52, D83, D96, D98, D100, D102, D108, D109, D110, D111, D112 · The target repo D18, D46, D48 · Repo conventions D19…D23, D36, D37, D39, D41, D42, D44, D45, D47, D51, D53, D55, D56, D57, D94, D60, D61, D67, D70, D72, D76, D84, D85, D95, D86, D101, D105, D106, D107, D87, D88, D89, D91, D93
```

## The shape

What MinionsFactory is, and what it is not.

### D1 · One feature is one change, one version, one release

**A change is the unit of work and of release: one small feature, its own branch, its own version, its own tag. A
minor delivers one feature; a patch delivers none. The phase count is not bounded: phases may be many when they are
all about one thing.**

- **Why:** small is what makes acceptance testable and a release revertable.

### D2 · The product is the practice and its skills

**What MinionsFactory ships is a way of working — grill, cut, build, converge, release — as installable skills. It
is not a framework. The stations install nothing into the repo they work on; `mf-bootstrap` writes a new
repo's starting files, once. A skill may bundle a standard-library script, or one whose PEP 723
header names a package the person approved, run from its own package and never copied into the target ([D43](#d43--project-health-is-measured-per-change-from-the-repos-own-catalogue)).
Scripts may share code from one home under `skills/`, `skills/mflib/`, which the pin exports with the skills.**

- **Why:** a tool installed per repo is a copy of the contract in every target.

### D3 · One line of stations, conducted by a person or by an LLM

**The stations are the skills. A person conducts them, or `mf-ship`'s script starts each as a fresh agent process
and checks it from disk (D47). No station is reimplemented: converge's conductor is one script with two fronts, `mf-ship`
and the skill ([D78](#d78--the-converge-conductor-is-a-script)); there is no third way to run the line.**

- **Why:** one source for what a station does. A second implementation of every station drifts from the first.
- **Rejected:** a runner that reimplements the stations · an LLM session waiting on long-running stations.

### D4 · This repo's own gate is Python on uv

**`uv` · `ruff` · `ty` · `pytest`, behind `make gate`; a tool off PyPI is operator tooling (D52). The skills assume
only the `gate` target, so a target repo may use any toolchain.**

- **Why:** a working gate beats a generic abstraction, and the `Makefile` target is the whole interface.

### D52 · A gate tool off PyPI is operator tooling

**A gate step whose tool PyPI does not ship runs from `PATH`. Its version is written in `AGENTS.md`, and CI installs
that exact version, checked against the release's checksum. Betterleaks, the gate's secret scan, is one.**

- **Why:** uv pins what PyPI ships, and a scanner with no PyPI build still needs one version everywhere; the checksum
  keeps CI's copy the one `AGENTS.md` names.
- **Accepts:** a local gate runs the version on `PATH`, and fails where the tool is missing.

### D83 · The code is layered, with named seams, held by the gate

**The code has layers: the skills' prose, their scripts, one shared home, `skills/mflib/`, and the ports a script
reaches the world through. A call goes down only. The conductor is the one script that loads a station, in process, as
it loads `converge.py` ([D78](#d78--the-converge-conductor-is-a-script)); no station loads another station or the
conductor. The world is reached through named seams — the platform, whose file is `skills/mflib/platform.py`, the
executor, the host and the tooling. `docs/modules.md` gives each script its layer, and `tests/test_structure.py` holds
the map, the loads, the private names, the cycles, the OS commands, the state paths spelled outside
`skills/mflib/layout.py`, the format names spelled outside `skills/mflib/` — the card head `- **`, written by
`skills/mflib/findings.py` and `skills/mflib/debtfile.py`, the status log's name `status_log.md` and its heading
`## Run`, written by `skills/mflib/statuslog.py`, and the run log's title `# Ship run` and the event's
clock `\d\d:\d\d:\d\d`, in either spelling, written by `skills/mflib/runlog.py`, and a literal tuple, set or list of strings that are all words of one table of
`skills/mflib/line.py`, written outside the home ([D96](#d96--the-lines-own-words-live-once-in-skillsmflibline-py)), among them — the seed line its folder fixes before a script's first `mflib` import, and a threat-model
surface for each Python file under `skills/`, in `make gate` and `make check`.**

- **Why:** the refactoring series moves code one region at a time, and a shape no gate holds drifts back with the next
  feature: a load of another station, a borrowed private name, a cycle, an OS command in a new file.
- **Accepts:** today's breaches, each on a list in `tests/test_structure.py` that only shrinks
  ([D79](#d79--a-tool-finds-a-checker-judges)); the viewer's `status_log.md`, `## Run`, `.minions`, `_cuts` and
  `_frontmatter` entries are gone, as are the state-path and format entries of `review_metrics.py`: the lists hold
  only the files it loads and the private name it reaches · a name that is no load, held as an edge · a row in `docs/modules.md`
  for each new script.
- **Rejected:** a layer table beyond the map's layers · a rule per file · a new gate step · a decision per rule.
- **Amends:** D2, D57 and D79, each edited where it lives; [D96](#d96--the-lines-own-words-live-once-in-skillsmflibline-py) adds the lists kind here.
- **Fix note (D98):** the subjects kind. `check_subjects` of `tests/test_structure.py` fails a string constant outside `skills/mflib/` that holds a commit subject's head or `trailers:key=`; its `SUBJECT_SITES` list is empty.
- **Fix note (D100):** the halts kind. `check_halts` of `tests/test_structure.py` fails a string constant, or the part of an f-string, outside `skills/mflib/` and outside a docstring that holds a halt kind's words; its `HALT_SITES` list is empty.
- **Fix note (D109):** `PRIVATE_REACH` of `tests/test_structure.py` holds no `viewer.py` row for `_progress` or `_rating`: the viewer reads the list through the home, `skills/mflib/progress.py`, and reaches no private name of the conductor for it.
- **Fix note (D110):** the home holds the runner, `skills/mflib/git.py`, and the scripts run git through it where 0185 moved them: the conductor's and integrate's `_run`, and the one copy of `NO_HOOKS` and `RUN_OPTIONS`.
- **Fix note (D108):** the cycle list is empty: `CYCLE_FILES` of `tests/test_structure.py` holds no file, and `brief_check.py` reads the `## Dependencies` table through the home, `skills/mflib/brief.py`, and loads no conductor.
- **Fix note (D112):** the home holds the worker logs' readers, `skills/mflib/workerlog.py`, and the conductor calls them through it.

### D96 · The line's own words live once, in `skills/mflib/line.py`

**The stations, roles, executors, bump kinds, phase ratings, halt stages, the change-id patterns and the remote call's
settings stand once in the home, `skills/mflib/line.py`. A script binds its list to the home's table, and
`tests/test_structure.py` fails a literal list of them outside the home.**

- **Why:** a list spelt where it is read comes back with the next feature, and no gate sees the fifth copy.
- **Accepts:** a binding of the same name in each reader · the lists of `brief_check.py` and `run.py` that hold a word of
  their own · the sites `LIST_SITES` lists, which only shrink.
- **Rejected:** a module per list · a rename in each reader · a list of efforts.
- **Amends:** D83, which gains the lists kind.
- **Fix note (D108):** the lists of `brief_check.py` that hold a word of their own stand in the home, `skills/mflib/brief.py`, with the parts that read them.

### D98 · Commit subjects and trailers live once, in `skills/mflib/commits.py`

**Each commit subject a script writes or reads, the trailer keys and the `Decided-by` values stand once in the home,
`skills/mflib/commits.py`. A script builds a subject through it and reads one by equality against its builder;
`release.py`, the conductor and `integrate.py` read the release subject by its one pattern, `chore(release): vX.Y.Z`.
`tests/test_contracts.py` fails a skill's prose that lacks the home's text at its placeholders.**

- **Why:** a subject spelt where it is written and again where it is read drifts, and nothing held the prose equal to
  a script. A tip that says `chore(release): next` is no release commit to any reader.
- **Accepts:** the build's tick and repair subjects, which no script reads · `Decided-by: rescue`, which no script reads
  and the test holds to the prose · the sites `SUBJECT_SITES` lists, which only shrink.
- **Rejected:** a matcher function per subject · a reader for `Decided-by: rescue` · a phrase scan of the prose · a
  looser release pattern.
- **Amends:** D21, D42, D53, D60, D61 and D83, each closed with a Fix note; D83 gains the subjects kind.

### D100 · The halt kinds' words live once, in `skills/mflib/halts.py`

**The words of the halt kinds the line routes on — `cap reached`, `amend needed`, `verify: halt`, `usage limit`,
`re-plan`, `semantic conflict`, `release: drop — `, `release: resume — `, `lost the race` and `cut_check: halt — ` — stand once in the
home, `skills/mflib/halts.py`, with a builder for each text a script writes. A producer builds a halt's text through the
home. A consumer tests it with the home's `holds`, for a word anywhere in the text, or `leads`, for a word at its start,
and keeps its own match. The conductor's cause rows are built from the same words, `findings.halt_ids` partitions at the
home's amend lead, and `tests/test_structure.py` fails a string constant outside `skills/mflib/` that holds a kind's
words.**

- **Why:** a halt's reason is free text. A kind spelt where it is written, where it is read and again in the cause table
  drifts, and a route or a cause changes with no test that names it.
- **Accepts:** each consumer keeps its match, so `cap reached` after other words is a cap to the conductor and none to
  converge · the drift between readings stays: the cause table's worker row against the worker pattern, `HALT_HEAD`
  against `HALTED`, `cap reached, …` against `cap reached — …`, `amend needed` with and without its dash, and
  `verify failed` and `plan edit refused`, routed nowhere and caused `other` · the skills' prose and the prompts spell the
  words · the list `HALT_SITES` is empty, and a listed site that is gone fails.
- **Rejected:** a matcher function per kind · one match mode for all · a regex per kind · a cause table in the home ·
  extending `statuslog.py` · a phrase scan of the scripts.
- **Amends:** D83, D88 and D90, each closed with a Fix note; D83 gains the halts kind.

### D102 · The marks an agent writes are written by `conduct.py mark`, through the builders of `skills/mflib/marks.py`

**An agent writes `build.closing`, `build.halt`, `cut.halt`, `integrate.red`, `integrate.settled`, `release.held`,
`release.flag` and `rescue.md` with `conduct.py mark <change-id> <name>`, the names and forms one table,
`MARK_FORMS`. The command builds the text through the builder of `skills/mflib/marks.py`, fills the head from
`git rev-parse HEAD` of the cwd or of `--tree`, and writes it with `marks.write`. `release.pre` has a builder too,
and `release.py` writes it through it. The readers are unchanged, and `tests/test_contracts.py` fails a station's
`SKILL.md` that lacks the command for a mark of its row.**

- **Why:** each mark has a reader that takes less than the prose asked for, and a head an agent types is a sha it may
  get wrong. One builder gives the bytes one home, and the head comes from git.
- **Accepts:** a mark written by hand still reads, as the readers take what they took · the files of free prose,
  `build-notes.md`, `integrate.md`, `integrate.resolved` and `build.discarded.patch`, stay prose writes · a well-formed
  change id that names no version makes an empty folder, as a hand-made folder does.
- **Rejected:** a command line in `skills/mflib/marks.py` · a subcommand a mark · an agent-typed sha, checked by the
  command · a reader changed to fit the prose · a phrase scan of the prose.
- **Amends:** D57, closed with a Fix note.

### D108 · The brief's schema lives once, in `skills/mflib/brief.py`

**The brief's sections, item head, models line, `## Phases` lines, `## Dependencies` rows and `## Facts` grammar stand
once in the home, `skills/mflib/brief.py`, which imports no package. `brief_check.py`, `cut_context.py` and `conduct.py`
read a brief through it. A caller that declares `markdown-it-py` makes the tokens and hands the home its lines and
tokens. `brief_check.py` loads `verify_check.py` alone, and no conductor.**

- **Why:** a format spelt in three scripts changes in three places, and a phase line the check ignored stopped the
  scaffold. One home gives the check and the scaffold one reading. A home with no package keeps each importer's script
  header as it was.
- **Accepts:** the child runs `--sections`, `--facts` and `--models` stay, each printing what it printed · a token
  typed `Any` in the home, so a wrong token attribute is found by the tests alone.
- **Rejected:** `--sections` read in process, which adds `markdown-it-py` to two script headers · a `Stop` in the home ·
  a phase required in every hard brief · a `_` name in the home.
- **Amends:** D83 and D96, each closed with a Fix note.

### D109 · The plan files' formats live once, in `skills/mflib/progress.py` and `skills/mflib/proposal.py`

**`tasks.md`'s `## Progress` list stands once in the home, `skills/mflib/progress.py`, and the proposal's frontmatter
once in `skills/mflib/proposal.py`; each imports no package. A script reads a format through its module, and the scaffold
of `cut_context.py` and the release's `bump:` → `version:` rewrite write it through the same module. No script holds a
pattern of either format.**

- **Why:** each format had a writer and many readers, each reader with a pattern of its own, and the patterns
  disagreed: a phase-shaped line in a fence counted to one reader and not another, and a bare `after:` value read three
  ways. One module a format gives every reader one reading.
- **Accepts:** the cut check still requires a rating on each phase line, a check and no read · `findings.py` keeps the
  findings file's frontmatter reader · no tick writer, the build agent ticks by hand · the sub-task patterns of the
  checks and the build's prose stay where they are.
- **Rejected:** a tick writer no script calls · one module for both formats · a Markdown or YAML parser in the home.
- **Amends:** D83, closed with a Fix note.

### D110 · Git runs through one runner in the home, `skills/mflib/git.py`

**The conductor's and integrate's `_run` call one runner in the home, `skills/mflib/git.py`: `run` returns the finished
process, and `Unavailable` says a missing git or a timeout, which each caller turns into its own `Stop(2)` with its text
unchanged. `NO_HOOKS` and `RUN_OPTIONS` stand once there, and `conduct.py`, `pin.py`, `integrate.py`, `converge.py` and
`release.py` read them through it.**

- **Why:** the two `_run` bodies were one body, and each option tuple stood byte for byte in several scripts; a guard
  fixed in one copy left the others behind. One runner gives the hardened call one place.
- **Accepts:** a move and no change of behaviour: each text, argv and environment of both bodies stays · the remote door
  `_outside` stays the conductor's · the wrappers that run git unhardened keep their own bodies until 8b moves them, with
  the structure rule against a raw git argv and the threat model's trust boundaries.
- **Rejected:** `GIT_NO_REPLACE_OBJECTS` and an `input` parameter in this version · `env` merged over `os.environ`,
  which would change the conductor's `_outside` calls.
- **Amends:** D83, closed with a Fix note.
- **Fix note (D111):** the wrappers that ran git unhardened run through the runner, which sets `GIT_NO_REPLACE_OBJECTS`
  beside `GIT_NO_LAZY_FETCH` and takes `input` for stdin.

### D111 · Every local git call runs through the runner, and a structure rule holds it

**Each wrapper of the plan, cut, build, converge, release and the conductor's own calls starts git through
`skills/mflib/git.py`, which stops a hook, fsmonitor, a lazy fetch and a replace object, and takes `input`. A wrapper
keeps its name, its timeout, and its error type and text. `tests/test_structure.py` fails a list literal whose first item
is `git`, outside the runner's file; its `GIT_SITES` holds the `(file, function)` pairs that stay, and a pair that no
longer matches fails.**

- **Why:** a worker can write `.git`, and these scripts run at the conductor's rights, so each raw call was a way in: a
  hook, a replace ref or a lazy fetch runs the worker's text. A rule keeps the next wrapper from coming back raw.
- **Accepts:** the operator scripts, which run at the operator's rights and read no worker's repository · two argv
  builders that another runner runs, `_evidence` of `converge.py` in the sandbox and `search` of `verify_check.py` · a
  list that only shrinks · a call that builds its argv some other way than a list literal, which a reader of the diff
  holds · a timeout that propagated raw reads as the caller's own failure text.
- **Rejected:** a rule on a `subprocess` call, which misses the helper form most wrappers use · a list of file names,
  which hides a new call in a listed file · one timeout for every wrapper.
- **Amends:** D110, closed with a Fix note.

### D112 · The worker logs' readers live once, in `skills/mflib/workerlog.py`

**The readers of a worker's log — denials, a missing tool, the first turn, a usage limit and its reset, a Codex
rollout's windows, tokens, cost and a started MCP server — and `HEADROOM`, `WINDOWS`, `MISSING` and `DENIALS` stand once
in the home, `skills/mflib/workerlog.py`. Each reads both log formats, as it did in the conductor. The conductor calls
them as `workerlog.<name>` and keeps no copy; `_stamp`, `_quota` and `_until` stay in it.**

- **Why:** no private name crosses a file, so the five readers the run calls are public in the home. The conductor keeps
  its writes, so the threat model's words on who stamps and appends stay true.
- **Accepts:** a move and no change of behaviour: a Codex log costs `0.0` to `cost_of`, and `tokens_of` takes a Codex
  log's turns before a Claude `result` · the metrics readers keep their copies of the cost and token reads · the start
  side, `argv`, `worker_settings`, `sandboxed`, `work` and `_executor_missing`, stays in the conductor.
- **Rejected:** one interface for both executors in this version · making the copies that disagree agree before they
  move · a private name read across files.
- **Amends:** D83, closed with a Fix note.

## Planning

How an idea becomes a change the build can run.

### D5 · A change is planned with `mf-plan` and written with the OpenSpec CLI

**`mf-plan` grills a version to settled decisions and writes the brief, and at a hard close queues its cut
([D59](#d59--a-hard-plan-closes-on-a-checked-brief-and-queues-its-cut-on-the-persons-yes)); the OpenSpec CLI's `instructions` shape
each artifact, and its `validate --strict` is the check on a change. `mf-plan` takes its frontier rounds from the
adopted `grilling` skill it replaces.**

- **Why:** the line's practice must run on every executor, and a plugin one host carries cannot; the OpenSpec CLI
  is maintained elsewhere and stays adopted.
- **Rejected:** wrapping `grilling` — a plugin other hosts lack, text that moves upstream · `to-spec`, which
  collides with `openspec instructions` · `to-tickets`, which is redundant · a `docs/agents/` adapter, which has no
  reader.

### D6 · A change's artifacts are its record

**`proposal.md`, `design.md`, `tasks.md`, the spec delta and `brief.md`, the brief the cut copied into it, are the
whole record of a change; no other planning document is kept beside them
([D104](#d104--the-lines-plan-is-tracked-and-the-brief-ships-with-its-change)). `design.md` carries the measurement
behind each decision, not only the conclusion.**

- **Why:** a second copy drifts, and a reason kept nowhere is re-derived by the next change.

### D7 · The cut writes to the build's input contract

**`mf-build` owns the list of what a change must meet (`I1…`) and the prose rules (`P1…`); `mf-cut-change` carries
the same ids and checks them before it commits the change ([D38](#d38--the-cut-commits-without-waiting)). `facts.py`
places the brief's facts at `HEAD`, its helpers read the unplaced ones, and `cut_check.py` decides the self-check's
mechanical rows ([D77](#d77--a-mechanical-step-is-a-script)). It runs each `Verify:`
search's pattern at `HEAD` through `verify_check.py`, and a fresh worker's plan review asks whether each task can be
built as written, a second review only after a fix that changes a decision or a task
([D65](#d65--a-lighter-plan-review-and-build)); it runs no gate. The conductor runs the cut's checker and, after it, each
`Cut checks` command of the primary's `AGENTS.md` over the cut's worktree.**

- **Why:** a change the build cannot run is cheapest to catch at the cut. A check read and never run, or a plan
  read only by its writer, lets a plan the code cannot satisfy reach the build; a gate on the base plus a change
  directory re-proves the base.
- **Rejected:** the cut reading its own plan · the full gate at the cut.
- **Held in step by:** the id scans in `tests/test_skills.py`.

### D8 · The OpenSpec CLI is recorded, not pinned, and stays out of this repo's gate

**Its version is written in `AGENTS.md`. This repo's `make gate` and CI never run it; the cut runs
`openspec validate`. A target's gate may: the one `mf-bootstrap` writes validates the specs.**

- **Why:** a moving CLI version can hand an author different instructions, but can never turn CI red.
- **Accepts:** a spec that drifts from OpenSpec's format is caught only at the next cut. Reopen if a release folds a
  spec `validate` rejects.
- **Why a target's gate may:** a new target has no CI to turn red, and its spec is all it has to check.

### D9 · Relax scope, never acceptance

**A change too big to build is split or rescoped. Its acceptance is never loosened: every requirement keeps a check
a test could express.**

- **Why:** a vague acceptance is what lets an unfinished change read as done.

### D10 · A change with no behaviour change says so

**It declares `skip_specs: true` and keeps an empty `specs/`. No requirement is invented to satisfy a validator, and
a deleted capability leaves no marker directory behind.**

- **Why:** an invented requirement corrupts the spec tree; a tombstone nothing checks blocks validation.

### D38 · The cut commits without waiting

**`mf-cut-change` commits the change once its self-check passes, and the person reads it after. A `## Dependencies`
that is not `None.`, a self-check item the cut cannot meet, and a plan-review doubt left to the person still wait for
the person's OK; an unattended cut halts there instead ([D58](#d58--a-settled-brief-is-cut-by-a-conductor-station)),
save a `## Dependencies` whose rows its brief approves, which it commits and the run checks
against its queued copy ([D62](#d62--a-queued-cuts-packages-are-approved-at-the-plan)). Starting `/mf-build` is the OK for
the `Verify:` commands.**

- **Why:** the cut is almost always right, and a wrong one costs one more commit; the wait cost a *"please commit"*
  every time.
- **Accepts:** an edit after the read is a further commit on the branch, before the build.

### D58 · A settled brief is cut by a conductor station

**`conduct.py cut <slug> <bump> brief=<path>` queues a settled brief under the queue lock in the home folder, reserving
its number in `.minions/cuts/<id>`. The run makes the branch and worktree, runs `mf-cut-change unattended=yes` sandboxed
to that worktree, the run directory and the brief, checks the cut on disk and builds it. Unattended, the brief's switch
`decide: recommended` takes the recommended option, logged as a `C<n>` row in the change's `brief.md`, the copy the
scaffold writes, not in the brief outside the tree
([D104](#d104--the-lines-plan-is-tracked-and-the-brief-ships-with-its-change)); every other doubt halts at `cut-halted`,
with no rescue, its line naming the answer: a re-plan and `conduct.py rejoin <id>`, which keeps the queued packages and takes a new
one only with the person's `--yes <hash>` ([D62](#d62--a-queued-cuts-packages-are-approved-at-the-plan)). Queuing a cut is the person's yes to cut, run, merge and push
it. The queue's entries, its `briefs` and `supervised` records and its rejoin requests are written and read through
`skills/mflib/queue.py`, in a typed entry, no link followed.**

- **Why:** the person's chat stayed busy with cuts, and two cutters raced for one id.
- **Rejected:** a background subagent in the person's session · the id given at dispatch · an `AGENTS.md` switch · a
  rescue for a cut halt · the parameters in `.minions/`, where a worker writes.
- **Accepts:** a Codex cutter's root is its brief's folder, so `cut` and the station refuse a Codex brief that does not
  stand alone in its folder: the person's other notes stay out of its reach.

### D59 · A hard plan closes on a checked brief, and queues its cut on the person's yes

**At a hard close `mf-plan` names per change the models of the build, converge, release and cut station and the switch
`decide: recommended`, runs `brief_check.py` until it passes, shows the `## For the cut` items and `conduct.py status`, and
asks once, "confirm, and queue it?". Yes, or `then=ship`, runs `conduct.py cut` per change in order
([D58](#d58--a-settled-brief-is-cut-by-a-conductor-station)), and is the person's yes to every merge and push in the run it
joins or starts; no ends on `/mf-cut-change`. Under `decide=recommended` the person's yes at the close is the planner's
own confirm, and the planner queues as `then=ship` does
([D103](#d103--the-planner-decides-by-its-recommendations-and-a-mutation-run-has-a-wall-budget)). The plan never cuts.**

- **Why:** a cut in the person's session kept the chat busy, and a brief out of shape is a cutter's doubt made at the
  plan.
- **Rejected:** the plan cutting · a light brief queued · a question per change.

### D62 · A queued cut's packages are approved at the plan

**A hard brief's `## Dependencies` holds a row per package the person approved in a round — item, package, constraint,
why — or `None.`. `conduct.py cut` copies the rows into a typed entry of its home queue, and a rejoin of a queued cut keeps
them, taking a row they lack only with the person's `--yes <hash>` of the new rows; the cut station halts a cut whose
`design.md` lists a package or constraint outside them, and never reads the brief for approval. A cut halt the plan answers names the brief and `conduct.py rejoin`; a hand cut halts on an id the
queue holds.**

- **Why:** a queued cut halted on packages approved in chat, where no station reads, its halt naming no answer, and the
  planning thread then cut the queued id by hand.
- **Rejected:** approval read from the brief at cut time, which the cutter can edit · a rejoin copying the brief's rows
  again unconditionally, which takes a row a cutter planted after a disk fix (the person's decision on `0091·S1`) · a
  nested line under the item · judging a looser constraint, which needs each ecosystem's version grammar; an exact npm
  version needs none ([D81](#d81--an-npm-package-is-approved-at-an-exact-version-and-installed-offline)).

### D81 · An npm package is approved at an exact version and installed offline

**An npm package is a `## Dependencies` row `npm:<name>` at an exact version, a scoped name allowed; a range, a tag, a URL,
a path, a git reference or an alias is refused at the queue. `conduct.py cut` and each run's start fetch the lock's tree and
the cut's approved rows into `.minions/npm-cache`, under the OS sandbox with the network open, install scripts off, the
registry fixed and nothing published in the last 7 days resolved. A Claude worker, a Codex worker and `sandboxed()` run npm
from that cache, offline, scripts off. A version whose tracked `package.json` holds a direct package that the default
branch lacks and no row approves at that exact version halts before converge.**

- **Why:** a worker with the registry in reach installs any package, through `make` if not by typing `npm`; the person
  approves the direct packages, and the lock pins what they pull in. The cache alone leaves a package a worker adds to a
  manifest unjudged, so the build's end checks the manifest against the rows the cut kept in `design.md`.
- **Accepts:** the lock's tree is trusted as the person committed it to the default branch, so the 7 days bound what a row
  resolves alone · a package that needs its install script fails red at the gate, and the queue prints its flag · a run
  starts with the network where a lock is tracked · the fetch acts once the machine's pin moves ([D55](#d55--one-pinned-mf-release-per-machine)).
- **Rejected:** a range or a tag, which needs a grammar per ecosystem ([D62](#d62--a-queued-cuts-packages-are-approved-at-the-plan)) ·
  a `Ship network:` line for the registry, which takes a publish while the proxy reads a hostname alone · `npm` on a
  worker's allowlist · a fetch outside the sandbox, as the wheel fetch runs, because npm unpacks archives · a fetch at
  `rejoin` or by a worker · the cache alone, with no check at the build's end.
- **Amends:** D62's rejected grammar, narrowed for an exact version.

### D65 · A lighter plan review and build

**The cut's plan review runs once; a second, by a new worker, runs only when a fix after the first changes a `design.md`
decision or a brief's `## Decisions` row, a `C` row included, or adds or removes a task. Every plan review is a fresh worker on Sonnet 5.5 · high
([D40](#d40--workers-are-fresh-and-observable)). A change whose highest row of *Suggesting models* is the moderate one is
suggested Sonnet 5.5 · high for its whole build, where the session offers it: one `[build]` model a change. The review's
question asks, of each requirement the delta adds or changes and each rule a decision states, what else produces its subject
and what the plan exempts.**

- **Why:** a second review on every cut put reviews at 18–52% of a cut's cost, and the run now repairs a wrong plan — rescue, the supervisor, the amend
  round — at about $3 a time; a Sonnet build costs about half per line, and a fresh session per phase saved about $1 a build.
- **Rejected:** a second review after every fix · resuming a reviewer by a message.

### D69 · A version names what it builds beside

**A version that only shares files with another names it in `beside:` and builds in parallel from the default branch;
`after:` is kept for a symbol, decision or requirement the other adds, and holds the build until that one releases. The
plan's parallel-with check proposes which, `beside:` by default. `conduct.py cut` and the cut carry it into the proposal's
frontmatter, and nothing waits on it: integrate, and under the switch the supervisor, settle the overlap as they settle any
moved base.**

- **Why:** most of 0081–0095's `after:` links only avoided file overlap, each holding a build through the other's
  converge and release, while integrate already merges a moved base in.
- **Accepts:** an overlap settled at integrate — a supervisor's spend, or a person's halt — where `after:` would have waited.
- **Rejected:** `after:` for overlap — a wait the merge makes needless · a run-time reader of `beside:` — nothing it would
  order.

### D77 · A mechanical step is a script

**The cut's preconditions, the context it reads and the placing of the brief's facts in it, the scaffold of its artifacts,
the readers of a deleted name, the self-check's mechanical rows and the models file are scripts; the cut's LLM writes the
plan and judges what no script can check. The conductor runs the checker, whose rows include `V7`, `V8` and `K7`
([D89](#d89--the-conductor-checks-the-cut)). `conduct.py cut` writes
`models.toml` from `brief_check.py --models`, through `skills/mflib/modelsfile.py`, when it queues the cut;
`brief_check.py --models --write` writes it for the attended cut; and a cut halts on a changed file.**

- **Why:** the cut's main session was $3.39 of a $6.99 cut, most of it turns that ran a rule: the preconditions, a fact's
  moved state, the self-check table. A script holds a rule the same way each run.
- **Accepts:** the file is checked at the cut alone; a later plant stays the class the threat model accepts.
- **Rejected:** a checker that judges the deterministic rows ([D66](#d66--two-checkers-conformance-and-adversarial)) · the
  cut's LLM writing the models file, which a worker can edit · the cut reading archived changes as examples.
- **Amends:** D7, D40 and D41, each edited where it lives.

Fix note (2026-12-09, 0177-checks): the self-check's mechanical rows are the rows of `ROWS` in `cut_check.py` and the preconditions are `CHECKS` in `cut_pre.py`, each one table, per [D99](#d99--a-checkers-checks-are-one-table-in-its-script).

### D80 · The plan reviews run on Sonnet

**The cut's plan reviews run on Sonnet 5.5 · high, the first always and a second only after a fix that changes a decision
or a task. `cut_check.py` settles what a script finds in the plan — `Verify:` sequencing and the record's consistency — and
`facts.py readers` the stand-ins, monkeypatches and readers of a changed name; the packet marks each as settled, and the
reviewer judges the rest, among it what else produces the rule's subject. The reviewer's budget is 25 turns, its tool calls counted by the cut from its transcript, an
overrun recorded in `cut-notes.md`. Each review runs in the foreground, the cut waiting on it, and the cut runs on the
5-minute cache with its reviews.**

- **Why:** the reviews were the cut's dearest worker beside its own context, Sonnet 5.5 is half Opus 5.5's price on every
  rate, and a class of what they raised a script finds; converge's Codex checkers stand behind the plan review.
- **Accepts:** a first review that finds less than Opus 5.5 did · a measure that can put it back: a cut's reviews at most
  $1.40 together, converge's plan-side blockers at most one a version, failing over three versions.
- **Rejected:** plan reviews on Opus 5.5 · a Codex plan review, which needs the conductor to start it between the cutter's
  staging and its commit · a review in the background, which wakes the cut and re-reads its context at each wake · the
  1-hour cache, for waits the Sonnet reviews no longer make.
- **Amends:** D65, D71 and D74, each edited where it lives.

### D103 · The planner decides by its recommendations and a mutation run has a wall budget

**`mf-plan decide=recommended` answers each frontier question by its recommendation, its `## Decisions` row reading
`Mine, recommended`, confirms its own settled table and queues as `then=ship` does. With no `what` it plans the row
`roadmap.py next` prints, and halts on `done`. It stops, the question under `## Open` and nothing queued, on a package, a
premise conflict, a `**HUMAN` phase, a question with no clear recommendation and a change to the surfaces of
`THREAT_MODEL.md`. The operator's session runs `mf-mutate --budget <seconds>` before the plan; at the budget no mutant's
test starts, and the run lists the survivors so far and exits 3. The plan reads the out folder given as `mutate=<folder>`
and writes each survivor to `## Facts`.**

- **Why:** the refactoring line's versions were planned by a person who took each recommendation, and a session that
  starts cold has no person to ask; a mutation run had a cap of mutants and no bound on the clock.
- **Accepts:** a planner that settles a wrong decision, read by the cut's plan review and shipped in the change's
  `brief.md` · exit 3 with a survivor under a budget, so a caller reads the report and not the exit alone.
- **Rejected:** the plan running `mf-mutate`, which [D91](#d91--mf-mutate-is-an-operator-tool-that-makes-mutants-by-fixed-operators) keeps to the operator ·
  exit 1 first under a budget, which hides that the run did not finish · a `what` always required.
- **Amends:** D59, edited where it lives.

### D104 · The line's plan is tracked and the brief ships with its change

**The refactoring line's plan is tracked under `docs/refactoring/`, named by `layout.REFACTORING`: `plan.md`, the
series and its rules; `roadmap.md`, its versions in order; `drafts/`, the parked briefs. A row is done when the archive
holds `<digits>-<slug>` at the revision read, and `roadmap.py next` prints the first row not done; the state is derived
and never written. The planner writes a brief outside the tree; `cut_context.py --scaffold` copies its bytes into the
change as `brief.md`, refusing a brief that names a place outside the repository, and the unattended cutter adds its
`C<n>` rows to that copy, which ships and archives with the change.**

- **Why:** nothing tracked said which version was next, and the decisions a cutter added stayed in a brief outside the
  tree, which its change did not carry.
- **Accepts:** a `C<n>` row the cutter writes after the scaffold's check is held to naming nothing outside by the plan
  review, not a script · converge's workers read the brief's facts beside the change.
- **Rejected:** a tracked brief the cutter edits in place, which leaves the primary dirty and the run refusing it · the
  cut's `Cut` line in the copy, which names the commit it is written after · a row's state written in `roadmap.md`.
- **Amends:** D58 and D6, each edited where it lives.

## The check loop and the release

What happens between the last phase and the tag.

```
  build ──▶ simplify, in place ──▶ freeze the diff ──▶ conformance ‖ adversarial ──▶ all clean? ── yes ──▶ release
                                                            ▲                            │ no
                                                            └── verify ◀────────── fix ◀─┘
```

### D11 · Every station runs MF's own method

**Every station runs MF's own method on every executor: `mf-simplify` in the build, the conformance and adversarial
references in converge. The build reports the executor from runtime evidence; model, provider and editor names select
nothing. Workers follow the host, or the models file's `executor`; converge's take their model and effort from its worker
tables ([D64](#d64--converge-spends-where-judgment-is)),
a checker its executor too ([D68](#d68--converges-checkers-may-run-on-another-host-and-a-shadow-round-measures-it)).**

- **Why:** one method on Claude, Codex or any capable host keeps every run comparable, and the metrics name the host.
- **Accepts:** no native command is used; the person runs them by hand to compare.
- **Rejected:** native engines in production — host-bound, and `/simplify` never runs the tests · silent native
  fallback · routing by a model or provider name.

### D12 · Conformance, adversarial and simplify are kept apart

**Conformance looks for what the plan asks and the code lacks, adversarial for what breaks it, simplify for too much.
Each is its own pass.**

- **Why:** one reader asked to both add what is missing and cut what is surplus does neither well.

### D13 · Simplify runs inside the build and blocks nothing

**The build closes with a simplify pass, its own worker under `mf-ship`, that edits in place and runs `make check` after
each angle; the conductor then runs the gate ([D87](#d87--the-conductor-runs-the-gate)). Its edits are then inside the
frozen diff, so converge's checkers judge them. It is `mf-simplify`. Simplify is a producer, not a checker: it holds no
verdict.**

- **Why:** run last, it would land unreviewed edits after the final check. Given a verdict, taste would spin the
  loop.
- **Rejected:** simplify as a third read-only station.

### D14 · Converge is optional, and a skip is stated

**A change may be released without the check loop. The release then writes `converge: skipped` into its report and
the release commit. The diff patch or either findings file means converge ran, and then both files must exist and
be clean. A plan may also skip converge, or one checker, on the models line; the release then states `converge: skipped —
by plan` or `<role>: skipped`.**

- **Why:** a prose-only change read by hand does not earn the check passes, and a silent skip would look like a
  pass.
- **Accepts:** a checkout that lost `.minions/` reads as skipped, and the skip line is its only record. Reopen
  when an unattended run releases from a fresh checkout.

### D15 · Anchored harms block; drift never does

**Each checker grades on its own scale, and the anchors set the floor.**

| checker | grades | blocks on |
|---|---|---|
| conformance | `blocking` · `drift` · `nit` | `blocking` |
| adversarial | `critical` · `high` · `medium` · `low` | `critical` · `high` |

- **The anchors always block:** data loss, spend, exposure of personal data or secrets, silent wrong output.
  Save one class: a route in a class the threat model's *Out of scope* accepts by name is carded, anchors included.
- **Drift never blocks:** prose the code contradicts — save an amend card, one naming the plan's amend: converge halts
  `amend needed` on it at the debt write, and the person's amend, the rescue's or the supervisor's
  answers it, in one amend round ([D63](#d63--an-answered-amend-gets-one-round-over-its-range)).
- **A repeat goes up one level:** a finding that repeats a debt card.
- **Why:** left to judgement, a costly defect is graded a nit and a typo blocking. The anchors fix the floor; the
  drift tier keeps prose out of the loop.

### D92 · The debt is committed cards under `.factory/debt/`

**Once the loop is clean, converge fixes this run's small cards and its drift, checked by one verify pass that is no
round ([D71](#d71--the-cut-and-converge-read-what-changed)). Everything else, save an amend card
([D15](#d15--anchored-harms-block-drift-never-does)), becomes a card: one file under `.factory/debt/`, named by its id
(`0162-S3.md`), holding the card's text, committed on the version's branch, a security card too and in a public
repository too. Only the scripts write a card file: converge, in one recorded commit after its last round, and the
release commit. A card leaves only by a paydown change's `debt:` list, a still-true check that proves it gone, or the
default branch no longer holding it. The old `.minions/debt.md` is read by id beside the folder, the committed card
winning, until the version that takes the upgrade step out, the step writing the old file's cards as files in its one
commit ([D94](#d94--the-run-state-lives-in-factorylocal-moved-once-by-the-conductor)). A commit that is no commit of the scripts and touches the folder
halts the version. A card is a finding of the check loop, or of the hand read that stands in for it; work with no
finding behind it is planning, and lives outside the repo. The debt never blocks a release.**

- **Why:** a second machine and a cloud line cannot read an ignored file, and the lock kept for the file's two writers
  goes with it. Cards read by strict rules and written once by scripts leave no whole-file rewrite to lose a byte. Small
  fixes are cheapest while the context is fresh, and a debt that blocks would block every release.
- **Accepts:** the debt is public in a public repository, security cards included, accepted by the person on
  2026-11-29 · `debt.record` stops a confused worker, not a hostile one · a card file that fails the strict read halts
  every writer · the fallback to the old file stays until the version that takes the upgrade step out, the step
  writing the old file's cards as files in its one commit.
- **Rejected:** a local pool or a setting · a commit at the cut · a card format beyond the text of today · a checker
  that judges a card.
- **Supersedes:** D16, deleted: the debt file in the primary's `.minions/`, the lock beside it, and the gitignore.

### D17 · The release verifies, folds, archives, tags, and on the person's yes merges and pushes

**It re-runs the gate, folds the spec delta into `openspec/specs/`, archives the change, cuts the changelog with
one `Gate:` line of the gate's times, and tags. Then it asks once; on yes — or `merge=yes`, the yes the person
gave by starting `mf-ship` — it merges into the default branch with `--no-ff` and pushes the default branch and the
tag, save where the machine's `ship.toml` sets `tags = false`; under `merge=yes`, `conduct.py` pushes. It never forces,
never pushes the version branch, never edits feature code. Fold and archive land in one commit. Under a run the release
commit, its tag and the merge are `release.py`'s, run by the conductor, and unsigned; the worker only folds. The
conductor's own merges are signed where the machine signs.**

- **Why:** the yes is the person's act; the commands typed after it added nothing. A fold without its archive
  leaves the spec tree and the change disagreeing. The run's sandbox cannot reach the machine's signer, so the
  script's git signs nothing.
- **Rejected:** `openspec archive` for the fold: the release does the same fold inside a gate-verified commit · a
  separate merge skill: one more invocation · a merge nobody said yes to: `merge=yes` comes only from a run the
  person started.

### D40 · Workers are fresh and observable

**A checker, a verification worker or the cut's plan reviewer is a new host subagent or fresh agent process
receiving explicit task inputs, without the producer's transcript. The conductor — converge's conductor is a script —
dispatches, waits and reads findings from shared disk; role identity persists in that file. Dispatch prefers parallel; workers may run sequentially on one
freeze. The plan reviewer answers the cut with its doubts, each with its `path:line`, and writes no findings file.
Each plan review is a new worker, never a message to the reviewer before it. The cut's helpers are fresh read-only
workers, as its plan reviewer is, answering in the cut's thread and writing no file, and read only a fact `facts.py`
left unplaced: the cut writes their answers to its notes. A checker on another host than converge's is a fresh agent
process the script starts through the run's checker call, and a Codex fixer through the run's fixer call.**

- **Why:** fresh context and observed output provide independence across hosts with different worker APIs.
- **Rejected:** inherited producer history, resumed verification conversations, inline self-review and
  unobservable sibling threads. Missing worker capability halts.

### D64 · Converge spends where judgment is

**Converge's checkers default to `[converge]`'s model, Sonnet 5.5 · high, its conformance worker on the mid tier · high,
its adversarial worker on the strongest tier · high, and its fixer on the mid tier · medium always: the models file's
`[converge]`, `[converge.conformance]`, `[converge.adversarial]` and `[converge.fix]`, which `conduct.py` reads once and
passes to `converge.py`. Verify runs at medium. Conformance reads `bundle.md` — the
decisions the change cites, in full, an index of all, and each requirement the delta modifies or removes,
as a diff from the living spec — in place of the decisions file and the living spec.**

- **Why:** converge was most of a run's spend, its conductor judges nothing, and the decisions file was 47% of a worker's
  reading set.
- **Accepts:** a checker whose table names no model runs on `[converge]`'s; a decision the change does not
  cite is read by its index line alone; the build's model is `[build]`'s, a moderate phase's `[build.moderate]`'s.
- **Rejected:** a mid-tier conductor alone — every worker follows it · the skill reading the models file — a worker can write
  it.

### D66 · Two checkers: conformance and adversarial

**Converge runs two checkers, save one a plan skips ([D75](#d75--a-person-may-skip-converge-or-a-checker-per-version)).
Conformance judges the code against the change's own spec, design, tasks and the decisions it
cites, from the change's artifacts, its bundle and the diff, reading no code beyond the diff's hunks; it grades `blocking` ·
`drift` · `nit`, on the mid tier. Adversarial tries to break the change — races, edge cases, exploits, security — from the diff,
the source and tests around it and the threat model; it grades `critical` · `high` · `medium` · `low`, `high` a bug that would
block, on the strongest tier. Each reads `diff.patch` once. `debt_match.py` is a command over the module
`skills/mflib/debtfile.py`: it writes the debt cards on the diff's files to `debt-cards.md`, and no worker reads
`.factory/debt/` or `.minions/debt.md`. A verify round after a fix reads its open cards, the fix diff and `references/verify.md`.**

- **Why:** of 0072–0089's blockers, spec conformance as text caught 29% and adversarial correctness 60%; review and security
  found 11 issues twice; the debt was 11.4% of a round-1 review's reads, cited by no blocker; a verify spent 40–50% re-reading
  its file and the method.
- **Accepts:** conformance misses every race and parser edge, which adversarial owns · a security card is known by its
  category, which the checker writes.
- **Rejected:** four checkers — two earn their cost · a checker judging the deterministic checks — the gate, `gate_check.py`,
  the `Verify:` lines and coverage stay scripts · the old names: "security" read as security only.

### D68 · Converge's checkers may run on another host, and a shadow round measures it

**A conformance or adversarial table may name its executor, and the models line its host. A checker on another host than
converge's is started by the converge script through the run's checker call, on the plan's model and effort,
within converge's remaining time, or on Claude while Codex is limited
([D76](#d76--a-codex-usage-limit-falls-back-and-halts-only-what-runs-on-codex)),
and the script reads its findings from disk. A fixer table may name Codex; it halts at a limit and never falls back.
Under `[converge] shadow = true`, round 1 also runs the other host's checkers on the same freeze, into shadow files that drive
nothing, and `overlap.py` counts what each side alone caught. The review metrics read per role and executor.**

- **Why:** the person wanted Codex's review with Claude's fix, and the numbers first.
- **Accepts:** a shadow pair's spend each round 1 it is on.
- **Rejected:** a shadow on every round.

### D71 · The cut and converge read what changed

**The cut's plan reviewer starts from a packet — the change directory, `HEAD`, the cut's notes and the question — with a
budget of 25 turns, and a second review judges only the change directory's diff since the first. The cut's helpers run on
Sonnet 5.5 · medium, and the cut writes their answers to `cut-notes.md`. Round 1's fix pass takes the pickup with its blockers; once no blocker
is open, a pickup's fix is checked by one verify worker at medium, on adversarial's model when a card it picked is
adversarial's, else conformance's, which is no round. The bundle holds each changed requirement as a diff, the debt cards on
the diff's files have their own file, and the release reads the findings files' frontmatter and card lines alone.**

- **Why:** 0097's plan reviews re-read everything, and its helpers, on the strongest model, re-read what another worker of
  the cut had read; 0096's last round verified only pickups; the bundles repeated the delta; the release read both findings
  files whole for their verdicts.
- **Accepts:** a budget the reviewer counts itself, and a review that reaches it leaves the rest unread, its doubts the
  person's or the switch's.
- **Rejected:** a commit between the reviews · the pickup
  verified in a full round · the release reading the frontmatter alone — a `fixed` blocker would pass.

### D49 · One review method, one depth

**Converge runs MF's method at one depth — one fresh worker per role, from a packet given up front, its decisions and
the requirements its delta changes, as diffs, in a bundle of what the change cites. The conformance and adversarial files are the same for every
change.**

- **Why:** one fresh reader per role, with the same checklist and finding bar, found what many readers found, at a
  fraction of the cost.
- **Rejected:** native review in production · `high` as the default · a third findings file
  — a shadow file drives nothing ([D68](#d68--converges-checkers-may-run-on-another-host-and-a-shadow-round-measures-it))
  · nested fan-out · a high tier: 5 of 5 at both depths, 89 workers and 55.6 M tokens against 2 and 4.2 M.

### D43 · Project health is measured per change, from the repo's own catalogue

**A repo that adopts declares its metrics in `metrics/catalogue.toml`. The build collects a draft after simplify,
for the person to read before converge; the release collects on its final tree and commits
`metrics/changes/<change-id>.json`. One bundled script collects and renders; each metric is a Python script it
runs without a shell; the page is generated from the data, never tracked. No catalogue, no metrics, and the
station says so.**

- **Why:** the gate proves a project works, not where it is heading; every number comes from a command, never from
  an agent.
- **Rejected:** an analysis platform — the repo would report outward · a narrative report — a prose copy drifts ·
  a tracked page — a view is regenerable · metrics run on a repo that declared none.
- **Accepts:** a release's data file sits inside the commit it measures, so its `analyzed` names the last build
  commit, and its values are that commit's tree plus the release's staged fold, archive and changelog.

### D50 · Review metrics are read across repos and drawn on one page

**`mf-review-metrics` reads the findings files, status logs and run logs of the repos the operator's config names,
and every repo a run started in, and the operator's Codex sessions, and the transcripts of the folders the config's
`sessions` key lists, leniently — every unreadable field a gap — and
writes one self-contained page and its data, `review-metrics.json`, beside it: tables
per repo and per role, executor and model, the cost per worker, round, role and station, its `plan` and `operator`
stations among them, with first-turn context, four
headline numbers, charts over changes through `mf-build`'s chart, and a record per round and role. Numbers only; it
writes into no repo and is no station of the line.**

- **Why:** choosing a review model, and seeing what it costs, needs the record of every past converge in one place.
- **Rejected:** a recommendation on the page · reading inside a run · a copy of the chart code.

### D82 · The viewer is an operator tool

**`mf-ui` reads the recorded and configured projects' run directories, worktrees and queue entries, the status log, the run
log, a findings file, the queue and `repos` through the home modules, writes only its own state files in the operator's
state folder, binds loopback, shows a `repos` that cannot be read as one row and shows worker-written text as text.**

- **Why:** a person who conducts several versions needs one page of them, and the sandbox that keeps workers from loopback and
  the home folder does not bind the operator's own tool.
- **Rejected:** a root `ui/` · a station of the line · a write to a repo.
- **Accepts:** an unsandboxed server reads files a worker wrote, so a read runs in a child the server kills, and the stream is a
  read of the machine's own projects that any local process can open.

### D63 · An answered amend gets one round over its range

**A converge halt answered past its head — by any commit when both findings files judged that head, else by an amend of the
change directory, the person's, the rescue's or the supervisor's — opens one amend round: a catch-up run marked `· amend` over
`<judged head>..HEAD`, holding the amend, the build's code for a phase it added and converge's own unverified fix. Before its
`start` it runs each `Verify:` the range adds to `tasks.md`; then one judge round and at most one fix round, a blocker left
`cap reached` ([D56](#d56--the-cap-policy)). No amend passes by rule. Conformance keeps the full plan, and the stale-claim pass
searches the whole tree for each claim the amend changes.**

- **Why:** an amended run restarted at round 1 over the whole change with a fresh cap of three: 24% of converge's spend, a
  two-line amend buying a 13-file round, and 0087's and 0088's loops. A scoped round would have missed one nit; the
  stale-claim pass and the `Verify:` re-run catch what an amend breaks outside its diff.
- **Accepts:** code an amend contradicts outside the range, which only the stale-claim pass searches · a decision or
  spec-delta amend judged in one round.
- **Rejected:** a full reopen after a decision amend · a fresh cap of three per amend · by rule for the person's amends.

### D73 · A build runs a fresh worker per phase

**Under `mf-ship`, the build station spawns `mf-build` once per unticked phase, `phase=<N>`, and once for the close,
`phase=close`: simplify alone, on `[build.close]` when the models file names it. A phase spawn passes only on its phase
ticked at `HEAD` on a clean tree, so none runs twice without an amend between. The conductor's `close` runs the gate, the
metrics and the plan check, and writes `build.done`; a gate red after the last phase gets one `phase=repair` worker.
Phases hand over through `.minions/changes/<id>/build-notes.md`, of which the conductor keeps 40 lines a phase. The cut
rates each phase `moderate` or `hard`; a moderate one runs on `[build.moderate]` when the models file names it.**

- **Why:** one session carried every phase's reads to its end, most at the last phase; a fresh worker per phase
  simulated cheaper on the largest build and level on the smaller, per the change's design Evidence table.
- **Accepts:** each phase re-reads its base · a note the conductor cuts at 40 lines.
- **Rejected:** a per-phase worker only on big changes — one behaviour is simpler · a tracked notes file — D6 keeps the
  record to four artifacts · a host per phase.

### D74 · Converge's rounds are cut at their causes

**Round 1's fix pass takes the pickup with its blockers, and a pickup fix that commits nothing gets no check. The fixer
records how the code now builds a decision in a `Fix note` closing its entry, which the run reads as no decision change.
`plan_check.py` re-runs each ticked `Verify:` in parallel, passes a `pytest` on the gate's green record, with `-n` and
`-k` among its options, and keeps results by tree, and finds unticked boxes, removed names the plan still claims and the
base's tests gone, at the build's close, which the conductor's `close` runs, and after each fix. It judges in groups,
the reads, the quick commands and the long runs, and a failed group ends it; `plan_check.py --quick` runs the quick
group alone. The conductor runs `--quick` after each phase but the last, and the fixer runs it before its commit. The
build runs it at each phase through `--only`: the phase's `**HALT CHECK**` sub-tasks
first, then each other sub-task's `Verify:`. `make corpus` runs the readers of run data over the repo's own, outside the gate. The
Markdown readers parse with `markdown-it-py`. Plan reviews run on Sonnet 5.5 · high; the cut's default model is Sonnet
5.5 · high.**

- **Why:** across 0080–0100, most rounds past the first were a pickup alone or grew from one, an amend round over plan prose
  a fix left stale, or a blocker a deterministic check could have found.
- **Accepts:** a fix note the person reads after the run · a corpus that reads only what this machine's run directory holds ·
  a header range `uv` resolves at run time.
- **Rejected:** a pickup in every fix pass · grading a mechanism repeat up · `make corpus` in the gate · a hand-split reader
  patched form by form.

### D75 · A person may skip converge, or a checker, per version

**A version's models line may say `converge skip`, `conformance skip` or `adversarial skip`; `models.toml` holds it as `skip =
true` under `[converge]` or the checker's table. A skipped converge sends a built version from build to integrate and release,
the run log naming `converge skipped — plan` and the release `converge: skipped — by plan`. A skipped checker's findings file
is a clean stub at `HEAD`, `mode: skipped`, and the release names it. A repo's `**Converge:**` line in `AGENTS.md` only
pre-fills the line in `mf-plan` and the cut; `conduct.py` reads `models.toml` alone.**

- **Why:** a proof of concept does not earn converge's tokens, and the hand skip D14 allows lived in release alone: the run
  sent such a version back to converge.
- **Accepts:** no hand read and no debt for a skipped converge, the gate the only floor · no security reader under an
  adversarial skip, the release naming it · a planted `skip` in the worker-writable `models.toml`, in the class *Out of scope*
  accepts, as the `decide` switch is.
- **Rejected:** a `**Converge:**` switch `conduct.py` reads — D56, D58 and D60 reject an `AGENTS.md` switch per version · a floor
  under an adversarial skip · `_unjudged` learning a skipped role.

### D78 · The converge conductor is a script

**Converge's conductor is `skills/mf-converge/scripts/converge.py`, which `conduct.py` loads in-process and calls in a version's
thread; `conduct.py converge` runs it by hand, and `skills/mf-converge/SKILL.md` is its front. The checkers, the fixer and the
verify workers are the only LLMs, each a fresh process the run starts, one log each; the gate, the check scripts and a card's
**Still true?** command run under the sandbox runner. A script goes on where it can: one retry, one rewrite worker, one more fix
pass; only the environment, a loop outcome, a red gate, a security card and a clean file still malformed after its one
rewrite worker halt. A findings file that says clean beside a blocking card not closed gets that rewrite worker. The fixer runs on `fix=`'s model always.
Its status log is written through `skills/mflib/statuslog.py`, and its findings files are read and written through
`skills/mflib/findings.py`.**

- **Why:** the conductor was 17–24% of a converge and judged six things; a script reads fields.
- **Accepts:** one implementation with two fronts · a card's **Still true?** prose is never checked · a command that exits 1 is
  moot.
- **Rejected:** a runner that reimplements stations inside `conduct.py` · a python claim leader · a conducting LLM for a hand converge.
- **Amends:** D3, D40, D47, D51, D53, D64, D68, D70, D71 and D76, each edited where it lives.

### D79 · A tool finds, a checker judges

**What a tool can find goes to the gate or to `evidence.md`; the checkers judge the rest. A rule a tool can hold — a lint
family, a docstring limit, a call with no timeout — is a line of `make gate`, its sites cleaned in the change that adds it.
Converge writes `evidence.md` in the change's run folder at every freeze: the suppressions, skips, removed tests and
gate-config edits of the diff, the plan check, the names the diff removes and where the tree still holds them, and the cost
of each added test. Each checker starts from it, never re-derives a line it holds, and judges its judgment half.
Where a change cannot clean every site, the rule carries a named list of the rest, which only shrinks: a listed site that is gone fails the rule, and a change that adds one to a list already in the tree is rejected in review.**

- **Why:** the checkers spent tokens on facts a script finds, and the same syntactic classes came back as debt cards.
- **Accepts:** a line the evidence lists that is no defect, a move between files among them — the checker judges it ·
  coverage-trace stays the worker's, as a removed test's proofs need judging · a timed-out command in the plan check's
  lines is no finding, and raises no card on its own.
- **Rejected:** folding the passes into the gate — it cannot judge a retired proof · an LLM step to gather the facts.
- **Extends:** D66, D77 and D78.

Fix note (2026-12-09, 0177-checks): the sections of `evidence.md` are the entries of `SECTIONS` in `evidence.py`, which `converge.py` builds the file from, per [D99](#d99--a-checkers-checks-are-one-table-in-its-script).

## The target repo

What the skills need from a repository they work on.

### D18 · The contract with a target repo is a layout on disk

**The skills need the layout below from a repo, and nothing else. `mf-bootstrap` writes it once into a new repo,
`.factory/.gitignore` holding `/local/`, with `CHANGELOG.md`, `README.md`, `CODING_STANDARDS.md`, `CONTRIBUTING.md`
([D46](#d46--a-repos-own-rules-live-in-its-coding-standards-and-contribution-guide)), `THREAT_MODEL.md` and
`docs/decisions.md` ([D48](#d48--a-repos-architecture-decisions-and-threat-model-have-a-known-home)); the stations
install nothing ([D2](#d2--the-product-is-the-practice-and-its-skills)).**

```
<target>/
├── openspec/specs/      the living spec
├── openspec/changes/    the active change, and the archive
├── Makefile             with a `gate` target
├── AGENTS.md            what is true of this repo
└── .factory/
    ├── .gitignore       holds `/local/`
    └── local/           run output, ignored
```

`.factory/local/` is ignored by the committed `.factory/.gitignore`. It is the primary checkout's, save the gate's own junit report, which sits in the checkout that ran it at `.factory/local/test-report.xml`, read new first, then at `.minions/test-report.xml`. A repository not yet moved holds `.minions/` in its place until its
first run moves the folder
([D94](#d94--the-run-state-lives-in-factorylocal-moved-once-by-the-conductor)); `AGENTS.md` may declare `Worktrees:` and `Workspace setup:` ([D44](#d44--versions-run-side-by-side-in-worktrees-one-primary-merges-them)).

`metrics/` is optional: a repo that adopts holds its catalogue and its data files there
([D43](#d43--project-health-is-measured-per-change-from-the-repos-own-catalogue)); the bootstrap writes none.

- **Why:** what travels between repos is a layout a reader can find, not a tool.
- **Held in step by:** the layout scan in `tests/test_skills.py`: every entry of the tree has a template in
  `skills/mf-bootstrap/assets/`.

### D46 · A repo's own rules live in its coding standards and contribution guide

**`CODING_STANDARDS.md` holds a repo's coding rules, `CONTRIBUTING.md` how a change lands and the evidence it
carries; `AGENTS.md` names both mandatory context. `mf-build`'s rules are the portable default: a project rule that
names one replaces it. `mf-bootstrap` writes both; an existing repo adopts them by hand, and the cut, the build and
converge read a root `CODING_STANDARDS.md`, `CODE_STANDARDS.md` or `CONTRIBUTING.md` its `AGENTS.md` does not name.**

- **Why:** a rule needs one home every station reads; where none is written, an agent invents one.
- **Rejected:** one combined file · the rules in `AGENTS.md` · a precedence between the coding filenames ·
  migrating existing repos.

### D48 · A repo's architecture decisions and threat model have a known home

**Its architecture decisions live in `docs/decisions.md` — or `ARCHITECTURE.md`, `docs/adr/` — and its threat model
in `THREAT_MODEL.md`: named in `AGENTS.md`, else found by name. The cut designs within the decisions in force,
reading those it cites and an index, the build halts on a phase that breaks one unless the change amends it, and converge
hands its conformance worker its bundle — of the decisions, those the change cites, in full, and an index of all — and
its adversarial worker the threat model. `mf-bootstrap` writes `THREAT_MODEL.md` and an empty `docs/decisions.md`.**

- **Why:** a review judges against what is written down; without a threat model, adversarial falls back on generic
  categories.
- **Rejected:** `SECURITY.md` — a reporting policy, another thing · an `ARCHITECTURE.md` template that goes stale ·
  plan and release reading them.

## Repo conventions

How versions, ids and commits are written, what happens to what is replaced, and what a spec and a test are held
to.

### D19 · One version line

**A change's version, assigned at its release, the `CHANGELOG.md` release, the annotated tag and the project's version
file are one value. The changelog follows Keep a Changelog: each phase appends under `Unreleased`, the release cuts
the heading.**

```
proposal.md `version: vX.Y`    =  CHANGELOG `## [X.Y.0]`  =  tag `vX.Y.0`  =  the version file
proposal.md `version: vX.Y.Z`  =  CHANGELOG `## [X.Y.Z]`  =  tag `vX.Y.Z`  =  the version file
```

The cut declares `bump: minor` or `bump: patch`; `release.py pre` computes the tag through `next_tag.py`, and
`release.py finish` writes `version:` into the proposal it archives.

- **Why:** one source of version truth leaves nothing to reconcile.

### D20 · A change id is an identifier, numbered in cut order

**`<digits>-<slug>`, never renamed once cut, and the name of its branch. The number is held by one change: no other
id on the default branch, on an open version branch or in `.minions/cuts/` holds it, and `conduct.py cut` reserves it on
`origin` under its lock ([D101](#d101--any-number-of-lines-ship-into-one-main)), so numbers are unique and, across
machines, not in cut order; the cut takes the id it is given, and `conduct.py cut` gives the next free one
([D58](#d58--a-settled-brief-is-cut-by-a-conductor-station)); a version is numbered at its release, so work carries a
name, then an id, and a number last.**

Example: `0011-cut-and-gate`, on the branch `0011-cut-and-gate`.

- **Why:** a renamed id splits a change across two trailer values. A number given before the release is a number to
  change later.

### D21 · Every commit names its change

**A commit ends with `Change: <change-id>`, in the trailer block, contiguous with `Co-Authored-By:`. The
bootstrap commit, made before any change exists, is the one without it. A commit a script makes, the release
commit and the release merge of `release.py`, carries `Change:` alone. A worker's commit under a run holds no
`Claude-Session:` line: the run starts each Claude worker with `attribution.sessionUrl` false.**

```
Co-Authored-By: <the session's attribution line>
Change: 0011-cut-and-gate
```

- **Why:** from a commit you find the change; from a change, `git log --grep` finds every commit. A blank line
  inside the block silently breaks it. A session link names the operator's session in pushed history.
- **Fix note (D98):** `skills/mflib/commits.py` holds the `Change:` key and its builder, and the subject of each commit a script makes; `release.py` and the debt commit of `converge.py` write them through it.

### D22 · Authentication and deployment terms belong to the operator

**The operator selects and authenticates the host, model and provider, and checks their terms for the intended
local, scheduled or server deployment. The skills configure no provider and install no host integration.**

- **Why:** subscription and API terms differ by provider and deployment; a portable skill cannot choose them.
- **Accepts:** a missing execution or authentication capability halts instead of becoming an installation task.

### D23 · Superseded is deleted, harvested first

**A file, a skill or a page that is replaced is deleted, not archived or bannered. Before it goes, what it alone
held is moved to a live file. Git keeps the old text; `openspec/changes/archive/` is the only archive.**

- **Why:** a second place for the truth drifts, and a stale page is read as current.

### D36 · Specs are bound by review, not by a checker

**A scenario says what proves it in prose; conformance judges whether a test proves it. No marker ties a test to a
scenario, and the gate does not check the binding.**

- **Why:** a binding checker is per-language code no target repo can run, and it made every spec carry keys only it
  read.
- **Gave up:** the gate failing on a requirement with no test.

### D37 · Tests hold what is true now; nothing tests an absence

**A test asserts a behaviour or a rule the repo holds today. A retired name leaves the tree in the commit that
retires it, checked once by that change's acceptance. A scan may name what a live rule forbids; it never lists
retired names.**

- **Why:** a scan for retired words grows with every retirement, and tests a history rather than the system.
- **Gave up:** a reintroduced name turning the gate red. Conformance's stale-claim pass looks for it instead.

### D39 · A test is placed by its cost

**A test goes to the lowest layer that can fail for it, as a step in an existing test before a new one, on the
engines its outcome depends on — `mf-build`'s `T1`…`T6`. A test is deleted or merged only as the change's
`## Tests` table names it, its proofs carried by a remaining test, retired by a decision in force at the base, or,
when they cover only a requirement the change's delta removes, retired by that requirement removed with the code
under test. Conformance judges each new test's cost and traces each removed one's proofs.**

- **Why:** one browser test per scenario, on every engine, plus one per fix, took a target's CI from minutes to
  most of an hour, unseen; most runs proved nothing another test or a lower layer did not.
- **Rejected:** a coverage review as a third checker: a third findings file and release precondition for a pass
  only some changes need · a time estimate at the cut: setup dominates, so runs × an average misleads.

### D41 · Model suggestions use offered capabilities

**The cutter honors a target menu in `AGENTS.md` and the actual session menu. With no menu it describes the
required capability; it suggests effort only when the host exposes that setting. The cut shows the suggestion and
writes it to `.minions/changes/<change-id>/models.toml`, converge's worker tables on
[D64](#d64--converge-spends-where-judgment-is)'s tiers among it, each host the brief names as its `executor`, never into
the change, for `mf-ship`; model selection
and provider setup stay with the operator. Models the brief names are the person's, chosen at the plan's close:
`conduct.py` writes those when it queues the cut ([D58](#d58--a-settled-brief-is-cut-by-a-conductor-station)), and a cut
by hand writes what `brief_check.py --models` prints, which `--write` writes through `skills/mflib/modelsfile.py`; no
station's prose calls `--write` yet. The models line's rescue and supervise part, each a model and an effort with no
host, after `fix`, are the `[rescue]` and `[supervise]` tables: Sonnet 5.5 · high and the strongest tier · high.**

- **Why:** model menus and effort controls vary by host; invented choices cannot be acted on.
- **Rejected:** hardcoded model names, universal effort settings and automatic provider configuration.
- **Names one model:** *Suggesting models*' moderate row, Sonnet 5.5 · high, taken only where the session offers it
  ([D65](#d65--a-lighter-plan-review-and-build)).

### D42 · Skill prose is held by review, not by phrase scans

**A skill's rules are held by its own text, the spec and review. A test over skill text checks structure a
reader cannot see by eye — the shared id tables agreeing, the card's one owner, bundled references resolving,
the bootstrap templates, the skills' frontmatter and size by the standard
([D93](#d93--the-skills-follow-the-agent-skills-standard)) — never that a sentence exists.**

- **Why:** a phrase scan proves a sentence exists, not that a station obeys it, and it freezes the wording: no
  sentence can be reworded without editing a test, so skill text only grows.
- **Gave up:** the gate failing when a rule's sentence is deleted. Review reads the diff for it.
- **Accepts:** the plan-review scan of `tests/test_skills.py`, which reads the opening words of cells in the cut's review
  table and *Suggesting models*, which sits in `references/models.md`: the Acceptance of
  [D65](#d65--a-lighter-plan-review-and-build) asked for it.
- **Fix note (D98):** a contract held by a test is no phrase scan. `tests/test_contracts.py` holds each skill's subject and trailer equal to the home's builder at the prose's placeholders, and fails naming the file and the text.

### D44 · Versions run side by side in worktrees; one primary merges them

**A repo that declares `Worktrees:` in `AGENTS.md` gets a linked worktree per version, made by the cut from the
primary checkout, which stays on the default branch. Ids are reserved at the cut against every open version branch and
every reservation `conduct.py cut` wrote under its lock ([D58](#d58--a-settled-brief-is-cut-by-a-conductor-station)).
A stacked dependent takes its dependency's built head by a merge
([D72](#d72--a-dependent-builds-on-its-dependencys-built-head)). Every worktree shares the primary's `.minions/`, save the
gate's own junit report, which sits in the checkout that ran it; the release merges in the primary.**

- **Why:** two writers in one checkout collide; git holds a branch in one worktree only; an open branch reserves its id
  once its change is committed, and a queued cut's reservation before.
- **Rejected:** host-managed worktrees — places MF cannot name · rebasing a judged branch.

### D45 · One station merges the default branch into the next version

**`mf-integrate`, run in the primary, merges the default branch into a version's worktree,
applies fixed rules to the CHANGELOG, decision ids — the plan's planned ones too — and spec delta, resolves a hunk both sides only add, hands a semantic
conflict to the person with the merge open — under a version's switch to its supervisor first,
whose settle of spec and docs text it commits ([D61](#d61--a-supervisor-answers-what-rescue-diagnoses)) — and commits
the merge, its body naming every path it settled: a rule, the union, the person, the supervisor, a test fixed. It gates the committed merge in its worktree; a red gate halts with `.red` naming
the merge. Converge's catch-up judges the merge by its remerge-diff, unless
`integrate.py replay` rebuilds it by the fixed rules alone: then it is clean by recomputation, with no worker. `conduct.py` alone merges it into a cut-only branch — a dependent's, or
one the default branch passed before its first worker — and into a started one whose base the default branch passed changing
its gate, save a stacked one; it also merges a dependency's built head into its stacked dependent
([D72](#d72--a-dependent-builds-on-its-dependencys-built-head)). It settles a conflict in `CHANGELOG.md` or
`docs/decisions.md`, and a stacked branch's `CHANGELOG.md` on any merge, by `integrate.py`'s rules, runs the `decisions` rule on every merge, halts on any other conflict, runs
`integrate.py delta` on the open default-branch merge, commits when that passes, and else leaves the merge open with its note; the conductor's own `chore(stack)` merge runs no delta check.**

- **Why:** the merge-in a moved base needs conflicts on the same files every time; a clean merge adds nothing to
  read, and what the merge decided is exactly what review must see. A merge the rules rebuild decided nothing, and
  replay recomputes it rather than trusting the commit body.
- **Rejected:** `merge=union` — it drops a blank line and hides the result from the remerge-diff · rebasing a judged
  branch · resolving silently against either design.

### D47 · `mf-ship` takes cut versions to the default branch unattended

**Run in the primary, `mf-ship` starts `conduct.py`, which builds and converges every open version in parallel,
a dependent building on its dependency's built head ([D72](#d72--a-dependent-builds-on-its-dependencys-built-head)),
then integrates, runs the catch-up round and releases each as it is ready, one at a time, with `merge=yes`. Each
station is a fresh agent process in an OS sandbox, Claude Code's or Codex's, never with prompts bypassed — converge a
script `conduct.py` calls, its workers such processes ([D78](#d78--the-converge-conductor-is-a-script)) — and is
judged by its exit and a check on disk; a failed check halts its version, a halt blocks only what names it in
`after:`, a failed probe at the start halts the run, and one in a live run only the versions on its executor;
a probe a usage limit stopped, only the versions with a station on its executor
([D76](#d76--a-codex-usage-limit-falls-back-and-halts-only-what-runs-on-codex)). A run takes
each queued cut ([D58](#d58--a-settled-brief-is-cut-by-a-conductor-station)) at its start and each poll, up to the cap
of [D84](#d84--a-queued-cut-waits-while-the-line-is-at-its-cap), and its close,
under the queue lock, starts the next run on a request or a cut it never read, never for a cut that only waits. A live run takes a rejoin request, in the
home folder's queue, `~/.mf-ship-origin/<digest>.queue/rejoin/`, where no worker writes, a mailbox that holds no state,
made by its name under the folder's descriptor, a name that is no change id unlinked, and, at each poll, every halt answered on disk ([D60](#d60--a-run-heals-its-own-halts)):
it takes back each requested version whose stage on disk is
no longer a halt, a version cut since its start included, and none whose models file changed since the run read it, nor one
whose converge or integrate halt was answered while its rescue ran, the person's own fix included, save by the person's
amends alone, which waits for a re-run.
A version taken back brings each version it blocked. A converge halt followed by an amend of the change directory, or by
any commit when the findings files judged its head, is answered, and gets one amend round
([D63](#d63--an-answered-amend-gets-one-round-over-its-range)). A re-run resumes from
disk: only a stage left in `HALTS`, a git config key or `origin` URL the run refuses, a git config that changed during the
run, a default-branch commit or version tag no release made, a claimed group it cannot kill, an `origin` it cannot read with no
offline base, or a precondition it stops on, a skill with no link among them, needs the person. A version halt's first
step is its rescue ([D53](#d53--a-rescue-amends-the-plan-never-the-code-or-a-decision)): a stage in `HALTS` needs the
person once a rescue, where one runs, and under the switch its supervisor
([D61](#d61--a-supervisor-answers-what-rescue-diagnoses)), has left it halted. A converge cap of small cards is the run's to grant, never
past a granted round, and a `re-plan` halt needs the person ([D56](#d56--the-cap-policy)). A release reads `origin`
before `release.py pre` and again before its merge, and a push of one release that another line's release made `origin`
refuse recovers ([D101](#d101--any-number-of-lines-ship-into-one-main)).**

- **Why:** once versions are planned and cut, what follows is the line's; the pilot ran it by hand in a dozen
  commands.
- **Executors:** the models file names a station's executor, absent meaning the run's, and a checker's,
  absent meaning converge's.
  One probe runs per executor, Codex's with a checker on a fixture, at the start or before a joining version's first worker
  on it, and a
  worker reaches the primary and the open worktrees alone. A mixed run's Codex station hands its writes to the next station's
  sandbox, never to its start: a Claude worker loads no project settings.
- **Origin down:** a failed read of `origin` waits, whatever its error, and so does a failed push a re-read cannot follow;
  a push `origin` refuses halts, save the push of one release another line's release outran
  ([D101](#d101--any-number-of-lines-ship-into-one-main)). Past `RETRIES` at the start, the run builds, converges and releases locally, judged against
  the **offline base**, and each release and the close push what is pending. The first offline base needs the person:
  `conduct.py anchor`, in their session.
- **A start brings origin in:** a run's start fetches `origin`'s default branch through the conductor's scratch repo and
  fast-forwards the local one, never merging; a failed fetch waits, as a failed read does. It makes the local tag of each
  release commit `origin`'s default branch holds that has none, and pushes it where the machine pushes tags
  ([D84](#d84--a-queued-cut-waits-while-the-line-is-at-its-cap)). `gc.auto` joins the keys the config guard allows.
- **Accepts:** what a command `Ship tools:` names runs, inside the sandbox.
- **Rejected:** an LLM conductor waiting on the workers — the supervisor is a station a halt starts
  ([D61](#d61--a-supervisor-answers-what-rescue-diagnoses)), and converge's conductor is a script `conduct.py` calls, whose
  workers are the stations · `mfa-*` copies of the stations · a state file · workers that
  bypass permission prompts: the list blocks what is off it · telling an auth failure of `origin` from a network one · a
  version held until `origin` answers.

### D72 · A dependent builds on its dependency's built head

**Once a version's one unreleased `after:` dependency passes its build check, with no halt, and its built head holds the
version's base, `conduct.py` merges that head into the version with no agent, writes its sha to
`.minions/changes/<id>/stacked-on`, and the version builds. Built, it waits as `stacked`; once the dependency releases, the
run merges the default branch in, removes `stacked-on`, and converge runs round 1. While `stacked-on` stands, the build's gate
check, its metrics and `plan_check.py`, `mf-simplify`'s range and the gate's diff coverage take it as their base. An amend of the dependency's
change directory past that head that changes a decision resets the version to its cut commit, until the merge back, even
once the dependency released; it stacks again on the dependency's next build, or, the dependency released, builds again on
the default branch.**

- **Why:** a dependent waited through its dependency's converge, about 45 minutes, which rarely changes the code it builds on.
- **Accepts:** a dependent built on code its dependency's converge has not judged — it never converges or releases before
  that converge and release · a reset that drops the dependent's build and any amend of its own · a forged `stacked-on`,
  which narrows the build's gate check, plan check and diff coverage alone: the run removes it before converge and the release.
- **Rejected:** rebasing the dependent onto the built head (D44, D45) · stacking on two dependencies, or on a head that lacks
  the dependent's base · stopping a running build at a re-plan.

### D84 · A queued cut waits while the line is at its cap

**`in_flight` under `[queue]` in the operator's `ship.toml`, under `$XDG_CONFIG_HOME/minionsfactory/`, is the most
versions a run keeps at a station; `conduct.py run` reads it once at its start. With a cap, the run takes a queued cut, at
its start and at each poll, in id order, only while fewer versions of its own repository are in flight than the cap; a
cut that waits is not read, keeps the run alive, starts no next run at the close, and carries its reason, `<n> in flight,
cap <N>`, in its queue entry's `waits`, a wait when it is a non-empty string, which `status`, `conduct.py cut` and the viewer
show. A version is in flight while its thread
runs, its rescue and supervisor included, no halt names the run and every `after` id it names is shipped, its cut included;
a final halt frees its slot. A rejoin request naming a cut, the
take-back of a version and a version already cut at the run's start run past the cap. No file, no `[queue]` table and no
key mean no cap; a file that cannot be read — a link, a FIFO, a folder, a file over 65,536 bytes, a bad byte, a TOML
error or a file nested too deep — stops `conduct.py run`, `cut`, `status` and `report`, and a value that is no whole
number above 0 stops `run` and `cut`, each with exit 2, naming the file.**

- **Why:** the person runs this repo's line and another repo's line on one laptop, each one version at a time, to save the
  CPU; the cap is a fact of the machine, so it stands in the operator's folder, where no worker writes, and a final halt
  at night frees its slot for the queue behind it.
- **Rejected:** a switch in `AGENTS.md` or a parameter in `.minions/` ([D58](#d58--a-settled-brief-is-cut-by-a-conductor-station)
  rejects both) · an environment variable · a count across the machine's lines, or a read of the CPU load · pausing a
  version in flight · a new meaning for `after:`.
- **Also read:** `tags` under `[push]` of the same file is read by the same reader, at a run's start and by `status`;
  `false` makes the machine push no tag, a value that is not `true` or `false` stops the run with exit 2, and the tag
  pushed or not is [D47](#d47--mf-ship-takes-cut-versions-to-the-default-branch-unattended)'s.
- **Accepts:** a count that passes the cap after a rejoin or a grant, until it falls · a version stacked on its dependency
  builds with the CPU and uses no slot · the cap read once, so a change of the file takes effect at the next run · a stale
  reason in the entry of a cut a killed run left waiting, until the next run's start.

### D85 · A cloud environment's setup script is a script of this repository

**`scripts/cloud_setup.py`, run as root by the machine's `python3` in a clone of MinionsFactory at a tag, makes a cloud
Linux machine ready for a run: `bubblewrap`, `socat` and `procps` by `apt-get`; `uv` and `betterleaks` from their
release tarballs, each checked against a SHA-256 the script holds before it is unpacked, a mismatch installing nothing;
`openspec` by `npm` at its version; the folder `mf-tmp` under the home; `ship.toml` with `tags = false`, `log = true`
and `run_usd = 40` where none stands; `make install-skills` at the clone's tag; and a read-back that the OS sandbox applies. It refuses with exit 2,
running no command, where the OS is not Linux or the user is not root, and running no command but `git describe`, which
finds it, where the clone stands on no tag; a second run skips each step whose result stands, the skills where the
tag's export stands and both hosts link each of its skills. A test holds its versions and `betterleaks`'s URL and digest to `pyproject.toml`, the CI
workflow and `AGENTS.md`; `uv`'s digest is a person's, copied from the release's `.sha256` asset.**

- **Why:** an environment's setup script runs as root before the session and is cached. The gate asks every changed line
  covered, which a shell script escapes. The conductor stops where `TMPDIR` lies in a repository, so the README has the
  operator set `TMPDIR` to `mf-tmp` in the environment's variables, which are not set while the script runs.
- **Accepts:** a wrong `uv` digest, which fails the check closed · a machine that restricts user namespaces, or lacks
  `make`, fails its step and the report names it · the release commit, its tag and merge stay unsigned
  ([D17](#d17--the-release-verifies-folds-archives-tags-and-on-the-persons-yes-merges-and-pushes)).
- **Rejected:** a shell script · a session start hook written into a target repository, which puts MF's files in every
  target · trusting `/tmp` for a whole run · a digest a worker invents.

### D95 · The gate passes as root; CI's root job proves it

**`make gate` passes as root, as in a cloud Linux machine
([D85](#d85--a-cloud-environments-setup-script-is-a-script-of-this-repository)): a test that expects a refusal from a
file mode skips where `tests/conftest.py`'s helper finds the process is not refused a file of mode 0; the sandbox
stand-in of the test worker refuses the probe's write to its mark by a folder at the mark, not a mode; a test that makes
the host's listener under `/tmp` skips where `/tmp` is not writable; the gate's `zizmor` runs `--offline`; and CI's
`root` job runs the gate as root, on a root-owned copy of the checkout, with uv's Python under `/opt` and `TMPDIR`
outside `/tmp`, as the cloud VM holds its files. The probe check
([D51](#d51--a-worker-runs-in-an-os-sandbox-and-no-worker-pushes)) is unchanged: bubblewrap's `--ro-bind / /` refuses
the write for uid 0.**

- **Why:** a cloud environment runs as root, where a file mode refuses nothing, so tests built on a mode failed there
  and none of the code. A job in CI keeps a new such test from coming back unseen.
- **Accepts:** a mode test skips as root, its refusal proved by the user's runs · a CI job of about six minutes a push,
  in parallel.
- **Rejected:** a check on `geteuid() == 0` · a listener folder under `TMPDIR` · a non-root user in the cloud
  environment · a change to the probe check.

### D97 · CI tags a release that reaches main untagged

**CI's `tag` job runs on a push to `main` alone, after the `gate`, `root` and `macos` jobs pass, and runs
`scripts/release_tags.py`: for each release commit `main` holds, a first-parent merge's second parent that says
`chore(release): vX.Y.Z` and has the merge's tree, where `origin` lists no tag of that name, it pushes the annotated tag
and `refs/tags/<tag>` alone, never forced. The rule is `held` of `skills/mflib/releases.py`, which a run's start uses too.
A tag `origin` lists is never moved. The job holds `contents: write` on itself alone, and its token reaches the push
through git's environment config, never an argument or a file.**

- **Why:** a cloud machine pushes no tag, so a version it ships reached `main` untagged and the pin, which takes the
  newest tag `origin` lists, could not install it. The gate has passed on the merge, whose tree is the release commit's,
  so the tag stands on a tree CI has run.
- **Accepts:** a merge shaped like a release gets a tag, whoever made its branch; the merge needs write access and the
  tag moves nothing · a tag deleted from `origin` while its merge stays on `main` comes back with the next push, and a
  revert does not stop it, since the merge stays in the first-parent history: only a rewrite of `main`'s history or a
  change to the script does · the one write grant of the workflow, on one job that runs
  repository code after the gate, on `main`, never for a pull request · no CI run on the made tag, which a tag pushed with
  the workflow's token starts none of.
- **Rejected:** a personal access token · a dispatch · a scan of the pushed range alone · a grant on the workflow · the
  token in `.git/config` or a URL.
- **Amends:** [D86](#d86--one-line-of-mf-a-repository-at-a-time), whose *Why* pointed at a cloud machine's tags that never
  reach `origin`.

### D99 · A checker's checks are one table in its script

**A checker holds its checks as one ordered table in its own script — `ROWS` of `cut_check.py`, `CHECKS` of `cut_pre.py`,
`SECTIONS` of `evidence.py` — and derives its run, its order and its counts from the table. The prose that lists the ids
or the names, the cut skill and the living spec, keeps them, and a test holds each list equal to the table.**

- **Why:** a new cut row was edited in the script, the skill, the spec and the tests, and nothing held them equal, so a row
  could go missing from one unseen.
- **Accepts:** the ids stay in prose the cut agent reads, held by a test, not generated · the spec names a row once in a
  requirement of its own, which the test reads by its title.
- **Rejected:** the skill naming the table in place of the ids · generating the prose · one table for every checker:
  `plan_check.py` is one function a check, and the code kinds of `gate_integrity.py` are of another shape.
- **Amends:** D77, D79 and D89, each edited where it lives.

### D86 · One line of MF a repository at a time

**A repository's lines share one `origin` and one default branch, as [D101](#d101--any-number-of-lines-ship-into-one-main)
says: any number of lines, across machines, with a reserved number and a release that reads `origin`. The README states
it.**

- **Why:** change numbers and tags come from local state, and a run fetches `origin` at its start alone, so a second
  machine cuts the same number, and a cloud machine pushes no tag and CI tags its release
  ([D97](decisions.md#d97--ci-tags-a-release-that-reaches-main-untagged)).
- **Rejected:** one line at a time, which nothing enforced.
- **Amended by:** D101, which replaces the rule of one line with the rule of any number.

### D101 · Any number of lines ship into one main

**Any number of lines of MF ship into one `main`, across machines. A cut reserves its number on `origin` as a
create-only branch `mf/changes/<NNNN>`, pushed at the commit `origin`'s default branch names, and the push that ships
the change ends it. A release reads `origin` under the merge lock before `release.py pre` and again after `finish`'s gate,
before `merge`, and a moved `origin` sends the version back to integrate. A push of the default branch that `origin`
refuses recovers with no person when local `main` is past `origin` by this run's one release merge alone: the conductor
resets `main` to `origin`, drops the release's tag and goes back to integrate. `RACES` lost races in a row halt the
version, not the run.**

- **Why:** a local line and a cloud line took one number and one version, and the refused push halted the run all
  night. The person runs lines on a laptop and in the cloud at once.
- **Accepts:** a release pushed since a machine's last read leaves its number free to that machine until its next
  release read · a first cut of a repository no run kept reserves nothing · a person who can push a branch can squat a
  number, and `origin`'s write access is already the trust root · a reservation stays when its delete fails or a release is
  pushed by hand, and blocks that number alone · `reset --hard` in the primary is the conductor's, in the one case above.
- **Rejected:** one line at a time, which nothing enforced · a tag or a file on `main` for the reservation · a lock
  server · recovering any divergence · a person for every refusal.
- **Amends:** D86, D20, D47 and D100, each edited where it lives.

### D105 · The run log reaches origin

**Where `ship.toml` holds `log = true` under `[push]`, the conductor pushes the run log to the branch `mf/log` of `origin`
after each `finish`, `halt` and `done` event: one commit a push onto the tip it fetched, holding the whole file at
`runs/<stamp>.md`, pushed with `--force-with-lease` on that tip, three tries, one lock for the run. `betterleaks` scans
the commit before each push. A finding pushes nothing and writes `run · log — held · cause secret` to the local log; a
push refused three times writes `run · log — failed · <why>`. No push halts a run or a version. `conduct.py line` reads
the branch and `origin` and writes nothing to them.**

- **Why:** a halt in a cloud session showed nowhere a person could read, and "how is it going" had no answer from another
  machine.
- **Accepts:** a push is a network call in the thread that logs the event, bounded by its timeouts and three tries · a
  secret the scan's rules miss reaches `origin`, as a worker's commit may · a run pushes nothing unless its `ship.toml`
  says `log = true`.
- **Rejected:** a timer, which pushes nothing at the halt that ends a run · a push at every line · `--force` · a worktree
  on the branch · a halt on a failed push.
- **Amends:** D85, the `ship.toml` it writes, and D90, the log's reach, each edited where it lives.

### D106 · A run stops at its budget

**Where `ship.toml` holds `run_usd` under `[budget]`, a finite number over 0, the conductor sums the `total_cost_usd`
of the last `result` event of each Claude worker's log and starts no worker once the sum has reached `run_usd`. A worker
that runs finishes. The first refusal halts the run with the text `budget — spent $<n> of run_usd $<m>`, and each version
that needs a worker after it halts with the same text, cause `budget`. A run with no `run_usd` has no cap; a Codex log
adds no cost.**

- **Why:** no cap existed on a run's spend, and a version costs $14 to $20.
- **Accepts:** the sum passes the cap by the workers that were running · a run on Codex is uncapped.
- **Rejected:** a price table over tokens · a flag each station checks · killing a running worker.
- **Amends:** D90, the halt causes holding `budget`, edited where it lives.

### D107 · The line runs itself, one session a version

**A routine starts one cloud session a version. The session runs `conduct.py line --loop`, whose last line is
`loop: next <slug> <bump>`, `loop: done`, `loop: wait — <NNNN> stands` or `loop: stalled <NNNN>`, and whose exit is 0 for
`next` alone. On any other exit the session stops. Else it plans the row with `mf-plan decide=recommended`, waits on the
run and installs the release's tag. A reservation is stalled when the newest commit of `mf/log` that touched `runs/` is
older than 6 h; a log with no such commit is no clock and the loop waits. A stalled reservation writes
`loop · stalled — <NNNN>` to `loop.md` of `mf/log`, once. The README holds the prompt and how a person ends a stalled
reservation.**

- **Why:** sessions stay stateless, so one that dies loses nothing, and the next reads the line's state from `origin`. The
  branch of the loop is a script's exit, not a model's reading of a log.
- **Accepts:** an hourly session over a stalled reservation says so every hour until a person ends it · a push that fails
  prints `loop: not recorded` and changes neither the last line nor the exit · a session that dies before its first push
  leaves a reservation with no log, which the loop waits on.
- **Rejected:** dropping a stalled reservation unattended, which could hit a live session · a clock on the reservation,
  which a branch does not hold · a notifier · the loop halting on a failed push.
- **Amends:** D101, whose reservation a person now ends by hand when it stalls, and D97, whose tag the session installs.

### D87 · The conductor runs the gate

**The gate runs in the conductor, as a script: after the last phase and in `conduct.py close`, through `gate_run.py`
under the sandbox runner ([D51](#d51--a-worker-runs-in-an-os-sandbox-and-no-worker-pushes)), which reads a gate past its
limit as red. A worker runs `make check`, and the gate through `gate_run.py` only where the repository has no `check`
target.**

- **Why:** a worker that waits on a gate longer than the 5-minute cache writes its context again; a script's gate costs
  no tokens, is timed and logged, and runs again.
- **Rejected:** a gate in a worker's session.

### D88 · The line closes the halts it can

**A halt with a route the line can take alone is closed without a person. A converge halt a worker's exit or timeout caused,
with no `verdicts` line, is run again once from round 1 by the run, and a new run or `rejoin` reads it as a rerun. Converge
stamps each findings file's `head`, `round`, `files` and `commits` from its freeze, so no count a worker wrote halts it. `conduct.py converge` by hand
reads the version's models file, its arguments over it. The changelog rule drops a stacked base's entries the default branch
holds released, and halts on one it does not hold. `conduct.py wait --halt` ends, exit 1, at a version's `final` halt line, one
no rescue or supervisor answers.**

- **Why:** each cause was read from disk at `8ca85458` and answered by a rule, where a watcher on Opus had answered it by
  judgment. One command replaces the watching agent.
- **Accepts:** a rerun starts converge from round 1, which spends a round the halted run had begun, with no verdict lost · a
  hand converge's skip and models follow the file, so a stale file runs.
- **Rejected:** a retry of the halted round inside converge · a halt at the first missed scope · a flag for the models file ·
  a halt for every lacking changelog entry · a notification.
- **Fix note (D100):** the words of the halts it closes, such as `amend needed`, `cap reached`, `usage limit` and `verify: halt`, live in `skills/mflib/halts.py`; the conductor and converge build and read them through it.

### D89 · The conductor checks the cut

**After the cut commit the conductor runs `cut_check.py` through the sandbox runner ([D51](#d51--a-worker-runs-in-an-os-sandbox-and-no-worker-pushes)),
then each `Cut checks` command of the primary's `AGENTS.md`. A failure writes its lines to `cut.red`, resets the branch this
call cut to the default branch, and starts the cutter once more; a second failure resets the branch again and halts the cut.
A file a check leaves in the tree fails it. Each run ends after 1800 s, keeps 2000 lines, and writes the tree and the run
directory alone. A branch the run found already holding the change halts at the first failure, and nothing is reset. A
person's phase is refused at the cut.**

- **Why:** a row binds only as far as the cutter obeys its skill, and the faults the rows read cost a halt, a rescue and a new
  run once the build finds them.
- **Accepts:** a failed first cut is paid for twice · `V7` halts a first word that resolves only inside the build's
  environment, and leaves out a command the plain-command row refuses (`cd`, a loop, an assignment), which that row halts · `K7` reads a rename's new name as removed.
- **Rejected:** an amend by a second cutter · a third try · a reset of a rejoin's branch · a gate at the cut.
- **Amends:** D7, D60 and D77, each edited where it lives.

Fix note (2026-12-09, 0177-checks): the rows `cut_check.py` runs are the one ordered list `ROWS` of that script, a test holds the cut skill's and the spec's id lists to it, per [D99](#d99--a-checkers-checks-are-one-table-in-its-script).

### D90 · The run log carries a build's phase, the load, a halt's cause and each gate

**A build worker's spawn line names its phase right after the station word: `build · phase <n> · …`, `build · close · …`,
`build · repair · …`. Every spawn and finish line the conductor writes, the converge script's pair among them, ends
` · load <n>`, the 1-minute load to one decimal, and leaves the field out where it cannot be read. Every halt line ends
` · cause <word>`, a word of `CAUSES` in `skills/mflib/runlog.py`, classed by `cause_of` in `conduct.py` from the reason's start
before its other words, `budget` among them ([D106](#d106--a-run-stops-at-its-budget)); the closing summary line and the
person's stop line carry none. The run log reaches `origin` by
[D105](#d105--the-run-log-reaches-origin). The conductor logs
`check — gate · start` before each gate it runs, and converge logs each gate it runs, `pass` or `fail — red` with its seconds,
through `Host.logged`. The viewer shows a worker's phase, a running gate and a cause; review metrics books a build log's cost
under its phase as `phases` rows; `scripts/metrics/run.py` reads the lines unchanged.**

- **Why:** each measurement of a run read these facts by hand: the phase from a worker's first prompt, a cause from a halt's
  free text, the load from nowhere. The viewer showed nothing while a gate ran, and converge's gates left an exit in a command
  log.
- **Accepts:** a halt text with no row of `cause_of` is `other` until a row is added · a reused gate record reads as a short pass
  in converge's lines, as in the conductor's · `gate_running` is true at a conductor's start line alone, so a gate inside
  converge shows as the converge worker running · a log with no spawn line of its ordinal books under no phase.
- **Rejected:** a phase at the line's end · a new event name · a cause argument at each call site of `Run.halt` · a cause in
  the status log · `plan_check.py`'s `load_average`, which reads a failure as 0.0 · a start line from converge · a catalogue
  metric over causes or phases.
- **Fix note (D100):** the cause table reads the kinds' words from `skills/mflib/halts.py`: the rows of `cause_of` for `limit`, `amend`, `cap` and `plan-text` are built from them, and `CAUSES` keeps the cause words.

### D91 · mf-mutate is an operator tool that makes mutants by fixed operators

**`mf-mutate` is a skill with its own scripts, run by a person on any repository with git and a test command. Its operators are
pure text-in, mutants-out rules, and the same text gives the same list. It runs each mutant in a scratch copy of the target
against the tests named, tells `killed`, `survived`, `invalid`, `timeout` and `skipped` apart, and lists the survivors; it
writes each result only in its out folder, resumes from that folder, and reads its settings from `mutate.toml` through the
bounded shared read. No model works in it, and no station and no gate calls it.**

- **Why:** a suite that passes says little about the lines it does not pin; fixed operators list them for the same text the
  same way each time, at no model's cost, and a run of minutes to hours belongs to no gate.
- **Accepts:** a line stops at its first survivor, so a thinned run shows one survivor a line, and `--full` shows all · the
  operators that are off by default leave their mutants untried · a `timeout` that may hide a hole · a kill the run cannot
  catch leaves its copies in the temporary folder · the tool runs the target's tests outside the sandbox.
- **Rejected:** a rule in the gate or a `make` target · a station of the line · a model's mutants in this version · a
  judgement of equivalence.

### D51 · A worker runs in an OS sandbox, and no worker pushes

**Every worker runs in its host's OS sandbox: it writes to the repo and its worktrees alone, a cutter to its worktree,
the run directory and its brief alone ([D58](#d58--a-settled-brief-is-cut-by-a-conductor-station)) — a Codex cutter to
the brief's folder, which then holds the brief alone, and a brief or `.minions` that is a link starts no cutter — and its scripts
reach no unlisted domain. A plain command a run starts on a builder's code — the gate, a check script, a `Verify:` —
runs under `sandboxed()`: macOS Seatbelt or Linux bubblewrap, writes inside the version's trees alone, no credential read and no network, and
no OS sandbox ends it with exit 2. The converge script runs at the conductor's rights and runs each command of a builder's
code under the sandbox runner. A Claude worker whose sandbox cannot start does not run, and each run's probe proves a write out
refused, and on Codex one checker. `conduct.py` holds the push: its remote calls read no repo's config, and go only to the URLs a run kept in the home folder.
It pushes only a release a run took to its release, by a ledger there, save the opt-in, scanned push of the run log to `mf/log`. The threat is a confused or prompt-injected agent; a
hostile repo needs a container.**

- **Why:** measured, a script deleted a file in `~` under the allowlist and under auto mode, and the sandbox refused it. The
  conductor runs outside the sandbox, so what a worker wrote must steer none of its remote calls, and a repo's config outlasts
  the run that wrote it, so the URLs stand where no worker writes.
- **Offline base:** beside the kept URLs stands `<digest>.pushed`, the default-branch sha a run last saw on `origin`,
  written after every good read and default-branch push. It judges the default branch while `origin` cannot be read, where
  no worker writes. A base that cannot be read stops the command.
- **Kept files:** written and read through `skills/mflib/kept.py`. A kept file that cannot be read stops the command,
  exit 2, and a ledger entry that is no commit id authorizes nothing.
- **Accepts:** a Codex worker can read `~`, with its network off · a Codex worker writes each linked worktree's folder
  under the common directory, as a Claude worker does · a repo's `.claude/` settings, skills and `.mcp.json` reach no
  worker · a Claude worker starts no MCP server, the operator's own included ·
  a Codex worker loads no user config ([D67](#d67--a-codex-worker-starts-on-mfs-settings-logs-json-and-is-proved-by-a-checker))
  · a domain `Ship network:` lists · a release forged on a head before that head lands on `origin` · a plain command has
  no network, so one that needs a registry fails red · on Linux a denied secret reads as empty or missing, not as an
  error, with the network off loopback is private to the command, not refused, a signal to a process outside fails as
  no such process, and an untracked file named as Claude Code's Linux sandbox marks is unseen by the clean-tree checks,
  the command has a `/run` and a `/tmp` of its own, so a file the host holds there outside the trees is unseen while a
  host socket elsewhere on disk stays reachable, and a credential created at a denied path after a command starts is
  readable by it until it ends.
- **Rejected:** auto mode · a deny list for Codex · a container, until a repo is hostile · loopback per repo: on macOS it
  reaches every local service · a plain command run bare where no OS sandbox stands.

### D67 · A Codex worker starts on MF's settings, logs JSON and is proved by a checker

**A Codex worker starts with `--ignore-user-config` and `--json`: the operator's Codex config sets nothing, and its log reads
as a Claude log does — denials, usage limit, tokens, and dollars priced by `skills/mf-review-metrics/prices.toml`,
which holds the fitted Claude rows and no Codex row. A writable
root that is a link halts the next Codex spawn, and no Codex worker has `/tmp`. A run's Codex probe
writes a linked worktree's index and, past its scratch edit,
runs one conformance checker on a fixture, passing on a findings file to the contract and a log with a usage event.**

- **Why:** no station had run on Codex; a worker loaded the operator's MCP servers and plugins, and its plain log read as
  nothing.
- **Accepts:** a priced cost only for a model the table holds · the checker's verdict unjudged · a swap after the check, while
  Codex starts.
- **Rejected:** an MF-written Codex profile · judging the checker's verdict · list prices written by the cut.

### D70 · A worker starts lean

**A Claude worker starts with its station's tools alone — the cut `Agent` too, the probe `Bash` and `Read` —
with the operator's plugins, output style and auto-memory off and the dynamic prompt sections moved out, and reaches only the
worktrees of open versions and queued cuts. Every station asks for the 5-minute cache.
A tool its station lacks halts the version. The cut and the build read the decisions they cite and an index.**

- **Why:** a worker's first turn was ~28.6k tokens before any work, re-read every turn; build carried all 55 decisions for
  206 turns; a gate that outlasts the cache runs in the conductor ([D87](#d87--the-conductor-runs-the-gate)).
- **Accepts:** a station that needs a new tool halts until its row changes · a decision the build does not cite is read by
  its index line alone · a review past the cache's lapse re-writes the cut's context.
- **Rejected:** `Agent` for every station · `--setting-sources` without user settings · 1h for every station.

### D76 · A Codex usage limit falls back, and halts only what runs on Codex

**A usage limit at the run's probe is no refusal: the run logs `codex limited until <time>`, and only a version or cut with a
station on Codex halts, alone, with no rescue. A converge checker on Codex that is limited — a limit recorded, or the 5-hour or
weekly window at 90% or more by Codex's rollout file — runs on Claude on converge's model and effort until the reset, save a reset at
most 15 minutes away inside converge's time, which it waits for; its answer names `fallback: codex usage limit`. The reset
comes from the rollout the log's `thread_id` names, else the `try again at` text. Each Codex spawn records its share of the
5-hour and weekly windows, never dollars.**

- **Why:** one operator session at 99% of a Plus window stopped run 20261108-200117 whole, a Claude-only version included;
  a wait costs a version's thread; Codex here is plan quota.
- **Accepts:** the headroom read counts any Codex use, the operator's too · a spawn's recorded share, the rise between
  an `account-wide` read before and one after, counts the use the account made while it ran: a parallel version's, and
  the operator's · a limited shadow on Codex answers exit 1 and
  drives nothing · a Codex station still halts its version · a Codex fixer halts its version at a limit, with no
  fallback · a forged `thread_id` reads another rollout, misstating a reset
  or a share.
- **Not installed:** a Codex not on `PATH` is a third cause: a checker a plan gives Codex runs on Claude on converge's
  model and effort, the run says so once, and a station on Codex still halts at its probe.
- **A failure:** a Codex checker that exits non-zero twice before a completed turn runs on Claude too, its answer naming
  `fallback: codex failed`; a failed checker probe halts nothing and leaves on Claude the checkers of a version whose
  checkers alone are on Codex.
- **Rejected:** a wait until any reset · dollar prices for Codex · the checker call counts failures, and the conductor tells
  none from a limit — `conduct.py` falls back inside the run's checker call.

### D53 · A rescue amends the plan, never the code or a decision

**On a build check halt, a converge `amend needed` halt, a converge cap the run does not grant ([D56](#d56--the-cap-policy)) or an integrate halt,
`conduct.py` runs `mf-rescue` in the halted version's thread. It may fix a build halt or an `amend needed` halt with one `docs(<id>): amend the change directory` commit, carrying a `Rescue:` trailer and touching the
change's `tasks.md` and `design.md` alone, never `design.md`'s decisions table, save under
[D60](#d60--a-run-heals-its-own-halts)'s switch; the run then clears the halt and builds or converges on. Every other halt it
diagnoses in `.minions/changes/<id>/rescue.md`, and the version stays halted, the halt naming the file, save what its
supervisor answers under the switch ([D61](#d61--a-supervisor-answers-what-rescue-diagnoses));
a commit at any other converge or integrate halt keeps the halt, and such a halt answered on disk while its rescue runs — a commit,
a settled merge, a removed note, a grant — counts as the rescue's answer, whoever wrote it, save the person's amends, which
let the version go on, and stands for the run, no rejoin
taking the version back; a person's grant is refused while that rescue runs, and the person's own fix then, or a grant landing as it
ends, waits for a re-run. A halt is a sub-task or stage at a halted head, so a new head is a new halt. A version gets at
most `RESCUES = 3` a run, and none for a halt rescued before; `[rescue]` in the models file, else `[build]`, picks its model, and `skip = true` there runs
none. A converge `verify: halt` is the run's to diagnose, with no worker and no rescue counted, its proposal naming the
command the run takes back. The converge fixer edits no plan, save the `design.md` prose a `drift` card names outside its
`## Decisions`, `## Tests` and `## Dependencies` sections, a `Fix note` closing a decision's entry, which the run reads as no decision change,
and, in its fix commit under a `Plan-text:` trailer, the spec delta and a decision's body, saying what its fix does; never the
decisions table, a heading, `tasks.md` or `proposal.md`, nor for a security card of `critical` or `high`, which `converge.py`
halts `plan edit refused`. A card whose fix needs any other plan edit halts `amend needed`. A
timeout, a usage limit, a converge halt naming one, a failed worker, a `**HUMAN` phase and a stopped release get none: they need the person.**

- **Why:** most cut-side halts were an amend a fresh reader could write — a `Verify:` that could not pass, a file a task
  missed — and each waited hours for the person. The path check keeps the amend to the plan, and converge judges the
  amend and every claim it changes ([D63](#d63--an-answered-amend-gets-one-round-over-its-range)).
  The fixer corrects a design's prose: 0098 and 0100 each paid a round and a rescue for a drift line in it the fixer
  could not touch; 0146's R7 and R8 were a fixer's right code whose plan text lagged.
- **Accepts:** a wrong amend that passes the path check, which converge then reads · a fixer's plan-text wording that
  passes `converge.py`'s check, which the verify pass judges · what a rescue leaves uncommitted,
  which the path check never reads and the next build pass takes as its own · a rescue's spend, bounded per version · the
  person's own fix landing while a converge or integrate rescue runs, which the run cannot tell from the rescue's and holds
  for a re-run, save the person's amends alone, which go on ([D60](#d60--a-run-heals-its-own-halts)) · a rescue amend
  with no `Rescue:` trailer, which reads as the person's ([D60](#d60--a-run-heals-its-own-halts)).
- **Rejected:** reading the build worker's output for the halt — `mf-build` writes `.minions/changes/<id>/build.halt` · a prompt in
  `conduct.py` — the station is a skill · a rejoin request · one rescue a version · a station in `STATIONS` · a rescue
  that changes a decision with no switch · counting only what a rescue did in the tree as its answer — a grant it writes would take the
  version back.
- **Fix note (D98):** `skills/mflib/commits.py` holds the amend's subject, which `conduct.py`, `converge.py` and `gate_check.py` read through it, and the `Rescue:` and `Plan-text:` keys, which `conduct.py` and `converge.py` read through it.

### D60 · A run heals its own halts

**The rescue amends the plan at converge's `amend needed` halt, as at a build halt, and diagnoses one whose cards include a
security `critical` or `high`. Under a version's `decide = "recommended"`, at the top of its models file and read once with
the plan, a rescue at a build or `amend needed` halt takes the fix a card's **Fix** or the plan proposes as its decision: it
may edit `proposal.md` and `design.md`'s `## Decisions` too, its commit asked to carry `Decided-by: rescue`, a
trailer-less decided amend taken too, and the run logs it `decided`. It never edits the spec delta, code or a test, takes a
security `critical` or `high` card, approves a gate makefile, settles an integrate conflict, releases, merges, pushes or
answers a run-wide halt. A refused amend is reset off `HEAD`, logged `reset`, when every commit past the rescue's start
carries `Rescue:` and the tree was clean before and after it. The cut refuses a phase marked for a person, and the conductor still reads one of a
version cut before. The person's amends during a rescue let the version go on. At each poll the run takes back every halted version whose stage or `HEAD` changed on disk,
read the same at two polls, with no request. The run ends when nothing can move, its close naming each halted version's
need and each version a rescue decided for.**

- **Why:** a supervising chat answered every halt of 2026-11-05/06, about 70% of them the line's own gaps, and most of the
  rest a prose amend a fresh reader could write.
- **Accepts:** a decided amend that passes the path and trailer checks is a worker's decision: converge judges the amend and
  every claim it changes, and the close and `report` name it · a rescue amend with no `Rescue:` trailer reads as the person's, and goes on.
- **Rejected:** `[rescue] decide` · an `AGENTS.md` switch ([D56](#d56--the-cap-policy)) · a request the run writes itself ·
  a push notification.
- **Fix note (D98):** `skills/mflib/commits.py` holds the amend's subject and the `Decided-by` values `rescue` and `supervisor`; `conduct.py` reads `supervisor` through it, and no script reads `rescue`.

### D61 · A supervisor answers what rescue diagnoses

**Under a version's `decide = "recommended"`, when its rescue diagnoses a build, converge or
integrate semantic-conflict halt or is spent on it — the halt rescued before, or `RESCUES` reached — `conduct.py` runs
`mf-supervise` in the version's thread. It may amend anything under `openspec/changes/<id>/`, the spec delta included, and tick
a sub-task whose `Verify:` it ran green; it never edits code or a test, takes a security `critical` or `high` card, approves a
gate makefile, accepts a threat-model risk, answers an integrate red gate, releases, merges or pushes. The run takes one commit with the amend's subject, `Supervisor:` and `Decided-by: supervisor`
trailers and paths under the change directory alone, logs it `decided`, clears the halt and goes on in the thread; anything else
halts the version for the person. One try a halt, a sub-task or stage at a halted head, at most `SUPERVISES = 2` a
version a run; `[supervise]` picks its model,
`claude-opus-5-5` at `high` on Claude when it names none. The close and `report` name each.**

- **New work:** a sub-task an amend adds — the supervisor's, the rescue's or the person's — goes in a new unticked phase after
  the last, never under a ticked one: the build reads `## Progress` boxes alone.
- **An integrate note:** it stages its resolution in Markdown under `openspec/` and `docs/` alone and writes
  `integrate.settled`, leaving the merge and the note open; the run checks the index and the work tree, then runs
  `mf-integrate` `with settled=supervisor`, which commits the merge naming `the supervisor`. One try an open merge, across
  runs: the home queue's `supervised/<id>` records it.
- **The brief:** a passed cut records its brief's path in the home queue's `briefs/<id>`, and the supervisor's prompt names
  it, read as evidence.
- **The records:** a broken `briefs/<id>` or `supervised/<id>` reads as none, and a record is written staged.
- **Why:** a supervising chat answered most of 0087's halts and 0085's integrate flag, none with code, each a judgment the
  rescue may not make, and each a restart.
- **Accepts:** a decided amend that passes the check is a worker's decision, the spec delta included: converge reads it in a
  round, never by rule · its spend, bounded per version · a supervisor amend with no trailer, which reads as the person's and
  converge judges in an amend round, as every amend ([D60](#d60--a-run-heals-its-own-halts)) · its answer to a converge `verify: halt`, whose amend
  `gate_check.py` then takes as the plan, a `Verify:` a worker edited included · the re-plan at a cap a blocker sized
  `a design change` holds: one amend a version, given `replan=yes` and marked by `replan.mark` in the change's folder,
  which may edit `design.md`'s `## Decisions` and `proposal.md`, and gets one amend round, no grant; a second cap and a
  standing mark are the person's · the paths the amend and the settle take, as `0089·S2` and `0090·S1` weigh them: an
  amend, any path under `openspec/changes/<id>/`, the spec delta included; a settle, any Markdown under `openspec/` and
  `docs/`, the living specs and `docs/decisions.md` among them, which converge judges by the merge's remerge-diff.
- **Rejected:** a watcher running all night ([D47](#d47--mf-ship-takes-cut-versions-to-the-default-branch-unattended)) ·
  widening the rescue · a supervisor without the switch · the supervisor committing the merge, which stays integrate's.
- **Fix note (D98):** `skills/mflib/commits.py` holds the amend's subject and the `Supervisor:` and `Decided-by: supervisor` trailers; `conduct.py` reads each through it.

### D55 · One pinned MF release per machine

**`make install-skills` exports a release's `skills/` tree into `$XDG_DATA_HOME/minionsfactory/<tag>/`, with a `VERSION`,
and links every `mf-*` on `~/.claude/skills` and `~/.agents/skills` into it; bare, it takes the newest tag the kept `origin`
holds, from a scratch clone, and `TAG=<tag>` or `TAG=live` holds the links. Each conductor marks itself live in
`~/.mf-ship-origin/live/`, an install under a live run writes `pending`, and the links move only at the last live run's
end or at an install with none live, to the pending release or a newer tag `origin` holds. Every tree is kept. The pin's
files go through `skills/mflib/kept.py`: a pin file that cannot be read stops the `start` line, a name `install` cannot
write stops `install`, and a move names a broken file and moves nothing.**

- **Why:** links into the live checkout let every MF release change the skills another repo's workers read mid-run. A
  conductor already loaded would read new skills with old code, so no link moves at a run's start. A scratch clone shares
  no object with the primary, so nothing planted there reaches the export.
- **Accepts:** a station run by hand leaves no live mark, so the links can move under it · a `TAG=<tag>` install trusts
  the checkout · a tag only the local repo holds is skipped, and the `start` line names it · after a reboot or a killed
  run, a pending release waits for the next run's end or install · an unreadable mark reads as none, so a run takes it
  over and an install treats it as no live run.
- **Rejected:** a Python package or a plugin · `SKILLS_DIR`, which names one host · a waiter process · a move at a run's
  start · an `After release:` command · a pin per project.

### D56 · The cap policy

**At a converge cap, `conduct.py` reads the open blocking cards — conformance's `blocking`, adversarial's `critical`
and `high` — and their fix sizes; when each is `one line`, `a test` or `one line and a test`, the run spawns converge with
`grant=yes` itself, with no grant file and no rescue, and checks that round as a person's grant's. Any other cap — a
blocker sized `a design change`, no card read, a granted round's, automatic or a person's, in this run or an earlier
one, a second cap in the run, or `[converge] auto_grant = false` in the models file — writes the version a last halt
line, `re-plan: <ids>`, and its rescue names `/mf-plan … from=` as the way back; a person's grant still buys a round.**

- **Why:** a cap of small cards is a grant's job, and it waited a night for the person; a cap that recurs is the plan's,
  each grant fixing one edge of a design and finding the next.
- **Accepts:** a card sized small that is not, which costs one round: the size is the checker's word.
- **Rejected:** the rescue judging the cap · a grant file the run writes · a new stage for the re-plan · an `AGENTS.md`
  line for the setting · tracking a function across caps.

### D57 · One folder per change in `.minions/`

**Everything about one change lives in `changes/<change-id>/` of the run directory, `.factory/local/` where
`.factory/.gitignore` stands, else `.minions/`
([D94](#d94--the-run-state-lives-in-factorylocal-moved-once-by-the-conductor)): `conformance.md`, `adversarial.md`,
`status_log.md`, `diff.patch`, `bundle.md`, `debt-cards.md`, `models.toml`, the cutter's `cut.halt`, `cut.red` and `cut-notes.md`,
`integrate.{md,red,resolved,settled}`,
`build.{done,halt,closing,simplified,discarded.patch}`, `gate.red`, `plan-check.txt`, `build-notes.md`, `stacked-on`, `rescue.md`, `replan.mark`, `release.held`, `release.flag`, `release.pre`, `release.discarded.<n>.patch`, `gate-check/` and
`logs/<stamp>-<station>[-<n>].log`, each script finding it through `change_dir` of `skills/mflib/layout.py`;
`status_log.md` is written and parsed by `skills/mflib/statuslog.py`, found through `change_dir`, its every run read by
`statuslog.runs`, and the spent text and the `verdicts` line written and parsed there;
the marks a station leaves for the run are named, written and parsed by `skills/mflib/marks.py`, found through `change_dir`;
`models.toml` is written and parsed by `skills/mflib/modelsfile.py`, found through `models_file` of
`skills/mflib/layout.py`; `conformance.md` and `adversarial.md` are written and parsed by `skills/mflib/findings.py`, found through
`findings_file` of `skills/mflib/layout.py`. `grants/`,
`runs/`, `gate/`, `replay/`, `metrics/`, `awake/`, `cuts/` and `debt.md` stay generic, the run's probe logging to
`runs/<stamp>/`; `debt.md` is written and parsed by `skills/mflib/debtfile.py`, the run log `runs/<stamp>.md` by
`skills/mflib/runlog.py`, its events' moment and a halt's cause among them, the claim `runs/active` by
`skills/mflib/claim.py`, and the home folder's `repos` read by `kept.repos`. `conduct.py run` moves an old layout in at its start, under the claim, before any worker — a folder's
old `review.md` and `security.md` among it — and a file beside its new one or a link halts it; a hand-run station or
script on an old layout halts, naming `/mf-ship`, each reading the one old-layout table of `skills/mflib/layout.py`, and
`review_metrics.py` reads both.**

- **Why:** a person, or a viewer, reading one version opens one folder, not seven by kind and one per run.
- **Accepts:** a repo no run has moved halts its hand-run stations until a run moves it · a file the move does not name
  stays where it is.
- **Rejected:** keeping `<id>_` prefixes · reading both layouts in the stage machine · the probe's log in a change's
  folder.
- **Fix note (D102):** the marks an agent writes, `build.closing`, `build.halt`, `cut.halt`, `integrate.red`,
  `integrate.settled`, `release.held`, `release.flag` and `rescue.md`, are written by `conduct.py mark`, through the
  builders of `skills/mflib/marks.py`; `release.pre` is built by `release_pre_text`. The readers are unchanged.

### D94 · The run state lives in `.factory/local/`, moved once by the conductor

**The run directory is `.factory/local/` where `.factory/.gitignore` stands, else `.minions/`: `skills/mflib/layout.py`
picks it and every site reads it through the pick. `conduct.py run` moves a repository's folder once, in a step that runs
after the run holds its claim, under the queue's lock, and that skips and never halts, saying why in the start line. The
step makes one commit on the default branch, holding `.factory/.gitignore`, the allowlist line of `.betterleaks.toml`, a
card file for each card of the old debt file and the card `0000·U1` for the tracked files that still name `.minions`.
It scans the commit with the push's scan and records it in `~/.mf-ship-origin`, where the push's check of the default
branch passes it. It fast-forwards to the commit and moves the folder in one system call, and the run's start push
carries the commit. `conduct.py upgrade` runs the step by hand, and `conduct.py upgrade --dry-run` prints what it would
move and commit and writes nothing. A later version takes the step out, when no repository is left on `.minions`.**

- **Why:** one folder, `.factory/`, holds the line's files, with `local/` ignored inside it. The move touches every
  repository the line runs in, so the conductor runs it once for each, not a person by hand. A skipped step tries again
  at the next run, and the line goes on with `.minions` meanwhile.
- **Accepts:** a gate-less commit on the default branch, scanned and recorded · a skipped step tries again each run ·
  a halt's text names `.minions` until the patch of literals · isekai moved by hand.
- **Rejected:** a commit at the cut · a move inside `ship()` · a wider `_foreign_commit` rule · a halt when the step
  cannot run · a lock file of its own · a pick by which folder stands.

### D93 · The skills follow the Agent Skills standard

**Each folder under `skills/`, save `skills/mflib/`, is a skill by the Agent Skills open standard: a `SKILL.md` with `name`, `description`, `license: Apache-2.0` and `compatibility`, a body of at most 500 lines, and it may hold `scripts/`, `references/`, `assets/` and other files. `tests/test_skills.py` holds it; `skills-ref validate` is run once, at this release, never as a package. `mflib` is the suite's library and no skill.**

- **Why:** the hosts read the standard; one scan in the gate keeps each skill's file from drifting, and one description held a colon and a space no YAML parser loads.
- **Accepts:** a reader stricter than `skills-ref`: a quoted or folded value is refused · a body over the limit splits, by the author · no skill runs alone: the suite installs whole ([D55](#d55--one-pinned-mf-release-per-machine)).
- **Rejected:** `skills-ref` as a package or a gate step · a YAML package · `metadata.version` · `allowed-tools` · a license text in each skill folder.
