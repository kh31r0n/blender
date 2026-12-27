# RECONOCIMIENTO con Vosk (offline) y casado con el texto conocido.
# - Sin texto: reconocimiento libre; las palabras salen con sus tiempos.
# - Con texto: gramatica limitada a las palabras del texto que estan en el vocabulario del modelo (+ [unk]); lo
#   reconocido se casa con el texto (difflib) y las palabras sin tiempo se reparten en los huecos por silabas.
import difflib, json, os
from . import fonetica_es as FE
from . import audio as AU

_MODELOS = {}

def vosk_disponible():
    try:
        import vosk  # noqa: F401
        return True
    except Exception:
        return False

def cargar_modelo(ruta):
    import vosk
    ruta = os.path.abspath(os.path.expanduser(ruta))
    if ruta not in _MODELOS:
        if not os.path.isdir(os.path.join(ruta, "am")): raise FileNotFoundError(f"no hay un modelo de Vosk en {ruta}")
        vosk.SetLogLevel(-1)
        _MODELOS[ruta] = vosk.Model(ruta)
    return _MODELOS[ruta]

def _en_vocabulario(modelo, palabra):
    """La forma de la palabra que conoce el modelo (con o sin tildes), o None."""
    for forma in (palabra, FE.sin_tildes(palabra)):
        if modelo.vosk_model_find_word(forma) >= 0: return forma
    return None

def reconocer(m, rate, modelo, vocabulario=None):
    """[{palabra, t0, t1, conf}] con Vosk. vocabulario: lista de palabras para limitar la gramatica."""
    import vosk
    if vocabulario:
        conocidas = sorted({f for f in (_en_vocabulario(modelo, p) for p in vocabulario) if f})
        rec = vosk.KaldiRecognizer(modelo, rate, json.dumps(conocidas + ["[unk]"], ensure_ascii=False))
    else:
        rec = vosk.KaldiRecognizer(modelo, rate)
    rec.SetWords(True)
    pcm = AU.a_pcm16(m); res = []
    for k in range(0, len(pcm), 8000):
        if rec.AcceptWaveform(pcm[k:k + 8000]): res.append(json.loads(rec.Result()))
    res.append(json.loads(rec.FinalResult()))
    out = []
    for r in res:
        for w in r.get("result", []):
            if w["word"] == "[unk]": continue
            out.append(dict(palabra=w["word"], t0=round(float(w["start"]), 3), t1=round(float(w["end"]), 3),
                            conf=round(float(w.get("conf", 1.0)), 3)))
    return out

def fuera_de_vocabulario(modelo, palabras):
    return sorted({p for p in palabras if not _en_vocabulario(modelo, p)})

# ------------------------------------------------------------------ casado con el texto
def _sil(p): return FE.silabas(FE.fonemas(p))

def _repartir(palabras, t0, t1):
    """Reparte [t0, t1] entre las palabras en proporcion a sus silabas."""
    pesos = [_sil(p) for p in palabras]; tot = float(sum(pesos)) or 1.0; t = t0; out = []
    for p, w in zip(palabras, pesos):
        d = (t1 - t0) * w / tot; out.append((round(t, 3), round(t + d, 3))); t += d
    return out

def repartir_en_tramos(palabras, tramos, duracion):
    """Sin reconocimiento: las palabras, en orden, sobre el tiempo con voz (tramos), por silabas."""
    if not tramos: tramos = [(0.0, duracion)]
    total = sum(b - a for a, b in tramos) or 1.0
    pesos = [_sil(p) for p in palabras]; tot = float(sum(pesos)) or 1.0
    def t_de(x):                                            # x: segundos de voz acumulada -> tiempo real
        for a, b in tramos:
            if x <= b - a + 1e-9: return a + x
            x -= b - a
        return tramos[-1][1]
    out = []; acum = 0.0
    for p, w in zip(palabras, pesos):
        d = total * w / tot
        a, b = t_de(acum), t_de(acum + d)
        if b < a: b = a
        out.append(dict(texto=p, t0=round(a, 3), t1=round(b, 3), origen="repartida")); acum += d
    return out

MIN_S_POR_SILABA = 0.07

def casar(texto, reconocidas, tramos, duracion):
    """[{texto, t0, t1, origen}] para cada palabra del texto (origen: vosk, vosk~, repartida, interpolada)."""
    if not reconocidas: return repartir_en_tramos(texto, tramos, duracion)
    a = [FE.sin_tildes(p) for p in texto]; b = [FE.sin_tildes(r["palabra"]) for r in reconocidas]
    res = [None] * len(texto)
    for op, i0, i1, j0, j1 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if op == "equal":
            for k in range(i1 - i0):
                r = reconocidas[j0 + k]; res[i0 + k] = dict(texto=texto[i0 + k], t0=r["t0"], t1=r["t1"], origen="vosk")
        elif op == "replace":
            if i1 - i0 == j1 - j0:
                for k in range(i1 - i0):
                    r = reconocidas[j0 + k]; res[i0 + k] = dict(texto=texto[i0 + k], t0=r["t0"], t1=r["t1"], origen="vosk~")
            else:
                for k, (t0, t1) in enumerate(_repartir(texto[i0:i1], reconocidas[j0]["t0"], reconocidas[j1 - 1]["t1"])):
                    res[i0 + k] = dict(texto=texto[i0 + k], t0=t0, t1=t1, origen="repartida")
    # grupos sin tiempo: en el hueco entre vecinos (o hasta el principio/fin de la voz)
    voz0 = tramos[0][0] if tramos else 0.0; voz1 = tramos[-1][1] if tramos else duracion
    i = 0
    while i < len(res):
        if res[i] is not None: i += 1; continue
        j = i
        while j < len(res) and res[j] is None: j += 1
        izq = i - 1 if i > 0 else None; der = j if j < len(res) else None
        t0 = res[izq]["t1"] if izq is not None else min(voz0, res[der]["t0"] if der is not None else voz0)
        t1 = res[der]["t0"] if der is not None else max(voz1, t0)
        grupo = texto[i:j]; necesario = sum(_sil(p) for p in grupo) * MIN_S_POR_SILABA
        if t1 - t0 < necesario * 0.5:                        # no caben: se reparte con las vecinas
            a0 = izq if izq is not None else i; a1 = der if der is not None else j - 1
            t0 = res[a0]["t0"] if izq is not None else t0; t1 = res[a1]["t1"] if der is not None else max(t1, t0 + necesario)
            for k, (x0, x1) in zip(range(a0, a1 + 1), _repartir(texto[a0:a1 + 1], t0, t1)):
                org = res[k]["origen"] if res[k] else "interpolada"
                res[k] = dict(texto=texto[k], t0=x0, t1=x1, origen=org if org == "interpolada" else "repartida")
        else:
            for k, (x0, x1) in zip(range(i, j), _repartir(grupo, t0, t1)):
                res[k] = dict(texto=texto[k], t0=x0, t1=x1, origen="interpolada")
        i = j
    return res
