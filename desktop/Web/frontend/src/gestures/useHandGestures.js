import { useEffect, useRef, useState } from 'react';
import { FilesetResolver, GestureRecognizer } from '@mediapipe/tasks-vision';

// WASM files are copied from node_modules into public/ by scripts/copy-mediapipe.js
const WASM_PATH = '/mediapipe/wasm';
// Run `npm run get-model` once to download the model for offline use.
const LOCAL_MODEL = '/models/gesture_recognizer.task';
const REMOTE_MODEL =
  'https://storage.googleapis.com/mediapipe-models/gesture_recognizer/gesture_recognizer/float16/1/gesture_recognizer.task';

const PINCH_DISTANCE = 0.06; // thumb tip to index tip, in normalised image units
const MIN_SCORE = 0.55;      // ignore low-confidence gestures

async function pickModelPath() {
  try {
    const res = await fetch(LOCAL_MODEL, { method: 'HEAD' });
    const type = res.headers.get('content-type') || '';
    if (res.ok && !type.includes('text/html')) return LOCAL_MODEL;
  } catch {
    /* fall through to the remote model */
  }
  return REMOTE_MODEL;
}

/**
 * Starts the webcam and MediaPipe Gesture Recognizer.
 *
 * Returns:
 *   videoRef   - attach to a <video> element (it shows the webcam preview)
 *   handRef    - ref updated every frame (no React re-render), read it in your
 *                canvas loop: { gesture, x, y, seenAt } with x/y in 0..1,
 *                already mirrored so moving your hand right moves it right.
 *   status     - 'off' | 'loading' | 'running' | 'error'
 *   error      - error message, if any
 */
export function useHandGestures(enabled, attempt = 0) {
  const videoRef = useRef(null);
  const handRef = useRef({ gesture: null, x: 0.5, y: 0.5, seenAt: 0 });
  const [status, setStatus] = useState('off');
  const [error, setError] = useState('');

  useEffect(() => {
    if (!enabled) return undefined;

    let cancelled = false;
    let recognizer = null;
    let stream = null;
    let rafId = 0;
    let lastVideoTime = -1;

    async function start() {
      try {
        setStatus('loading');
        setError('');

        const vision = await FilesetResolver.forVisionTasks(WASM_PATH);
        if (cancelled) return;
        const modelAssetPath = await pickModelPath();
        if (cancelled) return;
        recognizer = await GestureRecognizer.createFromOptions(vision, {
          baseOptions: { modelAssetPath, delegate: 'GPU' },
          runningMode: 'VIDEO',
          numHands: 1,
        });
        if (cancelled) {
          recognizer.close();
          return;
        }

        stream = await navigator.mediaDevices.getUserMedia({
          video: { width: 640, height: 480, facingMode: 'user' },
          audio: false,
        });
        if (cancelled) {
          // React StrictMode runs effects twice in development: clean up the first run.
          stream.getTracks().forEach((t) => t.stop());
          return;
        }

        const video = videoRef.current;
        video.srcObject = stream;
        await video.play();
        if (cancelled) return;
        setStatus('running');
        loop();
      } catch (err) {
        stream?.getTracks().forEach(track => track.stop());
        if (!cancelled) {
          setStatus('error');
          setError(err?.message || String(err));
        }
      }
    }

    function loop() {
      if (cancelled) return;
      const video = videoRef.current;
      if (video && video.readyState >= 2 && video.currentTime !== lastVideoTime) {
        lastVideoTime = video.currentTime;
        const result = recognizer.recognizeForVideo(video, performance.now());
        handRef.current = readResult(result, handRef.current);
      }
      rafId = requestAnimationFrame(loop);
    }

    start();

    return () => {
      cancelled = true;
      cancelAnimationFrame(rafId);
      recognizer?.close();
      stream?.getTracks().forEach((t) => t.stop());
    };
  }, [enabled, attempt]);

  return { videoRef, handRef, status: enabled ? status : 'off', error };
}

/** Turn MediaPipe's result into { gesture, x, y } for the pet. */
function readResult(result, prev) {
  const landmarks = result.landmarks?.[0];
  if (!landmarks) {
    return { ...prev, gesture: 'None' };
  }

  const thumbTip = landmarks[4];
  const indexTip = landmarks[8];
  const palm = landmarks[9];

  const top = result.gestures?.[0]?.[0];
  let gesture = top && top.score >= MIN_SCORE ? top.categoryName : 'None';

  // MediaPipe has no "pinch" gesture, so check it ourselves.
  const pinchDist = Math.hypot(thumbTip.x - indexTip.x, thumbTip.y - indexTip.y);
  let point = palm;
  if (isMiddleFinger(landmarks)) {
    // MediaPipe has no middle-finger gesture either: middle finger straight,
    // index, ring and little finger curled.
    gesture = 'Middle_Finger';
    point = landmarks[12];
  } else if (pinchDist < PINCH_DISTANCE && gesture !== 'Closed_Fist') {
    gesture = 'Pinch';
    point = { x: (thumbTip.x + indexTip.x) / 2, y: (thumbTip.y + indexTip.y) / 2 };
  } else if (gesture === 'Pointing_Up') {
    point = indexTip;
  }

  // Mirror x so the screen behaves like a mirror, and smooth the movement.
  const x = 1 - point.x;
  const y = point.y;
  const smooth = 0.5;
  return {
    gesture,
    x: prev.x + (x - prev.x) * smooth,
    y: prev.y + (y - prev.y) * smooth,
    seenAt: performance.now(),
  };
}

// --- finger helpers -------------------------------------------------------
// Landmark ids: 0 = wrist; each finger has a PIP joint (middle knuckle) and a tip.
// A finger is straight when its tip is clearly farther from the wrist than its
// PIP joint, and curled when the tip is about as close as (or closer than) the PIP.
// Using distances from the wrist means it works whichever way the hand is turned.
const FINGERS = {
  index: { pip: 6, tip: 8 },
  middle: { pip: 10, tip: 12 },
  ring: { pip: 14, tip: 16 },
  pinky: { pip: 18, tip: 20 },
};

function dist(a, b) {
  return Math.hypot(a.x - b.x, a.y - b.y);
}

function fingerRatio(lm, finger) {
  const { pip, tip } = FINGERS[finger];
  return dist(lm[tip], lm[0]) / dist(lm[pip], lm[0]);
}

export function isMiddleFinger(lm) {
  const straight = (f) => fingerRatio(lm, f) > 1.2;
  const curled = (f) => fingerRatio(lm, f) < 1.05;
  return straight('middle') && curled('index') && curled('ring') && curled('pinky');
}
