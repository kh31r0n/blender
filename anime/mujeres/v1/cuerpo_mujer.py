"""Cuerpo común de las mujeres: la malla femenina CC0 de Blender Studio con los mismos 60 huesos (y nombres) que los demás personajes de anime/.

    import cuerpo_mujer as CM; cu, r = CM.construir()

La malla femenina y la masculina tienen los mismos vértices en el mismo orden. El esqueleto y los pesos se calculan sobre la masculina (anime/cuerpo.py) y se llevan a la femenina
con el desplazamiento de cada vértice, así que las poses de un cuerpo se entienden en el otro. Después se ajusta la talla a la lámina.
"""
import math
import hojas as H
import bpy, bmesh
import numpy as np
from mathutils import Matrix, Quaternion, Vector
from mathutils.kdtree import KDTree
import cuerpo as C, base as B
from cabeza import curva, paso

ALZA = .013                       # grosor de la suela
TALLA = .985                      # de la malla femenina (1,64 m) a la lámina (1,62 m)
MANO, PIE = .93, .84              # manos y pies de la lámina, más pequeños que los de la malla
BRAZO = .84                       # grosor de los brazos
HOMBRO = (.027, .012)             # lo que entra el hombro y lo que va hacia atrás: en la lámina son más estrechos
ESQUELETO = "Esqueleto"
DEDOS = ("pulgar", "indice", "corazon", "anular", "menique")


def leer(o): P = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get("co", P); return P.reshape(-1, 3)
def poner(o, P): o.data.vertices.foreach_set("co", np.asarray(P, np.float32).ravel()); o.data.update()


def desplazamiento():
    """Función p -> p + d que lleva un punto de la malla masculina a la femenina."""
    with bpy.data.libraries.load(C.BASE) as (a, b): b.objects = ["GEO-body_male_realistic", "GEO-body_female_realistic"]
    M, F = (leer(o) for o in b.objects); D = F - M; k = KDTree(len(M))
    for i, p in enumerate(M): k.insert(p, i)
    k.balance()
    for o in b.objects: m = o.data; bpy.data.objects.remove(o); bpy.data.meshes.remove(m)
    def piel(P):   # para vértices: el suyo, o la media de los tres más cercanos si nació al cortar
        sal = np.empty_like(P)
        for i, p in enumerate(P):
            q = k.find_n(p, 3); sal[i] = p + (D[q[0][1]] if q[0][2] < 1e-5 else np.average([D[a[1]] for a in q], axis=0, weights=[1 / (a[2] + 1e-5) for a in q]))
        return sal
    def dentro(p, s=.035):   # para articulaciones: la media de lo que las rodea
        q = k.find_n(p, 260); w = np.exp(-(np.array([a[2] for a in q]) - q[0][2]) ** 2 / (2 * s * s)); return np.asarray(p) + np.average([D[a[1]] for a in q], axis=0, weights=w)
    return piel, dentro


def mover_huesos(r, f):
    """Lleva cada hueso con f (cabeza y cola) y conserva hacia dónde mira."""
    bpy.context.view_layer.objects.active = r; bpy.ops.object.mode_set(mode="EDIT"); E = r.data.edit_bones; an = {e.name: (np.array(e.head), np.array(e.tail), e.z_axis.copy()) for e in E}
    for e in E: h, t, _ = an[e.name]; e.head, e.tail = Vector(f(e.name, h)), Vector(f(e.name, t))
    for e in E: e.align_roll(an[e.name][2])
    bpy.ops.object.mode_set(mode="OBJECT")


def pesos(o):
    n = [g.name for g in o.vertex_groups]; W = np.zeros((len(o.data.vertices), len(n)))
    for v in o.data.vertices:
        for g in v.groups: W[v.index, g.group] = g.weight
    return W / np.maximum(W.sum(1, keepdims=True), 1e-9), n


def de(n): return n.split(".")[0].rstrip("123")
def lado(n): return n[-1] if n[-2:-1] == "." else ""


def afinar(o, r):
    """Manos y pies a su tamaño, desde la muñeca y el tobillo, y brazos más finos; malla y huesos a la vez."""
    P = leer(o); W, n = pesos(o); b = r.data.bones; Q = P.copy(); mueve = {}
    for la in "LR":
        for h in ("brazo", "antebrazo"):
            q = b[f"{h}.{la}"]; a = np.array(q.head_local); d = np.array(q.tail_local) - a; l = np.linalg.norm(d); d /= l; s = (P - a) @ d; R = P - a - np.outer(s, d); w = W[:, n.index(f"{h}.{la}")]; Q += (w * paso(s / l, -.1, .3) if h == "brazo" else w)[:, None] * R * (BRAZO - 1)
        for raiz, k, hijos in (("mano", MANO, ("mano", *DEDOS)), ("pie", PIE, ("pie", "dedos"))):
            c = np.array(b[f"{raiz}.{la}"].head_local); c = c if raiz == "mano" else np.array([c[0], c[1], 0]); w = W[:, [i for i, x in enumerate(n) if lado(x) == la and de(x) in hijos]].sum(1); Q += w[:, None] * (P - c) * (np.array([k, k, 1 if raiz == "pie" else k]) - 1)
            for x in b:
                if lado(x.name) == la and de(x.name) in hijos: mueve[x.name] = (c, np.array([k, k, 1 if raiz == "pie" else k]))
    poner(o, Q); mover_huesos(r, lambda x, p: mueve[x][0] + (p - mueve[x][0]) * mueve[x][1] if x in mueve else p)


def hombros(o, r):
    """Estrecha los hombros: los brazos se mueven enteros; las clavículas y lo alto del pecho, cada vez menos hacia el centro."""
    P = leer(o); W, n = pesos(o); br = W[:, [i for i, x in enumerate(n) if lado(x) and de(x) in ("brazo", "antebrazo", "mano", *DEDOS)]].sum(1); k = br + (1 - br) * paso(np.abs(P[:, 0]), .045, .150) * paso(P[:, 2], 1.10, 1.24); d = lambda x, k: np.stack([-np.sign(x) * HOMBRO[0] * k, HOMBRO[1] * k, 0 * k], -1); poner(o, P + d(P[:, 0], k))
    def f(x, p): q = float(de(x) in ("brazo", "antebrazo", "mano", *DEDOS)) if de(x) != "clavicula" else float(paso(abs(p[0]), .045, .150)); return p + d(p[0], np.float64(q))
    mover_huesos(r, f)


def rodillas(r):
    """La rodilla, algo por delante de la línea entre la cadera y el tobillo: así dobla hacia delante con los controles."""
    bpy.context.view_layer.objects.active = r; bpy.ops.object.mode_set(mode="EDIT"); E = r.data.edit_bones
    for la in "LR":
        a, k, t = E[f"muslo.{la}"].head.copy(), E[f"pierna.{la}"].head.copy(), E[f"pierna.{la}"].tail.copy(); q = a.lerp(t, (a.z - k.z) / (a.z - t.z)) + Vector((0, -.016, 0)); E[f"muslo.{la}"].tail = q; E[f"pierna.{la}"].head = q
        for h in ("muslo", "pierna"): E[f"{h}.{la}"].align_roll(Vector((0, -1, 0)))
        c = E[f"ctrl rodilla.{la}"]; c.head, c.tail = q + Vector((0, -.50, 0)), q + Vector((0, -.57, 0))
    bpy.ops.object.mode_set(mode="OBJECT")


def controles(r):
    """Los controles de manos y pies vuelven a coincidir con sus huesos."""
    bpy.context.view_layer.objects.active = r; bpy.ops.object.mode_set(mode="EDIT"); E = r.data.edit_bones
    for la in "LR":
        for c, h in (("ctrl mano", "mano"), ("ctrl pie", "pie")): e = E[f"{c}.{la}"]; e.matrix = E[f"{h}.{la}"].matrix.copy(); e.length = .12
        q = E[f"antebrazo.{la}"].head.copy(); c = E[f"ctrl codo.{la}"]; c.head, c.tail = q + Vector((0, .45, 0)), q + Vector((0, .52, 0))
    bpy.ops.object.mode_set(mode="OBJECT")


def construir():
    """Cuerpo (malla con pesos) y esqueleto, en reposo y a la talla de la lámina."""
    o = C.malla(); r = C.esqueleto(o); n = C.pesos(o, r); piel, dentro = desplazamiento(); fijos = {"raiz"}
    poner(o, piel(leer(o)) * TALLA + [0, 0, ALZA]); mover_huesos(r, lambda x, p: p if x in fijos else dentro(p) * TALLA + [0, 0, ALZA])
    bpy.context.view_layer.update(); afinar(o, r); hombros(o, r); rodillas(r); controles(r); r.name = r.data.name = ESQUELETO; bpy.context.view_layer.update(); C.cinematica(r); C.ajustar_polos(r)
    next(m for m in o.modifiers if m.type == "ARMATURE").use_deform_preserve_volume = True; o.data.polygons.foreach_set("use_smooth", [True] * len(o.data.polygons))
    print("CUERPO MUJER", len(o.data.vertices), "vértices,", n, "grupos,", len(r.data.bones), "huesos"); return o, r


def dar_pesos(o, W, n):
    for j, x in enumerate(n):
        if W[:, j].max() > .01:
            g = o.vertex_groups.get(x) or o.vertex_groups.new(name=x)
            for i in np.nonzero(W[:, j] > .002)[0]: g.add([int(i)], float(W[i, j]), "REPLACE")


def armar(o, r):
    """Cuelga una malla con pesos del esqueleto."""
    o.parent = r; m = o.modifiers.new("Esqueleto", "ARMATURE"); m.object = r; m.use_deform_preserve_volume = True; o.modifiers.move(len(o.modifiers) - 1, 0); return o


def trozo(o, nombre, vale, niveles=2):
    """Copia fina de la parte del cuerpo donde vale(P) es cierto en todos los vértices de la cara, con sus pesos: solo se dibuja la piel que se ve."""
    P = leer(o); ok = vale(P); me = o.data.copy(); q = bpy.data.objects.new(nombre, me); bpy.context.scene.collection.objects.link(q); [q.vertex_groups.new(name=g.name) for g in o.vertex_groups]
    b = bmesh.new(); b.from_mesh(me); b.verts.ensure_lookup_table(); bmesh.ops.delete(b, geom=[v for v in b.verts if not ok[v.index]], context="VERTS"); b.to_mesh(me); b.free()
    m = q.modifiers.new("s", "SUBSURF"); m.levels = niveles; m.boundary_smooth = "PRESERVE_CORNERS"; n = bpy.data.meshes.new_from_object(q.evaluated_get(bpy.context.evaluated_depsgraph_get())); q.modifiers.clear(); q.data = n; n.name = nombre; bpy.data.meshes.remove(me); n.materials.clear(); n.polygons.foreach_set("use_smooth", [True] * len(n.polygons)); return q


# postura de la lámina: brazos caídos y algo abiertos por la manga, dorso de la mano hacia fuera, pies juntos y casi rectos
RELAJADA = {"indice": (12, 26, 36, 1), "corazon": (17, 34, 46, 0), "anular": (22, 42, 54, -1), "menique": (28, 50, 62, -3), "pulgar": ((.84, .44, .32), (.95, .18, .24), (.99, .05, .12))}
def _lado(la): s = 1 if la == "L" else -1; return {f"ctrl mano.{la}": ((s * .214, -.004, .815), ((s * .02, -.10, -1), (s, -.16, 0))), f"ctrl codo.{la}": ((s * .42, .60, 1.02), None), f"ctrl pie.{la}": ((s * .068, .024, None), (0, 0, s * 3)), f"ctrl rodilla.{la}": ((s * .10, -1.0, .44), None)}
LAMINA = dict(pelvis=(0, 0, 0), giros={}, ik={"brazo_L": 1, "brazo_R": 1, "pierna_L": 1, "pierna_R": 1}, ctrl={**_lado("L"), **_lado("R")}, manos={"L": RELAJADA, "R": RELAJADA})


def con_altura(r, pose):
    """Las poses dejan en None la altura del tobillo: es la que tiene con el pie plano."""
    q = {**pose, "ctrl": dict(pose["ctrl"])}
    for la in "LR":
        k = f"ctrl pie.{la}"; (x, y, h), g = q["ctrl"][k]
        if h is None: q["ctrl"][k] = ((x, y, float(r.data.bones[f"pie.{la}"].head_local.z)), g)
    return q


def posar(r, pose, clave=None): B.posar(r, con_altura(r, pose), clave)
