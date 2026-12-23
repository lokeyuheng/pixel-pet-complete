import { useCallback, useState } from 'react';
import PetStage from './components/PetStage';
import { useHandGestures } from './gestures/useHandGestures';
import { usePythonGestures } from './gestures/usePythonGestures';
import { PROP_KEY, TEST_KEYS, WAVE_KEY } from './gestures/keyboardTestInput';
import { SPECIES } from './pet/species';
import './App.css';

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

const GESTURE_HELP = [
  { gesture: 'Open_Palm', icon: '✋', label: 'Open palm, moving', action: 'Pet it (hearts)' },
  { gesture: 'Pointing_Up', icon: '☝️', label: 'Point', action: 'It follows your finger' },
  { gesture: 'Pinch', icon: '🤏', label: 'Pinch', action: 'Pick it up, let go to drop' },
  { gesture: 'Closed_Fist', icon: '✊', label: 'Fist, hold 1 s', action: 'Drop a treat' },
  { gesture: 'Thumb_Up', icon: '👍', label: 'Thumbs up', action: 'Does a trick' },
  { gesture: 'Victory', icon: '✌️', label: 'Peace sign', action: 'Dances' },
  { gesture: 'Middle_Finger', icon: '🖕', label: 'Middle finger', action: 'Hisses at you, angry' },
  { gesture: 'Wave', icon: '👋', label: 'Wave (Python mode)', action: 'Turns to you and greets back' },
  { gesture: 'Prop', icon: '🟢', label: 'Green object over the pet (Python mode)', action: 'Feeding' },
];

const KEY_FOR = {
  ...Object.fromEntries(Object.entries(TEST_KEYS).map(([k, g]) => [g, k])),
  Wave: WAVE_KEY,
  Prop: PROP_KEY,
};

export default function App() {
  const [source, setSource] = useState('browser'); // 'browser' (MediaPipe JS) or 'python' (OpenCV)
  const [cameraOn, setCameraOn] = useState(false);
  const [showVideo, setShowVideo] = useState(true);
  const [gesture, setGesture] = useState('None');
  const browser = useHandGestures(cameraOn && source === 'browser');
  const python = usePythonGestures(source === 'python');
  const { videoRef, status, error } = browser;
  const handRef = source === 'python' ? python.handRef : browser.handRef;

  const [speciesName, setSpeciesName] = useState('cat');
  const [spriteUrl, setSpriteUrl] = useState('');   // '' = the species' default sheet
  const [photoUrl, setPhotoUrl] = useState('');
  const [uploadState, setUploadState] = useState('');
  const [detected, setDetected] = useState(null);   // { species, breed, colourSource }
  const species = SPECIES[speciesName];

  function chooseSpecies(name) {
    setSpeciesName(name);
    setSpriteUrl('');
    setPhotoUrl('');
    setDetected(null);
  }
  const onGestureChange = useCallback((g) => setGesture(g), []);

  async function onPhoto(e) {
    const file = e.target.files?.[0];
    if (!file) return;
    setPhotoUrl(URL.createObjectURL(file));
    setUploadState('Turning your pet into pixels…');
    try {
      const body = new FormData();
      body.append('photo', file);
      body.append('species', speciesName); // used if the AI can't tell (or isn't installed)
      const res = await fetch(`${API_URL}/api/pixelate`, { method: 'POST', body });
      if (!res.ok) throw new Error(`Server said ${res.status}`);
      const found = {
        species: res.headers.get('X-Pet-Species') || speciesName,
        breed: res.headers.get('X-Pet-Breed') || '',
        colourSource: res.headers.get('X-Pet-Colours') || '',
        background: res.headers.get('X-Pet-Background') || '',
      };
      setSpeciesName(found.species);
      setDetected(found);
      setSpriteUrl(URL.createObjectURL(await res.blob()));
      setUploadState('');
    } catch (err) {
      setUploadState(`Could not reach the backend at ${API_URL}. Is it running? (${err.message})`);
    }
  }

  return (
    <main className="app">
      <header>
        <h1>Pixel Pet</h1>
        <p className="subtitle">Wave at your pet with the webcam, or test with keys 1–9 + mouse.</p>
      </header>

      <section className="stage-wrap">
        <PetStage handRef={handRef} species={species} spriteUrl={spriteUrl} onGestureChange={onGestureChange} />
        <video
          ref={videoRef}
          className={`webcam ${showVideo && status === 'running' ? '' : 'hidden'}`}
          playsInline
          muted
        />
      </section>

      <section className="controls">
        <div className="species-switch" role="group" aria-label="Hand tracking">
          <button className={source === 'browser' ? 'selected' : ''} onClick={() => setSource('browser')}>
            In browser
          </button>
          <button className={source === 'python' ? 'selected' : ''} onClick={() => setSource('python')}>
            Python + OpenCV
          </button>
        </div>
        {source === 'browser' ? (
          <>
            <button onClick={() => setCameraOn((v) => !v)}>
              {cameraOn ? 'Stop webcam' : 'Start webcam'}
            </button>
            <label>
              <input type="checkbox" checked={showVideo} onChange={(e) => setShowVideo(e.target.checked)} />
              Show camera preview
            </label>
            <span className={`status status-${status}`}>
              Camera: {status}
              {status === 'loading' && ' (downloading hand model…)'}
            </span>
          </>
        ) : (
          <span className={`status status-${python.status === 'running' ? 'running' : 'loading'}`}>
            Python: {python.status}
            {python.stats && ` · ${python.stats.classifier} · ${python.stats.fps} fps · ${python.stats.ms} ms`}
          </span>
        )}
        <span className="current-gesture">Gesture: <b>{gesture}</b></span>
      </section>
      {source === 'python' && python.status !== 'running' && (
        <p className="hint">Start it in a terminal: <code>python -m vision.live</code> (see README).</p>
      )}
      {error && <p className="error">Webcam error: {error}</p>}

      <section className="upload">
        <h2>Your pet</h2>
        <div className="species-switch" role="group" aria-label="Pet type">
          {Object.keys(SPECIES).map((name) => (
            <button
              key={name}
              className={name === speciesName ? 'selected' : ''}
              onClick={() => chooseSpecies(name)}
            >
              {name === 'cat' ? '🐱 Cat' : '🐶 Dog'}
            </button>
          ))}
        </div>
        <div className="upload-row">
          {photoUrl && <img className="photo" src={photoUrl} alt="Your pet" />}
          <label className="upload-button">
            Upload a pet photo
            <input type="file" accept="image/*" onChange={onPhoto} hidden />
          </label>
          {spriteUrl && (
            <button className="link" onClick={() => chooseSpecies(speciesName)}>
              Back to the default {speciesName}
            </button>
          )}
        </div>
        {detected && (
          <p className="hint">
            Detected: <b>{detected.species}</b>
            {detected.breed && <> · breed <b>{detected.breed}</b></>}
            {detected.colourSource && <> · colours from {detected.colourSource}</>}
            {detected.background && <> · cut out with {detected.background}</>}
          </p>
        )}
        {uploadState && <p className="hint">{uploadState}</p>}
      </section>

      <section className="help">
        <h2>Gestures</h2>
        <table>
          <thead>
            <tr><th></th><th>Gesture</th><th>Pet reaction</th><th>Test key</th></tr>
          </thead>
          <tbody>
            {GESTURE_HELP.map((g) => (
              <tr key={g.gesture} className={gesture === g.gesture ? 'active' : ''}>
                <td>{g.icon}</td>
                <td>{g.label}</td>
                <td>{g.action}</td>
                <td><kbd>{KEY_FOR[g.gesture]}</kbd></td>
              </tr>
            ))}
          </tbody>
        </table>
        <p className="hint">
          Leave it alone for 20 seconds and it falls asleep. Test keys: hold 1–7 or 9 and move the
          mouse over the stage; press 8 to wave.
        </p>
      </section>
    </main>
  );
}
