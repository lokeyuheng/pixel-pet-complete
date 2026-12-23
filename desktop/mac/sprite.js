const sprite=document.querySelector('img');
window.pixelPet.addEventListener('message',({data})=>{sprite.src='data:image/png;base64,'+data.image;});
document.onclick=()=>window.pixelPet.postMessage(JSON.stringify({kind:'toggle'}));
document.oncontextmenu=e=>{
  e.preventDefault();
  window.pixelPet.postMessage(JSON.stringify({kind:'menu'}));
};
