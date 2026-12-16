import type { ReactNode } from "react";
import {
  AbsoluteFill,
  Audio,
  Composition,
  Sequence,
  getInputProps,
  registerRoot,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "raea";
import { Bloom, Fog, ImagePlane, Model, Shadows, ToneMapping } from "raea/3d";
import { Camera3d } from "raea/camera";
import { LinearRgba, Srgba } from "raea/color";
import { AmbientLight, DirectionalLight } from "raea/light";
import { Affine2 } from "raea/math";
import { Cuboid, Mesh3d } from "raea/mesh";
import { StandardMaterial, ToonMaterial } from "raea/pbr";
import { Quat, Transform } from "raea/transform";
import manifest from "./data/scene_manifest.json";
import timingData from "./data/timing.json";
import wordsData from "./data/words.json";

type V3 = [number, number, number];

interface CamSpec {
  pos?: V3;
  toPos?: V3;
  target?: V3;
  toTarget?: V3;
  fov?: number;
  toFov?: number;
  shake?: number;
}

interface ActorBeatSpec {
  visible?: boolean;
  clip?: string;
  loop?: boolean;
  speed?: number;
  offsetSec?: number;
  reverse?: boolean;
  position?: V3;
  moveTo?: V3;
  rotation?: V3; // radians [rx, ry, rz]
  rotateTo?: V3;
  scale?: number;
  highlight?: string;
  xray?: boolean;
}

interface PropBeatSpec {
  visible?: boolean;
  position?: V3;
  moveTo?: V3;
  rotation?: V3;
  rotateTo?: V3;
  scale?: number;
  highlight?: string;
  xray?: boolean;
}

interface VisualBeat {
  id: string;
  phase: string;
  startFrame: number;
  endFrame: number;
  startSec: number;
  endSec: number;
  camera?: CamSpec | null;
  actors: Record<string, ActorBeatSpec>;
  props: Record<string, PropBeatSpec>;
  showOptions: boolean;
  selectedOption?: string | null;
  rewindFx: boolean;
  titleBanner?: string | null;
  callout?: { text: string; color?: string } | null;
}

interface AssetEntry {
  id: string;
  role: "character" | "prop" | "world";
  relPath: string;
  position?: V3;
  rotation?: V3;
  scale?: number;
  clipDurations?: Record<string, number>;
  defaultClip?: string;
}

interface DecisionOption {
  id: string;
  key?: string;
  label: string;
  tag?: string;
  color?: string;
}

interface WordToken {
  text: string;
  start: number;
  end: number;
}

const clamp01 = (v: number) => Math.max(0, Math.min(1, v));
const smooth01 = (v: number) => {
  const t = clamp01(v);
  return t * t * (3 - 2 * t);
};
const mix = (a: number, b: number, t: number) => a + (b - a) * t;
const mixV3 = (a: V3, b: V3, t: number): V3 => [mix(a[0], b[0], t), mix(a[1], b[1], t), mix(a[2], b[2], t)];

function pickContrastText(bgHex: string): string {
  const m = /^#?([0-9a-f]{6})$/i.exec(bgHex.trim());
  if (!m) return "#FFFFFF";
  const raw = parseInt(m[1], 16);
  const channels = [(raw >> 16) & 255, (raw >> 8) & 255, raw & 255].map((c) => {
    const s = c / 255;
    return s <= 0.03928 ? s / 12.92 : ((s + 0.055) / 1.055) ** 2.4;
  });
  const lum = 0.2126 * channels[0] + 0.7152 * channels[1] + 0.0722 * channels[2];
  return lum > 0.34 ? "#090D16" : "#FFFFFF";
}

const BEATS = (manifest.visualBeats ?? []) as VisualBeat[];
const ASSETS = (manifest.assets ?? []) as AssetEntry[];
const OPTIONS = (manifest.story?.options ?? []) as DecisionOption[];
const LOOK = (manifest.look ?? {}) as {
  style?: "zack_stylized" | "cel_inked";
  outlineWidth?: number;
  inkColor?: string;
  toneMapping?: "tony" | "aces" | "agx" | "none";
  ambientBrightness?: number;
  sunIlluminance?: number;
  sunPos?: V3;
  fillIlluminance?: number;
  fillPos?: V3;
  bloomIntensity?: number;
};

function activeBeatAt(frame: number): VisualBeat {
  if (BEATS.length > 0 && frame < BEATS[0].startFrame) {
    return BEATS[0];
  }
  for (const b of BEATS) {
    if (frame >= b.startFrame && frame < b.endFrame) return b;
  }
  return BEATS[BEATS.length - 1] ?? {
    id: "default",
    phase: "linear",
    startFrame: 0,
    endFrame: Number(timingData.frame_count ?? 180),
    startSec: 0,
    endSec: 6,
    actors: {},
    props: {},
    showOptions: false,
    rewindFx: false,
  };
}

function sampleBeatCamera(beat: VisualBeat, frame: number, fps: number) {
  const fallbackPos = (manifest.scene?.defaultCamera?.pos ?? [0, 1.5, 4.6]) as V3;
  const fallbackTarget = (manifest.scene?.defaultCamera?.target ?? [0, 0.9, 0]) as V3;
  const fallbackFov = Number(manifest.scene?.defaultCamera?.fov ?? 42);

  const cam = beat.camera ?? {};
  const span = Math.max(1, beat.endFrame - beat.startFrame - 1);
  const u = smooth01((frame - beat.startFrame) / span);

  const p0 = cam.pos ?? fallbackPos;
  const p1 = cam.toPos ?? p0;
  const t0 = cam.target ?? fallbackTarget;
  const t1 = cam.toTarget ?? t0;
  const f0 = cam.fov ?? fallbackFov;
  const f1 = cam.toFov ?? f0;

  let pos = mixV3(p0, p1, u);
  const target = mixV3(t0, t1, u);
  const fov = mix(f0, f1, u);

  if (cam.shake && cam.shake > 0) {
    const dt = (frame - beat.startFrame) / fps;
    const decay = Math.exp(-dt * 5.5) * cam.shake;
    pos = [
      pos[0] + Math.sin(dt * 47.0) * decay,
      pos[1] + Math.cos(dt * 53.0) * decay * 0.65,
      pos[2],
    ];
  }
  return { pos, target, fov };
}

function renderMaterialOverride(opts: { highlight?: string; xray?: boolean; timeSec: number }): ReactNode {
  if (opts.xray) {
    return (
      <StandardMaterial
        base_color={Srgba.hex("#9be2ff").with_alpha(0.28)}
        perceptual_roughness={0.18}
        metallic={0.1}
        alpha_mode="Blend"
      />
    );
  }
  if (opts.highlight) {
    const pulse = 0.42 + 0.35 * (0.5 + 0.5 * Math.sin(opts.timeSec * 8.0));
    return (
      <StandardMaterial
        base_color={opts.highlight}
        emissive={LinearRgba.from(Srgba.hex(opts.highlight)).mul(pulse)}
        perceptual_roughness={0.42}
      />
    );
  }
  if (LOOK.style === "cel_inked") {
    return (
      <ToonMaterial
        steps={2}
        outline={{ width: LOOK.outlineWidth ?? 2.2, color: LOOK.inkColor ?? "#141824" }}
      />
    );
  }
  return null;
}

interface WordGroup {
  words: WordToken[];
  start: number;
  end: number;
}

function buildWordGroups(words: WordToken[], maxWords: number, totalDuration: number): WordGroup[] {
  const cleaned = words
    .map((w) => ({ ...w, text: w.text.trim() }))
    .filter((w) => w.text.length > 0);
  const groups: WordToken[][] = [];
  let buf: WordToken[] = [];

  const flush = () => {
    if (buf.length > 0) {
      groups.push(buf);
      buf = [];
    }
  };

  for (const w of cleaned) {
    if (buf.length > 0 && w.start - buf[buf.length - 1].end > 0.35) {
      flush();
    }
    buf.push(w);
    if (buf.length >= maxWords || /[.!?]$/.test(w.text)) {
      flush();
    }
  }
  flush();

  return groups.map((g, idx) => {
    const start = g[0].start;
    const rawEnd = g[g.length - 1].end;
    const nextStart = idx + 1 < groups.length ? groups[idx + 1][0].start - 0.02 : totalDuration;
    const end = Math.min(Math.max(rawEnd + 0.14, start + 0.35), Math.max(rawEnd + 0.05, nextStart));
    return { words: g, start, end };
  });
}

const WORD_GROUPS = buildWordGroups(
  wordsData as WordToken[],
  Number(manifest.captions?.wordsPerCue ?? 2),
  Number(timingData.duration ?? 20),
);

function ZackCaptions({ frame, fps, isVertical }: { frame: number; fps: number; isVertical: boolean }) {
  if (!manifest.captions?.enabled || WORD_GROUPS.length === 0) return null;
  const t = frame / fps;
  const activeGroup = WORD_GROUPS.find((g) => t >= g.start && t <= g.end);
  if (!activeGroup) return null;

  const highlightHex = String(manifest.captions?.highlightColor ?? "#FFD83D");

  return (
    <div
      data-allow-overlap="captions in bottom-center safe lane"
      style={{
        position: "absolute",
        left: isVertical ? 56 : 180,
        right: isVertical ? 148 : 180,
        bottom: isVertical ? 435 : 120,
        display: "flex",
        justifyContent: "center",
        alignItems: "center",
        flexWrap: "wrap",
        gap: isVertical ? 14 : 12,
        pointerEvents: "none",
      }}
    >
      {activeGroup.words.map((w, idx) => {
        const isCurrent = t >= w.start - 0.02 && t <= w.end + 0.08;
        return (
          <span
            key={`${w.start}-${idx}`}
            style={{
              fontFamily: "Bahnschrift, Arial Black, system-ui, sans-serif",
              fontWeight: 900,
              fontSize: isVertical ? 62 : 52,
              lineHeight: 1.08,
              textTransform: "uppercase",
              color: isCurrent ? highlightHex : "#FFFFFF",
              textShadow: "0px 4px 0px #090D16, 0px 8px 18px rgba(0, 0, 0, 0.72)",
              letterSpacing: 0.5,
            }}
          >
            {w.text}
          </span>
        );
      })}
    </div>
  );
}

function TitleAndCalloutHud({ beat, isVertical }: { beat: VisualBeat; isVertical: boolean }) {
  const banner = beat.titleBanner;
  const callout = beat.callout;
  if (!banner && !callout) return null;

  return (
    <>
      {banner && (
        <div
          data-allow-overlap="beat title banner in top safe zone"
          style={{
            position: "absolute",
            top: isVertical ? 232 : 44,
            left: isVertical ? 48 : 140,
            right: isVertical ? 148 : 140,
            display: "flex",
            justifyContent: "center",
            pointerEvents: "none",
          }}
        >
          <div
            style={{
              background: "rgba(12, 16, 28, 0.88)",
              border: "3px solid #F5B73B",
              borderRadius: 14,
              padding: isVertical ? "12px 24px" : "10px 22px",
              fontFamily: "Bahnschrift, system-ui, sans-serif",
              fontWeight: 800,
              fontSize: isVertical ? 36 : 30,
              letterSpacing: 1.4,
              textTransform: "uppercase",
              color: "#FFF6DB",
              textAlign: "center",
              boxShadow: "0 8px 20px rgba(0,0,0,0.45)",
            }}
          >
            {banner}
          </div>
        </div>
      )}
      {callout && (
        <div
          data-allow-overlap="callout badge in upper safe lane"
          style={{
            position: "absolute",
            top: isVertical ? (banner ? 330 : 235) : (banner ? 120 : 48),
            left: isVertical ? 56 : 160,
            right: isVertical ? 148 : 160,
            display: "flex",
            justifyContent: "center",
            pointerEvents: "none",
          }}
        >
          <div
            style={{
              background: callout.color ?? "#EF4444",
              border: "2px solid rgba(9, 13, 22, 0.45)",
              borderRadius: 10,
              padding: "8px 18px",
              fontFamily: "Bahnschrift, system-ui, sans-serif",
              fontWeight: 800,
              fontSize: isVertical ? 32 : 26,
              color: pickContrastText(callout.color ?? "#EF4444"),
              textTransform: "uppercase",
              boxShadow: "0 6px 16px rgba(0,0,0,0.4)",
            }}
          >
            {callout.text}
          </div>
        </div>
      )}
    </>
  );
}

function DecisionOptionsOverlay({ beat, isVertical }: { beat: VisualBeat; isVertical: boolean }) {
  if (!beat.showOptions || OPTIONS.length === 0) return null;
  const topOffset = isVertical
    ? (beat.titleBanner && beat.callout ? 410 : beat.callout || beat.titleBanner ? 326 : 235)
    : (beat.titleBanner && beat.callout ? 190 : beat.callout || beat.titleBanner ? 124 : 52);

  return (
    <div
      data-allow-overlap="decision fork options overlay"
      style={{
        position: "absolute",
        top: topOffset,
        left: isVertical ? 52 : 180,
        right: isVertical ? 148 : 180,
        display: "flex",
        flexDirection: "column",
        gap: isVertical ? 14 : 12,
        pointerEvents: "none",
      }}
    >
      {OPTIONS.map((opt, idx) => {
        const isSelected = beat.selectedOption === opt.id;
        const accent = opt.color ?? (isSelected ? "#22C55E" : "#94A3B8");
        const keyBadge = opt.key ?? String.fromCharCode(65 + idx);
        return (
          <div
            key={opt.id}
            style={{
              display: "flex",
              alignItems: "center",
              justifyContent: "space-between",
              gap: 14,
              background: isSelected ? "rgba(14, 34, 24, 0.94)" : "rgba(13, 18, 30, 0.86)",
              border: `3px solid ${isSelected ? accent : "rgba(255,255,255,0.22)"}`,
              borderRadius: 16,
              padding: isVertical ? "14px 18px" : "10px 16px",
              boxShadow: isSelected ? `0 0 24px ${accent}66` : "0 6px 16px rgba(0,0,0,0.4)",
            }}
          >
            <div style={{ display: "flex", alignItems: "center", gap: 14 }}>
              <div
                style={{
                  width: 44,
                  height: 44,
                  borderRadius: 10,
                  background: accent,
                  color: "#090D16",
                  fontFamily: "Bahnschrift, system-ui, sans-serif",
                  fontWeight: 900,
                  fontSize: 26,
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "center",
                  flexShrink: 0,
                }}
              >
                {keyBadge}
              </div>
              <div
                style={{
                  fontFamily: "Bahnschrift, system-ui, sans-serif",
                  fontWeight: 800,
                  fontSize: isVertical ? 28 : 24,
                  color: "#FFFFFF",
                  letterSpacing: 0.4,
                }}
              >
                {opt.label}
              </div>
            </div>
            {(isSelected || opt.tag) && (
              <div
                style={{
                  background: isSelected ? accent : "rgba(255,255,255,0.12)",
                  color: isSelected ? "#090D16" : "#CBD5E1",
                  borderRadius: 8,
                  padding: "5px 10px",
                  fontFamily: "Bahnschrift, system-ui, sans-serif",
                  fontWeight: 800,
                  fontSize: 18,
                  letterSpacing: 0.6,
                  flexShrink: 0,
                }}
              >
                {isSelected ? "SELECTED" : opt.tag}
              </div>
            )}
          </div>
        );
      })}
    </div>
  );
}

function RewindOverlay({ beat, frame, width, height }: { beat: VisualBeat; frame: number; width: number; height: number }) {
  if (!beat.rewindFx) return null;
  const local = frame - beat.startFrame;
  const bandTop = ((local * 97) % Math.max(200, height - 120));
  return (
    <div
      data-allow-overlap="45-frame rewind scanline border"
      style={{
        position: "absolute",
        inset: 0,
        border: `10px solid ${local % 6 < 3 ? "#38BDF8" : "#F43F5E"}`,
        pointerEvents: "none",
      }}
    >
      <div
        style={{
          position: "absolute",
          left: 0,
          right: 0,
          top: bandTop,
          height: 32,
          background: "rgba(56, 189, 248, 0.24)",
        }}
      />
      <div
        style={{
          position: "absolute",
          left: 0,
          right: 0,
          top: (bandTop + Math.round(height * 0.42)) % Math.max(200, height - 80),
          height: 18,
          background: "rgba(244, 63, 94, 0.22)",
        }}
      />
    </div>
  );
}

function BeatActor({
  asset,
  beat,
  frame,
  fps,
}: {
  asset: AssetEntry;
  beat: VisualBeat;
  frame: number;
  fps: number;
}) {
  const bSpec = beat.actors[asset.id] ?? beat.props[asset.id] ?? {};
  if (bSpec.visible === false) return null;

  const span = Math.max(1, beat.endFrame - beat.startFrame - 1);
  const localFrame = Math.max(0, frame - beat.startFrame);
  const u = smooth01(localFrame / span);

  const p0 = bSpec.position ?? asset.position ?? ([0, 0, 0] as V3);
  const p1 = bSpec.moveTo ?? p0;
  const pos = mixV3(p0, p1, u);

  const r0 = bSpec.rotation ?? asset.rotation ?? ([0, 0, 0] as V3);
  const r1 = bSpec.rotateTo ?? r0;
  const rot = mixV3(r0, r1, u);

  const scale = bSpec.scale ?? asset.scale ?? 1.0;

  const clipName = (bSpec as ActorBeatSpec).clip ?? asset.defaultClip;
  const clipDur = clipName && asset.clipDurations?.[clipName] ? asset.clipDurations[clipName] : 2.0;
  const speed = (bSpec as ActorBeatSpec).speed ?? 1.0;
  const offset = (bSpec as ActorBeatSpec).offsetSec ?? 0.0;
  const rawSec = offset + (localFrame / fps) * speed;
  const animTime = (bSpec as ActorBeatSpec).reverse
    ? Math.max(0, clipDur - (localFrame / span) * clipDur)
    : rawSec;
  const loop = (bSpec as ActorBeatSpec).loop ?? true;

  const matOverride = renderMaterialOverride({
    highlight: bSpec.highlight,
    xray: bSpec.xray,
    timeSec: frame / fps,
  });

  return (
    <Model
      name={`${asset.id}-${beat.id}`}
      src={staticFile(asset.relPath)}
      animation={clipName}
      time={clipName ? animTime : undefined}
      loop={clipName ? loop : undefined}
      position={pos}
      rotation={rot}
      scale={scale}
      allowOverlap
    >
      {matOverride}
    </Model>
  );
}

export function ReverseDecisionScene() {
  const frame = useCurrentFrame();
  const { fps, width, height } = useVideoConfig();
  const isVertical = height > width;
  const reviewMuted = Boolean(getInputProps<{ reviewMuted?: boolean }>().reviewMuted);
  const beat = activeBeatAt(frame);
  const cam = sampleBeatCamera(beat, frame, fps);

  const bgHex = String(manifest.scene?.background ?? "#182235");
  const fogCfg = manifest.scene?.fog as { color?: string; near?: number; far?: number } | undefined;
  const groundCfg = (manifest.scene?.ground ?? {}) as {
    enabled?: boolean;
    size?: number;
    color?: string;
    repeat?: [number, number];
  };
  const backdropCfg = manifest.backdrop as { relPath?: string; width?: number; position?: V3; rotation?: V3 } | undefined;
  const groundTex = manifest.groundTexture as { relPath?: string } | undefined;

  return (
    <AbsoluteFill style={{ background: bgHex }}>
      {!reviewMuted && manifest.audio?.hasMasterWav ? <Audio src={staticFile("audio_master.wav")} /> : null}

      <Camera3d
        transform={Transform.fromXyz(...cam.pos).lookingAt(cam.target)}
        projection={{ Perspective: { fov: (cam.fov * Math.PI) / 180 } }}
      />
      <Shadows distance={28} firstCascade={6} mapSize={2048} />
      <ToneMapping mode={LOOK.toneMapping ?? (LOOK.style === "cel_inked" ? "none" : "tony")} />
      {LOOK.bloomIntensity ? <Bloom intensity={LOOK.bloomIntensity} threshold={0.9} /> : null}
      {fogCfg ? <Fog color={fogCfg.color ?? bgHex} near={fogCfg.near ?? 14} far={fogCfg.far ?? 42} /> : null}

      <AmbientLight brightness={LOOK.ambientBrightness ?? (LOOK.style === "cel_inked" ? 160 : 210)} />
      <DirectionalLight
        transform={Transform.fromXyz(...(LOOK.sunPos ?? ([5, 9, 6] as V3))).lookingAt([0, 0.8, 0])}
        illuminance={LOOK.sunIlluminance ?? 11000}
        color="#fff6e6"
        shadow_maps_enabled
      />
      <DirectionalLight
        transform={Transform.fromXyz(...(LOOK.fillPos ?? ([-5, 4, -5] as V3))).lookingAt([0, 0.8, 0])}
        illuminance={LOOK.fillIlluminance ?? 2600}
        color="#9ec5ff"
      />

      {backdropCfg?.relPath && (
        <ImagePlane
          src={staticFile(backdropCfg.relPath)}
          width={backdropCfg.width ?? 22}
          position={backdropCfg.position ?? [0, 5.2, -12]}
          rotation={backdropCfg.rotation ?? [0, 0, 0]}
          shadow={false}
        />
      )}

      {groundCfg.enabled !== false && (
        <Mesh3d name="stage_ground" transform={Transform.fromXyz(0, -0.05, 0)}>
          <Cuboid half_size={[(groundCfg.size ?? 24) / 2, 0.05, (groundCfg.size ?? 24) / 2]} />
          {LOOK.style === "cel_inked" && !groundTex?.relPath ? (
            <ToonMaterial base_color={groundCfg.color ?? "#495b73"} steps={2} />
          ) : (
            <StandardMaterial
              base_color={groundTex?.relPath ? "#ffffff" : (groundCfg.color ?? "#495b73")}
              base_color_texture={groundTex?.relPath ? staticFile(groundTex.relPath) : undefined}
              uv_transform={
                groundTex?.relPath
                  ? Affine2.fromScale(groundCfg.repeat ?? [6, 6])
                  : undefined
              }
              perceptual_roughness={0.92}
              metallic={0.0}
            />
          )}
        </Mesh3d>
      )}

      {BEATS.map((b, idx) => {
        const seqFrom = idx === 0 ? 0 : b.startFrame;
        const seqDur = Math.max(1, b.endFrame - seqFrom);
        return (
          <Sequence key={b.id} from={seqFrom} durationInFrames={seqDur} layout="none">
            {ASSETS.map((asset) => (
              <BeatActor key={`${b.id}-${asset.id}`} asset={asset} beat={b} frame={frame} fps={fps} />
            ))}
          </Sequence>
        );
      })}

      <RewindOverlay beat={beat} frame={frame} width={width} height={height} />
      <TitleAndCalloutHud beat={beat} isVertical={isVertical} />
      <DecisionOptionsOverlay beat={beat} isVertical={isVertical} />
      <ZackCaptions frame={frame} fps={fps} isVertical={isVertical} />
    </AbsoluteFill>
  );
}

registerRoot(() => (
  <Composition
    id={manifest.compositionId}
    component={ReverseDecisionScene}
    width={manifest.width}
    height={manifest.height}
    fps={timingData.fps}
    durationInFrames={timingData.frame_count}
  />
));
