# Prueba de alineacion real: analiza las lineas de voz de un proyecto del agente de comic (tiempos.json) con su
# texto y escribe un lipsync.json por linea mas un informe (palabras casadas, fuera de vocabulario, cierres m/b/p
# frente a los minimos de energia).
#   blender -b --factory-startup -P tests/prueba_alineacion.py -- PROYECTO SALIDA [--pylib DIR] [--modelo DIR] [--sin-texto]
import sys, os, json
import numpy as np

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
def opt(n, d=None): return argv[argv.index(n) + 1] if n in argv else d
if opt("--pylib"): sys.path.insert(0, opt("--pylib"))
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(os.path.dirname(AQUI), "lipsync_lego"))
import nucleo as N
from nucleo import audio as AU

proy, salida = argv[0], argv[1]
modelo = opt("--modelo", os.path.expanduser("~/.config/blender/5.2/extensions/.user/user_default/lipsync_lego/modelos/vosk-model-small-es-0.42"))
os.makedirs(salida, exist_ok=True)
t = json.load(open(os.path.join(proy, "tiempos.json"), encoding="utf-8"))
informe = []
for e in t["escenas"]:
    for k, ln in enumerate(e["lineas"]):
        ruta = os.path.join(proy, ln["wav"])
        d = N.analizar(ruta, None if "--sin-texto" in argv else ln["texto"], modelo, log=None)
        nombre = f"e{e['id']}_{k}_{ln['quien']}"
        N.guardar(d, os.path.join(salida, nombre + ".json"))
        m, rate = AU.leer(ruta); rms, ref = AU.energia(m, rate)
        # cierres: energia en el centro del m/b/p frente a la de las vocales vecinas, y distancia al minimo local
        ratios, desfases = [], []
        fon = d["fonemas"]
        for i, f in enumerate(fon):
            if f["v"] != "MBP": continue
            c = 0.5 * (f["t0"] + f["t1"]); ic = int(c / AU.PASO)
            vec = [x for x in (fon[i - 1] if i > 0 else None, fon[i + 1] if i + 1 < len(fon) else None) if x and x["f"] in "aeiou"]
            if vec and ic < len(rms):
                ev = np.mean([rms[min(len(rms) - 1, int(0.5 * (x["t0"] + x["t1"]) / AU.PASO))] for x in vec])
                ratios.append(float(rms[ic] / max(ev, 1e-6)))
            a, b = max(0, ic - 6), min(len(rms), ic + 7)
            if b - a > 2: desfases.append(abs((a + int(np.argmin(rms[a:b]))) - ic) * AU.PASO * 24)
        org = {}
        for w in d["palabras"]: org[w["origen"]] = org.get(w["origen"], 0) + 1
        pista = N.pista(d, fps=24, f_inicio=1)
        fila = dict(linea=nombre, fuente=d["fuente"], palabras=len(d["palabras"]), origen=org, oov=d["oov"],
                    transcripcion=d["transcripcion"], texto=ln["texto"],
                    cierres=len(ratios), energia_cierre_vs_vocal=round(float(np.median(ratios)), 2) if ratios else None,
                    desfase_min_fotogramas=round(float(np.mean(desfases)), 2) if desfases else None,
                    visemas=" ".join(v for _, v in N.VI.cambios(pista)))
        informe.append(fila)
        print("LINEA " + json.dumps(fila, ensure_ascii=False))
json.dump(informe, open(os.path.join(salida, "informe.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
