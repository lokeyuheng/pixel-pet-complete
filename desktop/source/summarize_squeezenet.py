from collections import Counter, defaultdict
from pathlib import Path
import csv, statistics
root = Path(__file__).resolve().parents[1] / 'Web'
out = root / 'results/breeds/squeezenet'
out.mkdir(parents=True,exist_ok=True)

with (out/'per_image.csv').open(newline='') as f:
    rows = list(csv.DictReader(f))
counts = Counter((r['truth'],r['pred']) for r in rows)
mapped = [r for r in rows if r['mapped']=='True']
dogs = [r for r in rows if r['pred']=='dog']
breeds = defaultdict(list)
for r in mapped:
    breeds[r['image'].rsplit('_',1)[0]].append(r['top1']=='True')
def rate(n,d):
    return f'{n}/{d} ({n/d:.1%})'
lines = ['# SqueezeNet 1.1 species and breed results (Oxford-IIIT Pet)','',
'Desktop evaluation using the same photographs as the web ViT benchmark. See [individual predictions](per_image.csv).','',
f"- Photos evaluated — {len(rows)} ({counts['cat','cat']+counts['cat','dog']+counts['cat','unsure']} cats and {sum(r['truth']=='dog' for r in rows)} dogs)",
'- Species accuracy — '+rate(sum(r['truth']==r['pred'] for r in rows),len(rows)),
'- Breed top-1 accuracy — '+rate(sum(r['top1']=='True' for r in mapped),len(mapped)),
'- Breed top-5 accuracy — '+rate(sum(r['top5']=='True' for r in mapped),len(mapped)),
f'- Photos without a mapped breed label — {len(rows)-len(mapped)}',
'- Dog predictions with a matching coat palette — '+rate(sum(r['recipe']=='True' for r in dogs),len(dogs)),
f"- Mean classification time — {statistics.mean(float(r['ms']) for r in rows):.1f} ms per photo, including model loading and preprocessing, excluding segmentation and sprite generation.",'',
'## Species predictions','','| Actual species | Predicted cat | Predicted dog | Unsure |','|---|---:|---:|---:|']
for s in ['cat','dog']:
    lines.append(f'| {s.title()} | '+ ' | '.join(str(counts[s,k]) for k in ['cat','dog','unsure'])+' |')
lines += ['','Uncertain predictions count as incorrect. Breed scoring uses the project’s Oxford-to-ImageNet mapping, which includes approximate matches. Labels are ranked within the predicted species. All five cat labels fit in the top five.','','## Top-1 accuracy by mapped breed','','| Breed | Photos | Correct | Top-1 accuracy |','|---|---:|---:|---:|']
for k,v in sorted(breeds.items(),key=lambda pair:(-statistics.mean(pair[1]),pair[0].lower())):
    lines.append(f"| {k.replace('_',' ').capitalize()} | {len(v)} | {sum(v)} | {statistics.mean(v):.1%} |")
(out/'summary.md').write_text('\n'.join(lines)+'\n',encoding='utf8')
