/**
 * glTF-Transform GLB hygiene, simplification, grounding, and ComfyUI texture binding CLI.
 *
 * Usage:
 *   node gltf_prep.mjs --check
 *   node gltf_prep.mjs --input in.glb --output out.glb [options]
 */

import fs from "node:fs";
import path from "node:path";
import { NodeIO } from "@gltf-transform/core";
import { ALL_EXTENSIONS } from "@gltf-transform/extensions";
import * as funcs from "@gltf-transform/functions";
import draco3d from "draco3dgltf";
import { MeshoptSimplifier } from "meshoptimizer";
import sharp from "sharp";
import mikktspace from "mikktspace";
import * as watlas from "watlas";

function parseArgs(argv) {
  const opts = {
    pivot: "below",
    maxTex: 1024,
    simplify: null,
    error: 0.01,
    height: null,
    albedo: null,
    roughness: null,
    metalness: null,
    metaOut: null,
    joinStatic: true,
    stripAnim: false,
  };
  for (let i = 0; i < argv.length; i++) {
    const flag = argv[i];
    const next = () => {
      if (i + 1 >= argv.length) throw new Error(`Missing value for ${flag}`);
      return argv[++i];
    };
    if (flag === "--input") opts.input = next();
    else if (flag === "--output") opts.output = next();
    else if (flag === "--pivot") opts.pivot = next();
    else if (flag === "--height") opts.height = Number(next());
    else if (flag === "--simplify") opts.simplify = Number(next());
    else if (flag === "--error") opts.error = Number(next());
    else if (flag === "--max-tex") opts.maxTex = Number(next());
    else if (flag === "--albedo") opts.albedo = next();
    else if (flag === "--roughness") opts.roughness = Number(next());
    else if (flag === "--metalness") opts.metalness = Number(next());
    else if (flag === "--meta-out") opts.metaOut = next();
    else if (flag === "--no-join") opts.joinStatic = false;
    else if (flag === "--strip-anim") opts.stripAnim = true;
    else throw new Error(`Unknown option: ${flag}`);
  }
  if (!opts.input || !opts.output) {
    throw new Error("Usage: node gltf_prep.mjs --input IN.glb --output OUT.glb [options]");
  }
  return opts;
}

function measureDocument(doc) {
  const root = doc.getRoot();
  const scene = root.getDefaultScene() || root.listScenes()[0];
  const bounds = scene ? funcs.getBounds(scene) : { min: [0, 0, 0], max: [0, 0, 0] };
  const dims = [
    bounds.max[0] - bounds.min[0],
    bounds.max[1] - bounds.min[1],
    bounds.max[2] - bounds.min[2],
  ];
  let triangles = 0;
  for (const mesh of root.listMeshes()) {
    for (const prim of mesh.listPrimitives()) {
      const indices = prim.getIndices();
      const pos = prim.getAttribute("POSITION");
      if (indices) triangles += Math.floor(indices.getCount() / 3);
      else if (pos) triangles += Math.floor(pos.getCount() / 3);
    }
  }
  return { bounds, dims, triangles, materials: root.listMaterials().length, textures: root.listTextures().length };
}

function fitToHeight(targetHeight) {
  return (doc) => {
    if (!Number.isFinite(targetHeight) || targetHeight <= 0) return;
    const root = doc.getRoot();
    const scene = root.getDefaultScene() || root.listScenes()[0];
    if (!scene) return;
    const bounds = funcs.getBounds(scene);
    const currentHeight = bounds.max[1] - bounds.min[1];
    if (currentHeight <= 1e-6) return;
    const factor = targetHeight / currentHeight;
    const wrapper = doc.createNode("RaeaHeightScale").setScale([factor, factor, factor]);
    for (const child of scene.listChildren()) {
      scene.removeChild(child);
      wrapper.addChild(child);
    }
    scene.addChild(wrapper);
  };
}

function bindAlbedoTexture(albedoPath, roughnessVal, metalnessVal) {
  return async (doc) => {
    const imgBytes = fs.readFileSync(albedoPath);
    const ext = path.extname(albedoPath).toLowerCase();
    const mimeType = ext === ".jpg" || ext === ".jpeg" ? "image/jpeg" : "image/png";
    const tex = doc.createTexture(path.basename(albedoPath)).setImage(imgBytes).setMimeType(mimeType);
    const root = doc.getRoot();
    let mats = root.listMaterials();
    if (mats.length === 0) {
      mats = [doc.createMaterial("ComfyMaterial")];
      for (const mesh of root.listMeshes()) {
        for (const prim of mesh.listPrimitives()) prim.setMaterial(mats[0]);
      }
    }
    for (const mat of mats) {
      mat.setBaseColorTexture(tex).setBaseColorFactor([1, 1, 1, 1]);
      if (Number.isFinite(roughnessVal)) mat.setRoughnessFactor(roughnessVal);
      if (Number.isFinite(metalnessVal)) mat.setMetallicFactor(metalnessVal);
    }
  };
}

function needsUvUnwrap(doc) {
  for (const mesh of doc.getRoot().listMeshes()) {
    for (const prim of mesh.listPrimitives()) {
      if (!prim.getAttribute("TEXCOORD_0")) return true;
    }
  }
  return false;
}

async function main() {
  const args = process.argv.slice(2);
  const checkOnly = args.length === 1 && args[0] === "--check";
  const opts = checkOnly ? null : parseArgs(args);
  await MeshoptSimplifier.ready;
  await mikktspace.ready;
  if (watlas.ready) await watlas.ready;

  const io = new NodeIO()
    .registerExtensions(ALL_EXTENSIONS)
    .registerDependencies({
      "draco3d.decoder": await draco3d.createDecoderModule(),
      "draco3d.encoder": await draco3d.createEncoderModule(),
    });

  if (checkOnly) {
    console.log("GLB preparation tools ready.");
    return;
  }

  const doc = await io.read(opts.input);
  const before = measureDocument(doc);

  // Strip compressed/proprietary extensions so raea and Three.js GLTFLoader load cleanly without decoders.
  for (const ext of doc.getRoot().listExtensionsUsed()) {
    const name = ext.extensionName;
    if (name === "KHR_draco_mesh_compression" || name === "EXT_meshopt_compression" || name === "KHR_texture_basisu") {
      ext.dispose();
    }
  }

  if (opts.stripAnim) {
    for (const anim of doc.getRoot().listAnimations()) anim.dispose();
  }

  const transforms = [funcs.dedup(), funcs.prune()];

  if (Number.isFinite(opts.simplify) && opts.simplify > 0 && opts.simplify < 1) {
    transforms.push(
      funcs.weld(),
      funcs.simplify({ simplifier: MeshoptSimplifier, ratio: opts.simplify, error: opts.error }),
    );
  }

  if (opts.albedo && needsUvUnwrap(doc)) {
    transforms.push(funcs.unwrap({ watlas, overwrite: false }));
  }

  if (opts.albedo) {
    transforms.push(bindAlbedoTexture(opts.albedo, opts.roughness, opts.metalness));
    transforms.push(funcs.tangents({ mikktspace }));
  }

  const isAnimated = doc.getRoot().listAnimations().length > 0 || doc.getRoot().listSkins().length > 0;
  if (Number.isFinite(opts.height) && opts.height > 0) {
    transforms.push(fitToHeight(opts.height));
  }
  if (!isAnimated) {
    transforms.push(funcs.flatten());
    if (opts.joinStatic) transforms.push(funcs.join({ keepNamed: false }));
  }

  if (opts.pivot && opts.pivot !== "none") {
    transforms.push(funcs.center({ pivot: opts.pivot }));
  }

  if (Number.isFinite(opts.maxTex) && opts.maxTex > 0 && doc.getRoot().listTextures().length > 0) {
    transforms.push(
      funcs.textureCompress({
        encoder: sharp,
        targetFormat: "png",
        resize: [opts.maxTex, opts.maxTex],
      }),
    );
  }

  transforms.push(funcs.dedup(), funcs.prune());
  await doc.transform(...transforms);

  fs.mkdirSync(path.dirname(path.resolve(opts.output)), { recursive: true });
  await io.write(opts.output, doc);

  const after = measureDocument(doc);
  const report = {
    input: path.relative(process.cwd(), opts.input).split(path.sep).join("/"),
    output: path.relative(process.cwd(), opts.output).split(path.sep).join("/"),
    inputBytes: fs.statSync(opts.input).size,
    outputBytes: fs.statSync(opts.output).size,
    before,
    after,
  };
  if (opts.metaOut) {
    fs.mkdirSync(path.dirname(path.resolve(opts.metaOut)), { recursive: true });
    fs.writeFileSync(opts.metaOut, JSON.stringify(report, null, 2), "utf-8");
  }
  console.log(JSON.stringify(report));
}

main().catch((err) => {
  console.error(err?.stack || String(err));
  process.exit(1);
});
