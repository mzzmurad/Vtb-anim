"""Cuts the recorded takes (audio/takes/*.wav) into lines → audio/voice.wav + audio/timing.json. Needs numpy, soundfile, faster-whisper, ffmpeg with rubberband."""
import json, pathlib, subprocess, difflib, re, numpy as np, soundfile as sf
from faster_whisper import WhisperModel
H = pathlib.Path(__file__).parent; SR = 24000; C = json.load(open(H/"audio/takes/choice.json"))
# id, who, caption chunks, pause after, speed (F = narrator, A = astronaut, N = noodle bro)
L = [
 ("ask",   "F", "What if you took|your helmet off|in space?", .15, 1),
 ("dont",  "N", "Bro...|Don't!", .12, 1),
 ("watch", "A", "Bro...|Watch this!", .85, 1),
 ("expl",  "F", "Okay, first,|you would not explode.", .15, 1),
 ("swell", "F", "You'd swell up,|maybe to twice|your size.|But your skin|is stretchy|and strong.", .22, 1),
 ("frz",   "F", "And you would not|freeze instantly.|Space works like|a giant thermos.|Heat leaves slowly.", .25, 1),
 ("boil",  "F", "But with no|air pressure,|water boils at|body temperature.|Even the spit|on your tongue.", .25, 1),
 ("hold",  "F", "And never, ever hold|your breath.|The air inside|would expand|and hurt your lungs.", .75, 1),
 ("what",  "N", "What?!|I can't hear you!", .1, 1),
 ("sound", "F", "No air...|no sound.", .28, 1),
 ("sec",   "F", "You'd have about|10 to 15 seconds|before you|pass out.", .5, 1),
 ("save",  "N", "Oh no no no!|Hold on, bro!", .25, 1),
 ("nine",  "F", "But get back to air|within about|90 seconds,|and you|could survive!", .28, 1),
 ("real",  "F", "And it really happened.|In 1966,|a NASA suit tester|lost pressure.|He passed out...|and lived!", .28, 1),
 ("weird", "A", "My tongue|feels... weird.", .1, 1),
 ("eat",   "N", "Dude.|Just eat your noodles.", .22, 1),
 ("again", "A", "One more time?", .1, 1),
 ("no",    "N", "Bro! No!", .7, 1),
]
W = WhisperModel("tiny.en", device="cpu", compute_type="int8", cpu_threads=4)
norm = lambda s: re.sub(r"[^a-z0-9']", "", s.lower())
def load(f, sp=1.0):
    r = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(f), "-af", f"rubberband=tempo={sp}:formant=preserved,highpass=f=70", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True)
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
def tight(a, mx=.16):     # trim the ends, shorten long silences inside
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
F = [l for l in L if l[1] == "F"]; nar = load(H/"audio/takes/narrator.wav", C["narrator"]); got = words(nar); want = [norm(w) for l in F for w in l[2].replace("|", " ").split()]; st, en = align(want, got); e = env(nar, 960); clip = {}; k = 0
cutp = [0]
for l in F[:-1]:
    k += len(l[2].replace("|", " ").split()); lo, hi = int((en[k-1]-.12)*SR), int((st[k]+.12)*SR); hi = max(hi, lo+10); cutp.append(lo+int(np.argmin(e[lo:hi])))
cutp.append(len(nar))
for l, a, b in zip(F, cutp, cutp[1:]): clip[l[0]] = nar[a:b]
for l in L:
    if l[1] != "F": clip[l[0]] = load(H/f"audio/takes/{l[0]}.wav", C.get(l[0], 1.0))
out = [np.zeros(int(.12*SR))]; t = .12; T = []
for id, who, cap, gap, _ in L:
    a = tight(clip[id]); a = a*(.09/np.sqrt((a[env(a) > .1*env(a).max()]**2).mean())); a = np.tanh(a*1.6)/1.6; d = len(a)/SR; ch = cap.split("|"); ws = [norm(w) for w in cap.replace("|", " ").split()]; r = align(ws, words(np.concatenate([a, np.zeros(SR//2)]))); n = np.cumsum([0]+[len(c.split()) for c in ch])[:-1]
    ln = np.cumsum([0]+[len(x)+3 for x in ch])/sum(len(x)+3 for x in ch); cues = [0.0]
    for i in range(1, len(ch)): s = r[0][n[i]] if r else ln[i]*d; cues.append(float(np.clip(s, cues[-1]+.12, max(cues[-1]+.12, d-.15*(len(ch)-i)))))
    T.append(dict(id=id, who=who, start=round(t, 3), end=round(t+d, 3), cues=[[round(t+c, 3), x] for c, x in zip(cues, ch)])); out += [a, np.zeros(int(gap*SR))]; t += d+int(gap*SR)/SR
v = np.concatenate(out); v = v/np.abs(v).max()*.89; sf.write(H/"audio/voice.wav", v, SR); json.dump(dict(duration=round(t, 3), lines=T), open(H/"audio/timing.json", "w"), indent=1)
for x in T: print(x["id"], x["who"], x["start"], round(x["end"]-x["start"], 2), [(round(c[0]-x["start"], 2), c[1]) for c in x["cues"]])
print("total", t)
