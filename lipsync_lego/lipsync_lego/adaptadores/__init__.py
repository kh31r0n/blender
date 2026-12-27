# ADAPTADORES: como se ponen visemas y expresiones faciales completas en cada tipo de personaje.
# Todos reciben la pista [[fotograma, visema]] y los tramos de emocion/expresion, y escriben claves solo en [f0, f1].
import json, os
from ..nucleo import catalogo as CAT

ASSETS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets")
VISEMAS = list(CAT.VISEMAS)

def atlas(ruta=None):
    """(ruta del PNG, meta) del atlas de visemas (por defecto, el de la extension)."""
    ruta = ruta or os.path.join(ASSETS, "visemas.png")
    with open(os.path.splitext(ruta)[0] + ".json", encoding="utf-8") as f: meta = json.load(f)
    return ruta, meta

def atlas_caras(carpeta=None):
    """(carpeta, meta) de las capas de cara completa (cejas.png, ojos.png, bocas.png, extras.png, caras.json)."""
    carpeta = carpeta or ASSETS
    with open(os.path.join(carpeta, "caras.json"), encoding="utf-8") as f: meta = json.load(f)
    return carpeta, meta

def emocion_en(emociones, f, defecto="neutral"):
    e = defecto
    for item in sorted(emociones or [], key=lambda x: x[0]):
        f0, nombre = item[0], item[1]
        if f0 <= f: e = nombre
        else: break
    return e

def fila_visema_de(expresion, meta_visemas):
    """Indice de fila en visemas.png para cualquier expresion de las 31 o familia directa."""
    filas = meta_visemas["emociones"]
    if expresion in filas: return filas.index(expresion)
    fam = (meta_visemas.get("mapa_expresiones") or {}).get(expresion) or CAT.resolver(expresion)["familia_visema"]
    return filas.index(fam) if fam in filas else 0

def evaluar_actuacion(f0, f1, tramos=None, defecto="neutral", fps=24.0, en_dos=True, paridad="impar",
                      parpadeo=True, mirada_auto=False, semilla=7, overrides=None):
    """Evalua fotograma a fotograma los rasgos faciales resueltos [(f, dict_rasgos)] en [f0, f1].
    tramos: lista opcional de (fotograma, expresion_str | dict_con_rasgos).
    overrides: dict opcional {ceja_izq, ceja_der, ojo_izq, ojo_der, boca, extra, mirada_x, mirada_y, apertura}.
    """
    ov_global = dict(overrides or {})
    quiere = 1 if paridad == "impar" else 0
    paso = 2 if en_dos else 1
    fi = f0 if (not en_dos or f0 % 2 == quiere) else f0 + 1
    if fi > f1: fi = f0
    frames = list(range(fi, f1 + 1, paso)) or [f0]

    parpadeos = set(CAT.generar_parpadeos(f0, f1, fps=fps, en_dos=en_dos, paridad=paridad, semilla=semilla)) if parpadeo else set()
    sacadas = CAT.generar_mirada_viva(f0, f1, fps=fps, base_x=0.0, base_y=0.0, en_dos=en_dos, paridad=paridad, semilla=semilla + 13) if mirada_auto else []

    tramos_ord = sorted(tramos or [], key=lambda x: x[0])
    out = []
    for f in frames:
        actual = defecto
        ov_tramo = {}
        for tf, dato in tramos_ord:
            if tf <= f:
                if isinstance(dato, dict):
                    actual = dato.get("expresion", dato.get("emocion", actual))
                    ov_tramo = dato
                else:
                    actual = str(dato); ov_tramo = {}
            else:
                break
        comb = dict(ov_tramo); comb.update({k: v for k, v in ov_global.items() if v is not None})
        r = CAT.resolver(
            expresion=actual,
            apertura=comb.get("apertura", 0),
            parpadeo=(f in parpadeos) or bool(comb.get("parpadeo", False)),
            ceja_izq=comb.get("ceja_izq"),
            ceja_der=comb.get("ceja_der"),
            ojo_izq=comb.get("ojo_izq"),
            ojo_der=comb.get("ojo_der"),
            boca=comb.get("boca"),
            extra=comb.get("extra"),
            mirada_x=comb.get("mirada_x"),
            mirada_y=comb.get("mirada_y"),
        )
        if sacadas and comb.get("mirada_x") is None and comb.get("mirada_y") is None:
            dx, dy = 0.0, 0.0
            for sf, sx, sy in sacadas:
                if sf <= f: dx, dy = sx, sy
                else: break
            r["mirada_x"] = max(-1.0, min(1.0, r["mirada_x"] + dx))
            r["mirada_y"] = max(-1.0, min(1.0, r["mirada_y"] + dy))
        out.append((f, r))
    return out

class Adaptador:
    id = ""
    etiqueta = ""
    usa_emocion = False
    usa_expresion = False

    def __init__(self, ob, ajustes=None):
        self.ob = ob; self.aj = dict(ajustes or {})

    @classmethod
    def detectar(cls, ob): return False

    def preparar(self): return {}

    def aplicar(self, pista, emociones, f0, f1): raise NotImplementedError

    def quitar(self, f0, f1): raise NotImplementedError

    def poner_expresion(self, rasgos, fotograma=None):
        """Aplica un estado facial puntual (y opcionalmente inserta clave CONSTANT en fotograma)."""
        raise NotImplementedError(f"{self.id}: no soporta expresiones faciales completas")

    def aplicar_actuacion(self, muestras, f0, f1, tocar_boca=True):
        """Escribe una secuencia [(f, rasgos)] en [f0, f1]."""
        raise NotImplementedError(f"{self.id}: no soporta pista de actuacion facial")

    def quitar_actuacion(self, f0=None, f1=None, tocar_boca=True):
        pass

    def info(self): return {}

from . import anime, minifig_ldraw, mecabricks, kontari, shape_keys, imagen, objetos, propiedad   # noqa: E402

ORDEN = [
    anime.Anime,
    kontari.Kontari,
    minifig_ldraw.MinifigLDraw,
    mecabricks.Mecabricks,
    propiedad.Propiedad,
    shape_keys.ShapeKeys,
    imagen.Imagen,
    objetos.Objetos,
]
POR_ID = {a.id: a for a in ORDEN}

def detectar(ob):
    """El primer adaptador que reconoce el objeto (o None)."""
    for a in ORDEN:
        try:
            if a.detectar(ob): return a.id
        except Exception:
            continue
    return None

def crear(id_, ob, ajustes=None):
    return POR_ID[id_](ob, ajustes)
