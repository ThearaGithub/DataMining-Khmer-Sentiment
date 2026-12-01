"""PART 3 - Data preprocessing.

Cleans the raw Khmer comment dataset and documents every decision:
missing values, inconsistent text, duplicates, label conflicts, noise and
length outliers. Produces the cleaned dataset used by Parts 4-7 and a
before/after comparison.

Run:  python src/02_preprocess.py
"""
from __future__ import annotations

import html
import re
import sys
import unicodedata

import pandas as pd

from common import (
    CLEAN_FILE,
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

URL_RE = re.compile(r"(https?://\S+|www\.\S+)", re.IGNORECASE)
EMAIL_RE = re.compile(r"\S+@\S+\.\S+")
HTML_TAG_RE = re.compile(r"<[^>]+>")
INVISIBLE_RE = re.compile(r"[\u200b-\u200f\u202a-\u202e\u2060\ufeff]")
SPACE_RE = re.compile(r"\s+")
REPEAT_PUNCT_RE = re.compile(r"([!?.,])\1{2,}")
KHMER_RE = re.compile(r"[\u1780-\u17ff]")
LATIN_RE = re.compile(r"[A-Za-z]")
LETTER_RE = re.compile(r"[^\W\d_]", re.UNICODE)


def language_type(text: str) -> str:
    khmer, latin = bool(KHMER_RE.search(text)), bool(LATIN_RE.search(text))
    if khmer and latin:
        return "Mixed"
    return "Khmer" if khmer else "Latin-only"


def clean_text(text: str) -> str:
    text = unicodedata.normalize("NFC", text)
    text = INVISIBLE_RE.sub("", text)
    text = HTML_TAG_RE.sub(" ", text)
    text = html.unescape(text)
    text = URL_RE.sub(" ", text)
    text = EMAIL_RE.sub(" ", text)
    text = REPEAT_PUNCT_RE.sub(r"\1\1", text)
    text = SPACE_RE.sub(" ", text).strip()
    return text


def main() -> None:
    banner("PART 3 - DATA PREPROCESSING")
    raw = pd.read_csv(RAW_FILE).rename(columns={"Texts": "text", "Labels": "label"})
    raw.columns = [c.strip().lower() for c in raw.columns]
    raw["text"] = raw["text"].astype(str)
    raw["label"] = raw["label"].astype(str).str.strip().str.lower()

    df = raw.copy()
    log = [{"step": 0, "action": "Raw dataset as downloaded", "rows": len(df)}]

    def record(step: int, action: str, before: int) -> None:
        log.append({"step": step, "action": action, "rows_removed": before - len(df), "rows": len(df)})

    # 1. missing values ---------------------------------------------------
    before = len(df)
    df = df.dropna(subset=["text", "label"])
    df = df[df["text"].str.strip().str.len() > 0]
    record(1, "Removed missing / empty comments and labels", before)

    # 2. inconsistent / noisy text ---------------------------------------
    before = len(df)
    df["text"] = df["text"].map(clean_text)
    # drop rows that lost all content, or that contain no letters at all
    # (pure numbers, pure punctuation, deleted-comment placeholders)
    df = df[df["text"].str.len() >= 3]
    df = df[df["text"].map(lambda t: bool(LETTER_RE.search(t)))]
    record(2, "Normalised Unicode, stripped HTML/URLs/e-mails, invisible "
              "characters, repeated punctuation; dropped letter-less rows", before)

    # 3. unknown / inconsistent labels ------------------------------------
    before = len(df)
    df = df[df["label"].isin(LABELS)]
    record(3, f"Kept only the three valid labels {LABELS}", before)

    # 4. conflicting labels ------------------------------------------------
    # A text that appears with two different labels carries no reliable
    # ground truth, so both copies are removed instead of guessing. This has
    # to run before de-duplication, otherwise only one of the copies survives.
    before = len(df)
    conflicts = df.groupby("text")["label"].transform("nunique") > 1
    n_conflict_texts = int(df.loc[conflicts, "text"].nunique())
    df = df[~conflicts]
    record(4, "Removed texts annotated with contradictory labels", before)

    # 5. duplicate comments ------------------------------------------------
    before = len(df)
    df = df.drop_duplicates(subset=["text"], keep="first")
    record(5, "Removed duplicate comment texts (kept first occurrence)", before)

    # 6. length outliers ---------------------------------------------------
    # 99.9% of unique comments are <= 703 characters, but the longest row is
    # 9,137 characters: pasted multi-comment blocks, not single comments.
    # They are removed with a fixed 1,000-character cut-off (0.03% of rows).
    # Comments shorter than 5 characters (e.g. "អរគុណ") carry almost no
    # learnable context and are removed as well.
    before = len(df)
    df = df.reset_index(drop=True)
    upper, lower = 1000, 5
    n_upper = int((df["text"].str.len() > upper).sum())
    n_lower = int((df["text"].str.len() < lower).sum())
    df = df[(df["text"].str.len() >= lower) & (df["text"].str.len() <= upper)]
    record(
        6,
        f"Removed length outliers (> {upper} chars: {n_upper} pasted "
        f"blocks; < {lower} chars: {n_lower} fragments)",
        before,
    )

    # 7. final tidy + language flag ---------------------------------------
    # Khmer social media is code-switched; Latin-only comments are kept and
    # flagged instead of deleted, so the model can be audited per language.
    before = len(df)
    df["text"] = df["text"].map(lambda t: SPACE_RE.sub(" ", t).strip())
    df = df[df["text"].str.len() >= 3].copy()
    df["language"] = df["text"].map(language_type)
    record(7, "Final trim; flagged language (Khmer / Mixed / Latin-only)", before)

    df = df.reset_index(drop=True)
    df.insert(0, "comment_id", [f"C{i:05d}" for i in range(1, len(df) + 1)])
    df["char_len"] = df["text"].str.len()
    df["token_count"] = df["text"].str.split().str.len()
    df["exclamations"] = df["text"].str.count("!")
    df["questions"] = df["text"].str.count(r"\?")
    df["source"] = "5oni7a/Khmer-Profanity (Hugging Face)"
    df = df.rename(columns={"label": "sentiment"})
    df.to_csv(CLEAN_FILE, index=False, encoding="utf-8-sig")

    # ---- before / after summary -----------------------------------------
    raw_counts = raw["label"].value_counts().reindex(LABELS).fillna(0).astype(int)
    clean_counts = df["sentiment"].value_counts().reindex(LABELS).fillna(0).astype(int)
    report = {
        "raw_rows": int(len(raw)),
        "clean_rows": int(len(df)),
        "rows_removed_total": int(len(raw) - len(df)),
        "pct_retained": round(100 * len(df) / len(raw), 2),
        "class_counts_before": raw_counts.to_dict(),
        "class_counts_after": clean_counts.to_dict(),
        "duplicates_removed": int(raw.duplicated(subset=["text"]).sum()),
        "conflicting_texts_removed": n_conflict_texts,
        "length_outlier_bounds": {"lower": lower, "upper": round(float(upper), 1)},
        "length_outliers_removed": {"too_long": n_upper, "too_short": n_lower},
        "missing_values_after": int(df.isna().sum().sum()),
        "duplicates_after": int(df.duplicated(subset=["text"]).sum()),
        "length_before": {
            "mean": round(float(raw["text"].str.len().mean()), 1),
            "median": float(raw["text"].str.len().median()),
            "max": int(raw["text"].str.len().max()),
        },
        "length_after": {
            "mean": round(float(df["char_len"].mean()), 1),
            "median": float(df["char_len"].median()),
            "max": int(df["char_len"].max()),
        },
        "language_counts": {k: int(v) for k, v in df["language"].value_counts().items()},
        "vocabulary_before": int(len({w for t in raw["text"] for w in t.split()})),
        "vocabulary_after": int(len({w for t in df["text"] for w in t.split()})),
        "log": log,
    }
    save_json(report, "part3_preprocessing_report.json")

    print(pd.DataFrame(log).to_string(index=False))
    print(f"\nRaw rows     : {len(raw):,}")
    print(f"Clean rows   : {len(df):,}  ({report['pct_retained']}% retained)")
    print(f"Class counts : {clean_counts.to_dict()}")
    print(f"Language mix : {report['language_counts']}")
    print(f"Missing after: {report['missing_values_after']}   Duplicates after: {report['duplicates_after']}")
    print(f"Saved cleaned dataset -> {CLEAN_FILE.relative_to(CLEAN_FILE.parents[2])}")

    # ---- before/after figure --------------------------------------------
    fig, axes = plt.subplots(1, 3, figsize=(14, 4.2))

    x = range(len(LABELS))
    w = 0.38
    axes[0].bar([i - w / 2 for i in x], raw_counts.values, w, label="Before", color="#adb5bd")
    axes[0].bar([i + w / 2 for i in x], clean_counts.values, w, label="After",
                color=[PALETTE[k] for k in LABELS])
    axes[0].set_xticks(list(x), LABELS)
    axes[0].set_title("Class distribution before / after")
    axes[0].set_ylabel("Comments")
    axes[0].legend(frameon=False)

    axes[1].hist(raw["text"].str.len().clip(upper=500), bins=50, color="#adb5bd", alpha=0.85,
                 label="Before")
    axes[1].hist(df["char_len"].clip(upper=500), bins=50, color="#457b9d", alpha=0.7,
                 label="After")
    axes[1].set_title("Comment length distribution")
    axes[1].set_xlabel("Characters (clipped at 500)")
    axes[1].set_ylabel("Frequency")
    axes[1].legend(frameon=False)

    removed = raw_counts - clean_counts
    axes[2].bar(LABELS, removed.values, color=["#d1495b", "#8d99ae", "#2a9d8f"])
    axes[2].set_title("Rows removed per class")
    axes[2].set_ylabel("Removed comments")
    for i, v in enumerate(removed.values):
        axes[2].text(i, v + max(removed.values) * 0.02, f"{int(v):,}", ha="center", fontsize=9)

    fig.suptitle("Part 3 - Dataset before and after preprocessing", fontweight="bold")
    fig.tight_layout()
    out = FIGURES / "part3_before_after.png"
    fig.savefig(out)
    plt.close(fig)
    print(f"saved -> {out.relative_to(out.parents[1])}")


if __name__ == "__main__":
    sys.exit(main())
