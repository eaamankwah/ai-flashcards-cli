"""Persistence of missed terms between sessions (optional feature).

Adaptive mode can prioritise terms the user got wrong in a *previous* run.
This module reads and writes the small JSON file that remembers those
terms, and merges a session's results back into that history.

Example:
    >>> from utils.history import load_missed, save_missed, update_missed
    >>> missed = load_missed("history.json")  # doctest: +SKIP
    >>> # ... run a quiz session, collect SessionStats.final_results ...
    >>> save_missed(  # doctest: +SKIP
    ...     "history.json", update_missed(missed, {"API": True})
    ... )

Key classes/functions:
    * :class:`HistoryError` -- raised for an unreadable or malformed file.
    * :func:`load_missed` -- read the stored set of missed terms.
    * :func:`save_missed` -- write a set of missed terms back to disk.
    * :func:`update_missed` -- merge one session's results into a history.
"""

import json
from pathlib import Path
from typing import Collection, Mapping


class HistoryError(ValueError):
    """User-facing error for an unreadable or invalid history file.

    Raised by :func:`load_missed` when the file exists but cannot be read
    as UTF-8 JSON, or does not hold the expected list of term strings. The
    message is written to be shown to the end user as-is.
    """


def load_missed(path: str | Path) -> set[str]:
    """Load the set of previously missed terms.

    A missing file is treated as "no history yet" rather than an error,
    since history is an optional, opt-in feature -- the first run with
    ``--history`` should succeed with an empty set, not fail.

    Args:
        path: Filesystem path to the history JSON file.

    Returns:
        The stored terms as a set of strings, or an empty set if ``path``
        does not exist.

    Raises:
        HistoryError: If the file exists but cannot be decoded as UTF-8
            JSON, is not a JSON list, contains a non-string entry, or
            contains an empty/whitespace-only term.

    Example:
        >>> load_missed("does-not-exist.json")
        set()
    """
    file = Path(path)
    if not file.exists():
        return set()
    try:
        data = json.loads(file.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise HistoryError(f"Cannot read history {path}: {exc}") from exc
    if not isinstance(data, list) or not all(
        isinstance(term, str) and term.strip() for term in data
    ):
        raise HistoryError(
            f"History {path} must be a JSON list of nonempty terms."
        )
    return set(data)


def save_missed(path: str | Path, missed: Collection[str]) -> None:
    """Write missed terms to disk as a sorted JSON list.

    Args:
        path: Filesystem path to write. Any existing file is overwritten.
        missed: The terms to persist; order does not matter, the file is
            always written sorted for a stable, diffable format.

    Raises:
        OSError: If the file cannot be written (e.g. the parent directory
            does not exist, or the path is not writable).
    """
    Path(path).write_text(
        json.dumps(sorted(missed), indent=2) + "\n", encoding="utf-8"
    )


def update_missed(
    previous: Collection[str], final_results: Mapping[str, bool]
) -> set[str]:
    """Merge one session's results into the missed-term history.

    Terms whose last attempt this session was wrong are added (or kept);
    terms whose last attempt was right are forgiven and dropped; terms not
    asked this session are carried over unchanged.

    Args:
        previous: Terms considered missed before this session started.
        final_results: Mapping of term to whether its *last* attempt this
            session was correct, e.g. :attr:`quiz_engine.SessionStats.
            final_results`.

    Returns:
        The updated set of missed terms to persist with :func:`save_missed`.

    Example:
        >>> update_missed({"API"}, {"API": True, "DNS": False})
        {'DNS'}
    """
    kept = {term for term in previous if term not in final_results}
    return kept | {term for term, ok in final_results.items() if not ok}
