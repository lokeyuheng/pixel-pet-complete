import { duration, frameList } from './species.js';

// The pet lives in a small pixel "world". The canvas is this size and is
// scaled up with CSS (image-rendering: pixelated) so pixels stay crisp.
export const WORLD = { w: 256, h: 144, ground: 132 };

// Express interaction distances in the original web stage's coordinate system.
export function interactionDistance(a, b) {
  return Math.hypot((a.x-b.x)*256/WORLD.w, (a.y-b.y)*144/WORLD.h);
}

const WALK_SPEED = 40;     // world pixels per second
const RUN_SPEED = 95;
const RUN_DISTANCE = 60;   // farther than this from the target: run instead of walk
const SLEEP_AFTER = 20;    // seconds without interaction before napping
const HISS_AFTER = 4;      // seconds of being held before the cat gets annoyed
const GRUMPY_FOR = 1.5;    // seconds the cat stays angry after the middle finger goes away
const GRAB_RADIUS = 26;    // how close a pinch must be to pick the pet up
const PET_RADIUS = 36;     // how close an open palm must be to count as petting
const EDGE = 24;           // keep the pet this far from the sides

/**
 * Pet = a small state machine.
 *
 * input (from gestures or keyboard test mode):
 *   { gesture: 'Open_Palm' | 'Pointing_Up' | 'Closed_Fist' | 'Thumb_Up' |
 *              'Victory' | 'Pinch' | 'None' | null,
 *     hand: { x, y } | null   // world coords
 *     handSpeed: number }     // world px / second
 *
 * world: { bowl: { x } | null, removeBowl(), emit(type, x, y) }
 */
export class Pet {
  /** @param species CAT or DOG from ./species.js */
  constructor(species) {
    this.sp = species;
    this.x = WORLD.w / 2;   // centre of the cat
    this.y = WORLD.ground;  // where its paws touch
    this.vy = 0;
    this.facing = 1;        // 1 = right, -1 = left
    this.state = 'idle';
    this.anim = 'idle';
    this.animTime = 0;
    this.stateTime = 0;
    this.idleTimer = 0;     // seconds since last interaction
    this.target = null;     // x position to walk to
    this.nextIdleAction = rand(4, 8);
    this.effectTimer = 0;
    this.prevGesture = null;
  }

  setState(state, anim = state) {
    if (this.state !== state) {
      this.state = state;
      this.stateTime = 0;
    }
    this.play(anim);
  }

  play(anim) {
    if (this.anim !== anim) {
      this.anim = anim;
      this.animTime = 0;
    }
  }

  /** Middle of the cat's body, for distance checks. */
  get centre() {
    return { x: this.x, y: this.y - this.sp.bodyH / 2 };
  }

  get head() {
    return { x: this.x + this.facing * (this.sp.headX ?? 10), y: this.y - this.sp.bodyH - 2 };
  }

  distanceTo(p) {
    const c = this.centre;
    return interactionDistance(p,c);
  }

  /** Walk (or run, if far) towards tx. Returns true when arrived. */
  moveTowards(tx, dt) {
    const dx = tx - this.x;
    if (Math.abs(dx) < 2) return true;
    const far = Math.abs(dx) > RUN_DISTANCE;
    this.facing = Math.sign(dx);
    this.x += Math.sign(dx) * Math.min(Math.abs(dx), (far ? RUN_SPEED : WALK_SPEED) * dt);
    this.play(far ? 'run' : 'walk');
    return false;
  }

  /** Is a one-shot state still playing? */
  busy() {
    return ['trick', 'idleAction', 'yawn', 'greet'].includes(this.state)
      && this.stateTime < duration(this.sp, this.anim);
  }

  update(dt, input, world) {
    this.clock = (this.clock ?? 0) + dt;
    this.animTime += dt;
    this.stateTime += dt;
    this.effectTimer -= dt;

    const g = input.gesture;
    const hand = input.hand;
    const active = g && g !== 'None';
    const gestureStarted = active && g !== this.prevGesture;
    this.prevGesture = g;

    if (active) this.idleTimer = 0;
    else this.idleTimer += dt;

    // --- Wake up from a nap when any gesture appears ---
    if ((this.state === 'sleep' || this.state === 'yawn') && active) {
      world.emit('alert', this.head.x, this.head.y - 4);
      this.setState('idle');
    }

    // --- Pinch: pick up / carry ---
    if (g === 'Pinch' && hand && (this.state === 'held' || this.distanceTo(hand) < GRAB_RADIUS)) {
      const wasHeld = this.state === 'held';
      this.state = 'held';
      if (!wasHeld) this.stateTime = 0;
      // after a while the cat gets grumpy about being carried
      this.play(this.stateTime > HISS_AFTER ? 'hiss' : 'held');
      this.x = clamp(hand.x, EDGE, WORLD.w - EDGE);
      this.y = clamp(hand.y + this.sp.bodyH, this.sp.bodyH + 4, WORLD.ground);
      this.vy = 0;
      return;
    }
    if (this.state === 'held') {
      this.setState('falling', 'held'); // let go: fall back down
    }
    if (this.state === 'falling') {
      this.vy += 500 * dt;
      this.y += this.vy * dt;
      if (this.y >= WORLD.ground) {
        this.y = WORLD.ground;
        this.vy = 0;
        world.emit('dust', this.x, this.y);
        this.setState('idle');
      }
      return;
    }

    // --- Middle finger: turn to face the hand and hiss, angry ---
    if (g === 'Middle_Finger') {
      if (this.state !== 'angry') world.emit('alert', this.head.x, this.head.y - 4);
      this.grumpyUntil = this.clock + GRUMPY_FOR;
      if (hand) this.facing = hand.x >= this.x ? 1 : -1;
      this.setState('angry', 'hiss');
      return;
    }
    if (this.state === 'angry') {
      if (this.clock < this.grumpyUntil) return; // stays grumpy for a moment
      this.setState('idle');
    }

    // --- Wave: turn towards the hand and greet back ---
    if (input.events?.includes('Wave') && !['trick', 'greet'].includes(this.state)) {
      if (hand) this.facing = hand.x >= this.x ? 1 : -1;
      this.setState('greet', this.sp.greet);
      world.emit('heart', this.head.x, this.head.y - 4);
      world.emit('note', this.head.x + this.facing * 6, this.head.y - 8);
      return;
    }

    // --- Thumbs up: jump trick ---
    if ((input.events?.includes('Thumb_Up') ?? (g === 'Thumb_Up' && gestureStarted)) && this.state !== 'trick') {
      this.setState('trick', 'jump');
      world.emit('sparkle', this.head.x, this.head.y - 6);
      return;
    }

    // Let one-shot animations (jump, lick, meow, yawn) finish.
    if (this.busy()) return;
    if (this.state === 'yawn') {
      this.setState('sleep');
      this.napLength = rand(12, 30);
    }

    // --- Peace sign: dance on hind legs while it is held up ---
    if (g === 'Victory') {
      this.setState('dance');
      if (this.effectTimer <= 0) {
        world.emit('note', this.x + rand(-10, 10), this.y - this.sp.bodyH - 8);
        this.effectTimer = 0.5;
      }
      return;
    }

    // --- Open palm moving near the pet: petting ---
    // (stays "petting" for a moment after the last stroke so it doesn't flicker)
    if (g === 'Open_Palm' && hand && this.distanceTo(hand) < PET_RADIUS && input.handSpeed > 15) {
      this.pettedAt = this.clock;
    }
    if (g === 'Open_Palm' && this.clock - (this.pettedAt ?? -1) < 0.6) {
      this.setState('petting', 'purr');
      if (this.effectTimer <= 0) {
        world.emit('heart', this.x + rand(-8, 8), this.y - this.sp.bodyH - 6);
        this.effectTimer = 0.35;
      }
      return;
    }

    // --- Pointing: follow the fingertip ---
    if (g === 'Pointing_Up' && hand) {
      this.state = 'follow';
      if (this.moveTowards(clamp(hand.x, EDGE, WORLD.w - EDGE), dt)) {
        this.facing = hand.x >= this.x ? 1 : -1;
        this.play('idle');
      }
      return;
    }

    // --- Treat bowl on the floor: go and eat it ---
    if (world.bowl) {
      const side = this.x < world.bowl.x ? -1 : 1;
      const eatX = world.bowl.x + side * 18;
      if (this.state !== 'eat') {
        this.state = 'goToBowl';
        if (this.moveTowards(eatX, dt)) {
          this.facing = -side;
          this.setState('eat');
        }
        return;
      }
      if (this.stateTime > 4) {
        world.removeBowl();
        world.emit('heart', this.head.x, this.head.y - 4);
        this.setState('trick', 'jump');
      } else if (this.effectTimer <= 0) {
        world.emit('crumb', this.x + this.facing * 16, this.y - 4);
        this.effectTimer = 0.5;
      }
      return;
    }

    // --- Nap when nobody has played for a while (yawn first) ---
    if (this.state === 'sleep' && this.stateTime >= this.napLength) {
      this.idleTimer = 0;
      this.setState('idle');
    }
    if (this.state === 'sleep') {
      if (this.effectTimer <= 0) {
        world.emit('zzz', this.x + 6 * this.facing, this.y - 22);
        this.effectTimer = 1.4;
      }
      return;
    }
    if (this.idleTimer > SLEEP_AFTER) {
      this.setState('yawn');
      return;
    }

    // --- Idle: wander, and sometimes do one of the species' idle extras ---
    if (this.state !== 'idle' && this.state !== 'wander') this.setState('idle');
    if (this.state === 'wander') {
      if (this.moveTowards(this.target, dt)) {
        this.setState('idle');
        this.nextIdleAction = rand(3, 7);
      }
      return;
    }
    this.play('idle');
    this.nextIdleAction -= dt;
    if (this.nextIdleAction <= 0) {
      this.nextIdleAction = rand(4, 8);
      const roll = Math.random();
      if (roll < 0.55) {
        this.target = rand(EDGE + 10, WORLD.w - EDGE - 10);
        this.state = 'wander';
      } else {
        const extras = this.sp.idleExtras;
        const extra = extras[Math.floor(Math.random() * extras.length)];
        this.setState('idleAction', extra.anim);
        if (extra.effect) world.emit(extra.effect, this.x, this.y - this.sp.bodyH - 8);
      }
    }
  }

  draw(ctx, sheet) {
    const { size } = this.sp;
    const a = this.sp.animations[this.anim];
    const cols = frameList(a);
    let i = Math.floor(this.animTime * a.fps);
    i = a.loop ? i % cols.length : Math.min(i, cols.length - 1);
    const col = cols[i];

    // soft shadow on the ground
    const airborne = this.state === 'held' || this.state === 'falling';
    const shadowW = Math.round(size * (airborne ? 0.22 : 0.4));
    ctx.fillStyle = 'rgba(0,0,0,0.18)';
    ctx.fillRect(Math.round(this.x - shadowW / 2), WORLD.ground - 1, shadowW, 2);

    const shake = a.shake ? (Math.floor(this.clock * 20) % 2 ? 1 : -1) : 0;
    const left = Math.round(this.x - size / 2) + shake;
    const top = Math.round(this.y - (a.footY ?? this.sp.footY));

    ctx.save();
    if (a.row !== undefined) {
      // one row for both directions: the art faces right, mirror it for left
      if (this.facing === -1) {
        ctx.translate(left + size, top);
        ctx.scale(-1, 1);
        ctx.drawImage(sheet, col * size, a.row * size, size, size, 0, 0, size, size);
      } else {
        ctx.drawImage(sheet, col * size, a.row * size, size, size, left, top, size, size);
      }
    } else {
      const row = this.facing === -1 ? a.left : a.right;
      ctx.drawImage(sheet, col * size, row * size, size, size, left, top, size, size);
    }
    ctx.restore();

    if (this.anim === 'hiss') {
      const h = this.head;
      drawAngerMark(ctx, h.x + this.facing * 10, h.y - 12, this.clock);
    }
  }
}

// Manga-style anger mark (like the 💢 emoji): four curved strokes around a cross-shaped gap.
const ANGER_MARK = [
  '..#.....#..',
  '..##...##..',
  '...##.##...',
  '#.........#',
  '##.......##',
  '...........',
  '##.......##',
  '#.........#',
  '...##.##...',
  '..##...##..',
  '..#.....#..',
];
const ANGER_PIXELS = ANGER_MARK.flatMap((row, y) =>
  [...row].flatMap((ch, x) => (ch === '#' ? [[x, y]] : [])));
const ANGER_SET = new Set(ANGER_PIXELS.map(([x, y]) => `${x},${y}`));

function drawAngerMark(ctx, cx, cy, clock) {
  const bob = Math.floor(clock * 5) % 2;               // throbs up and down
  const ox = Math.round(cx - ANGER_MARK[0].length / 2);
  const oy = Math.round(cy - ANGER_MARK.length / 2) - bob;
  // thin white edge around each stroke so it shows on any background
  ctx.fillStyle = '#ffffff';
  for (const [x, y] of ANGER_PIXELS) {
    for (const [dx, dy] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
      if (!ANGER_SET.has(`${x + dx},${y + dy}`)) ctx.fillRect(ox + x + dx, oy + y + dy, 1, 1);
    }
  }
  ctx.fillStyle = '#e8283a';
  for (const [x, y] of ANGER_PIXELS) ctx.fillRect(ox + x, oy + y, 1, 1);
}

function clamp(v, lo, hi) {
  return Math.max(lo, Math.min(hi, v));
}

function rand(lo, hi) {
  return lo + Math.random() * (hi - lo);
}
