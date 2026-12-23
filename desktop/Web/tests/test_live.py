"""End-to-end test of the live pipeline and WebSocket server, with a fake hand tracker."""
import asyncio
import json
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from synthetic_hands import make_hand  # noqa: E402
from vision.hand_tracker import HandObservation  # noqa: E402
from vision.pipeline import GesturePipeline  # noqa: E402


class FakeTracker:
    """Plays back a script of (label, palm x) instead of reading a webcam."""

    def __init__(self, script):
        self.script, self.i = script, 0
        self.rng = np.random.default_rng(0)

    def process(self, frame, ts):
        label, x = self.script[min(self.i, len(self.script) - 1)]
        self.i += 1
        if label is None:
            return None
        lm = make_hand(label, self.rng)
        lm[:, 0] += x - lm[9, 0]  # put the palm at x
        return HandObservation(lm, "Right", "None", 0.0)

    def close(self):
        pass


def run(script, fps=30):
    p = GesturePipeline("rules", prop_colour=None, tracker=FakeTracker(script))
    frame = np.zeros((48, 64, 3), np.uint8)
    out = [p.step(frame, i / fps) for i in range(len(script))]
    return out


def test_thumbs_up_fires_once_after_it_is_stable():
    results = run([("thumbs_up", 0.5)] * 20)
    events = [i for i, r in enumerate(results) for e in r.events if e == "thumbs_up"]
    assert len(events) == 1 and events[0] >= 3   # needs STABLE_FRAMES first


def test_wave_event():
    script = [("open_palm", 0.5 + 0.1 * np.sin(2 * np.pi * 2.5 * i / 30)) for i in range(40)]
    assert any("wave" in r.events for r in run(script))


def test_flicker_is_filtered():
    script = [("open_palm", 0.5)] * 10 + [("fist", 0.5)] + [("open_palm", 0.5)] * 5
    assert all(r.stable != "fist" for r in run(script))


def test_websocket_broadcast():
    from vision.live import Broadcaster
    from websockets.asyncio.client import connect

    server = Broadcaster(8799)
    time.sleep(0.5)

    async def receive():
        async with connect("ws://localhost:8799") as ws:
            server.publish({"gesture": "Open_Palm", "x": 0.3, "y": 0.4, "events": ["Wave"]})
            return json.loads(await asyncio.wait_for(ws.recv(), 2))

    msg = asyncio.run(receive())
    assert msg["gesture"] == "Open_Palm" and msg["events"] == ["Wave"]
