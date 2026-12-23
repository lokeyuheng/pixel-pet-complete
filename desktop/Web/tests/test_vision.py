"""Tests for the Python gesture system (run: python -m pytest tests)."""
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from synthetic_hands import make_hand  # noqa: E402
from vision.config import CLASSES  # noqa: E402
from vision.features import features, rule_classify  # noqa: E402
from vision.filters import Cooldown, StabilityFilter, WaveDetector  # noqa: E402
from vision.prop import PropDetector  # noqa: E402


def test_features_are_position_and_scale_invariant():
    rng = np.random.default_rng(0)
    lm = make_hand("peace", rng)
    moved = lm.copy()
    moved[:, :2] = (moved[:, :2] - 0.5) * 0.6 + 0.3  # smaller and shifted
    moved[:, 2] *= 0.6                                # depth shrinks with the hand too
    assert np.allclose(features(lm)[:63], features(moved)[:63], atol=1e-4)


def test_left_hand_is_mirrored_to_look_like_a_right_hand():
    rng = np.random.default_rng(1)
    lm = make_hand("point", rng)
    mirrored = lm.copy()
    mirrored[:, 0] = 1 - mirrored[:, 0]
    assert np.allclose(features(lm, "Right")[:63], features(mirrored, "Left")[:63], atol=1e-4)


def test_rules_on_synthetic_hands():
    rng = np.random.default_rng(2)
    for c in CLASSES:
        preds = [rule_classify(make_hand(c, rng)) for _ in range(50)]
        assert preds.count(c) / len(preds) >= 0.9, c


def test_stability_filter_needs_consecutive_frames():
    f = StabilityFilter(frames=3, min_conf=0.6, lost_frames=2)
    assert f.update("fist", 0.9) == "none"
    assert f.update("fist", 0.9) == "none"
    assert f.update("fist", 0.9) == "fist"        # third frame in a row
    assert f.update("point", 0.9) == "fist"       # one odd frame doesn't switch
    assert f.update("fist", 0.9) == "fist"
    assert f.update("point", 0.3) == "fist"       # low confidence counts as "none"
    assert f.update(None) == "fist"
    assert f.update(None) == "none"               # hand lost for 2 frames


def test_cooldown():
    c = Cooldown(1.0)
    assert c.ready("wave", 10.0)
    assert not c.ready("wave", 10.5)
    assert c.ready("wave", 11.1)


def test_wave_detector():
    w = WaveDetector(window_s=1.2, reversals=2, swing=0.04, span=0.10)
    t, fired = 0.0, False
    for i in range(30):  # palm swinging +-0.08 at ~2.5 Hz, 30 fps
        t += 1 / 30
        fired |= w.update(t, 0.5 + 0.08 * np.sin(2 * np.pi * 2.5 * t), True)
    assert fired

    w = WaveDetector()
    t, fired = 0.0, False
    for i in range(30):  # slow one-way move: not a wave
        t += 1 / 30
        fired |= w.update(t, 0.3 + 0.01 * i, True)
    assert not fired

    w = WaveDetector()
    t, fired = 0.0, False
    for i in range(30):  # small jitter: not a wave
        t += 1 / 30
        fired |= w.update(t, 0.5 + 0.01 * np.sin(2 * np.pi * 3 * t), True)
    assert not fired


def test_prop_detector_finds_green_object():
    frame = np.full((240, 320, 3), (60, 60, 60), np.uint8)
    cv2.circle(frame, (240, 80), 20, (40, 200, 40), -1)   # green in BGR
    cv2.circle(frame, (60, 180), 25, (40, 40, 200), -1)   # red: ignored
    prop = PropDetector("green").detect(frame)
    assert prop is not None
    assert abs(prop.x - 240 / 320) < 0.02 and abs(prop.y - 80 / 240) < 0.02

    assert PropDetector("green").detect(np.full((240, 320, 3), 60, np.uint8)) is None
    red = PropDetector("red").detect(frame)
    assert red is not None and abs(red.x - 60 / 320) < 0.02
