import { createRequire } from 'node:module';
import { writeFile } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';

const require = createRequire(import.meta.url);
const { createCanvas, loadImage } = require(
  'C:/Users/aravi/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/@napi-rs/canvas',
);
const path = name => fileURLToPath(new URL(name, import.meta.url));
const methods = [
  ['Reference', 'bru3D · 1:14.900', 'ref-74.9.png'],
  ['A · Blender', 'Cel-shaded 3D study', 'blender-clean.png', 'a-blender.png'],
  ['B · raea', 'Layered vector redraw', 'raea-clean.png', 'b-raea-vector.png'],
  ['C · ImageGen', 'Reference-guided redraw', 'imagegen-clean.png', 'c-imagegen.png'],
];

function caption(ctx) {
  ctx.save();
  ctx.scale(2, 2);
  ctx.fillStyle = '#ffffff';
  ctx.strokeStyle = '#101014';
  ctx.lineJoin = 'round';
  ctx.font = 'bold 44px Arial';
  ctx.lineWidth = 4.4;
  ctx.strokeText('and', 150, 672);
  ctx.fillText('and', 150, 672);
  ctx.font = 'bold 22px Arial';
  ctx.lineWidth = 2;
  ctx.strokeText('?', 320, 354);
  ctx.fillText('?', 320, 354);
  ctx.restore();
}

const sheet = createCanvas(1192, 680);
const ctx = sheet.getContext('2d');
ctx.fillStyle = '#f4f2ed';
ctx.fillRect(0, 0, sheet.width, sheet.height);
ctx.fillStyle = '#211d1a';
ctx.font = 'bold 30px Arial';
ctx.fillText('Puppy box render comparison', 32, 50);
ctx.fillStyle = '#514943';
ctx.font = '16px Arial';
ctx.fillText('Same portrait crop from the nursing scene', 32, 77);

for (const [i, [name, detail, source, output]] of methods.entries()) {
  const art = await loadImage(path(source));
  if (Math.abs(art.width / art.height - 9 / 16) > .002) {
    throw new Error(`${source} must use the portrait crop`);
  }
  const preview = createCanvas(1080, 1920);
  const frame = preview.getContext('2d');
  frame.drawImage(art, 0, 0, preview.width, preview.height);
  if (output) {
    caption(frame);
    await writeFile(path(output), preview.toBuffer('image/png'));
  }
  const x = 32 + i * 286;
  ctx.drawImage(preview, x, 102, 270, 480);
  ctx.strokeStyle = '#6b5d51';
  ctx.strokeRect(x - .5, 101.5, 271, 481);
  ctx.fillStyle = '#211d1a';
  ctx.font = 'bold 23px Arial';
  ctx.fillText(name, x, 617);
  ctx.fillStyle = '#514943';
  ctx.font = '17px Arial';
  ctx.fillText(detail, x, 642);
}

await writeFile(path('comparison.png'), sheet.toBuffer('image/png'));
