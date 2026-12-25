// Builds the interactive isometric Anatomy rig for Track D: Taipei 101 88F Tuned Mass Damper.
// Supports --light for light theme, --audit for geometry/depth verification, and --video for 1080x1920 capture framing.
import { writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import * as k from "file:///C:/Users/aravi/.gemini/config/skills/anatomy/kit/iso-kit.mjs";
import * as G from "file:///C:/Users/aravi/.gemini/config/skills/anatomy/kit/lathe.mjs";
import { tubePieces, tubeSvg } from "file:///C:/Users/aravi/.gemini/config/skills/anatomy/kit/tube.mjs";
import * as A from "file:///C:/Users/aravi/.gemini/config/skills/anatomy/kit/audit.mjs";
import { kitScript } from "file:///C:/Users/aravi/.gemini/config/skills/anatomy/scripts/inline-kit.mjs";

const HERE = dirname(fileURLToPath(import.meta.url));
const THEME = process.argv.includes("--light") ? "light" : "dark";
const VIDEO_MODE = process.argv.includes("--video");

const WIDTH = 620;
const HEIGHT = VIDEO_MODE ? 780 : 660;
const AZIMUTH = 38;
const ELEVATION = 27;

// World dimensions (z up, ~1 unit = 0.072 m)
const PLATE = { x: -136, y: -116, w: 272, d: 232, r: 10 };
const PLATE_H = 16;
const FOOT_H = 7;

const COL_R = 5.4;
const COL_POS = [
  [-114, -92],
  [-114, 52],
  [48, -92],
];
const GANTRY_Z = 152;
const GANTRY_H = 14;
const HUB_Z = 142;

const BALL_C = [0, 0, 82];
const BALL_R = 35;

const DIAL_C = [98, 78];
const DIAL_R = 20;
const DIAL_Z = 14;
const DIAL_H = 10;
const DIAL_TOP = DIAL_Z + DIAL_H;

const KNOB_C = [62, 92];

const CORNERS_4 = [
  [-1, -1],
  [1, -1],
  [-1, 1],
  [1, 1],
];

const P = k.fitProjection(
  [
    ...k.boxCorners(PLATE, -PLATE_H - FOOT_H, 0),
    [-124, -102, GANTRY_Z + GANTRY_H + 14],
    [60, 60, GANTRY_Z + GANTRY_H + 14],
    [136, 116, DIAL_TOP + 6],
  ],
  WIDTH,
  HEIGHT,
  { pad: VIDEO_MODE ? 14 : 28, azimuth: AZIMUTH, elevation: ELEVATION },
);

const at = (pt) => k.iso(pt, P);
const S = (paths, style) => k.solidSvg(paths, style);
const Ln = (d, style) => k.lineSvg(d, style);
const D = (pts, style) => k.dotsSvg(pts, style);
const byDepth = (pts, z = 0) => [...pts].sort((a, b) => k.depthOf([a[0], a[1], z], P) - k.depthOf([b[0], b[1], z], P));

const R = A.recorder(P);

// ---------------- Static Assembly Builders ----------------

function buildBase() {
  const out = [`<path class="iso-halo" d="${k.haloOf(PLATE, -PLATE_H - FOOT_H, PLATE_H, P)}"/>`];
  const baseShapes = [];
  for (const [fx, fy] of byDepth(k.corners(PLATE, 22))) {
    out.push(S(k.cylinder(fx, fy, 9, -PLATE_H - FOOT_H, 2.0, P, 28), { tone: "lo" }));
    out.push(S(k.cylinder(fx, fy, 6.8, -PLATE_H - FOOT_H + 2.0, FOOT_H - 2.0, P, 28), { tone: "mid" }));
    baseShapes.push(R.solid(A.cylinder(fx, fy, 9, -PLATE_H - FOOT_H, FOOT_H, { name: "stand.foot", ground: true })));
  }
  out.push(S(k.slabOf(PLATE, -PLATE_H, PLATE_H, P, 10, 1.6), { tone: "mid" }));
  baseShapes.push(R.solid(A.slab(PLATE, -PLATE_H, PLATE_H, { name: "stand.deck", ground: true }, 10)));

  out.push(Ln(k.planOutline(k.insetPlan(PLATE, 6), 0, P, 10), { tone: "lo" }));
  const bolts = k.corners(PLATE, 12);
  out.push(Ln(bolts.map(([x, y]) => k.ring(x, y, 2.4, 0, P, 16)).join(""), { tone: "lo" }));
  out.push(D(bolts.map(([x, y]) => at([x, y, 0])), { size: 0.5 }));

  // Central catch bumper pad under sphere
  out.push(S(k.cylinder(0, 0, 32, 0, 2.2, P, 48, 0.5), { tone: "lo" }));
  out.push(S(k.cylinder(0, 0, 24, 2.2, 2.6, P, 44, 0.4), { tone: "mid" }));
  out.push(Ln(k.ring(0, 0, 20, 4.8, P, 40), { tone: "faint" }));
  baseShapes.push(R.solid(A.cylinder(0, 0, 32, 0, 4.8, { name: "stand.bumper", ground: true })));

  // Front sway-deflection ruler strip (centered along x = -54..48, clear of knob at x=62)
  const strip = { x: -54, y: 86, w: 102, d: 10, r: 1.5 };
  out.push(S(k.slabOf(strip, 0, 0.9, P, 3), { tone: "lo" }));
  baseShapes.push(R.solid(A.slab(strip, 0, 0.9, { name: "stand.ruler", ground: true }, 3)));
  const ticks = k.topTicks(strip.x + 4, strip.x + strip.w - 4, 4, 5, strip.y + 0.5, 0.9, [2.2, 4.2], P);
  out.push(Ln(ticks.minor, { tone: "lo" }), Ln(ticks.major, { tone: "mid" }));
  out.push(Ln(k.lineOnTop([0, strip.y], [0, strip.y + strip.d], 0.9, P), { tone: "hi" }));
  out.push(D([at([strip.x + 2, strip.y + 5, 0.9]), at([strip.x + strip.w - 2, strip.y + 5, 0.9])], { size: 0.45 }));

  // Lower guide rail track feeding the mechanical deflection indicator shoe
  const guideRail = { x: -48, y: 74, w: 96, d: 4, r: 1 };
  out.push(S(k.slabOf(guideRail, 0, 1.4, P, 3), { tone: "mid" }));
  baseShapes.push(R.solid(A.slab(guideRail, 0, 1.4, { name: "stand.guideRail", ground: true }, 3)));

  // Front-left spec plate with 3 rule lines (free: true) + rivets + FaceText
  const tag = { x: -124, y: 74, w: 46, d: 28, r: 2 };
  out.push(S(k.slabOf(tag, 0, 1.2, P, 4), { tone: "lo", crease: "none" }));
  baseShapes.push(R.solid(A.slab(tag, 0, 1.2, { name: "stand.label", ground: true }, 4)));
  out.push(Ln(k.planOutline(k.insetPlan(tag, 2.2), 1.2, P, 3), { tone: "faint" }));
  out.push(D([at([tag.x + 4, tag.y + 4, 1.2]), at([tag.x + tag.w - 4, tag.y + tag.d - 4, 1.2])], { size: 0.4 }));
  out.push(k.faceTextSvg(k.topMatrix([tag.x + tag.w / 2, tag.y + 8.5], 1.2, P, "x"), "88F · 728T", { size: 3.1, tone: "mid", anchor: "middle" }));
  for (const [idx, len] of [28, 22, 16].entries()) {
    const ry = tag.y + 14 + idx * 3.8;
    out.push(Ln(k.lineOnTop([tag.x + 6, ry], [tag.x + 6 + len, ry], 1.2, P), { tone: "lo", free: true }));
  }

  R.put({
    piece: "stand",
    at: [0, 0, -20],
    svg: out.join(""),
    shapes: baseShapes,
  });

  // Separate foreground-depth item for dial pedestal, housing & load knob so it sorts cleanly in front of dampers!
  const dialOut = [];
  const dialShapes = [];
  const ped = { x: 74, y: 54, w: 50, d: 50, r: 4 };
  dialOut.push(S(k.slabOf(ped, 0, 9, P, 5, 0.8), { tone: "mid" }));
  dialShapes.push(R.solid(A.slab(ped, 0, 9, { name: "dial.pedestal", ground: true }, 5)));
  dialOut.push(Ln(k.planOutline(k.insetPlan(ped, 3), 9, P, 4), { tone: "faint" }));
  dialOut.push(D(k.corners(ped, 5).map(([x, y]) => at([x, y, 9])), { size: 0.45 }));

  dialOut.push(S(k.cylinder(DIAL_C[0], DIAL_C[1], 10, 9, 5, P, 32), { tone: "lo" }));
  dialOut.push(S(k.cylinder(DIAL_C[0], DIAL_C[1], DIAL_R, DIAL_Z, DIAL_H, P, 64, 0.8), { tone: "hi", crease: "lo" }));
  dialShapes.push(R.solid(A.cylinder(DIAL_C[0], DIAL_C[1], DIAL_R, 9, DIAL_TOP - 9, { name: "dial.housing", ground: true })));
  dialOut.push(Ln(k.knurl(DIAL_C[0], DIAL_C[1], DIAL_R, DIAL_TOP - 3.2, DIAL_TOP, 72, P, 0.3), { tone: "lo" }));
  dialOut.push(Ln(k.sideArc(DIAL_C[0], DIAL_C[1], DIAL_R, DIAL_TOP - 3.2, P, 40), { tone: "faint" }));
  dialOut.push(Ln(k.ring(DIAL_C[0], DIAL_C[1], DIAL_R - 2.2, DIAL_TOP, P, 64), { tone: "lo" }));
  const dticks = k.radialTicks(DIAL_C[0], DIAL_C[1], DIAL_R - 3, 48, 4, DIAL_TOP, [1.4, 3.0], P, -Math.PI * 0.75, Math.PI * 1.5);
  dialOut.push(Ln(dticks.minor, { tone: "lo" }), Ln(dticks.major, { tone: "mid" }));
  dialOut.push(Ln(k.ring(DIAL_C[0], DIAL_C[1], 1.8, DIAL_TOP, P, 16), { tone: "mid" }));
  dialOut.push(k.faceTextSvg(k.topMatrix([DIAL_C[0], DIAL_C[1] + 8.5], DIAL_TOP, P, "x"), "MPH", { size: 2.6, tone: "lo", anchor: "middle" }));

  // Wind adjuster knob
  dialOut.push(S(k.cylinder(KNOB_C[0], KNOB_C[1], 7.5, 0, 5.5, P, 32, 0.5), { tone: "mid" }));
  dialShapes.push(R.solid(A.cylinder(KNOB_C[0], KNOB_C[1], 7.5, 0, 5.5, { name: "dial.knob", ground: true })));
  dialOut.push(Ln(k.knurl(KNOB_C[0], KNOB_C[1], 7.5, 1.0, 5.5, 28, P), { tone: "lo" }));
  dialOut.push(D([at([KNOB_C[0], KNOB_C[1], 5.5])], { size: 0.5, tone: "hi" }));

  R.put({
    piece: "dial",
    at: [DIAL_C[0], DIAL_C[1], 10],
    svg: dialOut.join(""),
    shapes: dialShapes,
  });
}

function buildGantry() {
  // 3 rear/side mounting shoes + tall steel columns (front-right completely cutaway!)
  for (const [idx, [cx, cy]] of byDepth(COL_POS).entries()) {
    const shoe = { x: cx - 10, y: cy - 10, w: 20, d: 20, r: 3 };
    const shoeSvg = [
      S(k.slabOf(shoe, 0, 5, P, 4, 0.5), { tone: "mid" }),
      D(k.corners(shoe, 3.2).map(([x, y]) => at([x, y, 5])), { size: 0.45 }),
    ].join("");
    R.put({
      piece: "gantry",
      at: [cx, cy, 2.5],
      svg: shoeSvg,
      shapes: [R.solid(A.slab(shoe, 0, 5, { name: `gantry.shoe#${idx}` }, 4))],
    });

    const colSvg = [
      S(k.cylinder(cx, cy, COL_R, 5, GANTRY_Z - 5, P, 28), { tone: "mid", crease: "none" }),
      Ln([50, 100].map((z) => k.sideArc(cx, cy, COL_R, z, P, 16)).join(""), { tone: "faint" }),
    ].join("");
    R.put({
      piece: "gantry",
      at: [cx, cy, 78],
      svg: colSvg,
      shapes: [R.solid(A.cylinder(cx, cy, COL_R, 5, GANTRY_Z - 5, { name: `gantry.col#${idx}` }))],
    });
  }

  // Upper rear girder + cantilevered T-yoke collar over sphere (flush butt joints: zero sunk overlaps)
  const beams = [
    { name: "gantry.rearY", plan: { x: -124, y: -102, w: 20, d: 164, r: 4 } },
    { name: "gantry.rearX", plan: { x: -104, y: -102, w: 162, d: 20, r: 4 } },
    { name: "gantry.armX", plan: { x: -104, y: -14, w: 70, d: 28, r: 4 } },
    { name: "gantry.collar", plan: { x: -34, y: -34, w: 68, d: 68, r: 6 } },
  ];
  for (const b of beams) {
    const cx = b.plan.x + b.plan.w / 2;
    const cy = b.plan.y + b.plan.d / 2;
    const svg = [
      S(k.slabOf(b.plan, GANTRY_Z, GANTRY_H, P, 5, 1.0), { tone: "mid" }),
      Ln(k.planOutline(k.insetPlan(b.plan, 3), GANTRY_Z + GANTRY_H, P, 4), { tone: "faint" }),
      D(k.corners(b.plan, 5).map(([x, y]) => at([x, y, GANTRY_Z + GANTRY_H])), { size: 0.45 }),
    ].join("");
    R.put({
      piece: "gantry",
      at: [cx, cy, GANTRY_Z + GANTRY_H / 2],
      svg,
      shapes: [R.solid(A.slab(b.plan, GANTRY_Z, GANTRY_H, { name: b.name }, 5))],
    });
  }

  // Lower suspension collar plate under beam + 4 upper clevis bosses at (±22, ±22, z=142..152)
  const hubPlan = { x: -30, y: -30, w: 60, d: 60, r: 5 };
  R.put({
    piece: "gantry",
    at: [0, 0, 147],
    svg: S(k.slabOf(hubPlan, HUB_Z, GANTRY_Z - HUB_Z, P, 4, 0.6), { tone: "lo" }),
    shapes: [R.solid(A.slab(hubPlan, HUB_Z, GANTRY_Z - HUB_Z, { name: "gantry.hubPlate" }, 4))],
  });

  // Top roof-flex indicator strip mounted on top of collar beam (showing building sway!)
  const flexBase = { x: -26, y: -10, w: 52, d: 20, r: 3 };
  const flexSvg = [
    S(k.slabOf(flexBase, GANTRY_Z + GANTRY_H, 4, P, 4, 0.5), { tone: "lo" }),
    Ln(
      k.topTicks(flexBase.x + 6, flexBase.x + flexBase.w - 6, 4, 4, flexBase.y + 0.5, GANTRY_Z + GANTRY_H + 4, [2.2, 3.8], P).minor,
      { tone: "mid" },
    ),
    Ln(k.lineOnTop([0, flexBase.y], [0, flexBase.y + flexBase.d], GANTRY_Z + GANTRY_H + 4, P), { tone: "hi" }),
  ].join("");
  R.put({
    piece: "gantry",
    at: [0, 0, GANTRY_Z + GANTRY_H + 2],
    svg: flexSvg,
    shapes: [R.solid(A.slab(flexBase, GANTRY_Z + GANTRY_H, 4, { name: "gantry.flexScale" }, 4))],
  });
}

// Floor perimeter anchor mounts for 4 viscous hydraulic dampers (clear of pedestal & spec plate)
const DAMPER_BASE = CORNERS_4.map(([sx, sy]) => [sx * 58, sy * 52, 0]);
const DAMPER_SPHERE_OFFSET = CORNERS_4.map(([sx, sy]) => [sx * 20, sy * 20, -28]);
const CABLE_TOP = CORNERS_4.map(([sx, sy]) => [sx * 22, sy * 22, HUB_Z]);
const CABLE_SPHERE_OFFSET = CORNERS_4.map(([sx, sy]) => [sx * 12, sy * 12, 36]);

function buildDampersAndCablesStatic() {
  // Floor clevis anchor blocks (static)
  DAMPER_BASE.forEach(([bx, by], idx) => {
    const shoe = { x: bx - 7, y: by - 7, w: 14, d: 14, r: 2.5 };
    const svg = [
      S(k.slabOf(shoe, 0, 7, P, 3, 0.5), { tone: "mid" }),
      D([at([bx - 4, by - 4, 7]), at([bx + 4, by + 4, 7])], { size: 0.4 }),
    ].join("");
    R.put({
      piece: "dampers",
      at: [bx, by, 3.5],
      svg,
      shapes: [R.solid(A.slab(shoe, 0, 7, { name: `damper.anchor#${idx}` }, 3))],
    });
  });

  // Static audit representation of the 4 suspension cables (vertical port leads keep rims horizontal & flush!)
  for (let i = 0; i < 4; i++) {
    const pTop = CABLE_TOP[i];
    const pBot = [BALL_C[0] + CABLE_SPHERE_OFFSET[i][0], BALL_C[1] + CABLE_SPHERE_OFFSET[i][1], BALL_C[2] + CABLE_SPHERE_OFFSET[i][2]];
    const routePts = G.fillet(
      [pTop, [pTop[0], pTop[1], pTop[2] - 4], [pBot[0], pBot[1], pBot[2] + 4], pBot],
      3.5,
      6,
      { P, tube: 1.15 },
    );
    const pieces = tubePieces(routePts, 1.15, P, { maxLength: 36, caps: true });
    const routeName = `cable.${i}`;
    R.route(routeName, routePts, 1.15, { piece: "cables" });
    pieces.forEach((piece, cIdx) => {
      R.put({
        piece: "cables",
        at: piece.mid,
        svg: tubeSvg(piece, { tone: "hi" }),
        shapes: [A.tube(piece.points, 1.15, { name: `cable.${i}#${cIdx}` })],
        route: routeName,
        chunk: cIdx,
      });
    });
  }
}

function buildSphereSvgStatic() {
  // Note: sphere + collars + lower pointer rendered inside moving <g data-part="sphere">
  const out = [];
  // Lower yoke ring (visible underside damper ring)
  out.push(S(k.cylinder(BALL_C[0], BALL_C[1], 24, BALL_C[2] - 32, 6, P, 48, 0.5), { tone: "mid" }));
  // Main 728-ton sphere via G.sphereOf smooth surface
  const sp = G.sphereOf(BALL_C, BALL_R, P, { steps: 64 });
  out.push(S(sp, { tone: "hi" }));
  // Closed horizontal laminated steel plate seams clipped cleanly inside sphere silhouette
  out.push(`<clipPath id="sphere-clip"><path d="${sp.outline}"/></clipPath>`);
  out.push(`<g clip-path="url(#sphere-clip)">`);
  for (const dz of [-18, -9, 0, 9, 18]) {
    const rAt = Math.sqrt(BALL_R * BALL_R - dz * dz);
    out.push(Ln(k.onTop(k.circleRing(BALL_C[0], BALL_C[1], rAt, 56), BALL_C[2] + dz, P, true), { tone: "lo" }));
  }
  out.push(`</g>`);
  // Top suspension hub collar on sphere crown
  out.push(S(k.cylinder(BALL_C[0], BALL_C[1], 18, BALL_C[2] + 30, 6, P, 44, 0.5), { tone: "mid" }));
  out.push(Ln(k.ring(BALL_C[0], BALL_C[1], 14, BALL_C[2] + 36, P, 36), { tone: "lo" }));
  out.push(D(CORNERS_4.map(([sx, sy]) => at([sx * 12, sy * 12, BALL_C[2] + 36])), { size: 0.55, tone: "hi" }));
  return out.join("");
}

// Assemble static R items cleanly through A.settle for true depth order
buildBase();
buildGantry();
buildDampersAndCablesStatic();

// Record sphere + top/bottom collar solids for audit (seated cleanly onto sphere)
R.put({
  piece: "sphere",
  at: BALL_C,
  svg: "", // rendered in dedicated moving SVG layer after back cables & dampers
  shapes: [
    R.solid(A.ball(BALL_C, BALL_R, { name: "damper.sphere", owner: "damper.sphere" })),
    R.solid(A.cylinder(BALL_C[0], BALL_C[1], 18, BALL_C[2] + 30, 6, { name: "damper.collar", owner: "damper.sphere" })),
    R.solid(A.cylinder(BALL_C[0], BALL_C[1], 24, BALL_C[2] - 32, 6, { name: "damper.yoke", owner: "damper.sphere" })),
  ],
});

A.settle(R, P);
R.items.sort((a, b) => a.key - b.key);
A.auditOrExit(R, P, { crowd: [] });

// Partition sorted static items around sphere depth so back cables hide behind sphere cleanly
const sphereDepth = k.depthOf(BALL_C, P);
const backItems = R.items.filter((it) => it.piece !== "cables" && it.piece !== "sphere");
const gantryTop = backItems.filter((it) => it.key >= sphereDepth);
const baseAndBackGantry = backItems.filter((it) => it.key < sphereDepth);

const sphereSvg = buildSphereSvgStatic();
const dialNeedleAt = (mph) => {
  const frac = Math.max(0, Math.min(1, mph / 120));
  const angle = -Math.PI * 0.75 + frac * Math.PI * 1.5;
  const [x, y] = DIAL_C;
  return k.lineOnTop(
    [x - Math.sin(angle) * 3.5, y + Math.cos(angle) * 3.5],
    [x + Math.sin(angle) * (DIAL_R - 4.2), y - Math.cos(angle) * (DIAL_R - 4.2)],
    DIAL_TOP + 0.3,
    P,
  );
};

const GANTRY_TOP = GANTRY_Z + GANTRY_H;
const flexNeedleAt = (swayX) =>
  k.lineOnTop([swayX, -10], [swayX, 10], GANTRY_TOP + 4.4, P);

// Dynamic live script driven both interactively AND deterministically via window.__trackDSetTime(t)
const live = `
const P = ${JSON.stringify(P)};
const BALL_C = ${JSON.stringify(BALL_C)};
const DIAL_C = ${JSON.stringify(DIAL_C)};
const DIAL_R = ${DIAL_R}, DIAL_TOP = ${DIAL_TOP};
const GANTRY_TOP = ${GANTRY_Z + GANTRY_H};
const DAMPER_BASE = ${JSON.stringify(DAMPER_BASE)};
const DAMPER_SPHERE_OFFSET = ${JSON.stringify(DAMPER_SPHERE_OFFSET)};
const CABLE_TOP = ${JSON.stringify(CABLE_TOP)};
const CABLE_SPHERE_OFFSET = ${JSON.stringify(CABLE_SPHERE_OFFSET)};

const stage = document.querySelector(".iso-stage");
const svg = stage.querySelector("svg");
const sphereGroup = svg.querySelector('[data-part="sphere"]');
const cablesBack = svg.querySelector('[data-part="cables-back"]');
const cablesFront = svg.querySelector('[data-part="cables-front"]');
const dampersGroup = svg.querySelector('[data-part="dampers"]');
const pointerTip = svg.querySelector('[data-part="sway-pointer"]');
const dialNeedle = svg.querySelector('[data-part="dial-needle"]');
const flexNeedle = svg.querySelector('[data-part="flex-needle"]');
const readout = document.querySelector("[data-readout]");

const dialNeedleAt = ${dialNeedleAt.toString().replace(/k\.lineOnTop/g, "lineOnTop")};
const flexNeedleAt = ${flexNeedleAt.toString().replace(/k\.lineOnTop/g, "lineOnTop")};

function tubeSeg(a, b, r, lit) {
  const sa = iso(a, P), sb = iso(b, P);
  const sdx = sb[0] - sa[0], sdy = sb[1] - sa[1];
  const sl = Math.hypot(sdx, sdy) || 1;
  const nx = (-sdy / sl) * r * P.scale;
  const ny = (sdx / sl) * r * P.scale;
  const p1 = [sa[0] + nx, sa[1] + ny];
  const p2 = [sb[0] + nx, sb[1] + ny];
  const p3 = [sb[0] - nx, sb[1] - ny];
  const p4 = [sa[0] - nx, sa[1] - ny];
  const dBody = \`M \${p1[0].toFixed(1)} \${p1[1].toFixed(1)} L \${p2[0].toFixed(1)} \${p2[1].toFixed(1)} L \${p3[0].toFixed(1)} \${p3[1].toFixed(1)} L \${p4[0].toFixed(1)} \${p4[1].toFixed(1)} Z\`;
  const dEdges = \`M \${p1[0].toFixed(1)} \${p1[1].toFixed(1)} L \${p2[0].toFixed(1)} \${p2[1].toFixed(1)} M \${p3[0].toFixed(1)} \${p3[1].toFixed(1)} L \${p4[0].toFixed(1)} \${p4[1].toFixed(1)}\`;
  const strokeTone = lit ? "lit" : "hi";
  const bodyClass = lit ? "tb-shine" : "tb-body";
  return \`<g class="tb"><path class="\${bodyClass}" d="\${dBody}"/><path class="iso-line tb-edge" data-tone="\${strokeTone}" d="\${dEdges}" style="stroke-width:\${lit ? 1.0 : 0.7}"/></g>\`;
}

// 20-second Taipei 101 physical timeline synced to the 20.000s narration & mix
function physicsAt(t) {
  let windMph = 18;
  let sway = 0;
  let label = "idle";
  if (t < 4.4) {
    // Shot 1 (0..4.4s): Hook — teaser gentle sway inside 88F rig
    windMph = 24 + 8 * Math.sin(t * 2.1);
    sway = 5.5 * Math.sin(t * 2.3);
    label = "728 t damper";
  } else if (t < 10.25) {
    // Shot 2 (4.4..10.25s): 2015 Typhoon Soudelor hits 105 mph!
    const u = Math.min(1, Math.max(0, (t - 4.4) / 1.8));
    const s = u * u * (3 - 2 * u);
    windMph = 24 + s * 81 + 4 * Math.sin(t * 5.2);
    sway = s * 14.5 * Math.sin((t - 4.4) * 2.2);
    label = "typhoon";
  } else if (t < 14.65) {
    // Shot 3 (10.25..14.65s): Counter-phase swing demonstration
    windMph = 96 - 10 * ((t - 10.25) / 4.4);
    sway = 14.0 * Math.sin((t - 10.25) * 2.1 + 0.4);
    label = "counter-swing";
  } else {
    // Shot 4 (14.65..20.0s): Peak 3.3 ft record -> 40% reduction -> calm payoff
    const d = Math.min(1, Math.max(0, (t - 14.65) / 4.6));
    const decay = 1 - d * d * (3 - 2 * d) * 0.85;
    windMph = 86 * decay + 12 * (1 - decay);
    sway = 14.2 * decay * Math.sin((t - 14.65) * 1.9);
    label = d > 0.55 ? "-40% sway" : "3.3 ft swing";
  }
  const ballX = -sway; // counter-phase to roof flex!
  const ballZ = 0.08 * ballX * ballX; // subtle pendulum arc lift
  return { windMph, roofX: sway * 0.9, ballX, ballZ, label };
}

function renderAt(t) {
  const { windMph, roofX, ballX, ballZ, label } = physicsAt(t);
  const bx = BALL_C[0] + ballX, by = BALL_C[1], bz = BALL_C[2] + ballZ;

  // Move 728-ton sphere group
  sphereGroup.setAttribute("transform", translateAlong(P, [ballX, 0, ballZ]));

  // Move deflection carriage shoe on guide rail & short pointer needle onto front ruler
  const shoe = svg.querySelector('[data-part="deflect-shoe"]');
  if (shoe) shoe.setAttribute("transform", translateAlong(P, [ballX, 0, 0]));
  const pTop = iso([bx, 79, 2.8], P);
  const pBot = iso([bx, 86, 1.2], P);
  pointerTip.setAttribute("d", \`M \${pTop[0].toFixed(1)} \${pTop[1].toFixed(1)} L \${pBot[0].toFixed(1)} \${pBot[1].toFixed(1)}\`);

  // Redraw 4 suspension cables (split rear vs front around sphere depth)
  let backC = "", frontC = "";
  for (let i = 0; i < 4; i++) {
    const a = CABLE_TOP[i];
    const b = [bx + CABLE_SPHERE_OFFSET[i][0], by + CABLE_SPHERE_OFFSET[i][1], bz + CABLE_SPHERE_OFFSET[i][2]];
    const svgC = tubeSeg(a, b, 1.15, false);
    if (i < 2) backC += svgC; else frontC += svgC;
  }
  cablesBack.innerHTML = backC;
  cablesFront.innerHTML = frontC;

  // Redraw 4 hydraulic damper barrels + lit sliding piston rods
  let dampHtml = "";
  for (let i = 0; i < 4; i++) {
    const base = [DAMPER_BASE[i][0], DAMPER_BASE[i][1], 5.5];
    const lug = [bx + DAMPER_SPHERE_OFFSET[i][0], by + DAMPER_SPHERE_OFFSET[i][1], bz + DAMPER_SPHERE_OFFSET[i][2]];
    const mid = [base[0] + (lug[0] - base[0]) * 0.45, base[1] + (lug[1] - base[1]) * 0.45, base[2] + (lug[2] - base[2]) * 0.45];
    dampHtml += tubeSeg(base, mid, 2.5, false); // barrel
    dampHtml += tubeSeg(mid, lug, 1.15, true);  // lit sliding piston rod!
  }
  dampersGroup.innerHTML = dampHtml;

  // Dial needle & roof flex pointer
  dialNeedle.setAttribute("d", dialNeedleAt(windMph));
  flexNeedle.setAttribute("d", flexNeedleAt(roofX));

  const ft = Math.abs(ballX * (3.3 / 14.5)).toFixed(1);
  const txt = \`\${label} · wind \${Math.round(windMph)} mph · swing \${ft} ft\`;
  if (readout.textContent !== txt) readout.textContent = txt;
}

let tClock = 0, manual = false, last = 0;
function loop(now) {
  const dt = last ? Math.min((now - last) / 1000, 0.05) : 1 / 60;
  last = now;
  if (!manual) {
    tClock = (tClock + dt) % 20.0;
    renderAt(tClock);
  }
  requestAnimationFrame(loop);
}

// Deterministic external hook for crisp 30fps video capture
window.__trackDSetTime = (t) => {
  manual = true;
  renderAt(t);
};

stage.addEventListener("pointermove", (e) => {
  const r = svg.getBoundingClientRect();
  const f = Math.min(1, Math.max(0, (e.clientX - r.left) / r.width));
  manual = true;
  renderAt(f * 20.0);
});
stage.addEventListener("pointerleave", () => { manual = false; });

renderAt(0);
if (!matchMedia("(prefers-reduced-motion: reduce)").matches) {
  requestAnimationFrame(loop);
}
`;

// Initial resting snapshot paths for SVG validation (so lines.mjs sees clean initial geometry)
const shoeBlock = S(k.slabOf({ x: -5, y: 73, w: 10, d: 6, r: 1.5 }, 1.4, 2.2, P, 3, 0.4), { tone: "hi", lit: true });
const initNeedles = [
  `<g data-part="deflect-shoe">${shoeBlock}</g>`,
  `<path data-part="sway-pointer" class="iso-line" data-tone="lit" data-free="end" d="M ${at([0, 79, 2.8]).join(" ")} L ${at([0, 86, 1.2]).join(" ")}" style="stroke-width:1.4"/>`,
  `<path data-part="dial-needle" class="iso-line" data-tone="lit" data-free="start" d="${dialNeedleAt(18)}" style="stroke-width:1.15"/>`,
  `<path data-part="flex-needle" class="iso-line" data-tone="lit" data-free="true" d="${flexNeedleAt(0)}" style="stroke-width:1.5"/>`,
].join("");

const svg = k.figureSvg({
  width: WIDTH,
  height: HEIGHT,
  label:
    "Taipei 101 88F Tuned Mass Damper isometric rig: 728-short-ton laminated steel sphere suspended by four cables inside a steel cutaway gantry, damped by four viscous hydraulic cylinders and tracked against a wind-load dial gauge.",
  body: [
    baseAndBackGantry.map((it) => it.svg).join(""),
    initNeedles.split(`<path data-part="dial-needle"`)[0],
    `<g data-part="cables-back"></g>`,
    `<g data-part="dampers"></g>`,
    `<g data-part="sphere">${sphereSvg}</g>`,
    `<g data-part="cables-front"></g>`,
    gantryTop.map((it) => it.svg).join(""),
    `<path data-part="dial-needle"` + initNeedles.split(`<path data-part="dial-needle"`)[1],
  ],
});

const body = k.plateHtml({
  fig: "Fig 1",
  title: "Taipei 101 · 88F Mass Damper",
  hint: VIDEO_MODE ? "Typhoon damper telemetry" : "Hover to scrub 20s cycle",
  readout: "728 t damper · wind 18 mph · swing 0.0 ft",
  keys: [
    { mark: "lit", label: "Hydraulic damper rods, deflection pointer & wind gauge needle" },
    { mark: "raised", label: "728-ton laminated steel pendulum (±3.3 ft max travel)" },
  ],
  caption:
    "Isometric cutaway of Taipei 101's 728-ton tuned mass damper. As typhoon winds bend the upper tower, the suspended sphere swings out of phase while four hydraulic pistons dissipate up to 40% of sway energy.",
  body: `<div class="iso-stage" tabindex="0" aria-label="Taipei 101 Tuned Mass Damper isometric cutaway rig">${svg}</div>`,
});

const outName = VIDEO_MODE ? "taipei101-damper-video.html" : THEME === "light" ? "taipei101-damper-light.html" : "taipei101-damper.html";
let html = k.pageHtml({
  title: "Taipei 101 · 88F Tuned Mass Damper",
  theme: THEME,
  width: VIDEO_MODE ? 1080 : 680,
  body,
  script: kitScript() + live,
});

if (VIDEO_MODE) {
  // Full-bleed crisp 1080x1920 vertical frame layout for lossless 30fps video capture
  const videoCss = `<style>
    body { overflow: hidden; }
    .iso-page { width: 100vw !important; height: 100vh !important; margin: 0 !important; padding: 36px 36px 40px !important; display: flex; flex-direction: column; justify-content: center; }
    .iso-figure { width: 100%; height: 100%; display: flex; flex-direction: column; justify-content: space-between; margin: 0 !important; }
    .iso-plate { flex: 1; display: flex; flex-direction: column; justify-content: center; min-height: 0; padding: 48px 18px !important; }
    .iso-plate-corners { inset: 22px 26px !important; }
    .iso-plate-corner { font-size: 18px !important; }
    .iso-stage { height: 100%; display: flex; align-items: center; justify-content: center; }
    .iso-stage svg { width: 100% !important; height: auto !important; max-height: 100%; }
    .iso-legend { font-size: 21px !important; line-height: 1.45 !important; padding-top: 22px !important; }
  </style></head>`;
  html = html.replace("</head>", videoCss);
}

writeFileSync(join(HERE, outName), html);
console.log("wrote", outName);
