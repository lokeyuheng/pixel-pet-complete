const {contextBridge,ipcRenderer}=require('electron');
contextBridge.exposeInMainWorld('pixelPet',{
  postMessage: message=>ipcRenderer.send('pet-message',JSON.parse(message)),
  addEventListener: (type,listener)=>{
    if(type==='message') ipcRenderer.on('pet-update',(_,data)=>listener({data}));
  }
});
