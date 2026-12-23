"""
Train and evaluate the Random Forest gesture classifier.

    python -m vision.train                 # uses data/landmarks/*.csv

Evaluation (all on the same data):
  * subject-wise (leave-one-subject-out): train on everyone except one person,
    test on that person. Repeated for each person. This is the honest test of
    "does it work for someone new?" (as in Gil-Martin et al.). Needs >= 2 subjects.
  * random frame split (70% train / 15% validation / 15% test): neighbouring
    video frames are nearly identical, so this split leaks information and
    gives optimistic scores. Reported to show that difference.
  * hyper-parameters (number of trees, depth) are picked on a validation set
    taken from the training data only, never from the test data.

Baselines scored on the same test frames: hand-written rules (v1) and
MediaPipe's built-in gesture model.

Outputs (results/gestures/): metrics.json, report.md, per-class CSVs,
confusion-matrix PNGs, a comparison bar chart, and the final model in
vision/models/gesture_rf.joblib (trained on all data).
"""
import argparse
import csv
import json
import time
from pathlib import Path

import joblib
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, confusion_matrix, precision_recall_fscore_support
from sklearn.model_selection import train_test_split

from .config import CLASSES, DATA_DIR, FROM_MEDIAPIPE, RESULTS_DIR, RF_MODEL_PATH
from .features import FEATURE_NAMES, features, rule_classify

GRID = [{"n_estimators": n, "max_depth": d} for n in (50, 100, 200) for d in (None, 12)]
SEED = 42


# --- data ---------------------------------------------------------------------

def load(data_dir: Path):
    rows = []
    for path in sorted(data_dir.glob("*.csv")):
        with open(path) as f:
            rows += list(csv.DictReader(f))
    if not rows:
        raise SystemExit(f"No CSV files in {data_dir}. Record data first: python -m vision.collect --subject <name>")
    rows = [r for r in rows if r["label"] in CLASSES]
    lm = np.array([[float(r[f"{a}{i}"]) for i in range(21) for a in "xyz"] for r in rows], np.float32)
    hands = [r["handedness"] for r in rows]
    return {
        "X": np.stack([features(l, h) for l, h in zip(lm, hands)]),
        "y": np.array([r["label"] for r in rows]),
        "subject": np.array([r["subject"] for r in rows]),
        "session": np.array([r["session"] for r in rows]),
        "t": np.array([float(r["t"]) for r in rows]),
        "landmarks": lm,
        "hands": hands,
        "mp": np.array([FROM_MEDIAPIPE.get(r["mp_label"], "none") for r in rows]),
    }


def block_split(idx, d, frac=0.2):
    """Validation = the last `frac` of each recording of each gesture (time blocks),
    so validation frames aren't near-copies of training frames."""
    train, val = [], []
    keys = {}
    for i in idx:
        keys.setdefault((d["subject"][i], d["session"][i], d["y"][i]), []).append(i)
    for members in keys.values():
        members.sort(key=lambda i: d["t"][i])
        cut = int(len(members) * (1 - frac))
        train += members[:cut]
        val += members[cut:]
    return np.array(train), np.array(val)


# --- metrics --------------------------------------------------------------------

def scores(y_true, y_pred):
    labels = [c for c in CLASSES if c in set(y_true)]
    p, r, f, s = precision_recall_fscore_support(y_true, y_pred, labels=labels, zero_division=0)
    return {
        "accuracy": accuracy_score(y_true, y_pred),
        "macro_precision": float(np.mean(p)),
        "macro_recall": float(np.mean(r)),
        "macro_f1": float(np.mean(f)),
        "per_class": {c: {"precision": float(p[i]), "recall": float(r[i]), "f1": float(f[i]), "support": int(s[i])}
                      for i, c in enumerate(labels)},
        "n_test": int(len(y_true)),
    }


def fit_rf(X, y, params):
    return RandomForestClassifier(random_state=SEED, n_jobs=-1, class_weight="balanced", **params).fit(X, y)


def tune(d, train_idx):
    """Pick hyper-parameters on a validation split of the training data."""
    tr, va = block_split(train_idx, d)
    best, best_f1 = GRID[0], -1
    for params in GRID:
        model = fit_rf(d["X"][tr], d["y"][tr], params)
        f1 = scores(d["y"][va], model.predict(d["X"][va]))["macro_f1"]
        if f1 > best_f1:
            best, best_f1 = params, f1
    return best, best_f1


def evaluate_scheme(d, folds, name):
    """folds: list of (train_idx, test_idx). Predictions are pooled over folds."""
    y_true, preds = [], {"rf": [], "rules": [], "mediapipe": []}
    chosen = []
    for train_idx, test_idx in folds:
        params, val_f1 = tune(d, train_idx)
        chosen.append({"params": params, "val_macro_f1": val_f1})
        model = fit_rf(d["X"][train_idx], d["y"][train_idx], params)
        y_true += list(d["y"][test_idx])
        preds["rf"] += list(model.predict(d["X"][test_idx]))
        preds["rules"] += [rule_classify(d["landmarks"][i], d["hands"][i]) for i in test_idx]
        preds["mediapipe"] += list(d["mp"][test_idx])
    result = {m: scores(y_true, p) for m, p in preds.items()}
    result["folds"] = chosen
    return result, np.array(y_true), {m: np.array(p) for m, p in preds.items()}


# --- plots ------------------------------------------------------------------------

def plot_confusion(y_true, y_pred, title, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    labels = [c for c in CLASSES if c in set(y_true) | set(y_pred)]
    cm = confusion_matrix(y_true, y_pred, labels=labels)
    norm = cm / np.maximum(cm.sum(axis=1, keepdims=True), 1)
    fig, ax = plt.subplots(figsize=(6.4, 5.6))
    ax.imshow(norm, cmap="Blues", vmin=0, vmax=1)
    ax.set_xticks(range(len(labels)), labels, rotation=45, ha="right")
    ax.set_yticks(range(len(labels)), labels)
    ax.set_xlabel("Predicted")
    ax.set_ylabel("True")
    ax.set_title(title)
    for i in range(len(labels)):
        for j in range(len(labels)):
            ax.text(j, i, f"{norm[i, j]:.2f}", ha="center", va="center",
                    color="white" if norm[i, j] > 0.6 else "black", fontsize=8)
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)


def plot_comparison(results, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    schemes = list(results)
    methods = ["rf", "rules", "mediapipe"]
    names = {"rf": "Random Forest (ours)", "rules": "Rules (v1)", "mediapipe": "MediaPipe built-in"}
    fig, ax = plt.subplots(figsize=(6.4, 3.6))
    width = 0.8 / len(methods)
    for k, m in enumerate(methods):
        vals = [results[s][m]["macro_f1"] for s in schemes]
        bars = ax.bar(np.arange(len(schemes)) + k * width, vals, width, label=names[m])
        ax.bar_label(bars, fmt="%.2f", fontsize=8)
    ax.set_xticks(np.arange(len(schemes)) + width, [s.replace("_", " ") for s in schemes])
    ax.set_ylabel("Macro-F1")
    ax.set_ylim(0, 1.05)
    ax.legend(fontsize=8, loc="lower right")
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)


# --- main ---------------------------------------------------------------------------

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, default=DATA_DIR)
    ap.add_argument("--out", type=Path, default=RESULTS_DIR / "gestures")
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)

    d = load(args.data)
    n = len(d["y"])
    subjects = sorted(set(d["subject"]))
    print(f"{n} frames, {len(subjects)} subject(s): {subjects}")
    print("frames per class:", {c: int((d['y'] == c).sum()) for c in CLASSES})

    all_idx = np.arange(n)
    schemes = {}
    if len(subjects) >= 2:
        schemes["subject_wise"] = [(all_idx[d["subject"] != s], all_idx[d["subject"] == s]) for s in subjects]
    else:
        print("Only one subject: subject-wise evaluation skipped (record a second person for it).")
    tr_val, test = train_test_split(all_idx, test_size=0.15, stratify=d["y"], random_state=SEED)
    schemes["random_frames"] = [(tr_val, test)]

    results, report = {}, ["# Gesture classifier results", ""]
    for name, folds in schemes.items():
        res, y_true, preds = evaluate_scheme(d, folds, name)
        results[name] = res
        for m, p in preds.items():
            plot_confusion(y_true, p, f"{m} - {name.replace('_', ' ')}", args.out / f"confusion_{m}_{name}.png")
        with open(args.out / f"per_class_{name}.csv", "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["class", "method", "precision", "recall", "f1", "support"])
            for m in ("rf", "rules", "mediapipe"):
                for c, v in res[m]["per_class"].items():
                    w.writerow([c, m, f"{v['precision']:.3f}", f"{v['recall']:.3f}", f"{v['f1']:.3f}", v["support"]])
        report += [f"## {name.replace('_', ' ')}", "",
                   "| Method | Accuracy | Macro-P | Macro-R | Macro-F1 |", "| --- | --- | --- | --- | --- |"]
        for m in ("rf", "rules", "mediapipe"):
            s = res[m]
            report.append(f"| {m} | {s['accuracy']:.3f} | {s['macro_precision']:.3f} | "
                          f"{s['macro_recall']:.3f} | {s['macro_f1']:.3f} |")
        report.append("")
    plot_comparison(results, args.out / "comparison_macro_f1.png")

    # final model on all data, with hyper-parameters tuned on a validation split
    params, val_f1 = tune(d, all_idx)
    model = fit_rf(d["X"], d["y"], params)
    model.n_jobs = 1  # live use predicts one frame at a time: parallel workers only add overhead
    t = time.perf_counter()
    for i in range(200):
        model.predict_proba(d["X"][i % n].reshape(1, -1))
    ms = (time.perf_counter() - t) / 200 * 1000
    RF_MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump({"model": model, "classes": list(model.classes_), "features": FEATURE_NAMES,
                 "params": params}, RF_MODEL_PATH)

    importances = sorted(zip(FEATURE_NAMES, model.feature_importances_), key=lambda x: -x[1])[:10]
    results["final_model"] = {"params": params, "val_macro_f1": val_f1, "predict_ms": ms,
                              "top_features": [[n_, float(v)] for n_, v in importances]}
    report += ["## Final model", "", f"- parameters: {params}", f"- prediction time: {ms:.2f} ms per frame",
               "- most important features: " + ", ".join(f"{n_} ({v:.3f})" for n_, v in importances[:5]), ""]

    (args.out / "metrics.json").write_text(json.dumps(results, indent=2, default=float))
    (args.out / "report.md").write_text("\n".join(report))
    print("\n".join(report))
    print(f"Saved model to {RF_MODEL_PATH} and results to {args.out}")


if __name__ == "__main__":
    main()
