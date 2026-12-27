"""Campos 3D para pintar las láminas de la v7: los calcula sobre la malla posada de `Jesus_anime_v5.blend` y los
renderiza desde la cámara exacta de cada lámina, una pieza cada vez. No guarda el .blend ni toca la geometría.

Como cada campo vive en la superficie 3D, todas las vistas ven el mismo valor en el mismo punto y las láminas
empalman sin costura al girar.

    blender -b Jesus_anime_v5.blend --factory-startup -P capas/campos_v7.py -- --salida construido/aux_pintado_v7/campos

Por pieza y vista escribe `<clave>_<vista>.png` (16 bits):
    R = oclusión local (AO de la propia pieza), G = curvatura (0,5 = plano; > 0,5 hondo; < 0,5 lomo),
    B = campo propio de la pieza, A = cobertura.
En «piel» escribe además `piel_zonas_<vista>.png`: R = puño (mano izquierda), G = mano que cuelga, B = pies.
"""
import math, os, sys
AQUI = os.path.dirname(os.path.abspath(__file__)); ANIME = os.path.dirname(AQUI)
sys.path[:0] = [ANIME, AQUI, os.path.join(ANIME, "medidas")]
import bpy
import numpy as np
import jesus as J, ropa, tema_anime as T
from pintado import laminas as L

# clave, objetos, modo, escala de lámina, radio de la oclusión (m)
PIEZAS = (
    ("tunica", ("Túnica",), "cuerpo", 4, .030),
    ("manto", ("Manto",), "cuerpo", 4, .040),
    ("piel", ("Cuerpo",), "cuerpo", 4, .012),
    ("cuerda", ("Cíngulo",), "cuerda", 2, .006),
    ("correas", ("Correas.L", "Correas.R"), "cuerpo", 2, .006),
    ("suela", ("Suela.L", "Suela.R"), "cuerpo", 2, .006),
)


def ruido3(P, semilla, ondas=((.22, 1.0), (.11, .6), (.06, .35))):
    """Ruido suave en el espacio (suma de ondas de direcciones fijas), de 0 a 1."""
    rr = np.random.default_rng(semilla); acc = np.zeros(len(P)); tot = 0.0
    for lam, a in ondas:
        for _ in range(3):
            d = rr.normal(size=3); d /= np.linalg.norm(d); acc += a * np.sin(2 * np.pi * (P @ d) / lam + rr.uniform(0, 6.28)); tot += a
    return np.clip(.5 + .5 * acc / tot * 1.7, 0, 1)


def curvatura(P, F, pasadas=2):
    V = ropa.Vecinos(len(P), F); N = ropa.normales(P, F)
    lap = V.media(P) - P; e = np.linalg.norm(P[V.e[:, 0]] - P[V.e[:, 1]], axis=1).mean()
    H = (lap * N).sum(1) / max(e, 1e-6)   # > 0 en los valles (el punto queda por debajo de sus vecinos)
    H = V.suave(H, pasadas); s = max(np.percentile(np.abs(H), 92), 1e-6)
    return np.clip(.5 + .5 * np.tanh(H / s), 0, 1)


def campo_bordes(o, P, F):
    """Correas: 0 en el borde de la tira; la costura va a 1,6-2,4 mm, a trazos de 3 mm a lo largo del borde."""
    ab = ropa.aristas_borde(F)
    if not ab: return np.zeros(len(P))
    bo = np.array(sorted({v for e in ab for v in e}))
    # longitud acumulada a lo largo de cada contorno: recorre los bucles de borde
    vec = {}
    for a, b in ab: vec.setdefault(a, []).append(b); vec.setdefault(b, []).append(a)
    s = {}; vis = set()
    for v0 in bo:
        if v0 in vis: continue
        cur, prev, acc = v0, None, 0.0
        while cur not in vis:
            vis.add(cur); s[cur] = acc; nx = [w for w in vec[cur] if w != prev and w not in vis]
            if not nx: break
            acc += float(np.linalg.norm(P[nx[0]] - P[cur])); prev, cur = cur, nx[0]
    from mathutils.kdtree import KDTree
    from mathutils import Vector
    kd = KDTree(len(bo))
    for i, v in enumerate(bo): kd.insert(Vector(P[v]), i)
    kd.balance(); d = np.zeros(len(P)); sv = np.zeros(len(P))
    for i, p in enumerate(P): _, j, dist = kd.find(Vector(p)); d[i] = dist; sv[i] = s.get(int(bo[j]), 0.0)
    banda = np.clip(1 - np.abs(d - .0020) / .0006, 0, 1); trazo = (np.mod(sv, .0030) < .0018).astype(float)
    return np.clip(banda * trazo, 0, 1) * .5 + np.clip(1 - d / .0007, 0, 1) * .5   # 0,5 costura + 0,5 borde


def zonas_piel(o):
    g = {vg.name: vg.index for vg in o.vertex_groups}; n = len(o.data.vertices); Z = np.zeros((n, 3))
    def suma(cond, k):
        idx = [i for nm, i in g.items() if cond(nm)]
        for v in o.data.vertices:
            for e in v.groups:
                if e.group in idx: Z[v.index, k] += e.weight
    mano = lambda L_: (lambda nm: nm.endswith("." + L_) and (nm.startswith(("mano", "pulgar", "indice", "índice", "medio", "anular", "menique", "meñique")) or nm[:-2][-1:].isdigit() and not nm.startswith(("dedos", "pie"))))
    suma(mano("L"), 0); suma(mano("R"), 1); suma(lambda nm: nm.startswith(("pie", "dedos")), 2)
    return np.clip(Z, 0, 1)


def material_campo(nombre, radio, transparente_slot1=False):
    m = bpy.data.materials.new(nombre); nt = m.node_tree; nt.nodes.clear(); nn, ln = nt.nodes, nt.links
    ao = nn.new("ShaderNodeAmbientOcclusion"); ao.only_local = True; ao.samples = 16; ao.inputs["Distance"].default_value = radio
    a1 = nn.new("ShaderNodeAttribute"); a1.attribute_name = "v7_curv"; a2 = nn.new("ShaderNodeAttribute"); a2.attribute_name = "v7_campo"
    cc = nn.new("ShaderNodeCombineColor"); ln.new(ao.outputs["AO"], cc.inputs[0]); ln.new(a1.outputs["Fac"], cc.inputs[1]); ln.new(a2.outputs["Fac"], cc.inputs[2])
    em = nn.new("ShaderNodeEmission"); ln.new(cc.outputs[0], em.inputs[0]); ou = nn.new("ShaderNodeOutputMaterial"); ln.new(em.outputs[0], ou.inputs[0]); return m


def material_zonas():
    m = bpy.data.materials.new("v7_zonas"); nt = m.node_tree; nt.nodes.clear(); nn, ln = nt.nodes, nt.links
    cc = nn.new("ShaderNodeCombineColor")
    for i, k in enumerate(("v7_z0", "v7_z1", "v7_z2")): a = nn.new("ShaderNodeAttribute"); a.attribute_name = k; ln.new(a.outputs["Fac"], cc.inputs[i])
    em = nn.new("ShaderNodeEmission"); ln.new(cc.outputs[0], em.inputs[0]); ou = nn.new("ShaderNodeOutputMaterial"); ln.new(em.outputs[0], ou.inputs[0]); return m


def material_transparente():
    m = bpy.data.materials.new("v7_hueco"); nt = m.node_tree; nt.nodes.clear(); t = nt.nodes.new("ShaderNodeBsdfTransparent"); o = nt.nodes.new("ShaderNodeOutputMaterial"); nt.links.new(t.outputs[0], o.inputs[0]); return m


def pon_attr(o, nombre, val):
    me = o.data
    if nombre in me.attributes: me.attributes.remove(me.attributes[nombre])
    me.attributes.new(nombre, "FLOAT", "POINT").data.foreach_set("value", np.asarray(val, np.float32))


def main():
    A = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    sal = os.path.abspath(A[A.index("--salida") + 1]) if "--salida" in A else os.path.join(ANIME, "construido", "aux_pintado_v7", "campos")
    solo = A[A.index("--solo") + 1].split(",") if "--solo" in A else None
    os.makedirs(sal, exist_ok=True)
    r = bpy.data.objects["Esqueleto de Jesús"]; J.poner(r, ropa.POSE); bpy.context.view_layer.update(); sc = bpy.context.scene
    T.render(sc, 100, 100, 16); sc.render.film_transparent = True; sc.render.image_settings.color_depth = "16"; sc.render.filter_size = 1.0
    for o in bpy.data.objects:
        if o.type == "MESH":
            for m in o.modifiers:
                if m.name == "Línea": m.show_render = False
    malla = [o for o in bpy.data.objects if o.type == "MESH"]
    hueco = material_transparente(); zon = material_zonas()
    for clave, nombres, modo, esc, radio in PIEZAS:
        if solo and clave not in solo: continue
        obs = [bpy.data.objects[n] for n in nombres]
        for o in obs:
            P, F = L.puntos_exterior_posados(o, modo); pon_attr(o, "v7_curv", curvatura(P, F))
            if clave in ("tunica", "manto"): campo = ruido3(P, 7 if clave == "manto" else 11)
            elif clave == "correas": campo = campo_bordes(o, P, F)
            elif clave == "suela": z = P[:, 2]; campo = (z - z.min()) / max(z.max() - z.min(), 1e-6)
            elif clave == "piel":
                Z = zonas_piel(o); campo = np.zeros(len(P))
                for k in range(3): pon_attr(o, f"v7_z{k}", Z[:, k])
            else: campo = np.zeros(len(P))
            pon_attr(o, "v7_campo", campo)
        mc = material_campo("v7_campo_" + clave, radio)
        guarda = {o.name: [s.material for s in o.material_slots] for o in obs}
        for o in obs:
            for i, s in enumerate(o.material_slots): s.material = hueco if (i >= 1 and o.name in ("Manto", "Túnica")) else mc
        vis = {o.name: o.visible_camera for o in malla}
        for o in malla: o.visible_camera = o in obs
        for v in L.VISTAS_CUERPO:
            L.camara_vista(sc, v, esc); sc.render.filepath = os.path.join(sal, f"{clave}_{v}.png"); bpy.ops.render.render(write_still=True)
            if clave == "piel":
                for o in obs:
                    for s in o.material_slots: s.material = zon
                sc.render.filepath = os.path.join(sal, f"piel_zonas_{v}.png"); bpy.ops.render.render(write_still=True)
                for o in obs:
                    for s in o.material_slots: s.material = mc
        for o in malla: o.visible_camera = vis[o.name]
        for o in obs:
            for s, m in zip(o.material_slots, guarda[o.name]): s.material = m
        print("CAMPOS", clave, "hechos")


if __name__ == "__main__": main()
