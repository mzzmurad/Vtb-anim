# Detailed carpenter figure: lofted body parts, posed with two-bone IK so the hands grip
# under the seat of the chair he is lifting onto the tree. Built in a local frame
# (x = facing, y = his left, z = up, soles at z = 0, 1.75 m tall) and placed with one matrix.
import math
import bmesh, bpy
from mathutils import Vector, Matrix
import lib3d as L

TAU = 2 * math.pi


def loft(name, secs, m, man, parent, segs=24, caps=(True, True), rib=None, uvfn=None, post=None, subsurf=1, xhint=None):
    """secs: [(centre, rx, ry)] or [(centre, rx, ry, xdir)]; rings perpendicular to the path.
    rx runs along xdir (default: local +x, or +z for horizontal paths), ry along tangent x xdir."""
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.verify()
    C = [Vector(s[0]) for s in secs]
    n = len(C)
    rings, svals, s = [], [], 0.0
    for i, sec in enumerate(secs):
        c, rx, ry = C[i], sec[1], sec[2]
        t = (C[min(i + 1, n - 1)] - C[max(i - 1, 0)]).normalized()
        xd = Vector(sec[3]) if len(sec) > 3 else Vector(xhint or ((0, 0, 1) if abs(t.z) < 0.5 else (1, 0, 0)))
        xd = (xd - t * xd.dot(t)).normalized()
        yd = t.cross(xd)
        if i:
            s += (C[i] - C[i - 1]).length
        svals.append(s)
        ring = []
        for j in range(segs):
            th = TAU * j / segs
            k = rib(th, i) if rib else 1.0
            p = c + xd * (rx * k * math.cos(th)) + yd * (ry * k * math.sin(th))
            if post:
                p = post(p, th, i)
            ring.append(bm.verts.new(p))
        rings.append(ring)

    def uv_of(i, j, v):
        th = TAU * j / segs
        return uvfn(th / TAU, svals[i], v.co) if uvfn else (j / segs, svals[i])

    for i in range(n - 1):
        for j in range(segs):
            j2 = (j + 1) % segs
            f = bm.faces.new((rings[i][j], rings[i][j2], rings[i + 1][j2], rings[i + 1][j]))
            for l, (ii, jj) in zip(f.loops, ((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j))):
                l[uvl].uv = uv_of(ii, jj, l.vert)
    for end, idx, sgn in ((caps[0], 0, -1), (caps[1], n - 1, 1)):
        if not end:
            continue
        ring = rings[idx]
        t = (C[min(idx + 1, n - 1)] - C[max(idx - 1, 0)]).normalized()
        r = min(secs[idx][1], secs[idx][2])
        ctr = bm.verts.new(C[idx] + t * sgn * r * 0.45)
        for j in range(segs):
            q = (ring[j], ring[(j + 1) % segs], ctr) if sgn > 0 else (ring[(j + 1) % segs], ring[j], ctr)
            f = bm.faces.new(q)
            for l in f.loops:
                l[uvl].uv = (0.5, svals[idx])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return L.obj_from_bm(name, bm, m, parent, smooth=True, matrix=man, subsurf=subsurf)


def ellipsoid(name, c, r, m, man, parent, segs=24, rings=14, rot=None):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * r[0], v.co.y * r[1], v.co.z * r[2]))
        if rot is not None:
            v.co = rot @ v.co
        v.co += Vector(c)
    L.box_uv(bm, 4)
    return L.obj_from_bm(name, bm, m, parent, smooth=True, matrix=man)


def two_bone(S, T, a, b, pole):
    d = T - S
    D = min(d.length, (a + b) * 0.995)
    dn = d.normalized()
    x = (a * a - b * b + D * D) / (2 * D)
    h = math.sqrt(max(a * a - x * x, 0))
    pp = (pole - dn * pole.dot(dn)).normalized()
    E = S + dn * x + pp * h
    return E, S + dn * D


def build(M, MP, fwd, held_obj, grip_local, H=0.94, parent='Carpenter'):
    mat = L.mat
    M2 = dict(
        white=mat('Sweater_Rib_White', '#eceef4', 0.9, sheen=0.4),
        sole=mat('Boot_Sole', '#2b1d14', 0.7),
        lace=mat('Boot_Laces', '#d9b98c', 0.8),
        hair=mat('Hair_Brown', '#3a2618', 0.6),
        leather=mat('Apron_Leather', '#7b4a27', 0.55),
        boots=mat('Boots_Leather', '#6a3f22', 0.45, coat=0.2),
    )
    face = math.atan2(fwd.y, fwd.x)
    MAN = Matrix.Translation(MP) @ Matrix.Rotation(face, 4, 'Z') @ Matrix.Diagonal((H, H, H, 1))
    INV = MAN.inverted()
    P = parent

    lean = 0.12  # forward lean of the upper body (x shift per metre of height above the hips)
    def lx(z): return max(0.0, z - 0.95) * lean

    # ---------------- legs (slim jeans) + boots
    for s, tag in ((1, 'L'), (-1, 'R')):
        y = 0.12 * s
        loft(f'Jeans_Leg_{tag}', [((0.0, y, 0.15), 0.066, 0.064), ((0.0, y, 0.32), 0.066, 0.064), ((0.012, y * 0.98, 0.5), 0.07, 0.068),
                                  ((0.0, y * 0.95, 0.72), 0.095, 0.09), ((-0.005, y * 0.85, 0.9), 0.112, 0.106)],
             M['jeans'], MAN, P, segs=20, caps=(True, False), xhint=(1, 0, 0))
        # boot: shaft + foot + sole + laces
        bx = -0.01
        loft(f'Boot_{tag}_Shaft', [((bx, y, 0.06), 0.06, 0.055), ((bx, y, 0.14), 0.058, 0.054), ((bx, y, 0.2), 0.06, 0.056)],
             M2['boots'], MAN, P, segs=20, caps=(False, True), xhint=(1, 0, 0))
        foot = [((-0.08, y, 0.055), 0.045, 0.045), ((-0.04, y, 0.065), 0.062, 0.05), ((0.03, y, 0.06), 0.058, 0.052),
                ((0.1, y, 0.047), 0.045, 0.051), ((0.155, y, 0.038), 0.034, 0.046), ((0.19, y, 0.032), 0.024, 0.036)]
        loft(f'Boot_{tag}_Foot', foot, M2['boots'], MAN, P, segs=20, xhint=(0, 0, 1))
        bm = L.bm_box(0.3, 0.105, 0.022, bevel=0.008, segs=2, center=(0.055, y, 0.011)); L.box_uv(bm, 3)
        L.obj_from_bm(f'Boot_{tag}_Sole', bm, M2['sole'], P, smooth=True, matrix=MAN)
        for k in range(4):
            xk = 0.06 - 0.035 * k
            zk = 0.1 + 0.02 * k if k < 2 else 0.14 + 0.03 * (k - 2)
            L.limb(f'Boot_{tag}_Lace_{k+1}', MAN @ Vector((xk + 0.045 * (k < 2), y - 0.03, zk - 0.005 * (k < 2))),
                   MAN @ Vector((xk + 0.045 * (k < 2), y + 0.03, zk - 0.005 * (k < 2))), 0.004 * H, 0.004 * H, M2['lace'], P, segs=6)
        # rolled jeans hem over the boot
        loft(f'Jeans_Hem_{tag}', [((0.0, y, 0.15), 0.066, 0.064), ((0.0, y, 0.19), 0.067, 0.065)], M['jeans'], MAN, P, segs=20,
             caps=(False, False), xhint=(1, 0, 0), subsurf=0)
    loft('Jeans_Seat', [((-0.005, 0, 0.78), 0.12, 0.21), ((-0.012, 0, 0.88), 0.135, 0.212), ((-0.01, 0, 0.97), 0.135, 0.2), ((0, 0, 1.02), 0.13, 0.19)],
         M['jeans'], MAN, P, segs=28, caps=(True, False))

    # ---------------- torso (Nordic sweater)
    TS = [(0.96, 0.148, 0.218), (1.02, 0.142, 0.212), (1.12, 0.142, 0.212), (1.25, 0.152, 0.232), (1.36, 0.152, 0.242),
          (1.44, 0.134, 0.226), (1.5, 0.088, 0.14), (1.535, 0.056, 0.06)]

    def torso_at(z):
        z = max(TS[0][0], min(TS[-1][0], z))
        for (z0, a0, b0), (z1, a1, b1) in zip(TS, TS[1:]):
            if z0 <= z <= z1:
                k = (z - z0) / (z1 - z0)
                return a0 + (a1 - a0) * k, b0 + (b1 - b0) * k
        return TS[-1][1:]

    def surf(th, z, off):
        rx, ry = torso_at(z)
        return Vector((lx(z) + (rx + off) * math.cos(th), (ry + off) * math.sin(th), z))

    def yoke_v(z):  # the blue pattern band of the texture sits over the upper chest / shoulder blades
        return 0.515 + (z - 1.385) * 1.93

    loft('Sweater_Body', [((lx(z), 0, z), a, b) for z, a, b in TS], M['sweater'], MAN, P, segs=32, caps=(False, True),
         uvfn=lambda t, s, p: (t * 1.2, yoke_v(p.z)))
    loft('Sweater_Hem', [((lx(0.95), 0, 0.95), 0.153, 0.222), ((lx(0.99), 0, 0.99), 0.153, 0.222)], M2['white'], MAN, P, segs=48,
         caps=(False, False), rib=lambda th, i: 1 + 0.025 * math.cos(24 * th), subsurf=0)
    loft('Sweater_Collar', [((lx(1.52), 0, 1.51), 0.07, 0.075), ((lx(1.56), 0, 1.56), 0.062, 0.066)], M2['white'], MAN, P, segs=32,
         caps=(False, False), rib=lambda th, i: 1 + 0.03 * math.cos(18 * th), subsurf=0)

    # ---------------- head, looking up at the chair
    neck_pivot = Vector((lx(1.55), 0, 1.55))
    look = Matrix.Translation(neck_pivot) @ Matrix.Rotation(math.radians(-22), 4, 'Y') @ Matrix.Translation(-neck_pivot)
    HM = MAN @ look
    loft('Neck', [((lx(1.5), 0, 1.49), 0.052, 0.05), ((lx(1.56), 0, 1.6), 0.05, 0.048)], M['skin'], MAN, P, segs=16, caps=(False, False))
    hc = Vector((lx(1.55) + 0.025, 0, 1.665))
    ellipsoid('Head', hc, (0.1, 0.088, 0.115), M['skin'], HM, P)
    ellipsoid('Nose', hc + Vector((0.098, 0, -0.01)), (0.018, 0.014, 0.024), M['skin'], HM, P, 12, 8)
    for s, tag in ((1, 'L'), (-1, 'R')):
        ellipsoid(f'Ear_{tag}', hc + Vector((-0.005, 0.087 * s, -0.005)), (0.022, 0.012, 0.032), M['skin'], HM, P, 12, 8)
    ellipsoid('Hair_Nape', hc + Vector((-0.04, 0, -0.045)), (0.075, 0.08, 0.05), M2['hair'], HM, P, 16, 10)
    # ribbed beanie with folded cuff, a little lower at the back
    tilt = Matrix.Translation(hc) @ Matrix.Rotation(math.radians(12), 4, 'Y') @ Matrix.Translation(-hc)
    BM = HM @ tilt
    dome = [(hc + Vector((0, 0, dz)), rx, ry) for dz, rx, ry in
            ((-0.03, 0.108, 0.097), (0.02, 0.112, 0.1), (0.06, 0.104, 0.093), (0.095, 0.085, 0.077), (0.12, 0.058, 0.053), (0.137, 0.025, 0.024))]
    loft('Beanie', dome, M['beanie'], BM, P, segs=48, caps=(False, True), rib=lambda th, i: 1 + 0.022 * math.cos(30 * th))
    loft('Beanie_Cuff', [(hc + Vector((0, 0, -0.04)), 0.116, 0.105), (hc + Vector((0, 0, -0.005)), 0.121, 0.11), (hc + Vector((0, 0, 0.03)), 0.117, 0.106)],
         M['beanie'], BM, P, segs=48, caps=(False, False), rib=lambda th, i: 1 + 0.02 * math.cos(30 * th))

    # ---------------- arms up to the chair (two-bone IK), sleeves + ribbed cuffs + hands
    HW = held_obj.matrix_world
    chair_c = INV @ HW.translation
    grips = [INV @ (HW @ Vector(g)) for g in grip_local]
    A, B = 0.3, 0.27
    for s, tag in ((1, 'L'), (-1, 'R')):
        S = Vector((lx(1.4) - 0.01, 0.222 * s, 1.4))
        G = max(grips, key=lambda g: g.y * s)                  # the grip on his side
        hand_dir = (G - S).normalized().lerp(Vector((0, 0, 1)), 0.35).normalized()
        W = G - hand_dir * 0.085                               # wrist sits below the grip
        pole = Vector((-0.25, 1.0 * s, -0.2))
        E, W = two_bone(S, W, A, B, pole)
        u = lambda t, sv, p: (t * 0.5, max(-0.3, 0.6 - sv * 1.93))
        mid1, mid2 = S.lerp(E, 0.5), E.lerp(W, 0.5)
        loft(f'Sleeve_{tag}', [(S - (E - S).normalized() * 0.05 + Vector((0, -0.03 * s, 0)), 0.075, 0.075), (S, 0.077, 0.075),
                                (mid1, 0.068, 0.066), (E, 0.058, 0.056), (mid2, 0.053, 0.05), (W - (W - E).normalized() * 0.03, 0.047, 0.045)],
             M['sweater'], MAN, P, segs=20, caps=(True, False), uvfn=u, xhint=(0, 0, 1))
        cdir = (W - E).normalized()
        loft(f'Sleeve_{tag}_Cuff', [(W - cdir * 0.045, 0.048, 0.046), (W, 0.046, 0.044)], M2['white'], MAN, P, segs=28,
             caps=(False, False), rib=lambda th, i: 1 + 0.04 * math.cos(14 * th), subsurf=0)
        # hand: palm faces the chair, fingers curl over the seat edge
        palm_n = (chair_c - W); palm_n = (palm_n - hand_dir * palm_n.dot(hand_dir)).normalized()
        k1 = W + hand_dir * 0.05
        k2 = W + hand_dir * 0.095
        tip = k2 + hand_dir * 0.025 + palm_n * 0.035
        loft(f'Hand_{tag}', [(W - hand_dir * 0.01, 0.022, 0.03, palm_n), (k1, 0.022, 0.044, palm_n), (k2, 0.02, 0.043, palm_n),
                             (tip, 0.016, 0.04, palm_n)], M['skin'], MAN, P, segs=16)
        th_base = W + hand_dir * 0.025 + hand_dir.cross(palm_n) * (0.03 * s) + palm_n * 0.01
        L.limb(f'Thumb_{tag}', MAN @ th_base, MAN @ (th_base + hand_dir * 0.045 + palm_n * 0.02), 0.012 * H, 0.01 * H, M['skin'], P, segs=10)

    # ---------------- leather apron: bib, wrap skirt, waist ties with a bow, crossed back straps
    def panel(name, th0, th1, z0, z1, off, m, nt=14, nz=10, thick=0.006, rfn=None):
        bm = bmesh.new(); uvl = bm.loops.layers.uv.verify()
        grid = []
        for layer, o in ((0, off), (1, off + thick)):
            rows = []
            for iz in range(nz + 1):
                z = z0 + (z1 - z0) * iz / nz
                row = []
                for it in range(nt + 1):
                    th = th0 + (th1 - th0) * it / nt
                    p = rfn(th, z, o) if rfn else surf(th, z, o)
                    row.append(bm.verts.new(p))
                rows.append(row)
            grid.append(rows)
        a, b = grid
        def q(vs, uvs):
            f = bm.faces.new(vs)
            for l, uv in zip(f.loops, uvs): l[uvl].uv = uv
        for iz in range(nz):
            for it in range(nt):
                uvs = [(it / nt, iz / nz), (it / nt, (iz + 1) / nz), ((it + 1) / nt, (iz + 1) / nz), ((it + 1) / nt, iz / nz)]
                q((b[iz][it], b[iz + 1][it], b[iz + 1][it + 1], b[iz][it + 1]), uvs)
                q((a[iz][it], a[iz][it + 1], a[iz + 1][it + 1], a[iz + 1][it]), uvs)
        for iz in range(nz):  # side edges
            for it in (0, nt):
                q((a[iz][it], a[iz + 1][it], b[iz + 1][it], b[iz][it]), [(0, 0)] * 4)
        for it in range(nt):
            for iz in (0, nz):
                q((a[iz][it], b[iz][it], b[iz][it + 1], a[iz][it + 1]), [(0, 0)] * 4)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        return L.obj_from_bm(name, bm, m, P, smooth=True, matrix=MAN)

    panel('Apron_Bib', -0.62, 0.62, 1.0, 1.37, 0.012, M2['leather'])

    def skirt(th, z, o):
        k = max(0.0, min(1.0, (1.0 - z) / 0.5))           # 0 at the waist, 1 at the hem
        rx, ry = 0.15 + 0.06 * k, 0.222 + 0.035 * k
        fold = 1 + 0.035 * math.sin(7 * th) * k
        return Vector((lx(z) + 0.01 * k + (rx + o) * fold * math.cos(th), (ry + o) * fold * math.sin(th), z))
    panel('Apron_Skirt', -1.95, 1.95, 0.48, 1.0, 0.012, M2['leather'], nt=36, nz=12, rfn=skirt)
    loft('Apron_WaistTie', [((lx(0.97), 0, 0.965), 0.166, 0.234), ((lx(1.02), 0, 1.02), 0.165, 0.232)], M2['leather'], MAN, P,
         segs=40, caps=(False, False), subsurf=0)
    back = surf(math.pi, 1.0, 0.03)
    for s, tag in ((1, 'L'), (-1, 'R')):  # bow loops and hanging tails
        loop = [back + Vector((-0.005, 0.0, 0)), back + Vector((-0.02, 0.04 * s, 0.03)), back + Vector((-0.025, 0.08 * s, 0.015)),
                back + Vector((-0.02, 0.07 * s, -0.025)), back + Vector((-0.01, 0.02 * s, -0.01))]
        pts = [MAN @ p for p in L.catmull(loop, 8)]
        L.ribbon(f'Apron_Bow_Loop_{tag}', pts, [0.03 * H] * len(pts), [MAN.to_3x3() @ Vector((0, 0, 1))] * len(pts), M2['leather'], P, thick=0.004)
        tail = [back + Vector((-0.01, 0.01 * s, -0.01)), back + Vector((-0.02, 0.035 * s, -0.12)), back + Vector((-0.015, 0.045 * s, -0.24)),
                back + Vector((-0.02, 0.05 * s, -0.3))]
        pts = [MAN @ p for p in L.catmull(tail, 8)]
        L.ribbon(f'Apron_Bow_Tail_{tag}', pts, [0.028 * H] * len(pts), [MAN.to_3x3() @ Vector((0, 1, 0))] * len(pts), M2['leather'], P, thick=0.004)
    ellipsoid('Apron_Bow_Knot', back + Vector((-0.012, 0, 0)), (0.015, 0.022, 0.02), M2['leather'], MAN, P, 12, 8)
    # straps: bib corner -> over the shoulder -> cross on the back -> opposite side of the waist
    for s, tag in ((1, 'L'), (-1, 'R')):
        keys = [(0.55 * s, 1.37), (1.0 * s, 1.47), (1.6 * s, 1.47), (2.3 * s, 1.36), (math.pi * s, 1.22), ((math.pi + 0.75) * s, 1.04)]
        pts = []
        for i in range(len(keys) - 1):
            (t0, z0), (t1, z1) = keys[i], keys[i + 1]
            for k in range(8):
                f = k / 8
                th, z = t0 + (t1 - t0) * f, z0 + (z1 - z0) * f
                pts.append((th, z))
        pts.append(keys[-1])
        world, wd = [], []
        for th, z in pts:
            p = surf(th, z, 0.02 if z > 1.42 else 0.016)
            if z > 1.42:  # rest on the shoulder line between neck and arm
                p.z += 0.012
            nrm = Vector((math.cos(th), math.sin(th), 0.25 if z > 1.42 else 0))
            world.append(MAN @ p)
            wd.append(MAN.to_3x3() @ nrm)
        # width direction = surface normal x tangent
        wdirs = []
        for i in range(len(world)):
            t = (world[min(i + 1, len(world) - 1)] - world[max(i - 1, 0)]).normalized()
            wdirs.append(wd[i].normalized().cross(t))
        L.ribbon(f'Apron_Strap_{tag}', world, [0.034 * H] * len(world), wdirs, M2['leather'], P, thick=0.005)
    return MAN
