"""Terminal presentation helpers.

Pure input/output functions used by :func:`main.main` to run an
interactive quiz in the terminal: prompting for an answer, colouring
correct/incorrect feedback, and rendering the end-of-session summary as a
plain-text table. Nothing here touches quiz logic or file I/O, so it can
be swapped out (e.g. for a GUI) without changing :mod:`quiz_engine`.

Example:
    >>> from quiz_engine import SessionStats
    >>> stats = SessionStats()
    >>> stats.record("API", True)
    >>> show_stats(stats)  # doctest: +SKIP

Key classes/functions:
    * :func:`ask_question` -- prompt for an answer.
    * :func:`show_feedback` -- print colour-coded correct/incorrect output.
    * :func:`format_table` -- render rows as a ruled plain-text table.
    * :func:`show_stats` -- print the full session summary.
"""

from typing import Sequence

from quiz_engine import SessionStats

GREEN = "\033[32m"
RED = "\033[31m"
RESET = "\033[0m"


def ask_question(front: str) -> str:
    """Prompt the user for the answer to a flashcard.

    Args:
        front: The card's prompt text to display.

    Returns:
        str: The raw text the user typed, unmodified (trimming and
        case-normalisation are :func:`quiz_engine.is_correct`'s job).

    Raises:
        EOFError: If input is closed (e.g. piped input runs out).
        KeyboardInterrupt: If the user presses Ctrl+C. Both propagate to
            the caller uncaught; :func:`quiz_engine.run_quiz` treats
            either as "end the session early".
    """
    return input(f"\n{front}: ")


def show_feedback(expected: str, correct: bool) -> None:
    """Print green 'Correct!' or red 'Incorrect' feedback.

    Args:
        expected: The card's correct answer, shown only when ``correct``
            is ``False``.
        correct: Whether the user's answer was judged correct.
    """
    if correct:
        print(f"{GREEN}Correct!{RESET}")
    else:
        print(f"{RED}Incorrect. Answer: {expected}{RESET}")


def format_table(rows: Sequence[Sequence[str]]) -> str:
    """Render rows as a plain-text table with a ruled header row.

    The first row is treated as the header and underlined with a rule;
    column widths are derived from the longest cell in each column.

    Args:
        rows: Table rows, header first. Every row must have the same
            number of columns.

    Returns:
        The rendered table as a single multi-line string.

    Raises:
        ValueError: If ``rows`` is empty, or rows have inconsistent
            column counts (both indicate a programming error upstream
            rather than bad user input, since callers build these rows
            internally).

    Example:
        >>> print(format_table([("Metric", "Value"), ("Total", "3")]))
        +--------+-------+
        | Metric | Value |
        +--------+-------+
        | Total  | 3     |
        +--------+-------+
    """
    if not rows:
        raise ValueError("format_table requires at least a header row.")
    width = len(rows[0])
    if any(len(row) != width for row in rows):
        raise ValueError("format_table requires rows of equal length.")
    widths = [max(len(row[i]) for row in rows) for i in range(width)]
    rule = "+" + "+".join("-" * (w + 2) for w in widths) + "+"
    lines = [rule]
    for number, row in enumerate(rows):
        cells = (cell.ljust(w) for cell, w in zip(row, widths))
        lines.append("| " + " | ".join(cells) + " |")
        if number == 0:
            lines.append(rule)
    lines.append(rule)
    return "\n".join(lines)


def show_stats(stats: SessionStats, detailed: bool = False) -> None:
    """Print the session summary, and optionally a per-term breakdown.

    Args:
        stats: The completed (or partial, if interrupted) session stats.
        detailed: If ``True``, also print a table of attempts/correct
            counts for every term that was asked.
    """
    summary = [
        ("Metric", "Value"),
        ("Total Questions", str(stats.total)),
        ("Accuracy %", f"{stats.accuracy:.1f}%"),
    ]
    for number, term in enumerate(stats.missed or ["None"]):
        summary.append(("Missed Terms" if number == 0 else "", term))
    print("\nSession Summary")
    print(format_table(summary))
    if detailed and stats.results:
        rows = [("Term", "Attempts", "Correct")]
        for term, attempts in stats.results.items():
            rows.append((term, str(len(attempts)), str(sum(attempts))))
        print("\nPer-term breakdown")
        print(format_table(rows))
