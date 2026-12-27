"""Separa las rejillas de biblioteca.py en un WebP animado por personaje, más una imagen fija para el PDF y las miniaturas.

    python3 recortar.py <carpeta temporal> <biblioteca>     # borra la carpeta temporal al terminar bien
"""
import json, os, shutil, subprocess, sys
from concurrent.futures import ProcessPoolExecutor
from PIL import Image

CAL = {"fondos": 62, "protagonistas": 50, "secundarios": 54, "amigos": 56, "objetos": 84}


def una(a):
    ims, destino, cal, dur, opaco = a
    temporal = destino + ".tmp"
    ims[0].save(temporal, "WEBP", save_all=True, append_images=ims[1:], duration=dur, loop=0, quality=cal, method=3, alpha_quality=80, minimize_size=False, allow_mixed=False)
    os.replace(temporal, destino)
    return os.path.getsize(destino)


def main():
    tmp, sal = sys.argv[1:3]; r = json.load(open(os.path.join(tmp, "rejilla.json"))); w, h = r["cel"]; tot = 0; Image.MAX_IMAGE_PIXELS = None
    d = os.path.join(sal, r["estilo"], r["tipo"], *([] if r["tipo"] == "fondos" else [r["pose"]])); os.makedirs(d, exist_ok=True); cs = [Image.open(os.path.join(tmp, f"{k:03d}.png")) for k in range(r["n"])]
    if r["tipo"] == "fondos": cs = [c.convert("RGB") for c in cs]
    ms = [round(i*2000/r["n"]) for i in range(r["n"]+1)]
    dur = [b-a for a,b in zip(ms,ms[1:])]; limpia = 5 if r["pose"].startswith("monta") else 0   # montado, los pies cuelgan y asoman en la celda de abajo
    with ProcessPoolExecutor(8) as ex:
        tareas = []
        for i, k in enumerate(r["claves"]):
            x, y = i % r["col"] * w, i // r["col"] * h; trozos = [c.crop((x, y, x + w, y + h)) for c in cs]
            for t in trozos if limpia else (): t.paste((0, 0, 0, 0), (0, 0, w, limpia))
            tareas.append((trozos, os.path.join(d, k + ".webp"), CAL[r["tipo"]], dur, r["tipo"] == "fondos"))
        tot = sum(ex.map(una, tareas))
    n = len(r["claves"]); assert all(os.path.getsize(t[1]) > (256 if r["tipo"] == "objetos" else 2000) for t in tareas)
    shutil.rmtree(tmp); print("RECORTE", r["estilo"], r["tipo"], r["pose"], n, "bucles", round(tot / n / 1024), "KB de media")


if __name__ == "__main__": main()
