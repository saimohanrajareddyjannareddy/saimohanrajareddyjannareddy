"""Vehicle prototypes. Forward is +X, origin on the ground at the centre."""
import bpy, math, random
from mathutils import Matrix
from meshkit import MB, T, sup, bake_mods, auto_bevel, MATS

PROTO = {}   # name -> dict(mesh, wheels=[(mesh,pos,r)], L, W, paint)


def wheel(name, r, w, coll, spokes=5, bike=False):
    m = MB(); h = w/2
    rim = r*(.80 if bike else .66)
    prof = [(rim, -h*.8), (r*.93, -h), (r, -h*.55), (r, h*.55), (r*.93, h), (rim, h*.8), (rim*.94, h*.55), (rim*.94, -h*.55), (rim, -h*.8)]
    R = T(rx=math.pi/2)
    m.lathe(prof, ['tyre']*5+['alloy']*2+['alloy'], R, 40)
    m.lathe([(0, -h*.5), (rim*.97, -h*.5), (rim*.97, h*.5), (0, h*.5)] if not bike else [(0, -.02), (.05, -.02), (.05, .02), (0, .02)], 'black', R, 32)
    for s in (-1, 1):
        m.lathe([(rim*.24, s*h*.45), (rim*.22, s*h*.8), (0, s*h*.82)] if s > 0 else [(0, s*h*.82), (rim*.22, s*h*.8), (rim*.24, s*h*.45)], 'alloy', R, 20)
        for k in range(spokes):
            M = T(ry=2*math.pi*k/spokes) @ T(0, s*h*(.62 if not bike else .1), rim*.15)
            m.box(0, 0, 0, rim*.24 if not bike else .02, h*.28 if not bike else .02, rim*.83, 'alloy', M=M, b=.012)
    ob = m.build(name, coll, bake=True); auto_bevel(ob, .015); return ob.data


def store(name, mb, wheels, L, W, coll, paint=None, ob=None):
    ob = ob or mb.build('proto_'+name, coll, bake=True)
    auto_bevel(ob)
    PROTO[name] = dict(mesh=ob.data, wheels=wheels, L=L, W=W, paint=paint)
    bpy.data.objects.remove(ob)


def car(name, coll, L=3.9, W=1.72, H=1.5, belt=.95, hood=.80, tail=.95, ws=(.62, .02), rr=(-1.75, -1.35), wb=2.45, r=.32, clear=.2):
    """ws = windscreen x at (belt, roof); rr = rear glass x at (belt, roof)."""
    N = 72; m = MB(); a = L/2
    xs = [a*math.sin(math.pi/2*k/18) for k in range(-18, 19)]
    def top(x):
        if x > ws[0]:
            t = min(1, (x-ws[0])/(a-ws[0])); return belt-(belt-hood)*(.25*t+.75*t*t)
        t = max(0, (rr[0]-x)/(a+rr[0]+1e-6)); return belt-(belt-tail)*min(1, t)
    rings = []
    for x in xs:
        s = min(.9999, abs(x)/a)
        kw = (1-s**7)**(1/3); kh = (1-s**14)**(1/4)
        z1 = top(x); z0 = clear; zc = z0+(z1-z0)*.46
        ring = []
        for i in range(N):
            c, q = sup(2*math.pi*i/N, 4.2)
            hh = (z1-zc) if q > 0 else (zc-z0)
            tuck = 1-.07*max(0, q)**2-.05*max(0, -q)**2
            ring.append((x, W/2*kw*c*tuck, zc+hh*q*kh))
        rings.append(ring)
    m.loft(rings, lambda k, i: 'black' if (rings[k][i][2]+rings[k][(i+1) % N][2])/2 < clear+.13 else 'paint')
    body = m.build('b', coll, angle=50)
    c = MB()
    for x in (wb/2, -wb/2):
        for s in (-1, 1):
            c.cyl(0, 0, 0, r*1.17, .42, 'black', seg=48, b=.0001, M=T(x, s*(W/2-.12)+.21, r, rx=math.pi/2))
    cut = c.build('c', coll, bake=True)
    bo = body.modifiers.new('B', 'BOOLEAN'); bo.object = cut; bo.operation = 'DIFFERENCE'; bo.solver = 'EXACT'
    bake_mods(body); bpy.data.objects.remove(cut)
    # greenhouse
    g = MB(); K = 14; n2 = 96; rings = []; zr = H-.05; bw = W*.455; rw = W*.375
    for k in range(K+1):
        t = k/K; x1 = ws[0]+(ws[1]-ws[0])*t; x0 = rr[0]+(rr[1]-rr[0])*t; w = bw+(rw-bw)*t**1.15
        rings.append([((x1+x0)/2+(x1-x0)/2*c, w*q, belt-.06+(zr-belt+.06)*t) for c, q in (sup(2*math.pi*i/n2, 6) for i in range(n2))])
    x1, x0 = ws[1], rr[1]
    for f, dz in ((.97, .022), (.90, .04), (.6, .058), (.25, .064), (.02, .065)):
        rings.append([((x1+x0)/2+(x1-x0)/2*f*c, rw*f*q, zr+dz) for c, q in (sup(2*math.pi*i/n2, 6) for i in range(n2))])
    def gm(k, i):
        if k < 1 or k >= K-1: return 'paint'
        c, q = sup(2*math.pi*(i+.5)/n2, 6)
        if abs(c) > .80 and abs(q) > .80: return 'paint'
        if abs(q) > .9 and -.12 < c < -.02: return 'black'
        return 'glass_dark'
    g.loft(rings, gm)
    # details
    for s in (-1, 1):
        def sx(yf): return a*(1-(2*yf)**3)**(1/7)      # body surface x at y = yf*W
        g.ball(sx(.36)-.10, s*W*.36, hood-.17, .15, .17, .075, 'headlamp', M=None)
        g.ball(-sx(.38)+.10, s*W*.375, tail-.19, .125, .13, .085, 'taillamp')
        g.ball(sx(.36)-.05, s*W*.35, clear+.2, .07, .08, .05, 'headlamp')
        g.ball(ws[0]-.18, s*(W/2+.05), belt+.07, .08, .11, .075, 'paint')
        g.box(.0, s*(W/2-.012), belt-.17, .16, .03, .03, 'chrome', b=.01); g.box(-.95, s*(W/2-.012), belt-.17, .16, .03, .03, 'chrome', b=.01)
        for x in (ws[0]-.12, -.28, ):
            g.box(x, s*(W/2-.013), clear+.17, .014, .03, belt-clear-.3, 'black', b=.001)
        g.box(0, s*(W/2-.03), clear+.05, wb-2*r-.12, .07, .07, 'black', b=.02)
    g.box(a-.045, 0, clear+.27, .07, W*.42, .13, 'black', b=.02); g.box(a-.02, 0, clear+.33, .06, W*.40, .018, 'chrome', b=.005)
    g.box(a-.03, 0, clear+.07, .08, W*.5, .11, 'black', b=.02)
    g.box(a+.0, 0, clear+.17, .03, .42, .09, 'plate', b=.005); g.box(-a, 0, clear+.30, .03, .42, .1, 'plate', b=.005)
    g.ball(rr[1]+.12, 0, H+.02, .1, .02, .06, 'black')
    top_ob = g.build('g', coll, bake=True, angle=40)
    bpy.context.view_layer.update()
    with bpy.context.temp_override(active_object=body, object=body, selected_objects=[body, top_ob], selected_editable_objects=[body, top_ob]):
        bpy.ops.object.join()
    wm = wheel('w_'+name, r, .2, coll, 5)
    store(name, None, [(wm, (x, s*(W/2-.125), r), r) for x in (wb/2, -wb/2) for s in (-1, 1)], L, W, coll, 'paint', body)


def person(m, top, bottom, skin='skin', M=None, pose='stand', helmet=None, ph=0):
    """Small background figure, about 1.68 m."""
    old = m.M; m.M = m.M @ (M or Matrix())
    if pose == 'stand':
        hip = .86
        for s in (-1, 1):
            d = .16*s*math.cos(ph)
            m.tube((0, s*.085, hip), (d*.5, s*.085, .46), .078, bottom, .06); m.tube((d*.5, s*.085, .46), (d, s*.085, .09), .058, bottom, .045)
            m.ball(d+.05, s*.085, .045, .13, .05, .045, 'black', 12)
            m.tube((0, s*.2, 1.34), (-d*.7, s*.24, 1.06), .05, top, .042); m.tube((-d*.7, s*.24, 1.06), (-d+.1, s*.22, .84), .036, skin, .032)
    else:   # riding, seat height at z=0
        hip = .06
        for s in (-1, 1):
            m.tube((0, s*.1, hip), (.38, s*.16, .02), .085, bottom, .065); m.tube((.38, s*.16, .02), (.22, s*.15, -.40), .06, bottom, .048)
            m.ball(.28, s*.15, -.45, .13, .05, .05, 'black', 12)
            m.tube((.08, s*.2, hip+.48), (.26, s*.27, hip+.24), .052, top, .045); m.tube((.26, s*.27, hip+.24), (.50, s*.27, hip+.27), .04, skin, .035)
    ln = .0 if pose == 'stand' else .1
    prof = [(.0, .12, .10), (.12, .15, .115), (.28, .165, .12), (.44, .19, .12), (.52, .17, .10), (.57, .07, .06)]
    m.loft([[(ln*z/.57 + b*math.cos(2*math.pi*i/20), a*math.sin(2*math.pi*i/20), hip+z-.04) for i in range(20)] for z, a, b in prof], top)
    hx = ln*1.1; hz = hip+.68
    m.tube((hx, 0, hip+.50), (hx, 0, hz-.08), .05, skin)
    if helmet:
        m.ball(hx, 0, hz+.03, .145, .13, .145, helmet, 24); m.ball(hx+.045, 0, hz+.02, .115, .108, .07, 'glass_dark', 20)
    else:
        m.ball(hx, 0, hz+.02, .1, .085, .12, skin, 20); m.ball(hx-.02, 0, hz+.055, .105, .095, .105, 'hair', 20)
    m.M = old


def bike(name, coll, body, top, bottom, helmet, scooter=False):
    m = MB(); r = .29 if not scooter else .23; wb = 1.28
    f = (wb/2, 0, r)
    if not scooter:
        m.ball(.16, 0, .80, .27, .15, .14, body); m.ball(-.55, 0, .74, .26, .10, .08, body)
        m.box(-.22, 0, .74, .62, .24, .09, 'black', b=.035)
        m.box(.05, 0, .32, .36, .22, .32, 'pole', b=.05); m.cyl(0, 0, 0, .1, .3, 'alloy', M=T(.0, .15, .40, rx=math.pi/2))
        m.tube((-.1, -.17, .30), (-.80, -.2, .42), .045, 'chrome', .055)
        m.tube((.45, 0, .82), (-.62, 0, .52), .03, 'black'); m.tube((-.1, 0, .35), (-.64, 0, r), .03, 'black')
        for s in (-1, 1):
            m.tube((wb/2, s*.09, r), (.42, s*.08, .92), .024, 'chrome'); m.tube((-.64, s*.11, r), (-.5, s*.11, .68), .025, 'chrome')
        m.ball(.56, 0, .84, .1, .1, .11, 'headlamp'); m.ball(-.80, 0, .73, .05, .07, .05, 'taillamp')
        m.box(wb/2, 0, r+.31, .42, .11, .03, body, b=.01)
    else:
        m.ball(-.42, 0, .55, .42, .19, .23, body); m.box(-.3, 0, .74, .72, .27, .09, 'black', b=.035)
        m.box(.12, 0, .27, .55, .32, .07, body, b=.02)
        m.loft([[(x+.035*math.cos(2*math.pi*i/20), w*math.sin(2*math.pi*i/20), z) for i in range(20)] for x, z, w in ((.36, .30, .17), (.42, .6, .19), (.46, .88, .15), (.45, .98, .08))], body)
        m.tube((wb/2, .07, r), (.48, .03, .6), .03, 'black'); m.ball(.53, 0, .92, .08, .1, .08, 'headlamp'); m.ball(-.83, 0, .60, .05, .1, .05, 'taillamp')
        m.ball(wb/2, 0, r+.10, .27, .1, .16, body)
    for s in (-1, 1):
        m.tube((.42, 0, .98), (.33, s*.33, 1.02), .017, 'black'); m.tube((.40, s*.24, 1.02), (.43, s*.33, 1.2), .008, 'black'); m.ball(.43, s*.34, 1.23, .02, .06, .04, 'black', 12)
    m.box(-.88, 0, .5, .02, .2, .12, 'plate', b=.003)
    person(m, top, bottom, 'skin', T(-.18, 0, .80), 'ride', helmet)
    w = wheel('w_'+name, r, .1 if not scooter else .11, coll, 5, True)
    store(name, m, [(w, (wb/2, 0, r), r), (w, (-wb/2, 0, r), r)], 1.95, .72, coll)


def autorickshaw(name, coll):
    m = MB(); N = 40
    def ringz(z, xf, xr, w, n=4):
        return [((xf+xr)/2+(xf-xr)/2*c, w*q, z) for c, q in (sup(2*math.pi*i/N, n) for i in range(N))]
    # nose cowl, floor, rear body
    m.loft([ringz(z, xf, .42, w, 3) for z, xf, w in ((.28, 1.12, .28), (.34, 1.22, .36), (.55, 1.22, .46), (.80, 1.08, .55), (.95, .96, .59), (.99, .90, .57))], lambda k, i: 'auto_y' if k >= 3 else 'auto_g')
    m.box(-.2, 0, .24, 1.9, 1.22, .10, 'black', b=.03)
    m.loft([ringz(z, -.28, xr, w, 7) for z, xr, w in ((.26, -1.24, .60), (.32, -1.30, .645), (.60, -1.33, .655), (.88, -1.30, .645), (.93, -1.27, .62))], lambda k, i: 'auto_y' if k >= 2 else 'auto_g')
    for s in (-1, 1):
        m.box(.28, s*.61, .30, 1.15, .05, .20, 'auto_g', b=.02)
        m.tube((.93, s*.54, .96), (.62, s*.53, 1.60), .025, 'black'); m.tube((-.32, s*.61, .9), (-.32, s*.58, 1.60), .022, 'black')
        m.ball(1.10, s*.33, .73, .06, .045, .045, 'indicator', 14); m.ball(-1.31, s*.52, .72, .04, .07, .09, 'taillamp', 14)
        m.tube((.9, s*.55, 1.05), (.96, s*.72, 1.14), .010, 'black'); m.ball(.96, s*.75, 1.16, .02, .06, .08, 'black', 12)
    m.ball(1.17, 0, .74, .1, .13, .13, 'headlamp')
    m.box(1.19, 0, .42, .06, .30, .1, 'plate_y', b=.004); m.box(-1.335, 0, .45, .02, .36, .12, 'plate_y', b=.004)
    # windscreen
    m.box(0, 0, 0, .025, 1.06, .68, 'glass_dark', M=T(.94, 0, .97, ry=-.457), b=.006)
    # canopy
    st = [(-1.34, .86, .60), (-1.36, 1.1, .61), (-1.32, 1.40, .62), (-1.2, 1.58, .62), (-.95, 1.68, .62), (-.3, 1.74, .625), (.35, 1.71, .61), (.62, 1.65, .58), (.74, 1.59, .54)]
    rs = []
    for x, zt, w in st:
        zb = .86 if x < -.55 else 1.52
        if x == -.95: zb = .88
        rs.append([(x, w*(1 if abs(u) < 2 else 1)*yy, zb+(zt-zb)*zz) for u, yy, zz in [(0, -1, 0), (0, -1, .45), (0, -.985, .72), (0, -.93, .88), (0, -.8, .965), (0, -.5, .995), (0, 0, 1), (0, .5, .995), (0, .8, .965), (0, .93, .88), (0, .985, .72), (0, 1, .45), (0, 1, 0), (0, .96, 0), (0, .5, .9), (0, 0, .92), (0, -.5, .9), (0, -.96, 0)]])
    m.loft(rs, 'auto_y')
    m.box(-.78, 0, .56, .5, 1.1, .16, 'seat', b=.05); m.box(-1.05, 0, .66, .14, 1.1, .5, 'seat', b=.05); m.box(.12, 0, .50, .34, .5, .2, 'seat', b=.05)
    m.tube((.72, 0, .85), (.66, 0, 1.0), .025, 'black'); m.tube((.62, -.27, 1.02), (.62, .27, 1.02), .018, 'black')
    person(m, 'khaki', 'trouser', 'skin', T(.10, 0, .72, s=.88), 'ride')
    person(m, 'c5', 'c1', 'skin2', T(-.80, .22, .73, s=.86), 'ride')
    w = wheel('w_auto', .23, .12, coll, 5)
    store(name, m, [(w, (.92, 0, .23), .23), (w, (-.85, .52, .23), .23), (w, (-.85, -.52, .23), .23)], 2.6, 1.34, coll)


def bus(name, coll, lo, hi, L=10.2, W=2.5, H=3.05):
    m = MB(); a = L/2; N = 60; rings = []
    ks = [0, .03, .08, .16, .3, .5]
    xs = [-a+.35*(math.sin(math.pi/2*k/6)) - 0 for k in range(7)]
    xs = [-a+.4*(1-math.cos(math.pi/2*k/6)) for k in range(7)] + [a-.5*(1-math.cos(math.pi/2*k/6)) for k in range(6, -1, -1)]
    for idx, x in enumerate(xs):
        k = min(idx, 13-idx)/6; f = .90+.10*math.sin(math.pi/2*k)
        ring = []
        for y, z in round_pts(W*f, (H-.36)*(.96+.04*f), .32, 14):
            ring.append((x, y, .36+(H-.36)/2+z))
        rings.append(ring)
    m.loft(rings, lambda k, i: lo if sum(rings[k][j % len(rings[0])][2] for j in (i, i+1))/2 < 1.22 or sum(rings[k][j % len(rings[0])][2] for j in (i, i+1))/2 > 2.62 else hi)
    for s in (-1, 1):
        m.box(-.1, s*(W/2-.03), 1.42, L-1.3, .08, .98, 'glass_dark', b=.03)
        for i in range(8):
            m.box(-a+.75+i*(L-1.7)/7, s*(W/2-.005), 1.42, .07, .07, .98, hi, b=.015)
        m.box(-.1, s*(W/2-.0), 1.88, L-1.3, .06, .03, 'black', b=.005); m.box(0, s*(W/2-.01), 1.12, L-.9, .06, .07, 'chrome', b=.015)
        for x in (a-2.1, -a+2.4):
            m.lathe([(0, .02), (.60, .02), (.60, -.03), (0, -.03)], 'black', T(x, s*(W/2-.015)+.005, .50, rx=math.pi/2), 40)
        m.ball(a-.03, s*.86, .80, .07, .24, .12, 'headlamp'); m.ball(-a+.02, s*.98, .95, .06, .09, .24, 'taillamp')
        m.tube((a-.15, s*1.15, 2.5), (a+.22, s*1.35, 2.35), .02, 'black'); m.box(a+.22, s*1.36, 1.98, .08, .2, .38, 'black', b=.03)
    for x in (a-.95, -.6):      # doors on the left (kerb side in India)
        m.box(x, W/2+.0, .50, 1.05, .07, 2.05, 'black', b=.02); m.box(x-.25, W/2+.02, .75, .42, .06, 1.68, 'glass_dark', b=.02); m.box(x+.25, W/2+.02, .75, .42, .06, 1.68, 'glass_dark', b=.02)
    m.box(a-.035, 0, 1.18, .1, W*.84, 1.12, 'glass_dark', b=.04); m.box(a-.03, 0, 2.38, .1, W*.7, .3, 'black', b=.03)
    m.tube((a+.03, -.1, 1.25), (a+.03, -.75, 1.75), .012, 'black'); m.tube((a+.03, .8, 1.25), (a+.03, .15, 1.75), .012, 'black')
    m.box(a-.0, 0, .44, .12, W*.86, .22, 'black', b=.04); m.box(a+.05, 0, .50, .05, .5, .12, 'plate', b=.004)
    m.box(-a+.02, 0, 1.55, .08, W*.7, .85, 'glass_dark', b=.03); m.box(-a, 0, .44, .1, W*.86, .2, 'black', b=.04)
    for x in (-2.8, 1.6):
        m.box(x, 0, H-.03, 2.1, 1.6, .22, 'bus_cream', b=.07)
        for k in range(5): m.box(x-.7+k*.35, 0, H+.18, .12, 1.2, .03, 'black', b=.01)
    m.box(-.5, 0, H-.02, .8, .8, .08, 'steel', b=.02)
    w = wheel('w_bus', .48, .3, coll, 8)
    store(name, m, [(w, (x, s*(W/2-.09), .48), .48) for x in (a-2.1, -a+2.4) for s in (-1, 1)], L+.2, W+.1, coll)


def round_pts(sx, sy, r, seg):
    from meshkit import round_rect
    out = []
    base = round_rect(sx, sy, r, 8)
    for i, p in enumerate(base):    # subdivide straight sides so colour bands stay clean
        q = base[(i+1) % len(base)]; out.append(p)
        if math.dist(p, q) > .5:
            n = 24 if abs(p[0]-q[0]) < .01 else 6
            out += [(p[0]+(q[0]-p[0])*k/n, p[1]+(q[1]-p[1])*k/n) for k in range(1, n)]
    return out


def make_all(coll):
    car('hatch', coll)
    car('sedan', coll, L=4.4, W=1.74, H=1.47, belt=.93, hood=.80, tail=.97, ws=(.72, .10), rr=(-1.72, -1.02), wb=2.62)
    car('suv', coll, L=4.3, W=1.82, H=1.72, belt=1.12, hood=1.0, tail=1.1, ws=(.72, .25), rr=(-2.0, -1.75), wb=2.62, r=.37, clear=.27)
    bus('bus_r', coll, 'bus_red', 'bus_cream'); bus('bus_g', coll, 'bus_green', 'bus_cream')
    autorickshaw('auto', coll)
    bike('bike1', coll, 'p_red', 'c6', 'trouser', 'black'); bike('bike2', coll, 'p_grey', 'c1', 'denim', 'p_red')
    bike('scoot1', coll, 'p_teal', 'c4', 'denim', 'p_white', True); bike('scoot2', coll, 'p_white', 'c2', 'trouser', 'p_blue', True)


def place(proto, name, coll, paint=None):
    p = PROTO[proto]
    ob = bpy.data.objects.new(name, p['mesh']); coll.objects.link(ob)
    if paint and p['paint']:
        for s in ob.material_slots:
            if s.material and s.material.name == p['paint']:
                s.link = 'OBJECT'; s.material = MATS['p_'+paint]
    ob['L'], ob['W'] = p['L'], p['W']
    ws = []
    for i, (me, pos, r) in enumerate(p['wheels']):
        w = bpy.data.objects.new(f'{name}_w{i}', me); coll.objects.link(w); w.parent = ob; w.location = pos; w['r'] = r; ws.append(w)
    return ob, ws
