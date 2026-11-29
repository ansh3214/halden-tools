"""Export SM_Car_InteriorDetails_V4.fbx from dining_car.blend (run headless, does NOT save the .blend).

blender -b --factory-startup --python tools/env/export_details_v4.py

Same merge rules as V3 (door leaves and carpet trims excluded) plus:
 - faces whose UV area is ~0 get their UVs re-projected on the two axes of their dominant normal
   (the brass inlay strips used one projection for every face -> zero-area UVs -> UE "degenerate tangent bases")
 - zero-area faces are removed
Mesh data is scaled x100 inside the mesh (UE units); axes -Y forward, Z up.
"""
import bpy, bmesh, os

BLEND = r'D:\Unreal engine\Game\assets\models\dining_car.blend'
OUT = r'D:\Unreal engine\Game\assets\models\kit\SM_Car_InteriorDetails_V4.fbx'
STAY = ('Casing', 'Cornice', 'Plinth', 'Threshold')

bpy.ops.wm.open_mainfile(filepath=BLEND)
dg = bpy.context.evaluated_depsgraph_get()
col = bpy.data.collections['DiningCar_Details']


def is_door(o):
    return o.name.startswith(('DoorFwd_', 'DoorRear_'))


def is_leaf(o):
    return is_door(o) and not any(k in o.name for k in STAY)


mats = []
bm = bmesh.new()
n_obj = 0
for o in col.objects:
    if o.type != 'MESH' or is_leaf(o):
        continue
    ms = list(o.data.materials)
    if ms and ms[0] and ms[0].name == 'M_CarpetGold':
        continue
    ev = o.evaluated_get(dg)
    me = ev.to_mesh()
    t = bmesh.new()
    t.from_mesh(me)
    ev.to_mesh_clear()
    t.transform(o.matrix_world)
    # one consistently named UV layer: copy the object's active UVs (many objects have none, or use other names)
    src_name = t.loops.layers.uv.active.name if t.loops.layers.uv.active is not None else None
    if src_name == 'UVMain':
        src_name = None   # cannot happen for source data; keep logic simple
    t.loops.layers.uv.new('UVMain')
    dst = t.loops.layers.uv.get('UVMain')
    src = t.loops.layers.uv.get(src_name) if src_name else None
    for f in t.faces:
        for l in f.loops:
            l[dst].uv = tuple(l[src].uv) if src is not None else (0.0, 0.0)
    for nm_ in [lay.name for lay in t.loops.layers.uv if lay.name != 'UVMain']:
        t.loops.layers.uv.remove(t.loops.layers.uv.get(nm_))
    for f in t.faces:
        m = ms[f.material_index] if f.material_index < len(ms) else None
        if m not in mats:
            mats.append(m)
        f.material_index = mats.index(m)
    nm = bpy.data.meshes.new('p')
    t.to_mesh(nm)
    bm.from_mesh(nm)
    bpy.data.meshes.remove(nm)
    t.free()
    n_obj += 1

# ---- clean up
zero = [f for f in bm.faces if f.calc_area() < 1e-9]
bmesh.ops.delete(bm, geom=zero, context='FACES')
uvl = bm.loops.layers.uv.get('UVMain')
assert uvl is not None and len(bm.loops.layers.uv) == 1, [l.name for l in bm.loops.layers.uv]
fixed = 0
for f in bm.faces:
    if len(f.loops) < 3:
        continue
    a, b, c = (f.loops[i][uvl].uv for i in range(3))
    uv_area = abs((b.x - a.x) * (c.y - a.y) - (c.x - a.x) * (b.y - a.y)) * 0.5
    if uv_area < 1e-9:
        n = f.normal
        ax = max(range(3), key=lambda i: abs(n[i]))
        i0, i1 = [i for i in range(3) if i != ax]
        for l in f.loops:
            l[uvl].uv = (l.vert.co[i0] * 0.5, l.vert.co[i1] * 0.5)
        fixed += 1
loose = [v for v in bm.verts if not v.link_faces]
bmesh.ops.delete(bm, geom=loose, context='VERTS')
print('objects', n_obj, 'faces', len(bm.faces), 'zero-area removed', len(zero), 'uv-degenerate fixed', fixed,
      'loose verts removed', len(loose))

bmesh.ops.scale(bm, vec=(100, 100, 100), verts=bm.verts)
me = bpy.data.meshes.new('TMP_V4')
bm.to_mesh(me)
bm.free()
for m in mats:
    me.materials.append(m)
ob = bpy.data.objects.new('TMP_V4', me)
bpy.context.scene.collection.objects.link(ob)
bpy.ops.object.select_all(action='DESELECT')
ob.select_set(True)
bpy.context.view_layer.objects.active = ob
bpy.ops.export_scene.fbx(filepath=OUT, use_selection=True, object_types={'MESH'}, apply_unit_scale=True,
                         apply_scale_options='FBX_SCALE_ALL', axis_forward='-Y', axis_up='Z',
                         mesh_smooth_type='FACE', path_mode='COPY', embed_textures=True, use_mesh_modifiers=True)
print('slots', [m.name if m else None for m in mats], 'KB', os.path.getsize(OUT) // 1024)
