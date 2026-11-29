"""Trees, shrubs and rocks for the arrival shots. Templates are built procedurally (bmesh) at 3 levels of detail and rendered
through Geometry Nodes 'Instance on Points' so thousands of trees cost almost no memory.  exec()'d by arrival_scene.py.
Template convention: z up, base at z=0, units metres.  material_index 0 = bark, 1 = needles/foliage."""
import bpy, bmesh, math, random, os
from mathutils import Vector, noise


def _tube(bm, pts, radii, nseg, mat=0, smooth=True):
    rings = []
    for p, r in zip(pts, radii):
        rings.append([bm.verts.new((p.x + r * math.cos(2 * math.pi * k / nseg), p.y + r * math.sin(2 * math.pi * k / nseg), p.z)) for k in range(nseg)])
    for i in range(len(rings) - 1):
        for k in range(nseg):
            try:
                f = bm.faces.new((rings[i][k], rings[i][(k + 1) % nseg], rings[i + 1][(k + 1) % nseg], rings[i + 1][k]))
            except ValueError:
                continue
            f.material_index = mat
            f.smooth = smooth


def _strip(bm, base, az, L, w0, droop, tip_up, m, mat, rnd, r0=0.12, cup=0.10):
    """A drooping, tapering, slightly cupped blade (a conifer branch / twig). Returns the spine points."""
    ca, sa = math.cos(az), math.sin(az)
    sv = Vector((-sa, ca, 0.0))
    pts, left, right = [], [], []
    for k in range(m + 1):
        s = k / m
        r = r0 + L * s
        z = -droop * L * s * s + tip_up * L * s ** 3
        p = Vector((base.x + ca * r, base.y + sa * r, base.z + z))
        pts.append(p)
        w = w0 * (1.0 - s) ** 0.85 * (0.8 + 0.4 * rnd.random()) + 0.015
        left.append(bm.verts.new(p + sv * w * 0.5 + Vector((0, 0, cup * w))))
        right.append(bm.verts.new(p - sv * w * 0.5 + Vector((0, 0, cup * w))))
    for k in range(m):
        try:
            f = bm.faces.new((left[k], right[k], right[k + 1], left[k + 1]))
        except ValueError:
            continue
        f.material_index = mat
        f.smooth = False
    return pts


def _pad(bm, c, rx, ry, rz, rnd, mat=1, sub=1):
    """Flattened noisy blob (pine pad / shrub cluster)."""
    g = bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1.0)
    seed = rnd.random() * 50
    for v in g['verts']:
        n = v.co.normalized()
        d = 1.0 + 0.30 * noise.noise(Vector((n.x * 2.1 + seed, n.y * 2.1, n.z * 2.1)))
        v.co = Vector((c.x + n.x * rx * d, c.y + n.y * ry * d, c.z + n.z * rz * d))
    for f in {f for v in g['verts'] for f in v.link_faces}:
        f.material_index = mat
        f.smooth = True


LODP = {  # per level of detail: spine segments, branches per whorl, whorl spacing (fraction of height), trunk sides
    0: dict(m=6, nb=9, dz=0.052, ns=6, twigs=True, wf=0.30),
    1: dict(m=4, nb=7, dz=0.068, ns=4, twigs=False, wf=0.50),
    2: dict(m=2, nb=7, dz=0.085, ns=3, twigs=False, wf=0.78),
}


def _rot_z(v, a):
    c, s_ = math.cos(a), math.sin(a)
    return Vector((v.x * c - v.y * s_, v.x * s_ + v.y * c, v.z))


def _needles(bm, p, d, n, ln, rnd):
    """A spray of individual needles (thin tapered blades) fanning out around direction d from point p."""
    side0 = d.cross(Vector((0, 0, 1)))
    if side0.length < 1e-4:
        side0 = Vector((1, 0, 0))
    side0.normalize()
    up0 = d.cross(side0).normalized()
    pol = os.environ.get('CINE_POLISH', '1') != '0'
    for _ in range(n):
        a = rnd.uniform(0, 6.283)
        sp = rnd.uniform(0.10, 0.40) if pol else rnd.uniform(0.15, 0.85)       # tight fan along the twig, not a star-burst
        nd = (d + (side0 * math.cos(a) + up0 * math.sin(a)) * sp).normalized()
        nd.z -= 0.38 if not pol else (0.30 + 0.25 * rnd.random())
        nd.normalize()
        L = ln * rnd.uniform(0.7, 1.15) * (0.78 if pol else 1.0)
        w = 0.011 * (0.8 + 0.4 * rnd.random()) * (1.7 if pol else 1.0)
        sv = nd.cross(Vector((0, 0, 1)))
        sv = sv.normalized() * w if sv.length > 1e-4 else Vector((w, 0, 0))
        tip = p + nd * L + Vector((0, 0, 0.02 * L))
        try:
            f = bm.faces.new((bm.verts.new(p - sv), bm.verts.new(p + sv), bm.verts.new(tip)))
            f.material_index = 1
            f.smooth = False
        except ValueError:
            pass


def _twig(bm, p0, d, L, rnd, droop, ntw):
    """Thin bark twig with needle sprays along it."""
    pts = [p0]
    cur = p0
    dd = d.copy()
    for k in range(4):
        dd = (dd + Vector((rnd.uniform(-.08, .08), rnd.uniform(-.08, .08), -0.10 - droop * 0.35))).normalized()
        cur = cur + dd * (L / 4.0)
        pts.append(cur)
    _tube(bm, pts, [0.016, 0.013, 0.010, 0.007, 0.004], 3, 0)
    for k in range(1, 5):
        base = pts[k]
        for sg in (-1, 1):
            sd = _rot_z(dd, sg * math.radians(rnd.uniform(35, 70)))
            sd.z += rnd.uniform(-0.50, -0.10)
            _needles(bm, base, sd.normalized(), ntw, 0.22 + 0.10 * rnd.random(), rnd)
    _needles(bm, pts[-1], dd, ntw + 2, 0.26, rnd)


def conifer_hero(seed, H, spread, droop, lean=0.0, tip_up=0.22, dense=1.0, lite=False):
    """Close-range conifer: real trunk, tapering drooping branches with side twigs and individual-needle sprays."""
    rnd = random.Random(seed)
    bm = bmesh.new()
    r0 = 0.16 + 0.0105 * H
    zs = [0.0, 0.05 * H, 0.2 * H, 0.45 * H, 0.7 * H, 0.9 * H, 0.995 * H]
    rs = [r0 * 1.45, r0 * 1.05, r0 * 0.80, r0 * 0.55, r0 * 0.34, r0 * 0.16, 0.012]
    ox, oy = rnd.uniform(-0.3, 0.3), rnd.uniform(-0.3, 0.3)
    ph, wb, wk = rnd.uniform(0, 6.283), rnd.uniform(0, 6.283), rnd.uniform(0.18, 0.38)   # trunk sway phase, prevailing-wind bearing, one-sidedness

    def centre(z):
        t = z / H
        return Vector((lean * H * 0.22 * t * t + ox * t + 0.035 * H * t * math.sin(5.0 * t + ph), oy * t + 0.03 * H * t * math.sin(4.0 * t + 1.7 * ph), z))
    _tube(bm, [centre(z) for z in zs], rs, 8, 0)
    zstart, zend = 0.12 * H, 0.97 * H
    nw = max(9, int((zend - zstart) / (0.040 * H / dense)))
    for i in range(nw):
        t = i / (nw - 1)
        c = centre(zstart + t * (zend - zstart))
        L = spread * (1.0 - 0.93 * t ** 0.9) * rnd.uniform(0.85, 1.1)
        L0 = L
        nb = (7 if t < 0.8 else 5) if lite else (10 if t < 0.8 else 6)
        az0 = rnd.random() * 6.283
        for b in range(nb):
            az = az0 + 2 * math.pi * (b + 0.9 * (rnd.random() - 0.5)) / nb
            if not lite and rnd.random() < 0.10 + 0.08 * (1.0 - t):
                continue                                    # gaps: real conifers are never evenly whorled
            L = L0 * rnd.uniform(0.55, 1.12) * (1.0 + wk * math.cos(az - wb))
            cz = c.z + rnd.uniform(-0.45, 0.45) * 0.040 * H
            dr = (0.55 + 1.5 * droop) * (1.0 - 0.35 * t) * rnd.uniform(0.80, 1.35) * (1.0 + 0.5 * (1.0 - t) * rnd.random())
            ca, sa = math.cos(az), math.sin(az)
            m = 5
            pts, rr = [], []
            for k in range(m + 1):
                sk = k / m
                r = 0.1 + L * sk
                pts.append(Vector((c.x + ca * r, c.y + sa * r, cz - dr * L * sk * (0.55 + 0.45 * sk) + 0.10 * L * sk ** 4)))
                rr.append(max(0.008, 0.045 * (1 - sk) + 0.008))
            _tube(bm, pts, rr, 4, 0)
            for k in range(2, m + 1):
                sk = k / m
                tl = max(0.25, (L * 0.50 * (1 - sk) + 0.25))
                for sg in (-1, 1):
                    bd = Vector((ca, sa, -0.40))
                    td = _rot_z(bd, sg * math.radians(rnd.uniform(48, 72)))
                    td.z += rnd.uniform(-0.45, -0.10)
                    _twig(bm, pts[k], td.normalized(), tl, rnd, dr, 6 if lite else 12)
            _needles(bm, pts[-1], Vector((ca, sa, -0.45)).normalized(), 10, 0.34, rnd)
            if not lite and os.environ.get('CINE_POLISH', '1') != '0':
                # dense foliage masses along the outer branch (flattened soft pads): real spruce are full, not skeletal;
                # the needle material puts snow on their upward faces, which also softens the silhouette
                for k in (2, 3, 4, 5):
                    sk = k / m
                    rr_ = (0.07 + 0.10 * L * (1.0 - 0.45 * sk)) * rnd.uniform(0.8, 1.2)
                    _pad(bm, pts[k] + Vector((0, 0, -0.04 * L)), rr_ * 1.25, rr_ * 1.25, rr_ * 0.50, rnd, 1, 1)
    top = centre(H)
    for k in range(10):
        a = k * 0.628
        _needles(bm, top + Vector((0, 0, -0.1 * spread)), Vector((math.cos(a) * 0.5, math.sin(a) * 0.5, 1.0)).normalized(), 3, 0.55, rnd)
    return bm


def conifer(seed, H, spread, droop, lod, lean=0.0, tip_up=0.22, dense=1.0):
    if os.environ.get('CINE_HEROTREE', '1') == '1':
        return conifer_hero(seed, H, spread, droop, lean, tip_up, dense * (0.55 if lod == 2 else 1.0), lite=(lod >= 1))
    rnd = random.Random(seed)
    P = LODP[lod]
    bm = bmesh.new()
    r0 = 0.16 + 0.0105 * H
    zs = [0.0, 0.06 * H, 0.30 * H, 0.60 * H, 0.85 * H, 0.99 * H]
    rs = [r0 * 1.35, r0, r0 * 0.70, r0 * 0.44, r0 * 0.2, 0.02]
    ox, oy = rnd.uniform(-0.3, 0.3), rnd.uniform(-0.3, 0.3)

    def centre(z):
        t = z / H
        return Vector((lean * H * 0.22 * t * t + ox * t, oy * t, z))
    _tube(bm, [centre(z) for z in zs], rs, P['ns'], 0)
    zstart, zend = 0.10 * H, 0.965 * H
    nw = max(5, int((zend - zstart) / (P['dz'] * H / dense)))
    for i in range(nw):
        t = i / (nw - 1)
        z = zstart + t * (zend - zstart)
        c = centre(z)
        L = spread * (1.0 - 0.94 * t ** 0.92) * (0.9 + 0.2 * rnd.random())
        nb = P['nb'] if t < 0.8 else max(4, P['nb'] - 3)
        az0 = rnd.random() * 6.283
        for b in range(nb):
            az = az0 + 2 * math.pi * (b + 0.4 * (rnd.random() - 0.5)) / nb
            dr = droop * (1.0 - 0.45 * t) * (0.7 + 0.6 * rnd.random())
            pts = _strip(bm, c, az, L, L * P['wf'], dr, tip_up, P['m'], 1, rnd)
            if P['twigs'] and L > 1.0:
                for kt in (2, 4):
                    p = pts[kt]
                    s = kt / P['m']
                    for sg in (1, -1):
                        _strip(bm, p, az + sg * math.radians(55 + 12 * rnd.random()), 0.42 * L * (1 - s) + 0.2, L * 0.10, dr * 0.5, tip_up * 0.5, 3, 1, rnd, r0=0.0)
    # leader tip
    top = centre(H)
    _strip(bm, top + Vector((0, 0, -0.5 * spread * 0.16)), 0.0, 0.5 * spread * 0.2, 0.06 * spread, -2.0, 0.0, 2, 1, rnd, r0=0.0)
    return bm


def pine(seed, H, lod):
    rnd = random.Random(seed)
    bm = bmesh.new()
    r0 = 0.20 + 0.012 * H
    pts, rs = [], []
    n = 7
    ph = rnd.random() * 6
    for k in range(n):
        t = k / (n - 1)
        pts.append(Vector((0.9 * math.sin(t * 3.0 + ph) * t * 1.2, 0.8 * math.cos(t * 2.4 + ph) * t, t * H * 0.78)))
        rs.append(r0 * (1.2 - 0.85 * t))
    _tube(bm, pts, rs, 6 if lod == 0 else 4, 0)
    top = pts[-1]
    nl = 7 if lod == 0 else 4
    for i in range(nl):
        az = rnd.random() * 6.283
        z0 = H * (0.52 + 0.30 * rnd.random())
        base = Vector((pts[min(n - 1, int(z0 / (H * 0.78) * (n - 1)))].x, pts[min(n - 1, int(z0 / (H * 0.78) * (n - 1)))].y, z0))
        L = H * (0.10 + 0.12 * rnd.random())
        end = base + Vector((math.cos(az) * L, math.sin(az) * L, L * (0.25 + 0.5 * rnd.random())))
        mid = (base + end) * 0.5
        _tube(bm, [base, mid, end], [0.07, 0.05, 0.03], 4 if lod == 0 else 3, 0)
        for c in (mid, end):
            if lod == 0 and os.environ.get('CINE_HEROTREE', '1') == '1':
                for q in range(9):
                    a = rnd.uniform(0, 6.283)
                    _twig(bm, c + Vector((0, 0, 0.1)), Vector((math.cos(a), math.sin(a), rnd.uniform(0.05, 0.5))).normalized(), 0.55 * L + 0.5, rnd, 0.2, 10)
            else:
                _pad(bm, c + Vector((0, 0, 0.25)), 0.55 * L + 0.4, 0.55 * L + 0.4, 0.22 * L + 0.2, rnd, 1, 1 if lod == 0 else 0)
    if lod == 0 and os.environ.get('CINE_HEROTREE', '1') == '1':
        for q in range(10):
            a = rnd.uniform(0, 6.283)
            _twig(bm, top, Vector((math.cos(a), math.sin(a), rnd.uniform(0.3, 1.0))).normalized(), 0.12 * H + 0.4, rnd, 0.1, 10)
    else:
        _pad(bm, top + Vector((0, 0, 0.4)), 0.12 * H, 0.12 * H, 0.05 * H, rnd, 1, 1 if lod == 0 else 0)
    return bm


def birch(seed, H, lod):
    rnd = random.Random(seed)
    bm = bmesh.new()
    r0 = 0.07 + 0.006 * H
    pts, rs = [], []
    n = 6
    ph = rnd.random() * 6
    for k in range(n):
        t = k / (n - 1)
        pts.append(Vector((0.35 * math.sin(t * 4 + ph) * t, 0.3 * math.cos(t * 3 + ph) * t, t * H)))
        rs.append(r0 * (1.1 - 0.9 * t))
    _tube(bm, pts, rs, 5 if lod == 0 else 4, 0)
    ribbons = 2 if lod == 0 else 1

    def seg_ribbon(a, b, w):
        d = (b - a)
        if d.length < 1e-4:
            return
        s = d.cross(Vector((0, 0, 1)))
        if s.length < 1e-4:
            s = Vector((1, 0, 0))
        s.normalize()
        up = d.cross(s).normalized()
        for k in range(ribbons):
            ax = s if k == 0 else up
            v = [bm.verts.new(a + ax * w), bm.verts.new(a - ax * w), bm.verts.new(b - ax * w * 0.6), bm.verts.new(b + ax * w * 0.6)]
            try:
                f = bm.faces.new(v)
                f.material_index = 0
            except ValueError:
                pass

    def grow(p, d, length, depth):
        if depth == 0 or length < 0.25:
            return
        q = p + d * length
        d2 = (d + Vector((rnd.uniform(-.25, .25), rnd.uniform(-.25, .25), 0.10))).normalized()
        q2 = q + d2 * length * 0.6
        seg_ribbon(p, q, 0.018 * depth + 0.008)
        seg_ribbon(q, q2, 0.014 * depth + 0.006)
        nf = 3 if depth > 2 else 2
        for _ in range(nf):
            a = rnd.uniform(0.35, 0.75)
            az = rnd.uniform(0, 6.283)
            dd = (d2 * math.cos(a) + Vector((math.cos(az), math.sin(az), 0.25)) * math.sin(a)).normalized()
            grow(q2, dd, length * 0.62, depth - 1)

    nbr = 9 if lod == 0 else 5
    for i in range(nbr):
        z = H * (0.35 + 0.60 * rnd.random())
        k = min(n - 2, int(z / H * (n - 1)))
        base = pts[k] + (pts[k + 1] - pts[k]) * ((z / H * (n - 1)) - k)
        az = rnd.uniform(0, 6.283)
        d = Vector((math.cos(az) * 0.8, math.sin(az) * 0.8, 0.6)).normalized()
        grow(base, d, H * (0.16 - 0.08 * (z / H)) + 0.4, 3 if lod == 0 else 2)
    return bm


def snag(seed, H, lod):
    rnd = random.Random(seed)
    bm = bmesh.new()
    r0 = 0.20 + 0.010 * H
    pts = [Vector((0.2 * math.sin(k + seed) * k / 5, 0.15 * math.cos(k * 1.3) * k / 5, H * k / 5)) for k in range(6)]
    _tube(bm, pts, [r0 * 1.3, r0, r0 * 0.75, r0 * 0.55, r0 * 0.38, r0 * 0.16], 5, 0)
    for i in range(7 if lod == 0 else 3):
        z = H * (0.35 + 0.55 * rnd.random())
        k = min(4, int(z / H * 5))
        base = pts[k] + (pts[k + 1] - pts[k]) * (z / H * 5 - k)
        az = rnd.uniform(0, 6.283)
        L = H * (0.07 + 0.10 * rnd.random())
        end = base + Vector((math.cos(az) * L, math.sin(az) * L, L * (0.2 + 0.4 * rnd.random())))
        _tube(bm, [base, (base + end) * 0.5, end], [0.06, 0.045, 0.02], 3, 0)
    return bm


def shrub(seed, R, lod):
    rnd = random.Random(seed)
    bm = bmesh.new()
    for i in range(7 if lod == 0 else 4):
        a = rnd.uniform(0, 6.283)
        r = rnd.uniform(0, R * 0.7)
        _pad(bm, Vector((math.cos(a) * r, math.sin(a) * r, 0.12 * R)), R * rnd.uniform(0.5, 0.85), R * rnd.uniform(0.5, 0.85), R * rnd.uniform(0.30, 0.5), rnd, 1, 1)
    return bm


def rock(seed, R, flat=0.7, lod=0):
    """Angular boulder: noisy icosphere cut by random planes (fractured look), flat-ish base, flat shaded."""
    rnd = random.Random(seed)
    bm = bmesh.new()
    g = bmesh.ops.create_icosphere(bm, subdivisions=3 if lod == 0 else 2, radius=1.0)
    planes = []
    for _ in range(rnd.randint(4, 8)):
        n = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 0.7))).normalized()
        planes.append((n, rnd.uniform(0.55, 0.85)))
    sx, sy = rnd.uniform(0.8, 1.25), rnd.uniform(0.8, 1.25)
    s0 = rnd.random() * 100
    for v in bm.verts:
        n = v.co.normalized()
        d = 1.0 + 0.22 * noise.noise(n * 1.7 + Vector((s0, s0, s0))) + 0.08 * noise.noise(n * 5.3 + Vector((s0, 0, 0)))
        p = n * d
        for pn, off in planes:
            ex = p.dot(pn) - off
            if ex > 0:
                p = p - pn * ex
        p.x *= sx
        p.y *= sy
        p.z *= flat
        if p.z < -0.35 * flat:
            p.z = -0.35 * flat
        v.co = p * R
    for f in bm.faces:
        f.material_index = 0
        f.smooth = False
    return bm


# ------------------------------------------------------------------------------------------------- collections / instancing
def make_collection(name, bms, mats):
    coll = bpy.data.collections.new(name)
    for i, bm in enumerate(bms):
        me = bpy.data.meshes.new('%s_%d' % (name, i))
        bm.to_mesh(me)
        bm.free()
        for mt in mats:
            me.materials.append(mt)
        ob = bpy.data.objects.new('%s_%d' % (name, i), me)
        coll.objects.link(ob)
    return coll


def make_instancer(sc, name, coll, points, picks, scales, yaws, tilts=None):
    """points: list of (x,y,z); picks: template index per point; scales: float per point; yaws: radians."""
    n = len(points)
    if n == 0:
        return None
    me = bpy.data.meshes.new(name + '_pts')
    me.vertices.add(n)
    flat = []
    for p in points:
        flat += [p[0], p[1], p[2]]
    me.vertices.foreach_set('co', flat)
    a = me.attributes.new('pick', 'INT', 'POINT')
    a.data.foreach_set('value', picks)
    s = me.attributes.new('scl', 'FLOAT_VECTOR', 'POINT')
    sf = []
    for v in scales:
        sf += [v, v, v]
    s.data.foreach_set('vector', sf)
    r = me.attributes.new('rot', 'FLOAT_VECTOR', 'POINT')
    rf = []
    for i, y in enumerate(yaws):
        tx, ty = (tilts[i] if tilts else (0.0, 0.0))
        rf += [tx, ty, y]
    r.data.foreach_set('vector', rf)
    me.update()
    ob = bpy.data.objects.new(name, me)
    sc.collection.objects.link(ob)
    ng = bpy.data.node_groups.new(name + '_GN', 'GeometryNodeTree')
    ng.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    N, L = ng.nodes, ng.links
    gi = N.new('NodeGroupInput')
    go = N.new('NodeGroupOutput')
    ci = N.new('GeometryNodeCollectionInfo')
    ci.inputs['Collection'].default_value = coll
    ci.inputs['Separate Children'].default_value = True
    ci.inputs['Reset Children'].default_value = True
    iop = N.new('GeometryNodeInstanceOnPoints')
    iop.inputs['Pick Instance'].default_value = True
    na_pick = N.new('GeometryNodeInputNamedAttribute')
    na_pick.data_type = 'INT'
    na_pick.inputs['Name'].default_value = 'pick'
    na_scl = N.new('GeometryNodeInputNamedAttribute')
    na_scl.data_type = 'FLOAT_VECTOR'
    na_scl.inputs['Name'].default_value = 'scl'
    na_rot = N.new('GeometryNodeInputNamedAttribute')
    na_rot.data_type = 'FLOAT_VECTOR'
    na_rot.inputs['Name'].default_value = 'rot'
    e2r = N.new('FunctionNodeEulerToRotation')
    L.new(gi.outputs[0], iop.inputs['Points'])
    L.new(ci.outputs['Instances'], iop.inputs['Instance'])
    L.new(na_pick.outputs['Attribute'], iop.inputs['Instance Index'])
    # wind: whole-tree sway about the base, driven by scene time (frame_current / fps); per-tree phase from position, plus a travelling gust
    tm = N.new('GeometryNodeInputSceneTime')
    pos = N.new('GeometryNodeInputPosition')
    def _m(op, a=None, b=None):
        n = N.new('ShaderNodeMath')
        n.operation = op
        if a is not None and not hasattr(a, 'node'):
            n.inputs[0].default_value = a
        if b is not None and not hasattr(b, 'node'):
            n.inputs[1].default_value = b
        return n
    px = N.new('ShaderNodeSeparateXYZ')
    L.new(pos.outputs['Position'], px.inputs[0])
    ph = _m('ADD'); L.new(_m('MULTIPLY', None, 0.071).outputs[0], ph.inputs[0]) if False else None
    ax_ = _m('MULTIPLY', None, 0.071); L.new(px.outputs['X'], ax_.inputs[0])
    ay_ = _m('MULTIPLY', None, 0.053); L.new(px.outputs['Y'], ay_.inputs[0])
    phs = _m('ADD'); L.new(ax_.outputs[0], phs.inputs[0]); L.new(ay_.outputs[0], phs.inputs[1])
    t1 = _m('MULTIPLY', None, 1.35); L.new(tm.outputs['Seconds'], t1.inputs[0])
    a1 = _m('ADD'); L.new(t1.outputs[0], a1.inputs[0]); L.new(phs.outputs[0], a1.inputs[1])
    s1 = _m('SINE'); L.new(a1.outputs[0], s1.inputs[0])
    t2 = _m('MULTIPLY', None, 0.45); L.new(tm.outputs['Seconds'], t2.inputs[0])
    a2 = _m('SUBTRACT'); L.new(t2.outputs[0], a2.inputs[0]); L.new(phs.outputs[0], a2.inputs[1])
    s2 = _m('SINE'); L.new(a2.outputs[0], s2.inputs[0])
    gust = _m('MULTIPLY', None, 1.0); L.new(s2.outputs[0], gust.inputs[0])
    gl = _m('MAXIMUM', 0.0); L.new(gust.outputs[0], gl.inputs[0]); gl.inputs[1].default_value = 0.0
    amp = _m('MULTIPLY', 0.010); L.new(s1.outputs[0], amp.inputs[1])
    gp = _m('MULTIPLY', None, 0.020); L.new(gl.outputs[0], gp.inputs[0])
    tot = _m('ADD'); L.new(amp.outputs[0], tot.inputs[0]); L.new(gp.outputs[0], tot.inputs[1])
    wsc = float(os.environ.get('CINE_WIND', '1.0'))
    wt = _m('MULTIPLY', None, wsc); L.new(tot.outputs[0], wt.inputs[0])
    wx = N.new('ShaderNodeCombineXYZ'); L.new(wt.outputs[0], wx.inputs['Y'])
    wy = _m('MULTIPLY', None, 0.45); L.new(wt.outputs[0], wy.inputs[0])
    L.new(wy.outputs[0], wx.inputs['X'])
    vadd = N.new('ShaderNodeVectorMath'); vadd.operation = 'ADD'
    L.new(na_rot.outputs['Attribute'], vadd.inputs[0]); L.new(wx.outputs[0], vadd.inputs[1])
    L.new(vadd.outputs[0], e2r.inputs['Euler'])
    L.new(e2r.outputs['Rotation'], iop.inputs['Rotation'])
    L.new(na_scl.outputs['Attribute'], iop.inputs['Scale'])
    L.new(iop.outputs['Instances'], go.inputs[0])
    md = ob.modifiers.new('Instances', 'NODES')
    md.node_group = ng
    return ob
