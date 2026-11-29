"""Chapter 1 opening - wheel / brake shot (train braking on the viaduct), Blender 5.x headless.

  still:  blender -b --factory-startup --python wheel_shot.py -- still <t_seconds> <out.png> [samples] [w] [h]
  anim:   blender -b --factory-startup --python wheel_shot.py -- anim <frame0> <frame1> <out_dir> [samples] [w] [h]

Train frame: the loco stays at its assembly position (+X forward, rail head z=0); the TRACK root slides backwards by the
distance travelled.  t = seconds since the brakes bite.
"""
import bpy, sys, os, math, random
from mathutils import Vector, Matrix

ROOT = r'D:\Unreal engine\Game'
CINE = os.path.join(ROOT, 'tools', 'cinematic')
_argv_full = list(sys.argv)
MY = _argv_full[_argv_full.index('--') + 1:] if '--' in _argv_full else ['still', '1.5', 'C:/tmp/t.png']

LOOK_V2 = os.environ.get('CINE_LOOK', 'v1') == 'v2'      # v1 = first render (Ch1_WheelBrake_Render_v1); v2 = softer blue, denser steam

exec(open(os.path.join(CINE, 'cine_lib.py'), encoding='utf8').read())
exec(open(os.path.join(CINE, 'sparks.py'), encoding='utf8').read())
exec(open(os.path.join(CINE, 'steam.py'), encoding='utf8').read())
exec(open(os.path.join(CINE, 'steam_proc.py'), encoding='utf8').read())

# ------------------------------------------------------------------ build the locomotive geometry with the project's generator
sys.argv = ['blender', '--', 'none']
exec(open(os.path.join(ROOT, 'tools', 'loco', 'build_loco.py'), encoding='utf8').read())
sys.argv = _argv_full

FPS = 24
SHUTTER = 0.5

# ------------------------------------------------------------------ braking physics (seconds since brakes bite)
V0, TSTOP, P_EXP = 12.0, 4.4, 1.4
SLIP_T0, SLIP_T1, SLIP_MAX = 0.20, 1.35, 0.93


def v_train(t):
    return V0 * max(0.0, 1.0 - t / TSTOP) ** P_EXP


def x_train(t):
    return V0 * TSTOP / (P_EXP + 1.0) * (1.0 - max(0.0, 1.0 - t / TSTOP) ** (P_EXP + 1.0))


def slip(t):
    u = min(1.0, max(0.0, (t - SLIP_T0) / (SLIP_T1 - SLIP_T0)))
    return SLIP_MAX * (u * u * (3 - 2 * u))


_PHI = {}


def phi_wheel(t, R):
    """Driving-wheel angle (rad): rolls with the train until the brakes lock it, then skids."""
    key = round(t * 240)
    if R not in _PHI:
        tab = [0.0]
        dt = 1.0 / 240.0
        for i in range(1, int(8 * 240)):
            tt = i * dt
            tab.append(tab[-1] + v_train(tt) * (1.0 - slip(tt)) / R * dt)
        _PHI[R] = tab
    tab = _PHI[R]
    f = t * 240.0
    i = int(f)
    i = max(0, min(len(tab) - 2, i))
    return tab[i] + (tab[i + 1] - tab[i]) * (f - i)


# ------------------------------------------------------------------ materials
def make_loco_materials():
    M = {}
    M['M_Loco_Paint'] = weathered('L_Paint', (0.16, 0.045, 0.05), 0.0, 0.42, rust=0.10, soot=0.8, edge=(0.22, 0.09, 0.09), edge_amt=0.5, snow=0.7, bump=0.15)
    M['M_Loco_Black'] = weathered('L_Iron', (0.04, 0.04, 0.043), 0.55, 0.55, rust=0.75, soot=0.9, edge=(0.42, 0.42, 0.44), edge_amt=0.9, snow=0.55, scale=1.3, bump=0.5)
    M['M_Loco_Steel'] = weathered('L_Steel', (0.46, 0.47, 0.5), 1.0, 0.34, rust=0.35, soot=0.7, edge=(0.8, 0.8, 0.82), edge_amt=0.9, snow=0.0, bump=0.3)
    M['M_Loco_Tyre'] = weathered('L_Tyre', (0.34, 0.35, 0.38), 1.0, 0.30, rust=0.25, soot=0.8, edge=(0.85, 0.85, 0.88), edge_amt=1.0, snow=0.0, bump=0.25)
    M['M_Loco_Brass'] = weathered('L_Brass', (0.55, 0.36, 0.12), 1.0, 0.35, rust=0.0, soot=0.5, edge=(0.8, 0.6, 0.25), edge_amt=0.8, bump=0.2)
    M['M_Loco_Copper'] = weathered('L_Copper', (0.6, 0.28, 0.16), 1.0, 0.28, rust=0.0, soot=0.5, edge=(0.85, 0.5, 0.35), edge_amt=0.7, bump=0.2)
    M['M_Loco_Cream'] = weathered('L_Cream', (0.42, 0.34, 0.2), 0.0, 0.55, rust=0.0, soot=0.5, edge=(0.5, 0.42, 0.28), edge_amt=0.4, bump=0.15)
    M['M_Loco_Coal'] = weathered('L_Coal', (0.012, 0.012, 0.013), 0.0, 0.7, rust=0.0, soot=0.3, edge=(0.06, 0.06, 0.065), edge_amt=0.6, snow=0.5, bump=1.0)
    M['M_Loco_Rubber'] = weathered('L_Rubber', (0.015, 0.015, 0.016), 0.0, 0.7, rust=0.0, soot=0.3, edge=(0.04, 0.04, 0.045), edge_amt=0.3, bump=0.3)
    M['M_Loco_Glass'] = weathered('L_Glass', (0.12, 0.17, 0.2), 0.0, 0.08, rust=0.0, soot=0.2, edge=(0.2, 0.25, 0.3), edge_amt=0.2, bump=0.05)
    M['M_Loco_Fire'] = bl_mat('M_Loco_Fire')
    M['M_Loco_Wood'] = weathered('L_Wood', (0.14, 0.07, 0.035), 0.0, 0.6, rust=0.0, soot=0.5, edge=(0.2, 0.12, 0.07), edge_amt=0.4, bump=0.5)
    return M


def build_scene():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    sc = bpy.context.scene
    M = make_loco_materials()
    reg = {'wheels': [], 'bogie': [], 'tender': [], 'xh': [], 'mr': [], 'cr0': [], 'cr1': []}
    train = bpy.data.objects.new('Train', None)
    sc.collection.objects.link(train)
    for (name, pos, roty, tag) in PLACE:
        if name not in PARTS:
            continue
        me = mesh_for(PARTS[name])
        for i, mn in enumerate(PARTS[name].mats):
            me.materials[i] = M.get(mn, me.materials[i])
        ob = bpy.data.objects.new(name + tag, me)
        sc.collection.objects.link(ob)
        ob.parent = train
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
    # ---- track ----
    track = bpy.data.objects.new('TrackRoot', None)
    sc.collection.objects.link(track)
    steel_rail = weathered('M_Rail', (0.07, 0.065, 0.065), 0.9, 0.5, rust=0.8, soot=0.6, edge=(0.7, 0.7, 0.72), edge_amt=0.7, snow=0.9, scale=1.0, bump=0.4)
    wood = wood_material()
    ballast = ballast_material()
    stone = stone_material()
    plate_mat = weathered('M_Plate', (0.05, 0.04, 0.035), 0.8, 0.6, rust=0.9, soot=0.5, edge=(0.4, 0.4, 0.4), edge_amt=0.5, snow=0.5, bump=0.5)
    X0, LEN = -4.0, 60.0
    for y in (-0.7175, 0.7175):
        r = build_rail('Rail', LEN, X0, y, steel_rail)
        sc.collection.objects.link(r)
        r.parent = track
    b = build_ballast('Ballast', X0, LEN, 4.8, ballast)
    sc.collection.objects.link(b)
    b.parent = track
    slp = build_sleepers(sc.collection, X0, LEN, 0.62, wood)
    for s in slp:
        s.parent = track
    pl = build_plates(sc.collection, slp, plate_mat)
    for p in pl:
        if p.parent is None:
            p.parent = track
    pa = build_parapet('ParapetFar', X0, LEN, 2.55, stone)
    sc.collection.objects.link(pa)
    pa.parent = track
    return reg, train, track


# ------------------------------------------------------------------ kinematics
def apply_state(reg, track, t):
    X = x_train(t)
    track.location = (-X, 0, 0)
    for ob in reg['wheels']:
        ob.rotation_euler = (0, phi_wheel(t, RD), 0)
    for ob in reg['bogie']:
        ob.rotation_euler = (0, (X / RB) * (1 - 0.6 * slip(t)), 0)
    for ob in reg['tender']:
        ob.rotation_euler = (0, (X / RT) * (1 - 0.6 * slip(t)), 0)
    # crank pins: pin angle = ph - phi (rotation about +Y by phi turns a pin at angle ph into ph - phi)
    phi = phi_wheel(t, RD)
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
            ob = reg['cr%d' % a_][k]
            ob.location = (axr + CRANK * math.cos(ph), s * Y_COUP, RD + CRANK * math.sin(ph))


# ------------------------------------------------------------------ world, lights, camera, render settings
def setup_world_and_lights():
    sc = bpy.context.scene
    w = bpy.data.worlds.new('NightWorld')
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    for nd in list(nt.nodes):
        nt.nodes.remove(nd)
    out = nt.nodes.new('ShaderNodeOutputWorld')
    bg = nt.nodes.new('ShaderNodeBackground')
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    nz = nt.nodes.new('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = 2.5
    nz.inputs['Detail'].default_value = 5
    mix = nt.nodes.new('ShaderNodeMixRGB')
    mix.blend_type = 'MULTIPLY'
    mix.inputs[0].default_value = 0.35
    ce = ramp.color_ramp
    ce.elements[0].position = 0.40
    ce.elements[0].color = (0.020, 0.040, 0.085, 1)
    ce.elements[1].position = 0.62
    ce.elements[1].color = (0.003, 0.007, 0.022, 1)
    nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    nt.links.new(sep.outputs['Z'], ramp.inputs[0])
    nt.links.new(tc.outputs['Generated'], nz.inputs['Vector'])
    nt.links.new(ramp.outputs[0], mix.inputs[1])
    nt.links.new(nz.outputs['Fac'], mix.inputs[2])
    nt.links.new(mix.outputs[0], bg.inputs['Color'])
    bg.inputs['Strength'].default_value = 1.0
    nt.links.new(bg.outputs[0], out.inputs[0])
    # moon (backlight, from behind the loco)
    sun = bpy.data.lights.new('Moon', 'SUN')
    sun.energy = 2.3 if LOOK_V2 else 2.6
    sun.color = (0.80, 0.88, 1.0) if LOOK_V2 else (0.70, 0.82, 1.0)
    sun.angle = math.radians(1.2)
    mo = bpy.data.objects.new('Moon', sun)
    sc.collection.objects.link(mo)
    d = Vector((0.35, -0.80, -0.45))
    mo.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    # soft cold fill from the camera side, low
    fill = bpy.data.lights.new('Fill', 'AREA')
    fill.energy = 60 if LOOK_V2 else 120
    fill.size = 6
    fill.color = (0.45, 0.6, 1.0)
    fo = bpy.data.objects.new('Fill', fill)
    sc.collection.objects.link(fo)
    fo.location = (11.0, -5.0, 2.0)
    fo.rotation_euler = (Vector((11.8, -0.7, 0.9)) - fo.location).to_track_quat('-Z', 'Y').to_euler()
    # steam-only fill: a cool soft light that makes the steam read as white volume (it does not touch the metal)
    sf = bpy.data.lights.new('SteamFill', 'AREA')
    sf.energy = 900
    sf.size = 5
    sf.color = (0.86, 0.90, 1.0) if LOOK_V2 else (0.62, 0.74, 1.0)
    so = bpy.data.objects.new('SteamFill', sf)
    sc.collection.objects.link(so)
    so.location = (12.5, -4.2, 1.6)
    so.rotation_euler = (Vector((11.0, -0.5, 0.9)) - so.location).to_track_quat('-Z', 'Y').to_euler()
    so.visible_diffuse = False
    so.visible_glossy = False
    so.visible_transmission = False


CAM = dict(loc=(13.3, -3.55, 0.62), target=(11.75, -0.70, 0.98), lens=24.0, fstop=2.8)


def setup_camera():
    sc = bpy.context.scene
    cd = bpy.data.cameras.new('ShotCam')
    cd.lens = CAM['lens']
    cd.sensor_width = 36.0
    cd.clip_start = 0.05
    cd.clip_end = 400
    cd.dof.use_dof = True
    cd.dof.aperture_fstop = CAM['fstop']
    co = bpy.data.objects.new('ShotCam', cd)
    sc.collection.objects.link(co)
    co.location = CAM['loc']
    co.rotation_euler = (Vector(CAM['target']) - Vector(CAM['loc'])).to_track_quat('-Z', 'Y').to_euler()
    # focus on the wheel hub / brake shoe region
    tgt = bpy.data.objects.new('FocusTarget', None)
    sc.collection.objects.link(tgt)
    tgt.location = (11.75, -0.75, 0.95)
    cd.dof.focus_object = tgt
    sc.camera = co
    return co


def setup_render(samples, w, h):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.resolution_percentage = 100
    sc.render.fps = FPS
    cy = sc.cycles
    cy.samples = samples
    cy.use_adaptive_sampling = True
    cy.adaptive_threshold = 0.02
    cy.use_denoising = True
    try:
        cy.denoiser = 'OPTIX'
    except Exception:
        pass
    prefs = bpy.context.preferences.addons['cycles'].preferences
    try:
        prefs.compute_device_type = 'OPTIX'
        prefs.get_devices()
        for d in prefs.devices:
            d.use = (d.type == 'OPTIX')
        cy.device = 'GPU'
    except Exception as e:
        print('GPU setup failed, CPU', e)
    cy.max_bounces = 8
    cy.diffuse_bounces = 3
    cy.glossy_bounces = 4
    cy.transmission_bounces = 4
    cy.volume_bounces = int(os.environ.get('CINE_VB', '1'))
    try:
        cy.volume_step_rate = float(os.environ.get('CINE_VSR', '1.6'))      # higher = coarser steps = faster
        cy.volume_max_steps = int(os.environ.get('CINE_VMS', '320'))
    except Exception:
        pass
    cy.sample_clamp_indirect = 8.0
    sc.render.use_motion_blur = True
    sc.render.motion_blur_shutter = SHUTTER
    sc.view_settings.view_transform = 'AgX'
    try:
        sc.view_settings.look = 'AgX - Medium High Contrast'
    except Exception:
        pass
    sc.view_settings.exposure = 0.6
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_depth = '8'



# ------------------------------------------------------------------ compositor (glow, grade, vignette) - Blender 5.x node group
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
    gl.inputs['Threshold'].default_value = 1.1
    gl.inputs['Strength'].default_value = 0.75
    gl.inputs['Size'].default_value = 0.55
    gl.inputs['Smoothness'].default_value = 0.5
    cb = N.new('CompositorNodeColorBalance')
    try:
        cb.inputs['Type'].default_value = 'Lift/Gamma/Gain'
    except Exception:
        pass
    if LOOK_V2:
        cb.inputs[4].default_value = (0.97, 0.99, 1.03, 1.0)  # lift: gentler cool shadows
        cb.inputs[8].default_value = (1.07, 1.0, 0.93, 1.0)   # gain: warmer highlights (sparks stay orange)
    else:
        cb.inputs[4].default_value = (0.93, 0.98, 1.06, 1.0)      # lift: cool shadows
        cb.inputs[8].default_value = (1.04, 1.0, 0.96, 1.0)       # gain: warm highlights
    ld = N.new('CompositorNodeLensdist')
    ld.inputs['Dispersion'].default_value = 0.012
    go = N.new('NodeGroupOutput')
    g.links.new(rl.outputs['Image'], gl.inputs['Image'])
    g.links.new(gl.outputs['Image'], cb.inputs['Image'])
    g.links.new(cb.outputs['Image'], ld.inputs['Image'])
    g.links.new(ld.outputs['Image'], go.inputs[0])
    sc.compositing_node_group = g
    sc.render.use_compositing = True


def cam_pose(t):
    """Handheld-feel camera in the train frame: slow push-in + small organic drift."""
    base = Vector(CAM['loc'])
    look = (Vector(CAM['target']) - base).normalized()
    push = 0.22 * min(1.0, t / 3.6) ** 1.2
    d = Vector((0.011 * math.sin(2 * math.pi * 0.37 * t + 1.1) + 0.006 * math.sin(2 * math.pi * 0.93 * t + 0.4),
                0.008 * math.sin(2 * math.pi * 0.29 * t + 2.0),
                0.009 * math.sin(2 * math.pi * 0.52 * t + 0.2) + 0.004 * math.sin(2 * math.pi * 1.3 * t)))
    loc = base + look * push + d
    tgt = Vector(CAM['target']) + Vector((0.01 * math.sin(2 * math.pi * 0.41 * t + 0.7), 0.0, 0.012 * math.sin(2 * math.pi * 0.33 * t + 1.9)))
    return loc, tgt


def apply_camera(co, t):
    loc, tgt = cam_pose(t)
    co.location = loc
    co.rotation_euler = (tgt - loc).to_track_quat('-Z', 'Y').to_euler()

SPARK_LIGHTS = []


def setup_spark_lights():
    sc = bpy.context.scene
    for ax in XD:
        for k, (yy, sz) in enumerate(((-0.55, 0.05), (0.55, 0.05))):
            L = bpy.data.lights.new('SparkLight', 'POINT')
            L.color = (1.0, 0.46, 0.13)
            L.shadow_soft_size = sz
            L.energy = 0.0
            o = bpy.data.objects.new('SparkLight', L)
            sc.collection.objects.link(o)
            o.location = (ax - 0.05, yy, 0.10)
            o.visible_volume_scatter = False          # lights the metal / rail strongly, but not the steam
            SPARK_LIGHTS.append((o, 1.0 if yy < 0 else 0.35))
            Lv = bpy.data.lights.new('SparkLightVol', 'POINT')
            Lv.color = (1.0, 0.50, 0.16)
            Lv.shadow_soft_size = 0.2
            Lv.energy = 0.0
            ov = bpy.data.objects.new('SparkLightVol', Lv)
            sc.collection.objects.link(ov)
            ov.location = (ax - 0.15, yy * 1.5, 0.30)
            ov.visible_diffuse = False                # lights only the steam (volume), much softer
            ov.visible_glossy = False
            ov.visible_transmission = False
            SPARK_LIGHTS.append((ov, (1.0 if yy < 0 else 0.35) * 0.10))


def update_spark_lights(t, frame_seed=0):
    env = envelope(t)
    rnd = random.Random(int(t * 24) * 7 + 3)
    for o, w in SPARK_LIGHTS:
        flick = 0.55 + 0.75 * rnd.random()
        o.data.energy = 480.0 * env * flick * w


def main():
    mode = MY[0]
    reg, train, track = build_scene()
    setup_world_and_lights()
    setup_camera()
    sc = bpy.context.scene
    sim = SparkSim(XD, Y_W, RD, x_train, v_train)
    sob = make_spark_object(sc)
    smat = spark_material()
    spark_geometry_nodes(sob, smat)
    setup_spark_lights()
    if mode == 'still':
        t, out = float(MY[1]), MY[2]
        spp = int(MY[3]) if len(MY) > 3 else 48
        w = int(MY[4]) if len(MY) > 4 else 960
        h = int(MY[5]) if len(MY) > 5 else 540
        setup_render(spp, w, h)
        apply_state(reg, track, t)
        write_state(sob, sim, t)
        update_spark_lights(t)
        sc.render.use_motion_blur = False
        setup_compositor(sc)
        apply_camera(sc.camera, t)
        sc.render.filepath = out
        bpy.ops.render.render(write_still=True)
        print('STILL_DONE', out)
    elif mode == 'steamstill':
        import time
        t, out = float(MY[1]), MY[2]
        spp = int(MY[3]) if len(MY) > 3 else 48
        rw, rh = [int(v) for v in os.environ.get('CINE_RES', '960x540').split('x')]
        nosteam = bool(os.environ.get('CINE_NOSTEAM'))
        if not nosteam:
            build_steam_volume(sc, XD, Y_W)
        setup_render(spp, rw, rh)
        if os.environ.get('CINE_ENGINE') == 'eevee':
            for en in ('BLENDER_EEVEE', 'BLENDER_EEVEE_NEXT'):
                try:
                    sc.render.engine = en
                    break
                except TypeError:
                    continue
            for k, v in (('use_raytracing', True), ('taa_render_samples', 64), ('volumetric_samples', 96),
                         ('use_volumetric_shadows', True), ('volumetric_tile_size', '2'), ('shadow_pool_size', '1024')):
                try:
                    setattr(sc.eevee, k, v)
                except Exception as e:
                    print('EEVEE SET FAIL', k, str(e)[:60])
        setup_compositor(sc)
        apply_state(reg, track, t)
        apply_camera(sc.camera, t)
        write_state(sob, sim, t)
        update_spark_lights(t)
        if not nosteam:
            update_steam(t, x_train, envelope)
        if os.environ.get('CINE_NOSPARKS'):
            sob.hide_render = True
        sc.render.use_motion_blur = False
        sc.render.filepath = out
        t0 = time.time()
        bpy.ops.render.render(write_still=True)
        print('RENDER_SECONDS %.1f engine=%s spp=%d res=%dx%d' % (time.time() - t0, sc.render.engine, spp, rw, rh))
        print('STEAMSTILL_DONE', out)
    elif mode == 'steamtest':
        import time
        res, nfr, rf, out = int(MY[1]), int(MY[2]), int(MY[3]), MY[4]
        dom, flows, wf = setup_steam(sc, XD, Y_W, RD, envelope, v_train, res=res, frame_end=nfr)
        t0 = time.time()
        bake_steam(dom)
        print('BAKE_SECONDS', time.time() - t0)
        if os.environ.get('STEAM_DEBUG'):
            debug_material(dom)
        setup_render(48, 960, 540)
        setup_compositor(sc)
        t = (rf - 1) / float(FPS)
        sc.frame_set(rf)
        apply_state(reg, track, t)
        apply_camera(sc.camera, t)
        write_state(sob, sim, t)
        update_spark_lights(t)
        sc.render.use_motion_blur = False
        sc.render.filepath = out
        bpy.ops.render.render(write_still=True)
        print('STEAM_STILL_DONE', out)
    elif mode == 'anim':
        f0, f1, outd = int(MY[1]), int(MY[2]), MY[3]
        spp = int(MY[4]) if len(MY) > 4 else 64
        w = int(MY[5]) if len(MY) > 5 else 1920
        h = int(MY[6]) if len(MY) > 6 else 1080
        os.makedirs(outd, exist_ok=True)
        setup_render(spp, w, h)
        setup_compositor(sc)
        build_steam_volume(sc, XD, Y_W)
        sc.frame_start, sc.frame_end = f0, f1
        animated = reg['wheels'] + reg['bogie'] + reg['tender'] + reg['xh'] + reg['mr'] + reg['cr0'] + reg['cr1'] + [track]
        cam = sc.camera
        for f in range(f0, f1 + 1):
            t = (f - 1) / float(FPS)
            apply_state(reg, track, t)
            apply_camera(cam, t)
            for ob in animated + [cam]:
                ob.keyframe_insert('location', frame=f)
                ob.keyframe_insert('rotation_euler', frame=f)
        for f in range(f0, f1 + 1):
            t = (f - 1) / float(FPS)
            sc.frame_set(f)
            write_state(sob, sim, t)
            update_spark_lights(t)
            update_steam(t, x_train, envelope)
            sc.render.filepath = os.path.join(outd, 'f%04d.png' % f)
            bpy.ops.render.render(write_still=True)
            print('FRAME_DONE', f)


main()
