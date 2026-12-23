"""
Turning per-frame predictions into reliable pet commands.

A classifier's frame-by-frame output flickers, and normal hand movement
briefly looks like gestures. Following the continuous-recognition idea in
IPN Hand (Benitez-Garcia et al.), we separate "is this a real gesture?"
from "which gesture?":

  StabilityFilter  a gesture only counts once it has been the top prediction
                   for N frames in a row with enough confidence
  Cooldown         one-shot events (thumbs up, wave) can't fire again for a while
  WaveDetector     a rule on the palm's sideways movement over time
                   (direction changes + distance), since a single frame can't show a wave

Stricter settings mean fewer false triggers but a slower response: this
trade-off is measured in evaluation/live_eval.py.
"""
from collections import deque

from . import config


class StabilityFilter:
    def __init__(self, frames: int = config.STABLE_FRAMES, min_conf: float = config.MIN_CONFIDENCE,
                 lost_frames: int = config.LOST_HAND_FRAMES):
        self.frames, self.min_conf, self.lost_frames = frames, min_conf, lost_frames
        self.candidate, self.count, self.missing = "none", 0, 0
        self.stable = "none"

    def update(self, label: str | None, conf: float = 1.0) -> str:
        """label = this frame's prediction, or None when no hand was found."""
        if label is None:
            self.missing += 1
            if self.missing >= self.lost_frames:
                self.stable, self.candidate, self.count = "none", "none", 0
            return self.stable
        self.missing = 0
        if conf < self.min_conf:
            label = "none"
        if label == self.candidate:
            self.count += 1
        else:
            self.candidate, self.count = label, 1
        if self.count >= self.frames:
            self.stable = self.candidate
        return self.stable


class Cooldown:
    def __init__(self, seconds: float = config.EVENT_COOLDOWN_S):
        self.seconds = seconds
        self.last = {}

    def ready(self, name: str, now: float) -> bool:
        if now - self.last.get(name, -1e9) >= self.seconds:
            self.last[name] = now
            return True
        return False


class WaveDetector:
    """Detects waving: an open palm swinging left-right at least twice within ~1.2 s."""

    def __init__(self, window_s: float = config.WAVE_WINDOW_S, reversals: int = config.WAVE_MIN_REVERSALS,
                 swing: float = config.WAVE_MIN_SWING, span: float = config.WAVE_MIN_RANGE):
        self.window_s, self.reversals, self.swing, self.span = window_s, reversals, swing, span
        self.history = deque()  # (time, x)

    def update(self, now: float, x: float | None, palm_open: bool) -> bool:
        if x is None or not palm_open:
            self.history.clear()
            return False
        self.history.append((now, x))
        while self.history and now - self.history[0][0] > self.window_s:
            self.history.popleft()
        if self._is_wave():
            self.history.clear()  # one wave = one event
            return True
        return False

    def _is_wave(self) -> bool:
        xs = [x for _, x in self.history]
        if len(xs) < 6 or max(xs) - min(xs) < self.span:
            return False
        # count direction changes, ignoring wobbles smaller than `swing`
        reversals, direction, anchor = 0, 0, xs[0]
        for x in xs[1:]:
            move = x - anchor
            if abs(move) < self.swing:
                continue
            d = 1 if move > 0 else -1
            if direction and d != direction:
                reversals += 1
            direction, anchor = d, x
        return reversals >= self.reversals
