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
B = 60/116; BAR = 4*B; LEN = D+3; M = int(LEN*SR); z = lambda: np.zeros(M)
t = tt(.3); kick = np.sin(2*np.pi*(48*t+9*(1-np.exp(-t*32))))*np.exp(-t*13)
t = tt(.22); snare = filt(noise(.22), 900, 9000)*np.exp(-t*21)*.8+np.sin(2*np.pi*195*t)*np.exp(-t*26)*.7
t = tt(.07); hat = filt(noise(.07), 7500)*np.exp(-t*70)
dr, ba, ch, ar = z(), z(), z(), z()
def ep(m, d):
    t = tt(d); f = 440*2**((m-69)/12); return np.sin(2*np.pi*f*t+1.5*np.exp(-t*5)*np.sin(2*np.pi*f*2*t)+.35*np.exp(-t*18)*np.sin(2*np.pi*f*14*t))*np.exp(-t*1.5)*np.minimum(1, t*300)
CH = [([50, 57, 62, 65, 69], 38), ([51, 58, 63, 67, 70], 39), ([50, 57, 62, 66, 69], 38), ([48, 55, 60, 63, 67], 36)]      # desert mood: D with a flat second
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
# ---- hand drums, stops for the stomp and the rumble
def tom(f, d=.35): u = tt(d); return np.sin(2*np.pi*(f*u+f*.09*(1-np.exp(-u*30))))*np.exp(-u*11)+filt(noise(d), 900, 4000)*np.exp(-u*70)*.35
for b in range(int(LEN/BAR)+1):
    for k, f, g in ((0, 98, .5), (.75, 196, .3), (1.25, 196, .26), (1.75, 147, .36), (2.5, 98, .42), (3, 196, .3), (3.25, 220, .24), (3.5, 147, .36)): put(dr, tom(f), b*BAR+k*B, g)
T = np.arange(N)/SR; key = lambda p: np.interp(T, *zip(*p))
S = lambda i: L[i]["start"]; E = lambda i: L[i]["end"]
walk, stomp, legit, scor, fish, big, g0, g1, lungs, blue, heat, cook, water, keep, rum = S("walk")-.12, E("weird")-.1, S("legit")-.1, at("legit", 2), S("fish")-.1, S("big")-.1, at("big", 2)-.1, at("big", 5)+.35, S("lungs")-.1, at("lungs", 3), S("heat")-.1, S("cook")-.1, S("water")-.1, S("keep")-.1, E("stop")-.25
size, whale, mass, land, wet2, dry, old, jaw, bob, snap = S("size")-.1, at("size", 3)-.25, S("mass")-.1, at("mass", 3)-.2, at("water", 2)-.08, at("water", 4)-.1, S("old")-.1, at("old", 6)-.15, S("bob")-.1, at("bob", 3)
speed = key([(0, 1), (stomp-.02, 1), (stomp+.25, .02), (legit-.01, .02), (legit, 1), (blue, 1), (heat-.1, .8), (heat, 1), (rum, 1), (D, 1)]); m_t = np.cumsum(speed)/SR
for x in (legit,): i = int(x*SR); m_t[i:] += np.ceil(m_t[i]/BAR)*BAR-m_t[i]
gd = key([(0, .8), (stomp-.02, .8), (stomp, 0), (legit-.01, 0), (legit, .9), (big-.01, .9), (big, .45), (g0, .45), (g1, .9), (g1+.02, 0), (mass-.01, 0), (mass, .8), (lungs, .7), (cook-.01, .8), (cook, .9), (rum, .9), (rum+.2, .15), (D-.3, .3), (D, .8)])
gb = key([(0, 1), (stomp, 1), (stomp+.2, 0), (legit-.01, 0), (legit, 1), (g1, 1), (g1+.02, 0), (mass-.01, 0), (mass, 1), (rum, 1), (rum+.3, .4), (D, 1)]); gc = gb
ga = key([(0, .4), (stomp, .3), (stomp+.1, 0), (legit, .5), (fish, 1), (big, .4), (g1, .8), (g1+.02, 0), (mass, .6), (lungs, .5), (cook, .7), (water, .8), (old, 1), (keep, .5), (rum, .2), (D, .4)])
mus = np.round((sn(dr)*gd*.62+sn(ba)*gb*.6+sn(ch)*gc*.8+sn(ar)*ga*.9)*90)/90
wet = key([(0, 0), (fish-.02, 0), (fish, .7), (size-.02, .7), (size, 0), (old-.02, 0), (old, .55), (keep-.02, .55), (keep, 0), (D, 0)]); mus = mus*(1-wet)+filt(mus, 0, 520)*wet*1.3      # muffled under the sand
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
for x in (walk, legit, fish, size, big, mass, lungs, heat, cook, water, wet2, old, bob, keep): put(fx, whoosh(.3), x-.2, .18 if x in (walk, cook, keep) else .4)
put(fx, boom(), .02, .5); put(fx, growl(1.3), .05, .22); put(fx, rumble(walk), 0, .1)
for k in range(5): put(fx, tom(150-12*k, .2), walk+.15+k*.36+(.1 if k % 2 else 0), .1)                    # weird steps
put(fx, sweep(300, 700, .3)*np.hanning(int(.3*SR)), stomp-.42, .14); put(fx, boom(1.4), stomp, 1.0); put(fx, filt(noise(.9), 300, 3500)*np.exp(-tt(.9)*5), stomp, .5); put(fx, rumble(legit-stomp+.1), stomp, .3)
for x in np.arange(scor-.1, fish-.1, .3): put(fx, tom(82, .22), x, .16); put(fx, bell(1760, .12, 30), x+.12, .04)     # taps in the sand
d = size-fish; put(fx, filt(noise(d), 900, 3800)*(.5+.5*np.sin(2*np.pi*1.7*tt(d)))**2*np.minimum(1, tt(d)*4), fish, .16)
for k in range(int(d/1.4)+1): put(fx, bell(1318, .5, 7), fish+.05+k*1.4, .07)                              # x-ray pings
d = g1-g0; put(fx, sweep(70, 420, d)*np.linspace(.1, 1, int(d*SR)), g0, .16); put(fx, rumble(d), g0, .22)
for k in range(10): put(fx, blip(420*1.09**k, .05), g0+d*(k+.5)/10, .09)
put(fx, boom(1.5), min(g1+.4, mass-.25), .95)
d = blue-lungs; [put(fx, bubble(), lungs+rnd.random()*d*1.3, .12) for k in range(int(d*8))]
for x in np.arange(blue, heat-.4, .8): put(fx, filt(noise(.5), 500, 2200)*np.hanning(int(.5*SR)), x, .2)            # gasping
put(fx, growl(.9, 50), blue+.2, .14)
d = cook-heat; put(fx, sizzle(d), heat, .06); put(fx, sweep(200, 900, d)*np.linspace(0, 1, int(d*SR))**2, heat, .07)
d = water-cook; put(fx, sizzle(d), cook, .05); [put(fx, bubble(), cook+rnd.random()*d*.95, .1) for k in range(int(d*7))]; put(fx, bell(1568, .8, 5), E("perf")+.03, .15); put(fx, bell(2093, .8, 5), E("perf")+.13, .13)
put(fx, sweep(120, 500, .6)*np.hanning(int(.6*SR)), size, .2)                                              # the worm shoots up
for k in range(13): put(fx, bell(523*2**(k/12), .3, 12), whale+k*.085, .1)                                 # 13 whales, one note each
put(fx, moo(.9, 95, 1.7), whale+.3, .1)
for k in range(5): put(fx, boom(.5), land+.12+k*.16, .42); put(fx, bell(196+20*k, .5, 9), land+.12+k*.16, .13)   # carriers land
d = wet2-water; put(fx, filt(noise(d), 1500, 9000)*np.minimum(1, tt(d)*6), water, .1); put(fx, sizzle(d*.8), water+.2, .09); put(fx, growl(1.0, 80), water+.35, .22)
d = max(.3, dry-wet2); put(fx, filt(noise(d), 1500, 9000)*np.minimum(1, (d-tt(d))*5), wet2, .07); [put(fx, bell(f, .5, 7), wet2+.05+k*.07, .11) for k, f in enumerate((587, 740, 880))]
put(fx, sweep(700, 180, .8)*np.hanning(int(.8*SR)), dry+.1, .12)
for x, y in ((old, bob), (bob, keep)): [put(fx, bubble(), x+rnd.random()*(y-x)*.95, .11) for k in range(int((y-x)*6))]
put(fx, growl(1.1, 58), old+.1, .2); [put(fx, click(), jaw+k*.24, .3) for k in range(6)]
put(fx, click(), snap+.06, .8); put(fx, boom(.8), snap+.04, .7); put(fx, whoosh(.25, 700, 6000), snap-.12, .5); put(fx, sweep(500, 120, .5)*np.hanning(int(.5*SR)), snap+.3, .16)
put(fx, squeak(), keep+.25, .1); put(fx, squeak(), keep+.45, .1)
for x in np.arange(keep+.35, rum, .349): put(fx, tom(90, .25), x, .22)                                       # still stomping
put(fx, rumble(D-rum), rum, .5); put(fx, growl(D-rum-.1, 70), rum+.15, .32); put(fx, whoosh(.32, 500, 6000), D-.34, .5)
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
