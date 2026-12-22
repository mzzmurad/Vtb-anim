"""Filament text from the Sacramento script font (SIL Open Font License,
fonts/Sacramento-Regular.ttf).

Each character is rendered large, skeletonised to its centreline and traced
into smooth wire pieces. Neighbouring characters are then joined with thin
baseline strokes, so the text reads as one connected piece of handwriting.
The font has no manat sign, so the ₼ is drawn to match; the period becomes a
small ring so it is visible as a wire.

label_curves(name) -> [(curve Nx2 in glyph units, lead, z)], where glyph
units put the digits' height at 1 and their middle at y = 0.
"""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from skimage.morphology import skeletonize

FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts", "Sacramento-Regular.ttf")
SIZE = 420            # render size in px; larger = cleaner skeleton

TEXTS = {"100000_manat": "100.000₼", "26x": "26x", "0pct": "0%"}
CONDENSE = {"100.000₼": 0.86}      # slightly narrower letters so it fits the flask

N8 = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]


# ------------------------------------------------------------ skeleton -> paths
def _neighbours(sk, y, x):
    h, w = sk.shape
    return [(y + dy, x + dx) for dy, dx in N8
            if 0 <= y + dy < h and 0 <= x + dx < w and sk[y + dy, x + dx]]


def _prune(sk, min_len):
    """Remove short spurs (end-point branches) left by skeletonisation."""
    sk = sk.copy()
    for _ in range(3):
        ys, xs = np.nonzero(sk)
        ends = [(y, x) for y, x in zip(ys, xs) if len(_neighbours(sk, y, x)) == 1]
        changed = False
        for e in ends:
            path, cur, prev = [e], e, None
            while True:
                nb = [n for n in _neighbours(sk, *cur) if n != prev and n not in path]
                if len(nb) != 1:
                    break
                prev, cur = cur, nb[0]
                if len(_neighbours(sk, *cur)) > 2:   # reached a junction
                    break
                path.append(cur)
                if len(path) > min_len:
                    break
            if len(path) <= min_len and len(_neighbours(sk, *cur)) > 2:
                for p in path:
                    sk[p] = False
                changed = True
        if not changed:
            break
    return skeletonize(sk)


def _trace(sk):
    """Split a skeleton into polylines between end points / junctions, plus
    closed loops."""
    sk = sk.copy()
    deg = {}
    ys, xs = np.nonzero(sk)
    for y, x in zip(ys, xs):
        deg[(y, x)] = len(_neighbours(sk, y, x))
    nodes = {p for p, d in deg.items() if d != 2}
    used = set()
    paths = []

    def walk(start, nxt):
        path = [start, nxt]
        prev, cur = start, nxt
        while cur not in nodes:
            nb = [n for n in _neighbours(sk, *cur) if n != prev and (min(cur, n), max(cur, n)) not in used]
            if not nb:
                break
            used.add((min(cur, nb[0]), max(cur, nb[0])))
            prev, cur = cur, nb[0]
            path.append(cur)
            if cur == start:
                break
        return path

    for n in nodes:
        for nb in _neighbours(sk, *n):
            e = (min(n, nb), max(n, nb))
            if e in used:
                continue
            used.add(e)
            paths.append(walk(n, nb))
    # pure loops (e.g. an "0" with no junction)
    left = {p for p in deg if p not in nodes}
    for p in [q for path in paths for q in path]:
        left.discard(p)
    while left:
        s = left.pop()
        nb = _neighbours(sk, *s)
        if not nb:
            continue
        used.add((min(s, nb[0]), max(s, nb[0])))
        path = walk(s, nb[0])
        for q in path:
            left.discard(q)
        paths.append(path + [s])
    out = []
    for path in paths:
        if len(path) < 4:
            continue
        a = np.array([(x, y) for y, x in path], float)
        out.append(a)
    return out


def _smooth(p, win=9):
    if len(p) < win + 2:
        return p
    closed = np.linalg.norm(p[0] - p[-1]) < 2.5
    k = np.ones(win) / win
    if closed:
        q = np.vstack([p[-win:], p, p[:win]])
        s = np.column_stack([np.convolve(q[:, i], k, "same") for i in (0, 1)])[win:-win]
        s[-1] = s[0]
        return s
    s = np.column_stack([np.convolve(np.pad(p[:, i], win // 2, mode="edge"), k, "valid")
                         for i in (0, 1)])
    s[0], s[-1] = p[0], p[-1]
    return s


# ------------------------------------------------------------ per character
def _glyph_paths(ch, font):
    """Centreline paths for one character, in px with y down, origin at the
    pen position on the baseline."""
    asc, desc = font.getmetrics()
    W = int(font.getlength(ch)) + SIZE
    im = Image.new("L", (W, asc + desc + 40))
    ImageDraw.Draw(im).text((SIZE // 2, 20), ch, font=font, fill=255)
    m = np.array(im) > 110
    sk = _prune(skeletonize(m), min_len=int(SIZE * 0.06))
    paths = [_smooth(p) for p in _trace(sk)]
    for p in paths:
        p[:, 0] -= SIZE // 2
        p[:, 1] -= 20 + asc          # baseline at y = 0, y down
    return paths


def _ring(cx, cy, r, start=-90, n=40):
    a = np.radians(np.linspace(start, start + 360, n))
    return np.column_stack([cx + r * np.cos(a), cy + r * np.sin(a)])


def _bezier(p0, p1, p2, p3, n=40):
    t = np.linspace(0, 1, n)[:, None]
    return ((1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * p1
            + 3 * (1 - t) * t ** 2 * p2 + t ** 3 * p3)


def _bottom_point(paths, side, band):
    """Leftmost / rightmost skeleton point in the bottom band of a glyph."""
    pts = np.vstack(paths)
    yb = pts[:, 1].max()
    cand = pts[pts[:, 1] > yb - band]
    return cand[cand[:, 0].argmin()] if side == "left" else cand[cand[:, 0].argmax()]


def build_text(text):
    font = ImageFont.truetype(FONT, SIZE)
    digit_h = -_glyph_paths("0", font)[0][:, 1].min()       # height of a "0"
    glyphs, x = [], 0.0
    for ch in text:
        if ch == ".":
            r = digit_h * 0.055
            g = [_ring(x + digit_h * 0.10, -r * 1.05, r)]
            adv = digit_h * 0.26
        elif ch == "₼":
            # arch + stem, drawn to sit with Sacramento's round, upright digits
            w, h = digit_h * 0.62, digit_h
            x0 = x + digit_h * 0.06
            a = np.radians(np.linspace(180, 0, 40))
            arch = np.column_stack([x0 + w / 2 + w / 2 * np.cos(a),
                                    -0.48 * h - 0.50 * h * np.sin(a)])
            arch = np.vstack([[x0, 0], [x0, -0.24 * h], arch, [x0 + w, -0.24 * h], [x0 + w, 0]])
            stem = np.array([[x0 + w / 2, 0.02 * h], [x0 + w / 2, -1.18 * h]])
            g = [arch, stem]
            adv = w + digit_h * 0.1
        else:
            g = _glyph_paths(ch, font)
            adv = font.getlength(ch)
            if ch == "x":                     # Sacramento's x is tiny; enlarge it
                k = 1.45
                x0 = min(p[:, 0].min() for p in g)
                g = [np.column_stack([x0 + (p[:, 0] - x0) * k, p[:, 1] * k]) for p in g]
                adv *= k
            g = [p + [x, 0] for p in g]
        glyphs.append((ch, g))
        x += adv

    k = CONDENSE.get(text, 1.0)
    glyphs = [(ch, [np.column_stack([p[:, 0] * k, p[:, 1]]) for p in g]) for ch, g in glyphs]
    pieces = []
    for ch, g in glyphs:
        pieces += g
    # connectors: bottom-right of each glyph to bottom-left of the next, as a
    # thin stroke that dips just below the baseline
    band = digit_h * 0.25
    for (c1, g1), (c2, g2) in zip(glyphs[:-1], glyphs[1:]):
        a = _bottom_point(g1, "right", band)
        b = _bottom_point(g2, "left", band)
        if c2 == "₼":
            b = g2[0][0]                      # into the foot of the left leg
        if c1 == "₼":
            a = g1[0][-1]
        d = b[0] - a[0]
        dip = digit_h * 0.06
        pieces.append(_bezier(a, a + [d * 0.35, dip], b - [d * 0.35, -dip], b))
    # "%": tie each ring to the nearer end of the slash so it is one piece
    for ch, g in glyphs:
        if ch != "%" or len(g) < 3:
            continue
        ext = [np.ptp(p[:, 0]) + np.ptp(p[:, 1]) for p in g]
        slash = g[int(np.argmax([np.ptp(p[:, 1]) / (1 + abs(np.linalg.norm(p[0] - p[-1]) < 3) * 9)
                                 for p in g]))]
        top, bot = (slash[0], slash[-1]) if slash[0][1] < slash[-1][1] else (slash[-1], slash[0])
        for ring in g:
            if ring is slash:
                continue
            c = ring.mean(0)
            end = top if c[1] < (top[1] + bot[1]) / 2 else bot
            j = int(np.argmin(np.linalg.norm(ring - end, axis=1)))
            a = ring[j]
            m = (a + end) / 2 + [0, -digit_h * 0.06 if end is top else digit_h * 0.06]
            pieces.append(_bezier(a, a + (m - a) * 0.8, end + (m - end) * 0.8, end, 20))
    # px (y down) -> glyph units (y up), digits 1 tall, centred
    out = []
    allp = np.vstack(pieces)
    cx = (allp[:, 0].min() + allp[:, 0].max()) / 2
    for p in pieces:
        q = np.column_stack([(p[:, 0] - cx) / digit_h, -p[:, 1] / digit_h - 0.5])
        out.append(q)
    return out


def label_curves(name):
    """Wire pieces plus where the two lead wires grab the text: a point near
    the top left and one near the top right (any point on the wire)."""
    pieces = build_text(TEXTS[name])
    allp = np.vstack(pieces)
    xmin, xmax = allp[:, 0].min(), allp[:, 0].max()
    res = [[p, None, 0.0] for p in pieces]
    for target_x in (xmin, xmax):
        best = None
        for k, p in enumerate(pieces):
            score = p[:, 1] - 1.2 * np.abs(p[:, 0] - target_x)
            i = int(np.argmax(score))
            if best is None or score[i] > best[0]:
                best = (score[i], k, i)
        _, k, i = best
        res[k][1] = i if res[k][1] is None else res[k][1]
        if res[k][1] != i:                       # both leads on one piece
            res.append([pieces[k][max(0, i - 1):i + 2], i - max(0, i - 1), 0.0])
    return [tuple(r) for r in res]


if __name__ == "__main__":
    import sys
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axs = plt.subplots(3, 1, figsize=(12, 10), facecolor="black")
    for ax, n in zip(axs, TEXTS):
        for c, lead, _ in label_curves(n):
            ax.plot(c[:, 0], c[:, 1], color="#ffcc55", lw=2.5)
            if lead is not None:
                ax.plot(*c[lead], "o", color="cyan")
        ax.set_aspect("equal"); ax.axis("off"); ax.set_facecolor("black")
    plt.savefig(sys.argv[1] if len(sys.argv) > 1 else "paths.png", dpi=80, facecolor="black")
