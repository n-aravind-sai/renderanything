"""Frame-timed Foley for the approved Reverse Decision batch."""

import subprocess

import numpy as np

from one_bad_decision import mix_foley
from sound import RATE


CONTACTS = {
    'skipped-lid': (
        (1.61, 'click-tap-medium', .85, .38), (6.65, 'props-splash', 1.13, .18),
        (7.50, 'pop-small-bubble', .36, -.31), (8.23, 'impact-light-soft', .44, .3),
        (11.0, 'foley-fabric-slide', .66, -.17),
    ),
    'rolling-chair-shortcut': (
        (1.57, 'foley-plastic-touch', .67, .25), (2.57, 'impact-light-soft', .57, .19),
        (4.99,'foley-wood-touch', .54, .27), (6.48, 'foley-wood-slide', 1.0, .38),
        (7.29, 'pop-medium-out', .91, .12), (7.47, 'impact-medium-soft', .81, -.18),
        (8.5,'foley-paper-slide', .67, -.02), (9.22,'impact-light-soft', .53, -.1),
        (9.8,'foley-fabric-touch',.42,-.12),
    ),
    'one-red-sock': (
        (2.8,'foley-fabric-touch', .64, .2), (3.45,'props-book-close', .77, .35),
        (3.51,'click-tap-medium', .59,.31), (8.80, 'click-tap-firm', .73,.35),
        (10.05,'foley-fabric-slide', .83,.14), (11.03,'foley-fabric-touch', .42,.10),
    ),
}

CORRECTED = {
    'skipped-lid': ((.82,'foley-plastic-touch',.52,-.15),(2.31,'click-tap-firm',.86,.39),
                    (3.76,'click-tap-medium',.72,.34),(7.02,'foley-wood-touch',.50,.17),
                    (7.66,'props-splash',.64,.31),(9.63,'foley-wood-touch',.52,.36)),
    'rolling-chair-shortcut': ((1.53,'foley-wood-slide',.66,-.23),(2.96,'impact-light-firm',.68,.18),
                               (4.24,'foley-wood-touch',.52,.20),(5.85,'foley-card-touch',.71,.30),
                               (8.55,'impact-light-soft',.66,.02)),
    'one-red-sock': ((2.62,'foley-fabric-touch',.67,-.26),(3.93,'props-book-close',.79,.29),
                     (4.0,'click-tap-medium',.67,.29),(7.54,'click-tap-firm',.72,.32),
                     (8.60,'foley-fabric-slide',.8,.22)),
}

MOTORS = {
    'skipped-lid': (((1.61,9.08,104),), ((3.76,6.17,112), (7.66,8.98,0))),
    'rolling-chair-shortcut': (((6.45,7.52,36),), ()),
    'one-red-sock': (((3.45,8.8,52),), ((3.93,7.51,55),)),
}


def render_foley(episode, work, duration, *, stop, rewind, fork, corrected, decision):
    lead = corrected - decision
    clock = (
        (stop,'impact-deep-firm',.77,0),
        (rewind+1.23,'reverse-whoosh-long-strong',.58,.06),
        (rewind+2.37,'reverse-whoosh-medium-soft',.57,-.22),
        (fork-.02,'reverse-whoosh-short-soft',.53,.18),
        (fork+.26,'click-tap-soft',.57,0),
        (fork+.64,'foley-paper-touch',.44,-.11),
        (corrected+.09,'foley-fabric-touch',.42,.03),
    )
    cues = CONTACTS[episode] + clock + tuple((lead+t,name,gain,pan) for t,name,gain,pan in CORRECTED[episode])
    source = work / 'foley.wav'
    mix_foley(source, {str(i): row[0] for i,row in enumerate(cues)},
              [(str(i),row[1],row[2],row[3]) for i,row in enumerate(cues)], duration)
    stereo = np.frombuffer(subprocess.check_output([
        'ffmpeg','-v','error','-i',str(source),'-f','f32le','-']), np.float32).reshape(-1,2).copy()
    rng = np.random.default_rng(35)
    for part, motors in enumerate(MOTORS[episode]):
        offset = part * lead
        for start,end,frequency in motors:
            first = round((offset+start)*RATE)
            last = min(len(stereo),round((offset+end)*RATE))
            if last <= first:
                continue
            t = np.arange(last-first)/RATE
            env = np.clip(t/.20,0,1)*np.clip(((last-first)/RATE-t)/.24,0,1)
            noise = rng.standard_normal(len(t))
            air = np.convolve(noise,np.ones(13)/13,mode='same')*.012
            if frequency:
                phase = np.cumsum(frequency*(.83+.17*np.minimum(1,t/.5)))/RATE
                air = air*.42 + .007*np.sin(2*np.pi*phase) + .005*np.sin(4*np.pi*phase)
            stereo[first:last] += (air*env)[:,None] * np.array([.74,1.0])
    path = work / 'shaped.wav'
    subprocess.run(['ffmpeg','-v','error','-y','-f','f32le','-ar',str(RATE),'-ac','2','-i','-',
                    '-c:a','pcm_f32le',str(path)], input=stereo.astype(np.float32).tobytes(), check=True)
    return path
