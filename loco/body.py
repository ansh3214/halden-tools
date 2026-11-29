"""Locomotive body: frames, running plate, boiler, smokebox, cab, cylinders, bogie.  (exec'd after loco_lib + wheels)

Assembly axes: +X forward, rail head z=0, track centre y=0, gauge centres y=+-0.7175.
Reference: Game Agents/fb7b5625.. (3/4 front), 2e5af9fb.. (front), 7ca25305.. (tender/cab rear).
4-6-0: leading bogie x=15.45/16.95, drivers x=13.90/11.65/9.40 (R .975), tender 3 axles.
"""

BZ = 2.40                  # boiler axis height
BR_F, BR_R = 0.775, 0.800  # barrel radius front / rear
X_SMOKE0, X_SMOKE1 = 16.95, 17.85        # smokebox start / door face
X_BARREL0 = 9.05
X_BEAM = 18.45             # buffer beam face
XC0, XC1 = 6.55, 9.15      # cab extents
ROOF_Z = 4.05
RP_Z = 1.42                # running plate height


def paint(mname='M_Loco_Paint'):
    return mname


# ---------------------------------------------------------------- frames / running plate
def frames():
    part('Loco_Body')
    # main plate frames (inside the wheels), with axle-box horn cut-outs suggested by thin guides
    for s in (1, -1):
        y = s * 0.545
        outline = [(6.55, 0.78), (6.55, 1.22), (18.30, 1.22), (18.30, 0.78), (17.55, 0.78), (17.20, 0.70), (14.70, 0.70),
                   (14.30, 0.66), (13.20, 0.66), (12.80, 0.62), (7.0, 0.62), (6.80, 0.70), (6.55, 0.78)]
        prism(outline, P3(0, y, 0), (1, 0, 0), (0, 0, 1), 0.04, 'M_Loco_Black')
        # axle box guards (horn blocks) and boxes
        for ax, R in ((XD[0], RD), (XD[1], RD), (XD[2], RD)):
            for dx in (-0.20, 0.20):
                box(P3(ax + dx, s * 0.52, RD), (0.06, 0.10, 0.42), 'M_Loco_Steel')
            box(P3(ax, s * 0.50, RD), (0.34, 0.17, 0.30), 'M_Loco_Black')
            cyl(P3(ax, s * 0.585, RD), P3(ax, s * 0.605, RD), 0.085, 0.085, 20, 'M_Loco_Brass')
        # spring hangers & leaf springs over each driving axle (laminated springs under the running plate)
        for ax in XD:
            for k in range(5):
                L = 1.20 - 0.17 * k
                box(P3(ax, s * 0.50, 1.10 + 0.018 * k), (L, 0.070, 0.016), 'M_Loco_Steel')
            box(P3(ax, s * 0.50, 1.20), (0.16, 0.11, 0.07), 'M_Loco_Black')
    # stretchers
    for x in (6.9, 8.2, 12.8, 14.6, 17.0):
        box(P3(x, 0, 0.98), (0.10, 1.10, 0.36), 'M_Loco_Black')
    # rear drag box (couples to tender) + drawbar pin
    box(P3(6.50, 0, 1.00), (0.26, 1.50, 0.50), 'M_Loco_Black')
    cyl(P3(6.30, 0, 1.02), P3(6.64, 0, 1.02), 0.045, 0.045, 18, 'M_Loco_Steel')


def running_plate():
    part('Loco_Body')
    z = RP_Z
    for s in (1, -1):
        # valance plate: long side panel with raised arch over the splashers
        y = s * 1.18
        # flat running board from smokebox saddle to cab
        outline = [(XC0 + 0.25, z), (XC0 + 0.25, z + 0.07), (X_BEAM - 0.05, z + 0.07), (X_BEAM - 0.05, z)]
        prism(outline, P3(0, y - s * 0.02, 0), (1, 0, 0), (0, 0, 1), 0.34, 'M_Loco_Black', offset=0)
        # apply the plate as a horizontal slab instead of a vertical prism
        box(P3((XC0 + 0.25 + X_BEAM) / 2, s * 1.02, z + 0.035), (X_BEAM - XC0 - 0.3, 0.36, 0.045), 'M_Loco_Black')
        # edge angle + valance below the plate (maroon)
        box(P3((XC0 + 0.25 + X_BEAM) / 2, s * 1.20, z - 0.065), (X_BEAM - XC0 - 0.3, 0.025, 0.18), 'M_Loco_Paint')
        # cream line along the valance
        box(P3((XC0 + 0.25 + X_BEAM) / 2, s * 1.2135, z - 0.045), (X_BEAM - XC0 - 0.3, 0.003, 0.012), 'M_Loco_Cream')
        box(P3((XC0 + 0.25 + X_BEAM) / 2, s * 1.2135, z - 0.105), (X_BEAM - XC0 - 0.3, 0.003, 0.012), 'M_Loco_Cream')
        # chequer-plate texture strips (ribs)
        x = XC0 + 0.4
        while x < X_BEAM - 0.2:
            box(P3(x, s * 1.02, z + 0.063), (0.012, 0.32, 0.006), 'M_Loco_Steel')
            x += 0.09
        # splashers over each driving wheel: a shallow arched hood (axis Y) standing on the running plate
        for ax in XD:
            R_s = RD + 0.14
            seg = 30
            a0, a1 = math.radians(-74), math.radians(74)
            yc0 = s * 0.84
            # outer arch wall (the visible side), thin shell
            lathe([(s * 0.0, R_s), (s * 0.34, R_s), (s * 0.34, R_s + 0.03), (s * 0.0, R_s + 0.03), (s * 0.0, R_s)],
                  P3(ax, yc0, RD), (0, 1, 0), seg, 'M_Loco_Paint', a0=a0, a1=a1, smooth=False)
            # outer face (towards +/-y)
            lathe([(s * 0.34, R_s + 0.03), (s * 0.34, R_s - 0.10), (s * 0.37, R_s - 0.10), (s * 0.37, R_s + 0.03), (s * 0.34, R_s + 0.03)],
                  P3(ax, yc0, RD), (0, 1, 0), seg, 'M_Loco_Paint', a0=a0, a1=a1, smooth=False)
            lathe([(s * 0.365, R_s - 0.095), (s * 0.365, R_s + 0.025), (s * 0.372, R_s + 0.025), (s * 0.372, R_s - 0.095), (s * 0.365, R_s - 0.095)],
                  P3(ax, yc0, RD), (0, 1, 0), seg, 'M_Loco_Cream', a0=a0, a1=a1, smooth=False)
        # tie plates
        for x in np_range(XC0 + 0.5, X_BEAM - 0.3, 1.1):
            box(P3(x, s * 1.205, z - 0.04), (0.28, 0.018, 0.14), 'M_Loco_Black')
    # wide front apron + step plates below the buffer beam
    for s in (1, -1):
        box(P3(X_BEAM - 0.55, s * 0.95, 0.88), (0.5, 0.012, 0.0), 'M_Loco_Black')


def np_range(a, b, step):
    out = []
    x = a
    while x < b:
        out.append(x)
        x += step
    return out


# ---------------------------------------------------------------- boiler
def boiler():
    part('Loco_Body')
    seg = 72
    C = P3(0, 0, BZ)
    # main barrel, slight taper toward the firebox
    x0, x1 = X_BARREL0, X_SMOKE0
    prof = [(x0, 0.0), (x0, BR_R + 0.04), (x0 + 0.20, BR_R + 0.04), (x0 + 0.20, BR_R), (x1 - 0.02, BR_F), (x1 - 0.02, 0.0)]
    lathe([(p[0], p[1]) for p in prof], P3(0, 0, BZ), (1, 0, 0), seg, 'M_Loco_Paint')
    # re-do properly with axis offset: the profile t is measured from p0 along the axis
    # (above call used absolute x as t with p0 at x=0 which is what we want)
    # cladding joints: brass bands with cream line either side
    for xb in (10.35, 11.95, 13.55, 15.15, 16.55):
        rr = BR_R - (BR_R - BR_F) * (xb - x0) / (x1 - x0) + 0.006
        ring(P3(xb, 0, BZ), (1, 0, 0), rr, 0.011, 72, 6, 'M_Loco_Brass')
        for dx in (-0.045, 0.045):
            ring(P3(xb + dx, 0, BZ), (1, 0, 0), rr - 0.004, 0.0045, 72, 4, 'M_Loco_Cream')
        rivet_ring(P3(xb - 0.075, 0, BZ), (1, 0, 0), rr, 150, 0.0075, 0.006, 'M_Loco_Steel')
        rivet_ring(P3(xb + 0.075, 0, BZ), (1, 0, 0), rr, 150, 0.0075, 0.006, 'M_Loco_Steel')
    # firebox / wrapper: bigger shoulder at the cab, with the rounded back plate
    prof = [(XC0 - 0.25, 0.0), (XC0 - 0.25, 0.60), (XC0 - 0.10, 0.84), (XC0 + 0.30, 0.90), (X_BARREL0, 0.90), (X_BARREL0, 0.0)]
    lathe(prof, P3(0, 0, BZ + 0.10), (1, 0, 0), seg, 'M_Loco_Paint')
    # boiler handrail (brass), running the full length with knobs
    for s in (1, -1):
        zr = BZ + 0.10
        path = [P3(XC0 + 0.9, s * (0.86), zr + 0.27), P3(X_SMOKE0 - 0.15, s * (BR_F + 0.085), zr + 0.20)]
        tube(path, 0.0105, 10, 'M_Loco_Brass')
        for t in np_range(0.0, 1.0, 0.125):
            p = path[0].lerp(path[1], t)
            n = (P3(0, s, 0.30)).normalized()
            cyl(p - P3(0, s * 0.002, 0) * 0, p - P3(0, s * 0.05, 0.0) + P3(0, 0, -0.06), 0.012, 0.012, 8, 'M_Loco_Brass')
            cyl(p, p + P3(0, 0, 0) + P3(0, 0, 0), 0.0, 0.0, 6, 'M_Loco_Brass')
            sph(p, 0.021, 'M_Loco_Brass')


def sph(p, r, m='M_Loco_Brass', seg=14):
    lathe([(-r, 0.0), (-r * 0.7, r * 0.7), (0.0, r), (r * 0.7, r * 0.7), (r, 0.0)], p, (0, 0, 1), seg, m)


def smokebox():
    part('Loco_Body')
    seg = 72
    xs0, xs1 = X_SMOKE0, X_SMOKE1
    # drum, slightly proud ring at the joint, front door ring
    lathe([(xs0, 0.0), (xs0, BR_F + 0.03), (xs0 + 0.06, BR_F + 0.03), (xs0 + 0.06, BR_F + 0.0), (xs1 - 0.10, BR_F + 0.0),
           (xs1 - 0.10, BR_F + 0.035), (xs1 - 0.02, BR_F + 0.035), (xs1 - 0.02, 0.0)], P3(0, 0, BZ), (1, 0, 0), seg, 'M_Loco_Black')
    rivet_ring(P3(xs0 + 0.03, 0, BZ), (1, 0, 0), BR_F + 0.03, 120, 0.011, 0.009, 'M_Loco_Black')
    rivet_ring(P3(xs1 - 0.06, 0, BZ), (1, 0, 0), BR_F + 0.035, 120, 0.011, 0.009, 'M_Loco_Black')
    # smokebox door: shallow dome
    door = [(xs1 - 0.02, 0.0), (xs1 - 0.02, BR_F - 0.04), (xs1 + 0.0, BR_F - 0.06), (xs1 + 0.045, BR_F - 0.10), (xs1 + 0.075, BR_F - 0.22),
            (xs1 + 0.10, BR_F - 0.40), (xs1 + 0.118, BR_F - 0.58), (xs1 + 0.125, 0.0)]
    lathe(door, P3(0, 0, BZ), (1, 0, 0), seg, 'M_Loco_Black')
    rivet_ring(P3(xs1 + 0.002, 0, BZ), (1, 0, 0), BR_F - 0.07, 80, 0.012, 0.01, 'M_Loco_Black')
    # hinge straps (two, upper and lower), with rivets
    for dz in (0.34, -0.34):
        box(P3(xs1 + 0.105, -0.34, BZ + dz), (0.022, 0.66, 0.085), 'M_Loco_Black')
        box(P3(xs1 + 0.115, -0.64, BZ + dz), (0.03, 0.11, 0.115), 'M_Loco_Black')
        for k in range(4):
            rivet(P3(xs1 + 0.12, -0.20 - 0.11 * k, BZ + dz), (1, 0, 0), 0.016, 0.012, 'M_Loco_Steel')
    # central locking wheel (handwheel with 6 spokes + dart bar)
    cyl(P3(xs1 + 0.12, 0, BZ + 0.0), P3(xs1 + 0.20, 0, BZ + 0.0), 0.040, 0.034, 18, 'M_Loco_Black')
    ring(P3(xs1 + 0.21, 0, BZ), (1, 0, 0), 0.115, 0.012, 32, 6, 'M_Loco_Black')
    for k in range(6):
        a = math.pi / 6 + k * math.pi / 3
        cyl(P3(xs1 + 0.21, 0, BZ), P3(xs1 + 0.21, 0.115 * math.cos(a), BZ + 0.115 * math.sin(a)), 0.009, 0.009, 6, 'M_Loco_Black')
    cyl(P3(xs1 + 0.12, 0.30, BZ + 0.0), P3(xs1 + 0.12, 0.30, BZ + 0.12), 0.012, 0.012, 8, 'M_Loco_Black')
    # door clamp lugs around the ring
    for k in range(10):
        a = 2 * math.pi * k / 10 + 0.15
        box(P3(xs1 + 0.01, math.cos(a) * (BR_F + 0.02), BZ + math.sin(a) * (BR_F + 0.02)), (0.07, 0.05, 0.08), 'M_Loco_Black')
    # smokebox saddle
    prism([(-0.45, 0.0), (0.45, 0.0), (0.38, 0.55), (-0.38, 0.55)], P3(X_SMOKE0 + 0.45, 0, BZ - 1.09), (1, 0, 0), (0, 0, 1), 1.40, 'M_Loco_Black')
    # steam pipes up into the smokebox (outside, left and right), lagged
    for s in (1, -1):
        tube([P3(X_SMOKE0 + 0.60, s * 0.72, BZ - 0.60), P3(X_SMOKE0 + 0.60, s * 0.98, BZ - 1.04), P3(X_SMOKE0 + 0.60, s * 1.08, 1.42)], 0.065, 12, 'M_Loco_Black')


def chimney():
    part('Loco_Body')
    cx = X_SMOKE0 + 0.52
    z0 = BZ + BR_F - 0.015
    prof = [(0.0, 0.0), (0.0, 0.345), (0.04, 0.345), (0.06, 0.315), (0.10, 0.215), (0.16, 0.165), (0.40, 0.150), (0.62, 0.153), (0.78, 0.168),
            (0.835, 0.205), (0.86, 0.222), (0.885, 0.205), (0.885, 0.16), (0.87, 0.0)]
    prof = [((t * 0.66 if t > 0.1 else t), r) for t, r in prof]
    lathe(prof, P3(cx, 0, z0 - 0.04), (0, 0, 1), 56, 'M_Loco_Black')
    # liner showing inside + top bead
    lathe([(0.565, 0.135), (0.574, 0.150), (0.575, 0.0)], P3(cx, 0, z0 - 0.04), (0, 0, 1), 40, 'M_Loco_Coal')
    ring(P3(cx, 0, z0 + 0.04), (0, 0, 1), 0.325, 0.01, 40, 6, 'M_Loco_Steel')
    ring(P3(cx, 0, z0 + 0.50), (0, 0, 1), 0.176, 0.012, 40, 6, 'M_Loco_Brass')


def dome_and_valves():
    part('Loco_Body')
    # steam dome (copper) - ref shows a tall polished bell
    dx = 13.15
    z0 = BZ + BR_R - 0.05
    prof = [(0.0, 0.0), (0.0, 0.415), (0.05, 0.415), (0.06, 0.375), (0.10, 0.335), (0.20, 0.322), (0.35, 0.325), (0.44, 0.31), (0.51, 0.27), (0.56, 0.20), (0.585, 0.12), (0.595, 0.0)]
    lathe(prof, P3(dx, 0, z0), (0, 0, 1), 56, 'M_Loco_Copper')
    ring(P3(dx, 0, z0 + 0.045), (0, 0, 1), 0.405, 0.012, 48, 6, 'M_Loco_Brass')
    ring(P3(dx, 0, z0 + 0.38), (0, 0, 1), 0.322, 0.010, 48, 6, 'M_Loco_Brass')
    rivet_ring(P3(dx, 0, z0 + 0.02), (0, 0, 1), 0.40, 40, 0.009, 0.007, 'M_Loco_Brass', ref=(1, 0, 0))
    # safety valve column on the firebox (two brass bells) - ref: two small brass pots near the cab roof front
    vx = 9.62
    zb = BZ + 0.10 + 0.90
    for dy in (-0.115, 0.115):
        lathe([(0.0, 0.0), (0.0, 0.092), (0.03, 0.088), (0.05, 0.062), (0.17, 0.052), (0.22, 0.062), (0.26, 0.056), (0.28, 0.0)], P3(vx, dy, zb - 0.02), (0, 0, 1), 28, 'M_Loco_Brass')
    box(P3(vx, 0, zb + 0.01), (0.34, 0.34, 0.03), 'M_Loco_Brass')
    cyl(P3(vx, -0.115, zb + 0.28), P3(vx, 0.115, zb + 0.28), 0.014, 0.014, 8, 'M_Loco_Brass')   # spring-balance bar
    # whistle (tall brass) on the cab-side of the dome and a second small stack
    lathe([(0.0, 0.0), (0.0, 0.040), (0.10, 0.034), (0.16, 0.052), (0.34, 0.052), (0.36, 0.04), (0.37, 0.0)], P3(vx + 0.30, 0.34, zb - 0.02), (0, 0, 1), 20, 'M_Loco_Brass')
    # sandbox / second dome hint behind main dome (low brass-capped cover)
    lathe([(0.0, 0.0), (0.0, 0.26), (0.03, 0.27), (0.20, 0.24), (0.27, 0.15), (0.29, 0.0)], P3(11.20, 0, BZ + BR_R - 0.07), (0, 0, 1), 36, 'M_Loco_Paint')
    ring(P3(11.20, 0, BZ + BR_R - 0.04), (0, 0, 1), 0.26, 0.009, 36, 6, 'M_Loco_Brass')
    # steam manifold hint on the rear (injector pipes) - brass pipes along the boiler side
    for s in (1, -1):
        tube([P3(10.0, s * 0.865, BZ - 0.30), P3(11.0, s * 0.84, BZ - 0.30), P3(11.9, s * 0.80, BZ - 0.36), P3(12.8, s * 0.79, BZ - 0.44)], 0.021, 8, 'M_Loco_Copper')
        tube([P3(10.8, s * 0.90, BZ - 0.62), P3(10.8, s * 0.92, BZ - 0.95), P3(10.8, s * 0.95, RP_Z + 0.08)], 0.026, 8, 'M_Loco_Copper')


# ---------------------------------------------------------------- cab
def cab():
    part('Loco_Body')
    ym = 1.30
    zf = 1.45                    # cab floor
    xr0, xr1 = XC0, XC1
    # side sheets with window cut-outs (two rectangular windows + low lower panel)
    for s in (1, -1):
        outline = [(xr0, zf), (xr0, 3.45), (xr0 + 0.12, 3.62), (xr1 - 0.18, 3.62), (xr1, 3.40), (xr1, zf + 0.26), (xr1 - 0.20, zf), (xr0 + 0.2, zf)]
        holes = [[(xr0 + 0.28, 2.42), (xr0 + 0.28, 3.28), (xr0 + 0.80, 3.28), (xr0 + 0.80, 2.42)],
                 [(xr0 + 1.02, 2.42), (xr0 + 1.02, 3.28), (xr0 + 1.54, 3.28), (xr0 + 1.54, 2.42)]]
        # make windows arch-topped by clipping top corners
        for h in holes:
            h[1] = (h[1][0] + 0.0, h[1][1] - 0.05)
            h[2] = (h[2][0], h[2][1] - 0.05)
        prism(outline, P3(0, s * ym, 0), (1, 0, 0), (0, 0, 1), 0.035, 'M_Loco_Paint', holes=holes)
        # window frames in brass + glass
        for (xa, xb) in ((xr0 + 0.28, xr0 + 0.80), (xr0 + 1.02, xr0 + 1.54)):
            for (z0_, z1_) in ((2.42, 2.45),):
                pass
            fr = [(xa - 0.025, 2.395), (xb + 0.025, 2.395), (xb + 0.025, 3.255), (xa - 0.025, 3.255)]
            fh = [(xa, 2.42), (xb, 2.42), (xb, 3.23), (xa, 3.23)]
            prism(fr, P3(0, s * (ym + 0.020), 0), (1, 0, 0), (0, 0, 1), 0.012, 'M_Loco_Brass', holes=[fh])
            box(P3((xa + xb) / 2, s * ym, 2.825), ((xb - xa), 0.004, 0.81), 'M_Loco_Glass')
            box(P3((xa + xb) / 2, s * (ym + 0.020), 2.825), (0.012, 0.012, 0.81), 'M_Loco_Brass')
        # lower panel: cream line, brass number plate (oval) and builder plate
        for (z0_, z1_) in ((1.70, 2.20),):
            ob = [(xr0 + 0.22, z0_), (xr1 - 0.30, z0_), (xr1 - 0.30, z1_), (xr0 + 0.22, z1_)]
            ih = [(xr0 + 0.25, z0_ + 0.03), (xr1 - 0.33, z0_ + 0.03), (xr1 - 0.33, z1_ - 0.03), (xr0 + 0.25, z1_ - 0.03)]
            prism(ob, P3(0, s * (ym + 0.017), 0), (1, 0, 0), (0, 0, 1), 0.004, 'M_Loco_Cream', holes=[ih])
        lathe([(-0.008, 0.0), (-0.008, 0.20), (0.004, 0.20), (0.004, 0.0)], P3(xr0 + 1.12, s * (ym + 0.02), 1.98), (0, s, 0), 32, 'M_Loco_Brass', oval=(1.0, 0.55))
        box(P3(xr0 + 1.12, s * (ym + 0.026), 1.98), (0.31, 0.004, 0.115), 'M_Loco_Black')
        box(P3(xr0 + 2.10, s * (ym + 0.020), 1.62), (0.18, 0.006, 0.08), 'M_Loco_Brass')
        rivet_line(P3(xr0 + 0.05, s * (ym + 0.02), 1.58), P3(xr0 + 0.05, s * (ym + 0.02), 3.30), (0, s, 0), 0.16, 0.013, 0.01, 'M_Loco_Steel')
        # steps
        for k in range(3):
            box(P3(xr0 + 0.30, s * (ym + 0.17), 0.42 + k * 0.33), (0.46, 0.30, 0.024), 'M_Loco_Steel')
        tube([P3(xr0 + 0.08, s * (ym + 0.30), 1.30), P3(xr0 + 0.08, s * (ym + 0.30), 0.35)], 0.012, 6, 'M_Loco_Brass')
        tube([P3(xr0 + 0.08, s * (ym + 0.30), 1.30), P3(xr0 + 0.08, s * (ym + 0.02), 1.52)], 0.012, 6, 'M_Loco_Brass')
        box(P3(xr0 + 0.30, s * (ym + 0.16), 0.30), (0.46, 0.30, 0.020), 'M_Loco_Steel')
    # front sheet (the cab front wall with round spectacle windows), seen from the boiler side
    prism([(-ym, zf), (ym, zf), (ym, 3.40), (ym - 0.22, 3.62), (-ym + 0.22, 3.62), (-ym, 3.40)], P3(xr0 + 0.0, 0, 0), (0, 1, 0), (0, 0, 1), 0.035, 'M_Loco_Paint')
    for s in (1, -1):
        ring(P3(xr0 + 0.0, s * 0.62, 3.00), (1, 0, 0), 0.20, 0.018, 32, 6, 'M_Loco_Brass')
        lathe([(-0.003, 0.0), (-0.003, 0.185), (0.003, 0.185), (0.003, 0.0)], P3(xr0 + 0.0, s * 0.62, 3.00), (1, 0, 0), 28, 'M_Loco_Glass')
    # roof: arched with a front overhang and a clerestory-free sweep
    roof_prof = []
    nseg = 18
    for i in range(nseg + 1):
        a = math.pi * i / nseg
        roof_prof.append((-ym - 0.14 + (2 * ym + 0.28) * i / nseg, 3.55 + 0.52 * math.sin(a) ** 0.8))
    # build as extruded arch plate: sweep a thin curved plate along x with edge rolls
    for xa, xb in ((xr0 - 0.55, xr1 + 0.32),):
        bm = CUR.bm
        mi = CUR.mi('M_Loco_Paint')
        top = []
        bot = []
        for i in range(nseg + 1):
            y = -ym - 0.14 + (2 * ym + 0.28) * i / nseg
            z = 3.58 + 0.50 * math.sin(math.pi * i / nseg) ** 0.85 - 0.0
            top.append((y, z + 0.022))
            bot.append((y, z - 0.022))
        rows = []
        for (y, z) in top:
            rows.append((bm.verts.new((xa, y, z)), bm.verts.new((xb, y, z))))
        rowsb = []
        for (y, z) in bot:
            rowsb.append((bm.verts.new((xa, y, z)), bm.verts.new((xb, y, z))))
        for i in range(nseg):
            _face([rows[i][0], rows[i][1], rows[i + 1][1], rows[i + 1][0]], mi, True)
            _face([rowsb[i][0], rowsb[i + 1][0], rowsb[i + 1][1], rowsb[i][1]], mi, True)
        for i in (0, nseg):
            pass
        # front and rear edges
        for i in range(nseg):
            _face([rows[i][0], rows[i + 1][0], rowsb[i + 1][0], rowsb[i][0]], mi, False)
            _face([rows[i][1], rowsb[i][1], rowsb[i + 1][1], rows[i + 1][1]], mi, False)
        for i in (0, nseg):
            _face([rows[i][0], rowsb[i][0], rowsb[i][1], rows[i][1]], mi, False)
    # roof ribs and a ventilator
    for x in np_range(xr0 - 0.25, xr1 + 0.2, 0.45):
        tube([P3(x, -ym - 0.11, 3.60)] + [P3(x, -ym - 0.11 + (2 * ym + 0.22) * i / 14, 3.60 + 0.50 * math.sin(math.pi * i / 14) ** 0.85 + 0.03) for i in range(1, 14)] + [P3(x, ym + 0.11, 3.60)], 0.011, 5, 'M_Loco_Black', caps=False)
    lathe([(0.0, 0.0), (0.0, 0.17), (0.05, 0.17), (0.07, 0.14), (0.16, 0.13), (0.18, 0.0)], P3(xr0 + 1.25, 0, 4.07), (0, 0, 1), 20, 'M_Loco_Brass')
    # roof stanchions + rear grab rails, drivers' seat bench, regulator, firebox door, gauge glass - interior
    for s in (1, -1):
        cyl(P3(xr1 - 0.08, s * (ym - 0.05), zf), P3(xr1 - 0.08, s * (ym - 0.05), 3.50), 0.025, 0.02, 10, 'M_Loco_Black')
        # tip-up seats
        box(P3(xr0 + 1.00, s * 0.95, 1.96), (0.42, 0.34, 0.04), 'M_Loco_Wood')
    # floor and firebox back plate with the firehole door, gauges and levers
    box(P3((xr0 + xr1) / 2, 0, zf - 0.02), (xr1 - xr0, 2 * ym, 0.05), 'M_Loco_Black')
    lathe([(0.0, 0.0), (0.0, 0.215), (0.03, 0.23), (0.06, 0.20), (0.06, 0.0)], P3(xr0 + 0.12, 0, zf + 0.60), (1, 0, 0), 28, 'M_Loco_Black')
    lathe([(0.0, 0.0), (0.0, 0.150), (0.02, 0.15), (0.02, 0.0)], P3(xr0 + 0.185, 0, zf + 0.60), (1, 0, 0), 28, 'M_Loco_Fire')
    cyl(P3(xr0 + 0.14, 0.45, 2.80), P3(xr0 + 0.14, 0.45, 3.28), 0.020, 0.02, 8, 'M_Loco_Brass')
    for k, zz in enumerate((2.55, 2.96)):
        lathe([(0.0, 0.0), (0.0, 0.085), (0.015, 0.09), (0.04, 0.085), (0.045, 0.0)], P3(xr0 + 0.08, -0.45 + 0.1 * k, zz), (1, 0, 0), 20, 'M_Loco_Brass')
    # regulator handle & reverser
    tube([P3(xr0 + 0.35, 0.18, 2.60), P3(xr0 + 0.6, 0.18, 2.70), P3(xr0 + 0.9, 0.22, 2.60)], 0.016, 6, 'M_Loco_Steel')
    tube([P3(xr0 + 0.6, -0.50, 1.58), P3(xr0 + 0.6, -0.50, 2.35), P3(xr0 + 0.4, -0.5, 2.55)], 0.020, 8, 'M_Loco_Steel')
    # oil lamp bracket on the cab side and a hanging lantern (as seen in ref)
    for s in (1, -1):
        box(P3(xr0 + 2.18, s * (ym + 0.05), 3.15), (0.05, 0.10, 0.05), 'M_Loco_Black')
        # grab handles up the cab side edges
        tube([P3(xr1 + 0.015, s * (ym + 0.05), 1.62), P3(xr1 + 0.015, s * (ym + 0.09), 1.65), P3(xr1 + 0.015, s * (ym + 0.09), 3.10), P3(xr1 + 0.015, s * (ym + 0.05), 3.13)], 0.012, 6, 'M_Loco_Brass')
