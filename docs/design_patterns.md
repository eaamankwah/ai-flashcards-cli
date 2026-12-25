# Applied design patterns

## Strategy (quiz modes only)
`QuizMode` (abstract base class) defines the one decision that differs
between modes - *which card comes next*:

* `start(cards, missed)` prepares a session,
* `next_card()` returns the next card or `None`,
* `record_result(card, correct)` lets a strategy react to an answer
  (default: ignore it).

`SequentialMode`, `RandomMode` and `AdaptiveMode` implement it. `run_quiz`
only talks to this interface: it never uses `isinstance` or mode names, so a
new mode (e.g. spaced repetition) is one new class plus one factory entry.
`tests/test_quiz_modes.py::test_engine_accepts_any_strategy` proves this by
plugging in a `ReverseMode` that the engine has never seen.

## Factory
`create_mode(name)` maps the CLI mode name to a strategy instance and raises
`ValueError` for unknown names. It is a plain function, as requested by the
project (Strategy + Factory); no other pattern is used.

## Separation of concerns
| Module | Responsibility |
|--------|----------------|
| `utils/file_handler.py` | parse + validate decks |
| `utils/history.py` | persist missed terms |
| `quiz_engine.py` | strategies, factory, session loop, statistics |
| `ui.py` | all printing and prompting |
| `main.py` | argparse, wiring, exit codes, CSV export |
