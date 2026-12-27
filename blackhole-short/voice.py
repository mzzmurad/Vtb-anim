"""Narration → audio/voice.wav + audio/timing.json (Kokoro-82M, Apache-2.0, runs locally).
usage: voice.py <kokoro-v1.0.onnx> <voices-v1.0.bin>"""
import sys, json, pathlib, numpy as np, soundfile as sf
from kokoro_onnx import Kokoro
here = pathlib.Path(__file__).parent
k = Kokoro(sys.argv[1], sys.argv[2])
# id, spoken text, caption chunks, pause after (s), speed
L = [
 ("hook",  "What happens if you fall into a black hole? Your best friend would never see you fall in.", "What happens|if you fall into a black hole?|Your best friend|would never see|you fall in.", .45, 1.08),
 ("sgr",   "This is Sagittarius A-star, the monster at the center of our galaxy.", "This is|Sagittarius A*,|the monster at|the center of our galaxy.", .2, 1.08),
 ("suns",  "Four million suns, packed into one dark ball.", "Four million suns,|packed into|one dark ball.", .35, 1.08),
 ("jump",  "So, you jump. And your friend watches from the ship.", "So, you jump.|And your friend|watches from the ship.", .3, 1.05),
 ("wave",  "You wave. But the closer you get, the slower your wave looks.", "You wave.|But the closer you get,|the slower|your wave looks.", .45, 1.0),
 ("why",   "Because gravity slows down time itself. The stronger the pull, the slower the clock.", "Because gravity|slows down time itself.|The stronger the pull,|the slower the clock.", .4, 1.08),
 ("red",   "Your light stretches. Redder, and redder, until you fade away.", "Your light stretches.|Redder,|and redder,|until you fade away.", .9, .95),
 ("never", "They never see you cross the edge.", "They never see you|cross the edge.", .6, 1.0),
 ("foryou","But for you? Nothing stops. You cross it, and you don't even feel it.", "But for you?|Nothing stops.|You cross it,|and you don't even feel it.", .4, 1.08),
 ("noexit","Now, there is no way out. The center isn't a place anymore. It's your future.", "Now, there is|no way out.|The center isn't|a place anymore.|It's your future.", .4, 1.05),
 ("minute","You have about one minute left. At most.", "You have about|one minute left.|At most.", .4, 1.05),
 ("spag",  "Then, in the last tenth of a second, gravity pulls your feet harder than your head. And you become spaghetti.", "Then, in the last|tenth of a second,|gravity pulls your feet|harder than your head.|And you become|spaghetti.", .4, 1.1),
 ("name",  "Yes, scientists really call it spaghettification.", "Yes, scientists|really call it|spaghettification.", .8, 1.03),
 ("friend","And your friend? Still at the window. Still waiting for you to finish that wave.", "And your friend?|Still at the window.|Still waiting for you|to finish that wave.", 1.3, 1.03),
]
sr = 24000; out = [np.zeros(int(.12*sr))]; t = .12; T = []
for id, text, cap, gap, sp in L:
    a, _ = k.create(text, voice="af_heart", speed=sp, lang="en-us")
    e = np.abs(a) > .012; i = np.argmax(e); j = len(a)-np.argmax(e[::-1])
    a = a[max(0, i-400):j+1200]; d = len(a)/sr
    # caption cues: share the line by letters, then snap to the nearest quiet spot
    c = cap.split("|"); w = np.cumsum([0]+[len(x)+(4 if x[-1] in ".,?" else 0) for x in c])/sum(len(x)+(4 if x[-1] in ".,?" else 0) for x in c)
    env = np.convolve(np.abs(a), np.ones(960)/960, "same"); cues = []
    for x, f in zip(c, w):
        s = f*d
        if f > 0:
            lo, hi = int(max(0, s-.22)*sr), int(min(d, s+.22)*sr); s = (lo+np.argmin(env[lo:hi]))/sr
        cues.append([float(round(t+s, 3)), x])
    T.append(dict(id=id, start=round(t,3), end=round(t+d,3), cues=cues))
    out += [a, np.zeros(int(gap*sr))]; t += d+int(gap*sr)/sr
v = np.concatenate(out); v = v/np.abs(v).max()*.89
sf.write(here/"audio/voice.wav", v, sr)
json.dump(dict(duration=round(t,3), lines=T), open(here/"audio/timing.json","w"), indent=1)
for x in T: print(x["id"], x["start"], x["end"], x["cues"])
print(t)
