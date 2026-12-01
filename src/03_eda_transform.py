"""PART 4 - Data transformation and exploration.

Explores the cleaned data (class balance, comment length, distinctive words
per sentiment) and compares three text representations with a common
classifier, which is the feature-engineering decision Part 5 builds on.

Run:  python src/03_eda_transform.py
"""
from __future__ import annotations

import re
import sys
from collections import Counter

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.feature_selection import SelectKBest, chi2
from sklearn.model_selection import cross_validate, StratifiedKFold
from sklearn.pipeline import FeatureUnion, make_pipeline
from sklearn.svm import LinearSVC

from common import (
    CLEAN_FILE,
    FIGURES,
    LABELS,
    PALETTE,
    RESULTS,
    banner,
    save_json,
    setup_matplotlib,
)

setup_matplotlib()
import matplotlib.pyplot as plt

RANDOM_STATE = 42

# scikit-learn's default token_pattern is (?u)\b\w\w+\b. Khmer combining vowels
# and subscripts are not \w, so the default pattern cuts every word at its first
# vowel (e.g. "ឆ្ងាញ់" is dropped entirely, "ចង់" becomes "ចង"). Splitting on
# whitespace only keeps each Khmer word whole.
TOKEN_PATTERN = r"[^\s]+"
KHMER_RE = re.compile(r"[\u1780-\u17FF]")


def build_features(kind: str):
    word = TfidfVectorizer(
        ngram_range=(1, 2), min_df=2, sublinear_tf=True, token_pattern=TOKEN_PATTERN
    )
    # Deliberate control condition: scikit-learn's default token_pattern, kept
    # only to quantify how badly it destroys Khmer words.
    word_default = TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=True)
    char = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), min_df=3, sublinear_tf=True)
    return {
        "word_default": word_default,
        "word": word,
        "char": char,
        "union": FeatureUnion([("word", word), ("char", char)]),
    }[kind]


def distinctive_tokens(texts: pd.Series, labels: pd.Series, top_n: int = 12):
    """Log-odds ratio with informative Dirichlet prior (Monroe et al., 2008)."""
    token_counts = {lab: Counter() for lab in LABELS}
    totals = {lab: 0 for lab in LABELS}
    for text, lab in zip(texts, labels):
        tokens = text.split()
        token_counts[lab].update(tokens)
        totals[lab] += len(tokens)

    vocab = set().union(*token_counts.values())
    total_tokens = sum(totals.values())
    alpha = 0.5
    out = {}
    for lab in LABELS:
        other = {t: sum(token_counts[o][t] for o in LABELS if o != lab) for t in vocab}
        other_total = total_tokens - totals[lab]
        scores = {}
        for token in vocab:
            # Restrict the log-odds ranking to Khmer-script tokens: the corpus
            # also contains ~900 Latin-only comments whose romanised fragments
            # ("mi", "gg", "ah") would otherwise dominate the top of the list.
            if len(token) < 2 or not KHMER_RE.search(token):
                continue
            a = token_counts[lab][token] + alpha
            b = other[token] + alpha
            scores[token] = np.log((a / (totals[lab] + alpha * len(vocab))) /
                                   (b / (other_total + alpha * len(vocab))))
        ranked = sorted(scores.items(), key=lambda kv: kv[1], reverse=True)[:top_n]
        out[lab] = ranked
    return out


def main() -> None:
    banner("PART 4 - DATA TRANSFORMATION AND EXPLORATION")
    df = pd.read_csv(CLEAN_FILE)
    print(f"Cleaned data: {df.shape[0]:,} rows x {df.shape[1]} columns")
    print(f"Columns: {df.columns.tolist()}")

    counts = df["sentiment"].value_counts().reindex(LABELS)
    share = (100 * counts / len(df)).round(2)
    stats = (
        df.groupby("sentiment")["char_len"]
        .agg(["count", "mean", "median", "std", "min", "max"])
        .reindex(LABELS)
        .round(1)
    )
    print("\nClass balance:\n", pd.concat([counts.rename("rows"), share.rename("pct")], axis=1))
    print("\nComment length per class:\n", stats)

    # Kruskal-Wallis: does comment length differ by sentiment?
    from scipy.stats import kruskal

    groups = [df.loc[df["sentiment"] == lab, "char_len"] for lab in LABELS]
    h_stat, p_value = kruskal(*groups)

    # ---- distinctive tokens ---------------------------------------------
    top_tokens = distinctive_tokens(df["text"], df["sentiment"])
    print("\nMost distinctive words (log-odds) per class:")
    for lab in LABELS:
        print(f"  {lab:9s}: " + ", ".join(f"{w}({s:+.2f})" for w, s in top_tokens[lab][:8]))

    # ---- representation comparison --------------------------------------
    cv = StratifiedKFold(n_splits=3, shuffle=True, random_state=RANDOM_STATE)
    rows = []
    print("\nComparing text representations (Linear SVM, 3-fold CV)...")
    for kind in ("word_default", "word", "char", "union"):
        n_features = build_features(kind).fit_transform(df["text"]).shape[1]
        pipe = make_pipeline(
            build_features(kind), LinearSVC(C=1.0, class_weight="balanced")
        )
        res = cross_validate(
            pipe, df["text"], df["sentiment"], cv=cv,
            scoring=["accuracy", "f1_macro"], n_jobs=-1,
        )
        rows.append(
            {
                "representation": kind,
                "features": int(n_features),
                "accuracy_mean": round(float(res["test_accuracy"].mean()), 4),
                "accuracy_std": round(float(res["test_accuracy"].std()), 4),
                "f1_macro_mean": round(float(res["test_f1_macro"].mean()), 4),
                "f1_macro_std": round(float(res["test_f1_macro"].std()), 4),
                "fit_seconds": round(float(res["fit_time"].mean()), 2),
            }
        )
        print(f"  {kind:5s}  features={n_features:6,d}  "
              f"acc={rows[-1]['accuracy_mean']:.3f}  macro-F1={rows[-1]['f1_macro_mean']:.3f}")

    comp = pd.DataFrame(rows)
    comp.to_csv(RESULTS / "part4_representation_comparison.csv", index=False, encoding="utf-8-sig")

    # ---- feature selection ----------------------------------------------
    # Chi-square selection on the winning representation. It runs inside the
    # CV pipeline, so the selector only ever sees the training fold and cannot
    # leak test information into the feature ranking.
    n_union = int(comp.loc[comp["representation"] == "union", "features"].iloc[0])
    k_best = min(20_000, max(1, n_union - 1))
    print(f"\nFeature selection: union + chi2 SelectKBest(k={k_best:,}) ...")
    sel_pipe = make_pipeline(
        build_features("union"),
        SelectKBest(chi2, k=k_best),
        LinearSVC(C=1.0, class_weight="balanced"),
    )
    sel_res = cross_validate(
        sel_pipe, df["text"], df["sentiment"], cv=cv,
        scoring=["accuracy", "f1_macro"], n_jobs=-1,
    )
    selection = {
        "method": "SelectKBest(chi2)",
        "k": int(k_best),
        "n_features_before": n_union,
        "n_features_after": int(k_best),
        "retained_pct": round(100 * k_best / n_union, 2) if n_union else None,
        "accuracy_mean": round(float(sel_res["test_accuracy"].mean()), 4),
        "f1_macro_mean": round(float(sel_res["test_f1_macro"].mean()), 4),
        "fit_seconds": round(float(sel_res["fit_time"].mean()), 2),
    }
    print(f"  union + chi2  features {n_union:,} -> {k_best:,}"
          f"  acc={selection['accuracy_mean']:.3f}  macro-F1={selection['f1_macro_mean']:.3f}")

    save_json(
        {
            "n_rows": int(len(df)),
            "class_counts": {k: int(v) for k, v in counts.items()},
            "class_share_pct": {k: float(v) for k, v in share.items()},
            "imbalance_ratio": round(float(counts.max() / counts.min()), 2),
            "length_stats": stats.reset_index().to_dict(orient="records"),
            "kruskal_wallis": {"H": round(float(h_stat), 3), "p_value": float(p_value)},
            "distinctive_tokens": {k: [[w, round(float(s), 3)] for w, s in v] for k, v in top_tokens.items()},
            "representation_comparison": rows,
            "feature_selection": selection,
            "language_counts": {k: int(v) for k, v in df["language"].value_counts().items()},
        },
        "part4_eda_report.json",
    )

    # ---- figure 1: class balance + length by class ----------------------
    fig, axes = plt.subplots(1, 3, figsize=(14, 4.2))

    bars = axes[0].bar(LABELS, counts.values, color=[PALETTE[k] for k in LABELS])
    axes[0].set_title("Sentiment class balance (cleaned)")
    axes[0].set_ylabel("Comments")
    for bar, v in zip(bars, counts.values):
        axes[0].text(bar.get_x() + bar.get_width() / 2, v + 120, f"{v:,}\n({100*v/len(df):.1f}%)",
                     ha="center", fontsize=8.5)
    axes[0].set_ylim(0, counts.max() * 1.2)

    data = [df.loc[df["sentiment"] == lab, "char_len"].clip(upper=400) for lab in LABELS]
    bp = axes[1].boxplot(data, tick_labels=LABELS, patch_artist=True, showfliers=False)
    for patch, lab in zip(bp["boxes"], LABELS):
        patch.set_facecolor(PALETTE[lab])
        patch.set_alpha(0.75)
    p_label = "p < 1e-300" if p_value == 0 else f"p = {p_value:.1e}"
    axes[1].set_title(f"Comment length by class\nKruskal-Wallis {p_label}")
    axes[1].set_ylabel("Characters (clipped at 400)")

    lang = df["language"].value_counts()
    axes[2].barh(lang.index[::-1], lang.values[::-1], color="#457b9d")
    axes[2].set_title("Language mix of the comments")
    axes[2].set_xlabel("Comments")
    for i, v in enumerate(lang.values[::-1]):
        axes[2].text(v + 150, i, f"{v:,}", va="center", fontsize=9)

    fig.suptitle("Part 4 - Exploratory data analysis", fontweight="bold")
    fig.tight_layout()
    fig.savefig(FIGURES / "part4_class_and_length.png")
    plt.close(fig)

    # ---- figure 2: distinctive tokens -----------------------------------
    fig, axes = plt.subplots(1, 3, figsize=(15, 5.6))
    for ax, lab in zip(axes, LABELS):
        items = top_tokens[lab][:10][::-1]
        words = [w for w, _ in items]
        values = [s for _, s in items]
        ax.barh(words, values, color=PALETTE[lab])
        ax.set_title(f"Distinctive words - {lab}")
        ax.set_xlabel("log-odds vs. other classes")
        ax.tick_params(axis="y", labelsize=13)
    fig.suptitle("Which Khmer words signal each sentiment?", fontweight="bold")
    fig.tight_layout()
    fig.savefig(FIGURES / "part4_distinctive_words.png")
    plt.close(fig)

    # ---- figure 3: representation comparison ----------------------------
    fig, ax = plt.subplots(figsize=(8.6, 4.8))
    x = np.arange(len(comp))
    ax.bar(x - 0.2, comp["accuracy_mean"], 0.4, label="Accuracy", color="#457b9d",
           yerr=comp["accuracy_std"], capsize=4)
    ax.bar(x + 0.2, comp["f1_macro_mean"], 0.4, label="Macro F1", color="#2a9d8f",
           yerr=comp["f1_macro_std"], capsize=4)
    ax.set_xticks(x, ["Word\n(sklearn default)", "Word\n(Khmer-safe)",
                      "Char 2-5 grams", "Word + char\nunion"], fontsize=8)
    ax.set_ylim(0, 1)
    ax.set_ylabel("Cross-validated score")
    ax.set_title("Text representation comparison (Linear SVM, 3-fold CV)")
    ax.legend(frameon=False, ncols=2, loc="upper center", bbox_to_anchor=(0.5, -0.14))
    for i, row in comp.iterrows():
        ax.text(i - 0.2, row["accuracy_mean"] + 0.03, f"{row['accuracy_mean']:.3f}",
                ha="center", fontsize=8)
        ax.text(i + 0.2, row["f1_macro_mean"] + 0.03, f"{row['f1_macro_mean']:.3f}",
                ha="center", fontsize=8)
    fig.tight_layout()
    fig.savefig(FIGURES / "part4_representation_comparison.png")
    plt.close(fig)

    print("\nSaved figures: part4_class_and_length.png, part4_distinctive_words.png, "
          "part4_representation_comparison.png")
    print(f"Kruskal-Wallis on comment length: H = {h_stat:.2f}, p = {p_value:.2e}")


if __name__ == "__main__":
    sys.exit(main())
