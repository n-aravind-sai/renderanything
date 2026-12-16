import { AbsoluteFill, Composition, getInputProps, registerRoot, staticFile, useCurrentFrame } from 'raea';
import { Entity, Model, ToneMapping } from 'raea/3d';
import { Camera3d } from 'raea/camera';
import { AmbientLight, DirectionalLight } from 'raea/light';
import { ToonMaterial } from 'raea/pbr';
import { Quat, Transform } from 'raea/transform';
import timing from './assets/timing.json';

type Point = [number, number, number];
const palette: Record<string, [string, string]> = {
  concrete: ['#7e929d', '#546c80'], walls: ['#657e95', '#455975'],
  door: ['#9ab7c3', '#6b879c'], joints: ['#567181', '#41556a'], racks: ['#395977', '#233e5a'],
  beams: ['#5e7992', '#36566f'], shelves: ['#a2abb2', '#648294'],
  crate: ['#708591', '#45576d'], carton: ['#9d8f82', '#645e64'], tape: ['#bebcaa', '#829399'],
  fixtures: ['#728493', '#4a5d70'], daylight: ['#e4f4ed','#a5c3cc'], 'floor-lines': ['#b1afa1','#819392'],
  'wood-base': ['#947751','#684b41'], 'wood-blocks': ['#a3865e','#755e4c'],
  'wood-base-skirt': ['#947751','#684b41'], 'wood-blocks-near': ['#a3865e','#755e4c'],
  'wood-deck': ['#bea375','#8b7155'], witness: ['#ffd56b','#f2a433'],
  'witness-skirt': ['#ffd56b','#f2a433'],
  load: ['#b5a179','#7f6e59'], 'load-tape': ['#e0c99b','#a88c69'],
  jack: ['#7194ac','#386278'], 'jack-dark': ['#334861','#162738'], 'jack-wheel': ['#283445','#151f2b'],
  'jack-trim': ['#d7e0db','#8eacb7'], fork: ['#a6bbc8','#5e8095'],
  'flat-tip': ['#b6c7d0','#6c8ca1'], skirt: ['#7998b1','#526e85'], 'fork-link': ['#648399','#435d73'],
  roller: ['#fb983e','#c7532e'], 'roller-cap': ['#ffcb73','#e67538'],
  'load-wheel': ['#42617a','#20374e'], 'wheel-hub': ['#cbdce0','#7c9da7'],
};
const world = ['concrete','walls','door','joints','racks','beams','shelves','crate','carton','tape',
  'fixtures','daylight','floor-lines','wood-base','wood-blocks','wood-deck','witness','load','load-tape'];
const body = ['jack','jack-dark','jack-wheel','jack-trim'];
const openingPosition: Point = [-2.22, .87, 4.0];
const openingAim: Point = [-.91, .46, .04];
const sidePosition: Point = [.035, .58, 4.30];
const sideAim: Point = [.035, .205, .02];
const widePosition: Point = [-.83, 1.56, 4.45];
const wideAim: Point = [.11, .49, 0];
const { starts, events, frames } = timing;
const bottomBoards = [0, .52, 1.03];
const plainLabel = timing.pages.find(page => page.text === 'plain fork')!.start;
const rollerLabel = timing.pages.find(page => page.text === 'entry roller')!.start;

const ramp = (start: number, end: number, frame: number) => Math.max(0, Math.min(1, (frame - start) / (end - start)));
const mix = (a: number, b: number, p: number) => a + (b - a) * p;
const ease = (start: number, end: number, frame: number) => {
  const p = ramp(start, end, frame);
  return p * p * (3 - 2 * p);
};
const move = (a: Point, b: Point, p: number): Point => [mix(a[0], b[0], p), mix(a[1], b[1], p), mix(a[2], b[2], p)];
const place = (xyz: Point, pitch = 0) => Transform.fromXyz(...xyz).withRotation(Quat.fromEuler('XYZ', 0, 0, pitch));

function Part({ name, color = name }: { name: string; color?: string }) {
  const [base, shade] = palette[color];
  const mount = ['jack-dark','fork-link','fork-link-far','wood-blocks','wood-blocks-near','wood-base-skirt',
    'witness','witness-skirt'].includes(name);
  const hero = ['jack','fork','flat-tip','roller','load-wheel'].includes(name);
  return <Model name={name} src={staticFile(`${name}.glb`)} allowOverlap={mount}>
    <ToonMaterial base_color={base} shadow_color={shade} steps={2}
      outline={hero ? {width:1.2,color:'#26354b'} : undefined}/>
  </Model>;
}

// Each roller follows the top corner only while its circle can touch a lower board.
function riseAt(x: number, centerY: number, radius: number) {
  let rise = 0;
  for (const edge of bottomBoards) {
    const gap = Math.max(0, edge - x, x - (edge + .12));
    if (gap < radius) rise = Math.max(rise, .036 + Math.sqrt(radius * radius - gap * gap) - centerY);
  }
  return rise;
}

function approach(f: number, start: number, hit: number) {
  return mix(-.31, .008, ramp(start, hit, f)) - .024 * ease(hit, hit + 8, f);
}

function movement(f: number) {
  if (f < starts.consequence) return { x: approach(f, 0, events.open_hit), roller: false };
  if (f < starts.fix) return { x: approach(f, starts.consequence, events.control_hit), roller: false };
  const release = starts.proof + 65;
  const firstBoard = starts.proof + 122;
  const secondWheel = starts.proof + 175;
  const seated = starts.payoff + 36;
  const x = f < release ? mix(-.31, -.039, ramp(events.roller_touch - 28, events.roller_touch, f))
    : f < firstBoard ? mix(-.039, .103, ease(release, firstBoard, f))
    : f < secondWheel ? mix(.103, .276, ramp(firstBoard, secondWheel, f))
    : mix(.276, 1.16, ease(secondWheel, seated, f));
  return { x, roller: true };
}

function PalletJack({ f }: { f: number }) {
  const { x, roller } = movement(f);
  const smallRise = roller ? riseAt(x, .044, .040) : 0;
  const loadRise = roller ? riseAt(x - .255, .063, .063) : 0;
  const tilt = Math.atan(Math.max(smallRise / 1.18, loadRise / .925));
  const cutaway = f >= starts.consequence && f < starts.payoff + 12;
  const shownZ = cutaway ? [.255] : [-.255, .255];
  const hit = (f >= events.open_hit && f < events.open_hit + 6)
    || (f >= events.control_hit && f < events.control_hit + 9);
  return <>
    <Entity transform={place([x, 0, 0])}>{body.map(name => <Part name={name} key={name}/>)}</Entity>
    <Entity transform={place([x - 1.18, .08, 0], tilt)}>
      <Entity transform={place([1.18, -.08, 0])}>
        <Part name="fork"/><Part name="fork-link"/>
        {!cutaway && <><Part name="skirt"/><Part name="fork-far" color="fork"/>
          <Part name="fork-link-far" color="fork-link"/></>}
        {!roller && <Part name="flat-tip" color={hit ? 'roller' : 'flat-tip'}/>}
        {!roller && !cutaway && <Part name="flat-tip-far" color="flat-tip"/>}
      </Entity>
    </Entity>
    {shownZ.map(z => <Entity key={z} transform={place([x - .255,.063 + loadRise,z], -x / .063)}>
      <Part name="load-wheel"/><Part name="wheel-hub"/>
    </Entity>)}
    {roller && shownZ.map(z => <Entity key={z} transform={place([x,.044 + Math.max(smallRise, loadRise * 1.18 / .925),z], -x / .040)}>
      <Part name="roller"/><Part name="roller-cap"/>
    </Entity>)}
  </>;
}

function Picture() {
  const frame = useCurrentFrame();
  const { muteGraphics = false, cover = false } = getInputProps();
  const reset = events.loop + 14;
  const f = frame < reset ? frame : 0;
  const into = ease(starts.problem, starts.consequence - 7, f);
  const out = ease(starts.payoff, events.loop, f);
  const proof = f >= starts.consequence - 4 && f < starts.payoff;
  const drift = ease(0, 58, f);
  const lead = move(openingPosition, [-2.05, .81, 3.71], drift);
  const camera = f < starts.payoff ? move(lead, sidePosition, into) : move(sidePosition, widePosition, out);
  const target = f < starts.payoff ? move(openingAim, sideAim, into) : move(sideAim, wideAim, out);
  const fov = f < starts.payoff ? mix(1.015,.35,into) : mix(.35,.84,out);
  const caption = timing.pages.find(page => page.start <= frame && frame < page.end)?.text;
  const tested = f >= starts.consequence && f < starts.payoff;
  const ink = {fontFamily:'Bahnschrift', fontWeight:700, color:'#fff5e4', textShadow:'0px 4px 3px #182537'};
  const wipe = ramp(events.loop, frames - 1, frame);
  return <AbsoluteFill style={{ background:'#32455d' }}>
    <Camera3d transform={place(camera).lookingAt(target)} projection={{ Perspective:{ fov } }}/>
    <ToneMapping mode="none"/>
    <AmbientLight brightness={105}/>
    <DirectionalLight transform={place([-3.2,5.5,3.9]).lookingAt([0,0,0])} illuminance={8000} shadow_maps_enabled/>
    {world.map(name => <Part key={name} name={name}/>)}
    {!proof && <><Part name="wood-blocks-near"/><Part name="wood-base-skirt"/><Part name="witness-skirt"/></>}
    <PalletJack f={f}/>
    {frame >= events.loop && <div style={{position:'absolute', top:-5, bottom:-5,
      width:1120, left:1085 - 2228 * wipe, background:'#395977', borderLeft:'15px solid #517391',
      borderRight:'7px solid #284560'}}/>}
    {!muteGraphics && !cover && <>
      <div style={{...ink, position:'absolute', left:82, top:238, fontSize:27, letterSpacing:4}}>THE MOTION LABS</div>
      {tested && <div style={{...ink, position:'absolute', left:87, top:303, fontSize:36}}>
        <div style={{fontSize:29, letterSpacing:2, color:'#d9e7ec'}}>ILLUSTRATED TEST</div>
        {plainLabel <= f && f < starts.fix && <div style={{marginTop:9, color:'#edaf72'}}>PLAIN TIP</div>}
        {f >= rollerLabel && <div style={{marginTop:9, color:'#ffcc80'}}>ENTRY ROLLER</div>}
      </div>}
      {caption && <div style={{...ink, position:'absolute', left:104, right:159, top:1364,
        textAlign:'center', fontSize:61}}>{caption}</div>}
    </>}
    {cover && <>
      <div style={{...ink, position:'absolute', left:85, top:238, fontSize:32, letterSpacing:5}}>THE MOTION LABS</div>
      <div style={{...ink, position:'absolute', left:82, top:306, fontSize:105, lineHeight:1.05}}>
        THIS TINY<br/><span style={{color:'#ffc46b'}}>WHEEL</span>
      </div>
    </>}
  </AbsoluteFill>;
}

registerRoot(() => <Composition id="pallet-jack" component={Picture} width={1080} height={1920}
  fps={30} durationInFrames={frames}/>);
