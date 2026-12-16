"""Filled-outline lettering in the style of the 'Счастью быть!' reference.
Units = pixels of the 499px reference: cap height 137, stems ~12, thin ~7."""
import math, sys
from shapely.geometry import Polygon, box, Point
from shapely.ops import unary_union
from shapely import affinity

H = 137.0
THICK, THIN, NIB = 12.4, 6.8, math.radians(-18)

def bez(p0, p1, p2, p3, n=140):
    out = []
    for i in range(n + 1):
        t = i / n; u = 1 - t
        out.append((u**3*p0[0]+3*u*u*t*p1[0]+3*u*t*t*p2[0]+t**3*p3[0],
                    u**3*p0[1]+3*u*u*t*p1[1]+3*u*t*t*p2[1]+t**3*p3[1]))
    return out

def path(*cmds):
    """('M',x,y) ('L',x,y) ('C',x1,y1,x2,y2,x,y) -> sampled points"""
    pts = []
    for c in cmds:
        if c[0] == 'M': pts = [(c[1], c[2])]
        elif c[0] == 'L':
            p0 = pts[-1]; p1 = (c[1], c[2])
            n = max(2, int(math.dist(p0, p1) / 0.7))
            pts += [(p0[0]+(p1[0]-p0[0])*i/n, p0[1]+(p1[1]-p0[1])*i/n) for i in range(1, n+1)]
        elif c[0] == 'C':
            pts += bez(pts[-1], (c[1], c[2]), (c[3], c[4]), (c[5], c[6]))[1:]
    return pts

def width(dx, dy, k=1.0):
    th = math.atan2(dy, dx)
    e = 0.18   # soften the |sin| cusp so thin points stay smooth
    f = (math.hypot(math.sin(th - NIB), e) - e) / (math.hypot(1, e) - e)
    return (THIN + (THICK - THIN) * f) * k

def stroke(pts, k=1.0, wfix=None):
    """Brush along points; width from direction (thick verticals, thin horizontals)."""
    polys = []
    L, R = [], []
    for i, p in enumerate(pts):
        a = pts[max(0, i-1)]; b = pts[min(len(pts)-1, i+1)]
        dx, dy = b[0]-a[0], b[1]-a[1]; d = math.hypot(dx, dy) or 1
        w = wfix if wfix else width(dx, dy, k[i] if isinstance(k, list) else k)
        nx, ny = -dy/d*w/2, dx/d*w/2
        L.append((p[0]+nx, p[1]+ny)); R.append((p[0]-nx, p[1]-ny))
    for i in range(len(pts)-1):
        q = Polygon([L[i], L[i+1], R[i+1], R[i]])
        if q.is_valid and q.area > 0: polys.append(q)
        else: polys.append(q.buffer(0))
    return unary_union(polys).buffer(0.05).buffer(-0.05)

def stem(x, y0=0, y1=H, w=THICK):
    """Hand-drawn stem: flares a little at both ends, bends very slightly, and its ends
    are cut at a small angle -- like the stems of the reference lettering."""
    n = 32
    bend = 0.4 * (1 if int(x * 7 + y0) % 2 else -1)
    L, R = [], []
    for i in range(n + 1):
        t = i / n
        y = y0 + (y1 - y0) * t
        half = w / 2 * (1 + 0.07 * (2*t - 1) ** 4)
        dx = bend * math.sin(math.pi * t)
        L.append((x - half + dx, y)); R.append((x + half + dx, y))
    cut = min(1.0, (y1 - y0) * 0.012)
    L[0] = (L[0][0], y0 + cut)          # top cut slopes down to the left
    R[-1] = (R[-1][0], y1 - cut*0.7)    # bottom cut slopes up to the right
    return Polygon(L + R[::-1])

def soften(g, inner=1.8, outer=0.9):
    """Round every corner: fill sharp inside corners (smooth joins), then ease outside corners."""
    q = dict(quad_segs=24, join_style="round")
    g = g.buffer(inner, **q).buffer(-inner, **q)
    return g.buffer(-outer, **q).buffer(outer, **q)

def clipv(g, y0=0, y1=H):
    return g.intersection(box(-500, y0, 500, y1))

def dot(x, y, r=7.6):
    return Point(x, y).buffer(r, 48)

# ---------- glyphs: return (geometry, advance width) ----------
G = {}
def glyph(ch):
    def d(f): G[ch] = f; return f
    return d

@glyph('A')
def _A():
    l = stroke(path(('M', 1, H+8), ('C', 8, H*0.55, 18, H*0.2, 27, -6)), k=0.8)
    r = stroke(path(('M', 26, -6), ('L', 54, H+8)), k=1.05)
    bar = stroke(path(('M', 12, H*0.52), ('L', 44, H*0.52)), wfix=7)
    return clipv(unary_union([l, r, bar])), 56

@glyph(' ')
def _space():
    return Polygon(), 34

@glyph('V')
def _V():
    g, w = _A()
    g = affinity.scale(g, 1, -1, origin=(0, H/2))
    g = g.difference(box(-5, H*0.40, 70, H*0.53))
    # rebuild without crossbar
    l = stroke(path(('M', 1, -8), ('C', 8, H*0.45, 18, H*0.8, 27, H+6)), k=0.8)
    r = stroke(path(('M', 26, H+6), ('L', 54, -8)), k=1.05)
    return clipv(unary_union([l, r])), 56

@glyph('I')
def _I():
    return stem(6), 12

@glyph('İ')
def _Idot():
    return unary_union([stem(6), dot(6, -17)]), 12

@glyph('N')
def _N():
    d = stroke(path(('M', 7, -10), ('L', 42, H+10)), k=0.88)
    return clipv(unary_union([stem(6), stem(43), d])), 49

@glyph('M')
def _M():
    v = Polygon([(4.5, 0), (17.5, 0), (32.5, H*0.80-15), (49.5, 0), (59.5, 0), (33.6, H*0.80), (31.4, H*0.80)])
    s1 = stroke(path(('M', 6, -2), ('L', 3, H+6)), wfix=THICK)
    s2 = stroke(path(('M', 58, -2), ('L', 61, H+6)), wfix=THICK)
    return clipv(unary_union([v, s1, s2])), 64

@glyph('Z')
def _Z():
    dg = Polygon([(33, 0), (46.5, 0), (14, H), (0.5, H)])
    return unary_union([box(1, 0, 46.5, 8.5), dg, box(0.5, H-8.5, 47, H)]), 47

@glyph('L')
def _L():
    bot = stroke(path(('M', 3, H-4), ('C', 16, H-4, 28, H-5, 40, H-8)), wfix=8.5)
    return clipv(unary_union([stem(6), bot])), 40

@glyph('E')
def _E():
    top = stroke(path(('M', 2, 4.5), ('C', 16, 4, 30, 3, 42, 0)), wfix=8.5)
    mid = stroke(path(('M', 3, H*0.46), ('L', 33, H*0.455)), wfix=7.5)
    bot = stroke(path(('M', 3, H-4.5), ('C', 16, H-4, 30, H-5, 43, H-8)), wfix=8.5)
    return clipv(unary_union([stem(6), top, mid, bot])), 43

@glyph('D')
def _D():
    bowl = stroke(path(('M', 6, 4.5), ('C', 30, 2, 46, 25, 46, H/2),
                       ('C', 46, H-25, 30, H-2, 6, H-4.5)))
    return clipv(unary_union([stem(6), bowl])), 50

@glyph('B')
def _B():
    up = stroke(path(('M', 6, 4.5), ('C', 22, 2, 36, 12, 36, H*0.22),
                     ('C', 36, H*0.36, 22, H*0.42, 6, H*0.43)))
    lo = stroke(path(('M', 6, H*0.43), ('C', 32, H*0.42, 45, H*0.55, 45, H*0.72),
                     ('C', 45, H*0.9, 30, H-3, 6, H-4.5)))
    return clipv(unary_union([stem(6), up, lo])), 49

@glyph('R')
def _R():
    up = stroke(path(('M', 6, 4.5), ('C', 26, 2, 42, 14, 42, H*0.25),
                     ('C', 42, H*0.40, 26, H*0.48, 6, H*0.49)))
    leg = stroke(path(('M', 18, H*0.48), ('C', 34, H*0.6, 42, H*0.8, 46, H+6)), k=1.05)
    return clipv(unary_union([stem(6), up, leg])), 49

@glyph('O')
def _O():
    o = stroke(path(('M', 26, 0), ('C', 46, 0, 52, 40, 52, H/2), ('C', 52, H-40, 46, H, 26, H),
                    ('C', 6, H, 0, H-40, 0, H/2), ('C', 0, 40, 6, 0, 26, 0), ('L', 27, 0)))
    return o, 52

@glyph('Ə')
def _Schwa():
    c = stroke(path(('M', 3, 22), ('C', 8, 6, 16, 0, 25, 0), ('C', 42, 0, 49, 34, 49, H*0.56),
                    ('C', 49, H-18, 40, H, 25, H), ('C', 10, H, 1.5, H-26, 1.5, H*0.50)))
    bar = stroke(path(('M', -4.3, H*0.52), ('L', 47, H*0.52)), wfix=7.5)
    from shapely.geometry import LineString
    x0 = c.intersection(LineString([(-20, H*0.52), (20, H*0.52)])).bounds[0]
    bar = stroke(path(('M', x0 + 3.75, H*0.52), ('L', 47, H*0.52)), wfix=7.5).union(
        box(x0 + 0.3, H*0.52 - 3.75, x0 + 4, H*0.52 + 3.75))
    return unary_union([c, bar]), 50

@glyph('S')
def _S():
    s = stroke(path(('M', 40, 20), ('C', 37, 7, 31, 0, 22, 0), ('C', 9, 0, 2, 12, 2, 30),
                    ('C', 2, 52, 14, 60, 24, 67), ('C', 36, 76, 44, 86, 44, 106),
                    ('C', 44, 126, 35, H, 22, H), ('C', 10, H, 3, H-8, 1, H-24)))
    return s, 45

@glyph('U')
def _U():
    u = stroke(path(('M', 6, -8), ('L', 6, H*0.62), ('C', 6, H-12, 14, H, 25, H),
                    ('C', 36, H, 43, H-12, 43, H*0.62), ('L', 43, -8)))
    return clipv(u, 0, H+10), 49

@glyph('Y')
def _Y():
    l = stroke(path(('M', 3, -8), ('C', 4, 30, 12, H*0.47, 27, H*0.52)), k=1.0)
    r = stroke(path(('M', 49, -8), ('C', 48, 30, 40, H*0.47, 25, H*0.52)), k=1.0)
    return clipv(unary_union([l, r, stem(26, H*0.46, H)])), 52

def L_swash(t):
    """L whose stem drops below the baseline and crosses itself in a loop, then runs right
    into an upturned hook -- the same move as the reference's Т in БЫТЬ. t = hook x."""
    r = t / 124.0                     # reference proportions (hook 124 right of the stem)
    X = lambda v: 6 + v * r if v > 0 else 6 + v
    s = stroke(path(('M', 6, -8), ('L', 6, H-5), ('C', 6, H+12, 2, H+18, -6, H+26),
                    ('C', -30, H+46, -50, H+53, -70, H+53), ('C', -88, H+53, -98, H+45, -98, H+36),
                    ('C', -98, H+20, -80, H+8, -60, H+8), ('C', -36, H+8, -14, H+18, 8, H+32),
                    ('C', X(44), H+52, X(64), H+60, X(84), H+60),
                    ('C', X(108), H+60, X(118), H+44, X(118), H+12)), k=0.82)
    s = s.difference(box(-500, -500, 500, 0))
    bot = stroke(path(('M', 6, H-4), ('C', 16, H-4, 28, H-5, 40, H-8)), wfix=8.5)
    return unary_union([s, bot]), 40

def S_swash(t=150):
    """S whose bottom curls up into a small loop, drops down-left into a big loop under O-L,
    crosses itself and sweeps right under U-N into an upturned hook. t = hook x."""
    body = path(('M', 40, 20), ('C', 37, 7, 31, 0, 22, 0), ('C', 9, 0, 2, 12, 2, 30),
                ('C', 2, 52, 14, 60, 24, 67), ('C', 36, 76, 44, 86, 44, 106),
                ('C', 44, 126, 36, H, 22, H+1))                     # bottom of the S, heading left
    r = (t - 112) / 30.0
    tail = path(('M', 22, H+1),
                ('C', 10, H+2, 0, H-4, -2, H-14),                 # small loop: up the left side
                ('C', -4, H-26, 4, H-34, 11, H-34),               # over the top
                ('C', 19, H-34, 25, H-26, 24, H-18),              # down the right side
                ('C', 23, H-8, 16, H-2, 10, H+4),                 # crosses the S's own bottom
                ('C', 2, H+12, -8, H+20, -16, H+27),              # drops down-left
                ('C', -28, H+38, -42, H+53, -60, H+53),           # underside of the big loop
                ('C', -80, H+53, -100, H+46, -98, H+34),          # round its left end
                ('C', -96, H+20, -78, H+14, -56, H+14),           # top of the big loop, heading right
                ('C', -38, H+14, -24, H+19, -12, H+26),           # through the crossing
                ('C', 20, H+46, 70, H+62, 112, H+62),             # long sweep under U and N
                ('C', 112 + 20*r, H+62, 112 + 30*r, H+44, 112 + 30*r, H+14))  # upturned hook
    pts = body + tail[1:]
    nb = len(body)
    ks = [1.0 if n < nb else max(0.82, 1.0 - (n - nb) * 0.003) for n in range(len(pts))]
    return affinity.translate(stroke(pts, k=ks), 8, 0), 53

def E_big():
    """Opening initial: taller E, its top bar arched like the reference's Т bar."""
    T = -40
    top = stroke(path(('M', 1, T+7), ('C', 10, T-1, 32, T-2, 50, T+4)), wfix=9.5)
    g = unary_union([stem(7, T+4, H, THICK+0.8), top,
                     stroke(path(('M', 7, H*0.41), ('C', 18, H*0.412, 29, H*0.402, 38, H*0.385)), wfix=7.5),
                     stroke(path(('M', 7, H-4.5), ('C', 20, H-4, 34, H-5, 48, H-9)), wfix=8.5)])
    return clipv(g, T-20, H), 50

def layout(lines, gap=8, lead=H+24):
    geoms = []
    for li, items in enumerate(lines):
        built = [it() if callable(it) else G[it]() for it in items]
        tw = sum(w for _, w in built) + gap * (len(built) - 1)
        x = -tw / 2; y = li * lead
        for k, (g, w) in enumerate(built):
            if not g.is_empty:
                g = soften(g)
                # a hand-drawn wobble: each letter tilts and sits a touch off the line
                h = ((li * 31 + k * 17) % 11) / 10.0 - 0.5          # deterministic -0.5..0.5
                g = affinity.rotate(g, 1.1 * h, origin=(w / 2, H))
                g = affinity.translate(g, 0, 1.1 * math.sin(k * 2.1 + li))
            geoms.append(affinity.translate(g, x, y)); x += w + gap
    return unary_union(geoms)

def to_svg(geom, fn, scale=4, pad=40, bg="#0032CC", fg="#FFFFFF", title=""):
    geom = geom.simplify(0.02)
    minx, miny, maxx, maxy = geom.bounds
    geom = affinity.translate(geom, -minx + pad/scale, -miny + pad/scale)
    geom = affinity.scale(geom, scale, scale, origin=(0, 0))
    W = (maxx - minx) * scale + 2*pad; Hh = (maxy - miny) * scale + 2*pad
    polys = getattr(geom, 'geoms', [geom])
    d = []
    for p in polys:
        for ring in [p.exterior, *p.interiors]:
            c = list(ring.coords)
            d.append("M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in c) + "Z")
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W:.0f} {Hh:.0f}" width="{W:.0f}" height="{Hh:.0f}">\n'
           f'<title>{title}</title>\n<rect width="100%" height="100%" fill="{bg}"/>\n'
           f'<path fill="{fg}" fill-rule="evenodd" d="{" ".join(d)}"/>\n</svg>\n')
    open(fn, "w").write(svg)

# ---------- lowercase: x-height letters, ascenders (b, d, l) reach cap height ----------
X = 88.0          # x-height
T = H - X         # top of the x-height

@glyph('v')
def _v():
    l = stroke(path(('M', 1, T-8), ('C', 7, T+X*0.45, 14, T+X*0.8, 21, H+6)), k=0.8)
    r = stroke(path(('M', 20, H+6), ('L', 42, T-8)), k=1.05)
    return clipv(unary_union([l, r]), T, H), 43

@glyph('i')
def _i():
    return unary_union([stem(6, T, H), dot(6, T-17)]), 12

def arch(x0, x1, top=T):
    """n/m/r shoulder: leaves the stem at x0 and drops into a stem at x1."""
    m = (x0 + x1) / 2
    return stroke(path(('M', x0, top+26), ('C', x0+3, top+6, m-8, top, m, top),
                       ('C', m+10, top, x1, top+10, x1, top+30), ('L', x1, H+8)))

@glyph('n')
def _n():
    return clipv(unary_union([stem(6, T, H), arch(6, 42)]), T-10, H), 48

@glyph('m')
def _m():
    return clipv(unary_union([stem(6, T, H), arch(6, 34), arch(34, 62)]), T-10, H), 68

@glyph('r')
def _r():
    sh = stroke(path(('M', 6, T+26), ('C', 9, T+6, 16, T, 25, T), ('C', 30, T, 34, T+2, 37, T+6)))
    return clipv(unary_union([stem(6, T, H), sh]), T-10, H), 38

@glyph('z')
def _z():
    dg = Polygon([(28, T+2), (40.5, T+2), (13, H-2), (0.5, H-2)])
    top = stroke(path(('M', 0.5, T+5), ('C', 12, T+3.2, 28, T+3.6, 41, T+3.2)), wfix=8)
    bot = stroke(path(('M', 0.5, H-4.2), ('C', 14, H-3.8, 28, H-4.4, 41.5, H-6.2)), wfix=8)
    return unary_union([top, dg, bot]), 41

def bowl_left(xs):
    """round bowl to the left of a stem at xs (d, a)"""
    return stroke(path(('M', xs, T+14), ('C', xs-6, T+3, xs-12, T, xs-19, T), ('C', xs-33, T, xs-38, T+22, xs-38, T+X/2),
                       ('C', xs-38, H-20, xs-32, H, xs-19, H), ('C', xs-12, H, xs-5, H-4, xs, H-14)))

def bowl_right(xs):
    """round bowl to the right of a stem at xs (b)"""
    return stroke(path(('M', xs, T+14), ('C', xs+6, T+3, xs+12, T, xs+19, T), ('C', xs+33, T, xs+38, T+22, xs+38, T+X/2),
                       ('C', xs+38, H-20, xs+32, H, xs+19, H), ('C', xs+12, H, xs+5, H-4, xs, H-14)))

@glyph('d')
def _d():
    return unary_union([bowl_left(45), stem(45, 0, H)]), 51

@glyph('a')
def _a():
    return unary_union([bowl_left(45), stem(45, T, H)]), 51

@glyph('b')
def _b():
    return unary_union([stem(6, 0, H), bowl_right(6)]), 51

@glyph('o')
def _o():
    w = 44
    o = stroke(path(('M', w/2, T), ('C', w-4, T, w, T+26, w, T+X/2), ('C', w, H-26, w-4, H, w/2, H),
                    ('C', 4, H, 0, H-26, 0, T+X/2), ('C', 0, T+26, 4, T, w/2, T), ('L', w/2+1, T)))
    return o, 44

@glyph('l')
def _l():
    return stem(6, 0, H), 12

@glyph('u')
def _u():
    u = stroke(path(('M', 6, T-8), ('L', 6, H-28), ('C', 6, H-6, 13, H, 22, H),
                    ('C', 31, H, 37, H-7, 40, H-22)))
    return unary_union([clipv(u, T, H+10), stem(40, T, H)]), 46

@glyph('y')
def _y():
    l = stroke(path(('M', 2, T-8), ('C', 4, T+34, 12, T+X*0.78, 27, H)), k=0.85)
    r = stroke(path(('M', 46, T-8), ('L', 28, H-2), ('C', 24, H+12, 19, H+26, 12, H+36),
                    ('C', 9, H+40, 6, H+42, 2, H+42)), k=1.0)
    return clipv(unary_union([l, r]), T, H+60), 48

@glyph('ə')
def _schwa():
    from shapely.geometry import LineString
    c = stroke(path(('M', 3, T+16), ('C', 8, T+4, 15, T, 23, T), ('C', 38, T, 45, T+24, 45, T+X*0.56),
                    ('C', 45, H-14, 37, H, 23, H), ('C', 9, H, 1.5, H-20, 1.5, T+X*0.50)))
    yb = T + X*0.52
    x0 = c.intersection(LineString([(-20, yb), (20, yb)])).bounds[0]
    bar = stroke(path(('M', x0 + 3.75, yb), ('L', 43, yb)), wfix=7.5).union(box(x0 + 0.3, yb-3.75, x0+4, yb+3.75))
    return unary_union([c, bar]), 46

def s_swash(t=130):
    """lowercase s whose bottom curls into a small loop, drops into a big loop and sweeps right
    into an upturned hook (same tail as the capital version)."""
    sx = 0.88
    Y = lambda y: T + y * X / H
    body = path(('M', 40*sx, Y(20)), ('C', 37*sx, Y(7), 31*sx, Y(0), 22*sx, Y(0)), ('C', 9*sx, Y(0), 2*sx, Y(12), 2*sx, Y(30)),
                ('C', 2*sx, Y(52), 14*sx, Y(60), 24*sx, Y(67)), ('C', 36*sx, Y(76), 44*sx, Y(86), 44*sx, Y(106)),
                ('C', 44*sx, Y(126), 34*sx, H, 20, H+1))
    r = (t - 112) / 30.0
    tail = path(('M', 20, H+1),
                ('C', 9, H+2, 0, H-4, -2, H-13),                  # small loop: up the left side
                ('C', -4, H-24, 3, H-31, 10, H-31),               # over the top
                ('C', 17, H-31, 23, H-24, 22, H-16),              # down the right side
                ('C', 21, H-7, 15, H-2, 9, H+4),                  # crosses the s's own bottom
                ('C', 1, H+12, -8, H+20, -16, H+27),              # drops down-left
                ('C', -28, H+38, -42, H+53, -60, H+53),           # underside of the big loop
                ('C', -80, H+53, -100, H+46, -98, H+34),          # round its left end
                ('C', -96, H+20, -78, H+14, -56, H+14),           # top of the big loop
                ('C', -38, H+14, -24, H+19, -12, H+26),           # through the crossing
                ('C', 20, H+46, 70, H+62, 112, H+62),             # long sweep
                ('C', 112 + 20*r, H+62, 112 + 30*r, H+44, 112 + 30*r, H+14))  # upturned hook
    pts = body + tail[1:]
    nb = len(body)
    ks = [1.0 if n < nb else max(0.82, 1.0 - (n - nb) * 0.003) for n in range(len(pts))]
    return affinity.translate(stroke(pts, k=ks), 8, 0), 48

def to_svg_smooth(geom, fn, scale=4, pad=40, bg="#0032CC", fg="#FFFFFF", title="", res=16, blur=0.85):
    """Write the lettering as clean, smooth Bezier outlines.

    The shapes are rasterised at `res` px per unit, lightly blurred (which irons out every
    small kink, notch and facet), and traced back into curves with potrace."""
    import subprocess, tempfile, os, re
    from PIL import Image, ImageDraw, ImageFilter
    minx, miny, maxx, maxy = geom.bounds
    m = pad / scale
    Wu, Hu = maxx - minx + 2*m, maxy - miny + 2*m
    img = Image.new("L", (int(Wu*res), int(Hu*res)), 0)
    d = ImageDraw.Draw(img)
    P = lambda c: [((x - minx + m) * res, (y - miny + m) * res) for x, y in c]
    polys = sorted(getattr(geom, "geoms", [geom]), key=lambda p: -p.area)
    for p in polys:
        d.polygon(P(p.exterior.coords), fill=255)
        for hole in p.interiors:
            d.polygon(P(hole.coords), fill=0)
    img = img.filter(ImageFilter.GaussianBlur(blur * res)).point(lambda v: 0 if v >= 128 else 255).convert("1")
    with tempfile.TemporaryDirectory() as tmp:
        pbm, out = os.path.join(tmp, "in.pbm"), os.path.join(tmp, "out.svg")
        img.save(pbm)
        subprocess.run(["potrace", pbm, "-s", "-o", out, "--flat", "-a", "1.2", "-O", "0.4",
                        "-t", str(int(4 * res)), "-r", "72"], check=True)
        traced = open(out).read()
    g = re.search(r"<g transform=\"([^\"]+)\"[^>]*>(.*?)</g>", traced, re.S)
    W, Hh = Wu * scale, Hu * scale
    k = scale / res
    paths = re.sub(r'fill="[^"]*"', "", g.group(2))
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W:.0f} {Hh:.0f}" width="{W:.0f}" height="{Hh:.0f}">\n'
           f'<title>{title}</title>\n<rect width="100%" height="100%" fill="{bg}"/>\n'
           f'<g transform="scale({k:.6f})"><g transform="{g.group(1)}" fill="{fg}">{paths}</g></g>\n</svg>\n')
    open(fn, "w").write(svg)

if __name__ == "__main__":
    out = sys.argv[1]
    geom = layout([
        [E_big, 'v', 'i', 'n', 'i', 'z', 'd', 'ə'],
        ['b', 'a', 'y', 'r', 'a', 'm', ' ', 'o', 'l', lambda: s_swash(130), 'u', 'n'],
    ])
    to_svg_smooth(geom, out, title="Evinizdə bayram olsun")
