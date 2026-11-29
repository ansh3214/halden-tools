"""Env generator V5 - alpine terrain + varied clustered forest (headless Blender).

exec()'d by regen_all_v5.py. Same conventions as env_lib.py (metres in Blender, x100 on export,
UV.x carries 'snow amount' for M_Env_UV: 0 = dark rock/bark, 1 = snow).
Differences from V4: sharp ridged mountains out to 2.6 km, domain warping, strata on rock faces,
3 tree species x several variants x 3 LODs, clustered placement with clearings, treeline.
"""
import bpy, bmesh, math, random, time, os
from mathutils import Vector, noise

DECK = -1.2
HALF = 145.0
PORT_X = -148.8         # tunnel mouth plane (UE x = -15980)
HALF_R = 345.0          # far (+x) abutment; the near/tunnel side stays at HALF
SHIFT = HALF_R - HALF
OUT = r'D:\Unreal engine\Game\assets\models\env'
os.makedirs(OUT, exist_ok=True)
EXTENT = 2600.0


def smooth(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def fbm(x, y, f, z=0.0, octv=4, h=0.9):
    return noise.fractal(Vector((x * f, y * f, z)), h, 2.0, octv)


def rdg(x, y, f, z=0.0, octv=3):
    """sharp-crested ridges: 1-|noise| folded, squared; low octave count keeps large clean forms."""
    a = 0.0; amp = 1.0; tot = 0.0; fr = f
    for o in range(octv):
        nn = noise.noise(Vector((x * fr, y * fr, z + o * 3.7))) * 1.9
        v = max(0.0, 1.0 - math.sqrt(nn * nn + 0.02) + 0.14)
        a += amp * v * v; tot += amp; amp *= 0.42; fr *= 2.15
    return max(0.0, min(1.0, a / tot))


def H(x, y):
    # domain warp so ridges are never straight
    wx = x + 70.0 * fbm(x, y, 0.0035, 11.0, 3)
    wy = y + 70.0 * fbm(x, y, 0.0035, 23.0, 3)
    xc = x if x <= 0 else max(0.0, x - SHIFT)          # structural terms see the +x half stretched by SHIFT
    ax = abs(xc); ay = abs(y)
    r = math.hypot(x, y)
    trench = -72.0 * (1 - smooth(70, HALF + 5, ax)) * (1 - smooth(260, 520, ay))
    wall = 0.42 * max(0, ax - (HALF + 5)) * (0.6 + 0.4 * smooth(0, 300, ay))
    # flanking ridges (alpine) - the valley walls either side of the gorge
    ridge = smooth(220, 760, abs(wy)) * (70 + 400 * rdg(wx, wy, 0.0018, 2.0, 3) + 25 * max(0, fbm(wx, wy, 0.003, 2.0, 3) + 0.5))
    # far peaks - big snowy massifs, the skyline of the reference
    far = smooth(650, 2100, math.hypot(wx, wy)) * (140 + 880 * rdg(wx + 400, wy - 300, 0.00085, 6.0, 3) + 40 * max(0, fbm(wx, wy, 0.002, 4.0, 3) + 0.5))
    steep = smooth(60, 150, ax) * (1 - smooth(230, 420, ay))
    n = fbm(x, y, 0.016, 1.0, 4) * (4.0 + 7.0 * steep) * smooth(30, 160, ax + ay * 0.3)
    n += noise.ridged_multi_fractal(Vector((x * 0.03, y * 0.03, 7.0)), 1.0, 2.0, 2, 0.8, 1.0) * 2.0 * steep
    # rocky buttress texture on the walls
    n += rdg(x, y, 0.007, 9.0, 3) * 22.0 * smooth(120, 330, ax) * (1 - smooth(500, 900, ay))
    h = DECK - 0.6 + trench + wall + ridge + far + n
    if x < -HALF - 1:
        h += 28 * smooth(-HALF - 8, -HALF - 14, x) * (1 - smooth(30, 120, ay))
    if x > HALF_R - 5 and ay < 6:
        h = min(h, DECK - 0.6 + (0 if x < HALF_R + 25 else 0.12 * (x - HALF_R - 25)))
    # tunnel mouth: remove the snow mound that closed the bore. The mountain face stays at x < PORT_X, the corridor in front of it is lowered under the ballast.
    cc = smooth(PORT_X - 0.9, PORT_X - 0.4, x) * (1.0 - smooth(5.5, 16.0, ay)) * (1.0 - smooth(-135.0, -115.0, x))  # ends at the mouth; unbounded it left a strip across the gorge
    if cc > 0.0:
        h = h * (1.0 - cc) + (DECK - 3.4) * cc
    return h


def graded(mx, near, g, cap=20.0):
    pts = [0.0]; step = near
    while pts[-1] < mx:
        pts.append(pts[-1] + step); step = min(cap, step * g)
    pts = [p for p in pts if p < mx] + [mx]
    return sorted(set([-p for p in pts] + pts))


xs = graded(EXTENT, 1.4, 1.035)
ys = graded(EXTENT, 1.4, 1.035)
NX, NY = len(xs), len(ys)
Hm = [[H(x, y) for y in ys] for x in xs]


def _soften(passes):
    global Hm
    for _ in range(passes):
        new = [row[:] for row in Hm]
        for i in range(1, NX - 1):
            for j in range(1, NY - 1):
                w = smooth(450, 1000, math.hypot(xs[i], ys[j])) * 0.9
                if w <= 0.0:
                    continue
                a = (Hm[i - 1][j] + Hm[i + 1][j] + Hm[i][j - 1] + Hm[i][j + 1] + 4.0 * Hm[i][j]) / 8.0
                new[i][j] = Hm[i][j] * (1 - w) + a * w
        Hm = new


_soften(3)


def hat(i, j):
    return Hm[max(0, min(NX - 1, i))][max(0, min(NY - 1, j))]


def normal_z(i, j):
    gx = (hat(i + 1, j) - hat(i - 1, j)) / (xs[min(NX - 1, i + 1)] - xs[max(0, i - 1)])
    gy = (hat(i, j + 1) - hat(i, j - 1)) / (ys[min(NY - 1, j + 1)] - ys[max(0, j - 1)])
    return 1.0 / math.sqrt(1 + gx * gx + gy * gy)


def snow_u(i, j):
    nz = normal_z(i, j); h = Hm[i][j]; x = xs[i]; y = ys[j]
    u = smooth(0.50, 0.88, nz) * 0.74 + smooth(170, 520, h) * 0.55 + smooth(500, 900, h) * 0.35
    # rock strata / streaks so cliffs are not flat dark
    strata = 0.5 + 0.5 * fbm(x, y, 0.012, 5.0, 3)
    if nz < 0.66:
        u = min(u, 0.06 + 0.62 * smooth(380, 900, h) * (0.55 + 0.45 * strata) + 0.10 * strata * smooth(0.40, 0.66, nz))
    u *= 1.0 - 0.55 * forest_density(x, y, h) * smooth(0.55, 0.8, nz)
    return max(0.03, min(1.0, u))


def idx_at(axis, v):
    return min(range(len(axis)), key=lambda k: abs(axis[k] - v))


CUT_X = [0, idx_at(xs, -400), idx_at(xs, 400), NX - 1]
CUT_Y = [0, idx_at(ys, -400), idx_at(ys, 400), NY - 1]


def build_terrain_chunk(ci, cj):
    i0, i1 = CUT_X[ci], CUT_X[ci + 1]
    j0, j1 = CUT_Y[cj], CUT_Y[cj + 1]
    bm = bmesh.new()
    uv = bm.loops.layers.uv.verify()
    V = {}
    for i in range(i0, i1 + 1):
        for j in range(j0, j1 + 1):
            V[(i, j)] = bm.verts.new((xs[i], ys[j], Hm[i][j]))
    for i in range(i0, i1):
        for j in range(j0, j1):
            f = bm.faces.new((V[(i, j)], V[(i + 1, j)], V[(i + 1, j + 1)], V[(i, j + 1)]))
            f.smooth = True
            for l, (a, b) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))):
                l[uv].uv = (snow_u(a, b), 0.5)
    bm.normal_update()
    return bm


# ---------------------------------------------------------------- trees
def make_conifer(rnd, tiers, segs, height, width, droop, snow_bias, slender):
    """Layered conifer. Returns (verts, faces, uvs). z up, base at 0, total height ~ `height` metres.
    Each tier is a ragged cone skirt whose tips sag (droop); apex carries snow."""
    verts = []; faces = []; uvs = []
    # trunk
    tb = len(verts); tr = 0.16 * width
    for k in range(4):
        a = 2 * math.pi * k / 4
        verts.append((tr * math.cos(a), tr * math.sin(a), 0.0))
    verts.append((0, 0, height * 0.62))
    for k in range(4):
        faces.append((tb + k, tb + (k + 1) % 4, tb + 4)); uvs.append((0.02, 0.02, 0.05))
    z_start = height * 0.10
    span = height - z_start
    for t in range(tiers):
        f = t / max(1, tiers - 1)                         # 0 bottom .. 1 top
        z0 = z_start + span * (f * 0.86)
        th = span * (0.30 + 0.10 * (1 - f)) * (1.0 if not slender else 0.9)
        rad = width * (1.0 - 0.93 * f ** (0.85 if not slender else 1.1)) * (0.92 + 0.16 * rnd.random())
        rad = max(rad, 0.12 * width)
        base = len(verts)
        for k in range(segs):
            a = 2 * math.pi * (k + 0.35 * rnd.random()) / segs
            rr = rad * (1.0 if k % 2 == 0 else 0.62 + 0.2 * rnd.random()) * (0.88 + 0.24 * rnd.random())
            zz = z0 - droop * rad * (0.55 if k % 2 == 0 else 0.15) + 0.12 * rad * rnd.random()
            verts.append((rr * math.cos(a), rr * math.sin(a), zz))
        verts.append(((rnd.random() - 0.5) * 0.08 * rad, (rnd.random() - 0.5) * 0.08 * rad, z0 + th))
        u0 = min(0.5, 0.05 + 0.20 * f + snow_bias)         # skirt: mostly dark, a little snow
        u1 = min(1.0, u0 + 0.50 + 0.15 * f)                # apex: snowy
        for k in range(segs):
            faces.append((base + k, base + (k + 1) % segs, base + segs))
            uvs.append((u0 * (0.6 if k % 2 else 1.0), u0, u1))
    return verts, faces, uvs


def make_snag(rnd, height):
    """Dead / bare tree: trunk + a few short snowy limbs."""
    verts = []; faces = []; uvs = []
    r = 0.22
    for k in range(5):
        a = 2 * math.pi * k / 5
        verts.append((r * math.cos(a), r * math.sin(a), 0.0))
    verts.append((0.1, 0.05, height))
    for k in range(5):
        faces.append((k, (k + 1) % 5, 5)); uvs.append((0.03, 0.03, 0.18))
    for n in range(5):
        z = height * (0.35 + 0.12 * n); a = rnd.uniform(0, 6.28); L = height * (0.30 - 0.04 * n)
        b = len(verts)
        verts += [(0.07 * math.cos(a + 1.57), 0.07 * math.sin(a + 1.57), z), (-0.07 * math.cos(a + 1.57), -0.07 * math.sin(a + 1.57), z),
                  (L * math.cos(a), L * math.sin(a), z + 0.4 * L)]
        faces.append((b, b + 1, b + 2)); uvs.append((0.04, 0.04, 0.45))
    return verts, faces, uvs


def build_species():
    rnd = random.Random(7)
    sp = {'A': [], 'B': [], 'C': [], 'S': []}
    # LOD tuples (tiers, segs): near, mid, far
    lods = [(7, 10), (5, 7), (4, 5)]
    for v in range(5):   # A: tall slender spruce
        h = 6.5 + rnd.uniform(-0.6, 1.2)
        sp['A'].append([make_conifer(random.Random(100 + v * 7 + l), t, s, h, 1.15 + rnd.uniform(-0.1, 0.2), 0.30, 0.0, True) for l, (t, s) in enumerate(lods)])
    for v in range(4):   # B: broad, heavily snow-laden fir
        h = 5.2 + rnd.uniform(-0.4, 0.8)
        sp['B'].append([make_conifer(random.Random(200 + v * 7 + l), t, s, h, 1.8 + rnd.uniform(-0.15, 0.3), 0.42, 0.10, False) for l, (t, s) in enumerate(lods)])
    for v in range(3):   # C: snag
        h = 5.0 + rnd.uniform(-1, 1.5)
        g = make_snag(random.Random(300 + v), h)
        sp['C'].append([g, g, g])
    for v in range(3):   # S: young sapling cluster (small, round)
        h = 2.6 + rnd.uniform(-0.3, 0.5)
        sp['S'].append([make_conifer(random.Random(400 + v * 7 + l), max(3, t - 3), max(5, s - 2), h, 0.95, 0.28, 0.05, False) for l, (t, s) in enumerate(lods)])
    return sp


SPECIES = build_species()
_gx = xs; _gy = ys


def _bisect(arr, v):
    lo, hi = 0, len(arr) - 1
    while hi - lo > 1:
        m = (lo + hi) // 2
        if arr[m] <= v: lo = m
        else: hi = m
    return lo


def mesh_h(x, y):
    """height of the actual terrain mesh (bilinear) so trees sit on the surface even on the coarse far grid."""
    i = _bisect(xs, x); j = _bisect(ys, y)
    tx = (x - xs[i]) / (xs[i + 1] - xs[i]); ty = (y - ys[j]) / (ys[j + 1] - ys[j])
    a = Hm[i][j] * (1 - tx) + Hm[i + 1][j] * tx
    b = Hm[i][j + 1] * (1 - tx) + Hm[i + 1][j + 1] * tx
    return a * (1 - ty) + b * ty


def mesh_nz(x, y):
    i = _bisect(xs, x); j = _bisect(ys, y)
    return normal_z(i, j)


def add_tree(bm, uvl, tpl, x, y, z, s, yaw, lean=0.0):
    c, sn = math.cos(yaw), math.sin(yaw)
    vs = []
    for vx, vy, vz in tpl[0]:
        px = (vx * c - vy * sn) * s; py = (vx * sn + vy * c) * s; pz = vz * s
        px += lean * pz; vs.append(bm.verts.new((x + px, y + py, z + pz)))
    for f, u3 in zip(tpl[1], tpl[2]):
        try:
            face = bm.faces.new([vs[f[0]], vs[f[1]], vs[f[2]]])
        except ValueError:
            continue
        for l, u in zip(face.loops, u3):
            l[uvl].uv = (u, 0.5)


def forest_density(x, y, h):
    cl = fbm(x, y, 0.011, 9.0, 4)                         # clumps
    d = smooth(-0.12, 0.22, cl)
    d *= 1 - smooth(330, 470, h)                          # treeline
    d *= 0.35 + 0.65 * smooth(-0.35, 0.05, fbm(x, y, 0.03, 4.0, 2))   # fine clearings / gaps
    return min(1.0, d * 1.5)


def plant_forest(bm, ci, cj, seed):
    rnd = random.Random(seed)
    uvl = bm.loops.layers.uv.verify()
    x0, x1 = xs[CUT_X[ci]], xs[CUT_X[ci + 1]]
    y0, y1 = ys[CUT_Y[cj]], ys[CUT_Y[cj + 1]]
    x0 = max(x0, -EXTENT + 1); y0 = max(y0, -EXTENT + 1)
    stat = {'n': 0, 'tris': 0}

    def spacing(r):
        return 2.3 if r < 220 else (3.7 if r < 480 else (6.0 if r < 900 else 11.0))

    y = y0
    while y < y1:
        sp_row = spacing(math.hypot(x0 - 10, y))
        x = x0
        while x < x1:
            r = math.hypot(x - 10, y)
            sp = spacing(r)
            px = x + rnd.uniform(0, sp); py = y + rnd.uniform(0, sp)
            if x0 <= px < x1 and y0 <= py < y1 and r < 1900:
                h = mesh_h(px, py); nz = mesh_nz(px, py)
                corridor = abs(py) < 9 and (-HALF - 40) < px < (HALF_R + 40)
                if not corridor and nz > 0.60 and rnd.random() < forest_density(px, py, h) + 0.04:
                    lod = 0 if r < 230 else (1 if r < 650 else 2)
                    pick = rnd.random()
                    edge = 1.0 - smooth(0.60, 0.78, nz)      # steep bits favour snags
                    if pick < 0.06 + 0.14 * edge: key = 'C'
                    elif pick < 0.24: key = 'S'
                    elif pick < 0.62: key = 'A'
                    else: key = 'B'
                    tpl = rnd.choice(SPECIES[key])[lod]
                    far = 1.1 if r < 230 else (1.8 if r < 650 else 3.2)
                    s = far * rnd.uniform(0.75, 1.35) * (0.85 + 0.3 * smooth(-0.3, 0.3, fbm(px, py, 0.02, 6.0, 2)))
                    add_tree(bm, uvl, tpl, px, py, h - 0.35 * s, s, rnd.uniform(0, 6.28), rnd.uniform(-0.03, 0.03))
                    stat['n'] += 1; stat['tris'] += len(tpl[1])
            x += sp
        y += sp_row
    return stat['n']


MAT_NAME = 'M_Env_UV'


def get_mat():
    return bpy.data.materials.get(MAT_NAME) or bpy.data.materials.new(MAT_NAME)


def export_bm(bm, name, mat):
    bmesh.ops.scale(bm, vec=(100, 100, 100), verts=bm.verts)
    me = bpy.data.meshes.new('TMP_' + name); bm.to_mesh(me); bm.free()
    me.materials.append(mat)
    ob = bpy.data.objects.new('TMP_' + name, me); bpy.context.scene.collection.objects.link(ob)
    bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); bpy.context.view_layer.objects.active = ob
    path = os.path.join(OUT, name + '.fbx')
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={'MESH'}, apply_unit_scale=True,
                             apply_scale_options='FBX_SCALE_ALL', axis_forward='-Y', axis_up='Z',
                             mesh_smooth_type='OFF', path_mode='COPY', embed_textures=False, use_mesh_modifiers=True)
    tris = len(me.polygons)
    bpy.data.objects.remove(ob); bpy.data.meshes.remove(me)
    return path, tris
