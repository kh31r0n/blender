#!/usr/bin/env python3
"""Crea un cuento por la API local y dice cuánto tarda cada parte.   ./crear.py [--idea "…"] [--valor perdon] [--estilo papel] [--lang es] [--listo ultimo-pan] [--edad gigantes --estilo hojas --amigo zorro]"""
import argparse, json, time, urllib.request
p = argparse.ArgumentParser(); [p.add_argument("--" + k, default=v) for k, v in dict(url="http://127.0.0.1:8768", idea="Su amigo Nico le rompió sin querer el dibujo que había hecho para la abuela", valor="perdon", estilo="papel", lang="es", listo=None, edad="3-6", amigo="oso", nombre="Valentina", espera="110").items()]; a = p.parse_args()
def pide(u, **d): return json.loads(urllib.request.urlopen(urllib.request.Request(a.url + u, json.dumps(d).encode(), {"Content-Type": "application/json", "Authorization": "Bearer " + "r" * 32})).read())
t = time.time(); c = pide("/api/cuentos/crear", look=dict(genero="nina", piel="morena", peinado="afro", ropa="jardinera"), nombre=a.nombre, estilo=a.estilo, edad=a.edad, amigo=a.amigo, listo=a.listo, valor=a.valor, idea=a.idea, lang=a.lang); visto = False
while time.time() - t < float(a.espera):
    v = pide("/api/cuentos/ver", id=c["id"])
    if v["paginas"] and not visto: visto = True; print("texto a los", round(time.time() - t, 1), "s:", v["titulo"])
    if v["estado"] in ("listo", "sin_voz", "error"): break
    time.sleep(.5)
print(v["estado"], "a los", round(time.time() - t, 1), "s; voz", round(sum(x["audio"]["seg"] for x in v["paginas"] if x["audio"]), 1), "s", v.get("error") or "")
for i, x in enumerate(v["paginas"], 1): print(i, x["escenario"], [(q["quien"], q["pose"]) for q in x["actores"]], (x["objeto"] or {}).get("id"), "|", " / ".join(l["quien"] + ": " + l["texto"] for l in x["lineas"]))
print(f"{a.url}/{'en/stories' if a.lang == 'en' else 'cuentos'}/#ver={c['id']}")
