# SERVICIO: analizar audio, aplicar lipsync y aplicar expresiones/actuacion facial (con o sin audio).
import hashlib, importlib, json, os, sys
import bpy
from . import nucleo as N
from . import adaptadores as AD
from .nucleo import catalogo as CAT

MODELO_DEFECTO = "vosk-model-small-es-0.42"
URL_MODELO = "https://alphacephei.com/vosk/models/vosk-model-small-es-0.42.zip"
PAQUETE = __package__

def carpeta_usuario(sub):
    """Carpeta de datos de la extension (modelos, cache). Sin la extension instalada, la de user_default."""
    try:
        return bpy.utils.extension_path_user(PAQUETE, path=sub, create=True)
    except (ValueError, KeyError, AttributeError):
        d = os.path.join(bpy.utils.user_resource('EXTENSIONS'), ".user", "user_default", "lipsync_lego", sub)
        os.makedirs(d, exist_ok=True); return d

def preferencias():
    try: return bpy.context.preferences.addons[PAQUETE].preferences
    except KeyError: return None

def ruta_modelo(explicita=None):
    for r in (explicita, os.environ.get("LIPSYNC_MODELO"), getattr(preferencias(), "modelo", "")):
        if r: return bpy.path.abspath(r)
    return os.path.join(carpeta_usuario("modelos"), MODELO_DEFECTO)

def _clave_cache(ruta_audio, texto, modelo, ajustes):
    h = hashlib.sha1()
    h.update(N.AU.huella(ruta_audio).encode()); h.update((texto or "").encode()); h.update(str(modelo).encode())
    h.update(json.dumps(ajustes, sort_keys=True).encode()); h.update("lipsync_v1".encode())
    return h.hexdigest()

def analizar(ruta_audio, texto=None, modelo=None, usar_cache=True, log=print, **ajustes):
    ruta_audio = bpy.path.abspath(ruta_audio); modelo = ruta_modelo(modelo)
    cache = os.path.join(carpeta_usuario("cache"), _clave_cache(ruta_audio, texto, modelo, ajustes) + ".json")
    if usar_cache and os.path.exists(cache):
        try: return N.cargar(cache)
        except (ValueError, OSError): pass
    datos = N.analizar(ruta_audio, texto, modelo, log=log, **ajustes)
    N.guardar(datos, cache)
    return datos

# ------------------------------------------------------------------ datos dentro del .blend
def guardar_en_blend(datos, nombre):
    t = bpy.data.texts.get(nombre) or bpy.data.texts.new(nombre)
    t.clear(); t.write(json.dumps(datos, ensure_ascii=False, indent=1)); t.use_fake_user = True
    return t

def leer_de_blend(texto):
    if texto is None: return None
    try: return json.loads(texto.as_string())
    except ValueError: return None

# ------------------------------------------------------------------ aplicar lipsync (con expresion facial integrada)
def _resolver_adaptador(ob, adaptador, ajustes=None):
    aid = AD.detectar(ob) if adaptador in (None, "", "AUTO") else adaptador
    if aid is None: raise ValueError(f"{ob.name}: no sé cómo animar este personaje (elige un adaptador)")
    return aid, AD.crear(aid, ob, ajustes)

def aplicar(ob, datos, f_inicio, fps=None, adaptador="AUTO", emocion="neutral", emociones=None, en_dos=True,
            paridad="impar", anticipacion=0.04, minimo=2, ajustes=None):
    """Escribe las claves de la boca (y opcionalmente ojos/cejas/parpadeo/detalles) para una pista analizada."""
    fps = fps or bpy.context.scene.render.fps / bpy.context.scene.render.fps_base
    aj = dict(ajustes or {})
    aj.setdefault("emocion", emocion)
    aj.setdefault("fps", fps)
    aj.setdefault("en_dos", en_dos)
    aj.setdefault("paridad", paridad)
    aid, ad = _resolver_adaptador(ob, adaptador, aj)
    pista = N.pista(datos, fps, f_inicio, en_dos, paridad, anticipacion, minimo)
    if not pista: return dict(adaptador=aid, claves=0)
    if aj.get("usar_volumen", True) and datos.get("volumen") and "intensidades" not in aj:
        aj["intensidades"] = N.VI.volumen_en_pista(pista, datos["volumen"], fps, f_inicio, en_dos, anticipacion)
    f0, f1 = pista[0][0], pista[-1][0] + (1 if en_dos else 0)
    prep = ad.preparar()
    inf = ad.aplicar(pista, emociones or [], f0, f1) or {}
    inf.update(adaptador=aid, f0=f0, f1=f1, muestras=len(pista), cambios=len(N.VI.cambios(pista)), preparado=prep)
    return inf

def quitar(ob, adaptador, f0=None, f1=None, ajustes=None):
    aid = AD.detectar(ob) if adaptador in (None, "", "AUTO") else adaptador
    if aid: AD.crear(aid, ob, ajustes).quitar(f0, f1)

# ------------------------------------------------------------------ actuacion facial sin audio
def poner_expresion(ob, expresion="neutral", fotograma=None, adaptador="AUTO", overrides=None,
                    tocar_boca=True, ajustes=None):
    """Aplica de inmediato (y con fotograma, fija con clave CONSTANT) una expresion del catalogo + overrides."""
    aid, ad = _resolver_adaptador(ob, adaptador, ajustes)
    if not ad.usa_expresion:
        raise ValueError(f"El adaptador '{aid}' solo controla bocas; usa un personaje anime, Kontari o minifigura LDraw/Mecabricks")
    ov = dict(overrides or {})
    rasgos = CAT.resolver(
        expresion=expresion,
        apertura=ov.get("apertura", 0),
        parpadeo=bool(ov.get("parpadeo", False)),
        ceja_izq=ov.get("ceja_izq"),
        ceja_der=ov.get("ceja_der"),
        ojo_izq=ov.get("ojo_izq"),
        ojo_der=ov.get("ojo_der"),
        boca=ov.get("boca"),
        extra=ov.get("extra"),
        mirada_x=ov.get("mirada_x"),
        mirada_y=ov.get("mirada_y"),
    )
    inf = ad.poner_expresion(rasgos, fotograma=fotograma, tocar_boca=tocar_boca)
    inf.update(adaptador=aid, fotograma=fotograma, rasgos=rasgos)
    return inf

def aplicar_actuacion(ob, f0, f1, tramos=None, defecto="neutral", fps=None, adaptador="AUTO",
                      en_dos=True, paridad="impar", parpadeo=True, mirada_auto=False,
                      tocar_boca=True, overrides=None, ajustes=None):
    """Escribe una linea de tiempo facial completa en [f0, f1] (sin requerir audio)."""
    fps = fps or bpy.context.scene.render.fps / bpy.context.scene.render.fps_base
    aid, ad = _resolver_adaptador(ob, adaptador, ajustes)
    if not ad.usa_expresion:
        raise ValueError(f"El adaptador '{aid}' no soporta pista de actuación facial")
    muestras = AD.evaluar_actuacion(
        f0, f1, tramos=tramos, defecto=defecto, fps=fps, en_dos=en_dos, paridad=paridad,
        parpadeo=parpadeo, mirada_auto=mirada_auto, semilla=abs(hash(ob.name)) % 10000, overrides=overrides,
    )
    prep = ad.preparar()
    inf = ad.aplicar_actuacion(muestras, f0, f1, tocar_boca=tocar_boca) or {}
    inf.update(adaptador=aid, f0=f0, f1=f1, preparado=prep)
    return inf

def quitar_actuacion(ob, adaptador="AUTO", f0=None, f1=None, tocar_boca=True, ajustes=None):
    aid = AD.detectar(ob) if adaptador in (None, "", "AUTO") else adaptador
    if aid:
        ad = AD.crear(aid, ob, ajustes)
        if ad.usa_expresion: ad.quitar_actuacion(f0, f1, tocar_boca=tocar_boca)

# ------------------------------------------------------------------ puente a Cuentos Kontari
def crear_personaje_kontari(quien, estilo="anime", pose="quieto", nombre=None, preparar_escena=False):
    """Importa cuentos/rostro_catalogo.py y construye un actor Kontari animable en la escena actual."""
    cands = [
        os.environ.get("KONTARI_CUENTOS_DIR"),
        os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "cuentos")),
        os.path.expanduser("~/blender/cuentos"),
    ]
    carpeta = next((c for c in cands if c and os.path.isfile(os.path.join(c, "rostro_catalogo.py"))), None)
    if carpeta is None:
        raise RuntimeError("No encuentro cuentos/rostro_catalogo.py (define KONTARI_CUENTOS_DIR o usa ~/blender/cuentos)")
    if carpeta not in sys.path: sys.path.insert(0, carpeta)
    rc = importlib.import_module("rostro_catalogo")
    return rc.crear_actor_kontari(quien, estilo=estilo, pose=pose, nombre=nombre, preparar_escena=preparar_escena)

def descargar_modelo(log=print):
    """Baja y descomprime el modelo pequeno de Vosk en espanol (39 MB) en la carpeta de datos de la extension."""
    import urllib.request, zipfile, tempfile
    if not bpy.app.online_access:
        raise RuntimeError("Blender no tiene permiso de acceso en línea (Preferencias > Sistema > Red, o --online-mode)")
    destino = carpeta_usuario("modelos")
    with tempfile.TemporaryDirectory() as tmp:
        zp = os.path.join(tmp, "modelo.zip")
        log(f"descargando {URL_MODELO}…")
        urllib.request.urlretrieve(URL_MODELO, zp)
        with zipfile.ZipFile(zp) as z:
            for n in z.namelist():
                if n.startswith("/") or ".." in n: raise RuntimeError(f"ruta sospechosa en el zip: {n}")
            z.extractall(destino)
    return os.path.join(destino, MODELO_DEFECTO)
