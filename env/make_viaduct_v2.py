"""Viaduct V2 - detailed masonry arched viaduct (headless Blender).

blender -b --factory-startup --python tools/env/make_viaduct_v2.py -- Env_Viaduct_Stone_V2

Coordinates = Blender metres, origin = car origin (UE actor sits at (-1100,0,0)). Deck top z = DECK_TOP.
UV.x carries snow amount (0 stone .. 1 snow) exactly like env_lib_v5, UV.y = 0.5. Material slot: M_Env_Stone.
"""
import bpy, bmesh, math, random, os, sys
from mathutils import Vector, Matrix, geometry, noise

NAME = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else 'Env_Viaduct_Stone_V2'
OUT = r'D:\Unreal engine\Game\assets\models\env'

ZTOP = -1.76            # stone deck top (track ballast sits on it)
ZB = -78.0              # pier foot (buried in terrain)
SPAN = 24.0
NB = 20                                                  # bays (was 12)
SUPPORTS = [-144.0 + SPAN * k for k in range(NB + 1)]   # 0 and NB are the abutments
X_L, X_R = -163.0, SUPPORTS[-1] + 16.0
rnd = random.Random(11)

bm = bmesh.new()
uvl = bm.loops.layers.uv.verify()


def hw(z):             # half-width (y) of the structure at height z  (flares with depth)
    return 4.2 + 0.07 * (ZTOP - z)


def wx(z):             # pier thickness (x) at height z
    return 7.0 + 0.05 * (ZTOP - z)


# arch geometry (semicircle, crown 3.0 m under deck top)
R = 8.0
for _ in range(20):
    zs_ = ZTOP - 3.0 - R
    R = (SPAN - wx(zs_)) / 2.0
ZS = ZTOP - 3.0 - R
print('arch radius', round(R, 3), 'spring z', round(ZS, 3))


def snow_for(n, zc, extra=0.0):
    if n.z > 0.55:
        return min(1.0, 0.86 + 0.12 * rnd.random())
    if n.z < -0.35:
        return 0.0
    base = 0.03 + 0.05 * rnd.random()
    if zc > -14.0:                      # upper masonry catches wind-blown snow
        base += 0.10 * rnd.random() + extra
    return min(0.6, base)


def finish_face(f, extra=0.0):
    zc = sum(v.co.z for v in f.verts) / len(f.verts)
    u = snow_for(f.normal, zc, extra)
    for l in f.loops:
        l[uvl].uv = (u, 0.5)


CUBE = [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]


def hexa(pts, snow=None):
    """8 points: bottom quad 0..3 (ccw seen from above), top quad 4..7 above them."""
    vs = [bm.verts.new(p) for p in pts]
    fs = []
    for idx in CUBE:
        try:
            fs.append(bm.faces.new([vs[i] for i in idx]))
        except ValueError:
            pass
    bmesh.ops.recalc_face_normals(bm, faces=fs)
    for f in fs:
        f.normal_update()
        finish_face(f)
        if snow is not None and f.normal.z > 0.5:
            for l in f.loops:
                l[uvl].uv = (snow, 0.5)
    return fs


def box(x0, x1, y0, y1, z0, z1, snow=None):
    return hexa([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
                 (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], snow)


# ------------------------------------------------------------------ main body (extruded profile)
def build_profile():
    pts = []                         # (x, z) counter-clockwise
    pts.append((X_L, ZB))
    for k, xs_ in enumerate(SUPPORTS):
        xl = xs_ - wx(ZB) / 2.0; xr = xs_ + wx(ZB) / 2.0
        if k == 0:
            pts.append((xr, ZB))
        elif k == NB:
            pts.append((xl, ZB)); pts.append((X_R, ZB))
        else:
            pts.append((xl, ZB)); pts.append((xr, ZB))
        if k < NB:
            pts.append((xs_ + wx(ZS) / 2.0, ZS))                     # up the right face
            cx = xs_ + SPAN / 2.0
            n = 28
            for i in range(1, n):                                      # soffit left -> right
                phi = math.pi * (1 - i / n)
                pts.append((cx + R * math.cos(phi), ZS + R * math.sin(phi)))
            pts.append((cx + R, ZS))                                   # = left face of next support at spring
            # (down the left face of support k+1 happens as that support's first foot vertex)
    pts.append((X_R, ZTOP))
    pts.append((X_L, ZTOP))
    return pts


P = build_profile()
# remove consecutive duplicates
Q = []
for p in P:
    if not Q or (abs(p[0] - Q[-1][0]) > 1e-6 or abs(p[1] - Q[-1][1]) > 1e-6):
        Q.append(p)
P = Q


def vert(x, z, side):
    return bm.verts.new((x, side * hw(z), z))


def make_body(P):
    n = len(P)
    # signed area -> ensure CCW
    area = sum(P[i][0] * P[(i + 1) % n][1] - P[(i + 1) % n][0] * P[i][1] for i in range(n)) / 2.0
    if area < 0:
        P = P[::-1]
    tris = geometry.tessellate_polygon([[Vector((p[0], p[1], 0.0)) for p in P]])
    F = [vert(p[0], p[1], 1.0) for p in P]
    B = [vert(p[0], p[1], -1.0) for p in P]
    fs = []
    for t in tris:                                 # front (+y)  normal +y  : (x,z) ccw seen from -y?  fix by hint
        f = bm.faces.new([F[t[0]], F[t[1]], F[t[2]]]); fs.append((f, Vector((0, 1, 0))))
        g = bm.faces.new([B[t[2]], B[t[1]], B[t[0]]]); fs.append((g, Vector((0, -1, 0))))
    for i in range(n):
        j = (i + 1) % n
        try:
            f = bm.faces.new([F[i], B[i], B[j], F[j]])
        except ValueError:
            continue
        dx = P[j][0] - P[i][0]; dz = P[j][1] - P[i][1]
        fs.append((f, Vector((dz, 0, -dx))))      # outward for CCW outline in (x,z)
    for f, hint in fs:
        f.normal_update()
        if f.normal.dot(hint) < 0:
            f.normal_flip()
        f.normal_update()
        finish_face(f, 0.0)


make_body(P)

# ------------------------------------------------------------------ pier ledges (string courses) + imposts
LEDGE_Z = [ZS] + [ZS - 10.0 * i for i in range(1, 7) if ZS - 10.0 * i > ZB + 4.0]
for k, xs_ in enumerate(SUPPORTS[1:-1], start=1):
    for zl in LEDGE_Z:
        w = wx(zl) / 2.0; h = hw(zl)
        e = 0.55 if zl == ZS else 0.38
        t = 0.9 if zl == ZS else 0.7
        z0 = zl - t * 0.5; z1 = zl + t * 0.5
        w0, h0 = w + e, h + e
        w1, h1 = w + e * 0.35, h + e * 0.35
        hexa([(xs_ - w0, -h0, z0), (xs_ + w0, -h0, z0), (xs_ + w0, h0, z0), (xs_ - w0, h0, z0),
              (xs_ - w1, -h1, z1), (xs_ + w1, -h1, z1), (xs_ + w1, h1, z1), (xs_ - w1, h1, z1)], snow=0.93)

# abutment ledges on their pier-side faces
for k in (0, NB):
    for zl in LEDGE_Z:
        xs_ = SUPPORTS[k]
        w = wx(zl) / 2.0; h = hw(zl); e = 0.4
        xa = xs_ + (w if k == 0 else -w)
        xb = xa + (e if k == 0 else -e)
        box(min(xa, xb), max(xa, xb), -(h + e), h + e, zl - 0.35, zl + 0.35, snow=0.9)

# ------------------------------------------------------------------ arch rings, voussoirs, keystones
def arch_block(cx, r0, r1, a0, a1, proud, side):
    pts = []
    for z_i, (rr) in enumerate((r0, r1)):
        pass
    corners = []
    for rr in (r0, r1):
        for aa in (a0, a1):
            x = cx + rr * math.cos(aa); z = ZS + rr * math.sin(aa)
            corners.append((x, z))
    # corners order: (r0,a0),(r0,a1),(r1,a0),(r1,a1)
    (xa, za), (xb, zb_), (xc, zc), (xd, zd) = corners
    def yin(z): return side * (hw(z) - 0.08)
    def yout(z): return side * (hw(z) + proud)
    # bottom quad = inner radius pair, top quad = outer radius pair, tilt handled by hint-based recalc
    P8 = [(xa, yin(za), za), (xb, yin(zb_), zb_), (xb, yout(zb_), zb_), (xa, yout(za), za),
          (xc, yin(zc), zc), (xd, yin(zd), zd), (xd, yout(zd), zd), (xc, yout(zc), zc)]
    hexa(P8)


for k in range(NB):
    cx = SUPPORTS[k] + SPAN / 2.0
    N = 11
    for side in (1.0, -1.0):
        for i in range(N):
            a0 = math.pi * i / N; a1 = math.pi * (i + 1) / N
            crown = (i == N // 2)
            proud = 0.62 if crown else (0.44 if i % 2 else 0.30)
            r_out = R + (1.75 if crown else 1.15)
            arch_block(cx, R - 0.02, r_out, a0 + 0.004, a1 - 0.004, proud, side)
        # tympanum drip course just above the ring
        for i in range(N * 2):
            a0 = math.pi * i / (N * 2); a1 = math.pi * (i + 1) / (N * 2)
            arch_block(cx, R + 1.15, R + 1.45, a0, a1, 0.14, side)

# ------------------------------------------------------------------ pilasters above piers (cornice -> spring)
for k in range(NB + 1):
    xs_ = SUPPORTS[k]
    for side in (1.0, -1.0):
        z_top = ZTOP - 0.9; z_bot = ZS + 0.4
        for (w_, proud) in ((1.7, 0.30),):
            P8 = []
            for xx0, xx1 in ((xs_ - w_, xs_ + w_),):
                P8 = [(xx0, side * (hw(z_bot) - 0.08), z_bot), (xx1, side * (hw(z_bot) - 0.08), z_bot),
                      (xx1, side * (hw(z_bot) + proud), z_bot), (xx0, side * (hw(z_bot) + proud), z_bot),
                      (xx0, side * (hw(z_top) - 0.08), z_top), (xx1, side * (hw(z_top) - 0.08), z_top),
                      (xx1, side * (hw(z_top) + proud), z_top), (xx0, side * (hw(z_top) + proud), z_top)]
            hexa(P8, snow=0.88)

# ------------------------------------------------------------------ cornice, corbels, parapet, coping, pilasters
for side in (1.0, -1.0):
    xa = X_L
    while xa < X_R - 0.01:
        xb = min(X_R, xa + 6.0)
        # cornice slab (overhang)
        y_in, y_out = side * hw(ZTOP), side * (hw(ZTOP) + 0.75)
        box(xa, xb, min(y_in, y_out), max(y_in, y_out), ZTOP - 1.0, ZTOP, snow=0.9)
        xa = xb
    # corbels
    x = X_L + 1.2
    while x < X_R - 1.0:
        y_a = side * (hw(ZTOP - 1.0) - 0.05); y_b = side * (hw(ZTOP - 1.0) + 0.55)
        box(x - 0.45, x + 0.45, min(y_a, y_b), max(y_a, y_b), ZTOP - 2.2, ZTOP - 1.0)
        x += 2.4
    # parapet wall + coping
    y0 = side * 4.35; y1 = side * 4.95
    box(X_L, X_R, min(y0, y1), max(y0, y1), ZTOP, ZTOP + 1.15)
    y0c = side * 4.22; y1c = side * 5.08
    box(X_L, X_R, min(y0c, y1c), max(y0c, y1c), ZTOP + 1.15, ZTOP + 1.38, snow=0.97)
    # pilasters on the parapet over every support
    for xs_ in SUPPORTS:
        y0p = side * 4.18; y1p = side * 5.15
        box(xs_ - 0.75, xs_ + 0.75, min(y0p, y1p), max(y0p, y1p), ZTOP, ZTOP + 1.75, snow=0.97)
        box(xs_ - 0.95, xs_ + 0.95, min(y0p - side * 0.08, y1p + side * 0.08), max(y0p - side * 0.08, y1p + side * 0.08), ZTOP + 1.75, ZTOP + 1.95, snow=0.98)

# ------------------------------------------------------------------ snow drifts along the inside of the parapets
for side in (1.0, -1.0):
    nodes = []
    x = X_L
    while x <= X_R + 0.01:
        h = 0.10 + 0.55 * max(0.0, noise.fractal(Vector((x * 0.07, side * 3.1, 2.0)), 0.9, 2.0, 3) + 0.35)
        nodes.append((x, h)); x += 3.0
    for (xa, ha), (xb, hb) in zip(nodes[:-1], nodes[1:]):
        yo = side * 4.34; yi = side * 3.35
        P8 = [(xa, yo, ZTOP), (xb, yo, ZTOP), (xb, yi, ZTOP), (xa, yi, ZTOP),
              (xa, yo, ZTOP + ha), (xb, yo, ZTOP + hb), (xb, yi, ZTOP + 0.04), (xa, yi, ZTOP + 0.04)]
        hexa(P8, snow=1.0)

# ------------------------------------------------------------------ export
bmesh.ops.scale(bm, vec=(100, 100, 100), verts=bm.verts)
mat = bpy.data.materials.get('M_Env_Stone') or bpy.data.materials.new('M_Env_Stone')
me = bpy.data.meshes.new('TMP_' + NAME); bm.to_mesh(me)
tris = len(me.polygons); bm.free()
me.materials.append(mat)
ob = bpy.data.objects.new('TMP_' + NAME, me); bpy.context.scene.collection.objects.link(ob)
bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); bpy.context.view_layer.objects.active = ob
os.makedirs(OUT, exist_ok=True)
path = os.path.join(OUT, NAME + '.fbx')
bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={'MESH'}, apply_unit_scale=True,
                         apply_scale_options='FBX_SCALE_ALL', axis_forward='-Y', axis_up='Z',
                         mesh_smooth_type='OFF', path_mode='COPY', embed_textures=False, use_mesh_modifiers=True)
print('viaduct polys', tris, 'KB', os.path.getsize(path) // 1024, path)
