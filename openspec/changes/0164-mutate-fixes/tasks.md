# Mutate fixes — tasks

The runner puts the folder of the tests' interpreter first on the tests' `PATH`, and the tests and the record follow.

## Progress

- [x] 1 — The path · moderate
- [ ] 2 — The record · moderate

## 1 — The path

- [x] 1.1 **HALT CHECK** In `tests/test_mutate.py` add the helper `env_repo` and `test_a_test_process_starts_with_sigint_at_its_default`, per [D5](design.md#d5): the script runs under `sh -c 'trap "" INT; exec "$@"'` on a repository whose test asserts SIGINT is not ignored. It passes on the code as it stands; if it fails, stop and say so, and add no `preexec_fn` and no wrapper ([D4](design.md#d4)).
  Verify: `uv run pytest tests/test_mutate.py -k "sigint_at_its_default" -q` exits `0`.
- [x] 1.2 In `tests/test_mutate.py` add `test_the_tests_path_opens_with_the_folder_of_the_interpreter`, per [D5](design.md#d5): the caller's `PATH` is the folder of `git` alone, the env test asserts the whole `PATH`, and the run gives verdicts. It is red on the code as it stands.
  Verify: `uv run pytest tests/test_mutate.py -k "path_opens_with" -q` exits `1`.
- [x] 1.3 In `tests/test_mutate.py` add `test_the_folder_of_an_interpreter_given_as_a_link_is_the_links`, per [D5](design.md#d5): `--python` is a link in a folder of the test's own, given to `main` directly, not through `run`, and the expected `PATH` opens with that folder. It is red on the code as it stands.
  Verify: `uv run pytest tests/test_mutate.py -k "folder_of_an_interpreter" -q` exits `1`.
- [x] 1.4 In `skills/mf-mutate/scripts/mutate.py` add `tools_folder`, the attribute `Live.lead` and the `PATH` it sets in `Live.start`, and set it in `dispatch` and clear it in the `finally` of `main`, per [D1](design.md#d1), [D2](design.md#d2) and [D3](design.md#d3). No signature of `run_tests` or its callers changes.
  Verify: `uv run pytest tests/test_mutate.py -k "path_opens_with or folder_of_an_interpreter or sigint_at_its_default" -q` exits `0`.
- [x] 1.5 Run the files of the phase: no existing test of `tests/test_mutate.py` is edited, and each passes.
  Verify: `uv run pytest tests/test_mutate.py tests/test_mutate_operators.py tests/test_structure.py -n auto -q` exits `0`.

## 2 — The record

- [ ] 2.1 In `skills/mf-mutate/SKILL.md`, in the Run paragraph after the sentence on the interpreter, add a sentence: the folder of that interpreter, no link followed, leads the `PATH` of every test process, per [D6](design.md#d6).
  Verify: `uv run pytest tests/test_skills.py tests/test_structure.py tests/test_mutate.py -n auto -q` exits `0`.
