"""Narrator + two bros → audio/voice.wav + audio/timing.json (Kokoro-82M, Apache-2.0, runs locally).
usage: voice.py <kokoro-v1.0.onnx> <voices-v1.0.bin>"""
import sys, json, pathlib, numpy as np, soundfile as sf
from kokoro_onnx import Kokoro
here = pathlib.Path(__file__).parent; k = Kokoro(sys.argv[1], sys.argv[2])
F, A, N = "af_heart", "am_puck", "am_michael"      # F = narrator, A = astronaut (bad ideas), N = noodle bro (knows why they're bad)
# id, who, spoken, caption chunks, pause after, speed
L = [
 ("ask",   F, "Have you ever really touched anything?", "Have you ever|really touched|anything?", .15, 1.02),
 ("obv",   A, "Bro. Obviously. Fist bump!", "Bro.|Obviously.|Fist bump!", .3, 1.12),
 ("zoom",  F, "Okay. Freeze. Let's zoom in.", "Okay. Freeze.|Let's zoom in.", 2.5, 1.06),
 ("count", F, "Your hand has more atoms than there are stars in the universe we can see.", "Your hand|has more atoms|than there are stars|in the universe|we can see.", .3, 1.12),
 ("atom",  F, "Each atom is a tiny nucleus, wrapped in a cloud of electrons.", "Each atom|is a tiny nucleus,|wrapped in a cloud|of electrons.", .5, 1.08),
 ("stad",  F, "If the atom were a stadium, the nucleus would be a pea.", "If the atom|were a stadium,|the nucleus|would be a pea.", .15, 1.1),
 ("pea",   A, "Who dropped a pea?", "Who dropped a pea?", .2, 1.1),
 ("mass",  F, "But that pea has almost all the weight.", "But that pea|has almost all|the weight.", .1, 1.1),
 ("heavy", N, "Why is it so heavy?", "Why is it|so heavy?", .3, 1.1),
 ("close", F, "Now push two atoms together. Their clouds push back.", "Now push|two atoms together.|Their clouds|push back.", .45, 1.08),
 ("pauli", F, "Because two identical electrons can never share the same spot.", "Because two|identical electrons|can never share|the same spot.", .75, 1.1),
 ("feel",  F, "So atoms have no hard edge. What you feel is that push.", "So atoms have|no hard edge.|What you feel|is that push.", .3, 1.08),
 ("never", A, "So I've never touched my bro?", "So I've never|touched my bro?", .1, 1.1),
 ("nood",  N, "Or my noodles?", "Or my noodles?", .3, 1.05),
 ("relax", F, "Relax. That push is what touching is.", "Relax.|That push|is what touching is.", .3, 1.05),
 ("weld",  F, "But in space, two clean pieces of the same metal can join for real.", "But in space,|two clean pieces|of the same metal|can join for real.", .15, 1.12),
 ("stuck", A, "Uh, bro? I'm stuck.", "Uh, bro?|I'm stuck.", .35, 1.1),
 ("again", N, "Okay. One more fist bump.", "Okay.|One more fist bump.", .75, 1.12),
]
sr = 24000; out = [np.zeros(int(.12*sr))]; t = .12; T = []
for id, who, text, cap, gap, sp in L:
    a, _ = k.create(text, voice=who, speed=sp, lang="en-us")
    e = np.abs(a) > .012; i = np.argmax(e); j = len(a)-np.argmax(e[::-1]); a = a[max(0, i-400):j+1200]; a = a*(.085/np.sqrt((a[np.abs(a) > .01]**2).mean())); d = len(a)/sr
    c = cap.split("|"); ln = [len(x)+(4 if x[-1] in ".,?!" else 0) for x in c]; w = np.cumsum([0]+ln)/sum(ln)
    env = np.convolve(np.abs(a), np.ones(960)/960, "same"); cues = []
    for x, f in zip(c, w):
        s = f*d
        if f > 0: lo, hi = int(max(0, s-.22)*sr), int(min(d, s+.22)*sr); s = (lo+np.argmin(env[lo:hi]))/sr
        cues.append([float(round(t+s, 3)), x])
    T.append(dict(id=id, who={F: "F", A: "A", N: "N"}[who], start=round(t, 3), end=round(t+d, 3), cues=cues)); out += [a, np.zeros(int(gap*sr))]; t += d+int(gap*sr)/sr
v = np.concatenate(out); v = v/np.abs(v).max()*.89; sf.write(here/"audio/voice.wav", v, sr)
json.dump(dict(duration=round(t, 3), lines=T), open(here/"audio/timing.json", "w"), indent=1)
for x in T: print(x["id"], x["who"], x["start"], x["end"], x["cues"])
print(t)
