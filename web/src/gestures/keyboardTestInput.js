export const TEST_KEYS = {
  1: 'Open_Palm', 2: 'Pointing_Up', 3: 'Pinch', 4: 'Closed_Fist',
  5: 'Thumb_Up', 6: 'Victory', 7: 'Middle_Finger',
};

export function createKeyboardInput(canvas) {
  const state = { gesture: 'None', x: 0.5, y: 0.5, active: false, events: [], prop: false };
  const held = new Set();
  const controller = new AbortController();
  const options = {signal: controller.signal};
  function updateKeys() {
    const last = [...held].pop();
    state.gesture = TEST_KEYS[last] || 'None';
    state.active = !!last;
  }
  function reset() {
    held.clear();
    state.prop = false;
    updateKeys();
  }
  window.addEventListener('keydown', e => {
    if (e.ctrlKey || e.metaKey || e.altKey || document.querySelector('dialog[open]')) return;
    if (e.key === '8' && !e.repeat) state.events.push('Wave');
    if (e.key === '9') state.prop = true;
    if (TEST_KEYS[e.key]) {
      held.add(e.key);
      updateKeys();
    }
    if (e.target !== canvas) return;
    const arrows = {ArrowLeft:[-1,0], ArrowRight:[1,0], ArrowUp:[0,-1], ArrowDown:[0,1]};
    if (arrows[e.key]) {
      e.preventDefault();
      const [dx,dy] = arrows[e.key];
      state.x = Math.max(0, Math.min(1, state.x + dx / 24));
      state.y = Math.max(0, Math.min(1, state.y + dy / 14));
      if (!state.active) state.destination = state.x;
    }
    if (e.key === 'Enter' && !e.repeat) state.events.push('Wave');
  }, options);
  window.addEventListener('keyup', e => {
    if (e.key === '9') state.prop = false;
    held.delete(e.key);
    updateKeys();
  }, options);
  window.addEventListener('blur', reset, options);
  function move(e) {
    const box = canvas.getBoundingClientRect();
    state.x = Math.min(1, Math.max(0, (e.clientX-box.left)/box.width));
    state.y = Math.min(1, Math.max(0, (e.clientY-box.top)/box.height));
  }
  canvas.addEventListener('pointermove', move, options);
  canvas.addEventListener('pointerdown', e => {
    if (!e.isPrimary || e.button !== 0 || state.active || state.prop) return;
    move(e);
    state.destination = state.x;
  }, options);
  return {state, dispose: () => controller.abort()};
}
