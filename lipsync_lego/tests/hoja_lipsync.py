#!/usr/bin/env python3
"""Hoja de lipsync: una fila por lipsync.json con la onda, las palabras y la boca de cada muestra (24 fps, en dos).
Uso: python3 tests/hoja_lipsync.py SALIDA.png A.json [B.json ...]"""
import sys, os, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont

AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(os.path.dirname(AQUI), "lipsync_lego"))
import nucleo as N
from nucleo import audio as AU

COLOR = {"reposo": (150, 150, 150), "MBP": (200, 40, 40), "FV": (230, 120, 30), "A": (40, 120, 220), "E": (60, 170, 220),
         "I": (90, 200, 170), "O": (120, 80, 200), "U": (170, 90, 210), "L": (60, 160, 60), "C": (150, 170, 60)}
PX_S = 220; ALTO = 190; MARGEN = 10

def fuente(t):
    try: return ImageFont.truetype("DejaVuSans.ttf", t)
    except OSError: return ImageFont.load_default()

def main(salida, rutas):
    datos = [N.cargar(r) for r in rutas]
    ancho = int(max(d["audio"]["duracion"] for d in datos) * PX_S) + 2 * MARGEN + 40
    img = Image.new("RGB", (ancho, ALTO * len(datos) + 20), (250, 248, 244)); dr = ImageDraw.Draw(img)
    f12, f14 = fuente(12), fuente(14)
    for k, (d, r) in enumerate(zip(datos, rutas)):
        y0 = 10 + k * ALTO; x0 = MARGEN
        dr.text((x0, y0), f"{os.path.basename(r)} · {d['fuente']} · {d['texto'][:110]}", fill=(30, 30, 30), font=f14)
        m, rate = AU.leer(d["audio"]["ruta"]); rms, ref = AU.energia(m, rate)
        yc = y0 + 60
        for i, v in enumerate(rms):
            h = min(40, 40 * v / ref); x = x0 + i * AU.PASO * PX_S
            dr.line([(x, yc - h), (x, yc + h)], fill=(120, 130, 150))
        for w in d["palabras"]:
            a, b = x0 + w["t0"] * PX_S, x0 + w["t1"] * PX_S
            col = (30, 110, 30) if w["origen"] == "vosk" else (190, 110, 20)
            dr.rectangle([a, y0 + 106, b, y0 + 124], outline=col); dr.text((a + 2, y0 + 108), w["texto"], fill=col, font=f12)
        for fo in d["fonemas"]:
            a = x0 + fo["t0"] * PX_S
            dr.line([(a, y0 + 100), (a, y0 + 104)], fill=(80, 80, 80)); dr.text((a + 1, y0 + 88), fo["f"], fill=(80, 80, 80), font=f12)
        for f, v in N.pista(d, fps=24, f_inicio=1):
            a = x0 + (f - 1) / 24 * PX_S; b = a + 2 / 24 * PX_S
            dr.rectangle([a, y0 + 130, b - 1, y0 + 158], fill=COLOR[v]); dr.text((a + 2, y0 + 138), v[:3], fill=(255, 255, 255), font=f12)
    img.save(salida); print(salida)

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
