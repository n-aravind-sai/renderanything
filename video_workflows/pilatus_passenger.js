// Full-resolution 2D passenger. Foot and rail coordinates come from the cabin camera.
const canvas=document.createElement("canvas");
const g=canvas.getContext("2d");
const ink="#262925";
function shape(d,fill,stroke=ink,width=1.6){
  const p=new Path2D(d);
  if(fill){g.fillStyle=fill;g.fill(p);}
  if(stroke){g.strokeStyle=stroke;g.lineWidth=width;g.stroke(p);}
}
function path(p,color,width){
  shape("M"+p.map(v=>v.join(",")).join("L"),null,color,width);
}
function circle(x,y,rx,ry,color,edge=null){
  g.beginPath();g.ellipse(x,y,rx,ry,0,0,Math.PI*2);
  g.fillStyle=color;g.fill();
  if(edge){g.strokeStyle=edge;g.lineWidth=1.;g.stroke();}
}
function arm(start,end,far){
  const dx=end[0]-start[0],dy=end[1]-start[1];
  const d=Math.max(.1,Math.hypot(dx,dy));
  const bend=Math.sqrt(Math.max(0,23*23-d*d*.25));
  const joint=[(start[0]+end[0])*.5-dy*bend/d,(start[1]+end[1])*.5+dx*bend/d];
  const cuff=[joint[0]+.74*(end[0]-joint[0]),joint[1]+.74*(end[1]-joint[1])];
  path([start,joint,cuff],ink,10.5);
  path([start,joint,cuff],far?"#465144":"#687351",8);
  path([[start[0]+1,start[1]-1],joint,[cuff[0]+.6,cuff[1]-1]],"#93a17b",1.05);
  g.save();g.translate(...end);
  g.rotate(Math.atan2(dy,dx));
  shape("M-4,-3 Q-1,-5 3,-4 L5,-2 L4,3 L-2,4 L-5,2 Z",far?"#ad7760":"#d29472",ink,1.);
  shape("M0,-2 L4,-1 M1,1 L4,2",null,"#f1b48c",.68);
  g.restore();
}
function boot(x,y,tone){
  g.save();g.translate(x,y);
  shape("M-6,-8 L5,-8 L8,-4 L16,-2 Q18,1 16,4 L-8,4 Q-9,0 -6,-8 Z",tone);
  shape("M-8,2 Q3,3 17,1 L17,5 L-8,5 Z","#292d2a",null);
  shape("M4,-4 L10,-3 M6,-2 L12,-1",null,"#bda889",.9);
  g.restore();
}
function look(x,y,tilt,blink,shocked){
  g.save();g.translate(x,y);g.rotate(tilt);
  shape("M-8,10 L-8,23 Q2,27 8,21 L7,11 Z","#b47c5d");
  shape("M-17,-13 Q-13,-22 0,-23 Q11,-23 15,-14 L15,-6 L21,-1 L18,4 L16,13 Q11,20 4,19 L-6,14 L-13,7 Z","#cf9271",ink,1.85);
  shape("M3,-19 L11,-15 L14,-7 L18,1 L14,3 L14,13 Q10,18 7,18 L10,12 L10,6 L7,4 L10,.5 L8,-6 Z","#e5aa83",null);
  shape("M-17,-13 L-11,-20 L3,-23 L8,-18 L1,-15 L-6,-14 L-8,-4 L-11,6 L-15,3 Z","#453831",ink,1.4);
  circle(-12,2,4.0,5.1,"#d69a77",ink);
  shape("M-14,1 Q-11,-1 -10,4",null,"#815940",.86);
  shape(shocked?"M2,-8 Q8,-12 14,-9":"M3,-8 Q8,-9 14,-7",null,"#382c29",1.7);
  shape(blink?"M5,-3 L13,-3":"M4,-3 Q9,-7 14,-3 Q10,1 5,-1 Z",blink?null:"#fff0dc",ink,.9);
  if(!blink){circle(11,-2.8,1.52,1.55,"#222b27");circle(11.5,-3.2,.34,.42,"#fff0d0");}
  shape(shocked?"M8,11 Q13,8 16,11 Q14,15 9,13 Z":"M8,12 Q12,13 15,11",shocked?"#78513f":null,"#704b3d",1.08);
  shape("M-19,-14 Q-20,-30 -4,-34 Q11,-36 17,-25 L20,-15 Z","#a85144",ink,1.68);
  shape("M-12,-16 Q-12,-31 -2,-34 Q6,-34 10,-29 L11,-16 Z","#be6450","#785043",.8);
  shape("M-20,-15 Q-9,-19 18,-18 Q26,-18 29,-15 Q21,-12 8,-13 L-15,-12 Z","#775044",ink,1.08);
  shape("M-13,-29 Q-8,-33 -5,-33 M9,-29 L13,-22",null,"#e88d70",1.);
  g.restore();
}
function renderCharacter(width,height,scale,pose){
  const [x,y]=pose.origin;
  const u=pose.unit;
  const hand=pose.hand;
  const left=Math.max(0,Math.floor(Math.min(x-48*u,hand[0]-12*u)));
  const top=Math.max(0,Math.floor(y-155*u));
  const right=Math.min(width,Math.ceil(x+65*u));
  const bottom=Math.min(height,Math.ceil(y+9*u));
  if(right<=left||bottom<=top) throw Error("Passenger was outside the cabin composite");
  canvas.width=right-left;canvas.height=bottom-top;
  g.setTransform(u,0,0,u,x-left,y-top);
  g.lineCap="round";g.lineJoin="round";
  const x0=4+pose.lean*7;
  const rise=-95+2*Math.sin(pose.t*.9);
  const hip=[-2+pose.lean*5,-60];
  path([[-9+pose.lean*3,-61],[-12,-33],[-14,-6]],ink,14);
  path([[-9+pose.lean*3,-61],[-12,-33],[-14,-6]],"#384145",11);
  path([[hip[0]+7,-60],[14,-32],[9,-6]],ink,15);
  path([[hip[0]+7,-60],[14,-32],[9,-6]],"#515c60",12);
  path([[hip[0]+7,-56],[13,-35],[8,-10]],"#7a847e",1.0);
  boot(-14,0,"#62503e");boot(9,0,"#71583e");
  shape("M-19,-99 Q-28,-97 -25,-81 L-20,-68 L-12,-68 L-8,-94 Z","#6e5844",ink,1.55);
  shape("M-23,-89 L-15,-89 L-13,-75 L-22,-75 Z","#8d6f52","#493f35",1.0);
  const lean=pose.lean*7;
  g.save();g.translate(lean,0);
  shape("M-12,-102 Q1,-107 12,-97 L13,-79 L15,-58 Q1,-52 -16,-58 L-16,-80 Z","#73805b",ink,1.85);
  shape("M-13,-100 L-5,-101 L-6,-66 L-12,-57 L-16,-60 L-16,-81 Z","#505e44",null);
  shape("M-9,-104 L-2,-97 L7,-102 L11,-98 L7,-91 L1,-95 L-4,-91 L-11,-99 Z","#a5a47a",ink,1.1);
  shape("M0,-95 L1,-61 M5,-84 L11,-84 L11,-75 L5,-75 Z",null,"#465642",1.05);
  g.restore();
  arm([x0+2,rise+1],[(hand[0]-x)/u,(hand[1]-y)/u],true);
  arm([x0-8,rise+5],[x0+7,-73+pose.lean*2],false);
  look(x0+2,-117+pose.lean*2,pose.tilt,pose.blink,pose.shocked);
  return [left,top,canvas.toDataURL("image/png").split(",")[1]];
}
