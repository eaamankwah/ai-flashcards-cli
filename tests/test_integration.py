"""End-to-end CLI tests (input is simulated)."""

import builtins
import csv
import subprocess
import sys
from pathlib import Path

import pytest

from main import main

ROOT = Path(__file__).resolve().parent.parent
THREE_CARDS = (
    '[{"front": "1", "back": "ok"},'
    '{"front": "2", "back": "CPU"},'
    '{"front": "3", "back": "RAM"}]'
)


def feed(monkeypatch: pytest.MonkeyPatch, answers: list[str]) -> None:
    """Replace ``input`` with scripted answers; EOF when they run out."""
    replies = iter(answers)

    def fake_input(prompt: str = "") -> str:
        try:
            return next(replies)
        except StopIteration:
            raise EOFError from None

    monkeypatch.setattr(builtins, "input", fake_input)


def make_deck(tmp_path: Path, content: str = THREE_CARDS) -> str:
    deck = tmp_path / "deck.json"
    deck.write_text(content, encoding="utf-8")
    return str(deck)


def test_full_session(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    tmp_path: Path,
) -> None:
    """Three answers (1 wrong, 2 right) -> 66.7 % accuracy."""
    feed(monkeypatch, ["wrong", "cpu", "RAM"])
    assert main(["-f", make_deck(tmp_path), "--stats"]) == 0
    out = capsys.readouterr().out
    assert "Total Questions" in out
    assert "| 3" in out
    assert "66.7%" in out
    assert "Missed Terms" in out and "| 1" in out
    assert "Per-term breakdown" in out
    assert out.count("Correct!") == 2
    assert out.count("Incorrect") == 1


def test_adaptive_session_repeats_wrong_card(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    tmp_path: Path,
) -> None:
    feed(monkeypatch, ["bad", "cpu", "ram", "ok"])
    deck = make_deck(tmp_path)
    assert main(["-m", "adaptive", "-f", deck]) == 0
    out = capsys.readouterr().out
    assert "| 4" in out and "75.0%" in out


def test_history_makes_next_adaptive_session_start_with_missed_card(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    tmp_path: Path,
) -> None:
    deck, history = make_deck(tmp_path), str(tmp_path / "h.json")
    feed(monkeypatch, ["ok", "cpu", "nope", "exit"])
    main(["-f", deck, "--history", history])
    assert Path(history).read_text().strip() == '[\n  "3"\n]'

    prompts: list[str] = []

    def record(prompt: str = "") -> str:
        prompts.append(prompt)
        return "exit"

    monkeypatch.setattr(builtins, "input", record)
    main(["-m", "adaptive", "-f", deck, "--history", history])
    assert prompts[0].strip().startswith("3")
    capsys.readouterr()


def test_export(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    feed(monkeypatch, ["ok", "x", "exit"])
    out = tmp_path / "results.csv"
    assert main(["-f", make_deck(tmp_path), "--export", str(out)]) == 0
    rows = list(csv.reader(out.open(encoding="utf-8")))
    assert rows[0] == ["total", "correct", "accuracy", "missed"]
    assert rows[1] == ["2", "1", "50.0", "2"]


def test_export_to_unwritable_path_is_friendly(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    tmp_path: Path,
) -> None:
    feed(monkeypatch, ["exit"])
    bad = tmp_path / "no_such_dir" / "out.csv"
    assert main(["-f", make_deck(tmp_path), "--export", str(bad)]) == 2
    assert "Error:" in capsys.readouterr().err


@pytest.mark.parametrize("content", ["{", '[{"front": "A"}]', "[]"])
def test_bad_deck_prints_friendly_error(
    capsys: pytest.CaptureFixture[str], tmp_path: Path, content: str
) -> None:
    assert main(["-f", make_deck(tmp_path, content)]) == 2
    err = capsys.readouterr().err
    assert err.startswith("Error:")
    assert "Traceback" not in err


def test_missing_deck_prints_friendly_error(
    capsys: pytest.CaptureFixture[str], tmp_path: Path
) -> None:
    assert main(["-f", str(tmp_path / "absent.json")]) == 2
    assert "Error:" in capsys.readouterr().err


def test_corrupt_history_prints_friendly_error(
    capsys: pytest.CaptureFixture[str], tmp_path: Path
) -> None:
    history = tmp_path / "h.json"
    history.write_text("{")
    assert main(["-f", make_deck(tmp_path), "--history", str(history)]) == 2
    assert "Error:" in capsys.readouterr().err


def test_ctrl_c_exits_gracefully_with_partial_stats(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    tmp_path: Path,
) -> None:
    answers = iter(["ok"])

    def interrupt_after_one(prompt: str = "") -> str:
        try:
            return next(answers)
        except StopIteration:
            raise KeyboardInterrupt from None

    monkeypatch.setattr(builtins, "input", interrupt_after_one)
    assert main(["-f", make_deck(tmp_path)]) == 0
    out = capsys.readouterr().out
    assert "interrupted" in out
    assert "100.0%" in out


def test_default_deck_works_from_any_directory(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    tmp_path: Path,
) -> None:
    monkeypatch.chdir(tmp_path)
    feed(monkeypatch, ["exit"])
    assert main([]) == 0
    assert "Session Summary" in capsys.readouterr().out


def test_invalid_mode_flag_is_rejected_by_argparse() -> None:
    with pytest.raises(SystemExit) as exc:
        main(["-m", "bogus"])
    assert exc.value.code == 2


def test_help_lists_all_flags() -> None:
    result = subprocess.run(
        [sys.executable, "main.py", "--help"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0
    for flag in ("--file", "--mode", "--stats", "--export", "--history"):
        assert flag in result.stdout
