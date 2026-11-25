"""Procedural stereo music and Foley."""

import math
import wave

import numpy as np

RATE = 48_000
TAU = math.tau


def add(stereo, cue, sound, pan=0):
    first = round(cue * RATE)
    if first >= len(stereo):
        return
    end = min(len(stereo), first + len(sound))
    stereo[first:end, 0] += sound[:end - first] * math.sqrt((1 - pan) / 2)
    stereo[first:end, 1] += sound[:end - first] * math.sqrt((1 + pan) / 2)


def studio(config, stereo):
    rng = np.random.default_rng(28)
    time = np.arange(round(0.46 * RATE)) / RATE
    noise = rng.uniform(-1, 1, len(time))
    
    if config.get("mode") == "pipeline":
        time_note = np.arange(round(2.45 * RATE)) / RATE
        pattern = (110.0, 164.81, 196.00, 146.83, 220.0, 196.0, 164.81, 130.81)
        for index, cue in enumerate(np.arange(0, config["duration"] - .48, 0.75)):
            if 22.8 <= cue < config["end_at"]:
                continue
            note = pattern[index % len(pattern)]
            harmonic = np.sin(TAU * time_note * note) + 0.18 * np.sin(TAU * time_note * note * 2.006)
            add(stereo, cue, 0.138 * harmonic * (1 - np.exp(-34 * time_note)) * np.exp(-2.5 * time_note), 0.22 * (-1)**index)
            
        for p_cue in (5.0, 10.0, 15.5, 20.5):
            pipe_time = np.arange(round(0.4 * RATE)) / RATE
            clink = (np.sin(TAU * pipe_time * 620) * 0.7 + np.sin(TAU * pipe_time * 1480) * 0.3) * np.exp(-35 * pipe_time)
            add(stereo, p_cue, 0.35 * clink, 0.45)
            
        for b_cue in (6.0, 13.0, 20.0):
            splash_time = np.arange(round(0.8 * RATE)) / RATE
            splash_noise = rng.uniform(-1, 1, len(splash_time))
            splash = splash_noise * np.sin(np.pi * np.minimum(1, splash_time / 0.75)) * np.exp(-5.5 * splash_time)
            add(stereo, b_cue, 0.32 * splash, -0.42)
            
        for v_cue in (21.2, 21.7, 22.2):
            v_time = np.arange(round(0.18 * RATE)) / RATE
            sq = np.sin(TAU * (450 * v_time + 120 * v_time**2)) * np.exp(-25 * v_time)
            add(stereo, v_cue, 0.22 * sq, 0.42)
            
        jet_time = np.arange(round(3.0 * RATE)) / RATE
        jet_noise = rng.uniform(-1, 1, len(jet_time))
        jet_roar = (np.sin(TAU * 75 * jet_time) * 0.45 + jet_noise * 0.55) * np.minimum(1, jet_time * 25) * np.exp(-0.85 * jet_time)
        add(stereo, 22.8, 0.65 * jet_roar, 0.0)
        
        launch_time = np.arange(round(2.2 * RATE)) / RATE
        freq_glide = 280 + 450 * (launch_time ** 1.3)
        launch_sound = np.sin(TAU * freq_glide * launch_time) * np.minimum(1, launch_time * 30) * np.exp(-1.2 * launch_time)
        add(stereo, 22.85, 0.48 * launch_sound, -0.35)
        
        flood_time = np.arange(round(2.5 * RATE)) / RATE
        flood = rng.uniform(-1, 1, len(flood_time)) * np.minimum(1, flood_time * 12) * np.exp(-1.4 * flood_time)
        add(stereo, 25.5, 0.40 * flood, 0.45)
        
        for index, note in enumerate((130.81, 196.0, 261.63, 392.0)):
            add(stereo, config["end_at"] + index * 0.085,
                0.09 * np.sin(TAU * time_note * note) * (1 - np.exp(-22 * time_note)) * np.exp(-2.5 * time_note))
        return

    is_collapse = config.get("twist") == "collapse"
    collapse_time = config.get("collapse_time", 14.8)

    for index in range(config["columns"] * config["rows"]):
        cue = config["first_place"] + config["place_interval"] * (index + 0.79)
        frequency = 145 + 22 * (index // config["columns"])
        attack = np.minimum(1, time * 1800)
        tap = (np.sin(TAU * time * frequency) * 0.60 + np.sin(TAU * time * frequency * 3.4) * 0.23 + 0.12 * noise)
        add(stereo, cue, 0.39 * tap * attack * np.exp(-36 * time), 0.43)

    check_end = (collapse_time - 0.5) if is_collapse else (config["duration"] - 1.5)
    for cue in np.arange(config["check_period"] * 0.54, check_end, config["check_period"]):
        rasp = noise * np.sin(np.pi * np.minimum(1, time / 0.115))**2 * np.exp(-12 * time)
        add(stereo, cue, 0.10 * rasp, -0.44)

    time_note = np.arange(round(2.45 * RATE)) / RATE
    pattern = (110.0, 164.81, 196.00, 146.83, 220.0, 196.0, 164.81, 130.81)
    for index, cue in enumerate(np.arange(0, config["duration"] - .48, 0.75)):
        # If collapse twist, silence background music during the collapse and awkward reaction
        if is_collapse and collapse_time <= cue < config["end_at"]:
            continue
        note = pattern[index % len(pattern)]
        harmonic = np.sin(TAU * time_note * note) + 0.18 * np.sin(TAU * time_note * note * 2.006)
        add(stereo, cue, 0.138 * harmonic * (1 - np.exp(-34 * time_note)) * np.exp(-2.5 * time_note), 0.22 * (-1)**index)

    if is_collapse:
        # 1. Builder's tiny tap at collapse_time
        tiny_time = np.arange(round(0.2 * RATE)) / RATE
        tap_sound = np.sin(TAU * tiny_time * 520) * np.exp(-40 * tiny_time)
        add(stereo, collapse_time, 0.28 * tap_sound, 0.42)

        # 2. Rumble/creak starting right after tap
        rumble_time = np.arange(round(1.4 * RATE)) / RATE
        rumble_noise = rng.uniform(-1, 1, len(rumble_time))
        rumble = (np.sin(TAU * (58 * rumble_time - 12 * rumble_time**2)) * 0.7 + 0.3 * rumble_noise) * np.exp(-2.2 * rumble_time)
        add(stereo, collapse_time + 0.1, 0.42 * rumble, 0.35)

        # 3. Crash cascade of blocks tumbling and hitting the floor
        total_blocks = config["columns"] * config["rows"]
        for k in range(total_blocks):
            crash_cue = collapse_time + 0.25 + 0.065 * k + 0.02 * (k % 3)
            k_time = np.arange(round(0.38 * RATE)) / RATE
            k_freq = 150 + 28 * (k % 6)
            k_noise = rng.uniform(-1, 1, len(k_time))
            k_hit = (np.sin(TAU * k_time * k_freq) * 0.58 + 0.42 * k_noise) * np.exp(-22 * k_time)
            add(stereo, crash_cue, 0.38 * k_hit, 0.20 + 0.04 * (k % 5))

        # 4. Awkward pause, then one gentle, quiet tap from the checker
        tink_cue = collapse_time + 2.2
        tink_time = np.arange(round(0.3 * RATE)) / RATE
        tink = (np.sin(TAU * tink_time * 780) * 0.8 + 0.2 * rng.uniform(-1, 1, len(tink_time))) * np.exp(-32 * tink_time)
        add(stereo, tink_cue, 0.24 * tink, -0.44)

    for index, note in enumerate((130.81, 196.0, 261.63)):
        add(stereo, config["end_at"] + index * 0.085,
            0.084 * np.sin(TAU * time_note * note) * (1 - np.exp(-22 * time_note)) * np.exp(-2.5 * time_note))


def pixel_oilrig(config, timeline, stereo):
    rng = np.random.default_rng(config.get("seed", 88))
    absolute_time = np.arange(len(stereo)) / RATE
    # Deep oceanic swell & marine ambient bed
    ocean_swell = (0.045 * np.sin(TAU * 32.0 * absolute_time) + 0.030 * np.sin(TAU * 48.0 * absolute_time))
    ocean_swell *= (0.70 + 0.30 * np.sin(TAU * 0.18 * absolute_time))
    wind = 0.020 * rng.uniform(-1, 1, len(absolute_time)) * (0.8 + 0.2 * np.sin(TAU * 0.4 * absolute_time))
    stereo += (ocean_swell + wind)[:, None] * np.array([0.9, 0.85])

    for index, (begin, beat) in enumerate(zip(timeline.starts, timeline.beats)):
        first = round(begin * RATE)
        end = min(len(stereo), round((begin + beat["seconds"]) * RATE))
        time = np.arange(end - first) / RATE
        p = time / beat["seconds"]
        view = beat.get("view", "platform")
        is_slowmo = beat.get("speed", [1.0, 1.0])[0] < 0.1

        # Distinct musical transition chime at beat onset
        cue_time = np.arange(round(0.35 * RATE)) / RATE
        note = (110.0, 146.83, 164.81, 196.00, 220.00, 261.63)[index % 6]
        cue = (np.sin(TAU * cue_time * note) + 0.18 * np.sin(TAU * cue_time * note * 2.01)) * np.exp(-14 * cue_time)
        add(stereo, begin, 0.18 * cue, 0.22 * (-1)**index)

        if is_slowmo:
            # Cinematic time-dilation pitch-dive whoosh (640 Hz -> 38 Hz)
            w_len = round(1.25 * RATE)
            w_t = np.arange(w_len) / RATE
            freq_dive = 38.0 + (640.0 - 38.0) * np.exp(-4.2 * w_t)
            w_phase = TAU * np.cumsum(freq_dive) / RATE
            whoosh = np.sin(w_phase) * (1.0 - np.exp(-32.0 * w_t)) * np.exp(-2.2 * w_t)
            w_noise = rng.uniform(-1, 1, w_len) * np.exp(-3.5 * w_t) * (1.0 - np.exp(-25.0 * w_t))
            add(stereo, begin, 0.44 * whoosh + 0.22 * w_noise, -0.3)

            # Visceral sub-bass drop boom (48 Hz -> 24 Hz)
            s_len = round(1.8 * RATE)
            s_t = np.arange(s_len) / RATE
            sub_freq = 24.0 + 26.0 * np.exp(-2.2 * s_t)
            s_phase = TAU * np.cumsum(sub_freq) / RATE
            sub_boom = np.sin(s_phase) * (1.0 - np.exp(-35.0 * s_t)) * np.exp(-1.5 * s_t)
            add(stereo, begin + 0.04, 0.58 * sub_boom, 0.0)

        if view == "platform":
            # Wave swells and distant platform horn pulse
            fog_time = np.arange(round(1.8 * RATE)) / RATE
            fog = (np.sin(TAU * 110 * fog_time) + 0.45 * np.sin(TAU * 165 * fog_time)) * np.exp(-1.4 * fog_time)
            add(stereo, begin + 0.6, 0.20 * fog, -0.35)
            wave_time = np.arange(round(2.5 * RATE)) / RATE
            wave = rng.uniform(-1, 1, len(wave_time)) * np.sin(np.pi * np.minimum(1, wave_time / 2.0)) * 0.08
            add(stereo, begin + 2.0, wave, 0.25)

        elif view == "derrick":
            # Heavy Top Drive industrial electric motor hum
            motor = (0.16 * np.sin(TAU * 58 * time) + 0.11 * np.sin(TAU * 116 * time) + 0.06 * np.sin(TAU * 174 * time))
            stereo[first:end, :] += motor[:, None] * 0.65
            # Rotary pipe joint torque clicks (rotary table slip engagement)
            for t_c in np.arange(0.3, beat["seconds"] - 0.2, 0.52):
                c_time = np.arange(round(0.16 * RATE)) / RATE
                clank = (np.sin(TAU * 145 * c_time) * 0.72 + 0.28 * rng.uniform(-1, 1, len(c_time))) * np.exp(-34 * c_time)
                add(stereo, begin + t_c, 0.26 * clank, 0.18)

        elif view == "bop":
            # Subsea deep hydrophone resonance and marine pressure ambience
            subsea = 0.14 * np.sin(TAU * 42 * time) + 0.038 * rng.uniform(-1, 1, len(time))
            stereo[first:end, :] += subsea[:, None] * 0.6
            # High-pressure hydraulic accumulator release hiss
            hiss_time = np.arange(round(1.8 * RATE)) / RATE
            hiss = rng.uniform(-1, 1, len(hiss_time)) * np.exp(-2.5 * hiss_time)
            add(stereo, begin + 0.6, 0.28 * hiss, 0.0)
            # Massive hydraulic shear blade collision and drill pipe cut impact
            ram_time = np.arange(round(0.75 * RATE)) / RATE
            ram_impact = (np.sin(TAU * 54 * ram_time) * 0.72 + np.sin(TAU * 142 * ram_time) * 0.28 +
                          0.22 * rng.uniform(-1, 1, len(ram_time))) * np.exp(-8.5 * ram_time)
            add(stereo, begin + 2.2, 0.68 * ram_impact, 0.0)
            # Low metallic reverberation decay (wellbore casing ring)
            ring_time = np.arange(round(1.5 * RATE)) / RATE
            ring = np.sin(TAU * 88 * ring_time) * np.exp(-3.5 * ring_time) * 0.32
            add(stereo, begin + 2.25, ring, 0.25)
            # Hydraulic seal lock latch
            lock_time = np.arange(round(0.3 * RATE)) / RATE
            lock = (np.sin(TAU * 110 * lock_time) * 0.8 + 0.2 * rng.uniform(-1, 1, len(lock_time))) * np.exp(-20 * lock_time)
            add(stereo, begin + 3.8, 0.42 * lock, -0.2)

        elif view == "mud":
            # Triplex mud pump rhythmic piston thuds (~1.8 Hz)
            for t_p in np.arange(0.15, beat["seconds"] - 0.1, 0.55):
                p_time = np.arange(round(0.24 * RATE)) / RATE
                thump = (np.sin(TAU * 52 * p_time) * 0.85 + 0.15 * rng.uniform(-1, 1, len(p_time))) * np.exp(-16 * p_time)
                add(stereo, begin + t_p, 0.38 * thump, -0.28)
            # Fluid turbulence & nozzle jet rush
            mud_jet = rng.uniform(-1, 1, len(time)) * 0.13 * (0.8 + 0.2 * np.sin(TAU * 14 * time))
            stereo[first:end, 0] += mud_jet * 0.75
            stereo[first:end, 1] += mud_jet * 0.85
            # Suspended cuttings gravel rattle in annulus
            gravel = rng.uniform(-1, 1, len(time)) * 0.075 * (time > 0.6)
            stereo[first:end, 1] += gravel * 0.45

        elif view == "bit":
            # Subterranean rock grinding & tooth crunch under extreme weight-on-bit
            crunch = (0.32 * np.sin(TAU * 36 * time) + 0.24 * np.sin(TAU * 72 * time) + 0.16 * np.sin(TAU * 108 * time))
            rock_noise = rng.uniform(-1, 1, len(time)) * (0.24 + 0.16 * np.sin(TAU * 16 * time))
            grind = (crunch + rock_noise) * 0.40
            stereo[first:end, :] += grind[:, None] * np.array([0.92, 0.88])
            # High pressure mud nozzle jet flush
            bit_jet = rng.uniform(-1, 1, len(time)) * 0.14
            stereo[first:end, :] += bit_jet[:, None] * 0.45
            # Slow-motion rock formation fracture impacts
            for t_f in (0.8, 2.2, 3.6):
                frac_time = np.arange(round(0.48 * RATE)) / RATE
                frac_snd = (np.sin(TAU * (78 * frac_time - 24 * frac_time**2)) * 0.68 +
                            0.32 * rng.uniform(-1, 1, len(frac_time))) * np.exp(-11 * frac_time)
                add(stereo, begin + t_f, 0.54 * frac_snd, -0.25 if t_f < 2 else 0.25)

        elif view == "flow":
            # Subterranean reservoir perforation burst & initial fluid rush
            burst_time = np.arange(round(0.6 * RATE)) / RATE
            burst = (np.sin(TAU * 65 * burst_time) * 0.7 + 0.3 * rng.uniform(-1, 1, len(burst_time))) * np.exp(-12 * burst_time)
            add(stereo, begin + 0.25, 0.55 * burst, 0.0)
            # Deep reservoir fluid release and upward surge roar
            surge = (np.sin(TAU * (48 + 20 * p) * time) * 0.38 + rng.uniform(-1, 1, len(time)) * (0.18 + 0.30 * p)) * (0.45 + 0.55 * p)
            stereo[first:end, :] += surge[:, None] * np.array([0.88, 0.92])
            # Crude oil droplet cavitation pops entering casing
            for k_drop in range(16):
                t_d = 0.4 + 0.26 * k_drop + 0.04 * (k_drop % 3)
                if t_d < beat["seconds"]:
                    d_time = np.arange(round(0.12 * RATE)) / RATE
                    pop = np.sin(TAU * (340 + 50 * (k_drop % 4)) * d_time) * np.exp(-38 * d_time)
                    add(stereo, begin + t_d, 0.22 * pop, (k_drop % 2) * 0.6 - 0.3)
            # Massive upward production surge roar through tubing
            gush_time = np.arange(round(3.4 * RATE)) / RATE
            gush = rng.uniform(-1, 1, len(gush_time)) * np.minimum(1, gush_time * 8) * np.exp(-0.70 * gush_time)
            add(stereo, begin + 1.0, 0.52 * gush, 0.15)


def pixel_clipper(config, timeline, stereo):
    rng = np.random.default_rng(config["seed"])
    absolute_time = np.arange(len(stereo)) / RATE
    ambience = (0.025 * np.sin(TAU * 82.41 * absolute_time) + 0.022 * np.sin(TAU * 164.81 * absolute_time) +
                0.011 * np.sin(TAU * 247.25 * absolute_time))
    ambience *= (0.72 + 0.28 * np.sin(TAU * 0.34 * absolute_time)) * np.minimum(1, absolute_time * 14)
    stereo += ambience[:, None]
    for index, (begin, beat) in enumerate(zip(timeline.starts, timeline.beats)):
        first = round(begin * RATE)
        end = min(len(stereo), round((begin + beat["seconds"]) * RATE))
        time = np.arange(end - first) / RATE
        p = time / beat["seconds"]
        turns = timeline.starts_at_turn[index] + timeline.advance(beat, p)
        rate = (beat["rpm"][0] + (beat["rpm"][1] - beat["rpm"][0]) * p) / 60
        scale = beat["speed"][0] + (beat["speed"][1] - beat["speed"][0]) * p
        firing = turns * timeline.ratio - (0.25 if config["mechanism"] == "wankel" else 0)
        phase = firing % 1
        rpm_gate = np.clip((rate * scale - 2) / 9, 0, 1)
        noise = rng.uniform(-1, 1, len(time))
        firing_time = phase / np.maximum(0.05, rate * scale)
        transient = np.exp(-31 * firing_time) * np.sin(np.minimum(math.pi / 2, 210 * firing_time))**2
        fast = (0.34 * np.sin(TAU * firing) + 0.33 * np.sin(2 * TAU * firing) +
                0.18 * np.sin(3 * TAU * firing) + 0.12 * np.sin(5 * TAU * firing))
        rumble = 0.46 * np.sin(TAU * time * 45) + 0.20 * np.sin(TAU * time * 119) + 0.21 * noise
        level = 0.24 + 0.28 * np.minimum(1, rate * scale / 95)
        bed = rumble * transient * (0.35 + 0.38 * rpm_gate) + fast * rpm_gate * level
        edge = np.clip(np.minimum(time, (end - first) / RATE - time) / 0.035, 0, 1)
        stereo[first:end, :] += (bed * edge)[:, None] * np.array([0.88, 0.82])
        cue_time = np.arange(round(0.23 * RATE)) / RATE
        note = 379 + 56 * (index % 4)
        cue = (np.sin(TAU * cue_time * note) + 0.19 * np.sin(TAU * cue_time * note * 2.01))
        add(stereo, begin, 0.14 * cue * np.exp(-16 * cue_time) * np.minimum(1, cue_time * 400), -0.2)
        if beat.get("accent"):
            impact = 0.22 * np.sin(TAU * (82 * cue_time - 90 * cue_time**2)) * np.exp(-13 * cue_time)
            add(stereo, begin + 0.025, impact)


def pixel_carengine(config, timeline, stereo):
    rng = np.random.default_rng(config.get("seed", 42))
    absolute_time = np.arange(len(stereo)) / RATE
    # Low-end continuous sports car mechanical idle & exhaust thrum
    engine_idle = (0.038 * np.sin(TAU * 52.0 * absolute_time) + 0.028 * np.sin(TAU * 104.0 * absolute_time) +
                   0.015 * np.sin(TAU * 208.0 * absolute_time))
    engine_idle *= (0.75 + 0.25 * np.sin(TAU * 0.22 * absolute_time))
    stereo += engine_idle[:, None] * np.array([0.9, 0.88])

    for index, (begin, beat) in enumerate(zip(timeline.starts, timeline.beats)):
        first = round(begin * RATE)
        end = min(len(stereo), round((begin + beat["seconds"]) * RATE))
        time = np.arange(end - first) / RATE
        p = time / beat["seconds"]
        view = beat.get("view", "intake")

        # Musical cue chime at beat onset
        cue_time = np.arange(round(0.35 * RATE)) / RATE
        note = (130.81, 164.81, 196.00, 220.00, 261.63, 293.66, 329.63, 392.00)[index % 8]
        cue = (np.sin(TAU * cue_time * note) + 0.18 * np.sin(TAU * cue_time * note * 2.01)) * np.exp(-14 * cue_time)
        add(stereo, begin, 0.16 * cue, 0.2 * (-1)**index)

        if view == "highway":
            road = rng.uniform(-1, 1, len(time)) * 0.09 * (0.85 + 0.15 * np.sin(TAU * 14 * time))
            rpm_sweep = 120.0 + 40.0 * p
            phase = TAU * (np.cumsum(rpm_sweep) / RATE if config.get("cinematic_intro") else rpm_sweep * time)
            exhaust_roar = np.sin(phase) * .28 + np.sin(2 * phase) * .16
            stereo[first:end, :] += (road + exhaust_roar)[:, None] * np.array([0.92, 0.88])

        elif view == "hood_zoom":
            belt_whine = np.sin(TAU * 380 * time) * 0.10 * np.exp(-1.5 * time)
            intake_draw = rng.uniform(-1, 1, len(time)) * 0.12 * np.minimum(1, time * 8)
            stereo[first:end, :] += (belt_whine + intake_draw)[:, None] * np.array([0.88, 0.92])
            beep_t = np.arange(round(0.12 * RATE)) / RATE
            beep = np.sin(TAU * 1150 * beep_t) * np.exp(-22 * beep_t) * 0.22
            add(stereo, begin + 0.4, beep, 0.1)

        elif view == "intake":
            rush = rng.uniform(-1, 1, len(time)) * 0.15 * np.minimum(1, time * 12) * (1 - p * 0.5)
            click_t = np.arange(round(0.08 * RATE)) / RATE
            click = (np.sin(TAU * 850 * click_t) * 0.7 + 0.3 * rng.uniform(-1, 1, len(click_t))) * np.exp(-45 * click_t)
            add(stereo, begin + 0.05, 0.35 * click, -0.2)
            stereo[first:end, :] += rush[:, None] * np.array([0.85, 0.92])

        elif view == "compression":
            comp_freq = 60.0 + 115.0 * p
            comp_sound = np.sin(TAU * comp_freq * time) * 0.25 * (0.5 + 0.5 * p)
            stereo[first:end, :] += comp_sound[:, None] * np.array([0.90, 0.90])

        elif view == "combustion":
            spark_len = round(0.06 * RATE)
            spark_t = np.arange(spark_len) / RATE
            spark_zap = np.sin(TAU * 2400 * spark_t) * np.exp(-65 * spark_t) * 0.45
            ignition = beat.get("spark_after", .12)
            add(stereo, begin + ignition, spark_zap, 0.0)
            boom_len = round(1.2 * RATE)
            boom_t = np.arange(boom_len) / RATE
            boom = (np.sin(TAU * (82 * boom_t - 22 * boom_t**2)) * 0.75 +
                    0.25 * rng.uniform(-1, 1, boom_len)) * np.exp(-7.5 * boom_t)
            add(stereo, begin + ignition + .02, 0.65 * boom, 0.0)
            flame = rng.uniform(-1, 1, len(time)) * 0.16 * np.exp(-3.0 * time)
            stereo[first:end, :] += flame[:, None] * np.array([0.92, 0.88])

        elif view == "exhaust":
            ex_len = round(0.8 * RATE)
            ex_t = np.arange(ex_len) / RATE
            ex_pulse = (np.sin(TAU * 95 * ex_t) * 0.65 + 0.35 * rng.uniform(-1, 1, ex_len)) * np.exp(-9.0 * ex_t)
            add(stereo, begin + 0.08, 0.48 * ex_pulse, 0.25)
            gas_hiss = rng.uniform(-1, 1, len(time)) * 0.11 * (0.8 + 0.2 * np.sin(TAU * 16 * time))
            stereo[first:end, :] += gas_hiss[:, None] * np.array([0.88, 0.94])

        elif view == "crankshaft":
            crank_hum = (0.24 * np.sin(TAU * 72 * time) + 0.18 * np.sin(TAU * 144 * time) +
                         0.10 * np.sin(TAU * 216 * time))
            gear_whir = np.sin(TAU * 480 * time) * 0.06
            stereo[first:end, :] += (crank_hum + gear_whir)[:, None] * np.array([0.90, 0.90])


def pixel(config, timeline, stereo):
    if config.get("mechanism") == "oilrig":
        pixel_oilrig(config, timeline, stereo)
    elif config.get("mechanism") == "carengine":
        pixel_carengine(config, timeline, stereo)
    else:
        pixel_clipper(config, timeline, stereo)


def board_score(config, timeline, stereo):
    kind = config["kind"]
    root = {"effects": 98, "scan": 73.42, "touch": 82.41, "survival": 110}[kind]
    time = np.arange(len(stereo)) / RATE
    drone = .025 * np.sin(TAU * root * time) + .015 * np.sin(TAU * root * 1.5 * time) + .018 * np.sin(TAU * root * 2 * time)
    stereo += (drone * np.minimum(1, time*4) * (.72 + .28 * np.sin(TAU * .47*time)))[:, None]
    rng = np.random.default_rng(config.get("seed", 29))
    sound_time = np.arange(RATE // 2) / RATE
    for index, beat in enumerate(timeline.beats):
        spec = beat.config
        start = beat.start / timeline.fps
        event = (spec.get("peak", .54) if kind == "effects" else .46 if kind == "touch" else .13)
        pitch = root * (3, 4, 4.5, 6, 5)[index % 5]
        attack = np.minimum(1, sound_time*205)
        note = np.sin(TAU * pitch * sound_time) + .14 * np.sin(TAU * pitch * 2.02 * sound_time)
        add(stereo, start, .082 * note * attack * np.exp(-6.1 * sound_time), .22 * (-1)**index)
        if spec.get("hit", True):
            second = start + event*beat.frames/timeline.fps
            chirp = np.sin(TAU * (pitch * 1.54 * sound_time - 230 * sound_time**2))
            grain = rng.uniform(-1, 1, len(sound_time))
            add(stereo, second, .12 * (chirp + .23 * grain) * attack * np.exp(-18 * sound_time), .13)
        if kind == "survival" and "locations" in config:
            scene_plan_audio(config["locations"][spec["location"]], beat, timeline.fps, stereo, rng)
        elif kind == "survival" and spec.get("view") in ("outside", "door"):
            first = beat.start * RATE // timeline.fps
            last = min(len(time), (beat.start + beat.frames) * RATE // timeline.fps)
            local = time[first:last] - start
            wind = (np.sin(TAU*37.3*local) + .42 * np.sin(TAU*61.7*local)) * (.53 + .47*np.sin(TAU*.71*local))
            envelope = np.minimum(1, 6 * np.minimum(local, beat.frames / timeline.fps - local))
            stereo[first:last, :] += (.018 * wind * envelope)[:, None]

    if kind == "survival" and "locations" not in config and config.get("biome") == "amazon":
        rainforest_ambience(timeline, stereo, rng)


def scene_plan_audio(location, beat, fps, stereo, rng):
    first = round(beat.start * RATE/fps)
    last = min(len(stereo), round((beat.start+beat.frames) * RATE/fps))
    time = np.arange(last-first)/RATE
    water = any(item["asset"] == "water" for item in location["objects"])
    rain = location.get("weather") == "rain"
    if (water or rain) and len(time):
        window = min(31 if water else 15, len(time))
        rustle = np.convolve(rng.uniform(-1,1,len(time)), np.ones(window)/window, mode="same")
        if water:
            rustle *= .70+.30*np.sin(TAU*.77*time)
        fade = np.clip(np.minimum(time*5,(len(time)/RATE-time)*5),0,1)
        level = .12 if water and rain else .083
        stereo[first:last] += (rustle*fade*level)[:,None] * np.array([.92,1.0])
    event = beat.config.get("activate")
    if event:
        time = np.arange(RATE//3)/RATE
        chime = np.sin(TAU*610*time)+.32*np.sin(TAU*915*time)
        add(stereo,(beat.start+event["at"]*beat.frames)/fps,
            .095*chime*np.minimum(1,110*time)*np.exp(-11*time))


def rainforest_ambience(timeline, stereo, rng):
    for beat in timeline.beats:
        shot = beat.config["view"]
        first = beat.start * RATE // timeline.fps
        last = min(len(stereo), (beat.start + beat.frames) * RATE // timeline.fps)
        t = np.arange(last - first) / RATE
        raw = rng.uniform(-1, 1, len(t))
        rustle = np.convolve(raw, np.ones(25) / 25, mode="same")[:len(t)]
        strength = {"trail": .24, "pause": .18, "creek": .38, "shelter": .15,
                    "water": .08, "signal": .065, "night": .085, "rescue": .06}[shot]
        bed = strength * rustle * (.83 + .17 * np.sin(TAU*.6*t))
        if shot in ("night", "rescue"):
            bed += .008 * np.sin(TAU * 3900 * t) * (.5 + .5 * np.sin(TAU * 4.8 * t))**3
        if shot == "night" and "accent_after" in beat.config:
            whistle_time = np.arange(RATE // 4) / RATE
            envelope = np.clip(np.minimum(whistle_time * 80, (.25 - whistle_time) * 28), 0, 1)
            whistle = .06 * envelope * np.sin(TAU * (2170 * whistle_time + 170 * whistle_time**2))
            onset = first / RATE + beat.config["accent_after"]
            add(stereo, onset, whistle, -.22)
            add(stereo, onset + .28, whistle, -.22)
        fade = np.clip(np.minimum(t * 4, (len(t) / RATE - t) * 4), 0, 1)
        stereo[first:last, 0] += bed * fade
        stereo[first:last, 1] += np.roll(bed, 17) * fade


def write_score(path, config, duration, timeline=None, accents=()):
    stereo = np.zeros((round(duration * RATE), 2), dtype=np.float64)
    if timeline is None:
        studio(config, stereo)
    elif config["kind"] == "pixel":
        pixel(config, timeline, stereo)
        for start, beat in zip(timeline.starts, timeline.beats):
            if "accent_at" in beat:
                t = np.arange(round(.14 * RATE)) / RATE
                pitch = 530 if config["mechanism"] == "clipper" else 175
                signal = np.sin(TAU * pitch * t) + .48 * np.sin(TAU * pitch * 3.41 * t)
                transient = .34 * signal * np.minimum(1, t * 700) * np.exp(-31 * t)
                add(stereo, start + beat["accent_at"], transient, .08)
    elif config["kind"] == "wildlife":
        from wildlife import score
        score(config, timeline, stereo)
    else:
        board_score(config, timeline, stereo)
    if accents:
        time = np.arange(round(.18 * RATE)) / RATE
        chime = .09 * (np.sin(TAU * 880 * time) + .24 * np.sin(TAU * 1320 * time))
        chime *= np.minimum(1, time * 190) * np.exp(-24 * time)
        for second in accents:
            add(stereo, second, chime)
    fade = np.linspace(1.0, 0.0, min(len(stereo), round(0.16 * RATE)))
    stereo[-len(fade):] *= fade[:, None]
    peak = max(0.01, np.max(np.abs(stereo)))
    ceiling = .60 if config["kind"] == "wildlife" and config.get("subject") == "mantis" else .75
    pcm = (stereo * (ceiling / peak) * 32_767).astype("<i2")
    with wave.open(str(path), "wb") as output:
        output.setnchannels(2)
        output.setsampwidth(2)
        output.setframerate(RATE)
        output.writeframes(pcm.tobytes())
