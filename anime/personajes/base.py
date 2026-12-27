"""Cuerpo común de los personajes: la malla, el esqueleto de 60 huesos y la postura neutra de la lámina. Lo comparten todas las fichas.

    import base; cu, r = base.construir()

Es el cuerpo de Jesús (anime/cuerpo.py), subido ALZA metros para que la suela del zapato apoye en z = 0.
"""
import math, os, sys
AQUI = os.path.dirname(os.path.abspath(__file__)); ANIME = os.path.dirname(AQUI)
for p in (os.path.join(ANIME, "medidas"), os.path.join(ANIME, "capas"), ANIME, AQUI):
    if p not in sys.path: sys.path.insert(0, p)
import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector
import cuerpo as C, poses

ALZA = .020
ESQUELETO = "Esqueleto"
# Postura de la lámina (frente, perfil y espalda): brazos caídos y pies separados. La ropa se modela en ella y se guarda en reposo.
_dir = lambda *a: tuple(a)
# Manos: ángulo de cada falange respecto a la palma (acumulado) y apertura lateral (+ hacia el índice), en grados; el pulgar, con las direcciones de sus tres huesos (a lo largo de la mano, hacia el índice, hacia la palma).
RELAJADA = {"indice": (14, 30, 40, 1), "corazon": (18, 36, 47, 0), "anular": (22, 41, 53, -1), "menique": (26, 45, 57, -3), "pulgar": ((.80, .42, .42), (.95, .16, .26), (.99, .03, .12))}
LAMINA = dict(pelvis=(0, .0, .0), giros={"clavicula.L": (0, 2, 0), "clavicula.R": (0, -2, 0)}, ik={"brazo_L": 1, "brazo_R": 1, "pierna_L": 1, "pierna_R": 1},
              ctrl={"ctrl mano.R": ((-0.226, -.008, .866), ((-.02, -.14, -1), (-1, -.12, 0))), "ctrl codo.R": ((-.42, .60, 1.05), None), "ctrl mano.L": ((0.226, -.008, .866), ((.02, -.14, -1), (1, -.12, 0))), "ctrl codo.L": ((.42, .60, 1.05), None),
                    "ctrl pie.R": ((-.119, .018, .105), (0, 0, -1)), "ctrl rodilla.R": ((-.10, -1.0, .47), None), "ctrl pie.L": ((.119, .018, .105), (0, 0, 1)), "ctrl rodilla.L": ((.10, -1.0, .47), None)},
              manos={"L": RELAJADA, "R": RELAJADA})


def construir():
    o, r = C.construir(); r.name = r.data.name = ESQUELETO
    o.data.transform(Matrix.Translation((0, 0, ALZA))); r.data.transform(Matrix.Translation((0, 0, ALZA))); bpy.context.view_layer.update(); C.ajustar_polos(r); return o, r


def marco_mano(r, la):
    """Ejes de la mano en reposo: a lo largo, hacia el índice y hacia la palma."""
    b = r.data.bones; a = (b[f"corazon1.{la}"].head_local - b[f"mano.{la}"].head_local).normalized(); i = b[f"indice1.{la}"].head_local - b[f"menique1.{la}"].head_local; i = (i - a * i.dot(a)).normalized(); p = a.cross(i); q = b[f"corazon1.{la}"].matrix_local.to_quaternion(); c = q @ Quaternion((1, 0, 0), -.6) @ Vector((0, 1, 0)); return a, i, p if p.dot(c) > 0 else -p


def manos(r, la, forma):
    """Coloca los dedos de una mano por direcciones respecto a la palma, no por giros: así vale igual para las dos."""
    a, i, p = marco_mano(r, la); b = r.data.bones; pb = r.pose.bones
    for d in ("indice", "corazon", "anular", "menique", "pulgar"):
        g = forma[d]; dirs = [(a * q[0] + i * q[1] + p * q[2]).normalized() for q in g] if d == "pulgar" else [((a * math.cos(math.radians(f)) + p * math.sin(math.radians(f))) + i * math.tan(math.radians(g[3])) * max(math.cos(math.radians(f)), 0)).normalized() for f in g[:3]]; pose, rest = Quaternion(), None
        for k in range(3):
            h = b[f"{d}{k + 1}.{la}"]; m = h.matrix_local.to_quaternion(); act = pose @ m; giro = (act @ Vector((0, 1, 0))).rotation_difference(dirs[k]); nuevo = giro @ act; pb[h.name].rotation_quaternion = act.inverted() @ nuevo; pose = nuevo @ m.inverted()


def posar(r, pose, clave=None):
    """poses.aplicar y, encima, las manos de esta biblioteca (pose["manos"])."""
    q = {k: v for k, v in pose.items() if k != "manos"}; q.setdefault("giros", {}); q.setdefault("ctrl", {}); q.setdefault("ik", {}); q.setdefault("pelvis", (0, 0, 0)); poses.aplicar(r, q)
    for la, f in pose.get("manos", {}).items(): manos(r, la, f)
    if clave is not None:
        ra = r.pose.bones["raiz"]
        for b in r.pose.bones: b.keyframe_insert("rotation_quaternion", frame=clave); b.keyframe_insert("location", frame=clave)
        for k in [k for k in ra.keys() if k.startswith("ik_")]: ra.keyframe_insert(f'["{k}"]', frame=clave)
    r.update_tag(); bpy.context.view_layer.update()


def articulaciones(r):
    bpy.context.view_layer.update(); return {b.name: (np.array(b.head), np.array(b.tail)) for b in r.pose.bones}


def matrices(r, gs):
    """Transformación de cada hueso desde el reposo."""
    bpy.context.view_layer.update(); e = r.evaluated_get(bpy.context.evaluated_depsgraph_get()); return np.array([np.array(e.pose.bones[g].matrix @ r.data.bones[g].matrix_local.inverted()) for g in gs])


def desposar(P, W, M):
    """De la postura al reposo con la mezcla de cuaternios duales de Blender («Preserve Volume»): exacta, porque a cada vértice le toca un giro y un desplazamiento."""
    from mathutils import Matrix
    q = np.array([list(Matrix(m).to_quaternion()) for m in M]); t = np.asarray(M)[:, :3, 3]; por = lambda a, b: np.stack([a[..., 0] * b[..., 0] - (a[..., 1:] * b[..., 1:]).sum(-1), *np.moveaxis(a[..., :1] * b[..., 1:] + b[..., :1] * a[..., 1:] + np.cross(a[..., 1:], b[..., 1:]), -1, 0)], -1)
    d = .5 * por(np.concatenate([np.zeros((len(t), 1)), t], 1), q); ref = q[np.argmax(W, 1)]; s = np.sign(np.einsum("ik,jk->ij", ref, q)); s[s == 0] = 1; w = W * s; Q = w @ q; D = w @ d; n = np.linalg.norm(Q, axis=1, keepdims=True); Q, D = Q / n, D / n; c = Q * [1, -1, -1, -1]; T_ = 2 * por(D, c)[:, 1:]; p = P - T_
    return por(por(c, np.concatenate([np.zeros((len(p), 1)), p], 1)), Q)[:, 1:]
