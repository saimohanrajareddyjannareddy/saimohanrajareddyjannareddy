"""Small modelling kit: accumulates bevelled parts into one mesh, plus shared materials."""
import bpy, math, random
from mathutils import Matrix, Vector, Euler

BEVEL_W = 0.08  # modifier width; each edge scales it down through its bevel weight


def T(x=0, y=0, z=0, rz=0, rx=0, ry=0, s=1):
    return Matrix.Translation((x, y, z)) @ Euler((rx, ry, rz)).to_matrix().to_4x4() @ Matrix.Scale(s, 4)


def sup(t, n):
    c, s = math.cos(t), math.sin(t)
    return math.copysign(abs(c) ** (2 / n), c), math.copysign(abs(s) ** (2 / n), s)


def round_rect(sx, sy, r, seg=6):
    pts = []
    r = max(0.001, min(r, sx / 2 - .001, sy / 2 - .001))
    for cx, cy, a0 in ((sx/2-r, sy/2-r, 0), (-sx/2+r, sy/2-r, 90), (-sx/2+r, -sy/2+r, 180), (sx/2-r, -sy/2+r, 270)):
        for i in range(seg + 1):
            a = math.radians(a0 + 90 * i / seg)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


class MB:
    def __init__(self):
        self.v, self.f, self.m, self.w, self.mats = [], [], [], {}, []
        self.M = Matrix()

    def mi(self, mat):
        if mat not in self.mats:
            self.mats.append(mat)
        return self.mats.index(mat)

    def add(self, vs, fs, mat, M=None, sharp=()):
        """mat: a material name or one name per face. sharp: [(a,b,width)] edges to bevel."""
        o = len(self.v)
        X = self.M @ M if M is not None else self.M
        self.v += [tuple(X @ Vector(p)) for p in vs]
        self.f += [tuple(i + o for i in f) for f in fs]
        self.m += [self.mi(mat)] * len(fs) if isinstance(mat, str) else [self.mi(x) for x in mat]
        for a, b, w in sharp:
            self.w[(min(a, b) + o, max(a, b) + o)] = min(1, w / BEVEL_W)

    def box(self, x, y, z, sx, sy, sz, mat, rz=0, b=.03, M=None):
        """Box centred on x,y with its base at z."""
        b = min(b, .3 * min(sx, sy, sz))
        vs = [(i*sx/2, j*sy/2, k*sz) for k in (0, 1) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        fs = [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
        es = [(0,1),(1,2),(2,3),(3,0),(4,5),(5,6),(6,7),(7,4),(0,4),(1,5),(2,6),(3,7)]
        X = T(x, y, z, rz)
        self.add(vs, fs, mat, M @ X if M is not None else X, [(a, c, b) for a, c in es])

    def prism(self, pts, z0, z1, mat, side=None, b=.03, M=None, bottom=True):
        n = len(pts)
        vs = [(x, y, z0) for x, y in pts] + [(x, y, z1) for x, y in pts]
        fs = [(i, (i+1) % n, n+(i+1) % n, n+i) for i in range(n)] + [tuple(range(n, 2*n))]
        ms = [side or mat] * n + [mat]
        if bottom:
            fs.append(tuple(range(n-1, -1, -1))); ms.append(side or mat)
        b = min(b, .3 * abs(z1 - z0))
        self.add(vs, fs, ms, M, [(n+i, n+(i+1) % n, b) for i in range(n)])

    def cyl(self, x, y, z, r, h, mat, r2=None, seg=24, b=.02, M=None):
        r2 = r if r2 is None else r2
        n = seg
        vs = [(rr*math.cos(2*math.pi*i/n), rr*math.sin(2*math.pi*i/n), zz) for rr, zz in ((r, 0), (r2, h)) for i in range(n)]
        fs = [(i, (i+1) % n, n+(i+1) % n, n+i) for i in range(n)] + [tuple(range(n, 2*n)), tuple(range(n-1, -1, -1))]
        b = min(b, .3*h, .4*min(r, r2))
        sh = [(k+i, k+(i+1) % n, b) for k in (0, n) for i in range(n)]
        X = T(x, y, z)
        self.add(vs, fs, mat, M @ X if M is not None else X, sh)

    def tube(self, p, q, r, mat, r2=None, seg=12, caps=True):
        """Capsule-like rod between two points."""
        p, q = Vector(p), Vector(q)
        r2 = r if r2 is None else r2
        d = q - p; L = d.length
        R = d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
        prof = [(0, -r)] if caps else []
        if caps:
            prof += [(r*math.cos(a), r*math.sin(a)) for a in (-1.05, -.55)]
        prof += [(r, 0), (r2, L)]
        if caps:
            prof += [(r2*math.cos(a), L + r2*math.sin(a)) for a in (.55, 1.05)] + [(0, L + r2)]
        self.lathe(prof, mat, Matrix.Translation(p) @ R, seg)

    def lathe(self, prof, mat, M=None, seg=32):
        """Revolve (radius, z) profile around Z. mat may be one name per profile segment."""
        vs, fs, ms = [], [], []
        for r, z in prof:
            for i in range(seg):
                a = 2*math.pi*i/seg
                vs.append((r*math.cos(a), r*math.sin(a), z))
        for k in range(len(prof)-1):
            for i in range(seg):
                j = (i+1) % seg
                fs.append((k*seg+i, k*seg+j, (k+1)*seg+j, (k+1)*seg+i))
                ms.append(mat if isinstance(mat, str) else mat[k])
        self.add(vs, fs, ms, M)

    def loft(self, rings, mat, M=None, caps=True):
        """rings: equal-length lists of 3D points. mat: name or f(ring, i)->name."""
        n = len(rings[0]); vs = [p for r in rings for p in r]; fs, ms = [], []
        for k in range(len(rings)-1):
            for i in range(n):
                j = (i+1) % n
                fs.append((k*n+i, k*n+j, (k+1)*n+j, (k+1)*n+i))
                ms.append(mat if isinstance(mat, str) else mat(k, i))
        if caps:
            fs.append(tuple(range(n-1, -1, -1))); ms.append(ms[0])
            fs.append(tuple(range((len(rings)-1)*n, len(rings)*n))); ms.append(ms[-1])
        self.add(vs, fs, ms, M)

    def ball(self, x, y, z, rx, ry, rz, mat, seg=20, M=None):
        k = seg // 2
        prof = [(math.sin(math.pi*i/k), -math.cos(math.pi*i/k)) for i in range(k+1)]
        X = T(x, y, z) @ Matrix.Diagonal((rx, ry, rz, 1))
        self.lathe(prof, mat, M @ X if M is not None else X, seg)

    def build(self, name, coll=None, bake=False, angle=35):
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.v, [], self.f)
        for m in self.mats:
            me.materials.append(MATS[m])
        me.polygons.foreach_set('material_index', self.m)
        me.polygons.foreach_set('use_smooth', [True]*len(self.f))
        ob = bpy.data.objects.new(name, me)
        (coll or bpy.context.scene.collection).objects.link(ob)
        if self.w:
            at = me.attributes.new('bevel_weight_edge', 'FLOAT', 'EDGE')
            vals = [self.w.get((min(e.vertices), max(e.vertices)), 0) for e in me.edges]
            at.data.foreach_set('value', vals)
            md = ob.modifiers.new('Bevel', 'BEVEL')
            md.width, md.segments, md.limit_method = BEVEL_W, 3, 'WEIGHT'
            md.use_clamp_overlap = False
            md.harden_normals = True
        me.set_sharp_from_angle(angle=math.radians(angle))
        me.update()
        if bake:
            bake_mods(ob)
        return ob


def bake_mods(ob):
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    old = ob.data
    ob.modifiers.clear()
    ob.data = me
    me.name = old.name
    bpy.data.meshes.remove(old)


def auto_bevel(ob, maxw=.03, deg=40):
    """Bevel every edge that is still sharp (lofts, boolean cuts), sized to its surroundings."""
    import bmesh
    me = ob.data; bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    ly = bm.edges.layers.float.get('bevel_weight_edge') or bm.edges.layers.float.new('bevel_weight_edge'); n = 0
    for e in bm.edges:
        e[ly] = 0
        if len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(deg):
            near = [x.calc_length() for v in e.verts for x in v.link_edges if x is not e and x.calc_face_angle(0) <= math.radians(deg)] or [x.calc_length() for f in e.link_faces for x in f.edges]
            w = min(maxw, .3*min(near))
            if w > .0008: e[ly] = w/BEVEL_W; n += 1
    skipped = sum(1 for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(deg) and e[ly] == 0 and e.calc_length() > .01)
    print('BEVEL', ob.name, 'edges bevelled', n, 'left sharp', skipped)
    bm.to_mesh(me); bm.free()
    if n:
        md = ob.modifiers.new('Bevel', 'BEVEL'); md.width, md.segments, md.limit_method = BEVEL_W, 3, 'WEIGHT'
        md.use_clamp_overlap = False; md.harden_normals = True
        bake_mods(ob)
    return n


# ------------------------------------------------------------------ materials
MATS = {}


def srgb(h):
    c = [int(h[i:i+2], 16)/255 for i in (0, 2, 4)]
    return tuple(x/12.92 if x <= .04045 else ((x+.055)/1.055)**2.4 for x in c) + (1,)


def mat(name, hexcol, rough=.5, metal=0, coat=0, var=.0, scale=2., bump=0., bscale=60., emit=0, trans=0, spec=.5, rvar=0):
    """Principled material with optional procedural colour/roughness variation and bump."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    c = srgb(hexcol)
    b.inputs['Base Color'].default_value = c
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    b.inputs['Coat Weight'].default_value = coat
    b.inputs['Coat Roughness'].default_value = .04
    b.inputs['Specular IOR Level'].default_value = spec
    if trans:
        b.inputs['Transmission Weight'].default_value = trans
    if emit:
        b.inputs['Emission Color'].default_value = c
        b.inputs['Emission Strength'].default_value = emit
    m.diffuse_color = c
    if var or rvar or bump:
        tc = nt.nodes.new('ShaderNodeTexCoord')
        def noise(s, d=6):
            n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = s; n.inputs['Detail'].default_value = d
            nt.links.new(tc.outputs['Object'], n.inputs['Vector']); return n
        if var:
            mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'
            mix.inputs[6].default_value = tuple(x*(1-var) for x in c[:3])+(1,)
            mix.inputs[7].default_value = tuple(min(1, x*(1+var)) for x in c[:3])+(1,)
            nt.links.new(noise(scale).outputs['Fac'], mix.inputs[0]); nt.links.new(mix.outputs[2], b.inputs['Base Color'])
        if rvar:
            mr = nt.nodes.new('ShaderNodeMapRange')
            mr.inputs['From Min'].default_value = .3; mr.inputs['From Max'].default_value = .7
            mr.inputs['To Min'].default_value = rough-rvar; mr.inputs['To Max'].default_value = rough+rvar
            nt.links.new(noise(scale*.6).outputs['Fac'], mr.inputs['Value']); nt.links.new(mr.outputs[0], b.inputs['Roughness'])
        if bump:
            bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; bp.inputs['Distance'].default_value = .02
            nt.links.new(noise(bscale, 3).outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs[0], b.inputs['Normal'])
    MATS[name] = m
    return m


def paver(name, hexcol, mortar, scale=1., bw=.6, rh=.3):
    m = mat(name, hexcol, .75); nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord'); br = nt.nodes.new('ShaderNodeTexBrick')
    c = srgb(hexcol)
    br.inputs['Color1'].default_value = c
    br.inputs['Color2'].default_value = tuple(x*.86 for x in c[:3])+(1,)
    br.inputs['Mortar'].default_value = srgb(mortar)
    br.inputs['Scale'].default_value = scale; br.inputs['Brick Width'].default_value = bw; br.inputs['Row Height'].default_value = rh
    br.inputs['Mortar Size'].default_value = .012
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .4; bp.inputs['Distance'].default_value = .01; bp.invert = True
    nt.links.new(tc.outputs['Object'], br.inputs['Vector']); nt.links.new(br.outputs['Color'], b.inputs['Base Color'])
    nt.links.new(br.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs[0], b.inputs['Normal'])


def leaf(name, hexcol):
    m = mat(name, hexcol, .5); nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tr = nt.nodes.new('ShaderNodeBsdfTranslucent'); mx = nt.nodes.new('ShaderNodeMixShader')
    c = srgb(hexcol); tr.inputs['Color'].default_value = (min(1, c[0]*1.7), min(1, c[1]*1.5), c[2]*.8, 1)
    mx.inputs[0].default_value = .35
    nt.links.new(b.outputs[0], mx.inputs[1]); nt.links.new(tr.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], nt.nodes['Material Output'].inputs[0])


def asphalt():
    """Smooth black tar. Uses Poly Haven maps from assets/textures/asphalt when present, else procedural grain."""
    import os
    d = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'assets', 'textures', 'asphalt')
    fs = {k: os.path.join(d, f) for f in (sorted(os.listdir(d)) if os.path.isdir(d) else []) for k in ('diff', 'rough', 'nor') if k in f}
    if len(fs) < 3:
        return mat('asphalt', '1D1E21', .62, var=.18, scale=.35, bump=.35, bscale=45, rvar=.1)
    m = mat('asphalt', '1D1E21', .6); nt = m.node_tree; b = nt.nodes['Principled BSDF']; N = nt.nodes.new; L = nt.links.new
    tc = N('ShaderNodeTexCoord'); mp = N('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (.22,)*3; L(tc.outputs['Object'], mp.inputs[0])
    def img(k, data):
        i = N('ShaderNodeTexImage'); i.image = bpy.data.images.load(fs[k]); L(mp.outputs[0], i.inputs[0])
        if data: i.image.colorspace_settings.name = 'Non-Color'
        return i
    hs = N('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = .25; hs.inputs['Value'].default_value = 2.1; L(img('diff', False).outputs[0], hs.inputs['Color']); L(hs.outputs[0], b.inputs['Base Color'])
    mr = N('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = .42; mr.inputs['To Max'].default_value = .74; L(img('rough', True).outputs[0], mr.inputs['Value']); L(mr.outputs[0], b.inputs['Roughness'])
    nm = N('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = .6; L(img('nor', True).outputs[0], nm.inputs['Color']); L(nm.outputs[0], b.inputs['Normal'])
    return m


def make_materials():
    # ground
    asphalt()
    mat('roadcut', '3A3B40', .9, var=.2, scale=6, bump=.6, bscale=12)
    mat('gravel', '9C948A', .95, var=.4, scale=9, bump=1, bscale=9)
    mat('soil', 'A9764F', .95, var=.25, scale=1.2, bump=.6, bscale=6)
    mat('marking', 'F3F2EC', .55, var=.05, scale=5, bump=.15, bscale=50)
    mat('marking_y', 'F4B62A', .55, var=.05, scale=5)
    mat('kerb_w', 'EDEBE4', .6); mat('kerb_b', '26272B', .55)
    mat('concrete', 'C9C6BF', .75, var=.08, scale=.8, bump=.15)
    mat('grass', '6E9E45', .85, var=.35, scale=1.4, bump=1, bscale=28)
    mat('hedge', '4C7F36', .8, var=.3, scale=8, bump=1, bscale=14)
    paver('pave', 'D8CFC2', 'A79F94'); paver('pave_warm', 'D9B59A', 'B08C74', 1.4, .5, .5); mat('tactile', 'E9B93C', .6)
    mat('backdrop', 'BCD5E6', .9)
    # vehicle
    mat('paint', 'E9EBEC', .28, coat=1); mat('glass_dark', '10181F', .06, coat=1, spec=.8)
    mat('tyre', '1B1B1D', .75); mat('alloy', 'C9CCD0', .25, 1); mat('black', '1A1B1E', .5); mat('chrome', 'DDE0E3', .15, 1)
    mat('headlamp', 'FBFAF2', .08, coat=1, emit=.6); mat('taillamp', 'C4161C', .15, coat=1, emit=.5); mat('indicator', 'F39A1E', .2, coat=1)
    mat('auto_y', 'F8C51C', .3, coat=1); mat('auto_g', '1F9A4A', .28, coat=1); mat('seat', '3A3130', .7)
    mat('bus_red', 'CF2F2A', .28, coat=1); mat('bus_cream', 'F4ECDC', .3, coat=1); mat('bus_green', '2F8F6B', .28, coat=1)
    mat('plate', 'F6F5F0', .5); mat('plate_y', 'F2C230', .5)
    for n, c in dict(red='C62F2B', white='EEF0F1', silver='AEB4BA', blue='2B63A8', grey='565C64', maroon='7A1F2B', teal='1E7F86', orange='E2702A', sand='CDB892').items():
        mat('p_'+n, c, .28, coat=1, metal=.35 if n in ('silver', 'grey') else 0)
    # people
    for n, c in dict(skin='9A6242', skin2='B57C56', hair='17130F', khaki='B69A66', denim='34517C', c1='E6E1D6', c2='D9573B', c3='2F8C86', c4='E3A72F', c5='8C4A86', c6='4A78B8', trouser='3B3D45').items():
        mat(n, c, .75)
    # buildings
    for n, c in dict(w_cream='F1E6D2', w_white='F2F0EA', w_peach='F0C9AC', w_mint='C6DDCB', w_blue='C3D7E6', w_butter='F2DB9F', w_terra='CF8562', w_grey='A9AFB5', w_rose='E7C0B8').items():
        mat(n, c, .8, var=.05, scale=.5, bump=.12, bscale=25)
    mat('glass_a', '2A4A5C', .05, coat=1, spec=.8); mat('glass_b', '5E7F8E', .06, coat=1, spec=.8); mat('glass_c', '8FA39F', .1, coat=1)
    mat('glass_blue', '2F6F92', .04, metal=.45, coat=1, spec=.9); mat('frame', 'F5F4F0', .45); mat('frame_d', '3A3F46', .4, .4)
    mat('rail', 'BFD8DA', .05, trans=.85); mat('wood', 'A56B3F', .55, var=.25, scale=5); mat('steel', 'B4B9BE', .3, 1)
    mat('tank', '23262B', .5); mat('solar', '16264C', .12, coat=1); mat('roof', 'D6D0C6', .85, var=.08, scale=.6)
    mat('ac', 'E8E8E4', .5); mat('awn_a', 'D8503F', .7); mat('awn_b', 'F4EFE3', .7); mat('awn_c', '2D8C82', .7); mat('awn_d', 'E8A93A', .7)
    mat('shop', 'F6DDAE', .12, coat=1, emit=.35); mat('sig_black', '1B1D20', .45); mat('pole', '4A525A', .35, .6); mat('pole_y', 'F2B61F', .45)
    mat('metro', 'E9ECEE', .3, coat=1); mat('metro_b', '1F6FB2', .3, coat=1)
    mat('bark', '6E5641', .9, var=.25, scale=5, bump=1, bscale=12); mat('water', '4BA3B5', .03, coat=1)
    leaf('leaf1', '4F8A35'); leaf('leaf2', '6BA23F'); leaf('leaf3', '3C7332'); leaf('palm', '5C9440')
    for i, c in enumerate(('F2502E', 'F6C142', 'F7F2EA')):
        leaf(f'flower{i}', c)
    for g in ('NS', 'EW'):
        for n, c in dict(R='FF1E12', A='FFA20D', G='12F06A').items():
            m = mat(f'lamp_{g}_{n}', c, .2, coat=1, emit=1)
