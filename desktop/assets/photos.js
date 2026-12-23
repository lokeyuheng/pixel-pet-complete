import {CAT,DOG} from './pet/species.js';

export function drawPortrait(canvas, species, image, time) {
  const ctx = canvas.getContext('2d');
  const anim = species.animations.idle;
  const size = species.size;
  const col = Math.floor(time * anim.fps / 1000) % anim.frames;
  ctx.clearRect(0,0,84,84);
  ctx.drawImage(image, col*size, (anim.right ?? anim.row)*size, size,size,
    (84-size)/2,69-species.footY,size,size);
}

async function load(url) {
  const image = new Image();
  image.src = url;
  await image.decode();
  return image;
}

export function photoControls(video,send,apply,defaults,camera) {
  const el = id => document.getElementById(id);
  const dialog = el('photos');
  const options = el('options');
  const library = el('library');
  const status = el('result');
  const capture = el('capture');
  let saved, selected, candidates, busy = false;
  let active = 'cat';
  let startedHere = false;
  let timer;

  function controls() {
    const framing = !capture.hidden;
    const choosing = !!candidates;
    library.hidden = framing || choosing || busy;
    el('intro').hidden = library.hidden;
    el('browse').hidden = library.hidden;
    el('snap').hidden = choosing || busy;
    el('snap').disabled = framing && !video.width;
    el('snap').textContent = framing ? 'Take snapshot' : camera.active ? 'Use camera' : 'Start camera';
    el('apply').hidden = !choosing;
    el('apply').disabled = !selected;
    el('back').hidden = !framing && !choosing;
    el('photo-title').textContent = choosing ? 'Choose a look' : framing ? 'Center your pet' : 'My pets';
  }
  function endCapture() {
    if (!capture.hidden) {
      el('view').prepend(video);
      capture.hidden = true;
    }
    if (startedHere) send({kind:'endCapture'});
    startedHere = false;
  }
  function select(name) {
    const item = name==='saved' ? saved : {name,image:defaults[name]};
    if (!item) return;
    active = name;
    apply(item.name,item.image);
    try {localStorage.setItem('cozyChoice',name)} catch { /* This session only. */ }
    if (dialog.open) dialog.close();
  }
  function tile(item,label,pressed,click) {
    const button = document.createElement('button');
    const canvas = document.createElement('canvas');
    canvas.width = canvas.height = 84;
    const species = item.name === 'cat' ? CAT : DOG;
    button.paint = () => drawPortrait(canvas,species,item.image,performance.now());
    button.paint();
    button.append(canvas,label);
    button.setAttribute('aria-pressed',String(pressed));
    button.onclick = click;
    return button;
  }
  function showLibrary() {
    endCapture();
    candidates = null;
    selected = null;
    options.replaceChildren();
    library.replaceChildren();
    status.textContent = '';
    for (const name of ['cat','dog']) {
      library.append(tile({name,image:defaults[name]}, name==='cat'?'Cat':'Dog', active===name, ()=>select(name)));
    }
    if (saved) library.append(tile(saved,'My pet',active==='saved',()=>select('saved')));
    controls();
  }
  function open() {
    if (!busy && !candidates) showLibrary();
    if (dialog.open) return;
    dialog.showModal();
    if (!matchMedia('(prefers-reduced-motion: reduce)').matches) {
      timer = setInterval(()=>{
        for (const box of [library,options]) {
          if (!box.hidden) for (const button of box.children) button.paint();
        }
      },165);
    }
  }
  function fail(message) {
    busy = false;
    showLibrary();
    status.textContent = message;
  }
  async function submit(source) {
    if (busy) return;
    busy = true;
    controls();
    status.textContent = 'Matching coat colors on this computer…';
    try {
      const bitmap = await createImageBitmap(source);
      endCapture();
      controls();
      const scale = Math.min(1,960/Math.max(bitmap.width,bitmap.height));
      const canvas = document.createElement('canvas');
      canvas.width = Math.round(bitmap.width*scale);
      canvas.height = Math.round(bitmap.height*scale);
      canvas.getContext('2d').drawImage(bitmap,0,0,canvas.width,canvas.height);
      bitmap.close();
      send({kind:'photo',image:canvas.toDataURL('image/jpeg',.94).split(',')[1]});
    } catch { fail('Could not read this picture. Try a JPG or PNG.'); }
  }
  async function result(data) {
    try {
      const [cat,dog] = await Promise.all([load(data.cat),load(data.dog)]);
      candidates = {cat,dog};
      selected = data.species || null;
      status.textContent = data.breed ? 'Best guess · '+data.breed : 'Choose the look you prefer';
      if (saved) status.textContent += ' · Replaces your saved look';
      options.replaceChildren();
      for (const name of ['cat','dog']) {
        const button = tile({name,image:candidates[name]},name==='cat'?'Cat':'Dog',name===selected,()=>{
          selected=name;
          for (const other of options.children) other.setAttribute('aria-pressed',String(other===button));
          controls();
        });
        options.append(button);
      }
      busy = false;
      controls();
      if (dialog.open) (options.querySelector('[aria-pressed=true]') || options.firstChild).focus();
    } catch { fail('The new sprites could not be loaded. Try another photo.'); }
  }
  el('customize').onclick=open;
  el('cancel').onclick=()=>dialog.close();
  dialog.onclose=()=>{
    clearInterval(timer);
    endCapture();
    if (!busy) showLibrary();
  };
  el('back').onclick=showLibrary;
  el('browse').onclick=()=>el('file').click();
  el('file').onchange=event=>{
    const file=event.target.files[0];
    if(file) submit(file);
    event.target.value='';
  };
  el('snap').onclick=()=>{
    if (!capture.hidden) return submit(video);
    capture.hidden=false;
    capture.append(video);
    startedHere = !camera.active;
    if (startedHere) send({kind:'start'});
    status.textContent='';
    controls();
  };
  video.addEventListener('resize',controls);
  el('apply').onclick=()=>{
    try {
      localStorage.setItem('cozyPet',JSON.stringify({name:selected,url:candidates[selected].src}));
      saved={name:selected,image:candidates[selected]};
      select('saved');
    } catch { status.textContent='Unable to save the pet on this device.'; }
  };
  return {open,result,fail,select,controls,async restore(){
    try {
      const data = JSON.parse(localStorage.getItem('cozyPet') || localStorage.getItem('customPet'));
      if (data) saved = {name:data.name,image:await load(data.url)};
      const choice = localStorage.getItem('cozyChoice');
      select(choice==='dog'||choice==='cat' ? choice : saved?'saved':'cat');
    } catch { select('cat'); }
  }};
}
