# FONETICA DEL ESPANOL LATINO para lipsync: texto -> palabras normalizadas -> fonemas -> visemas.
# Sin dependencias (ni bpy ni numpy). Seseo (c/z/s = s) y yeismo (ll = y).
#
# Fonemas (simbolos propios, uno por elemento de la lista):
#   vocales a e i o u · semivocales j w · oclusivas p b t d k g · nasales m n ñ · laterales/vibrantes l r rr
#   fricativas f s x y (= ʝ) · africada ch
import re, unicodedata

VISEMAS = ["reposo", "MBP", "FV", "A", "E", "I", "O", "U", "L", "C"]

FONEMA_VISEMA = {
    "a": "A", "e": "E", "i": "I", "j": "I", "o": "O", "u": "U", "w": "U",
    "p": "MBP", "b": "MBP", "m": "MBP",
    "f": "FV",
    "t": "L", "d": "L", "n": "L", "ñ": "L", "l": "L", "r": "L", "rr": "L",
    "s": "C", "k": "C", "g": "C", "x": "C", "y": "C", "ch": "C",
}
VOCALES_F = {"a", "e", "i", "o", "u"}

# duracion relativa de cada fonema dentro de su palabra
PESO = {"a": 1.0, "e": 1.0, "i": 0.9, "o": 1.0, "u": 0.9, "j": 0.5, "w": 0.5,
        "p": 0.6, "t": 0.6, "k": 0.6, "b": 0.55, "d": 0.5, "g": 0.55,
        "m": 0.7, "n": 0.65, "ñ": 0.75, "l": 0.6, "r": 0.45, "rr": 0.8,
        "f": 0.85, "s": 0.85, "x": 0.85, "y": 0.75, "ch": 0.9}

# ------------------------------------------------------------------ numeros
_UNI = ["cero", "uno", "dos", "tres", "cuatro", "cinco", "seis", "siete", "ocho", "nueve", "diez", "once", "doce",
        "trece", "catorce", "quince", "dieciseis", "diecisiete", "dieciocho", "diecinueve", "veinte", "veintiuno",
        "veintidos", "veintitres", "veinticuatro", "veinticinco", "veintiseis", "veintisiete", "veintiocho", "veintinueve"]
_DEC = {30: "treinta", 40: "cuarenta", 50: "cincuenta", 60: "sesenta", 70: "setenta", 80: "ochenta", 90: "noventa"}
_CEN = {100: "ciento", 200: "doscientos", 300: "trescientos", 400: "cuatrocientos", 500: "quinientos",
        600: "seiscientos", 700: "setecientos", 800: "ochocientos", 900: "novecientos"}

def _menor_mil(n):
    if n < 30: return _UNI[n]
    if n < 100:
        d, u = divmod(n, 10)
        return _DEC[d * 10] + ("" if u == 0 else " y " + _UNI[u])
    if n == 100: return "cien"
    c, r = divmod(n, 100)
    return _CEN[c * 100] + ("" if r == 0 else " " + _menor_mil(r))

def numero_a_letras(n):
    """Entero (0 a 999 999 999 999) en palabras, en espanol."""
    n = int(n)
    if n < 0: return "menos " + numero_a_letras(-n)
    if n < 1000: return _menor_mil(n)
    if n < 1_000_000:
        m, r = divmod(n, 1000)
        txt = "mil" if m == 1 else _menor_mil(m).replace("uno", "un") if m % 10 == 1 and m % 100 != 11 else _menor_mil(m)
        if m != 1: txt += " mil"
        return txt + ("" if r == 0 else " " + _menor_mil(r))
    mm, r = divmod(n, 1_000_000)
    txt = "un millon" if mm == 1 else numero_a_letras(mm).replace("uno", "un") + " millones"
    return txt + ("" if r == 0 else " " + numero_a_letras(r))

def _numeros(texto):
    texto = re.sub(r"(\d+)\s*%", lambda m: m.group(1) + " por ciento", texto)
    texto = re.sub(r"(\d+)[.,](\d+)", lambda m: numero_a_letras(m.group(1)) + " coma " +
                   " ".join(numero_a_letras(c) for c in m.group(2)) if len(m.group(2)) != 3 else m.group(1) + m.group(2), texto)
    return re.sub(r"\d+", lambda m: " " + numero_a_letras(m.group(0)) + " ", texto)

# ------------------------------------------------------------------ normalizacion
_SIGNOS = {"&": " y ", "+": " mas ", "=": " igual ", "@": " arroba "}

def normalizar(texto):
    """Texto libre -> lista de palabras en minusculas, con tildes y dieresis conservadas (cuentan para el G2P)."""
    t = texto.lower()
    for k, v in _SIGNOS.items(): t = t.replace(k, v)
    t = _numeros(t)
    t = unicodedata.normalize("NFC", t)
    t = re.sub(r"[^a-záéíóúüñ' -]+", " ", t)
    return [p.strip("'-") for p in re.split(r"[\s-]+", t) if p.strip("'-")]

def sin_tildes(p):
    """Para comparar con el reconocedor (que da palabras sin tildes en algunos modelos)."""
    return "".join(c for c in unicodedata.normalize("NFD", p) if unicodedata.category(c) != "Mn" or c == "̃").replace("ñ", "ñ")

# ------------------------------------------------------------------ G2P
_TILDE = {"á": "a", "é": "e", "í": "i", "ó": "o", "ú": "u", "ü": "u"}
_V = set("aeiouáéíóúü")

def fonemas(palabra):
    """Palabra normalizada -> lista de fonemas (espanol latino)."""
    p = palabra.lower(); out = []; i = 0; n = len(p)
    acento = []                                    # True si la vocal lleva tilde (para las semivocales)
    def es_v(k): return 0 <= k < n and p[k] in _V
    while i < n:
        c = p[i]; s = p[i + 1] if i + 1 < n else ""; s2 = p[i + 2] if i + 2 < n else ""
        if c == "c" and s == "h": out.append("ch"); i += 2; continue
        if c == "l" and s == "l": out.append("y"); i += 2; continue
        if c == "r" and s == "r": out.append("rr"); i += 2; continue
        if c == "q":
            out.append("k"); i += 2 if s == "u" else 1; continue
        if c == "g" and s == "u" and s2 in "eéií": out.append("g"); i += 2; continue
        if c == "g" and s == "ü": out.append("g"); out.append("w"); i += 2; continue
        if c == "g": out.append("x" if s in "eéií" else "g"); i += 1; continue
        if c == "c": out.append("s" if s in "eéií" else "k"); i += 1; continue
        if c in "zs": out.append("s"); i += 1; continue
        if c == "h" and s == "i" and s2 in "aeoáéó": out.append("y"); i += 2; continue      # hielo, hierba
        if c == "h": i += 1; continue
        if c == "j": out.append("x"); i += 1; continue
        if c == "v": out.append("b"); i += 1; continue
        if c == "w": out.append("w"); i += 1; continue
        if c == "x":
            if i == 0: out.append("s")
            else: out += ["k", "s"]
            i += 1; continue
        if c == "y":
            if i == n - 1 or not es_v(i + 1): out.append("i"); acento.append((len(out) - 1, False))
            else: out.append("y")
            i += 1; continue
        if c == "r":
            prev = p[i - 1] if i > 0 else ""
            out.append("rr" if i == 0 or prev in "nls" else "r"); i += 1; continue
        if c in _V:
            out.append(_TILDE.get(c, c)); acento.append((len(out) - 1, c in "áéíóú")); i += 1; continue
        if c in "pbtdkfmnlñ": out.append(c); i += 1; continue
        i += 1                                     # cualquier otra cosa (apostrofo) se ignora
    # semivocales: i/u sin tilde junto a otra vocal (en iu/ui, la primera)
    tilde = dict(acento)
    for k, f in enumerate(out):
        if f not in ("i", "u") or tilde.get(k): continue
        prev = out[k - 1] if k > 0 else ""; sig = out[k + 1] if k + 1 < len(out) else ""
        fuerte = lambda x, kk: x in ("a", "e", "o") or (x in ("i", "u") and tilde.get(kk))
        if fuerte(prev, k - 1) or fuerte(sig, k + 1) or (sig in ("i", "u") and sig != f):
            out[k] = "j" if f == "i" else "w"
    return out

def silabas(fons):
    return max(1, sum(1 for f in fons if f in VOCALES_F))

def visema(fonema): return FONEMA_VISEMA.get(fonema, "C")

def peso(fonema): return PESO.get(fonema, 0.7)
