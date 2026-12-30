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
swim, ten, sink, fall, dark, who, glow, snack, nota, squid, cup, mycup, flat, fish, bottom, bag, up = [S(k)-.1 for k in "swim ten sink fall dark who glow snack not squid cup mycup flat fish bottom bag up".split()]
half, drop, out_, jaws, eye, crush, pan, lung, bye, land, ele, bagt, rise = at("ten", 4), at("sink", 3), at("dark", 3), at("not", 1), at("squid", 2), at("cup", 2), at("flat", 1), at("flat", 4)+.2, at("fish", 3), at("bottom", 2), at("bottom", 4), at("bag", 3), E("up")-.15
m_t = T*(BAR*round(D/BAR)/D)          # whole number of bars, so the music loops
gd = key([(0, .8), (swim, .8), (ten, .7), (drop-.05, .7), (drop, 0), (fall, 0), (fall+.01, 1), (dark, 1), (out_, .6), (out_+.05, 0), (glow, 0), (glow+.01, .9), (snack, .9), (snack+.01, .25), (jaws-.4, .25), (jaws-.38, 0), (jaws, 0), (jaws+.01, 1), (squid, 1), (squid+.01, .7), (cup-.05, .7), (cup, .4), (crush, .4), (crush+.01, 1), (mycup, 1), (mycup+.01, 0), (flat, 0), (flat+.01, .9), (lung, .9), (fish, .8), (bye, .8), (bottom, .5), (land-.6, .5), (land-.5, 0), (land+.3, 0), (land+.31, .9), (ele-.3, .9), (ele-.28, 0), (ele+.35, 0), (ele+.36, .9), (bag, .8), (bagt-.4, .8), (bagt-.38, 0), (bagt+.3, 0), (bagt+.31, .6), (up, .6), (up+.01, 1.1), (D-.45, 1.1), (D, .8)])
gb = key([(0, 1), (drop-.05, 1), (drop, .3), (fall, 1), (out_, .8), (out_+.05, .15), (glow, .15), (glow+.01, 1), (snack, .8), (jaws-.4, .5), (jaws-.38, 0), (jaws, 1), (mycup, 1), (mycup+.01, .4), (flat, 1), (land-.6, 1), (land-.5, .1), (land+.3, 1), (ele-.3, 1), (ele-.28, .1), (ele+.36, 1), (bagt-.4, 1), (bagt-.38, 0), (bagt+.31, .8), (up, 1), (D, 1)])
gc = key([(0, 1), (out_, 1), (out_+.1, .3), (glow, 1), (jaws-.4, .8), (jaws-.38, 0), (jaws, 1), (bagt-.4, 1), (bagt-.38, .1), (bagt+.31, 1), (D, 1)])
ga = key([(0, .6), (ten, .5), (fall, 1), (out_, .4), (glow, 1.1), (snack, .9), (jaws-.4, .6), (jaws-.38, 0), (jaws, .8), (mycup, .4), (flat, .7), (bottom, .6), (bag, .5), (up, 1), (D, .6)])
mus = np.round((sn(dr)*gd*.62+sn(ba)*gb*.6+sn(ch)*gc*.8+sn(ar)*ga*.9)*90)/90
mf = key([(0, .15), (swim, .2), (drop, .35), (fall, .35), (out_, .55), (who, .85), (glow, .85), (glow+.1, .3), (cup, .35), (land-.5, .8), (land+.3, .8), (land+.4, .3), (up, .3), (D-.4, .15), (D, .15)]); mus = mus*(1-mf)+filt(mus, 0, 600)*mf*1.2      # under water: muffled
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
amb = filt(rnd.standard_normal(N), 40, 260)*key([(0, .5), (fall, .5), (fall+.2, 1), (out_, .7), (D, .5)]); fx += amb*.16                                  # the sea itself
clank = lambda f=1900: sum(np.sin(2*np.pi*f*r*tt(.22))*np.exp(-tt(.22)*(22+9*r)) for r in (1, 1.51, 2.32))*.4+filt(noise(.22), 1500, 9000)*np.exp(-tt(.22)*90)
def whale(d=1.6, f=230): u = tt(d)/d; return np.sin(2*np.pi*np.cumsum(f*(1+.5*np.sin(np.pi*u)+.25*np.sin(2*np.pi*1.5*u)))/SR)*np.sin(np.pi*u)**.8
def creak(d): u = tt(d); p = 60+90*u/d+8*rnd.standard_normal(1)[0]; return filt(np.sign(np.sin(2*np.pi*np.cumsum(p)/SR)), 300, 2600)*np.minimum(1, u*6)*np.minimum(1, (d-u)*10)
def trumpet(d=.75): u = tt(d)/d; p = 420*(1+.55*np.sin(np.pi*u**.7))*(1+.03*np.sin(2*np.pi*34*u*d)); x = 2*((np.cumsum(p)/SR) % 1)-1; return filt(x, 500, 3800)*np.sin(np.pi*u)**.5
def bubs(a, b, n, g=.1): [put(fx, bubble(), a+rnd.random()*(b-a), g*(.5+rnd.random())) for _ in range(n)]
for x in (swim, ten, sink, fall, dark, who, glow, snack, nota, squid, cup, mycup, flat, fish, bottom, bag, up): put(fx, filt(whoosh(.32), 0, 2200), x-.2, .42)
bubs(0, D, 90, .07); put(fx, boom(.9), 0, .5); put(fx, growl(1.3, 46), .25, .28); bubs(0, 1.2, 14, .13)
bubs(swim, ten, 26, .17); [put(fx, filt(splash(.3), 0, 1800), swim+.1+k*.2, .16) for k in range(6)]
[put(fx, bell(f, .6, 6), at("ten", 2)+k*.12, .11) for k, f in enumerate((784, 1568))]; put(fx, creak(1.0), half, .12); put(fx, sweep(520, 230, 1.0)*np.hanning(int(1.0*SR)), half, .16); bubs(half, half+1, 14, .15)
put(fx, sweep(900, 160, fall-drop+.4)*np.linspace(.9, .3, int((fall-drop+.4)*SR)), drop, .13); d = dark-fall; put(fx, filt(rush(d+1.2, 200, 1600), 0, 1800), fall, .3); bubs(fall, dark, 22, .13); put(fx, sweep(500, 170, 1.0)*np.hanning(int(1.0*SR)), fall+.1, .08)
put(fx, sweep(440, 55, .9)*np.linspace(1, .2, int(.9*SR)), out_-.05, .22); put(fx, boom(1.3), out_+.55, .7); put(fx, whale(1.5), who-.1, .1); [put(fx, blip(1200, .03), who+1.15+k*.18, .05) for k in range(3)]
for k, m in enumerate((784, 988, 1175)): put(fx, bell(m, .9, 4), glow+.25+k*.12, .15); put(fx, bell(m*2, .9, 5), glow+.27+k*.12, .07)
put(fx, buzz(), glow+.68, .06); [put(fx, bell([1568, 1760, 1976, 2349][int(rnd.random()*4)], .5, 7), glow+.9+k*.17, .035) for k in range(13)]
[put(fx, bell(1318*[1, 1.19, 1.335][k % 3], .6, 5), snack+.1+k*.2, .07) for k in range(8)]; put(fx, growl(1.6, 38), snack+.5, .16); put(fx, rumble(jaws-snack), snack, .16)
put(fx, sweep(1300, 90, .3), jaws-.32, .2); put(fx, boom(1.5), jaws-.02, 1.0); put(fx, growl(1.6, 58), jaws, .62); put(fx, rumble(squid-jaws), jaws, .4); put(fx, filt(rush(.6, 200, 2200), 0, 2400), E("not"), .4); put(fx, clank(500), E("not")+.45, .3)
put(fx, whale(1.8, 150), squid, .14); put(fx, boom(.9), at("squid", 1), .5); [put(fx, plop(200+60*k, .12), squid+.3+k*.24, .16) for k in range(6)]; put(fx, squeak(), eye, .1); put(fx, bell(1975, .7, 5), eye+.4, .12)
put(fx, sweep(700, 110, .75)*np.hanning(int(.75*SR)), cup-.05, .18); put(fx, creak(1.05), crush, .24); [put(fx, filt(noise(.03), 1500, 7000)*np.exp(-tt(.03)*130), crush+.04+k*.075, .22) for k in range(13)]; put(fx, plop(240, .12), crush+1.05, .4)
[put(fx, sweep(f, f*.8, .3)*np.hanning(int(.3*SR)), mycup+.15+k*.3, .13) for k, f in enumerate((392, 370, 349))]
put(fx, boom(.6), pan-.03, .7); put(fx, plop(110, .2), pan-.03, .5); put(fx, boing(), pan+.45, .32); put(fx, creak(.9), lung, .18); put(fx, sweep(600, 160, .9)*np.hanning(int(.9*SR)), lung, .17); bubs(lung, lung+1, 16, .16)
[put(fx, bell(f, .6, 6), fish+.35+k*.1, .1) for k, f in enumerate((988, 1318))]; [put(fx, plop(420, .08), fish+.4+k*.3, .13) for k in range(5)]; put(fx, sweep(380, 1300, .7)*np.hanning(int(.7*SR)), bye, .17); bubs(bye, bye+.8, 12, .14)
put(fx, sweep(620, 100, max(.3, land-bottom))*np.linspace(.3, 1, int(max(.3, land-bottom)*SR)), bottom, .1); put(fx, boom(1.2), land-.02, 1.0); put(fx, filt(splash(), 0, 1200), land, .4); [put(fx, bell(f, .8, 4), land+.2+k*.07, .1) for k, f in enumerate((784, 988, 1175, 1568))]
put(fx, sweep(1500, 280, .42), ele-.42, .15); put(fx, boom(1.5), ele, 1.2); put(fx, rumble(.8), ele, .5); put(fx, trumpet(), ele+.45, .3)
put(fx, filt(noise(.7), 1800, 8000)*(rnd.random(int(.7*SR)) > .6)*np.hanning(int(.7*SR)), bagt-.35, .32); put(fx, buzz(), bagt+.95, .1); [put(fx, step(), bagt+.1+k*.09, .13) for k in range(16)]
put(fx, growl(1.2, 60), up+.1, .5); put(fx, rumble(D-up), up, .3); bubs(up, D-.2, 50, .2); d = D-.35-rise; put(fx, sweep(180, 1500, d)*np.linspace(.3, 1, int(d*SR)), rise, .14); put(fx, filt(rush(d+.2, 300, 3500), 0, 3500), rise, .5)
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
