// Original whole-pose drawing for the Pilatus cabin. The seat and boots are scene anchors.
globalThis.paintPassenger = (() => {
const figureCanvas = document.createElement('canvas');
const brush = figureCanvas.getContext('2d');
const svgPath = document.createElementNS('http://www.w3.org/2000/svg', 'path');
const lineInk = '#292b2b';
const lightSkin = '#d29973';
const skin = '#b97957';
const deepSkin = '#935a49';
const gold = '#ca944c';
const goldShade = '#986733';
const goldLight = '#e1ae62';
const burgundy = '#6c414a';
const hair = '#a69f96';
const hairShade = '#777575';
const silver = '#ded8c9';
const cloth = '#596e6c';
const deepCloth = '#3a5354';

function paintMark(name, path, fill, edge = lineInk, width = 1.5) {
  if (fill) {
    brush.fillStyle = fill;
    brush.fill(new Path2D(path));
  }
  if (!edge) return;
  const strokes = path.trim().split(/(?=[Mm])/).filter(Boolean).map((part, i) => {
    svgPath.setAttribute('d', part);
    const length = svgPath.getTotalLength();
    const close = /z$/i.test(part);
    const count = Math.max(4, Math.ceil(length / 1.4));
    const points = Array.from({length: count + Number(!close)}, (_, j) => {
      const point = svgPath.getPointAtLength(length * j / count);
      return [point.x, point.y];
    });
    return {id:`${name}/${i}`,points,close,corner:.55,color:edge,width,
      pressure:close ? [[0,.83],[.31,1],[.66,.69],[.90,1],[1,.83]]
        : [[0,.32],[.15,.83],[.55,1],[.83,.73],[1,.27]]};
  });
  drawCel(brush, compileCel({strokes}, {id:'pilatus-silver-haired-passenger-01'}), {material:'ink'});
}

function hikingBoot(x, y, far) {
  const m = paintMark;
  brush.save(); brush.translate(x,y); brush.rotate(far ? -.08 : .055);
  m(`boot/${far}/body`,'M-8,-19 Q-2,-21 5,-19 L8,-12 Q12,-9 18,-8 Q21,-7 22,-3 L20,0 L-12,0 Q-15,-3 -12,-8 Z',far?'#58494b':'#6b5551',lineInk,1.9);
  m(`boot/${far}/sole`,'M-13,-4 Q0,-2 22,-4 L22,0 Q19,3 17,3 L-12,3 L-14,1 Z','#333336',lineInk,1.1);
  m(`boot/${far}/laces`,'M2,-15 L7,-13 M4,-12 L10,-10 M5,-9 L13,-8',null,'#d0a78a',1.2);
  m(`boot/${far}/crease`,'M-10,-8 Q-8,-11 -8,-15 M12,-5 Q15,-6 19,-5',null,'#a08072',1.0);
  brush.restore();
}

function paintPassenger(width,height,anchors) {
  figureCanvas.width=width; figureCanvas.height=height;
  const [left,right] = anchors.feet;
  const origin = [(left[0]+right[0])/2,(left[1]+right[1])/2];
  const scale = (right[0]-left[0])/28;
  const pin = p => [(p[0]-origin[0])/scale,(p[1]-origin[1])/scale];
  brush.setTransform(scale,0,0,scale,...origin);
  const m = paintMark;

  // Far leg bends back, while the nearer leg carries the weight.
  m('trouser/far-outline','M-20,-102 Q-10,-104 1,-96 L-6,-64 Q-15,-49 -12,-17 L-23,-16 Q-28,-43 -25,-52 L-22,-72 Z',deepCloth,lineInk,1.9);
  m('trouser/far-light','M-21,-73 Q-17,-73 -15,-70 L-22,-54 Q-23,-39 -20,-22 L-23,-21 Q-27,-43 -24,-52 Z',cloth,null);
  m('trouser/near-outline','M-2,-104 Q11,-108 25,-100 Q30,-79 23,-59 L23,-20 Q14,-16 5,-20 L3,-48 Q-2,-61 -3,-79 Z',cloth,lineInk,2.0);
  m('trouser/outer-plane','M14,-100 L24,-98 Q28,-79 21,-60 L20,-25 L14,-21 L14,-58 Q19,-82 14,-100 Z','#778782',null);
  m('trouser/creases','M1,-61 Q8,-56 16,-57 M4,-53 Q8,-50 14,-50 M6,-25 Q10,-23 15,-24',null,deepCloth,1.12);
  hikingBoot(...pin(left),true); hikingBoot(...pin(right),false);

  // Far sleeve joins the hand at the seat corner.
  const [hx,hy]=pin(anchors.hand);
  const gripPath=`M-16,-159 Q-26,-164 -32,-151 L${hx+9},${hy-6} L${hx+6},${hy+4} Q-25,-135 -22,-140 L-12,-151 Z`;
  m('sleeve/far',gripPath,goldShade,lineInk,1.8);
  brush.save(); brush.translate(hx,hy); brush.rotate(-.12);
  m('hand/seat-grip','M10,-4 Q7,-6 3,-5 L-6,-5 Q-10,-3 -9,0 L-8,2 Q-9,5 -6,6 L-4,5 Q-4,8 -1,7 L2,3 L5,1 L10,3 Z',skin,lineInk,1.38);
  m('hand/thumb-and-knuckles','M-8,1 Q-6,1 -4,-1 M-6,5 L-3,2 M-2,4 L1,1 M1,-3 Q4,-4 6,-2',null,deepSkin,.87);
  brush.restore();

  m('coat/outline','M-22,-156 Q-15,-167 -2,-167 L16,-163 Q26,-161 28,-148 L26,-125 Q25,-112 32,-99 Q23,-89 3,-90 L-24,-96 Q-28,-107 -24,-126 L-25,-146 Z',gold,lineInk,2.05);
  m('coat/shaded-panel','M-23,-151 Q-18,-153 -12,-147 Q-13,-137 -12,-123 L-16,-103 Q-12,-97 -6,-94 L-23,-97 Q-27,-108 -24,-126 Z',goldShade,null);
  m('coat/wind-flap','M11,-157 Q21,-155 22,-148 L20,-121 Q20,-108 25,-98 L30,-100 Q25,-112 25,-128 L27,-146 Q24,-157 16,-159 Z',goldLight,null);
  m('coat/placket-and-hem','M8,-151 Q7,-134 8,-121 L14,-95 M-20,-101 Q-9,-99 -3,-99 M20,-98 L25,-100',null,'#89572f',1.15);
  m('coat/pocket-rows','M-10,-122 L-1,-122 L-1,-112 Q-4,-110 -9,-111 Z M13,-118 L23,-121 L24,-113 L15,-110 Z','#af783d', '#84582f',.92);
  m('coat/collar','M-16,-160 L-9,-168 L7,-168 L15,-163 L17,-155 L8,-156 L2,-150 L-6,-156 L-15,-153 Z',goldLight,lineInk,1.31);
  m('scarf/wrap','M-11,-168 Q-5,-174 8,-173 L13,-165 L10,-156 Q5,-153 -5,-157 L-11,-162 Z',burgundy,lineInk,1.45);
  m('scarf/fold','M-8,-165 Q2,-162 10,-168 M-6,-161 Q3,-159 9,-164',null,'#a77976',1.22);

  // The cross-body bag breaks the coat silhouette at the hip.
  m('satchel/strap','M-17,-162 L-12,-163 Q-2,-134 22,-117 L19,-111 Q-3,-129 -17,-162 Z','#3f5c54',lineInk,1.2);
  m('satchel/strap-stitch','M-14,-158 Q1,-132 19,-116',null,'#7b9380',.96);
  m('satchel/body','M13,-117 Q25,-121 35,-115 L38,-97 Q36,-91 21,-91 Q12,-92 12,-100 Z','#495c55',lineInk,1.8);
  m('satchel/flap','M14,-116 Q24,-119 34,-114 L35,-105 Q28,-101 15,-105 Z','#728071',lineInk,1.15);
  m('satchel/buckle','M25,-107 L29,-106 L29,-102 L25,-102 Z','#d9b379',lineInk,.8);

  m('sleeve/near-continuous','M-14,-155 Q-7,-156 -5,-149 L-8,-132 Q-6,-124 5,-124 L14,-123 L16,-115 Q12,-111 1,-112 Q-14,-111 -19,-122 Q-22,-126 -21,-137 L-20,-148 Q-19,-153 -14,-155 Z',gold,lineInk,1.9);
  m('sleeve/near-shade','M-19,-145 Q-16,-138 -16,-130 Q-16,-118 -4,-116 L13,-117 L14,-114 L1,-113 Q-14,-112 -18,-122 Q-21,-129 -19,-145 Z',goldShade,null);
  m('sleeve/crease-and-cuff','M-16,-131 Q-15,-124 -12,-121 M-14,-131 Q-13,-127 -11,-126 M10,-123 L13,-115',null,'#81552e',1.13);
  m('hand/bag-strap','M13,-122 Q15,-127 20,-127 Q24,-125 27,-122 Q29,-120 27,-118 Q27,-115 24,-114 L21,-115 Q18,-113 15,-115 Z',skin,lineInk,1.32);
  m('hand/bag-knuckles','M20,-123 Q23,-122 25,-120 M22,-120 L26,-118',null,deepSkin,.90);

  // This angle shows the far lens, two separate brows, and the near ear.
  m('neck','M-5,-180 L9,-179 L12,-167 Q6,-162 -4,-165 L-9,-169 Z',deepSkin,lineInk,1.36);
  m('hair/back-volume','M-18,-218 Q-24,-220 -29,-212 Q-35,-207 -32,-200 Q-37,-194 -32,-187 Q-34,-178 -27,-175 Q-23,-165 -13,-170 L-7,-177 Q-14,-183 -11,-195 L5,-213 L0,-225 Q-9,-229 -18,-218 Z',hairShade,lineInk,1.85);
  m('face/outline','M-19,-207 Q-15,-220 -1,-220 Q11,-222 18,-213 L22,-206 L22,-201 Q25,-199 28,-194 Q30,-190 25,-188 L21,-187 L19,-181 Q17,-175 9,-173 Q-2,-174 -10,-180 Q-17,-184 -19,-192 Z',skin,lineInk,1.95);
  m('face/light','M-3,-215 Q11,-217 17,-209 L20,-202 L20,-198 L26,-192 L21,-190 L17,-188 L18,-184 Q14,-177 8,-176 L-2,-179 L2,-185 L4,-193 L7,-199 Q4,-208 -3,-215 Z',lightSkin,null);
  m('face/cheek-plane','M-17,-201 Q-13,-197 -10,-198 L-6,-189 Q-3,-184 5,-176 L0,-176 L-11,-182 Q-15,-185 -17,-192 Z',deepSkin,null);
  m('ear/body','M-17,-199 Q-23,-201 -23,-194 Q-23,-187 -18,-187 Q-15,-188 -14,-192 Z',skin,lineInk,1.2);
  m('ear/curve','M-21,-194 Q-20,-197 -17,-194 Q-19,-193 -18,-191',null,deepSkin,1.0);
  m('ear/earring','M-20,-189 Q-22,-186 -19,-184 Q-16,-185 -17,-187',null,'#e6bc7c',1.35);

  m('hair/front-volume','M-26,-207 Q-29,-210 -27,-215 Q-25,-224 -17,-225 Q-15,-231 -8,-229 Q-3,-233 4,-229 Q15,-231 20,-225 Q27,-225 28,-219 Q28,-214 24,-211 Q21,-209 17,-213 Q12,-210 7,-214 Q4,-217 2,-217 Q-2,-211 -9,-211 Q-12,-205 -17,-206 L-17,-200 L-22,-201 Z',hair,lineInk,1.9);
  m('hair/crown-highlight','M-22,-217 Q-18,-224 -13,-222 Q-10,-229 -4,-227 Q0,-230 5,-226 Q13,-228 18,-222 Q23,-223 25,-219 Q22,-215 18,-218 Q12,-216 7,-222 Q1,-216 -5,-218 Q-10,-214 -16,-214 L-20,-209 Z',silver,null);
  m('hair/gesture','M-23,-215 Q-17,-219 -16,-223 M-12,-217 Q-9,-221 -7,-226 M-2,-221 Q0,-224 4,-225 M8,-223 Q12,-220 16,-220 M-29,-204 Q-32,-200 -29,-195 M-27,-190 Q-28,-185 -24,-183',null,hairShade,1.12);

  m('face/far-brow','M17,-206 Q19,-208 22,-206',null,'#50433e',1.23);
  m('face/near-brow','M-2,-205 Q4,-209 10,-206',null,'#50433e',1.65);
  m('eye/near-almond','M-1,-199 Q4,-203 10,-200 Q10,-197 6,-196 Q2,-196 -1,-199 Z','#f4e3c3',lineInk,.88);
  m('eye/near-iris','M6,-201 Q9,-201 9,-198 Q7,-196 5,-198 Q5,-200 6,-201 Z','#2b352e',null);
  m('eye/near-glint','M7.2,-200.5 L8.0,-200.1',null,'#fff1dd',1.0);
  m('eye/far-visible','M18,-201 Q20,-203 23,-202 L23,-199 Q21,-198 18,-200 Z','#f4e3c3',lineInk,.75);
  m('eye/far-iris','M21,-202 Q23,-202 23,-200 L21,-199 Z','#2b352e',null);
  m('glasses/near-rim','M-5,-202 Q-2,-206 7,-205 Q13,-205 13,-200 Q13,-194 7,-193 Q0,-192 -3,-195 Z',null,'#704d36',1.48);
  m('glasses/far-rim','M16,-202 Q18,-205 24,-205 Q27,-204 26,-200 Q25,-197 21,-197 Q17,-197 16,-202 Z',null,'#704d36',1.32);
  m('glasses/bridge-and-temple','M13,-201 Q14,-203 16,-202 M-5,-201 L-18,-198',null,'#704d36',1.22);
  m('face/small-lines','M3,-192 Q7,-192 10,-194 M0,-189 L3,-189 M12,-184 Q15,-183 20,-185 M14,-179 Q17,-180 18,-181',null,'#69483c',1.2);
  return [0,0,figureCanvas.toDataURL('image/png').split(',')[1]];
}
return paintPassenger;
})();
