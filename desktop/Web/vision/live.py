"""
Live gesture server: reads the webcam with OpenCV, runs the gesture pipeline,
and sends the results to the browser over a WebSocket (ws://localhost:8765).

    python -m vision.live                       # Random Forest (after training)
    python -m vision.live --classifier rules    # no training needed
    python -m vision.live --prop blue           # colour of your "food" prop
    python -m vision.live --no-window           # without the debug window

In the web app, choose "Hand tracking: Python + OpenCV".
Press q in the debug window to stop.

Message sent ~30 times a second (JSON):
  {"gesture": "Open_Palm", "x": 0.52, "y": 0.61, "conf": 0.93,
   "events": ["Wave"], "prop": {"x": 0.4, "y": 0.7} | null,
   "fps": 29.7, "ms": 18.2, "classifier": "rf"}
"""
import argparse
import asyncio
import json
import threading
import time

import cv2

from .config import TO_FRONTEND
from .hand_tracker import draw_hand
from .pipeline import GesturePipeline

EVENT_NAMES = {"thumbs_up": "Thumb_Up", "wave": "Wave"}


class Broadcaster:
    """Runs a WebSocket server in a background thread and sends the latest message."""

    def __init__(self, port: int):
        self.port = port
        self.message, self.version = None, 0
        self.lock = threading.Lock()
        self.clients = 0
        threading.Thread(target=self._run, daemon=True).start()

    def publish(self, message: dict):
        with self.lock:
            self.message = json.dumps(message)
            self.version += 1

    def _run(self):
        asyncio.run(self._serve())

    async def _serve(self):
        from websockets.asyncio.server import serve

        async with serve(self._handler, "localhost", self.port):
            print(f"WebSocket server on ws://localhost:{self.port}")
            await asyncio.Future()

    async def _handler(self, ws):
        self.clients += 1
        seen = -1
        try:
            while True:
                with self.lock:
                    msg, ver = self.message, self.version
                if msg is not None and ver != seen:
                    await ws.send(msg)
                    seen = ver
                await asyncio.sleep(0.005)
        except Exception:
            pass
        finally:
            self.clients -= 1


def overlay(frame, r, fps, clients, classifier):
    h, w = frame.shape[:2]
    if r.obs is not None:
        draw_hand(frame, r.obs.landmarks)
    cv2.rectangle(frame, (0, 0), (w, 56), (30, 30, 30), -1)
    raw = r.raw or "no hand"
    cv2.putText(frame, f"stable: {r.stable}   raw: {raw} ({r.conf:.2f})", (10, 22),
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2, cv2.LINE_AA)
    cv2.putText(frame, f"{classifier}  {fps:4.1f} fps  browser clients: {clients}", (10, 46),
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (180, 180, 180), 1, cv2.LINE_AA)
    for i, e in enumerate(r.events):
        cv2.putText(frame, e.upper() + "!", (w - 200, 100 + 36 * i), cv2.FONT_HERSHEY_SIMPLEX, 1.0,
                    (0, 220, 255), 3, cv2.LINE_AA)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--camera", type=int, default=0)
    ap.add_argument("--classifier", choices=["rf", "rules", "mediapipe"], default="rf")
    ap.add_argument("--prop", default="green", help="food colour: green, blue, yellow, red, pink, or none")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--no-window", action="store_true")
    args = ap.parse_args()

    pipeline = GesturePipeline(args.classifier, None if args.prop == "none" else args.prop)
    cap = cv2.VideoCapture(args.camera)
    if not cap.isOpened():
        raise SystemExit("Could not open the webcam. On a Mac, allow camera access for your terminal / VS Code.")
    server = Broadcaster(args.port)

    fps, last = 0.0, time.time()
    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            frame = cv2.flip(frame, 1)  # mirror, like a selfie camera
            t0 = time.time()
            r = pipeline.step(frame, t0)
            proc_ms = (time.time() - t0) * 1000

            now = time.time()
            fps = 0.9 * fps + 0.1 * (1 / max(now - last, 1e-6))
            last = now

            server.publish({
                "gesture": TO_FRONTEND[r.stable],
                "x": r.hand[0] if r.hand else None,
                "y": r.hand[1] if r.hand else None,
                "conf": round(r.conf, 3),
                "events": [EVENT_NAMES[e] for e in r.events],
                "prop": {"x": r.prop.x, "y": r.prop.y} if r.prop else None,
                "fps": round(fps, 1),
                "ms": round(proc_ms, 1),
                "classifier": args.classifier,
            })

            if not args.no_window:
                overlay(frame, r, fps, server.clients, args.classifier)
                if pipeline.props:
                    pipeline.props.draw(frame, r.prop)
                cv2.imshow("Pixel Pet - Python gestures (q to quit)", frame)
                if cv2.waitKey(1) & 0xFF == ord("q"):
                    break
    finally:
        cap.release()
        pipeline.close()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
