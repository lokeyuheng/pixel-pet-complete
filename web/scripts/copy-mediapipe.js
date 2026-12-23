// Copies MediaPipe's WASM files from node_modules into public/ so the app works
// offline and always matches the installed library version.
// Runs automatically after `npm install` (see "postinstall" in package.json).
import { cpSync, existsSync, mkdirSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = join(dirname(fileURLToPath(import.meta.url)), '..');
const from = join(root, 'node_modules', '@mediapipe', 'tasks-vision', 'wasm');
const to = join(root, 'public', 'mediapipe', 'wasm');

if (!existsSync(from)) {
  console.warn('MediaPipe not installed yet, skipping WASM copy.');
  process.exit(0);
}
mkdirSync(to, { recursive: true });
cpSync(from, to, { recursive: true });
console.log('Copied MediaPipe WASM to public/mediapipe/wasm');
