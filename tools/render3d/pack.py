"""Převede vykreslené PNG do WebP v aplikaci (jemný stín na zeď, odlesk skla, ořez loga). python3 pack.py VSTUP"""
import sys, os
from PIL import Image, ImageFilter, ImageDraw
S = sys.argv[1]; RES = os.path.join(os.path.dirname(__file__), '../../app/src/main/res/')
D = RES + 'drawable-nodpi/'
def op(n): return Image.open(f'{S}/{n}.png').convert('RGBA')
def shadow(im, dx, dy, blur, a):
    al = im.getchannel('A').point(lambda v: int(v * a)); sh = Image.new('RGBA', im.size, (0, 4, 14, 0))
    m = Image.new('L', im.size, 0); m.paste(al, (dx, dy)); m = m.filter(ImageFilter.GaussianBlur(blur)); sh.putalpha(m)
    return Image.alpha_composite(sh, im)
def save(im, p, q=90):
    im.save(p, quality=q, method=6, alpha_quality=95) if im.mode == 'RGBA' else im.save(p, quality=q, method=6)
    print(os.path.basename(p), im.size, os.path.getsize(p) // 1024, 'kB')
save(shadow(op('g_odtokova_mrizka'), 0, 6, 9, .6), D + 'g_odtokova_mrizka.webp')
import numpy as np
a = np.asarray(Image.open(f'{S}/bg_wet.png').convert('RGB')).astype(np.float32) / 255; l = a.max(2, keepdims=True)      # zklidnit nejsvětlejší místo pod stropem
a = a * np.where(l > .34, .34 + (l - .34) * .22, l) / np.maximum(l, 1e-4); a = (a ** .90) * np.array([1.0, 1.06, 1.16])
save(Image.fromarray((a.clip(0, 1) * 255).astype(np.uint8)), D + 'bg_wet.webp', 88)
Image.open(f'{S}/caustics.webp').save(D + 'water_caustics.webp', quality=82, method=6)
i = op('ikona'); os.makedirs(RES + 'drawable-xxxhdpi', exist_ok=True); save(shadow(i, 0, 8, 10, .45), RES + 'drawable-xxxhdpi/ic_launcher_fg.webp', 94)
save(i.crop(i.getbbox()), D + 'logo_kapka.webp', 94)
