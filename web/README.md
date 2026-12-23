# Pixel Pet

A pixel-art cat or corgi you can lead around a meadow. Click or tap the meadow, use the play buttons, or turn on browser hand tracking. Open Gestures for keyboard shortcuts.

## Run locally

Use Node.js 22.12 or newer.

```sh
npm ci
npm run dev
```

## Deploy

Import this repository into Vercel and select the Vite preset. Use `npm run build` and output directory `dist`. The meadow and browser gestures run entirely in the browser.

Vercel serves /api/pixelate with the bundled Python handler. The hosted app uses SqueezeNet for breed recognition and OpenCV GrabCut for the coat mask. Uploaded photos are processed in memory. The optional Python gesture mode requires a separate WebSocket service configured via VITE_GESTURE_WS.
