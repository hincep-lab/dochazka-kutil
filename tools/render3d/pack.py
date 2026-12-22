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
save(shadow(op('g_kohoutek'), -5, 16, 13, .55), D + 'g_kohoutek.webp')
for n in ('g_trubka_dlouha', 'g_litina', 'g_spojka'): save(shadow(op(n), 0, 0, 11, .6), D + n + '.webp')
g = op('g_trubka_pruhledna'); w, h = g.size
hl = Image.new('RGBA', g.size, (0, 0, 0, 0)); d = ImageDraw.Draw(hl)
d.rounded_rectangle((128, 96, w - 128, 106), 5, fill=(255, 255, 255, 150)); d.rounded_rectangle((128, 184, w - 128, 189), 3, fill=(160, 210, 255, 90))
save(Image.alpha_composite(g, hl.filter(ImageFilter.GaussianBlur(2.2))), D + 'g_trubka_pruhledna.webp')
save(shadow(op('g_odtokova_mrizka'), 0, 6, 9, .6), D + 'g_odtokova_mrizka.webp')
save(Image.open(f'{S}/bg_wet.png').convert('RGB'), D + 'bg_wet.webp', 84)
Image.open(f'{S}/caustics.webp').save(D + 'water_caustics.webp', quality=82, method=6)
i = op('ikona'); os.makedirs(RES + 'drawable-xxxhdpi', exist_ok=True); save(shadow(i, 0, 8, 10, .45), RES + 'drawable-xxxhdpi/ic_launcher_fg.webp', 94)
save(i.crop(i.getbbox()), D + 'logo_kapka.webp', 94)
