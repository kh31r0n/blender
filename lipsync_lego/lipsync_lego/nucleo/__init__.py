# NUCLEO de LipSync & Expresiones: audio pregrabado (+ texto opcional) -> palabras, fonemas y visemas en el tiempo,
# mas catalogo canonico de 31 expresiones faciales y rasgos independientes (catalogo.py).
# Sin bpy: lo usan la extension, su comando de linea, cuentos y el agente de comic.
import json, os
from . import audio as AU, fonetica_es as FE, reconocer as RC, alinear as AL, visemas as VI, catalogo as CAT
from .fonetica_es import VISEMAS

VERSION = 1
PROGRAMA = "lipsync_lego 0.3.1"
AJUSTES = dict(pausa=0.15, silencio_db=-30.0, radio_cierre=0.04)

def analizar(ruta_audio, texto=None, modelo=None, log=print, **ajustes):
    """Analiza el audio. modelo: carpeta del modelo de Vosk (None o ausente: sin reconocimiento)."""
    aj = dict(AJUSTES, **{k: v for k, v in ajustes.items() if v is not None})
    m, rate = AU.leer(ruta_audio); dur = len(m) / rate
    rms, ref = AU.energia(m, rate)
    tramos = AU.tramos_voz(rms)
    palabras_txt = FE.normalizar(texto) if texto else []
    hay_vosk = bool(modelo) and RC.vosk_disponible() and os.path.isdir(os.path.expanduser(str(modelo)))
    oov = []; reconocidas = []
    if hay_vosk:
        mod = RC.cargar_modelo(modelo)
        reconocidas = RC.reconocer(m, rate, mod, palabras_txt or None)
        oov = RC.fuera_de_vocabulario(mod, palabras_txt) if palabras_txt else []
    elif modelo and log:
        log(f"lipsync: sin Vosk o sin modelo en {modelo}: " + ("reparto del texto" if palabras_txt else "envolvente"))
    if palabras_txt:
        palabras = RC.casar(palabras_txt, reconocidas, tramos, dur)
        fuente = "vosk+texto" if hay_vosk else "texto"
    elif reconocidas:
        palabras = [dict(texto=r["palabra"], t0=r["t0"], t1=r["t1"], origen="vosk") for r in reconocidas]
        fuente = "vosk"
    else:
        palabras = []; fuente = "envolvente"
    palabras = AL.recortar_silencios(palabras, rms, ref, AU.PASO, aj["silencio_db"])
    fonemas = AL.ajustar_cierres(AL.fonemas_en_tiempo(palabras), rms, AU.PASO, aj["radio_cierre"])
    segs = VI.segmentos(fonemas, rms, ref, dur, AU.PASO, aj["pausa"], aj["silencio_db"])
    vol_vals = [round(min(1.5, float(rms[i:i + 2].max()) / ref), 3) for i in range(0, len(rms), 2)]
    return dict(version=VERSION, programa=PROGRAMA,
                audio=dict(ruta=os.path.abspath(os.path.expanduser(ruta_audio)), huella=AU.huella(ruta_audio), duracion=round(dur, 3)),
                texto=texto or "", transcripcion=" ".join(r["palabra"] for r in reconocidas), fuente=fuente, oov=oov,
                palabras=palabras, fonemas=fonemas, segmentos=[list(s) for s in segs],
                volumen=dict(paso=round(AU.PASO * 2, 4), valores=vol_vals), ajustes=aj, retoques={})

def pista(datos, fps=24, f_inicio=1, en_dos=True, paridad="impar", anticipacion=0.04, minimo=2, retoques=None):
    """Una boca por muestra: [[fotograma, visema]]."""
    r = dict(datos.get("retoques") or {}); r.update(retoques or {})
    return VI.pista([tuple(s) for s in datos["segmentos"]], fps, f_inicio, datos["audio"]["duracion"], en_dos, paridad,
                    anticipacion, minimo, r)

def palabra_en(datos, fps, f_inicio, f):
    """Palabra que suena en el fotograma f (o '')."""
    t = (f - f_inicio) / fps
    for w in datos.get("palabras", []):
        if w["t0"] <= t < w["t1"]: return w["texto"]
    return ""

def guardar(datos, ruta):
    os.makedirs(os.path.dirname(os.path.abspath(ruta)) or ".", exist_ok=True)
    with open(ruta, "w", encoding="utf-8") as f: json.dump(datos, f, ensure_ascii=False, indent=1)
    return ruta

def cargar(ruta):
    with open(ruta, encoding="utf-8") as f: d = json.load(f)
    if d.get("version") != VERSION: raise ValueError(f"{ruta}: version {d.get('version')} de lipsync.json no soportada")
    return d
