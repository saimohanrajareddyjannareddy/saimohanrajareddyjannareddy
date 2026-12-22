"""Step 0, hook (frames 1-150): signals vanish, four streams rush in and interlock."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, math, random
import common, build_hyderabad as BH, vehicles as V
from meshkit import MATS

POP = 60; END = 150
R = random.Random(21)
DIRS = {'N': math.pi/2, 'S': -math.pi/2, 'E': 0.0, 'W': math.pi}    # heading
CARS = [('hatch', 'white'), ('sedan', 'silver'), ('suv', 'blue'), ('auto', None), ('hatch', 'red'), ('sedan', 'white'), ('auto', None), ('suv', 'maroon'), ('hatch', 'teal'), ('auto', None), ('sedan', 'grey'), ('hatch', 'orange'), ('auto', None), ('suv', 'white'), ('sedan', 'sand')]
BIKES = ['bike1', 'scoot1', 'bike2', 'scoot2']


def world(h, along, left):
    """Position 'along' the heading and 'left' of the road centre line (India drives on the left)."""
    c, s = math.cos(h), math.sin(h); return along*c-left*s, along*s+left*c


class Mover:
    def __init__(self, coll, kind, paint, h, lane, sfn, yaw=0, slip=0, tyaw=(0, 1)):
        self.ob, self.ws = V.place(kind, f'veh_{kind}_{len(coll.objects):04d}', coll, paint)
        self.kind, self.h, self.lane, self.s, self.yaw, self.slip, self.ty = kind, h, lane, sfn, yaw, slip, tyaw

    def state(self, f):
        a, b = self.ty; t = min(1, max(0, (f-a)/(b-a))); t = t*t*(3-2*t)
        x, y = world(self.h, self.s(f), self.lane+self.slip*t); return x, y, self.h+self.yaw*t

    def bake(self):
        s0 = self.s(1)
        moving = any(abs(self.s(f)-s0) > .001 for f in range(1, END+1, 6))
        for f in ([1] if not moving else [-1]+list(range(1, END+1, 2))+[END+1]):
            x, y, a = self.state(f)
            v = self.s(f+1)-self.s(f-1); v2 = self.s(f+3)-self.s(f+1)
            pitch = max(-.02, min(.022, (v-v2)*.18))
            self.ob.location = (x, y, 0); self.ob.rotation_euler = (0, pitch, a)
            if moving:
                self.ob.keyframe_insert('location', frame=f); self.ob.keyframe_insert('rotation_euler', frame=f)
            for w in self.ws:
                w.rotation_euler.y = (self.s(f)-s0)/w['r']
                if moving: w.keyframe_insert('rotation_euler', index=1, frame=f)
        common.smooth(self.ob, 'LINEAR'); [common.smooth(w, 'LINEAR') for w in self.ws]


def cruise(s0, v): return lambda f: s0+v*(f-1)


def brake(sf, v, tb, Tm):
    """Constant speed until frame tb, then an even stop over Tm frames at sf."""
    def s(f):
        if f <= tb: return sf-v*Tm/2-v*(tb-f)
        if f >= tb+Tm: return sf
        u = f-tb; return sf-v*Tm/2+v*u-v*u*u/(2*Tm)
    return s


def rush(s0, sf, t0, t1):
    """From standstill, accelerate hard, then stop later and shorter."""
    def s(f):
        t = min(1, max(0, (f-t0)/(t1-t0))); e = t**1.7; e = e*e*(3-2*e) if False else (1-(1-t)**2.0)*t**.8*(1) ; return s0+(sf-s0)*min(1, e)
    return s


def nudge(fn, t, amt):
    """Small impatient creep after the lock."""
    def s(f):
        u = min(1, max(0, (f-t)/10)); return fn(f)+amt*u*u*(3-2*u)
    return s


def traffic(coll):
    mv = []; ci = [0]
    def nxt(force=None):
        if force: return force
        k = CARS[ci[0] % len(CARS)]; ci[0] += 1; return k
    lens = lambda k: V.PROTO[k]['L']
    # each lane: nose stop point of the leader, then followers bumper to bumper
    lead = {('N', 2.2): ('hatch', 'red'), ('N', 5.6): ('auto', None), ('W', 2.2): ('sedan', 'white'), ('W', 5.6): ('suv', 'blue'),
            ('S', 2.2): ('auto', None), ('S', 5.6): ('hatch', 'orange'), ('E', 2.2): ('suv', 'white'), ('E', 5.6): ('bus_r', None)}
    second = {('N', 2.2): ('sedan', 'silver'), ('W', 2.2): ('auto', None), ('S', 2.2): ('sedan', 'grey'), ('E', 2.2): ('hatch', 'teal'), ('S', 5.6): ('bus_g', None), ('N', 5.6): ('suv', 'maroon')}
    nose = {2.2: 0.55, 5.6: 0.75}
    for d, h in DIRS.items():
        ns = d in 'NS'
        for lane in (2.2, 5.6):
            end = nose[lane]+R.uniform(-.25, .1); rest = -15.0-R.uniform(0, .5); front_start = None
            for i in range(9):
                kind, paint = lead[(d, lane)] if i == 0 else second.get((d, lane)) if i == 1 and (d, lane) in second else nxt()
                L = lens(kind); isb = kind.startswith('bus'); sf = end-L/2; gap = R.uniform(.55, .95)
                yaw = R.uniform(-1, 1)*math.radians(5 if i == 0 else 3) * (.15 if isb else 1); slip = 0 if isb else R.uniform(-.12, .12)
                if ns:
                    v = .30; tb = 66+i*4.5; fn = brake(sf, v, tb, 26); ty = (tb, tb+26)
                    if fn(1)-L/2 < -61: break
                else:
                    s0 = rest-L/2
                    if s0-L/2 < -61: break
                    t0 = POP+3+i*4+R.uniform(0, 2); t1 = 99+i*4.5; fn = rush(s0, sf, t0, t1); ty = (t0+8, t1)
                    rest -= L+R.uniform(1.1, 1.6)
                if i < 2: fn = nudge(fn, 118+R.uniform(0, 14), .12)
                mv.append(Mover(coll, kind, paint, h, lane+.2*isb, fn, yaw, slip, ty)); end -= L+gap
            # vehicles that still had their green at the start
            if ns:
                for j, s0 in enumerate((-15.5, -5.5, 5.5, 17, 28, 39) if lane == 2.2 else (-16, -7.5, 3, 13, 25, 37)):
                    k, p = nxt()
                    off = 1.5 if d == 'S' else 0
                    sp = cruise(s0+off, .31)
                    if sp(END)+3 > 61.5: sp = brake(56-lens(k)/2-max(0, j-0)*0, .31, 1, 200) if False else sp
                    mv.append(Mover(coll, k, p, h, lane, sp))
        # two-wheelers filter between the lanes
        for i in range(5):
            k = BIKES[(i+len(mv)) % 4]; lane = 3.76; e = .35-i*2.35-R.uniform(0, .25); sf = e-1.0
            if ns:
                tb = 60+i*5; fn = brake(sf, .31, tb, 24); ty = (tb, tb+24)
            else:
                t0 = POP+1+i*3; fn = rush(-15.9-i*2.4, sf, t0, 93+i*4); ty = (t0+8, 93+i*4)
            mv.append(Mover(coll, k, None, h, lane, nudge(fn, 122+3*i, .08), R.uniform(-.06, .06), 0, ty))
    mv.append(Mover(coll, 'scoot2', None, DIRS['N'], .62, brake(.1, .31, 58, 24), math.radians(-14), -.45, (62, 82)))
    return mv


def corners(x, y, a, L, W):
    c, s = math.cos(a), math.sin(a); return [(x+i*L/2*c-j*W/2*s, y+i*L/2*s+j*W/2*c) for i, j in ((1, 1), (-1, 1), (-1, -1), (1, -1))]


def overlap(P, Q):
    for A in (P, Q):
        for i in range(2):
            ax = (A[i+1][0]-A[i][0], A[i+1][1]-A[i][1])
            p = [v[0]*ax[0]+v[1]*ax[1] for v in P]; q = [v[0]*ax[0]+v[1]*ax[1] for v in Q]
            if max(p) <= min(q) or max(q) <= min(p): return False
    return True


def check(mv, pad=.0):
    """No two vehicles may touch in any frame: the brief says a tangle, never a crash."""
    bad = {}
    for f in range(1, END+1, 2):
        st = [m.state(f) for m in mv]; C = [corners(*st[i], V.PROTO[m.kind]['L']+pad, V.PROTO[m.kind]['W']+pad) for i, m in enumerate(mv)]
        for i in range(len(mv)):
            for j in range(i):
                if math.hypot(st[i][0]-st[j][0], st[i][1]-st[j][1]) < 11 and overlap(C[i], C[j]): bad.setdefault((i, j), []).append(f)
    return bad


def camera(coll):
    s = bpy.context.scene
    piv = bpy.data.objects.new('CamPivot', None); coll.objects.link(piv)
    cd = bpy.data.cameras.new('Cam'); cd.lens = 35; cd.sensor_width = 36; cd.clip_end = 2000
    cd.dof.use_dof = True; cd.dof.aperture_fstop = 8; cd.dof.focus_object = piv
    cam = bpy.data.objects.new('Cam', cd); coll.objects.link(cam); cam.parent = piv; s.camera = cam
    #      frame, target,          pitch from vertical, yaw, distance
    for f, tgt, p, y, d in ((1, (0, 14, 1), 53, 24, 74), (66, (0, 2.5, 1), 52, 21, 58), (END, (0, 1.5, 0), 0, 0, 58)):
        common.key(piv, 'location', f, tgt); common.key(piv, 'rotation_euler', f, (math.radians(p), 0, math.radians(y))); common.key(cam, 'location', f, (0, 0, d))
    for o in (piv, cam): common.smooth(o)


def lamps():
    for g, on in (('NS', 'G'), ('EW', 'R')):
        for n in 'RAG':
            b = MATS[f'lamp_{g}_{n}'].node_tree.nodes['Principled BSDF']
            c = b.inputs['Base Color'].default_value; b.inputs['Emission Strength'].default_value = 9 if n == on else .02
            if n != on: b.inputs['Base Color'].default_value = (c[0]*.16, c[1]*.16, c[2]*.16, 1)


def pop_away(sig):
    for i, o in enumerate(sig):
        t = POP-3+i*2
        for f, k in ((1, 1), (t, 1), (t+4, 1.1), (t+10, 0)): common.key(o, 'scale', f, (k, k, k))
        for f, h in ((t+9, False), (t+10, True)): common.key(o, 'hide_render', f, h); common.key(o, 'hide_viewport', f, h)
        common.smooth(o)
        for fc in common.fcurves(o):
            if 'hide' in fc.data_path:
                for k in fc.keyframe_points: k.interpolation = 'CONSTANT'


def main():
    sig, train = BH.build(); s = bpy.context.scene; s.frame_start, s.frame_end = 1, END
    st = common.collection('Step00_Hook'); mv = traffic(common.collection('Step00_Traffic', st))
    bad = check(mv)
    print('vehicles', len(mv), 'overlaps', [(mv[i].kind, round(math.degrees(mv[i].h)), mv[i].lane, mv[j].kind, round(math.degrees(mv[j].h)), mv[j].lane, f[0], f[-1]) for (i, j), f in bad.items()])
    if '--check' in sys.argv: return
    for m in mv: m.bake()
    camera(common.collection('Step00_Camera', st)); lamps(); pop_away(sig)
    for f, x in ((1, -46), (END, 10)): common.key(train, 'location', f, x, 0)
    common.smooth(train, 'LINEAR')
    s.render.filepath = '//../renders/step00/'
    os.makedirs(common.ROOT+'/blend', exist_ok=True)
    common.save('step00_hook.blend')


main()
