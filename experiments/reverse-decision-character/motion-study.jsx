import React,{useEffect,useRef,useState} from 'react';
import { createRoot } from 'react-dom/client';
import * as THREE from 'three';
import { OrbitControls } from '../../three.js/examples/jsm/controls/OrbitControls.js';
import { createMotionCat } from './cat.js';
import { createMotionHero } from './character.js';
import { WATCH_LUG,WATCH_RADIUS } from './pose.js';
import hero from '../../assets/reverse-decision/motion-library/hero-clips.json';
import cat from '../../assets/reverse-decision/motion-library/cat-clips.json';

const library={hero,cat};
const views=[['Front',0],['Three-quarter',33],['Side',90]];

function stand(scene) {
  const group=new THREE.Group();
  group.position.set(.98,0,.65);
  const height=2.28-WATCH_LUG-WATCH_RADIUS;
  const material=new THREE.MeshStandardMaterial({color:'#8e6852',roughness:.9});
  for(const [radius,length,y] of [[.23,.075,height-.037],[.056,height-.15,height/2-.036],[.207,.068,.047]]) {
    const piece=new THREE.Mesh(new THREE.CylinderGeometry(radius,radius,length,32),material);
    piece.position.y=y;
    piece.castShadow=piece.receiveShadow=true;
    group.add(piece);
  }
  scene.add(group);
  return group;
}

function preview(element,state) {
  const renderer=new THREE.WebGLRenderer({antialias:true,alpha:true});
  renderer.setPixelRatio(Math.min(devicePixelRatio,1.65));
  renderer.setClearAlpha(0);
  renderer.shadowMap.enabled=true;
  renderer.shadowMap.type=THREE.PCFShadowMap;
  renderer.domElement.setAttribute('aria-label','Animated character preview');
  element.appendChild(renderer.domElement);
  const scene=new THREE.Scene();
  const camera=new THREE.OrthographicCamera(-3,3,3,-3,.1,55);
  const orbit=new OrbitControls(camera,renderer.domElement);
  orbit.enablePan=false;
  orbit.enableDamping=true;
  orbit.minZoom=.78;
  orbit.maxZoom=2.25;
  orbit.minPolarAngle=Math.PI*.24;
  orbit.maxPolarAngle=Math.PI*.58;
  scene.add(new THREE.HemisphereLight('#fff3dc','#b5a7c7',1.35));
  const key=new THREE.DirectionalLight('#ffeece',1.85);
  key.position.set(-3.5,10.5,6);
  key.castShadow=true;
  key.shadow.mapSize.set(1024,1024);
  key.shadow.normalBias=.025;
  key.shadow.bias=-.00015;
  key.shadow.camera.left=key.shadow.camera.bottom=-5;
  key.shadow.camera.right=key.shadow.camera.top=5;
  scene.add(key);
  const rim=new THREE.DirectionalLight('#d2c5ec',.86);
  rim.position.set(5.3,4,-6);
  scene.add(rim);
  const floor=new THREE.Mesh(new THREE.PlaneGeometry(100,100),new THREE.ShadowMaterial({color:'#604951',opacity:.22}));
  floor.rotation.x=-Math.PI/2;
  floor.receiveShadow=true;
  scene.add(floor);
  const rings=new THREE.Group();
  scene.add(rings);
  for(const radius of [1.05,1.70,2.40]) {
    const points=Array.from({length:101},(_,i)=>new THREE.Vector3(Math.cos(i/100*2*Math.PI)*radius,.006,Math.sin(i/100*2*Math.PI)*radius));
    rings.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints(points),new THREE.LineBasicMaterial({color:'#a18b77',transparent:true,opacity:.30})));
  }

  const actors=Object.fromEntries(Object.entries({hero:createMotionHero,cat:createMotionCat}).map(([id,factory])=>{
    const {root}=factory(scene);
    return [id,{root,mixer:new THREE.AnimationMixer(root),clips:new Map()}];
  }));
  const pedestal=stand(scene);
  const aim=new THREE.Vector3();
  let active=null;
  let action=null;
  let viewId=-1;
  let moving=false;
  let lastTime=NaN;

  function resize() {
    const {actor,spec}=state.current;
    const aspect=element.clientWidth/element.clientHeight;
    if(!Number.isFinite(aspect)||aspect<=0) return;
    const catView=actor==='cat';
    const tall=spec.id==='jump'||spec.id==='hop';
    const span=Math.max(catView?(tall?1.25:1.06):(tall?3.18:2.72),(catView?1.63:1.80)/aspect);
    camera.left=-span*aspect;
    camera.right=span*aspect;
    camera.top=span;
    camera.bottom=-span;
    camera.updateProjectionMatrix();
    renderer.setSize(element.clientWidth,element.clientHeight,false);
  }
  const sizes=new ResizeObserver(resize);
  sizes.observe(element);
  orbit.addEventListener('start',()=>{ moving=false; });
  function frameView() {
    const {actor,spec,angle}=state.current;
    const catView=actor==='cat';
    const targetZ=catView&&spec.id==='pounce'?.32:catView?-.17:0;
    orbit.target.set(catView&&spec.id==='hop'?.31:0,catView?.73:spec.id==='jump'?2.56:2.32,targetZ);
    const a=angle*Math.PI/180;
    const distance=catView?4.1:7;
    aim.set(orbit.target.x+distance*Math.sin(a),catView?1.46:3.32,targetZ+distance*Math.cos(a));
  }

  renderer.setAnimationLoop(()=>{
    const {actor,spec,time,revision}=state.current;
    const actorRig=actors[actor];
    const keyId=`${actor}:${spec.id}`;
    if(keyId!==active) {
      const first=active===null;
      const changedActor=first||!active.startsWith(`${actor}:`);
      armClip(actorRig,spec);
      active=keyId;
      lastTime=NaN;
      pedestal.visible=actor==='hero'&&spec.prop==='watch';
      rings.scale.setScalar(actor==='cat'?.63:1);
      Object.entries(actors).forEach(([id,rig])=>{ rig.root.visible=id===actor; });
      resize();
      if(changedActor){camera.zoom=1;camera.updateProjectionMatrix();}
      frameView();
      if(first||changedActor) camera.position.copy(aim);
      else moving=true;
    }
    if(revision!==viewId) {
      frameView();
      moving=true;
      viewId=revision;
    }
    if(moving){
      camera.position.lerp(aim,.16);
      if(camera.position.distanceToSquared(aim)<.00004) moving=false;
    }
    if(time!==lastTime) {
      action.time=Math.min(time,Math.max(0,action.getClip().duration-.00002));
      actorRig.mixer.update(0);
      lastTime=time;
    }
    orbit.update();
    renderer.render(scene,camera);
  });

  function armClip(rig,spec){
    Object.values(actors).forEach(({mixer})=>mixer.stopAllAction());
    if(!rig.clips.has(spec.id)) rig.clips.set(spec.id,THREE.AnimationClip.parse(spec.clip));
    action=rig.mixer.clipAction(rig.clips.get(spec.id)).reset();
    action.setLoop(THREE.LoopOnce,1);
    action.clampWhenFinished=true;
    action.play();
    action.paused=true;
  }
  return ()=>{
    sizes.disconnect();
    renderer.setAnimationLoop(null);
    orbit.dispose();
    scene.traverse((object)=>{object.geometry?.dispose(); object.material?.dispose();});
    renderer.dispose();
    renderer.domElement.remove();
  };
}

function MotionLibrary() {
  const canvas=useRef(null);
  const [actor,setActor]=useState('hero');
  const [selection,setSelection]=useState('idle');
  const [view,setView]=useState({angle:33,revision:0});
  const [time,setTime]=useState(0);
  const [playing,setPlaying]=useState(true);
  const [error,setError]=useState('');
  const spec=library[actor].find((clip)=>clip.id===selection);
  const categories=[...new Set(library[actor].map((clip)=>clip.category))];
  const state=useRef();
  state.current={actor,spec,time,...view};
  useEffect(()=>{
    try{return preview(canvas.current,state);} catch(err){setError(err.message);}
  },[]);
  useEffect(()=>{
    if(!playing) return;
    let frame;
    let start;
    const from=state.current.time;
    function tick(now) {
      start??=now;
      const value=from+(now-start)/1000;
      if(value>=spec.duration&&!spec.loop){setTime(spec.duration);setPlaying(false);return;}
      setTime(value%spec.duration);
      frame=requestAnimationFrame(tick);
    }
    frame=requestAnimationFrame(tick);
    return ()=>cancelAnimationFrame(frame);
  },[playing,actor,selection,spec]);

  function choose(id,newActor=actor){
    setActor(newActor);
    setSelection(id);
    setTime(0);
    setPlaying(true);
  }
  function play(){
    if(!playing&&time>=spec.duration) setTime(0);
    setPlaying(!playing);
  }

  return <main className="workbench motion-workbench">
    <section className="viewport" aria-label={`${actor==='hero'?'Hero':'Cat'} animation preview`}>
      <div ref={canvas} className="stage"/>
      <div className="motion-caption"><strong>{spec.name}</strong><span>{spec.loop?'Loop':'One shot'} · {spec.duration.toFixed(2)} s</span></div>
      <div className="stage-caption"><span>Drag to orbit</span><span className="mouse-zoom">Scroll to zoom</span><span className="touch-zoom">Pinch to zoom</span></div>
      {error&&<p className="error" role="alert">3D preview unavailable. {error}</p>}
    </section>
    <aside className="controls motion-controls">
      <header><p className="channel">Reverse Decision</p><h1>Motion library</h1></header>
      <div className="button-grid" aria-label="Character">
        <button type="button" aria-pressed={actor==='hero'} onClick={()=>choose('idle','hero')}>Hero</button>
        <button type="button" aria-pressed={actor==='cat'} onClick={()=>choose('idle','cat')}>Black cat</button>
      </div>
      <div className="group">
        <h2><label htmlFor="motion">Motion</label></h2>
        <select id="motion" value={selection} onChange={(event)=>choose(event.target.value)}>
          {categories.map((category)=><optgroup label={category} key={category}>
            {library[actor].filter((clip)=>clip.category===category).map((clip)=><option value={clip.id} key={clip.id}>{clip.name}</option>)}
          </optgroup>)}
        </select>
        <button type="button" className="play" onClick={play}>{playing?'Pause':'Play'}<span aria-hidden="true">{playing?'Ⅱ':'▶'}</span></button>
        <div className="timeline">
          <label htmlFor="motion-time">Timeline</label><output htmlFor="motion-time">{time.toFixed(2)} s</output>
          <input id="motion-time" type="range" min="0" max={spec.duration} step=".001" value={time}
            onChange={(event)=>{setPlaying(false);setTime(Number(event.target.value));}}/>
        </div>
      </div>
      <div className="group"><h2>Camera</h2><div className="camera-row">
        {views.map(([name,angle])=><button type="button" aria-pressed={view.angle===angle} key={angle} onClick={()=>setView({angle,revision:view.revision+1})}>{name}</button>)}
      </div></div>
      <div className="asset-links"><a href={`motion-assets/${actor}.glb`} download>Model and motions · GLB</a>
        <a href={`motion-assets/${actor}-clips.json`} download>Three.js clips · JSON</a></div>
    </aside>
  </main>;
}

createRoot(document.getElementById('root')).render(<MotionLibrary/>);
