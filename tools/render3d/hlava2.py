"""Portrét Kutila."""
import sys, os, math, time
sys.argv = [sys.argv[0]] + sys.argv[1:]
import numpy as np, bpy
from mathutils import Vector
import sdf as D
from sdf import G, ell, box, cap, path, smin, smax, ss, noise, mesh, surface, hair

def new_mat(name, **kw):
    m = bpy.data.materials.new(name)
    if hasattr(m, 'use_nodes'): m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    for k, v in kw.items():
        k = k.replace('_', ' '); b.inputs[k].default_value = (*v, 1) if isinstance(v, tuple) and len(v) == 3 and 'Radius' not in k else v
    return m
def bump(m, scale, strength, detail=4, kind='ShaderNodeTexNoise', dist=.01):
    n, l = m.node_tree.nodes, m.node_tree.links; b = next(x for x in n if x.type == 'BSDF_PRINCIPLED'); t = n.new(kind); l.new(n.new('ShaderNodeTexCoord').outputs['Object'], t.inputs['Vector']); t.inputs['Scale'].default_value = scale
    if 'Detail' in t.inputs: t.inputs['Detail'].default_value = detail
    u = n.new('ShaderNodeBump'); u.inputs['Strength'].default_value = strength; u.inputs['Distance'].default_value = dist; l.new(t.outputs[0], u.inputs['Height']); l.new(u.outputs[0], b.inputs['Normal']); return m
def vcol(m):
    n, l = m.node_tree.nodes, m.node_tree.links; b = next(x for x in n if x.type == 'BSDF_PRINCIPLED'); a = n.new('ShaderNodeVertexColor'); a.layer_name = 'col'; l.new(a.outputs[0], b.inputs['Base Color']); return m
def hairmat(name, mel, red=.45, rough=.32, coat=0):
    m = bpy.data.materials.new(name)
    if hasattr(m, 'use_nodes'): m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links; n.clear(); o = n.new('ShaderNodeOutputMaterial'); h = n.new('ShaderNodeBsdfHairPrincipled'); h.parametrization = 'MELANIN'
    h.inputs['Melanin'].default_value = mel; h.inputs['Melanin Redness'].default_value = red; h.inputs['Roughness'].default_value = rough; h.inputs['Radial Roughness'].default_value = .4; h.inputs['Random Color'].default_value = .35; h.inputs['Random Roughness'].default_value = .2
    l.new(h.outputs[0], o.inputs[0]); return m

def light(loc, size, power, col, at=(0, 0, 0)):
    d = bpy.data.lights.new('a', 'AREA'); d.shape = 'RECTANGLE'; d.size, d.size_y = size; d.energy = power; d.color = col
    o = bpy.data.objects.new('a', d); o.location = loc; o.rotation_euler = (Vector(at) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); bpy.context.scene.collection.objects.link(o); return o

def setup(samples=96):
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; s.render.engine = 'CYCLES'; s.cycles.samples = samples; s.cycles.use_denoising = True; s.cycles.max_bounces = 8
    s.render.film_transparent = True; s.view_settings.view_transform = 'AgX'; s.view_settings.look = 'AgX - Medium High Contrast'; s.render.image_settings.color_mode = 'RGBA'; s.view_settings.exposure = -.42
    w = bpy.data.worlds.new('w'); s.world = w
    if hasattr(w, 'use_nodes'): w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (.20, .30, .48, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .50
    light((-5, -8, 6), (4.5, 4.5), 1350, (1, .90, .78)); light((6, -4, 1.5), (3, 5), 420, (.55, .74, 1)); light((5, 6, 5), (2.5, 5), 1500, (.62, .82, 1)); light((-6, 5, 3), (2, 5), 520, (1, .72, .48))

def shot(path_, x0, z0, x1, z1, px, yaw=0):
    s = bpy.context.scene; c = bpy.data.cameras.new('c'); c.type = 'ORTHO'; w, h = x1 - x0, z1 - z0; c.ortho_scale = max(w, h); o = bpy.data.objects.new('c', c); o.location = ((x0 + x1) / 2, -20, (z0 + z1) / 2); o.rotation_euler = (math.pi / 2, 0, 0)
    s.collection.objects.link(o); s.camera = o; s.render.resolution_x, s.render.resolution_y = round(w * px), round(h * px); s.render.filepath = path_; bpy.ops.render.render(write_still=True)

def turn(deg, tilt=0):
    e = bpy.data.objects.new('root', None); bpy.context.scene.collection.objects.link(e)
    for o in list(bpy.data.objects):
        if o.type in ('MESH', 'CURVES', 'CURVE') and o.parent is None: o.parent = e
    e.rotation_euler = (math.radians(tilt), 0, math.radians(deg)); return e

EX, EY, EZ, ER = .335, -.735, .10, .245
def face_sdf(g, smile=1.7, grin=0.0):
    ax = np.abs(g.X)
    class M: pass
    s = M(); s.X, s.Y, s.Z = ax, g.Y, g.Z            # souměrně
    d = smin(ell(g, (0, .06, .24), (.90, .97, .94)), ell(g, (0, -.10, -.36), (.72, .76, .66)), .38)
    d = smin(d, ell(g, (0, -.58, -.80), (.30, .24, .20)), .22)
    d = smin(d, ell(s, (.45, -.58, -.20 + .035 * smile), (.27, .25, .23)), .20)
    d = smax(d, -ell(s, (.36, -1.02, .12), (.27, .24, .19), (0, 0, .2)), .18)         # oční důlky
    d = smin(d, ell(s, (.30, -.80, .40), (.27, .13, .07), (0, .10, .25)), .12)        # nadočnicový oblouk
    n = smin(cap(g, (0, -.84, .22), (0, -1.02, -.05), .085, .115), ell(g, (0, -1.075, -.10), (.150, .150, .130)), .10)
    n = smin(n, ell(s, (.115, -.965, -.135), (.085, .10, .078)), .06); d = smin(d, n, .10)
    d = smax(d, -ell(s, (.062, -1.03, -.225), (.038, .055, .035)), .03)
    ear = smin(ell(s, (.93, .10, .06), (.075, .20, .27), (.12, .10, -.35)), ell(s, (.90, .06, -.17), (.07, .12, .12)), .08); ear = smax(ear, -ell(s, (1.0, .06, .07), (.055, .115, .17), (.12, .10, -.35)), .05); d = smin(d, ear, .07)
    d = smin(d, cap(g, (0, .12, -.55), (0, .10, -.72), .44, .40), .20)
    # víčka
    e = np.sqrt((ax - EX) ** 2 + (g.Y - EY) ** 2 + (g.Z - EZ) ** 2)
    return d, e
def lids(g, d, up, lo, sq=0.0):
    """víčka jako skořepina kolem oka; up/lo = výška horní/dolní hrany v násobku poloměru"""
    ax = np.abs(g.X); x = (ax - EX) / ER; z = (g.Z - EZ) / ER; e = np.sqrt((ax - EX) ** 2 + (g.Y - EY) ** 2 + (g.Z - EZ) ** 2)
    zu = up - .62 * (x - .05) ** 2 * max(up - lo, .25) * 1.08; zl = lo + .50 * (x - .02) ** 2 * max(up - lo, .25) * 1.08
    hole = np.maximum(z - zu, zl - z) * ER * .8                      # <0 uvnitř štěrbiny
    shell = e - (ER + .034); d = smin(d, shell, .055); front = g.Y - (EY - .07)
    return smax(d, -np.maximum(hole, np.maximum(front, e - ER * 1.5)), .022)

def curve3(pts, r, m, cyc=False):
    c = bpy.data.curves.new('t', 'CURVE'); c.dimensions = '3D'; c.bevel_depth = 1; c.bevel_resolution = 6; c.use_fill_caps = True; s = c.splines.new('POLY'); s.points.add(len(pts) - 1); s.use_cyclic_u = cyc
    for p, v, q in zip(s.points, pts, r if hasattr(r, '__len__') else [r] * len(pts)): p.co = (*v, 1); p.radius = q
    s.use_smooth = True; c.materials.append(m); o = bpy.data.objects.new('t', c); bpy.context.scene.collection.objects.link(o); return o
def sph(c, r, m, sc=(1, 1, 1)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, radius=r, location=c); o = bpy.context.object; o.scale = sc
    for p in o.data.polygons: p.use_smooth = True
    o.data.materials.append(m); return o

def head(h=.014, up=.62, lo=-.60, gaze=(.18, -1, -.02), brow=0.0, browin=0.0, mouth='smile', hat=True, nh=1.0, wink=False):
    rng = np.random.default_rng(5); g = G((-1.15, -1.35, -1.55), (1.15, 1.2, 1.35), h)
    base, _ = face_sdf(g, 1.8 if mouth != 'sad' else .0); ax = np.abs(g.X)
    # ústa
    if mouth == 'grin':
        mz = -.47 + .30 * ax ** 2 - 0; d = smax(base, -smax(smax(ell(g, (0, -.80, -.49), (.32, .30, .20)), (g.Z - (-.425 + .42 * ax ** 2)), .03), ax - .31, .05), .035)
        d = smin(d, path(g, [(x, -.835 + .62 * x * x, -.675 + 1.45 * x * x) for x in np.linspace(-.27, .27, 13)], [.034 + .022 * math.cos(x * 2.0) for x in np.linspace(-.27, .27, 13)]), .035)
    else:
        k = {'smile': .95, 'calm': .22, 'sad': -.55}[mouth]; xs = np.linspace(-.25, .25, 13); z0 = -.50
        line = path(g, [(x, -.90 + .55 * x * x, z0 + k * x * x) for x in xs], [.022] * 13); d = smax(base, -line, .035)
        d = smin(d, path(g, [(x * .8, -.850 + .60 * x * x, z0 - .068 + k * .7 * x * x) for x in xs], [.052 * math.cos(x * 4.2) + .006 for x in xs]), .05)
    if wink: d0 = lids(g, d, up, lo); d1 = lids(g, d, -.20, -.24); d = np.where(g.X < 0, d0, d1)
    else: d = lids(g, d, up, lo)
    def skincol(x, y, z):
        a = np.abs(x); c = np.array([.80, .42, .27]); r = np.zeros((len(x), 3)) + c
        red = .75 * np.exp(-((a - .47) ** 2 + (y + .72) ** 2 + (z + .20) ** 2) / .045) + .8 * np.exp(-(x ** 2 + (y + 1.12) ** 2 + (z + .10) ** 2) / .025) + .7 * ss(.86, .98, a) + .55 * np.exp(-((a - EX) ** 2 + (z - EZ) ** 2) / .05) * (y < -.6)
        lip = np.exp(-((z + .57) / .055) ** 2) * (a < .24) * (y < -.75)
        r = r * (1 - np.clip(red, 0, 1)[:, None] * np.array([.05, .34, .36])); return r * (1 - .9 * lip[:, None] * np.array([.12, .42, .38]))
    skin = vcol(new_mat('skin', Roughness=.44, Subsurface_Weight=.35, Subsurface_Scale=.06, Coat_Weight=.12, Coat_Roughness=.28)); next(b for b in skin.node_tree.nodes if b.type == 'BSDF_PRINCIPLED').inputs['Subsurface Radius'].default_value = (1, .32, .16); bump(skin, 17, .10, 5, dist=.008)
    mesh(g, d, skin, 'face', skincol)
    if mouth == 'grin':
        t = new_mat('teeth', Base_Color=(.86, .82, .75), Roughness=.16, Subsurface_Weight=.2, Coat_Weight=.6); tg = G((-.35, -1.0, -.75), (.35, -.4, -.3), .008); q = np.abs(tg.X)
        td = smax(smax(ell(tg, (0, -.62, -.46), (.33, .245, .30)), -(ell(tg, (0, -.62, -.46), (.28, .195, .26))), .02), np.maximum(tg.Z - (-.40 + .4 * q ** 2), (-.515 + .5 * q ** 2) - tg.Z), .015)
        gaps = np.min([np.abs(q - x) for x in (0, .085, .155, .215)], 0); td = td + .010 * np.exp(-(gaps / .008) ** 2); mesh(tg, td, t, 'teeth')
        sph((0, -.62, -.62), .17, new_mat('tongue', Base_Color=(.55, .12, .11), Roughness=.35, Subsurface_Weight=.3), (1, 1, .45)); sph((0, -.42, -.52), .27, new_mat('dark', Base_Color=(.06, .008, .008), Roughness=.7), (1, .9, .8))
    # oči
    G_ = Vector(gaze).normalized(); white = new_mat('white', Base_Color=(.90, .88, .85), Roughness=.25, Subsurface_Weight=.15, Subsurface_Scale=.02); pup = new_mat('pup', Base_Color=(.002, .002, .003), Roughness=.2)
    cor = new_mat('cornea', Base_Color=(1, 1, 1), Roughness=.0, Transmission_Weight=1.0, IOR=1.36); lash = new_mat('lash', Base_Color=(.018, .010, .008), Roughness=.6)
    for s in (-1, 1):
        c = Vector((s * EX, EY, EZ)); eg = G(tuple(c - Vector((.27,) * 3)), tuple(c + Vector((.27,) * 3)), .0075); e = np.sqrt((eg.X - c.x) ** 2 + (eg.Y - c.y) ** 2 + (eg.Z - c.z) ** 2)
        along = ((eg.X - c.x) * G_.x + (eg.Y - c.y) * G_.y + (eg.Z - c.z) * G_.z); ra = np.sqrt(np.maximum(e ** 2 - along ** 2, 0)); ir = ER * .60
        ed = smin(e - ER, np.sqrt((eg.X - c.x - G_.x * .075) ** 2 + (eg.Y - c.y - G_.y * .075) ** 2 + (eg.Z - c.z - G_.z * .075) ** 2) - ER * .76, .04)
        def col(x, y, z, c=c):
            q = np.stack([x - c.x, y - c.y, z - c.z], 1); al = q @ np.array(G_); r = np.sqrt(np.maximum((q ** 2).sum(1) - al ** 2, 0)) / ir; up_ = Vector((0, 0, 1)); an = np.arctan2(q[:, 2] - al * G_.z, q[:, 0] - al * G_.x); f = al > 0
            w = np.array([.90, .875, .845]); st = .5 + .5 * np.sin(an * 34 + 3 * np.sin(an * 7)) * np.sin(an * 13 + 1); iris = np.array([.045, .135, .19]) * (.55 + 1.05 * ss(.95, .42, r))[:, None] * (.75 + .5 * st)[:, None]; iris = iris + np.array([.42, .24, .05]) * (np.exp(-((r - .52) / .10) ** 2) * .6)[:, None]
            iris = iris * (1 + .9 * np.clip(-(q[:, 2] - al * G_.z) / ir, 0, 1))[:, None]; iris = iris * ss(1.0, .86, r)[:, None]; k = (ss(1.03, .97, r) * f)[:, None]; pu = (ss(.54, .50, r) * f)[:, None]; return (w * (1 - k) + iris * k) * (1 - pu) + .002 * pu
        em = vcol(new_mat('eye', Roughness=.4, Coat_Weight=1.0, Coat_Roughness=.015, Coat_IOR=1.45)); mesh(eg, ed, em, 'eye', col)
        # tmavá linka řas po hraně horního víčka
        pts, ra_ = [], []
        if wink and s > 0: up, lo = -.20, -.24
        for x in np.linspace(-.86, .90, 30):
            z = up - .62 * (x - .05) ** 2 * max(up - lo, .25) * 1.08; q = Vector((s * x * ER, -math.sqrt(max(1.17 - x * x - z * z, .02)) * ER, z * ER)); pts.append(c + q + Vector((0, 0, .004))); ra_.append(.0125 * (1 - .55 * abs(x) ** 3))
        curve3(pts, ra_, lash)
    # --- vousy, knír, obočí: tisíce chloupků podél povrchu
    hm = hairmat('beard', .50, .62, .30); hm2 = hairmat('beard2', .16, .25, .34)
    def grow(P, N, L, dirf, lift, k=7, curl=.0, clump=0.0):
        pts = [P]; p = P.copy(); step = L / (k - 1)
        for i in range(1, k):
            dv = dirf(p); dv = dv - (dv * N).sum(1)[:, None] * N; dv /= np.linalg.norm(dv, axis=1)[:, None] + 1e-6; t = i / (k - 1); v = dv + N * (lift * (1 - t) ** 1.2 + .02)[:, None]; v /= np.linalg.norm(v, axis=1)[:, None]; p = p + v * step[:, None]; pts.append(p)
        P_ = np.stack(pts, 1); P_ += (rng.normal(0, 1, (len(P), 1, 3)) * np.linspace(0, 1, k)[None, :, None] ** 2) * .022
        if clump: 
            cs = P_[rng.choice(len(P_), max(1, len(P_) // 45))]; from scipy.spatial import cKDTree as T; i = T(cs[:, 0]).query(P_[:, 0])[1]; w = (np.linspace(0, 1, k) ** 1.5 * clump)[None, :, None]; P_ = P_ * (1 - w) + (cs[i] + (P_ - P_[:, :1]) * .0 + (P_[:, :1] - cs[i][:, :1]) * .35) * w
        return P_
    def beard(p, n):
        a = np.abs(p[:, 0]); x, y, z = a, p[:, 1], p[:, 2]; line = np.where(y > -.55, -.02 - .22 * ss(.25, -.55, y), -.40 + .75 * np.clip(x - .36, -1, 1)); keepm = (z < line + rng.normal(0, .018, len(p))) & (z > -1.08) & (y < .30) & (x > -1)
        mouthz = (x < .27 - .5 * np.clip(-.56 - z, 0, 1)) & (z > (-.70 if mouth == 'grin' else -.635)) & (y < -.6); side = (y > .16) & (z > .0); throat = (z < -.93) & (y > -.45); return keepm & ~mouthz & ~side & ~throat
    P, N = surface(g, base, int(150000 * nh), rng, beard); L = (.115 + .16 * ss(-.45, -.95, P[:, 2]) + .05 * ss(-.4, -.8, P[:, 1])) * rng.uniform(.7, 1.15, len(P))
    df = lambda p: np.stack([-p[:, 0] * .25, .25 + .0 * p[:, 1], -np.ones(len(p))], 1) if True else None
    H = grow(P, N, L, df, np.full(len(P), .75), clump=.35); i = rng.random(len(H)) < .84; hair(H[i], hm, .0042); hair(H[~i], hm2, .0042)
    def must(p, n): x, z, y = np.abs(p[:, 0]), p[:, 2], p[:, 1]; return (z < -.275 - .20 * x ** 1.3) & (z > -.425 - .35 * x ** 1.2) & (x < .36) & (x > .008) & (y < -.6)
    P, N = surface(g, base, int(620000 * nh), rng, must); sx = np.sign(P[:, 0]); a = np.abs(P[:, 0]); L = (.17 + .10 * ss(0, .25, a)) * rng.uniform(.75, 1.1, len(P))
    dm = lambda p: np.stack([np.sign(p[:, 0]) * (.75 + 1.4 * np.abs(p[:, 0])), np.zeros(len(p)), -.72 + 1.0 * np.abs(p[:, 0])], 1)
    H = grow(P, N, L, dm, np.full(len(P), 1.15), clump=.45); i = rng.random(len(H)) < .84; hair(H[i], hm, .0044); hair(H[~i], hm2, .0044)
    def brows(p, n): x, z = np.abs(p[:, 0]), p[:, 2]; c = .400 + brow + .10 * np.sin((x - .10) * 5.2) + browin * ss(.35, .10, x); w = .048 * ss(.085, .15, x) * ss(.60, .40, x) + .008; return (np.abs(z - c) < w) & (x > .10) & (x < .60) & (p[:, 1] < -.55)
    P, N = surface(g, base, int(700000 * nh), rng, brows); L = .095 * rng.uniform(.7, 1.2, len(P)); H = grow(P, N, L, lambda p: np.stack([np.sign(p[:, 0]) * 1.0, np.zeros(len(p)), .42 - 1.7 * np.clip(np.abs(p[:, 0]) - .15, 0, 1)], 1), np.full(len(P), .55), k=5); hair(H, hm, .0045)
    # vlasy na spáncích a vzadu
    def side(p, n): x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]; earz = (y > -.12) & (y < .30) & (z < .36) & (x > .84); top = (z > .62) if hat is True else (z > 9); return (((y > -.42 - .25 * (z > .45)) & (z > -.02 - .55 * ss(.2, .6, y))) | (z > .80 - .25 * ss(-.4, -.8, y) * 0)) & ~earz & ~top & (y > -.86)
    P, N = surface(g, base, int(120000 * nh), rng, side); T_ = P[:, 2] > .6; L = np.where(T_, .20, .16) * rng.uniform(.7, 1.15, len(P)); H = grow(P, N, L, (lambda p: np.stack([p[:, 0] * .2, .8 + 0 * p[:, 2], -.75 + 1.0 * ss(.15, 1.1, p[:, 2])], 1)) if hat is False else (lambda p: np.stack([p[:, 0] * .2, np.where(p[:, 2] > .55, .9, .75), np.where(p[:, 2] > .55, .25, -.75)], 1)), np.where(T_, .30, .35), clump=.4); i = rng.random(len(H)) < .84; hair(H[i], hm, .0045); hair(H[~i], hm2, .0045)
    if hat == 'shadow':      # čepice jen vrhá stín, kreslí se zvlášť
        n0 = set(bpy.data.objects); beanie(h * 1.6)
        for o in set(bpy.data.objects) - n0: o.visible_camera = False
    elif hat: beanie(h)

def beanie(h=.014):
    g = G((-1.25, -1.35, .15), (1.25, 1.35, 1.8), h * .85); tl = -.17; X, Y, Z = rot_x(g, tl)
    an = np.arctan2(X, -Y); rib = np.abs(np.sin(an * 34)) ** .7
    q = G.__new__(G); q.X, q.Y, q.Z = X, Y, Z
    dome = ell(q, (0, .10, .46), (.965, 1.03, 1.02)); inner = ell(q, (0, .10, .44), (.905, .97, .94)); flop = noise(X * 2.2 + 5, Y * 2.2, Z * 2.2) - .5
    dome = dome - .055 * ss(.8, 1.4, Z) * flop * 2 - .026 * rib * ss(1.46, 1.1, Z) + .012; d = smax(smax(dome, -inner, .02), .42 - Z, .03)
    r = np.sqrt((X / 1.00) ** 2 + ((Y - .10) / 1.065) ** 2); cuff = np.sqrt(np.maximum(np.abs(r - 1.0) - .030, 0) ** 2 + np.maximum(np.abs(Z - .56) - .135, 0) ** 2) - .042 - .024 * rib; cuff = cuff + .012 * np.sin(an * 3 + 1) * ss(.45, .7, Z); d = np.minimum(d, cuff)
    m = new_mat('wool', Base_Color=(.88, .17, .008), Roughness=.85, Sheen_Weight=.12, Sheen_Roughness=.4); bump(m, 38, .45, 6, dist=.012); mesh(g, d, m, 'beanie')
    # koženka se štítkem
    lt = new_mat('patch', Base_Color=(.20, .085, .035), Roughness=.42, Coat_Weight=.15); bump(lt, 60, .25); a = .30; c = (1.165 * math.sin(a), .10 - 1.225 * math.cos(a), .565); pg = G((-.1, -1.4, .4), (.85, -.7, 1.15), .008); PX, PY, PZ = rot_x(pg, tl); pq = G.__new__(G); pq.X, pq.Y, pq.Z = PX, PY, PZ
    pr = np.sqrt((PX / 1.00) ** 2 + ((PY - .10) / 1.065) ** 2); pa = np.arctan2(PX / 1.00, -(PY - .1) / 1.065); u = (pa - a) * 1.11; w = PZ - .565; pl = np.sqrt(np.maximum(np.abs(u) - .115, 0) ** 2 + np.maximum(np.abs(w) - .075, 0) ** 2) - .03
    dr = np.minimum(np.sqrt(u ** 2 + (w + .022) ** 2) - .046, np.maximum(np.abs(u) * .86 + (w - .068) * .5, -(w + .01))); pd = smax(pl, np.abs(pr - 1.092) * 1.1 - .016, .012) + .012 * ss(.006, -.006, dr); mesh(pg, pd, lt, 'patch')
def rot_x(g, a):
    k, s = math.cos(a), math.sin(a); Y, Z = g.Y - .1, g.Z - .45; return g.X, k * Y + s * Z + .1, -s * Y + k * Z + .45

if __name__ == '__main__':
    t0 = time.time(); q = sys.argv[2] if len(sys.argv) > 2 else 'draft'; setup(48 if q == 'draft' else 160)
    kw = eval('dict(' + (sys.argv[3] if len(sys.argv) > 3 else '') + ')'); yaw = kw.pop('yaw', 32); head(h=.018 if q == 'draft' else .010, nh=.6 if q == 'draft' else 1, **kw); turn(yaw); print('model', time.time() - t0)
    shot(sys.argv[1], -1.45, -1.45, 1.45, 1.75, 260 if q == 'draft' else 420); print('hotovo', time.time() - t0)
