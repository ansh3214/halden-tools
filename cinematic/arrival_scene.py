"""Chapter 1 opening - ARRIVAL shots A / B / C (train bursts out of the tunnel onto the viaduct). Blender 5.x, headless.

  still:  blender -b --factory-startup --python arrival_scene.py -- still <shot A|B|C> <IntroT seconds> <out.png> [spp] [w] [h]
  anim :  blender -b --factory-startup --python arrival_scene.py -- anim <shot> <frame0> <frame1> <outdir> [spp] [w] [h]    (resumable)

World frame (metres): x = UE x/100, y = -UE y/100, z = UE z/100.  Environment objects live under EnvRoot at x = -11 m (the UE env actors
sit at (-1100,0,0)); env-local x of the tunnel mouth is PORT_X = -148.8 (world -159.8).  Train motion = UE TrainTick law (see train_off()).
Env vars: CINE_NOVEG=1 skip trees/rocks, CINE_NOTRAIN=1, CINE_FAST=1 (coarse terrain patch).
"""
import bpy, bmesh, sys, os, math, random, re, time
print = __import__("functools").partial(print, flush=True)
import faulthandler; faulthandler.dump_traceback_later(int(os.environ.get("CINE_DUMP","0")) or 99999, exit=True)
from mathutils import Vector, Matrix, noise

ROOT = r'D:\Unreal engine\Game'
CINE = os.path.join(ROOT, 'tools', 'cinematic')
_argv_full = list(sys.argv)
MY = _argv_full[_argv_full.index('--') + 1:] if '--' in _argv_full else ['still', 'A', '14.0', 'C:/tmp/arr.png']
ENVD = os.path.join(ROOT, 'assets', 'models', 'env')
LOCOD = os.path.join(ROOT, 'assets', 'models', 'loco')
KITD = os.path.join(ROOT, 'assets', 'models', 'kit')

exec(open(os.path.join(CINE, 'cine_lib.py'), encoding='utf8').read())
exec(open(os.path.join(CINE, 'env_mats.py'), encoding='utf8').read())
exec(open(os.path.join(CINE, 'cine_polish.py'), encoding='utf8').read())
exec(open(os.path.join(CINE, 'vegetation.py'), encoding='utf8').read())

# terrain generator (own namespace: it defines H, smooth, fbm ... that must not collide with the loco generator)
E = {'__name__': 'envlib'}
exec(open(os.path.join(ROOT, 'tools', 'env', 'env_lib_v5.py'), encoding='utf8').read(), E)
# Blender-only art direction (the UE terrain generator is untouched): compress the height of the far valley walls / massifs beyond ~350 m so
# shot A sees over them to a lower skyline and sky.  CINE_FLANK = fraction removed at full effect (0 = original terrain).
_FL = float(os.environ.get('CINE_FLANK', '0.7'))
if _FL > 0:
    _xs, _ys, _Hm, _sm_ = E['xs'], E['ys'], E['Hm'], E['smooth']
    for _i, _x in enumerate(_xs):
        for _j, _y in enumerate(_ys):
            _w = _FL * _sm_(350.0, 800.0, math.hypot(_x, _y))
            if _w > 0.0:
                _Hm[_i][_j] = -73.0 + (_Hm[_i][_j] + 73.0) * (1.0 - _w)

# Blender-only: fuller forest on the lower slopes (the generator leaves large bare clearings that read as unfinished in close shots)
_fd0 = E['forest_density']
def _fd_boost(x, y, h):
    return min(1.0, _fd0(x, y, h) * 1.30 + float(os.environ.get('CINE_FOREST', '0.22')) * (1.0 - E['smooth'](150.0, 330.0, h)))
E['forest_density'] = _fd_boost
# loco generator (own namespace)
LG = {'__name__': 'locolib'}
sys.argv = ['blender', '--', 'none']
exec(open(os.path.join(ROOT, 'tools', 'loco', 'build_loco.py'), encoding='utf8').read(), LG)
sys.argv = _argv_full

ENV_SHIFT = -11.0
PORT_X = E['PORT_X']
FPS = 24


def ue(x, y, z):
    return Vector((x / 100.0, -y / 100.0, z / 100.0))


# ======================================================================================= train motion (UE TrainTick, metres)
def _sb(u):
    return min(1.0, max(0.0, (u - 8.6) / 6.0))


def train_off(t):
    u = t - 13.0
    sb = _sb(u)
    return min(0.0, -352.8 + 28.0 * min(u, 8.6) + 168.0 * (sb - sb ** 3 / 3.0))


def train_speed(t):
    u = t - 13.0
    sb = _sb(u)
    return 28.0 if u < 8.6 else 28.0 * max(0.0, 1.0 - sb * sb)


# ======================================================================================= terrain
def corr_w(y):
    return E['smooth'](5.0, 22.0, abs(y))


def detail(x, y):
    f, r = E['fbm'], E['rdg']
    return corr_w(y) * (0.55 * f(x, y, 0.30, 3.0, 3) + 0.30 * r(x, y, 0.55, 5.0, 2))


def _aligned(v, axis):
    return axis[min(range(len(axis)), key=lambda k: abs(axis[k] - v))]


PATCH = (_aligned(-330, E['xs']), _aligned(420, E['xs']), _aligned(-130, E['ys']), _aligned(130, E['ys']))


def H2(x, y):
    """env_lib_v5.H with ONE change: the railway-cutting carve in front of the tunnel mouth fades out ~6-20 m past the portal instead of
    running along the whole viaduct (which left a track-level ribbon + a rock wall right behind the arches in the game)."""
    sm, fbm, rdg = E['smooth'], E['fbm'], E['rdg']
    DECK, HALF, HALF_R, SHIFT, PORT = E['DECK'], E['HALF'], E['HALF_R'], E['SHIFT'], E['PORT_X']
    wx = x + 70.0 * fbm(x, y, 0.0035, 11.0, 3)
    wy = y + 70.0 * fbm(x, y, 0.0035, 23.0, 3)
    xc = x if x <= 0 else max(0.0, x - SHIFT)
    ax = abs(xc)
    ay = abs(y)
    trench = -72.0 * (1 - sm(70, HALF + 5, ax)) * (1 - sm(260, 520, ay))
    wall = 0.42 * max(0, ax - (HALF + 5)) * (0.6 + 0.4 * sm(0, 300, ay))
    ridge = sm(220, 760, abs(wy)) * (70 + 400 * rdg(wx, wy, 0.0018, 2.0, 3) + 25 * max(0, fbm(wx, wy, 0.003, 2.0, 3) + 0.5))
    far = sm(650, 2100, math.hypot(wx, wy)) * (140 + 880 * rdg(wx + 400, wy - 300, 0.00085, 6.0, 3) + 40 * max(0, fbm(wx, wy, 0.002, 4.0, 3) + 0.5))
    steep = sm(60, 150, ax) * (1 - sm(230, 420, ay))
    n = fbm(x, y, 0.016, 1.0, 4) * (4.0 + 7.0 * steep) * sm(30, 160, ax + ay * 0.3)
    n += noise.ridged_multi_fractal(Vector((x * 0.03, y * 0.03, 7.0)), 1.0, 2.0, 2, 0.8, 1.0) * 2.0 * steep
    n += rdg(x, y, 0.007, 9.0, 3) * 22.0 * sm(120, 330, ax) * (1 - sm(500, 900, ay))
    h = DECK - 0.6 + trench + wall + ridge + far + n
    if x < -HALF - 1:
        h += 28 * sm(-HALF - 8, -HALF - 14, x) * (1 - sm(30, 120, ay))
    if x > HALF_R - 5 and ay < 6:
        h = min(h, DECK - 0.6 + (0 if x < HALF_R + 25 else 0.12 * (x - HALF_R - 25)))
    cc = sm(PORT - 0.9, PORT - 0.4, x) * (1.0 - sm(5.5, 16.0, ay)) * (1.0 - sm(PORT + 6.0, PORT + 20.0, x))
    if cc > 0.0:
        h = h * (1.0 - cc) + (DECK - 3.4) * cc
    return h


def patch_height(x, y):
    px0, px1, py0, py1 = PATCH
    edge = min(x - px0, px1 - x, y - py0, py1 - y)
    a = E['smooth'](0.0, 18.0, edge)
    return E['mesh_h'](x, y) * (1.0 - a) + (H2(x, y) + detail(x, y)) * a


def ground_z(x, y):
    px0, px1, py0, py1 = PATCH
    if px0 <= x <= px1 and py0 <= y <= py1:
        return patch_height(x, y)
    return E['mesh_h'](x, y)


def slope_nz(x, y, s=1.5):
    gx = (ground_z(x + s, y) - ground_z(x - s, y)) / (2 * s)
    gy = (ground_z(x, y + s) - ground_z(x, y - s)) / (2 * s)
    return 1.0 / math.sqrt(1.0 + gx * gx + gy * gy)


def snow_amount(x, y, h, nz):
    sm = E['smooth']
    u = sm(0.50, 0.88, nz) * 0.74 + sm(170, 520, h) * 0.55 + sm(500, 900, h) * 0.35
    strata = 0.5 + 0.5 * E['fbm'](x, y, 0.012, 5.0, 3)
    if nz < 0.66:
        u = min(u, 0.06 + 0.62 * sm(380, 900, h) * (0.55 + 0.45 * strata) + 0.10 * strata * sm(0.40, 0.66, nz))
    fd = E['forest_density'](x, y, h)
    u *= 1.0 - 0.55 * fd * sm(0.55, 0.8, nz)
    return max(0.03, min(1.0, u)), fd


def build_terrain(sc, root, mat):
    xs, ys, Hm = E['xs'], E['ys'], E['Hm']
    NX, NY = len(xs), len(ys)
    px0, px1, py0, py1 = PATCH
    t0 = time.time()
    # ---- coarse global terrain with a hole under the patch
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.verify()
    V, U = {}, {}

    def vert(i, j):
        k = (i, j)
        if k not in V:
            V[k] = bm.verts.new((xs[i], ys[j], Hm[i][j]))
            h = Hm[i][j]
            nz = E['normal_z'](i, j)
            U[k] = snow_amount(xs[i], ys[j], h, nz)
        return V[k]
    for i in range(NX - 1):
        for j in range(NY - 1):
            cx, cy = 0.5 * (xs[i] + xs[i + 1]), 0.5 * (ys[j] + ys[j + 1])
            if px0 < cx < px1 and py0 < cy < py1:
                continue
            ci = ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))
            f = bm.faces.new([vert(*c) for c in ci])
            f.smooth = True
            for l, c in zip(f.loops, ci):
                l[uvl].uv = U[c]
    if os.environ.get('CINE_POLISH', '1') != '0' and os.environ.get('CINE_SKIRT', '1') != '0':
        # shot B looks down the valley toward +x where the generated terrain just stops (a straight-edged gap to the sky):
        # continue the edge profile ~2.5 km outward so the valley runs off into the compositor fog instead
        far = xs[NX - 1] + 2500.0
        prev = None
        for j in range(NY):
            nv = bm.verts.new((far, ys[j], Hm[NX - 1][j] + 18.0 * (1.0 - abs(j - NY / 2.0) / (NY / 2.0))))
            if prev is not None:
                f = bm.faces.new([vert(NX - 1, j - 1), prev, nv, vert(NX - 1, j)])
                f.smooth = True
                for l, c in zip(f.loops, ((NX - 1, j - 1), None, None, (NX - 1, j))):
                    l[uvl].uv = U[c] if c else U[(NX - 1, j)]
            prev = nv
    me = bpy.data.meshes.new('TerrainCoarse')
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    ob = bpy.data.objects.new('TerrainCoarse', me)
    sc.collection.objects.link(ob)
    ob.parent = root
    print('TERRAIN coarse %.1fs' % (time.time() - t0))
    # ---- fine patch (1 m) around the corridor
    step = 3.0 if os.environ.get('CINE_FAST') else 1.0
    X = [px0] + [float(v) for v in range(int(math.ceil(px0)) + 1, int(math.floor(px1)), int(step))] + [px1]
    Y = [py0] + [float(v) for v in range(int(math.ceil(py0)) + 1, int(math.floor(py1)), int(step))] + [py1]
    nx, ny = len(X), len(Y)
    Z = [[patch_height(X[i], Y[j]) for j in range(ny)] for i in range(nx)]
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.verify()
    PV = {}
    PU = {}

    def pvert(i, j, z=None):
        k = (i, j) if z is None else (i, j, round(z, 3))
        if k not in PV:
            zz = Z[i][j] if z is None else z
            PV[k] = bm.verts.new((X[i], Y[j], zz))
        return PV[k]

    def pu(i, j):
        k = (i, j)
        if k not in PU:
            ia, ja = min(nx - 1, i + 1), min(ny - 1, j + 1)
            ib, jb = max(0, i - 1), max(0, j - 1)
            gx = (Z[ia][j] - Z[ib][j]) / max(1e-3, X[ia] - X[ib])
            gy = (Z[i][ja] - Z[i][jb]) / max(1e-3, Y[ja] - Y[jb])
            nz = 1.0 / math.sqrt(1 + gx * gx + gy * gy)
            PU[k] = snow_amount(X[i], Y[j], Z[i][j], nz)
        return PU[k]
    n_hole = 0
    for i in range(nx - 1):
        for j in range(ny - 1):
            cx, cy = 0.5 * (X[i] + X[i + 1]), 0.5 * (Y[j] + Y[j + 1])
            cs = ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))
            zz = [Z[a][b] for a, b in cs]
            near_portal = (PORT_X - 3.0) < cx < (PORT_X + 1.5) and abs(cy) < 5.7
            if near_portal and max(zz) - min(zz) > 2.5:
                # the carved cliff step lies inside the portal wall; build it as vertical strips so an arch-sized opening can be removed
                nstrip = int(math.ceil((max(zz) - min(zz)) / 0.5))
                hi = [c for c in cs if Z[c[0]][c[1]] > min(zz) + 1.0]
                lo = [c for c in cs if Z[c[0]][c[1]] <= min(zz) + 1.0]
                if len(hi) == 2 and len(lo) == 2:
                    hi.sort(key=lambda c: Y[c[1]])
                    lo.sort(key=lambda c: Y[c[1]])
                    for s in range(nstrip):
                        t0_, t1_ = s / nstrip, (s + 1) / nstrip
                        pts = []
                        for (ha, la) in ((hi[0], lo[0]), (hi[1], lo[1])):
                            for tt in (t0_, t1_):
                                pts.append(Vector((X[ha[0]] + (X[la[0]] - X[ha[0]]) * tt, Y[ha[1]], Z[ha[0]][ha[1]] + (Z[la[0]][la[1]] - Z[ha[0]][ha[1]]) * tt)))
                        zc = sum(p.z for p in pts) / 4.0
                        if abs(cy) < 4.6 and zc < 7.0:
                            n_hole += 1
                            continue
                        v = [bm.verts.new(pts[0]), bm.verts.new(pts[2]), bm.verts.new(pts[3]), bm.verts.new(pts[1])]
                        try:
                            f = bm.faces.new(v)
                        except ValueError:
                            continue
                        f.smooth = False
                        uu = pu(hi[0][0], hi[0][1])
                        for l in f.loops:
                            l[uvl].uv = uu
                    continue
            f = bm.faces.new([pvert(*c) for c in cs])
            f.smooth = True
            for l, c in zip(f.loops, cs):
                l[uvl].uv = pu(*c)
    me = bpy.data.meshes.new('TerrainPatch')
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    ob = bpy.data.objects.new('TerrainPatch', me)
    sc.collection.objects.link(ob)
    ob.parent = root
    print('TERRAIN patch %dx%d  portal-hole strips %d  total %.1fs' % (nx, ny, n_hole, time.time() - t0))


# ======================================================================================= structures (FBX from the game)
def import_meshes(path, scale):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=path, axis_forward='-Y', axis_up='Z')
    out = []
    for o in [o for o in bpy.data.objects if o not in before]:
        if o.type == 'MESH':
            o.data.transform(Matrix.Scale(scale, 4))
            out.append(o.data)
        bpy.data.objects.remove(o)
    return out


def base_name(n):
    return re.sub(r'\.\d+$', '', n)


def build_structures(sc, root):
    st = masonry_material('M_Viaduct', 0.62, 0.30, snow=1.0, soot=0.55)
    pt = masonry_material('M_Portal', 0.50, 0.26, snow=1.0, soot=0.7, tint=0.9)
    tn = masonry_material('M_TunnelLining', 0.36, 0.17, snow=0.0, soot=0.9, depth_soot=True, tint=0.8)
    rail = weathered('M_Rail', (0.07, 0.065, 0.065), 0.9, 0.5, rust=0.8, soot=0.6, edge=(0.7, 0.7, 0.72), edge_amt=0.7, snow=0.9, bump=0.4)
    slp = wood_material()
    bal = ballast_material()
    maps = {'M_Env_Stone': st, 'M_Env_Stone.001': pt, 'M_Env_UV': tn, 'M_Env_Rail': rail, 'M_Env_Sleeper': slp, 'M_Env_Ballast': bal}
    for fname, label in (('Env_Viaduct_Stone_V3', 'Viaduct'), ('Env_Track_V3', 'Track'), ('Env_Tunnel_Bore', 'Bore'), ('Env_Tunnel_Portal', 'Portal')):
        for me in import_meshes(os.path.join(ENVD, fname + '.fbx'), 0.01):
            for i, m in enumerate(me.materials):
                if m is not None and m.name in maps:
                    me.materials[i] = maps[m.name]
                elif m is not None:
                    print('STRUCT unmapped material', fname, m.name)
            if label == 'Bore':
                # the bore mesh has x-facing end caps (one across the mouth); UE culls them as back faces but Cycles shows them and plugs the arch
                _bm = bmesh.new()
                _bm.from_mesh(me)
                bmesh.ops.delete(_bm, geom=[f for f in _bm.faces if abs(f.normal.x) > 0.8], context='FACES')
                _bm.to_mesh(me)
                _bm.free()
            for p in me.polygons:
                p.use_smooth = (label == 'Track')
            ob = bpy.data.objects.new(label, me)
            sc.collection.objects.link(ob)
            ob.parent = root


# ======================================================================================= train
def make_loco_materials():
    M = {}
    M['M_Loco_Paint'] = weathered('L_Paint', (0.16, 0.045, 0.05), 0.0, 0.42, rust=0.10, soot=0.8, edge=(0.22, 0.09, 0.09), edge_amt=0.5, snow=0.7, bump=0.15)
    if os.environ.get('CINE_POLISH', '1') != '0':
        M['M_Loco_Paint'] = railcar_paint()
    M['M_Loco_Black'] = weathered('L_Iron', (0.04, 0.04, 0.043), 0.55, 0.55, rust=0.75, soot=0.9, edge=(0.42, 0.42, 0.44), edge_amt=0.9, snow=0.55, scale=1.3, bump=0.5)
    M['M_Loco_Steel'] = weathered('L_Steel', (0.46, 0.47, 0.5), 1.0, 0.34, rust=0.35, soot=0.7, edge=(0.8, 0.8, 0.82), edge_amt=0.9, snow=0.0, bump=0.3)
    M['M_Loco_Tyre'] = weathered('L_Tyre', (0.34, 0.35, 0.38), 1.0, 0.30, rust=0.25, soot=0.8, edge=(0.85, 0.85, 0.88), edge_amt=1.0, snow=0.0, bump=0.25)
    M['M_Loco_Brass'] = weathered('L_Brass', (0.55, 0.36, 0.12), 1.0, 0.35, rust=0.0, soot=0.5, edge=(0.8, 0.6, 0.25), edge_amt=0.8, bump=0.2)
    M['M_Loco_Copper'] = weathered('L_Copper', (0.6, 0.28, 0.16), 1.0, 0.28, rust=0.0, soot=0.5, edge=(0.85, 0.5, 0.35), edge_amt=0.7, bump=0.2)
    M['M_Loco_Cream'] = weathered('L_Cream', (0.42, 0.34, 0.2), 0.0, 0.55, rust=0.0, soot=0.5, edge=(0.5, 0.42, 0.28), edge_amt=0.4, bump=0.15)
    M['M_Loco_Coal'] = weathered('L_Coal', (0.012, 0.012, 0.013), 0.0, 0.7, rust=0.0, soot=0.3, edge=(0.06, 0.06, 0.065), edge_amt=0.6, snow=0.5, bump=1.0)
    M['M_Loco_Rubber'] = weathered('L_Rubber', (0.015, 0.015, 0.016), 0.0, 0.7, rust=0.0, soot=0.3, edge=(0.04, 0.04, 0.045), edge_amt=0.3, bump=0.3)
    M['M_Loco_Glass'] = weathered('L_Glass', (0.12, 0.17, 0.2), 0.0, 0.08, rust=0.0, soot=0.2, edge=(0.2, 0.25, 0.3), edge_amt=0.2, bump=0.05)
    M['M_Loco_Fire'] = LG['bl_mat']('M_Loco_Fire')
    M['M_Loco_Wood'] = weathered('L_Wood', (0.14, 0.07, 0.035), 0.0, 0.6, rust=0.0, soot=0.5, edge=(0.2, 0.12, 0.07), edge_amt=0.4, bump=0.5)
    M['M_Wheel'] = M['M_Loco_Black']
    M['metal_plate_02'] = M['M_Loco_Black']
    M['M_Brass'] = M['M_Loco_Brass']
    return M


def window_glow_material(strength=7.0, seed=0.0, name='L_WindowGlow'):
    """Warm lit windows: emission varies window to window (hash of floor(x/pitch), offset by a
    per-carriage seed) with dark curtain/mullion bars."""
    m, nt = new_mat(name)
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    em = nt.nodes.new('ShaderNodeEmission')
    nt.links.new(em.outputs[0], out.inputs[0])
    tc = nt.nodes.new('ShaderNodeTexCoord')
    ox, oy, oz = sep(nt, tc.outputs['Object'])
    cell = mth(nt, 'FLOOR', mth(nt, 'MULTIPLY', ox, 0.9))
    cell = mth(nt, 'ADD', cell, seed)
    wn = nt.nodes.new('ShaderNodeTexWhiteNoise')
    wn.noise_dimensions = '1D'
    nt.links.new(cell, wn.inputs['W'])
    rnd = wn.outputs['Value']
    warm = mixc(nt, rnd, (1.0, 0.48, 0.16, 1), (1.0, 0.66, 0.30, 1))
    nt.links.new(warm, em.inputs['Color'])
    bars = mth(nt, 'ABSOLUTE', mth(nt, 'SINE', mth(nt, 'MULTIPLY', ox, 5.5)))
    bars = sstep(nt, bars, 0.04, 0.25)
    nt.links.new(mth(nt, 'MULTIPLY', mth(nt, 'MULTIPLY', mixf(nt, rnd, 0.55, 1.25), bars), strength), em.inputs['Strength'])
    return m


def build_train(sc, M, reg):
    train = bpy.data.objects.new('TrainRoot', None)
    sc.collection.objects.link(train)
    reg['train'] = train
    glom = {}

    def glow_for(path):
        # per-carriage variation: hash-offset the window noise and vary the strength so each
        # car's lit windows read as its own, not just window-to-window within one car
        if path not in glom:
            p = path.rsplit('/', 1)[-1]
            hs = sum(ord(c) * (i + 7) for i, c in enumerate(p))
            wf = window_glow_material if os.environ.get('CINE_POLISH', '1') == '0' else window_glow_v2
            glom[path] = wf(strength=6.0 + hs % 5, seed=float(hs % 97),
                            name='L_WindowGlow_%s' % p)
        return glom[path]
    cache = {}

    def proto(path, scale, kind):
        if path not in cache:
            ms = import_meshes(path, scale)
            me = ms[0]
            for i, mt in enumerate(me.materials):
                if mt is None:
                    continue
                b = base_name(mt.name)
                if kind == 'van' and b == 'M_Loco_Glass':
                    me.materials[i] = glow_for(path)
                else:
                    me.materials[i] = M.get(b, M['M_Loco_Black'])
            for p in me.polygons:
                p.use_smooth = True
            cache[path] = me
        return cache[path]

    def put(me, x_cm, z_cm, name):
        ob = bpy.data.objects.new(name, me)
        sc.collection.objects.link(ob)
        ob.parent = train
        ob.location = (x_cm / 100.0, 0.0, z_cm / 100.0)
        return ob
    van = lambda n: proto(os.path.join(LOCOD, n + '.fbx'), 0.01, 'van')
    UF = proto(os.path.join(KITD, 'SM_Car_Underframe.fbx'), 1.0, 'kit')
    BG = proto(os.path.join(KITD, 'SM_Car_Bogie.fbx'), 1.0, 'kit')
    put(van('SM_Van_dining_V1'), -1100, 0, 'Car7_Dining')
    put(UF, -1100, 0, 'Car7_Under')
    put(BG, -740, 0, 'Car7_BogieA')
    put(BG, 640, 0, 'Car7_BogieB')
    cars = [(1134, 'sleeper', 6), (3368, 'armoury', 5), (5602, 'staff', 4), (7832, 'strong', 3), (10058, 'mail', 2), (12284, 'baggage', 1)]
    for x0, nm, k in cars:
        put(van('SM_Van_%s_V2' % nm), x0, 0, 'Car%d_%s' % (k, nm))
        put(UF, x0, 0, 'Car%d_Under' % k)
        put(BG, x0 + 360, 0, 'Car%d_BogieA' % k)
        put(BG, x0 + 1740, 0, 'Car%d_BogieB' % k)
    gw = proto(os.path.join(LOCOD, 'SM_Coupling_Gangway.fbx'), 0.01, 'van')
    gwe = proto(os.path.join(LOCOD, 'SM_Coupling_GangwayEngine.fbx'), 0.01, 'van')
    hs = proto(os.path.join(LOCOD, 'SM_Coupling_Hoses.fbx'), 0.01, 'van')
    sw = proto(os.path.join(LOCOD, 'SM_Coupling_Screw.fbx'), 0.01, 'van')
    for k, x in enumerate((1067, 3301, 5535, 7769, 9995, 12221)):
        put(gw, x, -108, 'Cpl%d_G' % k)
        put(hs, x, -108, 'Cpl%d_H' % k)
        put(sw, x, -108, 'Cpl%d_S' % k)
    put(gwe, 14412, -108, 'Cpl6_G')
    put(hs, 14447, -108, 'Cpl6_H')
    put(sw, 14447, -108, 'Cpl6_S')
    # ---- locomotive + tender from the generator (assembly frame -> world: x = 145.10, z = -1.08)
    asm = bpy.data.objects.new('LocoAsm', None)
    sc.collection.objects.link(asm)
    asm.parent = train
    asm.location = (145.10, 0.0, -1.08)
    PARTS, PLACE, mesh_for = LG['PARTS'], LG['PLACE'], LG['mesh_for']
    reg.update({'wheels': [], 'bogie': [], 'tender': [], 'xh': [], 'mr': [], 'cr0': [], 'cr1': []})
    for (name, pos, roty, tag) in PLACE:
        if name not in PARTS:
            continue
        me = mesh_for(PARTS[name])
        for i, mn in enumerate(PARTS[name].mats):
            me.materials[i] = M.get(mn, me.materials[i])
        ob = bpy.data.objects.new(name + tag, me)
        sc.collection.objects.link(ob)
        ob.parent = asm
        ob.location = pos
        ob.rotation_euler = (0, math.radians(roty), 0)
        if name.startswith('Loco_Drive_Wheelset'):
            reg['wheels'].append(ob)
        elif name == 'Loco_Bogie_Wheelset':
            reg['bogie'].append(ob)
        elif name == 'Tender_Wheelset':
            reg['tender'].append(ob)
        elif tag in reg:
            reg[tag].append(ob)
    # tail lamps on the dining car (rear of the train) and headlamps on the loco
    for sy in (-1.15, 1.15):
        lamp = bpy.data.objects.new('TailLamp', bpy.data.meshes.new('TailLampM'))
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=8, radius=0.12)
        bm.to_mesh(lamp.data)
        bm.free()
        mm, nt = new_mat('L_TailLamp')
        o_ = nt.nodes.new('ShaderNodeOutputMaterial')
        e_ = nt.nodes.new('ShaderNodeEmission')
        e_.inputs['Color'].default_value = (1.0, 0.04, 0.02, 1)
        e_.inputs['Strength'].default_value = 40.0
        nt.links.new(e_.outputs[0], o_.inputs[0])
        lamp.data.materials.append(mm)
        sc.collection.objects.link(lamp)
        lamp.parent = train
        lamp.location = (-11.75, sy, 1.0)
    hl_mat, nt = new_mat('L_HeadLamp')
    o_ = nt.nodes.new('ShaderNodeOutputMaterial')
    e_ = nt.nodes.new('ShaderNodeEmission')
    e_.inputs['Color'].default_value = (1.0, 0.85, 0.6, 1)
    e_.inputs['Strength'].default_value = 30.0
    nt.links.new(e_.outputs[0], o_.inputs[0])
    reg['headlights'] = []
    lamp = bpy.data.objects.new('HeadLamp', bpy.data.meshes.new('HeadLampM'))
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=14, v_segments=10, radius=0.22)
    bm.to_mesh(lamp.data)
    bm.free()
    lamp.data.materials.append(hl_mat)
    sc.collection.objects.link(lamp)
    lamp.parent = asm
    lamp.location = (18.62, 0.0, 3.05)
    sp = bpy.data.lights.new('HeadSpot', 'SPOT')
    sp.energy = 90000.0
    sp.spot_size = math.radians(24)
    sp.spot_blend = 0.6
    sp.color = (1.0, 0.86, 0.62)
    sp.shadow_soft_size = 0.2
    so = bpy.data.objects.new('HeadSpot', sp)
    sc.collection.objects.link(so)
    so.parent = asm
    so.location = (18.7, 0.0, 3.0)
    so.rotation_euler = (0.0, math.radians(90.0 + 4.0), 0.0)      # spot axis (-Z) -> +X (slightly down)
    reg['asm'] = asm
    return train


def apply_train(reg, t):
    off = train_off(t)
    reg['train'].location = (off, 0.0, 0.0)
    d = off - train_off(13.0)
    RD, RB, RT = LG['RD'], LG['RB'], LG['RT']
    XD, CRANK, RODM, RODL = LG['XD'], LG['CRANK'], LG['RODM'], LG['RODL']
    Y_MAIN, Y_COUP = LG['Y_MAIN'], LG['Y_COUP']
    phi = d / RD
    for ob in reg['wheels']:
        ob.rotation_euler = (0, phi, 0)
    for ob in reg['bogie']:
        ob.rotation_euler = (0, d / RB, 0)
    for ob in reg['tender']:
        ob.rotation_euler = (0, d / RT, 0)
    for k, s in enumerate((1, -1)):
        ph = (0.0 if s > 0 else math.pi / 2) - phi
        px, pz = XD[1] + CRANK * math.cos(ph), RD + CRANK * math.sin(ph)
        th = math.asin((RD - pz) / RODM)
        ex_ = px + RODM * math.cos(th)
        reg['xh'][k].location = (ex_, s * Y_MAIN, RD)
        reg['mr'][k].location = (px, s * Y_MAIN, pz)
        reg['mr'][k].rotation_euler = (0, -math.atan2(RD - pz, ex_ - px), 0)
        for a_ in (0, 1):
            axr = XD[2 - a_]
            reg['cr%d' % a_][k].location = (axr + CRANK * math.cos(ph), s * Y_COUP, RD + CRANK * math.sin(ph))


# ======================================================================================= vegetation
def build_vegetation(sc, root, focus):
    if os.environ.get('CINE_NOVEG'):
        return
    t0 = time.time()
    rnd = random.Random(11)
    sm, fbm = E['smooth'], E['fbm']
    # --- materials & template collections
    needle = needle_material()
    bark0, bark1, bark2 = bark_material('M_BarkSpruce', 0), bark_material('M_BarkPine', 1), bark_material('M_BarkBirch', 2)
    rockm = rock_material()
    mats_spruce, mats_pine, mats_birch = [bark0, needle], [bark1, needle], [bark2, needle]
    T = {}
    for lod in (0, 1, 2):
        T[('spruce', lod)] = make_collection('TPL_spruce%d' % lod, [conifer(100 + v, 17 + 1.7 * v, 0.17 * (17 + 1.7 * v), 0.30, lod, lean=rnd.uniform(-.06, .06)) for v in range(6)], mats_spruce)
        T[('fir', lod)] = make_collection('TPL_fir%d' % lod, [conifer(200 + v, 12 + 1.6 * v, 0.27 * (12 + 1.6 * v), 0.46, lod, lean=rnd.uniform(-.05, .05), dense=1.15) for v in range(5)], mats_spruce)
        T[('pine', lod)] = make_collection('TPL_pine%d' % lod, [pine(300 + v, 15 + 1.8 * v, lod) for v in range(4)], mats_pine)
        T[('birch', lod)] = make_collection('TPL_birch%d' % lod, [birch(400 + v, 9 + 1.2 * v, lod) for v in range(4)], mats_birch)
        T[('snag', lod)] = make_collection('TPL_snag%d' % lod, [snag(500 + v, 9 + 1.5 * v, lod) for v in range(3)], [bark0, needle])
        T[('shrub', lod)] = make_collection('TPL_shrub%d' % lod, [shrub(600 + v, 1.1 + 0.2 * v, lod) for v in range(4)], [bark0, needle])
        T[('rock', lod)] = make_collection('TPL_rock%d' % lod, [rock(700 + v, 1.0, 0.55 + 0.1 * (v % 4), lod) for v in range(8)], [rockm])
    NT = {k: len(v.objects) for k, v in T.items()}
    print('VEG templates %.1fs' % (time.time() - t0))
    # --- placement
    buckets = {}

    def add(kind, lod, x, y, z, s, yaw):
        b = buckets.setdefault((kind, lod), ([], [], [], []))
        b[0].append((x, y, z))
        b[1].append(rnd.randrange(NT[(kind, lod)]))
        b[2].append(s)
        b[3].append(yaw)

    def near(x, y):
        return min(math.hypot(x - f[0], y - f[1]) for f in focus)

    def lod_for(d):
        return 0 if d < 95 else (1 if d < 380 else 2)
    ext = float(os.environ.get('CINE_EXT', 1100))
    ncand = 0
    lat = 3.4
    nplaced = 0
    ix = -ext
    while ix < ext:
        print('VEG col %.0f cand %d placed %d %.1fs' % (ix, ncand, nplaced, time.time() - t0)) if int(ix) % 100 < lat else None
        iy = -ext
        while iy < ext:
            x = ix + rnd.uniform(0, lat)
            y = iy + rnd.uniform(0, lat)
            iy += lat
            ncand += 1
            d = near(x, y)
            sp = 3.4 if d < 95 else (4.4 if d < 380 else (6.5 if d < 700 else 11.0))
            if rnd.random() > (lat / sp) ** 2:
                continue
            if abs(y) < 9.5 and -185 < x < 450:
                continue
            if abs(y) < 22 and -215 < x < -135:
                continue
            pslope = -230 < x < -110 and 12 < y < 70     # +y hillside at the portal mouth: top-right of shot A's frame
            if d < 60:
                h = ground_z(x, y)
                nz = slope_nz(x, y)
            else:
                mh = E['mesh_h']
                h = mh(x, y)
                s_ = 4.0
                gx = (mh(x + s_, y) - mh(x - s_, y)) / (2 * s_)
                gy = (mh(x, y + s_) - mh(x, y - s_)) / (2 * s_)
                nz = 1.0 / math.sqrt(1.0 + gx * gx + gy * gy)
            if nz < 0.60:
                # steep: boulders and snags only
                if rnd.random() < 0.018 and nz > 0.35 and not pslope:
                    add('rock', lod_for(d), x, y, h - 0.25, rnd.lognormvariate(0.9, 0.5), rnd.uniform(0, 6.28))
                continue
            dens = E['forest_density'](x, y, h)
            if rnd.random() < 0.05 * (1 - dens) * (1.2 - nz) and not pslope:
                add('rock', lod_for(d), x, y, h - 0.25, rnd.lognormvariate(0.5, 0.55), rnd.uniform(0, 6.28))
                continue
            if rnd.random() > dens + 0.03:
                if rnd.random() < 0.10 * (0.4 + abs(y) / 60.0 if abs(y) < 60 else 1):
                    add('shrub', lod_for(d), x, y, h - 0.1, rnd.uniform(0.8, 1.7), rnd.uniform(0, 6.28))
                continue
            elev = sm(330, 470, h)
            size = (1.0 - 0.45 * elev) * (0.80 + 0.45 * rnd.random()) * (1.0 + 0.25 * sm(-20, 30, -h) * 0.0)
            r1 = rnd.random()
            edge = 1.0 - sm(0.60, 0.78, nz)
            birch_n = fbm(x, y, 0.012, 33.0, 3)
            if nz < 0.74 and r1 < 0.28:
                kind = 'pine'
            elif r1 < 0.012 + 0.03 * edge:
                kind = 'fir' if pslope else 'snag'        # no dark snags on the portal slope (top-right of A)
            elif birch_n > 0.22 and h < 90 and r1 < 0.65:
                kind = 'birch'
            elif r1 < 0.34:
                kind = 'fir'
            else:
                kind = 'spruce'
            if d > 380:
                size *= 1.25
            add(kind, lod_for(d), x, y, h - 0.35 * size, size, rnd.uniform(0, 6.28))
            nplaced += 1
        ix += lat
    print('VEG placed %d trees  (%.1fs)' % (nplaced, time.time() - t0))
    for (kind, lod), (pts, picks, scl, yaws) in buckets.items():
        ob = make_instancer(sc, 'INST_%s%d' % (kind, lod), T[(kind, lod)], pts, picks, scl, yaws)
        if ob is not None:
            ob.parent = root
    print('VEG instancers %.1fs  %s' % (time.time() - t0, {k: len(v[0]) for k, v in buckets.items()}))


# ======================================================================================= sky, lights, camera, render
MOON_DIR = Vector((0.30, 0.82, 0.48)).normalized()


def build_world(sc):
    w = bpy.data.worlds.new('NightW')
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    for nd in list(nt.nodes):
        nt.nodes.remove(nd)
    out = nt.nodes.new('ShaderNodeOutputWorld')
    bg = nt.nodes.new('ShaderNodeBackground')
    tc = nt.nodes.new('ShaderNodeTexCoord')
    d = tc.outputs['Object']
    dx, dy, dz = sep(nt, d)
    vd = nt.nodes.new('ShaderNodeVectorMath')
    vd.operation = 'DOT_PRODUCT'
    nt.links.new(d, vd.inputs[0])
    vd.inputs[1].default_value = tuple(MOON_DIR)
    ang = vd.outputs['Value']
    halo = mth(nt, 'POWER', sstep(nt, ang, 0.80, 1.0), 2.2)
    disc = sstep(nt, ang, 0.999935, 0.999975)
    # sky gradient (horizon slightly lighter and colder)
    gz = mth(nt, 'MULTIPLY_ADD', dz, 0.5, c=0.5)
    sky = mixc(nt, sstep(nt, gz, 0.46, 0.80), (0.020, 0.032, 0.055, 1), (0.004, 0.008, 0.020, 1))
    # clouds: domain-warped noise, lit near the moon
    warp = noise3(nt, scaled_vec(nt, d, 1.6, 1.6, 3.0), 1.4, 3.0, 0.5)
    cl = noise3(nt, comb(nt, mth(nt, 'ADD', dx, warp), dy, mth(nt, 'MULTIPLY', dz, 2.2)), 2.3, 6.0, 0.62, 0.3)
    cmask = sstep(nt, cl, 0.42, 0.66)
    cmask = mth(nt, 'MULTIPLY', cmask, sstep(nt, dz, 0.0, 0.25))
    cl_col = mixc(nt, mth(nt, 'MULTIPLY', halo, 1.0, clamp=True), (0.012, 0.016, 0.030, 1), (0.55, 0.60, 0.72, 1))
    col = mixc(nt, cmask, sky, cl_col)
    # moon disc + glow
    col = mixc(nt, mth(nt, 'MULTIPLY', halo, 0.10, clamp=True), col, (0.30, 0.38, 0.55, 1))
    col = mixc(nt, mth(nt, 'MULTIPLY', disc, mixf(nt, cmask, 1.0, 0.25), clamp=True), col, (0.85, 0.90, 1.0, 1))
    # lighting sky != camera sky: the camera sees the dark sky + moon; everything else is lit by a cool ambient dome
    lp = nt.nodes.new('ShaderNodeLightPath')
    k = float(os.environ.get('CINE_AMB', '1.0'))
    amb = mixc(nt, sstep(nt, gz, 0.35, 0.95), (0.11 * k, 0.125 * k, 0.155 * k, 1), (0.055 * k, 0.065 * k, 0.09 * k, 1))
    col = mixc(nt, lp.outputs['Is Camera Ray'], amb, col)
    nt.links.new(col, bg.inputs['Color'])
    bg.inputs['Strength'].default_value = 1.0
    nt.links.new(bg.outputs[0], out.inputs[0])
    # low valley fog: world volume, density falls with height and breaks up with noise (layers like the reference)
    fd = float(os.environ.get('CINE_WFOG', '0.0'))
    if fd > 0:
        vs = nt.nodes.new('ShaderNodeVolumeScatter')
        vs.inputs['Anisotropy'].default_value = 0.35
        vs.inputs['Color'].default_value = (0.55, 0.60, 0.72, 1)
        wp = tc.outputs['Object']
        _, _, wz = sep(nt, wp)
        hgt = mth(nt, 'SUBTRACT', 1.0, sstep(nt, wz, -20.0, 75.0))
        dens = mth(nt, 'MULTIPLY', hgt, fd)
        nt.links.new(dens, vs.inputs['Density'])
        nt.links.new(vs.outputs[0], out.inputs['Volume'])


def build_fog_cards(sc):
    """Layered valley fog: a few huge horizontal planes below the deck with a noise-broken, soft-edged alpha. Cheap in Cycles (no volume)."""
    n = int(os.environ.get('CINE_FOGCARDS', '5'))
    if n <= 0:
        return
    dens = float(os.environ.get('CINE_FOGD', '1.0'))
    for k, z in enumerate((-14.0, 8.0, 28.0, -46.0, -30.0)[:n]):
        m, nt = new_mat('FogCard%d' % k)
        out = nt.nodes.new('ShaderNodeOutputMaterial')
        em = nt.nodes.new('ShaderNodeEmission')
        em.inputs['Color'].default_value = (0.150, 0.160, 0.185, 1)
        em.inputs['Strength'].default_value = 1.0
        tr = nt.nodes.new('ShaderNodeBsdfTransparent')
        tc = nt.nodes.new('ShaderNodeTexCoord')
        ox, oy, oz = sep(nt, tc.outputs['Object'])
        vec = comb(nt, mth(nt, 'ADD', ox, 137.0 * k), mth(nt, 'ADD', oy, 53.0 * k), 0.0)
        big = noise3(nt, vec, 0.0042, 5.0, 0.55, 0.35)
        fine = noise3(nt, vec, 0.014, 4.0, 0.5)
        f = mth(nt, 'ADD', mth(nt, 'MULTIPLY', big, 0.75), mth(nt, 'MULTIPLY', fine, 0.25))
        a = sstep(nt, f, 0.40, 0.66)
        rad = mth(nt, 'POWER', mth(nt, 'DIVIDE', mth(nt, 'SQRT', mth(nt, 'ADD', mth(nt, 'MULTIPLY', ox, ox), mth(nt, 'MULTIPLY', oy, oy))), 900.0), 2.0)
        edge = mth(nt, 'SUBTRACT', 1.0, sstep(nt, rad, 0.35, 1.0))
        al = mth(nt, 'MULTIPLY', mth(nt, 'MULTIPLY', a, edge), dens * (1.0 - 0.18 * (k % 3)), clamp=True)
        if os.environ.get('CINE_POLISH', '1') != '0':
            # a horizontal plane seen near edge-on stretches its noise into hard horizontal bands: fade it out at grazing angles
            lw = nt.nodes.new('ShaderNodeLayerWeight')
            lw.inputs['Blend'].default_value = 0.5
            graz = sstep(nt, lw.outputs['Facing'], 0.72, 0.95)
            al = mth(nt, 'MULTIPLY', al, mth(nt, 'SUBTRACT', 1.0, graz), clamp=True)
        mx = nt.nodes.new('ShaderNodeMixShader')
        nt.links.new(al, mx.inputs[0])
        nt.links.new(tr.outputs[0], mx.inputs[1])
        nt.links.new(em.outputs[0], mx.inputs[2])
        nt.links.new(mx.outputs[0], out.inputs[0])
        me = bpy.data.meshes.new('FogCardM%d' % k)
        me.from_pydata([(-900, -900, 0), (900, -900, 0), (900, 900, 0), (-900, 900, 0)], [], [(0, 1, 2, 3)])
        me.materials.append(m)
        ob = bpy.data.objects.new('FogCard%d' % k, me)
        ob.location = (0.0, 0.0, z)
        ob.visible_shadow = False
        sc.collection.objects.link(ob)


def build_ranges(sc):
    """Layered distant mountain ranges (Blender-only backdrop): three curtain meshes at 1.9 / 3.0 / 4.4 km with sharp, differently shaped crests;
    each is blended toward a haze colour (more with distance) so they separate like atmospheric perspective."""
    if os.environ.get('CINE_RANGES', '1') == '0':
        return
    layers = [  # distance, base crest, crest amplitude, haze, seed, haze colour (nearer = darker, farther = paler: atmospheric perspective)
        (1900.0, 300.0, 340.0, 0.80, 3.1, (0.092, 0.102, 0.128, 1)),
        (3000.0, 380.0, 430.0, 0.88, 7.7, (0.092, 0.102, 0.128, 1)),
        (4400.0, 520.0, 540.0, 0.94, 12.3, (0.092, 0.102, 0.128, 1)),
    ]
    if os.environ.get('CINE_POLISH', '1') != '0':
        layers = [
            (1900.0, 230.0, 250.0, 0.78, 3.1, (0.026, 0.032, 0.046, 1)),
            (3000.0, 270.0, 300.0, 0.86, 7.7, (0.034, 0.041, 0.058, 1)),
            (4400.0, 330.0, 360.0, 0.92, 12.3, (0.046, 0.053, 0.072, 1)),
        ]
    for li, (D, base, amp, hz, seed, hcol) in enumerate(layers):
        m = terrain_material('M_Range%d' % li)
        nt = m.node_tree
        bs = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
        out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
        for _bn in [n for n in nt.nodes if n.type == 'BUMP']:
            _bn.inputs['Strength'].default_value = 0.0
        em = nt.nodes.new('ShaderNodeEmission')
        em.inputs['Color'].default_value = hcol
        em.inputs['Strength'].default_value = 1.0
        # snow caps: the range mesh carries height fraction in UV.x; a noise-broken light band on the tops
        uv2 = nt.nodes.new('ShaderNodeUVMap')
        u2, _, _ = sep(nt, uv2.outputs['UV'])
        capn = noise3(nt, nt.nodes.new('ShaderNodeNewGeometry').outputs['Position'], 0.35, 5.0, 0.6)
        cape = mth(nt, 'ADD', u2, mth(nt, 'MULTIPLY', mth(nt, 'SUBTRACT', capn, 0.5), 0.45))
        _pc = os.environ.get('CINE_POLISH', '1') != '0'
        capmix = mixc(nt, sstep(nt, cape, (0.64 if _pc else 0.52) + 0.05 * li, (0.90 if _pc else 0.72) + 0.05 * li), bs.outputs[0], (0.20, 0.23, 0.30, 1) if _pc else (0.30, 0.34, 0.40, 1))
        mx = nt.nodes.new('ShaderNodeMixShader')
        mx.inputs[0].default_value = hz
        nt.links.new(capmix, mx.inputs[1])
        nt.links.new(em.outputs[0], mx.inputs[2])
        nt.links.new(mx.outputs[0], out.inputs[0])
        if _pc:
            # pure emission (the key and fill suns were lighting these far curtains and washing them pale), dark haze body + soft pale snow band
            capm = sstep(nt, cape, 0.62 + 0.05 * li, 0.92 + 0.05 * li)
            nt.links.new(mixc(nt, capm, hcol, (0.085 + 0.01 * li, 0.098 + 0.01 * li, 0.135 + 0.01 * li, 1)), em.inputs['Color'])
            nt.links.new(em.outputs[0], out.inputs[0])
        a0, a1 = (-80.0 if os.environ.get('CINE_POLISH', '1') != '0' else 70.0), 215.0     # +x valley axis (shot B's far end) needs a backdrop too
        N, M = int(900 * (a1 - a0) / 145.0), 24
        Lf, Lb = 0.20 * D, 0.28 * D
        bm = bmesh.new()
        uvl = bm.loops.layers.uv.verify()
        grid = []
        base0 = base
        for i in range(N):
            a = a0 + (a1 - a0) * i / (N - 1)
            # domain warp: each peak's angle is bent by low-frequency noise -> irregular crests, no repeating rhythm
            aw = a + 14.0 * noise.noise(Vector((a * 0.008, seed, 4.2))) + 5.0 * noise.noise(Vector((a * 0.05, seed * 1.7, 8.8)))
            n1 = noise.noise(Vector((aw * 0.045 + seed, seed * 2.3, 0.0)))
            pk = max(0.0, 1.0 - abs(n1) * 1.6) ** (1.25 if os.environ.get('CINE_POLISH', '1') != '0' else 1.9)
            slow = noise.noise(Vector((a * 0.02, seed * 0.61, 5.5)))     # slow undulation of the whole crest
            if os.environ.get('CINE_POLISH', '1') != '0':
                base = base0 * (1.0 + 0.55 * slow)       # was cumulative (base *= ...): crest heights compounded to absurd values on the far range
            else:
                base = base * (1.0 + 0.55 * slow)
            n2 = noise.noise(Vector((aw * 0.16 + seed * 3.0, 4.1, 1.7)))
            pk2 = max(0.0, 1.0 - abs(n2) * 1.7) ** (1.1 if os.environ.get('CINE_POLISH', '1') != '0' else 1.6)
            n3 = noise.noise(Vector((aw * 0.30 + seed * 5.0, 9.3, 2.9)))
            pk3 = max(0.0, 1.0 - abs(n3) * 1.5) ** 1.4
            crest = base + amp * (0.52 * pk + 0.27 * pk2 + 0.05 * pk3 + 0.16 * (0.5 + 0.5 * n1)) * (1.0 + 0.25 * slow)
            ar = math.radians(a)
            ca, sa = math.cos(ar), math.sin(ar)
            row = []
            for j in range(M):
                v = -Lf + (Lf + Lb) * j / (M - 1)
                t = 1.0 - (abs(v) / (Lf if v < 0 else Lb))
                bump = max(0.0, t) ** 1.25
                x = (D + v) * ca
                y = (D + v) * sa
                cr = crest * bump * (0.10 * noise.noise(Vector((x * 0.012, y * 0.012, seed))) + 0.07 * noise.noise(Vector((x * 0.03, y * 0.03, seed + 3.0))) + 0.04 * noise.noise(Vector((x * 0.08, y * 0.08, seed + 7.0))))
                z = -60.0 + (crest + 60.0) * bump + cr
                hf = max(0.0, min(1.0, (z + 60.0) / (crest + 60.0)))
                row.append((bm.verts.new((x, y, z)), (min(1.0, 0.22 + 0.85 * hf), max(0.0, 0.9 - 1.9 * hf))))
            grid.append(row)
        for i in range(N - 1):
            for j in range(M - 1):
                cs = (grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1])
                try:
                    f = bm.faces.new([c[0] for c in cs])
                except ValueError:
                    continue
                f.smooth = True
                for l, c in zip(f.loops, cs):
                    l[uvl].uv = c[1]
        me = bpy.data.meshes.new('RangeM%d' % li)
        bm.to_mesh(me)
        bm.free()
        me.materials.append(m)
        ob = bpy.data.objects.new('Range%d' % li, me)
        ob.visible_shadow = False
        sc.collection.objects.link(ob)


def _radial_noise_alpha(nt, seed, rscale=1.0, nsc=2.2, nsc2=5.2):
    tc = nt.nodes.new('ShaderNodeTexCoord')
    gx, gy, gz = sep(nt, tc.outputs['Generated'])
    dx = mth(nt, 'MULTIPLY', mth(nt, 'SUBTRACT', gx, 0.5), 2.0)
    dy = mth(nt, 'MULTIPLY', mth(nt, 'SUBTRACT', gy, 0.5), 2.0)
    r = mth(nt, 'SQRT', mth(nt, 'ADD', mth(nt, 'MULTIPLY', dx, dx), mth(nt, 'MULTIPLY', dy, dy)))
    fall = mth(nt, 'SUBTRACT', 1.0, sstep(nt, mth(nt, 'MULTIPLY', r, rscale), 0.15, 1.0))
    vec = comb(nt, mth(nt, 'ADD', dx, seed), mth(nt, 'ADD', dy, seed * 0.7), seed * 0.3)
    n1 = noise3(nt, vec, nsc, 6.0, 0.62, 0.5)
    vec2 = comb(nt, mth(nt, 'ADD', dx, seed * 1.31 + 2.2), mth(nt, 'ADD', dy, seed * 0.97 + 5.1), seed * 0.57)
    n2 = noise3(nt, vec2, nsc2, 5.0, 0.58, 0.4)
    return fall, n1, n2


def _quad(name, mat):
    me = bpy.data.meshes.new(name + 'M')
    me.from_pydata([(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [], [(0, 1, 2, 3)])
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    ob.visible_shadow = False
    return ob


def build_fx(sc, reg):
    """Arrival effects: smoke burst out of the portal (billboard cards), headlamp flare, falling snow (GN points, wind driven)."""
    reg['fx'] = {'puffs': [], 'flare': None}
    if os.environ.get('CINE_FX', '1') == '0':
        return
    npf = int(os.environ.get('CINE_SMOKE', '16'))
    for i in range(npf):
        m, nt = new_mat('SmokePuff%d' % i)
        out = nt.nodes.new('ShaderNodeOutputMaterial')
        em = nt.nodes.new('ShaderNodeEmission')
        tr = nt.nodes.new('ShaderNodeBsdfTransparent')
        fall, n1, n2 = _radial_noise_alpha(nt, 3.7 * i + 1.3)
        oi = nt.nodes.new('ShaderNodeObjectInfo')
        sc_ = nt.nodes.new('ShaderNodeSeparateColor')
        nt.links.new(oi.outputs['Color'], sc_.inputs[0])
        a = mth(nt, 'MULTIPLY', mth(nt, 'MULTIPLY', fall, mth(nt, 'ADD', sstep(nt, n1, 0.28, 0.60), mth(nt, 'MULTIPLY', sstep(nt, n2, 0.45, 0.75), 0.55))), sc_.outputs[0], clamp=True)
        em.inputs['Color'].default_value = (0.235, 0.22, 0.21, 1)
        em.inputs['Strength'].default_value = 1.0
        mx = nt.nodes.new('ShaderNodeMixShader')
        nt.links.new(a, mx.inputs[0])
        nt.links.new(tr.outputs[0], mx.inputs[1])
        nt.links.new(em.outputs[0], mx.inputs[2])
        nt.links.new(mx.outputs[0], out.inputs[0])
        ob = _quad('SmokePuff%d' % i, m)
        sc.collection.objects.link(ob)
        reg['fx']['puffs'].append(ob)
    m, nt = new_mat('HeadFlare')
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    em = nt.nodes.new('ShaderNodeEmission')
    tr = nt.nodes.new('ShaderNodeBsdfTransparent')
    tc = nt.nodes.new('ShaderNodeTexCoord')
    gx, gy, gz = sep(nt, tc.outputs['Generated'])
    dx = mth(nt, 'MULTIPLY', mth(nt, 'SUBTRACT', gx, 0.5), 2.0)
    dy = mth(nt, 'MULTIPLY', mth(nt, 'SUBTRACT', gy, 0.5), 2.0)
    r = mth(nt, 'SQRT', mth(nt, 'ADD', mth(nt, 'MULTIPLY', dx, dx), mth(nt, 'MULTIPLY', dy, dy)))
    core = mth(nt, 'POWER', mth(nt, 'SUBTRACT', 1.0, sstep(nt, r, 0.0, 1.0)), 3.0)
    streak = mth(nt, 'MULTIPLY', mth(nt, 'POWER', mth(nt, 'SUBTRACT', 1.0, sstep(nt, mth(nt, 'ABSOLUTE', dy), 0.0, 0.18)), 2.0), mth(nt, 'SUBTRACT', 1.0, sstep(nt, mth(nt, 'ABSOLUTE', dx), 0.0, 1.0)))
    f = mth(nt, 'ADD', core, mth(nt, 'MULTIPLY', streak, 0.35), clamp=True)
    nt.links.new(mth(nt, 'MULTIPLY', f, float(os.environ.get('CINE_FLS', '14.0'))), em.inputs['Strength'])
    em.inputs['Color'].default_value = (1.0, 0.82, 0.55, 1)
    mx = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(f, mx.inputs[0])
    nt.links.new(tr.outputs[0], mx.inputs[1])
    nt.links.new(em.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs[0])
    fo = _quad('HeadFlare', m)
    sc.collection.objects.link(fo)
    reg['fx']['flare'] = fo
    nfl = int(os.environ.get('CINE_FLAKES', '26000'))
    if nfl > 0:
        rr = random.Random(5)
        BX = (-300.0, 120.0, -170.0, 60.0, -10.0, 75.0)
        me = bpy.data.meshes.new('FlakePts')
        me.vertices.add(nfl)
        co_ = []
        for _ in range(nfl):
            co_ += [rr.uniform(BX[0], BX[1]), rr.uniform(BX[2], BX[3]), rr.uniform(BX[4], BX[5])]
        me.vertices.foreach_set('co', co_)
        a_ = me.attributes.new('scl', 'FLOAT', 'POINT')
        a_.data.foreach_set('value', [(0.45 + 1.0 * rr.random() ** 2.2) if os.environ.get('CINE_POLISH', '1') != '0' else rr.uniform(0.6, 1.5) for _ in range(nfl)])
        me.update()
        ob = bpy.data.objects.new('Flakes', me)
        sc.collection.objects.link(ob)
        ng = bpy.data.node_groups.new('FlakesGN', 'GeometryNodeTree')
        ng.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
        ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
        N, L = ng.nodes, ng.links
        gi, go = N.new('NodeGroupInput'), N.new('NodeGroupOutput')
        tm, pos = N.new('GeometryNodeInputSceneTime'), N.new('GeometryNodeInputPosition')
        sp = N.new('ShaderNodeSeparateXYZ')
        L.new(pos.outputs['Position'], sp.inputs[0])

        def M_(op, a=None, b=None, c=None):
            n = N.new('ShaderNodeMath')
            n.operation = op
            for i_, v in enumerate((a, b, c)):
                if v is not None and not hasattr(v, 'node'):
                    n.inputs[i_].default_value = v
            return n
        fz = M_('MULTIPLY', None, 1.25); L.new(tm.outputs['Seconds'], fz.inputs[0])
        nz = M_('SUBTRACT'); L.new(sp.outputs['Z'], nz.inputs[0]); L.new(fz.outputs[0], nz.inputs[1])
        wz = M_('WRAP', None, BX[5], BX[4]); L.new(nz.outputs[0], wz.inputs[0])
        fx_ = M_('MULTIPLY', None, 1.8); L.new(tm.outputs['Seconds'], fx_.inputs[0])
        nx = M_('ADD'); L.new(sp.outputs['X'], nx.inputs[0]); L.new(fx_.outputs[0], nx.inputs[1])
        wx = M_('WRAP', None, BX[1], BX[0]); L.new(nx.outputs[0], wx.inputs[0])
        fl1 = M_('MULTIPLY', None, 2.1); L.new(tm.outputs['Seconds'], fl1.inputs[0])
        fl2 = M_('ADD'); L.new(fl1.outputs[0], fl2.inputs[0]); L.new(sp.outputs['Z'], fl2.inputs[1])
        fl3 = M_('SINE'); L.new(fl2.outputs[0], fl3.inputs[0])
        fl4 = M_('MULTIPLY', None, 0.35); L.new(fl3.outputs[0], fl4.inputs[0])
        ny = M_('ADD'); L.new(sp.outputs['Y'], ny.inputs[0]); L.new(fl4.outputs[0], ny.inputs[1])
        cp = N.new('ShaderNodeCombineXYZ')
        L.new(wx.outputs[0], cp.inputs['X']); L.new(ny.outputs[0], cp.inputs['Y']); L.new(wz.outputs[0], cp.inputs['Z'])
        stp = N.new('GeometryNodeSetPosition')
        L.new(gi.outputs[0], stp.inputs['Geometry']); L.new(cp.outputs[0], stp.inputs['Position'])
        ico = N.new('GeometryNodeMeshIcoSphere')
        ico.inputs['Radius'].default_value = 0.035
        ico.inputs['Subdivisions'].default_value = 1
        iop = N.new('GeometryNodeInstanceOnPoints')
        na = N.new('GeometryNodeInputNamedAttribute'); na.data_type = 'FLOAT'; na.inputs['Name'].default_value = 'scl'
        vs = N.new('ShaderNodeCombineXYZ')
        # flakes within a few metres of the camera shrink away (they read as huge out-of-focus blobs and fight the shot)
        oi_ = N.new('GeometryNodeObjectInfo')
        reg['fx']['flake_oi'] = oi_                      # camera assigned in build_all once it exists
        dist_ = N.new('ShaderNodeVectorMath'); dist_.operation = 'DISTANCE'
        L.new(pos.outputs['Position'], dist_.inputs[0]); L.new(oi_.outputs['Location'], dist_.inputs[1])
        fade_ = N.new('ShaderNodeMapRange'); fade_.clamp = True
        fade_.inputs['From Min'].default_value = 1.5; fade_.inputs['From Max'].default_value = 7.0
        fade_.inputs['To Min'].default_value = 0.0; fade_.inputs['To Max'].default_value = 1.0
        L.new(dist_.outputs['Value'], fade_.inputs['Value'])
        sm_ = M_('MULTIPLY')
        L.new(na.outputs['Attribute'], sm_.inputs[0]); L.new(fade_.outputs['Result'], sm_.inputs[1])
        L.new(sm_.outputs[0], vs.inputs['X']); L.new(sm_.outputs[0], vs.inputs['Y']); L.new(sm_.outputs[0], vs.inputs['Z'])
        L.new(stp.outputs['Geometry'], iop.inputs['Points'])
        L.new(ico.outputs['Mesh'], iop.inputs['Instance'])
        L.new(vs.outputs[0], iop.inputs['Scale'])
        L.new(iop.outputs['Instances'], go.inputs[0])
        md = ob.modifiers.new('Flakes', 'NODES')
        md.node_group = ng
        fm, fnt = new_mat('SnowFlake')
        fout = fnt.nodes.new('ShaderNodeOutputMaterial')
        fem = fnt.nodes.new('ShaderNodeEmission')
        fem.inputs['Color'].default_value = (0.75, 0.80, 0.90, 1)
        fem.inputs['Strength'].default_value = 1.4
        fnt.links.new(fem.outputs[0], fout.inputs[0])
        ob.data.materials.append(fm)
        ob.visible_shadow = False
    # ---- chimney embers: stateless (position = f(spawn time, age)), so frames render independently and resumable
    reg['fx']['embers'] = []
    ne = int(os.environ.get('CINE_EMBERS', '110'))
    if ne > 0 and os.environ.get('CINE_POLISH', '1') != '0':
        lb = next(o for o in bpy.data.objects if o.name == 'Loco_Body')
        mb = lb.matrix_basis                      # parent-relative = loco-assembly frame (matrix_world is not evaluated yet at build time)
        tp = max((mb @ v.co for v in lb.data.vertices if (mb @ v.co).x > 12.0), key=lambda p: p.z)
        reg['stack'] = (tp.x, tp.y, tp.z)
        em_m, ent = new_mat('EmberMat')
        eo, ee = ent.nodes.new('ShaderNodeOutputMaterial'), ent.nodes.new('ShaderNodeEmission')
        ee.inputs['Color'].default_value = (1.0, 0.30, 0.05, 1)
        eoi = ent.nodes.new('ShaderNodeObjectInfo')
        ent.links.new(eoi.outputs['Color'], ee.inputs['Color'])            # per-ember colour: white-hot orange when young, dull red as it dies
        ee.inputs['Strength'].default_value = 8.0
        ent.links.new(ee.outputs[0], eo.inputs[0])
        bme = bmesh.new()
        bmesh.ops.create_icosphere(bme, subdivisions=1, radius=0.016)
        eme = bpy.data.meshes.new('EmberM')
        bme.to_mesh(eme)
        bme.free()
        eme.materials.append(em_m)
        for i in range(ne):
            eo_ = bpy.data.objects.new('Ember%d' % i, eme)
            eo_.visible_shadow = False
            sc.collection.objects.link(eo_)
            reg['fx']['embers'].append(eo_)
    # ---- snow thrown up by the wheels and the train's wake (soft, lit, pale-blue powder; stateless like the embers)
    reg['fx']['kick'] = []
    nk = int(os.environ.get('CINE_KICK', '90'))
    if nk > 0 and os.environ.get('CINE_POLISH', '1') != '0':
        km, knt = new_mat('KickSnow')
        ko, kb = knt.nodes.new('ShaderNodeOutputMaterial'), knt.nodes.new('ShaderNodeBsdfPrincipled')
        kb.inputs['Base Color'].default_value = (0.36, 0.41, 0.52, 1)
        kb.inputs['Roughness'].default_value = 1.0
        knt.links.new(kb.outputs[0], ko.inputs[0])
        bmk = bmesh.new()
        bmesh.ops.create_icosphere(bmk, subdivisions=2, radius=0.07)
        kme = bpy.data.meshes.new('KickM')
        bmk.to_mesh(kme)
        bmk.free()
        kme.materials.append(km)
        for p_ in kme.polygons:
            p_.use_smooth = True
        for i in range(nk):
            ko_ = bpy.data.objects.new('Kick%d' % i, kme)
            ko_.visible_shadow = False
            sc.collection.objects.link(ko_)
            reg['fx']['kick'].append(ko_)


def update_fx(reg, t):
    fxd = reg.get('fx')
    if not fxd:
        return
    cam = bpy.context.scene.camera.location
    off = train_off(t)
    for i, ob in enumerate(fxd['puffs']):
        t0 = 14.05 + 0.10 * i
        age = t - t0
        if age < 0.0 or age > 3.2:
            ob.hide_render = True
            continue
        ob.hide_render = False
        r_ = random.Random(40 + i)
        ox, oy, oz = r_.uniform(-0.8, 0.8), r_.uniform(-1.6, 1.6), r_.uniform(-0.3, 0.9)
        x = -161.0 + 12.0 * age - 1.9 * age * age + ox
        pos = Vector((x, oy + 0.9 * age * r_.uniform(-1, 1), 2.6 + 1.1 * age + oz))
        ob.location = pos
        sz = 3.0 + 4.2 * age
        ob.scale = (sz * 1.5, sz, sz * 0.95)   # stretched along the blast: flow, not a round cloud
        eul = (cam - pos).to_track_quat('Z', 'Y').to_euler()
        eul.rotate_axis('Z', r_.uniform(0, 6.28))
        ob.rotation_euler = eul
        a = min(1.0, age / 0.35) * max(0.0, 1.0 - age / 3.2)
        ob.color = (0.85 * a, 0.0, 0.0, 1.0)
    for i, ob in enumerate(fxd.get('kick', ())):
        r_ = random.Random(1700 + i)
        life, ph = r_.uniform(0.7, 1.4), r_.uniform(0.0, 4.0)
        age = (t + ph) % life
        ts = t - age
        if ts < 13.2 or train_speed(ts) < 3.0:
            ob.hide_render = True
            continue
        side = r_.choice((-1.0, 1.0))
        px = train_off(ts) + 145.10 + r_.uniform(-8.0, 18.0) - r_.uniform(0.0, 1.0) * age * train_speed(ts) * 0.25
        py = side * (0.8 + r_.uniform(0.0, 0.5)) + side * r_.uniform(0.4, 1.8) * age
        pz = 0.12 + r_.uniform(0.5, 1.7) * age - 0.9 * age * age
        u_ = age / life
        s_ = (0.5 + 2.6 * u_) * (1.0 - u_) ** 0.8 * r_.uniform(0.6, 1.2)
        ob.hide_render = s_ < 0.05 or pz < 0.0
        ob.location = (px, py, max(pz, 0.0))
        ob.scale = (s_ * 1.3, s_, s_ * 0.8)
    fo = fxd['flare']
    sx_, sy_, sz_ = reg.get('stack', (16.0, 0.0, 4.0))
    for i, ob in enumerate(fxd.get('embers', ())):
        r_ = random.Random(900 + i)
        life, ph = r_.uniform(0.9, 1.9), r_.uniform(0.0, 4.0)
        age = (t + ph) % life
        ts = t - age
        if ts < 13.2 or train_speed(ts) < 3.0:
            ob.hide_render = True
            continue
        k = 1.5
        drag = (1.0 - math.exp(-k * age)) / k
        v0 = train_speed(ts) * r_.uniform(0.55, 0.95)
        px = train_off(ts) + 145.10 + sx_ + v0 * drag - r_.uniform(0.5, 2.0) * age
        py = sy_ + r_.uniform(-0.7, 0.7) * age + r_.uniform(-0.2, 0.2)
        pz = -1.08 + sz_ + r_.uniform(1.3, 3.0) * age - 1.4 * age * age + r_.uniform(0.0, 0.3)
        sc_ = max(0.0, 1.0 - age / life) ** 0.7 * r_.uniform(0.5, 1.3)
        ob.color = (1.0, 0.10 + 0.55 * sc_, 0.02 + 0.10 * sc_, 1.0)
        ob.hide_render = sc_ < 0.05
        ob.location = (px, py, pz)
        ob.scale = (sc_, sc_, sc_)
    if fo is not None:
        lx = off + 145.10 + 18.7
        if lx < -161.0 or lx > -40.0:
            fo.hide_render = True
        else:
            fo.hide_render = False
            lp = Vector((lx, 0.0, 1.95))
            fo.location = lp
            d = (cam - lp).length
            s_ = max(0.8, min(7.0, d * 0.032))
            fo.scale = (s_, s_, s_)
            fo.rotation_euler = (cam - lp).to_track_quat('Z', 'Y').to_euler()


def build_lights(sc, reg):
    sun = bpy.data.lights.new('MoonRim', 'SUN')            # the visible moon: backlight / rim
    sun.energy = float(os.environ.get('CINE_RIM', '2.4'))
    sun.color = (0.90, 0.93, 1.0)
    sun.angle = math.radians(1.0)
    mo = bpy.data.objects.new('MoonRim', sun)
    sc.collection.objects.link(mo)
    mo.rotation_euler = (-MOON_DIR).to_track_quat('-Z', 'Y').to_euler()
    key = bpy.data.lights.new('MoonKey', 'SUN')            # cinematic key from the camera side so the stone, arches and train read
    key.energy = float(os.environ.get('CINE_KEY', '4.5'))
    key.color = (0.90, 0.93, 1.0)
    key.angle = math.radians(2.5)
    ko = bpy.data.objects.new('MoonKey', key)
    sc.collection.objects.link(ko)
    KEY_DIR = Vector((-0.22, -0.62, 0.75)).normalized()
    ko.rotation_euler = (-KEY_DIR).to_track_quat('-Z', 'Y').to_euler()
    # warm glow deep in the tunnel (lights the bore walls and the first cars)
    pl = bpy.data.lights.new('TunnelGlow', 'POINT')
    pl.energy = 5000.0
    pl.color = (1.0, 0.55, 0.22)
    pl.shadow_soft_size = 1.5
    po = bpy.data.objects.new('TunnelGlow', pl)
    sc.collection.objects.link(po)
    po.location = (-166.0, 0.0, 3.0)
    # visible warm glow deep inside the bore (the lit tunnel interior seen through the arch) + a soft fill on the portal face and rails
    gm, gnt = new_mat('TunnelGlowPlane')
    gout = gnt.nodes.new('ShaderNodeOutputMaterial')
    gem = gnt.nodes.new('ShaderNodeEmission')
    gtc = gnt.nodes.new('ShaderNodeTexCoord')
    _, gy, gz = sep(gnt, gtc.outputs['Generated'])
    rr = mth(nt=gnt, op='SQRT', a=mth(gnt, 'ADD', mth(gnt, 'POWER', mth(gnt, 'MULTIPLY', mth(gnt, 'SUBTRACT', gy, 0.5), 2.0), 2.0), mth(gnt, 'POWER', mth(gnt, 'MULTIPLY', mth(gnt, 'SUBTRACT', gz, 0.38), 2.0), 2.0)))
    fc = mth(gnt, 'SUBTRACT', 1.0, sstep(gnt, rr, 0.0, 1.1))
    gnt.links.new(mixc(gnt, fc, (1.0, 0.22, 0.05, 1), (1.0, 0.60, 0.24, 1)), gem.inputs['Color'])
    gnt.links.new(mth(gnt, 'MULTIPLY', mth(gnt, 'ADD', 0.35, mth(gnt, 'MULTIPLY', fc, 0.65)), float(os.environ.get('CINE_TUNNELGLOW', '16.0'))), gem.inputs['Strength'])
    gnt.links.new(gem.outputs[0], gout.inputs[0])
    gme = bpy.data.meshes.new('TunnelGlowM')
    gme.from_pydata([(-165.5, -3.4, -0.5), (-165.5, 3.4, -0.5), (-165.5, 3.4, 5.3), (-165.5, -3.4, 5.3), (-165.6, -3.4, -0.5), (-165.6, 3.4, -0.5), (-165.6, 3.4, 5.3), (-165.6, -3.4, 5.3)], [], [(0, 1, 2, 3), (7, 6, 5, 4)])
    gme.materials.append(gm)
    gob = bpy.data.objects.new('TunnelGlowPlane', gme)
    gob.visible_shadow = False
    sc.collection.objects.link(gob)
    fill = bpy.data.lights.new('MoonFill', 'SUN')
    fill.energy = float(os.environ.get('CINE_FILL', '1.1'))
    fill.color = (0.80, 0.87, 1.0)
    fill.angle = math.radians(5.0)
    flo = bpy.data.objects.new('MoonFill', fill)
    sc.collection.objects.link(flo)
    fl_dir = Vector((-0.15, -0.55, 0.75)).normalized()
    flo.rotation_euler = (-fl_dir).to_track_quat('-Z', 'Y').to_euler()
    fl = bpy.data.lights.new('PortalFill', 'POINT')
    fl.energy = 2500.0
    fl.color = (1.0, 0.55, 0.25)
    fl.shadow_soft_size = 2.0
    fo = bpy.data.objects.new('PortalFill', fl)
    sc.collection.objects.link(fo)
    fo.location = (-152.0, -2.0, 4.5)
    # dedicated fill for shot B only: a low, soft, cool-neutral sun from behind the shot B camera
    # (the +x side of the portal) so the passing cars keep their detail; hidden in shots A and C
    # (toggled per-shot in set_time)
    fb = bpy.data.lights.new('ShotBFill', 'SUN')
    fb.energy = float(os.environ.get('CINE_BFILL', '0.8'))
    fb.color = (0.85, 0.90, 1.0)
    fb.angle = math.radians(8.0)
    fbo = bpy.data.objects.new('ShotBFill', fb)
    sc.collection.objects.link(fbo)
    fdir = Vector((0.97, -0.10, 0.15)).normalized()
    fbo.rotation_euler = (-fdir).to_track_quat('-Z', 'Y').to_euler()
    fbo.hide_render = fbo.hide_viewport = True
    reg['shotb_fill'] = fbo


def setup_render(sc, spp, w, h):
    sc.render.engine = 'CYCLES'
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.resolution_percentage = 100
    sc.render.fps = FPS
    cy = sc.cycles
    cy.samples = spp
    cy.use_adaptive_sampling = True
    cy.adaptive_threshold = 0.02 if os.environ.get('CINE_POLISH', '1') != '0' else 0.03
    cy.use_denoising = True
    try:
        cy.denoiser = 'OPTIX'
    except Exception:
        pass
    prefs = bpy.context.preferences.addons['cycles'].preferences
    try:
        prefs.compute_device_type = 'OPTIX'
        prefs.get_devices()
        for dv in prefs.devices:
            dv.use = (dv.type == 'OPTIX')
        cy.device = 'GPU'
    except Exception as e:
        print('GPU setup failed', e)
    cy.max_bounces = 6
    cy.diffuse_bounces = 2
    cy.glossy_bounces = 3
    cy.transmission_bounces = 2
    cy.volume_bounces = 0
    cy.sample_clamp_indirect = 6.0
    sc.render.use_persistent_data = True
    vl = sc.view_layers[0]
    vl.use_pass_z = True
    vl.use_pass_position = True
    sc.render.use_motion_blur = True
    sc.render.motion_blur_shutter = 0.5
    sc.view_settings.view_transform = 'AgX'
    try:
        sc.view_settings.look = 'AgX - Medium High Contrast'
    except Exception:
        pass
    sc.view_settings.exposure = float(os.environ.get('CINE_EXPO', '-0.35'))
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_depth = '8'


def setup_compositor(sc):
    g = bpy.data.node_groups.new('ShotComp', 'CompositorNodeTree')
    g.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
    N = g.nodes
    rl = N.new('CompositorNodeRLayers')
    gl = N.new('CompositorNodeGlare')
    for typ in ('Bloom', 'Fog Glow'):
        try:
            gl.inputs['Type'].default_value = typ
            break
        except Exception:
            pass
    gl.inputs['Threshold'].default_value = 1.0
    gl.inputs['Strength'].default_value = 0.40
    gl.inputs['Size'].default_value = 0.40
    gl.inputs['Smoothness'].default_value = 0.5
    cb = N.new('CompositorNodeColorBalance')
    try:
        cb.inputs['Type'].default_value = 'Lift/Gamma/Gain'
    except Exception:
        pass
    cb.inputs[4].default_value = (0.96, 0.985, 1.04, 1.0)
    cb.inputs[8].default_value = (1.06, 1.0, 0.95, 1.0)
    ld = N.new('CompositorNodeLensdist')
    ld.inputs['Dispersion'].default_value = 0.010
    go = N.new('NodeGroupOutput')
    # ---- cheap valley fog from Depth + Position passes (a world volume is far too slow): thick low, clear above ~75 m, never on the sky
    def MATH(op, a=None, b=None):
        n = N.new('ShaderNodeMath')
        n.operation = op
        for i, v in ((0, a), (1, b)):
            if v is not None and not isinstance(v, (bpy.types.NodeSocket,)):
                n.inputs[i].default_value = v
        return n

    def lnk(src, dst, i):
        g.links.new(src, dst.inputs[i])
    kfog = float(os.environ.get('CINE_FOGK', '0.0045'))
    d_neg = MATH('MULTIPLY', None, -kfog); lnk(rl.outputs['Depth'], d_neg, 0)
    ex = MATH('POWER', 2.71828, None); lnk(d_neg.outputs[0], ex, 1)
    fd_ = MATH('SUBTRACT', 1.0, None); lnk(ex.outputs[0], fd_, 1)
    sk = MATH('LESS_THAN', None, 5000.0); lnk(rl.outputs['Depth'], sk, 0)
    sxyz = N.new('ShaderNodeSeparateXYZ'); g.links.new(rl.outputs['Position'], sxyz.inputs[0])
    hm = N.new('ShaderNodeMapRange')
    hm.clamp = True
    g.links.new(sxyz.outputs['Z'], hm.inputs[0])
    hm.inputs[1].default_value = -20.0; hm.inputs[2].default_value = 80.0
    hm.inputs[3].default_value = 1.0; hm.inputs[4].default_value = 0.0
    f1 = MATH('MULTIPLY'); lnk(fd_.outputs[0], f1, 0); lnk(hm.outputs[0], f1, 1)
    f2 = MATH('MULTIPLY'); lnk(f1.outputs[0], f2, 0); lnk(sk.outputs[0], f2, 1)
    f3 = MATH('MULTIPLY', None, float(os.environ.get('CINE_FOGMAX', '0.85'))); lnk(f2.outputs[0], f3, 0)
    mx = N.new('ShaderNodeMix')
    mx.data_type = 'RGBA'
    g.links.new(f3.outputs[0], mx.inputs[0])
    g.links.new(rl.outputs['Image'], mx.inputs[6])
    mx.inputs[7].default_value = (0.040, 0.046, 0.062, 1.0)
    g.links.new(mx.outputs[2], gl.inputs['Image'])
    g.links.new(gl.outputs['Image'], cb.inputs['Image'])
    try:
        hs = N.new('CompositorNodeHueSat')
        hs.inputs['Saturation'].default_value = float(os.environ.get('CINE_SAT', '0.55'))
        g.links.new(cb.outputs['Image'], hs.inputs['Image'])
        g.links.new(hs.outputs['Image'], ld.inputs['Image'])
    except Exception as e:
        print('HUESAT FAILED', e)
        g.links.new(cb.outputs['Image'], ld.inputs['Image'])
    g.links.new(ld.outputs['Image'], go.inputs[0])
    if os.environ.get('CINE_POLISH', '1') != '0' and float(os.environ.get('CINE_CONTRAST', '0.14')) != 0.0:
        try:   # gentle S-curve: deeper blacks and cleaner highlights, less flat blue-grey
            bc = N.new('CompositorNodeBrightContrast')
            bc.inputs['Contrast'].default_value = float(os.environ.get('CINE_CONTRAST', '0.14'))
            g.links.new(ld.outputs['Image'], bc.inputs['Image'])
            g.links.new(bc.outputs['Image'], go.inputs[0])
        except Exception as e:
            print('CONTRAST FAILED', e)
    sc.compositing_node_group = g
    sc.render.use_compositing = True


# ---- shot rigs: (IntroT) -> (location, look-at, focal mm). Shake added on top.
def _lerp(a, b, u):
    return a + (b - a) * u


def _sm(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


DBG = {   # fixed inspection cameras (world metres): location, look-at, lens
    'D1': ((-10.0, -190.0, -22.0), (-10.0, 0.0, -30.0), 40.0),     # viaduct elevation
    'D2': ((-128.0, -16.0, 7.0), (-158.0, 0.0, 2.5), 32.0),        # portal close
    'D3': ((-45.0, -34.0, 4.0), (-45.0, 0.0, 1.5), 34.0),          # train side
    'D4': ((-100.0, -3.6, 1.6), (-160.0, 0.0, 2.0), 24.0),         # beside the track looking at the portal
}


def rig(shot, t):
    if shot in DBG:
        l, g, f = DBG[shot]
        return Vector(l), Vector(g), f
    if shot == 'A':      # AHEAD of the portal (+x of it), in front of the viaduct (-y), elevated, looking BACK at the tunnel mouth: tunnel upper-left, viaduct sweeping down to the right (matches the reference still + opening of the WhatsApp video)
        u = (t - 13.6) / 2.0  # u in [0,1] across 13.6..15.6
        cam_x = _lerp(-26.0, -10.0, _sm(u))
        cam_y = _lerp(-100.0, -91.0, _sm(u))
        cam_z = _lerp(34.0, 31.0, _sm(u))
        tgt_x = _lerp(-105.0, -90.0, _sm(u))
        tgt_z = _lerp(22.0, 22.0, _sm(u))
        loc = Vector((cam_x, cam_y, cam_z))
        tgt = Vector((tgt_x, 0.0, tgt_z))
        return loc, tgt, 24.0
    if shot == 'B':      # low beside the track, looking back at the portal as the loco bursts toward camera and passes
        u = (t - 15.6) / 3.0
        loc = Vector((-70.0, -4.4, 1.5))
        tgt = Vector((_lerp(-150.0, -40.0, _sm((u - 0.35) / 0.55)), _lerp(0.0, 2.0, _sm((u - 0.35) / 0.55)), _lerp(3.0, 2.0, u)))
        return loc, tgt, _lerp(20.0, 28.0, u)
    # C: high side tracking shot along the cars sliding out of the tunnel
    u = (t - 18.6) / 3.0
    loc = Vector((_lerp(-150.0, -105.0, u), -26.0, 15.0))
    tgt = Vector((_lerp(-158.0, -112.0, u), 0.0, 1.5))
    return loc, tgt, 28.0


def shake(t, amp, seed=1):
    r = random.Random(seed)
    ph = [r.uniform(0, 6.28) for _ in range(12)]
    def n(k, f):
        return math.sin(2 * math.pi * f * t + ph[k]) + 0.5 * math.sin(2 * math.pi * f * 2.3 * t + ph[(k + 1) % 12])
    return (amp * 0.020 * n(0, 7.0), amp * 0.020 * n(1, 6.1), amp * 0.030 * n(2, 8.3)), (amp * 0.0022 * n(3, 5.5), amp * 0.0022 * n(4, 6.6), amp * 0.0016 * n(5, 4.7))


def shake_amp(shot, t):
    if shot in DBG:
        return 0.0
    if shot == 'A':
        return 0.15 + 2.0 * math.exp(-((t - 14.5) / 0.32) ** 2)       # kick as the loco bursts out
    if shot == 'B':
        u = (t - 15.6) / 3.0
        return 0.5 + 2.2 * math.exp(-((u - 0.45) / 0.14) ** 2)      # rumble + the kick as the loco passes
    return 0.6


def setup_camera(sc):
    cd = bpy.data.cameras.new('ShotCam')
    cd.sensor_width = 36.0
    cd.clip_start = 0.1
    cd.clip_end = 6000.0
    cd.dof.use_dof = True
    cd.dof.aperture_fstop = 5.6
    co = bpy.data.objects.new('ShotCam', cd)
    sc.collection.objects.link(co)
    sc.camera = co
    return co


def apply_camera(co, shot, t):
    loc, tgt, lens = rig(shot, t)
    (dx, dy, dz), (rx, ry, rz) = shake(t, shake_amp(shot, t))
    loc = loc + Vector((dx, dy, dz))
    q = (tgt - loc).to_track_quat('-Z', 'Y')
    e = q.to_euler()
    e.x += rx
    e.y += ry
    e.z += rz
    co.location = loc
    co.rotation_euler = e
    co.data.lens = lens
    co.data.dof.focus_distance = max(5.0, (tgt - loc).length)


def focus_points():
    pts = []
    for shot, a, b in (('A', 13.6, 15.6), ('B', 15.6, 18.6), ('C', 18.6, 21.6)):
        for k in range(7):
            loc, tgt, _ = rig(shot, a + (b - a) * k / 6.0)
            pts.append((loc.x - ENV_SHIFT, loc.y))          # env frame for placement
            pts.append((tgt.x - ENV_SHIFT, tgt.y))
    pts.append((-150.0, 0.0))
    return pts


def build_all(sc):
    root = bpy.data.objects.new('EnvRoot', None)
    sc.collection.objects.link(root)
    root.location = (ENV_SHIFT, 0.0, 0.0)
    M = make_loco_materials()
    build_world(sc)
    reg = {}
    build_lights(sc, reg)
    build_fog_cards(sc)
    build_ranges(sc)
    tmat = terrain_material()
    if not os.environ.get('CINE_NOTERRAIN'):
        build_terrain(sc, root, tmat)
    build_structures(sc, root)
    if not os.environ.get('CINE_NOTRAIN'):
        build_train(sc, M, reg)
    build_vegetation(sc, root, focus_points())
    build_fx(sc, reg)
    co = setup_camera(sc)
    fmd = reg.get('fx', {}).get('flake_oi')
    if fmd is not None:
        fmd.inputs['Object'].default_value = co
    return reg, co


def set_time(reg, co, shot, t):
    if 'train' in reg:
        apply_train(reg, t)
    fb = reg.get('shotb_fill')
    if fb is not None:
        fb.hide_render = fb.hide_viewport = (shot != 'B')
    apply_camera(co, shot, t)
    update_fx(reg, t)


def moving_objects(reg, co):
    """Everything whose pose changes with time (train + its parts, camera, FX sprites): these get keyframes around each frame
    so Cycles can derive real motion blur (properties set directly from Python carry no velocity)."""
    obs = {co}
    def walk(o):
        obs.add(o)
        for c in o.children:
            walk(c)
    if 'train' in reg:
        walk(reg['train'])
    fx = reg.get('fx', {})
    for k in ('puffs', 'embers', 'kick'):
        obs.update(fx.get(k, ()))
    if fx.get('flare') is not None:
        obs.add(fx['flare'])
    return [o for o in obs if o is not None]


def set_time_mb(reg, co, shot, t, f, mov):
    """Pose at t-1/FPS, t, t+1/FPS keyed (linear) at frames f-1, f, f+1; the scene is then evaluated at frame f."""
    sc = bpy.context.scene
    for o in mov:
        o.animation_data_clear()
    cam_data = co.data
    cam_data.animation_data_clear()
    for g in (-1, 0, 1):
        set_time(reg, co, shot, t + g / float(FPS))
        for o in mov:
            o.keyframe_insert('location', frame=f + g)
            o.keyframe_insert('rotation_euler', frame=f + g)
            o.keyframe_insert('scale', frame=f + g)
            o.keyframe_insert('hide_render', frame=f + g)
        cam_data.keyframe_insert('lens', frame=f + g)
    for o in list(mov) + [cam_data]:
        ad = o.animation_data
        if ad and ad.action:
            for fc in ad.action.fcurves if hasattr(ad.action, 'fcurves') else []:
                for kp in fc.keyframe_points:
                    kp.interpolation = 'LINEAR'
    sc.frame_set(f)


def main():
    mode = MY[0]
    if mode == 'probe':
        for x in (-140.0, -100.0, -50.0, -10.0, 40.0, 100.0, 200.0, 300.0):
            print('PROBE x=%6.0f  ' % x + '  '.join('y%+4d:%6.1f' % (y, ground_z(x, float(y))) for y in (-250, -180, -120, -60, -20, 0, 20, 60, 120, 180)))
        return
    sc = bpy.context.scene
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    t0 = time.time()
    reg, co = build_all(sc)
    print('BUILD_SECONDS %.1f' % (time.time() - t0))
    if mode == 'still':
        shot, t, out = MY[1], float(MY[2]), MY[3]
        spp = int(MY[4]) if len(MY) > 4 else 32
        w = int(MY[5]) if len(MY) > 5 else 960
        h = int(MY[6]) if len(MY) > 6 else 540
        setup_render(sc, spp, w, h)
        setup_compositor(sc)
        sc.frame_set(int(os.environ.get('CINE_FRAME', '1')))
        set_time(reg, co, shot, t)
        sc.render.use_motion_blur = False
        sc.render.filepath = out
        t1 = time.time()
        bpy.ops.render.render(write_still=True)
        print('RENDER_SECONDS %.1f spp=%d res=%dx%d' % (time.time() - t1, spp, w, h))
        print('STILL_DONE', out)
    elif mode == 'anim':
        shot, f0, f1, outd = MY[1], int(MY[2]), int(MY[3]), MY[4]
        spp = int(MY[5]) if len(MY) > 5 else 32
        w = int(MY[6]) if len(MY) > 6 else 1920
        h = int(MY[7]) if len(MY) > 7 else 1080
        os.makedirs(outd, exist_ok=True)
        setup_render(sc, spp, w, h)
        setup_compositor(sc)
        a, b = {'A': (13.6, 15.6), 'B': (15.6, 18.6), 'C': (18.6, 21.6)}[shot]
        for f in range(f0, f1 + 1):
            path = os.path.join(outd, 'f%04d.png' % f)
            if os.path.exists(path):
                continue
            t = a + (f - 1) / float(FPS)
            sc.frame_set(f)
            set_time(reg, co, shot, t)
            sc.render.filepath = path
            t1 = time.time()
            bpy.ops.render.render(write_still=True)
            print('FRAME_DONE %d %.1fs' % (f, time.time() - t1))
    elif mode == 'final':
        # final <outdir> <spp> <w> <h> [shots]   one scene build, all shots, per-shot subfolders, real motion blur, resumable
        outd, spp, w, h = MY[1], int(MY[2]), int(MY[3]), int(MY[4])
        shots = MY[5] if len(MY) > 5 else 'ABC'
        setup_render(sc, spp, w, h)
        setup_compositor(sc)
        sc.render.use_motion_blur = os.environ.get('CINE_MB', '1') == '1'
        sc.render.motion_blur_shutter = 0.5
        mov = moving_objects(reg, co)
        for shot in shots:
            a, b = {'A': (13.6, 15.6), 'B': (15.6, 18.6), 'C': (18.6, 21.6)}[shot]
            n = int(round((b - a) * FPS))
            os.makedirs(os.path.join(outd, shot), exist_ok=True)
            for f in range(int(os.environ.get('CINE_F0', '1')), min(n, int(os.environ.get('CINE_F1', str(n)))) + 1):
                path = os.path.join(outd, shot, 'f%04d.png' % f)
                if os.path.exists(path):
                    continue
                set_time_mb(reg, co, shot, a + (f - 1) / float(FPS), f, mov)
                sc.render.filepath = path
                t1 = time.time()
                bpy.ops.render.render(write_still=True)
                print('FRAME_DONE %s %d %.1fs' % (shot, f, time.time() - t1))


main()
