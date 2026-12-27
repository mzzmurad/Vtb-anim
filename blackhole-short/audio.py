"""Music + SFX, all synthesised here, mixed under the voice → out/mix.wav. Needs numpy, ffmpeg.
The music slows to a stop as the astronaut's wave slows (time dilation), then snaps back for "But for you?"."""
import json, pathlib, subprocess, wave, numpy as np
H = pathlib.Path(__file__).parent; SR = 44100; J = json.load(open(H/"audio/timing.json")); D = J["duration"]; N = int(D*SR)
L = {l["id"]: l for l in J["lines"]}; at = lambda i, k=0: L[i]["cues"][k][0]; rnd = np.random.default_rng(4)
def filt(x, lo=0, hi=1e9, o=2):
    f = np.fft.rfftfreq(len(x), 1/SR); g = 1/np.sqrt(1+(f/hi)**(2*o))
    if lo: g = g*(1-1/np.sqrt(1+(f/lo)**(2*o)))
    return np.fft.irfft(np.fft.rfft(x)*g, len(x))
def put(b, x, t, g=1):
    i = int(t*SR)
    if 0 <= i < len(b): x = x[:len(b)-i]; b[i:i+len(x)] += x*g
tt = lambda d: np.arange(int(d*SR))/SR
def sweep(f0, f1, d): t = tt(d); return np.sin(2*np.pi*np.cumsum(f0*(f1/f0)**(t/d))/SR)
noise = lambda d: rnd.standard_normal(int(d*SR))
# ---- loop layers in "tape time"
B = 60/168; BAR = 4*B; LEN = D+3; M = int(LEN*SR); z = lambda: np.zeros(M)
t = tt(.3); kick = np.sin(2*np.pi*(48*t+9*(1-np.exp(-t*32))))*np.exp(-t*13)
t = tt(.22); snare = filt(noise(.22), 900, 9000)*np.exp(-t*21)*.8+np.sin(2*np.pi*195*t)*np.exp(-t*26)*.7
t = tt(.07); hat = filt(noise(.07), 7500)*np.exp(-t*70)
dr, ba, ch, ar = z(), z(), z(), z()
def ep(m, d):
    t = tt(d); f = 440*2**((m-69)/12); return np.sin(2*np.pi*f*t+1.5*np.exp(-t*5)*np.sin(2*np.pi*f*2*t)+.35*np.exp(-t*18)*np.sin(2*np.pi*f*14*t))*np.exp(-t*1.5)*np.minimum(1, t*300)
CH = [([53, 57, 60, 64, 67], 29), ([52, 55, 59, 62, 66], 28), ([57, 60, 64, 67, 71], 33), ([55, 59, 62, 64, 69], 31)]
for b in range(int(LEN/BAR)+1):
    o = b*BAR; c, r = CH[b % 4]
    for k in ([0, 2.5] if b % 2 == 0 else [0, 1.5, 2.5]): put(dr, kick, o+k*B, .95)
    for k in (1, 3): put(dr, snare, o+k*B, .75)
    for k in ([1.75, 2.25] if b % 2 else [2.25, 3.75]): put(dr, snare, o+k*B, .2)
    for k in range(8): put(dr, hat, o+k*B/2+(.012 if k % 2 else 0), .34 if k % 2 else .2)
    for x in (0, 1.5): [put(ch, ep(m, 1.5), o+x*B+i*.007, .1 if x else .13) for i, m in enumerate(c)]
    for k, dd, up in ((0, 1.4, 0), (1.5, .9, 0), (2.5, 1.4, 12 if b % 4 == 3 else 7 if b % 2 else 0)):
        t = tt(dd*B); f = 440*2**((r+12+up-69)/12); put(ba, np.tanh(1.8*(np.sin(2*np.pi*f*t)+.3*np.sin(4*np.pi*f*t+np.sin(2*np.pi*3*t))))*np.minimum(1, t*200)*np.minimum(1, (dd*B-t)*60), o+k*B, .34)
    for k in range(16):
        m = c[(k*3+b) % 5]+12+(12 if k % 4 == 3 else 0); t = tt(.16); f = 440*2**((m-69)/12); put(ar, np.sign(np.sin(2*np.pi*f*t))*np.exp(-t*24), o+k*B/4, .05)
for k in (3, 6): ar[int(k*B/4*SR):] += .4*ar[:-int(k*B/4*SR)]
ar = filt(ar, 300, 5200); sn = lambda x: np.interp(m_t, np.arange(M)/SR, x)
# ---- tape speed and layer automation in film time
T = np.arange(N)/SR; key = lambda p: np.interp(T, *zip(*p))
w1, fade, drop, edge = at("wave", 1), at("red", 3)+.5, L["foryou"]["start"]-.1, at("foryou", 2)+.25
speed = key([(0, 1), (w1, 1), (at("why"), .62), (at("red"), .42), (fade, .12), (drop-.02, .12), (drop, 1), (D, 1)]); m_t = np.cumsum(speed)/SR
i = int(drop*SR); m_t[i:] += np.ceil(m_t[i]/(4*BAR))*4*BAR-m_t[i] if np.ceil(m_t[i]/(4*BAR))*4*BAR+D-drop < LEN else np.ceil(m_t[i]/BAR)*BAR-m_t[i]
mi, sp, nm, fr = at("minute"), at("spag"), at("name"), at("friend")
gd = key([(0, .9), (w1, .9), (fade, .3), (fade+.3, 0), (drop, 0), (drop+.01, 1), (edge, 1), (edge+.02, 0), (edge+.8, 0), (at("noexit"), .75), (mi-.1, .75), (mi, 0), (sp+.9, 0), (at("spag", 2)-.02, .2), (at("spag", 2), 1), (at("name", 2)+.9, 1), (fr-.5, 0), (at("friend", 2), 0), (at("friend", 2)+.05, .7), (D, .9)])
gb = key([(0, 1), (fade, .5), (fade+.4, 0), (drop, 0), (drop+.01, 1), (edge, 1), (edge+.05, .3), (at("noexit"), 1), (mi-.1, 1), (mi, .15), (sp+.9, .3), (at("spag", 2), 1), (nm+2.6, 1), (fr-.4, 0), (at("friend", 2), .6), (D, 1)])
gc = key([(0, 1), (fade+.6, .6), (drop-.1, .25), (drop, 1), (mi, .7), (sp, .5), (at("spag", 2), 1), (D, 1)]); ga = key([(0, 0), (at("sgr"), 0), (at("suns"), .9), (w1, .8), (at("red"), .2), (fade, 0), (drop, 0), (edge+.4, 0), (at("noexit"), 1), (mi, .5), (at("spag", 2), .8), (fr-.3, 0), (D, 0)])
mus = sn(dr)*gd*.62+sn(ba)*gb*.62+sn(ch)*gc*.8+sn(ar)*ga*.9
mus = np.round(mus*90)/90                                # a little console-era grit
q = tt(1.4); L_, R_ = [np.fft.irfft(np.fft.rfft(filt(sn(ch)*gc+sn(ar)*ga, 250), 2*N)*np.fft.rfft(filt(noise(1.4), 200, 6000)*np.exp(-q*4.2), 2*N))[:N]*.011 for _ in "ab"]
# ---- sound effects
fx = np.zeros(N)
def whoosh(d=.35, a=600, b=5000): x = noise(d); u = tt(d)/d; return (filt(x, a, a*3)*(1-u)+filt(x, b*.4, b)*u)*np.sin(np.pi*u)**2
def blip(f, d=.07): u = tt(d); return np.sign(np.sin(2*np.pi*f*u))*np.exp(-u*38)
def boom(d=1.6): u = tt(d); return np.sin(2*np.pi*(34*u+7*(1-np.exp(-u*9))))*np.exp(-u*2.8)+filt(noise(d), 0, 300)*np.exp(-u*6)
for x in (at("hook", 2)-.05, L["sgr"]["start"]-.12, L["jump"]["start"]-.1, at("jump", 1)-.05, L["why"]["start"]-.1, L["noexit"]["start"]-.12, L["name"]["start"]-.1): put(fx, whoosh(.3), x-.15, .5)
put(fx, boom(), .02, .5); put(fx, boom(), at("sgr", 1)-.04, .6)
s0 = L["suns"]["start"]
for k in range(34): put(fx, blip(420*2**(k/14)), s0+.05+k*.056, .085)
put(fx, boom(1.2), s0+1.95, .7); put(fx, sweep(260, 900, .45)*np.hanning(int(.45*SR)), at("jump")+.1, .22); put(fx, whoosh(.8, 300, 3500), at("jump")+.1, .6)
for k, (f, st) in enumerate(((1300, .19), (1100, .42), (900, 1.0), (700, 2.4))):      # near clocks tick slowly
    x = L["why"]["start"]+.1+k*.12
    while x < L["red"]["start"]-.15: put(fx, blip(f, .03), x, .1); x += st
r0 = L["red"]["start"]; d = L["never"]["start"]-r0-.1; put(fx, filt(sweep(880, 42, d), 0, 2500)*np.interp(np.arange(int(d*SR))/int(d*SR), [0, .1, .75, 1], [0, 1, .8, 0]), r0, .15)   # the redshift, as sound
put(fx, whoosh(.6, 400, 7000), drop-.42, .8); put(fx, boom(2), edge, .85); put(fx, np.round(noise(.16)*2)/2*np.hanning(int(.16*SR)), edge-.12, .12)
for k in range(11): put(fx, blip(500+60*k, .05), at("noexit", 2)+.2+k*.035, .13)
put(fx, sweep(420, 70, .5)*np.exp(-tt(.5)*3), at("noexit", 4), .3)
for x in (0, .7, 1.4): put(fx, np.sin(2*np.pi*1760*tt(.09))*np.exp(-tt(.09)*20), mi+x-.05, .2)
for k in range(9): put(fx, blip(1500, .04), sp+k*(at("spag", 2)-sp-.1)/9*(1.25-.028*k), .13)
for a, b, f0, f1 in ((at("spag", 2), 1.9, 130, 420), (at("spag", 4), 1.2, 190, 760)):
    u = tt(b); ph = 2*np.pi*np.cumsum(f0*(f1/f0)**(u/b)*(1+.07*np.sin(2*np.pi*11*u)))/SR; put(fx, filt(np.tanh(2.5*np.sin(ph)), 100, 1800)*np.sin(np.pi*u/b)**.5, a, .11)
put(fx, boom(1), at("spag", 5), .6); put(fx, boom(1), at("name", 2), .5); g0 = L["name"]["end"]+.05; put(fx, sweep(1100, 60, .6)*np.hanning(int(.6*SR)), g0, .3)
for k in (0, 1.35):                                       # slurp
    if fr+k < at("friend", 2)-.1: d = .5; u = tt(d); put(fx, filt(noise(d), 900, 3800)*(.6+.4*np.sin(2*np.pi*31*u))*np.interp(u/d, [0, .2, .85, 1], [0, .6, 1, 0]), fr+k+.22-.1, .3)
put(fx, whoosh(.5, 400, 6000), D-.5, .6)
# ---- voice, ducking, master
w = wave.open(str(H/"audio/voice.wav")); v = np.frombuffer(w.readframes(-1), np.int16)/32768; v = np.interp(T, np.arange(len(v))/w.getframerate(), v, right=0); v = filt(v, 85)
k = int(.12*SR); e = np.convolve(np.abs(v), np.ones(k)/k, "same") if N < 1 else np.diff(np.concatenate([[0]*(k+1), np.cumsum(np.abs(v))]))[:0]
cs = np.concatenate([[0], np.cumsum(np.abs(v))]); lo, hi = np.clip(np.arange(N)-k, 0, N), np.clip(np.arange(N)+k, 0, N); e = (cs[hi]-cs[lo])/(2*k); du = 1-.52*np.clip(e/.05, 0, 1)
end = np.minimum(1, (D-T)/.03)
mix = np.stack([((mus+c)*.33*du+fx*.46*(.55+.45*du)+v*1.0)*end for c in (L_, R_)], 1); mix = np.tanh(mix*1.05)
(H/"out").mkdir(exist_ok=True); raw = H/"out/raw.wav"; o = wave.open(str(raw), "wb"); o.setnchannels(2); o.setsampwidth(2); o.setframerate(SR); o.writeframes((np.clip(mix, -1, 1)*32000).astype(np.int16).tobytes()); o.close()
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", raw, "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", "48000", H/"out/mix.wav"], check=True); raw.unlink()
rms = lambda x: 20*np.log10(np.sqrt((x**2).mean())+1e-9)
for l in J["lines"]:
    a, b = int(l["start"]*SR), int(l["end"]*SR); print(l["id"], "voice %.1f dB, bed %.1f dB" % (rms(v[a:b]), rms((mus*.33*du+fx*.46*(.55+.45*du))[a:b])))
