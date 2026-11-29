"""The old forms' reader in the home, over the lines an old run left on disk.

Why: 0162-metric-scripts design D5.
"""

from mflib import eras, statuslog

_ISEKAI_0037 = (
    "verdicts — review changes-requested · open_blocking 2 (R1, R2)"
    " · 7 commits 29 files · stale-claim pass ran",
    "verdicts — security clean · open_blocking 0 · 7 commits 29 files (matches freeze)",
)
_MF_0095 = (
    "verdicts — security clean · open_blocking 0 · executor claude"
    " · model default · effort default · tokens 167263",
    "verdicts — review changes-requested · open_blocking 2 · executor claude"
    " · model default · effort default · tokens 341901",
)
_COLON = (
    "verdicts — review verdict: changes-requested; open_blocking: 2 (R1, R2);"
    " scope 8 commits, 43 files;"
)


def _count(line: str) -> int | None:
    """Return `eras.blocking` of a status-log event line."""
    event = statuslog.parse_event(f"10:00:00 · round 1 · {line}")
    assert event is not None
    return eras.blocking(event)


def _detail(detail: str, name: str = "verdicts") -> int | None:
    return eras.blocking(statuslog.Event(1, name, detail))


def test_blocking_reads_the_lines_of_isekais_0037() -> None:
    assert [_count(line) for line in _ISEKAI_0037] == [2, 0]


def test_blocking_reads_the_lines_of_mfs_0095() -> None:
    assert [_count(line) for line in _MF_0095] == [0, 2]


def test_blocking_reads_the_colon_form() -> None:
    assert _count(_COLON) == 2
    assert _detail("x · open_blocking: 7") == 7
    assert _detail("open_blocking: 3 · open_blocking: 4") == 3


def test_blocking_gives_none_for_the_roles_of_today() -> None:
    today = (
        "verdicts — adversarial clean · open_blocking 0 · executor claude · tokens 5",
        "verdicts — conformance changes-requested · open_blocking 1 · tokens 5",
    )

    assert [_count(line) for line in today] == [None, None]
    assert _detail("c changes-requested · open_blocking 4") is None


def test_blocking_gives_none_for_another_event_and_for_no_count() -> None:
    assert _detail("review changes-requested · open_blocking 2", "fix") is None
    assert _detail("review clean") is None
    assert _detail("review clean · open_blocking x") is None
    assert _detail("review clean · open_blocking ") is None
    assert _detail("reviewer clean · open_blocking 2") is None
    assert _detail("open_blocking: x") is None


def test_blocking_reads_no_count_of_a_long_run_of_digits() -> None:
    digits = "9" * 19
    assert _detail(f"review x · open_blocking {digits}") is None
    assert _detail(f"x open_blocking: {digits}") is None
    assert _detail("review x · open_blocking " + "9" * 18) == int("9" * 18)
    assert _detail("x open_blocking: " + "9" * 18) == int("9" * 18)


def test_an_old_role_with_no_count_after_its_first_marker_falls_to_the_colon() -> None:
    assert _detail("review x · open_blocking y; open_blocking: 5") == 5


def _spent(detail: str, name: str = "verdicts") -> eras.Spent | None:
    return eras.verdicts(statuslog.Event(1, name, detail))


_BOTH = "review clean · security clean · "


def test_verdicts_reads_each_old_form_of_two_roles_tokens() -> None:
    forms = (
        ("tokens review 45426, security 41346", 45426, 41346),
        ("tokens 128126 + 115356", 128126, 115356),
        ("tokens 7 review, 8 security", 7, 8),
        ("tokens (review 63k, security 52k)", 63000, 52000),
        ("tokens 115k (review 63k, security 52k)", 63000, 52000),
    )

    for form, review, security in forms:
        found = _spent(_BOTH + form)
        assert found == eras.Spent(
            [("review", review), ("security", security)], None, None, None
        ), form


def test_verdicts_gives_a_figure_two_roles_share_under_both() -> None:
    assert _spent(_BOTH + "tokens 5") == eras.Spent([("both", 5)], None, None, None)
    assert _spent(_BOTH + "tokens 5 review, 6 securit") == eras.Spent(
        [("both", 5)], None, None, None
    )


def test_verdicts_gives_a_lone_role_its_figure_when_it_opens_the_detail() -> None:
    assert _spent("security clean · tokens 9") == eras.Spent(
        [("security", 9)], None, None, None
    )
    assert _spent("clean for review · tokens 9") == eras.Spent(
        [("both", 9)], None, None, None
    )


def test_verdicts_gives_a_role_named_with_no_figure_none() -> None:
    assert _spent("review clean · security clean · tokens unavailable") == eras.Spent(
        [("review", None), ("security", None)], None, None, None
    )
    assert _spent("review clean · tokens  7") == eras.Spent(
        [("review", None)], None, None, None
    )


def test_verdicts_reads_the_executor_the_model_and_the_effort() -> None:
    assert _spent(_MF_0095[0].partition("— ")[2]) == eras.Spent(
        [("security", 167263)], "claude", "default", "default"
    )
    assert _spent(
        "review clean · executor codex · model m · effort low · tokens 3"
    ) == (eras.Spent([("review", 3)], "codex", "m", "low"))


def test_verdicts_gives_none_for_a_line_of_todays_roles_and_another_event() -> None:
    assert _spent("conformance clean · open_blocking 0 · tokens 5") is None
    assert _spent("adversarial clean · tokens 5 · executor claude") is None
    assert _spent("review clean · tokens 5", "fix") is None
    assert _spent("") is None


def test_severities_reads_the_grade_of_each_old_severity_bullet() -> None:
    text = (
        "- **R1 — a**\n  - severity: High — why\n  - **severity:** `Low`\n"
        "- severity: —\n  severity: nit\n  - Severity: nit\n  - severity:   \n"
    )

    assert eras.severities(text) == ["high", "low", "unknown", "unknown"]


def test_severities_gives_an_empty_list_for_a_text_with_no_severity_bullet() -> None:
    assert eras.severities("") == []
    assert eras.severities("- **Priority:** high\n") == []


def test_category_reads_the_word_in_the_brackets_of_the_second_field() -> None:
    assert eras.category("medium · security (integrity) — why") == "integrity"
    assert eras.category("high · adversarial (Stability)") == "stability"
    assert eras.category("high · security — a (note)") is None


def test_category_gives_none_for_a_value_with_no_bracket() -> None:
    assert eras.category("medium · security — why") is None
    assert eras.category("medium") is None
    assert eras.category("") is None
    assert eras.category("high · security · (stability)") is None


def test_old_names_gives_the_old_paths_of_a_change_file() -> None:
    assert eras.old_names("0001-x", "conformance.md") == [
        "changes/0001-x/review.md",
        "findings/0001-x_review.md",
    ]
    assert eras.old_names("0001-x", "adversarial.md") == [
        "changes/0001-x/security.md",
        "findings/0001-x_security.md",
    ]
    assert eras.old_names("0001-x", "status_log.md") == [
        "findings/0001-x_status_log.md"
    ]
    assert eras.old_names("0001-x", "models.toml") == ["models/0001-x.toml"]


def test_old_names_gives_an_empty_list_for_a_name_of_no_old_form() -> None:
    assert eras.old_names("0001-x", "shadow-conformance.md") == []
    assert eras.old_names("0001-x", "review.md") == []
    assert eras.old_names("0001-x", "") == []


def test_old_change_names_the_change_an_old_findings_file_belongs_to() -> None:
    assert eras.old_change("0001-x_review.md") == "0001-x"
    assert eras.old_change("0001-x_security.md") == "0001-x"
    assert eras.old_change("0001-x_status_log.md") == "0001-x"
    assert eras.old_change("a_b_review.md") == "a_b"


def test_old_change_gives_none_for_a_file_name_of_no_old_layout() -> None:
    assert eras.old_change("shadow-conformance.md") is None
    assert eras.old_change("conformance.md") is None
    assert eras.old_change("_review.md") is None
    assert eras.old_change("0001-x_review.md.bak") is None
    assert eras.old_change("0001-x_diff.patch") is None
    assert eras.old_change("") is None


def test_refuted_reads_the_entries_under_refused() -> None:
    text = "- **R1 — a card**\n\n## Refused\n\n- a\n- b\n  - nested\n\n## Next\n- c\n"

    assert eras.refuted(text) == ["- a", "- b"]
    assert eras.refuted("## Refused (2)\n- a\n") == ["- a"]
    assert eras.refuted("## Refused") == []
    assert eras.refuted("## Refused\r\n- a\r\n") == ["- a"]
    assert eras.refuted("## Refused\n- a\x0c- b\n- c\n") == ["- a\x0c- b", "- c"]
    assert eras.refuted("## Refused\n- a ## x\n- b\n") == ["- a ## x", "- b"]


def test_refuted_gives_none_over_refuted_and_over_no_heading() -> None:
    assert eras.refuted("## Refuted\n- a\n") is None
    assert eras.refuted("") is None
    assert eras.refuted("### Refused\n- a\n") is None
    assert eras.refuted(" ## Refused\n- a\n") is None
