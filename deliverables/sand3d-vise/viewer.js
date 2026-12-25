import * as T from "three"
import {GLTFLoader} from "three/addons/loaders/GLTFLoader.js"
import {OrbitControls} from "three/addons/controls/OrbitControls.js"
import {RoomEnvironment} from "three/addons/environments/RoomEnvironment.js"

const el=id=>document.getElementById(id)
async function run(){
 const renderer=new T.WebGLRenderer({alpha:true,antialias:true})
 renderer.setPixelRatio(Math.min(devicePixelRatio,2))
 renderer.toneMapping=T.ACESFilmicToneMapping
 renderer.toneMappingExposure=.88
 renderer.shadowMap.enabled=true
 renderer.shadowMap.type=T.PCFSoftShadowMap
 document.querySelector("main").append(renderer.domElement)
 const scene=new T.Scene(), camera=new T.PerspectiveCamera(26,1,.003,15)
 const environment=new T.PMREMGenerator(renderer)
 scene.environment=environment.fromScene(new RoomEnvironment(),.025).texture
 scene.environmentIntensity=.75
 const sun=new T.DirectionalLight(0xfff4dd,2.2)
 sun.position.set(-.14,.58,.26)
 sun.castShadow=true
 Object.assign(sun.shadow.camera,{left:-.32,right:.32,top:.32,bottom:-.32,near:.05,far:1.5})
 sun.shadow.mapSize.set(2048,2048)
 sun.shadow.normalBias=.00014
 sun.shadow.bias=-.000025
 scene.add(sun)
 const rim=new T.DirectionalLight(0xdaebff,1.65)
 rim.position.set(.1,.3,-.4)
 scene.add(rim)
 const ground=new T.Mesh(new T.PlaneGeometry(2,2),new T.ShadowMaterial({opacity:.075}))
 ground.receiveShadow=true
 ground.position.y=-.0001
 ground.rotation.x=-Math.PI/2
 scene.add(ground)
 const contact=new T.Mesh(new T.PlaneGeometry(.41,.29),new T.ShaderMaterial({
    transparent:true,depthWrite:false,
    vertexShader:'varying vec2 p;void main(){p=position.xy;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
    fragmentShader:'varying vec2 p;void main(){vec2 q=abs(p)-vec2(.116,.0615);float d=max(0.,length(max(q,0.))-.014);gl_FragColor=vec4(.045,.09,.13,.35*exp(-d*185.)+.16*exp(-d*63.));}'
 }))
 contact.rotation.x=-Math.PI/2
 contact.position.y=-.00005
 scene.add(contact)
 const data=Uint8Array.from(atob(el("model").textContent.trim()),c=>c.charCodeAt(0))
 const {scene:vise}=await new GLTFLoader().parseAsync(data.buffer,'')
 scene.add(vise)
 vise.traverse(o=>{if(o.isMesh){o.castShadow=o.receiveShadow=true}})
 const move=vise.getObjectByName("Travel"),spin=vise.getObjectByName("Turn")
 const base=move.position.clone(),rot=spin.quaternion.clone()
 const unitAxis=new T.Vector3(...spin.userData.s3d_joint.axis)
 const mm=1000
 const initial=-move.userData.s3d_joint.lower*mm
 const slider=el("gap")
 slider.max=(initial+move.userData.s3d_joint.upper*mm).toFixed(1)
 const control=new OrbitControls(camera,renderer.domElement)
 control.minDistance=.105
 control.maxDistance=3
 control.enablePan=false
 // Fit both ends of the stroke at the default zoom, even in end-on and top views.
 const envelope=[]
 function box(x0,x1,y0,y1,z){
   for(const x of [x0,x1])for(const y of [y0,y1])for(const side of [-z,z])
     envelope.push(new T.Vector3(x,y,side).multiplyScalar(.001))
 }
 box(-130,130,0,33,76)
 box(-128,38,34,100,50)
 box(89,129,34,76,47)
 box(150,256,39,75,18)
 box(142,177,4,110,53)
 box(227,243,4,110,53)
 const draw=()=>{
   const v=new T.Vector3(),inv=camera.quaternion.clone().invert()
   const tall=innerHeight>500, maxY=tall?Math.max(.54,.87-120/innerHeight):.70
   let size=0
   for(const pt of envelope){
     v.copy(pt).sub(control.target).applyQuaternion(inv)
     size=Math.max(size, Math.max(Math.abs(v.x)/(.92*camera.aspect),Math.abs(v.y)/maxY)/(.8-v.z))
   }
   camera.zoom=Math.min(1.16,Math.tan(13*Math.PI/180)/size)
   camera.updateProjectionMatrix()
   renderer.render(scene,camera)
 }
 control.addEventListener("change",draw)
 function update(){
   const gap=Number(slider.value),dx=gap-initial
   move.position.copy(base)
   move.position.x+=dx
   spin.quaternion.copy(rot).multiply(new T.Quaternion().setFromAxisAngle(unitAxis,dx/mm*spin.userData.s3d_joint.mimic.multiplier))
   el("number").value=gap.toFixed(1)+" mm"
   slider.setAttribute("aria-valuetext",gap.toFixed(1)+" millimetres")
   draw()
 }
 function reset(){
   control.target.set(.04,.046,0)
   camera.position.set(.515,.56,.857).normalize().multiplyScalar(.80).add(control.target)
   control.update()
   slider.value=initial
   update()
 }
 function resize(){
   const w=innerWidth,h=innerHeight
   renderer.setSize(w,h)
   camera.aspect=w/h
   camera.updateProjectionMatrix()
   const gap=slider.value
   reset()
   slider.value=gap
   update()
 }
 addEventListener("resize",resize)
 slider.oninput=update
 el("reset").onclick=reset
 resize()
 el("message").remove()
}
run().catch(error=>{el('message').textContent='Open this file in a browser with WebGL 2 enabled.';console.error(error)})
