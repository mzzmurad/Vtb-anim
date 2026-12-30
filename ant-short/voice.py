"""Trims the recorded takes (audio/takes/*.wav) into lines → audio/voice.wav + audio/timing.json. Needs numpy, soundfile, faster-whisper, ffmpeg."""
import json, pathlib, subprocess, difflib, re, numpy as np, soundfile as sf
from faster_whisper import WhisperModel
H = pathlib.Path(__file__).parent; SR = 24000
# id, who, caption chunks, pause after (F = narrator, A = astronaut, N = noodle bro)
L = [
 ("ask",   "F", "What if|you shrank|to the size|of an ant?", .14),
 ("ready", "N", "Bro,|the shrinking|machine|is ready!", .1),
 ("press", "A", "Press|the button!", 1.1),
 ("small", "F", "Boom!|You're now|three hundred|and forty times|smaller!", .16),
 ("tiny",  "A", "Bro!|We're tiny!", .12),
 ("cup",   "N", "Bro,|is that my|noodle cup?", .16),
 ("strong","F", "First,|the good news.|You'd be|super strong!|You could lift|three hundred times|your own weight!", .12),
 ("pea",   "A", "I'm lifting|a pea!", .16),
 ("why",   "F", "When you shrink,|your weight drops|way faster|than your strength!", .16),
 ("fall",  "F", "You could even|fall off|a skyscraper,|and land|at jogging speed!", .2),
 ("fine",  "N", "I'm fine!", .2),
 ("bad",   "F", "The bad news?|Water!|One drop|sticks to you|like glue!", .12),
 ("stuck", "A", "Bro!|It won't let go!", .16),
 ("wet",   "F", "If you get soaked,|the water on you|weighs twice|as much as you!", .16),
 ("walk",  "F", "But stay dry,|and you can|walk on it!", .12),
 ("soup",  "N", "I'm walking|on soup!", .18),
 ("cold",  "F", "You'd also lose|body heat so fast,|you'd have to|eat nonstop|to stay alive!", .12),
 ("shrew", "F", "Some tiny shrews|eat their|own weight|in food,|every day!", .12),
 ("best",  "N", "Best day|ever!", .18),
 ("voice", "F", "And don't|call for help.|Your voice|would be so high,|no human|could hear you!", .14),
 ("help",  "A", "Hey!|We're down here!", .16),
 ("hungry","F", "And that's|a problem,|when somebody|gets hungry!", .3),
 ("mine",  "N", "Those are|my noodles!", .1),
 ("run",   "A", "Bro,|run!", 1.6),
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
