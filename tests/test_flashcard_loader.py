"""Deck loading and validation tests."""

from pathlib import Path

import pytest

from utils.file_handler import DeckError, Flashcard, load_flashcards


def write(tmp_path: Path, content: str) -> Path:
    """Write ``content`` to a temporary deck file."""
    file = tmp_path / "deck.json"
    file.write_text(content, encoding="utf-8")
    return file


def test_load_valid_flashcards_array(tmp_path: Path) -> None:
    deck = write(tmp_path, '[{"front": "A", "back": "B"}]')
    assert load_flashcards(deck) == [Flashcard("A", "B")]


def test_load_valid_flashcards_object(tmp_path: Path) -> None:
    deck = write(tmp_path, '{"cards": [{"front": "A", "back": "B"}]}')
    assert load_flashcards(deck) == [Flashcard("A", "B")]


def test_load_strips_whitespace(tmp_path: Path) -> None:
    deck = write(tmp_path, '[{"front": " A ", "back": " B "}]')
    assert load_flashcards(deck) == [Flashcard("A", "B")]


@pytest.mark.parametrize("content", ["{", "", "[{'front': 'A'}]", "nope"])
def test_load_invalid_json(tmp_path: Path, content: str) -> None:
    with pytest.raises(DeckError, match="Cannot load flashcards"):
        load_flashcards(write(tmp_path, content))


@pytest.mark.parametrize(
    "content",
    [
        "[]",
        "{}",
        '{"cards": "x"}',
        "[4]",
        '[{"front": " ", "back": "B"}]',
        '[{"front": "A", "back": 5}]',
    ],
)
def test_load_invalid_structure(tmp_path: Path, content: str) -> None:
    with pytest.raises(DeckError):
        load_flashcards(write(tmp_path, content))


def test_load_missing_required_field(tmp_path: Path) -> None:
    deck = write(tmp_path, '[{"front": "A"}]')
    with pytest.raises(DeckError, match="Card 1"):
        load_flashcards(deck)


def test_missing_file(tmp_path: Path) -> None:
    with pytest.raises(DeckError, match="Cannot load flashcards"):
        load_flashcards(tmp_path / "missing.json")


def test_load_rejects_duplicate_front(tmp_path: Path) -> None:
    deck = write(
        tmp_path,
        '[{"front": "A", "back": "1"}, {"front": " A ", "back": "2"}]',
    )
    with pytest.raises(DeckError, match="Card 2 duplicates front text"):
        load_flashcards(deck)


def test_bundled_decks_are_valid() -> None:
    root = Path(__file__).resolve().parent.parent / "data"
    assert len(load_flashcards(root / "glossary.json")) == 10
    assert len(load_flashcards(root / "python_basics.json")) == 8
