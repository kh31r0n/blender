# FONEMAS EN EL TIEMPO: reparte los fonemas de cada palabra dentro de su intervalo (por pesos) y lleva los cierres
# de labios (m, b, p) al minimo de energia cercano, que es donde de verdad se cierran.
import numpy as np
from . import fonetica_es as FE

MAX_CONSONANTE = 0.11            # s: lo que sobre en una consonante (o grupo de igual visema) pasa a las vocales

def recortar_silencios(palabras, rms, ref, paso, silencio_db=-30.0, minimo=0.6):
    """Vosk a veces alarga una palabra dentro del silencio que la sigue (o la precede): recorta esos bordes mudos,
    sin dejar la palabra por debajo de 'minimo' de su duracion."""
    if rms is None or not len(rms): return palabras
    mudo = lambda t: 20 * np.log10(max(float(rms[min(len(rms) - 1, max(0, int(t / paso)))]) / ref, 1e-9)) < silencio_db
    for w in palabras:
        t0, t1 = float(w["t0"]), float(w["t1"]); lim = (t1 - t0) * (1 - minimo)
        a, b = t0, t1
        while b - paso > t0 and t1 - (b - paso) <= lim and mudo(b - paso): b -= paso
        while a + paso < b and (a + paso) - t0 <= lim and mudo(a): a += paso
        w["t0"], w["t1"] = round(a, 3), round(b, 3)
    return palabras

def fonemas_en_tiempo(palabras):
    """palabras [{texto, t0, t1}] -> [{f, v, t0, t1, palabra}]"""
    out = []
    for i, w in enumerate(palabras):
        fons = FE.fonemas(w["texto"])
        if not fons: continue
        pesos = [FE.peso(f) for f in fons]; tot = float(sum(pesos))
        d = max(0.0, float(w["t1"]) - float(w["t0"]))
        dur = [d * p / tot for p in pesos]
        # grupos de consonantes del mismo visema (m+p, n+t...) como mucho MAX_CONSONANTE; el resto, a las vocales
        vocales = [k for k, f in enumerate(fons) if f in FE.VOCALES_F]
        k = 0
        while k < len(fons) and vocales:
            j = k
            while j + 1 < len(fons) and fons[j + 1] not in FE.VOCALES_F and FE.visema(fons[j + 1]) == FE.visema(fons[k]) \
                    and fons[k] not in FE.VOCALES_F: j += 1
            if fons[k] not in FE.VOCALES_F:
                g = sum(dur[k:j + 1])
                if g > MAX_CONSONANTE:
                    sobra = g - MAX_CONSONANTE
                    for q in range(k, j + 1): dur[q] *= MAX_CONSONANTE / g
                    tv = sum(dur[q] for q in vocales)
                    for q in vocales: dur[q] += sobra * dur[q] / tv
            k = j + 1
        t = float(w["t0"])
        for f, dd in zip(fons, dur):
            out.append(dict(f=f, v=FE.visema(f), t0=t, t1=t + dd, palabra=i)); t += dd
    return out

def ajustar_cierres(fonemas, rms, paso, radio=0.04):
    """Centra cada m/b/p en el minimo de energia a +-radio, sin pasar el centro de sus vecinos."""
    if rms is None or not len(rms): return fonemas
    for k, fo in enumerate(fonemas):
        if fo["v"] != "MBP": continue
        c = 0.5 * (fo["t0"] + fo["t1"]); d = fo["t1"] - fo["t0"]
        lo = c - radio; hi = c + radio
        if k > 0: lo = max(lo, 0.5 * (fonemas[k - 1]["t0"] + fonemas[k - 1]["t1"]) + d / 2)
        if k + 1 < len(fonemas): hi = min(hi, 0.5 * (fonemas[k + 1]["t0"] + fonemas[k + 1]["t1"]) - d / 2)
        i0, i1 = max(0, int(lo / paso)), min(len(rms), int(hi / paso) + 1)
        if i1 - i0 < 2: continue
        nc = (i0 + int(np.argmin(rms[i0:i1])) + 0.5) * paso
        nc = min(max(nc, lo), hi); s = nc - c
        if abs(s) < 1e-4: continue
        a0, a1 = fo["t0"], fo["t1"]
        fo["t0"] += s; fo["t1"] += s
        if k > 0 and abs(fonemas[k - 1]["t1"] - a0) < 1e-6: fonemas[k - 1]["t1"] = fo["t0"]
        if k + 1 < len(fonemas) and abs(fonemas[k + 1]["t0"] - a1) < 1e-6: fonemas[k + 1]["t0"] = fo["t1"]
    for fo in fonemas: fo["t0"] = round(fo["t0"], 4); fo["t1"] = round(fo["t1"], 4)
    return fonemas
