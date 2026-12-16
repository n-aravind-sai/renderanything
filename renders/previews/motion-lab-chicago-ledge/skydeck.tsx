import React, { useEffect, useMemo, useState } from 'react';
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { AbsoluteFill, Audio, Composition, continueRender, delayRender, getInputProps,
  registerRoot, staticFile, useCurrentFrame } from 'raea';
import { Three } from 'raea/r3f';
import { imageToTiledTexture, loadGlslPbrSet, loadStaticImage, type GlslPbrSet } from '../components/glslPbr';
import manifest from './data/scene_manifest.json';
import timing from './data/timing.json';
import words from './data/words.json';

type Point = [number, number, number];
type Pose = [Point, Point];
type Material = THREE.Material;
type SceneMaps = { city: THREE.Texture; steel: GlslPbrSet | null; floor: GlslPbrSet | null; concrete: GlslPbrSet | null };

const vec = (xyz: Point) => new THREE.Vector3(...xyz);
const glassHalfWidth = 1.60;
const projection = 1.31;
const headRail = 3.82;
const ink = '#182c40';
const gold = '#ffbc43';
const openPose: Pose = [[0.30, 1.34, 0.73], [0.31, 0.01, 0.84]];
const sectionPose: Pose = [[1.77, 0.29, 2.18], [0.57, -0.006, 0.84]];
const proofPose: Pose = [[6.99, 1.85, 5.13], [0.03, 1.88, 0.54]];
const beatStarts = Object.fromEntries(timing.beats.map(({ id, start_frame }) => [id, start_frame]));

function block(parent: THREE.Group | THREE.Scene, xyz: Point, size: Point, material: Material) {
  const mesh = new THREE.Mesh(new THREE.BoxGeometry(...size), material);
  mesh.position.set(...xyz);
  parent.add(mesh);
  return mesh;
}

function finish(color: string, maps: GlslPbrSet | null = null) {
  return new THREE.MeshStandardMaterial({ color, roughness: 0.71, metalness: 0.09, ...(maps ?? {}) });
}

function rod(parent: THREE.Group, from: Point, to: Point, radius: number, material: Material, sides = 8) {
  const mesh = new THREE.Mesh(new THREE.CylinderGeometry(radius, radius, 1, sides), material);
  align(mesh, vec(from), vec(to));
  parent.add(mesh);
  return mesh;
}

function align(mesh: THREE.Mesh, from: THREE.Vector3, to: THREE.Vector3) {
  const direction = to.clone().sub(from);
  mesh.position.copy(from).lerp(to, 0.5);
  mesh.scale.y = Math.max(direction.length(), 0.0002);
  mesh.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), direction.normalize());
}

function ellipsoid(parent: THREE.Group, xyz: Point, radii: Point, material: Material, segments = 12) {
  const mesh = new THREE.Mesh(new THREE.SphereGeometry(1, segments, 8), material);
  mesh.position.set(...xyz);
  mesh.scale.set(...radii);
  parent.add(mesh);
  return mesh;
}

function seeded(n: number) {
  const x = Math.sin(n * 17.651 + 4.163) * 43758.5453;
  return x - Math.floor(x);
}

function mergeStaticMeshes(group: THREE.Group) {
  const batches = new Map<Material, THREE.BufferGeometry[]>();
  for (const child of group.children) {
    if (!(child instanceof THREE.Mesh) || Array.isArray(child.material)) continue;
    child.updateMatrix();
    child.geometry.applyMatrix4(child.matrix);
    const batch = batches.get(child.material) ?? [];
    batch.push(child.geometry);
    batches.set(child.material, batch);
  }
  group.clear();
  for (const [material, geometries] of batches) {
    const merged = mergeGeometries(geometries);
    if (!merged) throw new Error('Could not merge static architecture meshes');
    group.add(new THREE.Mesh(merged, material));
    geometries.forEach((geometry) => geometry.dispose());
  }
}

function joinArchitecture(group: THREE.Group, maps: GlslPbrSet | null) {
  const geometries = [];
  for (const child of group.children) {
    if (!(child instanceof THREE.Mesh) || !(child.material instanceof THREE.MeshStandardMaterial)) continue;
    child.updateMatrix();
    const geometry = child.geometry as THREE.BufferGeometry;
    geometry.applyMatrix4(child.matrix);
    const count = geometry.getAttribute('position').count;
    const rgb = new Float32Array(count * 3);
    const color = child.material.color;
    for (let i = 0; i < count; i += 1) rgb.set([color.r, color.g, color.b], i * 3);
    geometry.setAttribute('color', new THREE.BufferAttribute(rgb, 3));
    geometries.push(geometry);
  }
  const joined = mergeGeometries(geometries);
  if (!joined) throw new Error('Could not join the architectural assembly');
  group.clear();
  const material = finish('#ffffff', maps);
  material.vertexColors = true;
  group.add(new THREE.Mesh(joined, material));
  geometries.forEach((geometry) => geometry.dispose());
}

function makeCity(scene: THREE.Scene, maps: SceneMaps) {
  const ground = new THREE.Mesh(new THREE.PlaneGeometry(1250, 1250),
    new THREE.MeshBasicMaterial({ color: '#d5e7ef', map: maps.city }));
  ground.rotation.x = -Math.PI / 2;
  ground.position.set(22, -294, 190);
  scene.add(ground);

  const city = new THREE.Group();
  scene.add(city);
  const road = finish('#2b4166');
  const walks = finish('#879ab0');
  const stripes = new THREE.MeshBasicMaterial({ color: '#d7e8de' });
  const concrete = ['#aab4c0', '#b9a095', '#83a4bb', '#c5bba8', '#8193ae'].map((c) => finish(c));
  const roofs = ['#577890', '#b16d5d', '#648db1', '#b5a884', '#678497'].map((c) => finish(c));
  const glazing = finish('#527898');
  const origin = -214;
  const step = 64;
  const base = -291;
  const count = 8;
  for (let i = 0; i <= count; i += 1) {
    const r = origin + step * i;
    block(city, [r, base, origin + step * count / 2], [10, 0.2, 520], road);
    block(city, [origin + step * count / 2, base + 0.06, r], [520, 0.2, 10], road);
    for (let j = 0; j < count; j += 1) {
      const b = origin + step * j;
      for (let s = -2; s <= 2; s += 1) {
        block(city, [r + s * 1.62, base + 0.19, b + 6.55], [0.56, 0.045, 2.2], stripes);
        block(city, [b + 6.55, base + 0.19, r + s * 1.62], [2.2, 0.045, 0.56], stripes);
      }
      if (i === count) continue;
      const seed = i * 71 + j * 13 + 1;
      const cx = r + step / 2;
      const cz = b + step / 2;
      block(city, [cx, base + 0.03, cz], [53, 0.45, 53], walks);
      for (let k = 0; k < 3; k += 1) {
        const n = seed + k * 157;
        const x = cx + [-13, 14, 9][k];
        const z = cz + [6, -13, 14][k];
        const w = 16 + 9 * seeded(n + 3);
        const d = 15 + (k === 0 ? 20 : 9) * seeded(n + 4);
        const h = 15 + (seeded(n + 5) ** 2) * 91;
        const top = base + h;
        block(city, [x, base + h / 2, z], [w, h, d], concrete[(i + j + k) % concrete.length]);
        block(city, [x, top - 0.34, z], [w + 0.75, 1.15, d + 0.75], roofs[(i + j + k) % roofs.length]);
        block(city, [x + 0.13 * w, top + 1.20, z - 1.8], [w * 0.36, 2.1, d * 0.36], walks);
        if (h > 40) {
          for (let row = 1; row <= 4; row += 1) {
            const y = base + h * row / 6;
            block(city, [x, y, z + d / 2 + 0.03], [w * 0.88, 0.9, 0.14], glazing);
            block(city, [x + w / 2 + 0.03, y, z], [0.14, 0.9, d * 0.88], glazing);
          }
        }
      }
    }
  }

  mergeStaticMeshes(city);
  const fleet = ['#d56b49', '#ece0c7', '#77a4bf', '#efbf40', '#588da0'].map((color) => finish(color));
  const cars = Array.from({ length: 37 }, (_, i) => {
    const car = new THREE.Group();
    const vertical = i % 2 === 0;
    const lane = origin + step * (i % (count + 1));
    const position = origin + 24 + seeded(i + 192) * 423 + (i === 25 ? 4 : 0);
    block(car, [0, 0.48, 0], [1.55, 0.94, 3.9], fleet[i % fleet.length]);
    block(car, [0, 1.07, -0.12], [1.37, 0.48, 1.94], glazing);
    joinArchitecture(car, null);
    car.rotation.y = vertical ? 0 : Math.PI / 2;
    city.add(car);
    return { car, vertical, lane, position, speed: 3 + seeded(i + 510) * 4, direction: i % 5 < 2 ? -1 : 1 };
  });
  return (seconds: number) => {
    for (const item of cars) {
      const a = item.lane + item.direction * 2.35;
      const b = item.position + item.speed * item.direction * seconds;
      item.car.position.set(item.vertical ? a : b, base + 0.27, item.vertical ? b : a);
    }
  };
}

function makeVisitor(scene: THREE.Scene) {
  const visitor = new THREE.Group();
  scene.add(visitor);
  const denim = finish('#255171');
  const seam = finish('#4c7896');
  const jacket = finish('#c88832');
  const collar = finish('#f0b75b');
  const shortRib = finish('#a9622c');
  const skin = finish('#a66949');
  const hair = finish('#302835');
  const eye = finish('#273045');
  const white = finish('#fff1d9');
  const upper = finish('#d9e7e1');
  const rubber = finish('#d58045');

  function sneaker(x: number, z: number, yaw: number) {
    const shoe = new THREE.Group();
    visitor.add(shoe);
    shoe.position.set(x, 0.026, z);
    shoe.rotation.y = yaw;
    ellipsoid(shoe, [0, 0.019, 0.056], [0.124, 0.019, 0.209], rubber);
    ellipsoid(shoe, [0, 0.041, 0.057], [0.12, 0.027, 0.206], white);
    ellipsoid(shoe, [0, 0.085, 0.045], [0.111, 0.059, 0.184], upper);
    ellipsoid(shoe, [0, 0.118, -0.033], [0.099, 0.082, 0.108], upper);
    ellipsoid(shoe, [0, 0.09, 0.166], [0.103, 0.042, 0.076], white);
    block(shoe, [0.094, 0.091, -0.004], [0.018, 0.043, 0.129], denim).rotation.x = -0.17;
    block(shoe, [-0.094, 0.091, -0.004], [0.018, 0.043, 0.129], denim).rotation.x = -0.17;
    for (let i = 0; i < 4; i += 1) {
      const z = 0.009 + i * 0.023;
      const y = 0.167 - i * 0.01;
      rod(shoe, [-0.054, y, z], [0.053, y, z + 0.014], 0.005, white, 6);
    }
    return vec([x, 0.173, z - 0.03]);
  }

  const ankles = [sneaker(0.26, 0.57, -0.06), sneaker(-0.06, 0.24, 0.11)];
  const limbs = ankles.map(() => ({
    thigh: rod(visitor, [0, 0, 0], [0, 1, 0], 0.101, denim),
    shin: rod(visitor, [0, 0, 0], [0, 1, 0], 0.077, denim),
    knee: ellipsoid(visitor, [0, 0, 0], [0.092, 0.094, 0.086], denim),
    cuff: ellipsoid(visitor, [0, 0, 0], [0.079, 0.067, 0.079], seam),
  }));
  const chest = new THREE.Group();
  visitor.add(chest);
  ellipsoid(chest, [0, 0.18, 0], [0.18, 0.28, 0.121], jacket);
  ellipsoid(chest, [0, 0.355, 0.005], [0.204, 0.104, 0.116], jacket);
  ellipsoid(chest, [0, -0.015, 0], [0.162, 0.075, 0.105], shortRib);
  rod(chest, [0, 0.0, 0.107], [0, 0.39, 0.115], 0.006, shortRib);
  rod(chest, [-0.12, 0.095, 0.096], [-0.061, 0.156, 0.112], 0.007, shortRib);
  rod(chest, [0.12, 0.095, 0.096], [0.061, 0.156, 0.112], 0.007, shortRib);
  ellipsoid(chest, [0, 0.388, 0], [0.132, 0.069, 0.106], collar);
  ellipsoid(chest, [0, 0.455, 0], [0.050, 0.069, 0.051], skin);
  const head = new THREE.Group();
  head.position.y = 0.54;
  chest.add(head);
  ellipsoid(head, [0, 0.045, 0], [0.093, 0.121, 0.091], skin);
  ellipsoid(head, [0, 0.101, -0.021], [0.098, 0.081, 0.093], hair);
  ellipsoid(head, [0, 0.03, 0.089], [0.022, 0.031, 0.024], skin);
  for (const side of [-1, 1]) {
    ellipsoid(head, [side * 0.089, 0.035, 0.008], [0.019, 0.035, 0.019], skin);
    ellipsoid(head, [side * 0.035, 0.063, 0.084], [0.016, 0.009, 0.007], eye);
    rod(head, [side * 0.052, 0.083, 0.080], [side * 0.021, 0.086, 0.087], 0.004, hair, 5);
  }
  ellipsoid(head, [0, -0.007, 0.082], [0.022, 0.005, 0.007], eye);
  const arms = [-1, 1].map((side) => ({
    side,
    upper: rod(chest, [0, 0, 0], [0, 1, 0], 0.056, jacket),
    lower: rod(chest, [0, 0, 0], [0, 1, 0], 0.045, jacket),
    hand: ellipsoid(chest, [0, 0, 0], [0.037, 0.069, 0.028], skin),
  }));
  // Bake the same upper-left daylight into the visitor's cel bands. The joined
  // costume silhouette stays readable where rounded sleeve and knee pieces meet.
  const cel = new THREE.MeshBasicMaterial({ vertexColors: true });
  const sun = vec([-0.40, 0.80, 0.35]).normalize();
  visitor.traverse((part) => {
    if (!(part instanceof THREE.Mesh) || !(part.material instanceof THREE.MeshStandardMaterial)) return;
    const normals = part.geometry.getAttribute('normal');
    const colors = new Float32Array(normals.count * 3);
    const normal = new THREE.Vector3();
    const pigment = part.material.color;
    for (let i = 0; i < normals.count; i += 1) {
      normal.fromBufferAttribute(normals, i).applyQuaternion(part.quaternion);
      const falloff = normal.dot(sun);
      const shade = falloff > 0.47 ? 1.12 : falloff > -0.18 ? 0.83 : 0.53;
      colors.set([pigment.r * shade, pigment.g * shade, pigment.b * shade], i * 3);
    }
    part.geometry.setAttribute('color', new THREE.BufferAttribute(colors, 3));
    part.material = cel;
  });
  return (shift: number) => {
    chest.position.set(0.11 - shift * 0.065, 1.035 - shift * 0.037, 0.35 - shift * 0.142);
    chest.rotation.x = 0.12 - 0.29 * shift;
    head.rotation.x = 0.36 + shift * 0.28;
    for (const [i, leg] of limbs.entries()) {
      const hip = chest.position.clone().add(vec([i === 0 ? 0.097 : -0.097, -0.043, 0.0]));
      const ankle = ankles[i];
      const knee = ankle.clone().lerp(hip, 0.50);
      knee.z += (i === 0 ? 0.076 : 0.151) * shift + 0.07;
      align(leg.thigh, hip, knee);
      align(leg.shin, knee, ankle);
      leg.knee.position.copy(knee);
      leg.cuff.position.copy(ankle).y += 0.053;
    }
    for (const arm of arms) {
      const shoulder = vec([arm.side * 0.166, 0.331, 0.007]);
      const elbow = vec([arm.side * (0.203 + shift * 0.09), 0.104 + shift * 0.029, 0.048]);
      const wrist = vec([arm.side * (0.217 + shift * 0.148), -0.072 + shift * 0.142, 0.102 + shift * 0.17]);
      align(arm.upper, shoulder, elbow);
      align(arm.lower, elbow, wrist);
      arm.hand.position.copy(wrist).y -= 0.042;
      arm.hand.rotation.x = -0.17 - 0.36 * shift;
    }
  };
}

function makeLedge(scene: THREE.Scene, maps: SceneMaps) {
  const deck = new THREE.Group();
  const facade = new THREE.Group();
  const ceilingSkin = new THREE.Group();
  scene.add(facade, deck, ceilingSkin);
  const facadeDark = finish('#344f65', maps.steel);
  const window = finish('#3e7196');
  const sill = finish('#273d51');
  const plaster = finish('#b4c2c9', maps.concrete);
  const carpet = finish('#758f9c', maps.floor);
  const frame = finish('#566b7f');
  const steel = finish('#acc0c9', maps.steel);
  const darkSteel = finish('#425469');
  const lights = new THREE.MeshBasicMaterial({ color: '#ffeed1' });

  // Leave a real portal behind the pod. The slab and rails continue into the tower.
  block(facade, [0, -66, -2.22], [28.3, 131.8, 4.25], facadeDark);
  block(facade, [0, 17.30, -2.24], [28.3, 26.3, 4.24], facadeDark);
  block(facade, [-7.92, 1.94, -2.19], [12.55, 4.00, 4.26], facadeDark);
  block(facade, [7.92, 1.94, -2.19], [12.55, 4.00, 4.26], facadeDark);
  for (let i = -8; i <= 8; i += 1) {
    const x = i * 1.66;
    for (let j = -10; j <= 4; j += 1) {
      if (j === 0 && Math.abs(i) < 2) continue;
      block(facade, [x, 1.93 + j * 3.94, -0.031], [1.53, 3.02, 0.11], (i + j) % 4 === 0 ? sill : window);
    }
    if (Math.abs(i) > 1) block(facade, [x - 0.80, -22.7, 0.037], [0.10, 59, 0.13], sill);
  }
  for (const x of [-1.66, 1.66]) block(facade, [x, 1.84, 0.029], [0.137, 3.77, 0.14], frame);
  block(facade, [0, -0.104, -1.66], [3.27, 0.21, 3.22], carpet);
  block(facade, [0, -0.049, 0.011], [3.19, 0.098, 0.12], frame);
  block(facade, [0, 1.74, -3.23], [3.22, 3.51, 0.12], plaster);
  joinArchitecture(facade, maps.steel);

  const wallMats = [0.12, 0.13, 0.10].map((opacity) => new THREE.MeshBasicMaterial({
    color: '#82dfe7', transparent: true, opacity, depthWrite: false,
  }));
  const walls = [
    block(deck, [-glassHalfWidth, 1.79, projection / 2], [0.058, 3.58, projection], wallMats[0]),
    block(deck, [glassHalfWidth, 1.79, projection / 2], [0.058, 3.58, projection], wallMats[1]),
    block(deck, [0, 1.79, projection], [3.20, 3.58, 0.058], wallMats[2]),
  ];
  const seam = new THREE.MeshBasicMaterial({ color: '#83d8da', transparent: true, opacity: 0.74 });
  const gleam = new THREE.MeshBasicMaterial({ color: '#d2fff6', transparent: true, opacity: 0.37, depthWrite: false });
  for (const x of [-glassHalfWidth, glassHalfWidth]) {
    block(deck, [x, 1.79, projection], [0.020, 3.58, 0.018], seam);
    block(deck, [x, 0.015, projection / 2], [0.014, 0.021, projection], seam);
    block(deck, [x, 3.54, projection / 2], [0.019, 0.020, projection], seam);
  }
  block(deck, [0, 0.014, projection + 0.001], [3.19, 0.024, 0.018], seam);
  block(deck, [0, 3.54, projection + 0.002], [3.19, 0.022, 0.022], seam);
  const faceReflections = new THREE.Group();
  deck.add(faceReflections);
  for (const x of [-0.95, 0.98]) {
    const strip = block(faceReflections, [x, 2.10, projection + 0.035], [0.009, 0.97, 0.004], gleam);
    strip.rotation.z = -0.37;
  }

  const floor = new THREE.Group();
  deck.add(floor);
  const sliceMats = ['#6ed5e0', '#419eae', '#79d4de'].map((color) => new THREE.MeshBasicMaterial({
    color, opacity: 0.14, transparent: true, depthWrite: false,
  }));
  const sliceEdges = ['#84e6e3', '#4eafb9', '#7acbd6'].map((color) => new THREE.MeshBasicMaterial({
    color, opacity: 0.68, transparent: true, depthWrite: false,
  }));
  const floorDepth = 0.124;
  for (let i = 0; i < 3; i += 1) {
    const y = -0.019 - i * 0.041;
    const pane = block(floor, [0, y, projection / 2], [3.14, 0.038, projection - 0.03], sliceMats[i]);
    pane.renderOrder = 1;
    block(floor, [0, y, projection - 0.012], [3.14, 0.039, 0.011], sliceEdges[i]);
    for (const x of [-1.57, 1.57]) block(floor, [x, y, projection / 2], [0.013, 0.039, projection - 0.025], sliceEdges[i]);
  }
  const sheetMat = new THREE.MeshBasicMaterial({ color: '#d3fbec', transparent: true, opacity: 0.10, depthWrite: false });
  block(deck, [0, 0.014, projection / 2], [3.145, 0.019, projection - 0.024], sheetMat).renderOrder = 2;
  const sheetLip = block(deck, [0, 0.017, projection - 0.006], [3.145, 0.015, 0.009], gleam);

  // The drawing reconstructs the fracture in the replaceable top surface only.
  const fracture = new THREE.Group();
  deck.add(fracture);
  const crackLight = new THREE.MeshBasicMaterial({ color: '#e4fcf4' });
  const crackShadow = new THREE.MeshBasicMaterial({ color: '#294c5a' });
  const crackOrigin: Point = [0.32, 0.027, 0.825];
  const rays = [
    [[0.88, 0.91], [1.01, 1.06], [1.37, 1.12], [1.56, 1.24]],
    [[0.51, 0.99], [0.73, 1.06], [0.72, 1.28]],
    [[0.34, 0.99], [0.19, 1.06], [0.06, 1.30]],
    [[0.15, 0.88], [-0.03, 1.01], [-0.40, 1.11], [-0.58, 1.27]],
    [[0.11, 0.72], [-0.05, 0.73], [-0.24, 0.56], [-0.56, 0.61]],
    [[0.41, 0.67], [0.55, 0.59], [0.56, 0.39], [0.69, 0.18]],
    [[0.77, 0.83], [0.97, 0.71], [1.25, 0.72], [1.53, 0.66]],
    [[0.47, 0.77], [0.47, 0.64], [0.38, 0.50]],
  ];
  const forks: [number, number, number, number, number][] = [
    [0.88, 0.91, 1.17, 0.92, 0.36], [1.37, 1.12, 1.47, 0.99, 0.66],
    [0.73, 1.06, 0.91, 1.21, 0.47], [0.19, 1.06, 0.28, 1.24, 0.50],
    [-0.03, 1.01, -0.10, 1.24, 0.48], [-0.24, 0.56, -0.30, 0.36, 0.69],
    [0.55, 0.59, 0.74, 0.53, 0.51], [0.97, 0.71, 1.12, 0.45, 0.48],
    [0.15, 0.88, 0.04, 0.93, 0.29], [1.25, 0.72, 1.40, 0.57, 0.72],
  ];
  const segments: { from: THREE.Vector3; to: THREE.Vector3; white: THREE.Mesh; dark: THREE.Mesh; lag: number }[] = [];
  function addSegment(a: Point, b: Point, lag: number, width: number) {
    segments.push({ from: vec(a), to: vec(b), lag, white: rod(fracture, a, b, width, crackLight, 5),
      dark: rod(fracture, a, b, width * 1.52, crackShadow, 5) });
  }
  for (const [i, ray] of rays.entries()) {
    let previous = crackOrigin;
    for (const [j, [x, z]] of ray.entries()) {
      const next: Point = [x, crackOrigin[1], z];
      addSegment(previous, next, 0.04 * (i % 4) + j * 0.16, 0.0039 - j * 0.00052);
      previous = next;
    }
  }
  for (const [x0, z0, x1, z1, lag] of forks) {
    addSegment([x0, 0.027, z0], [x1, 0.027, z1], lag, 0.0026);
  }

  const mounts = new THREE.Group();
  const overhead = new THREE.Group();
  deck.add(mounts, overhead);
  const shell = new THREE.Group();
  ceilingSkin.add(shell);
  block(shell, [0, 3.64, 0.49], [3.43, 0.23, 1.73], sill);
  block(shell, [0, 3.514, 0.59], [3.23, 0.027, 1.43], plaster);
  for (const x of [-1.05, 1.05]) block(shell, [x, 3.496, 0.60], [0.025, 0.02, 0.85], lights);
  for (const x of [-1.03, 1.03]) {
    block(overhead, [x, headRail, 0.05], [0.089, 0.113, 3.01], frame);
    for (const y of [headRail - 0.065, headRail + 0.065]) {
      block(overhead, [x, y, 0.05], [0.244, 0.032, 3.01], steel);
    }
    for (const z of [0.21, 1.10]) {
      block(overhead, [x, 3.69, z], [0.18, 0.22, 0.16], darkSteel);
      rod(overhead, [x, 3.59, z], [x, 3.77, z], 0.036, steel);
    }
  }
  for (const z of [0.21, 1.10]) block(overhead, [0, 3.57, z], [3.28, 0.102, 0.144], frame);

  function clampPoint(x: number, z: number, side: number) {
    const path = side === 0 ? vec([0, 0, 1]) : vec([side, 0, 0]);
    const loc = vec([x, 0.13, z]);
    const a = loc.clone().addScaledVector(path, -0.077);
    const b = loc.clone().addScaledVector(path, 0.052);
    rod(mounts, a.toArray() as Point, b.toArray() as Point, 0.059, darkSteel, 12);
    rod(mounts, loc.clone().addScaledVector(path, 0.048).toArray() as Point,
      loc.clone().addScaledVector(path, 0.069).toArray() as Point, 0.051, steel, 12);
    rod(mounts, loc.clone().addScaledVector(path, 0.068).toArray() as Point,
      loc.clone().addScaledVector(path, 0.084).toArray() as Point, 0.025, steel, 6);
    if (side === 0) {
      block(mounts, [x, 0.025, z - 0.048], [0.14, 0.267, 0.041], steel);
      block(mounts, [x, -floorDepth - 0.009, z - 0.105], [0.14, 0.025, 0.155], steel);
    } else {
      block(mounts, [x - side * 0.048, 0.025, z], [0.041, 0.267, 0.14], steel);
      block(mounts, [x - side * 0.105, -floorDepth - 0.009, z], [0.155, 0.025, 0.14], steel);
    }
  }
  for (const x of [-1.06, -0.38, 0.38, 1.06]) clampPoint(x, projection, 0);
  for (const side of [-1, 1]) for (const z of [0.26, 0.86]) clampPoint(side * glassHalfWidth, z, side);
  joinArchitecture(mounts, maps.steel);
  joinArchitecture(overhead, maps.steel);

  return (fractureAmount: number, section: number, hideFittings: boolean, reveal: boolean) => {
    shell.visible = !reveal;
    overhead.visible = reveal;
    faceReflections.visible = section < 0.4;
    wallMats[0].opacity = 0.09 + section * 0.07;
    wallMats[1].opacity = 0.043 + section * 0.055;
    wallMats[2].opacity = 0.06 + section * 0.075;
    walls.forEach((wall) => { wall.renderOrder = 3; });
    sliceMats.forEach((mat) => { mat.opacity = 0.105 + section * 0.13; });
    sheetMat.opacity = 0.085 + section * 0.25;
    sheetLip.visible = section > 0.1;
    mounts.visible = !hideFittings;
    for (const { from, to, white, dark, lag } of segments) {
      const f = THREE.MathUtils.smoothstep(fractureAmount, lag, lag + 0.27);
      white.visible = dark.visible = f > 0.001;
      const end = from.clone().lerp(to, f);
      align(white, from, end);
      const offset = vec([0, -0.001, 0.002]);
      align(dark, from.clone().add(offset), end.clone().add(offset));
    }
  };
}

function makeLoadPath(scene: THREE.Scene) {
  const guides = new THREE.Group();
  scene.add(guides);
  const amber = new THREE.MeshBasicMaterial({ color: gold });
  const darkAmber = new THREE.MeshBasicMaterial({ color: '#785024' });
  const pad = new THREE.Mesh(new THREE.TorusGeometry(1, 0.046, 6, 32), amber);
  pad.rotation.x = -Math.PI / 2;
  pad.position.set(0.26, 0.028, 0.62);
  pad.scale.set(0.139, 0.215, 0.080);
  guides.add(pad);
  // Keep the last trace on the near, lower edge of each flange. Both paths
  // remain visible from the below-ceiling proof camera as they run into the tower.
  const nearRail: Point = [1.17, 3.737, 1.10];
  const farRail: Point = [-0.89, 3.737, 1.10];
  // Draw the schematic route at the visible load surface. The laminate stays
  // intact and the trace meets each bolt at the floor-to-wall joint.
  const shoeContact: Point = [0.26, 0.041, 0.829];
  const branches: Point[][] = [
    [shoeContact, [0.38, 0.041, 1.34], [0.38, 0.13, 1.36], [0.39, 3.56, 1.36], [0.39, 3.65, 1.10], [1.17, 3.69, 1.10], nearRail, [1.17, 3.737, -0.46]],
    [shoeContact, [1.63, 0.041, 0.86], [1.65, 0.13, 0.86], [1.65, 3.55, 0.86], [1.03, 3.64, 1.10]],
    [shoeContact, [-1.63, 0.041, 0.86], [-1.65, 0.13, 0.86], [-1.65, 3.55, 0.86], [-1.65, 3.65, 1.10], [-0.89, 3.68, 1.10], farRail, [-0.89, 3.737, -0.46]],
  ];
  const tracks = branches.map((branch) => branch.slice(1).map((point, index) => {
    const from = branch[index];
    return { from: vec(from), to: vec(point), core: rod(guides, from, point, 0.027, amber),
      border: rod(guides, from, point, 0.034, darkAmber) };
  }));
  return (pour: number) => {
    guides.visible = pour > 0;
    pad.scale.x = 0.139 * (1 + 0.06 * Math.sin(pour * 4));
    for (const [trackIndex, track] of tracks.entries()) {
      for (const [i, { from, to, core, border }] of track.entries()) {
        const f = THREE.MathUtils.clamp(pour - i - trackIndex * 0.10, 0, 1);
        core.visible = border.visible = f > 0.001;
        const end = from.clone().lerp(to, f);
        align(core, from, end);
        const shift = vec([-0.017, -0.014, -0.014]);
        align(border, from.clone().add(shift), end.add(shift));
      }
    }
  };
}

function interpolatePose(a: Pose, b: Pose, progress: number): Pose {
  return [vec(a[0]).lerp(vec(b[0]), progress).toArray() as Point,
    vec(a[1]).lerp(vec(b[1]), progress).toArray() as Point];
}

function createProgram(maps: SceneMaps, cover: boolean) {
  return (canvas: HTMLCanvasElement) => {
    const renderer = new THREE.WebGLRenderer({ canvas, antialias: true });
    const scene = new THREE.Scene();
    scene.background = new THREE.Color('#9bcbea');
    scene.fog = new THREE.Fog('#9ac3d9', 140, 780);
    const camera = new THREE.PerspectiveCamera(39, manifest.width / manifest.height, 0.027, 1450);
    renderer.setPixelRatio(1);
    renderer.setSize(manifest.width, manifest.height, false);
    renderer.outputColorSpace = THREE.SRGBColorSpace;
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.13;
    scene.add(new THREE.HemisphereLight('#e0f4ff', '#9baab0', 2.24));
    scene.add(new THREE.AmbientLight('#c1dbed', 0.45));
    const sun = new THREE.DirectionalLight('#fff1d9', 2.6);
    sun.position.set(-15, 23, 13);
    scene.add(sun);
    const reflection = new THREE.DirectionalLight('#7dcaff', 0.74);
    reflection.position.set(8, -3, 10);
    scene.add(reflection);
    const cityMotion = makeCity(scene, maps);
    const moveVisitor = makeVisitor(scene);
    const showLedge = makeLedge(scene, maps);
    const showLoadPath = makeLoadPath(scene);

    const { witness, surface, walls, bolts, ceiling, payoff } = beatStarts;
    const finalFrame = timing.frame_count - 1;
    const smooth = (f: number, a: number, b: number) => THREE.MathUtils.smoothstep(f, a, b);
    function frameAt(f: number) {
      const seconds = f / timing.fps;
      const loop = smooth(f, payoff + (finalFrame - payoff) * 0.38, finalFrame);
      const fracture = smooth(seconds, 0.36, 0.64) * (1 - loop);
      const brace = smooth(seconds, 0.57, 1.35) * (1 - loop);
      const section = f >= surface && f < payoff ? 1 : 0;
      const reveal = f >= ceiling && f < payoff;
      let pose: Pose;
      if (f < witness) {
        pose = interpolatePose(openPose, [[0.33, 1.31, 0.76], [0.33, 0.01, 0.84]], smooth(f, 0, witness));
      } else if (f < surface) {
        pose = interpolatePose([[6.30, 3.29, 3.02], [0.15, 1.55, 0.65]], [[6.08, 3.02, 3.28], [0.04, 1.49, 0.68]], smooth(f, witness, surface));
      } else if (f < walls) {
        pose = interpolatePose(sectionPose, [[1.67, 0.14, 2.02], [0.57, -0.069, 0.92]], smooth(f, surface, walls));
      } else if (f < payoff) {
        const p = smooth(f, walls, payoff - 1);
        pose = interpolatePose(proofPose, [[6.77, 2.17, 4.97], [0.02, 1.95, 0.55]], p);
      } else {
        pose = interpolatePose([[3.81, -1.94, 5.53], [0.14, 1.51, 0.66]], openPose, loop);
      }
      const progress = f < ceiling
        ? 3.02 * smooth(f, bolts, Math.max(bolts + 1, ceiling - 1))
        : 3.02 + 4.21 * smooth(f, ceiling, Math.max(ceiling + 1, payoff - timing.fps * 1.7));
      showLoadPath(f >= bolts && f < payoff ? progress : 0);
      showLedge(f >= witness && f < payoff ? 1 : fracture, section, f >= surface && f < walls, reveal);
      moveVisitor(brace);
      cityMotion(seconds * (1 - loop));
      camera.position.set(...pose[0]);
      camera.lookAt(...pose[1]);
      renderer.render(scene, camera);
    }
    if (cover) frameAt(25);
    else renderer.setAnimationLoop((clockMs) => frameAt(Math.round(clockMs * timing.fps / 1000)));
  };
}

const cuePages = timing.beats.flatMap(({ start_frame, end_frame }) => {
  const startFrame = start_frame === timing.beats[0].start_frame ? 0 : start_frame;
  const beatWords = words.filter((word) => word.start_frame >= startFrame && word.start_frame < end_frame);
  const pages = [];
  for (let i = 0; i < beatWords.length; i += 4) {
    const oneLeft = beatWords.length - i === 5;
    const chunk = beatWords.slice(i, i + (oneLeft ? 5 : 4));
    const start = chunk[0].start_frame;
    const finish = Math.min(end_frame, beatWords[i + chunk.length]?.start_frame ??
      Math.max(start + timing.fps, chunk.at(-1)!.end_frame + 5));
    pages.push({ text: chunk.map((word) => word.text).join(' '), start, finish });
    if (oneLeft) break;
  }
  return pages;
});

const Episode = () => {
  const frame = useCurrentFrame();
  const { reviewMuted, cover } = getInputProps<{ reviewMuted?: boolean; cover?: boolean }>();
  const [maps, setMaps] = useState<SceneMaps | null>(null);
  const [hold] = useState(() => delayRender('Loading Chicago aerial and architectural materials'));
  useEffect(() => {
    const url = staticFile(manifest.backdrop.relPath);
    Promise.all([
      loadStaticImage(url), loadGlslPbrSet('brushed_alloy', [2, 2]),
      loadGlslPbrSet('sealed_floor', [3, 3]), loadGlslPbrSet('board_concrete', [3, 3]),
    ]).then(([city, steel, floor, concrete]) => {
      if (!city) throw new Error('Chicago ComfyUI aerial is missing from staged assets');
      setMaps({ city: imageToTiledTexture(city, url, [1, 1], true), steel, floor, concrete });
      continueRender(hold);
    });
  }, [hold]);
  const program = useMemo(() => maps ? createProgram(maps, Boolean(cover)) : null, [maps, cover]);
  const soundOn = !reviewMuted && !cover;
  const caption = soundOn && cuePages.find(({ start, finish }) => frame >= start && frame < finish);
  return (
    <AbsoluteFill style={{ backgroundColor: '#9bcbea' }}>
      {program && <Three program={program} />}
      {soundOn && <Audio src={staticFile('audio_master.wav')} />}
      {caption && (
        <div data-allow-overlap="true" style={{ position: 'absolute', left: 95, right: 165,
          bottom: 396, textAlign: 'center', color: '#fff6df', fontFamily: "'Bahnschrift', 'Segoe UI', sans-serif",
          fontWeight: 750, fontSize: 61, lineHeight: 1.1,
          textShadow: `-3px -3px 0 ${ink}, 3px -3px 0 ${ink}, -3px 3px 0 ${ink}, 3px 3px 0 ${ink}` }}>
          {caption.text}
        </div>
      )}
    </AbsoluteFill>
  );
};

const Root = () => {
  const { durationFrames } = getInputProps<{ durationFrames?: number }>();
  return <Composition id={manifest.compositionId} component={Episode} width={manifest.width}
    height={manifest.height} fps={timing.fps} durationInFrames={durationFrames ?? timing.frame_count} />;
};

registerRoot(Root);
