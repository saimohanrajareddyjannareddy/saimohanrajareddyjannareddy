"""Modern Hyderabad junction: ground, buildings, trees, street furniture, signals."""
import bpy, math, random
from mathutils import Matrix, Vector
from meshkit import MB, T, round_rect, MATS, sup, bake_mods
import vehicles as V

HW = 7.5      # half road width
KR = 5.0      # kerb corner radius
S = 62.0      # half size of the diorama slab
SW = 4.2      # footpath width
STOP = 13.6   # stop line distance
rnd = random.Random(7)


def quad_pts(o, sx, sy, r=KR):
    """Block outline in one quadrant, inset by o from the kerb, corner towards the junction."""
    x0 = HW+o; r = max(.3, r-o*0+o*.0); pts = []
    for i in range(13):
        a = math.pi+math.pi/2*i/12
        pts.append((x0+r+r*math.cos(a), x0+r+r*math.sin(a)))
    pts += [(S-.05, x0), (S-.05, S-.05), (x0, S-.05)]
    pts = [(p[0]*sx, p[1]*sy) for p in pts]
    return pts if sx*sy > 0 else pts[::-1]


def ground(c):
    m = MB()
    sq = round_rect(2*S, 2*S, 3, 8)
    for z0, z1, n in ((-.25, 0, 'asphalt'), (-.8, -.25, 'roadcut'), (-1.6, -.8, 'gravel'), (-4.2, -1.6, 'soil')):
        m.prism(sq, z0, z1, n, side='roadcut' if n == 'asphalt' else n, b=0)
    for sx in (1, -1):
        for sy in (1, -1):
            m.prism(quad_pts(0, sx, sy), 0, .15, 'concrete', b=0)
            m.prism(quad_pts(.28, sx, sy, KR-.28), .1, .172, 'pave', b=0)
            m.prism(quad_pts(SW, sx, sy, 3), .1, .19, 'pave_warm', b=0)
            tp = quad_pts(1.5, sx, sy, KR-1.5)
            # kerb stones in alternating paint
            path = [(HW+KR+KR*math.cos(math.pi+math.pi/2*i/10), HW+KR+KR*math.sin(math.pi+math.pi/2*i/10)) for i in range(11)]
            line = [(HW, S-.1-k) for k in range(int(S-HW-KR))]
            full = line+path+[(y, x) for x, y in line[::-1]]
            for i in range(len(full)-1):
                a, b = full[i], full[i+1]; d = math.dist(a, b)
                if d < .1: continue
                m.box((a[0]+b[0])/2*sx, (a[1]+b[1])/2*sy, 0, d-.015, .26, .2, 'kerb_w' if i % 2 else 'kerb_b', rz=math.atan2((b[1]-a[1])*sy, (b[0]-a[0])*sx), b=.04)
            # tactile strip
            for k in range(13, 60, 1):
                m.box(sx*(HW+1.7), sy*(k+.5), .15, .36, .97, .035, 'tactile', b=.01); m.box(sx*(k+.5), sy*(HW+1.7), .15, .97, .36, .035, 'tactile', b=.01)
    for q in range(4):
        m.M = T(rz=q*math.pi/2)       # each arm drawn along +Y
        for k in range(12):           # zebra
            x = -HW+.75+k*(2*HW-1.5)/11
            m.box(x, 11.0, 0, .62, 2.9, .014, 'marking', b=.004)
        m.box(HW/2+.05, STOP, 0, HW-.5, .42, .014, 'marking', b=.004)  # approach side (left-hand traffic, heading -Y)
        y = STOP+1.5
        while y < S-3:
            for x in (3.85, -3.85): m.box(x, y+1.2, 0, .14, 2.4, .014, 'marking', b=.004)
            y += 5
        for x in (HW-.42, -HW+.42): m.box(x, (S+14)/2, 0, .13, S-14.4, .014, 'marking_y', b=.004)
        for x in (2.1, 5.7):          # straight-ahead arrows
            m.box(x, 19.6, 0, .16, 2.2, .014, 'marking', b=.004)
            m.prism([(x-.42, 18.6), (x, 17.3), (x+.42, 18.6)], 0, .014, 'marking', b=.002)
        # planted median
        L0, L1 = 15.0, S-.2
        m.prism([(p[0], p[1]+(L0+L1)/2) for p in round_rect(.62, L1-L0, .3, 5)], 0, .26, 'concrete', b=.05)
        n = int((L1-L0-1)/1.05)
        for i in range(n):
            m.ball(0, L0+.9+i*1.05, .42, .26+.03*math.sin(i*3), .58, .34+.05*math.sin(i*7), 'hedge', 14)
    m.M = Matrix()
    g = m.build('ground', c)
    b = MB(); b.box(0, 0, -5.2, 1600, 1600, 1, 'backdrop', b=0); b.build('backdrop_floor', c)
    return g


# ------------------------------------------------------------------ buildings
def facade(m, L, z0, floors, fh, wall, accent, style, seed, trim='frame'):
    """One wall in local space: x along the wall, outside is -Y, wall plane at y=0."""
    r = random.Random(seed); nb = max(2, round(L/3.3)); bw = L/nb
    bal = set()
    if style == 'apt':
        bal = {i for i in range(nb) if i % 3 == 1} or {0}
    m.box(0, .28, z0, L-.1, .1, floors*fh, 'glass_a', b=0)
    for i in range(nb+1):
        x = -L/2+i*bw; w = 1.05 if 0 < i < nb else .62
        x += .3 if i == 0 else (-.3 if i == nb else 0)
        m.box(x, .15, z0, w, .3, floors*fh, wall, b=.03)
    for f in range(floors+1):
        z = z0+f*fh
        if f < floors: m.box(0, .15, z, L-.02, .3, .85, wall, b=.03)
        m.box(0, .15, z-.45 if f else z, L-.02, .302, .46, wall, b=.03)
        if f: m.box(0, .06, z-.10, L+.1, .3, .12, accent, b=.03)
    for f in range(floors):
        z = z0+f*fh
        for i in range(nb):
            x = -L/2+(i+.5)*bw; w = bw-1.02; g = r.choice(('glass_a', 'glass_a', 'glass_b', 'glass_c'))
            top = fh-.45
            if i in bal:
                m.box(x, .20, z+.1, w, .06, top-.1, g, b=0)
                m.box(x, .13, z+.85, w, .1, .001, wall, b=0)
                for k in range(4): m.box(x-w/2+k*w/3, .1, z+.1, .07, .12, top-.1, trim, b=.015)
                m.box(x, .1, z+top-.07, w, .12, .08, trim, b=.015)
                bwid = bw+.35
                m.box(x, -.62, z-.08, bwid, 1.35, .2, accent, b=.04)
                m.box(x, -1.24, z+.16, bwid-.12, .03, .82, 'rail', b=.004); m.box(x, -1.24, z+.98, bwid, .07, .06, 'steel', b=.02)
                for s in (-1, 1):
                    m.box(x+s*(bwid/2-.06), -.62, z+.16, .03, 1.2, .82, 'rail', b=.004); m.box(x+s*(bwid/2-.05), -.62, z+.98, .06, 1.25, .06, 'steel', b=.02)
                if r.random() < .75:
                    px = x+r.choice((-1, 1))*(bwid/2-.4)
                    m.cyl(px, -.95, z+.12, .15, .28, 'w_terra', r2=.2, seg=16)
                    m.ball(px, -.95, z+.62, .3, .3, .34, 'hedge', 12)
            else:
                z1 = z+.85; h = fh-.45-.85
                m.box(x, .20, z1, w, .06, h, g, b=0)
                for s in (-1, 1): m.box(x+s*(w/2-.03), .1, z1, .08, .14, h, trim, b=.015)
                m.box(x, .1, z1, .06, .12, h, trim, b=.015)
                m.box(x, .1, z1+h-.07, w, .14, .08, trim, b=.015); m.box(x, .1, z1, w, .14, .08, trim, b=.015)
                m.box(x, -.06, z1-.08, w+.2, .34, .09, accent, b=.02)
                m.box(x, -.16, z1+h+.02, w+.3, .5, .08, accent, b=.02)
                if r.random() < .22:
                    m.box(x+w*.1, -.24, z+.2, .8, .32, .55, 'ac', b=.04); m.cyl(0, 0, 0, .2, .02, 'frame_d', M=T(x+w*.1-.12, -.40, z+.475, rx=math.pi/2), b=.003)


def shopfront(m, L, h, wall, seed, awn=True):
    r = random.Random(seed); nb = max(2, round(L/4.4)); bw = L/nb
    m.box(0, .3, 0, L-.1, .1, h, 'shop', b=0)
    for i in range(nb+1):
        x = -L/2+i*bw+(.3 if i == 0 else -.3 if i == nb else 0); m.box(x, .12, 0, .6, .4, h, wall, b=.04)
    m.box(0, .08, h-.85, L+.05, .45, .85, wall, b=.05); m.box(0, .14, 0, L, .32, .35, 'w_grey', b=.03)
    for i in range(nb):
        x = -L/2+(i+.5)*bw; w = bw-.6
        for k in range(4): m.box(x-w/2+k*w/3, .2, .3, .07, .12, h-1.1, 'frame_d', b=.015)
        m.box(x, .2, 2.5, w, .1, .08, 'frame_d', b=.015)
        if awn and r.random() < .8:
            a = r.choice(('awn_a', 'awn_c', 'awn_d')); n = 9
            for k in range(n):
                xx = x-w/2+(k+.5)*w/n
                m.add([(xx-w/n/2, .1, h-.75), (xx+w/n/2, .1, h-.75), (xx+w/n/2, -1.35, h-1.45), (xx-w/n/2, -1.35, h-1.45), (xx+w/n/2, -1.35, h-1.72), (xx-w/n/2, -1.35, h-1.72)],
                      [(3, 2, 1, 0), (5, 4, 2, 3)], a if k % 2 else 'awn_b')


def rooftop(m, w, d, z, wall, seed):
    r = random.Random(seed)
    for sx, sy, lx, ly in ((0, -1, w, .22), (0, 1, w, .22), (-1, 0, .22, d), (1, 0, .22, d)):
        m.box(sx*(w/2-.11), sy*(d/2-.11), z, lx, ly, 1.0, wall, b=.04); m.box(sx*(w/2-.11), sy*(d/2-.11), z+.98, lx+.12, ly+.12, .1, 'frame', b=.03)
    m.box(0, 0, z-.02, w-.3, d-.3, .06, 'roof', b=0)
    hx = -w/2+2.6; m.box(hx, d/2-2.4, z, 3.6, 3.2, 2.6, wall, b=.05); m.box(hx, d/2-2.4, z+2.6, 4.0, 3.6, .18, 'frame', b=.04); m.box(hx+.4, d/2-4.02, z, .9, .08, 2.05, 'wood', b=.02)
    for k in range(2):
        x = hx-.8+k*1.6; m.cyl(x, d/2-2.4, z+2.78, .68, 1.25, 'w_white', seg=28, b=.06); m.cyl(x, d/2-2.4, z+4.03, .62, .18, 'w_white', r2=.25, seg=28)
    nx = int((w-8)/2.1)
    for i in range(max(0, nx)):
        for j in range(2):
            x = -w/2+6.6+i*2.1; y = d/2-2.0-j*2.6
            m.box(0, 0, 0, 1.9, 1.5, .06, 'solar', M=T(x, y, z+.55, rx=.32), b=.015); m.box(0, 0, -.03, 1.96, 1.56, .05, 'steel', M=T(x, y, z+.55, rx=.32), b=.01)
            for s in (-.7, .7): m.box(x+s, y+.6, z, .05, .05, .75, 'steel', b=.01); m.box(x+s, y-.6, z, .05, .05, .4, 'steel', b=.01)
    # terrace garden
    px, py = w/2-3, -d/2+2.6
    m.box(px, py, z+.02, 4.4, 3.4, .1, 'wood', b=.02)
    for sx in (-1, 1):
        for sy in (-1, 1): m.box(px+sx*1.9, py+sy*1.4, z, .14, .14, 2.4, 'frame', b=.03)
    for k in range(9): m.box(px-2+k*.5, py, z+2.4, .09, 3.4, .14, 'frame', b=.02)
    for k in range(int((w-7)/1.0)): m.ball(-w/2+1.2+k, -d/2+.8, z+.5, .55, .4, .5, r.choice(('hedge', 'grass')), 14)
    for k in range(2): m.box(px-5.2-k*1.5, py+.4, z+.05, 1.1, .8, .9, 'ac', b=.06); m.cyl(px-5.2-k*1.5, py+.4, z+.95, .33, .05, 'frame_d', seg=24)


def building(c, name, x, y, w, d, floors, wall, accent, style='apt', shops=True, fh=3.1, seed=1, z=.19):
    m = MB(); gh = 4.2 if shops else 0
    m.box(0, 0, 0, w-.75, d-.75, gh+floors*fh, wall, b=0)
    for k, (L, off, rz) in enumerate(((w, -d/2, 0), (d, w/2, math.pi/2), (w, d/2, math.pi), (d, -w/2, -math.pi/2))):
        m.M = T(rz=rz) @ T(0, -(d/2 if k % 2 == 0 else w/2), 0)
        if shops: shopfront(m, L, gh, wall, seed*10+k)
        facade(m, L, gh, floors, fh, wall, accent, style, seed*17+k, 'frame' if style == 'apt' else 'frame_d')
    m.M = Matrix(); rooftop(m, w, d, gh+floors*fh+.02, wall, seed)
    ob = m.build(name, c); ob.location = (x, y, z); return ob


def office(c, name, x, y, w, d, floors, seed=1, fh=3.7, r=4.5, step=None):
    """Glass office block with rounded corners, white floor fins and vertical mullions."""
    m = MB()
    def tier(w, d, z0, n, r):
        H = n*fh; g = round_rect(w-.5, d-.5, r, 10); m.prism(g, z0, z0+H, 'glass_blue', b=0)
        for f in range(n+1):
            m.prism(round_rect(w+.35, d+.35, r+.4, 10), z0+f*fh-.17, z0+f*fh+.17, 'w_white', b=.05)
            if f < n: m.prism(round_rect(w-.38, d-.38, r, 10), z0+f*fh+.17, z0+f*fh+.95, 'glass_b', b=0)
        pr = round_rect(w-.42, d-.42, r, 10); per = []
        for i in range(len(pr)):
            a, b = pr[i], pr[(i+1) % len(pr)]; L = math.dist(a, b); k = max(1, round(L/1.5)) if L > 1.6 else 1
            per += [(a[0]+(b[0]-a[0])*j/k, a[1]+(b[1]-a[1])*j/k, math.atan2(b[1]-a[1], b[0]-a[0])) for j in range(k) if L > 1.6 or i % 3 == 0]
        for px, py, an in per: m.box(px, py, z0, .07, .16, H, 'frame', rz=an, b=.015)
        return z0+H
    m.prism(round_rect(w-2, d-2, r, 10), 0, 4.6, 'shop', b=0)
    for f in range(int(w/4)+1):
        for s in (-1, 1): m.cyl(-w/2+1.6+f*(w-3.2)/int(w/4), s*(d/2-.9), 0, .32, 4.6, 'w_white', seg=28)
    z = tier(w, d, 4.7, floors-(step or 0), r); W, D = w, d
    if step:
        m.prism(round_rect(w-.9, d-.9, r, 10), z+.17, z+.2, 'grass', b=0)
        for k in range(12): m.ball(-w/2+1.3+k*(w-2.6)/11, -d/2+1.0, z+.6, .6, .5, .55, 'hedge', 14)
        W, D = w-5, d-5; z = tier(W, D, z+.1, step, r-1)
    m.prism(round_rect(W-.3, D-.3, r-.8, 10), z+.17, z+.95, 'w_white', b=.05); m.prism(round_rect(W-1.0, D-1.0, r-1, 10), z+.9, z+.96, 'roof', b=0)
    for i in range(int((W-6)/2.2)):
        for j in range(3): m.box(0, 0, 0, 2.0, 1.5, .06, 'solar', M=T(-W/2+4+i*2.2, -D/2+3.4+j*2.5, z+1.4, rx=.3), b=.015)
    m.box(1, D/2-3.4, z+.9, W*.45, 3.4, 2.3, 'w_white', b=.06)
    ob = m.build(name, c); ob.location = (x, y, .19); return ob


# ------------------------------------------------------------------ greenery
def tree_mesh(name, c, seed, h=6.5, flower=None):
    r = random.Random(seed); m = MB()
    th = h*.42
    pts = [(0, 0, 0), (r.uniform(-.1, .1), r.uniform(-.1, .1), th*.5), (r.uniform(-.2, .2), r.uniform(-.2, .2), th)]
    m.lathe([(.42, 0), (.27, .25), (.2, .7), (.17, th*.5)], 'bark', None, 14); m.tube(pts[1], pts[2], .17, 'bark', .14)
    cl = [(0, 0, h*.76, h*.27)]
    for i in range(7):
        a = i*2*math.pi/7+r.uniform(-.3, .3); q = h*r.uniform(.17, .25); cl.append((q*math.cos(a), q*math.sin(a), h*r.uniform(.54, .74), h*r.uniform(.15, .2)))
    for x, y, z, q in cl[1:]: m.tube(pts[2], (x*.8, y*.8, z), .09, 'bark', .035, seg=8)
    for x, y, z, q in cl:
        for _ in range(int(1500*(q/(h*.2))**2*.62)):
            u = Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 1))).normalized()
            p = Vector((x, y, z))+u*q*r.uniform(.72, 1.04)*Vector((1, 1, .85)).length/1.65
            n = (u+Vector((r.gauss(0, .5), r.gauss(0, .5), r.gauss(0, .5)+.25))).normalized()
            t = n.orthogonal().normalized(); t = Matrix.Rotation(r.uniform(0, 6.28), 3, n) @ t; b = n.cross(t)
            s = r.uniform(.14, .23)*h/6.5; mt = r.choice(('leaf1', 'leaf1', 'leaf2', 'leaf3'))
            if flower and r.random() < .5: mt = flower
            m.add([p-t*s, p+b*s*.5-n*.03, p+t*s, p-b*s*.5-n*.03], [(0, 1, 2, 3)], mt)
    ob = m.build(name, c, bake=True); me = ob.data; bpy.data.objects.remove(ob); return me


def palm_mesh(name, c, seed, h=8):
    r = random.Random(seed); m = MB()
    m.lathe([(.36, 0), (.25, .4)]+[(.2-.05*k/16+(.018 if k % 2 else 0), .4+(h-.4)*k/16) for k in range(17)], 'bark', None, 16)
    m.lathe([(.15, h-.1), (.2, h+.3), (.1, h+1.1), (0, h+1.2)], 'leaf2', None, 14)
    for k in range(17):
        a = k*2.4; up = r.uniform(.15, 1.05); L = r.uniform(2.3, 2.9); prev = None
        for j in range(26):
            t = j/25; x = L*t*math.cos(up*(1-t)); z = h+.9+L*(math.sin(up)*t-.62*t*t)
            p = Matrix.Rotation(a, 3, 'Z') @ Vector((x, 0, 0)); p.z = z
            if prev: m.tube(prev, p, .022*(1-t*.8), 'palm', seg=5, caps=False)
            prev = p; d = Matrix.Rotation(a, 3, 'Z') @ Vector((.45, 0, -.1)); sd = Matrix.Rotation(a, 3, 'Z') @ Vector((0, 1, 0))
            ll = .75*math.sin(math.pi*min(1, .12+t*.86))**.7
            for s in (-1, 1):
                q = p+(sd*s+d*1.1).normalized()*ll-Vector((0, 0, ll*.35)); w = d.normalized()*.04
                m.add([p-w, p+w, q], [(0, 1, 2)], 'palm')
    ob = m.build(name, c, bake=True); me = ob.data; bpy.data.objects.remove(ob); return me


def inst(me, c, x, y, z=.19, s=1, rz=None, name=None):
    o = bpy.data.objects.new(name or me.name, me); c.objects.link(o); o.location = (x, y, z); o.scale = (s, s, s); o.rotation_euler.z = rnd.uniform(0, 6.28) if rz is None else rz; return o


# ------------------------------------------------------------------ street furniture
def lamp_post(c):
    m = MB(); m.cyl(0, 0, 0, .2, .5, 'pole', r2=.15, seg=24); m.cyl(0, 0, .5, .095, 7.6, 'pole', r2=.06, seg=20)
    m.tube((0, 0, 8), (0, -1.1, 8.55), .05, 'pole', .045); m.box(0, -1.75, 8.5, .32, 1.35, .12, 'pole', b=.05); m.box(0, -1.8, 8.485, .22, 1.0, .03, 'headlamp', b=.005)
    ob = m.build('lamp_post', c, bake=True); me = ob.data; bpy.data.objects.remove(ob); return me


def signal_head(m, M, g):
    old = m.M; m.M = m.M @ M         # faces -Y
    m.box(0, .06, -.72, .74, .05, 1.52, 'kerb_w', b=.02); m.box(0, .05, -.67, .66, .06, 1.42, 'sig_black', b=.02); m.box(0, .02, -.6, .44, .34, 1.28, 'sig_black', b=.06)
    for k, n in enumerate(('G', 'A', 'R')):
        z = -.6+.22+k*.42
        m.lathe([(0, .05), (.08, .045), (.14, .02), (.158, 0)], f'lamp_{g}_{n}', T(0, -.155, z, rx=math.pi/2), 28)
        vs, fs = [], []
        for i in range(17):          # visor
            a = math.radians(-20+220*i/16)
            for rr, yy in ((.17, -.15), (.18, -.42), (.195, -.42), (.185, -.15)):
                vs.append((rr*math.cos(a), yy+(.10 if yy < -.3 and (i < 3 or i > 13) else 0), z+rr*math.sin(a)))
        for i in range(16):
            for q in range(4): fs.append((i*4+q, i*4+(q+1) % 4, i*4+4+(q+1) % 4, i*4+4+q))
        m.add(vs, fs, 'sig_black')
    m.M = old


def signals(c):
    """Four corner poles. Pole k serves the approach on its own arm; its origin is at the base so it can scale-pop."""
    out = []
    #  position (near-left corner of each approach), rotation of the local frame (local -Y looks at oncoming traffic)
    for name, x, y, rz, g in (('SW', -8.9, -10.6, 0, 'NS'), ('SE', 10.6, -8.9, math.pi/2, 'EW'), ('NE', 8.9, 10.6, math.pi, 'NS'), ('NW', -10.6, 8.9, -math.pi/2, 'EW')):
        o = 'EW' if g == 'NS' else 'NS'
        m = MB(); m.box(0, 0, 0, .7, .7, .16, 'concrete', b=.05); m.cyl(0, 0, .16, .2, .35, 'pole', r2=.14, seg=28)
        for k in range(6): m.cyl(0, 0, .5+k*.34, .135, .34, 'pole_y' if k % 2 == 0 else 'sig_black', seg=28, b=.004)
        m.cyl(0, 0, 2.54, .125, 3.9, 'pole', r2=.10, seg=28); m.ball(0, 0, 6.46, .13, .13, .1, 'pole')
        m.tube((0, 0, 6.05), (5.4, 0, 6.35), .085, 'pole', .06); m.tube((0, 0, 5.2), (1.5, 0, 6.12), .04, 'pole', .035)
        signal_head(m, T(5.1, -.12, 5.95), g); signal_head(m, T(2.6, -.12, 5.85), g); signal_head(m, T(0, -.32, 3.6), g)
        signal_head(m, T(rz=math.pi/2) @ T(0, -.32, 3.6), o)
        m.box(-.55, .5, 0, .55, .4, 1.25, 'ac', b=.05)
        ob = m.build('signal_'+name, c, bake=True); ob.location = (x, y, .17); ob.rotation_euler.z = rz; out.append(ob)
    return out


def bus_stop(c, x, y, rz):
    m = MB()
    for s in (-2.4, 0, 2.4): m.box(s, .7, 0, .12, .12, 2.6, 'steel', b=.03)
    m.box(0, .75, .5, 5, .04, 1.8, 'rail', b=.01); m.box(0, .1, 2.6, 5.8, 2.1, .14, 'awn_c', b=.06); m.box(0, .3, .45, 3.8, .45, .08, 'wood', b=.03)
    for s in (-1.4, 1.4): m.box(s, .3, 0, .1, .4, .45, 'steel', b=.02)
    o = m.build('bus_stop', c); o.location = (x, y, .17); o.rotation_euler.z = rz


def metro(c, y=41.):
    """Elevated metro line crossing behind the junction: the most Hyderabad thing on a modern road."""
    m = MB()
    for x in (-54, -36, -18.5, 18.5, 36, 54):
        m.cyl(x, y, 0, .95, 8.2, 'concrete', seg=36, b=.05)
        m.prism([(x-1, 0), (x+1, 0), (x+1, 1), (x-1, 1)], 0, .01, 'concrete', b=0) if False else None
        m.loft([[(x+px, y+py, z) for px, py in round_rect(1.9+k*.2, 1.9+k*2.1, .5, 5)] for k, z in ((0, 7.4), (1, 8.1), (2.4, 9.0), (2.6, 9.4))], 'concrete')
    m.loft([[(x, y+py, pz) for py, pz in ((-1.7, 9.4), (1.7, 9.4), (4.3, 10.5), (4.5, 11.6), (4.2, 11.6), (4.1, 10.75), (-4.1, 10.75), (-4.2, 11.6), (-4.5, 11.6), (-4.3, 10.5))] for x in (S, -S)], 'concrete')
    for s in (-1, 1):
        m.box(0, y+s*4.36, 11.6, 2*S, .42, .1, 'w_white', b=.03)
        for t in (-2.7, -1.3) if s < 0 else (1.3, 2.7): m.box(0, y+t, 10.75, 2*S, .12, .14, 'steel', b=.02)
    m.build('metro_viaduct', c, angle=25)
    t = MB()
    for k in range(3):
        L = 17; x0 = k*(L+.5); rs = []
        for j in range(15):
            u = -1+2*j/14; q = (1-abs(u)**18)**.25 if abs(u) < 1 else .93
            q = max(.93, q); rs.append([(x0+u*L/2, py*q, 1.9+pz*q) for py, pz in V.round_pts(2.8, 3.3, .5, 8)])
        n = len(rs[0])
        t.loft(rs, lambda a, i: 'metro_b' if (rs[a][i][2]+rs[a][(i+1) % n][2])/2 < 1.15 else 'metro')
        for s in (-1, 1):
            t.box(x0, s*1.39, 1.75, L-1.2, .06, .95, 'glass_dark', b=.02)
            for d in (-5.2, 0, 5.2): t.box(x0+d, s*1.41, .75, 1.35, .06, 2.1, 'steel', b=.03); t.box(x0+d, s*1.43, 1.8, .95, .06, .85, 'glass_dark', b=.02)
        t.box(x0, 0, 3.5, 4, 1.7, .25, 'ac', b=.06)
    ob = t.build('metro_train', c); ob.location = (-40, y-2, 10.85); return ob


def park(c, trees, palms):
    """South-east corner: landscaped plaza, kept low so the camera sees over it."""
    m = MB(); cx, cy = 26, -26
    m.prism([(p[0]+34, p[1]-34) for p in round_rect(41, 41, 4, 8)], .15, .32, 'concrete', b=.05)
    m.prism([(p[0]+34, p[1]-34) for p in round_rect(40, 40, 3.7, 8)], .2, .38, 'grass', b=.05)
    m.cyl(cx, cy, .2, 7.2, .2, 'pave', seg=64)
    for a in (math.pi*3/4,): m.box(cx-7, cy+7, .2, 13, 2.6, .195, 'pave', rz=a, b=.02)
    m.lathe([(3.2, .3), (3.2, .85), (2.8, .85), (2.8, .5), (0, .5)], 'w_white', T(cx, cy, .1), 56); m.lathe([(2.82, .78), (0, .78)], 'water', T(cx, cy, .1), 56)
    m.lathe([(.5, .5), (.22, .8), (.2, 1.7), (1.3, 2.0), (1.35, 2.12), (0, 2.02)], 'w_white', T(cx, cy, .1), 40); m.lathe([(.2, 2.0), (.14, 2.7), (.6, 2.95), (0, 2.9)], 'w_white', T(cx, cy, .1), 32)
    for k in range(8):
        a = k*math.pi/4+.39; M = T(cx+5.7*math.cos(a), cy+5.7*math.sin(a), .4, rz=a+math.pi/2)
        m.box(0, 0, .4, 1.9, .5, .08, 'wood', M=M, b=.03); m.box(0, .22, .55, 1.9, .06, .4, 'wood', M=M, b=.02)
        for s in (-.7, .7): m.box(s, 0, 0, .08, .45, .42, 'frame_d', M=M, b=.02)
    for k in range(34):
        for x, y in ((14.4+k*1.1, -14.4), (14.4, -14.4-k*1.1)):
            if abs(x+y) < 1.8: continue
            m.ball(x, y, .72, .66, .6, .52, 'hedge', 16)
    m.build('park', c)
    r = random.Random(3)
    for x, y in ((18, -33), (34, -18), (37, -28), (28, -37), (20, -42), (43, -20), (42, -38), (34, -45), (50, -30), (17, -50), (48, -48)):
        inst(r.choice(trees), c, x, y, .36, r.uniform(.8, 1.05))
    for x, y in ((17.5, -21), (21, -17.5), (32.5, -23), (23, -33)): inst(palms[0], c, x, y, .36, r.uniform(.8, .95))


def pedestrians(c):
    r = random.Random(5); cols = ['c1', 'c2', 'c3', 'c4', 'c5', 'c6']
    spots = [(-10.6, -13.5), (-11.2, -22), (-10.4, -23), (-10.8, 17), (-9.8, 26), (10.6, 14), (11, 23), (16, 10.4), (24, 10.8), (-17, 10.7), (-24, 10.2), (-19, -10.4), (-27, -10.8), (11.3, -17), (10.7, -26), (19, -10.7), (28, -10.3), (22, -22), (30, -26), (-15.5, -10.0), (13.5, 11.2), (-10.3, 33), (11, 31)]
    for i, (x, y) in enumerate(spots):
        m = MB(); V.person(m, r.choice(cols), r.choice(('trouser', 'denim', 'c1', 'khaki')), r.choice(('skin', 'skin2')), None, 'stand', None, r.uniform(-.3, .9))
        o = m.build(f'ped_{i:02d}', c); o.location = (x, y, .18); o.rotation_euler.z = r.choice((0, math.pi, math.pi/2, -math.pi/2))+r.uniform(-.3, .3)


def build(col):
    """col(name) returns a collection."""
    ground(col('Ground'))
    b = col('Buildings')
    apt = lambda *a, **k: building(b, *a, **k)
    # north-west (behind left)
    apt('apt_nw1', -21, 21, 16, 14, 2, 'w_peach', 'w_white', seed=1)
    apt('apt_nw2', -40, 21, 17, 15, 4, 'w_cream', 'w_terra', seed=2)
    apt('apt_nw3', -56, 21, 11, 15, 4, 'w_mint', 'w_white', seed=9)
    # north-east (behind right)
    office(b, 'office_ne', 22.5, 22, 19, 17, 4, step=1)
    apt('apt_ne2', 43, 21, 17, 15, 5, 'w_butter', 'w_white', seed=4)
    # south-west (front left, low)
    apt('shop_sw', -21, -20.5, 16, 13, 1, 'w_white', 'w_terra', seed=5)
    apt('shop_sw2', -39, -21, 16, 14, 2, 'w_rose', 'w_white', seed=6)
    apt('apt_sw3', -22, -38, 17, 14, 2, 'w_blue', 'w_white', seed=7)
    apt('apt_sw4', -43, -42, 17, 15, 4, 'w_cream', 'w_white', seed=8)
    # beyond the metro line
    apt('far1', -25, 54, 18, 12, 2, 'w_blue', 'w_white', seed=11); apt('far2', -48, 54, 18, 12, 2, 'w_rose', 'w_white', seed=12)
    apt('far3', 23, 54, 17, 12, 2, 'w_cream', 'w_terra', seed=13); apt('far4', 46, 54, 18, 12, 3, 'w_mint', 'w_white', seed=14)
    p = col('Greenery'); trees = [tree_mesh('tree_a', p, 1), tree_mesh('tree_b', p, 2, 7.2), tree_mesh('tree_gulmohar', p, 3, 6.3, 'flower0')]; palms = [palm_mesh('palm_a', p, 4)]
    park(p, trees, palms)
    f = col('Furniture'); lp = lamp_post(f)
    for q in range(4):
        R = Matrix.Rotation(q*math.pi/2, 3, 'Z')
        for k, d in enumerate((17, 23.5, 30, 36.5, 47, 53.5)):
            for s in (-1, 1):
                if q in (0,) and 34 < d < 48: continue
                v = R @ Vector((s*(HW+2.9), d, 0))
                if k % 2 == 0: inst(lp, f, v.x, v.y, .17, rz=q*math.pi/2+(math.pi/2 if s < 0 else -math.pi/2)+math.pi)
                else: inst(trees[(k+q+(s > 0)) % 3], p, v.x, v.y, .17, .72)
    m = MB()
    for sx in (1, -1):
        for sy in (1, -1):
            for i in range(5):
                a = math.pi+math.pi/2*(i+.5)/5; x = HW+KR+(KR-.7)*math.cos(a); y = HW+KR+(KR-.7)*math.sin(a)
                m.cyl(x*sx, y*sy, .15, .085, .85, 'steel', seg=18); m.cyl(x*sx, y*sy, .78, .09, .12, 'pole_y', seg=18, b=.005)
    m.build('bollards', f)
    bus_stop(f, -9.9, -31, -math.pi/2); bus_stop(f, 33, -10.0, math.pi)
    pedestrians(col('Pedestrians'))
    train = metro(col('Metro'))
    sig = signals(col('Signals'))
    return sig, train
