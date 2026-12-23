// Each shot is redrawn from its timeline time, including sprite frame selection.
const ink = '#142f36', paper = '#fffcee', yellow = '#ffda6a', mint = '#80f1b4';
const images = {};
let ctx;
const clamp = v => Math.min(1, Math.max(0, v));
function ease(t,start,duration) {
  const f = clamp((t-start)/duration);
  return f*f*(3-2*f);
}
const mix = (a,b,u) => a + (b-a)*u;
function box(x,y,w,h,color,r=0) {
  ctx.fillStyle=color;
  if(!r) return ctx.fillRect(x,y,w,h);
  ctx.beginPath(); ctx.roundRect(x,y,w,h,r); ctx.fill();
}
function line(points,color,width) {
  ctx.strokeStyle=color; ctx.lineWidth=width;
  ctx.beginPath(); points.forEach(p=>ctx.lineTo(...p)); ctx.stroke();
}
function disc(x,y,r,color) {
  ctx.fillStyle=color; ctx.beginPath(); ctx.arc(x,y,r,0,Math.PI*2);ctx.fill();
}
function group(x,y,scale,draw,rotation=0) {
  ctx.save();ctx.translate(x,y);ctx.rotate(rotation);ctx.scale(scale,scale);draw();ctx.restore();
}
function words(message,x,y,size,color=ink,align='left',pixel=false) {
  ctx.font=pixel ? size+'px Jersey' : '680 '+size+'px DM';
  ctx.textAlign=align;ctx.fillStyle=color;ctx.fillText(message,x,y);
}
function title(message,x,y,size,color=ink,align='left') {
  words(message,x,y,size,color,align,true);
}
function picture(name,x,y,w) {
  const img=images[name];
  if(img?.width)ctx.drawImage(img,x,y,w,w*img.height/img.width);
}
function pet(key,anim,t,x,y,scale,facing=1,shadow=true) {
  const sp=key.startsWith('cat')?CAT:DOG;
  const a=sp.animations[anim], cells=frameList(a);
  const frame=Math.floor(Math.max(t,0)*a.fps);
  const col=cells[a.loop ? frame%cells.length : Math.min(frame,cells.length-1)];
  const row=a.row??(facing<0?a.left:a.right), n=sp.size;
  if(shadow)box(x-19*scale,y-1*scale,38*scale,2*scale,'#142e3736');
  group(Math.round(x),Math.round(y),scale,()=>{
    if(facing<0 && a.row!==undefined)ctx.scale(-1,1);
    ctx.imageSmoothingEnabled=false;
    ctx.drawImage(images[key],col*n,row*n,n,n,-n/2,-(a.footY??sp.footY),n,n);
  });
}
function heart(x,y,s) {
  const rows=['01100110','11111111','11111111','11111111','01111110','00111100','00011000'];
  rows.forEach((row,i)=>[...row].forEach((v,j)=>{if(v==='1')box(x+s*j,y+s*i,s,s,'#ed5060')}));
  box(x+s,y+s,2*s,s,paper);
}
function cloud(x,y,s,c) {
  group(x,y,s,()=>{
    [[0,0,36,2],[3,-2,29,2],[6,-5,22,3],[10,-8,11,3],[12,-9,6,1],[22,-6,4,1],[39,1,5,1]].forEach(p=>box(...p,c));
  });
}
function wallpaper(t,dusk=false) {
  const sky=ctx.createLinearGradient(0,0,0,870);
  sky.addColorStop(0,dusk?'#6f6599':'#82d4f3');sky.addColorStop(1,dusk?'#ffae80':'#ffefbb');
  box(0,0,1920,1080,sky);
  const sunY=dusk?563:230;
  for(let i=-13;i<13;i++){
    const r=Math.round(Math.sqrt(169-(i+.5)**2))*9;
    box(1593-r,sunY+i*9,2*r,9,dusk?'#ffe098':'#fff6b3');
  }
  for(const [x,y,s] of [[-100,212,11],[655,142,6],[1240,394,11],[36,484,6],[1630,180,8],[620,517,7]]){
    cloud(x+Math.round((t%80)*.6)*s,y,s,dusk?'#ffd3b880':'#ffffedcb');
  }
  const hills=dusk?['#ac7394','#795680','#473b67','#302d50']:['#7bc6be','#54aea0','#328d79','#236555'];
  for(let j=0;j<4;j++){
    for(let i=0;i<240;i++){
      const height= Math.round(76+j*12+7*Math.cos(i*.036+j*2)+4*Math.sin(i*.057+j*3)+1.5*Math.cos(.13*i+j));
      box(i*8,height*8,8,1080-height*8,hills[j]);
      if(j===2 && i%7===1){
        const h=3+Math.floor(2*Math.cos(i));
        for(let k=0;k<h;k++)box(i*8-4*k,(height-h+k)*8,8+8*k,8,hills[j]);
      }
    }
  }
  for(let i=0;i<35;i++){
    const x=(73*i)%1920,y=875+(i*83)%88;
    box(x,y,6,28,dusk?'#9883aa':'#a5d991');
    box(x-6,y-5,18,10,i%3===0?'#ffbd54':'#fff6d6');
  }
}
function taskbar(t) {
  box(0,965,1920,115,'#e3eeee');box(0,965,1920,3,'#ffffff');
  for(let i=0;i<4;i++)box(678+(i%2)*26,997+Math.floor(i/2)*26,23,23,'#1680d7');
  box(763,989,280,64,'#ffffff',33);
  disc(800,1017,14,ink);disc(800,1017,10,'white');line([[810,1027],[822,1039]],ink,4);
  words('Search',839,1031,28);
  box(1085,998,29,12,'#e69930',2);box(1085,1004,58,39,'#ffca51',4);box(1090,1011,54,9,'#ffea93');
  pet('cat_sheet','idle',t,1208,1047,1.7,1,false);
  line([[1607,1028],[1620,1015],[1633,1028]],ink,4);
  words(t>64?'6:24 PM':'9:41 AM',1837,1032,32,ink,'right');
}
function pointer(x,y,t) {
  group(x,y,1,()=>{
    if(t>=0&&t<.35){ctx.strokeStyle=yellow;ctx.lineWidth=8*(1-t/.35);ctx.beginPath();ctx.arc(0,0,16+160*t,0,7);ctx.stroke()}
    const p=[[0,0],[3,61],[19,47],[32,74],[45,67],[32,41],[54,39],[0,0]];
    line(p,ink,9);ctx.fillStyle='white';ctx.fill();
  });
}
function desktop(t) {wallpaper(t,t>64);taskbar(t)}
function board(t) {
  box(0,0,1920,1080,'#123932');
  for(let j=0;j<15;j++)for(let i=0;i<26;i++){
    const x=i*80+Math.round(t*5)%80,y=j*80;
    box(x-4,y,10,2,'#255046');box(x,y-4,2,10,'#255046');
  }
}
function brackets(x,y,w,h,c) {
  for(const dx of [0,1])for(const dy of [0,1]){
    const X=x+w*dx,Y=y+h*dy;
    line([[X+(dx?-36:36),Y],[X,Y],[X,Y+(dy?-36:36)]],c,6);
  }
}
function demoLabel(){
  box(135,93,28,28,'#fa6550',14);
  words('Gesture simulation',181,121,36,ink);
}
function ring(x,y,active) {
  for(const [r,c,w] of [[34,'#143327',11],[34,active?'#49fc89':'#ffffff',6]]){
    ctx.beginPath();ctx.arc(x,y,r,0,Math.PI*2);ctx.strokeStyle=c;ctx.lineWidth=w;ctx.stroke();
  }
  disc(x,y,7,ink);
}
// Local hand coordinates follow MediaPipe's wrist, thumb and four finger chains.
function hand(x,y,s,pose,angle=0,tracking=0) {
  group(x,y,s,()=>{
    const wrist=[0,82];
    let fingers=[
      [[-53,43],[-83,12],[-112,-10],[-135,-44]],
      [[-58,-32],[-65,-84],[-69,-125],[-73,-159]],
      [[-16,-43],[-18,-104],[-18,-152],[-19,-192]],
      [[26,-39],[33,-98],[40,-135],[44,-166]],
      [[65,-24],[78,-63],[86,-90],[96,-115]]
    ];
    const fold=(i)=>{const a=fingers[i][0];fingers[i]=[a,[a[0],a[1]-21],[a[0]-6,a[1]+12],[a[0]-9,a[1]+38]]};
    if(['fist','point','peace','thumb','pinch'].includes(pose)){
      for(let i=1;i<=4;i++)if(!(i===1&&['point','peace','pinch'].includes(pose))&&!(i===2&&pose==='peace'))fold(i);
      fingers[0]=[[-59,45],[-78,2],[-55,-9],[-15,3]];
    }
    if(pose==='peace')fingers[2]=[[-13,-43],[3,-99],[20,-138],[34,-174]];
    if(pose==='thumb')fingers[0]=[[-59,48],[-92,-4],[-94,-65],[-85,-121]];
    if(pose==='pinch'){
      fingers[0]=[[-62,35],[-114,5],[-137,-39],[-126,-80]];
      fingers[1]=[[-57,-32],[-75,-92],[-103,-106],[-126,-83]];
    }
    ctx.lineJoin='round';ctx.lineCap='round';
    for(const border of [true,false]){
      const color=border?ink:'#ffcb92';
      const extra=border?12:0;
      box(-72-extra/2,-48-extra/2,157+extra,144+extra,color,51);
      line([[-6,46],[0,117]],color,101+extra);
      for(const finger of fingers)line(finger,color,35+extra);
    }
    if(!tracking){
      for(let i=1;i<=4;i++){
        const [base,knuckle,mid,tip]=fingers[i];
        if(tip[1]>knuckle[1])line([knuckle,mid,tip],'#ce825b',36);
        if(tip[1]>knuckle[1])line([knuckle,mid,tip],'#ffcb92',30);
      }
      line(fingers[0],'#ffcb92',34);
      line([[-39,39],[-13,20],[12,19]],'#eb9868',5);
    }
    box(-63,93,131,50,ink,9);box(-57,99,119,38,'#5983db',5);
    box(-46,105,9,26,'#afd9fa');box(-30,105,9,26,'#afd9fa');
    if(tracking) {
      ctx.globalAlpha=tracking;
      for(const finger of fingers)line([wrist,...finger],ink,4);
      line(fingers.slice(1).map(f=>f[0]),ink,4);
      for(const pt of [wrist,...fingers.flat()]){disc(...pt,8,ink);disc(...pt,5,mint)}
    }
  },angle);
}
function bubble(x,y,t) {
  if(t<0||t>1.25)return;
  group(x,y-t*88,Math.min(1,t*7),()=>heart(-28,-24,8));
}
