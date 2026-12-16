import React, { useEffect, useRef, useState } from 'react';
import { createRoot } from 'react-dom/client';
import * as THREE from 'three';
import { OrbitControls } from '../../three.js/examples/jsm/controls/OrbitControls.js';
import { createCharacter } from './character.js';
import { checkPickup, CONTACT, DURATION, HOLD, WATCH_LUG, WATCH_RADIUS } from './pose.js';

const ANGLES = [['Front', 0], ['Three-quarter', 34], ['Profile', 90], ['Back', 180]];
const POSES = [['Rest', 0], ['Reach', 1.18], ['Grip', CONTACT], ['Hold', HOLD]];

function podium(scene) {
  const table = new THREE.Group();
  const top = 2.28 - WATCH_LUG - WATCH_RADIUS;
  table.position.set(.98, 0, .65);
  const wood = new THREE.MeshStandardMaterial({ color: '#87644f', roughness: .88 });
  for (const [radius, height, lift] of [[.28,.106,top-.052],[.065,top-.16,top/2-.025],[.204,.077,.061]]) {
    const part = new THREE.Mesh(new THREE.CylinderGeometry(radius,radius,height,36),wood);
    part.position.y=lift;
    part.castShadow=part.receiveShadow=true;
    table.add(part);
  }
  scene.add(table);
  return table;
}

function stage(element, state) {
  checkPickup();
  const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFShadowMap;
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.setClearAlpha(0);
  renderer.domElement.setAttribute('aria-label','Interactive 3D character');
  element.appendChild(renderer.domElement);

  const scene = new THREE.Scene();
  const camera = new THREE.OrthographicCamera(-3,3,3,-3,.1,60);
  const orbit = new OrbitControls(camera, renderer.domElement);
  orbit.target.set(.10,2.33,0);
  orbit.minZoom=.75;
  orbit.maxZoom=2.2;
  orbit.minPolarAngle=Math.PI*.22;
  orbit.maxPolarAngle=Math.PI*.58;
  orbit.enablePan=false;
  orbit.enableDamping=true;
  const aim = new THREE.Vector3();
  function face(deg) {
    const a=THREE.MathUtils.degToRad(deg);
    aim.set(orbit.target.x+7*Math.sin(a),3.31,7*Math.cos(a));
  }
  face(state.current.angle);
  camera.position.copy(aim);

  scene.add(new THREE.HemisphereLight('#ffe9d5','#aaa0b4',1.26));
  const key=new THREE.DirectionalLight('#fff1e0',1.90);
  key.position.set(-3.3,10.6,5.1);
  key.castShadow=true;
  key.shadow.mapSize.set(1024,1024);
  key.shadow.normalBias=.025;
  key.shadow.bias=-.00016;
  key.shadow.camera.left=key.shadow.camera.bottom=-4.5;
  key.shadow.camera.right=key.shadow.camera.top=4.5;
  scene.add(key);
  const rim=new THREE.DirectionalLight('#e6c2bc',.62);
  rim.position.set(5.5,5.5,-4.4);
  scene.add(rim);

  const floor = new THREE.Mesh(new THREE.PlaneGeometry(200,200),new THREE.ShadowMaterial({color:'#5f464a',opacity:.18}));
  floor.rotation.x=-Math.PI/2;
  floor.position.y=.018;
  floor.receiveShadow=true;
  scene.add(floor);
  for (const radius of [1.17,1.81,2.51]) {
    const vertices=Array.from({length:121},(_,i) => {
      const angle=i/120*Math.PI*2;
      return new THREE.Vector3(Math.cos(angle)*radius,.025,Math.sin(angle)*radius);
    });
    scene.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints(vertices),new THREE.LineBasicMaterial({color:'#b49a78',transparent:true,opacity:.32})));
  }
  const table=podium(scene);
  const pose=createCharacter(scene);

  const resize=new ResizeObserver(() => {
    const width=element.clientWidth;
    const height=element.clientHeight;
    if (!width || !height) return;
    const aspect=width/height;
    const halfHeight=Math.max(2.72,1.825/aspect);
    camera.left=-halfHeight*aspect;
    camera.right=halfHeight*aspect;
    camera.top=halfHeight;
    camera.bottom=-halfHeight;
    camera.updateProjectionMatrix();
    renderer.setSize(width,height,false);
  });
  resize.observe(element);
  let activeView=state.current.revision;
  let moving=false;
  orbit.addEventListener('start',() => { moving=false; });
  let lastFrame;
  renderer.setAnimationLoop(() => {
    const { time, guides, props, angle, revision }=state.current;
    if (activeView!==revision) {
      face(angle);
      activeView=revision;
      moving=true;
    }
    if (moving) {
      camera.position.lerp(aim,.17);
      if (camera.position.distanceToSquared(aim)<.00004) moving=false;
    }
    if (!lastFrame || lastFrame.time!==time || lastFrame.guides!==guides || lastFrame.props!==props) {
      table.visible=props;
      pose(time,guides,props);
      lastFrame={time,guides,props};
    }
    orbit.update();
    renderer.render(scene,camera);
  });

  return () => {
    resize.disconnect();
    renderer.setAnimationLoop(null);
    orbit.dispose();
    scene.traverse((object) => {
      if (object.geometry) object.geometry.dispose();
      if (object.material) object.material.dispose();
    });
    renderer.dispose();
    renderer.domElement.remove();
  };
}

function Studio() {
  const element=useRef(null);
  const [time,setTime]=useState(0);
  const [view,setView]=useState({angle:34,revision:0});
  const [guides,setGuides]=useState(false);
  const [props,setProps]=useState(false);
  const [playing,setPlaying]=useState(false);
  const [error,setError]=useState('');
  const model=useRef();
  model.current={time,guides,props,...view};

  useEffect(() => {
    try { return stage(element.current, model); }
    catch (err) { setError(err.message); }
  }, []);

  useEffect(() => {
    if (!playing) return;
    const from = model.current.time;
    let id;
    let start;
    function tick(now) {
      start ??= now;
      const value=Math.min(DURATION,from+(now-start)/1000);
      setTime(value);
      if (value<DURATION) id=requestAnimationFrame(tick);
      else setPlaying(false);
    }
    id=requestAnimationFrame(tick);
    return () => cancelAnimationFrame(id);
  },[playing]);

  function seek(t) {
    setPlaying(false);
    setTime(t);
    setProps(t !== 0);
  }

  function play() {
    if (playing) { setPlaying(false); return; }
    setProps(true);
    if (time === DURATION) setTime(0);
    setPlaying(true);
  }

  return <main className="workbench">
    <section className="viewport" aria-label="Character model">
      <div ref={element} className="stage"/>
      <div className="stage-caption"><span>Drag to orbit</span><span className="mouse-zoom">Scroll to zoom</span><span className="touch-zoom">Pinch to zoom</span></div>
      {error && <p className="error" role="alert">3D preview unavailable. {error}</p>}
    </section>
    <aside className="controls" aria-label="Character controls">
      <header>
        <p className="channel">Reverse Decision</p>
        <h1>Character<br className="wrap"/> study</h1>
      </header>
      <div className="group">
        <h2>Camera</h2>
        <div className="button-grid">
          {ANGLES.map(([label,angle]) => <button type="button" key={angle} aria-pressed={view.angle===angle}
            onClick={() => setView({angle,revision:view.revision+1})}>{label}</button>)}
        </div>
      </div>
      <div className="group">
        <h2>Pose</h2>
        <div className="button-grid">
          {POSES.map(([label,t]) => <button type="button" key={t} aria-pressed={!playing&&Math.abs(time-t)<.005}
            onClick={() => seek(t)}>{label}</button>)}
        </div>
        <button type="button" className="play" onClick={play}>{playing?'Pause pickup':'Play watch pickup'} <span aria-hidden="true">{playing?'Ⅱ':'▶'}</span></button>
        <div className="timeline">
          <label htmlFor="position">Pickup timeline</label><output htmlFor="position">{time.toFixed(2)} s</output>
          <input id="position" type="range" min="0" max={DURATION} step=".01" value={time}
            onChange={(event) => seek(Number(event.currentTarget.value))}/>
        </div>
      </div>
      <label className="guides"><input type="checkbox" checked={guides} onChange={(e) => setGuides(e.target.checked)}/> Show arm joints</label>
    </aside>
  </main>;
}

createRoot(document.getElementById('root')).render(<Studio/>);
