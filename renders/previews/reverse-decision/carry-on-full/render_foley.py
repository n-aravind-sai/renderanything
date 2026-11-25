"""Frame-timed stereo Foley for the 270 second suitcase pilot."""
from functools import lru_cache
import json
from pathlib import Path
import re
import subprocess
import wave

import numpy as np

WORK = Path(__file__).resolve().parent
KIT = WORK.parents[3] / "sfx-kit"
RATE, FPS, SECONDS = 48000, 24, 270
SAMPLES_PER_FRAME = RATE // FPS

# Reserved, exact comic cue frames should be shared with the picture cut.
# Each row gives seconds, source asset, gain, pan, visible event.
CUES = (
    (.16, "foley-fabric-slide", .60, -.1, "knee presses fabric"),
    (1.1, "impact-medium-soft", .43, -.1, "knee settles"),
    (3, "click-clip-firm", .77, .15, "fingers take the zipper"),
    (6.1, "click-tap-medium", .43, .33, "phone lights"),
    (8.2, "foley-fabric-touch", .56, -.17, "hand tucks sock"),
    (12, "click-clip-firm", .78, .16, "cat bats yellow tag"),
    (12.36, "foley-plastic-touch", .43, .22, "tag swings back"),
    (17, "props-zip", .70, .14, "zipper draws under tension"),
    (20, "props-zip", .60, .23, "zipper rounds corner"),
    (22, "click-latch-firm", .61, .27, "zipper reaches stop"),
    (24.4, "impact-light-firm", .82, .03, "case hits wheels"),
    (29.7, "foley-plastic-touch", .48, .34, "wheel crosses seam"),
    (34.5, "notification-attention-soft", .36, .39, "queue moves"),
    (39.4, "click-clip-firm", .54, .32, "preceding case enters gauge"),
    (42, "impact-light-soft", .51, .26, "preceding case clears gauge"),
    (46.3, "click-tap-firm", .65, .38, "agent taps rim"),
    (49.7, "foley-plastic-touch", .50, .19, "wheel bumps metal"),
    (53.5, "mechanical-lock-light", .48, .13, "handle swivels"),
    (60.7, "click-tap-medium", .41, .29, "upper edge tests clearance"),
    (64, "foley-fabric-slide", .63, .10, "case turns upright"),
    (67.1, "click-clip-firm", .63, .21, "tag falls around handle"),
    (70.7, "foley-fabric-touch", .50, .16, "palm resets on handle"),
    (74.6, "transform-grow", .43, .21, "he lifts case into position"),
    (78.5, "foley-plastic-slide", .51, .25, "wheels enter gauge"),
    (79.4, "cinematic-metal-big", .72, .20, "KLANG, seam hits padded jaws"),
    (80, "foley-wood-slide", .86, .20, "SKRREE, fabric drags under tension"),
    (80.8, "impact-light-firm", .67, -.11, "shoe hits gauge footplate"),
    (81.2, "props-zip", .94, .16, "KRRIP, zipper tears"),
    (81.7, "foley-fabric-slide", .88, .19, "FWISH, clothing releases"),
    (82, "impact-deep-firm", .80, 0, "time stops"),
    (85, "reverse-whoosh-medium-strong", .43, -.04, "rewind display starts"),
    (92.9, "reverse-whoosh-long-soft", .41, -.13, "reverse pickup across queue"),
    (97.9, "reverse-whoosh-medium-soft", .44, .16, "reverse threshold match"),
    (105, "reverse-whoosh-short-soft", .54, .04, "return to saved opening pose"),
    (106.1, "click-clip-firm", .43, -.10, "memory of gauge jaws"),
    (108.1, "props-zip", .46, .13, "memory of torn zipper"),
    (111.4, "foley-fabric-touch", .69, -.18, "he takes weight off lid"),
    (115, "impact-medium-soft", .56, -.27, "discarded shoes land"),
    (116.4, "foley-fabric-slide", .56, -.18, "sweater set aside"),
    (119.2, "foley-fabric-touch", .53, .18, "folded clothes go flat"),
    (122, "props-zip", .53, .13, "slim bag zips easily"),
    (126.1, "click-clip-firm", .70, .15, "paw tag taps handle"),
    (130, "impact-light-soft", .44, .20, "bag reaches its wheels"),
    (134, "foley-plastic-touch", .45, .10, "second threshold crossing"),
    (137, "click-tap-firm", .52, .34, "agent taps rim again"),
    (140.1, "foley-plastic-slide", .38, .24, "slim bag clears jaws"),
    (142, "impact-light-firm", .92, .16, "TUK, bag reaches footplate"),
    (144.3, "click-clip-firm", .46, .14, "handle tilts on lift"),
    (148.1, "foley-plastic-touch", .44, .10, "case rolls on tile"),
    (152.5, "impact-light-soft", .52, -.24, "case parks by seats"),
    (156.4, "click-clip-firm", .66, .07, "tag taps case at seat"),
    (161, "notification-attention-soft", .65, .37, "boarding chime"),
    (168, "mechanical-lock-light", .76, .16, "wrong passenger grips tagged case"),
    (170.4, "foley-plastic-slide", .52, .30, "tagged case starts moving"),
    (174.6, "click-tap-medium", .51, -.09, "phone wakes"),
    (176.1, "click-latch-firm", .55, -.12, "he takes remaining handle"),
    (181.3, "notification-success-soft", .61, .36, "passenger ahead scans"),
    (184, "foley-plastic-touch", .49, -.10, "he touches bare handle"),
    (187.7, "foley-fabric-touch", .47, -.13, "fingers search behind handle"),
    (192, "click-clip-firm", .84, .34, "familiar tag clacks ahead"),
    (195, "foley-plastic-touch", .42, .31, "tag swings into view"),
    (204.5, "impact-light-soft", .53, .21, "wrong passenger stops"),
    (208.8, "foley-plastic-slide", .55, -.15, "plain case rolls alongside"),
    (211, "click-clip-firm", .65, .22, "he lifts tag by fingernail"),
    (219.3, "click-latch-firm", .61, .27, "other passenger releases handle"),
    (223.3, "mechanical-lock-light", .71, .23, "plain handle changes hands"),
    (226, "click-clip-firm", .76, -.12, "tagged handle changes hands"),
    (232, "impact-light-soft", .53, .32, "other traveler rolls off"),
    (239, "notification-success-chime", .92, .06, "boarding scan turns green"),
    (242.9, "click-clip-firm", .60, .14, "traveler checks yellow tag"),
    (246, "impact-light-firm", .62, .17, "front wheels cross threshold"),
    (246.35, "impact-light-soft", .57, .24, "rear wheels cross threshold"),
    (252.5, "foley-fabric-touch", .51, -.17, "cat steps into sweater"),
    (254, "foley-fabric-touch", .49, .13, "cat circles"),
    (259.5, "foley-fabric-slide", .56, .14, "cat pulls sweater under chin"),
    (263.1, "foley-fabric-touch", .42, .08, "paw drapes over shoe"),
)
ROLLS = ((25,29.7), (30,34), (130,136), (145,152.4), (169.4,173), (176.9,180.8),
         (194.4,201.7), (208.7,210.7), (231.4,235.1), (242.7,248.6))


def frame(time):
    return round(time * FPS)


def paste(mix, sound, start, amp=1., pan=0.):
    begin, end = max(start, 0), min(start + len(sound), len(mix))
    if end <= begin:
        return
    gains = np.array([np.cos((pan+1)*np.pi/4), np.sin((pan+1)*np.pi/4)])*amp
    mix[begin:end] += sound[begin-start:end-start, None]*gains


CATALOG = {item["id"]: item for item in json.loads((KIT/"sounds.json").read_text(encoding="utf-8"))["sounds"]}


@lru_cache(maxsize=None)
def asset(name):
    path = next((KIT/"sounds").glob(f"*/{name}.wav"))
    data = subprocess.check_output([
        "ffmpeg","-v","error","-i",str(path),"-ac","1","-ar",str(RATE),"-f","f32le","-"
    ])
    return np.frombuffer(data,dtype="<f4"), round(CATALOG[name]["sync"]["at"]*RATE)


def play(mix, at, name, gain, pan):
    samples, sync = asset(name)
    if name == "cinematic-metal-big":
        samples = samples[:round(.53*RATE)].copy()
        samples[-3600:] *= np.linspace(1,0,3600)
    paste(mix,samples,frame(at)*SAMPLES_PER_FRAME-sync,gain,pan)


def wheels(mix):
    rng = np.random.default_rng(28)
    t = np.arange(round(.10*RATE))/RATE
    for start, end in ROLLS:
        for time in np.arange(start,end,.22):
            fraction = (time-start)/(end-start)
            texture = (.48*rng.uniform(-1,1,len(t)) + .2*np.sin(2*np.pi*t*540))
            texture *= np.minimum(1,t*400)*np.exp(-39*t)
            gain = .21 * min(1., fraction*5+.21, (1-fraction)*7)
            paste(mix,texture,frame(time)*SAMPLES_PER_FRAME,gain,-.3+fraction*.67)
    for start,end in ((30,34),(148,151),(199,203),(244,248)):
        for i,time in enumerate(np.arange(start,end,.53)):
            play(mix,time,"impact-light-soft",.22 if i%2 else .30,-.2+.06*i)


@lru_cache(maxsize=80)
def pluck(note, high):
    rate = 440 * 2 ** ((note-69)/12)
    span = .73 if high else 1.38
    t = np.arange(round(span*RATE))/RATE
    data = np.zeros(len(t))
    for scale,gain,decay in ((1,.80,4.2),(2,.41,7),(3,.18,13),(5,.10,22)):
        data += np.sin(2*np.pi*t*rate*scale)*np.exp(-decay*t)*gain
    return data*np.minimum(t*120,1)*np.minimum((span-t)*30,1)


def accompaniment(mix):
    parts = (
        (0,28,.50,.122,(48,48,50,43),(60,64,67,69)),
        (28,53,.45,.110,(48,45,50,43),(62,64,67,65)),
        (53,78,.51,.090,(45,45,47,43),(60,62,65,67)),
        (110,131,.50,.126,(48,48,53,43),(60,64,67,72)),
        (131,153,.52,.115,(48,45,50,43),(60,64,65,69)),
        (153,166,.51,.099,(48,48,50,43),(64,67,69,67)),
        (168,192,.46,.098,(45,43,45,47),(60,62,65,67)),
        (193,217,.44,.109,(45,48,50,43),(62,64,67,69)),
        (217,241,.49,.127,(48,53,50,43),(60,64,67,72)),
        (242,250,.54,.099,(48,45,43,48),(64,67,69,72)),
        (251,269,.67,.101,(48,53,43,48),(60,64,67,72)),
    )
    for start,end,beat,gain,roots,melody in parts:
        for i,time in enumerate(np.arange(start,end-.8,beat)):
            amp = gain*min(1.,(time-start)*1.4+.2,(end-time)*1.1)
            bar,step = divmod(i,8)
            root = roots[bar%4]
            if step in (0,4):
                paste(mix,pluck(root+(7 if step else 0),False),round(time*RATE),amp*.76,-.14)
            if step in (2,3,6,7):
                note = melody[(bar+step//2)%4]
                paste(mix,pluck(note,True),round((time+.03)*RATE),amp*(.62 if step%2==0 else .29),.18 if bar%2==0 else -.21)


def air(mix):
    rng = np.random.default_rng(426)
    for start,end,level,freq in ((0,29.9,.030,134),(29.8,81.99,.041,107),
                                 (106,132.2,.027,134),(132.05,250.1,.039,107),(249.9,270,.027,134)):
        for time in np.arange(start,end,1):
            span = min(1.,end-time)
            n = round(span*RATE)
            if not n:
                continue
            t = np.arange(n)/RATE+time
            knots = rng.uniform(-1,1,round(span*220)+2)
            texture = np.interp(np.arange(n),np.linspace(0,n,len(knots)),knots)
            taper = np.minimum(1,(t-time)*30)*np.minimum(1,(time+span-t)*30)
            data = .38*texture*taper + .43*np.sin(2*np.pi*t*freq)
            data *= np.minimum(1,(t-start)*4)*np.minimum(1,(end-t)*5)
            paste(mix,data,round(time*RATE),level,.16 if freq==107 else -.19)
    t = np.arange(8*RATE)/RATE
    purr = (np.sin(2*np.pi*t*93) + .51*np.sin(2*np.pi*t*147))*(.39+.61*np.sin(2*np.pi*t*11.8)**2)
    purr *= np.minimum(1,t/.85)*np.minimum(1,(8-t)/1.2)
    paste(mix,purr,round(261.8*RATE),.053,.11)


def reverse_trial(mix):
    times = np.arange(20*RATE)/RATE + 85
    # These control points follow the authored jumps in rewind speed.
    seek = np.interp(times,(85,91,96,100,105),(82,78.5,44,23,3))*RATE
    index = seek.astype(np.int64)
    w = (seek-index)[:,None]
    reversed_audio = mix[index]*(1-w) + mix[index+1]*w
    envelope = np.minimum(1,(times-85)*9)*np.minimum(1,(105-times)*13)
    mix[85*RATE:105*RATE] += .72*reversed_audio*envelope[:,None]
    # Quiet machine texture bridges stretches with no reversed contact sounds.
    clock = times-85
    speed = np.interp(times,(85,90.9,91.1,96,100,104.6,105),(2,2,6,6,4,2,0))
    phase = np.cumsum(45+9*speed)*2*np.pi/RATE
    flutter = .65+.35*np.sin(2*np.pi*clock*13)
    chatter = (np.sin(phase)+.32*np.sin(phase*2.1)) * flutter * envelope
    paste(mix,chatter,85*RATE,.017,.08)


def write_cue_sheet():
    lines = ["# He Tried to Make It Fit · Foley cues", "",
             "24 fps, zero-based frames, 48 kHz stereo. Each asset's sync offset lands on the contact frame.",
             "Rewind uses actual earlier contact audio with picture speed changes.", "",
             "Foley is from the local CC0 SFX Kit by Wyzowl. Wheel ticks, room texture, cat purr,",
             "and the plucked accompaniment are synthesized by render_foley.py.", "",
             "| Frame | Time (s) | Visible event | Asset | Priority |",
             "| ---: | ---: | --- | --- | --- |"]
    for at,name,gain,_,event in CUES:
        priority = "Lead" if gain>=.76 else "Support"
        lines.append(f"| {frame(at)} | {frame(at)/FPS:.3f} | {event} | {name} | {priority} |")
    (WORK/"foley-cues.md").write_text("\n".join(lines)+"\n",encoding="utf-8")


def write_mix(mix):
    raw = WORK/"foley-unmastered.wav"
    final = WORK/"foley-mix.wav"
    with wave.open(str(raw),"wb") as dest:
        dest.setparams((2,2,RATE,0,"NONE","not compressed"))
        dest.writeframes(np.clip(mix*32767,-32768,32767).astype("<i2").tobytes())
    measure = subprocess.run([
        "ffmpeg","-hide_banner","-nostats","-i",str(raw),"-af",
        "loudnorm=I=-14:TP=-2:LRA=13:print_format=json","-f","null","-"
    ],capture_output=True,text=True,check=True)
    stats = json.loads(re.findall(r'\{\s*"input_i".*?\}',measure.stderr,re.S)[-1])
    # Compress the sparse transient peaks before the listening-level pass.
    # Keep release fast enough that the scrape and tear remain separate events.
    master = ("acompressor=threshold=0.05:ratio=3:attack=3:release=110:makeup=2,"
              "loudnorm=I=-14.5:TP=-2:LRA=12:linear=false")
    subprocess.run([
        "ffmpeg","-v","error","-y","-i",str(raw),"-af",master,
        "-ar",str(RATE),"-c:a","pcm_s24le",str(final)
    ],check=True)
    raw.unlink()
    print(f'Mix {stats["input_i"]} LUFS and {stats["input_tp"]} dBTP premaster.')


def main():
    mix = np.zeros((SECONDS*RATE,2),np.float32)
    for cue in CUES:
        play(mix,*cue[:4])
    wheels(mix)
    reverse_trial(mix)
    accompaniment(mix)
    air(mix)
    mix[-RATE:] *= np.linspace(1.,0.,RATE)[:,None]
    write_mix(mix)
    write_cue_sheet()


if __name__ == "__main__":
    main()
