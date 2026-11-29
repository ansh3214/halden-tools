"""Locomotive modelling library (headless Blender / bmesh).

Units: metres. Assembly axes: +X = direction of travel (front of loco), +Y = side, +Z = up, rail head top at z=0,
tender rear buffer beam face at x=0.  Parts are built in *local* coordinates around their pivot and are placed in the
assembly (and in Unreal) through `place()`.  UV = per-face box projection (0.5 uv / m); look comes from UE materials.
"""
import bpy, bmesh, math, random, os, json
from mathutils import Vector, Matrix, geometry

PARTS = {}
CUR = None
PLACE = []          # (part name, (x,y,z), rotY_deg, tag)

MATDEF = {          # name: (rgb, metal, rough)   (preview look; Unreal materials are authored separately)
    'M_Loco_Paint':  ((0.105, 0.036, 0.046), 0.0, 0.46),
    'M_Loco_Black':  ((0.022, 0.022, 0.024), 0.35, 0.55),
    'M_Loco_Steel':  ((0.34, 0.35, 0.37), 1.0, 0.33),
    'M_Loco_Tyre':   ((0.46, 0.47, 0.50), 1.0, 0.28),
    'M_Loco_Brass':  ((0.52, 0.34, 0.11), 1.0, 0.36),
    'M_Loco_Copper': ((0.58, 0.27, 0.15), 1.0, 0.26),
    'M_Loco_Cream':  ((0.42, 0.34, 0.20), 0.0, 0.55),
    'M_Loco_Coal':   ((0.012, 0.012, 0.013), 0.0, 0.8),
    'M_Loco_Rubber': ((0.015, 0.015, 0.016), 0.0, 0.7),
    'M_Loco_Glass':  ((0.40, 0.52, 0.60), 0.0, 0.05),
    'M_Loco_Fire':   ((1.0, 0.35, 0.06), 0.0, 0.5),
    'M_Loco_Wood':   ((0.12, 0.06, 0.03), 0.0, 0.6),
}


class Part:
    def __init__(self, name, pivot=(0, 0, 0)):
        self.name = name
        self.bm = bmesh.new()
        self.mats = []
        self.pivot = Vector(pivot)

    def mi(self, m):
        if m not in self.mats:
            self.mats.append(m)
        return self.mats.index(m)


def part(name, pivot=(0, 0, 0)):
    global CUR
    CUR = PARTS.get(name) or Part(name, pivot)
    PARTS[name] = CUR
    return CUR


def place(name, pos, rot_y=0.0, tag=''):
    PLACE.append((name, tuple(pos), rot_y, tag))


# ---------------------------------------------------------------- helpers
def V(*a):
    return Vector(a[0]) if len(a) == 1 else Vector(a)


def _frame(a, ref=None):
    a = Vector(a).normalized()
    if ref is None:
        ref = Vector((0, 0, 1)) if abs(a.z) < 0.9 else Vector((1, 0, 0))
    ref = Vector(ref)
    u = ref - a * a.dot(ref)
    if u.length < 1e-6:
        ref = Vector((1, 0, 0)) if abs(a.x) < 0.9 else Vector((0, 1, 0))
        u = ref - a * a.dot(ref)
    u.normalize()
    v = a.cross(u).normalized()
    return a, u, v


def _face(vs, mi, smooth=False):
    try:
        f = CUR.bm.faces.new(vs)
    except ValueError:
        return None
    f.material_index = mi
    f.smooth = smooth
    return f


def lathe(prof, p0, axis, seg=24, m='M_Loco_Black', a0=0.0, a1=2 * math.pi, oval=(1.0, 1.0), ref=None,
          smooth=True, split_deg=50.0):
    """Revolve profile [(t, r), ...] (t along axis, r radial) about the axis through p0.
    Solid profiles run clockwise in the (t, r) plane: start on the axis (r=0), outer wall with growing t, end on axis."""
    bm = CUR.bm
    mi = CUR.mi(m)
    a, u, v = _frame(axis, ref)
    p0 = Vector(p0)
    full = abs((a1 - a0) - 2 * math.pi) < 1e-6
    n_edges = seg
    n_ring = seg if full else seg + 1

    def make_ring(t, r):
        if r < 1e-7:
            return [bm.verts.new(p0 + a * t)]
        out = []
        for k in range(n_ring):
            ph = a0 + (a1 - a0) * k / seg
            out.append(bm.verts.new(p0 + a * t + (u * math.cos(ph) * oval[0] + v * math.sin(ph) * oval[1]) * r))
        return out

    n = len(prof)
    dirs = []
    for i in range(n - 1):
        dt = prof[i + 1][0] - prof[i][0]
        dr = prof[i + 1][1] - prof[i][1]
        L = math.hypot(dt, dr) or 1e-9
        dirs.append((dt / L, dr / L))
    shared = {}
    for i in range(1, n - 1):
        c = dirs[i - 1][0] * dirs[i][0] + dirs[i - 1][1] * dirs[i][1]
        if math.degrees(math.acos(max(-1.0, min(1.0, c)))) <= split_deg and prof[i][1] > 1e-7:
            shared[i] = make_ring(*prof[i])
    for i in range(n - 1):
        A = shared.get(i) or make_ring(*prof[i])
        B = shared.get(i + 1) or make_ring(*prof[i + 1])
        for k in range(n_edges):
            k1 = (k + 1) % n_ring if full else k + 1
            va = A[0] if len(A) == 1 else A[k]
            va1 = A[0] if len(A) == 1 else A[k1]
            vb = B[0] if len(B) == 1 else B[k]
            vb1 = B[0] if len(B) == 1 else B[k1]
            quad = [va, va1, vb1, vb]
            uniq = []
            for q in quad:
                if q not in uniq:
                    uniq.append(q)
            if len(uniq) >= 3:
                _face(uniq, mi, smooth)


def cyl(p0, p1, r0, r1=None, seg=16, m='M_Loco_Black', cap0=True, cap1=True, oval=(1.0, 1.0), ref=None, smooth=True):
    p0 = Vector(p0)
    p1 = Vector(p1)
    L = (p1 - p0).length
    if L < 1e-6:
        return
    r1 = r0 if r1 is None else r1
    prof = []
    if cap0:
        prof.append((0.0, 0.0))
    prof.append((0.0, r0))
    prof.append((L, r1))
    if cap1:
        prof.append((L, 0.0))
    lathe(prof, p0, p1 - p0, seg, m, oval=oval, ref=ref, smooth=smooth)


def circ_prof(tc, rc, rad, n=10, sq=1.0):
    """clockwise circular cross-section loop (for torus rings / rounded rods)"""
    pts = []
    for k in range(n):
        ang = math.pi / 2 - 2 * math.pi * k / n
        pts.append((tc + rad * math.cos(ang) * sq, rc + rad * math.sin(ang)))
    pts.append(pts[0])
    return pts


def ring(center, axis, R, rad, seg=32, n=8, m='M_Loco_Brass', sq=1.0):
    lathe(circ_prof(0.0, R, rad, n, sq), center, axis, seg, m)


def box(c, size, m='M_Loco_Paint', rot=None, bevel=0.0):
    bm = CUR.bm
    mi = CUR.mi(m)
    c = Vector(c)
    sx, sy, sz = [s / 2.0 for s in size]
    R = rot if rot is not None else Matrix.Identity(3)
    if not isinstance(R, Matrix):
        R = R.to_matrix()
    R = R.to_3x3()
    P = [(-sx, -sy, -sz), (sx, -sy, -sz), (sx, sy, -sz), (-sx, sy, -sz), (-sx, -sy, sz), (sx, -sy, sz), (sx, sy, sz), (-sx, sy, sz)]
    W = [c + R @ Vector(p) for p in P]
    faces = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    made = []
    for f in faces:
        vs = [bm.verts.new(W[i]) for i in f]
        made.append(_face(vs, mi, False))


def prism(poly, o, u, v, th, m='M_Loco_Paint', holes=None, smooth=False, offset=0.0):
    """Extrude a 2D polygon (CCW in the (u, v) plane, given as (a, b) points) by th, centred on the plane through o.
    holes: list of polygons (any winding)."""
    bm = CUR.bm
    mi = CUR.mi(m)
    o = Vector(o)
    u = Vector(u).normalized()
    v = Vector(v).normalized()
    w = u.cross(v).normalized()
    loops = [[Vector((p[0], p[1], 0.0)) for p in poly]]
    for h in (holes or []):
        loops.append([Vector((p[0], p[1], 0.0)) for p in h])
    tris = geometry.tessellate_polygon(loops)
    allp = [p for lp in loops for p in lp]
    w0 = offset - th / 2.0
    w1 = offset + th / 2.0

    def pt(p, s):
        return o + u * p.x + v * p.y + w * s

    for sgn, s in ((1, w1), (-1, w0)):
        vs = [bm.verts.new(pt(p, s)) for p in allp]
        for t in tris:
            f = _face([vs[t[0]], vs[t[1]], vs[t[2]]], mi, False)
            if f is None:
                continue
            f.normal_update()
            if f.normal.dot(w * sgn) < 0:
                f.normal_flip()
    # side walls
    start = 0
    for lp in loops:
        n = len(lp)
        for i in range(n):
            a = lp[i]
            b = lp[(i + 1) % n]
            if (a - b).length < 1e-9:
                continue
            vs = [bm.verts.new(pt(a, w0)), bm.verts.new(pt(b, w0)), bm.verts.new(pt(b, w1)), bm.verts.new(pt(a, w1))]
            f = _face(vs, mi, smooth)
            if f is None:
                continue
            f.normal_update()
            mid = (a + b) / 2.0
            # outward = away from loop centroid for outer loop, toward for holes
            cen = sum(lp, Vector()) / n
            d = (mid - cen)
            outward = (u * d.x + v * d.y)
            if (lp is loops[0]) != (f.normal.dot(outward) > 0):
                f.normal_flip()


def tube(pts, r, seg=8, m='M_Loco_Brass', caps=True, smooth=True, r_end=None):
    """sweep a circle along a polyline (parallel-transport frames, mitred corners)"""
    bm = CUR.bm
    mi = CUR.mi(m)
    P = [Vector(p) for p in pts]
    n = len(P)
    if n < 2:
        return
    tang = []
    for i in range(n):
        if i == 0:
            t = P[1] - P[0]
        elif i == n - 1:
            t = P[-1] - P[-2]
        else:
            t = (P[i] - P[i - 1]).normalized() + (P[i + 1] - P[i]).normalized()
        tang.append(t.normalized())
    a0, u, v = _frame(tang[0])
    rings = []
    for i in range(n):
        t = tang[i]
        if i > 0:
            ax = tang[i - 1].cross(t)
            if ax.length > 1e-6:
                ang = math.acos(max(-1, min(1, tang[i - 1].dot(t))))
                Rm = Matrix.Rotation(ang, 3, ax.normalized())
                u = Rm @ u
                v = Rm @ v
        u = (u - t * t.dot(u)).normalized()
        v = t.cross(u).normalized()
        rr = r if (r_end is None) else r + (r_end - r) * i / (n - 1)
        scale = 1.0
        if 0 < i < n - 1:
            c = tang[i].dot((P[i + 1] - P[i]).normalized())
            scale = 1.0 / max(0.5, c)
        rings.append([bm.verts.new(P[i] + (u * math.cos(2 * math.pi * k / seg) + v * math.sin(2 * math.pi * k / seg)) * rr * scale) for k in range(seg)])
    for i in range(n - 1):
        for k in range(seg):
            k1 = (k + 1) % seg
            _face([rings[i][k], rings[i][k1], rings[i + 1][k1], rings[i + 1][k]], mi, smooth)
    if caps:
        for idx, ordr in ((0, 1), (n - 1, -1)):
            vs = [bm.verts.new(v_.co) for v_ in rings[idx]]
            f = _face(vs[::ordr] if ordr == 1 else vs, mi, False)
            if f:
                f.normal_update()
                if f.normal.dot(tang[idx] * (-1 if idx == 0 else 1)) < 0:
                    f.normal_flip()


def arc_path(c, axis, r, a0, a1, n=12, ref=None):
    a, u, v = _frame(axis, ref)
    c = Vector(c)
    return [c + (u * math.cos(a0 + (a1 - a0) * i / n) + v * math.sin(a0 + (a1 - a0) * i / n)) * r for i in range(n + 1)]


def rounded_path(pts, rad=0.12, n=5):
    """polyline with filleted corners (planar/3D)"""
    P = [Vector(p) for p in pts]
    if len(P) < 3:
        return P
    out = [P[0]]
    for i in range(1, len(P) - 1):
        a, b, c = P[i - 1], P[i], P[i + 1]
        d0 = (a - b).normalized()
        d1 = (c - b).normalized()
        ang = math.acos(max(-1, min(1, d0.dot(d1))))
        if ang > math.pi - 1e-3 or ang < 1e-3:
            out.append(b)
            continue
        t = min(rad / math.tan(ang / 2), (a - b).length * 0.5, (c - b).length * 0.5)
        pa = b + d0 * t
        pc = b + d1 * t
        for k in range(n + 1):
            s = k / n
            q = (1 - s) * (1 - s) * pa + 2 * (1 - s) * s * b + s * s * pc
            out.append(q)
    out.append(P[-1])
    return out


def bar(p0, p1, w, h, m='M_Loco_Steel', up=(0, 1, 0), bevel=0.0):
    """rectangular bar between two points; w across `up`, h across the other perpendicular direction"""
    p0 = Vector(p0)
    p1 = Vector(p1)
    d = p1 - p0
    L = d.length
    if L < 1e-6:
        return
    a, u, v = _frame(d, up)
    # local box: x=u (w), y=v (h), z=a (L)
    R = Matrix((u, v, a)).transposed()
    box((p0 + p1) / 2.0, (w, h, L), m, R)


def rivet(p, n, r=0.016, h=0.011, m='M_Loco_Black', seg=6):
    bm = CUR.bm
    mi = CUR.mi(m)
    p = Vector(p)
    a, u, v = _frame(n)
    r0 = [bm.verts.new(p + (u * math.cos(2 * math.pi * k / seg) + v * math.sin(2 * math.pi * k / seg)) * r) for k in range(seg)]
    r1 = [bm.verts.new(p + a * h * 0.72 + (u * math.cos(2 * math.pi * k / seg) + v * math.sin(2 * math.pi * k / seg)) * r * 0.62) for k in range(seg)]
    ap = bm.verts.new(p + a * h)
    for k in range(seg):
        k1 = (k + 1) % seg
        _face([r0[k], r0[k1], r1[k1], r1[k]], mi, True)
        _face([r1[k], r1[k1], ap], mi, True)


def rivet_line(p0, p1, n, spacing, r=0.016, h=0.011, m='M_Loco_Black'):
    p0 = Vector(p0)
    p1 = Vector(p1)
    L = (p1 - p0).length
    cnt = max(1, int(L / spacing))
    for i in range(cnt + 1):
        rivet(p0 + (p1 - p0) * (i / cnt), n, r, h, m)


def rivet_ring(c, axis, R, count, r=0.016, h=0.011, m='M_Loco_Black', ang0=0.0, ang1=2 * math.pi, ref=None):
    a, u, v = _frame(axis, ref)
    c = Vector(c)
    for i in range(count):
        ph = ang0 + (ang1 - ang0) * i / count
        d = u * math.cos(ph) + v * math.sin(ph)
        rivet(c + d * R, d, r, h, m)


def finalize(prt):
    bm = prt.bm
    bm.normal_update()
    uvl = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal
        ax = max(range(3), key=lambda i: abs(n[i]))
        for l in f.loops:
            p = l.vert.co
            uv = (p.y, p.z) if ax == 0 else ((p.x, p.z) if ax == 1 else (p.x, p.y))
            l[uvl].uv = (uv[0] * 0.5, uv[1] * 0.5)


# ---------------------------------------------------------------- scene / export
_MATCACHE = {}


def bl_mat(name):
    if name in _MATCACHE:
        return _MATCACHE[name]
    mt = bpy.data.materials.new(name)
    mt.use_nodes = True
    bsdf = mt.node_tree.nodes.get('Principled BSDF')
    rgb, metal, rough = MATDEF.get(name, ((0.5, 0.5, 0.5), 0.0, 0.5))
    bsdf.inputs['Base Color'].default_value = (rgb[0], rgb[1], rgb[2], 1.0)
    bsdf.inputs['Metallic'].default_value = metal
    bsdf.inputs['Roughness'].default_value = rough
    if name == 'M_Loco_Fire':
        bsdf.inputs['Emission Color'].default_value = (1.0, 0.4, 0.08, 1.0)
        bsdf.inputs['Emission Strength'].default_value = 6.0
    _MATCACHE[name] = mt
    return mt


def mesh_for(prt, scale=1.0, shift=None):
    finalize(prt)
    bm = prt.bm.copy()
    if shift is not None:
        bmesh.ops.translate(bm, vec=-Vector(shift), verts=bm.verts)
    if scale != 1.0:
        bmesh.ops.scale(bm, vec=(scale, scale, scale), verts=bm.verts)
    me = bpy.data.meshes.new('M_' + prt.name)
    bm.to_mesh(me)
    bm.free()
    for mn in prt.mats:
        me.materials.append(bl_mat(mn))
    return me


def stats():
    return {n: len(p.bm.faces) for n, p in PARTS.items()}
