import * as T from 'three';
import { createMotionHero } from './character.js';
import { createMotionCat } from './cat.js';
import { sceneBoundaries } from './shot-boundaries.js';
import { buildSet } from './cracked-watch-sets.js';
import { beat,blocking,ease,VISION } from './cracked-watch-motion.js';

const W=540,H=960,LAST=539,NEXT=514;
const index=Number(window.episode)-24;
const canvas=document.createElement('canvas');canvas.width=W;canvas.height=H;document.body.append(canvas);
const d=canvas.getContext('2d',{alpha:false});
const first=document.createElement('canvas');first.width=W;first.height=H;
const renderer=new T.WebGLRenderer({antialias:true,preserveDrawingBuffer:true});
renderer.setSize(W,H,false);
renderer.shadowMap.enabled=true;renderer.shadowMap.type=T.PCFShadowMap;
const scene=new T.Scene();scene.background=new T.Color('#978f86');
const sky=new T.HemisphereLight('#f6e4cf','#a7c1c0',index===4?1.2:1.47);scene.add(sky);
const sun=new T.DirectionalLight(index<3?'#ffe4b5':'#ecc4d0',index===4?1.25:1.84);
sun.position.set(-3.1,8.2,5.9);sun.castShadow=true;
sun.shadow.mapSize.set(768,768);sun.shadow.normalBias=.024;sun.shadow.bias=-.00013;
sun.shadow.camera.left=sun.shadow.camera.bottom=-5;sun.shadow.camera.right=sun.shadow.camera.top=5;
scene.add(sun);
const fill=new T.DirectionalLight('#bfd6e1',.58);fill.position.set(3.8,6,-2.4);scene.add(fill);
const camera=new T.OrthographicCamera(-1,1,1,-1,.1,60);
const stage=buildSet(scene,index+24);
const hero=createMotionHero(scene,{contactHands:true});
const cat=createMotionCat(scene);
const collisions=sceneBoundaries(stage.solids,{Hero:hero.root,Cat:cat.root});
const movingHit=index===1?sceneBoundaries([stage.plank],{Hero:hero.root,Cat:cat.root},{movingSolids:true}):
  index===2?sceneBoundaries([stage.panel],{Hero:hero.root,Cat:cat.root},{movingSolids:true}):
  index===3?sceneBoundaries([stage.cover],{Hero:hero.root,Cat:cat.root},{movingSolids:true}):()=>[];

function view(n,retry){
  const wide=[[.79,2.29,.70,2.80],[.69,2.45,.66,2.72],[.80,2.19,.82,2.58],
    [.60,2.49,.66,2.67],[.80,2.55,.73,2.65]][index];
  const action=[[.36,2.48,.88,1.35],[.53,2.99,1.13,1.49],[.58,2.18,.82,2.47],
    [.71,2.95,.74,1.56],[.77,2.68,.58,1.85]][index];
  let values=n<28||n>=143?wide:action;
  let off=[-4.51,1.01,7.85];
  if(!retry&&index===0&&n>=81&&n<124){
    values=[.96+1.12*ease(n,81,104),2.72,1.29,1.21];off=[-2.5,1.13,7.6];
  }
  if(retry&&n>=211&&n<282&&index===0){values=[.57,.53,2.12,1.33];off=[-4.2,4.3,4.9];}
  if(retry&&n>=171&&index===3){values=[.66,2.89,.63,1.93];}
  if(retry&&n>=205&&index===4){values=[.72,2.63,.66,2.08];}
  const [x,y,z,half]=values;
  camera.left=-half*W/H;camera.right=half*W/H;camera.top=half;camera.bottom=-half;
  camera.position.set(x+off[0],y+off[1],z+off[2]);camera.lookAt(x,y,z);camera.updateProjectionMatrix();
}

function shot(frame){
  const moment=blocking(stage,frame,index);
  hero.apply(moment.pose);
  cat.apply(moment.cat);
  view(moment.n,moment.retry);
  return moment;
}

const paper='#f3ddb8',ink='#28232e';
function border(frame){
  d.lineWidth=10;d.strokeStyle='#312631';d.strokeRect(4,4,W-8,H-8);
  d.lineWidth=2;d.strokeStyle='#e5ca9f';d.strokeRect(12,12,W-24,H-24);
  const empty=(frame>=beat[index].fail&&frame<VISION)||(frame>=VISION&&frame<VISION+30);
  if(index>=3&&frame>=VISION+30) return;
  d.fillStyle=ink;d.fillRect(28,48,108,35);d.strokeStyle=paper;d.strokeRect(28,48,108,35);
  d.fillStyle=empty?'#775464':'#dc8084';
  d.beginPath();d.moveTo(39,61);d.lineTo(44,57);d.lineTo(49,61);d.lineTo(54,57);d.lineTo(59,61);
  d.lineTo(59,67);d.lineTo(49,75);d.lineTo(39,67);d.closePath();d.fill();
  d.fillStyle=empty?'#78596a':'#a5c6aa';d.fillRect(66,61,56,8);
}

function clockInset(x,y,r,small){
  d.strokeStyle=ink;d.lineWidth=2.7;
  d.beginPath();d.arc(x,y,r,0,Math.PI*2);d.fillStyle=small?'#b58555':'#d5aa67';d.fill();d.stroke();
  d.beginPath();d.arc(x,y,r*.82,0,Math.PI*2);d.fillStyle='#f3db9e';d.fill();d.stroke();
  d.beginPath();d.moveTo(x-r*.32,y-r*.57);d.lineTo(x-r*.11,y-r*.12);d.lineTo(x+r*.083,y-r*.07);
  d.lineTo(x+r*.17,y+r*.32);d.lineTo(x+r*.45,y+r*.53);d.moveTo(x+r*.08,y-r*.07);d.lineTo(x+r*.42,y-r*.28);d.stroke();
}

function clues(frame){
  const show=ease(frame,index===0?442:435,index===0?453:451)*(1-ease(frame,493,NEXT));
  if(!show||![0,3].includes(index))return;
  d.save();d.globalAlpha=show;d.translate(320,110);
  d.fillStyle=ink;d.fillRect(0,0,176,103);d.fillStyle='#d8b688';d.fillRect(5,5,166,93);
  d.strokeStyle='#896450';d.strokeRect(10,10,156,83);
  if(index===3){clockInset(54,54,24,true);clockInset(126,53,32,false);}
  else {
    d.fillStyle='#efce89';d.fillRect(27,23,121,59);d.strokeStyle='#8d5144';d.lineWidth=3;
    d.beginPath();d.moveTo(38,69);d.lineTo(66,56);d.lineTo(79,60);d.lineTo(97,43);d.lineTo(118,49);d.stroke();
    d.beginPath();d.moveTo(109,49);d.lineTo(124,36);d.lineTo(139,49);d.lineTo(124,64);d.closePath();d.stroke();
  }
  d.restore();
}

function render(frame){
  if(frame===LAST){d.drawImage(first,0,0);return;}
  const moment=shot(frame);
  renderer.render(scene,camera);
  d.filter=frame>=165&&frame<183?'saturate(.72) contrast(1.13)':'none';
  d.drawImage(renderer.domElement,0,0);d.filter='none';
  if(index===4&&!moment.retry){
    d.fillStyle=`rgba(30,24,37,${.66*ease(moment.n,94,112)})`;
    d.fillRect(0,0,W,H);
  }
  border(frame);
  if(frame>=VISION&&frame<165){d.strokeStyle='#aa626c';d.lineWidth=7;d.strokeRect(16,16,W-32,H-32);}
  if(frame>=165&&frame<183){
    d.globalAlpha=.20;
    const offset=(frame%3-1)*4;
    d.drawImage(renderer.domElement,18,323,W-36,66,18+offset,323,W-36,66);
    d.drawImage(renderer.domElement,19,567,W-38,67,19-offset,567,W-38,67);
    d.fillStyle='#402c4a';for(let y=14+frame%5;y<H-14;y+=5)d.fillRect(14,y,W-28,1);
    d.globalAlpha=1;
    d.fillStyle=ink;d.fillRect(170,105,200,54);d.strokeStyle=paper;d.lineWidth=2;d.strokeRect(170,105,200,54);
    d.font='bold 24px Consolas';d.fillStyle=paper;d.textAlign='center';d.fillText(index>=3?'«  REWIND':'«  RETRY',270,139);d.textAlign='start';
  }
  clues(frame);
  if(frame>=NEXT){
    const edge=Math.round(W*(1-ease(frame,NEXT-1,LAST)));
    if(edge<W){d.drawImage(first,edge,0,W-edge,H,edge,0,W-edge,H);d.fillStyle=ink;d.fillRect(Math.max(0,edge-12),0,15,H);}
  }
  if(frame===0)first.getContext('2d').drawImage(canvas,0,0);
}

window.captureFrames=(frames)=>frames.map((frame)=>{render(frame);return canvas.toDataURL('image/jpeg',.94).split(',')[1];});
window.inspectFrames=(frames)=>frames.map((frame)=>{
  const moment=shot(frame);
  hero.root.updateMatrixWorld(true);
  const errors=['LeftHand','RightHand'].map((name,i)=>{
    const target=moment.pose.contactTargets[i];
    return target?target.anchor.distanceTo(hero.root.getObjectByName(name).localToWorld(target.offset.clone())):0;
  });
  const stages=movingHit().flatMap((hit)=>{
    if(index!==2||!moment.retry||moment.n<55||moment.n>217||hit.actor!=='Hero') return [hit];
    const parts=hit.parts.filter((part)=>part!=='RightFoot');
    return parts.length?[{...hit,parts}]:[];
  });
  return {frame,n:moment.n,errors,overlaps:[...collisions(),...stages]};
});
render(0);window.shotReady=true;
