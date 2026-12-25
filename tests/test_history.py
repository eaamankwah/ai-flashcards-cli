"""Tests for the optional missed-term history."""

from pathlib import Path

import pytest

from utils.history import (
    HistoryError,
    load_missed,
    save_missed,
    update_missed,
)


def test_missing_history_file_means_no_history(tmp_path: Path) -> None:
    assert load_missed(tmp_path / "none.json") == set()


def test_save_and_load_round_trip(tmp_path: Path) -> None:
    file = tmp_path / "h.json"
    save_missed(file, {"b", "a"})
    assert load_missed(file) == {"a", "b"}


@pytest.mark.parametrize("content", ["{", '{"a": 1}', "[1, 2]"])
def test_invalid_history_is_rejected(tmp_path: Path, content: str) -> None:
    file = tmp_path / "h.json"
    file.write_text(content)
    with pytest.raises(HistoryError):
        load_missed(file)


def test_update_missed_merges_sessions() -> None:
    previous = {"old-still-wrong", "old-now-right", "untouched"}
    final = {
        "old-still-wrong": False,
        "old-now-right": True,
        "new-miss": False,
        "new-hit": True,
    }
    assert update_missed(previous, final) == {
        "old-still-wrong",
        "untouched",
        "new-miss",
    }
