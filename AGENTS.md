# AGENTS.md — Khmer sentiment Data Mining project

## Layout

- Git root is **this folder** (`Data Mining/`); the actual project lives in
  `Group1_DataMining_FinalProject/`. `Instruction.docx` and
  `Data Mining Project Workflow.docx` sit at the root.
- `Instruction.docx` is the authoritative spec. The Workflow docx contradicts it:
  normalisation, encoding and feature selection belong to **Part 4**, not Part 3.
  `Instruction.docx` also contradicts itself on the student→part mapping — the
  §3.1 table is 1:1, the section headings give Part 2 *and* Part 3 to Student 2.
  Follow the table; the slides and script already assume it.
- Submission requires the folder to be named `GroupName_DataMining_FinalProject`.
  It is still `Group1_…`. The cover now lists the five real members and the
  speaker notes name them; the group name is still "Group 1" (`GROUP` in
  `src/07_report.py`). Renaming the folder and updating `GROUP` are
  submission-time steps, and `07` must be rerun afterwards.

## Commands

`ROOT` is derived from `common.py`'s own location, so the working directory does
not matter and `from common import …` resolves because `src/` is the script dir.

```bash
cd "Data Mining"
python Group1_DataMining_FinalProject/src/01_collect_data.py   # Part 2 — skips if raw CSV exists
python Group1_DataMining_FinalProject/src/02_preprocess.py     # Part 3
python Group1_DataMining_FinalProject/src/03_eda_transform.py  # Part 4 — 4 representations + chi2
python Group1_DataMining_FinalProject/src/04_model.py          # Part 5 — slow: 30 tuning fits + 15 CV fits + 3 final
python Group1_DataMining_FinalProject/src/05_evaluate.py       # Part 6
python Group1_DataMining_FinalProject/src/06_visualize.py      # Part 7
python Group1_DataMining_FinalProject/src/07_report.py         # Parts 1+8 — HTML + PDF + PPTX
```

Order matters. `04` writes `results/part5_holdout.npz`; `05` **and** `06` read it,
so rerunning them without `04` silently reuses stale predictions — if `part5` and
`part6` numbers disagree, `part6` is stale. `07` reads every `results/*.json` and
every `figures/*.png`. Changing the set of representations in `03` requires
rerunning `03` before `07`: the report indexes rows by key
(`word_default`, `word`, `char`, `union`) and raises `KeyError` otherwise.

There are **no tests, no CI, no lint/typecheck config**. Verification means running
the script you changed; `07` is the only end-to-end artifact check. A clean clone
of the public repo has been verified to reproduce identical metrics from `02`,
`05` and `06`.

## Khmer tokenisation — the constraint that silently ruins results

`TfidfVectorizer`'s default `token_pattern=r"(?u)\b\w\w+\b"` destroys Khmer:
combining vowels and subscripts are not `\w`, so words are cut at the first vowel
(`ឆ្ងាញ់` vanishes, `ចង់` → `ចង`). Every word-level vectorizer must pass
`token_pattern=r"[^\s]+"` (`TOKEN_PATTERN` in `03` and `04`). `03` deliberately
keeps the default as the `word_default` control — do not "fix" it.

Part 4 result (LinearSVC, 3-fold CV, macro F1): default 0.600, word 0.811, char
0.807, union 0.818. The union wins; word beats char once the tokenizer is correct.

## Report and slides are only half-automatic

`src/07_report.py` is a hand-written HTML template. Only f-string numbers come
from `results/*.json`; **the prose is literal**. Rerunning the pipeline updates
tables and leaves conclusions untouched — after changing a modelling decision,
grep the prose for the old claim and edit it.

- PDF export shells out to headless Chrome (probes `chrome`, the Program Files
  paths, `/usr/bin/google-chrome`, the macOS path). Without Chrome it prints the
  HTML only and the PDF is stale.
- Khmer renders as empty boxes without a Khmer Unicode font ("Khmer OS System" /
  "Khmer UI"), which affects matplotlib via `setup_matplotlib()` and the PDF. A
  log warning about a missing *bold* weight is harmless.
- Figures are referenced as `../figures/<name>.png`, so the report survives the
  folder rename. Do not switch back to absolute `file://` URIs.
- Appendix C embeds `report/evidence/part5_screenshot.png` and
  `part5_console.txt` as the Part 5 execution evidence. Deleting either breaks
  the appendix.

## Environment (verified on this machine)

- Python 3.14.10, pandas 3.0.5, scikit-learn 1.9.1, numpy 2.5.3.
- pandas 3 uses a dedicated `str` dtype: `df[col].dtype == object` is **False**
  for text. Use `select_dtypes` / `is_string_dtype` / `is_numeric_dtype`.
- The Windows console is cp1252 and cannot print Khmer. `common` reconfigures
  stdout to UTF-8 on import; scripts that print Khmer must import `common` first.
- Figures are saved at 200 dpi (`common.setup_matplotlib`), including the slide
  chart that `07` rebuilds.

## Data and git rules

- Dataset: `5oni7a/Khmer-Profanity` on Hugging Face. The uploader states **no
  licence**, and the assignment requires instructor approval — never claim a
  licence or that approval exists.
- `01` is idempotent via `data/raw/khmer_social_comments_raw.csv`; delete that
  file to force a re-download. Raw is `Texts,Labels`, 25,668 rows. Cleaned is
  18,704 rows (positive 8,438 / negative 7,158 / neutral 3,108) and carries 9
  columns: `comment_id, text, sentiment, language, char_len, token_count,
  exclamations, questions, source`. The derived columns are for slicing and
  error analysis only — the model input is `text`, nothing else.
- No personal data anywhere: the self-collected YouTube corpus, its labelling
  sheet and the author-handle backup were all deleted. Never reintroduce files
  containing `@handles`.
- Git: `origin` = `ThearaGithub/DataMining-Khmer-Sentiment` (public), `upstream` is
  reference-only (never push). Branches: `main` (real project),
  `legacy/khmer-sentiment` (snapshots), `alt/bank-marketing` — a rejected rewrite
  that must **not** be merged into `main`.

## Findings and presentation state

- McNemar says SVM vs Logistic Regression are tied (**p = 0.6483**). Report,
  slides and script say "tied" and justify keeping the SVM; do not reintroduce a
  "best model" claim from the 0.002 accuracy gap.
- The tokenizer bug, missing majority baseline, missing speaker notes and Part 5
  screenshots are all closed. Do not re-report them as defects, and do not
  "restore" the deleted requirement-audit file.
- Deck is 12 slides plus a backup slide 13 (console screenshot + headline
  numbers). `PRESENTATION_SCRIPT.md` is the single presentation document: timed
  spoken script, number sheet, slide ownership, Q&A answers and the dataset
  approval request.
- Remaining work is human-only: written dataset approval, the official group
  name in `GROUP` plus the folder rename, per-member contribution evidence, and
  one rehearsal. Member names are already on the cover and in the speaker notes
  (five members: Sotheara, Sivcheng, Youpheng, Sela, Udomvirak).
