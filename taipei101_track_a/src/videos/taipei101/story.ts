// Timeline and physics for the 20-second Taipei 101 Track A demo (600 frames @ 30 fps).
// Synced to audio/words.json:
//   Shot 1 (hook):    0.00 -  4.40s -> frames   0..132
//   Shot 2 (typhoon): 4.40 - 10.27s -> frames 132..308
//   Shot 3 (damper): 10.27 - 14.67s -> frames 308..440
//   Shot 4 (payoff): 14.67 - 20.00s -> frames 440..600

export const FPS = 30;
export const TOTAL = 600; // exact 20.000 s
export type V3 = [number, number, number];
export type Light = "day" | "golden";

export const clamp01 = (x: number) => Math.max(0, Math.min(1, x));
export const smooth = (x: number) => {
  const u = clamp01(x);
  return u * u * (3 - 2 * u);
};
export const glide = (u: number) => {
  const x = clamp01(u);
  return x * x * x * (x * (6 * x - 15) + 10);
};

export type ShotDef = {
  id: number;
  a: number;
  b: number;
  light: Light;
  mode: "plaza_hook" | "typhoon_exterior" | "damper_skate" | "deck_payoff";
};

export const SHOTS: ShotDef[] = [
  { id: 1, a: 0, b: 132, light: "day", mode: "plaza_hook" },
  { id: 2, a: 132, b: 308, light: "golden", mode: "typhoon_exterior" },
  { id: 3, a: 308, b: 440, light: "day", mode: "damper_skate" },
  { id: 4, a: 440, b: TOTAL, light: "day", mode: "deck_payoff" },
];

export const FLASH_AT = 132;
export const XFADE: Record<number, number> = { 3: 6, 4: 6 };

export const shotAt = (f: number) =>
  SHOTS.find((s) => f >= s.a && f < s.b) ?? SHOTS[SHOTS.length - 1];

export const layersAt = (f: number): { id: number; alpha: number }[] => {
  for (const s of SHOTS) {
    const x = XFADE[s.id];
    if (x && f >= s.a - x / 2 && f < s.a + x / 2) {
      return [
        { id: s.id - 1, alpha: 1 },
        { id: s.id, alpha: (f - (s.a - x / 2) + 1) / (x + 1) },
      ];
    }
  }
  return [{ id: shotAt(f).id, alpha: 1 }];
};

// ---------------- Physics ----------------
/** Lateral tower top sway in metres (and normalized lean angle) */
export function towerState(f: number) {
  const t = f / FPS;
  let wind = 0;
  let damperActive = 1;
  if (f < 132) {
    // Hook: gentle teaser oscillation inside the cutaway
    wind = 0.55 * Math.sin(t * 2.4);
  } else if (f < 308) {
    // Typhoon Soudelor slam: ramps up dramatically
    const u = smooth((f - 132) / 45);
    wind = u * (2.6 * Math.sin(t * 2.1) + 0.5 * Math.sin(t * 4.7));
  } else if (f < 440) {
    // Damper explanation: clean rhythmic sway demonstrating counter-phase
    wind = 2.1 * Math.sin(t * 2.0);
  } else {
    // Payoff: storm clears, gentle residual sway settling down
    const decay = 1 - smooth((f - 440) / 110) * 0.8;
    wind = decay * 1.1 * Math.sin(t * 1.8);
    damperActive = decay;
  }

  // Damper sphere swings in opposite phase (-wind) to counter the tower momentum
  const ballOffset = -wind * 1.25;
  // Skateboard rider leans opposite to board tilt to stay upright
  const skateTilt = Math.sin(t * 2.0) * 0.28;
  return { wind, ballOffset, damperActive, skateTilt, t };
}

// ---------------- Camera Grammar ----------------
export type Cam = { pos: V3; look: V3; fov: number; roll: number };
type Shot = Partial<Cam> & { pos: V3; look: V3 };
type Key = { f: number; dur?: number; cut?: boolean; s: (f: number) => Shot };

const mix = (a: Cam, b: Cam, k: number): Cam => ({
  pos: a.pos.map((v, i) => v + (b.pos[i] - v) * k) as V3,
  look: a.look.map((v, i) => v + (b.look[i] - v) * k) as V3,
  fov: a.fov + (b.fov - a.fov) * k,
  roll: a.roll + (b.roll - a.roll) * k,
});

const full = (c: Shot): Cam => ({ fov: 40, roll: 0, ...c });

const run = (keys: Key[], f: number): Cam => {
  let cur = full(keys[0].s(f));
  for (let i = 1; i < keys.length; i++) {
    const k = keys[i];
    if (f < k.f) break;
    cur = k.cut ? full(k.s(f)) : mix(cur, full(k.s(f)), glide((f - k.f) / (k.dur ?? 24)));
  }
  return cur;
};

// Tower center at [0, 0, 0]; Cutaway Damper Bay centered at y = 56 m; Plaza at y = 0 m
export const camAt = (id: number, f: number): Cam => {
  if (id === 1) {
    // Shot 1 (0..132): Start looking up past plaza pedestrians toward glowing gold sphere cutaway, then push up into cutaway
    return run(
      [
        {
          f: 0,
          s: (fr) => {
            const p = fr / 65;
            return { pos: [14 - p * 3.5, 4.2 + p * 8, 36 - p * 7], look: [0, 44 + p * 10, 0], fov: 44, roll: 0.03 };
          },
        },
        {
          f: 65,
          dur: 24,
          s: (fr) => {
            const p = (fr - 65) / 67;
            return { pos: [0, 56.5, 19 - p * 3.2], look: [0, 56, 0], fov: 38, roll: -0.02 };
          },
        },
      ],
      f,
    );
  }
  if (id === 2) {
    // Shot 2 (132..308): Wide dramatic storm view of Taipei 101 flexing sideways, gliding down to plaza pedestrians bracing wind
    return run(
      [
        {
          f: 132,
          cut: true,
          s: (fr) => {
            const p = (fr - 132) / 100;
            return { pos: [-26 + p * 6, 42 + p * 8, 56 - p * 8], look: [0, 46, 0], fov: 45, roll: -0.05 };
          },
        },
        {
          f: 225,
          dur: 28,
          s: (fr) => {
            const p = (fr - 225) / 83;
            return { pos: [0.5 - p * 1.5, 3.0, 34.0 - p * 3.0], look: [0, 9.2, 4.0], fov: 54, roll: 0.03 };
          },
        },
      ],
      f,
    );
  }
  if (id === 3) {
    // Shot 3 (308..440): Cutaway gold ball swinging opposite to roof sway, then quick glide to skateboarder analogy on observation deck
    return run(
      [
        {
          f: 308,
          cut: true,
          s: (fr) => {
            const p = (fr - 308) / 72;
            return { pos: [-3 + p * 6, 56.5, 17 - p * 2], look: [0, 56, 0], fov: 38, roll: 0 };
          },
        },
        {
          f: 378,
          dur: 18,
          s: (fr) => {
            const p = (fr - 378) / 62;
            const b = towerState(fr).wind * 1.26;
            return { pos: [b + 0.5, 52.5, 10.6 - p * 0.8], look: [b, 51.6, 2.2], fov: 44, roll: 0.01 };
          },
        },
      ],
      f,
    );
  }
  // Shot 4 (440..600): Observation deck tourists admiring the giant gold sphere in warm daylight
  return run(
    [
      {
        f: 440,
        cut: true,
        s: (fr) => {
          const p = (fr - 440) / 160;
          return { pos: [4.2 - p * 8.4, 52.8 + p * 0.6, 13.0 - p * 1.4], look: [0, 52.7, 1.5], fov: 46, roll: -0.02 };
        },
      },
    ],
    f,
  );
};

/** Thin-lens DOF (cInf px at 1080x1920) */
export const dofAt = (f: number): { cInf: number; focus?: (f: number) => V3 } => {
  if (f < 65) return { cInf: 8, focus: () => [0, 48, 0] };
  if (f < 132) return { cInf: 11, focus: () => [0, 56, 0] };
  if (f < 225) return { cInf: 0 }; // wide typhoon exterior stays crisp
  if (f < 308) return { cInf: 10, focus: () => [0, 2.2, 6] };
  if (f < 378) return { cInf: 11, focus: () => [0, 56, 0] };
  if (f < 440) return { cInf: 13, focus: () => [0, 51.4, 2.5] }; // close focus on skateboarder
  return { cInf: 10, focus: () => [0, 54.5, 1.5] };
};
