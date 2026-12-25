import { bundle } from "@remotion/bundler";
import { renderStill, selectComposition } from "@remotion/renderer";
import path from "node:path";

const browserExecutable = "C:/Program Files/Google/Chrome/Application/chrome.exe";
const chromiumOptions = { gl: "angle" };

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

const onBrowserLog = (l) => {
  console.log(`[${l.type}]`, l.text.slice(0, 500));
};

for (const f of [30, 95, 180, 265, 395, 500]) {
  const t0 = Date.now();
  await renderStill({
    composition,
    serveUrl,
    frame: f,
    output: `out/still_${f}.jpg`,
    imageFormat: "jpeg",
    jpegQuality: 88,
    scale: 0.5,
    browserExecutable,
    chromiumOptions,
    timeoutInMilliseconds: 180000,
    onBrowserLog,
  });
  console.log(`still ${f} done in ${((Date.now() - t0) / 1000).toFixed(1)}s`);
}
