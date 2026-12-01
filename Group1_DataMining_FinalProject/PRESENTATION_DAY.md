# Presentation Day Brief

One page. Every number here is copied from `results/*.json`, not from memory.
If a number is not on this page, do not invent one — say "we can show it in the results folder."

---

## 1. The five numbers you must say correctly

| Claim | Say this |
|---|---|
| Dataset size | 25,668 raw rows → **18,704** after cleaning (test set 3,741) |
| Majority-class baseline | **45.1%** accuracy — always guessing "positive" |
| Best model | **Linear SVM: 0.8348 accuracy, 0.8297 macro F1** |
| Runner-up | Logistic Regression 0.8332 / 0.8287 — **statistically tied** (McNemar p = 0.648) |
| Tokenizer finding | default sklearn tokenizer **0.600** macro F1 → whitespace tokenizer **0.811** |

Representation comparison (Part 4): word_default 0.600 → word 0.811 → char 0.807 → **union 0.818**.

All three models: Naive Bayes 0.7602 / 0.7489, Linear SVM 0.8348 / 0.8297, Logistic Regression 0.8332 / 0.8287.

---

## 2. Who says what (matches the speaker notes in the PPTX)

| Slides | Owner |
|---|---|
| 1–4 (title, problem, RQs, dataset) | Student 1 |
| 5–6 (pipeline, cleaning) | Student 2 |
| 7 (tokenizer finding) | Student 3 |
| 8 (algorithms) | Student 4 |
| 9–10 (results, errors) | Student 5 |
| 11 (what the model learned) | Student 6 |
| 12 (conclusion) | Student 1 closes |

Rule: whoever is asked a question answers it — do not hand it to the "owner" of that part. Part 8 requires everyone to be able to answer on any part.

---

## 3. Answers to the questions that are actually going to be asked

**"Is 83% good?"**
"Always predicting the majority class scores 45.1%, so this is a real gain of about 38 points. It is good enough for triage and trend monitoring, not for automatic decisions."

**"Which model is best?"**
"Linear SVM by a hair, but McNemar gives p = 0.648, so we report a tie with Logistic Regression rather than claiming a winner. We keep SVM because it trains in seconds and its weights are readable per feature; we would take LR if we needed calibrated probabilities."

**"Why only two columns?"**
"The corpus is text plus an ordinal label — that is the shape of text classification. We discuss the consequence honestly in Part 8: no numerical or date attributes, so Part 2's attribute-type requirement is only partly demonstrable."

**"How did you pick the tokenizer?"**
"scikit-learn's default `token_pattern` splits Khmer at every combining vowel. We compared four representations and the default tokenizer lost 21 points of macro F1. We switched to `token_pattern=r'[^\s]+'`, i.e. whitespace tokenisation."

**"Is the dataset approved?"**
Answer with the truth and the written request. If approval is not in hand, say so plainly — never imply it is.

**"How do you know labels are noisy?"**
"The dataset is machine-balanced, 46 texts carry conflicting labels, and the model's errors cluster at short neutral comments. We have not measured inter-annotator agreement on this corpus, so we do not claim a specific error rate."

**"Why not deep learning?"**
"Three classical models are required; we needed something reproducible on a laptop and interpretable feature weights. A transformer is the obvious next step and is listed in recommendations."

**"What would you do with more time?"**
"Label our 900 self-collected YouTube comments, measure inter-annotator agreement, and use them as a cross-platform test set."

---

## 4. If something fails live

- Do not open the raw pipeline on stage. Show `results/*.json` and `figures/*.png`; they are committed.
- Regenerate the report: `python src/07_report.py` (needs installed Chrome for the PDF).
- Plots only: `python src/06_visualize.py` (a few seconds).
- Full pipeline is `01` → `07` in order, and `03` takes a few minutes — do not start it during the talk.

---

## 5. The two honest caveats to volunteer, not hide

1. **Dataset provenance and approval** — unstated licence, no dataset card. We requested written approval and will not redistribute raw text.
2. **Scope** — the comments are food and restaurant discussion, not general public opinion. Part 1's framing is wider than what the data supports; Part 8 states the limit.

---

## Dataset approval request (send before presenting)

> Dear [Instructor],
>
> For our final project (Topic 6, Social Media Sentiment Analysis) we intend to use the publicly available *Khmer-Profanity* corpus (5oni7a/Khmer-Profanity, Hugging Face), 25,668 Khmer comments with three sentiment labels.
>
> May we confirm that this is acceptable before we present?
>
> - Dataset: https://huggingface.co/datasets/5oni7a/Khmer-Profanity
> - The uploader does not state a licence. We will not redistribute the raw text beyond the course submission.
> - No personal data is published: comments are public text only, with no usernames or profiles.

