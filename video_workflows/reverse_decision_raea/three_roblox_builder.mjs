/**
 * Procedural Three.js Rigged Roblox-Style (R15 Blocky) Character Builder.
 *
 * Generates stylized chunky/beveled R15 characters completely in Three.js,
 * bound cleanly to the 66-bone Mesh2Motion human hierarchy so every character
 * supports all 250 Mesh2Motion clips (`Walk`, `Idle_A`, `Confused`,
 * `Flying Forward Super`, `Victory`, etc.) in `glb_kit_prep.mjs` + Raea `<Model>`.
 *
 * Usage:
 *   node video_workflows/reverse_decision_raea/three_roblox_builder.mjs --variant noob --out assets/models/reverse_decision/roblox_noob.glb
 *   node video_workflows/reverse_decision_raea/three_roblox_builder.mjs --all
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

const PRESETS = {
  noob: {
    name: "RobloxNoob",
    skin: 0xf7d046,
    torso: 0x2563eb,
    arms: 0xf7d046,
    hands: 0xf7d046,
    legs: 0x65a30d,
    boots: 0x4d7c0f,
    accent: 0xfacc15,
    gear: 0x1e293b,
    hair: 0x292524,
    hat: "none",
    accessory: "none",
  },
  hero: {
    name: "RobloxHero",
    skin: 0xf5c89f,
    torso: 0xdc2626,
    arms: 0xdc2626,
    hands: 0xf5c89f,
    legs: 0x1e293b,
    boots: 0x111827,
    accent: 0xf5b73b,
    gear: 0x0f172a,
    hair: 0x1e1b18,
    hat: "hair",
    accessory: "emblem",
  },
  guard: {
    name: "RobloxGuard",
    skin: 0xf2c29b,
    torso: 0x1d4ed8,
    arms: 0x1e3a8a,
    hands: 0xf2c29b,
    legs: 0x0f172a,
    boots: 0x090d16,
    accent: 0xfbbf24,
    gear: 0x1e293b,
    hair: 0x292524,
    hat: "cap",
    accessory: "badge_shades",
  },
  pilot: {
    name: "RobloxPilot",
    skin: 0xf4c59e,
    torso: 0xea580c,
    arms: 0xea580c,
    hands: 0x1f2937,
    legs: 0x334155,
    boots: 0x0f172a,
    accent: 0x38bdf8,
    gear: 0xe2e8f0,
    hair: 0x1e1b18,
    hat: "helmet_visor",
    accessory: "oxygen_pack",
  },
};

function parseArgs(argv) {
  const opts = {
    variant: "noob",
    out: null,
    all: false,
  };
  for (let i = 0; i < argv.length; i++) {
    if (argv[i] === "--variant" && i + 1 < argv.length) opts.variant = argv[++i].toLowerCase();
    else if (argv[i] === "--out" && i + 1 < argv.length) opts.out = path.resolve(argv[++i]);
    else if (argv[i] === "--all") opts.all = true;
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

/**
 * Chamfered rectangular prism centered at origin (dimensions w x h x d),
 * producing authentic beveled Roblox R15 toy blocks.
 */
function chamferedBlockGeo(w, h, d, radius = 0.016, bevel = 0.01) {
  const iw = Math.max(0.01, w - bevel * 2);
  const ih = Math.max(0.01, h - bevel * 2);
  const id = Math.max(0.01, d - bevel * 2);
  const r = Math.min(radius, iw * 0.42, ih * 0.42);

  const shape = new THREE.Shape();
  const x0 = -iw / 2;
  const y0 = -ih / 2;
  shape.moveTo(x0 + r, y0);
  shape.lineTo(x0 + iw - r, y0);
  shape.quadraticCurveTo(x0 + iw, y0, x0 + iw, y0 + r);
  shape.lineTo(x0 + iw, y0 + ih - r);
  shape.quadraticCurveTo(x0 + iw, y0 + ih, x0 + iw - r, y0 + ih);
  shape.lineTo(x0 + r, y0 + ih);
  shape.quadraticCurveTo(x0, y0 + ih, x0, y0 + ih - r);
  shape.lineTo(x0, y0 + r);
  shape.quadraticCurveTo(x0, y0, x0 + r, y0);

  const geo = new THREE.ExtrudeGeometry(shape, {
    depth: id,
    bevelEnabled: true,
    bevelSegments: 2,
    steps: 1,
    bevelSize: bevel,
    bevelThickness: bevel,
    curveSegments: 4,
  });
  geo.center();
  return geo;
}

function transformed(geo, { pos = [0, 0, 0], rot = [0, 0, 0], scale = [1, 1, 1] } = {}) {
  const g = geo.clone();
  const m = new THREE.Matrix4();
  const q = new THREE.Quaternion().setFromEuler(new THREE.Euler(rot[0], rot[1], rot[2], "XYZ"));
  m.compose(new THREE.Vector3(...pos), q, new THREE.Vector3(...scale));
  g.applyMatrix4(m);
  return g;
}

function limbBlockBetween(a, b, thickness, bevel = 0.01) {
  const len = a.distanceTo(b);
  const geo = chamferedBlockGeo(thickness, len + thickness * 0.12, thickness, thickness * 0.16, bevel);
  const mid = new THREE.Vector3().addVectors(a, b).multiplyScalar(0.5);
  const dir = new THREE.Vector3().subVectors(a, b).normalize();
  const q = new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 1, 0), dir);
  geo.applyMatrix4(new THREE.Matrix4().compose(mid, q, new THREE.Vector3(1, 1, 1)));
  return geo;
}

function bindRigid(rawGeo, boneIdx) {
  const preGeo = rawGeo.clone();
  if (!preGeo.getAttribute("normal")) preGeo.computeVertexNormals();
  const geo = preGeo.index ? preGeo.toNonIndexed() : preGeo;
  const count = geo.getAttribute("position").count;
  if (!geo.getAttribute("uv")) {
    geo.setAttribute("uv", new THREE.BufferAttribute(new Float32Array(count * 2), 2));
  }
  const skinIndices = new Uint16Array(count * 4);
  const skinWeights = new Float32Array(count * 4);
  for (let i = 0; i < count; i++) {
    skinIndices[i * 4] = boneIdx;
    skinWeights[i * 4] = 1.0;
  }
  geo.setAttribute("skinIndex", new THREE.Uint16BufferAttribute(skinIndices, 4));
  geo.setAttribute("skinWeight", new THREE.Float32BufferAttribute(skinWeights, 4));
  return geo;
}

function createRobloxMaterials(p) {
  return [
    new THREE.MeshStandardMaterial({ name: "HeadSkin", color: p.skin, roughness: 0.42, metalness: 0.02 }), // 0
    new THREE.MeshStandardMaterial({ name: "TorsoShirt", color: p.torso, roughness: 0.45, metalness: 0.04 }), // 1
    new THREE.MeshStandardMaterial({ name: "ArmSleeve", color: p.arms, roughness: 0.45, metalness: 0.04 }), // 2
    new THREE.MeshStandardMaterial({ name: "HandSkin", color: p.hands, roughness: 0.44, metalness: 0.02 }), // 3
    new THREE.MeshStandardMaterial({ name: "LegsPants", color: p.legs, roughness: 0.52, metalness: 0.04 }), // 4
    new THREE.MeshStandardMaterial({ name: "Boots", color: p.boots, roughness: 0.48, metalness: 0.12 }), // 5
    new THREE.MeshStandardMaterial({ name: "Accent", color: p.accent, roughness: 0.3, metalness: 0.48 }), // 6
    new THREE.MeshStandardMaterial({ name: "GearHair", color: p.hair, roughness: 0.5, metalness: 0.06 }), // 7
    new THREE.MeshStandardMaterial({ name: "FaceInk", color: 0x0b0f19, roughness: 0.35, metalness: 0.02 }), // 8
    new THREE.MeshStandardMaterial({ name: "GearLight", color: p.gear, roughness: 0.38, metalness: 0.25 }), // 9
  ];
}

function buildRobloxGeometry(rig, preset) {
  const { byName, worldPos } = rig;
  const parts = [];
  const push = (geo, matIdx, boneName) => {
    const idx = byName.get(boneName);
    if (idx === undefined) throw new Error(`Missing bone ${boneName}`);
    parts.push({ geo: bindRigid(geo, idx), matIdx });
  };

  const pelvis = worldPos.get("pelvis");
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

  const hipR = worldPos.get("thigh_r");
  const kneeR = worldPos.get("calf_r");
  const ankleR = worldPos.get("foot_r");

  // --- 1. ROBLOX R15 TORSO (lower pelvis block + main chamfered chest block) ---
  const hipBlock = transformed(chamferedBlockGeo(0.326, 0.165, 0.215, 0.018, 0.012), {
    pos: [0.0, pelvis.y + 0.025, -0.022],
  });
  push(hipBlock, 4, "pelvis");

  const chestBlock = transformed(chamferedBlockGeo(0.336, 0.385, 0.222, 0.022, 0.014), {
    pos: [0.0, 1.245, -0.022],
  });
  push(chestBlock, 1, "spine_02");

  // Classic Roblox neck stud cylinder
  const neckStud = transformed(new THREE.CylinderGeometry(0.062, 0.066, 0.08, 18), {
    pos: [0.0, 1.47, -0.015],
  });
  push(neckStud, 0, "neck_01");

  if (preset.accessory === "emblem") {
    const emblem = transformed(new THREE.CylinderGeometry(0.056, 0.056, 0.02, 6), {
      pos: [0.0, 1.29, 0.098],
      rot: [Math.PI / 2, 0, 0],
    });
    push(emblem, 6, "spine_02");
    const belt = transformed(chamferedBlockGeo(0.344, 0.055, 0.232, 0.012, 0.008), {
      pos: [0.0, 1.045, -0.022],
    });
    push(belt, 5, "pelvis");
  } else if (preset.accessory === "badge_shades") {
    const badge = transformed(chamferedBlockGeo(0.055, 0.062, 0.022, 0.008, 0.004), {
      pos: [0.085, 1.32, 0.096],
    });
    push(badge, 6, "spine_02");
    const belt = transformed(chamferedBlockGeo(0.344, 0.055, 0.232, 0.012, 0.008), {
      pos: [0.0, 1.045, -0.022],
    });
    push(belt, 5, "pelvis");
  } else if (preset.accessory === "oxygen_pack") {
    for (const sx of [-0.075, 0.075]) {
      const tank = transformed(new THREE.CylinderGeometry(0.058, 0.058, 0.28, 18), {
        pos: [sx, 1.26, -0.18],
      });
      push(tank, 9, "spine_02");
      const cap = transformed(new THREE.SphereGeometry(0.058, 16, 12), {
        pos: [sx, 1.4, -0.18],
      });
      push(cap, 6, "spine_02");
    }
    const strapBar = transformed(chamferedBlockGeo(0.28, 0.07, 0.05, 0.01, 0.006), {
      pos: [0.0, 1.27, -0.135],
    });
    push(strapBar, 5, "spine_02");
  }

  // --- 2. ICONIC BEVELED CYLINDER ROBLOX HEAD + CLASSIC SIMPLE FACE ---
  const headY = headBase.y + 0.08;
  const headZ = headBase.z + 0.005;
  const headPts = [
    new THREE.Vector2(0.001, -0.138),
    new THREE.Vector2(0.095, -0.138),
    new THREE.Vector2(0.132, -0.102),
    new THREE.Vector2(0.138, 0.0),
    new THREE.Vector2(0.132, 0.108),
    new THREE.Vector2(0.095, 0.144),
    new THREE.Vector2(0.001, 0.144),
  ];
  const rHead = transformed(new THREE.LatheGeometry(headPts, 32), {
    pos: [0.0, headY, headZ],
  });
  push(rHead, 0, "head");

  // Classic Roblox face (clean black oval dot eyes & curved smile or guard shades)
  if (preset.accessory === "badge_shades") {
    for (const s of [-1, 1]) {
      const lens = transformed(chamferedBlockGeo(0.068, 0.044, 0.025, 0.008, 0.004), {
        pos: [s * 0.044, headY + 0.024, headZ + 0.136],
        rot: [0, s * 0.22, 0],
      });
      push(lens, 8, "head");
    }
    const bridge = transformed(chamferedBlockGeo(0.036, 0.014, 0.02, 0.004, 0.002), {
      pos: [0.0, headY + 0.03, headZ + 0.14],
    });
    push(bridge, 8, "head");
  } else {
    for (const s of [-1, 1]) {
      const eyeDot = transformed(new THREE.SphereGeometry(0.019, 14, 12), {
        pos: [s * 0.04, headY + 0.024, headZ + 0.134],
        scale: [0.8, 1.4, 0.44],
      });
      push(eyeDot, 8, "head");
    }
  }

  // Continuous curved Roblox smile arc resting cleanly across front cheek curve
  const smileArc = transformed(new THREE.TorusGeometry(0.048, 0.0055, 8, 18, Math.PI * 0.48), {
    pos: [0.0, headY - 0.008, headZ + 0.132],
    rot: [0.0, 0.0, -Math.PI * 0.74],
    scale: [1.0, 0.85, 0.55],
  });
  push(smileArc, 8, "head");

  // Hats / Hair presets sized specifically for the Roblox cylinder head
  if (preset.hat === "hair") {
    const hairTop = transformed(chamferedBlockGeo(0.285, 0.105, 0.295, 0.032, 0.018), {
      pos: [0.0, headY + 0.125, headZ - 0.008],
    });
    push(hairTop, 7, "head");
    const hairBack = transformed(chamferedBlockGeo(0.275, 0.16, 0.11, 0.025, 0.014), {
      pos: [0.0, headY + 0.03, headZ - 0.105],
    });
    push(hairBack, 7, "head");
    const bangs = transformed(chamferedBlockGeo(0.22, 0.065, 0.08, 0.016, 0.01), {
      pos: [0.02, headY + 0.105, headZ + 0.11],
      rot: [0.15, 0.15, -0.1],
    });
    push(bangs, 7, "head");
  } else if (preset.hat === "cap") {
    const capCrown = transformed(new THREE.CylinderGeometry(0.145, 0.152, 0.11, 28), {
      pos: [0.0, headY + 0.115, headZ - 0.005],
    });
    push(capCrown, 1, "head");
    const brim = transformed(chamferedBlockGeo(0.24, 0.026, 0.14, 0.024, 0.008), {
      pos: [0.0, headY + 0.072, headZ + 0.14],
    });
    push(brim, 5, "head");
    const capBadge = transformed(new THREE.CylinderGeometry(0.024, 0.024, 0.018, 6), {
      pos: [0.0, headY + 0.115, headZ + 0.148],
      rot: [Math.PI / 2, 0, 0],
    });
    push(capBadge, 6, "head");
  } else if (preset.hat === "helmet_visor") {
    const helmet = transformed(new THREE.CylinderGeometry(0.166, 0.172, 0.24, 28), {
      pos: [0.0, headY + 0.025, headZ - 0.012],
    });
    push(helmet, 9, "head");
    const visor = transformed(new THREE.CylinderGeometry(0.169, 0.169, 0.125, 24, 1, false, -Math.PI * 0.34, Math.PI * 0.68), {
      pos: [0.0, headY + 0.015, headZ + 0.006],
    });
    push(visor, 6, "head");
  }

  // --- 3. BLOCKY R15 ARMS & WRISTS (clean flush seam at X = +-0.17) ---
  const buildRobloxArm = (side, sh, el, wr, tip) => {
    const isL = side === "l";
    const up = isL ? "upperarm_l" : "upperarm_r";
    const lo = isL ? "lowerarm_l" : "lowerarm_r";
    const hd = isL ? "hand_l" : "hand_r";

    const upStart = sh.clone().lerp(el, -0.02);
    push(limbBlockBetween(upStart, el, 0.142, 0.012), 2, up);

    // Rounded joint plug at elbow so crisp R15 bend shows no hollow gap
    const elbowCap = transformed(new THREE.SphereGeometry(0.068, 14, 12), { pos: [el.x, el.y, el.z] });
    push(elbowCap, 2, lo);

    push(limbBlockBetween(el, wr, 0.136, 0.012), 2, lo);

    // Classic chunky Roblox block hand (bound rigidly to hand_l/r)
    const handEnd = new THREE.Vector3().lerpVectors(wr, tip, 0.62);
    push(limbBlockBetween(wr, handEnd, 0.124, 0.014), 3, hd);
  };

  buildRobloxArm("l", shL, elL, wrL, tipL);
  buildRobloxArm("r", shR, elR, wrR, tipR);

  // --- 4. BLOCKY R15 LEGS & FLAT BOOTS (flush with torso outer edge +-0.168) ---
  const buildRobloxLeg = (side, hip, knee, ankle) => {
    const isL = side === "l";
    const th = isL ? "thigh_l" : "thigh_r";
    const cf = isL ? "calf_l" : "calf_r";
    const ft = isL ? "foot_l" : "foot_r";

    const thighTop = hip.clone().setY(pelvis.y - 0.02);
    push(limbBlockBetween(thighTop, knee, 0.152, 0.012), 4, th);

    const kneePlug = transformed(new THREE.SphereGeometry(0.072, 14, 12), { pos: [knee.x, knee.y, knee.z] });
    push(kneePlug, 4, cf);

    const calfEnd = ankle.clone().setY(0.13);
    push(limbBlockBetween(knee, calfEnd, 0.148, 0.012), 4, cf);

    // Blocky R15 foot / shoe block seated at exact y = 0.000
    const shoe = transformed(chamferedBlockGeo(0.156, 0.13, 0.245, 0.016, 0.01), {
      pos: [ankle.x, 0.065, 0.045],
    });
    push(shoe, 5, ft);
  };

  buildRobloxLeg("l", hipL, kneeL, ankleL);
  buildRobloxLeg("r", hipR, kneeR, ankleR);

  const geometries = parts.map((p) => p.geo);
  const merged = mergeGeometries(geometries, true);
  if (!merged) throw new Error("Failed to merge Roblox character geometry");
  merged.groups.forEach((grp, idx) => {
    grp.materialIndex = parts[idx].matIdx;
  });

  const materials = createRobloxMaterials(preset);
  const skinnedMesh = new THREE.SkinnedMesh(merged, materials);
  skinnedMesh.name = preset.name;
  skinnedMesh.bind(rig.skeleton, new THREE.Matrix4());
  return skinnedMesh;
}

async function generateOne(variant, outPath) {
  const preset = PRESETS[variant];
  if (!preset) {
    throw new Error(`Unknown Roblox preset ${JSON.stringify(variant)}. Available: ${Object.keys(PRESETS).join(", ")}`);
  }
  const specPath = path.join(HERE, "hero_skeleton.json");
  const rig = buildSkeletonFromSpec(specPath);
  const mesh = buildRobloxGeometry(rig, preset);

  const scene = new THREE.Scene();
  scene.name = preset.name;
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
    variant,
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

async function main() {
  const opts = parseArgs(process.argv.slice(2));
  if (opts.all) {
    const reports = [];
    for (const v of Object.keys(PRESETS)) {
      const outPath = path.join(RENDERANYTHING_ROOT, "assets", "models", "reverse_decision", `roblox_${v}.glb`);
      reports.push(await generateOne(v, outPath));
    }
    console.log(JSON.stringify(reports, null, 2));
  } else {
    const outPath =
      opts.out || path.join(RENDERANYTHING_ROOT, "assets", "models", "reverse_decision", `roblox_${opts.variant}.glb`);
    console.log(JSON.stringify(await generateOne(opts.variant, outPath)));
  }
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
