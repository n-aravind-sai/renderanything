// Preserve the approved fills and placement. Ink the contours with the repository's cel brush.
const approvedPassenger = renderCharacter;
const paintFill = shape;
const pathSampler = document.createElementNS('http://www.w3.org/2000/svg', 'path');

function outlineStrokes(data, color, width, label) {
  return data.trim().split(/(?=[Mm])/).filter(Boolean).map((part, i) => {
    pathSampler.setAttribute('d', part);
    const length = pathSampler.getTotalLength();
    const close = /z\s*$/i.test(part);
    const intervals = Math.max(3, Math.ceil(length / 1.6));
    const points = Array.from({length: intervals + Number(!close)}, (_, j) => {
      const p = pathSampler.getPointAtLength(length * j / intervals);
      return [p.x, p.y];
    });
    return {id: `${label}/${i}`, points, close, corner: .5, color,
      width: width * 1.16, opacity: 1,
      pressure: close ? [[0,.79],[.25,1],[.64,.76],[.88,1],[1,.79]]
        : [[0,.39],[.22,.93],[.57,1],[.84,.77],[1,.38]]};
  });
}

const detailPaths = [
  ['cap/crown-shade','M-10,-232 Q-14,-229 -15,-225 M-13,-233 Q-16,-230 -17,-226','#8d463e',.74],
  ['collar/canvas-fold','M-11,-162 Q-8,-159 -5,-159 M-11,-160 Q-8,-157 -6,-157','#4b6154',.71],
  ['sleeve/elbow-crease','M-13,-127 Q-12,-123 -8,-122 M-16,-126 Q-15,-122 -12,-121','#44574c',.77],
  ['jacket/hem-stitch','M-7,-102 Q0,-101 8,-101 M11,-101 L16,-102','#afd0a0',.63],
  ['trousers/near-knee','M10,-52 Q15,-50 18,-52 M11,-49 Q13,-48 16,-49','#303e45',.80],
  ['trousers/far-cuff','M-21,-26 L-17,-25 M-21,-23 L-17,-22','#838d83',.67],
];

function renderInkedPassenger(width, height, scale, pose) {
  let nextContour = 0;
  shape = (path, fill, edge, line) => {
    if (fill) paintFill(path, fill);
    if (edge) {
      const strokes = outlineStrokes(path, edge, line, `contour/${++nextContour}`);
      drawCel(g, compileCel({strokes}, {id:'pilatus-seat-brace'}), {material:'ink'});
    }
  };
  try {
    approvedPassenger(width, height, scale, pose);
    const details = detailPaths.flatMap(([id,path,color,line]) => outlineStrokes(path,color,line,id));
    drawCel(g, compileCel({strokes:details}, {id:'pilatus-seat-brace/details'}), {material:'ink'});
    return [0,0,canvas.toDataURL('image/png').split(',')[1]];
  } finally {
    shape = paintFill;
  }
}
