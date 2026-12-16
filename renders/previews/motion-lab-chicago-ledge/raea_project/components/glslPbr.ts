import * as THREE from "three";
import { staticFile } from "raea";

export interface GlslPbrSet {
  map: THREE.Texture;
  normalMap: THREE.Texture;
  roughnessMap: THREE.Texture;
}

export function loadStaticImage(url: string): Promise<HTMLImageElement | null> {
  return new Promise((resolve) => {
    const img = new Image();
    img.crossOrigin = "anonymous";
    img.onload = () => resolve(img);
    img.onerror = () => resolve(null);
    img.src = url;
  });
}

export function imageToTiledTexture(
  img: HTMLImageElement,
  srcUrl: string,
  repeat: [number, number] = [1, 1],
  srgb = false,
): THREE.Texture {
  // Always set userData.src so raea/sdk/r3f/src/export/record.tsx uses the static asset URL
  // directly rather than serializing HTMLCanvasElement/Image via toDataURL() per frame.
  const tex = new THREE.Texture(img);
  tex.userData.src = srcUrl;
  tex.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace;
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(repeat[0], repeat[1]);
  tex.needsUpdate = true;
  return tex;
}

export async function loadGlslPbrSet(
  preset: string,
  repeat: [number, number] = [1, 1],
): Promise<GlslPbrSet | null> {
  const albUrl = staticFile(`glsl/${preset}_albedo.png`);
  const nrmUrl = staticFile(`glsl/${preset}_normal.png`);
  const rghUrl = staticFile(`glsl/${preset}_roughness.png`);
  const [alb, nrm, rgh] = await Promise.all([
    loadStaticImage(albUrl),
    loadStaticImage(nrmUrl),
    loadStaticImage(rghUrl),
  ]);
  if (!alb || !nrm || !rgh) return null;
  return {
    map: imageToTiledTexture(alb, albUrl, repeat, true),
    normalMap: imageToTiledTexture(nrm, nrmUrl, repeat, false),
    roughnessMap: imageToTiledTexture(rgh, rghUrl, repeat, false),
  };
}
