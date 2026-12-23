DOG_CLASSES = range(151, 269)
CAT_CLASSES = range(281, 286)
MIN_SPECIES_CONFIDENCE = 0.3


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
