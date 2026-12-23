"""
One interface for the three gesture classifiers we compare:

  "rf"         our Random Forest on normalised landmarks (vision/train.py)
  "rules"      hand-written finger rules (the v1 approach, features.rule_classify)
  "mediapipe"  MediaPipe's built-in gesture model (can't do pinch or middle finger)
"""
import time

import joblib
import numpy as np

from .config import FROM_MEDIAPIPE, RF_MODEL_PATH
from .features import features, rule_classify
from .hand_tracker import HandObservation


class GestureClassifier:
    def __init__(self, kind: str = "rf", model_path=RF_MODEL_PATH):
        self.kind = kind
        if kind == "rf":
            if not model_path.exists():
                raise FileNotFoundError(
                    f"{model_path} not found. Collect data (python -m vision.collect) "
                    "and train (python -m vision.train) first, or use --classifier rules."
                )
            bundle = joblib.load(model_path)
            self.model, self.classes = bundle["model"], list(bundle["classes"])
            self.model.n_jobs = 1  # one frame at a time: no parallel overhead
        elif kind not in ("rules", "mediapipe"):
            raise ValueError("kind must be rf, rules or mediapipe")
        self.last_ms = 0.0

    def predict(self, obs: HandObservation) -> tuple[str, float]:
        """(label, confidence) for one hand."""
        t = time.perf_counter()
        if self.kind == "rf":
            x = features(obs.landmarks, obs.handedness).reshape(1, -1)
            probs = self.model.predict_proba(x)[0]
            i = int(np.argmax(probs))
            out = (self.classes[i], float(probs[i]))
        elif self.kind == "rules":
            out = (rule_classify(obs.landmarks, obs.handedness), 1.0)
        else:
            out = (FROM_MEDIAPIPE.get(obs.builtin_label, "none"), obs.builtin_score)
        self.last_ms = (time.perf_counter() - t) * 1000
        return out
