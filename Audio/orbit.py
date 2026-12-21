"""Render Orbit, a slow, periodic synth score. Requires NumPy and SciPy."""
from pathlib import Path

import numpy as np
from scipy.io.wavfile import write
from scipy.signal import butter, sosfilt, oaconvolve

sr, seconds = 22050, 192
rng = np.random.default_rng(1203)
mix = np.zeros((seconds * sr, 2))


def place(start, signal, pan):
    start = round(start * sr) % len(mix)
    cut = min(len(signal), len(mix) - start)
    stereo = signal[:, None] * np.sqrt([1 - pan, pan])
    mix[start:start + cut] += stereo[:cut]
    mix[:len(signal) - cut] += stereo[cut:]


def pitch(note):
    return 440 * 2 ** ((note - 69) / 12)


# Overlapping pads move around a common D and A. Each oscillator has
# its own slow pitch drift, spread and attack. Notes wrap across the seam.
chords = [
    (38, 50, 57, 64, 65, 72), (34, 50, 53, 57, 60, 65),
    (41, 48, 57, 64, 67, 69), (36, 48, 55, 62, 64, 69),
    (31, 50, 53, 57, 58, 65), (34, 46, 53, 60, 62, 69),
    (33, 48, 55, 60, 64, 69), (38, 50, 57, 62, 64, 67),
]
for i, notes in enumerate(chords):
    for j, note in enumerate(notes):
        t = np.arange(int(sr * rng.uniform(31, 36))) / sr
        amp = np.sin(np.pi * t / t[-1]) ** 1.25
        amp *= [1.0, .62, .46, .30, .24, .15][j]
        for detune in (-1, 1):
            f = pitch(note) * (1 + detune * rng.uniform(.0005, .002))
            phase = 2 * np.pi * f * t + rng.uniform(0, 6.28)
            phase += .48 * np.sin(t * rng.uniform(.27, .64))
            tone = np.sin(phase) + .20 * np.sin(2 * phase) + .065 * np.sin(3 * phase)
            place(i * 24 - 5 + rng.uniform(-2, 2), amp * tone, .5 + detune * (.07 if j == 0 else .33))

# Distant glass tones with long tails and space between phrases.
for start, note in [(6, 76), (10, 81), (17, 77), (34, 72), (39, 74),
                    (56, 69), (59, 76), (67, 79), (82, 74), (89, 72),
                    (103, 69), (109, 77), (113, 74), (130, 72), (138, 69),
                    (155, 76), (162, 72), (176, 69), (180, 74), (187, 76)]:
    t = np.arange(22 * sr) / sr
    sig = np.zeros_like(t)
    for ratio, gain in [(1, .30), (2.003, .054), (3.012, .026), (4.97, .009)]:
        sig += gain * np.sin(2*np.pi * pitch(note) * ratio * t) * np.exp(-t * ratio**.45 / 3.6)
    sig *= (1 - np.exp(-t / .6)) * np.clip(22 - t, 0, 1)
    place(start, sig, rng.uniform(.22, .78))

# A dark stereo reverb, folded back onto the start for continuous playback.
t = np.arange(14 * sr) / sr
for side in range(2):
    ir = sosfilt(butter(2, [95, 3200], fs=sr, btype="bandpass", output="sos"), rng.normal(size=len(t)))
    ir *= np.exp(-t / 2.25) * (1 - np.exp(-t / .09))
    wet = oaconvolve(mix[:, side], ir / np.linalg.norm(ir))
    wet[:len(ir)-1] += wet[len(mix):]
    mix[:, side] += wet[:len(mix)] * .38

mix *= .059 / mix.std()
assert np.abs(mix).max() < .85
write(Path(__file__).with_name("Orbit.wav"), sr, np.rint(mix * 32767).astype("<i2"))
