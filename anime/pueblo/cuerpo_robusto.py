"""Cuerpo robusto de los hombres del pueblo: la misma malla y los mismos 60 huesos que los demás personajes (anime/cuerpo.py), con hombros anchos, brazos y cuello fuertes y manos grandes.

    import cuerpo_robusto as CU; cu, r = CU.construir()

Las medidas salen de la hoja del pescador (papel.py). Cambian los volúmenes, no el esqueleto: las poses de este cuerpo valen para cualquier ficha.
"""
import math
import papel as L
import bpy, bmesh
import numpy as np
from mathutils import Matrix, Vector
import cuerpo as C, base as B, craneo as CR
from craneo import t_
from cabeza import curva, paso

ALZA, HOMBROS, ESCALA = .012, .019, 1.075   # suela; lo que sale cada hombro; tamaño de la cabeza respecto a los píxeles de la cara
EJE = np.array([0, CR.CARA_Y + 110 * CR.U, CR.CARA_Z])   # centro de esa escala
# grosor respecto a la malla de partida, por tramo del hueso (0 = arriba, 1 = abajo)
GROSOR = {"brazo": t_((0, .98), (.3, 1.06), (.7, 1.14), (1, 1.18)), "antebrazo": t_((0, 1.16), (.3, 1.18), (.6, 1.21), (.85, 1.27), (1, 1.28)), "muslo": t_((0, 1.0), (1, 1.04)), "pierna": t_((0, 1.04), (.3, 1.06), (.6, 1.10), (.85, 1.20), (1, 1.14))}
MANO, PIE = 1.16, 1.06
# cuello de la hoja: fondo por delante y por detrás y medio ancho, en píxeles de la cara
DELANTE, DETRAS, MEDIO = t_((84, -72), (130, -72), (160, -67), (185, -63), (226, -66), (282, -74)), t_((62, -214), (84, -228), (105, -236), (130, -243), (160, -252), (200, -262), (282, -275)), t_((62, 84), (84, 90), (105, 95), (130, 98), (160, 100), (200, 101), (282, 103))


def columna(y): return curva(DELANTE, y), curva(DETRAS, y), curva(MEDIO, y), 0 * np.asarray(y, float) + 2.0
CR.columna = columna   # la nuca de la cabeza baja a este cuello, no al del traje


def a_cara(P):
    """Mundo -> píxeles de la cara, con la cabeza ya a su escala."""
    return CR.a_q(EJE + (np.asarray(P, float) - EJE) / ESCALA)


def leer(o): P = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get("co", P); return P.reshape(-1, 3)
def poner(o, P): o.data.vertices.foreach_set("co", np.asarray(P, np.float32).ravel()); o.data.update()


def pesos(o, quita=()):
    """Matriz de pesos por vértice y los nombres de sus grupos."""
    n = [g.name for g in o.vertex_groups if g.name not in quita]; ix = {o.vertex_groups[k].index: i for i, k in enumerate(n)}; W = np.zeros((len(o.data.vertices), len(n)))
    for v in o.data.vertices:
        for g in v.groups:
            if g.group in ix: W[v.index, ix[g.group]] = g.weight
    return W / np.maximum(W.sum(1, keepdims=True), 1e-9), n


def engordar(o, r):
    """Aleja cada punto del eje de su hueso lo que manda GROSOR, y agranda manos y pies desde la muñeca y el tobillo, huesos incluidos."""
    P = leer(o); W, n = pesos(o); b = r.data.bones; D = np.zeros_like(P); T = np.zeros(len(P))
    for h, tab in GROSOR.items():
        for la in "LR":
            q = b[f"{h}.{la}"]; a, d = np.array(q.head_local), np.array(q.tail_local) - np.array(q.head_local); l = np.linalg.norm(d); d /= l; s = (P - a) @ d; R = P - a - np.outer(s, d); w = W[:, n.index(f"{h}.{la}")]; D += w[:, None] * R * (curva(tab, s / l) - 1)[:, None]; T += w
    Q = P + D; huesos = {}
    for la in "LR":
        for raiz, k, hijos in (("mano", MANO, ("mano", "pulgar", "indice", "corazon", "anular", "menique")), ("pie", PIE, ("pie", "dedos"))):
            c = np.array(b[f"{raiz}.{la}"].head_local); g = [i for i, x in enumerate(n) if x.endswith("." + la) and x.split(".")[0].rstrip("123") in hijos]; w = W[:, g].sum(1); Q += w[:, None] * (P - c) * (k - 1)
            for x in b:
                if x.name.endswith("." + la) and x.name.split(".")[0].rstrip("123") in hijos: huesos[x.name] = (Vector(c) + (x.head_local - Vector(c)) * k, Vector(c) + (x.tail_local - Vector(c)) * k)
    poner(o, Q); bpy.context.view_layer.objects.active = r; bpy.ops.object.mode_set(mode="EDIT")
    for x, (h, t) in huesos.items(): e = r.data.edit_bones[x]; ro = e.roll; e.head, e.tail, e.roll = h, t, ro
    bpy.ops.object.mode_set(mode="OBJECT")


def rodillas(r):
    """La rodilla, un poco por delante de la línea entre la cadera y el tobillo: así dobla al frente y la pantorrilla no gira al usar los controles."""
    bpy.context.view_layer.objects.active = r; bpy.ops.object.mode_set(mode="EDIT"); E = r.data.edit_bones
    for la in "LR":
        a, k, t = E[f"muslo.{la}"].head.copy(), E[f"pierna.{la}"].head.copy(), E[f"pierna.{la}"].tail.copy(); q = a.lerp(t, (a.z - k.z) / (a.z - t.z)) + Vector((0, -.016, 0)); c = E[f"ctrl rodilla.{la}"]; ro = [E[f"{h}.{la}"].roll for h in ("muslo", "pierna")]; E[f"muslo.{la}"].tail = q; E[f"pierna.{la}"].head = q
        for h in ("muslo", "pierna"): E[f"{h}.{la}"].align_roll(Vector((0, -1, 0)))
        c.head, c.tail = q + Vector((0, -.50, 0)), q + Vector((0, -.57, 0))
    bpy.ops.object.mode_set(mode="OBJECT")


def ensanchar(o, r):
    """Saca los hombros y los brazos, malla y huesos a la vez: los brazos se trasladan enteros y el tronco se abre entre el cuello y la axila."""
    P = leer(o); x, z_ = np.abs(P[:, 0]), P[:, 2]; brazo = paso(x - .19 - (1.2 - z_) * .2, -.015, .015) * (z_ > .60); P[:, 0] += np.sign(P[:, 0]) * HOMBROS * np.maximum(brazo, paso(z_, 1.10, 1.28) * paso(x, .05, .16)); poner(o, P)
    bpy.context.view_layer.objects.active = r; bpy.ops.object.mode_set(mode="EDIT"); antes = {e.name: (e.head.copy(), e.tail.copy()) for e in r.data.edit_bones}
    for e in r.data.edit_bones:
        n, _, la = e.name.partition("."); d = Vector((HOMBROS if la == "L" else -HOMBROS, 0, 0)); a, b = antes[e.name]
        if n == "clavicula": e.tail = b + d
        elif n in ("brazo", "antebrazo", "mano", "ctrl mano", "ctrl codo") or n[-1:].isdigit(): e.head, e.tail = a + d, b + d
    bpy.ops.object.mode_set(mode="OBJECT")


def cuello(o):
    """El cuello sube por dentro de la cabeza y toma la forma de «columna»; hacia los hombros vuelve poco a poco a la anatomía de la malla."""
    P = leer(o); Q = a_cara(P); y = Q[:, 1]; de, at, w, _ = columna(y); m, r = (de + at) / 2, (de - at) / 2; ro = np.hypot(Q[:, 0] / w, (Q[:, 2] - m) / r); k = 1 / np.maximum(ro, .2); t = paso(-y, -238, -168) * (np.abs(P[:, 0]) < .11) * paso(-ro, -1.75, -1.4); N = Q.copy(); f = 1 + (k - 1) * t; f = np.where(y < 128, f * (1 - .16 * paso(-y, -118, -86)), f); f = f * (1 - .22 * paso(Q[:, 2], -176, -140) * paso(-y, -172, -140)); N[:, 0] *= f; N[:, 2] = m + (Q[:, 2] - m) * f; d = (CR.mundo(N) - CR.mundo(Q)) * ESCALA; poner(o, P + d)


def subir(o):
    """Alarga el cuello hacia dentro de la cabeza: por debajo de la barba no puede quedar hueco."""
    bm = bmesh.new(); bm.from_mesh(o.data); top = max((f for f in bm.faces if f.calc_center_median().z > 1.42), key=lambda f: len(f.verts))
    for dz in (.022, .020):
        g = bmesh.ops.extrude_face_region(bm, geom=[top]); vs = [v for v in g["geom"] if isinstance(v, bmesh.types.BMVert)]; bmesh.ops.delete(bm, geom=[top], context="FACES_ONLY"); ce = sum((v.co for v in vs), Vector()) / len(vs)
        for v in vs: v.co = ce + (v.co - ce) * .93 + Vector((0, .002, dz))
        top = next(f for f in g["geom"] if isinstance(f, bmesh.types.BMFace))
    bm.to_mesh(o.data); bm.free()


def construir():
    o = C.malla(); r = C.esqueleto(o); rodillas(r); n = C.pesos(o, r); subir(o); ensanchar(o, r); engordar(o, r); d = Matrix.Translation((0, 0, ALZA)); o.data.transform(d); r.data.transform(d); r.name = r.data.name = B.ESQUELETO; cuello(o); bpy.context.view_layer.update(); C.cinematica(r); C.ajustar_polos(r)
    for p in o.data.polygons: p.use_smooth = True
    print("CUERPO ROBUSTO", len(o.data.vertices), "vértices,", n, "grupos"); return o, r


# postura de la hoja: brazos caídos, algo adelantados, con el dorso de la mano hacia fuera; pies separados y abiertos
RELAJADA = {"indice": (24, 52, 66, 1), "corazon": (30, 62, 78, 0), "anular": (34, 68, 86, -1), "menique": (38, 74, 92, -3), "pulgar": ((.80, .46, .40), (.96, .10, .26), (.99, -.02, .14))}
_m = lambda s: {f"ctrl mano.{'L' if s > 0 else 'R'}": ((s * .262, -.046, .818), ((s * -.05, -.16, -1), (s, -.10, 0))), f"ctrl codo.{'L' if s > 0 else 'R'}": ((s * .46, .62, 1.02), None), f"ctrl pie.{'L' if s > 0 else 'R'}": ((s * .136, .006, .097), (0, 0, s * -2)), f"ctrl rodilla.{'L' if s > 0 else 'R'}": ((s * .20, -1.0, .47), None)}
HOJA = dict(pelvis=(0, 0, 0), giros={}, ik={"brazo_L": 1, "brazo_R": 1, "pierna_L": 1, "pierna_R": 1}, ctrl={**_m(1), **_m(-1)}, manos={"L": RELAJADA, "R": RELAJADA})
