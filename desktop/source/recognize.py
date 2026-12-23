"""Run recognition at camera speed and serve the newest result on demand."""
import base64
from collections import deque
import json
import sys
import threading
import time

import cv2
from vision.config import TO_FRONTEND
from vision.pipeline import GesturePipeline


def response(result):
    return {
        "op": "recognition",
        "gesture": TO_FRONTEND[result.stable] if result.hand else "None",
        "raw": TO_FRONTEND.get(result.raw, "None"),
        "confidence": float(result.conf),
        "tracked": result.hand is not None,
        "x": result.hand[0] if result.hand else 0,
        "y": result.hand[1] if result.hand else 0,
        "events": ["Wave" if event == "wave" else "Thumb_Up" for event in result.events],
        "prop": {"x": float(result.prop.x), "y": float(result.prop.y)} if result.prop else None,
    }


class Camera:
    def __init__(self):
        self.changed = threading.Condition()
        self.stopped = threading.Event()
        self.latest = None
        self.events = deque(maxlen=8)
        self.error = None

    def capture(self):
        pipeline = camera = None
        try:
            pipeline = GesturePipeline(classifier="rf", prop_colour="green")
            camera = cv2.VideoCapture(0)
            if not camera.isOpened():
                raise RuntimeError("Cannot open the webcam. Check camera permissions and close other camera apps.")
            times = deque()
            while not self.stopped.is_set():
                ok, frame = camera.read()
                if not ok:
                    raise RuntimeError("Camera disconnected. Reconnect it and try again.")
                frame = cv2.flip(frame, 1)
                result = response(pipeline.step(frame, time.monotonic()))
                now = time.monotonic()
                times.append(now)
                while len(times) > 2 and times[1] < now - 1:
                    times.popleft()
                result["fps"] = round((len(times)-1)/max(now-times[0], 1e-6), 1)
                with self.changed:
                    self.events.extend(result.pop("events"))
                    self.latest = result, frame
                    self.changed.notify()
        except Exception as error:
            with self.changed:
                self.error = str(error) or "Camera processing failed."
                self.changed.notify()
        finally:
            if camera is not None:
                camera.release()
            if pipeline is not None:
                pipeline.close()

    def preview(self):
        with self.changed:
            self.changed.wait_for(lambda: self.latest is not None or self.error)
            if self.error:
                return {"op": "recognition", "error": self.error}
            result, frame = self.latest
            self.latest = None
            events = list(self.events)
            self.events.clear()
        # Only the display copy is compressed. The classifier sees the original frame.
        height, width = frame.shape[:2]
        if width > 1280:
            frame = cv2.resize(frame, (1280, round(height*1280/width)), interpolation=cv2.INTER_AREA)
        ok, jpeg = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 88])
        if not ok:
            raise RuntimeError("Could not encode the camera preview.")
        return dict(result, events=events, preview=base64.b64encode(jpeg).decode("ascii"))


def main():
    camera = Camera()
    capture = threading.Thread(target=camera.capture, daemon=True)
    capture.start()
    try:
        for _ in sys.stdin.buffer:
            print(json.dumps(camera.preview()), flush=True)
            if camera.error:
                break
    finally:
        camera.stopped.set()
        capture.join(timeout=2)


if __name__ == "__main__":
    main()
