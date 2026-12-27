"""Rotula la lámina de la gama. python3 -I rotular.py LAMINA.png POSICIONES.json SALIDA.jpg"""
import json, sys
from PIL import Image, ImageDraw, ImageFont
a, pos, sal = sys.argv[1:]; im = Image.open(a).convert("RGBA"); P = json.load(open(pos)); px = 200; f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 15); nf = im.height // px; o = Image.new("RGB", (im.width, nf * (px + 26)), "#EEF3F8"); d = ImageDraw.Draw(o)
for n, (x, y) in P.items(): t = im.crop((x * px, y * px, (x + 1) * px, (y + 1) * px)); o.paste(t, (x * px, y * (px + 26)), t); d.text((x * px + px / 2, y * (px + 26) + px + 8), n, fill="#22304A", font=f, anchor="mm")
o.save(sal, quality=92)
