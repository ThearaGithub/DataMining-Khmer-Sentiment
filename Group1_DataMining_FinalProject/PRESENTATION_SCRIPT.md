# Presentation Script

Companion to `report/Khmer_Sentiment_Slides.pptx` (21 slides: 19 spoken, 20 is References left up while questions are taken, 21 is the console proof shown only if asked).
Say it in your own words where you can. The figures are the part to keep exact; every one below is checked against `results/*.json`.

Target: **10 minutes speaking + 5 minutes questions.** Word counts assume about 140 words per minute.

Before the day: rehearse the hand-offs at least twice so nobody waits for a cue. Ownership below assumes the five-member split (Parts 1+2+8 / 3 / 4 / 7 / 5+6), with slide 6 shared.

---

## Slide 1 — Title · Sotheara · 0:35

Good morning. We are Group 1, and our project is sentiment analysis of Khmer social-media comments.

Our question is simple: can a classical data-mining pipeline tell whether a Khmer comment is negative, neutral or positive, and can it explain why?

One thing before we start, so there is no confusion later. Our comments come from food and restaurant discussion threads. They are not a sample of all Cambodian public opinion. We will come back to that limit at the end.

I will start with the problem and the data, then hand over to each member for their part.

## Slide 2 — The problem · Sotheara · 0:40

Why does this problem matter? Cambodians discuss brands, restaurants and services in Khmer, on Facebook and YouTube. That discussion is useful, but it arrives as thousands of comments a day, and nobody can read it all.

Khmer makes this harder than English. It is a low-resource language: there are few labelled datasets, and standard tools are built for space-separated words. Khmer does not write spaces between words.

So the task is a three-class classification problem, and the output has to be measurable, comparable and explainable. A number that cannot be explained does not help a business decide anything.

## Slide 3 — Research questions · Sotheara · 0:30

That gives us three research questions.

First, how accurately can classical classifiers separate the three sentiments on Khmer text?

Second, which text representation and which algorithm perform best, and why? That second half matters, because in this project the representation turned out to be the interesting part.

Third, which words and which error patterns characterise each class? Accuracy alone tells us how often we are right, not what the model is looking at.

## Slide 4 — Dataset · Sotheara · 0:40

Our dataset is the Khmer-Profanity corpus from Hugging Face. It is public, and it has twenty-five thousand six hundred and sixty-eight comments, each labelled negative, neutral or positive.

Two honest observations. The file has only two columns, text and label, so there is no date, no author and no topic. And the classes look perfectly balanced, one third each, which for real comments is suspicious rather than lucky.

It is suspicious because it is artificial. There are nearly six thousand nine hundred duplicate texts, and after cleaning we have eighteen thousand seven hundred and four unique comments instead. Sivcheng will show what that did to the class balance.

## Slide 5 — What one comment looks like · Sivcheng · 0:35

Before the pipeline, one comment, because everything after this refers to them.

"The crab salad is very delicious." Positive. "It is not good for your health." Negative. "Can you change it to a cheaper, fair price?" That one is a question, so it is neutral — not because the customer is unhappy, but because there is no sentiment in it.

Two things to notice. The label is a human judgement, not a fact. And the spaces between the Khmer words are word boundaries added by our cleaner, not typing errors — the model reads tokens, not raw script.

## Slide 6 — Method · Sivcheng and Youpheng · 0:45

Now the whole pipeline on one slide. I will walk it left to right.

In Part 3 we normalise the Khmer Unicode, remove URLs and HTML, drop duplicate and conflicting rows, and cut off extreme lengths.

In Part 4 we compare text representations: word n-grams, character n-grams, and the union of both, all weighted with TF-IDF.

In Part 5 we train three classifiers, tuned with three-fold cross-validation.

In Part 6 we evaluate once on a held-out twenty percent of the data, with macro metrics and a McNemar test.

In Part 7 we look at feature weights and errors.

One technical point that decides whether the results are honest: TF-IDF is fitted on the training split only. If we fitted it on everything, the vocabulary would contain test words and every number after that would be inflated.

## Slide 7 — Cleaning · Sivcheng · 0:40

Cleaning removed six thousand nine hundred and sixty-four rows, twenty-seven percent of the file. Almost all of that is duplicates, plus forty-six texts that carried two different labels.

This is the finding I want you to remember from my part. The raw file looked perfectly balanced at one-third per class. After removing duplicates, the real distribution is eight thousand four hundred and thirty-eight positive, seven thousand one hundred and fifty-eight negative, and only three thousand one hundred and eight neutral.

So the balance was manufactured by copying rows, and neutral is genuinely the smallest class, at seventeen percent. Every metric we report later is macro-averaged for exactly this reason. Youpheng will explain why the text representation mattered even more than the cleaning.

## Slide 8 — Tokenizer · Youpheng · 0:55

This is the most important slide in the presentation, and it is not about the algorithm.

Scikit-learn's default tokenizer splits text on a pattern that assumes words are separated by spaces and punctuation. Khmer writes no spaces between words, and it stacks combining vowels onto consonants. So the default tokenizer cut words at the first vowel. A word like *chhnganh*, meaning delicious, was chopped into fragments, and the fragments carried no meaning.

We compared four representations. With the default tokenizer, word features reached a macro F1 of 0.600. That is barely above guessing. With a whitespace tokenizer, which treats each space-delimited chunk as a word, the same model on word features reached 0.811. Character n-grams reached 0.807, and the union of word and character features reached 0.818.

Read that gap again: twenty-one points from a tokenizer setting. The difference between our three classifiers is about eight points, and most of that is Naive Bayes. So the representation mattered more than the model choice, and that is our answer to research question two.

## Slide 9 — Algorithms · Sela · 0:45

With the features fixed, we trained three classical classifiers.

Multinomial Naive Bayes is the fastest. It assumes features are independent, which is false for words in a sentence, and that is why it is the weakest of the three.

Linear SVM finds the maximum-margin boundary and uses balanced class weights, because our classes are imbalanced.

Logistic Regression gives calibrated probabilities through a softmax, which is useful when you want a confidence score rather than just a label.

All three see exactly the same sixty-one thousand five hundred and twenty-four TF-IDF values. We tuned each one with three-fold cross-validation, on the training split only, never on the test set.

## Slide 10 — Results · Sela · 0:50

These are the results on the held-out test set: three thousand seven hundred and forty-one comments the models never saw.

The leading model is the Linear SVM, at eighty-three point five percent accuracy and a macro F1 of 0.830. ROC-AUC is 0.946 and Cohen's kappa is 0.736.

But the reference point matters more than the headline. Always answering "positive" scores forty-five point one percent, because positive is the majority class. So eighty-three and a half percent is a real gain of about thirty-eight points, not a small improvement on a coin flip.

The chart breaks F1 down by class, and it shows where the weaknesses are: positive 0.85, negative 0.82, neutral 0.81.

Naive Bayes is significantly worse; McNemar gives p below 0.001. The two linear models, SVM and Logistic Regression, are statistically tied, with p equal to 0.65. We report that as a tie. We keep the SVM because the slowest model trains in under ten seconds, and we would take Logistic Regression if we needed probabilities.

## Slide 11 — Error analysis · Khann · 0:35

Where is it wrong? Positive is the strongest class, at F1 0.852. Negative is slightly behind, at 0.824.

Neutral is the interesting one. Its recall is high, 0.842, but its precision is lower, 0.785. So the model finds most neutral comments, but it also absorbs comments that are really negative or positive. Neutral is where the ambiguity lives.

The errors are also concentrated at small decision margins. Median margin for a correct prediction is 1.5; for a wrong one it is 0.47. That is practically useful: low-margin comments are exactly the ones to send to a human reviewer.

## Slide 12 — What it learned · Khann · 0:40

Finally, what did the model actually learn?

For negative, the strongest features are blunt pronouns and direct criticism: *khok*, *anh*, *min*, *deol*. These are direct, confrontational words, not subtle sentiment.

For positive, the features are evaluation words: *lor*, *sart*, *chhnganh* — good, beautiful, delicious.

For neutral, the features are short factual statements with place vocabulary.

The important check is that this comes from the model's own weights, independently of the Part 4 log-odds analysis on raw counts, and the two agree. When two different methods point at the same words, the pattern is probably real and not an artefact of one model.

## Slide 13 — Live check, neutral majority · Sela · 0:35

Before the conclusion, here is the model on comments it has never seen.

We opened a public furniture post with 96 comments in a browser, expanded the hidden comments and replies, and collected 64 comments that contain text.

Before scoring, we add Khmer word boundaries with `khmer-nltk`, the same segmented format the model was trained on. The model predicted 48 neutral, 12 positive and 4 negative — neutral is 75% of the thread. The badge above the chart says this in one line. Eight of the 64 sit below a 0.5 margin.

Read the chart, not the bars one by one. The low-margin comments at the bottom are all questions — can you lower the price, do you have instalments. The confident ones are short praise: beautiful, I will take one.

These comments have no labels, so this is not accuracy. It is the model working on new data, and it is the review queue from Part 6.

## Slide 14 — Live check, neutral top mood · Sela · 0:25

A second, smaller thread: 17 comments.

The model predicted 8 neutral, 6 negative and 3 positive. Neutral is the top mood at 47%, but it is not a majority; the badge makes that clear. Nine of the 17 sit below the 0.5 margin. Point at the red comment: the model calls friendly banter negative, which is a misread. The three positives are also low-margin banter.

Two threads, different sizes, one behaviour: low-margin comments go to a human reviewer.

## Slide 15 — Live check, negative majority · Sela · 0:25

One more thread, a public police news post, to check that the model can find all three moods in one place.

We loaded 33 comments from the 335-comment post. After Khmer word segmentation, the model predicted 23 negative, 8 neutral and 2 positive — a negative majority with all three classes in one thread. Nine of the 33 sit below the 0.5 margin.

Point at the two negative crops and the positive crop. The second positive sits at zero margin, so it still goes to a human reviewer, not straight to an automatic decision.

## Slide 16 — Live check, negative majority · Sela · 0:25

One more thread, a public VOD Khmer video post with 1.1K comments. We collected 592 public comments and segmented the Khmer words before scoring.

The model predicted 401 negative, 127 neutral and 64 positive — a clear negative majority. The negative median margin is 1.44, and 157 of the 592 sit below the 0.5 review margin.

Point at the three real comments: an insult, a factual statement with a party name, and a message about peace. This is the deployment result: the model finds a negative majority when the thread is negative, and still routes low-margin comments to a human.

## Slide 17 — Live check, positive top mood · Sela · 0:25

One last thread, a public Miss Sunflower post with 7.4K comments. We collected 101 public comments and segmented the Khmer words before scoring.

The model predicted 46 positive, 29 negative and 26 neutral — positive is the top class at 46%, though not over half, as the badge shows. The positive median margin is 0.78, and 38 of the 101 sit below the 0.5 review margin.

Point at the three real comments: praise, a neutral request, and a negative comment. The live checks now cover all three top moods: neutral, negative and positive. The next slide adds a positive-majority example.

## Slide 18 — Live check, positive majority · Sela · 0:25

A sixth thread, a public Khmer video post with 594 comments. We collected 38 text comments and segmented the Khmer words before scoring.

The model predicted 23 positive, 14 neutral and 1 negative — a positive majority of 60.5%, shown in the badge. Six of the 38 sit below the 0.5 review margin, and the single negative comment has a margin of only 0.03.

Point at the three real comments: praise, a neutral comparison, and the weak negative comment that still goes to a human reviewer. This is the positive-majority counterpart to the negative-majority slides.

## Slide 19 — Conclusion · Sotheara · 0:45

To close.

We built a reproducible pipeline that classifies Khmer comments into three sentiments at eighty-three point five percent accuracy, against a forty-five point one percent baseline.

Our main finding is that text representation mattered more than algorithm choice: the tokenizer alone was worth twenty-one points of macro F1.

The system is useful for triage and trend monitoring, and for routing low-confidence comments to people. It is not suitable for automatic decisions about individuals.

We are explicit about four limits. The labels are noisy and unaudited. The data is one domain, food and restaurants. It has no metadata. And we have no transformer baseline yet, which is the obvious next step, together with verified annotations and aspect-based sentiment.

Thank you. We are happy to take questions on any part, and any member can answer.

## Slide 20 — References · Sotheara · 0:00

Leave this up as the closing slide. It is not spoken: it is there so anyone can see where every number and method came from - the dataset card, Python libraries, khmer-nltk, McNemar's test and the two standard textbooks for TF-IDF, Naive Bayes and evaluation metrics. The full list, plus the reproducibility appendix, is in the report.

## Slide 21 — Backup, console proof · Sela · 0:00

Show this only if someone asks whether the pipeline really ran. Point at the screenshot and the saved results file; do not read the tuning grid aloud. The full console transcript is in Appendix C of the report.

---

## If you are running long

Cut, in this order: Slide 14 (the 17-comment thread), Slide 15 (the police post), the examples on Slide 5, the last two bullets on Slide 9, the per-language detail on Slide 11, and the log-odds cross-check on Slide 12. Never cut the baseline on Slide 10, the tokenizer finding on Slide 8, Slide 13, Slide 16, or Slide 18 — the live results on new data are the most convincing thing in the talk, and they cover all three top moods.

## If you are running short

Add the language breakdown from `results/part7_language_accuracy.csv`: Khmer comments 0.834 accuracy, Latin-only comments 0.862, mixed 0.769. The mixed group is small, thirteen comments, so do not over-read it.

---

# Presenter brief

Numbers to quote, who covers which slide, and the answers to prepare. Kept in the same file as the script so there is one document to open before presenting.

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
| 1-4 (title, problem, RQs, dataset) | Sotheara |
| 5-7 (comment examples, pipeline, cleaning) | Sivcheng (slide 6 with Youpheng) |
| 8 (tokenizer finding) | Youpheng |
| 9-10 (algorithms, results) | Sela |
| 11-12 (error analysis, what the model learned) | Khann |
| 13-18 (live check on new comments) | Sela |
| 19 (conclusion) | Sotheara closes |
| 20 (references) | Sotheara, left up for questions |
| 21 (backup, console proof) | Sela, only if asked |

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
