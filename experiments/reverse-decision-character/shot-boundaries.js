import { Box3,Matrix4,Triangle,Vector3 } from 'three';
import { OBB } from '../../three.js/examples/jsm/math/OBB.js';

function meshBounds(mesh,name,clearance=0) {
  mesh.geometry.computeBoundingBox();
  const from=mesh.geometry.boundingBox;
  const box=new OBB(from.getCenter(new Vector3()),from.getSize(new Vector3()).multiplyScalar(.5));
  const world=new OBB();
  return {name,mesh,world,refresh(){
    world.copy(box).applyMatrix4(mesh.matrixWorld);
    world.halfSize.addScalar(clearance);
  }};
}

function actorBounds(root) {
  const parts=[];
  root.traverse((node)=>{
    if(!node.isMesh || node.material?.isShaderMaterial || node.geometry.type==='TubeGeometry') return;
    const limb=node.name || node.parent?.name || root.name;
    parts.push(meshBounds(node,limb));
  });
  return parts;
}

function visiblePart(mesh,root) {
  for(let a=mesh;a&&a!==root;a=a.parent) {
    if(!a.visible || a.scale.lengthSq()<.00001) return false;
  }
  return true;
}

function surfaceHits(mesh,solid,relative,triangle) {
  const position=mesh.geometry.attributes.position;
  const index=mesh.geometry.index;
  const count=index?.count ?? position.count;
  for(let i=0;i<count;i+=3) {
    triangle.a.fromBufferAttribute(position,index?index.getX(i):i).applyMatrix4(relative);
    triangle.b.fromBufferAttribute(position,index?index.getX(i+1):i+1).applyMatrix4(relative);
    triangle.c.fromBufferAttribute(position,index?index.getX(i+2):i+2).applyMatrix4(relative);
    if(solid.intersectsTriangle(triangle)) return true;
  }
  return false;
}

export function sceneBoundaries(solids,actors,{movingSolids=false}={}) {
  const objects=solids.map((mesh)=>{
    const part=meshBounds(mesh,mesh.name,.018);
    return {...part,local:mesh.geometry.boundingBox.clone().expandByScalar(.02),
      bounds:new Box3(),inverse:new Matrix4()};
  });
  const moving=Object.entries(actors).map(([name,root])=>({name,root,parts:actorBounds(root)}));
  const broad=new Box3();
  const triangle=new Triangle();
  const relative=new Matrix4();
  function refreshSolids(){
    for(const part of objects){
      part.mesh.updateWorldMatrix(true,false);
      part.refresh();
      part.bounds.copy(part.local).applyMatrix4(part.mesh.matrixWorld);
      part.inverse.copy(part.mesh.matrixWorld).invert();
    }
  }
  refreshSolids();
  return function contacts(){
    if(movingSolids)refreshSolids();
    const overlaps=[];
    for(const {name,root,parts} of moving) {
      root.updateWorldMatrix(true,true);
      broad.setFromObject(root);
      for(const object of objects) {
        if(!broad.intersectsBox(object.bounds)) continue;
        const hits=[];
        for(const part of parts) {
          if(!visiblePart(part.mesh,root)) continue;
          part.refresh();
          if(part.world.intersectsOBB(object.world)&&surfaceHits(part.mesh,object.local,
            relative.multiplyMatrices(object.inverse,part.mesh.matrixWorld),triangle)) hits.push(part.name);
        }
        if(hits.length) overlaps.push({actor:name,solid:object.name,parts:[...new Set(hits)]});
      }
    }
    return overlaps;
  };
}
