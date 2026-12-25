"""Terminal output tests."""

import builtins

import pytest

from quiz_engine import SessionStats
from ui import ask_question, format_table, show_feedback, show_stats


def test_feedback_is_green_when_correct(
    capsys: pytest.CaptureFixture[str],
) -> None:
    show_feedback("x", True)
    assert "\033[32mCorrect!" in capsys.readouterr().out


def test_feedback_is_red_and_reveals_answer(
    capsys: pytest.CaptureFixture[str],
) -> None:
    show_feedback("Secure Shell", False)
    out = capsys.readouterr().out
    assert "\033[31m" in out
    assert "Secure Shell" in out


def test_ask_question_shows_front(monkeypatch: pytest.MonkeyPatch) -> None:
    prompts: list[str] = []

    def fake_input(prompt: str) -> str:
        prompts.append(prompt)
        return "answer"

    monkeypatch.setattr(builtins, "input", fake_input)
    assert ask_question("CPU") == "answer"
    assert "CPU" in prompts[0]


def test_format_table_aligns_columns() -> None:
    table = format_table([("a", "bb"), ("ccc", "d")]).splitlines()
    assert len({len(line) for line in table}) == 1
    assert table[0].startswith("+") and "ccc" in table[3]


def test_format_table_rejects_empty_rows() -> None:
    with pytest.raises(ValueError, match="at least a header row"):
        format_table([])


def test_format_table_rejects_jagged_rows() -> None:
    with pytest.raises(ValueError, match="rows of equal length"):
        format_table([("a", "b"), ("c",)])


def make_stats() -> SessionStats:
    stats = SessionStats()
    stats.record("DNS", False)
    stats.record("CPU", True)
    return stats


def test_summary_table(capsys: pytest.CaptureFixture[str]) -> None:
    show_stats(make_stats())
    out = capsys.readouterr().out
    assert "Total Questions" in out and "| 2" in out
    assert "50.0%" in out
    assert "DNS" in out
    assert "Per-term breakdown" not in out


def test_detailed_stats_flag(capsys: pytest.CaptureFixture[str]) -> None:
    show_stats(make_stats(), detailed=True)
    assert "Per-term breakdown" in capsys.readouterr().out


def test_summary_without_misses(capsys: pytest.CaptureFixture[str]) -> None:
    show_stats(SessionStats())
    out = capsys.readouterr().out
    assert "None" in out and "0.0%" in out
