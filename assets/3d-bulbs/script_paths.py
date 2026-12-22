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
# Shapes are plain, upright handwriting so the text reads at a glance.

def label_100000_manat():
    p = []
    # "1": small flag, straight down
    p += [(-0.16, 0.74), (-0.02, 0.86), (0.13, 1.0), (0.13, 0.66), (0.13, 0.33), (0.13, 0.03)]
    p += [(0.22, -0.01), (0.40, 0.0)]
    # "0" "0", joined along the baseline
    for cx in (0.66, 1.26):
        p += ellipse(cx, 0.5, 0.24, 0.5, -90, 270, 15)
    # period: a small ring on the baseline, set apart
    p += ellipse(1.68, 0.085, 0.085, 0.085, -90, 270, 30)
    for cx in (2.10, 2.70, 3.30):
        p += ellipse(cx, 0.5, 0.24, 0.5, -90, 270, 15)
    # manat arch: up the left leg, over, down the right leg
    cx = 4.08
    p += [(3.56, 0.0), (3.72, 0.0), (cx - 0.34, 0.12), (cx - 0.34, 0.42)]
    p += ellipse(cx, 0.42, 0.34, 0.40, 180, 0, 15)
    p += [(cx + 0.34, 0.25), (cx + 0.34, 0.0)]
    stem = [(cx, -0.04), (cx, 0.40), (cx, 0.80), (cx, 1.20)]
    return [(p, "start", 0.0), (stem, "end", 1.3)]


def label_26x():
    two = [(0.04, 0.70), (0.12, 0.89), (0.30, 1.00), (0.48, 0.95), (0.57, 0.78),
           (0.52, 0.58), (0.36, 0.40), (0.16, 0.20), (0.02, 0.02), (0.20, 0.0),
           (0.42, 0.0), (0.62, 0.0)]
    c = 1.02
    six = [(c + 0.22, 0.90), (c + 0.10, 0.99), (c - 0.06, 0.95), (c - 0.20, 0.76),
           (c - 0.27, 0.46), (c - 0.26, 0.20), (c - 0.14, 0.03), (c + 0.02, 0.0),
           (c + 0.18, 0.06), (c + 0.26, 0.22), (c + 0.22, 0.42), (c + 0.06, 0.54),
           (c - 0.10, 0.52), (c - 0.22, 0.40), (c - 0.27, 0.28)]
    x = 1.50
    back = [(x, 0.62), (x + 0.16, 0.41), (x + 0.32, 0.21), (x + 0.48, 0.0)]
    fwd = [(x, 0.0), (x + 0.16, 0.21), (x + 0.32, 0.41), (x + 0.48, 0.62)]
    return [(two, "start", 0.0), (six, "start", 0.0),
            (back, "start", 0.0), (fwd, "end", 1.3)]


def label_0pct():
    zero = loop(0.30, 0.50, 0.28, 0.50, start=20)
    slash = [(0.76, 0.0), (0.96, 0.33), (1.16, 0.67), (1.36, 1.0)]
    ring_hi = loop(0.86, 0.80, 0.13, 0.17, start=0)
    ring_lo = loop(1.26, 0.20, 0.13, 0.17, start=0)
    return [(zero, "start", 0.0), (slash, "end", 0.0),
            (ring_hi, "start", 0.0), (ring_lo, "start", 0.0)]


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


def label_curves(name, slant=0.08):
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
        ax.set_aspect("equal"); ax.axis("off"); ax.set_facecolor("black")
    plt.savefig(sys.argv[1] if len(sys.argv) > 1 else "paths.png", dpi=80, facecolor="black")
