"""Score one comment thread with the trained model (live-demo helper).

Use this before adding a post to the demo: paste its comments into a file and
see the label mix. If the mix is all neutral the post makes a boring slide.

Input is either a ``.csv`` with a text column (default ``comment_text``, the
column the Facebook exports in ``fb_collect/`` use) or a ``.txt`` with one
comment per line.

Run:
    python src/demo_score.py ../fb_collect/comments_18fG4He7P8.csv
    python src/demo_score.py new_post.txt --out demo_new_post.csv

Writes ``results/<out>`` with every comment, its predicted label and the
decision-function margin (top score minus runner-up), sorted by margin so the
most confident rows are at the top.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from common import LABELS, MODELS, RESULTS


def segment_comments(comments: list[str]) -> list[str]:
    """Add Khmer word boundaries, as in the cleaned training data.

    The saved model was trained on text with spaces between Khmer words. Raw
    Facebook comments have no spaces, so word features mostly miss; segmenting
    them first gives the model the same input format it learned from.
    """
    try:
        from khmernltk import word_tokenize
    except ImportError as exc:
        raise SystemExit(
            "Live scoring needs Khmer word segmentation. Run: pip install khmer-nltk"
        ) from exc
    return [" ".join(word_tokenize(text)) for text in comments]


def load_comments(path: str, column: str) -> list[str]:
    if path.lower().endswith(".csv"):
        df = pd.read_csv(path, encoding="utf-8-sig")
        if column not in df.columns:
            raise SystemExit(f"Column {column!r} not in {path}. Found: {list(df.columns)}")
        series = df[column].astype(str)
    else:
        with open(path, encoding="utf-8-sig") as fh:
            series = pd.Series([line.strip() for line in fh])

    series = series[series.str.strip() != ""]
    return series.tolist()


def main() -> None:
    ap = argparse.ArgumentParser(description="Score a comment thread for the demo.")
    ap.add_argument("path", help="comments .csv or .txt")
    ap.add_argument("--column", default="comment_text", help="text column (csv only)")
    ap.add_argument("--out", default=None, help="output csv name in results/")
    args = ap.parse_args()

    raw_comments = load_comments(args.path, args.column)
    if not raw_comments:
        raise SystemExit("No non-empty comments found.")
    comments = segment_comments(raw_comments)

    model = joblib.load(MODELS / "best_sentiment_model.joblib")
    scores = np.asarray(model.decision_function(comments), dtype=float)
    labels = model.predict(comments)
    ordered = np.sort(scores, axis=1)[:, ::-1]
    margin = ordered[:, 0] - ordered[:, 1]

    df = pd.DataFrame({"comment": raw_comments, "label": labels, "margin": margin.round(2)})
    df = df.sort_values("margin", ascending=False).reset_index(drop=True)

    print(f"\n{len(df)} comments from {args.path}")
    for label in LABELS:
        count = int((df["label"] == label).sum())
        share = 100 * count / len(df)
        print(f"  {label:9s} {count:4d}  ({share:5.1f}%)")
    print(f"  median margin {df['margin'].median():.2f}")

    print("\nMost confident rows (good slide crops):")
    for _, row in df.head(5).iterrows():
        print(f"  [{row['label']:8s} {row['margin']:5.2f}] {row['comment'][:70]}")

    out = args.out or f"demo_{Path(args.path).stem}.csv"
    target = RESULTS / out
    df.to_csv(target, index=False, encoding="utf-8-sig")
    print(f"\n  saved -> {target}")


if __name__ == "__main__":
    sys.exit(main())
