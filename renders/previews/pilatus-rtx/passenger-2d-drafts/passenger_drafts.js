// Canvas 2D character studies. The frame, floor contacts, and seat are registered in Blender.
const canvas = document.createElement('canvas');
const g = canvas.getContext('2d');

const styles = {
  A: {ink:'#26312e', line:1.6, skin:'#ca9274', light:'#e8ae8b', skinShade:'#a36753', hair:'#433732',
      cap:'#a85646', peak:'#673b35', jacket:'#778466', shade:'#4b6154', lit:'#a6ad83',
      pants:'#465458', pantsShade:'#303e45', boot:'#624936', r:0, cheek:0, lean:0},
  B: {ink:'#2e2b26', line:2.15, skin:'#e29b72', light:'#f5bc8c', skinShade:'#b46c53', hair:'#4a3430',
      cap:'#bf5b49', peak:'#793c36', jacket:'#858f5c', shade:'#596948', lit:'#bbc188',
      pants:'#536368', pantsShade:'#384950', boot:'#72523b', r:0.15, cheek:1, lean:2},
  C: {ink:'#202e32', line:2.45, skin:'#cb8f69', light:'#efb286', skinShade:'#975d49', hair:'#353034',
      cap:'#a64b42', peak:'#623239', jacket:'#647c70', shade:'#3c5551', lit:'#9cac83',
      pants:'#425468', pantsShade:'#293b49', boot:'#584335', r:-0.06, cheek:0, lean:1},
};

function shape(d, fill, edge, width) {
  const path = new Path2D(d);
  if (fill) { g.fillStyle = fill; g.fill(path); }
  if (edge) { g.strokeStyle = edge; g.lineWidth = width; g.stroke(path); }
}

function oval(x, y, rx, ry, color) {
  g.beginPath(); g.ellipse(x,y,rx,ry,0,0,Math.PI*2);
  g.fillStyle = color; g.fill();
}

function boot(x, y, s, far) {
  g.save(); g.translate(x,y);
  shape('M-8,-19 L2,-20 Q7,-17 8,-10 L15,-8 Q20,-7 19,-2 L16,1 L-12,1 Q-15,-2 -12,-7 Z',s.boot,s.ink,s.line);
  shape('M-13,-4 Q0,-1 18,-4 L19,-1 L16,2 L-12,2 L-14,0 Z',s.ink);
  shape('M-10,-14 Q-6,-16 -1,-15 L1,-10 L-6,-9 Z',far?'#8b725b':'#a07e61');
  shape('M3,-13 L7,-12 M4,-10 L10,-9 M7,-8 L12,-7',null,'#cfb28d',1.2);
  g.restore();
}

function grippingHand(x,y,s) {
  g.save(); g.translate(x,y); g.rotate(-.16);
  shape('M9,-3 Q5,-6 2,-6 L-3,-5 Q-9,-5 -10,-2 Q-10,0 -7,0 Q-10,2 -8,4 Q-6,5 -4,3 Q-7,7 -3,7 L1,4 Q0,9 3,7 L6,3 L11,2 Z',s.skin,s.ink,s.line*.76);
  shape('M-7,0 L-2,-1 M-4,3 L0,1 M1,4 L4,1',null,s.skinShade,.95);
  shape('M2,-5 Q-3,-4 -4,-2 L2,-2 L5,-1',null,s.light,1.1);
  g.restore();
}

function face(s, kind, fit, fitKind) {
  g.save(); g.translate(-4+fit.lean,-202 + (fitKind==='B'?1:0));
  g.scale(1+fit.r,1+fit.r); g.rotate(fitKind==='C'?-.07:.015);
  shape('M-7,16 L-7,34 Q0,40 10,32 L9,16 Z',s.skinShade,s.ink,s.line);
  const head = {
    A:'M-16,-14 Q-7,-26 7,-21 Q15,-19 17,-10 L18,-4 L26,2 Q26,4 21,6 L20,13 Q19,22 10,23 L0,21 L-10,15 L-15,4 Z',
    B:'M-18,-12 Q-13,-24 2,-23 Q16,-22 19,-10 L20,-4 Q25,-1 27,3 Q25,6 21,5 Q23,12 18,18 Q13,25 2,23 Q-12,22 -16,9 Q-20,2 -18,-12 Z',
    C:'M-17,-16 L-5,-23 Q8,-25 16,-17 L19,-6 L26,1 Q28,4 22,5 L20,15 L14,22 L2,23 L-11,16 L-16,6 Z',
  }[kind];
  shape(head,s.skin,s.ink,s.line);
  shape('M-14,-7 L-7,-12 L-4,2 L0,11 L7,19 L15,20 L10,22 L1,21 L-9,15 L-14,5 Z',s.skinShade);
  shape('M3,-17 Q13,-17 16,-9 L17,-3 L22,2 L17,4 L16,10 Q15,14 11,16 L6,15 L10,9 L8,4 L11,-2 Z',s.light);
  shape('M-18,-13 Q-13,-23 2,-24 L9,-18 L3,-13 L-6,-11 L-9,-2 L-13,4 L-16,2 Z',s.hair,s.ink,s.line*.8);
  shape('M-13,-1 Q-19,-4 -19,3 Q-18,10 -12,9 L-9,5 Q-9,1 -13,-1 Z',s.skin,s.ink,s.line*.72);
  shape('M-16,2 Q-12,0 -12,5 L-14,6',null,s.skinShade,1);
  const eye = kind==='B' ? 'M5,-4 Q10,-11 17,-5 Q18,-2 16,0 Q11,3 5,0 Z' : 'M5,-4 Q10,-8 17,-5 Q16,0 12,1 Q8,1 5,-2 Z';
  shape(eye,'#fff0d4',s.ink,s.line*.73);
  oval(kind==='B'?14.4:14,-3,kind==='B'?2.5:2,2.6,s.ink);
  oval(14.8,-3.9,.66,.70,'#fff4df');
  shape(kind==='C'?'M5,-10 L12,-11 L17,-9':'M5,-10 Q11,-13 17,-9',null,s.hair,kind==='C'?2.8:2.1);
  if (s.cheek) oval(4,6,3.9,2.0,'#cc795c');
  shape(kind==='B'?'M9,13 Q14,15 19,11':'M10,13 Q15,12 19,12',null,'#67473b',1.55);
  shape('M13,17 L16,16',null,s.skinShade,1);
  const crown = fitKind==='C' ? 'M-21,-15 L-21,-23 Q-18,-33 -8,-37 L7,-38 Q18,-36 21,-29 L22,-18 Z' : 'M-21,-16 Q-22,-32 -11,-37 Q4,-43 16,-34 Q20,-31 22,-18 Z';
  shape(crown,fit.cap,fit.ink,fit.line);
  shape('M-17,-30 Q-12,-38 -2,-38 Q-7,-31 -6,-20 L-17,-18 Z','#de8c6c');
  shape('M-3,-38 Q10,-33 10,-20 M-20,-20 Q-2,-24 18,-22',null,fit.peak,1.15);
  shape('M-23,-16 Q-5,-21 19,-21 Q31,-21 36,-17 Q34,-14 27,-14 L-18,-13 Z',fit.peak,fit.ink,fit.line*.86);
  shape('M-7,-16 Q11,-19 32,-17',null,'#d28466',1.2);
  g.restore();
}

function renderCharacter(width,height,_,pose) {
  const s = styles[pose.kind];
  canvas.width = width; canvas.height = height;
  const [a,b] = pose.feet;
  const origin = [(a[0]+b[0])/2,(a[1]+b[1])/2];
  const unit = (origin[1]-pose.cap[1])/242;
  const local = p => [(p[0]-origin[0])/unit,(p[1]-origin[1])/unit];
  const [hx,hy] = local(pose.hand);
  g.setTransform(unit,0,0,unit,...origin);
  g.lineCap='round'; g.lineJoin='round';

  shape('M-19,-94 L-1,-99 L-2,-68 L-8,-43 L-7,-17 L-22,-17 L-24,-43 Z',s.pantsShade,s.ink,s.line);
  shape('M-20,-89 L-13,-88 L-16,-43 L-14,-23 L-20,-22 L-22,-43 Z',s.pants);
  const frontLeg = pose.kind==='C' ? 'M-3,-99 L23,-98 L24,-59 L21,-18 L5,-18 L5,-47 L-3,-65 Z' : 'M-4,-97 Q9,-105 21,-97 L24,-70 Q25,-62 22,-50 L21,-18 L5,-18 L5,-46 L-2,-61 Z';
  shape(frontLeg,s.pants,s.ink,s.line);
  shape('M9,-96 L20,-94 L23,-70 L19,-52 L18,-24 L13,-22 L14,-61 Z','#657577');
  shape('M-17,-57 L-14,-49 M8,-57 Q13,-54 18,-56 M7,-21 L19,-21',null,s.pantsShade,1.25);
  boot(...local(a),s,true);
  boot(...local(b),s,false);

  const wristX=hx+7, wristY=hy-1;
  shape(`M-17,-163 Q-28,-168 -33,-155 L-39,-140 Q-42,-133 -35,-129 L${wristX},${wristY+4} L${wristX+1},${wristY-5} L-30,-139 L-24,-143 Z`,s.shade,s.ink,s.line);
  shape(`M-34,-139 Q-31,-144 -28,-150 M${wristX-4},${wristY-4} L${wristX-6},${wristY+4}`,null,s.lit,1.2);
  grippingHand(hx,hy,s);

  shape('M-24,-166 Q-38,-167 -39,-151 L-36,-124 Q-34,-115 -24,-115 L-16,-120 L-15,-161 Z','#725c46',s.ink,s.line);
  shape('M-34,-152 L-27,-151 L-26,-130 L-33,-130 Z','#9a7856',s.ink,1.1);
  const torso = {
    A:'M-19,-166 L-8,-174 L7,-174 Q17,-172 23,-160 L24,-130 L28,-99 Q12,-92 -23,-98 L-24,-131 Z',
    B:'M-20,-167 Q-12,-174 2,-175 Q18,-175 24,-161 Q27,-144 22,-129 Q28,-111 25,-98 Q4,-90 -22,-98 Q-27,-128 -20,-167 Z',
    C:'M-20,-166 L-8,-174 L11,-174 L25,-162 L25,-128 L29,-100 L18,-94 L-24,-100 L-25,-130 Z',
  }[pose.kind];
  shape(torso,s.jacket,s.ink,s.line);
  shape('M-18,-165 L-10,-166 L-12,-143 L-12,-120 L-8,-96 L-22,-99 L-24,-130 Z',s.shade);
  shape('M-10,-174 Q-1,-169 9,-175 L14,-168 L11,-160 L4,-163 L-2,-158 L-15,-165 Z',s.lit,s.ink,s.line*.76);
  shape('M3,-161 L4,-105 M-12,-124 L-4,-124 L-4,-115 L-12,-115 M11,-125 L21,-125 L22,-115 L12,-114 Z',null,s.shade,1.35);
  if(pose.kind==='C') shape('M-23,-105 L26,-104 L28,-100 L18,-96 L-23,-101 Z','#ad714c');
  shape('M-17,-164 Q-11,-168 -5,-162 Q0,-156 0,-147 L-4,-130 Q6,-127 16,-130 L18,-121 L0,-116 Q-10,-115 -15,-121 Q-19,-124 -19,-133 L-20,-148 Z',s.jacket,s.ink,s.line);
  shape('M-16,-160 Q-10,-161 -7,-156 L-11,-141 Q-13,-131 -11,-126 Q-3,-122 11,-125 L12,-122 L0,-118 Q-12,-117 -16,-126 L-18,-143 Z',s.shade);
  shape('M-11,-159 Q-6,-156 -7,-149 M15,-130 L17,-121',null,s.lit,1.45);
  shape('M18,-128 Q22,-131 27,-130 Q30,-129 31,-125 L29,-121 Q26,-120 23,-122 L18,-122 Z',s.skin,s.ink,s.line*.8);
  shape('M24,-128 L28,-127 M26,-126 L29,-125',null,s.skinShade,.95);
  const faceKind = pose.faceKind ?? pose.kind;
  const faceStyle = {...styles[faceKind], skin:s.skin, light:s.light, skinShade:s.skinShade};
  face(faceStyle,faceKind,s,pose.kind);

  return [0,0,canvas.toDataURL('image/png').split(',')[1]];
}
