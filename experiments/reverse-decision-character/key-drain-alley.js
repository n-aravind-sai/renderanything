import * as THREE from 'three';
import { line,mesh,oval,toon } from './character.js';

export const LEDGE=2.51;
export const SLOT=new THREE.Vector3(.29,0,1.48);
export const KEY_HOME=new THREE.Vector3(.17,LEDGE+.031,.914);
export const GRAB=new THREE.Vector3(.17,2.204,1.093);

function canvasTexture(colors) {
  const tile=document.createElement('canvas');
  tile.width=tile.height=256;
  const d=tile.getContext('2d');
  let seed=73423;
  function random(){seed=(1664525*seed+1013904223)>>>0;return seed/4294967296;}
  d.fillStyle=colors[0];d.fillRect(0,0,256,256);
  for(let i=0;i<4900;i++) {
    d.fillStyle=colors[1+Math.floor(random()*3)];
    d.globalAlpha=.075+random()*.14;
    d.fillRect(random()*256,random()*256,.4+random()*2.5,.5+random()*1.4);
  }
  for(let i=0;i<27;i++) {
    const x=random()*260,y=random()*260;
    d.strokeStyle=colors[2];d.lineWidth=.6;
    d.beginPath();d.moveTo(x,y);d.quadraticCurveTo(x+4,y+3,x+9,y+2);d.stroke();
  }
  const texture=new THREE.CanvasTexture(tile);
  texture.colorSpace=THREE.SRGBColorSpace;
  texture.wrapS=texture.wrapT=THREE.RepeatWrapping;
  return texture;
}

function box(parent,material,position,size,outline=true) {
  const thing=mesh(parent,new THREE.BoxGeometry(...size),material,outline);
  thing.position.set(...position);
  thing.castShadow=true;
  thing.receiveShadow=true;
  return thing;
}

function onFront(parent,material,points){
  const s=new THREE.Shape();
  points.forEach(([x,y],i)=>i===0?s.moveTo(x,y):s.lineTo(x,y));
  const sign=mesh(parent,new THREE.ShapeGeometry(s),material);
  sign.castShadow=false;
  sign.position.z=-.698;
  return sign;
}

export function alley(scene) {
  const plaster=toon('#b3bc9e');
  plaster.map=canvasTexture(['#e8d9b4','#8f9b85','#a0aa89','#fbeece']);
  plaster.map.repeat.set(7,3);
  const stucco=toon('#c5bd98');
  const brick=toon('#879789');
  const shadow=toon('#657f78');
  const trim=toon('#597268');
  const charcoal=toon('#3c4547');
  const floorInk=toon('#67646b');
  const slab=toon('#c2b191');
  const pale=toon('#e2c8a6');
  const pavement=toon('#a49b88');
  const glass=toon('#486f75');
  const detail=toon('#ad977c');
  const bronze=toon('#9b8268');
  pavement.map=canvasTexture(['#d3c8a6','#a69981','#918877','#e4d3a5']);
  pavement.map.repeat.set(7,7);
  const wall=box(scene,plaster,[0,3.1,-.82],[15,6.2,.22],false);
  wall.castShadow=false;
  box(scene,trim,[0,.44,-.681],[15,.88,.052],false);
  box(scene,brick,[0,.93,-.664],[15,.15,.094]);

  const z=-.651;
  for(let row=0;row<3;row++) {
    for(let column=-10;column<=11;column++) {
      const x=(column+row%2*.5)*.71;
      const y=.15+row*.252;
      line(scene,[[x-.33,y+.08,z],[x,y+.053,z],[x+.34,y+.075,z]],shadow,.009);
      line(scene,[[x+.33,y-.12,z],[x+.34,y+.075,z]],shadow,.008);
    }
  }
  for (let i=0;i<67;i++) {
    const x=((i*169)%237)/44-2.85;
    const y=.92+((i*113)%205)/41;
    line(scene,[[x,y,z-.045],[x+.055,y+.01,z-.045],[x+.13,y-.013,z-.045]],i%5===0?shadow:stucco,.0035);
  }
  onFront(scene,stucco,[[-3.1,5.9],[-.24,6.1],[.67,3.02],[-2.78,1.40]]);
  // Sash and drawn crosshatching give the wall a readable inked outline at phone scale.
  const wx=-1.31;
  box(scene,charcoal,[wx,4.06,-.64],[1.30,1.66,.095]);
  box(scene,glass,[wx,4.06,-.575],[1.13,1.49,.063]);
  box(scene,pale,[wx,3.24,-.51],[1.47,.115,.24]);
  box(scene,trim,[wx,4.05,-.53],[.064,1.52,.06]);
  box(scene,trim,[wx,4.05,-.53],[1.17,.065,.06]);
  const reflection=toon('#759393');
  for(const s of [-1,1]) {
    line(scene,[[wx+s*.24-.08,4.57,-.539],[wx+s*.24+.11,4.71,-.539]],reflection,.016);
    line(scene,[[wx+s*.23-.06,4.43,-.538],[wx+s*.23+.16,4.59,-.538]],reflection,.008);
  }

  const ledge=[
    ['ledge slab',box(scene,slab,[.828,LEDGE-.08,.807],[1.37,.160,.346])],
    ['ledge lip',box(scene,pale,[.828,LEDGE-.033,.979],[1.34,.052,.035],false)],
    ['ledge support',box(scene,brick,[1.368,1.69,.708],[.25,1.49,.34])],
    ['ledge foot',box(scene,slab,[1.368,1.086,.71],[.39,.112,.46])],
    ['wall bracket',box(scene,brick,[1.368,1.22,-.012],[.29,.21,1.43])],
  ];
  ledge.forEach(([name,node])=>{node.name=name;});
  for(let i=0;i<19;i++) {
    const x=.172+i*.065;
    line(scene,[[x,LEDGE-.133,.982],[x+.052,LEDGE-.102,.983]],detail,.005);
    const j=x+.011;
    line(scene,[[j,LEDGE+.003,.73+(i%4)*.026],[j+.12,LEDGE+.003,.75+(i%4)*.026]],detail,.004);
  }
  // One missing middle bar leaves enough clearance for the key's bow.
  const sidewalk=new THREE.Shape();
  sidewalk.moveTo(-20,-20);sidewalk.lineTo(20,-20);sidewalk.lineTo(20,20);sidewalk.lineTo(-20,20);sidewalk.closePath();
  const hole=new THREE.Path();
  hole.absarc(SLOT.x,-SLOT.z,.363,0,2*Math.PI,true);
  sidewalk.holes.push(hole);
  const ground=mesh(scene,new THREE.ShapeGeometry(sidewalk,50),pavement);
  ground.rotation.x=-Math.PI/2;ground.receiveShadow=true;ground.castShadow=false;
  const throat = mesh(scene,new THREE.CylinderGeometry(.365,.31,.35,45,1,true),new THREE.MeshToonMaterial({color:'#35404b',side:THREE.BackSide}));
  throat.position.copy(SLOT);throat.position.y=-.174;
  const basin=mesh(scene,new THREE.CircleGeometry(.335,45),new THREE.MeshBasicMaterial({color:'#28313b'}));
  basin.position.copy(SLOT);basin.position.y=-.322;basin.rotation.x=-Math.PI/2;
  for(const [radius,tube,tone] of [[.354,.046,charcoal],[.398,.022,bronze]]) {
    const rim=mesh(scene,new THREE.TorusGeometry(radius,tube,10,60),tone,true);
    rim.position.copy(SLOT);rim.position.y=.01;rim.rotation.x=-Math.PI/2;
  }
  for(const x of [-.26,-.16,.16,.26]) {
    const width=Math.sqrt(.343**2-x*x)*2;
    box(scene,charcoal,[SLOT.x+x,.016,SLOT.z],[.037,.042,width],false);
  }
  for(let row=0;row<8;row++) {
    const z0=.24+row*.44;
    for(let col=-6;col<7;col++) {
      const x=(col+(row%2)*.45)*.57;
      if(Math.abs(x-SLOT.x)<.54&&Math.abs(z0-SLOT.z)<.53) continue;
      line(scene,[[x-.27,.005,z0],[x-.05,.005,z0+.011],[x+.28,.005,z0]],floorInk,.0054);
      line(scene,[[x+.278,.005,z0],[x+.283,.005,z0+.30]],floorInk,.0055);
    }
  }
  return ledge.map(([,node])=>node);
}

export function brassKey(scene) {
  const shape=new THREE.Shape();
  shape.moveTo(.10,.049);shape.lineTo(.367,.049);shape.lineTo(.367,-.046);
  shape.lineTo(.323,-.046);shape.lineTo(.323,-.094);shape.lineTo(.266,-.094);
  shape.lineTo(.266,-.049);shape.lineTo(.214,-.049);shape.lineTo(.214,-.078);
  shape.lineTo(.147,-.078);shape.lineTo(.147,-.055);shape.lineTo(.10,-.055);
  shape.bezierCurveTo(.066,-.130,-.099,-.144,-.135,-.040);
  shape.bezierCurveTo(-.189,.127,.069,.167,.10,.049);
  const cut=new THREE.Path();cut.absarc(-.048,0,.051,0,Math.PI*2,true);shape.holes.push(cut);
  const brass=toon('#dba857');
  const key=new THREE.Group();scene.add(key);
  const edges=toon('#956640');
  mesh(key,new THREE.ExtrudeGeometry(shape,{depth:.028,bevelEnabled:true,bevelSegments:2,bevelSize:.009,bevelThickness:.006,curveSegments:16}),[brass,edges]);
  const stamp=toon('#8b5840');
  line(key,[[.112,.013,.036],[.135,.036,.036],[.158,.011,.036],[.135,-.015,.036],[.112,.013,.036]],stamp,.0049);
  line(key,[[.19,.024,.036],[.27,.023,.036],[.34,.024,.036]],stamp,.0035);
  return key;
}

export function shadowDecal(scene) {
  const canvas=document.createElement('canvas');canvas.width=512;canvas.height=512;
  const d=canvas.getContext('2d');
  d.fillStyle='#212a32';d.filter='blur(4px)';
  d.beginPath();d.moveTo(483,503);d.bezierCurveTo(430,426,356,437,305,366);
  d.quadraticCurveTo(269,315,224,324);d.quadraticCurveTo(193,321,193,298);
  d.quadraticCurveTo(192,273,139,262);d.quadraticCurveTo(87,249,63,211);
  d.quadraticCurveTo(44,180,70,171);d.quadraticCurveTo(80,173,111,207);
  d.quadraticCurveTo(144,232,177,235);d.quadraticCurveTo(160,215,135,176);
  d.quadraticCurveTo(121,148,140,143);d.quadraticCurveTo(164,145,192,197);
  d.quadraticCurveTo(218,238,229,246);d.quadraticCurveTo(214,197,208,170);
  d.quadraticCurveTo(203,151,221,144);d.quadraticCurveTo(243,146,255,197);
  d.quadraticCurveTo(272,250,286,262);d.quadraticCurveTo(293,230,301,223);
  d.quadraticCurveTo(322,217,325,233);d.quadraticCurveTo(335,276,317,303);
  d.quadraticCurveTo(366,377,447,389);d.lineTo(512,420);d.closePath();d.fill();
  const map=new THREE.CanvasTexture(canvas);map.colorSpace=THREE.SRGBColorSpace;
  const paint=new THREE.MeshBasicMaterial({map,transparent:true,opacity:.0,depthWrite:false,polygonOffset:true,polygonOffsetFactor:-2});
  paint.onBeforeCompile=(shader)=>{
    shader.uniforms.drainCenter={value:new THREE.Vector2(SLOT.x,SLOT.z)};
    shader.vertexShader=shader.vertexShader.replace('#include <common>', '#include <common>\nvarying vec2 pavement;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\npavement=(modelMatrix*vec4(position,1.0)).xz;');
    shader.fragmentShader=shader.fragmentShader.replace('#include <common>',
      '#include <common>\nvarying vec2 pavement;\nuniform vec2 drainCenter;')
      .replace('#include <map_fragment>',
        '#include <map_fragment>\ndiffuseColor.a*=smoothstep(0.380,0.402,distance(pavement,drainCenter));');
  };
  const cast=new THREE.Mesh(new THREE.PlaneGeometry(1.61,1.23),paint);
  cast.rotation.x=-Math.PI/2;
  cast.rotation.z=-.39;
  cast.position.set(.99,.004,.29);
  scene.add(cast);
  return cast;
}
