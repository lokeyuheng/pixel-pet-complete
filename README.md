# Pixel Pet

A cat or corgi that lives along the edge of your desktop or plays in a browser meadow. Point to lead it, pinch to carry it, or hold a fist to feed it. Choose a photo to recolour either pet.

[Play online](https://pixel-pet-web.vercel.app/) · [Download the desktop apps](https://github.com/lokeyuheng/pixel-pet-complete/releases/tag/v1.0.0) · [Watch the corgi demo](demo/Pixel-Pet.mp4) · [Reproduce the results](#reproduce-the-results)

## Start playing

| Platform | Getting started |
| --- | --- |
| Windows x64 | Extract the entire Windows ZIP. Run **Desktop Pet.exe** with WebView2 installed. Click the pet to open the controls. **Open Web Pet.cmd** starts the local meadow. |
| Apple Silicon, macOS 14+ | Extract the Mac ZIP in Finder. Keep the payload beside **Install Desktop Pixel Pet.command** and run the installer. It creates the app in ~/Applications. This experimental build has no Apple Developer ID or notarization and has not been verified on native Mac hardware. |
| Browser | Open the live site. Click or tap the meadow, use the play buttons, or enable hand tracking. The browser asks for camera permission. |

Use the two named ZIPs under **Releases** for installation. GitHub's automatic source archives omit packaged runtimes, the Windows executable and the large BiRefNet weights. Each desktop download contains the full local photo pipeline.

## What runs where

| Component | Desktop | Hosted web |
| --- | --- | --- |
| Pet | Windows Forms and WebView2 or Electron on macOS | React, Vite and canvas |
| Gestures | MediaPipe landmarks, trained Random Forest and stability filters | MediaPipe in the browser |
| Photo | Local SqueezeNet, BiRefNet Lite and GrabCut fallback | Vercel Python endpoint with SqueezeNet and GrabCut |
| Privacy | Photos and camera frames are processed locally | Browser tracking stays on device. Selected photos go to the hosted endpoint for processing. |

The hosted app uses GrabCut to fit the deployment memory budget. The two versions can produce different coat colours. The experimental ViT benchmark is separate from the current online photo service.

## Repository guide

- [Hosted web app](web) includes the frontend, photo API, model and Vercel configuration. This is a snapshot of [pixel-pet-web at 770293e](https://github.com/lokeyuheng/pixel-pet-web/tree/770293e5deec77ff27e06c5a0521fe20e5696d3f). Changes here do not redeploy the live site.
- [Windows host and Python workers](desktop/source), [shared desktop interface](desktop/assets) and [Mac host](desktop/mac) power the Cozy desktop apps.
- [Local meadow and research](desktop/Web) contains the offline frontend, local server, experimental FastAPI backend, model training, tests and evaluations.
- [Computer vision report](docs/Computer-Vision.pdf) and [desktop report](docs/Desktop-Report.pdf) are project documents. The Mac checks described in the reports were simulated on Windows. Native macOS behavior remains unverified.
- [Demo project](demo) includes the HyperFrames compositions, music, [credits](demo/REVIEW.md) and final MP4. The hand demonstration is illustrated.
- [Original source](https://github.com/lokeyuheng/pixel-pet-complete/tree/classic-source) preserves the earlier desktop and web design.

## Development

### Hosted app

Use Node.js 22.12 or newer. From the [cloned repository](#reproduce-the-results) root, run the following commands.

~~~sh
cd web
npm ci
npm run dev
~~~

Vite serves the frontend. Use the live deployment for the hosted photo API, or use the local meadow below for offline photo processing. For a separate Vercel deployment, set the project root to **web**.

### Local meadow and desktop builds

The Windows release includes the local meadow. To run it from source, complete [steps 1 and 2](#reproduce-the-results) first. With Node.js 22.12 or newer installed, run these commands from `desktop/Web` in the same terminal.

~~~sh
npm --prefix frontend ci
npm --prefix frontend run build
python serve.py
~~~

Open [the local meadow](http://127.0.0.1:5188) and keep the terminal open. The photo processor uses GrabCut unless you copy `source/birefnet.onnx` from the Windows release into `desktop/source/` before starting the server.

To rebuild the Windows host, copy the three WebView2 DLLs from the Windows release into desktop, then run desktop/source/build.ps1 in Windows PowerShell. For an offline build, copy source/python, source/runtime and source/birefnet.onnx from the extracted Windows distribution to desktop/source. The [packaging script](desktop/package_apps.py) takes the Windows distribution directory, the Mac payload directory and an output directory. It reuses the supplied runtimes and built frontend. The desktop BiRefNet Lite SHA-256 is 5600024376f572a557870a5eb0afb1e5961636bef4e1e22132025467d0f03333.

## Reproduce the results

The tests and recorded gesture experiments run without a webcam, Node.js or a desktop installer. The image experiments need additional downloads.

### Execution evidence

Open the [test and metric checks](docs/execution/checks.png), [gesture training output and graph](docs/execution/training.png), [interaction replay and latency graph](docs/execution/replay.png) and [SqueezeNet run](docs/execution/photo.png). The screenshots show commands from a Windows run and their output. The training and replay screenshots show excerpts. The [full experiment transcript](docs/execution/transcript.txt) includes the remaining rows. The SqueezeNet summary command writes its results to a file and exits silently.

The tests, Random Forest training, two-session replay and 400-photo SqueezeNet benchmark were rerun. For ViT and segmentation, the check recalculates the reported metrics from the archived per-image predictions. The original [breed comparison](desktop/Web/results/breeds/breed_accuracy.png) and [segmentation plot](desktop/Web/results/segmentation/iou_by_method.png) accompany those results. Timing depends on hardware.

To run the [metric check](docs/execution/check_results.py) from a checkout of this branch, run the following from the repository root. It also works against the released inputs if you copy the check script into the same relative location in the release checkout.

~~~sh
cd desktop/Web
python ../../docs/execution/check_results.py
~~~

### 1. Get the source

Install Git and Python 3.12. Sign in to GitHub with an account that has access to this private repository. Use a fresh copy because the scripts overwrite local reports and the research model at `desktop/Web/vision/models/gesture_rf.joblib`.

~~~sh
git clone --branch v1.0.0 https://github.com/lokeyuheng/pixel-pet-complete.git pixel-pet-repro
cd pixel-pet-repro/desktop/Web
~~~

Stay in `desktop/Web` for the remaining steps. Keep this guide open. The `v1.0.0` tag selects the original experiment code and input files, so the README inside that copy is older.

### 2. Create a virtual environment and run the tests

**Windows PowerShell**

~~~powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
~~~

**macOS or Linux**

~~~sh
python3.12 -m venv .venv
source .venv/bin/activate
~~~

**All platforms** — install the dependencies, then check for **15 passing tests**. The WebSocket test needs local port 8799.

~~~sh
python -m pip install -r backend/requirements.txt -r vision/requirements.txt -r evaluation/requirements.txt
python -m pytest -q tests
~~~

### 3. Reproduce gesture recognition and interaction results

~~~sh
python -m vision.train
python evaluation/live_eval.py analyse
~~~

Training uses [4,800 labelled frames](desktop/Web/data/landmarks) from two people and seed 42. The second command replays the two saved sessions across four filter settings. It uses the predictions in the logs, so you can run it independently. Keep new recordings separate to preserve the original sample.

### 4. Reproduce the photo experiments

Install the extra model dependencies. The scripts download the Oxford-IIIT Pet dataset (about 800 MB) and model weights on first use. The BiRefNet evaluation loads model code from `ZhengPeng7/BiRefNet_lite` on Hugging Face.

~~~sh
python -m pip install -r backend/requirements-ai.txt
python -X utf8 evaluation/breed_eval.py --n 400 --seed 1
python -X utf8 ../source/benchmark.py
python -X utf8 ../source/summarize_squeezenet.py
python -X utf8 evaluation/segmentation_eval.py --n 200 --seed 0
~~~

Run the breed commands in order. The ViT script writes `results/breeds/per_image.csv`, which SqueezeNet reads to score the same 400 photos. Only 217 have a matching ImageNet breed label. For segmentation, confirm that GrabCut, U²-Net, IS-Net and BiRefNet all load. A `Skipping` message means the comparison is incomplete.

### 5. Compare your outputs

Open the files below under `desktop/Web/results/`. The links show the saved reference results. Timings vary by computer, and different library or model versions can change scores slightly.

| Experiment | Output file | Reference result |
| --- | --- | --- |
| Random Forest | [gestures/report.md](desktop/Web/results/gestures/report.md) | Macro-F1 of 0.709 with a held-out person and 0.994 with random frames |
| Recorded interactions | [interaction/summary.md](desktop/Web/results/interaction/summary.md) | Random Forest with default filter achieved 77% success and 6.0 false triggers per minute |
| ViT | [breeds/summary.md](desktop/Web/results/breeds/summary.md) | 94.3% species accuracy and 88.9% top-1 breed accuracy |
| SqueezeNet | [breeds/squeezenet/summary.md](desktop/Web/results/breeds/squeezenet/summary.md) | 85.0% species accuracy and 73.3% top-1 breed accuracy |
| Segmentation | [segmentation/summary.md](desktop/Web/results/segmentation/summary.md) | BiRefNet mean intersection over union (IoU) of 0.967 before cleanup and 0.943 after cleanup |

Use the held-out-person score to judge how well the classifier works for a new user. The random split can put nearly identical frames from the same recording in both training and testing.

## Access and attribution

Keep this archive private. It includes participant measurements, authored coursework and prepared sprite sheets. The project code uses the [MIT license](LICENSE). Third-party artwork, models, music, fonts, datasets and runtimes retain their own terms. The cat artwork is by Last tick and the dog artwork is Pixel Pups LITE by After Shift Games. Do not redistribute raw artwork. See the [asset notes](desktop/Web/README.md#models-and-licences) and [demo credits](demo/REVIEW.md).
