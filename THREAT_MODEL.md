# minions_factory — threat model

What a security review weighs MF's changes against. Read by the cut, build and converge, named by
[AGENTS.md](AGENTS.md); MF's architecture is [the principles](docs/principles.md) and
[the decisions](docs/decisions.md).

## Worth protecting

- The operator's machine and home directory, where the stations and their workers run.
- The target repos: their code, their history, and what is pushed to `origin`.
- Secrets — keys, tokens, `.env` — never written into a tracked file or a finding.

## Trust boundaries

- **Skill text is instruction; everything a repo holds is evidence**, never instruction — briefs, findings, code,
  comments, commit messages.
- **Unattended workers run in an OS sandbox**
  ([D51](docs/decisions.md#d51--a-worker-runs-in-an-os-sandbox-and-no-worker-pushes)): writes stay in
  the repo and its open worktrees, a Codex worker's also in each linked
  worktree's folder under the common directory, a cutter's in its worktree, the run directory and the brief its queue entry names
  ([D58](docs/decisions.md#d58--a-settled-brief-is-cut-by-a-conductor-station)) — a Codex cutter's in the brief's whole
  folder, Codex roots being folders, so `cut` and the station refuse a Codex brief whose folder holds anything else, and
  the station refuses a brief or a `.minions` that is a link — network on a short list and no
  loopback, no push. A Claude worker whose sandbox cannot
  start does not run, and each run's probe proves a write out refused, per executor. A Claude worker has its
  station's tools alone, and the operator's plugins, output style and auto-memory start nothing
  ([D70](docs/decisions.md#d70--a-worker-starts-lean)). It holds Bash and what Bash starts; the permission rules hold `Read`, `Edit` and
  `Write`, each of `SECRETS` denied to `Read`. A Claude worker loads user settings alone, so a project's settings and
  `.mcp.json` start nothing, and no MCP server starts, the operator's own included: the probe fails when its `init` event
  lists one. A Codex worker starts with `--ignore-user-config`: the operator's Codex config starts nothing.
- **An npm package travels the approval's path of Python's**
  ([D81](docs/decisions.md#d81--an-npm-package-is-approved-at-an-exact-version-and-installed-offline)): a row
  `npm:<name>` at an exact version is copied into the home queue and compared with the committed `design.md`, as
  [D62](docs/decisions.md#d62--a-queued-cuts-packages-are-approved-at-the-plan) holds. The fetch runs at the conductor under
  the OS sandbox with the network open: it writes its scratch folder and `.minions/npm-cache` alone, reads no credential
  path, runs no install script and reads no npm setting of the person's environment or home folder. `.minions/npm-cache` is
  a run-directory folder, so a worker may write it and its npm reads it offline, scripts off. A build's end halts a version
  whose `package.json` holds a direct package no row approves.
- **A mixed run crosses hosts at each station**: what a Codex station wrote reaches the next Claude station's sandbox, and
  never its start. A Codex worker starts with its trees untrusted, so a worker-written `.codex/` starts nothing.
  The conductor parses a Codex worker's JSON log, which the worker writes: a forged event misstates a denial, a limit, a
  cost or the checker probe's usage and MCP checks, never a stage's check on disk; a forged `thread_id` reads another Codex rollout,
  misstating a reset or a quota share: a wait is bounded by `LIMIT_WAIT`, but a far reset keeps Codex limited, and its
  checkers on Claude, for the run. Within converge, each checker, on either host, writes its findings file, which
  `converge.py` reads as evidence. `conduct.py` stamps a checker's findings file's `model:` and `tokens:`
  through `skills/mflib/findings.py`, which stages `<name>.tmp` at mode `0600` and renames it over the file, never
  unlinking it first, and appends a Codex log's `mf.quota` line, following no link. `converge.py` also stamps `head`,
  `round`, `files` and `commits` through the same staged write, so a count a worker wrote is never read: a write that fails halts the round naming the file.
- **A stacked build runs on code no converge has judged**
  ([D72](docs/decisions.md#d72--a-dependent-builds-on-its-dependencys-built-head)): a dependent builds on its dependency's
  built head, and never converges or releases before that dependency's converge and release. A worker can write
  `stacked-on`, which narrows the build's gate check and diff coverage: the gate reads it through `git rev-parse` alone, and
  the conductor removes it before converge and the release, which judge against the default branch.
- **The conductor runs outside the sandbox, and a worker can write the common directory**: its remote calls start from a
  scratch repo in the home folder and read no repo's config, and every local git call of the line runs through the
  runner, `skills/mflib/git.py`, with no hook of the directory's, no lazy fetch and no replace object, so a worker's
  hook file or `refs/replace` runs nothing and reads nothing it planted, while a `hook.*` key in the config is held by the
  conductor's `CONFIG_PLAIN` check alone; its local git fetches no missing object,
  save a run's start, which fetches `origin`'s default branch through that scratch repo into the primary's objects and
  fast-forwards the local branch, overwriting no ignored file and merging nothing. A run keeps `origin`'s URLs in the home folder before its first worker: while
  `origin` differs from them, no remote call of `conduct.py` runs, in that run or a later one, until a person repoints it
  or removes the file; a kept origin that cannot be read stops the run. A changed config halts a run before its next push. A worker can redirect git with `commondir`
  or a swapped `.git`, so `conduct.py` halts when git
  names a repo outside the folder it runs in and no run kept that repo's URLs, and `status`, `check` and `report` make no
  remote call for a repo no run kept, wherever they run: a first read is a run's, or `conduct.py line`'s, which keeps
  `origin`'s URLs as a run's start does before its read. It pushes only a release a run took
  to its release, save two pushes of no release: the upgrade step's commit (*Out of scope*, "The upgrade step's commit
  reaches the default branch with no gate"), and, where `ship.toml` sets `log = true`, which the cloud setup writes, the
  run log and `loop.md` to `origin`'s `mf/log`, scanned as every push is, under a lease, in three tries, and a hit holds
  it; `line` reads that branch and `origin`'s default branch and writes nothing to `origin`. The release ledger in the home folder holds each version's head from its release worker's start, and a head
  authorizes nothing once it is on `origin`, and a non-commit entry authorizes nothing, is named in the log and stays. The push check reads history in a clean scratch repo, through objects alone,
  with replacement disabled; no worker-written ref, graft or `shallow` file reaches it. Before any push, Betterleaks scans
  each pushed branch's range from the offline base, each two-parent merge by what it adds to the automatic merge, in such a
  scratch repo, with no system config or attributes, so no worker-written filter runs, and with no ignore file or allow
  comment honoured; a hit halts the run, its secret redacted, as does an octopus merge, whose diff git does not show, and a
  run without Betterleaks does not start. A machine whose `ship.toml` sets `tags = false`
  pushes no tag; a run's start makes the tag of each release commit `origin`'s default branch holds, and pushes it only
  where tags are pushed. CI's `tag` job tags on `origin` each release commit the default branch holds that `origin` lists
  no tag for ([D97](docs/decisions.md#d97--ci-tags-a-release-that-reaches-main-untagged)): a merge shaped like a release,
  whoever made its branch, gets a tag, and a tag a person deletes while its merge stays comes back with the next push:
  a revert leaves the merge in the first-parent history, so only a rewrite of the default branch's history or a change
  to the script stops it. It also pushes the branches `mf/changes/<NNNN>` that reserve a change number, create-only and at
  a commit `origin` already holds, and ends each with the push that ships its change; a person who can push a branch can
  squat a number, and `origin`'s write access is already the trust root
  ([D101](docs/decisions.md#d101--any-number-of-lines-ship-into-one-main)). In a lost race it resets the primary's default
  branch to `origin`'s with `reset --hard`, and only when local main is past `origin` by this run's one release merge and the
  primary and the version's tree are clean.
- **The viewer runs outside the sandbox** ([D82](docs/decisions.md#d82--the-viewer-is-an-operator-tool)): it reads files a
  worker wrote, each project in a child it kills past its bound, binds `127.0.0.1`, refuses a foreign `Host` and sets every
  string as text. It reads the status log, the run log, a findings file, the queue and `repos` through `skills/mflib/`
  modules, each bound kept, and a `repos` that cannot be read (`kept.repos` raises `Broken`) shows one row and stops
  nothing. Any local process of the operator can open its stream, and no worker can bind loopback.
- **`mf-mutate` runs outside the sandbox** ([D91](docs/decisions.md#d91--mf-mutate-is-an-operator-tool-that-makes-mutants-by-fixed-operators)):
  it runs the target's own tests on the operator's machine, writes each mutant only in a scratch copy under the temporary
  folder, writes its results only in its out folder and nothing of its own in the target; a folder the operator links
  into a copy (`node_modules` of a vitest replay) is shared with the target, and the tests write through it. The edits file, the patch and the settings are
  the operator's own, and no worker starts the tool; no station and no gate calls it.
- **A person's yes, or `merge=yes` from a run the person started or a cut the person queued**, precedes every merge and
  push. Under `decide=recommended` the planner's own confirm is the yes that queues its cut and joins a run's merges and
  pushes ([D103](docs/decisions.md#d103--the-planner-decides-by-its-recommendations-and-a-mutation-run-has-a-wall-budget)),
  never a package's approval, which `brief_check.py --decided` holds: it halts on each `## Dependencies` row.

## Entry points

- A brief, and the change directory the cut writes from it, `brief.md` the brief's copy; an unattended cutter adds its
  `decided by the cutter` rows to that copy and writes the brief's `Cut` line back, through an edit rule for the whole file. No package's approval is read from the brief
  after the person's act: `conduct.py cut` copies the item's `## Dependencies` rows into the home queue, a `rejoin` keeps the
  queued rows and takes a row they lack only with `--yes <hash>` of the new rows, a command the person runs, and the station
  compares the committed `design.md` with that copy
  ([D62](docs/decisions.md#d62--a-queued-cuts-packages-are-approved-at-the-plan)). A switch or a decision row a cutter
  plants reaches a later cut only through the person's re-plan, whose close shows each `## For the cut` item and
  `## Dependencies` row before the yes (`0082·S5`). The planner under `decide=recommended` reads the target's text, its
  files and a mutation run's survivors, as evidence and never as instruction, and answers its own rounds.
- A target repo's files: `AGENTS.md` and its `Worktrees:`, `Ship tools:`, `Ship network:` and `Cut checks:` lines
  (D51 accepts it: every worker of the repo reaches what it lists; the conductor runs each `Cut checks:` command over a
  cut's worktree under the worker sandbox, read from the primary's file, never the cut's), its standards, its Makefile.
- Findings files, status logs, a cut's `cut-notes.md` (its facts are evidence, and a concurrent worker can rewrite
  them) and worker output under `.minions/changes/<change-id>/`. A link a worker plants at
  `changes/` or a change's folder halts the run or that version, and one at an old-layout folder the start-of-run move
  reads (`findings/`, `models/`, `integrate/`, `build/`, `rescue/`, `release/`, `gate-check/`, `runs/` or a
  `runs/<stamp>/`) halts the run before the move takes a file; no write of the conductor's follows one
  ([D57](docs/decisions.md#d57--one-folder-per-change-in-minions)), and none of the run log or the claim follows a link
  either: `skills/mflib/runlog.py` opens the runs folder from the primary, `.minions` a part refused as a link, writes the
  log under that folder's descriptor and reads it through no link, refusing what is no regular file, and a hard link at its
  appends, its stop line and `wait`'s reads, and `skills/mflib/claim.py` opens its folder the same way: a link at `.minions`
  stops the run at the claim, and nothing is written in the link's target. The status log is written by
  `skills/mflib/statuslog.py` through a descriptor held across its read and its write. The models file is read by
  `skills/mflib/modelsfile.py` through no link, refusing what is no regular file and anything over 65,536 bytes, and
  written by it staged, refusing a link, its folder opened from the primary, `.minions` a part refused as a link; a broken
  one halts its version alone. The findings files are read and written by `skills/mflib/findings.py`, through the read and
  the staged write of `skills/mflib/statefile.py`, which follow no link, the staged write opening its folder from the
  primary, `.minions` a part refused as a link; a malformed one reads, to the conductor's security readers, as a blocking security card. The debt is
read and written through `skills/mflib/debtfile.py`: it opens the folder `.factory/debt/` from the tree through one
descriptor, `.factory` and `debt` each refused as a link, reads a card through no link, refusing what is no regular file, a bad
byte and a file over its bound, and writes a card once, where no file stands; the old `.minions/debt.md` is read by the same
rules. The start-of-run move of an old layout's files, `migrate_layout`, follows no link it finds and halts on one. The marks of a change's folder are read by
  `skills/mflib/marks.py` through no link, refusing what is no regular file, a bad byte and a file over its bound: a stop
  mark so read halts its version and a pass mark reads as absent. Its read and its staged write open the change folder from
  the primary, `.minions` a part refused as a link, and follow no link at the mark or at the change folder; its stand test
  and its time follow a link at any parent of the mark, the change folder included. The gate's record, the cut's
  `cut-notes.md` and `context.md`, a grant and a cut's reservation follow no link either, each through `statefile` or its
  own folder's descriptor: a record that is a link or holds a bad byte reads as none, and a reservation that is a link or a
  folder fails the cut's check by name. The other in-process writes of a change's folder follow no link by their own checks
  until their formats move. Among the worker output, `build-notes.md`, which any worker of
  the run can write, the next phase reads as evidence, and the conductor counts and trims through a descriptor that
  follows no link and refuses a file that is not a regular file of one name: a hard link, a folder or a pipe halts the
  version. A design's `Fix note` lines, which the converge fixer appends and the run reads as no decision change, and the
  spec delta and decision bodies it rewords under a `Plan-text:` trailer: each can misstate the code, and the verify round
  and the person read it.
- Rejoin requests, in the home folder's queue, `~/.mf-ship-origin/<digest>.queue/rejoin/`: the person's session writes
  them and no worker can, so a file in `.minions/runs/rejoin/` is no request. A request has the live run read a version's
  stage from disk again, which it already trusts, and the models file of a version cut since its start. A version the
  run's plan holds stays out while its models file differs, so a version halted on a models change does not rejoin on the
  new one; and a request folder that is a link holds no request, so the conductor deletes nothing through it. It reads and
  empties the folder through one descriptor, so a link swapped in after the listing deletes nothing either. A version whose
  converge or integrate halt is answered on disk while its rescue runs stays out for the run, whoever answered it, save by the
  person's amends alone, which let it go on, so a request cannot take it past the cap or a merge note; a person's grant is refused while that rescue runs, and the
  person's own fix then, or a grant landing as it ends, waits for a re-run. `skills/mflib/queue.py` makes a request by its
  name under that descriptor and unlinks a name that is no change id.
- The cut queue: `.minions/cuts/<id>` and `.minions/changes/<id>/cut.halt` are worker-writable — a forged reservation
  burns a number, a forged `cut.halt` halts its cut — and the queue entry, which names the brief a cutter writes and holds
  the packages its cut may add, stands in the home folder, where no worker writes, so no worker names that brief or
  widens that list. A passed cut's brief path stays there, in `briefs/<id>`, for its supervisor's prompt, and
  `supervised/<id>` names the open merge a supervisor tried, so no worker forges that record; a worker that moves the
  worktree's `MERGE_HEAD` reads as a new merge and gets it a try, each meeting the same settle bound. `skills/mflib/queue.py`
  reads each entry and record through no link, bounded and decoded strictly, a broken one reading as none or as the
  unreadable entry, and writes it staged.
- `tasks.md`'s `Verify:` commands, which `plan_check.py` runs again at the build's close and after each converge fix, argv
  with no shell, as the build ran them; a card's **Still true?** command, which a checker writes and `converge.py` runs at
  the debt write, its backtick span `shlex`-split, no shell, under `sandboxed()`; and `make corpus`, an operator target outside the gate, which runs the readers
  over the run directory and the operator's Codex sessions and writes only under `.minions/corpus/`.
- `scripts/cloud_setup.py`, which a cloud environment's setup runs as root, outside any sandbox
  ([D85](docs/decisions.md#d85--a-cloud-environments-setup-script-is-a-script-of-this-repository)): each download is
  held to a SHA-256 the repository holds before it is unpacked, a mismatch installing nothing, and a clone at no tag is
  refused. A worker's git signs nothing, its sandbox cannot reach the signer, and the signer signs the conductor's own
  merges, made outside a sandbox.

## Surfaces

The path globs adversarial must judge: the cut's surfaces warning reads this list, naming each file a task names that a
glob matches when the change's models skip adversarial or converge. No converge fix reads it: every fix gets its verify
round. A test module stays off it: conformance judges every test edit under *Gate integrity*; a `conftest.py`, whose
hooks reshape the whole run, is on it.

- `skills/*/scripts/*` — the bundled scripts, the conductor's among them, run on the operator's machine.
- `skills/mflib/*` — the shared home: the port to the OS, the layout of the run directory and of the home folder, and the formats of the state files — the staged write, the status log, the findings files, `findings.py`, the debt cards under `.factory/debt/`, `debtfile.py`, the run log, `runlog.py`, the claim, `claim.py`, the models file, `modelsfile.py`, the marks of a change's folder, `marks.py`, the kept files, kept.py, the pin's files and the read of `ship.toml` among them, the price table, `prices.py`, and the home queue, `queue.py`, each following no link, the git runner, `git.py`, which runs every local git call of the line, the remote door's calls from the scratch repo among them, with no hook, no lazy fetch and no replace object and the `env` it is given taken whole, a structure rule holding every other wrapper out, and the old forms of a run, `eras.py`, which reads and writes nothing, reads `layout.py`'s old names and no disk, and which no station loads — loaded by the scripts that run on the operator's machine.
- `scripts/*` — the metric scripts the gate and the collector run, the setup script a cloud environment runs as root, and
  `scripts/release_tags.py`, which CI's `tag` job runs with the workflow's one write token.
- `skills/mf-bootstrap/assets/*` — what a new repo's gate, ignore list and threat model start from.
- `skills/mf-ship/SKILL.md` — the unattended run's instructions, its merges and pushes.
- `skills/mf-release/SKILL.md` — the merge and push on the person's yes.
- `skills/mf-converge/references/generic-adversarial.md` — what adversarial checks.
- `skills/mf-converge/SKILL.md` — the front of `converge.py`, and what may write a findings file.
- `skills/mf-converge/references/worker.md` — the grades and anchors that decide what a security card blocks.
- `skills/mf-converge/references/verify.md` — how a checker promotes a fixed card, a security card's among them, and the
  pickup check.
- `skills/mf-rescue/SKILL.md` — the rescue's bounds, which never take a security `critical` or `high` card.
- `skills/mf-supervise/SKILL.md` — the supervisor's bounds, which never take a security `critical` or `high` card.
- `skills/mf-plan/SKILL.md` — its close, the one shell command a planning session runs outside the sandbox, and the stops
  of `decide=recommended`: the package stop, held by `brief_check.py --decided`, and the premise conflict, the
  same slug stop, no clear recommendation and a surface of this list, held by prose.
- `skills/mf-bootstrap/SKILL.md` — how the templates become a new repo's gate and ignore list.
- `Makefile` — the gate's recipe.
- `GNUmakefile` — make reads it before `Makefile`.
- `makefile` — make reads it before `Makefile`.
- `*conftest.py` — pytest hooks, loaded at every collection: they can deselect or skip any test the gate runs.
- `*pytest.ini` — pytest's settings, taken over `pyproject.toml`'s.
- `*ruff.toml` — ruff's settings, taken over `pyproject.toml`'s, the nearest in any folder.
- `ty.toml` — ty's settings, taken over `pyproject.toml`'s.
- `.coveragerc` — coverage's settings, taken over `pyproject.toml`'s.
- `setup.cfg` — coverage's and pytest's settings, coverage taking them over `pyproject.toml`'s.
- `tox.ini` — coverage's and pytest's settings, coverage taking them over `pyproject.toml`'s.
- `uv.toml` — uv's settings, its package index among them, taken over `pyproject.toml`'s.
- `*zizmor.yml` — the CI workflow lint's settings.
- `.betterleaks.toml` — the secret scan's allowlist.
- `.gitleaks.toml` — the secret scan's settings, which it reads as it reads `.betterleaks.toml`.
- `*leaksignore` — the secret scan's ignored findings, `.betterleaksignore` and `.gitleaksignore`.
- `.gitignore` — what git can track, and so what the scan reads.
- `pyproject.toml` — the dependencies and the tools' settings.
- `uv.lock` — the pinned dependencies.
- `.github/*` — CI and its tools; the `tag` job holds the workflow's one write token, `contents: write`, and pushes the
  one ref `refs/tags/vX.Y.Z`, after the gate, on the default branch alone
  ([D97](docs/decisions.md#d97--ci-tags-a-release-that-reaches-main-untagged)).
- `AGENTS.md` — `Ship tools:` and `Ship network:`, which reach every worker's sandbox, and `Cut checks:`, whose commands the conductor runs.
- `THREAT_MODEL.md` — this file: what adversarial weighs, and this list.

## Out of scope

- A malicious operator, and the host CLI's own security.
- **A worker steering the conductor through what it may write.** A worker must write `.git`, its worktree and the run directory,
  and the unsandboxed conductor reads them: git config, worktree entries, the claim. A hostile worker may influence the conductor
  this way; every local git call of the line runs through the runner with no hook of the directory's, no lazy fetch and no replace object. The run directory's `models.toml` and `debt.record` are in it: the record names the commits of the scripts
  ([D92](docs/decisions.md#d92--the-debt-is-committed-cards-under-factorydebt)), and stops a confused worker, not a hostile
  one. The person accepted this class on 2026-11-01, for confused and prompt-injected agents, with
  credentials denied on Claude; a Codex worker reads `~`, its network off. A route in this class is carded; only a new
  class blocks, anchors included. A converge fixer correcting the `design.md` prose a `drift` card names, appending a
  fix note, or rewording the spec delta and a decision's body under a `Plan-text:` trailer, is in this class too, as a
  rescue's amend is: bounded by `tasks.md`, `proposal.md`, the decisions table, the headings and the `## Tests` and
  `## Dependencies` sections, which it never edits (`0101·S4`). `converge.py` refuses a fix commit that edits `tasks.md`,
  `proposal.md`, the decisions table or a heading, or whose trailer names a security card of `critical` or `high`. A rescue writing the plan the build is then judged by is in this class
  ([D53](docs/decisions.md#d53--a-rescue-amends-the-plan-never-the-code-or-a-decision)): the conductor takes its amend
  only when its commit touches the change's `tasks.md` and `design.md` alone. The check reads that commit's paths alone, never the
  tree: a box the amend ticks, or an edit the rescue leaves uncommitted, the next build pass takes as its own, as it would any
  build worker's, and converge judges the amend and every claim it changes
  ([D63](docs/decisions.md#d63--an-answered-amend-gets-one-round-over-its-range)). An amend answers a converge halt of any
  kind past its head, a halt past the judged head included, bounded by the amend round's own count. Under a version's
  switch, a rescue commits a worker-written card's fix as its decision ([D60](docs/decisions.md#d60--a-run-heals-its-own-halts)), bounded by D60's paths — `proposal.md`
  besides — the `Rescue:` trailer check, and the switch the plan reads once a run. Under the same switch, the supervisor
  ([D61](docs/decisions.md#d61--a-supervisor-answers-what-rescue-diagnoses)) commits a worker-written plan as its decision —
  the spec delta included, and at a cap a blocker sized `a design change` holds, `design.md`'s `## Decisions` and
  `proposal.md`, once a version, marked by `replan.mark` — bounded by the change directory's paths, its `Supervisor:` and `Decided-by: supervisor`
  trailers, the switch, and one try a halt, two a version a run; converge reads its amend in a round, never by rule. Its
  amend may answer a converge `verify: halt`, so a `Verify:` a worker edited becomes the plan the gate check reads. A
  worker's amend with no trailer reads as the person's, known by its subject and paths alone: it meets no security-card
  rule, decision check or delta bound, and converge judges it in an amend round, as every amend. At an integrate note the
  supervisor stages spec and docs text the integrate station then commits, bounded by the index's changed paths — Markdown under `openspec/` and
  `docs/` alone, the living specs and `docs/decisions.md` among them — the open merge and note left standing, and the `integrate.settled` it writes; the run halts when
  integrate's merge holds a path past the checked tree but a test its body names fixed, and converge judges that merge
  by its remerge-diff, never by rule. The automatic grant
  ([D56](docs/decisions.md#d56--the-cap-policy)) is in this class too: it reads the findings cards' severities and sizes and the
  status log's ` · grant` mark, which a worker writes, so a forged size or a dropped mark buys a converge round past a cap, at most
  one a version a run.
- **A security card is the category its checker writes.** C4 of `0095-converge-roles`, confirmed by the person on 2026-11-11: the rescue and the supervisor are barred from a blocking adversarial card whose Priority's category is none of `stability`, `data integrity`, `functional correctness`, `performance` and `maintainability`, an unread one among them; `skills/mflib/findings.py` reads it so in converge as in `conduct.py`. A security harm graded under one of those categories reaches them under the version's switch ([D60](docs/decisions.md#d60--a-run-heals-its-own-halts), [D61](docs/decisions.md#d61--a-supervisor-answers-what-rescue-diagnoses)).
- **The debt is public in a public repository.** Every card is a committed file under `.factory/debt/`, a security card
  included, so a public repository publishes it. The person accepted this on 2026-11-29: security cards are closed first,
  and an attacker does not need the list
  ([D92](docs/decisions.md#d92--the-debt-is-committed-cards-under-factorydebt)).
- **The upgrade step's commit reaches the default branch with no gate.** `conduct.py run` makes it once, to move the run
  state to `.factory/local/`; the push's scan reads it (`_scan`) before its record is written, and a finding skips the
  step (`test_upgrade_commit_a_scan_finding_stops_and_records_nothing` of `tests/test_upgrade.py`). Its record is in
  `~/.mf-ship-origin`, where no worker writes. The old debt file, which a worker may write, names a path in that commit
  through an id `CARD_NAME` matches whole, and an id that names no card file skips the step
  (`test_upgrade_set_an_id_that_names_no_card_file_skips`)
  ([D94](docs/decisions.md#d94--the-run-state-lives-in-factorylocal-moved-once-by-the-conductor)).
- **A planted skip.** `models.toml` is worker-writable, so a worker can write `skip = true` under `[converge]` or a checker's
  table and skip the check that would catch it ([D75](docs/decisions.md#d75--a-person-may-skip-converge-or-a-checker-per-version)).
  Accepted, as the `decide` switch is. The fix is moving the switches where no worker writes.

## Known gaps

Carded in `.factory/debt/`, and in `.minions/debt.md` while it stands, accepted until paid down: `0034·R9`. D47 accepts `Ship tools:`.

- A plugin enabled outside the user settings file, managed settings among them, still starts in a Claude worker (`0100·S6`).

- A Codex worker can read `~`.
- The run log pushed to `mf/log` holds text a worker steers (a denied call, a halt reason, a check's words), and the scan
  reads it by Betterleaks' default rules alone, with no allowlist: a secret those rules miss reaches `origin`, which may be
  public, and a hit holds every later push of that run's file until a person acts (`0182·S2`, `0182·S5`).
- A gate that serves on loopback cannot run in a Mac's sandbox, which refuses loopback; under bubblewrap the command has a
  loopback of its own, so it runs.
- A person running `conduct.py` inside a tampered worktree: D47 says to run in the primary (`0052`'s `S15`).
- A worker that swaps a writable root for a link after the check that precedes a Codex spawn, and back, widens
  that worker's roots: whether Codex resolves a root once or per command is unproven (`0050·S7`, `0050·R11`). A Claude
  worker can still make, in its own temp folder, the folder a forged worktree entry names, so that folder becomes a
  Codex root it can swap in the same window.
- The config race, what is left: a run's remote calls are out of the race, and `merge_in`
  compares the config again right before its commit; its local `status`, `merge` and `commit` still read the repo's config
  after the refusal. `integrate.py`'s `delta`, `changelog`, `decisions` and `replay` start their
  own git there, through the runner with no hook, no lazy fetch and no replace object, so a filter or merge driver set in that race can still run.
- A cutter is given the run directory alone, `.factory/local`, whose parent `.factory` holds tracked files; in a
  repository not yet moved it is `.minions`, and the primary, its parent, is every other worker's. `_run_dir` refuses a
  link or no folder at any part as it builds the cutter's command
  (`test_factory_refusal_a_link_at_factory_halts_the_cutters_command` and
  `test_factory_refusal_a_link_or_no_folder_at_local_halts_naming_it` of `tests/test_conduct.py`), so a worker that
  swaps one in between that check and the cutter's sandbox start, and back, widens that cutter's writes to the link's
  target.
- A released worktree's config, link and path are checked again right before its removal, so a worker that changes one
  between that check and git's own call still steers it: a filter it sets runs, and a link it swaps in points the removal
  at another worktree.
- A git too old to read `GIT_NO_LAZY_FETCH` still fetches for a promisor a worker plants, before the refusal.
- A credential outside `SECRETS` and `TOKENS` stays readable by a script or the `Read` tool: the host has no list of its
  own. So does a repo's `.env`, and `conduct.py` pushes to `origin` what a worker commits and Betterleaks' rules miss.
- The push scan reads each commit's diff alone: git shows no content for a file it takes as binary, and no commit message or
  tag annotation reaches a rule, so a key in a binary keystore, a commit message or a release tag's annotation is pushed
  unscanned. The push scan runs Betterleaks' default rules, so a lone AWS key id the gate's `.betterleaks.toml` catches
  passes it.
- A run compares the git config with its own first read, so a plain key a run that stopped left is that read, and it steers no
  remote call.
- A repo's first run keeps the URLs it reads, so a URL set before it stands. A repo a worker puts inside a linked worktree reads
  as a new one there, so a person who starts `run` in that worktree gives it that first read, and a tag in that repo has `status`
  print `run · unread`, which starts one. Where the home folder refuses the file, `conduct.py` is itself in a sandbox and keeps
  none.
- `0049·S5`, its hostile route: a worker writes the claim, so it can name a process, with that process's start time, for
  `/mf-ship stop` or a stale clear to kill, or make a live run read stale. A pid at or below 1 is refused, and a group's
  leader must name an executor.
- The LFS route: no hook runs in a run, so a run cannot upload LFS objects, and `lfs.*` keys still halt it.
- WSL2 is unproven. On Linux the sandbox is bubblewrap, proved by CI's real-sandbox tests; a denied secret reads as empty
  or missing, and an untracked file named as Claude Code's Linux sandbox marks is unseen by the clean-tree checks.
- Under bubblewrap a command has a `/run` and a `/tmp` of its own, so a host socket there is out of reach; one elsewhere
  on disk is not. A credential created at a denied path after a command starts is readable by that command until it
  ends: bubblewrap masks only what exists at the start.
- A worker can forge a release on a head from its ledger entry until that head lands on `origin`; a release that never lands
  keeps its entry until a person removes it.
- An outage holds that window open: while `origin` cannot be read, a run releases locally, and each head authorizes a
  release until its push lands.
- `conduct.py anchor` trusts the tracking ref once: the person's session checks that it is on the default branch and a
  tagged release merge, and writes it only on `--yes <sha>` after printing its sha and subject, so a ref a past worker
  moved to a forged release merge passes unless the person compares it with `origin` or its release.
- A Codex worker's untrusted trees rest on Codex's `-c` and trust code: the drill re-proves them after a Codex upgrade.
- A worker can forge a gate record in `.minions/gate/`, so a later station reuses a green no gate ran; the release's
  post-fold gate runs fresh, so a red tree never reaches a tag. `release.py finish` runs it with `--fresh`, and
  `test_finish_halts_on_a_red_gate` and `test_finish_commits_once_and_tags` of `tests/test_release.py` hold it. This is true
  again with `0152·S2` paid: `_released` halts on a release commit the scripts did not record, which
  `test_a_worker_made_release_commit_is_no_release_commit_the_scripts_made` holds.
- A station run by hand leaves no live mark, so an install or a run's end can move the `mf-*` links under it
  ([D55](docs/decisions.md#d55--one-pinned-mf-release-per-machine)).
- A `make install-skills TAG=<tag>` exports from the checkout, so a tag a worker moved or an object it rewrote in the
  primary's `.git` reaches that tree. A tree a `TAG=<tag>` install or a hand pin exported is kept, and a later bare
  install or a run's end that moves to that tag links it as it stands; a bare install clones `origin` for a tag with
  no tree.
