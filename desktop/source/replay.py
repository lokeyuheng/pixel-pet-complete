import csv,sys,numpy as np
from vision.pipeline import GesturePipeline
from vision.hand_tracker import HandObservation
from vision.config import CLASSES,TO_FRONTEND
from recognize import response
class Replay:
    obs=None
    def process(self,*args):return self.obs
tracker=Replay()
pipe=GesturePipeline(tracker=tracker)
frame=np.zeros((120,160,3),np.uint8)
frame[40:65,50:75,1]=220
seen={}
clock=0
with open(sys.argv[1],encoding='utf-8-sig') as f:
 for row in csv.DictReader(f):
  label=row['label']
  if label in seen:continue
  points=np.array([[row[a+str(i)] for a in 'xyz'] for i in range(21)],np.float32)
  tracker.obs=HandObservation(points,row['handedness'],'None',0)
  prediction,conf=pipe.classifier.predict(tracker.obs)
  if prediction!=label or conf<.6:continue
  for i in range(4):
   clock+=.05
   out=response(pipe.step(frame,clock))
  assert out['gesture']==TO_FRONTEND[label],out
  assert out['prop']
  seen[label]=tracker.obs
  if len(seen)==8:break
print('Recorded classes:',list(seen))
assert set(seen)==set(CLASSES)
tracker.obs=seen['open_palm']
events=[]
for x in [.2,.3,.4,.5,.6,.5,.4,.3,.2,.3,.4,.5,.6]:
 tracker.obs.landmarks[:,0]+=x-tracker.obs.landmarks[9,0]
 clock+=.05
 events.extend(response(pipe.step(frame,clock))['events'])
print('Wave events:',events)
assert 'Wave' in events
