# AGENTS.md — Khmer sentiment Data Mining project

## Layout

- Git root is **this folder** (`Data Mining/`); the project lives in
  `Group1_DataMining_FinalProject/`. `Instruction.docx` and
  `Data Mining Project Workflow.docx` sit at the root, unversioned by design.
- `Instruction.docx` is the authoritative spec. The Workflow docx contradicts it:
  normalisation, encoding and feature selection belong to **Part 4**, not Part 3.
  `Instruction.docx` also contradicts itself on the student→part mapping — the
  §3.1 table is 1:1, the section headings give Part 2 *and* Part 3 to Student 2.
  Follow the table; the slides and script already assume it.
- The folder name already satisfies the required
  `GroupName_DataMining_FinalProject` pattern ("Group 1"). Do not rename it.

## Commands

`ROOT` is derived from `common.py`'s own location, so the working directory does
not matter and `from common import …` resolves because `src/` is the script dir.

```bash
cd "Data Mining"
python Group1_DataMining_FinalProject/src/01_collect_data.py   # Part 2 — skips if raw CSV exists
python Group1_DataMining_FinalProject/src/02_preprocess.py     # Part 3
python Group1_DataMining_FinalProject/src/03_eda_transform.py  # Part 4 — 4 representations + chi2
python Group1_DataMining_FinalProject/src/04_model.py          # Part 5 — slow: 10 configs x 3-fold tuning, 3 models x 5-fold CV, 3 final fits
python Group1_DataMining_FinalProject/src/05_evaluate.py       # Part 6
python Group1_DataMining_FinalProject/src/06_visualize.py      # Part 7
python Group1_DataMining_FinalProject/src/07_report.py         # Parts 1+8 — HTML + PDF + PPTX
```

Order matters. `04` writes `results/part5_holdout.npz`; `05` **and** `06` read it,
so rerunning them without `04` silently reuses stale predictions — if `part5` and
`part6` numbers disagree, `part6` is stale. `07` reads every `results/*.json` and
every `figures/*.png`. Changing the representation keys in `03` requires
rerunning `03` before `07`: the report indexes rows by key
(`word_default`, `word`, `char`, `union`) and raises `KeyError` otherwise.

There are **no tests, no CI, no lint/typecheck config**. Verification means
running the script you changed; `07` is the only end-to-end artifact check.
`04` is the only slow step (minutes); the rest finish in well under a minute.

## Checking the deck without PowerPoint open

`07` writes the PPTX with python-pptx, so layout bugs are invisible to the code.
Render single slides and look at them:

```powershell
$app = New-Object -ComObject PowerPoint.Application
$pres = $app.Presentations.Open("...\report\Khmer_Sentiment_Slides.pptx", $true, $false, $false)
$pres.Slides.Item(13).Export("...\S13.PNG", "PNG", 1600, 900)
$pres.Close(); $app.Quit()
```

Delete the preview folder afterwards — it is not ignored and would be committed.
Captions and long titles do **not** wrap unless `word_wrap = True`; they run off
the 13.333 in canvas silently.

## Khmer tokenisation — the constraint that silently ruins results

`TfidfVectorizer`'s default `token_pattern=r"(?u)\b\w\w+\b"` destroys Khmer:
combining vowels and subscripts are not `\w`, so words are cut at the first vowel
(`ឆ្ងាញ់` vanishes, `ចង់` → `ចង`). Every word-level vectorizer must pass
`token_pattern=r"[^\s]+"` (`TOKEN_PATTERN` in `03` and `04`). `03` deliberately
keeps the default as the `word_default` control — do not "fix" it.

Part 4 result (LinearSVC, 3-fold CV on the training split, macro F1): default
0.600, word 0.811, char 0.807, union 0.818. Those are CV numbers; the honest
held-out figure is 0.830 macro F1 — do not quote one as the other.

Raw Facebook comments have no spaces between Khmer words. The saved model was
trained on segmented text, so `src/demo_score.py` segments each live comment with
`khmer-nltk` (`requirements.txt`) before scoring. Without this step, word features
mostly miss and the model predicts neutral too often (for example, the police post
looked 21 neutral / 10 negative / 2 positive instead of 23 negative / 8 neutral /
2 positive). Never score raw Facebook comments without segmentation.

## Report and slides are only half-automatic

`src/07_report.py` is a hand-written HTML template. Only f-string numbers come
from `results/*.json`; **the prose is literal**. Rerunning the pipeline updates
tables and leaves conclusions untouched — after changing a modelling decision,
grep the prose for the old claim and edit it.

- PDF export shells out to headless Chrome (probes `chrome`, the Program Files
  paths, `/usr/bin/google-chrome`, the macOS path). Without Chrome it prints the
  HTML only and the PDF is stale.
- `add_slide` numbers slides automatically (`len(prs.slides) + 1`); never pass an
  explicit number. Speaker notes are assigned with
  `zip(prs.slides, notes)` — if you add a slide and not a note, the mismatch is
  silent and the trailing slides get no notes. Keep the count equal (21 today).
- `07` rebuilds only the `slide_*.png` figures; charts made by `05`/`06` are
  inputs. Figure titles carry no "Part N" prefix — part numbers belong in the
  report and the script, not on a projected chart.
- The title slide is a split navy cover: white fact card on the right, three
  named institutional marks on a white lock-up panel along the bottom, and a
  compact tool strip in the card (`report/evidence/logos/tech/`). Keep the marks
  in the white panel; the DSE mark is white on maroon and vanishes on navy.
- Every live-check slide has a coloured top-mood badge above the chart and a
  Facebook mark beside the caption. The badge text and the chart subtitle must
  use the same numbers as the `demo_slide(...)` call; the raw counts remain
  pinned in `07_report.py` because the collected CSVs stay out of the repo.
- Khmer renders as empty boxes without a Khmer Unicode font ("Khmer OS System" /
  "Khmer UI"), which affects matplotlib via `setup_matplotlib()` and the PDF. A
  log warning about a missing *bold* weight is harmless.
- Figures are referenced as `../figures/<name>.png`, so the report survives the
  folder rename. Do not switch back to absolute `file://` URIs.
- Appendix C embeds `report/evidence/part5_screenshot.png` and
  `part5_console.txt`; the deck's backup slide uses the same screenshot. Deleting
  either breaks the appendix.

## Environment (verified on this machine)

- Python 3.14.10, pandas 3.0.5, scikit-learn 1.9.1, numpy 2.5.3.
- pandas 3 uses a dedicated `str` dtype: `df[col].dtype == object` is **False**
  for text. Use `select_dtypes` / `is_string_dtype` / `is_numeric_dtype`.
- The Windows console is cp1252 and cannot print Khmer. `common` reconfigures
  stdout to UTF-8 on import; scripts that print Khmer must import `common` first.
- Figures are saved at 200 dpi (`common.setup_matplotlib`), including the slide
  charts that `07` rebuilds.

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
- `fb_collect/` is ignored. It holds the raw scrape (CSVs plus full-page
  screenshots) and is not reproducible without a browser session. What the
  deliverables need is already committed: cropped, trimmed comment images in
  `report/evidence/comments/`, post captures and `logos/`.
- Those comment crops are **real page captures**, cut from `fb_collect/*.png`
  with no relabelling; each carries the class the model predicted. Do not invent
  a comment to fill a missing class, and do not claim a prediction the model did
  not make.
- Git: `origin` = `ThearaGithub/DataMining-Khmer-Sentiment` (public), `upstream`
  is reference-only (never push). Branches: `main` (real project),
  `legacy/khmer-sentiment` (snapshots), `alt/bank-marketing` — a rejected rewrite
  that must **not** be merged into `main`.

## Findings and presentation state

- McNemar says SVM vs Logistic Regression are tied (**p = 0.6483**). Report,
  slides and script say "tied" and justify keeping the SVM; do not reintroduce a
  "best model" claim from the 0.002 accuracy gap.
- The tokenizer bug, missing majority baseline, missing speaker notes and Part 5
  screenshots are all closed. Do not re-report them as defects, and do not
  "restore" the deleted requirement-audit file.
- Deck is **21 slides**: 1–19 spoken, 20 References (left up during questions),
  21 backup (console screenshot + headline numbers). `PRESENTATION_SCRIPT.md` is
  the single presentation document — timed script (9:55 total, 140 wpm basis),
  number sheet, slide ownership, Q&A answers — and its slide numbers are parsed
  by `· h:mm` headings, so keep that format when editing.
- Slide 13's sale post: 64 comments, predicted 48 neutral / 12 positive / 4 negative
  (neutral majority, 75%), 8 of 64 below a 0.5 margin. The title and badge say
  "neutral majority" so the chart cannot be mistaken for a balanced thread.
- Slide 14's thread: 17 comments, predicted 8 neutral / 6 negative / 3 positive;
  neutral is the top mood at 47%, not a majority; all three positives are
  low-margin banter. Do not relabel a comment to manufacture balance.
- Slide 15 is the police news post: 33 comments loaded from a 335-comment post,
  predicted 23 negative / 8 neutral / 2 positive (negative majority, all three
  moods). 9 of 33 are below the 0.5 review margin; one positive is confident and
  the other sits at zero margin. The slide shows two negative crops and one
  positive crop; `police_negative2.png` is the former neutral crop, now correctly
  predicted negative after segmentation.
- Slide 16 is the VOD Khmer video post: 592 public comments collected from a
  1.1K-comment thread, predicted 401 negative / 127 neutral / 64 positive
  (67.7% negative). 157 of 592 sit below 0.5 margin. Evidence files:
  `collected_post_vod_shoe.png`, `comments/vod_shoe_{positive,neutral,negative}.png`,
  `figures/slide_collected_vod_shoe.png`.
- Slide 17 is the Miss Sunflower post: 101 public comments collected from a
  7.4K-comment thread, predicted 46 positive / 29 negative / 26 neutral;
  positive is the top class (45.5%, not over half). 38 of 101 sit below 0.5
  margin. Evidence files: `collected_post_lai_positive.png`,
  `comments/lai_{positive,neutral,negative}.png`,
  `figures/slide_collected_lai_positive.png`.
- Slide 18 is a Khmer video post: 38 text comments collected from a 594-comment
  thread, predicted 23 positive / 14 neutral / 1 negative (60.5% positive
  majority). 6 of 38 sit below 0.5 margin; the one negative has margin 0.03.
  Evidence files: `collected_post_pos_majority.png`,
  `comments/pos_majority_{positive,neutral,negative}.png`,
  `figures/slide_collected_pos_majority.png`.
- Appendix D maps each member to parts, code evidence and slides. Remaining work is
  human-only: written dataset approval (the user has chosen not to pursue it), any
  individual contribution evidence the instructor asks for beyond that role map, and
  one rehearsal.
