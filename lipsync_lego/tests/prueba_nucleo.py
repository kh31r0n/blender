# Pruebas del nucleo (sin Vosk ni audio real): G2P del espanol, numeros, reglas de visemas y casado con el texto.
#   python3 tests/prueba_nucleo.py         (o: blender -b --factory-startup -P tests/prueba_nucleo.py)
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lipsync_lego"))
import numpy as np
from nucleo import fonetica_es as FE, reconocer as RC, alinear as AL, visemas as VI

fallos = []
def igual(nombre, a, b):
    if a != b: fallos.append(f"{nombre}: {a!r} != {b!r}")

# --- G2P
G2P = {"casa": "k a s a", "cielo": "s j e l o", "zapato": "s a p a t o", "queso": "k e s o", "guerra": "g e rr a",
       "pingüino": "p i n g w i n o", "gente": "x e n t e", "jamón": "x a m o n", "hola": "o l a", "hielo": "y e l o",
       "chico": "ch i k o", "llave": "y a b e", "vaca": "b a k a", "examen": "e k s a m e n", "rosa": "rr o s a",
       "honra": "o n rr a", "pero": "p e r o", "perro": "p e rr o", "rey": "rr e j", "y": "i", "ahí": "a i",
       "ciudad": "s j u d a d", "reír": "rr e i r", "huevo": "w e b o", "niño": "n i ñ o", "fuego": "f w e g o"}
for p, esperado in G2P.items(): igual(f"G2P {p}", " ".join(FE.fonemas(p)), esperado)
# --- numeros y normalizacion
igual("99", FE.numero_a_letras(99), "noventa y nueve")
igual("100", FE.numero_a_letras(100), "cien")
igual("101", FE.numero_a_letras(101), "ciento uno")
igual("2026", FE.numero_a_letras(2026), "dos mil veintiseis")
igual("21000", FE.numero_a_letras(21000), "veintiun mil")
igual("1000000", FE.numero_a_letras(1000000), "un millon")
igual("normalizar", FE.normalizar("¡Hola, 3 ovejas! 50%"), ["hola", "tres", "ovejas", "cincuenta", "por", "ciento"])
igual("miles", FE.normalizar("1.500 ovejas"), ["mil", "quinientos", "ovejas"])
# --- visemas de fonemas
igual("visemas", [FE.visema(f) for w in FE.normalizar("mamá fofa") for f in FE.fonemas(w)],
      ["MBP", "A", "MBP", "A", "FV", "O", "FV", "A"])
# --- casado con el texto: una palabra no reconocida se interpola en su hueco
texto = ["ya", "estás", "a", "salvo"]
rec = [dict(palabra="ya", t0=0.10, t1=0.30), dict(palabra="estás", t0=0.32, t1=0.70), dict(palabra="salvo", t0=0.85, t1=1.30)]
cas = RC.casar(texto, rec, [(0.1, 1.3)], 1.5)
igual("casar origen", [w["origen"] for w in cas], ["vosk", "vosk", "interpolada", "vosk"])
igual("casar hueco", (cas[2]["t0"], cas[2]["t1"]), (0.70, 0.85))
# sin reconocimiento: reparto por silabas en el tiempo con voz
rep = RC.repartir_en_tramos(["casa", "a"], [(0.0, 0.6)], 1.0)
igual("repartir", [(w["t0"], w["t1"]) for w in rep], [(0.0, 0.4), (0.4, 0.6)])
# --- grupos de consonantes limitados
fon = AL.fonemas_en_tiempo([dict(texto="campo", t0=0.0, t1=0.6)])
mp = sum(f["t1"] - f["t0"] for f in fon if f["f"] in ("m", "p"))
igual("grupo mp <= 0.11", mp <= AL.MAX_CONSONANTE + 1e-6, True)
# --- pista: cierres m/b/p siempre visibles, ultima muestra en reposo, solo impares en dos
segs = [(0.0, 0.2, "A"), (0.2, 0.235, "MBP"), (0.235, 0.5, "A"), (0.5, 0.7, "reposo")]
p = VI.pista(segs, 24, 1, 0.7)
igual("cierre visible", any(v == "MBP" for _, v in p), True)
igual("impares", all(f % 2 == 1 for f, _ in p), True)
igual("final reposo", p[-1][1], "reposo")
p2 = VI.pista(segs, 24, 10, 0.7)                     # inicio par: la primera muestra es la impar anterior
igual("paridad inicio par", p2[0][0], 9)
p3 = VI.pista(segs, 24, 1, 0.7, retoques={"4": "O"})
igual("retoque", dict(p3)[5], "O")
# --- segmentos: hueco corto entre palabras sin reposo; hueco largo en silencio, reposo
fons = [dict(f="a", v="A", t0=0.0, t1=0.3), dict(f="o", v="O", t0=0.38, t1=0.6), dict(f="e", v="E", t0=1.2, t1=1.4)]
rms = np.zeros(200, np.float32)
s = VI.segmentos(fons, rms, 1.0, 1.6)
vs = [v for _, _, v in s]
igual("hueco corto", "reposo" in vs[:2], False)
igual("hueco largo", vs[2], "reposo")
print("FALLOS:" if fallos else "TODO BIEN", len(fallos))
for f in fallos: print("  " + f)
sys.exit(1 if fallos else 0)
