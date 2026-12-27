"""Two-voice dialogue → audio/voice.wav + audio/timing.json (Kokoro-82M, Apache-2.0, runs locally).
usage: voice.py <kokoro-v1.0.onnx> <voices-v1.0.bin>"""
import sys, json, pathlib, numpy as np, soundfile as sf
from kokoro_onnx import Kokoro
here = pathlib.Path(__file__).parent; k = Kokoro(sys.argv[1], sys.argv[2])
A, N = "am_puck", "am_michael"      # A = astronaut (bad ideas), N = noodle bro (knows why they're bad)
# id, who, spoken, caption chunks, pause after, speed
L = [
 ("ask",   A, "What happens if Earth stops spinning?", "What happens|if Earth stops spinning?", .22, 1.05),
 ("dont",  N, "Bro. Do not press that button.", "Bro.|Do not press|that button.", .15, 1.12),
 ("what",  A, "What button?", "What button?", .75, 1.1),
 ("spin",  N, "Earth spins at sixteen hundred seventy kilometers an hour.", "Earth spins at|1,670 kilometers|an hour.", .2, 1.15),
 ("you",   N, "Earth just stopped. You didn't.", "Earth just stopped.|You didn't.", .45, 1.08),
 ("fly",   N, "At the equator, everything flies east. Faster than sound.", "At the equator,|everything flies east.|Faster than sound.", .3, 1.13),
 ("wind",  N, "The air keeps going too. And the oceans? Giant waves.", "The air|keeps going too.|And the oceans?|Giant waves.", .3, 1.12),
 ("stop",  A, "Make it stop!", "Make it stop!", .12, 1.1),
 ("did",   N, "It did stop. That's the problem.", "It did stop.|That's the problem.", .3, 1.08),
 ("pole",  N, "The safest place is the pole. It barely moves. That's why I'm here.", "The safest place|is the pole.|It barely moves.|That's why I'm here.", .55, 1.12),
 ("day",   N, "Now one day lasts a whole year. Six months of sun, six months of night.", "Now one day|lasts a whole year.|Six months of sun,|six months of night.", .25, 1.15),
 ("sea",   N, "And the oceans slide to the poles, leaving one giant continent around the middle.", "And the oceans|slide to the poles,|leaving one|giant continent|around the middle.", .3, 1.15),
 ("real",  A, "Wait. Could that really happen?", "Wait.|Could that|really happen?", .12, 1.15),
 ("ms",    N, "Nope. Earth is slowing down, but a day only gets two milliseconds longer every century.", "Nope.|Earth is slowing down,|but a day only gets|2 milliseconds longer|every century.", .3, 1.17),
 ("on",    A, "Okay, okay. I'll turn it back on.", "Okay, okay.|I'll turn it back on.", .1, 1.12),
 ("no",    N, "Bro, no! Wait!", "Bro, no!|Wait!", 2.0, 1.15),
]
sr = 24000; out = [np.zeros(int(.12*sr))]; t = .12; T = []
for id, who, text, cap, gap, sp in L:
    a, _ = k.create(text, voice=who, speed=sp, lang="en-us")
    e = np.abs(a) > .012; i = np.argmax(e); j = len(a)-np.argmax(e[::-1]); a = a[max(0, i-400):j+1200]; a = a*(.085/np.sqrt((a[np.abs(a) > .01]**2).mean())); d = len(a)/sr
    c = cap.split("|"); ln = [len(x)+(4 if x[-1] in ".,?!" else 0)+(14 if "1,670" in x else 0) for x in c]; w = np.cumsum([0]+ln)/sum(ln)
    env = np.convolve(np.abs(a), np.ones(960)/960, "same"); cues = []
    for x, f in zip(c, w):
        s = f*d
        if f > 0: lo, hi = int(max(0, s-.22)*sr), int(min(d, s+.22)*sr); s = (lo+np.argmin(env[lo:hi]))/sr
        cues.append([float(round(t+s, 3)), x])
    T.append(dict(id=id, who="A" if who == A else "N", start=round(t, 3), end=round(t+d, 3), cues=cues)); out += [a, np.zeros(int(gap*sr))]; t += d+int(gap*sr)/sr
v = np.concatenate(out); v = v/np.abs(v).max()*.89; sf.write(here/"audio/voice.wav", v, sr)
json.dump(dict(duration=round(t, 3), lines=T), open(here/"audio/timing.json", "w"), indent=1)
for x in T: print(x["id"], x["who"], x["start"], x["end"], x["cues"])
print(t)
