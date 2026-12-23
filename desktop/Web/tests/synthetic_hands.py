"""
Synthetic hand landmarks for automated tests (NOT real data, never report
these numbers). Builds a simple 2D hand: each finger is straight or curled,
then the hand is rotated, scaled, moved and given noise.
"""
import numpy as np

# finger base (MCP) positions relative to the wrist, palm size = 1, "up" = -y
BASES = {"index": (-0.35, -0.95), "middle": (0.0, -1.0), "ring": (0.3, -0.95), "pinky": (0.55, -0.8)}
SEG = {"index": (0.45, 0.3, 0.25), "middle": (0.5, 0.33, 0.27), "ring": (0.45, 0.3, 0.25), "pinky": (0.35, 0.25, 0.2)}
IDS = {"index": (5, 6, 7, 8), "middle": (9, 10, 11, 12), "ring": (13, 14, 15, 16), "pinky": (17, 18, 19, 20)}

POSES = {  # (index, middle, ring, pinky) straight?, thumb mode
    "open_palm": ((1, 1, 1, 1), "out"),
    "point": ((1, 0, 0, 0), "in"),
    "fist": ((0, 0, 0, 0), "in"),
    "thumbs_up": ((0, 0, 0, 0), "up"),
    "peace": ((1, 1, 0, 0), "in"),
    "pinch": ((2, 1, 1, 1), "pinch"),  # 2 = index bent towards the thumb
    "middle_finger": ((0, 1, 0, 0), "in"),
}


def _finger(base, segs, state, rng):
    x, y = base
    pts = [(x, y)]
    if state == 1:  # straight up
        angles = [-np.pi / 2] * 3
    elif state == 2:  # bent towards thumb (pinch)
        angles = [-np.pi / 2 - 0.6, -np.pi / 2 - 1.4, -np.pi / 2 - 2.1]
    else:  # curled back into the palm
        angles = [-np.pi / 2 + 1.6, -np.pi / 2 + 2.6, -np.pi / 2 + 3.1]
    for seg, a in zip(segs, angles):
        a += rng.normal(0, 0.08)
        x, y = x + seg * np.cos(a), y + seg * np.sin(a)
        pts.append((x, y))
    return pts


def make_hand(label: str, rng, hand_shape: float = 1.0):
    """Return (21, 3) landmarks in image coordinates for a gesture label."""
    if label == "none":  # random half-curled fingers: things the pet should ignore
        states = tuple(int(rng.random() < 0.5) for _ in range(4))
        thumb = rng.choice(["in", "out"])
        if states in [p[0] for p in POSES.values()]:
            states = (1, 0, 1, 0)
    else:
        states, thumb = POSES[label]
    lm = np.zeros((21, 3))
    for name, state in zip(BASES, states):
        bx, by = BASES[name]
        pts = _finger((bx * hand_shape, by), [s * hand_shape for s in SEG[name]], state, rng)
        for i, p in zip(IDS[name], pts):
            lm[i, :2] = p
    # thumb: CMC, MCP, IP, TIP
    if thumb == "out":
        t = [(-0.3, -0.25), (-0.6, -0.45), (-0.85, -0.6), (-1.05, -0.75)]
    elif thumb == "up":
        t = [(-0.3, -0.25), (-0.5, -0.6), (-0.55, -0.95), (-0.55, -1.3)]
    elif thumb == "pinch":
        tip = lm[8, :2] + rng.normal(0, 0.04, 2)
        t = [(-0.3, -0.25), (-0.55, -0.45), ((-0.55 + tip[0]) / 2, (-0.45 + tip[1]) / 2), tuple(tip)]
    else:
        t = [(-0.3, -0.25), (-0.45, -0.5), (-0.25, -0.65), (-0.05, -0.7)]
    for i, p in zip((1, 2, 3, 4), t):
        lm[i, :2] = p
    lm[:, :2] += rng.normal(0, 0.03, (21, 2))
    # rotate, scale, place in the image
    a = rng.normal(0, 0.25)
    rot = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]])
    scale = rng.uniform(0.12, 0.22)
    centre = rng.uniform(0.3, 0.7, 2) + [0, 0.15]
    lm[:, :2] = lm[:, :2] @ rot.T * scale + centre
    lm[:, 2] = rng.normal(0, 0.02, 21)
    return lm.astype(np.float32)
