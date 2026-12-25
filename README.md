# Flashcard Quizzer: AI-Assisted CLI Learning 

![Python](https://img.shields.io/badge/python-3.10%2B-3776AB?logo=python&logoColor=white)
![Tests](https://img.shields.io/badge/tests-70%20passed-3C9D5D)
![Coverage](https://img.shields.io/badge/coverage-99%25-2A9D8F)
![flake8](https://img.shields.io/badge/flake8-0%20errors-1F3A5F)
![mypy](https://img.shields.io/badge/mypy-clean-6C5CE7)
![Dependencies](https://img.shields.io/badge/runtime%20dependencies-none-E9A23B)

A terminal flashcard quizzer for memorizing server acronyms, vocabulary, syntax or any short facts. Decks are plain JSON files. The app asks one card at a time, checks your typed answer, gives instant green or red feedback, and ends with a summary table. It was built through an AI-assisted engineering workflow and is modular, fully typed, tested and documented.

Full project report: [report](report/Flashcard_Quizzer_Report.pdf) documents the problem, solution, architecture, step-by-step implementation, testing, results, value, and limitations, and conclusion.

---

## Table of Contents

1. [Features](#features)
2. [Quick Start](#quick-start)
3. [Installation](#installation)
4. [Usage](#usage)
5. [Quiz Modes](#quiz-modes)
6. [Deck Format](#deck-format)
7. [Architecture](#architecture)
8. [Design Patterns](#design-patterns)
9. [Project Structure](#project-structure)
10. [Testing and Quality](#testing-and-quality)
11. [Extending the App](#extending-the-app)
12. [Troubleshooting](#troubleshooting)
13. [Known Limitations and Roadmap](#known-limitations-and-roadmap)
14. [AI-Assisted Development](#ai-assisted-development)
15. [Documentation Map](#documentation-map)
16. [Contributing](#contributing)
17. [Author](#author)

---

## Features

| Area | What you get |
|------|--------------|
| **Decks** | Load flashcards from JSON in two shapes: a bare array, or an object with a `cards` key |
| **Validation** | Strict checks with friendly one-line errors and exit code 2, never a raw traceback |
| **Quiz loop** | Shows the front, reads your answer, compares case-insensitively, reports Correct or Incorrect at once |
| **Modes** | `sequential`, `random` and `adaptive` (weak cards come back sooner) |
| **Summary** | Total questions, accuracy percentage and the list of missed terms |
| **Per-term stats** | `--stats` adds attempts and correct counts for every term |
| **History** | `--history FILE` remembers missed terms so the next adaptive session asks them first |
| **Export** | `--export FILE` writes a one-row CSV summary |
| **Logging** | `--log-level` selects DEBUG, INFO, WARNING or ERROR |
| **Graceful exit** | Type `exit`, press `Ctrl+C`, or close input; your partial results are still shown |
| **Zero runtime dependencies** | Python standard library only |
| **Quality gates** | 70 tests, 99% coverage, black, isort, flake8 and mypy all clean |

---

## Quick Start

```bash
git clone <this-repository-url>
cd starter
python main.py --help
python main.py --mode sequential --file data/glossary.json
```

Type your answer after each prompt and press Enter. Type `exit` to stop early.

```text
API: Application Programming Interface
Correct!

CDN: wrong answer
Incorrect. Answer: Content Delivery Network
```

---

## Installation

**Prerequisite:** Python 3.10 or newer.

```bash
python3 --version     # must print 3.10 or higher
```

The application itself needs no third-party packages, so there is nothing to install to run it.

**Development tools (optional)**, needed only to run the tests and quality checks:

```bash
python -m venv .venv
source .venv/bin/activate          # Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

> `requirements.txt` is the course starter file and lists more tools than the project uses. The tools actually used are pytest, pytest-cov, black, isort, flake8 and mypy.

If `python` points to an old version, use `python3` in every command.

---

## Usage

### Command line flags

| Flag | Purpose | Default |
|------|---------|---------|
| `-h`, `--help` | Show usage and exit | n/a |
| `-f`, `--file FILE` | Deck to load | `data/glossary.json` beside `main.py` |
| `-m`, `--mode MODE` | `sequential`, `random` or `adaptive` | `sequential` |
| `--stats` | Print a per-term breakdown after the summary | off |
| `--export FILE` | Write the session summary as CSV | none |
| `--history FILE` | JSON file of missed terms, read at start and updated at the end | none |
| `--log-level LEVEL` | `DEBUG`, `INFO`, `WARNING` or `ERROR` | `WARNING` |

### Common commands

```bash
# Default deck, default mode
python main.py

# Object-format deck in adaptive mode (the definition-of-done command)
python main.py -m adaptive -f data/python_basics.json

# Shuffled order with per-term table and a CSV file
python main.py -m random --stats --export results.csv

# Remember weak terms between sessions
python main.py -m adaptive --history missed.json
```

### Example session summary

```text
Session Summary
+-----------------+-------+
| Metric          | Value |
+-----------------+-------+
| Total Questions | 3     |
| Accuracy %      | 33.3% |
| Missed Terms    | API   |
|                 | CPU   |
+-----------------+-------+
```

### Exit codes

| Code | Meaning |
|------|---------|
| `0` | Success, including `exit`, `Ctrl+C` and end of input |
| `2` | Bad deck, corrupt history file, or unwritable export path (one `Error: ...` line on stderr); also used by argparse for invalid flags |

### CSV export format

```csv
total,correct,accuracy,missed
2,0,0.0,API; CDN
```

### History across sessions

```bash
python main.py -m adaptive -f data/glossary.json --history missed.json
```

The history file is a sorted JSON list of terms whose **last** attempt was wrong. Terms you answer correctly are removed, terms not asked are kept, and the next adaptive run asks the remaining terms first.

---

## Quiz Modes

| Mode | Selection rule | Uses history | Ends when |
|------|----------------|--------------|-----------|
| `sequential` | Deck order, card 1 to N | No | Queue is empty |
| `random` | Shuffled copy of the deck | No | Queue is empty |
| `adaptive` | History terms first; a wrong card returns **2 positions later**, at most **2 retries** | Yes | Queue is empty (bounded) |

Adaptive retries are bounded, so a session always ends. In the worst case every card is asked three times (first try plus two retries). Retries count in the accuracy denominator, so adaptive accuracy is not directly comparable with sequential accuracy.

---

## Deck Format

Both shapes are accepted.

**Array format**

```json
[
  {"front": "API", "back": "Application Programming Interface"},
  {"front": "CDN", "back": "Content Delivery Network"}
]
```

**Object format**

```json
{
  "cards": [
    {"front": "Which keyword defines a function?", "back": "def"}
  ]
}
```

Validation rules:

- The deck must be a non-empty list of cards.
- Each card must be an object with non-empty string `front` and `back`.
- Surrounding whitespace is trimmed.
- `front` values must be unique within a deck, because statistics and history are keyed by them.
- Answers are compared after trimming and case folding. They must otherwise match exactly.

Bundled decks:

| File | Format | Cards | Style |
|------|--------|-------|-------|
| `data/glossary.json` | Array | 10 | Acronym to full expansion |
| `data/python_basics.json` | Object | 8 | Short Python question to one-word answer |

---

## Architecture

The design is layered. Dependencies point toward the core and never back out to the terminal. `main.py` is the composition root, `quiz_engine.py` holds the logic, `ui.py` owns all printing and prompting, and the `utils` package handles files.

### Data science flow

The diagram follows the data from a raw deck file to the final reports. Each stage group has its own colour palette.

```mermaid
flowchart LR
    %% ---------- INPUT ----------
    subgraph INPUT["1. INPUT SOURCES"]
        direction TB
        D1[("data/glossary.json<br/>array deck")]
        D2[("data/python_basics.json<br/>object deck")]
        H0[("history file<br/>missed terms")]
        CLI["CLI flags<br/>argparse"]
    end

    %% ---------- INGESTION ----------
    subgraph INGEST["2. INGESTION AND VALIDATION"]
        direction TB
        LD["load_flashcards<br/>UTF-8 + JSON parse"]
        VAL{"valid cards?<br/>non-empty front and back<br/>unique fronts"}
        FC["Flashcard<br/>frozen dataclass"]
        ERR["DeckError<br/>friendly message"]
    end

    %% ---------- STRATEGY ----------
    subgraph STRAT["3. STRATEGY LAYER"]
        direction TB
        FAC["create_mode<br/>Factory"]
        SEQ["SequentialMode"]
        RND["RandomMode"]
        ADP["AdaptiveMode<br/>gap 2, max 2 retries"]
    end

    %% ---------- SESSION ----------
    subgraph LOOP["4. QUIZ LOOP"]
        direction TB
        NXT["next_card"]
        ASK["ask: ui.ask_question"]
        CMP{"is_correct?<br/>trim + casefold"}
        REC["record_result<br/>feedback to strategy"]
        TELL["tell: ui.show_feedback<br/>green or red"]
    end

    %% ---------- STATS ----------
    subgraph STATS["5. SESSION ANALYTICS"]
        direction TB
        SS["SessionStats<br/>attempts per term"]
        MET["total, correct,<br/>accuracy, missed"]
        FIN["final_results<br/>last attempt per term"]
    end

    %% ---------- OUTPUT ----------
    subgraph OUT["6. OUTPUTS"]
        direction TB
        TBL["Summary table<br/>and --stats breakdown"]
        CSV[("CSV export<br/>--export")]
        HIST[("updated history<br/>--history")]
        EXIT["exit code 0 or 2"]
    end

    D1 --> LD
    D2 --> LD
    CLI --> LD
    CLI --> FAC
    H0 --> ADP
    LD --> VAL
    VAL -- yes --> FC
    VAL -- no --> ERR
    ERR --> EXIT
    FC --> FAC
    FAC --> SEQ
    FAC --> RND
    FAC --> ADP
    SEQ --> NXT
    RND --> NXT
    ADP --> NXT
    NXT --> ASK
    ASK --> CMP
    CMP --> REC
    CMP --> TELL
    REC -.->|re-queue wrong cards| NXT
    CMP --> SS
    SS --> MET
    SS --> FIN
    MET --> TBL
    MET --> CSV
    FIN --> HIST
    TBL --> EXIT

    %% ---------- COLOUR PALETTES (one per node group) ----------
    classDef input fill:#DBEAFE,stroke:#1D4ED8,stroke-width:2px,color:#0B2A6B
    classDef ingest fill:#D1FAE5,stroke:#047857,stroke-width:2px,color:#064E3B
    classDef strat fill:#FEF3C7,stroke:#B45309,stroke-width:2px,color:#78350F
    classDef loop fill:#EDE9FE,stroke:#6D28D9,stroke-width:2px,color:#3B0764
    classDef stats fill:#FCE7F3,stroke:#BE185D,stroke-width:2px,color:#831843
    classDef out fill:#CCFBF1,stroke:#0F766E,stroke-width:2px,color:#134E4A
    classDef bad fill:#FEE2E2,stroke:#B91C1C,stroke-width:2px,color:#7F1D1D

    class D1,D2,H0,CLI input
    class LD,VAL,FC ingest
    class ERR bad
    class FAC,SEQ,RND,ADP strat
    class NXT,ASK,CMP,REC,TELL loop
    class SS,MET,FIN stats
    class TBL,CSV,HIST,EXIT out

    style INPUT fill:#EFF6FF,stroke:#1D4ED8,stroke-width:3px,color:#1E3A8A
    style INGEST fill:#ECFDF5,stroke:#047857,stroke-width:3px,color:#065F46
    style STRAT fill:#FFFBEB,stroke:#B45309,stroke-width:3px,color:#92400E
    style LOOP fill:#F5F3FF,stroke:#6D28D9,stroke-width:3px,color:#4C1D95
    style STATS fill:#FDF2F8,stroke:#BE185D,stroke-width:3px,color:#9D174D
    style OUT fill:#F0FDFA,stroke:#0F766E,stroke-width:3px,color:#115E59
```

| Group | Colour | Code |
|-------|--------|------|
| 1. Input sources | Blue | `data/`, history file, `argparse` in `main.py` |
| 2. Ingestion and validation | Green | `utils/file_handler.py` |
| 3. Strategy layer | Amber | `quiz_engine.py` (`QuizMode`, `create_mode`) |
| 4. Quiz loop | Violet | `quiz_engine.run_quiz`, `ui.py` callbacks |
| 5. Session analytics | Pink | `quiz_engine.SessionStats` |
| 6. Outputs | Teal | `ui.show_stats`, `main.export_csv`, `utils/history.py` |
| Error path | Red | `DeckError`, caught in `main.py` |

### Module responsibilities

| Module | Responsibility | Imports from project |
|--------|----------------|----------------------|
| `main.py` | argparse, wiring, error boundary, CSV export | `quiz_engine`, `ui`, `file_handler`, `history` |
| `quiz_engine.py` | Strategies, factory, session loop, statistics | `file_handler` |
| `ui.py` | Prompt, coloured feedback, table rendering | `quiz_engine` (for `SessionStats`) |
| `utils/file_handler.py` | Deck loading and validation, `Flashcard`, `DeckError` | none |
| `utils/history.py` | Missed-term persistence, `HistoryError` | none |

Two decisions keep the layers loosely coupled:

1. **Injected behaviour.** `run_quiz` receives `ask` and `tell` callables instead of calling `input` and `print`. In production they are the `ui` functions. In tests they are scripted.
2. **A single error boundary.** Lower layers raise `DeckError`, `HistoryError` or `OSError`. Only `main.py` catches them, prints one `Error: ...` line to stderr and returns exit code 2.

---

## Design Patterns

**Strategy, for quiz modes only.** Sequential, random and adaptive are three algorithms for one task, choosing the next card. `QuizMode` is an abstract base class with `start`, `next_card` and `record_result`. The session loop talks only to that interface and never checks a concrete type.

**Factory.** `create_mode(name)` maps a mode name to a strategy instance, ignoring case and surrounding spaces, and raises `ValueError` for unknown or non-string names.

```python
modes: dict[str, Callable[[], QuizMode]] = {
    "sequential": SequentialMode,
    "random": RandomMode,
    "adaptive": AdaptiveMode,
}
```

A test (`test_engine_accepts_any_strategy`) proves the pattern is real by running the engine with a `ReverseMode` defined inside the test.

---

## Project Structure

```text
./
├── main.py                  CLI entry point and orchestration
├── quiz_engine.py           QuizMode strategies, create_mode, run_quiz, SessionStats
├── ui.py                    Prompts, coloured feedback, summary tables
├── utils/
│   ├── file_handler.py      Deck loading and validation
│   └── history.py           Missed-term persistence
├── data/
│   ├── glossary.json        10 acronym cards (array format)
│   └── python_basics.json   8 Python cards (object format)
├── tests/                   pytest suite (70 tests)
├── docs/                    AI log, report, design notes, quality evidence
├── htmlcov/                 HTML coverage reports
├── ai_guidance/             Code review checklist and prompting guide
├── .claude/                 Claude Code configuration
├── pyproject.toml           black, isort, mypy, pytest and coverage settings
└── requirements.txt         Development tools
```

---

## Testing and Quality

### Run the checks

```bash
python -m pytest tests/ -v                      # run the suite
python -m pytest --cov=. --cov-report=html      # coverage; open htmlcov/index.html
python -m black --check .                       # formatting
python -m isort --check .                       # import order
python -m flake8 .                              # linting
python -m mypy .                                # static types
```

### Results

| Check | Documented (Python 3.10.14) | Live re-run (Python 3.12.3) |
|-------|-----------------------------|-----------------------------|
| Tests | 70 passed | 70 passed |
| Coverage | 99% | 99% (233 of 234 statements, 47 of 48 branches) |
| black | 12 files unchanged | 12 files unchanged |
| isort | OK | OK |
| flake8 | 0 errors | 0 errors |
| mypy | No issues in 12 files | No issues in 12 files |

The only uncovered line is the `if __name__ == "__main__":` guard in `main.py`, which pytest never executes.

### Test suite layout

| File | Tests | Focus |
|------|-------|-------|
| `test_flashcard_loader.py` | 17 | Array and object decks, trimming, invalid JSON, invalid structure, duplicates, bundled decks |
| `test_history.py` | 6 | Missing file, round trip, invalid content, merge rules |
| `test_quiz_modes.py` | 24 | Factory, orders, adaptive retries and bounds, plug-in strategy, exit, interrupts, stats |
| `test_ui.py` | 9 | Colours, prompt, table alignment, bad rows, summary variants |
| `test_integration.py` | 14 | Full sessions, export, bad decks, corrupt history, Ctrl+C, help text |

The six tests required by the project exist under their specified names and pass: `test_load_valid_flashcards_array`, `test_load_invalid_json`, `test_load_missing_required_field`, `test_quiz_mode_factory`, `test_adaptive_mode_behavior` and `test_full_session`.

### Code standards

- Every function has type hints (33 of 33), checked by mypy with `disallow_untyped_defs`.
- Every module, class and function has a Google-style docstring (41 of 41).
- black and isort use 79 columns, matching PEP 8 and flake8's default.
- The default deck path is resolved from `main.py`, so the app and its tests work from any directory.

---

## Extending the App

Adding a new mode, for example spaced repetition, touches three places:

1. **Create the strategy.** Subclass `QuizMode` in `quiz_engine.py` and implement `start` and `next_card`. Override `record_result` if the mode reacts to answers.
2. **Register it in the factory.** Add one entry to the dictionary in `create_mode`.
3. **Expose it on the command line.** Add the name to the `MODES` list in `main.py`.

`run_quiz`, `ui.py`, the loader and the history module stay unchanged. Step 3 is a known duplication; see the roadmap.

---

## Troubleshooting

| Symptom | Cause and fix |
|---------|---------------|
| `Error: Cannot load flashcards from X: [Errno 2] No such file or directory` | The path is wrong. Check spelling and the `.json` extension, or pass an absolute path. |
| `Error: Cannot load flashcards from ...: Expecting property name enclosed in double quotes` | JSON syntax error. Use double quotes and check commas and brackets. |
| `Error: Card N needs nonempty front and back text.` | A card is missing `front` or `back`, or one is blank or not a string. |
| `Error: Card N duplicates front text` | Two cards share the same `front`. Rename or remove one. |
| `--export` or `--history` fails | The target folder must already exist. |
| No colours in the output | Your terminal or IDE console does not render ANSI codes. The words Correct and Incorrect still appear. |
| Colour codes appear when piping output | Codes are always emitted. Strip them with `sed 's/\x1b\[[0-9;]*m//g'`. |
| Prompt seems stuck | The app is waiting for an answer. Type one, or type `exit`. |

---

## Known Limitations and Roadmap

| ID | Limitation | Planned fix |
|----|------------|-------------|
| L1 | Exact-match grading (`cpu` is wrong for `Central Processing Unit`) | Optional aliases or fuzzy matching |
| L2 | Mode names are registered in both `MODES` and `create_mode` | Derive argparse choices from the factory |
| L3 | Colours are always on; no terminal check or `NO_COLOR` support | Detect TTY, honour `NO_COLOR` |
| L4 | `--stats` table can exceed 80 columns for long questions | Truncate or wrap long fronts |
| L5 | CSV export is a single summary row with no timings | Per-question rows and timestamps |
| L6 | Adaptive mode approximates, but is not, spaced repetition | `SpacedRepetitionMode` with review intervals |

Two statistics behaviours are by design and worth knowing: accuracy counts retries in the denominator, and the missed list shows any term answered wrongly at least once, while the history file keeps only terms whose last attempt was wrong.

---

## AI-Assisted Development

The project was produced with a decompose, generate, review, refine, verify workflow:

1. **Decompose** the brief into four prompts: data layer, engine, CLI, verification.
2. **Generate** the first version with ChatGPT.
3. **Review** with Claude by running every tool and reproducing every suspected defect.
4. **Refine** by turning each defect into a sharper prompt instead of hand-patching.
5. **Verify** with pytest, coverage, black, isort, flake8 and mypy.

Notable corrections found during review:

- The session loop used `isinstance(mode, AdaptiveMode)`, which defeated the Strategy pattern. The interface was redesigned.
- Adaptive mode appended a wrong card once at the end and its history input was unreachable from the CLI. It now re-queues two positions later, with a bound, and supports `--history`.
- Tools had never been run and hid 17 flake8 errors, 7 files to reformat and one mypy error.
- `Ctrl+C` lost all statistics. The loop now returns partial results.

The full record of 15 entries, including what was rejected and why, is in `docs/ai_edit_log.md`.

---

## Documentation Map

| File | Contents |
|------|----------|
| `docs/ai_edit_log.md` | 15 AI interactions with findings, changes, rejected suggestions and evidence |
| `docs/final_report.md` | Final project report written from the course template |
| `docs/design_patterns.md` | Strategy and Factory rationale, separation of concerns |
| `docs/quality_report.txt` | Raw output of pytest, coverage, black, isort, flake8 and mypy |
| `docs/reproduction_guide.md` | Step-by-step commands to reproduce the results |
| `ai_guidance/` | Code review checklist and prompting best practices |
| `htmlcov/index.html` | HTML coverage report |
| `report/Flashcard_Quizzer_Report.pdf` | Full project report |

---

## Contributing

1. Create a branch and keep changes small.
2. Add or update tests for every behaviour change. Coverage must stay above 80%, and the project currently holds 99%.
3. Before opening a pull request, run all six checks listed under [Testing and Quality](#testing-and-quality). All must pass with no errors.
4. Keep every function typed and documented in the existing Google style.
5. Do not add runtime dependencies without a strong reason. The standard-library-only design is deliberate.
6. Update this README and `docs/` when behaviour changes, using measured results rather than estimates.

---

## Author

**Edward Amankwah**, developed as an AI-assisted engineering project: *Build a production-ready Flashcard Quizzer CLI*.
