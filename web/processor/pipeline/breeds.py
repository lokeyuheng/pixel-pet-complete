"""
Colour recipes per breed, for the two dog regions: "coat" and "cream".

Keys are matched against the classifier's label (ImageNet dog classes, e.g.
"golden retriever", "Siberian husky"), case-insensitive, by substring.
"photo" means: take that colour from the uploaded photo instead (for breeds
that come in many colours, like Labradors or poodles).

To add a breed: add a line here. Colours are (red, green, blue).
"""

RECIPES = {
    # orange + cream (the template's own look)
    "pembroke": {"coat": (250, 154, 52), "cream": (253, 233, 201)},
    "cardigan": {"coat": (250, 154, 52), "cream": (253, 233, 201)},
    "basenji": {"coat": (226, 140, 62), "cream": (250, 236, 214)},   # shiba-like
    "dingo": {"coat": (226, 140, 62), "cream": (250, 236, 214)},
    "pomeranian": {"coat": (240, 150, 62), "cream": (252, 208, 150)},
    "chow": {"coat": (206, 112, 52), "cream": (226, 150, 88)},
    # golden / tan
    "golden retriever": {"coat": (222, 168, 88), "cream": (240, 206, 146)},
    "cocker spaniel": {"coat": (196, 134, 72), "cream": (226, 180, 120)},
    "pug": {"coat": (226, 196, 150), "cream": (238, 214, 176)},
    "german shepherd": {"coat": (176, 120, 62), "cream": (214, 170, 112)},
    "shih-tzu": {"coat": (204, 170, 124), "cream": (250, 244, 232)},
    "lhasa": {"coat": (204, 170, 124), "cream": (250, 244, 232)},
    # brown/tan + white
    "beagle": {"coat": (188, 120, 58), "cream": (250, 247, 240)},
    "shetland sheepdog": {"coat": (176, 104, 46), "cream": (250, 246, 236)},
    "collie": {"coat": (176, 104, 46), "cream": (250, 246, 236)},
    # grey + white
    "siberian husky": {"coat": (128, 132, 142), "cream": (246, 246, 246)},
    "malamute": {"coat": (128, 132, 142), "cream": (246, 246, 246)},
    "eskimo dog": {"coat": (128, 132, 142), "cream": (246, 246, 246)},
    "keeshond": {"coat": (120, 120, 116), "cream": (214, 212, 204)},
    # black + white
    "french bulldog": {"coat": (58, 54, 60), "cream": (238, 234, 228)},
    "boston bull": {"coat": (40, 38, 44), "cream": (245, 245, 245)},
    "border collie": {"coat": (38, 36, 40), "cream": (248, 248, 248)},
    "bernese mountain dog": {"coat": (34, 32, 36), "cream": (245, 242, 238)},
    # black + tan
    "rottweiler": {"coat": (36, 32, 32), "cream": (176, 104, 48)},
    "doberman": {"coat": (36, 32, 32), "cream": (176, 104, 48)},
    "yorkshire terrier": {"coat": (78, 82, 96), "cream": (204, 150, 82)},
    "silky terrier": {"coat": (78, 82, 96), "cream": (204, 150, 82)},
    # white
    "samoyed": {"coat": (246, 244, 238), "cream": (255, 255, 252)},
    "maltese": {"coat": (246, 244, 238), "cream": (255, 255, 252)},
    "great pyrenees": {"coat": (246, 244, 238), "cream": (255, 255, 252)},
    "west highland": {"coat": (246, 244, 238), "cream": (255, 255, 252)},
    "dalmatian": {"coat": (250, 250, 250), "cream": (255, 255, 255)},
    # many possible colours: read them from the photo
    "labrador": {"coat": "photo", "cream": "photo"},
    "poodle": {"coat": "photo", "cream": "photo"},
    "chihuahua": {"coat": "photo", "cream": "photo"},
}


def find_recipe(breed_label: str):
    """Return (recipe, matched key) or (None, None)."""
    label = (breed_label or "").lower()
    # longest key first, so "border collie" wins over "collie"
    for key in sorted(RECIPES, key=len, reverse=True):
        if key in label:
            return RECIPES[key], key
    return None, None


def dog_targets(breed_label: str, photo_colours: dict):
    """Colours for the dog's coat and cream regions, plus where they came from."""
    recipe, _ = find_recipe(breed_label)
    if recipe is None:
        return photo_colours, "photo"
    targets = {
        region: photo_colours[region] if colour == "photo" else colour
        for region, colour in recipe.items()
    }
    source = "photo" if all(c == "photo" for c in recipe.values()) else "breed recipe"
    return targets, source
