import * as THREE from 'three';
import { createMotionHero } from './character.js';
import { createMotionCat } from './cat.js';
import { catalog,SPECS } from './motions.js';
import { alley,brassKey,GRAB,KEY_HOME,LEDGE,SLOT,shadowDecal } from './key-drain-alley.js';
import { sceneBoundaries } from './shot-boundaries.js';

const W=540,H=960;
const TAU=2*Math.PI;
const FORK=36,VISION=153,RELOAD=198,STRIKE=62,EDGE=73,CATCH=84;
const HOLD=514,LAST=539;
const INK='#28232e',PAPER='#f3ddb1';
const { Vector3,Quaternion }=THREE;
const rightOffset=new Vector3(.012,.257,-.012);
const leftOffset=new Vector3(0,.103,.039);

function eased(t,x,y) {
  const u=THREE.MathUtils.clamp((t-x)/(y-x),0,1);
  return u*u*(3-2*u);
}

function orientation(direction,front) {
  const y=new Vector3(...direction).normalize();
  const x=y.clone().cross(new Vector3(...front)).normalize();
  return new Quaternion().setFromRotationMatrix(new THREE.Matrix4().makeBasis(x,y,x.clone().cross(y)));
}

const rightRest=orientation([.13,-.96,.22],[0,0,1]);
const rightTouch=orientation([-.465,-.54,.702],[0,1,0]);
const leftRest=orientation([0,-.96,.23],[0,0,1]);
const leftHold=orientation([.12,0,1],[0,1,0]);
const rightHome=new Vector3(.647,1.866,.118).add(rightOffset.clone().applyQuaternion(rightRest));
const leftHome=new Vector3(-.649,1.864,.117).add(leftOffset.clone().applyQuaternion(leftRest));

function pictureFrame(frame){
  if(frame<VISION) return {n:frame,retry:false};
  if(frame<VISION+12) return {n:115,retry:false};
  if(frame<VISION+30) return {n:[100,87,66,48][Math.floor((frame-VISION-12)*4/18)],retry:false};
  if(frame<RELOAD) return {n:FORK,retry:false};
  return {n:FORK+frame-RELOAD,retry:true};
}

function state(n,retry){
  const slide=eased(n,STRIKE,EDGE);
  const fall=Math.max(0,(n-EDGE)/(CATCH-EDGE));
  const caught=retry&&n>=CATCH;
  const prep=retry?eased(n,FORK,67):0;
  const inspect=caught?eased(n,132,169):0;
  const aside=caught?eased(n,113,132):0;
  const forward=eased(n,5,58)*(1-eased(n,96,134));
  const recoil=retry?0:eased(n,73,99)*(1-eased(n,105,148));
  const key=KEY_HOME.clone();
  key.y=LEDGE+.031;
  key.z=THREE.MathUtils.lerp(KEY_HOME.z,1.057,slide);
  const tease=eased(n,6,16)*(1-eased(n,17,27));
  let tilt=-Math.PI/2+.073*tease;
  key.y+=.010*tease;
  let spin=0;
  if(n>EDGE){
    key.y-=(LEDGE+.031-GRAB.y)*fall*fall;
    key.z+=(GRAB.z-1.057)*fall+.35*eased(n,86,104);
    key.x+=.119*eased(n,87,105);
    spin=1.76*eased(n,EDGE,102);
    tilt+=1.00*eased(n,EDGE,102);
  }
  if(caught){
    key.set(THREE.MathUtils.lerp(GRAB.x,-.381,aside),THREE.MathUtils.lerp(GRAB.y,2.94,inspect),
      GRAB.z+.029*aside-.379*inspect);
    spin=.362*(1-eased(n,CATCH+3,99))+1.48*aside*(1-eased(n,150,173))+.19*inspect;
    tilt=-1.32-.25*eased(n,CATCH,102)+.94*inspect;
  }
  const curl=eased(n,EDGE+1,94);
  const lift=eased(n,26,47);
  const take=eased(n,42,STRIKE);
  const rightTarget=new Vector3(KEY_HOME.x-.037,LEDGE+.074,(n>=STRIKE?Math.min(key.z,1.073):KEY_HOME.z)-.110);
  const high=new Vector3(.46,2.93,.33);
  const knock=rightHome.clone().lerp(high,lift).lerp(rightTarget,take).lerp(high,curl).lerp(rightHome,eased(n,96,136));
  const rightQ=rightRest.clone().slerp(rightTouch,lift*(1-eased(n,91,130)));
  const rightPole=new Vector3(.49,-.85,-.41).lerp(new Vector3(.72,.48,-.73),lift*(1-eased(n,94,135)));
  const palm=caught?key.clone():leftHome.clone().lerp(GRAB,prep);
  const focus=eased(n,3,55);
  const lookToFloor=(retry?0:eased(n,78,106));
  const off=retry?eased(n,185,233)*(1-eased(n,275,318)):0;
  const p={...SPECS.hero,
    shift:.145*prep*(1-inspect*.67),hip:-.115*prep*(1-inspect*.71)-.026*forward,
    spine:[.102*forward+.154*prep*(1-inspect)-.12*recoil,.025,-.04*prep],
    head:[.055+.26*focus+.28*lookToFloor-.24*inspect-.11*recoil,.09+.26*focus-.58*aside+.24*off,-.052*prep+.055*recoil],
    headShift:.029*forward,
    fingers:[.27,.63*take*(1-curl)+.24],
    blink:(n>=24&&n<=26)||(n>=132&&n<=134)||(retry&&n>=248&&n<=250)?1:0,
    contactTargets:[
      prep>.0001?{anchor:palm,orientation:leftRest.clone().slerp(leftHold,prep),offset:leftOffset,pole:new Vector3(-.85,-.91,-.37)}:null,
      {anchor:knock,orientation:rightQ,offset:rightOffset,pole:rightPole},
    ],
    openPalm:prep>.28,
  };
  return {p,key,tilt,spin,caught};
}

const catMoves=Object.fromEntries(catalog.cat.map((m)=>[m.id,m]));
function catPose(n,retry){
  const t=n/30;
  const hold=catMoves.idle.sample(t%3);
  const enter=retry?eased(n,180,194):0;
  const advance=retry?THREE.MathUtils.clamp((n-194)/26,0,1):0;
  const step=n>194&&n<220&&retry?catMoves.walk.sample(((n-194)/30)%1.09):hold;
  let take=step;
  if(retry&&n>=237&&n<286) take=catMoves['paw-tap'].sample((n-237)/49*1.82);
  if(retry&&n>=286) take=catMoves['look'].sample(Math.min(2.85,(n-286)/35));
  const notice=(retry&&n>175)?.28*eased(n,176,193):0;
  const lower=retry?.16*eased(n,242,261)*(1-eased(n,274,285)):0;
  return {...take,
    travel:[1.71-.61*advance,0,2.03],yaw:-.64-.931*enter,
    hip:take.hip-lower,
    head:[take.head[0]+notice,take.head[1]+.13*Math.sin(t*2.6),take.head[2]],
    tail:[take.tail[0],take.tail[1]+.13*Math.sin(t*3.1),take.tail[2]],
  };
}

function view(camera,n,retry){
  // The fork always uses the same camera. The insert follows the failed key down to the grate.
  let aim,offset,half;
  if(n<27){
    aim=[.89,2.31,.82];offset=[-5.4,1.23,8.4];half=3.29;
  }else if(n<92||(retry&&n<124)){
    aim=[.10,2.50,.74];offset=[-4.44,1.61,7.48];half=1.18;
  }else if(!retry&&n<124){
    aim=[SLOT.x,.31,SLOT.z];offset=[-2.9,3.64,4.8];half=.91;
  }else if(!retry){
    aim=[.14,3.30,.42];offset=[-5.1,.20,8.6];half=1.74;
  }else if(n<176){
    aim=[.04,2.89,.50];offset=[-5.3,.76,8.5];half=1.98;
  }else if(n<222){
    aim=[.57,1.50,.78];offset=[-4.82,1.41,7.83];half=1.98;
  }else if(n<303){
    aim=[.94,.60,1.87];offset=[-4.15,3.17,4.6];half=1.62;
  }else {
    aim=[.08,2.75,.49];offset=[-5.25,.65,8.6];half=2.04;
  }
  const drift=eased(n,27,69)*(1-eased(n,82,111));
  const size=half-.027*drift;
  camera.left=-size*W/H;camera.right=size*W/H;camera.top=size;camera.bottom=-size;
  camera.position.set(aim[0]+offset[0],aim[1]+offset[1],aim[2]+offset[2]);
  camera.lookAt(...aim);
  camera.updateProjectionMatrix();
}

function inkFrame(d,frame){
  d.strokeStyle='#2e2932';d.lineWidth=10;d.strokeRect(4,4,W-8,H-8);
  d.strokeStyle='#ecd1ad';d.lineWidth=2;d.strokeRect(12,12,W-24,H-24);
  const early=frame<VISION;
  const empty=early&&frame>=STRIKE||frame>=VISION&&frame<VISION+30;
  d.fillStyle=INK;d.fillRect(28,48,110,37);d.strokeStyle=PAPER;d.lineWidth=2;d.strokeRect(28,48,110,37);
  d.fillStyle=empty?'#805062':'#da7e81';
  d.beginPath();d.moveTo(39,62);d.lineTo(44,58);d.lineTo(49,62);d.lineTo(54,58);d.lineTo(59,62);d.lineTo(59,68);d.lineTo(49,76);d.lineTo(39,68);d.closePath();d.fill();
  d.fillStyle=empty?'#725267':'#9bbd9c';d.fillRect(66,62,57,8);
}

function inset(d,frame){
  const show=eased(frame,466,472)*(1-eased(frame,503,514));
  if(!show) return;
  d.save();d.globalAlpha=show;d.translate(346,41);d.scale(.91,.91);
  d.fillStyle=INK;d.fillRect(0,0,174,107);d.fillStyle='#d4b288';d.fillRect(5,5,164,97);
  d.strokeStyle='#75493c';d.lineWidth=2;d.strokeRect(9,9,156,89);
  d.beginPath();d.moveTo(53,49);d.lineTo(144,46);d.lineTo(144,59);d.lineTo(130,59);d.lineTo(129,69);d.lineTo(119,69);d.lineTo(115,60);d.lineTo(58,61);d.closePath();
  d.fillStyle='#e1a957';d.strokeStyle=INK;d.lineWidth=3;d.fill();d.stroke();
  d.beginPath();d.arc(54,54,29,0,TAU);d.fill();d.stroke();
  d.beginPath();d.arc(53,54,10,0,TAU);d.fillStyle='#aa825e';d.fill();d.stroke();
  d.beginPath();d.moveTo(91,45);d.lineTo(101,55);d.lineTo(91,65);d.lineTo(81,55);d.closePath();d.strokeStyle='#7b4e3d';d.lineWidth=2;d.stroke();
  d.restore();
}

const stageCanvas=document.createElement('canvas');
stageCanvas.width=W;stageCanvas.height=H;
document.body.append(stageCanvas);
const d=stageCanvas.getContext('2d',{alpha:false});
const first=document.createElement('canvas');first.width=W;first.height=H;
const artist=new THREE.WebGLRenderer({antialias:true,alpha:false,preserveDrawingBuffer:true});
artist.setSize(W,H,false);
artist.shadowMap.enabled=true;artist.shadowMap.type=THREE.PCFShadowMap;
const scene=new THREE.Scene();scene.background=new THREE.Color('#8c9380');
scene.fog=new THREE.Fog('#9e9e85',12.8,22);
const camera=new THREE.OrthographicCamera(-1,1,1,-1,.1,55);
scene.add(new THREE.HemisphereLight('#ffefd8','#a2bdba',1.34));
const lamp=new THREE.DirectionalLight('#ffdfac',2.0);
lamp.position.set(-2.8,8.2,6.15);lamp.castShadow=true;
lamp.shadow.mapSize.set(1024,1024);lamp.shadow.normalBias=.019;lamp.shadow.bias=-.00011;
lamp.shadow.camera.left=lamp.shadow.camera.bottom=-5.25;
lamp.shadow.camera.right=lamp.shadow.camera.top=5.25;
scene.add(lamp);
const fill=new THREE.DirectionalLight('#bcdece',.63);fill.position.set(4.1,5.4,-2.1);scene.add(fill);
const ledge=alley(scene);
const hero=createMotionHero(scene,{contactHands:true});
const cat=createMotionCat(scene);
const key=brassKey(scene);
const shade=shadowDecal(scene);
const boundaryHits=sceneBoundaries(ledge,{Hero:hero.root,Cat:cat.root});

function shot(frame){
  const {n,retry}=pictureFrame(frame);
  const moment=state(n,retry);
  hero.apply(moment.p);
  cat.apply(catPose(n,retry));
  key.position.copy(moment.key);
  key.rotation.set(moment.tilt,moment.spin,0,'YXZ');
  key.visible=moment.key.y>-.25;
  const sign=retry?eased(n,180,213)*(1-eased(n,268,309)):.29*eased(n,76,99)*(1-eased(n,129,146));
  shade.material.opacity=.72*sign;
  shade.position.x=.38-.078*eased(n,250,283);
  shade.position.z=1.98-.08*eased(n,249,286);
  shade.rotation.z=-.45+.18*eased(n,197,243);
  view(camera,n,retry);
}

function render(frame){
  if(frame===LAST){d.drawImage(first,0,0);return;}
  shot(frame);
  artist.render(scene,camera);
  d.globalAlpha=1;
  d.filter=(frame>=VISION+12&&frame<VISION+30)?'saturate(0.7) contrast(1.13)':'none';
  d.drawImage(artist.domElement,0,0);
  d.filter='none';
  inkFrame(d,frame);
  if(frame>=VISION&&frame<VISION+12){
    d.strokeStyle=frame<VISION+5?'#c1616c':'#8c4b5c';d.lineWidth=9;d.strokeRect(16,16,W-32,H-32);
  }
  if(frame>=VISION+12&&frame<VISION+30){
    const displacement=(frame%4)*2-3;
    d.globalAlpha=.18;
    d.drawImage(artist.domElement,38,325,W-76,61,38+displacement,325,W-76,61);
    d.drawImage(artist.domElement,24,569,W-48,89,24-displacement,569,W-48,89);
    d.fillStyle='#4b284f';
    for(let y=13+frame%4;y<H-14;y+=5)d.fillRect(13,y,W-26,1);
    d.globalAlpha=1;
    if (Math.floor((frame-VISION-12)/4)!==1){
      d.fillStyle=INK;d.fillRect(169,105,202,54);d.strokeStyle=PAPER;d.lineWidth=2;d.strokeRect(169,105,202,54);
      d.fillStyle=PAPER;d.font='bold 25px Consolas';d.textAlign='center';d.fillText('«  RETRY',270,139);d.textAlign='start';
    }
  }
  inset(d,frame);
  if(frame>=HOLD){
    const x=Math.round(W*(1-eased(frame,HOLD-1,LAST)));
    if(x<W){
      d.drawImage(first,x,0,W-x,H,x,0,W-x,H);
      d.fillStyle=INK;d.fillRect(Math.max(0,x-12),0,17,H);
      d.fillStyle='#caab84';d.fillRect(x+5,12,2,H-24);
    }
  }
  if(frame===0) first.getContext('2d').drawImage(stageCanvas,0,0);
}

window.captureFrames=(frames)=>frames.map((frame)=>{render(frame);return stageCanvas.toDataURL('image/jpeg',.96).split(',')[1];});
window.inspectContacts=(frames)=>frames.map((frame)=>{
  const source=frame===LAST?0:frame;
  shot(source);
  const {n,retry}=pictureFrame(source);
  const {p}=state(n,retry);
  hero.root.updateMatrixWorld(true);
  const world=([name,offset])=>hero.root.getObjectByName(name).localToWorld(offset.clone());
  const errors=[['LeftHand',leftOffset],['RightHand',rightOffset]].map((point,i)=>{
    const goal=p.contactTargets[i]?.anchor;
    return goal?goal.distanceTo(world(point)):0;
  });
  return {frame,errors,key:key.position.toArray(),overlaps:boundaryHits()};
});
render(0);
window.shotReady=true;
