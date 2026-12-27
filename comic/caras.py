#!/usr/bin/env python3
"""CARAS de minifigura LEGO (LDraw y Mecabricks): atlas ampliado de cejas, ojos, bocas, detalles (extras), capas base
de cada personaje (barba, arrugas…) y atlas de visemas (10 visemas x 16 familias emocionales), dibujados con PIL a 4x SS.

Comparte el catalogo canonico de 31 expresiones con lipsync_lego/nucleo/catalogo.py y copia tambien los atlas a
lipsync_lego/lipsync_lego/assets/ cuando se pide --sincronizar-plugin (o por defecto si existe).

Uso:
  python3 caras.py [--salida DIR] [--sincronizar-plugin]
  python3 caras.py --solo-visemas
"""
import os, sys, json, math, shutil, argparse
from PIL import Image, ImageDraw, ImageFont

COMIC = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(COMIC)
PLUGIN_NUCLEO = os.path.join(REPO, "lipsync_lego", "lipsync_lego", "nucleo")
PLUGIN_ASSETS = os.path.join(REPO, "lipsync_lego", "lipsync_lego", "assets")
if PLUGIN_NUCLEO not in sys.path: sys.path.insert(0, PLUGIN_NUCLEO)
import catalogo as CAT

DIR = os.path.join(COMIC, "lego", "caras")
R_CABEZA = 12.0                       # radio del cilindro de la cabeza 3626c (LDU)
ANCHO = math.pi * R_CABEZA            # arco de -90 a +90 grados: 37.70 LDU
ALTO = ANCHO / 2                      # 18.85 LDU
Y0 = 0.6                              # LDU desde lo alto de la cabeza hasta el borde superior de la celda
CELDA = (1024, 512)
SS = 4                                # supermuestreo al dibujar
ESC = CELDA[0] * SS / ANCHO           # px (supermuestreados) por LDU

NEGRO = (22, 22, 26, 255)             # tinta de impresion (casi negro)
BLANCO = (246, 246, 242, 255)
BOCA_DENTRO = (70, 12, 16, 255)
LENGUA = (196, 66, 78, 255)
RUBOR = (238, 112, 122, 115)
RUBOR_FUERTE = (232, 82, 98, 155)
LAGRIMA = (98, 192, 245, 220)
LAGRIMA_BRILLO = (235, 250, 255, 245)
OJERA = (92, 62, 74, 115)
FURIA_ROJO = (212, 46, 52, 235)
PIEL = {"medium_nougat": (170, 125, 85), "nougat": (187, 128, 90), "light_nougat": (255, 201, 149),
        "reddish_brown": (95, 49, 9), "amarillo": (242, 205, 55)}

OJO_X, OJO_Y, CEJA_Y, BOCA_Y = 4.3, 8.7, 5.7, 13.7
CEJA_L, CEJA_G = 3.5, 0.9

# ------------------------------------------------------------------ utilidades de dibujo
def P(x, y): return ((x + ANCHO / 2) * ESC, (y - Y0) * ESC)

def lienzo():
    im = Image.new("RGBA", (CELDA[0] * SS, CELDA[1] * SS), (0, 0, 0, 0))
    return im, ImageDraw.Draw(im)

def reducir(im): return im.resize(CELDA, Image.LANCZOS)

def elipse(d, cx, cy, rx, ry, fill):
    (x0, y0), (x1, y1) = P(cx - rx, cy - ry), P(cx + rx, cy + ry)
    d.ellipse([x0, y0, x1, y1], fill=fill)

def trazo(d, pts, grosor, fill=NEGRO):
    """Linea gruesa con extremos y uniones redondeados (pts en LDU)."""
    px = [P(*p) for p in pts]; r = grosor * ESC / 2
    d.line(px, fill=fill, width=max(1, round(grosor * ESC)), joint="curve")
    for x, y in px: d.ellipse([x - r, y - r, x + r, y + r], fill=fill)

def curva(x0, x1, y, flecha, n=40, inclinacion=0.0):
    """Parabola de x0 a x1: los extremos en y (+ inclinacion lineal), el centro baja 'flecha' (negativa = sube)."""
    out = []
    for i in range(n + 1):
        t = i / n; x = x0 + (x1 - x0) * t
        out.append((x, y + flecha * (1 - (2 * t - 1) ** 2) + inclinacion * (t - 0.5)))
    return out

def poligono(d, pts, fill): d.polygon([P(*p) for p in pts], fill=fill)

# ------------------------------------------------------------------ cejas (11 estilos)
def ceja(d, lado, dy_int=0.0, dy_ext=0.0, flecha=-0.35, dy=0.0, grosor=CEJA_G, onda=0.0):
    """lado = -1 (ojo izquierdo del espectador) o +1."""
    xi, xe = lado * (OJO_X - CEJA_L / 2), lado * (OJO_X + CEJA_L / 2)
    pts = []; n = 30
    for i in range(n + 1):
        t = i / n; x = xi + (xe - xi) * t
        y = CEJA_Y + dy + dy_int * (1 - t) + dy_ext * t + flecha * (1 - (2 * t - 1) ** 2)
        if onda: y += onda * math.sin(t * math.pi * 2)
        pts.append((x, y))
    trazo(d, pts, grosor)

CEJAS_PARAMS = {
    "neutras":      dict(),
    "alegres":      dict(dy=-0.5, flecha=-0.6),
    "tristes":      dict(dy_int=-0.9, dy_ext=0.4, flecha=-0.15),
    "enfadadas":    dict(dy_int=0.9, dy_ext=-0.5, flecha=0.0),
    "sorprendidas": dict(dy=-1.3, flecha=-0.8),
    "preocupadas":  dict(dy_int=-1.2, dy_ext=0.2, flecha=-0.45, dy=-0.3),
    "escepticas":   None,               # asimetrica clasica
    "furia":        dict(dy_int=1.35, dy_ext=-0.8, flecha=0.15, dy=0.2, grosor=1.12),
    "bajas_serias": dict(dy=0.45, dy_int=0.2, dy_ext=0.0, flecha=-0.08, grosor=0.96),
    "altas_suaves": dict(dy=-0.85, dy_int=-0.25, dy_ext=0.15, flecha=-0.5, grosor=0.82),
    "contraidas":   dict(dy_int=-0.55, dy_ext=0.45, flecha=0.2, dy=0.15, onda=0.18),
}
CEJAS = list(CAT.CEJAS)

def celda_cejas(nombre):
    im, d = lienzo(); k = CEJAS_PARAMS[nombre]
    if k is None:
        ceja(d, -1, dy=0.3, flecha=-0.2); ceja(d, +1, dy=-1.1, flecha=-0.7)
    else:
        for lado in (-1, 1): ceja(d, lado, **k)
    return reducir(im)

# ------------------------------------------------------------------ ojos (12 estilos)
OJOS = list(CAT.OJOS)

def ojo(d, cx, tipo):
    cy = OJO_Y; lado = -1 if cx < 0 else 1
    if tipo in ("normales", "grandes", "medio", "entornados", "brillantes", "pequenos"):
        rx, ry = {
            "normales":   (1.15, 1.55),
            "grandes":    (1.45, 1.95),
            "medio":      (1.15, 0.75),
            "entornados": (1.15, 1.55),
            "brillantes": (1.42, 1.85),
            "pequenos":   (0.68, 0.85),
        }[tipo]
        oy = 0.35 if tipo == "medio" else 0.0
        if tipo == "entornados":
            capa = Image.new("L", d._image.size, 0); dm = ImageDraw.Draw(capa)
            (x0, y0), (x1, y1) = P(cx - rx, cy - ry), P(cx + rx, cy + ry); dm.ellipse([x0, y0, x1, y1], fill=255)
            corte = P(0, cy - 0.15)[1]; dm.rectangle([0, 0, capa.width, corte], fill=0)
            d._image.paste(Image.new("RGBA", capa.size, NEGRO), (0, 0), capa)
            trazo(d, [(cx - rx - 0.35, cy - 0.15), (cx + rx + 0.35, cy - 0.15)], 0.55)
        else:
            elipse(d, cx, cy + oy, rx, ry, NEGRO)
        hx = cx - rx * 0.32
        hy = cy + oy - ry * (0.38 if tipo != "medio" else 0.05)
        hr = 0.58 if tipo == "brillantes" else (0.50 if tipo == "grandes" else (0.24 if tipo == "pequenos" else 0.40))
        if tipo == "entornados": hy = cy + 0.35
        if tipo == "medio": hr = 0.30
        elipse(d, hx, hy, hr, hr, BLANCO)
        if tipo == "brillantes":
            elipse(d, cx + rx * 0.34, cy + ry * 0.34, 0.28, 0.28, BLANCO)
            elipse(d, cx - rx * 0.05, cy + ry * 0.48, 0.15, 0.15, BLANCO)
    elif tipo == "cansados":
        rx, ry = 1.18, 1.45
        capa = Image.new("L", d._image.size, 0); dm = ImageDraw.Draw(capa)
        (x0, y0), (x1, y1) = P(cx - rx, cy - ry + 0.2), P(cx + rx, cy + ry + 0.2); dm.ellipse([x0, y0, x1, y1], fill=255)
        # corte inclinado hacia fuera (parpado pesado)
        p_int = (cx - lado * (rx + 0.4), cy - 0.15)
        p_ext = (cx + lado * (rx + 0.4), cy + 0.35)
        dm.polygon([P(p_int[0], cy - 4), P(p_ext[0], cy - 4), P(*p_ext), P(*p_int)], fill=0)
        d._image.paste(Image.new("RGBA", capa.size, NEGRO), (0, 0), capa)
        trazo(d, [p_int, p_ext], 0.55)
        elipse(d, cx - rx * 0.25, cy + 0.55, 0.32, 0.32, BLANCO)
    elif tipo == "furia":
        rx, ry = 1.22, 1.52
        capa = Image.new("L", d._image.size, 0); dm = ImageDraw.Draw(capa)
        (x0, y0), (x1, y1) = P(cx - rx, cy - ry), P(cx + rx, cy + ry); dm.ellipse([x0, y0, x1, y1], fill=255)
        p_int = (cx - lado * (rx + 0.35), cy + 0.32)
        p_ext = (cx + lado * (rx + 0.35), cy - 0.55)
        dm.polygon([P(p_int[0], cy - 4), P(p_ext[0], cy - 4), P(*p_ext), P(*p_int)], fill=0)
        d._image.paste(Image.new("RGBA", capa.size, NEGRO), (0, 0), capa)
        trazo(d, [p_int, p_ext], 0.58)
        elipse(d, cx - rx * 0.22, cy + 0.28, 0.34, 0.34, BLANCO)
    elif tipo == "apretados":
        # > para el ojo izquierdo (-1), < para el derecho (+1)
        punta = (cx - lado * 0.95, cy + 0.05)
        arr = (cx + lado * 1.15, cy - 0.95)
        abj = (cx + lado * 1.15, cy + 1.05)
        trazo(d, [arr, punta, abj], 0.62)
    elif tipo == "guino":
        pts = curva(cx - 1.35, cx + 1.35, cy + 0.35, -0.85, inclinacion=-0.35 * lado)
        trazo(d, pts, 0.64)
        trazo(d, [(cx + lado * 1.2, cy + 0.2), (cx + lado * 1.65, cy - 0.25)], 0.42)
    elif tipo == "cerrados":
        trazo(d, curva(cx - 1.25, cx + 1.25, cy + 0.2, 0.55), 0.55)
    elif tipo == "felices":
        trazo(d, curva(cx - 1.25, cx + 1.25, cy + 0.5, -0.9), 0.6)

def celda_ojos(nombre):
    im, d = lienzo(); d._image = im
    for lado in (-1, 1): ojo(d, lado * OJO_X, nombre)
    return reducir(im)

# ------------------------------------------------------------------ extras / detalles faciales (8 capas)
EXTRAS = list(CAT.EXTRAS)

def celda_extra(nombre):
    im, d = lienzo()
    if nombre in ("rubor", "rubor_intenso"):
        col = RUBOR_FUERTE if nombre == "rubor_intenso" else RUBOR
        # rubor difuso por anillos suaves
        for s in (-1, 1):
            cx, cy = s * 6.4, 11.35
            for k in (1.0, 0.78, 0.55):
                a = round(col[3] * (0.42 if k == 1.0 else (0.55 if k == 0.78 else 0.75)))
                elipse(d, cx, cy, 2.15 * k, 1.18 * k, col[:3] + (a,))
            if nombre == "rubor_intenso":
                for dx in (-0.7, 0.0, 0.7):
                    trazo(d, [(cx + dx - 0.22, cy + 0.35), (cx + dx + 0.22, cy - 0.35)], 0.22, (215, 62, 82, 185))
    elif nombre == "lagrimas":
        for s in (-1, 1):
            gx, gy = s * (OJO_X + 0.85), OJO_Y + 1.55
            poligono(d, [(gx, gy - 0.75), (gx + 0.58 * s, gy + 0.35), (gx, gy + 0.78), (gx - 0.45 * s, gy + 0.35)], LAGRIMA)
            elipse(d, gx, gy + 0.38, 0.52, 0.50, LAGRIMA)
            elipse(d, gx - 0.14 * s, gy + 0.22, 0.16, 0.16, LAGRIMA_BRILLO)
    elif nombre == "llanto":
        for s in (-1, 1):
            x0 = s * (OJO_X + 0.55)
            pts = [(x0 + 0.22 * math.sin(t * 5) * s, OJO_Y + 1.2 + t * 5.8) for t in [i / 20 for i in range(21)]]
            trazo(d, pts, 0.92, (98, 192, 245, 195))
            trazo(d, [(x - 0.12 * s, y) for x, y in pts[::2]], 0.26, LAGRIMA_BRILLO)
    elif nombre == "sudor":
        gx, gy = 7.55, 5.55
        poligono(d, [(gx, gy - 1.55), (gx + 0.92, gy + 0.45), (gx - 0.92, gy + 0.45)], LAGRIMA)
        elipse(d, gx, gy + 0.55, 0.92, 0.92, LAGRIMA)
        trazo(d, [(gx - 0.35, gy + 0.2), (gx - 0.25, gy + 0.85)], 0.24, LAGRIMA_BRILLO)
    elif nombre == "ojeras":
        for s in (-1, 1):
            trazo(d, curva(s * OJO_X - 1.15, s * OJO_X + 1.15, OJO_Y + 1.85, 0.38), 0.34, OJERA)
    elif nombre == "furia_marca":
        cx, cy = 7.1, 4.3
        for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            trazo(d, [(cx + sx * 1.15, cy + sy * 0.38), (cx + sx * 0.38, cy + sy * 0.38), (cx + sx * 0.38, cy + sy * 1.15)],
                  0.34, FURIA_ROJO)
    return reducir(im)

# ------------------------------------------------------------------ bocas (27 estilos)
BOCAS = list(CAT.BOCAS)

def boca_cerrada(d, ancho, flecha, inclinacion=0.0, dy=0.0, grosor=0.62):
    trazo(d, curva(-ancho / 2, ancho / 2, BOCA_Y + dy, flecha, inclinacion=inclinacion), grosor)

def boca_abierta(im, d, arriba, abajo, dientes=0.0, lengua=0.0, grosor=0.55):
    cont = arriba + abajo[::-1]
    mask = Image.new("L", im.size, 0); ImageDraw.Draw(mask).polygon([P(*p) for p in cont], fill=255)
    dentro = Image.new("RGBA", im.size, BOCA_DENTRO); dd = ImageDraw.Draw(dentro)
    if dientes:
        dd.polygon([P(*p) for p in arriba + [(x, y + dientes) for x, y in arriba[::-1]]], fill=BLANCO)
    if lengua:
        yb = max(y for _, y in abajo); xs = [x for x, _ in abajo]; w = (max(xs) - min(xs)) * 0.32
        (x0, y0), (x1, y1) = P(-w, yb - lengua * 1.6), P(w, yb + lengua)
        dd.ellipse([x0, y0, x1, y1], fill=LENGUA)
    im.paste(dentro, (0, 0), mask)
    trazo(d, cont + [cont[0]], grosor)

def labios(ancho, y_arriba, flecha_arriba, y_abajo, flecha_abajo, n=40, inclinacion=0.0):
    a = curva(-ancho / 2, ancho / 2, y_arriba, flecha_arriba, n, inclinacion)
    b = curva(-ancho / 2, ancho / 2, y_abajo, flecha_abajo, n, inclinacion)
    b[0], b[-1] = a[0], a[-1]
    return a, b

def o_boca(im, d, rx, ry):
    pts = [(rx * math.cos(t), BOCA_Y + 0.3 + ry * math.sin(t)) for t in [2 * math.pi * i / 60 for i in range(60)]]
    mask = Image.new("L", im.size, 0); ImageDraw.Draw(mask).polygon([P(*p) for p in pts], fill=255)
    im.paste(Image.new("RGBA", im.size, BOCA_DENTRO), (0, 0), mask)
    trazo(d, pts + [pts[0]], 0.55)

def boca_dientes_juntos(im, d, arriba, abajo, grosor=0.55):
    cont = arriba + abajo[::-1]
    mask = Image.new("L", im.size, 0); ImageDraw.Draw(mask).polygon([P(*p) for p in cont], fill=255)
    dentro = Image.new("RGBA", im.size, BOCA_DENTRO); dd = ImageDraw.Draw(dentro)
    medio = [(x, (ya + yb) / 2) for (x, ya), (_, yb) in zip(arriba, abajo)]
    dd.polygon([P(*p) for p in cont], fill=BLANCO)
    n = len(medio); px = [P(*p) for p in medio[n // 8: n - n // 8]]
    dd.line(px, fill=(120, 110, 110, 255), width=max(1, round(0.16 * ESC)))
    for x, y in (arriba[0], arriba[-1]):
        elipse(dd, x * 0.9, y + 0.15, 0.45, 0.35, BOCA_DENTRO)
    im.paste(dentro, (0, 0), mask)
    trazo(d, cont + [cont[0]], grosor)

def boca_sobre_labio(im, d, arriba, abajo, grosor=0.55):
    cont = arriba + abajo[::-1]
    mask = Image.new("L", im.size, 0); ImageDraw.Draw(mask).polygon([P(*p) for p in cont], fill=255)
    im.paste(Image.new("RGBA", im.size, BLANCO), (0, 0), mask)
    n = len(arriba); ya, yb = arriba[n // 2][1], abajo[n // 2][1]
    for x in (-0.75, 0.75):
        trazo(d, [(x, ya + 0.35), (x, ya + (yb - ya) * 0.62)], 0.13, (175, 170, 165, 255))
    trazo(d, cont + [cont[0]], grosor)

def boca_lengua_arriba(im, d, arriba, abajo, dientes, lengua, grosor=0.55):
    cont = arriba + abajo[::-1]
    mask = Image.new("L", im.size, 0); ImageDraw.Draw(mask).polygon([P(*p) for p in cont], fill=255)
    dentro = Image.new("RGBA", im.size, BOCA_DENTRO); dd = ImageDraw.Draw(dentro)
    ya = max(y for _, y in arriba[len(arriba) // 3: -len(arriba) // 3])
    yb = max(y for _, y in abajo)
    w = (max(x for x, _ in abajo) - min(x for x, _ in abajo)) * 0.24
    elipse(dd, 0.0, ya + dientes + lengua * 0.5, w, min(lengua * 1.2, (yb - ya) * 0.45), LENGUA)
    dd.polygon([P(*p) for p in arriba + [(x, y + dientes) for x, y in arriba[::-1]]], fill=BLANCO)
    im.paste(dentro, (0, 0), mask)
    trazo(d, cont + [cont[0]], grosor)

def celda_boca(nombre): return reducir(celda_boca_ss(nombre))

def celda_boca_ss(nombre):
    """Boca con nombre de BOCAS en el lienzo supermuestreado (sin reducir)."""
    im, d = lienzo(); Y = BOCA_Y
    if nombre == "neutral_cerrada": boca_cerrada(d, 4.4, 0.25)
    elif nombre == "neutral_media": boca_abierta(im, d, *labios(4.0, Y - 0.1, 0.05, Y + 0.1, 1.2))
    elif nombre == "neutral_abierta": boca_abierta(im, d, *labios(4.6, Y - 0.35, -0.1, Y + 0.2, 2.3), dientes=0.55, lengua=0.6)
    elif nombre == "sonrisa_cerrada": boca_cerrada(d, 6.2, 1.25, dy=-0.4)
    elif nombre == "sonrisa_media": boca_abierta(im, d, *labios(6.0, Y - 0.6, 0.45, Y - 0.6, 2.2), dientes=0.7)
    elif nombre == "sonrisa_abierta": boca_abierta(im, d, *labios(6.6, Y - 0.8, 0.5, Y - 0.8, 3.4), dientes=0.8, lengua=0.8)
    elif nombre == "triste_cerrada": boca_cerrada(d, 4.6, -0.9, dy=0.7)
    elif nombre == "triste_media": boca_abierta(im, d, *labios(4.6, Y + 0.9, -1.2, Y + 0.9, -0.2))
    elif nombre == "triste_abierta": boca_abierta(im, d, *labios(5.2, Y + 1.2, -2.0, Y + 1.2, 0.3), lengua=0.5)
    elif nombre == "enfado_cerrada": boca_cerrada(d, 4.8, -0.45, dy=0.4, grosor=0.7)
    elif nombre == "enfado_media":
        a, b = labios(5.4, Y - 0.2, -0.3, Y + 0.2, 1.0)
        boca_abierta(im, d, a, b, dientes=2.2)
        trazo(d, [(-2.4, Y + 0.55), (2.4, Y + 0.55)], 0.3)
    elif nombre == "enfado_abierta": boca_abierta(im, d, *labios(6.0, Y - 0.6, -0.9, Y - 0.6, 3.6), dientes=0.75, lengua=0.8)
    elif nombre == "o_pequena": o_boca(im, d, 0.75, 0.85)
    elif nombre == "o_media": o_boca(im, d, 1.15, 1.45)
    elif nombre == "o_grande": o_boca(im, d, 1.6, 2.2)
    elif nombre == "sonrisa_ladeada": boca_cerrada(d, 4.8, 0.55, inclinacion=-1.0, dy=-0.1)
    elif nombre == "ondulada":
        pts = [(x, Y + 0.25 * math.sin(x * 2.2)) for x in [-2.6 + 5.2 * i / 40 for i in range(41)]]
        trazo(d, pts, 0.55)
    elif nombre == "risa_abierta":
        boca_abierta(im, d, *labios(7.4, Y - 1.0, 0.35, Y - 0.9, 4.0), dientes=0.95, lengua=1.05, grosor=0.58)
    elif nombre == "dientes_apretados":
        a, b = labios(6.0, Y - 0.35, -0.45, Y + 0.55, 0.95)
        boca_dientes_juntos(im, d, a, b, grosor=0.62)
        for x in (-1.5, 0.0, 1.5):
            trazo(d, [(x, Y - 0.45), (x, Y + 1.1)], 0.14, (130, 120, 120, 255))
    elif nombre == "puchero":
        boca_cerrada(d, 3.4, -0.65, dy=0.45, grosor=0.6)
        trazo(d, curva(-1.0, 1.0, Y + 1.05, 0.22), 0.3)
    elif nombre == "llanto_abierto":
        boca_abierta(im, d, *labios(6.0, Y + 1.25, -2.45, Y + 1.35, 0.75), dientes=0.65, lengua=0.75, grosor=0.58)
    elif nombre == "mueca_asco":
        a = curva(-2.6, 2.6, Y + 0.1, -0.55, inclinacion=0.85)
        b = curva(-2.6, 2.6, Y + 0.45, 0.85, inclinacion=0.45)
        b[0], b[-1] = a[0], a[-1]
        boca_abierta(im, d, a, b, dientes=0.55, lengua=0.35)
    elif nombre == "recta_seria":
        boca_cerrada(d, 4.6, 0.0, dy=0.2, grosor=0.64)
    elif nombre == "suspiro":
        o_boca(im, d, 0.95, 0.58)
    elif nombre == "sonrisa_tierna":
        boca_cerrada(d, 3.6, 0.75, dy=-0.1, grosor=0.56)
    elif nombre == "sonrisa_izquierda":
        boca_cerrada(d, 4.8, 0.55, inclinacion=1.0, dy=-0.1)
    elif nombre == "lengua_fuera":
        sonrisa = curva(-2.6, 2.6, Y - 0.2, 0.85)
        y_base = sonrisa[len(sonrisa) // 2][1]
        pts_lengua = [(0.35 + 1.05 * math.cos(t), y_base - 0.08 + 1.45 * math.sin(t)) for t in [math.pi * i / 24 for i in range(25)]]
        poligono(d, pts_lengua, LENGUA)
        trazo(d, pts_lengua, 0.42)
        trazo(d, [(0.35, y_base + 0.05), (0.35, y_base + 0.95)], 0.2, (145, 38, 48, 255))
        trazo(d, sonrisa, 0.62)
    return im

EMOCIONES = CAT.EXPRESIONES
PARPADEO = CAT.PARPADEO

# ------------------------------------------------------------------ capas base (una celda por personaje)
BARBA = {"castana": (94, 60, 34, 255), "oscura": (53, 33, 0, 255), "gris": (150, 146, 140, 255), "blanca": (226, 222, 214, 255)}

def base_barba(color="castana", larga=False, bigote=True):
    im, d = lienzo(); c = BARBA.get(color, color)
    oscuro = tuple(round(v * 0.62) for v in c[:3]) + (255,)
    fondo = 19.7 if not larga else 21.5
    cy, rx, ry = 10.6, 10.4, fondo - 10.6
    exterior = [(-10.4, 6.6)] + [(-rx * math.cos(a), cy + ry * math.sin(a)) for a in [math.pi * i / 40 for i in range(41)]] + [(10.4, 6.6)]
    interior = [(9.2, 6.6), (9.0, 8.6), (8.0, 10.6), (6.2, 11.9), (4.2, 12.0), (2.2, 11.7), (0, 11.6),
                (-2.2, 11.7), (-4.2, 12.0), (-6.2, 11.9), (-8.0, 10.6), (-9.0, 8.6), (-9.2, 6.6)]
    poligono(d, exterior + interior, c)
    mask = Image.new("L", im.size, 0); dm = ImageDraw.Draw(mask)
    (x0, y0), (x1, y1) = P(-3.3, BOCA_Y - 1.0), P(3.3, BOCA_Y + 1.6); dm.ellipse([x0, y0, x1, y1], fill=255)
    im.paste(Image.new("RGBA", im.size, (0, 0, 0, 0)), (0, 0), mask)
    if bigote:
        for lado in (-1, 1):
            trazo(d, [(lado * (0.3 + 3.9 * t), BOCA_Y - 1.75 + 1.5 * t * t) for t in [i / 20 for i in range(21)]], 1.05, oscuro)
    return reducir(im)

def base_vacia():
    im, _ = lienzo(); return reducir(im)

def base_arrugas(color=(120, 80, 52, 255)):
    im, d = lienzo()
    for lado in (-1, 1):
        trazo(d, [(lado * 6.2, 9.0), (lado * 6.9, 9.6)], 0.28, color)
        trazo(d, curva(lado * 2.6, lado * 3.8, BOCA_Y - 1.6, 0.0, inclinacion=1.2 * lado), 0.3, color)
    return reducir(im)

BASES = {"vacia": base_vacia, "barba_corta": lambda: base_barba("castana"), "barba_oscura": lambda: base_barba("oscura"),
         "barba_gris": lambda: base_barba("gris", larga=True), "barba_blanca": lambda: base_barba("blanca", larga=True),
         "arrugas": base_arrugas}

# ------------------------------------------------------------------ visemas (10 visemas x 16 familias emocionales)
VISEMAS = list(CAT.VISEMAS)
FAMILIAS_VISEMA = list(CAT.FAMILIAS_VISEMA)
RECORTE_V = dict(x0=-6.0, x1=6.0, y0=BOCA_Y - 3.6, y1=BOCA_Y + 4.4)
V_PX_LDU = 32
CELDA_V = (round((RECORTE_V["x1"] - RECORTE_V["x0"]) * V_PX_LDU), round((RECORTE_V["y1"] - RECORTE_V["y0"]) * V_PX_LDU))

EMO_BOCA = {
    "neutral":     dict(ancho=1.00, curva=0.00, dy=0.00, abre=1.00, redondo=1.00, dientes=1.0, incl=0.0, reposo="neutral_cerrada"),
    "alegre":      dict(ancho=1.18, curva=0.85, dy=-0.50, abre=1.00, redondo=1.00, dientes=1.15, incl=0.0, reposo="sonrisa_cerrada"),
    "triste":      dict(ancho=0.95, curva=-0.85, dy=0.65, abre=0.85, redondo=0.95, dientes=0.8, incl=0.0, reposo="triste_cerrada"),
    "enfadado":    dict(ancho=1.08, curva=-0.45, dy=0.30, abre=0.90, redondo=0.95, dientes=1.9, incl=0.0, reposo="enfado_cerrada"),
    "sorprendido": dict(ancho=0.90, curva=0.00, dy=0.10, abre=1.35, redondo=1.25, dientes=0.9, incl=0.0, reposo="o_pequena"),
    "asustado":    dict(ancho=0.95, curva=-0.60, dy=0.40, abre=1.20, redondo=1.15, dientes=0.9, incl=0.0, reposo="triste_cerrada"),
    "emocionado":  dict(ancho=1.22, curva=1.05, dy=-0.60, abre=1.15, redondo=1.05, dientes=1.2, incl=0.0, reposo="sonrisa_cerrada"),
    "susurro":     dict(ancho=0.80, curva=0.00, dy=0.00, abre=0.55, redondo=0.80, dientes=0.8, incl=0.0, reposo="neutral_cerrada"),
    "misterioso":  dict(ancho=1.00, curva=0.35, dy=-0.10, abre=0.80, redondo=0.95, dientes=1.0, incl=-1.0, reposo="sonrisa_ladeada"),
    "risa":        dict(ancho=1.30, curva=1.20, dy=-0.70, abre=1.30, redondo=1.10, dientes=1.3, incl=0.0, reposo="sonrisa_abierta"),
    "llanto":      dict(ancho=1.05, curva=-1.15, dy=0.75, abre=1.25, redondo=1.05, dientes=0.9, incl=0.0, reposo="puchero"),
    "furia":       dict(ancho=1.16, curva=-0.65, dy=0.35, abre=1.15, redondo=1.05, dientes=2.1, incl=0.0, reposo="dientes_apretados"),
    "cansado":     dict(ancho=0.88, curva=-0.25, dy=0.25, abre=0.68, redondo=0.85, dientes=0.8, incl=0.0, reposo="suspiro"),
    "ternura":     dict(ancho=0.92, curva=0.65, dy=-0.25, abre=0.82, redondo=0.90, dientes=0.95, incl=0.0, reposo="sonrisa_tierna"),
    "asco":        dict(ancho=0.96, curva=-0.45, dy=0.20, abre=0.85, redondo=0.90, dientes=1.2, incl=0.85, reposo="mueca_asco"),
    "serio":       dict(ancho=0.98, curva=0.00, dy=0.12, abre=0.78, redondo=0.90, dientes=0.95, incl=0.0, reposo="recta_seria"),
}

VIS_FORMA = {
    "A": dict(ancho=5.0, y=-0.35, flecha=-0.10, abre=2.70, dientes=0.55, lengua=0.75),
    "E": dict(ancho=5.6, y=-0.25, flecha=0.05, abre=1.55, dientes=0.60, lengua=0.0),
    "I": dict(ancho=5.9, y=-0.15, flecha=0.15, abre=1.15, juntos=True),
    "C": dict(ancho=5.0, y=-0.20, flecha=0.05, abre=1.30, juntos=True),
    "L": dict(ancho=4.6, y=-0.25, flecha=0.00, abre=1.75, dientes=0.45, lengua_arriba=0.55),
    "FV": dict(ancho=4.8, y=-0.20, flecha=0.05, abre=1.20, sobre_labio=True),
}

def labios_emo(forma, e):
    ancho = forma["ancho"] * e["ancho"]; y = BOCA_Y + forma["y"] + e["dy"]
    abre = forma["abre"] * e["abre"]
    if forma.get("juntos") or forma.get("sobre_labio"): abre = max(abre, 1.0)
    borde = min(0.25, abre * 0.15)
    f_arr = forma["flecha"] + e["curva"] * 0.55
    f_ab = f_arr + abre - borde + max(0.0, e["curva"]) * 0.25
    return labios(ancho, y, f_arr, y + borde, f_ab, inclinacion=e["incl"])

def celda_visema_cara(familia, visema):
    e = EMO_BOCA[familia]
    if visema == "reposo": return None
    im, d = lienzo()
    if visema == "MBP":
        ancho = 4.2 * e["ancho"]; y = BOCA_Y + e["dy"] + 0.05; flecha = 0.15 + e["curva"] * 0.9
        trazo(d, curva(-ancho / 2, ancho / 2, y, flecha, inclinacion=e["incl"]), 0.78)
        trazo(d, curva(-ancho * 0.2, ancho * 0.2, y + flecha + 0.62, 0.15), 0.3)
    elif visema in ("O", "U"):
        rx, ry = (1.35, 1.65) if visema == "O" else (0.8, 0.95)
        k = e["redondo"]; cy = e["dy"] * 0.6
        pts = [(rx * k * math.cos(t), BOCA_Y + 0.3 + cy + ry * k * math.sin(t)) for t in [2 * math.pi * i / 60 for i in range(60)]]
        mask = Image.new("L", im.size, 0); ImageDraw.Draw(mask).polygon([P(*p) for p in pts], fill=255)
        dentro = Image.new("RGBA", im.size, BOCA_DENTRO)
        if visema == "O": elipse(ImageDraw.Draw(dentro), 0, BOCA_Y + 0.3 + cy - ry * k * 0.62, rx * k * 0.6, 0.3 * k, BLANCO)
        im.paste(dentro, (0, 0), mask)
        trazo(d, pts + [pts[0]], 0.7 if visema == "U" else 0.55)
    else:
        f = VIS_FORMA[visema]; a, b = labios_emo(f, e)
        if f.get("juntos"): boca_dientes_juntos(im, d, a, b)
        elif f.get("sobre_labio"): boca_sobre_labio(im, d, a, b)
        elif f.get("lengua_arriba"): boca_lengua_arriba(im, d, a, b, f["dientes"] * e["dientes"], f["lengua_arriba"])
        else: boca_abierta(im, d, a, b, dientes=f["dientes"] * e["dientes"], lengua=f["lengua"])
    return im

def recortar_v(im_ss):
    (x0, y0), (x1, y1) = P(RECORTE_V["x0"], RECORTE_V["y0"]), P(RECORTE_V["x1"], RECORTE_V["y1"])
    return im_ss.crop((round(x0), round(y0), round(x1), round(y1))).resize(CELDA_V, Image.LANCZOS)

def celda_visema(familia, visema):
    im = celda_visema_cara(familia, visema)
    if im is None: im = celda_boca_ss(EMO_BOCA[familia]["reposo"])
    return recortar_v(im)

def rejilla_visemas():
    filas = FAMILIAS_VISEMA
    im = Image.new("RGBA", (CELDA_V[0] * len(VISEMAS), CELDA_V[1] * len(filas)), (0, 0, 0, 0))
    celdas = {}
    for r, fam in enumerate(filas):
        for c, vis in enumerate(VISEMAS):
            cel = celda_visema(fam, vis); celdas[(fam, vis)] = cel
            im.paste(cel, (c * CELDA_V[0], r * CELDA_V[1]))
    return im, celdas

def hoja_visemas(celdas, salida, piel="medium_nougat", base="barba_corta"):
    escala = 0.45; w, h = round(CELDA_V[0] * escala), round(CELDA_V[1] * escala)
    filas = FAMILIAS_VISEMA; margen = 175
    fondo = Image.new("RGBA", (CELDA[0] * SS, CELDA[1] * SS), PIEL[piel] + (255,))
    b = BASES[base]().resize((CELDA[0] * SS, CELDA[1] * SS), Image.LANCZOS); fondo.alpha_composite(b)
    fondo = recortar_v(fondo)
    img = Image.new("RGB", (margen + len(VISEMAS) * (w + 8) + 8, len(filas) * (h + 8) + 56), (236, 232, 224))
    dr = ImageDraw.Draw(img)
    try: f = ImageFont.truetype("DejaVuSans.ttf", 20)
    except OSError: f = ImageFont.load_default()
    for c, vis in enumerate(VISEMAS): dr.text((margen + 8 + c * (w + 8) + w // 2 - 18, 16), vis, fill=(40, 40, 40), font=f)
    for r, fam in enumerate(filas):
        y = 50 + r * (h + 8); dr.text((12, y + h // 2 - 11), fam, fill=(40, 40, 40), font=f)
        for c, vis in enumerate(VISEMAS):
            cel = fondo.copy(); cel.alpha_composite(celdas[(fam, vis)])
            img.paste(cel.convert("RGB").resize((w, h), Image.LANCZOS), (margen + 8 + c * (w + 8), y))
    img.save(salida)
    return salida

def generar_visemas(dir_salida=DIR, sincronizar=True):
    os.makedirs(dir_salida, exist_ok=True)
    im, celdas = rejilla_visemas()
    ruta_png = os.path.join(dir_salida, "visemas.png")
    ruta_json = os.path.join(dir_salida, "visemas.json")
    im.save(ruta_png)
    mapa_expresiones = {k: v.get("familia_visema", "neutral") for k, v in EMOCIONES.items()}
    meta = dict(version=2, visemas=VISEMAS, emociones=FAMILIAS_VISEMA, mapa_expresiones=mapa_expresiones,
                rejilla=[len(VISEMAS), len(FAMILIAS_VISEMA)], celda_px=list(CELDA_V), recorte_ldu=RECORTE_V,
                px_por_ldu=V_PX_LDU, r_cabeza_ldu=R_CABEZA, ancho_ldu=ANCHO, alto_ldu=ALTO, y0_ldu=Y0,
                boca_y_ldu=BOCA_Y, ojo_x_ldu=OJO_X, ojo_y_ldu=OJO_Y, ceja_y_ldu=CEJA_Y,
                nota="columna = visema, fila = familia emocional (fila 0 arriba)")
    with open(ruta_json, "w", encoding="utf-8") as fh: json.dump(meta, fh, ensure_ascii=False, indent=1)
    h = hoja_visemas(celdas, os.path.join(dir_salida, "hoja_visemas.png"))
    if sincronizar and os.path.isdir(PLUGIN_ASSETS) and os.path.abspath(dir_salida) != os.path.abspath(PLUGIN_ASSETS):
        shutil.copy2(ruta_png, os.path.join(PLUGIN_ASSETS, "visemas.png"))
        shutil.copy2(ruta_json, os.path.join(PLUGIN_ASSETS, "visemas.json"))
    return dict(visemas=ruta_png, hoja=h, celdas=len(celdas), tam=list(im.size))

# ------------------------------------------------------------------ salida y composicion asimetrica
def tira(celdas):
    im = Image.new("RGBA", (CELDA[0], CELDA[1] * len(celdas)), (0, 0, 0, 0))
    for i, c in enumerate(celdas): im.paste(c, (0, i * CELDA[1]))
    return im

def mezclar_mitades(izq, der):
    if izq is der: return izq
    out = izq.copy(); m = CELDA[0] // 2
    out.paste(der.crop((m, 0, CELDA[0], CELDA[1])), (m, 0))
    return out

def desplazar_mirada(im_ojos, mx, my):
    if abs(mx) < 1e-4 and abs(my) < 1e-4: return im_ojos
    dx = round(mx * 0.035 * CELDA[0]); dy = round(-my * 0.035 * CELDA[1])
    out = Image.new("RGBA", CELDA, (0, 0, 0, 0))
    out.paste(im_ojos, (dx, dy))
    return out

def componer_expresion(piel, base, cel, emo_nombre, apertura=0, parpadeo=False):
    r = CAT.resolver(emo_nombre, apertura=apertura, parpadeo=parpadeo)
    im = Image.new("RGBA", CELDA, piel + (255,))
    cejas = mezclar_mitades(cel["cejas"][r["ceja_izq"]], cel["cejas"][r["ceja_der"]])
    ojos = desplazar_mirada(mezclar_mitades(cel["ojos"][r["ojo_izq"]], cel["ojos"][r["ojo_der"]]), r["mirada_x"], r["mirada_y"])
    extra = cel["extras"][r["extra"]]
    boca = cel["bocas"][r["boca"]]
    for capa in (base, extra, cejas, ojos, boca):
        im.alpha_composite(capa)
    return im

def hoja(cel, salida, piel="light_nougat", base="vacia"):
    """Hoja de contactos en 2 columnas de las 31 expresiones (cerrada, hablando y parpadeo)."""
    escala = 0.28; w, h = round(CELDA[0] * escala), round(CELDA[1] * escala)
    nombres = list(EMOCIONES); cols_bloque = 2
    filas_bloque = (len(nombres) + cols_bloque - 1) // cols_bloque
    et_w = 175; bloq_w = et_w + 3 * (w + 8) + 18
    img = Image.new("RGB", (cols_bloque * bloq_w + 16, filas_bloque * (h + 10) + 56), (236, 232, 224))
    d = ImageDraw.Draw(img)
    try: f = ImageFont.truetype("DejaVuSans.ttf", 19)
    except OSError: f = ImageFont.load_default()
    for cb in range(cols_bloque):
        ox = 12 + cb * bloq_w
        for j, t in enumerate(("reposo", "habla", "parpadeo")):
            d.text((ox + et_w + j * (w + 8), 16), t, fill=(40, 40, 40), font=f)
    for idx, emo in enumerate(nombres):
        cb = idx // filas_bloque; fila = idx % filas_bloque
        ox = 12 + cb * bloq_w; y = 48 + fila * (h + 10)
        d.text((ox, y + h // 2 - 11), emo, fill=(30, 30, 30), font=f)
        for j, (ap, pp) in enumerate(((0, False), (2, False), (0, True))):
            c = componer_expresion(PIEL[piel], cel["base"][base], cel, emo, apertura=ap, parpadeo=pp)
            img.paste(c.convert("RGB").resize((w, h), Image.LANCZOS), (ox + et_w + j * (w + 8), y))
    img.save(salida)
    return salida

def generar(dir_salida=DIR, sincronizar=True):
    os.makedirs(dir_salida, exist_ok=True)
    cel = dict(
        cejas={n: celda_cejas(n) for n in CEJAS},
        ojos={n: celda_ojos(n) for n in OJOS},
        bocas={n: celda_boca(n) for n in BOCAS},
        extras={n: celda_extra(n) for n in EXTRAS},
        base={n: f() for n, f in BASES.items()},
    )
    for clave, lista in (("cejas", CEJAS), ("ojos", OJOS), ("bocas", BOCAS), ("extras", EXTRAS)):
        tira([cel[clave][n] for n in lista]).save(os.path.join(dir_salida, f"{clave}.png"))
    for n, im in cel["base"].items(): im.save(os.path.join(dir_salida, f"base_{n}.png"))
    meta = dict(
        version=2, celda=list(CELDA), r_cabeza_ldu=R_CABEZA, ancho_ldu=ANCHO, alto_ldu=ALTO, y0_ldu=Y0,
        ojo_x_ldu=OJO_X, ojo_y_ldu=OJO_Y, ceja_y_ldu=CEJA_Y, boca_y_ldu=BOCA_Y,
        cejas=CEJAS, ojos=OJOS, bocas=BOCAS, extras=EXTRAS, bases=list(BASES),
        emociones=EMOCIONES, parpadeo=PARPADEO, familias_visema=FAMILIAS_VISEMA,
        nota="u: -90..+90 grados (u=0 a la izquierda del espectador, u<0.5 mitad izq, u>=0.5 mitad der); v: fila 0 arriba",
    )
    with open(os.path.join(dir_salida, "caras.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=1)
    h = hoja(cel, os.path.join(dir_salida, "hoja_caras.png"))
    vis = generar_visemas(dir_salida, sincronizar=sincronizar)
    if sincronizar and os.path.isdir(PLUGIN_ASSETS) and os.path.abspath(dir_salida) != os.path.abspath(PLUGIN_ASSETS):
        for arch in ("cejas.png", "ojos.png", "bocas.png", "extras.png", "caras.json"):
            shutil.copy2(os.path.join(dir_salida, arch), os.path.join(PLUGIN_ASSETS, arch))
    return dict(dir=dir_salida, hoja=h, expresiones=len(EMOCIONES), cejas=len(CEJAS), ojos=len(OJOS),
                bocas=len(BOCAS), extras=len(EXTRAS), bases=len(BASES), visemas=vis)

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--salida", default=DIR)
    ap.add_argument("--solo-visemas", action="store_true")
    ap.add_argument("--sin-sincronizar", action="store_true")
    a = ap.parse_args()
    sinc = not a.sin_sincronizar
    print(json.dumps(generar_visemas(a.salida, sinc) if a.solo_visemas else generar(a.salida, sinc), ensure_ascii=False))
