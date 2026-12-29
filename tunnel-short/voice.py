"""Trims the recorded takes (audio/takes/*.wav) into lines → audio/voice.wav + audio/timing.json. Needs numpy, soundfile, faster-whisper, ffmpeg."""
import json, pathlib, subprocess, difflib, re, numpy as np, soundfile as sf
from faster_whisper import WhisperModel
H = pathlib.Path(__file__).parent; SR = 24000
# id, who, caption chunks, pause after (F = narrator, A = astronaut, N = noodle bro)
L = [
 ("ask",   "F", "What if|you fell|through|the Earth?", .14),
 ("dug",   "A", "Bro!|Look at this|giant hole!", .1),
 ("how",   "N", "Bro,|how deep?", .16),
 ("kola",  "F", "The deepest hole|ever dug|is only|twelve kilometers.|Earth's center|is five hundred times|deeper!", .16),
 ("fall",  "F", "So let's cheat!|Jump in,|and you're weightless|the whole way!", .14),
 ("nood",  "N", "My noodles|are floating!", .16),
 ("speed", "F", "You'd fall faster|and faster,|up to ten times|the speed of|a rifle bullet!", .14),
 ("wall",  "F", "But the Earth spins,|so you'd smash|into the wall!", .4),
 ("pole",  "F", "That's why we dug|from pole to pole!", .14),
 ("air",   "F", "And you'd need|no air,|or you'd get stuck|in the middle!", .2),
 ("hot",   "F", "It's hot, too!|Earth's core|is as hot as|the surface|of the Sun!", .12),
 ("press", "F", "And the pressure|is over|three million times|higher than up here!", .14),
 ("boil",  "A", "Bro!|The noodles|are cooking!", .2),
 ("zero",  "F", "At the exact center,|gravity pulls you|every way at once,|so it cancels out!", .25),
 ("stopq", "N", "So do we stop?", .12),
 ("nope",  "F", "Nope!|You're going|way too fast!", .14),
 ("up",    "F", "You fly past,|slow down,|and pop out|the other side,|after just|thirty eight minutes!", .2),
 ("made",  "A", "Bro!|We made it!", .14),
 ("grab",  "F", "Now grab the edge,|or you'll fall|all the way back...|forever!", .14),
 ("hands", "N", "I'm holding|noodles!", 1.5),
]
W = WhisperModel("tiny.en", device="cpu", compute_type="int8", cpu_threads=4)
norm = lambda s: re.sub(r"[^a-z0-9']", "", s.lower())
def load(f):       # the takes are already spoken fast, so no speed-up here
    r = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(f), "-af", "highpass=f=70", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True)
    return np.frombuffer(r.stdout, np.float32).astype(float)
def words(a):
    b = np.interp(np.arange(0, len(a), SR/16000), np.arange(len(a)), a).astype(np.float32)
    return [(w.start, w.end, norm(w.word)) for s in W.transcribe(b, beam_size=5, word_timestamps=True, condition_on_previous_text=False)[0] for w in s.words if norm(w.word)]
def align(want, got):     # time of every wanted word; gaps are filled in between
    st, en = [None]*len(want), [None]*len(want)
    for a, b, n in difflib.SequenceMatcher(None, want, [g[2] for g in got], autojunk=False).get_matching_blocks():
        for k in range(n): st[a+k], en[a+k] = got[b+k][0], got[b+k][1]
    kn = [i for i, x in enumerate(st) if x is not None]
    if not kn: return None
    return [float(np.interp(i, kn, [st[k] for k in kn])) for i in range(len(st))], [float(np.interp(i, kn, [en[k] for k in kn])) for i in range(len(st))]
def env(a, n=480): return np.sqrt(np.convolve(a*a, np.ones(n)/n, "same"))
def tight(a, mx=.2):     # trim the ends, shorten long silences inside
    e = env(a); on = e > .025*e.max(); i, j = np.argmax(on), len(a)-np.argmax(on[::-1]); lo, hi = max(0, i-int(.06*SR)), min(len(a), j+int(.13*SR)); keep = np.ones(len(a), bool); keep[:lo] = keep[hi:] = False
    k = lo
    while k < hi:
        if on[k]: k += 1; continue
        m = k
        while m < hi and not on[m]: m += 1
        if m-k > mx*SR and m < hi and k > lo+int(.04*SR): keep[k+int(mx*.6*SR):m-int(mx*.4*SR)] = False
        k = m
    b = a.copy(); ed = np.flatnonzero(np.diff(keep.astype(int))); f = int(.006*SR)
    for x in ed:           # tiny fades so cuts never click
        if keep[x]: b[max(0, x-f+1):x+1] *= np.linspace(1, 0, len(b[max(0, x-f+1):x+1]))
        else: b[x+1:x+1+f] *= np.linspace(0, 1, len(b[x+1:x+1+f]))
    return b[keep]
clip = {l[0]: load(H/f"audio/takes/{l[0]}.wav") for l in L}
out = [np.zeros(int(.12*SR))]; t = .12; T = []
for id, who, cap, gap in L:
    a = tight(clip[id]); a = a*((.09 if who == "F" else .105)/np.sqrt((a[env(a) > .1*env(a).max()]**2).mean())); a = np.tanh(a*1.6)/1.6; d = len(a)/SR; ch = cap.split("|"); ws = [norm(w) for w in cap.replace("|", " ").split()]; r = align(ws, words(np.concatenate([a, np.zeros(SR//2)]))); n = np.cumsum([0]+[len(c.split()) for c in ch])[:-1]
    ln = np.cumsum([0]+[len(x)+3 for x in ch])/sum(len(x)+3 for x in ch); cues = [0.0]
    for i in range(1, len(ch)): s = r[0][n[i]] if r else ln[i]*d; cues.append(float(np.clip(s, cues[-1]+.12, max(cues[-1]+.12, d-.15*(len(ch)-i)))))
    T.append(dict(id=id, who=who, start=round(t, 3), end=round(t+d, 3), cues=[[round(t+c, 3), x] for c, x in zip(cues, ch)])); out += [a, np.zeros(int(gap*SR))]; t += d+int(gap*SR)/SR
v = np.concatenate(out); v = v/np.abs(v).max()*.89; sf.write(H/"audio/voice.wav", v, SR); json.dump(dict(duration=round(t, 3), lines=T), open(H/"audio/timing.json", "w"), indent=1)
for x in T: print(x["id"], x["who"], x["start"], round(x["end"]-x["start"], 2), [(round(c[0]-x["start"], 2), c[1]) for c in x["cues"]])
print("total", t)
