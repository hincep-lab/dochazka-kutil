"""Modelování spojitými vzdálenostními funkcemi (numpy) -> síť pro Cycles. Vše v jednotkách hlavy, přední strana = -y."""
import numpy as np, bpy
from skimage import measure
F = np.float32
class G:
    """mřížka bodů"""
    def __init__(s, lo, hi, h):
        s.lo, s.h = np.array(lo, F), h
        ax = [np.arange(l, u + h, h, dtype=F) for l, u in zip(lo, hi)]
        s.X, s.Y, s.Z = np.meshgrid(*ax, indexing='ij')
def rot(X, Y, Z, c, r):
    """bod v souřadnicích tělesa se středem c a natočením r (rad, pořadí z,y,x)"""
    x, y, z = X - c[0], Y - c[1], Z - c[2]
    if r[2]: k, s = np.cos(r[2]), np.sin(r[2]); x, y = k * x + s * y, -s * x + k * y
    if r[1]: k, s = np.cos(r[1]), np.sin(r[1]); x, z = k * x - s * z, s * x + k * z
    if r[0]: k, s = np.cos(r[0]), np.sin(r[0]); y, z = k * y + s * z, -s * y + k * z
    return x, y, z
def ell(g, c, r, a=(0, 0, 0)):
    x, y, z = rot(g.X, g.Y, g.Z, c, a); q = np.sqrt((x / r[0]) ** 2 + (y / r[1]) ** 2 + (z / r[2]) ** 2); w = np.sqrt((x / r[0] ** 2) ** 2 + (y / r[1] ** 2) ** 2 + (z / r[2] ** 2) ** 2)
    return q * (q - 1) / np.maximum(w, 1e-6)
def box(g, c, r, a=(0, 0, 0), e=.05):
    x, y, z = rot(g.X, g.Y, g.Z, c, a); x, y, z = np.abs(x) - r[0] + e, np.abs(y) - r[1] + e, np.abs(z) - r[2] + e
    return np.sqrt(np.maximum(x, 0) ** 2 + np.maximum(y, 0) ** 2 + np.maximum(z, 0) ** 2) + np.minimum(np.maximum(x, np.maximum(y, z)), 0) - e
def cap(g, a, b, ra, rb=None):
    rb = ra if rb is None else rb; a, b = np.array(a, F), np.array(b, F); d = b - a
    t = np.clip(((g.X - a[0]) * d[0] + (g.Y - a[1]) * d[1] + (g.Z - a[2]) * d[2]) / max(float(d @ d), 1e-9), 0, 1)
    return np.sqrt((g.X - a[0] - t * d[0]) ** 2 + (g.Y - a[1] - t * d[1]) ** 2 + (g.Z - a[2] - t * d[2]) ** 2) - (ra + (rb - ra) * t)
def path(g, pts, rad):
    d = None
    for i in range(len(pts) - 1):
        q = cap(g, pts[i], pts[i + 1], rad[i], rad[i + 1]); d = q if d is None else np.minimum(d, q)
    return d
def smin(a, b, k): h = np.maximum(k - np.abs(a - b), 0) / k; return np.minimum(a, b) - h * h * k * .25
def smax(a, b, k): return -smin(-a, -b, k)
def ss(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
_N = np.random.default_rng(3).random((32, 32, 32)).astype(F)
def noise(x, y, z):
    xi, yi, zi = np.floor(x).astype(int), np.floor(y).astype(int), np.floor(z).astype(int); u, v, w = x - xi, y - yi, z - zi
    u, v, w = [q * q * (3 - 2 * q) for q in (u, v, w)]; r = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1): r = r + _N[(xi + a) & 31, (yi + b) & 31, (zi + c) & 31] * (u if a else 1 - u) * (v if b else 1 - v) * (w if c else 1 - w)
    return r
def mesh(g, d, m=None, name='sdf', color=None, normals=True):
    """izoplocha 0; color(x,y,z) -> rgb do atributu 'col'"""
    v, f, n, _ = measure.marching_cubes(d, 0, spacing=(g.h,) * 3); v = v + g.lo
    me = bpy.data.meshes.new(name); me.from_pydata(v.tolist(), [], f[:, ::-1].tolist()); me.update()
    me.polygons.foreach_set('use_smooth', np.ones(len(f), bool))
    if color is not None:
        c = np.clip(color(*v.T), 0, 1); at = me.color_attributes.new('col', 'FLOAT_COLOR', 'POINT'); at.data.foreach_set('color', np.c_[c, np.ones(len(c))].astype(F).ravel())
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    if m: me.materials.append(m)
    return o
def surface(g, d, n, rng, where=None):
    """náhodné body na povrchu + normály"""
    v, f, nn, _ = measure.marching_cubes(d, 0, spacing=(g.h,) * 3); v = v + g.lo
    a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]; ar = np.linalg.norm(np.cross(b - a, c - a), axis=1); i = rng.choice(len(f), n, p=ar / ar.sum())
    r1, r2 = np.sqrt(rng.random(n))[:, None], rng.random(n)[:, None]; p = (1 - r1) * a[i] + r1 * (1 - r2) * b[i] + r1 * r2 * c[i]
    q = ((p - g.lo) / g.h).astype(int); q = np.clip(q, 1, np.array(d.shape) - 2); x, y, z = q.T
    N = np.stack([d[x + 1, y, z] - d[x - 1, y, z], d[x, y + 1, z] - d[x, y - 1, z], d[x, y, z + 1] - d[x, y, z - 1]], 1); N /= np.linalg.norm(N, axis=1)[:, None] + 1e-9
    if where is not None: k = where(p, N); p, N = p[k], N[k]
    return p, N
def hair(P, m, r0, r1=0.2, name='hair'):
    """P: (vlasy, body, 3)"""
    n, k, _ = P.shape; c = bpy.data.hair_curves.new(name); c.add_curves([k] * n); c.attributes['position'].data.foreach_set('vector', P.astype(F).ravel())
    ra = c.attributes.get('radius') or c.attributes.new('radius', 'FLOAT', 'POINT'); t = np.linspace(0, 1, k); w = r0 * (1 - (1 - r1) * t ** 2)
    ra.data.foreach_set('value', (np.tile(w, n) * np.repeat(np.random.default_rng(1).uniform(.7, 1.2, n), k)).astype(F))
    o = bpy.data.objects.new(name, c); bpy.context.scene.collection.objects.link(o); c.materials.append(m); return o
