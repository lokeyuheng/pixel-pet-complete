"""Shared settings for the Python gesture system."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MODELS_DIR = Path(__file__).resolve().parent / "models"
DATA_DIR = ROOT / "data" / "landmarks"
RESULTS_DIR = ROOT / "results"

# Gesture classes the Random Forest learns. "none" = a hand doing nothing in
# particular (resting, moving around): it teaches the model what NOT to react to.
CLASSES = ["none", "open_palm", "point", "fist", "thumbs_up", "peace", "pinch", "middle_finger"]

# Names the frontend (Pet.js) already understands
TO_FRONTEND = {
    "none": "None",
    "open_palm": "Open_Palm",
    "point": "Pointing_Up",
    "fist": "Closed_Fist",
    "thumbs_up": "Thumb_Up",
    "peace": "Victory",
    "pinch": "Pinch",
    "middle_finger": "Middle_Finger",
}

# MediaPipe's built-in gesture names -> our classes (baseline comparison).
# It has no pinch or middle-finger gesture, so it can never predict those.
FROM_MEDIAPIPE = {
    "None": "none",
    "Open_Palm": "open_palm",
    "Pointing_Up": "point",
    "Closed_Fist": "fist",
    "Thumb_Up": "thumbs_up",
    "Victory": "peace",
    "Thumb_Down": "none",
    "ILoveYou": "none",
}

GESTURE_MODEL_URL = (
    "https://storage.googleapis.com/mediapipe-models/gesture_recognizer/"
    "gesture_recognizer/float16/1/gesture_recognizer.task"
)
GESTURE_MODEL_PATH = MODELS_DIR / "gesture_recognizer.task"
RF_MODEL_PATH = MODELS_DIR / "gesture_rf.joblib"

# --- live filtering (see filters.py) ---
STABLE_FRAMES = 4        # a gesture must be the top prediction this many frames in a row
MIN_CONFIDENCE = 0.6     # ...with at least this probability
LOST_HAND_FRAMES = 3     # frames without a hand before the gesture becomes "none"
EVENT_COOLDOWN_S = 1.0   # one-shot events (thumbs up, wave) can't repeat faster than this
WAVE_WINDOW_S = 1.2      # look at the last 1.2 s of palm movement
WAVE_MIN_REVERSALS = 2   # left-right-left counts as 2 direction changes
WAVE_MIN_SWING = 0.04    # each swing must move at least 4% of the image width
WAVE_MIN_RANGE = 0.10    # and the whole wave must span at least 10% of the width
