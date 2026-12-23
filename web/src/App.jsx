import {useEffect, useRef, useState} from 'react';
import PetStage from './components/PetStage';
import {useHandGestures} from './gestures/useHandGestures';
import {usePythonGestures} from './gestures/usePythonGestures';
import {SPECIES} from './pet/species';
import {paint} from './icons';
import './App.css';

const PHOTO_API = import.meta.env.VITE_API_URL || (import.meta.env.DEV ? 'http://localhost:8000' : '');
const PYTHON_TRACKING_AVAILABLE = import.meta.env.DEV || Boolean(import.meta.env.VITE_GESTURE_WS);
const moves = [
  ['Move an open palm over your pet', 'Pet', 'Open_Palm'],
  ['Point and move your finger', 'Follow', 'Pointing_Up'],
  ['Pinch near your pet, then release', 'Carry', 'Pinch'],
  ['Hold a fist for a second', 'Treat', 'Closed_Fist'],
  ['Give a thumbs up', 'Trick', 'Thumb_Up'],
  ['Show a peace sign', 'Dance', 'Victory'],
  ['Show your middle finger', 'Get grumpy', 'Middle_Finger'],
  ['Wave sideways', 'Say hi', 'Wave'],
  ['Hold a green object over your pet', 'Feed', 'Prop'],
];
const feedback = {
  Wave:'Saying hello', Pointing_Up:'Following you', Pinch:'Pinch close to pick up',
  Open_Palm:'Stroke gently over your pet', Closed_Fist:'Hold for a treat',
  Thumb_Up:'Showing off', Middle_Finger:'Feeling grumpy', Victory:'Dancing',
  Treat:'Snack time', Sleep:'Napping · say hi to wake up', Prop:'Move the treat over your pet',
};
const actions = [
  ['Wave','heart','Say hi'], ['Treat','treat','Treat'], ['Thumb_Up','star','Trick'], ['Victory','music','Dance'],
];
function Icon({name}) {
  const ref = useRef(null);
  useEffect(() => paint(ref.current, name), [name]);
  return <canvas className={'icon '+name} aria-hidden="true" ref={ref} />;
}

function Portrait({pet}) {
  const ref = useRef(null);
  useEffect(() => {
    const image = new Image();
    const species = SPECIES[pet.name];
    const canvas = ref.current;
    const ctx = canvas.getContext('2d');
    const size = species.size;
    const row = species.animations.idle.right ?? species.animations.idle.row;
    let timer;
    image.onload = () => {
      let frame = 0;
      function draw() {
        ctx.clearRect(0,0,84,84);
        ctx.drawImage(image, frame * size, row * size, size,size, (84-size)/2, 69-species.footY, size,size);
        frame = (frame+1) % species.animations.idle.frames;
      }
      draw();
      if (!matchMedia('(prefers-reduced-motion: reduce)').matches) timer = setInterval(draw,170);
    };
    image.src = pet.url || species.url;
    return () => {image.onload = null; clearInterval(timer)};
  }, [pet.name, pet.url]);
  return <canvas width="84" height="84" aria-hidden="true" ref={ref}/>;
}

function savedPet() {
  try {
    const pet = JSON.parse(localStorage.getItem('meadowPet'));
    if (SPECIES[pet?.name] && pet.url?.startsWith('data:image/png;base64,')) return pet;
  } catch { /* Storage can be unavailable in private browsing. */ }
  return null;
}
function dataURL(blob) {
  return new Promise((resolve,reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(reader.result);
    reader.onerror = reject;
    reader.readAsDataURL(blob);
  });
}

export default function App() {
  const [custom,setCustom] = useState(savedPet);
  const [pet,setPet] = useState(() => {
    try {
      const name = localStorage.getItem('meadowChoice');
      if (name === 'cat' || name === 'dog') return {name};
    } catch { /* Use the default pet. */ }
    return custom || {name:'cat'};
  });
  const [gesture,setGesture] = useState('None');
  const [source,setSource] = useState('browser');
  const [camera,setCamera] = useState(false);
  const [attempt,setAttempt] = useState(0);
  const [preview,setPreview] = useState(true);
  const [panel,setPanel] = useState('');
  const [busy,setBusy] = useState(false);
  const [notice,setNotice] = useState('');
  const [draft,setDraft] = useState(null);
  const [expanded,setExpanded] = useState(false);
  const action = useRef(null);
  const dialog = useRef(null);
  const file = useRef(null);
  const request = useRef(null);
  const browser = useHandGestures(camera && source === 'browser', attempt);
  const python = usePythonGestures(camera && source === 'python');
  const local = source === 'browser';
  const tracking = local ? browser : python;
  const running = tracking.status === 'running';
  const cameraFailed = camera && tracking.status === 'error';
  const hint = running ? 'Point and move your finger to lead' : 'Tap anywhere in the meadow to lead your pet';
  const message = feedback[gesture] || hint;

  useEffect(() => {
    function keydown(event) {
      if (event.key === 'Escape' && !dialog.current.open) setExpanded(false);
    }
    window.addEventListener('keydown',keydown);
    return () => {
      window.removeEventListener('keydown',keydown);
      request.current?.abort();
    };
  }, []);

  function open(name) {
    setPanel(name);
    dialog.current.showModal();
  }
  function cancelUpload() {
    request.current?.abort();
    request.current = null;
    setBusy(false);
    setNotice('');
    setDraft(null);
  }
  function choose(next) {
    cancelUpload();
    setPet(next);
    let warning = '';
    if (next.url) setCustom(next);
    try {
      if (next.url) localStorage.setItem('meadowPet', JSON.stringify(next));
      localStorage.setItem('meadowChoice', next.url ? 'custom' : next.name);
    } catch { warning = 'Your choice will last for this visit only.'; }
    if (warning) setNotice(warning);
    else dialog.current.close();
  }
  async function upload(event) {
    const photo = event.target.files[0];
    if (!photo) return;
    event.target.value = '';
    cancelUpload();
    const controller = new AbortController();
    request.current = controller;
    setBusy(true);
    try {
      const form = new FormData();
      const bitmap = await createImageBitmap(photo);
      const scale = Math.min(1, 1600 / Math.max(bitmap.width,bitmap.height));
      const canvas = document.createElement('canvas');
      canvas.width = Math.max(1, Math.round(bitmap.width * scale));
      canvas.height = Math.max(1, Math.round(bitmap.height * scale));
      canvas.getContext('2d').drawImage(bitmap,0,0,canvas.width,canvas.height);
      bitmap.close();
      const resized = await new Promise(resolve => canvas.toBlob(resolve,'image/jpeg',0.92));
      if (!resized || controller.signal.aborted) return;
      form.append('photo',resized,'pet.jpg');
      form.append('species',pet.name);
      const response = await fetch(PHOTO_API+'/api/pixelate',{method:'POST', body:form, signal:controller.signal});
      if (!response.ok) {
        if (!controller.signal.aborted) setNotice(response.status === 400
          ? 'That image could not be read. Try a clear JPG or PNG.'
          : 'The photo could not be processed. Try a smaller picture.');
        return;
      }
      if (response.headers.get('Content-Type')?.includes('application/json')) {
        const {cat,dog,species,breed} = await response.json();
        const name = SPECIES[species] ? species : pet.name;
        if (!controller.signal.aborted) setDraft({name,breed,choices:{cat,dog},url:name==='cat'?cat:dog});
        return;
      }
      const name = response.headers.get('X-Pet-Species') || pet.name;
      const url = await dataURL(await response.blob());
      const image = new Image();
      image.src = url;
      await image.decode();
      if (!controller.signal.aborted) setDraft({name,url,breed:response.headers.get('X-Pet-Breed')});
    } catch {
      if (!controller.signal.aborted) setNotice('Try a clear JPG or PNG, or try again in a moment.');
    } finally {
      if (request.current === controller) setBusy(false);
    }
  }
  const cameraLabel = cameraFailed ? 'Retry camera' : camera ? (local ? 'Stop camera' : 'Disconnect') : (local ? 'Start camera' : 'Connect Python');
  return <main className={expanded ? 'expanded' : ''}>
    <header>
      <h1 aria-label="Pixel Pet"><Icon name="paw"/><Icon name="logo"/></h1>
      <nav aria-label="Pet controls">
        <button onClick={()=>open('My pets')}><Icon name="photo"/>My pets</button>
        <button onClick={()=>open('Gestures')}><Icon name="book"/>Gestures</button>
        <button aria-label="Settings" title="Settings" onClick={()=>open('Settings')}><Icon name="settings"/></button>
      </nav>
    </header>
    <div className="meadow">
      <PetStage handRef={tracking.handRef} species={SPECIES[pet.name]} spriteUrl={pet.url}
        actionRef={action} onGestureChange={setGesture}/>
      <video hidden={!local || !preview || !running} ref={browser.videoRef} playsInline muted/>
      <button className="expand" aria-label={expanded?'Exit expanded view':'Expand meadow'}
        title={expanded?'Exit expanded view':'Expand meadow'} onClick={()=>setExpanded(!expanded)}><Icon name="expand"/></button>
    </div>
    <div className="bar">
      <div className="actions">{actions.map(([name,icon,label])=>
        <button key={name} aria-pressed={gesture===name} onClick={()=>action.current?.(name)}>
          <Icon name={icon}/>{label}
        </button>)}</div>
      <button className="primary" onClick={()=>{
        if (cameraFailed) setAttempt(value=>value+1);
        else setCamera(!camera);
      }}><Icon name="camera"/>{cameraLabel}</button>
    </div>
    <div className="hint" role="status">
      <Icon name="pointer"/>
      {cameraFailed ? 'Check your camera permissions and try again.' :
        camera && !running ? (local?'Starting hand tracking…':'Waiting for the Python server. See Settings for setup.') : message}
    </div>
    <dialog ref={dialog} aria-labelledby="heading" onClose={()=>{cancelUpload(); setPanel('')}}>
      <div className="heading"><h2 id="heading">{panel}</h2>
        <button aria-label="Close" onClick={()=>dialog.current.close()}><Icon name="close"/></button></div>
      {panel==='My pets' && <>
        {!draft && <div className="pets">
          {[{name:'cat'},{name:'dog'},...(custom?[custom]:[])].map(item=>
            <button key={item.url?'custom':item.name} aria-pressed={pet.name===item.name && pet.url===item.url}
              onClick={()=>choose(item)}>
              <Portrait pet={item}/>{item.url?'My pet':item.name==='cat'?'Cat':'Dog'}
            </button>)}
        </div>}
        <input type="file" ref={file} hidden accept="image/*" onChange={upload}/>
        {draft ? <div className="draft">
          {draft.choices ? <div className="pets">
            {Object.entries(draft.choices).map(([name,url])=>
              <button key={name} aria-pressed={draft.name===name} onClick={()=>setDraft({...draft,name,url})}>
                <Portrait pet={{name,url}}/>{name==='cat'?'Cat':'Dog'}
              </button>)}
          </div> : <Portrait pet={draft}/>} 
          <p>{draft.breed ? 'Best guess · '+draft.breed : 'Coat colors matched'}{custom && ' · Replaces your saved look'}</p>
          <button className="primary" onClick={()=>choose({name:draft.name,url:draft.url})}>Use this pet</button>
          <button onClick={cancelUpload}>Cancel</button>
        </div> : <>
          <p>Choose a cat or dog photo to send for coat matching. Only the selected sprite is saved in your browser.</p>
          <button className="primary" disabled={busy} onClick={()=>file.current.click()}><Icon name="photo"/>Choose photo</button>
          {busy && <button onClick={cancelUpload}>Cancel</button>}
        </>}
        <p role="status">{busy?'Matching coat colors. The first photo may take a minute…':notice}</p>
      </>}
      {panel==='Gestures' && <>
        <p>Hold a number key and move your pointer over the meadow. Press 8 once to say hi. Arrow keys work when the meadow has focus.</p>
        {moves.map(([move,result,id],index)=><div className="move" key={id}>
          <kbd>{index+1}</kbd><span>{move}{index>=7 && <small>Python camera or keyboard</small>}</span><strong>{result}</strong>
        </div>)}
      </>}
      {panel==='Settings' && <>
        <label>Hand tracking
          <select value={source} onChange={event=>{setCamera(false); setSource(event.target.value)}}>
            <option value="browser">In browser</option>{PYTHON_TRACKING_AVAILABLE && <option value="python">Python + OpenCV</option>}
          </select>
        </label>
        {local ? <label>Show camera preview<input type="checkbox" checked={preview} onChange={()=>setPreview(!preview)}/></label>
          : <p>Run <code>python -m vision.live</code> on your computer, then choose Connect Python. Stop the Python process to release its camera.</p>}
        <details><summary>Tracking details</summary>
          <p>{local?'MediaPipe':python.stats?.classifier || 'Python'} · {tracking.status}</p>
          {!local && running && python.stats && <p>{python.stats.fps} fps · {python.stats.ms} ms</p>}
          {cameraFailed && <p>{browser.error}</p>}
          {notice && <p>{notice}</p>}
        </details>
      </>}
    </dialog>
  </main>;
}
