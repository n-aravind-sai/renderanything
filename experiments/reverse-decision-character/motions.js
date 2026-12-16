import { DURATION, CONTACT, WATCH_LUG, pickup } from './pose.js';

const TAU = 2*Math.PI;
const zero = [0,0,0];
const lo = [-.652,1.86,.115];
const hi = [.652,1.86,.115];
const down = [0,-.97,.23];
const forward = [0,.02,1];
const heroFeet = [[-.267,.209,.025],[.267,.209,.07]];
const catFeet = [[-.215,.088,.477],[.215,.088,.477],[-.245,.088,-.522],[.245,.088,-.522]];
const baseHero = {
  travel:zero, yaw:0, hip:0, shift:0, spine:zero, head:[0,.085,0], headShift:0, blink:0,
  wrists:[lo,hi], hands:[down,down], fingers:[.29,.29], feet:heroFeet, toes:[0,0], watch:null, watchYaw:0,
};
const baseCat = {
  travel:zero, yaw:0, hip:0, shift:0, bodyZ:0, body:zero, head:zero, headLift:0, blink:0, mouth:0, ears:0,
  tail:[.83,.10,.61], feet:catFeet, toes:[0,0,0,0],
};

export const SPECS = { hero:baseHero, cat:baseCat };
export const catalog = { hero:[], cat:[] };

function mix(a,b,w) {
  if (Array.isArray(a) && Array.isArray(b)) return a.map((v,i)=>mix(v,b[i],w));
  if (typeof a==='number' && typeof b==='number') return a+(b-a)*w;
  return w<.5?a:b;
}

function clip(actor,id,name,category,duration,sample,details={}) {
  catalog[actor].push({id,name,category,duration,loop:false,events:[],...details,sample});
}

function keys(actor,id,name,category,duration,rows,details={}) {
  const base=SPECS[actor];
  const stops=rows.map(([t,values])=>[t,{...base,...values}]);
  if(stops[0][0]!==0 || stops.at(-1)[0]!==1 || stops.some(([t],i)=>i>0&&t<=stops[i-1][0])) {
    throw new Error(`Missing or unsorted endpoints for ${id}`);
  }
  clip(actor,id,name,category,duration,(ts)=>{
    const t=Math.max(0,Math.min(1,ts/duration));
    const i=Math.max(1,stops.findIndex(([end])=>end>=t));
    const [start,a]=stops[i-1];
    const [end,b]=stops[i];
    const fraction=(t-start)/(end-start);
    const curve=fraction*fraction*(3-2*fraction);
    return Object.fromEntries(Object.keys(base).map((k)=>[k,mix(a[k],b[k],curve)]));
  },details);
}

function stride(t,offset,stance,length,lift) {
  const phase=((t+offset)%1+1)%1;
  if (phase<stance) return { along:length*(.5-phase/stance), y:0, pitch:0 };
  const gap=(phase-stance)/(1-stance);
  const ease=gap*gap*(3-2*gap);
  return { along:length*(ease-.5), y:lift*Math.sin(Math.PI*gap)**1.5, pitch:.30*Math.sin(TAU*gap) };
}

const footsteps=(seconds,phases,limbs)=>phases.map((phase,i)=>({time:+(seconds*phase).toFixed(3),event:'foot plant',limb:limbs[i]}));

function heroGait(id,name,seconds,length,height,stance,heading,bend) {
  clip('hero',id,name,'Movement',seconds,(time)=>{
    const p=time/seconds;
    const phase=p*TAU;
    const a=stride(p,0,stance,length,height);
    const b=stride(p,.5,stance,length,height);
    const side=heading==='side';
    const sign=heading==='back'?-1:1;
    const push=.14*Math.sin(phase);
    const run=name==='Run';
    return {...baseHero,
      hip:bend+(name==='Run'?.095:.034)*(-Math.cos(phase*2)), shift:.054*Math.sin(phase),
      spine:[name==='Run'?.20:name==='Sneak'?.17:0,.085*Math.sin(phase),-.045*Math.cos(phase)],
      head:[name==='Sneak'?.10:0,-.07*Math.sin(phase),.022*Math.cos(phase)],
      wrists:run?[[-.60,2.24-.20*Math.sin(phase),.24-.53*Math.sin(phase)],
        [.60,2.24+.20*Math.sin(phase),.24+.53*Math.sin(phase)]]:
        [[-.66,1.87,.10-push*sign],[.66,1.87,.10+push*sign]],
      hands:[[-.03,-1,-push],[.03,-1,push]],
      feet:[a,b].map(({along,y},i)=>[heroFeet[i][0]+(side?along:0),.209+y,heroFeet[i][2]+(side?0:along*sign)]),
      toes:[a.pitch*sign,b.pitch*sign],
    };
  },{loop:true,locomotion:{axis:heading,speed:+(length/(seconds*stance)).toFixed(3)},
      events:footsteps(seconds,[0,.5],['left','right'])});
}

clip('hero','idle','Idle and blink','Movement',3.2,(t)=>({...baseHero,
  hip:.014*Math.sin(TAU*t/3.2),spine:[.015*Math.sin(TAU*t/3.2),0,.014*Math.sin(TAU*t/3.2)],
  head:[-.017*Math.sin(TAU*t/3.2),.08,.019*Math.sin(TAU*t/3.2)],blink:t>1.78&&t<1.93?1:0,
}),{loop:true});
heroGait('walk','Walk',1.24,.70,.14,.63,'forward',-.055);
heroGait('run','Run',.78,1.13,.30,.41,'forward',-.10);
heroGait('sneak','Sneak',1.65,.53,.18,.70,'forward',-.23);
heroGait('backpedal','Backpedal',1.10,.57,.13,.63,'back',-.055);
heroGait('side-step','Side step',1.34,.41,.115,.64,'side',-.06);

const crouch={hip:-.55,spine:[.31,0,0],head:[-.19,.1,0],wrists:[[-.63,2.15,.41],[.63,2.15,.41]],hands:[forward,forward]};
const brace={hip:-.15,spine:[.16,0,0],head:[-.10,0,0],wrists:[[-.55,2.50,.50],[.55,2.50,.50]],hands:[forward,forward],fingers:[.67,.67]};
const reach={spine:[.13,.09,-.07],head:[.19,.33,.01],wrists:[lo,[.81,2.53,.63]],hands:[down,[.42,-.20,.82]],fingers:[.30,.08]};
keys('hero','crouch','Crouch and rise','Movement',2.7,[[0,{}],[.31,crouch],[.62,crouch],[1,{}]]);
keys('hero','jump','Jump and land','Movement',1.62,[[0,{}],[.22,crouch],[.31,{...brace,travel:[0,.15,0]}],
  [.49,{...brace,travel:[0,.91,0],hip:-.30,feet:[[-.28,.38,.13],[.27,.47,.23]]}],
  [.67,{...brace,travel:[0,.26,0]}],[.73,{...crouch,hip:-.42}],[1,{}]],{events:[{time:.50,event:'takeoff'},{time:1.18,event:'landing'}]});
keys('hero','stumble','Stumble and recover','Movement',2.26,[[0,{}],[.16,{...reach,head:[-.22,.29,-.19],hip:-.22}],
  [.34,{hip:-.30,spine:[-.21,.17,.22],head:[.21,-.34,-.27],wrists:[[-1.07,2.48,.20],[.99,2.56,.29]],
    feet:[[-.39,.329,-.11],[.32,.209,.32]],toes:[-.25,0]}],
  [.61,{...brace,feet:[[-.33,.209,-.21],[.32,.209,.23]]}],[1,{}]],{events:[{time:.77,event:'recovering step',limb:'right'}]});
for(const sign of [-1,1]) {
  keys('hero',`turn-${sign<0?'left':'right'}`,`Turn ${sign<0?'left':'right'}`,'Movement',1.47,[[0,{}],
    [.26,{head:[0,sign*.38,0],spine:[0,sign*.13,0],hip:-.04}],
    [.54,{yaw:sign*.68,head:[0,sign*.20,0],feet:[[-.29,.319,.13],[.26,.209,.06]]}],
    [.76,{yaw:sign*1.24,head:[0,sign*.09,0],feet:[[-.27,.209,.04],[.27,.285,.14]]}],
    [1,{yaw:sign*Math.PI/2}]],{events:[{time:1.12,event:'turning foot plant',limb:'left'}]});
}

keys('hero','look-around','Look around','Acting',3.4,[[0,{}],[.22,{head:[.06,-.71,.05],spine:[0,-.15,0]}],
  [.43,{head:[.025,-.62,.08]}],[.66,{head:[-.11,.65,-.10],spine:[0,.16,0]}],[.81,{head:[-.07,.62,-.08]}],[1,{}]]);
keys('hero','double-take','Double take','Acting',2.25,[[0,{}],[.23,{head:[.12,.54,0]}],[.37,{head:[0,-.14,.04]}],
  [.48,{head:[-.20,.76,-.08],spine:[-.09,.11,0],hip:-.035}],[.78,{head:[-.16,.66,-.065],spine:[-.065,.09,0]}],[1,{}]]);
keys('hero','startle','Startle','Acting',1.78,[[0,{}],[.17,{...brace,hip:-.20}],
  [.31,{hip:.055,spine:[-.16,0,.07],head:[-.26,-.09,.05],wrists:[[-.87,2.86,.36],[.87,2.86,.36]],
    hands:[[-.19,1,.21],[.19,1,.21]], fingers:[0,0]}],[.47,{...brace,head:[-.10,.14,.06]}],[1,{}]]);
keys('hero','nod','Nod','Acting',1.8,[[0,{}],[.20,{head:[-.13,.085,.015]}],[.37,{head:[.31,.085,0]}],
  [.55,{head:[-.08,.085,0]}],[.72,{head:[.21,.085,.015]}],[1,{}]]);
keys('hero','shake-head','Shake head','Acting',2.15,[[0,{}],[.20,{head:[.045,-.38,.05]}],[.36,{head:[.03,.40,-.04]}],
  [.54,{head:[.06,-.36,.055]}],[.72,{head:[.018,.25,-.044]}],[1,{}]]);
keys('hero','listen','Listen closely','Acting',2.96,[[0,{}],[.29,{head:[.11,-.28,-.19],spine:[.10,-.13,-.07],
  wrists:[[-.49,3.14,.20],hi],hands:[[.01,1,.19],down],fingers:[.12,.29]}],[.73,{head:[.09,-.36,-.15],spine:[.09,-.1,-.065],
    wrists:[[-.51,3.12,.22],hi],hands:[[.01,1,.19],down],fingers:[.12,.29]}],[1,{}]]);
keys('hero','wave','Wave','Acting',2.5,[[0,{}],[.22,{wrists:[lo,[.93,3.25,.30]],hands:[down,[.16,1,.06]],fingers:[.29,0]}],
  [.43,{wrists:[lo,[.98,3.24,.32]],hands:[down,[.48,1,.07]],fingers:[.29,0]}],
  [.60,{wrists:[lo,[.88,3.25,.31]],hands:[down,[-.34,1,.07]],fingers:[.29,0]}],
  [.77,{wrists:[lo,[.96,3.23,.30]],hands:[down,[.38,1,.06]],fingers:[.29,0]}],[1,{}]]);
keys('hero','shield-eyes','Shield eyes','Acting',2.65,[[0,{}],[.27,{head:[-.17,.30,-.095],wrists:[lo,[.42,3.90,.45]],
  hands:[down,[-.95,.025,.29]],fingers:[.29,.04]}],[.78,{head:[-.14,-.06,-.08],wrists:[lo,[.43,3.87,.46]],
    hands:[down,[-.95,.025,.29]],fingers:[.29,.04]}],[1,{}]]);
keys('hero','reach','Reach and retract','Props',2.08,[[0,{}],[.22,{head:[.08,.25,0]}],[.50,reach],[.63,reach],[1,{}]]);
keys('hero','point','Point','Props',2.34,[[0,{}],[.33,{...reach,head:[.02,.39,0],wrists:[lo,[1.25,2.69,.40]],
  hands:[down,[.88,.03,.40]],fingers:[.29,0]}],[.73,{...reach,wrists:[lo,[1.25,2.69,.40]],hands:[down,[.88,.03,.40]],fingers:[.29,0]}],[1,{}]]);
keys('hero','push','Two-hand push','Props',2.38,[[0,{}],[.27,brace],[.54,{...brace,hip:-.16,spine:[.28,0,0],
  wrists:[[-.51,2.63,1.02],[.51,2.63,1.02]],fingers:[.13,.13]}],[.73,{...brace,hip:-.13,wrists:[[-.51,2.63,.82],[.51,2.63,.82]]}],[1,{}]],
  {events:[{time:.64,event:'both hands set'},{time:1.29,event:'push peak'}]});
keys('hero','pull','Two-hand pull','Props',2.53,[[0,{}],[.29,{...brace,spine:[.13,0,0],wrists:[[-.49,2.51,.86],[.49,2.51,.86]]}],
  [.53,{...brace,hip:-.24,spine:[-.31,0,0],wrists:[[-.58,2.27,.38],[.58,2.27,.38]],fingers:[.89,.89]}],[.77,brace],[1,{}]],
  {events:[{time:.73,event:'both hands grip'},{time:1.34,event:'pull peak'}]});

function watchPose(time) {
  const p=pickup(time);
  return {...baseHero,head:[p.headPitch,p.headYaw,-.02-p.posture*.044],headShift:p.posture*.029,
    wrists:[lo,p.wrist.toArray()],hands:[down,p.direction.toArray()],fingers:[.28,p.pinch],
    blink:Math.abs(time-1.06)<.055?1:0,watch:[p.watchLug.x,p.watchLug.y-WATCH_LUG,p.watchLug.z]};
}
clip('hero','watch-pickup','Pick up the watch','Props',DURATION,watchPose,
  {prop:'watch',events:[{time:CONTACT,event:'pinch lock',limb:'right'},{time:1.82,event:'lift off',limb:'right'}]});
clip('hero','watch-hold','Inspect the watch','Props',2.75,(t)=>{
  const held=watchPose(DURATION);
  return {...held,head:[.09+.11*Math.sin(t*TAU/2.75),.35+.12*Math.sin(t*TAU/2.75),-.04],blink:t>1.25&&t<1.39?1:0};
},{loop:true,prop:'watch'});
clip('hero','watch-put-down','Set down the watch','Props',DURATION,(t)=>watchPose(DURATION-t),
  {prop:'watch',events:[{time:1.98,event:'watch meets surface'},{time:2.15,event:'release',limb:'right'}]});

function catGait(id,name,seconds,length,height,stance,offsets,hipDrop) {
  clip('cat',id,name,'Movement',seconds,(time)=>{
    const p=time/seconds;
    const phase=TAU*p;
    const legs=offsets.map((o)=>stride(p,o,stance,length,height));
    return {...baseCat,hip:hipDrop+.036*Math.cos(phase*2),shift:.027*Math.sin(phase),
      body:[.07*Math.sin(phase*2),.03*Math.sin(phase),.06*Math.sin(phase)],
      head:[-.061*Math.sin(phase*2),-.036*Math.sin(phase),-.028*Math.sin(phase)],
      feet:legs.map(({along,y},i)=>[catFeet[i][0],catFeet[i][1]+y,catFeet[i][2]+along]),
      toes:legs.map((foot)=>foot.pitch*.51),tail:[.76,.49*Math.sin(phase),.52],
    };
  },{loop:true,locomotion:{axis:'forward',speed:+(length/(seconds*stance)).toFixed(3)},
    events:footsteps(seconds,offsets.map((o)=>(1-o)%1),['front-left','front-right','rear-left','rear-right'])});
}
clip('cat','idle','Idle and blink','Movement',3.0,(t)=>({...baseCat,hip:.012*Math.sin(t*TAU/3),
  tail:[.78,.22*Math.sin(t*TAU/3),.57],head:[.022*Math.sin(t*TAU/3),.055*Math.sin(t*TAU/3),0],blink:t>1.50&&t<1.64?1:0}),{loop:true});
catGait('walk','Walk',1.09,.55,.105,.72,[.25,.75,0,.5],-.04);
catGait('trot','Trot',.78,.68,.17,.57,[0,.5,.5,0],-.06);
catGait('run','Run',.70,.85,.22,.42,[.57,.74,0,.20],-.10);
catGait('stalk','Low stalk',1.58,.43,.10,.77,[.25,.75,0,.5],-.25);

const catSit={hip:-.20,body:[-.42,0,0],bodyZ:-.08,head:[.39,0,0],feet:[catFeet[0],catFeet[1],[-.30,.088,-.43],[.30,.088,-.43]],tail:[.02,.33,.72]};
const catLow={hip:-.315,body:[.10,0,0],head:[-.12,0,0],feet:[[-.26,.088,.61],[.26,.088,.63],[-.26,.088,-.49],[.26,.088,-.49]],tail:[.01,-.15,.25]};
const catLie={hip:-.43,body:[.03,0,.08],head:[.30,.24,.09],headLift:-.146,
  feet:[[-.28,.088,.64],[.27,.088,.71],[-.31,.088,-.39],[.34,.088,-.41]],tail:[-.37,1.05,-.17]};
const catWatch={...catSit,head:[-.08,.41,.09],ears:.43};
keys('cat','sit','Sit','Movement',1.70,[[0,{}],[.29,{...catSit,hip:-.065,body:[-.14,0,0]}],[.67,catSit],[1,catSit]]);
keys('cat','stand','Stand from sitting','Movement',1.55,[[0,catSit],[.43,{...catSit,hip:-.095,body:[-.16,0,0]}],[1,{}]]);
keys('cat','crouch','Crouch','Movement',1.85,[[0,{}],[.40,catLow],[.68,catLow],[1,{}]]);
keys('cat','pounce','Pounce','Movement',1.75,[[0,{}],[.26,{...catLow,travel:[0,0,-.22]}],
  [.49,{...catLow,travel:[0,.62,.24],hip:-.10,head:[-.18,0,0],feet:[[-.25,.24,.85],[.25,.22,.88],[-.24,.28,-.74],[.24,.31,-.66]]}],
  [.64,{...catLow,travel:[0,.13,.80],feet:[[-.24,.085,.72],[.24,.085,.72],[-.24,.31,-.62],[.24,.32,-.62]]}],
  [.77,{...catLow,travel:[0,0,.96]}],[1,{travel:[0,0,.96]}]],{events:[{time:.56,event:'push off',limb:'rear paws'},{time:1.19,event:'land',limb:'front paws'}]});
keys('cat','hop','Hop and land','Movement',1.55,[[0,{}],[.23,catLow],
  [.50,{...catLow,hip:-.09,travel:[.33,.65,0],feet:catFeet.map(([x,y,z])=>[x,y+.20,z*.75]),tail:[1.13,-.25,.48]}],
  [.73,{...catLow,travel:[.67,0,0]}],[1,{travel:[.67,0,0]}]],{events:[{time:1.13,event:'land'}]});
keys('cat','lie-down','Lie down','Movement',2.25,[[0,{}],[.35,catLow],[.73,catLie],[1,catLie]]);
keys('cat','wake','Wake up and stand','Movement',2.75,[[0,{...catLie,blink:1}],[.28,{...catLie,head:[-.07,.25,.09]}],
  [.56,catLow],[.84,{head:[-.10,-.23,.09]}],[1,{}]]);

keys('cat','look','Look left and right','Acting',2.85,[[0,{}],[.24,{...catWatch}],[.48,{...catWatch,head:[.09,-.55,-.095],ears:.79}],
  [.72,{...catWatch,head:[-.20,.12,.07]}],[1,{}]]);
keys('cat','ear-twitch','Ear twitch','Acting',1.67,[[0,{}],[.22,{ears:.9,head:[-.04,.10,.035]}],[.37,{ears:.18,head:[-.04,.14,.035]}],
  [.49,{ears:-.68,head:[-.09,.32,.12]}],[.72,{ears:.32,head:[-.03,.23,.08]}],[1,{}]]);
keys('cat','tail-flick','Tail flick','Acting',2.48,[[0,catSit],[.2,{...catSit,tail:[.30,-.74,.80]}],[.38,{...catSit,tail:[.65,1.27,.91]}],
  [.64,{...catSit,tail:[.43,-1.28,.51]}],[.82,{...catSit,tail:[.39,.87,.55]}],[1,catSit]],{loop:true});
keys('cat','sniff','Sniff the ground','Acting',2.76,[[0,{}],[.25,{...catLow,head:[.29,-.17,.05]}],[.39,{...catLow,head:[.42,.18,.06]}],
  [.5,{...catLow,head:[.31,.24,-.05]}],[.65,{...catLow,head:[.39,.38,.06]}],[.81,{...catLow,head:[.32,.15,0]}],[1,{}]]);
keys('cat','startle','Startled arch','Acting',1.95,[[0,{}],[.26,{hip:.107,body:[-.15,0,-.12],head:[-.22,.17,.065],ears:-.68,
  feet:catFeet.map(([x,y,z])=>[x*1.22,y,z*.82]),tail:[1.57,.26,.87]}],[.57,{hip:.073,head:[-.13,.33,0],ears:-.54,tail:[1.46,.33,.84]}],[1,{}]]);
keys('cat','hiss','Hiss','Acting',2.18,[[0,{}],[.34,{...catLow,head:[-.16,.30,.025],ears:-1.05,mouth:1.15,tail:[1.1,-.83,1.20]}],
  [.59,{...catLow,head:[-.21,.19,.06],ears:-.98,mouth:1.10,tail:[1.29,-.31,1.05]}],[1,{}]],{events:[{time:.74,event:'hiss'}]});
keys('cat','meow','Meow','Acting',1.90,[[0,catSit],[.22,{...catSit,head:[.25,0,0]}],[.42,{...catSit,mouth:.97,head:[.05,.11,0]}],
  [.66,{...catSit,mouth:.45,head:[.13,.15,0]}],[1,catSit]],{events:[{time:.79,event:'meow'}]});
keys('cat','yawn','Yawn','Acting',2.95,[[0,catSit],[.25,{...catSit,blink:1,head:[.15,.13,0]}],
  [.48,{...catSit,head:[-.19,.13,0],mouth:1.7,blink:1}],[.70,{...catSit,head:[-.20,.13,0],mouth:1.58,blink:1}],[1,catSit]]);
keys('cat','stretch','Stretch','Acting',3.02,[[0,{}],[.31,{hip:-.18,body:[.39,0,0],head:[-.18,0,0],
  feet:[[-.22,.088,.95],[.22,.088,.97],catFeet[2],catFeet[3]],tail:[.93,.23,.44]}],
  [.67,{hip:-.18,body:[.39,0,0],head:[-.23,.12,0],feet:[[-.22,.088,.95],[.22,.088,.97],catFeet[2],catFeet[3]],tail:[.98,.15,.38]}],[1,{}]]);
clip('cat','sleep','Sleep and breathe','Acting',3.25,(t)=>({...baseCat,...catLie,blink:1,hip:catLie.hip+.012*Math.sin(TAU*t/3.25),
  tail:[-.37,1.05+.061*Math.sin(TAU*t/3.25),-.17]}),{loop:true});
const leftUp=(y,z,x=-.25)=>[[x,y,z],catFeet[1],catFeet[2],catFeet[3]];
keys('cat','groom','Groom front paw','Acting',2.75,[[0,catSit],[.24,{...catSit,head:[.51,-.25,.13],feet:leftUp(.52,.66,-.23)}],
  [.41,{...catSit,head:[.58,-.34,.21],mouth:.30,feet:leftUp(.62,.65,-.21)}],[.57,{...catSit,head:[.45,-.31,.18],feet:leftUp(.53,.65,-.23)}],
  [.74,{...catSit,head:[.55,-.40,.18],mouth:.36,feet:leftUp(.64,.64,-.21)}],[1,catSit]],{loop:true});
keys('cat','paw-tap','Paw tap','Props',1.82,[[0,{}],[.34,{head:[.25,-.15,.06],feet:leftUp(.33,.78)}],
  [.55,{head:[.22,-.29,.09],feet:leftUp(.096,.97),toes:[-.12,0,0,0]}],[.73,{head:[.18,-.20,.08],feet:leftUp(.14,.74)}],[1,{}]],
  {events:[{time:1.00,event:'paw contact',limb:'front-left'}]});
keys('cat','swat','Paw swat','Props',1.78,[[0,{}],[.30,{...catLow,head:[-.12,-.37,-.06],feet:leftUp(.42,.56,-.25)}],
  [.50,{...catLow,shift:.072,head:[-.12,.21,.09],feet:leftUp(.31,.87,.08),toes:[-.28,0,0,0],tail:[1.19,-.86,.72]}],
  [.65,{...catLow,feet:leftUp(.21,.68,-.14),tail:[1.04,.69,.66]}],[1,{}]],{events:[{time:.89,event:'swat contact',limb:'front-left'}]});
keys('cat','scratch','Scratch','Props',2.38,[[0,{}],[.25,{...catLow,head:[.14,-.43,.18],feet:leftUp(.19,.79)}],
  [.38,{...catLow,feet:leftUp(.096,.99)}],[.49,{...catLow,feet:leftUp(.24,.62)}],[.63,{...catLow,feet:leftUp(.096,.96)}],
  [.74,{...catLow,feet:leftUp(.23,.63)}],[.86,{...catLow,feet:leftUp(.096,.94)}],[1,{}]],
  {events:[{time:.90,event:'scrape 1'},{time:1.50,event:'scrape 2'},{time:2.05,event:'scrape 3'}]});
