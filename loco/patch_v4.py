import os, re
D = r'D:\Unreal engine\Game\tools\loco'
def rd(n): return open(os.path.join(D, n), encoding='utf8').read()
def wr(n, s): open(os.path.join(D, n), 'w', encoding='utf8').write(s)

# ------------------------------------------------------------------ front.py
f = rd('front.py')
f = f.replace("CYL_X0, CYL_X1 = 15.05, 16.35", "CYL_X0, CYL_X1 = 15.95, 17.10")
f = f.replace("RODL = 2.25               # main / coupling rod pin-to-pin length (axle spacing)\nXCROSS = XD[1] + RODL     # crosshead mean x  (13.90)",
              "RODL = 2.25               # coupling rod pin-to-pin length (axle spacing)\nRODM = 3.30               # main rod pin-to-pin length (middle driver -> crosshead)\nXCROSS = XD[1] + RODM     # crosshead mean x  (14.95), clear of the leading driver (13.9 + R .975)")
# sandpipes: ahead of the leading driver, behind the trailing driver
f = f.replace("tube([P3(XD[0] - 0.78, s * 0.84, 1.22), P3(XD[0] - 0.80, s * 0.80, 0.60), P3(XD[0] - 0.82, s * 0.775, 0.06)], 0.016, 8, 'M_Loco_Brass')",
              "tube([P3(XD[0] + 0.98, s * 0.90, 1.38), P3(XD[0] + 1.02, s * 0.86, 0.70), P3(XD[0] + 1.04, s * 0.775, 0.07)], 0.016, 8, 'M_Loco_Brass')")
f = f.replace("tube([P3(XD[2] + 0.80, s * 0.84, 1.22), P3(XD[2] + 0.82, s * 0.80, 0.60), P3(XD[2] + 0.84, s * 0.775, 0.06)], 0.016, 8, 'M_Loco_Brass')",
              "tube([P3(XD[2] - 0.98, s * 0.90, 1.38), P3(XD[2] - 1.02, s * 0.86, 0.70), P3(XD[2] - 1.04, s * 0.775, 0.07)], 0.016, 8, 'M_Loco_Brass')")
# brake blocks stay inside the wheel circle ring; the leading/trailing hangers keep clear of the sandpipes already
# valve gear: plane moved outboard, reach rod outside the running plate, no shaft through the wheel
a = f.index("def valve_gear():")
b = f.index("# ---------------------------------------------------------------- leading bogie")
vg = '''def valve_gear():
    part('Loco_Body')
    ax = XD[1]
    YG = Y_W + 0.58                          # gear plane, outboard of every rod and pin
    for s in (1, -1):
        y = s * YG
        cx, cz = ax + 0.16, RD + 0.10        # return crank on the outer end of the middle crank pin
        cyl(P3(ax, y - s * 0.02, RD + 0.0), P3(cx, y - s * 0.02, cz), 0.022, 0.022, 10, 'M_Loco_Steel')
        ring(P3(cx, y, cz), (0, 1, 0), 0.026, 0.011, 16, 4, 'M_Loco_Steel')
        # expansion link above and ahead of the axle
        link_c = P3(ax + 0.62, y, RD + 0.46)
        bar(P3(cx, y, cz), P3(link_c.x - 0.02, y, link_c.z - 0.235), 0.030, 0.016, 'M_Loco_Steel')              # eccentric rod
        for dy in (0.0, 0.034):
            lathe([(0.0, 0.215), (0.0, 0.275), (0.020, 0.275), (0.020, 0.215), (0.0, 0.215)], P3(link_c.x, y + s * dy, link_c.z), (0, s, 0), 24, 'M_Loco_Steel', a0=math.radians(-62), a1=math.radians(62))
        cyl(P3(link_c.x - 0.02, y - s * 0.015, link_c.z + 0.245), P3(link_c.x - 0.02, y + s * 0.05, link_c.z + 0.245), 0.020, 0.020, 10, 'M_Loco_Brass')   # die block
        cyl(P3(link_c.x, y - s * 0.02, link_c.z), P3(link_c.x, y + s * 0.07, link_c.z), 0.030, 0.030, 12, 'M_Loco_Black')                        # trunnion
        # radius rod forward to the union link
        cr = P3(XCROSS, y, RD)
        bar(P3(link_c.x - 0.02, y + s * 0.02, link_c.z + 0.245), P3(cr.x - 0.28, y + s * 0.02, RD + 0.43), 0.028, 0.016, 'M_Loco_Steel')
        # combination lever (crosshead -> union link) and valve rod to the steam chest spindle
        bar(P3(cr.x, y - s * 0.03, cr.z), P3(cr.x + 0.01, y - s * 0.03, RD + 0.50), 0.034, 0.016, 'M_Loco_Steel')
        bar(P3(cr.x - 0.28, y + s * 0.02, RD + 0.43), P3(cr.x + 0.01, y - s * 0.03, RD + 0.43), 0.024, 0.014, 'M_Loco_Steel')
        cyl(P3(cr.x + 0.01, y - s * 0.03, RD + 0.50), P3(CYL_X0 - 0.07, y - s * 0.05, RD + 0.265), 0.013, 0.013, 8, 'M_Loco_Steel')
        # reversing arm + reach rod outside the running plate, level with the cab
        cyl(P3(XD[0] + 0.45, s * 1.12, RD + 0.46), P3(XD[0] + 0.45, s * 1.30, RD + 0.46), 0.024, 0.024, 12, 'M_Loco_Steel')
        bar(P3(XD[0] + 0.45, s * 1.30, RD + 0.46), P3(XD[0] + 0.45, s * 1.30, RD + 0.80), 0.030, 0.016, 'M_Loco_Steel')
        tube([P3(XD[0] + 0.45, s * 1.30, RD + 0.80), P3(XD[2] - 0.2, s * 1.30, RD + 0.86), P3(XC0 + 0.8, s * 1.30, 2.05)], 0.015, 8, 'M_Loco_Steel')


'''
f = f[:a] + vg + f[b:]
wr('front.py', f)

# ------------------------------------------------------------------ build_loco.py
bl = rd('build_loco.py')
bl = bl.replace("wheelset(RD, 14, True, CRANK, True, 'Loco_Drive_Wheelset_M', PH_R, PH_R + math.pi / 2, 0.115, 0.455)",
                "wheelset(RD, 14, True, CRANK, True, 'Loco_Drive_Wheelset_M', PH_R, PH_R + math.pi / 2, 0.115, 0.52)")
bl = bl.replace("rod(RODL, 0.165, 0.105, 0.058, name='Rod_Main', bore0=0.052, bore1=0.040)", "rod(RODM, 0.165, 0.105, 0.058, name='Rod_Main', bore0=0.052, bore1=0.040)")
bl = bl.replace("cyl(P3(-0.10, 0, 0), P3(-0.40, 0, 0), 0.040, 0.040, 16, 'M_Loco_Steel')              # piston rod",
                "cyl(P3(0.10, 0, 0), P3(1.30, 0, 0), 0.040, 0.040, 16, 'M_Loco_Steel')               # piston rod (forward into the cylinder)")
bl = bl.replace("th = math.asin(-CRANK * math.sin(ph) / RODL)\n    ex_ = px + RODL * math.cos(th)", "th = math.asin(-CRANK * math.sin(ph) / RODM)\n    ex_ = px + RODM * math.cos(th)")
wr('build_loco.py', bl)
# wheel.py: main-rod pin collar spacing for the longer pin
w = rd('wheels.py')
w = w.replace("if pin_end > 0.40:\n            cyl(P3(cx, y0 + ys * 0.292, cz), P3(cx, y0 + ys * 0.322, cz), 0.064, 0.064, 22, 'M_Loco_Steel')",
              "if pin_end > 0.40:\n            cyl(P3(cx, y0 + ys * 0.292, cz), P3(cx, y0 + ys * 0.322, cz), 0.064, 0.064, 22, 'M_Loco_Steel')\n            cyl(P3(cx, y0 + ys * 0.40, cz), P3(cx, y0 + ys * 0.43, cz), 0.060, 0.060, 22, 'M_Loco_Steel')")
wr('wheels.py', w)
print('v4 patched')
