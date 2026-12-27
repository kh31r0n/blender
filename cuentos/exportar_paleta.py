"""Exporta la gama de 69 colores a paleta.json: [sombra, medio, sol, claro] por color, con la misma regla que usan los materiales.

    blender -b --factory-startup -P exportar_paleta.py
"""
import json, os, sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(AQUI, "../materiales/paletas"), os.path.join(AQUI, "../materiales/calle"), os.path.join(AQUI, "../materiales")]
import gama
from comun import lin


def srgb(c):
    c = [max(0, min(1, x)) for x in c[:3]]
    c = [12.92 * x if x <= .0031308 else 1.055 * x ** (1 / 2.4) - .055 for x in c]
    return "#" + "".join(f"{round(x * 255):02X}" for x in c)


salida = {}
for nombre, (familia, regla, v) in gama.GAMA.items():
    if isinstance(v, str):
        sol = lin(v)[:3]
        t = {k: gama.tono(sol, gama.REGLA[regla][k]["k"], gama.REGLA[regla][k]["p"]) for k in ("sombra", "medio")}
        blanco = lin(gama.BLANCO[regla])[:3]
        claro = [a + (b - a) * .35 for a, b in zip(sol, blanco)]
        tonos = [srgb(t["sombra"]), srgb(t["medio"]), v, srgb(claro)]
    else:
        tonos = [srgb(lin(x)) for x in v[:4]]
    salida[nombre] = {"familia": familia, "tonos": tonos}
json.dump(salida, open(os.path.join(AQUI, "paleta.json"), "w"), ensure_ascii=False, indent=1)
print("PALETA", len(salida))
for n, d in salida.items():
    print(f"{n:24s}", *d["tonos"])
