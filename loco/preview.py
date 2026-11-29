"""Headless preview: python-free render of the current PARTS/PLACE with Cycles CPU.
usage (inside a build script, after building):  render_views([(name, cam_loc, look_at, lens)], out_dir)"""
import bpy, math, os
from mathutils import Vector


def build_scene(parts_to_show, scale=1.0, hide_names=()):
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    objs = []
    for (name, pos, roty, tag) in PLACE:
        if name not in PARTS or name in hide_names:
            continue
        if parts_to_show and name not in parts_to_show and tag not in parts_to_show:
            continue
        me = mesh_for(PARTS[name])
        ob = bpy.data.objects.new(name + tag, me)
        bpy.context.scene.collection.objects.link(ob)
        ob.rotation_euler = (0, math.radians(roty), 0)
        ob.location = pos
        for p in ob.data.polygons:
            p.use_smooth = p.use_smooth
        objs.append(ob)
    return objs


def setup_world():
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = 24
    sc.cycles.use_denoising = False
    w = bpy.data.worlds.new('W')
    sc.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes['Background']
    bg.inputs['Color'].default_value = (0.26, 0.27, 0.29, 1)
    bg.inputs['Strength'].default_value = 1.0
    sc.render.resolution_x = 1000
    sc.render.resolution_y = 560
    # ground
    bpy.ops.mesh.primitive_plane_add(size=200, location=(10, 0, -0.01))
    g = bpy.context.object
    gm = bpy.data.materials.new('G')
    gm.use_nodes = True
    gm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.18, 0.18, 0.19, 1)
    gm.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.9
    g.data.materials.append(gm)
    for loc, en in (((12, -9, 14), 3000), ((-6, 9, 9), 1200), ((22, 10, 7), 900)):
        bpy.ops.object.light_add(type='AREA', location=loc)
        L = bpy.context.object
        L.data.energy = en
        L.data.size = 6
        L.rotation_euler = (Vector((10, 0, 1)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()


def shot(path, cam, target, lens=50):
    sc = bpy.context.scene
    c = bpy.data.cameras.new('C')
    c.lens = lens
    c.clip_start = 0.05
    c.clip_end = 400
    co = bpy.data.objects.new('C', c)
    bpy.context.scene.collection.objects.link(co)
    co.location = cam
    co.rotation_euler = (Vector(target) - Vector(cam)).to_track_quat('-Z', 'Y').to_euler()
    sc.camera = co
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(co)
