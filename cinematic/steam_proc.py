"""Procedural volumetric steam (no simulation): plumes stream back (-X) from each source at the train's own speed.
Density is a sum of 'plume' node groups (one per brake shoe / wheel contact on the camera side) evaluated in the volume shader.
"""
import bpy, math


def _plume_group():
    g = bpy.data.node_groups.new('SteamPlume', 'ShaderNodeTree')
    for name, st in (('Pos', 'NodeSocketVector'), ('Src', 'NodeSocketVector'), ('Dmax', 'NodeSocketFloat'),
                     ('Amp', 'NodeSocketFloat'), ('Size', 'NodeSocketFloat'), ('XT', 'NodeSocketFloat'),
                     ('TT', 'NodeSocketFloat'), ('Seed', 'NodeSocketFloat'), ('Noise', 'NodeSocketFloat')):
        g.interface.new_socket(name, in_out='INPUT', socket_type=st)
    g.interface.new_socket('Density', in_out='OUTPUT', socket_type='NodeSocketFloat')
    N = g.nodes
    L = g.links
    gi = N.new('NodeGroupInput')
    go = N.new('NodeGroupOutput')

    def math(op, a=None, b=None):
        n = N.new('ShaderNodeMath')
        n.operation = op
        for i, v in enumerate((a, b)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                L.new(v, n.inputs[i])
        return n.outputs[0]

    def sep(vec):
        n = N.new('ShaderNodeSeparateXYZ')
        L.new(vec, n.inputs[0])
        return n.outputs[0], n.outputs[1], n.outputs[2]

    px, py, pz = sep(gi.outputs['Pos'])
    sx, sy, sz = sep(gi.outputs['Src'])
    size = gi.outputs['Size']
    dmax = gi.outputs['Dmax']
    d = math('SUBTRACT', sx, px)                       # distance behind the source along -X
    dpos = math('MAXIMUM', d, 0.0)
    Ls = math('MULTIPLY', size, 1.7)                   # decay length
    expo = math('POWER', 2.71828, math('MULTIPLY', math('DIVIDE', dpos, Ls), -1.0))
    # plume front: 1 - smoothstep(0.65 Dmax, Dmax, d);  source side: smoothstep(-0.18, 0.04, d)
    sm1 = N.new('ShaderNodeMapRange')
    sm1.interpolation_type = 'SMOOTHSTEP'
    L.new(d, sm1.inputs['Value'])
    L.new(math('MULTIPLY', dmax, 0.65), sm1.inputs['From Min'])
    L.new(dmax, sm1.inputs['From Max'])
    sm1.inputs['To Min'].default_value = 1.0
    sm1.inputs['To Max'].default_value = 0.0
    sm2 = N.new('ShaderNodeMapRange')
    sm2.interpolation_type = 'SMOOTHSTEP'
    L.new(d, sm2.inputs['Value'])
    sm2.inputs['From Min'].default_value = -0.18
    sm2.inputs['From Max'].default_value = 0.04
    sm2.inputs['To Min'].default_value = 0.0
    sm2.inputs['To Max'].default_value = 1.0
    # lateral spread grows with distance; axis rises (heat)
    ma = N.new('ShaderNodeMath')
    ma.operation = 'MULTIPLY_ADD'
    ma.inputs[1].default_value = 0.30
    ma.inputs[2].default_value = 0.10
    L.new(math('POWER', dpos, 0.7), ma.inputs[0])
    sigma = math('MULTIPLY', ma.outputs[0], size)
    zc = N.new('ShaderNodeMath')
    zc.operation = 'MULTIPLY_ADD'
    zc.inputs[1].default_value = 0.16
    L.new(dpos, zc.inputs[0])
    L.new(sz, zc.inputs[2])
    dy = math('SUBTRACT', py, sy)
    dz = math('SUBTRACT', pz, zc.outputs[0])
    r2 = math('ADD', math('MULTIPLY', dy, dy), math('MULTIPLY', dz, dz))
    two_s2 = math('MULTIPLY', math('MULTIPLY', sigma, sigma), 2.0)
    gauss = math('POWER', 2.71828, math('MULTIPLY', math('DIVIDE', r2, two_s2), -1.0))
    dens = math('MULTIPLY', math('MULTIPLY', math('MULTIPLY', math('MULTIPLY', gauss, gi.outputs['Amp']), expo), sm1.outputs['Result']),
                sm2.outputs['Result'])
    dens = math('MULTIPLY', dens, gi.outputs['Noise'])
    L.new(dens, go.inputs[0])
    return g


STEAM_NODES = {}


def build_steam_volume(sc, XD, Y_W, mat_density=(5.0 if globals().get('LOOK_V2') else 4.2)):
    import bmesh
    me = bpy.data.meshes.new('SteamBoxMesh')
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bm.to_mesh(me)
    bm.free()
    box = bpy.data.objects.new('SteamBox', me)
    sc.collection.objects.link(box)
    box.location = (10.4, -0.5, 1.0)
    box.scale = (11.6, 3.6, 2.5)
    m = bpy.data.materials.new('M_SteamProc')
    m.use_nodes = True
    nt = m.node_tree
    for nd in list(nt.nodes):
        nt.nodes.remove(nd)
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    pv = nt.nodes.new('ShaderNodeVolumePrincipled')
    pv.inputs['Color'].default_value = (0.80, 0.85, 0.95, 1)
    pv.inputs['Anisotropy'].default_value = 0.42
    nt.links.new(pv.outputs[0], out.inputs['Volume'])
    geo = nt.nodes.new('ShaderNodeNewGeometry')
    grp = _plume_group()
    vals = {}
    for key in ('XT', 'TT', 'Dmax', 'Amp'):
        v = nt.nodes.new('ShaderNodeValue')
        v.label = key
        vals[key] = v
    # shared billow noise in the ground frame (streams back with the train) + upward drift
    sepn = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(geo.outputs['Position'], sepn.inputs[0])
    gxn = nt.nodes.new('ShaderNodeMath')
    gxn.operation = 'ADD'
    nt.links.new(sepn.outputs[0], gxn.inputs[0])
    nt.links.new(vals['XT'].outputs[0], gxn.inputs[1])
    gzn = nt.nodes.new('ShaderNodeMath')
    gzn.operation = 'MULTIPLY_ADD'
    gzn.inputs[1].default_value = -0.45
    nt.links.new(vals['TT'].outputs[0], gzn.inputs[0])
    nt.links.new(sepn.outputs[2], gzn.inputs[2])
    cvn = nt.nodes.new('ShaderNodeCombineXYZ')
    nt.links.new(gxn.outputs[0], cvn.inputs[0])
    nt.links.new(sepn.outputs[1], cvn.inputs[1])
    nt.links.new(gzn.outputs[0], cvn.inputs[2])
    nzn = nt.nodes.new('ShaderNodeTexNoise')
    nzn.noise_dimensions = '3D'
    nzn.inputs['Scale'].default_value = 2.6
    nzn.inputs['Detail'].default_value = 6.0
    nzn.inputs['Roughness'].default_value = 0.6
    nzn.inputs['Distortion'].default_value = 0.9
    nt.links.new(cvn.outputs[0], nzn.inputs['Vector'])
    shn = nt.nodes.new('ShaderNodeMapRange')
    _v2 = bool(globals().get('LOOK_V2'))
    shn.inputs['From Min'].default_value = 0.42 if _v2 else 0.40      # narrow band = distinct puffs with clear gaps between them
    shn.inputs['From Max'].default_value = 0.53 if _v2 else 0.57
    shn.inputs['To Min'].default_value = 0.0
    shn.inputs['To Max'].default_value = 2.6 if _v2 else 1.7
    nt.links.new(nzn.outputs['Fac'], shn.inputs['Value'])
    srcs = []
    for ai, ax in enumerate(XD):
        for sg in (1, -1):
            srcs.append(((ax + sg * 0.76, -Y_W - 0.05, 0.40), 0.55, 0.9 + 0.3 * ai))
        srcs.append(((ax, -Y_W, 0.10), 0.75, 2.0 + 0.7 * ai))
    total = None
    for i, (sp, size, seed) in enumerate(srcs):
        gn = nt.nodes.new('ShaderNodeGroup')
        gn.node_tree = grp
        nt.links.new(geo.outputs['Position'], gn.inputs['Pos'])
        gn.inputs['Src'].default_value = sp
        gn.inputs['Size'].default_value = size
        gn.inputs['Seed'].default_value = seed * 17.3
        for key in ('XT', 'TT', 'Dmax', 'Amp'):
            nt.links.new(vals[key].outputs[0], gn.inputs[key])
        nt.links.new(shn.outputs['Result'], gn.inputs['Noise'])
        if total is None:
            total = gn.outputs['Density']
        else:
            ad = nt.nodes.new('ShaderNodeMath')
            ad.operation = 'ADD'
            nt.links.new(total, ad.inputs[0])
            nt.links.new(gn.outputs['Density'], ad.inputs[1])
            total = ad.outputs[0]
    gain = nt.nodes.new('ShaderNodeMath')
    gain.operation = 'MULTIPLY'
    gain.inputs[1].default_value = mat_density
    nt.links.new(total, gain.inputs[0])
    nt.links.new(gain.outputs[0], pv.inputs['Density'])
    box.data.materials.append(m)
    STEAM_NODES.update(vals)
    return box


def update_steam(t, x_train, env, t_on=0.10):
    STEAM_NODES['XT'].outputs[0].default_value = x_train(t)
    STEAM_NODES['TT'].outputs[0].default_value = t
    STEAM_NODES['Dmax'].outputs[0].default_value = max(0.35, x_train(t) - x_train(t_on) + 0.6 * min(1.0, max(0.0, (t - t_on) * 2.0)))
    e = env(t)
    fade = 1.0 if t < 2.2 else math.exp(-(t - 2.2) / 1.5)
    STEAM_NODES['Amp'].outputs[0].default_value = min(1.0, e * 1.7) * (0.55 + 0.45 * min(1.0, e)) * fade
