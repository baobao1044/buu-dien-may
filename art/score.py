"""Thư gửi từ mây — an original miniature for felt piano, nylon guitar, cello and music box.

Run with Python, NumPy, SciPy and FFmpeg (libmp3lame). No samples or sound fonts.
"""

from pathlib import Path
import subprocess

import numpy as np
from scipy.fft import irfft, rfft, rfftfreq
from scipy.signal import butter, sosfilt


SR = 48_000
N = round(50.4 * SR)
TAU = 2 * np.pi
OUTPUT = Path(__file__).resolve().parents[1] / "assets" / "score.mp3"

# 6/8. Melody durations are sixteenths; the six picking groups index the
# guitar voicing. A slash changes position at the second dotted quarter.
# The last two columns shape the breadth and dynamics of each bar.
SCORE = [
    ("A4:3 B4:1 D5:2 F#5:4 E5:2", "D3 A2 A3 D4 E4", "0 2 3 12 4 2", 1.03, .90),
    ("C#5:4 B4:2 A4:4 -:2", "C#3 E3 A3 C#4 E4", "02 1 3 14 - 2", 1.00, .79),
    ("F#4:4 A4:2 B4:4 D5:2", "B2 F#3 A3 D4 F#4", "0 1 3 02 4 1", .99, .85),
    ("C#5:3 B4:1 A4:2 F#4:4 E4:2", "A2 F#3 A3 C#4 E4", "02 1 - 13 2 -", 1.02, .78),
    ("G4:4 A4:2 B4:2 D5:4", "G2 D3 G3 B3 F#4", "0 1 3 02 4 3", .99, .89),
    ("A4:6 F#4:3 -:3", "F#2 A2 D3 A3 D4", "04 2 3 12 - 3", 1.01, .76),
    ("E4:3 F#4:1 G4:2 B4:4 A4:2", "E2 B2 E3 G3 D4", "0 2 3 14 3 2", .99, .86),
    ("D5:6 C#5:4 -:2", "A2 E3 G3 D4 E4/A2 E3 A3 C#4 E4", "02 1 4 03 - 1", 1.07, .81),

    ("D5:4 F#5:2 E5:4 D5:2", "B2 F#3 A3 D4 F#4", "0 1 3 02 4 3", .97, .95),
    ("C#5:4 A#4:2 C#5:6", "A#2 F#3 A#3 C#4 E4", "04 1 2 13 - 4", .96, .90),
    ("D5:3 E5:1 F#5:2 A5:4 F#5:2", "A2 D3 A3 D4 F#4", "0 1 2 34 2 1", .94, 1.05),
    ("E5:6 B4:5 -:1", "G#2 B2 E3 G#3 E4", "03 2 4 12 3 -", 1.02, .91),
    ("G4:2 B4:2 D5:2 G5:4 F#5:2", "G2 D3 G3 B3 F#4", "0 1 3 02 4 3", .96, .98),
    ("E5:4 D5:2 A4:4 F#4:2", "F#2 A2 D3 A3 D4", "04 2 3 12 4 -", .98, .88),
    ("G4:3 A4:1 B4:2 D5:4 B4:2", "E2 B2 E3 G3 D4", "0 2 3 14 3 2", .99, .91),
    ("A4:4 G4:2 E4:3 -:3", "A2 E3 G3 D4 E4/A2 E3 A3 C#4 E4", "03 - 1 23 - -", 1.10, .75),

    ("A4:3 B4:1 D5:2 F#5:4 E5:2", "D3 A2 A3 D4 E4", "0 2 3 12 4 2", 1.00, .90),
    ("C#5:4 A4:2 E5:4 C#5:2", "C#3 E3 A3 C#4 E4", "02 1 3 14 2 -", .98, .84),
    ("B4:4 D5:2 F#5:5 -:1", "B2 F#3 A3 D4 F#4", "0 1 2 03 4 1", .99, .91),
    ("E5:4 C5:2 D5:4 A4:2", "A2 E3 G3 C4 E4/D3 A2 A3 C4 F#4", "02 1 3 04 3 2", 1.01, .86),
    ("B4:3 A4:1 G4:2 D5:4 B4:2", "G2 D3 G3 B3 F#4", "0 1 3 02 4 3", 1.00, .88),
    ("A4:4 F#4:2 B4:4 A4:2", "F#2 C#3 E3 A3 C#4/B2 F#3 A3 D4 F#4", "03 2 - 0 1 3", 1.02, .78),
    ("G4:4 B4:2 A4:3 G4:1 E4:2", "E2 B2 E3 G3 D4/A2 E3 G3 C#4 E4", "0 2 4 03 2 -", 1.07, .75),
    ("D4:9 -:3", "D2 A2 D3 F#3 A3", "023 4 - 2 - -", 1.13, .68),
]

# Hand positions and replies, in eighths from the start of each bar.
INNER = [
    (1, 3, "A4"), (2, 0, "E4"), (4, 0, "F#4"), (5, 4, "G4"),
    (7, 3, "E4"), (8, 0, "G4"), (8, 3, "E4"), (9, 0, "F#4"),
    (10, 0, "E4"), (10, 3, "A#4"), (11, 0, "F#4"), (11, 3, "D5"),
    (12, 0, "G#4"), (13, 3, "B4"), (14, 0, "A4"), (15, 3, "G4"),
    (17, 0, "F#4"), (17, 3, "D5"), (18, 3, "A4"), (19, 3, "B4"),
    (20, 0, "G4"), (20, 3, "F#4"), (21, 3, "G4"), (23, 3, "C#4"),
    (24, 0, "F#3"), (24, .12, "A3"),
]
BOX = [
    (1, 0, "A5"), (1, 1.5, "B5"), (1, 2, "D6"),
    (2, 3, "A5"), (2, 4.5, "E5"), (2, 5, "C#5"),
    (4, 3, "F#5"), (5, 3, "B5"), (6, 3, "F#5"), (6, 4, "E5"), (6, 5, "D5"),
    (8, 3, "A5"), (8, 5, "E5"), (9, 0, "D5"), (11, 2, "F#5"), (11, 3, "A5"),
    (13, 2, "D6"), (14, 3, "A5"), (16, 3, "E5"), (16, 4, "A5"), (16, 5, "C#6"),
    (17, 0, "A5"), (17, 1.5, "B5"), (17, 2, "D6"),
    (19, 3, "F#5"), (19, 4, "D5"), (19, 5, "B4"),
    (21, 0, "B5"), (21, 2, "G5"), (22, 3, "B5"), (22, 5, "A5"),
    (23, 0, "G5"), (23, 5, "E5"), (24, 0, "D5"),
]
CELLO = [
    (5, 0, "D3", 6), (6, 0, "A2", 6), (7, 0, "B2", 3), (7, 3, "G2", 3),
    (8, 0, "A2", 5), (9, 0, "B2", 6), (10, 0, "A#2", 6), (11, 0, "A2", 6),
    (12, 0, "G#2", 6), (13, 0, "G2", 6), (14, 0, "F#2", 6), (15, 0, "E2", 6),
    (16, 0, "A2", 4), (17, 0, "F#3", 3), (17, 3, "A3", 3), (18, 0, "E3", 6),
    (19, 0, "D3", 6), (20, 0, "C3", 3), (20, 3, "D3", 3), (21, 0, "B2", 6),
    (22, 0, "C#3", 3), (22, 3, "D3", 3), (23, 0, "E3", 3), (23, 3, "A2", 3),
    (24, 0, "D3", 3.5),
]


def pitch(key):
    semitones = dict(C=0, D=2, E=4, F=5, G=7, A=9, B=11)
    offset = semitones[key[0]] + ("#" in key) - 9 + 12 * (int(key[-1]) - 4)
    return 440 * 2 ** (offset / 12)


def noise(rng, size, low, high):
    filt = butter(2, [low, high], "bandpass", fs=SR, output="sos")
    x = sosfilt(filt, rng.standard_normal(size))
    return x / x.std()


def voice(kind, f, hold, level, rng):
    release = {"piano": .15, "guitar": .085, "box": .28, "cello": .18}[kind]
    t = np.arange(round((hold + 7 * release) * SR)) / SR
    y = np.zeros_like(t)
    if kind == "cello":
        swell = np.sin(np.pi / 2 * np.minimum(1, t / .23)) ** 2
        vibrato = np.sin(TAU * rng.uniform(4.6, 5.1) * t + .4 * np.sin(11 * t))
        bend = .003 * vibrato * swell - .002 * np.exp(-10 * t)
        phase = TAU * f * (t + bend.cumsum() / SR)
        for h in range(1, 28):
            body = 1 + .65 * np.exp(-((h * f - 420) / 150) ** 2)
            y += body * np.sin(h * phase + rng.uniform(0, TAU)) / (h ** 1.18 * (1 + (h * f / 1300) ** 2))
        y += .018 * noise(rng, len(t), 600, 3800)
        y *= swell * (.89 + .11 * np.sin(3.1 * t)) * (1 + .035 * vibrato)
    elif kind == "box":
        # Tuned tine, resonating case and the brief inharmonic tap of the pin.
        for ratio, weight, decay in [(1, .83, 1.75), (1.0016, .19, 1.4), (2.004, .17, 4),
                                     (3.01, .08, 7), (4.13, .045, 13), (6.27, .04, 19)]:
            y += weight * np.sin(TAU * f * ratio * t) * np.exp(-decay * t)
        y *= (1 - np.exp(-290 * t)) * (800 / f) ** .5
    else:
        felt = kind == "piano"
        point = rng.uniform(.117, .136) if felt else rng.uniform(.15, .22)
        stiffness = .00033 * (f / 440) ** 1.55 if felt else .000017
        cutoff = 1110 + 800 * level if felt else 1650 + 600 * level
        drift = rng.choice([-1, 1]) * rng.uniform(.00052, .0011)
        clock = t + (.00007 if felt else .00018) * (1 - np.exp(-23 * t))
        for h in range(1, min(25, int(9200 / f)) + 1):
            mode = f * h * np.sqrt((1 + stiffness * h * h) / (1 + stiffness))
            weight = np.sin(np.pi * h * point) / np.sin(np.pi * point)
            weight /= h ** (1.42 if felt else 1.25) * (1 + (mode / cutoff) ** 2)
            phase = TAU * mode * clock + rng.uniform(-1.4, 1.4)
            if felt:
                # The coupled strings share the attack, then drift and decay at different rates.
                fast = np.sin(phase) * np.exp(-(1.93 + .001 * mode) * t)
                slow = np.sin(phase + TAU * mode * drift * t) * np.exp(-(.70 + .00061 * mode) * t)
                y += weight * (.62 * fast + .38 * slow)
            else:
                body = .77 + .35 * np.exp(-((mode - 190) / 105) ** 2)
                y += body * weight * np.sin(phase) * np.exp(-(1.14 + .0012 * mode + .03 * h) * t)
        y *= (1 - np.exp(-t * (205 if felt else 345))) * ((440 if felt else 175) / f) ** .16

    if kind != "cello":
        strike = t[:round(.16 * SR)]
        edge, gain, decay = {"piano": (1150, .105, 36), "box": (5300, .07, 110),
                             "guitar": (3100, .065, 75)}[kind]
        touch = noise(rng, len(strike), 110, edge)
        y[:len(strike)] += gain * touch * np.exp(-decay * strike) * (1 - np.exp(-800 * strike))
    return level * y * np.exp(-np.maximum(t - hold, 0) / release)


def perform(rng):
    lengths = np.outer([bar[3] for bar in SCORE], [1.035, .98, .965, 1.04, .98, 1.0])
    times = np.r_[0, lengths.cumsum()] * (N / SR) / lengths.sum()
    mix = np.zeros((N, 2), dtype=np.float32)

    def at(bar, beat):
        return np.interp(6 * (bar - 1) + beat, np.arange(len(times)), times)

    def play(kind, key, start, sustain, level, pan):
        f = pitch(key) * 2 ** (rng.normal(0, 1.2) / 1200)
        mono = voice(kind, f, sustain, level * rng.uniform(.96, 1.04), rng)
        stereo = mono[:, None] * np.sqrt([.5 - pan / 2, .5 + pan / 2])
        index = round((start + rng.normal(0, .006)) * SR) % N
        split = min(len(mono), N - index)
        mix[index:index + split] += stereo[:split]
        mix[:len(mono) - split] += stereo[split:]

    for bar, (melody, chords, picking, _, dynamic) in enumerate(SCORE, 1):
        beat = 0
        for token in melody.split():
            key, ticks = token.split(":")
            duration = int(ticks) / 2
            if key != "-":
                level = dynamic * (1 if beat in (0, 3) else .86 if duration >= 1 else .68)
                hold = at(bar, beat + duration) - at(bar, beat)
                play("piano", key, at(bar, beat) + .012, hold, level, .05 + (pitch(key) - 450) / 3900)
            beat += duration
        assert beat == 6

        shapes = [chord.split() for chord in chords.split("/")]
        pattern = picking.split()
        for i, group in enumerate(pattern):
            if group == "-":
                continue
            chord = shapes[0 if i < 3 else -1]
            end = 3 if len(shapes) == 2 and i < 3 else 6
            for j, finger in enumerate(group):
                key = chord[int(finger)]
                stop = next((b for b in range(i + 1, end) if finger in pattern[b]), end)
                hold = min(1.6, at(bar, stop) - at(bar, i))
                weight = [.58, .37, .32, .29, .24][int(finger)]
                play("guitar", key, at(bar, i) + .019 * j, hold, dynamic * weight, -.23)

    for bar, beat, key in INNER:
        play("piano", key, at(bar, beat) - .013, .72, SCORE[bar - 1][4] * .44, -.09)
    for bar, beat, key in BOX:
        play("box", key, at(bar, beat) + .032, 2.1, .19 * SCORE[bar - 1][4], .27)
    for bar, beat, key, beats in CELLO:
        hold = at(bar, beat + beats) - at(bar, beat)
        play("cello", key, at(bar, beat) - .075, hold, .18 * SCORE[bar - 1][4], .17)
    return mix


def room(mix, rng):
    # Circular convolution carries every reflection through the loop point.
    t = np.arange(3 * SR) / SR
    send = rfft(mix.mean(axis=1))
    for ch in range(2):
        tail = noise(rng, len(t), 145, 2400) * np.exp(-2.65 * t)
        tail += .53 * noise(rng, len(t), 2300, 8300) * np.exp(-5.3 * t)
        tail *= (1 - np.exp(-28 * t)) ** 2
        tail /= np.linalg.norm(tail)
        for delay, amp in [(17, .27), (24, .21), (38, -.23), (53, .17), (72, -.14)]:
            tail[round((delay + rng.uniform(-3, 3)) * SR / 1000)] += amp
        wet = irfft(send * rfft(tail, n=N))
        mix[:, ch] += wet * (.35 * mix[:, ch].std() / wet.std())
    hz = rfftfreq(N, 1 / SR)
    eq = (hz / np.hypot(42, hz)) ** 2 / np.sqrt(1 + (hz / 9200) ** 6)
    for ch in range(2):
        mix[:, ch] = irfft(rfft(mix[:, ch]) * eq)
    return mix


def main():
    rng = np.random.default_rng(1956)
    mix = room(perform(rng), rng)
    mix *= min(.087 / mix.std(), .72 / np.max(np.abs(mix)))
    # Cut in the final breath, before the first hammer touches the strings.
    mix = np.roll(mix, round(.09 * SR), axis=0)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([
        "ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2",
        "-i", "pipe:0", "-c:a", "libmp3lame", "-b:a", "96k", "-write_xing", "1",
        "-metadata", "title=Thư gửi từ mây", str(OUTPUT),
    ], input=mix.astype("<f4").tobytes(), check=True)


if __name__ == "__main__":
    main()
