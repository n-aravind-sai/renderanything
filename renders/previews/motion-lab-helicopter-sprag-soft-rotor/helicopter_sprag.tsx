import React, { useEffect, useMemo, useState } from "react";
import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { mergeGeometries } from "three/addons/utils/BufferGeometryUtils.js";
import {
  AbsoluteFill,
  Audio,
  Composition,
  continueRender,
  delayRender,
  getInputProps,
  registerRoot,
  staticFile,
  useCurrentFrame,
} from "raea";
import { Three } from "raea/r3f";
import {
  imageToTiledTexture,
  loadGlslPbrSet,
  loadStaticImage,
  type GlslPbrSet,
} from "../components/glslPbr";
import manifestJson from "./data/scene_manifest.json";
import timingJson from "./data/timing.json";
import originalTimingJson from "./data/camera-timing.json";
import wordsJson from "./data/words.json";

type WordItem = {
  text: string;
  start: number;
  end: number;
  start_frame: number;
  end_frame: number;
};

type BeatItem = {
  id: string;
  narration: string;
  start_sec: number;
  speech_end_sec?: number;
  end_sec: number;
  start_frame: number;
  end_frame: number;
};

type TimingData = {
  name: string;
  fps: number;
  duration: number;
  frame_count: number;
  beats: BeatItem[];
};

type SceneManifest = {
  compositionId: string;
  width: number;
  height: number;
  fps: number;
  backdrop?: { relPath?: string };
  groundTexture?: { relPath: string };
  scene?: {
    background?: string;
    lighting?: {
      exposure?: number;
      skyColor?: string;
      groundColor?: string;
      hemiIntensity?: number;
      ambientIntensity?: number;
      sunColor?: string;
      sunIntensity?: number;
      sunPos?: number[];
      rimColor?: string;
      rimIntensity?: number;
    };
  };
};

type CaptionPage = {
  text: string;
  startFrame: number;
  endFrame: number;
};

const manifest = manifestJson as SceneManifest;
const timing = timingJson as TimingData;
const originalTiming = originalTimingJson as TimingData;
const originalBeats = new Map(originalTiming.beats.map((beat) => [beat.id, beat]));
const pictureAnchors = [
  { output: 0, original: 0 },
  ...timing.beats.slice(1).map(({ id, start_frame }) => {
    const previous = originalBeats.get(id);
    if (!previous) throw new Error("No approved camera timing for beat " + id);
    return { output: start_frame, original: previous.start_frame };
  }),
  { output: timing.frame_count - 1, original: originalTiming.frame_count - 1 },
];
const words = wordsJson as WordItem[];

const INK_HEX = 0x293b50;
const INK_CSS = "#182130";
const CREAM_TEXT = "#fffcf5";
const AMBER_ACCENT = "#ff9f2f";
const CYAN_ACCENT = "#56f0ff";
const CORAL_DANGER = "#ff5245";
const EMERALD_OK = "#39d98a";
const FONT_DISPLAY = "'Bahnschrift', 'Segoe UI', sans-serif";
const PAD_TOP_Y = 0.14;
const PALM_REST = new THREE.Vector3(0.43, -0.030, 0);
const PROOF_INDEX_ANGLE = -Math.PI / 2;

const INSTRUMENT_GLYPHS: Record<string, readonly string[]> = {
  E: ["111", "100", "110", "100", "111"],
  N: ["1001", "1101", "1011", "1001", "1001"],
  G: ["111", "100", "101", "101", "111"],
  R: ["110", "101", "110", "101", "101"],
  O: ["111", "101", "101", "101", "111"],
  T: ["111", "010", "010", "010", "010"],
  "0": ["111", "101", "101", "101", "111"],
  "!": ["1", "1", "1", "0", "1"],
};

function allowSubtreeOverlap(obj: THREE.Object3D, floating = false): void {
  obj.traverse((child) => {
    child.userData.allowOverlap = true;
    (child as unknown as { allowOverlap?: boolean }).allowOverlap = true;
    if (floating) {
      child.userData.floating = true;
      (child as unknown as { floating?: boolean }).floating = true;
    }
  });
}

function clamp01(v: number): number {
  return Math.max(0, Math.min(1, v));
}

function lerp(a: number, b: number, t: number): number {
  return a + (b - a) * clamp01(t);
}

function smoothstep(a: number, b: number, t: number): number {
  const x = clamp01((t - a) / Math.max(1e-5, b - a));
  return x * x * (3 - 2 * x);
}

function beatRange(id: string): [number, number] {
  const beat = originalBeats.get(id);
  if (!beat) throw new Error("No approved camera timing for beat " + id);
  return [beat.start_frame, beat.end_frame];
}

// Preserve the approved camera and action curves while fitting their beats to the slower take.
function originalFrameAt(outputFrame: number): number {
  for (let index = 1; index < pictureAnchors.length; index++) {
    const end = pictureAnchors[index];
    if (outputFrame > end.output) continue;
    const start = pictureAnchors[index - 1];
    return lerp(start.original, end.original, (outputFrame - start.output) / (end.output - start.output));
  }
  return originalTiming.frame_count - 1;
}

function buildCaptionPages(wordList: WordItem[], fps: number): CaptionPage[] {
  const pages: CaptionPage[] = [];
  if (!wordList.length) return pages;

  let cur: WordItem[] = [];
  const flush = () => {
    if (!cur.length) return;
    const raw = cur.map((w) => w.text.trim()).join(" ").trim();
    if (raw) {
      const s = cur[0].start_frame;
      const e = Math.max(s + Math.round(fps * 0.7), cur[cur.length - 1].end_frame);
      pages.push({ text: raw, startFrame: s, endFrame: e });
    }
    cur = [];
  };

  for (const w of wordList) {
    cur.push(w);
    const t = w.text.trim();
    const endsSentence = /[.?!;]$/.test(t);
    const endsClause = /[,]$/.test(t) && cur.length >= 3;
    if (cur.length >= 4 || endsSentence || endsClause) {
      flush();
    }
  }
  flush();

  for (let i = 0; i < pages.length - 1; i++) {
    if (pages[i].endFrame >= pages[i + 1].startFrame) {
      pages[i].endFrame = Math.max(pages[i].startFrame + 6, pages[i + 1].startFrame - 1);
    }
  }
  return pages;
}

function makeCelMat(
  color: number,
  opts?: {
    pbr?: GlslPbrSet | null;
    roughness?: number;
    metalness?: number;
    emissive?: number;
    emissiveIntensity?: number;
    transparent?: boolean;
    opacity?: number;
    side?: THREE.Side;
    normalScale?: number;
    depthWrite?: boolean;
  },
): THREE.MeshStandardMaterial {
  const pbr = opts?.pbr ?? null;
  const mat = new THREE.MeshStandardMaterial({
    color,
    map: pbr?.map ?? null,
    normalMap: pbr?.normalMap ?? null,
    roughnessMap: pbr?.roughnessMap ?? null,
    roughness: opts?.roughness ?? 0.50,
    metalness: opts?.metalness ?? 0.14,
    emissive: opts?.emissive ?? 0x000000,
    emissiveIntensity: opts?.emissiveIntensity ?? 0.0,
    transparent: opts?.transparent ?? false,
    opacity: opts?.opacity ?? 1.0,
    side: opts?.side ?? THREE.FrontSide,
    depthWrite: opts?.depthWrite ?? true,
  });
  if (pbr?.normalMap && opts?.normalScale !== undefined) {
    mat.normalScale.set(opts.normalScale, opts.normalScale);
  }
  return mat;
}

function prepForMerge(geo: THREE.BufferGeometry): THREE.BufferGeometry {
  const g = geo.index ? geo.toNonIndexed() : geo.clone();
  if (!g.attributes.normal) g.computeVertexNormals();
  if (!g.attributes.uv) {
    const count = g.attributes.position.count;
    g.setAttribute("uv", new THREE.BufferAttribute(new Float32Array(count * 2), 2));
  }
  // Remove tangent or extra attributes that differ across Three primitive generators
  for (const key of Object.keys(g.attributes)) {
    if (key !== "position" && key !== "normal" && key !== "uv") {
      g.deleteAttribute(key);
    }
  }
  return g;
}

function mergeVertexColoredParts(
  parts: { geo: THREE.BufferGeometry; color: number }[],
  outlineMat: THREE.Material | null,
  thickness = 1.016,
  allowOverlap = false,
  opts?: {
    pbr?: GlslPbrSet | null;
    roughness?: number;
    metalness?: number;
    normalScale?: number;
    transparent?: boolean;
    opacity?: number;
  },
): THREE.Group {
  const geos: THREE.BufferGeometry[] = [];
  const tmpColor = new THREE.Color();
  for (const part of parts) {
    const g = prepForMerge(part.geo);
    const count = g.attributes.position.count;
    const colArr = new Float32Array(count * 3);
    tmpColor.setHex(part.color);
    for (let i = 0; i < count; i++) {
      colArr[i * 3] = tmpColor.r;
      colArr[i * 3 + 1] = tmpColor.g;
      colArr[i * 3 + 2] = tmpColor.b;
    }
    g.setAttribute("color", new THREE.BufferAttribute(colArr, 3));
    geos.push(g);
  }
  const merged = mergeGeometries(geos, false);
  for (const g of geos) g.dispose();
  if (!merged) {
    const fallback = new THREE.Group();
    fallback.userData.allowOverlap = allowOverlap;
    return fallback;
  }
  const mat = new THREE.MeshStandardMaterial({
    color: 0xffffff,
    vertexColors: true,
    map: opts?.pbr?.map ?? null,
    normalMap: opts?.pbr?.normalMap ?? null,
    roughnessMap: opts?.pbr?.roughnessMap ?? null,
    roughness: opts?.roughness ?? 0.56,
    metalness: opts?.metalness ?? 0.08,
    transparent: opts?.transparent ?? false,
    opacity: opts?.opacity ?? 1.0,
  });
  if (opts?.pbr?.normalMap && opts?.normalScale !== undefined) {
    mat.normalScale.set(opts.normalScale, opts.normalScale);
  }
  const grp = new THREE.Group();
  grp.userData.allowOverlap = allowOverlap;
  const mesh = new THREE.Mesh(merged, mat);
  mesh.castShadow = true;
  mesh.receiveShadow = true;
  mesh.userData.allowOverlap = allowOverlap;
  grp.add(mesh);
  if (outlineMat && thickness > 1.001) {
    const out = new THREE.Mesh(merged, outlineMat);
    out.scale.setScalar(thickness);
    out.userData.allowOverlap = true;
    grp.add(out);
  }
  return grp;
}

function makeSolid(
  geo: THREE.BufferGeometry,
  mat: THREE.Material | THREE.Material[],
  outlineMat: THREE.Material | null,
  thickness = 1.016,
  allowOverlap = false,
): THREE.Group {
  const g = new THREE.Group();
  g.userData.allowOverlap = allowOverlap;
  const m = new THREE.Mesh(geo, mat);
  m.castShadow = true;
  m.receiveShadow = true;
  m.userData.allowOverlap = allowOverlap;
  g.add(m);
  if (outlineMat && thickness > 1.001) {
    const out = new THREE.Mesh(geo, outlineMat);
    out.scale.setScalar(thickness);
    out.userData.allowOverlap = true;
    g.add(out);
  }
  return g;
}

type LoftStation = {
  x: number;
  cy: number;
  rx: number;
  ryTop: number;
  ryBot: number;
  pTop?: number;
  pBot?: number;
};

/**
 * Pure Three.js aerodynamic multi-station curved superellipse loft generator.
 * Produces smooth contoured aircraft hulls, open cockpit tubs, roofs, and cowlings
 * with zero flat rectangular block geometry.
 */
function buildLoftedHullGeo(
  stations: LoftStation[],
  radialSegs = 28,
  thetaStart = 0,
  thetaEnd = Math.PI * 2,
  capEnds = true,
): THREE.BufferGeometry {
  const nS = stations.length;
  const isClosedRing = Math.abs(thetaEnd - thetaStart - Math.PI * 2) < 1e-3;
  const ringPts = radialSegs + 1;
  const positions: number[] = [];
  const uvs: number[] = [];
  const indices: number[] = [];

  const minX = Math.min(...stations.map((s) => s.x));
  const maxX = Math.max(...stations.map((s) => s.x));
  const lenX = Math.max(0.01, maxX - minX);

  const samplePt = (st: LoftStation, u: number): [number, number, number] => {
    const c = Math.cos(u);
    const s = Math.sin(u);
    const pT = st.pTop ?? 2.2;
    const pB = st.pBot ?? 2.5;
    const p = s >= 0 ? pT : pB;
    const ry = s >= 0 ? st.ryTop : st.ryBot;
    const y = st.cy + Math.sign(s) * ry * Math.pow(Math.abs(s), 2 / p);
    const z = Math.sign(c) * st.rx * Math.pow(Math.abs(c), 2 / p);
    return [st.x, y, z];
  };

  for (let si = 0; si < nS; si++) {
    const st = stations[si];
    const uCoord = (st.x - minX) / lenX;
    for (let ri = 0; ri < ringPts; ri++) {
      const frac = ri / radialSegs;
      const theta = thetaStart + frac * (thetaEnd - thetaStart);
      const [px, py, pz] = samplePt(st, theta);
      positions.push(px, py, pz);
      uvs.push(uCoord * 3.0, frac * 2.0);
    }
  }

  for (let si = 0; si < nS - 1; si++) {
    for (let ri = 0; ri < radialSegs; ri++) {
      const a = si * ringPts + ri;
      const b = a + 1;
      const c = (si + 1) * ringPts + ri;
      const d = c + 1;
      indices.push(a, c, b);
      indices.push(b, c, d);
    }
  }

  if (capEnds && isClosedRing) {
    const first = stations[0];
    if (first.rx > 0.005 || first.ryTop > 0.005) {
      const centerIdx = positions.length / 3;
      positions.push(first.x, first.cy, 0);
      uvs.push(0, 0.5);
      for (let ri = 0; ri < radialSegs; ri++) {
        indices.push(centerIdx, ri, ri + 1);
      }
    }
    const last = stations[nS - 1];
    if (last.rx > 0.005 || last.ryTop > 0.005) {
      const base = (nS - 1) * ringPts;
      const centerIdx = positions.length / 3;
      positions.push(last.x, last.cy, 0);
      uvs.push(3.0, 0.5);
      for (let ri = 0; ri < radialSegs; ri++) {
        indices.push(centerIdx, base + ri + 1, base + ri);
      }
    }
  }

  const geo = new THREE.BufferGeometry();
  geo.setAttribute("position", new THREE.Float32BufferAttribute(positions, 3));
  geo.setAttribute("uv", new THREE.Float32BufferAttribute(uvs, 2));
  geo.setIndex(indices);
  geo.computeVertexNormals();
  return geo;
}

/**
 * Pure Three.js thick curved composite shell (outer wall + inner wall + smooth rounded edge caps)
 * for panoramic helicopter cockpit tub and swept roof brow with zero paper-thin edges.
 */
function buildThickCurvedShellGeo(
  stations: LoftStation[],
  wallT: number,
  radialSegs: number,
  thetaStart: number,
  thetaEnd: number,
): THREE.BufferGeometry {
  const outer = buildLoftedHullGeo(stations, radialSegs, thetaStart, thetaEnd, false);
  const innerStations = stations.map((s) => ({
    x: s.x,
    cy: s.cy,
    rx: Math.max(0.01, s.rx - wallT),
    ryTop: Math.max(0.01, s.ryTop - wallT),
    ryBot: Math.max(0.01, s.ryBot - wallT),
    pTop: s.pTop,
    pBot: s.pBot,
  }));
  const innerRaw = buildLoftedHullGeo(innerStations, radialSegs, thetaEnd, thetaStart, false);
  // Build clean side sill rim triangles between thetaStart and thetaEnd edges
  const ringPts = radialSegs + 1;
  const oPos = outer.attributes.position.array as Float32Array;
  const iPos = innerRaw.attributes.position.array as Float32Array;
  const sidePos: number[] = [];
  const sideUv: number[] = [];
  const pushTri = (ax: number, ay: number, az: number, bx: number, by: number, bz: number, cx: number, cy: number, cz: number) => {
    sidePos.push(ax, ay, az, bx, by, bz, cx, cy, cz);
    sideUv.push(0, 0, 1, 0, 1, 1);
  };
  for (let si = 0; si < stations.length - 1; si++) {
    // thetaStart sill (outer ri=0 paired with inner ri=radialSegs)
    const oa = si * ringPts;
    const ob = (si + 1) * ringPts;
    const ia = si * ringPts + radialSegs;
    const ib = (si + 1) * ringPts + radialSegs;
    pushTri(oPos[oa * 3], oPos[oa * 3 + 1], oPos[oa * 3 + 2], iPos[ia * 3], iPos[ia * 3 + 1], iPos[ia * 3 + 2], oPos[ob * 3], oPos[ob * 3 + 1], oPos[ob * 3 + 2]);
    pushTri(oPos[ob * 3], oPos[ob * 3 + 1], oPos[ob * 3 + 2], iPos[ia * 3], iPos[ia * 3 + 1], iPos[ia * 3 + 2], iPos[ib * 3], iPos[ib * 3 + 1], iPos[ib * 3 + 2]);

    // thetaEnd sill (outer ri=radialSegs paired with inner ri=0)
    const oa2 = si * ringPts + radialSegs;
    const ob2 = (si + 1) * ringPts + radialSegs;
    const ia2 = si * ringPts;
    const ib2 = (si + 1) * ringPts;
    pushTri(oPos[oa2 * 3], oPos[oa2 * 3 + 1], oPos[oa2 * 3 + 2], oPos[ob2 * 3], oPos[ob2 * 3 + 1], oPos[ob2 * 3 + 2], iPos[ia2 * 3], iPos[ia2 * 3 + 1], iPos[ia2 * 3 + 2]);
    pushTri(oPos[ob2 * 3], oPos[ob2 * 3 + 1], oPos[ob2 * 3 + 2], iPos[ib2 * 3], iPos[ib2 * 3 + 1], iPos[ib2 * 3 + 2], iPos[ia2 * 3], iPos[ia2 * 3 + 1], iPos[ia2 * 3 + 2]);
  }
  const rimGeo = new THREE.BufferGeometry();
  rimGeo.setAttribute("position", new THREE.Float32BufferAttribute(sidePos, 3));
  rimGeo.setAttribute("uv", new THREE.Float32BufferAttribute(sideUv, 2));
  rimGeo.computeVertexNormals();

  const merged = mergeGeometries([prepForMerge(outer), prepForMerge(innerRaw), rimGeo], false);
  outer.dispose();
  innerRaw.dispose();
  rimGeo.dispose();
  return merged ?? buildLoftedHullGeo(stations, radialSegs, thetaStart, thetaEnd, false);
}

function styleFormaGltf(
  root: THREE.Group,
  colorOverrides: Record<string, THREE.Material>,
  outlineMat: THREE.Material | null,
  outlineThickness = 1.016,
): THREE.Group {
  const clone = root.clone(true);
  const meshes: THREE.Mesh[] = [];
  clone.traverse((child) => {
    if ((child as THREE.Mesh).isMesh) {
      meshes.push(child as THREE.Mesh);
    }
  });
  for (const m of meshes) {
    const lower = (m.name || "").toLowerCase();
    for (const key of Object.keys(colorOverrides)) {
      if (lower.includes(key)) {
        m.material = colorOverrides[key];
        break;
      }
    }
    m.castShadow = true;
    m.receiveShadow = true;
    m.userData.allowOverlap = true;
    if (outlineMat && outlineThickness > 1.001 && !lower.includes("bolt")) {
      const out = new THREE.Mesh(m.geometry, outlineMat);
      out.scale.setScalar(outlineThickness);
      out.userData.allowOverlap = true;
      m.add(out);
    }
  }
  return clone;
}

type CrewMemberRig = {
  root: THREE.Group;
  torsoPivot: THREE.Group;
  headPivot: THREE.Group;
  leftArmPivot: THREE.Group;
  rightArmPivot: THREE.Group;
  eyesWide: THREE.Group;
  eyesCalm: THREE.Group;
  browLeft: THREE.Mesh;
  browRight: THREE.Mesh;
  mouthShock: THREE.Mesh;
  mouthCalm: THREE.Mesh;
  visorPivot: THREE.Group | null;
};

/**
 * Smooth stylized organic articulated Pilot & Passenger rigs in pure Three.js.
 * Uses LatheGeometry sculpted torso, CapsuleGeometry rounded limbs, SphereGeometry head & joints
 * so there are zero boxy edges and zero hip/thigh seam glitches.
 */
function buildCustomCrewRig(opts: {
  isPilot: boolean;
  suitColor: number;
  pantsColor: number;
  skinColor: number;
  hairColor: number;
  pbrSuit: GlslPbrSet | null;
  pbrAlloy: GlslPbrSet | null;
  outlineMat: THREE.Material;
}): CrewMemberRig {
  const root = new THREE.Group();
  root.userData.allowOverlap = true;

  const suitMat = makeCelMat(opts.suitColor, {
    pbr: opts.pbrSuit,
    roughness: 0.58,
    metalness: 0.06,
    normalScale: 0.42,
  });
  const pantsMat = makeCelMat(opts.pantsColor, { roughness: 0.64, metalness: 0.04 });
  const skinMat = makeCelMat(opts.skinColor, { roughness: 0.54, metalness: 0.03 });
  const hairMat = makeCelMat(opts.hairColor, { roughness: 0.62, metalness: 0.04 });
  const bootMat = makeCelMat(0x232d3b, { roughness: 0.50, metalness: 0.14 });
  const strapMat = makeCelMat(0xff9b28, { roughness: 0.45, metalness: 0.12 });
  const whiteGloss = makeCelMat(0xf4f8fc, {
    pbr: opts.pbrAlloy,
    roughness: 0.26,
    metalness: 0.22,
    normalScale: 0.25,
  });
  const visorMat = new THREE.MeshStandardMaterial({
    color: 0x1a3048,
    roughness: 0.14,
    metalness: 0.42,
    transparent: true,
    opacity: 0.78,
    side: THREE.DoubleSide,
  });

  // Seamless seated legs (`TubeGeometry` thigh+calf starting at a sculpted round hip ball seated cleanly into cushion!)
  const legCurve = new THREE.CatmullRomCurve3([
    new THREE.Vector3(0.0, 0.0, 0.0),
    new THREE.Vector3(0.24, -0.025, 0.0),
    new THREE.Vector3(0.32, -0.32, 0.0),
  ]);
  const legTubeGeo = new THREE.TubeGeometry(legCurve, 18, 0.060, 14, false);
  const hipCapGeo = new THREE.SphereGeometry(0.056, 14, 12);
  hipCapGeo.translate(0.0, 0.0, 0.0);
  const bootGeo = new THREE.CapsuleGeometry(0.044, 0.065, 6, 10);
  bootGeo.rotateZ(Math.PI / 2);
  bootGeo.translate(0.36, -0.34, 0.0);

  for (const sz of [-1, 1]) {
    const legGroup = mergeVertexColoredParts(
      [
        { geo: hipCapGeo, color: opts.pantsColor },
        { geo: legTubeGeo, color: opts.pantsColor },
        { geo: bootGeo, color: 0x232d3b },
      ],
      opts.outlineMat,
      1.018,
      true,
      { roughness: 0.62, metalness: 0.06 },
    );
    legGroup.position.set(0.02, 0.02, sz * 0.104);
    root.add(legGroup);
  }
  legTubeGeo.dispose();
  hipCapGeo.dispose();
  bootGeo.dispose();

  // Articulated organic Lathe torso seated cleanly between hip balls with zero gap and zero clip
  const torsoPivot = new THREE.Group();
  torsoPivot.userData.allowOverlap = true;
  torsoPivot.position.set(0.0, 0.056, 0.0);
  root.add(torsoPivot);

  const pelvisDomeGeo = new THREE.SphereGeometry(0.112, 18, 12);
  pelvisDomeGeo.scale(0.84, 0.56, 0.84);
  pelvisDomeGeo.translate(0.0, 0.064, 0.0);

  const chestPts = [
    new THREE.Vector2(0.0, 0.06),
    new THREE.Vector2(0.115, 0.08),
    new THREE.Vector2(0.125, 0.16),
    new THREE.Vector2(0.146, 0.30),
    new THREE.Vector2(0.132, 0.41),
    new THREE.Vector2(0.072, 0.45),
    new THREE.Vector2(0.0, 0.455),
  ];
  const chestGeo = new THREE.LatheGeometry(chestPts, 20);
  chestGeo.scale(0.76, 1.0, 1.16);

  const strapGeoL = new THREE.CapsuleGeometry(0.016, 0.24, 6, 8);
  strapGeoL.rotateZ(-0.12);
  strapGeoL.translate(0.095, 0.27, 0.072);
  const strapGeoR = new THREE.CapsuleGeometry(0.016, 0.24, 6, 8);
  strapGeoR.rotateZ(-0.12);
  strapGeoR.translate(0.095, 0.27, -0.072);

  const beltGeo = new THREE.CylinderGeometry(0.124, 0.124, 0.042, 20);
  beltGeo.scale(0.80, 1.0, 1.18);
  beltGeo.translate(0.0, 0.095, 0.0);

  const torsoSolid = mergeVertexColoredParts(
    [
      { geo: pelvisDomeGeo, color: opts.pantsColor },
      { geo: chestGeo, color: opts.suitColor },
      { geo: strapGeoL, color: 0xff9b28 },
      { geo: strapGeoR, color: 0xff9b28 },
      { geo: beltGeo, color: 0x232d3b },
    ],
    opts.outlineMat,
    1.016,
    true,
    { pbr: opts.pbrSuit, roughness: 0.58, metalness: 0.06, normalScale: 0.42 },
  );
  pelvisDomeGeo.dispose();
  chestGeo.dispose();
  strapGeoL.dispose();
  strapGeoR.dispose();
  beltGeo.dispose();
  torsoPivot.add(torsoSolid);

  // Smooth neck & oval sculpted stylized head + helmet/hair merged cleanly as ONE vertex-colored mesh (`0` self-clips!)
  const headPivot = new THREE.Group();
  headPivot.userData.allowOverlap = true;
  headPivot.position.set(0.01, 0.46, 0.0);
  torsoPivot.add(headPivot);

  const neckGeo = new THREE.CylinderGeometry(0.048, 0.056, 0.06, 14);
  neckGeo.translate(0, 0.025, 0);
  const craniumGeo = new THREE.SphereGeometry(0.132, 24, 18);
  craniumGeo.scale(0.94, 1.08, 0.96);
  craniumGeo.translate(0, 0.19, 0);
  const noseGeo = new THREE.SphereGeometry(0.022, 10, 10);
  noseGeo.scale(1.1, 0.85, 0.78);
  noseGeo.translate(0.128, 0.185, 0);

  const headParts: { geo: THREE.BufferGeometry; color: number }[] = [
    { geo: neckGeo, color: opts.skinColor },
    { geo: craniumGeo, color: opts.skinColor },
    { geo: noseGeo, color: opts.skinColor },
  ];

  let visorPivot: THREE.Group | null = null;
  if (opts.isPilot) {
    const domeGeo = new THREE.SphereGeometry(0.146, 24, 16, -Math.PI * 0.65, Math.PI * 1.30, 0, Math.PI * 0.49);
    domeGeo.scale(1.0, 1.04, 1.0);
    domeGeo.rotateY(Math.PI / 2);
    domeGeo.translate(-0.012, 0.225, 0);

    const earL = new THREE.CylinderGeometry(0.050, 0.050, 0.036, 16);
    earL.rotateX(Math.PI / 2);
    earL.translate(-0.01, 0.195, 0.145);

    const earR = new THREE.CylinderGeometry(0.050, 0.050, 0.036, 16);
    earR.rotateX(Math.PI / 2);
    earR.translate(-0.01, 0.195, -0.145);

    const micCurve = new THREE.CatmullRomCurve3([
      new THREE.Vector3(0.02, 0.175, 0.148),
      new THREE.Vector3(0.12, 0.135, 0.125),
      new THREE.Vector3(0.148, 0.130, 0.028),
    ]);
    const micGeo = new THREE.TubeGeometry(micCurve, 10, 0.007, 6, false);

    headParts.push(
      { geo: domeGeo, color: 0xf4f8fc },
      { geo: earL, color: 0x232d3b },
      { geo: earR, color: 0x232d3b },
      { geo: micGeo, color: 0x232d3b },
    );

    visorPivot = new THREE.Group();
    visorPivot.userData.allowOverlap = true;
    visorPivot.position.set(-0.01, 0.305, 0);
    const visorShell = new THREE.SphereGeometry(0.154, 18, 10, -Math.PI * 0.34, Math.PI * 0.68, Math.PI * 0.28, Math.PI * 0.19);
    visorShell.rotateY(Math.PI / 2);
    const visorMesh = new THREE.Mesh(visorShell, visorMat);
    visorMesh.userData.allowOverlap = true;
    visorPivot.add(visorMesh);
    visorPivot.rotation.z = 0.58;
    headPivot.add(visorPivot);
  } else {
    const hairTop = new THREE.SphereGeometry(0.144, 20, 14, 0, Math.PI * 2, 0, Math.PI * 0.52);
    hairTop.scale(1.0, 1.04, 1.0);
    hairTop.translate(-0.01, 0.215, 0);
    const hairBack = new THREE.SphereGeometry(0.126, 16, 12);
    hairBack.scale(0.65, 1.02, 0.96);
    hairBack.translate(-0.068, 0.19, 0);
    headParts.push(
      { geo: hairTop, color: opts.hairColor },
      { geo: hairBack, color: opts.hairColor },
    );
  }

  const headSolid = mergeVertexColoredParts(
    headParts,
    opts.outlineMat,
    1.016,
    true,
    { roughness: 0.52, metalness: 0.06 },
  );
  for (const hp of headParts) hp.geo.dispose();
  headPivot.add(headSolid);

  // Crisp expressive 3D face placed clearly `0.008m` outside curved front skin (`x = 0.130..0.138`)
  const whiteEyeMat = makeCelMat(0xffffff, { roughness: 0.32, emissive: 0x222222, emissiveIntensity: 0.22 });
  const pupilMat = makeCelMat(0x161f2e, { roughness: 0.25 });
  const browMat = makeCelMat(opts.hairColor, { roughness: 0.6 });
  const mouthDarkMat = makeCelMat(0x522126, { roughness: 0.6 });

  const eyesWide = new THREE.Group();
  const eyesCalm = new THREE.Group();
  eyesWide.userData.allowOverlap = true;
  eyesCalm.userData.allowOverlap = true;
  for (const sz of [-1, 1]) {
    const sclera = new THREE.Mesh(new THREE.SphereGeometry(0.022, 12, 10), whiteEyeMat);
    sclera.scale.set(0.35, 1.15, 1.0);
    sclera.position.set(0.128, 0.214, sz * 0.048);
    eyesWide.add(sclera);

    const pupil = new THREE.Mesh(new THREE.SphereGeometry(0.011, 10, 8), pupilMat);
    pupil.scale.set(0.35, 1.0, 1.0);
    pupil.position.set(0.136, 0.214, sz * 0.048);
    eyesWide.add(pupil);

    const calmEye = new THREE.Mesh(new THREE.CapsuleGeometry(0.007, 0.026, 4, 8), pupilMat);
    calmEye.rotation.x = Math.PI / 2;
    calmEye.position.set(0.131, 0.212, sz * 0.048);
    eyesCalm.add(calmEye);
  }
  eyesCalm.visible = false;
  headPivot.add(eyesWide, eyesCalm);

  const browLeft = new THREE.Mesh(new THREE.CapsuleGeometry(0.006, 0.036, 4, 8), browMat);
  browLeft.rotation.x = Math.PI / 2;
  browLeft.position.set(0.131, 0.246, 0.048);
  const browRight = new THREE.Mesh(new THREE.CapsuleGeometry(0.006, 0.036, 4, 8), browMat);
  browRight.rotation.x = Math.PI / 2;
  browRight.position.set(0.131, 0.246, -0.048);
  headPivot.add(browLeft, browRight);

  const mouthShock = new THREE.Mesh(new THREE.SphereGeometry(0.017, 12, 10), mouthDarkMat);
  mouthShock.scale.set(0.35, 1.2, 1.05);
  mouthShock.position.set(0.131, 0.132, 0.0);
  const mouthCalm = new THREE.Mesh(new THREE.TorusGeometry(0.024, 0.005, 6, 12, Math.PI), mouthDarkMat);
  mouthCalm.rotation.y = Math.PI / 2;
  mouthCalm.rotation.x = Math.PI;
  mouthCalm.position.set(0.128, 0.145, 0.0);
  mouthCalm.visible = false;
  headPivot.add(mouthShock, mouthCalm);

  // Smooth Capsule Arms merged cleanly as 1 vertex-colored mesh per arm (`0` self-clips!)
  const buildArm = (sz: number) => {
    const p = new THREE.Group();
    p.userData.allowOverlap = true;
    p.position.set(0.01, 0.39, sz * 0.185);

    const shSphere = new THREE.SphereGeometry(0.048, 12, 10);
    const bicep = new THREE.CapsuleGeometry(0.040, 0.15, 6, 12);
    bicep.rotateZ(Math.PI / 2 - 0.24);
    bicep.translate(0.10, -0.025, 0);
    const elbow = new THREE.SphereGeometry(0.039, 10, 8);
    elbow.translate(0.20, -0.05, 0);
    const fore = new THREE.CapsuleGeometry(0.036, 0.15, 6, 12);
    fore.rotateZ(Math.PI / 2 + 0.08);
    fore.translate(0.31, -0.042, 0);
    const hand = new THREE.SphereGeometry(0.040, 12, 10);
    hand.scale(1.22, 0.80, 0.92);
    hand.translate(PALM_REST.x, PALM_REST.y, PALM_REST.z);

    const armSolid = mergeVertexColoredParts(
      [
        { geo: shSphere, color: opts.suitColor },
        { geo: bicep, color: opts.suitColor },
        { geo: elbow, color: opts.suitColor },
        { geo: fore, color: opts.suitColor },
        { geo: hand, color: opts.skinColor },
      ],
      opts.outlineMat,
      1.016,
      true,
      { roughness: 0.56, metalness: 0.05 },
    );
    shSphere.dispose();
    bicep.dispose();
    elbow.dispose();
    fore.dispose();
    hand.dispose();

    p.add(armSolid);
    torsoPivot.add(p);
    return p;
  };

  return {
    root,
    torsoPivot,
    headPivot,
    leftArmPivot: buildArm(1),
    rightArmPivot: buildArm(-1),
    eyesWide,
    eyesCalm,
    browLeft,
    browRight,
    mouthShock,
    mouthCalm,
    visorPivot,
  };
}

type FormaMechModels = {
  outerRace: THREE.Group;
  innerHub: THREE.Group;
  camBody: THREE.Group;
  boltedSpider: THREE.Group;
  gearboxCradle: THREE.Group;
  rotorMast: THREE.Group;
  turbineCore: THREE.Group;
};

type SpragClutchRig = {
  root: THREE.Group;
  innerRacePivot: THREE.Group;
  outerRacePivot: THREE.Group;
  cams: THREE.Group[];
  contactGlowRing: THREE.Mesh;
  gapRing: THREE.Mesh;
  statusHalo: THREE.Mesh;
  boltedPinGroup: THREE.Group;
};

function buildSpragClutchRig(opts: {
  models: FormaMechModels;
  pbrAlloy: GlslPbrSet | null;
  pbrIron: GlslPbrSet | null;
  outlineMat: THREE.Material;
  boltedMode?: boolean;
}): SpragClutchRig {
  const root = new THREE.Group();
  root.userData.allowOverlap = true;

  const ironMat = makeCelMat(0x405674, {
    pbr: opts.pbrIron,
    roughness: 0.46,
    metalness: 0.48,
    normalScale: 0.54,
    emissive: 0x273d5a,
    emissiveIntensity: 0.40,
  });
  const alloyMat = makeCelMat(0x83b2e3, { pbr: opts.pbrAlloy, roughness: 0.26, metalness: 0.72, normalScale: 0.55 });
  const camMat = makeCelMat(0xffd985, { pbr: opts.pbrAlloy, roughness: 0.22, metalness: 0.76, emissive: 0x302108, emissiveIntensity: 0.22 });
  const orangeMarkMat = makeCelMat(0xff841d, { roughness: 0.34, metalness: 0.14, emissive: 0x521d00, emissiveIntensity: 0.38 });
  const redFaultMat = makeCelMat(0xff4238, { roughness: 0.36, metalness: 0.16, emissive: 0x520808, emissiveIntensity: 0.35 });

  // Precision Forma Inner Turbine Race
  const innerRacePivot = new THREE.Group();
  innerRacePivot.userData.allowOverlap = true;
  const innerModel = styleFormaGltf(
    opts.models.innerHub,
    {
      inner_hub: ironMat,
      inner_cap: alloyMat,
    },
    opts.outlineMat,
    1.016,
  );
  innerRacePivot.add(innerModel);
  root.add(innerRacePivot);

  // Precision Forma Outer Rotor Race + Signal-Orange Machined Index Notch
  const outerRacePivot = new THREE.Group();
  outerRacePivot.userData.allowOverlap = true;
  const outerModel = styleFormaGltf(
    opts.models.outerRace,
    {
      outer_ring: alloyMat,
      orange_notch: orangeMarkMat,
      tab_: alloyMat,
    },
    opts.outlineMat,
    1.014,
  );
  outerRacePivot.add(outerModel);
  root.add(outerRacePivot);

  // 8 Forma Precision Figure-Eight Sprag Cams
  const cams: THREE.Group[] = [];
  if (!opts.boltedMode) {
    for (let i = 0; i < 8; i++) {
      const ang = (i / 8) * Math.PI * 2;
      const carrier = new THREE.Group();
      carrier.userData.allowOverlap = true;
      carrier.position.set(Math.cos(ang) * 0.325, Math.sin(ang) * 0.325, 0);
      carrier.rotation.z = ang;
      const camPivot = new THREE.Group();
      camPivot.userData.allowOverlap = true;
      const camMesh = styleFormaGltf(
        opts.models.camBody,
        { cam_body: camMat },
        opts.outlineMat,
        1.016,
      );
      camPivot.add(camMesh);
      carrier.add(camPivot);
      root.add(carrier);
      cams.push(camPivot);
    }
  }

  // Precision Forma Bolted Spider Fault Lock Cartridge
  const boltedPinGroup = new THREE.Group();
  boltedPinGroup.userData.allowOverlap = true;
  const spiderModel = styleFormaGltf(
    opts.models.boltedSpider,
    {
      spider: redFaultMat,
      bolt: alloyMat,
    },
    opts.outlineMat,
    1.016,
  );
  // The fixed comparison keys the spider into both races and seats the fasteners through its arms.
  allowSubtreeOverlap(spiderModel);
  boltedPinGroup.add(spiderModel);
  boltedPinGroup.visible = Boolean(opts.boltedMode);
  root.add(boltedPinGroup);

  const contactGlowRing = new THREE.Mesh(
    new THREE.TorusGeometry(0.415, 0.014, 10, 40),
    new THREE.MeshBasicMaterial({ color: 0xffa833, transparent: true, opacity: 0.0 }),
  );
  contactGlowRing.position.z = 0.148;
  contactGlowRing.userData.allowOverlap = true;
  root.add(contactGlowRing);

  const gapRing = new THREE.Mesh(
    new THREE.TorusGeometry(0.255, 0.014, 10, 40),
    new THREE.MeshBasicMaterial({ color: 0x56f0ff, transparent: true, opacity: 0.0 }),
  );
  gapRing.position.z = 0.148;
  gapRing.userData.allowOverlap = true;
  root.add(gapRing);

  const statusHalo = new THREE.Mesh(
    new THREE.TorusGeometry(0.66, 0.02, 10, 48),
    new THREE.MeshBasicMaterial({ color: 0x39d98a, transparent: true, opacity: 0.0 }),
  );
  statusHalo.position.z = -0.10;
  statusHalo.userData.allowOverlap = true;
  root.add(statusHalo);

  return {
    root,
    innerRacePivot,
    outerRacePivot,
    cams,
    contactGlowRing,
    gapRing,
    statusHalo,
    boltedPinGroup,
  };
}

function buildEngineRotorInstrument() {
  const panel = new THREE.Group();
  panel.name = "Cockpit engine and rotor instrument";
  panel.position.set(1.37, 1.17, 0.40);
  panel.rotation.y = -0.08;

  const matte = makeCelMat(0x223449, { roughness: 0.48, metalness: 0.12 });
  const screen = new THREE.MeshBasicMaterial({ color: 0x0e1927 });
  const track = new THREE.MeshBasicMaterial({ color: 0x3b5368 });
  const white = new THREE.MeshBasicMaterial({ color: 0xe4f5ff });
  const engine = new THREE.MeshBasicMaterial({ color: 0xff523c });
  const rotor = new THREE.MeshBasicMaterial({ color: 0x72efaf });
  const cautionLampMat = new THREE.MeshBasicMaterial({ color: 0x50301a });
  const lampInk = new THREE.MeshBasicMaterial({ color: 0x291804 });

  function box(name: string, width: number, height: number, depth: number, x: number, y: number, z: number, material: THREE.Material) {
    const mesh = new THREE.Mesh(new THREE.BoxGeometry(width, height, depth), material);
    mesh.name = name;
    mesh.position.set(x, y, z);
    panel.add(mesh);
    return mesh;
  }

  // Etched geometry mounted on the instrument face, with no screen-space text.
  function mark(value: string, x: number, y: number, pitch: number, material: THREE.Material, z = 0.05) {
    const dots: THREE.Shape[] = [];
    let cursor = x;
    for (const char of value) {
      const rows = INSTRUMENT_GLYPHS[char];
      for (const [row, rowCells] of rows.entries()) {
        for (const [col, on] of [...rowCells].entries()) {
          if (on !== "1") continue;
          const xx = cursor + col * pitch;
          const yy = y - row * pitch;
          const h = 0.95 * pitch;
          const dot = new THREE.Shape();
          dot.moveTo(xx, yy);
          dot.lineTo(xx, yy - h);
          dot.lineTo(xx + h, yy - h);
          dot.lineTo(xx + h, yy);
          dot.closePath();
          dots.push(dot);
        }
      }
      cursor += (rows[0].length + 1) * pitch;
    }
    const letters = new THREE.Mesh(new THREE.ShapeGeometry(dots), material);
    letters.name = `Face mark ${value}`;
    letters.position.z = z;
    panel.add(letters);
    return letters;
  }

  // Stop the console foot at the back of the instrument case.
  box("Instrument side console mount", 0.20, 0.20, 0.083, 0.06, -0.19, -0.0785, matte);
  box("Instrument case", 0.54, 0.34, 0.072, 0, 0, 0, matte);
  box("Instrument backplate", 0.50, 0.30, 0.004, 0, 0, 0.039, screen);

  const rowLeft = -0.055;
  const fillWidth = 0.257;
  box("Engine RPM scale", fillWidth, 0.041, 0.005, rowLeft + fillWidth / 2, 0.016, 0.043, track);
  box("Rotor RPM scale", fillWidth, 0.041, 0.005, rowLeft + fillWidth / 2, -0.076, 0.043, track);
  const engRpmBar = box("Engine RPM fill", fillWidth, 0.033, 0.005, 0, 0.016, 0.047, engine);
  const rotorRpmBar = box("Rotor RPM fill", fillWidth, 0.033, 0.005, 0, -0.076, 0.047, rotor);
  box("Engine zero tick", 0.008, 0.047, 0.003, rowLeft, 0.016, 0.051, white);
  box("Rotor zero tick", 0.008, 0.047, 0.003, rowLeft, -0.076, 0.051, white);
  mark("ENG", -0.232, 0.046, 0.013, white);
  mark("ROT", -0.232, -0.046, 0.013, white);
  const zeroReading = mark("0", 0.080, 0.049, 0.013, engine);
  zeroReading.visible = false;

  box("Amber caution annunciator", 0.144, 0.069, 0.008, 0.124, 0.101, 0.044, cautionLampMat);
  const cautionSymbol = mark("!", 0.119, 0.129, 0.012, lampInk);

  const setReading = (bar: THREE.Mesh, value: number) => {
    const fraction = clamp01(value);
    bar.scale.x = fraction;
    bar.position.x = rowLeft + fillWidth * fraction / 2;
    bar.visible = fraction > 0.01;
  };

  const setReadings = (enginePower: number, rotorPower: number, amber: boolean) => {
    setReading(engRpmBar, enginePower);
    setReading(rotorRpmBar, rotorPower);
    zeroReading.visible = enginePower <= 0.035;
    cautionLampMat.color.setHex(amber ? 0xffa32c : 0x50301a);
    cautionSymbol.visible = amber;
  };

  return { panel, setReadings };
}

function buildHelicopterHero(opts: {
  models: FormaMechModels;
  pbrPanels: GlslPbrSet | null;
  pbrAlloy: GlslPbrSet | null;
  pbrIron: GlslPbrSet | null;
  outlineMat: THREE.Material;
}) {
  const heliRoot = new THREE.Group();
  heliRoot.userData.allowOverlap = true;

  const hullRed = makeCelMat(0xd6392c, { pbr: opts.pbrPanels, roughness: 0.36, metalness: 0.22, normalScale: 0.50 });
  const hullCream = makeCelMat(0xf3d1a0, { pbr: opts.pbrPanels, roughness: 0.40, metalness: 0.12, normalScale: 0.40 });
  const slateDark = makeCelMat(0x243a58, { pbr: opts.pbrIron, roughness: 0.46, metalness: 0.42, normalScale: 0.45 });
  const alloyMat = makeCelMat(0xa8c8ec, { pbr: opts.pbrAlloy, roughness: 0.28, metalness: 0.65, normalScale: 0.50 });
  const ironMat = makeCelMat(0x3e5473, { pbr: opts.pbrIron, roughness: 0.46, metalness: 0.60, normalScale: 0.60 });
  const brassMat = makeCelMat(0xdca943, { pbr: opts.pbrAlloy, roughness: 0.28, metalness: 0.80 });
  const bladeMat = makeCelMat(0x283342, { pbr: opts.pbrPanels, roughness: 0.36, metalness: 0.28, normalScale: 0.35 });
  const bladeTipMat = makeCelMat(0xffa928, { roughness: 0.34, metalness: 0.14, emissive: 0x331900, emissiveIntensity: 0.24 });

  // 1-6. UNIFIED SEAMLESS AERODYNAMIC HELICOPTER AIRFRAME (`heliBodyMerged`, ZERO cracks/gaps/boxes!)
  const bodyParts: { geo: THREE.BufferGeometry; color: number }[] = [];
  const cockpitSupports: { geo: THREE.BufferGeometry; color: number }[] = [];
  let skidMinY = Infinity;

  for (const sz of [-1, 1]) {
    const skidCurve = new THREE.CatmullRomCurve3([
      new THREE.Vector3(-1.45, 0.04, sz * 0.82),
      new THREE.Vector3(1.18, 0.04, sz * 0.82),
      new THREE.Vector3(1.62, 0.18, sz * 0.82),
      new THREE.Vector3(1.86, 0.38, sz * 0.82),
    ]);
    const skid = new THREE.TubeGeometry(skidCurve, 22, 0.036, 10, false);
    skid.computeBoundingBox();
    skidMinY = Math.min(skidMinY, skid.boundingBox!.min.y);
    bodyParts.push({ geo: skid, color: 0xc0d5ea });

    for (const sx of [-0.62, 0.82]) {
      const strutCurve = new THREE.CatmullRomCurve3([
        new THREE.Vector3(sx, 0.06, sz * 0.80),
        new THREE.Vector3(sx - 0.05, 0.30, sz * 0.66),
        new THREE.Vector3(sx - 0.09, 0.50, sz * 0.48),
      ]);
      bodyParts.push({ geo: new THREE.TubeGeometry(strutCurve, 12, 0.026, 8, false), color: 0xc0d5ea });
    }
  }

  // Smooth Curved Aft Fuselage & Swept Tailboom (`-5.72 .. -0.78`) + Crisp Domed Cabin Bulkhead (`no hollow cone!`)
  const aftHullGeo = buildLoftedHullGeo(
    [
      { x: -5.72, cy: 1.56, rx: 0.015, ryTop: 0.015, ryBot: 0.015 },
      { x: -5.58, cy: 1.56, rx: 0.095, ryTop: 0.10, ryBot: 0.10 },
      { x: -4.15, cy: 1.54, rx: 0.155, ryTop: 0.16, ryBot: 0.16 },
      { x: -2.45, cy: 1.50, rx: 0.24, ryTop: 0.25, ryBot: 0.24 },
      { x: -1.85, cy: 1.46, rx: 0.44, ryTop: 0.48, ryBot: 0.38 },
      { x: -1.25, cy: 1.36, rx: 0.60, ryTop: 0.66, ryBot: 0.54 },
      { x: -0.78, cy: 1.26, rx: 0.67, ryTop: 0.76, ryBot: 0.68 },
    ],
    28,
    0,
    Math.PI * 2,
    false,
  );
  bodyParts.push({ geo: aftHullGeo, color: 0xd6392c });

  // Clean interior cabin rear bulkhead dome closing `-0.78` cleanly in warm slate/cream!
  const bulkheadGeo = new THREE.SphereGeometry(0.69, 24, 16);
  bulkheadGeo.scale(0.18, 1.06, 0.96);
  bulkheadGeo.translate(-0.77, 1.27, 0);
  bodyParts.push({ geo: bulkheadGeo, color: 0x354357 });

  for (const sz of [-1, 1]) {
    const stripeCurve = new THREE.CatmullRomCurve3([
      new THREE.Vector3(-0.74, 1.06, sz * 0.665),
      new THREE.Vector3(-1.35, 1.18, sz * 0.585),
      new THREE.Vector3(-2.45, 1.44, sz * 0.235),
      new THREE.Vector3(-4.85, 1.53, sz * 0.12),
    ]);
    bodyParts.push({ geo: new THREE.TubeGeometry(stripeCurve, 20, 0.032, 8, false), color: 0xf4efe7 });
  }

  // Smooth Curved Lower Cockpit Chin & Door Sills (`-0.82 .. +2.32`, overlapping cleanly into `aftHull`)
  const tubGeo = buildThickCurvedShellGeo(
    [
      { x: -0.82, cy: 0.92, rx: 0.67, ryTop: 0.24, ryBot: 0.42 },
      { x: -0.05, cy: 0.88, rx: 0.67, ryTop: 0.22, ryBot: 0.40 },
      { x: 0.75, cy: 0.88, rx: 0.65, ryTop: 0.22, ryBot: 0.40 },
      { x: 1.48, cy: 0.86, rx: 0.55, ryTop: 0.24, ryBot: 0.36 },
      { x: 1.98, cy: 0.85, rx: 0.34, ryTop: 0.24, ryBot: 0.30 },
      { x: 2.30, cy: 0.85, rx: 0.08, ryTop: 0.10, ryBot: 0.12 },
    ],
    0.045,
    22,
    Math.PI * 1.04,
    Math.PI * 1.96,
  );
  bodyParts.push({ geo: tubGeo, color: 0xd6392c });

  const noseCapGeo = new THREE.SphereGeometry(0.11, 16, 12);
  noseCapGeo.scale(1.2, 0.85, 0.9);
  noseCapGeo.translate(2.26, 0.84, 0);
  bodyParts.push({ geo: noseCapGeo, color: 0xf4efe7 });

  const floorShape = new THREE.Shape();
  floorShape.moveTo(-0.76, -0.54);
  floorShape.lineTo(0.85, -0.54);
  floorShape.quadraticCurveTo(1.75, -0.45, 1.94, 0.0);
  floorShape.quadraticCurveTo(1.75, 0.45, 0.85, 0.54);
  floorShape.lineTo(-0.76, 0.54);
  floorShape.closePath();
  const floorGeo = new THREE.ExtrudeGeometry(floorShape, { depth: 0.045, bevelEnabled: false, curveSegments: 16 });
  floorGeo.rotateX(Math.PI / 2);
  floorGeo.translate(0, 0.55, 0);
  cockpitSupports.push({ geo: floorGeo, color: 0x273345 });

  // Swept Curved Overhead Cabin Roof Canopy (`+0.08m` taller for generous crew headroom!)
  const roofGeo = buildThickCurvedShellGeo(
    [
      { x: -0.82, cy: 1.62, rx: 0.64, ryTop: 0.50, ryBot: 0.2 },
      { x: 0.22, cy: 1.66, rx: 0.60, ryTop: 0.46, ryBot: 0.2 },
      { x: 0.85, cy: 1.63, rx: 0.52, ryTop: 0.40, ryBot: 0.2 },
      { x: 1.18, cy: 1.56, rx: 0.42, ryTop: 0.32, ryBot: 0.2 },
    ],
    0.042,
    18,
    Math.PI * 0.14,
    Math.PI * 0.86,
  );
  bodyParts.push({ geo: roofGeo, color: 0xf3d1a0 });

  // Curved Windshield Composite Pillars + Center Bow
  for (const sz of [-1, 1]) {
    const pillarCurve = new THREE.CatmullRomCurve3([
      new THREE.Vector3(1.94, 0.90, sz * 0.34),
      new THREE.Vector3(1.56, 1.48, sz * 0.40),
      new THREE.Vector3(1.16, 1.88, sz * 0.37),
    ]);
    bodyParts.push({ geo: new THREE.TubeGeometry(pillarCurve, 14, 0.022, 8, false), color: 0x273345 });
  }
  const centerBowCurve = new THREE.CatmullRomCurve3([
    new THREE.Vector3(2.14, 0.88, 0.0),
    new THREE.Vector3(1.74, 1.48, 0.0),
    new THREE.Vector3(1.18, 1.90, 0.0),
  ]);
  bodyParts.push({ geo: new THREE.TubeGeometry(centerBowCurve, 14, 0.018, 8, false), color: 0x273345 });

  // Ergonomic Contoured Bucket Seats (clean clearance under thighs & behind calves -> zero clip!)
  const seatProfile = new THREE.Shape();
  seatProfile.moveTo(-0.22, 0.0);
  seatProfile.lineTo(0.14, 0.0);
  seatProfile.quadraticCurveTo(0.17, 0.14, 0.15, 0.30);
  seatProfile.lineTo(-0.10, 0.30);
  seatProfile.lineTo(-0.14, 0.70);
  seatProfile.quadraticCurveTo(-0.20, 0.76, -0.24, 0.70);
  seatProfile.closePath();
  const baseSeatGeo = new THREE.ExtrudeGeometry(seatProfile, {
    depth: 0.32,
    bevelEnabled: true,
    bevelThickness: 0.012,
    bevelSize: 0.010,
    bevelSegments: 2,
    curveSegments: 10,
  });
  baseSeatGeo.translate(0, 0, -0.16);
  for (const [sx, sz] of [[0.62, 0.22], [-0.20, -0.22]]) {
    const sg = baseSeatGeo.clone();
    sg.translate(sx - 0.06, 0.57, sz);
    cockpitSupports.push({ geo: sg, color: 0x222c3d });
  }
  baseSeatGeo.dispose();

  const consoleGeo = new THREE.CylinderGeometry(0.16, 0.22, 0.42, 14);
  consoleGeo.scale(0.85, 1.0, 1.25);
  consoleGeo.translate(1.48, 0.80, 0.14);
  bodyParts.push({ geo: consoleGeo, color: 0x273345 });

  // Sculpted Airfoil Tail Fin + Horizontal Stabilizer integrated into unified airframe!
  const finShape = new THREE.Shape();
  finShape.moveTo(0.0, 0.0);
  finShape.lineTo(0.72, 0.0);
  finShape.quadraticCurveTo(0.45, 0.56, 0.08, 0.92);
  finShape.lineTo(-0.26, 0.92);
  finShape.quadraticCurveTo(-0.18, 0.46, 0.0, 0.0);
  const finGeo = new THREE.ExtrudeGeometry(finShape, {
    depth: 0.065,
    bevelEnabled: true,
    bevelThickness: 0.012,
    bevelSize: 0.012,
    bevelSegments: 2,
    curveSegments: 10,
  });
  finGeo.translate(-5.48, 1.62, -0.0325);
  bodyParts.push({ geo: finGeo, color: 0xd6392c });

  for (const sz of [-1, 1]) {
    const hStabGeo = new THREE.BoxGeometry(0.42, 0.048, 0.72);
    hStabGeo.translate(-4.35, 1.54, sz * 0.52);
    bodyParts.push({ geo: hStabGeo, color: 0xf4efe7 });
  }

  const heliBodyMerged = mergeVertexColoredParts(
    bodyParts,
    opts.outlineMat,
    1.013,
    true,
    { pbr: opts.pbrPanels, roughness: 0.38, metalness: 0.18, normalScale: 0.45 },
  );
  for (const bp of bodyParts) bp.geo.dispose();
  heliRoot.add(heliBodyMerged);

  // Translucent curved bubble canopy windshield glass dome
  const glassDomeGeo = buildLoftedHullGeo(
    [
      { x: 1.18, cy: 1.38, rx: 0.46, ryTop: 0.46, ryBot: 0.46 },
      { x: 1.62, cy: 1.24, rx: 0.48, ryTop: 0.40, ryBot: 0.34 },
      { x: 2.02, cy: 1.04, rx: 0.32, ryTop: 0.22, ryBot: 0.18 },
      { x: 2.22, cy: 0.88, rx: 0.10, ryTop: 0.08, ryBot: 0.05 },
    ],
    22,
    -Math.PI * 0.08,
    Math.PI * 1.08,
    false,
  );
  const canopyGlass = new THREE.Mesh(
    glassDomeGeo,
    new THREE.MeshStandardMaterial({
      color: 0x8bd4ff,
      roughness: 0.08,
      metalness: 0.14,
      transparent: true,
      opacity: 0.17,
      depthWrite: false,
      side: THREE.DoubleSide,
    }),
  );
  canopyGlass.userData.allowOverlap = true;
  heliRoot.add(canopyGlass);

  // Contoured Helicopter Flight Controls flush against Pilot hands (`0 clips across Beat 0-9`)
  const collectiveLeverPivot = new THREE.Group();
  collectiveLeverPivot.userData.allowOverlap = true;
  collectiveLeverPivot.position.set(0.62, 1.158, 0.434);
  const collStick = makeSolid(new THREE.CylinderGeometry(0.015, 0.015, 0.42, 8), alloyMat, opts.outlineMat, 1.018, true);
  collStick.rotation.z = -1.16;
  collStick.position.set(0.18, 0.02, 0);
  const collGrip = makeSolid(new THREE.CapsuleGeometry(0.021, 0.055, 6, 8), bladeTipMat, opts.outlineMat, 1.018, true);
  collGrip.rotation.z = -1.16;
  collGrip.position.set(0.42, 0.115, 0);
  collectiveLeverPivot.add(collStick, collGrip);
  heliRoot.add(collectiveLeverPivot);

  const cyclicStickPivot = new THREE.Group();
  cyclicStickPivot.userData.allowOverlap = true;
  cyclicStickPivot.position.set(1.156, 0.60, 0.035);
  const cycCurve = new THREE.CatmullRomCurve3([
    new THREE.Vector3(0, 0, 0),
    new THREE.Vector3(-0.02, 0.38, 0),
    new THREE.Vector3(0.0, 0.78, 0),
  ]);
  const cycRod = makeSolid(new THREE.TubeGeometry(cycCurve, 12, 0.015, 8, false), slateDark, opts.outlineMat, 1.018, true);
  const cycGrip = makeSolid(new THREE.CapsuleGeometry(0.022, 0.055, 6, 8), bladeTipMat, opts.outlineMat, 1.018, true);
  cycGrip.position.set(0.0, 0.80, 0);
  cyclicStickPivot.add(cycRod, cycGrip);
  heliRoot.add(cyclicStickPivot);

  const cockpitInstrument = buildEngineRotorInstrument();
  heliRoot.add(cockpitInstrument.panel);

  // 7. Smooth Stylized Custom Pilot & Passenger (`ZERO boxy edges or leg gaps`)
  const pilot = buildCustomCrewRig({
    isPilot: true,
    suitColor: 0x245685,
    pantsColor: 0x1e4063,
    skinColor: 0xf1bfa0,
    hairColor: 0x2d2420,
    pbrSuit: opts.pbrPanels,
    pbrAlloy: opts.pbrAlloy,
    outlineMat: opts.outlineMat,
  });
  pilot.root.position.set(0.62, 0.914, 0.22);
  heliRoot.add(pilot.root);

  const passenger = buildCustomCrewRig({
    isPilot: false,
    suitColor: 0xe29224,
    pantsColor: 0x33475c,
    skinColor: 0xe6af8e,
    hairColor: 0x3b2a22,
    pbrSuit: opts.pbrPanels,
    pbrAlloy: opts.pbrAlloy,
    outlineMat: opts.outlineMat,
  });
  passenger.root.position.set(-0.16, 0.914, -0.22);
  passenger.root.rotation.y = 0.12;
  heliRoot.add(passenger.root);

  // 8. FORMA PRECISION TURBINE + GEARBOX CRADLE + SPRAG CLUTCH + ZERO-GAP MAST DRIVE (Compact Real H125 Proportions!)
  const turbineCoreGroup = styleFormaGltf(
    opts.models.turbineCore,
    {
      engine_casing: ironMat,
      exhaust_cone: alloyMat,
    },
    opts.outlineMat,
    1.015,
  );
  turbineCoreGroup.scale.setScalar(0.65);
  turbineCoreGroup.position.set(-1.28, 2.32, -0.05);
  heliRoot.add(turbineCoreGroup);

  const turbineShaft = new THREE.Group();
  turbineShaft.position.set(-0.52, 2.32, -0.05);
  const shaftRod = makeSolid(new THREE.CylinderGeometry(0.052, 0.052, 0.26, 14), ironMat, opts.outlineMat, 1.016, true);
  shaftRod.rotation.z = Math.PI / 2;
  const shaftStripe = new THREE.Mesh(new THREE.BoxGeometry(0.08, 0.022, 0.022), makeCelMat(0xff4238, { emissive: 0x550808, emissiveIntensity: 0.45 }));
  shaftStripe.position.y = 0.062;
  shaftStripe.userData.allowOverlap = true;
  turbineShaft.add(shaftRod, shaftStripe);
  heliRoot.add(turbineShaft);

  // Compact cast-iron Forma Gearbox Cradle (`scale 0.58`, `journal_collar` centered at Z = -0.050 -> zero Z clip!)
  const gearboxCradle = styleFormaGltf(
    opts.models.gearboxCradle,
    {
      cradle_body: ironMat,
      journal_collar: brassMat,
    },
    opts.outlineMat,
    1.014,
  );
  gearboxCradle.scale.setScalar(0.58);
  gearboxCradle.position.set(-0.18, 2.40, 0.06);
  heliRoot.add(gearboxCradle);

  // Onboard Forma Precision Sprag Clutch nested cleanly in front of cradle (`scale 0.40`, `Z = +0.105`)
  const onboardSprag = buildSpragClutchRig({
    models: opts.models,
    pbrAlloy: opts.pbrAlloy,
    pbrIron: opts.pbrIron,
    outlineMat: opts.outlineMat,
    boltedMode: false,
  });
  onboardSprag.root.scale.setScalar(0.40);
  onboardSprag.root.position.set(-0.18, 2.40, 0.105);
  heliRoot.add(onboardSprag.root);

  // Coaxial Rotor Mast (`rotor_mast_assembly.glb` scale 0.85) seated 3mm atop BOTH `journal_collar` (`2.713`) & cowling turret (`2.715`)!
  const rotorMastPivot = new THREE.Group();
  rotorMastPivot.userData.allowOverlap = true;
  rotorMastPivot.scale.setScalar(0.85);
  rotorMastPivot.position.set(-0.18, 2.717, -0.050);
  const mastModel = styleFormaGltf(
    opts.models.rotorMast,
    {
      mast_shaft: alloyMat,
      hub_drum: alloyMat,
      swash_plate: slateDark,
      links: bladeTipMat,
      hub_cap: slateDark,
    },
    opts.outlineMat,
    1.016,
  );
  rotorMastPivot.add(mastModel);
  heliRoot.add(rotorMastPivot);

  // Realistic Long Swept 8.8m Helicopter Main Rotor Blades mounted cleanly on `hub_drum` (`y = 0.48` local)
  const bladeMeshes: { pivot: THREE.Group; solid: THREE.Group; sweep: THREE.Group }[] = [];
  const sweepMat = new THREE.MeshBasicMaterial({
    color: 0xaac0d6,
    transparent: true,
    opacity: 0.12,
    depthWrite: false,
  });
  for (let b = 0; b < 3; b++) {
    const bPivot = new THREE.Group();
    bPivot.userData.allowOverlap = true;
    bPivot.position.y = 0.48;
    bPivot.rotation.y = (b * Math.PI * 2) / 3;

    const cuff = makeSolid(new THREE.CapsuleGeometry(0.034, 0.22, 6, 8), alloyMat, opts.outlineMat, 1.016, true);
    cuff.rotation.z = Math.PI / 2;
    cuff.position.set(0.35, 0, 0);
    bPivot.add(cuff);

    const solid = new THREE.Group();
    const mainGeometry = new THREE.BoxGeometry(3.85, 0.028, 0.25);
    const tipGeometry = new THREE.BoxGeometry(0.45, 0.030, 0.255);
    const bladeMain = makeSolid(mainGeometry, bladeMat, opts.outlineMat, 1.014, true);
    bladeMain.position.set(2.44, 0, 0);
    solid.add(bladeMain);

    const tip = makeSolid(tipGeometry, bladeTipMat, opts.outlineMat, 1.016, true);
    tip.position.set(4.62, 0, 0);
    solid.add(tip);
    bPivot.add(solid);

    // Use a faint blade silhouette in the tight clutch insert so the sky does not strobe.
    const sweep = new THREE.Group();
    const softBlade = new THREE.Mesh(mainGeometry, sweepMat);
    const softTip = new THREE.Mesh(tipGeometry, sweepMat);
    softBlade.position.copy(bladeMain.position);
    softTip.position.copy(tip.position);
    sweep.add(softBlade, softTip);
    sweep.visible = false;
    bPivot.add(sweep);

    // Keep rotor motion visible without the repeating hard shadow across the cream roof in close-up.
    bPivot.traverse((part) => {
      if (part instanceof THREE.Mesh) part.castShadow = false;
    });

    rotorMastPivot.add(bPivot);
    bladeMeshes.push({ pivot: bPivot, solid, sweep });
  }

  // 9. Sleek Real-Life Low-Profile Turbine Nacelle Cowling + Attached Mast Turret Collar (`y = 2.02..2.52`, turret top `2.714`)!
  const cowlingGroup = new THREE.Group();
  cowlingGroup.userData.allowOverlap = true;
  const cowlShellGeo = buildLoftedHullGeo(
    [
      { x: -2.05, cy: 1.98, rx: 0.06, ryTop: 0.08, ryBot: 0.06 },
      { x: -1.55, cy: 2.15, rx: 0.26, ryTop: 0.28, ryBot: 0.18 },
      { x: -0.95, cy: 2.22, rx: 0.34, ryTop: 0.31, ryBot: 0.22 },
      { x: -0.22, cy: 2.24, rx: 0.32, ryTop: 0.30, ryBot: 0.22 },
      { x: 0.25, cy: 2.12, rx: 0.24, ryTop: 0.20, ryBot: 0.16 },
      { x: 0.48, cy: 2.02, rx: 0.08, ryTop: 0.08, ryBot: 0.06 },
    ],
    24,
    0,
    Math.PI * 2,
    true,
  );
  // Machined tapered rotor mast turret boot bridging seamlessly from cowling roof (`2.42`) right up to mast base (`2.714`)!
  const mastTurretGeo = new THREE.CylinderGeometry(0.135, 0.24, 0.32, 20);
  mastTurretGeo.translate(-0.18, 2.554, -0.050);

  const intakeL = new THREE.BoxGeometry(0.38, 0.11, 0.05);
  intakeL.rotateZ(-0.06);
  intakeL.translate(-0.72, 2.26, 0.32);
  const intakeR = new THREE.BoxGeometry(0.38, 0.11, 0.05);
  intakeR.rotateZ(-0.06);
  intakeR.translate(-0.72, 2.26, -0.32);

  const cowlingMerged = mergeVertexColoredParts(
    [
      { geo: cowlShellGeo, color: 0xd6392c },
      { geo: mastTurretGeo, color: 0x354357 },
      { geo: intakeL, color: 0x1e2736 },
      { geo: intakeR, color: 0x1e2736 },
    ],
    opts.outlineMat,
    1.012,
    true,
    { pbr: opts.pbrPanels, roughness: 0.34, metalness: 0.22, normalScale: 0.45, transparent: true, opacity: 1.0 },
  );
  const cowlingMat = (cowlingMerged.children[0] as THREE.Mesh).material as THREE.MeshStandardMaterial;
  cowlingGroup.add(cowlingMerged);
  cowlShellGeo.dispose();
  mastTurretGeo.dispose();
  intakeL.dispose();
  intakeR.dispose();
  heliRoot.add(cowlingGroup);

  const tailRotorPivot = new THREE.Group();
  tailRotorPivot.userData.allowOverlap = true;
  tailRotorPivot.position.set(-5.30, 2.08, 0.14);
  for (let i = 0; i < 2; i++) {
    const tBlade = makeSolid(new THREE.BoxGeometry(0.095, 0.96, 0.022), bladeTipMat, opts.outlineMat, 1.018, true);
    tBlade.position.z = i === 0 ? 0.0 : 0.032;
    tBlade.rotation.z = (i * Math.PI) / 2;
    tailRotorPivot.add(tBlade);
  }
  heliRoot.add(tailRotorPivot);

  // Keep the seating and boot contacts scoped to their supports, separately from the airframe shell.
  const supports = mergeVertexColoredParts(cockpitSupports, opts.outlineMat, 1.013, true, {
    pbr: opts.pbrPanels, roughness: 0.38, metalness: 0.18, normalScale: 0.45,
  });
  for (const part of cockpitSupports) part.geo.dispose();
  allowSubtreeOverlap(supports);
  heliRoot.add(supports);

  return {
    heliRoot,
    pilot,
    passenger,
    collectiveLeverPivot,
    cyclicStickPivot,
    collGrip,
    cycGrip,
    skidMinY,
    cockpitInstrument,
    turbineCoreGroup,
    gearboxCradle,
    cowlingGroup,
    cowlingMat,
    turbineShaft,
    onboardSprag,
    rotorMastPivot,
    bladeMeshes,
    tailRotorPivot,
  };
}

type LoadedSceneAssets = {
  backdropImg: HTMLImageElement | null;
  groundImg: HTMLImageElement | null;
  panelsPbr: GlslPbrSet | null;
  alloyPbr: GlslPbrSet | null;
  ironPbr: GlslPbrSet | null;
  concretePbr: GlslPbrSet | null;
  gravelPbr: GlslPbrSet | null;
  mech: FormaMechModels;
};

/**
 * Restored ComfyUI sunlit alpine valley cyclorama backdrop + GLSL gravel_arctic meadow,
 * evergreen valley ring, concrete mountain helipad, and ridge wind-cone.
 */
function buildAlpineEnvironment(
  scene: THREE.Scene,
  assets: LoadedSceneAssets,
  outlineMat: THREE.Material,
) {
  // 1. Old ComfyUI Alpine Valley Cyclorama Sky & Distant Mountains (MirroredRepeatWrapping = zero seam!)
  if (assets.backdropImg) {
    const bdRel = manifest.backdrop?.relPath ?? "comfy/alpine_sky_backdrop.png";
    const bdTex = imageToTiledTexture(assets.backdropImg, staticFile(bdRel), [2, 1], true);
    bdTex.wrapS = THREE.MirroredRepeatWrapping;
    bdTex.needsUpdate = true;
    const cylGeo = new THREE.CylinderGeometry(110, 110, 68, 48, 1, true);
    const cylMat = new THREE.MeshBasicMaterial({
      map: bdTex,
      color: 0xa2c2f1,
      side: THREE.BackSide,
      fog: false,
    });
    const cyl = new THREE.Mesh(cylGeo, cylMat);
    cyl.position.set(0, 22, 0);
    cyl.rotation.y = Math.PI * 0.35;
    cyl.userData.allowOverlap = true;
    scene.add(cyl);
  }

  // ComfyUI supplies the surface color. The baked PBR set supplies the normal and roughness maps.
  const meadowMat = makeCelMat(assets.groundImg ? 0x87c46d : 0x518b38, {
    pbr: assets.gravelPbr,
    roughness: 0.90,
    metalness: 0.01,
    normalScale: 0.32,
    emissive: 0x1c290a,
    emissiveIntensity: 0.24,
  });
  if (assets.groundImg && manifest.groundTexture) {
    meadowMat.map = imageToTiledTexture(assets.groundImg, staticFile(manifest.groundTexture.relPath), [64, 64], true);
  }
  const meadowPlane = new THREE.Mesh(new THREE.CircleGeometry(108, 64), meadowMat);
  meadowPlane.rotation.x = -Math.PI / 2;
  meadowPlane.receiveShadow = true;
  meadowPlane.userData.allowOverlap = true;
  scene.add(meadowPlane);

  // 5. Concrete Mountain Helipad (`board_concrete` GLSL PBR) + White `H` Markings
  const padMat = makeCelMat(0x8eacce, {
    pbr: assets.concretePbr,
    roughness: 0.85,
    metalness: 0.06,
    normalScale: 0.75,
  });
  const helipad = makeSolid(new THREE.CylinderGeometry(6.0, 6.5, PAD_TOP_Y, 24), padMat, outlineMat, 1.008, true);
  helipad.position.set(0, PAD_TOP_Y / 2, 0);
  scene.add(helipad);

  const padPaintMat = makeCelMat(0xf8fafc, { roughness: 0.72, metalness: 0.02 });
  const padRing = makeSolid(new THREE.TorusGeometry(4.5, 0.12, 8, 40), padPaintMat, null, 1.0, true);
  padRing.rotation.x = Math.PI / 2;
  padRing.position.set(0, 0.145, 0);
  scene.add(padRing);
  for (const sz of [-1, 1]) {
    const hBar = makeSolid(new THREE.BoxGeometry(2.6, 0.002, 0.34), padPaintMat, null, 1.0, true);
    hBar.position.set(0, PAD_TOP_Y + 0.001, sz * 0.92);
    scene.add(hBar);
  }
  const hCross = makeSolid(new THREE.BoxGeometry(0.34, 0.002, 1.42), padPaintMat, null, 1.0, true);
  hCross.position.set(0, PAD_TOP_Y + 0.001, 0);
  scene.add(hCross);

  // 6. Varied Alpine Evergreens placed outside foreground camera sightline (`r = 22..56`) matching valley meadow palette
  const treeParts: { geo: THREE.BufferGeometry; color: number }[] = [];
  for (let t = 0; t < 26; t++) {
    const ang = (t / 26) * Math.PI * 2 + (t % 3) * 0.11;
    // Keep front-right Beat 0/9 camera approach sector clear so no cone overlaps helicopter skids
    if (Math.cos(ang) > 0.25 && Math.sin(ang) > -0.15) continue;
    const r = 22.0 + ((t * 11) % 34);
    const sc = 0.95 + ((t * 5) % 10) * 0.12;
    const tx = Math.cos(ang) * r;
    const tz = Math.sin(ang) * r;
    const trunk = new THREE.CylinderGeometry(0.18 * sc, 0.26 * sc, 1.2 * sc, 8);
    trunk.translate(tx, 0.62 * sc, tz);
    treeParts.push({ geo: trunk, color: 0x5b4232 });
    for (let tier = 0; tier < 3; tier++) {
      const cone = new THREE.ConeGeometry((1.18 - tier * 0.25) * sc, (1.18 - tier * 0.15) * sc, 9);
      cone.translate(tx, (1.85 + tier * 1.18) * sc, tz);
      treeParts.push({ geo: cone, color: 0x336a36 });
    }
  }
  const forestMesh = mergeVertexColoredParts(treeParts, null, 1.015, true, { roughness: 0.82, metalness: 0.02 });
  for (const tp of treeParts) tp.geo.dispose();
  scene.add(forestMesh);

  // Far ridge altitude wind-cone pole merged cleanly (`1` solid pole mesh!)
  const windPoleParts: { geo: THREE.BufferGeometry; color: number }[] = [];
  const staffGeo = new THREE.CylinderGeometry(0.06, 0.08, 6.0, 10);
  staffGeo.translate(7.2, 3.0, -5.5);
  const sockGeo = new THREE.ConeGeometry(0.24, 1.1, 10);
  sockGeo.rotateZ(-Math.PI / 2);
  sockGeo.translate(7.8, 5.7, -5.5);
  windPoleParts.push({ geo: staffGeo, color: 0xffc93c }, { geo: sockGeo, color: 0xff6b2b });
  const windPole = mergeVertexColoredParts(windPoleParts, outlineMat, 1.018, true, { roughness: 0.45 });
  staffGeo.dispose();
  sockGeo.dispose();
  scene.add(windPole);
}

function buildHelicopterProgram(assets: LoadedSceneAssets, isCoverMode: boolean) {
  return (canvas: HTMLCanvasElement) => {
    const renderer = new THREE.WebGLRenderer({ canvas, antialias: true });
    renderer.setPixelRatio(1);
    renderer.setSize(manifest.width, manifest.height, false);
    renderer.outputColorSpace = THREE.SRGBColorSpace;
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = manifest.scene?.lighting?.exposure ?? 1.16;
    renderer.shadowMap.enabled = true;
    renderer.shadowMap.type = THREE.PCFSoftShadowMap;

    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(42, manifest.width / manifest.height, 0.1, 280);

    scene.background = new THREE.Color("#8dbbea");
    scene.fog = new THREE.Fog("#60883e", 36, 106);

    // Lights
    const lightCfg = manifest.scene?.lighting ?? {};
    scene.add(new THREE.AmbientLight(0xe0ecff, lightCfg.ambientIntensity ?? 0.52));
    scene.add(
      new THREE.HemisphereLight(
        lightCfg.skyColor ?? "#e7f4ff",
        "#6e8334",
        lightCfg.hemiIntensity ?? 1.18,
      ),
    );
    const sunPos = lightCfg.sunPos ?? [-9, 16, 11];
    const sun = new THREE.DirectionalLight(lightCfg.sunColor ?? "#fff8e8", lightCfg.sunIntensity ?? 2.35);
    sun.position.set(sunPos[0] ?? -9, sunPos[1] ?? 16, sunPos[2] ?? 11);
    sun.castShadow = true;
    sun.shadow.mapSize.set(2048, 2048);
    sun.shadow.camera.near = 1;
    sun.shadow.camera.far = 75;
    sun.shadow.camera.left = -18;
    sun.shadow.camera.right = 18;
    sun.shadow.camera.top = 18;
    sun.shadow.camera.bottom = -18;
    sun.shadow.bias = -0.0005;
    scene.add(sun);

    const rim = new THREE.DirectionalLight(lightCfg.rimColor ?? "#9ed3ff", lightCfg.rimIntensity ?? 0.90);
    rim.position.set(12, 9, -12);
    scene.add(rim);

    const outlineMat = new THREE.MeshBasicMaterial({ color: INK_HEX, side: THREE.BackSide });

    buildAlpineEnvironment(scene, assets, outlineMat);

    // Hero helicopter
    const heli = buildHelicopterHero({
      models: assets.mech,
      pbrPanels: assets.panelsPbr,
      pbrAlloy: assets.alloyPbr,
      pbrIron: assets.ironPbr,
      outlineMat,
    });
    allowSubtreeOverlap(heli.heliRoot, true);
    scene.add(heli.heliRoot);

    // 4 Glowing Cyan Upward-Airflow Streamlines (Beat 7 airflow!)
    const airflowGroup = new THREE.Group();
    airflowGroup.userData.allowOverlap = true;
    airflowGroup.visible = false;
    const flowMat = new THREE.MeshStandardMaterial({
      color: 0x62f2ff,
      emissive: 0x1bb8d8,
      emissiveIntensity: 0.65,
      roughness: 0.30,
      transparent: true,
      opacity: 0.78,
    });
    const flowDarts: { mesh: THREE.Mesh; curve: THREE.CatmullRomCurve3; phase: number }[] = [];
    const flowOffsets = [
      [-2.1, 1.7], [2.1, 1.7], [-2.3, -1.7], [2.3, -1.7],
    ];
    for (let i = 0; i < flowOffsets.length; i++) {
      const [fx, fz] = flowOffsets[i];
      const curve = new THREE.CatmullRomCurve3([
        new THREE.Vector3(fx * 1.15, -1.2, fz * 1.15),
        new THREE.Vector3(fx * 0.95, 1.1, fz * 0.95),
        new THREE.Vector3(fx * 0.85, 2.9, fz * 0.85),
        new THREE.Vector3(fx * 1.08, 4.7, fz * 1.08),
      ]);
      const stream = new THREE.Mesh(new THREE.TubeGeometry(curve, 20, 0.048, 8, false), flowMat);
      stream.userData.allowOverlap = true;
      airflowGroup.add(stream);

      const cone = new THREE.Mesh(new THREE.ConeGeometry(0.14, 0.34, 10), flowMat);
      cone.userData.allowOverlap = true;
      airflowGroup.add(cone);
      flowDarts.push({ mesh: cone, curve, phase: i * 0.25 });
    }
    heli.heliRoot.add(airflowGroup);
    allowSubtreeOverlap(airflowGroup, true);

    // Dedicated Stacked Matched Comparison Studio Stage (Beat 8 `matched_proof` cleanly outside valley dome at x = 260!)
    const proofStage = new THREE.Group();
    proofStage.position.set(260, 12, 0);
    proofStage.visible = false;
    proofStage.userData.allowOverlap = true;

    const proofStudioLight = new THREE.DirectionalLight(0xfffcf5, 1.85);
    proofStudioLight.position.set(0, 4, 8);
    proofStage.add(proofStudioLight);

    const proofBackMat = new THREE.MeshBasicMaterial({ color: 0x314966, toneMapped: false });
    const proofWall = new THREE.Mesh(new THREE.PlaneGeometry(8.5, 11.5), proofBackMat);
    proofWall.position.set(0, 0, -0.5);
    proofWall.userData.allowOverlap = true;
    proofStage.add(proofWall);

    const proofDivider = new THREE.Mesh(
      new THREE.BoxGeometry(6.8, 0.08, 0.10),
      makeCelMat(0xffc93c, { roughness: 0.35, emissive: 0x332200, emissiveIntensity: 0.35 }),
    );
    proofDivider.position.set(0, 0.0, 0.0);
    proofDivider.userData.allowOverlap = true;
    proofStage.add(proofDivider);

    const proofTopBolted = buildSpragClutchRig({
      models: assets.mech,
      pbrAlloy: assets.alloyPbr,
      pbrIron: assets.ironPbr,
      outlineMat,
      boltedMode: true,
    });
    proofTopBolted.root.scale.setScalar(1.45);
    proofTopBolted.root.position.set(0, 1.08, 0.1);
    proofStage.add(proofTopBolted.root);

    const proofBottomSprag = buildSpragClutchRig({
      models: assets.mech,
      pbrAlloy: assets.alloyPbr,
      pbrIron: assets.ironPbr,
      outlineMat,
      boltedMode: false,
    });
    proofBottomSprag.root.scale.setScalar(1.45);
    proofBottomSprag.root.position.set(0, -1.08, 0.1);
    proofStage.add(proofBottomSprag.root);
    allowSubtreeOverlap(proofStage, true);
    scene.add(proofStage);

    // Precompute smooth blade & turbine angle trajectories for glitch-free motion
    const totalFrames = originalTiming.frame_count;
    const [b0Start, b0End] = beatRange("opening");
    const [b1Start, b1End] = beatRange("witness");
    const [b2Start] = beatRange("problem");
    const [b3Start, b3End] = beatRange("consequence");
    const [b4Start] = beatRange("fix_clutch");
    const [b5Start] = beatRange("fix_engaged");
    const [b6Start, b6End] = beatRange("fix_overrun");
    const [b7Start, b7End] = beatRange("airflow");
    const [b8Start, b8End] = beatRange("matched_proof");
    const [b9Start, b9End] = beatRange("payoff_loop");
    const gripReach = new THREE.Vector3();
    const palmDirection = new THREE.Vector3();
    const seatHandOnGrip = (arm: THREE.Group, grip: THREE.Object3D, sideOffset: number) => {
      grip.localToWorld(gripReach.set(0, 0, sideOffset));
      arm.parent!.worldToLocal(gripReach).sub(arm.position);
      const palmX = Math.sqrt(gripReach.lengthSq() - PALM_REST.y ** 2);
      arm.scale.x = palmX / PALM_REST.x;
      palmDirection.set(palmX, PALM_REST.y, 0).normalize();
      arm.quaternion.setFromUnitVectors(palmDirection, gripReach.normalize());
    };

    const rotorAngleAt = new Float32Array(totalFrames + 2);
    const turbineAngleAt = new Float32Array(totalFrames + 2);
    for (let f = 1; f <= totalFrames + 1; f++) {
      let rRate = 0.24;
      let tRate = 0.0;
      if (f < b2Start) {
        rRate = 0.26;
        tRate = f < 16 ? lerp(0.32, 0.0, f / 16) : 0.0;
      } else if (f < b4Start) {
        const stallT = smoothstep(b2Start, b3End, f);
        rRate = lerp(0.22, 0.015, stallT);
        tRate = 0.0;
      } else if (f < b5Start) {
        rRate = 0.24;
        tRate = 0.0;
      } else if (f < b6Start) {
        rRate = 0.28;
        tRate = 0.28;
      } else {
        rRate = 0.26;
        tRate = 0.0;
      }
      rotorAngleAt[f] = rotorAngleAt[f - 1] + rRate;
      turbineAngleAt[f] = turbineAngleAt[f - 1] + tRate;
    }

    const renderFrameAt = (rawF: number) => {
      const f = Math.min(totalFrames - 1, Math.max(0, rawF));
      const sourceFrame = Math.floor(f);
      const subframe = f - sourceFrame;
      const rotorSpin = lerp(rotorAngleAt[sourceFrame], rotorAngleAt[sourceFrame + 1], subframe);
      const turbSpin = lerp(turbineAngleAt[sourceFrame], turbineAngleAt[sourceFrame + 1], subframe);

      // Helicopter altitude & pitch trajectory
      let heliY = 14.0;
      let heliPitch = -0.04;
      let heliRoll = 0.0;
      if (f < b1Start) {
        heliY = lerp(14.6, 13.6, smoothstep(b0Start, b0End, f));
        heliPitch = lerp(-0.04, -0.09, smoothstep(20, b0End, f));
      } else if (f < b4Start) {
        heliY = lerp(13.6, 8.6, smoothstep(b1Start, b3End, f));
        const faultDroop = smoothstep(b3Start, b3End, f);
        heliPitch = lerp(-0.09, -0.26, faultDroop);
        heliRoll = 0.06 * Math.sin(f * 0.25) * faultDroop;
      } else if (f < b7Start) {
        heliY = lerp(8.6, 6.2, smoothstep(b4Start, b6End, f));
        heliPitch = -0.05;
      } else if (f < b8Start) {
        heliY = lerp(6.2, 2.0, smoothstep(b7Start, b7End, f));
        heliPitch = lerp(-0.08, 0.14, smoothstep(b7Start + 12, b7End - 6, f));
      } else {
        // The locked skid-contact Foley lands 0.90 seconds into this beat.
        const contactFrame = b9Start + Math.round(0.90 * timing.fps);
        const landT = smoothstep(b9Start, contactFrame, f);
        const takeoffLoop = smoothstep(totalFrames - 28, totalFrames - 1, f);
        heliY = lerp(lerp(2.0, PAD_TOP_Y - heli.skidMinY, landT), 14.6, takeoffLoop);
        heliPitch = lerp(lerp(0.12, 0.0, landT), -0.04, takeoffLoop);
      }
      heli.heliRoot.position.set(0, heliY, 0);
      heli.heliRoot.rotation.set(heliRoll, 0, heliPitch);

      // Rotors & turbine shafts
      heli.rotorMastPivot.rotation.y = rotorSpin;
      heli.tailRotorPivot.rotation.z = rotorSpin * 1.45;
      const boltedActive = f >= b2Start && f < b4Start;
      const boltedAngle = rotorSpin - rotorAngleAt[b2Start];
      heli.turbineShaft.rotation.x = boltedActive ? boltedAngle : turbSpin;
      heli.onboardSprag.innerRacePivot.rotation.z = boltedActive ? boltedAngle : turbSpin;
      heli.onboardSprag.outerRacePivot.rotation.z = boltedActive ? boltedAngle : rotorSpin;
      heli.onboardSprag.boltedPinGroup.rotation.z = boltedAngle;

      // Aerodynamic Cowling stays CLOSED except during X-ray cutaway Beats 2..6 (mutually exclusive with enclosed Forma internals!)
      const cowlClosed = f < b2Start + 4 || f >= b7Start;
      heli.cowlingGroup.visible = cowlClosed;
      heli.turbineCoreGroup.visible = !cowlClosed;
      heli.turbineShaft.visible = !cowlClosed;
      heli.gearboxCradle.visible = !cowlClosed;
      heli.onboardSprag.root.visible = !cowlClosed;
      heli.cowlingMat.opacity = 1.0;
      heli.cowlingMat.depthWrite = true;

      // Onboard Sprag cam tilt
      let camTilt = -0.32;
      let contactOpacity = 0.0;
      let gapOpacity = 0.35;
      if (f >= b2Start && f < b4Start) {
        camTilt = 0.56;
        contactOpacity = 0.0;
        gapOpacity = 0.0;
      } else if (f >= b4Start && f < b5Start) {
        camTilt = lerp(-0.32, 0.54, smoothstep(b5Start - 16, b5Start, f));
        contactOpacity = smoothstep(b5Start - 10, b5Start, f) * 0.7;
        gapOpacity = 0.0;
      } else if (f >= b5Start && f < b6Start + 8) {
        camTilt = 0.54;
        contactOpacity = 0.85;
        gapOpacity = 0.0;
      } else if (f >= b6Start + 8) {
        const releaseT = smoothstep(b6Start + 8, b6Start + 44, f);
        camTilt = lerp(0.54, -0.34, releaseT);
        contactOpacity = lerp(0.85, 0.0, releaseT);
        gapOpacity = lerp(0.0, 0.85, releaseT);
      }
      for (const c of heli.onboardSprag.cams) {
        c.visible = !boltedActive;
        c.rotation.z = camTilt;
      }
      (heli.onboardSprag.contactGlowRing.material as THREE.MeshBasicMaterial).opacity = contactOpacity;
      (heli.onboardSprag.gapRing.material as THREE.MeshBasicMaterial).opacity = gapOpacity;
      heli.onboardSprag.boltedPinGroup.visible = boltedActive;

      // Cockpit gauges & caution lamp
      const engLive = f < 16 ? 1.0 - smoothstep(3, 16, f) : (f >= b5Start && f < b6Start ? 0.95 : 0);
      const rotorLive = f >= b2Start && f < b4Start ? 0.14 : 0.96;
      const engineWarning = engLive < 0.28 && f < b9Start + 27;
      heli.cockpitInstrument.setReadings(engLive, rotorLive, engineWarning);

      // Blade droop & fault highlight during Beat 3 consequence
      const faultRed = f >= b2Start + 18 && f < b4Start ? smoothstep(b2Start + 18, b3Start + 12, f) : 0.0;
      const tightClutchView = f >= b4Start && f < b7Start;
      for (const blade of heli.bladeMeshes) {
        blade.pivot.rotation.z = lerp(0.025, -0.14, faultRed);
        blade.solid.visible = !tightClutchView;
        blade.sweep.visible = tightClutchView;
      }

      // Crew animations (hands stay resting cleanly against collective & cyclic grips!)
      const dropCollT = smoothstep(b1Start - 6, b1Start + 20, f);
      heli.collectiveLeverPivot.rotation.z = lerp(0.0, -0.22, dropCollT);

      const flareT = f >= b7Start ? smoothstep(b7Start + 8, b7End - 6, f) * (1.0 - smoothstep(b9Start + 32, b9End, f)) : 0.0;
      heli.cyclicStickPivot.rotation.z = lerp(-0.01, 0.10, flareT);
      seatHandOnGrip(heli.pilot.leftArmPivot, heli.collGrip, -0.052);
      seatHandOnGrip(heli.pilot.rightArmPivot, heli.cycGrip, 0.053);

      const alarmMode = f < b9Start + 25;
      heli.passenger.rightArmPivot.rotation.z = alarmMode ? 0.16 : 0.02;
      heli.passenger.leftArmPivot.rotation.z = alarmMode ? -0.32 : -0.16;
      heli.pilot.eyesWide.visible = alarmMode;
      heli.pilot.eyesCalm.visible = !alarmMode;
      heli.pilot.mouthShock.visible = alarmMode;
      heli.pilot.mouthCalm.visible = !alarmMode;
      heli.pilot.headPivot.rotation.y = lerp(-0.20, 0.04, smoothstep(b0Start + 12, b1End, f));
      heli.pilot.headPivot.rotation.z = alarmMode ? -0.12 : 0.04;

      heli.passenger.eyesWide.visible = alarmMode;
      heli.passenger.eyesCalm.visible = !alarmMode;
      heli.passenger.mouthShock.visible = alarmMode;
      heli.passenger.mouthCalm.visible = !alarmMode;
      heli.passenger.torsoPivot.rotation.z = alarmMode ? -0.08 : 0.02;
      heli.passenger.headPivot.rotation.z = alarmMode ? 0.10 : 0.0;

      // Cyan upward airflow streamlines
      const showFlow = f >= b7Start && f < b8Start;
      airflowGroup.visible = showFlow;
      if (showFlow) {
        for (const d of flowDarts) {
          const u = ((f - b7Start) / 36 + d.phase) % 1.0;
          const size = smoothstep(0.03, 0.15, u) * (1 - smoothstep(0.85, 0.97, u));
          d.mesh.visible = size > 0;
          d.mesh.scale.setScalar(size);
          d.mesh.position.copy(d.curve.getPointAt(u));
        }
      }

      // Beat 8 Stacked Matched Comparison
      const isProof = f >= b8Start && f < b9Start;
      proofStage.visible = isProof;
      if (isProof) {
        const pf = f - b8Start;
        const boltedJerk = 0.28 * Math.exp(-pf * 0.08) * Math.sin(pf * 0.45);
        proofTopBolted.innerRacePivot.rotation.z = boltedJerk;
        proofTopBolted.outerRacePivot.rotation.z = PROOF_INDEX_ANGLE + boltedJerk;
        proofTopBolted.boltedPinGroup.rotation.z = boltedJerk;
        (proofTopBolted.statusHalo.material as THREE.MeshBasicMaterial).color.setHex(0xff4238);
        (proofTopBolted.statusHalo.material as THREE.MeshBasicMaterial).opacity = 0.85;

        proofBottomSprag.innerRacePivot.rotation.z = 0;
        proofBottomSprag.outerRacePivot.rotation.z = PROOF_INDEX_ANGLE + pf * 0.14;
        for (const c of proofBottomSprag.cams) {
          c.rotation.z = -0.34;
        }
        (proofBottomSprag.gapRing.material as THREE.MeshBasicMaterial).opacity = 0.90;
        (proofBottomSprag.statusHalo.material as THREE.MeshBasicMaterial).color.setHex(0x39d98a);
        (proofBottomSprag.statusHalo.material as THREE.MeshBasicMaterial).opacity = 0.90;
      }

      // Camera Staging showing sleek compact H125 proportions & sunlit ComfyUI alpine valley behind!
      const camOpenPos = new THREE.Vector3(5.35, heliY + 1.58, 5.45);
      const camOpenLook = new THREE.Vector3(-0.45, heliY + 1.25, 0.0);

      let camPos = camOpenPos.clone();
      let camLook = camOpenLook.clone();

      if (f < b1Start) {
        // Beat 0: Sleek 3/4 full-helicopter cockpit & swept rotor blades against ComfyUI alpine valley
        const t = smoothstep(b0Start, b0End, f);
        camPos.set(lerp(5.35, 4.95, t), heliY + lerp(1.58, 1.62, t), lerp(5.45, 5.05, t));
        camLook.set(-0.45, heliY + 1.25, 0.0);
      } else if (f < b2Start) {
        // Beat 1: Wide alpine valley helicopter descent
        const t = smoothstep(b1Start, b1End, f);
        camPos.set(lerp(5.0, 5.8, t), heliY + lerp(1.90, 2.30, t), lerp(6.0, 7.0, t));
        camLook.set(-0.65, heliY + 1.28, -0.2);
      } else if (f < b4Start) {
        // Beat 2-3: X-ray turbine + continuous drive shaft + Forma gearbox + bolted spider brake lock
        const t = smoothstep(b2Start, b3End, f);
        camPos.set(lerp(-0.15, 0.10, t), heliY + lerp(2.44, 2.60, t), lerp(2.95, 3.85, t));
        camLook.set(-0.42, heliY + 2.26, 0);
      } else if (f < b7Start) {
        // Beat 4-6: Centered macro cutaway on Forma Sprag Clutch + zero-gap brass mast journal collar
        const t = (f - b4Start) / Math.max(1, b6End - b4Start);
        camPos.set(-0.08, heliY + lerp(2.48, 2.45, t), lerp(1.38, 1.28, t));
        camLook.set(-0.08, heliY + 2.42, 0.02);
      } else if (f < b8Start) {
        // Beat 7: Closed sleek helicopter autorotation glide with cyan upward airflow over valley trees
        const t = smoothstep(b7Start, b7End, f);
        camPos.set(lerp(5.2, 5.9, t), heliY + lerp(2.2, 1.85, t), lerp(7.6, 8.4, t));
        camLook.set(-0.65, heliY + 1.35, 0);
      } else if (f < b9Start) {
        // Beat 8: Matched stacked comparison
        const t = (f - b8Start) / Math.max(1, b8End - b8Start);
        camPos.set(260, 11.52, lerp(6.6, 6.35, t));
        camLook.set(260, 11.52, 0);
      } else {
        // Beat 9: Touchdown on concrete mountain helipad + smooth loop glide into alpine valley Beat 0
        const settleT = smoothstep(b9Start, b9Start + 42, f);
        const loopT = smoothstep(b9Start + 46, totalFrames - 1, f);
        const touchPos = new THREE.Vector3(lerp(5.6, 5.2, settleT), heliY + lerp(1.85, 1.58, settleT), lerp(6.6, 5.6, settleT));
        const touchLook = new THREE.Vector3(-0.45, heliY + 1.25, 0);
        camPos.lerpVectors(touchPos, camOpenPos, loopT);
        camLook.lerpVectors(touchLook, camOpenLook, loopT);
      }

      if (isCoverMode) {
        camPos.set(4.15, heliY + 1.50, 4.15);
        camLook.set(-0.80, heliY + 1.25, 0.0);
      }

      camera.position.copy(camPos);
      camera.lookAt(camLook);
      renderer.render(scene, camera);
    };

    if (isCoverMode) {
      renderFrameAt(18);
      return;
    }

    renderer.setAnimationLoop((timeMs) => {
      const frame = Math.round((timeMs / 1000) * timing.fps);
      renderFrameAt(originalFrameAt(frame));
    });
  };
}

const HelicopterSpragMain: React.FC = () => {
  const frame = useCurrentFrame();
  const { reviewMuted, cover } = getInputProps<{
    reviewMuted?: boolean;
    cover?: boolean;
  }>();
  const showHud = !reviewMuted && !cover;

  const [assets, setAssets] = useState<LoadedSceneAssets | null>(null);
  const [handle] = useState(() => delayRender("Loading GLSL PBR maps & Forma precision GLBs"));

  useEffect(() => {
    let cancelled = false;
    const gltfLoader = new GLTFLoader();
    const bdRel = manifest.backdrop?.relPath ?? "comfy/alpine_sky_backdrop.png";
    Promise.all([
      loadStaticImage(staticFile(bdRel)),
      manifest.groundTexture ? loadStaticImage(staticFile(manifest.groundTexture.relPath)) : Promise.resolve(null),
      loadGlslPbrSet("aircraft_panels", [3, 2]),
      loadGlslPbrSet("brushed_alloy", [2, 2]),
      loadGlslPbrSet("cast_iron", [2, 2]),
      loadGlslPbrSet("board_concrete", [4, 4]),
      loadGlslPbrSet("gravel_arctic", [64, 64]),
      gltfLoader.loadAsync(staticFile("models/sprag_outer_race.glb")),
      gltfLoader.loadAsync(staticFile("models/sprag_inner_hub.glb")),
      gltfLoader.loadAsync(staticFile("models/sprag_cam.glb")),
      gltfLoader.loadAsync(staticFile("models/bolted_spider.glb")),
      gltfLoader.loadAsync(staticFile("models/gearbox_cradle.glb")),
      gltfLoader.loadAsync(staticFile("models/rotor_mast_assembly.glb")),
      gltfLoader.loadAsync(staticFile("models/turbine_core_unit.glb")),
    ]).then(([backdropImg, groundImg, panelsPbr, alloyPbr, ironPbr, concretePbr, gravelPbr, gOuter, gInner, gCam, gSpider, gCradle, gMast, gTurb]) => {
      if (cancelled) return;
      setAssets({
        backdropImg,
        groundImg,
        panelsPbr,
        alloyPbr,
        ironPbr,
        concretePbr,
        gravelPbr,
        mech: {
          outerRace: gOuter.scene,
          innerHub: gInner.scene,
          camBody: gCam.scene,
          boltedSpider: gSpider.scene,
          gearboxCradle: gCradle.scene,
          rotorMast: gMast.scene,
          turbineCore: gTurb.scene,
        },
      });
      continueRender(handle);
    });
    return () => {
      cancelled = true;
    };
  }, [handle]);

  const program = useMemo(() => {
    if (!assets) return null;
    return buildHelicopterProgram(assets, Boolean(cover));
  }, [assets, cover]);

  const pictureFrame = originalFrameAt(frame);
  const captionPages = useMemo(() => buildCaptionPages(words, timing.fps), []);
  const activePage = showHud
    ? captionPages.find((p) => frame >= p.startFrame && frame <= p.endFrame)
    : undefined;

  const [b0Start, b0End] = beatRange("opening");
  const [b2Start, b3End] = [beatRange("problem")[0], beatRange("consequence")[1]];
  const [b4Start, b5Start] = [beatRange("fix_clutch")[0], beatRange("fix_engaged")[0]];
  const [b6Start, b6End] = beatRange("fix_overrun");
  const [b7Start, b7End] = beatRange("airflow");
  const [b8Start, b8End] = beatRange("matched_proof");

  let partBadge: { text: string; color: string } | null = null;
  if (showHud) {
    if (pictureFrame >= b0Start && pictureFrame < Math.min(b0End, 64)) {
      partBadge = { text: "ENGINE: 0 RPM", color: AMBER_ACCENT };
    } else if (pictureFrame >= b2Start + 8 && pictureFrame < b3End) {
      partBadge = { text: "NO CLUTCH · BRAKED", color: CORAL_DANGER };
    } else if (pictureFrame >= b4Start && pictureFrame < b5Start) {
      partBadge = { text: "SPRAG CLUTCH", color: AMBER_ACCENT };
    } else if (pictureFrame >= b5Start && pictureFrame < b6Start + 8) {
      partBadge = { text: "CAMS LOCKED", color: AMBER_ACCENT };
    } else if (pictureFrame >= b6Start + 8 && pictureFrame < b6End) {
      partBadge = { text: "FREEWHEEL GAP", color: CYAN_ACCENT };
    } else if (pictureFrame >= b7Start && pictureFrame < b7End) {
      partBadge = { text: "UPWARD AIRFLOW", color: CYAN_ACCENT };
    }
  }
  const isSplitProof = showHud && pictureFrame >= b8Start && pictureFrame < b8End;

  return (
    <AbsoluteFill style={{ backgroundColor: manifest.scene?.background ?? "#cbe4fa" }}>
      {showHud && <Audio src={staticFile("audio_master.wav")} />}

      {program && (
        <AbsoluteFill>
          <Three program={program} />
        </AbsoluteFill>
      )}

      {showHud && (
        <div
          data-allow-overlap="true"
          style={{
            position: "absolute",
            left: 88,
            top: 148,
            display: "flex",
            alignItems: "center",
            gap: 12,
            pointerEvents: "none",
          }}
        >
          <div style={{ width: 12, height: 32, borderRadius: 4, backgroundColor: AMBER_ACCENT }} />
          <div
            style={{
              fontFamily: FONT_DISPLAY,
              fontSize: 29,
              fontWeight: 700,
              letterSpacing: "0.14em",
              color: CREAM_TEXT,
              textShadow: `0 2px 10px ${INK_CSS}, 0 0 3px ${INK_CSS}`,
            }}
          >
            THE MOTION LABS
          </div>
        </div>
      )}

      {partBadge && (
        <div
          data-allow-overlap="true"
          style={{
            position: "absolute",
            left: 88,
            top: 290,
            backgroundColor: "rgba(20, 29, 46, 0.90)",
            border: `2px solid ${partBadge.color}`,
            borderRadius: 10,
            padding: "8px 16px",
            pointerEvents: "none",
          }}
        >
          <div style={{ fontFamily: FONT_DISPLAY, fontSize: 25, fontWeight: 700, color: partBadge.color }}>
            {partBadge.text}
          </div>
        </div>
      )}

      {isSplitProof && (
        <>
          <div
            data-allow-overlap="true"
            style={{
              position: "absolute",
              left: 88,
              top: 265,
              backgroundColor: "rgba(20, 29, 46, 0.90)",
              border: `2px solid ${CORAL_DANGER}`,
              borderRadius: 10,
              padding: "8px 16px",
              pointerEvents: "none",
            }}
          >
            <div style={{ fontFamily: FONT_DISPLAY, fontSize: 23, fontWeight: 700, color: "#ff8c82" }}>
              BOLTED GEAR · STALLS DEAD
            </div>
          </div>

          <div
            data-allow-overlap="true"
            style={{
              position: "absolute",
              left: 88,
              top: 840,
              backgroundColor: "rgba(20, 29, 46, 0.90)",
              border: `2px solid ${EMERALD_OK}`,
              borderRadius: 10,
              padding: "8px 16px",
              pointerEvents: "none",
            }}
          >
            <div style={{ fontFamily: FONT_DISPLAY, fontSize: 23, fontWeight: 700, color: EMERALD_OK }}>
              SPRAG CLUTCH · GLIDES FREE
            </div>
          </div>
        </>
      )}

      {activePage && (
        <div
          data-allow-overlap="true"
          style={{
            position: "absolute",
            left: 96,
            right: 165,
            bottom: 435,
            display: "flex",
            justifyContent: "center",
            pointerEvents: "none",
          }}
        >
          <div
            style={{
              fontFamily: FONT_DISPLAY,
              fontSize: 58,
              fontWeight: 700,
              lineHeight: 1.12,
              textAlign: "center",
              color: CREAM_TEXT,
              textShadow: `-3px -3px 0 ${INK_CSS}, 3px -3px 0 ${INK_CSS}, -3px 3px 0 ${INK_CSS}, 3px 3px 0 ${INK_CSS}, 0 6px 16px rgba(10,16,28,0.85)`,
            }}
          >
            {activePage.text}
          </div>
        </div>
      )}
    </AbsoluteFill>
  );
};

export const Root: React.FC = () => {
  const { durationFrames } = getInputProps<{ durationFrames?: number }>();
  return (
    <Composition
      id={manifest.compositionId}
      component={HelicopterSpragMain}
      width={manifest.width}
      height={manifest.height}
      fps={timing.fps}
      durationInFrames={durationFrames ?? timing.frame_count}
    />
  );
};

registerRoot(Root);
