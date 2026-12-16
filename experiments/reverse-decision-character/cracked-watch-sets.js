import * as T from 'three';
import { line,mesh,oval,toon } from './character.js';
import { brassKey } from './key-drain-alley.js';

const ink=toon('#342a39');
const brass=toon('#d4a85e');
const cream=toon('#f4d696');
const wood=toon('#785453');

export function box(parent,tone,position,size,name='') {
  const object=mesh(parent,new T.BoxGeometry(...size),tone,true);
  object.position.set(...position);
  object.receiveShadow=true;
  object.name=name;
  return object;
}

function disk(parent,tone,x,y,z,radius,thickness) {
  const object=mesh(parent,new T.CylinderGeometry(radius,radius,thickness,48),tone);
  object.rotation.x=Math.PI/2;
  object.position.set(x,y,z);
  return object;
}

function stamp(root,x,y,z,size,tone=wood) {
  line(root,[[x-size,y,z],[x,y+size*.80,z],[x+size,y,z],[x,y-size*.82,z],[x-size,y,z]],tone,.009);
}

function walls(scene,index) {
  const scheme=[['#aeb498','#546c66','#7d8474'],['#879da0','#536a73','#6d787e'],
    ['#a3aa8b','#5e7367','#798175'],['#9c8b86','#56526b','#6d6174'],['#8d7a78','#514956','#69606d']][index];
  const [wall,trim,floor]=scheme.map(toon);
  box(scene,wall,[0,2.7,-.98],[13,5.4,.2]);
  box(scene,trim,[0,.44,-.855],[13,.88,.075]);
  box(scene,trim,[0,-.077,2.6],[18,.15,16]);
  const slab=scene.children.at(-1);
  slab.material=floor;
  slab.castShadow=false;
  for(let y=0;y<10;y++) {
    const yy=.42+y*.455;
    line(scene,[[-5,yy,-.871],[-1,yy+.008,-.871],[3,yy-.011,-.871],[6,yy,-.871]],trim,.006);
    for(let x=-3;x<=4;x++){
      const xx=x*.91+(y%2)*.42;
      line(scene,[[xx,yy,-.865],[xx+.018,yy+.43,-.865]],trim,.005);
    }
  }
  for(let row=0;row<6;row++) {
    const z=-.19+row*.59;
    line(scene,[[-4,.005,z],[-1,.005,z+.011],[2,.005,z-.008],[6,.005,z]],trim,.005);
    for(let i=-3;i<5;i++){
      const x=i*.73+(row%2)*.36;
      line(scene,[[x,.005,z],[x+.012,.005,z+.56]],trim,.005);
    }
  }
  if(index<3) {
    box(scene,ink,[-1.26,3.88,-.841],[1.31,1.53,.075]);
    box(scene,toon('#6f9b98'),[-1.26,3.88,-.790],[1.19,1.41,.039]);
    box(scene,trim,[-1.26,3.88,-.761],[.054,1.34,.04]);
    box(scene,trim,[-1.26,3.88,-.761],[1.17,.055,.04]);
  } else {
    for(const x of [-1.54,2.27]) box(scene,trim,[x,2.45,-.75],[.16,4.88,.25]);
  }
}

function paintedShadow(scene) {
  const c=document.createElement('canvas');c.width=512;c.height=256;
  const d=c.getContext('2d');d.fillStyle='#30283b';d.filter='blur(2.1px)';
  d.beginPath();d.moveTo(510,224);d.bezierCurveTo(411,204,356,168,294,132);
  d.bezierCurveTo(246,103,237,80,221,57);d.quadraticCurveTo(212,40,205,48);
  d.quadraticCurveTo(195,56,210,84);d.quadraticCurveTo(215,98,211,101);
  d.quadraticCurveTo(183,91,169,69);d.quadraticCurveTo(158,52,149,59);
  d.quadraticCurveTo(141,67,162,93);d.quadraticCurveTo(173,107,171,109);
  d.quadraticCurveTo(141,103,121,86);d.quadraticCurveTo(101,74,96,85);
  d.quadraticCurveTo(94,99,136,121);d.quadraticCurveTo(162,137,166,150);
  d.quadraticCurveTo(144,143,127,148);d.quadraticCurveTo(109,158,146,171);
  d.bezierCurveTo(254,185,351,215,496,246);d.closePath();d.fill();
  const tex=new T.CanvasTexture(c);tex.colorSpace=T.SRGBColorSpace;
  const s=new T.Mesh(new T.PlaneGeometry(2.24,1.11),new T.MeshBasicMaterial({map:tex,transparent:true,opacity:0,depthWrite:false}));
  s.position.set(.99,2.39,-.865);
  scene.add(s);
  return s;
}

function mapSet(scene) {
  const stone=toon('#b8ad87');
  const slab=box(scene,stone,[.83,2.34,.85],[1.40,.15,.39],'map ledge');
  const post=box(scene,toon('#6b7b6c'),[1.37,1.14,.84],[.24,2.23,.29],'map ledge support');
  const bars=[];
  for(const z of [.65,1.03,2.05,2.43,2.81,3.19]) bars.push(box(scene,ink,[1.99,1.93,z],[.055,3.8,.075],'fence upright'));
  for(const y of [.21,3.53]) box(scene,ink,[1.994,y,1.92],[.060,.075,2.60]);
  const paper=new T.Group();scene.add(paper);
  const page=toon('#edcc8b');const second=toon('#f0dba7');
  box(paper,page,[-.205,0,0],[.41,.017,.48]);
  const fold=new T.Group();paper.add(fold);
  box(fold,second,[.186,0,0],[.372,.017,.48]);
  line(paper,[[-.369,.019,.14],[-.243,.019,.063],[-.188,.019,-.044],[-.061,.019,-.082]],wood,.011);
  line(fold,[[.03,.019,-.08],[.164,.019,-.081],[.228,.019,.014],[.31,.019,.04]],wood,.009);
  const seal=new T.Group();seal.rotation.x=-Math.PI/2;seal.position.set(.218,.024,.029);fold.add(seal);
  stamp(seal,0,0,0,.068);
  const wind=new T.Group();scene.add(wind);
  for(let i=0;i<3;i++) {
    line(wind,[[0,i*.12,0],[.37,.047+i*.12,.01],[.73,i*.12,0]],cream,.008);
  }
  return {paper,fold,wind,solids:[slab,post,...bars]};
}

function signSet(scene) {
  const pivot=new T.Group();pivot.position.set(.48,4.19,1.51);scene.add(pivot);
  for(const x of [-.39,.39]) box(pivot,ink,[x,-.60,0],[.041,1.20,.044]);
  const plank=box(pivot,wood,[0,-1.26,0],[1.19,.37,.10],'swinging sign');
  box(pivot,toon('#bf9d71'),[0,-1.26,.057],[1.075,.277,.018]);
  stamp(pivot,-.302,-1.262,.075,.083);
  line(pivot,[[-.103,-1.254,.076],[.36,-1.254,.076],[.27,-1.15,.076]],ink,.014);
  line(pivot,[[.36,-1.254,.076],[.27,-1.351,.076]],ink,.014);
  const beam=box(scene,ink,[.48,4.86,.34],[.13,.13,2.42],'sign bracket');
  box(scene,ink,[.48,4.525,1.51],[.062,.63,.067]);
  const axle=box(scene,ink,[.48,4.19,1.51],[.87,.075,.075],'sign axle');
  const key=brassKey(scene);key.scale.setScalar(.65);
  return {pivot,key,plank,solids:[beam,axle]};
}

function doorSet(scene) {
  const frame=toon('#455b63');
  const left=box(scene,frame,[-.70,1.96,1.13],[.16,3.92,.24],'left door jamb');
  const right=box(scene,frame,[1.73,1.96,1.13],[.16,3.92,.24],'right door jamb');
  box(scene,frame,[.51,3.95,1.13],[2.59,.18,.24]);
  box(scene,toon('#302a39'),[.52,1.96,-.78],[2.28,3.82,.075]);
  const leaf=new T.Group();leaf.position.set(1.65,0,1.13);scene.add(leaf);
  const panel=box(leaf,toon('#64877e'),[-.656,1.94,0],[1.31,3.87,.14],'moving service door');
  for(const y of [1.16,2.86]) box(leaf,frame,[-.654,y,.076],[1.035,1.13,.023]);
  for(const y of [1.16,2.86]) box(leaf,toon('#789187'),[-.654,y,.092],[.925,1.015,.017]);
  box(leaf,brass,[-1.323,2.66,.010],[.036,.208,.113]);
  box(leaf,ink,[-1.349,2.65,.031],[.015,.059,.035]);
  const key=brassKey(scene);key.scale.setScalar(.62);
  const fragment=box(scene,brass,[0,0,0],[.13,.042,.039]);
  return {leaf,key,fragment,panel,solids:[left,right]};
}

function clockFace(parent,x,y,z,radius) {
  disk(parent,ink,x,y,z,radius+.058,.09);
  disk(parent,brass,x,y,z+.06,radius,.051);
  disk(parent,cream,x,y,z+.098,radius*.90,.035);
  for(let i=0;i<12;i++){
    const a=i*Math.PI/6;
    line(parent,[[x+Math.sin(a)*radius*.71,y+Math.cos(a)*radius*.71,z+.122],
      [x+Math.sin(a)*radius*.83,y+Math.cos(a)*radius*.83,z+.122]],wood,.009);
  }
  line(parent,[[x-.15*radius,y-.15*radius,z+.129],[x,y,z+.129],[x+.36*radius,y+.52*radius,z+.129]],ink,.024);
  line(parent,[[x-.34*radius,y+.67*radius,z+.123],[x-.16*radius,y+.23*radius,z+.123],
    [x+.03*radius,y+.10*radius,z+.123],[x+.16*radius,y-.36*radius,z+.123],[x+.49*radius,y-.62*radius,z+.123]],wood,.010);
  line(parent,[[x+.03*radius,y+.10*radius,z+.123],[x+.31*radius,y+.26*radius,z+.123]],wood,.008);
}

function clockSet(scene,finale) {
  const trim=toon('#5a4d66');
  box(scene,trim,[1.05,2.49,-.36],[1.72,4.1,.60]);
  box(scene,toon('#46384b'),[1.05,2.40,-.032],[1.48,3.75,.096]);
  clockFace(scene,1.04,finale?2.82:3.14,.032,.59);
  if(finale) return lampSet(scene);
  const rails=[2.39,3.89].map((y)=>box(scene,trim,[1.73,y,.425],[1.32,.060,.77],'clock cover rail'));
  const cover=box(scene,toon('#7a687e'),[1.18,3.14,.81],[1.37,1.44,.105],'clock cover');
  box(cover,trim,[.068,0,.075],[.87,.046,.045]);
  box(cover,brass,[-.825,0,.072],[.29,.091,.095]);
  const pivot=new T.Group();pivot.position.set(.76,4.00,1.09);scene.add(pivot);
  box(pivot,wood,[0,-.66,0],[.047,1.32,.064]);
  disk(pivot,brass,0,-1.32,0,.225,.103);
  disk(pivot,cream,0,-1.32,.056,.157,.013);
  return {cover,pivot,solids:rails};
}

function lampSet(scene) {
  const at=[-.39,1.59,1.72];
  const group=new T.Group();group.position.set(...at);scene.add(group);
  const base=box(group,wood,[0,-1.53,0],[.40,.12,.35],'lamp base');
  box(group,ink,[0,-.76,0],[.063,1.53,.063]);
  const shade=mesh(group,new T.CylinderGeometry(.14,.28,.22,28,1,true),brass,true);
  shade.position.y=.16;
  const bulb=oval(group,new T.MeshBasicMaterial({color:'#f7ce83'}),[0,.071,0],[.16,.078,.16]);
  bulb.castShadow=false;
  const lamp=new T.PointLight('#ffbe76',27,12,2);
  lamp.position.set(at[0],at[1]+.10,at[2]);scene.add(lamp);
  const pattern=new T.Group();scene.add(pattern);
  disk(pattern,new T.MeshBasicMaterial({color:'#282032',transparent:true,opacity:.72}),0,0,0,1,.006).castShadow=false;
  const crown=mesh(pattern,new T.TorusGeometry(.31,.092,8,27),new T.MeshBasicMaterial({color:'#282032',transparent:true,opacity:.66}));
  crown.position.y=1.17;crown.castShadow=false;
  const c=document.createElement('canvas');c.width=c.height=256;
  const d=c.getContext('2d');
  const halo=d.createRadialGradient(123,119,5,128,128,123);
  halo.addColorStop(0,'rgba(247,187,133,0.86)');halo.addColorStop(.58,'rgba(225,156,110,0.66)');
  halo.addColorStop(1,'rgba(203,133,100,0)');d.fillStyle=halo;d.fillRect(0,0,256,256);
  const texture=new T.CanvasTexture(c);texture.colorSpace=T.SRGBColorSpace;
  const litWall=new T.Mesh(new T.PlaneGeometry(2.05,1.65),new T.MeshBasicMaterial({map:texture,transparent:true,depthWrite:false}));
  scene.add(litWall);litWall.renderOrder=1;pattern.renderOrder=2;
  return {lamp,bulb,pattern,litWall,solids:[base]};
}

export function buildSet(scene,number) {
  const index=number-24;
  walls(scene,index);
  const stage=[()=>mapSet(scene),()=>signSet(scene),()=>doorSet(scene),()=>clockSet(scene,false),()=>clockSet(scene,true)][index]();
  return {...stage,shadow:paintedShadow(scene)};
}
