"""PART 7 - Results visualization and knowledge discovery.

Turns the Part 5/6 predictions into interpretable findings: which words drive
each class, where the best model fails (language, comment length, confidence),
and what the error patterns say about Khmer sentiment.

Run:  python src/06_visualize.py
"""
from __future__ import annotations

import re
import sys

import joblib
import numpy as np
import pandas as pd

from common import (
    CLEAN_FILE,
    FIGURES,
    LABELS,
    MODELS,
    PALETTE,
    RESULTS,
    banner,
    save_json,
    setup_matplotlib,
)

setup_matplotlib()
import matplotlib.pyplot as plt

def main() -> None:
    banner("PART 7 - RESULTS VISUALIZATION AND KNOWLEDGE DISCOVERY")
    df = pd.read_csv(CLEAN_FILE)
    d = np.load(RESULTS / "part5_holdout.npz", allow_pickle=True)
    test_idx = d["test_index"]
    train_idx = d["train_index"]
    classes = list(d["classes"])
    y_true = pd.Series(d["y_test"], index=test_idx)
    y_pred = pd.Series(d["pred_svm"], index=test_idx)
    scores = d["score_svm"]

    test = df.loc[test_idx].copy()
    test["y_true"] = y_true.values
    test["y_pred"] = y_pred.values
    test["correct"] = test["y_true"] == test["y_pred"]
    test["pred_confidence"] = scores.max(axis=1)
    sorted_scores = np.sort(scores, axis=1)
    test["margin"] = sorted_scores[:, -1] - sorted_scores[:, -2]

    print(f"Test comments: {len(test):,} | accuracy: {test['correct'].mean():.4f}")

    # ---- 1. accuracy by language ----------------------------------------
    lang = (
        test.groupby("language")["correct"]
        .agg(["mean", "count"])
        .rename(columns={"mean": "accuracy", "count": "n"})
        .sort_values("n", ascending=False)
    )
    lang["accuracy"] = lang["accuracy"].round(4)
    lang.to_csv(RESULTS / "part7_language_accuracy.csv", encoding="utf-8-sig")
    print("\nAccuracy by language:\n", lang.to_string())

    # ---- 2. accuracy by comment length ----------------------------------
    bins = [0, 20, 40, 80, 150, 300, 1000]
    labels = ["<20", "20-39", "40-79", "80-149", "150-299", "300+"]
    test["length_bin"] = pd.cut(test["char_len"], bins=bins, labels=labels, right=False)
    by_len = test.groupby("length_bin", observed=False)["correct"].agg(["mean", "count"])
    print("\nAccuracy by comment length:\n", by_len.round(4).to_string())
    by_len.to_csv(RESULTS / "part7_length_accuracy.csv", encoding="utf-8-sig")

    # ---- 3. actual vs predicted distribution ----------------------------
    actual = test["y_true"].value_counts().reindex(LABELS)
    predicted = test["y_pred"].value_counts().reindex(LABELS)

    # ---- 4. strongest features of the production model ------------------"
    # The deployed model is a linear SVM over a word + character TF-IDF union.
    # Its largest coefficients name the patterns that push each class; together
    # with the word-level log-odds analysis of Part 4 they show what the model
    # actually reacts to.
    best_model = joblib.load(MODELS / "best_sentiment_model.joblib")
    coef = best_model.named_steps["clf"].coef_
    vocab = np.array(best_model.named_steps["tfidf"].get_feature_names_out())
    # Keep only readable patterns: at least two Khmer base letters (marks and
    # combining signs alone are uninterpretable) and no repeated feature.
    base_letter = re.compile(r"[\u1780-\u17b3]")
    top_words = {}
    for i, lab in enumerate(best_model.named_steps["clf"].classes_):
        picked, seen = [], set()
        for j in np.argsort(coef[i])[::-1]:
            # FeatureUnion prefixes names with the branch ("word__", "char__");
            # strip it so charts and the report show the readable n-gram only.
            feature = re.sub(r"^(word__|char__)", "", vocab[j].strip())
            key = re.sub(r"^[\u17b4-\u17d3]+", "", feature)
            if key in seen or len(base_letter.findall(feature)) < 2:
                continue
            seen.add(key)
            picked.append((feature, float(coef[i, j])))
            if len(picked) == 10:
                break
        top_words[lab] = picked
    print("\nStrongest word/character patterns per class:")
    for lab in LABELS:
        print(f"  {lab:9s}: " + " | ".join(w for w, _ in top_words[lab][:8]))

    # ---- 5. error examples ---------------------------------------------
    errors = test[~test["correct"]].copy()
    confident_errors = errors.sort_values("margin", ascending=False).head(8)
    examples = confident_errors[["comment_id", "text", "y_true", "y_pred", "margin", "char_len"]].copy()
    examples.columns = ["comment_id", "comment", "true_label", "predicted_label", "margin", "chars"]
    examples["margin"] = examples["margin"].round(3)
    examples.to_csv(RESULTS / "part7_error_examples.csv", index=False, encoding="utf-8-sig")
    print("\nMost confident mistakes (true -> predicted):")
    for _, row in examples.head(6).iterrows():
        print(f"  {row['true_label']:>8s} -> {row['predicted_label']:<8s} {row['comment'][:70]}")

    # ---- 6. confusion facts --------------------------------------------
    neutral_as_other = int(((test["y_true"] == "neutral") & (test["y_pred"] != "neutral")).sum())
    other_as_neutral = int(((test["y_true"] != "neutral") & (test["y_pred"] == "neutral")).sum())
    short_acc = float(test.loc[test["char_len"] < 20, "correct"].mean())
    long_acc = float(test.loc[test["char_len"] >= 150, "correct"].mean())
    margin_correct = float(test.loc[test["correct"], "margin"].median())
    margin_wrong = float(test.loc[~test["correct"], "margin"].median())

    save_json(
        {
            "accuracy": round(float(test["correct"].mean()), 4),
            "language_accuracy": lang.reset_index().to_dict(orient="records"),
            "length_accuracy": by_len.reset_index().astype({"mean": float, "count": int}).to_dict(orient="records"),
            "actual_distribution": {k: int(v) for k, v in actual.items()},
            "predicted_distribution": {k: int(v) for k, v in predicted.items()},
            "neutral_recall_misses": neutral_as_other,
            "neutral_false_alarms": other_as_neutral,
            "short_comment_accuracy": round(short_acc, 4),
            "long_comment_accuracy": round(long_acc, 4),
            "median_margin_correct": round(margin_correct, 3),
            "median_margin_wrong": round(margin_wrong, 3),
            "top_features": {k: [[w, round(s, 3)] for w, s in v] for k, v in top_words.items()},
        },
        "part7_insights.json",
    )

    # ---- figures --------------------------------------------------------
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.3))
    bars = axes[0].bar(lang.index, lang["accuracy"], color="#457b9d")
    axes[0].axhline(test["correct"].mean(), ls="--", color="#d1495b", label="overall accuracy")
    axes[0].set_ylim(0, 1)
    axes[0].set_ylabel("Accuracy")
    axes[0].set_title("Accuracy by language of the comment")
    for bar, (acc, n) in zip(bars, zip(lang["accuracy"], lang["n"])):
        axes[0].text(bar.get_x() + bar.get_width() / 2, acc + 0.02, f"{acc:.3f}\nn={n:,}",
                     ha="center", fontsize=8.5)
    axes[0].legend(frameon=False, fontsize=8, loc="lower right")

    x = np.arange(len(by_len))
    axes[1].bar(x, by_len["mean"], color="#2a9d8f")
    for i, (acc, n) in enumerate(zip(by_len["mean"], by_len["count"])):
        axes[1].text(i, acc + 0.02, f"{acc:.2f}\nn={int(n):,}", ha="center", fontsize=8)
    axes[1].set_xticks(x, [str(v) for v in by_len.index])
    axes[1].set_ylim(0, 1)
    axes[1].set_xlabel("Comment length (characters)")
    axes[1].set_ylabel("Accuracy")
    axes[1].set_title("Accuracy by comment length")

    fig.suptitle("Part 7 - Where the sentiment model succeeds and fails", fontweight="bold")
    fig.tight_layout()
    fig.savefig(FIGURES / "part7_accuracy_slices.png")
    plt.close(fig)

    fig, axes = plt.subplots(1, 2, figsize=(12, 4.3))
    x = np.arange(3)
    axes[0].bar(x - 0.2, actual.values, 0.4, label="Actual", color="#8d99ae")
    axes[0].bar(x + 0.2, predicted.values, 0.4, label="Predicted", color="#2a9d8f")
    axes[0].set_xticks(x, LABELS)
    axes[0].set_title("Actual vs predicted class distribution")
    axes[0].set_ylabel("Comments")
    axes[0].legend(frameon=False)

    bins_hist = np.linspace(0, test["margin"].max(), 30)
    axes[1].hist(test.loc[test["correct"], "margin"], bins=bins_hist, alpha=0.65,
                 label="Correct", color="#2a9d8f")
    axes[1].hist(test.loc[~test["correct"], "margin"], bins=bins_hist, alpha=0.65,
                 label="Wrong", color="#d1495b")
    axes[1].set_title("SVM decision margin: correct vs wrong predictions")
    axes[1].set_xlabel("Margin between the top two class scores")
    axes[1].set_ylabel("Comments")
    axes[1].legend(frameon=False)
    fig.suptitle("Part 7 - What the model over-predicts and how confident it is", fontweight="bold")
    fig.tight_layout()
    fig.savefig(FIGURES / "part7_distribution_and_margin.png")
    plt.close(fig)

    fig, axes = plt.subplots(1, 3, figsize=(14, 4.6))
    for ax, lab in zip(axes, LABELS):
        items = top_words[lab][:10][::-1]
        words = [w for w, _ in items]
        vals = [v for _, v in items]
        ax.barh(words, vals, color=PALETTE[lab])
        ax.set_title(f"Strongest patterns - {lab}")
        ax.set_xlabel("SVM weight")
        ax.tick_params(axis="y", labelsize=9)
    fig.suptitle("Character n-grams that push the classifier towards each sentiment",
                 fontweight="bold")
    fig.tight_layout()
    fig.savefig(FIGURES / "part7_top_features.png")
    plt.close(fig)

    print("\nSaved: part7_accuracy_slices.png, part7_distribution_and_margin.png, "
          "part7_top_features.png, part7_error_examples.csv")


if __name__ == "__main__":
    sys.exit(main())
