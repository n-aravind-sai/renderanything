/**
 * Procedural Three.js Replicator for Reference Character Styles:
 *   1. `casual_guy`      (Image 1: Official Reverse Decision protagonist via `buildRDCharacter(..., "casual")`)
 *   2. `martial_fighter` (Image 2 + 3: Flat-shaded low-poly fighter, spiky hair, open brown vest, 6-pack abs, red sash & wraps)
 *   3. `cape_hero`       (Image 3 + 4: Angular faceted superhero, broad shoulder mantle, S-emblem, belt, winged cape, pointed boots)
 *
 * Shares fixed outward-wound lofting and skinning utilities from `three_rd_builder.mjs`.
 *
 * Usage:
 *   node video_workflows/reverse_decision_raea/three_ref_replicator.mjs --all
 *   node video_workflows/reverse_decision_raea/three_ref_replicator.mjs --variant cape_hero --out path/to/out.glb
 */

import fs from "node:fs";
import path from "node:path";
import {
  THREE,
  buildSkeletonFromSpec,
  skinGeometry,
  loftRings,
  octagonRing,
  transformed,
  beveledBox,
  loftLimbSegment,
  hairWedge,
  finalizeMesh,
  getCleanRules,
  buildRDCharacter,
} from "./three_rd_builder.mjs";
import { createRequire } from "node:module";
import { pathToFileURL } from "node:url";

const HERE = path.dirname(new URL(import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, "$1"));
const RENDERANYTHING_ROOT = path.resolve(HERE, "..", "..");
const PIPELINE_ROOT = path.resolve(
  process.env.MOTION_LAB_PIPELINE_ROOT || path.join(RENDERANYTHING_ROOT, "..", "image_gen testing"),
);
const require = createRequire(pathToFileURL(path.join(PIPELINE_ROOT, "repos", "tools", "package.json")).href);
const { GLTFExporter } = await import(
  pathToFileURL(require.resolve("three/examples/jsm/exporters/GLTFExporter.js")).href
);

function parseArgs(argv) {
  const opts = { variant: "cape_hero", out: null, all: false };
  for (let i = 0; i < argv.length; i++) {
    if (argv[i] === "--variant" && i + 1 < argv.length) opts.variant = argv[++i].toLowerCase();
    else if (argv[i] === "--out" && i + 1 < argv.length) opts.out = path.resolve(argv[++i]);
    else if (argv[i] === "--all") opts.all = true;
    else throw new Error(`Unknown or incomplete option: ${argv[i]}`);
  }
  return opts;
}

/**
 * Chiseled Low-Poly Head from Image 3 (`cheek planes`, `brow shelf`, `nose wedge`, `jaw angle`, `ears`)
 */
function addPlanarLowPolyHead(parts, rig, mats, opts) {
  const head = rig.worldPos.get("head");
  const hy = head.y;
  const hz = head.z + 0.015;

  const headGeo = loftRings([
    octagonRing(hy - 0.048, 0, hz + 0.012, 0.046, 0.072, 0.055, 0.68),
    octagonRing(hy - 0.015, 0, hz + 0.01, 0.082, 0.098, 0.082, 0.72),
    octagonRing(hy + 0.038, 0, hz + 0.008, 0.098, 0.102, 0.096, 0.76),
    octagonRing(hy + 0.078, 0, hz + 0.014, 0.102, 0.108, 0.102, 0.78),
    octagonRing(hy + 0.128, 0, hz + 0.002, 0.105, 0.102, 0.11, 0.75),
    octagonRing(hy + 0.175, 0, hz - 0.006, 0.072, 0.074, 0.085, 0.72),
  ]);
  parts.push({ geo: skinGeometry(headGeo, rig, { rigidBone: "head" }, true), matIdx: mats.skin });

  for (const s of [-1, 1]) {
    const ear = transformed(beveledBox(0.022, 0.052, 0.038, 0.004), {
      pos: [s * 0.105, hy + 0.04, hz - 0.016],
      rot: [0, 0, -s * 0.14],
    });
    parts.push({ geo: skinGeometry(ear, rig, { rigidBone: "head" }, true), matIdx: mats.skin });
  }

  const nose = transformed(new THREE.CylinderGeometry(0.008, 0.022, 0.054, 4), {
    pos: [0.0, hy + 0.034, hz + 0.112],
    rot: [-0.22, Math.PI / 4, 0],
    scale: [0.82, 1.0, 0.85],
  });
  parts.push({ geo: skinGeometry(nose, rig, { rigidBone: "head" }, true), matIdx: mats.skin });

  for (const s of [-1, 1]) {
    const brow = transformed(new THREE.BoxGeometry(0.044, 0.013, 0.016), {
      pos: [s * 0.038, hy + 0.072, hz + 0.11],
      rot: [0, 0, opts.fierceBrows ? -s * 0.16 : 0],
    });
    parts.push({ geo: skinGeometry(brow, rig, { rigidBone: "head" }, true), matIdx: mats.hair });

    const eye = transformed(new THREE.BoxGeometry(0.022, opts.squareEyes ? 0.022 : 0.018, 0.012), {
      pos: [s * 0.038, hy + 0.048, hz + 0.104],
    });
    parts.push({ geo: skinGeometry(eye, rig, { rigidBone: "head" }, true), matIdx: mats.eye });
  }
}

function buildMartialFighter(rig) {
  const { worldPos } = rig;
  const rules = getCleanRules();
  const mats = [
    new THREE.MeshStandardMaterial({ name: "Skin", color: 0xefc09c, roughness: 0.58, metalness: 0.02 }),
    new THREE.MeshStandardMaterial({ name: "VestBrown", color: 0x4b3b38, roughness: 0.72, metalness: 0.06 }),
    new THREE.MeshStandardMaterial({ name: "TrousersGrey", color: 0x3b444b, roughness: 0.72, metalness: 0.04 }),
    new THREE.MeshStandardMaterial({ name: "SashCrimson", color: 0x993d3d, roughness: 0.6, metalness: 0.04 }),
    new THREE.MeshStandardMaterial({ name: "WrapWhite", color: 0xe2e8f0, roughness: 0.65, metalness: 0.02 }),
    new THREE.MeshStandardMaterial({ name: "DarkGlovesBoots", color: 0x222026, roughness: 0.58, metalness: 0.08 }),
    new THREE.MeshStandardMaterial({ name: "HairDark", color: 0x322826, roughness: 0.65, metalness: 0.04 }),
    new THREE.MeshStandardMaterial({ name: "EyeInk", color: 0x111827, roughness: 0.35, metalness: 0.02 }),
  ];

  const parts = [];
  const push = (geo, matIdx, rule) => parts.push({ geo: skinGeometry(geo, rig, rule, true), matIdx });

  const pelvis = worldPos.get("pelvis");
  const head = worldPos.get("head");
  const shL = worldPos.get("upperarm_l"), elL = worldPos.get("lowerarm_l"), wrL = worldPos.get("hand_l"), tipL = worldPos.get("middle_04_leaf_l");
  const shR = worldPos.get("upperarm_r"), elR = worldPos.get("lowerarm_r"), wrR = worldPos.get("hand_r"), tipR = worldPos.get("middle_04_leaf_r");
  const hipL = worldPos.get("thigh_l"), kneeL = worldPos.get("calf_l"), ankleL = worldPos.get("foot_l");
  const hipR = worldPos.get("thigh_r"), kneeR = worldPos.get("calf_r"), ankleR = worldPos.get("foot_r");

  addPlanarLowPolyHead(parts, rig, { skin: 0, hair: 6, eye: 7 }, { fierceBrows: true, squareEyes: true });
  const hx = 0, hy = head.y + 0.16, hz = head.z + 0.012;
  push(transformed(beveledBox(0.198, 0.064, 0.195, 0.008), { pos: [hx, hy, hz - 0.012] }), 6, { rigidBone: "head" });
  push(transformed(beveledBox(0.186, 0.175, 0.068, 0.006), { pos: [hx, head.y + 0.055, hz - 0.095] }), 6, { rigidBone: "head" });
  const spikes = [
    [[0.02, hy + 0.01, hz + 0.03], [0.125, hy - 0.02, hz + 0.125], 0.046, 0.022],
    [[-0.02, hy + 0.01, hz + 0.02], [0.055, hy - 0.03, hz + 0.13], 0.04, 0.02],
    [[0.0, hy + 0.02, hz - 0.02], [-0.04, hy + 0.11, hz - 0.04], 0.055, 0.04],
    [[0.03, hy + 0.02, hz - 0.01], [0.09, hy + 0.095, hz - 0.03], 0.045, 0.035],
    [[-0.04, hy + 0.02, hz + 0.01], [-0.11, hy + 0.075, hz + 0.03], 0.042, 0.03],
  ];
  for (const [b, t, wb, hb] of spikes) {
    push(hairWedge(new THREE.Vector3(...b), new THREE.Vector3(...t), wb, hb), 6, { rigidBone: "head" });
  }

  push(loftLimbSegment(new THREE.Vector3(0, 1.43, -0.025), new THREE.Vector3(0, 1.58, 0.0), 0.062, 0.064, 6), 0, rules.neck);
  const coreBody = loftRings([
    octagonRing(pelvis.y + 0.03, 0, -0.02, 0.14, 0.098, 0.095, 0.72),
    octagonRing(1.09, 0, -0.012, 0.148, 0.112, 0.1, 0.7),
    octagonRing(1.22, 0, -0.01, 0.16, 0.116, 0.105, 0.7),
    octagonRing(1.31, 0, -0.012, 0.182, 0.126, 0.11, 0.7),
    octagonRing(1.44, 0, -0.02, 0.165, 0.105, 0.102, 0.72),
  ]);
  push(coreBody, 0, rules.torso);

  for (const s of [-1, 1]) {
    const pec = transformed(beveledBox(0.076, 0.074, 0.024, 0.005), {
      pos: [s * 0.042, 1.325, 0.104],
      rot: [0.08, s * 0.14, 0],
    });
    push(pec, 0, rules.torso);
  }

  const vestBack = transformed(new THREE.BoxGeometry(0.32, 0.45, 0.125), { pos: [0.0, 1.24, -0.085] });
  push(vestBack, 1, rules.torso);
  for (const s of [-1, 1]) {
    const vestSide = transformed(new THREE.BoxGeometry(0.085, 0.45, 0.215), { pos: [s * 0.135, 1.24, -0.008] });
    push(vestSide, 1, rules.torso);
    const shoulderTab = transformed(new THREE.BoxGeometry(0.11, 0.055, 0.155), {
      pos: [s * 0.14, 1.44, -0.02],
      rot: [0, 0, -s * 0.12],
    });
    push(shoulderTab, 1, rules.torso);
  }

  const sashBelt = transformed(beveledBox(0.315, 0.068, 0.22, 0.008), { pos: [0.0, pelvis.y + 0.045, -0.015] });
  push(sashBelt, 3, { rigidBone: "pelvis" });
  const tailRule = {
    segments: [
      { bone: "pelvis", sigma: 0.08, bias: 0.75 },
      { bone: "thigh_r", to: "calf_r", sigma: 0.14, bias: 0.45 },
    ],
  };
  push(transformed(new THREE.BoxGeometry(0.052, 0.34, 0.024), { pos: [-0.075, 0.78, 0.105], rot: [0, 0, 0.05] }), 3, tailRule);
  push(transformed(new THREE.BoxGeometry(0.046, 0.28, 0.024), { pos: [-0.02, 0.81, 0.108], rot: [0, 0, -0.06] }), 3, tailRule);

  const buildArm = (side, sh, el, wr, tip) => {
    const rule = rules.arm(side);
    push(transformed(new THREE.OctahedronGeometry(0.068, 1), { pos: [sh.x, sh.y, sh.z] }), 0, rule);
    push(loftLimbSegment(sh, el, 0.062, 0.05, 7), 0, rule);
    const wrapStart = new THREE.Vector3().lerpVectors(el, wr, 0.3);
    push(loftLimbSegment(el, wrapStart, 0.052, 0.05, 7), 0, rule);
    push(loftLimbSegment(wrapStart, wr, 0.052, 0.044, 8), 4, rule);
    const fistMid = new THREE.Vector3().lerpVectors(wr, tip, 0.45);
    push(transformed(beveledBox(0.11, 0.065, 0.075, 0.006), { pos: [fistMid.x, fistMid.y, fistMid.z] }), 5, {
      rigidBone: side === "l" ? "hand_l" : "hand_r",
    });
  };
  buildArm("l", shL, elL, wrL, tipL);
  buildArm("r", shR, elR, wrR, tipR);

  push(transformed(new THREE.BoxGeometry(0.295, 0.14, 0.2), { pos: [0, pelvis.y - 0.015, -0.012] }), 2, { rigidBone: "pelvis" });
  const buildLeg = (side, hip, knee, ankle) => {
    const rule = rules.leg(side);
    const calfFlare = knee.clone().lerp(ankle, 0.25);
    const cuffTop = knee.clone().lerp(ankle, 0.42);
    const bootTop = knee.clone().lerp(ankle, 0.56);
    push(loftLimbSegment(hip.clone().setY(pelvis.y), knee, 0.092, 0.106, 7), 2, rule);
    push(loftLimbSegment(knee, calfFlare, 0.108, 0.115, 7), 2, rule);
    push(loftLimbSegment(calfFlare, cuffTop, 0.115, 0.068, 7), 2, rule);
    push(loftLimbSegment(cuffTop, bootTop, 0.068, 0.066, 8), 4, rule);
    push(loftLimbSegment(bootTop, ankle.clone().setY(0.1), 0.064, 0.058, 7), 5, rule);
    push(transformed(beveledBox(0.125, 0.105, 0.24, 0.008), { pos: [ankle.x, 0.052, 0.052] }), 5, rule);
  };
  buildLeg("l", hipL, kneeL, ankleL);
  buildLeg("r", hipR, kneeR, ankleR);

  return finalizeMesh(parts, mats, "RefMartialFighter", rig);
}

function buildCapeHero(rig) {
  const { worldPos } = rig;
  const rules = getCleanRules();
  const mats = [
    new THREE.MeshStandardMaterial({ name: "Skin", color: 0xe6a875, roughness: 0.52, metalness: 0.02 }),
    new THREE.MeshStandardMaterial({ name: "SuitSlateBlue", color: 0x5c708a, roughness: 0.48, metalness: 0.16 }),
    new THREE.MeshStandardMaterial({ name: "HeroCrimson", color: 0xd93829, roughness: 0.44, metalness: 0.1 }),
    new THREE.MeshStandardMaterial({ name: "HeroGold", color: 0xf6c927, roughness: 0.3, metalness: 0.55 }),
    new THREE.MeshStandardMaterial({ name: "GauntletBrown", color: 0x453532, roughness: 0.55, metalness: 0.1 }),
    new THREE.MeshStandardMaterial({ name: "HairDark", color: 0x3b2a22, roughness: 0.62, metalness: 0.04 }),
    new THREE.MeshStandardMaterial({ name: "MantleWhite", color: 0xf1f5f9, roughness: 0.5, metalness: 0.04 }),
    new THREE.MeshStandardMaterial({ name: "EyeWhite", color: 0xf8fafc, roughness: 0.25, metalness: 0.0 }),
  ];

  const parts = [];
  const push = (geo, matIdx, rule) => parts.push({ geo: skinGeometry(geo, rig, rule, true), matIdx });

  const pelvis = worldPos.get("pelvis");
  const head = worldPos.get("head");
  const shL = worldPos.get("upperarm_l"), elL = worldPos.get("lowerarm_l"), wrL = worldPos.get("hand_l"), tipL = worldPos.get("middle_04_leaf_l");
  const shR = worldPos.get("upperarm_r"), elR = worldPos.get("lowerarm_r"), wrR = worldPos.get("hand_r"), tipR = worldPos.get("middle_04_leaf_r");
  const hipL = worldPos.get("thigh_l"), kneeL = worldPos.get("calf_l"), ankleL = worldPos.get("foot_l");
  const hipR = worldPos.get("thigh_r"), kneeR = worldPos.get("calf_r"), ankleR = worldPos.get("foot_r");

  addPlanarLowPolyHead(parts, rig, { skin: 0, hair: 5, eye: 7 }, { fierceBrows: true, squareEyes: true });
  const hy = head.y + 0.16, hz = head.z + 0.012;
  push(transformed(beveledBox(0.188, 0.06, 0.19, 0.006), { pos: [0, hy, hz - 0.012] }), 5, { rigidBone: "head" });
  push(hairWedge(new THREE.Vector3(-0.08, hy + 0.01, hz - 0.02), new THREE.Vector3(-0.145, hy + 0.075, hz - 0.05), 0.036, 0.036), 5, { rigidBone: "head" });
  push(hairWedge(new THREE.Vector3(0.06, hy + 0.01, hz - 0.01), new THREE.Vector3(0.135, hy + 0.095, hz - 0.03), 0.042, 0.04), 5, { rigidBone: "head" });
  push(hairWedge(new THREE.Vector3(0.0, hy + 0.02, hz + 0.03), new THREE.Vector3(0.02, hy + 0.055, hz + 0.11), 0.042, 0.022), 5, { rigidBone: "head" });

  push(loftLimbSegment(new THREE.Vector3(0, 1.44, -0.025), new THREE.Vector3(0, 1.58, 0.0), 0.068, 0.064, 6), 0, rules.neck);

  const heroTorso = loftRings([
    octagonRing(pelvis.y + 0.03, 0, -0.02, 0.135, 0.09, 0.09, 0.68),
    octagonRing(1.09, 0, -0.015, 0.15, 0.105, 0.1, 0.68),
    octagonRing(1.27, 0, -0.01, 0.215, 0.14, 0.125, 0.68),
    octagonRing(1.425, 0, -0.015, 0.235, 0.135, 0.125, 0.65),
    octagonRing(1.485, 0, -0.02, 0.255, 0.11, 0.115, 0.65),
  ]);
  push(heroTorso, 1, rules.torso);

  push(transformed(new THREE.BoxGeometry(0.49, 0.036, 0.205), { pos: [0.0, 1.472, -0.018] }), 6, { rigidBone: "spine_03" });
  push(transformed(new THREE.BoxGeometry(0.46, 0.042, 0.215), { pos: [0.0, 1.44, -0.01] }), 2, { rigidBone: "spine_03" });

  push(
    transformed(new THREE.CylinderGeometry(0.092, 0.092, 0.026, 3), {
      pos: [0.0, 1.29, 0.135],
      rot: [Math.PI / 2, Math.PI, 0],
      scale: [1.32, 1.0, 0.92],
    }),
    2,
    { rigidBone: "spine_03" },
  );
  push(
    transformed(new THREE.CylinderGeometry(0.062, 0.062, 0.032, 3), {
      pos: [0.0, 1.295, 0.138],
      rot: [Math.PI / 2, Math.PI, 0],
      scale: [1.28, 1.0, 0.88],
    }),
    3,
    { rigidBone: "spine_03" },
  );

  push(transformed(beveledBox(0.305, 0.065, 0.21, 0.008), { pos: [0.0, pelvis.y + 0.055, -0.015] }), 3, { rigidBone: "pelvis" });
  push(transformed(new THREE.BoxGeometry(0.085, 0.072, 0.032), { pos: [0.0, pelvis.y + 0.055, 0.095] }), 3, { rigidBone: "pelvis" });
  push(
    loftRings([
      octagonRing(pelvis.y - 0.055, 0, -0.018, 0.145, 0.105, 0.105, 0.72),
      octagonRing(pelvis.y + 0.035, 0, -0.018, 0.15, 0.102, 0.1, 0.72),
    ]),
    2,
    { rigidBone: "pelvis" },
  );

  const capeGeo = loftRings(
    [
      [[-0.3, 0.25, -0.42], [-0.14, 0.33, -0.44], [0.0, 0.27, -0.45], [0.14, 0.33, -0.44], [0.3, 0.25, -0.42], [0.28, 0.24, -0.46], [0.0, 0.26, -0.49], [-0.28, 0.24, -0.46]],
      [[-0.27, 0.68, -0.3], [-0.12, 0.7, -0.32], [0.0, 0.69, -0.33], [0.12, 0.7, -0.32], [0.27, 0.68, -0.3], [0.25, 0.67, -0.34], [0.0, 0.68, -0.37], [-0.25, 0.67, -0.34]],
      [[-0.24, 1.12, -0.19], [-0.1, 1.13, -0.21], [0.0, 1.13, -0.22], [0.1, 1.13, -0.21], [0.24, 1.12, -0.19], [0.22, 1.11, -0.23], [0.0, 1.12, -0.25], [-0.22, 1.11, -0.23]],
      [[-0.22, 1.46, -0.09], [-0.09, 1.47, -0.1], [0.0, 1.47, -0.11], [0.09, 1.47, -0.1], [0.22, 1.46, -0.09], [0.2, 1.46, -0.13], [0.0, 1.46, -0.14], [-0.2, 1.46, -0.13]],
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
  });

  const buildArm = (side, sh, el, wr, tip) => {
    const rule = rules.arm(side);
    const midArm = new THREE.Vector3().lerpVectors(sh, el, 0.5);
    push(loftLimbSegment(sh, midArm, 0.068, 0.074, 6), 1, rule);
    push(loftLimbSegment(midArm, el, 0.074, 0.056, 6), 1, rule);
    push(loftLimbSegment(el, wr, 0.062, 0.044, 6), 4, rule);
    const fistMid = new THREE.Vector3().lerpVectors(wr, tip, 0.45);
    push(transformed(beveledBox(0.115, 0.068, 0.08, 0.008), { pos: [fistMid.x, fistMid.y, fistMid.z] }), 4, {
      rigidBone: side === "l" ? "hand_l" : "hand_r",
    });
  };
  buildArm("l", shL, elL, wrL, tipL);
  buildArm("r", shR, elR, wrR, tipR);

  const buildLeg = (side, hip, knee, ankle) => {
    const rule = rules.leg(side);
    const midThigh = hip.clone().lerp(knee, 0.5);
    push(loftLimbSegment(hip.clone().setY(pelvis.y), midThigh, 0.09, 0.095, 6), 1, rule);
    push(loftLimbSegment(midThigh, knee, 0.095, 0.068, 6), 1, rule);
    const bootMid = knee.clone().lerp(ankle, 0.45);
    push(loftLimbSegment(knee.clone().setY(knee.y + 0.06), bootMid, 0.085, 0.064, 5), 2, rule);
    push(loftLimbSegment(bootMid, ankle.clone().setY(0.09), 0.064, 0.046, 6), 2, rule);
    const bootFoot = loftRings([
      [[ankle.x - 0.042, 0.0, ankle.z - 0.02], [ankle.x, 0.0, ankle.z + 0.18], [ankle.x + 0.042, 0.0, ankle.z - 0.02], [ankle.x, 0.0, ankle.z - 0.055]],
      [[ankle.x - 0.05, 0.055, ankle.z - 0.015], [ankle.x, 0.028, ankle.z + 0.195], [ankle.x + 0.05, 0.055, ankle.z - 0.015], [ankle.x, 0.062, ankle.z - 0.05]],
      [[ankle.x - 0.042, 0.098, ankle.z], [ankle.x, 0.09, ankle.z + 0.055], [ankle.x + 0.042, 0.098, ankle.z], [ankle.x, 0.098, ankle.z - 0.04]],
    ]);
    push(bootFoot, 2, rule);
  };
  buildLeg("l", hipL, kneeL, ankleL);
  buildLeg("r", hipR, kneeR, ankleR);

  return finalizeMesh(parts, mats, "RefCapeHero", rig);
}

const BUILDERS = {
  casual_guy: (rig) => buildRDCharacter(rig, "casual"),
  martial_fighter: buildMartialFighter,
  cape_hero: buildCapeHero,
};

async function generateOne(variant, outPath) {
  const fn = BUILDERS[variant];
  if (!fn) {
    throw new Error(`Unknown reference variant ${JSON.stringify(variant)}. Available: ${Object.keys(BUILDERS).join(", ")}`);
  }
  const rig = buildSkeletonFromSpec(path.join(HERE, "hero_skeleton.json"));
  const mesh = fn(rig);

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
    for (const v of Object.keys(BUILDERS)) {
      const outPath = path.join(RENDERANYTHING_ROOT, "assets", "models", "reverse_decision", `ref_${v}.glb`);
      reports.push(await generateOne(v, outPath));
    }
    console.log(JSON.stringify(reports, null, 2));
  } else {
    const outPath =
      opts.out || path.join(RENDERANYTHING_ROOT, "assets", "models", "reverse_decision", `ref_${opts.variant}.glb`);
    console.log(JSON.stringify(await generateOne(opts.variant, outPath)));
  }
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
