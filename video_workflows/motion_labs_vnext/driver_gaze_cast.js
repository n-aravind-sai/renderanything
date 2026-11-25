// The road and cockpit are 3D. This canvas contains the cast and their anchored hands.
const canvas = document.createElement("canvas");
const context = canvas.getContext("2d");
const ink = "#241f28";
const trim = {
  sheriff: {skin:"#b67d64",lit:"#dfaa87",shade:"#8f5749",shirt:"#6c775e",light:"#98a17d",dark:"#464f48",hair:"#43343a"},
  worker: {skin:"#8e5648",lit:"#c88663",shade:"#693d37",shirt:"#b56748",light:"#ea9661",dark:"#763d3e",hair:"#392d34"},
  tow: {skin:"#c19779",lit:"#e7bb94",shade:"#926852",shirt:"#535b75",light:"#797f9c",dark:"#393e57",hair:"#57403c"},
};

function path(points,fill,edge=ink,width=1.5) {
  const drawing=new Path2D(points);
  if(fill){context.fillStyle=fill;context.fill(drawing);}
  if(edge){context.strokeStyle=edge;context.lineWidth=width;context.stroke(drawing);}
}
function ellipse(x,y,rx,ry,fill,edge=ink,width=1.4) {
  context.beginPath();
  context.ellipse(x,y,rx,ry,0,0,Math.PI*2);
  context.fillStyle=fill;
  context.fill();
  if(edge){context.strokeStyle=edge;context.lineWidth=width;context.stroke();}
}
function line(points,color,width) {
  path("M"+points.map(point=>point.join(",")).join(" L"),null,color,width);
}

function eye(x,y,gaze,blink,wide,down) {
  context.save();
  context.translate(x,y);
  if(blink){path("M-6,0 Q-1,2 6,0",null,ink,1.35);context.restore();return;}
  const aperture = wide ? "M-6,0 Q-2,-5 4,-3 L7,-1 Q3,4 -2,3 Z" : "M-6,0 Q-2,-3.4 3,-2.5 L7,-.5 Q2,3 -2,2.6 Z";
  const lid = new Path2D(aperture);
  path(aperture,"#f3e2d0",ink,1.05);
  context.save();
  context.clip(lid);
  ellipse(1+gaze*3.4,-.35+down,2.3,2.9,"#464739",null);
  ellipse(1.2+gaze*3.4,-.45+down,1.17,1.63,ink,null);
  ellipse(1.5+gaze*3.4,-1.30+down,.43,.55,"#feefdc",null);
  context.restore();
  context.restore();
}

function face(x,y,pose,t) {
  context.save();
  context.translate(x,y);
  context.rotate(pose.tilt||0);
  const glance=pose.gaze||0;
  const turn=glance*2.25;
  const alarm=pose.alarm||0;
  path("M-10,12 L-11,30 Q1,37 15,25 L12,12 Z",t.skin);
  path("M-9,17 Q3,24 13,17 L10,29 Q0,33 -8,27 Z",t.shade,null);
  path("M-17,-18 Q-12,-27 4,-25 Q18,-24 20,-16 L21,-8 L24,-1 L23,8 L19,16 Q14,22 3,22 Q-7,21 -13,14 L-19,7 L-19,-7 Z",t.skin,ink,1.9);
  path("M0,-17 Q10,-19 16,-13 L18,-7 L21,0 L18,4 L16,14 Q13,17 10,18 Q16,8 11,5 L7,3 L10,-7 Q7,-12 0,-17 Z",t.lit,null);
  path("M-18,-17 Q-16,-26 2,-28 Q18,-28 20,-17 L12,-19 Q5,-14 -8,-15 L-12,-5 L-15,0 L-19,-3 Z",t.hair,ink,1.35);
  ellipse(-16,.3,4.8,6.5,t.lit,ink,1.35);
  path("M-17,-1 Q-15,-3 -14,2 L-15,4",null,t.shade,1.05);
  path("M-12,7 Q-7,15 -1,18 Q9,24 18,15 Q15,22 5,22 Q-8,21 -13,12 Z",t.shade,null);
  path("M-9,-8 Q-4,"+(-10-2*alarm)+" 1,-8 M8,-8 Q13,"+(-11-3*alarm)+" 18,-7",null,t.hair,2.35);
  eye(-4+turn,-3,glance,pose.blink,alarm>.3,alarm*1.85);
  eye(12.9+turn*.52,-3,glance,pose.blink,alarm>.3,alarm*1.85);
  path("M"+(5+turn)+",-5 Q"+(7+turn)+",-1 "+(9+turn)+",2 L"+(5+turn)+",4",null,t.shade,1.4);
  if(pose.kind==="sheriff"){
    path("M-2,8 Q1,4 5,7 Q9,5 15,8 L17,11 Q12,13 7,10 Q2,12 -3,11 Z",t.hair,ink,1.02);
  }
  path(alarm>.25?"M0,14 Q8,10 15,13 L14,15 Q5,18 0,14 Z":"M0,14 Q6,15 13,13",alarm>.25?t.shade:null,"#664741",1.2);
  path("M4,18 L10,18",null,t.lit,.95);
  if(pose.kind==="sheriff"){
    path("M-21,-21 L-14,-34 Q-12,-38 1,-36 Q12,-38 18,-33 L24,-20 Z","#535546",ink,1.65);
    path("M-24,-20 Q-9,-22 21,-22 Q30,-20 31,-17 Q22,-12 -2,-16 Q-19,-16 -24,-20 Z","#343c33",ink,1.45);
    path("M-16,-24 Q3,-22 20,-25",null,"#b58b52",1.6);
    path("M3,-31 L9,-31 L10,-27 L6,-24 L2,-27 Z","#c7a367","#6e5847",.68);
  } else if(pose.kind==="tow"){
    path("M-20,-19 L-15,-29 Q-5,-38 11,-33 Q17,-32 20,-20 L31,-16 Q20,-14 3,-18 Z","#984f3d",ink,1.5);
    path("M-13,-29 Q-3,-33 10,-30 M-16,-23 Q-8,-24 -1,-24",null,"#d38465",1.2);
  } else {
    path("M-23,-20 Q-20,-36 -3,-37 Q15,-40 22,-25 L27,-20 Q4,-14 -23,-20 Z","#d59252",ink,1.5);
    path("M-17,-23 Q-12,-34 1,-34 M4,-36 Q11,-33 15,-25 M-22,-20 Q-2,-16 25,-20",null,"#f0bd7a",1.3);
  }
  context.restore();
}

function arm(shoulder,hand,t,near) {
  const [sx,sy]=shoulder;
  const [hx,hy]=hand;
  const dx=hx-sx,dy=hy-sy;
  const distance=Math.max(.1,Math.hypot(dx,dy));
  const reach=Math.sqrt(Math.max(0,32*32-distance*distance/4));
  const side=dx<0?-1:1;
  const elbow=[(sx+hx)/2-dy/distance*reach*side,(sy+hy)/2+dx/distance*reach*side];
  const sleeve=[elbow[0]+.33*(hx-elbow[0]),elbow[1]+.33*(hy-elbow[1])];
  line([shoulder,elbow,sleeve],ink,15.5);
  line([shoulder,elbow,sleeve],near?t.shirt:t.dark,12.1);
  line([sleeve,hand],ink,10.6);
  line([sleeve,hand],near?t.skin:t.shade,7.1);
  line([[sleeve[0]-1,sleeve[1]],[hx,hy-.8]],near?t.lit:t.skin,1.1);
  context.save();
  context.translate(hx,hy);
  context.rotate(Math.atan2(hy-elbow[1],hx-elbow[0]));
  path("M-5,-4 Q-1,-6 3,-4 L6,-2 L7,2 Q6,5 0,5 L-6,3 Z",near?t.skin:t.shade,ink,1.1);
  path("M0,-3 L4,-2 M2,0 L5,1 M1,2 L5,3",null,near?t.lit:t.skin,.76);
  context.restore();
}

function uniform(x,y,pose,t) {
  context.save();
  context.translate(x,y);
  path("M-9,24 L-19,29 Q-27,37 -27,55 L-21,85 Q-6,94 25,81 L28,52 Q27,34 15,27 L11,23 Z",t.shirt,ink,1.8);
  path("M-23,39 L-16,35 L-14,75 L-9,86 L-21,84 L-25,55 Z",t.dark,null);
  path("M-11,25 L-1,34 L11,25 L17,30 L12,39 L4,36 L-3,43 L-13,32 Z",t.light,ink,1.05);
  path("M4,38 L5,79 M14,47 L24,46 L23,55 L16,58 L11,54 Z M-13,50 L-5,50 L-6,59 L-14,59 Z",null,t.dark,1.4);
  if(pose.kind==="sheriff"){
    path("M16,41 L18,46 L23,47 L19,50 L20,55 L16,52 L12,55 L13,50 L9,47 L14,46 Z","#ccab70","#685a46",.85);
    path("M-17,48 L-9,48",null,"#d5bd90",1.1);
  } else if (pose.kind==="worker"){
    path("M-21,33 L-14,30 L-8,66 L-13,73 Z M16,29 L22,34 L16,73 L10,67 Z","#d8a768",null);
  } else {
    path("M-19,44 L-7,44 M13,59 L23,57",null,"#ab9a86",1.05);
  }
  context.restore();
}

function standing(pose,t,hands) {
  const lean=pose.lean||0;
  const hip=[-3+14*lean,-61+14*lean];
  const head=[-3+28*lean,-118+22*lean];
  const leg=[[[hip[0]-8,hip[1]],[-13+6*lean,-34],[-17,-7]],
             [[hip[0]+8,hip[1]+2],[8+13*lean,-31],[9,-7]]];
  for(let i=0;i<2;i++){
    const points=leg[i];
    const [x,y]=points[2];
    line(points,ink,17);
    line(points,i?"#434759":"#383a4c",13);
    line(points.map(([a,b])=>[a-1,b-1]),i?"#6b6e7c":"#5d5d68",1.3);
    path("M"+(x-7)+","+y+" l13,-2 l5,5 l7,2 l2,5 l-26,0 Z","#55453e",ink,1.2);
    line([[x-5,3],[x+16,3]],"#333138",2.8);
  }
  context.save();
  context.translate(...head);
  context.scale(.79,.79);
  uniform(-3,-1,pose,t);
  context.restore();
  arm([head[0]+16,head[1]+31],hands[1],t,false);
  arm([head[0]-12,head[1]+31],hands[0],t,true);
  context.save();
  context.translate(...head);
  context.scale(.79,.79);
  face(0,0,pose,t);
  context.restore();
}

function seated(pose,t,hands) {
  uniform(-3,0,pose,t);
  arm([11,37],hands[1],t,false);
  arm([-16,39],hands[0],t,true);
  face(pose.gaze*1.5,0,pose,t);
}

function renderCharacter(width,height,scale,pose) {
  const [x,y]=pose.origin;
  const size=pose.unit;
  const spread=pose.stand?[-54,-172,65,12]:[-54,-50,58,111];
  const left=Math.max(0,Math.floor(Math.min(x+spread[0]*size,...pose.hands.map(h=>h[0]-12*size))));
  const top=Math.max(0,Math.floor(Math.min(y+spread[1]*size,...pose.hands.map(h=>h[1]-11*size))));
  const right=Math.min(width,Math.ceil(Math.max(x+spread[2]*size,...pose.hands.map(h=>h[0]+12*size))));
  const bottom=Math.min(height,Math.ceil(Math.max(y+spread[3]*size,...pose.hands.map(h=>h[1]+13*size))));
  if(right<=left||bottom<=top) return [0,0,"iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNgYAAAAAMAASsJTYQAAAAASUVORK5CYII="];
  canvas.width=right-left;canvas.height=bottom-top;
  context.setTransform(size,0,0,size,x-left,y-top);
  context.lineJoin="round";context.lineCap="round";
  const hands=pose.hands.map(([a,b])=>[(a-x)/size,(b-y)/size]);
  (pose.stand?standing:seated)(pose,trim[pose.kind],hands);
  return [left,top,canvas.toDataURL("image/png").split(",")[1]];
}
