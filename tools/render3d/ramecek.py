"""Potrubní rámeček přehledu: rovné kusy, rohy, šroubení, hlavní přívod s ventilem, sprcha. python3 ramecek.py VYSTUP
8 px = 1 dp, trubka 12 dp. Svítí jen okolí (nekonečně daleko), takže odlesky na sebe u všech dílů přesně navazují."""
import sys, os, math
OUT = sys.argv[1]
import numpy as np, bpy
from mathutils import Vector
import assets as A
from assets import P, lathe, cyl, tube, torus, mat, X, Z
from PIL import Image, ImageFilter
R = 48; Yv = Vector((0, -1, 0)); ONLY = sys.argv[2:]
CH = lambda: mat('chrom', (.80, .85, .92), rough=.13)
ST = lambda: mat('ocel', (.55, .60, .68), rough=.24)
BR = lambda: mat('mosaz', (.88, .58, .20), rough=.17)
CU = lambda: mat('med', (.90, .42, .24), rough=.19)
RD = lambda: mat('lak', (.66, .012, .010), metal=0, rough=.20, **{'Coat Weight': 1.0, 'Coat Roughness': .04})
def env():
    w, h = 1024, 512; u, v = np.meshgrid((np.arange(w) + .5) / w, (np.arange(h) + .5) / h); al = -(u - .5) * 2 * np.pi; th = (v - .5) * np.pi
    x, y, z = np.cos(al) * np.cos(th), np.sin(al) * np.cos(th), np.sin(th); az = np.degrees(np.arctan2(x, -y)); el = np.degrees(th)      # 0 = směrem k divákovi
    s = lambda a, b, t: np.clip((t - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((t - a) / (b - a), 0, 1)); bx = lambda t, a, b, f: s(a - f, a + f, t) * (1 - s(b - f, b + f, t))
    c = np.zeros((h, w, 3)); stops = [(-90, (.09, .15, .26)), (-35, (.035, .075, .15)), (-6, (.010, .020, .045)), (4, (.016, .032, .07)), (18, (.10, .18, .30)), (55, (.26, .38, .56)), (90, (.55, .68, .88))]
    for k in range(3): c[..., k] = np.interp(el, [q[0] for q in stops], [q[1][k] for q in stops])
    c += (bx(az, -92, -48, 7) * bx(el, -40, 62, 14))[..., None] * np.array((2.5, 2.6, 2.75)) + (bx(el, 50, 72, 5) * bx(az, -100, 100, 25))[..., None] * np.array((2.3, 2.45, 2.65)) + (bx(az, 62, 78, 4) * bx(el, -45, 55, 12))[..., None] * np.array((.55, .85, 1.35)) + (bx(el, -62, -50, 4) * bx(az, -90, 90, 20))[..., None] * np.array((.16, .30, .55))
    im = bpy.data.images.new('env', w, h, float_buffer=True); im.pixels.foreach_set(np.dstack([c, np.ones((h, w))]).astype(np.float32).ravel())
    n, l = bpy.context.scene.world.node_tree.nodes, bpy.context.scene.world.node_tree.links; n.clear(); t = n.new('ShaderNodeTexEnvironment'); t.image = im; b = n.new('ShaderNodeBackground'); o = n.new('ShaderNodeOutputWorld'); l.new(t.outputs[0], b.inputs[0]); l.new(b.outputs[0], o.inputs[0])
def start(w, h):
    A.OUT = OUT; A.reset(w, h, 1, True, 128)
    for o in list(bpy.data.objects):
        if o.type == 'LIGHT': bpy.data.objects.remove(o)
    env()
def collar(c, ax, L, r, m, lip=6):
    """hladká objímka se zesílenými okraji, střed c, osa ax"""
    lathe([(0, r + lip), (7, r + lip), (9, r), (L - 9, r), (L - 7, r + lip), (L, r + lip)], c - Vector(ax) * L / 200, ax, m, bevel=2)
def nut(c, ax, L, r, m): lathe([(0, r * .94), (4, r), (L - 4, r), (L, r * .94)], c - Vector(ax) * L / 200, ax, m, seg=6, bevel=3, rot=math.pi / 6)
def rovna_h(): start(240, 240); cyl(P(-300, 120), P(540, 120), R, CH())
def rovna_v(): start(240, 240); cyl(P(120, -300), P(120, 540), R, CH())
def roh(sx, sy):
    """roh; střed křížení os 80 px od vnějších okrajů, ramena 480 px"""
    start(480, 480); q = lambda x, y: P(80 + x if sx > 0 else 400 - x, 80 + y if sy > 0 else 400 - y); r = 118
    pts = [q(640, 0), q(400, 0)] + [q(r - r * math.sin(a), r - r * math.cos(a)) for a in [i * math.pi / 2 / 40 for i in range(41)]] + [q(0, 400), q(0, 640)]
    tube(pts, R, CH()); m = BR()
    for c, ax in ((q(r + 34, 0), X), (q(0, r + 34), Z)): collar(c, ax, 44, R + 9, m)
def spojka(ax):
    start(240, 240); m = BR(); c = P(120, 120); (cyl(P(-300, 120), P(540, 120), R, CH()) if ax is X else cyl(P(120, -300), P(120, 540), R, CH()))
    collar(c, ax, 104, R + 8, m, 7); nut(c, ax, 46, R + 24, m)
def privod():
    start(480, 368); c = P(240, 208); ch, br, cu = CH(), BR(), CU(); cyl(P(-300, 208), P(780, 208), R, ch)
    lathe([(0, 52), (14, 74), (60, 84), (106, 84), (152, 74), (166, 52)], c - X * .83, X, br, bevel=4)
    for s in (-1, 1): nut(c + X * s * 1.02, X, 42, R + 24, br); collar(c + X * s * 1.52, X, 34, R + 7, br, 5)
    cyl(P(240, 260), P(240, 700), 66, cu); nut(P(240, 300), Z, 40, 92, br); lathe([(0, 74), (4, 80), (16, 80), (20, 74)], P(240, 352), Z, br, bevel=2)
    lathe([(0, 62), (30, 58), (44, 40), (96, 34)], c + Yv * .6, Yv, br, bevel=3)
def kolo():
    start(320, 320); c = P(160, 160); m = RD(); torus(c, 124, 18, m, tilt=math.pi / 2)
    for k in range(5):
        a = k * 2 * math.pi / 5 + .3; d = lambda q, t: c + Vector((math.sin(a + t) * q / 100, -.10 * (1 - q / 124), math.cos(a + t) * q / 100)); tube([d(18 + 106 * i / 16, .35 * math.sin(i / 16 * math.pi)) for i in range(17)], 9.5, m)
    lathe([(0, 36), (16, 36), (24, 28)], c, Yv, m, bevel=3); lathe([(0, 17), (12, 17)], c + Yv * .24, Yv, BR(), seg=6, bevel=2)
def sprcha():
    start(720, 832); ch, br = CH(), BR(); x = 360; cyl(P(-300, 80), P(1100, 80), R, ch); collar(P(x, 80), X, 128, R + 9, br); nut(P(x, 80), X, 50, R + 24, br)
    lathe([(0, 46), (20, 58), (44, 58), (52, 44)], P(x, 118), -Z, br, bevel=3); cyl(P(x, 160), P(x, 470), 34, ch); collar(P(x, 300), Z, 30, 38, br, 5)
    lathe([(48 * math.sin(a) + 48, max(48 * math.cos(a), 1)) for a in [(-.5 + i / 24) * math.pi for i in range(25)]], P(x, 452), -Z, br); nut(P(x, 560), Z, 30, 52, br)
    prof = [(0, 46), (18, 50)] + [(18 + 92 * q, 50 + 186 * q ** 2.1) for q in [i / 24 for i in range(1, 25)]] + [(114, 243), (138, 246), (146, 240)]
    lathe(prof, P(x, 646 - 74), -Z, ch, seg=128, bevel=2); lathe([(0, 226), (6, 224)], P(x, 717), -Z, ST())
    d = mat('trysky', (.02, .06, .11), metal=0, rough=.35)
    for i in range(9): cyl(P(x + (i - 4) * 54, 718, 60), P(x + (i - 4) * 54, 733, 60), 8, d, 2)
def widget():
    """malá sprcha na widget: trubka z pravého okraje, koleno, růžice; 80 x 30 dp"""
    start(640, 240); ch, br = CH(), BR(); x = 640 - 54 * 8; y = 50; r = 26; q = 54
    tube([P(900, y), P(x + 200, y)] + [P(x + q - q * math.sin(a), y + q - q * math.cos(a)) for a in [i * math.pi / 2 / 24 for i in range(25)]] + [P(x, 150)], r, ch)
    collar(P(x + 86, y), X, 26, r + 6, br, 4); collar(P(560, y), X, 26, r + 6, br, 4); nut(P(560, y), X, 0.1, 1, br); nut(P(x, 136), Z, 20, 40, br)
    lathe([(0, 34)] + [(8 + 40 * k, 38 + 130 * k ** 2.1) for k in [i / 20 for i in range(21)]] + [(54, 176), (68, 178), (74, 172)], P(x, 144), -Z, ch, seg=128, bevel=2); lathe([(0, 162), (4, 160)], P(x, 217), -Z, ST())
    d = mat('trysky', (.02, .06, .11), metal=0, rough=.35)
    for i in range(9): cyl(P(x + (i - 4) * 39, 218, 40), P(x + (i - 4) * 39, 227, 40), 6, d, 2)
L = {'f_rovna_h': (rovna_h, (112, 0, 128, 240)), 'f_rovna_v': (rovna_v, (0, 112, 240, 128)), 'f_roh_tl': (lambda: roh(1, 1), (0, 0, 320, 320)), 'f_roh_tr': (lambda: roh(-1, 1), (160, 0, 480, 320)), 'f_roh_bl': (lambda: roh(1, -1), (0, 160, 320, 480)), 'f_roh_br': (lambda: roh(-1, -1), (160, 160, 480, 480)),
     'f_spojka_h': (lambda: spojka(X), (40, 0, 200, 240)), 'f_spojka_v': (lambda: spojka(Z), (0, 40, 240, 200)), 'f_privod': (privod, (0, 0, 480, 368)), 'f_kolo': (kolo, (0, 0, 320, 320)), 'f_sprcha': (sprcha, (0, 0, 720, 832)), 'f_widget': (widget, (0, 0, 640, 240))}
if __name__ == '__main__':
    D = os.path.dirname(os.path.abspath(__file__)) + '/../../app/src/main/res/drawable-nodpi/'
    for n, (f, box) in L.items():
        if ONLY and n not in ONLY: continue
        f(); A.render(n); im = Image.open(f'{OUT}/{n}.png').convert('RGBA')
        if n != 'f_kolo':       # stín na zeď, stejný posun u všech dílů; okraje prodloužené, aby na sebe navazoval
            a = im.getchannel('A'); w, h = im.size; e = 60; q = Image.fromarray(np.pad(np.array(a), e, mode='edge')); m = Image.new('L', q.size); m.paste(q.point(lambda v: int(v * .55)), (7, 13)); m = Image.fromarray(np.pad(np.array(m)[13:, 7:], ((13, 0), (7, 0)), mode='edge')).filter(ImageFilter.GaussianBlur(10)).crop((e, e, e + w, e + h)); s = Image.new('RGBA', im.size, (0, 4, 14, 0)); s.putalpha(m); im = Image.alpha_composite(s, im)
        im = im.crop(box); im.save(D + n + '.webp', quality=92, method=6, alpha_quality=96); print(n, im.size, os.path.getsize(D + n + '.webp') // 1024, 'kB', flush=True)
