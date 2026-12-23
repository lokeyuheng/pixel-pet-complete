import {Pet} from './pet/Pet.js';
import {CAT,DOG} from './pet/species.js';

export function photoControls(video,send,apply) {
  const el = id => document.getElementById(id);
  const dialog = el('photos');
  const options = el('options');
  const status = el('result');

  let selected, candidates, busy = false;
  function controls() {
    el('snap').disabled = busy || !video.width;
    el('snap').title = video.width ? 'Use the current frame' : 'Turn the camera on first';
    el('browse').disabled = busy;
  }
  function open() {
    controls();
    if (!dialog.open) dialog.showModal();
    if (!busy && !candidates) status.textContent = video.width ? 'Take a snapshot of the live camera or choose a saved photo.' : 'For a snapshot, turn on the camera first.';
  }
  function fail(message) {
    busy = false;
    controls();
    status.textContent = message;
  }
  async function submit(source) {
    if (busy) return;
    busy = true;
    controls();
    candidates = null;
    options.replaceChildren();
    el('apply').hidden = true;
    status.textContent = 'Matching the coat and estimating the breed…';
    try {
      const bitmap = await createImageBitmap(source);
      const scale = Math.min(1,960/Math.max(bitmap.width,bitmap.height));
      const canvas = document.createElement('canvas');
      canvas.width = Math.round(bitmap.width*scale);
      canvas.height = Math.round(bitmap.height*scale);
      canvas.getContext('2d').drawImage(bitmap,0,0,canvas.width,canvas.height);
      bitmap.close();
      send({kind:'photo',image:canvas.toDataURL('image/jpeg',.94).split(',')[1]});
    } catch { fail('Could not read this picture. Try a JPG or PNG.'); }
  }
  function load(url) {
    return new Promise((resolve,reject)=>{
      const image = new Image();
      image.onload = ()=>resolve(image);
      image.onerror = reject;
      image.src = url;
    });
  }
  async function result(data) {
    try {
      const images = await Promise.all([load(data.cat),load(data.dog)]);
      candidates = {cat:images[0],dog:images[1]};
      selected = data.species || null;
      status.textContent = data.breed ? 'Best guess — '+data.breed+'. Choose the look you prefer.' : 'Breed uncertain. Choose a cat or dog.';
      if (data.segmentation) status.textContent += ' Background removal: ' + data.segmentation + '.';
      for (const sp of [CAT,DOG]) {
        const button = document.createElement('button');
        const canvas = document.createElement('canvas');
        canvas.width = canvas.height = 100;
        const pet = new Pet(sp);
        pet.x=50; pet.y=80;
        pet.draw(canvas.getContext('2d'),candidates[sp.name]);
        button.append(canvas,sp===CAT?'Cat':'Dog');
        button.setAttribute('aria-pressed',String(selected===sp.name));
        button.onclick = ()=>{
          selected=sp.name;
          for(const other of options.children) other.setAttribute('aria-pressed',String(other===button));
          el('apply').disabled=false;
        };
        options.append(button);
      }
      el('apply').hidden=false;
      el('apply').disabled=!selected;
      busy=false;
      controls();
    } catch { fail('The new sprites could not be loaded. Try another photo.'); }
  }
  el('customize').onclick=open;
  el('cancel').onclick=()=>dialog.close();
  el('browse').onclick=()=>el('file').click();
  el('file').onchange=event=>{
    const file=event.target.files[0];
    if(file) submit(file);
    event.target.value='';
  };
  el('snap').onclick=()=>submit(video);
  video.addEventListener('resize',controls);
  el('apply').onclick=()=>{
    try {
      localStorage.setItem('customPet',JSON.stringify({name:selected,url:candidates[selected].src}));
      apply(selected,candidates[selected]);
      dialog.close();
    } catch { fail('Unable to save the pet on this device.'); }
  };
  return {open,result,fail,async restore(){
    try {
      const saved=JSON.parse(localStorage.getItem('customPet'));
      if(saved) apply(saved.name,await load(saved.url));
    } catch { localStorage.removeItem('customPet'); }
  }};
}

