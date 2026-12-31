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
sick, hit, surv, how, skin, but, what, mark, tat, duck, tires, metal, nxt, hair = [S(k)-.08 for k in "sick hit surv how skin but what mark tat duck tires metal next hair".split()]
boomt, over, heartt, stop, ears, shoe, fern, strike, inside, roof = E("sick")+.12, at("skin", 1)-.1, at("but", 1), at("but", 1)+.25, at("but", 2)-.08, at("but", 5)-.08, at("mark", 1)-.1, at("duck", 1)+.1, at("duck", 2)-.08, at("metal", 1)-.05
m_t = T*(BAR*round(D/BAR)/D)          # whole number of bars, so the music loops
gd = key([(0, .9), (sick, .9), (boomt-.3, .9), (boomt-.28, 0), (hit, 0), (hit+.01, 1), (how, 1), (how+.01, .3), (skin, .3), (skin+.01, .9), (but, .9), (but+.01, .3), (ears, .3), (ears+.01, 0), (shoe, 0), (shoe+.01, .7), (what, .7), (what+.01, 0), (mark, 0), (mark+.01, .9), (tat, 1), (strike-.35, .9), (strike-.33, 0), (inside, 0), (inside+.01, 1.1), (tires, 1), (tires+.01, .2), (roof, .2), (roof+.01, 1), (nxt, 1), (hair, 1), (hair+.01, 0), (D-.45, 0), (D-.44, .9), (D, .9)])
gb = key([(0, 1), (boomt-.3, 1), (boomt-.28, 0), (hit, .2), (hit+.01, 1), (ears, .7), (ears+.01, .1), (mark, .3), (mark+.01, 1), (strike-.35, 1), (strike-.33, 0), (inside, .1), (inside+.01, 1), (hair, 1), (hair+.01, .15), (D-.45, .15), (D-.44, 1), (D, 1)])
gc = key([(0, 1), (boomt-.3, 1), (boomt-.28, .1), (hit, .3), (hit+.01, 1), (ears, .8), (ears+.01, .2), (mark, .4), (mark+.01, 1), (strike-.35, 1), (strike-.33, .1), (inside, .2), (inside+.01, 1), (hair, .9), (D, 1)])
ga = key([(0, .7), (boomt-.3, .7), (boomt-.28, 0), (hit, 0), (hit+.01, .8), (ears, .5), (ears+.01, 0), (mark, 0), (mark+.01, .9), (strike-.33, 0), (inside, .1), (inside+.01, 1), (nxt, 1.1), (hair, .6), (D, .7)])
mus = np.round((sn(dr)*gd*.62+sn(ba)*gb*.6+sn(ch)*gc*.8+sn(ar)*ga*.9)*90)/90
mf = key([(0, 0), (ears, 0), (ears+.15, 1), (what, 1), (mark-.05, 1), (mark+.1, 0), (tires, 0), (tires+.05, .5), (metal, .5), (metal+.1, .1), (nxt, 0), (D, 0)]); mus = mus*(1-mf)+filt(mus, 0, 500)*mf*1.1      # deaf for a moment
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
clank = lambda f=1900: sum(np.sin(2*np.pi*f*r*tt(.22))*np.exp(-tt(.22)*(22+9*r)) for r in (1, 1.51, 2.32))*.4+filt(noise(.22), 1500, 9000)*np.exp(-tt(.22)*90)
def whale(d=1.6, f=230): u = tt(d)/d; return np.sin(2*np.pi*np.cumsum(f*(1+.5*np.sin(np.pi*u)+.25*np.sin(2*np.pi*1.5*u)))/SR)*np.sin(np.pi*u)**.8
def creak(d): u = tt(d); p = 60+90*u/d+8*rnd.standard_normal(1)[0]; return filt(np.sign(np.sin(2*np.pi*np.cumsum(p)/SR)), 300, 2600)*np.minimum(1, u*6)*np.minimum(1, (d-u)*10)
def trumpet(d=.75): u = tt(d)/d; p = 420*(1+.55*np.sin(np.pi*u**.7))*(1+.03*np.sin(2*np.pi*34*u*d)); x = 2*((np.cumsum(p)/SR) % 1)-1; return filt(x, 500, 3800)*np.sin(np.pi*u)**.5
def bubs(a, b, n, g=.1): [put(fx, bubble(), a+rnd.random()*(b-a), g*(.5+rnd.random())) for _ in range(n)]
amb = filt(rnd.standard_normal(N), 900, 7000)*key([(0, 1), (tires, 1), (tires+.05, .4), (nxt-.02, .4), (nxt, 0), (hair, 0), (hair+.02, 1), (D, 1)]); fx += amb*.035       # rain
def thunder(d=2.2): u = tt(d); c = filt(noise(d), 1500, 12000)*np.exp(-u*30)*2.2+filt(noise(d), 300, 3000)*np.exp(-u*12)*1.3; return c+filt(noise(d), 24, 160)*5*np.exp(-u*1.9)*(.6+.4*np.sin(2*np.pi*4.3*u+1))+boom(d)*.8
def zap(d): u = tt(d); x = 2*((np.cumsum(118+14*np.sin(2*np.pi*31*u))/SR) % 1)-1; return (filt(x*(.5+.5*rnd.random(len(u))), 500, 7000)*.7+filt(noise(d), 3000, 12000)*.35)*np.minimum(1, u*60)*np.minimum(1, (d-u)*14)
def whooshes(): [put(fx, whoosh(.28), x-.14, .32) for x in (sick, surv, how, skin, but, what, mark, duck, inside, tires, nxt, hair)]
whooshes()
put(fx, thunder(1.4), 0, .4); put(fx, crackle(boomt), 0, .22); put(fx, sweep(220, 900, boomt-.1)*np.linspace(.1, 1, int((boomt-.1)*SR)), .1, .07)
[put(fx, bell(f, .5, 7), sick+1.1+k*.08, .1) for k, f in enumerate((988, 1318, 1568))]
put(fx, thunder(2.8), boomt-.01, 1.5); put(fx, zap(surv-boomt-.3), boomt, .3); put(fx, boom(1.8), boomt, 1.0)
put(fx, sizzle(1.2), surv+.05, .16); [put(fx, bell(f, .9, 4), at("surv", 3)+k*.08, .15) for k, f in enumerate((784, 988, 1175, 1568))]
put(fx, zap(but-over-.05), over, .24); put(fx, sweep(1500, 200, .55), over, .13); put(fx, thunder(1.2), over, .35)
[put(fx, tom(62, .3), but+.1+k*.419, .9) for k in range(int((stop-but)/.419)+1)]; put(fx, sweep(420, 110, .7)*np.hanning(int(.7*SR)), stop+.02, .25)
put(fx, thunder(1.5), ears, .9); d = mark-ears; put(fx, np.sin(2*np.pi*3400*tt(d))*np.minimum(1, tt(d)*10)*np.minimum(1, (d-tt(d))*5), ears+.1, .035)
put(fx, plop(140, .2), shoe, 1.0); put(fx, boom(.8), shoe, .7); put(fx, sweep(400, 1500, .5)*np.hanning(int(.5*SR)), shoe+.03, .2); put(fx, tom(120), shoe+.95, .4); put(fx, tom(100), shoe+1.1, .3)
put(fx, sizzle(.9), fern, .28); [put(fx, bell(1568*[1, 1.19, 1.335, 1.5][k % 4], .6, 5), fern+k*.1, .06) for k in range(8)]; [put(fx, bell(f, .7, 5), tat+.25+k*.09, .13) for k, f in enumerate((784, 1175, 1568))]
put(fx, thunder(1.7), strike, 1.1); put(fx, zap(.35), strike, .25); [put(fx, step(), inside+k*.24, .3) for k in range(6)]; [put(fx, tom(150, .1), inside+k*.24, .25) for k in range(6)]; put(fx, thunder(1), inside+.3, .3)
put(fx, clank(300), tires-.03, .4); put(fx, tom(80), tires-.03, .7); put(fx, thunder(1.7), roof, .9); put(fx, zap(1.4), roof, .24); put(fx, clank(700), roof, .4); [put(fx, bell(f, .8, 5), at("metal", 3)+k*.08, .12) for k, f in enumerate((784, 988, 1318))]
[put(fx, bubble(), nxt+.1+rnd.random()*2.5, .16) for _ in range(22)]; put(fx, sweep(300, 130, 1.6)*np.hanning(int(1.6*SR)), nxt+.8, .16); [put(fx, bell(f, .7, 5), at("next", 3)+k*.09, .14) for k, f in enumerate((988, 1318, 1568))]
put(fx, crackle(D-hair-.05), hair, .25); put(fx, sweep(220, 1000, D-hair)*np.linspace(.1, 1, int((D-hair)*SR))[:len(tt(D-hair))], hair, .13)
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
