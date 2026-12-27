"""Monta un hombre del pueblo a partir de su ficha: cuerpo robusto, cabeza, pelo, barba, túnica, faja, calzón y sandalias, cada pieza en su objeto.

    blender -b --factory-startup -P aldeano.py -- --ficha fichas/pescador.json --blend Pescador.blend [--sin-utensilios]

Una ficha (JSON) dice qué cara, peinado, barba, colores de la gama y piezas lleva; «sin» quita prendas por su nombre («Faja», «Sandalias», «Cordón»…). El esqueleto y los nombres son
siempre los mismos, así que las poses de faenas.py valen para todos.
"""
import json, os, sys, time
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, AQUI)
import papel as L, cuerpo_robusto as CU
import bpy
import numpy as np
import gama, base as B, personaje as PE, rostro as RO, cabeza as K, tema_anime as T
import prendas as PR, pintura as PT, sandalias as SD, cabezas as CA

GRUPOS = (("Sandalias", ("Suela", "Correas", "Venda")), ("Calzón", ("Calzón",)), ("Faja", ("Faja", "Cabo", "Nudo")), ("Túnica", ("Túnica", "Manga", "Cordón")))
grupo_de = lambda n: next(g for g, p in GRUPOS if n.startswith(p))


def unas(cu, r, piel):
    """Las uñas de personajes/, apenas más claras que la piel: manos de trabajo, sin brillo."""
    a, b, t = gama.GAMA[piel]; gama.GAMA[f"Uña de {piel}"] = (a, b, tuple("#" + "".join(f"{round(int(h[i:i + 2], 16) * .88 + v * .12):02X}" for i, v in ((1, 255), (3, 236), (5, 226))) for h in t)); return PE.unas(cu, r, piel)


def en_postura(o):
    """Puntos, normales y caras del cuerpo ya colocado."""
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data; P, N = np.empty(len(e.vertices) * 3), np.empty(len(e.vertices) * 3); e.vertices.foreach_get("co", P); e.vertices.foreach_get("normal", N); return P.reshape(-1, 3), N.reshape(-1, 3), [tuple(f.vertices) for f in e.polygons]


def construir(ficha):
    c = ficha["colores"]; sin = ficha.get("sin", []); quita = lambda n: any(q in n or q in grupo_de(n) for q in sin); t = time.time(); cu, r = CU.construir(); next(m for m in cu.modifiers if m.type == "ARMATURE").use_deform_preserve_volume = True; r.name = r.data.name = f"Esqueleto de {ficha['nombre']}"
    B.posar(r, CU.HOJA); J = B.articulaciones(r); P, N, F = en_postura(cu); W, n = CU.pesos(cu); y, x = L.alto(P[:, 2]), np.abs(P[:, 0]) / L.MM; H = PT.hoja()
    if not quita("Túnica"):   # bajo la manga, el brazo es algo más fino: así no la atraviesa y sigue ahí cuando la manga se recoge
        d0 = np.array([g.split(".")[0] for g in n])[np.argmax(W, 1)]; V = CU.leer(cu)
        for la, s in (("L", 1), ("R", -1)): b = r.data.bones[f"brazo.{la}"]; a = np.array(b.head_local); e = np.array(b.tail_local) - a; e /= np.linalg.norm(e); q = (d0 == "brazo") & (V[:, 0] * s > 0) | (W[:, n.index(f"brazo.{la}")] > .3); pie = a + np.outer((V[q] - a) @ e, e); k = np.interp(y[q] + np.clip(x[q] - 70, 0, 40) * .5, [350, 394], [.74, 1.0]); V[q] = pie + (V[q] - pie) * k[:, None]
        V[:, 2] -= .007 * np.interp(x, [38, 47, 90, 100], [0, 1, 1, 0]) * (y < 300) * (V[:, 2] > 1.2)   # y los hombros, un poco más bajos que la tela
        CU.poner(cu, V); bpy.context.view_layer.update(); P, N, F = en_postura(cu)
    piezas = PR.construir(P, W, n, ficha.get("escote_roto", False)); cuerpo = PT.arbol([], [(P, F)]); piezas += [SD.venda(la, P, W, n, cuerpo) for la in "LR"]; piezas = [p for p in piezas if not quita(p.nombre)]; tapa = PT.arbol(piezas, [(P, F)])
    ropa = PT.vestir(piezas, r, c, tapa, H, ficha.get("trama", .11)); hay = {grupo_de(p.nombre) for p in piezas}; do = np.array([g.split(".")[0].rstrip("123") for g in n])[np.argmax(W, 1)]; miembro = np.isin(do, ("brazo", "antebrazo", "mano", "pulgar", "indice", "corazon", "anular", "menique", "pie", "dedos"))
    cubre = ~miembro & (y > (346 if "Túnica" in hay else 440)) & (y < 652) | (do == "brazo") & (y < 346) & (x < 74) & ("Túnica" in hay); cartas = PT.piel(cu, P, N, W, n, J, c["piel"], c["calzon"], H, tapa, cubre)
    if "Túnica" in hay: import caidas as CD; CD.aplicar(r, ropa)
    if "Sandalias" not in sin: ropa += SD.suela_y_correas(cu, r, c["sandalias"])
    # lo que la ropa tapa siempre no se dibuja: así no la atraviesa al moverse
    ve = np.ones(len(P), bool)
    if "Túnica" in hay: ve &= ~((y < 320) & (x > np.interp(y, [254, 262, 270, 285, 330], [50, 57, 50, 44, 40])) | (y > 336) & (y < 470) & ~miembro & (x < 84) | (y > 259.6) & (y < 340) & (x > 22) & (P[:, 1] > L.py_(608)) & ~miembro | (do == "brazo") & ((y < 330) | (x < 79) & (y < 369)) | (y > np.interp(x, [0, 10, 16, 28, 36, 42], [334, 312, 302, 294, 286, 276])) & (y < 340) & ~miembro)
    if "Túnica" in hay and "Calzón" in hay: ve &= ~((y >= 470) & (y < 566) & ~miembro)
    g = cu.vertex_groups.new(name="a la vista"); g.add([int(i) for i in np.nonzero(ve)[0]], 1, "REPLACE"); m = cu.modifiers.new("Solo lo que se ve", "MASK"); m.vertex_group = g.name; un = unas(cu, r, c["piel"])
    m = cu.modifiers.new("Suave", "SUBSURF"); m.levels = m.render_levels = 1; T.linea(cu, PT.TINTA, .0026, 1); cu.name = cu.data.name = "Cuerpo"; cu.parent = r; D = CA.construir(ficha, r)
    if "laminas" in D: import dibujo_cabeza as DC; DC.cuello(D["laminas"], cu, P, N, cartas["cuello"], D, [(P, F)], c["piel"])
    col = bpy.data.collections.new(ficha["nombre"]); bpy.context.scene.collection.children.link(col); grupos = {"Cabeza": D["cabeza"], "Pelo": D["pelo"], "Cuerpo": [cu, *un]}
    for o in ropa: grupos.setdefault(grupo_de(o.name), []).append(o)
    for k, l in grupos.items():
        q = bpy.data.collections.new(f"{ficha['nombre']}: {k}"); col.children.link(q)
        for o in l:
            for w in list(o.users_collection): w.objects.unlink(o)
            q.objects.link(o)
    for w in list(r.users_collection): w.objects.unlink(r)
    col.objects.link(r); r.delta_location.z = 0 if "Sandalias" in sin else SD.ALTO_SUELA; bpy.context.view_layer.update(); print(f"ALDEANO {ficha['nombre']}: {len(col.all_objects)} objetos en {time.time() - t:.1f} s", flush=True); return col, r


expresion = PE.expresion


def main():
    a = sys.argv[sys.argv.index("--") + 1:]; arg = lambda k, d=None: a[a.index("--" + k) + 1] if "--" + k in a else d; bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.preferences.filepaths.save_version = 0
    ficha = json.load(open(arg("ficha", os.path.join(AQUI, "fichas", "pescador.json")))); col, r = construir(ficha)
    import faenas as FA, utensilios as UT; UT.construir(r) if "--sin-utensilios" not in a else None; FA.biblioteca(r); FA.poner(r, "Lámina")
    T.sol((-.62, -.66, .52)); T.render(bpy.context.scene); L.camara("F", None, 3); col.asset_mark(); col.asset_data.description = ficha.get("descripcion", ficha["nombre"]); bpy.ops.file.pack_all(); sal = os.path.abspath(arg("blend", os.path.join(AQUI, ficha["nombre"] + ".blend"))); bpy.ops.wm.save_as_mainfile(filepath=sal, compress=True); print("ALDEANO guardado", sal)


if __name__ == "__main__": main()
