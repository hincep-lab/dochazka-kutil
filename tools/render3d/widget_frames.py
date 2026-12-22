"""Snímky vody pro widget ze stejného shaderu jako v aplikaci (launcher shadery neumí, umí animation-list)."""
import os, io, glob, struct, skia, numpy as np
from PIL import Image
import water as w
RES = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../app/src/main/res/')
RIV = skia.RuntimeEffect.MakeForShader(open(RES + 'raw/rivulet.agsl').read())
D = RES + 'drawable-xhdpi/'; X = RES + 'drawable/'
os.makedirs(D, exist_ok=True)
for f in glob.glob(D + 'wv_*.webp'): os.remove(f)
def pil(img, mul=1.0):
    a = img.toarray(colorType=skia.kRGBA_8888_ColorType, alphaType=skia.kUnpremul_AlphaType) if hasattr(img, 'toarray') else None
    a = a.copy(); a[..., 3] = (a[..., 3] * mul).astype(np.uint8); return Image.fromarray(a, 'RGBA')
total = [0, 0]
def save(name, im):
    im.save(D + name + '.webp', quality=82, method=6, alpha_quality=90); total[0] += os.path.getsize(D + name + '.webp'); total[1] += im.width * im.height * 4
def alist(name, items):
    s = '<?xml version="1.0" encoding="utf-8"?>\n<!-- vygenerováno: tools/render3d/widget_frames.py -->\n<animation-list xmlns:android="http://schemas.android.com/apk/res/android" android:oneshot="false">\n'
    for body, ms in items: s += f'    <item android:duration="{ms}"' + (f' android:drawable="{body}" />\n' if body.startswith('@') else f'>{body}</item>\n')
    open(X + name + '.xml', 'w').write(s + '</animation-list>\n')
S = 2.0
# 1) hladina: 180 dp dlaždice, 4 s, 20 snímků/s
tile = lambda n: f'<bitmap android:src="@drawable/{n}" android:tileModeX="repeat" android:tileModeY="clamp" />'
it = []
for i in range(80):
    n = f'wv_surf_{i:02d}'; save(n, pil(w.render(180, 40, S, surf=15, nx=-900, t=i / 20, part=1))); it.append((tile(n), 50))
alist('widget_wave', it)
open(X + 'widget_wave_still.xml', 'w').write('<?xml version="1.0" encoding="utf-8"?>\n<bitmap xmlns:android="http://schemas.android.com/apk/res/android" android:src="@drawable/wv_surf_00" android:tileModeX="repeat" android:tileModeY="clamp" />\n')
Image.new('RGBA', (2, 2), (0, 0, 0, 0)).save(D + 'wv_none.webp', lossless=True)
# 2) kapka: na ústí roste (nahoře), pak dopad (u hladiny). Oba cykly mají stejnou délku 3,4 s.
F = 40; N = round(3400 / F); PW, PH, SURF = 104, 62, 45
it = []; last = None
for i in range(0, round(w.FORM * 1000 / F), 3):
    n = f'wv_pend_{i:02d}'; save(n, pil(w.render(16, 20, 3, surf=900, nx=8, part=3, form=max(.02, (i * F / 1000 / w.FORM) ** .8)))); it.append(['@drawable/' + n, 3 * F])
left = 3400 - sum(m for _, m in it); 
# odtržení: kapka vypadne z obrazu nahoře
for j in range(2):
    y = 9.5 + .5 * 900 * ((j + .5) * F / 1000) ** 2; n = f'wv_pend_off{j}'; save(n, pil(w.render(16, 20, 3, surf=900, nx=8, part=3, dropY=y))); it.append(['@drawable/' + n, F])
it.append(['@drawable/wv_none', 3400 - sum(m for _, m in it)])
alist('widget_drip', [tuple(x) for x in it])
HIT0 = round((w.FORM + .20) * 1000 / F) * F; it = []
ys = SURF - 36 * .5 * .36
for j in range(3): n = f'wv_hit_fall{j}'; save(n, pil(w.render(PW, PH, 2.5, surf=SURF, nx=PW / 2, part=3, dropY=ys - 5 - 17 * (2 - j)))); it.append(('@drawable/' + n, F))
# kruhy doznívají samy; konec doznívání přetéká na začátek další smyčky (mezitím už roste nová kapka)
steps = [(i * .04, F) for i in range(26)]; steps += [(1.04 + i * .08, 2 * F) for i in range(23)]
for i, (s, ms) in enumerate(steps):
    env = min(1, (s + .03) / .06) * (1 - max(0, min(1, (s - 1.3) / 1.55))) ** 1.3
    n = f'wv_hit_{i:02d}'; save(n, pil(w.render(PW, PH, 2.0 if s > 1 else 2.5, surf=SURF, nx=PW / 2, part=2, since=s + .012, t=1 + s, calm=.5), max(env, 0))); it.append(('@drawable/' + n, ms))
it.append(('@drawable/wv_none', 3400 - sum(m for _, m in it)))
# otočení smyčky: začátek (pád kapky) přesně v čase HIT0
order = []; cur = HIT0
for x in it: order.append((cur % 3400, x)); cur += x[1]
order.sort(key=lambda q: q[0]); it = [x for _, x in order]
first = order[0][0]
if first: k = it[-1]; it[-1] = (k[0], k[1] - first); it.insert(0, (k[0], first))
assert sum(m for _, m in it) == 3400, sum(m for _, m in it)
alist('widget_ripple', it)
# 3) sprcha a její dopad (ve widgetu zúžené na 74 %: růžice má na šířku 44 dp)
it = []
for i in range(12): n = f'wv_flow_{i:02d}'; save(n, pil(w.render(68, 90, 2.2, surf=118, nx=34, flow=1, rose=1, t=i / 24, part=3))); it.append(('@drawable/' + n, 42))
alist('widget_stream', it)
it = []
for i in range(24): n = f'wv_foam_{i:02d}'; save(n, pil(w.render(140, PH, 2.0, org=(0, 24), surf=SURF + 24, nx=70, flow=1, rose=1, t=i / 24, part=2, calm=1))); it.append(('@drawable/' + n, 42))
alist('widget_foam', it)
# 4) přesčas: pramínky po stranách
def riv(W, H, den, t, k, kind, seed):
    s = skia.Surface.MakeRasterN32Premul(round(W * den), round(H * den)); c = s.getCanvas(); c.clear(0)
    c.drawPaint(skia.Paint(Shader=RIV.makeShader(skia.Data.MakeWithCopy(struct.pack('7f', W * den, H * den, den, t, k, kind, seed))))); return s.makeImageSnapshot()
it = []
for i in range(40): n = f'wv_riv_{i:02d}'; save(n, pil(riv(14, 100, 2, i / 20, 1.15, 0, 1.3))); it.append(('@drawable/' + n, 50))
alist('widget_overflow', it)
print('soubory %d kB, v paměti %.1f MB, snímků %d' % (total[0] / 1024, total[1] / 1e6, len(glob.glob(D + 'wv_*'))))
