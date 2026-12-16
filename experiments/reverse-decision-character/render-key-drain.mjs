import { build } from '../../react-three-fiber/node_modules/esbuild/lib/main.js';
import puppeteer from '../../three.js/node_modules/puppeteer/lib/puppeteer/puppeteer.js';
import { mkdir,writeFile } from 'node:fs/promises';
import { dirname,join,resolve } from 'node:path';
import { fileURLToPath,pathToFileURL } from 'node:url';

const here=dirname(fileURLToPath(import.meta.url));
const root=resolve(here,'../..');
const out=join(root,'renders','reverse-decision','key-drain-three');
const preview=process.argv.includes('--preview');
const audit=process.argv.includes('--audit');
const range=process.argv.find((arg)=>arg.startsWith('--range='));
const dir=join(out,preview?'preview':'frames');
const check=[0,25,36,59,62,65,71,79,83,89,94,98,102,105,112,132,153,170,182,197,198,
  214,222,224,231,239,243,244,245,246,249,259,277,305,341,373,401,418,448,475,514,532,539];
await mkdir(dir,{recursive:true});
const {outputFiles}=await build({absWorkingDir:here,entryPoints:['key-drain-shot.js'],bundle:true,format:'iife',
  alias:{three:join(root,'three.js','build','three.module.js')},minify:true,write:false});
const html=join(out,'shot-renderer.html');
await writeFile(html,`<!doctype html><html><head><meta charset="utf-8"><title>The Key at the Drain</title></head><body style="margin:0;background:#28232e"><script>${outputFiles[0].text.replace(/<\/script/gi,'<\\/script')}</script></body></html>`);
const browser=await puppeteer.launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true,
  args:['--use-angle=swiftshader','--enable-unsafe-swiftshader'],protocolTimeout:240000});
try {
  const page=await browser.newPage();
  const errors=[];
  page.on('pageerror',(error)=>errors.push(error.message));
  await page.goto(pathToFileURL(html).href);
  await page.waitForFunction(()=>window.shotReady===true,{timeout:20000}).catch((error)=>{
    throw new Error(errors.join('\n')||error.message);
  });
  const [start,end]=range?range.slice(8).split(':').map(Number):[0,539];
  if(!Number.isInteger(start)||!Number.isInteger(end)||start<0||end>539||start>end)throw new Error('Invalid frame range');
  const frames=preview?check:Array.from({length:end-start+1},(_,i)=>start+i);
  const contacts=await page.evaluate((checks)=>window.inspectContacts(checks),Array.from({length:540},(_,i)=>i));
  await writeFile(join(out,'contact-geometry.json'),JSON.stringify(contacts));
  const max=contacts.reduce((largest,row)=>Math.max(largest,...row.errors),0);
  const tight=[62,65,71,224,231,246,247,249,259,277,305];
  const miss=contacts.filter((row)=>tight.includes(row.frame)&&Math.max(...row.errors)>.025);
  const blocked=contacts.filter((row)=>row.overlaps.length);
  console.log(`Maximum reach deviation: ${max.toFixed(4)}. Contact failures: ${miss.map((row)=>row.frame).join(', ')||'none'}.`);
  for(const actor of ['Cat','Hero']) {
    const hits=contacts.filter((row)=>row.overlaps.some((hit)=>hit.actor===actor));
    console.log(`${actor} vs ledge: ${hits.length} frames; ${hits.length ? JSON.stringify(hits[Math.floor(hits.length/2)]) : 'clear'}`);
  }
  if(!preview&&!audit&&blocked.length) throw new Error(`Character intersects the ledge at frame ${blocked[0].frame}`);
  if(!preview&&!audit&&miss.length) throw new Error('Grip or nudge is outside reach');
  if(!audit) {
    for(let i=0;i<frames.length;i+=10) {
      const batch=frames.slice(i,i+10);
      const data=await page.evaluate((list)=>window.captureFrames(list),batch);
      await Promise.all(batch.map((frame,index)=>writeFile(join(dir,`f${String(frame).padStart(4,'0')}.jpg`),Buffer.from(data[index],'base64'))));
      if(!preview&&i%90===0) console.log(`Picture ${i}/${frames.length}`);
    }
    console.log(`Wrote ${frames.length} frames to ${dir}`);
  }
  if(errors.length) throw new Error(errors.join('\n'));
} finally {
  await browser.close();
}
