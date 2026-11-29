import bpy, bmesh, math, random, time, pickle, os
from mathutils import Vector, noise

DECK = -1.2
HALF = 145.0
OUT = r'D:\Unreal engine\Game\assets\models\env'
os.makedirs(OUT, exist_ok=True)


def smooth(a, b, x):
    t = max(0, min(1, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def H(x, y):
    ax = abs(x); ay = abs(y)
    trench = -72.0 * (1 - smooth(70, HALF + 5, ax)) * (1 - smooth(260, 520, ay))
    wall = 0.42 * max(0, ax - (HALF + 5)) * (0.6 + 0.4 * smooth(0, 300, ay))
    ridge = smooth(230, 700, ay) * (70 + 150 * max(0, noise.fractal(Vector((x * 0.004, y * 0.004, 2.0)), 0.9, 2.1, 4) + 0.5))
    far = smooth(550, 1400, math.hypot(x, y)) * (110 + 170 * max(0, noise.fractal(Vector((x * 0.003 + 5, y * 0.003, 4.0)), 0.8, 2.2, 4) + 0.5))
    steep = smooth(60, 150, ax) * (1 - smooth(230, 420, ay))
    n = noise.fractal(Vector((x * 0.02, y * 0.02, 1.0)), 0.9, 2.0, 5) * (5.0 + 9.0 * steep) * smooth(30, 160, ax + ay * 0.3)
    n += noise.ridged_multi_fractal(Vector((x * 0.045, y * 0.045, 7.0)), 1.0, 2.0, 3, 0.8, 1.0) * 3.0 * steep
    h = DECK - 0.6 + trench + wall + ridge + far + n
    if x < -HALF - 1:
        h += 28 * smooth(-HALF - 8, -HALF - 14, x) * (1 - smooth(30, 120, ay))
    if x > HALF - 5 and ay < 6:
        h = min(h, DECK - 0.6 + (0 if ax < HALF + 25 else 0.12 * (ax - HALF - 25)))
    return h


def graded(mx, near, g):
    pts = [0.0]; step = near
    while pts[-1] < mx:
        pts.append(pts[-1] + step); step *= g
    pts = [p for p in pts if p < mx] + [mx]
    return sorted(set([-p for p in pts] + pts))


xs = graded(1500, 1.6, 1.05)
ys = graded(1500, 1.6, 1.05)
NX, NY = len(xs), len(ys)
Hm = [[H(x, y) for y in ys] for x in xs]


def hat(i, j):
    return Hm[max(0, min(NX - 1, i))][max(0, min(NY - 1, j))]


def normal_z(i, j):
    gx = (hat(i + 1, j) - hat(i - 1, j)) / (xs[min(NX - 1, i + 1)] - xs[max(0, i - 1)])
    gy = (hat(i, j + 1) - hat(i, j - 1)) / (ys[min(NY - 1, j + 1)] - ys[max(0, j - 1)])
    return 1.0 / math.sqrt(1 + gx * gx + gy * gy)


def snow_u(i, j):
    nz = normal_z(i, j); h = Hm[i][j]
    u = smooth(0.50, 0.86, nz) * 0.78 + smooth(140, 330, h) * 0.5
    if nz < 0.62: u = min(u, 0.10 + 0.25 * smooth(200, 400, h))   # dark rock faces
    return max(0.04, min(1.0, u))


# chunk boundaries (indices) : 3x3 chunks split at +-400 m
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
            f.smooth = True   # terrain smooth-shaded (trees stay flat); needs mesh_smooth_type='OFF' on export
            for l, (a, b) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))):
                l[uv].uv = (snow_u(a, b), 0.5)
    bm.normal_update()
    return bm


# ---- pine tree template (3 cone tiers) ----
def tree_template(segs=9):
    """Pine: dark trunk + 5 drooping tiers with ragged skirts; snow amount (UV.x) rises toward each tier tip."""
    verts = []; faces = []; uvs = []
    # trunk (thin tapered column)
    tb = len(verts)
    for k in range(5):
        a = 2 * math.pi * k / 5
        verts.append((0.18 * math.cos(a), 0.18 * math.sin(a), 0.0))
    verts.append((0, 0, 3.2))
    for k in range(5):
        faces.append((tb + k, tb + (k + 1) % 5, tb + 5))
        uvs.append((0.03, 0.03, 0.03))
    tiers = [(0.7, 3.0, 1.55, 0.09), (1.9, 2.8, 1.25, 0.12), (3.1, 2.6, 0.98, 0.16),
             (4.3, 2.3, 0.70, 0.22), (5.4, 2.1, 0.42, 0.32)]
    for z0, h, rad, u in tiers:
        base = len(verts)
        for k in range(segs):
            a = 2 * math.pi * k / segs
            r = rad * (1.0 if k % 2 == 0 else 0.72)          # ragged skirt
            z = z0 + (0.0 if k % 2 == 0 else 0.35)
            verts.append((r * math.cos(a), r * math.sin(a), z))
        verts.append((0, 0, z0 + h))
        for k in range(segs):
            faces.append((base + k, base + (k + 1) % segs, base + segs))
            uvs.append((u, u, min(1.0, u + 0.60)))
    return verts, faces, uvs


TT = tree_template()


def add_tree(bm, uvl, x, y, z, s, yaw):
    c, sn = math.cos(yaw), math.sin(yaw)
    vs = [bm.verts.new((x + (vx * c - vy * sn) * s, y + (vx * sn + vy * c) * s, z + vz * s)) for vx, vy, vz in TT[0]]
    for f, u3 in zip(TT[1], TT[2]):
        face = bm.faces.new([vs[f[0]], vs[f[1]], vs[f[2]]])
        for l, u in zip(face.loops, u3):
            l[uvl].uv = (u, 0.5)


def terrain_at(x, y):
    return H(x, y)


def slope_ok(x, y):
    e = 3.0
    gx = (H(x + e, y) - H(x - e, y)) / (2 * e); gy = (H(x, y + e) - H(x, y - e)) / (2 * e)
    return 1.0 / math.sqrt(1 + gx * gx + gy * gy)


def plant_forest(bm, ci, cj, seed):
    rnd = random.Random(seed)
    uvl = bm.loops.layers.uv.verify()
    x0, x1 = xs[CUT_X[ci]], xs[CUT_X[ci + 1]]
    y0, y1 = ys[CUT_Y[cj]], ys[CUT_Y[cj + 1]]
    n = 0
    # density by distance from the car
    def spacing(r):
        return 4.2 if r < 300 else (10.0 if r < 700 else 24.0)
    # jittered grid with per-cell spacing
    y = y0
    while y < y1:
        x = x0
        while x < x1:
            r = math.hypot(x - 10, y)
            sp = spacing(r)
            px = x + rnd.uniform(0, sp); py = y + rnd.uniform(0, sp)
            if x0 <= px < x1 and y0 <= py < y1:
                nz = slope_ok(px, py); h = H(px, py)
                corridor = abs(py) < 9 and abs(px) < HALF + 40
                if not corridor and nz > 0.62 and h < 330 + rnd.uniform(-40, 40):
                    s = (1.0 + rnd.uniform(-0.25, 0.35)) * (1.0 if r < 300 else (1.7 if r < 700 else 3.2))
                    add_tree(bm, uvl, px, py, h - 0.3, s, rnd.uniform(0, 6.28)); n += 1
            x += sp
        y += spacing(math.hypot(x0 - 10, y))
    return n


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
