"""Díly loutky Kutila z nových modelů. python3 kutil2.py VYSTUP [díl…] [ppu=5] [q=1.0]"""
import sys, os, math, time, json
import bpy
import hlava2 as H, telo2 as T
OUT = sys.argv[1]; opt = dict(a.split('=') for a in sys.argv[2:] if '=' in a); names = [a for a in sys.argv[2:] if '=' not in a]
PPU = float(opt.get('ppu', 5)); T.Q[0] = float(opt.get('q', 1)); HU = 10.8     # u na jednotku hlavy
def frame(): H.setup(int(opt.get('s', 128)))
def shot(n, b, unit): x0, y0, x1, y1 = b; k = 1 / unit; bpy.context.scene.cycles.texture_limit_render = 'OFF'; H.shot(f'{OUT}/k_{n}.png', x0 * k, -y1 * k, x1 * k, -y0 * k, PPU * unit)
def part(fn, yaw): return lambda: (frame(), fn(), H.turn(yaw))
EY = {'fwd': dict(gaze=(-.16, -1, -.02), up=.40, lo=-.42), 'down': dict(gaze=(-.10, -1, -.34), up=.26, lo=-.55, brow=-.01), 'you': dict(gaze=(-.62, -1, .04), up=.46, lo=-.38, brow=.04), 'closed': dict(up=-.30, lo=-.34, brow=-.01), 'wink': dict(gaze=(-.55, -1, .03), up=.46, lo=-.36, brow=.03, wink=True)}
def head(e, m):
    def f(): frame(); H.head(h=.0125 * T.Q[0], mouth={'calm': 'smile'}.get(m, m), hat='shadow', browin=.09 if m == 'sad' else 0, **EY[e]); H.turn(HY)
    return f
HY = 33
def cap(whole=False):
    frame(); H.beanie(.013 * T.Q[0])
    if whole: H.turn(HY); return
    g = H.G((-1.1, -1.1, -.6), (1.1, 1.1, 1.3), .03); d, _ = H.face_sdf(g); o = H.mesh(g, d + .01, None, 'maska'); o.is_holdout = True; H.turn(HY)
R = {'trup': (part(lambda: (T.trup(), T.stin()), 63), (-26, -68, 27, -17), 10), 'stehno': (part(T.stehno, 20), (-9, -8, 9, 22), 10), 'lytko': (part(T.lytko, 20), (-8, -7, 8, 14), 10), 'bota': (part(T.bota, -14), (-8, -8, 16, 10), 10), 'paze': (part(T.paze, 0), (-8, -7, 8, 15), 10), 'pest': (part(T.predlokti, 0), (-6, -5, 8, 21), 10), 'pest_zad': (part(lambda: T.predlokti('pest_zad'), 0), (-6, -5, 8, 21), 10), 'palec': (part(lambda: T.predlokti('palec'), 0), (-6, -5, 11, 21), 10), 'hasak': (part(T.hasak, 14), (-10, -9, 6, 29), 10), 'cepice': (cap, (-15, -19, 16, 0), HU), 'cepice_cela': (lambda: cap(True), (-15, -19, 16, 0), HU)}
def vlasy(): frame(); H.head(h=.0125 * T.Q[0], mouth='smile', hat=False, **EY['fwd']); H.turn(HY)
R['vlasy'] = (vlasy, (-16, -19, 17, 16), HU)      # temeno bez čepice, kreslí se přes hlavu
for e in EY:
    for m in ('calm', 'grin', 'sad'): R[f'hlava_{e}_{m}'] = (head(e, m), (-16, -19, 17, 16), HU)
if __name__ == '__main__':
    for n in names or R:
        t = time.time(); f, b, u = R[n]; f(); shot(n, b, u); print('HOTOVO', n, round(time.time() - t), 's', flush=True)
