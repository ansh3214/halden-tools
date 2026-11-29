import os
D = r'D:\Unreal engine\Game\tools\loco'


def rd(n): return open(os.path.join(D, n), encoding='utf8').read()
def wr(n, s): open(os.path.join(D, n), 'w', encoding='utf8').write(s)


def rep(s, old, new, count=1):
    assert old in s, 'MISSING: ' + old[:70]
    return s.replace(old, new, count)


# ======================================================================= front.py : red lens option
f = rd('front.py')
f = rep(f, "def oil_lamp(p, face=(1, 0, 0), s=1.0):", "def oil_lamp(p, face=(1, 0, 0), s=1.0, lens='M_Loco_Glass'):")
f = rep(f, "(0, 0, 0.026 * s), a, 20, 'M_Loco_Glass')" if False else "a * (0.095 * s), a, 20, 'M_Loco_Glass')", "a * (0.095 * s), a, 20, lens)")
wr('front.py', f)

# ======================================================================= make_van.py
s = rd('make_van.py')

# --- args / suffix
s = rep(s, "MODE = args[0]\nVARS = args[1:] or ['baggage', 'mail', 'strong']",
        "MODE = args[0]\nSFX = next((a[4:] for a in args if a.startswith('sfx=')), '')\nVARS = [a for a in args[1:] if not a.startswith('sfx=')] or ['baggage', 'mail', 'strong']")

# --- dining variant + window defaults
s = rep(s, "WDEF = dict(ww=0.30, wz=(2.62, 3.42), curtains=False, bars=True, sidedoors=[])",
        "WDEF = dict(ww=0.30, wz=(2.62, 3.42), curtains=False, bars=True, sidedoors=[], hole=False, sash=False)")
s = rep(s, "}\nWDEF = dict(", """    'dining':  dict(doors=[], dw=0, windows=[3.15 + 2.1 * k for k in range(8)], louvres=[], num='7',
                    ww=0.65, wz=(2.03, 3.13), curtains=False, bars=False, sidedoors=[1.25, LEN - 1.25], hole=True, sash=True,
                    dining=True, open_end=True, tail=True, noplate=True,
                    pil=[4.2 + 2.1 * k for k in range(7)] + [2.05, LEN - 2.05],
                    beads=((1.88, 'M_Loco_Brass', 0.016), (3.80, 'M_Loco_Brass', 0.016), (3.855, 'M_Loco_Cream', 0.008), (3.50, 'M_Loco_Cream', 0.008))),
}
WDEF = dict(""")

# --- pilaster positions + beads
s = rep(s, "        x = 1.0\n        while x < LEN - 0.8:\n            box(P3(x, s * (HY + 0.020)",
        "        PIL = cfg.get('pil') or np_range(1.0, LEN - 0.8, 1.75)\n        for x in PIL:\n            box(P3(x, s * (HY + 0.020)")
s = rep(s, "for zz, m_, t in ((1.95, 'M_Loco_Brass', 0.016), (3.80, 'M_Loco_Brass', 0.016), (3.855, 'M_Loco_Cream', 0.008), (2.45, 'M_Loco_Cream', 0.010)):",
        "for zz, m_, t in (cfg.get('beads') or ((1.95, 'M_Loco_Brass', 0.016), (3.80, 'M_Loco_Brass', 0.016), (3.855, 'M_Loco_Cream', 0.008), (2.45, 'M_Loco_Cream', 0.010))):")

# --- number plate placement
s = rep(s, "        px = 0.9 if s > 0 else LEN - 0.9\n        lathe(",
        "        px = (2.35 if s > 0 else LEN - 2.35) if cfg.get('sidedoors') else (0.9 if s > 0 else LEN - 0.9)\n        if not cfg.get('noplate'):\n          lathe(")
# indent the 3 plate statements that follow the lathe (box + rivet loop) under the same condition
a = s.index("          lathe([(-0.008, 0.0), (-0.008, 0.20), (0.006, 0.20), (0.006, 0.0)], P3(px, s * (HY + 0.034), 3.25)")
b = s.index("        # label holder frames beside the doors")
blk = s[a:b]
lines = blk.split('\n')
new_lines = [lines[0]]
for ln in lines[1:]:
    new_lines.append(('  ' + ln) if ln.strip() else ln)
s = s[:a] + '\n'.join(new_lines) + s[b:]

# --- dining side dressing hook (after side doors)
s = rep(s, "        for sx_ in W_['sidedoors']:\n            side_door(sx_, s)",
        "        for sx_ in W_['sidedoors']:\n            side_door(sx_, s)\n        if cfg.get('dining'):\n            dining_side(s)")

# --- window: optional see-through, sash details
s = rep(s, "    box(P3(wx_, s * (HY - 0.01), (z0 + z1) / 2), (x1 - x0 + 0.02, 0.006, z1 - z0 + 0.02), 'M_Loco_Glass')\n    if W['bars']:",
        """    if not W.get('hole'):
        box(P3(wx_, s * (HY - 0.01), (z0 + z1) / 2), (x1 - x0 + 0.02, 0.006, z1 - z0 + 0.02), 'M_Loco_Glass')
    if W.get('sash'):
        zm = z0 + (z1 - z0) * 0.62
        cyl(P3(x0 - 0.005, s * (HY + 0.035), zm), P3(x1 + 0.005, s * (HY + 0.035), zm), 0.013, 0.013, 10, 'M_Loco_Brass')
        for xx in (x0 + 0.02, x1 - 0.02):
            cyl(P3(xx, s * (HY + 0.035), z0), P3(xx, s * (HY + 0.035), z1), 0.009, 0.009, 8, 'M_Loco_Brass')
        for hx_ in (wx_ - 0.22, wx_ + 0.22):
            box(P3(hx_, s * (HY + 0.048), zm - 0.05), (0.09, 0.016, 0.022), 'M_Loco_Brass')
        vz0, vz1 = z1 + 0.09, z1 + 0.25
        prism([(x0, vz0), (x1, vz0), (x1, vz1), (x0, vz1)], P3(0, s * (HY + 0.04), 0), (1, 0, 0), (0, 0, 1), 0.016, 'M_Loco_Brass',
              holes=[[(x0 + 0.03, vz0 + 0.03), (x1 - 0.03, vz0 + 0.03), (x1 - 0.03, vz1 - 0.03), (x0 + 0.03, vz1 - 0.03)]])
        for k in range(5):
            box(P3(wx_, s * (HY + 0.04), vz0 + 0.04 + 0.03 * k), (x1 - x0 - 0.08, 0.014, 0.012), 'M_Loco_Black', rot=Matrix.Rotation(-s * 0.5, 3, 'X'))
    if W['bars']:""")

# --- lettering + dining dressing (inserted before end_wall)
s = rep(s, "def end_wall(ex, sg, v):", '''def lettering(text, cx, y, z, size, side, mat='M_Loco_Brass', depth=0.006):
    """real 3D gold lettering (Blender font -> mesh), reading left->right as seen from outside the car"""
    cu = bpy.data.curves.new('TXT', 'FONT')
    cu.body = text
    cu.size = size
    cu.extrude = depth / 2.0
    cu.align_x = 'CENTER'
    cu.align_y = 'CENTER'
    cu.space_character = 1.12
    ob = bpy.data.objects.new('TXT', cu)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    bpy.ops.object.convert(target='MESH')
    me = ob.data
    X = Vector((-1, 0, 0)) if side > 0 else Vector((1, 0, 0))
    Yv = Vector((0, 0, 1))
    M = Matrix((X, Yv, X.cross(Yv))).transposed()
    bm_ = CUR.bm
    mi = CUR.mi(mat)
    for p in me.polygons:
        vs = [bm_.verts.new(M @ me.vertices[i].co + Vector((cx, y, z))) for i in p.vertices]
        _face(vs, mi, False)
    bpy.data.objects.remove(ob)
    bpy.data.meshes.remove(me)


def dining_side(s):
    """dining-car livery: lined lower panel, gold lettering, numbered roundels"""
    zl0, zl1 = 0.94, 1.86
    x0, x1 = 2.15, LEN - 2.15
    for inset, wl, th in ((0.0, 0.016, 0.005), (0.055, 0.007, 0.004)):
        ob = [(x0 + inset, zl0 + inset), (x1 - inset, zl0 + inset), (x1 - inset, zl1 - inset), (x0 + inset, zl1 - inset)]
        ih = [(x0 + inset + wl, zl0 + inset + wl), (x1 - inset - wl, zl0 + inset + wl), (x1 - inset - wl, zl1 - inset - wl), (x0 + inset + wl, zl1 - inset - wl)]
        prism(ob, P3(0, s * (HY + 0.034), 0), (1, 0, 0), (0, 0, 1), th, 'M_Loco_Cream', holes=[ih])
    lettering('DINING CAR', LEN / 2, s * (HY + 0.036), 1.40, 0.32, s)
    lettering('HALDEN EXPRESS', LEN / 2, s * (HY + 0.030), 3.665, 0.19, s)
    for xx in (LEN / 2 - 3.4, LEN / 2 + 3.4):
        lathe([(-0.008, 0.0), (-0.008, 0.215), (0.006, 0.215), (0.006, 0.0)], P3(xx, s * (HY + 0.038), 1.40), (0, s, 0), 40, 'M_Loco_Brass')
        lathe([(0.006, 0.0), (0.006, 0.185), (0.012, 0.185), (0.012, 0.0)], P3(xx, s * (HY + 0.038), 1.40), (0, s, 0), 40, 'M_Loco_Black')
        lettering('7', xx, s * (HY + 0.052), 1.40, 0.24, s)
    # galley service hatch (small sliding shutter) beside the left door
    prism([(LEN - 3.7, 1.15), (LEN - 3.1, 1.15), (LEN - 3.1, 1.75), (LEN - 3.7, 1.75)], P3(0, s * (HY + 0.040), 0), (1, 0, 0), (0, 0, 1), 0.012, 'M_Loco_Black') if False else None


def end_wall(ex, sg, v):''')

# --- end wall: gable-filled top (roof gap) + open doorway for the dining car + tail gate
s = rep(s, "    wall = [(-HY, ZB), (HY, ZB), (HY, ZE), (-HY, ZE)]\n    door = [(-0.60, 0.62), (0.60, 0.62), (0.60, 2.78), (-0.60, 2.78)]",
        """    cfg_ = VAR[v]
    OPEN = cfg_.get('open_end', False)
    # the wall rises to the UNDERSIDE of the arched roof, so no sliver of the interior is visible between roof and end wall
    wall = [(-HY, ZB), (HY, ZB)] + [(y_, roof_z(y_) - 0.03) for y_ in [HY - 2 * HY * i / 24.0 for i in range(25)]]
    door = [(-0.66, 1.08), (0.66, 1.08), (0.66, 3.46), (-0.66, 3.46)] if OPEN else [(-0.60, 0.62), (0.60, 0.62), (0.60, 2.78), (-0.60, 2.78)]""")
s = rep(s, "    ifr = [(-0.72, 0.62), (0.72, 0.62), (0.72, 3.30), (-0.72, 3.30)]",
        "    ifr = [(-0.72, 1.04), (0.72, 1.04), (0.72, 3.46), (-0.72, 3.46)] if OPEN else [(-0.72, 0.62), (0.72, 0.62), (0.72, 3.30), (-0.72, 3.30)]")
a = s.index("    # end door leaf (closed) with window, brass handle, kick plate")
b = s.index("    # drip/step: vestibule floor plate")
blk = s[a:b]
s = s[:a] + "    if not OPEN:\n" + '\n'.join(('    ' + ln) if ln.strip() else ln for ln in blk.split('\n')) + s[b:]
s = rep(s, "    box(P3(ex + sg * 0.19, 0, 0.60), (0.30, 1.78, 0.05), 'M_Loco_Steel')", "    box(P3(ex + sg * 0.19, 0, 1.06 if OPEN else 0.60), (0.30, 1.78, 0.05), 'M_Loco_Steel')")
s = rep(s, "        oil_lamp(P3(ex + sg * 0.10, s * 1.55, 2.31), (sg, 0, 0), 1.0)",
        "        oil_lamp(P3(ex + sg * 0.10, s * 1.55, 2.31), (sg, 0, 0), 1.0, 'M_Loco_Fire' if (cfg_.get('tail') and sg < 0) else 'M_Loco_Glass')")
s = rep(s, "    # brake-wheel column on one end only",
        """    if cfg_.get('tail') and sg < 0:
        # rear safety gate across the vestibule (brass rails + balusters) and the tail board
        for zz in (1.30, 1.76):
            tube([P3(ex - 0.40, -1.02, zz), P3(ex - 0.40, 1.02, zz)], 0.016, 8, 'M_Loco_Brass')
        for yy in (-1.02, -0.51, 0.0, 0.51, 1.02):
            tube([P3(ex - 0.40, yy, 1.06), P3(ex - 0.40, yy, 1.82)], 0.013, 8, 'M_Loco_Brass')
        for yy in (-1.02, 1.02):
            sph(P3(ex - 0.40, yy, 1.84), 0.030, 'M_Loco_Brass')
        box(P3(ex - 0.43, 0, 2.62), (0.03, 0.90, 0.34), 'M_Loco_Black')
        lettering('HALDEN', ex - 0.455, 0.0, 2.62, 0.17, 1) if False else None
    # brake-wheel column on one end only""")

# --- roof: dining details
s = rep(s, "            box(P3(6.0 + 4.5 * k, 0.0, z0 + 0.065), (0.9, 0.5, 0.05), 'M_Loco_Black')",
        """            box(P3(6.0 + 4.5 * k, 0.0, z0 + 0.065), (0.9, 0.5, 0.05), 'M_Loco_Black')
    if v == 'dining':
        z0 = roof_z(0.0)
        # galley stove pipe with a spark-arrester cap and rain hood
        cyl(P3(LEN - 4.2, 0.0, z0 + 0.03), P3(LEN - 4.2, 0.0, z0 + 0.62), 0.085, 0.07, 16, 'M_Loco_Black')
        lathe([(0.0, 0.0), (0.0, 0.16), (0.10, 0.12), (0.20, 0.0)], P3(LEN - 4.2, 0.0, z0 + 0.60), (0, 0, 1), 20, 'M_Loco_Black')
        ring(P3(LEN - 4.2, 0.0, z0 + 0.05), (0, 0, 1), 0.12, 0.016, 20, 5, 'M_Loco_Steel')
        for k in range(3):
            tube([P3(LEN - 4.2 + 0.20 * math.cos(2.1 * k), 0.20 * math.sin(2.1 * k), z0 + 0.03), P3(LEN - 4.2 + 0.07 * math.cos(2.1 * k), 0.07 * math.sin(2.1 * k), z0 + 0.50)], 0.008, 5, 'M_Loco_Steel')
        # two low glazed skylight hatches over the dining room
        for hx in (7.2, 13.4):
            box(P3(hx, 0.0, z0 + 0.10), (1.60, 0.80, 0.16), 'M_Loco_Black')
            box(P3(hx, 0.0, z0 + 0.185), (1.50, 0.70, 0.03), 'M_Loco_Glass')""")

# --- main loop: no interior part for the dining car (the real interior already exists in the level)
s = rep(s, "for v in VARS:\n    body(v)\n    interior(v)\n    place('Van_' + v, (0, 0, 0), 0)\n    place('Van_%s_Int' % v, (0, 0, 0), 0)",
        "for v in VARS:\n    body(v)\n    place('Van_' + v, (0, 0, 0), 0)\n    if v != 'dining':\n        interior(v)\n        place('Van_%s_Int' % v, (0, 0, 0), 0)")
s = rep(s, "        place('Van_' + v, (0, i * 12.0, 0), 0)\n        place('Van_%s_Int' % v, (0, i * 12.0, 0), 0)",
        "        place('Van_' + v, (0, i * 12.0, 0), 0)\n        if v != 'dining':\n            place('Van_%s_Int' % v, (0, i * 12.0, 0), 0)")
s = rep(s, "        shot(os.path.join(EVID, 'van-%s-detail.png' % v), (7.2, yc - 6.2, 2.2), (6.0, yc, 2.2), 55)",
        "        shot(os.path.join(EVID, 'van-%s-detail.png' % v), (7.2, yc - 6.2, 2.2), (6.0, yc, 2.2), 55)\n        shot(os.path.join(EVID, 'van-%s-end.png' % v), (-7.5, yc - 3.6, 4.6), (0.0, yc, 3.4), 45)")
s = rep(s, "        path = os.path.join(OUTD, 'SM_' + name + '.fbx')", "        path = os.path.join(OUTD, 'SM_' + name + SFX + '.fbx')")
wr('make_van.py', s)
print('patched OK')
