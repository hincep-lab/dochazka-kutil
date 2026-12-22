"""PNG dílů Kutila a rekvizit -> WebP + tabulka výřezů KutilBoxes.kt. python3 pack_kutil.py VSTUP"""
import sys, os, glob
IN = sys.argv.pop(1)
from PIL import Image, ImageFilter
import kutil, rekvizity
sys.argv.insert(1, '.'); import kutil2, rekvizity2; sys.argv.pop(1)
H = os.path.dirname(os.path.abspath(__file__)) + '/../../app/src/main/'
D = H + 'res/drawable-nodpi/'
R = {k: v[1] for k, v in {**kutil.R, **rekvizity.R, **kutil2.R, **rekvizity2.R}.items()}      # kutil2 = nové modely
for f in glob.glob(D + 'k_*.webp'): os.remove(f)
tot = mem = 0; rows = []
for n, b in R.items():
    im = Image.open(f'{IN}/k_{n}.png').convert('RGBA'); w, h = im.size
    p = rekvizity2.SCALE.get(n, kutil.PPU); assert abs(w - (b[2] - b[0]) * p) < 2, (n, w, 'jen návrhová kvalita')
    if n == 'vlasy':
        a = im.getchannel('A'); px = a.load()
        for x in range(w):
            for y in range(h): k = (-2.6 - .11 * (x / kutil.PPU + b[0] + 12)) - (y / kutil.PPU + b[1]); px[x, y] = round(px[x, y] * max(0, min(1, k / 1.2 + .5)))
        im.putalpha(a)
    if n == 'paze':      # rameno se rozplyne do košile, ať není vidět šev
        a = im.getchannel('A'); im.putalpha(Image.composite(a, Image.new('L', a.size), Image.frombytes('L', (1, h), bytes(max(0, min(255, round((y / kutil.PPU + b[1] + 6) / 6.5 * 255))) for y in range(h))).resize((w, h))))
    bb = im.getchannel('A').point(lambda v: 255 if v > 3 else 0).getbbox(); bb = (max(0, bb[0] - 2), max(0, bb[1] - 2), min(w, bb[2] + 2), min(h, bb[3] + 2))
    im = im.crop(bb); b = (b[0] + bb[0] / p, b[1] + bb[1] / p, b[0] + bb[2] / p, b[1] + bb[3] / p)
    im.save(D + f'k_{n}.webp', quality=88, method=6, alpha_quality=95); tot += os.path.getsize(D + f'k_{n}.webp'); mem += im.width * im.height * 4
    rows.append(f'    "{n}" to KBox(R.drawable.k_{n}, ' + ', '.join(f'{v:.1f}f' for v in b) + '),')
for n in ('paze', 'pest', 'palec'):      # měkký stín ruky na těle, čtvrtinové rozlišení
    im = Image.open(f'{IN}/k_{n}.png').convert('RGBA').getchannel('A'); b = R[n]; o = 20; e = Image.new('L', (im.width + 2 * o, im.height + 2 * o)); e.paste(im, (o, o)); e = e.filter(ImageFilter.GaussianBlur(8)).resize((e.width // 4, e.height // 4))
    q = Image.new('RGBA', e.size); q.putalpha(e); q.save(D + f'k_{n}_stin.webp', quality=80); mem += q.width * q.height * 4
    rows.append(f'    "{n}_stin" to KBox(R.drawable.k_{n}_stin, ' + ', '.join(f'{v:.1f}f' for v in (b[0] - 4, b[1] - 4, b[2] + 4, b[3] + 4)) + '),')
open(H + 'java/cz/kutil/dochazka/ui/KutilBoxes.kt', 'w').write('''package cz.kutil.dochazka.ui

import cz.kutil.dochazka.R

/** Vygenerováno: tools/render3d/pack_kutil.py. Výřezy dílů v dp postavy vůči kloubu / kotvě (y dolů). */
internal class KBox(val res: Int, val x0: Float, val y0: Float, val x1: Float, val y1: Float)

internal val KUTIL_BOXES: Map<String, KBox> = mapOf(
''' + '\n'.join(rows) + '\n)\n')
print(len(rows), 'dílů', tot // 1024, 'kB, v paměti', mem // 1000000, 'MB')
