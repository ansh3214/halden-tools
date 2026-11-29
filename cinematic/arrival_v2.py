"""Arrival v2: the slow-burn opening. New shots P1 (rail macro), P2 (signal, green), P2B (valley arches), P3 (portal),
S (signal flips red), E1 (braking, head-on), E2 (coupling steam), F (wide hold). Reuses arrival_scene.py (its main() is stripped).
  blender -b --factory-startup --python arrival_v2.py -- stills <outdir> <spp> <w> <h> SHOT:sec [SHOT:sec ...]
  blender -b --factory-startup --python arrival_v2.py -- v2 <outdir> <spp> <w> <h> [shots]      (resumable, one scene build)
Scene time s maps each shot onto the train law; the braking tail ends exactly at off=0 (the Unreal level's train pose)."""
import sys, os, math, random, shutil, time
import bpy, bmesh
from mathutils import Vector, Matrix

_P = r'D:\Unreal engine\Game\tools\cinematic\arrival_scene.py'
_src = open(_P, encoding='utf8').read().rstrip()
assert _src.endswith('main()')
_a2 = list(sys.argv)
MY2 = _a2[_a2.index('--') + 1:]
exec(compile(_src[:-6], _P, 'exec'), globals())

# ---------------------------------------------------------------- braking tail (old law until 25.2 s, then a longer roll-out ending at off = 0)
_old_off, _old_speed = train_off, train_speed
_V0 = _old_speed(25.2)
_PW = 3.0
_TT = (_PW + 1.0) * (-_old_off(25.2)) / _V0          # 5.2 s: distance left to off=0 divided by the entry speed


def train_off(t):
    if t <= 25.2:
        return _old_off(t)
    tau = min(1.0, (t - 25.2) / _TT)
    return _old_off(25.2) + _V0 * _TT / (_PW + 1.0) * (1.0 - (1.0 - tau) ** (_PW + 1.0))


def train_speed(t):
    if t <= 25.2:
        return _old_speed(t)
    tau = min(1.0, (t - 25.2) / _TT)
    return _V0 * (1.0 - tau) ** _PW


V2 = {  # name: (seconds, scene time at shot start, spp, motion blur)
    'P1': (9.0, -10.4, 40, False), 'P2': (4.5, -1.4, 36, False), 'P3': (6.0, 7.6, 40, False),
    'S': (2.5, 19.1, 36, False), 'E1': (6.0, 25.2, 48, True), 'E2': (4.0, 31.2, 40, False), 'F': (9.0, 35.2, 40, False),
    'G': (17.1, 44.2, 16, False),
}
MACRO_X = -112.0
RAIL_TOP = -1.1
SIG = Vector((285.0, -4.6, 0.0))
SIG_Z = -1.3        # signal base (x, y); z found by ray cast
CAL = {}
exec(open(os.path.join(CINE, 'arrival_v2_props.py'), encoding='utf8').read(), globals())


def _prim(bm, kind, loc, size, axis='Z', segs=20):
    if kind == 'cyl':
        rot = Matrix.Rotation(math.radians(90), 4, 'Y') if axis == 'X' else Matrix.Identity(4)
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=size[0], radius2=size[0], depth=size[1],
                              matrix=Matrix.Translation(loc) @ rot, calc_uvs=False)
    else:
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation(loc) @ Matrix.Diagonal((size[0], size[1], size[2], 1.0)), calc_uvs=False)


def _emit_mat(name, col, strength):
    m, nt = new_mat(name)
    o_, e_ = nt.nodes.new('ShaderNodeOutputMaterial'), nt.nodes.new('ShaderNodeEmission')
    e_.inputs['Color'].default_value = col
    e_.inputs['Strength'].default_value = strength
    nt.links.new(e_.outputs[0], o_.inputs[0])
    return m, e_


def _find_z(sc, x, y, z0=40.0):
    bpy.context.view_layer.update()
    ok, loc, *_ = sc.ray_cast(bpy.context.evaluated_depsgraph_get(), Vector((x, y, z0)), Vector((0, 0, -1)), distance=200.0)
    return loc.z if ok else 0.0


# ---------------------------------------------------------------- camera rigs for the new shots: (loc, target, lens, shake) from u in [0,1]
HAND = (Vector((-25.0, -165.0, 72.0)), Vector((-25.0, 0.0, 72.0 - 165.0 * math.tan(math.radians(25.0)))), 25.7)   # = the pose the Unreal capture starts from


def rig2(shot, u, zb):
    sm = _sm(u)
    if shot == 'P1':    # rail macro, slow push along the rail toward the tunnel
        loc = Vector((MACRO_X + _lerp(0.95, 0.55, sm), _lerp(0.20, 0.30, sm), RAIL_TOP + _lerp(0.16, 0.10, sm)))
        return loc, Vector((MACRO_X - 1.6, 0.7175, RAIL_TOP + 0.05)), _lerp(60.0, 55.0, sm), 0.0
    if shot == 'P2':    # signal, pushing in
        loc = Vector((SIG.x - _lerp(17.0, 11.0, sm), -2.0, zb + _lerp(1.5, 2.2, sm)))
        return loc, SIG + Vector((0, 0, 3.3)), _lerp(34.0, 42.0, sm), 0.08
    if shot == 'P2B':   # drift along the arches, craning up
        loc = Vector((_lerp(40.0, 95.0, sm), -46.0, _lerp(-60.0, -34.0, sm)))
        return loc, Vector((_lerp(95.0, 150.0, sm), 0.0, -26.0)), 24.0, 0.05
    if shot == 'P3':    # dolly toward the lit portal, low
        loc = Vector((_lerp(-96.0, -126.0, sm), _lerp(-7.0, -4.5, sm), _lerp(2.4, 2.0, sm)))
        return loc, Vector((-160.0, 0.0, 2.6)), _lerp(24.0, 32.0, sm), 0.12 + 0.5 * u * u
    if shot == 'S':     # telephoto from beyond the signal, the train approaches in the distance
        loc = Vector((SIG.x + _lerp(26.0, 22.0, sm), 2.8, zb + 2.7))
        return loc, SIG + Vector((-18.0, 0.0, 3.2)), _lerp(85.0, 100.0, sm), 0.1
    if shot == 'E1':    # low beside the track, the train slowing past camera
        loc = Vector((_lerp(78.0, 82.0, sm), -4.6, RAIL_TOP + 1.3))
        return loc, Vector((_lerp(40.0, 70.0, sm), 0.0, RAIL_TOP + 1.6)), 30.0, 0.7 * (1.0 - u) + 0.1
    if shot == 'E2':    # at the couplings, steam venting
        loc = Vector((_lerp(60.0, 56.0, sm), -3.6, RAIL_TOP + 0.9))
        return loc, Vector((_lerp(40.0, 36.0, sm), 0.0, RAIL_TOP + 1.2)), _lerp(38.0, 44.0, sm), 0.06
    if shot == 'G':     # moving wide crane pass, returning to the live capture pose
        phase = 2.0 * math.pi * sm
        arc = math.sin(phase)
        lift = math.sin(math.pi * sm)
        loc = HAND[0] + Vector((86.0 * arc, -55.0 * lift, 44.0 * lift))
        tgt = HAND[1] + Vector((18.0 * arc, 0.0, 7.0 * lift))
        return loc, tgt, HAND[2] + 1.4 * lift, 0.035 + 0.025 * lift
    # F: whole bridge, then a drift to the handoff pose (the real-time capture starts there)
    a = _sm(min(1.0, u / 0.62))
    b = _sm(max(0.0, (u - 0.62) / 0.38))
    loc0, tgt0, ln0 = Vector((_lerp(80.0, 105.0, a), _lerp(-370.0, -335.0, a), _lerp(58.0, 50.0, a))), Vector((90.0, 0.0, 2.0)), 24.0
    return loc0.lerp(HAND[0], b), tgt0.lerp(HAND[1], b), _lerp(ln0, HAND[2], b), 0.03


# ---------------------------------------------------------------- time driver and render modes
_orig_set_time = set_time
FPS_ = 24


def set_time(reg, co, shot, t):
    if shot not in V2:
        return _orig_set_time(reg, co, shot, t)
    sec, start, _, _ = V2[shot]
    tau = t - start
    u = max(0.0, min(1.0, tau / sec))
    zb = reg.get('zb', 0.0)
    fb = reg.get('shotb_fill')
    if fb is not None:
        fb.hide_render = fb.hide_viewport = True
    apply_train(reg, t)
    a = macro_update(reg, max(0.0, tau)) if shot == 'P1' else 0.0
    for ob, *_ in reg.get('macro', ()):
        ob.hide_render = shot != 'P1'
    red = 1.0 if (shot in ('E1', 'E2', 'F', 'G') or (shot == 'S' and u > 0.45)) else 0.0
    set_signal(reg, red, 1.0 - red)
    update_fx(reg, t)
    if shot == 'P3':
        p3_fx(reg, max(0.0, tau), u)
    loc, tgt, lens, amp = rig2(shot, u, zb)
    if shot == 'P1':
        amp = 0.0
        loc = loc + Vector((0.0004, 0.0003, 0.0005)) * (a * math.sin(2 * math.pi * 23.0 * tau))
    (dx, dy, dz), (rx, ry, rz) = shake(t, amp)
    loc = loc + Vector((dx, dy, dz))
    e = (tgt - loc).to_track_quat('-Z', 'Y').to_euler()
    e.x += rx; e.y += ry; e.z += rz
    co.location = loc; co.rotation_euler = e; co.data.lens = lens
    co.data.dof.focus_distance = max(0.4, (tgt - loc).length)
    co.data.dof.aperture_fstop = 3.2 if shot == 'P1' else 5.6


def v2_main():
    mode = MY2[0]
    sc = bpy.context.scene
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    os.environ.setdefault('CINE_TUNNELGLOW', '5.5')
    reg, co = build_all(sc)
    build_signal(sc, reg)
    reg['zb'] = SIG_Z
    build_macro(sc, reg)
    outd, spp, w, h = MY2[1], int(MY2[2]), int(MY2[3]), int(MY2[4])
    setup_render(sc, spp, w, h)
    setup_compositor(sc)
    mov = moving_objects(reg, co)
    if mode == 'stills':
        sc.render.use_motion_blur = False
        os.makedirs(outd, exist_ok=True)
        for item in MY2[5:]:
            shot, sec = item.split(':')
            s_, st_, *_ = V2[shot]
            set_time(reg, co, shot, st_ + float(sec))
            sc.render.filepath = '%s/%s_%s.png' % (outd, shot, sec)
            sc.frame_set(1)
            t1 = time.time(); bpy.ops.render.render(write_still=True)
            print('STILL_DONE', shot, sec, '%.1fs' % (time.time() - t1))
        return
    shots = MY2[5].split(',') if len(MY2) > 5 else list(V2)
    for shot in shots:
        sec, start, sp, mb = V2[shot]
        sc.cycles.samples = sp
        sc.render.use_motion_blur = mb
        sc.render.motion_blur_shutter = 0.5
        n = int(round(sec * FPS_))
        os.makedirs(os.path.join(outd, shot), exist_ok=True)
        for f in range(1, n + 1):
            path = os.path.join(outd, shot, 'f%04d.png' % f)
            if os.path.exists(path):
                continue
            t = start + (f - 1) / float(FPS_)
            if mb:
                set_time_mb(reg, co, shot, t, f, mov)
            else:
                for o_ in mov:
                    o_.animation_data_clear()           # leftover motion-blur keyframes from an earlier shot would override the poses set below
                co.data.animation_data_clear()
                sc.frame_set(f); set_time(reg, co, shot, t)
            sc.render.filepath = path
            t1 = time.time(); bpy.ops.render.render(write_still=True)
            print('FRAME_DONE %s %d/%d %.1fs' % (shot, f, n, time.time() - t1))


if MY2[0] in ('stills', 'v2'):
    v2_main()
