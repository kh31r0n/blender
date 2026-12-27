"""Poses y caminata de las mujeres. Valen para todas las fichas: comparten esqueleto y ropa.

    poner(r, "Orar", parpadeo=1)        caminar(r, inicio=1, pasos=4, avanza=True)

Cada pose da la muñeca y el tobillo en metros (IK), hacia dónde van la mano y su dorso, y la forma de los dedos. El frente es -Y; «L» es la izquierda del personaje.
"""
import math
import hojas as H
import bpy
import numpy as np
import base as B, cuerpo_mujer as CM, personaje as PE
from cabeza import curva, paso
from cuerpo_mujer import RELAJADA

JUNTAS = {"indice": (2, 5, 8, -1), "corazon": (1, 4, 7, 0), "anular": (2, 5, 8, 1), "menique": (4, 8, 12, 3), "pulgar": ((.86, .42, .20), (.97, .20, .10), (.99, .10, .06))}      # palma con palma
POSADA = {"indice": (12, 24, 34, 2), "corazon": (14, 28, 38, 0), "anular": (16, 32, 42, -2), "menique": (20, 38, 48, -5), "pulgar": ((.80, .52, .26), (.92, .34, .18), (.97, .20, .14))}   # palma apoyada
ABIERTA = {"indice": (4, 12, 18, 3), "corazon": (10, 20, 28, 0), "anular": (15, 28, 37, -2), "menique": (18, 32, 42, -6), "pulgar": ((.70, .70, .10), (.86, .50, .08), (.95, .30, .08))}  # palma arriba, tendida
IK = dict(CM.LAMINA["ik"]); PIES = {k: v for k, v in CM.LAMINA["ctrl"].items() if "pie" in k or "rodilla" in k}


def caido(la, x=.216, y=-.006, z=.815): s = 1 if la == "L" else -1; return {f"ctrl mano.{la}": ((s * x, y, z), ((s * .02, -.10, -1), (s, -.16, 0))), f"ctrl codo.{la}": ((s * .42, .60, 1.02), None)}


def pose(ctrl, manos=None, pelvis=(0, 0, 0), giros=None): return dict(pelvis=pelvis, giros=giros or {}, ik=IK, ctrl={**PIES, **ctrl}, manos={"L": RELAJADA, "R": RELAJADA, **(manos or {})})


POSES = {
    "Lámina": CM.LAMINA,
    "De pie": pose({**caido("R", .222, -.020, .818), "ctrl mano.L": ((.232, .010, .822), ((.04, -.16, -1), (1, -.30, 0))), "ctrl codo.L": ((.50, .55, 1.0), None), "ctrl pie.R": ((-.074, -.018, None), (0, 0, -10)), "ctrl rodilla.R": ((-.18, -1.0, .44), None), "ctrl pie.L": ((.066, .034, None), (0, 0, 6)), "ctrl rodilla.L": ((.12, -1.0, .44), None)},
                   pelvis=(.014, 0, -.005), giros={"pelvis": (0, 1.4, -4), "pecho": (0, -1.6, 3), "cabeza": (4, 2, 5)}),
    "Manos al corazón": pose({"ctrl mano.R": ((-.092, -.150, 1.150), ((.84, .02, .52), (-.40, -1, .40))), "ctrl codo.R": ((-.66, .10, .70), None), "ctrl mano.L": ((.080, -.176, 1.128), ((-.84, -.02, .52), (.36, -1, .42))), "ctrl codo.L": ((.66, .10, .70), None)},
                             {"L": POSADA, "R": POSADA}, giros={"cabeza": (9, 2, -4), "pecho": (2, 0, 0)}),
    "Orar": pose({"ctrl mano.R": ((-.026, -.222, 1.075), ((.06, -.42, 1), (-1, -.05, .04))), "ctrl codo.R": ((-.60, .30, .74), None), "ctrl mano.L": ((.026, -.222, 1.075), ((-.06, -.42, 1), (1, -.05, .04))), "ctrl codo.L": ((.60, .30, .74), None)},
                 {"L": JUNTAS, "R": JUNTAS}, giros={"cabeza": (15, 0, 0), "pecho": (3, 0, 0)}),
    "Tender la mano": pose({**caido("L", .222, .006, .820), "ctrl mano.R": ((-.196, -.352, 1.020), ((-.08, -1, .16), (-.22, -.10, -1))), "ctrl codo.R": ((-.52, .40, .70), None), "ctrl pie.R": ((-.070, -.060, None), (0, 0, -6)), "ctrl rodilla.R": ((-.12, -1.1, .44), None), "ctrl pie.L": ((.070, .050, None), (0, 0, 14)), "ctrl rodilla.L": ((.26, -1.0, .44), None)},
                           {"R": ABIERTA}, pelvis=(0, -.010, -.006), giros={"pecho": (3, 0, 6), "cabeza": (5, 0, -5)}),
}


# ---- caminar --------------------------------------------------------------------------------------------------------------
ZANCADA, PASO_S = .50, .54   # metros por paso y segundos por paso: paso corto, de túnica larga


def medidas(r):
    b = r.data.bones; t, d = b["pie.L"].head_local, b["dedos.L"].head_local; h = b["brazo.L"].head_local; return dict(alto=t.z, bola=math.hypot(d.x - t.x, d.y - t.y), bola_z=d.z, talon=.052, hombro=(h.x, h.y, h.z), brazo=(b["brazo.L"].length + b["antebrazo.L"].length) * .985)


def _pie(f, m):
    """Tobillo (adelanto, alto) y giro del pie (grados, + = punta arriba) en la fase f del ciclo; f = 0 es el talón al tocar el suelo. En el apoyo, el pie retrocede a la misma velocidad que avanza el cuerpo."""
    f = f % 1.0; Z = ZANCADA / 2; h = m["alto"]; v = 2 * ZANCADA
    ap = np.array([(0, Z, h + .012, 13), (.06, Z - .06 * v, h + .002, 4), (.12, Z - .12 * v, h, 0), (.21, Z - .21 * v, h, 0), (.30, Z - .30 * v, h, 0), (.42, -Z + .090, h + .011, -9), (.50, -Z + .024, h + .040, -24), (.58, -Z + .008, h + .086, -40), (.66, -Z + .090, h + .106, -40), (.76, -.016, h + .074, -17), (.86, Z - .10, h + .036, 4), (.94, Z + .004, h + .028, 13), (1.0, Z, h + .012, 13)])
    y, z, g = (float(curva((ap[:, 0], ap[:, k]), f)) for k in (1, 2, 3)); q = math.radians(-g); dedos = 0.0
    if g < 0: z = max(z, m["bola_z"] + (h - m["bola_z"]) * math.cos(q) + m["bola"] * math.sin(q)); dedos = -g * (1.0 if f < .56 else max(0.0, 1 - (f - .56) / .20))   # se apoya en la bola del pie y los dedos quedan planos
    if g > 0 and f < .10: z = max(z, h * math.cos(q) + m["talon"] * math.sin(-q))   # talón en el suelo
    return y, z, g, dedos


def paso_caminando(f, m):
    """Pose de la fase f (0 a 1): en 0 toca el talón derecho; en 0,5, el izquierdo."""
    c, gi, w = {}, {}, 2 * math.pi * f; s2 = math.cos(2 * w); hx, hy, hz = m["hombro"]
    for la, k, d in (("R", 0.0, -1), ("L", .5, 1)):
        y, z, g, dd = _pie(f + k, m); gi[f"dedos.{la}"] = (-dd, 0, 0); c[f"ctrl pie.{la}"] = ((d * .056, .018 - y, z), (-g, 0, d * 4)); c[f"ctrl rodilla.{la}"] = ((d * .08, -1.3, .46), None)
        a = math.radians(13 * math.cos(w + (math.pi if la == "R" else 0)) + 3.5); co = m["brazo"] - .018 * max(0, math.sin(a)) * 2   # el brazo va con la pierna contraria: a > 0, hacia delante
        c[f"ctrl mano.{la}"] = ((d * (hx + .078), hy - .010 - co * math.sin(a), hz - co * math.cos(a) * .992 - .012 - .008 * s2), ((-d * .04, -.18 - .5 * math.sin(a), -1), (d, -.22, 0))); c[f"ctrl codo.{la}"] = ((d * .42, .75, 1.0), None)
    tw = math.cos(w); return dict(pelvis=(.010 * math.sin(w), -.008, -.018 - .009 * s2), giros={"pelvis": (1.5, 0, 4 * tw), "columna": (.5, 0, -3 * tw), "pecho": (.5, 0, -4 * tw), "cabeza": (1, 0, 3 * tw), **gi}, ik=IK, ctrl=c, manos={"L": RELAJADA, "R": RELAJADA})


def caminar(r, inicio=1, pasos=2, fps=24, avanza=False, nombre="Caminar"):
    """Ciclo de caminar, con una clave por fotograma. Sin «avanza», camina en el sitio y el ciclo cierra. Devuelve el último fotograma."""
    m = medidas(r); n = round(2 * PASO_S * fps); total = n * pasos // 2; r.animation_data_create(); a = bpy.data.actions.new(nombre); r.animation_data.action = a
    for i in range(total + 1): CM.posar(r, paso_caminando((i % n) / n, m), clave=inicio + i)
    if avanza:
        for i in (0, total): r.location.y = -ZANCADA * 2 * i / n; r.keyframe_insert("location", index=1, frame=inicio + i)
        from bpy_extras.anim_utils import action_ensure_channelbag_for_slot as bolsa
        for c in bolsa(a, r.animation_data.action_slot).fcurves:
            if c.data_path == "location":
                for k in c.keyframe_points: k.interpolation = "LINEAR"
    a.use_frame_range = True; a.frame_start, a.frame_end = inicio, inicio + total; a.use_cyclic = not avanza; return inicio + total


def poner(r, nombre, **cara):
    """Pone una pose y, si se dan, los controles de la cara."""
    if r.animation_data and r.animation_data.action: r.animation_data.action = None   # sin borrar animation_data: ahí están los controladores
    CM.posar(r, POSES[nombre]); PE.expresion(r, **cara)


def biblioteca(r):
    """Una acción por pose y el ciclo de caminar, marcados como assets."""
    r.animation_data_create()
    for n, p in POSES.items(): a = bpy.data.actions.new(n); r.animation_data.action = a; CM.posar(r, p, clave=1); a.asset_mark(); a.asset_data.description = f"Pose de túnica larga: {n}"; a.use_fake_user = True
    caminar(r); a = r.animation_data.action; a.asset_mark(); a.asset_data.description = "Ciclo de caminar en el sitio"; a.use_fake_user = True; r.animation_data.action = None
