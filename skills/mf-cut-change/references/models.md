# Models for the cut

The cut reads this to rate a phase and to suggest models; its paths run from the skill's root.

## Suggesting models

After the commit, suggest in chat a model for the build, the check loop and the release. Use the target's menu in
`AGENTS.md` when it declares one, and honor the models the session actually offers; with no target menu, the
session's menu; with no menu, describe the capability needed — never invent model names.

When the brief's `## For the cut` item for this change names models, the person chose them at the plan's close, and
`conduct.py` wrote them when it queued an unattended cut. A cut by hand writes exactly what
`uv run --script ../mf-plan/scripts/brief_check.py --models <brief> <slug>` prints, `<slug>` the change id's part after
its number, each host as its table's `executor`. Write `[converge.conformance]`, `[converge.adversarial]` or
`[converge.fix]` from the Converge bullet when the brief's line lacks its part. A last `shadow` is `shadow = true` under
`[converge]`. When the source names no models for the change, a root `AGENTS.md` line `**Converge:** skip`, `conformance skip`
or `adversarial skip` pre-fills the suggestion with that part; the person confirms or changes it. Read the line for nothing
else. A `converge skip` part is `skip = true` under `[converge]`, no worker tables beside it; a `conformance
skip` or `adversarial skip` part is `skip = true` alone under that checker's table. A `build-moderate` part is
`[build.moderate]`, its `model` and `effort` and no `executor`: the phases rated `moderate` build on it. A `build-close`
part is `[build.close]`, the same keys and no `executor`: the close runs on it, else on `[build.moderate]`, else on
`[build]`. A `rescue` part is `[rescue]` and a `supervise` part `[supervise]`, each its `model` and `effort` and no
`executor`. Write `decide = "recommended"` before the tables when that item says
`decide: recommended`.

Suggest effort only when the host and the chosen model expose that setting; otherwise omit it. Do not change the
selected model, authenticate or configure a provider: those are the operator's. Show the suggestion in chat, then
write it to `.minions/changes/<change-id>/models.toml`, the run directory's, for `mf-ship`; never into tracked prose.

| the change holds | build with |
|---|---|
| mechanical edits; a checklist to follow | the mid tier · medium |
| settled text to place; small tests | the mid tier · high |
| prose written fresh; moderate logic — **moderate** | Sonnet 5.5 · high, where the session offers it; else the strongest tier · medium |
| new logic; a rule of a live skill or prompt written fresh; an irreversible phase | the strongest tier · high |

The highest row any phase matches decides the capability; map it to the offered models and supported controls.
A build whose highest row is the moderate one runs whole on Sonnet 5.5 · high, where the session offers it: one model
a change for `[build]`.

- **Close** — `[build.close]`, the simplify worker: Sonnet 5.5 · high, where the session offers it.
- **Converge** — the conductor, `[converge]`, on Sonnet 5.5 · high, where the session offers it,
  conformance on the mid tier · high, adversarial on the strongest tier · high, and the fixer on the mid tier · medium.
  A new code path, a dependency, or an anchored harm — data loss, spend, exposure of personal data or secrets, silent
  wrong output — calls for the tiers named. Say which you found. A `skip` is the person's: it stands in the
  brief's models line, and you suggest none.
- **Rescue** — `[rescue]`: Sonnet 5.5 · high, where the session offers it. **Supervisor** — `[supervise]`: the strongest
  tier · high.
- **Release** — the mid tier · medium; high when the change flags a hand-edit for the release.

```
Suggested models
  build     <offered model or capability>   <reason from the phases>
  converge  <offered model or capability | skip, from the brief's models line>   <reason>
  release   <offered model or capability>   <reason>
  effort    <include a supported setting per station when available>
```

```toml
[build]
model = "<offered model>"
effort = "<effort>"        # only where the host exposes it
# [build.moderate]  # optional, from the brief's build-moderate: the phases rated moderate
# model = "<offered model>"
# effort = "<effort>"
# [build.close]  # optional, from the brief's build-close: the close, else [build.moderate], else [build]
# model = "<offered model>"
# effort = "<effort>"
[converge]
model = "<offered model>"
# executor = "codex"  # optional, per table, from the brief's host; absent, the run's, and converge's for a checker
# shadow = true  # from the brief's shadow
# skip = true  # from the brief's converge skip: no model, no worker tables
[converge.conformance]
model = "<offered model>"
effort = "<effort>"
[converge.adversarial]
model = "<offered model>"
effort = "<effort>"
[converge.fix]
model = "<offered model>"
effort = "<effort>"
[rescue]  # optional, from the brief's rescue
model = "<offered model>"
effort = "<effort>"
[supervise]  # optional, from the brief's supervise
model = "<offered model>"
effort = "<effort>"
[release]
model = "<offered model>"
```

A suggestion, never an instruction: the human chooses — at the plan's close, where the brief names the models.
