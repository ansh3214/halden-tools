import os, re
D = r'D:\Unreal engine\Game\tools\loco'
p = os.path.join(D, 'front.py')
s = open(p, encoding='utf8').read()
a = s.index("    # brake rigging: hanger, beams and blocks at each driver (rail-side)")
b = s.index("    # brake cylinder + pull rods")
new = '''    # brake rigging: a cast-iron shoe pressing on the tyre tread at the front and rear of every driving wheel (38 deg below the axle line),
    # a hanger up to the frame, and a brake beam joining the left and right shoes under the frame.
    for ax in XD:
        for s in (1, -1):
            yy = s * Y_W
            for sg in (1, -1):
                ang = math.radians(38.0)
                rx, rz = sg * math.cos(ang), -math.sin(ang)             # outward radial direction in (x, z)
                rc = RD + 0.0                                            # tread radius
                cx_, cz_ = ax + (rc + 0.058) * rx, RD + (rc + 0.058) * rz
                beta = math.radians(128.0) * sg                          # local Z -> radial
                R3 = Matrix.Rotation(beta, 3, 'Y')
                box(P3(cx_, yy, cz_), (0.30, 0.14, 0.078), 'M_Loco_Black', rot=R3)                                  # shoe body (cast iron)
                box(P3(cx_ - 0.036 * rx, yy, cz_ - 0.036 * rz), (0.28, 0.13, 0.014), 'M_Loco_Steel', rot=R3)          # worn friction face against the tread
                for kk in (-1, 1):                                       # key slots / bolts on the shoe back
                    bx_ = cx_ + 0.075 * rx + kk * 0.09 * (-rz) * -1 * 0
                    rivet(P3(cx_ + 0.046 * rx + kk * 0.085 * (-rz) * sg * -1, yy + s * 0.075, cz_ + 0.046 * rz + kk * 0.085 * rx * sg), (0, s, 0), 0.012, 0.010, 'M_Loco_Steel')
                # shoe head (lug) and hanger rod up to a pivot on the frame
                px_, pz_ = ax + sg * 0.72, 1.22
                tube([P3(cx_ + 0.062 * rx, yy + s * 0.060, cz_ + 0.062 * rz), P3(px_, yy + s * 0.060, pz_)], 0.014, 8, 'M_Loco_Steel')
                cyl(P3(px_, yy + s * 0.035, pz_), P3(px_, yy + s * 0.095, pz_), 0.026, 0.026, 12, 'M_Loco_Black')
                cyl(P3(cx_ + 0.062 * rx, yy + s * 0.035, cz_ + 0.062 * rz), P3(cx_ + 0.062 * rx, yy + s * 0.085, cz_ + 0.062 * rz), 0.018, 0.018, 10, 'M_Loco_Steel')
            # brake beam: runs across the frame under the axle between the two shoes (y), once per axle on the inside
            if s == 1:
                for sg in (1, -1):
                    bx_ = ax + sg * (RD * math.cos(math.radians(38.0)) + 0.17)
                    bz_ = RD - (RD * math.sin(math.radians(38.0))) - 0.08
                    box(P3(bx_, 0, bz_), (0.07, 2 * Y_W - 0.30, 0.09), 'M_Loco_Black')
'''
s = s[:a] + new + s[b:]
if 'from mathutils import' not in s.split('\n')[0]:
    pass
open(p, 'w', encoding='utf8').write(s)
print('patched brake rigging')
