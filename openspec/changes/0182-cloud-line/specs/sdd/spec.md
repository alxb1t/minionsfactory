## ADDED Requirements

### Requirement: A run's log reaches origin when the machine opts in

Where `ship.toml` holds `log = true` under `[push]`, `conduct.py` SHALL push the run log to the branch `mf/log` of `origin` after each `finish`, `halt` and `done` event it writes: one commit a push, onto the tip it fetched, holding the whole file at `runs/<stamp>.md`, pushed with `--force-with-lease` on that tip, an absent branch taking an empty lease and no parent. A refused push SHALL read the tip again and try again, three tries in all. `betterleaks` SHALL scan the commit's added lines before each push; a finding SHALL push nothing and write the event `log` of `run` to the local run log with the detail `held · cause secret`, and any other stop of the scan the detail `held · cause scan`. Three refused pushes SHALL write the event `log` with the detail `failed · <why>`. No push, held or failed, SHALL halt the run or a version. A run on a machine whose `ship.toml` holds no `log`, or `log = false`, SHALL push nothing to `mf/log`.

#### Scenario: A station ends
- **WHEN** a worker's `finish` line is written on a machine whose `ship.toml` holds `log = true`
- **THEN** `mf/log` on origin holds a commit whose `runs/<stamp>.md` ends with that line

#### Scenario: Another line moved the branch
- **WHEN** origin's `mf/log` moves between the conductor's read of its tip and its push
- **THEN** the push is refused, the conductor reads the tip again and pushes onto it, and the file reaches origin

#### Scenario: A secret in the log
- **WHEN** the scan finds a secret in the lines a push would add
- **THEN** nothing is pushed, the local log holds the `log` event `held · cause secret`, and the run goes on

#### Scenario: Origin refuses three times
- **WHEN** each of three pushes is refused
- **THEN** the local log holds the `log` event `failed · <why>` and the run goes on

#### Scenario: No opt-in
- **WHEN** `ship.toml` holds no `log` key
- **THEN** a run pushes nothing to `mf/log`

### Requirement: A run stops at its budget

Where `ship.toml` holds `run_usd` under `[budget]`, a finite number over 0, `conduct.py` SHALL sum the `total_cost_usd` of the last `result` event of each worker's log, a Codex log adding none, and SHALL start no worker once the sum has reached `run_usd`: the worker it would start SHALL not be spawned, no `spawn` line SHALL be written for it, a worker already running SHALL finish, and at its first refusal the run SHALL log a halt ending ` · cause budget` that names the sum and the cap; the closing line SHALL carry no cause, as before, and a halt of another cause that came earlier SHALL stay what it was. A `run_usd` that is no finite number over 0, or a boolean, SHALL stop the command that reads it with exit 2, printing `<path>: <reason>`. A run with no `run_usd` SHALL have no cap.

#### Scenario: The cap is reached
- **WHEN** the workers of a run have cost the cap and the run would start another
- **THEN** it starts none, the running ones finish, and the run logs a halt ending ` · cause budget`

#### Scenario: A version past the cap
- **WHEN** a version needs a worker after the cap is reached
- **THEN** the version halts with the budget text, and no later station of it starts

#### Scenario: No cap
- **WHEN** `ship.toml` holds no `run_usd`
- **THEN** a run spends without a cap, as before

#### Scenario: A bad value
- **WHEN** `run_usd` is `0`, `-1`, `true` or `"40"`
- **THEN** `conduct.py run` exits 2 naming the file and starts no worker

### Requirement: The line reads its own state from origin

`conduct.py line` SHALL read `origin` and print, in order: `reservations:` and the numbers `refs/heads/mf/changes/*` lists, or `none`; `log:` the stamp of the newest run on the fetched `mf/log` and that run's last 20 lines; `final:` the run's last line when it is the run's closing `done` or `halt`, else `none — the run is live`; and `next:` the line `roadmap.py next` prints for origin's default branch. It SHALL write nothing to origin. With no `mf/log` it SHALL print `log: none` and no lines. Where the home folder keeps no `origin` for the repository, it SHALL keep `origin`'s URLs first, as a run's start does, and then read. With no `origin`, a kept `origin` the repository's URLs differ from, URLs it cannot keep, or an `origin` it cannot read, it SHALL exit 2, printing `line: cannot run — <why>`.

#### Scenario: A run in progress
- **WHEN** origin lists `mf/changes/0182` and `mf/log` holds a run whose last line is a `finish`
- **THEN** `line` prints `reservations: 0182`, the run's last 20 lines, `final: none — the run is live` and the next roadmap row

#### Scenario: A run that halted
- **WHEN** the newest run's last line is its closing `halt`
- **THEN** `final:` prints that line

#### Scenario: No log yet
- **WHEN** origin has no `mf/log`
- **THEN** `line` prints `log: none`

### Requirement: A session takes one version of the line

`conduct.py line --loop` SHALL print `loop: …` as its last line and exit 0 only for `loop: next <slug> <bump>`. With no reservation standing it SHALL print `loop: next <slug> <bump>` for the row `roadmap.py next` names, or `loop: done` when none is left. With a reservation standing and a commit of `mf/log` that touched `runs/` newer than 6 h, or no `mf/log`, or none that touched `runs/`, it SHALL print `loop: wait — <NNNN> stands`. With one older than 6 h it SHALL print `loop: stalled <NNNN>` for each reservation, push the line `loop · stalled — <NNNN>` to `loop.md` of `mf/log` when the tip it reads does not already hold it, read again after each refusal, and exit 1 whether or not the push lands, printing `loop: not recorded — <why>` before the last line when it does not. An `origin` it cannot read SHALL stop it with exit 2. The README SHALL hold the session prompt that runs it, ends the session on any exit but 0, and otherwise plans the row under `decide=recommended` and waits on the run.

#### Scenario: Nothing stands
- **WHEN** origin lists no reservation and the roadmap has a row left
- **THEN** the last line is `loop: next <slug> <bump>` and the exit is 0

#### Scenario: A live reservation
- **WHEN** a reservation stands and a run's file on `mf/log` changed an hour ago
- **THEN** the last line is `loop: wait — <NNNN> stands` and the exit is 1

#### Scenario: A stalled reservation
- **WHEN** a reservation stands and no commit of `mf/log` touched `runs/` for 6 h
- **THEN** the last line is `loop: stalled <NNNN>`, `loop.md` holds `loop · stalled — <NNNN>`, and the exit is 1
- **AND WHEN** the loop runs again
- **THEN** it writes no second line

#### Scenario: The roadmap is done
- **WHEN** no reservation stands and `roadmap.py next` prints `done`
- **THEN** the last line is `loop: done` and the exit is 1

## MODIFIED Requirements

### Requirement: A cloud environment's setup script makes a Linux machine ready

`scripts/cloud_setup.py`, run as root by `python3` on Linux, SHALL: install `bubblewrap`, `socat` and `procps` by `apt-get` where `dpkg` does not hold them; install `uv` and `betterleaks` at the versions the repository names, each download checked against the SHA-256 the script holds, a mismatch installing nothing; install `openspec` at its version by `npm`; make the folder `mf-tmp` under the home folder; write `ship.toml` with `tags = false` and `log = true` under `[push]` and `run_usd = 40` under `[budget]` where no file stands; run `make install-skills` at the tag the clone stands on; read back that the OS sandbox applies; and print one report. It SHALL refuse, with exit 2, where the OS is not Linux, the user is not root or the clone stands on no tag. It SHALL run every command through one function, and a second run SHALL skip each step whose result stands.

#### Scenario: A first run as root on Linux
- **WHEN** the script runs as root on Linux in a clone at a tag, with no tool installed
- **THEN** it installs each package and tool, makes `mf-tmp`, writes `ship.toml`, runs the install at the tag and prints one report ending `cloud_setup: ready`

#### Scenario: Another user, or another OS
- **WHEN** the script runs as a user that is not root, or on macOS
- **THEN** it runs no command, and exits 2 naming the reason

#### Scenario: A download whose digest differs
- **WHEN** a download's SHA-256 differs from the one the script holds
- **THEN** nothing is installed from it and the script exits 1 naming the tool

#### Scenario: A second run
- **WHEN** the script runs again on the machine it made ready
- **THEN** it runs no install, and its report says each step stands

#### Scenario: A `ship.toml` that stands
- **WHEN** `ship.toml` already exists
- **THEN** the script leaves it as it is

#### Scenario: The `ship.toml` it writes
- **WHEN** no `ship.toml` stands
- **THEN** the file holds `tags = false` and `log = true` under `[push]` and `run_usd = 40` under `[budget]`

#### Scenario: The sandbox does not apply
- **WHEN** the read-back finds that the OS sandbox does not apply
- **THEN** the report names it and the script exits 1

### Requirement: The run log's lines carry a build's phase, the load and a halt's cause

`conduct.py` SHALL write a build worker's spawn line with its phase right after the station word — `spawn — build · phase <n> · model …`, `spawn — build · close · model …` and `spawn — build · repair · model …` — for the build station's three kinds of worker, and the spawn line of no other station SHALL carry a phase. Every spawn and finish line the conductor writes, the converge script's pair among them, SHALL end ` · load <n>`, the 1-minute load to one decimal, and SHALL leave the field out where the load cannot be read.

Every halt line of a version or of the run, the `final` halt and the line of a conductor crash among them, SHALL end ` · cause <word>`, `<word>` one of `plan-text`, `gate-red`, `check-red`, `worker`, `limit`, `probe`, `merge`, `cut`, `amend`, `cap`, `human`, `release`, `run` and `budget`, or `other` for a halt that fits none. The run's closing summary line and the person's stop line SHALL carry no cause. A halt SHALL be classed by the start of its reason before its other words, so text a worker wrote after `check fail` is never read as a cause; a reason that starts `budget —` SHALL be `budget`. A converge halt, whether written as a stage text or as `converge check fail — the status log halts: <text>`, SHALL be classed by the words of its text: `cap reached` by `cap`, `amend needed` by `amend`, a worker's exit or timeout by `worker`, `verify: halt` by `plan-text`, a red gate by `gate-red` and a usage limit by `limit`, and any other by `other`; a rescue's diagnosis, a missing worktree and a `waiting` stage SHALL be `other`. The words of `cap reached`, `amend needed`, `verify: halt`, `usage limit` and `re-plan` that classing reads SHALL be the home's, `skills/mflib/halts.py`.

#### Scenario: A phase, the close and the repair
- **WHEN** the conductor spawns a build worker for phase 3, for the close, and for the repair of a red gate
- **THEN** the spawn lines read `build · phase 3 · model …`, `build · close · model …` and `build · repair · model …`
- **AND** a release's spawn line holds no phase

#### Scenario: The load on a spawn and a finish
- **WHEN** a worker runs and the converge script runs
- **THEN** each spawn and finish line of both ends ` · load <n>`, one decimal
- **AND WHEN** the machine gives no load
- **THEN** the lines end as they did before

#### Scenario: A halt of each cause
- **WHEN** a version halts on a worker's exit, a red gate, a failed check, a usage limit, a plan text, a merge, a release, a human phase, a cap, an amend, a cut and a spent budget, and the probe and a crash halt the run
- **THEN** each halt line ends ` · cause <word>` of its row in the list
- **AND** a halt that fits none ends ` · cause other`

#### Scenario: A worker's text after a failed check
- **WHEN** a build check fails and its reason quotes a worker's text holding `usage limit`
- **THEN** the halt line ends ` · cause check-red`

#### Scenario: An integrate red gate and a probe's limit
- **WHEN** a version stops at `integrating — red gate`, and a probe halts on `codex limited until`
- **THEN** the first ends ` · cause gate-red` and the second ` · cause limit`

#### Scenario: The final halt, the closing line and the stop line
- **WHEN** a version ends on its first halt, the run closes, and a person stops a run
- **THEN** the `final — needs <action> · <reason>` line ends with the cause of that reason
- **AND** the closing `run · halt — halted … · released …` line and the `halt — stopped by the person` line carry no cause

### Requirement: A ship.toml that cannot be read stops the command

The read of the operator's `ship.toml` SHALL be `skills/mflib/kept.py`'s, as *The kept files are read and written through one module* says: through no link, without blocking, of a regular file, at most 65,536 bytes, decoded strictly. A link, dangling or not, a FIFO, a folder, any other name that is no regular file, a file over its bound, a bad byte, a TOML error and a file nested deeper than the parser's limit SHALL stop the command that reads it — `conduct.py run`, `cut`, `status` or `report` — with exit 2, printing `<path>: <reason>` and no traceback. A file that is absent or empty SHALL be no cap, no run budget and no log push, with tags pushed. Each read SHALL read the file again.

#### Scenario: A link at ship.toml
- **WHEN** `ship.toml` is a link to a valid file and `conduct.py run` starts
- **THEN** it exits 2 naming the file, and starts no worker

#### Scenario: A FIFO at ship.toml
- **WHEN** `ship.toml` is a FIFO with no writer and `conduct.py status` runs
- **THEN** it exits 2 naming the file, and does not wait

#### Scenario: A nested file
- **WHEN** `ship.toml` holds arrays nested past the parser's limit and `conduct.py report` runs
- **THEN** it exits 2 naming the file, and prints no traceback

#### Scenario: No file
- **WHEN** no `ship.toml` stands
- **THEN** a run has no cap, no budget and no log push, and pushes tags
