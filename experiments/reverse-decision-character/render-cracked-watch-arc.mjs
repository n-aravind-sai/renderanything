import { build } from '../../react-three-fiber/node_modules/esbuild/lib/main.js';
import puppeteer from '../../three.js/node_modules/puppeteer/lib/puppeteer/puppeteer.js';
import { mkdir,stat,writeFile } from 'node:fs/promises';
import { dirname,join,resolve } from 'node:path';
import { fileURLToPath,pathToFileURL } from 'node:url';

const here=dirname(fileURLToPath(import.meta.url));
const root=resolve(here,'../..');
const output=join(root,'renders','reverse-decision','cracked-watch-three');
const preview=process.argv.includes('--preview');
const audit=process.argv.includes('--audit');
const resume=process.argv.includes('--resume');
const only=process.argv.find((arg)=>arg.startsWith('--episodes='));
const episodes=only?only.slice(11).split(',').map(Number):[24,25,26,27,28];
if(episodes.some((n)=>!Number.isInteger(n)||n<24||n>28))throw new Error('Use episode numbers 24 through 28');
const check=[0,36,54,62,66,72,83,92,104,122,153,174,197,198,218,224,233,246,257,267,286,317,339,372,391,413,430,451,482,521,539];
const {outputFiles}=await build({absWorkingDir:here,entryPoints:['cracked-watch-shot.js'],bundle:true,format:'iife',
  alias:{three:join(root,'three.js','build','three.module.js')},minify:true,write:false});
const app=outputFiles[0].text.replace(/<\/script/gi,'<\\/script');

async function episode(number){
  const directory=join(output,String(number),preview?'preview':'frames');
  await mkdir(directory,{recursive:true});
  const html=join(directory,'..','shot.html');
  await writeFile(html,`<!doctype html><html><meta charset="utf-8"><title>Reverse Decision</title><body style="margin:0"><script>window.episode=${number};${app}</script></body></html>`);
  const browser=await puppeteer.launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true,
    args:['--use-angle=swiftshader','--enable-unsafe-swiftshader'],protocolTimeout:240000});
  try {
    const page=await browser.newPage();
    const errors=[];
    page.on('pageerror',(error)=>errors.push(error.message));
    page.on('console',(message)=>{if(message.type()==='error')errors.push(message.text());});
    await page.goto(pathToFileURL(html).href);
    await page.waitForFunction(()=>window.shotReady===true,{timeout:18000}).catch((error)=>{throw new Error(errors.join('\n')||error.message);});
    const all=Array.from({length:540},(_,i)=>i);
    const data=await page.evaluate((frames)=>window.inspectFrames(frames),all);
    await writeFile(join(directory,'..','contact-geometry.json'),JSON.stringify(data));
    const overlaps=data.filter((row)=>row.overlaps.length);
    const slips=data.filter((row)=>Math.max(...row.errors)>.025);
    console.log(`${number} · ${overlaps.length} solid intersections · ${slips.length} contact deviations`);
    if(overlaps.length) console.log(JSON.stringify(overlaps[Math.floor(overlaps.length/2)]));
    if(slips.length) console.log(JSON.stringify(slips[Math.floor(slips.length/2)]));
    if(!preview&&!audit&&(overlaps.length||slips.length))throw new Error(`Resolve scene contact before rendering episode ${number}`);
    if(!audit){
      const saved=resume?await Promise.all(all.map(async(f)=>{
        try{return (await stat(join(directory,`f${String(f).padStart(4,'0')}.jpg`))).size>1400;}
        catch{return false;}
      })):[];
      const frames=preview?check:all.filter((frame)=>!saved[frame]);
      for(let i=0;i<frames.length;i+=10){
        const batch=frames.slice(i,i+10);
        const pictures=await page.evaluate((list)=>window.captureFrames(list),batch);
        await Promise.all(batch.map((f,j)=>writeFile(join(directory,`f${String(f).padStart(4,'0')}.jpg`),Buffer.from(pictures[j],'base64'))));
        if(!preview&&i%180===0) console.log(`${number} · picture ${i}/${frames.length}`);
      }
      console.log(`${number} · rendered ${frames.length} frames`);
    }
    if(errors.length) throw new Error(errors.join('\n'));
  } finally {await browser.close();}
}

const failures=[];
async function worker(){
  for(let next; (next=episodes.shift())!==undefined;){
    try {await episode(next);} catch(error){failures.push(next); console.error(`${next} · ${error.message}`);}
  }
}
await Promise.all([worker(),worker()]);
if(failures.length) throw new Error(`Failed episodes ${failures.join(', ')}`);
