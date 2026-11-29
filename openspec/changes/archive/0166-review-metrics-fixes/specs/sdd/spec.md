## MODIFIED Requirements

### Requirement: Each release records its run

`metrics/catalogue.toml` SHALL declare the run metrics, each one script, `scripts/metrics/run.py <kind>`, which the release's
`metrics.py collect` runs: minutes from the run logs for the lead (the cut commit to the release's spawn), each stage — build,
converge, catch-up, integrate — the person's waits (a halt until a rejoin, a person's grant or a later run's start names the
version), and the time a dependent waits on its `after:` ids (each `wait` event of the version until its next event in
the same run, a version with none 0); converge's rounds outside catch-up and amend runs, the amend rounds, round 1's blockers and the grants; the halts by
station; the rescues fixed and diagnosed; build and
fix commits, split at the build's `.done` head along the first parent; cost and tokens, all turns, total and per station, and the
cost per changed line; per role — conformance and adversarial, each metric id named for its role — the confirmed and refuted
cards and the tokens per confirmed card; the escapes — cards whose
`repeat of` names an earlier change, save the cards the change pays; and the cards it carried to the debt and paid. A metric whose
data a run did not leave — no run log, a log a spawn overwrote, the release's own stage — SHALL exit non-zero, a gap, never a
zero. A Codex station's tokens SHALL be the sum over its log's `turn.completed` events of their input and output tokens, and
its dollars those tokens priced by `skills/mf-review-metrics/prices.toml` under the model its log's spawn line names; a model
with no row there, or no model named, SHALL make the cost metrics a gap naming it, and SHALL leave the token metrics read. A
converge worker's log, `<stamp>-converge-<role>-r<N>.log` — a checker's, the fixer's or a verify worker's — SHALL count in the cost
and tokens of the converge stage, never in its minutes, which the run log's `converge` spawn and finish hold, and a checker's log's
tokens in that role's. The cut's `diff-lines` and `diff-files` SHALL be the
collector's station values.

`scripts/metrics/run.py` SHALL read each format of a version through the home module that owns it. It SHALL take the run logs from `runlog.logs`, passing over a name that is no real date and time, read each through `statefile.lines` so that a link, a pipe, a folder or a missing file gives no event, and date each event through `runlog.timed`: between two events a step back of the clock of more than 12 hours is a day on, a step of 12 hours or less is none, the first event is a day on only when its clock is 12 hours or more earlier than the time in the log's stamp, and a line whose clock is no time of day is no event. Each difference of two marks' times the script sums into minutes — a spawn's to its finish in a stage, a wait's, and the time after a wait — SHALL read 0 where it is below zero, before it is summed, so that no stage's, wait's or after-wait's minutes is negative or prints as `-0.0`; the lead, a mark's time less a commit's, SHALL keep its reading. It SHALL read the status log through `layout.status_log` and `statuslog.runs`: a round is an event's, a run's mark is the module's whole, and a round-1 `verdicts` count is `statuslog.blocking`'s for a `conformance` or `adversarial` line and `eras.blocking`'s for the old `review`, `security` and colon forms. It SHALL read a findings file through `findings.cards`, a card being a titled line and its indented lines and a Verdict a word read with its case folded, and the refuted section through `findings.refuted`, else `eras.refuted`; a file with neither is a gap. It SHALL read the head of `build.done` through `marks.done_head`, count a debt card as `debtfile` does — a title `- **<digits>·<id> — ` — and read `prices.toml` through `prices.rows`, an unreadable table making the Codex cost metrics a gap `prices: <reason>` and a model with no usable row a gap naming the model.

`scripts/metrics/debt.py` SHALL read and count the debt file through `debtfile`, and exit `no <file>: <reason>` for a file the module refuses, a link to a regular file among them.

#### Scenario: A version with its run
- **WHEN** a version's run log, status log, findings and station logs are on disk at its release's collect
- **THEN** its data file holds the minutes per stage, the rounds, the cost per station and each checker's yield, under
  `conformance-confirmed` and `adversarial-confirmed`

#### Scenario: A dependent's wait
- **WHEN** a version's run log holds `wait — after 0001-x` at `09:08:30` and its build spawn at `09:09:00`
- **THEN** `after-wait-minutes` reads `0.5`
- **AND WHEN** a version's run log holds no `wait` event
- **THEN** `after-wait-minutes` reads `0`

#### Scenario: An amend round
- **WHEN** a version's status log holds a run marked `· amend`
- **THEN** `amend-rounds` counts it, and `converge-rounds` reads no round of it

#### Scenario: A version released by hand
- **WHEN** a version has no run log
- **THEN** every minute, cost and halt metric is a gap, and the commit and card metrics are read

#### Scenario: A converge on Codex
- **WHEN** a version's converge checker logs are Codex JSON logs whose spawn lines name a model the price table holds
- **THEN** `cost-usd-converge` holds their priced dollars and `tokens-converge` their summed tokens
- **AND WHEN** the price table holds no row for that model
- **THEN** `cost-usd-converge` is a gap naming the model, and `tokens-converge` is read

#### Scenario: A checker through the mailbox
- **WHEN** a version's logs hold `<stamp>-converge-conformance-r1.log`, a priced Codex log, no mailbox standing
- **THEN** `cost-usd-converge` and `tokens-converge` hold that log's dollars and tokens,
  `conformance-tokens-per-confirmed` counts its tokens, and `minutes-converge` is the run log's

#### Scenario: A clock that steps back over 12 hours
- **WHEN** a version's run log holds a build spawn at `23:59:00` and its finish at `00:01:00`
- **THEN** `build-minutes` reads `2`, the finish being a day on

#### Scenario: A clock that steps back
- **WHEN** a version's run log holds a build spawn at `10:00:00` and its finish at `09:00:00`
- **THEN** `build-minutes` reads `0`, the finish being on the spawn's day and the difference floored
- **AND WHEN** the finish is at `09:59:59`
- **THEN** `build-minutes` prints as `0.0`, never `-0.0`

#### Scenario: A name that is no date
- **WHEN** `20261399-250000.md` stands beside a version's run log
- **THEN** the metrics read the run log and none raises

#### Scenario: An old verdicts line
- **WHEN** a status log's round 1 holds `verdicts — review changes-requested · open_blocking 2 (R1, R2)` and a `security` line with `open_blocking 0`
- **THEN** `blockers-round-1` reads `2`

#### Scenario: A findings file whose section is spelled `## Refused`
- **WHEN** an adversarial file holds a `## Refused` section and no `## Refuted`
- **THEN** its refuted, confirmed and escape metrics are read, not gaps

#### Scenario: A price table that cannot be read
- **WHEN** `prices.toml` is a link, a pipe or no TOML and a Codex log is priced
- **THEN** the cost metrics are a gap `prices: <reason>`, the token metrics are read, and nothing blocks

#### Scenario: A debt line with no title
- **WHEN** the debt file holds `- **0023·a**` with no ` — `
- **THEN** `debt.py` and `debt-added` count no card

### Requirement: One module writes and parses the run log

`skills/mflib/runlog.py` SHALL be the one writer and parser of the run log, `.minions/runs/<stamp>.md`: its title, its event line and the one pattern that reads it, the event list, the order of logs, the list of every log and the newest log, the verify, the stop line, the reads of the release's death, of the rescue and of `report`, the tail `wait` follows, the moment of an event and the cause of a halt. `conduct.py` SHALL write and read the run log through it, and SHALL keep `EVENT` and `last_log` bound to the module's. The viewer SHALL read the newest log, an event and its moment through the module and take neither `EVENT` nor `last_log` from the loaded conductor. The module SHALL name no state path: its callers find the folder through `skills/mflib/layout.py`.

A run log SHALL be a file of `.minions/runs/` whose name is a stamp, `<YYYYMMDD-HHMMSS>.md`, a real date and time, with a `-<n>` suffix or none; the list of logs, the newest log, the release's death read and `report` SHALL pass over any other `*.md`, a name that is no real date among them, and the list SHALL be oldest first. An event line SHALL be `<HH:MM:SS> · <who> · <event> — <detail>`, the detail on one line, and the event list SHALL hold `sync` and `codex` beside the others, so `conduct.py log --verify` passes a run that wrote one. The verify SHALL pass an open spawn only when the log's last line is `run · halt — stopped by the person`, and a finish with no spawn SHALL pass.

An event's moment SHALL be dated from the log's stamp: between two events a step back of the clock of more than 12 hours is a day on, and a step of 12 hours or less, exactly 12 hours among them, is none; the first event is a day on only when its clock is 12 hours or more earlier than the time in the stamp. A line whose clock is no time of day, an hour of 24 or more or a minute or a second of 60 or more, SHALL have no moment, while the event reads of the conductor keep reading it as an event. A halt's cause SHALL be read as the word of lower-case letters and hyphens after ` · cause ` at the end of its detail.

The log's create, its appends and the stop line SHALL open the log under the runs folder's descriptor, follow no link, take a regular file alone and not block. Each line SHALL be one `O_APPEND` write, the appends of one conductor SHALL be held by a lock in the process, and the stop line SHALL have one writer, the module's append. Every conductor read of a log SHALL follow no link, not block, take a regular file alone and replace a byte that is not UTF-8.

#### Scenario: A run that wrote a sync line
- **WHEN** a run log holds `run · sync — <note>` or `run · codex — not on PATH: …` and ends on `done`
- **THEN** `conduct.py log --verify` exits 0

#### Scenario: An open spawn under a version's own halt
- **WHEN** a log ends on a version's `halt` line with a worker's spawn still open
- **THEN** `conduct.py log --verify` exits 1 naming the spawn
- **AND WHEN** the last line is `run · halt — stopped by the person`
- **THEN** it exits 0

#### Scenario: A link at the log
- **WHEN** a worker plants a link at `<stamp>.md` and the run appends an event or a person stops the run
- **THEN** the write fails naming the link, and the link's target is unchanged

#### Scenario: A pipe at the log
- **WHEN** a pipe stands at `<stamp>.md`
- **THEN** each reader and each writer of the conductor ends at once without reading or writing it

#### Scenario: A bad byte in the log
- **WHEN** a run log holds a byte that is not UTF-8
- **THEN** `report`, the verify and the release's death read it with the byte replaced, and none raises

#### Scenario: A file that is no stamp
- **WHEN** `.minions/runs/notes.md` stands beside the run's logs
- **THEN** the newest log, the stop line and `report`'s closing line are the newest stamp's

#### Scenario: A name that is no real date
- **WHEN** `20261399-250000.md` stands beside `20261102-100000.md` and `20261102-100000-10.md` stands beside `20261102-100000-2.md`
- **THEN** the first is passed over and the second pair's newest is the suffix `-10`

#### Scenario: An event's day
- **WHEN** a log stamped `20261103-235900` holds an event at `00:00:01`, then one at `00:00:00`, then one at `13:00:00` and then one at `00:30:00`, and another log stamped `20261103-130000` holds `10:00:00` first
- **THEN** the first event of the first log is on the next day, its second and third are on that day too, and its fourth is a day on again
- **AND** the first event of the second log is on the stamp's day

#### Scenario: A short step back
- **WHEN** a log holds `10:00:00` and then `09:00:00`, or `12:00:00` and then `00:00:00`
- **THEN** the second event is on the first's day
- **AND WHEN** a log holds `23:50:00` and then `00:10:00`
- **THEN** the second event is a day on

#### Scenario: Every log, oldest first
- **WHEN** `.minions/runs/` holds `20261105-100000.md`, `20261105-090000-2.md`, `20261104-235959-3.md`, `20261105-090000.md` and `notes.md`
- **THEN** the list is `20261104-235959-3`, `20261105-090000`, `20261105-090000-2`, `20261105-100000`

#### Scenario: A clock that is no time
- **WHEN** a log holds `25:00:00 · x · spawn — build` beside good events
- **THEN** the event has no moment and the others do, the conductor's event reads still hold it as an event, and the viewer raises nothing

### Requirement: The review-metrics station reads each state file through its module

`skills/mf-review-metrics/scripts/review_metrics.py` SHALL read the record of repositories through `kept.repos`, a findings file through `findings.read`, `findings.front`, `findings.cards` and `findings.refuted`, a status log through `statuslog.read`, `statuslog.dated` and `statuslog.verdicts`, and the run logs through `runlog.logs`, `runlog.events` and `runlog.timed`. The forms of an old run SHALL be read through `skills/mflib/eras.py`: the old `verdicts` forms, the old `severity` bullets, the bracket category, the old names of a change's files and the `## Refused` heading. Each frontmatter value the script reads SHALL pass through `findings.unquoted`, and the script's own cleaning of control characters SHALL stand.

A **finding** SHALL be a card of `findings.cards` that carries a `Priority` field; its grade, verdict and status are the card's fields, its category one of the six category names read from the priority value with its backticks taken out, or the bracket form through `eras` read from the same value, else none. The text outside the counted cards SHALL be the lines in no counted card, and the `inconclusive` count SHALL read it.

A findings file or a status log the module refuses, a link, a folder or an unreadable file, SHALL be a gap, as a missing one is. A run log the module refuses, and a run log whose name is no stamp, SHALL be passed by. A record of repositories the module refuses SHALL give one line on standard error saying it could not be read and why; the script SHALL go on with the repositories its config and its flags name, and its exit SHALL be unchanged.

A mark of a run log SHALL be dated by `runlog.timed`: a step back of the clock of more than twelve hours from the mark before is a day on, as in the status log, and a step of twelve hours or less is none, so that the marks, sorted by time, book a message to the latest mark not after it. A run's seconds and each round's window SHALL be read from the status log's clocks and days: a day on is a clock that steps back by more than twelve hours from the event before. A run's seconds SHALL be the days and clock of its newest event less the clock of its oldest, and where that is below zero by more than an hour the run crossed a midnight the day rule could not see and a day SHALL be added, while below zero by an hour or less, a clock set back its ends are out of order and it SHALL read 0; a round's window SHALL keep its reading. The config file, the resolution log, the worker-log names and the `packet` and `workers` header fields SHALL stay the script's.

#### Scenario: A record the module refuses
- **WHEN** the record of repositories is a link, holds a line with a NUL byte or a byte that is not UTF-8, or is over its bound
- **THEN** the script writes one line to standard error and reads the repositories its config and flags name
- **AND** its exit is unchanged

#### Scenario: A finding needs a priority
- **WHEN** a findings file holds a titled card with a `Priority` field, one with none, and a quoted `model:` in its frontmatter
- **THEN** the first is a finding and the second is none, and the model is read without its quotes

#### Scenario: A category in backticks
- **WHEN** a card's `Priority` value is `` `nit · review · maintainability` — why ``
- **THEN** its category is `maintainability`
- **AND WHEN** the value is ``low · security (a1) · `maintainability` ``
- **THEN** its category is `maintainability`

#### Scenario: A file the module refuses
- **WHEN** a change's findings file or status log is a folder
- **THEN** the change's record holds the gaps a missing file gives, and the script raises nothing

#### Scenario: A run log that is no stamp
- **WHEN** `.minions/runs/notes.md` holds a spawn line for a change beside the stamped logs
- **THEN** its line is not counted

#### Scenario: A clock that steps back in the run log
- **WHEN** a stamped run log holds a mark at `20:00:00` and the next at `02:00:00`
- **THEN** the second mark is a day on

#### Scenario: A clock that steps back by an hour in the run log
- **WHEN** a stamped run log holds a mark at `10:00:00` and the next at `09:00:00`, and a message lies between the two on the clock
- **THEN** the second mark is on the first's day, and the message is booked to the latest mark not after it by time

#### Scenario: A clock that steps back in the status log
- **WHEN** a run holds a freeze at `17:20:07` written above a fan-out at `17:20:17`
- **THEN** no day is added and the run's seconds are `0`, its ends being out of order

#### Scenario: A run whose last event is the next morning
- **WHEN** a run's oldest event is at `19:11:43` and its newest, written above it, at `08:10:24`
- **THEN** the run's seconds are `46721`
- **AND WHEN** the newest event is ten seconds before the oldest
- **THEN** the run's seconds are `0`
