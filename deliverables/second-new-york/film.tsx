import {
  AbsoluteFill, Audio, Composition, Img, registerRoot, staticFile, useCurrentFrame,
} from 'raea';
import timeline from './timeline.json';

const W = 1920;
const H = 1080;
const { fps, seconds, shots } = timeline;
const WINDOW = [1672, 941] as const;
const GOLD = '#f8cb8d';
const WHITE = '#fff1dc';

const lerp = (a: number, b: number, t: number) => a + (b - a) * t;
const clamp = (u: number) => Math.min(1, Math.max(0, u));
const smooth = (u: number) => { const x = clamp(u); return x * x * (3 - 2 * x); };
const ramp = (t: number, start: number, end: number) => smooth((t - start) / (end - start));
const px = (left: number, top: number, width: number, height: number) => ({
  position: 'absolute' as const, left, top, width, height,
});

function Asset({ art, left, top, width, height, opacity = 1 }: {
  art: string; left: number; top: number; width: number; height: number; opacity?: number;
}) {
  return <Img src={staticFile(`${art}.png`)} style={{ ...px(left, top, width, height), opacity, objectFit: 'fill' }} />;
}

function Opening({ t }: { t: number }) {
  const approach = ramp(t, .44, 2.42);
  const reveal = ramp(t, 3.55, 5.20);
  const left = lerp(lerp(470, 285, approach), 0, reveal);
  const top = lerp(lerp(325, 255, approach), 0, reveal);
  const width = lerp(lerp(736, 940, approach), WINDOW[0], reveal);
  const scale = W / width;
  const world = (x: number, y: number, width: number, height: number) => ({
    left: (x - left) * scale, top: (y - top) * scale, width: width * scale, height: height * scale,
  });
  const handScale = .255;
  const moveIn = ramp(t, .94, 2.43);
  const lower = ramp(t, 2.42, 3.59);
  const withdraw = ramp(t, 3.59, 4.79);
  const x = 809 + 444 * (1 - moveIn) + 850 * withdraw;
  const y = 432 + 35 * lower - 92 * withdraw;
  const handBox = world(x, y, WINDOW[0] * handScale, WINDOW[1] * handScale);
  const contact = 3.59;

  return <AbsoluteFill style={{ overflow: 'hidden', background: '#1c2227' }}>
    <Asset art="basement" {...world(0, 0, ...WINDOW)} />
    {t >= contact && <Asset art="rowhouse" {...world(850, 598.6, 1024 * .079, 1536 * .079)} />}
    {t < contact
      ? <Asset art="hand" {...handBox} />
      : t < 4.79 && <>
        <div style={{ ...px(handBox.left, handBox.top, handBox.width, 572 * handScale * scale), overflow: 'hidden' }}>
          <Asset art="hand" left={0} top={0} width={handBox.width} height={handBox.height} />
        </div>
        <div style={{ ...px(handBox.left + 436 * handScale * scale, handBox.top + 572 * handScale * scale,
          (WINDOW[0] - 436) * handScale * scale, (WINDOW[1] - 572) * handScale * scale), overflow: 'hidden' }}>
          <Asset art="hand" left={-436 * handScale * scale} top={-572 * handScale * scale}
            width={handBox.width} height={handBox.height} />
        </div>
      </>}
  </AbsoluteFill>;
}

function Caption({ kicker, text, t, span }: { kicker?: string; text: string; t: number; span: number }) {
  const opacity = ramp(t, .43, .86) * (1 - ramp(t, span - .75, span - .18));
  return <div style={{ ...px(0, 700, W, 380), opacity,
    backgroundImage: 'linear-gradient(180deg, transparent, rgba(13,19,25,.93))',
    color: WHITE, padding: '119px 104px 0', fontFamily: 'Georgia' }}>
    {!!kicker && <div style={{ color: GOLD, fontFamily: 'Segoe UI', fontSize: 24, fontWeight: 700,
      letterSpacing: 3, marginBottom: 10 }}>{kicker}</div>}
    <div style={{ fontSize: 52, maxWidth: 1600 }}>{text}</div>
  </div>;
}

function Title({ t }: { t: number }) {
  const opacity = ramp(t, .12, .68) * (1 - ramp(t, 5.7, 6.67));
  return <AbsoluteFill style={{ opacity, color: WHITE, justifyContent: 'flex-end',
    padding: '0 104px 152px', backgroundImage: 'linear-gradient(180deg, transparent 43%, rgba(13,19,25,.90))' }}>
    <div style={{ fontFamily: 'Segoe UI', color: GOLD, fontSize: 25, letterSpacing: 5, marginBottom: 15, fontWeight: 700 }}>JOE MACKEN</div>
    <div style={{ fontFamily: 'Georgia', fontSize: 87, lineHeight: 1.02, maxWidth: 1540 }}>The Man Who Built<br />a Second New York</div>
  </AbsoluteFill>;
}

function Phone({ t }: { t: number }) {
  const rise = ramp(t, .6, 1.32);
  const inset = 35 * (1 - rise);
  const mask = 0.78 * rise;
  return <AbsoluteFill style={{ alignItems: 'center', justifyContent: 'center', opacity: ramp(t, .28, .85),
    backgroundColor: `rgba(12,19,23,${mask})` }}>
    <div style={{ ...px(720, 80 + inset, 480, 875), borderRadius: 51, background: '#151c24',
      border: '3px solid #897d66', overflow: 'hidden' }}>
      <div style={{ ...px(18, 28, 438, 774), overflow: 'hidden', borderRadius: 30, background: '#263847' }}>
        <Asset art="basement" left={lerp(-574, -436, ramp(t, 2, 8))} top={-65} width={1545} height={870} />
        <div style={{ ...px(31, 37, 23, 23), background: '#ffb38f', borderRadius: 15,
          opacity: 0.66 + 0.30 * Math.cos(t * 4.2) }} />
      </div>
      <div style={{ ...px(214, 818, 48, 48), border: '3px solid #e7be87', borderRadius: 27 }} />
    </div>
  </AbsoluteFill>;
}

function Views({ t }: { t: number }) {
  const opacity = ramp(t, .34, 1.08) * (1 - ramp(t, 8.75, 9.88));
  return <AbsoluteFill style={{ opacity, backgroundColor: 'rgba(15,24,29,.79)', color: WHITE,
    alignItems: 'center', justifyContent: 'center' }}>
    <div style={{ color: GOLD, fontFamily: 'Segoe UI', fontWeight: 700, fontSize: 32, letterSpacing: 5 }}>ONE WEEK</div>
    <div style={{ fontFamily: 'Georgia', fontSize: 162, lineHeight: 1.2 }}>10 million</div>
    <div style={{ fontFamily: 'Georgia', fontSize: 62 }}>TikTok views</div>
  </AbsoluteFill>;
}

function Credits({ t }: { t: number }) {
  const opacity = ramp(t, .06, .86);
  return <AbsoluteFill style={{ background: '#141e26', opacity, justifyContent: 'center', padding: '0 130px', color: WHITE }}>
    <div style={{ fontFamily: 'Georgia', fontSize: 69, marginBottom: 32 }}>Joe Macken’s Model of New York City</div>
    <div style={{ fontFamily: 'Segoe UI', fontSize: 37, marginBottom: 17 }}>Exhibited at the Museum of the City of New York in 2026</div>
    <div style={{ fontFamily: 'Segoe UI', fontSize: 27, color: GOLD, marginTop: 20 }}>Illustrated reconstruction · Museum of the City of New York · WBUR · Associated Press</div>
  </AbsoluteFill>;
}

function StoryFrame() {
  const t = useCurrentFrame() / fps;
  const index = shots.findLastIndex(shot => shot.at <= t);
  const shot = shots[Math.max(index, 0)];
  const local = t - shot.at;
  const span = (shots[index + 1]?.at ?? seconds) - shot.at;
  if (shot.layout === 'opening') return <Opening t={t} />;

  const p = smooth(local / span);
  const from = shot.from ?? [.5, .5, 1];
  const to = shot.to ?? from;
  const zoom = lerp(from[2], to[2], p);
  const cx = Math.min(1 - .5 / zoom, Math.max(.5 / zoom, lerp(from[0], to[0], p)));
  const cy = Math.min(1 - .5 / zoom, Math.max(.5 / zoom, lerp(from[1], to[1], p)));
  return <AbsoluteFill style={{ backgroundColor: '#131b20', overflow: 'hidden' }}>
    <Asset art={shot.art} left={W * (.5 - cx * zoom)} top={H * (.5 - cy * zoom)} width={W * zoom} height={H * zoom} />
    {shot.text && <Caption kicker={shot.kicker} text={shot.text} t={local} span={span} />}
    {shot.layout === 'title' && <Title t={local} />}
    {shot.layout === 'bench' && <Asset art="section"
      left={W * (.5 - cx * zoom + lerp(.022, .151, ramp(local, .58, 2.55)) * zoom)}
      top={H * (.5 - cy * zoom + lerp(.205, .25, ramp(local, .58, 2.55)) * zoom)}
      width={W * .393 * zoom} height={H * .635 * zoom} opacity={ramp(local, .48, .81)} />}
    {shot.layout === 'phone' && <Phone t={local} />}
    {shot.layout === 'views' && <Views t={local} />}
    {shot.layout === 'binocular' && <AbsoluteFill style={{
      opacity: .85 * (1 - ramp(local, 7.2, 9.4)),
      backgroundImage: 'radial-gradient(ellipse at 50% 54%, transparent 23%, rgba(10,17,21,.02) 34%, rgba(10,17,21,.96) 69%)',
    }} />}
    {shot.layout === 'credits' && <Credits t={local} />}
    {t > 258.8 && <AbsoluteFill style={{ background: '#141e26', opacity: ramp(t, 258.8, 259.96) }} />}
  </AbsoluteFill>;
}

function Film() {
  return <AbsoluteFill>
    <StoryFrame />
    <Audio src={staticFile('mix.wav')} name="Original score and Foley" />
  </AbsoluteFill>;
}

registerRoot(() => <>
  <Composition id="second-new-york" component={Film} width={W} height={H} fps={fps} durationInFrames={seconds * fps} />
  <Composition id="opening-proof" component={Film} width={W} height={H} fps={fps} durationInFrames={840} />
</>);
