import { useEffect, useRef } from 'react';
import { Pet, WORLD } from '../pet/Pet';
import { Effects, drawBowl } from '../pet/effects';
import { createKeyboardInput } from '../gestures/keyboardTestInput';

const TREAT_HOLD = 0.8;   // seconds a fist must be held to drop a treat
const PROP_REACH = 40;    // food prop this close to the pet (world px) = feeding
const HAND_TIMEOUT = 300; // ms without a hand before we treat it as gone

const CURSOR_COLOURS = {
  Open_Palm: '#ff5c8a',
  Pointing_Up: '#ffffff',
  Pinch: '#ffe066',
  Closed_Fist: '#c98b4a',
  Thumb_Up: '#7ee081',
  Victory: '#b18cff',
  Middle_Finger: '#ff3b3b',
};

/**
 * The game loop lives here, outside React state: React only renders the
 * <canvas> once, then requestAnimationFrame updates and draws ~60 times a second.
 */
export default function PetStage({ handRef, species, spriteUrl, actionRef, onGestureChange }) {
  const canvasRef = useRef(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    const ctx = canvas.getContext('2d');
    ctx.imageSmoothingEnabled = false;

    const sheet = new Image();
    sheet.src = spriteUrl || species.url;

    const pet = new Pet(species);
    const effects = new Effects();
    const keyboard = createKeyboardInput(canvas);
    const world = {
      bowl: null,
      removeBowl() { this.bowl = null; },
      emit: (type, x, y) => effects.spawn(type, x, y),
    };

    let last = performance.now();
    let fistTime = 0;
    let prevHand = null;
    let lastReported = null;
    let rafId = 0;
    let action = null;
    let target = null;
    let waveUntil = 0;

    function play(name) {
      action = null;
      target = null;
      pet.idleTimer = 0;
      if (['sleep','yawn','idleAction','greet','trick','angry'].includes(pet.state)) pet.setState('idle');
      if (name === 'Wave') {
        keyboard.state.events.push('Wave');
      } else if (name === 'Treat') {
        const x = pet.x > WORLD.w / 2 ? pet.x - 52 : pet.x + 52;
        world.bowl = {x};
        effects.spawn('sparkle', x, WORLD.ground - 8);
      } else {
        action = {name, until: performance.now() + (name === 'Victory' ? 2400 : 350)};
      }
    }
    actionRef.current = play;

    function readInput(dt) {
      let gesture = 'None';
      let hand = null;
      let events = [];
      let prop = null;

      const cam = handRef?.current;
      // one-shot events (wave) and the food prop, from Python mode or test keys
      if (cam?.events?.length) events = cam.events.splice(0);
      if (keyboard.state.events.length) events = events.concat(keyboard.state.events.splice(0));
      if (keyboard.state.prop) {
        prop = { x: keyboard.state.x * WORLD.w, y: keyboard.state.y * WORLD.h };
      } else if (cam?.prop && performance.now() - cam.seenAt < HAND_TIMEOUT) {
        prop = { x: cam.prop.x * WORLD.w, y: cam.prop.y * WORLD.h };
      }

      if (keyboard.state.active) {
        gesture = keyboard.state.gesture;
        hand = { x: keyboard.state.x * WORLD.w, y: keyboard.state.y * WORLD.h };
      } else if (cam && cam.gesture && performance.now() - cam.seenAt < HAND_TIMEOUT) {
        gesture = cam.gesture;
        hand = { x: cam.x * WORLD.w, y: cam.y * WORLD.h };
      }

      if (keyboard.state.destination != null) {
        target = Math.max(24, Math.min(WORLD.w - 24, keyboard.state.destination * WORLD.w));
        keyboard.state.destination = null;
        action = null;
      }
      if (gesture !== 'None' || events.length || prop) {
        target = null;
        action = null;
      }
      if (action && performance.now() < action.until) {
        gesture = action.name;
        hand = pet.centre;
      } else if (target != null) {
        if (Math.abs(pet.x - target) < 2) target = null;
        else {
          gesture = 'Pointing_Up';
          hand = {x:target, y:WORLD.ground - 3};
        }
      }
      const handSpeed = hand && prevHand
        ? Math.hypot(hand.x - prevHand.x, hand.y - prevHand.y) / Math.max(dt, 1e-3)
        : 0;
      prevHand = hand;
      return { gesture, hand, handSpeed, events, prop };
    }

    function frame(now) {
      const dt = Math.min((now - last) / 1000, 0.05);
      last = now;

      const input = readInput(dt);

      // Fist held still for a moment drops a treat bowl.
      if (input.gesture === 'Closed_Fist' && input.hand) {
        fistTime += dt;
        if (fistTime > TREAT_HOLD && !world.bowl) {
          world.bowl = { x: Math.max(12, Math.min(WORLD.w - 12, input.hand.x)) };
          effects.spawn('sparkle', world.bowl.x, WORLD.ground - 8);
        }
      } else {
        fistTime = 0;
      }

      // Coloured food prop held over the pet = feeding (screen overlap stands in
      // for touch, since a 2D webcam can't measure depth).
      if (input.prop && !world.bowl) {
        const c = pet.centre;
        if (Math.hypot(input.prop.x - c.x, input.prop.y - c.y) < PROP_REACH) {
          world.bowl = { x: Math.max(12, Math.min(WORLD.w - 12, input.prop.x)) };
          effects.spawn('sparkle', world.bowl.x, WORLD.ground - 8);
        }
      }

      pet.update(dt, input, world);
      effects.update(dt);

      if (input.events.includes('Wave')) waveUntil = now + 1300;
      const reaction = {greet:'Wave', trick:'Thumb_Up', dance:'Victory', goToBowl:'Treat', eat:'Treat', sleep:'Sleep'};
      const report = input.prop ? 'Prop' : reaction[pet.state] ||
        (now < waveUntil ? 'Wave' : input.gesture);
      if (report !== lastReported) {
        lastReported = report;
        onGestureChange?.(report);
      }

      draw(ctx, input);
      rafId = requestAnimationFrame(frame);
    }

    function draw(c, input) {
      c.clearRect(0, 0, WORLD.w, WORLD.h);
      if (world.bowl) drawBowl(c, world.bowl.x, WORLD.ground);
      if (sheet.complete && sheet.naturalWidth) pet.draw(c, sheet);
      effects.draw(c);
      if (input.prop) drawProp(c, input.prop.x, input.prop.y);

      // hand cursor
      if (input.hand && input.gesture !== 'None' && !(action && performance.now() < action.until)) {
        c.fillStyle = CURSOR_COLOURS[input.gesture] || '#ffffff';
        const x = Math.round(input.hand.x);
        const y = Math.round(input.hand.y);
        c.fillRect(x - 2, y, 2, 1);
        c.fillRect(x + 1, y, 2, 1);
        c.fillRect(x, y - 2, 1, 2);
        c.fillRect(x, y + 1, 1, 2);
      }
    }

    rafId = requestAnimationFrame(frame);
    return () => {
      cancelAnimationFrame(rafId);
      keyboard.dispose();
      actionRef.current = null;
    };
  }, [handRef, species, spriteUrl, actionRef, onGestureChange]);

  return (
    <canvas
      ref={canvasRef}
      className="stage"
      width={WORLD.w}
      height={WORLD.h}
      tabIndex={0}
      aria-label="Pet meadow. Tap to lead your pet, use arrow keys to move or press Enter to greet."
    />
  );
}

/** The food prop as the pet sees it: a little green treat. */
function drawProp(c, x, y) {
  const px = Math.round(x) - 3;
  const py = Math.round(y) - 3;
  c.fillStyle = '#1f5d2a';
  c.fillRect(px - 1, py, 8, 6);
  c.fillRect(px, py - 1, 6, 8);
  c.fillStyle = '#5fd36b';
  c.fillRect(px, py, 6, 6);
  c.fillStyle = '#b8f5bf';
  c.fillRect(px + 1, py + 1, 2, 2);
}
