import { build } from '../../react-three-fiber/node_modules/esbuild/lib/main.js';
import { cp, mkdir, readFile, writeFile } from 'node:fs/promises';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const source = dirname(fileURLToPath(import.meta.url));
const root = resolve(source, '../..');
const output = join(root, 'renders', 'reverse-decision', 'three-character-study');
const settings = {
  absWorkingDir: source,
  nodePaths: [join(root, 'react-three-fiber', 'node_modules')],
  alias: { three: join(root, 'three.js') },
  bundle: true,
  define: { 'process.env.NODE_ENV': '"production"' },
  minify: true,
  format: 'iife',
  target: 'chrome120',
  legalComments: 'inline',
  write: false,
};
const template = await readFile(join(source, 'index.html'), 'utf8');
const css = await readFile(join(source, 'study.css'), 'utf8');
await mkdir(output, { recursive: true });
const pages=process.argv.includes('--motions')
  ? [['motion-study.jsx','motion-library.html','Motion library']]
  : [['study.jsx','character-study.html','Character study']];
for(const [entry,name,title] of pages) {
  const {outputFiles}=await build({...settings,entryPoints:[entry]});
  await writeFile(join(output,name),template.replace('Character study',title)
    .replace('<!-- style -->',()=>`<style>${css}</style>`)
    .replace('<!-- app -->',()=>`<script>${outputFiles[0].text.replace(/<\/script/gi,'<\\/script')}</script>`));
  console.log(join(output,name));
}
if(process.argv.includes('--motions')) {
  await cp(join(root,'assets','reverse-decision','motion-library'),join(output,'motion-assets'),{recursive:true});
}
