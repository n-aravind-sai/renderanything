// Procedural Canvas2D painted textures for Taipei 101 Track A (cartoon-3d-short style).
import * as THREE from "three";

const rng = (seed: number) => {
  let s = (seed * 9301 + 49297) % 233280 || 1;
  return () => {
    s = (s * 16807) % 2147483647;
    return (s - 1) / 2147483646;
  };
};

const cache = new Map<string, THREE.CanvasTexture>();

export const ctex = (
  key: string,
  w: number,
  h: number,
  draw: (g: CanvasRenderingContext2D, r: () => number) => void,
) => {
  let t = cache.get(key);
  if (!t) {
    const cv = document.createElement("canvas");
    cv.width = w;
    cv.height = h;
    draw(cv.getContext("2d")!, rng(key.length * 131 + key.charCodeAt(0)));
    t = new THREE.CanvasTexture(cv);
    t.colorSpace = THREE.SRGBColorSpace;
    t.anisotropy = 8;
    t.wrapS = t.wrapT = THREE.RepeatWrapping;
    cache.set(key, t);
  }
  return t;
};

export const rep = (t: THREE.Texture, x: number, y: number) => {
  const c = t.clone();
  c.repeat.set(x, y);
  c.needsUpdate = true;
  return c;
};

/** Jade-teal Taipei 101 glass curtain wall with warm dark mullions */
export const towerGlassTex = () =>
  ctex("towerGlass", 512, 512, (g, r) => {
    g.fillStyle = "#3f8e8c";
    g.fillRect(0, 0, 512, 512);
    // Subtle vertical glass panel variance
    const cols = 8;
    const rows = 8;
    const cw = 512 / cols;
    const rh = 512 / rows;
    const tones = ["#3a8685", "#489b98", "#357c7b", "#54aba7"];
    for (let y = 0; y < rows; y++) {
      for (let x = 0; x < cols; x++) {
        g.fillStyle = tones[Math.floor(r() * tones.length)];
        g.fillRect(x * cw + 3, y * rh + 3, cw - 6, rh - 6);
        // Diagonal sky sheen on select panes
        if (r() < 0.45) {
          g.fillStyle = "rgba(215,248,245,0.22)";
          g.beginPath();
          g.moveTo(x * cw + 6, y * rh + rh - 6);
          g.lineTo(x * cw + cw * 0.65, y * rh + 6);
          g.lineTo(x * cw + cw - 6, y * rh + 6);
          g.lineTo(x * cw + cw * 0.35, y * rh + rh - 6);
          g.closePath();
          g.fill();
        }
      }
    }
    // Dark structural mullions & floor spandrel bands
    g.fillStyle = "#20383c";
    for (let x = 0; x <= cols; x++) g.fillRect(x * cw - 2, 0, 4, 512);
    for (let y = 0; y <= rows; y++) g.fillRect(0, y * rh - 3, 512, 6);
  });

/** Brushed warm golden steel panels for the 728-ton damper sphere */
export const goldDamperTex = () =>
  ctex("goldDamper", 512, 512, (g, r) => {
    g.fillStyle = "#e6a82e";
    g.fillRect(0, 0, 512, 512);
    // Horizontal stacked steel plate bands (the real damper is 41 welded steel plates!)
    const plates = 16;
    const ph = 512 / plates;
    for (let i = 0; i < plates; i++) {
      const shade = i % 2 === 0 ? "#eba92c" : "#de9a1e";
      g.fillStyle = shade;
      g.fillRect(0, i * ph + 2, 512, ph - 4);
      // Warm specular band
      g.fillStyle = "rgba(255,242,190,0.22)";
      g.fillRect(0, i * ph + 4, 512, 5);
      // Welded plate seam
      g.fillStyle = "#8a5610";
      g.fillRect(0, i * ph, 512, 3);
      // Rivet / bolt dots
      for (let bx = 16; bx < 512; bx += 32) {
        g.fillStyle = r() < 0.5 ? "#9c6214" : "#f7cb5c";
        g.beginPath();
        g.arc(bx, i * ph + ph * 0.5, 2.2, 0, Math.PI * 2);
        g.fill();
      }
    }
  });

/** Warm stone plaza pavers with subtle tile variation */
export const plazaStoneTex = () =>
  ctex("plazaStone", 512, 512, (g, r) => {
    g.fillStyle = "#968c7b";
    g.fillRect(0, 0, 512, 512);
    const cols = 8;
    const s = 512 / cols;
    const palette = ["#cfc6b4", "#c4baa8", "#d6cebd", "#bab09d"];
    for (let y = 0; y < cols; y++) {
      for (let x = 0; x < cols; x++) {
        g.fillStyle = palette[Math.floor(r() * palette.length)];
        g.fillRect(x * s + 2, y * s + 2, s - 4, s - 4);
        g.fillStyle = "rgba(255,255,255,0.12)";
        g.fillRect(x * s + 2, y * s + 2, s - 4, 4);
      }
    }
  });

/** Painted Taipei urban apartment/office block facade */
export const cityBlockTex = (key: string, base: string, trim: string) =>
  ctex(key, 512, 512, (g, r) => {
    g.fillStyle = base;
    g.fillRect(0, 0, 512, 512);
    const cols = 6;
    const rows = 8;
    const cw = 512 / cols;
    const rh = 512 / rows;
    for (let y = 0; y < rows; y++) {
      for (let x = 0; x < cols; x++) {
        const wx = x * cw + 12;
        const wy = y * rh + 10;
        const ww = cw - 24;
        const wh = rh - 20;
        g.fillStyle = trim;
        g.fillRect(wx - 3, wy - 3, ww + 6, wh + 6);
        g.fillStyle = r() < 0.25 ? "#f5d78c" : "#3a566b";
        g.fillRect(wx, wy, ww, wh);
      }
    }
    // subtle horizontal concrete ledges
    g.fillStyle = "rgba(35,30,40,0.22)";
    for (let y = 0; y < rows; y++) g.fillRect(0, y * rh, 512, 4);
  });

/** Observation deck wood floor planks */
export const deckWoodTex = () =>
  ctex("deckWood", 512, 512, (g, r) => {
    g.fillStyle = "#b57d48";
    g.fillRect(0, 0, 512, 512);
    const planks = 12;
    const ph = 512 / planks;
    const cols = ["#c48a52", "#b37943", "#ce945b", "#a9703c"];
    for (let i = 0; i < planks; i++) {
      g.fillStyle = cols[Math.floor(r() * cols.length)];
      g.fillRect(0, i * ph + 2, 512, ph - 3);
      g.fillStyle = "#4d311a";
      g.fillRect(0, i * ph, 512, 2);
    }
  });
