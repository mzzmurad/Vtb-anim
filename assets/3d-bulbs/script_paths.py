"""Hand-drawn filament paths: each label is a few wire pieces, each on a lead.

Units: glyph height = 1.0, baseline at y = 0. Points are control points of a
centripetal Catmull-Rom spline; the italic slant is applied afterwards.
"""
import numpy as np


def ellipse(cx, cy, rx, ry, a0, a1, step=20):
    """Points along an ellipse from angle a0 to a1 (degrees, CCW if a1 > a0)."""
    n = max(3, int(abs(a1 - a0) / step) + 1)
    a = np.radians(np.linspace(a0, a1, n))
    return [(cx + rx * np.cos(t), cy + ry * np.sin(t)) for t in a]


def loop(cx, cy, rx, ry, start=90, overlap=14, step=15):
    """A closed ring of wire that starts (and slightly overlaps) at `start` deg."""
    return ellipse(cx, cy, rx, ry, start, start + 360 + overlap, step)


# Each label is a list of wire pieces: (points, lead, z). `lead` says which
# end hangs from a lead wire ("start"/"end"/None); `z` pushes a piece in
# front of another where two separate pieces cross.
# One continuous, swirly wire per label: the digits keep their plain shapes
# so they read at a glance, and the curls live in the joins, the entry
# stroke and the tail.

def join_curl(x0, x1, y=0.0, depth=0.07):
    """Connector from the bottom of one glyph to the next: a soft swash that
    dips just below the baseline."""
    m = (x0 + x1) / 2
    return [(x0 + 0.07, y - 0.02), (m, y - depth), (x1 - 0.07, y - 0.02)]


def label_100000_manat():
    p = []
    # entry swirl, then "1": flag up, straight down
    p += [(-0.50, 0.40), (-0.42, 0.52), (-0.30, 0.52), (-0.28, 0.42), (-0.36, 0.38),
          (-0.40, 0.48), (-0.28, 0.66), (-0.08, 0.84), (0.13, 1.0),
          (0.13, 0.66), (0.13, 0.33), (0.13, 0.03)]
    zeros = [0.70, 1.36]
    p += join_curl(0.13, zeros[0])
    p += ellipse(zeros[0], 0.5, 0.25, 0.5, -90, 270, 15)
    p += join_curl(zeros[0], zeros[1])
    p += ellipse(zeros[1], 0.5, 0.25, 0.5, -90, 270, 15)
    # period: a small ring on the baseline
    p += [(1.52, 0.0)] + ellipse(1.68, 0.085, 0.085, 0.085, -90, 270, 30) + [(1.84, 0.0)]
    zeros = [2.12, 2.78, 3.44]
    p += ellipse(zeros[0], 0.5, 0.25, 0.5, -90, 270, 15)
    p += join_curl(zeros[0], zeros[1])
    p += ellipse(zeros[1], 0.5, 0.25, 0.5, -90, 270, 15)
    p += join_curl(zeros[1], zeros[2])
    p += ellipse(zeros[2], 0.5, 0.25, 0.5, -90, 270, 15)
    # manat: up the left leg, over the arch, down the right leg; then a tail
    # swings out right and up, curls over the top and drops straight down
    # through the arch as the stem
    cx = 4.20
    p += join_curl(zeros[2], cx - 0.34)[:-1] + [(cx - 0.35, 0.04), (cx - 0.35, 0.22)]
    p += ellipse(cx, 0.42, 0.35, 0.42, 180, 0, 15)
    # right leg down into a small curled tail
    p += [(cx + 0.35, 0.22), (cx + 0.35, 0.03), (cx + 0.42, -0.06), (cx + 0.54, -0.02),
          (cx + 0.58, 0.10), (cx + 0.50, 0.16)]
    # the stem: a straight stroke through the middle of the arch, from the
    # baseline to well above it, with a curl on top (hangs from a lead there)
    stem = [(cx - 0.02, -0.10), (cx, 0.20), (cx, 0.60), (cx, 1.00), (cx, 1.20),
            (cx + 0.05, 1.32), (cx + 0.16, 1.35), (cx + 0.22, 1.26)]
    return [(p, "start", 0.0), (stem, "end", 1.3)]



def label_26x():
    p = []
    # "2": curled start, round top, diagonal, small loop at the corner, base
    p += [(0.16, 0.62), (0.04, 0.64), (0.02, 0.76), (0.12, 0.92), (0.30, 1.00),
          (0.48, 0.95), (0.57, 0.78), (0.52, 0.58), (0.36, 0.40), (0.16, 0.20),
          (0.03, 0.04), (-0.02, -0.04), (0.06, -0.06), (0.10, 0.02), (0.24, 0.02),
          (0.44, 0.0), (0.60, 0.02)]
    # rise into the "6" at its belly, round the belly, then up the back to a
    # curled top
    c = 1.04
    p += [(0.70, 0.10), (c - 0.24, 0.30)]
    p += ellipse(c, 0.28, 0.25, 0.28, 160, -200, 20)
    p += [(c - 0.24, 0.44), (c - 0.22, 0.66), (c - 0.12, 0.88), (c + 0.04, 1.0),
          (c + 0.20, 0.98), (c + 0.28, 0.88)]
    p += [(c + 0.30, 0.80), (c + 0.24, 0.72), (c + 0.18, 0.78)]   # curl off the 6
    # "x": its own swirly stroke: hooked start, "\\" down, loop under, "/" up,
    # curl at the top right (hangs from a lead there)
    x = 1.58
    xs = [(x - 0.12, 0.46), (x - 0.10, 0.60), (x + 0.0, 0.64), (x + 0.06, 0.56),
          (x + 0.18, 0.38), (x + 0.32, 0.18), (x + 0.42, 0.04), (x + 0.48, -0.05),
          (x + 0.40, -0.13), (x + 0.22, -0.13), (x + 0.06, -0.06), (x + 0.06, 0.04),
          (x + 0.16, 0.20), (x + 0.28, 0.40), (x + 0.40, 0.58), (x + 0.52, 0.66),
          (x + 0.58, 0.56), (x + 0.50, 0.50)]
    return [(p, "start", 0.0), (xs, "end", 0.0)]



def label_0pct():
    p = []
    # curled start into the top of the "0", round it, out of the top
    p += [(0.10, 0.86), (0.14, 0.98), (0.26, 1.02)]
    p += ellipse(0.30, 0.50, 0.28, 0.50, 95, 95 + 360, 15)
    # over to the upper ring, round it, up to the top of the slash
    p += [(0.40, 1.02), (0.58, 1.0), (0.74, 0.88)]
    p += ellipse(0.90, 0.80, 0.14, 0.17, 160, 160 - 360, 25)
    p += [(1.10, 0.86), (1.30, 0.98), (1.40, 1.02)]
    # down the slash, curl at its foot, along to the lower ring, round it,
    # and out in a curled tail
    p += [(1.20, 0.68), (1.00, 0.34), (0.82, 0.04), (0.76, -0.04), (0.84, -0.08),
          (0.98, -0.04), (1.14, 0.0), (1.30, 0.02)]
    p += ellipse(1.32, 0.20, 0.14, 0.18, -95, 265, 25)
    p += [(1.46, 0.04), (1.60, 0.06), (1.70, 0.18), (1.64, 0.28), (1.56, 0.22)]
    return [(p, "start", 0.0)]


LABELS = {
    "100000_manat": label_100000_manat,
    "26x": label_26x,
    "0pct": label_0pct,
}


def catmull_rom(points, samples_per_seg=24, alpha=0.5):
    """Centripetal Catmull-Rom spline through the points."""
    P = np.asarray(points, float)
    P = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        t0 = 0.0
        t1 = t0 + max(np.linalg.norm(p1 - p0), 1e-6) ** alpha
        t2 = t1 + max(np.linalg.norm(p2 - p1), 1e-6) ** alpha
        t3 = t2 + max(np.linalg.norm(p3 - p2), 1e-6) ** alpha
        for t in np.linspace(t1, t2, samples_per_seg, endpoint=False):
            a1 = (t1 - t) / (t1 - t0) * p0 + (t - t0) / (t1 - t0) * p1
            a2 = (t2 - t) / (t2 - t1) * p1 + (t - t1) / (t2 - t1) * p2
            a3 = (t3 - t) / (t3 - t2) * p2 + (t - t2) / (t3 - t2) * p3
            b1 = (t2 - t) / (t2 - t0) * a1 + (t - t0) / (t2 - t0) * a2
            b2 = (t3 - t) / (t3 - t1) * a2 + (t - t1) / (t3 - t1) * a3
            out.append((t2 - t) / (t2 - t1) * b1 + (t - t1) / (t2 - t1) * b2)
    out.append(P[-2])
    return np.array(out)


def resample(path, spacing):
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
    n = max(2, int(d[-1] / spacing) + 1)
    s = np.linspace(0, d[-1], n)
    return np.column_stack([np.interp(s, d, path[:, k]) for k in range(path.shape[1])])


def label_curves(name, slant=0.15):
    """Smooth 2D centrelines (glyph units), one per wire piece, as
    (curve, lead, z) with a light italic slant, centred on x = 0 and on the
    glyph band vertically."""
    pieces = LABELS[name]()
    cs = [catmull_rom(p) for p, _, _ in pieces]
    for c in cs:
        c[:, 0] += slant * c[:, 1]
    allp = np.vstack(cs)
    dx = (allp[:, 0].min() + allp[:, 0].max()) / 2
    for c in cs:
        c[:, 0] -= dx
        c[:, 1] -= 0.5
    return [(c, lead, z) for c, (_, lead, z) in zip(cs, pieces)]


if __name__ == "__main__":
    import sys
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axs = plt.subplots(3, 1, figsize=(12, 14), facecolor="black")
    for ax, n in zip(axs, LABELS):
        for c, lead, _ in label_curves(n):
            ax.plot(c[:, 0], c[:, 1], color="#ffcc55", lw=3)
            if lead:
                ax.plot(*(c[0] if lead == "start" else c[-1]), "o", color="cyan")
            ax.plot(*c[-1], "o", color="magenta")
        ax.set_aspect("equal"); ax.axis("off"); ax.set_facecolor("black")
    plt.savefig(sys.argv[1] if len(sys.argv) > 1 else "paths.png", dpi=80, facecolor="black")
