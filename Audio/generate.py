"""Regenerate the original periodic stereo beds with NumPy and SciPy."""
from pathlib import Path

import numpy as np
from scipy.io.wavfile import write

rng = np.random.default_rng(41)
rate = 22050
length = 64 * rate
freq = np.fft.rfftfreq(length, 1 / rate)


def noise(response):
    # Fourier synthesis makes each texture periodic, including slow gusts.
    spectrum = np.fft.rfft(rng.normal(size=length))
    spectrum[0] = 0
    signal = np.fft.irfft(spectrum * response)
    return signal / signal.std()


def stereo(response, width):
    mid, side = noise(response), width * noise(response)
    return np.column_stack((mid + side, mid - side)) / np.hypot(1, width)


def save(name, signal, level):
    signal *= level / signal.std()
    assert abs(signal).max() < 0.95
    write(Path(__file__).with_name(name + ".wav"), rate, np.rint(signal * 32767).astype("<i2"))


def band(center, spread):
    return np.exp(-0.5 * (np.log((freq + .01) / center) / spread) ** 2)


def swell(speed):
    return np.tanh(noise(band(speed, .55)))[:, None]


# Roll off sub-bass and the top octave to keep the deep noise soft.
save("Brown noise", stereo(freq / (freq**2 + 55**2) / (1 + (freq / 4200)**2), .26), .110)

wind = stereo(band(160, .65), .35) * (1 + .27 * swell(.12))
wind += stereo(band(470, .48), .46) * (.37 + .18 * swell(.19))
wind += stereo(band(2100, .86), .58) * (.14 + .08 * swell(.10))
save("Soft wind", wind, .078)

# A diffuse shower over many small, independently panned impacts.
rain = stereo(band(850, 1.1), .62) + .54 * stereo(band(3900, .48), .72)
rain *= 1 + .07 * swell(.13)
t = np.arange(int(rate * .080)) / rate
for start in rng.integers(0, length, 12500):
    decay = rng.uniform(.003, .015)
    envelope = (1 - np.exp(-t / .00055)) * np.exp(-t / decay)
    pitch = rng.uniform(650, 3200)
    drop = envelope * (rng.normal(size=t.size) + .6 * np.sin(2 * np.pi * pitch * t))
    pan = rng.uniform(.1, 1.47)
    gain = rng.uniform(.3, 2.0) * np.array([np.cos(pan), np.sin(pan)])
    rain[(start + np.arange(t.size)) % length] += drop[:, None] * gain
save("Light rain", rain, .047)
