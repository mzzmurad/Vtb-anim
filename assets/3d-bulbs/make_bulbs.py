"""Builds the three filament-text light bulbs as separate, named parts and
writes them as OBJ (+MTL) and GLB for Cinema 4D.

    python3 make_bulbs.py            # writes into ./models

Units are centimetres, Y is up, the bulbs stand upright with the screw base on
top and the text faces +Z (the default C4D front view after import).
Needs numpy and trimesh.
"""
import os
import numpy as np
import trimesh

from script_paths import catmull_rom, resample
from font_paths import label_curves

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "models")

# ---------------------------------------------------------------- materials
# name: (base colour RGB 0-1, metallic, roughness, emissive RGB, opacity)
MATERIALS = {
    "Glass_Green":    ((0.70, 0.95, 0.20), 0.0, 0.05, (0, 0, 0), 0.35),
    "Glass_Teal":     ((0.15, 0.90, 0.55), 0.0, 0.05, (0, 0, 0), 0.35),
    "Stem_Glass":     ((0.95, 0.95, 0.85), 0.0, 0.05, (0, 0, 0), 0.40),
    "Filament_Glow":  ((1.00, 0.78, 0.35), 0.0, 0.40, (1.0, 0.72, 0.30), 1.0),
    "Lead_Wire":      ((0.80, 0.62, 0.40), 1.0, 0.30, (0, 0, 0), 1.0),
    "Copper":         ((0.86, 0.47, 0.30), 1.0, 0.22, (0, 0, 0), 1.0),
    "Insulator_Black": ((0.02, 0.02, 0.02), 0.0, 0.10, (0, 0, 0), 1.0),
    "Brass_Contact":  ((0.88, 0.72, 0.38), 1.0, 0.25, (0, 0, 0), 1.0),
}


# ---------------------------------------------------------------- geometry
def lathe(profile, n=128, radial=None):
    """Revolve a (r, y) profile around Y. Points with r == 0 become poles.
    radial(theta, y) -> extra radius, for threads. Profile order sets the
    facing: walking the profile downward on the outside faces outward."""
    profile = np.asarray(profile, float)
    th = np.linspace(0, 2 * np.pi, n, endpoint=False)
    verts, rings = [], []
    for r, y in profile:
        if r < 1e-6:
            rings.append([len(verts)])
            verts.append((0.0, y, 0.0))
        else:
            rr = r + (radial(th, y) if radial else 0.0)
            idx = list(range(len(verts), len(verts) + n))
            verts += list(zip(rr * np.sin(th), np.full(n, y), rr * np.cos(th)))
            rings.append(idx)
    faces = []
    for a, b in zip(rings[:-1], rings[1:]):
        if len(a) == 1 and len(b) == 1:
            continue
        if len(a) == 1:
            faces += [(a[0], b[(i + 1) % n], b[i]) for i in range(n)]
        elif len(b) == 1:
            faces += [(a[i], a[(i + 1) % n], b[0]) for i in range(n)]
        else:
            for i in range(n):
                j = (i + 1) % n
                faces += [(a[i], a[j], b[j]), (a[i], b[j], b[i])]
    m = trimesh.Trimesh(np.array(verts), np.array(faces), process=False)
    return m


def offset_profile(profile, d):
    """Offset an (r, y) polyline by d along its left-hand normal (inward for a
    profile walked from the top down on the outside)."""
    p = np.asarray(profile, float)
    t = np.gradient(p, axis=0)
    t /= np.linalg.norm(t, axis=1, keepdims=True)
    nrm = np.column_stack([-t[:, 1], t[:, 0]])      # rotate tangent +90 deg
    q = p + d * nrm
    q[:, 0] = np.maximum(q[:, 0], 0)
    return q


def glass_shell(ctrl, thickness=0.14, n=128):
    """Closed glass solid from outer control points (r, y), top of the neck to
    the bottom centre. Outer and inner walls, joined at the neck rim."""
    outer = resample(catmull_rom(ctrl, 16), 0.12)
    outer[-1, 0] = 0.0
    inner = offset_profile(outer, -thickness)   # tangent points down: -d is inward
    inner[-1, 0] = 0.0
    prof = np.vstack([outer, inner[::-1]])
    # close the loop back to the first outer ring with a short rim
    prof = np.vstack([prof, outer[:1]])
    m = lathe(prof, n)
    return m


def tube(path, radius, sides=14, cap=True):
    """Sweep a circle along a 3D polyline with parallel-transport frames."""
    P = np.asarray(path, float)
    T = np.gradient(P, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True)
    ref = np.array([0, 0, 1.0]) if abs(T[0][2]) < 0.9 else np.array([1.0, 0, 0])
    N = np.cross(T[0], ref); N /= np.linalg.norm(N)
    normals = [N]
    for i in range(1, len(P)):
        v = np.cross(T[i - 1], T[i])
        s = np.linalg.norm(v)
        if s > 1e-8:
            v /= s
            ang = np.arccos(np.clip(np.dot(T[i - 1], T[i]), -1, 1))
            Nn = (normals[-1] * np.cos(ang) + np.cross(v, normals[-1]) * np.sin(ang)
                  + v * np.dot(v, normals[-1]) * (1 - np.cos(ang)))
        else:
            Nn = normals[-1]
        Nn = Nn - T[i] * np.dot(Nn, T[i]); Nn /= np.linalg.norm(Nn)
        normals.append(Nn)
    normals = np.array(normals)
    B = np.cross(T, normals)
    a = np.linspace(0, 2 * np.pi, sides, endpoint=False)
    ring = (np.cos(a)[None, :, None] * normals[:, None, :]
            + np.sin(a)[None, :, None] * B[:, None, :])
    V = (P[:, None, :] + radius * ring).reshape(-1, 3)
    F = []
    for i in range(len(P) - 1):
        for k in range(sides):
            a0, a1 = i * sides + k, i * sides + (k + 1) % sides
            b0, b1 = a0 + sides, a1 + sides
            F += [(a0, b0, b1), (a0, b1, a1)]
    V = list(V)
    if cap:
        for end, sign in ((0, -1), (len(P) - 1, 1)):
            # small dome cap so wire ends look rounded
            base = end * sides
            tip = len(V)
            V.append(P[end] + sign * T[end] * radius * 0.9)
            for k in range(sides):
                a0, a1 = base + k, base + (k + 1) % sides
                F.append((a0, a1, tip) if sign < 0 else (a1, a0, tip))
    return trimesh.Trimesh(np.array(V), np.array(F), process=False)


def lift_crossings(xy, wire_r):
    """Where the 2D wire crosses itself, push one pass forward and the other
    back in Z so the wire visibly goes over/under instead of interpenetrating."""
    z = np.zeros(len(xy))
    a, b = xy[:-1], xy[1:]
    d = b - a
    s = np.r_[0, np.cumsum(np.linalg.norm(d, axis=1))]
    hits = []
    # segment/segment intersection, vectorised per segment
    for i in range(len(a)):
        j = np.arange(i + 3, len(a))
        if not len(j):
            break
        p, r = a[i], d[i]
        q, sv = a[j], d[j]
        rxs = r[0] * sv[:, 1] - r[1] * sv[:, 0]
        ok = np.abs(rxs) > 1e-12
        qp = q - p
        t = np.where(ok, (qp[:, 0] * sv[:, 1] - qp[:, 1] * sv[:, 0]) / np.where(ok, rxs, 1), -1)
        u = np.where(ok, (qp[:, 0] * r[1] - qp[:, 1] * r[0]) / np.where(ok, rxs, 1), -1)
        m = ok & (t >= 0) & (t <= 1) & (u >= 0) & (u <= 1)
        for jj, tt, uu in zip(j[m], t[m], u[m]):
            s1 = s[i] + tt * (s[i + 1] - s[i])
            s2 = s[jj] + uu * (s[jj + 1] - s[jj])
            if abs(s2 - s1) > 6 * wire_r:     # ignore neighbours
                hits.append((s1, s2))
    h = 1.15 * wire_r
    w = 5 * wire_r
    for k, (s1, s2) in enumerate(hits):
        sign = 1 if k % 2 == 0 else -1
        z += sign * h * np.exp(-((s - s1) / w) ** 2)
        z -= sign * h * np.exp(-((s - s2) / w) ** 2)
    return z, len(hits)


def bezier(p0, p1, p2, p3, n=60):
    t = np.linspace(0, 1, n)[:, None]
    return ((1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * p1
            + 3 * (1 - t) * t ** 2 * p2 + t ** 3 * p3)


# ---------------------------------------------------------------- E27 base
def e27_base(y0):
    """Screw base sitting on a glass neck whose top is at y0. Returns parts."""
    R, A, pitch = 1.33, 0.075, 0.36
    yb, yt = y0 - 1.05, y0 + 1.55          # threaded copper sleeve
    prof = [(1.20, yb + 0.02), (1.30, yb - 0.02), (1.36, yb + 0.06), (R, yb + 0.16)]
    prof += [(R, y) for y in np.arange(yb + 0.2, yt, 0.02)]
    prof += [(R, yt), (1.31, yt + 0.12), (1.22, yt + 0.24), (1.05, yt + 0.32), (0.98, yt + 0.33)]

    def thread(th, y):
        lo, hi = yb + 0.35, yt - 0.15
        env = np.clip(min(y - lo, hi - y) / 0.25, 0, 1)
        env = env * env * (3 - 2 * env)
        return A * env * np.cos(2 * np.pi * ((y - yb) / pitch - th / (2 * np.pi)))

    # profile is walked bottom-up, so reverse to keep the outward facing
    copper = lathe(prof[::-1], 160, thread)
    ins = lathe([(0.0, yt + 0.52), (0.45, yt + 0.50), (0.62, yt + 0.46), (0.78, yt + 0.40),
                 (0.96, yt + 0.34), (1.0, yt + 0.30)], 96)
    contact = lathe([(0.0, yt + 0.66), (0.22, yt + 0.655), (0.36, yt + 0.62), (0.42, yt + 0.56),
                     (0.44, yt + 0.48)], 64)
    return {"Base_Copper": copper, "Base_Insulator": ins, "Base_Contact": contact}


def glass_stem(y0, y_tip):
    """Flare + rod + button, the glass mount that carries the lead wires."""
    prof = [(0.0, y0 + 0.6), (0.85, y0 + 0.55), (0.95, y0 + 0.35), (0.80, y0 - 0.05),
            (0.45, y0 - 0.45), (0.22, y0 - 0.85), (0.16, y0 - 1.3),
            (0.15, y_tip + 0.45), (0.17, y_tip + 0.32), (0.27, y_tip + 0.22),
            (0.30, y_tip + 0.05), (0.26, y_tip - 0.1), (0.14, y_tip - 0.2), (0.0, y_tip - 0.23)]
    prof = resample(catmull_rom(prof, 10), 0.05)
    return lathe(prof, 48)


# ---------------------------------------------------------------- bulbs
BULBS = {
    # Erlenmeyer-flask bulb, lime glass
    "bulb_flask_100000_manat": dict(
        glass=[(1.25, 11.2), (1.27, 10.5), (1.45, 9.7), (2.1, 8.7), (3.4, 6.9),
               (4.9, 4.8), (6.3, 2.6), (6.95, 1.5), (7.15, 0.75), (6.9, 0.2),
               (6.2, 0.0), (4.0, 0.02), (2.0, 0.06), (0.0, 0.08)],
        glass_mat="Glass_Green", neck_top=11.2, label="100000_manat",
        H=1.65, center=(0.0, 2.95), rotate=False, stem_tip=5.6,
        wire_r=0.055),
    # round globe bulb, lime glass
    "bulb_globe_26x": dict(
        glass=[(1.25, 16.6), (1.27, 15.9), (1.6, 15.0)]
              + [(7.5 * np.cos(np.radians(a)), 7.5 + 7.5 * np.sin(np.radians(a)))
                 for a in np.arange(72, -90, -12)] + [(0.0, 0.0)],
        glass_mat="Glass_Green", neck_top=16.6, label="26x",
        H=3.4, center=(0.0, 6.9), rotate=False, stem_tip=10.9,
        wire_r=0.065),
    # ST64 teardrop Edison bulb, teal glass. Text reads along the bulb, so it
    # reads correctly when the bulb lies on its side with the base to the right
    "bulb_st64_0pct": dict(
        glass=[(1.25, 11.6), (1.27, 11.0), (1.55, 10.1), (2.3, 8.8), (2.9, 7.2),
               (3.2, 5.4), (3.2, 3.8), (2.95, 2.2), (2.35, 1.0), (1.4, 0.25), (0.0, 0.0)],
        glass_mat="Glass_Teal", neck_top=11.6, label="0pct",
        H=2.8, center=(0.0, 4.5), rotate=True, stem_tip=8.2,
        wire_r=0.06),
}


def build(name, cfg):
    parts = {}
    parts["Glass"] = (glass_shell(cfg["glass"]), cfg["glass_mat"])

    # filament: 2D label -> 3D, crossings lifted in Z
    H, (cx, cy) = cfg["H"], cfg["center"]
    wire_r = cfg["wire_r"]
    pieces, lead_spec, crossings = [], [], 0
    for c, lead, zoff in label_curves(cfg["label"]):
        lead_pt = c[lead] * H if isinstance(lead, (int, np.integer)) and not isinstance(lead, bool) else None
        xy = resample(c * H, wire_r * 0.8)
        if lead_pt is not None:
            lead = int(np.argmin(np.linalg.norm(xy - lead_pt, axis=1)))
        z, n = lift_crossings(xy, wire_r)
        z = z + zoff * wire_r          # separate pieces that cross sit in front
        crossings += n
        if lead is not None:
            lead_spec.append((len(pieces), lead))
        if cfg["rotate"]:       # text runs up the bulb axis, toward the base
            P = np.column_stack([cx - xy[:, 1], cy + xy[:, 0], z])
        else:
            P = np.column_stack([cx + xy[:, 0], cy + xy[:, 1], z])
        pieces.append(P)
    fil = trimesh.util.concatenate([tube(P, wire_r, 14) for P in pieces])
    parts["Filament"] = (fil, "Filament_Glow")

    # lead wires: from the glass button down to the chosen wire ends
    tip = np.array([0.0, cfg["stem_tip"], 0.0])
    leads = []
    for k, (pi, which) in enumerate(lead_spec):
        P = pieces[pi]
        if which == "start" or which == "end":
            end = P[0] if which == "start" else P[-1]
            into = (P[1] - P[0]) if which == "start" else (P[-2] - P[-1])
        else:                                   # grabs the wire part-way along
            end = P[which]
            into = end - tip
        into = into / np.linalg.norm(into)
        side = np.sign(end[0] - tip[0]) or (1 if k % 2 else -1)
        start = tip + np.array([0.12 * side, -0.12, 0.06 * (k - 1.5)])
        c1 = start + np.array([0.25 * side, -0.6, 0])
        c2 = end - into * 0.9 + np.array([0, 0.5, 0])
        path = bezier(start, c1, c2, end - into * wire_r * 0.5, 80)
        leads.append(tube(path, 0.028, 10))
    parts["Lead_Wires"] = (trimesh.util.concatenate(leads), "Lead_Wire")

    parts["Glass_Stem"] = (glass_stem(cfg["neck_top"], cfg["stem_tip"]), "Stem_Glass")
    for k, m in e27_base(cfg["neck_top"]).items():
        mat = {"Base_Copper": "Copper", "Base_Insulator": "Insulator_Black",
               "Base_Contact": "Brass_Contact"}[k]
        parts[k] = (m, mat)
    return parts, crossings


# ---------------------------------------------------------------- export
def write_obj(path, parts):
    mtl_name = os.path.basename(path)[:-4] + ".mtl"
    used = []
    with open(path, "w") as f:
        f.write("# units: centimetres, Y up\nmtllib %s\n" % mtl_name)
        off = 1
        for name, (m, mat) in parts.items():
            vn = m.vertex_normals
            f.write("o %s\ng %s\nusemtl %s\ns 1\n" % (name, name, mat))
            f.write("".join("v %.5f %.5f %.5f\n" % tuple(v) for v in m.vertices))
            f.write("".join("vn %.4f %.4f %.4f\n" % tuple(v) for v in vn))
            f.write("".join("f %d//%d %d//%d %d//%d\n" % (a + off, a + off, b + off, b + off,
                                                          c + off, c + off)
                            for a, b, c in m.faces))
            off += len(m.vertices)
            if mat not in used:
                used.append(mat)
    with open(os.path.join(os.path.dirname(path), mtl_name), "w") as f:
        for mat in used:
            col, metal, rough, emis, opac = MATERIALS[mat]
            f.write("newmtl %s\nKd %.3f %.3f %.3f\nKs %.2f %.2f %.2f\nNs %d\n"
                    "Ke %.3f %.3f %.3f\nd %.2f\nillum 2\n\n"
                    % (mat, *col, *(np.full(3, 1 - rough)), int((1 - rough) * 900),
                       *emis, opac))


def write_glb(path, parts):
    scene = trimesh.Scene()
    for name, (m, mat) in parts.items():
        col, metal, rough, emis, opac = MATERIALS[mat]
        mm = m.copy()
        mm.visual = trimesh.visual.TextureVisuals(material=trimesh.visual.material.PBRMaterial(
            name=mat, baseColorFactor=[*col, opac], metallicFactor=metal,
            roughnessFactor=rough, emissiveFactor=list(emis),
            alphaMode="BLEND" if opac < 1 else "OPAQUE", doubleSided=False))
        scene.add_geometry(mm, node_name=name, geom_name=name)
    scene.export(path, include_normals=True)


def main():
    os.makedirs(OUT, exist_ok=True)
    for name, cfg in BULBS.items():
        parts, crossings = build(name, cfg)
        for m, _ in parts.values():      # shared vertices -> smooth normals
            m.merge_vertices()
        write_obj(os.path.join(OUT, name + ".obj"), parts)
        write_glb(os.path.join(OUT, name + ".glb"), parts)
        tris = sum(len(m.faces) for m, _ in parts.values())
        print("%-28s %7d tris  %2d wire crossings lifted" % (name, tris, crossings))


if __name__ == "__main__":
    main()
