"""Brake-steam smoke simulation (Mantaflow) for the wheel shot.  Train frame: air streams past the train at v(t) (wind field)."""
import bpy, math

STEAM_DIR = r'D:\Unreal engine\Tools\_cache\cinematic\steam_v9'
WIND_K = 0.0


def steam_material():
    m = bpy.data.materials.new('M_Steam')
    m.use_nodes = True
    nt = m.node_tree
    for nd in list(nt.nodes):
        nt.nodes.remove(nd)
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    pv = nt.nodes.new('ShaderNodeVolumePrincipled')
    pv.inputs['Color'].default_value = (0.82, 0.86, 0.95, 1)
    pv.inputs['Anisotropy'].default_value = 0.35
    pv.inputs['Density'].default_value = 6.0          # multiplies the fluid 'density' grid (read automatically)
    nt.links.new(pv.outputs[0], out.inputs['Volume'])
    return m


def setup_steam(sc, XD, Y_W, RD, env, v_train, res=192, frame_end=88, cache=STEAM_DIR, wind=True, keyed=True):
    # ---- domain -------------------------------------------------------------------------------------------------------
    dom = bpy.data.objects.new('SteamDomain', bpy.data.meshes.new('SteamDomainMesh'))
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bm.to_mesh(dom.data)
    bm.free()
    sc.collection.objects.link(dom)
    dom.location = (12.0, -0.3, 0.9)
    dom.scale = (9.0, 3.8, 2.4)
    md = dom.modifiers.new('Fluid', 'FLUID')
    md.fluid_type = 'DOMAIN'
    ds = md.domain_settings
    ds.domain_type = 'GAS'
    ds.resolution_max = res
    ds.use_noise = False      # (the separate noise bake rendered empty in 5.3; detail comes from base resolution)
    ds.cache_directory = cache
    ds.cache_frame_start = 1
    ds.cache_frame_end = frame_end
    ds.use_dissolve_smoke = True
    ds.dissolve_speed = 34
    ds.vorticity = 0.9
    ds.alpha = 0.35           # density buoyancy (negative = sinks); steam is hot -> rises
    ds.beta = 0.9             # heat buoyancy
    ds.use_adaptive_timesteps = True
    ds.cfl_condition = 4.0
    ds.cache_type = 'MODULAR'
    dom.data.materials.append(steam_material())
    # ---- flow sources (brake shoes + wheel contacts) -------------------------------------------------------------------
    srcs = []
    for ax in XD:
        for sg in (1, -1):
            for yy, w in ((-Y_W - 0.05, 1.0), (Y_W + 0.05, 0.7)):
                srcs.append(('shoe', (ax + sg * 0.76, yy, 0.40), 0.22 * w))
        srcs.append(('contact', (ax, -Y_W, 0.08), 0.24))
        srcs.append(('contact', (ax, Y_W, 0.08), 0.18))
    flows = []
    for i, (kind, loc, r) in enumerate(srcs):
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
        me = bpy.data.meshes.new('FlowMesh%d' % i)
        bm.to_mesh(me)
        bm.free()
        o = bpy.data.objects.new('SteamFlow%d' % i, me)
        sc.collection.objects.link(o)
        o.location = loc
        o.scale = (r, r, r)
        o.display_type = 'WIRE'
        o.hide_render = True
        fm = o.modifiers.new('Fluid', 'FLUID')
        fm.fluid_type = 'FLOW'
        fs = fm.flow_settings
        fs.flow_type = 'SMOKE'
        fs.flow_behavior = 'GEOMETRY'
        fs.flow_source = 'MESH'
        fs.surface_distance = 0.35
        fs.use_initial_velocity = True
        fs.velocity_normal = 1.4
        fs.velocity_random = 0.6
        fs.density = 1.0
        fs.temperature = 1.0
        fs.subframes = 2
        flows.append((o, r, kind))
    # emission envelope through the object scale (0 = off)
    for f in (range(1, frame_end + 1) if keyed else []):
        t = (f - 1) / 24.0
        e = env(t)
        for o, r, kind in flows:
            fs = o.modifiers['Fluid'].flow_settings
            fs.density = min(1.0, e * (1.3 if kind == 'shoe' else 1.5))
            fs.keyframe_insert('density', frame=f)
    # ---- wind: air streams backwards (-X) past the train at v(t) ----------------------------------------------------------
    if not wind:
        return dom, flows, None
    bpy.ops.object.effector_add(type='WIND', location=(16.0, -0.25, 1.0), rotation=(0.0, math.radians(-90.0), 0.0))
    wf = bpy.context.active_object
    wf.name = 'SteamWind'
    wf.field.type = 'WIND'
    wf.field.shape = 'PLANE'
    wf.field.flow = 0.0
    for f in range(1, frame_end + 1):
        t = (f - 1) / 24.0
        wf.field.strength = WIND_K * v_train(t) / 12.0
        wf.field.keyframe_insert('strength', frame=f)
    return dom, flows, wf


def bake_steam(dom):
    bpy.context.view_layer.objects.active = dom
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    dom.select_set(True)
    ds = dom.modifiers['Fluid'].domain_settings
    ds.cache_type = 'MODULAR'
    bpy.ops.fluid.bake_data()
    print('STEAM baked flag:', ds.has_cache_baked_data)
    if ds.use_noise:
        bpy.ops.fluid.bake_noise()


def debug_material(dom):
    """Bright magenta emission volume driven by the fluid density grid (to check that the smoke is rendered at all)."""
    m = bpy.data.materials.new('M_SteamDebug')
    m.use_nodes = True
    nt = m.node_tree
    for nd in list(nt.nodes):
        nt.nodes.remove(nd)
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    vi = nt.nodes.new('ShaderNodeVolumeInfo')
    em = nt.nodes.new('ShaderNodeEmission')
    em.inputs['Color'].default_value = (1.0, 0.0, 1.0, 1.0)
    mul = nt.nodes.new('ShaderNodeMath')
    mul.operation = 'MULTIPLY'
    mul.inputs[1].default_value = 40.0
    nt.links.new(vi.outputs['Density'], mul.inputs[0])
    nt.links.new(mul.outputs[0], em.inputs['Strength'])
    nt.links.new(em.outputs[0], out.inputs['Volume'])
    dom.data.materials.clear()
    dom.data.materials.append(m)
