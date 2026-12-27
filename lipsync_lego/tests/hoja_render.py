#!/usr/bin/env python3
"""Tira de fotogramas renderizados (f####.png) con el visema y la palabra de cada muestra.
Uso: python3 tests/hoja_render.py CARPETA SALIDA.png [--columnas 8] [--fps 24] [--inicio 1]"""
import sys, os, json
from PIL import Image, ImageDraw, ImageFont

def main():
    a = sys.argv[1:]; carpeta, salida = a[0], a[1]
    cols = int(a[a.index("--columnas") + 1]) if "--columnas" in a else 8
    fps = float(a[a.index("--fps") + 1]) if "--fps" in a else 24.0
    ini = int(a[a.index("--inicio") + 1]) if "--inicio" in a else 1
    d = json.load(open(os.path.join(carpeta, "pista.json"), encoding="utf-8"))
    try: f = ImageFont.truetype("DejaVuSans.ttf", 18)
    except OSError: f = ImageFont.load_default()
    ims = [(fr, v, Image.open(os.path.join(carpeta, f"f{fr:04d}.png")).convert("RGB")) for fr, v in d["pista"]
           if os.path.exists(os.path.join(carpeta, f"f{fr:04d}.png"))]
    w, h = ims[0][2].size; esc = 0.5; tw, th = int(w * esc), int(h * esc)
    filas = (len(ims) + cols - 1) // cols
    hoja = Image.new("RGB", (cols * (tw + 6) + 6, filas * (th + 34) + 6), (236, 232, 224)); dr = ImageDraw.Draw(hoja)
    for k, (fr, v, im) in enumerate(ims):
        x = 6 + (k % cols) * (tw + 6); y = 6 + (k // cols) * (th + 34)
        hoja.paste(im.resize((tw, th), Image.LANCZOS), (x, y))
        t = (fr - ini) / fps; pal = next((p["texto"] for p in d["palabras"] if p["t0"] <= t < p["t1"]), "")
        dr.text((x + 2, y + th + 4), f"f{fr} {v} «{pal}»", fill=(30, 30, 30), font=f)
    hoja.save(salida); print(salida)

if __name__ == "__main__":
    main()
