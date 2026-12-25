"""Strategy, factory and session-loop tests."""

import random
from typing import Callable, Collection, Sequence

import pytest

from quiz_engine import (
    AdaptiveMode,
    QuizMode,
    RandomMode,
    SequentialMode,
    SessionStats,
    create_mode,
    is_correct,
    run_quiz,
)
from utils.file_handler import Flashcard

CARDS = [Flashcard("A", "one"), Flashcard("B", "two"), Flashcard("C", "three")]


def drain(
    mode: QuizMode,
    cards: Sequence[Flashcard] = CARDS,
    missed: Collection[str] = (),
) -> list[str]:
    """Return the fronts in the order a mode serves them."""
    mode.start(cards, missed)
    order = []
    while (card := mode.next_card()) is not None:
        order.append(card.front)
    return order


def scripted(replies: list[str]) -> tuple[Callable[[str], str], list[str]]:
    """Return an ``ask`` callable plus the list of fronts it was shown."""
    asked: list[str] = []
    answers = iter(replies)

    def ask(front: str) -> str:
        asked.append(front)
        return next(answers)

    return ask, asked


def silent(expected: str, correct: bool) -> None:
    """Feedback callback that prints nothing."""


@pytest.mark.parametrize(
    "name,cls",
    [
        ("sequential", SequentialMode),
        ("random", RandomMode),
        ("adaptive", AdaptiveMode),
        (" Adaptive ", AdaptiveMode),
    ],
)
def test_quiz_mode_factory(name: str, cls: type[QuizMode]) -> None:
    assert type(create_mode(name)) is cls


def test_factory_rejects_unknown_mode() -> None:
    with pytest.raises(ValueError, match="Unknown quiz mode"):
        create_mode("spaced")


def test_factory_rejects_non_string_name() -> None:
    with pytest.raises(ValueError, match="must be a string"):
        create_mode(None)  # type: ignore[arg-type]


def test_quiz_mode_is_abstract() -> None:
    with pytest.raises(TypeError):
        QuizMode()  # type: ignore[abstract]


def test_sequential_order() -> None:
    assert drain(SequentialMode()) == ["A", "B", "C"]


def test_random_keeps_all_cards_and_does_not_mutate_deck() -> None:
    deck = [Flashcard(str(n), "x") for n in range(10)]
    order = drain(RandomMode(random.Random(0)), deck)
    assert sorted(order) == sorted(card.front for card in deck)
    assert order != [card.front for card in deck]
    assert [card.front for card in deck] == [str(n) for n in range(10)]


def test_adaptive_asks_previously_missed_first() -> None:
    assert drain(AdaptiveMode(), missed={"C"}) == ["C", "A", "B"]


def test_adaptive_mode_behavior() -> None:
    """A wrong answer comes back two cards later; a right one does not."""
    ask, asked = scripted(["wrong", "two", "three", "one"])
    stats = run_quiz(CARDS, AdaptiveMode(), ask, silent)
    assert asked == ["A", "B", "C", "A"]
    assert stats.total == 4
    assert stats.correct == 3
    assert stats.missed == ["A"]


def test_adaptive_retries_are_bounded() -> None:
    ask, asked = scripted(["no"] * 10)
    stats = run_quiz(CARDS[:1], AdaptiveMode(), ask, silent)
    assert asked == ["A", "A", "A"]  # first try + 2 retries
    assert stats.accuracy == 0


def test_adaptive_without_mistakes_asks_each_card_once() -> None:
    ask, asked = scripted(["one", "two", "three"])
    stats = run_quiz(CARDS, AdaptiveMode(), ask, silent)
    assert asked == ["A", "B", "C"]
    assert stats.accuracy == 100


def test_adaptive_uses_history_passed_to_run_quiz() -> None:
    ask, asked = scripted(["three", "one", "two"])
    run_quiz(CARDS, AdaptiveMode(), ask, silent, missed={"C"})
    assert asked == ["C", "A", "B"]


def test_adaptive_negative_settings_are_clamped() -> None:
    ask, asked = scripted(["no", "no"])
    mode = AdaptiveMode(retry_gap=-5, max_retries=-1)
    run_quiz(CARDS[:1], mode, ask, silent)
    assert asked == ["A"]


def test_engine_accepts_any_strategy() -> None:
    """A new mode needs no change to the engine (open/closed principle)."""

    class ReverseMode(QuizMode):
        def __init__(self) -> None:
            self.queue: list[Flashcard] = []

        def start(
            self, cards: Sequence[Flashcard], missed: Collection[str] = ()
        ) -> None:
            self.queue = list(reversed(cards))

        def next_card(self) -> Flashcard | None:
            return self.queue.pop(0) if self.queue else None

    ask, asked = scripted(["x", "x", "x"])
    run_quiz(CARDS, ReverseMode(), ask, silent)
    assert asked == ["C", "B", "A"]


def test_case_insensitive_and_whitespace_tolerant() -> None:
    ask, _ = scripted([" ONE "])
    stats = run_quiz(CARDS[:1], SequentialMode(), ask, silent)
    assert stats.accuracy == 100


def test_is_correct() -> None:
    assert is_correct("  Hello ", "hello")
    assert not is_correct("helo", "hello")


def test_exit_ends_session_and_keeps_stats() -> None:
    ask, _ = scripted(["one", " EXIT "])
    stats = run_quiz(CARDS, SequentialMode(), ask, silent)
    assert stats.total == 1
    assert not stats.interrupted


def test_exit_first_gives_zero_accuracy() -> None:
    ask, _ = scripted(["exit"])
    stats = run_quiz(CARDS, SequentialMode(), ask, silent)
    assert stats.total == 0
    assert stats.accuracy == 0.0


@pytest.mark.parametrize("error", [KeyboardInterrupt, EOFError])
def test_interrupt_returns_partial_stats(error: type[BaseException]) -> None:
    calls = iter(["one"])

    def ask(front: str) -> str:
        try:
            return next(calls)
        except StopIteration:
            raise error from None

    stats = run_quiz(CARDS, SequentialMode(), ask, silent)
    assert stats.interrupted
    assert stats.total == 1


def test_feedback_receives_expected_answer_and_result() -> None:
    seen: list[tuple[str, bool]] = []
    ask, _ = scripted(["one", "bad"])
    run_quiz(
        CARDS[:2],
        SequentialMode(),
        ask,
        lambda expected, ok: seen.append((expected, ok)),
    )
    assert seen == [("one", True), ("two", False)]


def test_session_stats_properties() -> None:
    stats = SessionStats()
    stats.record("A", False)
    stats.record("A", True)
    stats.record("B", True)
    assert (stats.total, stats.correct) == (3, 2)
    assert stats.accuracy == pytest.approx(66.666, abs=0.01)
    assert stats.missed == ["A"]
    assert stats.final_results == {"A": True, "B": True}
