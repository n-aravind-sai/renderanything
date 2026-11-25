// Canvas character for the independent roadside shot.
const canvas = document.createElement("canvas");
canvas.width = canvas.height = 300;
const c = canvas.getContext("2d");
function trace(d, fill, stroke="#262723", width=2) {
  const p = new Path2D(d);
  if (fill) { c.fillStyle=fill; c.fill(p); }
  if (stroke) { c.lineWidth=width; c.strokeStyle=stroke; c.stroke(p); }
}
function dot(x,y,w,h,fill) {
  c.beginPath(); c.ellipse(x,y,w,h,0,0,Math.PI*2);
  c.fillStyle=fill; c.fill();
}
function actor(frame) {
  c.setTransform(1,0,0,1,0,0);
  c.clearRect(0,0,300,300);
  c.setTransform(3,0,0,3,0,0);
  c.lineJoin="round";
  c.lineCap="round";
  const moment=Math.max(0,(frame-26)/30);
  const lean=Math.exp(-moment*4)*Math.sin(moment*12)*.15;
  c.save();
  c.translate(39,78);
  c.rotate(-.23+lean);
  trace("M7,-5 Q18,-9 29,-5 L40,11 L48,10",null,"#272924",2.25);
  trace("M6,-9 Q17,-14 26,-9 L36,5 L42,5",null,"#33352c",2.15);
  trace("M-13,-34 Q-23,-23 -27,-9 L-26,-4",null,"#2d3026",2);
  trace("M-12,-44 Q-5,-48 5,-40 L14,-15 Q15,-6 6,-4 L-7,-4 Q-14,-6 -15,-15 L-17,-31 Z","#149d96");
  trace("M-13,-33 Q-16,-21 -11,-11 Q-7,-7 0,-8 L9,-12 L10,-5 L-7,-3 Q-13,-6 -15,-13 Z","#087d7c",null);
  trace("M-13,-33 L-8,-20 Q-7,-12 -2,-10",null,"#2a3a31",1.6);
  dot(-1,-9,2.7,2.3,"#dd665a");
  for(let i=0;i<4;i++) dot(5+i*.88,-32+i*5.4,.77,.84,"#39514a");
  c.translate(-2,-48);
  c.rotate(.20-.5*lean);
  trace("M-18,-7 Q-18,-19 -8,-24 Q3,-27 13,-19 Q19,-14 18,-2 Q16,11 7,15 Q1,19 -8,13 Q-16,10 -18,-7 Z","#fff6ea","#262723",2.2);
  trace("M-16,-5 Q-19,-9 -18,-16 Q-21,-20 -14,-23 Q-1,-30 13,-24 Q19,-22 17,-13 L14,-7 Q0,-10 -16,-5 Z","#fff1df","#382f2b",2);
  trace("M-17,-11 Q-7,-18 4,-15 L18,-13 L17,-10 L5,-11 Q-7,-13 -17,-8 Z","#a34036","#5d382c",.8);
  trace("M-15,-16 Q-11,-22 -6,-23 M-11,-22 Q-9,-24 -5,-24 M9,-23 L11,-18",null,"#ab7b6a",.8);
  trace("M-16,-5 Q-19,0 -16,2 L-13,2",null,"#705345",1.1);
  const brows=(frame>=28&&frame<41)?2.8:0.8;
  trace("M-9,"+(-2-brows)+" L-3,-4 M4,-4 L10,"+(-3-brows),null,"#252824",1.8);
  dot(-6,-.8,1.75,2.0,"#222822");
  dot(7,-.85,1.7,2.0,"#222822");
  trace("M-2,3 Q0,1 1,3",null,"#9a7967",.76);
  if(frame>=28&&frame<=39) dot(.7,8.8,1.7,2.8,"#292720");
  else trace("M-.5,7 Q3,6 5,8",null,"#232824",1.4);
  c.restore();
  return canvas.toDataURL("image/png").split(",")[1];
}
