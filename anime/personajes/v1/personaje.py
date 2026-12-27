"""Monta un personaje a partir de su ficha: cuerpo y esqueleto comunes, cabeza, pelo, barba, traje y zapatos, cada pieza en su objeto.

    blender -b --factory-startup -P personaje.py -- --ficha fichas/antagonista.json --blend Antagonista.blend

Una ficha (JSON) dice qué cara, peinado, barba, piezas y colores de la gama lleva. Las piezas salen siempre con los mismos nombres y el mismo esqueleto, así que las poses de
movimientos.py valen para todos.
"""
import json, os, sys, time
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, AQUI)
import bpy
import numpy as np
from mathutils import Matrix
import base as B, craneo as CR, rostro as RO, cabello as CB, traje as TR, calzado as CZ, acabado as A, colores
import cabeza as K, tema_anime as T
from cabeza import paso

CARAS = {"antagonista": RO.ANTAGONISTA, "sereno": RO.SERENO}
PEINADOS = {"atras": CB.ATRAS, "raso": CB.RASO, "calvo": None}
TINTA = "Tinta negra"


def colgar(o, r, h="cabeza"): b = r.data.bones[h]; o.parent = r; o.parent_type = "BONE"; o.parent_bone = h; o.matrix_basis = Matrix(); o.matrix_parent_inverse = (b.matrix_local @ Matrix.Translation((0, b.length, 0))).inverted()   # en reposo, sin mover


ESCALA, EJE = .965, (0, CR.CARA_Y + 110 * CR.U, CR.CARA_Z)   # el recuadro de la cara está dibujado algo mayor que la figura


def encoger(o):
    """La cabeza se mide en el recuadro y se ajusta a la figura en el objeto, no en la malla: los materiales de los ojos cuentan píxeles de la cara."""
    from mathutils import Vector; e = Vector(EJE); o.matrix_basis = Matrix.Translation(e) @ Matrix.Scale(ESCALA, 4) @ Matrix.Translation(-e)


def manos(cu, r, piel):
    """Del cuerpo solo se ven las manos y un tramo de antebrazo, que entra en la manga."""
    P = np.empty(len(cu.data.vertices) * 3); cu.data.vertices.foreach_get("co", P); P = P.reshape(-1, 3); g = cu.vertex_groups.new(name="a la vista"); ver = np.zeros(len(P), bool)
    for la in "LR":
        b = r.data.bones; a, m = np.array(b[f"antebrazo.{la}"].head_local), np.array(b[f"mano.{la}"].head_local); d = (m - a) / np.linalg.norm(m - a); ver |= ((P - m) @ d > -.055) & (np.linalg.norm(P - m, axis=1) < .24) & (np.sign(P[:, 0]) == (1 if la == "L" else -1)) & (np.abs(P[:, 0]) > .20)
    g.add([int(i) for i in np.nonzero(ver)[0]], 1, "REPLACE"); m = cu.modifiers.new("Solo lo que se ve", "MASK"); m.vertex_group = g.name; m = cu.modifiers.new("Suave", "SUBSURF"); m.levels = m.render_levels = 1; cu.data.materials.clear(); cu.data.materials.append(T.figura("Piel de las manos", piel, **K.AJ_PIEL)); T.linea(cu, TINTA, .0016, 1); cu.name = cu.data.name = "Manos"


def construir(ficha):
    c = ficha["colores"]; t = time.time(); cu, r = B.construir(); B.posar(r, B.LAMINA); J = B.articulaciones(r); r.name = r.data.name = f"Esqueleto de {ficha['nombre']}"
    piezas = [p for p in TR.construir() + CZ.construir(J) if not any(q in p.nombre for q in ficha.get("sin", []))]; os_ = A.vestir(piezas, r, c)
    cara = CARAS[ficha["cara"]]; cara = cara if ficha.get("barba", True) else RO.afeitar(cara); pei = PEINADOS[ficha["peinado"]]; cara = cara if pei else RO.rapar(cara); D = RO.construir(CB.con_nuca(cara, pei) if pei else cara, c["piel"], c["iris"], c["pelo"], c.get("barba", c["pelo"]), TINTA); pe = CB.construir(pei, cara, c["pelo"], TINTA) if pei else []
    for n, w in D["pesos"].items(): g = D["cuello"].vertex_groups.new(name=n); [g.add([int(i)], float(w[i]), "REPLACE") for i in np.nonzero(w > 1e-4)[0]]
    cl = D["cuello"]; cl.parent = r; m = cl.modifiers.new("Esqueleto", "ARMATURE"); m.object = r; cl.modifiers.move(len(cl.modifiers) - 1, 0); mu = [o for o in D["rasgos"] if o.name.startswith("Músculo")]; ca = [D["cabeza"], *pe, *[o for o in D["rasgos"] if o not in mu]]
    for o in ca: colgar(o, r); encoger(o)
    for o in mu: colgar(o, r, "cuello")
    RO.controlar(r, [D["cabeza"], *D["rasgos"]]); manos(cu, r, c["piel"]); cu.parent = r
    col = bpy.data.collections.new(ficha["nombre"]); bpy.context.scene.collection.children.link(col)
    grupos = {"Cabeza": [D["cabeza"], cl, *D["rasgos"]], "Pelo": pe, "Cuerpo": [cu], "Calzado": [o for o in os_ if o.name.startswith(CALZADO)], "Traje": [o for o in os_ if not o.name.startswith(CALZADO)]}
    for n, l in grupos.items():
        k = bpy.data.collections.new(f"{ficha['nombre']}: {n}"); col.children.link(k)
        for o in l:
            for q in list(o.users_collection): q.objects.unlink(o)
            k.objects.link(o)
    for q in list(r.users_collection): q.objects.unlink(r)
    col.objects.link(r); bpy.context.view_layer.update(); print(f"PERSONAJE {ficha['nombre']}: {len(col.all_objects)} objetos en {time.time() - t:.1f} s"); return col, r


CALZADO = ("Zapato", "Suela", "Puntera", "Pala", "Boca.", "Talón", "Cordón")


def expresion(r, **v):
    """Pone la cara: los controles que no se nombran vuelven a cero."""
    b = r.pose.bones["cabeza"]
    for k in RO.EXPRESIONES: b[k] = float(v.get(k, 0))
    r.update_tag(); bpy.context.view_layer.update()


def main():
    A_ = sys.argv[sys.argv.index("--") + 1:]; arg = lambda k, d=None: A_[A_.index("--" + k) + 1] if "--" + k in A_ else d; bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.preferences.filepaths.save_version = 0
    ficha = json.load(open(arg("ficha", os.path.join(AQUI, "fichas", "antagonista.json")))); col, r = construir(ficha)
    import movimientos as MV
    MV.biblioteca(r); MV.poner(r, "Lámina"); T.sol((-.62, -.66, .52)); T.render(bpy.context.scene); import lamina as L; L.camara("F", (20, 270, 250, 975), 3); col.asset_mark(); col.asset_data.description = ficha.get("descripcion", ficha["nombre"]); bpy.ops.file.pack_all(); sal = os.path.abspath(arg("blend", os.path.join(AQUI, ficha["nombre"] + ".blend"))); bpy.ops.wm.save_as_mainfile(filepath=sal, compress=True); print("PERSONAJE guardado", sal)


if __name__ == "__main__": main()
