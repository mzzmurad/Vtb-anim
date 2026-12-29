"""Music + SFX, all synthesised here, mixed under the voices → out/mix.wav. Needs numpy, ffmpeg."""
import json, pathlib, subprocess, wave, numpy as np
H = pathlib.Path(__file__).parent; SR = 44100; J = json.load(open(H/"audio/timing.json")); D = J["duration"]; N = int(D*SR)
L = {l["id"]: l for l in J["lines"]}; at = lambda i, k=0: L[i]["cues"][k][0]; rnd = np.random.default_rng(6)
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
B = 60/122; BAR = 4*B; LEN = D+3; M = int(LEN*SR); z = lambda: np.zeros(M)
t = tt(.3); kick = np.sin(2*np.pi*(48*t+9*(1-np.exp(-t*32))))*np.exp(-t*13)
t = tt(.22); snare = filt(noise(.22), 900, 9000)*np.exp(-t*21)*.8+np.sin(2*np.pi*195*t)*np.exp(-t*26)*.7
t = tt(.07); hat = filt(noise(.07), 7500)*np.exp(-t*70)
dr, ba, ch, ar = z(), z(), z(), z()
def ep(m, d):
    t = tt(d); f = 440*2**((m-69)/12); return np.sin(2*np.pi*f*t+1.5*np.exp(-t*5)*np.sin(2*np.pi*f*2*t)+.35*np.exp(-t*18)*np.sin(2*np.pi*f*14*t))*np.exp(-t*1.5)*np.minimum(1, t*300)
CH = [([52, 59, 64, 67, 71], 40), ([48, 55, 60, 64, 71], 36), ([50, 57, 62, 66, 69], 38), ([47, 54, 59, 62, 69], 35)]      # E minor, always sinking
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
# ---- hand drums, stops at the smack and at the center
def tom(f, d=.35): u = tt(d); return np.sin(2*np.pi*(f*u+f*.09*(1-np.exp(-u*30))))*np.exp(-u*11)+filt(noise(d), 900, 4000)*np.exp(-u*70)*.35
for b in range(int(LEN/BAR)+1):
    for k, f, g in ((0, 98, .5), (.75, 196, .3), (1.25, 196, .26), (1.75, 147, .36), (2.5, 98, .42), (3, 196, .3), (3.25, 220, .24), (3.5, 147, .36)): put(dr, tom(f), b*BAR+k*B, g)
T = np.arange(N)/SR; key = lambda p: np.interp(T, *zip(*p))
S = lambda i: L[i]["start"]; E = lambda i: L[i]["end"]
dug, kola, fall, nood, spd, wall, pol, air_, hot, prs, boil, zero, nope, up, made, grab, hands = [S(k)-.1 for k in "dug kola fall nood speed wall pole air hot press boil zero nope up made grab hands".split()]
five, jump, bul, smack, stuck, sun, every, canc, slow, popt, mins, drop = at("kola", 4)-.1, at("fall", 1), at("speed", 2)-.1, at("wall", 2)+.02, at("air", 2)-.1, at("hot", 4), at("zero", 2)-.1, at("zero", 3), at("up", 1), at("up", 2), at("up", 4), E("hands")+.02
speed = key([(0, 1), (smack-.02, 1), (smack+.12, .02), (pol-.01, .02), (pol, 1), (zero-.2, 1), (zero+.2, .5), (nope-.01, .5), (nope, 1), (D, 1)]); m_t = np.cumsum(speed)/SR
for x in (pol, nope): i = int(x*SR); m_t[i:] += np.ceil(m_t[i]/BAR)*BAR-m_t[i]
gd = key([(0, .8), (dug, .8), (dug+.01, .35), (kola, .35), (kola+.01, .7), (jump-.4, .7), (jump-.3, 0), (jump, 0), (jump+.01, .5), (spd, .5), (spd+.01, .9), (smack-.02, .9), (smack, 0), (pol-.01, 0), (pol, .85), (zero-.1, .9), (zero, 0), (nope-.01, 0), (nope, 1), (slow, 1), (popt, .4), (made-.01, .3), (made, .9), (hands-.1, .8), (hands, 0), (drop, 0), (D-.4, .2), (D, .8)])
gb = key([(0, 1), (jump-.4, 1), (jump-.3, 0), (jump, .6), (spd, 1), (smack, 1), (smack+.1, 0), (pol-.01, 0), (pol, 1), (zero, 1), (zero+.2, .5), (nope, 1), (hands-.1, 1), (hands, 0), (drop, 0), (D-.3, .4), (D, 1)]); gc = key([(0, 1), (smack, 1), (smack+.1, 0), (pol-.01, 0), (pol, 1), (hands-.1, 1), (hands, .2), (D-.3, .4), (D, 1)])
ga = key([(0, .5), (kola, .7), (jump, 1), (spd, .9), (smack, .5), (smack+.1, 0), (pol-.01, 0), (pol, .8), (hot, .6), (zero, .9), (nope, .6), (up, .8), (made, 1), (hands-.1, .7), (hands, 0), (D-.3, .2), (D, .5)])
mus = np.round((sn(dr)*gd*.62+sn(ba)*gb*.6+sn(ch)*gc*.8+sn(ar)*ga*.9)*90)/90
wet = key([(0, 0), (jump, 0), (jump+.1, .55), (spd-.02, .5), (spd, 0), (zero-.1, 0), (zero+.1, .6), (nope-.02, .6), (nope, 0), (D, 0)]); mus = mus*(1-wet)+filt(mus, 0, 600)*wet*1.2      # floating: muffled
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
for x in (dug, kola, fall, nood, spd, wall, pol, air_, hot, prs, boil, zero, up, made): put(fx, whoosh(.3), x-.2, .18 if x in (dug, nood, boil) else .4)
put(fx, rush(dug), 0, .22); put(fx, sweep(900, 260, dug)*np.hanning(int(dug*SR)), 0, .07)
put(fx, filt(noise(.12), 900, 5000)*np.exp(-tt(.12)*30), dug+.02, .45); put(fx, bell(1318, .4, 9), dug+.05, .1); put(fx, sweep(700, 180, .5)*np.hanning(int(.5*SR)), S("how")+.55, .1)
[put(fx, filt(noise(.05), 300, 2500)*np.exp(-tt(.05)*60), kola+.2+k*.07, .22) for k in range(14)]                    # the drill
d = fall-five; put(fx, sweep(900, 110, min(d, 1.5))*.8, five+.1, .1); [put(fx, blip(880*.92**k, .05), five+.15+k*.12, .07) for k in range(10)]
put(fx, sweep(400, 900, .25)*np.hanning(int(.25*SR)), jump-.05, .16); put(fx, sweep(1100, 240, .8)*np.hanning(int(.8*SR)), jump+.2, .12); put(fx, rush(spd-jump, 250, 1200), jump, .1)
[put(fx, bubble(), nood+rnd.random()*(spd-nood)*.9, .12) for k in range(9)]; [put(fx, bell(f, .5, 6), nood+.1+k*.13, .07) for k, f in enumerate((988, 1175, 1480, 1760))]
d = wall-spd; put(fx, rush(d, 500, 6000)*np.linspace(.4, 1, int(d*SR)), spd, .26); put(fx, sweep(110, 520, d)*np.linspace(.1, 1, int(d*SR)), spd, .07); put(fx, filt(noise(.15), 500, 8000)*np.exp(-tt(.15)*35), bul+.15, .6); put(fx, sweep(2600, 900, .5)*np.hanning(int(.5*SR)), bul+.2, .07)
d = smack-wall; put(fx, rush(d, 500, 5000), wall, .22); put(fx, sweep(250, 1000, d)*np.linspace(0, 1, int(d*SR))**2, wall, .1); put(fx, boom(1.0), smack, 1.0); put(fx, filt(noise(.3), 300, 5000)*np.exp(-tt(.3)*16), smack, .7); [put(fx, bell(f, .6, 5), smack+.1+k*.09, .08) for k, f in enumerate((1568, 1318, 1175, 988))]
put(fx, sweep(300, 1200, .45)*np.hanning(int(.45*SR)), pol+.02, .13); put(fx, bell(1568, .6, 6), pol+.45, .13)
[put(fx, sweep(*f, .34)*np.hanning(int(.34*SR)), air_+.1+k*.45, .1*(1-.18*k)) for k, f in enumerate(((700, 300), (300, 600), (550, 320), (330, 480)))]; put(fx, boing(), stuck+.25, .16)
d = prs-hot; put(fx, sizzle(d), hot, .1); put(fx, rumble(d), hot, .14); [put(fx, blip(500*1.07**k, .05), hot+.1+(sun-hot)*k/12, .08) for k in range(13)]
d = boil-prs; put(fx, rumble(d), prs, .26); put(fx, sweep(420, 90, d)*.8, prs, .07); [put(fx, squeak()[::-1], prs+.3+k*.5, .06) for k in range(int(d/.5))]; put(fx, boom(.7), at("press", 2)-.02, .6)
[put(fx, bubble(), boil+rnd.random()*(zero-boil), .17) for k in range(22)]; put(fx, sizzle(zero-boil), boil, .08)
[put(fx, bell(523*2**(k/6), .9, 4), every+k*.06, .08) for k in range(6)]; put(fx, bell(1046, 1.6, 2.5), canc, .15); put(fx, bell(1568, 1.6, 2.5), canc+.08, .1)
put(fx, buzz(), nope+.02, .16); put(fx, boom(.8), nope, .7); put(fx, rush(up-nope, 600, 7000), nope, .3)
d = made-up; put(fx, rush(d, 300, 3000)*np.linspace(1, .1, int(d*SR)), up, .2); put(fx, sweep(760, 200, slow-up+.7), up, .05); [put(fx, click(), mins+k*.12, .28) for k in range(7)]; put(fx, bell(2093, .8, 5), mins+.85, .12)
put(fx, sweep(260, 1100, .28)*np.hanning(int(.28*SR)), made-.12, .24); [put(fx, bell(f, .7, 5), made+.1+k*.08, .1) for k, f in enumerate((784, 988, 1175, 1568))]; [put(fx, squeak(), made+.25+k*.17, .06) for k in range(5)]
put(fx, filt(noise(.25), 400, 3000)*np.exp(-tt(.25)*18), grab+.75, .4); [put(fx, squeak(), grab+1.3+k*.3, .05) for k in range(5)]; put(fx, sweep(420, 330, 1.3), at("grab", 2), .04)
d = D-drop; put(fx, sweep(1300, 260, .95)*np.minimum(1, tt(.95)*9)*(1-tt(.95)/1.1), drop+.02, .16); put(fx, rush(d, 400, 4500)*np.linspace(.2, 1, int(d*SR)), drop, .26); put(fx, whoosh(.32, 500, 6000), D-.5, .4)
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
