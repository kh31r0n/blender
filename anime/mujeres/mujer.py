"""Monta una mujer a partir de su ficha: cuerpo y esqueleto comunes, cabeza, cejas, pelo, túnica, faja, manto y sandalias, cada pieza en su objeto.

    blender -b --factory-startup -P mujer.py -- --ficha fichas/maria.json --blend Maria.blend [--reusar]

Otra mujer es otra ficha (JSON): cara, peinado, colores de la gama y piezas que no lleva. El esqueleto y los nombres de las piezas no cambian, así que las poses de
movimientos_mujer.py valen para todas. --pintar Túnica,Faja hornea solo esas prendas en construido/uv/ y termina;
--reusar monta con lo ya horneado (depende de la forma de la ropa, no de la ficha).
"""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hojas as H
import bpy
import numpy as np
import cuerpo_mujer as CM, rostro_mujer as RM, prendas_mujer as PR, pintura_mujer as PM, cabello_mujer as CB, calzado_mujer as CZ, apartar as AP, colores_mujer
import craneo as CR, rostro as RO, personaje as PE, tema_anime as T
from tema_anime import G

AQUI = H.AQUI; TINTA = "Tinta oscura"
PEINADOS = {"largo": CB.LARGO, "calvo": None}


def piel(color):
    """Piel del cuerpo: el tono claro de la cara y una sombra de borde limpio con la luz de la escena."""
    m = bpy.data.materials.new("Piel del cuerpo"); g = G(arbol=m.node_tree); d = g.n("ShaderNodeBsdfDiffuse"); d.inputs[0].default_value = (1, 1, 1, 1); s = g.n("ShaderNodeShaderToRGB"); g.con(d.outputs[0], s.inputs[0]); l = g.rgb(s.outputs[0])[0]; T._sale(g, g.mezcla(g.rampa(l, .16, .22), T.tono(color, "Medio"), T.tono(color))); m["gama"] = color; m.diffuse_color = T.lin_de(color); return m


def manos_y_pies(o, r, color):
    """Del cuerpo solo quedan el escote (aparte), las manos con un tramo de antebrazo, que entra en la manga, y los pies hasta media pierna."""
    b = r.data.bones; m = piel(color); os_ = []
    def mano(P):
        v = np.zeros(len(P), bool)
        for la, s in (("L", 1), ("R", -1)): a, k = np.array(b[f"antebrazo.{la}"].head_local), np.array(b[f"mano.{la}"].head_local); d = (k - a) / np.linalg.norm(k - a); v |= ((P - k) @ d > -.085) & (np.linalg.norm(P - k, axis=1) < .23) & (P[:, 0] * s > .20)
        return v
    for n, f in (("Manos", mano), ("Pies", lambda P: P[:, 2] < .30)): q = CM.trozo(o, n, f, 1); q.data.materials.append(m); CM.armar(q, r); T.linea(q, TINTA, .0014, 1); os_.append(q)
    return os_ + PE.unas(o, r, color)


def escote(o, r, color, mat):
    e = CM.trozo(o, "Escote", lambda P: (H.alto(P[:, 2]) < 253 - .55 * np.abs(P[:, 0]) / H.MM) & (np.abs(P[:, 0]) < .105)); P = CM.leer(e); W, n = CM.pesos(e); F = [tuple(p.vertices) for p in e.data.polygons]; e.data.materials.append(mat); RO.atributos(e, RM.pintar_cuello(P)); CM.armar(e, r); RM.contorno_cuello(e, TINTA); li = RM.lineas_escote(P, F, W, n, color)
    for q in li: CM.armar(q, r)
    return [e, *li], (P, F)


def visible(o, r, expr):
    """Se ve o no según el control «manto» del hueso «raiz»."""
    for c in ("hide_render", "hide_viewport"):
        d = o.driver_add(c).driver; d.type = "SCRIPTED"; v = d.variables.new(); v.name = "manto"; v.targets[0].id = r; v.targets[0].data_path = 'pose.bones["raiz"]["manto"]'; d.expression = expr


def con_manto(r, v): r.pose.bones["raiz"]["manto"] = float(v); r.update_tag(); bpy.context.view_layer.update()


def cuerpo():
    """Cuerpo y esqueleto en la postura de la lámina, con sus puntos, caras y pesos."""
    o, r = CM.construir(); RM.cuello(o); CM.posar(r, CM.LAMINA); P = np.array([v.co for v in o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices]); return (o, r, P, [tuple(p.vertices) for p in o.data.polygons], *CM.pesos(o))


def construir(ficha, reusar=False):
    t = time.time(); c = ficha["colores"]; sin = ficha.get("sin", []); o, r, P, F, W, n = cuerpo(); r.name = r.data.name = f"Esqueleto de {ficha['nombre']}"
    pz = [p for p in PR.construir(P, F, W, n, "Manto" not in sin) if not any(q in p.nombre for q in sin)]; ropa = PM.vestir(pz, r, c, reusar=reusar); D = RM.construir(ficha, r, TINTA); es, piel_ = escote(o, r, c["piel"], D["piel"])
    pei = PEINADOS[ficha.get("peinado", "largo")]; cab = D["cabeza"][0]; pelo = CB.largo(c["pelo"], TINTA, [(p.V, p.F) for p in pz if p.nombre == "Túnica" or p.nombre.startswith("Manga")] + [piel_], (CR.a_q(CM.leer(cab)), [tuple(p.vertices)[::-1] for p in cab.data.polygons]), pei) if pei else {}
    ma = next((p for p in pz if p.nombre == "Manto"), None)
    if ma and pelo: CB.bajo_manto(pelo["Pelo"], ma.V, ma.F, r); "Pelo bajo el manto" in pelo and CB.bajo_manto(pelo["Pelo bajo el manto"], ma.V, ma.F)
    for q in pelo.values(): CM.armar(q, r)
    cu = manos_y_pies(o, r, c["piel"]); sa = [] if "Sandalias" in sin else CZ.sandalias(o, r, c["cuero"], TINTA); me = o.data; bpy.data.objects.remove(o); bpy.data.meshes.remove(me)
    AP.montar(ropa, pz, cu[0], cu[1])
    ra = r.pose.bones["raiz"]; ra["manto"] = float(ficha.get("manto", 1) if "Manto" in ropa else 0); ra.id_properties_ui("manto").update(min=0, max=1, soft_min=0, soft_max=1, description="1: con el manto puesto; 0: sin manto y con la melena suelta")
    for q, e in ((ropa.get("Manto"), "manto < .5"), (pelo.get("Pelo bajo el manto"), "manto < .5"), (pelo.get("Melena"), "manto > .5")): q and visible(q, r, e)
    col = bpy.data.collections.new(ficha["nombre"]); bpy.context.scene.collection.children.link(col)
    for k, l in {"Cabeza": [*D["cabeza"], *es], "Cejas": D["cejas"], "Pelo": list(pelo.values()), "Cuerpo": cu, "Sandalias": sa, "Ropa": [q for x, q in ropa.items() if x != "Manto"], "Manto": [q for x, q in ropa.items() if x == "Manto"]}.items():
        s = bpy.data.collections.new(f"{ficha['nombre']}: {k}"); col.children.link(s)
        for q in l:
            for u in list(q.users_collection): u.objects.unlink(q)
            s.objects.link(q)
    for q in list(r.users_collection): q.objects.unlink(r)
    col.objects.link(r); bpy.context.view_layer.update(); print(f"MUJER {ficha['nombre']}: {len(col.all_objects)} objetos en {time.time() - t:.1f} s"); return col, r


def expresion(r, **v): PE.expresion(r, **v)


def main():
    A = sys.argv[sys.argv.index("--") + 1:]; arg = lambda k, d=None: A[A.index("--" + k) + 1] if "--" + k in A else d; bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.preferences.filepaths.save_version = 0
    if arg("pintar"): _, _, P, F, W, n = cuerpo(); PM.pintar(PR.construir(P, F, W, n), arg("pintar").split(",")); return
    ficha = json.load(open(arg("ficha", os.path.join(AQUI, "fichas", "maria.json")))); col, r = construir(ficha, "--reusar" in A)
    try: import movimientos_mujer as MM; MM.biblioteca(r); MM.poner(r, "Lámina")
    except ModuleNotFoundError as e: print("sin movimientos:", e)
    T.sol((-.62, -.66, .52)); T.render(bpy.context.scene); H.camara("F", None, 3); col.asset_mark(); col.asset_data.description = ficha.get("descripcion", ficha["nombre"]); bpy.ops.file.pack_all(); sal = os.path.abspath(arg("blend", os.path.join(AQUI, ficha["nombre"] + ".blend"))); bpy.ops.wm.save_as_mainfile(filepath=sal, compress=True); print("MUJER guardada", sal)


if __name__ == "__main__": main()
