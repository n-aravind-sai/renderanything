import { build } from '../../react-three-fiber/node_modules/esbuild/lib/main.js';
import { tmpdir } from 'node:os';
import { mkdtemp, rm, rmdir } from 'node:fs/promises';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { execFileSync } from 'node:child_process';

const source=dirname(fileURLToPath(import.meta.url));
const root=resolve(source,'../..');
const scratch=await mkdtemp(join(tmpdir(),'rd-motion-bake-'));
const script=join(scratch,'store.mjs');
try {
  await build({
    absWorkingDir:source,entryPoints:['store-motion.js'],alias:{three:join(root,'three.js','build','three.module.js')},
    bundle:true,format:'esm',platform:'node',outfile:script,logLevel:'warning',
  });
  execFileSync(process.execPath,[script,join(root,'assets','reverse-decision','motion-library')],{stdio:'inherit'});
} finally {
  await rm(script,{force:true});
  await rmdir(scratch);
}
