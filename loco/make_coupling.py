"""Coupling set between two vehicles (headless Blender) - screw coupling, hoses, chains, corridor gangway.

blender -b --factory-startup --python tools/loco/make_coupling.py -- preview|export

Local frame: origin = midpoint between the two buffer-beam faces, +X toward the FRONT vehicle.  Gap between faces = GAP.
Buffers sit at y = +-0.875, z = 0.91 above the rail head (same as the passenger cars and the engine).
Parts exported: SM_Coupling_Screw (hook+link+screw+chains), SM_Coupling_Hoses (vacuum+steam), SM_Gangway (bellows + frames).
"""
import sys, math, os
HERE = r'D:\Unreal engine\Game\tools\loco'
for f in ('loco_lib.py', 'preview.py'):
    exec(open(os.path.join(HERE, f), encoding='utf8').read())

def np_range(a, b, step):
    out = []
    x = a
    while x < b:
        out.append(x)
        x += step
    return out


def sph(p, r, m='M_Loco_Brass', seg=14):
    lathe([(-r, 0.0), (-r * 0.7, r * 0.7), (0.0, r), (r * 0.7, r * 0.7), (r, 0.0)], p, (0, 0, 1), seg, m)


MODE = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else 'preview'
EVID = r'D:\Unreal engine\Game\production\qa\evidence'
OUTD = r'D:\Unreal engine\Game\assets\models\loco'
GAP = 1.26            # distance between facing beam planes of two coupled cars (buffer heads touch at the middle)
HZ = 0.91             # drawhook height (m above rail head) = car hook centre
BZ = 0.91
BY = 0.875


def P3(x, y, z):
    return Vector((x, y, z))


def link(c, axis, long_, wide, th, m='M_Loco_Steel'):
    """oval chain link: torus-ish loop (stadium) lying in the plane perpendicular to `th` direction"""
    a, u, v = _frame(axis)
    c = Vector(c)
    pts = []
    n = 10
    for i in range(n + 1):                      # half circle at +long
        t = math.pi * i / n
        pts.append(c + a * (long_ / 2 - wide / 2 + (wide / 2) * math.sin(t)) + u * (wide / 2) * math.cos(t))
    for i in range(n + 1):                      # half circle at -long
        t = math.pi + math.pi * i / n
        pts.append(c - a * (long_ / 2 - wide / 2) + a * 0 + a * (wide / 2) * math.sin(t) * 1.0 + u * (wide / 2) * math.cos(t))
    pts.append(pts[0])
    tube(pts, th, 8, m, caps=False)


def screw_coupling():
    part('Coupling_Screw')
    # ---- the screw coupling proper: shackle on the REAR vehicle's hook, long threaded screw with a handle,
    # two shackle ends; hangs between the hooks (here shown tightened: nut nearly at the centre).
    zc = HZ - 0.12
    # left (x<0) shackle eye on hook A
    ring(P3(-0.30, 0, HZ - 0.02), (0, 1, 0), 0.058, 0.014, 24, 6, 'M_Loco_Steel')
    ring(P3(0.30, 0, HZ - 0.02), (0, 1, 0), 0.058, 0.014, 24, 6, 'M_Loco_Steel')
    # eye bolts + threaded screw rod each side
    cyl(P3(-0.24, 0, zc + 0.02), P3(-0.06, 0, zc + 0.02), 0.018, 0.018, 12, 'M_Loco_Steel')
    cyl(P3(0.24, 0, zc + 0.02), P3(0.06, 0, zc + 0.02), 0.018, 0.018, 12, 'M_Loco_Steel')
    for k in range(10):                            # thread rings
        for sgn in (1, -1):
            ring(P3(sgn * (0.09 + 0.026 * k) if k < 5 else sgn * (0.09 + 0.026 * 4), 0, zc + 0.02), (1, 0, 0), 0.0185, 0.0035, 14, 4, 'M_Loco_Black')
    # central nut / yoke body (the "screw box") with the tommy bar handle
    lathe([(-0.07, 0.0), (-0.07, 0.040), (-0.045, 0.062), (0.045, 0.062), (0.07, 0.040), (0.07, 0.0)], P3(0, 0, zc + 0.02), (1, 0, 0), 24, 'M_Loco_Steel')
    cyl(P3(0, -0.15, zc + 0.02 + 0.0), P3(0, 0.15, zc + 0.02), 0.010, 0.010, 8, 'M_Loco_Steel')                 # tommy bar
    sph(P3(0, 0.155, zc + 0.02), 0.020, 'M_Loco_Steel')
    sph(P3(0, -0.155, zc + 0.02), 0.020, 'M_Loco_Steel')
    # ---- three-link safety chain pairs hanging from each hook's lug (slack) and the dummy hook beneath
    for sy in (-1, 1):
        pts = [P3(-GAP / 2 + 0.03, sy * 0.30, HZ - 0.06)]
        for k in range(1, 8):
            t = k / 8.0
            pts.append(P3(-GAP / 2 + 0.03 + (GAP - 0.06) * t, sy * 0.30, HZ - 0.06 - 0.20 * math.sin(math.pi * t)))
        pts.append(P3(GAP / 2 - 0.03, sy * 0.30, HZ - 0.06))
        for a, b in zip(pts[:-1], pts[1:]):
            link((a + b) / 2, (b - a), 0.075, 0.034, 0.0075, 'M_Loco_Steel')
    # ---- buffers' facing heads already exist on the vehicles; add the "buffer shank" collars + grease cups
    for sgn in (1, -1):
        for sy in (-1, 1):
            cyl(P3(sgn * GAP / 2, sy * BY, BZ + 0.12), P3(sgn * GAP / 2, sy * BY, BZ + 0.15), 0.014, 0.014, 8, 'M_Loco_Brass')


def hoses():
    part('Coupling_Hoses')
    # per side: vacuum brake hose (left y<0) and steam heating hose (right y>0); each hose is two half-hoses hanging from a
    # standpipe on each vehicle, meeting in a clamped coupling in the middle with the characteristic sag.
    for (yc, mat_body, col_name) in ((-0.42, 'M_Loco_Rubber', 'vac'), (0.42, 'M_Loco_Rubber', 'steam')):
        zst = 1.14
        for sgn in (1, -1):
            xs = sgn * (GAP / 2 - 0.02)
            # standpipe
            tube([P3(xs, yc, 0.86), P3(xs, yc, zst - 0.06), P3(xs - sgn * 0.0 - sgn * 0.0, yc, zst)], 0.026, 10, 'M_Loco_Steel')
            ring(P3(xs, yc, 0.90), (0, 0, 1), 0.030, 0.008, 14, 4, 'M_Loco_Black')
            # half hose out and down to the mid-point, with sag
            pts = [P3(xs, yc, zst)]
            for k in range(1, 9):
                t = k / 8.0
                pts.append(P3(xs - sgn * (GAP / 2 - 0.02) * t * 0.98, yc, zst - 0.34 * math.sin(math.pi * t * 0.62) - 0.02 * t))
            tube(pts, 0.033, 12, mat_body, caps=False)
            # hose bands
            for k in (2, 4, 6):
                sph(pts[k], 0.036, 'M_Loco_Steel')
            # coupling head (brass for the steam hose, black for the vacuum one)
            head = pts[-1]
            m = 'M_Loco_Brass' if col_name == 'steam' else 'M_Loco_Black'
            cyl(head - P3(-sgn * 0.0, 0, 0), head + P3(-sgn * 0.075, 0, -0.01), 0.044, 0.050, 16, m)
            ring(head + P3(-sgn * 0.035, 0, -0.005), (1, 0, 0), 0.050, 0.008, 16, 4, 'M_Loco_Steel')
        # hand wheel / clamp nut on the joint
        ring(P3(0, yc, 0.80), (1, 0, 0), 0.046, 0.010, 16, 5, 'M_Loco_Steel')
    # electric lighting jumper cable (thin cable with plug heads) on the right
    for sgn in (1, -1):
        xs = sgn * (GAP / 2 - 0.02)
        pts = [P3(xs, 0.62, 1.10)] + [P3(xs - sgn * (GAP / 2) * (k / 7.0), 0.62, 1.10 - 0.14 * math.sin(math.pi * (k / 7.0) * 0.6)) for k in range(1, 8)]
        tube(pts, 0.014, 8, 'M_Loco_Black', caps=False)
        cyl(pts[-1], pts[-1] + P3(-sgn * 0.05, 0, 0), 0.022, 0.022, 10, 'M_Loco_Steel')


def gangway():
    """rubber concertina that encloses both cars' end frames. car-origin z: frame -0.64 .. 2.45  => rail frame +1.08."""
    part('Coupling_Gangway')
    W = 2.30
    ZF, ZT = 0.30, 3.62
    L = 0.50
    nfold = 8
    bm_ = CUR.bm
    mi = CUR.mi('M_Loco_Rubber')
    rr = (ZT - ZF) * 0.30
    def loop(x, gr):
        hw_ = W / 2 + gr
        pts = [bm_.verts.new((x, -hw_, ZF - gr)), bm_.verts.new((x, hw_, ZF - gr)), bm_.verts.new((x, hw_, ZT - rr + gr * 0.4))]
        for k in range(1, 8):
            a_ = math.pi * k / 8
            pts.append(bm_.verts.new((x, hw_ * math.cos(a_), ZT - rr + gr * 0.4 + rr * math.sin(a_))))
        pts.append(bm_.verts.new((x, -hw_, ZT - rr + gr * 0.4)))
        return pts
    for fi in range(nfold * 2):
        x0 = -L / 2 + L * fi / (nfold * 2)
        x1 = -L / 2 + L * (fi + 1) / (nfold * 2)
        A = loop(x0, 0.0 if fi % 2 == 0 else 0.06)
        B = loop(x1, 0.06 if fi % 2 == 0 else 0.0)
        n = len(A)
        for i in range(n):
            j = (i + 1) % n
            _face([A[i], A[j], B[j], B[i]], mi, True)
    # steel retaining bands at both ends
    for sgn in (1, -1):
        xf = sgn * (L / 2 + 0.012)
        fr = [(-W / 2 - 0.09, ZF - 0.09), (W / 2 + 0.09, ZF - 0.09), (W / 2 + 0.09, ZT + 0.03), (-W / 2 - 0.09, ZT + 0.03)]
        hole = [(-W / 2 - 0.02, ZF - 0.03), (W / 2 + 0.02, ZF - 0.03), (W / 2 + 0.02, ZT - 0.01), (-W / 2 - 0.02, ZT - 0.01)]
        prism(fr, P3(xf, 0, 0), (0, 1, 0), (0, 0, 1), 0.024, 'M_Loco_Black', holes=[hole])
        for k in range(10):
            rivet(P3(xf + sgn * 0.014, -W / 2 - 0.055, ZF + 0.32 * k), (sgn, 0, 0), 0.014, 0.011, 'M_Loco_Steel')
            rivet(P3(xf + sgn * 0.014, W / 2 + 0.055, ZF + 0.32 * k), (sgn, 0, 0), 0.014, 0.011, 'M_Loco_Steel')


def gangway_engine():
    """Connector between Car 1 and the TENDER: local origin = Car 1's outer end-frame face, +x toward the tender.
    Length 1.16 m (to the tender's rear tank plate).  Tapers from the car frame (2.30 x 3.32) down to a steel adapter plate
    bolted onto the tender (1.44 x 1.42) between the rear ladder and the lamp irons."""
    part('Coupling_GangwayEngine')
    L = 1.16
    nfold = 10
    bm_ = CUR.bm
    mi = CUR.mi('M_Loco_Rubber')
    def dims(t):
        w = 2.30 + (1.44 - 2.30) * t
        zf = 0.30 + (1.34 - 0.30) * t
        zt = 3.62 + (2.76 - 3.62) * t
        return w, zf, zt
    def loop(x, t, gr):
        w, zf, zt = dims(t)
        hw_ = w / 2 + gr
        rr = (zt - zf) * 0.28
        pts = [bm_.verts.new((x, -hw_, zf - gr)), bm_.verts.new((x, hw_, zf - gr)), bm_.verts.new((x, hw_, zt - rr + gr * 0.4))]
        for k in range(1, 8):
            a_ = math.pi * k / 8
            pts.append(bm_.verts.new((x, hw_ * math.cos(a_), zt - rr + gr * 0.4 + rr * math.sin(a_))))
        pts.append(bm_.verts.new((x, -hw_, zt - rr + gr * 0.4)))
        return pts
    for fi in range(nfold * 2):
        t0 = fi / (nfold * 2.0)
        t1 = (fi + 1) / (nfold * 2.0)
        A = loop(L * t0, t0, 0.0 if fi % 2 == 0 else 0.055)
        B = loop(L * t1, t1, 0.055 if fi % 2 == 0 else 0.0)
        n = len(A)
        for i in range(n):
            j = (i + 1) % n
            _face([A[i], A[j], B[j], B[i]], mi, True)
    # steel retaining band at the car end (same size as the car's proud frame opening)
    for (xf, t, sg) in ((0.012, 0.0, -1), (L - 0.012, 1.0, 1)):
        w, zf, zt = dims(t)
        fr = [(-w / 2 - 0.09, zf - 0.09), (w / 2 + 0.09, zf - 0.09), (w / 2 + 0.09, zt + 0.03), (-w / 2 - 0.09, zt + 0.03)]
        hole = [(-w / 2 - 0.02, zf - 0.03), (w / 2 + 0.02, zf - 0.03), (w / 2 + 0.02, zt - 0.01), (-w / 2 - 0.02, zt - 0.01)]
        prism(fr, P3(xf, 0, 0), (0, 1, 0), (0, 0, 1), 0.030, 'M_Loco_Black', holes=[hole])
        for k in range(9):
            zz = zf + (zt - zf) * k / 8.0
            rivet(P3(xf + sg * 0.018, -w / 2 - 0.055, zz), (sg, 0, 0), 0.014, 0.011, 'M_Loco_Steel')
            rivet(P3(xf + sg * 0.018, w / 2 + 0.055, zz), (sg, 0, 0), 0.014, 0.011, 'M_Loco_Steel')
    # adapter plate fixed to the tender's rear tank plate: a broad steel frame with a bolted flange and a cream border
    w, zf, zt = dims(1.0)
    pl = [(-0.80, 1.27), (0.80, 1.27), (0.80, 2.83), (-0.80, 2.83)]
    ph = [(-w / 2 - 0.02, zf - 0.03), (w / 2 + 0.02, zf - 0.03), (w / 2 + 0.02, zt - 0.01), (-w / 2 - 0.02, zt - 0.01)]
    prism(pl, P3(L + 0.020, 0, 0), (0, 1, 0), (0, 0, 1), 0.030, 'M_Loco_Black', holes=[ph])
    for k in range(10):
        a = 2 * math.pi * k / 10
        for (yy, zz) in ((-0.74 + 1.48 * (k / 9.0), 1.31), (-0.74 + 1.48 * (k / 9.0), 2.79)):
            rivet(P3(L + 0.040, yy, zz), (1, 0, 0), 0.016, 0.012, 'M_Loco_Steel')
    for zz in np_range(1.40, 2.75, 0.28):
        rivet(P3(L + 0.040, -0.76, zz), (1, 0, 0), 0.016, 0.012, 'M_Loco_Steel')
        rivet(P3(L + 0.040, 0.76, zz), (1, 0, 0), 0.016, 0.012, 'M_Loco_Steel')
    # tension chains hanging from the top corners so the bellows does not sag (short links)
    for sy in (-1, 1):
        pts = [P3(0.02, sy * 1.10, 3.30), P3(0.35, sy * 1.00, 3.20), P3(0.75, sy * 0.86, 3.05), P3(L, sy * 0.80, 2.80)]
        tube(pts, 0.009, 6, 'M_Loco_Steel')


screw_coupling()
hoses()
gangway()
gangway_engine()
place('Coupling_Screw', (0, 0, 0), 0)
place('Coupling_Hoses', (0, 0, 0), 0)
place('Coupling_Gangway', (0, 0, 0), 0)
place('Coupling_GangwayEngine', (0, 0, 0), 0)
print('FACES', stats())

if MODE == 'preview':
    # two simple buffer beams so the set can be judged in context
    part('Dummy_Beams')
    for sgn in (1, -1):
        box(P3(sgn * (GAP / 2 + 0.06), 0, 1.0), (0.12, 2.42, 0.58), 'M_Loco_Paint')
        box(P3(sgn * (GAP / 2 + 1.1), 0, 1.6), (2.0, 2.9, 2.6), 'M_Loco_Paint')
        for sy in (-1, 1):
            cyl(P3(sgn * GAP / 2, sy * BY, BZ), P3(sgn * (GAP / 2 - 0.22), sy * BY, BZ), 0.098, 0.098, 20, 'M_Loco_Steel')
            lathe([(0, 0), (0, 0.17), (0.04, 0.17), (0.055, 0.0)], P3(sgn * (GAP / 2 - 0.22), sy * BY, BZ), (-sgn, 0, 0), 24, 'M_Loco_Tyre')
    place('Dummy_Beams', (0, 0, 0), 0)
    build_scene(None)
    setup_world()
    shot(os.path.join(EVID, 'coupling-v3-3q.png'), (2.4, -3.6, 1.7), (0, 0, 1.0), 40)
    shot(os.path.join(EVID, 'coupling-v3-low.png'), (0.3, -2.6, 0.6), (0, 0, 0.95), 45)

if MODE == 'export':
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    for name in ('Coupling_Screw', 'Coupling_Hoses', 'Coupling_Gangway', 'Coupling_GangwayEngine'):
        me = mesh_for(PARTS[name], scale=100.0)
        ob = bpy.data.objects.new('EX_' + name, me)
        bpy.context.scene.collection.objects.link(ob)
        bpy.ops.object.select_all(action='DESELECT')
        ob.select_set(True)
        bpy.context.view_layer.objects.active = ob
        path = os.path.join(OUTD, 'SM_' + name + '.fbx')
        bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={'MESH'}, apply_unit_scale=True,
                                 apply_scale_options='FBX_SCALE_ALL', axis_forward='-Y', axis_up='Z',
                                 mesh_smooth_type='FACE', path_mode='COPY', embed_textures=False, use_mesh_modifiers=False)
        print('EXPORT', name, len(me.polygons), os.path.getsize(path) // 1024)
        bpy.data.objects.remove(ob)
