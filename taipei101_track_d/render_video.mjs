// Renders taipei101-damper-video.html across 600 frames @ 30fps (1080x1920) using a single headless Chrome tab
// and pipes lossless PNG frames into ffmpeg muxed with ../taipei101_track_a/audio/mix.wav.
import { spawn } from "node:child_process";
import { once } from "node:events";
import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";
import { pathToFileURL } from "node:url";
import { chromePort } from "file:///C:/Users/aravi/.gemini/config/skills/anatomy/scripts/chrome-port.mjs";

const CHROME = "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe";
const TEST_ONLY = process.argv.includes("--test");
const WIDTH = 1080;
const HEIGHT = 1920;
const FPS = 30;
const TOTAL = 600;

mkdirSync("out", { recursive: true });
const profile = mkdtempSync(join(tmpdir(), "anatomy-vid-"));
const chrome = spawn(
  CHROME,
  [
    "--headless=new",
    "--remote-debugging-port=0",
    `--user-data-dir=${profile}`,
    "--no-first-run",
    "--no-default-browser-check",
    `--window-size=${WIDTH},${HEIGHT}`,
    "--hide-scrollbars",
    "--force-device-scale-factor=1",
    "about:blank",
  ],
  { stdio: ["ignore", "ignore", "pipe"] },
);

let ws;
try {
  const port = await chromePort(chrome, profile);
  const targets = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json();
  const page = targets.find((t) => t.type === "page") ?? (await (await fetch(`http://127.0.0.1:${port}/json/new`)).json());
  ws = new WebSocket(page.webSocketDebuggerUrl);
  await once(ws, "open");

  let nextId = 1;
  const pending = new Map();
  const events = new Map();
  ws.addEventListener("message", (ev) => {
    const msg = JSON.parse(ev.data);
    if (msg.id) {
      const p = pending.get(msg.id);
      if (p) {
        pending.delete(msg.id);
        if (msg.error) p.reject(new Error(msg.error.message));
        else p.resolve(msg.result);
      }
    } else if (msg.method) {
      const listeners = events.get(msg.method);
      if (listeners) for (const fn of listeners) fn(msg.params);
    }
  });
  const send = (method, params = {}) =>
    new Promise((resolve, reject) => {
      const id = nextId++;
      pending.set(id, { resolve, reject });
      ws.send(JSON.stringify({ id, method, params }));
    });
  const waitFor = (method) =>
    new Promise((resolve) => {
      const list = events.get(method) || [];
      const fn = (params) => {
        events.set(method, (events.get(method) || []).filter((x) => x !== fn));
        resolve(params);
      };
      list.push(fn);
      events.set(method, list);
    });

  await send("Page.enable");
  await send("Runtime.enable");
  await send("Emulation.setDeviceMetricsOverride", { width: WIDTH, height: HEIGHT, deviceScaleFactor: 1, mobile: false });

  const loadPromise = waitFor("Page.loadEventFired");
  await send("Page.navigate", { url: pathToFileURL(resolve("taipei101-damper-video.html")).href });
  await loadPromise;
  await send("Runtime.evaluate", {
    expression: "new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))",
    awaitPromise: true,
  });

  if (TEST_ONLY) {
    for (const f of [0, 210]) {
      await send("Runtime.evaluate", {
        expression: `window.__trackDSetTime(${(f / FPS).toFixed(6)}); new Promise(r => requestAnimationFrame(r))`,
        awaitPromise: true,
      });
      const { data } = await send("Page.captureScreenshot", { format: "png" });
      writeFileSync(`out/video_test_${f}.png`, Buffer.from(data, "base64"));
      console.log(`wrote out/video_test_${f}.png`);
    }
  } else {
    const t0 = Date.now();
    const ff = spawn(
      "ffmpeg",
      [
        "-v", "error", "-y",
        "-f", "image2pipe", "-c:v", "png", "-framerate", String(FPS), "-i", "pipe:0",
        "-i", resolve("../taipei101_track_a/audio/mix.wav"),
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "libx264", "-preset", "fast", "-crf", "16", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-shortest",
        "out/taipei101_track_d_20s.mp4",
      ],
      { stdio: ["pipe", "inherit", "pipe"] },
    );
    let ffErr = "";
    ff.stderr.on("data", (d) => { ffErr += d; });
    const ffDone = new Promise((res, rej) => ff.on("close", (c) => (c === 0 ? res() : rej(new Error(`ffmpeg exited ${c}: ${ffErr}`)))));

    for (let f = 0; f < TOTAL; f++) {
      const t = (f / FPS).toFixed(6);
      await send("Runtime.evaluate", {
        expression: `window.__trackDSetTime(${t}); new Promise(r => requestAnimationFrame(r))`,
        awaitPromise: true,
      });
      const { data } = await send("Page.captureScreenshot", { format: "png" });
      const buf = Buffer.from(data, "base64");
      if (!ff.stdin.write(buf)) await once(ff.stdin, "drain");
      if ((f + 1) % 60 === 0) console.log(`Frame ${f + 1}/${TOTAL} (${((f + 1) / TOTAL * 100).toFixed(0)}%)`);
    }
    ff.stdin.end();
    await ffDone;
    console.log(`Rendered 600 frames + muxed mix.wav in ${((Date.now() - t0) / 1000).toFixed(1)}s -> out/taipei101_track_d_20s.mp4`);
  }
} finally {
  try { ws?.close(); } catch {}
  try { chrome.kill("SIGKILL"); } catch {}
  try { rmSync(profile, { recursive: true, force: true }); } catch {}
}
