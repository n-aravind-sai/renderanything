// 2D bean-head cartoon cast & effects on the NOINK layer, lit by cardshade.ts.
import * as THREE from "three";
import { Pen, bodyFront, townsfolk, KID, PARENT, fxShadow, fxContact, fxCloud, Outfit, Expr, FrontOpts } from "./toon";
import { FPS, SHOTS, towerState } from "./story";
import { NOINK } from "./ink";
import { cardShade, blobMaterial, CARD_K } from "./cardshade";

type Entry = { cv: HTMLCanvasElement; tex: THREE.CanvasTexture; w: number; h: number };
export type Req = { key: string; w: number; h: number; k: number; draw: (p: Pen) => void; tex?: THREE.CanvasTexture };

const makeEntry = (w: number, h: number): Entry => {
  const cv = document.createElement("canvas");
  cv.width = w;
  cv.height = h;
  const tex = new THREE.CanvasTexture(cv);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = 8;
  return { cv, tex, w, h };
};

export class Pool {
  private live = new Map<string, Entry>();
  private free: Entry[] = [];
  private reqs: Req[] = [];
  req(key: string, w: number, h: number, k: number, draw: (p: Pen) => void) {
    const r: Req = { key: `${w}x${h}|${key}`, w, h, k, draw };
    this.reqs.push(r);
    return r;
  }
  flush() {
    const want = new Map<string, Req[]>();
    for (const r of this.reqs) {
      const l = want.get(r.key);
      if (l) l.push(r);
      else want.set(r.key, [r]);
    }
    for (const [key, e] of this.live) {
      if (!want.has(key)) {
        this.live.delete(key);
        this.free.push(e);
      }
    }
    for (const [key, rs] of want) {
      let e = this.live.get(key);
      if (!e) {
        const r = rs[0];
        const i = this.free.findIndex((x) => x.w === r.w && x.h === r.h);
        e = i >= 0 ? this.free.splice(i, 1)[0] : makeEntry(r.w, r.h);
        const g = e.cv.getContext("2d")!;
        g.setTransform(1, 0, 0, 1, 0, 0);
        g.clearRect(0, 0, e.w, e.h);
        g.setTransform(r.k, 0, 0, r.k, 0, 0);
        r.draw(new Pen(g));
        e.tex.needsUpdate = true;
        this.live.set(key, e);
      }
      for (const r of rs) r.tex = e.tex;
    }
    this.reqs = [];
  }
}

const blank = (() => {
  const c = document.createElement("canvas");
  c.width = c.height = 2;
  return new THREE.CanvasTexture(c);
})();

export const SU = 0.00216;
const BODY = (() => {
  const g = new THREE.PlaneGeometry(600 * SU, 1000 * SU);
  g.translate(0, (975 - 500) * SU, 0);
  return g;
})();
const CARD = new THREE.PlaneGeometry(1, 1);

export class Actor {
  mesh: THREE.Mesh;
  mat: THREE.MeshLambertMaterial;
  dmat: THREE.MeshDepthMaterial;
  r: Req | null = null;
  constructor(parent: THREE.Object3D) {
    this.mat = cardShade(new THREE.MeshLambertMaterial({ map: blank, alphaTest: 0.5, side: THREE.DoubleSide }));
    this.mat.alphaToCoverage = false;
    this.dmat = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking, map: blank, alphaTest: 0.5, side: THREE.DoubleSide });
    this.mesh = new THREE.Mesh(BODY, this.mat);
    this.mesh.customDepthMaterial = this.dmat;
    this.mesh.onBeforeRender = (r) => {
      const rt = r.getRenderTarget();
      CARD_K.uPx.value = (rt ? rt.height : r.domElement.height) / 1920;
    };
    this.mesh.castShadow = false;
    this.mesh.receiveShadow = true;
    this.mesh.visible = false;
    this.mesh.rotation.order = "YXZ";
    this.mesh.renderOrder = 1;
    this.mesh.layers.set(NOINK);
    parent.add(this.mesh);
  }
  bind() {
    const t = this.r?.tex;
    if (t) {
      this.mat.map = t;
      this.dmat.map = t;
    }
  }
}

export class Fx {
  mesh: THREE.Mesh;
  mat: THREE.MeshBasicMaterial;
  soft: THREE.MeshBasicMaterial;
  blob: THREE.MeshBasicMaterial;
  r: Req | null = null;
  constructor(parent: THREE.Object3D) {
    this.mat = new THREE.MeshBasicMaterial({ map: blank, alphaTest: 0.5, side: THREE.DoubleSide });
    this.mat.alphaToCoverage = false;
    this.soft = new THREE.MeshBasicMaterial({ map: blank, transparent: true, depthWrite: false, side: THREE.DoubleSide });
    this.blob = blobMaterial(blank);
    this.mesh = new THREE.Mesh(CARD, this.mat);
    this.mesh.visible = false;
    this.mesh.layers.set(NOINK);
    parent.add(this.mesh);
  }
  use(soft: boolean) {
    this.mesh.material = soft ? this.soft : this.mat;
  }
  bind() {
    const t = this.r?.tex;
    if (!t) return;
    if (this.r!.key.includes("|blob|")) {
      if (t.generateMipmaps) {
        t.generateMipmaps = false;
        t.minFilter = THREE.LinearFilter;
        t.needsUpdate = true;
      }
      this.blob.map = t;
      this.mesh.material = this.blob;
      this.mesh.renderOrder = 0.5;
    } else {
      this.mat.map = t;
      this.soft.map = t;
      this.mesh.renderOrder = 0;
    }
  }
}

export type Place = {
  key: string;
  draw: (p: Pen) => void;
  x: number;
  y: number;
  z: number;
  scale?: number;
  roll?: number;
  size?: [number, number, number];
};

export type FxPlace = {
  key: string;
  cw: number;
  ch: number;
  draw: (p: Pen) => void;
  x: number;
  y: number;
  z: number;
  w: number;
  h: number;
  flat?: boolean;
  rot?: number;
  soft?: boolean;
};

export type Stage = { places: Place[]; fx: FxPlace[] };

const hh = (i: number, s = 0) => {
  const v = Math.sin(i * 127.1 + s * 311.7) * 43758.5453;
  return v - Math.floor(v);
};

const tier = (d: number): [number, number, number] =>
  d < 4 ? [1500, 2500, 2.5] : d < 9 ? [900, 1500, 1.5] : d < 20 ? [480, 800, 0.8] : [240, 400, 0.4];

const FOLK = [0, 1, 2, 3, 4, 5].map((v) => townsfolk(v));
const TOURIST_OUTFITS: Outfit[] = [
  { ...FOLK[0], hat: "cap", cap: "#e2453c" },
  { ...FOLK[1], hat: "hair", hair: "#4a3222" },
  { ...FOLK[2], hat: "cap", cap: "#388e3c" },
  { ...PARENT, hat: "hair", hair: "#2b211b" },
];

const lidAt = (t: number, i: number) => {
  const f = Math.round(t * FPS);
  let s = Math.round(-45 * hh(i, 9));
  for (let n = 0; s <= f && n < 200; n++) {
    const k = f - s;
    if (k >= 0 && k < 4) return [0.5, 1, 1, 0.5][k];
    s += Math.round(24 + 48 * hh(i * 31 + n, 13));
  }
  return 0;
};

const addBlob = (out: Stage, x: number, y: number, z: number, sun: THREE.Vector3, light: "day" | "golden", sc = 1) => {
  const hl = Math.hypot(sun.x, sun.z) || 1;
  const ox = -sun.x / hl;
  const oz = -sun.z / hl;
  const rot = Math.atan2(-ox, -oz);
  if (light === "day") {
    out.fx.push({
      key: "blob|shadow|day",
      cw: 128,
      ch: 256,
      draw: (p) => fxShadow(p, "#696e8c"),
      x: x + ox * 0.55 * sc,
      y: y + 0.02,
      z: z + oz * 0.55 * sc,
      w: 0.72 * sc,
      h: 1.8 * sc,
      flat: true,
      rot,
    });
  }
  out.fx.push({
    key: "blob|contact",
    cw: 128,
    ch: 128,
    draw: (p) => fxContact(p, "#3a3c55"),
    x: x + ox * 0.03 * sc,
    y: y + 0.025,
    z: z + oz * 0.03 * sc,
    w: 0.52 * sc,
    h: 0.4 * sc,
    flat: true,
    rot,
  });
};

const makePerson = (
  camPos: THREE.Vector3,
  camRight: THREE.Vector3,
  sun: THREE.Vector3,
  id: number,
  outfit: Outfit,
  okey: string,
  x: number,
  y: number,
  z: number,
  fo: FrontOpts,
  scale = 1,
  roll = 0,
): Place => {
  const d = camPos.distanceTo(new THREE.Vector3(x, y + 1.2, z)) / scale;
  const [w, h, k] = tier(d);
  const sx = sun.dot(camRight);
  const sy = -sun.y;
  const light = Math.round(Math.atan2(sy, sx) / (Math.PI / 4)) * (Math.PI / 4);
  const seed = ((id * 5 + 3) % 7) + 1;
  const f2: FrontOpts = { ...fo, light, seed };
  const key = `F|${okey}|${JSON.stringify(f2, (_k, v) => (typeof v === "number" ? Math.round(v * 100) / 100 : v))}`;
  return {
    key,
    x,
    y,
    z,
    scale,
    roll,
    size: [w, h, k],
    draw: (p) => bodyFront(p, outfit, f2),
  };
};

/** Draws wind streak cards on NOINK layer during typhoon */
const fxWind = (p: Pen, seed: number) => {
  const g = p.g;
  g.strokeStyle = "rgba(235, 246, 255, 0.78)";
  g.lineCap = "round";
  for (let i = 0; i < 4; i++) {
    const y = 30 + i * 32 + ((seed * 17 + i * 29) % 15);
    g.lineWidth = 5 + (i % 2) * 3;
    g.beginPath();
    g.moveTo(20, y);
    g.quadraticCurveTo(180, y - 10, 340, y + 4);
    g.stroke();
  }
};

export function stageCast(
  shotId: number,
  f: number,
  camPos: THREE.Vector3,
  camRight: THREE.Vector3,
  sun: THREE.Vector3,
  bayWorldMat?: THREE.Matrix4,
): Stage {
  const out: Stage = { places: [], fx: [] };
  const s = SHOTS[shotId - 1];
  const t = f / FPS;
  const phys = towerState(f);

  // Soft clouds in background sky
  for (let c = 0; c < 4; c++) {
    const cx = -35 + c * 26 + ((t * (1.2 + c * 0.2)) % 12);
    out.fx.push({
      key: `cloud|${c}`,
      cw: 600,
      ch: 300,
      draw: (p) => fxCloud(p, c + 1),
      x: cx,
      y: 72 + (c % 2) * 14,
      z: -60 - c * 15,
      w: 28,
      h: 14,
      soft: true,
    });
  }

  // Shot 1 & Shot 2: Plaza pedestrians looking up / bracing against storm
  if (shotId === 1 || shotId === 2) {
    const plazaPos: [number, number, number][] = [
      [-4.2, 0, 16.5],
      [-1.8, 0, 17.8],
      [0.4, 0, 15.8],
      [2.5, 0, 17.2],
      [4.4, 0, 15.6],
    ];
    plazaPos.forEach(([px, py, pz], i) => {
      const expr: Expr = shotId === 1 ? (i % 2 === 0 ? "shock" : "smile") : (i % 2 === 0 ? "shock" : "nervous");
      const tilt = shotId === 2 ? -10 - 4 * Math.sin(t * 7 + i) : 0;
      const headTilt = shotId === 1 ? -14 : 6;
      const wave = shotId === 1 && i === 1 ? 0.5 + 0.5 * Math.sin(t * 4) : undefined;
      out.places.push(
        makePerson(
          camPos,
          camRight,
          sun,
          i,
          TOURIST_OUTFITS[i % TOURIST_OUTFITS.length],
          `plaza${i % 4}`,
          px,
          py,
          pz,
          { mode: "stand", expr, look: 0, blink: lidAt(t, i), headTilt, tilt, wave },
          1,
        ),
      );
      addBlob(out, px, py, pz, sun, s.light, 1);
    });
  }

  // Shot 2: Storm wind streaks whipping past Taipei 101
  if (shotId === 2) {
    for (let w = 0; w < 5; w++) {
      const wy = 24 + w * 13;
      const wx = (((t * 28 + w * 19) % 70) - 35);
      out.fx.push({
        key: `wind|${w}`,
        cw: 360,
        ch: 160,
        draw: (p) => fxWind(p, w),
        x: wx,
        y: wy,
        z: 14 + (w % 3) * 4,
        w: 14,
        h: 6,
        soft: true,
      });
    }
  }

  // Shot 3: Skateboarder on the observation deck demonstrating balancing counterweight!
  if (shotId === 3) {
    const skateX = phys.skateTilt * 2.2;
    const leanDeg = -phys.skateTilt * 52; // leans opposite to stay upright!
    const wp = new THREE.Vector3(skateX, 2.34, 3.2);
    const bp = new THREE.Vector3(skateX, 2.08, 3.2);
    if (bayWorldMat) {
      wp.applyMatrix4(bayWorldMat);
      bp.applyMatrix4(bayWorldMat);
    } else {
      wp.y += 48;
      bp.y += 48;
    }
    out.places.push(
      makePerson(
        camPos,
        camRight,
        sun,
        99,
        KID,
        "skateKid",
        wp.x,
        wp.y,
        wp.z,
        { mode: "stand", expr: "grin", look: 0, blink: lidAt(t, 99), tilt: leanDeg, wave: 0.4 * Math.sin(t * 4) },
        0.92,
      ),
    );
    addBlob(out, bp.x, bp.y, bp.z, sun, s.light, 0.85);
  }

  // Shot 4: Smiling tourists admiring the golden damper sphere on the 88F observation deck
  if (shotId === 4) {
    const tourists: [number, number, Outfit, string, Expr, number][] = [
      [-2.6, 3.8, TOURIST_OUTFITS[0], "t0", "smile", 0.3],
      [-0.9, 4.1, TOURIST_OUTFITS[1], "t1", "grin", 0.0],
      [0.9, 4.0, KID, "tkid", "laugh", 0.7],
      [2.5, 3.7, TOURIST_OUTFITS[3], "t3", "relief", -0.2],
    ];
    tourists.forEach(([tx, tz, outfit, okey, expr, waveVal], i) => {
      const wp = new THREE.Vector3(tx, 2.08, tz);
      if (bayWorldMat) wp.applyMatrix4(bayWorldMat);
      else wp.y += 48;
      out.places.push(
        makePerson(
          camPos,
          camRight,
          sun,
          20 + i,
          outfit,
          okey,
          wp.x,
          wp.y,
          wp.z,
          {
            mode: "stand",
            expr,
            look: 0,
            blink: lidAt(t, 20 + i),
            headTilt: -8,
            wave: waveVal > 0 ? waveVal * Math.sin(t * 5 + i) : undefined,
          },
          0.95,
        ),
      );
      addBlob(out, wp.x, wp.y, wp.z, sun, s.light, 0.9);
    });
  }

  return out;
}
