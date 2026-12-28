"""Music + SFX, all synthesised here, mixed under the voices → out/mix.wav. Needs numpy, ffmpeg."""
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
B = 60/160; BAR = 4*B; LEN = D+3; M = int(LEN*SR); z = lambda: np.zeros(M)
t = tt(.3); kick = np.sin(2*np.pi*(48*t+9*(1-np.exp(-t*32))))*np.exp(-t*13)
t = tt(.22); snare = filt(noise(.22), 900, 9000)*np.exp(-t*21)*.8+np.sin(2*np.pi*195*t)*np.exp(-t*26)*.7
t = tt(.07); hat = filt(noise(.07), 7500)*np.exp(-t*70)
dr, ba, ch, ar = z(), z(), z(), z()
def ep(m, d):
    t = tt(d); f = 440*2**((m-69)/12); return np.sin(2*np.pi*f*t+1.5*np.exp(-t*5)*np.sin(2*np.pi*f*2*t)+.35*np.exp(-t*18)*np.sin(2*np.pi*f*14*t))*np.exp(-t*1.5)*np.minimum(1, t*300)
CH = [([56, 60, 63, 67, 70], 32), ([58, 62, 65, 68, 72], 34), ([55, 58, 62, 65, 70], 31), ([60, 63, 67, 70, 74], 36)]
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
# ---- music freezes with the fist bump, drops back in on the hand of atoms
T = np.arange(N)/SR; key = lambda p: np.interp(T, *zip(*p))
S = lambda i: L[i]["start"]; E = lambda i: L[i]["end"]
frz, hand, atom, pea, close, pauli, feel, never, relax, weld, stuck, again = E("obv")-.28, S("count")-.12, S("atom")-.12, S("pea")-.08, S("close")-.12, S("pauli")-.14, S("feel")-.14, S("never")-.12, S("relax")-.12, S("weld")-.14, S("stuck")-.1, S("again")-.14
tun = S("zoom")+1.35; hit = at("close", 2); tk = at("pauli", 2)+.12; bmp = at("feel", 3); join = at("weld", 3); boom_t = E("again")+.1
speed = key([(0, 1), (frz, 1), (frz+.3, .02), (hand-.01, .02), (hand, 1), (D, 1)]); m_t = np.cumsum(speed)/SR
i = int(hand*SR); m_t[i:] += np.ceil(m_t[i]/BAR)*BAR-m_t[i]
cut = lambda x, y, g: [(x-.01, g), (x, 0), (y-.01, 0), (y, g)]
gd = key([(0, .8), (frz, .8), (frz+.2, 0), (hand-.01, 0), (hand, .9), (atom-.01, .9), (atom, .35), (S("stad")-.12, .35), (S("stad")-.11, .85), *cut(pea, S("mass")-.08, .85), (close, .6), *cut(hit+.4, pauli+.4, .6), (feel, .85), (never-.01, .85), (never, 0), (relax-.01, 0), (relax, .85), (weld, .85), (weld+.01, .3), (join, .3), (join+.01, .9), (stuck-.01, .9), (stuck, 0), (again, 0), (boom_t, .9), (D, .9)])
gb = key([(0, 1), (frz+.2, .4), (hand, 1), (atom, .7), (pea, .8), (pea+.05, .2), (S("mass"), .8), (never, .9), (never+.05, .15), (relax, 1), (stuck, .8), (stuck+.05, .2), (boom_t, 1), (D, 1)])
gc = key([(0, 1), (hand, .9), (never, 1), (never+.05, .4), (relax, 1), (D, 1)]); ga = key([(0, .4), (frz, .3), (hand, .9), (atom, 1), (pea, .3), (close, .8), (pauli, .5), (never, 0), (relax, .5), (weld, 1), (stuck, .1), (D, .4)])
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
def bell(f, d=.5, k=7): u = tt(d); return np.sin(2*np.pi*f*u+1.2*np.exp(-u*9)*np.sin(2*np.pi*f*2.01*u))*np.exp(-u*k)
def boing(d=.5): u = tt(d); return np.sin(2*np.pi*np.cumsum(180+260*u/d+60*np.sin(2*np.pi*17*u)*np.exp(-u*4))/SR)*np.exp(-u*5)
def hum(d, f=70): u = tt(d); return (np.sin(2*np.pi*f*u)+.5*np.sin(2*np.pi*f*2.01*u)+.25*np.sin(2*np.pi*f*3*u))*(.7+.3*np.sin(2*np.pi*7*u))*np.minimum(1, u*9)*np.minimum(1, (d-u)*9)
for x in (hand, S("stad")-.12, close, pauli, feel, weld): put(fx, whoosh(.3), x-.15, .45)
put(fx, boom(), .02, .45); put(fx, whoosh(.25, 500, 5000), frz-.3, .6); put(fx, boom(.8), frz, .5); put(fx, bell(2200, 1.2, 3), frz, .16)      # the freeze
d = hand-tun; u = tt(d)/d; put(fx, sweep(90, 760, d)*np.interp(u, [0, .1, .9, 1], [0, .6, 1, 0]), tun, .13); put(fx, filt(noise(d), 300, 3500)*np.interp(u, [0, .9, 1], [.15, 1, 0]), tun, .3)
for k in (1, 2): x = tun+d*k/2.75*1.0; put(fx, bell(660*1.5**k, .7, 5), x, .22); put(fx, boom(.7), x, .5)
for k in range(26): put(fx, bell([1047, 1245, 1568, 1865, 2093][k*3 % 5]*(2 if k % 4 == 3 else 1), .18, 22), hand+.05+k*.04, .055)          # atoms clicking into a hand
put(fx, bell(1568, .9, 4), at("count", 2)-.05, .16)
put(fx, hum(S("stad")-.12-atom, 62), atom, .05); put(fx, whoosh(.7, 200, 2600), at("atom", 2)-.3, .55); [put(fx, bell(f, .8, 5), at("atom", 2)+q, .13) for f, q in ((831, 0), (1245, .55), (1661, 1.35))]
x0 = S("stad")-.1; d = pea-x0; put(fx, filt(noise(d), 350, 1900)*np.interp(tt(d)/d, [0, .15, .6, 1], [0, 1, .7, 0]), x0, .10)                    # crowd
put(fx, sweep(900, 1300, .07)*np.exp(-tt(.07)*20), at("stad", 3)+.45, .25); put(fx, sweep(420, 180, .3)*np.exp(-tt(.3)*5), E("pea")+.0, .2)
for k in range(5): put(fx, filt(sweep(120+12*k, 170+12*k, .16), 0, 900)*np.hanning(int(.16*SR)), S("mass")+.25+k*.42, .22)                        # straining
put(fx, sweep(110, 330, hit-close)*np.linspace(0, 1, int((hit-close)*SR))**2, close, .12); put(fx, boom(1.4), hit, .75); put(fx, boing(.8), hit+.02, .14); put(fx, hum(1.0, 98), hit, .1)
for k in range(5): put(fx, blip(700+90*(k % 2), .04), pauli+.35+k*.29, .1)
put(fx, boing(.6), tk, .3); put(fx, boom(.8), tk, .55); put(fx, boom(.5), tk+.62, .45)
put(fx, whoosh(.25, 500, 5000), bmp-.25, .5); put(fx, boom(1.2), bmp, .7); put(fx, bell(1245, 1, 4), bmp, .15)
put(fx, sweep(500, 90, .45)*np.exp(-tt(.45)*3), never, .22); put(fx, sweep(330, 140, .5)*np.exp(-tt(.5)*3), S("nood")-.05, .16)
for k, f in enumerate((831, 1047, 1245)): put(fx, bell(f, .6, 6), at("relax", 1)+k*.07, .13)
def clang(d=1.3): u = tt(d); return sum(np.sin(2*np.pi*f*u)*np.exp(-u*q) for f, q in ((523, 4), (1410, 6), (2230, 8), (3380, 12)))/3
put(fx, clang(), at("weld", 1)+.27, .3); put(fx, clang(1.6), join, .32); put(fx, boom(1.2), join, .6)
for k in range(4): put(fx, sweep(1100, 1500, .08)*np.hanning(int(.08*SR)), stuck+.1+k*.26, .1)
put(fx, whoosh(.3, 500, 6000), boom_t-.3, .7); put(fx, boom(1.4), boom_t, 1.0); put(fx, bell(1661, .6, 5), boom_t, .15)
# ---- voice, ducking, master
w = wave.open(str(H/"audio/voice.wav")); v = np.frombuffer(w.readframes(-1), np.int16)/32768; v = np.interp(T, np.arange(len(v))/w.getframerate(), v, right=0); v = filt(v, 85)
k = int(.12*SR); e = np.convolve(np.abs(v), np.ones(k)/k, "same") if N < 1 else np.diff(np.concatenate([[0]*(k+1), np.cumsum(np.abs(v))]))[:0]
cs = np.concatenate([[0], np.cumsum(np.abs(v))]); lo, hi = np.clip(np.arange(N)-k, 0, N), np.clip(np.arange(N)+k, 0, N); e = (cs[hi]-cs[lo])/(2*k); du = 1-.52*np.clip(e/.05, 0, 1)
end = np.minimum(1, (D-T)/.03)
mix = np.stack([((mus+c)*.29*du+fx*.46*(.2+.8*du)+v*1.0)*end for c in (L_, R_)], 1); mix = np.tanh(mix*1.05)
(H/"out").mkdir(exist_ok=True); raw = H/"out/raw.wav"; o = wave.open(str(raw), "wb"); o.setnchannels(2); o.setsampwidth(2); o.setframerate(SR); o.writeframes((np.clip(mix, -1, 1)*32000).astype(np.int16).tobytes()); o.close()
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", raw, "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", "48000", H/"out/mix.wav"], check=True); raw.unlink()
rms = lambda x: 20*np.log10(np.sqrt((x**2).mean())+1e-9)
for l in J["lines"]:
    a, b = int(l["start"]*SR), int(l["end"]*SR); print(l["id"], "voice %.1f dB, bed %.1f dB" % (rms(v[a:b]), rms((mus*.33*du+fx*.46*(.2+.8*du))[a:b])))
