# Sentiment Analysis of Khmer Social-Media Comments

Data Mining final group project — Topic 6 (Social Media Sentiment Analysis), applied to
Cambodian/Khmer social-media comments.

> **Naming:** the folder is `Group1_DataMining_FinalProject`, which matches the required
> `GroupName_DataMining_FinalProject` form. If the official group name changes, update
> `GROUP` in `src/07_report.py` and the folder name together.

## Headline results (all produced by the code, not hand-entered)

| Item | Value |
|---|---|
| Raw dataset | 25,668 comments, 3 balanced classes |
| Cleaned dataset | 18,704 unique comments (positive 8,438 / negative 7,158 / neutral 3,108) |
| Features | TF-IDF word 1–2 + character 2–5 union, 61,524 features learned on the training split |
| Best model | Linear SVM — accuracy **0.8348**, macro F1 **0.8297**, ROC-AUC 0.9456 |
| Reference point | Always-predict-positive baseline: accuracy 0.4512, macro F1 0.2073 |
| Alternatives | Logistic Regression (0.8332 / 0.8287, statistically tied), Naive Bayes (0.7602 / 0.7489) |
| Key finding | sklearn's default tokenizer destroys Khmer words; fixing it raises word features from 0.600 to 0.811 macro F1, and the word + character union reaches 0.818 (3-fold CV) |

## Dataset

`5oni7a/Khmer-Profanity` on Hugging Face —
<https://huggingface.co/datasets/5oni7a/Khmer-Profanity>.
Public data, text + sentiment label only (no user identifiers). The uploader does **not**
state a licence, so the dataset must be approved by the instructor before implementation,
as required by the assignment. `src/01_collect_data.py` re-downloads it into `data/raw/`.

## How to run

```bash
pip install -r requirements.txt

python src/01_collect_data.py    # Part 2 - download + dataset audit
python src/02_preprocess.py      # Part 3 - cleaning
python src/03_eda_transform.py   # Part 4 - EDA + representation comparison
python src/04_model.py           # Part 5 - tuning, training, cross-validation
python src/05_evaluate.py        # Part 6 - metrics, confusion matrices, McNemar tests
python src/06_visualize.py       # Part 7 - insights, error analysis, figures
python src/07_report.py          # Parts 1 & 8 - PDF report + PowerPoint slides
```

Python 3.11+ (tested on 3.14). Everything is seeded with `random_state=42`; rerunning the
scripts reproduces the reported numbers. `04_model.py` is the slow step (hyper-parameter
tuning (10 configurations, 3-fold) plus 5-fold cross-validation of 3 models over ~19k documents) and needs several minutes; the
other scripts finish in well under a minute each.

For the live demo, `python src/demo_score.py <comments.csv|.txt>` scores one comment thread
with the saved model and prints its label mix - run it before choosing a thread for a slide,
so the live check shows more than one mood. Raw Facebook comments have no spaces between
Khmer words, so the helper segments each comment with `khmer-nltk` first, matching the
segmented text the model was trained on. It writes `results/demo_<name>.csv` (git-ignored).

`src/07_report.py` prints the report to PDF with headless Chrome. If Chrome is not found,
open `report/Khmer_Sentiment_Final_Report.html` in a browser and use *Print → Save as PDF*.
Figures use the "Khmer OS System" font so Khmer labels render correctly; on a machine
without that font, install a Khmer Unicode font (e.g. Noto Sans Khmer) or the labels will
show empty boxes.

## Folder map

```
data/raw/       original dataset, untouched
data/cleaned/   cleaned dataset used by Parts 4-7
src/            one script per part (see table below)
figures/        charts used in the report and slides (PNG)
results/        JSON/CSV tables, predictions, tuning results
models/         fitted scikit-learn pipelines (.joblib)
report/         final PDF report, HTML source, PowerPoint slides
```

| Assignment part | Script | Main outputs |
|---|---|---|
| Part 1 – Introduction | `src/07_report.py` | Report sections 1.1–1.7 |
| Part 2 – Dataset | `src/01_collect_data.py` | `part2_dataset_summary.json`, `part2_initial_eda.png` |
| Part 3 – Preprocessing | `src/02_preprocess.py` | cleaned CSV, `part3_preprocessing_report.json`, `part3_before_after.png` |
| Part 4 – Transformation & EDA | `src/03_eda_transform.py` | `part4_eda_report.json`, 3 figures |
| Part 5 – Algorithms | `src/04_model.py` | `part5_model_report.json`, `part5_tuning.csv`, `models/*.joblib` |
| Part 6 – Evaluation | `src/05_evaluate.py` | `part6_model_comparison.csv`, per-class metrics, McNemar, 3 figures |
| Part 7 – Visualization | `src/06_visualize.py` | `part7_insights.json`, error examples, 3 figures |
| Part 8 – Conclusion | `src/07_report.py` | Report sections 8.1–8.5, slides |

## Deliverables produced

- `report/Khmer_Sentiment_Final_Report.pdf` — full report, Parts 1–8 + references + appendices
- `report/Khmer_Sentiment_Slides.pptx` — 21-slide presentation (script in `PRESENTATION_SCRIPT.md`)
- `data/raw/khmer_social_comments_raw.csv` — original dataset
- `data/cleaned/khmer_social_comments_cleaned.csv` — cleaned dataset
- `src/*.py` — source code (also the "experimental results" folder `results/`)

## Team roles

| Member | Primary responsibility | Slides |
|---|---|---|
| Khon Sotheara | Parts 1 + 2 + 8: problem, dataset collection and audit, conclusion | 1–4, 19–20 |
| Theng Sivcheng | Part 3: preprocessing and cleaning | 5–7 (slide 6 shared) |
| Cheang Youpheng | Part 4: data transformation, EDA and feature engineering | 6 (shared), 8 |
| Khann Udomvirak | Part 7: results visualization and knowledge discovery | 11–12 |
| Chea Sela | Parts 5 + 6: algorithms, evaluation and live checks | 9–10, 13–18, 21 |

All five members take part in the presentation and can answer questions on any part. The
full role table is also in Appendix D of the report.

## Notes and limitations (also discussed in Part 8)

- Labels are crowdsourced and noisy; some confident "errors" are mislabelled comments.
- The corpus is one domain (food/dining comments); cross-domain performance is unknown.
- No metadata (date, platform, author) is published, so no trend or demographic analysis.
- The raw file's perfect 1:1:1 balance is an artefact of duplication; real balance is 45/38/17.
- Raw social-media comments have no Khmer word spaces; the live-demo helper segments them with `khmer-nltk` before scoring so the model sees the same format as training.

## Presentation assets

The title slide uses the institutional marks in `report/evidence/logos/` and the tool marks in
`report/evidence/logos/tech/`. Each live-check slide has a coloured top-mood badge and a
Facebook mark, so the mood is clear even when the chart is small. The chart title repeats the
same mood share.

All deck figures come from `figures/` (generated charts) or `report/evidence/` (public-post
and comment captures). The six live-check counts are pinned in `src/07_report.py` and match the
snapshots in `results/demo_*.csv`. If you change a count, update the chart function, the
`demo_slide(...)` call, the speaker notes and this README together.
