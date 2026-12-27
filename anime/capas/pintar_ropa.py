"""Pone sobre Jesús completo (v5) las sombras y los brillos pintados de la ropa, en un archivo nuevo. No cambia ni un vértice.

    blender -b --factory-startup -P capas/pintar_ropa.py -- --blend Jesus_anime_v6.blend [--base Jesus_anime_v5.blend] [--tinta cintas|lamina]

Las láminas (construido/laminas_v4/) se pintaron sobre Jesus_anime_v4.blend, que lleva la cabeza de la v3. De ellas solo se usan la túnica y el manto: las del pelo
pintaban la cabeza vieja, y la nueva ya trae su pintura.
"""
import os, sys
AQUI = os.path.dirname(os.path.abspath(__file__)); ANIME = os.path.dirname(AQUI); sys.path[:0] = [ANIME, AQUI]
import bpy
import jesus as J, ropa
from pintado import laminas as L

PRENDAS = ("tunica", "manto")
APROBADOS = ("Jesus_anime.", "Jesus_lago", "Jesus_anime_v2", "Jesus_anime_v3", "Jesus_anime_v4", "Jesus_anime_v5", "Jesus_cabeza", "Jesus_calvo")


def tinta_limpia(r):
    """Los pliegues conservan las líneas de tinta de la v3, limpias y apoyadas en la tela. Las de las láminas salieron en escalera y en la túnica falta la mayoría. Con «--tinta lamina» se usan las de las láminas."""
    r.pose.bones["raiz"]["tinta"] = 0.0; r.update_tag()
    for n in ("Tinta de la túnica", "Tinta del manto"):
        o = bpy.data.objects[n]; o.hide_render = o.hide_viewport = False
        for m in [m for m in o.modifiers if m.name == "Sustituido por lámina"]: o.modifiers.remove(m)


def main():
    A = sys.argv[sys.argv.index("--") + 1:]; op = lambda n, d: A[A.index(n) + 1] if n in A else d; sal = os.path.abspath(op("--blend", os.path.join(ANIME, "Jesus_anime_v6.blend")))
    assert not os.path.basename(sal).startswith(APROBADOS), "usa otro nombre: esa versión no se toca"
    bpy.ops.wm.open_mainfile(filepath=os.path.abspath(op("--base", os.path.join(ANIME, "Jesus_anime_v5.blend")))); r = bpy.data.objects["Esqueleto de Jesús"]
    L.PIEZAS_LAMINAS = tuple(p for p in L.PIEZAS_LAMINAS if p[0] in PRENDAS); hechas = L.proyectar_todo(r, os.path.join(ANIME, "construido", "laminas_v4")); assert set(hechas) == set(PRENDAS), f"faltan láminas: {set(PRENDAS) - set(hechas)}"
    if op("--tinta", "cintas") == "cintas": tinta_limpia(r)
    J.poner(r, ropa.POSE); bpy.ops.file.pack_all(); bpy.context.preferences.filepaths.save_version = 0; bpy.ops.wm.save_as_mainfile(filepath=sal, compress=True); print("PINTA guardado", sal)


if __name__ == "__main__": main()
