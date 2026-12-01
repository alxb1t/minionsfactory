# Agent skills — tasks

The folders take the standard's names, the standard comes with its scan, the record says it.

## Progress

- [x] 1 — The folders · moderate
- [x] 2 — The standard · hard
- [x] 3 — The record · moderate

## 1 — The folders

- [x] 1.1 Move the bootstrap's template folder to `skills/mf-bootstrap/assets/` with `git mv`, its files' bytes unchanged ([D5](design.md#d5)).
  Run `git mv skills/mf-bootstrap/templates skills/mf-bootstrap/assets`.
  Verify: `uv run pytest tests/test_skills.py tests/test_guardrails.py tests/test_structure.py -n auto -q` exits `0`.
- [x] 1.2 Move the viewer's page folder to `skills/mf-ui/assets/` with `git mv`, `index.html` unchanged ([D5](design.md#d5)).
  Run `git mv skills/mf-ui/page skills/mf-ui/assets`.
  Verify: `uv run pytest tests/test_viewer.py -n auto -q` exits `0`.
- [x] 1.3 In `skills/mf-bootstrap/SKILL.md`, name `assets/` in the line under `## The files` that gives a template's target path, and `assets/openspec/config.yaml.tmpl` in its example.
  The example's target path stays `openspec/config.yaml`.
  Verify: `uv run pytest tests/test_skills.py -n auto -q` exits `0`.
- [x] 1.4 In `tests/test_skills.py`, name `assets` in the values of `_AGENTS_TEMPLATE` and `_TEMPLATES` and in the example of `_layout_problems`' docstring; the constants keep their names.
  Verify: `uv run pytest tests/test_skills.py -n auto -q` exits `0`.
- [x] 1.5 In `tests/test_guardrails.py`, name `assets` in the path of `_TEMPLATES`, which the gate-scan test's template case reads.
  Verify: `uv run pytest tests/test_guardrails.py -n auto -q` exits `0`.
- [x] 1.6 In `tests/test_structure.py`, name `assets/` in the second path of `_SCANS`, which the secret-scan test's template case reads.
  Verify: `uv run pytest tests/test_structure.py -n auto -q` exits `0`.
- [x] 1.7 In `tests/test_viewer.py`, name `assets` in the page path of `test_the_page_sets_text_only`.
  Verify: `uv run pytest tests/test_viewer.py -n auto -q` exits `0`.
- [x] 1.8 In `skills/mf-ui/scripts/viewer.py`, name `assets/` in `PAGE`, the page the viewer loads; the constant keeps its name.
  Verify: `uv run pytest tests/test_viewer.py tests/test_viewer_pins.py -n auto -q` exits `0`.
- [x] 1.9 In the `## Surfaces` of `THREAT_MODEL.md`, name `skills/mf-bootstrap/assets/*` in the line of the bootstrap's template glob.
  Verify: `uv run pytest tests/test_structure.py -n auto -q` exits `0`.
- [x] 1.10 In `docs/decisions.md`, D18's *Held in step by* line names the bootstrap's `assets/`.
  Verify: `uv run pytest tests/test_skills.py -n auto -q` exits `0`.
- [x] 1.11 In `docs/recipes.md`, the page row of the new-fact recipe names `skills/mf-ui/assets/index.html`.
  Verify: `uv run pytest tests/test_structure.py -n auto -q` exits `0`.
- [x] 1.12 Add `skills/mf-cut-change/references/models.md`: a title, one line saying the cut reads it to rate a phase and to suggest models and that its paths run from the skill's root, then the cut's `## Suggesting models` section whole, heading and rows word for word ([D6](design.md#d6)).
  Verify: `uv run pytest tests/test_skills.py -n auto -q` exits `0`.
- [x] 1.13 In `skills/mf-cut-change/SKILL.md`, take the `## Suggesting models` section, to the line before `## Never`, out of the body, and link `references/models.md#suggesting-models` in place of `(#suggesting-models)` at Step 6's rating bullet and at Step 11.
  Verify: `uv run pytest tests/test_skills.py -n auto -q` exits `0`.
- [x] 1.14 In `tests/test_skills.py`, read the models part from `skills/mf-cut-change/references/models.md`: `_cut_review_problems` and `_models_parts_problems` read the section there, their breach lines for it name that file, and a missing file is a `does not exist` line.
  The plan review's part is still read from the body.
  Verify: `uv run pytest tests/test_skills.py -n auto -q` exits `0`.
- [x] 1.15 In `tests/test_skills.py`, split each plant of `test_the_plan_review_scan_reports_each_breach` and of `test_the_skills_name_the_rescue_and_supervise_parts` that holds the models heading: the models part, the section-end case included, goes to that file; the review part stays in the body.
  Assert the models part's breach lines with the file's path, and plant a tree with the body and no reference file, asserting its `does not exist` line.
  Verify: `uv run pytest tests/test_skills.py -n auto -q` exits `0`.
- [x] 1.16 In `skills/mf-plan/SKILL.md`, link `../mf-cut-change/references/models.md` where the `## For the cut` paragraph names the cut's *Suggesting models* table.
  Verify: `uv run pytest tests/test_skills.py -n auto -q` exits `0`.
- [x] 1.17 In `tests/test_skills.py`, add to `test_bundled_role_references_resolve` an assertion that `mf-plan`'s body holds `](../mf-cut-change/references/models.md)` and that `_file_problem` finds that file clean.
  Verify: `uv run pytest tests/test_skills.py -n auto -q` exits `0`.
- [x] 1.18 Search once more for each old folder name, and edit each hit that is a line still to edit; a hit in the archive, in a released changelog entry or in a change directory is history and stays.
  Run `uv run --script skills/mf-cut-change/scripts/facts.py readers --string skills/mf-bootstrap/templates --string skills/mf-ui/page`.
  Verify: `uv run pytest tests/test_skills.py tests/test_guardrails.py tests/test_structure.py tests/test_viewer.py -n auto -q` exits `0`.

## 2 — The standard

- [x] 2.1 Add `LICENSE` at the root: once a `uv run` has synced `.venv`, copy `.venv/lib/python3.12/site-packages/coverage-7.17.2.dist-info/licenses/LICENSE.txt` to it with `cp`, byte for byte ([D4](design.md#d4)).
  Verify: `git hash-object LICENSE` prints `f433b1a53f5b830a205fd2df78e2b34974656c7b`.
- [x] 2.2 Add `license: Apache-2.0` and the `compatibility:` line of [D3](design.md#d3) after the `description:` line of each `skills/mf-*/SKILL.md`.
  Verify: `uv run pytest tests/test_skills.py -n auto -q` exits `0`.
- [x] 2.3 In `skills/mf-supervise/SKILL.md`, replace `Supervisor: and Decided-by: supervisor trailers` in the `description:` line with the wording of [D3](design.md#d3); every other word stays.
  Verify: `uv run pytest tests/test_skills.py -n auto -q` exits `0`.
- [x] 2.4 Add `_read_frontmatter` to `tests/test_skills.py`: the fence of [D1](design.md#d1) and the reader of [D2](design.md#d2), one breach line per refusal, the file read as `utf-8`.
  Verify: `uv run pytest tests/test_skills.py -n auto -q` exits `0`.
- [x] 2.5 Add `_LIBRARY` and `_standard_problems` to `tests/test_skills.py`: the folder walk that skips `_LIBRARY`, which holds `mflib`, and the field, name, length, `metadata`, body, reference and `assets/` rules of [D1](design.md#d1), through `_read_frontmatter`.
  Verify: `uv run pytest tests/test_skills.py -n auto -q` exits `0`.
- [x] 2.6 Add `test_every_skill_follows_the_agent_skills_standard` to `tests/test_skills.py`: it asserts `_standard_problems` empty on the repository and prints each body's estimate with `print` ([D7](design.md#d7)).
  Verify: `uv run pytest tests/test_skills.py -n auto -q -s` exits `0`.
- [x] 2.7 Add `test_the_standard_scan_reports_each_breach` to `tests/test_skills.py`: a planted skill per rule of [D1](design.md#d1)'s table, each asserted by its line, the doubled hyphen of a name among them, and each exemption planted as a pass, the anchor-only link among them.
  Verify: `uv run pytest tests/test_skills.py -n auto -q` exits `0`.
- [x] 2.8 Add `test_the_standard_scan_reads_each_shape_as_yaml_does` to `tests/test_skills.py`: a planted skill per shape of [D2](design.md#d2)'s table, a CRLF line and a byte-order mark written with `write_bytes`.
  Verify: `uv run pytest tests/test_skills.py tests/test_guardrails.py -n auto -q` exits `0`.

## 3 — The record

- [x] 3.1 In `docs/decisions.md`, add D93 at the end of the page, in Repo conventions, as [D8](design.md#d8) drafts it, and add D93 to Repo conventions' line of the diagram at the top.
  Verify: `uv run pytest tests/test_skills.py tests/test_structure.py -n auto -q` exits `0`.
- [x] 3.2 In `docs/decisions.md`, D42 gains in its list the skills' frontmatter and size by the standard (D93), and its *Accepts* line says the plan-review scan reads *Suggesting models* in `references/models.md`.
  Verify: `uv run pytest tests/test_skills.py tests/test_structure.py -n auto -q` exits `0`.
- [x] 3.3 In `AGENTS.md`, the Layout bullet for `skills/` says each skill follows the Agent Skills standard, held by `tests/test_skills.py`, and that `mflib` is the suite's library and no skill (D93).
  Verify: `uv run pytest tests/test_skills.py tests/test_structure.py -n auto -q` exits `0`.
- [x] 3.4 In `docs/recipes.md`, the `skills/mf-<name>/SKILL.md` row of a station says its frontmatter follows the standard, with `name`, `description`, `license` and `compatibility`.
  Verify: `uv run pytest tests/test_skills.py tests/test_structure.py -n auto -q` exits `0`.
