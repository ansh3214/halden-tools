"""Props and FX for arrival_v2 (exec'd into its namespace): signal, macro pebbles/snow grains, steam puffs, brake sparks."""


def build_signal(sc, reg):
    zb = SIG_Z
    iron = weathered('SigIron', (0.05, 0.05, 0.055), 0.6, 0.6, rust=0.5, soot=0.7, snow=0.5, bump=0.4)
    bm = bmesh.new()
    _prim(bm, 'cyl', Vector((SIG.x, SIG.y, zb + 2.3)), (0.07, 4.6), 'Z', 12)
    _prim(bm, 'box', Vector((SIG.x, SIG.y, zb + 4.75)), (0.42, 0.40, 1.25))
    _prim(bm, 'box', Vector((SIG.x - 0.30, SIG.y, zb + 5.18)), (0.34, 0.46, 0.05))     # hoods
    _prim(bm, 'box', Vector((SIG.x - 0.30, SIG.y, zb + 4.50)), (0.34, 0.46, 0.05))
    me = bpy.data.meshes.new('SigM'); bm.to_mesh(me); bm.free(); me.materials.append(iron)
    ob = bpy.data.objects.new('Signal', me); sc.collection.objects.link(ob)
    reg['sig'] = {}
    for nm, dz, col in (('red', 0.42, (1.0, 0.04, 0.02, 1)), ('green', -0.20, (0.08, 1.0, 0.22, 1))):
        m, e = _emit_mat('SigLamp_' + nm, col, 0.3)
        b2 = bmesh.new(); _prim(b2, 'cyl', Vector((SIG.x - 0.22, SIG.y, zb + 4.75 + dz)), (0.13, 0.05), 'X', 20)
        me2 = bpy.data.meshes.new('SigL_' + nm); b2.to_mesh(me2); b2.free(); me2.materials.append(m)
        lo = bpy.data.objects.new('SigLamp_' + nm, me2); sc.collection.objects.link(lo)
        li = bpy.data.lights.new('SigLight_' + nm, 'POINT'); li.color = col[:3]; li.energy = 0.0; li.shadow_soft_size = 0.15
        lt = bpy.data.objects.new('SigLight_' + nm, li); lt.location = (SIG.x - 0.7, SIG.y, zb + 4.75 + dz); sc.collection.objects.link(lt)
        reg['sig'][nm] = (e, li)
    reg['sig_top'] = Vector((SIG.x, SIG.y, zb + 4.6))


def set_signal(reg, red, green):
    for nm, k in (('red', red), ('green', green)):
        e, li = reg['sig'][nm]
        e.inputs['Strength'].default_value = 0.25 + 40.0 * k
        li.energy = 45.0 * k


def build_macro(sc, reg):
    rnd = random.Random(31)
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0)
    pm = bpy.data.meshes.new('PebM'); bm.to_mesh(pm); bm.free()
    pm.materials.append(bpy.data.materials.get('M_Ballast'))
    sm = bpy.data.materials.new('GrainM'); sm.use_nodes = True
    bsd = next(n for n in sm.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    bsd.inputs['Base Color'].default_value = (0.42, 0.47, 0.58, 1); bsd.inputs['Roughness'].default_value = 0.9
    gm = bpy.data.meshes.new('GrainMesh'); b2 = bmesh.new(); bmesh.ops.create_icosphere(b2, subdivisions=1, radius=1.0)
    b2.to_mesh(gm); b2.free(); gm.materials.append(sm)
    reg['macro'] = []
    X0 = MACRO_X
    for i in range(150):
        x, y = X0 + rnd.uniform(-2.4, 2.4), rnd.uniform(-2.3, 2.3)
        if abs(abs(y) - 0.7175) < 0.05:
            continue
        z = _find_z(sc, x, y, 2.0)
        r = rnd.uniform(0.010, 0.034)
        ob = bpy.data.objects.new('Peb%d' % i, pm); ob.location = (x, y, z + r * 0.4)
        ob.scale = (r, r * rnd.uniform(0.7, 1.0), r * rnd.uniform(0.5, 0.8)); ob.rotation_euler = (rnd.random() * 3, rnd.random() * 3, rnd.random() * 3)
        ob.visible_shadow = True; sc.collection.objects.link(ob)
        reg['macro'].append((ob, ob.location.copy(), rnd.uniform(0, 6.28), rnd.uniform(9, 22), rnd.uniform(0.004, 0.02) * (3.0 if rnd.random() < 0.08 else 1.0)))
    for i in range(130):
        x = X0 + rnd.uniform(-2.2, 2.2); sgn = rnd.choice((-1, 1))
        y = sgn * 0.7175 + rnd.uniform(-0.022, 0.022)
        r = rnd.uniform(0.0035, 0.008)
        ob = bpy.data.objects.new('Grain%d' % i, gm); ob.location = (x, y, RAIL_TOP + r * 0.5); ob.scale = (r, r, r * 0.7)
        sc.collection.objects.link(ob)
        reg['macro'].append((ob, ob.location.copy(), rnd.uniform(0, 6.28), rnd.uniform(14, 34), rnd.uniform(0.003, 0.012)))
    reg['track_obj'] = bpy.data.objects.get('Track')
    reg['track_z0'] = reg['track_obj'].location.z if reg['track_obj'] else 0.0


def macro_update(reg, tau):
    u = max(0.0, (tau - 2.6) / 6.2)
    a = min(1.0, u) ** 1.6
    for ob, b, ph, fr, hop in reg.get('macro', ()):
        h = hop * a * abs(math.sin(2 * math.pi * fr * tau + ph)) ** 3
        ob.location = (b.x + 0.002 * a * math.sin(fr * tau + ph), b.y, b.z + h)
    t0 = reg.get('track_obj')
    if t0 is not None:
        t0.location.z = reg['track_z0'] + 0.0007 * a * math.sin(2 * math.pi * 31.0 * tau)
    return a


def p3_fx(reg, tau, u):
    """P3 build-up: the tunnel glow throbs faster and brighter, a smoke wisp rolls out of the mouth, snow shakes loose from the portal."""
    for nm, base in (('TunnelGlow', 5000.0), ('PortalFill', 2500.0)):
        o = bpy.data.objects.get(nm)
        if o is not None:
            o.data.energy = base * (0.55 + 0.9 * u) * (1.0 + (0.12 + 0.55 * u * u) * math.sin(2 * math.pi * (1.1 + 2.6 * u) * tau))
    puffs = reg.get('fx', {}).get('puffs', [])
    for i, ob in enumerate(puffs[:8]):
        r_ = random.Random(77 + i)
        age = (tau * 0.5 + i * 0.37) % 3.0
        ob.hide_render = False
        sz = 2.2 + 2.6 * age
        ob.location = Vector((-161.0 + 0.8 * age + r_.uniform(-0.4, 0.4), r_.uniform(-1.4, 1.4), 1.7 + 0.5 * age + r_.uniform(0.0, 0.8)))
        ob.scale = (sz * 1.2, sz, sz * 0.8)
        cam = bpy.context.scene.camera.location
        e = (cam - ob.location).to_track_quat('Z', 'Y').to_euler(); e.rotate_axis('Z', r_.uniform(0, 6.28)); ob.rotation_euler = e
        a = min(1.0, age / 0.6) * max(0.0, 1.0 - age / 3.0) * (0.12 + 0.55 * u)
        ob.color = (a, 0.0, 0.0, 1.0)
    for i, ob in enumerate(reg.get('fx', {}).get('kick', [])[:44]):
        r_ = random.Random(900 + i)
        life = r_.uniform(0.9, 1.5)
        age = (tau + r_.uniform(0.0, 4.0)) % (life * 2.6)
        on = age < life and u > 0.25 + 0.6 * r_.random()
        ob.hide_render = not on
        if on:
            ob.location = Vector((-159.5 + r_.uniform(-0.5, 0.5), r_.uniform(-6.0, 6.0), r_.uniform(5.0, 11.0) - 4.9 * age * age))
            s_ = r_.uniform(0.4, 1.0) * (1.0 - 0.5 * age / life)
            ob.scale = (s_, s_, s_)
