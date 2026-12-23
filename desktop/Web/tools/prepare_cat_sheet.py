"""
Turns the labelled cat sprite sheet into the clean sheet the app loads.

The source sheet has text labels on the left (x < 300) and 64x64 cells,
14 columns x 66 rows. This script:
  1. crops off the label column,
  2. removes bits of label text and stray pixels that spill into the cells,
  3. saves frontend/public/sprites/cat_sheet.png.

Run:  python tools/prepare_cat_sheet.py path/to/black_cat_with_text.png
"""
import sys
from pathlib import Path

from PIL import Image

LABEL_WIDTH = 300
CELL = 64

# (row, keep_columns) - rows where we clear stray pixels beyond the real frames
ROW_FRAME_COUNTS = {60: 2}          # Hiss (front, left): 2 frames + a stray dot
LABEL_SPILL_ROWS = [29, 35]         # long labels that run into column 0
LABEL_SPILL_X = 8                   # their text reaches about 7 px into the cell


def main(src: str):
    root = Path(__file__).resolve().parent.parent
    out = root / "frontend" / "public" / "sprites" / "cat_sheet.png"

    sheet = Image.open(src).convert("RGBA")
    cats = sheet.crop((LABEL_WIDTH, 0, sheet.width, sheet.height))
    px = cats.load()

    def clear(x0, y0, x1, y1):
        for y in range(y0, y1):
            for x in range(x0, x1):
                px[x, y] = (0, 0, 0, 0)

    for row in LABEL_SPILL_ROWS:
        clear(0, row * CELL, LABEL_SPILL_X, (row + 1) * CELL)
    for row, keep in ROW_FRAME_COUNTS.items():
        clear(keep * CELL, row * CELL, cats.width, (row + 1) * CELL)

    out.parent.mkdir(parents=True, exist_ok=True)
    cats.save(out)
    print(f"Saved {out} ({cats.width}x{cats.height}, "
          f"{cats.width // CELL} columns x {cats.height // CELL} rows)")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: python tools/prepare_cat_sheet.py <labelled_sheet.png>")
    main(sys.argv[1])
