"""Read a photo on stdin and return both animated coat options as JSON."""
import base64
import io
import json
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageOps
from pipeline.breeds import dog_targets
from pipeline.classify import interpret
from pipeline.cv_ops import grabcut_mask
from pipeline.recolour import TEMPLATE_REGIONS, photo_targets, recolour_regions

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


def foreground(photo, weights=ROOT / "birefnet.onnx"):
    try:
        import onnxruntime as ort
        options = ort.SessionOptions()
        options.intra_op_num_threads = 4
        session = ort.InferenceSession(str(weights), options, providers=["CPUExecutionProvider"])
        rgb = photo.resize((1024, 1024), Image.Resampling.BILINEAR)
        x = np.asarray(rgb, dtype=np.float32) / 255
        x -= (0.485, 0.456, 0.406)
        x /= (0.229, 0.224, 0.225)
        logits = session.run(None, {session.get_inputs()[0].name: x.transpose(2, 0, 1)[None]})[0][0, 0]
        if not np.isfinite(logits).all():
            raise ValueError("Non-finite mask")
        prob = 1 / (1 + np.exp(-np.clip(logits, -80, 80)))
        mask = (cv2.resize(prob, photo.size) >= 0.5).astype(np.uint8) * 255
        if not mask.any():
            raise ValueError("Empty mask")
        return mask, "BiRefNet Lite"
    except Exception as exc:
        print(f"BiRefNet unavailable: {exc}", file=sys.stderr)
        return grabcut_mask(np.asarray(photo)), "GrabCut (fallback)"


def customize(photo):
    found = identify(photo)
    mask, method = foreground(photo)
    colors = photo_targets(photo, mask)
    dog, source = dog_targets(found["label"], colors)
    result = dict(op="photo", segmentation=method, species=found["species"], breed=found["breed"], source=source)
    for name, targets in [("cat", {"coat": colors["coat"]}), ("dog", dog)]:
        template = ROOT.parent / "assets" / "sprites" / (name + "_sheet.png")
        sheet = recolour_regions(Image.open(template).convert("RGBA"), TEMPLATE_REGIONS[name], targets)
        buffer = io.BytesIO()
        sheet.save(buffer, "PNG")
        result[name] = "data:image/png;base64," + base64.b64encode(buffer.getvalue()).decode()
    return result


if __name__ == "__main__":
    image = Image.open(io.BytesIO(sys.stdin.buffer.read())).convert("RGB")
    print(json.dumps(customize(image)))
