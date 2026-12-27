"""Cabeza de un hombre del pueblo sobre el cuerpo robusto: cara, orejas, pelo y barba, a la escala de la hoja y con sus controles."""
import cuerpo_robusto as CU
import bpy
import numpy as np
from mathutils import Matrix, Vector
import cabeza as K, rostro as RO, rostros as RS, rizos as RZ, tema_anime as T, colores_pueblo

TINTA = "Tinta parda"


def colgar(o, r, h="cabeza"):
    """Pegada al hueso y a la escala de la hoja: en el objeto, no en la malla, porque los materiales de los ojos cuentan píxeles de la cara."""
    b = r.data.bones[h]; e = Vector(CU.EJE); o.parent = r; o.parent_type = "BONE"; o.parent_bone = h; o.matrix_parent_inverse = (b.matrix_local @ Matrix.Translation((0, b.length, 0))).inverted(); o.matrix_basis = Matrix.Translation(e) @ Matrix.Scale(CU.ESCALA, 4) @ Matrix.Translation(-e)


def construir(ficha, r):
    """Devuelve {"cabeza": [objetos], "pelo": [objetos]}. El cuello es del cuerpo. Si la ficha trae «dibujo», la cabeza lleva pintada esa hoja (dibujo_cabeza.py)."""
    c = ficha["colores"]; cara = RS.CARAS[ficha["cara"]]; pei = RZ.PEINADOS[ficha["peinado"]]; con = ficha.get("barba", True); cara = cara if con else RO.afeitar(cara); cara = cara if pei else RO.rapar(cara)
    D = RO.construir(cara, c["piel"], c["iris"], c["pelo"], c.get("barba", c["pelo"]), TINTA); mu = [o for o in D["rasgos"] if o.name.startswith("Músculo")]
    for o in [D["cuello"], *mu]: bpy.data.objects.remove(o)
    ra = [o for o in D["rasgos"] if o not in mu]; po = T.plano("Tinta parda suave", c["piel"], "Sombra", .80)
    if cara.get("mejilla"): ra += [K.tira(f"Pómulo.{'L' if s > 0 else 'R'}", RO.Lado(D["cabeza"], s), K.trazo(cara["mejilla"], 2.6, 26, "fino"), po, 1.0, 1) for s in (1, -1)]
    pe = RZ.construir(pei, cara, c["pelo"], TINTA) if pei else []
    if con: b = RZ.mechones_barba(cara, T.plano("Puntas de barba", c.get("barba", c["pelo"]), "Medio"), TINTA); RO.con_quijada(b, RO.CR.a_q(CU.leer(b)), cara); b.visible_shadow = False; ra.append(b)
    for o in [D["cabeza"], *ra, *pe]: colgar(o, r)
    sal = dict(cabeza=[D["cabeza"], *ra], pelo=pe)
    if ficha.get("dibujo"): import dibujo_cabeza as DC; sal["laminas"] = DC.aplicar(ficha["dibujo"], cara, sal, c)
    RO.controlar(r, sal["cabeza"]); return sal
