/**
 * Procedural Three.js SkinnedMesh Hero Builder for Reverse Decision.
 *
 * Generates a stylized hero character completely from Three.js procedural geometry,
 * rigged to the Mesh2Motion 66-bone human hierarchy with anatomical segment-capsule
 * skin weights and multi-material PBR shading, exported to a binary GLB ready for
 * `glb_kit_prep.mjs` + Mesh2Motion animation packing + Raea `<Model>`.
 *
 * Usage:
 *   node video_workflows/reverse_decision_raea/three_hero_builder.mjs [--out assets/models/reverse_decision/hero.glb] [--variant hero|pilot]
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

const THREE = await import(pathToFileURL(require.resolve("three")).href);
const { GLTFExporter } = await import(
  pathToFileURL(require.resolve("three/examples/jsm/exporters/GLTFExporter.js")).href
);
const { mergeGeometries } = await import(
  pathToFileURL(require.resolve("three/examples/jsm/utils/BufferGeometryUtils.js")).href
);

// Polyfills required by Three.js GLTFExporter in Node.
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

function parseArgs(argv) {
  const opts = {
    out: path.join(RENDERANYTHING_ROOT, "assets", "models", "reverse_decision", "hero.glb"),
    variant: "hero",
  };
  for (let i = 0; i < argv.length; i++) {
    if (argv[i] === "--out" && i + 1 < argv.length) opts.out = path.resolve(argv[++i]);
    else if (argv[i] === "--variant" && i + 1 < argv.length) opts.variant = argv[++i].toLowerCase();
    else throw new Error(`Unknown or incomplete option: ${argv[i]}`);
  }
  return opts;
}

function buildSkeletonFromSpec(specPath) {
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
 * Compute normalized up-to-4 skin weights for every vertex using anatomical bone chains
 * (segments + falloff radii) or rigid binding onto a single bone.
 */
function skinGeometry(rawGeo, { byName, worldPos }, rule) {
  // Preserve analytic smooth normals BEFORE converting indexed geometry cleanly.
  const preGeo = rawGeo.clone();
  if (!preGeo.getAttribute("normal")) preGeo.computeVertexNormals();
  const geo = preGeo.index ? preGeo.toNonIndexed() : preGeo;

  // Ensure UVs always exist cleanly for GLTFExporter & Bevy materials.
  const count = geo.getAttribute("position").count;
  if (!geo.getAttribute("uv")) {
    const uvs = new Float32Array(count * 2);
    geo.setAttribute("uv", new THREE.BufferAttribute(uvs, 2));
  }

  const pos = geo.getAttribute("position");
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
    // rule.segments = [{ bone: string, to?: string, toPos?: [x,y,z], sigma: number, bias?: number }]
    const resolvedSegs = rule.segments.map((seg) => {
      const bIdx = byName.get(seg.bone);
      if (bIdx === undefined) throw new Error(`Missing bone ${seg.bone}`);
      const a = worldPos.get(seg.bone).clone();
      let b = a.clone();
      if (seg.to && worldPos.has(seg.to)) {
        b = worldPos.get(seg.to).clone();
      } else if (seg.toPos) {
        b = new THREE.Vector3(...seg.toPos);
      }
      return { bIdx, a, b, invTwoSigmaSq: 1 / (2 * seg.sigma * seg.sigma), bias: seg.bias ?? 1.0 };
    });

    for (let i = 0; i < count; i++) {
      p.fromBufferAttribute(pos, i);
      const cands = resolvedSegs.map((s) => {
        const d2 = distPointToSegmentSq(p, s.a, s.b);
        return { bIdx: s.bIdx, w: Math.exp(-d2 * s.invTwoSigmaSq) * s.bias };
      });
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

function makePart(geo, matIdx, skinRule, rig) {
  const skinned = skinGeometry(geo, rig, skinRule);
  return { geo: skinned, matIdx };
}

function transformed(geo, { pos = [0, 0, 0], rot = [0, 0, 0], scale = [1, 1, 1] } = {}) {
  const g = geo.clone();
  const m = new THREE.Matrix4();
  const q = new THREE.Quaternion().setFromEuler(new THREE.Euler(rot[0], rot[1], rot[2], "XYZ"));
  m.compose(new THREE.Vector3(...pos), q, new THREE.Vector3(...scale));
  g.applyMatrix4(m);
  return g;
}

/**
 * Capsule spanning strictly between two world-space endpoints `a` and `b`.
 */
function limbSegmentGeo(a, b, rTop, rBot, radialSegs = 16) {
  const len = a.distanceTo(b);
  const geo = new THREE.CylinderGeometry(rTop, rBot, len, radialSegs, 6, false);
  const mid = new THREE.Vector3().addVectors(a, b).multiplyScalar(0.5);
  const dir = new THREE.Vector3().subVectors(a, b).normalize();
  const q = new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 1, 0), dir);
  const mat = new THREE.Matrix4().compose(mid, q, new THREE.Vector3(1, 1, 1));
  geo.applyMatrix4(mat);
  return geo;
}

function createMaterials(variant) {
  const isPilot = variant === "pilot";
  return [
    // 0: Warm Stylized Skin
    new THREE.MeshStandardMaterial({ name: "Skin", color: 0xf1bfa0, roughness: 0.58, metalness: 0.0 }),
    // 1: Undersuit Navy / Tactical Trousers
    new THREE.MeshStandardMaterial({ name: "Suit_Dark", color: isPilot ? 0x1e293b : 0x1f2937, roughness: 0.68, metalness: 0.08 }),
    // 2: Hero Jacket / Flight Suit Core
    new THREE.MeshStandardMaterial({ name: "Suit_Primary", color: isPilot ? 0xea580c : 0xdc2626, roughness: 0.45, metalness: 0.12 }),
    // 3: Gold / Amber Emblem & Trim
    new THREE.MeshStandardMaterial({ name: "Accent_Gold", color: 0xf5b73b, roughness: 0.32, metalness: 0.55 }),
    // 4: Dark Charcoal Boots, Belt & Gloves
    new THREE.MeshStandardMaterial({ name: "Gear_Charcoal", color: 0x111827, roughness: 0.55, metalness: 0.15 }),
    // 5: Stylized Dark Hair
    new THREE.MeshStandardMaterial({ name: "Hair", color: 0x1f1916, roughness: 0.72, metalness: 0.04 }),
    // 6: Eye Sclera / White Highlight
    new THREE.MeshStandardMaterial({ name: "Eye_White", color: 0xf8fafc, roughness: 0.25, metalness: 0.0 }),
    // 7: Iris / Visor Tint
    new THREE.MeshStandardMaterial({
      name: "Visor_Or_Iris",
      color: isPilot ? 0x38bdf8 : 0x1e3a5f,
      roughness: 0.16,
      metalness: isPilot ? 0.45 : 0.1,
    }),
  ];
}

function buildHeroGeometry(rig, variant) {
  const { worldPos } = rig;
  const parts = [];

  const pelvis = worldPos.get("pelvis");
  const neck = worldPos.get("neck_01");
  const headBase = worldPos.get("head");

  const shL = worldPos.get("upperarm_l");
  const elL = worldPos.get("lowerarm_l");
  const wrL = worldPos.get("hand_l");
  const tipL = worldPos.get("middle_04_leaf_l");

  const shR = worldPos.get("upperarm_r");
  const elR = worldPos.get("lowerarm_r");
  const wrR = worldPos.get("hand_r");
  const tipR = worldPos.get("middle_04_leaf_r");

  const hipL = worldPos.get("thigh_l");
  const kneeL = worldPos.get("calf_l");
  const ankleL = worldPos.get("foot_l");
  const ballL = worldPos.get("ball_l");

  const hipR = worldPos.get("thigh_r");
  const kneeR = worldPos.get("calf_r");
  const ankleR = worldPos.get("foot_r");
  const ballR = worldPos.get("ball_r");

  const torsoRule = {
    segments: [
      { bone: "pelvis", to: "spine_01", sigma: 0.09 },
      { bone: "spine_01", to: "spine_02", sigma: 0.11 },
      { bone: "spine_02", to: "spine_03", sigma: 0.12 },
      { bone: "spine_03", to: "neck_01", sigma: 0.11 },
      { bone: "clavicle_l", to: "upperarm_l", sigma: 0.08, bias: 0.45 },
      { bone: "clavicle_r", to: "upperarm_r", sigma: 0.08, bias: 0.45 },
    ],
  };

  // --- 1. SCULPTED TORSO (Lathe profile sitting cleanly inside belt hem) ---
  const torsoPts = [
    new THREE.Vector2(0.01, 0.025),
    new THREE.Vector2(0.132, 0.04),
    new THREE.Vector2(0.134, 0.12),
    new THREE.Vector2(0.155, 0.25),
    new THREE.Vector2(0.188, 0.39),
    new THREE.Vector2(0.174, 0.47),
    new THREE.Vector2(0.092, 0.525),
    new THREE.Vector2(0.01, 0.538),
  ];
  const torsoGeo = transformed(new THREE.LatheGeometry(torsoPts, 32), {
    pos: [0.0, pelvis.y, -0.025],
    scale: [1.0, 1.0, 0.64],
  });
  parts.push(makePart(torsoGeo, 2, torsoRule, rig));

  // Seamless dark pelvis hip-bridge connecting trousers into the belt with zero red hem peek
  const pelvisBridge = transformed(new THREE.SphereGeometry(0.155, 24, 16), {
    pos: [0.0, pelvis.y - 0.008, -0.018],
    scale: [1.06, 0.72, 0.66],
  });
  parts.push(makePart(pelvisBridge, 1, { rigidBone: "pelvis" }, rig));

  // Recessed upper-chest collar inset only (never fights the tapered lower waist)
  const vestCenter = transformed(new THREE.CylinderGeometry(0.072, 0.048, 0.21, 20), {
    pos: [0.0, 1.375, 0.042],
    scale: [0.95, 1.0, 0.56],
  });
  parts.push(makePart(vestCenter, 1, torsoRule, rig));

  const collar = transformed(new THREE.CylinderGeometry(0.086, 0.094, 0.08, 24, 2, true), {
    pos: [0.0, 1.465, -0.02],
    scale: [1.0, 1.0, 0.92],
  });
  parts.push(makePart(collar, 2, torsoRule, rig));

  // Hero chest emblem cleanly proud of vest surface (zero z-clipping)
  const emblem = transformed(new THREE.CylinderGeometry(0.05, 0.05, 0.024, 6), {
    pos: [0.0, 1.29, 0.112],
    rot: [Math.PI / 2, 0, 0],
  });
  parts.push(makePart(emblem, 3, { rigidBone: "spine_03" }, rig));

  // Utility belt & gold buckle
  const belt = transformed(new THREE.CylinderGeometry(0.156, 0.158, 0.068, 28), {
    pos: [0.0, 0.955, -0.022],
    scale: [1.0, 1.0, 0.72],
  });
  parts.push(makePart(belt, 4, { rigidBone: "pelvis" }, rig));

  const buckle = transformed(new THREE.BoxGeometry(0.082, 0.056, 0.036), {
    pos: [0.0, 0.955, 0.096],
  });
  parts.push(makePart(buckle, 3, { rigidBone: "pelvis" }, rig));

  // --- 2. NECK & SCULPTED STYLIZED HEAD ---
  const neckGeo = limbSegmentGeo(
    new THREE.Vector3(0, 1.42, -0.04),
    new THREE.Vector3(0, 1.56, 0.005),
    0.056,
    0.064,
    14,
  );
  parts.push(
    makePart(
      neckGeo,
      0,
      {
        segments: [
          { bone: "spine_03", to: "neck_01", sigma: 0.06 },
          { bone: "neck_01", to: "head", sigma: 0.05 },
          { bone: "head", sigma: 0.06, bias: 0.5 },
        ],
      },
      rig,
    ),
  );

  // Stylized head sculpted via Lathe + slight jaw forward bias (bound rigidly to `head`)
  const headPts = [
    new THREE.Vector2(0.005, -0.095),
    new THREE.Vector2(0.062, -0.075),
    new THREE.Vector2(0.092, -0.02),
    new THREE.Vector2(0.104, 0.05),
    new THREE.Vector2(0.098, 0.11),
    new THREE.Vector2(0.065, 0.155),
    new THREE.Vector2(0.005, 0.168),
  ];
  const headCenterY = headBase.y + 0.042;
  const headCenterZ = headBase.z + 0.012;
  const cranium = transformed(new THREE.LatheGeometry(headPts, 32), {
    pos: [0, headCenterY, headCenterZ],
    scale: [0.92, 1.0, 1.04],
  });
  parts.push(makePart(cranium, 0, { rigidBone: "head" }, rig));

  // Ears
  for (const s of [-1, 1]) {
    const ear = transformed(new THREE.SphereGeometry(0.025, 14, 12), {
      pos: [s * 0.095, headCenterY + 0.005, headCenterZ - 0.008],
      scale: [0.45, 1.15, 0.7],
    });
    parts.push(makePart(ear, 0, { rigidBone: "head" }, rig));
  }

  // Nose bridge + subtle mouth line
  const nose = transformed(new THREE.ConeGeometry(0.016, 0.04, 12), {
    pos: [0.0, headCenterY - 0.006, headCenterZ + 0.106],
    rot: [Math.PI * 0.45, 0, 0],
    scale: [0.85, 1.0, 0.85],
  });
  parts.push(makePart(nose, 0, { rigidBone: "head" }, rig));

  const mouth = transformed(new THREE.CylinderGeometry(0.005, 0.005, 0.044, 10), {
    pos: [0.0, headCenterY - 0.046, headCenterZ + 0.09],
    rot: [0, 0, Math.PI / 2],
  });
  parts.push(makePart(mouth, 5, { rigidBone: "head" }, rig));

  // Eyes (sclera + iris) & dark brows
  for (const s of [-1, 1]) {
    const sclera = transformed(new THREE.SphereGeometry(0.021, 16, 12), {
      pos: [s * 0.036, headCenterY + 0.022, headCenterZ + 0.088],
      scale: [1.0, 0.92, 0.55],
    });
    parts.push(makePart(sclera, 6, { rigidBone: "head" }, rig));

    const iris = transformed(new THREE.SphereGeometry(0.012, 14, 10), {
      pos: [s * 0.036, headCenterY + 0.022, headCenterZ + 0.097],
      scale: [1.0, 1.0, 0.5],
    });
    parts.push(makePart(iris, 7, { rigidBone: "head" }, rig));

    const brow = transformed(new THREE.BoxGeometry(0.042, 0.011, 0.016), {
      pos: [s * 0.037, headCenterY + 0.049, headCenterZ + 0.095],
      rot: [0, 0, -s * 0.12],
    });
    parts.push(makePart(brow, 5, { rigidBone: "head" }, rig));
  }

  // Hair cap covering crown & nape cleanly without scalp poke-through
  if (variant === "pilot") {
    const helmetShell = transformed(new THREE.SphereGeometry(0.128, 28, 20, 0, Math.PI * 2, 0, Math.PI * 0.72), {
      pos: [0.0, headCenterY + 0.032, headCenterZ - 0.006],
      rot: [-0.22, 0, 0],
      scale: [0.98, 1.04, 1.08],
    });
    parts.push(makePart(helmetShell, 2, { rigidBone: "head" }, rig));

    const visor = transformed(new THREE.SphereGeometry(0.118, 24, 16, -Math.PI * 0.36, Math.PI * 0.72, Math.PI * 0.2, Math.PI * 0.45), {
      pos: [0.0, headCenterY + 0.02, headCenterZ + 0.018],
      rot: [0, -Math.PI / 2, 0],
    });
    parts.push(makePart(visor, 7, { rigidBone: "head" }, rig));
  } else {
    const hairCrown = transformed(new THREE.SphereGeometry(0.114, 28, 20, 0, Math.PI * 2, 0, Math.PI * 0.66), {
      pos: [0.0, headCenterY + 0.062, headCenterZ - 0.012],
      rot: [-0.28, 0, 0],
      scale: [0.95, 1.06, 1.1],
    });
    parts.push(makePart(hairCrown, 5, { rigidBone: "head" }, rig));

    const hairSwoop = transformed(new THREE.SphereGeometry(0.074, 22, 16), {
      pos: [0.012, headCenterY + 0.128, headCenterZ + 0.025],
      rot: [0.16, 0.22, -0.14],
      scale: [1.32, 0.64, 1.15],
    });
    parts.push(makePart(hairSwoop, 5, { rigidBone: "head" }, rig));
  }

  // --- 3. SHOULDERS, ARMS & GLOVED HANDS ---
  const buildArm = (side, sh, el, wr, tip) => {
    const isL = side === "l";
    const clav = isL ? "clavicle_l" : "clavicle_r";
    const up = isL ? "upperarm_l" : "upperarm_r";
    const lo = isL ? "lowerarm_l" : "lowerarm_r";
    const hd = isL ? "hand_l" : "hand_r";
    const midLeaf = isL ? "middle_04_leaf_l" : "middle_04_leaf_r";

    const armRule = {
      segments: [
        { bone: "spine_03", to: clav, sigma: 0.075, bias: 0.35 },
        { bone: clav, to: up, sigma: 0.075, bias: 0.7 },
        { bone: up, to: lo, sigma: 0.065, bias: 1.0 },
        { bone: lo, to: hd, sigma: 0.058, bias: 1.0 },
        { bone: hd, to: midLeaf, sigma: 0.055, bias: 1.0 },
      ],
    };

    // Soft shoulder cap bridging jacket chest smoothly into upper sleeve
    const pauldron = transformed(new THREE.SphereGeometry(0.072, 22, 16), {
      pos: [sh.x + (isL ? -0.025 : 0.025), sh.y - 0.008, sh.z],
      scale: [1.18, 0.96, 1.0],
    });
    parts.push(makePart(pauldron, 2, armRule, rig));

    // Upper sleeve
    parts.push(makePart(limbSegmentGeo(sh, el, 0.056, 0.047, 20), 2, armRule, rig));
    // Elbow transition + dark glove/bracer forearm
    const elbow = transformed(new THREE.SphereGeometry(0.048, 16, 12), { pos: [el.x, el.y, el.z] });
    parts.push(makePart(elbow, 1, armRule, rig));
    parts.push(makePart(limbSegmentGeo(el, wr, 0.047, 0.037, 20), 4, armRule, rig));

    // Contoured palm + thumb silhouette
    const handMid = new THREE.Vector3().lerpVectors(wr, tip, 0.45);
    const palm = transformed(new THREE.SphereGeometry(0.045, 18, 14), {
      pos: [handMid.x, handMid.y, handMid.z],
      scale: [2.1, 0.52, 1.0],
    });
    parts.push(makePart(palm, 0, { rigidBone: hd }, rig));

    const thumb = transformed(new THREE.SphereGeometry(0.022, 12, 10), {
      pos: [wr.x + (isL ? 0.055 : -0.055), wr.y - 0.015, wr.z + 0.042],
      rot: [0, isL ? -0.45 : 0.45, 0],
      scale: [1.65, 0.7, 0.72],
    });
    parts.push(makePart(thumb, 0, { rigidBone: hd }, rig));

    const cuff = transformed(new THREE.CylinderGeometry(0.043, 0.045, 0.034, 18), {
      pos: [wr.x, wr.y, wr.z],
      rot: [0, 0, Math.PI / 2],
    });
    parts.push(makePart(cuff, 3, { rigidBone: lo }, rig));
  };

  buildArm("l", shL, elL, wrL, tipL);
  buildArm("r", shR, elR, wrR, tipR);

  // --- 4. LEGS, KNEE PADS & FLAT-SEATED HERO BOOTS ---
  const buildLeg = (side, hip, knee, ankle, ball) => {
    const isL = side === "l";
    const th = isL ? "thigh_l" : "thigh_r";
    const cf = isL ? "calf_l" : "calf_r";
    const ft = isL ? "foot_l" : "foot_r";
    const bl = isL ? "ball_l" : "ball_r";
    const blLeaf = isL ? "ball_leaf_l" : "ball_leaf_r";

    const legRule = {
      segments: [
        { bone: "pelvis", sigma: 0.095, bias: 0.4 },
        { bone: th, to: cf, sigma: 0.08, bias: 1.0 },
        { bone: cf, to: ft, sigma: 0.07, bias: 1.0 },
        { bone: ft, to: bl, sigma: 0.06, bias: 1.0 },
        { bone: bl, to: blLeaf, sigma: 0.055, bias: 1.0 },
      ],
    };

    // Hip socket + tapered trouser thigh
    const hipCap = transformed(new THREE.SphereGeometry(0.084, 20, 14), {
      pos: [hip.x, hip.y, hip.z],
    });
    parts.push(makePart(hipCap, 1, legRule, rig));
    parts.push(makePart(limbSegmentGeo(hip, knee, 0.082, 0.062, 22), 1, legRule, rig));

    // Knee joint & guard
    const kneeCap = transformed(new THREE.SphereGeometry(0.064, 18, 14), {
      pos: [knee.x, knee.y, knee.z],
    });
    parts.push(makePart(kneeCap, 1, legRule, rig));

    const kneePad = transformed(new THREE.BoxGeometry(0.072, 0.072, 0.034), {
      pos: [knee.x, knee.y, knee.z + 0.052],
    });
    parts.push(makePart(kneePad, 4, { rigidBone: cf }, rig));

    // Boot shaft (calf -> ankle)
    const shinSplit = new THREE.Vector3().lerpVectors(knee, ankle, 0.42);
    parts.push(makePart(limbSegmentGeo(knee, shinSplit, 0.062, 0.056, 22), 1, legRule, rig));
    parts.push(makePart(limbSegmentGeo(shinSplit, ankle, 0.061, 0.053, 22), 4, legRule, rig));

    // Sleek contoured hero boot & flush charcoal outsole seated flat at min.y = 0.000
    const bootMidZ = (ankle.z - 0.015 + ball.z + 0.08) * 0.5;
    const bootLen = (ball.z + 0.082) - (ankle.z - 0.052);
    const bootUpper = transformed(new THREE.SphereGeometry(0.062, 20, 14), {
      pos: [ankle.x, 0.05, bootMidZ],
      scale: [0.95, 0.72, bootLen / 0.125],
    });
    parts.push(makePart(bootUpper, 4, legRule, rig));

    const sole = transformed(new THREE.SphereGeometry(0.058, 18, 10), {
      pos: [ankle.x, 0.013, bootMidZ],
      scale: [0.96, 0.22, bootLen / 0.122],
    });
    parts.push(makePart(sole, 4, legRule, rig));

    const soleTrim = transformed(new THREE.CylinderGeometry(0.056, 0.056, 0.012, 18), {
      pos: [ankle.x, 0.022, bootMidZ],
      scale: [0.96, 1.0, bootLen / 0.122],
    });
    parts.push(makePart(soleTrim, 3, legRule, rig));
  };

  buildLeg("l", hipL, kneeL, ankleL, ballL);
  buildLeg("r", hipR, kneeR, ankleR, ballR);

  // Merge all geometry groups into a single multi-material SkinnedMesh geometry.
  const geometries = parts.map((p) => p.geo);
  const merged = mergeGeometries(geometries, true);
  if (!merged) throw new Error("Failed to merge procedural hero geometry");

  // Reassign materialIndex on each group directly so GLTFExporter writes exact material slots.
  merged.groups.forEach((grp, idx) => {
    grp.materialIndex = parts[idx].matIdx;
  });

  const materials = createMaterials(variant);
  const skinnedMesh = new THREE.SkinnedMesh(merged, materials);
  skinnedMesh.name = variant === "pilot" ? "ReverseDecisionPilot" : "ReverseDecisionHero";
  skinnedMesh.bind(rig.skeleton, new THREE.Matrix4());
  return skinnedMesh;
}

async function main() {
  const opts = parseArgs(process.argv.slice(2));
  const specPath = path.join(HERE, "hero_skeleton.json");
  const rig = buildSkeletonFromSpec(specPath);
  const heroMesh = buildHeroGeometry(rig, opts.variant);

  const scene = new THREE.Scene();
  scene.name = "HeroScene";
  scene.add(rig.armature);
  scene.add(heroMesh);

  const exporter = new GLTFExporter();
  const glbBuffer = await new Promise((resolve, reject) => {
    exporter.parse(
      scene,
      (res) => resolve(Buffer.from(res)),
      (err) => reject(err),
      { binary: true },
    );
  });

  fs.mkdirSync(path.dirname(opts.out), { recursive: true });
  fs.writeFileSync(opts.out, glbBuffer);

  const pos = heroMesh.geometry.getAttribute("position");
  const bbox = new THREE.Box3().setFromBufferAttribute(pos);
  console.log(
    JSON.stringify({
      out: opts.out,
      variant: opts.variant,
      bytes: glbBuffer.length,
      triangles: Math.round(pos.count / 3),
      bones: rig.bones.length,
      materials: heroMesh.material.length,
      bounds: {
        min: bbox.min.toArray().map((n) => +n.toFixed(4)),
        max: bbox.max.toArray().map((n) => +n.toFixed(4)),
      },
    }),
  );
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
