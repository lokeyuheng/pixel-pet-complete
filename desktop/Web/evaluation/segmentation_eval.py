"""
Compare pet segmentation methods on Oxford-IIIT Pet.

    python evaluation/segmentation_eval.py                 # 200 photos, all methods
    python evaluation/segmentation_eval.py --n 50 --methods grabcut birefnet

For each photo and method we measure (against the dataset's hand-drawn mask;
the unclear border pixels marked 3 in the trimap are ignored, as is common):
  IoU        overlap / union of predicted and true pet pixels
  Dice (F1)  2 * overlap / (predicted + true)
  MAE        mean absolute error of the soft (0..1) prediction
  time_ms    inference time per photo on this computer
  colour_dE  how far the coat colour our app would pick (OpenCV k-means on the
             mask) is from the coat colour picked with the TRUE mask (CIE76
             delta-E; ~2.3 = just noticeable, >10 = clearly different)

Every method is scored twice: "raw" (threshold at 0.5) and "+cleanup" (our
OpenCV post-processing: morphology, largest region, hole filling), to measure
what the post-processing adds. A "centre crop" row shows the colour error
without any segmentation (what v1 did).

Outputs in results/segmentation/: per_image.csv, summary.md, charts, and a
grid of example masks for the report.
"""
import argparse
import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import OXFORD_DIR, RESULTS, ensure_oxford_pets, oxford_list, sample  # noqa: E402
from seg_models import load_methods, timed  # noqa: E402

from pipeline.cv_ops import centre_mask, clean_mask, kmeans_colours  # noqa: E402

NAMES = {"grabcut": "GrabCut", "u2net": "U²-Net", "isnet": "IS-Net", "birefnet": "BiRefNet"}


def load_pair(name):
    bgr = cv2.imread(str(OXFORD_DIR / "images" / f"{name}.jpg"))
    tri = cv2.imread(str(OXFORD_DIR / "annotations" / "trimaps" / f"{name}.png"), cv2.IMREAD_GRAYSCALE)
    if bgr is None or tri is None:
        return None, None
    return cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB), tri


def to_lab(rgb_tuple):
    lab = cv2.cvtColor(np.uint8([[rgb_tuple]]), cv2.COLOR_RGB2LAB)[0, 0].astype(np.float32)
    return np.array([lab[0] * 100 / 255, lab[1] - 128, lab[2] - 128])


def coat_lab(rgb, mask):
    return to_lab(kmeans_colours(rgb, mask, k=5)[0][0])


def metrics(prob, binary, tri):
    valid = tri != 3
    gt = tri == 1
    pred = binary > 127
    inter = (pred & gt & valid).sum()
    union = ((pred | gt) & valid).sum()
    p, g = (pred & valid).sum(), (gt & valid).sum()
    return {
        "iou": inter / union if union else 1.0,
        "dice": 2 * inter / (p + g) if p + g else 1.0,
        "mae": float(np.abs(prob[valid] - gt[valid]).mean()),
    }


def overlay(rgb, mask, colour=(0, 220, 255)):
    out = rgb.copy()
    tint = np.zeros_like(rgb)
    tint[:] = colour
    m = mask > 127
    out[m] = (0.55 * out[m] + 0.45 * tint[m]).astype(np.uint8)
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    cv2.drawContours(out, contours, -1, colour, 2)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=200, help="number of photos (half cats, half dogs)")
    ap.add_argument("--methods", nargs="+", default=["grabcut", "u2net", "isnet", "birefnet"])
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out", type=Path, default=RESULTS / "segmentation")
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)

    ensure_oxford_pets()
    photos = sample(oxford_list(), args.n, args.seed)
    methods = load_methods(args.methods)
    if not methods:
        raise SystemExit("No segmentation method could be loaded.")
    print(f"Evaluating {list(methods)} on {len(photos)} photos")

    rows, examples = [], []
    for k, (name, species, breed) in enumerate(photos):
        rgb, tri = load_pair(name)
        if rgb is None:
            continue
        gt_mask = np.where(tri == 1, 255, 0).astype(np.uint8)
        gt_coat = coat_lab(rgb, gt_mask)
        base = {"image": name, "species": species, "breed": breed}
        rows.append({**base, "method": "centre crop", "variant": "-", "iou": "", "dice": "", "mae": "",
                     "time_ms": 0, "colour_dE": float(np.linalg.norm(coat_lab(rgb, centre_mask(rgb.shape)) - gt_coat))})
        ex = {"rgb": rgb, "gt": gt_mask}
        for m, fn in methods.items():
            prob, ms = timed(fn, rgb)
            raw = np.where(prob >= 0.5, 255, 0).astype(np.uint8)
            cleaned = clean_mask(prob)
            for variant, binary in (("raw", raw), ("+cleanup", cleaned)):
                r = metrics(prob if variant == "raw" else cleaned / 255.0, binary, tri)
                dE = float(np.linalg.norm(coat_lab(rgb, binary) - gt_coat)) if (binary > 127).any() else np.nan
                rows.append({**base, "method": NAMES[m], "variant": variant, **r, "time_ms": ms, "colour_dE": dE})
            ex[m] = cleaned
        if len(examples) < 6 and k % max(1, len(photos) // 6) == 0:
            examples.append(ex)
        if (k + 1) % 20 == 0:
            print(f"  {k + 1}/{len(photos)}")

    with open(args.out / "per_image.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    # --- summary table ---
    groups = defaultdict(list)
    for r in rows:
        groups[(r["method"], r["variant"])].append(r)
    summary, lines = [], ["# Segmentation results (Oxford-IIIT Pet)", "",
                          f"{len(photos)} photos ({len(photos) // 2} cats, {len(photos) - len(photos) // 2} dogs), "
                          "mean ± standard deviation.", "",
                          "| Method | Variant | IoU | Dice | MAE | Time (ms) | Colour ΔE |",
                          "| --- | --- | --- | --- | --- | --- | --- |"]

    def ms(vals):
        vals = np.array([v for v in vals if v != "" and not (isinstance(v, float) and np.isnan(v))], float)
        return (vals.mean(), vals.std()) if len(vals) else (np.nan, np.nan)

    for (m, v), rs in groups.items():
        s = {"method": m, "variant": v}
        for key in ("iou", "dice", "mae", "time_ms", "colour_dE"):
            s[key], s[key + "_sd"] = ms([r[key] for r in rs])
        for sp in ("cat", "dog"):
            s[f"iou_{sp}"], _ = ms([r["iou"] for r in rs if r["species"] == sp])
        summary.append(s)
        fmt = lambda k, d=3: "-" if np.isnan(s[k]) else f"{s[k]:.{d}f} ± {s[k + '_sd']:.{d}f}"
        lines.append(f"| {m} | {v} | {fmt('iou')} | {fmt('dice')} | {fmt('mae')} | "
                     f"{fmt('time_ms', 0)} | {fmt('colour_dE', 1)} |")
    lines += ["", "IoU by species (cleaned): " + ", ".join(
        f"{s['method']}: cats {s['iou_cat']:.3f} / dogs {s['iou_dog']:.3f}"
        for s in summary if s["variant"] == "+cleanup")]
    (args.out / "summary.md").write_text("\n".join(lines))
    (args.out / "summary.json").write_text(json.dumps(summary, indent=2, default=float))
    print("\n".join(lines))

    plots(summary, examples, list(methods), args.out)
    print(f"Saved results to {args.out}")


def plots(summary, examples, methods, out):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    names = [NAMES[m] for m in methods]
    get = lambda m, v, k: next((s[k] for s in summary if s["method"] == m and s["variant"] == v), np.nan)

    # IoU raw vs cleaned
    fig, ax = plt.subplots(figsize=(6.4, 3.4))
    x = np.arange(len(names))
    for i, v in enumerate(("raw", "+cleanup")):
        vals = [get(n, v, "iou") for n in names]
        errs = [get(n, v, "iou_sd") for n in names]
        bars = ax.bar(x + i * 0.38, vals, 0.38, yerr=errs, capsize=3, label=v)
        ax.bar_label(bars, fmt="%.3f", fontsize=7, padding=2)
    ax.set_xticks(x + 0.19, names)
    ax.set_ylabel("IoU")
    ax.set_ylim(0, 1.1)
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(out / "iou_by_method.png", dpi=200)
    plt.close(fig)

    # accuracy vs speed
    fig, ax = plt.subplots(figsize=(5.2, 3.4))
    for n in names:
        ax.scatter(get(n, "+cleanup", "time_ms"), get(n, "+cleanup", "iou"), s=50)
        ax.annotate(n, (get(n, "+cleanup", "time_ms"), get(n, "+cleanup", "iou")),
                    textcoords="offset points", xytext=(6, 4), fontsize=8)
    ax.set_xscale("log")
    ax.set_xlabel("Time per photo (ms, log scale)")
    ax.set_ylabel("IoU (with clean-up)")
    fig.tight_layout()
    fig.savefig(out / "iou_vs_time.png", dpi=200)
    plt.close(fig)

    # colour error
    fig, ax = plt.subplots(figsize=(6.4, 3.2))
    labels = ["Centre crop"] + names
    vals = [get("centre crop", "-", "colour_dE")] + [get(n, "+cleanup", "colour_dE") for n in names]
    bars = ax.bar(labels, vals)
    ax.bar_label(bars, fmt="%.1f", fontsize=8)
    ax.axhline(10, color="grey", ls="--", lw=1)
    ax.set_ylabel("Coat colour error (ΔE)")
    fig.tight_layout()
    fig.savefig(out / "colour_error.png", dpi=200)
    plt.close(fig)

    # example masks grid
    if examples:
        cols = ["rgb", "gt"] + methods
        titles = ["Photo", "Ground truth"] + names
        fig, axes = plt.subplots(len(examples), len(cols), figsize=(1.9 * len(cols), 1.7 * len(examples)))
        axes = np.atleast_2d(axes)
        for r, ex in enumerate(examples):
            for c, key in enumerate(cols):
                img = ex["rgb"] if key == "rgb" else overlay(ex["rgb"], ex[key])
                axes[r, c].imshow(img)
                axes[r, c].axis("off")
                if r == 0:
                    axes[r, c].set_title(titles[c], fontsize=8)
        fig.tight_layout()
        fig.savefig(out / "examples.png", dpi=200)
        plt.close(fig)


if __name__ == "__main__":
    main()
