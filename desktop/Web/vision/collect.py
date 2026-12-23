"""
Record a labelled hand-landmark dataset from your webcam.

Each person records separately with their own --subject name, so the model can
later be tested on a person it was NOT trained on (subject-wise evaluation).

    python -m vision.collect --subject P01
    python -m vision.collect --subject P02

Controls (in the camera window):
    0-7    choose the gesture to record (shown on screen)
    r      start / stop recording that gesture
    q      quit and save

Tips for a good dataset:
  * record every gesture with both hands, at different distances and angles
  * for 0 "none", move your hand around naturally, scratch your face, type,
    reach for things: everything the pet should NOT react to
  * aim for the target count per gesture (default 300 frames, about 10-15 s)

Saved as data/landmarks/<subject>_<timestamp>.csv: one row per frame with the
raw 21 landmarks, so features can be recomputed later.
"""
import argparse
import csv
import time

import cv2

from .config import CLASSES, DATA_DIR
from .hand_tracker import HandTracker, draw_hand

HEADER = (["subject", "session", "t", "label", "handedness", "mp_label", "mp_score"]
          + [f"{a}{i}" for i in range(21) for a in "xyz"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--subject", required=True, help="who is recording, e.g. P01")
    ap.add_argument("--camera", type=int, default=0)
    ap.add_argument("--target", type=int, default=300, help="frames to record per gesture")
    args = ap.parse_args()

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    session = time.strftime("%Y%m%d-%H%M%S")
    path = DATA_DIR / f"{args.subject}_{session}.csv"
    counts = {c: 0 for c in CLASSES}
    current, recording = 1, False

    cap = cv2.VideoCapture(args.camera)
    if not cap.isOpened():
        raise SystemExit("Could not open the webcam. On a Mac, allow camera access for your terminal / VS Code.")
    tracker = HandTracker()
    t0 = time.time()

    with open(path, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(HEADER)
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            frame = cv2.flip(frame, 1)  # mirror view
            now = time.time()
            obs = tracker.process(frame, (now - t0) * 1000)
            label = CLASSES[current]

            if obs is not None:
                draw_hand(frame, obs.landmarks, (0, 0, 255) if recording else (80, 220, 120))
                if recording:
                    writer.writerow([args.subject, session, f"{now - t0:.3f}", label, obs.handedness,
                                     obs.builtin_label, f"{obs.builtin_score:.3f}"]
                                    + [f"{v:.5f}" for v in obs.landmarks.ravel()])
                    counts[label] += 1
                    if counts[label] >= args.target:
                        recording = False

            # on-screen help
            cv2.rectangle(frame, (0, 0), (frame.shape[1], 34), (30, 30, 30), -1)
            status = "REC" if recording else "paused (r = record)"
            cv2.putText(frame, f"[{current}] {label}  {counts[label]}/{args.target}  {status}",
                        (10, 23), cv2.FONT_HERSHEY_SIMPLEX, 0.65,
                        (0, 0, 255) if recording else (255, 255, 255), 2, cv2.LINE_AA)
            for i, c in enumerate(CLASSES):
                colour = (0, 200, 0) if counts[c] >= args.target else (200, 200, 200)
                cv2.putText(frame, f"{i} {c}: {counts[c]}", (10, 60 + 22 * i),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.5, colour, 1, cv2.LINE_AA)
            if obs is None:
                cv2.putText(frame, "no hand", (10, frame.shape[0] - 12),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2, cv2.LINE_AA)
            cv2.imshow("Pixel Pet - collect gestures", frame)

            key = cv2.waitKey(1) & 0xFF
            if key == ord("q"):
                break
            if key == ord("r"):
                recording = not recording
            if ord("0") <= key <= ord(str(len(CLASSES) - 1)):
                current, recording = key - ord("0"), False

    cap.release()
    tracker.close()
    cv2.destroyAllWindows()
    print(f"Saved {sum(counts.values())} frames to {path}")
    for c in CLASSES:
        print(f"  {c:14s} {counts[c]}")


if __name__ == "__main__":
    main()
