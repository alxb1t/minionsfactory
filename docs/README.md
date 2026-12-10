# MinionsFactory — docs

The map of this repository's record. MinionsFactory is disciplined feature development with coding agents, shipped
as the `mf-*` skills: each station of the line is a skill, and a person conducts them.

```
   plan ────▶ cut ───────────▶ build ────▶ converge ──────────▶ release      the stations
     │         │                 │            │                    │
  mf-plan    mf-cut-change    mf-build     mf-converge          mf-release    the skills
                                     conformance ‖ adversarial

   conducted by a person, or by mf-ship: a script that starts each station as a fresh agent process
```

Executors load the skills with their own syntax. Convergence needs fresh observable workers with shared-disk
findings; workers can run sequentially. See [execution](../README.md#execution) for evidence.

## The pages

What holds, and what was chosen.

| page | holds |
|---|---|
| [principles.md](principles.md) | the rules every station follows, each with why and what holds it |
| [decisions.md](decisions.md) | the choices in force, each with its reason |
| [modules.md](modules.md) | the module map: each script's layer and the files it names, which `tests/test_structure.py` holds |
| [recipes.md](recipes.md) | what an extension edits today — a station, a state file, a new fact on the board, an OS, an executor — and the rule that holds it |

## Where the rest lives

| where | holds |
|---|---|
| [`skills/`](../skills/) | station instructions, bundled generic role references and the bundled scripts, `mf-ui`, the operator's viewer, and `mf-mutate`, the operator's mutation runs |
| [`metrics/`](../metrics/) | MF's metrics catalogue and the data file each release records |
| [`scripts/metrics/`](../scripts/metrics/) | the metric scripts the catalogue names |
| [`.factory/refactoring/`](../.factory/refactoring/) | the refactoring line's plan, its roadmap and its parked drafts |
| [`openspec/specs/`](../openspec/specs/) | the living spec |
| [`openspec/changes/`](../openspec/changes/) | the active change, and the archive |
| [`CHANGELOG.md`](../CHANGELOG.md) | what shipped, per version |
| [`CODING_STANDARDS.md`](../CODING_STANDARDS.md) | the rules this repo's code and docs follow |
| [`CONTRIBUTING.md`](../CONTRIBUTING.md) | how a change lands, and the evidence it carries |
| [`THREAT_MODEL.md`](../THREAT_MODEL.md) | what a security review weighs MF's changes against |
| [`AGENTS.md`](../AGENTS.md) | what is true of this repository: the gate, the layout, the guardrails |
