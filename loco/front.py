"""Front end, cylinders, motion and leading bogie (exec'd after loco_lib + wheels + body)."""

BUF_Z = 0.91              # buffer centre height above rail head (matches the passenger cars)
BUF_Y = 0.875
CYL_X0, CYL_X1 = 15.95, 17.10
CYL_Y = Y_W + 0.38
CYL_R = 0.235
RODL = 2.25               # coupling rod pin-to-pin length (axle spacing)
RODM = 3.30               # main rod pin-to-pin length (middle driver -> crosshead)
XCROSS = XD[1] + RODM     # crosshead mean x  (14.95), clear of the leading driver (13.9 + R .975)


# ---------------------------------------------------------------- buffer beam & couplings
def buffer_beam(front=True, x_face=None, zc=1.04, w=2.42, h=0.58, paint='M_Loco_Paint'):
    """front beam of the engine (front=True) or rear beam of the tender.  Beam face at x_face (front: x grows forward)."""
    sgn = 1.0 if front else -1.0
    xf = X_BEAM if x_face is None else x_face
    # plate (steel, painted maroon on the face, black edges)
    box(P3(xf - sgn * 0.075, 0, zc), (0.15, w, h), 'M_Loco_Black')
    box(P3(xf - sgn * 0.003, 0, zc), (0.012, w - 0.10, h - 0.10), paint)
    # cream border lines
    for dz in (h / 2 - 0.075, -(h / 2 - 0.075)):
        box(P3(xf + sgn * 0.004, 0, zc + dz), (0.004, w - 0.18, 0.012), 'M_Loco_Cream')
    for dy in (w / 2 - 0.09, -(w / 2 - 0.09)):
        box(P3(xf + sgn * 0.004, dy, zc), (0.004, 0.012, h - 0.15), 'M_Loco_Cream')
    # corner angle gussets + rivets
    for sy in (1, -1):
        for dz in (h / 2 - 0.04, -(h / 2 - 0.04)):
            for k in range(7):
                rivet(P3(xf + sgn * 0.002, sy * (w / 2 - 0.045 - k * 0.0), zc + dz * (0.35 + 0.1 * k) * 0 + dz), (sgn, 0, 0), 0.016, 0.011, 'M_Loco_Steel')
    rivet_line(P3(xf + sgn * 0.002, -w / 2 + 0.06, zc + h / 2 - 0.045), P3(xf + sgn * 0.002, w / 2 - 0.06, zc + h / 2 - 0.045), (sgn, 0, 0), 0.085, 0.013, 0.01, 'M_Loco_Steel')
    rivet_line(P3(xf + sgn * 0.002, -w / 2 + 0.06, zc - h / 2 + 0.045), P3(xf + sgn * 0.002, w / 2 - 0.06, zc - h / 2 + 0.045), (sgn, 0, 0), 0.085, 0.013, 0.01, 'M_Loco_Steel')
    # buffers
    for sy in (1, -1):
        bx = xf
        by = sy * BUF_Y
        bz = BUF_Z
        # stock (square pocket on the beam) + round shank
        box(P3(bx + sgn * 0.045, by, bz), (0.10, 0.34, 0.34), 'M_Loco_Black')
        cyl(P3(bx + sgn * 0.10, by, bz), P3(bx + sgn * 0.58, by, bz), 0.098, 0.098, 28, 'M_Loco_Steel')
        # spring casing visible (cylindrical, maroon) behind the head
        ring(P3(bx + sgn * 0.12, by, bz), (1, 0, 0), 0.115, 0.012, 28, 6, 'M_Loco_Black')
        # head: dished disc with rim and a worn bright face
        lathe([(0.0, 0.0), (0.0, 0.170), (0.020, 0.178), (0.040, 0.176), (0.052, 0.150), (0.055, 0.0)], P3(bx + sgn * 0.54, by, bz), (sgn, 0, 0), 40, 'M_Loco_Tyre')
        ring(P3(bx + sgn * 0.54, by, bz), (1, 0, 0), 0.162, 0.010, 36, 5, 'M_Loco_Steel')
    # central drawhook + screw coupling (hangs on the hook, chain, link and shackle)
    cyl(P3(xf - sgn * 0.14, 0, zc - 0.10), P3(xf + sgn * 0.36, 0, zc - 0.10), 0.034, 0.030, 18, 'M_Loco_Black')
    box(P3(xf + sgn * 0.10, 0, zc - 0.10), (0.20, 0.15, 0.13), 'M_Loco_Black')
    hook = [P3(xf + sgn * 0.36, 0, zc - 0.10), P3(xf + sgn * 0.44, 0, zc - 0.10), P3(xf + sgn * 0.50, 0, zc - 0.18), P3(xf + sgn * 0.47, 0, zc - 0.27), P3(xf + sgn * 0.40, 0, zc - 0.25)]
    tube(hook, 0.028, 10, 'M_Loco_Steel')
    # coupling link (hanging chain of 3 links) + screw shackle
    for k in range(3):
        zz = zc - 0.20 - k * 0.14
        ring(P3(xf + sgn * 0.44, 0, zz), (1, 0, 0), 0.052, 0.012, 16, 5, 'M_Loco_Steel', sq=1.0)
        # make links alternate orientation
    cyl(P3(xf + sgn * 0.38, 0, zc - 0.62), P3(xf + sgn * 0.38, 0, zc - 0.40), 0.04, 0.04, 14, 'M_Loco_Steel')
    # brake / steam heating hose: curved black rubber with brass end + stand pipe
    for sy in (1, -1):
        bx = xf + sgn * 0.02
        stand = [P3(bx, sy * 0.30, zc + 0.04), P3(bx + sgn * 0.08, sy * 0.30, zc + 0.04), P3(bx + sgn * 0.16, sy * 0.30, zc + 0.12)]
        tube(stand, 0.026, 10, 'M_Loco_Black')
        hose = rounded_path([P3(bx + sgn * 0.16, sy * 0.30, zc + 0.12), P3(bx + sgn * 0.22, sy * 0.30, zc + 0.02), P3(bx + sgn * 0.24, sy * 0.30, zc - 0.26),
                             P3(bx + sgn * 0.18, sy * 0.30, zc - 0.40)], 0.05, 5)
        tube(hose, 0.030, 10, 'M_Loco_Rubber')
        cyl(P3(bx + sgn * 0.18, sy * 0.30, zc - 0.38), P3(bx + sgn * 0.18, sy * 0.30, zc - 0.46), 0.036, 0.04, 14, 'M_Loco_Brass')
        # hose rings
        for k in range(1, 9):
            t = k / 9
            idx = int(t * (len(hose) - 1))
            sph(hose[idx], 0.034, 'M_Loco_Rubber')
    # safety chains on both sides of the hook
    for sy in (1, -1):
        ch = rounded_path([P3(xf - sgn * 0.01, sy * 0.22, zc - 0.20), P3(xf + sgn * 0.12, sy * 0.24, zc - 0.34), P3(xf + sgn * 0.14, sy * 0.10, zc - 0.40)], 0.04, 4)
        tube(ch, 0.011, 6, 'M_Loco_Steel')
    # step plates under the beam
    for sy in (1, -1):
        box(P3(xf - sgn * 0.12, sy * 1.06, 0.60), (0.30, 0.20, 0.022), 'M_Loco_Steel')
        box(P3(xf - sgn * 0.02, sy * 1.14, 0.80), (0.022, 0.015, 0.40), 'M_Loco_Black')


def oil_lamp(p, face=(1, 0, 0), s=1.0, lens='M_Loco_Glass'):
    """brass paraffin lamp with a lens (as on the beam and smokebox in the reference)"""
    a, u, v = _frame(face)
    p = Vector(p)
    # base + body (cylinder) + roof cone + chimney + handle + lens + bracket
    lathe([(0.0, 0.0), (0.0, 0.095 * s), (0.025 * s, 0.10 * s), (0.17 * s, 0.098 * s), (0.20 * s, 0.07 * s), (0.20 * s, 0.0)], p, (0, 0, 1), 24, 'M_Loco_Brass')
    lathe([(0.20 * s, 0.0), (0.20 * s, 0.07 * s), (0.25 * s, 0.045 * s), (0.30 * s, 0.018 * s), (0.30 * s, 0.0)], p, (0, 0, 1), 24, 'M_Loco_Brass')
    cyl(p + P3(0, 0, 0.30 * s), p + P3(0, 0, 0.345 * s), 0.016 * s, 0.016 * s, 10, 'M_Loco_Brass')
    # lens facing outward
    lathe([(0.0, 0.0), (0.0, 0.062 * s), (0.018 * s, 0.056 * s), (0.026 * s, 0.0)], p + P3(0, 0, 0.11 * s) + a * (0.095 * s), a, 20, lens)
    ring(p + P3(0, 0, 0.11 * s) + a * (0.093 * s), a, 0.068 * s, 0.010 * s, 22, 5, 'M_Loco_Brass')
    ring(p + P3(0, 0, 0.11 * s) + a * (0.093 * s), a, 0.08 * s, 0.006 * s, 22, 4, 'M_Loco_Brass')
    # bail handle
    tube(arc_path(p + P3(0, 0, 0.31 * s), u, 0.075 * s, 0.0, math.pi, 8, ref=(0, 0, 1)), 0.006 * s, 5, 'M_Loco_Brass')


def front_fittings():
    part('Loco_Body')
    buffer_beam(True, X_BEAM)
    # lamp irons on the beam (centre + both sides) and on the smokebox door top
    for sy, zl in ((0.62, 1.37), (-0.62, 1.37)):
        box(P3(X_BEAM - 0.04, sy, zl - 0.07), (0.07, 0.06, 0.12), 'M_Loco_Black')
        oil_lamp(P3(X_BEAM - 0.02, sy, zl), (1, 0, 0), 1.0)
    box(P3(X_SMOKE1 + 0.02, 0, BZ + BR_F + 0.02), (0.08, 0.10, 0.07), 'M_Loco_Black')
    oil_lamp(P3(X_SMOKE1 + 0.02, 0, BZ + BR_F + 0.05), (1, 0, 0), 1.0)
    # lamp irons along the buffer beam centre (one more spare)
    box(P3(X_BEAM - 0.04, 0, 1.30), (0.07, 0.07, 0.12), 'M_Loco_Black')
    # drain pipe / pilot plate in front of the bogie, and a front footboard
    box(P3(X_BEAM - 0.35, 0, 0.70), (0.55, 1.10, 0.025), 'M_Loco_Steel')
    # chimney-front handrail on the smokebox sides (brass loops)
    for s in (1, -1):
        tube(rounded_path([P3(X_SMOKE1 - 0.08, s * 0.93, BZ - 0.15), P3(X_SMOKE1 - 0.08, s * 0.93, BZ + 0.15), P3(X_SMOKE1 - 0.55, s * 0.93, BZ + 0.15)], 0.05, 4), 0.012, 8, 'M_Loco_Brass')
    # sandpipes (brass) from the sand dome down to front driver tyres
    for s in (1, -1):
        tube([P3(XD[0] + 0.98, s * 0.90, 1.38), P3(XD[0] + 1.02, s * 0.86, 0.70), P3(XD[0] + 1.04, s * 0.775, 0.07)], 0.016, 8, 'M_Loco_Brass')
        tube([P3(XD[2] - 0.98, s * 0.90, 1.38), P3(XD[2] - 1.02, s * 0.86, 0.70), P3(XD[2] - 1.04, s * 0.775, 0.07)], 0.016, 8, 'M_Loco_Brass')
    # brake rigging: a cast-iron shoe pressing on the tyre tread at the front and rear of every driving wheel (38 deg below the axle line),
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
    # brake cylinder + pull rods
    for s in (1, -1):
        cyl(P3(8.1, s * 0.30, 0.82), P3(8.1 + 0.62, s * 0.30, 0.82), 0.14, 0.14, 24, 'M_Loco_Black')
        cyl(P3(8.72, s * 0.30, 0.82), P3(9.30, s * 0.30, 0.82), 0.022, 0.022, 10, 'M_Loco_Steel')


# ---------------------------------------------------------------- cylinders / slide bars / valve gear
def cylinders():
    part('Loco_Body')
    for s in (1, -1):
        y = s * CYL_Y
        x0, x1 = CYL_X0, CYL_X1
        # cylinder barrel in maroon cleading with black end covers (as in the ref the lagging is painted + cream bands)
        lathe([(x0, 0.0), (x0, CYL_R - 0.02), (x0 + 0.02, CYL_R), (x1 - 0.02, CYL_R), (x1, CYL_R - 0.02), (x1, 0.0)], P3(0, y, RD), (1, 0, 0), 48, 'M_Loco_Paint')
        for xb in (x0 + 0.22, (x0 + x1) / 2, x1 - 0.22):
            ring(P3(xb, y, RD), (1, 0, 0), CYL_R + 0.006, 0.010, 48, 5, 'M_Loco_Brass')
        # cylinder covers (front larger, rear with gland)
        lathe([(x1, 0.0), (x1, CYL_R - 0.03), (x1 + 0.035, CYL_R - 0.045), (x1 + 0.075, CYL_R - 0.09), (x1 + 0.095, 0.0)], P3(0, y, RD), (1, 0, 0), 40, 'M_Loco_Black')
        rivet_ring(P3(x1 + 0.005, y, RD), (1, 0, 0), CYL_R - 0.035, 18, 0.014, 0.012, 'M_Loco_Steel')
        lathe([(x0, 0.0), (x0, CYL_R - 0.03), (x0 - 0.035, CYL_R - 0.05), (x0 - 0.07, CYL_R - 0.10), (x0 - 0.115, 0.0)], P3(0, y, RD), (1, 0, 0), 40, 'M_Loco_Black')
        rivet_ring(P3(x0 - 0.005, y, RD), (1, 0, 0), CYL_R - 0.04, 18, 0.014, 0.012, 'M_Loco_Steel')
        # piston rod gland (rear) and the front cover boss
        cyl(P3(x0 - 0.115, y, RD), P3(x0 - 0.22, y, RD), 0.062, 0.058, 20, 'M_Loco_Brass')
        # steam chest (valve casing) on top, maroon with brass band + black covers
        lathe([(x0 - 0.02, 0.0), (x0 - 0.02, 0.135), (x0, 0.14), (x1, 0.14), (x1 + 0.02, 0.135), (x1 + 0.02, 0.0)], P3(0, y + s * 0.0, RD + 0.265), (1, 0, 0), 32, 'M_Loco_Paint')
        ring(P3((x0 + x1) / 2, y, RD + 0.265), (1, 0, 0), 0.146, 0.008, 32, 5, 'M_Loco_Brass')
        lathe([(x1 + 0.02, 0.0), (x1 + 0.02, 0.12), (x1 + 0.05, 0.10), (x1 + 0.06, 0.0)], P3(0, y, RD + 0.265), (1, 0, 0), 24, 'M_Loco_Black')
        lathe([(x0 - 0.02, 0.0), (x0 - 0.02, 0.12), (x0 - 0.05, 0.10), (x0 - 0.06, 0.0)], P3(0, y, RD + 0.265), (1, 0, 0), 24, 'M_Loco_Black')
        # drain cocks, lubricator pipes
        for xb in (x0 + 0.1, x1 - 0.1):
            cyl(P3(xb, y + s * 0.0, RD - CYL_R + 0.03), P3(xb, y, RD - CYL_R - 0.09), 0.014, 0.011, 8, 'M_Loco_Brass')
        tube([P3(x0 + 0.5, y, RD + 0.40), P3(x0 + 0.5, y, RD + 0.52), P3(x0 + 0.1, y - s * 0.02, RD + 0.52)], 0.010, 6, 'M_Loco_Copper')
        # exhaust pipe up into the smokebox saddle
        tube([P3(X_SMOKE0 + 0.36, s * 0.46, RD + 0.40), P3(X_SMOKE0 + 0.36, s * 0.46, BZ - 0.65)], 0.075, 14, 'M_Loco_Black')
        # cylinder support bracket to the frame (inside), bolts
        box(P3((x0 + x1) / 2, s * 0.84, RD - 0.10), (x1 - x0, 0.08, 0.34), 'M_Loco_Black')
        for k in range(6):
            rivet(P3(x0 + 0.1 + 0.2 * k, s * 0.805, RD - 0.10), (0, s, 0), 0.016, 0.012, 'M_Loco_Steel')
        # slide bars (two) + guide yoke bracket, behind the cylinder toward the main driver
        xb0, xb1 = XCROSS - 0.55, x0 - 0.22
        for dz in (0.085, -0.085):
            box(P3((xb0 + xb1) / 2, y, RD + dz), (xb1 - xb0, 0.052, 0.034), 'M_Loco_Steel')
        for xb in (xb0 + 0.05, (xb0 + xb1) / 2, xb1 - 0.05):
            box(P3(xb, y, RD), (0.06, 0.07, 0.30), 'M_Loco_Black')
            box(P3(xb, y - s * 0.07, RD), (0.06, 0.07, 0.42), 'M_Loco_Black')
        # union link bracket + lubricator on the slide bar
        box(P3(xb1 - 0.02, y, RD + 0.22), (0.10, 0.08, 0.10), 'M_Loco_Brass')


# ---------------------------------------------------------------- Walschaerts valve gear (static, representative pose)
def valve_gear():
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


# ---------------------------------------------------------------- leading bogie (bar frame, swing links, springs)
def bogie_frame():
    part('Loco_Bogie')
    x0 = (XB[0] + XB[1]) / 2        # 16.20
    for s in (1, -1):
        y = s * 0.600
        # bar frame: two long bars with axle-box pedestals
        for dz in (0.0, 0.14):
            box(P3(x0, y, 0.58 + dz), (1.90, 0.040, 0.075), 'M_Loco_Black')
        for ax in XB:
            box(P3(ax, y, 0.46), (0.34, 0.10, 0.34), 'M_Loco_Black')
            cyl(P3(ax, s * 0.665, 0.46 - 0.0), P3(ax, s * 0.685, 0.46), 0.095, 0.095, 20, 'M_Loco_Brass')
            # leaf springs above the axle boxes
            for k in range(5):
                L = 1.00 - 0.14 * k
                box(P3(ax, s * 0.60, 0.74 + 0.016 * k), (L, 0.060, 0.014), 'M_Loco_Steel')
            box(P3(ax, s * 0.60, 0.83), (0.12, 0.09, 0.06), 'M_Loco_Black')
            tube([P3(ax - 0.5, s * 0.60, 0.74), P3(ax - 0.5, s * 0.60, 0.62)], 0.010, 6, 'M_Loco_Steel')
            tube([P3(ax + 0.5, s * 0.60, 0.74), P3(ax + 0.5, s * 0.60, 0.62)], 0.010, 6, 'M_Loco_Steel')
    # cross stays and the centre pivot / side-control springs
    for ax in (x0 - 0.62, x0, x0 + 0.62):
        box(P3(ax, 0, 0.60), (0.07, 1.14, 0.12), 'M_Loco_Black')
    cyl(P3(x0, 0, 0.60), P3(x0, 0, 1.08), 0.11, 0.09, 20, 'M_Loco_Black')
    for dy in (-0.36, 0.36):
        cyl(P3(x0 + 0.30, dy - 0.12, 0.78), P3(x0 + 0.30, dy + 0.12, 0.78), 0.052, 0.052, 14, 'M_Loco_Steel')
    # bogie brake hangers
    for s in (1, -1):
        for ax in XB:
            box(P3(ax + 0.30, s * 0.76, 0.40), (0.10, 0.04, 0.26), 'M_Loco_Wood')
            box(P3(ax - 0.30, s * 0.76, 0.40), (0.10, 0.04, 0.26), 'M_Loco_Wood')
