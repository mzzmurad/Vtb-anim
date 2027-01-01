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
stop, cant, deep, grab, yum, foot, under, movie, flo, tide, hurry, lean, loose, free, fol, agn = [S(k)-.06 for k in "stop cant deep grab yum foot under movie float tide hurry lean loose free fol agn".split()]
catch, snap, car, cross, buoy, sea, wig, go, hop = at("grab", 1)-.02, E("grab")+.12, at("foot", 2)-.06, movie+.7, at("float", 3)-.1, at("tide", 1)-.1, at("lean", 1)-.08, at("loose", 2)-.15, at("fol", 2)+.12
m_t = T*(BAR*round(D/BAR)/D)          # whole number of bars, so the music loops
def gate(base, cuts):      # level 1, with the gaps given as (from, to, level)
    p = [(0, base)]
    for a, b, v in cuts: p += [(a, p[-1][1]), (a+.01, v), (b, v), (b+.01, base)]
    return key(p+[(D, base)])
gd = gate(1, [(snap, yum, 0), (yum, foot, .5), (under, movie, 0), (movie, flo, .25), (sea, hurry, 0), (go-.25, go, 0), (hop-.3, D-.31, 0)])
gb = gate(1, [(snap, yum, 0), (under, movie, .15), (movie, flo, .5), (sea, hurry, .1), (go-.25, go, .1), (hop-.3, D-.31, .1)])
gc = gate(1, [(snap, yum, .1), (under, movie, .6), (sea, hurry, .4), (go-.25, go, .1), (hop-.3, D-.31, .15)])
ga = gate(.8, [(snap, yum, 0), (under, flo, 0), (sea, hurry, 0), (go-.25, go, 0), (hop-.3, D-.31, 0)])
mus = np.round((sn(dr)*gd*.62+sn(ba)*gb*.6+sn(ch)*gc*.8+sn(ar)*ga*.9)*90)/90
mf = key([(0, 0), (movie, 0), (movie+.02, 1), (flo, 1), (flo+.02, 0), (D, 0)]); mus = mus*(1-mf)+filt(mus, 350, 2600)*mf*1.3      # an old film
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
amb = filt(rnd.standard_normal(N), 300, 3500)*(.5+.5*np.sin(2*np.pi*T*round(D*.28)/D))*key([(0, 1), (movie, 1), (movie+.02, 0), (flo, 0), (flo+.02, .4), (tide, .4), (sea, 1.8), (lean, 2.6), (lean+.02, .5), (D, 1)]); fx += amb*.035       # the sea
def squelch(d=.4, f=160): u = tt(d); return filt(noise(d), 180, 1100)*(.5+.5*np.sin(2*np.pi*(19*u+14*u*u)))*np.exp(-u*5)*1.2+sweep(f, f*2.2, d)*np.hanning(int(d*SR))*.7
def suck(d=.5): u = tt(d); return filt(noise(d), 200, 900)*(.4+.6*np.sin(2*np.pi*23*u)**2)*np.sin(np.pi*u/d)+sweep(300, 90, d)*np.hanning(int(d*SR))*.6
def seagull(d=.38, f=1500): u = tt(d)/d; return filt(np.sign(np.sin(2*np.pi*np.cumsum(f*(1+.35*np.sin(np.pi*u)))/SR)), 900, 4200)*np.sin(np.pi*u)
def twang(d=.5): u = tt(d); return np.sin(2*np.pi*np.cumsum(190+120*np.exp(-u*9)+30*np.sin(2*np.pi*28*u)*np.exp(-u*6))/SR)*np.exp(-u*7)
[put(fx, whoosh(.26), x-.12, .3) for x in (stop, cant, deep, grab, yum, foot, car, under, movie, flo, tide, hurry, lean, free, fol, agn)]
put(fx, squelch(.5), 0, .5); put(fx, suck(.7), .5, .3); [put(fx, plop(220+60*rnd.random()), x, .25) for x in (.35, .8, 1.15)]
put(fx, tom(140), stop+.2, .5); put(fx, buzz(), stop+.02, .1)
[put(fx, squelch(.24, 180+40*(k % 3)), cant+k*.17, .42) for k in range(6)]
[put(fx, squelch(.26, 110+30*(k % 2)), deep+k*.185, .4) for k in range(8)]; put(fx, sweep(420, 120, 1.3)*np.hanning(int(1.3*SR)), deep+.1, .16)
put(fx, whoosh(.4, 900, 7000), grab+.1, .5); put(fx, twang(.35), catch+.15, .3); put(fx, creak(max(.3, snap-catch-.2)), catch+.2, .12)
put(fx, clank(900), snap, .35); put(fx, twang(.6), snap, .7); put(fx, tom(90), snap+.34, .9); put(fx, plop(170), snap+.3, .4)
d = .8; u = tt(d); put(fx, filt(noise(d), 700, 5200)*(.5+.5*np.sin(2*np.pi*31*u))*(.3+u)*np.minimum(1, (d-u)*20), yum+.08, .28); put(fx, plop(500, .1), yum+.92, .5)
put(fx, suck(.9), foot, .4); put(fx, creak(.9), foot+.1, .1); put(fx, clank(260), car+.05, .5); put(fx, creak(1.3), car+.25, .13); put(fx, sweep(160, 520, .5)*np.hanning(int(.5*SR)), car+.05, .25); put(fx, clank(1500), car+.5, .12)
put(fx, sweep(620, 180, 1.1)*np.hanning(int(1.1*SR)), under+.1, .18); put(fx, boom(1.2), under, .6)
d = flo-movie; u = tt(d); put(fx, (np.sin(2*np.pi*24*u) > .9)*filt(noise(d), 1500, 8000)*np.minimum(1, u*20), movie, .22); put(fx, suck(.9), movie+.1, .35); put(fx, buzz(), cross, .12)
put(fx, boing(.6), buoy, .4); put(fx, plop(260, .25), buoy, .7); [put(fx, bell(f, .7, 5), buoy+.1+k*.08, .13) for k, f in enumerate((784, 988, 1318))]
put(fx, boom(1.8), E("tide")-.12, .9); put(fx, rush(hurry-sea+.3), sea, .32); [put(fx, seagull(.3, 1400+90*k), tide+.15+k*.28, .05) for k in range(2)]
put(fx, splash(.8), hurry, .4); put(fx, rush(.9), hurry, .25)
put(fx, whoosh(.5, 300, 2500), lean+.05, .4); [put(fx, squelch(.34, 150), wig+k*.45, .26) for k in range(3)]
bubs(loose, go+.5, 26, .2); put(fx, rush(go-loose+.4, 600, 5000), loose, .22); put(fx, plop(140, .3), go+.15, .9); put(fx, squelch(.4), go+.1, .5); [put(fx, bell(f, .7, 5), go+.25+k*.08, .13) for k, f in enumerate((784, 1175, 1568))]
put(fx, plop(200, .2), free, .9); put(fx, splash(.5), free, .35); [put(fx, tom(150, .15), free+.37*(k+1), .5) for k in range(2)]; [put(fx, bell(f, .8, 4), free+.1+k*.09, .15) for k, f in enumerate((784, 988, 1175, 1568))]
put(fx, sweep(300, 900, .3)*np.hanning(int(.3*SR)), hop-.34, .35); put(fx, squelch(.6, 120), hop, .8); put(fx, boom(.9), hop, .7); put(fx, splash(.5), hop, .5); [put(fx, plop(200+70*k), hop+.3+k*.14, .25) for k in range(3)]
put(fx, tom(75), agn+.02, .5); put(fx, suck(.3), D-.3, .3)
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
