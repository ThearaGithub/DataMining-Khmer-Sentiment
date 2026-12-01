# AGENTS.md — Data Mining final project

Instruction file for coding agents. Everything here was verified by reading and
running the code; nothing is assumed.

## Where the repo actually is

`Data Mining\` is **not** a git repo. The repo is:

```
Data Mining\Group1_DataMining_FinalProject\
```

Everything below is relative to that folder. The detailed requirement-by-requirement
audit is at `docs/REQUIREMENT_AUDIT.md`.

## What this project is

6-person course assignment. Topic 6 — sentiment analysis of Khmer social-media
comments. The deliverable is an 8-part report (PDF), not a library. One script per
assignment part, numbered `01`–`07`.

## Commands

```bash
pip install -r requirements.txt
python src/01_collect_data.py    # Part 2 — idempotent: skips if data/raw CSV exists
python src/02_preprocess.py      # Part 3 — ~10s
python src/03_eda_transform.py   # Part 4 — ~1 min (runs 3 CV comparisons)
python src/04_model.py           # Part 5 — SLOW, several minutes
python src/05_evaluate.py        # Part 6 — reads results/part5_holdout.npz
python src/06_visualize.py       # Part 7
python src/07_report.py          # Parts 1+8 — writes PDF + PPTX
```

Order matters: `05` reads predictions written by `04`. Re-running `05` without
re-running `04` silently uses stale predictions.

Scripts do `from common import …`, so they must be invoked as `python src/X.py`
(running them from inside `src/` also works; importing them as a package does not).

## The bug that matters most

`TfidfVectorizer` defaults to `token_pattern=r"(?u)\b\w\w+\b"`, which **destroys
Khmer** — combining vowels/subscripts are not `\w`, so words are chopped at their
first vowel (`ឆ្ងាញ់` disappears entirely; `ចង់` → `ចង`). Any word-level vectorizer
in this repo must pass `token_pattern=r"[^\s]+"`.

Measured on the full cleaned set, `LinearSVC(C=0.5, class_weight="balanced")`,
3-fold CV, macro F1:

| representation | macro F1 |
|---|---|
| word 1–2 grams, sklearn default tokenizer | 0.603 |
| word 1–2 grams, `token_pattern=r"[^\s]+"` | **0.812** |
| char_wb 2–5 grams (current choice) | 0.806 |
| word (fixed) + char union | **0.820** |

The report currently claims character n-grams beat word n-grams by +0.207. With a
correct tokenizer the word model **wins**. That claim is printed in the summary,
Part 4, Part 7, Part 8, `README.md` and Slide 7 — all of it has to be rewritten,
not just regenerated.

## Report generation is half-automatic

`src/07_report.py` (63 KB) is a hand-written HTML template. Numbers are f-string
interpolations from `results/*.json` (191 of them), but **every sentence is
literal prose**. Re-running the pipeline updates the tables and leaves the
conclusions untouched — which is how the report currently contradicts itself.
Never assume a rerun made the prose true; edit it.

PDF export shells out to headless Chrome (probes `chrome`, the Program Files
paths, `/usr/bin/google-chrome`, the macOS path) and falls back to printing the
HTML with Print → Save as PDF. Khmer renders as empty boxes unless the
**"Khmer OS System"** font is installed — this affects both matplotlib figures
(`setup_matplotlib()` in `src/common.py`) and the PDF.

## Windows environment quirks

- Python 3.14, pandas **3.0.5**, scikit-learn 1.9.1. `README.md` claims pandas 2.3 —
  stale, ignore it.
- pandas 3 uses a dedicated `str` dtype, so `df[c].dtype == object` is **False**
  for text columns. Use `pd.api.types.is_numeric_dtype()` / `select_dtypes`.
- The Windows console is cp1252 and cannot print Khmer — it silently shows `?`.
  Any script that prints Khmer must first do:
  `sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")`
  Otherwise the output looks like the data is corrupted when it is not.

## Git

| | |
|---|---|
| `origin` | `github.com/ThearaGithub/DataMining-Khmer-Sentiment` — **public** |
| `upstream` | the original author's repo; reference only, never push |
| `main` | the real project |
| `legacy/khmer-sentiment`, tag `v0-khmer-sentiment` | snapshots of `main` |
| `alt/bank-marketing` | a rejected banking-dataset rewrite. **Do not merge into `main`.** |

Local git identity is `ThearaGithub`. The repo is public, so never commit tokens
or personal data.

## Data rules

- The dataset (`5oni7a/Khmer-Profanity` on Hugging Face) is **unlicensed**. The
  assignment requires instructor approval before implementation; that approval is
  still outstanding. Do not assume it exists.
- `data/raw/youtube_comments_raw.csv` has had its `author` column **removed on
  purpose** (2,907 real YouTube handles). The full original is outside the repo at
  `Data Mining\_backup_youtube_comments_raw_WITH_AUTHORS.csv`. Do not reintroduce
  handles into the repo.
- `data/labelling_youtube_sheet.csv` has 900 rows and **0 labels filled**. That is
  unfinished work, not a defect to repair silently.

## Assignment constraints an agent will get wrong

- `Instruction.docx` is authoritative. `Data Mining Project Workflow.docx` is a
  summary that **contradicts** it: normalisation, encoding and feature selection
  belong to **Part 4**, not Part 3.
- `Instruction.docx` also contradicts itself on the student→part mapping (the §3.1
  table is 1:1; the section headings give Part 2 *and* Part 3 to Student 2). Use the
  table.
- The submission folder must be renamed to `GroupName_DataMining_FinalProject`;
  it is currently `Group1_…`, and the report cover page still reads
  "Student 1 … Student 6".

## Known gaps — do not "fix" by editing numbers

These are real, documented in the audit file, and need prose/code changes:

- No trivial baseline in Part 6. Always-predict-"positive" scores **45.11 %**
  accuracy; the report never states it.
- McNemar says SVM vs Logistic Regression are statistically tied (p = 0.81), yet
  §6.6 still names SVM "the best model".
- §4.3's log-odds table was computed from the broken tokenizer, so its top
  "negative words" are fragments (`mi`, `gg`, `ah`) — it must be regenerated after
  the tokenizer fix.
- Figures are three panels per image at 200 dpi (≈2.4 in per panel) — fine in the
  report, unreadable when projected.
