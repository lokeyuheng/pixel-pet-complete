"""
Webcam hand tracking with MediaPipe's Gesture Recognizer (Python Tasks API).

For each frame it returns the 21 hand landmarks, which hand it is, and
MediaPipe's own built-in gesture guess (kept only as a baseline to compare
our Random Forest against).
"""
import urllib.request
from dataclasses import dataclass

import cv2
import mediapipe as mp
import numpy as np
from mediapipe.tasks import python as mp_tasks
from mediapipe.tasks.python import vision as mp_vision

from .config import GESTURE_MODEL_PATH, GESTURE_MODEL_URL, MODELS_DIR

# pairs of landmark ids to draw the hand skeleton
CONNECTIONS = [
    (0, 1), (1, 2), (2, 3), (3, 4), (0, 5), (5, 6), (6, 7), (7, 8),
    (5, 9), (9, 10), (10, 11), (11, 12), (9, 13), (13, 14), (14, 15), (15, 16),
    (13, 17), (17, 18), (18, 19), (19, 20), (0, 17),
]


def ensure_model():
    """Download MediaPipe's gesture model the first time (about 8 MB)."""
    if not GESTURE_MODEL_PATH.exists():
        MODELS_DIR.mkdir(parents=True, exist_ok=True)
        print(f"Downloading {GESTURE_MODEL_URL} ...")
        urllib.request.urlretrieve(GESTURE_MODEL_URL, GESTURE_MODEL_PATH)
    return GESTURE_MODEL_PATH


@dataclass
class HandObservation:
    landmarks: np.ndarray      # (21, 3) normalised image coordinates
    handedness: str            # "Left" or "Right"
    builtin_label: str         # MediaPipe's own gesture guess, e.g. "Open_Palm"
    builtin_score: float


class HandTracker:
    """Wraps MediaPipe GestureRecognizer in VIDEO mode (it tracks between frames)."""

    def __init__(self, min_confidence: float = 0.5):
        options = mp_vision.GestureRecognizerOptions(
            base_options=mp_tasks.BaseOptions(model_asset_path=str(ensure_model())),
            running_mode=mp_vision.RunningMode.VIDEO,
            num_hands=1,
            min_hand_detection_confidence=min_confidence,
            min_hand_presence_confidence=min_confidence,
            min_tracking_confidence=min_confidence,
        )
        self.recognizer = mp_vision.GestureRecognizer.create_from_options(options)
        self.last_ts = -1

    def process(self, frame_bgr: np.ndarray, timestamp_ms: int) -> HandObservation | None:
        """frame_bgr should already be mirrored (cv2.flip(frame, 1)), like a selfie view."""
        ts = max(int(timestamp_ms), self.last_ts + 1)  # MediaPipe needs increasing timestamps
        self.last_ts = ts
        rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
        image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
        result = self.recognizer.recognize_for_video(image, ts)
        if not result.hand_landmarks:
            return None
        lm = np.array([[p.x, p.y, p.z] for p in result.hand_landmarks[0]], np.float32)
        hand = result.handedness[0][0].category_name if result.handedness else "Right"
        if result.gestures and result.gestures[0]:
            g = result.gestures[0][0]
            label, score = g.category_name or "None", float(g.score)
        else:
            label, score = "None", 0.0
        return HandObservation(lm, hand, label, score)

    def close(self):
        self.recognizer.close()


def draw_hand(frame: np.ndarray, lm: np.ndarray, colour=(80, 220, 120)):
    """Draw the hand skeleton on a BGR frame (for the debug window)."""
    h, w = frame.shape[:2]
    pts = [(int(x * w), int(y * h)) for x, y, _ in lm]
    for a, b in CONNECTIONS:
        cv2.line(frame, pts[a], pts[b], colour, 2, cv2.LINE_AA)
    for p in pts:
        cv2.circle(frame, p, 4, (255, 255, 255), -1, cv2.LINE_AA)
        cv2.circle(frame, p, 4, colour, 1, cv2.LINE_AA)
