// Bundle the local GLB and Three.js as one offline page.
const fs=require("fs"),path=require("path");
const base=path.resolve(__dirname,'../../taipei101_track_a/node_modules')
const esbuild=require(path.join(base,'esbuild'))
const glb=fs.readFileSync(path.join(__dirname,'V100.glb')).toString('base64')
const program=esbuild.buildSync({entryPoints:[path.join(__dirname,'viewer.js')],nodePaths:[base],minify:true,bundle:true,format:'iife',write:false}).outputFiles[0].text
const license=fs.readFileSync(path.join(base,'three/LICENSE'),'utf8')
const html=fs.readFileSync(path.join(__dirname,'viewer.template.html'),'utf8')
fs.writeFileSync(path.join(__dirname,'V100.html'),html.replace('/*BUNDLE*/',()=>program.replaceAll('</script','<\\/script')).replace('<!--ASSET-->',glb).replace('<!--LICENSE-->','<!--'+license+'-->'))
