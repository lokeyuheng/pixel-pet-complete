"""Shared helpers for the evaluation scripts: dataset access and model downloads."""
import sys
import tarfile
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))   # pipeline.*
sys.path.insert(0, str(ROOT))               # vision.*

DATA = ROOT / "data"
RESULTS = ROOT / "results"
OXFORD_DIR = DATA / "oxford-iiit-pet"
OXFORD_URLS = [
    "https://www.robots.ox.ac.uk/~vgg/data/pets/data/images.tar.gz",
    "https://www.robots.ox.ac.uk/~vgg/data/pets/data/annotations.tar.gz",
]


def download(url: str, dest: Path):
    if dest.exists():
        return dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    print(f"Downloading {url}")
    tmp = dest.with_suffix(dest.suffix + ".part")
    urllib.request.urlretrieve(url, tmp)
    tmp.rename(dest)
    return dest


def ensure_oxford_pets():
    """Oxford-IIIT Pet (Parkhi et al., 2012): 7,349 photos of 37 cat and dog breeds,
    each with a trimap mask (1 = pet, 2 = background, 3 = unclear border).
    Licence: CC BY-SA 4.0. About 800 MB."""
    if not (OXFORD_DIR / "annotations" / "list.txt").exists():
        for url in OXFORD_URLS:
            archive = download(url, OXFORD_DIR / Path(url).name)
            print(f"Extracting {archive.name}")
            with tarfile.open(archive) as tar:
                tar.extractall(OXFORD_DIR, filter="data")
    return OXFORD_DIR


def oxford_list():
    """[(image name, species 'cat'/'dog', breed name)] from annotations/list.txt."""
    rows = []
    for line in (OXFORD_DIR / "annotations" / "list.txt").read_text().splitlines():
        if line.startswith("#") or not line.strip():
            continue
        name, _cls, species, _breed_id = line.split()
        breed = name.rsplit("_", 1)[0]
        rows.append((name, "cat" if species == "1" else "dog", breed))
    return rows


def sample(rows, n, seed=0):
    """Same number of cats and dogs, fixed random seed (repeatable)."""
    import random

    rng = random.Random(seed)
    cats = [r for r in rows if r[1] == "cat"]
    dogs = [r for r in rows if r[1] == "dog"]
    rng.shuffle(cats)
    rng.shuffle(dogs)
    return cats[: n // 2] + dogs[: n - n // 2]
