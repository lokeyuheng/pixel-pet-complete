"""Run on the destination Mac before publishing the installed app."""
import json
import platform
from pathlib import Path
import numpy as np
import photo
from PIL import Image
from recognize import GesturePipeline, response

if platform.machine() != 'arm64':
    raise RuntimeError('Expected an Apple Silicon Python runtime.')
pipeline = GesturePipeline(classifier='rf')
try:
    frame = np.zeros((240, 320, 3), np.uint8)
    frame[60:120, 90:150, 1] = 220
    result = response(pipeline.step(frame, 1.0))
    if not result['prop'] or result['tracked']:
        raise RuntimeError('Camera frame processing failed.')
    from vision.features import features
    landmarks = np.arange(63, dtype=np.float32).reshape(21,3)/64
    vector = features(landmarks, 'Right').reshape(1,-1)
    scores = pipeline.classifier.model.predict_proba(vector)
    if scores.shape != (1,8) or not np.isfinite(scores).all():
        raise RuntimeError('Expected eight valid gesture probabilities.')
    json.dumps(result)
finally:
    pipeline.close()
photo.identify(Image.fromarray(frame))
for name in ('cat','dog'):
    Image.open(Path('../assets/sprites')/(name+'_sheet.png')).verify()
print('Gesture, photo model and sprite checks passed.')
