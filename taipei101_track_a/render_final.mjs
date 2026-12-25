import { bundle } from "@remotion/bundler";
import { renderMedia, selectComposition } from "@remotion/renderer";
import { spawnSync } from "node:child_process";
import path from "node:path";

const browserExecutable = "C:/Program Files/Google/Chrome/Application/chrome.exe";
const chromiumOptions = { gl: "angle" };

console.log("Bundling Remotion composition...");
const serveUrl = await bundle({
  entryPoint: path.resolve("src/index.ts"),
  publicDir: path.resolve("public"),
});

const composition = await selectComposition({
  serveUrl,
  id: "Taipei101Short",
  browserExecutable,
  chromiumOptions,
});

console.log("Rendering 600 frames @ 1080x1920 (concurrency=1 for thermal safety)...");
const t0 = Date.now();
await renderMedia({
  composition,
  serveUrl,
  codec: "h264",
  crf: 16,
  scale: 1,
  concurrency: 1,
  outputLocation: "out/video_silent.mp4",
  browserExecutable,
  chromiumOptions,
  timeoutInMilliseconds: 180000,
  onProgress: ({ progress }) => {
    const pct = Math.round(progress * 100);
    if (pct % 10 === 0) process.stdout.write(`\rProgress: ${pct}%`);
  },
});
console.log(`\nVideo rendered in ${((Date.now() - t0) / 1000).toFixed(1)}s`);

console.log("Muxing stereo audio mix (audio/mix.wav)...");
const mux = spawnSync(
  "ffmpeg",
  [
    "-y",
    "-i", "out/video_silent.mp4",
    "-i", "audio/mix.wav",
    "-map", "0:v:0",
    "-map", "1:a:0",
    "-c:v", "copy",
    "-c:a", "aac",
    "-b:a", "192k",
    "-shortest",
    "out/taipei101_track_a_20s.mp4",
  ],
  { stdio: "inherit" },
);
if (mux.status !== 0) throw new Error("ffmpeg mux failed");
console.log("Done: out/taipei101_track_a_20s.mp4");
