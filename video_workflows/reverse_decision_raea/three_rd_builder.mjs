/**
 * Reverse Decision Official Character & Costume Builder (Three.js -> 66-Bone Mesh2Motion GLB)
 *
 * Builds the flagship stylized mustache protagonist (Image 1 reference style) with:
 *   - Guaranteed manifold, outward-wound lofted torso & limbs (zero inside-out backface bugs)
 *   - 14-ring spline-contoured torso (exact front/back surface sampling so plackets, buttons,
 *     pockets, ties, straps, and stripes conform cleanly without floating or Z-fighting)
 *   - 360-degree wrap-around collar, seamless raglan shoulder bridge, snug squircle belt/hips,
 *     and continuous knee joints that never split during walk/action animations
 *   - 6 ready-to-use channel costumes (`casual`, `suit`, `worker`, `doctor`, `pilot`, `superhero`)
 *
 * Usage:
 *   node video_workflows/reverse_decision_raea/three_rd_builder.mjs --all
 *   node video_workflows/reverse_decision_raea/three_rd_builder.mjs --costume doctor --out path/to/out.glb
 */

import fs from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";
import { pathToFileURL } from "node:url";

const HERE = path.dirname(new URL(import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, "$1"));
const RENDERANYTHING_ROOT = path.resolve(HERE, "..", "..");
const PIPELINE_ROOT = path.resolve(
  process.env.MOTION_LAB_PIPELINE_ROOT || path.join(RENDERANYTHING_ROOT, "..", "image_gen testing"),
);
const TOOLS_PKG = path.join(PIPELINE_ROOT, "repos", "tools", "package.json");
const require = createRequire(pathToFileURL(TOOLS_PKG).href);

export const THREE = await import(pathToFileURL(require.resolve("three")).href);
const { GLTFExporter } = await import(
  pathToFileURL(require.resolve("three/examples/jsm/exporters/GLTFExporter.js")).href
);
const { mergeGeometries } = await import(
  pathToFileURL(require.resolve("three/examples/jsm/utils/BufferGeometryUtils.js")).href
);

globalThis.self ??= globalThis;
globalThis.FileReader ??= class {
  result = null;
  onloadend = null;
  readAsArrayBuffer(blob) {
    blob.arrayBuffer().then((buf) => {
      this.result = buf;
      this.onloadend?.();
    });
  }
};

export const RD_COSTUMES = ["casual", "suit", "worker", "doctor", "pilot", "superhero"];

export function buildSkeletonFromSpec(specPath) {
  const defs = JSON.parse(fs.readFileSync(specPath, "utf-8"));
  const armature = new THREE.Group();
  armature.name = "Armature";

  const bones = defs.map((d) => {
    const b = new THREE.Bone();
    b.name = d.name;
    b.position.fromArray(d.t);
    b.quaternion.fromArray(d.r);
    return b;
  });
  defs.forEach((d, idx) => {
    if (d.parent >= 0) bones[d.parent].add(bones[idx]);
    else armature.add(bones[idx]);
  });

  armature.updateMatrixWorld(true);
  const skeleton = new THREE.Skeleton(bones);
  skeleton.calculateInverses();

  const byName = new Map();
  const worldPos = new Map();
  const v = new THREE.Vector3();
  bones.forEach((b, idx) => {
    byName.set(b.name, idx);
    v.setFromMatrixPosition(b.matrixWorld);
    worldPos.set(b.name, v.clone());
  });
  return { armature, skeleton, bones, byName, worldPos };
}

function distPointToSegmentSq(p, a, b) {
  const ab = new THREE.Vector3().subVectors(b, a);
  const lenSq = ab.lengthSq();
  if (lenSq < 1e-8) return p.distanceToSquared(a);
  const t = Math.max(0, Math.min(1, new THREE.Vector3().subVectors(p, a).dot(ab) / lenSq));
  const closest = ab.multiplyScalar(t).add(a);
  return p.distanceToSquared(closest);
}

/**
 * Bind BufferGeometry onto the 66-bone armature with explicit flat vs smooth normals.
 */
export function skinGeometry(rawGeo, { byName, worldPos }, rule, flat = false) {
  const preGeo = rawGeo.clone();
  let geo;
  if (flat) {
    geo = preGeo.index ? preGeo.toNonIndexed() : preGeo;
    geo.computeVertexNormals();
  } else {
    if (!preGeo.getAttribute("normal")) preGeo.computeVertexNormals();
    geo = preGeo.index ? preGeo.toNonIndexed() : preGeo;
  }

  const pos = geo.getAttribute("position");
  const count = pos.count;
  if (!geo.getAttribute("uv")) {
    geo.setAttribute("uv", new THREE.BufferAttribute(new Float32Array(count * 2), 2));
  }

  const skinIndices = new Uint16Array(count * 4);
  const skinWeights = new Float32Array(count * 4);
  const p = new THREE.Vector3();

  if (rule.rigidBone) {
    const bIdx = byName.get(rule.rigidBone);
    if (bIdx === undefined) throw new Error(`Missing rigidBone ${rule.rigidBone}`);
    for (let i = 0; i < count; i++) {
      skinIndices[i * 4] = bIdx;
      skinWeights[i * 4] = 1.0;
    }
  } else {
    const resolvedSegs = rule.segments.map((seg) => {
      const bIdx = byName.get(seg.bone);
      if (bIdx === undefined) throw new Error(`Missing bone ${seg.bone}`);
      const a = worldPos.get(seg.bone).clone();
      const b = seg.to && worldPos.has(seg.to) ? worldPos.get(seg.to).clone() : a.clone();
      return { bIdx, a, b, invTwoSigmaSq: 1 / (2 * seg.sigma * seg.sigma), bias: seg.bias ?? 1.0 };
    });

    for (let i = 0; i < count; i++) {
      p.fromBufferAttribute(pos, i);
      const cands = resolvedSegs.map((s) => ({
        bIdx: s.bIdx,
        w: Math.exp(-distPointToSegmentSq(p, s.a, s.b) * s.invTwoSigmaSq) * s.bias,
      }));
      cands.sort((x, y) => y.w - x.w);
      const top = cands.slice(0, 4);
      let sum = top.reduce((acc, c) => acc + c.w, 0);
      if (sum < 1e-6) {
        top[0].w = 1.0;
        for (let k = 1; k < top.length; k++) top[k].w = 0;
        sum = 1.0;
      }
      for (let k = 0; k < 4; k++) {
        skinIndices[i * 4 + k] = top[k] ? top[k].bIdx : 0;
        skinWeights[i * 4 + k] = top[k] ? top[k].w / sum : 0;
      }
    }
  }

  geo.setAttribute("skinIndex", new THREE.Uint16BufferAttribute(skinIndices, 4));
  geo.setAttribute("skinWeight", new THREE.Float32BufferAttribute(skinWeights, 4));
  return geo;
}

/**
 * Signed XZ area around centroid; negative means CCW when viewed from +Y (which gives outward normals).
 */
function ringSignedAreaXZ(ring) {
  let cx = 0;
  let cz = 0;
  for (const p of ring) {
    cx += p[0];
    cz += p[2];
  }
  cx /= ring.length;
  cz /= ring.length;
  let area = 0;
  for (let i = 0; i < ring.length; i++) {
    const a = ring[i];
    const b = ring[(i + 1) % ring.length];
    area += (a[0] - cx) * (b[2] - cz) - (a[2] - cz) * (b[0] - cx);
  }
  return area * 0.5;
}

/**
 * Loft closed polygon cross-sections `rawRings` (increasing Y from bottom to top) into a manifold
 * outward-facing indexed BufferGeometry. Caps use duplicate vertices so cap normals never bleed into
 * smooth side walls.
 */
export function loftRings(rawRings, closeCaps = true) {
  const n = rawRings[0].length;
  const area = ringSignedAreaXZ(rawRings[0]);
  const rings = area > 0 ? rawRings.map((r) => [...r].reverse()) : rawRings;

  const positions = [];
  const uvs = [];
  const indices = [];

  for (let r = 0; r < rings.length; r++) {
    const ring = rings[r];
    if (ring.length !== n) throw new Error("All loft rings must have equal vertex counts");
    const vCoord = r / Math.max(1, rings.length - 1);
    for (let i = 0; i < n; i++) {
      positions.push(ring[i][0], ring[i][1], ring[i][2]);
      uvs.push(i / n, vCoord);
    }
  }

  for (let r = 0; r < rings.length - 1; r++) {
    const aBase = r * n;
    const bBase = (r + 1) * n;
    for (let i = 0; i < n; i++) {
      const next = (i + 1) % n;
      const a0 = aBase + i;
      const a1 = aBase + next;
      const b0 = bBase + i;
      const b1 = bBase + next;
      indices.push(a0, a1, b1, a0, b1, b0);
    }
  }

  if (closeCaps) {
    // Bottom cap with isolated vertices (no normal bleeding onto smooth side walls)
    const botRing = rings[0];
    const botRimBase = positions.length / 3;
    let bx = 0, by = 0, bz = 0;
    for (let i = 0; i < n; i++) {
      positions.push(botRing[i][0], botRing[i][1], botRing[i][2]);
      uvs.push(i / n, 0);
      bx += botRing[i][0];
      by += botRing[i][1];
      bz += botRing[i][2];
    }
    const botCenterIdx = positions.length / 3;
    positions.push(bx / n, by / n, bz / n);
    uvs.push(0.5, 0);
    for (let i = 0; i < n; i++) {
      indices.push(botCenterIdx, botRimBase + ((i + 1) % n), botRimBase + i);
    }

    // Top cap with isolated vertices
    const topRing = rings[rings.length - 1];
    const topRimBase = positions.length / 3;
    let tx = 0, ty = 0, tz = 0;
    for (let i = 0; i < n; i++) {
      positions.push(topRing[i][0], topRing[i][1], topRing[i][2]);
      uvs.push(i / n, 1);
      tx += topRing[i][0];
      ty += topRing[i][1];
      tz += topRing[i][2];
    }
    const topCenterIdx = positions.length / 3;
    positions.push(tx / n, ty / n, tz / n);
    uvs.push(0.5, 1);
    for (let i = 0; i < n; i++) {
      indices.push(topCenterIdx, topRimBase + i, topRimBase + ((i + 1) % n));
    }
  }

  const geo = new THREE.BufferGeometry();
  geo.setAttribute("position", new THREE.Float32BufferAttribute(positions, 3));
  geo.setAttribute("uv", new THREE.Float32BufferAttribute(uvs, 2));
  geo.setIndex(indices);
  return geo;
}

/**
 * 8-vertex octagon ring in CCW order viewed from +Y (guaranteed outward normals in `loftRings`).
 */
export function octagonRing(y, cx, cz, rx, rzFront, rzBack = rzFront, cornerRatio = 0.72) {
  const rxC = rx * cornerRatio;
  const rzfC = rzFront * cornerRatio;
  const rzbC = rzBack * cornerRatio;
  return [
    [cx - rxC, y, cz + rzfC],
    [cx, y, cz + rzFront],
    [cx + rxC, y, cz + rzfC],
    [cx + rx, y, cz],
    [cx + rxC, y, cz - rzbC],
    [cx, y, cz - rzBack],
    [cx - rxC, y, cz - rzbC],
    [cx - rx, y, cz],
  ];
}

/**
 * Smooth N-sided squircle / rounded-rectangle cross section in CCW order from +Y.
 */
export function squircleRing(y, cx, cz, rx, rzFront, rzBack = rzFront, sides = 20, exp = 2.6) {
  const pts = [];
  for (let i = 0; i < sides; i++) {
    // theta=0 at +Z (front center), going toward +X -> -Z -> -X (CCW from +Y)
    const theta = (i / sides) * Math.PI * 2;
    const s = Math.sin(theta);
    const c = Math.cos(theta);
    const rz = c >= 0 ? rzFront : rzBack;
    const x = cx + rx * Math.sign(s) * Math.pow(Math.abs(s), 2 / exp);
    const z = cz + rz * Math.sign(c) * Math.pow(Math.abs(c), 2 / exp);
    pts.push([x, y, z]);
  }
  return pts;
}

export function transformed(geo, { pos = [0, 0, 0], rot = [0, 0, 0], scale = [1, 1, 1] } = {}) {
  const g = geo.clone();
  const q = new THREE.Quaternion().setFromEuler(new THREE.Euler(rot[0], rot[1], rot[2], "XYZ"));
  g.applyMatrix4(new THREE.Matrix4().compose(new THREE.Vector3(...pos), q, new THREE.Vector3(...scale)));
  return g;
}

export function beveledBox(w, h, d, bevel = 0.01) {
  const iw = Math.max(0.008, w - bevel * 2);
  const ih = Math.max(0.008, h - bevel * 2);
  const id = Math.max(0.008, d - bevel * 2);
  const s = new THREE.Shape();
  s.moveTo(-iw / 2, -ih / 2);
  s.lineTo(iw / 2, -ih / 2);
  s.lineTo(iw / 2, ih / 2);
  s.lineTo(-iw / 2, ih / 2);
  s.closePath();
  const geo = new THREE.ExtrudeGeometry(s, {
    depth: id,
    bevelEnabled: true,
    bevelSegments: 2,
    steps: 1,
    bevelSize: bevel,
    bevelThickness: bevel,
  });
  geo.center();
  return geo;
}

export function loftLimbSegment(a, b, rA, rB, sides = 14, rotOffset = 0) {
  const len = a.distanceTo(b);
  const geo = new THREE.CylinderGeometry(rA, rB, len, sides, 2, false);
  if (rotOffset) geo.rotateY(rotOffset);
  const mid = new THREE.Vector3().addVectors(a, b).multiplyScalar(0.5);
  const dir = new THREE.Vector3().subVectors(a, b).normalize();
  const q = new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 1, 0), dir);
  geo.applyMatrix4(new THREE.Matrix4().compose(mid, q, new THREE.Vector3(1, 1, 1)));
  return geo;
}

export function hairWedge(base, tip, wBase, hBase) {
  const len = base.distanceTo(tip);
  const geo = new THREE.ConeGeometry(Math.max(wBase, hBase), len, 4, 1);
  geo.scale(wBase / Math.max(wBase, hBase), 1.0, hBase / Math.max(wBase, hBase));
  geo.translate(0, len / 2, 0);
  const dir = new THREE.Vector3().subVectors(tip, base).normalize();
  const q = new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 1, 0), dir);
  geo.applyMatrix4(new THREE.Matrix4().compose(base, q, new THREE.Vector3(1, 1, 1)));
  return geo;
}

export function finalizeMesh(parts, materials, meshName, rig) {
  const geometries = parts.map((p) => p.geo);
  const merged = mergeGeometries(geometries, true);
  if (!merged) throw new Error(`Failed to merge geometry for ${meshName}`);
  merged.groups.forEach((grp, idx) => {
    grp.materialIndex = parts[idx].matIdx;
  });
  const mesh = new THREE.SkinnedMesh(merged, materials);
  mesh.name = meshName;
  mesh.bind(rig.skeleton, new THREE.Matrix4());
  return mesh;
}

/**
 * Clean central-spine weighting rules (clavicles intentionally omitted from front chest torso
 * so arm swing never creases shirt plackets, ties, or reflective bands).
 */
export function getCleanRules() {
  return {
    torso: {
      segments: [
        { bone: "pelvis", to: "spine_01", sigma: 0.095 },
        { bone: "spine_01", to: "spine_02", sigma: 0.11 },
        { bone: "spine_02", to: "spine_03", sigma: 0.12 },
        { bone: "spine_03", to: "neck_01", sigma: 0.105 },
      ],
    },
    neck: {
      segments: [
        { bone: "spine_03", to: "neck_01", sigma: 0.06 },
        { bone: "neck_01", to: "head", sigma: 0.055 },
      ],
    },
    arm: (side) => {
      const l = side === "l";
      return {
        segments: [
          { bone: "spine_03", to: l ? "clavicle_l" : "clavicle_r", sigma: 0.075, bias: 0.35 },
          { bone: l ? "clavicle_l" : "clavicle_r", to: l ? "upperarm_l" : "upperarm_r", sigma: 0.075, bias: 0.7 },
          { bone: l ? "upperarm_l" : "upperarm_r", to: l ? "lowerarm_l" : "lowerarm_r", sigma: 0.065, bias: 1.0 },
          { bone: l ? "lowerarm_l" : "lowerarm_r", to: l ? "hand_l" : "hand_r", sigma: 0.058, bias: 1.0 },
          { bone: l ? "hand_l" : "hand_r", to: l ? "middle_04_leaf_l" : "middle_04_leaf_r", sigma: 0.055, bias: 1.0 },
        ],
      };
    },
    leg: (side) => {
      const l = side === "l";
      return {
        segments: [
          { bone: "pelvis", sigma: 0.095, bias: 0.4 },
          { bone: l ? "thigh_l" : "thigh_r", to: l ? "calf_l" : "calf_r", sigma: 0.08, bias: 1.0 },
          { bone: l ? "calf_l" : "calf_r", to: l ? "foot_l" : "foot_r", sigma: 0.07, bias: 1.0 },
          { bone: l ? "foot_l" : "foot_r", to: l ? "ball_l" : "ball_r", sigma: 0.06, bias: 1.0 },
          { bone: l ? "ball_l" : "ball_r", to: l ? "ball_leaf_l" : "ball_leaf_r", sigma: 0.055, bias: 1.0 },
        ],
      };
    },
  };
}

// Smooth Catmull/cosine piecewise torso profile matching the Image-1 protagonist silhouette
const TORSO_STOPS = [
  { y: 0.935, cz: -0.026, rx: 0.148, rzf: 0.100, rzb: 0.096 }, // belt tuck
  { y: 1.020, cz: -0.022, rx: 0.150, rzf: 0.105, rzb: 0.098 }, // waist (spine_01)
  { y: 1.140, cz: -0.017, rx: 0.163, rzf: 0.114, rzb: 0.106 }, // ribcage (spine_02)
  { y: 1.280, cz: -0.019, rx: 0.178, rzf: 0.120, rzb: 0.112 }, // mid chest (spine_03)
  { y: 1.385, cz: -0.028, rx: 0.180, rzf: 0.110, rzb: 0.112 }, // shoulder yoke
  { y: 1.435, cz: -0.036, rx: 0.156, rzf: 0.090, rzb: 0.102 }, // upper trapezius slope
  { y: 1.462, cz: -0.038, rx: 0.078, rzf: 0.068, rzb: 0.072 }, // neck collar ring
];

export function sampleTorso(y) {
  if (y <= TORSO_STOPS[0].y) return { ...TORSO_STOPS[0] };
  const last = TORSO_STOPS[TORSO_STOPS.length - 1];
  if (y >= last.y) return { ...last };
  for (let i = 0; i < TORSO_STOPS.length - 1; i++) {
    const a = TORSO_STOPS[i];
    const b = TORSO_STOPS[i + 1];
    if (y >= a.y && y <= b.y) {
      const u = (y - a.y) / (b.y - a.y);
      const t = u * u * (3 - 2 * u); // smoothstep
      return {
        y,
        cz: a.cz + (b.cz - a.cz) * t,
        rx: a.rx + (b.rx - a.rx) * t,
        rzf: a.rzf + (b.rzf - a.rzf) * t,
        rzb: a.rzb + (b.rzb - a.rzb) * t,
      };
    }
  }
  return { ...last };
}

/**
 * Exact surface point on the squircle torso cross section at height `y` and horizontal `x` (front or back),
 * allowing chest details, ties, straps, buttons, and bands to hug the curved torso with zero Z-fighting.
 */
function torsoSurfaceZ(x, y, front = true, exp = 2.6, expand = 0.0) {
  const s = sampleTorso(y);
  const rx = s.rx + expand;
  const rz = (front ? s.rzf : s.rzb) + expand;
  const ux = Math.min(0.99, Math.abs(x) / Math.max(1e-4, rx));
  const sinTerm = Math.pow(ux, exp * 0.5); // |sin(theta)|
  const cosTerm = Math.sqrt(Math.max(0, 1 - sinTerm * sinTerm));
  const zRel = rz * Math.pow(cosTerm, 2 / exp);
  return s.cz + (front ? zRel : -zRel);
}

/**
 * Build a multi-segment curved strap/placket hugging the exact torso contour along Y intervals.
 */
function buildConformingFrontStrip(y0, y1, width, thickness, offsetFromSurface, segmentsY = 12, expand = 0.0, centerX = 0.0) {
  const rings = [];
  const exp = 2.6;
  for (let i = 0; i <= segmentsY; i++) {
    const y = y0 + ((y1 - y0) * i) / segmentsY;
    const zCenterL = torsoSurfaceZ(centerX - width * 0.5, y, true, exp, expand) + offsetFromSurface;
    const zCenterR = torsoSurfaceZ(centerX + width * 0.5, y, true, exp, expand) + offsetFromSurface;
    const xL = centerX - width * 0.5;
    const xR = centerX + width * 0.5;
    // CCW from +Y: front-left (-X,+Z), front-right (+X,+Z), back-right (+X,-Z), back-left (-X,-Z)
    rings.push([
      [xL, y, zCenterL + thickness],
      [xR, y, zCenterR + thickness],
      [xR, y, zCenterR - 0.002],
      [xL, y, zCenterL - 0.002],
    ]);
  }
  return loftRings(rings, true);
}

/**
 * Wrap-around horizontal band/stripe hugging all 360 degrees of the torso contour.
 */
function buildConformingTorsoBand(y0, y1, offset = 0.005, sides = 24) {
  const s0 = sampleTorso(y0);
  const sMid = sampleTorso((y0 + y1) * 0.5);
  const s1 = sampleTorso(y1);
  return loftRings(
    [
      squircleRing(y0, 0, s0.cz, s0.rx + offset, s0.rzf + offset, s0.rzb + offset, sides, 2.6),
      squircleRing((y0 + y1) * 0.5, 0, sMid.cz, sMid.rx + offset, sMid.rzf + offset, sMid.rzb + offset, sides, 2.6),
      squircleRing(y1, 0, s1.cz, s1.rx + offset, s1.rzf + offset, s1.rzb + offset, sides, 2.6),
    ],
    true,
  );
}

/**
 * 360-degree wrap-around folded shirt collar around neck opening + angled front V lapels.
 */
function addWrapCollar(push, collarMatIdx, rules, expand = 0.0) {
  const cy = 1.452;
  const cz = -0.036;
  const innerR = 0.068 + expand;
  const outerR = 0.095 + expand;

  // Back + sides neck collar ring (wraps seamlessly from +26 deg right-front around back to -26 deg left-front)
  const bandPts = 14;
  const arcSpan = Math.PI * 1.72; // leaves clean crisp front V notch
  const arcStart = Math.PI * 0.14; // start right of front center, sweep CCW through +X, -Z, -X to left of front center
  const positions = [];
  const indices = [];
  const uvs = [];

  for (let i = 0; i <= bandPts; i++) {
    const a = arcStart + (arcSpan * i) / bandPts;
    const s = Math.sin(a);
    const c = Math.cos(a);
    // 4-point cross section at azimuth `a`: inner-bottom, inner-top, outer-top, outer-bottom
    const r0 = innerR;
    const r1 = outerR;
    const hBot = cy - 0.006;
    const hTop = cy + 0.032;
    const hFold = cy + 0.004;
    const ring = [
      [s * r0, hBot, cz + c * r0 * 0.92],
      [s * (r0 + 0.003), hTop, cz + c * (r0 + 0.003) * 0.92],
      [s * r1, hTop - 0.004, cz + c * r1 * 0.92],
      [s * (r1 + 0.008), hFold, cz + c * (r1 + 0.008) * 0.92],
    ];
    for (let j = 0; j < 4; j++) {
      positions.push(ring[j][0], ring[j][1], ring[j][2]);
      uvs.push(i / bandPts, j / 3);
    }
  }
  for (let i = 0; i < bandPts; i++) {
    const b0 = i * 4;
    const b1 = (i + 1) * 4;
    for (let j = 0; j < 4; j++) {
      const jNext = (j + 1) % 4;
      indices.push(b0 + j, b0 + jNext, b1 + jNext, b0 + j, b1 + jNext, b1 + j);
    }
  }
  // Cap start and end of collar band
  indices.push(0, 2, 1, 0, 3, 2);
  const last = bandPts * 4;
  indices.push(last + 0, last + 1, last + 2, last + 0, last + 2, last + 3);

  const collarGeo = new THREE.BufferGeometry();
  collarGeo.setAttribute("position", new THREE.Float32BufferAttribute(positions, 3));
  collarGeo.setAttribute("uv", new THREE.Float32BufferAttribute(uvs, 2));
  collarGeo.setIndex(indices);
  push(collarGeo, collarMatIdx, rules.neck, false);

  // Two crisp folded front collar points draping slightly onto upper chest
  for (const s of [-1, 1]) {
    const tip = transformed(beveledBox(0.068, 0.036, 0.022, 0.004), {
      pos: [s * 0.044, 1.442, 0.022 + expand],
      rot: [0.35, -s * 0.36, -s * 0.32],
    });
    push(tip, collarMatIdx, rules.torso, false);
  }
}

/**
 * Tailored open coat / blazer / vest outer shell hugging the torso from back & sides with crisp front lapels.
 */
function addOpenCoatShell(push, coatMatIdx, accentMatIdx, rules, opts = {}) {
  const expand = opts.expand ?? 0.012;
  const yTop = opts.yTop ?? 1.445;
  const yBot = opts.yBot ?? 0.85; // lab coat extends mid-thigh, blazer stops around hips
  const gapHalfX = opts.gapHalfX ?? 0.045;
  const segmentsY = 12;

  // Build open C-shaped extruded shell wrapping from right front gap -> +X -> back -> -X -> left front gap
  const positions = [];
  const indices = [];
  const uvs = [];
  const azPts = 18;
  const thick = 0.014;

  // Azimuth around torso from left front opening (-gapHalfX) around +X -> back -> -X -> right front opening
  for (let r = 0; r <= segmentsY; r++) {
    const y = yBot + ((yTop - yBot) * r) / segmentsY;
    const torsoY = Math.max(0.935, y);
    const s = sampleTorso(torsoY);
    const hipFlare = y < 1.06 ? (1.06 - y) * (opts.skirtFlare ?? 0.18) : 0;
    const rx = s.rx + expand + hipFlare;
    const rzf = s.rzf + expand + hipFlare * 0.85;
    const rzb = s.rzb + expand + hipFlare * 0.85;

    // Taper front opening inward toward waist/chest or straight open
    const startAng = Math.asin(Math.min(0.6, (gapHalfX + (y > 1.28 ? (y - 1.28) * 0.15 : 0)) / rx));
    const sweep = Math.PI * 2 - startAng * 2;

    // Outer surface row + inner surface row to give manifold coat thickness
    const outerPts = [];
    const innerPts = [];
    for (let i = 0; i <= azPts; i++) {
      const a = startAng + (sweep * i) / azPts; // starts +X,+Z -> +X -> -Z -> -X -> -X,+Z
      const sn = Math.sin(a);
      const cs = Math.cos(a);
      const rz = cs >= 0 ? rzf : rzb;
      const sx = Math.sign(sn) * Math.pow(Math.abs(sn), 2 / 2.6);
      const sz = Math.sign(cs) * Math.pow(Math.abs(cs), 2 / 2.6);
      outerPts.push([rx * sx, y, s.cz + rz * sz]);
      innerPts.push([(rx - thick) * sx, y, s.cz + (rz - thick) * sz]);
    }
    const rowPts = [...outerPts, ...innerPts.reverse()];
    for (let i = 0; i < rowPts.length; i++) {
      positions.push(rowPts[i][0], rowPts[i][1], rowPts[i][2]);
      uvs.push(i / rowPts.length, r / segmentsY);
    }
  }

  const ringLen = (azPts + 1) * 2;
  for (let r = 0; r < segmentsY; r++) {
    const aBase = r * ringLen;
    const bBase = (r + 1) * ringLen;
    for (let i = 0; i < ringLen; i++) {
      const next = (i + 1) % ringLen;
      indices.push(aBase + i, aBase + next, bBase + next, aBase + i, bBase + next, bBase + i);
    }
  }
  // Cap bottom hem (yBot) and top collar edge (yTop) cleanly between outer and inner shells
  const topBase = segmentsY * ringLen;
  for (let k = 0; k < azPts; k++) {
    const o0 = k, o1 = k + 1;
    const i0 = ringLen - 1 - k, i1 = ringLen - 2 - k;
    indices.push(o0, i0, i1, o0, i1, o1); // bottom face (-Y)
    indices.push(topBase + o0, topBase + o1, topBase + i1, topBase + o0, topBase + i1, topBase + i0); // top face (+Y)
  }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute("position", new THREE.Float32BufferAttribute(positions, 3));
  geo.setAttribute("uv", new THREE.Float32BufferAttribute(uvs, 2));
  geo.setIndex(indices);
  push(geo, coatMatIdx, rules.torso, false);

  // Tapered angled lapels flanking front chest opening cleanly (leaving front collar & neck open!)
  if (opts.lapels !== false) {
    for (const side of [-1, 1]) {
      const lapel = buildConformingFrontStrip(1.24, 1.43, 0.036, 0.011, 0.006, 8, expand, side * (gapHalfX + 0.022));
      push(lapel, coatMatIdx, rules.torso, false);
    }
  }
  if (opts.pocketSquare && accentMatIdx !== undefined) {
    const sq = transformed(beveledBox(0.042, 0.022, 0.014, 0.003), {
      pos: [0.095, 1.29, torsoSurfaceZ(0.095, 1.29, true, 2.6, expand) + 0.005],
      rot: [0, -0.25, 0.12],
    });
    push(sq, accentMatIdx, rules.torso, false);
  }
}

/**
 * Iconic Reverse Decision Protagonist Head (Image 1 blocky soft-bevel peach face + blonde parted hair + mustache)
 * plus optional costume headwear while always preserving face/eyes/brows/mustache readability!
 */
function addProtagonistHeadAndHair(push, rig, matIdx, rules, opts = {}) {
  const { worldPos } = rig;
  const head = worldPos.get("head");
  const hy = head.y + 0.055;
  const hz = head.z + 0.01;

  // Clean tapered neck seated deep inside collar up to jaw center
  push(
    loftLimbSegment(new THREE.Vector3(0, 1.42, -0.036), new THREE.Vector3(0, head.y + 0.01, head.z), 0.054, 0.056, 16),
    matIdx.skin,
    rules.neck,
    false,
  );

  // Rounded-square head
  const headBox = transformed(beveledBox(0.205, 0.235, 0.195, 0.032), { pos: [0, hy, hz] });
  push(headBox, matIdx.skin, { rigidBone: "head" }, false);

  for (const s of [-1, 1]) {
    const ear = transformed(new THREE.SphereGeometry(0.032, 14, 12), {
      pos: [s * 0.112, hy + 0.005, hz - 0.01],
      scale: [0.72, 1.08, 0.7],
    });
    push(ear, matIdx.skin, { rigidBone: "head" }, false);

    const eye = transformed(new THREE.SphereGeometry(0.018, 14, 10), {
      pos: [s * 0.042, hy + 0.024, hz + 0.096],
      scale: [0.85, 1.25, 0.45],
    });
    push(eye, matIdx.ink, { rigidBone: "head" }, false);

    const brow = transformed(beveledBox(0.054, 0.02, 0.024, 0.005), {
      pos: [s * 0.042, hy + 0.062, hz + 0.098],
    });
    push(brow, matIdx.ink, { rigidBone: "head" }, false);
  }

  const nose = transformed(new THREE.SphereGeometry(0.024, 14, 10), {
    pos: [0.0, hy - 0.005, hz + 0.106],
    scale: [0.95, 1.15, 0.9],
  });
  push(nose, matIdx.skin, { rigidBone: "head" }, false);

  // Signature blonde mustache + subtle smile
  const mustache = transformed(beveledBox(0.118, 0.028, 0.026, 0.008), {
    pos: [0.0, hy - 0.044, hz + 0.102],
  });
  push(mustache, matIdx.hair, { rigidBone: "head" }, true);
  const mouth = transformed(new THREE.BoxGeometry(0.058, 0.012, 0.012), { pos: [0.0, hy - 0.068, hz + 0.096] });
  push(mouth, matIdx.ink, { rigidBone: "head" }, false);

  // Parted golden blonde hair (slightly lower crown if covered by hard hat)
  const crownScaleY = opts.headwear === "hardhat" ? 0.58 : 1.0;
  const crownDrop = opts.headwear === "hardhat" ? -0.02 : 0.0;
  push(
    transformed(beveledBox(0.226, 0.068 * crownScaleY, 0.222, 0.012), { pos: [0.0, hy + 0.116 + crownDrop, hz - 0.005] }),
    matIdx.hair,
    { rigidBone: "head" },
    true,
  );
  if (opts.headwear !== "hardhat") {
    push(
      transformed(beveledBox(0.138, 0.075, 0.23, 0.012), {
        pos: [-0.052, hy + 0.125, hz + 0.005],
        rot: [0.05, 0.08, 0.16],
      }),
      matIdx.hair,
      { rigidBone: "head" },
      true,
    );
    push(
      transformed(beveledBox(0.148, 0.088, 0.235, 0.012), {
        pos: [0.058, hy + 0.13, hz + 0.01],
        rot: [0.08, -0.1, -0.14],
      }),
      matIdx.hair,
      { rigidBone: "head" },
      true,
    );
  }
  push(
    transformed(beveledBox(0.224, 0.215, 0.09, 0.012), { pos: [0.0, hy + 0.015, hz - 0.086] }),
    matIdx.hair,
    { rigidBone: "head" },
    true,
  );
  for (const s of [-1, 1]) {
    push(
      transformed(beveledBox(0.036, 0.15, 0.075, 0.008), { pos: [s * 0.105, hy + 0.015, hz - 0.042] }),
      matIdx.hair,
      { rigidBone: "head" },
      true,
    );
  }

  // Optional costume headwear keeping forehead, eyes, brows & blonde mustache completely visible
  if (opts.headwear === "hardhat") {
    const dome = transformed(new THREE.SphereGeometry(0.145, 22, 16, 0, Math.PI * 2, 0, Math.PI * 0.54), {
      pos: [0.0, hy + 0.095, hz - 0.005],
      scale: [0.98, 0.92, 1.06],
    });
    const ridge = transformed(beveledBox(0.042, 0.035, 0.22, 0.008), { pos: [0.0, hy + 0.21, hz - 0.005] });
    const brim = transformed(new THREE.CylinderGeometry(0.155, 0.165, 0.018, 22), {
      pos: [0.0, hy + 0.098, hz + 0.025],
      scale: [0.96, 1.0, 1.15],
    });
    push(dome, opts.headwearMat, { rigidBone: "head" }, false);
    push(ridge, opts.headwearMat, { rigidBone: "head" }, false);
    push(brim, opts.headwearMat, { rigidBone: "head" }, false);
  } else if (opts.headwear === "goggles") {
    const strap = transformed(beveledBox(0.242, 0.030, 0.238, 0.006), { pos: [0.0, hy + 0.108, hz - 0.004] });
    push(strap, opts.goggleFrameMat, { rigidBone: "head" }, false);
    for (const s of [-1, 1]) {
      const frame = transformed(beveledBox(0.068, 0.046, 0.038, 0.008), {
        pos: [s * 0.048, hy + 0.125, hz + 0.116],
        rot: [-0.22, s * 0.1, 0],
      });
      const lens = transformed(beveledBox(0.052, 0.032, 0.014, 0.004), {
        pos: [s * 0.048, hy + 0.125, hz + 0.132],
        rot: [-0.22, s * 0.1, 0],
      });
      push(frame, opts.goggleFrameMat, { rigidBone: "head" }, false);
      push(lens, opts.goggleLensMat, { rigidBone: "head" }, false);
    }
  }
}

/**
 * Seamless shoulders, short/long sleeves, watch, and contoured hands.
 */
function addArms(push, rig, matIdx, rules, opts = {}) {
  const { worldPos } = rig;
  const shL = worldPos.get("upperarm_l"), elL = worldPos.get("lowerarm_l"), wrL = worldPos.get("hand_l"), tipL = worldPos.get("middle_04_leaf_l");
  const shR = worldPos.get("upperarm_r"), elR = worldPos.get("lowerarm_r"), wrR = worldPos.get("hand_r"), tipR = worldPos.get("middle_04_leaf_r");

  const buildOne = (side, sh, el, wr, tip) => {
    const isL = side === "l";
    const rule = rules.arm(side);
    const armMat = matIdx.sleeve;
    const foreMat = opts.longSleeve ? (matIdx.gloveArm ?? matIdx.sleeve) : matIdx.skin;

    // Smooth sloped shoulder transition anchored neatly inside torso yoke (zero upward bump!)
    const shoulderYokeIn = new THREE.Vector3(isL ? 0.135 : -0.135, 1.385, -0.032);
    const shLower = new THREE.Vector3(sh.x, sh.y - 0.018, sh.z + 0.012);
    push(loftLimbSegment(shoulderYokeIn, shLower, 0.056, 0.056, 16), armMat, rule, false);
    push(
      transformed(new THREE.SphereGeometry(0.058, 16, 12), {
        pos: [shLower.x, shLower.y, shLower.z],
        scale: [1.0, 0.72, 0.92],
      }),
      armMat,
      rule,
      false,
    );

    if (opts.longSleeve) {
      push(loftLimbSegment(shLower, el, 0.057, 0.050, 16), armMat, rule, false);
      push(transformed(new THREE.SphereGeometry(0.051, 14, 12), { pos: [el.x, el.y, el.z] }), foreMat, rule, false);
      const cuffStart = new THREE.Vector3().lerpVectors(el, wr, 0.85);
      push(loftLimbSegment(el, cuffStart, 0.051, 0.044, 16), foreMat, rule, false);
      if (matIdx.cuff !== undefined) {
        push(loftLimbSegment(cuffStart, wr, 0.045, 0.04, 16), matIdx.cuff, rule, false);
      } else {
        push(loftLimbSegment(cuffStart, wr, 0.044, 0.04, 16), foreMat, rule, false);
      }
    } else {
      const sleeveEnd = new THREE.Vector3().lerpVectors(shLower, el, 0.56);
      push(loftLimbSegment(shLower, sleeveEnd, 0.058, 0.066, 16), armMat, rule, false);
      // Clean dark interior sleeve opening cap so sleeve lip reads crisply around the skin arm
      push(
        loftLimbSegment(shLower.clone().lerp(sleeveEnd, 0.5), sleeveEnd.clone().lerp(el, 0.03), 0.052, 0.048, 14),
        matIdx.skin,
        rule,
        false,
      );
      push(loftLimbSegment(sleeveEnd, el, 0.048, 0.045, 14), matIdx.skin, rule, false);
      push(transformed(new THREE.SphereGeometry(0.045, 12, 10), { pos: [el.x, el.y, el.z] }), matIdx.skin, rule, false);
      push(loftLimbSegment(el, wr, 0.045, 0.038, 14), matIdx.skin, rule, false);
    }

    if (opts.watch && isL) {
      const watchPos = new THREE.Vector3().lerpVectors(el, wr, 0.88);
      push(
        transformed(new THREE.CylinderGeometry(0.043, 0.043, 0.026, 14), {
          pos: [watchPos.x, watchPos.y, watchPos.z],
          rot: [0, 0, Math.PI / 2],
        }),
        matIdx.watch,
        { rigidBone: "lowerarm_l" },
        false,
      );
    }

    const handMat = matIdx.hand ?? matIdx.skin;
    push(transformed(new THREE.SphereGeometry(0.038, 12, 10), { pos: [wr.x, wr.y, wr.z] }), handMat, {
      rigidBone: isL ? "hand_l" : "hand_r",
    }, false);
    const handMid = new THREE.Vector3().lerpVectors(wr, tip, 0.36);
    push(
      transformed(beveledBox(0.145, 0.044, 0.088, 0.012), { pos: [handMid.x, handMid.y, handMid.z] }),
      handMat,
      { rigidBone: isL ? "hand_l" : "hand_r" },
      false,
    );
  };

  buildOne("l", shL, elL, wrL, tipL);
  buildOne("r", shR, elR, wrR, tipR);
}

/**
 * Snug squircle pelvis + smooth hip bridge + seamless articulated knees + boots/loafers seated at Y = 0.
 */
function addBeltPelvisAndLegs(push, rig, matIdx, rules, opts = {}) {
  const { worldPos } = rig;
  const pelvis = worldPos.get("pelvis");
  const hipL = worldPos.get("thigh_l"), kneeL = worldPos.get("calf_l"), ankleL = worldPos.get("foot_l");
  const hipR = worldPos.get("thigh_r"), kneeR = worldPos.get("calf_r"), ankleR = worldPos.get("foot_r");

  if (!opts.noBelt) {
    // Snug squircle belt hugging the exact waist profile + small clean buckle
    const belt = buildConformingTorsoBand(pelvis.y + 0.015, pelvis.y + 0.062, 0.008, 22);
    push(belt, matIdx.belt, { rigidBone: "pelvis" }, false);
    const buckle = transformed(beveledBox(0.068, 0.048, 0.024, 0.004), {
      pos: [0.0, pelvis.y + 0.038, torsoSurfaceZ(0, pelvis.y + 0.038, true, 2.6, 0.01)],
    });
    push(buckle, matIdx.buckle, { rigidBone: "pelvis" }, false);
  }

  // Smoothly tapered trouser pelvis saddle connecting belt down cleanly to thigh sockets (zero boxy overhang!)
  const hipSaddle = loftRings(
    [
      squircleRing(pelvis.y - 0.085, 0, -0.01, 0.132, 0.082, 0.085, 22, 2.5),
      squircleRing(pelvis.y - 0.045, 0, -0.014, 0.156, 0.102, 0.100, 22, 2.5),
      squircleRing(pelvis.y + 0.022, 0, -0.024, 0.150, 0.102, 0.098, 22, 2.6),
    ],
    true,
  );
  push(hipSaddle, matIdx.hips ?? matIdx.pants, { rigidBone: "pelvis" }, false);

  const buildLeg = (side, hip, knee, ankle) => {
    const rule = rules.leg(side);
    const hipTop = new THREE.Vector3(hip.x, pelvis.y + 0.005, hip.z);
    // Overlapping hip socket & seamless continuous knee bridge sphere (eliminates knee slice in Walk/Run!)
    push(transformed(new THREE.SphereGeometry(0.082, 16, 12), { pos: [hipTop.x, hipTop.y - 0.015, hipTop.z] }), matIdx.pants, rule, false);
    push(loftLimbSegment(hipTop, knee, 0.082, 0.072, 16), matIdx.pants, rule, false);
    push(transformed(new THREE.SphereGeometry(0.073, 16, 12), { pos: [knee.x, knee.y, knee.z] }), matIdx.pants, rule, false);

    if (opts.boots) {
      const bootTop = knee.clone().lerp(ankle, 0.56);
      push(loftLimbSegment(knee, bootTop, 0.073, 0.068, 16), matIdx.pants, rule, false);
      push(loftLimbSegment(bootTop, ankle.clone().setY(0.095), 0.072, 0.064, 16), matIdx.shoe, rule, false);
    } else {
      push(loftLimbSegment(knee, ankle.clone().setY(0.105), 0.072, 0.067, 16), matIdx.pants, rule, false);
    }

    const shoe = transformed(beveledBox(0.132, 0.104, 0.24, 0.012), { pos: [ankle.x, 0.052, 0.05] });
    push(shoe, matIdx.shoe, rule, false);
  };

  buildLeg("l", hipL, kneeL, ankleL);
  buildLeg("r", hipR, kneeR, ankleR);
}

/**
 * Build the official glitch-free Reverse Decision protagonist in one of 6 costumes.
 */
export function buildRDCharacter(rig, costume = "casual") {
  const c = costume.toLowerCase();
  if (!RD_COSTUMES.includes(c)) {
    throw new Error(`Unknown costume ${JSON.stringify(costume)}. Available: ${RD_COSTUMES.join(", ")}`);
  }

  const rules = getCleanRules();
  const parts = [];
  const push = (geo, matIdx, rule, flat = false) =>
    parts.push({ geo: skinGeometry(geo, rig, rule, flat), matIdx });

  // Build 14-ring spline torso profile once cleanly (guaranteed smooth, watertight, zero twists)
  const buildSmoothTorso = (matIdx, expand = 0.0) => {
    const rings = [];
    const steps = 13;
    for (let i = 0; i <= steps; i++) {
      const y = 0.935 + ((1.462 - 0.935) * i) / steps;
      const s = sampleTorso(y);
      rings.push(squircleRing(y, 0, s.cz, s.rx + expand, s.rzf + expand, s.rzb + expand, 24, 2.6));
    }
    push(loftRings(rings, true), matIdx, rules.torso, false);
  };

  let mats = [];

  if (c === "casual") {
    // Signature Image 1 Protagonist: white button-up shirt, pocket, watch, belt, navy slacks
    mats = [
      new THREE.MeshStandardMaterial({ name: "Skin", color: 0xf4ae87, roughness: 0.52, metalness: 0.02 }), // 0
      new THREE.MeshStandardMaterial({ name: "ShirtWhite", color: 0xf1f5f9, roughness: 0.56, metalness: 0.02 }), // 1
      new THREE.MeshStandardMaterial({ name: "ButtonGrey", color: 0x94a3b8, roughness: 0.45, metalness: 0.1 }), // 2
      new THREE.MeshStandardMaterial({ name: "NavySlacks", color: 0x263f66, roughness: 0.65, metalness: 0.04 }), // 3
      new THREE.MeshStandardMaterial({ name: "BlondeHair", color: 0xe6b84c, roughness: 0.5, metalness: 0.04 }), // 4
      new THREE.MeshStandardMaterial({ name: "DarkShoeBelt", color: 0x1e222b, roughness: 0.5, metalness: 0.12 }), // 5
      new THREE.MeshStandardMaterial({ name: "SilverBuckle", color: 0xcbd5e1, roughness: 0.25, metalness: 0.65 }), // 6
      new THREE.MeshStandardMaterial({ name: "EyeBrowInk", color: 0x1e1b18, roughness: 0.45, metalness: 0.02 }), // 7
    ];
    buildSmoothTorso(1);
    push(buildConformingFrontStrip(0.97, 1.425, 0.034, 0.008, 0.003, 12), 1, rules.torso, false);
    for (const by of [1.08, 1.18, 1.28, 1.38]) {
      push(
        transformed(new THREE.CylinderGeometry(0.0085, 0.0085, 0.008, 12), {
          pos: [0.0, by, torsoSurfaceZ(0, by, true) + 0.011],
          rot: [Math.PI / 2, 0, 0],
        }),
        2,
        rules.torso,
        false,
      );
    }
    const px = 0.086, py = 1.285;
    push(
      transformed(beveledBox(0.064, 0.074, 0.012, 0.003), {
        pos: [px, py, torsoSurfaceZ(px, py, true) + 0.005],
        rot: [0, 0.22, 0],
      }),
      1,
      rules.torso,
      false,
    );
    push(
      transformed(new THREE.CylinderGeometry(0.005, 0.005, 0.006, 10), {
        pos: [px, py + 0.018, torsoSurfaceZ(px, py, true) + 0.011],
        rot: [Math.PI / 2, 0.22, 0],
      }),
      2,
      rules.torso,
      false,
    );
    addWrapCollar(push, 1, rules);
    addProtagonistHeadAndHair(push, rig, { skin: 0, hair: 4, ink: 7 }, rules);
    addArms(push, rig, { skin: 0, sleeve: 1, watch: 5 }, rules, { longSleeve: false, watch: true });
    addBeltPelvisAndLegs(push, rig, { pants: 3, belt: 5, buckle: 6, shoe: 5 }, rules);
  } else if (c === "suit") {
    // Business / Executive / Detective Blazer + Crimson Tie
    mats = [
      new THREE.MeshStandardMaterial({ name: "Skin", color: 0xf4ae87, roughness: 0.52, metalness: 0.02 }), // 0
      new THREE.MeshStandardMaterial({ name: "BlazerNavy", color: 0x1e293b, roughness: 0.58, metalness: 0.06 }), // 1
      new THREE.MeshStandardMaterial({ name: "ShirtWhite", color: 0xf8fafc, roughness: 0.52, metalness: 0.02 }), // 2
      new THREE.MeshStandardMaterial({ name: "CrimsonTie", color: 0xc92a2a, roughness: 0.42, metalness: 0.06 }), // 3
      new THREE.MeshStandardMaterial({ name: "BlondeHair", color: 0xe6b84c, roughness: 0.5, metalness: 0.04 }), // 4
      new THREE.MeshStandardMaterial({ name: "LeatherBlack", color: 0x18181b, roughness: 0.42, metalness: 0.14 }), // 5
      new THREE.MeshStandardMaterial({ name: "GoldAccent", color: 0xf59e0b, roughness: 0.28, metalness: 0.6 }), // 6
      new THREE.MeshStandardMaterial({ name: "EyeBrowInk", color: 0x1e1b18, roughness: 0.45, metalness: 0.02 }), // 7
    ];
    buildSmoothTorso(2); // crisp inner dress shirt
    addOpenCoatShell(push, 1, 3, rules, { expand: 0.016, yTop: 1.442, yBot: 0.905, gapHalfX: 0.048, pocketSquare: true, skirtFlare: 0.14 });
    // Conforming crimson necktie + knot + tie clip
    push(buildConformingFrontStrip(1.06, 1.41, 0.032, 0.012, 0.005, 10), 3, rules.torso, false);
    push(
      transformed(beveledBox(0.038, 0.036, 0.022, 0.004), {
        pos: [0.0, 1.42, torsoSurfaceZ(0, 1.42, true) + 0.014],
      }),
      3,
      rules.torso,
      false,
    );
    push(
      transformed(new THREE.BoxGeometry(0.036, 0.009, 0.008), {
        pos: [0.0, 1.24, torsoSurfaceZ(0, 1.24, true) + 0.019],
      }),
      6,
      rules.torso,
      false,
    );
    addWrapCollar(push, 2, rules);
    addProtagonistHeadAndHair(push, rig, { skin: 0, hair: 4, ink: 7 }, rules);
    addArms(push, rig, { skin: 0, sleeve: 1, cuff: 2, watch: 5 }, rules, { longSleeve: true, watch: false });
    addBeltPelvisAndLegs(push, rig, { pants: 1, belt: 5, buckle: 6, shoe: 5 }, rules);
  } else if (c === "worker") {
    // High-Vis Safety / Reactor & Construction Technician + Yellow Hard Hat
    mats = [
      new THREE.MeshStandardMaterial({ name: "Skin", color: 0xf4ae87, roughness: 0.52, metalness: 0.02 }), // 0
      new THREE.MeshStandardMaterial({ name: "HiVisOrange", color: 0xea580c, roughness: 0.55, metalness: 0.04 }), // 1
      new THREE.MeshStandardMaterial({ name: "HiVisYellow", color: 0xfacc15, roughness: 0.35, metalness: 0.1 }), // 2
      new THREE.MeshStandardMaterial({ name: "WorkNavy", color: 0x334155, roughness: 0.68, metalness: 0.04 }), // 3
      new THREE.MeshStandardMaterial({ name: "BlondeHair", color: 0xe6b84c, roughness: 0.5, metalness: 0.04 }), // 4
      new THREE.MeshStandardMaterial({ name: "BootBrown", color: 0x4a2f1d, roughness: 0.62, metalness: 0.08 }), // 5
      new THREE.MeshStandardMaterial({ name: "ReflectiveSilver", color: 0xe2e8f0, roughness: 0.22, metalness: 0.55 }), // 6
      new THREE.MeshStandardMaterial({ name: "EyeBrowInk", color: 0x1e1b18, roughness: 0.45, metalness: 0.02 }), // 7
    ];
    buildSmoothTorso(1); // safety orange jacket torso
    push(buildConformingFrontStrip(0.96, 1.44, 0.02, 0.008, 0.004, 12), 3, rules.torso, false); // dark front zipper
    // Twin 360-degree high-vis reflective bands (yellow + silver stripe)
    push(buildConformingTorsoBand(1.06, 1.115, 0.005, 24), 2, rules.torso, false);
    push(buildConformingTorsoBand(1.075, 1.10, 0.008, 24), 6, rules.torso, false);
    push(buildConformingTorsoBand(1.22, 1.275, 0.005, 24), 2, rules.torso, false);
    push(buildConformingTorsoBand(1.235, 1.26, 0.008, 24), 6, rules.torso, false);
    addWrapCollar(push, 1, rules);
    addProtagonistHeadAndHair(push, rig, { skin: 0, hair: 4, ink: 7 }, rules, { headwear: "hardhat", headwearMat: 2 });
    addArms(push, rig, { skin: 0, sleeve: 1, cuff: 3, watch: 7 }, rules, { longSleeve: true, watch: false });
    addBeltPelvisAndLegs(push, rig, { pants: 3, belt: 7, buckle: 6, shoe: 5 }, rules, { boots: true });
  } else if (c === "doctor") {
    // Medical Lab Scientist / Surgeon: Open White Lab Coat over Teal Scrubs + Stethoscope
    mats = [
      new THREE.MeshStandardMaterial({ name: "Skin", color: 0xf4ae87, roughness: 0.52, metalness: 0.02 }), // 0
      new THREE.MeshStandardMaterial({ name: "LabCoatWhite", color: 0xf8fafc, roughness: 0.52, metalness: 0.02 }), // 1
      new THREE.MeshStandardMaterial({ name: "ScrubsTeal", color: 0x0f766e, roughness: 0.62, metalness: 0.04 }), // 2
      new THREE.MeshStandardMaterial({ name: "ScopeSteel", color: 0xcbd5e1, roughness: 0.25, metalness: 0.72 }), // 3
      new THREE.MeshStandardMaterial({ name: "BlondeHair", color: 0xe6b84c, roughness: 0.5, metalness: 0.04 }), // 4
      new THREE.MeshStandardMaterial({ name: "ScopeTube", color: 0x1e293b, roughness: 0.5, metalness: 0.08 }), // 5
      new THREE.MeshStandardMaterial({ name: "AccentBlue", color: 0x3b82f6, roughness: 0.4, metalness: 0.1 }), // 6
      new THREE.MeshStandardMaterial({ name: "EyeBrowInk", color: 0x1e1b18, roughness: 0.45, metalness: 0.02 }), // 7
    ];
    buildSmoothTorso(2); // teal scrubs base
    addOpenCoatShell(push, 1, 6, rules, {
      expand: 0.024,
      yTop: 1.442,
      yBot: 0.82,
      gapHalfX: 0.068,
      pocketSquare: false,
      skirtFlare: 0.22,
    });
    // Pens inside coat breast pocket + stethoscope around collar
    const px = 0.095, py = 1.275;
    push(
      transformed(beveledBox(0.058, 0.072, 0.012, 0.003), {
        pos: [px, py, torsoSurfaceZ(px, py, true, 2.6, 0.024) + 0.006],
        rot: [0, 0.22, 0],
      }),
      1,
      rules.torso,
      false,
    );
    push(
      transformed(new THREE.CylinderGeometry(0.005, 0.005, 0.04, 8), {
        pos: [px + 0.008, py + 0.042, torsoSurfaceZ(px, py, true, 2.6, 0.024) + 0.01],
        rot: [0, 0, -0.08],
      }),
      6,
      rules.torso,
      false,
    );
    // Stethoscope U-tube draped cleanly forward around collar onto upper chest + silver chest disc
    const scopeArc = transformed(new THREE.TorusGeometry(0.095, 0.010, 10, 22, Math.PI * 1.45), {
      pos: [0.0, 1.39, 0.022],
      rot: [Math.PI * 0.42, 0, Math.PI * 0.78],
    });
    push(scopeArc, 5, rules.torso, false);
    push(
      transformed(new THREE.CylinderGeometry(0.022, 0.022, 0.014, 14), {
        pos: [-0.046, 1.255, torsoSurfaceZ(-0.046, 1.255, true, 2.6, 0.024) + 0.008],
        rot: [Math.PI / 2, 0, 0],
      }),
      3,
      rules.torso,
      false,
    );
    addWrapCollar(push, 2, rules);
    addProtagonistHeadAndHair(push, rig, { skin: 0, hair: 4, ink: 7 }, rules);
    addArms(push, rig, { skin: 0, sleeve: 1, cuff: 2, watch: 5 }, rules, { longSleeve: true, watch: false });
    addBeltPelvisAndLegs(push, rig, { pants: 2, belt: 5, buckle: 3, shoe: 1 }, rules, { noBelt: true });
  } else if (c === "pilot") {
    // Flight / Skydiver / Astronaut Suit + Harness Straps + Aviator Goggles
    mats = [
      new THREE.MeshStandardMaterial({ name: "Skin", color: 0xf4ae87, roughness: 0.52, metalness: 0.02 }), // 0
      new THREE.MeshStandardMaterial({ name: "FlightOlive", color: 0x3b4d3b, roughness: 0.62, metalness: 0.06 }), // 1
      new THREE.MeshStandardMaterial({ name: "HarnessDark", color: 0x1e222b, roughness: 0.52, metalness: 0.14 }), // 2
      new THREE.MeshStandardMaterial({ name: "BuckleSteel", color: 0xcbd5e1, roughness: 0.25, metalness: 0.68 }), // 3
      new THREE.MeshStandardMaterial({ name: "BlondeHair", color: 0xe6b84c, roughness: 0.5, metalness: 0.04 }), // 4
      new THREE.MeshStandardMaterial({ name: "PatchOrange", color: 0xf97316, roughness: 0.45, metalness: 0.06 }), // 5
      new THREE.MeshStandardMaterial({ name: "GoggleAmber", color: 0xf59e0b, roughness: 0.18, metalness: 0.25 }), // 6
      new THREE.MeshStandardMaterial({ name: "EyeBrowInk", color: 0x1e1b18, roughness: 0.45, metalness: 0.02 }), // 7
    ];
    buildSmoothTorso(1);
    // Central zip + Twin shoulder parachute/harness straps + chest clasp buckle
    push(buildConformingFrontStrip(0.95, 1.44, 0.016, 0.007, 0.003, 12), 2, rules.torso, false);
    for (const s of [-1, 1]) {
      push(buildConformingFrontStrip(0.96, 1.435, 0.036, 0.012, 0.005, 12, 0, s * 0.072), 2, rules.torso, false);
    }
    push(
      transformed(beveledBox(0.11, 0.044, 0.02, 0.004), {
        pos: [0.0, 1.26, torsoSurfaceZ(0, 1.26, true) + 0.016],
      }),
      3,
      rules.torso,
      false,
    );
    // Orange emergency chest patch
    const px = 0.105, py = 1.335;
    push(
      transformed(beveledBox(0.044, 0.032, 0.01, 0.002), {
        pos: [px, py, torsoSurfaceZ(px, py, true) + 0.006],
        rot: [0, 0.28, 0],
      }),
      5,
      rules.torso,
      false,
    );
    addWrapCollar(push, 1, rules);
    addProtagonistHeadAndHair(push, rig, { skin: 0, hair: 4, ink: 7 }, rules, {
      headwear: "goggles",
      goggleFrameMat: 2,
      goggleLensMat: 6,
    });
    addArms(push, rig, { skin: 0, sleeve: 1, cuff: 2, watch: 2 }, rules, { longSleeve: true, watch: false });
    addBeltPelvisAndLegs(push, rig, { pants: 1, belt: 2, buckle: 3, shoe: 2 }, rules, { boots: true });
  } else {
    // superhero: Cobalt Supersuit, Crimson Shoulders/Cape/Trunks/Boots, Gold Emblem & Belt
    mats = [
      new THREE.MeshStandardMaterial({ name: "Skin", color: 0xf4ae87, roughness: 0.52, metalness: 0.02 }), // 0
      new THREE.MeshStandardMaterial({ name: "HeroBlue", color: 0x2563eb, roughness: 0.44, metalness: 0.12 }), // 1
      new THREE.MeshStandardMaterial({ name: "HeroCrimson", color: 0xd93829, roughness: 0.42, metalness: 0.1 }), // 2
      new THREE.MeshStandardMaterial({ name: "HeroGold", color: 0xf6c927, roughness: 0.28, metalness: 0.6 }), // 3
      new THREE.MeshStandardMaterial({ name: "BlondeHair", color: 0xe6b84c, roughness: 0.5, metalness: 0.04 }), // 4
      new THREE.MeshStandardMaterial({ name: "NavyShade", color: 0x1e3a8a, roughness: 0.52, metalness: 0.1 }), // 5
      new THREE.MeshStandardMaterial({ name: "WhiteTrim", color: 0xf8fafc, roughness: 0.4, metalness: 0.05 }), // 6
      new THREE.MeshStandardMaterial({ name: "EyeBrowInk", color: 0x1e1b18, roughness: 0.45, metalness: 0.02 }), // 7
    ];
    buildSmoothTorso(1);
    // Crimson neck-yoke collar band + crisp chest crest
    push(buildConformingTorsoBand(1.425, 1.462, 0.006, 24), 2, rules.neck, false);
    const czEmblem = torsoSurfaceZ(0, 1.29, true) + 0.01;
    push(
      transformed(new THREE.CylinderGeometry(0.072, 0.072, 0.016, 5), {
        pos: [0.0, 1.29, czEmblem],
        rot: [Math.PI / 2, Math.PI, 0],
        scale: [1.18, 1.0, 0.92],
      }),
      2,
      rules.torso,
      false,
    );
    push(
      transformed(new THREE.CylinderGeometry(0.048, 0.048, 0.02, 5), {
        pos: [0.0, 1.295, czEmblem + 0.004],
        rot: [Math.PI / 2, Math.PI, 0],
        scale: [1.15, 1.0, 0.88],
      }),
      3,
      rules.torso,
      false,
    );
    // Contoured crimson cape draping cleanly behind the shoulders/back (outward wound!)
    const capeGeo = loftRings(
      [
        [[-0.27, 0.28, -0.34], [-0.12, 0.34, -0.36], [0.0, 0.3, -0.37], [0.12, 0.34, -0.36], [0.27, 0.28, -0.34], [0.25, 0.27, -0.37], [0.0, 0.29, -0.4], [-0.25, 0.27, -0.37]],
        [[-0.24, 0.68, -0.25], [-0.1, 0.7, -0.27], [0.0, 0.69, -0.28], [0.1, 0.7, -0.27], [0.24, 0.68, -0.25], [0.22, 0.67, -0.28], [0.0, 0.68, -0.31], [-0.22, 0.67, -0.28]],
        [[-0.2, 1.12, -0.17], [-0.08, 1.13, -0.19], [0.0, 1.13, -0.2], [0.08, 1.13, -0.19], [0.2, 1.12, -0.17], [0.18, 1.11, -0.2], [0.0, 1.12, -0.22], [-0.18, 1.11, -0.2]],
        [[-0.17, 1.44, -0.1], [-0.07, 1.45, -0.11], [0.0, 1.45, -0.11], [0.07, 1.45, -0.11], [0.17, 1.44, -0.1], [0.15, 1.44, -0.13], [0.0, 1.44, -0.14], [-0.15, 1.44, -0.13]],
      ],
      true,
    );
    push(capeGeo, 2, {
      segments: [
        { bone: "spine_03", to: "neck_01", sigma: 0.22, bias: 1.0 },
        { bone: "spine_02", to: "spine_03", sigma: 0.26, bias: 0.9 },
        { bone: "spine_01", to: "spine_02", sigma: 0.3, bias: 0.8 },
        { bone: "pelvis", sigma: 0.38, bias: 0.75 },
      ],
    }, false);
    addProtagonistHeadAndHair(push, rig, { skin: 0, hair: 4, ink: 7 }, rules);
    addArms(push, rig, { skin: 0, sleeve: 1, gloveArm: 2, cuff: 3, hand: 2 }, rules, { longSleeve: true, watch: false });
    addBeltPelvisAndLegs(push, rig, { pants: 1, hips: 2, belt: 3, buckle: 3, shoe: 2 }, rules, { boots: true });
  }

  return finalizeMesh(parts, mats, `RD_${c}`, rig);
}

function parseArgs(argv) {
  const opts = { costume: "casual", out: null, all: false, list: false };
  for (let i = 0; i < argv.length; i++) {
    if ((argv[i] === "--costume" || argv[i] === "--variant") && i + 1 < argv.length) opts.costume = argv[++i].toLowerCase();
    else if (argv[i] === "--out" && i + 1 < argv.length) opts.out = path.resolve(argv[++i]);
    else if (argv[i] === "--all") opts.all = true;
    else if (argv[i] === "--list") opts.list = true;
    else throw new Error(`Unknown or incomplete option: ${argv[i]}`);
  }
  return opts;
}

export async function generateRDCostume(costume, outPath) {
  const rig = buildSkeletonFromSpec(path.join(HERE, "hero_skeleton.json"));
  const mesh = buildRDCharacter(rig, costume);

  const scene = new THREE.Scene();
  scene.name = mesh.name;
  scene.add(rig.armature);
  scene.add(mesh);

  const exporter = new GLTFExporter();
  const glbBuffer = await new Promise((resolve, reject) => {
    exporter.parse(
      scene,
      (res) => resolve(Buffer.from(res)),
      (err) => reject(err),
      { binary: true },
    );
  });

  fs.mkdirSync(path.dirname(outPath), { recursive: true });
  fs.writeFileSync(outPath, glbBuffer);

  const pos = mesh.geometry.getAttribute("position");
  const bbox = new THREE.Box3().setFromBufferAttribute(pos);
  return {
    costume,
    out: outPath,
    bytes: glbBuffer.length,
    triangles: Math.round(pos.count / 3),
    bones: rig.bones.length,
    materials: mesh.material.length,
    bounds: {
      min: bbox.min.toArray().map((n) => +n.toFixed(4)),
      max: bbox.max.toArray().map((n) => +n.toFixed(4)),
    },
  };
}

const isMain = process.argv[1] && path.resolve(process.argv[1]) === path.resolve(new URL(import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, "$1"));
if (isMain) {
  const opts = parseArgs(process.argv.slice(2));
  if (opts.list) {
    console.log(JSON.stringify(RD_COSTUMES));
  } else if (opts.all) {
    const reports = [];
    for (const c of RD_COSTUMES) {
      const outPath = path.join(RENDERANYTHING_ROOT, "assets", "models", "reverse_decision", `rd_${c}.glb`);
      reports.push(await generateRDCostume(c, outPath));
    }
    console.log(JSON.stringify(reports, null, 2));
  } else {
    const outPath =
      opts.out || path.join(RENDERANYTHING_ROOT, "assets", "models", "reverse_decision", `rd_${opts.costume}.glb`);
    console.log(JSON.stringify(await generateRDCostume(opts.costume, outPath)));
  }
}
