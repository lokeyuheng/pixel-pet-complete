const {app,BrowserWindow,Menu,Tray,ipcMain,screen,systemPreferences,dialog,session}=require('electron');
const path=require('node:path');
const {spawn}=require('node:child_process');
const {createInterface}=require('node:readline');
const {pathToFileURL}=require('node:url');
const previewPath=path.join(__dirname,'assets','index.html');
const source=path.join(__dirname,'source');
const python=path.join(process.resourcesPath,'python','bin','python3');
let preview,pet,tray,worker,photo,interval;
let wanted=false,ready=false,pending=false,quitting=false,shown=false;
function post(data){
  if(ready && !preview.isDestroyed()) preview.webContents.send('pet-update',data);
}
function stopWorker(){
  const old=worker;
  worker=null;
  if(old) old.kill();
}
function stopCamera(){
  wanted=false;
  stopWorker();
  post({op:'off'});
  tray.setToolTip('Desktop Pixel Pet · Camera off');
}
async function toggle(){
  if(!ready)return;
  if(wanted){stopCamera();preview.hide();return;}
  wanted=true;
  preview.show();
  if(process.platform==='darwin' && !(await systemPreferences.askForMediaAccess('camera'))){
    wanted=false;
    post({op:'off'});
    dialog.showErrorBox('Camera permission needed','Allow Desktop Pixel Pet in System Settings → Privacy & Security → Camera, then reopen the app.');
    return;
  }
  if(wanted)post({op:'on'});
}
function menu(){
  return Menu.buildFromTemplate([
    {label:wanted?'Turn camera off':'Turn camera on',click:toggle},
    {label:'Customize from photo…',click:()=>{preview.show();post({op:'customize'});}},
    ...['Cat','Dog'].map(label=>({label,click:()=>post({op:'species',name:label.toLowerCase()})})),
    {type:'separator'},{label:'Quit Desktop Pixel Pet',click:()=>app.quit()}
  ]);
}
function launch(script){
  const child=spawn(python,['-B',path.join(source,script)],{
    cwd:source,stdio:['pipe','pipe','pipe'],env:{...process.env,PYTHONNOUSERSITE:'1',PYTHONPATH:''}
  });
  child.detail='';
  child.stderr.on('data',chunk=>{child.detail=(child.detail+chunk).slice(-700);});
  return child;
}
function recognize(message){
  if(!wanted)return;
  if(!worker){
    const child=worker=launch('recognize.py');
    const fail=error=>{
      if(worker!==child)return;
      stopWorker();
      post({op:'recognition',generation:child.generation,error:'Gesture recognition stopped. '+(error?.message||child.detail)});
    };
    child.on('error',fail);
    child.stdin.on('error',fail);
    child.on('close',()=>fail());
    createInterface({input:child.stdout}).on('line',line=>{
      if(worker!==child)return;
      try{post({...JSON.parse(line),generation:child.generation});}catch(error){fail(error);}
    });
  }
  worker.generation=message.generation;
  worker.stdin.write('next\n');
}
function processPhoto(image){
  if(photo)return;
  const child=photo=launch('photo.py');
  let result='';
  child.stdout.on('data',chunk=>{result+=chunk;});
  child.on('error',error=>{child.detail=error.message;});
  child.stdin.on('error',error=>{child.detail=error.message;});
  child.on('close',code=>{
    photo=null;
    if(quitting)return;
    try{
      if(code!==0)throw new Error(child.detail);
      post(JSON.parse(result));
    }catch(error){post({op:'photoError',message:'Could not process this photo. '+error.message});}
  });
  child.stdin.end(Buffer.from(image,'base64'));
}
function fullscreen(active){
  if(active)pet.hide();
  else if(shown)pet.showInactive();
  post({op:'fullscreen',enabled:active});
}
function receive(event,m){
  if(event.sender===pet.webContents){
    if(m.kind==='toggle') { if(wanted)toggle(); else preview.show(); }
    if(m.kind==='menu')menu().popup();
    return;
  }
  if(event.sender!==preview.webContents)return;
  switch(m.kind){
    case 'ready':ready=true;pending=false;break;
    case 'frame':{
      pending=false;
      const area=screen.getPrimaryDisplay().workArea;
      pet.setPosition(area.x+2*m.x,area.y+2*m.y,false);
      pet.webContents.send('pet-update',{image:m.image});
      if(!shown){shown=true;pet.showInactive();}
      break;
    }
    case 'start':if(!wanted)toggle();break;
    case 'stop':stopCamera();preview.hide();break;
    case 'endCapture':stopCamera();break;
    case 'camera':
      if(m.state==='error'){wanted=false;stopWorker();}
      tray.setToolTip('Desktop Pixel Pet · Camera '+m.state);
      break;
    case 'recognize':recognize(m);break;
    case 'photo':processPhoto(m.image);break;
    case 'fullscreen':preview.setFullScreen(!preview.isFullScreen());break;
    case 'escape':preview.setFullScreen(false);break;
    case 'fatal':dialog.showErrorBox('Desktop Pixel Pet',m.message);app.quit();break;
  }
}
async function start(){
  const webPreferences={preload:path.join(__dirname,'preload.cjs'),contextIsolation:true,sandbox:true,nodeIntegration:false,backgroundThrottling:false};
  pet=new BrowserWindow({width:224,height:224,show:false,frame:false,transparent:true,hasShadow:false,resizable:false,alwaysOnTop:true,skipTaskbar:true,webPreferences});
  preview=new BrowserWindow({width:1000,height:740,minWidth:480,minHeight:390,show:false,webPreferences});
  for(const win of [pet,preview]){
    win.webContents.setWindowOpenHandler(()=>({action:'deny'}));
    win.webContents.on('will-navigate',event=>event.preventDefault());
    win.on('closed',()=>{if(!quitting)app.quit();});
  }
  session.defaultSession.setPermissionCheckHandler(()=>false);
  session.defaultSession.setPermissionRequestHandler((contents,permission,callback)=>callback(false));
  preview.on('close',event=>{
    if(quitting)return;
    event.preventDefault();stopCamera();preview.hide();
  });
  preview.on('hide',()=>{if(preview.isFullScreen())preview.setFullScreen(false);if(shown)pet.showInactive();});
  preview.on('enter-full-screen',()=>fullscreen(true));
  preview.on('leave-full-screen',()=>fullscreen(false));
  tray=new Tray(path.join(__dirname,'tray.png'));
  tray.setToolTip('Desktop Pixel Pet · Camera off');
  tray.on('click',toggle);
  tray.on('right-click',()=>tray.popUpContextMenu(menu()));
  ipcMain.on('pet-message',receive);
  await pet.loadFile(path.join(__dirname,'sprite.html'));
  await preview.loadFile(previewPath);
  interval=setInterval(()=>{
    if(!ready || pending)return;
    const area=screen.getPrimaryDisplay().workArea;
    pending=true;
    post({op:'tick',w:Math.floor(area.width/2),h:Math.floor(area.height/2)});
  },50);
}
app.on('before-quit',()=>{quitting=true;clearInterval(interval);stopWorker();photo?.kill();tray?.destroy();});
if(!app.requestSingleInstanceLock())app.quit();
else {
  app.on('second-instance',()=>{if(ready)preview.show();});
  app.whenReady().then(start).catch(error=>{dialog.showErrorBox('Desktop Pixel Pet',error.message);app.quit();});
}
