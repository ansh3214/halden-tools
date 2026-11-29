import os
D = r'D:\Unreal engine\Game\tools\loco'
p = os.path.join(D, 'make_van.py')
s = open(p, encoding='utf8').read()

# ---------------------------------------------------------------- variants
s = s.replace("""    'strong':  dict(doors=[10.5], dw=2.2, windows=[3.2, 5.0, 16.0, 17.8], louvres=[], num='3'),
}""", """    'strong':  dict(doors=[10.5], dw=2.2, windows=[3.2, 5.0, 16.0, 17.8], louvres=[], num='3'),
    # passenger-type cars (hinged vestibule doors near both ends, no big sliding doors except the armoury)
    'sleeper': dict(doors=[], dw=0, windows=[3.55 + 1.52 * k for k in range(10)], louvres=[], num='6',
                    ww=0.30, wz=(2.40, 3.40), curtains=True, bars=False, sidedoors=[1.45, LEN - 1.45]),
    'armoury': dict(doors=[10.5], dw=1.7, windows=[4.4, 6.6, 14.4, 16.6], louvres=[2.7, 18.3], num='5',
                    ww=0.19, wz=(3.02, 3.46), curtains=False, bars=True, sidedoors=[1.45, LEN - 1.45]),
    'staff':   dict(doors=[], dw=0, windows=[3.7 + 1.95 * k for k in range(8)], louvres=[], num='4',
                    ww=0.42, wz=(2.45, 3.40), curtains=True, bars=False, sidedoors=[1.45, LEN - 1.45]),
}
WDEF = dict(ww=0.30, wz=(2.62, 3.42), curtains=False, bars=True, sidedoors=[])""")

# ---------------------------------------------------------------- window holes use the variant's size
s = s.replace("""        for wx_ in cfg['windows']:
            holes.append([(wx_ - 0.30, 2.62), (wx_ + 0.30, 2.62), (wx_ + 0.30, 3.42), (wx_ - 0.30, 3.42)])""",
"""        W_ = dict(WDEF); W_.update({k: cfg[k] for k in cfg if k in WDEF})
        for wx_ in cfg['windows']:
            holes.append([(wx_ - W_['ww'], W_['wz'][0]), (wx_ + W_['ww'], W_['wz'][0]), (wx_ + W_['ww'], W_['wz'][1]), (wx_ - W_['ww'], W_['wz'][1])])""")
s = s.replace("""        for wx_ in cfg['windows']:
            barred_window(wx_, s)""", """        for wx_ in cfg['windows']:
            barred_window(wx_, s, W_)
        for sx_ in W_['sidedoors']:
            side_door(sx_, s)""")

# ---------------------------------------------------------------- window function with options
a = s.index("def barred_window(wx_, s):")
b = s.index("def end_wall(ex, sg, v):")
new_w = '''def barred_window(wx_, s, W):
    z0, z1 = W['wz']
    x0, x1 = wx_ - W['ww'], wx_ + W['ww']
    fr = [(x0 - 0.045, z0 - 0.045), (x1 + 0.045, z0 - 0.045), (x1 + 0.045, z1 + 0.045), (x0 - 0.045, z1 + 0.045)]
    ho = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
    prism(fr, P3(0, s * (HY + 0.045), 0), (1, 0, 0), (0, 0, 1), 0.026, 'M_Loco_Brass', holes=[ho])
    box(P3(wx_, s * (HY - 0.01), (z0 + z1) / 2), (x1 - x0 + 0.02, 0.006, z1 - z0 + 0.02), 'M_Loco_Glass')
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


'''
s = s[:a] + new_w + s[b:]

# ---------------------------------------------------------------- interiors
s = s.replace("    if v == 'strong':\n        # workshop table", """    if v == 'sleeper':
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
        # workshop table""")
open(p, 'w', encoding='utf8').write(s)
print('patched', 'side_door' in s, 'sleeper' in s)
