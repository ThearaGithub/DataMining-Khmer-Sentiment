"""PART 2 - Dataset collection and understanding.

Downloads the Khmer social-media comment dataset (5oni7a/Khmer-Profanity,
Hugging Face) and produces the dataset description, attribute table,
dimensions, statistical summaries and initial EDA charts.

Run:  python src/01_collect_data.py
"""
from __future__ import annotations

import sys
import urllib.request

import pandas as pd

from common import (
    DATASET_PAGE,
    DATASET_URL,
    FIGURES,
    LABELS,
    PALETTE,
    RAW_FILE,
    banner,
    save_json,
    setup_matplotlib,
)

setup_matplotlib()
import matplotlib.pyplot as plt


def download() -> None:
    if RAW_FILE.exists():
        print(f"Raw file already present: {RAW_FILE.name}")
        return
    print(f"Downloading dataset from {DATASET_URL}")
    urllib.request.urlretrieve(DATASET_URL, RAW_FILE)
    print(f"Saved -> {RAW_FILE}")


def main() -> None:
    banner("PART 2 - DATASET COLLECTION AND UNDERSTANDING")
    download()

    raw = pd.read_csv(RAW_FILE)
    print(f"Raw shape: {raw.shape[0]:,} rows x {raw.shape[1]} columns")
    print(f"Columns: {raw.columns.tolist()}")

    df = raw.rename(columns={"Texts": "text", "Labels": "label"})
    df.columns = [c.strip().lower() for c in df.columns]
    df["text"] = df["text"].astype(str)

    # ---- attribute description table -------------------------------------
    attributes = [
        {
            "attribute": "text",
            "type": "Categorical (unstructured text)",
            "description": (
                "A Khmer comment / review sentence. Words are already separated "
                "by spaces (Khmer word segmentation applied), so the text is a "
                "sequence of segmented tokens rather than raw script."
            ),
            "example": df["text"].iloc[0],
        },
        {
            "attribute": "label",
            "type": "Ordinal / class label (target)",
            "description": (
                "Overall sentiment polarity of the comment: negative < neutral "
                "< positive. Three balanced classes, 1/3 of the raw rows each."
            ),
            "example": df["label"].iloc[0],
        },
    ]

    counts = df["label"].value_counts().reindex(LABELS)
    lengths = df["text"].str.len()
    tokens = df["text"].str.split().str.len()

    summary = {
        "dataset_name": "Khmer-Profanity (Khmer sentiment comments)",
        "source_page": DATASET_PAGE,
        "download_url": DATASET_URL,
        "license": "Not stated by the uploader (research/educational use)",
        "language": "Khmer (km), some code-switched English",
        "domain": "Social-media style Khmer comments and food/dining reviews",
        "n_rows": int(df.shape[0]),
        "n_columns": int(df.shape[1]),
        "n_attributes_used": 2,
        "n_missing": int(df.isna().sum().sum()),
        "n_duplicate_texts": int(df.duplicated(subset=["text"]).sum()),
        "n_unique_texts": int(df["text"].nunique()),
        "class_counts": {k: int(v) for k, v in counts.items()},
        "class_share_pct": {k: round(100 * v / len(df), 2) for k, v in counts.items()},
        "char_len": {
            "mean": round(float(lengths.mean()), 2),
            "std": round(float(lengths.std()), 2),
            "min": int(lengths.min()),
            "median": float(lengths.median()),
            "max": int(lengths.max()),
            "q1": float(lengths.quantile(0.25)),
            "q3": float(lengths.quantile(0.75)),
        },
        "token_count": {
            "mean": round(float(tokens.mean()), 2),
            "median": float(tokens.median()),
            "max": int(tokens.max()),
        },
        "attributes": attributes,
        "quality_issues": [
            f"{int(df.duplicated(subset=['text']).sum()):,} duplicate comment texts "
            f"({100 * df.duplicated(subset=['text']).mean():.1f}% of rows).",
            f"{int(df['text'].duplicated(keep=False).sum()):,} rows share a text with "
            "another row; some of those share the same text with a different label "
            "(label conflicts).",
            "The raw file is exactly balanced (8,556 rows per class) while the "
            "de-duplicated data is not, so the balance was produced by "
            "resampling - duplicates must be removed before modelling.",
            "Labels are crowdsourced/weakly annotated: a number of comments carry "
            "the wrong polarity (labels are noisy), which caps achievable accuracy.",
            "No metadata (platform, date, author, likes). Only text + label are "
            "published, so no user can be re-identified.",
        ],
    }
    save_json(summary, "part2_dataset_summary.json")

    print("\nAttribute table")
    print(pd.DataFrame(attributes)[["attribute", "type", "description"]].to_string(index=False))
    print("\nClass counts (raw):", summary["class_counts"])
    print("Missing values:", summary["n_missing"])
    print("Duplicate texts:", summary["n_duplicate_texts"])
    print(
        "Text length (chars): mean %.1f, median %.0f, max %d"
        % (summary["char_len"]["mean"], summary["char_len"]["median"], summary["char_len"]["max"])
    )

    # ---- initial EDA charts ---------------------------------------------
    fig, axes = plt.subplots(1, 2, figsize=(11, 4))

    bars = axes[0].bar(counts.index, counts.values, color=[PALETTE[k] for k in counts.index])
    axes[0].set_title("Class distribution (raw data)")
    axes[0].set_ylabel("Number of comments")
    for bar, value in zip(bars, counts.values):
        axes[0].text(
            bar.get_x() + bar.get_width() / 2, value + 150, f"{value:,}",
            ha="center", fontsize=9,
        )
    axes[0].set_ylim(0, counts.max() * 1.15)

    axes[1].hist(lengths.clip(upper=600), bins=50, color="#457b9d", edgecolor="white")
    axes[1].set_title("Comment length (clipped at 600 characters)")
    axes[1].set_xlabel("Characters per comment")
    axes[1].set_ylabel("Frequency")
    fig.suptitle("Part 2 - Initial exploratory data analysis", fontweight="bold")
    fig.tight_layout()
    out = FIGURES / "part2_initial_eda.png"
    fig.savefig(out)
    plt.close(fig)
    print(f"  saved -> {out.relative_to(FIGURES.parent)}")


if __name__ == "__main__":
    sys.exit(main())
