"""Build both offline distributions from source and extracted runtime dependencies."""
from pathlib import Path
import argparse, zipfile, stat, hashlib
root=Path(__file__).resolve().parent
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('windows',type=Path,help='Extracted Windows folder with Desktop Pet.exe, DLLs, Python, models and built meadow')
parser.add_argument('payload',type=Path,help='Extracted Mac payload with electron.zip, python.tar.gz and wheels')
parser.add_argument('output',type=Path)
args=parser.parse_args()
args.output.mkdir(parents=True,exist_ok=True)
def files(directory):
    assert directory.is_dir(),directory
    for f in sorted(directory.rglob('*')):
        if f.is_file() and not {'__pycache__','.git','.pytest_cache','node_modules'}&set(f.parts) and f.suffix not in ('.pyc','.log') and f.name not in ('.DS_Store','Thumbs.db'):
            yield f
def add(z,path,name,mac=False):
    info=zipfile.ZipInfo(name)
    info.create_system=3
    info.external_attr=(stat.S_IFREG | (0o755 if name.endswith('.command') else 0o644))<<16
    data=path.read_bytes()
    if name.endswith('.command'):
        data=data.replace(b'\r\n',b'\n')
    if mac and '/assets/' in name and path.suffix in ('.html','.js'):
        data=data.replace(b"'/sprites/",b"'./sprites/").replace(b'Full screen (F11)',b'Full screen').replace(b'along the taskbar',b'along the desktop')
    stored=path.suffix in ('.whl','.gz','.zip','.png')
    z.writestr(info,data,compress_type=zipfile.ZIP_STORED if stored else zipfile.ZIP_DEFLATED,compresslevel=4)
win=args.windows
weights=win/'source/birefnet.onnx'
assert hashlib.sha256(weights.read_bytes()).hexdigest()=='5600024376f572a557870a5eb0afb1e5961636bef4e1e22132025467d0f03333'
shared={p.relative_to(root).as_posix():p for sub in ['source','assets'] for p in files(root/sub)
        if p.relative_to(root).parts[1] not in ('runtime','python') and p.name not in ('birefnet.onnx','replay.py')}
shared.update({'source/birefnet.onnx':weights,'LICENSE':root/'LICENSE'})
def verify(out):
    with zipfile.ZipFile(out) as z:
        assert len(z.namelist())==len(set(z.namelist()))
        assert z.testzip() is None
        if 'Mac' in out.name:
            assert z.getinfo('Pixel Pet Mac/Install Desktop Pixel Pet.command').external_attr>>16 & 0o111
            assert b"'./sprites/cat_sheet.png'" in z.read('Pixel Pet Mac/payload/app/assets/pet/species.js')
        else:
            for name in ('source/python/python.exe','Web/frontend/dist/index.html','source/vision/models/gesture_rf.joblib','Desktop Pet.exe'):
                assert z.getinfo('Pixel Pet/'+name).file_size
    print(out,out.stat().st_size,flush=True)
out=args.output/'Pixel-Pet-Mac-Apple-Silicon.zip'
with zipfile.ZipFile(out,'w') as z:
    prefix='Pixel Pet Mac/'
    for name in ('README.txt','Install Desktop Pixel Pet.command'):
        add(z,root/'mac'/name,prefix+name)
    for name in ('electron.zip','python.tar.gz'):
        add(z,args.payload/name,prefix+'payload/'+name)
    for p in sorted((args.payload/'wheels').glob('*.whl')):
        add(z,p,prefix+'payload/wheels/'+p.name)
    app=prefix+'payload/app/'
    for name in ('main.cjs','preload.cjs','sprite.html','sprite.js','tray.png','package.json'):
        add(z,root/'mac'/name,app+name)
    add(z,root/'mac/verify_mac.py',app+'source/verify_mac.py')
    for name,p in shared.items():
        if p.suffix not in ('.cs','.ps1','.ico'):
            add(z,p,app+name,mac=True)
verify(out)
out=args.output/'Pixel-Pet-Windows-x64.zip'
with zipfile.ZipFile(out,'w') as z:
    prefix='Pixel Pet/'
    for name,p in shared.items():
        add(z,p,prefix+name)
    for name in ('Read me.txt','Open Web Pet.cmd','Web/serve.py'):
        add(z,root/name,prefix+name)
    for name in ('Desktop Pet.exe','Microsoft.Web.WebView2.Core.dll','Microsoft.Web.WebView2.WinForms.dll','WebView2Loader.dll'):
        add(z,win/name,prefix+name)
    for sub in ('source/runtime','source/python','Web/frontend/dist'):
        for p in files(win/sub):
            add(z,p,prefix+p.relative_to(win).as_posix())
verify(out)
