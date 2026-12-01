# Requirement Audit — Data Mining Final Project
### Group 1 · "Sentiment Analysis of Khmer Social-Media Comments"
Audited against `Instruction.docx` (the authoritative document).
Project inspected: `Group1_DataMining_FinalProject/`

Status legend:
- ✅ Met
- ⚠️ Met on paper, weak in substance — a sharp examiner will notice
- ❌ Not met

---

## PART 0 — THE FOUR THINGS THAT CAN SINK YOU

| # | Problem | Why it matters | Fix |
|---|---|---|---|
| 1 | **Dataset has never been approved by the instructor** | Instruction §6: *"The instructor must approve the dataset before the group proceeds with the implementation."* The dataset has **no licence** (`unknown` on Hugging Face). If he says no, the entire project is void. | Ask him **this week**, in writing, with the one-page justification in Appendix A of this file. |
| 2 | **The headline finding is wrong** | "Character n-grams beat word n-grams by +0.207" is an artefact of sklearn's default `token_pattern`, which chops Khmer words at their first vowel. Fixed, word n-grams **win** (0.812 vs 0.806). This claim appears in the report summary, Part 4, Part 7, Part 8, the README and Slide 7. | `token_pattern=r"[^\s]+"` in `src/03_eda_transform.py` and `src/04_model.py`, rerun, rewrite the prose. |
| 3 | **No evidence of who did what** | Instruction §9 grades individual contribution. The repo is **one commit**, today. Five members have nothing to defend. | Split the work, commit in stages under real names, each person writes their own part's text. |
| 4 | **Folder name is wrong** | Instruction §8 requires `GroupName_DataMining_FinalProject`. | Rename before submission. |

---

## PART 1 — Requirement-by-requirement

### Part 1 · Project Introduction and Problem Definition (all members; presented by Student 1)

| Requirement | Status | Evidence / note |
|---|---|---|
| Project title | ✅ | "Sentiment Analysis of Khmer Social-Media Comments" |
| Background of the problem | ✅ | §1.1 — good, specific to Cambodia |
| Real-world problem described | ✅ | §1.2 |
| Why data mining is appropriate | ✅ | §1.3 |
| Main objectives | ✅ | §1.4 — five objectives |
| **At least 3 research questions** | ✅ | §1.5 — RQ1, RQ2, RQ3 |
| Expected outcomes and applications | ✅ | §1.6 |
| Project scope | ✅ | §1.7 |
| **Consistency of the title with the data** | ⚠️ | Title says *"Public Opinion in Cambodia"*. The data is 25,668 **food and restaurant review** comments. Part 8 admits this, so Part 1 contradicts Part 8. |

**Verdict: MET.** Only fix is the over-claiming subtitle.

---

### Part 2 · Dataset Collection and Understanding (Student 1 per the table — see the mapping warning below)

| Requirement | Status | Evidence / note |
|---|---|---|
| Identify an appropriate dataset | ✅ | `5oni7a/Khmer-Profanity`, Hugging Face |
| Explain the dataset source | ✅ | §2.1 |
| **Provide download link / original source** | ✅ | URL given *and* `src/01_collect_data.py` re-downloads it |
| Describe the dataset structure | ✅ | §2.2 |
| Number of rows and columns | ✅ | 25,668 × 2 |
| **Explain the meaning of each important attribute** | ❌ | **The table has exactly 2 rows: `text` and `label`.** |
| **Identify data types: numerical / categorical / binary / ordinal** | ❌ | Only one categorical and one ordinal exist. No numerical, no binary. |
| Perform initial EDA | ✅ | `figures/part2_initial_eda.png` |
| Identify possible data-quality problems | ✅ | §2.6 — genuinely excellent (duplicates, artificial balance, label noise) |

**Verdict: PARTIAL.** Parts 2 and 3 are the weak point of the whole submission. The rubric is written for a table with 10–30 columns.

---

### Part 3 · Data Preprocessing (Student 2)

| Requirement | Status | Evidence / note |
|---|---|---|
| Identify missing values | ✅ | §3.1 — there are none |
| **Handle missing values using appropriate techniques** | ⚠️ | Nothing to impute, so **no technique is ever demonstrated** |
| Identify and remove duplicate records | ✅ | 6,897 removed |
| Detect inconsistent data | ✅ | 46 conflicting-label texts, 112 rows |
| Identify noisy data and potential outliers | ✅ | §3.4 |
| Apply techniques to handle outliers | ✅ | fixed 1,000-char / 5-char cut-offs, justified |
| Perform data cleaning | ✅ | §3.2, full log in §3.6 |
| Explain the preprocessing methods used | ✅ | best-written section in the report |
| Compare dataset before and after | ✅ | §3.7 + `part3_before_after.png` |
| **Explain why each technique was chosen** | ✅ | §3.4 even argues *against* the IQR rule |

**Verdict: MOSTLY MET.** The justification quality is genuinely above average. The only hole is that "missing values" has nothing to show.

---

### Part 4 · Data Transformation and Exploration (Student 3)

| Requirement | Status | Evidence / note |
|---|---|---|
| Identify attributes requiring transformation | ✅ | §4.1 |
| Apply appropriate transformation techniques | ✅ | TF-IDF |
| **Normalization / standardization** | ⚠️ | Explained as unnecessary — correct, but nothing is demonstrated |
| **Encode categorical attributes** | ⚠️ | Explained as not applicable |
| **Feature selection or feature engineering** | ❌ | A representation comparison is not feature selection. TF-IDF is standard, not engineered. |
| **Explore relationships between important attributes** | ❌ | With 2 columns the only possible relationship is *text length vs class*. That is the entire §4.2. |
| Create meaningful charts | ✅ | 3 figures |
| Explain patterns observed | ❌ | **§4.3 log-odds table is built on broken tokens** — top "negative words" are `mi`, `gg`, `mii`, `ah`, `អា`, `អញ` (truncated fragments, not sentiment words) |

**Verdict: PARTIAL — the weakest part.** Three of its nine requirements are effectively unmet, and the one real analysis it produces contains visibly wrong output.

---

### Part 5 · Data Mining Algorithm Implementation (Student 4)

| Requirement | Status | Evidence / note |
|---|---|---|
| Identify the data mining task | ✅ | 3-class supervised classification |
| Select suitable algorithms | ✅ | 3 selected |
| Explain theoretical background | ✅ | §5.1 — Bayes, hinge loss, softmax all correct |
| Explain why appropriate | ✅ | §5.1 |
| **Implement at least TWO algorithms** | ✅ | Three |
| Configure parameters | ✅ | §5.2, full tuning table in `results/` |
| Execute on the prepared dataset | ✅ | Real runs, real timings |
| Record results | ✅ | JSON + CSV + NPZ |
| Explain implementation workflow | ✅ | §5.3 — correctly says "fitting TF-IDF on full data would leak" |
| **Screenshots or visual evidence** | ⚠️ | No terminal screenshots. Reproducible code is stronger evidence, but the rubric literally says *screenshots* |

**Verdict: MET — the strongest section.** Cheap win: add 3–4 terminal screenshots.

---

### Part 6 · Model Evaluation and Comparison (Student 5)

| Requirement | Status | Evidence / note |
|---|---|---|
| Identify appropriate evaluation methods | ✅ | §6.1 |
| Apply suitable metrics | ✅ | accuracy, macro P/R/F1, weighted F1, ROC-AUC, κ, MCC, confusion matrix, McNemar |
| Explain the meaning of results | ✅ | §6.1 + §6.3 |
| Compare the algorithms | ✅ | §6.2 |
| **Identify the best-performing algorithm on appropriate evidence** | ⚠️ | §6.5 concludes SVM vs Logistic Regression are **statistically identical (p = 0.81)** — then §6.6 still declares SVM "the best model" on a 0.002 gap. Self-contradictory. |
| Advantages and disadvantages | ✅ | §6.6 |
| Causes of poor performance / limitations | ✅ | §6.6 |
| **Reference point (trivial baseline)** | ❌ | Never reported. 45.11% of the data is "positive", so *always predict positive* = **45.1% accuracy**. The 81.3% figure means nothing without it. |

**Verdict: MOSTLY MET.** Technically the most impressive section — but one contradiction and one missing baseline.

---

### Part 7 · Results Visualization and Knowledge Discovery (Student 6)

| Requirement | Status | Evidence / note |
|---|---|---|
| Present important results | ✅ | §7.1–7.3 |
| Create meaningful visualizations | ✅ | 3 figures; SVG-quality but see Slide note below |
| Identify interesting patterns | ⚠️ | Word patterns come from the broken tokenizer |
| Explain the knowledge discovered | ⚠️ | Five "insights" in §7.4, but **insight #1 is false** |
| **Relate findings to the original research questions** | ✅ | §7.5 answers all three |
| Real-world applications | ✅ | §7.3, §8.4 |
| Discuss unexpected findings | ⚠️ | Asserts labels are wrong in 6 examples — **never verified** |
| **Internal consistency** | ❌ | RQ3 says "negative comments are short". Part 4's own table: negative median **61**, neutral **31**. Neutral is the short class. |

**Verdict: PARTIAL.** Structure is right, content is contaminated by the tokenizer bug and one unverified claim.

---

### Part 8 · Conclusion and Presentation (all members; presented by Student 1)

| Requirement | Status | Evidence / note |
|---|---|---|
| Summarize the project | ✅ | §8.1 |
| Review original objectives | ✅ | §8.2 |
| Summarize techniques applied | ✅ | §8.1 |
| Present most important findings | ⚠️ | Inherits the false headline |
| Were objectives achieved | ✅ | §8.2 |
| Project limitations | ✅ | §8.3 — honest, six limitations |
| Recommendations | ✅ | §8.4 |
| **Prepare the final presentation** | ⚠️ | 12 slides exist, but no speaker notes, no per-student slide assignment, cover still says "Group 1 (rename…)" |
| **Every student must speak, and answer questions on any part** | ❌ | Nothing in the repo prepares six people to present |

**Verdict: PARTIAL.**

---

## PART 2 — Submission checklist (Instruction §8)

| Item | Required | Status |
|---|---|---|
| 1. Final report | PDF, Parts 1–8 | ✅ `report/Khmer_Sentiment_Final_Report.pdf` — 24 pages |
| 2. Original dataset | raw file | ✅ `data/raw/khmer_social_comments_raw.csv` |
| 3. Cleaned dataset | post-preprocessing | ✅ `data/cleaned/khmer_social_comments_cleaned.csv` |
| 4. Source code | `.ipynb`/`.py`/`.ows` | ✅ `src/*.py`, 7 scripts, run in order |
| 5. Experimental results | tables, charts, metrics | ✅ `results/` + `figures/` |
| 6. Presentation slides | `.pptx` | ✅ `report/Khmer_Sentiment_Slides.pptx` — 12 slides, needs work |
| 7. References | all sources | ✅ 8 references |
| Report structure (Cover → TOC → Parts 1–8 → References → Appendices) | required | ✅ all present |
| **File naming `GroupName_DataMining_FinalProject`** | required | ❌ currently `Group1_…` |
| **Dataset approved by instructor** | required | ❌ **not done** |

---

## PART 3 — ⚠️ The instruction document contradicts itself

`Instruction.docx` gives two different student→part mappings:

- **The table in §3.1 says:** Student 1 → Part 2, Student 2 → Part 3, Student 3 → Part 4, Student 4 → Part 5, Student 5 → Part 6, Student 6 → Part 7
- **The section headings say:** "PART 2 … Responsible: Student 2" and "PART 3 … Responsible: Student 2"

The headings assign **both** Part 2 and Part 3 to Student 2, leaving Student 1 with nothing but the presentation.

**Use the table's one-to-one mapping** (each student owns exactly one part), and ask the instructor to confirm in one line. Do not discover this during the Q&A.

---

## PART 4 — Is the dataset enough? (direct answer)

**Enough to make Parts 5, 6 and 7 work. Not enough to make Parts 2, 3 and 4 look good. Do not throw it away.**

| Criterion | Verdict |
|---|---|
| Records | ✅ 18,704 cleaned — plenty |
| Attributes | ❌ **2** — the single biggest weakness |
| Provenance | ❌ empty dataset card, no paper, no author |
| Licence | ❌ unstated — an approval risk |
| Metadata | ❌ no date, platform, author or topic |
| Labels verified | ❌ nobody knows who labelled it |

### The fix that costs nothing: use the data you already have

Your friend already downloaded **3,209 real Khmer YouTube comments** from 28 videos, across 8 topics, with **8 columns** (`comment_id, video_id, video_title, author, text, like_count, published_at, topic`), and built a **stratified 900-comment labelling sheet** with a written labelling protocol. The `label` column is completely empty. He abandoned it.

**Do not rerun everything. Add it as a second, independent dataset.**

| What it gives you | Which requirement it repairs |
|---|---|
| An 8-column attribute table with numerical, categorical and ordinal types | Part 2 |
| A genuinely original dataset (nobody else in the class will have one) | §6 dataset quality |
| A cross-platform validation set: train on Hugging Face data, test on YouTube data | Part 6, Part 7 |
| **Measured** inter-annotator agreement → turns "the labels are noisy" from an assertion into evidence | Part 7 |
| Real metadata → accuracy by topic, by comment likes, by year | Part 7 |
| Real provenance → the licence problem disappears | **approval** |

Cost: 900 rows ÷ 6 people = **150 comments each ≈ 2 hours per person.** That is the cheapest 10 marks in this project.

---

## PART 5 — Priority order

| # | Task | Time | Why |
|---|---|---|---|
| 1 | Get the dataset approved in writing (use Appendix A) | 1 h | Only thing that can void the project |
| 2 | `token_pattern=r"[^\s]+"` → rerun Parts 4–8 → rewrite prose | 3 h | Fixes Parts 4, 7, 8 and Slide 7 |
| 3 | Add the 45.1% majority-class baseline | 20 min | Protects Part 6, free marks |
| 4 | Fix the "best model" contradiction (say: SVM and LR are statistically tied; SVM chosen for speed/interpretability, LR for probability output) | 20 min | Removes a self-inflicted wound |
| 5 | Label 900 rows together → agreement score + YouTube validation table | 1 day | Repairs Parts 2, 6, 7 and the dataset risk |
| 6 | Rebuild slides: 8 sections, one per part, speaker notes, real names | 4 h | Instruction §10 |
| 7 | Terminal screenshots for Part 5 | 20 min | Rubric literally asks |
| 8 | Redraw figures for slides (one panel per figure, large fonts) | 2 h | Current 3-panel figures are unreadable on a projector |
| 9 | Delete leftovers, rename folder, fill the cover page, commit in stages | 1 h | Instruction §8–9 |

---

## APPENDIX A — Dataset approval request (send as-is)

> Dear [Instructor],
>
> For our final project (Topic 6, Social Media Sentiment Analysis) we intend to use the publicly available *Khmer-Profanity* corpus (5oni7a/Khmer-Profanity, Hugging Face), 25,668 Khmer comments with three sentiment labels, plus 3,209 Khmer YouTube comments that we collected ourselves and are labelling manually with a written protocol.
>
> May we confirm that this is acceptable before we proceed with implementation?
>
> - Dataset: https://huggingface.co/datasets/5oni7a/Khmer-Profanity
> - The uploader does not state a licence. We will not redistribute the raw text beyond the course submission.
> - No personal data is collected: no usernames or profiles are published in our dataset; comments are public text only.
> - We will report inter-annotator agreement on our own 900-comment labelled sample.
>
> Thank you,
> Group 1

---

## APPENDIX B — Five questions the examiner will ask, and the answers

**Q: What kind of attribute types does your dataset have?**
"The Hugging Face corpus has one unstructured-text attribute and one ordinal target. That is a limitation of text classification, so we added a second self-collected dataset with eight columns — text, video topic, like count, publish date, video id, author handle (not published), comment id — which gives us numerical, categorical and ordinal attributes."

**Q: You got 81% accuracy — is that good?**
"Always predicting the majority class scores 45.1%, so 81.3% is a real gain of 36 points. It is usable for triage and trend monitoring, not for automatic decisions."

**Q: Why did you choose Linear SVM if Logistic Regression is statistically tied?**
"McNemar gives p = 0.81, so we cannot separate them on accuracy. We report honestly that they are tied; SVM is chosen because it trains in 10 seconds and its weights are directly interpretable per feature."

**Q: Your character n-gram result — how did you choose the tokenizer?**
"Initially we used scikit-learn's default `token_pattern`, which splits Khmer at every combining vowel and destroys words like ឆ្ងាញ់. After switching to a whitespace tokenizer, word n-grams improved from 0.60 to 0.81 macro F1 and slightly overtook character n-grams. The union of both is best at 0.82."

**Q: How do you know some labels are wrong?**
"We hand-labelled 900 comments from a different platform under a written protocol, with two annotators per comment, and measured agreement of κ = ___. On comments where both annotators agreed, the dataset label matched only ___% of the time."

*(Fill the two blanks in task #5. Until then, do not claim label noise.)*
