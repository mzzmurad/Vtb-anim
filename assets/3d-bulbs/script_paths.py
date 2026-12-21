"""Hand-drawn filament paths: each label is ONE continuous wire.

Units: glyph height = 1.0, baseline at y = 0. Points are control points of a
centripetal Catmull-Rom spline; the italic slant is applied afterwards.
"""
import numpy as np


def ellipse(cx, cy, rx, ry, a0, a1, step=20):
    """Points along an ellipse from angle a0 to a1 (degrees, CCW if a1 > a0)."""
    n = max(3, int(abs(a1 - a0) / step) + 1)
    a = np.radians(np.linspace(a0, a1, n))
    return [(cx + rx * np.cos(t), cy + ry * np.sin(t)) for t in a]


def zero(cx, w=0.27, h=0.5, entry=-112, exit_=300):
    """A cursive zero entered and left along the baseline, with a small
    crossing loop at the bottom where the wire passes itself."""
    return ellipse(cx, h, w, h, entry, exit_)


def label_100000_manat():
    p = []
    # "1": curl in from the lower left, up to a flag, straight down, foot out
    p += [(-0.42, 0.30), (-0.30, 0.52), (-0.12, 0.74), (0.05, 0.92), (0.16, 1.00),
          (0.15, 0.70), (0.12, 0.35), (0.10, 0.06), (0.20, -0.02), (0.38, 0.0)]
    # "0" "0"
    p += zero(0.62)
    p += zero(1.24)
    # period: a tiny closed curl on the baseline
    p += [(1.62, 0.02)] + ellipse(1.72, 0.08, 0.075, 0.08, -110, 250, 30) + [(1.84, 0.0)]
    # "0" "0" "0"
    p += zero(2.12)
    p += zero(2.74)
    p += zero(3.36)
    # manat arch: up the left leg, over, down the right leg, and a small tail
    cx = 4.12
    p += [(cx - 0.36, 0.02), (cx - 0.37, 0.22), (cx - 0.37, 0.42)]
    p += ellipse(cx, 0.42, 0.37, 0.40, 175, 5, 15)
    p += [(cx + 0.37, 0.24), (cx + 0.37, 0.06), (cx + 0.42, -0.02), (cx + 0.52, 0.00),
          (cx + 0.60, 0.12), (cx + 0.58, 0.22)]
    # manat stem: a second, straight wire through the arch's centre, from the
    # baseline to well above the arch, with a small curl at the top
    stem = [(cx, -0.02), (cx, 0.40), (cx, 0.80), (cx, 1.16), (cx + 0.04, 1.26),
            (cx + 0.13, 1.28), (cx + 0.18, 1.20)]
    return [p, stem]


def label_26x():
    p = []
    # "2": curl at the top left, belly over, diagonal down, bottom loop, base stroke
    p += [(0.10, 0.62), (0.03, 0.72), (0.08, 0.86), (0.25, 0.99), (0.45, 0.98),
          (0.58, 0.84), (0.56, 0.64), (0.42, 0.44), (0.22, 0.24), (0.06, 0.07),
          (0.00, 0.00), (0.04, -0.06), (0.14, -0.02), (0.22, 0.04), (0.38, 0.03),
          (0.56, -0.01), (0.66, 0.04)]
    # rise to the "6": small hook, long back, round belly
    c = 1.00
    p += [(c + 0.08, 0.62), (c + 0.20, 0.88), (c + 0.12, 0.98), (c - 0.02, 0.96),
          (c - 0.14, 0.80), (c - 0.22, 0.52), (c - 0.22, 0.24), (c - 0.12, 0.04),
          (c + 0.04, -0.01), (c + 0.18, 0.06), (c + 0.23, 0.22), (c + 0.16, 0.38),
          (c + 0.00, 0.42), (c - 0.14, 0.34), (c - 0.21, 0.20)]
    # swing out underneath the belly and on to the "x"
    p += [(c - 0.18, 0.02), (c - 0.04, -0.08), (c + 0.20, -0.09), (c + 0.40, -0.02)]
    # "x": hook at the top left, "\\" down, a loop back underneath,
    # "/" up across it, curl at the top right
    x = 1.74
    p += [(x - 0.12, 0.42), (x - 0.08, 0.58), (x + 0.02, 0.62), (x + 0.08, 0.54),
          (x + 0.18, 0.36), (x + 0.30, 0.16), (x + 0.40, 0.03), (x + 0.48, -0.04),
          (x + 0.44, -0.13), (x + 0.28, -0.16), (x + 0.12, -0.12), (x + 0.04, -0.02),
          (x + 0.10, 0.12), (x + 0.22, 0.32), (x + 0.32, 0.50), (x + 0.40, 0.62),
          (x + 0.50, 0.66), (x + 0.54, 0.56), (x + 0.46, 0.52)]
    return [p]


def label_0pct():
    p = []
    # starts at the top of the "%" slash (next to the stem), runs down it,
    # across into the "0", around it, up to the upper ring, across the slash
    # to the lower ring, and out in a swirl tail
    p += [(1.50, 1.06), (1.44, 0.96), (1.26, 0.64), (1.08, 0.32), (0.96, 0.10),
          (0.86, 0.00), (0.70, -0.04), (0.54, 0.02)]
    p += ellipse(0.30, 0.50, 0.30, 0.50, -50, -50 + 360 + 35, 20)
    p += [(0.74, 0.72), (0.86, 0.82)]
    p += ellipse(1.00, 0.84, 0.12, 0.15, 190, 190 + 330, 30)
    p += [(1.20, 0.64), (1.34, 0.42)]
    p += ellipse(1.46, 0.22, 0.13, 0.18, 135, 135 + 345, 30)
    p += [(1.64, 0.16), (1.76, 0.28), (1.80, 0.40), (1.72, 0.44)]
    return [p]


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


def label_curves(name, slant=0.18):
    """Smooth 2D centrelines (glyph units), one per wire piece, with the italic
    slant applied, centred on x = 0 and on the glyph band vertically."""
    cs = [catmull_rom(p) for p in LABELS[name]()]
    for c in cs:
        c[:, 0] += slant * c[:, 1]
    allp = np.vstack(cs)
    dx = (allp[:, 0].min() + allp[:, 0].max()) / 2
    for c in cs:
        c[:, 0] -= dx
        c[:, 1] -= 0.5
    return cs


if __name__ == "__main__":
    import sys
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axs = plt.subplots(3, 1, figsize=(12, 14), facecolor="black")
    for ax, n in zip(axs, LABELS):
        for c in label_curves(n):
            ax.plot(c[:, 0], c[:, 1], color="#ffcc55", lw=3)
            ax.plot(*c[0], "o", color="cyan")
            ax.plot(*c[-1], "o", color="magenta")
        ax.set_aspect("equal"); ax.axis("off"); ax.set_facecolor("black")
    plt.savefig(sys.argv[1] if len(sys.argv) > 1 else "paths.png", dpi=80, facecolor="black")
