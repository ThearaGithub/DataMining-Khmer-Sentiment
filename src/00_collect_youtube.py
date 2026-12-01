"""Collect several thousand Khmer comments from YouTube (no API key).

Two stages:
  1. discover - search Khmer-language queries, keep videos with enough
     comments, de-duplicated across queries.
  2. harvest  - download comment threads for each video, keep only comments
     containing Khmer script, de-duplicate texts, append to the CSV after
     every video so a long run always leaves usable output.

Output: data/raw/youtube_comments_raw.csv

    python src/00_collect_youtube.py --videos 40 --max-comments 300

COMMENTS ARRIVE UNLABELLED. See data/LABELING_GUIDE.md.

Note: yt-dlp talks to YouTube as a client rather than through the official
Data API, so keep usage small and academic. The Data API v3 with a key is the
quota-managed alternative.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import pandas as pd

from common import DATA_RAW, banner

OUT_FILE = DATA_RAW / "youtube_comments_raw.csv"
KHMER_RE = re.compile(r"[\u1780-\u17ff]")

# Broad Khmer-language topics: entertainment, food, tech, news, sport.
QUERIES = [
    "ភាពយន្តខ្មែរ", "រឿងខ្មែរ", "កំប្លែងខ្មែរ", "បទចម្រៀងខ្មែរ",
    "ចម្រៀងស្រលាញ់", "ម្ហូបខ្មែរ", "ចំណីអាហារ", "ភោជនីយដ្ឋាន",
    "ព័ត៌មានកម្ពុជា", "កីឡាកម្ពុជា", "ទូរស័ព្ទ", "រថយន្ត",
    "សម្ផស្ស", "ទេសចរណ៍កម្ពុជា", "កសិកម្មខ្មែរ",
]


def run_ytdlp(args: list[str], timeout: int = 400) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "-m", "yt_dlp", "--no-warnings", *args],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout,
    )


def discover(per_query: int, min_comments: int) -> list[dict]:
    """Search each query and keep videos with at least min_comments comments."""
    found: dict[str, dict] = {}
    for query in QUERIES:
        # No --flat-playlist here: flat entries do not carry comment_count.
        proc = run_ytdlp([
            "--skip-download",
            "--print", "%(id)s\t%(comment_count)s\t%(title)s",
            f"ytsearch{per_query}:{query}",
        ])
        kept = 0
        for line in proc.stdout.splitlines():
            parts = line.split("\t")
            if len(parts) < 3:
                continue
            vid, count, title = parts[0].strip(), parts[1].strip(), parts[2].strip()
            if vid in found or not count.isdigit() or int(count) < min_comments:
                continue
            found[vid] = {"video_id": vid, "video_title": title,
                          "topic": query, "comment_count": int(count)}
            kept += 1
        print(f"  search {query!r}: +{kept} videos")
    return sorted(found.values(), key=lambda v: -v["comment_count"])


def harvest(video: dict, workdir: Path, max_comments: int) -> list[dict]:
    proc = run_ytdlp([
        "--skip-download", "--write-comments", "--no-progress",
        "--extractor-args", f"youtube:max_comments={max_comments};comment_sort=top",
        "-o", str(workdir / "%(id)s"),
        f"https://youtu.be/{video['video_id']}",
    ], timeout=600)
    info_path = workdir / f"{video['video_id']}.info.json"
    if not info_path.exists():
        print(f"    failed: {(proc.stderr or proc.stdout).strip()[-160:]}")
        return []
    info = json.loads(info_path.read_text(encoding="utf-8"))
    rows = []
    for c in info.get("comments") or []:
        rows.append({
            "comment_id": c.get("id", ""),
            "video_id": video["video_id"],
            "video_title": info.get("title", video["video_title"]),
            "author": c.get("author", ""),
            "text": c.get("text", ""),
            "like_count": c.get("like_count", 0),
            "published_at": c.get("timestamp") or c.get("published", ""),
            "topic": video["topic"],
        })
    return rows


def clean_frame(df: pd.DataFrame) -> pd.DataFrame:
    df = df.drop_duplicates(subset="comment_id")
    df["text"] = df["text"].astype(str).str.replace(r"\s+", " ", regex=True).str.strip()
    df = df[df["text"].str.contains(KHMER_RE)]
    df = df[(df["text"].str.len() >= 3) & (df["text"].str.len() <= 2000)]
    return df.drop_duplicates(subset="text").reset_index(drop=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--videos", type=int, default=40, help="max videos to harvest")
    ap.add_argument("--per-query", type=int, default=8, help="search results per query")
    ap.add_argument("--min-comments", type=int, default=100,
                    help="skip videos with fewer comments")
    ap.add_argument("--max-comments", type=int, default=300,
                    help="comments to fetch per video")
    args = ap.parse_args()

    banner("YOUTUBE COMMENT COLLECTION - DISCOVERY")
    videos = discover(args.per_query, args.min_comments)
    print(f"\n  {len(videos)} unique videos found; harvesting up to {args.videos}")
    if not videos:
        sys.exit("Discovery returned nothing - is yt-dlp working?")

    collected: list[dict] = []
    OUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        workdir = Path(tmp)
        for i, video in enumerate(videos[: args.videos], 1):
            print(f"  [{i}/{min(args.videos, len(videos))}] {video['video_id']} "
                  f"({video['comment_count']} comments) ...", flush=True)
            rows = harvest(video, workdir, args.max_comments)
            collected.extend(rows)
            df = clean_frame(pd.DataFrame(collected))
            df.to_csv(OUT_FILE, index=False, encoding="utf-8")
            print(f"    +{len(rows)} raw -> {len(df):,} unique Khmer comments on disk")
            time.sleep(1)

    df = clean_frame(pd.DataFrame(collected))
    print(f"\n  saved -> {OUT_FILE} ({len(df):,} unique Khmer comments)")
    print(f"  videos: {df['video_id'].nunique()} | topics: {df['topic'].nunique()}")
    print("  NOTE: no sentiment labels - annotate before Parts 3-8.")


if __name__ == "__main__":
    main()
