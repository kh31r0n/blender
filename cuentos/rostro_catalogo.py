"""Catalogo facial ampliado y constructor de actores animables en Blender para los personajes de Cuentos Kontari.

Soporta todos los libros y estilos de pintar.py sin alterar cuentos.json, mayores.json ni gigantes.json:
  - 3 a 6 anos (anime, papel, acuarela, cuaderno): 160 protagonistas + 6 secundarios (humanos, perro y pajarita).
  - 7 a 10 anos (tinta, gouache): 160 protagonistas + 6 secundarios en vista 3/4.
  - Amigos gigantes (hojas): 160 protagonistas (proporciones 2,8 cabezas, boca en castano Caoba, iris de parpado a
    parpado, pestanas solo en ninas, cejas sin sombra en la frente) + 5 amigos gigantes (oso, rana, caracol, zorro,
    gato: no hablan, solo sonidos y expresiones) + 3 pequenos (raton, pajarito, mariposa).

Crea en Blender un actor controlable por fotogramas clave CONSTANT (compatible con el adaptador 'kontari' del plugin
LipSync & Expresiones): 12 ojos izquierdos, 12 ojos derechos, 11 cejas izquierdas, 11 cejas derechas, 27 bocas de
expresion, 10 visemas en espanol, 8 extras (rubor, lagrimas, llanto, sudor, ojeras, furia_marca) y pivote de mirada 2D.
"""
import json, math, os, sys
import bpy
from mathutils import Vector

AQUI = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(AQUI)
PLUGIN_NUCLEO = os.path.join(REPO, "lipsync_lego", "lipsync_lego", "nucleo")
for p in (AQUI, PLUGIN_NUCLEO):
    if p not in sys.path: sys.path.insert(0, p)

import catalogo as CAT
import pintar as PI
import trazo as TZ
from cuentos_movimientos import evaluar

TODOS_ESTILOS = tuple(PI.SEP2.keys())
ESTILOS_CERCA = tuple(PI.CERCA) + ("cuaderno",)   # ninos de 2,8 cabezas (3-6, cuaderno y Amigos gigantes)
ANIMALES_GIGANTES = {"oso", "rana", "caracol", "zorro", "gato"}
ANIMALES_TODOS = ANIMALES_GIGANTES | {"perro", "pajarita", "raton", "pajarito", "mariposa"}
ANIMALES_SIN_HABLA = ANIMALES_GIGANTES | {"mariposa"}

# ------------------------------------------------------------------ rasgos parametricos en Capa2 (ninos y adultos)
def _ojo_curva(tipo, cx, cy, k_persp, es_cerca=True, chica=False, iris="Caoba"):
    """Ojo en Capa2. Respeta iris grande de parpado a parpado y pestanas solo en ninas en estilos de 2,8 cabezas."""
    s = 1 if k_persp >= 0 else -1
    k = abs(k_persp)
    lin = dict(c="Caoba", m=0, n=12) if es_cerca else dict(c="tinta", m="tinta")
    escala = 1.22 if es_cerca else 1.0
    X = lambda ps: [(cx + x * k * s * escala, cy + y * escala) for x, y in ps]

    if tipo == "cerrados":
        q = [TZ.T(X([(-2.7, .3), (-1.4, -.9), (.2, -1.2), (1.8, -.8), (2.7, .3)]), w=.78 * escala, ini=.35, fin=.35, **lin)]
        if not es_cerca or chica:
            q += [TZ.T(X([(-2.4, -.4), (-3.3, -1.1)]), w=.38 * escala, ini=.8, fin=0, **lin)]
        return q
    if tipo in ("felices", "guino"):
        ang = 0.25 if tipo == "guino" else 0.0
        q = [TZ.T(X([(-2.7, -0.9), (-1.5, 0.8), (0.1, 1.45), (1.8, 0.7 + ang), (2.7, -0.8 + ang)]), w=.84 * escala, ini=.35, fin=.35, **lin)]
        if tipo == "guino":
            q.append(TZ.T(X([(2.3, -0.4), (3.4, 0.2)]), w=.42 * escala, ini=.8, fin=0, **lin))
        return q
    if tipo == "apretados":
        p_in = 1.9 if s > 0 else -1.9
        p_out = -2.3 if s > 0 else 2.3
        return [TZ.T([(cx + p_out * k * escala, cy + 1.3 * escala), (cx + p_in * k * escala, cy), (cx + p_out * k * escala, cy - 1.3 * escala)],
                     w=.82 * escala, ini=.35, fin=.35, **lin)]

    ap = {"normales": 1.0, "grandes": 1.16, "brillantes": 1.15, "pequenos": 0.82,
          "medio": 0.68, "entornados": 0.72, "cansados": 0.76, "furia": 0.82}.get(tipo, 1.0)
    r_ir = 0.56 if tipo == "pequenos" else (1.06 if tipo == "brillantes" else 1.0)

    if es_cerca:
        bl = TZ.O(cx, cy, 3.25 * k, 3.7 * ap, "Flor crema", 3, 0, 32)
        R = (2.62 * k * r_ir, 3.42 * min(1.04, ap) * r_ir)
        ix, iy = cx + .52 * k, cy - 0.15
        q = [bl,
             TZ.recorta(TZ.O(ix, iy, *R, "Caoba", 0, 0, 32), bl),
             TZ.recorta(TZ.O(ix, iy - R[1] * .48, R[0] * .72, R[1] * .38, "Barro viejo", 1, 0, 22), bl),
             TZ.O(ix - .78 * k, iy + 1.15 * r_ir, .92 * k, 1.02, "Flor blanca", 3, 0, 18),
             TZ.O(ix + .95 * k, iy - 1.1 * r_ir, .42 * k, .45, "Flor blanca", 3, 0, 12)]
        if tipo == "brillantes":
            q.append(TZ.O(ix + .35 * k, iy + 1.35, .48 * k, .50, "Flor blanca", 3, 0, 12))
        if tipo in ("cansados", "entornados", "furia"):
            incl = -1.2 * s if tipo == "furia" else (0.9 * s if tipo == "cansados" else 0.0)
            q.append(TZ.recorta(TZ.F([(cx - 4.5 * k, cy + 5.5), (cx + 4.5 * k, cy + 5.5),
                                      (cx + 4.2 * k, cy + 1.1 + incl), (cx - 4.2 * k, cy + 1.1 - incl)], "piel", 1), bl))
        q.append(TZ.T(X([(-2.95, .15), (-2.3, 1.9 * ap), (-1.0, 2.9 * ap), (.3, 3.15 * ap), (1.8, 2.6 * ap), (2.75, 1.15)]),
                      w=1.12 * max(0.75, k), ini=.55, fin=.2, **lin))
        if chica and tipo not in ("cansados", "furia"):
            q += [TZ.T(X([(-2.65, 1.0), (-3.9, 1.6)]), w=.58, ini=.9, fin=0, **lin),
                  TZ.T(X([(-2.1, 2.15 * ap), (-3.15, 2.95 * ap)]), w=.52, ini=.9, fin=0, **lin)]
        return q

    # 7 a 10 (tinta / gouache)
    cae = {"cansados": -.55, "furia": .6, "entornados": .15}.get(tipo, 0.0)
    bl = TZ.F(X([(-2.55, -.35), (-1.9, 1.35 * ap), (0.0, 2.25 * ap), (1.75, 1.55 * ap),
                 (2.4, -.1), (1.6, -1.75 * min(1, ap + .2)), (0.0, -2.25 * min(1, ap + .2)), (-1.65, -1.75 * min(1, ap + .2))]), "Flor blanca", 3)
    ir = [
        TZ.recorta(TZ.O(cx + .32 * k, cy - .02, 1.75 * k * r_ir, 2.15 * r_ir, "tinta", 1), bl),
        TZ.recorta(TZ.O(cx + .32 * k, cy - .06, 1.5 * k * r_ir, 1.88 * r_ir, iris, 1), bl),
        TZ.recorta(TZ.O(cx + .36 * k, cy - .8, 1.2 * k * r_ir, 1.1 * r_ir, iris, 3), bl),
        TZ.recorta(TZ.O(cx + .36 * k, cy + .15, .82 * k * r_ir, 1.12 * r_ir, "tinta", "tinta"), bl),
    ]
    q = [bl, *ir,
         TZ.O(cx - .3 * k, cy + 0.95, .58 * k, .62, "Flor blanca", 3),
         TZ.O(cx + .95 * k, cy - 0.9, .3 * k, .3, "Flor blanca", 3),
         TZ.T(X([(-3.05, -.55 + cae * -.2), (-2.05, 1.45 * ap), (0, 2.45 * ap), (1.95, 1.7 * ap + cae * .4), (2.75, .05 + cae)]),
              w=.95 * max(0.75, k), ini=.25, fin=.25)]
    if tipo == "brillantes":
        q.append(TZ.O(cx + .45 * k, cy + 1.05, .36 * k, .38, "Flor blanca", 3))
    return q

def _ceja_curva(tipo, lado, pts_base, ancho=0.9, esc_y=1.0):
    if tipo == "escepticas":
        tipo = "bajas_serias" if lado < 0 else "sorprendidas"
    d_ext, d_med, d_int, gw = {
        "neutras":      (0.0, 0.0, 0.0, 1.0),
        "alegres":      (0.5, 0.8, 0.5, 1.0),
        "tristes":      (-0.9, 0.2, 1.3, 1.0),
        "enfadadas":    (0.7, -0.2, -1.3, 1.12),
        "sorprendidas": (1.3, 1.7, 1.2, 1.0),
        "preocupadas":  (-0.7, 0.6, 1.5, 1.0),
        "furia":        (1.0, -0.4, -1.8, 1.28),
        "bajas_serias": (-0.6, -0.7, -0.8, 1.1),
        "altas_suaves": (0.8, 1.2, 0.9, 0.92),
        "contraidas":   (-0.5, -0.2, 1.1, 1.12),
    }.get(tipo, (0.0, 0.0, 0.0, 1.0))
    (x0, y0), (x1, y1), (x2, y2) = pts_base
    if lado < 0:
        pts = [(x0, y0 + d_ext * esc_y), (x1, y1 + d_med * esc_y), (x2, y2 + d_int * esc_y)]
        ini, fin = 0.25, 0.45
    else:
        pts = [(x0, y0 + d_int * esc_y), (x1, y1 + d_med * esc_y), (x2, y2 + d_ext * esc_y)]
        ini, fin = 0.45, 0.25
    return [TZ.T(pts, "pelo", ancho * gw, 1, ini, fin, 12)]

def _boca_curva(nombre, cx, cy, esc=1.0, es_cerca=True):
    lin = dict(c="Caoba", m=0, n=12) if es_cerca else {}
    P = lambda xs: [(cx + x * esc, cy + y * esc) for x, y in xs]
    lw = 0.56 * esc

    if nombre in ("reposo", "neutral_cerrada"):
        return [TZ.T(P([(-2.4, 0.4), (-1.1, -0.3), (0.3, -0.4), (1.8, -0.2), (2.6, 0.35)]), w=lw, ini=.3, fin=.3, **lin)]
    if nombre == "MBP":
        return [TZ.T(P([(-2.3, 0.0), (0.0, -0.1), (2.3, 0.0)]), w=lw * 1.18, ini=.35, fin=.35, **lin)]
    if nombre == "FV":
        return [TZ.F(P([(-2.3, 0.5), (0.0, 0.6), (2.3, 0.5), (2.0, -0.6), (-2.0, -0.6)]), "Flor blanca", 3),
                TZ.T(P([(-2.5, 0.5), (0.0, 0.65), (2.5, 0.5)]), w=lw * 0.9, ini=.3, fin=.3, **lin)]
    if nombre in ("A", "neutral_abierta"):
        return [TZ.F(P([(-2.4, 0.7), (0.0, 1.0), (2.5, 0.65), (2.1, -1.6), (0.1, -2.4), (-1.9, -1.5)]), "Granate", 0),
                TZ.F(P([(-1.9, 0.65), (0.0, 0.9), (2.0, 0.6), (1.7, 0.0), (-1.6, 0.05)]), "Flor blanca", 3),
                TZ.O(cx + 0.1 * esc, cy - 1.5 * esc, 1.3 * esc, 0.6 * esc, "Coral", 2)]
    if nombre in ("E", "neutral_media"):
        return [TZ.F(P([(-2.6, 0.55), (0.0, 0.8), (2.6, 0.5), (2.2, -0.95), (0.0, -1.4), (-2.1, -0.9)]), "Granate", 0),
                TZ.F(P([(-2.0, 0.5), (0.0, 0.72), (2.0, 0.48), (1.7, -0.05), (-1.7, -0.05)]), "Flor blanca", 3)]
    if nombre in ("I", "C", "dientes_apretados"):
        w = 3.1 if nombre == "dientes_apretados" else 2.6
        return [TZ.F(P([(-w, 0.55), (0.0, 0.65), (w, 0.55), (w * 0.88, -0.75), (0.0, -0.9), (-w * 0.88, -0.75)]), "Flor blanca", 3),
                TZ.T(P([(-w * 0.85, -0.1), (w * 0.85, -0.1)]), w=lw * 0.55, **lin)]
    if nombre == "L":
        return [TZ.F(P([(-2.2, 0.65), (0.0, 0.9), (2.2, 0.6), (1.9, -1.2), (0.0, -1.75), (-1.8, -1.2)]), "Granate", 0),
                TZ.O(cx, cy - 0.3 * esc, 1.1 * esc, 0.65 * esc, "Coral", 2),
                TZ.F(P([(-1.8, 0.6), (0.0, 0.82), (1.8, 0.55), (1.5, 0.05), (-1.5, 0.05)]), "Flor blanca", 3)]
    if nombre in ("O", "o_media", "o_grande"):
        s = 1.25 if nombre == "o_grande" else 1.0
        return [TZ.O(cx, cy - 0.3 * esc, 1.45 * esc * s, 1.75 * esc * s, "Granate", 0),
                TZ.O(cx, cy - 1.1 * esc * s, 0.85 * esc * s, 0.5 * esc * s, "Coral", 2)]
    if nombre in ("U", "o_pequena", "suspiro"):
        return [TZ.O(cx, cy - 0.2 * esc, 0.95 * esc, 1.15 * esc, "Granate", 0)]
    if nombre in ("sonrisa_cerrada", "sonrisa_tierna"):
        w = 2.1 if nombre == "sonrisa_tierna" else 3.2
        return [TZ.T(P([(-w, 0.8), (-w * .5, -0.35), (0.0, -0.75), (w * .5, -0.35), (w, 0.75)]), w=lw, ini=.3, fin=.3, **lin)]
    if nombre in ("sonrisa_media", "sonrisa_abierta", "risa_abierta"):
        s = 1.22 if nombre == "risa_abierta" else 1.0
        return [TZ.F(P([(-3.4 * s, 1.1), (0.0, 0.65), (3.4 * s, 1.1), (2.9 * s, -1.1 * s), (0.0, -2.3 * s), (-2.8 * s, -1.1 * s)]), "Granate", 0),
                TZ.F(P([(-2.8 * s, 0.9), (0.0, 0.55), (2.8 * s, 0.9), (2.4 * s, 0.0), (0.0, -0.2), (-2.4 * s, 0.0)]), "Flor blanca", 3),
                TZ.O(cx, cy - 1.5 * esc * s, 1.7 * esc * s, 0.75 * esc * s, "Coral", 2),
                TZ.T(P([(-3.7 * s, 1.3), (0.0, 0.65), (3.7 * s, 1.3)]), w=lw * 0.85, ini=.35, fin=.35, **lin)]
    if nombre in ("triste_cerrada", "enfado_cerrada", "puchero"):
        w = 1.7 if nombre == "puchero" else 2.3
        return [TZ.T(P([(-w, -0.75), (-w * .45, 0.25), (w * .45, 0.25), (w, -0.75)]), w=lw, ini=.3, fin=.3, **lin)]
    if nombre in ("triste_media", "triste_abierta", "llanto_abierto", "enfado_media", "enfado_abierta"):
        s = 1.2 if nombre in ("llanto_abierto", "enfado_abierta") else 0.95
        return [TZ.F(P([(-2.5 * s, -0.2), (0.0, 0.45), (2.5 * s, -0.2), (2.8 * s, -1.9 * s), (0.0, -1.5 * s), (-2.8 * s, -1.9 * s)]), "Granate", 0),
                TZ.O(cx, cy - 1.35 * esc * s, 1.3 * esc * s, 0.55 * esc * s, "Coral", 2)]
    if nombre in ("sonrisa_ladeada", "sonrisa_izquierda"):
        s = 1 if nombre == "sonrisa_ladeada" else -1
        return [TZ.T(P([(-2.4, 0.1 - 0.55 * s), (-0.6, -0.35), (1.1, -0.1 + 0.35 * s), (2.6, 0.55 + 0.55 * s)]), w=lw, ini=.3, fin=.3, **lin)]
    if nombre in ("ondulada", "mueca_asco"):
        return [TZ.T(P([(-2.5, -0.2), (-1.2, 0.45), (0.2, -0.35), (1.5, 0.35), (2.5, -0.25)]), w=lw, ini=.3, fin=.3, **lin)]
    if nombre == "recta_seria":
        return [TZ.T(P([(-2.2, -0.05), (0.0, 0.0), (2.2, -0.1)]), w=lw, ini=.3, fin=.3, **lin)]
    if nombre == "lengua_fuera":
        return [TZ.O(cx + 0.6 * esc, cy - 1.0 * esc, 1.15 * esc, 1.35 * esc, "Coral", 2),
                TZ.T(P([(-2.7, 0.7), (-1.2, -0.3), (0.3, -0.55), (1.8, -0.25), (2.8, 0.65)]), w=lw, ini=.3, fin=.3, **lin)]
    return [TZ.T(P([(-2.4, 0.4), (0.0, -0.35), (2.5, 0.35)]), w=lw, ini=.3, fin=.3, **lin)]

def _extra_curva(nombre, oi, od, bx, by, esc=1.0):
    if nombre == "ninguno": return []
    (x1, y1), (x2, y2) = oi[:2], od[:2]
    ym = 0.5 * (y1 + by)
    if nombre in ("rubor", "rubor_intenso"):
        s = 1.32 if nombre == "rubor_intenso" else 1.0
        q = [TZ.O(x1 - 3.6 * esc, ym - 0.6 * esc, 3.6 * esc * s, 2.3 * esc * s, "Coral", "rubor", -6),
             TZ.O(x2 + 2.2 * esc, ym - 0.4 * esc, 2.3 * esc * s, 2.1 * esc * s, "Coral", "rubor", 6)]
        if nombre == "rubor_intenso":
            q += [TZ.T([(x1 - 4.2 * esc + d, ym - 1.0 * esc), (x1 - 3.4 * esc + d, ym + 0.1 * esc)], "Coral", .35 * esc, 1)
                  for d in (-1.0 * esc, 0.4 * esc)]
        return q
    if nombre == "lagrimas":
        return [TZ.O(x1 - 1.8 * esc, y1 - 2.1 * esc, 1.05 * esc, 1.45 * esc, "Azul cielo", 2),
                TZ.O(x2 + 1.4 * esc, y2 - 2.0 * esc, 0.88 * esc, 1.3 * esc, "Azul cielo", 2)]
    if nombre == "llanto":
        return [TZ.T([(x1 - 1.6 * esc, y1 - 1.6 * esc), (x1 - 2.1 * esc, ym - 1.5 * esc), (x1 - 1.8 * esc, by - 1.5 * esc)], "Azul cielo", 1.15 * esc, 2),
                TZ.T([(x2 + 1.3 * esc, y2 - 1.6 * esc), (x2 + 1.7 * esc, ym - 1.4 * esc), (x2 + 1.5 * esc, by - 1.4 * esc)], "Azul cielo", 0.95 * esc, 2)]
    if nombre == "sudor":
        sx, sy = x1 - 5.2 * esc, y1 + 4.8 * esc
        return [TZ.F([(sx, sy + 2.8 * esc, 1), (sx + 1.6 * esc, sy - 0.6 * esc), (sx, sy - 1.8 * esc), (sx - 1.6 * esc, sy - 0.6 * esc)], "Azul cielo", 2),
                TZ.O(sx - 0.35 * esc, sy - 0.4 * esc, 0.4 * esc, 0.6 * esc, "Flor blanca", 3)]
    if nombre == "ojeras":
        return [TZ.T([(x1 - 2.1 * esc, y1 - 2.3 * esc), (x1, y1 - 2.9 * esc), (x1 + 1.9 * esc, y1 - 2.2 * esc)], "Violeta", .38 * esc, 1),
                TZ.T([(x2 - 1.6 * esc, y2 - 2.2 * esc), (x2, y2 - 2.7 * esc), (x2 + 1.5 * esc, y2 - 2.1 * esc)], "Violeta", .32 * esc, 1)]
    if nombre == "furia_marca":
        fx, fy = x1 - 4.4 * esc, y1 + 6.2 * esc
        return [TZ.T([(fx - 1.6 * esc, fy - 0.5 * esc), (fx - 0.4 * esc, fy - 0.5 * esc), (fx - 0.4 * esc, fy - 1.7 * esc)], "Rojo colonial", .48 * esc, 1),
                TZ.T([(fx + 1.6 * esc, fy + 0.5 * esc), (fx + 0.4 * esc, fy + 0.5 * esc), (fx + 0.4 * esc, fy + 1.7 * esc)], "Rojo colonial", .48 * esc, 1)]
    return []

def _mapear_cara_animal(caras_dict):
    claves = list(caras_dict.keys())
    def elegir(*cands):
        for c in cands:
            if c in caras_dict: return c
        return claves[0]
    por_exp = {
        "neutral": elegir("normal"),
        "alegre": elegir("feliz", "normal"),
        "emocionado": elegir("feliz", "normal"),
        "risa": elegir("feliz", "sonido", "normal"),
        "guino": elegir("feliz", "normal"),
        "guino_complice": elegir("feliz", "curiosa", "normal"),
        "ternura": elegir("tierna", "dormida", "feliz", "normal"),
        "timido": elegir("tierna", "triste", "normal"),
        "orgulloso": elegir("feliz", "firme", "normal"),
        "picaro": elegir("feliz", "curiosa", "normal"),
        "triste": elegir("triste", "normal"),
        "llanto": elegir("triste", "sonido", "normal"),
        "suplica": elegir("triste", "curiosa", "normal"),
        "asustado": elegir("sorpresa", "curiosa", "triste", "normal"),
        "panico": elegir("sorpresa", "sonido", "curiosa", "normal"),
        "dolor": elegir("dormida", "triste", "normal"),
        "enfadado": elegir("firme", "sonido", "triste", "normal"),
        "furia": elegir("sonido", "firme", "normal"),
        "asco": elegir("triste", "firme", "normal"),
        "serio": elegir("firme", "normal"),
        "concentrado": elegir("firme", "curiosa", "normal"),
        "sorprendido": elegir("sorpresa", "curiosa", "sonido", "normal"),
        "curioso": elegir("curiosa", "sorpresa", "normal"),
        "duda": elegir("curiosa", "sorpresa", "normal"),
        "sarcasmo": elegir("firme", "tierna", "normal"),
        "confundido": elegir("curiosa", "sorpresa", "triste", "normal"),
        "susurro": elegir("curiosa", "tierna", "normal"),
        "misterioso": elegir("firme", "curiosa", "normal"),
        "cansado": elegir("triste", "dormida", "normal"),
        "dormido": elegir("dormida", "duerme", "tierna", "normal"),
        "aliviado": elegir("tierna", "dormida", "feliz", "normal"),
    }
    por_vis = {
        "reposo": elegir("normal"),
        "MBP": elegir("normal", "dormida"),
        "FV": elegir("habla", "sonido", "normal"),
        "A": elegir("sonido", "habla", "feliz", "normal"),
        "E": elegir("habla", "sonido", "normal"),
        "I": elegir("feliz", "habla", "normal"),
        "O": elegir("curiosa", "sorpresa", "sonido", "normal"),
        "U": elegir("curiosa", "sorpresa", "normal"),
        "L": elegir("habla", "sonido", "normal"),
        "C": elegir("firme", "habla", "normal"),
    }
    return por_exp, por_vis, elegir("dormida", "duerme", "tierna", "normal")

def _malla_capa2(formas, roles, estilo, sat, nombre, col, semilla=10):
    c = PI.Capa2(estilo, sat)
    for j, fm in enumerate(formas):
        c.forma(fm, roles.get(fm["c"], fm["c"]), semilla=semilla + j)
    o, _, _ = c.hecho(nombre, col)
    return o

def crear_actor_kontari(quien, estilo="hojas", pose="quieto", nombre=None, coleccion=None, preparar_escena=False):
    """Construye en Blender un personaje de Kontari (protagonista dict o id de secundario/animal) en cualquiera de los
    estilos de pintar.py (anime, papel, acuarela, cuaderno, tinta, gouache, hojas), listo para animar con claves CONSTANT."""
    if estilo not in TODOS_ESTILOS:
        raise ValueError(f"Estilo Kontari desconocido: {estilo} (esperado uno de {TODOS_ESTILOS})")
    es_cerca = estilo in ESTILOS_CERCA

    if preparar_escena:
        PI.escena2(estilo, 1280, 720, muestras=16, transparente=False)

    sc = bpy.context.scene
    D = PI.datos(estilo)
    es_amigo = isinstance(quien, str) and quien in D.get("amigos", {})
    clave = quien if isinstance(quien, str) else "-".join(quien[k] for k in ("genero", "piel", "peinado", "ropa"))
    etiqueta = nombre or clave.replace("-", "_")

    col = coleccion or bpy.data.collections.new(f"CU {etiqueta}")
    if col.name not in sc.collection.children and coleccion is None:
        sc.collection.children.link(col)

    raiz = bpy.data.objects.new(f"CU_{etiqueta}", None)
    raiz.empty_display_type = 'PLAIN_AXES'; raiz.empty_display_size = 12.0
    col.objects.link(raiz)

    no_habla = isinstance(quien, str) and quien in ANIMALES_SIN_HABLA
    sat = {"tinta": .62}.get(estilo, 1.0)

    amigo = D.get("amigos", {}).get(quien) if es_amigo else None
    poses_disp = (amigo or D)["poses"]
    pose_uso = pose if pose in poses_disp else "quieto"
    p_info = poses_disp[pose_uso]

    if amigo:
        q = amigo["cuerpos"][p_info["cuerpo"]]; roles = {}; grupos_base = [q["piezas"]]
    elif isinstance(quien, str):
        q = D["secundarios"][quien]; roles = {"piel": q["piel"], "pelo": q["pelo"]}
        cuerpo_sec = q.get("piezas") or q.get("base") or {}
        grupos_base = [cuerpo_sec, q.get("extra", {})]
    else:
        q = D["protagonista"][quien["genero"]]; pe = q["peinados"][quien["peinado"]]
        roles = {"piel": D["pieles"][quien["piel"]]["color"], "pelo": pe["colores"][quien["piel"]]}
        grupos_base = [q["base"], p_info.get("extra", {}), q["ropas"][quien["ropa"]]["piezas"], pe["piezas"]]

    huesos = q["huesos"]; padres = D["padres"]; capas_def = q["capas"]
    clip = D["movimientos"][(amigo or q)["set"]][pose_uso]["pistas"]

    # Pivotes de huesos en la pose elegida (t = 0)
    mov0 = evaluar(clip, 0.0)
    pivotes = {}
    for h_nom in huesos:
        piv = bpy.data.objects.new(f"{etiqueta}_h_{h_nom}", None)
        piv.empty_display_type = 'ARROWS'; piv.empty_display_size = 3.0
        col.objects.link(piv); pivotes[h_nom] = piv
    for h_nom, piv in pivotes.items():
        pa = padres.get(h_nom)
        ox, oy = huesos[h_nom]
        px, py = huesos[pa] if pa else (0.0, 0.0)
        v = mov0.get(h_nom, {})
        piv.parent = pivotes[pa] if pa else raiz
        piv.location = Vector((ox - px + v.get("x", 0.0), 0.0, oy - py + v.get("y", 0.0)))
        piv.rotation_euler = (0.0, math.radians(-v.get("r", 0.0)), 0.0)
        if "sy" in v and pa:
            piv.scale = (1.0, 1.0, v["sy"])

    piv_ojos_padre = pivotes.get("ojos") or pivotes["cabeza"]
    piv_mirada = bpy.data.objects.new(f"{etiqueta}_mirada", None)
    piv_mirada.empty_display_type = 'SPHERE'; piv_mirada.empty_display_size = 2.0
    col.objects.link(piv_mirada); piv_mirada.parent = piv_ojos_padre

    an = {"perro": 34, "pajarita": 15, "panadero": 30, "abuela": 26, "hermanita": 16,
          "oso": 92, "rana": 86, "caracol": 104, "zorro": 74, "gato": 72,
          "raton": 16, "pajarito": 15, "mariposa": 12}.get(clave, 20)
    som = PI.mancha_suelo(estilo, an, col, f"{etiqueta}_sombra")
    som.visible_shadow = False; som.parent = raiz; som.location = (0, 1.0, 1.0)

    sep = PI.SEP2[estilo]; pega = PI.PEGA2
    fondo = 0.0; prof = {}; tiene_capas = False
    for i, cp in enumerate(capas_def):
        cn = cp["n"]; hb = cp["h"]
        formas = [fm for g in grupos_base for fm in g.get(cn, [])]
        if cn in ("ojos", "boca"):
            if tiene_capas:
                fondo += max(0.12, sep * pega.get(cn, 0.12))
            prof[cn] = fondo
            fondo += 0.22
            tiene_capas = True
            continue
        if not formas:
            continue
        if tiene_capas:
            fondo += max(0.12, sep * pega.get(cn, 1.0) * (0.4 if es_cerca and cn == "pelo" else 1.0))
        prof[cn] = fondo
        ox, oy = huesos[hb]
        formas_loc = TZ.grupo(formas, dx=-ox, dy=-oy)
        o = _malla_capa2(formas_loc, roles, estilo, sat, f"{etiqueta}_{cn}", col, semilla=i * 100)
        gr = float(o.get("grueso", 0.18))
        o.parent = pivotes[hb]
        o.location = (0.0, -fondo, 0.0)
        fondo += gr
        tiene_capas = True

    z_cabeza = prof.get("cabeza", 4.0)
    z_ojos = prof.get("ojos", z_cabeza + 0.35)
    z_boca = prof.get("boca", z_ojos + 0.25)
    z_extra = z_ojos - 0.06
    z_cejas = z_ojos + 0.08

    libro = "gigantes" if estilo in PI.GIGANTES else ("7_10" if estilo in PI.MAYORES else "3_6")
    registro = dict(
        estilo=estilo, libro=libro, clave=clave, no_habla=no_habla, pivote_mirada=piv_mirada.name,
        escala_mirada=0.82, modo="modular",
        ojo_izq={}, ojo_der={}, ceja_izq={}, ceja_der={}, bocas={}, visemas={}, extras={},
        caras_animal={}, mapa_animal_exp={}, mapa_animal_vis={}, parpadeo_animal="",
    )

    def registrar_variante(formas, hueso_destino, z_prof, nombre_obj, sin_sombra=False, usar_pivote_mirada=False):
        if not formas: return None
        ox, oy = huesos[hueso_destino]
        floc = TZ.grupo(formas, dx=-ox, dy=-oy)
        ob = _malla_capa2(floc, roles, estilo, sat, nombre_obj, col, semilla=700)
        if sin_sombra:
            ob.visible_shadow = False
        ob.parent = piv_mirada if usar_pivote_mirada else pivotes[hueso_destino]
        ob.location = (0.0, -z_prof, 0.0)
        ob.hide_render = True; ob.hide_viewport = True
        return ob.name

    # ---- Animales (amigos gigantes, perro, pajarita, raton, pajarito, mariposa)
    if isinstance(quien, str) and (es_amigo or quien in ANIMALES_TODOS):
        registro["modo"] = "animal"
        caras_src = q["caras"]
        por_exp, por_vis, clave_parp = _mapear_cara_animal(caras_src)
        registro["mapa_animal_exp"] = por_exp
        registro["mapa_animal_vis"] = por_vis
        registro["parpadeo_animal"] = clave_parp
        for c_key, capas_cara in caras_src.items():
            objs_key = []
            for capa_n, formas_c in capas_cara.items():
                if not formas_c: continue
                hb = next((cp["h"] for cp in capas_def if cp["n"] == capa_n), "cabeza")
                zp = prof.get(capa_n, z_ojos) + 0.14
                usa_mir = (capa_n == "ojos" and hb == "ojos")
                nom_o = registrar_variante(formas_c, hb, zp, f"{etiqueta}_cara_{c_key}_{capa_n}",
                                           sin_sombra=True, usar_pivote_mirada=usa_mir)
                if nom_o: objs_key.append(nom_o)
            registro["caras_animal"][c_key] = objs_key
        ox_a, oy_a = huesos.get("ojos", huesos["cabeza"])
        bx_a, by_a = huesos.get("boca", (ox_a, oy_a - 10))
        esc_a = 2.2 if es_amigo else 0.75
        for ex in CAT.EXTRAS:
            if ex == "ninguno": continue
            f_ex = _extra_curva(ex, (ox_a - 8 * esc_a, oy_a), (ox_a + 8 * esc_a, oy_a), bx_a, by_a, esc=esc_a)
            nom_o = registrar_variante(f_ex, "cabeza", z_ojos + 0.45, f"{etiqueta}_extra_{ex}", sin_sombra=True)
            if nom_o: registro["extras"][ex] = nom_o

    # ---- Humanos (protagonistas y secundarios: abuela, panadero, amigo, hermanita) en cualquier estilo
    else:
        chica = (quien.get("genero") == "nina") if isinstance(quien, dict) else (quien in ("abuela", "hermanita"))
        cx_h, cy_h = huesos["cabeza"]
        ox_h, oy_h = huesos["ojos"]
        bx_h, by_h = huesos["boca"]

        if es_cerca:
            # Referencia de gigantes.py / definicion.py (2,8 cabezas): cabeza (0.6, 65), ojos (5.2, 78.4), boca (5.8, 70)
            kc = (oy_h - cy_h) / (78.4 - 65.0)
            def TC(x, y):
                return (cx_h + (x - 0.6) * kc, cy_h + (y - 65.0) * kc)
            oi = (*TC(-0.6, 78.4), 1.0 * kc)
            od = (*TC(11.2, 78.5), -0.86 * kc)
            ceja_pts_i = [TC(-4.0, 84.3), TC(-2.2, 85.5), TC(1.9, 85.2)]
            ceja_pts_d = [TC(9.0, 85.2), TC(11.4, 85.6), TC(13.7, 84.4)]
            bx, by = bx_h, by_h
            besc = 1.16 * kc
            ceja_w = 1.08 * kc
        else:
            # Referencia de mayores.py (7 a 10): cabeza (-0.8, 95.5), ojos (4.0, 106.0), boca (5.0, 98.6)
            kc = (oy_h - cy_h) / (106.0 - 95.5)
            def T7(x, y):
                return (cx_h + (x - (-0.8)) * kc, cy_h + (y - 95.5) * kc)
            oi = (*T7(-0.35, 106.0), 1.0 * kc)
            od = (*T7(7.35, 106.1), 0.74 * kc)
            ceja_pts_i = [T7(-3.6, 110.6), T7(-0.6, 112.0), T7(2.4, 111.5)]
            ceja_pts_d = [T7(5.9, 111.6), T7(7.9, 111.9), T7(9.7, 110.6)]
            bx, by = bx_h, by_h
            besc = 0.95 * kc
            ceja_w = 0.85 * kc

        registro["escala_mirada"] = round(0.78 * kc, 3)

        for t_ojo in CAT.OJOS:
            n_i = registrar_variante(_ojo_curva(t_ojo, oi[0], oi[1], oi[2], es_cerca=es_cerca, chica=chica),
                                     "ojos", z_ojos, f"{etiqueta}_ojoI_{t_ojo}", sin_sombra=True, usar_pivote_mirada=True)
            n_d = registrar_variante(_ojo_curva(t_ojo, od[0], od[1], od[2], es_cerca=es_cerca, chica=chica),
                                     "ojos", z_ojos, f"{etiqueta}_ojoD_{t_ojo}", sin_sombra=True, usar_pivote_mirada=True)
            if n_i: registro["ojo_izq"][t_ojo] = n_i
            if n_d: registro["ojo_der"][t_ojo] = n_d
        for t_ceja in CAT.CEJAS:
            n_i = registrar_variante(_ceja_curva(t_ceja, -1, ceja_pts_i, ancho=ceja_w, esc_y=kc),
                                     "cabeza", z_cejas, f"{etiqueta}_cejaI_{t_ceja}", sin_sombra=True)
            n_d = registrar_variante(_ceja_curva(t_ceja, +1, ceja_pts_d, ancho=ceja_w * 0.88, esc_y=kc),
                                     "cabeza", z_cejas, f"{etiqueta}_cejaD_{t_ceja}", sin_sombra=True)
            if n_i: registro["ceja_izq"][t_ceja] = n_i
            if n_d: registro["ceja_der"][t_ceja] = n_d
        for t_boca in CAT.BOCAS:
            nb = registrar_variante(_boca_curva(t_boca, bx, by, esc=besc, es_cerca=es_cerca),
                                    "boca", z_boca, f"{etiqueta}_boca_{t_boca}", sin_sombra=True)
            if nb: registro["bocas"][t_boca] = nb
        for t_vis in CAT.VISEMAS:
            nv = registrar_variante(_boca_curva(t_vis, bx, by, esc=besc, es_cerca=es_cerca),
                                    "boca", z_boca, f"{etiqueta}_visema_{t_vis}", sin_sombra=True)
            if nv: registro["visemas"][t_vis] = nv
        for t_ex in CAT.EXTRAS:
            if t_ex == "ninguno": continue
            ne = registrar_variante(_extra_curva(t_ex, oi, od, bx, by, esc=besc),
                                    "cabeza", z_extra, f"{etiqueta}_extra_{t_ex}", sin_sombra=True)
            if ne: registro["extras"][t_ex] = ne

    raiz["kontari_personaje"] = json.dumps(registro, ensure_ascii=False)
    raiz["kontari_no_habla"] = bool(no_habla)
    aplicar_estado_puntual(raiz, CAT.resolver("neutral"))
    return raiz

def aplicar_estado_puntual(raiz, rasgos, visema=None):
    reg = json.loads(raiz["kontari_personaje"])
    piv = bpy.data.objects.get(reg["pivote_mirada"])
    esc_m = float(reg.get("escala_mirada", 0.8))
    if piv is not None:
        piv.location = (rasgos["mirada_x"] * esc_m, 0.0, rasgos["mirada_y"] * esc_m * 0.65)

    def activar_uno(mapa, clave_activa):
        for k, nom in mapa.items():
            o = bpy.data.objects.get(nom)
            if o is not None:
                oculto = (k != clave_activa)
                o.hide_render = oculto; o.hide_viewport = oculto

    activar_uno(reg["extras"], rasgos["extra"])

    if reg["modo"] == "animal":
        if rasgos["ojo_izq"] == "cerrados" and rasgos["ojo_der"] == "cerrados":
            ck = reg["parpadeo_animal"]
        elif visema and not reg["no_habla"]:
            ck = reg["mapa_animal_vis"].get(visema, "normal")
        elif visema and reg["no_habla"]:
            ck = reg["mapa_animal_vis"].get("A" if visema not in ("reposo", "MBP") else "reposo",
                                            reg["mapa_animal_exp"].get(rasgos["expresion"], "normal"))
        else:
            ck = reg["mapa_animal_exp"].get(rasgos["expresion"], "normal")
        for k, lista_noms in reg["caras_animal"].items():
            oculto = (k != ck)
            for nom in lista_noms:
                o = bpy.data.objects.get(nom)
                if o is not None: o.hide_render = oculto; o.hide_viewport = oculto
        return

    activar_uno(reg["ojo_izq"], rasgos["ojo_izq"])
    activar_uno(reg["ojo_der"], rasgos["ojo_der"])
    activar_uno(reg["ceja_izq"], rasgos["ceja_izq"])
    activar_uno(reg["ceja_der"], rasgos["ceja_der"])
    if visema:
        activar_uno(reg["bocas"], "__ninguna__")
        activar_uno(reg["visemas"], visema)
    else:
        activar_uno(reg["visemas"], "__ninguna__")
        activar_uno(reg["bocas"], rasgos["boca"])
