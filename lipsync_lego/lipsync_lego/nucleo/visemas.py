# VISEMAS: linea de tiempo continua de bocas y su muestreo por fotograma.
# - segmentos(): fonemas -> [(t0, t1, visema)] que cubre todo el audio. Huecos cortos entre palabras: la boca no
#   vuelve a reposo; huecos largos: reposo si hay silencio, y la envolvente (reposo/E/A) si suena algo sin palabras.
# - pista(): una boca por muestra (cada fotograma, o cada dos «en dos», en la paridad pedida). En cada ventana manda
#   el visema con mas cobertura ponderada; los cierres m/b/p de 30 ms o mas siempre se ven; anticipacion: la boca
#   va por delante del sonido.
import math
from collections import defaultdict
from . import audio as AU
from .fonetica_es import VISEMAS

PRIORIDAD = {"MBP": 1.6, "FV": 1.25, "A": 1.0, "E": 1.0, "I": 1.0, "O": 1.05, "U": 1.05, "L": 0.7, "C": 0.65,
             "reposo": 0.9}
UMBRAL_ENV = (0.18, 0.6)          # los de la envolvente del estilo parabola (b_parabola.UMBRAL_BOCA)

def _envolvente(rms, ref, i0, i1, paso, silencio_db):
    """Segmentos reposo/E/A para las ventanas [i0, i1) de energia."""
    out = []
    for i in range(max(0, i0), min(len(rms), i1)):
        lv = float(rms[i]) / ref
        v = "reposo"
        if AU.db(lv) > silencio_db:
            v = "A" if lv > UMBRAL_ENV[1] else "E" if lv > UMBRAL_ENV[0] else "reposo"
        t0, t1 = i * paso, (i + 1) * paso
        if out and out[-1][2] == v: out[-1][1] = t1
        else: out.append([t0, t1, v])
    return out

def segmentos(fonemas, rms, ref, duracion, paso=AU.PASO, pausa=0.15, silencio_db=-30.0):
    """[(t0, t1, visema)] de 0 a duracion, sin huecos."""
    fonemas = sorted(fonemas, key=lambda f: f["t0"])
    out = []
    def hueco(a, b, izq, der):
        if b - a <= 1e-4: return
        if izq is not None and der is not None and b - a < pausa:      # entre palabras: mitad y mitad
            m = 0.5 * (a + b); out.append([a, m, izq]); out.append([m, b, der]); return
        segs = _envolvente(rms, ref, int(a / paso), int(math.ceil(b / paso)), paso, silencio_db) if rms is not None else []
        if not segs: out.append([a, b, "reposo"]); return
        segs[0][0] = a; segs[-1][1] = b
        out.extend(s for s in segs if s[1] > s[0])
    t = 0.0; prev = None
    for fo in fonemas:
        if fo["t0"] > t: hueco(t, fo["t0"], prev, fo["v"])
        a = max(t, fo["t0"])
        if fo["t1"] > a: out.append([a, fo["t1"], fo["v"]])
        t = max(t, fo["t1"]); prev = fo["v"]
    hueco(t, duracion, None, None)
    # une los consecutivos iguales
    unidos = []
    for s in out:
        if unidos and unidos[-1][2] == s[2] and abs(unidos[-1][1] - s[0]) < 1e-6: unidos[-1][1] = s[1]
        else: unidos.append(list(s))
    return [(round(a, 4), round(b, 4), v) for a, b, v in unidos]

def pista(segs, fps, f_inicio=1, duracion=None, en_dos=True, paridad="impar", anticipacion=0.04, minimo=2,
          retoques=None, min_cierre=0.03):
    """[[fotograma, visema]] con una muestra cada 1 o 2 fotogramas. El fotograma f_inicio muestra el segundo 0 del
    audio. La ultima muestra es reposo. retoques: {fotograma relativo (str o int): visema}."""
    paso = 2 if en_dos else 1
    duracion = duracion if duracion is not None else (segs[-1][1] if segs else 0.0)
    f0 = int(f_inicio)
    if en_dos:
        quiere = 1 if paridad == "impar" else 0
        if f0 % 2 != quiere: f0 -= 1
    f_fin = int(f_inicio) + int(math.ceil(duracion * fps))
    muestras = list(range(f0, f_fin + paso, paso))
    def ventana(f):
        ta = (f - f_inicio) / fps + anticipacion; return ta, ta + paso / fps
    out = []
    for f in muestras:
        ta, tb = ventana(f); cov = defaultdict(float)
        for s0, s1, v in segs:
            if s1 <= ta: continue
            if s0 >= tb: break
            cov[v] += (min(s1, tb) - max(s0, ta)) * PRIORIDAD.get(v, 0.8)
        out.append([f, max(cov, key=cov.get) if cov else "reposo"])
    # cada cierre m/b/p de min_cierre o mas aparece al menos en una muestra (la de mas solape)
    for s0, s1, v in segs:
        if v != "MBP" or s1 - s0 < min_cierre: continue
        mejor = None; solape_max = 0.0
        for k, (f, vv) in enumerate(out):
            ta, tb = ventana(f); sol = min(s1, tb) - max(s0, ta)
            if vv == "MBP" and sol > 0: mejor = None; solape_max = -1; break
            if sol > solape_max: solape_max = sol; mejor = k
        if mejor is not None: out[mejor][1] = "MBP"
    # duracion minima (en fotogramas) de cada boca, salvo los cierres
    if minimo > paso:
        k = 0
        while k < len(out):
            j = k
            while j + 1 < len(out) and out[j + 1][1] == out[k][1]: j += 1
            if (j - k + 1) * paso < minimo and out[k][1] != "MBP" and k > 0:
                for q in range(k, j + 1): out[q][1] = out[k - 1][1]
            k = j + 1
    for rel, v in (retoques or {}).items():
        f = int(f_inicio) + int(rel)
        for m in out:
            if m[0] <= f < m[0] + paso: m[1] = v
    if out: out[-1][1] = "reposo"
    return out

def cambios(pista_):
    """Solo las muestras donde cambia la boca (la primera siempre)."""
    out = []
    for f, v in pista_:
        if not out or out[-1][1] != v: out.append([f, v])
    return out

def volumen_en_pista(pista_, volumen, fps, f_inicio=1, en_dos=True, anticipacion=0.04):
    """Muestrea {fotograma: intensidad} en [0.45, 1.40] a partir de datos['volumen'] ({paso, valores}).
    < 0.70 = voz baja/susurro, ~0.85-1.0 = habla normal, > 1.05 = voz fuerte / grito (abre mas la boca)."""
    if not volumen or not volumen.get("valores"): return {}
    vals = volumen["valores"]; paso_v = float(volumen.get("paso", 0.02))
    paso_f = 2 if en_dos else 1
    out = {}
    for f, _ in pista_:
        ta = (f - f_inicio) / fps + anticipacion
        tb = ta + paso_f / fps
        i0 = max(0, int(ta / paso_v))
        i1 = min(len(vals), max(i0 + 1, int(math.ceil(tb / paso_v))))
        lv = max(vals[i0:i1]) if i0 < i1 else 0.0
        if lv <= 0.30:
            inten = 0.45 + (lv / 0.30) * 0.20          # 0.45 .. 0.65 (susurro / voz baja)
        elif lv <= 0.85:
            inten = 0.65 + ((lv - 0.30) / 0.55) * 0.30 # 0.65 .. 0.95 (habla normal)
        else:
            inten = 0.95 + min(1.0, (lv - 0.85) / 0.45) * 0.45  # 0.95 .. 1.40 (fuerte / grito)
        out[f] = round(inten, 3)
    return out

def indice(v): return VISEMAS.index(v)
