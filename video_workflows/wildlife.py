"""Timeline validation, captions and original sound for the woodland proof."""

import math

import numpy as np
from PIL import Image, ImageDraw

from layout import SafeArea
from sound import RATE, add
from storyboard import SIZE, caption

VIEWS = ("arrival", "converge", "heat")
MANTIS_VIEWS = ("prey", "stalk", "shadow", "triangle", "escape")
GOLD = "#f1cc86"
IVORY = "#fff2d2"


def validate(config):
    beats = config["beats"]
    if config.get("subject") == "mantis":
        if tuple(beat["view"] for beat in beats) != MANTIS_VIEWS:
            raise ValueError("Mantis beats must use prey, stalk, shadow, triangle and escape in that order")
    else:
        if [beat["view"] for beat in beats] != list(VIEWS):
            raise ValueError("Wildlife beats must use arrival, converge and heat in that order")
        if not isinstance(config.get("workers"), int) or not 24 <= config["workers"] <= 120:
            raise ValueError("Use 24 to 120 instanced workers")
    if any(beat["seconds"] <= 0 or abs(beat["seconds"]*config["fps"] - round(beat["seconds"]*config["fps"])) > 1e-6
           for beat in beats):
        raise ValueError("Each wildlife beat must have a positive duration corresponding to whole frames")
    if not all(isinstance(value, str) and value.strip() for value in
               (config["title"], config["series"], *(beat["line"] for beat in beats), *(beat["tag"] for beat in beats))):
        raise ValueError("Wildlife title, series, beat captions and tags must have text")


class Composite:
    def __init__(self, config, platform="all"):
        self.config = config
        self.area = SafeArea.for_frame(SIZE, platform)
        self.shade = Image.new("RGBA", SIZE)
        draw = ImageDraw.Draw(self.shade)
        header = self.area.top + 154
        for y in range(header):
            alpha = round(178 * (1 - y/header)**1.26)
            draw.line((0,y,540,y), fill=(20,13,9,alpha))
        footer = self.area.bottom - 148
        for y in range(footer, 960):
            p = min(1, (y - footer) / 170)
            draw.line((0,y,540,y),fill=(18,12,8,round(233*p**.83)))

    def frame(self, plate, beat, spoken=None):
        plate = plate.resize(SIZE, Image.Resampling.LANCZOS).convert("RGBA")
        plate.alpha_composite(self.shade)
        draw = ImageDraw.Draw(plate)
        area = self.area
        area.text(draw, (area.left + 6, area.top + 8), self.config["series"], 15, GOLD, face="consolab.ttf")
        area.text(draw, (area.left + 6, area.top + 36), self.config["title"], 43, IVORY, limit=area.width - 12)
        area.text(draw, (area.center, area.bottom - 93), beat["tag"], 15, GOLD, "mt", "consolab.ttf")
        caption(draw, area, beat["line"], spoken, IVORY)
        return plate.convert("RGB")


def score_mantis(config, timeline, stereo):
    rng = np.random.default_rng(config.get("seed", 105))
    t = np.arange(len(stereo)) / RATE
    tau = math.tau
    fade_in = np.minimum(1.0, t * 2.5)

    def cue(index, progress):
        beat = timeline.beats[index]
        return (beat.start + progress*beat.frames) / timeline.fps

    # 1. Forest canopy ambient bed (gentle breeze through oak leaves & crickets)
    wind_raw = rng.uniform(-1, 1, len(t))
    wind = np.convolve(wind_raw, np.ones(50) / 50, mode="same") * 0.048 * (0.75 + 0.25 * np.sin(0.35 * t))
    crickets = (0.010 * np.sin(tau * 4250 * t) + 0.007 * np.sin(tau * 4920 * t)) * (0.5 + 0.5 * np.sin(tau * 11.5 * t)**2)
    drone = (0.024 * np.sin(tau * 55 * t) + 0.016 * np.sin(tau * 82.41 * t) + 0.011 * np.sin(tau * 110 * t)) * (0.7 + 0.3 * np.sin(0.25 * t))

    stereo[:, 0] += fade_in * (wind + crickets * 0.7 + drone)
    stereo[:, 1] += fade_in * (wind + crickets * 0.9 + drone)

    # Beat 1 (0-6s): Micro-environment of the sap-feeding bug (tiny sap pops)
    for progress in (.20,.40,.62,.82):
        pop_time = np.arange(round(0.08 * RATE)) / RATE
        pop = np.sin(tau * 1920 * pop_time) * np.exp(-65 * pop_time)
        add(stereo, cue(0,progress), 0.05 * pop, 0.25)

    # Distant woodland bird chirps in the canopy
    chirp_t = np.arange(round(0.22 * RATE)) / RATE
    for start in (cue(0,.30),cue(0,.86),cue(1,.94)):
        bird = np.sin(tau * (1650 * chirp_t - 2100 * chirp_t**2)) * np.exp(-22 * chirp_t)
        add(stereo, start, 0.032 * bird, -0.4)

    # Beat 2 (6-14s): Cicada advances (bark footsteps & tymbal click pulses)
    for progress in np.arange(.05,.95,.08):
        s_time = np.arange(round(0.09 * RATE)) / RATE
        scrape = (np.sin(tau * 240 * s_time) * 0.55 + 0.45 * rng.uniform(-1, 1, len(s_time))) * np.exp(-40 * s_time)
        add(stereo, cue(1,progress), 0.13 * scrape, -0.22)

    for progress in (.19,.47,.72):
        b_time = np.arange(round(0.85 * RATE)) / RATE
        b_carrier = (np.sin(tau * 360 * b_time) + 0.65 * np.sin(tau * 720 * b_time) + 0.35 * np.sin(tau * 1080 * b_time))
        b_pulse = np.sin(tau * 20 * b_time)**2
        buzz_snd = b_carrier * b_pulse * np.exp(-2.6 * b_time) * 0.16
        add(stereo, cue(1,progress), buzz_snd, -0.15)

    # Beat 3 (14-22s): Mantis revealed in foliage (pitch sting, sub-boom, limb clicks)
    sting_time = np.arange(round(2.2 * RATE)) / RATE
    glide_freq = 240 + 420 * np.exp(-1.8 * sting_time)
    sting = np.sin(tau * np.cumsum(glide_freq) / RATE) * np.exp(-1.6 * sting_time) * (1 - np.exp(-25 * sting_time))
    add(stereo, cue(2,.006), 0.32 * sting, 0.32)

    sub_time = np.arange(round(1.8 * RATE)) / RATE
    sub = np.sin(tau * (44 - 14 * sub_time) * sub_time) * np.exp(-1.8 * sub_time)
    add(stereo, cue(2,.013), 0.48 * sub, 0.0)

    for progress in (.20,.42,.64,.86):
        m_time = np.arange(round(0.12 * RATE)) / RATE
        m_click = (np.sin(tau * 460 * m_time) * 0.68 + 0.32 * rng.uniform(-1, 1, len(m_time))) * np.exp(-32 * m_time)
        add(stereo, cue(2,progress), 0.19 * m_click, 0.28)

    # Beat 4 (22-30s): The Ambush Triangle (ticking clock, raptorial foreleg cocking, orchestral tension)
    for i,progress in enumerate(np.arange(.04,.98,.08)):
        t_time = np.arange(round(0.06 * RATE)) / RATE
        tick = np.sin(tau * 880 * t_time) * np.exp(-60 * t_time)
        add(stereo, cue(3,progress), 0.12 * tick, .12*(-1)**i)

    for progress in (.44,.96):
        c_time = np.arange(round(0.6 * RATE)) / RATE
        c_scrape = (np.sin(tau * (320 + 260 * c_time) * c_time) * 0.5 + 0.5 * rng.uniform(-1, 1, len(c_time))) * np.exp(-6.0 * c_time)
        add(stereo, cue(3,progress), 0.28 * c_scrape, 0.35)

    chord_time = np.arange(round(3.6 * RATE)) / RATE
    chord = sum(np.sin(tau * f * chord_time) for f in (110.0, 164.81, 220.0, 329.63, 440.0)) / 5
    chord *= (1 - np.exp(-14 * chord_time)) * np.exp(-0.85 * chord_time)
    add(stereo, cue(4,.066), 0.36 * chord)
    burst_time = np.arange(round(.64 * RATE)) / RATE
    envelope = np.minimum(1, burst_time*85) * np.exp(-6.2*burst_time)
    wing = (.62*np.sin(tau*(290*burst_time + 80*burst_time**2)) +
            .38*rng.uniform(-1, 1, len(burst_time)))
    add(stereo, cue(4,.066), .29 * wing * np.sin(tau*22*burst_time)**2 * envelope, .32)
    snap_time = np.arange(round(.18 * RATE)) / RATE
    snap = (.64*rng.uniform(-1, 1, len(snap_time)) + .36*np.sin(tau*220*snap_time))*np.exp(-38*snap_time)
    add(stereo, cue(4,.17), .34*snap, -.28)
    # Soften transient peaks so the quieter woodland sounds remain audible on small speakers.
    peak = max(.001, np.max(np.abs(stereo)))
    stereo[:] = np.tanh(2.6 * stereo / peak)


def score(config, timeline, stereo):
    if config.get("subject") == "mantis":
        score_mantis(config, timeline, stereo)
        return
    rng = np.random.default_rng(config["seed"])
    t = np.arange(len(stereo)) / RATE
    start_swarm = timeline.starts[1]/timeline.fps
    start_heat = timeline.starts[2]/timeline.fps
    approach = np.clip(t/(start_swarm*.68),0,1)
    swallowing = np.clip((t-start_swarm)/(start_heat-start_swarm),0,1)
    warmth = np.clip((t-start_heat)/max(.15,timeline.beats[-1].frames/timeline.fps*.66),0,1)
    fade_in = np.minimum(1,t*3.5)

    # Slow flutter and positioning cues evoke insect wings without borrowing the reference audio.
    hornet_freq = 114 + 42*approach + 8*np.sin(t*12.2)
    hornet_phase = math.tau*np.cumsum(hornet_freq)/RATE
    buzz = sum(np.sin(hornet_phase*h)/h**1.37 for h in range(1,8))
    hornet = buzz*(.104*(1-.80*approach)*(1-swallowing) + .021*np.exp(-25*(t-start_swarm*.76)**2))
    swarm = sum(np.sin(math.tau*t*f + .51*np.sin(t*(8+i)))/6
                for i,f in enumerate((170,184,223,251,267,286)))
    swarm *= (.023+.128*swallowing-.081*warmth)*(1+.18*np.sin(33*t))

    drone = (.020*np.sin(math.tau*t*98)+.018*np.sin(math.tau*t*146.83))*(.68+.32*np.sin(t*2.4))
    heat = warmth*(.025*np.sin(math.tau*t*196)+.016*np.sin(math.tau*t*293.66))
    wind = rng.uniform(-1,1,len(t))
    wind = np.convolve(wind,np.ones(38)/38,mode="same")*.041
    pan = .43-.57*approach
    stereo[:,0] += fade_in*(wind+drone+heat+swarm*.76+hornet*(.64-pan))
    stereo[:,1] += fade_in*(wind+drone+heat+swarm*.87+hornet*(.64+pan))
    chirp_t = np.arange(RATE//5)/RATE
    attack = np.minimum(1,chirp_t*120)
    for cue in (.18*start_swarm,.45*start_swarm,start_swarm+.62*(start_heat-start_swarm)):
        bird = np.sin(math.tau*(1520*chirp_t-1970*chirp_t**2))
        add(stereo,cue,.024*bird*attack*np.exp(-23*chirp_t),-.42)
    landing = np.sin(math.tau*(92*chirp_t-95*chirp_t**2))*np.exp(-29*chirp_t)
    add(stereo,.79*start_swarm,.058*landing*attack)
