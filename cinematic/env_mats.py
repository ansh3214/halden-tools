"""Environment materials for the arrival shots (Cycles, procedural, night/snow look).  exec()'d by arrival_scene.py after cine_lib.py.
Convention: terrain meshes carry UV.x = snow amount (0..1) and UV.y = forest density (0..1)."""
import bpy, math

# ------------------------------------------------------------------------------------------------- small helpers
def mixc(nt, fac, a, b, x=0, y=0):
    """RGBA mix node; a/b can be sockets or (r,g,b,a) tuples; returns the colour output socket."""
    n = nt.nodes.new('ShaderNodeMix')
    n.data_type = 'RGBA'
    n.location = (x, y)
    if hasattr(fac, 'node'):
        nt.links.new(fac, n.inputs[0])
    else:
        n.inputs[0].default_value = fac
    for i, v in ((6, a), (7, b)):
        if hasattr(v, 'node'):
            nt.links.new(v, n.inputs[i])
        else:
            n.inputs[i].default_value = v
    return n.outputs[2]


def mixf(nt, fac, a, b):
    n = nt.nodes.new('ShaderNodeMix')
    n.data_type = 'FLOAT'
    if hasattr(fac, 'node'):
        nt.links.new(fac, n.inputs[0])
    else:
        n.inputs[0].default_value = fac
    for i, v in ((2, a), (3, b)):
        if hasattr(v, 'node'):
            nt.links.new(v, n.inputs[i])
        else:
            n.inputs[i].default_value = v
    return n.outputs[0]


def mth(nt, op, a, b=None, clamp=False, c=None):
    n = nt.nodes.new('ShaderNodeMath')
    n.operation = op
    n.use_clamp = clamp
    for i, v in enumerate((a, b, c)):
        if v is None:
            continue
        if hasattr(v, 'node'):
            nt.links.new(v, n.inputs[i])
        else:
            n.inputs[i].default_value = v
    return n.outputs[0]


def sstep(nt, x, e0, e1):
    """smoothstep via map range (clamped)."""
    n = nt.nodes.new('ShaderNodeMapRange')
    n.interpolation_type = 'SMOOTHSTEP'
    n.clamp = True
    nt.links.new(x, n.inputs['Value']) if hasattr(x, 'node') else None
    n.inputs['From Min'].default_value = e0
    n.inputs['From Max'].default_value = e1
    n.inputs['To Min'].default_value = 0.0
    n.inputs['To Max'].default_value = 1.0
    return n.outputs['Result']


def noise3(nt, vec, scale, detail=5.0, rough=0.55, distort=0.0):
    n = nt.nodes.new('ShaderNodeTexNoise')
    n.noise_dimensions = '3D'
    n.inputs['Scale'].default_value = scale
    n.inputs['Detail'].default_value = detail
    n.inputs['Roughness'].default_value = rough
    n.inputs['Distortion'].default_value = distort
    nt.links.new(vec, n.inputs['Vector'])
    return n.outputs['Fac']


def sep(nt, vec):
    s = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(vec, s.inputs[0])
    return s.outputs[0], s.outputs[1], s.outputs[2]


def comb(nt, x, y, z):
    c = nt.nodes.new('ShaderNodeCombineXYZ')
    for i, v in enumerate((x, y, z)):
        if hasattr(v, 'node'):
            nt.links.new(v, c.inputs[i])
        else:
            c.inputs[i].default_value = v
    return c.outputs[0]


def scaled_vec(nt, vec, sx, sy, sz):
    m = nt.nodes.new('ShaderNodeMapping')
    m.inputs['Scale'].default_value = (sx, sy, sz)
    nt.links.new(vec, m.inputs['Vector'])
    return m.outputs[0]


# ------------------------------------------------------------------------------------------------- masonry (triplanar bricks)
def _brick(nt, vec2, bw, bh, c1, c2, mortar, msize, scale=1.0):
    b = nt.nodes.new('ShaderNodeTexBrick')
    b.offset = 0.5
    b.offset_frequency = 2
    b.squash = 1.0
    b.squash_frequency = 2
    b.inputs['Scale'].default_value = scale
    b.inputs['Brick Width'].default_value = bw
    b.inputs['Row Height'].default_value = bh
    b.inputs['Mortar Size'].default_value = msize
    b.inputs['Mortar Smooth'].default_value = 0.12
    b.inputs['Color1'].default_value = c1
    b.inputs['Color2'].default_value = c2
    b.inputs['Mortar'].default_value = mortar
    nt.links.new(vec2, b.inputs['Vector'])
    return b.outputs['Color'], b.outputs['Fac']


def masonry_material(name='M_Masonry', bw=0.62, bh=0.30, snow=1.0, soot=0.0, depth_soot=False, tint=1.0, rough=0.82, bump=1.0):
    """Dry-stone / ashlar masonry, triplanar in OBJECT space (meters). Snow on up-facing surfaces, dark staining, moss-free."""
    m, nt = new_mat(name)
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    bs = nt.nodes.new('ShaderNodeBsdfPrincipled')
    nt.links.new(bs.outputs[0], out.inputs[0])
    tc = nt.nodes.new('ShaderNodeTexCoord')
    ob = tc.outputs['Object']
    nrm = tc.outputs['Normal']
    ox, oy, oz = sep(nt, ob)
    nx, ny, nz = sep(nt, nrm)
    sx = comb(nt, ox, oz, 0.0)        # facing +-Y walls  -> project (x, z)
    sy = comb(nt, oy, oz, 0.0)        # facing +-X faces  -> project (y, z)
    sz = comb(nt, ox, oy, 0.0)        # facing +-Z tops   -> project (x, y)
    c1 = (0.105 * tint, 0.108 * tint, 0.118 * tint, 1)
    c2 = (0.058 * tint, 0.060 * tint, 0.068 * tint, 1)
    mort = (0.020, 0.021, 0.024, 1)
    cA, fA = _brick(nt, sx, bw, bh, c1, c2, mort, 0.028)
    cB, fB = _brick(nt, sy, bw, bh, c1, c2, mort, 0.028)
    cC, fC = _brick(nt, sz, bw * 1.5, bh * 3.0, c1, c2, mort, 0.03)
    wx = mth(nt, 'POWER', mth(nt, 'ABSOLUTE', nx), 4.0)
    wy = mth(nt, 'POWER', mth(nt, 'ABSOLUTE', ny), 4.0)
    wz = mth(nt, 'POWER', mth(nt, 'ABSOLUTE', nz), 4.0)
    tot = mth(nt, 'ADD', mth(nt, 'ADD', wx, wy), wz)
    # colour = (cA*wy + cB*wx + cC*wz)/tot   (A projects x,z -> faces +-Y)
    f1 = mth(nt, 'DIVIDE', wx, mth(nt, 'ADD', wx, wy, clamp=False))        # B vs A
    col_ab = mixc(nt, f1, cA, cB)
    fz = mth(nt, 'DIVIDE', wz, tot, clamp=True)
    col = mixc(nt, fz, col_ab, cC)
    fh_ab = mixf(nt, f1, fA, fB)
    fh = mixf(nt, fz, fh_ab, fC)
    # large scale mottling + dirt
    nb = noise3(nt, ob, 0.35, 5.0, 0.6)
    nm = noise3(nt, ob, 3.2, 6.0, 0.55)
    col = mixc(nt, mth(nt, 'MULTIPLY', sstep(nt, nb, 0.35, 0.7), 0.55), col, (0.012, 0.012, 0.014, 1))   # dark staining
    col = mixc(nt, mth(nt, 'MULTIPLY', sstep(nt, nm, 0.55, 0.8), 0.25), col, (0.16, 0.16, 0.17, 1))         # pale weathering
    if soot > 0:
        sc_ = mth(nt, 'MULTIPLY', sstep(nt, noise3(nt, ob, 1.1, 4.0), 0.3, 0.7), soot, clamp=True)
        col = mixc(nt, sc_, col, (0.004, 0.004, 0.005, 1))
    if depth_soot:                         # tunnel lining: blacker the deeper (more -x) - uses object X (bore runs x -184.8 .. -148.8)
        dpt = sstep(nt, mth(nt, 'MULTIPLY', ox, -1.0), 148.8, 175.0)
        col = mixc(nt, mth(nt, 'MULTIPLY', dpt, 0.85), col, (0.003, 0.003, 0.004, 1))
    # snow: world-space normal z (so it follows the actual surface), broken up by noise
    geo = nt.nodes.new('ShaderNodeNewGeometry')
    _, _, gz = sep(nt, geo.outputs['Normal'])
    sn_noise = noise3(nt, geo.outputs['Position'], 2.4, 5.0, 0.6)
    snm = mth(nt, 'MULTIPLY', sstep(nt, mth(nt, 'ADD', gz, mth(nt, 'MULTIPLY', mth(nt, 'SUBTRACT', sn_noise, 0.5), 0.55)), 0.62, 0.9), snow, clamp=True)
    sn_tone = sstep(nt, noise3(nt, geo.outputs['Position'], 1.3, 5.0, 0.6), 0.40, 0.60)
    snow_col = mixc(nt, sn_tone, (0.12, 0.15, 0.21, 1), (0.27, 0.31, 0.41, 1))      # cool shadowed pockets to lit powder, not flat white
    col = mixc(nt, snm, col, snow_col)
    nt.links.new(col, bs.inputs['Base Color'])
    rgh = mixf(nt, snm, mixf(nt, sstep(nt, nm, 0.3, 0.8), rough - 0.12, rough + 0.1), 0.62)
    nt.links.new(rgh, bs.inputs['Roughness'])
    bp = nt.nodes.new('ShaderNodeBump')
    bp.inputs['Strength'].default_value = 0.9 * bump
    bp.inputs['Distance'].default_value = 0.02
    hh = mth(nt, 'ADD', mth(nt, 'MULTIPLY', fh, 1.0), mth(nt, 'MULTIPLY', noise3(nt, ob, 22.0, 4.0), 0.35))
    drift = mth(nt, 'ADD', mth(nt, 'MULTIPLY', noise3(nt, ob, 2.6, 6.0, 0.6), 2.4), mth(nt, 'MULTIPLY', noise3(nt, ob, 140.0, 3.0), 0.40))
    hh = mixf(nt, mth(nt, 'MULTIPLY', snm, 0.85, clamp=True), hh, drift)     # snow-covered faces get soft drift relief, not brick
    nt.links.new(hh, bp.inputs['Height'])
    nt.links.new(bp.outputs[0], bs.inputs['Normal'])
    return m


# ------------------------------------------------------------------------------------------------- terrain
def terrain_material(name='M_Terrain'):
    m, nt = new_mat(name)
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    bs = nt.nodes.new('ShaderNodeBsdfPrincipled')
    nt.links.new(bs.outputs[0], out.inputs[0])
    tc = nt.nodes.new('ShaderNodeTexCoord')
    u, v, _ = sep(nt, tc.outputs['UV'])
    pos = tc.outputs['Generated'] if False else nt.nodes.new('ShaderNodeNewGeometry').outputs['Position']
    px, py, pz = sep(nt, pos)
    # rock: strata stretched in z + large scale value variation
    st = noise3(nt, scaled_vec(nt, pos, 0.06, 0.06, 0.9), 1.0, 6.0, 0.6, 0.3)
    st2 = noise3(nt, pos, 0.5, 6.0, 0.6)
    rock = mixc(nt, sstep(nt, st, 0.30, 0.66), (0.026, 0.029, 0.038, 1), (0.085, 0.090, 0.103, 1))
    rock = mixc(nt, mth(nt, 'MULTIPLY', sstep(nt, st2, 0.30, 0.68), 0.55), rock, (0.010, 0.009, 0.011, 1))
    # forest floor
    floor = mixc(nt, sstep(nt, noise3(nt, pos, 0.9, 4.0), 0.4, 0.7), (0.012, 0.011, 0.010, 1), (0.025, 0.022, 0.018, 1))
    base = mixc(nt, sstep(nt, v, 0.25, 0.75), rock, floor)
    # snow (UV.x amount, broken by noise); less under dense canopy
    sn_n = noise3(nt, pos, 1.3, 6.0, 0.6)
    snow_amt = mth(nt, 'ADD', u, mth(nt, 'MULTIPLY', mth(nt, 'SUBTRACT', sn_n, 0.5), 0.55))
    snow_amt = mth(nt, 'SUBTRACT', snow_amt, mth(nt, 'MULTIPLY', v, 0.18))
    sm = sstep(nt, snow_amt, 0.36, 0.62)
    snow_col = mixc(nt, sstep(nt, noise3(nt, pos, 0.25, 3.0), 0.3, 0.7), (0.17, 0.18, 0.21, 1), (0.23, 0.245, 0.28, 1))
    col = mixc(nt, sm, base, snow_col)
    nt.links.new(col, bs.inputs['Base Color'])
    nt.links.new(mixf(nt, sm, 0.86, 0.55), bs.inputs['Roughness'])
    try:
        bs.inputs['Subsurface Weight'].default_value = 0.0
    except Exception:
        pass
    # bump: wind ripples + fine grain on snow, craggy on rock
    bp = nt.nodes.new('ShaderNodeBump')
    bp.inputs['Distance'].default_value = 0.06
    hsnow = mth(nt, 'ADD', mth(nt, 'MULTIPLY', noise3(nt, pos, 2.2, 4.0), 0.8), mth(nt, 'MULTIPLY', noise3(nt, pos, 30.0, 3.0), 0.25))
    hrock = mth(nt, 'MULTIPLY', noise3(nt, pos, 3.0, 6.0, 0.62), 1.0)
    bp.inputs['Strength'].default_value = 0.9
    nt.links.new(mixf(nt, sm, hrock, hsnow), bp.inputs['Height'])
    nt.links.new(bp.outputs[0], bs.inputs['Normal'])
    return m


# ------------------------------------------------------------------------------------------------- rocks / boulders (instanced)
def rock_material(name='M_Rock'):
    m, nt = new_mat(name)
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    bs = nt.nodes.new('ShaderNodeBsdfPrincipled')
    nt.links.new(bs.outputs[0], out.inputs[0])
    tc = nt.nodes.new('ShaderNodeTexCoord')
    ob = tc.outputs['Object']
    geo = nt.nodes.new('ShaderNodeNewGeometry')
    oi = nt.nodes.new('ShaderNodeObjectInfo')
    rnd = oi.outputs['Random']
    big = noise3(nt, ob, 0.8, 5.0, 0.6)
    fine = noise3(nt, ob, 6.0, 6.0, 0.6)
    tintc = mixc(nt, rnd, (0.040, 0.044, 0.054, 1), (0.070, 0.066, 0.064, 1))
    col = mixc(nt, sstep(nt, big, 0.35, 0.7), tintc, (0.016, 0.017, 0.020, 1))
    col = mixc(nt, mth(nt, 'MULTIPLY', sstep(nt, fine, 0.55, 0.8), 0.4), col, (0.14, 0.14, 0.15, 1))
    _, _, gz = sep(nt, geo.outputs['Normal'])
    snm = sstep(nt, mth(nt, 'ADD', gz, mth(nt, 'MULTIPLY', mth(nt, 'SUBTRACT', noise3(nt, geo.outputs['Position'], 1.6, 5.0), 0.5), 0.5)), 0.5, 0.85)
    col = mixc(nt, snm, col, (0.62, 0.68, 0.82, 1))
    nt.links.new(col, bs.inputs['Base Color'])
    nt.links.new(mixf(nt, snm, 0.8, 0.6), bs.inputs['Roughness'])
    bp = nt.nodes.new('ShaderNodeBump')
    bp.inputs['Strength'].default_value = 0.8
    bp.inputs['Distance'].default_value = 0.04
    nt.links.new(mth(nt, 'ADD', fine, mth(nt, 'MULTIPLY', noise3(nt, ob, 25.0, 3.0), 0.3)), bp.inputs['Height'])
    nt.links.new(bp.outputs[0], bs.inputs['Normal'])
    return m


# ------------------------------------------------------------------------------------------------- trees
def bark_material(name='M_Bark', tint=0):
    """tint 0 = spruce/fir (dark brown-grey), 1 = pine (warmer), 2 = birch (pale with dark marks)."""
    m, nt = new_mat(name)
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    bs = nt.nodes.new('ShaderNodeBsdfPrincipled')
    nt.links.new(bs.outputs[0], out.inputs[0])
    tc = nt.nodes.new('ShaderNodeTexCoord')
    ob = tc.outputs['Object']
    geo = nt.nodes.new('ShaderNodeNewGeometry')
    streak = noise3(nt, scaled_vec(nt, ob, 5.0, 5.0, 0.35), 4.0, 6.0, 0.6)       # long vertical furrows
    if tint == 2:
        base = mixc(nt, sstep(nt, streak, 0.4, 0.7), (0.42, 0.42, 0.40, 1), (0.10, 0.09, 0.09, 1))
        marks = sstep(nt, noise3(nt, scaled_vec(nt, ob, 6.0, 6.0, 1.0), 9.0, 2.0), 0.58, 0.7)
        base = mixc(nt, mth(nt, 'MULTIPLY', marks, 0.85), base, (0.02, 0.02, 0.02, 1))
        rgh = 0.55
    elif tint == 1:
        base = mixc(nt, sstep(nt, streak, 0.35, 0.7), (0.060, 0.030, 0.018, 1), (0.020, 0.012, 0.008, 1))
        rgh = 0.9
    else:
        base = mixc(nt, sstep(nt, streak, 0.35, 0.7), (0.034, 0.028, 0.024, 1), (0.010, 0.008, 0.007, 1))
        rgh = 0.92
    _, _, gz = sep(nt, geo.outputs['Normal'])
    snm = sstep(nt, mth(nt, 'ADD', gz, mth(nt, 'MULTIPLY', mth(nt, 'SUBTRACT', noise3(nt, geo.outputs['Position'], 3.0, 5.0), 0.5), 0.5)), 0.72, 0.95)
    col = mixc(nt, mth(nt, 'MULTIPLY', snm, 0.9), base, (0.60, 0.66, 0.80, 1))
    nt.links.new(col, bs.inputs['Base Color'])
    nt.links.new(mixf(nt, snm, rgh, 0.6), bs.inputs['Roughness'])
    bp = nt.nodes.new('ShaderNodeBump')
    bp.inputs['Strength'].default_value = 1.0
    bp.inputs['Distance'].default_value = 0.03
    nt.links.new(streak, bp.inputs['Height'])
    nt.links.new(bp.outputs[0], bs.inputs['Normal'])
    return m


def needle_material(name='M_Needles', warm=0.0):
    """Conifer foliage on flat blades: dark blue-green, per-instance tint, heavy snow on whatever faces up (the camera-facing side)."""
    m, nt = new_mat(name)
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    bs = nt.nodes.new('ShaderNodeBsdfPrincipled')
    nt.links.new(bs.outputs[0], out.inputs[0])
    geo = nt.nodes.new('ShaderNodeNewGeometry')
    oi = nt.nodes.new('ShaderNodeObjectInfo')
    pos = geo.outputs['Position']
    rnd = oi.outputs['Random']
    var = noise3(nt, pos, 1.7, 4.0)
    green = mixc(nt, rnd, (0.010, 0.026, 0.020, 1), (0.016, 0.030, 0.028 + 0.0 * warm, 1))
    green = mixc(nt, sstep(nt, var, 0.3, 0.75), green, (0.006, 0.014, 0.012, 1))
    _, _, gz = sep(nt, geo.outputs['Normal'])
    nzs = mth(nt, 'ADD', gz, mth(nt, 'MULTIPLY', mth(nt, 'SUBTRACT', noise3(nt, pos, 2.6, 5.0, 0.6), 0.5), 0.7))
    snm = sstep(nt, nzs, 0.62, 0.98)
    snm = mth(nt, 'MULTIPLY', snm, mixf(nt, rnd, 0.45, 0.85))
    col = mixc(nt, snm, green, (0.30, 0.33, 0.40, 1))
    nt.links.new(col, bs.inputs['Base Color'])
    nt.links.new(mixf(nt, snm, 0.62, 0.55), bs.inputs['Roughness'])
    try:
        bs.inputs['Sheen Weight'].default_value = 0.4
    except Exception:
        pass
    return m
