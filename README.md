# Pixel Pet

A cat or corgi that lives along the edge of your desktop or plays in a browser meadow. Point to lead it, pinch to carry it, or hold a fist to feed it. Choose a photo to recolour either pet.

[Play online](https://pixel-pet-web.vercel.app/) · [Download the desktop apps](https://github.com/lokeyuheng/pixel-pet-complete/releases/tag/v1.0.0) · [Watch the corgi demo](demo/Pixel-Pet.mp4)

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

Use Node.js 22.12 or newer. Run the following from the repository root.

~~~sh
cd web
npm ci
npm run dev
~~~

Vite serves the frontend. Use the live deployment for the hosted photo API, or use the local meadow below for offline photo processing. For a separate Vercel deployment, set the project root to **web**.

### Local meadow and desktop builds

The Windows release includes the local meadow. For development, build desktop/Web/frontend with npm ci and npm run build. Place the output in desktop/Web/frontend/dist. Run desktop/Web/serve.py using the packaged Python with its dependencies, or a compatible Python 3.12 environment. The server listens on 127.0.0.1 port 5188.

To rebuild the Windows host, copy the three WebView2 DLLs from the Windows release into desktop, then run desktop/source/build.ps1 in Windows PowerShell. For an offline build, copy source/python, source/runtime and source/birefnet.onnx from the extracted Windows distribution to desktop/source. The [packaging script](desktop/package_apps.py) takes the Windows distribution directory, the Mac payload directory and an output directory. It reuses the supplied runtimes and built frontend. The desktop BiRefNet Lite SHA-256 is 5600024376f572a557870a5eb0afb1e5961636bef4e1e22132025467d0f03333.

### Research and tests

From desktop/Web in a Python 3.12 virtual environment, install the dependencies and run the tests.

~~~sh
python -m pip install -r backend/requirements.txt -r vision/requirements.txt -r evaluation/requirements.txt
python -m pytest -q tests
~~~

The [training data](desktop/Web/data/landmarks) and [live logs](desktop/Web/results/interaction) use participant IDs P01 and P02. Training with python -m vision.train replaces the local research model and gesture results. The shipped desktop classifier is in desktop/source/vision/models. Run python evaluation/live_eval.py analyse to replay the recorded sessions. See [research notes](desktop/Web/README.md) for optional AI dependencies and dataset downloads. The Oxford-IIIT Pet images and external comparison model caches are downloaded on demand. For desktop breed evaluation, run benchmark.py then summarize_squeezenet.py from desktop/source after downloading the images.

| Evaluation | Results |
| --- | --- |
| Gesture classifiers | [Subject-wise and random-frame comparisons](desktop/Web/results/gestures/report.md) |
| Live interactions | [Latency, success and false triggers](desktop/Web/results/interaction/summary.md) |
| Segmentation | [Four methods across 200 images](desktop/Web/results/segmentation/summary.md) |
| Breed recognition | [SqueezeNet](desktop/Web/results/breeds/squeezenet/summary.md) and [ViT](desktop/Web/results/breeds/summary.md) |

## Access and attribution

Keep this archive private. It includes participant measurements, authored coursework and prepared sprite sheets. The project code uses the [MIT license](LICENSE). Third-party artwork, models, music, fonts, datasets and runtimes retain their own terms. The cat artwork is by Last tick and the dog artwork is Pixel Pups LITE by After Shift Games. Do not redistribute raw artwork. See the [asset notes](desktop/Web/README.md#models-and-licences) and [demo credits](demo/REVIEW.md).
