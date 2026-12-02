<div align="center">

# 👻 Poltergeist

### Chaos testing for Python data-cleaning pipelines

**Which of your data bugs fail _silently_?**

[![Tests](https://github.com/DarkWaterReflection949/Poltergeist-1/actions/workflows/tests.yml/badge.svg)](https://github.com/DarkWaterReflection949/Poltergeist-1/actions/workflows/tests.yml)
![Python](https://img.shields.io/badge/python-3.10%20to%203.14-3776AB?logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/flask-3.x-000000?logo=flask)
![CS50](https://img.shields.io/badge/CS50-final%20project-A51C30)

<img src="docs/screenshots/home.jpg" alt="Poltergeist home page" width="800">

</div>

---

## The problem

A data pipeline that **crashes** on bad input is annoying. A pipeline that **quietly returns wrong numbers** is dangerous, because nobody notices until a report, a dashboard or a model is already wrong.

Real-world CSV files are full of traps:

| What arrives | What goes wrong |
|---|---|
| `N/A` in an amount column | Parsed as `0`, so totals are silently too low |
| `04/05/2026` | Is that 4 May or 5 April? |
| `9.88E+09` | A phone number destroyed by a spreadsheet |
| `123` instead of `00123` | An ID that no longer matches anything |
| `Amount (INR)` instead of `amount` | A renamed column that a pipeline might quietly skip |

Ordinary unit tests use clean fixtures, so they almost never catch these.

## The idea

Poltergeist **haunts** your pipeline. It takes one clean CSV, makes copies that each contain **one realistic corruption**, runs your `clean(rows)` function on every copy, and compares each result with the clean run.

```
                 ┌──────────── clean run (the answer key) ─────────────┐
 clean CSV ──────┤                                                      ├──► compare ──► verdict
                 └─► 17 corrupted copies ──► your clean(rows) ──────────┘
```

No hand-written expected outputs are needed: **your pipeline's own output on clean data is the answer key.** This approach is called *metamorphic testing*.

The headline number is the **Silent Corruption Rate**: the share of corruptions that went through your pipeline and produced wrong output **without raising any error**.

## Screenshots

<table>
<tr>
<td width="50%"><img src="docs/screenshots/results.jpg" alt="Results page"><br><sub><b>Results:</b> the flawed demo lets 9 of 17 corruptions through silently (53%). Each row shows the evidence and how to fix it.</sub></td>
<td width="50%"><img src="docs/screenshots/compare.jpg" alt="Compare page"><br><sub><b>Before / after:</b> the hardened pipeline drops to 0%, fixing 12 problems with no regressions.</sub></td>
</tr>
</table>

## Five verdicts

Every corruption gets one verdict, from best to worst:

| Verdict | Meaning |
|---|---|
| 🟢 **Absorbed** | Output is identical to the clean run. The pipeline handled it. |
| 🔵 **Quarantined** | Bad rows were rejected on purpose, and everything that got through is correct. |
| 🟣 **Caught loudly** | The pipeline raised `DataQualityError`, so someone will know. |
| 🟠 **Crashed** | An unplanned exception (`KeyError`, `ValueError`…) or a timeout. |
| 🔴 **Silently wrong** | It returned normally, but the output is wrong. **This is the bug.** |

`Silent Corruption Rate = silently wrong ÷ corruptions that applied to the data`

## The 17 corruptions

**Harmless variations.** A careful pipeline should absorb these.

| Name | What it does |
|---|---|
| `whitespace_padding` | Spaces around cell values |
| `nbsp_padding` | Non-breaking spaces around cell values |
| `case_noise` | UPPER / lower / sWAP case in emails and categories |
| `fullwidth_digits` | Full-width digits (１２３) from East-Asian keyboards |
| `thousands_commas` | Western thousands separators: `1,299.50` |
| `indian_currency` | `₹`, `Rs.` and lakh/crore grouping: `₹12,34,567.00` |

**Harmful data problems.** A careful pipeline should reject, flag or correctly recover these.

| Name | What it does |
|---|---|
| `null_spellings` | Missing numbers spelled `N/A`, `NA`, `null`, `-`, empty… |
| `date_ambiguity` | `2026-05-04` becomes `04/05/2026` |
| `timezone_shift` | Local midnight exported as UTC, so the date moves back a day |
| `duplicate_rows` | Near-duplicate rows (different case or trailing space) |
| `homoglyph` | A Latin letter swapped for an identical-looking Cyrillic one |
| `mojibake` | Accents corrupted by the wrong encoding (`Renée` → `RenÃ©e`) |
| `leading_zero_loss` | ID `00123` becomes `123` |
| `scientific_notation` | Phone `9876543210` becomes `9.88E+09` |
| `extra_header_row` | A header row repeated in the middle of the file |
| `swapped_columns` | Amount and quantity values swapped in some rows |
| `column_drift` | A column header renamed upstream (`amount` → `Amount (INR)`) |

Every run is **reproducible**: the same seed always produces the same corruptions.

## Quick start

Requires **Python 3.10 or newer**.

```bash
git clone https://github.com/DarkWaterReflection949/Poltergeist-1.git
cd Poltergeist-1/project

python -m venv .venv
# Windows:        .venv\Scripts\activate
# macOS / Linux:  source .venv/bin/activate

python -m pip install -r requirements.txt
```

> **Windows tip:** if `python` opens the Microsoft Store, use `py -m venv .venv` and then run `.venv\Scripts\python.exe` directly instead of activating.

### Web app

**Online:** [poltergeist-1.onrender.com](https://poltergeist-1.onrender.com) (demo pipelines only; the free server can take up to a minute to wake up) · **Project page:** [darkwaterreflection949.github.io/Poltergeist-1](https://darkwaterreflection949.github.io/Poltergeist-1/)

**On your computer:**

```bash
python app.py
```

Open **http://127.0.0.1:5000**, pick `demo_flawed.py`, and click **Haunt it**.

### Command line

```bash
python cli.py --list                                       # list the 17 corruptions
python cli.py demos/demo_flawed.py demos/orders.csv        # the flawed pipeline: 53% silent
python cli.py demos/demo_hardened.py demos/orders.csv      # the hardened one: 0% silent
python cli.py demos/demo_hardened.py demos/orders.csv --save --max-silent 0.10
```

| Option | Purpose |
|---|---|
| `--seed N` | Random seed (default `1`) |
| `--rate N` | Share of rows to corrupt, `0.05` to `0.6` (default `0.3`) |
| `--only a,b` | Run only the named corruptions |
| `--save` | Save the run to the history database |
| `--json` | Print the full result as JSON |
| `--max-silent N` | Exit with status `1` if the silent rate is above `N`, which is useful in CI |

## Test your own pipeline

Write a Python file that defines `clean(rows)`. `rows` is a list of dictionaries of strings, exactly as `csv.DictReader` produces them.

```python
from poltergeist import DataQualityError

def clean(rows):
    good, rejected = [], []
    for row in rows:
        ...                      # validate and convert
    return good, rejected        # or just return good
```

- Return `(good, rejected)` to quarantine bad rows, or simply return a list.
- Raise `DataQualityError` to fail loudly on purpose.
- Upload it on the web page, or run `python cli.py my_pipeline.py my_data.csv`.

## How it is built

```
project/
├── app.py                 Flask web app (routes: haunt, results, history, compare)
├── cli.py                 Command-line interface
├── poltergeist/
│   ├── schema.py          Guesses what each column holds (date, money, phone, id…)
│   ├── mutators.py        The 17 corruptions, each seeded and deterministic
│   ├── engine.py          Builds the test cases and judges every result
│   ├── sandbox.py         Starts the worker process with a timeout and a clean environment
│   ├── worker.py          Runs the user's code with restricted imports and built-ins
│   └── db.py              SQLite run history
├── templates/, static/    Web interface
├── demos/                 Sample orders CSV, a flawed pipeline and a hardened one
└── test_poltergeist.py    23 unit and end-to-end tests
```

Key design decisions:
- **Metamorphic comparison.** Each mutated result is compared with the pipeline's own clean output, so the tool works on any pipeline without hand-written expected outputs.
- **Process isolation.** User code runs in a separate worker process with an import allow-list, `open`/`eval`/`exec` removed, a 30-second timeout, CPU and memory limits on Linux/macOS, and no access to the parent's environment variables (so API keys can't leak).
- **Determinism.** Every corruption uses its own random generator seeded with `seed:name`, so results are repeatable and runs can be compared fairly.

More detail is in [`project/docs/PROJECT_ANALYSIS.md`](project/docs/PROJECT_ANALYSIS.md).

## Tests

```bash
cd project
python -m unittest discover -v
```

The 23 tests cover schema inference, mutation determinism, input immutability, verdict logic, broken-CSV handling, the flawed and hardened demos end to end, blocked imports, timeouts, environment isolation, and the online demo's upload block. GitHub Actions runs them on Python 3.10 to 3.14 on every push.

## Security note

The worker process is **defence in depth, not a security boundary**. Python-level restrictions can be escaped by a determined attacker. Only run pipelines you wrote or trust, and keep the web app on `127.0.0.1`. Do not deploy it as a public service.

## About this project

Built as a final project for **CS50**.

- **Video demonstration:** _add your video URL here_
- **AI assistance:** The first draft of this project was generated with Claude (Anthropic). Later bug fixes, the web interface redesign and this README were also made with help from Claude Code. _Describe your own contributions here: what you designed, wrote, tested or changed yourself._
