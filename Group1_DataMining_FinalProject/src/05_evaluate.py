"""PART 6 - Model evaluation and comparison.

Evaluates the three classifiers on the same held-out test split using
accuracy, macro precision / recall / F1, per-class metrics, confusion
matrices, one-vs-rest ROC-AUC and the McNemar test.

Run:  python src/05_evaluate.py
"""
from __future__ import annotations

import sys

import numpy as np
import pandas as pd
from scipy.stats import binomtest
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    cohen_kappa_score,
    confusion_matrix,
    f1_score,
    matthews_corrcoef,
    precision_recall_fscore_support,
    roc_auc_score,
)

from common import CLEAN_FILE, FIGURES, LABELS, MODEL_COLORS, RESULTS, banner, save_json, setup_matplotlib

setup_matplotlib()
import matplotlib.pyplot as plt

MODEL_KEYS = ["nb", "svm", "lr"]
PRETTY = {"nb": "Naive Bayes", "svm": "Linear SVM", "lr": "Logistic Regression"}


def mcnemar(y_true, pred_a, pred_b):
    """Exact McNemar test on the discordant pairs."""
    a_ok = pred_a == y_true
    b_ok = pred_b == y_true
    n01 = int(np.sum(a_ok & ~b_ok))
    n10 = int(np.sum(~a_ok & b_ok))
    if n01 + n10 == 0:
        return n01, n10, 1.0
    p = binomtest(min(n01, n10), n01 + n10, 0.5).pvalue
    return n01, n10, float(p)


def main() -> None:
    banner("PART 6 - MODEL EVALUATION AND COMPARISON")
    data = np.load(RESULTS / "part5_holdout.npz", allow_pickle=True)
    y_test = data["y_test"]
    classes = list(data["classes"])
    print(f"Test set: {len(y_test):,} comments | classes: {classes}")

    rows, per_class_rows, matrices, reports = [], [], {}, {}
    for key in MODEL_KEYS:
        pred = data[f"pred_{key}"]
        score = data[f"score_{key}"]
        labels_idx = [classes.index(lab) for lab in LABELS]
        cm = confusion_matrix(y_test, pred, labels=LABELS)
        matrices[key] = cm
        p, r, f1, support = precision_recall_fscore_support(
            y_test, pred, labels=LABELS, zero_division=0
        )
        for lab, pp, rr, ff, ss in zip(LABELS, p, r, f1, support):
            per_class_rows.append({
                "model": PRETTY[key], "class": lab,
                "precision": round(float(pp), 4), "recall": round(float(rr), 4),
                "f1": round(float(ff), 4), "support": int(ss),
            })
        # One-vs-rest macro AUC: works for probabilities (NB, LR) and for
        # unnormalised SVM decision scores alike, one column per class.
        try:
            auc = round(
                float(np.mean([
                    roc_auc_score((y_test == lab).astype(int), score[:, i])
                    for i, lab in enumerate(classes)
                ])),
                4,
            )
        except ValueError:
            auc = None
        rows.append({
            "model": PRETTY[key],
            "accuracy": round(float(accuracy_score(y_test, pred)), 4),
            "precision_macro": round(float(np.mean(p)), 4),
            "recall_macro": round(float(np.mean(r)), 4),
            "f1_macro": round(float(f1_score(y_test, pred, average="macro")), 4),
            "f1_weighted": round(float(f1_score(y_test, pred, average="weighted")), 4),
            "roc_auc_ovr": auc,
            "cohens_kappa": round(float(cohen_kappa_score(y_test, pred)), 4),
            "mcc": round(float(matthews_corrcoef(y_test, pred)), 4),
        })
        reports[PRETTY[key]] = classification_report(
            y_test, pred, labels=LABELS, digits=3, zero_division=0
        )

    comp = pd.DataFrame(rows).sort_values("f1_macro", ascending=False)
    comp.to_csv(RESULTS / "part6_model_comparison.csv", index=False, encoding="utf-8-sig")
    pd.DataFrame(per_class_rows).to_csv(
        RESULTS / "part6_per_class_metrics.csv", index=False, encoding="utf-8-sig"
    )
    print("\nHold-out comparison:\n", comp.to_string(index=False))
    print("\nPer-class metrics:\n", pd.DataFrame(per_class_rows).to_string(index=False))
    for name, rep in reports.items():
        print(f"\n--- {name} ---\n{rep}")

    # ---- reference point: majority-class baseline ------------------------
    # A model is only useful if it beats "always predict the biggest class".
    # The majority class is taken from the TRAINING split, never the test set.
    train_idx = data["train_index"]
    y_train = pd.read_csv(CLEAN_FILE)["sentiment"].iloc[train_idx]
    majority = str(y_train.value_counts().idxmax())
    base_pred = np.full(len(y_test), majority, dtype=object)
    baseline = {
        "strategy": f"always predict '{majority}'",
        "majority_class": majority,
        "train_share_pct": round(100 * float((y_train == majority).mean()), 2),
        "accuracy": round(float(accuracy_score(y_test, base_pred)), 4),
        "f1_macro": round(float(f1_score(y_test, base_pred, average="macro", zero_division=0)), 4),
        "f1_weighted": round(
            float(f1_score(y_test, base_pred, average="weighted", zero_division=0)), 4
        ),
    }
    print(f"\nMajority-class baseline ({baseline['strategy']}): "
          f"accuracy={baseline['accuracy']:.4f}  macro-F1={baseline['f1_macro']:.4f}")
    print(f"  best model gains {100 * (comp.iloc[0]['accuracy'] - baseline['accuracy']):.1f} "
          f"accuracy points over the baseline")

    # ---- McNemar tests between the three models -------------------------
    mc_rows = []
    for i, a in enumerate(MODEL_KEYS):
        for b in MODEL_KEYS[i + 1:]:
            n01, n10, p = mcnemar(y_test, data[f"pred_{a}"], data[f"pred_{b}"])
            mc_rows.append({
                "model_a": PRETTY[a], "model_b": PRETTY[b],
                "a_right_b_wrong": n01, "a_wrong_b_right": n10,
                "p_value": round(p, 4),
                "significant_at_0.05": bool(p < 0.05),
            })
    mc = pd.DataFrame(mc_rows)
    mc.to_csv(RESULTS / "part6_mcnemar.csv", index=False, encoding="utf-8-sig")
    print("\nMcNemar tests:\n", mc.to_string(index=False))

    # ---- which model is genuinely best? ---------------------------------
    # A 0.002 difference in macro-F1 is not evidence of a real difference.
    # Any model whose McNemar test against the top model is not significant is
    # reported as statistically tied instead of being ranked by a rounding error.
    top = str(comp.iloc[0]["model"])
    ties = []
    for row in mc_rows:
        pair = {row["model_a"], row["model_b"]}
        if top in pair and not row["significant_at_0.05"]:
            ties.append(sorted(pair - {top})[0])
    if ties:
        verdict = (
            f"{top} has the highest macro-F1, but it is statistically "
            f"indistinguishable from {', '.join(ties)} "
            f"(exact McNemar, p >= 0.05). We therefore report a tie rather "
            f"than claiming one algorithm is definitively better."
        )
    else:
        verdict = (
            f"{top} has the highest macro-F1 and significantly outperforms "
            f"every other model (exact McNemar, p < 0.05)."
        )
    print("\nVerdict:", verdict)

    cv = pd.read_csv(RESULTS / "part5_cv_results.csv")
    save_json(
        {
            "test_rows": int(len(y_test)),
            "comparison": rows,
            "per_class": per_class_rows,
            "baseline": baseline,
            "mcnemar": mc_rows,
            "best_model": top,
            "statistical_ties_with_best": ties,
            "verdict": verdict,
            "cross_validation": cv.to_dict(orient="records"),
            "best_model": comp.iloc[0]["model"],
            "confusion_matrices": {
                PRETTY[k]: {"labels": LABELS, "matrix": matrices[k].tolist()} for k in MODEL_KEYS
            },
        },
        "part6_evaluation_report.json",
    )

    # ---- figures ---------------------------------------------------------
    order = [PRETTY[k] for k in MODEL_KEYS]
    cdf = comp.set_index("model").loc[order]

    fig, ax = plt.subplots(figsize=(8.8, 4.9))
    x = np.arange(len(order))
    metrics = [("accuracy", "Accuracy"), ("f1_macro", "Macro F1"), ("f1_weighted", "Weighted F1")]
    width = 0.26
    for j, (col, label) in enumerate(metrics):
        bars = ax.bar(x + (j - 1) * width, cdf[col], width, label=label, color=MODEL_COLORS[j])
        for bar, v in zip(bars, cdf[col]):
            ax.text(bar.get_x() + bar.get_width() / 2, v + 0.008, f"{v:.3f}",
                    ha="center", fontsize=8)
    ax.axhline(baseline["accuracy"], color="#d1495b", ls="--", lw=1.6,
               label=f"Majority baseline ({baseline['accuracy']:.3f})")
    ax.set_xticks(x, order)
    ax.set_ylim(0, 1)
    ax.set_ylabel("Score on the held-out 20% test set")
    ax.set_title("Model comparison on the held-out test set")
    ax.legend(frameon=False, ncols=4, loc="upper center", bbox_to_anchor=(0.5, -0.14))
    fig.tight_layout()
    fig.savefig(FIGURES / "part6_model_comparison.png")
    plt.close(fig)

    fig, axes = plt.subplots(1, 3, figsize=(14, 4.3))
    for ax, key in zip(axes, MODEL_KEYS):
        cm = matrices[key]
        im = ax.imshow(cm, cmap="Blues")
        ax.set_xticks(range(3), LABELS, rotation=20)
        ax.set_yticks(range(3), LABELS)
        ax.set_xlabel("Predicted")
        ax.set_ylabel("Actual")
        ax.set_title(f"{PRETTY[key]}\naccuracy {cdf.loc[PRETTY[key], 'accuracy']:.3f}")
        for i in range(3):
            for j in range(3):
                ax.text(j, i, f"{cm[i, j]:,}", ha="center", va="center",
                        color="white" if cm[i, j] > cm.max() / 2 else "#1d1d1d", fontsize=9)
        ax.grid(False)
    fig.suptitle("Confusion matrices on the test set", fontweight="bold")
    fig.tight_layout()
    fig.savefig(FIGURES / "part6_confusion_matrices.png")
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(8.4, 4.2))
    pc = pd.DataFrame(per_class_rows)
    width = 0.26
    for j, model in enumerate(order):
        sub = pc[pc["model"] == model].set_index("class").loc[LABELS]
        bars = ax.bar(np.arange(3) + (j - 1) * width, sub["f1"], width, label=model,
                      color=MODEL_COLORS[j])
        for bar, v in zip(bars, sub["f1"]):
            ax.text(bar.get_x() + bar.get_width() / 2, v + 0.01, f"{v:.2f}",
                    ha="center", fontsize=7.5)
    ax.set_xticks(np.arange(3), LABELS)
    ax.set_ylim(0, 1)
    ax.set_ylabel("F1-score")
    ax.set_title("Per-class F1 by model")
    ax.legend(frameon=False, ncols=3, loc="upper center", bbox_to_anchor=(0.5, -0.12))
    fig.tight_layout()
    fig.savefig(FIGURES / "part6_per_class_f1.png")
    plt.close(fig)

    print("\nSaved: part6_model_comparison.png, part6_confusion_matrices.png, part6_per_class_f1.png")


if __name__ == "__main__":
    sys.exit(main())
