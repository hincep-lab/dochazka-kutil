"""Rekvizity Kutilových scének ve 3D. python3 rekvizity.py VYSTUP [název…] [--draft]; počátek = kotva scénky na podlaze (u, y dolů)."""
import math, random, bpy
from mathutils import Vector
import assets as A
from assets import mat, lathe, tube, torus, CHROME, STEEL, BRASS, COPPER
from kutil import scene, shot, V, S, ell, cap, blob, box, keep, turn, bake, link, cloth, LEATHER, RUBBER, ORANGE, DENIM

PORC = lambda: mat('porcelan', (.80, .83, .86), metal=0, rough=.10, **{'Coat Weight': 1.0, 'Coat Roughness': .03})
WOOD = lambda c=(.20, .085, .032): mat('drevo', c, metal=0, rough=.38, bump=.25, scale=14, **{'Coat Weight': .35, 'Coat Roughness': .2})
BLACK = lambda: mat('cerna', (.010, .011, .014), metal=0, rough=.32)
WHITE = lambda: mat('lak', (.70, .74, .78), metal=0, rough=.24, **{'Coat Weight': .4})

def tilt(deg): e = turn(0); e.rotation_euler = (math.radians(deg), 0, 0); return e

def lofted(sections, m, seg=72):
    """těleso z vodorovných řezů: (z, polovina šířky, polovina hloubky, exponent)"""
    vs, fs = [], []
    for z, a, b, n in sections:
        for i in range(seg):
            t = 2 * math.pi * i / seg; c, s = math.cos(t), math.sin(t)
            vs.append(V(a * math.copysign(abs(c) ** (2 / n), c), b * math.copysign(abs(s) ** (2 / n), s), z))
    k = len(sections)
    for j in range(k - 1):
        for i in range(seg): fs.append((j * seg + i, j * seg + (i + 1) % seg, (j + 1) * seg + (i + 1) % seg, (j + 1) * seg + i))
    fs += [tuple(reversed(range(seg))), tuple((k - 1) * seg + i for i in range(seg))]
    me = bpy.data.meshes.new('lo'); me.from_pydata(vs, [], fs); o = link(bpy.data.objects.new('lo', me)); o.data.materials.append(m)
    for p in me.polygons: p.use_smooth = True
    e = o.modifiers.new('e', 'EDGE_SPLIT'); e.split_angle = math.radians(38); return o

def vana():
    scene(); p = PORC(); g = BRASS()
    lofted([(12, 41, 14, 2.6), (14, 48, 19, 2.6), (20, 57, 24, 2.7), (32, 66, 28, 2.8), (46, 71.5, 30, 2.8), (58, 74, 31, 2.8), (61, 75.5, 32, 2.8)], p)
    tube([V(76 * math.copysign(abs(math.cos(t)) ** (2 / 2.8), math.cos(t)), 32.5 * math.copysign(abs(math.sin(t)) ** (2 / 2.8), math.sin(t)), 62) for t in [i * 2 * math.pi / 160 for i in range(160)]], 24, p, True)
    for x in (-50, 50):
        for y in (-13, 13):
            s = 1 if x > 0 else -1; blob([cap((x, y, 15), (x + s * 5, y - 2, 9), 4.5, 3.4), cap((x + s * 5, y - 2, 9), (x + s * 3, y - 3, 3), 3.2, 2.4), ell((x + s * 4.5, y - 4, 2), (4.2, 3.6, 2))], g, .5, 3)
    rnd = random.Random(3); fo = mat('pena', (.86, .90, .95), metal=0, rough=.35, **{'Subsurface Weight': .4, 'Coat Weight': .5})
    P = [ell((rnd.uniform(-62, 62), rnd.uniform(-20, 20), 62 + rnd.uniform(0, 4)), [rnd.uniform(4, 8.5)] * 3) for _ in range(46)] + [ell((0, 0, 60), (68, 26, 4))]
    blob(P, fo, .8, 1)
    for _ in range(60): ell((rnd.uniform(-66, 66), rnd.uniform(-27, 0), 65 + rnd.uniform(0, 5)), [rnd.uniform(1.0, 2.6)] * 3).data.materials.append(fo)
    c = CHROME(); tube([V(63, 14, 60), V(63, 14, 122)] + [V(63 - 9 * (1 - math.cos(a)), 14 - 6 * math.sin(a), 122 + 9 * math.sin(a)) for a in [i * math.pi / 2 / 10 for i in range(1, 11)]] + [V(52, 8, 131)], 15, c)
    lathe([(0, 12), (20, 24), (36, 88), (44, 92), (48, 88)], V(51, 7.6, 131.5), (-.12, -.15, -1), c, bevel=2)
    lathe([(0, 30), (5, 30), (8, 18)], V(63, 14, 64), (0, 0, 1), c, bevel=1.5); box((63, 11, 76), (9, 4, 4), 1.2, c); torus(V(63, 8, 76), 26, 6, c, 1.5)
    tilt(4)

def drez_zad(sifon=True):
    scene(); w = WHITE(); c = CHROME()
    box((0, 14, 32), (100, 1.5, 64), 0, mat('vnitrek', (.030, .045, .070), metal=0, rough=.7)); box((0, 0, 1.5), (100, 28, 3), .3, w)
    box((0, 0, 68), (113, 34, 5.5), 1.2, mat('deska', (.36, .20, .10), metal=0, rough=.35, bump=.25, scale=9, **{'Coat Weight': .5}))
    lathe([(0, 300), (6, 305), (12, 300)], V(0, 0, 70), (0, 0, 1), STEEL(), bevel=2)
    x = 8; tube([V(x, 6, 70), V(x, 6, 92)] + [V(x - 8 + 8 * math.cos(a), 6 - 5 * math.sin(a / 2), 92 + 9 * math.sin(a)) for a in [i * math.pi / 20 for i in range(1, 21)]] + [V(x - 16, .8, 86)], 19, c)
    lathe([(0, 38), (4, 40), (22, 36), (26, 24)], V(x, 6, 70.6), (0, 0, 1), c, bevel=2); tube([V(x + 1, 6, 76), V(x + 9, 3, 80)], 10, c); lathe([(0, 23), (8, 23)], V(x - 16, .8, 87), (0, 0, -1), c, bevel=2)
    if sifon:
        tube([V(-4, 0, 66), V(-4, 0, 45)] + [V(6 - 10 * math.cos(a), 0, 45 - 11 * math.sin(a)) for a in [i * math.pi / 20 for i in range(1, 21)]] + [V(16, 0, 50), V(18, 1, 52), V(44, 10, 52)], 26, mat('plast', (.66, .69, .72), metal=0, rough=.3))
        for q in ((-4, 0, 58), (-4, 0, 47), (16, 0, 47)): lathe([(0, 37), (40, 37)], V(*q), (0, 0, -1), mat('m', (.52, .55, .58), metal=0, rough=.35), bevel=2, seg=10)
        ell((6, 0, 33.5), (4.6, 4.2, 3.4)).data.materials.append(mat('m2', (.52, .55, .58), metal=0, rough=.35))
def drez_pred(open_):
    scene(); w = WHITE(); h = STEEL()
    for x in (-48.5, 48.5): box((x, -13.5, 32.5), (4, 2, 64), .4, w)
    box((0, -13.2, 3), (94, 2, 6), .4, w); box((0, -13.2, 62.8), (94, 2, 3), .4, w)
    if open_:
        for s in (-1, 1): box((s * 61, -20, 33), (24, 1.6, 57), .5, w, (0, 0, s * .45)); box((s * 61, -21, 33), (15.5, 1.6, 47), .8, w, (0, 0, s * .45)); tube([V(s * 68, -25.5, 38), V(s * 68, -25.5, 30)], 7, h)
    else:
        for s in (-1, 1): box((s * 23.6, -15.5, 33.8), (46, 2, 55), .5, w); box((s * 23.6, -16.4, 33.8), (36, 1.4, 45), .9, w); tube([V(s * 4.2, -18.8, 42), V(s * 4.2, -18.8, 31)], 8, h)

def zachod():
    scene(); p = PORC()
    box((17, 0, 58), (25, 26, 35), 3.4, p); box((17, 0, 77), (28.5, 29, 4.4), 1.6, p); lathe([(0, 26), (8, 26), (12, 20)], V(17, -4, 79), (0, 0, 1), CHROME(), bevel=2)
    lofted([(0, 13, 12, 2.4), (3, 12.4, 11.4, 2.4), (12, 10, 9.4, 2.2), (20, 12, 11, 2.1), (30, 17, 15, 2.1), (38, 19.5, 17, 2.1), (40, 20, 17.2, 2.1)], p).location = V(-8, 0, 0)
    tube([V(-10 + 18.4 * math.cos(a), 15.6 * math.sin(a), 41.4) for a in [i * math.pi / 40 for i in range(80)]], 26, mat('sedatko', (.84, .86, .88), metal=0, rough=.2, **{'Coat Weight': .6}), True)
    lathe([(0, 158), (2, 158)], V(-10, 0, 40.4), (0, 0, 1), mat('voda', (.02, .10, .17), metal=0, rough=.04, **{'Coat Weight': 1.0}), bevel=.5)
    o = ell((3.6, 0, 58), (2.0, 15.5, 18), (0, .14, 0)); o.data.materials.append(PORC())
    tilt(13)

def kreslo_zad():
    scene(); l = LEATHER()
    blob([box((-32, 0, 44), (15, 46, 74), 6, None, (0, -.12, 0))], l, .8, 5)
    blob([box((-23.5, 0, 50), (10, 36, 42), 4.5, None, (0, -.12, 0))], l, .7, 4); blob([box((-26.5, 0, 77), (12, 36, 13), 5, None, (0, -.12, 0))], l, .7, 4)
    for y in (-9, 0, 9):
        for z in (42, 56): lathe([(0, 8), (5, 5)], V(-18.2 - (z - 50) * .12, y, z), (1, 0, .1), BRASS(), bevel=.5)
    turn(-24)
def kreslo_pred():
    scene(); l = LEATHER(); w = WOOD()
    blob([box((-8, 0, 12), (64, 40, 12), 3)], l, .8, 4); blob([box((-4, 0, 22), (56, 34, 11), 4.5)], l, .7, 5)
    blob([cap((-34, -23, 27), (18, -23, 27), 6, 6), box((-8, -23, 15), (58, 8, 20), 3)], l, .7, 5)
    lathe([(0, 54), (6, 52), (10, 44)], V(23.6, -23, 27), (1, 0, 0), l, bevel=2)
    for k in range(9): a = k * 2 * math.pi / 9; ell((24.4, -23 + 4.3 * math.cos(a), 27 + 4.3 * math.sin(a)), (.45, .45, .45)).data.materials.append(BRASS())
    for x in (-34, 18): lathe([(0, 18), (50, 28)], V(x, -20, 0), (0, 0, 1), w, bevel=1)
def tv():
    scene(); w = WOOD((.15, .062, .024)); b = BLACK()
    box((0, 0, 21), (80, 26, 33), 1.4, w); box((0, 0, 38.4), (84, 29, 2.8), .8, w)
    for s in (-1, 1): box((s * 19.6, -13.2, 21), (36.5, 1.6, 27), .7, w); lathe([(0, 9), (10, 12), (14, 9)], V(s * 5, -14, 22), (0, -1, 0), BRASS(), bevel=1)
    for x in (-34, 34): lathe([(0, 13), (50, 22)], V(x, -8, 0), (0, 0, 1), w, bevel=1)
    box((0, 0, 41), (30, 14, 1.6), .5, b); box((0, 2, 44), (7, 4, 8), .6, b); box((0, 0, 68), (84, 3.4, 53), 1.6, b); box((0, -1.4, 68.6), (77, 1.6, 46), .3, mat('panel', (.004, .005, .007), metal=0, rough=.08))
def stafle():
    scene(); a = mat('hlinik', (.66, .69, .73), rough=.28, bump=.12, scale=40); r = RUBBER()
    for s in (-1, 1):
        d = V(s * 5, 0, 76) - V(s * 18, 0, 2); o = box((s * 11.5, 0, 39), (3.0, 4.6, 75), .5, a, (0, math.atan2(d.x, d.z), 0)); box((s * 18, 0, 1.6), (4.4, 6, 3.4), .7, r)
        box((s * 9.5, 12, 39), (2.2, 3, 75), .4, a, (.12, math.atan2(d.x, d.z), 0))
    for i in range(1, 4):
        half = 18 - 14 * (20 * i / 78); box((0, -.6, 20 * i), (half * 2 - 1, 8, 2.0), .4, a); box((0, -4.8, 20 * i), (half * 2 - 2, .6, 1.2), .1, r)
    box((0, 0, 78), (18, 11, 4.4), 1.3, mat('orpl', (.80, .19, .01), metal=0, rough=.35)); tilt(7)
def ventil(k):
    scene(); b = BRASS(); r = mat('lak', (.60, .012, .010), metal=0, rough=.22, **{'Coat Weight': 1.0, 'Coat Roughness': .04})
    lathe([(0, 78), (3, 82), (30, 82), (36, 62), (104, 62), (110, 82), (137, 82), (140, 78)], V(-7, 0, 0), (1, 0, 0), b, seg=8, bevel=2); ell((0, 0, 0), (6.8, 7.2, 7.6)).data.materials.append(b)
    lathe([(0, 46), (30, 40), (34, 24), (80, 20)], V(0, 0, 5), (0, 0, 1), b, bevel=1.5); lathe([(0, 14), (60, 14)], V(0, 0, 12), (0, 0, 1), STEEL())
    c = V(0, 0, 19); torus(c, 112, 18, r)
    for i in range(3): a = i * 2 * math.pi / 3 + k * math.pi / 9; tube([c, c + Vector((1.1 * math.cos(a), 1.1 * math.sin(a), 0))], 11, r)
    lathe([(0, 32), (18, 30), (24, 18)], V(0, 0, 18), (0, 0, 1), r, bevel=2); tilt(16)
def kufrik():
    scene(); r = mat('plech', (.48, .018, .012), metal=0, rough=.28, bump=.08, scale=9, **{'Coat Weight': .8, 'Coat Roughness': .1}); s = STEEL()
    box((0, 0, 6.6), (34, 17, 12.6), 1.2, r); box((0, 0, 15), (34.8, 17.8, 5.4), 1.6, r); tube([V(-8, 0, 17.4), V(-7, 0, 21.4), V(7, 0, 21.4), V(8, 0, 17.4)], 11, s)
    for x in (-10, 10): box((x, -9.4, 12.6), (4, 1.2, 5.6), .4, s)
    for x in (-16, 16):
        for z in (2, 11): lathe([(0, 7), (4, 5)], V(x, -8.6, z), (0, -1, 0), s, bevel=.5)
    turn(8)
def lahev():
    scene(); lathe([(0, 30), (3, 33), (110, 33), (135, 24), (150, 13), (185, 12), (187, 14), (195, 14)], V(0, 0, 0), (0, 0, 1), mat('sklo', (.16, .055, .010), metal=0, rough=.06, **{'Coat Weight': 1.0, 'Transmission Weight': .3}), bevel=1)
    lathe([(0, 33.6), (46, 33.6)], V(0, 0, 4), (0, 0, 1), mat('eti', (.70, .58, .34), metal=0, rough=.6)); lathe([(0, 34), (6, 34)], V(0, 0, 6), (0, 0, 1), mat('pr', (.42, .03, .02), metal=0, rough=.5))
def stroj():
    scene(); d = mat('ram', (.030, .036, .046), metal=.2, rough=.4); s = STEEL()
    for y in (-9, 9):
        for x in (-18, 18): tube([V(x, y, 1), V(0, y, 26)], 17, d)
        tube([V(-18, y, 2), V(18, y, 2)], 15, d)
    box((-23, 0, 27), (15, 14, 13), 2, mat('motor', (.06, .085, .12), metal=0, rough=.35)); 
    for k in range(4): box((-23 - 5 + k * 3.3, -7.2, 27), (1.4, .8, 8), .2, d)
    tube([V(-16, 6, 26), V(-14, 7, 42), V(-24, 7, 47)], 14, d); lathe([(0, 175), (6, 182), (110, 182), (116, 175)], V(0, 6, 26), (0, -1, 0), mat('buben', (.46, .018, .012), metal=0, rough=.25, **{'Coat Weight': .9}), bevel=2)
    lathe([(0, 40), (70, 30), (90, 22)], V(14, 0, 32), (1, 0, .25), s, bevel=1)
def buben():
    scene(); r = mat('lak', (.52, .020, .013), metal=0, rough=.25, **{'Coat Weight': .9}); s = STEEL()
    lathe([(0, 168), (10, 172), (14, 160), (6, 150), (6, 40), (16, 34)], V(0, 0, 0), (0, -1, 0), r, bevel=1.5)
    for k in range(6): a = k * math.pi / 3; box((9.6 * math.cos(a), -1.0, 9.6 * math.sin(a)), (9.5, 1.4, 2.6), .6, r, (0, -a, 0))
    lathe([(0, 32), (20, 30), (24, 20)], V(0, 0, 0), (0, -1, 0), s, bevel=1.5)
def odpad():
    scene(); z = mat('zinek', (.52, .57, .62), rough=.32, bump=.15, scale=9); lathe([(0, 92), (180, 92), (182, 104), (212, 104), (216, 98), (216, 88), (190, 86)], V(0, 0, 0), (0, 0, 1), z, bevel=2)
    lathe([(0, 87), (2, 87)], V(0, 0, 20.6), (0, 0, 1), mat('d', (.006, .010, .016), metal=0, rough=.8)); tilt(13)

R = {
 'vana': (vana, (-84, -142, 84, 3)), 'drez_zad': (drez_zad, (-58, -106, 58, 2)), 'drez_bez': (lambda: drez_zad(False), (-58, -106, 58, 2)), 'drez_otevreny': (lambda: drez_pred(True), (-78, -66, 78, 3)), 'drez_zavreny': (lambda: drez_pred(False), (-52, -66, 52, 3)),
 'zachod': (zachod, (-34, -86, 36, 5)), 'kreslo_zad': (kreslo_zad, (-50, -92, -8, 0)), 'kreslo_pred': (kreslo_pred, (-46, -36, 32, 3)), 'tv': (tv, (-45, -98, 45, 2)), 'stafle': (stafle, (-24, -86, 24, 5)),
 **{'ventil%d' % i: ((lambda i=i: ventil(i)), (-15, -28, 15, 11)) for i in range(6)},
 'kufrik': (kufrik, (-22, -25, 22, 2)), 'lahev': (lahev, (-5, -21, 5, 1)), 'stroj': (stroj, (-34, -50, 26, 2)), 'buben': (buben, (-18, -18, 18, 18)), 'odpad': (odpad, (-12, -27, 12, 3)),
}
if __name__ == '__main__':
    for n in A.NAMES or R:
        for k in ([n] if n in R else [q for q in R if q.startswith(n)]): R[k][0](); shot(k, *R[k][1]); print('HOTOVO', k, flush=True)
