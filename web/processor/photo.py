"""Generate both animated coat options for the hosted app."""
import base64
import io
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageOps
from processor.pipeline.breeds import dog_targets
from processor.pipeline.classify import interpret
from processor.pipeline.cv_ops import grabcut_mask
from processor.pipeline.recolour import TEMPLATE_REGIONS, photo_targets, recolour_regions

ROOT = Path(__file__).resolve().parent


def identify(photo):
    labels = [line.split(" ", 1)[1] for line in (ROOT / "labels.txt").read_text().splitlines()]
    model = cv2.dnn.readNetFromONNX(str(ROOT / "squeeze.onnx"))
    crop = ImageOps.fit(photo, (224, 224))
    rgb = np.asarray(crop, dtype=np.float32) / 255
    normalized = (rgb - [0.485, 0.456, 0.406]) / [0.229, 0.224, 0.225]
    model.setInput(normalized.transpose(2, 0, 1)[None].astype(np.float32))
    scores = model.forward().flatten()
    probabilities = np.exp(scores - scores.max())
    return interpret((probabilities / probabilities.sum()).tolist(), dict(enumerate(labels)))


def customize(photo):
    found = identify(photo)
    mask = grabcut_mask(np.asarray(photo))
    colors = photo_targets(photo, mask)
    dog, source = dog_targets(found["label"], colors)
    result = dict(op="photo", segmentation="GrabCut", species=found["species"], breed=found["breed"], source=source)
    for name, targets in [("cat", {"coat": colors["coat"]}), ("dog", dog)]:
        template = ROOT.parent / "public" / "sprites" / (name + "_sheet.png")
        sheet = recolour_regions(Image.open(template).convert("RGBA"), TEMPLATE_REGIONS[name], targets)
        buffer = io.BytesIO()
        sheet.save(buffer, "PNG")
        result[name] = "data:image/png;base64," + base64.b64encode(buffer.getvalue()).decode()
    return result
