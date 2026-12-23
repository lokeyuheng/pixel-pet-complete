"""
Cat or dog, and which breed, using an open-source image classifier.

Model: google/vit-base-patch16-224 (Apache 2.0), a Vision Transformer trained on
ImageNet-1k. ImageNet's 1000 classes include 118 dog breeds (classes 151-268)
and 5 kinds of cat (281-285), so one model answers both questions.

This step is optional. If torch/transformers aren't installed
(pip install -r requirements-ai.txt), classify() returns None and the app uses
the Cat/Dog switch and the photo's colours instead.
"""
from functools import lru_cache

MODEL_NAME = "google/vit-base-patch16-224"
DOG_CLASSES = range(151, 269)
CAT_CLASSES = range(281, 286)
MIN_SPECIES_CONFIDENCE = 0.3  # below this, trust the user's Cat/Dog choice


@lru_cache(maxsize=1)
def _load():
    try:
        import torch  # noqa: F401
        from transformers import AutoImageProcessor, AutoModelForImageClassification
    except ImportError:
        return None
    processor = AutoImageProcessor.from_pretrained(MODEL_NAME)
    model = AutoModelForImageClassification.from_pretrained(MODEL_NAME).eval()
    return processor, model


def available() -> bool:
    return _load() is not None


def classify(photo):
    """Returns {species, breed, label, confidence} or None if the model isn't installed."""
    loaded = _load()
    if loaded is None:
        return None
    import torch

    processor, model = loaded
    with torch.no_grad():
        logits = model(**processor(images=photo, return_tensors="pt")).logits[0]
    probs = logits.softmax(-1)
    return interpret(probs.tolist(), model.config.id2label)


def interpret(probs, id2label):
    """Turn the 1000 ImageNet probabilities into species + breed (kept separate so it can be tested)."""
    dog_p = sum(probs[i] for i in DOG_CLASSES)
    cat_p = sum(probs[i] for i in CAT_CLASSES)
    if max(dog_p, cat_p) < MIN_SPECIES_CONFIDENCE:
        return {"species": None, "breed": "", "label": "", "confidence": max(dog_p, cat_p)}

    species = "dog" if dog_p >= cat_p else "cat"
    classes = DOG_CLASSES if species == "dog" else CAT_CLASSES
    best = max(classes, key=lambda i: probs[i])
    label = id2label[best] if best in id2label else id2label[str(best)]
    return {
        "species": species,
        "breed": pretty(label),
        "label": label,
        "confidence": probs[best],
    }


def pretty(label: str) -> str:
    """'German shepherd, German shepherd dog, alsatian' -> 'German Shepherd'"""
    first = label.split(",")[0].strip()
    return " ".join(w if w.isupper() else w.capitalize() for w in first.split())
