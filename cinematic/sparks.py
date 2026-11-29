"""Ballistic brake-spark simulation + render geometry for the wheel shot.

Each spark: birth time ts, emitter on the wheel/rail contact (or a brake shoe), launch velocity in the GROUND frame, gravity,
two sleeper bounces, cooling life.  The scene is in the TRAIN frame (the loco is static, the track slides back by X(t)).
The mesh (one edge per spark = tail -> head) is rewritten every frame and thickened/tapered by a Geometry Nodes tube.
"""
import bpy, math, random
from mathutils import Vector

G = 9.81
FLOOR = -0.17       # sleeper top (rail head top is z = 0)
TAU = 0.038         # streak length in seconds of travel


def _smooth(a, b, x):
    u = min(1.0, max(0.0, (x - a) / (b - a)))
    return u * u * (3 - 2 * u)


def envelope(t):
    """Relative spark emission rate over the shot (peaks while the wheels skid, tails off as the train stops)."""
    up = _smooth(0.10, 0.55, t)
    down = math.exp(-max(0.0, t - 1.5) / 1.35)
    return up * down


def traj(ux, uy, uz, h0, a, e=0.38):
    """Position relative to the emitter (x, y) and height above the floor after 'a' seconds, with two bounces."""
    a1 = (uz + math.sqrt(uz * uz + 2 * G * h0)) / G
    if a <= a1:
        return ux * a, uy * a, h0 + uz * a - 0.5 * G * a * a
    vz1 = e * (G * a1 - uz)
    vx1, vy1 = ux * 0.55, uy * 0.55
    b = a - a1
    a2 = 2 * vz1 / G
    if b <= a2:
        return ux * a1 + vx1 * b, uy * a1 + vy1 * b, vz1 * b - 0.5 * G * b * b
    vz2 = e * vz1
    x2, y2 = ux * a1 + vx1 * a2, uy * a1 + vy1 * a2
    c = min(b - a2, 2 * vz2 / G)
    return x2 + vx1 * 0.5 * c, y2 + vy1 * 0.5 * c, max(0.0, vz2 * c - 0.5 * G * c * c)


class SparkSim:
    def __init__(self, XD, Y_W, RD, x_train, v_train, N=4600, seed=7):
        self.N = N
        self.XD, self.Y_W, self.RD = XD, Y_W, RD
        self.x_train, self.v_train = x_train, v_train
        rng = random.Random(seed)
        # emission-rate inverse CDF
        ts_grid = [0.10 + i * 0.01 for i in range(0, 340)]
        cdf, s = [], 0.0
        for t in ts_grid:
            s += envelope(t)
            cdf.append(s)
        self.sp = []
        emitters = []
        for ax in XD:
            emitters.append(('rail', ax - 0.02, -Y_W, 0.02, 1.0))
            emitters.append(('rail', ax - 0.02, +Y_W, 0.02, 0.30))
            for sg in (1, -1):
                emitters.append(('shoe', ax + sg * 0.77, -Y_W - 0.04, 0.40, 0.17))
        wsum = sum(e[4] for e in emitters)
        for i in range(N):
            r = rng.random() * wsum
            acc = 0.0
            for e in emitters:
                acc += e[4]
                if r <= acc:
                    break
            kind, xc, yc, zc, _ = e
            u = rng.random() * cdf[-1]
            k = next(j for j, c in enumerate(cdf) if c >= u)
            ts = ts_grid[k] + rng.random() * 0.01
            vtr = v_train(ts)
            if kind == 'rail':
                spd = min(14.0, max(1.4, math.exp(rng.gauss(math.log(4.6), 0.55))))
                elev = math.radians(5 + 58 * rng.random() ** 2.6)
                az = math.radians(rng.gauss(180.0, 62.0) if rng.random() < 0.72 else rng.gauss(0.0, 40.0))
                ux = spd * math.cos(elev) * math.cos(az) + 0.35 * vtr
                uy = spd * math.cos(elev) * math.sin(az) * 0.9
                uz = spd * math.sin(elev)
                life = rng.uniform(0.28, 0.85) * (0.7 + 0.04 * spd)
                bright = math.exp(rng.gauss(0.0, 0.35)) * 1.0
                h0 = zc - FLOOR
            else:
                spd = rng.uniform(1.5, 6.5)
                az = math.radians(rng.uniform(0, 360))
                elev = math.radians(rng.uniform(-25, 55))
                ux = spd * math.cos(elev) * math.cos(az) + 0.5 * vtr * 0.5
                uy = spd * math.cos(elev) * math.sin(az)
                uz = spd * math.sin(elev)
                life = rng.uniform(0.25, 0.7)
                bright = math.exp(rng.gauss(0.0, 0.3)) * 0.8
                h0 = zc - FLOOR
            self.sp.append((xc, yc, ts, ux, uy, uz, h0, life, bright, rng.random()))

    def state(self, t):
        """Return lists (verts flat xyz for tail/head pairs), brightness, age01 per vertex."""
        N = self.N
        co = [0.0] * (6 * N)
        br = [0.0] * (2 * N)
        ag = [0.0] * (2 * N)
        X_t = self.x_train(t)
        for i, (xc, yc, ts, ux, uy, uz, h0, life, bright, rnd) in enumerate(self.sp):
            a = t - ts
            if a < 0.0 or a > life:
                for k in range(2):
                    co[6 * i + 3 * k + 2] = -50.0
                continue
            X_ts = self.x_train(ts)
            hx, hy, hz = traj(ux, uy, uz, h0, a)
            at = max(0.0, a - TAU)
            tx, ty, tz = traj(ux, uy, uz, h0, at)
            t_tail = t - (a - at)
            head = (xc + hx - (X_t - X_ts), yc + hy, FLOOR + hz)
            tail = (xc + tx - (self.x_train(t_tail) - X_ts), yc + ty, FLOOR + tz)
            for k, p in enumerate((tail, head)):
                co[6 * i + 3 * k + 0] = p[0]
                co[6 * i + 3 * k + 1] = p[1]
                co[6 * i + 3 * k + 2] = p[2]
            age01 = a / life
            fade = 1.0 - _smooth(0.78, 1.0, age01)
            br[2 * i] = bright * fade * 0.35
            br[2 * i + 1] = bright * fade
            ag[2 * i] = ag[2 * i + 1] = age01
        return co, br, ag

    def light_level(self, t):
        return envelope(t)


# ---------------------------------------------------------------------------------------- Blender objects
def make_spark_object(sc, name='Sparks'):
    N = SPARK_N
    me = bpy.data.meshes.new(name)
    me.vertices.add(2 * N)
    me.edges.add(N)
    edges = []
    for i in range(N):
        edges += [2 * i, 2 * i + 1]
    me.edges.foreach_set('vertices', edges)
    me.attributes.new('bright', 'FLOAT', 'POINT')
    me.attributes.new('age', 'FLOAT', 'POINT')
    me.update()
    ob = bpy.data.objects.new(name, me)
    sc.collection.objects.link(ob)
    return ob


SPARK_N = 4600


def spark_material():
    m = bpy.data.materials.new('M_Spark')
    m.use_nodes = True
    nt = m.node_tree
    for nd in list(nt.nodes):
        nt.nodes.remove(nd)
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    em = nt.nodes.new('ShaderNodeEmission')
    at_b = nt.nodes.new('ShaderNodeAttribute')
    at_b.attribute_name = 'bright'
    at_a = nt.nodes.new('ShaderNodeAttribute')
    at_a.attribute_name = 'age'
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ce = ramp.color_ramp
    ce.elements[0].position = 0.0
    ce.elements[0].color = (1.0, 0.82, 0.50, 1)
    e1 = ce.elements.new(0.20)
    e1.color = (1.0, 0.42, 0.07, 1)
    e2 = ce.elements.new(0.55)
    e2.color = (0.85, 0.14, 0.02, 1)
    ce.elements[-1].position = 1.0
    ce.elements[-1].color = (0.30, 0.035, 0.005, 1)
    nt.links.new(at_a.outputs['Fac'], ramp.inputs[0])
    nt.links.new(ramp.outputs[0], em.inputs['Color'])
    # strength = bright * (70 * (1-age)^1.3 + 3)
    inv = nt.nodes.new('ShaderNodeMath')
    inv.operation = 'SUBTRACT'
    inv.inputs[0].default_value = 1.0
    nt.links.new(at_a.outputs['Fac'], inv.inputs[1])
    pw = nt.nodes.new('ShaderNodeMath')
    pw.operation = 'POWER'
    pw.inputs[1].default_value = 1.3
    nt.links.new(inv.outputs[0], pw.inputs[0])
    sc_ = nt.nodes.new('ShaderNodeMath')
    sc_.operation = 'MULTIPLY_ADD'
    sc_.inputs[1].default_value = 70.0
    sc_.inputs[2].default_value = 3.0
    nt.links.new(pw.outputs[0], sc_.inputs[0])
    mu = nt.nodes.new('ShaderNodeMath')
    mu.operation = 'MULTIPLY'
    nt.links.new(sc_.outputs[0], mu.inputs[0])
    nt.links.new(at_b.outputs['Fac'], mu.inputs[1])
    nt.links.new(mu.outputs[0], em.inputs['Strength'])
    nt.links.new(em.outputs[0], out.inputs[0])
    return m


def spark_geometry_nodes(ob, mat, width=0.0048):
    """Edge -> tapered tube (thin tail, bright head)."""
    ng = bpy.data.node_groups.new('SparkTubes', 'GeometryNodeTree')
    ng.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    gi = ng.nodes.new('NodeGroupInput')
    go = ng.nodes.new('NodeGroupOutput')
    m2c = ng.nodes.new('GeometryNodeMeshToCurve')
    sp = ng.nodes.new('GeometryNodeSplineParameter')
    mr = ng.nodes.new('ShaderNodeMath')
    mr.operation = 'MULTIPLY_ADD'
    mr.inputs[1].default_value = width * 0.88
    mr.inputs[2].default_value = width * 0.12
    setr = ng.nodes.new('GeometryNodeSetCurveRadius')
    circ = ng.nodes.new('GeometryNodeCurvePrimitiveCircle')
    circ.inputs['Resolution'].default_value = 4
    circ.inputs['Radius'].default_value = 1.0
    c2m = ng.nodes.new('GeometryNodeCurveToMesh')
    sm = ng.nodes.new('GeometryNodeSetMaterial')
    sm.inputs['Material'].default_value = mat
    ng.links.new(gi.outputs[0], m2c.inputs['Mesh'])
    ng.links.new(m2c.outputs['Curve'], c2m.inputs['Curve'])
    ng.links.new(sp.outputs['Factor'], mr.inputs[0])
    ng.links.new(mr.outputs[0], c2m.inputs['Scale'])      # (Set Curve Radius is ignored by Curve to Mesh in 5.3)
    ng.links.new(circ.outputs['Curve'], c2m.inputs['Profile Curve'])
    ng.links.new(c2m.outputs['Mesh'], sm.inputs['Geometry'])
    ng.links.new(sm.outputs['Geometry'], go.inputs[0])
    md = ob.modifiers.new('SparkTubes', 'NODES')
    md.node_group = ng
    return ng


def write_state(ob, sim, t):
    co, br, ag = sim.state(t)
    me = ob.data
    me.vertices.foreach_set('co', co)
    me.attributes['bright'].data.foreach_set('value', br)
    me.attributes['age'].data.foreach_set('value', ag)
    me.update()
