import { createRequire } from 'node:module';
import { readFile, writeFile } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';

const require = createRequire(import.meta.url);
const puppeteer = require('../../three.js/node_modules/puppeteer');
const browser = await puppeteer.launch({
  executablePath: 'C:/Users/aravi/.cache/hyperframes/chrome/chrome-headless-shell/win64-152.0.7977.30/chrome-headless-shell-win64/chrome-headless-shell.exe',
  headless: 'shell',
  pipe: true,
  args: ['--no-sandbox', '--disable-gpu'],
  userDataDir: fileURLToPath(new URL('./shell-profile', import.meta.url)),
});

try {
  const page = await browser.newPage();
  await page.setViewport({ width: 540, height: 960, deviceScaleFactor: 2 });
  const svg = await readFile(new URL('./scene.svg', import.meta.url), 'utf8');
  await page.setContent(`<body style="margin:0;overflow:hidden">${svg}</body>`);

  const largeSvg = svg.replace('width="540" height="960"', 'width="1080" height="1920"');
  const html = `<!doctype html><html><meta charset="utf-8"><style>html,body{margin:0;overflow:hidden}</style><body><div data-composition-id="puppy" data-start="0" data-duration="1" data-width="1080" data-height="1920">${largeSvg}</div></body></html>`;
  await writeFile(new URL('./vector-raea.html', import.meta.url), html);

  const profiles = await page.evaluate(() => {
    const ids = ['far-front', 'far-hind', 'head', 'ear', 'collar', 'body', 'pup'];
    return Object.fromEntries(ids.map(id => {
      const path = document.getElementById(id);
      const length = path.getTotalLength();
      const steps = Math.ceil(length / 3.2);
      const points = Array.from({ length: steps }, (_, i) => {
        const { x, y } = path.getPointAtLength(i * length / steps);
        return [x, y];
      });
      return [id, points];
    }));
  });
  await writeFile(new URL('./profiles.json', import.meta.url), JSON.stringify(profiles));

  await page.addStyleTag({ content: 'svg > g:not(#setting) { display:none }' });
  await page.screenshot({ path: fileURLToPath(new URL('./setting.png', import.meta.url)) });
} finally {
  await browser.close();
}
