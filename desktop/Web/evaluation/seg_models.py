"""
The segmentation methods compared in segmentation_eval.py. Each returns a
pet-probability map (float32, 0..1, same size as the image).

  grabcut   OpenCV GrabCut (Rother et al., 2004) - classic, no deep learning
  u2net     U^2-Net (Qin et al., 2020) - the default model of the rembg library
  isnet     IS-Net (Qin et al., 2022) - high-resolution dichotomous segmentation
  birefnet  BiRefNet_lite (Zheng et al., 2024) - the model our app uses

U^2-Net and IS-Net run with ONNX Runtime using the ONNX files published by the
rembg project (MIT); BiRefNet runs through our own backend code
(pipeline/remove_bg.py), so we measure exactly what the app does.
"""
import time

import cv2
import numpy as np

from common import DATA, download

ONNX = {
    # name: (url, input size, mean, std)  - preprocessing as in rembg
    "u2net": ("https://github.com/danielgatis/rembg/releases/download/v0.0.0/u2net.onnx",
              320, (0.485, 0.456, 0.406), (0.229, 0.224, 0.225)),
    "isnet": ("https://github.com/danielgatis/rembg/releases/download/v0.0.0/isnet-general-use.onnx",
              1024, (0.5, 0.5, 0.5), (1.0, 1.0, 1.0)),
}


class OnnxSegmenter:
    def __init__(self, name):
        import onnxruntime as ort

        url, self.size, self.mean, self.std = ONNX[name]
        path = download(url, DATA / "models" / f"{name}.onnx")
        self.session = ort.InferenceSession(str(path), providers=["CPUExecutionProvider"])

    def __call__(self, rgb):
        h, w = rgb.shape[:2]
        x = cv2.resize(rgb, (self.size, self.size), interpolation=cv2.INTER_LANCZOS4).astype(np.float32)
        x = x / max(x.max(), 1e-6)
        x = (x - np.array(self.mean, np.float32)) / np.array(self.std, np.float32)
        x = x.transpose(2, 0, 1)[None]
        inp = self.session.get_inputs()[0].name
        pred = self.session.run(None, {inp: x})[0][0, 0]
        pred = (pred - pred.min()) / max(pred.max() - pred.min(), 1e-6)
        return cv2.resize(pred.astype(np.float32), (w, h), interpolation=cv2.INTER_LINEAR)


class GrabCutSegmenter:
    def __call__(self, rgb):
        from pipeline.cv_ops import grabcut_mask

        return grabcut_mask(rgb).astype(np.float32) / 255


class BiRefNetSegmenter:
    def __init__(self):
        from pipeline import remove_bg

        if not remove_bg.available():
            raise RuntimeError("BiRefNet needs the AI extras: pip install -r backend/requirements-ai.txt")
        self.rb = remove_bg

    def __call__(self, rgb):
        from PIL import Image

        return self.rb.pet_probability(Image.fromarray(rgb))


def load_methods(names):
    makers = {"grabcut": GrabCutSegmenter, "u2net": lambda: OnnxSegmenter("u2net"),
              "isnet": lambda: OnnxSegmenter("isnet"), "birefnet": BiRefNetSegmenter}
    methods = {}
    for n in names:
        try:
            methods[n] = makers[n]()
        except Exception as exc:  # keep going with the others
            print(f"Skipping {n}: {exc}")
    return methods


def timed(fn, rgb):
    t = time.perf_counter()
    out = fn(rgb)
    return out, (time.perf_counter() - t) * 1000
