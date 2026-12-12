# line fixes · a patch · hard · 2026-12-12

**Four halts of the unattended line closed: the plan check on the brief's copy, `after=none`, a Verify that runs the gate, the phase line's form**

At e674c92f, 2026-12-12.

Planned under `decide=recommended` from the person's what, before the line runs in the cloud. Q3's answer is the
person's (2026-12-12).

## Facts

### The plan check reads the brief's copy

- The removed-name rule greps each removed name over `openspec/specs` and the whole change directory, with no list of files, and passes over `tasks.md`, `design.md`'s `## Tests` section, a REMOVED requirement and a line with a removal word; nothing passes over `brief.md` (`skills/mf-converge/scripts/plan_check.py:791-822`, `skills/mf-converge/scripts/plan_check.py:75-78` at `e674c92f`)
- The scaffold copies the brief into the change as `brief.md`, the planner's record at the base, which ships and archives with the change (`skills/mf-cut-change/scripts/cut_context.py:600`, `docs/decisions.md:477-492` at `e674c92f`)
- The supervisor may not edit `brief.md`, and the rescue edits only `tasks.md`, `design.md` and, under the switch, `proposal.md`: a removed name in `brief.md` halts for the person (`skills/mf-supervise/SKILL.md:83-84`, `skills/mf-rescue/SKILL.md:95-106` at `e674c92f`)
- The living requirement says a removed name may not stand on a line of the change directory outside `tasks.md` and `design.md`'s `## Tests` section (`openspec/specs/sdd/spec.md:4558-4562` at `e674c92f`)
- No case holds `brief.md` (`tests/test_plan_check.py:221-275` at `e674c92f`)

### `after=none`

- `cut` splits `after=none` into `["none"]` and halts: `after=none names no open version or queued cut`; `beside=none` halts as no change id (`skills/mf-ship/scripts/conduct.py:8817-8869` at `e674c92f`)
- The planner runs `cut` with each field as the checked brief holds it, and the brief writes `after: none` (`skills/mf-plan/SKILL.md:175-176`, `skills/mf-plan/SKILL.md:227` at `e674c92f`)
- The brief's reader accepts `none` as no id, and the cut's context passes over it (`skills/mflib/brief.py:127-139`, `skills/mf-cut-change/scripts/cut_context.py:499` at `e674c92f`)
- The living requirement halts an `after` id that names no open version or queued cut, and says nothing of `none` (`openspec/specs/sdd/spec.md:3398-3399` at `e674c92f`)

### A Verify that runs the gate

- The plan check gives each Verify command 600 s where `AGENTS.md` holds no `**Verify timeout:**` line, and the root holds none, by 0143's choice (`skills/mf-converge/scripts/plan_check.py:35`, `skills/mf-converge/scripts/plan_check.py:234-242`, `openspec/changes/archive/0143-verify-forms/design.md:21` at `e674c92f`)
- The gate ran 688–816 s in 0186 and 0187; 0186's phase 6.1, written by the supervisor, verified by `make gate` and halted (`skills/mf-converge/scripts/plan_check.py:35` at `e674c92f`)
- The cut's rules say each phase ends on `make check` and the build on the gate, but no rule keeps `make gate` out of a Verify; `cut_check.py` refuses no Verify command by name (`skills/mf-cut-change/SKILL.md:361-376`, `skills/mf-cut-change/scripts/cut_check.py:1021-1051` at `e674c92f`)
- The build runs the gate itself, through `gate_run.py`, at its close (`skills/mf-build/SKILL.md:127`, `skills/mf-build/SKILL.md:191-201` at `e674c92f`)
- The supervisor retargets a Verify that cannot pass and never swaps in one that proves less (`skills/mf-supervise/SKILL.md:95-102` at `e674c92f`)
- The V9 scenarios show `make gate` as a Verify (`openspec/specs/sdd/spec.md:6887-6891` at `e674c92f`)

### The phase line's form

- A phase opens only on `<n>`, two spaces or more, then its text; `1 pins · moderate` reads as no phase (`skills/mflib/brief.py:54`, `skills/mflib/brief.py:367-392` at `e674c92f`)
- `brief_check.py` reads the phases through the same reader and halts only on a phase with no rating, so a brief whose lines read as none is ready; the scaffold then halts `the brief's ## Phases holds no phase` (`skills/mf-plan/scripts/brief_check.py:294-305`, `skills/mf-cut-change/scripts/cut_context.py:566-583` at `e674c92f`)
- That is the living rule: a brief with no phase line halts nothing at the check, and D108 rejects a phase required in every hard brief (`openspec/specs/sdd/spec.md:3638-3640`, `docs/decisions.md:175` at `e674c92f`)
- The planner's template says only "a small diagram, one line a phase"; no skill states the two spaces (`skills/mf-plan/SKILL.md:217-218` at `e674c92f`)

### Checks (Step 3)

- Debt: 35 cards. `0000·U1` fires on any version that opens a file it lists: row 13. `0178·R3` and `0178·R4` fire on any gate: row 14. `0179·S6` is `_reserve`'s loop, which the `after` check stands before (`.factory/debt/0000-U1.md:11`, `.factory/debt/0179-S6.md:11`, `skills/mf-ship/scripts/conduct.py:8873` at `e674c92f`)
- The bump: each fix corrects what the line does and modifies a requirement to match; no station, parameter, decision or requirement is added, a patch (`./AGENTS.md:25-26` at `e674c92f`)
- No package (`skills/mf-converge/scripts/plan_check.py:1-30` at `e674c92f`)
- The highest decision is D112; the patch adds none (`docs/decisions.md:231` at `e674c92f`)

## Decisions

| # | decision | the reason that settled it |
|---|---|---|
| Q1 | The removed-name rule passes over the change's `brief.md`, as it passes over `tasks.md`; the requirement names it beside `tasks.md` | Mine, recommended: the brief is the planner's record of what the version takes out, at the base, so it names what the diff removes by design; no station may amend it, so a hit there halts for the person, as night halt H-3 did for 7 h |
| Q2 | `cut` reads `after=none` and `beside=none` as no link; `none` beside an id is still refused | Mine, recommended: the planner passes each field as the brief holds it, and the brief's own reader and the cut's context already read `none` so |
| Q3 | No Verify runs `make gate`: the cut's rules say so, `cut_check.py` refuses a Verify command that runs `make gate`, and the rescue's and the supervisor's amend rules say so; no `**Verify timeout:**` line is added to `AGENTS.md`; the V9 scenarios show `make check` | The person, 2026-12-12: "Rule, no timeout line"; the build's close runs the gate, and 0143's limit stays |
| Q4 | H-1 is closed in the planner's template: `## Phases` holds one line a phase, `<n>`, two spaces, its title, ` · ` and its rating, with an example; `brief_check.py` keeps its reading | Mine, recommended: the halt came from a form no skill states; a check that requires a phase would overturn D108's rejection and the living rule, which a patch may not do |
| Q5 | Phases: 1 the plan check skips the brief · moderate; 2 `after=none` · moderate; 3 no Verify runs the gate · moderate; 4 the phase line's form · moderate. Each phase carries its spec delta, its test and its CHANGELOG line | Mine, recommended: four fixes, each judged alone |
| Q6 | A patch, `after: none`, `debt: none`, `decide: recommended`; models: build Opus 5.5 high, build-moderate Sonnet 5.5 high, both checkers Sonnet 5.5 high, fix Sonnet 5.5 medium, rescue Sonnet 5.5 high, supervise Opus 5.5 high; cut, release and build-close Sonnet 5.5 high | Mine, recommended: no version open or queued; the line's shape |

## Dependencies

None.

## Phases

```
1  the plan check skips the brief   · moderate  plan_check.py passes over brief.md; its case; the requirement
2  after=none                       · moderate  cut reads after=none and beside=none as no link; its case; the requirement
3  no Verify runs the gate          · moderate  the cut's rule, cut_check.py's refusal, rescue's and supervise's rules
4  the phase line's form            · moderate  mf-plan's template states the phase line with an example
```

## Not in this

- A `**Verify timeout:**` line in `AGENTS.md` (Q3).
- A check that requires a phase in a hard brief (Q4, D108).
- The refactoring line's row 9: `worker-start` and `executor-adapter`, after the cloud run.

## For the cut

1. **line-fixes** · patch · after: none · debt: none · decide: recommended
   - models: build claude-opus-5-5 high · converge claude-sonnet-5-5 high · release claude-sonnet-5-5 high · cut claude-sonnet-5-5 high · build-moderate claude-sonnet-5-5 high · build-close claude-sonnet-5-5 high · conformance claude-sonnet-5-5 high · adversarial claude-sonnet-5-5 high · fix claude-sonnet-5-5 medium · rescue claude-sonnet-5-5 high · supervise claude-opus-5-5 high
   - **Acceptance:** `make check` at every phase;
     `uv run pytest tests/test_plan_check.py tests/test_cut_check.py tests/test_brief_check.py -n auto -q` passes;
     `git grep -n -F 'brief.md' -- skills/mf-converge/scripts/plan_check.py` prints the rule's line
