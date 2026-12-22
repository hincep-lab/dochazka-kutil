"""Kutil ve 3D: díly loutky (hlava s výrazy, čepice, trup, končetiny, nářadí). python3 kutil.py VYSTUP [díl…] [--draft]
Souřadnice v dp postavy (u): x doprava, y dolů, 0 = podlaha pod Kutilem / kloub dílu. Rozměry výřezů jsou v BOX a v KutilSprites.kt.
"""
import bpy, math, random, sys, json, os
from mathutils import Vector, Euler, Matrix
import assets as A
from assets import mat, area, lathe, tube, torus, CHROME, STEEL, BRASS

PPU = 5
BOX = {}
S = .1  # 1 u = 0,1 jednotky scény

def V(x, y, z=0.0): return Vector((x * S, y * S, z * S))   # přední strana = -y

def scene(samples=96):
    A.reset(100, 100, 1, True, samples)
    sc = bpy.context.scene
    for o in list(bpy.data.objects):
        if o.type == 'LIGHT': bpy.data.objects.remove(o)
    sc.world.node_tree.nodes['Background'].inputs[1].default_value = .55
    area((-7, -9, 9), (5, 5), 900, (1, .95, .88)); area((9, -5, 4), (3, 8), 520, (.62, .80, 1)); area((0, -14, -3), (9, 5), 170, (.8, .88, 1))
    area((3, 8, 9), (6, 3), 700, (.8, .9, 1))
    sc.view_settings.look = 'AgX - Medium High Contrast'

def shot(name, x0, y0, x1, y1):
    """výřez v u (y dolů)"""
    sc = bpy.context.scene; w, h = x1 - x0, y1 - y0
    cam = sc.camera; cam.data.ortho_scale = max(w, h) * S; cam.location = ((x0 + x1) / 2 * S, -20, -(y0 + y1) / 2 * S)
    k = PPU * (.5 if A.DRAFT else 1)
    sc.render.resolution_x, sc.render.resolution_y = round(w * k), round(h * k)
    BOX[name] = [x0, y0, x1, y1]
    A.render('k_' + name)

def link(o): bpy.context.scene.collection.objects.link(o); return o

def ell(c, r, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=1, location=V(*c), rotation=rot)
    o = bpy.context.object; o.scale = [v * S for v in r]; bpy.ops.object.transform_apply(location=False, rotation=False, scale=True); return o

def cap(a, b, ra, rb):
    """kapsle s různými poloměry"""
    a, b = V(*a), V(*b); n = 10; L = (b - a).length; pr = []
    for i in range(n + 1): t = math.pi / 2 * i / n; pr.append((-math.cos(t) * ra * S, math.sin(t) * ra * S))
    for i in range(n + 1): t = math.pi / 2 * i / n; pr.append((L + math.sin(t) * rb * S, math.cos(t) * rb * S))
    return lathe([(z * 100, max(r * 100, .02)) for z, r in pr], a, b - a, bpy.data.materials.new('x'), 40)

def blob(parts, m, voxel=.45, smooth=6, inflate=0.0, bumpy=0.0):
    """slije tělesa do jednoho hladkého povrchu"""
    for o in bpy.context.selected_objects: o.select_set(False)
    for p in parts: p.select_set(True); p.modifiers.clear(); p.data.materials.clear()
    bpy.context.view_layer.objects.active = parts[0]
    if len(parts) > 1: bpy.ops.object.join()
    o = bpy.context.object
    r = o.modifiers.new('r', 'REMESH'); r.mode = 'VOXEL'; r.voxel_size = voxel * S; r.use_smooth_shade = True
    s = o.modifiers.new('s', 'SMOOTH'); s.factor = .5; s.iterations = smooth
    if inflate:
        d = o.modifiers.new('d', 'DISPLACE'); d.strength = inflate * S; d.mid_level = 0
    if bumpy:
        tx = bpy.data.textures.new('c', 'CLOUDS'); tx.noise_scale = .55; tx.noise_depth = 1
        d = o.modifiers.new('f', 'DISPLACE'); d.texture = tx; d.strength = bumpy * S; d.mid_level = .5; d.texture_coords = 'GLOBAL'
    bake(o); o.data.materials.append(m); return o

def bake(o):
    dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); o.modifiers.clear(); o.data = me
    for p in me.polygons: p.use_smooth = True

def keep(o, cutters):
    """nechá jen průnik s cuttery"""
    for q in cutters[1:]:
        b = cutters[0].modifiers.new('u', 'BOOLEAN'); b.operation = 'UNION'; b.object = q
    bake(cutters[0]); b = o.modifiers.new('i', 'BOOLEAN'); b.operation = 'INTERSECT'; b.object = cutters[0]; bake(o)
    for q in cutters: bpy.data.objects.remove(q)

def box(c, s, bevel=0.0, m=None, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=V(*c), rotation=rot); o = bpy.context.object; o.scale = [v * S for v in s]
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel:
        b = o.modifiers.new('b', 'BEVEL'); b.width = bevel * S; b.segments = 5; bake(o)
        e = o.modifiers.new('e', 'EDGE_SPLIT'); e.split_angle = math.radians(35)
    if m: o.data.materials.append(m)
    return o

def hit(o, p, d):
    """bod na povrchu tělesa: paprsek z p ve směru d (v u)"""
    mi = o.matrix_world.inverted(); ok, loc, n, _ = o.ray_cast(mi @ V(*p), (mi.to_3x3() @ Vector(d)).normalized())
    return (o.matrix_world @ loc, n) if ok else (None, None)

def strands(paths, m, r=.16):
    """chlupy: seznam lomených čar ve světových souřadnicích"""
    c = bpy.data.curves.new('h', 'CURVE'); c.dimensions = '3D'; c.bevel_depth = r * S; c.bevel_resolution = 1; c.materials.append(m)
    for pts in paths:
        s = c.splines.new('POLY'); s.points.add(len(pts) - 1); k = len(pts) - 1
        for i, (p, v) in enumerate(zip(s.points, pts)): p.co = (*v, 1); p.radius = 1 - .8 * (i / k) ** 2
    return link(bpy.data.objects.new('h', c))

def turn(deg):
    """natočí všechno (kromě světel a kamery) kolem svislé osy"""
    e = link(bpy.data.objects.new('root', None))
    for o in list(bpy.data.objects):
        if o.type in ('MESH', 'CURVE') and o.parent is None: o.parent = e
    e.rotation_euler = (0, 0, math.radians(deg)); bpy.context.view_layer.update(); return e

# --- materiály -------------------------------------------------------------------------------
def cloth(name, col, bump=.35, scale=55, rough=.85, sheen=.35):
    m = mat(name, col, metal=0, rough=rough, bump=bump, scale=scale)
    b = next(x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED'); b.inputs['Sheen Weight'].default_value = sheen; return m
SKIN = lambda: mat('kuze', (.66, .33, .21), metal=0, rough=.46, bump=.10, scale=26, **{'Subsurface Weight': .22, 'Subsurface Radius': (.10, .035, .018), 'Coat Weight': .10, 'Coat Roughness': .35})
SHIRT = lambda: cloth('kosile', (.17, .24, .215))
DENIM = lambda: cloth('monterky', (.052, .074, .120), .5, 80)
ORANGE = lambda: cloth('oranz', (.80, .20, .015), .25, 80, .7)
LEATHER = lambda: mat('kuze2', (.23, .095, .034), metal=0, rough=.42, bump=.35, scale=24)
RUBBER = lambda: mat('guma', (.012, .013, .015), metal=0, rough=.55, bump=.15, scale=30)
REFLEX = lambda: mat('reflex', (.62, .66, .70), metal=.35, rough=.35, bump=.2, scale=90)
GLOVE = lambda: cloth('rukavice', (.30, .155, .065), .4, 45, .75)
HAIR = lambda i=0: mat('vlasy%d' % i, [(.055, .035, .024), (.33, .30, .27), (.10, .068, .048)][i], metal=0, rough=.42)

# --- hlava -------------------------------------------------------------------------------------
def head(eyes, mouth):
    scene(); rnd = random.Random(4); sk = SKIN()
    P = [ell((0, 0, 2), (9.3, 10.2, 10.3)), ell((0, -1.6, -4.6), (7.9, 8.4, 7.6)), ell((0, 1.5, -13), (5.4, 5.4, 6))]
    for s in (-1, 1): P += [ell((s * 4.8, -6.6, -2.6), (2.9, 2.6, 2.5)), ell((s * 3.6, -7.9, 4.9), (3.0, 1.9, 1.1)), ell((s * 1.75, -10.9, -1.5), (1.35, 1.7, 1.25))]
    P += [ell((0, -10.4, 1.9), (1.5, 1.9, 3.2)), ell((0, -12.1, -.8), (2.25, 2.45, 2.15)), ell((0, -8.0, -9.2), (3.6, 2.7, 2.8))]
    f = blob(P, sk, .32, 5)
    for s in (-1, 1):   # uši
        e = blob([ell((s * 9.4, .8, 0), (1.3, 2.3, 3.2), (0, s * .15, 0)), ell((s * 10.2, 1.3, .6), (.9, 2.6, 3.4), (0, s * .25, 0))], sk, .3, 3)
        ell((s * 10.7, .5, .3), (.5, 1.1, 1.7)).data.materials.append(mat('u', (.40, .15, .09), metal=0, rough=.6))
    # oči s víčky
    white = mat('belmo', (.86, .85, .82), metal=0, rough=.12, **{'Coat Weight': 1.0, 'Coat Roughness': .02}); iris = mat('duhovka', (.10, .20, .26), metal=0, rough=.2, **{'Coat Weight': 1.0}); pup = mat('zor', (.003, .003, .004), metal=0, rough=.1)
    lidm = mat('vicko', (.58, .27, .17), metal=0, rough=.5, **{'Subsurface Weight': .15, 'Subsurface Radius': (.08, .03, .015)})
    gaze = {'fwd': (.10, -1, -.02), 'down': (.12, -1, -.30), 'you': (-.62, -1, .02), 'closed': (0, -1, 0), 'wink': (-.45, -1, 0)}[eyes]
    for s in (-1, 1):
        c = (s * 3.65, -8.35, 1.9); r = 2.35
        ell(c, (r, r, r)).data.materials.append(white)
        g = Vector(gaze).normalized(); cv = V(*c)
        lathe([(0, 11.2), (1.5, 9), (2.0, 2)], cv + g * (r - .28) * S, g, iris); lathe([(0, 5.4), (.7, 4)], cv + g * (r - .045) * S, g, pup)
        lathe([(0, 1.5), (.5, 1)], cv + (g + Vector((-.17, 0, .19))).normalized() * (r + .05) * S, g, mat('lesk', (1, 1, 1), metal=0, rough=.1, **{'Emission Color': (1, 1, 1, 1), 'Emission Strength': 1.6}))
        shut = eyes == 'closed' or (eyes == 'wink' and s == 1)
        up, lo = (-22, 24) if shut else {'fwd': (28, -24), 'down': (38, -30), 'you': ((36, -26) if s == -1 else (18, -20)), 'wink': (24, -14)}[eyes]
        for sign, ang in ((1, up), (-1, lo)):        # skořepina: polokoule otočená o úhel otevření
            pr = [(2.58 * 10 * math.sin(t), 2.58 * 10 * math.cos(t)) for t in [i * math.pi / 2 / 14 for i in range(15)]]
            an = math.radians(ang); d = Vector((0, sign * math.sin(an) * 1.0 * sign * (1 if sign > 0 else -1), 0))
            axis = Vector((0, math.sin(an) * 1.0, math.cos(an))) if sign > 0 else Vector((0, -math.sin(an) * 1.0, -math.cos(an)))
            o = lathe([(z, max(q, .05)) for z, q in pr], cv, axis, lidm, 64)
        # obočí
        lift = {'fwd': 0, 'down': .5, 'you': (1.5 if s == -1 else -.5), 'closed': .1, 'wink': .4}[eyes] + (.7 if mouth == 'grin' else 0); sad = 1 if mouth == 'sad' else 0
        hs = []
        for i in range(150):
            q = rnd.random(); x = s * (1.4 + 4.9 * q); z = 5.2 + lift + 1.0 * math.sin(q * 2.6) - (1.0 * q if sad else .25 * (1 - q)) + (.9 * (1 - q) if sad else 0) + rnd.uniform(-.5, .5)
            p, n = hit(f, (x, -30, z), (0, 1, 0))
            if p: hs.append([p, p + Vector((s * .10, -.055, .035)), p + Vector((s * .20, -.055, .012 + rnd.uniform(-.03, .03)))])
        strands(hs[::2], HAIR(0), .17); strands(hs[1::2], HAIR(1), .17)
    # ústa
    dark = mat('usta', (.045, .010, .010), metal=0, rough=.5); teeth = mat('zuby', (.80, .77, .70), metal=0, rough=.2); lip = mat('ret', (.46, .15, .11), metal=0, rough=.42)
    if mouth == 'grin':
        ell((0, -8.7, -6.4), (3.5, 1.9, 1.8)).data.materials.append(dark); ell((0, -9.75, -5.75), (2.6, 1.6, .75)).data.materials.append(teeth)
        tube([V(3.6 * math.sin(a), -10.1 + 1.5 * (1 - math.cos(a)) * 1.6, -6.3 - 1.75 * math.cos(a)) for a in [(-1.35 + 2.7 * i / 24) for i in range(25)]], 5.0, lip)
    elif mouth == 'sad':
        tube([V(2.5 * math.sin(a), -9.95 + 1.0 * (1 - math.cos(a)), -8.0 + 1.0 * math.cos(a)) for a in [(-1.2 + 2.4 * i / 20) for i in range(21)]], 5.2, lip)
        ell((0, -8.9, -7.2), (2.1, 1.1, .55)).data.materials.append(dark)
    else:
        ell((0, -9.2, -6.7), (1.8, 1.0, .65)).data.materials.append(dark); ell((0, -9.7, -7.5), (2.1, .9, .65)).data.materials.append(lip)
    # knír, strniště, vlasy
    mu = []
    for i in range(1500):
        s = rnd.choice((-1, 1)); q = rnd.random() ** .8; x = s * (.15 + 4.1 * q); z = -3.2 - .5 * q + rnd.uniform(-.55, .55)
        p, n = hit(f, (x, -30, z), (0, 1, 0))
        if not p: continue
        L = 2.5 + 1.5 * q + rnd.uniform(-.4, .5); dr = Vector((s * (.35 + .75 * q), -.12, -.95 + .45 * q)).normalized()
        o = p + Vector((0, -.09 * rnd.random() - .02, 0))
        mu.append([o, o + dr * L * .5 * S + Vector((0, -.07, 0)), o + dr * L * S + Vector((s * .035 * q, -.02, .03 * q))])
    k = len(mu); strands(mu[:k // 2], HAIR(0), .15); strands(mu[k // 2: k * 3 // 4], HAIR(2), .15); strands(mu[k * 3 // 4:], HAIR(1), .15)
    st = []
    for i in range(3200):
        a = rnd.uniform(-1.9, 1.9); z = rnd.uniform(-11.5, -1.5)
        if abs(a) < .95 and z > -5.2 - .6 * abs(a): continue
        if abs(a) < .32 and z > -8.8: continue
        p, n = hit(f, (40 * math.sin(a), -40 * math.cos(a), z), (-math.sin(a), math.cos(a), 0))
        if p and (z < -4.2 or abs(a) > 1.35): d = Vector((math.sin(a) * .03, -math.cos(a) * .03, -.055)); st.append([p, p + d, p + d * 1.8])
    strands(st[::2], HAIR(1), .10); strands(st[1::2], HAIR(2), .10)
    ha = []
    for i in range(5200):
        a = rnd.uniform(0, 2 * math.pi); z = rnd.uniform(-5, 12.3); front = math.cos(a)   # front 1 = obličej
        if front > .15 and z < 7.5 + 2.2 * front: continue
        if z < -4 + 2 * front: continue
        rr = 40; p, n = hit(f, (rr * math.sin(a), -rr * math.cos(a), z), (-math.sin(a), math.cos(a), 0))
        if not p or abs(p.x) > .97 and -.35 < p.z < .33 and abs(p.y) < .4: continue
        out = Vector((math.sin(a), -math.cos(a), 0)) * .07 + Vector((rnd.uniform(-.05, .05), .06, -.13 if z < 9 else .02 + rnd.uniform(-.04, .06)))
        ha.append([p, p + out * .7, p + out * 1.35])
    k = len(ha); strands(ha[:k // 2], HAIR(0), .17); strands(ha[k // 2: k * 3 // 4], HAIR(1), .17); strands(ha[k * 3 // 4:], HAIR(2), .17)
    turn(46)
EYES = ('fwd', 'down', 'you', 'closed', 'wink'); MOUTH = ('calm', 'grin', 'sad')

def cepice():
    scene(); o = ORANGE(); g = cloth('kryt', (.035, .045, .062), .4, 80)
    c = (0, 0, 5.4); R = (10.3, 11.1, 9.0)
    d = ell(c, R); keep(d, [box((0, 0, 5.4 + 10), (40, 40, 20))]); d.data.materials.clear(); d.data.materials.append(o)
    for k in range(3):       # švy panelů
        a = k * math.pi / 3 + math.pi / 6
        tube([V(math.sin(a) * R[0] * 1.004 * math.cos(t), -math.cos(a) * R[1] * 1.004 * math.cos(t), 5.4 + R[2] * 1.004 * math.sin(t)) for t in [i * math.pi / 40 for i in range(41)]], 1.7, o)
    lathe([(0, 11), (3, 10), (6, 5)], V(0, 0, 14.3), (0, 0, 1), o, bevel=1)
    tube([V(10.45 * math.sin(a), -11.25 * math.cos(a), 5.7) for a in [i * 2 * math.pi / 80 for i in range(80)]], 6.5, g, True)
    vs, fs = [], []; nu, nv = 40, 12           # kšilt
    for i in range(nu + 1):
        a = -1.12 + 2.24 * i / nu
        for j in range(nv + 1):
            q = j / nv; ext = 9.2 * (math.cos(a * .95) ** .55); x = math.sin(a) * (10.2 + ext * q * .18); y = -math.cos(a) * 11.0 - ext * q
            vs.append(V(x, y, 5.6 - 2.1 * (x / 10) ** 2 - .9 * q * q))
    for i in range(nu):
        for j in range(nv): a = i * (nv + 1) + j; fs.append((a, a + 1, a + nv + 2, a + nv + 1))
    me = bpy.data.meshes.new('k'); me.from_pydata(vs, [], fs); b = link(bpy.data.objects.new('k', me)); so = b.modifiers.new('s', 'SOLIDIFY'); so.thickness = .75 * S; so.offset = 0
    bv = b.modifiers.new('b', 'BEVEL'); bv.width = .3 * S; bv.segments = 3; bake(b); b.data.materials.append(o)
    # odznak: kapka
    p, n = hit(d, (0, -40, 9.6), (0, 1, 0)); nn = Vector((0, -.86, .50)); lathe([(0, 26), (3, 26), (5, 23)], p - nn * .02, nn, g, bevel=1)
    q = p + nn * .055
    dr = lathe([(-13, .1), (-12, 6), (-7, 10.5), (0, 11.5), (7, 8), (14, 3), (18, .1)], q, Vector((0, .5, .86)), mat('kap', (.35, .62, .85), metal=.3, rough=.15, **{'Coat Weight': 1.0}))
    turn(46)

# --- trup ---------------------------------------------------------------------------------------
def trup():
    scene(); rnd = random.Random(2)
    def body():
        return [ell((0, 0, 50), (10.8, 7.8, 9.5)), ell((0, .2, 56.5), (12.6, 6.2, 4.6)), ell((0, -3.4, 40.5), (12.0, 10.4, 9.8)), ell((0, 0, 32), (11.2, 8.8, 6.6)), ell((0, .8, 61), (5.0, 5.0, 4))]
    sh = blob(body(), SHIRT(), .5, 6, 0, 1.7)
    tube([V(4.9 * math.sin(a), .4 - 5.0 * math.cos(a), 62.4 - 1.0 * math.cos(a)) for a in [i * 2 * math.pi / 60 for i in range(60)]], 9, SHIRT(), True)
    de = DENIM(); ov = blob(body(), de, .5, 8, .75, .6)
    cut = box((0, 0, 32), (60, 60, 26), 2); bib = box((0, -15, 46), (15.5, 30, 20.5), 2.2); keep(ov, [cut, bib])
    or_ = ORANGE()
    # lem náprsenky, šle, přezky
    def on(o, x, z, off=.35):
        p, n = hit(o, (x, -60, z), (0, 1, 0)); return p + n * off * S if p else None
    line = [q for q in ([on(ov, x, 55.4, .15) for x in [-7 + i * .5 for i in range(29)]]) if q]
    tube(line, 3.6, or_)
    for s in (-1, 1):
        pts = []
        for i in range(26):
            t = i / 25; x = s * (6.2 + .9 * t); z = 53.5 + 7.6 * t; p, n = hit(sh, (x, -60, z), (0, 1, 0))
            if p: pts.append(p + n * .5 * S)
        for i in range(12):
            t = i / 11; p, n = hit(sh, (s * (7.1 - 2 * t), -5 + 9 * t, 90), (0, 0, -1))
            if p and (not pts or (p - pts[-1]).length > .02): pts.append(p + n * .5 * S)
        o = tube(pts, 9.5, de); o.data.bevel_mode = 'ROUND'
        q = on(ov, s * 6.0, 53.6, .3); lathe([(0, 13), (5, 13), (8, 10)], q, (0, -1, .12), BRASS(), bevel=1.5)
    # kapsa s tužkou a metrem
    p, n = hit(ov, (0, -60, 48.6), (0, 1, 0)); c = p / S
    box((0, c.y - .1, 48.2), (8.6, 1.5, 6.4), .6, de, (math.atan2(n.z, -n.y) * -1, 0, 0))
    tube([V(-2.1, c.y - .3, 49), V(-2.3, c.y + .9, 55.2)], 5.5, mat('tuzka', (.75, .42, .03), metal=0, rough=.4)); tube([V(-.6, c.y - .2, 49), V(-.6, c.y + .9, 54)], 7, mat('fix', (.75, .05, .03), metal=0, rough=.35))
    box((2.4, c.y - .1, 52.0), (2.8, 1.0, 4.5), .3, mat('metr', (.80, .60, .05), metal=0, rough=.4), (-.12, 0, .05))
    # opasek s brašnou
    le = LEATHER(); ring = []
    for i in range(90):
        a = i * 2 * math.pi / 90; p, n = hit(ov, (60 * math.sin(a), -60 * math.cos(a), 34.2), (-math.sin(a), math.cos(a), 0)); ring.append(p + n * .25 * S)
    for dz in (-1.1, -.4, .4, 1.1): tube([q + Vector((0, 0, dz * S)) for q in ring], 7.5, le, True)
    p, _ = hit(ov, (0, -60, 34.2), (0, 1, 0)); box((0, p.y / S - .9, 34.2), (4.2, .8, 3.8), .5, BRASS())
    for a, w, tools in ((-62, 8, 1), (72, 7, 0)):
        an = math.radians(a); p, n = hit(ov, (60 * math.sin(an), -60 * math.cos(an), 33), (-math.sin(an), math.cos(an), 0)); q = p / S; d = Vector((math.sin(an), -math.cos(an), 0))
        k = q + d * 1.6; box((k.x, k.y, 29.8), (w, 3.4, 8.5), 1.1, le, (0, 0, an)); box((k.x + d.x * .4, k.y + d.y * .4, 32.6), (w + .5, 3.6, 2.6), .9, le, (0, 0, an))
        if tools:
            t = Vector((math.cos(an), math.sin(an), 0))
            for j, (m, l) in enumerate(((mat('r1', (.62, .03, .02), metal=0, rough=.3), 40.5), (STEEL(), 39), (mat('r2', (.75, .30, .02), metal=0, rough=.3), 39.8))):
                b = k + t * (j - 1) * 2.2; tube([V(b.x, b.y, 33), V(b.x + d.x * .7, b.y + d.y * .7, l)], 8.5, m)
    turn(44)

# --- končetiny (kloub v 0,0; směr dolů) ------------------------------------------------------------
def stehno():
    scene(); d = DENIM(); blob([cap((0, 0, 0), (0, 0, -14.5), 5.7, 4.9)], d, .4, 3, 0, 1.1); turn(20)
def lytko():
    scene(); d = DENIM(); b = blob([cap((0, 0, 0), (0, 0, -9), 4.9, 4.5), ell((0, 0, -11.5), (4.9, 4.9, 2.2))], d, .4, 3, 0, 1.0)
    for dz in (-7.3, -8.0, -8.7):
        ring = []
        for i in range(60):
            a = i * 2 * math.pi / 60; p, n = hit(b, (40 * math.sin(a), -40 * math.cos(a), dz), (-math.sin(a), math.cos(a), 0)); ring.append(p + n * .05 * S)
        tube(ring, 4.6, REFLEX(), True)
    turn(20)
def bota():
    scene(); le = LEATHER(); ru = RUBBER()
    b = blob([cap((0, 0, 2.5), (0, 0, -2), 4.1, 4.0), ell((1.0, 0, -4), (5.4, 3.9, 3.0)), ell((6.2, 0, -4.2), (5.2, 4.2, 2.9))], le, .35, 4)
    keep(b, [box((2, 0, 1.4), (40, 40, 14))]); b.data.materials.clear(); b.data.materials.append(le)
    so = blob([ell((-.6, 0, -6), (5.2, 4.4, 1.6)), ell((6.4, 0, -6), (5.6, 4.8, 1.6)), box((3, 0, -6), (9, 8.6, 2.4))], ru, .35, 3); keep(so, [box((2, 0, -6), (40, 40, 2.5), .5)]); so.data.materials.clear(); so.data.materials.append(ru)
    lm = mat('tk', (.75, .22, .02), metal=0, rough=.6)
    for i in range(4):
        x = 2.3 + i * 1.25; p, n = hit(b, (x, 0, 30), (0, 0, -1))
        if p: tube([p + Vector((0, y * S, -.012 * y * y)) + n * .02 for y in (-2.2, -1.1, 0, 1.1, 2.2)], 3.4, lm)
    tube([V(4.2 * math.sin(a), 4.2 * math.cos(a), 4.6) for a in [i * 2 * math.pi / 40 for i in range(40)]], 7, le, True)
    turn(-14)
def paze():
    scene(); m = SHIRT(); blob([cap((0, 0, 0), (0, 0, -10.5), 4.7, 4.0), ell((.3, 0, -6.5), (4.5, 4.4, 3))], m, .35, 2, 0, 2.2)
    tube([V(4.05 * math.sin(a), 4.05 * math.cos(a), -10.6 + .35 * math.sin(3 * a)) for a in [i * 2 * math.pi / 40 for i in range(40)]], 9, m, True)
def predlokti(kind='pest'):
    scene(); sk = SKIN(); g = GLOVE()
    blob([cap((0, 0, 0), (0, 0, -9), 3.5, 2.7), ell((.3, 0, -3), (3.7, 3.4, 4))], sk, .35, 4)
    rnd = random.Random(1)
    lathe([(0, 29), (3, 35), (26, 33), (32, 27)], V(0, 0, -7.4), (0, 0, -1), g, bevel=2)
    tube([V(3.3 * math.sin(a), 3.3 * math.cos(a), -8.0) for a in [i * 2 * math.pi / 40 for i in range(40)]], 5, ORANGE(), True)
    P = [ell((0, 0, -12.6), (3.5, 2.8, 3.2))]
    for i in range(4): z = -11.0 - i * 1.55; P += [cap((-1.6, -2.6, z), (2.5, -2.7, z), .92, .92), cap((2.5, -2.7, z), (3.3, -.6, z), .92, .95)]
    P += [cap((1.6, -2.2, -10.6), (6.8, -2.4, -10.0), 1.35, 1.15)] if kind == 'palec' else [cap((-1.9, -1.8, -10.4), (.6, -3.7, -12.4), 1.25, 1.05)]
    blob(P, g, .26, 2)

# --- nářadí ------------------------------------------------------------------------------------------
def hasak():
    scene(); r = mat('cerv', (.60, .015, .010), metal=0, rough=.25, **{'Coat Weight': 1.0, 'Coat Roughness': .06}); s = STEEL()
    box((0, 0, -4), (3.0, 1.9, 17), .8, r); box((0, 0, -12.5), (3.6, 2.2, 3), .5, r); box((-.3, 0, -16), (2.7, 1.5, 6), .4, s)
    lathe([(0, 24), (22, 24)], V(-.3, 0, -13.7), (0, 0, -1), BRASS(), bevel=2)
    box((-2.2, 0, -21.4), (7.4, 1.9, 2.0), .6, s, (0, .16, 0)); box((-1.9, 0, -17.6), (5.4, 1.9, 1.8), .5, s, (0, -.05, 0)); box((1.0, 0, -19), (1.7, 1.7, 6), .4, s)
def zvon():
    scene(); tube([V(0, 0, 8), V(0, 0, -28)], 14, mat('drevo', (.42, .20, .07), metal=0, rough=.4, bump=.2, scale=20))
    lathe([(0, 18), (12, 30), (40, 62), (70, 86), (104, 98), (110, 94), (108, 84)], V(0, 0, -26), (0, 0, -1), mat('gu', (.50, .03, .015), metal=0, rough=.35, **{'Coat Weight': .5}), bevel=2)
def pivo():
    scene(); gl = mat('sklo', (.95, .97, 1), metal=0, rough=.02, **{'Transmission Weight': 1.0, 'IOR': 1.25}); be = mat('pivo', (.80, .33, .015), metal=0, rough=.08, **{'Transmission Weight': .25, 'Emission Color': (.75, .28, .01, 1), 'Emission Strength': .25, 'Coat Weight': 1.0})
    lathe([(0, 60), (4, 64), (150, 61), (156, 59)], V(4, 0, -4), (0, 0, 1), gl, bevel=2); lathe([(8, 55), (128, 55)], V(4, 0, -4), (0, 0, 1), be)
    for k in range(9): a = k * 2 * math.pi / 9; tube([V(4 + 6.1 * math.sin(a), 6.1 * math.cos(a), -2), V(4 + 5.9 * math.sin(a), 5.9 * math.cos(a), 8)], 5, gl)
    tube([V(-1.6, 0, 8.5), V(-5.2, 0, 7.6), V(-6, 0, 4), V(-5.2, 0, .4), V(-1.8, 0, -.8)], 9, gl)
    rnd = random.Random(1); blob([ell((4 + rnd.uniform(-4, 4), rnd.uniform(-4, 4), 10.6 + rnd.uniform(-.6, 1.6)), (2.6, 2.6, 2.0)) for _ in range(16)] + [ell((4, 0, 10), (5.8, 5.8, 1.7))], mat('pena', (.93, .90, .82), metal=0, rough=.6, bump=.2, scale=30, **{'Subsurface Weight': .3}), .35, 3)
def kafe():
    scene(); w = mat('porc', (.84, .86, .88), metal=0, rough=.12, **{'Coat Weight': 1.0}); lathe([(0, 44), (4, 50), (110, 52), (114, 50), (114, 46), (100, 46)], V(3.5, 0, -3), (0, 0, 1), w, bevel=1)
    lathe([(0, 46), (1, 46)], V(3.5, 0, 6.8), (0, 0, 1), mat('kava', (.05, .018, .006), metal=0, rough=.1)); tube([V(-1, 0, 6), V(-4, 0, 5.2), V(-4.6, 0, 2.6), V(-3.6, 0, .2), V(-1, 0, -.4)], 8, w)
    tube([V(3.5 + 5.15 * math.sin(a), 5.15 * math.cos(a), 2.6) for a in [i * 2 * math.pi / 60 for i in range(60)]], 6, ORANGE(), True)
def paska():
    scene(); m = mat('pas', (.42, .45, .48), metal=.5, rough=.35, bump=.1); 
    lathe([(0, 60), (2, 66), (30, 66), (32, 60)], V(0, 2, -3), (0, -1, 0), m, bevel=1); lathe([(0, 38), (3, 38)], V(0, -1.2, -3), (0, -1, 0), mat('ka', (.30, .17, .08), metal=0, rough=.8), bevel=.5); lathe([(0, 32), (1.5, 32)], V(0, -1.6, -3), (0, -1, 0), mat('d', (.012, .02, .035), metal=0, rough=.9))

def kachna():
    scene(); y = mat('zluta', (.95, .56, .02), metal=0, rough=.25, **{'Subsurface Weight': .2, 'Coat Weight': .7}); o = mat('zob', (.90, .20, .01), metal=0, rough=.3, **{'Coat Weight': .6})
    blob([ell((0, 0, 0), (10, 7, 6)), ell((-8.5, 0, 3.6), (4.0, 3, 3), (0, .7, 0)), ell((4, 0, 4), (4.6, 4.4, 5)), ell((5.2, 0, 9.4), (5.5, 5.1, 5.2))], y, .4, 5)
    blob([ell((-1.5, -6.2, .8), (5, 1.4, 3.3), (0, .25, 0)), ell((-4.6, -6.0, 2), (3, 1, 1.8), (0, .5, 0))], y, .35, 4)
    blob([ell((10.8, 0, 9.0), (3.1, 2.7, .9), (0, .12, 0)), ell((10.4, 0, 7.8), (2.5, 2.2, .7), (0, -.05, 0))], o, .25, 2)
    for s in (-1, 1): ell((8.0, s * 3.5, 11.2), (1.05, .8, 1.3)).data.materials.append(mat('o', (.004, .004, .005), metal=0, rough=.08))
    turn(-22)
def kbelik():
    scene(); z = mat('zinek', (.55, .60, .66), rough=.30, bump=.12, scale=9); lathe([(0, 106), (4, 111), (60, 128), (66, 133), (72, 129), (128, 143), (246, 150), (250, 156), (256, 156), (258, 146), (240, 142)], V(0, 0, -12), (0, 0, 1), z, bevel=1.5)
    lathe([(0, 140), (2, 140)], V(0, 0, 10.5), (0, 0, 1), mat('v', (.02, .04, .07), metal=0, rough=.7)); w = STEEL(); tube([V(15 * math.cos(a), -4, 12 + 15 * math.sin(a)) for a in [i * math.pi / 30 for i in range(31)]], 5, w)
    for s in (-1, 1): lathe([(0, 18), (6, 16)], V(s * 14.6, -3.4, 11.6), (s * .3, -1, 0), w, bevel=1)
    for o in bpy.data.objects:
        if o.type in ('MESH', 'CURVE'): pass
    e = turn(0); e.rotation_euler = (math.radians(9), 0, 0)
def kybl_hlava():
    kbelik(); 
    for o in bpy.data.objects:
        if o.name.startswith('root'): o.rotation_euler = (math.radians(180 - 6), 0, 0)

R = {
 'trup': (trup, (-26, -68, 27, -19)), 'cepice': (cepice, (-13, -17, 24, 2)), 'stehno': (stehno, (-8, -7, 8, 21)), 'lytko': (lytko, (-7, -6, 7, 15)), 'bota': (bota, (-7, -7, 15, 9)),
 'paze': (paze, (-7, -6, 7, 17)), 'pest': (predlokti, (-6, -5, 8, 19)), 'palec': (lambda: predlokti('palec'), (-6, -5, 10, 19)), 'hasak': (hasak, (-8, -6, 5, 25)), 'zvon': (zvon, (-11, -10, 11, 39)),
 'pivo': (pivo, (-9, -16, 13, 6)), 'kafe': (kafe, (-7, -11, 11, 5)), 'paska': (paska, (-8, -5, 8, 11)), 'kachna': (kachna, (-14, -16, 15, 8)), 'kbelik': (kbelik, (-18, -30, 18, 16)), 'kybl_hlava': (kybl_hlava, (-18, -16, 18, 30)),
}
for e in EYES:
    for m in MOUTH: R[f'hlava_{e}_{m}'] = ((lambda e=e, m=m: head(e, m)), (-14, -17, 17, 18))

if __name__ == '__main__':
    for n in A.NAMES or R:
        for k in ([n] if n in R else [q for q in R if q.startswith(n)]):
            R[k][0](); shot(k, *R[k][1]); print('HOTOVO', k, flush=True)
