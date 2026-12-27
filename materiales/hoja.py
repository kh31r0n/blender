#!/usr/bin/env python3
"""Junta los retratos en una hoja: cada material con sus dos acabados. python3 -I hoja.py DIR SALIDA.jpg [columnas] [lado]"""
import glob, os, sys
from PIL import Image, ImageDraw, ImageFont
D, S = sys.argv[1:3]; K = int(sys.argv[3]) if len(sys.argv) > 3 else 5; L = int(sys.argv[4]) if len(sys.argv) > 4 else 220
G = {}
for f in sorted(f for f in glob.glob(os.path.join(D, "*.png")) if not f.endswith(".pdef.png")): G.setdefault(os.path.basename(f).split(".p")[0], []).append(f)
n = max(len(v) for v in G.values()); w, h = L * n + 16, L + 34; filas = -(-len(G) // K); im = Image.new("RGB", (K * w + 16, filas * h + 16), "#EEF3F8"); d = ImageDraw.Draw(im)
try: fu = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 15)
except OSError: fu = ImageFont.load_default()
for i, (k, v) in enumerate(G.items()):
    x, y = 16 + i % K * w, 12 + i // K * h; d.text((x + 6, y), k, fill="#22304A", font=fu)
    for j, f in enumerate(v): t = Image.open(f).convert("RGBA").resize((L, L), Image.LANCZOS); im.paste(t, (x + j * L, y + 22), t)
im.save(S, quality=90); print(im.size, len(G))
