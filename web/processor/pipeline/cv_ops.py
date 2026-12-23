"""
OpenCV image operations used by the photo pipeline.

  grabcut_mask()   classic segmentation (Rother et al., 2004) - no AI needed;
                   used when BiRefNet isn't installed, and as a baseline in
                   evaluation/segmentation_eval.py
  clean_mask()     post-processing for any soft mask: threshold, morphological
                   opening/closing, keep the largest connected region, fill holes
  kmeans_colours() the pet's main colours by k-means clustering in CIELAB space

All functions take/return NumPy arrays (OpenCV's format). Images are RGB
uint8 (H, W, 3); masks are uint8 (H, W) with 0 = background, 255 = pet.
"""
import cv2
import numpy as np

# --- segmentation -----------------------------------------------------------

def grabcut_mask(rgb: np.ndarray, margin: float = 0.05, iterations: int = 5) -> np.ndarray:
    """GrabCut initialised with a rectangle covering the photo minus a small margin.

    Assumes the pet roughly fills the photo, which is true for most pet photos.
    """
    h, w = rgb.shape[:2]
    # GrabCut is slow on large images, so work at <= 400 px and scale back up
    scale = min(1.0, 400 / max(h, w))
    small = cv2.resize(rgb, (round(w * scale), round(h * scale)), interpolation=cv2.INTER_AREA)
    sh, sw = small.shape[:2]
    rect = (int(sw * margin), int(sh * margin), int(sw * (1 - 2 * margin)), int(sh * (1 - 2 * margin)))

    mask = np.zeros((sh, sw), np.uint8)
    bgd, fgd = np.zeros((1, 65), np.float64), np.zeros((1, 65), np.float64)
    bgr = cv2.cvtColor(small, cv2.COLOR_RGB2BGR)
    cv2.grabCut(bgr, mask, rect, bgd, fgd, iterations, cv2.GC_INIT_WITH_RECT)
    fg = np.where((mask == cv2.GC_FGD) | (mask == cv2.GC_PR_FGD), 255, 0).astype(np.uint8)
    return cv2.resize(fg, (w, h), interpolation=cv2.INTER_NEAREST)


def clean_mask(prob: np.ndarray, threshold: float = 0.5, min_area: float = 0.002) -> np.ndarray:
    """Turn a soft mask (0..1 float, or 0..255 uint8) into a clean binary pet mask.

    1. threshold                         -> binary mask
    2. morphological opening (5x5 ellipse) -> removes small specks of background
    3. morphological closing (9x9 ellipse) -> fills small gaps inside the fur
    4. keep the largest connected region  -> drops stray blobs (other objects)
    5. fill interior holes (flood fill)   -> e.g. a shadow under the chin
    """
    p = prob.astype(np.float32)
    if p.max() > 1.0:
        p = p / 255.0
    binary = (p >= threshold).astype(np.uint8) * 255

    h, w = binary.shape
    k_open = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    k_close = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))
    binary = cv2.morphologyEx(binary, cv2.MORPH_OPEN, k_open)
    binary = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, k_close)

    n, labels, stats, _ = cv2.connectedComponentsWithStats(binary, connectivity=8)
    if n <= 1:
        return binary  # nothing found
    areas = stats[1:, cv2.CC_STAT_AREA]
    largest = 1 + int(np.argmax(areas))
    if areas.max() < min_area * h * w:
        return np.zeros_like(binary)
    binary = np.where(labels == largest, 255, 0).astype(np.uint8)

    # fill holes: flood-fill the background from the border, everything not reached is pet
    flood = binary.copy()
    ff_mask = np.zeros((h + 2, w + 2), np.uint8)
    cv2.floodFill(flood, ff_mask, (0, 0), 255)
    holes = cv2.bitwise_not(flood)
    return cv2.bitwise_or(binary, holes)


def centre_mask(shape, keep: float = 0.6) -> np.ndarray:
    """Fallback 'mask': the middle part of the photo (what v1 used)."""
    h, w = shape[:2]
    m = np.zeros((h, w), np.uint8)
    y0, x0 = int(h * (1 - keep) / 2), int(w * (1 - keep) / 2)
    m[y0:h - y0, x0:w - x0] = 255
    return m


# --- colours ----------------------------------------------------------------

def kmeans_colours(rgb: np.ndarray, mask: np.ndarray, k: int = 5, max_pixels: int = 20000, seed: int = 0):
    """The pet's main colours, most common first: list of ((r, g, b), share).

    Clustering is done in CIELAB, where distances match how different colours
    look to people, so shades of the same fur group together better than in RGB.
    """
    pixels = rgb[mask > 127]
    if len(pixels) < k:
        pixels = rgb.reshape(-1, 3)
    if len(pixels) > max_pixels:  # sample for speed
        idx = np.random.default_rng(seed).choice(len(pixels), max_pixels, replace=False)
        pixels = pixels[idx]

    lab = cv2.cvtColor(pixels.reshape(-1, 1, 3).astype(np.uint8), cv2.COLOR_RGB2LAB)
    data = lab.reshape(-1, 3).astype(np.float32)
    k = min(k, len(np.unique(data, axis=0)))
    criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 0.5)
    cv2.setRNGSeed(seed)
    _, labels, centres = cv2.kmeans(data, k, None, criteria, 3, cv2.KMEANS_PP_CENTERS)

    counts = np.bincount(labels.ravel(), minlength=k)
    order = np.argsort(-counts)
    centres_rgb = cv2.cvtColor(
        np.clip(centres, 0, 255).astype(np.uint8).reshape(-1, 1, 3), cv2.COLOR_LAB2RGB
    ).reshape(-1, 3)
    total = counts.sum()
    return [(tuple(int(c) for c in centres_rgb[i]), counts[i] / total) for i in order]


def mean_lab(rgb: np.ndarray, mask: np.ndarray) -> np.ndarray:
    """Average CIELAB colour of the masked pixels (used to measure colour error)."""
    pixels = rgb[mask > 127]
    if len(pixels) == 0:
        pixels = rgb.reshape(-1, 3)
    lab = cv2.cvtColor(pixels.reshape(-1, 1, 3).astype(np.uint8), cv2.COLOR_RGB2LAB).reshape(-1, 3)
    lab = lab.astype(np.float32)
    # OpenCV 8-bit Lab: L*255/100, a+128, b+128 -> convert to standard units
    lab[:, 0] *= 100 / 255
    lab[:, 1:] -= 128
    return lab.mean(axis=0)


def delta_e(lab1, lab2) -> float:
    """CIE76 colour difference. About 2.3 = just noticeable; above 10 = clearly different."""
    return float(np.linalg.norm(np.asarray(lab1) - np.asarray(lab2)))
