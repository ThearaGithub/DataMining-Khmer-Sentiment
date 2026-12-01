# Requirement Status — Data Mining Final Project

Audited against `Instruction.docx` (the authoritative document) and `Data Mining Project Workflow.docx`.
Project: `Group1_DataMining_FinalProject/` · revised after the pipeline was corrected and rerun.

Status: **✅ met** · **⚠️ met but thin** · **❌ not met (needs a human, not code)**

Every ✅ below cites where the evidence lives, so it can be checked rather than trusted.

---

## Part 1 — Introduction and Problem Definition ✅

Title, background, real-world problem, why data mining, five objectives, three research questions, expected outcomes, scope: report §1.1–1.7.
⚠️ One word of caution already stated in §1.7 and §8.3: the data is food and restaurant discussion, so the framing is narrower than "public opinion in Cambodia". Say this out loud in the presentation; do not let an examiner find it first.

## Part 2 — Dataset Collection and Understanding ⚠️

Source, download link, structure, 25,668 × 2 dimensions, basic statistics, initial EDA, data-quality problems: report §2.1–2.6, `results/part2_dataset_summary.json`, `figures/part2_initial_eda.png`.
The thin point is structural, not fixable: the corpus has **two attributes** (`text`, `label`), so the rubric's numerical/binary/ordinal attribute-type analysis has little to work on. The report handles this honestly — derived numeric attributes are described in §2.3 and used for error slicing only, never as model input.

## Part 3 — Data Preprocessing ✅

Missing values (§3.1), inconsistent text and noise (§3.2), duplicates and 46 label conflicts (§3.3), outliers with justification (§3.4), language handling (§3.5), full cleaning log (§3.6), before/after comparison (§3.7), `figures/part3_before_after.png`.
The only residual gap is that there are no missing values to impute, so no imputation technique is demonstrated. The report says so instead of inventing one.

## Part 4 — Data Transformation and Exploration ✅

Transformation rationale (§4.1), class/length EDA (§4.2), log-odds word analysis on correctly tokenised text (§4.3), feature-engineering decision (§4.4), **feature selection with chi² SelectKBest (§4.5)**, three figures.
This part previously contained the tokenizer bug; it no longer does. Word features 0.811, character 0.807, union 0.818 macro F1, chi² 20k features 0.819.

## Part 5 — Algorithm Implementation ✅

Task, three algorithms, theory, justification, parameter tuning, execution, recorded results, workflow: report §5.1–5.4, `results/part5_*.json|csv`, `models/best_sentiment_model.joblib`.
**Visual evidence now exists:** Appendix C of the report embeds the real console transcript of `src/04_model.py`, with the unmodified text committed at `report/evidence/part5_console.txt`.

## Part 6 — Evaluation and Comparison ✅

Design, metrics, comparison, per-class performance, confusion matrices, McNemar, advantages and limitations: report §6.1–6.6.
Baseline included: always-positive scores 45.1% accuracy / 0.207 macro F1. Best model reported as a **statistical tie** (SVM vs Logistic Regression, p = 0.648), with the tie-breaking reason stated instead of declaring a false winner.

## Part 7 — Visualization and Knowledge Discovery ✅

Feature weights (§7.1), distribution and margin (§7.2), error analysis (§7.3), five knowledge claims (§7.4), answers to all three research questions (§7.5), four figures plus `results/part7_insights.json`.
Claims are scoped to what was measured. The report does not assert a label-noise rate, because no inter-annotator study was run.

## Part 8 — Conclusion and Presentation ✅

Summary, objectives review, limitations, recommendations, slides: report §8.1–8.5, `report/Khmer_Sentiment_Slides.pptx` (12 slides, speaker notes on every slide), `PRESENTATION_SCRIPT.md` (timed spoken script, all six presenters), `PRESENTATION_DAY.md` (numbers and prepared Q&A answers).

---

## Submission package (§8)

| Item | Status |
|---|---|
| Final report PDF, Parts 1–8 + references + appendices | ✅ 25 pages |
| Original dataset | ✅ `data/raw/khmer_social_comments_raw.csv` |
| Cleaned dataset | ✅ `data/cleaned/khmer_social_comments_cleaned.csv` |
| Source code | ✅ `src/*.py`, 8 scripts, runs end to end |
| Experimental results | ✅ `results/`, `figures/`, `report/evidence/` |
| Presentation slides | ✅ `report/Khmer_Sentiment_Slides.pptx` |
| References | ✅ 8 entries |
| Report structure: cover → TOC → Parts 1–8 → references → appendices | ✅ |
| File naming `GroupName_DataMining_FinalProject` | ❌ folder is `Group1_…`; rename if the official group name differs |
| Dataset approved by instructor (§6) | ❌ **not done — the one item that can void the project** |

---

## What is actually left

| # | Item | Who can do it |
|---|---|---|
| 1 | Send the approval request (template below) and keep the reply | Group |
| 2 | Put real group and student names on the cover, slides and filename | Group |
| 3 | Evidence of individual contribution (§9): commit under each member's name, and each person can explain their part | Group |

Nothing else in the brief is outstanding. Items previously listed as missing — tokenizer bug, baseline, best-model contradiction, speaker notes, feature selection, screenshots — are closed and verifiable in the paths above.

---

## Appendix — Dataset approval request

> Dear [Instructor],
>
> For our final project (Topic 6, Social Media Sentiment Analysis) we intend to use the publicly available *Khmer-Profanity* corpus (5oni7a/Khmer-Profanity, Hugging Face), 25,668 Khmer comments with three sentiment labels.
>
> May we confirm that this is acceptable before we present?
>
> - Dataset: https://huggingface.co/datasets/5oni7a/Khmer-Profanity
> - The uploader does not state a licence. We will not redistribute the raw text beyond the course submission.
> - No personal data is published: comments are public text only, with no usernames or profiles.
>
> Thank you,
> Group 1
