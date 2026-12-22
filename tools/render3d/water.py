"""Spuštění shaderu vody (res/raw/water.agsl) mimo telefon – náhledy a snímky pro widget. pip install skia-python"""
import skia, os, struct, numpy as np
SRC = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../app/src/main/res/raw/water.agsl')).read()
EFF = skia.RuntimeEffect.MakeForShader(SRC)
ORDER = ['res', 'den', 'org', 't', 'surf', 'flow', 'nx', 'since', 'dropY', 'form', 'warm', 'part', 'rose', 'calm']
def render(w, h, den, **u):
    """w, h v dp -> skia.Image (premul RGBA)"""
    pw, ph = round(w * den), round(h * den)
    v = dict(org=(0, 0), t=0, surf=60, flow=0, nx=w - 103, since=-1, dropY=-100, form=0, warm=0, part=0, rose=0, calm=0); v.update(u); v['res'] = (pw, ph); v['den'] = den
    f = []
    for k in ORDER: f += list(v[k]) if isinstance(v[k], tuple) else [v[k]]
    buf = struct.pack('%df' % len(f), *f)
    s = skia.Surface.MakeRasterN32Premul(pw, ph)
    c = s.getCanvas(); c.clear(0)
    c.drawPaint(skia.Paint(Shader=EFF.makeShader(skia.Data.MakeWithCopy(buf))))
    return s.makeImageSnapshot()
FORM, STR, PERIOD = 1.7, 0.30, 3.4
def drip(p, surf, top=9.5, g=900.0):
    """fáze kapání -> uniformy (stejný výpočet jako v Water.kt)"""
    ys = surf - 36 * .5 * .36
    if p < FORM: return dict(form=max(.001, (p / FORM) ** .8))
    y = top + .5 * g * (p - FORM) ** 2
    hit = FORM + (2 * (ys - top) / g) ** .5
    return dict(dropY=y) if p < hit else dict(since=p - hit)
