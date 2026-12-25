"""Command-line entry point for the Flashcard Quizzer.

Wires together deck loading (:mod:`utils.file_handler`), the quiz engine
(:mod:`quiz_engine`), terminal I/O (:mod:`ui`) and optional missed-term
history (:mod:`utils.history`) into a runnable CLI. All user-facing errors
(bad deck, bad history file, unwritable export path) are caught here and
reported as a single friendly line on stderr, never a raw traceback.

Example:
    $ python main.py --file data/glossary.json --mode adaptive --stats

Key classes/functions:
    * :func:`build_parser` -- construct the CLI argument parser.
    * :func:`export_csv` -- write the session summary to a CSV file.
    * :func:`main` -- run one full quiz session end-to-end.
"""

import argparse
import csv
import logging
import sys
from pathlib import Path

from quiz_engine import SessionStats, create_mode, run_quiz
from ui import ask_question, show_feedback, show_stats
from utils.file_handler import DeckError, load_flashcards
from utils.history import (
    HistoryError,
    load_missed,
    save_missed,
    update_missed,
)

DEFAULT_DECK = Path(__file__).resolve().parent / "data" / "glossary.json"
MODES = ["sequential", "random", "adaptive"]


def build_parser() -> argparse.ArgumentParser:
    """Create the command-line argument parser.

    Flag values are constrained wherever practical (``--mode`` and
    ``--log-level`` use ``choices``) so invalid input is rejected by
    ``argparse`` itself before any application code runs.

    Returns:
        A configured :class:`argparse.ArgumentParser` for the quizzer.
    """
    parser = argparse.ArgumentParser(
        description="Flashcard Quizzer - terminal flashcards from JSON decks."
    )
    parser.add_argument(
        "-f",
        "--file",
        default=str(DEFAULT_DECK),
        help="JSON deck to load (default: data/glossary.json)",
    )
    parser.add_argument(
        "-m",
        "--mode",
        choices=MODES,
        default="sequential",
        help="card selection strategy (default: sequential)",
    )
    parser.add_argument(
        "--stats",
        action="store_true",
        help="also print a per-term breakdown after the summary",
    )
    parser.add_argument("--export", help="write the session summary to CSV")
    parser.add_argument(
        "--history",
        help="JSON file remembering missed terms between sessions "
        "(adaptive mode asks them first)",
    )
    parser.add_argument(
        "--log-level",
        default="WARNING",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        help="logging verbosity (default: WARNING)",
    )
    return parser


def export_csv(path: str, stats: SessionStats) -> None:
    """Write the session summary as a one-row CSV file.

    Values are written through :mod:`csv`, which quotes fields as needed,
    so a term containing a comma, quote or newline cannot corrupt the file
    or escape into an unintended column.

    Args:
        path: Destination file path; any existing file is overwritten.
        stats: The session statistics to summarise.

    Raises:
        OSError: If ``path`` cannot be opened for writing (e.g. the parent
            directory does not exist, or permissions are insufficient).
    """
    with Path(path).open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(["total", "correct", "accuracy", "missed"])
        writer.writerow(
            [
                stats.total,
                stats.correct,
                f"{stats.accuracy:.1f}",
                "; ".join(stats.missed),
            ]
        )


def main(argv: list[str] | None = None) -> int:
    """Load a deck, play one quiz session, and report the results.

    All expected failure modes -- an unreadable or malformed deck, a
    corrupt history file, or an unwritable export path -- are caught and
    printed as a single ``Error: ...`` line on stderr rather than raising,
    so the CLI never exits via an unhandled traceback.

    Args:
        argv: Command-line arguments to parse, excluding the program name.
            Defaults to ``sys.argv[1:]`` (via ``argparse``) when ``None``.

    Returns:
        Process exit code: ``0`` on success (including a user-initiated
        ``exit``/Ctrl+C/EOF), ``2`` if the deck, history or export could
        not be loaded/written.
    """
    args = build_parser().parse_args(argv)
    logging.basicConfig(level=getattr(logging, args.log_level))
    try:
        cards = load_flashcards(args.file)
        previous = load_missed(args.history) if args.history else set()
        stats = run_quiz(
            cards,
            create_mode(args.mode),
            ask_question,
            show_feedback,
            previous,
        )
        if stats.interrupted:
            print("\nQuiz interrupted. Goodbye!")
        show_stats(stats, detailed=args.stats)
        if args.history:
            save_missed(
                args.history, update_missed(previous, stats.final_results)
            )
        if args.export:
            export_csv(args.export, stats)
    except (DeckError, HistoryError, OSError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
    logging.info("Completed quiz with %d attempts", stats.total)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
