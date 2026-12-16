import * as THREE from 'three';
import { elbowFor, HAND_LENGTH, legRotation, LOWER, pickup, solveLimb, UPPER, WATCH_LUG, WATCH_RADIUS } from './pose.js';

const { Bone, Group, Vector3 } = THREE;
const up = new Vector3(0, 1, 0);
const sphere = new THREE.SphereGeometry(1, 36, 24);
const ramp = new THREE.DataTexture(new Uint8Array([87, 150, 211, 247]), 4, 1, THREE.RedFormat);
ramp.minFilter = ramp.magFilter = THREE.NearestFilter;
ramp.needsUpdate = true;

function toon(color) {
  return new THREE.MeshToonMaterial({ color, gradientMap: ramp });
}

const ink = new THREE.Color('#2c202a');
const palette = {
  skin: toon('#c38161'), skinWarm: toon('#d0916e'), innerEar: toon('#a45750'),
  hair: toon('#3f303e'), curl: toon('#77525e'), brow: toon('#372832'),
  line: toon('#693b43'), eyes: toon('#fff0d4'), iris: toon('#35252b'), gleam: toon('#fffaf1'),
  shirt: toon('#bc5143'), collar: toon('#df7053'), seam: toon('#843d3c'), button: toon('#f6c48b'),
  pants: toon('#464857'), shadowPants: toon('#3b3b4a'), shoe: toon('#4c3540'), sole: toon('#dfc095'),
  brass: toon('#d39c52'), gold: toon('#f0c368'), dial: toon('#f7e3ad'), watchSides: toon('#7d5446'),
};

function edgeMaterial(width) {
  return new THREE.ShaderMaterial({
    side: THREE.BackSide,
    uniforms: { width: { value: width }, ink: { value: ink } },
    vertexShader: `uniform float width;
      void main(){ gl_Position=projectionMatrix*modelViewMatrix*vec4(position+normal*width,1.0); }`,
    fragmentShader: `uniform vec3 ink;
      void main(){ gl_FragColor=vec4(ink,1.0);
      #include <colorspace_fragment>
      }`,
  });
}

const silhouette = edgeMaterial(0.015);

export { line, mesh, oval, toon };

function mesh(parent, geometry, material, outlined = false) {
  const model = new THREE.Mesh(geometry, material);
  model.castShadow = true;
  if (outlined) {
    const edge = new THREE.Mesh(geometry, silhouette);
    edge.renderOrder = 1;
    model.add(edge);
  }
  parent.add(model);
  return model;
}

function oval(parent, material, place, scale, outlined = false) {
  const model = mesh(parent, sphere, material, outlined);
  model.position.set(...place);
  model.scale.set(...scale);
  return model;
}

function line(parent, points, material, width) {
  const curve = new THREE.CatmullRomCurve3(points.map((p) => new Vector3(...p)));
  const stroke = mesh(parent, new THREE.TubeGeometry(curve, 16, width, 6, false), material);
  stroke.castShadow = false;
  return stroke;
}

function profile(rows) {
  return new THREE.CatmullRomCurve3(rows.map(([y, width, depth]) => new Vector3(width, y, depth)), false, 'centripetal');
}

function smoothProfile(rows, adjust = (x, y, z) => [x, y, z]) {
  const curve = profile(rows);
  const points = [];
  const index = [];
  const steps = 64;
  const bands = 45;
  for (let row = 0; row <= bands; row++) {
    const { x: width, y, z: depth } = curve.getPoint(row / bands);
    for (let col = 0; col < steps; col++) {
      const theta = col / steps * Math.PI * 2;
      const cos = Math.cos(theta);
      const x = Math.sin(theta) * width;
      const z = Math.sign(cos) * Math.abs(cos) ** 0.76 * depth;
      points.push(...adjust(x, y, z, cos));
      if (row < bands) {
        const a = row * steps + col;
        const b = row * steps + (col + 1) % steps;
        index.push(a, b, a + steps, b, b + steps, a + steps);
      }
    }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(points, 3));
  g.setIndex(index);
  g.computeVertexNormals();
  return g;
}

function inkPatch(parent, material, front, cx, cy, width, height, lift) {
  const vertices = [];
  const indices = [];
  const spokes = 48;
  const rings = 7;
  for (let r = 0; r <= rings; r++) {
    for (let i = 0; i < spokes; i++) {
      const angle = i / spokes * Math.PI * 2;
      const x = cx + Math.cos(angle) * width * r / rings;
      const y = cy + Math.sin(angle) * height * r / rings;
      vertices.push(x, y, front(x,y) + lift);
      if (r < rings) {
        const a = r * spokes + i;
        const b = r * spokes + (i + 1) % spokes;
        indices.push(a, a + spokes, b, b, a + spokes, b + spokes);
      }
    }
  }
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(vertices, 3));
  geometry.setIndex(indices);
  geometry.computeVertexNormals();
  const patch = mesh(parent, geometry, material);
  patch.castShadow = false;
  return patch;
}

function makeHead(parent) {
  const head = new Group();
  head.name = 'Head';
  head.position.set(0, 3.16, 0.01);
  parent.add(head);
  const levels = [
    [0.013, .003, .003], [.04, .24, .22], [.14, .40, .33], [.32, .492, .415],
    [.53, .53, .455], [.75, .55, .445], [.96, .529, .425], [1.12, .423, .37], [1.224, .235, .24], [1.26, .003, .003],
  ];
  function nose(x, y) {
    return .085 * Math.exp(-((x / .087) ** 2) - (((y - .65) / .22) ** 2))
      + .191 * Math.exp(-((x / .117) ** 2) - (((y - .51) / .075) ** 2));
  }
  // Eyelids and features follow the sculpted surface through the turn.
  const bands = profile(levels).getPoints(45);
  const front = (x,y) => {
    const i = bands.findIndex((point) => point.y >= y);
    const a = bands[Math.max(0,i - 1)];
    const b = bands[i];
    const t = (y - a.y) / (b.y - a.y);
    const width = THREE.MathUtils.lerp(a.x,b.x,t);
    const depth = THREE.MathUtils.lerp(a.z,b.z,t);
    return depth * Math.max(0,1-(x/width)**2)**.38 + nose(x,y);
  };
  mesh(head, smoothProfile(levels, (x, y, z, cos) => {
    return [x, y, z + (cos > 0 ? nose(x,y) : 0)];
  }), palette.skin, true).name = 'Head with integrated nose';

  const eyes = [];
  const inkLine = (points, material, width, lift) => line(head,points.map(([x,y])=>[x,y,front(x,y)+lift]),material,width);
  for (const s of [-1, 1]) {
    const eye = new Group();
    head.add(eye);
    const cx = s*.225;
    inkPatch(eye,palette.brow,front,cx,.728,.143,.180,.009);
    inkPatch(eye,palette.eyes,front,cx,.725,.126,.162,.013);
    inkPatch(eye,palette.iris,front,cx+.014,.719,.062,.105,.016);
    inkPatch(eye,palette.gleam,front,cx+.034,.760,.018,.025,.020);
    const lid = inkLine([[cx-.116,.732],[cx-.041,.701],[cx+.038,.703],[cx+.116,.729]],palette.brow,.014,.012);
    eyes.push({ eye, lid });
    inkLine([[s*.105,.943],[s*.214,.978],[s*.34,.947]],palette.brow,.022,.012);

    const ear = oval(head, palette.skinWarm, [s*.502, .478, -.069], [.123, .185, .115], true);
    ear.rotation.z = s * -.17;
    oval(head, palette.innerEar, [s*.536, .487, .016], [.065, .097, .032]);
    oval(head, palette.skin, [s*.526, .425, .041], [.056, .049, .029]);
    inkLine([[s*.315,.417],[s*.346,.423],[s*.378,.433]],palette.innerEar,.008,.009);
    inkLine([[s*.318,.389],[s*.353,.397]],palette.innerEar,.007,.009);
  }
  inkLine([[-.115,.334],[-.064,.311],[.012,.302],[.091,.326],[.129,.35]],palette.line,.013,.015);

  const hair = new Group();
  hair.name = 'Curls';
  head.add(hair);
  oval(hair, palette.hair, [0, 1.05, -.122], [.565, .390, .558], true);
  for (const s of [-1, 1]) {
    const fade = oval(hair, palette.hair, [s*.428, .835, -.148], [.149, .248, .28], true);
    fade.rotation.z = s*.18;
  }
  const curls = [
    [-.411,1.164,.243,.202,.192,.224,.42], [-.215,1.268,.249,.252,.211,.249,.36],
    [.022,1.290,.232,.262,.225,.289,.11], [.211,1.266,.218,.281,.214,.247,-.24],
    [.375,1.191,.270,.206,.174,.232,-.38], [-.286,1.333,-.106,.238,.168,.277,.36],
    [-.041,1.406,-.098,.258,.161,.304,.15], [.203,1.362,-.085,.255,.174,.284,-.16],
  ];
  for (const [x, y, z, a, b, c, tilt] of curls) {
    oval(hair, palette.hair, [x,y,z], [a,b,c], true).rotation.z = tilt;
  }
  for (const [x, y, z, length] of [[-.41,1.20,.409,.13],[-.24,1.317,.433,.18],[.01,1.338,.484,.17],[.256,1.288,.435,.145]]) {
    line(hair, [[x,y,z],[x+length*.28,y+.057,z+.023],[x+length*.75,y+.047,z+.035],[x+length,y+.007,z+.016]], palette.curl, .012);
  }
  return { head, eyes };
}

function jacket(parent) {
  const garment = new Group();
  parent.add(garment);
  mesh(garment, smoothProfile([
    [1.79,.01,.01], [1.82,.38,.212], [1.89,.443,.237], [2.12,.405,.229], [2.40,.426,.257],
    [2.7,.481,.284], [2.96,.525,.252], [3.078,.466,.212], [3.14,.211,.153], [3.151,.01,.01],
  ]), palette.shirt, true);
  oval(garment, palette.skinWarm, [0, 3.163, .005], [.229, .228, .203], true);
  for (const s of [-1,1]) {
    const corner = new THREE.BufferGeometry();
    corner.setAttribute('position', new THREE.Float32BufferAttribute([
      s*.066,3.12,.189, s*.147,3.185,.148, s*.323,3.014,.229, s*.183,2.865,.256,
    ], 3));
    corner.setIndex([0,1,2,0,2,3]);
    corner.computeVertexNormals();
    const material = palette.collar.clone();
    material.side = THREE.DoubleSide;
    mesh(garment, corner, material);
    line(garment, [[s*.14,3.16,.161],[s*.32,3.014,.232],[s*.182,2.866,.26]], palette.seam, .013);
    line(garment, [[s*.17,2.03,.218],[s*.26,2.05,.205],[s*.33,2.10,.174]], palette.seam, .010);
  }
  line(garment, [[0,2.985,.247],[.018,2.64,.286],[.008,2.285,.247],[.014,1.871,.242]], palette.seam, .016);
  for (const [y,z] of [[2.803,.281],[2.60,.281],[2.38,.264],[2.147,.245],[1.93,.250]]) {
    oval(garment,palette.button,[.021,y,z],[.022,.021,.010]);
  }
  line(garment, [[-.203,2.684,.269],[-.375,2.695,.196],[-.38,2.511,.183],[-.304,2.469,.213],[-.223,2.504,.244]], palette.seam, .013);
  return garment;
}

function leg(parent, s) {
  const pants = mesh(parent, smoothProfile([
    [.21,.004,.004],[.29,.153,.152],[.49,.166,.151],[.86,.179,.172],
    [1.22,.195,.209],[1.60,.221,.218],[1.808,.23,.221],[1.912,.21,.187],[1.98,.004,.004],
  ], (x,y,z) => [x+s*(.183 + (1.97-y)*.046),y,z + Math.sin(y*2)*.03]), s<0 ? palette.shadowPants : palette.pants, true);
  pants.receiveShadow = true;
  const foot = new Group();
  foot.position.set(s*.265,.115,.078);
  foot.rotation.y = s*.14;
  parent.add(foot);
  oval(foot,palette.sole,[0,-.027,.105],[.207,.064,.364],true);
  oval(foot,palette.shoe,[0,.068,.139],[.201,.123,.347],true);
  oval(foot,palette.shoe,[0,.116,-.063],[.167,.135,.228]);
  for (const z of [.128,.18,.226]) line(foot, [[-.073,.173,z], [0,.19,z+.013], [.075,.17,z]], palette.sole, .012);
}

function sleeve(parent, length, upper) {
  mesh(parent,smoothProfile([
    [-.075,.006,.006],[-.033,upper ? .185 : .132,upper ? .185 : .122],
    [.068,upper ? .191 : .148,upper ? .172 : .133],
    [length*.49,upper ? .171 : .129,upper ? .149 : .117],
    [length-.021,upper ? .143 : .113,upper ? .131 : .105],[length+.037,.008,.008],
  ]),palette.shirt,true);
  if (!upper) {
    mesh(parent, smoothProfile([[length-.081,.108,.103],[length-.065,.124,.115],[length-.015,.122,.114],[length,.099,.100]]), palette.collar);
  }
}

function makeHand(parent) {
  const hand = new Group();
  hand.name = 'Hand with thumb and index pinch';
  parent.add(hand);
  const flexed = new Group();
  hand.add(flexed);
  oval(flexed, palette.skin, [0,.071,0],[.097,.106,.064],true);
  for (let i = 0; i < 3; i++) {
    const finger = oval(flexed, palette.skinWarm, [-.064+i*.039,.141,.020],[.027,.065-i*.006,.034],true);
    finger.rotation.z = .13-i*.14;
  }
  const tip = oval(flexed, palette.skinWarm, [.035,.189,0],[.028,.055,.035],true);
  const base = oval(flexed, palette.skin, [-.068,.107,.025],[.048,.067,.044],true);
  base.rotation.z = -.48;
  const thumb = oval(flexed,palette.skinWarm,[-.072,.163,.034],[.031,.056,.033],true);
  return { hand,flexed,thumb,tip };
}

function openPalm(parent) {
  const palm=new Group();
  palm.visible=false;
  parent.add(palm);
  oval(palm,palette.skinWarm,[0,.079,.002],[.096,.103,.041],true);
  for (const [i,length] of [.066,.074,.077,.062].entries()) {
    const finger=oval(palm,palette.skinWarm,[-.064+i*.042,.153+length*.41,.022],[.024,length,.030],true);
    finger.rotation.x=.23;
    finger.rotation.z=(1.5-i)*.12;
  }
  const thumb=oval(palm,palette.skin,[.091,.111,.023],[.032,.066,.031],true);
  thumb.rotation.z=-.56;
  line(palm,[[-.065,.076,.038],[-.039,.107,.043],[.016,.117,.044]],palette.innerEar,.004);
  return palm;
}

function makeArm(parent, label) {
  const upper = new Bone();
  const lower = new Bone();
  upper.name = `${label} shoulder`;
  lower.name = `${label} elbow`;
  parent.add(upper);
  upper.add(lower);
  lower.position.y = UPPER;
  sleeve(upper, UPPER, true);
  sleeve(lower, LOWER, false);
  const hand = makeHand(lower);
  hand.hand.position.y = LOWER;
  return { upper, lower, ...hand };
}

function poseArm(arm, shoulder, elbow, wrist, handTurn, shut) {
  arm.upper.position.copy(shoulder);
  arm.upper.quaternion.setFromUnitVectors(up, elbow.clone().sub(shoulder).normalize());
  const forearm = new THREE.Quaternion().setFromUnitVectors(up, wrist.clone().sub(elbow).normalize());
  arm.lower.quaternion.copy(arm.upper.quaternion).invert().multiply(forearm);
  arm.hand.quaternion.copy(forearm).invert().multiply(handTurn);
  arm.thumb.position.set(-.083+.067*shut,.153+.061*shut,.036+.009*shut);
  arm.thumb.rotation.z = -.68-.32*shut;
  arm.tip.position.set(.044-.039*shut,.195+.026*shut,-.023+.003*shut);
  arm.tip.rotation.x = -.12+.47*shut;
}

function makeWatch(parent) {
  const watch = new Group();
  watch.name = 'Cracked pocket watch';
  parent.add(watch);
  const caseBody = mesh(watch,new THREE.CylinderGeometry(WATCH_RADIUS,WATCH_RADIUS,.061,42),palette.watchSides,true);
  caseBody.rotation.x = Math.PI/2;
  oval(watch,palette.brass,[0,0,.01],[.146,.147,.040],true);
  oval(watch,palette.dial,[0,0,.044],[.113,.114,.017]);
  const ring = mesh(watch,new THREE.TorusGeometry(.034,.010,12,32),palette.gold,true);
  ring.position.y = WATCH_LUG;
  oval(watch,palette.gold,[0,.139,0],[.028,.024,.024]);
  for (let i = 0; i < 12; i++) {
    const a=i*Math.PI/6;
    line(watch, [[Math.sin(a)*.093,Math.cos(a)*.093,.059],[Math.sin(a)*.105,Math.cos(a)*.105,.058]],palette.watchSides,.003);
  }
  line(watch, [[-.030,.020,.062],[0,0,.063],[.023,.070,.061]],palette.line,.006);
  line(watch, [[-.069,.066,.060],[-.031,.009,.063],[-.014,.011,.064],[.006,-.043,.065],[.063,-.083,.059]],palette.watchSides,.0034);
  return watch;
}

const THIGH = .83;
const SHIN = .84;

function movingLeg(parent, side) {
  const hip = new Bone();
  const knee = new Bone();
  const foot = new Group();
  const name = side > 0 ? 'Right' : 'Left';
  hip.name = `${name}Hip`;
  knee.name = `${name}Knee`;
  foot.name = `${name}Foot`;
  parent.add(hip);
  hip.add(knee);
  knee.position.y = THIGH;
  knee.add(foot);
  foot.position.y = SHIN;
  const material = side < 0 ? palette.shadowPants : palette.pants;
  mesh(hip,smoothProfile([[-.11,.006,.006],[-.027,.209,.213],[.14,.222,.209],[.47,.190,.175],[.82,.168,.151],[.862,.01,.01]]),material,true);
  mesh(knee,smoothProfile([[-.059,.006,.006],[-.022,.176,.153],[.16,.185,.169],[.39,.174,.155],[.813,.152,.14],[.84,.01,.01]]),material,true);
  oval(foot,palette.sole,[0,-.149,.124],[.204,.059,.318],true);
  oval(foot,palette.shoe,[0,-.071,.140],[.197,.108,.312],true);
  oval(foot,palette.shoe,[0,-.027,-.05],[.165,.12,.174]);
  for (const z of [.144,.184,.224]) line(foot,[[-.071,.016,z],[0,.038,z+.008],[.072,.016,z]],palette.sole,.009);
  return { hip,knee,foot,side };
}

function updateLeg(leg, hip, target, footPitch) {
  const { joint,end } = solveLimb(hip,target,new Vector3(0,0,1),THIGH,SHIN);
  leg.hip.position.copy(hip);
  leg.hip.quaternion.copy(legRotation(hip,joint));
  const shin = legRotation(joint,end);
  leg.knee.quaternion.copy(leg.hip.quaternion).invert().multiply(shin);
  const foot = new THREE.Quaternion().setFromEuler(new THREE.Euler(footPitch,leg.side*.10,0));
  leg.foot.quaternion.copy(shin).invert().multiply(foot);
}

export function createMotionHero(scene, { contactHands = false } = {}) {
  const root=new Group();
  root.name='HeroRoot';
  scene.add(root);
  const spine=new Group();
  const torso=new Group();
  spine.name='HeroSpine';
  root.add(spine);
  spine.add(torso);
  torso.position.y=-1.84;
  jacket(torso);
  const {head,eyes}=makeHead(torso);
  head.name='HeroHead';
  const arms=[makeArm(torso,'Left'),makeArm(torso,'Right')];
  const legs=[movingLeg(root,-1),movingLeg(root,1)];
  const watch=makeWatch(root);
  watch.name='HeroWatch';
  const palm=contactHands?openPalm(arms[0].hand):null;
  arms.forEach((arm,i)=>{
    const label=i===0?'Left':'Right';
    arm.upper.name=`${label}Shoulder`;
    arm.lower.name=`${label}Elbow`;
    arm.hand.name=`${label}Hand`;
    arm.thumb.name=`${label}Thumb`;
    arm.tip.name=`${label}Index`;
  });
  eyes.forEach(({eye,lid},i)=>{
    eye.name=`HeroOpenEye${i}`;
    lid.name=`HeroClosedEye${i}`;
  });
  const nodes=[root,spine,head,watch,...eyes.flatMap(({eye,lid})=>[eye,lid]),
    ...arms.flatMap(({upper,lower,hand,thumb,tip})=>[upper,lower,hand,thumb,tip]),
    ...legs.flatMap(({hip,knee,foot})=>[hip,knee,foot])];

  function apply(p) {
    root.position.set(...p.travel);
    root.rotation.y=p.yaw;
    spine.position.set(p.shift,1.84+p.hip,0);
    spine.rotation.set(...p.spine);
    head.rotation.set(...p.head);
    head.position.x=p.headShift;
    eyes.forEach(({eye,lid})=>{
      eye.scale.setScalar(p.blink < .5 ? 1 : .0001);
      lid.scale.setScalar(p.blink < .5 ? .0001 : 1);
    });
    for(let i=0;i<2;i++) {
      const s=i===0?-1:1;
      const shoulder = new Vector3(s*.484,3.02,.03);
      const target=p.contactTargets?.[i];
      const wrist = new Vector3(...p.wrists[i]);
      const pole = target?.pole ?? new Vector3(s*.49,-.85,-.41);
      const handTurn = new THREE.Quaternion().setFromUnitVectors(up,new Vector3(...p.hands[i]).normalize());
      if(target) {
        torso.updateWorldMatrix(true,false);
        const localTurn=torso.getWorldQuaternion(new THREE.Quaternion()).invert().multiply(target.orientation);
        handTurn.copy(localTurn);
        wrist.copy(torso.worldToLocal(target.anchor.clone()).sub(target.offset.clone().applyQuaternion(handTurn)));
      }
      const constrained=solveLimb(shoulder,wrist,pole,UPPER,LOWER);
      poseArm(arms[i],shoulder,constrained.joint,constrained.end,handTurn,p.fingers[i]);
      updateLeg(legs[i],new Vector3(s*.185+p.shift,1.850+p.hip,0),new Vector3(...p.feet[i]),p.toes[i]);
    }
    watch.scale.setScalar(p.watch ? 1 : .0001);
    watch.rotation.y=p.watchYaw;
    if (p.watch) watch.position.set(...p.watch);
    if(palm) {
      palm.visible=Boolean(p.openPalm);
      arms[0].flexed.visible=!p.openPalm;
    }
  }

  return { root, nodes, apply };
}

export function createCharacter(scene) {
  const root = new Group();
  root.name = 'Reverse Decision protagonist';
  scene.add(root);
  const body = jacket(root);
  leg(root,-1);
  leg(root,1);
  const { head, eyes } = makeHead(root);
  const right = makeArm(root,'Right');
  const left = makeArm(root,'Left');
  const watch = makeWatch(root);
  const guides = new Group();
  const markerColor = new THREE.MeshBasicMaterial({color:'#f6c38b', depthTest:false});
  const markers = Array.from({length:4}, () => oval(guides,markerColor,[0,0,0],[.052,.052,.052]));
  markers.forEach((marker) => { marker.renderOrder = 5; });
  const wirePoints = new THREE.BufferGeometry();
  wirePoints.setAttribute('position',new THREE.BufferAttribute(new Float32Array(12),3));
  const wire = new THREE.Line(wirePoints,new THREE.LineBasicMaterial({color:'#f9c58e',depthTest:false}));
  wire.frustumCulled = false;
  wire.renderOrder = 5;
  guides.add(wire);
  root.add(guides);

  const otherShoulder = new Vector3(-.49,3.02,.008);
  const otherWrist = new Vector3(-.62,1.87,.135);
  const otherElbow = elbowFor(otherShoulder, otherWrist, new Vector3(-.75,-.40,-.53));
  const otherHand = new THREE.Quaternion().setFromUnitVectors(up,new Vector3(-.08,-.97,.22).normalize());
  poseArm(left,otherShoulder,otherElbow,otherWrist,otherHand,.28);

  return function apply(t, showGuides, propsVisible) {
    const p = pickup(t);
    body.rotation.z = -p.posture*.021;
    head.position.x = p.posture*.029;
    head.rotation.set(p.headPitch,p.headYaw,-.02-p.posture*.04);
    for (const { eye, lid } of eyes) {
      lid.visible = Math.abs(t-1.06) < .055;
      eye.visible = !lid.visible;
    }
    poseArm(right,p.shoulder,p.elbow,p.wrist,p.rotation,p.pinch);
    watch.position.copy(p.watchLug);
    watch.position.y -= WATCH_LUG;
    watch.visible = propsVisible;
    guides.visible = showGuides;
    const joints=[p.shoulder,p.elbow,p.wrist,p.contact];
    joints.forEach((joint,i) => markers[i].position.copy(joint));
    wirePoints.attributes.position.array.set(joints.flatMap((joint) => joint.toArray()));
    wirePoints.attributes.position.needsUpdate = true;
  };
}
