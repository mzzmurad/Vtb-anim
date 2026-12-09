# Soft synthesised SFX for the Christmas reveal: a sleigh-bell shake and swish on
# every cut, a whoosh for the brush bands, a chime for the logo and small plucks
# for the letters. A guide track only: replace it with the licensed music.
#   python3 xmas/sfx.py out.wav 13.4
import sys, wave
import numpy as np

SR = 48000
out, dur = sys.argv[1], float(sys.argv[2])
N = int(SR * dur) + SR
mix = np.zeros((N, 2))
rng = np.random.default_rng(7)
FPS, SC, SCENES = 30, 24, 12
MONTAGE = SCENES * SC / FPS

def add(sig, at, pan=0.0, gain=1.0):
    i = int(at * SR)
    if i >= N: return
    sig = sig[: N - i] * gain
    mix[i:i + len(sig), 0] += sig * (1 - max(0, pan))
    mix[i:i + len(sig), 1] += sig * (1 + min(0, pan))

def env(n, a, d):
    t = np.arange(n) / SR
    return np.minimum(1, t / a) * np.exp(-t / d)

def bells(length=0.35):
    n = int(SR * length); s = np.zeros(n)
    for _ in range(9):
        o = int(rng.uniform(0, 0.12) * SR); f = rng.uniform(4200, 7800)
        t = np.arange(n - o) / SR
        s[o:] += np.sin(2 * np.pi * f * t) * np.exp(-t / 0.05) * rng.uniform(.3, 1)
    return s * 0.08

def swish(length=0.22, lo=900, hi=5000):
    n = int(SR * length); x = rng.standard_normal(n)
    # sweep a one-pole low-pass for a quick air movement
    y = np.zeros(n); a = 0
    cut = np.linspace(lo, hi, n)
    for i in range(n):
        k = 1 - np.exp(-2 * np.pi * cut[i] / SR); a += k * (x[i] - a); y[i] = a
    return y * np.sin(np.linspace(0, np.pi, n)) ** 2 * 0.18

def tone(f, length, d, partials=((1, 1), (2, .4), (3, .15), (4.2, .08))):
    n = int(SR * length); t = np.arange(n) / SR
    return sum(np.sin(2 * np.pi * f * m * t) * g for m, g in partials) * env(n, .004, d)

for i in range(SCENES):
    at = i * SC / FPS
    add(swish(), max(0, at - .05), pan=rng.uniform(-.4, .4))
    add(bells(), at + .02, pan=rng.uniform(-.5, .5))
    add(tone(rng.choice([1046.5, 1174.7, 1318.5, 1568.0]), .5, .12) * .05, at + .06)

add(swish(.5, 400, 3000) * 1.4, MONTAGE - .02)                    # bands
for j, f in enumerate([523.25, 659.25, 783.99, 1046.5]):           # logo chime
    add(tone(f, 2.2, .7) * .06, MONTAGE + 1.05 + j * .05, pan=(j - 1.5) * .2)
add(bells(.8) * 1.5, MONTAGE + 1.1)
for k in range(14):                                                # letters
    add(tone(1568 * (1.06 ** (k % 5)), .25, .05) * .035, MONTAGE + (30 + k * 1.6) / FPS, pan=(k / 13 - .5) * .6)

mix = mix[: int(SR * dur)]
mix /= max(1e-9, np.abs(mix).max()) / 0.7
with wave.open(out, "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((mix * 32767).astype(np.int16).tobytes())
