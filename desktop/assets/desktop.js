import {paint} from './icons.js';
import {photoControls,drawPortrait} from './photos.js';
import { Pet, WORLD, interactionDistance } from './pet/Pet.js';
import { CAT, DOG } from './pet/species.js';
import { Effects, drawBowl } from './pet/effects.js';
import { Camera } from './camera.js';
const host = window.pixelPet || window.chrome.webview;
const el = id => document.getElementById(id);
for (const icon of document.querySelectorAll('[data-icon]')) {
  icon.className = 'icon '+icon.dataset.icon;
  icon.setAttribute('aria-hidden','true');
  paint(icon,icon.dataset.icon);
}
el('guide').onclick=()=>el('help').showModal();
el('dismiss').onclick=()=>el('help').close();
el('play').onclick=()=>send({kind:'start'});
let photos;
function displayCamera(active) {
  el('welcome').hidden = active;
  el('stop').hidden = !active;
  el('view').hidden = !active;
  photos?.controls();
}
displayCamera(false);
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
  displayCamera(state !== 'error');
  info.textContent = state==='loading' ? 'Starting camera…' : state==='running' ? 'Point to lead your pet' : message;
  if (state==='error' && !el('capture').hidden) photos.fail(message);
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
const reactions = {
  follow:'Following you', held:'Open your hand to release', petting:'Enjoying the attention',
  dance:'Dancing', trick:'Showing off', greet:'Saying hello', eat:'Snack time', goToBowl:'Treat time',
};
const hints = {
  Open_Palm:'Stroke near your pet', Pinch:'Pinch close to pick up',
  Closed_Fist:'Hold for a treat', Pointing_Up:'Move your finger to lead',
  Victory:'Peace sign detected', Thumb_Up:'Thumbs up', Middle_Finger:'Feeling grumpy',
};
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
  if (!camera.active && !document.hidden && !el('photos').open) {
    drawPortrait(el('portrait'),species,sheets[species.name],now);
  }
  if (camera.active) {
    if (map.width !== width || map.height !== height) { map.width=width; map.height=height; }
    const c=map.getContext('2d');
    c.clearRect(0,0,width,height);
    if (world.bowl) drawBowl(c,world.bowl.x,WORLD.ground);
    // The desktop and camera frame can have different aspect ratios.
    // Scale the preview in screen pixels while preserving the taskbar coordinates.
    const scaleX = map.clientWidth / width || 1;
    const scaleY = map.clientHeight / height || 1;
    const size = Math.max(1, Math.min(1.5, scaleX * 1.25));
    const margin = (species.name === 'dog' ? 31 : 22) * size / scaleX;
    const center = Math.max(margin,Math.min(width-margin,pet.x));
    const feet = Math.max((species.bodyH+16)*size/scaleY,pet.y);
    c.save();
    c.translate(center,feet);
    c.scale(size/scaleX,size/scaleY);
    c.translate(-pet.x,-pet.y);
    pet.draw(c,sheets[species.name]);
    c.restore();
    effects.draw(c);
    cursor.hidden = !input.tracked || now-input.seenAt >= 350;
    if (!cursor.hidden) {
      cursor.style.left = (input.x*100)+'%';
      cursor.style.top = (input.y*100)+'%';
      cursor.classList.toggle('active', !!hand);
      cursor.style.setProperty('--held',Math.min(1,fist/.8)+'turn');
    }
    if (prop) {
      c.fillStyle='#69f697';
      c.fillRect(prop.x*width-6,prop.y*height-6,12,12);
      c.strokeStyle='#14261b';
      c.strokeRect(prop.x*width-6,prop.y*height-6,12,12);
    }
    if (camera.running) {
      const fresh = now-input.seenAt < 350;
      const title = reactions[pet.state] || hints[gesture] ||
        (fresh && input.tracked ? 'Point to lead your pet' : 'Show your hand to get started');
      if(info.textContent !== title) info.textContent = title;
      const prediction = fresh && input.tracked
        ? input.raw.replaceAll('_',' ')+' '+Math.round(input.confidence*100)+'%'
        : '—';
      metrics.textContent = 'Random Forest · '+(fresh ? input.fps.toFixed(1) : '—')+' recognition FPS · Raw prediction '+prediction;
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
  photos = photoControls(video,send,(name,image)=>{
    sheets[name]=image;
    choose(name);
  },defaults,camera);
  await photos.restore();
  host.addEventListener('message',({data})=>{
    if(data.op==='recognition') camera.receive(data);
    if(data.op==='customize') photos.open();
    if(data.op==='photo') photos.result(data);
    if(data.op==='photoError') photos.fail(data.message);
    if(data.op==='fullscreen') {
      expand.title = data.enabled ? 'Exit full screen (Esc)' : 'Full screen (F11)';
      expand.setAttribute('aria-label',expand.title);
      expand.setAttribute('aria-pressed',String(data.enabled));
    }
    if(data.op==='tick') tick(data.w,data.h);
    if(data.op==='species') photos.select(data.name);
    if(data.op==='on') camera.start();
    if(data.op==='off') {
      if (data.hide) for (const dialog of document.querySelectorAll('dialog[open]')) dialog.close();
      camera.stop();
      displayCamera(false);
      metrics.textContent='Camera off';
      prevHand=null;
      fist=0;
      stopButton.textContent='Start camera';
      info.textContent='Camera off';
      cursor.hidden=true;
      map.getContext('2d').clearRect(0,0,map.width,map.height);
      send({kind:'camera',state:'off',message:'Camera off'});
    }
  });
  send({kind:'ready'});
}
init().catch(error=>send({kind:'fatal',message:error.message}));




