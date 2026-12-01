"""Validate the hand-labelled YouTube sheet and build the project dataset.

Input : data/labeling_youtube_sheet.csv   (label column filled by a human)
        data/raw/youtube_comments_raw.csv (comment metadata)
Output: data/raw/youtube_labeled.csv      (text/label + source columns)

Blank labels and rows marked 'skip' are dropped. Any other value outside
{positive, neutral, negative} is reported as an error so a typo cannot
silently become a class.

Run:  python src/00b_prepare_youtube.py
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

from common import DATA_RAW, ROOT, banner

SHEET = ROOT / "data" / "labeling_youtube_sheet.csv"
VALID = ["positive", "neutral", "negative"]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sheet", default=str(SHEET))
    ap.add_argument("--out", default=str(DATA_RAW / "youtube_labeled.csv"))
    args = ap.parse_args()

    banner("VALIDATE YOUTUBE LABELS")
    sheet = pd.read_csv(args.sheet, encoding="utf-8-sig")
    if "label" not in sheet.columns:
        sys.exit("Sheet has no 'label' column.")

    sheet["label"] = sheet["label"].fillna("").astype(str).str.strip().str.lower()
    notes = sheet.get("notes", pd.Series("", index=sheet.index)).fillna("").astype(str).str.strip().str.lower()

    skipped = sheet["label"].eq("") | sheet["label"].eq("skip") | notes.eq("skip")
    invalid = sheet[~skipped & ~sheet["label"].isin(VALID)]
    if len(invalid):
        print(f"  {len(invalid)} rows have an invalid label:")
        for _, row in invalid.head(20).iterrows():
            print(f"    row {row['row_id']}: {row['label']!r} -> {row['text'][:50]}")
        sys.exit("Fix these labels (positive / neutral / negative / skip) and re-run.")

    labelled = sheet[~skipped].copy()
    print(f"  filled rows : {len(labelled)} / {len(sheet)}")
    print(f"  skipped     : {int(skipped.sum())}")
    print("  class counts:", labelled["label"].value_counts().to_dict())

    missing = set(VALID) - set(labelled["label"])
    if missing:
        print(f"  WARNING: no rows labelled {sorted(missing)} - models cannot learn that class")

    meta = pd.read_csv(DATA_RAW / "youtube_comments_raw.csv", encoding="utf-8")
    # The sheet already carries video_title and topic; only pull what it lacks.
    merged = labelled.merge(
        meta[["comment_id", "video_id", "like_count"]],
        on="comment_id", how="left",
    )
    out = merged[["text", "label", "comment_id", "video_id", "video_title", "topic", "like_count"]]
    out.to_csv(args.out, index=False, encoding="utf-8")
    print(f"\n  saved -> {args.out}")
    print("  NEXT: python src/02_preprocess.py ... 07_report.py (dataset swap)")


if __name__ == "__main__":
    main()
