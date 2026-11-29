"""Tender (6-wheel, riveted tank, coal bunker) + loco/tender link (exec'd after the other modules).

Tender spans x = 0.0 (rear beam face) .. 6.20 (front, at the cab gap).  Maroon tank with cream lining, coal heaped on top,
toolbox, fire irons, rear ladder, lamp brackets, 3 axles with leaf springs, brake gear.  Reference: 7ca25305...
"""

T_X0, T_X1 = 0.20, 6.15
T_ZB = 1.30                # tank floor
T_ZT = 2.78                # tank top (rim)
T_HW = 1.25                # half width of the tank body
COAL_Z = 3.45


def tender_body():
    part('Tender_Body')
    # frame: two plate frames, headstocks, stretchers
    for s in (1, -1):
        box(P3((T_X0 + T_X1) / 2, s * 0.62, 0.98), (T_X1 - T_X0 + 0.6, 0.040, 0.34), 'M_Loco_Black')
        box(P3((T_X0 + T_X1) / 2, s * 1.14, 1.22), (T_X1 - T_X0 + 0.55, 0.05, 0.12), 'M_Loco_Black')
    for x in np_range(T_X0 - 0.1, T_X1 + 0.5, 0.95):
        box(P3(x, 0, 1.06), (0.09, 2.30, 0.18), 'M_Loco_Black')
    # underframe water-tank lower belly plate and floor slab
    box(P3((T_X0 + T_X1) / 2, 0, T_ZB - 0.08), (T_X1 - T_X0 + 0.5, 2.50, 0.14), 'M_Loco_Black')

    # tank sides: panels with a raised border, cream line, rivet rows, vertical stiffeners (like the ref's lined panels)
    for s in (1, -1):
        y = s * T_HW
        panel = [(T_X0, T_ZB), (T_X1, T_ZB), (T_X1, T_ZT), (T_X0, T_ZT)]
        prism(panel, P3(0, y, 0), (1, 0, 0), (0, 0, 1), 0.04, 'M_Loco_Paint')
        # lining: outer cream rectangle + inner thin one
        for inset, wlin in ((0.16, 0.014), (0.215, 0.006)):
            ob = [(T_X0 + inset, T_ZB + inset), (T_X1 - inset, T_ZB + inset), (T_X1 - inset, T_ZT - inset), (T_X0 + inset, T_ZT - inset)]
            ih = [(T_X0 + inset + wlin, T_ZB + inset + wlin), (T_X1 - inset - wlin, T_ZB + inset + wlin), (T_X1 - inset - wlin, T_ZT - inset - wlin), (T_X0 + inset + wlin, T_ZT - inset - wlin)]
            prism(ob, P3(0, y + s * 0.0225, 0), (1, 0, 0), (0, 0, 1), 0.004, 'M_Loco_Cream', holes=[ih])
        # perimeter rivets
        rivet_line(P3(T_X0 + 0.08, y + s * 0.022, T_ZB + 0.08), P3(T_X1 - 0.08, y + s * 0.022, T_ZB + 0.08), (0, s, 0), 0.115, 0.014, 0.011, 'M_Loco_Steel')
        rivet_line(P3(T_X0 + 0.08, y + s * 0.022, T_ZT - 0.08), P3(T_X1 - 0.08, y + s * 0.022, T_ZT - 0.08), (0, s, 0), 0.115, 0.014, 0.011, 'M_Loco_Steel')
        rivet_line(P3(T_X0 + 0.08, y + s * 0.022, T_ZB + 0.08), P3(T_X0 + 0.08, y + s * 0.022, T_ZT - 0.08), (0, s, 0), 0.115, 0.014, 0.011, 'M_Loco_Steel')
        rivet_line(P3(T_X1 - 0.08, y + s * 0.022, T_ZB + 0.08), P3(T_X1 - 0.08, y + s * 0.022, T_ZT - 0.08), (0, s, 0), 0.115, 0.014, 0.011, 'M_Loco_Steel')
        # vertical butt straps
        for xs in (T_X0 + 1.95, T_X0 + 3.95):
            box(P3(xs, y + s * 0.026, (T_ZB + T_ZT) / 2), (0.075, 0.012, T_ZT - T_ZB - 0.3), 'M_Loco_Paint')
            rivet_line(P3(xs, y + s * 0.034, T_ZB + 0.2), P3(xs, y + s * 0.034, T_ZT - 0.2), (0, s, 0), 0.20, 0.012, 0.01, 'M_Loco_Steel')
        # top rim (cream coping) + rolled edge
        box(P3((T_X0 + T_X1) / 2, y, T_ZT + 0.012), (T_X1 - T_X0 + 0.04, 0.095, 0.034), 'M_Loco_Paint')
        box(P3((T_X0 + T_X1) / 2, y + s * 0.040, T_ZT + 0.012), (T_X1 - T_X0 + 0.04, 0.012, 0.024), 'M_Loco_Brass')
        # bottom angle
        box(P3((T_X0 + T_X1) / 2, y + s * 0.02, T_ZB - 0.02), (T_X1 - T_X0 + 0.04, 0.075, 0.05), 'M_Loco_Black')
        # tender number plate (brass) and a builder's oval
        box(P3(T_X0 + 3.10, y + s * 0.026, 2.30), (0.46, 0.006, 0.16), 'M_Loco_Brass')
        lathe([(-0.005, 0.0), (-0.005, 0.12), (0.005, 0.12), (0.005, 0.0)], P3(T_X0 + 3.10, y + s * 0.03, 1.80), (0, s, 0), 28, 'M_Loco_Brass', oval=(1.0, 0.6))
    # rear and front plates of the tank
    for xs, sg in ((T_X0, -1), (T_X1, 1)):
        prism([(-T_HW, T_ZB), (T_HW, T_ZB), (T_HW, T_ZT), (-T_HW, T_ZT)], P3(xs, 0, 0), (0, 1, 0), (0, 0, 1), 0.04, 'M_Loco_Paint')
        for inset, wlin in ((0.16, 0.014),):
            ob = [(-T_HW + inset, T_ZB + inset), (T_HW - inset, T_ZB + inset), (T_HW - inset, T_ZT - inset), (-T_HW + inset, T_ZT - inset)]
            ih = [(-T_HW + inset + wlin, T_ZB + inset + wlin), (T_HW - inset - wlin, T_ZB + inset + wlin), (T_HW - inset - wlin, T_ZT - inset - wlin), (-T_HW + inset + wlin, T_ZT - inset - wlin)]
            prism(ob, P3(xs + sg * 0.0225, 0, 0), (0, 1, 0), (0, 0, 1), 0.004, 'M_Loco_Cream', holes=[ih])
        rivet_line(P3(xs + sg * 0.022, -T_HW + 0.08, T_ZB + 0.08), P3(xs + sg * 0.022, T_HW - 0.08, T_ZB + 0.08), (sg, 0, 0), 0.115, 0.014, 0.011, 'M_Loco_Steel')
        rivet_line(P3(xs + sg * 0.022, -T_HW + 0.08, T_ZT - 0.08), P3(xs + sg * 0.022, T_HW - 0.08, T_ZT - 0.08), (sg, 0, 0), 0.115, 0.014, 0.011, 'M_Loco_Steel')

    # coal bunker walls + heaped coal (uneven mound of angular lumps)
    # raised bunker boards
    for s in (1, -1):
        box(P3((T_X0 + T_X1) / 2 + 1.1, s * (T_HW - 0.05), T_ZT + 0.18), (T_X1 - T_X0 - 2.2, 0.040, 0.32), 'M_Loco_Paint')
    box(P3(T_X0 + 0.72, 0, T_ZT + 0.18), (0.04, 2 * T_HW - 0.1, 0.32), 'M_Loco_Paint')
    box(P3(T_X1 - 0.10, 0, T_ZT + 0.33), (0.05, 2 * T_HW - 0.1, 0.66), 'M_Loco_Paint')       # bunker front wall facing the cab
    # tool boxes on the coal (ref shows two lidded boxes)
    box(P3(T_X0 + 2.00, -0.72, T_ZT + 0.55), (0.82, 0.55, 0.32), 'M_Loco_Black')
    box(P3(T_X0 + 2.00, -0.72, T_ZT + 0.74), (0.86, 0.58, 0.05), 'M_Loco_Paint')
    box(P3(T_X0 + 2.90, 0.52, T_ZT + 0.46), (0.70, 0.48, 0.28), 'M_Loco_Black')
    box(P3(T_X0 + 2.90, 0.52, T_ZT + 0.62), (0.74, 0.50, 0.05), 'M_Loco_Paint')
    # fire irons (poker, rake, shovel) lying along the coal
    for k, yy in enumerate((0.70, -0.20, -1.00)):
        cyl(P3(T_X0 + 1.2, yy, T_ZT + 0.50), P3(T_X0 + 3.0, yy - 0.03 * k, T_ZT + 0.62 + 0.02 * k), 0.016, 0.016, 8, 'M_Loco_Steel')
    box(P3(T_X0 + 3.05, 0.70, T_ZT + 0.62), (0.26, 0.18, 0.014), 'M_Loco_Steel')

    # water filler hatch with hinged lid at the rear, hand-hole
    lathe([(0.0, 0.0), (0.0, 0.36), (0.03, 0.365), (0.05, 0.34), (0.05, 0.0)], P3(T_X0 + 0.50, 0.62, T_ZT + 0.03), (0, 0, 1), 28, 'M_Loco_Black')
    lathe([(0.05, 0.0), (0.05, 0.34), (0.095, 0.30), (0.105, 0.0)], P3(T_X0 + 0.50, 0.62, T_ZT + 0.03), (0, 0, 1), 28, 'M_Loco_Paint')
    box(P3(T_X0 + 0.50, 0.62, T_ZT + 0.14), (0.05, 0.055, 0.045), 'M_Loco_Brass')
    # water scoop handle / brake column on the tender front-left corner
    cyl(P3(T_X1 - 0.30, 1.05, T_ZT + 0.0), P3(T_X1 - 0.30, 1.05, T_ZT + 0.70), 0.022, 0.022, 10, 'M_Loco_Brass')
    ring(P3(T_X1 - 0.30, 1.05, T_ZT + 0.70), (0, 0, 1), 0.12, 0.012, 24, 5, 'M_Loco_Black')

    # rear ladder (ref: left rear, vertical rails + rungs), grab rails, lamp irons
    for dy in (-0.98, -0.80):
        box(P3(T_X0 - 0.045, dy, (T_ZB + T_ZT + 0.2) / 2), (0.032, 0.032, T_ZT - T_ZB + 0.36), 'M_Loco_Steel')
    for k in range(7):
        box(P3(T_X0 - 0.045, -0.89, T_ZB + 0.12 + 0.24 * k), (0.025, 0.215, 0.028), 'M_Loco_Steel')
    # vertical handrail pillars at both rear corners with lamp bracket tops
    for s in (1, -1):
        tube(rounded_path([P3(T_X0 - 0.06, s * 1.00, T_ZB + 0.15), P3(T_X0 - 0.09, s * 1.00, T_ZT + 0.32), P3(T_X0 - 0.09, s * 1.19, T_ZT + 0.32), P3(T_X0 - 0.06, s * 1.19, T_ZB + 0.15)], 0.06, 4), 0.014, 8, 'M_Loco_Brass')
        box(P3(T_X0 - 0.075, s * 0.92, 2.22), (0.06, 0.12, 0.05), 'M_Loco_Black')
        oil_lamp(P3(T_X0 - 0.07, s * 0.92, 2.28), (-1, 0, 0), 1.0)
    # footsteps at the tender front for crew access
    for s in (1, -1):
        for k in range(3):
            box(P3(T_X1 + 0.20, s * (T_HW + 0.12), 0.62 + k * 0.36), (0.42, 0.30, 0.024), 'M_Loco_Steel')
    # tender rear buffer beam + hose + coupling
    buffer_beam(False, 0.0, 1.04, 2.42, 0.58)
    # chains / tail lamp iron on the beam
    box(P3(-0.06, 0, 1.40), (0.06, 0.08, 0.10), 'M_Loco_Black')
    # axle-box guards / leaf spring packs (one per axle per side), hangers & brake
    for ax in XT:
        for s in (1, -1):
            box(P3(ax, s * 0.64, 0.60), (0.32, 0.10, 0.36), 'M_Loco_Black')
            cyl(P3(ax, s * 0.66, 0.60), P3(ax, s * 0.725, 0.60), 0.085, 0.085, 20, 'M_Loco_Brass')
            for k in range(7):
                L = 1.32 - 0.16 * k
                box(P3(ax, s * 0.60, 0.92 + 0.017 * k), (L, 0.064, 0.014), 'M_Loco_Steel')
            box(P3(ax, s * 0.60, 1.05), (0.14, 0.10, 0.07), 'M_Loco_Black')
            for sx in (-1, 1):
                cyl(P3(ax + sx * 0.64, s * 0.60, 0.93), P3(ax + sx * 0.64, s * 0.60, 1.10), 0.013, 0.013, 8, 'M_Loco_Steel')
                box(P3(ax + sx * 0.66, s * 0.60, 0.78), (0.045, 0.045, 0.30), 'M_Loco_Black')
            for sx in (-1, 1):
                box(P3(ax + sx * 0.60, s * 0.77, 0.62), (0.10, 0.04, 0.34), 'M_Loco_Wood')
                box(P3(ax + sx * 0.60, s * 0.81, 0.62), (0.08, 0.025, 0.30), 'M_Loco_Steel')
        box(P3(ax, 0, 0.40), (0.12, 1.30, 0.12), 'M_Loco_Black')   # axle stretcher
    # brake pull rods and cylinder under the tender
    cyl(P3(XT[0] - 0.7, 0, 0.78), P3(XT[2] + 0.7, 0, 0.78), 0.025, 0.025, 10, 'M_Loco_Steel')
    cyl(P3(2.6, 0.15, 0.95), P3(3.4, 0.15, 0.95), 0.15, 0.15, 24, 'M_Loco_Black')


def coal_load():
    part('Tender_Coal')
    rnd = random.Random(4)
    m = 'M_Loco_Coal'
    # mound field: height h(x,y) sloping off to the edges, then many angular lumps (random convex tetra/hex pieces)
    def hfun(x, y):
        u = (x - (T_X0 + 0.9)) / (T_X1 - T_X0 - 1.5)
        v = y / (T_HW - 0.12)
        base = max(0.0, 1.0 - (abs(v) ** 2.6)) * max(0.0, math.sin(math.pi * max(0.0, min(1.0, u)))) ** 0.7
        return T_ZT + 0.20 + 0.78 * base
    nx, ny = 40, 14
    verts = {}
    bm = CUR.bm
    mi = CUR.mi(m)
    for i in range(nx + 1):
        for j in range(ny + 1):
            x = (T_X0 + 0.7) + (T_X1 - T_X0 - 0.95) * i / nx
            y = (-T_HW + 0.12) + (2 * T_HW - 0.24) * j / ny
            z = hfun(x, y)
            verts[(i, j)] = bm.verts.new((x + rnd.uniform(-0.025, 0.025), y + rnd.uniform(-0.025, 0.025), z + rnd.uniform(-0.05, 0.05)))
    for i in range(nx):
        for j in range(ny):
            _face([verts[(i, j)], verts[(i + 1, j)], verts[(i + 1, j + 1)], verts[(i, j + 1)]], mi, False)
    # lumps
    for n in range(520):
        x = rnd.uniform(T_X0 + 0.8, T_X1 - 0.35)
        y = rnd.uniform(-T_HW + 0.2, T_HW - 0.2)
        z = hfun(x, y)
        if z < T_ZT + 0.3:
            continue
        s = rnd.uniform(0.07, 0.17)
        pts = []
        for k in range(8):
            d = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-0.6, 1.0)))
            if d.length < 0.2:
                d = Vector((0.5, 0.3, 0.6))
            pts.append(P3(x, y, z + s * 0.4) + d.normalized() * s * rnd.uniform(0.7, 1.15))
        # hull via bmesh convex hull op
        vs = [bm.verts.new(p) for p in pts]
        res = bmesh.ops.convex_hull(bm, input=vs)
        for f in res['geom']:
            if isinstance(f, bmesh.types.BMFace):
                f.material_index = mi
                f.smooth = False
        for g in res.get('geom_interior', []):
            if isinstance(g, bmesh.types.BMVert) and g.is_valid:
                try:
                    bm.verts.remove(g)
                except Exception:
                    pass


def coupling_bellows():
    """loco-tender link: drawbar, safety links and the footplate fall-plate with bellows hood"""
    part('Loco_Body')
    # drawbar between the drag box and the tender front headstock
    cyl(P3(6.30, 0, 1.02), P3(6.15, 0, 1.02), 0.05, 0.05, 14, 'M_Loco_Steel')
    # fall-plate (footplate bridge) + safety chains
    box(P3(6.38, 0, 1.52), (0.34, 1.84, 0.028), 'M_Loco_Steel')
    for s in (1, -1):
        tube(rounded_path([P3(6.55, s * 0.50, 0.88), P3(6.35, s * 0.50, 0.70), P3(6.18, s * 0.50, 0.86)], 0.05, 4), 0.012, 6, 'M_Loco_Steel')
    # cab-tender rubber bellows frame (half-height, as a gangway curtain)
    for s in (1, -1):
        box(P3(6.35, s * 1.12, 2.30), (0.10, 0.07, 1.60), 'M_Loco_Black')
