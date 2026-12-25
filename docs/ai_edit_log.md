# AI engineering interaction and review log

The log has three parts. **Part A** records the initial generation of the
project in a ChatGPT session (entries 1-5, kept from the original submission;
the "prompt" lines summarise the requirement given to the AI rather than
quoting the chat). **Part B** records a later review-and-refinement pass done
with Claude (entries 6-10): the prompt is quoted from that session and every
finding was reproduced with the real tools before it was fixed. **Part C**
records a documentation-and-hardening pass with Claude (entries 11-13):
docstrings were brought up to a Google-style standard across every module,
the README was rewritten for end users, and a follow-up pass closed the
remaining coverage and tooling gaps that surfaced once the new validation
code from entry 11 existed.

## Part A - Initial generation (ChatGPT)

## 1. Data validation
**Prompt/requirement:** Support JSON arrays and `cards` objects, reject missing, malformed or empty data without stack traces.
**AI output:** `utils/file_handler.py` with `Flashcard`, `DeckError`, and `load_flashcards`.
**Review/refinement:** Strictly validate both nonempty string fields, catch OS, encoding and JSON errors, and include card index in diagnostics.
**Evidence:** `test_flashcard_loader.py` includes array, object, invalid JSON, absent fields, empty values, and missing file.

## 2. Strategy design
**Prompt/requirement:** Implement abstract quiz strategy and separate sequential, random, adaptive algorithms; use a mode factory.
**AI output:** `QuizMode`, three concrete strategies and `create_mode` in `quiz_engine.py`.
**Review/refinement:** Preserve original deck by copying; reject unknown modes; avoid mixing CLI and selection logic.
**Evidence:** Factory, ordering and invalid-mode tests.

## 3. Adaptive behavior
**Prompt/requirement:** Prioritize mistakes and repeat incorrectly answered cards.
**AI output:** Priority sorting and one retry per missed card in adaptive sessions.
**Review/refinement:** Bound retries to prevent infinite sessions, count retry attempts in denominator, preserve missed-term history for reporting.
**Evidence:** `test_adaptive_mode_behavior` validates three attempts and two correct answers.

## 4. CLI resilience
**Prompt/requirement:** Add argparse flags, color feedback, graceful `exit`/Ctrl+C, stats, logging and CSV export.
**AI output:** `main.py` and `ui.py`.
**Review/refinement:** Catch missing files as friendly errors, catch interrupt and EOF, use CSV writer to escape values, and separate presentation from quiz logic.
**Evidence:** Integration tests for exit, interrupt, bad files, export, and summary.

## 5. Verification and documentation
**Prompt/requirement:** Verify automated tests, target over 90% coverage, and provide a complete reproducible project.
**AI output:** 24 tests and supporting README, report and reproduction guide.
**Review/refinement:** Executed pytest and coverage, found 98% coverage; attempted installation of Black, flake8 and mypy but the environment could not reach the package index. Explicitly disclosed this limitation instead of claiming a pass. **Update:** the tools were later run (entry 6) and exposed failures that this first pass could not see.
**Evidence:** `docs/reproduction_guide.md` records exact commands and measured results.

## Part B - Review and refinement (Claude)

**Prompt used for all of Part B:** "Review my solution and check that the
requirements in rubric are met and all tests are complete
and pass. Create a modified solution if it is necessary."

## 6. Running the quality gates that were never run
**AI output (original code):** 24 passing tests, but the lint/type tools had
never been executed.
**Finding:** `flake8` reported 17 errors (E501/E127/E128), `black --check`
wanted to reformat 7 files, `mypy` reported `Cannot instantiate abstract class
"QuizMode"` in the factory, and the test functions had no type hints although
"all functions" need them.
**Change:** added `pyproject.toml` and `.flake8` (79 columns for black, isort,
flake8), typed the factory table as `dict[str, Callable[[], QuizMode]]`, added
hints to every test, formatted with black/isort.
**Rejected:** silencing flake8 with `ignore = E501` - it would hide the problem
instead of meeting the "no flake8 errors" criterion.
**Evidence:** `docs/quality_report.txt` shows all four tools clean.

## 7. Strategy pattern leaking into the engine
**AI output (original):** `run_quiz` contained
`isinstance(mode, AdaptiveMode)` to decide whether to retry a card, and
strategies only exposed `order(cards, missed)`.
**Finding:** the engine knew a concrete strategy, so adding "spaced
repetition" would have required editing the engine - the opposite of the
purpose of the pattern.
**Change:** the interface became `start()`, `next_card()`, `record_result()`;
retry logic moved inside `AdaptiveMode.record_result`; `run_quiz` uses only the
interface.
**Evidence:** `test_engine_accepts_any_strategy` runs the engine with a
`ReverseMode` defined inside the test.

## 8. Adaptive mode did not really prioritise mistakes
**AI output (original):** a wrong card was appended once at the *end* of the
deck, and "previously missed" terms could never be supplied by the CLI, so the
sorting branch was dead code in practice.
**Change:** a wrong card is re-queued two positions later, at most twice
(bounded, so sessions terminate); optional `--history FILE` stores missed terms
(`utils/history.py`) and adaptive mode asks them first next time.
**Evidence:** `test_adaptive_mode_behavior` (asked order `A,B,C,A`),
`test_adaptive_retries_are_bounded`, `test_adaptive_asks_previously_missed_first`,
`test_history_makes_next_adaptive_session_start_with_missed_card`.

## 9. Fragile tests and a no-op flag
**Finding:** running `pytest` from any directory but `starter/` made
`test_export` and `test_interrupt` fail, because the default deck path was
relative. `--stats` was parsed but never used.
**Change:** the default deck is resolved from `__file__`; `--stats` now adds a
per-term attempts/correct table; the summary became a real table.
**AI mistake caught during the rewrite:** the first draft of the new
`tests/test_quiz_modes.py` contained placeholder stub helpers
(`raise NotImplementedError`). They were noticed before running the suite and
replaced by a single typed `scripted()` helper.
**Evidence:** `test_default_deck_works_from_any_directory`,
`test_detailed_stats_flag`; suite passes from `/tmp` and from `starter/`.

## 10. Ctrl+C lost the session, documentation overstated readiness
**Finding:** an interrupt escaped `run_quiz`, so the user lost all statistics;
`docs/` described lint/type checks as "not run" and the report did not follow
`report_template.md`.
**Change:** `run_quiz` catches Ctrl+C/EOF, marks `stats.interrupted` and
returns partial results, which `main` prints. README, design notes,
reproduction guide and the final report were rewritten from measured results
(66 tests, 99% coverage, all linters clean).
**Evidence:** `test_ctrl_c_exits_gracefully_with_partial_stats`,
`test_interrupt_returns_partial_stats`.

## Part C - Docstrings and input-validation hardening (Claude)

## 11. Google-style docstrings everywhere, plus the gaps they exposed
**Prompt:** "Review and enhance docstrings in all Python modules for
completeness" to a Google-style standard (module purpose/example/key
items; class purpose/when-to-use/example/attributes; public methods with
Args/Returns/Raises), and "implement security best practices including
input validation and error handling" - no new dependencies or imports.
**AI output (before):** every module already had a one-line docstring per
function, but none documented parameter types, return values, or which
exceptions could be raised and why; class docstrings for the quiz-mode
strategies did not mention the `ADAPTIVE_RETRY_GAP`/`ADAPTIVE_MAX_RETRIES`
constants `AdaptiveMode` defaults from.
**Finding:** writing the `Raises` section for each function surfaced four
real validation gaps that the existing tests never exercised:
`create_mode(None)` raised a confusing `AttributeError` instead of a clear
`ValueError`; `format_table([])` or jagged rows raised an opaque
`IndexError`; `load_flashcards` accepted two cards with the same `front`,
which would silently collide in `SessionStats`/history (both are keyed by
`front`); and `load_missed` accepted empty/whitespace-only terms.
**Change:** added Google-style module/class/method docstrings (with
Args/Returns/Raises and runnable examples) to `main.py`, `quiz_engine.py`,
`ui.py`, `utils/file_handler.py`, `utils/history.py` and
`utils/__init__.py`. Closed the four gaps above by raising `ValueError`
(for `create_mode` and `format_table`) and `DeckError`/`HistoryError` (for
duplicate deck fronts and blank history terms) with messages that name the
offending input, instead of letting an unrelated exception type leak out.
**Rejected:** adding type/value checks to purely internal helpers (e.g.
`is_correct`, `SessionStats.record`) that are only ever called with
already-validated arguments from within the same codebase - per project
guidance, validation belongs at the boundaries (CLI args, file contents),
not sprinkled defensively through internal call chains.
**Evidence:** full suite still green (`python -m pytest -q` -> 66 passed,
no new tests added or removed); every docstring `Example:` block was
executed with `python -m doctest <file>.py -v` and passed (module-level
history example marked `# doctest: +SKIP` since it intentionally writes a
file, to avoid a doctest side effect); manually confirmed
`create_mode(None)` and a duplicate-front deck now raise clear, specific
errors instead of a generic `AttributeError`.

## 12. README rewritten for end users, from a mismatched template
**Prompt:** "Revise the existing project and generate an updated README.md
for the flashcard quizzer application," supplied with a technical-writer
template whose `target_audience` and `application_context` sections
described a different app ("end users who want to track and analyze
expenses", an empty `[python code]` placeholder) and claimed "Python 3.8+
required."
**AI output (before):** the existing `README.md` was accurate but
developer-oriented - it opened with a `venv`/`pip install -r
requirements.txt` step before explaining what the app even does, and
assumed familiarity with flags and JSON.
**Finding:** two parts of the supplied template did not match this
codebase and would have produced a misleading README if copied
uncritically: (1) the expense-tracker framing has nothing to do with the
flashcard quizzer actually in this repository; (2) "Python 3.8+" is wrong
for this code - `main.py`/`quiz_engine.py`/`utils/*.py` use bare `str |
Path` / `Flashcard | None` union type hints with no `from __future__
import annotations`, which only parse on Python 3.10+, matching what the
prior README already stated.
**Change:** rewrote `README.md` for the real application and corrected
audience, substituting a first-time, possibly non-Python end user for the
template's mismatched persona. Added the required Overview / Installation
/ Quick Start / Usage / Examples / Troubleshooting sections, moved the
`pip install -r requirements.txt` dev-tooling step out of the required
install path (the app itself needs no third-party packages), and replaced
every example and error message with real output rather than invented
text.
**Rejected:** writing the README around the expense-tracker description in
the brief, or silently "fixing" it without telling the user - a
confidently wrong README is worse than no README, so the mismatches were
flagged before writing anything.
**Evidence:** every command shown in the README (`python main.py --help`,
a full quiz session, `--stats`, `--export`, `--history`, a missing-file
error, a malformed-JSON error, a missing-field error, and a duplicate-front
error) was actually run with `python main.py ...` and the real
stdout/stderr pasted in, not hand-written; `python -m pytest -q` still
reports 66 passed after the doc-only change.

## 13. Closing the coverage and tooling gaps entry 11 left behind
**Prompt:** "Confirm the documented quality numbers still match a fresh run
of the real tools, and fix whatever doesn't line up."
**AI output (before):** `docs/quality_report.txt` and `docs/final_report.md`
still reported the pre-entry-11 numbers - 66 tests and 99% coverage with a
single miss on `main.py` - and `python -m isort --check .` failed on four
extensionless scripts under `.claude/commands/` (isort detects them as
Python via their shebang even though they have no `.py` extension and are
Claude Code harness tooling, not part of the graded application).
**Finding:** re-running the suite showed the four `ValueError`/`DeckError`
branches added in entry 11 (`create_mode` rejecting a non-string name,
`format_table` rejecting empty/jagged rows, `load_flashcards` rejecting a
duplicate `front`) had no tests of their own, so coverage had quietly
dropped to 96% in `quiz_engine.py`, `ui.py` and `utils/file_handler.py` -
real regressions introduced by the previous pass, not pre-existing gaps.
**Change:** added `test_factory_rejects_non_string_name`
(`tests/test_quiz_modes.py`), `test_format_table_rejects_empty_rows` and
`test_format_table_rejects_jagged_rows` (`tests/test_ui.py`), and
`test_load_rejects_duplicate_front` (`tests/test_flashcard_loader.py`), one
per gap, each asserting the specific exception type and message rather than
just "raises". Added `skip = [".claude"]` to `[tool.isort]` in
`pyproject.toml` so isort only ever looks at the student's own source.
Regenerated `docs/quality_report.txt` from a real run and updated the test
count and coverage figure in `docs/final_report.md`'s Metrics section and
appendices.
**Rejected:** deleting or `# noqa`-ing the `.claude/commands/` files to
silence isort - they aren't part of this project's source and shouldn't be
edited; scoping the tool instead of the files it checks is the fix that
doesn't touch harness code.
**Evidence:** `python -m pytest tests/ -v` -> 70 passed (up from 66);
`python -m pytest --cov=. --cov-report=term-missing -q` -> 99% total, back
to a single unreachable miss (`main.py`'s `if __name__ == "__main__":`
guard); `python -m isort --check .` -> "Skipped 1 files" / "isort: OK" with
exit code 0; full tool output captured in `docs/quality_report.txt`.

## 14. reproduction_guide.md still quoted the pre-entry-13 numbers
**Prompt:** "Check that `reproduction_guide.md` matches `final_report.md`'s
references, and update it to match."
**AI output (before):** `docs/reproduction_guide.md` step 10 said "expect 66
passed" and its "Verified results" line cited Python 3.12.3 with 66 tests -
numbers from before entry 13 added the four new tests and the project's
actual interpreter moved to 3.10.14.
**Finding:** `final_report.md` doesn't reference `reproduction_guide.md` by
name, so there was no cross-reference to break there, but the guide's own
numbers no longer matched `docs/quality_report.txt` (70 tests, Python
3.10.14) regenerated in entry 13.
**Change:** updated both the step-10 expectation and the "Verified results"
line in `docs/reproduction_guide.md` to 70 tests passed on Python 3.10.14.
**Rejected:** nothing - this was a one-line factual sync, no alternative
approach considered.
**Evidence:** `docs/quality_report.txt` (same source of truth used for the
other updated figures) shows 70 passed / 99% coverage on Python 3.10.14.

## 15. RUN_GUIDE.md predated the docstring/validation-hardening pass
**Prompt:** "Check and update the RUN_GUIDE.md file to make it complete and
accurate."
**AI output (before):** The guide told readers to unzip `solution_modified.zip`
into `solution/starter`, create and activate a `python -m venv .venv`, and
cited a `.flake8` file for flake8's configuration. It also showed 66 tests
passing, a stale coverage table (`main.py` miss at line 107, no
`utils/file_handler.py`/`utils/history.py` branch columns), and
`quiz_engine.py` class/def line numbers from before the Google-style
docstrings were added. Step 12's isinstance check claimed the engine had
none at all, which stopped being true once `create_mode` gained its own
`isinstance(name, str)` validation.
**Finding:** None of that matched the real repository: there is no zip or
`solution/` directory (this is a git checkout), `.claude/CLAUDE.md` and
`README.md` both say to install directly with no virtual environment, there
is no `.flake8` file anywhere (flake8 passes only because its own built-in
default max-line-length of 79 happens to match `pyproject.toml`'s setting
for black/isort/mypy), and the test count/coverage table/line numbers all
predate entries 11-13.
**Change:** Rewrote Steps 1-2 to use `git clone`/`cd starter` with no venv;
updated every test-count and coverage figure to the current 70 passed / 99%
numbers from `docs/quality_report.txt`; corrected the `.flake8` claims in
Step 1, Step 11 and Troubleshooting to explain the real single-source-of-
config setup in `pyproject.toml`; updated Step 12's line numbers and
rewrote its isinstance check to show the one real hit (`create_mode`'s
argument-type validation) plus a new `run_quiz`-scoped check proving the
engine itself still never inspects a mode's concrete type; synced the
Step 13 checklist, all four Standout sections, and the Troubleshooting
table (removed venv-specific rows, fixed a `cat pyproject.toml .flake8`
example that would error since `.flake8` doesn't exist).
**Rejected:** leaving the zip/venv instructions as "historical" - they
actively contradict `.claude/CLAUDE.md`'s explicit no-venv instruction and
would send a reader down a path the project doesn't use.
**Evidence:** Re-ran every command in the guide against the real repository
(`python --version`, `ls`/`ls -a`, `python main.py --help`, Steps 4-8's
interactive/automated demos, `python -m pytest tests/ -v` and the 9a/9b
variants, `python -m pytest --cov=.`, all four quality gates, and the
`grep -nE "^class |^def create_mode" quiz_engine.py` / isinstance checks in
Step 12) and matched the guide's text to the actual output before writing
it down.
