"""
Pixel Pet backend.

POST /api/pixelate  (form: photo, species = "cat" | "dog")  ->  PNG sprite sheet
Response headers say what was found:
  X-Pet-Species     cat | dog
  X-Pet-Breed       e.g. "Golden Retriever" ("" if unknown)
  X-Pet-Colours     "breed recipe" or "photo"
  X-Pet-Background  how the pet was cut out: "BiRefNet" or "GrabCut"

Pipeline:
  1. (optional AI) classify cat/dog + breed on the full photo -> pipeline/classify.py
  2. cut the pet out: BiRefNet (optional AI) or OpenCV GrabCut, then OpenCV
     mask clean-up                                              -> pipeline/remove_bg.py, cv_ops.py
  3. pick colours: the breed's recipe, or the pet's own colours found by
     OpenCV k-means                                             -> pipeline/breeds.py, recolour.py
  4. recolour every frame of the species' template, region by region -> pipeline/recolour.py

Run:  uvicorn app:app --reload --port 8000
"""
import io
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from PIL import Image

from pipeline import classify as ai
from pipeline import remove_bg
from pipeline.breeds import dog_targets
from pipeline.recolour import TEMPLATE_REGIONS, photo_targets, recolour_regions

SPRITES = Path(__file__).resolve().parent.parent / "frontend" / "public" / "sprites"
TEMPLATES = {"cat": SPRITES / "cat_sheet.png", "dog": SPRITES / "dog_sheet.png"}

app = FastAPI(title="Pixel Pet API")
app.add_middleware(
    CORSMiddleware,
    # any localhost port: npm run dev (5173) and npm run preview (4173)
    allow_origin_regex=r"http://(localhost|127\.0\.0\.1)(:\d+)?",
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-Pet-Species", "X-Pet-Breed", "X-Pet-Colours", "X-Pet-Background"],
)


@app.get("/api/health")
def health():
    birefnet = remove_bg.available()
    return {
        "ok": True,
        "breed_ai": ai.available(),
        "background_removal": birefnet,
        "segmentation": "BiRefNet" if birefnet else "GrabCut",
    }


@app.post("/api/pixelate")
async def pixelate(photo: UploadFile = File(...), species: str = Form("cat")):
    data = await photo.read()
    try:
        img = Image.open(io.BytesIO(data)).convert("RGB")
    except Exception as exc:
        raise HTTPException(status_code=400, detail="Could not read that image.") from exc

    # 1. what is it? (the classifier was trained on normal photos, so use the full photo)
    found = ai.classify(img) or {}
    species = found.get("species") or (species if species in TEMPLATES else "cat")
    breed = found.get("breed", "") if found.get("species") == species else ""

    # 2. cut the pet out, so the background doesn't leak into its colours
    mask, seg_method = remove_bg.pet_mask(img)

    # 3. which colours?
    colours = photo_targets(img, mask)
    if species == "dog":
        targets, source = dog_targets(found.get("label", ""), colours)
    else:
        targets, source = {"coat": colours["coat"]}, "photo"

    # 4. recolour the template
    template_path = TEMPLATES[species]
    if not template_path.exists():
        raise HTTPException(
            status_code=500,
            detail=f"Missing {template_path.name}. See the README for how to build it.",
        )
    sheet = recolour_regions(
        Image.open(template_path).convert("RGBA"), TEMPLATE_REGIONS[species], targets
    )

    buf = io.BytesIO()
    sheet.save(buf, format="PNG")
    return Response(
        content=buf.getvalue(),
        media_type="image/png",
        headers={
            "X-Pet-Species": species,
            "X-Pet-Breed": breed,
            "X-Pet-Colours": source,
            "X-Pet-Background": seg_method,
        },
    )
