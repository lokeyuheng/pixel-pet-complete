"""
The full per-frame gesture pipeline, shared by the live server (live.py)
and the interaction evaluation (evaluation/live_eval.py):

  webcam frame (OpenCV)
    -> MediaPipe hand landmarks
    -> classifier (Random Forest / rules / MediaPipe built-in)
    -> stability filter            (continuous gestures: palm, point, pinch...)
    -> one-shot events + cooldown  (thumbs up, wave)
    -> coloured-prop detection     (feeding)
"""
from dataclasses import dataclass, field

import numpy as np

from . import config
from .classifier import GestureClassifier
from .filters import Cooldown, StabilityFilter, WaveDetector
from .hand_tracker import HandObservation, HandTracker
from .prop import Prop, PropDetector


@dataclass
class FrameResult:
    obs: HandObservation | None
    raw: str | None            # this frame's prediction (None = no hand)
    conf: float
    stable: str                # after the stability filter
    events: list = field(default_factory=list)  # e.g. ["thumbs_up"], ["wave"]
    hand: tuple | None = None  # (x, y) 0..1, already mirrored
    prop: Prop | None = None
    classify_ms: float = 0.0


def hand_point(lm: np.ndarray, label: str) -> tuple:
    """Which point of the hand the pet should react to."""
    if label == "pinch":
        p = (lm[4, :2] + lm[8, :2]) / 2
    elif label in ("point", "middle_finger"):
        p = lm[8, :2] if label == "point" else lm[12, :2]
    else:
        p = lm[9, :2]  # middle of the palm
    return float(p[0]), float(p[1])


class GesturePipeline:
    def __init__(self, classifier: str = "rf", prop_colour: str | None = "green",
                 stable_frames: int = config.STABLE_FRAMES, min_conf: float = config.MIN_CONFIDENCE,
                 cooldown_s: float = config.EVENT_COOLDOWN_S, tracker: HandTracker | None = None):
        self.tracker = tracker or HandTracker()
        self.classifier = GestureClassifier(classifier)
        self.filter = StabilityFilter(stable_frames, min_conf)
        self.cooldown = Cooldown(cooldown_s)
        self.wave = WaveDetector()
        self.props = PropDetector(prop_colour) if prop_colour else None
        self.prev_stable = "none"

    def step(self, frame_bgr, now_s: float) -> FrameResult:
        obs = self.tracker.process(frame_bgr, now_s * 1000)
        raw, conf = (None, 0.0) if obs is None else self.classifier.predict(obs)
        stable = self.filter.update(raw, conf)

        events = []
        if stable == "thumbs_up" and self.prev_stable != "thumbs_up" and self.cooldown.ready("thumbs_up", now_s):
            events.append("thumbs_up")
        self.prev_stable = stable

        hand = hand_point(obs.landmarks, stable if stable != "none" else (raw or "none")) if obs else None
        palm_open = raw == "open_palm" or stable == "open_palm"
        if self.wave.update(now_s, hand[0] if hand else None, palm_open) and self.cooldown.ready("wave", now_s):
            events.append("wave")

        prop = self.props.detect(frame_bgr) if self.props else None
        return FrameResult(obs, raw, conf, stable, events, hand, prop, self.classifier.last_ms)

    def close(self):
        self.tracker.close()
