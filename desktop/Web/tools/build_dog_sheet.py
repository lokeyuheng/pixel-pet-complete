"""
Packs the Pixel Pups LITE corgi frames into one sprite sheet for the app.

Input:  the corgi folder from the Pixel Pups LITE pack (After Shift Games),
        laid out as corgi/<action>/corgi_<action>_NN.png, 84x84 frames.
Output: frontend/public/sprites/dog_sheet.png  (one row per action, in ACTIONS order)

The pack's licence allows use in projects but NOT redistributing the raw sprite
files, so dog_sheet.png is listed in .gitignore: each person builds it from
their own download.

Run:  python tools/build_dog_sheet.py ~/Downloads/pixel-pups-lite/corgi
"""
import sys
from pathlib import Path

from PIL import Image

CELL = 84
# Row order must match DOG.animations rows in frontend/src/pet/species.js
ACTIONS = ["stand", "walk", "sit_in", "lie_in", "pet", "drink",
           "stretch", "tilt", "roll", "tickle", "hug"]


def main(src_dir: str):
    src = Path(src_dir).expanduser()
    root = Path(__file__).resolve().parent.parent
    out = root / "frontend" / "public" / "sprites" / "dog_sheet.png"

    frames = {}
    for action in ACTIONS:
        files = sorted((src / action).glob(f"*_{action}_*.png"))
        if not files:
            sys.exit(f"No frames found for '{action}' in {src / action}")
        frames[action] = files

    cols = max(len(f) for f in frames.values())
    sheet = Image.new("RGBA", (cols * CELL, len(ACTIONS) * CELL), (0, 0, 0, 0))
    for row, action in enumerate(ACTIONS):
        for col, path in enumerate(frames[action]):
            img = Image.open(path).convert("RGBA")
            if img.size != (CELL, CELL):
                sys.exit(f"{path.name} is {img.size}, expected {CELL}x{CELL}")
            sheet.paste(img, (col * CELL, row * CELL))
        print(f"row {row:2d}  {action:8s} {len(frames[action])} frames")

    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out)
    print(f"Saved {out}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: python tools/build_dog_sheet.py <path to pixel-pups-lite/corgi>")
    main(sys.argv[1])
