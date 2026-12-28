"""Music + SFX, all synthesised here, mixed under the voices → out/mix.wav. Needs numpy, ffmpeg."""
import json, pathlib, subprocess, wave, numpy as np
H = pathlib.Path(__file__).parent; SR = 44100; J = json.load(open(H/"audio/timing.json")); D = J["duration"]; N = int(D*SR)
L = {l["id"]: l for l in J["lines"]}; at = lambda i, k=0: L[i]["cues"][k][0]; rnd = np.random.default_rng(5)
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
B = 60/126; BAR = 4*B; LEN = D+3; M = int(LEN*SR); z = lambda: np.zeros(M)
t = tt(.3); kick = np.sin(2*np.pi*(48*t+9*(1-np.exp(-t*32))))*np.exp(-t*13)
t = tt(.22); snare = filt(noise(.22), 900, 9000)*np.exp(-t*21)*.8+np.sin(2*np.pi*195*t)*np.exp(-t*26)*.7
t = tt(.07); hat = filt(noise(.07), 7500)*np.exp(-t*70)
dr, ba, ch, ar = z(), z(), z(), z()
def ep(m, d):
    t = tt(d); f = 440*2**((m-69)/12); return np.sin(2*np.pi*f*t+1.5*np.exp(-t*5)*np.sin(2*np.pi*f*2*t)+.35*np.exp(-t*18)*np.sin(2*np.pi*f*14*t))*np.exp(-t*1.5)*np.minimum(1, t*300)
CH = [([57, 60, 64, 67, 71], 33), ([53, 57, 60, 64, 67], 29), ([60, 64, 67, 71, 74], 36), ([55, 59, 62, 64, 69], 31)]
for b in range(int(LEN/BAR)+1):
    o = b*BAR; c, r = CH[b % 4]
    for k in (0, 1, 2, 3): put(dr, kick, o+k*B, .95)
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
# ---- music stops dead at the pop, goes underwater in the vacuum shots, falls silent for the silent scream
T = np.arange(N)/SR; key = lambda p: np.interp(T, *zip(*p))
S = lambda i: L[i]["start"]; E = lambda i: L[i]["end"]
popt, expl, swell, frz, therm, boil, hold, mute, what, sec, save, nine, real, weird, again, no = E("watch")+.3, S("expl")-.1, S("swell"), S("frz")-.1, at("frz", 2)-.06, S("boil")-.1, S("hold")-.1, E("hold")+.06, S("what")-.06, S("sec")-.1, S("save")-.08, S("nine"), S("real")-.1, S("weird")-.1, S("again")-.08, S("no")
no1, no2, bub, lp, po, li = at("expl", 1)+.75, at("frz", 1)+.35, at("boil", 2)-.2, at("real", 3), at("real", 4), at("real", 5)
speed = key([(0, 1), (popt-.02, 1), (popt+.25, .02), (expl-.01, .02), (expl, 1), (sec, 1), (save-.1, .55), (save, 1), (lp, 1), (lp+.5, .3), (li-.02, .3), (li, 1), (D, 1)]); m_t = np.cumsum(speed)/SR
for x in (expl, save, li): i = int(x*SR); m_t[i:] += np.ceil(m_t[i]/BAR)*BAR-m_t[i]
gd = key([(0, .8), (popt-.02, .8), (popt, 0), (expl-.01, 0), (expl, .85), (boil-.01, .85), (boil, .3), (hold, .3), (hold+.01, .7), (mute-.01, .7), (mute, 0), (what-.01, 0), (what, .6), (sec-.01, .6), (sec, .25), (save-.05, .1), (save, .95), (real-.01, .95), (real, .6), (lp, .6), (lp+.4, 0), (li-.01, 0), (li, .85), (no-.01, .85), (no, 0), (E("no"), 0), (E("no")+.05, .9), (D, .9)])
gb = key([(0, 1), (popt, 1), (popt+.2, 0), (expl-.01, 0), (expl, 1), (mute-.01, 1), (mute, 0), (what-.01, 0), (what, .9), (lp, .9), (lp+.4, .3), (li, 1), (no-.01, 1), (no, .1), (E("no")+.05, 1), (D, 1)]); gc = np.minimum(1, gb+.0)
ga = key([(0, .4), (popt, .3), (popt+.1, 0), (expl, .5), (boil, 1), (hold, .4), (mute, 0), (what, .4), (save, 1), (real, .4), (li, .8), (no, 0), (D, .4)])
mus = np.round((sn(dr)*gd*.62+sn(ba)*gb*.6+sn(ch)*gc*.8+sn(ar)*ga*.9)*90)/90
wet = key([(0, 0), (sec+.8, 0), (save-.15, 1), (save, 0), (D, 0)]); mus = mus*(1-wet)+filt(mus, 0, 380)*wet*1.4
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
buzz = lambda: sum(np.sign(np.sin(2*np.pi*f*tt(.32))) for f in (147, 156))*.5*np.minimum(1, (.32-tt(.32))*40)
def crackle(d): x = np.zeros(int(d*SR)); [put(x, filt(noise(.02), 2500, 11000)*np.exp(-tt(.02)*200), rnd.random()*d*.9, .3+rnd.random()) for _ in range(int(26*d))]; return x
def bubble(): f = 380+rnd.random()*700; d = .05+.05*rnd.random(); return sweep(f, f*2.1, d)*np.hanning(int(d*SR))
for x in (S("watch")-.06, frz, therm, hold, real, weird): put(fx, whoosh(.3), x-.15, .42)
put(fx, boom(), .02, .45); put(fx, bell(1319, .9, 4), .05, .12)
for k in range(4): put(fx, boom(.35), S("dont")-.02+k*.21, .2)                                     # banging on the window
put(fx, squeak(), popt-.3, .2); put(fx, squeak(), popt-.16, .25)
put(fx, sweep(260, 1500, .11)*np.exp(-tt(.11)*9), popt, .8); put(fx, boom(1.0), popt, .9); put(fx, filt(noise(1.2), 1800, 9000)*np.exp(-tt(1.2)*3.2), popt, .5)   # pop + air rushing out
d = no1-expl; put(fx, sweep(120, 420, d)*np.linspace(.1, 1, int(d*SR))*(1+.3*np.sin(2*np.pi*13*tt(d))), expl, .16); put(fx, buzz(), no1, .2); put(fx, sweep(700, 160, .35)*np.hanning(int(.35*SR)), no1+.1, .22)
put(fx, boing(.7), swell, .22); put(fx, boing(.4), at("swell", 4), .16); put(fx, boing(.4), at("swell", 4)+.35, .16)
put(fx, crackle(.7), frz, .4); put(fx, buzz(), no2, .2); put(fx, crackle(.35), no2, .9); [put(fx, bell(f, .35, 14), no2+.03+k*.05, .1) for k, f in enumerate((2637, 3136, 2093, 3520, 2349, 2794))]
put(fx, boom(.6), therm, .45); put(fx, bell(988, .7, 6), therm+.03, .14)
put(fx, whoosh(.5, 300, 3000), boil-.3, .55); d = hold-bub
for k in range(int(d*17)): put(fx, bubble(), bub+rnd.random()**.8*d*.97, .1+.1*rnd.random())
put(fx, filt(noise(d), 200, 700)*np.minimum(1, tt(d)*2), bub, .12)
x, y = at("hold", 2), mute; d = y-x; put(fx, sweep(150, 520, d)*np.linspace(0, 1, int(d*SR))**1.5*(1+.4*np.sin(2*np.pi*19*tt(d))), x, .15); [put(fx, squeak(), x+k*.32, .1) for k in range(int(d/.32))]
for k in range(2): put(fx, boom(.3), mute+.12+k*.32, .22)                                             # only a heartbeat
for k in range(15): x = sec+(save-sec)*k/15/1.02; put(fx, blip(880 if k < 10 else 1175, .05), x, .09); 
for k in range(5): put(fx, boom(.35), save-1.5+k*.3, .35)
put(fx, whoosh(.45, 400, 6000), nine-.82, .6); put(fx, sweep(300, 900, .1)*np.exp(-tt(.1)*14), nine-.3, .3); put(fx, boing(.5), nine-.28, .28)
for k in range(7): put(fx, sweep(240+30*k, 340+30*k, .14)*np.hanning(int(.14*SR)), nine+.15+k*.4, .12)
put(fx, sweep(300, 900, .1)*np.exp(-tt(.1)*14), lp, .4); d = po-lp+.3; put(fx, filt(noise(d), 1500, 8000)*np.exp(-tt(d)*1.6), lp, .5); put(fx, sweep(620, 120, d)*np.hanning(int(d*SR)), lp, .12); put(fx, boom(.7), po+.38, .7)
for k, f in enumerate((1047, 1319, 1568, 2093)): put(fx, bell(f, .7, 6), li+k*.07, .14)
put(fx, sweep(500, 260, .3)*np.exp(-tt(.3)*6), weird+.05, .14); [put(fx, squeak(), again+.05+k*.16, .08) for k in range(2)]
put(fx, boom(.9), no, .55); put(fx, whoosh(.32, 500, 6000), D-.34, .5)
# ---- voice, ducking, master
w = wave.open(str(H/"audio/voice.wav")); v = np.frombuffer(w.readframes(-1), np.int16)/32768; v = np.interp(T, np.arange(len(v))/w.getframerate(), v, right=0); v = filt(v, 85)
k = int(.12*SR); e = np.convolve(np.abs(v), np.ones(k)/k, "same") if N < 1 else np.diff(np.concatenate([[0]*(k+1), np.cumsum(np.abs(v))]))[:0]
cs = np.concatenate([[0], np.cumsum(np.abs(v))]); lo, hi = np.clip(np.arange(N)-k, 0, N), np.clip(np.arange(N)+k, 0, N); e = (cs[hi]-cs[lo])/(2*k); du = 1-.52*np.clip(e/.05, 0, 1)
end = np.minimum(1, (D-T)/.03)
mix = np.stack([((mus+c)*.27*du+fx*.46*(.2+.8*du)+v*1.0)*end for c in (L_, R_)], 1); mix = np.tanh(mix*1.05)
(H/"out").mkdir(exist_ok=True); raw = H/"out/raw.wav"; o = wave.open(str(raw), "wb"); o.setnchannels(2); o.setsampwidth(2); o.setframerate(SR); o.writeframes((np.clip(mix, -1, 1)*32000).astype(np.int16).tobytes()); o.close()
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", raw, "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", "48000", H/"out/mix.wav"], check=True); raw.unlink()
rms = lambda x: 20*np.log10(np.sqrt((x**2).mean())+1e-9)
for l in J["lines"]:
    a, b = int(l["start"]*SR), int(l["end"]*SR); print(l["id"], "voice %.1f dB, bed %.1f dB" % (rms(v[a:b]), rms((mus*.33*du+fx*.46*(.2+.8*du))[a:b])))
