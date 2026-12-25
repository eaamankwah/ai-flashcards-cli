# AI-Assisted Development Project Report

**Student Name:** Edward Amankwah
**Project Title:** The Flashcard Quizzer - production-ready CLI
**Date:** 16 October 2026

## Executive Summary

The Flashcard Quizzer is a terminal application that helps new hires memorize terms such as server acronyms. It loads a JSON deck, shows the front of each card, accepts a typed answer, compares it case-insensitively with the back, and gives immediate green or red feedback. A summary table reports total questions, accuracy percentage and the terms missed.

Three quiz modes are available: sequential, random and adaptive. Beyond the core brief it offers a per-term statistics table (`--stats`), CSV export, configurable logging, and an optional history file so adaptive mode can ask previously missed terms first.

The code was generated with ChatGPT and then reviewed and refined in a second pass with Claude. The review ran every quality tool, reproduced each defect, and fixed it by revising the instruction given to the AI rather than hand-patching. The final project has 70 passing tests, 99% coverage, and clean black, isort, flake8 and mypy runs.

## Project Overview

### Problem Statement
New hires must memorize vocabulary. The tool must run in a terminal, read JSON, offer different quiz modes, and stay clean enough to extend later.

### Solution Approach
Python 3.10+, the standard library only, pip and venv. Deck loading, quiz logic, presentation and orchestration live in separate modules. Both accepted deck shapes (a JSON array, or an object with a `cards` array) are normalized into one frozen `Flashcard` dataclass. Invalid input raises `DeckError`, which the entry point converts into a friendly message and exit code 2.

### Final Features
- [x] JSON loading with validation (array and object formats)
- [x] Quiz loop with case-insensitive matching and colored feedback
- [x] Sequential, random and adaptive modes (Strategy + Factory)
- [x] Summary table, `--stats` per-term table, graceful `exit` / Ctrl+C
- [x] CSV export, logging, persistent missed-term history

## AI Collaboration Experience

### AI Tools Used
- [x] Claude (review, refactor, tests, documentation)
- [ ] GitHub Copilot
- [x] ChatGPT (initial generation)
- [ ] Other

### Collaboration Workflow
Requirements were decomposed into four prompts: data layer, engine, CLI, verification. Each output was checked against the project checklist, executed, and then tested. Defects were turned into sharper prompts ("the engine must not know any concrete mode") instead of manual edits. The full record is in `docs/ai_edit_log.md`.

### Most Valuable AI Interactions

#### Example 1: Strategy leak
**Context:** The engine had to remain open to new modes.
**AI Prompt:** Review the engine against the Strategy requirement.
**AI Response:** The first version used `isinstance(mode, AdaptiveMode)` inside the session loop.
**Your Changes:** The interface became `start`, `next_card` and `record_result`; retry logic moved into the adaptive class.
**Outcome:** A test plugs in a mode the engine has never seen, and it works unchanged.

#### Example 2: Adaptive behavior
**Context:** Adaptive mode must prioritize mistakes.
**AI Prompt:** Make wrong answers return soon, without endless loops.
**AI Response:** One retry appended to the end of the deck; the history input was unreachable from the CLI.
**Your Changes:** Wrong cards return two positions later, at most twice; `--history` persists missed terms.
**Outcome:** Tests assert the exact asked order and the retry bound.

#### Example 3: Quality gates
**Context:** The first submission reported the tools as "not run".
**AI Prompt:** Run pytest, coverage, black, flake8 and mypy.
**AI Response:** 17 flake8 errors, 7 files to reformat, 1 mypy error.
**Your Changes:** Added shared 79-column configuration and fixed the typing.
**Outcome:** All tools pass; evidence is in `docs/quality_report.txt`.

#### Example 4: Fragile tests
**Context:** Tests must pass anywhere.
**AI Prompt:** Run the suite from another directory.
**AI Response:** Two tests failed because the default deck path was relative.
**Your Changes:** The path is resolved from `__file__`.
**Outcome:** A regression test changes directory and still runs.

### Challenges with AI Collaboration
The AI produced plausible code that satisfied the tests yet missed the intent: a Strategy pattern that leaked, a flag that did nothing, and a feature that could not be reached. It also wrote placeholder test helpers in one draft, caught before execution. Documentation tended to overstate: claims had to be tied to commands that were actually run.

## Software Engineering Practices

### Code Quality Measures
- [x] Code formatting (black, isort at 79 columns)
- [x] Linting (flake8) and mypy with `disallow_untyped_defs`
- [x] Type hints on every function, tests included
- [x] Docstrings on modules, classes and public functions
- [x] Error handling at the command boundary

### Testing Strategy
Seventy tests (54 test functions plus parametrized cases) cover loader validation, the factory, every strategy, session statistics, UI output, history persistence and end-to-end CLI runs with simulated input. Edge cases include empty decks, wrong types, corrupt history, unwritable export paths, EOF, Ctrl+C, and the input-validation branches added during the docstring pass (a non-string mode name, malformed table rows, duplicate deck fronts). Branch coverage is enabled and totals 99%; the only uncovered line is the `__main__` guard. Required tests such as `test_quiz_mode_factory`, `test_adaptive_mode_behavior` and `test_full_session` are present under their specified names.

### Design Patterns Used
- **Strategy:** `QuizMode` with three implementations that differ only in how the next card is chosen. Used for quiz modes only.
- **Factory:** `create_mode` selects a strategy from the CLI name and rejects unknown names.

Strategy fits because the algorithms are interchangeable behind one contract; a spaced-repetition mode needs one new class and one factory entry.

### Code Structure and Organization
`utils/file_handler.py` validates decks, `utils/history.py` persists missed terms, `quiz_engine.py` holds strategies and the session loop, `ui.py` handles all printing, and `main.py` wires arguments to the rest. The main refactor moved retry behavior out of the engine and into the strategy.

## Technical Challenges and Solutions

### Challenge 1: Making adaptive mode meaningful
**Problem:** Prioritizing mistakes needs both in-session retries and memory across sessions.
**Solution:** Bounded re-queueing inside the strategy, plus an optional history file merged after each session.
**AI Involvement:** AI proposed the first retry; review exposed the unreachable history path.
**Lessons Learned:** A feature is only done when a user can trigger it.

### Challenge 2: Stopping gracefully
**Problem:** Ctrl+C discarded the session's results.
**Solution:** The loop catches interrupts and EOF, flags the stats, and returns the partial results.
**AI Involvement:** AI wrote the change and the tests from a precise failure description.
**Lessons Learned:** Failure paths deserve the same tests as the happy path.

## Code Quality Analysis

### Metrics
- Lines of code: about 930 source (includes full Google-style docstrings), 605 test
- Test coverage: 99% (branch coverage included)
- Number of functions/classes: about 41 definitions in the source
- Linting score: flake8 0 errors; mypy and black clean

### Self-Assessment
- **Code Readability:** 4 - short typed functions and docstrings; some tables are built by hand.
- **Code Maintainability:** 4 - interface-driven modes and isolated I/O.
- **Test Quality:** 4 - behavior-focused with edge cases; no terminal-compatibility tests.
- **Documentation:** 4 - README, design notes, log and evidence files agree with the code.

## Learning Outcomes

### Technical Skills Developed
Strategy and Factory design, pytest fixtures and monkeypatching, branch coverage, and strict typing with mypy.

### AI Collaboration Skills
Precise acceptance criteria produce better output than feature lists. Run every tool before believing a claim, and convert each defect into a better prompt.

### Software Engineering Insights
Patterns earn their place only when the design depends on them. Honest documentation matters as much as passing tests.

## Reflection

### What Worked Well
Executing the tools immediately after each generation exposed problems that reading the code did not.

### What Could Be Improved
Prompts should demand lint and type checks from the start, and the first log should quote real prompts.

### Future Enhancements
Spaced-repetition mode based on review intervals, answer aliases, Windows color support, and timing statistics.

## Conclusion

AI-assisted development worked best as a loop of generation, execution, review and a sharper prompt. The result is a modular, tested and documented CLI whose extension points are demonstrated by tests rather than only claimed.

## Appendices

### Appendix A: AI Interaction Log
See `docs/ai_edit_log.md`: entries 1-5 cover the initial generation, entries 6-10 the review pass, and entries 11-15 the docstring/README/validation-hardening and documentation-accuracy pass.

### Appendix B: Code Statistics
70 tests passed; 99% coverage; see `docs/quality_report.txt`.

### Appendix C: Additional Resources
`ai_guidance/code_review_checklist.md` and `ai_guidance/prompting_best_practices.md`.
