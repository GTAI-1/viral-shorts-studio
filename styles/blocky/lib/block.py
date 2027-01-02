# SPDX-License-Identifier: GPL-3.0-or-later
'Blocky people and sets in Blender. Everything is a function of the voice second T; there are no keyframes.\n1 unit = 1 stud. A person is 5.2 tall, faces -Y at yaw 0, their right hand is at -X. Z up.'
import bpy, math, os, sys, random, time
import numpy as np
from mathutils import Matrix as M4, Vector as V, Euler
HERE = os.path.dirname(os.path.abspath(__file__))
TEX = HERE + '/tex'
FPS = 30
sin, cos, pi, rad = (math.sin, math.cos, math.pi, math.radians)


# ------------------------------------------------------------ easing
def cl(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def lerp(a, b, u):
    return a + (b - a) * u


def seg(t, a, b):
    return cl((t - a) / (b - a))


def ss(t, a, b):
    u = seg(t, a, b)
    return u * u * (3 - 2 * u)


def oc(t, a, b):
    return 1 - (1 - seg(t, a, b)) ** 3


def ic(t, a, b):
    return seg(t, a, b) ** 3


def back(t, a, b, s=1.7):
    u = seg(t, a, b) - 1
    return 1 + (s + 1) * u ** 3 + s * u * u


def spring(t, f=2.4, z=0.4):
    if t <= 0:
        return 0.0
    w = 2 * pi * f
    d = w * math.sqrt(1 - z * z)
    return 1 - math.exp(-z * w * t) * (cos(d * t) + z * w / d * sin(d * t))


def between(t):
    """The nearest moment between two pictures. Anything sudden (a jump, a cut, a thing that appears) must happen there:
    in the middle of an exposure it would be in two places at once and look like a ghost."""
    return (math.floor(t * FPS) + 0.5) / FPS


def decay(t, f, k):
    return math.exp(-k * t) * sin(2 * pi * f * t) if t > 0 else 0.0


def keys(t, ks):
    """Monotone smooth curve through [(t, value | tuple)]."""
    ts = [k[0] for k in ks]
    vs = [k[1] if isinstance(k[1], (tuple, list)) else (k[1],) for k in ks]
    n = len(ts)
    if t <= ts[0]:
        r = vs[0]
    elif t >= ts[-1]:
        r = vs[-1]
    else:
        i = max((k for k in range(n - 1) if ts[k] <= t))
        h = ts[i + 1] - ts[i]
        u = (t - ts[i]) / h
        r = []
        for c in range(len(vs[0])):
            y = [v[c] for v in vs]
            d = [(y[k + 1] - y[k]) / (ts[k + 1] - ts[k]) for k in range(n - 1)]
            m = lambda k: 0.0 if k in (0, n - 1) or d[k - 1] * d[k] <= 0 else 2 * d[k - 1] * d[k] / (d[k - 1] + d[k])
            r.append((2 * u ** 3 - 3 * u * u + 1) * y[i] + (u ** 3 - 2 * u * u + u) * h * m(i) + (3 * u * u - 2 * u ** 3) * y[i + 1] + (u ** 3 - u * u) * h * m(i + 1))
    return tuple(r) if isinstance(ks[0][1], (tuple, list)) else r[0]


def pick(t, ks):
    """Step function: the last value whose time has come."""
    v = ks[0][1]
    for a, b in ks:
        if t >= a:
            v = b
    return v


def noise(t, k=0):
    return (sin(t * 1.7 + k * 5.1) + sin(t * 2.9 + k * 2.3) * 0.6 + sin(t * 4.3 + k * 9.7) * 0.35) / 1.95


def lin(h):
    h = h.lstrip('#')
    return tuple(((lambda c: c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4))) + (1.0,)


# ------------------------------------------------------------ meshes (own exact normals, so flats stay flat and edges catch the light)
def g_rbox(size, r=0.07, k=2, c=(0, 0, 0)):
    h = np.array(size) / 2
    r = min(r, h.min() * 0.98)
    a = [(-1, math.tan(pi / 4 * (k - i) / k)) for i in range(k + 1)] + [(1, math.tan(pi / 4 * i / k)) for i in range(k + 1)]
    n = len(a)
    Vs, Ns, Fs = ([], [], [])
    for ax in range(3):
        for sg in (-1, 1):
            b = len(Vs) * n * n
            u, w = ((ax + 1) % 3, (ax + 2) % 3)
            p = np.zeros((n, n, 3))
            q = np.zeros((n, n, 3))
            for i, (su, tu) in enumerate(a):
                for j, (sw, tw) in enumerate(a):
                    d = np.zeros(3)
                    d[ax] = sg
                    d[u] = su * tu
                    d[w] = sw * tw
                    d /= np.linalg.norm(d)
                    o = np.zeros(3)
                    o[ax] = sg * (h[ax] - r)
                    o[u] = su * (h[u] - r)
                    o[w] = sw * (h[w] - r)
                    p[i, j] = o + r * d
                    q[i, j] = d
            Vs.append(p.reshape(-1, 3))
            Ns.append(q.reshape(-1, 3))
            I = np.arange(n * n).reshape(n, n) + b
            f = np.stack([I[:-1, :-1], I[1:, :-1], I[1:, 1:], I[:-1, 1:]], -1).reshape(-1, 4)
            Fs.append(f if sg > 0 else f[:, ::-1])
    return (np.concatenate(Vs) + np.array(c), np.concatenate(Ns), np.concatenate(Fs))


def g_lathe(prof, n=24, c=(0, 0, 0), axis=2):
    """prof: [(radius, z, normal_r, normal_z)] from bottom to top."""
    m = len(prof)
    th = np.arange(n) * 2 * pi / n
    P = np.zeros((m, n, 3))
    Q = np.zeros((m, n, 3))
    for i, (r, z, nr, nz) in enumerate(prof):
        P[i] = np.stack([r * np.cos(th), r * np.sin(th), np.full(n, z)], -1)
        Q[i] = np.stack([nr * np.cos(th), nr * np.sin(th), np.full(n, nz)], -1)
    I = np.arange(m * n).reshape(m, n)
    J = np.roll(I, -1, 1)
    F = np.stack([I[:-1], J[:-1], J[1:], I[1:]], -1).reshape(-1, 4)
    P = P.reshape(-1, 3)
    Q = Q.reshape(-1, 3)
    if axis == 0:
        P, Q = (P[:, [2, 0, 1]], Q[:, [2, 0, 1]])
    if axis == 1:
        P, Q = (P[:, [1, 2, 0]], Q[:, [1, 2, 0]])
    return (P + np.array(c), Q, F)


def g_cyl(r, h, b=0.05, n=24, c=(0, 0, 0), axis=2, k=3, r2=None):
    r2 = r if r2 is None else r2
    b = min(b, r * 0.95, r2 * 0.95, h * 0.49)
    A = [i / k * pi / 2 for i in range(k + 1)]
    pr = [(0.0001, -h / 2, 0, -1)] + [(r - b + b * sin(a), -h / 2 + b - b * cos(a), sin(a), -cos(a)) for a in A] + [(r2 - b + b * cos(a), h / 2 - b + b * sin(a), cos(a), sin(a)) for a in A] + [(0.0001, h / 2, 0, 1)]
    return g_lathe(pr, n, c, axis)


def g_ball(r, c=(0, 0, 0), n=24, m=14, s=(1, 1, 1)):
    v, q, f = g_lathe([(max(0.0001, r * sin(pi * i / m)), -r * cos(pi * i / m), sin(pi * i / m), -cos(pi * i / m)) for i in range(m + 1)], n)
    s = np.array(s)
    q = q / s
    q /= np.linalg.norm(q, axis=1, keepdims=True)
    return (v * s + np.array(c), q, f)


def g_torus(R, r, c=(0, 0, 0), n=40, m=14, axis=2, a0=0.0, a1=2 * pi):
    full = abs(a1 - a0 - 2 * pi) < 1e-06
    N = n if full else n + 1
    th = a0 + (a1 - a0) * np.arange(N) / n
    ph = np.arange(m) * 2 * pi / m
    P = np.zeros((N, m, 3))
    Q = np.zeros((N, m, 3))
    for i, t in enumerate(th):
        d = np.array([cos(t), sin(t), 0])
        Q[i] = np.outer(np.cos(ph), d) + np.outer(np.sin(ph), [0, 0, 1])
        P[i] = d * R + Q[i] * r
    I = np.arange(N * m).reshape(N, m)
    I2 = np.roll(I, -1, 0) if full else I[1:]
    I1 = I if full else I[:-1]
    F = np.stack([I1, I2, np.roll(I2, -1, 1), np.roll(I1, -1, 1)], -1).reshape(-1, 4)
    P, Q = (P.reshape(-1, 3), Q.reshape(-1, 3))
    if axis == 0:
        P, Q = (P[:, [2, 0, 1]], Q[:, [2, 0, 1]])
    if axis == 1:
        P, Q = (P[:, [1, 2, 0]], Q[:, [1, 2, 0]])
    return (P + np.array(c), Q, F)


def rot(g, e, about=(0, 0, 0)):
    R = np.array(Euler([rad(a) for a in e]).to_matrix())
    a = np.array(about)
    return ((g[0] - a) @ R.T + a, g[1] @ R.T, g[2])


def mv(g, d):
    return (g[0] + np.array(d), g[1], g[2])


def g_stud(size, r=0.07, dens=1.0, k=2, h=0.17, sr=0.29):
    """A studded brick: a rounded box with round studs on top."""
    x, y, z = size
    nx, ny = (max(1, round(x * dens)), max(1, round(y * dens)))
    out = [g_rbox(size, r, k)]
    s = g_cyl(sr, h + 0.05, 0.045, 18, k=2)
    out += [mv(s, ((i + 0.5) * x / nx - x / 2, (j + 0.5) * y / ny - y / 2, z / 2 + h / 2 - 0.025)) for i in range(nx) for j in range(ny)]
    return out


def mesh(name, parts):
    """parts: [(geometry or list of geometries, material)] -> one mesh with material slots."""
    P, N, F, MI, off = ([], [], [], [], 0)
    me = bpy.data.meshes.new(name)
    for i, (gs, m) in enumerate(parts):
        me.materials.append(m)
        for g in gs if isinstance(gs, list) else [gs]:
            P.append(g[0])
            N.append(g[1])
            F.append(g[2] + off)
            off += len(g[0])
            MI.append(np.full(len(g[2]), i))
    P, N, F, MI = (np.concatenate(P), np.concatenate(N), np.concatenate(F), np.concatenate(MI))
    nf = len(F)
    me.vertices.add(len(P))
    me.vertices.foreach_set('co', P.astype('f').ravel())
    me.loops.add(nf * 4)
    me.loops.foreach_set('vertex_index', F.astype('i').ravel())
    me.polygons.add(nf)
    me.polygons.foreach_set('loop_start', np.arange(0, nf * 4, 4, dtype='i'))
    me.polygons.foreach_set('material_index', MI.astype('i'))
    me.polygons.foreach_set('use_smooth', np.ones(nf, bool))
    me.update(calc_edges=True)
    me.normals_split_custom_set_from_vertices(N.astype('f'))
    return me


def ob(name, parts_or_mesh, loc=(0, 0, 0), e=(0, 0, 0), s=1.0, shadow=True):
    me = parts_or_mesh if isinstance(parts_or_mesh, bpy.types.Mesh) else mesh(name, parts_or_mesh if isinstance(parts_or_mesh, list) and isinstance(parts_or_mesh[0], tuple) and (len(parts_or_mesh[0]) == 2) else [parts_or_mesh])
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    o.matrix_world = TR(loc, e, s)
    if not shadow:
        o.visible_shadow = False
    return o


def TR(loc=(0, 0, 0), e=(0, 0, 0), s=1.0):
    s = (s, s, s) if isinstance(s, (int, float)) else s
    return M4.Translation(loc) @ Euler([rad(a) for a in e]).to_matrix().to_4x4() @ M4.Diagonal((*s, 1))


def quad(name, w, h, m, loc=(0, 0, 0), e=(0, 0, 0)):
    """A flat picture, facing -Y, with UVs."""
    me = bpy.data.meshes.new(name)
    me.from_pydata([(-w / 2, 0, -h / 2), (w / 2, 0, -h / 2), (w / 2, 0, h / 2), (-w / 2, 0, h / 2)], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new()
    for i, c in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))):
        uv.data[i].uv = c
    me.materials.append(m)
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    o.matrix_world = TR(loc, e)
    return o


# ------------------------------------------------------------ materials
_m = {}


class G:
    """A tiny node-graph helper."""

    def __init__(s, name):
        s.m = bpy.data.materials.new(name)
        s.t = s.m.node_tree
        [s.t.nodes.remove(n) for n in list(s.t.nodes)]
        s.o = s.t.nodes.new('ShaderNodeOutputMaterial')

    def n(s, t, ins=None, **kw):
        n = s.t.nodes.new('ShaderNode' + t)
        [setattr(n, k, v) for k, v in kw.items()]
        for k, v in (ins or {}).items():
            s.put(n.inputs[k], v)
        return n

    def put(s, i, v):
        if hasattr(v, 'is_output'):
            s.t.links.new(v, i)
        elif isinstance(v, str):
            i.default_value = lin(v)
        else:
            i.default_value = v

    def math(s, op, a, b=0.0, c=None):
        d = {0: a, 1: b}
        d.update({2: c} if c is not None else {})
        return s.n('Math', d, operation=op).outputs[0]

    def mix(s, f, a, b, mode='MIX'):
        return s.n('Mix', {0: f, 6: a, 7: b}, data_type='RGBA', blend_type=mode).outputs[2]

    def ramp(s, f, stops):
        r = s.n('ValToRGB', {0: f})
        e = r.color_ramp.elements
        [e.new(0.5) for _ in range(len(stops) - 2)]
        [(setattr(e[i], 'position', p), setattr(e[i], 'color', lin(c))) for i, (p, c) in enumerate(stops)]
        return r.outputs[0]

    def ramp_const(s, f, cols):
        o = s.ramp(f, [(i / len(cols), c) for i, c in enumerate(cols)])
        s.t.nodes[-1].color_ramp.interpolation = 'CONSTANT'
        return o

    def pbr(s, col, rough=0.4, spec=0.45, coat=0.0, em=None, es=0.0, bump=None, sss=0.0, metal=0.0, normal=None):
        d = {'Base Color': col, 'Roughness': rough, 'Specular IOR Level': spec, 'Coat Weight': coat, 'Coat Roughness': 0.15, 'Metallic': metal}
        if em is not None:
            d.update({'Emission Color': em, 'Emission Strength': es})
        if sss:
            d.update({'Subsurface Weight': sss, 'Subsurface Radius': (0.3, 0.12, 0.06), 'Subsurface Scale': 0.4})
        p = s.n('BsdfPrincipled', d)
        if bump:
            b = s.n('Bump', {'Height': bump[0], 'Strength': bump[1], 'Distance': 0.05})
            s.t.links.new(b.outputs[0], p.inputs['Normal'])
        s.t.links.new(p.outputs[0], s.o.inputs[0])
        return s.m


def mat(h, rough=0.38, spec=0.45, coat=0.0, metal=0.0, es=0.0, sss=0.0):
    k = (h, rough, spec, coat, metal, es, sss)
    if k not in _m:
        _m[k] = G(f'{h}_{rough}').pbr(h, rough, spec, coat, h if es else None, es, metal=metal, sss=sss)
    return _m[k]


def see_through(deep, bright, clear=.66):
    """Jelly, glass, ice: clear in the middle, strong colour at the edge, a wet shine, and light goes through it."""
    k = ('see', deep, bright, clear)
    if k in _m:
        return _m[k]
    g = G(f'see_{deep}_{bright}')
    face = g.n('LayerWeight', {'Blend': .42}).outputs['Facing']
    col = g.ramp(face, [(.10, bright), (.85, deep)])
    body = g.n('BsdfPrincipled', {'Base Color': col, 'Roughness': .12, 'Coat Weight': 1.0, 'Coat Roughness': .04, 'Emission Color': col, 'Emission Strength': .42}).outputs[0]
    thru = g.n('BsdfTransparent', {0: g.mix(.55, '#FFFFFF', bright)}).outputs[0]
    shade = g.n('BsdfTransparent', {0: g.mix(.80, '#FFFFFF', bright)}).outputs[0]
    a = g.math('ADD', 1 - clear, g.math('MULTIPLY', face, clear * .85))
    a = g.math('MULTIPLY', a, g.math('SUBTRACT', 1.0, g.n('NewGeometry').outputs['Backfacing']))      # only the near wall counts, or the finished light turns it solid
    one = g.n('MixShader', {0: a, 1: thru, 2: body}).outputs[0]
    out = g.n('MixShader', {0: g.n('LightPath').outputs['Is Shadow Ray'], 1: one, 2: shade})
    g.t.links.new(out.outputs[0], g.o.inputs[0])
    g.m.surface_render_method = 'BLENDED'
    g.m.use_transparency_overlap = False
    _m[k] = g.m
    return g.m


def glow(h, k):
    return _m.setdefault(('glow', h, k), _glow(h, k))


def _glow(h, k):
    g = G('glow' + h)
    e = g.n('Emission', {0: h, 1: k})
    g.t.links.new(e.outputs[0], g.o.inputs[0])
    return g.m


def wood(a='#B9793F', b='#8A5227', scale=1.0, axis=1, rough=0.34, coat=0.15, name='wood', perobj=0.25):
    g = G(name)
    tc = g.n('TexCoord').outputs['Object']
    oi = g.n('ObjectInfo').outputs['Random']
    sc = [2.2 * scale] * 3
    sc[axis] = 0.16 * scale
    off = g.n('CombineXYZ', {0: g.math('MULTIPLY', oi, 37.0), 1: g.math('MULTIPLY', oi, 91.0), 2: g.math('MULTIPLY', oi, 13.0)}).outputs[0]
    v = g.n('Mapping', {'Vector': tc, 'Scale': sc, 'Location': off}).outputs[0]
    n1 = g.n('TexNoise', {'Vector': v, 'Scale': 1.6, 'Detail': 5.0, 'Distortion': 0.7}).outputs[0]
    n2 = g.n('TexNoise', {'Vector': v, 'Scale': 9.0, 'Detail': 3.0}).outputs[0]
    f = g.math('ADD', g.math('MULTIPLY', n1, 0.75), g.math('MULTIPLY', n2, 0.25))
    c = g.ramp(f, [(0.3, b), (0.7, a)])
    hv = g.n('HueSaturation', {'Color': c, 'Value': g.math('ADD', 1 - perobj / 2, g.math('MULTIPLY', oi, perobj))}).outputs[0]
    return g.pbr(hv, rough, 0.4, coat, bump=(n2, 0.12))


def objmat(rough=0.34, coat=0.1, es=0.0):
    """Plastic in the object's own colour."""
    k = ('obj', rough, coat, es)
    if k not in _m:
        g = G('objcol')
        c = g.n('ObjectInfo').outputs['Color']
        _m[k] = g.pbr(c, rough, 0.45, coat, c if es else None, es)
    return _m[k]


def lava(k=3.2, sc=0.16):
    """Glowing lava; obj.color R = seconds / 20."""
    g = G('lava')
    w = g.math('MULTIPLY', g.n('SeparateColor', {0: g.n('ObjectInfo').outputs['Color']}).outputs[0], 14.0)
    p = g.n('NewGeometry').outputs['Position']
    n = g.n('TexNoise', {'Vector': p, 'W': w, 'Scale': sc, 'Detail': 3.0, 'Distortion': 1.1}, noise_dimensions='4D').outputs[0]
    v = g.n('TexVoronoi', {'Vector': p, 'W': g.math('MULTIPLY', w, 0.6), 'Scale': sc * 2.2, 'Smoothness': 0.6}, voronoi_dimensions='4D', feature='SMOOTH_F1').outputs[0]
    f = g.math('ADD', g.math('MULTIPLY', n, 0.72), g.math('MULTIPLY', v, 0.42))
    c = g.ramp(f, [(0.34, '#FFE24A'), (0.46, '#FF9A12'), (0.6, '#F4480A'), (0.78, '#B01806')])
    lp = g.n('LightPath').outputs[0]
    e = g.n('Emission', {0: g.mix(lp, '#FFA24A', c), 1: g.math('ADD', g.math('MULTIPLY', lp, 0.98 - k), k)})
    g.t.links.new(e.outputs[0], g.o.inputs[0])
    return g.m


def image(name, path, em=0.0, rough=0.5, seq=None, coat=0.0):
    g = G(name)
    im = bpy.data.images.load(path, check_existing=True)
    t = g.n('TexImage', image=im)
    if em:
        g.pbr('#000000', rough, 0.4, coat, t.outputs[0], em)
    else:
        g.pbr(t.outputs[0], rough, 0.4, coat)
    g.m['img'] = t.name
    return g.m


def setimg(m, path):
    n = m.node_tree.nodes[m['img']]
    im = bpy.data.images.load(path, check_existing=True)
    if n.image != im:
        n.image = im


def rnd_col(g, cols, k):
    return g.ramp_const(g.math('FRACT', g.math('MULTIPLY', g.n('ObjectInfo').outputs['Random'], k)), cols)


def face_mat(skin, rough=0.36, sss=0.0, off=0.0, cols=None):
    """Skin with a printed face: obj.color = (tile / 32, gaze x, gaze z, -). off: height of the head centre in the object; cols: random skins."""
    k = ('face', skin, off)
    if k in _m:
        return _m[k]
    g = G('face' + skin)
    xyz = list(g.n('SeparateXYZ', {0: g.n('TexCoord').outputs['Object']}).outputs)
    xyz[2] = g.math('SUBTRACT', xyz[2], off)
    oi = g.n('ObjectInfo')
    c = g.n('SeparateColor', {0: oi.outputs['Color']}).outputs
    idx = g.math('ROUND', g.math('MULTIPLY', c[0], 32.0))
    co = g.math('FLOORED_MODULO', idx, 6.0)
    ro = g.math('FLOOR', g.math('DIVIDE', g.math('ADD', idx, 0.01), 6.0))
    front = g.math('MULTIPLY', g.math('LESS_THAN', xyz[1], 0.0), g.math('LESS_THAN', g.math('ABSOLUTE', xyz[2]), 0.7))
    skin = rnd_col(g, cols, 13.7) if cols else skin

    def tex(f, gx=0.0, gz=0.0):
        u = g.math('SUBTRACT', g.math('ADD', g.math('DIVIDE', xyz[0], 1.5), 0.5), gx)
        v = g.math('SUBTRACT', g.math('ADD', g.math('DIVIDE', xyz[2], 1.5), 0.5), gz)
        inn = g.math('MULTIPLY', g.math('LESS_THAN', g.math('ABSOLUTE', g.math('SUBTRACT', u, 0.5)), 0.495), g.math('LESS_THAN', g.math('ABSOLUTE', g.math('SUBTRACT', v, 0.5)), 0.495))
        q = g.n('CombineXYZ', {0: g.math('DIVIDE', g.math('ADD', co, u), 6.0), 1: g.math('SUBTRACT', 1.0, g.math('DIVIDE', g.math('SUBTRACT', g.math('ADD', ro, 1.0), v), 4.0))}).outputs[0]
        im = bpy.data.images.load(f'{TEX}/{f}', check_existing=True)
        if 'mask' in f:
            im.colorspace_settings.name = 'Non-Color'
        n = g.n('TexImage', {0: q}, image=im)
        return (n.outputs[0], g.math('MULTIPLY', n.outputs[1], inn))
    r, ra = tex('f_rest.png')
    gx = g.math('MULTIPLY', g.math('SUBTRACT', c[1], 0.5), 0.16)
    gz = g.math('MULTIPLY', g.math('SUBTRACT', c[2], 0.5), 0.16)
    p, pa = tex('f_pup.png', gx, gz)
    mk, _ = tex('f_mask.png')
    col = g.mix(g.math('MULTIPLY', ra, front), skin, r)
    col = g.mix(g.math('MULTIPLY', g.math('MULTIPLY', pa, mk), front), col, p)
    _m[k] = g.pbr(col, rough, 0.45, 0.12)
    return _m[k]


KINDS = ['classic', 'classic_b', 'focus', 'tongue', 'shock', 'shock2', 'scream', 'panic', 'yell', 'yell2', 'dread', 'smug', 'joy', 'ko', 'lady_side', 'lady_yell', 'lady_yell2', 'lady_sweet', 'girl', 'chill', 'cheer', 'girl_yay', 'girl_side', 'girl_shock']

# ------------------------------------------------------------ people
PEOPLE = []
HEAD = dict(r=0.63, h=1.22, b=0.24)


class Person:
    """Torso, head, two arms, two legs. extras: {part: [(geometry, material)]} in that part's own space (origin = part centre)."""

    def __init__(s, name, skin, shirt, pants, sleeves=None, extras=None, shoes=None, k=3):
        PEOPLE.append(s)
        s.name = name
        sl = sleeves or shirt
        b = 0.075
        ex = extras or {}
        f = lambda n, parts: ob(f'{name}_{n}', parts + ex.get(n, []))
        e = 0.012
        s.o = {'torso': f('torso', [(g_rbox((2 - e, 1 - e, 2 - e), b, k), shirt)]), 'head': f('head', [([g_cyl(HEAD['r'], HEAD['h'], HEAD['b'], 40, k=6)], face_mat(skin))])}
        for n in ('armR', 'armL'):
            s.o[n] = f(n, [(g_rbox((1 - e, 1 - e, 2 - e), b, k), sl if isinstance(sl, bpy.types.Material) else mat(sl))])
        for n in ('legR', 'legL'):
            s.o[n] = f(n, [(g_rbox((1 - e, 1 - e, 2 - e), b, k), pants)] + ([(g_rbox((1.04, 1.12, 0.42), 0.08, k, (0, -0.05, -0.8)), shoes)] if shoes else []))
        s.props = {}

    def hide(s, h=True):
        for o in list(s.o.values()) + list(s.props.values()):
            o.hide_render = h

    def pose(s, pos=(0, 0, 0), yaw=0.0, pitch=0.0, roll=0.0, spin=0.0, sroll=0.0, tw=0.0, hy=0.0, hp=0.0, hr=0.0, aR=(0, 4, 0), aL=(0, 4, 0), lR=(0, 0), lL=(0, 0), sq=1.0, face='classic', gaze=(0, 0), ground=None, hop=0.0, hz=0.0, scale=1.0):
        """Angles in degrees. arms (swing forward, out, twist); legs (swing forward, out). ground: plant the lowest foot corner on this height + hop."""
        R = lambda a, ax: M4.Rotation(rad(a), 4, ax)
        T = M4.Translation
        sx = 1 / math.sqrt(max(sq, 0.2))
        base = R(yaw, 'Z') @ M4.Diagonal((sx * scale, sx * scale, sq * scale, 1))
        c = T((0, 0, 2.6)) @ R(spin, 'X') @ R(sroll, 'Y') @ T((0, 0, -2.6))
        body = base @ c @ T((0, 0, 2)) @ R(roll, 'Y') @ R(pitch, 'X') @ R(tw, 'Z') @ T((0, 0, -2))
        W = {'torso': body @ T((0, 0, 3)), 'head': body @ T((0, 0, 4.02)) @ R(hy, 'Z') @ R(hp, 'X') @ R(hr, 'Y') @ T((0, 0, HEAD['h'] / 2 + hz))}
        for n, sg, a in (('armR', -1, aR), ('armL', 1, aL)):
            sh = 1.505 + 0.2 * abs(sin(2 * rad(cl(a[1], 0, 90))))
            W[n] = body @ T((sg * sh, 0, 3.5)) @ R(-a[0], 'X') @ R(-sg * a[1], 'Y') @ R(a[2] if len(a) > 2 else 0, 'Z') @ T((0, 0, -0.5))
        for n, sg, a in (('legR', -1, lR), ('legL', 1, lL)):
            W[n] = base @ c @ T((sg * (0.505 + 0.16 * abs(sin(2 * rad(cl(a[1], 0, 90))))), 0, 2)) @ R(-a[0], 'X') @ R(-sg * a[1], 'Y') @ T((0, 0, -1))
        if ground is not None:
            lo = min(((W[n] @ V((x, y, -1))).z for n in ('legR', 'legL') for x in (-0.5, 0.5) for y in (-0.5, 0.5)))
            pos = (pos[0], pos[1], ground + hop - lo)
        O = T(pos)
        s.W = {n: O @ w for n, w in W.items()}
        s.pos = V(pos)
        for n, w in s.W.items():
            s.o[n].matrix_world = w
        s.o['head'].color = (KINDS.index(face) / 32, 0.5 + gaze[0] * 0.5, 0.5 + gaze[1] * 0.5, 1)
        for n, (part, loc) in getattr(s, 'held', {}).items():
            s.props[n].matrix_world = s.W[part] @ loc

    def hold(s, name, o, part, loc):
        s.props[name] = o
        s.held = getattr(s, 'held', {})
        s.held[name] = (part, loc)

    def at(s, part, p):
        return s.W[part] @ V(p)


def run_cycle(ph, amp=52, arm=62):
    """Legs and arms for a run; ph counts steps (1 = one step)."""
    a = sin(pi * ph)
    return dict(lR=(amp * a, 1), lL=(-amp * a, 1), aR=(-arm * a, 7), aL=(arm * a, 7))


# ------------------------------------------------------------ camera, light, render
class Cam:

    def __init__(s, fstop=2.0):
        c = bpy.data.cameras.new('cam')
        s.o = bpy.data.objects.new('cam', c)
        bpy.context.scene.collection.objects.link(s.o)
        bpy.context.scene.camera = s.o
        c.sensor_fit = 'VERTICAL'
        c.sensor_height = 36
        c.clip_end = 3000
        c.clip_start = 0.05
        c.dof.use_dof = True
        c.dof.aperture_fstop = fstop
        s.c = c

    def look(s, eye, tgt, fov=50, roll=0.0, focus=None, fstop=None, shake=(0, 0, 0)):
        """fov = vertical degrees."""
        eye = V(eye) + V(shake)
        d = V(tgt) - eye
        q = d.to_track_quat('-Z', 'Y').to_matrix().to_4x4()
        s.o.matrix_world = M4.Translation(eye) @ q @ M4.Rotation(rad(roll), 4, 'Z')
        s.c.lens = 18 / math.tan(rad(fov) / 2)
        s.c.dof.focus_distance = max(0.2, (V(focus if focus is not None else tgt) - eye).length if not isinstance(focus, (int, float)) else focus)
        if fstop:
            s.c.dof.aperture_fstop = fstop


def light(kind, loc=(0, 0, 0), e=(0, 0, 0), power=10, col='#FFFFFF', size=1.0, size2=None):
    l = bpy.data.lights.new(kind, kind)
    l.energy = power
    l.color = lin(col)[:3]
    o = bpy.data.objects.new(kind, l)
    bpy.context.scene.collection.objects.link(o)
    o.matrix_world = TR(loc, e)
    if kind == 'AREA':
        l.shape = 'RECTANGLE'
        l.size = size
        l.size_y = size2 or size
    elif kind == 'SUN':
        l.angle = rad(size)
    else:
        l.shadow_soft_size = size
    return o


def aim(o, loc, tgt):
    o.matrix_world = M4.Translation(loc) @ (V(tgt) - V(loc)).to_track_quat('-Z', 'Y').to_matrix().to_4x4()


def world(top='#3FA0F0', hor='#CBEBFF', low='#9AD0F5', k=1.0):
    w = bpy.data.worlds.new('w')
    bpy.context.scene.world = w
    t = w.node_tree
    bg = t.nodes['Background']
    tc = t.nodes.new('ShaderNodeTexCoord')
    sp = t.nodes.new('ShaderNodeSeparateXYZ')
    r = t.nodes.new('ShaderNodeValToRGB')
    mp = t.nodes.new('ShaderNodeMapRange')
    mp.inputs[1].default_value = -1.0
    mp.inputs[2].default_value = 1.0
    t.links.new(tc.outputs['Generated'], sp.inputs[0])
    t.links.new(sp.outputs[2], mp.inputs[0])
    t.links.new(mp.outputs[0], r.inputs[0])
    t.links.new(r.outputs[0], bg.inputs[0])
    e = r.color_ramp.elements
    e[0].position = 0.38
    e[0].color = lin(low)
    e[1].position = 0.88
    e[1].color = lin(top)
    m = e.new(0.52)
    m.color = lin(hor)
    bg.inputs[1].default_value = k
    return bg


def gpu():
    """Use the graphics card, whatever make it is. Returns its kind, or None when there is only the processor."""
    p = bpy.context.preferences.addons['cycles'].preferences
    for kind in ('METAL', 'OPTIX', 'CUDA', 'HIP', 'ONEAPI'):
        try:
            p.compute_device_type = kind
        except TypeError:
            continue
        p.get_devices()
        found = [d for d in p.devices if d.type == kind]
        if found:
            for d in p.devices:
                d.use = d.type == kind
            return kind


def setup(eng='CYCLES', w=1080, h=1920, pct=100, spp=28, blur=0.42, exposure=0.0):
    """An empty world with the right camera, colours and light settings. CYCLES = real light, slow. EEVEE = game-style light, quick."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _m.clear()
    sc = bpy.context.scene
    r = sc.render
    r.resolution_x, r.resolution_y, r.resolution_percentage = (w, h, pct)
    r.fps = FPS
    r.use_motion_blur = blur > 0
    r.motion_blur_shutter = blur or 0.1
    im = r.image_settings
    im.file_format = 'PNG'
    im.color_mode = 'RGB'
    im.color_depth = '8'
    im.compression = 15
    vs = sc.view_settings
    vs.view_transform = 'Khronos PBR Neutral'
    vs.exposure = exposure
    r.filter_size = 1.3
    r.use_persistent_data = False    # True looks faster, but a wall can turn black halfway through a long render
    if eng == 'CYCLES':
        r.engine = 'CYCLES'
        kind = gpu()
        c = sc.cycles
        c.device = 'GPU' if kind else 'CPU'
        c.samples = spp
        c.use_adaptive_sampling = True
        c.adaptive_threshold = 0.02
        c.use_denoising = True
        c.denoiser = 'OPENIMAGEDENOISE'
        c.denoising_use_gpu = bool(kind)
        c.max_bounces = 5
        c.diffuse_bounces = 3
        c.glossy_bounces = 2
        c.transmission_bounces = 2
        c.sample_clamp_indirect = 4.0
        c.caustics_reflective = c.caustics_refractive = False
        c.blur_glossy = 1.0
    else:
        r.engine = 'BLENDER_EEVEE'
        e = sc.eevee
        e.taa_render_samples = spp
        e.use_raytracing = True
        e.use_fast_gi = True
        e.fast_gi_distance = 6.0
        e.use_shadows = True
        e.shadow_ray_count = 2
    return sc


def argv():
    a = sys.argv[sys.argv.index('--') + 1:]
    d = {}
    i = 0
    while i < len(a):
        if a[i].startswith('--'):
            nxt = a[i + 1] if i + 1 < len(a) and (not a[i + 1].startswith('--')) else True
            d[a[i][2:]] = nxt
            i += 1 if nxt is True else 2
        else:
            i += 1
    return d


def keeper():
    """One tiny triangle per material, always visible and out of sight: keeps every material loaded, or Cycles mixes colours up when things appear mid-run."""
    ms = [m for m in bpy.data.materials if m.users]
    me = bpy.data.meshes.new('keep')
    v, f = ([], [])
    for i in range(len(ms)):
        v += [(i * 0.002, 0, 0), (i * 0.002 + 0.001, 0, 0), (i * 0.002, 0.001, 0)]
        f.append((3 * i, 3 * i + 1, 3 * i + 2))
    me.from_pydata(v, [], f)
    [me.materials.append(m) for m in ms]
    me.polygons.foreach_set('material_index', list(range(len(ms))))
    me.update()
    o = bpy.data.objects.new('keep', me)
    bpy.context.scene.collection.objects.link(o)
    o.location = (0, 0, -400)


def go(frame, frames, out):
    """Render the frame numbers into out/00000.png ... frame(T) places the whole world at second T."""
    sc = bpy.context.scene
    F0 = 10
    keeper()

    def h(scene, *_):
        frame((scene.frame_current - F0 + scene.frame_subframe) / FPS)
    bpy.app.handlers.frame_change_pre.clear()
    bpy.app.handlers.frame_change_pre.append(h)
    for f in frames:
        sc.frame_set(f + F0)
        sc.render.filepath = f'{out}/{f:05d}.png'
        bpy.ops.render.render(write_still=True)
        print(f'FRAME {f}', flush=True)
