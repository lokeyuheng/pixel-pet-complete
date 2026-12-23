"""
Background removal with BiRefNet (MIT licence).

Model: ZhengPeng7/BiRefNet_lite - the smaller BiRefNet (Swin-Tiny backbone),
fast enough on a laptop CPU. Set PIXELPET_BIREFNET=ZhengPeng7/BiRefNet for the
full-size model (better edges, slower).

This step is optional. If the AI extras aren't installed
(pip install -r requirements-ai.txt), pet_mask() falls back to OpenCV's
GrabCut, so the app always gets a mask.
"""
import os
from functools import lru_cache

import cv2
import numpy as np
from PIL import Image

from .cv_ops import clean_mask, grabcut_mask

MODEL_NAME = os.environ.get("PIXELPET_BIREFNET", "ZhengPeng7/BiRefNet_lite")
INPUT_SIZE = (1024, 1024)  # the resolution BiRefNet was trained at


def _device(torch):
    if torch.cuda.is_available():
        return "cuda"
    if torch.backends.mps.is_available():
        return "mps"  # Apple Silicon
    return "cpu"


@lru_cache(maxsize=1)
def _load():
    try:
        import torch
        from torchvision import transforms
        from transformers import AutoModelForImageSegmentation
    except ImportError:
        return None

    device = _device(torch)
    model = AutoModelForImageSegmentation.from_pretrained(MODEL_NAME, trust_remote_code=True)
    model.to(device).eval()
    transform = transforms.Compose([
        transforms.Resize(INPUT_SIZE),
        transforms.ToTensor(),
        transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
    ])
    return torch, model, transform, device


def available() -> bool:
    return _load() is not None


def pet_probability(photo: Image.Image):
    """BiRefNet's raw output: float array (H, W), 0..1, 1 = pet. None if not installed."""
    loaded = _load()
    if loaded is None:
        return None
    torch, model, transform, device = loaded

    x = transform(photo.convert("RGB")).unsqueeze(0).to(device)
    with torch.no_grad():
        pred = model(x)[-1].sigmoid().cpu()[0].squeeze().numpy()  # values 0..1, 1024x1024
    return cv2.resize(pred, photo.size, interpolation=cv2.INTER_LINEAR)


def pet_mask(photo: Image.Image):
    """Binary pet mask (uint8 array, 255 = pet) and the method that made it.

    BiRefNet if installed (thresholded at 0.5), otherwise OpenCV GrabCut
    cleaned with OpenCV morphology (cv_ops.clean_mask). The evaluation showed
    that the cleanup helps GrabCut but lowers BiRefNet's IoU (0.967 -> 0.943),
    so it is only used for GrabCut.
    """
    prob = pet_probability(photo)
    if prob is not None:
        return ((prob >= 0.5).astype(np.uint8) * 255), "BiRefNet"
    rgb = np.asarray(photo.convert("RGB"))
    return clean_mask(grabcut_mask(rgb)), "GrabCut"


def cut_out(photo: Image.Image, mask: np.ndarray) -> Image.Image:
    """The pet on a transparent background (handy for debugging and the report)."""
    out = photo.convert("RGBA")
    out.putalpha(Image.fromarray(mask))
    return out
