"""Check the published metrics. Run from desktop/Web with Python 3.12."""
import csv
import json
from pathlib import Path
from statistics import mean

results = Path("results")


def rows(path):
    with (results / path).open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


gestures = json.loads((results / "gestures/metrics.json").read_text())
for split, reference in [("subject_wise", 0.709), ("random_frames", 0.994)]:
    score = gestures[split]["rf"]["macro_f1"]
    assert round(score, 3) == reference
    print(f"Random Forest macro-F1 ({split}): {score:.3f}")

default = next(r for r in rows("interaction/summary.csv")
               if r["classifier"] == "rf" and r["filter"] == "default")
assert abs(float(default["success"]) - 37 / 48) < 1e-9
assert round(float(default["false_per_min"]), 1) == 6.0
print(f"RF default: 37/48 correct first commands; {float(default['false_per_min']):.1f} false triggers/min")

for model, path, truth, predicted, mapped, expected in [
    ("SqueezeNet", "breeds/squeezenet/per_image.csv", "truth", "pred", "mapped", (340, 159, 204)),
    ("ViT", "breeds/per_image.csv", "species", "pred_species", "breed_in_imagenet", (377, 193, 216)),
]:
    records = rows(path)
    known = [r for r in records if r[mapped] == "True"]
    counts = (sum(r[truth] == r[predicted] for r in records),
              sum(r["top1"] == "True" for r in known),
              sum(r["top5"] == "True" for r in known))
    assert len(records) == 400 and len(known) == 217 and counts == expected
    print(f"{model}: species {counts[0]}/400; breed top-1 {counts[1]}/217, top-5 {counts[2]}/217")

segmentation = rows("segmentation/per_image.csv")
for variant, expected_iou in [("raw", 0.967), ("+cleanup", 0.943)]:
    subset = [r for r in segmentation if r["method"] == "BiRefNet" and r["variant"] == variant]
    score = mean(float(r["iou"]) for r in subset)
    assert len(subset) == 200 and round(score, 3) == expected_iou
    print(f"BiRefNet {variant}: mean IoU {score:.3f} on {len(subset)} photos")
