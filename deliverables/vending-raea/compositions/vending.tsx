import { Fragment } from "react";
import { AbsoluteFill, Composition, getInputProps, registerRoot, staticFile, useCurrentFrame } from "raea";
import { Entity, Model, ToneMapping, manifold } from "raea/3d";
import { Camera3d } from "raea/camera";
import { AmbientLight, DirectionalLight } from "raea/light";
import { Cuboid, Mesh3d, Sphere, Tube } from "raea/mesh";
import { StandardMaterial, ToonMaterial } from "raea/pbr";
import { Quat, Transform } from "raea/transform";
import words from "../assets/words.json";

type V3 = [number, number, number];
type Palette = [string, string];
const W = 1080;
const H = 1920;
const FPS = 30;
const FRAMES = 990;
const LOOP_RESET = 979;
const Y = 1.105;
const EDGE = .31;
const LANE = .15;
const AXLE = Y + .08;
const INK = "#111a35";
const AIR = "#15203e";
const BODY: Palette = ["#355287","#192948"];
const FRAME: Palette = ["#7098ec","#3a51a1"];
const WALL: Palette = ["#729fb0","#3f6986"];
const SHELF: Palette = ["#638dcc","#29416f"];
const CHUTE: Palette = ["#172c52","#111a34"];
const ORANGE: Palette = ["#ffab33","#e65d2c"];
const CRIMP: Palette = ["#ffe073","#ff8b34"];
const COIL: Palette = ["#53edff","#1686cb"];
const MARK: Palette = ["#ffeb87","#f5a340"];
const SENSOR: Palette = ["#aeff4e","#55c66b"];
const STOCK: Palette[] = [
  ["#687fdc","#384b97"], ["#8d70c7","#523c91"],
  ["#4a9da1","#295c7e"], ["#d47e96","#714466"],
];
const CAPTION: Palette = ["#fff5db","#df9d4f"];
const SIDE: V3 = [1.55, 1.34, 3.0];
const SIDE_TARGET: V3 = [.245, .89, .043];
const OPEN: V3 = [3.19, 1.43, 1.26];
const OPEN_TARGET: V3 = [.283, 1.20, -.046];

const ramp = (a: number,b: number,f: number) => Math.max(0,Math.min(1,(f-a)/(b-a)));
const ease = (a: number,b: number,f: number) => {
  const p=ramp(a,b,f);
  return p*p*(3-2*p);
};
const mix = (a: number,b: number,p: number) => a+(b-a)*p;
const blend = (a: V3,b: V3,p: number): V3 => [mix(a[0],b[0],p),mix(a[1],b[1],p),mix(a[2],b[2],p)];
const translation = (v: V3) => Transform.fromXyz(...v);

function returnCamera(target: V3, progress: number): V3 {
  const sideOffset: V3 = [SIDE[0]-SIDE_TARGET[0],SIDE[1]-SIDE_TARGET[1],SIDE[2]-SIDE_TARGET[2]];
  const openOffset: V3 = [OPEN[0]-OPEN_TARGET[0],OPEN[1]-OPEN_TARGET[1],OPEN[2]-OPEN_TARGET[2]];
  const direction=blend(sideOffset,openOffset,progress);
  const distance=mix(Math.hypot(...sideOffset),Math.hypot(...openOffset),progress);
  const scale=distance/Math.hypot(...direction);
  return [target[0]+direction[0]*scale,target[1]+direction[1]*scale,target[2]+direction[2]*scale];
}

function Cel({name, position, size, colors, outline=3, rotation, allowOverlap=false}: {
  name:string; position:V3; size:V3; colors:Palette; outline?:number; rotation?:V3; allowOverlap?:boolean;
}) {
  const base=translation(position);
  return <Mesh3d name={name} allowOverlap={allowOverlap}
    transform={rotation ? base.withRotation(Quat.fromEuler("XYZ",...rotation)) : base}>
    <Cuboid half_size={[size[0]/2,size[1]/2,size[2]/2]} />
    <ToonMaterial base_color={colors[0]} shadow_color={colors[1]} steps={2}
      outline={outline ? {width:outline,color:INK} : undefined} />
  </Mesh3d>;
}

function Glow({name, position, radius, color}: {name:string; position:V3; radius:number; color:string}) {
  return <Mesh3d name={name} transform={translation(position)}>
    <Sphere radius={radius} />
    <StandardMaterial base_color={color} unlit />
  </Mesh3d>;
}

const BODY_SHAPE = manifold.roundedBox(.065,.181,.146,.029);
const STOCK_SPIRAL: V3[] = Array.from({length:157},(_,i) => {
  const p=i/156, angle=p*8*Math.PI;
  return [-.264+.532*p,.070*Math.sin(angle),.070*Math.cos(angle)];
});
const HERO_SPIRAL:V3[] = STOCK_SPIRAL.map(([x,y,z],i)=>[x+.049*i/(STOCK_SPIRAL.length-1),y,z]);
const TIP = HERO_SPIRAL.slice(-17);

function Spiral({name, y, z, turn=0, hero=false}: {
  name:string; y:number; z:number; turn?:number; hero?:boolean;
}) {
  const transform = translation([0,y,z]).withRotation(Quat.fromEuler("XYZ",turn*Math.PI*2,0,0));
  const colors:Palette = hero ? COIL : ["#798ed0","#43578d"];
  return <Entity transform={transform}>
    <Tube name={name+" steel"} points={hero ? HERO_SPIRAL.slice(0,-16) : STOCK_SPIRAL}
      radius={hero ? .009 : .005} allowOverlap={hero}>
      <ToonMaterial base_color={colors[0]} shadow_color={colors[1]} steps={2}
        outline={{width:hero?3:1.5,color:INK}} />
    </Tube>
    {hero && <Tube name={name+" marked last bend"} points={TIP} radius={.011} allowOverlap>
      <ToonMaterial base_color="#c2ffff" shadow_color="#329cdf" steps={2} outline={{width:3,color:INK}} />
    </Tube>}
  </Entity>;
}

function Bag({name,position,angles=[0,0,0],colors,hero=false}: {
  name:string; position:V3; angles?:V3; colors:Palette; hero?:boolean;
}) {
  const seals:Palette=hero?CRIMP:[colors[0],colors[1]];
  return <Entity transform={translation(position).withRotation(Quat.fromEuler("XYZ",...angles))}>
    <Mesh3d name={name+" foil"} shape={BODY_SHAPE} allowOverlap>
      <ToonMaterial base_color={colors[0]} shadow_color={colors[1]} steps={2}
        outline={{width:hero?4.5:2,color:INK}} />
    </Mesh3d>
    <Cel name={name+" top crimp"} position={[.001,.092,0]} size={[.025,.012,.137]} colors={seals} outline={2} allowOverlap/>
    <Cel name={name+" bottom crimp"} position={[.002,-.089,0]} size={[.028,.009,.128]} colors={seals} outline={2} allowOverlap/>
    {hero && <>
      <Cel name={name+" paper panel"} position={[.033,.012,0]} size={[.003,.062,.104]} colors={CAPTION} outline={0} />
      <Cel name={name+" top print"} position={[.036,.020,-.001]} size={[.002,.010,.075]} colors={["#de542b","#9a2b37"]} outline={0} />
      <Cel name={name+" lower print"} position={[.036,.000,.014]} size={[.002,.007,.044]} colors={["#de542b","#9a2b37"]} outline={0} />
    </>}
  </Entity>;
}

function BreakRoom() {
  return <>
    <Cel name="blue studio wall" position={[-.66,1.24,0]} size={[.12,2.5,3.9]} colors={WALL} outline={0}/>
    <Cel name="room floor" position={[0,-.06,0]} size={[5,.11,6]} colors={["#a9c4bc","#54778e"]} outline={0}/>
    <Cel name="wall skirting" position={[-.555,.05,0]} size={[.08,.1,3.9]} colors={["#76cabb","#3c7b86"]}/>
    <Cel name="window frame" position={[-.584,1.52,.97]} size={[.06,.72,.67]} colors={["#c1e2c8","#518697"]}/>
    <Cel name="daylight window" position={[-.55,1.52,.97]} size={[.025,.64,.59]} colors={["#d7f5d4","#a1d5c9"]}/>
    <Cel name="window mullion" position={[-.532,1.52,.97]} size={[.029,.66,.028]} colors={WALL}/>
    <Cel name="base cupboard" position={[-.29,.40,-1.08]} size={[.61,.80,.93]} colors={["#6bb0a5","#3a6b81"]}/>
    <Cel name="cupboard top" position={[-.27,.82,-1.08]} size={[.67,.055,.99]} colors={["#cdd6a7","#6d8b89"]}/>
  </>;
}

function Cabinet({section}: {section:boolean}) {
  return <>
    <Cel name="rear cabinet housing" position={[-.39,.907,0]} size={[.08,1.775,.90]} colors={BODY}/>
    <Cel name="bottom plinth" position={[-.016,.085,0]} size={[.85,.17,.94]} colors={BODY}/>
    <Cel name="upper fascia" position={[-.019,1.745,0]} size={[.85,.133,.95]} colors={FRAME}/>
    <Cel name="far side slab" position={[-.025,.925,-.454]} size={[.84,1.57,.048]} colors={BODY}/>
    <Cel name="far front upright" position={[.382,.946,-.428]} size={[.062,1.62,.069]} colors={FRAME}/>
    {!section && <>
      <Cel name="near side cabinet" position={[-.031,.927,.445]} size={[.81,1.61,.061]} colors={BODY}/>
      <Cel name="near glazing jamb" position={[.386,.939,.43]} size={[.06,1.61,.055]} colors={FRAME}/>
      <Cel name="front glass trim upper" position={[.391,1.65,-.015]} size={[.046,.045,.827]} colors={FRAME}/>
      <Cel name="glass edge accent" position={[.404,1.621,.046]} size={[.014,.013,.646]} colors={["#a7eef9","#6d9fda"]} outline={0}/>
    </>}
    <Cel name="payment fascia" position={[.39,1.02,-.367]} size={[.071,1.18,.118]} colors={BODY}/>
    <Cel name="payment panel LCD" position={[.429,1.514,-.367]} size={[.018,.051,.080]} colors={["#78ffdf","#2ccdc8"]}/>
    {Array.from({length:12},(_,i)=><Cel key={i} name={`keycap ${i}`}
      position={[.433,1.438-Math.floor(i/3)*.027,-.395+(i%3)*.027]}
      size={[.013,.018,.017]} colors={i===11?["#ffb64d","#bd6751"]:FRAME} outline={1.5}/>)}
    <Cel name="coin slot relief" position={[.431,1.286,-.367]} size={[.013,.026,.071]} colors={CHUTE} />
    <Cel name="coin slot" position={[.440,1.286,-.367]} size={[.005,.004,.041]} colors={FRAME} outline={0}/>
    <Cel name="chute front view wall" position={[.23,.57,-.36]} size={[.33,.76,.025]} colors={CHUTE}/>
    {section && <Cel name="unobstructed fall channel" position={[-.08,.56,.038]} size={[.027,.78,.73]} colors={CHUTE}/>}
    <Cel name="delivery tray" position={[.275,.295,.044]} size={[.359,.063,.602]} colors={BODY}/>
    <Cel name="hand access tray pad" position={[.283,.332,.047]} size={[.328,.020,.583]} colors={SHELF}/>
    <Cel name="delivery tray lip" position={[.444,.353,.043]} size={[.044,.052,.629]} colors={FRAME}/>
    <Cel name="delivery fascia" position={[.397,.23,.033]} size={[.054,.055,.675]} colors={BODY}/>
  </>;
}

function OtherRows({section}: {section:boolean}) {
  const rows=section?[1.535]:[.478,.705,.90,1.31,1.535];
  return <>{rows.map((y,i)=>{
    const cropped = y<Y;
    return <Fragment key={y}>
      <Cel name={`stock deck ${i} platform`} position={[-.045,y,cropped?-.198:-.040]}
        size={[.669,.026,cropped ? .370 : .684]} colors={BODY} outline={2}/>
      {[-.273,-.105,.058,.22].filter(z=>!cropped||z<0).map((z,j)=><Fragment key={z}>
        <Spiral name={`stock helix ${i}-${j}`} y={y+.073} z={z} />
        <Bag name={`stock bag ${i}-${j}`} position={[.196,y+.100,z]}
          angles={[0,0,.035*((i+j)%3-1)]} colors={STOCK[(i+j)%STOCK.length]} />
      </Fragment>)}
    </Fragment>;
  })}</>;
}

function Sensors({beam,blocked}: {beam:boolean; blocked:boolean}) {
  const start:V3=[.405,.655,.301], end:V3=[.405,.655,-.258];
  const hit:V3=[.405,.655,LANE+.043];
  return <>
    <Cel name="beam emitter housing" position={[.405,.655,.324]} size={[.064,.062,.054]} colors={FRAME}/>
    <Cel name="beam receiver housing" position={[.405,.655,-.281]} size={[.064,.062,.044]} colors={FRAME}/>
    <Cel name="receiver support" position={[.400,.655,-.329]} size={[.040,.040,.055]}
      colors={BODY} outline={2} allowOverlap/>
    <Cel name="emitter support" position={[.370,.655,.333]} size={[.042,.033,.041]}
      colors={BODY} outline={2} allowOverlap/>
    <Glow name="lime emitter lens" position={start} radius={.016} color={beam?"#cfff56":"#58748b"}/>
    <Glow name="lime receiver lens" position={end} radius={.015} color={beam&&!blocked?"#cfff56":"#58748b"}/>
    {beam && <>
      <Tube name="high-contrast infrared visualization outer stripe" points={[start,blocked?hit:end]} radius={.013}>
        <StandardMaterial base_color={SENSOR[0]} unlit />
      </Tube>
      <Tube name="infrared visualization white core" points={[[start[0]+.009,start[1]+.005,start[2]],
        [(blocked?hit:end)[0]+.009,(blocked?hit:end)[1]+.005,(blocked?hit:end)[2]]]} radius={.0036}>
        <StandardMaterial base_color="#f0ffd0" unlit />
      </Tube>
    </>}
  </>;
}

function motion(f:number) {
  const phase=f>=521 ? f-398 : f;
  let turn=ease(124,256,phase);
  let x=mix(.146,.280,turn), y=Y+.102, tilt=-.075*ease(210,263,phase), roll=0;
  if(f<123) {
    const nudge=ease(4,47,f);
    turn=1+.33*nudge;
    x=mix(.280,.344,nudge);
    tilt=mix(-.075,-.44,nudge);
    roll=.18*Math.sin(Math.PI*ease(7,56,f));
  } else if(f>=737) {
    const jog=ease(737,815,f);
    turn=1+.39*jog;
    x+=.076*jog;
    tilt-=.54*jog;
    if(f>=815) {
      const fall=ramp(815,907,f);
      x+=.048*Math.sin(fall*Math.PI/2);
      y=mix(Y+.102,.375,fall*fall);
      tilt=mix(-.615,-1.43,ease(815,905,f));
      if(f>=907) {
        const settle=ramp(907,939,f);
        y=.375+.031*Math.sin(settle*Math.PI)*(1-settle);
        tilt=mix(-1.43,-Math.PI/2,ease(907,939,f));
      }
    }
  }
  return {turn, position:[x,y,LANE] as V3, angles:[roll,0,tilt] as V3};
}

const pages:Array<typeof words>=[];
for(const word of words) {
  const last=pages.at(-1);
  if(!last || last.length>=4 || /[.?]$/.test(last.at(-1)!.word) || word.start-last.at(-1)!.end>.22) {
    pages.push([]);
  }
  pages.at(-1)!.push(word);
}

function Typography({f}: {f:number}) {
  const seconds=f/FPS;
  const page=pages.find(p=>p[0].start<=seconds && p.at(-1)!.end+.08>seconds);
  const caption=page?.map(w=>w.word).join(" ");
  const testing=123<=f&&f<935;
  const sensor=378<=f&&f<510;
  const lettering={fontFamily:"Bahnschrift",fontWeight:700,textShadow:"0px 5px 2px #15203e"};
  return <>
    {testing && <div data-allow-overlap="text in the upper fascia lane" style={{position:"absolute",top:278,left:91,...lettering}}>
      <div style={{fontSize:34,letterSpacing:2,color:"#c7def9"}}>ILLUSTRATED TEST</div>
      <div style={{fontSize:58,color:f<521?"#ffd690":"#6cfcff"}}>{f<521?"ONE TURN":"TURN + RETRY"}</div>
    </div>}
    {sensor && <div data-allow-overlap="sensor annotation beside the optical path" style={{position:"absolute",top:1150,left:87,...lettering,fontSize:57,color:"#d8ffa4"}}>
      DROP SENSOR
    </div>}
    {caption && <div data-allow-overlap="subtitle lane above the tray" style={{position:"absolute",left:82,right:119,top:1515,color:"#fff8e9",
      textAlign:"center",fontSize:63,...lettering,textShadow:"0px 4px 2px #15203e, 2px 2px 2px #15203e"}}>
      {caption}
    </div>}
  </>;
}

function Vending({proof=false, muteGraphics=false}: {proof?:boolean; muteGraphics?:boolean}) {
  const frame=useCurrentFrame();
  const f=proof?(frame<66?frame:frame<130?frame-66+227:frame<197?frame-130+360:frame-197+731):frame;
  const pose=motion(f>=LOOP_RESET?0:f);
  const section=123<=f&&f<LOOP_RESET;
  const last=ease(941,LOOP_RESET,f);
  const first=ease(1,108,f);
  const target=f<123?OPEN_TARGET:blend(SIDE_TARGET,OPEN_TARGET,last);
  const position=f<123?blend(OPEN,[2.93,1.40,1.40],first):returnCamera(target,last);
  const viewport=f<123?mix(1.14,1.18,first):mix(1.40,1.14,last);
  const beam=378<=f&&f<931;
  const blocked=887<=f&&f<900;
  const shutter=f>=969;
  return <AbsoluteFill style={{background:AIR}}>
    <Camera3d transform={translation(position).lookingAt(target)}
      projection={{Orthographic:{scaling_mode:{FixedVertical:{viewport_height:viewport}}}}}/>
    <AmbientLight brightness={95}/>
    <DirectionalLight transform={Transform.fromXyz(2,5,3).lookingAt([0,0,0])} illuminance={8200} shadow_maps_enabled />
    <ToneMapping mode="none"/>
    <BreakRoom/>
    <Cabinet section={section}/>
    <OtherRows section={section}/>
    <Cel name="selected shelf deck" position={[-.032,Y,-.013]} size={[.687,.033,.645]} colors={SHELF} />
    <Cel name="gold fixed shelf edge" position={[EDGE+.007,Y+.002,LANE]} size={[.026,.025,.184]}
      colors={MARK} outline={3} allowOverlap/>
    <Cel name="rear drive motor" position={[-.317,AXLE,LANE]} size={[.096,.122,.134]} colors={BODY} outline={4}/>
    <Model src={staticFile("motor-mount.glb")} name="Forma bored mounting flange" position={[-.267,AXLE,LANE]}>
      <ToonMaterial base_color="#9bbaf6" shadow_color="#4b66a6" steps={2} outline={{width:3,color:INK}}/>
    </Model>
    <Spiral name="driven helix" y={AXLE} z={LANE} turn={pose.turn} hero/>
    <Bag name="next stock bag" position={[ -.020+.134*pose.turn,Y+.104,LANE]}
      colors={["#748bd6","#3a5291"]}/>
    <Bag name="active snack" position={pose.position} angles={pose.angles} colors={ORANGE} hero/>
    <Sensors beam={beam} blocked={blocked}/>
    {shutter && <div style={{position:"absolute",top:0,bottom:0,
      left:Math.round(1104-(f-969)*116),width:1160,background:"#172742",borderLeft:"10px solid #344e76",borderRight:"12px solid #233657"}}/>}
    {!muteGraphics && <Typography f={f}/>}
  </AbsoluteFill>;
}

const Proof = () => <Vending proof muteGraphics={Boolean(getInputProps().muteGraphics)} />;
const Full = () => <Vending muteGraphics={Boolean(getInputProps().muteGraphics)} />;
registerRoot(() => <>
  <Composition id="vending-cel" component={Full} width={W} height={H} fps={FPS} durationInFrames={FRAMES}/>
  <Composition id="contact-proof" component={Proof} width={W} height={H} fps={FPS} durationInFrames={423}/>
</>);
