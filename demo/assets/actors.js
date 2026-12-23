// Everything that differs between a cat and a dog sprite sheet.
//
// Animation fields:
//   row            one row used for both directions (the art faces right;
//                  it is mirrored when the pet faces left)
//   left / right   separate rows per direction (no mirroring)
//   frames         number of frames from column 0, or a list of column indices
//   fps, loop      speed; loop = false plays once and holds the last frame
//   footY          (optional) where the paws touch the ground in this row
//   shake          (optional) jitter left/right while playing (angry)
//
// Every species must define these animation names, because Pet.js uses them:
//   idle walk run jump purr dance held eat yawn sleep hiss  + its idleExtras

const CAT = {
  name: 'cat',
  url: '/sprites/cat_sheet.png',       // tools/prepare_cat_sheet.py
  size: 64,
  footY: 47,
  bodyH: 30,
  animations: {
    idle:  { left: 25, right: 26, frames: 5, fps: 6, loop: true },   // Tail wag (stand)
    // the source sheet's "Walk right"/"Walk left" labels are swapped
    walk:  { left: 4, right: 5, frames: 6, fps: 10, loop: true },
    run:   { left: 11, right: 10, frames: 5, fps: 12, loop: true },
    jump:  { left: 63, right: 64, frames: 5, fps: 10, loop: false },
    purr:  { left: 21, right: 22, frames: 5, fps: 6, loop: true },   // Tail wag (sit)
    dance: { row: 65, frames: 4, fps: 6, loop: true },               // On hind legs
    held:  { row: 16, frames: 3, fps: 4, loop: true, footY: 52 },    // Meow (stand, front)
    eat:   { left: 58, right: 59, frames: 10, fps: 8, loop: true },
    yawn:  { row: 43, frames: 7, fps: 6, loop: false },
    sleep: { left: 48, right: 49, frames: 2, fps: 1.2, loop: true, footY: 41 },
    hiss:  { left: 60, right: 61, frames: 2, fps: 4, loop: true },
    lick:  { row: 12, frames: 8, fps: 6, loop: false },              // Lick paw (sit, front)
    meow:  { row: 14, frames: 3, fps: 4, loop: false },              // Meow (sit, front)
    greet: { row: 14, frames: [0, 1, 2, 1, 2, 1], fps: 4, loop: false }, // longer meow, for a wave
  },
  greet: 'greet',  // reaction to a wave
  idleExtras: [
    { anim: 'lick' },
    { anim: 'meow', effect: 'note' },
  ],
};

const DOG = {
  name: 'dog',
  url: '/sprites/dog_sheet.png',       // tools/build_dog_sheet.py
  size: 84,
  footY: 70,
  bodyH: 40,
  headX: 18,     // head is this far in front of the body centre
  // rows follow ACTIONS in tools/build_dog_sheet.py; the corgi faces right
  animations: {
    idle:  { row: 0, frames: 8, fps: 6, loop: true },                 // stand
    walk:  { row: 1, frames: 6, fps: 10, loop: true },                // walk
    run:   { row: 1, frames: 6, fps: 18, loop: true },                // walk, faster
    jump:  { row: 8, frames: 9, fps: 10, loop: false },               // roll over
    purr:  { row: 4, frames: 8, fps: 8, loop: true },                 // pet
    dance: { row: 10, frames: [1, 2, 3, 4, 5, 4, 3, 2], fps: 8, loop: true }, // hug (hops up)
    held:  { row: 10, frames: [3, 4], fps: 3, loop: true },           // hug pose, paws up
    eat:   { row: 5, frames: 9, fps: 8, loop: true },                 // drink
    yawn:  { row: 3, frames: 7, fps: 6, loop: false },                // lie down
    sleep: { row: 3, frames: [6], fps: 1, loop: true },               // lying
    hiss:  { row: 0, frames: [0], fps: 1, loop: true, shake: true },  // growl: stand + shake
    tilt:  { row: 7, frames: 7, fps: 6, loop: false },                // head tilt
    sit:   { row: 2, frames: 7, fps: 6, loop: false },                // sit down
    stretch: { row: 6, frames: 7, fps: 6, loop: false },
  },
  greet: 'tilt',   // reaction to a wave
  idleExtras: [
    { anim: 'tilt' },
    { anim: 'sit' },
    { anim: 'stretch' },
  ],
};

const SPECIES = { cat: CAT, dog: DOG };

/** Column indices to play for an animation. */
function frameList(a) {
  return Array.isArray(a.frames) ? a.frames : [...Array(a.frames).keys()];
}

/** How long a one-shot animation takes, in seconds. */
function duration(species, name) {
  const a = species.animations[name];
  return frameList(a).length / a.fps;
}

function drawBowl(ctx, x, ground) {
  const left = Math.round(x - 6);
  ctx.fillStyle = '#2b1d1d';
  ctx.fillRect(left, ground - 5, 12, 5);
  ctx.fillStyle = '#5aa9e6';
  ctx.fillRect(left + 1, ground - 4, 10, 3);
  ctx.fillStyle = '#c98b4a';               // kibble
  ctx.fillRect(left + 2, ground - 6, 8, 2);
  ctx.fillStyle = '#e0a868';
  ctx.fillRect(left + 3, ground - 7, 2, 1);
  ctx.fillRect(left + 7, ground - 7, 2, 1);
}

