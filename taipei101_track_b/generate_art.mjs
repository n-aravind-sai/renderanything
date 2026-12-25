// Generates hand-drawn fine-ink B1 transparent PNG sprites for Taipei 101 Track B (9:16 portrait).
// Uses @napi-rs/canvas from directing-stickman-videos with deterministic pen jitter & clean cel accents.
import fs from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";

const require = createRequire(import.meta.url);
const { createCanvas } = require("C:/Users/aravi/.gemini/config/skills/directing-stickman-videos/node_modules/@napi-rs/canvas");

const ART_DIR = path.resolve("art");
fs.mkdirSync(ART_DIR, { recursive: true });

const INK = "#191916";
const GOLD = "#F2C14E";
const GOLD_SHADE = "#D69E2E";
const GOLD_HI = "#FFF4C2";
const TEAL_FILL = "#DCEEF2";
const TEAL_DARK = "#2B6A82";
const RED = "#EC4338";
const GREEN = "#38A169";
const SLATE = "#52606D";
const PAPER_WHITE = "#FDFDFC";

function mulberry32(seed) {
  let a = seed >>> 0;
  return () => {
    a |= 0;
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

// Organic hand-drawn line between (x1,y1) and (x2,y2)
function handLine(ctx, x1, y1, x2, y2, lw = 4.2, color = INK, rng = mulberry32(11), amp = 1.6) {
  const dist = Math.hypot(x2 - x1, y2 - y1);
  const steps = Math.max(4, Math.ceil(dist / 14));
  ctx.save();
  ctx.strokeStyle = color;
  ctx.lineWidth = lw;
  ctx.lineCap = "round";
  ctx.lineJoin = "round";
  ctx.beginPath();
  ctx.moveTo(x1, y1);
  for (let i = 1; i < steps; i++) {
    const t = i / steps;
    const nx = x1 + (x2 - x1) * t + (rng() - 0.5) * amp * 2;
    const ny = y1 + (y2 - y1) * t + (rng() - 0.5) * amp * 2;
    ctx.lineTo(nx, ny);
  }
  ctx.lineTo(x2, y2);
  ctx.stroke();
  ctx.restore();
}

function handCurve(ctx, x0, y0, cx, cy, x1, y1, lw = 4.2, color = INK, rng = mulberry32(22), amp = 1.3) {
  const steps = 16;
  ctx.save();
  ctx.strokeStyle = color;
  ctx.lineWidth = lw;
  ctx.lineCap = "round";
  ctx.lineJoin = "round";
  ctx.beginPath();
  ctx.moveTo(x0, y0);
  for (let i = 1; i <= steps; i++) {
    const t = i / steps;
    const mt = 1 - t;
    let px = mt * mt * x0 + 2 * mt * t * cx + t * t * x1;
    let py = mt * mt * y0 + 2 * mt * t * cy + t * t * y1;
    if (i < steps) {
      px += (rng() - 0.5) * amp * 2;
      py += (rng() - 0.5) * amp * 2;
    }
    ctx.lineTo(px, py);
  }
  ctx.stroke();
  ctx.restore();
}

function handPoly(ctx, pts, fill = null, lw = 4.0, color = INK, rng = mulberry32(33), close = true) {
  ctx.save();
  if (fill) {
    ctx.fillStyle = fill;
    ctx.beginPath();
    ctx.moveTo(pts[0][0], pts[0][1]);
    for (let i = 1; i < pts.length; i++) ctx.lineTo(pts[i][0], pts[i][1]);
    if (close) ctx.closePath();
    ctx.fill();
  }
  for (let i = 0; i < pts.length - 1; i++) {
    handLine(ctx, pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], lw, color, rng, 1.2);
  }
  if (close) handLine(ctx, pts[pts.length - 1][0], pts[pts.length - 1][1], pts[0][0], pts[0][1], lw, color, rng, 1.2);
  ctx.restore();
}

function handCircle(ctx, cx, cy, r, fill = null, lw = 4.2, color = INK, rng = mulberry32(44), amp = 0.7) {
  const n = 56;
  ctx.save();
  ctx.beginPath();
  for (let i = 0; i <= n; i++) {
    const a = (i / n) * Math.PI * 2;
    const rad = r + (i === n ? 0 : Math.sin(a * 5 + cx) * amp * 0.6 + (rng() - 0.5) * amp);
    const x = cx + Math.cos(a) * rad;
    const y = cy + Math.sin(a) * rad;
    if (i === 0) ctx.moveTo(x, y);
    else ctx.lineTo(x, y);
  }
  ctx.closePath();
  if (fill) {
    ctx.fillStyle = fill;
    ctx.fill();
  }
  ctx.strokeStyle = color;
  ctx.lineWidth = lw;
  ctx.lineCap = "round";
  ctx.lineJoin = "round";
  ctx.stroke();
  ctx.restore();
}

// Draw B1 slender expressive stickman (~4.4 heads tall, subtle oval hands/feet, 2 messy hair tufts, expressive face)
function drawStickman(ctx, opts) {
  const {
    cx,
    groundY,
    headR = 46,
    lean = 0, // horizontal torso offset
    headTilt = 0,
    expr = "shock", // "shock" | "strain" | "balance" | "happy" | "photo"
    armL = [-65, -45], // relative from shoulder
    armR = [75, -80],
    legL = [-38, 125], // relative from hip
    legR = [42, 125],
    seed = 101,
    hasCamera = false,
  } = opts;
  const rng = mulberry32(seed);
  const hipX = cx;
  const hipY = groundY - Math.max(legL[1], legR[1]);
  const torsoLen = headR * 2.15;
  const shX = hipX + lean;
  const shY = hipY - torsoLen;
  const hdX = shX + lean * 0.25 + headTilt * 18;
  const hdY = shY - headR * 1.15;

  // Ground shadow hatch
  handLine(ctx, cx - 72, groundY + 4, cx + 72, groundY + 4, 2.2, "rgba(25,25,22,0.22)", rng, 0.8);

  // Legs + small oval shoes
  const ftL = [hipX + legL[0], groundY];
  const ftR = [hipX + legR[0], groundY];
  const kneeL = [(hipX + ftL[0]) / 2 + (legL[2] ?? -8), (hipY + ftL[1]) / 2];
  const kneeR = [(hipX + ftR[0]) / 2 + (legR[2] ?? 8), (hipY + ftR[1]) / 2];
  handCurve(ctx, hipX, hipY, kneeL[0], kneeL[1], ftL[0], ftL[1], 4.5, INK, rng, 1.0);
  handCurve(ctx, hipX, hipY, kneeR[0], kneeR[1], ftR[0], ftR[1], 4.5, INK, rng, 1.0);

  // Oval shoes
  for (const [fx, dir] of [[ftL[0], -1], [ftR[0], 1]]) {
    ctx.save();
    ctx.beginPath();
    ctx.ellipse(fx + dir * 8, groundY - 3, 15, 7, 0, 0, Math.PI * 2);
    ctx.fillStyle = PAPER_WHITE;
    ctx.fill();
    ctx.lineWidth = 3.4;
    ctx.strokeStyle = INK;
    ctx.stroke();
    ctx.restore();
  }

  // Slender single-line torso
  handCurve(ctx, hipX, hipY, (hipX + shX) / 2 - lean * 0.1, (hipY + shY) / 2, shX, shY, 4.8, INK, rng, 1.0);

  // Arms
  const elL = [shX + armL[0] * 0.55, shY + armL[1] * 0.5 + 14];
  const hndL = [shX + armL[0], shY + armL[1]];
  const elR = [shX + armR[0] * 0.55, shY + armR[1] * 0.5 + 14];
  const hndR = [shX + armR[0], shY + armR[1]];
  handCurve(ctx, shX, shY + 6, elL[0], elL[1], hndL[0], hndL[1], 4.2, INK, rng, 1.0);
  handCurve(ctx, shX, shY + 6, elR[0], elR[1], hndR[0], hndR[1], 4.2, INK, rng, 1.0);
  for (const [hx, hy] of [hndL, hndR]) {
    ctx.save();
    ctx.beginPath();
    ctx.arc(hx, hy, 6.5, 0, Math.PI * 2);
    ctx.fillStyle = PAPER_WHITE;
    ctx.fill();
    ctx.lineWidth = 3.0;
    ctx.strokeStyle = INK;
    ctx.stroke();
    ctx.restore();
  }

  if (hasCamera) {
    const camX = hndR[0] - 8;
    const camY = hndR[1] - 18;
    handPoly(ctx, [[camX - 24, camY - 14], [camX + 24, camY - 14], [camX + 24, camY + 14], [camX - 24, camY + 14]], SLATE, 3.2, INK, rng);
    handCircle(ctx, camX, camY, 8, GOLD_HI, 2.5, INK, rng, 0.5);
  }

  // Head circle filled clean paper white + black outline + 2 hair tufts
  handCircle(ctx, hdX, hdY, headR, PAPER_WHITE, 4.4, INK, rng, 1.2);
  handCurve(ctx, hdX - 4, hdY - headR + 2, hdX - 18, hdY - headR - 18, hdX - 30, hdY - headR - 10, 3.2, INK, rng, 0.6);
  handCurve(ctx, hdX + 2, hdY - headR + 2, hdX + 12, hdY - headR - 22, hdX + 24, hdY - headR - 14, 3.2, INK, rng, 0.6);

  // Expressive Eyes & Mouth (varied per scene!)
  const ex = hdX + (lean > 5 ? 8 : lean < -5 ? -6 : 4);
  const ey = hdY - 6;
  ctx.save();
  ctx.fillStyle = INK;
  ctx.strokeStyle = INK;
  ctx.lineCap = "round";

  if (expr === "shock") {
    // Wide asymmetrical eyes, high raised brows, tall O/D shock mouth
    for (const dx of [-13, 13]) {
      ctx.beginPath();
      ctx.ellipse(ex + dx, ey, 5.2, 7.2, 0, 0, Math.PI * 2);
      ctx.fill();
    }
    handCurve(ctx, ex - 20, ey - 16, ex - 12, ey - 22, ex - 4, ey - 16, 3.0, INK, rng, 0.4);
    handCurve(ctx, ex + 4, ey - 18, ex + 13, ey - 24, ex + 22, ey - 16, 3.0, INK, rng, 0.4);
    ctx.beginPath();
    ctx.ellipse(ex, ey + 22, 11, 14, 0, 0, Math.PI * 2);
    ctx.fillStyle = RED;
    ctx.fill();
    ctx.lineWidth = 3.2;
    ctx.stroke();
  } else if (expr === "strain") {
    // > < squinting eyes, slanted brows, wavy tense mouth + sweat drops
    ctx.lineWidth = 3.6;
    ctx.beginPath();
    ctx.moveTo(ex - 18, ey - 5); ctx.lineTo(ex - 7, ey); ctx.lineTo(ex - 18, ey + 5);
    ctx.moveTo(ex + 18, ey - 5); ctx.lineTo(ex + 7, ey); ctx.lineTo(ex + 18, ey + 5);
    ctx.stroke();
    handLine(ctx, ex - 18, ey - 15, ex - 6, ey - 10, 3.0, INK, rng, 0.3);
    handLine(ctx, ex + 6, ey - 10, ex + 18, ey - 15, 3.0, INK, rng, 0.3);
    handPoly(ctx, [[ex - 16, ey + 17], [ex + 16, ey + 15], [ex + 14, ey + 27], [ex - 14, ey + 29]], PAPER_WHITE, 3.0, INK, rng);
    // Sweat drops
    handCurve(ctx, hdX - headR - 14, hdY - 12, hdX - headR - 22, hdY - 4, hdX - headR - 14, hdY + 4, 2.5, TEAL_DARK, rng, 0.3);
  } else if (expr === "balance") {
    // Focused determined grin
    for (const dx of [-12, 12]) {
      ctx.beginPath();
      ctx.ellipse(ex + dx, ey, 4.8, 6.4, 0, 0, Math.PI * 2);
      ctx.fill();
    }
    handLine(ctx, ex - 19, ey - 13, ex - 6, ey - 11, 3.0, INK, rng, 0.3);
    handLine(ctx, ex + 6, ey - 13, ex + 19, ey - 16, 3.0, INK, rng, 0.3);
    handCurve(ctx, ex - 15, ey + 14, ex, ey + 26, ex + 17, ey + 13, 3.4, INK, rng, 0.4);
  } else {
    // Happy / photo: arched joyful eyes + broad smile
    ctx.lineWidth = 3.6;
    handCurve(ctx, ex - 18, ey + 2, ex - 12, ey - 8, ex - 5, ey + 2, 3.6, INK, rng, 0.3);
    handCurve(ctx, ex + 5, ey + 2, ex + 12, ey - 8, ex + 18, ey + 2, 3.6, INK, rng, 0.3);
    ctx.beginPath();
    ctx.moveTo(ex - 16, ey + 14);
    ctx.quadraticCurveTo(ex, ey + 34, ex + 16, ey + 14);
    ctx.closePath();
    ctx.fillStyle = "#fff";
    ctx.fill();
    ctx.lineWidth = 3.2;
    ctx.stroke();
  }
  ctx.restore();
}

function drawGoldBall(ctx, cx, cy, r, seed = 77) {
  const rng = mulberry32(seed);
  handCircle(ctx, cx, cy, r, GOLD, 4.8, INK, rng, 1.3);
  // Subtle crescent shade on lower-left
  ctx.save();
  ctx.beginPath();
  ctx.arc(cx, cy, r - 3, 0, Math.PI * 2);
  ctx.clip();
  ctx.beginPath();
  ctx.arc(cx + r * 0.35, cy - r * 0.28, r * 0.92, 0, Math.PI * 2);
  ctx.fillStyle = GOLD;
  ctx.globalAlpha = 1;
  ctx.beginPath();
  ctx.arc(cx - r * 0.35, cy + r * 0.25, r * 1.0, 0, Math.PI * 2);
  ctx.fillStyle = "rgba(180,115,20,0.22)";
  ctx.fill();
  // Specular highlight arc
  ctx.beginPath();
  ctx.ellipse(cx + r * 0.38, cy - r * 0.38, r * 0.22, r * 0.13, -0.7, 0, Math.PI * 2);
  ctx.fillStyle = GOLD_HI;
  ctx.fill();
  // Stacked horizontal steel plate seams
  for (const dy of [-0.55, -0.25, 0.05, 0.35, 0.65]) {
    const yy = cy + dy * r;
    const hw = Math.sqrt(Math.max(0, r * r - (yy - cy) * (yy - cy)));
    handLine(ctx, cx - hw + 2, yy, cx + hw - 2, yy, 2.2, "rgba(25,25,22,0.45)", rng, 0.8);
  }
  ctx.restore();
  handCircle(ctx, cx, cy, r, null, 4.8, INK, rng, 1.1);
}

function savePng(name, canvas) {
  const out = path.join(ART_DIR, name);
  fs.writeFileSync(out, canvas.toBuffer("image/png"));
  console.log("wrote", name);
}

// 1. Shot 1: Taipei 101 open-cutaway upper tower (with hollow damper bay window)
{
  const c = createCanvas(480, 760);
  const ctx = c.getContext("2d");
  const rng = mulberry32(201);
  // Spire
  handPoly(ctx, [[232, 22], [248, 22], [256, 130], [224, 130]], GOLD, 3.8, INK, rng);
  handPoly(ctx, [[192, 130], [288, 130], [312, 198], [168, 198]], TEAL_FILL, 4.0, INK, rng);
  // Cutaway Damper Bay Frame (y = 198..420)
  handPoly(ctx, [[122, 198], [358, 198], [358, 224], [122, 224]], TEAL_DARK, 4.2, INK, rng);
  handPoly(ctx, [[128, 224], [154, 224], [154, 412], [128, 412]], TEAL_DARK, 3.8, INK, rng);
  handPoly(ctx, [[326, 224], [352, 224], [352, 412], [326, 412]], TEAL_DARK, 3.8, INK, rng);
  handPoly(ctx, [[118, 412], [362, 412], [362, 434], [118, 434]], TEAL_DARK, 4.2, INK, rng);
  // 3 stepped flared pagoda tiers below bay
  for (let i = 0; i < 3; i++) {
    const y0 = 434 + i * 98;
    const y1 = y0 + 98;
    const tw = 128 + i * 16;
    const bw = 112 + i * 16;
    handPoly(ctx, [[240 - tw, y0], [240 + tw, y0], [240 + bw, y1], [240 - bw, y1]], TEAL_FILL, 4.2, INK, rng);
    // Coin medallion
    handCircle(ctx, 240, y0 + 48, 16, GOLD, 3.0, INK, rng, 0.5);
  }
  savePng("tower-cutaway.png", c);
}

// 2. Shot 1 / 3 / 4: Suspended 728-ton Gold Sphere + cables (pivots around top anchor!)
{
  const c = createCanvas(220, 260);
  const ctx = c.getContext("2d");
  const rng = mulberry32(302);
  // 2 angled steel suspension cables from top center anchor (110, 8)
  handLine(ctx, 110, 8, 66, 118, 4.2, SLATE, rng, 0.8);
  handLine(ctx, 110, 8, 154, 118, 4.2, SLATE, rng, 0.8);
  drawGoldBall(ctx, 110, 166, 72, 303);
  savePng("gold-pendulum.png", c);
}

// 3. Shot 1: Shocked stickman engineer pointing up
{
  const c = createCanvas(260, 420);
  const ctx = c.getContext("2d");
  drawStickman(ctx, {
    cx: 120,
    groundY: 400,
    headR: 42,
    lean: -8,
    headTilt: 0.4,
    expr: "shock",
    armL: [-54, 48],
    armR: [88, -110],
    legL: [-32, 130],
    legR: [36, 130],
    seed: 401,
  });
  savePng("man-shock.png", c);
}

// 4. Shot 1: Crimson stress/snap warning bolt
{
  const c = createCanvas(160, 140);
  const ctx = c.getContext("2d");
  const rng = mulberry32(411);
  handPoly(ctx, [[56, 14], [120, 14], [84, 58], [130, 58], [40, 128], [66, 72], [26, 72]], RED, 3.8, INK, rng);
  savePng("snap-bolt.png", c);
}

// 5. Shot 2: Full Taipei 101 swaying tower silhouette (pivots cleanly at base center)
{
  const c = createCanvas(420, 920);
  const ctx = c.getContext("2d");
  const rng = mulberry32(501);
  // Spire
  handPoly(ctx, [[202, 24], [218, 24], [225, 135], [195, 135]], GOLD, 3.8, INK, rng);
  handPoly(ctx, [[168, 135], [252, 135], [274, 210], [146, 210]], TEAL_FILL, 4.0, INK, rng);
  // 5 flared pagoda modules
  for (let i = 0; i < 5; i++) {
    const y0 = 210 + i * 102;
    const y1 = y0 + 102;
    const tw = 96 + i * 7;
    const bw = 82 + i * 7;
    handPoly(ctx, [[210 - tw, y0], [210 + tw, y0], [210 + bw, y1], [210 - bw, y1]], TEAL_FILL, 4.0, INK, rng);
    if (i === 0) drawGoldBall(ctx, 210, y0 + 50, 28, 502); // subtle gold ball window peek inside upper module
    else handCircle(ctx, 210, y0 + 48, 13, GOLD, 2.8, INK, rng, 0.4);
  }
  // Base plinth
  handPoly(ctx, [[98, 720], [322, 720], [336, 900], [84, 900]], "#C6DCE4", 4.4, INK, rng);
  savePng("tower-full.png", c);
}

// 6. Shot 2: Typhoon Wind Gust Swirls + Crimson Force Arrows
{
  const c = createCanvas(440, 260);
  const ctx = c.getContext("2d");
  const rng = mulberry32(601);
  for (const [yy, amp] of [[52, 20], [116, 28], [186, 18]]) {
    handCurve(ctx, 18, yy, 180, yy - amp, 382, yy + 6, 6.2, RED, rng, 1.8);
    // Arrowhead
    handLine(ctx, 354, yy - 12, 386, yy + 6, 5.8, RED, rng, 0.7);
    handLine(ctx, 356, yy + 22, 386, yy + 6, 5.8, RED, rng, 0.7);
    // Swirl loop
    handCurve(ctx, 210, yy - 6, 240, yy - 38, 195, yy - 36, 4.2, TEAL_DARK, rng, 0.8);
  }
  savePng("wind-gusts.png", c);
}

// 7. Shot 2: Stickman bracing violently against typhoon wind
{
  const c = createCanvas(260, 420);
  const ctx = c.getContext("2d");
  drawStickman(ctx, {
    cx: 135,
    groundY: 400,
    headR: 42,
    lean: -26,
    headTilt: -0.45,
    expr: "strain",
    armL: [-62, -20],
    armR: [-15, -45],
    legL: [-55, 132],
    legR: [54, 128],
    seed: 611,
  });
  savePng("man-brace.png", c);
}

// 8. Shot 3: Tilted Bay Frame + Red Hydraulic Pistons Base
{
  const c = createCanvas(440, 360);
  const ctx = c.getContext("2d");
  const rng = mulberry32(701);
  // Roof beam + side frame leaned left slightly
  handPoly(ctx, [[46, 24], [386, 24], [386, 54], [46, 54]], TEAL_DARK, 4.2, INK, rng);
  handLine(ctx, 64, 54, 48, 326, 6.0, TEAL_DARK, rng, 1.2);
  handLine(ctx, 368, 54, 352, 326, 6.0, TEAL_DARK, rng, 1.2);
  handPoly(ctx, [[28, 324], [372, 324], [372, 348], [28, 348]], TEAL_DARK, 4.2, INK, rng);
  // Vertical dashed centerline reference
  ctx.save();
  ctx.setLineDash([12, 10]);
  ctx.strokeStyle = "rgba(82,96,109,0.5)";
  ctx.lineWidth = 3;
  ctx.beginPath();
  ctx.moveTo(214, 54);
  ctx.lineTo(214, 324);
  ctx.stroke();
  ctx.restore();
  savePng("bay-frame.png", c);
}

// 9. Shot 3: Red Skateboard (tipping plank + 2 chunky ink wheels)
{
  const c = createCanvas(300, 90);
  const ctx = c.getContext("2d");
  const rng = mulberry32(801);
  handPoly(ctx, [[26, 22], [274, 22], [292, 12], [292, 28], [268, 42], [32, 42], [8, 28], [8, 12]], RED, 4.2, INK, rng);
  handCircle(ctx, 76, 62, 18, "#E2E8F0", 4.0, INK, rng, 0.8);
  handCircle(ctx, 224, 62, 18, "#E2E8F0", 4.0, INK, rng, 0.8);
  savePng("skateboard.png", c);
}

// 10. Shot 3: Balancing Stickman on Skateboard (outstretched arms + grin)
{
  const c = createCanvas(300, 420);
  const ctx = c.getContext("2d");
  drawStickman(ctx, {
    cx: 150,
    groundY: 400,
    headR: 40,
    lean: 16,
    headTilt: 0.2,
    expr: "balance",
    armL: [-112, -36],
    armR: [110, 12],
    legL: [-40, 122, -16],
    legR: [42, 122, 16],
    seed: 811,
  });
  savePng("man-skate.png", c);
}

// 11. Shot 4: Observation Deck Floor + Handrail
{
  const c = createCanvas(820, 160);
  const ctx = c.getContext("2d");
  const rng = mulberry32(901);
  handPoly(ctx, [[24, 96], [796, 96], [808, 144], [12, 144]], "#F6E3BA", 4.2, INK, rng);
  handLine(ctx, 42, 24, 778, 24, 5.2, TEAL_DARK, rng, 1.0);
  for (let px = 60; px <= 760; px += 140) {
    handLine(ctx, px, 24, px, 96, 4.0, TEAL_DARK, rng, 0.8);
  }
  savePng("deck-rail.png", c);
}

// 12. Shot 4: Happy Stickman Tourist holding Camera
{
  const c = createCanvas(260, 420);
  const ctx = c.getContext("2d");
  drawStickman(ctx, {
    cx: 120,
    groundY: 400,
    headR: 42,
    lean: 4,
    headTilt: -0.25,
    expr: "photo",
    armL: [-46, 56],
    armR: [64, -44],
    legL: [-28, 126],
    legR: [30, 126],
    seed: 911,
    hasCamera: true,
  });
  savePng("tourist-photo.png", c);
}

// 13. Shot 4: Cheering Stickman Tourist waving
{
  const c = createCanvas(260, 420);
  const ctx = c.getContext("2d");
  drawStickman(ctx, {
    cx: 130,
    groundY: 400,
    headR: 42,
    lean: -4,
    headTilt: 0.2,
    expr: "happy",
    armL: [-82, -96],
    armR: [66, -78],
    legL: [-32, 126],
    legR: [32, 126],
    seed: 921,
  });
  savePng("tourist-wave.png", c);
}

// 14. Shot 4: Green Checkmark + Camera Flash Star
{
  const c = createCanvas(160, 160);
  const ctx = c.getContext("2d");
  const rng = mulberry32(931);
  handCircle(ctx, 80, 80, 62, "#E6FFFA", 4.5, GREEN, rng, 1.0);
  handLine(ctx, 44, 84, 70, 108, 9.0, GREEN, rng, 0.6);
  handLine(ctx, 70, 108, 120, 50, 9.0, GREEN, rng, 0.6);
  savePng("green-check.png", c);
}

{
  const c = createCanvas(140, 140);
  const ctx = c.getContext("2d");
  const rng = mulberry32(941);
  handPoly(ctx, [[70, 8], [86, 50], [130, 52], [94, 80], [108, 126], [70, 98], [32, 126], [46, 80], [10, 52], [54, 50]], GOLD_HI, 3.6, GOLD_SHADE, rng);
  savePng("flash-star.png", c);
}
