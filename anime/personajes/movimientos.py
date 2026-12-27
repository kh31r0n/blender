"""Poses y ciclo de caminar de los personajes. Valen para todas las fichas: comparten esqueleto y ropa.

    poner(r, "Mano en la solapa", cejas_arriba=.4)      caminar(r, inicio=1, pasos=4)

Cada pose da la muñeca y el tobillo en metros (IK), hacia dónde van la mano y su dorso, y la forma de los dedos (base.manos). El frente es -Y; «L» es la izquierda del personaje.
"""
import copy, math
import bpy
import numpy as np
import base as B

PUÑO = {"indice": (62, 128, 176, 0), "corazon": (68, 134, 182, 0), "anular": (72, 138, 186, 0), "menique": (76, 142, 190, 0), "pulgar": ((.72, .40, .56), (.72, -.10, .68), (.55, -.62, .55))}
SUELTA = {"indice": (20, 44, 58, 1), "corazon": (28, 56, 72, 0), "anular": (34, 64, 80, -1), "menique": (38, 68, 84, -3), "pulgar": ((.80, .42, .42), (.95, .14, .28), (.98, .0, .18))}
AGARRE = {"indice": (52, 112, 142, 1), "corazon": (58, 120, 150, 0), "anular": (62, 124, 156, -1), "menique": (66, 128, 160, -2), "pulgar": ((.66, .70, .24), (.84, .52, .16), (.95, .30, .06))}   # coge el canto de la chaqueta
APUNTA = dict(PUÑO, indice=(0, 4, 6, 1), pulgar=((.74, .42, .50), (.86, .02, .50), (.72, -.40, .56)))
POSADA = {"indice": (26, 60, 84, 2), "corazon": (28, 64, 88, 0), "anular": (30, 68, 92, -2), "menique": (34, 72, 96, -4), "pulgar": ((.84, .44, .32), (.96, .16, .22), (.98, .04, .20))}   # palma apoyada

PIES = {k: v for k, v in B.LAMINA["ctrl"].items() if "pie" in k or "rodilla" in k}; IK = dict(B.LAMINA["ik"])
CAIDO = lambda la, x=.236, y=-.012, z=.862: {f"ctrl mano.{la}": (((1 if la == "L" else -1) * x, y, z), (((.02 if la == "L" else -.02), -.16, -1), ((1 if la == "L" else -1), -.12, 0))), f"ctrl codo.{la}": (((.46 if la == "L" else -.46), .60, 1.05), None)}


def pose(ctrl, manos, pelvis=(0, 0, 0), giros=None): return dict(pelvis=pelvis, giros={**B.LAMINA["giros"], **(giros or {})}, ik=IK, ctrl={**PIES, **ctrl}, manos=manos)


POSES = {
    "Lámina": B.LAMINA,
    "De pie": pose({**CAIDO("L"), **CAIDO("R")}, {"L": SUELTA, "R": SUELTA}),
    "Mano en la solapa": pose({**CAIDO("R", .286, -.030, .872), "ctrl codo.R": ((-.75, .55, 1.0), None), "ctrl mano.L": ((.146, -.184, 1.022), ((-1, -.14, .10), (.14, -1, .16))), "ctrl codo.L": ((1.0, .22, 1.02), None),
                               "ctrl pie.R": ((-.118, -.020, .105), (0, 0, -16)), "ctrl rodilla.R": ((-.22, -1.0, .47), None), "ctrl pie.L": ((.176, .030, .105), (0, 0, 12)), "ctrl rodilla.L": ((.26, -1.0, .47), None)},
                              {"L": AGARRE, "R": SUELTA}, pelvis=(.018, 0, -.006), giros={"pelvis": (0, 1.2, -3), "pecho": (0, -1.6, 3), "cabeza": (3, 0, 0)}),
    "Brazos cruzados": pose({"ctrl mano.R": ((.066, -.246, 1.140), ((.88, .30, .37), (.16, -1, .20))), "ctrl codo.R": ((-.80, .10, .80), None), "ctrl mano.L": ((-.058, -.204, 1.112), ((-.92, .34, .20), (-.30, -1, .08))), "ctrl codo.L": ((.80, .10, .80), None)},
                            {"L": POSADA, "R": POSADA}, giros={"cabeza": (4, 0, 0), "clavicula.L": (0, 0, 6), "clavicula.R": (0, 0, -6)}),
    "Señalar": pose({**CAIDO("L", .25), "ctrl mano.R": ((-.150, -.470, 1.330), ((.04, -1, .0), (-.55, 0, 1))), "ctrl codo.R": ((-.62, .05, .70), None), "ctrl pie.R": ((-.110, -.110, .105), (0, 0, -8)), "ctrl rodilla.R": ((-.14, -1.1, .47), None), "ctrl pie.L": ((.128, .090, .105), (0, 0, 24)), "ctrl rodilla.L": ((.42, -1.0, .47), None)},
                    {"L": SUELTA, "R": APUNTA}, pelvis=(0, -.012, -.010), giros={"pecho": (2, 0, 9), "cabeza": (4, 0, -8), "clavicula.R": (0, -4, 12)}),
}


# ---- caminar --------------------------------------------------------------------------------------------------------------
ZANCADA, PASO_S = .64, .54   # metros por paso y segundos por paso


def _pie(f):
    """Tobillo (adelanto, alto) y giro del pie (grados, + = punta arriba) en la fase f del ciclo; f = 0 es el talón al tocar el suelo."""
    f = f % 1.0; Z = ZANCADA / 2
    ap = np.array([(0, Z, .122, 17), (.06, Z - .075, .107, 5), (.12, Z - .152, .105, 0), (.30, Z - .384, .105, 0), (.42, -Z + .118, .118, -10), (.50, -Z + .030, .150, -27), (.58, -Z + .010, .205, -46), (.66, -Z + .115, .235, -48), (.76, -.02, .196, -20), (.86, Z - .13, .150, 5), (.94, Z + .005, .140, 17), (1.0, Z, .122, 17)])
    from cabeza import curva; y, z, g = (float(curva((ap[:, 0], ap[:, k]), f)) for k in (1, 2, 3)); q = math.radians(-g); dedos = 0.0
    if g < 0: z = max(z, .040 + .067 * math.cos(q) + .132 * math.sin(q)); dedos = -g * (1.0 if f < .56 else max(0.0, 1 - (f - .56) / .20))   # se apoya en la bola del pie y los dedos quedan planos
    if g > 0 and f < .10: z = max(z, .105 * math.cos(q) + .062 * math.sin(-q))   # talón en el suelo
    return y, z, g, dedos


def paso_caminando(f):
    """Pose de la fase f (0 a 1): en 0 toca el talón derecho; en 0,5, el izquierdo."""
    c, gi, w = {}, {}, 2 * math.pi * f; s2 = math.cos(2 * w)
    for la, k, d in (("R", 0.0, -1), ("L", .5, 1)):
        y, z, g, dd = _pie(f + k); gi[f"dedos.{la}"] = (-dd, 0, 0); c[f"ctrl pie.{la}"] = ((d * .074, .022 - y, z), (-g, 0, d * 5)); c[f"ctrl rodilla.{la}"] = ((d * .12, -1.3, .50), None)
        a = math.radians(23 * math.cos(w + (math.pi if la == "R" else 0)) + 3)   # el brazo va con la pierna contraria: a > 0, hacia delante
        co = .505 - .022 * max(0, math.sin(a)) * 2; c[f"ctrl mano.{la}"] = ((d * (.262 - .012 * max(0, math.sin(a))), .010 - co * math.sin(a), 1.360 - co * math.cos(a) - .010 * s2), ((-d * .10, -.30 - .5 * math.sin(a), -1), (d, -.25, 0))); c[f"ctrl codo.{la}"] = ((d * .42, .75, 1.0), None)
    tw = math.cos(w); return dict(pelvis=(.010 * math.sin(w), -.010, -.026 - .012 * s2), giros={**B.LAMINA["giros"], "pelvis": (2, 0, 5 * tw), "columna": (1, 0, -4 * tw), "pecho": (1, 0, -6 * tw), "cabeza": (0, 0, 5 * tw), **gi}, ik=IK, ctrl=c, manos={"L": SUELTA, "R": SUELTA})


def caminar(r, inicio=1, pasos=2, fps=24, avanza=False, nombre="Caminar"):
    """Ciclo de caminar con una clave por fotograma par. Sin «avanza», camina en el sitio y el ciclo cierra. Devuelve el último fotograma."""
    n = round(2 * PASO_S * fps); total = n * pasos // 2; r.animation_data_create(); a = bpy.data.actions.new(nombre); r.animation_data.action = a
    for i in range(0, total + 1, 1): B.posar(r, paso_caminando((i % n) / n), clave=inicio + i)
    if avanza:
        for i in (0, total): r.location.y = -ZANCADA * 2 * i / n; r.keyframe_insert("location", index=1, frame=inicio + i)
        from bpy_extras.anim_utils import action_ensure_channelbag_for_slot as bolsa
        for c in bolsa(a, r.animation_data.action_slot).fcurves:
            if c.data_path == "location":
                for k in c.keyframe_points: k.interpolation = "LINEAR"
    a.use_frame_range = True; a.frame_start, a.frame_end = inicio, inicio + total; a.use_cyclic = not avanza; return inicio + total


def poner(r, nombre, **cara):
    import personaje; r.animation_data_clear() if r.animation_data and r.animation_data.action else None; B.posar(r, POSES[nombre]); personaje.expresion(r, **cara)


def biblioteca(r):
    """Una acción por pose y el ciclo de caminar, marcados como assets."""
    r.animation_data_create()
    for n, p in POSES.items(): a = bpy.data.actions.new(n); r.animation_data.action = a; B.posar(r, p, clave=1); a.asset_mark(); a.asset_data.description = f"Pose de traje: {n}"; a.use_fake_user = True
    caminar(r); a = r.animation_data.action; a.asset_mark(); a.asset_data.description = "Ciclo de caminar en el sitio"; a.use_fake_user = True; r.animation_data.action = None
