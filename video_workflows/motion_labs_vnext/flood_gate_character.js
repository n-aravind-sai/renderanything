// Canvas 2D character drawings in the scene's coordinate system.
const canvas = document.createElement('canvas');
const ctx = canvas.getContext('2d');
const ink = '#233438';
const mix = (a, b, t) => a.map((value, index) => value + (b[index] - value) * t);
const palettes = {
  maya: {
    coat: '#ce6036', light: '#f08b51', shade: '#9a4839', tape: '#ffe0a1',
    skin: '#a8644b', glow: '#cf8a66', skinShade: '#794439', hair: '#3b2630',
    helmet: '#e7eeea', brim: '#c3d4d5', helmetShade: '#92aeb3', eyes: '#4d312c',
    trousers: '#414f64', seam: '#688096',
  },
  cole: {
    coat: '#368b7d', light: '#62bba5', shade: '#255f62', tape: '#f5d590',
    skin: '#c28763', glow: '#e0a67c', skinShade: '#96624c', hair: '#50372d',
    helmet: '#efb53b', brim: '#f5c657', helmetShade: '#b98138', eyes: '#384042',
    trousers: '#405c69', seam: '#678891',
  },
  plumber: {
    coat: '#66547f', light: '#9780a9', shade: '#4e425f', tape: '#9aced0',
    skin: '#aa694e', glow: '#d18b61', skinShade: '#79473c', hair: '#3b283d', eyes: '#563733',
    trousers: '#435863', seam: '#6b8790', bun: true,
  },
  mechanic: {
    coat: '#a76b4a', light: '#d29866', shade: '#784f45', tape: '#efd19a',
    skin: '#cc9474', glow: '#e8b491', skinShade: '#985e4f', hair: '#665046', eyes: '#454243',
    trousers: '#5c585e', seam: '#817c7b', cap: '#466c71',
  },
  traveler: {
    coat: '#6a8760', light: '#9bb37c', shade: '#476759', tape: '#d8c898',
    skin: '#d5a37d', glow: '#edc39a', skinShade: '#a97761', hair: '#755442', eyes: '#4a3d3b',
    trousers: '#645b66', seam: '#867e86', cap: '#9b555c',
  },
  driver: {
    coat: '#41688f', light: '#679bba', shade: '#324f6c', tape: '#a4c6c1',
    skin: '#895742', glow: '#bb7e59', skinShade: '#654238', hair: '#322a39', eyes: '#332c39',
    trousers: '#4d5868', seam: '#75838e', curls: true,
  },
};

function paint(path, fill, edge = null, width = 1) {
  const outline = new Path2D(path);
  if (fill) {
    ctx.fillStyle = fill;
    ctx.fill(outline);
  }
  if (edge) {
    ctx.strokeStyle = edge;
    ctx.lineWidth = width;
    ctx.stroke(outline);
  }
}

function shape(points, fill, edge = null, width = 1) {
  paint(`M${points.join(' L')} Z`, fill, edge, width);
}

function line(points, color, width = 1) {
  paint(`M${points.join(' L')}`, null, color, width);
}

function oval(x, y, rx, ry, fill) {
  ctx.beginPath();
  ctx.ellipse(x, y, rx, ry, 0, 0, Math.PI * 2);
  ctx.fillStyle = fill;
  ctx.fill();
}

function garment(a, b, c, widths, fill, highlight, shade) {
  const normal = (p, q) => {
    const dx = q[0] - p[0];
    const dy = q[1] - p[1];
    const length = Math.hypot(dx, dy);
    return [-dy / length, dx / length];
  };
  const points = [a, b, c];
  const first = normal(a, b);
  const last = normal(b, c);
  const middle = mix(first, last, .5);
  const magnitude = Math.max(.7, Math.hypot(...middle));
  const normals = [first, middle.map(value => value / magnitude), last];
  const side = sign => points.map((point, index) => point.map((value, axis) =>
    value + sign * normals[index][axis] * widths[index]));
  const face = side(1);
  const back = side(-1);
  const contour = (sidePoints) => `L${mix(sidePoints[0], sidePoints[1], .80)}
    Q${sidePoints[1]} ${mix(sidePoints[1], sidePoints[2], .20)} L${sidePoints[2]}`;
  paint(`M${face[0]} ${contour(face)} Q${c} ${back[2]} ${contour(back.slice().reverse())}
    Q${a} ${face[0]} Z`, fill, ink, 1.5);
  shape([...face.map((point, i) => mix(points[i], point, .76)), ...points.slice().reverse()], shade);
  paint(`M${mix(a, back[0], .65)} Q${mix(b, back[1], .65)} ${mix(c, back[2], .65)}`,
        null, highlight, .95);
}

function boot(near) {
  paint('M-6,-5 Q-2,-7 4,-5 L7,0 Q12,0 15,4 L15,6 Q6,8 -7,6 L-8,3 Z',
        near ? '#695247' : '#514644', ink, 1.4);
  paint('M-7,5 Q5,7 15,5 L15,7 Q5,9 -7,7 Z', '#24363b');
  paint('M3,-2 Q5,0 7,0 M7,2 L11,3', null, near ? '#b99375' : '#8b7263');
}

function jacket(pose, colors) {
  const [hx, hy] = pose.hip;
  const [sx, sy] = pose.shoulder;
  const direction = pose.foot_direction;
  ctx.save();
  ctx.translate(hx, hy);
  ctx.rotate(Math.atan2((sx - hx) * direction, hy - sy) * direction);
  ctx.scale(direction, 1);
  paint('M-15,-25 Q-13,-31 -6,-35 L3,-35 Q9,-34 11,-27 Q9,-14 13,-2 '
        + 'Q6,8 -12,6 Q-16,5 -16,-3 Z', colors.coat, ink, 1.8);
  paint('M-14,-23 Q-11,-28 -8,-27 L-10,4 L-13,3 Q-15,-6 -14,-23 Z', colors.shade);
  paint('M-8,-33 L-5,-27 L-1,-31 L4,-25 L5,-32 Q0,-36 -8,-33 Z', colors.light, ink, .9);
  paint('M6,-26 Q1,-14 8,2', null, colors.shade, 1.25);
  paint('M-15,-4 Q-5,1 11,-4 L12,0 Q-4,5 -15,1 Z', colors.tape);
  paint('M-13,-3 Q-4,0 6,-2', null, '#fff1c1', .8);
  paint('M-9,-19 Q-4,-18 0,-20 L-1,-13 L-8,-12 Z', colors.shade);
  paint('M-8,-18 L-1,-19', null, colors.light, .9);
  ctx.restore();
}

function technicianNeck(pose, colors) {
  const [x, y, headAngle] = pose.head;
  const [hx, hy] = pose.hip;
  const [sx, sy] = pose.shoulder;
  const turn = Math.atan2(sx - hx, hy - sy);
  const jaw = [x - pose.facing * 9 * Math.sin(headAngle), y + 9 * Math.cos(headAngle)];
  const collar = [hx + 28 * Math.sin(turn), hy - 28 * Math.cos(turn)];
  // Draw under the torso and face so both ends stay overlapped through a head turn.
  paint(`M${jaw[0]-5},${jaw[1]} Q${jaw[0]-5},${collar[1]-4} ${collar[0]-5.5},${collar[1]+3}
    L${collar[0]+5.5},${collar[1]+3} Q${jaw[0]+5},${collar[1]-4} ${jaw[0]+5},${jaw[1]} Z`,
    colors.skinShade, ink, 1.25);
  paint(`M${jaw[0]+3},${jaw[1]+3} Q${collar[0]+2},${collar[1]-5} ${collar[0]+3},${collar[1]}`,
        null, colors.glow, 1.2);
}

function inkedTechnicianFace(pose, colors) {
  const [x, y, angle] = pose.head;
  const yaw = pose.inked_face;
  const mechanic = pose.actor === 'mechanic';
  const worry = pose.expression === 'concern';
  const smile = pose.expression === 'relief';
  const nose = 11 - yaw * 3;
  ctx.save();
  ctx.translate(x, y);
  ctx.scale(pose.facing, 1);
  ctx.rotate(angle);
  if (!mechanic) {
    paint('M-12,-6 C-24,-9 -23,-20 -14,-23 Q-7,-28 -3,-19 L-6,-9 Z', colors.hair, ink, 1.35);
    paint('M-19,-14 Q-18,-21 -12,-21 M-16,-12 Q-15,-18 -10,-19', null, '#947183', .9);
    paint('M-12,-10 L-7,-13', null, '#d5a783', 1.25);
  }
  const profile = mechanic
    ? `M-14,-9 Q-11,-18 1,-17 Q11,-16 12,-7 L${nose},0 Q${nose+4},4 ${nose},5
       L10,10 Q9,15 4,16 L-3,16 Q-11,13 -13,6 Z`
    : `M-13,-8 Q-9,-17 1,-16 Q11,-16 12,-7 L${nose},0 Q${nose+4},3 ${nose},5
       Q10,10 6,14 Q1,17 -5,13 Q-11,10 -13,4 Z`;
  paint(profile, colors.skin, ink, 1.45);
  paint('M-10,-4 Q-12,2 -10,7 Q-7,13 -1,14 Q-8,14 -12,10 Q-16,4 -13,-4 Z', colors.skinShade);
  paint('M2,7 Q6,4 10,6 Q7,10 2,10 Q0,9 2,7 Z', colors.glow);
  paint('M-10,0 Q-14,-1 -13,4 Q-12,8 -8,7 L-7,3 Z', colors.glow, colors.skinShade, .9);
  paint('M-11,2 Q-9,0 -9,4', null, colors.skinShade, .9);
  if (mechanic) {
    paint('M-14,-7 Q-15,-17 -7,-21 Q5,-24 11,-17 L14,-10 Z', colors.cap, ink, 1.35);
    paint('M-13,-10 Q-3,-14 14,-11 L17,-8 Q4,-9 -13,-6 Z', colors.cap, ink, 1.05);
    paint('M-10,-13 Q-5,-20 3,-19 M-3,-13 L-1,-19 M5,-13 L5,-18', null, '#a6c4bb', .85);
  } else {
    paint('M-14,-5 Q-17,-13 -9,-19 Q-2,-24 6,-20 Q14,-17 15,-11 Q8,-15 3,-12 Q-3,-8 -9,-7 L-11,-2 Z',
          colors.hair, ink, 1.35);
    paint('M-11,-12 Q-3,-20 8,-17 M-9,-10 Q-3,-15 4,-15', null, '#8b637d', 1.05);
  }
  const eyes = [[4.1, 3.15], [nose - 1.1, Math.max(0, (yaw - .18) * 3.9)]];
  for (const [eye, width] of eyes) {
    if (width < .9) continue;
    const lift = worry ? -1.25 : 0;
    paint(`M${eye-width},${-4.2+lift} Q${eye},${-5.8+lift} ${eye+width},${-4.4+lift}`,
          null, colors.hair, 1.2);
    if (pose.blink) {
      paint(`M${eye-width},.8 Q${eye},1.8 ${eye+width},.6`, null, colors.eyes, 1);
    } else {
      oval(eye, .1, width, worry ? 2.8 : 2.2, '#f6ead0');
      oval(eye + width*.35, .24, Math.min(1.25, width*.58), 1.6, colors.eyes);
      if (width > 2) oval(eye+.8, -.35, .45, .45, '#fff6da');
    }
  }
  paint(`M${nose-1.5},1 Q${nose+.8},2.1 ${nose-.4},4.4`, null, colors.skinShade, .72);
  paint(`M3,10 Q6,${smile ? 11.7 : 9.2} 9,${smile ? 8.1 : worry ? 10.6 : 9.3}`,
        null, '#674442', 1.1);
  ctx.restore();
}

function face(pose, colors) {
  if (pose.inked_face !== undefined) {
    inkedTechnicianFace(pose, colors);
    return;
  }
  const maya = pose.actor === 'maya';
  const expression = pose.expression;
  const [x, y, angle] = pose.head;
  const front = pose.facing === 0;
  ctx.save();
  ctx.translate(x, y);
  ctx.scale(pose.facing || 1, 1);
  ctx.rotate(front ? angle * .3 : angle);
  if (maya) {
    paint('M-10,-8 C-20,-6 -20,4 -17,10 Q-12,16 -18,23 '
          + 'Q-8,22 -9,13 Q-11,6 -6,3 Z', colors.hair, ink, 1.4);
    paint('M-14,-2 Q-17,4 -14,9', null, '#7c4a46', 1.2);
    paint('M-16,13 L-12,14', null, '#e08a57', 2);
  }
  if (colors.bun) {
    oval(-13, -7, 8.4, 8, colors.hair);
    paint('M-18,-10 Q-15,-16 -10,-13', null, '#855c65', 1.3);
  }
  paint('M-7,9 L4,10 L5,19 Q-3,23 -9,16 Z', colors.skinShade, ink, 1.15);
  const cheek = maya
    ? 'M-12,-5 Q-9,-14 1,-14 Q11,-14 12,-4 L12,1 Q13,4 15,5 '
      + 'Q15,7 11,8 Q9,15 2,15 Q-5,14 -8,10 Q-13,7 -12,-5 Z'
    : 'M-13,-5 Q-11,-14 -1,-14 Q10,-14 12,-5 L13,0 Q14,4 16,5 '
      + 'Q16,7 12,8 L11,13 Q7,17 0,16 Q-9,15 -11,9 Q-14,5 -13,-5 Z';
  paint(front ? 'M-11,-8 Q-4,-16 7,-12 Q13,-9 12,4 Q11,14 0,16 Q-11,14 -12,5 Z' : cheek,
        colors.skin, ink, 1.6);
  paint('M-12,-3 Q-10,-14 1,-13 Q10,-13 11,-8 Q6,-7 0,-7 Q-1,-2 -5,0 '
        + 'Q-6,4 -9,5 Q-12,3 -12,-3 Z', colors.hair);
  if (!front) {
    paint('M-6,2 Q-10,-1 -11,4 Q-11,9 -7,9 Q-4,8 -5,5 Z', colors.glow, colors.skinShade, .8);
    paint('M-9,4 Q-7,3 -7,6', null, colors.skinShade, .8);
    paint('M4,6 Q8,5 11,7 Q10,11 5,11 Q3,9 4,6 Z', colors.glow);
  }
  const worried = expression === 'alarm' || expression === 'concern';
  const intent = expression === 'firm' || expression === 'focused';
  const relief = expression === 'relief';
  const eyes = front ? [-4.4, 5.4] : [6.1];
  for (const eye of eyes) {
    const raised = worried ? -2 : 0;
    const brow = intent ? 1.6 : worried ? -1.45 : .4;
    paint(`M${eye - 3.3},${-2.5 + raised - brow} Q${eye},${-4.4 + raised} ${eye + 3.2},${-2.9 + raised + brow}`,
          null, colors.hair, 1.55);
    if (pose.blink || relief) {
      const arc = relief && !pose.blink ? -1.4 : 2;
      paint(`M${eye - 3},1.9 Q${eye},${arc} ${eye + 3},1.9`, null, colors.eyes, 1.3);
    } else {
      const eyeHeight = expression === 'alarm' ? 3.2 : intent ? 1.9 : 2.45;
      oval(eye, 1.5, 3.25, eyeHeight, '#ffebd4');
      oval(eye + 1, 1.65, 1.6, eyeHeight * .79, colors.eyes);
      oval(eye + 1.45, .9, .55, .55, '#fdf5dc');
    }
  }
  if (front) paint('M0,2 Q-1,5 1,7', null, colors.skinShade, .85);
  const mouth = front ? 0 : 7;
  if (pose.mouth || expression === 'alarm') {
    oval(mouth, 10, pose.mouth ? 2.7 : 2.2, 1.25 + pose.mouth * .45, '#603c3a');
  } else {
    const turn = relief ? 7.5 : worried ? 11.6 : 9.5;
    paint(`M${mouth - 2.8},10 Q${mouth},10.9 ${mouth + 2.6},${turn}`, null, '#683f3b', 1.15);
  }
  if (!colors.helmet) {
    if (colors.curls) {
      paint('M-14,-4 Q-19,-7 -16,-12 Q-20,-16 -15,-19 Q-16,-23 -10,-24 Q-6,-28 -1,-25 '
            + 'Q4,-27 7,-24 Q14,-25 15,-20 Q20,-18 16,-13 L11,-9 Q7,-14 2,-12 '
            + 'Q-4,-11 -7,-5 L-11,-2 Z', colors.hair, ink, 1.35);
      paint('M-11,-18 Q-8,-22 -5,-19 M-2,-21 Q2,-24 4,-20 M7,-21 Q11,-22 13,-18',
            null, '#694757', 1.2);
    } else if (colors.cap) {
      paint('M-15,-7 Q-16,-17 -8,-21 Q5,-27 13,-16 L15,-8 Z', colors.cap, ink, 1.45);
      paint('M-14,-9 Q-1,-13 15,-10 L15,-6 Q2,-8 -13,-5 Z', colors.cap, ink, 1.1);
      paint('M-11,-13 Q-6,-21 3,-21 M-2,-12 L1,-19 M7,-12 L7,-17', null, '#dac5b179', 1.25);
    } else {
      paint('M-14,-6 Q-17,-17 -8,-21 Q2,-26 10,-19 Q16,-18 16,-11 Q14,-7 12,-6 '
            + 'Q10,-16 4,-14 Q-6,-8 -12,-5 Z', colors.hair, ink, 1.3);
      paint('M-10,-15 Q-4,-22 5,-20 M-8,-12 Q-2,-17 4,-17', null, '#825563', 1.2);
    }
    ctx.restore();
    return;
  }
  paint('M-15,-7 Q-15,-17 -8,-21 Q-2,-26 7,-22 Q13,-20 15,-11 L17,-8 Z',
        colors.helmet, ink, 1.65);
  paint('M-12,-11 Q-8,-21 0,-21 Q5,-22 7,-19 Q1,-19 -2,-15 Q-7,-15 -12,-11 Z',
        '#fff5dc80');
  paint('M-1,-22 Q4,-21 6,-16 L8,-9 M-12,-10 Q-1,-12 12,-10',
        null, colors.helmetShade, 1.05);
  paint('M-16,-8 Q-1,-10 16,-8 Q22,-7 20,-5 Q13,-3 -15,-4 Q-18,-5 -16,-8 Z',
        colors.brim, ink, 1.2);
  paint('M-14,-6 Q0,-8 15,-6', null, '#fff5dc', .85);
  ctx.restore();
}

function engineer(pose) {
  const colors = palettes[pose.actor];
  const [hx, hy] = pose.hip;
  const [sx, sy] = pose.shoulder;
  const direction = pose.foot_direction;
  const ground = Math.max(...pose.legs.map(leg => leg[3][1]));
  oval(hx + 2, ground + 8, 23, 3, '#20383945');
  for (const [index, [root, knee, end, ankle]] of pose.legs.entries()) {
    garment(root, knee, end, [7.3, 5.7, 4.4], index ? colors.trousers : '#354a56',
            index ? colors.seam : '#576e78', '#354a56');
    ctx.save();
    ctx.translate(...ankle);
    ctx.scale(direction, 1);
    boot(index);
    ctx.restore();
  }
  const backShoulder = [sx - 9 * direction, sy + 1];
  const backElbow = [hx - 14 * direction, hy - 9];
  const backWrist = [hx - 11 * direction, hy + 6];
  garment(backShoulder, backElbow, backWrist, [5.2, 4.2, 3.2], colors.shade, colors.coat, colors.shade);
  oval(backWrist[0], backWrist[1] + 2, 3.2, 3.9, colors.skinShade);
  if (pose.inked_face !== undefined) technicianNeck(pose, colors);
  jacket(pose, colors);
  face(pose, colors);

  const [shoulder, elbow, wrist] = pose.arm;
  garment(shoulder, elbow, wrist, [6.8, 5.1, 3.8], colors.coat, colors.light, colors.shade);
  line([mix(elbow, wrist, .78), mix(elbow, wrist, .90)], colors.tape, 3.7);
  const hand = pose.hand;
  shape(pose.outline.map(point => point.map((value, index) => value + hand[index])),
        colors.glow, ink, 1);
  line([[hand[0] - 2.5, hand[1] - 1.2], [hand[0] + .3, hand[1] - 1.6]], '#ffe1b38c', .8);
}

window.renderCharacter = (width, height, scale, cast) => {
  const points = cast.flatMap(pose =>
    [pose.hip, pose.head, pose.hand, ...pose.legs.map(leg => leg[3])]);
  const limits = points => [Math.floor(Math.min(...points) - 24), Math.ceil(Math.max(...points) + 24)];
  const [left, right] = limits(points.map(point => point[0]));
  const [top, bottom] = limits(points.map(point => point[1]));
  const x = Math.max(0, left) * scale;
  const y = Math.max(0, top) * scale;
  canvas.width = Math.min(width, right) * scale - x;
  canvas.height = Math.min(height, bottom) * scale - y;
  ctx.setTransform(scale, 0, 0, scale, -x, -y);
  ctx.lineJoin = 'round';
  ctx.lineCap = 'round';
  cast.forEach(engineer);
  return [x, y, canvas.toDataURL('image/png').split(',')[1]];
};
