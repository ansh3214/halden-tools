"""Mail / baggage / strongroom van EXTERIOR (headless Blender) - same envelope, buffers and materials as the dining car.

blender -b --factory-startup --python tools/loco/make_van.py -- preview|export [variant ...]
variants: baggage (Car 1), mail (Car 2), strong (Car 3).

Built in RAIL coordinates (z = 0 at rail head, x along the car 0..21 m between the end walls, y across), and exported
with a z shift of -1.08 and x unchanged, so the FBX origin matches SM_Car_Exterior_V2 (car-local z = rail z - 1.08).
Parts: Van_<variant> (exterior shell, roof, doors, hardware, end frames, buffer beams), Van_<variant>_Int (hollow interior seen
through the barred windows: floor, walls, ceiling, lamp fixtures, props).
"""
import sys, math, os
HERE = r'D:\Unreal engine\Game\tools\loco'
for f in ('loco_lib.py', 'wheels.py', 'body.py', 'front.py', 'preview.py'):
    exec(open(os.path.join(HERE, f), encoding='utf8').read())

args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ['preview']
MODE = args[0]
SFX = next((a[4:] for a in args if a.startswith('sfx=')), '')
VARS = [a for a in args[1:] if not a.startswith('sfx=')] or ['baggage', 'mail', 'strong']
EVID = r'D:\Unreal engine\Game\production\qa\evidence'
OUTD = r'D:\Unreal engine\Game\assets\models\loco'

LEN = 21.0
ZB = 0.435                    # underside of the side wall (rail coords)
HY = 2.19                     # outer half width of the side wall
ZE = 3.905                    # eave height (top of side wall)


def roof_z(y):
    return 4.72 - 0.17 * y * y


# per variant: sliding-door x positions (centres), window x positions, window kind, number
VAR = {
    'baggage': dict(doors=[5.2, 15.8], dw=3.1, windows=[], louvres=[2.2, 10.5, 18.8], num='1'),
    'mail':    dict(doors=[5.0, 16.0], dw=2.5, windows=[9.0, 10.6, 12.2], louvres=[1.9, 19.1], num='2'),
    'strong':  dict(doors=[10.5], dw=2.2, windows=[3.2, 5.0, 16.0, 17.8], louvres=[], num='3'),
    # passenger-type cars (hinged vestibule doors near both ends, no big sliding doors except the armoury)
    'sleeper': dict(doors=[], dw=0, windows=[3.55 + 1.52 * k for k in range(10)], louvres=[], num='6',
                    ww=0.30, wz=(2.40, 3.40), curtains=True, bars=False, sidedoors=[1.45, LEN - 1.45]),
    'armoury': dict(doors=[10.5], dw=1.7, windows=[4.4, 6.6, 14.4, 16.6], louvres=[2.7, 18.3], num='5',
                    ww=0.19, wz=(3.02, 3.46), curtains=False, bars=True, sidedoors=[1.45, LEN - 1.45]),
    'staff':   dict(doors=[], dw=0, windows=[3.7 + 1.95 * k for k in range(8)], louvres=[], num='4',
                    ww=0.42, wz=(2.45, 3.40), curtains=True, bars=False, sidedoors=[1.45, LEN - 1.45]),
    'dining':  dict(doors=[], dw=0, windows=[3.15 + 2.1 * k for k in range(8)], louvres=[], num='7',
                    ww=0.65, wz=(2.03, 3.13), curtains=False, bars=False, sidedoors=[1.25, LEN - 1.25], hole=True, sash=True,
                    dining=True, open_end=True, tail=True, noplate=True,
                    pil=[4.2 + 2.1 * k for k in range(7)] + [2.05, LEN - 2.05],
                    beads=((1.88, 'M_Loco_Brass', 0.016), (3.80, 'M_Loco_Brass', 0.016), (3.855, 'M_Loco_Cream', 0.008), (3.50, 'M_Loco_Cream', 0.008))),
}
WDEF = dict(ww=0.30, wz=(2.62, 3.42), curtains=False, bars=True, sidedoors=[], hole=False, sash=False)


def body(v):
    cfg = VAR[v]
    part('Van_' + v)
    # ---------------------------------------------------------------- side walls with window holes
    for s in (1, -1):
        outline = [(0.06, ZB), (LEN - 0.06, ZB), (LEN - 0.06, ZE), (0.06, ZE)]
        holes = []
        W_ = dict(WDEF); W_.update({k: cfg[k] for k in cfg if k in WDEF})
        for wx_ in cfg['windows']:
            holes.append([(wx_ - W_['ww'], W_['wz'][0]), (wx_ + W_['ww'], W_['wz'][0]), (wx_ + W_['ww'], W_['wz'][1]), (wx_ - W_['ww'], W_['wz'][1])])
        prism(outline, P3(0, s * HY, 0), (1, 0, 0), (0, 0, 1), 0.07, 'M_Loco_Paint', holes=holes)
        # skirt (lower body valance), black, with cream bead lines
        box(P3(LEN / 2, s * (HY + 0.012), ZB + 0.11), (LEN - 0.14, 0.02, 0.22), 'M_Loco_Black')
        for zz in (ZB + 0.26, ZB + 0.30):
            box(P3(LEN / 2, s * (HY + 0.018), zz), (LEN - 0.20, 0.006, 0.012), 'M_Loco_Cream')
        # waist bead and eave bead (brass + cream)
        for zz, m_, t in (cfg.get('beads') or ((1.95, 'M_Loco_Brass', 0.016), (3.80, 'M_Loco_Brass', 0.016), (3.855, 'M_Loco_Cream', 0.008), (2.45, 'M_Loco_Cream', 0.010))):
            box(P3(LEN / 2, s * (HY + 0.020), zz), (LEN - 0.22, 0.012, t), m_)
        # vertical panel strips at 1.75 m pitch (pilasters) with rivet columns
        PIL = cfg.get('pil') or np_range(1.0, LEN - 0.8, 1.75)
        for x in PIL:
            box(P3(x, s * (HY + 0.020), (ZB + ZE) / 2), (0.085, 0.014, ZE - ZB - 0.10), 'M_Loco_Paint')
            rivet_line(P3(x - 0.032, s * (HY + 0.030), ZB + 0.30), P3(x - 0.032, s * (HY + 0.030), ZE - 0.12), (0, s, 0), 0.17, 0.0075, 0.006, 'M_Loco_Steel')
            rivet_line(P3(x + 0.032, s * (HY + 0.030), ZB + 0.30), P3(x + 0.032, s * (HY + 0.030), ZE - 0.12), (0, s, 0), 0.17, 0.0075, 0.006, 'M_Loco_Steel')
            x += 1.75
        # horizontal rivet rows on skirt top and eave
        rivet_line(P3(0.3, s * (HY + 0.016), ZB + 0.19), P3(LEN - 0.3, s * (HY + 0.016), ZB + 0.19), (0, s, 0), 0.12, 0.009, 0.007, 'M_Loco_Steel')
        # rain gutter rail on the eave (rolled bead)
        tube([P3(0.1, s * (HY + 0.06), ZE + 0.02), P3(LEN - 0.1, s * (HY + 0.06), ZE + 0.02)], 0.026, 10, 'M_Loco_Black')
        for gx in np_range(0.9, LEN - 0.5, 1.8):
            box(P3(gx, s * (HY + 0.03), ZE - 0.005), (0.05, 0.07, 0.04), 'M_Loco_Black')
        # ---- sliding doors
        for dx in cfg['doors']:
            sliding_door(dx, s, cfg['dw'], v)
        # ---- louvre ventilation panels
        for lx in cfg['louvres']:
            louvre(lx, s)
        # ---- windows (barred) frame / bars / glass
        for wx_ in cfg['windows']:
            barred_window(wx_, s, W_)
        for sx_ in W_['sidedoors']:
            side_door(sx_, s)
        if cfg.get('dining'):
            dining_side(s)
        # ---- steps (stirrups) below each door and grab rails
        for dx in cfg['doors']:
            for sx in (-cfg['dw'] / 2 + 0.25, cfg['dw'] / 2 - 0.25):
                tube([P3(dx + sx, s * (HY + 0.04), 2.00), P3(dx + sx, s * (HY + 0.30), 1.55), P3(dx + sx, s * (HY + 0.30), 0.30)], 0.016, 8, 'M_Loco_Black')
                for k in range(3):
                    zz = 0.42 + 0.50 * k
                    box(P3(dx + sx, s * (HY + 0.28), zz), (0.34, 0.20, 0.020), 'M_Loco_Steel')
                box(P3(dx + sx, s * (HY + 0.38), 0.30), (0.04, 0.04, 0.60), 'M_Loco_Black')
            tube([P3(dx - cfg['dw'] / 2 - 0.06, s * (HY + 0.07), 2.95), P3(dx - cfg['dw'] / 2 - 0.06, s * (HY + 0.07), 1.30)], 0.014, 8, 'M_Loco_Brass')
            tube([P3(dx + cfg['dw'] / 2 + 0.06, s * (HY + 0.07), 2.95), P3(dx + cfg['dw'] / 2 + 0.06, s * (HY + 0.07), 1.30)], 0.014, 8, 'M_Loco_Brass')
        # ---- number plate + label frames + lamp irons
        px = (2.35 if s > 0 else LEN - 2.35) if cfg.get('sidedoors') else (0.9 if s > 0 else LEN - 0.9)
        if not cfg.get('noplate'):
          lathe([(-0.008, 0.0), (-0.008, 0.20), (0.006, 0.20), (0.006, 0.0)], P3(px, s * (HY + 0.034), 3.25), (0, s, 0), 36, 'M_Loco_Brass', oval=(1.0, 0.74))
          box(P3(px, s * (HY + 0.040), 3.25), (0.20, 0.004, 0.12), 'M_Loco_Black')
          for k in range(10):
              a = 2 * math.pi * k / 10
              rivet(P3(px + 0.185 * math.cos(a), s * (HY + 0.044), 3.25 + 0.14 * math.sin(a)), (0, s, 0), 0.007, 0.005, 'M_Loco_Steel')
        # label holder frames beside the doors
        for dx in cfg['doors']:
            fr = [(-0.15, -0.10), (0.15, -0.10), (0.15, 0.10), (-0.15, 0.10)]
            ho = [(-0.13, -0.08), (0.13, -0.08), (0.13, 0.08), (-0.13, 0.08)]
            prism(fr, P3(dx + cfg['dw'] / 2 + 0.55, s * (HY + 0.045), 2.55), (1, 0, 0), (0, 0, 1), 0.006, 'M_Loco_Brass', holes=[ho])
    # ---------------------------------------------------------------- end walls, frames, doors, handrails
    for ex, sg in ((0.0, -1), (LEN, 1)):
        end_wall(ex, sg, v)
    # ---------------------------------------------------------------- roof
    roof(v)
    # ---------------------------------------------------------------- buffer beams and couplings (rail-height coords; faces at x = 0 / LEN)
    # buffer_beam(front, x_face): front=True means the beam looks toward +x
    buffer_beam(True, LEN, 0.91 + 0.13, 2.42, 0.58)
    buffer_beam(False, 0.0, 0.91 + 0.13, 2.42, 0.58)
    return CUR


def sliding_door(dx, s, dw, v):
    """big sliding door: leaf on top rail, bottom guide, vertical stiffeners, brass handle + hasp, hanger rollers."""
    zb, zt = 0.52, 3.00
    x0, x1 = dx - dw / 2, dx + dw / 2
    y = s * (HY + 0.075)
    leaf = [(x0, zb), (x1, zb), (x1, zt), (x0, zt)]
    prism(leaf, P3(0, y, 0), (1, 0, 0), (0, 0, 1), 0.050, 'M_Loco_Paint')
    # raised framing: outer ring, mid rail, stiles
    inner = [(x0 + 0.10, zb + 0.10), (x1 - 0.10, zb + 0.10), (x1 - 0.10, zt - 0.10), (x0 + 0.10, zt - 0.10)]
    outer = [(x0 + 0.04, zb + 0.04), (x1 - 0.04, zb + 0.04), (x1 - 0.04, zt - 0.04), (x0 + 0.04, zt - 0.04)]
    prism(outer, P3(0, y + s * 0.030, 0), (1, 0, 0), (0, 0, 1), 0.012, 'M_Loco_Black', holes=[inner])
    for zz in (zb + (zt - zb) * 0.38, zb + (zt - zb) * 0.72):
        box(P3(dx, y + s * 0.034, zz), (dw - 0.16, 0.012, 0.075), 'M_Loco_Black')
    for fx in (x0 + dw * 0.33, x0 + dw * 0.66):
        box(P3(fx, y + s * 0.034, (zb + zt) / 2), (0.075, 0.012, zt - zb - 0.16), 'M_Loco_Black')
    # cream border pin-line
    ob = [(x0 + 0.13, zb + 0.13), (x1 - 0.13, zb + 0.13), (x1 - 0.13, zt - 0.13), (x0 + 0.13, zt - 0.13)]
    ih = [(x0 + 0.137, zb + 0.137), (x1 - 0.137, zb + 0.137), (x1 - 0.137, zt - 0.137), (x0 + 0.137, zt - 0.137)]
    prism(ob, P3(0, y + s * 0.038, 0), (1, 0, 0), (0, 0, 1), 0.004, 'M_Loco_Cream', holes=[ih])
    rivet_line(P3(x0 + 0.07, y + s * 0.04, zb + 0.07), P3(x1 - 0.07, y + s * 0.04, zb + 0.07), (0, s, 0), 0.13, 0.010, 0.008, 'M_Loco_Steel')
    rivet_line(P3(x0 + 0.07, y + s * 0.04, zt - 0.07), P3(x1 - 0.07, y + s * 0.04, zt - 0.07), (0, s, 0), 0.13, 0.010, 0.008, 'M_Loco_Steel')
    # top rail with hangers + roller wheels, bottom guide and floor stop
    box(P3(dx, s * (HY + 0.12), zt + 0.10), (dw * 2.0 + 0.3, 0.05, 0.06), 'M_Loco_Steel')
    for hx in (x0 + 0.28, x1 - 0.28):
        box(P3(hx, s * (HY + 0.095), zt + 0.04), (0.05, 0.06, 0.14), 'M_Loco_Steel')
        lathe([(-0.02, 0.0), (-0.02, 0.060), (0.02, 0.060), (0.02, 0.0)], P3(hx, s * (HY + 0.12), zt + 0.135), (0, 1, 0), 18, 'M_Loco_Black')
    box(P3(dx, s * (HY + 0.07), zb - 0.04), (dw * 2.0 + 0.3, 0.03, 0.03), 'M_Loco_Steel')
    # door handle (brass pull), lock plate, hasp & padlock
    hx = x1 - 0.30
    tube([P3(hx, y + s * 0.040, 1.50), P3(hx, y + s * 0.11, 1.55), P3(hx, y + s * 0.11, 1.95), P3(hx, y + s * 0.040, 2.00)], 0.016, 8, 'M_Loco_Brass')
    box(P3(hx, y + s * 0.040, 1.25), (0.14, 0.012, 0.26), 'M_Loco_Brass')
    box(P3(hx + 0.12, y + s * 0.044, 1.28), (0.12, 0.006, 0.36), 'M_Loco_Steel')
    ring(P3(hx + 0.12, y + s * 0.056, 1.14), (0, s, 0), 0.030, 0.008, 14, 4, 'M_Loco_Steel')
    box(P3(hx + 0.12, y + s * 0.075, 1.05), (0.05, 0.03, 0.07), 'M_Loco_Brass')
    # door-end seal strips and stops on the wall
    for xx in (x0 - 0.04, x1 + 0.04):
        box(P3(xx, s * (HY + 0.045), (zb + zt) / 2), (0.05, 0.025, zt - zb), 'M_Loco_Black')


def louvre(lx, s):
    """ventilation grille: framed panel with angled slats"""
    x0, x1, z0, z1 = lx - 0.55, lx + 0.55, 2.35, 3.35
    fr = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
    ho = [(x0 + 0.06, z0 + 0.06), (x1 - 0.06, z0 + 0.06), (x1 - 0.06, z1 - 0.06), (x0 + 0.06, z1 - 0.06)]
    prism(fr, P3(0, s * (HY + 0.05), 0), (1, 0, 0), (0, 0, 1), 0.020, 'M_Loco_Black', holes=[ho])
    box(P3(lx, s * (HY + 0.02), (z0 + z1) / 2), (1.06, 0.01, 0.94), 'M_Loco_Black')
    for k in range(10):
        zz = z0 + 0.12 + 0.085 * k
        box(P3(lx, s * (HY + 0.065), zz), (1.0, 0.040, 0.012), 'M_Loco_Steel', rot=Matrix.Rotation(-s * 0.55, 3, 'X'))


def barred_window(wx_, s, W):
    z0, z1 = W['wz']
    x0, x1 = wx_ - W['ww'], wx_ + W['ww']
    fr = [(x0 - 0.045, z0 - 0.045), (x1 + 0.045, z0 - 0.045), (x1 + 0.045, z1 + 0.045), (x0 - 0.045, z1 + 0.045)]
    ho = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
    prism(fr, P3(0, s * (HY + 0.045), 0), (1, 0, 0), (0, 0, 1), 0.026, 'M_Loco_Brass', holes=[ho])
    if not W.get('hole'):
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
    if W['bars']:
        nb = max(3, int((x1 - x0) / 0.12))
        for k in range(nb):
            bx = x0 + 0.05 + (x1 - x0 - 0.10) * k / (nb - 1)
            cyl(P3(bx, s * (HY + 0.07), z0 - 0.02), P3(bx, s * (HY + 0.07), z1 + 0.02), 0.011, 0.011, 8, 'M_Loco_Black')
        for zz in np_range(z0 + 0.27, z1 - 0.1, 0.26):
            cyl(P3(x0 - 0.01, s * (HY + 0.07), zz), P3(x1 + 0.01, s * (HY + 0.07), zz), 0.009, 0.009, 8, 'M_Loco_Black')
    if W['curtains']:
        # drawn cream curtains: a wavy pleated sheet either side + pelmet and rail inside the glass
        for side in (-1, 1):
            cx0 = wx_ + side * (x1 - x0) * 0.23
            for k in range(6):
                xx = cx0 + side * 0.02 * math.sin(k * 1.7) + (k - 2.5) * (x1 - x0) * 0.075 * 0.9 * side * (-1 if side < 0 else 1) * 0
                box(P3(cx0 + (k - 2.5) * (x1 - x0) * 0.062, s * (HY - 0.045 - 0.012 * (k % 2)), (z0 + z1) / 2 + 0.03), ((x1 - x0) * 0.060, 0.012, z1 - z0 - 0.12), 'M_Loco_Cream')
        box(P3(wx_, s * (HY - 0.04), z1 - 0.045), (x1 - x0 + 0.02, 0.05, 0.06), 'M_Loco_Wood')
    # sill + drip rail
    box(P3(wx_, s * (HY + 0.08), z0 - 0.06), (x1 - x0 + 0.20, 0.07, 0.025), 'M_Loco_Brass')
    box(P3(wx_, s * (HY + 0.07), z1 + 0.07), (x1 - x0 + 0.18, 0.06, 0.02), 'M_Loco_Brass')


def side_door(dx, s):
    """hinged vestibule/side door as on the passenger car: raised frame, panelled leaf, drop window, brass handle,
    hinges, key escutcheon, grab rails and a stirrup step."""
    w = 0.52
    zb, zt = 0.62, 3.20
    y = s * (HY + 0.060)
    prism([(dx - w - 0.06, zb - 0.05), (dx + w + 0.06, zb - 0.05), (dx + w + 0.06, zt + 0.05), (dx - w - 0.06, zt + 0.05)], P3(0, y, 0), (1, 0, 0), (0, 0, 1), 0.026,
          'M_Loco_Black', holes=[[(dx - w, zb), (dx + w, zb), (dx + w, zt), (dx - w, zt)]])
    prism([(dx - w, zb), (dx + w, zb), (dx + w, zt), (dx - w, zt)], P3(0, y + s * 0.004, 0), (1, 0, 0), (0, 0, 1), 0.040, 'M_Loco_Paint',
          holes=[[(dx - 0.30, 2.05), (dx + 0.30, 2.05), (dx + 0.30, 2.85), (dx - 0.30, 2.85)]])
    prism([(dx - 0.34, 2.01), (dx + 0.34, 2.01), (dx + 0.34, 2.89), (dx - 0.34, 2.89)], P3(0, y + s * 0.026, 0), (1, 0, 0), (0, 0, 1), 0.010, 'M_Loco_Brass',
          holes=[[(dx - 0.30, 2.05), (dx + 0.30, 2.05), (dx + 0.30, 2.85), (dx - 0.30, 2.85)]])
    box(P3(dx, y + s * 0.006, 2.45), (0.60, 0.006, 0.80), 'M_Loco_Glass')
    # lower panel mouldings (two raised panels) and cream pin-line
    for (z0_, z1_) in ((0.78, 1.50), (1.58, 1.92)):
        ob = [(dx - w + 0.10, z0_), (dx + w - 0.10, z0_), (dx + w - 0.10, z1_), (dx - w + 0.10, z1_)]
        ih = [(dx - w + 0.125, z0_ + 0.025), (dx + w - 0.125, z0_ + 0.025), (dx + w - 0.125, z1_ - 0.025), (dx - w + 0.125, z1_ - 0.025)]
        prism(ob, P3(0, y + s * 0.026, 0), (1, 0, 0), (0, 0, 1), 0.012, 'M_Loco_Black', holes=[ih])
    # handle + lock
    hx = dx + w - 0.11
    tube([P3(hx, y + s * 0.030, 1.52), P3(hx, y + s * 0.095, 1.55), P3(hx, y + s * 0.095, 1.84), P3(hx, y + s * 0.030, 1.87)], 0.016, 8, 'M_Loco_Brass')
    box(P3(hx, y + s * 0.030, 1.22), (0.07, 0.008, 0.20), 'M_Loco_Brass')
    # hinges on the opposite edge
    for zz in (0.95, 1.9, 2.85):
        box(P3(dx - w + 0.03, y + s * 0.030, zz), (0.07, 0.012, 0.16), 'M_Loco_Steel')
        cyl(P3(dx - w + 0.03, y + s * 0.036, zz - 0.08), P3(dx - w + 0.03, y + s * 0.036, zz + 0.08), 0.010, 0.010, 8, 'M_Loco_Steel')
    # grab rails each side + step
    for sx in (-1, 1):
        tube([P3(dx + sx * (w + 0.13), s * (HY + 0.07), 3.05), P3(dx + sx * (w + 0.13), s * (HY + 0.07), 1.25)], 0.014, 8, 'M_Loco_Brass')
    for k in range(3):
        box(P3(dx, s * (HY + 0.26), 0.42 + 0.50 * k), (0.52, 0.22, 0.022), 'M_Loco_Steel')
    for sx in (-1, 1):
        tube([P3(dx + sx * 0.22, s * (HY + 0.04), 1.50), P3(dx + sx * 0.22, s * (HY + 0.28), 1.20), P3(dx + sx * 0.22, s * (HY + 0.28), 0.32)], 0.013, 8, 'M_Loco_Black')


def lettering(text, cx, y, z, size, side, mat='M_Loco_Brass', depth=0.006):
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


def end_wall(ex, sg, v):
    """end wall plane at x=ex (sg=-1 rear / +1 front): wall slab with doorway, proud steel frame (matches the passenger car frame),
    end door with window, handrails, lamp irons, steps, ladder."""
    th = 0.07
    cfg_ = VAR[v]
    OPEN = cfg_.get('open_end', False)
    # the wall rises to the UNDERSIDE of the arched roof, so no sliver of the interior is visible between roof and end wall
    wall = [(-HY, ZB), (HY, ZB)] + [(y_, roof_z(y_) - 0.03) for y_ in [HY - 2 * HY * i / 24.0 for i in range(25)]]
    door = [(-0.66, 1.08), (0.66, 1.08), (0.66, 3.46), (-0.66, 3.46)] if OPEN else [(-0.60, 0.62), (0.60, 0.62), (0.60, 2.78), (-0.60, 2.78)]
    prism(wall, P3(ex, 0, 0), (0, 1, 0), (0, 0, 1), th, 'M_Loco_Paint', holes=[door])
    # proud steel door frame (the car-end frame the gangway bellows seals to)
    ofr = [(-1.04, 0.44), (1.04, 0.44), (1.04, 3.53), (-1.04, 3.53)]
    ifr = [(-0.72, 1.04), (0.72, 1.04), (0.72, 3.46), (-0.72, 3.46)] if OPEN else [(-0.72, 0.62), (0.72, 0.62), (0.72, 3.30), (-0.72, 3.30)]
    prism(ofr, P3(ex + sg * 0.14, 0, 0), (0, 1, 0), (0, 0, 1), 0.28, 'M_Loco_Black', holes=[ifr])
    for k in range(9):
        zz = 0.60 + 0.34 * k
        rivet(P3(ex + sg * 0.285, -0.88, zz), (sg, 0, 0), 0.013, 0.010, 'M_Loco_Steel')
        rivet(P3(ex + sg * 0.285, 0.88, zz), (sg, 0, 0), 0.013, 0.010, 'M_Loco_Steel')
    if not OPEN:
        # end door leaf (closed) with window, brass handle, kick plate
        leaf = [(-0.60, 0.62), (0.60, 0.62), (0.60, 2.78), (-0.60, 2.78)]
        prism(leaf, P3(ex + sg * 0.02, 0, 0), (0, 1, 0), (0, 0, 1), 0.045, 'M_Loco_Paint', holes=[[(-0.28, 1.75), (0.28, 1.75), (0.28, 2.55), (-0.28, 2.55)]])
        prism([(-0.32, 1.71), (0.32, 1.71), (0.32, 2.59), (-0.32, 2.59)], P3(ex + sg * 0.05, 0, 0), (0, 1, 0), (0, 0, 1), 0.012, 'M_Loco_Brass',
              holes=[[(-0.28, 1.75), (0.28, 1.75), (0.28, 2.55), (-0.28, 2.55)]])
        box(P3(ex + sg * 0.035, 0, 2.15), (0.006, 0.57, 0.81), 'M_Loco_Glass')
        box(P3(ex + sg * 0.052, 0, 0.82), (0.012, 1.10, 0.38), 'M_Loco_Steel')
        tube([P3(ex + sg * 0.05, 0.42, 1.36), P3(ex + sg * 0.12, 0.42, 1.38), P3(ex + sg * 0.12, 0.42, 1.72), P3(ex + sg * 0.05, 0.42, 1.74)], 0.016, 8, 'M_Loco_Brass')
    # drip/step: vestibule floor plate and the two end handrails at the frame edges
    box(P3(ex + sg * 0.19, 0, 1.06 if OPEN else 0.60), (0.30, 1.78, 0.05), 'M_Loco_Steel')
    for s in (1, -1):
        tube([P3(ex + sg * 0.34, s * 1.10, 0.62), P3(ex + sg * 0.34, s * 1.10, 3.45)], 0.018, 8, 'M_Loco_Brass')
        for zz in (0.75, 1.8, 2.9, 3.40):
            box(P3(ex + sg * 0.24, s * 1.10, zz), (0.20, 0.04, 0.04), 'M_Loco_Brass')
        # stirrup steps on the corners
        for k in range(2):
            box(P3(ex + sg * 0.20, s * 1.50, 0.30 + 0.30 * k), (0.34, 0.26, 0.022), 'M_Loco_Steel')
        tube([P3(ex + sg * 0.30, s * 1.50, 0.15), P3(ex + sg * 0.30, s * 1.50, 1.05)], 0.014, 8, 'M_Loco_Brass')
        # end lamp iron (tail lamp bracket)
        box(P3(ex + sg * 0.09, s * 1.55, 2.25), (0.07, 0.07, 0.12), 'M_Loco_Black')
        oil_lamp(P3(ex + sg * 0.10, s * 1.55, 2.31), (sg, 0, 0), 1.0, 'M_Loco_Fire' if (cfg_.get('tail') and sg < 0) else 'M_Loco_Glass')
    if cfg_.get('tail') and sg < 0:
        # rear safety gate across the vestibule (brass rails + balusters) and the tail board
        for zz in (1.30, 1.76):
            tube([P3(ex - 0.40, -1.02, zz), P3(ex - 0.40, 1.02, zz)], 0.016, 8, 'M_Loco_Brass')
        for yy in (-1.02, -0.51, 0.0, 0.51, 1.02):
            tube([P3(ex - 0.40, yy, 1.06), P3(ex - 0.40, yy, 1.82)], 0.013, 8, 'M_Loco_Brass')
        for yy in (-1.02, 1.02):
            sph(P3(ex - 0.40, yy, 1.84), 0.030, 'M_Loco_Brass')
        box(P3(ex - 0.43, 0, 2.62), (0.03, 0.90, 0.34), 'M_Loco_Black')
        lettering('HALDEN', ex - 0.455, 0.0, 2.62, 0.17, 1) if False else None
    # brake-wheel column on one end only
    if sg > 0:
        cyl(P3(ex + 0.42, -1.55, 0.80), P3(ex + 0.42, -1.55, 2.25), 0.020, 0.020, 10, 'M_Loco_Steel')
        ring(P3(ex + 0.42, -1.55, 2.28), (0, 0, 1), 0.17, 0.014, 28, 5, 'M_Loco_Black')
        for k in range(4):
            a = k * math.pi / 2 + 0.4
            cyl(P3(ex + 0.42, -1.55, 2.28), P3(ex + 0.42 + 0.17 * math.cos(a), -1.55 + 0.17 * math.sin(a), 2.28), 0.008, 0.008, 6, 'M_Loco_Black')
    # roof ladder on the rear-left corner of the front end (story: roof ladder at every vestibule)
    if sg > 0:
        for dy in (1.34, 1.62):
            cyl(P3(ex + 0.12, dy, 0.80), P3(ex + 0.12, dy, 4.50), 0.015, 0.015, 8, 'M_Loco_Steel')
        for k in range(14):
            cyl(P3(ex + 0.12, 1.34, 0.95 + 0.27 * k), P3(ex + 0.12, 1.62, 0.95 + 0.27 * k), 0.011, 0.011, 8, 'M_Loco_Steel')
        for zz in (1.05, 2.4, 3.8):
            box(P3(ex + 0.06, 1.48, zz), (0.07, 0.34, 0.03), 'M_Loco_Black')


def roof(v):
    part('Van_' + v)
    nseg = 28
    ex0, ex1 = -0.10, LEN + 0.10
    bm_ = CUR.bm
    mi = CUR.mi('M_Loco_Black')
    mr = CUR.mi('M_Loco_Paint')
    rows_t, rows_b = [], []
    for i in range(nseg + 1):
        y = -2.30 + 4.60 * i / nseg
        z = roof_z(y)
        rows_t.append((bm_.verts.new((ex0, y, z + 0.022)), bm_.verts.new((ex1, y, z + 0.022))))
        rows_b.append((bm_.verts.new((ex0, y, z - 0.026)), bm_.verts.new((ex1, y, z - 0.026))))
    for i in range(nseg):
        _face([rows_t[i][0], rows_t[i][1], rows_t[i + 1][1], rows_t[i + 1][0]], mr, True)
        _face([rows_b[i][0], rows_b[i + 1][0], rows_b[i + 1][1], rows_b[i][1]], mr, True)
        _face([rows_t[i][0], rows_t[i + 1][0], rows_b[i + 1][0], rows_b[i][0]], mr, False)
        _face([rows_t[i][1], rows_b[i][1], rows_b[i + 1][1], rows_t[i + 1][1]], mr, False)
    for i in (0, nseg):
        _face([rows_t[i][0], rows_b[i][0], rows_b[i][1], rows_t[i][1]], mr, False)
    # rolled roof seams (ribs) every 1.15 m, and the black roof cloth strips between eave and ridge
    for x in np_range(0.5, LEN - 0.3, 1.15):
        pts = [P3(x, -2.27 + 4.54 * i / 24, roof_z(-2.27 + 4.54 * i / 24) + 0.032) for i in range(25)]
        tube(pts, 0.010, 5, 'M_Loco_Steel', caps=False)
    # torpedo ventilators + base flanges
    for x in np_range(2.2, LEN - 1.5, 3.1):
        for yy in (-0.0,):
            z0 = roof_z(yy)
            lathe([(0.0, 0.0), (0.0, 0.26), (0.03, 0.26), (0.05, 0.20), (0.10, 0.17), (0.55, 0.20), (0.90, 0.19), (1.08, 0.14), (1.18, 0.07), (1.22, 0.0)],
                  P3(x - 0.55, yy, z0 + 0.075), (1, 0, 0), 24, 'M_Loco_Black', smooth=True)
            lathe([(-0.02, 0.0), (-0.02, 0.30), (0.02, 0.30), (0.02, 0.0)], P3(x, yy, z0 + 0.03), (0, 0, 1), 26, 'M_Loco_Black')
            for k in range(2):
                tube([P3(x - 0.28 + 0.56 * k, yy - 0.16, z0 + 0.04), P3(x - 0.28 + 0.56 * k, yy - 0.04, z0 + 0.19)], 0.012, 6, 'M_Loco_Steel')
                tube([P3(x - 0.28 + 0.56 * k, yy + 0.16, z0 + 0.04), P3(x - 0.28 + 0.56 * k, yy + 0.04, z0 + 0.19)], 0.012, 6, 'M_Loco_Steel')
    # roof walkboard (two runs of slatted boards) with bearers
    for yy in (-0.58, 0.58):
        x = 1.0
        while x < LEN - 0.8:
            box(P3(x, yy, roof_z(yy) + 0.085), (0.075, 0.52, 0.020), 'M_Loco_Wood')
            x += 0.082
        for bx in np_range(1.0, LEN - 0.8, 2.0):
            box(P3(bx, yy, roof_z(yy) + 0.04), (0.05, 0.56, 0.06), 'M_Loco_Black')
    # roof lamp housings / hatch / antenna depending on the van
    if v == 'mail':
        hx = 14.0
        z0 = roof_z(0.0)
        box(P3(hx, 0.0, z0 + 0.10), (1.20, 1.00, 0.16), 'M_Loco_Black')
        box(P3(hx, 0.0, z0 + 0.19), (1.12, 0.92, 0.03), 'M_Loco_Paint')
        cyl(P3(hx - 0.58, -0.40, z0 + 0.20), P3(hx - 0.58, 0.40, z0 + 0.20), 0.020, 0.020, 8, 'M_Loco_Steel')
        tube([P3(hx + 0.50, 0.0, z0 + 0.20), P3(hx + 0.50, 0.0, z0 + 0.34), P3(hx + 0.30, 0.0, z0 + 0.40)], 0.012, 6, 'M_Loco_Brass')
        box(P3(hx, 0.0, z0 + 0.025), (1.34, 1.14, 0.03), 'M_Loco_Steel')
    if v == 'strong':
        z0 = roof_z(0.0)
        lathe([(0.0, 0.0), (0.0, 0.22), (0.05, 0.22), (0.30, 0.19), (0.38, 0.0)], P3(10.5, 0.0, z0 + 0.03), (0, 0, 1), 28, 'M_Loco_Black')   # lamp chimney
        ring(P3(10.5, 0.0, z0 + 0.20), (0, 0, 1), 0.205, 0.010, 28, 5, 'M_Loco_Brass')
        for k in range(3):
            box(P3(6.0 + 4.5 * k, 0.0, z0 + 0.065), (0.9, 0.5, 0.05), 'M_Loco_Black')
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
            box(P3(hx, 0.0, z0 + 0.185), (1.50, 0.70, 0.03), 'M_Loco_Glass')


# ---------------------------------------------------------------- interior seen through the windows
def interior(v):
    part('Van_%s_Int' % v)
    Y = 2.12
    zf, zc = 1.08, 3.65
    # floor, ceiling, long walls, end walls (inside faces)
    box(P3(LEN / 2, 0, zf - 0.03), (LEN - 0.3, 2 * Y, 0.05), 'M_Loco_Wood')
    for s in (1, -1):
        box(P3(LEN / 2, s * Y, (zf + zc) / 2), (LEN - 0.3, 0.04, zc - zf), 'M_Loco_Cream')
    for ex in (0.2, LEN - 0.2):
        box(P3(ex, 0, (zf + zc) / 2), (0.04, 2 * Y, zc - zf), 'M_Loco_Cream')
    box(P3(LEN / 2, 0, zc + 0.02), (LEN - 0.3, 2 * Y, 0.04), 'M_Loco_Cream')
    # ceiling lamps: brass fittings with an opal shade (warm emissive)
    lamps = [2.5, 6.5, 10.5, 14.5, 18.5]
    for x in lamps:
        cyl(P3(x, 0, zc), P3(x, 0, zc - 0.10), 0.018, 0.018, 8, 'M_Loco_Brass')
        lathe([(0.0, 0.0), (0.0, 0.07), (0.05, 0.12), (0.12, 0.17), (0.18, 0.17), (0.20, 0.12), (0.20, 0.0)], P3(x, 0, zc - 0.28), (0, 0, 1), 24, 'M_Loco_Fire')
    if v == 'baggage':
        rnd_ = random.Random(3)
        for k in range(26):
            x = rnd_.uniform(1.0, LEN - 1.0)
            y = rnd_.choice((-1, 1)) * rnd_.uniform(0.6, 1.9)
            w, d, h = rnd_.uniform(0.5, 1.1), rnd_.uniform(0.5, 0.9), rnd_.uniform(0.35, 0.9)
            box(P3(x, y, zf + h / 2), (w, d, h), 'M_Loco_Wood', rot=Matrix.Rotation(rnd_.uniform(-0.2, 0.2), 3, 'Z'))
            box(P3(x, y, zf + h + 0.012), (w + 0.02, d + 0.02, 0.024), 'M_Loco_Black', rot=Matrix.Rotation(rnd_.uniform(-0.2, 0.2), 3, 'Z'))
    if v == 'mail':
        for s in (1, -1):
            for k in range(14):                          # pigeon-hole sorting racks along both walls
                x = 1.5 + k * 1.28
                box(P3(x, s * (Y - 0.22), zf + 1.10), (1.1, 0.40, 2.0), 'M_Loco_Wood')
                for r in range(4):
                    for c in range(3):
                        box(P3(x - 0.33 + c * 0.33, s * (Y - 0.40), zf + 0.28 + 0.46 * r), (0.30, 0.02, 0.40), 'M_Loco_Black')
        box(P3(10.5, 0, zf + 0.55), (3.0, 0.9, 0.08), 'M_Loco_Wood')
    if v == 'sleeper':
        # corridor along the +y side, compartments (bunk + washbasin) on the -y side behind the curtained windows
        for k in range(9):
            x = 3.55 + 1.52 * (k + 0.5)
            box(P3(x, 0.30, zf + 0.55), (0.04, 3.6, 1.1), 'M_Loco_Wood')                              # partitions
        for k in range(10):
            x = 3.55 + 1.52 * k
            box(P3(x, -1.55, zf + 0.62), (1.10, 0.62, 0.20), 'M_Loco_Cream')                          # lower berth mattress
            box(P3(x, -1.65, zf + 1.55), (1.10, 0.58, 0.14), 'M_Loco_Cream')                          # upper berth
            box(P3(x - 0.45, -1.55, zf + 0.74), (0.22, 0.45, 0.07), 'M_Loco_Black')                   # pillow
    if v == 'armoury':
        for s_ in (1, -1):
            for k in range(8):
                x = 3.2 + 1.8 * k
                box(P3(x, s_ * (Y - 0.25), zf + 1.0), (1.5, 0.30, 1.9), 'M_Loco_Steel')
                for r in range(3):
                    cyl(P3(x - 0.62, s_ * (Y - 0.45), zf + 0.5 + 0.55 * r), P3(x + 0.62, s_ * (Y - 0.45), zf + 0.5 + 0.55 * r), 0.022, 0.022, 8, 'M_Loco_Black')
        box(P3(10.5, 0, zf + 0.45), (1.6, 0.9, 0.9), 'M_Loco_Wood')
    if v == 'staff':
        box(P3(9.5, -1.2, zf + 0.78), (1.6, 0.8, 0.05), 'M_Loco_Wood')                                 # Elias's desk
        for dx in (-0.7, 0.7):
            box(P3(9.5 + dx, -1.2, zf + 0.38), (0.05, 0.7, 0.76), 'M_Loco_Wood')
        lathe([(0.0, 0.0), (0.0, 0.05), (0.02, 0.07), (0.20, 0.04), (0.25, 0.0)], P3(9.1, -1.2, zf + 0.81), (0, 0, 1), 20, 'M_Loco_Brass')
        for k in range(4):
            box(P3(4.5 + 2.4 * k, 1.5, zf + 0.30), (0.9, 0.6, 0.6), 'M_Loco_Black')
            box(P3(4.5 + 2.4 * k, 1.5, zf + 0.62), (0.95, 0.65, 0.07), 'M_Loco_Cream')
    if v == 'strong':
        # workshop table with lamp, shelves, and the vault door at the far end
        box(P3(10.5, 0.2, zf + 0.78), (1.8, 0.9, 0.06), 'M_Loco_Wood')
        for dx in (-0.8, 0.8):
            for dy in (-0.35, 0.35):
                box(P3(10.5 + dx, 0.2 + dy, zf + 0.38), (0.06, 0.06, 0.76), 'M_Loco_Wood')
        lathe([(0.0, 0.0), (0.0, 0.05), (0.02, 0.07), (0.20, 0.04), (0.25, 0.0)], P3(10.0, 0.2, zf + 0.81), (0, 0, 1), 20, 'M_Loco_Brass')
        lathe([(0.0, 0.0), (0.0, 0.07), (0.08, 0.12), (0.12, 0.0)], P3(10.0, 0.2, zf + 1.06), (0, 0, 1), 20, 'M_Loco_Fire')
        for s in (1, -1):
            for r in range(4):
                box(P3(6.0, s * (Y - 0.2), zf + 0.5 + 0.55 * r), (2.0, 0.34, 0.04), 'M_Loco_Wood')
        box(P3(LEN - 1.2, 0, zf + 1.1), (0.30, 1.9, 2.1), 'M_Loco_Steel')
        ring(P3(LEN - 1.04, 0, zf + 1.1), (1, 0, 0), 0.34, 0.03, 28, 6, 'M_Loco_Black')
    return CUR


for v in VARS:
    body(v)
    place('Van_' + v, (0, 0, 0), 0)
    if v != 'dining':
        interior(v)
        place('Van_%s_Int' % v, (0, 0, 0), 0)
print('FACES', stats())

if MODE == 'preview':
    # place variants side by side for a quick look (spaced 26 m in y)
    PLACE.clear()
    for i, v in enumerate(VARS):
        place('Van_' + v, (0, i * 12.0, 0), 0)
        if v != 'dining':
            place('Van_%s_Int' % v, (0, i * 12.0, 0), 0)
    build_scene(None)
    setup_world()
    for i, v in enumerate(VARS):
        yc = i * 12.0
        shot(os.path.join(EVID, 'van-%s-3q.png' % v), (26.0, yc - 9.0, 5.6), (10.5, yc, 2.4), 38)
        shot(os.path.join(EVID, 'van-%s-side.png' % v), (10.5, yc - 22.0, 2.6), (10.5, yc, 2.4), 40)
        shot(os.path.join(EVID, 'van-%s-detail.png' % v), (7.2, yc - 6.2, 2.2), (6.0, yc, 2.2), 55)
        shot(os.path.join(EVID, 'van-%s-end.png' % v), (-7.5, yc - 3.6, 4.6), (0.0, yc, 3.4), 45)

if MODE == 'export':
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    os.makedirs(OUTD, exist_ok=True)
    for name in list(PARTS.keys()):
        me = mesh_for(PARTS[name], scale=100.0, shift=(0, 0, 0))
        # shift z by -1.08 m (x100 = -108 cm) so the origin matches SM_Car_Exterior_V2
        for vtx in me.vertices:
            vtx.co.z -= 108.0
        ob = bpy.data.objects.new('EX_' + name, me)
        bpy.context.scene.collection.objects.link(ob)
        bpy.ops.object.select_all(action='DESELECT')
        ob.select_set(True)
        bpy.context.view_layer.objects.active = ob
        path = os.path.join(OUTD, 'SM_' + name + SFX + '.fbx')
        bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={'MESH'}, apply_unit_scale=True,
                                 apply_scale_options='FBX_SCALE_ALL', axis_forward='-Y', axis_up='Z',
                                 mesh_smooth_type='FACE', path_mode='COPY', embed_textures=False, use_mesh_modifiers=False)
        print('EXPORT', name, len(me.polygons), os.path.getsize(path) // 1024)
        bpy.data.objects.remove(ob)
