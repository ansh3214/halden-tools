"""Build the whole locomotive.  blender -b --factory-startup --python tools/loco/build_loco.py -- [preview|export] [tag]

Parts exported (each its own FBX so Unreal can animate them):
  Loco_Body (static)        Loco_Bogie           Tender_Body   Tender_Coal
  Loco_Drive_Wheelset (x3 different crank phases are baked into ONE wheelset; the actors rotate it)
  Loco_Bogie_Wheelset, Tender_Wheelset
  Rod_Main (x2), Rod_Coup (x4), Crosshead (x2)  -  animated procedurally in Unreal from wheel angle
"""
import sys, math, os
HERE = r'D:\Unreal engine\Game\tools\loco'
for f in ('loco_lib.py', 'wheels.py', 'body.py', 'front.py', 'tender.py', 'preview.py'):
    exec(open(os.path.join(HERE, f), encoding='utf8').read())

args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ['preview']
MODE = args[0]
TAG = args[1] if len(args) > 1 else 'v1'
EVID = r'D:\Unreal engine\Game\production\qa\evidence'
OUTD = r'D:\Unreal engine\Game\assets\models\loco'
os.makedirs(OUTD, exist_ok=True)

# ---------------- build ----------------
frames(); running_plate(); boiler(); smokebox(); chimney(); dome_and_valves(); cab()
front_fittings(); cylinders(); valve_gear(); coupling_bellows()
bogie_frame()
tender_body(); coal_load()

# wheelsets: crank pins on the RIGHT (+y) wheel lead the LEFT by 90 deg
PH_R = 0.0
wheelset(RD, 14, True, CRANK, True, 'Loco_Drive_Wheelset', PH_R, PH_R + math.pi / 2, 0.115, 0.335)
wheelset(RD, 14, True, CRANK, True, 'Loco_Drive_Wheelset_M', PH_R, PH_R + math.pi / 2, 0.115, 0.52)
wheelset(RB, 10, False, 0.0, False, 'Loco_Bogie_Wheelset', 0.0, 0.0, 0.07)
wheelset(RT, 12, False, 0.0, False, 'Tender_Wheelset', 0.0, 0.0, 0.085)

# connecting + coupling rods (flat in XZ at the crank radius, centred on y = +-(Y_W + 0.30))
# main rod: crosshead pin -> driving crank on axle 1 (middle driver)
part('Rod_Main')
rod(RODM, 0.165, 0.105, 0.058, name='Rod_Main', bore0=0.052, bore1=0.040)
part('Rod_Coup')
rod(RODL, 0.140, 0.140, 0.050, name='Rod_Coup', bore0=0.052, bore1=0.052)
part('Crosshead')
box(P3(0, 0, 0), (0.22, 0.17, 0.24), 'M_Loco_Black')
box(P3(0, 0, 0.115), (0.28, 0.20, 0.032), 'M_Loco_Brass')
box(P3(0, 0, -0.115), (0.28, 0.20, 0.032), 'M_Loco_Brass')
cyl(P3(0.10, 0, 0), P3(1.30, 0, 0), 0.040, 0.040, 16, 'M_Loco_Steel')               # piston rod (forward into the cylinder)
cyl(P3(0, -0.10, 0), P3(0, 0.10, 0), 0.040, 0.040, 16, 'M_Loco_Steel')                # gudgeon pin

# ---------------- placements (static pose; Unreal re-poses wheels / rods) ----------------
place('Loco_Body', (0, 0, 0), 0)
place('Loco_Bogie', (0, 0, 0), 0)
place('Tender_Body', (0, 0, 0), 0)
place('Tender_Coal', (0, 0, 0), 0)
for i, ax in enumerate(XD):
    place('Loco_Drive_Wheelset_M' if i == 1 else 'Loco_Drive_Wheelset', (ax, 0, RD), 0)
for ax in XB:
    place('Loco_Bogie_Wheelset', (ax, 0, RB), 0)
for ax in XT:
    place('Tender_Wheelset', (ax, 0, RT), 0)
Y_MAIN = Y_W + 0.38
Y_COUP = Y_W + 0.26
for s in (1, -1):
    ph = PH_R if s > 0 else PH_R + math.pi / 2
    px, pz = XD[1] + CRANK * math.cos(ph), RD + CRANK * math.sin(ph)
    th = math.asin(-CRANK * math.sin(ph) / RODM)
    ex_ = px + RODM * math.cos(th)
    place('Crosshead', (ex_, s * Y_MAIN, RD), 0, 'xh')
    place('Rod_Main', (px, s * Y_MAIN, pz), -math.degrees(math.atan2(RD - pz, ex_ - px)), 'mr')
    for a_ in (0, 1):
        axr = XD[2 - a_]
        place('Rod_Coup', (axr + CRANK * math.cos(ph), s * Y_COUP, RD + CRANK * math.sin(ph)), 0.0, 'cr%d' % a_)

print('FACES', stats(), 'TOTAL', sum(stats().values()))

if MODE == 'preview':
    build_scene(None)
    setup_world()
    shot(os.path.join(EVID, 'loco-%s-3q-front.png' % TAG), (27.0, -11.5, 3.9), (10.5, 0.0, 2.0), 40)
    shot(os.path.join(EVID, 'loco-%s-side.png' % TAG), (10.0, -32.0, 2.4), (10.0, 0.0, 2.1), 40)
    shot(os.path.join(EVID, 'loco-%s-front.png' % TAG), (36.0, 0.0, 2.2), (18.0, 0.0, 2.0), 33)
    shot(os.path.join(EVID, 'loco-%s-tender-3q.png' % TAG), (-7.5, -8.5, 4.8), (4.0, 0.0, 2.2), 38)
    shot(os.path.join(EVID, 'loco-%s-wheels.png' % TAG), (14.0, -4.6, 1.2), (12.4, -0.7, 1.0), 45)


# ---------------- export: every part as its own FBX, geometry x100 (cm), origin = its pivot -------------
def export_parts():
    # pivot choices (metres in assembly space). Static parts keep assembly origin; wheelsets/rods/crosshead are centred on their axle/pin.
    PIV = {'Loco_Body': (0, 0, 0), 'Loco_Bogie': (0, 0, 0), 'Tender_Body': (0, 0, 0), 'Tender_Coal': (0, 0, 0),
           'Loco_Drive_Wheelset': (0, 0, 0), 'Loco_Drive_Wheelset_M': (0, 0, 0), 'Loco_Bogie_Wheelset': (0, 0, 0), 'Tender_Wheelset': (0, 0, 0),
           'Rod_Main': (0, 0, 0), 'Rod_Coup': (0, 0, 0), 'Crosshead': (0, 0, 0)}
    out = {}
    for name, prt in PARTS.items():
        me = mesh_for(prt, scale=100.0)
        for p in me.polygons:
            pass
        ob = bpy.data.objects.new('EX_' + name, me)
        bpy.context.scene.collection.objects.link(ob)
        bpy.ops.object.select_all(action='DESELECT')
        ob.select_set(True)
        bpy.context.view_layer.objects.active = ob
        path = os.path.join(OUTD, 'SM_' + name + '.fbx')
        bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={'MESH'}, apply_unit_scale=True,
                                 apply_scale_options='FBX_SCALE_ALL', axis_forward='-Y', axis_up='Z',
                                 mesh_smooth_type='FACE', path_mode='COPY', embed_textures=False, use_mesh_modifiers=False)
        out[name] = (len(me.polygons), os.path.getsize(path) // 1024)
        bpy.data.objects.remove(ob)
    return out


if MODE == 'export':
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    res = export_parts()
    for k, v in res.items():
        print('EXPORT', k, v)
    # placement table for Unreal (metres, assembly axes: +X forward)
    import json
    tab = [{'part': n, 'pos': list(p), 'rotY': r, 'tag': t} for (n, p, r, t) in PLACE]
    json.dump({'Y_W': Y_W, 'RD': RD, 'RB': RB, 'RT': RT, 'XD': list(XD), 'XB': list(XB), 'XT': list(XT), 'CRANK': CRANK,
               'RODL': RODL, 'Y_MAIN': Y_MAIN, 'Y_COUP': Y_COUP, 'PLACE': tab}, open(os.path.join(OUTD, 'loco_layout.json'), 'w'), indent=1)
    print('EXPORT layout json')
