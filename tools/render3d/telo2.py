"""Tělo Kutila: košile, lacláče, opasek, ruce, boty. Jednotky u (z nahoru, přední strana -y); objekty se zmenšují na 0,1."""
import numpy as np, bpy, math
import sdf as D
from sdf import G, ell, box, cap, path, smin, smax, ss, noise, surface, hair
from hlava2 import light, new_mat, bump, vcol, hairmat
S = .1; Q = [1.0]
def grid(lo, hi, h=.24): return G(lo, hi, h * Q[0])
def put(o): o.scale = (S,) * 3; return o
def mesh(g, d, m, col=None): return put(D.mesh(g, d, m, 'telo', col))
def folds(x, y, z, a=1.0, seed=0.0):
    """záhyby látky: protažený hřebenový šum, 0..1"""
    w = noise(x * .10 + seed, y * .10, z * .10) * 5; r = 0
    for k, (sx, sz, q) in enumerate(((.085, .23, .62), (.17, .40, .38))): n = noise(x * sx + w * .35 + seed + 9 * k, y * sx, z * sz + w * .5); r = r + q * (1 - np.abs(2 * n - 1)) ** 2.2
    return r * a
def fabric(name, rough=.88, sheen=.25, sc=6.5, st=.35):
    m = vcol(new_mat(name, Roughness=rough, Sheen_Weight=sheen, Sheen_Roughness=.45)); return bump(m, sc, st, 3, dist=.012)
def plaid(u, v, f):
    """zeleno-krémová flanelová kostka; u, v v jednotkách u"""
    base = np.array([.036, .088, .064]); dark = np.array([.010, .024, .022]); cream = np.array([.50, .43, .29]); red = np.array([.30, .055, .02]); p = 6.4
    a, b = np.mod(u, p) / p, np.mod(v, p) / p; ba = ss(.0, .04, a) * ss(.50, .46, a); bb = ss(.0, .04, b) * ss(.50, .46, b)
    c = base * (1 - .5 * (ba + bb)[:, None]) + dark * (.5 * (ba + bb))[:, None]; la = np.exp(-((a - .75) / .035) ** 2); lb = np.exp(-((b - .75) / .035) ** 2)
    c = c * (1 - .62 * np.maximum(la, lb)[:, None]) + cream * .62 * np.maximum(la, lb)[:, None]; la = np.exp(-((a - .25) / .022) ** 2); lb = np.exp(-((b - .25) / .022) ** 2)
    c = c * (1 - .6 * np.maximum(la, lb)[:, None]) + red * .6 * np.maximum(la, lb)[:, None]; return c * (.72 + .55 * f)[:, None]
def denim(f, wear=0.0): c = np.array([.030, .060, .125]); hi = np.array([.115, .185, .300]); k = np.clip((f - .25) * 1.15 + wear, 0, 1)[:, None]; return c * (1 - k) + hi * k
STITCH = np.array([.72, .30, .06])
def leather(): m = vcol(new_mat('kuze', Roughness=.46, Coat_Weight=.18, Coat_Roughness=.35)); return bump(m, 2.6, .30, 6, dist=.02)
def leath(x, y, z, c=(.20, .082, .030)): n = noise(x * .7, y * .7, z * .7) * .6 + noise(x * 2.1, y * 2.1, z * 2.1) * .4; return np.array(c) * (.55 + .95 * n)[:, None]
def brass(): return new_mat('mosaz', Base_Color=(.80, .52, .20), Metallic=1.0, Roughness=.24)
def steel(): return new_mat('ocel', Base_Color=(.62, .65, .70), Metallic=1.0, Roughness=.26)

def torso_sdf(g):
    # vypnutý hrudník, rovná záda, ramena níž než krk
    d = smin(ell(g, (0, -1.6, 49.5), (10.6, 8.3, 9.6)), cap(g, (-7.6, -.9, 54.2), (7.6, -.9, 54.2), 4.5), 5)
    d = smin(d, ell(g, (0, -1.6, 40.5), (10.8, 9.0, 10.5)), 5); d = smin(d, ell(g, (0, -.4, 32), (10.4, 8.3, 7.5)), 5); d = smin(d, ell(g, (0, .6, 28.5), (9.6, 7.8, 6)), 3)
    return smin(d, cap(g, (0, -.6, 55), (0, -1.0, 63.5), 4.9, 4.5), 3)
def trup():
    g = grid((-17, -17, 20), (17, 13, 68)); b = torso_sdf(g); X, Y, Z = g.X, g.Y, g.Z; f = folds(X, Y, Z, seed=2)
    # košile
    sh = b - .9 * (f - .35) * ss(63, 58, Z); sh = smax(sh, 45 - Z - 6, .5); pl = np.maximum(np.abs(X) - 1.25, Y + 2); sh = np.minimum(sh, smax(b - .38, pl, .25))
    r = np.sqrt((X / 1.0) ** 2 + ((Y + .9) / 1.0) ** 2); an = np.arctan2(X, -(Y + .9)); hc = 61.0 + 1.2 * ss(.5, 2.4, np.abs(an)); col = np.maximum(np.abs(r - (5.3 + .8 * ss(63, 59, Z))) - .45, np.maximum(Z - hc, 56.5 - Z)); col = np.maximum(col, .32 - np.abs(an)) - .22
    wing = np.maximum(np.abs(b - 1.0) - .28, np.maximum(np.maximum(Z - 60.6, 54.4 + 1.1 * np.abs(np.abs(X) - 3.7) - Z), np.maximum(np.abs(np.abs(X) - 4.1) - 2.9, Y + 1.0))) - .18; sh = np.minimum(np.minimum(sh, col), wing)
    def c(x, y, z): a = np.arctan2(x, -y + 2.0); return plaid(a * 11.5 + 1.2, z, folds(x, y, z, seed=2))
    mesh(g, sh, fabric('flanel', sheen=.5), c)
    for z in (52.6, 57.2): 
        p, _ = hit(b, g, 0, z, .7); put(knob(p, .55, new_mat('knof', Base_Color=(.55, .47, .33), Roughness=.3)))
    # krk (hlava má jen bradu s vousem)
    sk = vcol(new_mat('krk', Roughness=.46, Subsurface_Weight=.3, Subsurface_Scale=.06)); mesh(g, smax(cap(g, (0, -.9, 55), (0, -1.2, 68), 4.35, 4.3), Z - 67.2, .3), bump(sk, 2.2, .1), lambda x, y, z: (.62 - .22 * ss(60, 65, z))[:, None] * np.array([.74, .37, .235]) * (.92 + .16 * noise(x, y, z))[:, None])
    # lacláče
    f2 = folds(X * 1.0, Y, Z * 1.25, seed=7) ; low = ss(44, 30, Z); o = b - .95 - 1.25 * (f2 - .30) * (.35 + .65 * low)
    top = 45.0 + 3.5 * ss(-3, 8, Y); bib = np.maximum(np.maximum(np.abs(X) - (7.9 + .22 * np.maximum(50 - Z, 0)), Z - 55.6), Y + 1.0); reg = smin(bib, Z - top, 3.0); ov = smax(o, reg, .35)
    strap = np.maximum(smax(b - 1.55, .35 - b, .2), np.maximum(np.abs(np.abs(X) - 6.1 - .26 * np.maximum(Z - 54.5, 0)) - 1.45, np.maximum(53.4 - Z + 20 * (Y > 4), Z - 60.6))) - .1; ov = np.minimum(ov, strap)
    px = np.maximum(np.abs(X) - 4.5, np.abs(Z - 49.6) - 3.6); px = np.maximum(px, -(Z - 46.6 - .5 * np.abs(X) * .4) - .8); poc = smax(smax(b - 1.75, px, .35), Y + 2, .2); ov = np.minimum(ov, poc)
    hem = smax(b - 1.45, np.abs(reg + .75) - .65, .35); ov = np.minimum(ov, np.maximum(hem, 42 - Z))
    def c2(x, y, z):
        q = np.clip(((np.stack([x, y, z], 1) - g.lo) / g.h).round().astype(int), 0, np.array(b.shape) - 1).T; F_ = f2[tuple(q)]; R_ = reg[tuple(q)]; P_ = px[tuple(q)]; co = denim(F_, .10 * (z > 45)); e = np.minimum(np.abs(R_ + 1.55), np.where(y < -2, np.abs(P_ + .75), 9)); s = np.abs(np.abs(np.abs(x) - 6.1 - .26 * np.maximum(z - 54.5, 0)) - 1.05) + 9 * (z < 56.2); e = np.minimum(e, s)
        k = (ss(.26, .12, e) * (np.mod(x * .9 + z * .9 + y * .6, 1.0) < .62))[:, None]; edge = ss(.4, 0, np.abs(R_))[:, None] * .4; co = co * (1 - edge) + np.array([.20, .28, .40]) * edge; return co * (1 - k) + STITCH * k
    mesh(g, ov, fabric('dzin', .82, .15, 9, .5), c2)
    br = brass(); st = steel()
    for s in (-1, 1): p, n = hit(b, g, s * 6.1, 54.2, 1.9); put(knob(p, 1.25, br)); put(knob(p + n * .5, .6, st))
    # opasek a brašna
    be = np.maximum(smax(b - 2.35, 1.2 - b, .25), np.abs(Z - 34.0) - 1.75) - .12; le = leather(); mesh(g, be, le, lambda x, y, z: leath(x, y, z) * (1 - .55 * ss(.35, .1, np.abs(np.abs(z - 34) - 1.35)))[:, None])
    p, n = hit(b, g, 0, 34, 2.5); q = np.maximum(np.maximum(np.abs(X) - 2.7, np.abs(Z - 34) - 2.35), np.abs(Y - p[1]) - .30) - .25; q = smax(q, -(np.maximum(np.abs(X) - 1.7, np.abs(Z - 34) - 1.35)), .3); q = np.minimum(q, np.maximum(np.abs(X + .2) - .32, np.maximum(np.abs(Z - 34) - 1.9, np.abs(Y - p[1] + .25) - .3)) - .1); mesh(g, q, br)
    for a, w in ((-88, 4.3),):
        A = math.radians(a); dx, dy = math.sin(A), -math.cos(A); R0 = 12.2; cx, cy = dx * R0, dy * (R0 - 1.0) ; gg = grid((cx - 8, cy - 8, 19), (cx + 8, cy + 8, 46)); po = box(gg, (cx, cy, 28.4), (w, 2.0, 5.4), (0, 0, A), 1.3); po = po - .25 * noise(gg.X * .4, gg.Y * .4, gg.Z * .4); po = smax(po, -box(gg, (cx, cy, 34.5), (w - .7, 1.2, 4), (0, 0, A), .6), .3); po = np.minimum(po, box(gg, (cx + dx * 1.9, cy + dy * 1.9, 26.6), (w * .72, .8, 3.0), (0, 0, A), .6)); po = np.minimum(po, box(gg, (cx, cy, 33.0), (w + .3, 2.3, .55), (0, 0, A), .4))
        mesh(gg, po, le, lambda x, y, z: leath(x, y, z, (.26, .11, .042)))
        if a < 0:
            tx, ty = math.cos(A), math.sin(A)
            for j, (m, l, rr) in enumerate(((new_mat('r1', Base_Color=(.62, .02, .015), Roughness=.28, Coat_Weight=.6), 40.0, 1.0), (st, 38.6, .62), (new_mat('r2', Base_Color=(.90, .42, .01), Roughness=.35, Coat_Weight=.4), 41.2, 1.05))):
                ux, uy = cx + tx * (j - 1) * 2.4, cy + ty * (j - 1) * 2.4; h_ = cap(gg, (ux, uy, 30), (ux + dx * .6, uy + dy * .6, l), rr * .9, rr); mesh(gg, h_ - .10 * np.cos(gg.Z * 3.5) * (rr > .9), m)
def stin():
    o = put(D.mesh(*(lambda g: (g, ell(g, (0, -3, 80), (9, 10, 10.5))))(grid((-12, -15, 66), (12, 10, 93), .6)), None, 'stin')); o.visible_camera = False
def hit(d, g, x, z, off):
    """bod před povrchem na přední straně"""
    i, k = int(round((x - g.lo[0]) / g.h)), int(round((z - g.lo[2]) / g.h)); j = int(np.argmax(d[i, :, k] < off)); y = g.lo[1] + j * g.h; n = np.array([d[i + 2, j, k] - d[i - 2, j, k], d[i, j + 2, k] - d[i, j - 2, k], d[i, j, k + 2] - d[i, j, k - 2]]); return np.array([x, y, z]), n / np.linalg.norm(n)
def knob(p, r, m): g = G(tuple(p - r * 1.6), tuple(p + r * 1.6), r / 9); y = g.Y - p[1]; q = np.sqrt((g.X - p[0]) ** 2 + (g.Z - p[2]) ** 2); return D.mesh(g, np.sqrt(np.maximum(q - r * .72, 0) ** 2 + np.maximum(np.abs(y) - .08, 0) ** 2) - r * .28, m, 'knof')

# --- končetiny: kloub v 0, směr dolů
def stehno():
    g = grid((-8, -8, -21), (8, 8, 8)); f = folds(g.X, g.Y, g.Z * 1.3, seed=11); w = .55 + .9 * ss(-8, -15, g.Z); d = cap(g, (0, 0, 0), (0, 0, -14.0), 6.3, 5.3); d = d - 1.35 * (f - .30) * w; mesh(g, d, fabric('dzin', .82, .15, 9, .5), lambda x, y, z: leg_col(x, y, z, folds(x, y, z * 1.3, seed=11)))
def leg_col(x, y, z, f): c = (1 - .55 * ss(-9.5, 1, z) * (z > -20))[:, None] * denim(f, .16 * ss(-9, -15, z) * (y < 0)); a = np.abs(np.arctan2(x + .0, -y) + 1.35) * 5.2; k = (ss(.30, .14, np.abs(a - .55)) * (np.mod(z, 1.0) < .6))[:, None]; s = ss(.35, .1, a)[:, None] * .45; c = c * (1 - s); return c * (1 - k) + STITCH * k
def lytko():
    g = grid((-8, -8, -15), (8, 8, 7)); f = folds(g.X, g.Y, g.Z * 1.6, seed=21); d = cap(g, (0, 0, 0), (0, 0, -8.6), 5.3, 5.0) - 1.4 * (f - .30) * (.6 + .6 * ss(-3, -9, g.Z)); d = smax(d, -11.4 - g.Z, .4); r = np.sqrt(g.X ** 2 + g.Y ** 2); cu = np.sqrt(np.maximum(np.abs(r - 5.15) - .30, 0) ** 2 + np.maximum(np.abs(g.Z + 10.5 + .25 * np.sin(np.arctan2(g.X, g.Y) * 2)) - 1.25, 0) ** 2) - .42; 
    def c(x, y, z): q = leg_col(x, y, z - 9, folds(x, y, z * 1.6, seed=21)) * (1 - .35 * ss(-4, -9, z))[:, None]; cuff = (z < -8.85)[:, None]; k = (ss(.28, .12, np.abs(z + 9.6)) * (np.mod(np.arctan2(x, y) * 5.2, 1.0) < .6))[:, None]; q = np.where(cuff, np.array([.17, .24, .34]) * (.7 + .5 * noise(x, y, z * 3))[:, None], q); return q * (1 - k) + STITCH * k
    mesh(g, np.minimum(d, cu), fabric('dzin', .82, .15, 9, .5), c)
def bota():
    g = grid((-8, -7, -9), (15, 7, 8), .2); X, Y, Z = g.X, g.Y, g.Z; le = leather()
    d = smin(cap(g, (-.3, 0, 5), (0, 0, -1.5), 4.4, 4.2), ell(g, (.6, 0, -4), (5.6, 4.2, 3.4)), 1.5); d = smin(d, ell(g, (7.0, 0, -3.7), (5.4, 4.5, 3.5)), 3.2); toe = ell(g, (7.8, 0, -3.8), (5.0, 4.75, 3.65)); d = np.minimum(d, smax(toe, 6.6 - X + .10 * Y ** 2, .35)); d = d - .22 * noise(X * .5, Y * .5, Z * .9) * ss(6, 2, X); d = smax(smax(d, -5.6 - Z, .2), Z - 6.0, .4)
    d = np.minimum(d, np.sqrt((np.sqrt((X + .3) ** 2 + Y ** 2) - 4.35) ** 2 + np.maximum(np.abs(Z - 5.6) - .5, 0) ** 2) - .75); mesh(g, d, le, lambda x, y, z: leath(x, y, z, (.20, .080, .028)) * (1 - .45 * ss(.35, .1, np.abs(x - 6.6 - .1 * y * y)) * (z > -5))[:, None])
    foot = np.minimum(np.sqrt(np.maximum(np.abs(X - 3.2) - 5.2, 0) ** 2 + (Y / (1.0 + .02 * X)) ** 2) - 4.75, 99); so = np.maximum(foot, np.abs(Z + 6.6) - 1.25) - .25; so = smax(so, -np.maximum(np.maximum(np.abs(np.mod(X, 1.9) - .95) - .32, Z + 6.9), 3.6 - np.abs(Y)), .1); so = np.maximum(so, -np.maximum(np.maximum(np.abs(X + .2) - .5, Z + 7.1), -9)); ru = new_mat('guma', Base_Color=(.016, .015, .015), Roughness=.62); mesh(g, so, bump(ru, 4, .2))
    we = np.maximum(foot - .1, np.abs(Z + 5.35) - .22) - .12; mesh(g, we, fabric('rant', .7, 0), lambda x, y, z: np.where((np.mod(x * 1.0 + y * .4, .9) < .5)[:, None], np.array([.62, .42, .18]), np.array([.24, .13, .06])))
    lm = fabric('tkan', .8, .1); L = None
    for i in range(5):
        x = 5.6 - i * .75; z0 = -.4 + i * 1.25; pts = [(x - .10 * y * y * .4, y, z0 - .085 * y * y + (.35 if y > 0 else -.35) * abs(y) * .3 + .35) for y in (-2.9, -1.9, -1, 0, 1, 1.9, 2.9)]; q = path(g, pts, [.40] * 7); L = q if L is None else np.minimum(L, q)
    mesh(g, L, lm, lambda x, y, z: np.array([.82, .24, .02]) * (.7 + .5 * noise(x * 3, y * 3, z * 3))[:, None])
def paze():
    g = grid((-7.5, -7.5, -16), (7.5, 7.5, 7), .2); f = folds(g.X, g.Y, g.Z * 1.4, seed=31); d = cap(g, (0, 0, 0), (0, 0, -10.0), 5.1, 4.5) - 1.5 * (f - .32) * (.5 + .7 * ss(-3, -9, g.Z)); d = smax(d, -11.5 - g.Z, .4); r = np.sqrt(g.X ** 2 + g.Y ** 2); an = np.arctan2(g.X, g.Y)
    for k, (z, R0) in enumerate(((-10.3, 4.55), (-11.6, 4.45))): d = np.minimum(d, np.sqrt(np.maximum(np.abs(r - R0) - .15, 0) ** 2 + np.maximum(np.abs(g.Z - z - .3 * np.sin(an * 2 + k * 2)) - .55, 0) ** 2) - .50)
    mesh(g, d, fabric('flanel', sheen=.5), lambda x, y, z: plaid(np.arctan2(x, -y) * 5.2 + .8 + 1.5 * (z < -9.6), z + 2.2 + 2.0 * (z < -9.6) + 1.7 * (z < -10.95), folds(x, y, z * 1.4, seed=31)))
def predlokti(kind='pest'):
    light((-1, -5, -7), (4, 4), 420, (1, .93, .85), (0, 0, -1)); light((3, -2, -7), (4, 4), 200, (.8, .9, 1), (0, 0, -1))      # ruka se otáčí i vzhůru, konečky nesmí být černé
    g = grid((-7, -7, -21), (11, 7, 6), .17); X, Y, Z = g.X, g.Y, g.Z; rng = np.random.default_rng(3); sk = vcol(new_mat('kuzer', Roughness=.46, Subsurface_Weight=.3, Subsurface_Scale=.06)); next(b for b in sk.node_tree.nodes if b.type == 'BSDF_PRINCIPLED').inputs['Subsurface Radius'].default_value = (1, .32, .16)
    a = smin(cap(g, (0, 0, 0), (0, 0, -9), 3.5, 2.75), ell(g, (.5, 0, -3.2), (3.9, 3.5, 4.4)), 2); mesh(g, a, bump(sk, 2.2, .1), lambda x, y, z: np.array([.80, .42, .27]) * (.92 + .16 * noise(x, y, z))[:, None])
    P, N = surface(g, a, 700, rng, lambda p, n: (p[:, 2] < -1) & (p[:, 2] > -8)); t = np.linspace(0, 1, 5)[None, :, None]; dr = np.stack([rng.normal(0, .3, len(P)), rng.normal(0, .3, len(P)), -np.ones(len(P))], 1); L = rng.uniform(.45, .95, len(P))[:, None, None]; put(hair(P[:, None] + t * L * (dr * .8 + N * .45)[:, None], hairmat('chlup', .7, .5), .03))
    r = np.sqrt(X ** 2 + Y ** 2); an = np.arctan2(X, Y); fl = 3.25 + .75 * ss(-10, -6.6, Z); gl = np.sqrt(np.maximum(np.abs(r - fl) - .18, 0) ** 2 + np.maximum(np.abs(Z + 8.6 + .2 * np.sin(an * 3)) - 1.9, 0) ** 2) - .30
    # pravá ruka zvenku: hřbet ke kameře (-y), palec dopředu (+x), prsty vedle sebe a sevřené dovnitř (+y); zad = levá ruka zevnitř (zrcadlo)
    m_ = -1 if kind == 'pest_zad' else 1; k = G.__new__(G); k.X, k.Y, k.Z = X, Y * m_, Z
    h = smin(cap(k, (0, 0, -8.6), (.1, 0, -10.5), 2.9, 2.9), box(k, (.15, -.1, -12.2), (3.25, 1.75, 2.9), (0, 0, 0), 1.5), 1.6)
    for i, x in enumerate((2.75, 1.0, -.75, -2.4)):
        r_ = (1.02, 1.08, 1.02, .90)[i]; e = (0, .35, .1, -.45)[i]; q = path(k, [(x * .95, -1.0, -13.4), (x, -.75, -14.6 - e), (x, 1.2, -15.9 - e), (x, 3.0, -14.6 - e), (x, 2.7, -12.6)], [r_ * .95, r_ * 1.06, r_, r_ * .95, r_ * .85]); h = smin(h, q, .45)
    th = path(k, [(1.6, .1, -9.9), (3.7, .1, -11.0), (5.6, -.1, -10.9), (8.0, -.1, -10.0)], [1.5, 1.4, 1.28, 1.12]) if kind == 'palec' else path(k, [(1.7, .2, -9.9), (3.7, .7, -11.7), (3.8, 1.9, -13.6), (2.5, 3.2, -14.6)], [1.45, 1.4, 1.25, 1.1])
    h = smin(h, th, .7); h = h - .15 * noise(X * .8, Y * .8, Z * .8); m = leather()
    def gc(x, y, z):
        c = leath(x, y, z, (.50, .25, .095)) * (1 - .5 * ss(.3, .1, np.abs(z + 7.4)) * (z > -9))[:, None]
        if m_ > 0:      # tři prošité švy na hřbetě
            e = np.min([np.abs(x - q) for q in (1.85, .1, -1.6)], 0); k_ = (ss(.24, .1, e) * (y < 0) * (z < -10.6) * (z > -13.6) * (np.mod(z, .9) < .55))[:, None]; c = c * (1 - k_) + np.array([.62, .42, .18]) * k_
        return c
    mesh(g, np.minimum(h, gl), m, gc)
def hasak():
    """hasák: rukojeť z litiny, matice, zubaté čelisti; kloub = dlaň, čelisti dolů"""
    g = grid((-9, -4, -30), (6, 4, 8), .14); X, Y, Z = g.X, g.Y, g.Z; red = new_mat('lak', Base_Color=(.62, .018, .010), Roughness=.27, Coat_Weight=1.0, Coat_Roughness=.08); bump(red, 1.6, .12, 4, dist=.02); st = new_mat('ocel2', Base_Color=(.50, .52, .55), Metallic=1.0, Roughness=.30); bump(st, 3, .15, 5, dist=.01)
    h = smin(box(g, (0, 0, -3.5), (1.35, .95, 9.5), e=.8), ell(g, (0, 0, 5.2), (1.9, 1.05, 1.9)), 1.2); h = smax(h, -smax(np.abs(np.abs(Y) - 1.15) - .42, box(g, (0, 0, -3), (.62, 3, 7), e=.5), .15), .15); h = smax(h, -(np.sqrt(X ** 2 + (Z - 5.4) ** 2) - .75), .2); h = smin(h, box(g, (-.5, 0, -14.5), (2.5, 1.35, 2.6), e=.6), 1.0); h = smax(h, -box(g, (-.7, 0, -14.6), (1.75, 3, 1.35), e=.2), .15); mesh(g, h, red)
    k = np.sqrt((X + .7) ** 2 + Y ** 2); nut = np.maximum(k - 1.75 - .16 * np.cos(np.arctan2(Y, X + .7) * 22), np.abs(Z + 14.6) - 1.05) - .1; mesh(g, nut, brass())
    j = box(g, (.1, 0, -19), (1.15, .85, 6.4), e=.3); j = smin(j, box(g, (-2.5, 0, -25.6), (3.8, 1.05, 1.55), (0, -.10, 0), .45), .9); j = smin(j, ell(g, (.3, 0, -25.4), (1.9, 1.1, 2.0)), .6); j = smax(j, -np.maximum(.0 + np.abs(np.mod(X, .8) - .4) - .22, np.maximum(np.abs(Z + 23.75) - .5, X + .9)), .05); mesh(g, j, st)
    l = smin(box(g, (-2.7, 0, -19.6), (3.2, 1.1, 1.25), (0, .06, 0), .4), box(g, (-.9, 0, -17.6), (1.0, .9, 2.2), e=.3), .8); l = smax(l, -np.maximum(np.abs(np.mod(X, .8) - .4) - .22, np.maximum(np.abs(Z + 21.0) - .45, X + 1.6)), .05); mesh(g, l, st)
