"""Quiz engine: card-selection strategies, mode factory, session loop.

The Strategy pattern is used for one thing only: deciding *which card is
asked next*. The session loop in :func:`run_quiz` talks exclusively to the
:class:`QuizMode` interface and never inspects a concrete strategy class,
so a new mode can be added without touching the loop (open/closed
principle).

Example:
    >>> from utils.file_handler import Flashcard
    >>> cards = [Flashcard("API", "Application Programming Interface")]
    >>> mode = create_mode("sequential")
    >>> stats = run_quiz(
    ...     cards, mode,
    ...     ask=lambda front: "Application Programming Interface",
    ...     tell=lambda expected, correct: None,
    ... )
    >>> stats.accuracy
    100.0

Key classes/functions:
    * :class:`QuizMode` -- strategy interface for card selection.
    * :class:`SequentialMode`, :class:`RandomMode`, :class:`AdaptiveMode`
      -- concrete strategies.
    * :func:`create_mode` -- factory that builds a strategy by name.
    * :class:`SessionStats` -- records every attempt of a session.
    * :func:`run_quiz` -- plays one session end-to-end.
"""

import random
from abc import ABC, abstractmethod
from collections import deque
from dataclasses import dataclass, field
from typing import Callable, Collection, Sequence

from utils.file_handler import Flashcard

EXIT_COMMAND = "exit"
ADAPTIVE_RETRY_GAP = 2
ADAPTIVE_MAX_RETRIES = 2


class QuizMode(ABC):
    """Strategy interface: choose the next card of a session.

    Use this as the base class for any new card-selection strategy (e.g.
    spaced repetition). Implementations only need to decide *order*;
    :func:`run_quiz` handles asking, scoring and reporting.
    """

    @abstractmethod
    def start(
        self, cards: Sequence[Flashcard], missed: Collection[str] = ()
    ) -> None:
        """Prepare a new session over ``cards``.

        Args:
            cards: The deck to quiz, in its original (file) order. Must not
                be mutated by implementations.
            missed: Terms (card fronts) missed in earlier sessions, as
                loaded by :func:`utils.history.load_missed`. Strategies
                that don't use history may ignore this.
        """

    @abstractmethod
    def next_card(self) -> Flashcard | None:
        """Return the next card to ask, or ``None`` when the session is over.

        Returns:
            The next :class:`Flashcard` to present, or ``None`` if no cards
            remain.
        """

    def record_result(self, card: Flashcard, correct: bool) -> None:
        """Receive feedback on an answer. Default: ignore it.

        Args:
            card: The card that was just answered.
            correct: Whether the answer was judged correct.
        """


class SequentialMode(QuizMode):
    """Serve cards 1..N in deck order.

    Use this for predictable, repeatable study sessions (e.g. reviewing a
    deck front-to-back for the first time).

    Example:
        >>> mode = SequentialMode()
        >>> mode.start([Flashcard("A", "1"), Flashcard("B", "2")])
        >>> mode.next_card().front
        'A'
    """

    def __init__(self) -> None:
        """Create a mode with an empty queue."""
        self._queue: deque[Flashcard] = deque()

    def start(
        self, cards: Sequence[Flashcard], missed: Collection[str] = ()
    ) -> None:
        """Queue the deck in its original order.

        Args:
            cards: The deck to quiz, in file order.
            missed: Ignored; sequential mode does not use history.
        """
        self._queue = deque(cards)

    def next_card(self) -> Flashcard | None:
        """Pop the next card in deck order.

        Returns:
            The next :class:`Flashcard`, or ``None`` once the deck is
            exhausted.
        """
        return self._queue.popleft() if self._queue else None


class RandomMode(QuizMode):
    """Serve the deck in shuffled order.

    Use this to avoid the user memorising positional order instead of the
    material itself.

    Example:
        >>> mode = RandomMode(random.Random(0))
        >>> mode.start([Flashcard("A", "1"), Flashcard("B", "2")])
    """

    def __init__(self, rng: random.Random | None = None) -> None:
        """Create a mode.

        Args:
            rng: Source of randomness. Pass a seeded ``random.Random`` for
                reproducible shuffles (e.g. in tests); defaults to a
                fresh, unseeded generator.
        """
        self._rng = rng or random.Random()
        self._queue: deque[Flashcard] = deque()

    def start(
        self, cards: Sequence[Flashcard], missed: Collection[str] = ()
    ) -> None:
        """Queue a shuffled copy of the deck.

        Args:
            cards: The deck to quiz. A copy is shuffled; ``cards`` itself
                is never mutated.
            missed: Ignored; random mode does not use history.
        """
        shuffled = list(cards)
        self._rng.shuffle(shuffled)
        self._queue = deque(shuffled)

    def next_card(self) -> Flashcard | None:
        """Pop the next card of the shuffled deck.

        Returns:
            The next :class:`Flashcard`, or ``None`` once exhausted.
        """
        return self._queue.popleft() if self._queue else None


class AdaptiveMode(QuizMode):
    """Prioritise cards the user gets wrong.

    * Cards missed in earlier sessions (per ``missed`` passed to
      :meth:`start`) are asked first.
    * A card answered wrongly is re-queued ``retry_gap`` positions later,
      at most ``max_retries`` times, so the session always terminates.

    Use this for spaced-practice study, where weak terms should come up
    more often than ones already mastered.

    Attributes:
        Constants: :data:`ADAPTIVE_RETRY_GAP` and
            :data:`ADAPTIVE_MAX_RETRIES` are the module-level defaults for
            ``retry_gap`` and ``max_retries`` respectively; pass explicit
            values to override them per instance.

    Example:
        >>> mode = AdaptiveMode(retry_gap=1, max_retries=1)
        >>> mode.start([Flashcard("A", "1")], missed={"A"})
        >>> mode.next_card().front
        'A'
    """

    def __init__(
        self,
        retry_gap: int = ADAPTIVE_RETRY_GAP,
        max_retries: int = ADAPTIVE_MAX_RETRIES,
    ) -> None:
        """Configure how soon and how often a wrong card comes back.

        Negative values are clamped to zero rather than rejected, since a
        negative gap/retry count has an obvious, harmless interpretation
        ("immediately" / "never") and there is no ambiguity worth failing
        the whole quiz over.

        Args:
            retry_gap: Number of other cards to serve before a missed card
                reappears. Clamped to ``>= 0``.
            max_retries: Maximum number of times a single card is
                re-queued after a wrong answer. Clamped to ``>= 0``.
        """
        self._retry_gap = max(0, retry_gap)
        self._max_retries = max(0, max_retries)
        self._queue: deque[Flashcard] = deque()
        self._retries: dict[str, int] = {}

    def start(
        self, cards: Sequence[Flashcard], missed: Collection[str] = ()
    ) -> None:
        """Queue previously missed cards first, then the rest in order.

        Args:
            cards: The deck to quiz, in file order.
            missed: Terms (card fronts) missed in earlier sessions; cards
                matching these are moved to the front of the queue.
        """
        self._retries = {}
        weak = [card for card in cards if card.front in missed]
        rest = [card for card in cards if card.front not in missed]
        self._queue = deque(weak + rest)

    def next_card(self) -> Flashcard | None:
        """Pop the next card, which may be a re-queued wrong answer.

        Returns:
            The next :class:`Flashcard`, or ``None`` once exhausted.
        """
        return self._queue.popleft() if self._queue else None

    def record_result(self, card: Flashcard, correct: bool) -> None:
        """Re-queue a wrongly answered card while retries remain.

        Args:
            card: The card that was just answered.
            correct: Whether the answer was judged correct. Correct
                answers are not re-queued and retry counts are left as-is.
        """
        if correct:
            return
        used = self._retries.get(card.front, 0)
        if used >= self._max_retries:
            return
        self._retries[card.front] = used + 1
        self._queue.insert(min(self._retry_gap, len(self._queue)), card)


def create_mode(name: str) -> QuizMode:
    """Build the quiz-mode strategy registered under ``name``.

    Args:
        name: Mode name, matched case- and whitespace-insensitively (e.g.
            ``" Adaptive "`` matches ``"adaptive"``). One of
            ``"sequential"``, ``"random"``, ``"adaptive"``.

    Returns:
        A freshly constructed :class:`QuizMode` of the requested kind.

    Raises:
        ValueError: If ``name`` is not a string, or does not match a known
            mode.

    Example:
        >>> type(create_mode("adaptive")).__name__
        'AdaptiveMode'
    """
    if not isinstance(name, str):
        raise ValueError(f"Quiz mode name must be a string, got {name!r}")
    modes: dict[str, Callable[[], QuizMode]] = {
        "sequential": SequentialMode,
        "random": RandomMode,
        "adaptive": AdaptiveMode,
    }
    try:
        return modes[name.strip().lower()]()
    except KeyError as exc:
        raise ValueError(f"Unknown quiz mode: {name}") from exc


@dataclass
class SessionStats:
    """Every attempt of a session, keyed by card front.

    Use this to accumulate results while a quiz runs (via :meth:`record`)
    and to derive summary metrics afterward for display or export.

    Attributes:
        results: Maps each asked card's ``front`` to the list of
            correct/incorrect outcomes it received, in attempt order
            (adaptive mode may record more than one attempt per term).
        interrupted: ``True`` if the session ended early because the user
            pressed Ctrl+C or sent EOF, rather than finishing the deck or
            typing ``exit``.

    Example:
        >>> stats = SessionStats()
        >>> stats.record("API", True)
        >>> stats.total, stats.correct
        (1, 1)
    """

    results: dict[str, list[bool]] = field(default_factory=dict)
    interrupted: bool = False

    def record(self, term: str, correct: bool) -> None:
        """Store the outcome of one attempt.

        Args:
            term: The card's ``front`` text.
            correct: Whether the attempt was judged correct.
        """
        self.results.setdefault(term, []).append(correct)

    @property
    def total(self) -> int:
        """int: Number of questions asked, retries included."""
        return sum(len(attempts) for attempts in self.results.values())

    @property
    def correct(self) -> int:
        """int: Number of correct answers across all attempts."""
        return sum(sum(attempts) for attempts in self.results.values())

    @property
    def accuracy(self) -> float:
        """float: Percentage answered correctly (0 if none asked)."""
        return 100 * self.correct / self.total if self.total else 0.0

    @property
    def missed(self) -> list[str]:
        """list[str]: Terms answered wrongly at least once, sorted."""
        return sorted(t for t, a in self.results.items() if not all(a))

    @property
    def final_results(self) -> dict[str, bool]:
        """dict[str, bool]: Outcome of the last attempt for every term."""
        return {term: att[-1] for term, att in self.results.items()}


def is_correct(answer: str, expected: str) -> bool:
    """Compare an answer to the expected text, ignoring case and spacing.

    Args:
        answer: The text the user typed.
        expected: The card's ``back`` text to compare against.

    Returns:
        ``True`` if the trimmed, case-folded strings are equal.
    """
    return answer.strip().casefold() == expected.strip().casefold()


def run_quiz(
    cards: Sequence[Flashcard],
    mode: QuizMode,
    ask: Callable[[str], str],
    tell: Callable[[str, bool], None],
    missed: Collection[str] | None = None,
) -> SessionStats:
    """Play one quiz session using the given card-selection strategy.

    Typing ``exit`` (any case/whitespace), pressing Ctrl+C or sending EOF
    ends the session cleanly; the statistics gathered up to that point are
    still returned rather than lost. An empty ``cards`` sequence is a valid
    no-op: the loop exits immediately and an empty :class:`SessionStats` is
    returned.

    Args:
        cards: The deck to quiz. Never mutated by this function (though a
            strategy's own copy, e.g. in :class:`RandomMode`, is shuffled).
        mode: The card-selection strategy controlling play order.
        ask: Callback that shows a card's front and returns the user's
            typed answer. May raise ``KeyboardInterrupt``/``EOFError`` to
            end the session early.
        tell: Callback that reports feedback as ``(expected_answer,
            was_correct)`` after each attempt.
        missed: Terms missed in earlier sessions, passed through to
            ``mode.start`` for strategies that use history (e.g.
            :class:`AdaptiveMode`). Defaults to no history.

    Returns:
        The :class:`SessionStats` accumulated during play.

    Example:
        >>> from utils.file_handler import Flashcard
        >>> run_quiz(
        ...     [Flashcard("A", "1")], SequentialMode(),
        ...     ask=lambda front: "1", tell=lambda e, c: None,
        ... ).accuracy
        100.0
    """
    stats = SessionStats()
    mode.start(cards, missed or ())
    while (card := mode.next_card()) is not None:
        try:
            answer = ask(card.front)
        except (KeyboardInterrupt, EOFError):
            stats.interrupted = True
            break
        if answer.strip().casefold() == EXIT_COMMAND:
            break
        correct = is_correct(answer, card.back)
        stats.record(card.front, correct)
        mode.record_result(card, correct)
        tell(card.back, correct)
    return stats
