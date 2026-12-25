import { AbsoluteFill, Audio, Composition, Sequence, Video, getInputProps, registerRoot, staticFile } from 'raea';

const FPS = 60;
const FRAMES = 10088;
const WIDTH = 1080;
const HEIGHT = 1920;

function PuppyBox({ start = 0, plate = 'reconstructed.mp4', plateStart = start }:
  { start?: number; plate?: string; plateStart?: number }) {

  return (
    <AbsoluteFill>
      <Video name="Traced cel picture and original detail" src={staticFile(plate)}
        muted trimBefore={plateStart} style={{ width: WIDTH, height: HEIGHT }} />
      <Audio name="Reference narration and effects" src={staticFile('reference-audio.wav')}
        trimBefore={start} />
    </AbsoluteFill>
  );
}

const proofRanges = [
  { start: 0, frames: 72 },
  { start: 4470, frames: 84 },
  { start: 10030, frames: 58 },
  { start: 0, frames: 36 },
];
const proofDuration = proofRanges.reduce((sum, range) => sum + range.frames, 0);

function Proof() {
  const { plate, compact = false } = getInputProps() as { plate?: string; compact?: boolean };
  let offset = 0;
  return <AbsoluteFill>{proofRanges.map(({ start, frames }, index) => {
    const from = offset;
    offset += frames;
    return <Sequence key={index} from={from} durationInFrames={frames}>
      <PuppyBox start={start} plate={plate} plateStart={compact ? from : start} />
    </Sequence>;
  })}</AbsoluteFill>;
}

registerRoot(() => (
  <>
    <Composition id="puppy-box" component={PuppyBox} width={WIDTH} height={HEIGHT}
      fps={FPS} durationInFrames={FRAMES} />
    <Composition id="proof" component={Proof} width={WIDTH} height={HEIGHT}
      fps={FPS} durationInFrames={proofDuration} />
  </>
));
