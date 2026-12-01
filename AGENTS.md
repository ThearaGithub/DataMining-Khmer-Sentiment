# AGENTS.md — Data Mining project

## Layout

- The only git repo is the `Group1_DataMining_FinalProject/` subfolder; all
  project commands run from there.
- The rest of the workspace (`DM Midterm/`, `LABS/`, `KDD Process/`,
  `Topic 4 LAB/`) is unrelated course material. Do not edit it when working on
  the project.
- `Instruction.docx` here is the authoritative spec. `Data Mining Project
  Workflow.docx` contradicts it: normalisation, encoding and feature selection
  belong to **Part 4**, not Part 3. `Instruction.docx` also contradicts itself on
  the student→part mapping — use the §3.1 table (1:1), not the section headings.
- Submission requires the folder to be named `GroupName_DataMining_FinalProject`;
  the cover still says "Group 1 / Student 1…6" (`GROUP` and member list in
  `src/07_report.py`). Do not rename mid-work; it is a submission-time step.

## Commands (run inside `Group1_DataMining_FinalProject/`)

```bash
cd Group1_DataMining_FinalProject
pip install -r requirements.txt
python src/01_collect_data.py   # Part 2 — idempotent: skips if data/raw CSV exists
python src/02_preprocess.py     # Part 3
python src/03_eda_transform.py  # Part 4 — representation comparison + chi2 selection
python src/04_model.py          # Part 5 — slow: tuning + 10 CV fits, several minutes
python src/05_evaluate.py       # Part 6 — reads results/part5_holdout.npz
python src/06_visualize.py      # Part 7 — also reads part5_holdout.npz
python src/07_report.py         # Parts 1+8 — HTML + PDF + PPTX
```

Order matters: `05` and `06` both consume `results/part5_holdout.npz` written by
`04`; the report consumes every `results/*.json` and every `figures/*.png`.
Re-running `05`/`06` without `04` silently reuses stale predictions (this has
happened: `part6` reported 0.8132 while the npz gave 0.8348). If `part5` and
`part6` numbers disagree, `part6` is stale. If you change the set of
representations in Part 4, rerun `03` before `07` — the report indexes the
representation rows by key and raises `KeyError` otherwise.

There are **no tests, no CI, no lint/typecheck config**. Verification means
running the script you changed; `07` is the only end-to-end artifact check.

Scripts do `from common import …`, so invoke `python src/X.py` from the repo root
(or `python X.py` from inside `src/`). Importing them as a package does not work.

## Khmer tokenisation — the constraint that silently ruins results

`TfidfVectorizer`'s default `token_pattern=r"(?u)\b\w\w+\b"` destroys Khmer:
combining vowels/subscripts are not `\w`, so words are cut at the first vowel
(`ឆ្ងាញ់` vanishes, `ចង់` → `ចង`). Every word-level vectorizer must pass
`token_pattern=r"[^\s]+"` (`TOKEN_PATTERN` in `03`/`04`). Part 4 deliberately
keeps the default as the `word_default` control condition — do not "fix" it.

Part 4 result (LinearSVC, 3-fold CV, macro F1): word 0.811, char 0.807, union
0.818. The union wins, and word beats char once the tokenizer is correct.

`README.md`'s headline table is stale (claims character-only is best and beats
word by ~0.21). Trust `results/*.json`, never copy numbers from the README.

## Report generation is only half-automatic

`src/07_report.py` is a hand-written HTML template. Only f-string numbers come
from `results/*.json`; **the prose is literal**. Rerunning the pipeline updates
tables and leaves conclusions untouched. After changing a modelling decision,
grep the prose (it still says "character n-grams" in RQ2/§8.1) and edit it.

PDF export shells out to headless Chrome (probes `chrome`, the Program Files
paths, `/usr/bin/google-chrome`, the macOS path); if not found it prints the
HTML fallback. Khmer renders as empty boxes unless a Khmer Unicode font
("Khmer OS System" / "Khmer UI") is installed — this affects matplotlib via
`setup_matplotlib()` and the PDF. A log warning about a missing *bold* weight for
Khmer OS System is harmless.

## Environment quirks (verified on this machine)

- Python 3.14, pandas 3.0.5, scikit-learn 1.9.1, numpy 2.5.3.
- pandas 3 uses a dedicated `str` dtype: `df[col].dtype == object` is **False**
  for text. Use `select_dtypes` / `is_string_dtype` / `is_numeric_dtype`.
- The Windows console is cp1252 and cannot print Khmer (it raises
  `UnicodeEncodeError` or shows `?`). `common` reconfigures stdout to UTF-8 on
  import; scripts that print Khmer must import `common` first.
- Figures are saved at 200 dpi (`savefig.dpi` in `common.setup_matplotlib`), also
  when `07` rebuilds the slide chart.

## Data and git rules

- Dataset: `5oni7a/Khmer-Profanity` on Hugging Face. The uploader states **no
  licence**, and the assignment requires instructor approval before
  implementation — do not claim a licence or that approval exists.
- `01` is idempotent via `data/raw/khmer_social_comments_raw.csv`; delete that
  file to force a re-download. Raw has only `Texts,Labels` (25,668 rows);
  cleaned has 18,704 rows (positive 8,438 / negative 7,158 / neutral 3,108).
- `_backup_youtube_comments_raw_WITH_AUTHORS.csv` here (outside the repo) holds
  2,907 real YouTube handles. Never copy it or the handles into the repo;
  the self-collected YouTube corpus and labelling sheet were deliberately removed
  (commit "Remove unlabelled YouTube collection and labelling sheet").
- Git: `origin` = `ThearaGithub/DataMining-Khmer-Sentiment` (public), `upstream` is
  reference-only (never push). Branches: `main` (real project),
  `legacy/khmer-sentiment` (snapshots), and `alt/bank-marketing` — a rejected
  rewrite that must **not** be merged into `main`. Never commit tokens or
  personal data.

## Known inconsistencies — fix prose, not numbers

- McNemar says SVM vs Logistic Regression are tied (p ≈ 0.81), yet §6.6 still
  declares SVM "the best model" on a 0.002 gap.
- `docs/REQUIREMENT_AUDIT.md` is a point-in-time review. Its "missing majority
  baseline", broken-tokenizer log-odds and false headline findings are already
  fixed in code — do not restore or re-report them as current defects.
