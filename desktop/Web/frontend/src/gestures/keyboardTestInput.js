// Test the pet without a webcam: move the mouse over the stage and hold a key.
// Handy while developing, and a backup if the webcam fails during a demo.

export const TEST_KEYS = {
  1: 'Open_Palm',   // petting (move the mouse over the pet)
  2: 'Pointing_Up', // pet follows the mouse
  3: 'Pinch',       // pick the pet up and carry it
  4: 'Closed_Fist', // hold ~1 s to drop a treat
  5: 'Thumb_Up',    // trick
  6: 'Victory',     // dance
  7: 'Middle_Finger', // cat hisses at you
};

// Extra test keys for the Python-mode features
export const WAVE_KEY = '8';  // press: a wave event
export const PROP_KEY = '9';  // hold: the coloured food prop at the mouse

export function createKeyboardInput(canvas) {
  const state = { gesture: 'None', x: 0.5, y: 0.5, active: false, events: [], prop: false };
  const held = new Set();

  const onKeyDown = (e) => {
    if (e.key === WAVE_KEY && !e.repeat) state.events.push('Wave');
    if (e.key === PROP_KEY) state.prop = true;
    if (TEST_KEYS[e.key]) {
      held.add(e.key);
      state.gesture = TEST_KEYS[e.key];
      state.active = true;
    }
  };
  const onKeyUp = (e) => {
    if (e.key === PROP_KEY) state.prop = false;
    held.delete(e.key);
    const last = [...held].pop();
    state.gesture = last ? TEST_KEYS[last] : 'None';
    state.active = held.size > 0;
  };
  const onMove = (e) => {
    const r = canvas.getBoundingClientRect();
    state.x = (e.clientX - r.left) / r.width;
    state.y = (e.clientY - r.top) / r.height;
  };

  window.addEventListener('keydown', onKeyDown);
  window.addEventListener('keyup', onKeyUp);
  canvas.addEventListener('mousemove', onMove);

  return {
    state,
    dispose() {
      window.removeEventListener('keydown', onKeyDown);
      window.removeEventListener('keyup', onKeyUp);
      canvas.removeEventListener('mousemove', onMove);
    },
  };
}
