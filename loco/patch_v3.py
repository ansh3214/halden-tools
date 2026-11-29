import re, os
D = r'D:\Unreal engine\Game\tools\loco'


def rd(n):
    return open(os.path.join(D, n), encoding='utf8').read()


def wr(n, s):
    open(os.path.join(D, n), 'w', encoding='utf8').write(s)


# ---------------- wheels.py : crank pin lengths + thicker rods
w = rd('wheels.py')
w = w.replace("def wheel(R, ys, nspoke, crank_r=0.0, crank_ph=0.0, cw=False, seg=96, big=True, label=''):",
              "def wheel(R, ys, nspoke, crank_r=0.0, crank_ph=0.0, cw=False, seg=96, big=True, label='', pin_end=0.335):")
a = w.index("        cyl(P3(cx, y0 + ys * 0.20, cz), P3(cx, y0 + ys * 0.355, cz), 0.047, 0.047, 20, 'M_Loco_Steel')")
b = w.index("        # spoke root pads near the pin")
new = (
    "        cyl(P3(cx, y0 + ys * 0.20, cz), P3(cx, y0 + ys * pin_end, cz), 0.047, 0.047, 20, 'M_Loco_Steel')\n"
    "        if pin_end > 0.40:\n"
    "            cyl(P3(cx, y0 + ys * 0.292, cz), P3(cx, y0 + ys * 0.322, cz), 0.064, 0.064, 22, 'M_Loco_Steel')\n"
    "        cyl(P3(cx, y0 + ys * (pin_end - 0.032), cz), P3(cx, y0 + ys * pin_end, cz), 0.070, 0.070, 22, 'M_Loco_Steel')\n"
    "        ring(P3(cx, y0 + ys * pin_end, cz), AX, 0.050, 0.010, 20, 5, 'M_Loco_Steel')\n"
    "        ring(P3(cx, y0 + ys * 0.20, cz), AX, 0.058, 0.014, 20, 6, 'M_Loco_Steel')\n"
)
w = w[:a] + new + w[b:]
w = w.replace("def wheelset(R, nspoke, big, crank_r=0.0, cw=True, name='Wheelset', ph_r=0.0, ph_l=math.pi / 2, axle_r=0.10):",
              "def wheelset(R, nspoke, big, crank_r=0.0, cw=True, name='Wheelset', ph_r=0.0, ph_l=math.pi / 2, axle_r=0.10, pin_end=0.335):")
w = w.replace("wheel(R, 1, nspoke, crank_r, ph_r, cw, 96, big, 'R')", "wheel(R, 1, nspoke, crank_r, ph_r, cw, 96, big, 'R', pin_end)")
w = w.replace("wheel(R, -1, nspoke, crank_r, ph_l, cw, 96, big, 'L')", "wheel(R, -1, nspoke, crank_r, ph_l, cw, 96, big, 'L', pin_end)")
w = w.replace("h0, h1 = r0 * 0.66, r1 * 0.74", "h0, h1 = r0 * 0.70, r1 * 0.80")
wr('wheels.py', w)

# ---------------- front.py
f = rd('front.py')
f = f.replace("CYL_Y = Y_W + 0.30", "CYL_Y = Y_W + 0.38")
wr('front.py', f)

# ---------------- body.py : chimney shorter + brass cap, cab steps
b = rd('body.py')
b = b.replace("    lathe(prof, P3(cx, 0, z0 - 0.04), (0, 0, 1), 56, 'M_Loco_Black')\n    # liner",
              "    prof = [((t * 0.66 if t > 0.1 else t), r) for t, r in prof]\n    lathe(prof, P3(cx, 0, z0 - 0.04), (0, 0, 1), 56, 'M_Loco_Black')\n    # liner")
b = b.replace("lathe([(0.855, 0.135), (0.868, 0.150), (0.87, 0.0)], P3(cx, 0, z0 - 0.04), (0, 0, 1), 40, 'M_Loco_Coal')",
              "lathe([(0.565, 0.135), (0.574, 0.150), (0.575, 0.0)], P3(cx, 0, z0 - 0.04), (0, 0, 1), 40, 'M_Loco_Coal')")
b = b.replace("    ring(P3(cx, 0, z0 + 0.04), (0, 0, 1), 0.325, 0.01, 40, 6, 'M_Loco_Steel')",
              "    ring(P3(cx, 0, z0 + 0.04), (0, 0, 1), 0.325, 0.01, 40, 6, 'M_Loco_Steel')\n    ring(P3(cx, 0, z0 + 0.50), (0, 0, 1), 0.176, 0.012, 40, 6, 'M_Loco_Brass')")
old_steps = ("        box(P3(xr0 + 0.07, s * (ym + 0.15), 0.90), (0.03, 0.30, 1.10), 'M_Loco_Black')\n"
             "        box(P3(xr0 + 0.53, s * (ym + 0.15), 0.90), (0.03, 0.30, 1.10), 'M_Loco_Black')")
new_steps = ("        tube([P3(xr0 + 0.08, s * (ym + 0.30), 1.30), P3(xr0 + 0.08, s * (ym + 0.30), 0.35)], 0.012, 6, 'M_Loco_Brass')\n"
             "        tube([P3(xr0 + 0.08, s * (ym + 0.30), 1.30), P3(xr0 + 0.08, s * (ym + 0.02), 1.52)], 0.012, 6, 'M_Loco_Brass')\n"
             "        box(P3(xr0 + 0.30, s * (ym + 0.16), 0.30), (0.46, 0.30, 0.020), 'M_Loco_Steel')")
b = b.replace(old_steps, new_steps)
wr('body.py', b)

# ---------------- tender.py : front board lower, fire irons inside, rear rails
t = rd('tender.py')
t = t.replace("box(P3(T_X1 - 0.10, 0, T_ZT + 0.75), (0.05, 2 * T_HW - 0.1, 1.55), 'M_Loco_Paint')",
              "box(P3(T_X1 - 0.10, 0, T_ZT + 0.33), (0.05, 2 * T_HW - 0.1, 0.66), 'M_Loco_Paint')")
a = t.index("    for k, yy in enumerate((0.94, -0.96, 0.78)):")
b2 = t.index("    # water filler hatch")
t = t[:a] + ("    for k, yy in enumerate((0.70, -0.20, -1.00)):\n"
             "        cyl(P3(T_X0 + 1.2, yy, T_ZT + 0.50), P3(T_X0 + 3.0, yy - 0.03 * k, T_ZT + 0.62 + 0.02 * k), 0.016, 0.016, 8, 'M_Loco_Steel')\n"
             "    box(P3(T_X0 + 3.05, 0.70, T_ZT + 0.62), (0.26, 0.18, 0.014), 'M_Loco_Steel')\n\n") + t[b2:]
a = t.index("        tube([P3(T_X0 - 0.05, s * 1.05, T_ZB)")
b2 = t.index("        box(P3(T_X0 - 0.075, s * 0.92, 2.22)")
t = t[:a] + ("        tube(rounded_path([P3(T_X0 - 0.06, s * 1.00, T_ZB + 0.15), P3(T_X0 - 0.09, s * 1.00, T_ZT + 0.32), "
             "P3(T_X0 - 0.09, s * 1.19, T_ZT + 0.32), P3(T_X0 - 0.06, s * 1.19, T_ZB + 0.15)], 0.06, 4), 0.014, 8, 'M_Loco_Brass')\n") + t[b2:]
wr('tender.py', t)

# ---------------- build_loco.py
bl = rd('build_loco.py')
bl = bl.replace("wheelset(RD, 14, True, CRANK, True, 'Loco_Drive_Wheelset', PH_R, PH_R + math.pi / 2, 0.115)",
                "wheelset(RD, 14, True, CRANK, True, 'Loco_Drive_Wheelset', PH_R, PH_R + math.pi / 2, 0.115, 0.335)\n"
                "wheelset(RD, 14, True, CRANK, True, 'Loco_Drive_Wheelset_M', PH_R, PH_R + math.pi / 2, 0.115, 0.455)")
bl = bl.replace("rod(RODL, 0.145, 0.095, 0.052, name='Rod_Main')", "rod(RODL, 0.165, 0.105, 0.058, name='Rod_Main', bore0=0.052, bore1=0.040)")
bl = bl.replace("rod(RODL, 0.125, 0.125, 0.045, name='Rod_Coup', bore0=0.050, bore1=0.050)", "rod(RODL, 0.140, 0.140, 0.050, name='Rod_Coup', bore0=0.052, bore1=0.052)")
a = bl.index("for ax in XD:\n    place('Loco_Drive_Wheelset'")
c = bl.index("print('FACES'")
place_block = '''for i, ax in enumerate(XD):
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
    th = math.asin(-CRANK * math.sin(ph) / RODL)
    ex_ = px + RODL * math.cos(th)
    place('Crosshead', (ex_, s * Y_MAIN, RD), 0, 'xh')
    place('Rod_Main', (px, s * Y_MAIN, pz), -math.degrees(math.atan2(RD - pz, ex_ - px)), 'mr')
    for a_ in (0, 1):
        axr = XD[2 - a_]
        place('Rod_Coup', (axr + CRANK * math.cos(ph), s * Y_COUP, RD + CRANK * math.sin(ph)), 0.0, 'cr%d' % a_)

'''
bl = bl[:a] + place_block + bl[c:]
wr('build_loco.py', bl)
print('patched')
