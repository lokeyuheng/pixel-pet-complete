import {photoControls} from './photos.js';
import { Pet, WORLD, interactionDistance } from './pet/Pet.js';
import { CAT, DOG } from './pet/species.js';
import { Effects, drawBowl } from './pet/effects.js';
import { Camera } from './camera.js';
const host = window.chrome.webview;
const send = data => host.postMessage(JSON.stringify(data));
const map = document.querySelector('#map');
const info = document.querySelector('#status');
const metrics = document.querySelector('#metrics');
const cursor = document.querySelector('#cursor');
const view = document.querySelector('#view');
const video = document.querySelector('#feed');
const expand = document.querySelector('#expand');
expand.onclick = () => send({kind:'fullscreen'});
view.ondblclick = expand.onclick;
document.addEventListener('keydown', event => {
  if (document.querySelector('dialog[open]')) return;
  if (event.key !== 'Escape' && event.key !== 'F11') return;
  event.preventDefault();
  if (!event.repeat) send({kind:event.key === 'Escape' ? 'escape' : 'fullscreen'});
});
function fitPreview() {
  const box = view.parentElement;
  const ratio = video.width ? video.width / video.height : 4/3;
  const width = Math.min(box.clientWidth, box.clientHeight * ratio);
  view.style.width = width+'px';
  view.style.height = width/ratio+'px';
}
new ResizeObserver(fitPreview).observe(view.parentElement);
video.addEventListener('resize',fitPreview);
const tile = document.createElement('canvas');
tile.width = tile.height = 112;
const ctx = tile.getContext('2d');
const effects = new Effects();
const world = {
  bowl: null,
  removeBowl() { this.bowl = null; },
  emit: (type,x,y) => effects.spawn(type,x,y)
};
const camera = new Camera(video, (state,message) => {
  cursor.hidden = true;
  stopButton.textContent=state==='error'?'Start camera':'Turn camera off';
  info.textContent = message;
  metrics.textContent = '';
  if(state==='error') map.getContext('2d').clearRect(0,0,map.width,map.height);
  send({kind:'camera', state, message});
},send);
const sheets = {};
let pet, species, last = 0, prevHand = null, fist = 0;
function choose(name) {
  species = name === 'dog' ? DOG : CAT;
  const oldX = pet?.x;
  pet = new Pet(species);
  if (oldX != null) pet.x = oldX;
  effects.items.length = 0;
  world.bowl = null;
  fist = 0;
}
const stopButton = document.querySelector('#stop');
stopButton.textContent='Start camera';
stopButton.onclick=()=>send({kind:stopButton.textContent==='Start camera'?'start':'stop'});
function tick(width,height) {
  const now = performance.now(), dt = Math.min(.1,(now-last)/1000);
  last = now;
  WORLD.w = width; WORLD.h = height; WORLD.ground = height - 14;
  if (!pet) choose('cat');
  if (pet.state !== 'held' && pet.state !== 'falling') pet.y = WORLD.ground;
  pet.x = Math.max(24,Math.min(width-24,pet.x));
  if (pet.target != null) pet.target = Math.max(24,Math.min(width-24,pet.target));
  const input = camera.sample();
  const gesture = now-input.seenAt < 350 ? input.gesture : 'None';
  const hand = gesture === 'None' ? null : {x:input.x*width,y:input.y*height};
  let speed = 0;
  if (!hand) prevHand = null;
  else if (prevHand?.time !== input.seenAt) {
    if (prevHand) speed = interactionDistance(hand,prevHand)*1000/Math.max(1,input.seenAt-prevHand.time);
    prevHand = {...hand,time:input.seenAt};
  }
  fist = gesture === 'Closed_Fist' ? fist + dt : 0;
  if (fist > .8 && !world.bowl) world.bowl = {x:Math.max(24,Math.min(width-24,hand.x))};
  const prop = now-input.seenAt < 350 ? input.prop : null;
  if (prop && !world.bowl && pet.distanceTo({x:prop.x*width,y:prop.y*height})<40) {
    world.bowl = {x:Math.max(24,Math.min(width-24,prop.x*width))};
  }
  const events = input.events.splice(0);
  pet.update(dt,{gesture,hand,handSpeed:speed,events},world);
  effects.update(dt);
  function draw(c) {
    if (world.bowl) drawBowl(c,world.bowl.x,WORLD.ground);
    pet.draw(c,sheets[species.name]);
    effects.draw(c);
  }
  const x = Math.max(0, Math.min(width-tile.width, Math.round(pet.x-tile.width/2)));
  const y = Math.max(0, Math.min(height-tile.height, Math.round(pet.y-tile.height+18)));
  ctx.setTransform(1,0,0,1,0,0);
  ctx.clearRect(0,0,tile.width,tile.height);
  ctx.translate(-x,-y);
  draw(ctx);
  if (camera.active) {
    if (map.width !== width || map.height !== height) { map.width=width; map.height=height; }
    const c=map.getContext('2d'); c.clearRect(0,0,width,height); draw(c);
    cursor.hidden = !input.tracked || now-input.seenAt >= 350;
    if (!cursor.hidden) {
      cursor.style.left = (input.x*100)+'%';
      cursor.style.top = (input.y*100)+'%';
      cursor.classList.toggle('active', !!hand);
    }
    if (prop) {
      c.fillStyle='#69f697';
      c.fillRect(prop.x*width-6,prop.y*height-6,12,12);
      c.strokeStyle='#14261b';
      c.strokeRect(prop.x*width-6,prop.y*height-6,12,12);
    }
    if (camera.running) {
      const fresh = now-input.seenAt < 350;
      const label = gesture === 'None' ? (fresh && input.tracked ? 'Tracking hand' : 'Show your hand') : gesture.replaceAll('_',' ');
      const title = 'Random Forest · '+label;
      if(info.textContent !== title) info.textContent = title;
      const prediction = fresh && input.tracked
        ? input.raw.replaceAll('_',' ')+' '+Math.round(input.confidence*100)+'%'
        : '—';
      metrics.textContent = (fresh ? input.fps.toFixed(1) : '—')+' recognition FPS · Raw prediction '+prediction;
    }
  }
  send({kind:'frame',x,y,state:pet.state, image:tile.toDataURL().split(',')[1]});
}
async function init() {
  for(const sp of [CAT,DOG]) {
    const img = new Image();
    await new Promise((resolve,reject) => { img.onload=resolve; img.onerror=()=>reject(new Error('Could not load '+sp.url)); img.src=sp.url; });
    sheets[sp.name]=img;
  }
  const defaults = {...sheets};
  const photos = photoControls(video,send,(name,image)=>{
    sheets[name]=image;
    choose(name);
  });
  await photos.restore();
  host.addEventListener('message',({data})=>{
    if(data.op==='recognition') camera.receive(data);
    if(data.op==='customize') photos.open();
    if(data.op==='photo') photos.result(data);
    if(data.op==='photoError') photos.fail(data.message);
    if(data.op==='fullscreen') {
      expand.textContent = data.enabled ? 'Exit full screen (Esc)' : 'Full screen (F11)';
      expand.setAttribute('aria-pressed',String(data.enabled));
    }
    if(data.op==='tick') tick(data.w,data.h);
    if(data.op==='species') { localStorage.removeItem('customPet'); Object.assign(sheets,defaults); choose(data.name); }
    if(data.op==='on') camera.start();
    if(data.op==='off') { camera.stop(); metrics.textContent=''; prevHand=null; fist=0; stopButton.textContent='Start camera'; info.textContent='Camera off'; cursor.hidden=true; map.getContext('2d').clearRect(0,0,map.width,map.height); send({kind:'camera',state:'off',message:'Camera off'}); }
  });
  send({kind:'ready'});
}
init().catch(error=>send({kind:'fatal',message:error.message}));




