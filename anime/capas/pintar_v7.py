"""Jesús v7: la v5 con todas las láminas pintadas (ropa, manos y pies, cuerda y sandalias), en un archivo nuevo. No mueve ni un vértice.

    blender -b --factory-startup -P capas/pintar_v7.py -- --blend Jesus_anime_v7.blend [--base Jesus_anime_v5.blend] [--laminas construido/laminas_v7]

- Las láminas son de `construido/laminas_v7/` y se proyectan sin deformar las UV (`encajes_por_pieza={}`): se pintaron
  sobre la cámara exacta de la v5, así que caen al píxel sobre su malla.
- Cada material parte de su color de la v5 (`base_previa`): la lámina solo añade sombra, brillo y tinta.
- Las cintas de tinta de la v5 («Tinta de la túnica», «Tinta del manto», «Tinta del cuello») quedan enteras: las láminas
  no dibujan tinta donde ya hay cinta, así que no salen líneas dobles. `tinta` vale 1.
- Donde ninguna vista ve bien la piel (la palma derecha en «Saludo»), la cobertura baja a 0 y manda el material de la v5.
- No se proyectan láminas de pelo ni de cara: la cabeza aprobada ya trae su pintura.
"""
import os, sys
AQUI = os.path.dirname(os.path.abspath(__file__)); ANIME = os.path.dirname(AQUI); sys.path[:0] = [ANIME, AQUI, os.path.join(ANIME, "medidas")]
import bpy
import numpy as np
import jesus as J, ropa
from pintado import laminas as L

PIEZAS = ("tunica", "manto", "cuerda", "piel", "correas", "suela")
APROBADOS = ("Jesus_anime.", "Jesus_lago", "Jesus_anime_v2", "Jesus_anime_v3", "Jesus_anime_v4", "Jesus_anime_v5", "Jesus_anime_v6", "Jesus_cabeza", "Jesus_calvo")
OPCIONES = {
    "tunica": dict(base_previa=False, color_brillo="Lino crudo", tono_tinta="Medio", dominancia_tinta=True),
    "manto": dict(base_previa=False, color_brillo="Brillo manto", dominancia_tinta=True),
    "cuerda": dict(base_previa=True, color_brillo="Cuerda de yute", dominancia_tinta=True),
    "piel": dict(base_previa=False, color_brillo="Piel trigueña", dominancia_tinta=True),
    "correas": dict(base_previa=False, color_brillo="Cuero curtido", dominancia_tinta=True),
    "suela": dict(base_previa=False, color_brillo="Cuero curtido", dominancia_tinta=True),
}


def ajustar_cintas_v7(r):
    """Mantiene las cintas 3D donde mandan el frente y la vuelta curva de la cadera; oculta las franjas traseras
    regulares del manto (sustituidas por pliegues orgánicos) y los trazos del puño en «Tinta del cuello» (sustituidos
    por `piel_frente.png`), sin mover ningún vértice.
    """
    J.poner(r, ropa.POSE)
    bpy.context.view_layer.update()

    # 1. Tinta de la túnica: visible entera (el frente lleva R=0 y los lados respetan las 4 cintas traseras).
    ot = bpy.data.objects["Tinta de la túnica"]
    ot.hide_render = ot.hide_viewport = False
    for m in [m for m in ot.modifiers if m.name == "Sustituido por lámina"]:
        ot.modifiers.remove(m)

    # 2. Tinta del manto: conservar toda VUELTA (componente de ~14 300 vértices en la cadera derecha) y el frente de
    # CAIDA (Y <= 0.015); ocultar todas las cintas verticales regulares de la espalda/costado izquierdo de CAIDA.
    from mathutils import Vector
    from mathutils.kdtree import KDTree
    ob_manto = bpy.data.objects["Manto"]
    Pm_base, Fm_base = L.puntos_exterior_posados(ob_manto, "cuerpo")
    adj = [[] for _ in range(len(Pm_base))]
    for f in Fm_base:
        for a, b in zip(f, f[1:] + f[:1]):
            adj[a].append(b); adj[b].append(a)
    comp = np.full(len(Pm_base), -1, np.int32)
    cid, sizes = 0, []
    for i in range(len(Pm_base)):
        if comp[i] >= 0: continue
        st = [i]; comp[i] = cid; cnt = 0
        while st:
            u = st.pop(); cnt += 1
            for w in adj[u]:
                if comp[w] < 0: comp[w] = cid; st.append(w)
        sizes.append((cnt, cid)); cid += 1
    sizes.sort()
    pts_vuelta = Pm_base[comp == sizes[0][1]]
    kd_v = KDTree(len(pts_vuelta))
    for i, p in enumerate(pts_vuelta):
        kd_v.insert(Vector(p), i)
    kd_v.balance()

    om = bpy.data.objects["Tinta del manto"]
    om.hide_render = om.hide_viewport = False
    for m in [m for m in om.modifiers if m.name == "Sustituido por lámina"]:
        om.modifiers.remove(m)
    Pm, _ = L.puntos_exterior_posados(om, "cuerpo")
    keep = [i for i, p in enumerate(Pm) if (kd_v.find(Vector(p))[2] < 0.011) or (p[1] <= 0.015)]
    vg = om.vertex_groups.get("sin_lamina") or om.vertex_groups.new(name="sin_lamina")
    vg.remove(list(range(len(Pm))))
    if keep:
        vg.add(keep, 1.0, "REPLACE")
    mod = om.modifiers.new("Sustituido por lámina", "MASK")
    mod.vertex_group = vg.name

    # 3. Tinta del cuello: contiene solo los 6 trazos antiguos del puño; `piel_frente.png` los dibuja completos.
    oc = bpy.data.objects["Tinta del cuello"]
    oc.hide_render = oc.hide_viewport = True


def cobertura_por_visibilidad(o, modo="cuerpo"):
    """Baja los pesos donde ninguna vista ve la superficie de frente: así A = 0 y manda el material de la v5."""
    P, F = L.puntos_exterior_posados(o, modo); Fb = L.caras_visibles(o, F); Nd = L.direcciones_superficie(P, F, modo); q = np.zeros(len(P))
    for v in L.VISTAS_CUERPO:
        d = L.direccion_vista(P, v); vis = L.visibilidad_vista(P, Fb, F, v, modo); q = np.maximum(q, vis * np.clip((Nd * d).sum(1) / .35, 0, 1))
    k = np.clip((q - .15) / .30, 0, 1); k = k * k * (3 - 2 * k)
    for v in L.VISTAS_CUERPO:
        a = o.data.attributes.get(f"peso_{v}")
        if a: w = np.empty(len(a.data), np.float32); a.data.foreach_get("value", w); a.data.foreach_set("value", (w * k[:len(w)]).astype(np.float32))
    return float((k < .5).mean())


def main():
    A = sys.argv[sys.argv.index("--") + 1:]; op = lambda n, d: A[A.index(n) + 1] if n in A else d
    sal = os.path.abspath(op("--blend", os.path.join(ANIME, "Jesus_anime_v7.blend"))); car = os.path.abspath(op("--laminas", os.path.join(ANIME, "construido", "laminas_v7")))
    assert not os.path.basename(sal).startswith(APROBADOS), "usa otro nombre: esa versión no se toca"
    bpy.ops.wm.open_mainfile(filepath=os.path.abspath(op("--base", os.path.join(ANIME, "Jesus_anime_v5.blend")))); r = bpy.data.objects["Esqueleto de Jesús"]
    L.PIEZAS_LAMINAS = tuple(p for p in L.PIEZAS_LAMINAS if p[0] in PIEZAS)
    hechas = L.proyectar_todo(r, car, encajes_por_pieza={}, opciones_mat=OPCIONES)
    faltan = set(PIEZAS) - set(hechas); assert not faltan, f"faltan láminas: {faltan}"
    ajustar_cintas_v7(r)
    print("PINTA piel sin vista buena:", f"{cobertura_por_visibilidad(bpy.data.objects['Cuerpo']) * 100:.1f} % de los vértices")
    rb = r.pose.bones["raiz"]; rb["tinta"] = 1.0; rb["sombra_pintada"] = 1.0; rb["brillo_pintado"] = 1.0; r.update_tag()
    J.poner(r, ropa.POSE); bpy.ops.file.pack_all(); bpy.context.preferences.filepaths.save_version = 0; bpy.ops.wm.save_as_mainfile(filepath=sal, compress=True); print("PINTA guardado", sal)


if __name__ == "__main__": main()
