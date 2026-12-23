"""
How well does the classifier tell cats from dogs, and find the breed?

    python evaluation/breed_eval.py              # 400 Oxford-IIIT Pet photos
    python evaluation/breed_eval.py --n 1000

Uses the same code as the app (backend/pipeline/classify.py, ViT trained on
ImageNet). Measures:
  * species accuracy (cat vs dog) on every photo, with a confusion table
  * breed top-1 and top-5 accuracy, only for Oxford breeds that ImageNet also
    contains (the model can't name a breed it never learned; e.g. Shiba Inu,
    Bengal or Maine Coon aren't ImageNet classes)
  * how often a breed colour recipe (pipeline/breeds.py) is found

Outputs in results/breeds/: per_image.csv, summary.md, per-breed chart.
"""
import argparse
import csv
import json
import sys
import time
from collections import defaultdict
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import OXFORD_DIR, RESULTS, ensure_oxford_pets, oxford_list, sample  # noqa: E402

from pipeline import classify  # noqa: E402
from pipeline.breeds import find_recipe  # noqa: E402

# Oxford breed -> words that appear in the matching ImageNet label (None = not in ImageNet)
OXFORD_TO_IMAGENET = {
    # cats
    "Abyssinian": None, "Bengal": None, "Birman": None, "Bombay": None,
    "British_Shorthair": None, "Egyptian_Mau": "egyptian cat", "Maine_Coon": None,
    "Persian": "persian cat", "Ragdoll": None, "Russian_Blue": None,
    "Siamese": "siamese cat", "Sphynx": None,
    # dogs
    "american_bulldog": None, "american_pit_bull_terrier": "american staffordshire terrier",
    "basset_hound": "basset", "beagle": "beagle", "boxer": "boxer", "chihuahua": "chihuahua",
    "english_cocker_spaniel": "cocker spaniel", "english_setter": "english setter",
    "german_shorthaired": "german short-haired pointer", "great_pyrenees": "great pyrenees",
    "havanese": None, "japanese_chin": "japanese spaniel", "keeshond": "keeshond",
    "leonberger": "leonberg", "miniature_pinscher": "miniature pinscher",
    "newfoundland": "newfoundland", "pomeranian": "pomeranian", "pug": "pug",
    "saint_bernard": "saint bernard", "samoyed": "samoyed", "scottish_terrier": "scotch terrier",
    "shiba_inu": None, "staffordshire_bull_terrier": "staffordshire bullterrier",
    "wheaten_terrier": "soft-coated wheaten terrier", "yorkshire_terrier": "yorkshire terrier",
}


def predict(photo):
    """Species + top-5 breed labels within the predicted species."""
    import torch

    processor, model = classify._load()
    with torch.no_grad():
        logits = model(**processor(images=photo, return_tensors="pt")).logits[0]
    probs = logits.softmax(-1).tolist()
    result = classify.interpret(probs, model.config.id2label)
    species = result["species"]
    top5 = []
    if species:
        classes = classify.DOG_CLASSES if species == "dog" else classify.CAT_CLASSES
        best = sorted(classes, key=lambda i: -probs[i])[:5]
        top5 = [model.config.id2label[i].lower() for i in best]
    return species, result["label"].lower(), top5


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=400)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--out", type=Path, default=RESULTS / "breeds")
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)

    if not classify.available():
        raise SystemExit("The classifier needs the AI extras: pip install -r backend/requirements-ai.txt")
    ensure_oxford_pets()
    photos = sample(oxford_list(), args.n, args.seed)

    rows, times = [], []
    for k, (name, species, breed) in enumerate(photos):
        img = Image.open(OXFORD_DIR / "images" / f"{name}.jpg").convert("RGB")
        t = time.perf_counter()
        pred_species, label, top5 = predict(img)
        times.append((time.perf_counter() - t) * 1000)
        key = OXFORD_TO_IMAGENET.get(breed)
        rows.append({
            "image": name, "species": species, "breed": breed,
            "pred_species": pred_species or "unsure", "pred_label": label,
            "breed_in_imagenet": key is not None,
            "top1": bool(key and key in label),
            "top5": bool(key and any(key in l for l in top5)),
            "recipe": find_recipe(label)[1] or "",
        })
        if (k + 1) % 50 == 0:
            print(f"  {k + 1}/{len(photos)}")

    with open(args.out / "per_image.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    n = len(rows)
    species_acc = np.mean([r["species"] == r["pred_species"] for r in rows])
    conf = defaultdict(int)
    for r in rows:
        conf[(r["species"], r["pred_species"])] += 1
    known = [r for r in rows if r["breed_in_imagenet"]]
    top1 = np.mean([r["top1"] for r in known]) if known else float("nan")
    top5 = np.mean([r["top5"] for r in known]) if known else float("nan")
    dogs = [r for r in rows if r["pred_species"] == "dog"]
    recipe_rate = np.mean([bool(r["recipe"]) for r in dogs]) if dogs else float("nan")

    per_breed = defaultdict(list)
    for r in known:
        per_breed[r["breed"]].append(r["top1"])

    lines = [
        "# Species and breed results (Oxford-IIIT Pet)", "",
        f"- photos: {n} ({sum(r['species'] == 'cat' for r in rows)} cats, {sum(r['species'] == 'dog' for r in rows)} dogs)",
        f"- species accuracy (cat vs dog): {species_acc:.3f}",
        f"- breed accuracy, breeds that exist in ImageNet ({len(known)} photos): "
        f"top-1 {top1:.3f}, top-5 {top5:.3f}",
        f"- photos whose breed is not in ImageNet: {n - len(known)} (the model can't name these)",
        f"- dogs that got a breed colour recipe: {recipe_rate:.3f}",
        f"- classification time: {np.mean(times):.0f} ms per photo (mean)", "",
        "| True \\ Predicted | cat | dog | unsure |", "| --- | --- | --- | --- |",
    ]
    for t in ("cat", "dog"):
        lines.append(f"| {t} | {conf[(t, 'cat')]} | {conf[(t, 'dog')]} | {conf[(t, 'unsure')]} |")
    lines += ["", "| Breed | Photos | Top-1 accuracy |", "| --- | --- | --- |"]
    for b, v in sorted(per_breed.items(), key=lambda kv: -np.mean(kv[1])):
        lines.append(f"| {b} | {len(v)} | {np.mean(v):.2f} |")
    (args.out / "summary.md").write_text("\n".join(lines))
    (args.out / "summary.json").write_text(json.dumps({
        "n": n, "species_accuracy": species_acc, "breed_top1": top1, "breed_top5": top5,
        "recipe_rate": recipe_rate, "ms_per_photo": float(np.mean(times)),
        "confusion": {f"{a}->{b}": c for (a, b), c in conf.items()},
    }, indent=2, default=float))
    print("\n".join(lines))

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    items = sorted(per_breed.items(), key=lambda kv: np.mean(kv[1]))
    if items:
        fig, ax = plt.subplots(figsize=(6.4, 0.22 * len(items) + 1))
        ax.barh([b.replace("_", " ") for b, _ in items], [np.mean(v) for _, v in items])
        ax.set_xlabel("Top-1 breed accuracy")
        ax.set_xlim(0, 1)
        ax.tick_params(axis="y", labelsize=7)
        fig.tight_layout()
        fig.savefig(args.out / "breed_accuracy.png", dpi=200)
        plt.close(fig)
    print(f"Saved results to {args.out}")


if __name__ == "__main__":
    main()
