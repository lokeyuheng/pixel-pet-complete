# Local meadow and experiments

For the current local app, follow the [project quick start](../../README.md). The original research notes below describe the experimental ViT and FastAPI workflow. The current meadow uses serve.py for photos. The private archive includes the prepared sheets for use in the app. Do not redistribute the artwork separately.

# Pixel Pet

Upload a photo of your cat or dog and it becomes an animated pixel pet, coloured
like your pet's breed, that you play with using hand gestures in front of your webcam.

- **Frontend:** React + Vite, HTML canvas. Hand tracking either in the browser
  (MediaPipe JS) or from the Python gesture system below.
- **Backend (photo pipeline):** Python + FastAPI + OpenCV. A ViT classifier tells cat
  from dog and finds the breed; BiRefNet (or OpenCV GrabCut) cuts the pet out; OpenCV
  cleans the mask and finds the fur colours with k-means; the template sprite sheet
  is recoloured region by region. No GPU needed.
- **Python gesture system (`vision/`):** OpenCV webcam capture + MediaPipe hand
  landmarks + our own Random Forest classifier, a stability filter and cooldowns
  against accidental triggers, a waving rule, and HSV colour detection of a "food"
  prop. Streams to the browser over a WebSocket.
- **Evaluation (`evaluation/`):** segmentation comparison, breed accuracy and a live
  interaction test that produce the tables and charts for the report.

## What's new in v2

| Area | v1 | v2 |
| --- | --- | --- |
| Segmentation | BiRefNet only (if installed) | BiRefNet, or OpenCV GrabCut as fallback; OpenCV mask clean-up |
| Fur colours | Pillow median cut on the centre / mask | OpenCV k-means in CIELAB on the pet mask |
| Gestures | MediaPipe built-in gestures + 2 rules, in JavaScript | Python + OpenCV: Random Forest on normalised landmarks (in-browser mode kept) |
| Accidental triggers | none | stability filter (4 frames, 60% confidence) + 1 s cooldown |
| Waving | not supported | rule on palm movement over time |
| Feeding | fist held 1 s | fist, or a coloured object held over the pet (OpenCV HSV) |
| Evaluation | none | scripts for every metric in the literature review |

## Quick start (macOS)

You need [Node.js](https://nodejs.org) (LTS) and Python 3.11. With Homebrew:

```bash
brew install node python@3.11
```

### 1. Frontend

```bash
cd frontend
npm install          # also copies MediaPipe's WASM files into public/
npm run get-model    # optional: downloads the hand model for offline use
npm run dev
```

Open http://localhost:5173.

### 2. Sprite sheets (one time)

The pet art is free third-party pixel art whose licences allow use in projects
but **not redistributing the raw sprites**, so keep the project archive private.
Download both packs yourself and build the sheets:

**Cat:** [64x64 FREE Pixel Cats animated NPC](https://last-tick.itch.io/animated-pixel-cats-64x64)
by Last tick. Use the black cat sheet that has the animation names written on
the left:

```bash
python3 tools/prepare_cat_sheet.py path/to/black_cat_sheet_with_labels.png
```

**Dog:** Pixel Pups LITE by After Shift Games (corgi folder):

```bash
python3 tools/build_dog_sheet.py ~/Downloads/pixel-pups-lite/corgi
```

Both commands write into `frontend/public/sprites/`.

### 3. Backend (for photo upload)

In a second terminal:

```bash
cd backend
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app:app --reload --port 8000
```

**AI extras (optional, recommended):** breed detection and background removal.
Install them once with `pip install -r requirements-ai.txt`. The first upload
then downloads both models from Hugging Face, so it is slow that one time.
Without them the app still works: it uses the Cat/Dog switch, OpenCV GrabCut for
the cut-out, and the photo's own colours. Check with http://localhost:8000/api/health:
`"breed_ai": true` and `"background_removal": true` mean they're ready.

### 4. Python gesture system (optional, uses your webcam from Python)

Use the same virtual environment, from the project's top folder:

```bash
source backend/.venv/bin/activate
pip install -r vision/requirements.txt -r evaluation/requirements.txt
python -m vision.live --classifier rules   # works straight away
```

Then in the web app choose **Hand tracking: Python + OpenCV**. A debug window shows
the hand skeleton, the raw and filtered gesture, and FPS (press `q` to quit).
For feeding, hold a green object (bottle cap, sticky note) over the pet; other
colours: `--prop blue|yellow|red|pink`.

To use the Random Forest instead of the rules, record and train first (see
"Gesture classifier" below), then run `python -m vision.live`.

## Controls

| Gesture | Pet reaction | Test key (hold) + mouse |
| --- | --- | --- |
| ✋ Open palm, moving over the pet | Petting: hearts | 1 |
| ☝️ Point | Follows your finger | 2 |
| 🤏 Pinch near the pet | Pick it up, let go to drop it | 3 |
| ✊ Fist, held ~1 s | Drops a treat bowl, pet goes to eat | 4 |
| 👍 Thumbs up | Does a trick | 5 |
| ✌️ Peace sign | Dances | 6 |
| 👋 Wave (Python mode) | Turns to you and greets back | press 8 |
| 🟢 Green object over the pet (Python mode) | Feeding | hold 9 |
| 🖕 Middle finger | Turns to you and hisses, with an anger mark 💢 | 7 |

No interaction for 20 seconds and the cat yawns and falls asleep. Any gesture wakes it up.
While idle it wanders, licks its paw and meows. Hold it for more than 4 seconds and it hisses.

MediaPipe has no pinch or middle-finger gesture, so `useHandGestures.js` detects
those itself from the 21 hand landmarks. A finger counts as straight when its
tip is clearly farther from the wrist than its middle knuckle, and curled when
it isn't. This works whichever way the hand is turned.

The test keys work without a webcam: hold a key and move the mouse over the stage.

## Gesture classifier (Random Forest)

1. **Record data**, each person separately (a different `--subject` each):
   ```bash
   python -m vision.collect --subject P01
   python -m vision.collect --subject P02
   ```
   Keys: `0`-`7` choose the gesture, `r` start/stop recording, `q` save and quit.
   Record about 300 frames of every gesture, with both hands, at different distances.
   For `0 none`, move your hand naturally without gesturing (touch your face, type,
   reach): this teaches the model what to ignore.
2. **Train and evaluate**:
   ```bash
   python -m vision.train
   ```
   Saves the model to `vision/models/gesture_rf.joblib` and results to
   `results/gestures/`: accuracy, macro precision / recall / F1, per-class scores and
   confusion matrices for our Random Forest, the v1 rules and MediaPipe's built-in
   model, evaluated **subject-wise** (train on one person, test on the other) and with
   a random frame split.

Features: the 21 landmarks moved so the wrist is the origin, divided by the palm
size, left hands mirrored, plus five finger-straightness ratios and the
thumb-index distance (69 numbers). Hyper-parameters (trees, depth) are chosen on a
validation split of the training data only.

## Evaluation (results for the report)

Run from the project's top folder with the virtual environment active.

| Script | Measures | Output |
| --- | --- | --- |
| `python evaluation/segmentation_eval.py` | IoU, Dice, MAE, time and coat-colour error (ΔE) of GrabCut, U²-Net, IS-Net and BiRefNet, each raw and with OpenCV clean-up, on 200 Oxford-IIIT Pet photos | `results/segmentation/` |
| `python evaluation/breed_eval.py` | cat/dog accuracy, breed top-1 / top-5 accuracy on 400 photos | `results/breeds/` |
| `python evaluation/live_eval.py record --subject <name>` then `... analyse` | event success, wrong / missed, duplicates, latency, filter delay, false triggers per minute, FPS, for each classifier and 4 filter settings | `results/interaction/` |
| `python -m vision.train` | gesture classification metrics (above) | `results/gestures/` |

The first segmentation / breed run downloads the Oxford-IIIT Pet dataset (about
800 MB, CC BY-SA 4.0) and the U²-Net and IS-Net ONNX models.

**Tests:** `python -m pytest tests` (15 tests: OpenCV pipeline, features, filters,
waving, prop detection, the live pipeline and the WebSocket server).

## Project layout

```
pixel-pet/
  frontend/
    public/sprites/cat_sheet.png      64×64-cell cat sprite sheet (built locally, not in git)
    public/sprites/dog_sheet.png      84×84-cell corgi sheet (built locally, not in git)
    src/pet/species.js                cat + dog: sheets, sizes, which rows each animation uses
    src/pet/Pet.js                    pet behaviour (state machine) + drawing
    src/pet/effects.js                hearts, zZz, notes, treat bowl
    src/gestures/useHandGestures.js   webcam + MediaPipe -> gesture + hand position
    src/gestures/usePythonGestures.js receives gestures from the Python system (WebSocket)
    src/gestures/keyboardTestInput.js test without a webcam
    src/components/PetStage.jsx       canvas game loop
  backend/
    app.py                            FastAPI: POST /api/pixelate
    pipeline/classify.py              cat/dog + breed (ViT, optional)
    pipeline/remove_bg.py             cuts the pet out of the photo (BiRefNet or GrabCut)
    pipeline/cv_ops.py                OpenCV: GrabCut, mask clean-up, k-means colours
    pipeline/breeds.py                colour recipe per breed
    pipeline/recolour.py              recolours each body region of the template
    requirements-ai.txt               extra packages for breed detection
  vision/                             Python gesture system
    live.py                           webcam -> pipeline -> WebSocket server (+ debug window)
    pipeline.py                       tracker -> classifier -> filter -> events -> prop
    hand_tracker.py                   MediaPipe hand landmarks (OpenCV frames)
    features.py                       landmark normalisation, features, rule baseline
    classifier.py                     Random Forest / rules / MediaPipe behind one interface
    filters.py                        stability filter, cooldown, wave detector
    prop.py                           HSV colour-prop detector (feeding)
    collect.py, train.py              record data, train + evaluate the Random Forest
  evaluation/                         scripts that produce the report's results
  tests/                              automated tests
  tools/
    prepare_cat_sheet.py              crops labels off the source sheet -> cat_sheet.png
    build_dog_sheet.py                packs the corgi frames -> dog_sheet.png
```

## How the sprites work

Pets are drawn as **whole frames** in a sprite sheet (like a flipbook), not as
separate body parts. Each row of a sheet is one animation, and
`src/pet/species.js` says which rows each pet state uses:

| Pet state | Cat (cat_sheet.png) | Dog (dog_sheet.png) |
| --- | --- | --- |
| Idle | Tail wag (stand) | stand |
| Walk / run | Walk, Run | walk (faster for running) |
| Petting | Tail wag (sit) | pet |
| Picked up | Meow (stand, front), Hiss after 4 s | hug pose |
| Thumbs up | Jump | roll over |
| Peace sign | On hind legs | hug (hops up) |
| Treat | Eat food | drink |
| Nap | Yawn, then Sleep 2 | lie down |
| Middle finger | Hiss + 💢 | stand, shaking + 💢 |
| Idle extras | Lick paw, Meow | head tilt, sit, stretch |

The cat sheet has separate left and right rows (note: its "Walk right" and
"Walk left" labels are swapped). The corgi only faces right, so it is mirrored
when it walks left.

## How breed colouring works

1. **What is it?** `classify.py` runs `google/vit-base-patch16-224` on the
   photo. Its 1000 ImageNet classes include 118 dog breeds and 5 kinds of cat,
   so one model gives both the species and the breed.
2. **Cut the pet out:** `remove_bg.py` runs BiRefNet (`ZhengPeng7/BiRefNet_lite`)
   to get a mask of the pet, so grass, sofas or floors don't leak into its colours.
   The classifier in step 1 still sees the full photo, because it was trained on
   normal photos with backgrounds.
3. **Which colours?** `breeds.py` has a colour recipe for each breed's two
   regions, e.g. husky = grey coat + white chest, Rottweiler = black + tan.
   Breeds that come in many colours (Labrador, poodle, Chihuahua), and breeds
   without a recipe, take their colours from the photo instead.
4. **Recolour:** the templates use very few colours. `recolour.py` groups them
   into body regions. The dog has a **coat** (6 orange shades) and **cream**
   (3 shades for the chest, muzzle and paws); the cat has one coat region.
   Each region is shifted to its new colour while keeping its shading, so
   every frame of every animation changes together.

Limits: the template only has two regions, so markings like a German
Shepherd's black saddle, a pug's black mask or a Dalmatian's spots can't be
shown yet. That needs a template drawn with extra regions.

## Models and licences

| Component | Licence |
| --- | --- |
| This project's code | MIT (see LICENSE) |
| MediaPipe Gesture Recognizer | Apache 2.0 |
| React, Vite, FastAPI | MIT |
| Image classifier: google/vit-base-patch16-224 | Apache 2.0 |
| Background removal: ZhengPeng7/BiRefNet_lite | MIT |
| OpenCV, scikit-learn | Apache 2.0, BSD-3 |
| U²-Net and IS-Net ONNX files (rembg project, evaluation only) | MIT / Apache 2.0 |
| Oxford-IIIT Pet dataset (evaluation only) | CC BY-SA 4.0 |
| Cat sprites: [64x64 FREE Pixel Cats animated NPC](https://last-tick.itch.io/animated-pixel-cats-64x64) by Last tick | Free for personal and commercial use; reselling or redistributing is prohibited, so `cat_sheet.png` is included here for private project use |
| Dog sprites: Pixel Pups LITE by After Shift Games | Free to use; raw sprites may not be redistributed, so `dog_sheet.png` is included here for private project use |

The sprites are recoloured at run time; the recoloured sheets are generated on
your own computer and are not stored in the repo either.
