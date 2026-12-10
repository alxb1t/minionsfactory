# The refactoring line — the plan

The series that moves MinionsFactory to its target architecture in small versions, behaviour unchanged, one region a version, while feature versions run beside it. This page holds the target, the rules every version follows and the versions. [The roadmap](roadmap.md) holds the versions still to ship, in order.

## The target

```
┌──────────────────────────────────────────────────────────────────────┐
│ PROSE    SKILL.md: judgement only; a mechanical step = one script    │
├──────────────────────────────────────────────────────────────────────┤
│ SCRIPTS  conductor the run loop; it alone may load a station         │
│          stations  plan cut build converge integrate release         │
│          readers   ui viewer · metrics; they load no station         │
├──────────────────────────────────────────────────────────────────────┤
│ SHARED   tables    stations roles executors commit-formats halts     │
│ HOME     state     layout + one module per format: writes, parses    │
│          helpers   the git runner · pure functions                   │
├──────────────────────────────────────────────────────────────────────┤
│ PORTS    platform        executor         host         tooling       │
│          macOS | Linux   claude | codex   git remote   uv make npm   │
└──────────────────────────────────────────────────────────────────────┘
  a call goes down only            the gate fails a build that breaks a line
```

The series is done when these five hold, each as a command at the version that delivers it:

1. Shared code has one home under `skills/` that the pin carries. No script loads another station's script, no private name crosses a file, and there is no cycle.
2. `conduct.py` is the run loop. The platform, the executor, the state readers and the worker host live outside it.
3. Each state format has one module that both writes and parses it. The viewer loads no station.
4. The release and each station's preamble are scripts. Scripts hand results to scripts as JSON, one meaning per exit code.
5. The record agrees: the decisions amended, a module map, a written recipe for each kind of extension.

## The rules every refactoring version follows

1. **Pin, then move, then fix — in separate phases.** A checker can judge a pure move; a move mixed with a fix it cannot.
2. **The pin phase.** Before the plan closes, the operator runs `mf-mutate` over the region's files against the tests that cover them, on a wall budget of 3 hours (`--budget 10800`) for starting mutants, its out folder in the session's `mf-tmp`. Each real survivor in a function that moves becomes one literal case of phase 1: a survivor, a case. The plan reads the out folder with `mutate=<folder>` and lists each survivor in the brief's `## Facts`, with its line.
3. **A group the run could not try** — the tool refused it, or the budget ended the run first — is held by phase 1's literal pins: each kind's text at its producer, each consumer's route by a literal case, each list as a literal.
4. **The move rule.** In a move phase no assert changes — only the line by which a test reaches a name. The conformance check holds it on the phase's diff.
5. **The gate does its part.** It holds 100% coverage of a change's diff, and a moved line is a changed line: every moved line runs under a test.
6. **Nothing changes behaviour** but what is named: copies of one rule that disagree are made to agree in a patch before the code moves; a debt card is paid.
7. **No paydown first.** A version that moves a region pays the cards that fire on it, in a phase of its own after the move, and re-points the rest.
8. **The lists only shrink.** Each version shortens the structure rules' exception lists; the last version leaves them empty.
9. **The record moves with the code.** Each version carries its spec delta and edits the decisions, the module map and the recipes its move changes.
10. **The operator mutates, no station does.** `mf-mutate` is an operator tool (D91 of `docs/decisions.md`): the session runs it; no worker, station or gate calls it.

## The versions

Versions up to 6 have shipped, each in `openspec/changes/archive/`.

| # | version | bump | what it does |
|---|---|---|---|
| 7 | **brief module** | minor | the brief's one schema, with its writer's check and its parser |
| 8 | **git runner** | minor | one hardened runner for git in place of fifteen |
| 9 | **executor adapter** | minor | claude and codex behind one interface; the worker host out of the conductor |
| 10 | **station table, hold gate** | minor | a station is one row; one gate decides a hold |
| 11 | **release and preamble scripts** | minor | the release's fixed rules and each station's preamble as scripts; prose that restates a script goes |
| 12 | **shared tools, CLI contract** | minor | converge's shared checkers move to the home; JSON between scripts, one meaning per exit code; every exceptions list empty |

Feature versions run beside the series. A feature is `beside:` by default, and `after:` the refactoring version when it edits the region in flight. The structure rules stop a feature adding a new breach.
