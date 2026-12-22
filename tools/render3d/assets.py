"""3D grafika aplikace (Blender Cycles, `pip install bpy`): kohoutek, trubky, spojka, vpusť, obklad, ikona.

python3 tools/render3d/assets.py VYSTUP [název…] [--draft]
Rozměry a přípojná místa obrázků odpovídají konstantám v ui/Water.kt.
"""
import bpy, sys, math, os, random
from mathutils import Vector

OUT = sys.argv[1] if len(sys.argv) > 1 else '.'
NAMES = [a for a in sys.argv[2:] if not a.startswith('--')]
DRAFT = '--draft' in sys.argv
W = H = 0

def reset(w, h, scale=1.0, transparent=True, samples=160):
    global W, H
    W, H = w, h
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    s.cycles.device = 'CPU'
    s.cycles.samples = 24 if DRAFT else samples
    s.cycles.use_denoising = True
    s.cycles.max_bounces = 10
    s.cycles.transparent_max_bounces = 16
    s.cycles.sample_clamp_indirect = 6
    s.render.film_transparent = transparent
    s.cycles.film_transparent_glass = transparent
    k = scale * (0.5 if DRAFT else 1)
    s.render.resolution_x, s.render.resolution_y = round(w * k), round(h * k)
    s.view_settings.view_transform = 'AgX'
    s.view_settings.look = 'AgX - Medium High Contrast'
    s.render.image_settings.file_format = 'PNG'
    s.render.image_settings.color_mode = 'RGBA' if transparent else 'RGB'
    cam = bpy.data.cameras.new('c'); cam.type = 'ORTHO'; cam.ortho_scale = max(w, h) / 100
    o = bpy.data.objects.new('c', cam); o.location = (0, -20, 0); o.rotation_euler = (math.pi / 2, 0, 0)
    s.collection.objects.link(o); s.camera = o
    studio()

def studio(warm=False):
    """Tmavě modré studio: světlý strop, ostrý horizont, chladný odraz zdola a dva svislé softboxy."""
    for o in list(bpy.data.objects):
        if o.type == 'LIGHT': bpy.data.objects.remove(o)
    w = bpy.data.worlds.new('w'); bpy.context.scene.world = w
    if hasattr(w, 'use_nodes'): w.use_nodes = True
    n, l = w.node_tree.nodes, w.node_tree.links
    n.clear()
    out = n.new('ShaderNodeOutputWorld'); bg = n.new('ShaderNodeBackground')
    tc = n.new('ShaderNodeTexCoord'); sp = n.new('ShaderNodeSeparateXYZ'); mr = n.new('ShaderNodeMapRange'); r = n.new('ShaderNodeValToRGB')
    mr.inputs['From Min'].default_value = -1
    l.new(tc.outputs['Generated'], sp.inputs[0]); l.new(sp.outputs['Z'], mr.inputs['Value']); l.new(mr.outputs[0], r.inputs[0])
    l.new(r.outputs[0], bg.inputs[0]); l.new(bg.outputs[0], out.inputs[0])
    e = r.color_ramp.elements
    e[0].position = 0; e[0].color = (.10, .16, .27, 1)
    e[1].position = 1; e[1].color = (1.0, 1.05, 1.15, 1)
    for p, c in ((.30, (.05, .10, .20, 1)), (.47, (.008, .016, .035, 1)), (.53, (.02, .04, .08, 1)), (.60, (.20, .32, .50, 1)), (.78, (.42, .55, .75, 1))):
        k = e.new(p); k.color = c
    if warm:  # mosaz a měď: neutrální až teplé odrazy, jinak by zezelenaly
        for k in e: g = sum(k.color[:3]) / 3; k.color = (g * 1.10, g * 1.0, g * .88, 1)
    bg.inputs[1].default_value = 1.0
    area((-9, -9, 5), (4, 9), 900, (1, .97, .92)); area((10, -5, 3), (2.5, 9), 700, (.75, .87, 1)); area((0, -7, 11), (12, 3), 900, (1, 1, 1))

def area(loc, size, power, color, at=(0, 0, 0)):
    d = bpy.data.lights.new('a', 'AREA'); d.shape = 'RECTANGLE'; d.size, d.size_y = size; d.energy = power; d.color = color
    o = bpy.data.objects.new('a', d); o.location = loc
    o.rotation_euler = (Vector(at) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    bpy.context.scene.collection.objects.link(o); return o

def mat(name, color, metal=1.0, rough=.12, bump=0.0, scale=40, **kw):
    m = bpy.data.materials.new(name)
    if hasattr(m, 'use_nodes'): m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    b = next(x for x in n if x.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = (*color, 1); b.inputs['Metallic'].default_value = metal; b.inputs['Roughness'].default_value = rough
    for k, v in kw.items(): b.inputs[k].default_value = v
    if bump:
        t = n.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value = scale; t.inputs['Detail'].default_value = 6
        u = n.new('ShaderNodeBump'); u.inputs['Strength'].default_value = bump; u.inputs['Distance'].default_value = .02
        l.new(t.outputs[0], u.inputs['Height']); l.new(u.outputs[0], b.inputs['Normal'])
    return m

CHROME = lambda: mat('chrom', (.80, .84, .90), rough=.09)
STEEL = lambda: mat('nerez', (.62, .67, .74), rough=.22)
BRASS = lambda: mat('mosaz', (.86, .58, .22), rough=.16)
COPPER = lambda: mat('med', (.90, .42, .24), rough=.17)
RED = lambda: mat('lak', (.62, .012, .010), metal=0, rough=.22, **{'Coat Weight': 1.0, 'Coat Roughness': .04})
DARK = lambda: mat('tma', (.004, .006, .010), metal=0, rough=.6)

def P(x, y, d=0.0):
    """pixel obrázku -> svět; d = směrem k divákovi"""
    return Vector(((x - W / 2) / 100, -d / 100, (H / 2 - y) / 100))

def finish(o, m, bevel=0.0, smooth=True, seg=4):
    o.data.materials.append(m)
    if bevel:
        b = o.modifiers.new('b', 'BEVEL'); b.width = bevel / 100; b.segments = seg; b.limit_method = 'ANGLE'; b.angle_limit = math.radians(40)
    if smooth:
        for p in o.data.polygons: p.use_smooth = True
        e = o.modifiers.new('n', 'EDGE_SPLIT'); e.split_angle = math.radians(32)
    return o

def lathe(profile, a, axis, m, seg=96, bevel=0.0, rot=0.0):
    """rotační těleso: profil [(vzdálenost po ose, poloměr)] v px od bodu a ve směru axis"""
    verts, faces = [], []
    q = Vector((0, 0, 1)).rotation_difference(Vector(axis).normalized())
    for z, r in profile:
        for i in range(seg):
            t = 2 * math.pi * i / seg + rot
            verts.append(q @ Vector((r / 100 * math.cos(t), r / 100 * math.sin(t), z / 100)) + a)
    k = len(profile)
    for j in range(k - 1):
        for i in range(seg):
            faces.append((j * seg + i, j * seg + (i + 1) % seg, (j + 1) * seg + (i + 1) % seg, (j + 1) * seg + i))
    faces.append(tuple(reversed(range(seg)))); faces.append(tuple((k - 1) * seg + i for i in range(seg)))
    me = bpy.data.meshes.new('l'); me.from_pydata(verts, [], faces); me.update()
    o = bpy.data.objects.new('l', me); bpy.context.scene.collection.objects.link(o)
    return finish(o, m, bevel)

def cyl(a, b, r, m, bevel=0.0, seg=96):
    L = (b - a).length * 100
    return lathe([(0, r), (L, r)], a, b - a, m, seg, bevel)

def tube(points, r, m, closed=False):
    c = bpy.data.curves.new('t', 'CURVE'); c.dimensions = '3D'; c.bevel_depth = r / 100; c.bevel_resolution = 16; c.use_fill_caps = True
    s = c.splines.new('POLY'); s.points.add(len(points) - 1); s.use_cyclic_u = closed
    for p, v in zip(s.points, points): p.co = (*v, 1)
    s.use_smooth = True
    o = bpy.data.objects.new('t', c); bpy.context.scene.collection.objects.link(o); c.materials.append(m); return o

def torus(center, R, r, m, tilt=0.0, seg=128, sq=1.0):
    pts = []
    for i in range(seg):
        t = 2 * math.pi * i / seg
        v = Vector((R / 100 * math.cos(t), R / 100 * math.sin(t), 0)); v.rotate(__import__('mathutils').Euler((tilt, 0, 0)))
        pts.append(center + v)
    return tube(pts, r, m, True)

X, Z = Vector((1, 0, 0)), Vector((0, 0, 1))

def render(name):
    s = bpy.context.scene; s.render.filepath = os.path.join(OUT, name + '.png'); bpy.ops.render.render(write_still=True)

# ---------------------------------------------------------------------------------------------
def kohoutek():
    reset(740, 430, 1.35)
    c, r = CHROME(), RED()
    y, R = 205, 31
    pts = [P(-30, y), P(300, y), P(540, y)] + [P(540 + 90 * math.sin(a), 295 - 90 * math.cos(a)) for a in [i / 40 * math.pi / 2 for i in range(1, 41)]] + [P(630, 330)]
    tube(pts, R, c)
    # rozeta u zdi, matice, tělo ventilu
    lathe([(0, 66), (6, 66), (16, 58), (24, 40), (30, 36)], P(74, y), X, c, bevel=2)
    lathe([(0, 38), (4, 42), (30, 42), (34, 38)], P(196, y), X, c, seg=6, bevel=3)
    lathe([(0, 32), (10, 40), (26, 47), (60, 50), (94, 47), (110, 40), (120, 32)], P(275, y), X, c, bevel=2)
    lathe([(0, 36), (4, 39), (14, 39), (18, 36)], P(432, y), X, c, bevel=2)
    # vršek ventilu a červené kolo
    lathe([(0, 34), (52, 34), (56, 30)], P(335, y), Z, c, bevel=3)
    lathe([(0, 40), (22, 40)], P(335, 152), Z, c, seg=6, bevel=4)
    lathe([(0, 24), (18, 22), (22, 10), (60, 9)], P(335, 132), Z, c, bevel=2)
    top = P(335, 72); tilt = math.radians(17)
    torus(top, 84, 12, r, tilt)
    from mathutils import Euler
    for k in range(5):
        a = 2 * math.pi * k / 5 + .35
        v = Vector((.84 * math.cos(a), .84 * math.sin(a), 0)); v.rotate(Euler((tilt, 0, 0)))
        tube([top, top + v], 7, r)
    lathe([(0, 22), (12, 22), (18, 16)], P(335, 80), Z, r, bevel=3)
    lathe([(0, 12), (6, 11), (9, 6)], P(335, 62), Z, BRASS(), bevel=1.5)
    # perlátor
    lathe([(0, 34), (4, 39), (32, 39), (36, 35)], P(630, 358), Z, c, bevel=2)
    lathe([(0, 30), (2, 30)], P(630, 359.5), Z, DARK())
    render('g_kohoutek')

def trubka(name, factory, w=1079, h=260, x0=51, x1=1027):
    reset(w, h, 1.0); m = factory(); y = h / 2
    if factory is COPPER: studio(True)
    cyl(P(x0 + 10, y), P(x1 - 10, y), 66, m)
    for x, d in ((x0, 1), (x1, -1)): lathe([(0, 78), (5, 86), (36, 86), (44, 80), (50, 68)], P(x, y), X * d, m, bevel=3)
    render(name)

def spojka():
    reset(608, 360, 1.0)
    b = BRASS(); y = 180; studio(True)
    cyl(P(60, y), P(548, y), 84, b)
    for x in (57, 470): lathe([(0, 92), (6, 100), (74, 100), (80, 92)], P(x, y), X, b, bevel=4)
    lathe([(0, 112), (8, 126), (212, 126), (220, 120)], P(194, y), X, b, seg=6, bevel=8, rot=math.pi / 6)
    render('g_spojka')

def sklo():
    reset(1072, 280, 1.0)
    y, c = 140, CHROME()
    g = mat('sklo', (.93, .97, 1), metal=0, rough=.0, **{'Transmission Weight': 1.0, 'IOR': 1.25})
    a, bb = P(100, y), P(972, y); L = 872
    lathe([(0, 66), (L, 66)], a, X, g)
    lathe([(0, 58), (L, 58)], a, X, g)
    for x, d in ((74, 1), (997, -1)): lathe([(0, 80), (5, 90), (44, 90), (50, 76)], P(x, y), X * d, c, bevel=3)
    render('g_trubka_pruhledna')

def vpust():
    from mathutils import Euler
    reset(528, 440, 1.0)
    s = STEEL(); tilt = math.asin(.80)
    root = bpy.data.objects.new('r', None); bpy.context.scene.collection.objects.link(root)
    O = Vector((0, 0, 0)); obs = []
    obs.append(lathe([(-14, 214), (-6, 219), (4, 214), (9, 200), (8, 178), (0, 172), (-12, 172)], O, Z, s, bevel=1.5, seg=160))
    obs[-1].data.polygons  # prstenec: střed zakrývá tmavá šachta
    obs.append(lathe([(8.5, 176), (9, 176)], O, Z, DARK(), seg=128))
    for R in (150, 116, 82, 48): obs.append(torus(Vector((0, 0, .10)), R, 9, s))
    for k in range(12):
        a = math.pi * 2 * k / 12
        d = Vector((math.cos(a), math.sin(a), 0))
        obs.append(tube([d * .20 + Z * .10, d * 1.78 + Z * .10], 7, s))
    obs.append(lathe([(6, 30), (18, 30), (22, 24)], O, Z, s, bevel=2))
    for k in (0, 1): obs.append(lathe([(6, 11), (14, 10), (17, 6)], Vector((1.93 * (1 if k else -1), 0, 0)), Z, BRASS(), bevel=1))
    for o in obs: o.parent = root
    root.rotation_euler = (math.pi / 2 - (math.pi / 2 - tilt), 0, 0)
    render('g_odtokova_mrizka')

def obklad():
    """Moderní velkoformátový obklad: saténové desky, vlasová spára, měkké světlo shora, jen pár kapek."""
    reset(1080, 2340, 1.0, transparent=False, samples=128)
    for o in list(bpy.data.objects):
        if o.type == 'LIGHT': bpy.data.objects.remove(o)
    bpy.context.scene.world.node_tree.nodes['Background'].inputs[1].default_value = .07
    area((-1.5, -10, 17), (12, 6), 2500, (.62, .82, 1), (0, 0, 8))
    for o in (area((10, -9, 0), (5, 20), 420, (.35, .60, 1), (0, 0, 0)), area((-9, -12, -6), (10, 14), 620, (.30, .52, 1), (0, 0, -5))): o.visible_glossy = False
    area((-4.5, -5, 13.5), (.5, .5), 170, (1, 1, 1), (0, 0, 0))
    rnd = random.Random(11); m = []
    for i in range(3):      # desky s jemnou kresbou kamene
        q = mat('d%d' % i, (.012, .040, .100), metal=0, rough=.34, bump=.05, scale=.9, **{'Coat Weight': .25, 'Coat Roughness': .22}); n, l = q.node_tree.nodes, q.node_tree.links; b = next(x for x in n if x.type == 'BSDF_PRINCIPLED')
        t = n.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value = .55; t.inputs['Detail'].default_value = 9; t.inputs['Distortion'].default_value = 1.6; c = n.new('ShaderNodeTexCoord'); mp = n.new('ShaderNodeMapping'); mp.inputs['Location'].default_value = (i * 7.3, 0, i * 3.1); l.new(c.outputs['Object'], mp.inputs[0]); l.new(mp.outputs[0], t.inputs['Vector'])
        r = n.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position = .30; r.color_ramp.elements[0].color = (.007, .026, .070, 1); r.color_ramp.elements[1].position = .72; r.color_ramp.elements[1].color = (.018, .062, .150, 1); l.new(t.outputs[0], r.inputs[0]); l.new(r.outputs[0], b.inputs['Base Color']); m.append(q)
    grout = mat('spara', (.006, .018, .045), metal=0, rough=.9)
    bpy.ops.mesh.primitive_plane_add(size=60, location=(0, .11, 0), rotation=(math.pi / 2, 0, 0)); bpy.context.object.data.materials.append(grout)
    w, h = 540, 1020
    for i in range(2):
        for j in range(-1, 4):
            c = P(i * w + w / 2, j * h + h / 2 - (170 if i == 0 else 680))
            bpy.ops.mesh.primitive_cube_add(size=1, location=c, rotation=(rnd.uniform(-.004, .004), 0, rnd.uniform(-.004, .004)))
            o = bpy.context.object; o.scale = ((w - 2.4) / 100, .22, (h - 2.4) / 100); bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
            finish(o, m[rnd.randrange(3)], bevel=2.2, seg=4)
    g = mat('kapka', (.60, .78, 1), metal=0, rough=.02, **{'Transmission Weight': .92, 'IOR': 1.36, 'Coat Weight': 1.0})
    for k in range(34):
        r = rnd.choice((3, 3, 4, 4, 5, 6, 8)) / 100
        p = P(rnd.uniform(0, 1080), rnd.uniform(0, 2340), 11)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=1, location=p); o = bpy.context.object
        o.scale = (r, r * .5, r * rnd.uniform(1.0, 1.3)); finish(o, g)
    render('bg_wet')

def ikona():
    """Popředí adaptivní ikony (108 dp, bezpečná oblast 66 dp): kapka s ciferníkem."""
    reset(432, 432, 1.0)
    x, y, R = 216, 240, 98
    prof = []
    for i in range(0, 61):               # kapka: dole koule, nahoře plynulá špička
        a = math.pi * i / 60
        z = -math.cos(a); r = math.sin(a) * (1 if z < 0 else (1 - .42 * z ** 1.3))
        prof.append(((z * R if z < 0 else z * R * 1.62), max(r * R, .15)))
    bpy.context.scene.world.node_tree.nodes['Background'].inputs[1].default_value = .22  # sytější barva kapky
    blue = mat('voda', (.03, .33, .95), metal=0, rough=.06, **{'Coat Weight': 1.0, 'Coat Roughness': .02})
    lathe(prof, P(x, y), Z, blue, seg=128)
    white = mat('bila', (.92, .95, 1), metal=0, rough=.25); f = Vector((0, -1, 0))
    lathe([(0, 66), (5, 66), (8, 61)], P(x, y, 100), f, CHROME(), bevel=1.5)
    lathe([(0, 56), (3, 56)], P(x, y, 106), f, white)
    ink = mat('ruc', (.008, .02, .06), metal=0, rough=.3); org = mat('or', (.95, .28, .01), metal=0, rough=.25)
    for k in range(12):
        a = k * math.pi / 6; q = 5 if k % 3 else 10
        u = Vector((math.sin(a), 0, math.cos(a)))
        tube([P(x, y, 110) + u * .49, P(x, y, 110) + u * (.49 - q / 100)], 2.2 if k % 3 else 3, ink)
    tube([P(x, y, 113), P(x, y - 40, 113)], 4, ink)
    a = math.radians(210); tube([P(x, y, 113), P(x + 29 * math.sin(a), y - 29 * math.cos(a), 113)], 4.8, ink)
    lathe([(0, 8), (4, 8), (6, 5)], P(x, y, 114), f, org, bevel=1)
    render('ikona')

ALL = dict(g_kohoutek=kohoutek, g_trubka_dlouha=lambda: trubka('g_trubka_dlouha', CHROME), g_litina=lambda: trubka('g_litina', COPPER, 1044, 280, 69, 974),
           g_spojka=spojka, g_trubka_pruhledna=sklo, g_odtokova_mrizka=vpust, bg_wet=obklad, ikona=ikona)
if __name__ == '__main__':
    for n in NAMES or ALL: ALL[n]()
