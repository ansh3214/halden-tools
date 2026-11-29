"""Wheels, wheelsets and rods for the locomotive (exec'd after loco_lib.py)."""

Y_W = 0.7175          # wheel (tread centre) y  == rail head centre of Env_Viaduct_Track
TREAD_HALF = 0.075
RD, XD = 0.975, (13.90, 11.65, 9.40)     # driving wheel tread radius, axle x (front, main, rear)
RB, XB = 0.475, (16.95, 15.45)           # leading bogie wheels
RT, XT = 0.600, (1.15, 2.95, 4.75)       # tender wheels
CRANK = 0.32


def P3(x, y, z):
    return Vector((x, y, z))


def wheel(R, ys, nspoke, crank_r=0.0, crank_ph=0.0, cw=False, seg=96, big=True, label='', pin_end=0.335):
    """One wheel centred at (0, ys*Y_W, 0), axle along Y.  ys = +1 / -1.  crank_ph = crank pin angle (rad) in (x,z)."""
    y0 = ys * Y_W
    AX = (0, 1, 0)
    # ---- tyre with flange (flange on the inboard side)
    r_in = R - 0.095
    fl = -ys                      # inboard direction sign along y
    def T(t):                     # axial offset: t>0 outboard
        return t
    prof_t = [(-0.075, r_in), (-0.075, R + 0.030), (-0.066, R + 0.034), (-0.052, R + 0.029), (-0.040, R + 0.010),
              (-0.030, R + 0.002), (-0.020, R), (0.074, R - 0.0055), (0.080, R - 0.012), (0.080, r_in), (-0.075, r_in)]
    # outboard direction = ys ; profile 't' is outboard-positive -> axial coordinate = ys * t
    prof = [(ys * t, r) for t, r in prof_t]
    if ys < 0:
        prof = prof[::-1]
    lathe(prof, (0, y0, 0), AX, seg, 'M_Loco_Tyre')
    # ---- rim (painted) behind the tyre
    r_rim_in = R - 0.205
    rim = [(-0.062, r_rim_in), (-0.062, r_in), (0.062, r_in), (0.062, r_rim_in), (-0.062, r_rim_in)]
    rim = [(ys * t, r) for t, r in rim]
    if ys < 0:
        rim = rim[::-1]
    lathe(rim, (0, y0, 0), AX, seg, 'M_Loco_Black')
    # painted face ring on the outboard rim + fine cream line
    face = [(0.062, r_rim_in + 0.010), (0.062, r_in - 0.002), (0.069, r_in - 0.002), (0.069, r_rim_in + 0.010), (0.062, r_rim_in + 0.010)]
    face = [(ys * t, r) for t, r in face]
    if ys < 0:
        face = face[::-1]
    lathe(face, (0, y0, 0), AX, seg, 'M_Loco_Paint')
    cl = [(0.0685, r_in - 0.030), (0.0685, r_in - 0.024), (0.0715, r_in - 0.024), (0.0715, r_in - 0.030), (0.0685, r_in - 0.030)]
    cl = [(ys * t, r) for t, r in cl]
    if ys < 0:
        cl = cl[::-1]
    lathe(cl, (0, y0, 0), AX, 72, 'M_Loco_Cream')
    # ---- hub / boss
    hr = 0.20 if big else 0.13
    hub = [(-0.11, 0.0), (-0.11, hr * 0.62), (-0.085, hr * 0.92), (0.0, hr), (0.085, hr * 0.90), (0.115, hr * 0.70),
           (0.135, hr * 0.70), (0.135, 0.0), (-0.11, 0.0)]
    hub = [(ys * t, r) for t, r in hub]
    if ys < 0:
        hub = hub[::-1]
    lathe(hub, (0, y0, 0), AX, 48, 'M_Loco_Black')
    cap = [(0.135, 0.0), (0.135, hr * 0.55), (0.150, hr * 0.52), (0.165, hr * 0.38), (0.165, 0.0)]
    cap = [(ys * t, r) for t, r in cap]
    if ys < 0:
        cap = cap[::-1]
    lathe(cap, (0, y0, 0), AX, 32, 'M_Loco_Steel')
    # axle nut + split pin hint
    # ---- spokes (two planes, staggered), elliptical-ish section from 6-sided cylinders
    r_h = hr * 0.88
    r_o = r_rim_in + 0.01
    for k in range(nspoke):
        a = 2 * math.pi * k / nspoke + (0.0 if label != 'L' else 0.0)
        s = 0.016 * (1 if k % 2 == 0 else -1)
        p0 = P3(r_h * math.cos(a), y0 + ys * 0.004 + s * 0.6, r_h * math.sin(a))
        p1 = P3(r_o * math.cos(a), y0 + s, r_o * math.sin(a))
        cyl(p0, p1, 0.024 if big else 0.018, 0.0155 if big else 0.012, 6, 'M_Loco_Black', True, True)
    # ---- crank pin boss + pin, counterweight opposite
    if crank_r > 0:
        cx, cz = crank_r * math.cos(crank_ph), crank_r * math.sin(crank_ph)
        yb = y0 + ys * 0.08
        cyl(P3(cx, yb, cz), P3(cx, y0 + ys * 0.20, cz), 0.075, 0.075, 24, 'M_Loco_Black')           # boss on the rim plane
        cyl(P3(cx, y0 + ys * 0.20, cz), P3(cx, y0 + ys * pin_end, cz), 0.047, 0.047, 20, 'M_Loco_Steel')
        if pin_end > 0.40:
            cyl(P3(cx, y0 + ys * 0.292, cz), P3(cx, y0 + ys * 0.322, cz), 0.064, 0.064, 22, 'M_Loco_Steel')
            cyl(P3(cx, y0 + ys * 0.40, cz), P3(cx, y0 + ys * 0.43, cz), 0.060, 0.060, 22, 'M_Loco_Steel')
        cyl(P3(cx, y0 + ys * (pin_end - 0.032), cz), P3(cx, y0 + ys * pin_end, cz), 0.070, 0.070, 22, 'M_Loco_Steel')
        ring(P3(cx, y0 + ys * pin_end, cz), AX, 0.050, 0.010, 20, 5, 'M_Loco_Steel')
        ring(P3(cx, y0 + ys * 0.20, cz), AX, 0.058, 0.014, 20, 6, 'M_Loco_Steel')
        # spoke root pads near the pin to receive the pin boss
        cyl(P3(cx, yb - ys * 0.03, cz), P3(cx, yb + ys * 0.01, cz), 0.115, 0.115, 28, 'M_Loco_Black')
    if cw:
        # crescent counterweight: sector opposite the crank pin between hub and rim, standing proud of the spokes
        mid = crank_ph + math.pi
        poly = []
        n = 14
        sp = math.radians(38)
        ro, ri = r_rim_in + 0.02, R * 0.50
        for i in range(n + 1):
            a = mid - sp + 2 * sp * i / n
            poly.append((ro * math.cos(a), ro * math.sin(a)))
        for i in range(n + 1):
            a = mid + sp - 2 * sp * i / n
            poly.append((ri * math.cos(a), ri * math.sin(a)))
        # prism: u=x, v=z, w = u x v = -y  -> use offset sign
        prism(poly, P3(0, y0, 0), (1, 0, 0), (0, 0, 1), 0.062, 'M_Loco_Black', offset=-ys * 0.030)
        # lightening holes / bolt heads on the weight
        for i in range(4):
            a = mid - sp * 0.55 + sp * 1.1 * i / 3
            rr = (ro + ri) / 2
            rivet(P3(rr * math.cos(a), y0 + ys * 0.083, rr * math.sin(a)), (0, ys, 0), 0.026, 0.016, 'M_Loco_Steel')
    # rivets round the rim face
    rivet_ring(P3(0, y0 + ys * 0.0715, 0), AX, r_rim_in + 0.055, int(R * 38), 0.010, 0.008, 'M_Loco_Steel', ref=(1, 0, 0))


def wheelset(R, nspoke, big, crank_r=0.0, cw=True, name='Wheelset', ph_r=0.0, ph_l=math.pi / 2, axle_r=0.10, pin_end=0.335):
    part(name)
    # axle between the wheels, journal necks and end caps
    cyl(P3(0, -Y_W - 0.13, 0), P3(0, Y_W + 0.13, 0), axle_r, axle_r, 28, 'M_Loco_Steel')
    for s in (1, -1):
        cyl(P3(0, s * (Y_W + 0.135), 0), P3(0, s * (Y_W + 0.175), 0), axle_r * 1.05, axle_r * 0.8, 24, 'M_Loco_Steel')
    wheel(R, 1, nspoke, crank_r, ph_r, cw, 96, big, 'R', pin_end)
    wheel(R, -1, nspoke, crank_r, ph_l, cw, 96, big, 'L', pin_end)
    return CUR


# ------------------------------------------------------------------ rods
def arc_pts(cx, cz, r, a0, a1, n):
    return [(cx + r * math.cos(a0 + (a1 - a0) * i / n), cz + r * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]


def make_rod_profile(L, r0, r1, h0, h1, n=20):
    """Return CCW polygon list [(x,z)] of a rod: round big end at 0, round small end at L, waisted bar between."""
    a0 = math.asin(h0 / r0)
    a1 = math.asin(h1 / r1)
    pts = []
    # big end : from +a0 (upper junction) CCW around the back to -a0 (lower junction)
    for i in range(n * 2 + 1):
        a = a0 + (2 * math.pi - 2 * a0) * i / (n * 2)
        pts.append((r0 * math.cos(a), r0 * math.sin(a)))
    # lower edge toward small end
    # small end : from lower junction (angle -pi + ... ) CCW around the front : angles from pi+a1 ... 2pi ... wait go from  (pi + a1) -> (3pi - a1)? take the long way through 0
    for i in range(n * 2 + 1):
        a = -(math.pi - a1) + (2 * math.pi - 2 * a1) * i / (n * 2)
        pts.append((L + r1 * math.cos(a), r1 * math.sin(a)))
    return pts


def rod(L, r0, r1, thick=0.052, name='Rod', web=True, ys=0.0, m='M_Loco_Steel', flute=True, bolt=True, bore0=0.052, bore1=0.040, pivot=(0, 0, 0)):
    """Connecting rod flat in the XZ plane (extends along +x), thickness along y (centred on y=0).  I-section look via
    raised flanges + recessed web, boss rings and bolt heads at both ends.  Pivot (local origin) = big-end centre."""
    h0, h1 = r0 * 0.70, r1 * 0.80
    outline = make_rod_profile(L, r0, r1, h0, h1)
    # drop the duplicated junction points ordering problems: use convex-ish tessellation via prism
    bores = [[(bore0 * math.cos(2 * math.pi * k / 24), bore0 * math.sin(2 * math.pi * k / 24)) for k in range(24)],
             [(L + bore1 * math.cos(2 * math.pi * k / 24), bore1 * math.sin(2 * math.pi * k / 24)) for k in range(24)]]
    prism(outline, P3(0, 0, 0), (1, 0, 0), (0, 0, 1), thick * 0.55, m, holes=bores, offset=0.0)
    if flute:
        # two raised flanges along the rod (I-section)
        for sgn in (1, -1):
            x0 = r0 * 0.78
            x1 = L - r1 * 0.78
            z0a, z0b = sgn * (h0 - 0.018), sgn * (h1 - 0.018)
            poly = [(x0, z0a - 0.016), (x1, z0b - 0.014), (x1, z0b + 0.014), (x0, z0a + 0.016)] if sgn > 0 else [(x0, z0a - 0.016), (x0, z0a + 0.016), (x1, z0b + 0.014), (x1, z0b - 0.016)]
            # ensure CCW
            if sgn < 0:
                poly = poly[::-1]
            prism(poly, P3(0, 0, 0), (1, 0, 0), (0, 0, 1), thick, m, offset=0.0)
    # boss rings (raised) around both bores
    for cx, rr, bo in ((0.0, r0, bore0), (L, r1, bore1)):
        ring(P3(cx, 0.0, 0), (0, 1, 0), rr * 0.82, 0.014, 40, 6, m)
        cyl(P3(cx, -thick * 0.62, 0), P3(cx, thick * 0.62, 0), bo + 0.018, bo + 0.018, 28, 'M_Loco_Brass')
        # bearing cap bolts
    if bolt:
        for k in range(4):
            a = math.pi / 4 + k * math.pi / 2
            rr = r0 * 0.66
            rivet(P3(rr * math.cos(a), thick * 0.30, rr * math.sin(a)), (0, 1, 0), 0.020, 0.014, 'M_Loco_Steel')
        for k in range(3):
            a = math.pi / 2 + k * math.pi * 2 / 3
            rr = r1 * 0.62
            rivet(P3(L + rr * math.cos(a), thick * 0.30, rr * math.sin(a)), (0, 1, 0), 0.016, 0.012, 'M_Loco_Steel')
