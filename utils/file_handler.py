"""Strict JSON flashcard loading.

Loads a flashcard deck from a JSON file and validates its structure before
any other module sees it, so the rest of the application can trust that
every :class:`Flashcard` it receives has nonempty, unique ``front``/``back``
text. Malformed decks (bad JSON, wrong shape, missing fields, duplicate
terms) are rejected with a single, user-facing :class:`DeckError`.

Example:
    >>> from utils.file_handler import load_flashcards
    >>> cards = load_flashcards("data/glossary.json")
    >>> cards[0].front, cards[0].back
    ('API', 'Application Programming Interface')

Key classes/functions:
    * :class:`Flashcard` -- immutable, validated question-answer pair.
    * :class:`DeckError` -- raised for any unreadable or malformed deck.
    * :func:`load_flashcards` -- read and validate a deck file.
"""

import json
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Flashcard:
    """An immutable, validated question-answer pair.

    Instances are only created by :func:`load_flashcards`, which guarantees
    ``front`` and ``back`` are nonempty, whitespace-trimmed strings. Being
    frozen, a ``Flashcard`` is hashable and safe to share across quiz-mode
    strategies without risk of accidental mutation.

    Attributes:
        front: The prompt text shown to the user (e.g. a term).
        back: The expected answer text.

    Example:
        >>> card = Flashcard("API", "Application Programming Interface")
        >>> card.front
        'API'
    """

    front: str
    back: str


class DeckError(ValueError):
    """User-facing error for an unreadable or structurally invalid deck.

    Raised by :func:`load_flashcards` whenever the deck file cannot be
    read, is not valid JSON, or does not match the expected shape. The
    message is written to be shown to the end user as-is (see
    :func:`main.main`).
    """


def load_flashcards(path: str | Path) -> list[Flashcard]:
    """Load and validate a flashcard deck from a JSON file.

    Accepts either a bare JSON array of card objects, or an object with a
    ``"cards"`` key holding that array. Every card must be a JSON object
    with nonempty string ``front`` and ``back`` fields; surrounding
    whitespace is trimmed. Duplicate ``front`` values are rejected because
    downstream code (session statistics and missed-term history) keys data
    by ``front`` and would otherwise silently merge distinct cards.

    Args:
        path: Filesystem path to the deck's JSON file.

    Returns:
        The deck as a list of :class:`Flashcard`, in file order.

    Raises:
        DeckError: If the file cannot be opened or decoded as UTF-8, is not
            valid JSON, is not a nonempty list of cards (or an object
            wrapping one), any card is missing a nonempty ``front``/``back``
            string, or two cards share the same ``front`` text.

    Example:
        >>> load_flashcards("data/glossary.json")[0].front
        'API'
    """
    try:
        with Path(path).open(encoding="utf-8") as stream:
            data = json.load(stream)
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise DeckError(f"Cannot load flashcards from {path}: {exc}") from exc
    if isinstance(data, dict):
        data = data.get("cards")
    if not isinstance(data, list) or not data:
        raise DeckError("Deck must contain a nonempty list of cards.")
    cards = []
    seen_fronts: set[str] = set()
    for index, item in enumerate(data, 1):
        if not isinstance(item, dict) or any(
            not isinstance(item.get(field), str) or not item[field].strip()
            for field in ("front", "back")
        ):
            raise DeckError(
                f"Card {index} needs nonempty front and back text."
            )
        front = item["front"].strip()
        if front in seen_fronts:
            raise DeckError(f"Card {index} duplicates front text: {front!r}")
        seen_fronts.add(front)
        cards.append(Flashcard(front, item["back"].strip()))
    return cards
