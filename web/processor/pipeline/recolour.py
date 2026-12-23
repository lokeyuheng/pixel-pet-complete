"""
Recolour a template sprite sheet, one body region at a time.

Each template has a few "regions" (e.g. the dog's orange coat and its cream
chest/muzzle/paws). A region is the set of palette colours used to draw it,
plus the region's main ("base") colour. To recolour a region we move every one
of its colours by the same amount we move the base colour, so the template's
shading and outlines are kept.
"""
import colorsys

import numpy as np
from PIL import Image

from .cv_ops import centre_mask, kmeans_colours

MIN_PET_PIXELS = 0.02  # a mask covering less of the photo than this isn't trusted

# --- the templates --------------------------------------------------------
# Colours were read from the sprite sheets (tools/build_dog_sheet.py,
# tools/prepare_cat_sheet.py). If you swap in different art, list its colours here.

CAT_REGIONS = {
    "coat": {
        "base": (80, 67, 71),
        "members": [(49, 43, 48), (80, 67, 71), (114, 99, 97), (154, 135, 126)],
    },
}

DOG_REGIONS = {
    "coat": {  # body, back, tail, top of the head
        "base": (250, 154, 52),
        "members": [(250, 154, 52), (238, 155, 70), (205, 140, 89),
                    (188, 108, 57), (163, 85, 43), (128, 56, 25)],
    },
    "cream": {  # chest, muzzle, belly, inner ears, paws
        "base": (253, 233, 201),
        "members": [(253, 233, 201), (254, 228, 185), (234, 177, 126)],
    },
}

TEMPLATE_REGIONS = {"cat": CAT_REGIONS, "dog": DOG_REGIONS}

MIN_L, MAX_L = 0.06, 0.97  # keep shading visible on very dark or very light pets


def to_hls(rgb):
    return colorsys.rgb_to_hls(*(c / 255 for c in rgb))


def from_hls(h, l, s):
    l = min(1.0, max(0.0, l))
    s = min(1.0, max(0.0, s))
    return tuple(round(c * 255) for c in colorsys.hls_to_rgb(h % 1.0, l, s))


def region_mapping(region, target):
    """Old colour -> new colour for every member of one region."""
    hb, lb, sb = to_hls(region["base"])
    ht, lt, st = to_hls(target)

    offsets = [to_hls(m)[1] - lb for m in region["members"]]
    # squeeze the shading range if it would run past black or white
    k = 1.0
    lo, hi = min(offsets), max(offsets)
    if lo < 0 and lt + lo < MIN_L:
        k = min(k, max(0.0, lt - MIN_L) / -lo)
    if hi > 0 and lt + hi > MAX_L:
        k = min(k, max(0.0, MAX_L - lt) / hi)

    mapping = {}
    for member, off in zip(region["members"], offsets):
        hm, _, sm = to_hls(member)
        sat_ratio = sm / sb if sb > 0.01 else 1.0
        mapping[member] = from_hls(ht + (hm - hb), lt + off * k, st * sat_ratio)
    return mapping


def recolour_regions(template: Image.Image, regions: dict, targets: dict) -> Image.Image:
    """targets: {region name: (r, g, b)}; regions without a target stay as they are.

    Vectorised with NumPy: each RGB colour is packed into one integer, so the
    whole sprite sheet is recoloured with a single lookup instead of a
    per-pixel Python loop.
    """
    mapping = {}
    for name, target in targets.items():
        mapping.update(region_mapping(regions[name], target))
    if not mapping:
        return template.copy()

    arr = np.array(template.convert("RGBA"))
    rgb = arr[..., :3].astype(np.uint32)
    packed = (rgb[..., 0] << 16) | (rgb[..., 1] << 8) | rgb[..., 2]

    src = np.array([(r << 16) | (g << 8) | b for r, g, b in mapping], dtype=np.uint32)
    dst = np.array(list(mapping.values()), dtype=np.uint8)
    order = np.argsort(src)
    src, dst = src[order], dst[order]

    pos = np.clip(np.searchsorted(src, packed), 0, len(src) - 1)
    hit = (src[pos] == packed) & (arr[..., 3] > 0)
    arr[..., :3][hit] = dst[pos[hit]]
    return Image.fromarray(arr, "RGBA")


# --- colours from the photo -------------------------------------------------

def photo_targets(photo: Image.Image, mask: np.ndarray | None = None):
    """Coat = the largest colour cluster of the pet; cream = a clearly lighter cluster.

    Colours come from OpenCV k-means in CIELAB (cv_ops.kmeans_colours), using
    only the pixels inside the pet mask. Without a usable mask, the middle 60%
    of the photo is used instead.
    """
    rgb = np.asarray(photo.convert("RGB"))
    if mask is None or (mask > 127).mean() < MIN_PET_PIXELS:
        mask = centre_mask(rgb.shape)
    clusters = kmeans_colours(rgb, mask, k=5)
    colours = [c for c, share in clusters if share >= 0.04] or [clusters[0][0]]

    coat = colours[0]
    h, l, s = to_hls(coat)
    if s > 0.15:
        coat = from_hls(h, l, s + 0.1)  # a bit more saturated looks cuter; greys stay grey
    lighter = [c for c in colours[1:] if to_hls(c)[1] - l > 0.15]
    cream = max(lighter, key=lambda c: to_hls(c)[1]) if lighter else from_hls(h, min(0.92, l + 0.18), s)
    return {"coat": coat, "cream": cream}
