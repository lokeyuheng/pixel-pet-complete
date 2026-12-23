"""
Interaction evaluation: does the pet respond correctly, quickly, and ONLY when meant to?

1) Record a session with the webcam (one per person):

    python evaluation/live_eval.py record --subject P02

   The window shows a prompt ("DO: THUMBS UP") after a short rest, for every
   gesture several times in random order, then asks you to move naturally
   WITHOUT gesturing for 60 s. Every frame's raw prediction from every
   classifier is saved to results/interaction/<subject>_<time>_log.csv.

2) Analyse all recorded sessions:

    python evaluation/live_eval.py analyse

   The recordings are replayed through the stability filter / cooldown with
   different settings, so the same data shows the trade-off between false
   triggers and delay. Metrics (as planned in the literature review, Sec. 6):
     success rate     cue answered by the right response within 3 s
     wrong / missed   first response was another gesture / no response
     duplicates       extra responses to the same cue
     latency          cue -> pet response (includes human reaction time)
     filter delay     first frame the gesture was seen -> pet response
                      (the delay our filtering adds)
     false triggers   responses per minute while NOT gesturing
     FPS              frames processed per second
"""
import argparse
import csv
import glob
import random
import sys
import time
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import RESULTS  # noqa: E402

OUT = RESULTS / "interaction"
TARGETS = ["open_palm", "point", "fist", "thumbs_up", "peace", "pinch", "middle_finger", "wave"]
PROMPTS = {"open_palm": "OPEN PALM", "point": "POINT", "fist": "FIST", "thumbs_up": "THUMBS UP",
           "peace": "PEACE SIGN", "pinch": "PINCH", "middle_finger": "MIDDLE FINGER", "wave": "WAVE"}
CUE_S = 3.0
CLASSIFIERS = ["rf", "rules", "mediapipe"]
CONFIGS = {  # name: (stable frames, min confidence, cooldown s)
    "no filter": (1, 0.0, 0.0),
    "light": (2, 0.5, 0.5),
    "default": (4, 0.6, 1.0),
    "strict": (8, 0.8, 1.5),
}


# --- 1) recording ---------------------------------------------------------------

def record(args):
    import cv2

    from vision.classifier import GestureClassifier
    from vision.hand_tracker import HandTracker, draw_hand
    from vision.pipeline import hand_point

    clfs = {}
    for name in CLASSIFIERS:
        try:
            clfs[name] = GestureClassifier(name)
        except FileNotFoundError as exc:
            print(f"Skipping {name}: {exc}")
    tracker = HandTracker()
    cap = cv2.VideoCapture(args.camera)
    if not cap.isOpened():
        raise SystemExit("Could not open the webcam.")

    trials = [t for t in TARGETS for _ in range(args.reps)]
    random.Random(args.seed).shuffle(trials)
    schedule, t = [], 0.0  # (start, end, phase, target, trial id)
    for i, target in enumerate(trials):
        rest = random.Random(args.seed + i).uniform(2.0, 3.5)
        schedule.append((t, t + rest, "rest", "", i))
        schedule.append((t + rest, t + rest + CUE_S, "cue", target, i))
        t += rest + CUE_S
    schedule.append((t, t + 3, "rest", "", -1))
    schedule.append((t + 3, t + 3 + args.free, "free", "", -1))
    total = t + 3 + args.free

    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"{args.subject}_{time.strftime('%Y%m%d-%H%M%S')}_log.csv"
    header = ["subject", "t", "phase", "target", "trial", "hand", "palm_x", "track_ms"]
    header += [f"{c}_{k}" for c in clfs for k in ("label", "conf")]

    font = cv2.FONT_HERSHEY_SIMPLEX
    started, t0 = False, 0.0
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            frame = cv2.flip(frame, 1)
            now = time.time()
            ts = time.perf_counter()
            obs = tracker.process(frame, now * 1000)
            track_ms = (time.perf_counter() - ts) * 1000
            if obs is not None:
                draw_hand(frame, obs.landmarks)

            if not started:
                cv2.putText(frame, "Press SPACE to start", (30, 60), font, 1.0, (255, 255, 255), 2, cv2.LINE_AA)
            else:
                el = now - t0
                if el >= total:
                    break
                start, end, phase, target, trial = next(s for s in schedule if s[0] <= el < s[1])
                row = [args.subject, f"{el:.3f}", phase, target, trial, int(obs is not None)]
                row.append(f"{hand_point(obs.landmarks, 'open_palm')[0]:.4f}" if obs else "")
                row.append(f"{track_ms:.1f}")
                for c in clfs.values():
                    lab, conf = c.predict(obs) if obs else ("", 0.0)
                    row += [lab, f"{conf:.3f}"]
                w.writerow(row)

                text = {"rest": "Relax (no gesture)", "free": "Move naturally - NO gestures",
                        "cue": f"DO: {PROMPTS.get(target, '')}"}[phase]
                colour = (0, 220, 255) if phase == "cue" else (200, 200, 200)
                cv2.putText(frame, text, (30, 60), font, 1.2, colour, 3, cv2.LINE_AA)
                left = end - el if phase != "cue" else total - el
                cv2.putText(frame, f"{left:4.1f}s", (30, frame.shape[0] - 20), font, 0.7, (200, 200, 200), 2)
            cv2.imshow("Pixel Pet - interaction test (q to stop)", frame)
            key = cv2.waitKey(1) & 0xFF
            if key == ord("q"):
                break
            if key == ord(" ") and not started:
                started, t0 = True, time.time()
    cap.release()
    tracker.close()
    cv2.destroyAllWindows()
    print(f"Saved {path}\nNext: python evaluation/live_eval.py analyse")


# --- 2) analysis ------------------------------------------------------------------

def replay(rows, clf, frames, min_conf, cooldown):
    """Re-run the live filtering on a recording. Returns per-frame stable labels and events."""
    from vision.filters import Cooldown, StabilityFilter, WaveDetector

    filt, cd, wave = StabilityFilter(frames, min_conf), Cooldown(cooldown), WaveDetector()
    prev, out = "none", []
    for r in rows:
        t = float(r["t"])
        raw = r[f"{clf}_label"] or None
        conf = float(r[f"{clf}_conf"] or 0)
        stable = filt.update(raw, conf)
        events = []
        if stable == "thumbs_up" and prev != "thumbs_up" and cd.ready("thumbs_up", t):
            events.append("thumbs_up")
        prev = stable
        x = float(r["palm_x"]) if r["palm_x"] else None
        if wave.update(t, x, raw == "open_palm" or stable == "open_palm") and cd.ready("wave", t):
            events.append("wave")
        out.append((t, raw, stable, events))
    return out


def responses(replayed):
    """Moments the pet would react: entering a new non-none gesture, or an event."""
    res, prev = [], "none"
    for t, _raw, stable, events in replayed:
        # thumbs up reacts through its (cooled-down) event, so its state change isn't counted twice
        if stable != prev and stable not in ("none", "thumbs_up"):
            res.append((t, stable))
        prev = stable
        for e in events:
            res.append((t, e))
    return res


def score_session(rows, clf, cfg):
    rep = replay(rows, clf, *cfg)
    resp = responses(rep)
    trials = defaultdict(lambda: {"target": "", "onset": None})
    for r in rows:
        if r["phase"] == "cue":
            tr = trials[int(r["trial"])]
            tr["target"] = r["target"]
            tr["onset"] = float(r["t"]) if tr["onset"] is None else tr["onset"]
    results = []
    for tr in trials.values():
        t0, target = tr["onset"], tr["target"]
        window = [(t, g) for t, g in resp if t0 <= t <= t0 + CUE_S + 0.5]
        if target == "wave":  # a wave is only a wave event; an open palm alone isn't a response
            window = [(t, g) for t, g in window if g == "wave"] or window[:0]
        first = window[0] if window else None
        seen = next((t for t, raw, *_ in rep if t0 <= t <= t0 + CUE_S and raw == target), None)
        if target == "wave":
            seen = next((t for t, raw, *_ in rep if t0 <= t <= t0 + CUE_S and raw == "open_palm"), None)
        outcome = "missed" if first is None else ("correct" if first[1] == target else "wrong")
        results.append({
            "target": target, "outcome": outcome,
            "latency": first[0] - t0 if outcome == "correct" else None,
            "filter_delay": first[0] - seen if outcome == "correct" and seen is not None else None,
            "duplicates": max(0, sum(1 for _, g in window if g == target) - 1),
        })
    free = [x for x, r in zip(rep, rows) if r["phase"] == "free"]
    minutes = (free[-1][0] - free[0][0]) / 60 if len(free) > 1 else 0
    free_resp = responses(free)
    return results, (len(free_resp), minutes)


def analyse(args):
    files = sorted(glob.glob(str(OUT / "*_log.csv")))
    if not files:
        raise SystemExit("No recordings yet. Run: python evaluation/live_eval.py record --subject <name>")
    sessions = []
    for fpath in files:
        with open(fpath) as f:
            sessions.append(list(csv.DictReader(f)))
    clfs = [c for c in CLASSIFIERS if f"{c}_label" in sessions[0][0]]

    lines = ["# Interaction results", "", f"{len(sessions)} session(s): " + ", ".join(Path(f).name for f in files), ""]
    # FPS and timing
    fps = [len(s) / (float(s[-1]["t"]) - float(s[0]["t"])) for s in sessions]
    track = [float(r["track_ms"]) for s in sessions for r in s]
    lines += [f"- frames per second (whole pipeline, all classifiers logging): {np.mean(fps):.1f}",
              f"- MediaPipe hand tracking time: {np.median(track):.1f} ms per frame (median)", "",
              "| Classifier | Filter | Success | Wrong | Missed | Duplicates | Latency (s, median) | "
              "Filter delay (s, median) | False triggers / min |",
              "| --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    table, per_target = [], {}
    for clf in clfs:
        for cname, cfg in CONFIGS.items():
            res, (n_false, mins) = [], (0, 0.0)
            for s in sessions:
                r, (nf, m) = score_session(s, clf, cfg)
                res += r
                n_false, mins = n_false + nf, mins + m
            n = len(res)
            frac = lambda o: sum(x["outcome"] == o for x in res) / n
            lat = [x["latency"] for x in res if x["latency"] is not None]
            dly = [x["filter_delay"] for x in res if x["filter_delay"] is not None]
            row = {"classifier": clf, "filter": cname, "success": frac("correct"), "wrong": frac("wrong"),
                   "missed": frac("missed"), "duplicates": sum(x["duplicates"] for x in res) / n,
                   "latency": np.median(lat) if lat else np.nan, "delay": np.median(dly) if dly else np.nan,
                   "false_per_min": n_false / mins if mins else np.nan}
            table.append(row)
            lines.append(f"| {clf} | {cname} | {row['success']:.2f} | {row['wrong']:.2f} | {row['missed']:.2f} | "
                         f"{row['duplicates']:.2f} | {row['latency']:.2f} | {row['delay']:.2f} | "
                         f"{row['false_per_min']:.1f} |")
            if cname == "default":
                by = defaultdict(list)
                for x in res:
                    by[x["target"]].append(x["outcome"] == "correct")
                per_target[clf] = {t: np.mean(v) for t, v in by.items()}

    lines += ["", "Success rate per gesture (default filter):", "",
              "| Gesture | " + " | ".join(clfs) + " |", "| --- |" + " --- |" * len(clfs)]
    for t in TARGETS:
        lines.append(f"| {t} | " + " | ".join(f"{per_target[c].get(t, float('nan')):.2f}" for c in clfs) + " |")
    lines += ["", "Latency includes the person's reaction time to the on-screen cue; "
              "filter delay is the part added by the stability filter."]
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "summary.md").write_text("\n".join(lines))
    with open(OUT / "summary.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(table[0]))
        w.writeheader()
        w.writerows(table)
    print("\n".join(lines))

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(5.6, 3.6))
    for clf in clfs:
        pts = [r for r in table if r["classifier"] == clf]
        ax.plot([r["delay"] for r in pts], [r["false_per_min"] for r in pts], "o-", label=clf)
        if clf == clfs[0]:  # label the filter settings once, on the first line
            for r in pts:
                ax.annotate(r["filter"], (r["delay"], r["false_per_min"]), fontsize=7,
                            textcoords="offset points", xytext=(5, 6))
    ax.set_yscale("symlog", linthresh=1)  # spreads out the small values near zero
    ax.set_xlabel("Filter delay (s, median)")
    ax.set_ylabel("False triggers per minute")
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(OUT / "tradeoff.png", dpi=200)
    plt.close(fig)
    print(f"Saved results to {OUT}")


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("record")
    r.add_argument("--subject", required=True)
    r.add_argument("--reps", type=int, default=3, help="times each gesture is asked for")
    r.add_argument("--free", type=float, default=60, help="seconds of natural movement")
    r.add_argument("--camera", type=int, default=0)
    r.add_argument("--seed", type=int, default=0)
    sub.add_parser("analyse")
    args = ap.parse_args()
    record(args) if args.cmd == "record" else analyse(args)


if __name__ == "__main__":
    main()
