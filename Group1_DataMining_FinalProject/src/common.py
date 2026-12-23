"""Shared paths, constants and plotting setup for the Khmer sentiment project.

Every script in src/ imports from here so that all artefacts land in the same
folders and every figure uses the same style/fonts.
"""
from __future__ import annotations

import io
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_RAW = ROOT / "data" / "raw"
DATA_CLEAN = ROOT / "data" / "cleaned"
FIGURES = ROOT / "figures"
RESULTS = ROOT / "results"
MODELS = ROOT / "models"
REPORT = ROOT / "report"
for _d in (DATA_RAW, DATA_CLEAN, FIGURES, RESULTS, MODELS, REPORT):
    _d.mkdir(parents=True, exist_ok=True)

RAW_FILE = DATA_RAW / "khmer_social_comments_raw.csv"
CLEAN_FILE = DATA_CLEAN / "khmer_social_comments_cleaned.csv"

DATASET_URL = (
    "https://huggingface.co/datasets/5oni7a/Khmer-Profanity/resolve/main/"
    "KhmerProfanityDataset.csv"
)
DATASET_PAGE = "https://huggingface.co/datasets/5oni7a/Khmer-Profanity"

LABELS = ["negative", "neutral", "positive"]
PALETTE = {"negative": "#d1495b", "neutral": "#8d99ae", "positive": "#2a9d8f"}
MODEL_COLORS = ["#2a9d8f", "#457b9d", "#e9c46a", "#d1495b"]


def _force_utf8_stdout() -> None:
    """Windows consoles default to cp1252 and cannot print Khmer (they raise
    UnicodeEncodeError or silently print '?'). Switch stdout to UTF-8 on import
    so every script that prints Khmer text works."""
    stream = sys.stdout
    reconfigure = getattr(stream, "reconfigure", None)
    if callable(reconfigure):
        try:
            reconfigure(encoding="utf-8", errors="replace")
            return
        except (AttributeError, ValueError):
            pass
    if hasattr(stream, "buffer"):
        sys.stdout = io.TextIOWrapper(stream.buffer, encoding="utf-8", errors="replace")


_force_utf8_stdout()


def setup_matplotlib() -> None:
    """Use a Khmer-capable font so Khmer tokens render instead of empty boxes."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    from matplotlib import font_manager

    available = {f.name for f in font_manager.fontManager.ttflist}
    preferred = [
        f for f in ("Khmer OS System", "Khmer UI", "Noto Sans Khmer", "DejaVu Sans")
        if f in available
    ]
    plt.rcParams.update(
        {
            # matplotlib 3.6+ falls back per glyph across this family list, so a
            # Khmer-only font plus DejaVu covers mixed Latin/Khmer labels on any OS.
            "font.family": preferred or ["sans-serif"],
            "font.sans-serif": preferred or ["DejaVu Sans"],
            "axes.unicode_minus": False,
            "figure.dpi": 120,
            "savefig.dpi": 200,
            "savefig.bbox": "tight",
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.titlesize": 12,
            "axes.titleweight": "bold",
            "axes.grid": True,
            "grid.alpha": 0.25,
            "grid.linestyle": "--",
        }
    )


def save_json(payload, name: str) -> None:
    path = RESULTS / name
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=2, default=str)
    print(f"  saved -> {path.relative_to(ROOT)}")


def load_json(name: str):
    with open(RESULTS / name, encoding="utf-8") as fh:
        return json.load(fh)


def banner(title: str) -> None:
    line = "=" * 74
    print(f"\n{line}\n{title}\n{line}")
