"""Music + SFX, all synthesised here, mixed under the voices → out/mix.wav. Needs numpy, ffmpeg.
The music stops dead when Earth does."""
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
B = 60/174; BAR = 4*B; LEN = D+3; M = int(LEN*SR); z = lambda: np.zeros(M)
t = tt(.3); kick = np.sin(2*np.pi*(48*t+9*(1-np.exp(-t*32))))*np.exp(-t*13)
t = tt(.22); snare = filt(noise(.22), 900, 9000)*np.exp(-t*21)*.8+np.sin(2*np.pi*195*t)*np.exp(-t*26)*.7
t = tt(.07); hat = filt(noise(.07), 7500)*np.exp(-t*70)
dr, ba, ch, ar = z(), z(), z(), z()
def ep(m, d):
    t = tt(d); f = 440*2**((m-69)/12); return np.sin(2*np.pi*f*t+1.5*np.exp(-t*5)*np.sin(2*np.pi*f*2*t)+.35*np.exp(-t*18)*np.sin(2*np.pi*f*14*t))*np.exp(-t*1.5)*np.minimum(1, t*300)
CH = [([58, 62, 65, 69, 72], 34), ([60, 64, 67, 70, 74], 36), ([57, 60, 64, 67, 72], 33), ([62, 65, 69, 72, 76], 38)]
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
# ---- the music is Earth: it stops dead with the planet, and again at the second click
T = np.arange(N)/SR; key = lambda p: np.interp(T, *zip(*p))
S = lambda i: L[i]["start"]; E = lambda i: L[i]["end"]
press, stop, press2 = E("what")+.22, S("you")+.12, E("no")+.22
fly, close, camp, day, back = S("fly")-.1, S("did")-.05, at("pole", 3)-.06, S("day")-.15, press2+.28
speed = key([(0, 1), (stop-.02, 1), (stop+.3, .02), (fly-.01, .02), (fly, 1), (press2, 1), (press2+.25, .02), (back-.01, .02), (back, 1.0), (D, 1)]); m_t = np.cumsum(speed)/SR
for x in (fly, back): i = int(x*SR); m_t[i:] += np.ceil(m_t[i]/BAR)*BAR-m_t[i]
gd = key([(0, .8), (S("dont")-.1, .8), (S("dont")-.09, 0), (S("what")-.08, 0), (S("spin")-.1, 0), (S("spin")-.09, 1), (stop, 1), (stop+.3, 0), (fly-.01, 0), (fly, .8), (close, .8), (close+.02, 0), (day-.01, 0), (day, .75), (S("sea")-.1, .75), (S("sea"), .9), (S("real")-.12, .9), (S("real")-.1, 0), (S("ms")-.05, 0), (S("ms"), .55), (S("on")-.1, .55), (S("on")-.09, 0), (back-.01, 0), (back, 1), (D, 1)])
gb = key([(0, 1), (S("dont")-.1, 1), (S("dont")-.05, .3), (S("spin")-.1, .3), (S("spin")-.05, 1), (stop+.3, .6), (fly, 1), (close, 1), (close+.05, 0), (camp, 0), (camp+.05, .6), (day, 1), (S("real")-.1, 1), (S("real"), .4), (S("on"), .5), (press2, .3), (back, 1), (D, 1)])
gc = key([(0, 1), (S("dont"), .5), (S("spin"), 1), (close, 1), (close+.05, .35), (camp, .9), (D, 1)]); ga = key([(0, .5), (S("spin")-.1, 0), (S("spin"), 1), (stop, 1), (fly, .4), (close, .4), (close+.05, 0), (camp, .3), (day, 1), (S("real"), .2), (D, .5)])
mus = np.round((sn(dr)*gd*.62+sn(ba)*gb*.6+sn(ch)*gc*.8+sn(ar)*ga*.9)*90)/90
q = tt(1.4); L_, R_ = [np.fft.irfft(np.fft.rfft(filt(sn(ch)*gc+sn(ar)*ga, 250), 2*N)*np.fft.rfft(filt(noise(1.4), 200, 6000)*np.exp(-q*4.2), 2*N))[:N]*.011 for _ in "ab"]
# ---- sound effects
fx = np.zeros(N)
def whoosh(d=.35, a=600, b=5000): x = noise(d); u = tt(d)/d; return (filt(x, a, a*3)*(1-u)+filt(x, b*.4, b)*u)*np.sin(np.pi*u)**2
def blip(f, d=.07): u = tt(d); return np.sign(np.sin(2*np.pi*f*u))*np.exp(-u*38)
def boom(d=1.6): u = tt(d); return np.sin(2*np.pi*(34*u+7*(1-np.exp(-u*9))))*np.exp(-u*2.8)+filt(noise(d), 0, 300)*np.exp(-u*6)
def click(): return np.concatenate([filt(noise(.03), 1200, 9000)*np.exp(-tt(.03)*150)*1.4+np.sin(2*np.pi*210*tt(.03)), np.zeros(int(.05*SR)), filt(noise(.03), 2000, 9000)*np.exp(-tt(.03)*200)*.7])
def moo(d=.9, f=150, up=1.35):   # buzzy source through two moving formants
    u = tt(d)/d; p = f*(1+(up-1)*np.sin(np.pi*u**.8))*(1+.012*np.sin(2*np.pi*6*u*d)); ph = np.cumsum(p)/SR; x = 2*(ph % 1)-1; m = np.clip((u-.12)/.25, 0, 1)
    return (filt(x, 120, 420)*1.1+filt(x, 480, 950)*m*1.2)*np.interp(u, [0, .12, .8, 1], [0, .7, 1, 0])
def wind(d): u = tt(d); x = noise(d); return (filt(x, 250, 900)*(.7+.3*np.sin(2*np.pi*.9*u))+filt(x, 1200, 3200)*.5*(.5+.5*np.sin(2*np.pi*1.7*u+1)))*np.minimum(1, u*8)*np.minimum(1, (d-u)*8)
squeak = lambda: sweep(900, 1500, .09)*np.hanning(int(.09*SR))
for x in (S("dont")-.1, S("spin")-.1, at("wind", 2)-.06, at("day", 2)-.06, at("day", 3)-.06, S("sea")-.1, camp): put(fx, whoosh(.3), x-.15, .5)
put(fx, boom(), .02, .5); put(fx, filt(noise(.1), 900, 4000)*.6, S("dont")-.1, .35)          # radio crackle
for p in (press, press2): put(fx, click(), p-.02, .9); put(fx, boom(1.2), p, .6)
s0 = S("spin")-.1
for k in range(30): put(fx, blip(260*2**(k/13), .04), s0+k*.052, .035)
u = tt(.7); put(fx, sweep(1500, 240, .7)*np.sign(np.sin(2*np.pi*46*u))*np.exp(-u*3.5), stop-.05, .16); put(fx, boom(2), stop, .7)   # brakes + thud
y = at("you", 1)-.06; put(fx, whoosh(1.0, 300, 6000), E("you")-.25, .8); put(fx, moo(.7, 170, 1.5), E("you")+.02, .45)
put(fx, wind(close-fly), fly, .13); put(fx, boom(1.4), at("fly", 2)-.05, .5); put(fx, boom(1.4), at("fly", 2)+.08, .3); put(fx, moo(.55, 190, 1.3), E("fly")-.02, .4)
put(fx, wind(1.9), at("wind")-.1, .12); put(fx, squeak(), at("wind", 1)+.55, .5); put(fx, squeak(), at("wind", 1)+.67, .4)
g = at("wind", 2)-.06; d = close-g-.8; put(fx, filt(noise(d), 40, 700)*np.interp(tt(d)/d, [0, .7, 1], [.3, 1, 0]), g, .3); put(fx, moo(.7, 140, 1.25), E("wind")-.05, .45)
put(fx, wind(day-close), close, .05)                              # quiet polar breeze
def slurp(x, d=.4): u = tt(d); put(fx, filt(noise(d), 900, 3800)*(.6+.4*np.sin(2*np.pi*31*u))*np.interp(u/d, [0, .2, .85, 1], [0, .6, 1, 0]), x, .28)
slurp(E("did")-.02, .3)
h = E("pole")+.02; put(fx, sweep(1900, 300, .5)*np.hanning(int(.5*SR))**.5, h-.5, .13); put(fx, boom(.8), h, .8); put(fx, filt(noise(.3), 300, 4000)*np.exp(-tt(.3)*14), h, .6)
for k, f in enumerate((880, 1109, 1319)): put(fx, np.sin(2*np.pi*f*tt(.5))*np.exp(-tt(.5)*7), at("day", 2)+k*.07, .13)
for k in range(9): put(fx, filt(noise(.03), 1500, 6000)*np.exp(-tt(.03)*120), at("day", 3)+.25+k*.09+(k % 2)*.02, .3)      # chattering teeth
w0 = at("sea", 1); put(fx, filt(noise(2.4), 60, 900)*np.hanning(int(2.4*SR)), w0-.2, .45); put(fx, boom(1.4), at("sea", 3), .6)
put(fx, sweep(420, 160, .3)*np.exp(-tt(.3)*4), at("ms"), .2)
for k in (0, .09, .18): put(fx, blip(1400, .04), at("ms", 1)+k, .1)
put(fx, whoosh(1.3, 300, 6000), back-.1, 1.0); put(fx, moo(1.15, 165, 1.6), back+.32, .8)
# ---- voice, ducking, master
w = wave.open(str(H/"audio/voice.wav")); v = np.frombuffer(w.readframes(-1), np.int16)/32768; v = np.interp(T, np.arange(len(v))/w.getframerate(), v, right=0); v = filt(v, 85)
k = int(.12*SR); e = np.convolve(np.abs(v), np.ones(k)/k, "same") if N < 1 else np.diff(np.concatenate([[0]*(k+1), np.cumsum(np.abs(v))]))[:0]
cs = np.concatenate([[0], np.cumsum(np.abs(v))]); lo, hi = np.clip(np.arange(N)-k, 0, N), np.clip(np.arange(N)+k, 0, N); e = (cs[hi]-cs[lo])/(2*k); du = 1-.52*np.clip(e/.05, 0, 1)
end = np.minimum(1, (D-T)/.03)
mix = np.stack([((mus+c)*.33*du+fx*.46*(.2+.8*du)+v*1.0)*end for c in (L_, R_)], 1); mix = np.tanh(mix*1.05)
(H/"out").mkdir(exist_ok=True); raw = H/"out/raw.wav"; o = wave.open(str(raw), "wb"); o.setnchannels(2); o.setsampwidth(2); o.setframerate(SR); o.writeframes((np.clip(mix, -1, 1)*32000).astype(np.int16).tobytes()); o.close()
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", raw, "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", "48000", H/"out/mix.wav"], check=True); raw.unlink()
rms = lambda x: 20*np.log10(np.sqrt((x**2).mean())+1e-9)
for l in J["lines"]:
    a, b = int(l["start"]*SR), int(l["end"]*SR); print(l["id"], "voice %.1f dB, bed %.1f dB" % (rms(v[a:b]), rms((mus*.33*du+fx*.46*(.2+.8*du))[a:b])))
