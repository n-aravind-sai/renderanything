import { AbsoluteFill, Composition, Img, registerRoot, staticFile, useCurrentFrame } from 'raea';

const WIDTH = 1920;
const HEIGHT = 1080;
const FPS = 60;
const PLATE_WIDTH = 1672;
const PLATE_HEIGHT = 941;

const reviewPoses = [
  { frame: 0, left: 470, top: 325, width: 736, action: 'city' },
  { frame: 144, left: 285, top: 255, width: 940, action: 'lower' },
  { frame: 312, left: 0, top: 0, width: PLATE_WIDTH, action: 'placed' },
] as const;

function OpeningStills() {
  const frame = useCurrentFrame();
  const pose = [...reviewPoses].reverse().find(pose => pose.frame <= frame) ?? reviewPoses[0];
  const zoom = WIDTH / pose.width;
  const position = (left: number, top: number, width: number, height: number) => ({
    position: 'absolute' as const,
    left: (left - pose.left) * zoom,
    top: (top - pose.top) * zoom,
    width: width * zoom,
    height: height * zoom,
  });
  const handScale = 0.255;
  const houseScale = 0.077;

  return (
    <AbsoluteFill style={{ overflow: 'hidden', background: '#1c2227' }}>
      <Img src={staticFile('basement.png')} style={position(0, 0, PLATE_WIDTH, PLATE_HEIGHT)} />
      {pose.action === 'lower' && (
        <Img src={staticFile('hand.png')}
          style={position(809, 432, PLATE_WIDTH * handScale, PLATE_HEIGHT * handScale)} />
      )}
      {pose.action === 'placed' && (
        <Img src={staticFile('rowhouse.png')}
          style={position(850, 600.5, 1024 * houseScale, 1536 * houseScale)} />
      )}
    </AbsoluteFill>
  );
}

registerRoot(() => (
  <Composition id="opening-stills" component={OpeningStills} width={WIDTH} height={HEIGHT}
    fps={FPS} durationInFrames={313} />
));
