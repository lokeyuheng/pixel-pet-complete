const shots = {
  greeting(t) {
    wallpaper(t);
    if(t<2.1){
      demoLabel();
      title('Wave hello.',210,337,164);
      hand(575,651,1.32,'open',.3*Math.sin(t*7));
      pet('dog',t<.6?'idle':'tilt',t-.6,1338,866,9,-1);
      bubble(1230,374,t-.6);
    }else{
      const f=ease(t,2.1,.45);
      group(548,530,.92+f*.08,()=>{
        box(-363,-271,752,593,ink);
        box(-377,-285,752,593,paper);
        picture('corgi',-353,-261,704);
      },-.055);
      title('From photo',1020,401,135);
      title('to pixel pet',1020,525,135);
      pet('dog','walk',t,1540-105*(t-2),844,5,-1);
      bubble(1530,638,t-3.22);
    }
  },
  home(t) {
    desktop(t);
    const x=604+410*ease(t,5,2.8);
    pet('cat_sheet',t<7.7?'walk':'idle',t,x,965,6);
    if(t<10.1){
      title('Desktop Pixel Pet',960,282,163,ink,'center');
      words(t<7.45?'A companion above your taskbar':'Right-click to customise your pet',960,363,48,ink,'center');
      if(t>7.8){
        picture('menu',1048,424,566);
        if(t>9.15)box(1053,489,554,61,'#4a9be044');
      }
      if(t>6.8)pointer(1520-500*ease(t,6.8,.93)+360*ease(t,8.44,.77),650+208*ease(t,6.8,.93)-326*ease(t,8.44,.77),t-(t>9?9.92:7.8));
    }else{
      box(0,0,1920,1080,'#0c292877');
      const f=ease(t,10.1,.33);
      group(960,540,.93+.07*f,()=>{
        picture('choose',-570,-387,1140);
        pointer(335-644*ease(t,10.84,1.1),211-188*ease(t,10.84,1.1),t-12.62);
      });
    }
  },
  photo(t) {
    board(t);
    const x=164,y=220,w=837,h=627;
    if(t<20){
      const f=ease(t,14.2,1.75);
      picture('corgi',x,y,w);
      ctx.save();ctx.beginPath();ctx.rect(x,y,w*f,h+1);ctx.clip();
      box(x,y,w,h+1,'#2e5c53');
      picture(t>16.65?'cut':'mask',x,y,w);
      ctx.restore();
      if(f>0&&f<1)box(x+w*f-4,y-15,8,h+30,yellow);
      brackets(x-18,y-18,w+36,h+36,mint);
      if(t<16.7){
        title('BiRefNet Lite',1084,426,113,mint);
        words('Separate the pet',1090,535,56,paper);
        words('from the background.',1090,608,56,paper);
      }else{
        title('SqueezeNet',1084,393,127,mint);
        words('Suggested breed',1090,499,48,paper);
        title('Pembroke',1085,625,120,yellow);
        title('Welsh Corgi',1085,733,120,yellow);
        if(t>17.5)brackets(289,355,249,336,yellow);
      }
      words('Photo processing  /  time condensed',x,945,35,'#bbdacf');
    }else{
      title('Matching the coat',960,226,136,paper,'center');
      picture('cut',149,327,598);
      words('Photo colours',442,858,50,paper,'center');
      for(let i=0;i<2;i++){
        const y=427+115*i;
        box(805,y,95,95,i?'#c0ab96':'#73280b',10);
        const u=ease(t,20.3+i*.18,.66);
        box(935,y,95,95,i?'#fde9c9':'#fa9a34',10);
        if(u<1)box(935,y,95,95*(1-u),'#123932');
      }
      pet('dog','idle',t,1395,760,8,-1);
      words('Corgi palette',1395,858,50,paper,'center');
      words('The breed palette sets the dog’s coat colours.',960,957,39,mint,'center');
    }
  },
  choose(t) {
    if(t<26){
      board(t);
      picture('apply',146,76,871);
      title('Your choice',1082,388,124,mint);
      words('Pick either preview.',1086,480,49,paper);
      words('Your selection is saved',1086,568,45,paper);
      words('on this device.',1086,630,45,paper);
      const move=ease(t,24.35,.85);
      pointer(840-505*move,742+170*move,t-(t<24.6?24:25.6));
    }else{
      desktop(t);
      const a=ease(t,26,2.65),x=476+612*a;
      title('Click to turn on',960,304,155,ink,'center');
      title('the camera',960,444,155,ink,'center');
      pet('dog',t<28.65?'walk':'idle',t,x,965,6);
      if(t>27.65)pointer(1573-442*ease(t,27.65,1.45),529+294*ease(t,27.65,1.45),t-29.54);
      box(0,0,1920,1080,'rgba(18,57,50,'+ease(t,29.75,.25)+')');
    }
  },
  tracking(t) {
    board(t);
    words('Gesture simulation',170,145,37,mint);
    const x=540+23*Math.sin(t*2),y=613;
    const pose=t<33.95?'open':'point';
    hand(x,y,2.02,pose,0,ease(t,30.65,1));
    brackets(174,201,687,751,mint);
    if(t<34){
      title('MediaPipe',968,417,151,mint);
      words('Tracks 21 points',975,553,67,paper);
      words('on your hand.',975,640,67,paper);
    }else{
      ring(x-147,y-321,t>=38.35);
      if(t<36.9){
        title('Random Forest',943,418,118,mint);
        words('Classifies the hand pose.',950,553,52,paper);
        title('Pointing',946,712,115,yellow);
      }else{
        title('Hold the pose',939,393,124,paper);
        words('Four steady predictions',950,491,50,paper);
        const count=Math.min(4,1+Math.floor((t-36.9)/.48));
        for(let i=0;i<4;i++){
          box(954+i*172,568,156,32,i<count?mint:'#497267',4);
        }
        words(t<38.35?'Checking…':'Gesture accepted',950,710,59,t<38.35?yellow:mint);
        words('Processed on your device',950,828,38,'#c2dbcd');
      }
    }
  },
  play(t) {
    wallpaper(t);
    demoLabel();
    const ground=877;
    let caption,pose,anim,hx,hy,px,py=ground,side=1,scale=.84,angle=0,start=0;
    if(t<41.4){
      caption='Point to lead';pose='point';anim='run';
      hx=884+590*ease(t,39.65,1.66);hy=583;px=500+679*ease(t,39.65,1.75);
    }else if(t<44.2){
      caption='Stroke with an open palm';pose='open';anim='purr';
      px=1180;hx=1090+110*Math.sin((t-41.4)*5);hy=555;angle=.13;
      for(let i=0;i<6;i++)bubble(1320+i%2*68,605,t-41.47-.46*i);
    }else if(t<48){
      caption=t<46.6?'Pinch to pick up':'Open to release';
      pose=t<46.6?'pinch':'open';anim=t<47.04?'held':'idle';
      const f=ease(t,44.48,1.65);
      px=1180-434*f;py=ground-261*f+261*Math.pow(clamp((t-46.6)/.44),2);
      hx=px-138-180*ease(t,46.6,.62);hy=ground-245-215*f;
      scale=.76;angle=t<46.6?2.92:0;
    }else if(t<55){
      caption=t<50.2?'Hold a fist for a treat':'Time for a snack';
      if(t>50.45&&t<54.2){
        words('A green object near your pet',588,501,45,ink,'center');
        words('also drops a treat.',588,563,45,ink,'center');
        group(590,704,ease(t,50.45,.35),()=>{
          box(-61,-61,122,122,ink,20);
          box(-53,-53,106,106,'#2de36a',14);
          box(-38,-35,22,22,'#afffa4');
        });
      }
      pose='fist';hx=1390;hy=540;
      const u=ease(t,48.85,1.4);
      px=746+523*u;anim=t<48.85?'idle':t<50.25?'run':t<54.25?'eat':'jump';
      if(t>=48.8 && t<54.25)group(1405,ground,9,()=>drawBowl(ctx,0,0));
      if(t>=54.25){bubble(1380,595,t-54.25);start=54.25}
    }else if(t<57.85){
      caption='Thumbs up for a trick';pose='thumb';hx=642;hy=618;px=1250;
      anim=t<55.6?'idle':t<56.6?'jump':'idle';side=-1;start=55.6;scale=1.35;
    }else if(t<60.6){
      caption='Peace sign to dance';pose='peace';hx=642;hy=655;px=1250;
      anim='dance';side=-1;scale=1.25;
      title('♪',1026,505+30*Math.sin(t*8),134,ink);
      title('♫',1430,541+32*Math.sin(t*8+1),104,ink);
    }else{
      caption='Wave to say hello';pose='open';hx=615;hy=627;px=1250;
      anim=t<61?'idle':'tilt';side=-1;start=61;scale=1.3;angle=.33*Math.sin((t-60.6)*7);
      bubble(1100,503,t-61);
    }
    title(caption,960,t>=44.2&&t<48?233:307,126,ink,'center');
    if(t<49.7||t>=55){
      hand(hx,hy,scale,pose,angle);
      if(t<41.4)ring(hx-73*scale,hy-159*scale,true);
    }
    pet('dog',anim,t-start,px,py,t<55?6:7,side,py===ground);
  },
  bye(t) {
    desktop(t);
    if(t<64.2){
      demoLabel();pet('dog','idle',t,1250,965,6,-1);
      picture('off',1146,176,510);
      pointer(1096+356*ease(t,63,.52),558-292*ease(t,63,.52),t-63.57);
    }else{
      const x=1250-400*ease(t,64.2,2.1);
      pet('dog',t<66.3?'walk':t<67.3?'yawn':'sleep',t-66.3,x,965,6,-1);
      if(t>67.25){
        for(let i=0;i<3;i++)title('z',700-i*43,760-i*48-13*Math.sin(t*3+i),86-i*12,paper);
      }
      title('Camera off.',960,252,148,paper,'center');
      title('Still keeping you company.',960,388,121,paper,'center');
      words('After 20 seconds of quiet, your pet settles in for a nap.',960,493,43,ink,'center');
      box(0,998,1920,82,'#142f36');
      words('Music   “Pixelland” by Kevin MacLeod  •  incompetech.com  •  CC BY 4.0  •  Edited for length and tempo',960,1051,30,paper,'center');
    }
  }
};
function renderStage(name,time) {
  const canvas=document.getElementById(name+'-art');
  if(!canvas || !window.artReady) return;
  ctx=canvas.getContext('2d');
  ctx.setTransform(1,0,0,1,0,0);
  ctx.clearRect(0,0,1920,1080);
  ctx.lineCap='butt';ctx.lineJoin='miter';
  shots[name](time);
}
// Frame the photograph and the model's two masks with the same 4:3 crop.
function frameCorgi(img) {
  const frame=document.createElement('canvas');
  frame.width=1280;
  frame.height=960;
  const sx=img.width/960, sy=img.height/640;
  frame.getContext('2d').drawImage(img,180*sx,110*sy,640*sx,480*sy,0,0,1280,960);
  return frame;
}
function prepareArt(){
  const files={
    cat_sheet:'cat_sheet.png', dog:'corgi-dog.png', corgi:'corgi.jpg',
    mask:'corgi-mask.png', alpha:'corgi-alpha.png', menu:'menu.png',
    choose:'choose.png', apply:'corgi-apply.png', off:'off.png'
  };
  const tasks=Object.entries(files).map(([name,file])=>{
    const img=images[name]=new Image();
    img.src='assets/'+file;
    return img.decode();
  });
  tasks.push(document.fonts.load('100px Jersey'),document.fonts.load('680 48px DM'));
  return Promise.all(tasks).then(()=>{
    // The editor runs in a sandboxed frame. Composite with a ready-made
    // alpha channel so playback never needs to read back image pixels.
    images.corgi=frameCorgi(images.corgi);
    images.mask=frameCorgi(images.mask);
    const mask=frameCorgi(images.alpha);
    const cut=images.cut=document.createElement('canvas');
    cut.width=mask.width;cut.height=mask.height;
    const c=cut.getContext('2d');
    c.drawImage(mask,0,0);
    c.globalCompositeOperation='source-in';c.drawImage(images.corgi,0,0);
    window.artReady=true;
    for(const [name,clock] of Object.entries(window.clocks))renderStage(name,clock.time);
  });
}
window.clocks={};
window.startArt=prepareArt();
function registerShot(name,start,duration) {
  const clock=window.clocks[name]={time:start};
  const tl=gsap.timeline({paused:true});
  tl.fromTo(clock,{time:start},{time:start+duration,duration,ease:'none',onUpdate:()=>renderStage(name,clock.time)},0);
  window.__timelines[name]=tl;
  renderStage(name,start);
}
