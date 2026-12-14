"""Builds the Azerbaijan icon kit as clean, Figma-ready SVGs.

python3 figma/build.py  ->  figma/icons/*.svg, figma/compositions/*.svg, figma/azerbaijan-kit.svg
Every shape is a plain path/circle/rect with a solid fill, so it imports into
Figma as editable vectors with named layers (the id attributes).
"""
import math, os

NAVY, BLUE, MID, SKY, PALE, W = "#04378F", "#0250BF", "#1A66DA", "#67C6FF", "#BFE6FF", "#FFFFFF"
OUT = os.path.dirname(os.path.abspath(__file__))
_uid = [0]
def uid(p):
    _uid[0] += 1
    return f"{p}{_uid[0]}"

def g(name, body, t=""):
    tr = f' transform="{t}"' if t else ""
    return f'<g id="{name}"{tr}>{body}</g>'

def sparkle(x, y, s, c=W):
    k = s * 0.18
    d = (f"M{x} {y-s} C{x+k} {y-k} {x+k} {y-k} {x+s} {y} C{x+k} {y+k} {x+k} {y+k} {x} {y+s} "
         f"C{x-k} {y+k} {x-k} {y+k} {x-s} {y} C{x-k} {y-k} {x-k} {y-k} {x} {y-s} Z")
    return f'<path d="{d}" fill="{c}"/>'

def star8(cx, cy, r, c):
    pts = []
    for i in range(16):
        a = math.pi / 8 * i - math.pi / 2
        rr = r if i % 2 == 0 else r * 0.76
        pts.append(f"{cx + rr*math.cos(a):.2f} {cy + rr*math.sin(a):.2f}")
    return f'<path d="M{" L".join(pts)} Z" fill="{c}"/>'

def diamond(cx, cy, r, c):
    return f'<path d="M{cx} {cy-r} L{cx+r} {cy} L{cx} {cy+r} L{cx-r} {cy} Z" fill="{c}"/>'

# ---------------------------------------------------------------- glyphs (120 x 120 box)
def flower(bg=BLUE):
    petal = "M0 0 C13 -7 21 -27 0 -44 C-21 -27 -13 -7 0 0 Z"
    s = "".join(f'<path d="{petal}" fill="{W}" transform="translate(60 64) rotate({a})"/>' for a in (0, 120, 240))
    s += f'<circle cx="60" cy="64" r="11" fill="{bg}"/>'
    s += f'<path d="M60 56 C66 58 68 66 60 74 C52 66 54 58 60 56 Z" fill="{SKY}"/>'
    s += f'<circle cx="60" cy="63" r="2.6" fill="{W}"/>'
    s += f'<path d="M71 53 C78 46 82 38 79 28" fill="none" stroke="{W}" stroke-width="3" stroke-linecap="round"/>'
    s += f'<circle cx="79" cy="27" r="3" fill="{W}"/>'
    s += sparkle(24, 24, 6) + sparkle(98, 96, 5)
    return s

def maiden_tower(bg=BLUE):
    s = f'<path d="M16 98 C30 90 44 92 52 88 C64 82 82 86 104 98 Z" fill="{W}"/>'
    s += f'<path d="M30 30 Q52 23 74 30 L74 92 L30 92 Z" fill="{W}"/>'
    s += f'<path d="M74 42 L86 44 Q93 46 93 53 L93 92 L74 92 Z" fill="{W}"/>'
    s += f'<path d="M64 29 Q70 30 74 30 L74 92 L64 92 Z" fill="{PALE}"/>'
    s += f'<path d="M86 44 Q93 46 93 53 L93 92 L86 92 Z" fill="{PALE}"/>'
    for y, x1, x2 in ((40, 36, 66), (50, 40, 70), (60, 34, 62), (70, 44, 70), (50, 79, 89), (64, 78, 89), (78, 79, 89)):
        s += f'<path d="M{x1} {y} H{x2}" stroke="{bg}" stroke-width="3" stroke-linecap="round"/>'
    s += f'<path d="M45 92 V82 A6 6 0 0 1 57 82 V92 Z" fill="{bg}"/>'
    s += f'<rect x="48" y="48" width="4" height="7" rx="2" fill="{bg}" opacity="0"/>'
    s += sparkle(100, 22, 6) + sparkle(20, 50, 4)
    return s

def medallion(bg=BLUE):
    s = diamond(60, 60, 50, MID)
    s += star8(60, 60, 42, W)
    s += star8(60, 60, 29, SKY)
    s += diamond(60, 60, 20, W)
    s += diamond(60, 60, 11, bg)
    s += f'<rect x="57" y="57" width="6" height="6" fill="{W}" transform="rotate(45 60 60)"/>'
    for a in range(4):
        s += f'<g transform="rotate({a*90} 60 60)"><rect x="56.5" y="21" width="7" height="7" fill="{bg}" transform="rotate(45 60 24.5)"/></g>'
    for a in range(4):
        s += f'<g transform="rotate({a*90+45} 60 60)"><circle cx="60" cy="27" r="3" fill="{bg}"/></g>'
    return s

def tar(bg=BLUE):
    b = f'<rect x="-3.5" y="-56" width="7" height="58" rx="3" fill="{W}"/>'
    b += f'<rect x="-6" y="-70" width="12" height="17" rx="5" fill="{W}"/>'
    for y in (-66, -60):
        b += f'<rect x="-11" y="{y-1.5}" width="22" height="3.5" rx="1.75" fill="{W}"/>'
    b += f'<circle cx="0" cy="8" r="13" fill="{W}"/><circle cx="0" cy="30" r="19" fill="{W}"/>'
    b += f'<circle cx="0" cy="31" r="13.5" fill="{bg}"/>'
    b += f'<rect x="-9" y="29.5" width="18" height="3" rx="1.5" fill="{W}"/>'
    b += f'<path d="M-1.2 -52 V30 M1.2 -52 V30" stroke="{bg}" stroke-width="0.9"/>'
    b += f'<circle cx="0" cy="8" r="3" fill="{bg}"/>'
    s = f'<g transform="translate(58 68) rotate(38)">{b}</g>'
    s += sparkle(24, 28, 6)
    return s

BUTA = "M58 102 C33 102 20 84 25 64 C30 46 50 40 62 33 C73 27 78 19 73 8 C89 14 98 34 95 56 C92 82 79 102 58 102 Z"
def paisley(bg=BLUE):
    s = f'<path d="{BUTA}" fill="{W}"/>'
    s += f'<path d="{BUTA}" fill="none" stroke="{bg}" stroke-width="3" stroke-linecap="round" stroke-dasharray="0 7" transform="translate(60 70) scale(0.78) translate(-60 -70)"/>'
    s += f'<path d="{BUTA}" fill="{SKY}" transform="translate(62 74) scale(0.52) translate(-60 -70)"/>'
    for i in range(8):
        s += f'<ellipse cx="62" cy="67" rx="3.4" ry="7" fill="{W}" transform="rotate({i*45} 62 76)"/>'
    s += f'<circle cx="62" cy="76" r="5" fill="{bg}"/><circle cx="62" cy="76" r="2" fill="{W}"/>'
    return s

def samovar(bg=BLUE):
    s = f'<path d="M50 22 C50 14 70 14 70 22 L70 26 L50 26 Z" fill="{W}"/>'
    s += f'<circle cx="60" cy="12" r="3" fill="{W}"/>'
    s += f'<path d="M70 21 L79 16 L77 21 L70 25 Z" fill="{W}"/>'
    s += f'<path d="M50 19 C42 19 42 26 49 26" fill="none" stroke="{W}" stroke-width="3"/>'
    s += f'<rect x="56" y="26" width="8" height="5" fill="{W}"/>'
    s += f'<path d="M40 31 H80 L77 38 H43 Z" fill="{W}"/>'
    s += f'<path d="M37 40 H83 C95 52 94 72 80 82 H40 C26 72 25 52 37 40 Z" fill="{W}"/>'
    s += f'<path d="M30 46 C18 46 18 62 30 64" fill="none" stroke="{W}" stroke-width="5" stroke-linecap="round"/>'
    s += f'<path d="M90 46 C102 46 102 62 90 64" fill="none" stroke="{W}" stroke-width="5" stroke-linecap="round"/>'
    s += f'<path d="M36 47 H84" stroke="{SKY}" stroke-width="4"/>'
    s += f'<circle cx="60" cy="60" r="7" fill="{bg}"/><path d="M57 63 L60 74 L63 63 Z" fill="{bg}"/>'
    s += f'<rect x="50" y="82" width="20" height="6" fill="{W}"/>'
    s += f'<path d="M44 98 L50 88 H70 L76 98 Z" fill="{W}"/>'
    s += f'<rect x="40" y="97" width="40" height="5" rx="2.5" fill="{W}"/>'
    return s

def tea(bg=BLUE):
    glass = "M41 36 H79 C79 46 67 51 67 60 C67 70 82 74 80 88 H40 C38 74 53 70 53 60 C53 51 41 46 41 36 Z"
    s = f'<path d="M20 94 C20 86 100 86 100 94 C100 102 20 102 20 94 Z" fill="{W}"/>'
    s += f'<ellipse cx="60" cy="92" rx="26" ry="3.2" fill="{bg}"/>'
    s += f'<path d="{glass}" fill="{W}"/>'
    s += f'<path d="M46 45 H74 C73 51 63 54 63 61 C63 69 77 73 75 84 H45 C43 73 57 69 57 61 C57 54 47 51 46 45 Z" fill="{SKY}"/>'
    s += f'<path d="M46 45 H74 C74 47 73 49 72 50 H48 C47 49 46 47 46 45 Z" fill="{bg}" opacity="0.35"/>'
    s += f'<path d="M45 42 C47 50 54 53 55 58" fill="none" stroke="{PALE}" stroke-width="2" stroke-linecap="round"/>'
    s += f'<rect x="40" y="33" width="40" height="5" rx="2.5" fill="{W}"/>'
    for x in (52, 60, 68):
        s += f'<path d="M{x} 28 C{x-5} 22 {x+5} 18 {x} 10" fill="none" stroke="{W}" stroke-width="2.6" stroke-linecap="round"/>'
    s += sparkle(96, 30, 6)
    return s

def pomegranate(bg=BLUE):
    s = f'<path d="M50 30 L52 20 L56 26 L60 17 L64 26 L68 20 L70 30 Z" fill="{W}"/>'
    s += f'<circle cx="60" cy="64" r="34" fill="{W}"/>'
    s += f'<circle cx="60" cy="66" r="23" fill="{bg}"/>'
    for dy in range(-3, 4):
        for dx in range(-3, 4):
            x, y = 60 + dx * 7 + (3.5 if dy % 2 else 0), 66 + dy * 6.4
            if (x - 60) ** 2 + (y - 66) ** 2 < 19 ** 2:
                c = W if (dx + dy) % 3 == 0 else SKY
                s += f'<ellipse cx="{x:.1f}" cy="{y:.1f}" rx="3" ry="3.4" fill="{c}"/>'
    return s

def flame_towers(bg=BLUE, w=120, h=120, ground=True):
    cid = uid("ft")
    def tower(x, tw, th, base):
        return (f"M{x} {base} L{x} {base-th*0.3:.1f} C{x} {base-th*0.72:.1f} {x+tw*0.5:.1f} {base-th*0.94:.1f} {x+tw*0.66:.1f} {base-th} "
                f"C{x+tw*0.95:.1f} {base-th*0.66:.1f} {x+tw} {base-th*0.42:.1f} {x+tw} {base} Z")
    base = 100
    tw = [(16, 26, 54), (46, 30, 82), (82, 26, 60)]
    paths = "".join(f'<path d="{tower(x, a, b, base)}"/>' for x, a, b in tw)
    s = f'<defs><clipPath id="{cid}">{paths}</clipPath></defs>'
    s += "".join(f'<path d="{tower(x, a, b, base)}" fill="{W}"/>' for x, a, b in tw)
    lines = "".join(f'<rect x="0" y="{y}" width="120" height="2.2" fill="{PALE}"/>' for y in range(26, 100, 6))
    s += f'<g clip-path="url(#{cid})">{lines}'
    s += "".join(f'<rect x="{x+a*0.55:.1f}" y="0" width="{a*0.45:.1f}" height="120" fill="{SKY}" opacity="0.35"/>' for x, a, b in tw)
    s += "</g>"
    if ground:
        s += f'<path d="M0 100 C14 92 26 96 36 92 C48 86 60 94 74 90 C88 86 100 94 120 92 V120 H0 Z" fill="{MID}"/>'
        s += f'<path d="M0 108 C20 100 40 106 60 102 C80 98 100 104 120 100 V120 H0 Z" fill="{SKY}" opacity="0.6"/>'
    s += sparkle(104, 22, 5)
    return s

ICONS = [("khari-bulbul", flower), ("maiden-tower", maiden_tower), ("carpet-medallion", medallion),
         ("tar", tar), ("buta", paisley), ("samovar", samovar), ("armudu-tea", tea),
         ("pomegranate", pomegranate), ("flame-towers", flame_towers)]

def icon_tile(name, fn, x=0, y=0, size=120, bg=BLUE, radius=20):
    cid = uid("tile")
    k = size / 120
    clip = f'<defs><clipPath id="{cid}"><rect width="120" height="120" rx="{radius}"/></clipPath></defs>'
    body = f'<rect id="bg" width="120" height="120" rx="{radius}" fill="{bg}"/>'
    body += f'<circle cx="104" cy="112" r="40" fill="{MID}" opacity="0.5"/>' if name != "flame-towers" else ""
    body += g("glyph", fn(bg))
    return g(name, clip + f'<g clip-path="url(#{cid})">{body}</g>', f"translate({x} {y}) scale({k:g})")

# ---------------------------------------------------------------- scene pieces for compositions
def mountains():
    s = f'<path d="M0 92 L34 44 L52 66 L74 30 L120 92 Z" fill="{W}"/>'
    s += f'<path d="M24 58 L34 44 L44 56 L39 60 L34 54 L29 62 Z" fill="{W}"/><path d="M0 92 L34 44 L38 52 L22 92 Z" fill="{PALE}"/>'
    s += f'<path d="M74 30 L80 38 L76 92 L52 66 Z" fill="{PALE}"/>'
    s += f'<path d="M34 44 L44 58 L38 56 L34 62 L30 57 L26 59 Z" fill="{BLUE}" opacity="0"/>'
    s += f'<path d="M0 88 C18 76 30 84 44 80 C58 74 70 84 86 78 C100 74 110 80 120 78 V120 H0 Z" fill="{MID}"/>'
    s += f'<path d="M0 100 C20 92 36 100 56 94 C76 88 96 98 120 92 V120 H0 Z" fill="{SKY}" opacity="0.7"/>'
    return s

def rhombs():
    s = ""
    for i in range(5):
        x = i * 30
        s += diamond(x, 50, 30, SKY if i % 2 == 0 else MID)
    return s

def carpet():
    # flying carpet in a 160x100 box, drawn as a flat skewed rug
    rug = f'<rect x="0" y="0" width="140" height="64" rx="3" fill="{W}"/>'
    rug += f'<rect x="7" y="7" width="126" height="50" fill="{BLUE}"/>'
    for i in range(14):
        rug += diamond(12 + i * 9.2, 4.5 if False else 7, 2.4, SKY)
    rug += f'<rect x="12" y="12" width="116" height="40" fill="{W}"/>'
    rug += f'<rect x="16" y="16" width="108" height="32" fill="{SKY}"/>'
    rug += f'<g transform="translate(70 32) scale(0.44) translate(-60 -60)">{star8(60,60,42,W)}{star8(60,60,29,BLUE)}{diamond(60,60,18,W)}{diamond(60,60,9,SKY)}</g>'
    for cx in (34, 106):
        rug += diamond(cx, 32, 10, BLUE) + diamond(cx, 32, 5, W)
    fr = "".join(f'<rect x="{-6}" y="{4 + i*5.6:.1f}" width="6" height="2.2" rx="1.1" fill="{W}"/><rect x="140" y="{4 + i*5.6:.1f}" width="6" height="2.2" rx="1.1" fill="{W}"/>' for i in range(10))
    return f'<g transform="translate(10 40) skewY(-10) skewX(-12)">{fr}{rug}</g>'

def round_badge(cx, cy, r, inner, bg=BLUE):
    k = r * 1.5 / 120
    s = f'<circle cx="{cx}" cy="{cy}" r="{r+6}" fill="{W}"/><circle cx="{cx}" cy="{cy}" r="{r}" fill="{bg}"/>'
    cid = uid("badge")
    s += f'<defs><clipPath id="{cid}"><circle cx="{cx}" cy="{cy}" r="{r}"/></clipPath></defs>'
    s += f'<g clip-path="url(#{cid})"><g transform="translate({cx - 60*k:.2f} {cy - 60*k + r*0.08:.2f}) scale({k:.4f})">{inner}</g>'
    s += f'<path d="M{cx-r} {cy+r*0.62} C{cx-r*0.5} {cy+r*0.42} {cx-r*0.1} {cy+r*0.56} {cx+r*0.2} {cy+r*0.46} C{cx+r*0.5} {cy+r*0.38} {cx+r*0.8} {cy+r*0.5} {cx+r} {cy+r*0.5} V{cy+r} H{cx-r} Z" fill="{MID}"/>'
    return s + "</g>"

def cell(name, x, y, w, h, bg, inner_fn, fit="contain", pad=0.0):
    """A rectangular tile with a 120-box glyph scaled into it."""
    cid = uid("cell")
    side = min(w, h) if fit == "contain" else max(w, h)
    k = side * (1 - pad) / 120
    gx, gy = x + (w - 120 * k) / 2, y + (h - 120 * k) / 2
    s = f'<defs><clipPath id="{cid}"><rect x="{x}" y="{y}" width="{w}" height="{h}"/></clipPath></defs>'
    s += f'<g clip-path="url(#{cid})"><rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{bg}"/>'
    s += f'<g transform="translate({gx:.2f} {gy:.2f}) scale({k:.4f})">{inner_fn(bg)}</g></g>'
    return g(name, s)

def svg(w, h, body, title):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" fill="none">'
            f'<title>{title}</title>{body}</svg>\n')

def composition_a():
    W_, H_ = 560, 420; gap = 4
    s = f'<rect width="{W_}" height="{H_}" fill="{NAVY}"/>'
    s += cell("rhombs", 0, 0, 196, 140, BLUE, lambda bg: rhombs(), fit="cover")
    s += cell("flame-towers", 364 + gap, 0, 192, 140, BLUE, lambda bg: flame_towers(bg), fit="cover")
    s += cell("buta", 0, 140 + gap, 140, 276 - gap, BLUE, paisley, pad=0.05)
    s += cell("khari-bulbul", 364 + gap, 140 + gap, 192, 136, MID, flower, pad=0.05)
    s += cell("medallion", 140 + gap, 280 + gap, 140 - gap, 136, MID, medallion, pad=0.15)
    s += cell("carpet", 280 + gap, 280 + gap, 276, 136, BLUE, lambda bg: f'<g transform="translate(-6 4) scale(0.86)">{carpet()}</g>', fit="cover")
    s += cell("centre", 196 + gap, 0, 168, 140 + gap, BLUE, lambda bg: "", fit="cover")
    s += cell("centre-low", 140 + gap, 144, 224, 136, BLUE, lambda bg: "", fit="cover")
    s += g("maiden-tower-badge", round_badge(266, 148, 100, maiden_tower(BLUE)))
    s += sparkle(208, 40, 8) + sparkle(348, 230, 6) + sparkle(160, 270, 5)
    s += f'<path d="M0 {H_} V{H_-24} C40 {H_-46} 90 {H_-40} 120 {H_-20} C150 {H_-44} 210 {H_-40} 232 {H_} Z" fill="{W}"/>'
    s += f'<path d="M420 {H_} C440 {H_-30} 500 {H_-34} 560 {H_-18} V{H_} Z" fill="{W}"/>'
    return W_, H_, s

def composition_b():
    W_, H_ = 420, 600; gap = 4
    s = f'<rect width="{W_}" height="{H_}" fill="{NAVY}"/>'
    s += cell("mountains", 0, 0, 230, 220, BLUE, lambda bg: mountains(), fit="cover")
    s += cell("medallion", 230 + gap, 0, 186, 170, BLUE, medallion, pad=0.12)
    s += cell("tar", 0, 220 + gap, 150, 376, BLUE, tar, pad=0.0)
    s += cell("mid", 150 + gap, 220 + gap, 266, 130, MID, lambda bg: "", fit="cover")
    s += cell("armudu-tea", 150 + gap, 354 + gap, 136, 242, BLUE, tea, pad=0.0)
    s += cell("pomegranate", 290 + gap, 354 + gap, 126, 242, MID, pomegranate, pad=0.0)
    s += cell("right-mid", 230 + gap, 170 + gap, 186, 50 + gap, BLUE, lambda bg: "", fit="cover")
    s += g("maiden-tower-badge", round_badge(290, 290, 92, maiden_tower(BLUE)))
    s += sparkle(120, 270, 9) + sparkle(250, 400, 6) + sparkle(390, 220, 5)
    s += f'<path d="M0 {H_} V{H_-30} C30 {H_-52} 70 {H_-44} 96 {H_-18} C110 {H_-6} 130 {H_-4} 150 {H_} Z" fill="{W}"/>'
    s += f'<path d="M296 {H_} C330 {H_-40} 380 {H_-40} 420 {H_-24} V{H_} Z" fill="{SKY}"/>'
    return W_, H_, s

def composition_c():
    W_, H_ = 520, 600; gap = 4
    s = f'<rect width="{W_}" height="{H_}" fill="{NAVY}"/>'
    def petals(bg):
        p = "M0 0 C22 -12 34 -44 0 -72 C-34 -44 -22 -12 0 0 Z"
        out = f'<rect x="-20" y="-20" width="160" height="160" fill="{bg}"/>'
        for a, c in ((45, W), (135, SKY), (225, W), (315, SKY)):
            out += f'<path d="{p}" fill="{c}" transform="translate(60 60) rotate({a})"/>'
        return out
    s += cell("petals", 0, 0, 180, 180, BLUE, petals, fit="cover")
    s += cell("left-mid", 0, 180 + gap, 180, 176, MID, lambda bg: sparkle(60, 50, 10), fit="cover")
    s += cell("flame-towers", 180 + gap, 0, 336, 356 + gap, BLUE, lambda bg: flame_towers(bg), fit="cover")
    s += cell("khari-bulbul", 0, 360 + gap, 250, 236, BLUE, flower, pad=0.0)
    s += cell("armudu-tea", 250 + gap, 360 + gap, 266, 236, MID, tea, pad=0.1)
    s += g("carpet", f'<g transform="translate(196 214) scale(1.5)">{carpet()}</g>')
    s += f'<path d="M{W_} 200 C470 240 480 320 {W_} 380 Z" fill="{SKY}" opacity="0.6"/>'
    return W_, H_, s

def main():
    os.makedirs(f"{OUT}/icons", exist_ok=True); os.makedirs(f"{OUT}/compositions", exist_ok=True)
    for name, fn in ICONS:
        open(f"{OUT}/icons/{name}.svg", "w").write(svg(120, 120, icon_tile(name, fn), name))
    comps = [("mosaic-landscape", composition_a), ("mosaic-portrait", composition_b), ("mosaic-tall", composition_c)]
    built = []
    for name, fn in comps:
        w, h, body = fn()
        open(f"{OUT}/compositions/{name}.svg", "w").write(svg(w, h, g(name, body), name))
        built.append((name, w, h, body))
    # one sheet with everything, for a single drag into Figma
    sheet = f'<rect id="board" width="1660" height="900" fill="{W}"/>'
    for i, (name, fn) in enumerate(ICONS):
        sheet += icon_tile(name, fn, 40 + i * 180, 40, 160)
    x = 40
    for name, w, h, body in built:
        sheet += g(name, body, f"translate({x} 260)")
        x += w + 40
    open(f"{OUT}/azerbaijan-kit.svg", "w").write(svg(x, 900, sheet, "Azerbaijan icon kit"))

main()
