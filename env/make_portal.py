"""Tunnel portal (stone arch face) for the west tunnel mouth. Headless Blender.

blender -b --factory-startup --python tools/env/make_portal.py -- Env_Tunnel_Portal

Coordinates = Blender metres, origin = car origin (UE actor at (-1100,0,0)); the bore mouth plane is x = PORT_X (UE -15980).
The wall faces +x (towards the viaduct). UV.x = snow amount (0 stone .. 1 snow), UV.y = 0.5; slot M_Env_Stone (world-aligned material).
"""
import bpy, bmesh, math, random, os, sys
from mathutils import Vector, geometry

NAME = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else 'Env_Tunnel_Portal'
OUT = r'D:\Unreal engine\Game\assets\models\env'
PORT_X = -148.8
XF = PORT_X + 0.40            # wall front face
TW = 2.6                      # wall thickness (runs back into the mountain)
ZF, ZR, ZC = -1.10, 3.70, 2.0 # floor of bore, arch radius, arch centre height
rnd = random.Random(5)

bm = bmesh.new()
uvl = bm.loops.layers.uv.verify()


def snow(n):
    if n.z > 0.6:
        return min(1.0, 0.88 + 0.1 * rnd.random())
    if n.z < -0.3:
        return 0.0
    return 0.03 + 0.07 * rnd.random()


def face(vs, flip=False):
    pts = [bm.verts.new(p) for p in (vs[::-1] if flip else vs)]
    try:
        f = bm.faces.new(pts)
    except ValueError:
        return None
    f.normal_update()
    u = snow(f.normal)
    for l in f.loops:
        l[uvl].uv = (u, 0.5)
    f.smooth = False
    return f


def box(x0, x1, y0, y1, z0, z1, snow_top=None):
    P = lambda x, y, z: Vector((x, y, z))
    c = [P(x0, y0, z0), P(x1, y0, z0), P(x1, y1, z0), P(x0, y1, z0), P(x0, y0, z1), P(x1, y0, z1), P(x1, y1, z1), P(x0, y1, z1)]
    for idx in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
        f = face([c[i] for i in idx])
        if f and snow_top is not None and f.normal.z > 0.6:
            for l in f.loops:
                l[uvl].uv = (snow_top, 0.5)


# ------------------------------------------------------------------ main wall with the arched opening (tessellated front/back + reveals)
Y0, Y1, Z0, Z1 = -12.0, 12.0, -4.0, 12.4
outer = [Vector((Y0, Z0, 0)), Vector((Y1, Z0, 0)), Vector((Y1, Z1, 0)), Vector((Y0, Z1, 0))]
N = 36
hole = [Vector((-ZR, ZF, 0)), Vector((-ZR, ZC, 0))]
for k in range(1, N):
    a = math.pi - math.pi * k / N
    hole.append(Vector((ZR * math.cos(a), ZC + ZR * math.sin(a), 0)))
hole += [Vector((ZR, ZC, 0)), Vector((ZR, ZF, 0))]
tris = geometry.tessellate_polygon([outer, hole])
allp = outer + hole
for t in tris:
    a, b, c = (allp[i] for i in t)
    face([Vector((XF, a.x, a.y)), Vector((XF, b.x, b.y)), Vector((XF, c.x, c.y))], flip=False)        # front (+x)
    face([Vector((XF - TW, a.x, a.y)), Vector((XF - TW, b.x, b.y)), Vector((XF - TW, c.x, c.y))], flip=True)
# fix winding of the front tris so the normal points +x
for f in list(bm.faces):
    f.normal_update()
    cx = sum(v.co.x for v in f.verts) / len(f.verts)
    if abs(cx - XF) < 1e-4 and f.normal.x < 0:
        f.normal_flip()
    if abs(cx - (XF - TW)) < 1e-4 and f.normal.x > 0:
        f.normal_flip()
# outer sides
for pa, pb in zip(outer, outer[1:] + outer[:1]):
    ya, za, yb, zb = pa.x, pa.y, pb.x, pb.y
    face([Vector((XF, ya, za)), Vector((XF - TW, ya, za)), Vector((XF - TW, yb, zb)), Vector((XF, yb, zb))])
# reveal (inside of the opening), facing the bore axis
pts = hole
for i in range(len(pts)):
    a, b = pts[i], pts[(i + 1) % len(pts)]
    if abs(a.y - ZF) < 1e-6 and abs(b.y - ZF) < 1e-6:
        continue
    face([Vector((XF, a.x, a.y)), Vector((XF - TW, a.x, a.y)), Vector((XF - TW, b.x, b.y)), Vector((XF, b.x, b.y))], flip=True)
# make every face consistent: outward normals
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

# ------------------------------------------------------------------ voussoir ring (raised stones round the arch) + keystone
NV = 19
for k in range(NV):
    a0 = math.pi - math.pi * k / NV
    a1 = math.pi - math.pi * (k + 1) / NV
    ro = 4.75 + 0.18 * (k % 2) + (0.55 if k == NV // 2 else 0.0)
    ri = ZR - 0.02
    g = 0.012
    q = []
    for (a, r) in ((a0 - g, ri), (a1 + g, ri), (a1 + g, ro), (a0 - g, ro)):
        q.append((r * math.cos(a), ZC + r * math.sin(a)))
    d = 0.48 + (0.12 if k == NV // 2 else 0.0)
    fr = [Vector((XF + d, y, z)) for (y, z) in q]
    bk = [Vector((XF, y, z)) for (y, z) in q]
    face(fr)
    for i in range(4):
        face([bk[i], bk[(i + 1) % 4], fr[(i + 1) % 4], fr[i]])
# jamb stones down both sides of the opening
for sy in (-1, 1):
    for j in range(6):
        z0 = ZF + j * 0.52
        w = 0.62 + 0.14 * (j % 2)
        ya, yb = (ZR, ZR + w) if sy > 0 else (-ZR - w, -ZR)
        box(XF, XF + 0.42, ya, yb, z0 + 0.02, z0 + 0.50)
# ------------------------------------------------------------------ cornice, coping, pilasters, string course
box(XF, XF + 0.75, Y0 - 0.3, Y1 + 0.3, 10.9, 11.6)                      # cornice
box(XF, XF + 0.35, Y0 - 0.5, Y1 + 0.5, 11.6, 12.4, snow_top=0.95)       # coping / parapet with snow cap
box(XF, XF + 0.55, Y0 - 0.3, Y1 + 0.3, 7.2, 7.5)                        # string course
for sy in (-1, 1):
    for yy in (sy * 11.0, sy * 7.9):
        box(XF, XF + 0.45, yy - 0.5, yy + 0.5, Z0, 10.9)                  # pilasters
# ------------------------------------------------------------------ ashlar joint relief (horizontal courses across the face)
z = -3.2
while z < 10.5:
    h = 0.55 + 0.1 * rnd.random()
    box(XF, XF + 0.06, Y0, -ZR - 0.7 if z < 5.0 else Y1, z, z + 0.05)
    box(XF, XF + 0.06, ZR + 0.7 if z < 5.0 else Y0, Y1, z, z + 0.05)
    z += h
# wing walls stepping out from the portal into the slope
for sy in (-1, 1):
    for k, (yw, hw_) in enumerate(((13.0, 9.0), (15.2, 6.4), (17.2, 4.0))):
        yc0, yc1 = (sy * (yw - 2.2) if sy > 0 else sy * yw), (sy * yw if sy > 0 else sy * (yw - 2.2))
        box(XF - 3.0 + 0.7 * k, XF + 0.2 - 0.25 * k, min(yc0, yc1), max(yc0, yc1), Z0, hw_, snow_top=0.93)

# ------------------------------------------------------------------ export (x100, UE axes)
bmesh.ops.scale(bm, vec=(100, 100, 100), verts=bm.verts)
me = bpy.data.meshes.new(NAME)
bm.to_mesh(me)
bm.free()
mat = bpy.data.materials.get('M_Env_Stone') or bpy.data.materials.new('M_Env_Stone')
me.materials.append(mat)
ob = bpy.data.objects.new(NAME, me)
bpy.context.scene.collection.objects.link(ob)
bpy.ops.object.select_all(action='DESELECT')
ob.select_set(True)
bpy.context.view_layer.objects.active = ob
path = os.path.join(OUT, NAME + '.fbx')
bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={'MESH'}, apply_unit_scale=True, apply_scale_options='FBX_SCALE_ALL',
                         axis_forward='-Y', axis_up='Z', mesh_smooth_type='OFF', path_mode='COPY', embed_textures=False, use_mesh_modifiers=True)
print('portal tris', len(me.polygons), path)
