// Small pixel-art effects (hearts, zZz, notes...) drawn on top of the pet.
// Each pattern is a tiny bitmap: '#' = main colour, '.' = empty.

const PATTERNS = {
  heart: { color: '#ff5c8a', rows: ['.#.#.', '#####', '#####', '.###.', '..#..'] },
  zzz: { color: '#ffffff', rows: ['###', '..#', '.#.', '#..', '###'] },
  note: { color: '#ffe066', rows: ['..##', '..#.', '..#.', '###.', '##..'] },
  sparkle: { color: '#fff3a3', rows: ['..#..', '..#..', '#####', '..#..', '..#..'] },
  alert: { color: '#ffffff', rows: ['#', '#', '#', '.', '#'] },
  crumb: { color: '#c98b4a', rows: ['#'] },
  dust: { color: '#d8d0c0', rows: ['##'] },
};

export class Effects {
  constructor() {
    this.items = [];
  }

  spawn(type, x, y) {
    if (type === 'dust') {
      for (let i = 0; i < 4; i++) {
        this.items.push({ type, x: x + (i - 1.5) * 6, y, vx: (i - 1.5) * 12, vy: -10, life: 0.4, age: 0 });
      }
      return;
    }
    const rising = type !== 'crumb';
    this.items.push({
      type, x, y,
      vx: type === 'crumb' ? (Math.random() - 0.5) * 30 : (Math.random() - 0.5) * 6,
      vy: rising ? -14 : -30,
      gravity: rising ? 0 : 120,
      life: type === 'zzz' ? 1.6 : 1.0,
      age: 0,
    });
  }

  update(dt) {
    for (const p of this.items) {
      p.age += dt;
      p.vy += (p.gravity || 0) * dt;
      p.x += p.vx * dt;
      p.y += p.vy * dt;
    }
    this.items = this.items.filter((p) => p.age < p.life);
  }

  draw(ctx) {
    for (const p of this.items) {
      const pat = PATTERNS[p.type];
      ctx.globalAlpha = Math.max(0, 1 - p.age / p.life);
      ctx.fillStyle = pat.color;
      const ox = Math.round(p.x - pat.rows[0].length / 2);
      const oy = Math.round(p.y - pat.rows.length);
      pat.rows.forEach((row, ry) => {
        [...row].forEach((ch, rx) => {
          if (ch === '#') ctx.fillRect(ox + rx, oy + ry, 1, 1);
        });
      });
    }
    ctx.globalAlpha = 1;
  }
}

/** Food bowl placed by the "fist = treat" gesture. */
export function drawBowl(ctx, x, ground) {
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
