"""
Coloured-prop detection for feeding, using classic OpenCV colour segmentation.

Hold up a brightly coloured object (e.g. a green bottle cap or a sticky note)
as "food". Steps:
  1. blur to reduce camera noise
  2. convert BGR -> HSV (hue separates colour from brightness, so lighting
     changes matter less than in RGB)
  3. keep pixels inside the colour's HSV range (cv2.inRange)
  4. morphological opening/closing to remove specks and fill gaps
  5. largest contour above a minimum area = the prop; its centroid = position
"""
from dataclasses import dataclass

import cv2
import numpy as np

# OpenCV hue runs 0-179. Red wraps around 0, so it needs two ranges.
PRESETS = {
    "green": [((40, 80, 60), (85, 255, 255))],
    "blue": [((95, 120, 60), (130, 255, 255))],
    "yellow": [((20, 120, 120), (35, 255, 255))],
    "red": [((0, 140, 90), (8, 255, 255)), ((170, 140, 90), (179, 255, 255))],
    "pink": [((150, 80, 120), (170, 255, 255))],
}


@dataclass
class Prop:
    x: float          # centroid, 0..1 of the image width
    y: float
    area: float       # fraction of the image
    box: tuple        # (x, y, w, h) in pixels


class PropDetector:
    def __init__(self, colour: str = "green", min_area: float = 0.003):
        if colour not in PRESETS:
            raise ValueError(f"colour must be one of {list(PRESETS)}")
        self.colour, self.ranges, self.min_area = colour, PRESETS[colour], min_area
        self.kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
        self.last_mask = None

    def detect(self, frame_bgr: np.ndarray) -> Prop | None:
        h, w = frame_bgr.shape[:2]
        hsv = cv2.cvtColor(cv2.GaussianBlur(frame_bgr, (7, 7), 0), cv2.COLOR_BGR2HSV)
        mask = np.zeros((h, w), np.uint8)
        for lo, hi in self.ranges:
            mask |= cv2.inRange(hsv, np.array(lo, np.uint8), np.array(hi, np.uint8))
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, self.kernel)
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, self.kernel)
        self.last_mask = mask

        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        if not contours:
            return None
        c = max(contours, key=cv2.contourArea)
        area = cv2.contourArea(c) / (h * w)
        if area < self.min_area:
            return None
        m = cv2.moments(c)
        cx, cy = m["m10"] / m["m00"], m["m01"] / m["m00"]
        return Prop(cx / w, cy / h, area, cv2.boundingRect(c))

    def draw(self, frame: np.ndarray, prop: Prop | None):
        if prop is None:
            return
        x, y, bw, bh = prop.box
        cv2.rectangle(frame, (x, y), (x + bw, y + bh), (0, 200, 255), 2)
        cv2.putText(frame, f"food ({self.colour})", (x, max(15, y - 6)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 200, 255), 1, cv2.LINE_AA)
