"""Poses del esqueleto del tema anime. Cada pose es un diccionario; aplicar(r, pose, t) la mezcla con el reposo (t de 0 a 1)."""
import math
import bpy
from mathutils import Euler, Matrix, Quaternion, Vector

R = math.radians
NEUTRA = dict(pelvis=(0, 0, 0), giros={}, ctrl={}, ik={})
# giros: grados en ejes del mundo (X = inclinar adelante(+), Y = ladear, Z = girar), aplicados sobre la orientación del padre
# ctrl: posición en metros de los controles de manos, pies, codos y rodillas, y su orientación: grados desde el reposo, o (dirección, dorso)
AGACHADO = dict(ropa=1, sin_choque="R", via={"ctrl mano.L": ((.55, (.47, -.24, .64)), (.80, (.27, -.45, .66))), "ctrl mano.R": ((.60, (-.46, -.20, .40)),)},   # via: por dónde pasan las manos al simular la tela, para que la manga no se enganche en la rodilla
   
    pelvis=(0.0, .10, -.528), giros={"pelvis": (6, 0, 4), "columna": (7, 0, 2), "pecho": (5, 1, 0), "cuello": (7, -3, -4), "cabeza": (-5, -5, -9), "clavicula.L": (0, -4, 0), "clavicula.R": (0, 3, 0)},
    ik={"brazo_L": 1, "brazo_R": 1, "pierna_L": 1, "pierna_R": 1},
    ctrl={"ctrl pie.L": ((.135, -.275, .101), (0, 0, -17)), "ctrl rodilla.L": ((.24, -1.2, .55), None), "ctrl pie.R": ((-.15, .160, .080), ((-.05, 1, -.25), (0, -.2, -1))), "ctrl rodilla.R": ((-.42, -1.2, .02), None),
          "ctrl mano.L": ((.145, -.385, .500), ((-.80, -.12, -.58), (-.45, -.62, .64))), "ctrl codo.L": ((.80, .15, .35), None), "ctrl mano.R": ((-.345, -.185, .300), ((-.10, -.12, -1), (-.80, -.58, .12))), "ctrl codo.R": ((-.55, .75, .55), None)},
    dedos={"L": (24, 26, 14), "R": (12, 16, 10)})
DE_PIE = dict(
    pelvis=(0, 0, .017), giros={"brazo.L": (0, 16, 0), "brazo.R": (0, -16, 0), "muslo.L": (0, 5.5, 0), "muslo.R": (0, -5.5, 0), "pie.L": (0, -5.5, -14), "pie.R": (0, 5.5, 14), "cabeza": (0, 0, 0)}, ctrl={}, ik={}, dedos={"L": (10, 12, 8), "R": (10, 12, 8)})
SALUDO = dict(
    pelvis=(0, 0, .017), giros={"brazo.L": (0, 16, 0), "muslo.L": (0, 5.5, 0), "muslo.R": (0, -5.5, 0), "pie.L": (0, -5.5, -14), "pie.R": (0, 5.5, 14), "cabeza": (0, 3, -6), "pecho": (0, 0, -4)},
    ik={"brazo_R": 1}, ctrl={"ctrl mano.R": ((-.345, -.285, 1.395), ((-.08, -.12, 1), (.12, 1, .12))), "ctrl codo.R": ((-.70, .10, .55), None)}, dedos={"L": (10, 12, 8), "R": (4, 5, 4)})
# la de la imagen de cuerpo entero: brazo derecho caído y mano izquierda cerrada sobre el manto, a la altura del cíngulo. Todas las poses con la ropa nueva parten de esta.
_MANO = {"ctrl mano.L": ((.100, -.226, 1.058), ((-.99, -.16, .028), (-.18, -.93, .40))), "ctrl codo.L": ((.62, .50, .72), None)}
# Flexión de cada falange y giro lateral en la base de los dedos que abrazan la tela.
_AGARRE = {"indice": (41, 85, 48, 13), "corazon": (52, 89, 47, -1),
           "anular": (56, 88, 46, -13), "menique": (47, 87, 45, -29)}
_PIES = {"ctrl pie.R": ((-.092, .180, .0975), (0, 0, -11)), "ctrl pie.L": ((.134, .070, .0975), (0, 0, -22))}   # el pie derecho, un paso atrás y abierto; el izquierdo, al frente
CON_MANTO = dict(
    pelvis=(0, .012, -.006), giros={"brazo.R": (13.4, 4.9, 0), "antebrazo.R": (-31.2, -24.9, 0), "mano.R": (21.4, 11.7, 0), "clavicula.L": (0, 9, 0), "clavicula.R": (0, -9, 0)}, ik={"brazo_L": 1, "pierna_L": 1, "pierna_R": 1}, ctrl=dict(_MANO, **_PIES), dedos={"L": _AGARRE, "R": (16, 22, 14)}, pulgar={"L": (-8, -11, -3, 7)})
SALUDO_MANTO = dict(CON_MANTO, giros={k: v for k, v in CON_MANTO["giros"].items() if k not in ("brazo.R", "antebrazo.R", "mano.R")} | {"cabeza": (0, 3, 6), "pecho": (0, 0, 3)}, ik={"brazo_L": 1, "brazo_R": 1, "pierna_L": 1, "pierna_R": 1}, ctrl=dict(_MANO, **_PIES, **{"ctrl mano.R": ((-.345, -.285, 1.395), ((-.08, -.12, 1), (.12, 1, .12))), "ctrl codo.R": ((-.70, .10, .55), None)}), dedos={"L": _AGARRE, "R": (4, 5, 4)})
POSES = {"Con el manto": CON_MANTO, "Saludo": SALUDO_MANTO}


def _q(g): return Euler([R(a) for a in g], "XYZ").to_quaternion()


def _orienta(rest, g):
    if not g: return Quaternion()
    if isinstance(g[0], (int, float)): return _q(g)
    y = Vector(g[0]).normalized(); z = Vector(g[1]); z = (z - y * z.dot(y)).normalized(); x = y.cross(z); return Matrix((x, y, z)).transposed().to_quaternion() @ rest.to_quaternion().inverted()


def _via(a, b, pasos, x):
    ps = [(0.0, a), *[(k, Vector(v)) for k, v in pasos], (1.0, b)]
    for (x0, p), (x1, q) in zip(ps, ps[1:]):
        if x <= x1: s = (x - x0) / (x1 - x0); return p.lerp(q, s * s * (3 - 2 * s))
    return b


def aplicar(r, pose, t=1.0, clave=None, camino=False):
    x, t = t, (min(1, t / .62) if camino else t); t = t * t * (3 - 2 * t) if camino else t   # con camino, el cuerpo llega antes que las manos
    pb = r.pose.bones
    for b in pb: b.rotation_mode = "QUATERNION"; b.rotation_quaternion = (1, 0, 0, 0); b.location = (0, 0, 0)
    ra = pb["raiz"]; iks = [k for k in ra.keys() if k.startswith("ik_")]
    for k in iks: ra[k] = float(pose["ik"].get(k[3:], 0))
    if "ropa_agachado" in ra: ra["ropa_agachado"] = float(pose.get("ropa", 0)) * t; iks.append("ropa_agachado")
    def gira(n, g, f=1.0):
        q = Quaternion().slerp(_q(g), t * f); m = r.data.bones[n].matrix_local.to_quaternion(); pb[n].rotation_quaternion = m.inverted() @ q @ m
    b = pb["pelvis"]; b.location = r.data.bones["pelvis"].matrix_local.to_quaternion().inverted() @ (Vector(pose["pelvis"]) * t)
    for n, g in pose["giros"].items(): gira(n, g)
    for n, (p, g) in pose["ctrl"].items():
        rest = r.data.bones[n].matrix_local; q = Quaternion().slerp(_orienta(rest, g), t); L = _via(rest.to_translation(), Vector(p), pose["via"][n], x) if camino and n in pose.get("via", {}) else rest.to_translation().lerp(Vector(p), t); m = rest.to_quaternion(); pb[n].rotation_quaternion = m.inverted() @ q @ m; pb[n].location = m.inverted() @ (L - rest.to_translation())
    for L, dedos in pose.get("dedos", {}).items():
        def flexionar(d, angulos):
            a, b, c, *lateral = angulos
            for i, g in enumerate((a, b, c)):
                q = Quaternion((1, 0, 0), -R(g * t))
                if i == 0 and lateral:
                    q = q @ Quaternion((0, 0, 1), R(lateral[0] * t))
                pb[f"{d}{i + 1}.{L}"].rotation_quaternion = q
        for d, k in (("indice", .75), ("corazon", .95), ("anular", 1.1), ("menique", 1.2)):
            flexionar(d, dedos[d] if isinstance(dedos, dict) else [g * k for g in dedos])
        if L in pose.get("pulgar", {}):
            flexionar("pulgar", pose["pulgar"][L])
        else:
            a, b, c = dedos
            flexionar("pulgar", (a * .3, b * .3, c * .5))
    if clave is not None:
        for b in pb: b.keyframe_insert("rotation_quaternion", frame=clave); b.keyframe_insert("location", frame=clave)
        for k in iks: ra.keyframe_insert(f'["{k}"]', frame=clave)
    r.update_tag(); bpy.context.view_layer.update()

