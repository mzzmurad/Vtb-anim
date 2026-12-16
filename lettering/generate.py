import math, random
random.seed(7)
SW = 15          # stroke width (px)
BG = "#0A2FCB"   # blue from the reference

# Each glyph: function(w, h) -> list of path commands in a local box,
# origin top-left, (0,0)..(w,h). Monoline, condensed, high-waisted.
def E(w,h):
    return [f"M{w},{h*0.02} Q{w*0.4},{-h*0.02} 0,{h*0.03} L0,{h} Q{w*0.5},{h*0.98} {w},{h}",
            f"M0,{h*0.40} L{w*0.78},{h*0.39}"]
def E_big(w,h):  # opening letter with a curl
    return [f"M{w*1.05},{h*0.06} Q{w*0.9},{-h*0.04} {w*0.45},{0} Q{w*0.12},{h*0.01} {w*0.12},{h*0.12}"
            f" L{w*0.12},{h*0.88} Q{w*0.12},{h} {w*0.5},{h} Q{w*0.85},{h} {w*1.02},{h*0.93}",
            f"M{w*0.12},{h*0.42} L{w*0.8},{h*0.41}",
            f"M{w*0.12},{h*0.12} Q{w*0.12},{h*0.2} {-w*0.08},{h*0.22}"]
def V(w,h):
    return [f"M0,0 Q{w*0.3},{h*0.55} {w*0.5},{h} Q{w*0.7},{h*0.55} {w},0"]
def I(w,h):
    return [f"M{w/2},{h*0.0} L{w/2},{h}"]
def Idot(w,h):
    return I(w,h)+[f"M{w/2},{-h*0.16} L{w/2},{-h*0.155}"]
def N(w,h):
    return [f"M0,{h} L0,0 L{w},{h} L{w},0"]
def Z(w,h):
    return [f"M0,{h*0.02} L{w},0 Q{w*0.4},{h*0.5} 0,{h} L{w},{h*0.98}"]
def D(w,h):
    return [f"M0,0 L0,{h}", f"M0,0 Q{w*1.05},{0} {w},{h*0.5} Q{w*1.05},{h} 0,{h}"]
def SCHWA(w,h):
    return [f"M{w*0.05},{h*0.18} Q{w*0.2},0 {w*0.52},0 Q{w},0 {w},{h*0.55} Q{w},{h} {w*0.5},{h}"
            f" Q0,{h} 0,{h*0.62} L{w},{h*0.62}",
            f"M{w*0.5},{-h*0.0}"]
def B(w,h):
    return [f"M0,{h} L0,0 Q{w*0.8},0 {w*0.8},{h*0.19} Q{w*0.8},{h*0.38} 0,{h*0.38}",
            f"M0,{h*0.38} Q{w},{h*0.36} {w},{h*0.69} Q{w},{h} 0,{h}"]
def A(w,h):
    return [f"M0,{h} Q{w*0.32},{h*0.1} {w*0.5},0 Q{w*0.68},{h*0.1} {w},{h}",
            f"M{w*0.15},{h*0.66} L{w*0.86},{h*0.66}"]
def Y_swash(w,h):
    # stem drops below baseline, loops and sweeps right as a long underline
    return [f"M0,0 Q{w*0.08},{h*0.45} {w*0.5},{h*0.48} Q{w*0.92},{h*0.45} {w},0",
            f"M{w*0.5},{h*0.48} L{w*0.5},{h*1.12} Q{w*0.5},{h*1.42} {w*0.18},{h*1.38}"
            f" Q{-w*0.12},{h*1.3} {w*0.2},{h*1.18} Q{w*1.8},{h*1.02} {w*4.0},{h*1.1} Q{w*5.3},{h*1.13} {w*5.7},{h*1.04}"]
def R(w,h):
    return [f"M0,{h} L0,0 Q{w},0 {w},{h*0.24} Q{w},{h*0.46} 0,{h*0.46}",
            f"M{w*0.35},{h*0.46} Q{w*0.9},{h*0.6} {w},{h}"]
def M(w,h):
    return [f"M0,{h} L{w*0.1},0 L{w*0.5},{h*0.72} L{w*0.9},0 L{w},{h}"]
def O(w,h):
    return [f"M{w/2},0 Q{w},0 {w},{h/2} Q{w},{h} {w/2},{h} Q0,{h} 0,{h/2} Q0,0 {w/2},0 Z"]
def L(w,h):
    return [f"M0,0 L0,{h} Q{w*0.5},{h*0.97} {w*1.05},{h*0.9}"]
def S(w,h):
    return [f"M{w*0.95},{h*0.12} Q{w*0.8},0 {w*0.5},0 Q0,0 0,{h*0.24} Q0,{h*0.44} {w*0.5},{h*0.52}"
            f" Q{w},{h*0.6} {w},{h*0.78} Q{w},{h} {w*0.5},{h} Q{w*0.1},{h} 0,{h*0.86}"]
def U(w,h):
    return [f"M0,0 L0,{h*0.72} Q0,{h} {w/2},{h} Q{w},{h} {w},{h*0.72} L{w},0"]
def N_tail(w,h):  # final N with a flourish
    return [f"M0,{h} L0,0 L{w},{h} L{w},0 Q{w*1.05},{-h*0.12} {w*1.4},{-h*0.06}"]

# lines: (glyph, width-ratio, height-scale, baseline-shift)
lines = [
  [(E_big,.62,1.18,0),(V,.48,.86,0),(Idot,.12,.86,0),(N,.42,.86,0),(Idot,.12,.86,0),(Z,.42,.86,0),(D,.44,.86,0),(SCHWA,.48,.86,0)],
  [(B,.44,1,0),(A,.5,1,0),(Y_swash,.5,1,0),(R,.42,1,0),(A,.5,1,0),(M,.56,1,0)],
  [(O,.46,.92,0),(L,.34,.92,0),(S,.42,.92,0),(U,.42,.92,0),(N_tail,.44,.92,0)],
]
GAP = 26
CAP = 190
LEAD = [0, 300, 630]  # baseline per line (relative)
W = 1000
out = []
for li, line in enumerate(lines):
    # measure
    widths = [r*CAP*hs for (_,r,hs,_) in line]
    total = sum(widths)+GAP*(len(line)-1)
    x = (W-total)/2
    base = 260 + LEAD[li]
    for (fn,r,hs,dy),w in zip(line,widths):
        h = CAP*hs
        rot = random.uniform(-2.2,2.2)
        jy = random.uniform(-5,5)
        cx, cy = x+w/2, base-h/2
        out.append(f'<g transform="translate({x:.1f},{base-h+jy+dy:.1f}) rotate({rot:.2f} {w/2:.1f} {h/2:.1f})">')
        for d in fn(w,h):
            out.append(f'  <path d="{d}"/>')
        out.append('</g>')
        x += w+GAP
H = 260+LEAD[-1]+120
svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H:.0f}" width="{W}" height="{H:.0f}">
<title>Evinizdə bayram olsun</title>
<rect width="100%" height="100%" fill="{BG}"/>
<g fill="none" stroke="#fff" stroke-width="{SW}" stroke-linecap="round" stroke-linejoin="round">
''' + "\n".join(out) + "\n</g>\n</svg>\n"
open("/home/user/Vtb-anim/lettering/evinizde-bayram-olsun.svg","w").write(svg)
