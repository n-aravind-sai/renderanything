/**
 * Reverse Decision unified GLB kit builder:
 *   Mesh2Motion (clip packing & auto-retargeting) + glTF-Transform (Draco stripping,
 *   grounding, height fitting, ComfyUI albedo binding, texture compression).
 *
 * Usage:
 *   node video_workflows/reverse_decision_raea/glb_kit_prep.mjs --spec prep_spec.json
 */

import fs from "node:fs";
import path from "node:path";
import { execFileSync } from "node:child_process";
import { createRequire } from "node:module";
import { pathToFileURL } from "node:url";

const HERE = path.dirname(new URL(import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, "$1"));
const RENDERANYTHING_ROOT = path.resolve(HERE, "..", "..");
const PIPELINE_ROOT = path.resolve(
  process.env.MOTION_LAB_PIPELINE_ROOT || path.join(RENDERANYTHING_ROOT, "..", "image_gen testing"),
);
const TOOLS_PKG = path.join(PIPELINE_ROOT, "repos", "tools", "package.json");
const TOOLS_NM = path.join(PIPELINE_ROOT, "repos", "tools", "node_modules");
const M2M_ROOT = path.resolve(process.env.MESH2MOTION_ROOT || path.join(PIPELINE_ROOT, "repos", "mesh2motion-app"));
const ESBUILD_JS = path.join(RENDERANYTHING_ROOT, "react-three-fiber", "node_modules", "esbuild", "lib", "main.js");

const require = createRequire(pathToFileURL(TOOLS_PKG).href);
const { NodeIO } = await import(pathToFileURL(require.resolve("@gltf-transform/core")).href);
const { ALL_EXTENSIONS } = await import(pathToFileURL(require.resolve("@gltf-transform/extensions")).href);
const funcs = await import(pathToFileURL(require.resolve("@gltf-transform/functions")).href);
const draco3d = (await import(pathToFileURL(require.resolve("draco3dgltf")).href)).default;
const { MeshoptSimplifier } = await import(pathToFileURL(require.resolve("meshoptimizer")).href);
const sharp = (await import(pathToFileURL(require.resolve("sharp")).href)).default;
const mikktspace = (await import(pathToFileURL(require.resolve("mikktspace")).href)).default;
const watlas = await import(pathToFileURL(require.resolve("watlas")).href);
const { build } = await import(pathToFileURL(ESBUILD_JS).href);

function parseArgs(argv) {
  const opts = { spec: null };
  for (let i = 0; i < argv.length; i++) {
    if (argv[i] === "--spec" && i + 1 < argv.length) opts.spec = argv[++i];
    else throw new Error(`Unknown or incomplete option: ${argv[i]}`);
  }
  if (!opts.spec) {
    throw new Error("Usage: node glb_kit_prep.mjs --spec <spec.json>");
  }
  return opts;
}

async function createIO() {
  await MeshoptSimplifier.ready;
  await mikktspace.ready;
  if (watlas.ready) await watlas.ready;
  return new NodeIO()
    .registerExtensions(ALL_EXTENSIONS)
    .registerDependencies({
      "draco3d.decoder": await draco3d.createDecoderModule(),
      "draco3d.encoder": await draco3d.createEncoderModule(),
    });
}

function stripCompressionExtensions(doc) {
  for (const ext of doc.getRoot().listExtensionsUsed()) {
    const name = ext.extensionName;
    if (name === "KHR_draco_mesh_compression" || name === "EXT_meshopt_compression" || name === "KHR_texture_basisu") {
      ext.dispose();
    }
  }
}

function sanitizeThreeNodeName(name) {
  return String(name).replace(/\s/g, "_").replace(/[\[\].:/]/g, "");
}

function copyAnimationsByNodeName(origDoc, animDoc) {
  for (const oldAnim of origDoc.getRoot().listAnimations()) {
    oldAnim.dispose();
  }
  const nodeByName = new Map();
  for (const n of origDoc.getRoot().listNodes()) {
    const raw = n.getName();
    if (!raw) continue;
    if (!nodeByName.has(raw)) nodeByName.set(raw, n);
    const san = sanitizeThreeNodeName(raw);
    if (san && !nodeByName.has(san)) nodeByName.set(san, n);
  }
  const buf = origDoc.getRoot().listBuffers()[0] || origDoc.createBuffer("anim_buf");
  for (const srcAnim of animDoc.getRoot().listAnimations()) {
    const dstAnim = origDoc.createAnimation(srcAnim.getName());
    const samplerMap = new Map();
    for (const srcChan of srcAnim.listChannels()) {
      const srcTarget = srcChan.getTargetNode();
      const targetName = srcTarget?.getName();
      if (!targetName) continue;
      const dstTarget = nodeByName.get(targetName) || nodeByName.get(sanitizeThreeNodeName(targetName));
      if (!dstTarget) continue;
      const srcSamp = srcChan.getSampler();
      if (!srcSamp) continue;
      let dstSamp = samplerMap.get(srcSamp);
      if (!dstSamp) {
        const srcIn = srcSamp.getInput();
        const srcOut = srcSamp.getOutput();
        if (!srcIn || !srcOut) continue;
        const dstIn = origDoc.createAccessor()
          .setBuffer(buf)
          .setType(srcIn.getType())
          .setArray(srcIn.getArray().slice());
        const dstOut = origDoc.createAccessor()
          .setBuffer(buf)
          .setType(srcOut.getType())
          .setArray(srcOut.getArray().slice());
        dstSamp = origDoc.createAnimationSampler()
          .setInput(dstIn)
          .setOutput(dstOut)
          .setInterpolation(srcSamp.getInterpolation());
        dstAnim.addSampler(dstSamp);
        samplerMap.set(srcSamp, dstSamp);
      }
      const dstChan = origDoc.createAnimationChannel()
        .setTargetNode(dstTarget)
        .setTargetPath(srcChan.getTargetPath())
        .setSampler(dstSamp);
      dstAnim.addChannel(dstChan);
    }
  }
}

function measureDocument(doc) {
  const root = doc.getRoot();
  const scene = root.getDefaultScene() || root.listScenes()[0];
  const bounds = scene ? funcs.getBounds(scene) : { min: [0, 0, 0], max: [0, 0, 0] };
  const dims = [
    +(bounds.max[0] - bounds.min[0]).toFixed(4),
    +(bounds.max[1] - bounds.min[1]).toFixed(4),
    +(bounds.max[2] - bounds.min[2]).toFixed(4),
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
  const animations = root.listAnimations().map((anim) => {
    let maxTime = 0;
    for (const sampler of anim.listSamplers()) {
      const input = sampler.getInput();
      if (input && input.getCount() > 0) {
        const arr = input.getArray();
        if (arr && arr.length > 0) {
          maxTime = Math.max(maxTime, Number(arr[arr.length - 1]));
        }
      }
    }
    return { name: anim.getName(), duration: +maxTime.toFixed(4), channels: anim.listChannels().length };
  });
  return {
    bounds,
    dims,
    triangles,
    skins: root.listSkins().length,
    materials: root.listMaterials().length,
    textures: root.listTextures().length,
    animations,
  };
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

function rotateRootY(yawRad) {
  return (doc) => {
    if (!Number.isFinite(yawRad) || Math.abs(yawRad) < 1e-6) return;
    const root = doc.getRoot();
    const scene = root.getDefaultScene() || root.listScenes()[0];
    if (!scene) return;
    const half = yawRad / 2;
    const wrapper = doc.createNode("RaeaFacingYaw").setRotation([0, Math.sin(half), 0, Math.cos(half)]);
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

async function ensureRetargetBundle() {
  const srcTs = path.join(HERE, "mesh2motion_retarget.ts");
  const cacheDir = path.join(HERE, ".cache");
  const outMjs = path.join(cacheDir, "mesh2motion_retarget.mjs");
  fs.mkdirSync(cacheDir, { recursive: true });
  const needsBuild = !fs.existsSync(outMjs) || fs.statSync(srcTs).mtimeMs > fs.statSync(outMjs).mtimeMs;
  if (!needsBuild) return outMjs;

  await build({
    entryPoints: [srcTs],
    bundle: true,
    format: "esm",
    platform: "node",
    outfile: outMjs,
    nodePaths: [TOOLS_NM],
    alias: {
      "@m2m": path.join(M2M_ROOT, "src"),
      three: path.join(TOOLS_NM, "three"),
    },
    banner: {
      js: 'import { createRequire as __cr } from "node:module"; const require = __cr(import.meta.url);',
    },
    logLevel: "warning",
  });
  return outMjs;
}

function resolveMesh2MotionModel(ref) {
  const m2mAssets = path.join(M2M_ROOT, "static", "assets");
  const manifest = JSON.parse(fs.readFileSync(path.join(m2mAssets, "manifest.json"), "utf-8"));
  const body = ref.replace(/^mesh2motion:/i, "").trim();
  const [rigRaw, varRaw] = body.split("/");
  const rigKey = rigRaw.toLowerCase();
  const rig = manifest.rigs?.[rigKey];
  if (!rig) throw new Error(`Unknown Mesh2Motion rig ${JSON.stringify(rigKey)} in ${JSON.stringify(ref)}`);
  let relFile = rig.model?.file;
  if (varRaw && varRaw.toLowerCase() !== "default") {
    const targetVar = varRaw.toLowerCase();
    const match = (rig.variations ?? []).find((v) => v.name.toLowerCase() === targetVar);
    if (!match) {
      const avail = (rig.variations ?? []).map((v) => v.name).join(", ");
      throw new Error(`Variation ${JSON.stringify(varRaw)} not found in Mesh2Motion rig ${rigKey}. Available: ${avail}`);
    }
    relFile = match.file;
  }
  if (!relFile) throw new Error(`Mesh2Motion rig ${rigKey} has no model file`);
  return {
    glbPath: path.join(m2mAssets, relFile),
    rigKey,
    credit: `Mesh2Motion ${rigKey}${varRaw ? `/${varRaw}` : ""} (CC0/CC-BY asset manifest)`,
  };
}

async function main() {
  const opts = parseArgs(process.argv.slice(2));
  const spec = JSON.parse(fs.readFileSync(opts.spec, "utf-8").replace(/^\uFEFF/, ""));
  const io = await createIO();

  let inputGlb = spec.input_glb;
  let inferredCredit = spec.credit || "";
  if (spec.mesh2motion_model) {
    const resolved = resolveMesh2MotionModel(spec.mesh2motion_model);
    inputGlb = resolved.glbPath;
    if (!inferredCredit) inferredCredit = resolved.credit;
    if (!spec.skeleton_type) spec.skeleton_type = resolved.rigKey;
  }
  if (!inputGlb || !fs.existsSync(inputGlb)) {
    throw new Error(`Input GLB not found: ${inputGlb}`);
  }

  let workingInput = inputGlb;
  let retargetReport = null;
  const scratchDir = path.join(path.dirname(path.resolve(spec.output_glb)), "_prep_tmp");
  fs.mkdirSync(scratchDir, { recursive: true });

  try {
    // Strip Draco/Meshopt + textures on a temporary copy so Three.js GLTFLoader runs headlessly in Node,
    // then merge retargeted/packed animations back onto the untouched original GLB.
    let animDonorDoc = null;
    if (Array.isArray(spec.clips) && spec.clips.length > 0) {
      const preDoc = await io.read(workingInput);
      stripCompressionExtensions(preDoc);
      for (const tex of preDoc.getRoot().listTextures()) tex.dispose();
      const nodeReadyGlb = path.join(scratchDir, `${spec.id || "asset"}_notex.glb`);
      await io.write(nodeReadyGlb, preDoc);

      const bundlePath = await ensureRetargetBundle();
      const retargetedGlb = path.join(scratchDir, `${spec.id || "asset"}_packed.glb`);
      const retargetCfgPath = path.join(scratchDir, `${spec.id || "asset"}_retarget_cfg.json`);
      const retargetReportPath = path.join(scratchDir, `${spec.id || "asset"}_retarget_report.json`);

      fs.writeFileSync(
        retargetCfgPath,
        JSON.stringify(
          {
            m2m_assets_dir: path.join(M2M_ROOT, "static", "assets"),
            target_glb: nodeReadyGlb,
            output_glb: retargetedGlb,
            skeleton_type: spec.skeleton_type || "human",
            root_correction_x_degrees: spec.root_correction_x_degrees || 0,
            clips: spec.clips,
            report_out: retargetReportPath,
          },
          null,
          2,
        ),
        "utf-8",
      );
      const stdout = execFileSync(process.execPath, [bundlePath, retargetCfgPath], { encoding: "utf-8" });
      retargetReport = JSON.parse(stdout.trim().split(/\r?\n/).pop());
      animDonorDoc = await io.read(retargetedGlb);
    }

    const doc = await io.read(workingInput);
    const before = measureDocument(doc);
    stripCompressionExtensions(doc);
    if (animDonorDoc) {
      copyAnimationsByNodeName(doc, animDonorDoc);
    }

    if (spec.strip_animations) {
      for (const anim of doc.getRoot().listAnimations()) anim.dispose();
    }

    const transforms = [funcs.dedup(), funcs.prune()];
    const isAnimated = doc.getRoot().listAnimations().length > 0 || doc.getRoot().listSkins().length > 0;

    if (!isAnimated && Number.isFinite(spec.simplify) && spec.simplify > 0 && spec.simplify < 1) {
      transforms.push(
        funcs.weld(),
        funcs.simplify({ simplifier: MeshoptSimplifier, ratio: spec.simplify, error: spec.error ?? 0.01 }),
      );
    }

    if (spec.albedo && needsUvUnwrap(doc)) {
      transforms.push(funcs.unwrap({ watlas, overwrite: false }));
    }
    if (spec.albedo) {
      transforms.push(bindAlbedoTexture(spec.albedo, spec.roughness, spec.metalness));
      transforms.push(funcs.tangents({ mikktspace }));
    }

    if (Number.isFinite(spec.facing_yaw_deg) && Math.abs(spec.facing_yaw_deg) > 1e-4) {
      transforms.push(rotateRootY((spec.facing_yaw_deg * Math.PI) / 180));
    }

    if (Number.isFinite(spec.height_m) && spec.height_m > 0) {
      transforms.push(fitToHeight(spec.height_m));
    }

    if (!isAnimated) {
      transforms.push(funcs.flatten());
      if (spec.keep_parts !== true) transforms.push(funcs.join({ keepNamed: false }));
    }

    const pivot = spec.pivot ?? "below";
    if (pivot && pivot !== "none") {
      transforms.push(funcs.center({ pivot }));
    }

    const maxTex = Number(spec.max_tex ?? 1024);
    const textures = doc.getRoot().listTextures();
    const needsTexCompress = Number.isFinite(maxTex) && maxTex > 0 && textures.some((t) => {
      const sz = t.getSize();
      const mime = t.getMimeType();
      return (sz && (sz[0] > maxTex || sz[1] > maxTex)) || (mime !== "image/png" && mime !== "image/jpeg");
    });
    if (needsTexCompress) {
      transforms.push(funcs.textureCompress({ encoder: sharp, targetFormat: "png", resize: [maxTex, maxTex] }));
    }

    transforms.push(funcs.dedup(), funcs.prune());
    await doc.transform(...transforms);

    fs.mkdirSync(path.dirname(path.resolve(spec.output_glb)), { recursive: true });
    await io.write(spec.output_glb, doc);

    const after = measureDocument(doc);
    const report = {
      id: spec.id || path.basename(spec.output_glb, ".glb"),
      input: path.resolve(inputGlb),
      output: path.resolve(spec.output_glb),
      outputBytes: fs.statSync(spec.output_glb).size,
      credit: inferredCredit,
      before,
      after,
      retarget: retargetReport,
    };
    if (spec.meta_out) {
      fs.mkdirSync(path.dirname(path.resolve(spec.meta_out)), { recursive: true });
      fs.writeFileSync(spec.meta_out, JSON.stringify(report, null, 2), "utf-8");
    }
    console.log(JSON.stringify(report));
  } finally {
    fs.rmSync(scratchDir, { recursive: true, force: true });
  }
}

main().catch((err) => {
  console.error(err?.stack || String(err));
  process.exit(1);
});
