---
bump: minor
version: v0.136
---

# Agent skills

MF's skills follow the Agent Skills open standard, and the gate holds them to it.

Reading map: [design](design.md) holds the scan's rules, the reader's shapes, the frontmatter, the license and the record, [tasks](tasks.md) its phases: the folders, the standard, the record.

## Why

The hosts MF runs on, Claude Code and Codex, read skills by the Agent Skills standard, and MF's skills miss it in these places:

- Each frontmatter holds `name` and `description` alone.
- The bootstrap's template folder and the viewer's page folder use names the standard does not.
- The cut's body runs over the body limit, and `mf-supervise`'s description is no YAML.

Nothing in the gate reads a frontmatter field, so a skill can drift. The repository is public and carries no license.

## What Changes

- The bootstrap's template folder and the viewer's page folder become `assets/`; every path that names them follows.
- The cut's `## Suggesting models` section sits in `references/models.md`, linked from Step 6, Step 11 and `mf-plan`; the cut's body ends under its limit.
- Each skill gains `license: Apache-2.0` and one `compatibility` line; `mf-supervise`'s description loads as YAML.
- `LICENSE` holds the Apache-2.0 terms at the root.
- `tests/test_skills.py` gains one scan of the standard, with a planted case per rule and per misread, and a print of each body's token estimate.
- D93 records the standard; D42, the layout bullet of `AGENTS.md` and the recipe's `SKILL.md` row say it.
- Requirement `Every skill follows the Agent Skills standard` is added.
- Requirement `The repository carries the Apache-2.0 terms` is added.
- Requirement `The bootstrap writes the target layout` is modified: its folder and its target-path rule name `assets/`.
- Requirement ``The bootstrap's `AGENTS.md` states the rules for tests`` is modified: its template path names `assets/`.
- Requirement `A repository declares the checks a cut passes` is modified: its template path names `assets/`.
- Requirement `The plan and the cut take a repo's converge default` is modified: the cut's part names `references/models.md`.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `sdd`: the standard for the skills, the license, and the bootstrap's folder.

## Impact

- Skills: `skills/mf-*/SKILL.md`, `skills/mf-supervise/SKILL.md`, `skills/mf-bootstrap/SKILL.md`, `skills/mf-cut-change/SKILL.md`, `skills/mf-plan/SKILL.md` and `skills/mf-ui/scripts/viewer.py`.
- New: `skills/mf-bootstrap/assets/`, `skills/mf-ui/assets/`, `skills/mf-cut-change/references/models.md` and `LICENSE`.
- Tests: `tests/test_skills.py`, `tests/test_guardrails.py`, `tests/test_structure.py` and `tests/test_viewer.py`.
- Record: `docs/decisions.md`, `docs/recipes.md`, `AGENTS.md` and `THREAT_MODEL.md`.

## Not in this change

- `skills-ref` as a package or a gate step: after the release the planner runs `skills-ref validate` once over each skill of the pinned tree.
- `metadata.version` and `allowed-tools`.
- A skill that runs alone, and `mflib`'s home: when the suite's library moves.
- Splitting `mf-build` or `mf-ship`: when evidence shows a worker would still open the part it needs.
- Moving the cut's shared tables or its rules for the artifacts out of its body.
- A license in the repositories `mf-bootstrap` writes, a license section in `README.md`, a `license` key in `pyproject.toml`.
- The bodies' links to `docs/decisions.md`, which the pinned tree does not carry.
