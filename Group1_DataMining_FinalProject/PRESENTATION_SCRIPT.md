# Presentation Script

Companion to `report/Khmer_Sentiment_Slides.pptx` (12 slides).
Say it in your own words where you can. The figures are the part to keep exact; every one below is checked against `results/*.json`.

Target: **10 minutes speaking + 5 minutes questions.** Word counts assume about 140 words per minute.

Before the day: replace "Student 1–6" with real names on the cover and in the hand-offs, and rehearse the hand-offs at least twice so nobody waits for a cue.

---

## Slide 1 — Title · Student 1 · 0:40

Good morning. We are Group 1, and our project is sentiment analysis of Khmer social-media comments.

Our question is simple: can a classical data-mining pipeline tell whether a Khmer comment is negative, neutral or positive, and can it explain why?

One thing before we start, so there is no confusion later. Our comments come from food and restaurant discussion threads. They are not a sample of all Cambodian public opinion. We will come back to that limit at the end.

I will start with the problem and the data, then hand over to each member for their part.

## Slide 2 — The problem · Student 1 · 0:45

Why does this problem matter? Cambodians discuss brands, restaurants and services in Khmer, on Facebook and YouTube. That discussion is useful, but it arrives as thousands of comments a day, and nobody can read it all.

Khmer makes this harder than English. It is a low-resource language: there are few labelled datasets, and standard tools are built for space-separated words. Khmer does not write spaces between words.

So the task is a three-class classification problem, and the output has to be measurable, comparable and explainable. A number that cannot be explained does not help a business decide anything.

## Slide 3 — Research questions · Student 1 · 0:35

That gives us three research questions.

First, how accurately can classical classifiers separate the three sentiments on Khmer text?

Second, which text representation and which algorithm perform best, and why? That second half matters, because in this project the representation turned out to be the interesting part.

Third, which words and which error patterns characterise each class? Accuracy alone tells us how often we are right, not what the model is looking at.

## Slide 4 — Dataset · Student 1 · 0:45

Our dataset is the Khmer-Profanity corpus from Hugging Face. It is public, and it has twenty-five thousand six hundred and sixty-eight comments, each labelled negative, neutral or positive.

Two honest observations. The file has only two columns, text and label, so there is no date, no author and no topic. And the classes look perfectly balanced, one third each, which for real comments is suspicious rather than lucky.

It is suspicious because it is artificial. There are nearly six thousand nine hundred duplicate texts, and after cleaning we have eighteen thousand seven hundred and four unique comments instead. Student 2 will show what that did to the class balance.

## Slide 5 — Method · Student 2 and Student 3 · 1:00

Thank you. Here is the whole pipeline on one slide, and I will walk it left to right.

In Part 3 we normalise the Khmer Unicode, remove URLs and HTML, drop duplicate and conflicting rows, and cut off extreme lengths.

In Part 4 we compare text representations: word n-grams, character n-grams, and the union of both, all weighted with TF-IDF.

In Part 5 we train three classifiers, tuned with three-fold cross-validation.

In Part 6 we evaluate once on a held-out twenty percent of the data, with macro metrics and a McNemar test.

In Part 7 we look at feature weights and errors.

One technical point that decides whether the results are honest: TF-IDF is fitted on the training split only. If we fitted it on everything, the vocabulary would contain test words and every number after that would be inflated.

## Slide 6 — Cleaning · Student 2 · 0:50

Cleaning removed six thousand nine hundred and sixty-four rows, twenty-seven percent of the file. Almost all of that is duplicates, plus forty-six texts that carried two different labels.

This is the finding I want you to remember from my part. The raw file looked perfectly balanced at one-third per class. After removing duplicates, the real distribution is eight thousand four hundred and thirty-eight positive, seven thousand one hundred and fifty-eight negative, and only three thousand one hundred and eight neutral.

So the balance was manufactured by copying rows, and neutral is genuinely the smallest class, at seventeen percent. Every metric we report later is macro-averaged for exactly this reason. Student 3 will explain why the text representation mattered even more than the cleaning.

## Slide 7 — Tokenizer · Student 3 · 1:10

This is the most important slide in the presentation, and it is not about the algorithm.

Scikit-learn's default tokenizer splits text on a pattern that assumes words are separated by spaces and punctuation. Khmer writes no spaces between words, and it stacks combining vowels onto consonants. So the default tokenizer cut words at the first vowel. A word like *chhnganh*, meaning delicious, was chopped into fragments, and the fragments carried no meaning.

We compared four representations. With the default tokenizer, word features reached a macro F1 of 0.600. That is barely above guessing. With a whitespace tokenizer, which treats each space-delimited chunk as a word, the same model on word features reached 0.811. Character n-grams reached 0.807, and the union of word and character features reached 0.818.

Read that gap again: twenty-one points from a tokenizer setting. The difference between our three classifiers is about eight points, and most of that is Naive Bayes. So the representation mattered more than the model choice, and that is our answer to research question two.

## Slide 8 — Algorithms · Student 4 · 0:55

With the features fixed, we trained three classical classifiers.

Multinomial Naive Bayes is the fastest. It assumes features are independent, which is false for words in a sentence, and that is why it is the weakest of the three.

Linear SVM finds the maximum-margin boundary and uses balanced class weights, because our classes are imbalanced.

Logistic Regression gives calibrated probabilities through a softmax, which is useful when you want a confidence score rather than just a label.

All three see exactly the same sixty-one thousand five hundred and twenty-four TF-IDF values. We tuned each one with three-fold cross-validation, on the training split only, never on the test set.

## Slide 9 — Results · Student 5 · 1:00

These are the results on the held-out test set: three thousand seven hundred and forty-one comments the models never saw.

The leading model is the Linear SVM, at eighty-three point five percent accuracy and a macro F1 of 0.830. ROC-AUC is 0.946 and Cohen's kappa is 0.736.

But the reference point matters more than the headline. Always answering "positive" scores forty-five point one percent, because positive is the majority class. So eighty-three and a half percent is a real gain of about thirty-eight points, not a small improvement on a coin flip.

Naive Bayes is significantly worse; McNemar gives p below 0.001. The two linear models, SVM and Logistic Regression, are statistically tied, with p equal to 0.65. We report that as a tie. We keep the SVM because the slowest model trains in under ten seconds, and we would take Logistic Regression if we needed probabilities.

## Slide 10 — Errors · Student 5 · 0:45

Where is it wrong? Positive is the strongest class, at F1 0.852. Negative is slightly behind, at 0.824.

Neutral is the interesting one. Its recall is high, 0.842, but its precision is lower, 0.785. So the model finds most neutral comments, but it also absorbs comments that are really negative or positive. Neutral is where the ambiguity lives.

The errors are also concentrated at small decision margins. Median margin for a correct prediction is 1.5; for a wrong one it is 0.47. That is practically useful: low-margin comments are exactly the ones to send to a human reviewer.

## Slide 11 — What it learned · Student 6 · 0:50

Finally, what did the model actually learn?

For negative, the strongest features are blunt pronouns and direct criticism: *khok*, *anh*, *min*, *deol*. These are direct, confrontational words, not subtle sentiment.

For positive, the features are evaluation words: *lor*, *sart*, *chhnganh* — good, beautiful, delicious.

For neutral, the features are short factual statements with place vocabulary.

The important check is that this comes from the model's own weights, independently of the Part 4 log-odds analysis on raw counts, and the two agree. When two different methods point at the same words, the pattern is probably real and not an artefact of one model.

## Slide 12 — Conclusion · Student 1 · 0:55

To close.

We built a reproducible pipeline that classifies Khmer comments into three sentiments at eighty-three point five percent accuracy, against a forty-five point one percent baseline.

Our main finding is that text representation mattered more than algorithm choice: the tokenizer alone was worth twenty-one points of macro F1.

The system is useful for triage and trend monitoring, and for routing low-confidence comments to people. It is not suitable for automatic decisions about individuals.

We are explicit about four limits. The labels are noisy and unaudited. The data is one domain, food and restaurants. It has no metadata. And we have no transformer baseline yet, which is the obvious next step, together with verified annotations and aspect-based sentiment.

Thank you. We are happy to take questions on any part, and any member can answer.

---

## If you are running long

Cut, in this order: the last two bullets on Slide 8, the per-language detail on Slide 10, and the log-odds cross-check on Slide 11. Never cut the baseline on Slide 9 or the tokenizer finding on Slide 7 — those are the marks.

## If you are running short

Add the language breakdown from `results/part7_language_accuracy.csv`: Khmer comments 0.834 accuracy, Latin-only comments 0.862, mixed 0.769. The mixed group is small, thirteen comments, so do not over-read it.
