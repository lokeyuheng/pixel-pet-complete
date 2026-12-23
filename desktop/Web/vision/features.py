"""
Hand landmarks -> feature vector, plus a rule-based classifier used as a baseline.

MediaPipe gives 21 landmarks per hand (x, y in 0..1 image units, z = relative
depth). Raw coordinates change with where the hand is in the image and how
close it is to the camera, so we normalise them before classification
(similar to Yun et al. 2024 and Ulrich et al. 2024):

  1. translate so the wrist (landmark 0) is the origin   -> position invariant
  2. divide by the palm size (wrist to middle-finger knuckle, landmark 9)
                                                         -> scale invariant
  3. mirror left hands so they look like right hands     -> handedness invariant

Extra hand-crafted features are appended: how straight each finger is, and
the thumb-index tip distance (for pinch).
"""
import numpy as np

WRIST, THUMB_MCP, THUMB_TIP = 0, 2, 4
FINGERS = {  # (PIP joint, tip)
    "index": (6, 8),
    "middle": (10, 12),
    "ring": (14, 16),
    "pinky": (18, 20),
}
INDEX_MCP, MIDDLE_MCP = 5, 9


def as_array(landmarks) -> np.ndarray:
    """MediaPipe landmark list (or a flat list of 63 numbers) -> (21, 3) array."""
    if isinstance(landmarks, np.ndarray):
        return landmarks.reshape(21, 3).astype(np.float32)
    if len(landmarks) == 63:
        return np.asarray(landmarks, np.float32).reshape(21, 3)
    return np.array([[p.x, p.y, p.z] for p in landmarks], np.float32)


def palm_size(lm: np.ndarray) -> float:
    return float(np.linalg.norm(lm[MIDDLE_MCP, :2] - lm[WRIST, :2])) or 1e-6


def finger_ratios(lm: np.ndarray) -> dict:
    """Tip-to-wrist distance / joint-to-wrist distance for each finger.

    > ~1.2 means the finger is straight, < ~1.05 means it's curled. Using
    distances (not 'is the tip above the knuckle') works when the hand is tilted.
    """
    w = lm[WRIST, :2]
    d = lambda i: np.linalg.norm(lm[i, :2] - w)
    ratios = {name: d(tip) / max(d(pip), 1e-6) for name, (pip, tip) in FINGERS.items()}
    ratios["thumb"] = d(THUMB_TIP) / max(d(THUMB_MCP), 1e-6)
    return ratios


def features(landmarks, handedness: str = "Right") -> np.ndarray:
    """69 numbers: 63 normalised coordinates + 5 finger ratios + pinch distance."""
    lm = as_array(landmarks)
    rel = lm - lm[WRIST]
    rel = rel / palm_size(lm)
    if handedness == "Left":
        rel[:, 0] = -rel[:, 0]
    r = finger_ratios(lm)
    pinch = np.linalg.norm(lm[THUMB_TIP, :2] - lm[FINGERS["index"][1], :2]) / palm_size(lm)
    extra = [r["thumb"], r["index"], r["middle"], r["ring"], r["pinky"], pinch]
    return np.concatenate([rel.ravel(), np.asarray(extra, np.float32)])


FEATURE_NAMES = (
    [f"{axis}{i}" for i in range(21) for axis in "xyz"]
    + ["ratio_thumb", "ratio_index", "ratio_middle", "ratio_ring", "ratio_pinky", "pinch_dist"]
)


# --- rule-based baseline ------------------------------------------------------

STRAIGHT, CURLED, PINCH = 1.2, 1.05, 0.30


def rule_classify(landmarks, handedness: str = "Right") -> str:
    """Hand-written rules on finger straightness (the approach used in v1).

    Kept as a baseline: the Random Forest is compared against it in train.py.
    """
    lm = as_array(landmarks)
    r = finger_ratios(lm)
    s = {f: r[f] > STRAIGHT for f in FINGERS}
    c = {f: r[f] < CURLED for f in FINGERS}
    scale = palm_size(lm)
    pinch = np.linalg.norm(lm[THUMB_TIP, :2] - lm[FINGERS["index"][1], :2]) / scale

    if s["middle"] and c["index"] and c["ring"] and c["pinky"]:
        return "middle_finger"
    if pinch < PINCH and not all(c.values()):
        return "pinch"
    if s["index"] and s["middle"] and c["ring"] and c["pinky"]:
        return "peace"
    if s["index"] and c["middle"] and c["ring"] and c["pinky"]:
        return "point"
    if all(s.values()):
        return "open_palm"
    if all(c.values()):
        # thumbs up: the thumb tip is clearly higher than every other fingertip
        # and than the index knuckle (image y grows downwards)
        tips_y = lm[[8, 12, 16, 20], 1].min()
        thumb_up = (lm[THUMB_TIP, 1] < tips_y - 0.2 * scale
                    and lm[THUMB_TIP, 1] < lm[INDEX_MCP, 1] - 0.2 * scale)
        return "thumbs_up" if thumb_up else "fist"
    return "none"
