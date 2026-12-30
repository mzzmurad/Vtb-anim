"""Music + SFX, all synthesised here, mixed under the voices → out/mix.wav. Needs numpy, ffmpeg."""
import json, pathlib, subprocess, wave, numpy as np
H = pathlib.Path(__file__).parent; SR = 44100; J = json.load(open(H/"audio/timing.json")); D = J["duration"]; N = int(D*SR)
L = {l["id"]: l for l in J["lines"]}; at = lambda i, k=0: L[i]["cues"][k][0]; rnd = np.random.default_rng(7)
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
B = 60/128; BAR = 4*B; LEN = D+3; M = int(LEN*SR); z = lambda: np.zeros(M)
t = tt(.3); kick = np.sin(2*np.pi*(48*t+9*(1-np.exp(-t*32))))*np.exp(-t*13)
t = tt(.22); snare = filt(noise(.22), 900, 9000)*np.exp(-t*21)*.8+np.sin(2*np.pi*195*t)*np.exp(-t*26)*.7
t = tt(.07); hat = filt(noise(.07), 7500)*np.exp(-t*70)
dr, ba, ch, ar = z(), z(), z(), z()
def ep(m, d):
    t = tt(d); f = 440*2**((m-69)/12); return np.sin(2*np.pi*f*t+1.5*np.exp(-t*5)*np.sin(2*np.pi*f*2*t)+.35*np.exp(-t*18)*np.sin(2*np.pi*f*14*t))*np.exp(-t*1.5)*np.minimum(1, t*300)
CH = [([53, 57, 60, 64, 67], 41), ([52, 55, 60, 62, 67], 36), ([50, 57, 60, 65, 69], 38), ([46, 53, 57, 62, 65], 34)]      # F major, light and bouncy
for b in range(int(LEN/BAR)+1):
    o = b*BAR; c, r = CH[b % 4]
    for k in ((0, 1.5, 2) if b % 2 else (0, 1.5, 2.5)): put(dr, kick, o+k*B, .95)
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
# ---- hand drums, quiet in the air
def tom(f, d=.35): u = tt(d); return np.sin(2*np.pi*(f*u+f*.09*(1-np.exp(-u*30))))*np.exp(-u*11)+filt(noise(d), 900, 4000)*np.exp(-u*70)*.35
for b in range(int(LEN/BAR)+1):
    for k, f, g in ((0, 98, .5), (.75, 196, .3), (1.25, 196, .26), (1.75, 147, .36), (2.5, 98, .42), (3, 196, .3), (3.25, 220, .24), (3.5, 147, .36)): put(dr, tom(f), b*BAR+k*B, g)
T = np.arange(N)/SR; key = lambda p: np.interp(T, *zip(*p))
S = lambda i: L[i]["start"]; E = lambda i: L[i]["end"]
ready, press, small, tiny, cup, strong, pea, why, fall, fine, bad, stuck, wet, walk, soup, cold, shrew, best, voice, help_, hungry, mine, run = [S(k)-.1 for k in "ready press small tiny cup strong pea why fall fine bad stuck wet walk soup cold shrew best voice help hungry mine run".split()]
liftt, water, drop, heavy, eat_, high, chop, slip = at("strong", 4)-.12, at("bad", 1)-.2, at("bad", 3)+.02, at("wet", 2)-.15, at("cold", 2), at("voice", 2)-.1, at("hungry", 2), E("run")+.32; click_t = E("press")+.06
m_t = T*(BAR*round(D/BAR)/D)          # whole number of bars, so the music loops
gd = key([(0, .8), (press, .8), (press+.05, .4), (click_t-.05, .4), (click_t, 0), (tiny-.05, 0), (tiny, .8), (cup, .8), (cup+.01, .3), (strong, .3), (strong+.01, 1), (why, 1), (why+.01, .6), (fall-.2, .6), (fall-.1, 0), (fine-.01, 0), (fine, .8), (bad-.1, .8), (bad, .15), (drop-.02, .15), (drop, 0), (stuck, 0), (stuck+.01, .7), (walk-.05, .7), (walk, .9), (cold-.1, .9), (cold, .15), (eat_-.05, .15), (eat_, 1), (voice-.1, 1), (voice, .3), (hungry-.1, .5), (hungry, 0), (mine-.1, 0), (mine, .8), (run, 1.1), (slip, 1.1), (slip+.05, 0), (D-.4, .1), (D, .8)])
gb = key([(0, 1), (click_t-.05, 1), (click_t, .25), (tiny-.05, .25), (tiny, 1), (fall-.2, 1), (fall-.1, .3), (fine-.01, .3), (fine, 1), (bad-.1, 1), (bad, .5), (drop, 0), (stuck, .2), (stuck+.01, 1), (cold-.1, 1), (cold, .4), (eat_, 1), (voice, .7), (hungry-.1, .7), (hungry, .1), (mine-.05, .1), (mine, 1), (slip, 1), (slip+.05, .2), (D-.3, .4), (D, 1)])
gc = key([(0, 1), (drop, 1), (drop+.1, .1), (stuck, .5), (hungry-.1, 1), (hungry, .2), (mine, 1), (slip, .6), (D, 1)])
ga = key([(0, .5), (cup, .7), (strong, .8), (fall-.1, 1), (fine, .6), (drop, .2), (stuck, .5), (walk, 1), (cold-.1, 1), (cold, .3), (eat_, .8), (voice, .5), (hungry-.1, .5), (hungry, 0), (mine, .7), (run, 1), (slip, .8), (D, .5)])
mus = np.round((sn(dr)*gd*.62+sn(ba)*gb*.6+sn(ch)*gc*.8+sn(ar)*ga*.9)*90)/90
mf = key([(0, 0), (fall-.12, 0), (fall+.1, .45), (fine-.02, .45), (fine, 0), (drop, 0), (drop+.05, .9), (stuck-.05, .9), (stuck, .5), (wet, .4), (wet+.1, 0), (slip, 0), (slip+.1, .4), (D-.25, .4), (D, 0)]); mus = mus*(1-mf)+filt(mus, 0, 600)*mf*1.2      # in the air or in a drop: muffled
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
def rumble(d): u = tt(d); x = filt(noise(d), 24, 95)*5+filt(noise(d), 60, 260)*.8; return x*(.75+.25*np.sin(2*np.pi*5.3*u))*np.minimum(1, u*3)*np.minimum(1, (d-u)*6)
def growl(d, f=62): u = tt(d); p = f*(1+.25*np.sin(np.pi*u/d))*(1+.04*np.sin(2*np.pi*23*u)); x = 2*((np.cumsum(p)/SR) % 1)-1; return (filt(x, 80, 420)+filt(x*rnd.random(len(u)), 300, 1500)*.5)*np.sin(np.pi*u/d)**.6
def sizzle(d): u = tt(d); return filt(noise(d), 3500, 11000)*(.6+.4*rnd.random(len(u)))*np.minimum(1, u*8)*np.minimum(1, (d-u)*8)
def bubble(): f = 300+rnd.random()*500; d = .05+.05*rnd.random(); return sweep(f, f*2, d)*np.hanning(int(d*SR))
def rush(d, a=400, b=3500): u = tt(d); x = noise(d); return (filt(x, a, a*3)*.8+filt(x, b*.5, b)*u/d)*(.8+.2*np.sin(2*np.pi*3*u))*np.minimum(1, u*6)*np.minimum(1, (d-u)*8)
plop = lambda f=300, d=.16: sweep(f, f*3, d)*np.hanning(int(d*SR))
def step(): return np.concatenate([filt(noise(.02), 2500, 9000)*np.exp(-tt(.02)*260), np.zeros(int(.03*SR)), filt(noise(.02), 3000, 9000)*np.exp(-tt(.02)*260)*.6])
def splash(d=.9): u = tt(d); return filt(noise(d), 500, 6000)*np.exp(-u*6)+filt(noise(d), 200, 900)*np.exp(-u*9)*.8
for x in (ready, press, tiny, cup, strong, why, bad, stuck, wet, walk, soup, cold, shrew, best, voice, help_, mine, run): put(fx, whoosh(.3), x-.2, .2 if x in (cup, soup, best, help_) else .38)
clank = lambda f=1900: sum(np.sin(2*np.pi*f*r*tt(.22))*np.exp(-tt(.22)*(22+9*r)) for r in (1, 1.51, 2.32))*.4+filt(noise(.22), 1500, 9000)*np.exp(-tt(.22)*90)
[put(fx, clank(1700+250*(k % 2)), k/2.6+.27, .3) for k in range(int(ready*2.6))]; [put(fx, step(), .1+k*.13, .12) for k in range(12)]                          # hammer and ratchet
[put(fx, bell(f, .6, 6), ready+.35+k*.08, .1) for k, f in enumerate((784, 988, 1175, 1568))]; put(fx, crackle(1.6), ready+.2, .1)
put(fx, sweep(300, 500, .5)*np.hanning(int(.5*SR)), click_t-.6, .1); put(fx, click(), click_t-.02, .8); put(fx, boom(.8), click_t, .7)
d = small+1.45-click_t; put(fx, sweep(120, 1400, d)*np.linspace(.2, 1, int(d*SR)), click_t+.1, .09); put(fx, hum(d, 90), click_t+.1, .16); put(fx, crackle(d), click_t+.1, .22)
put(fx, sweep(1700, 240, 1.3)*np.hanning(int(1.3*SR)), small+.05, .13); [put(fx, bell(1568*.86**k, .35, 8), small+.1+k*.13, .07) for k in range(10)]; put(fx, whoosh(1.1, 300, 4000), small+1.4, .4); put(fx, boom(1.0), small+2.4, .5)      # shrinking, then the camera dives down
[put(fx, step(), tiny+.05+k*.085, .22) for k in range(12)]; put(fx, squeak(), tiny+.1, .07); put(fx, squeak(), tiny+.55, .07)          # ant feet
put(fx, boom(1.4), cup+.1, .8); put(fx, rumble(1.6), cup, .2)
put(fx, bell(1046, .7, 5), at("strong", 2), .12); put(fx, bell(1568, .7, 5), at("strong", 3), .12); put(fx, sweep(130, 420, .7)*np.hanning(int(.7*SR)), liftt, .26); put(fx, boing(), liftt+.5, .16); [put(fx, bell(f, .7, 5), at("strong", 5)+k*.07, .1) for k, f in enumerate((784, 988, 1175, 1568))]
[put(fx, squeak(), pea+.1+k*.21, .05) for k in range(6)]
d = 1.2; put(fx, sweep(900, 120, d)*np.linspace(1, .3, int(d*SR)), at("why", 1)-.15, .11); [put(fx, blip(900*.88**k, .05), at("why", 1)-.1+k*.1, .07) for k in range(11)]
d = fine-fall; put(fx, rush(d, 250, 1800), fall, .24); put(fx, wind(d), fall, .16); put(fx, sweep(1100, 380, 1.3)*np.hanning(int(1.3*SR)), fall+.1, .08); put(fx, bell(1318, .8, 5), at("fall", 3), .13)
put(fx, plop(240, .12), fine+.28, .3); put(fx, step(), fine+.29, .5); put(fx, bell(1568, .6, 6), fine+.75, .13); put(fx, bell(2093, .6, 6), fine+.83, .1)
put(fx, buzz(), bad+.02, .13); put(fx, sweep(1900, 300, drop-water)*np.linspace(.2, 1, int((drop-water)*SR)), water, .1); put(fx, splash(), drop-.02, .75); put(fx, boom(.7), drop-.02, .7); put(fx, plop(180, .3), drop+.08, .35)
[put(fx, bubble(), drop+.15+rnd.random()*(wet-drop-.2), .15) for _ in range(20)]; [put(fx, sweep(260, 520, .3)*np.hanning(int(.3*SR)), stuck+.1+k*.42, .12) for k in range(3)]
put(fx, plop(), wet+.1, .25); [put(fx, plop(500+200*rnd.random(), .07), wet+.2+k*.21, .14) for k in range(5)]; put(fx, sweep(420, 150, .45)*np.hanning(int(.45*SR)), heavy, .2); put(fx, boom(.8), heavy+.38, .6); put(fx, boing(), heavy+.42, .12)
[put(fx, plop(330*[1, 1.125, 1.25, 1.5][k % 4], .1), walk+.12+k*.262, .2) for k in range(7)]; [put(fx, boing(.3), soup+.1+k*.42, .13) for k in range(4)]; [put(fx, bubble(), walk+rnd.random()*(cold-walk), .08) for _ in range(16)]
[put(fx, filt(noise(.05), 500, 3500)*np.exp(-tt(.05)*60), shrew+.1+k*.105, .26) for k in range(26)]; put(fx, squeak(), shrew+.15, .08); put(fx, squeak(), shrew+1.5, .06); put(fx, bell(1318, .7, 5), at("shrew", 2), .11)
d = eat_-cold; put(fx, wind(d), cold, .26); [put(fx, blip(1700+400*rnd.random(), .03), cold+.35+k*.075, .05) for k in range(19)]; put(fx, sweep(700, 190, d)*.8, cold, .05); put(fx, sweep(350, 1100, .3)*np.hanning(int(.3*SR)), eat_, .2)
[put(fx, filt(noise(.06), 300, 1800)*np.exp(-tt(.06)*50), eat_+.5+k*.2, .3) for k in range(5)]; [put(fx, bell(f, .7, 5), best+.08+k*.08, .1) for k, f in enumerate((784, 988, 1175, 1568))]
put(fx, rumble(help_-voice), voice, .22); [put(fx, sweep(2300, 2800, .16)*np.hanning(int(.16*SR)), voice+.25+k*.44, .055) for k in range(7)]; put(fx, sweep(1200, 8000, .9)*np.hanning(int(.9*SR)), high, .06); [put(fx, squeak(), help_+.1+k*.3, .06) for k in range(4)]
d = mine-hungry; put(fx, rumble(d), hungry, .5); put(fx, growl(1.0, 48), hungry+.15, .5); put(fx, rush(.9, 200, 2500), chop, .42); put(fx, boom(1.2), chop+.88, 1.0); put(fx, splash(), chop+.88, .5); put(fx, filt(noise(.05), 900, 5000)*np.exp(-tt(.05)*70), chop+1.12, .7)
put(fx, sweep(200, 520, 1.2)*np.hanning(int(1.2*SR)), mine+.1, .14); [put(fx, squeak(), mine+.2+k*.26, .06) for k in range(5)]; put(fx, rumble(run-mine), mine, .24)
[put(fx, plop(260+90*(k % 2), .08), run+.02+k*.112, .26) for k in range(11)]; put(fx, rumble(slip-run), run, .4)
d = D-slip; put(fx, sweep(260, 1500, .75)*np.hanning(int(.75*SR)), slip+.1, .2); put(fx, hum(d*.7, 90), slip, .14); put(fx, crackle(d*.7), slip, .2); put(fx, boom(.7), slip+.02, .6); [put(fx, bell(784*1.16**k, .35, 8), slip+.2+k*.08, .08) for k in range(8)]; put(fx, plop(240, .14), slip+.85, .3)      # back to full size
# ---- voice, ducking, master
w = wave.open(str(H/"audio/voice.wav")); v = np.frombuffer(w.readframes(-1), np.int16)/32768; v = np.interp(T, np.arange(len(v))/w.getframerate(), v, right=0); v = filt(v, 85)
k = int(.12*SR); e = np.convolve(np.abs(v), np.ones(k)/k, "same") if N < 1 else np.diff(np.concatenate([[0]*(k+1), np.cumsum(np.abs(v))]))[:0]
cs = np.concatenate([[0], np.cumsum(np.abs(v))]); lo, hi = np.clip(np.arange(N)-k, 0, N), np.clip(np.arange(N)+k, 0, N); e = (cs[hi]-cs[lo])/(2*k); du = 1-.66*np.clip(e/.05, 0, 1)
end = np.minimum(1, (D-T)/.03)
mix = np.stack([((mus+c)*.25*du+fx*.46*(.2+.8*du)+v*1.0)*end for c in (L_, R_)], 1); mix = np.tanh(mix*1.05)
(H/"out").mkdir(exist_ok=True); raw = H/"out/raw.wav"; o = wave.open(str(raw), "wb"); o.setnchannels(2); o.setsampwidth(2); o.setframerate(SR); o.writeframes((np.clip(mix, -1, 1)*32000).astype(np.int16).tobytes()); o.close()
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", raw, "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", "48000", H/"out/mix.wav"], check=True); raw.unlink()
rms = lambda x: 20*np.log10(np.sqrt((x**2).mean())+1e-9)
for l in J["lines"]:
    a, b = int(l["start"]*SR), int(l["end"]*SR); print(l["id"], "voice %.1f dB, bed %.1f dB" % (rms(v[a:b]), rms((mus*.33*du+fx*.46*(.2+.8*du))[a:b])))
