"""PART 5 - Data mining algorithm implementation.

Trains three classifiers on word + character n-gram TF-IDF features:
  1. Multinomial Naive Bayes
  2. Linear Support Vector Machine (LinearSVC)
  3. Logistic Regression (multinomial)

Hyper-parameters are tuned with 3-fold cross-validation on the training split,
the final models are compared with 5-fold cross-validation, and each model is
refitted on the full training split and applied to the held-out 20% test set.
Predictions are stored for Part 6.

Run:  python src/04_model.py
"""
from __future__ import annotations

import sys
import time

import joblib
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import StratifiedKFold, cross_validate, train_test_split
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import FeatureUnion, Pipeline
from sklearn.svm import LinearSVC

from common import (
    CLEAN_FILE,
    MODELS,
    RESULTS,
    banner,
    save_json,
)

RANDOM_STATE = 42
LABELS = ["negative", "neutral", "positive"]

# scikit-learn's default token_pattern is (?u)\b\w\w+\b. Khmer combining vowels
# and subscripts are not \w, so the default pattern cuts every word at its first
# vowel (e.g. "ឆ្ងាញ់" is dropped entirely, "ចង់" becomes "ចង"). Splitting on
# whitespace only keeps each Khmer word whole.
TOKEN_PATTERN = r"[^\s]+"


def vectorizer() -> FeatureUnion:
    """Word + character TF-IDF union.

    Part 4 compares three representations and shows that whitespace-tokenised
    word n-grams and character n-grams carry complementary signal, and that
    combining them gives the strongest model. The word analyser must pass
    TOKEN_PATTERN, otherwise Khmer words are split at their first vowel.
    """
    word = TfidfVectorizer(
        ngram_range=(1, 2), min_df=2, sublinear_tf=True, token_pattern=TOKEN_PATTERN
    )
    char = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), min_df=3, sublinear_tf=True)
    return FeatureUnion([("word", word), ("char", char)])


def make_model(kind: str, **params) -> Pipeline:
    if kind == "nb":
        clf = MultinomialNB(**params)
    elif kind == "svm":
        clf = LinearSVC(**params)
    elif kind == "lr":
        clf = LogisticRegression(**params)
    else:
        raise ValueError(kind)
    return Pipeline([("tfidf", vectorizer()), ("clf", clf)])


TUNING_GRIDS = {
    "nb": {"name": "Naive Bayes", "kind": "nb",
           "grid": [{"alpha": a} for a in (0.1, 0.5, 1.0)]},
    "svm": {"name": "Linear SVM", "kind": "svm",
            "grid": [{"C": c, "class_weight": "balanced", "max_iter": 5000}
                     for c in (0.25, 0.5, 1.0, 2.0)]},
    "lr": {"name": "Logistic Regression", "kind": "lr",
           "grid": [{"C": c, "class_weight": "balanced", "max_iter": 1000}
                    for c in (0.5, 1.0, 2.0)]},
}


def main() -> None:
    banner("PART 5 - DATA MINING ALGORITHM IMPLEMENTATION")
    df = pd.read_csv(CLEAN_FILE)
    X = df["text"]
    y = df["sentiment"]

    train_idx, test_idx = train_test_split(
        np.arange(len(df)), test_size=0.20, stratify=y, random_state=RANDOM_STATE
    )
    X_train, X_test = X.iloc[train_idx], X.iloc[test_idx]
    y_train, y_test = y.iloc[train_idx], y.iloc[test_idx]
    print(f"Rows: {len(df):,}  |  train: {len(X_train):,}  |  test: {len(X_test):,}")
    print("Train class counts:", y_train.value_counts().reindex(LABELS).to_dict())

    # ---- hyper-parameter tuning (3-fold CV on the training split) -------
    tune_cv = StratifiedKFold(n_splits=3, shuffle=True, random_state=RANDOM_STATE)
    tuning_rows = []
    best_params = {}
    for key, spec in TUNING_GRIDS.items():
        best = None
        print(f"\nTuning {spec['name']}...")
        for params in spec["grid"]:
            pipe = make_model(spec["kind"], **params)
            res = cross_validate(pipe, X_train, y_train, cv=tune_cv,
                                 scoring="f1_macro", n_jobs=-1)
            mean, std = float(res["test_score"].mean()), float(res["test_score"].std())
            tuning_rows.append({"model": spec["name"], "params": str(params),
                                "cv_f1_macro": round(mean, 4), "cv_std": round(std, 4)})
            print(f"  {params}  macro-F1 = {mean:.4f} (+/- {std:.4f})")
            if best is None or mean > best[1]:
                best = (params, mean, std)
        best_params[key] = best[0]
        print(f"  -> best: {best[0]} (macro-F1 {best[1]:.4f})")
    pd.DataFrame(tuning_rows).to_csv(RESULTS / "part5_tuning.csv", index=False,
                                     encoding="utf-8-sig")

    # ---- 5-fold comparison of the tuned models --------------------------
    print("\n5-fold cross-validation on the training split...")
    final_cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=RANDOM_STATE)
    scoring = ["accuracy", "f1_macro", "precision_macro", "recall_macro"]
    cv_rows, fitted = [], {}
    for key, spec in TUNING_GRIDS.items():
        pipe = make_model(spec["kind"], **best_params[key])
        t0 = time.perf_counter()
        res = cross_validate(pipe, X_train, y_train, cv=final_cv, scoring=scoring, n_jobs=-1)
        cv_seconds = time.perf_counter() - t0
        cv_rows.append({
            "model": spec["name"],
            "params": str(best_params[key]),
            "cv_accuracy": round(float(res["test_accuracy"].mean()), 4),
            "cv_accuracy_std": round(float(res["test_accuracy"].std()), 4),
            "cv_precision_macro": round(float(res["test_precision_macro"].mean()), 4),
            "cv_recall_macro": round(float(res["test_recall_macro"].mean()), 4),
            "cv_f1_macro": round(float(res["test_f1_macro"].mean()), 4),
            "cv_f1_macro_std": round(float(res["test_f1_macro"].std()), 4),
            "cv_seconds": round(cv_seconds, 1),
        })
        print(f"  {spec['name']:20s} acc={cv_rows[-1]['cv_accuracy']:.4f}  "
              f"macro-F1={cv_rows[-1]['cv_f1_macro']:.4f}")

        # refit on the full training split, predict the held-out test set
        t0 = time.perf_counter()
        pipe.fit(X_train, y_train)
        fit_seconds = time.perf_counter() - t0
        fitted[key] = (spec["name"], pipe, fit_seconds)

    cv_df = pd.DataFrame(cv_rows)
    cv_df.to_csv(RESULTS / "part5_cv_results.csv", index=False, encoding="utf-8-sig")

    # ---- hold-out predictions -------------------------------------------
    preds, scores, meta = {}, {}, {}
    for key, (name, pipe, fit_seconds) in fitted.items():
        y_pred = pipe.predict(X_test)
        preds[key] = y_pred
        clf = pipe.named_steps["clf"]
        if hasattr(clf, "predict_proba"):
            scores[key] = clf.predict_proba(pipe.named_steps["tfidf"].transform(X_test))
        else:
            scores[key] = clf.decision_function(pipe.named_steps["tfidf"].transform(X_test))
        meta[key] = {
            "model": name,
            "fit_seconds_on_train": round(fit_seconds, 2),
            "test_accuracy": round(float(accuracy_score(y_test, y_pred)), 4),
            "test_f1_macro": round(float(f1_score(y_test, y_pred, average="macro")), 4),
        }
        print(f"  {name:20s} test acc={meta[key]['test_accuracy']:.4f}  "
              f"macro-F1={meta[key]['test_f1_macro']:.4f}  fit={fit_seconds:.1f}s")

    np.savez_compressed(
        RESULTS / "part5_holdout.npz",
        y_test=np.asarray(y_test),
        test_index=np.asarray(test_idx),
        train_index=np.asarray(train_idx),
        classes=np.asarray(fitted["svm"][1].named_steps["clf"].classes_),
        **{f"pred_{k}": v for k, v in preds.items()},
        **{f"score_{k}": v for k, v in scores.items()},
    )

    best_key = max(meta, key=lambda k: meta[k]["test_f1_macro"])
    best_name, best_pipe, _ = fitted[best_key]
    joblib.dump(best_pipe, MODELS / "best_sentiment_model.joblib")
    joblib.dump(fitted["svm"][1], MODELS / "linear_svm.joblib")

    save_json(
        {
            "split": {"train": len(X_train), "test": len(X_test), "test_size": 0.2,
                      "random_state": RANDOM_STATE, "stratified": True},
            "features": {"type": "TF-IDF word(1-2) + char_wb(2-5) union",
                         "token_pattern": TOKEN_PATTERN, "word_min_df": 2,
                         "char_ngram_range": [2, 5], "char_min_df": 3,
                         "sublinear_tf": True,
                         "n_features": int(len(fitted["svm"][1].named_steps["tfidf"].get_feature_names_out()))},
            "tuning": tuning_rows,
            "best_params": best_params,
            "cv_results": cv_rows,
            "holdout": meta,
            "best_model": best_name,
            "best_model_file": "models/best_sentiment_model.joblib",
        },
        "part5_model_report.json",
    )
    print(f"\nBest model on the hold-out set: {best_name}")
    print(f"Saved models -> {MODELS.relative_to(MODELS.parent)}/")


if __name__ == "__main__":
    sys.exit(main())
