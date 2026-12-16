/**
 * Headless Mesh2Motion clip packer & swing-twist retargeter for Node.js.
 *
 * Bundled on-demand by glb_kit_prep.mjs with esbuild (aliasing `three` and pointing
 * `__M2M_ROOT__` to the local Mesh2Motion checkout).
 */

import fs from "node:fs";
import path from "node:path";
import * as THREE from "three";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import { GLTFExporter } from "three/examples/jsm/exporters/GLTFExporter.js";
import { MeshoptDecoder } from "three/examples/jsm/libs/meshopt_decoder.module.js";

// Mesh2Motion core modules (resolved via M2M_SRC alias or relative path at bundle time)
import { AnimationRetargetService } from "@m2m/retarget/AnimationRetargetService.ts";
import { BoneAutoMapper } from "@m2m/retarget/bone-automap/BoneAutoMapper.ts";
import { TargetBoneMappingType } from "@m2m/retarget/bone-automap/TargetBoneMappingType.ts";
import { RetargetUtils } from "@m2m/retarget/RetargetUtils.ts";
import { SkeletonType } from "@m2m/lib/enums/SkeletonType.ts";
import { ExportAnimationCleanupService } from "@m2m/lib/processes/export-to-file/ExportAnimationCleanupService.ts";
import { GlbSkinCleanupService } from "@m2m/lib/processes/export-to-file/GlbSkinCleanupService.ts";

// GLTFExporter inside Node uses FileReader to serialize the binary ArrayBuffer.
(globalThis as Record<string, unknown>).self ??= globalThis;
(globalThis as Record<string, unknown>).FileReader ??= class {
  result: ArrayBuffer | null = null;
  onloadend: (() => void) | null = null;
  readAsArrayBuffer(blob: Blob) {
    blob.arrayBuffer().then((buf) => {
      this.result = buf;
      this.onloadend?.();
    });
  }
};

interface ClipSpec {
  id: string;
  mesh2motion?: string; // "<rig>:<anim_name>", e.g. "human:Walk" or "fox:Idle"
  source_glb?: string;
  source_clip?: string;
  native?: string; // Keep/rename an existing clip on the target GLB
  skeleton_type?: string; // Optional override ("human", "fox", "bird", ...)
}

interface RetargetConfig {
  m2m_assets_dir: string;
  target_glb: string;
  output_glb: string;
  skeleton_type?: string;
  root_correction_x_degrees?: number;
  clips: ClipSpec[];
  report_out?: string;
}

interface ManifestAnim {
  name: string;
  file: string;
  duration?: number;
  loop?: boolean;
}

interface ManifestRigEntry {
  skeleton?: { file: string };
  model?: { file: string };
  animations?: ManifestAnim[];
}

function toArrayBuffer(buf: Buffer): ArrayBuffer {
  return buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength);
}

async function parseGlb(glbPath: string) {
  await MeshoptDecoder.ready;
  const loader = new GLTFLoader();
  loader.setMeshoptDecoder(MeshoptDecoder);
  const data = toArrayBuffer(fs.readFileSync(glbPath));
  return await loader.parseAsync(data, path.dirname(glbPath) + path.sep);
}

function skeletonEnum(rigKey: string): SkeletonType {
  const k = rigKey.toLowerCase();
  if (k === "human") return SkeletonType.Human;
  if (k === "fox" || k === "cat" || k === "dog" || k === "quadruped") return SkeletonType.Fox;
  if (k === "bird") return SkeletonType.Bird;
  if (k === "dragon") return SkeletonType.Dragon;
  if (k === "horse") return SkeletonType.Horse;
  if (k === "kaiju" || k === "trex") return SkeletonType.Kaiju;
  if (k === "shark") return SkeletonType.Shark;
  if (k === "snake") return SkeletonType.Snake;
  if (k === "spider") return SkeletonType.Spider;
  return SkeletonType.Human;
}

function resolveManifestAnimation(
  manifest: { rigs: Record<string, ManifestRigEntry> },
  assetsDir: string,
  ref: string,
): { rigKey: string; animPath: string; skeletonPath: string; meta: ManifestAnim } {
  const sep = ref.indexOf(":");
  if (sep <= 0) {
    throw new Error(`Invalid mesh2motion clip ref ${JSON.stringify(ref)}; expected "<rig>:<clipName>"`);
  }
  const rigKey = ref.slice(0, sep).trim().toLowerCase();
  const clipQuery = ref.slice(sep + 1).trim().toLowerCase();
  const rig = manifest.rigs?.[rigKey];
  if (!rig) {
    throw new Error(`Unknown Mesh2Motion rig ${JSON.stringify(rigKey)} in ${JSON.stringify(ref)}`);
  }
  const anims = rig.animations ?? [];
  const match =
    anims.find((a) => a.name.toLowerCase() === clipQuery) ??
    anims.find((a) => path.basename(a.file, ".glb").toLowerCase() === clipQuery) ??
    anims.find((a) => a.name.toLowerCase().replace(/[\s_-]+/g, "") === clipQuery.replace(/[\s_-]+/g, ""));
  if (!match) {
    const sample = anims.slice(0, 15).map((a) => a.name).join(", ");
    throw new Error(`Animation ${JSON.stringify(clipQuery)} not found in Mesh2Motion rig ${rigKey}. Sample: ${sample}`);
  }
  const skelRel = rig.skeleton?.file ?? rig.model?.file;
  if (!skelRel) {
    throw new Error(`Mesh2Motion rig ${rigKey} has no skeleton.glb or model.glb in manifest.json`);
  }
  return {
    rigKey,
    animPath: path.join(assetsDir, match.file),
    skeletonPath: path.join(assetsDir, skelRel),
    meta: match,
  };
}

function collectBoneNames(root: THREE.Object3D): string[] {
  const names: string[] = [];
  root.traverse((obj) => {
    if ((obj as THREE.Bone).isBone || obj.type === "Bone") {
      names.push(obj.name);
    }
  });
  return names;
}

function findMatchingClip(clips: THREE.AnimationClip[], wanted?: string): THREE.AnimationClip {
  if (!clips.length) {
    throw new Error("Source GLB contains no animations");
  }
  if (!wanted) return clips[0];
  const w = wanted.toLowerCase();
  const found =
    clips.find((c) => c.name.toLowerCase() === w) ??
    clips.find((c) => c.name.toLowerCase().endsWith(w)) ??
    clips.find((c) => c.name.toLowerCase().includes(w));
  if (!found) {
    throw new Error(`Clip ${JSON.stringify(wanted)} not found; available: ${clips.map((c) => c.name).join(", ")}`);
  }
  return found;
}

function sanitizeNativeClipTracks(clip: THREE.AnimationClip, targetRoot: THREE.Object3D): THREE.AnimationClip {
  const cloned = clip.clone();
  const cleanTracks: THREE.KeyframeTrack[] = [];
  for (const track of cloned.tracks) {
    const parsed = THREE.PropertyBinding.parseTrackName(track.name);
    const nodeName = parsed.nodeName;
    if (!nodeName || THREE.PropertyBinding.findNode(targetRoot, nodeName)) {
      cleanTracks.push(track);
    }
  }
  return new THREE.AnimationClip(cloned.name, cloned.duration, cleanTracks);
}

async function main() {
  const cfgPath = process.argv[2];
  if (!cfgPath) {
    throw new Error("Usage: node mesh2motion_retarget.mjs <config.json>");
  }
  const cfg: RetargetConfig = JSON.parse(fs.readFileSync(cfgPath, "utf-8"));
  const manifestPath = path.join(cfg.m2m_assets_dir, "manifest.json");
  const manifest = JSON.parse(fs.readFileSync(manifestPath, "utf-8"));

  const targetGltf = await parseGlb(cfg.target_glb);
  const targetScene = targetGltf.scene;
  const nativeClips = targetGltf.animations ?? [];

  let hasSkinnedMesh = false;
  targetScene.traverse((obj) => {
    if ((obj as THREE.SkinnedMesh).isSkinnedMesh || obj.type === "SkinnedMesh") {
      hasSkinnedMesh = true;
    }
  });
  const targetBoneNames = collectBoneNames(targetScene);
  const packedClips: THREE.AnimationClip[] = [];
  const clipReport: Array<Record<string, unknown>> = [];
  const sourceSkeletonCache = new Map<string, THREE.Group>();
  const service = AnimationRetargetService.getInstance();

  if (hasSkinnedMesh) {
    // Freshly parsed GLBs are already at rest; calling reset_skinned_mesh_to_rest_pose()
    // can overwrite Blender/FBX axis-fix root bones whose boneInverses differ from parent locals.
    service.set_target_armature(targetScene);
    service.set_root_correction_x_degrees(cfg.root_correction_x_degrees ?? 0);
  }

  for (const spec of cfg.clips) {
    if (spec.native !== undefined) {
      const src = findMatchingClip(nativeClips, spec.native || spec.id);
      const out = sanitizeNativeClipTracks(src, targetScene);
      out.name = spec.id;
      packedClips.push(out);
      clipReport.push({ id: spec.id, mode: "native", source: src.name, duration: +out.duration.toFixed(4) });
      continue;
    }

    let animGlbPath: string;
    let skeletonGlbPath: string | null = null;
    let rigKey = (spec.skeleton_type ?? cfg.skeleton_type ?? "human").toLowerCase();
    let wantedClip = spec.source_clip;

    if (spec.mesh2motion) {
      const resolved = resolveManifestAnimation(manifest, cfg.m2m_assets_dir, spec.mesh2motion);
      rigKey = resolved.rigKey;
      animGlbPath = resolved.animPath;
      skeletonGlbPath = resolved.skeletonPath;
      wantedClip = resolved.meta.name;
    } else if (spec.source_glb) {
      animGlbPath = spec.source_glb;
    } else {
      throw new Error(`Clip ${JSON.stringify(spec.id)} needs 'native', 'mesh2motion', or 'source_glb'`);
    }

    const animGltf = await parseGlb(animGlbPath);
    const sourceClip = findMatchingClip(animGltf.animations ?? [], wantedClip);

    if (!hasSkinnedMesh) {
      const out = sanitizeNativeClipTracks(sourceClip, targetScene);
      out.name = spec.id;
      packedClips.push(out);
      clipReport.push({ id: spec.id, mode: "direct_node", duration: +out.duration.toFixed(4) });
      continue;
    }

    let sourceArmature = skeletonGlbPath ? sourceSkeletonCache.get(skeletonGlbPath) : undefined;
    if (!sourceArmature) {
      if (skeletonGlbPath) {
        const skelGltf = await parseGlb(skeletonGlbPath);
        sourceArmature = skelGltf.scene;
        sourceSkeletonCache.set(skeletonGlbPath, sourceArmature);
      } else {
        sourceArmature = animGltf.scene;
      }
    }

    const sourceBoneNames = collectBoneNames(sourceArmature);
    const mappingType = BoneAutoMapper.detect_mapping_type(sourceBoneNames, targetBoneNames);

    if (mappingType === TargetBoneMappingType.Mesh2Motion) {
      const cloned = sourceClip.clone();
      cloned.name = spec.id;
      packedClips.push(cloned);
      clipReport.push({
        id: spec.id,
        mode: "mesh2motion_direct",
        source: spec.mesh2motion ?? animGlbPath,
        duration: +cloned.duration.toFixed(4),
      });
      continue;
    }

    const boneMappings = BoneAutoMapper.auto_map_bones(sourceArmature, targetScene, mappingType);
    if (boneMappings.size === 0) {
      throw new Error(
        `Could not auto-map any bones from ${rigKey} (${sourceBoneNames.slice(0, 6).join(",")}) ` +
        `to target (${targetBoneNames.slice(0, 6).join(",")})`,
      );
    }

    service.reset_target_to_rest_pose();
    service.set_source_armature(sourceArmature);
    service.set_skeleton_type(skeletonEnum(rigKey));
    service.set_target_mapping_type(mappingType);
    service.set_bone_mappings(boneMappings);

    const retargeted = service.retarget_animation_clip(sourceClip);
    retargeted.name = spec.id;
    packedClips.push(retargeted);
    clipReport.push({
      id: spec.id,
      mode: "retargeted",
      mapping_type: String(mappingType),
      mapped_bones: boneMappings.size,
      bone_map_sample: Object.fromEntries([...boneMappings.entries()].slice(0, 12)),
      source: spec.mesh2motion ?? animGlbPath,
      duration: +retargeted.duration.toFixed(4),
    });
  }

  if (hasSkinnedMesh) {
    service.reset_target_to_rest_pose();
    ExportAnimationCleanupService.clean_clips_for_export(packedClips, [targetScene]);
  }

  const exporter = new GLTFExporter();
  const rawBinary = await exporter.parseAsync(targetScene, {
    binary: true,
    animations: packedClips,
  });
  if (!(rawBinary instanceof ArrayBuffer)) {
    throw new Error("Expected binary GLB ArrayBuffer from GLTFExporter");
  }
  const fixedBinary = GlbSkinCleanupService.remove_skin_skeleton_properties(rawBinary);

  fs.mkdirSync(path.dirname(path.resolve(cfg.output_glb)), { recursive: true });
  fs.writeFileSync(cfg.output_glb, Buffer.from(fixedBinary));

  const report = {
    target_glb: path.resolve(cfg.target_glb),
    output_glb: path.resolve(cfg.output_glb),
    has_skinned_mesh: hasSkinnedMesh,
    target_bones: targetBoneNames.length,
    clips: clipReport,
  };
  if (cfg.report_out) {
    fs.mkdirSync(path.dirname(path.resolve(cfg.report_out)), { recursive: true });
    fs.writeFileSync(cfg.report_out, JSON.stringify(report, null, 2), "utf-8");
  }
  console.log(JSON.stringify(report));
}

main().catch((err) => {
  console.error(err?.stack || String(err));
  process.exit(1);
});
