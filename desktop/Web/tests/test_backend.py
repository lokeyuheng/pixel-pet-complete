"""Tests for the OpenCV photo pipeline (run: python -m pytest tests)."""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))

from pipeline.cv_ops import clean_mask, grabcut_mask, kmeans_colours  # noqa: E402
from pipeline.recolour import DOG_REGIONS, photo_targets, recolour_regions  # noqa: E402


def _photo():
    """Grey dog with a white chest on a green lawn."""
    rng = np.random.default_rng(0)
    img = Image.new("RGB", (400, 300), (86, 140, 60))
    d = ImageDraw.Draw(img)
    d.ellipse((100, 60, 300, 250), fill=(130, 134, 145))
    d.ellipse((175, 160, 225, 240), fill=(238, 238, 238))
    arr = np.asarray(img).astype(int) + rng.integers(-10, 10, (300, 400, 3))
    gt = Image.new("L", (400, 300), 0)
    ImageDraw.Draw(gt).ellipse((100, 60, 300, 250), fill=255)
    return np.clip(arr, 0, 255).astype(np.uint8), np.asarray(gt)


def iou(a, b):
    a, b = a > 127, b > 127
    return (a & b).sum() / (a | b).sum()


def test_grabcut_finds_the_pet():
    rgb, gt = _photo()
    assert iou(clean_mask(grabcut_mask(rgb)), gt) > 0.9


def test_clean_mask_removes_specks_and_fills_holes():
    _, gt = _photo()
    rng = np.random.default_rng(1)
    soft = gt.astype(np.float32) / 255
    soft[rng.random(soft.shape) < 0.01] = 1.0   # specks
    soft[140:150, 190:200] = 0.0                 # hole
    assert iou(clean_mask(soft), gt) > iou((soft * 255).astype(np.uint8), gt)
    assert iou(clean_mask(soft), gt) > 0.99


def test_kmeans_finds_coat_and_chest():
    rgb, gt = _photo()
    colours = [c for c, _ in kmeans_colours(rgb, gt, k=3)]
    assert np.abs(np.array(colours[0]) - (130, 134, 145)).max() < 12   # grey coat first
    targets = photo_targets(Image.fromarray(rgb), gt)
    assert min(targets["cream"]) > 220                                   # white chest found


def test_recolour_only_changes_region_colours():
    sheet = Image.new("RGBA", (4, 1))
    sheet.putdata([(250, 154, 52, 255), (253, 233, 201, 255), (22, 3, 2, 255), (0, 0, 0, 0)])
    out = recolour_regions(sheet, DOG_REGIONS, {"coat": (128, 132, 142), "cream": (246, 246, 246)})
    px = [tuple(int(v) for v in p) for p in np.asarray(out).reshape(-1, 4)]
    assert px[0][:3] == (128, 132, 142)        # coat base -> target
    assert px[1][:3] == (246, 246, 246)        # cream base -> target
    assert px[2] == (22, 3, 2, 255)            # outline untouched
    assert px[3] == (0, 0, 0, 0)               # transparent untouched
