import * as T from 'three';
import { catalog,SPECS } from './motions.js';
import { WATCH_LUG } from './pose.js';
import beat from './cracked-watch-cues.json';

export const TOTAL=540,FORK=36,VISION=153,RELOAD=198;
export { beat };
const catClips=Object.fromEntries(catalog.cat.map((clip)=>[clip.id,clip]));
const V=(x,y,z)=>new T.Vector3(x,y,z);
const rOffset=V(.012,.253,-.012);
const lOffset=V(0,.105,.038);
const mix=T.MathUtils.lerp;
export function ease(n,a,b){const t=T.MathUtils.clamp((n-a)/(b-a),0,1);return t*t*(3-2*t);}

function orientation(direction,normal){
  const y=V(...direction).normalize();const x=y.clone().cross(V(...normal)).normalize();
  return new T.Quaternion().setFromRotationMatrix(new T.Matrix4().makeBasis(x,y,x.clone().cross(y)));
}
const restRight=orientation([.13,-.96,.22],[0,0,1]);
const restLeft=orientation([-.03,-.96,.22],[0,0,1]);
const held=orientation([.016,.51,.86],[0,1,0]);
const down=orientation([-.34,-.56,.751],[0,1,0]);
const cover=orientation([.43,.84,.16],[0,0,-1]);
const homeRight=V(.647,1.866,.118).add(rOffset.clone().applyQuaternion(restRight));
const homeLeft=V(-.649,1.864,.117).add(lOffset.clone().applyQuaternion(restLeft));

function right(p,anchor,amount,angle=held){
  if(amount<=0)return;
  p.contactTargets[1]={anchor:homeRight.clone().lerp(anchor,amount),orientation:restRight.clone().slerp(angle,amount),
    offset:rOffset,pole:V(.69,.42,-.78)};
  p.fingers[1]=mix(.25,.83,amount);
}
function left(p,anchor,amount){
  if(amount<=0)return;
  p.contactTargets[0]={anchor:homeLeft.clone().lerp(anchor,amount),orientation:restLeft.clone().slerp(cover,amount),
    offset:lOffset,pole:V(-.79,-.78,-.35)};
  p.openPalm=amount>.46;
}

export function source(frame,index){
  if(frame===539) return {n:0,retry:false};
  if(frame<VISION) return {n:frame,retry:false};
  if(frame<VISION+12) return {n:index===4?102:111,retry:false};
  if(frame<VISION+30) return {n:[103,85,65,47][Math.floor((frame-VISION-12)*4/18)],retry:false};
  if(frame<RELOAD) return {n:FORK,retry:false};
  return {n:frame-RELOAD+FORK,retry:true};
}

function catPose(index,n,retry){
  const start=[V(.89,0,2.12),V(1.32,0,2.14),V(1.21,0,2.23),V(1.12,0,2.15),V(1.12,0,1.61)][index];
  const walk=retry?ease(n,182,218):0;
  const tap=retry&&n>=224&&n<278;
  const pose=retry&&n>=182&&n<218?catClips.walk.sample(((n-182)/30)%1.09):
    tap?(index===0?catClips['paw-tap'].sample((n-224)/54*1.82):catClips.look.sample((n-224)/54*2.85)):catClips.idle.sample(n/30%3);
  const end=[V(.73,0,2.21),V(.84,0,1.98),V(.46,0,1.90),V(1.06,0,1.86),V(.93,0,1.58)][index];
  start.lerp(end,walk);
  const look=retry?ease(n,170,218):0;
  return {...pose,travel:start.toArray(),yaw:-.67-look*(index===0?.77:1.16),
    hip:pose.hip-(index===0&&tap?.105*ease(n,233,252)*(1-ease(n,261,277)):0),
    head:[pose.head[0]+(index===0?.10:-.22)*look,pose.head[1]+.13*look,pose.head[2]],
    tail:[pose.tail[0],pose.tail[1]+Math.sin(n*.10)*.12,pose.tail[2]]};
}

export function blocking(stage,frame,index){
  const {n,retry}=source(frame,index);
  const prep=retry?ease(n,FORK,57):0;
  const focus=ease(n,23,60), settle=ease(n,90,142);
  const pose={...SPECS.hero,fingers:[.25,.25],contactTargets:[null,null],
    head:[.065+.20*focus-.16*settle,.08+.22*focus,0],
    blink:n>=18&&n<=20||n>=131&&n<=133?1:0};
  const cat=catPose(index,n,retry);
  stage.shadow.position.set(1.02,2.32,-.855);
  stage.shadow.rotation.set(0,0,0);
  stage.shadow.scale.set(1,1,1);
  stage.shadow.material.opacity=0;
  const strong=ease(n,51,71)*(1-ease(n,96,136));
  const mystery=retry?ease(n,176,224)*(1-ease(n,288,312)):0;

  if(index===0){
    const slide=retry?0:ease(n,64,105);
    const flutter=retry?0:ease(n,66,78)*(1-ease(n,112,141));
    const place=retry?ease(n,147,207):0;
    const height=retry?2.438-.023*prep:2.438+.44*slide+.10*Math.sin(n*.62)*flutter;
    const leave=retry?ease(n,147,175):0;
    stage.paper.position.set(retry?mix(.50,.13,place):.50+2.12*slide,
      retry?mix(height,.042,ease(n,172,207)):height,retry?mix(.84,2.22,mix(leave,place,.45)):.84+.66*slide);
    stage.paper.rotation.set(-.28*flutter,1.44*slide,.49*flutter);
    stage.fold.rotation.z=.20+(.56*Math.sin(n*.63)+.35)*flutter-.16*prep;
    stage.wind.position.set(.26+.55*slide,2.60,1.12);
    stage.wind.visible=(!retry&&n>=62&&n<100)||(retry&&n>=58&&n<75);
    const lift=ease(n,24,48), reach=ease(n,43,65), back=ease(n,retry?131:73,retry?151:108);
    const goal=V(.40,2.96,.36).lerp(V(retry?.485:.76,2.465,.836),reach).lerp(V(.45,2.95,.38),back);
    right(pose,goal,lift*(1-ease(n,retry?154:104,retry?186:136)),down);
    pose.head[1]+=.57*slide;
    pose.spine=[.043*focus+.17*place,0,0];
    pose.hip=-.46*place;
    pose.head[0]+=.35*place;
    stage.shadow.material.opacity=.22*mystery;
  } else if(index===1){
    const angle=.42*ease(n,44,68)*(1-ease(n,72,123))-.15*ease(n,100,126)*(1-ease(n,128,149));
    stage.pivot.rotation.x=angle;
    const duck=retry?prep*(1-ease(n,104,143)):0;
    const handPoint=V(.48,2.45,.71).lerp(V(.44,2.99,.862),ease(n,24,64)).lerp(V(.49,2.105,.72),duck);
    const lose=retry?0:ease(n,66,90);
    const keyHold=handPoint.clone().add(V(.001,-.041,.025));
    stage.key.position.copy(keyHold);
    if(!retry) stage.key.position.add(V(.43*lose,-2.66*lose**1.20,.50*lose));
    stage.key.rotation.set(-.15-1.02*lose,.12+2.37*lose,-.22+2.35*lose);
    right(pose,handPoint,1-ease(n,retry?300:69,retry?345:105));
    pose.hip=-.48*duck;
    pose.spine=[.055-.37*duck-.10*lose,0,0];
    pose.head=[.11+.12*duck-.19*strong,.19,-.08*duck];
    stage.shadow.position.set(1.10,2.99,-.852);
    stage.shadow.rotation.z=-.35;
    stage.shadow.material.opacity=Math.max(.27*strong,.64*mystery);
  } else if(index===2){
    const close=ease(n,57,76);
    stage.leaf.rotation.y=mix(.35,retry?.18:0,close);
    stage.leaf.updateMatrixWorld(true);
    const socket=stage.leaf.localToWorld(V(-1.555,2.65,.041));
    const breakKey=retry?0:ease(n,72,99);
    stage.key.position.copy(socket).add(V(0,.009,-.018));
    stage.key.rotation.set(.10,stage.leaf.rotation.y,.08+1.15*breakKey+(.41*close*prep));
    stage.key.visible=retry||n<82;
    stage.fragment.visible=!retry&&n>=72&&n<=110;
    stage.fragment.position.copy(socket).add(V(-.42*breakKey,-2.38*breakKey,.45*breakKey));
    stage.fragment.rotation.z=-6*breakKey;
    const back=ease(n,retry?110:71,retry?158:103);
    const goal=V(.39,2.91,.64).lerp(socket.clone().add(V(-.089,.018,.039)),ease(n,29,60)).lerp(V(.38,2.83,.62),back);
    right(pose,goal,ease(n,22,55)*(1-ease(n,136,159)),down);
    if(pose.contactTargets[1]) pose.contactTargets[1].pole=V(-1,.24,-.23);
    const brace=prep*(1-ease(n,177,217));
    pose.travel=[0,0,.426];
    pose.hip=-.18*brace;
    pose.spine=[.045*brace-.12*strong*(1-prep),0,.033*brace];
    pose.feet=[[-.267,.209,.055],[.267+.025*brace,.209+.11*Math.sin(Math.PI*brace),.07+.49*brace]];
    pose.head[1]+=.48*mystery;
    stage.shadow.position.set(.98,2.84,-.847);
    stage.shadow.material.opacity=Math.max(.45*strong,.58*mystery);
  } else if(index===3){
    const swing=-.30+.75*Math.sin((n-68)/17);
    stage.pivot.rotation.z=swing;
    const slide=retry?ease(n,99,145):0;
    stage.cover.position.x=1.18+1.43*slide;
    const danger=retry?0:ease(n,38,65)*(1-ease(n,69,101));
    const reach=retry?ease(n,91,103)*(1-ease(n,112,133)):0;
    const catchHandle=V(.266+1.43*slide,3.14,.944);
    const gripPoint=V(.39,3.09,.34).lerp(V(.21,2.79,.94),danger).lerp(catchHandle,
      retry?ease(n,97,104)*(1-ease(n,113,130)):0);
    right(pose,gripPoint,Math.max(danger,reach));
    if(pose.contactTargets[1]) pose.contactTargets[1].pole=V(-.51,.62,-.67);
    pose.head=[.15,.29+.19*slide,.035*(1-prep)*strong];
    pose.spine=[.055-.12*strong*(1-prep),0,0];
    const showWatch=retry?ease(n,167,204):0;
    if(showWatch>0){
      const watch=V(.29,2.91,.657);
      pose.watch=watch.toArray();
      right(pose,watch.clone().add(V(0,WATCH_LUG,0)),showWatch);
    }
    stage.shadow.material.opacity=.30*mystery;
  } else {
    const watch=V(.33,2.85,.75);
    pose.watch=watch.toArray();
    pose.watchYaw=-.13;
    right(pose,watch.clone().add(V(0,WATCH_LUG,0)),1);
    left(pose,watch.clone().add(V(-.044,-.023,.082)),prep*(1-.26*ease(n,262,284)*(1-ease(n,296,320))));
    pose.head=[.195+.12*prep-.19*strong,.20+.36*mystery,.02];
    const escape=(retry?.07:1)*ease(n,56,94);
    const lampOut=(retry?0:ease(n,91,112));
    stage.lamp.intensity=27*(1-.98*lampOut);
    stage.bulb.material.color.set(lampOut>.7?'#664956':'#f7ce83');
    const wall=.043;
    const factor=(wall-stage.lamp.position.z)/(watch.z-stage.lamp.position.z);
    const cast=stage.lamp.position.clone().lerp(watch,factor);
    stage.pattern.position.copy(cast);
    stage.pattern.scale.setScalar(factor*.149);
    stage.pattern.visible=lampOut<.75;
    stage.litWall.position.set(cast.x+.11,cast.y-.08,.036);
    stage.litWall.material.opacity=.94*(1-lampOut);
    stage.shadow.position.set(cast.x+.03+.63*escape,cast.y-.03-.36*escape,.048);
    stage.shadow.scale.set(.33+.81*escape,.37+.32*escape,1);
    stage.shadow.rotation.z=.19-.76*escape;
    stage.shadow.renderOrder=3;
    stage.shadow.material.opacity=.84*escape*(1-.40*lampOut)+.16*mystery;
  }
  return {n,retry,pose,cat};
}
