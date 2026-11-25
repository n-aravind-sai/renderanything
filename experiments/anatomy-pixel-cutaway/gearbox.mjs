const { fps, count, width, height, captions, cues } = config;
const portrait = height > width;
const plate = document.querySelector("#plate");
const scrub = document.querySelector("#scrub");
const play = document.querySelector("#play");
const cover = document.querySelector("#cover");
const exportMode = new URLSearchParams(location.search).has("export");
if (exportMode) document.body.classList.add("export");
scrub.max = count - 1;

const ink = "#0c303b";
const mint = "#9deed4";
const gold = "#ffce64";
const paper = "#effff7";
const tau = Math.PI * 2;
const crankX = 10;
const pivotX = 74;
const eccentric = 10;
const reversal = Math.acos(eccentric / (pivotX - crankX));
const ease = (a, b, frame) => {
  const t = Math.max(0, Math.min(1, (frame - a) / (b - a)));
  return t * t * (3 - 2 * t);
};
const mix = (a, b, t) => a + (b - a) * t;

// Integrate speed once per output sample. Seeking never advances or resets a pose.
let turns = .11;
const frames = Array.from({length: count}, (_, frame) => {
  const push = ease(cues.gear - 12, cues.pin, frame);
  const pan = ease(cues.slot - 5, cues.slot + 8, frame);
  const pull = ease(cues.lever - 5, count - 10, frame);
  const rate = 1 - .8 * push * (1 - pull);
  const previous = turns;
  if (frame) turns += .8 * rate / fps;
  const angle = turns * tau;
  const pin = [crankX + eccentric * Math.cos(angle), eccentric * Math.sin(angle)];
  const rocker = Math.atan2(-pin[1], pivotX - pin[0]);
  const extreme = [reversal, -reversal].some(phase =>
    Math.floor(turns - phase / tau) > Math.floor(previous - phase / tau));
  return {frame, push, pan, pull, rate, turns, pin, rocker,
    cue: frame === cues.pin, tick: frame >= cues.pin && extreme};
});

const handle = ringOf({x: -130, y: -23, w: 150, d: 46, r: 21}, 4);
const neck = [[-8,-18],[39,-16],[63,-11],[84,-10],[90,10],[63,11],[39,16],[-8,18]];
const brush = ringOf({x: 78, y: -14, w: 39, d: 28, r: 11}, 4);
const pinionTeeth = 10;
const crankTeeth = 16;
const gearRing = (center, teeth, radius, angle) =>
  Array.from({length: teeth * 4}, (_, i) => {
    const direction = angle + (i / 4 - .375) * tau / teeth;
    const depth = radius + (i % 4 === 1 || i % 4 === 2 ? 2 : -2.6);
    return [center + depth * Math.cos(direction), depth * Math.sin(direction)];
  });
const local = ([x,y], angle) =>
  [pivotX + x * Math.cos(angle) - y * Math.sin(angle), x * Math.sin(angle) + y * Math.cos(angle)];
const point = ([x,y], z, p) => iso([x,y,z], p);
const path = (d, fill, stroke = "none", size = 1) =>
  `<path d="${d}" fill="${fill}" stroke="${stroke}" stroke-width="${size}" stroke-linejoin="round"/>`;
const solid = (ring, z, h, p, top, side, convex = true) => {
  const part = extrude(ring, z, h, p, {convex});
  return path(part.fill, side) + path(part.top, top) + path(part.outline + part.crease, "none", ink, 1.5);
};
const line = (a, b, z, p, color, size) => path(pathOf([point(a,z,p), point(b,z,p)]), "none", color, size);
const dot = ([x,y], r, color) => `<circle cx="${x}" cy="${y}" r="${r}" fill="${color}"/>`;
const label = (x, y, text, size, fill = paper, anchor = "start") =>
  `<text x="${x}" y="${y}" font-size="${size}" fill="${fill}" text-anchor="${anchor}">${text}</text>`;

function draw(frame, closed = false) {
  const s = frames[frame];
  const focus = [mix(0, crankX + 21 * s.pan, s.push * (1 - s.pull)), 0, 8];
  const p = {scale: (portrait ? 1.04 : 1.12) + .76 * s.push * (1 - s.pull), azimuth: 133, elevation: 43, origin: [0,0]};
  const at = iso(focus, p);
  p.origin = [(portrait ? 170 : 393) - at[0], (portrait ? 315 : 186) - at[1]];

  const angle = s.turns * tau;
  const inputX = -22.5;
  const pinionAngle = -angle * crankTeeth / pinionTeeth + Math.PI - Math.PI / pinionTeeth;
  const model = solid(handle, -13, 9, p, "#187c83", "#13515f")
    + solid(neck, -11, 7, p, "#20958d", "#17606e")
    + solid(ringOf({x: -117, y:-12, w:57, d:24, r:8}, 4), -4, 11, p, "#758cd1", "#494d89")
    + solid(ringOf({x: -64, y:-12, w:31, d:24, r:7}, 4), -4, 13, p, "#aabec7", "#527e8c")
    + line([-35,0], [inputX,0], 4, p, "#cedcdb", 6)
    + solid(gearRing(inputX, pinionTeeth, 12.5, pinionAngle), -1, 8, p, "#9cccc4", "#386a78", false)
    + solid(gearRing(crankX, crankTeeth, 20, angle), -1, 8, p, "#e69a47", "#975336", false)
    + solid(circleRing(crankX, 0, 13, 26), 7, .5, p, "#ffc16b", "#dda45a")
    + dot(point([crankX,0], 8, p), 2, ink)
    + solid(circleRing(inputX, 0, 3, 14), 7, .5, p, "#366875", "#366875");
  const slotStart = local([-78,0], s.rocker);
  const slotEnd = local([-51,0], s.rocker);
  const rockerRing = [[-81,-5],[-46,-5],[7,-5],[11,0],[7,5],[-81,5]].map(v => local(v,s.rocker));
  const linkage = solid(rockerRing, 11, 4, p, "#74bad6", "#375983")
    + line(slotStart, slotEnd, 15.2, p, ink, 4)
    + solid(circleRing(...s.pin, 3.1, 16), 8, 9, p, gold, "#e47f3d")
    + solid(circleRing(pivotX, 0, 3.6, 16), 13, 4, p, "#d7f7fb", "#607eaa")
    + solid(brush.map(v => local([v[0] - pivotX, v[1]], s.rocker)), -1, 12, p, "#a4efcf", "#2e949e");
  const bristles = [84,91,98,105,111].flatMap(x => [-7,0,7].map(y => {
    const [tx,ty] = local([x - pivotX, y], s.rocker);
    return solid(circleRing(tx, ty, 2.5, 8), 11, x === 111 ? 8 : 11, p,
      y === 0 ? "#eafff7" : "#84e5df", y === 0 ? "#b0d9d4" : "#42a9b2");
  })).join("");
  const reveal = ease(0, cues.gear - 7, frame);
  const casing = `<g opacity="${closed ? 1 : .82 * (1 - reveal)}">`
    + solid(handle, 8, 5, p, "#64c9ae", "#246780")
    + solid(neck, 9, 6, p, "#8ad9bc", "#2e7881")
    + solid(circleRing(-44, 0, 7, 16), 13, 2, p, "#eeffdf", "#588e84")
    + "</g>";
  const pulse = !closed && frames.slice(Math.max(0, frame - 2), frame + 1).some(v => v.tick || v.cue);
  const trail = pulse ? dot(point(s.pin, 19, p), 5, "#fff6ad") + dot(point(s.pin, 19, p), 2, gold) : "";
  const motif = portrait ? [150, 287] : [37, 345];
  const tiles = Array.from({length: 6}, (_, i) => {
    const y = motif[0] + i * 48;
    return `<path d="M0 ${y}H${width} M${i % 2 * 48 + motif[1]} ${y}v48" fill="none" stroke="#2d6670" stroke-width="1"/>`;
  }).join("");
  const stage = portrait ? [0,154,360,269] : [239,0,401,360];
  const bounds = `<clipPath id="stage"><rect x="${stage[0]}" y="${stage[1]}" width="${stage[2]}" height="${stage[3]}"/></clipPath>`;
  const [tx, ty] = portrait ? [25, 92] : [24, 69];
  const hud = label(tx,ty,"THE MOTION LABS",12,mint)
    + label(tx,ty + 28,"Inside the",24) + label(tx,ty + 53,"toothbrush",24)
    + label(tx,ty + (portrait ? 78 : 94),`${s.rate.toFixed(2)}× SPEED`,14,gold)
    + label(portrait ? 304 : tx,ty + (portrait ? 78 : 119),`${Math.round(s.rocker * 180 / Math.PI)}° LEVER`,14,mint,portrait ? "end" : "start");
  const caption = captions.find(group => frame >= group[0][1] && frame < group.at(-1)[2]);
  const cap = caption ? `<text class="caption" id="caption" x="${portrait ? 169 : tx}" y="${portrait ? 456 : 258}" font-size="20" text-anchor="${portrait ? "middle" : "start"}">`
    + caption.map(([word,start,end]) => `<tspan fill="${frame >= start && frame < end ? gold : paper}">${word}</tspan>`).join(" ") + "</text>" : "";
  plate.innerHTML = `<style>
    text { font-family: "Segoe UI", sans-serif; }
    .scene { shape-rendering: crispEdges; }
    .hud { font-weight: 800; }
    .caption { font-weight: 800; paint-order: stroke; stroke: #082c36; stroke-width: 4; }
    </style><defs>${bounds}</defs><rect width="${width}" height="${height}" fill="#0e424c"/>
    <g class="scene" clip-path="url(#stage)">${tiles}`
    + model + linkage + casing + bristles + trail + `</g><g class="hud">${hud}</g>${cap}`;
  scrub.value = frame;
}

window.setFrame = (frame) => draw(frame);
window.timeline = frames;
const raster = document.createElement("canvas");
[raster.width, raster.height] = [width, height];
const pixels = raster.getContext("2d");
window.framePng = async (frame) => {
  draw(frame);
  const source = new XMLSerializer().serializeToString(plate);
  const image = new Image();
  image.src = "data:image/svg+xml," + encodeURIComponent(source);
  await image.decode();
  pixels.drawImage(image, 0, 0);
  return raster.toDataURL("image/png").split(",")[1];
};
window.reviewFrame = (frame) => {
  draw(frame);
  return Array.from(plate.querySelectorAll(".hud text, #caption"), element => {
    const {x, y, width, height} = element.getBBox();
    return [x, y, width, height];
  });
};
let animation = 0;
function stop() {
  cancelAnimationFrame(animation);
  animation = 0;
  play.textContent = "Play";
}
scrub.oninput = () => {
  stop();
  draw(Number(scrub.value), cover.getAttribute("aria-pressed") === "true");
};
cover.onclick = () => {
  const closed = cover.getAttribute("aria-pressed") !== "true";
  cover.setAttribute("aria-pressed", String(closed));
  draw(Number(scrub.value), closed);
};
play.onclick = () => {
  if (animation) return stop();
  const start = performance.now() - (Number(scrub.value) % (count - 1)) * 1000 / fps;
  play.textContent = "Pause";
  function next(now) {
    const frame = Math.min(count - 1, Math.floor((now - start) * fps / 1000));
    draw(frame, cover.getAttribute("aria-pressed") === "true");
    if (frame === count - 1) stop();
    else animation = requestAnimationFrame(next);
  }
  animation = requestAnimationFrame(next);
};
draw(0);
