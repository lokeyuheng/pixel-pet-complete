import ast,csv,collections,time,pathlib,sys,json
import photo
from pipeline.breeds import find_recipe
from PIL import Image
root=pathlib.Path(__file__).resolve().parents[1]/'Web'
mapping=next(ast.literal_eval(n.value) for n in ast.parse((root/'evaluation/breed_eval.py').read_text(encoding='utf8')).body if isinstance(n,ast.Assign) and getattr(n.targets[0],'id','')=='OXFORD_TO_IMAGENET')
original=photo.interpret
def capture(probs,labels):
 global top
 result=original(probs,labels)
 ids={'cat':range(281,286),'dog':range(151,269),None:[]}[result['species']]
 top=[labels[i].lower() for i in sorted(ids,key=lambda i:-probs[i])[:5]]
 return result
photo.interpret=capture
rows=[]
for row in csv.DictReader(open(root/'results/breeds/per_image.csv')):
 im=Image.open(root/'data/oxford-iiit-pet/images'/(row['image']+'.jpg')).convert('RGB')
 start=time.perf_counter();r=photo.identify(im);ms=1000*(time.perf_counter()-start)
 key=mapping[row['breed']]
 rows.append(dict(image=row['image'],truth=row['species'],pred=r['species'] or 'unsure',label=r['label'],mapped=bool(key),top1=bool(key and key in r['label'].lower()),top5=bool(key and any(key in t for t in top)),recipe=bool(find_recipe(r['label'])[1]),ms=ms))
out=root/'results/breeds/squeezenet'
out.mkdir(parents=True,exist_ok=True)
with (out/'per_image.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
print(collections.Counter((r['truth'],r['pred']) for r in rows),{k:sum(r[k] for r in rows) for k in ['mapped','top1','top5','recipe','ms']})
