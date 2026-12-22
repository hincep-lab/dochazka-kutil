"""PNG dílů Kutila a rekvizit -> WebP + tabulka výřezů KutilBoxes.kt. python3 pack_kutil.py VSTUP"""
import sys, os, glob
IN = sys.argv.pop(1)
from PIL import Image
import kutil, rekvizity
H = os.path.dirname(os.path.abspath(__file__)) + '/../../app/src/main/'
D = H + 'res/drawable-nodpi/'
R = {k: v[1] for k, v in {**kutil.R, **rekvizity.R}.items()}
for f in glob.glob(D + 'k_*.webp'): os.remove(f)
tot = mem = 0; rows = []
for n, b in R.items():
    im = Image.open(f'{IN}/k_{n}.png').convert('RGBA'); w, h = im.size
    assert abs(w - (b[2] - b[0]) * kutil.PPU) < 2, (n, w, 'jen návrhová kvalita')
    bb = im.getchannel('A').point(lambda v: 255 if v > 3 else 0).getbbox(); bb = (max(0, bb[0] - 2), max(0, bb[1] - 2), min(w, bb[2] + 2), min(h, bb[3] + 2))
    im = im.crop(bb); p = kutil.PPU; b = (b[0] + bb[0] / p, b[1] + bb[1] / p, b[0] + bb[2] / p, b[1] + bb[3] / p)
    im.save(D + f'k_{n}.webp', quality=88, method=6, alpha_quality=95); tot += os.path.getsize(D + f'k_{n}.webp'); mem += im.width * im.height * 4
    rows.append(f'    "{n}" to KBox(R.drawable.k_{n}, ' + ', '.join(f'{v:.1f}f' for v in b) + '),')
open(H + 'java/cz/kutil/dochazka/ui/KutilBoxes.kt', 'w').write('''package cz.kutil.dochazka.ui

import cz.kutil.dochazka.R

/** Vygenerováno: tools/render3d/pack_kutil.py. Výřezy dílů v dp postavy vůči kloubu / kotvě (y dolů). */
internal class KBox(val res: Int, val x0: Float, val y0: Float, val x1: Float, val y1: Float)

internal val KUTIL_BOXES: Map<String, KBox> = mapOf(
''' + '\n'.join(rows) + '\n)\n')
print(len(rows), 'dílů', tot // 1024, 'kB, v paměti', mem // 1000000, 'MB')
