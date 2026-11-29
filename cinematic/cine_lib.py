"""Cinematic helpers for the Chapter 1 train-arrival shots (Blender 5.x, headless).
Units: metres. Train frame: +X = travel direction, rail head top at z = 0, rails at y = +-0.7175.
"""
import bpy, bmesh, math, random
from mathutils import Vector, Matrix, noise

# ----------------------------------------------------------------------------------------------- node helpers
def _n(nt, typ, x=0, y=0, **kw):
    nd = nt.nodes.new(typ)
    nd.location = (x, y)
    for k, v in kw.items():
        setattr(nd, k, v)
    return nd


def _l(nt, a, ao, b, bi):
    nt.links.new(a.outputs[ao], b.inputs[bi])


def new_mat(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for nd in list(nt.nodes):
        nt.nodes.remove(nd)
    return m, nt


def _ramp(nt, x, y, stops):
    r = _n(nt, 'ShaderNodeValToRGB', x, y)
    ce = r.color_ramp
    while len(ce.elements) > 1:
        ce.elements.remove(ce.elements[-1])
    ce.elements[0].position = stops[0][0]
    ce.elements[0].color = stops[0][1]
    for pos, col in stops[1:]:
        e = ce.elements.new(pos)
        e.color = col
    return r


def _noise(nt, x, y, scale, detail=6.0, rough=0.55, vec=None):
    t = _n(nt, 'ShaderNodeTexNoise', x, y, noise_dimensions='3D')
    t.inputs['Scale'].default_value = scale
    t.inputs['Detail'].default_value = detail
    t.inputs['Roughness'].default_value = rough
    if vec is not None:
        nt.links.new(vec, t.inputs['Vector'])
    return t


def weathered(name, base, metal, rough, rust=0.0, soot=0.5, edge=(0.55, 0.55, 0.57), edge_amt=1.0, scale=1.0,
              rust_col=(0.20, 0.065, 0.025), snow=0.0, bump=0.35):
    """Generic worn-material: noise-driven dirt, rust patches, bright worn edges (bevel), crevice soot (AO), optional snow."""
    m, nt = new_mat(name)
    out = _n(nt, 'ShaderNodeOutputMaterial', 1800, 0)
    bs = _n(nt, 'ShaderNodeBsdfPrincipled', 1500, 0)
    _l(nt, bs, 0, out, 0)
    tc = _n(nt, 'ShaderNodeTexCoord', -1400, 0)
    obj = tc.outputs['Object']
    n_big = _noise(nt, -1100, 300, 2.2 * scale, 4, 0.6, obj)
    n_mid = _noise(nt, -1100, 100, 9.0 * scale, 6, 0.55, obj)
    n_fine = _noise(nt, -1100, -100, 55.0 * scale, 5, 0.6, obj)
    # crevice AO + edge mask from bevel
    ao = _n(nt, 'ShaderNodeAmbientOcclusion', -1100, -350)
    ao.inputs['Distance'].default_value = 0.35
    ao.samples = 8
    bev = _n(nt, 'ShaderNodeBevel', -1100, -550)
    bev.samples = 6
    bev.inputs['Radius'].default_value = 0.012
    geo = _n(nt, 'ShaderNodeNewGeometry', -1100, -700)
    dot = _n(nt, 'ShaderNodeVectorMath', -850, -600, operation='DOT_PRODUCT')
    _l(nt, bev, 0, dot, 0)
    _l(nt, geo, 1, dot, 1)
    edge_ramp = _ramp(nt, -650, -600, [(0.955, (1, 1, 1, 1)), (0.995, (0, 0, 0, 1))])
    _l(nt, dot, 'Value', edge_ramp, 0)
    # rust mask
    rr = _ramp(nt, -700, 250, [(0.50, (0, 0, 0, 1)), (0.66, (1, 1, 1, 1))])
    _l(nt, n_big, 'Fac', rr, 0)
    rmask = _n(nt, 'ShaderNodeMath', -480, 250, operation='MULTIPLY')
    _l(nt, rr, 0, rmask, 0)
    rmask.inputs[1].default_value = rust
    aoinv = _n(nt, 'ShaderNodeMath', -700, -350, operation='SUBTRACT')
    aoinv.inputs[0].default_value = 1.0
    _l(nt, ao, 'AO', aoinv, 1)
    rmask2 = _n(nt, 'ShaderNodeMath', -300, 200, operation='ADD', use_clamp=True)
    _l(nt, rmask, 0, rmask2, 0)
    aoboost = _n(nt, 'ShaderNodeMath', -480, -300, operation='MULTIPLY')
    _l(nt, aoinv, 0, aoboost, 0)
    aoboost.inputs[1].default_value = rust * 0.6
    _l(nt, aoboost, 0, rmask2, 1)
    # base color: dirty variation
    dirt = _ramp(nt, -700, 20, [(0.35, (0.55, 0.55, 0.55, 1)), (0.7, (1.0, 1.0, 1.0, 1))])
    _l(nt, n_mid, 'Fac', dirt, 0)
    basec = _n(nt, 'ShaderNodeMix', -300, 20, data_type='RGBA', blend_type='MULTIPLY')
    basec.inputs[0].default_value = 1.0
    basec.inputs[6].default_value = (base[0], base[1], base[2], 1)
    _l(nt, dirt, 0, basec, 7)
    # soot in crevices
    sootmix = _n(nt, 'ShaderNodeMix', -100, -80, data_type='RGBA', blend_type='MIX')
    sootmix.inputs[7].default_value = (0.004, 0.004, 0.005, 1)
    sm = _n(nt, 'ShaderNodeMath', -300, -250, operation='MULTIPLY', use_clamp=True)
    _l(nt, aoinv, 0, sm, 0)
    sm.inputs[1].default_value = soot * 2.2
    _l(nt, sm, 0, sootmix, 0)
    _l(nt, basec, 2, sootmix, 6)
    # rust color
    rustmix = _n(nt, 'ShaderNodeMix', 100, 40, data_type='RGBA', blend_type='MIX')
    rustmix.inputs[7].default_value = (rust_col[0], rust_col[1], rust_col[2], 1)
    _l(nt, rmask2, 0, rustmix, 0)
    _l(nt, sootmix, 2, rustmix, 6)
    # edge wear (bright bare metal)
    edgemix = _n(nt, 'ShaderNodeMix', 300, 40, data_type='RGBA', blend_type='MIX')
    edgemix.inputs[7].default_value = (edge[0], edge[1], edge[2], 1)
    em = _n(nt, 'ShaderNodeMath', 100, -250, operation='MULTIPLY', use_clamp=True)
    _l(nt, edge_ramp, 0, em, 0)
    em.inputs[1].default_value = edge_amt
    _l(nt, em, 0, edgemix, 0)
    _l(nt, rustmix, 2, edgemix, 6)
    # optional snow on up-facing surfaces
    final_col = edgemix
    final_col_out = 2
    if snow > 0:
        zup = _n(nt, 'ShaderNodeSeparateXYZ', -850, -850)
        _l(nt, geo, 1, zup, 0)
        sramp = _ramp(nt, -650, -850, [(0.72, (0, 0, 0, 1)), (0.92, (1, 1, 1, 1))])
        _l(nt, zup, 'Z', sramp, 0)
        snm = _n(nt, 'ShaderNodeMath', -430, -800, operation='MULTIPLY', use_clamp=True)
        _l(nt, sramp, 0, snm, 0)
        snr = _ramp(nt, -700, -1000, [(0.40, (0, 0, 0, 1)), (0.58, (1, 1, 1, 1))])
        _l(nt, n_mid, 'Fac', snr, 0)
        _l(nt, snr, 0, snm, 1)
        snm2 = _n(nt, 'ShaderNodeMath', -250, -800, operation='MULTIPLY', use_clamp=True)
        _l(nt, snm, 0, snm2, 0)
        snm2.inputs[1].default_value = snow
        smix = _n(nt, 'ShaderNodeMix', 500, 0, data_type='RGBA', blend_type='MIX')
        # snow tone varies over the surface (cool shadowed pockets to lit powder) instead of one flat white
        sv = _ramp(nt, 300, -900, [(0.30, (0.15, 0.18, 0.25, 1)), (0.70, (0.34, 0.38, 0.50, 1))])
        sn2 = _noise(nt, 100, -950, 4.5 * scale, 5, 0.55, obj)
        _l(nt, sn2, 'Fac', sv, 0)
        _l(nt, sv, 0, smix, 7)
        _l(nt, snm2, 0, smix, 0)
        _l(nt, edgemix, 2, smix, 6)
        final_col, final_col_out = smix, 2
        snow_mask = snm2
    nt.links.new(final_col.outputs[final_col_out], bs.inputs['Base Color'])
    # metallic: metal where not rusty/sooty; snow kills metal
    mt = _n(nt, 'ShaderNodeMath', 300, 300, operation='MULTIPLY')
    mt.inputs[0].default_value = metal
    inv = _n(nt, 'ShaderNodeMath', 100, 300, operation='SUBTRACT', use_clamp=True)
    inv.inputs[0].default_value = 1.0
    _l(nt, rmask2, 0, inv, 1)
    _l(nt, inv, 0, mt, 1)
    metalfinal = mt
    if snow > 0:
        inv2 = _n(nt, 'ShaderNodeMath', 450, 300, operation='SUBTRACT', use_clamp=True)
        inv2.inputs[0].default_value = 1.0
        _l(nt, snow_mask, 0, inv2, 1)
        m2 = _n(nt, 'ShaderNodeMath', 600, 300, operation='MULTIPLY')
        _l(nt, mt, 0, m2, 0)
        _l(nt, inv2, 0, m2, 1)
        metalfinal = m2
    _l(nt, metalfinal, 0, bs, 'Metallic')
    # roughness
    rn = _n(nt, 'ShaderNodeMapRange', 300, 500)
    rn.inputs['From Min'].default_value = 0.3
    rn.inputs['From Max'].default_value = 0.8
    rn.inputs['To Min'].default_value = max(0.05, rough - 0.2)
    rn.inputs['To Max'].default_value = min(1.0, rough + 0.28)
    _l(nt, n_mid, 'Fac', rn, 'Value')
    rr2 = _n(nt, 'ShaderNodeMix', 600, 500, data_type='FLOAT', blend_type='MIX')
    _l(nt, rmask2, 0, rr2, 0)
    _l(nt, rn, 'Result', rr2, 2)
    rr2.inputs[3].default_value = 0.85
    rr3 = rr2
    if snow > 0:
        rr3 = _n(nt, 'ShaderNodeMix', 800, 500, data_type='FLOAT', blend_type='MIX')
        _l(nt, snow_mask, 0, rr3, 0)
        _l(nt, rr2, 0, rr3, 2)
        rr3.inputs[3].default_value = 0.7
    # edges polished
    rr4 = _n(nt, 'ShaderNodeMix', 1000, 500, data_type='FLOAT', blend_type='MIX')
    _l(nt, em, 0, rr4, 0)
    _l(nt, rr3, 0, rr4, 2)
    rr4.inputs[3].default_value = 0.28
    nt.links.new(rr4.outputs[0], bs.inputs['Roughness'])
    # bump
    bp = _n(nt, 'ShaderNodeBump', 1200, -300)
    bp.inputs['Strength'].default_value = bump
    bp.inputs['Distance'].default_value = 0.004
    _l(nt, n_fine, 'Fac', bp, 'Height')
    _l(nt, bev, 0, bp, 'Normal')
    if snow > 0:
        # drifted snow relief: soft ripples + fine grain, only where snow lies
        bps = _n(nt, 'ShaderNodeBump', 1200, -600)
        bps.inputs['Distance'].default_value = 0.03
        dr = _noise(nt, 900, -700, 5.0 * scale, 6, 0.6, obj)
        _l(nt, dr, 'Fac', bps, 'Height')
        _l(nt, bev, 0, bps, 'Normal')
        sst = _n(nt, 'ShaderNodeMath', 1000, -850, operation='MULTIPLY', use_clamp=True)
        _l(nt, snow_mask, 0, sst, 0)
        sst.inputs[1].default_value = 1.2
        _l(nt, sst, 0, bps, 'Strength')
        _l(nt, bps, 0, bp, 'Normal')
    _l(nt, bp, 0, bs, 'Normal')
    return m


# ----------------------------------------------------------------------------------------------- geometry builders
def _link(ob, coll=None):
    (coll or bpy.context.scene.collection).objects.link(ob)
    return ob


def box_mesh(name, sx, sy, sz, bevel=0.0):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= sx
        v.co.y *= sy
        v.co.z *= sz
    if bevel > 0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=2, affect='EDGES')
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    return me


def build_rail(name, length, x0, y, mat):
    """UIC-ish rail profile, head top at z=0, extruded along +X."""
    prof = [(-0.075, -0.172), (0.075, -0.172), (0.075, -0.158), (0.012, -0.14), (0.012, -0.045), (0.036, -0.03),
            (0.036, 0.0), (-0.036, 0.0), (-0.036, -0.03), (-0.012, -0.045), (-0.012, -0.14), (-0.075, -0.158)]
    bm = bmesh.new()
    ring0 = [bm.verts.new((x0, y + p[0], p[1])) for p in prof]
    ring1 = [bm.verts.new((x0 + length, y + p[0], p[1])) for p in prof]
    n = len(prof)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((ring0[i], ring0[j], ring1[j], ring1[i]))
    bm.faces.new(ring0[::-1])
    bm.faces.new(ring1)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = False
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    return ob


def build_ballast(name, x0, length, width, mat, res=0.06, seed=3):
    """Rocky ballast bed with embankment shoulders, displaced with layered noise."""
    random.seed(seed)
    nx, ny = int(length / res), int(width / res)
    bm = bmesh.new()
    grid = []
    for i in range(nx + 1):
        row = []
        for j in range(ny + 1):
            x = x0 + i * res
            y = -width / 2 + j * res
            # sleeper-bed height: flat under rails, shoulders fall away
            sh = max(0.0, abs(y) - 1.45) * 0.55
            h = -0.34 - sh
            h += 0.055 * noise.noise(Vector((x * 9.0, y * 9.0, 0.3)))
            h += 0.030 * noise.noise(Vector((x * 24.0, y * 24.0, 1.7)))
            h += 0.012 * noise.noise(Vector((x * 70.0, y * 70.0, 4.1)))
            row.append(bm.verts.new((x, y, h)))
        grid.append(row)
    for i in range(nx):
        for j in range(ny):
            bm.faces.new((grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]))
    bm.normal_update()
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(mat)
    return bpy.data.objects.new(name, me)


def build_sleepers(coll, x0, length, spacing, mat, seed=5):
    random.seed(seed)
    me = box_mesh('SleeperMesh', 0.26, 2.55, 0.17, bevel=0.012)
    me.materials.append(mat)
    obs = []
    n = int(length / spacing)
    for i in range(n):
        ob = bpy.data.objects.new('Sleeper_%03d' % i, me)
        ob.location = (x0 + i * spacing + random.uniform(-0.02, 0.02), random.uniform(-0.03, 0.03), -0.172 - 0.085 + random.uniform(-0.012, 0.01))
        ob.rotation_euler = (random.uniform(-0.012, 0.012), random.uniform(-0.01, 0.012), random.uniform(-0.02, 0.02))
        ob.scale = (1.0, 1.0, random.uniform(0.94, 1.04))
        coll.objects.link(ob)
        obs.append(ob)
    return obs


def build_plates(coll, sleepers, mat):
    """Tie plates + 4 bolts under each rail at every sleeper."""
    pl = box_mesh('PlateMesh', 0.18, 0.2, 0.012, bevel=0.003)
    pl.materials.append(mat)
    bolt = box_mesh('BoltMesh', 0.022, 0.022, 0.03, bevel=0.005)
    bolt.materials.append(mat)
    out = []
    for s in sleepers:
        for yy in (-0.7175, 0.7175):
            o = bpy.data.objects.new('Plate', pl)
            o.parent = s
            o.location = (0, yy + random.uniform(-0.01, 0.01), 0.09)
            coll.objects.link(o)
            out.append(o)
            for bx in (-0.06, 0.06):
                for by in (-0.07, 0.07):
                    b = bpy.data.objects.new('Bolt', bolt)
                    b.parent = s
                    b.location = (bx, yy + by, 0.1)
                    coll.objects.link(b)
                    out.append(b)
    return out


def build_parapet(name, x0, length, y, mat, seed=11):
    """Dry-stone viaduct parapet: staggered blocks with snow-capped coping."""
    random.seed(seed)
    bm = bmesh.new()
    z = 0.0
    courses = [0.34, 0.30, 0.32, 0.28, 0.30]
    for ci, h in enumerate(courses):
        x = x0 - (0.4 if ci % 2 else 0.0)
        while x < x0 + length:
            w = random.uniform(0.55, 1.1)
            bm2 = bmesh.new()
            bmesh.ops.create_cube(bm2, size=1.0)
            for v in bm2.verts:
                v.co.x = v.co.x * (w - 0.025) + x + w / 2
                v.co.y = v.co.y * (0.52 + random.uniform(-0.02, 0.03)) + y
                v.co.z = v.co.z * (h - 0.02) + z + h / 2 - 0.42
            bmesh.ops.bevel(bm2, geom=list(bm2.edges), offset=0.018, segments=2, affect='EDGES')
            me2 = bpy.data.meshes.new('b')
            bm2.to_mesh(me2)
            bm2.free()
            bm.from_mesh(me2)
            bpy.data.meshes.remove(me2)
            x += w
        z += h
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = False
    me.materials.append(mat)
    return bpy.data.objects.new(name, me)


# ----------------------------------------------------------------------------------------------- misc materials
def stone_material():
    return weathered('M_Stone', (0.075, 0.08, 0.09), 0.0, 0.85, rust=0.0, soot=0.5, edge=(0.12, 0.12, 0.13), edge_amt=0.4,
                     scale=0.7, snow=0.95, bump=0.9)


def wood_material():
    return weathered('M_Sleeper', (0.055, 0.04, 0.03), 0.0, 0.8, rust=0.0, soot=0.6, edge=(0.12, 0.09, 0.06), edge_amt=0.5,
                     scale=1.0, snow=0.85, bump=0.8)


def ballast_material():
    m, nt = new_mat('M_Ballast')
    out = _n(nt, 'ShaderNodeOutputMaterial', 1400, 0)
    bs = _n(nt, 'ShaderNodeBsdfPrincipled', 1100, 0)
    _l(nt, bs, 0, out, 0)
    tc = _n(nt, 'ShaderNodeTexCoord', -900, 0)
    vor = _n(nt, 'ShaderNodeTexVoronoi', -600, 200, voronoi_dimensions='3D')
    vor.inputs['Scale'].default_value = 38.0
    _l(nt, tc, 'Object', vor, 'Vector')
    n1 = _noise(nt, -600, -100, 6.0, 5, 0.6, tc.outputs['Object'])
    cr = _ramp(nt, -300, 200, [(0.0, (0.012, 0.012, 0.014, 1)), (0.55, (0.05, 0.05, 0.055, 1)), (1.0, (0.09, 0.09, 0.1, 1))])
    _l(nt, vor, 'Distance', cr, 0)
    # snow mask: up-facing + noise
    geo = _n(nt, 'ShaderNodeNewGeometry', -900, -400)
    sz = _n(nt, 'ShaderNodeSeparateXYZ', -650, -400)
    _l(nt, geo, 1, sz, 0)
    sr = _ramp(nt, -400, -400, [(0.55, (0, 0, 0, 1)), (0.85, (1, 1, 1, 1))])
    _l(nt, sz, 'Z', sr, 0)
    sn = _ramp(nt, -400, -650, [(0.36, (0, 0, 0, 1)), (0.60, (1, 1, 1, 1))])
    _l(nt, n1, 'Fac', sn, 0)
    sm = _n(nt, 'ShaderNodeMath', -150, -450, operation='MULTIPLY', use_clamp=True)
    _l(nt, sr, 0, sm, 0)
    _l(nt, sn, 0, sm, 1)
    mixc = _n(nt, 'ShaderNodeMix', 300, 100, data_type='RGBA')
    mixc.inputs[7].default_value = (0.26, 0.30, 0.40, 1)
    _l(nt, sm, 0, mixc, 0)
    _l(nt, cr, 0, mixc, 6)
    _l(nt, mixc, 2, bs, 'Base Color')
    rmix = _n(nt, 'ShaderNodeMix', 300, -150, data_type='FLOAT')
    rmix.inputs[2].default_value = 0.75
    rmix.inputs[3].default_value = 0.55
    _l(nt, sm, 0, rmix, 0)
    _l(nt, rmix, 0, bs, 'Roughness')
    bp = _n(nt, 'ShaderNodeBump', 500, -300)
    bp.inputs['Strength'].default_value = 1.0
    bp.inputs['Distance'].default_value = 0.03
    _l(nt, vor, 'Distance', bp, 'Height')
    _l(nt, bp, 0, bs, 'Normal')
    return m


def snow_material():
    m, nt = new_mat('M_Snow')
    out = _n(nt, 'ShaderNodeOutputMaterial', 600, 0)
    bs = _n(nt, 'ShaderNodeBsdfPrincipled', 300, 0)
    _l(nt, bs, 0, out, 0)
    bs.inputs['Base Color'].default_value = (0.62, 0.68, 0.80, 1)
    bs.inputs['Roughness'].default_value = 0.55
    try:
        bs.inputs['Subsurface Weight'].default_value = 0.35
        bs.inputs['Subsurface Radius'].default_value = (0.8, 0.9, 1.2)
        bs.inputs['Subsurface Scale'].default_value = 0.08
    except Exception:
        pass
    tc = _n(nt, 'ShaderNodeTexCoord', -400, 0)
    n1 = _noise(nt, -150, 0, 40.0, 6, 0.6, tc.outputs['Object'])
    bp = _n(nt, 'ShaderNodeBump', 100, -250)
    bp.inputs['Strength'].default_value = 0.25
    bp.inputs['Distance'].default_value = 0.01
    _l(nt, n1, 'Fac', bp, 'Height')
    _l(nt, bp, 0, bs, 'Normal')
    return m
