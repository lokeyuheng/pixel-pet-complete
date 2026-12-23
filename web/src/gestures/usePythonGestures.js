import { useEffect, useRef, useState } from 'react';

// The Python gesture server (python -m vision.live) streams results here.
const WS_URL = import.meta.env.VITE_GESTURE_WS || 'ws://localhost:8765';

/**
 * Receives gestures from the Python + OpenCV pipeline over a WebSocket.
 *
 * Fills handRef in the same format as useHandGestures (browser mode), so the
 * pet code doesn't care which one is running:
 *   { gesture, x, y, seenAt, events: ['Wave', ...], prop: {x, y} | null }
 * Python already mirrors the image, so x needs no flipping here.
 */
export function usePythonGestures(enabled) {
  const handRef = useRef({ gesture: null, x: 0.5, y: 0.5, seenAt: 0, events: [], prop: null });
  const [status, setStatus] = useState('off');
  const [stats, setStats] = useState(null); // { fps, ms, classifier }

  useEffect(() => {
    if (!enabled) return undefined;
    let ws = null;
    let retry = 0;
    let closed = false;
    let lastStats = 0;

    function connect() {
      setStatus('connecting');
      ws = new WebSocket(WS_URL);
      ws.onopen = () => setStatus('running');
      ws.onmessage = (e) => {
        const m = JSON.parse(e.data);
        const prev = handRef.current;
        handRef.current = {
          gesture: m.x == null ? 'None' : m.gesture,
          x: m.x ?? prev.x,
          y: m.y ?? prev.y,
          seenAt: performance.now(),
          // keep events until the game loop takes them (it empties the list)
          events: [...prev.events, ...(m.events || [])],
          prop: m.prop,
        };
        const now = performance.now();
        if (now - lastStats > 500) { // update the on-screen numbers twice a second
          lastStats = now;
          setStats({ fps: m.fps, ms: m.ms, classifier: m.classifier });
        }
      };
      ws.onclose = () => {
        if (closed) return;
        setStatus('waiting for Python server');
        retry = setTimeout(connect, 1000); // keep trying until vision.live is started
      };
      ws.onerror = () => ws.close();
    }

    connect();
    return () => {
      closed = true;
      clearTimeout(retry);
      ws?.close();
    };
  }, [enabled]);

  return { handRef, status: enabled ? status : 'off', stats };
}
