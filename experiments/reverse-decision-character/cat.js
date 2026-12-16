import * as THREE from 'three';
import { line, mesh, oval, toon } from './character.js';
import { legRotation, solveLimb } from './pose.js';

const { Bone, Group, Vector3 } = THREE;
const dark=toon('#3d3441');
const back=toon('#352d3b');
const cheek=toon('#4d3c48');
const earTone=toon('#9e666e');
const gold=toon('#eac373');
const pupil=toon('#231b27');
const glint=toon('#fff1cf');

function ear(head,s) {
  const pivot=new Group();
  pivot.name=s<0?'CatLeftEar':'CatRightEar';
  pivot.position.set(s*.204,.14,.02);
  head.add(pivot);
  const outline=new THREE.Shape();
  outline.moveTo(-.114,-.025);
  outline.quadraticCurveTo(-.072,.122,.015,.288);
  outline.quadraticCurveTo(.035,.317,.059,.269);
  outline.quadraticCurveTo(.104,.131,.109,-.036);
  outline.closePath();
  const geometry=new THREE.ExtrudeGeometry(outline,{depth:.048,bevelEnabled:true,bevelSize:.027,bevelThickness:.026,bevelSegments:3,curveSegments:12});
  const outer=mesh(pivot,geometry,back,true);
  outer.rotation.z=-s*.4;
  const inner=mesh(pivot,new THREE.ShapeGeometry(outline,12),earTone);
  inner.position.set(s*.018,.019,.077);
  inner.rotation.z=outer.rotation.z;
  inner.scale.set(.63,.70,1);
  return pivot;
}

function catHead(body) {
  const head=new Group();
  head.name='CatHead';
  head.position.set(0,.235,.615);
  body.add(head);
  oval(head,dark,[0,.047,.074],[.325,.284,.291],true);
  const eyes=[];
  const ears=[];
  for (const s of [-1,1]) {
    ears.push(ear(head,s));
    const eye=new Group();
    eye.position.set(s*.141,.092,.300);
    eye.rotation.z=s*.20;
    eye.rotation.y=s*.25;
    eye.name=s<0?'CatLeftEye':'CatRightEye';
    head.add(eye);
    oval(eye,pupil,[0,0,0],[.111,.083,.036]);
    oval(eye,gold,[0,0,.016],[.093,.067,.026]);
    oval(eye,pupil,[.016,0,.039],[.025,.055,.012]);
    oval(eye,glint,[.036,.025,.043],[.014,.014,.006]);
    const lid=line(head,[[s*.068,.096,.326],[s*.126,.070,.333],[s*.214,.083,.283]],cheek,.013);
    lid.name=s<0?'CatLeftLid':'CatRightLid';
    eyes.push({eye,lid});
    oval(head,cheek,[s*.101,-.067,.314],[.113,.079,.063]);
    for(let i=0;i<3;i++) line(head,[[s*.130,-.072,.353],[s*.236,-.065-i*.024,.360],[s*(.335-i*.012),-.044-i*.044,.356]],cheek,.0045);
  }
  oval(head,earTone,[0,-.034,.384],[.054,.034,.030]);
  line(head,[[0,-.057,.385],[.001,-.084,.384],[.046,-.099,.369]],pupil,.009);
  line(head,[[.002,-.084,.384],[-.027,-.101,.377],[-.055,-.096,.366]],pupil,.008);
  const mouth=oval(head,pupil,[0,-.137,.323],[.068,.054,.047]);
  mouth.name='CatMouth';
  return {head,eyes,ears,mouth};
}

function segment(parent,length,start,end,tone) {
  const part=mesh(parent,new THREE.CylinderGeometry(end,start,length+.043,20,3),tone,true);
  part.position.y=length*.5;
  oval(parent,tone,[0,0,0],[start,start,start]);
}

const FORE=.343;
const HIND=.373;

function makeLeg(root,i,anchor) {
  const top=new Bone();
  top.name=`CatLeg${i}Upper`;
  const low=new Bone();
  low.name=`CatLeg${i}Lower`;
  const paw=new Group();
  paw.name=`CatPaw${i}`;
  root.add(top);
  top.add(low);
  low.add(paw);
  low.position.y=FORE;
  paw.position.y=HIND;
  segment(top,FORE,anchor[2]<0?.128:.095,.072,dark);
  segment(low,HIND,.073,.052,back);
  oval(paw,dark,[0,-.014,.041],[.097,.073,.146],true);
  for (const x of [-.048,0,.048]) {
    line(paw,[[x,.025,.143],[x,.036,.172]],cheek,.005);
  }
  return {top,low,paw,anchor};
}

function moveLeg(leg,target,angle,body) {
  const hip = new Vector3(...leg.anchor).applyMatrix4(body.matrix);
  const knee = new Vector3(leg.anchor[0]*.2,-.13,leg.anchor[2]>0?-.94:.94);
  const { joint,end } = solveLimb(hip,new Vector3(...target),knee,FORE,HIND);
  leg.top.position.copy(hip);
  leg.top.quaternion.copy(legRotation(hip,joint));
  const lower = legRotation(joint,end);
  leg.low.quaternion.copy(leg.top.quaternion).invert().multiply(lower);
  leg.paw.quaternion.copy(lower).invert().multiply(new THREE.Quaternion().setFromEuler(new THREE.Euler(angle,0,0)));
}

export function createMotionCat(scene) {
  const root=new Group();
  root.name='CatRoot';
  scene.add(root);
  const body=new Group();
  body.name='CatBody';
  root.add(body);
  oval(body,dark,[0,0,-.092],[.331,.342,.729],true);
  oval(body,back,[0,-.006,-.48],[.338,.367,.37],true);
  oval(body,dark,[0,-.007,.39],[.273,.352,.364],true);
  oval(body,cheek,[0,.096,.518],[.234,.272,.252]);
  const {head,eyes,ears,mouth}=catHead(body);
  const legs=[[-.21,-.148,.446],[.21,-.148,.446],[-.235,-.114,-.512],[.235,-.114,-.512]]
    .map((anchor,i)=>makeLeg(root,i,anchor));

  const tail=[];
  let parent=body;
  for(let i=0;i<5;i++) {
    const bone=new Bone();
    bone.name=`CatTail${i}`;
    bone.position.set(0,i===0?.09:.222,i===0?-.712:0);
    parent.add(bone);
    segment(bone,.225,.083-i*.010,.073-i*.010,back);
    if(i===4) oval(bone,back,[0,.223,0],[.033,.065,.033]);
    parent=bone;
    tail.push(bone);
  }
  const nodes=[root,body,head,mouth,...ears,...tail,...eyes.flatMap(({eye,lid})=>[eye,lid]),
    ...legs.flatMap(({top,low,paw})=>[top,low,paw])];

  function apply(p) {
    root.position.set(...p.travel);
    root.rotation.y=p.yaw;
    body.position.set(p.shift,.840+p.hip,p.bodyZ);
    body.rotation.set(...p.body);
    body.updateMatrix();
    head.position.y=.235+p.headLift;
    head.rotation.set(...p.head);
    mouth.scale.set(.068,.054*Math.max(.001,p.mouth),.047);
    ears.forEach((node,i)=>node.rotation.set(p.ears*.30,(i===0?-1:1)*p.ears*.49,(i===0?1:-1)*p.ears*.25));
    eyes.forEach(({eye,lid})=>{
      eye.scale.setScalar(p.blink<.5?1:.0001);
      lid.scale.setScalar(p.blink<.5?.0001:1);
    });
    legs.forEach((leg,i)=>moveLeg(leg,p.feet[i],p.toes[i],body));
    tail.forEach((bone,i)=>{
      const [height,sway,curl]=p.tail;
      bone.rotation.set((i===0?-1.39+height:.08+curl*.30),sway*.09,
                        (i===0?.07:.02)+sway*(.20-i*.022));
    });
  }

  return {root,nodes,apply};
}
