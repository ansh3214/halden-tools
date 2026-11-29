"""Railway track for the viaduct + tunnel (headless Blender).  UV.x = snow amount (0 dark .. 1 snow), UV.y = 0.5.
blender -b --factory-startup --python tools/env/make_track_v2.py -- Env_Track_V2 [x0 x1]
Coordinates: Blender metres, origin = car origin (UE actor at (-1100,0,0)); rail head top z = -1.08 (matches wheel tread).
Gauge 1.435 m: rail centres y = +-0.7175.  Slots: M_Env_Rail, M_Env_Sleeper, M_Env_Ballast.
"""
import bpy, bmesh, math, random, os, sys
from mathutils import Vector, noise

args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
NAME = args[0] if args else 'Env_Track_V2'
X0 = float(args[1]) if len(args) > 2 else -176.0
X1 = float(args[2]) if len(args) > 2 else 262.0
OUT = r'D:\Unreal engine\Game\assets\models\env'
HEAD = -1.08
GAUGE = 0.7175
rnd = random.Random(21)
bm = bmesh.new()
uvl = bm.loops.layers.uv.verify()
MATS = ['M_Env_Rail', 'M_Env_Sleeper', 'M_Env_Ballast']


def fcreate(vs, mat, snow, smooth=False):
    try:
        f = bm.faces.new(vs)
    except ValueError:
        return None
    f.material_index = mat
    f.smooth = smooth
    for l in f.loops:
        l[uvl].uv = (snow, 0.5)
    return f


def box(c, size, mat, snow_top=0.0, snow_side=0.0, yaw=0.0):
    cx, cy, cz = c
    sx, sy, sz = [s / 2 for s in size]
    ca, sa = math.cos(yaw), math.sin(yaw)
    pts = []
    for dz in (-sz, sz):
        for (dx, dy) in ((-sx, -sy), (sx, -sy), (sx, sy), (-sx, sy)):
            pts.append((cx + dx * ca - dy * sa, cy + dx * sa + dy * ca, cz + dz))
    vs = [bm.verts.new(p) for p in pts]
    for idx, top in (((0, 3, 2, 1), 0), ((4, 5, 6, 7), 1), ((0, 1, 5, 4), 0), ((1, 2, 6, 5), 0), ((2, 3, 7, 6), 0), ((3, 0, 4, 7), 0)):
        fcreate([vs[i] for i in idx], mat, snow_top if top else snow_side)


def hexbolt(p, r, h, mat):
    x, y, z = p
    ring0 = [bm.verts.new((x + r * math.cos(a * math.pi / 3), y + r * math.sin(a * math.pi / 3), z)) for a in range(6)]
    ring1 = [bm.verts.new((x + r * math.cos(a * math.pi / 3), y + r * math.sin(a * math.pi / 3), z + h)) for a in range(6)]
    for a in range(6):
        fcreate([ring0[a], ring0[(a + 1) % 6], ring1[(a + 1) % 6], ring1[a]], mat, 0.0)
    fcreate(ring1, mat, 0.0)


# UIC60-like profile in (y, z) relative to the rail centreline, head top at z = 0  (CCW seen from +x)
PROF = [(-0.075, -0.172), (0.075, -0.172), (0.075, -0.152), (0.012, -0.138), (0.009, -0.075), (0.030, -0.065), (0.036, -0.050),
        (0.036, -0.010), (0.026, 0.0), (-0.026, 0.0), (-0.036, -0.010), (-0.036, -0.050), (-0.030, -0.065), (-0.009, -0.075), (-0.012, -0.138), (-0.075, -0.152)]


def rail_piece(yc, xa, xb):
    rings = []
    for x in (xa, xb):
        rings.append([bm.verts.new((x, yc + py, HEAD + pz)) for (py, pz) in PROF])
    n = len(PROF)
    for i in range(n):
        j = (i + 1) % n
        fcreate([rings[0][i], rings[1][i], rings[1][j], rings[0][j]], 0, 0.0, smooth=False)
    fcreate(rings[0][::-1], 0, 0.0)
    fcreate(rings[1], 0, 0.0)


# ---------------------------------------------------------------- rails (18 m lengths, 12 mm gaps, fishplates)
RL = 18.0
x = X0
joints = []
while x < X1:
    xb = min(X1, x + RL - 0.012)
    for s in (1, -1):
        rail_piece(s * GAUGE, x, xb)
    joints.append(xb + 0.006)
    x += RL
for xj in joints:
    for s in (1, -1):
        yc = s * GAUGE
        for side in (-1, 1):                                   # inner / outer fishplate
            box((xj, yc + side * 0.0235, HEAD - 0.100), (0.80, 0.014, 0.100), 0, 0.0, 0.0)
            for k in range(4):
                hexbolt((xj - 0.27 + 0.18 * k, yc + side * 0.0235 + side * 0.007, HEAD - 0.100), 0.016, 0.012 * side if False else 0.010, 0)

# ---------------------------------------------------------------- sleepers + tie plates + spikes
SP = 0.60
xs = X0 + 0.3
cnt = 0
while xs < X1:
    jitter = rnd.uniform(-0.008, 0.008)
    snow = max(0.0, 0.18 + 0.35 * noise.noise(Vector((xs * 0.05, 3.1, 1.7))))
    box((xs + jitter, 0.0, HEAD - 0.172 - 0.075), (0.26, 2.60, 0.150), 1, snow, 0.04, yaw=rnd.uniform(-0.01, 0.01))
    for s in (1, -1):
        box((xs + jitter, s * GAUGE, HEAD - 0.172 - 0.005), (0.28, 0.17, 0.012), 0, 0.0, 0.0)
        for (dx, dy) in ((-0.07, -0.062), (-0.07, 0.062), (0.07, -0.062), (0.07, 0.062)):
            hexbolt((xs + jitter + dx, s * GAUGE + dy, HEAD - 0.172 + 0.001), 0.013, 0.016, 0)
    xs += SP
    cnt += 1

# ---------------------------------------------------------------- ballast bed (noisy prism, closed) + stones
# cross-section (y, ztop) ; bottom plane at z = -2.40 (sits inside the deck / tunnel floor)
SEC = [(-3.35, -1.82), (-2.55, -1.54), (-1.95, -1.37), (-0.90, -1.345), (0.90, -1.345), (1.95, -1.37), (2.55, -1.54), (3.35, -1.82)]
ZB = -2.40
STEP = 0.5
prev = None
xr = X0
rows = []
while xr <= X1 + 1e-6:
    ring = []
    for k, (y, z) in enumerate(SEC):
        n = noise.noise(Vector((xr * 0.35, y * 0.9, 4.0))) * 0.045 + noise.noise(Vector((xr * 1.7, y * 2.2, 9.0))) * 0.018
        edge = 0.0 if 0 < k < len(SEC) - 1 else 0.0
        ring.append(bm.verts.new((xr, y, z + n * (1.0 if 1 <= k <= len(SEC) - 2 else 0.2))))
    ring.append(bm.verts.new((xr, SEC[-1][0], ZB)))
    ring.append(bm.verts.new((xr, SEC[0][0], ZB)))
    rows.append(ring)
    xr += STEP
nring = len(rows[0])
for a, b in zip(rows[:-1], rows[1:]):
    for i in range(nring):
        j = (i + 1) % nring
        if i < len(SEC) - 1:
            yc = (SEC[i][0] + SEC[i + 1][0]) / 2
            sn = 0.10 + 0.35 * max(0.0, noise.noise(Vector((a[0].co.x * 0.08, yc * 0.3, 2.0))) + 0.25)
            if abs(yc) > 2.4:
                sn += 0.20
            fcreate([a[i], b[i], b[j], a[j]], 2, min(0.8, sn), smooth=True)
        else:
            fcreate([a[i], b[i], b[j], a[j]], 2, 0.0)
for ring, ordr in ((rows[0], -1), (rows[-1], 1)):
    fcreate(ring[::ordr], 2, 0.0)

# stones: small angular lumps on the shoulders and between sleepers
def stone(c, r):
    pts = []
    for k in range(7):
        d = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-0.35, 1.0)))
        if d.length < 0.2:
            d = Vector((0.4, 0.3, 0.6))
        pts.append(Vector(c) + d.normalized() * r * rnd.uniform(0.7, 1.15))
    vs = [bm.verts.new(p) for p in pts]
    res = bmesh.ops.convex_hull(bm, input=vs)
    sn = 0.05 + 0.35 * rnd.random()
    for f in res['geom']:
        if isinstance(f, bmesh.types.BMFace):
            f.material_index = 2
            f.smooth = False
            for l in f.loops:
                l[uvl].uv = (sn, 0.5)
    for g in res.get('geom_interior', []):
        if isinstance(g, bmesh.types.BMVert) and g.is_valid:
            try:
                bm.verts.remove(g)
            except Exception:
                pass


nst = 0
xs2 = X0
while xs2 < X1:
    for _ in range(3):
        side = rnd.choice((-1, 1))
        y = side * rnd.uniform(1.15, 2.7)
        zt = -1.37 + (abs(y) - 1.2) * -0.12
        stone((xs2 + rnd.uniform(0, 1.0), y, zt - 0.01), rnd.uniform(0.035, 0.07))
        nst += 1
    xs2 += 1.0

print('sleepers', cnt, 'stones', nst, 'verts', len(bm.verts))

# ---------------------------------------------------------------- export
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
bmesh.ops.scale(bm, vec=(100, 100, 100), verts=bm.verts)
me = bpy.data.meshes.new('TMP_' + NAME)
bm.to_mesh(me)
tris = len(me.polygons)
bm.free()
for m in MATS:
    me.materials.append(bpy.data.materials.get(m) or bpy.data.materials.new(m))
ob = bpy.data.objects.new('TMP_' + NAME, me)
bpy.context.scene.collection.objects.link(ob)
bpy.ops.object.select_all(action='DESELECT')
ob.select_set(True)
bpy.context.view_layer.objects.active = ob
os.makedirs(OUT, exist_ok=True)
path = os.path.join(OUT, NAME + '.fbx')
bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={'MESH'}, apply_unit_scale=True,
                         apply_scale_options='FBX_SCALE_ALL', axis_forward='-Y', axis_up='Z',
                         mesh_smooth_type='FACE', path_mode='COPY', embed_textures=False, use_mesh_modifiers=False)
print('track polys', tris, 'KB', os.path.getsize(path) // 1024, path)
