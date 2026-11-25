// Maya is painted at delivery resolution. The scene supplies both grip anchors.
const canvas = document.createElement("canvas");
const c = canvas.getContext("2d");
const ink = "#231f24";
const skin = "#ba7351", lit = "#e2a479", shade = "#8f4c38";
const shirt = "#d78149", light = "#eca15f", dark = "#a5563a";
const denim = "#324958", seam = "#5e7178";

function path(d, fill, edge = ink, width = 1.5) {
  const p = new Path2D(d);
  if (fill) {c.fillStyle = fill; c.fill(p);}
  if (edge) {c.strokeStyle = edge; c.lineWidth = width; c.stroke(p);}
}
function tx(p) {return p.join(",")}
function line(points, color, width) {
  path("M" + points.map(tx).join(" L"), null, color, width);
}
function ellipse(x,y,w,h,fill,edge=null,width=1) {
  c.beginPath(); c.ellipse(x,y,w,h,0,0,Math.PI*2);
  c.fillStyle=fill; c.fill();
  if(edge){c.strokeStyle=edge;c.lineWidth=width;c.stroke();}
}
function limb(points, color, width, glint) {
  line(points,ink,width+3); line(points,color,width);
  line(points.map(([x,y])=>[x-1,y-1.4]),glint,1.3);
}
function point(a,b,t) {return a.map((value,i)=>value+(b[i]-value)*t);}
function elbow(a,b,len,side) {
  const dx=b[0]-a[0], dy=b[1]-a[1], dist=Math.hypot(dx,dy)||1;
  const bend=Math.sqrt(Math.max(0,len*len-dist*dist/4))*side;
  return [(a[0]+b[0])/2-dy/dist*bend,(a[1]+b[1])/2+dx/dist*bend];
}

function boot(x,y,fill) {
  c.save();c.translate(x,y);
  path("M-5,-10 L5,-10 L8,-5 L15,-3 Q18,-1 17,2 L-7,2 Q-9,1 -8,-2 Z",fill);
  path("M-7,-1 Q6,0 17,-1 L17,3 L-7,3 Z","#292a2b",null);
  path("M3,-7 L8,-6 M5,-4 L10,-3",null,"#be8c69",1);
  c.restore();
}
function arm(shoulder, hand, angle, near) {
  const bend=elbow(shoulder,hand,27,1);
  const cuff=point(bend,hand,.36);
  limb([shoulder,bend,cuff],near?shirt:dark,10,near?light:"#c47750");
  limb([cuff,hand],near?skin:shade,6,near?lit:skin);
  c.save();c.translate(...hand);c.rotate(angle);
  path("M-6,1 Q-7,-3 -4,-5 L2,-5 Q7,-4 7,-1 L6,3 Q2,6 -2,3 L-5,3 Z",near?skin:shade,ink,1.05);
  path("M-4,-2 Q-2,-4 1,-3 L4,-3 M1,1 L5,1 M1,3 L4,3",null,near?lit:skin,.8);
  c.restore();
}

function face(x,y,tilt,blink,concern) {
  c.save();c.translate(x,y);c.rotate(tilt);
  ellipse(-13,5,6.5,7.5,"#3c2830",ink,1.4);
  path("M-9,6 L-8,15 L1,17 L4,9 L3,3 Z",skin);
  path("M-8,9 L3,6 L1,14 L-4,13 Z",shade,null);
  path("M-11,-7 Q-7,-15 3,-15 Q9,-14 12,-8 L12,-3 L16,1 Q17,3 13,4 L12,9 Q9,13 4,12 L-3,9 L-8,7 L-11,3 Z",skin,ink,1.65);
  path("M-10,-7 Q-9,-14 -3,-17 Q5,-20 11,-14 L14,-9 Q12,-6 9,-7 L8,-10 Q4,-6 0,-5 L-1,2 L-5,5 L-9,3 Q-13,-1 -10,-7 Z","#3c2830",ink,1.5);
  path("M-9,-8 Q-4,-16 4,-16 M-9,-4 Q-5,-10 1,-11",null,"#754b45",1.3);
  ellipse(-4,1.5,2.8,3.2,lit);
  path("M-5,1 Q-2,-1 -3,3",null,shade,.9);
  path("M9,3 L14,3 L12,5 L9,6 L8,9 L5,10 L4,7 Z",shade,null);
  path(concern?"M2,-6 Q6,-9 11,-6":"M2,-6 Q6,-7 11,-6",null,ink,1.5);
  path(blink?"M4,-2 L9,-2":"M4,-2 Q7,-4 10,-2 Q8,1 4,-2 Z",blink?null:"#f9ebdf",ink,.8);
  if(!blink) ellipse(8.3,-1.7,1.15,1.25,ink);
  path("M-4,-2 L2,-3 L13,-3 L14,2 L10,3 L3,2 L2,-2",null,"#adcac2",1.05);
  path(concern?"M8,8 Q10,6 12,8":"M8,8 Q10,9 12,7",null,"#563530",1);
  c.restore();
}

function renderCharacter(width,height,scale,pose) {
  const [x,y]=pose.origin;
  const gap=pose.unit;
  const left=Math.max(0,Math.floor(x-40*gap));
  const top=Math.max(0,Math.floor(y-167*gap));
  const right=Math.min(width,Math.ceil(Math.max(x+48*gap,...pose.hands.map(h=>h[0]+10*gap))));
  const bottom=Math.min(height,Math.ceil(y+10*gap));
  if(right<=left||bottom<=top) throw Error("Maya fell outside the scene.");
  canvas.width=right-left;canvas.height=bottom-top;
  c.setTransform(gap,0,0,gap,x-left,y-top);
  c.lineJoin="round";c.lineCap="round";
  const hands=pose.hands.map(([a,b])=>[(a-x)/gap,(b-y)/gap]);
  const lean=pose.lean;
  const hip=[-1+lean*6,-64+4*lean];
  const shoulder=[8+lean*15,-101+11*lean];
  const center=[shoulder[0]+3,-121+12*lean];
  const far=[-11,0], near=[9,0];
  limb([[hip[0]-8,hip[1]],[-10+4*lean,-33],[-11,-8]],"#2b3947",12,"#465563");
  boot(...far,"#493830");
  limb([[hip[0]+5,hip[1]],[14+8*lean,-34],[9,-7]],denim,14,seam);
  boot(...near,"#5a463b");
  c.save();c.translate(...hip);c.rotate(Math.atan2(shoulder[0]-hip[0],hip[1]-shoulder[1]));
  path("M-13,-34 Q-8,-42 5,-40 Q14,-39 15,-30 L12,-13 L14,0 Q4,6 -13,2 L-16,-14 Z",shirt);
  path("M-13,-32 L-7,-34 L-7,-4 L-14,0 L-16,-12 Z",dark,null);
  path("M-10,-37 L-4,-32 L2,-36 L9,-31 L10,-37 L4,-40 Z",light,ink,.8);
  path("M0,-29 L-1,-7 M5,-24 L11,-23 L10,-17 L5,-18 Z",null,dark,1.2);
  path("M-13,0 Q2,5 14,0 L14,4 Q0,8 -13,4 Z","#4c3933",ink,.75);
  c.restore();
  arm([shoulder[0]+6,shoulder[1]-3],hands[1],pose.angle,false);
  arm(shoulder,hands[0],pose.angle,true);
  face(...center,pose.look,pose.blink,pose.concern);
  return [left,top,canvas.toDataURL("image/png").split(",")[1]];
}
