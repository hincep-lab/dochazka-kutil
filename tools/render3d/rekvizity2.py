"""Doplňky ke scénkám: nafouknutá páska, hokejisti, led v televizi. python3 rekvizity2.py VYSTUP (PNG 5 px/u pro pack_kutil.py)"""
import sys, os, math
import numpy as np
OUT = sys.argv[1]
import bpy, hlava2 as H, telo2 as T
from sdf import G, ell, box, cap, path, smin, smax, ss, noise
def balon():
    """páska nafouknutá vodou: vinutí, zaškrcené konce"""
    g = T.grid((-46, -32, -33), (46, 32, 33), .6); X, Y, Z = g.X, g.Y, g.Z; d = ell(g, (0, 0, 0), (38, 29, 29)); d = smin(d, cap(g, (-46, 0, 0), (46, 0, 0), 8.6), 7)
    s = X * .22 + Z * .045; saw = np.mod(s, 1.0); d = d - .75 * saw + .5 * noise(X * .16, Y * .16, Z * .16)
    m = T.vcol(H.new_mat('paska', Roughness=.30, Metallic=.55, Coat_Weight=.5, Coat_Roughness=.18)); H.bump(m, 1.4, .18, 4, dist=.02)
    T.mesh(g, d, m, lambda x, y, z: np.array([.50, .53, .57]) * (.70 + .30 * np.mod(x * .22 + z * .045, 1.0) + .10 * noise(x * .6, y * .6, z * .6) - .35 * (np.mod(x * .22 + z * .045, 1.0) < .06))[:, None])
def hrac(col, trim):
    def f():
        g = T.grid((-7, -5, -1), (9, 5, 18), .11); c = np.array
        def part(d, rgb, rough=.6): T.mesh(g, d, T.fabric('x%s' % str(rgb), rough, .1), lambda x, y, z: np.tile(c(rgb), (len(x), 1)) * (.85 + .3 * noise(x, y, z))[:, None])
        part(np.minimum(cap(g, (-1.8, 0, 7), (-3.0, .3, 2), 1.7, 1.2), cap(g, (1.4, 0, 7), (2.6, -.6, 2), 1.7, 1.2)), trim)
        part(np.minimum(box(g, (-2.8, .2, .9), (1.7, .7, .8), e=.4), box(g, (2.9, -.6, .9), (1.7, .7, .8), e=.4)), (.02, .02, .025), .4)
        part(smin(ell(g, (.3, 0, 10), (3.3, 2.5, 3.4)), smin(cap(g, (-2.2, -1.2, 12), (-.2, -3.2, 8.4), 1.2, 1.0), cap(g, (2.6, -.8, 12), (3.4, -2.8, 8.0), 1.2, 1.0), .5), .8), col)
        part(np.maximum(np.abs(ell(g, (.3, 0, 10), (3.45, 2.65, 3.5))) - .12, np.abs(g.Z - 8.4) - .5), (.85, .86, .9))
        part(ell(g, (1.0, -.1, 14.8), (1.75, 1.7, 1.8)), col, .25); part(ell(g, (1.6, -.9, 14.2), (1.1, 1.0, 1.0)), (.78, .45, .32))
        part(path(g, [(-.6, -3.4, 9.2), (5.6, -3.0, .7), (8.0, -3.0, .5)], [.28, .28, .34]), (.55, .33, .12), .4)
        H.turn(-12)
    return f
def led():
    """obraz z televize: led z ptačí perspektivy, mantinely, rozmazané hlediště"""
    import skia
    W, HH = 77 * 8, 46 * 8; s = skia.Surface(W, HH); c = s.getCanvas(); rng = np.random.default_rng(4)
    c.drawPaint(skia.Paint(Shader=skia.GradientShader.MakeLinear([(0, 0), (0, 120)], [0xFF0A1020, 0xFF1A2740])))
    for i in range(420):
        x, y = rng.uniform(0, W), rng.uniform(0, 92); k = rng.choice([0xFFB53A34, 0xFF2F5FA8, 0xFFD9DEE6, 0xFFE0A84A, 0xFF4A5468]); c.drawCircle(x, y, 2.2 + y * .035, skia.Paint(Color=int(k) & 0x00FFFFFF | int(70 + y) << 24, AntiAlias=True, MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 1.6)))
    m = skia.Matrix(); m.setPolyToPoly([skia.Point(0, 0), skia.Point(600, 0), skia.Point(600, 260), skia.Point(0, 260)], [skia.Point(66, 112), skia.Point(W - 66, 112), skia.Point(W + 70, HH + 16), skia.Point(-70, HH + 16)])
    c.save(); c.concat(m); r = skia.RRect.MakeRectXY(skia.Rect(0, 0, 600, 260), 74, 74); P = lambda col, w=0, **k: skia.Paint(AntiAlias=True, Color=col, StrokeWidth=w, Style=skia.Paint.kStroke_Style if w else skia.Paint.kFill_Style, **k)
    c.drawRRect(r, skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeLinear([(0, 0), (0, 260)], [0xFFC9DDEC, 0xFFF4FAFE]))); c.save(); c.clipRRect(r, True)
    for i in range(70): x, y = rng.uniform(0, 600), rng.uniform(0, 260); a = rng.uniform(-.5, .5); c.drawLine(x, y, x + 60 * math.cos(a), y + 26 * math.sin(a), P(0x22FFFFFF if i % 2 else 0x1A6F9CBF, 1.4))
    c.drawLine(300, 0, 300, 260, P(0xCCC62F2F, 6))
    for x in (208, 392): c.drawLine(x, 0, x, 260, P(0xCC1F55B0, 7))
    for x in (52, 548): c.drawLine(x, 0, x, 260, P(0xAAC62F2F, 2.5)); 
    c.drawCircle(300, 130, 36, P(0xBB1F55B0, 3)); c.drawCircle(300, 130, 4, P(0xCC1F55B0))
    for x in (110, 490):
        for y in (66, 194): c.drawCircle(x, y, 30, P(0x99C62F2F, 2.6)); c.drawCircle(x, y, 4, P(0xCCC62F2F))
    for x, q in ((52, 1), (548, -1)): c.drawArc(skia.Rect(x - 24, 106, x + 24, 154), -90 if q > 0 else 90, 180, True, P(0x8857A6E8))
    c.restore(); c.drawRRect(r, P(0xFFE9EEF4, 9)); c.drawRRect(r, P(0xFFE2B128, 3)); c.restore()
    for x, q in ((90, 1), (W - 90, -1)):      # branky
        p = skia.Path(); p.moveTo(x, 232); p.lineTo(x, 196); p.lineTo(x - q * 18, 203); p.lineTo(x - q * 18, 238); c.drawPath(p, P(0x55FFFFFF)); c.drawPath(p, P(0xFFD02B2B, 3))
    c.drawPaint(skia.Paint(Shader=skia.GradientShader.MakeRadial((W / 2, HH * .55), W * .62, [0x00000000, 0x00000000, 0x66030A18], [0, .6, 1])))
    s.makeImageSnapshot().save(f'{OUT}/k_hokej.png', skia.kPNG)
R = {'balon': (balon, (-47, -33, 47, 33)), 'hrac_c': (hrac((.62, .03, .03), (.75, .76, .80)), (-8, -18, 11, 1)), 'hrac_m': (hrac((.03, .13, .50), (.05, .07, .14)), (-8, -18, 11, 1)), 'hokej': (None, (0, 0, 77, 46)), 'vpust': (None, (-25, -6, 25, 6))}
SCALE = {'hokej': 8}
if __name__ == '__main__':
    led()
    from PIL import Image
    v = Image.open(os.path.dirname(os.path.abspath(__file__)) + '/../../app/src/main/res/drawable-nodpi/g_odtokova_mrizka.webp').convert('RGBA'); v.crop(v.getbbox()).resize((250, 60), Image.LANCZOS).save(f'{OUT}/k_vpust.png')
    for n, (f, b) in R.items():
        if f and '--led' not in sys.argv: H.setup(96); f(); H.shot(f'{OUT}/k_{n}.png', b[0] / 10, -b[3] / 10, b[2] / 10, -b[1] / 10, 50); print('HOTOVO', n, flush=True)
