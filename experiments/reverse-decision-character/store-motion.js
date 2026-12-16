import { mkdir, writeFile } from 'node:fs/promises';
import path from 'node:path';
import * as THREE from 'three';
import { GLTFExporter } from '../../three.js/examples/jsm/exporters/GLTFExporter.js';
import { createMotionHero } from './character.js';
import { createMotionCat } from './cat.js';
import { catalog } from './motions.js';
import { checkPickup, HAND_LENGTH, WATCH_LUG } from './pose.js';

const rate=30;

globalThis.FileReader ??= class {
  readAsArrayBuffer(blob) {
    blob.arrayBuffer().then((result)=>{
      this.result=result;
      this.onloadend?.();
    });
  }
};

function bake(rig,spec) {
  const count=Math.ceil(spec.duration*rate);
  const times=Array.from({length:count+1},(_,frame)=>frame/count*spec.duration);
  const tracks=rig.nodes.flatMap((node)=>[
    {node,channel:'position',Track:THREE.VectorKeyframeTrack,values:[]},
    {node,channel:'quaternion',Track:THREE.QuaternionKeyframeTrack,values:[]},
    {node,channel:'scale',Track:THREE.VectorKeyframeTrack,values:[]},
  ]);
  const hand=spec.prop==='watch'?rig.root.getObjectByName('RightHand'):null;
  const watch=spec.prop==='watch'?rig.root.getObjectByName('HeroWatch'):null;
  for(const time of times) {
    const pose=spec.sample(time);
    rig.apply(pose);
    if(hand&&pose.fingers[1]===1) {
      rig.root.updateMatrixWorld(true);
      const grip=hand.localToWorld(new THREE.Vector3(0,HAND_LENGTH,0));
      const lug=watch.localToWorld(new THREE.Vector3(0,WATCH_LUG,0));
      if(grip.distanceTo(lug)>.001) throw new Error(`Watch grip released early in ${spec.id} at ${time}`);
    }
    for(const track of tracks) {
      const values=track.node[track.channel].toArray();
      if(!values.every(Number.isFinite)) throw new Error(`Invalid ${track.node.name} in ${spec.id} at ${time}`);
      if(track.channel==='quaternion' && track.values.length) {
        const last=track.values.slice(-4);
        if(values.reduce((sum,value,i)=>sum+value*last[i],0)<0) values.forEach((value,i)=>{ values[i]=-value; });
      }
      track.values.push(...values.map((value)=>+value.toFixed(6)));
    }
  }
  if(spec.loop) {
    for(const {values,channel,node} of tracks) {
      const size=channel==='quaternion'?4:3;
      const start=values.slice(0,size);
      const end=values.slice(-size);
      const sign=channel==='quaternion'&&start.reduce((sum,value,i)=>sum+value*end[i],0)<0?-1:1;
      if(start.some((value,i)=>Math.abs(value-sign*end[i])>.0015)) {
        throw new Error(`${spec.id} loop jumps at ${node.name}.${channel}`);
      }
    }
  }
  const result=new THREE.AnimationClip(spec.id,spec.duration,tracks.map(({node,channel,Track,values})=>
    new Track(`${node.name}.${channel}`,times,values)));
  result.optimize();
  if(!result.validate()) throw new Error(`Invalid track in ${spec.id}`);
  return result;
}

function standardizeMaterials(root) {
  const outlines=[];
  const converted=new Map();
  root.traverse((node)=>{
    const source=node.material;
    if(!source) return;
    if(source.isShaderMaterial) {
      outlines.push(node);
      return;
    }
    if(!source.isMeshToonMaterial) return;
    if(!converted.has(source)) converted.set(source,new THREE.MeshStandardMaterial({
      color:source.color, side:source.side, roughness:.88, metalness:0,
    }));
    node.material=converted.get(source);
  });
  outlines.forEach((node)=>node.removeFromParent());
}

const target=process.argv[2];
await mkdir(target,{recursive:true});
checkPickup();
const output={schemaVersion:1,sampleRate:rate,up:'Y',forward:'Z',actors:{}};
for (const [name,factory] of Object.entries({hero:createMotionHero,cat:createMotionCat})) {
  const scene=new THREE.Scene();
  const rig=factory(scene);
  if(new Set(rig.nodes.map((node)=>node.name)).size!==rig.nodes.length) throw new Error(`Duplicate ${name} track names`);
  const motions=catalog[name].map((spec)=>{
    const {sample,...metadata}=spec;
    const animation=bake(rig,spec);
    if(!THREE.AnimationClip.parse(THREE.AnimationClip.toJSON(animation)).validate()) throw new Error(`Readback failed for ${spec.id}`);
    return {metadata,animation};
  });
  const clips=`${name}-clips.json`;
  const model=`${name}.glb`;
  await writeFile(path.join(target,clips),JSON.stringify(motions.map(({metadata,animation})=>
    ({...metadata,clip:THREE.AnimationClip.toJSON(animation)}))));

  rig.apply(catalog[name][0].sample(0));
  standardizeMaterials(rig.root);
  const binary=await new GLTFExporter().parseAsync(rig.root,{binary:true,animations:motions.map(({animation})=>animation)});
  const view=new DataView(binary);
  const document=JSON.parse(new TextDecoder().decode(new Uint8Array(binary,20,view.getUint32(12,true))));
  if(document.animations?.length!==motions.length||document.animations.some((animation)=>!animation.channels.length)) {
    throw new Error(`Incomplete model export for ${name}`);
  }
  await writeFile(path.join(target,model),new Uint8Array(binary));
  output.actors[name]={model,clips,motions:motions.map(({metadata})=>metadata)};
  console.log(`${name}: ${motions.length} checked clips, ${Math.round(binary.byteLength/1024)} KiB GLB.`);
}
await writeFile(path.join(target,'catalog.json'),`${JSON.stringify(output,null,2)}\n`);
