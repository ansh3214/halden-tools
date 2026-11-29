"""Polish materials for the arrival shots (exec'd into arrival_scene.py's namespace, after cine_lib.py and env_mats.py).
Adds: railcar_paint() - lacquered maroon enamel with vertical rain streaks, lower-body road grime, chipped edges.
"""


def railcar_paint(name='L_RailcarPaint', base=(0.135, 0.030, 0.036), snow=0.55):
    m, nt = new_mat(name)
    out = _n(nt, 'ShaderNodeOutputMaterial', 2200, 0)
    bs = _n(nt, 'ShaderNodeBsdfPrincipled', 1900, 0)
    _l(nt, bs, 0, out, 0)
    tc = _n(nt, 'ShaderNodeTexCoord', -1500, 0)
    obj = tc.outputs['Object']
    sx = _n(nt, 'ShaderNodeSeparateXYZ', -1300, 0)
    nt.links.new(obj, sx.inputs[0])
    # broad, low-contrast sun-fade (never blotchy): 0.88..1.0 multiplier
    n_fade = _noise(nt, -1100, 400, 0.35, 3, 0.5, obj)
    fade = _ramp(nt, -800, 400, [(0.35, (0.86, 0.86, 0.86, 1)), (0.65, (1.0, 1.0, 1.0, 1))])
    _l(nt, n_fade, 'Fac', fade, 0)
    # vertical rain streaks: noise stretched along Z
    stretch = _n(nt, 'ShaderNodeVectorMath', -1300, -300, operation='MULTIPLY')
    stretch.inputs[1].default_value = (11.0, 11.0, 0.35)
    nt.links.new(obj, stretch.inputs[0])
    n_str = _noise(nt, -1100, -300, 1.0, 5, 0.6, stretch.outputs[0])
    streak = _ramp(nt, -800, -300, [(0.45, (0, 0, 0, 1)), (0.72, (1, 1, 1, 1))])
    _l(nt, n_str, 'Fac', streak, 0)
    # lower-body road grime: strongest near the sill (low object Z), fading up
    gr = _n(nt, 'ShaderNodeMapRange', -1100, -650, clamp=True)
    gr.inputs['From Min'].default_value = 0.4
    gr.inputs['From Max'].default_value = 2.2
    gr.inputs['To Min'].default_value = 1.0
    gr.inputs['To Max'].default_value = 0.0
    _l(nt, sx, 2, gr, 'Value')
    n_gr = _noise(nt, -1100, -900, 7.0, 4, 0.55, obj)
    gmask = _n(nt, 'ShaderNodeMath', -800, -700, operation='MULTIPLY', use_clamp=True)
    _l(nt, gr, 0, gmask, 0)
    _l(nt, n_gr, 'Fac', gmask, 1)
    gm2 = _n(nt, 'ShaderNodeMath', -600, -700, operation='MULTIPLY', use_clamp=True)
    _l(nt, gmask, 0, gm2, 0)
    gm2.inputs[1].default_value = 1.6
    # ---- colour: base * fade -> rain streaks -> grime -> crevice AO -> chipped edges -> snow dusting
    c0 = _n(nt, 'ShaderNodeMix', -400, 200, data_type='RGBA', blend_type='MULTIPLY')
    c0.inputs[0].default_value = 1.0
    c0.inputs[6].default_value = (base[0], base[1], base[2], 1)
    _l(nt, fade, 0, c0, 7)
    c1 = _n(nt, 'ShaderNodeMix', -150, 200, data_type='RGBA', blend_type='MIX')
    c1.inputs[7].default_value = (base[0] * 0.35, base[1] * 0.35, base[2] * 0.35, 1)
    sk = _n(nt, 'ShaderNodeMath', -400, -50, operation='MULTIPLY', use_clamp=True)
    _l(nt, streak, 0, sk, 0)
    sk.inputs[1].default_value = 0.40
    _l(nt, sk, 0, c1, 0)
    _l(nt, c0, 2, c1, 6)
    c2 = _n(nt, 'ShaderNodeMix', 100, 200, data_type='RGBA', blend_type='MIX')
    c2.inputs[7].default_value = (0.032, 0.029, 0.027, 1)
    _l(nt, gm2, 0, c2, 0)
    _l(nt, c1, 2, c2, 6)
    ao = _n(nt, 'ShaderNodeAmbientOcclusion', -400, -1000)
    ao.inputs['Distance'].default_value = 0.30
    ao.samples = 8
    aoi = _n(nt, 'ShaderNodeMath', -150, -1000, operation='SUBTRACT', use_clamp=True)
    aoi.inputs[0].default_value = 1.0
    _l(nt, ao, 'AO', aoi, 1)
    aos = _n(nt, 'ShaderNodeMath', 50, -1000, operation='MULTIPLY', use_clamp=True)
    _l(nt, aoi, 0, aos, 0)
    aos.inputs[1].default_value = 1.4
    c3 = _n(nt, 'ShaderNodeMix', 350, 200, data_type='RGBA', blend_type='MIX')
    c3.inputs[7].default_value = (0.004, 0.004, 0.005, 1)
    _l(nt, aos, 0, c3, 0)
    _l(nt, c2, 2, c3, 6)
    # chipped edges: worn back to dull primer, not bright metal
    bev = _n(nt, 'ShaderNodeBevel', -1100, -1200)
    bev.samples = 6
    bev.inputs['Radius'].default_value = 0.010
    geo = _n(nt, 'ShaderNodeNewGeometry', -1100, -1400)
    dt = _n(nt, 'ShaderNodeVectorMath', -850, -1300, operation='DOT_PRODUCT')
    _l(nt, bev, 0, dt, 0)
    _l(nt, geo, 1, dt, 1)
    er = _ramp(nt, -650, -1300, [(0.965, (1, 1, 1, 1)), (0.997, (0, 0, 0, 1))])
    _l(nt, dt, 'Value', er, 0)
    n_chip = _noise(nt, -850, -1550, 40.0, 3, 0.6, obj)
    chip = _ramp(nt, -650, -1550, [(0.40, (0, 0, 0, 1)), (0.55, (1, 1, 1, 1))])
    _l(nt, n_chip, 'Fac', chip, 0)
    em = _n(nt, 'ShaderNodeMath', -400, -1400, operation='MULTIPLY', use_clamp=True)
    _l(nt, er, 0, em, 0)
    _l(nt, chip, 0, em, 1)
    c4 = _n(nt, 'ShaderNodeMix', 600, 200, data_type='RGBA', blend_type='MIX')
    c4.inputs[7].default_value = (0.070, 0.058, 0.050, 1)
    _l(nt, em, 0, c4, 0)
    _l(nt, c3, 2, c4, 6)
    # soft snow dusting on up-facing surfaces (fine grain, no hard speckle)
    zz = _n(nt, 'ShaderNodeSeparateXYZ', -850, -1800)
    _l(nt, geo, 1, zz, 0)
    up = _ramp(nt, -650, -1800, [(0.70, (0, 0, 0, 1)), (0.96, (1, 1, 1, 1))])
    _l(nt, zz, 'Z', up, 0)
    n_sn = _noise(nt, -850, -2050, 16.0, 4, 0.55, obj)
    snr = _ramp(nt, -650, -2050, [(0.42, (0, 0, 0, 1)), (0.60, (1, 1, 1, 1))])
    _l(nt, n_sn, 'Fac', snr, 0)
    sm = _n(nt, 'ShaderNodeMath', -400, -1900, operation='MULTIPLY', use_clamp=True)
    _l(nt, up, 0, sm, 0)
    _l(nt, snr, 0, sm, 1)
    sm2 = _n(nt, 'ShaderNodeMath', -200, -1900, operation='MULTIPLY', use_clamp=True)
    _l(nt, sm, 0, sm2, 0)
    sm2.inputs[1].default_value = snow
    c5 = _n(nt, 'ShaderNodeMix', 850, 200, data_type='RGBA', blend_type='MIX')
    c5.inputs[7].default_value = (0.26, 0.30, 0.40, 1)
    _l(nt, sm2, 0, c5, 0)
    _l(nt, c4, 2, c5, 6)
    nt.links.new(c5.outputs[2], bs.inputs['Base Color'])
    # ---- surface response: lacquer (clearcoat) that goes dull where streaked, grimy, chipped or snowy
    r0 = _n(nt, 'ShaderNodeMath', 1100, -200, operation='MULTIPLY', use_clamp=True)
    _l(nt, streak, 0, r0, 0)
    r0.inputs[1].default_value = 0.22
    r1 = _n(nt, 'ShaderNodeMath', 1300, -200, operation='ADD', use_clamp=True)
    _l(nt, r0, 0, r1, 0)
    r1.inputs[1].default_value = 0.30
    rg = _n(nt, 'ShaderNodeMix', 1500, -200, data_type='FLOAT', blend_type='MIX')
    _l(nt, gm2, 0, rg, 0)
    _l(nt, r1, 0, rg, 2)
    rg.inputs[3].default_value = 0.85
    rs = _n(nt, 'ShaderNodeMix', 1650, -200, data_type='FLOAT', blend_type='MIX')
    _l(nt, sm2, 0, rs, 0)
    _l(nt, rg, 0, rs, 2)
    rs.inputs[3].default_value = 0.75
    re_ = _n(nt, 'ShaderNodeMix', 1800, -200, data_type='FLOAT', blend_type='MIX')
    _l(nt, em, 0, re_, 0)
    _l(nt, rs, 0, re_, 2)
    re_.inputs[3].default_value = 0.55
    nt.links.new(re_.outputs[0], bs.inputs['Roughness'])
    cw = _n(nt, 'ShaderNodeMath', 1650, -500, operation='SUBTRACT', use_clamp=True)
    cw.inputs[0].default_value = 0.45
    _l(nt, gm2, 0, cw, 1)
    cw2 = _n(nt, 'ShaderNodeMath', 1800, -500, operation='MULTIPLY', use_clamp=True)
    _l(nt, cw, 0, cw2, 0)
    inv_sn = _n(nt, 'ShaderNodeMath', 1650, -650, operation='SUBTRACT', use_clamp=True)
    inv_sn.inputs[0].default_value = 1.0
    _l(nt, sm2, 0, inv_sn, 1)
    _l(nt, inv_sn, 0, cw2, 1)
    for nm, val in (('Coat Weight', None), ('Coat Roughness', 0.10)):
        if nm in bs.inputs:
            if val is None:
                nt.links.new(cw2.outputs[0], bs.inputs[nm])
            else:
                bs.inputs[nm].default_value = val
    # fine orange-peel micro bump + bevel normal (no blotchy large-scale relief)
    peel = _noise(nt, 1300, -900, 260.0, 2, 0.5, obj)
    bp = _n(nt, 'ShaderNodeBump', 1500, -900)
    bp.inputs['Strength'].default_value = 0.05
    bp.inputs['Distance'].default_value = 0.002
    _l(nt, peel, 'Fac', bp, 'Height')
    _l(nt, bev, 0, bp, 'Normal')
    # panel seams every 0.92 m with a rivet row down each seam (grooves + domes via bump, no geometry)
    ax = mth(nt, 'ABSOLUTE', mth(nt, 'SINE', mth(nt, 'MULTIPLY', sx.outputs[0], math.pi / 0.92)))
    seam = mth(nt, 'SUBTRACT', 1.0, sstep(nt, ax, 0.0, 0.050))
    band = mth(nt, 'SUBTRACT', 1.0, sstep(nt, ax, 0.0, 0.14))
    az = mth(nt, 'ABSOLUTE', mth(nt, 'SINE', mth(nt, 'MULTIPLY', sx.outputs[2], math.pi / 0.16)))
    rivet = mth(nt, 'MULTIPLY', band, mth(nt, 'SUBTRACT', 1.0, sstep(nt, az, 0.0, 0.40)))
    hgt = mth(nt, 'SUBTRACT', mth(nt, 'MULTIPLY', rivet, 0.55), mth(nt, 'MULTIPLY', seam, 0.9))
    bp2 = _n(nt, 'ShaderNodeBump', 1700, -900)
    bp2.inputs['Strength'].default_value = 2.5
    bp2.inputs['Distance'].default_value = 0.012
    nt.links.new(hgt, bp2.inputs['Height'])
    _l(nt, bp, 0, bp2, 'Normal')
    _l(nt, bp2, 0, bs, 'Normal')
    return m


def window_glow_v2(strength=7.0, seed=0.0, name='L_WindowGlow2'):
    """Lived-in lit windows: warm interior gradient (dim ceiling, bright mid), per-window curtain drop,
    mullions, per-window brightness/colour variation, plus a glossy glass layer so the panes reflect the night."""
    m, nt = new_mat(name)
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    add = nt.nodes.new('ShaderNodeAddShader')
    em = nt.nodes.new('ShaderNodeEmission')
    gl = nt.nodes.new('ShaderNodeBsdfPrincipled')
    gl.inputs['Base Color'].default_value = (0.01, 0.012, 0.015, 1)
    gl.inputs['Roughness'].default_value = 0.04
    nt.links.new(em.outputs[0], add.inputs[0])
    nt.links.new(gl.outputs[0], add.inputs[1])
    nt.links.new(add.outputs[0], out.inputs[0])
    tc = nt.nodes.new('ShaderNodeTexCoord')
    ox, oy, oz = sep(nt, tc.outputs['Object'])
    cell = mth(nt, 'ADD', mth(nt, 'FLOOR', mth(nt, 'MULTIPLY', ox, 0.9)), seed)
    wn = nt.nodes.new('ShaderNodeTexWhiteNoise')
    wn.noise_dimensions = '1D'
    nt.links.new(cell, wn.inputs['W'])
    rnd = wn.outputs['Value']
    wn2 = nt.nodes.new('ShaderNodeTexWhiteNoise')
    wn2.noise_dimensions = '1D'
    nt.links.new(mth(nt, 'ADD', cell, 41.0), wn2.inputs['W'])
    rnd2 = wn2.outputs['Value']
    warm = mixc(nt, rnd, (1.0, 0.42, 0.13, 1), (1.0, 0.68, 0.32, 1))
    nt.links.new(warm, em.inputs['Color'])
    v = sstep(nt, oz, 0.67, 2.33)                                        # 0 sill .. 1 head of the pane
    grad = mth(nt, 'MULTIPLY', mth(nt, 'SUBTRACT', 1.15, mth(nt, 'MULTIPLY', v, 0.6)), 1.0)
    drop = mth(nt, 'MULTIPLY', mth(nt, 'POWER', rnd2, 1.7), 0.62)       # curtain covers 0..62% from the top, most windows little
    curtain = mth(nt, 'MULTIPLY', mth(nt, 'SUBTRACT', mth(nt, 'SUBTRACT', 1.0, drop), v), 25.0, clamp=True)
    curtain = mixf(nt, curtain, 0.10, 1.0)
    bars = sstep(nt, mth(nt, 'ABSOLUTE', mth(nt, 'SINE', mth(nt, 'MULTIPLY', ox, 5.5))), 0.04, 0.25)
    lvl = mixf(nt, rnd, 0.45, 1.25)
    s = mth(nt, 'MULTIPLY', mth(nt, 'MULTIPLY', mth(nt, 'MULTIPLY', lvl, bars), mth(nt, 'MULTIPLY', grad, curtain)), strength)
    nt.links.new(s, em.inputs['Strength'])
    return m
