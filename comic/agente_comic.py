#!/usr/bin/env python3
# Agente de IA que genera animaciones de comic con Grease Pencil en Blender (sin interfaz).
# Gemini (Vertex AI) escribe y revisa el guion y pone las voces; los scripts de blender/ dibujan, riggean,
# animan y renderizan todo con trazos Grease Pencil. Solo biblioteca estandar de Python.
#
#   python3 agente_comic.py MODO [opciones]
#
# Modos (numero o nombre):
#   materiales     descarga fuentes, texturas y materiales GP y crea biblioteca/Materiales_GP.blend
#   biblioteca     crea biblioteca/Escenografia_GP.blend (escenografia y personajes reutilizables, con rig)
#   modelo         (estilo tecnico) busca un modelo prediseñado (Poly Haven / Sketchfab), Gemini elige, se descarga y se
#                  convierte en partes -> modelo/partes.json. Con --modelo-3d auto|polyhaven:<id>|<url Sketchfab>|<archivo>
#   0 guion        descripcion -> guion.json (Gemini). --audio: el guion se escribe sobre tu audio. --ejemplo: sin IA
#     arte         (temas arcilla, cobalto y hormigon) director de arte: camara y componentes por escena -> arte.json. --sin-ia: por reglas
#   1 objetos      dibuja con Grease Pencil los objetos que pide el guion        -> 01_objetos.blend
#   2 rig          esqueleto para cada personaje y elemento                      -> 02_rig.blend
#   3 audio        voces Gemini TTS (o --audio propio transcrito)               -> tiempos.json + audio/
#     paneles      (estilo tecnico) paneles de datos con Motion Canvas (Gemini los disena) -> paneles.json +
#                  paneles/fotogramas/ (PNG con alfa). --sin-ia: reglas fijas; --solo-render: reutiliza paneles.json
#   4 animacion    anima rigs, escenografia y camara sincronizados con el audio -> 04_animacion.blend
#     efectos      bocadillos, cartelas, onomatopeyas, lineas de accion...      -> 04b_efectos.blend
#     previa       un fotograma por escena + revision de Gemini; si propone cambios rehace 1-4 (--iteraciones)
#   5 render       video MP4 con voces + una vineta por escena                   -> render/
#     montaje      cartelas de titulo y FIN, video final, pagina de comic y GIF  -> final/
#     todo         guion -> objetos -> rig -> audio -> paneles -> animacion -> efectos -> previa -> render -> montaje
#     estado       resumen del proyecto
#
# Ejemplos:
#   python3 agente_comic.py materiales
#   python3 agente_comic.py todo --descripcion "un gato astronauta aterriza en una ciudad de caramelo" --formato 3d
#   python3 agente_comic.py guion --descripcion "..." --formato 2d --orientacion vertical --duracion 20
#   python3 agente_comic.py animacion --proyecto proyectos/20261107-1800_un_gato_astronauta
#   python3 agente_comic.py todo --ejemplo --voz-narrador silencio --calidad borrador   (prueba sin red)
#   python3 agente_comic.py todo --estilo tecnico --modelo-3d auto --descripcion "como funciona un taladro de columna"
#   python3 agente_comic.py todo --estilo tecnico --caso "logistica" --descripcion "como disenar un agente de IA seguro"
#   python3 agente_comic.py guion --estilo anuncio --fotos ~/fotos_marykay --descripcion "serum TimeWise para el verano"
#   (estilo anuncio: productos -> guion -> musica [--musica pista.mp3|URL] -> objetos -> animacion -> textos -> previa ->
#    render -> montaje -> publicacion; ver anuncio.py)
#   python3 agente_comic.py catalogo
#   python3 agente_comic.py todo --estilo parabola --parabola oveja_perdida      (hasta la previa; ver parabola.py)
#   (estilo parabola: guion -> fidelidad -> personajes -> audio -> efectos -> musica [--musica] -> escena -> animacion ->
#    subtitulos -> textos -> previa [--medir N] | render -> montaje -> publicacion)
#   python3 agente_comic.py cita --proyecto <dir>      (tras poner la NVI en citas_nvi.json: cambia la cita y rehace voz y textos)
import argparse, copy, datetime, glob, json, os, re, shutil, subprocess, sys, time, types, urllib.request, zipfile

COMIC = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, COMIC)
import comic_parametros as CP
import ia_vertex as IA
import audio_comic as AU
import modelos_3d as M3
import paneles_mc as PM
import subtitulos_mc as SM
import marca as MA
import anuncio as AN
import arte as DA
import parabola as PA
import remake as RM

BLENDER = os.path.expanduser("~/.local/bin/blender")
SCRIPTS = os.path.join(COMIC, "blender")
PROYECTOS = os.path.join(COMIC, "proyectos")
UA = {"User-Agent": "agente-comic-blender/1.0"}

ETAPAS = ["modelo", "guion", "detalles", "arte", "objetos", "rig", "audio", "paneles", "subtitulos", "animacion", "efectos", "previa", "render", "montaje", "miniatura", "publicacion"]
NUMEROS = {"0": "guion", "1": "objetos", "2": "rig", "3": "audio", "4": "animacion", "5": "render"}

# ================================================================ utilidades
def log(msg): print(msg, flush=True)

def leer(ruta):
    with open(ruta, encoding="utf-8") as f: return json.load(f)

def escribir(ruta, datos):
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    with open(ruta, "w", encoding="utf-8") as f: json.dump(datos, f, indent=2, ensure_ascii=False)

def ruta_nueva(ruta):
    """Nunca sobrescribe: si existe, anade .v2, .v3..."""
    if not os.path.exists(ruta): return ruta
    base, ext = os.path.splitext(ruta)
    base = re.sub(r"\.v\d+$", "", base); n = 2
    while os.path.exists(f"{base}.v{n}{ext}"): n += 1
    return f"{base}.v{n}{ext}"

def archivar(dirp, nombre):
    """Guarda la version anterior de guion.json / tiempos.json en historial/ antes de reemplazarla."""
    ruta = os.path.join(dirp, nombre)
    if os.path.exists(ruta):
        h = os.path.join(dirp, "historial"); os.makedirs(h, exist_ok=True)
        sello = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
        shutil.copy2(ruta, os.path.join(h, f"{os.path.splitext(nombre)[0]}.{sello}.json"))

def blender(script, args, blend=None, timeout=7200):
    cmd = [BLENDER, "-b"] + (["-noaudio"] if script=="b_ruta.py" else []) + ([blend] if blend else ["--factory-startup"]) + ["-P", os.path.join(SCRIPTS, script), "--"] + args
    t0 = time.time()
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    salida = r.stdout + r.stderr
    informe = None
    for linea in salida.splitlines():
        if linea.startswith("INFORME "):
            try: informe = json.loads(linea[8:])
            except json.JSONDecodeError: pass
    if r.returncode != 0 or informe is None or "Traceback" in salida:
        tb = salida[salida.find("Traceback"):][:2500] if "Traceback" in salida else salida[-2500:]
        raise SystemExit(f"Blender fallo en {script} (codigo {r.returncode}):\n{tb}")
    informe["_segundos"] = round(time.time() - t0, 1)
    return informe

# ================================================================ proyecto
class Proyecto:
    def __init__(self, dirp):
        self.dir = os.path.abspath(dirp); self.ruta = os.path.join(self.dir, "proyecto.json")
        self.d = leer(self.ruta)

    @classmethod
    def crear(cls, descripcion, params):
        sello = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
        dirp = os.path.join(PROYECTOS, f"{sello}_{CP.slug(descripcion)}")
        os.makedirs(dirp, exist_ok=False)
        escribir(os.path.join(dirp, "proyecto.json"), dict(descripcion=descripcion, creado=sello, parametros=params,
                                                           archivos={}, historial=[]))
        return cls(dirp)

    @property
    def params(self): return self.d["parametros"]
    def p(self, rel): return os.path.join(self.dir, rel)
    def archivo(self, etapa):
        rel = self.d["archivos"].get(etapa); return self.p(rel) if rel else None
    def registrar(self, etapa, ruta=None, **info):
        if ruta: self.d["archivos"][etapa] = os.path.relpath(ruta, self.dir)
        self.d["historial"].append(dict(etapa=etapa, fecha=datetime.datetime.now().isoformat(timespec="seconds"),
                                        archivo=os.path.relpath(ruta, self.dir) if ruta else None, **info))
        self.guardar()
    def guardar(self): escribir(self.ruta, self.d)
    def necesita(self, etapa):
        a = self.archivo(etapa)
        if not a or not os.path.exists(a):
            raise SystemExit(f"Falta la etapa '{etapa}' en {self.dir}. Ejecuta antes:  python3 agente_comic.py {etapa} --proyecto {self.dir}")
        return a

def params_desde(op, base=None):
    d = dict(base or CP.params_por_defecto())
    for k in CP.PARAMS_POR_CLAVE:
        v = getattr(op, k, None)
        if v is not None: d[k] = v
    for kv in op.param or []:
        if "=" in kv: k, v = kv.split("=", 1); d[k.strip()] = v.strip()
    p, avisos = CP.limitar_params(d)
    if p["voz_narrador"] not in CP.VOCES and p["voz_narrador"] != CP.VOZ_SILENCIO:
        avisos.append(f"voz {p['voz_narrador']} desconocida: Charon"); p["voz_narrador"] = "Charon"
    for a in avisos: log(f"  aviso: {a}")
    return p

def abrir_o_crear(op, crear=False):
    if op.proyecto:
        pr = Proyecto(op.proyecto)
        nuevos = params_desde(op, pr.params)
        if nuevos != pr.params:
            cambios = {k: v for k, v in nuevos.items() if pr.params.get(k) != v}
            log(f"  parametros actualizados: {cambios}")
            pr.d["parametros"] = nuevos; pr.guardar()
        return pr
    if not crear:
        ultimos = sorted(glob.glob(os.path.join(PROYECTOS, "*", "proyecto.json")))
        if not ultimos: raise SystemExit("No hay proyectos: usa --descripcion (o --ejemplo) con el modo guion o todo")
        log(f"  (sin --proyecto: uso el ultimo, {os.path.dirname(ultimos[-1])})")
        return abrir_o_crear(types.SimpleNamespace(**dict(vars(op), proyecto=os.path.dirname(ultimos[-1]))))
    tec = getattr(op, "estilo", None) == "tecnico"
    anuncio = getattr(op, "estilo", None) == "anuncio"
    if getattr(op, "estilo", None) == "ruta":
        p = params_desde(op, dict(CP.params_por_defecto(), **CP.DEFAULTS_RUTA))
        if not p["origen"] or not p["destino"]:
            raise SystemExit("Faltan --origen y --destino")
        if p["tema"] not in CP.TEMAS_RUTA:
            raise SystemExit("Para ruta usa --tema menta")
        if p["trazado"]:
            p["trazado"] = os.path.abspath(p["trazado"])
        pr = Proyecto.crear(op.descripcion or f"Ruta {p['origen']} a {p['destino']}", p)
        log(f"Proyecto nuevo: {pr.dir}")
        return pr
    if getattr(op, "estilo", None) == "parabola":          # short vertical de una parabola: valores por defecto del estilo
        p = params_desde(op)
        for k, v in CP.DEFAULTS_PARABOLA.items():
            if getattr(op, k, None) is None: p[k] = v
        cat = PA.parabola(p["parabola"])
        pr = Proyecto.crear(op.descripcion or f"parabola: {cat['titulo']}", p)
        log(f"Proyecto nuevo: {pr.dir}")
        return pr
    if getattr(op, "estilo", None) == "remake":            # remake plano a plano de un tramo de video
        p = params_desde(op)
        for k, v in CP.DEFAULTS_REMAKE.items():
            if getattr(op, k, None) is None: p[k] = v
        if not p.get("video") or not p.get("tramo"): raise SystemExit("Estilo remake: faltan --video <URL o archivo> y --tramo mm:ss-mm:ss")
        RM.tramo(p)
        yid = RM.id_youtube(p["video"]) or os.path.splitext(os.path.basename(p["video"]))[0]
        pr = Proyecto.crear(op.descripcion or f"remake {yid} {p['tramo'].replace(':', '')}", p)
        log(f"Proyecto nuevo: {pr.dir}")
        return pr
    ej = CP.guion_ejemplo_tecnico() if tec else CP.guion_ejemplo()
    desc = op.descripcion or ("ejemplo: " + ej["titulo"] if op.ejemplo and not anuncio else None)
    if not desc: raise SystemExit("Falta --descripcion" + ("" if anuncio else " (o --ejemplo)"))
    p = params_desde(op)
    if anuncio:          # anuncio vertical corto, sin voz ni subtitulos; firma de texto (sin el kit de vervux)
        for k, v in dict(orientacion="vertical", subtitulos=False, cartelas=False, bocadillos=False, duracion=18.0,
                         tema="playa" if getattr(op, "tema", None) is None else op.tema, **CP.MARCA_ANUNCIO).items():
            if getattr(op, k, None) is None: p[k] = v
        if p["tema"] not in CP.TEMAS_ANUNCIO: raise SystemExit(f"el estilo anuncio no tiene el tema {p['tema']}: {', '.join(CP.TEMAS_ANUNCIO)}")
    if tec and op.orientacion is None: p["orientacion"] = "vertical"      # como la referencia (short vertical)
    if anuncio and not p.get("fotos"): raise SystemExit("Falta --fotos <carpeta con las fotos de los productos>")
    if tec and op.cartelas is None: p["cartelas"] = False                 # sin rotulos: lo cuenta la voz
    if tec and op.bocadillos is None: p["bocadillos"] = False
    if not tec and op.subtitulos is None: p["subtitulos"] = False         # el comic ya lleva bocadillos y cartelas
    pr = Proyecto.crear(desc, p)
    log(f"Proyecto nuevo: {pr.dir}")
    return pr

def registrar_ia(pr, etapa, meta, **extra):
    ruta = pr.p("log_ia.json")
    d = leer(ruta) if os.path.exists(ruta) else []
    d.append(dict(etapa=etapa, fecha=datetime.datetime.now().isoformat(timespec="seconds"), meta=meta, **extra))
    escribir(ruta, d)

# ================================================================ MODO materiales
DESCARGAS = [
    # (destino relativo a descargas/, url, licencia, autoria)
    ("fuentes/Bangers-Regular.ttf", "https://github.com/google/fonts/raw/main/ofl/bangers/Bangers-Regular.ttf", "OFL 1.1", "The Bangers Project Authors"),
    ("fuentes/OFL-Bangers.txt", "https://github.com/google/fonts/raw/main/ofl/bangers/OFL.txt", "OFL 1.1", ""),
    ("fuentes/ComicNeue-Bold.ttf", "https://github.com/google/fonts/raw/main/ofl/comicneue/ComicNeue-Bold.ttf", "OFL 1.1", "The Comic Neue Project Authors"),
    ("fuentes/OFL-ComicNeue.txt", "https://github.com/google/fonts/raw/main/ofl/comicneue/OFL.txt", "OFL 1.1", ""),
    ("fuentes/ArchivoBlack-Regular.ttf", "https://github.com/google/fonts/raw/main/ofl/archivoblack/ArchivoBlack-Regular.ttf", "OFL 1.1", "Omnibus-Type"),
    ("fuentes/OFL-ArchivoBlack.txt", "https://github.com/google/fonts/raw/main/ofl/archivoblack/OFL.txt", "OFL 1.1", ""),
    ("ambientcg/Paper001_1K-JPG.zip", "https://ambientcg.com/get?file=Paper001_1K-JPG.zip", "CC0", "ambientCG"),
    ("ambientcg/Cardboard002_1K-JPG.zip", "https://ambientcg.com/get?file=Cardboard002_1K-JPG.zip", "CC0", "ambientCG"),
    ("blender_demo/greasepencil-bike.blend", "https://download.blender.org/demo/greasepencil-bike.blend", "CC-BY-SA", "Dedouze (Blender demo 'Bike Ride')"),
]
TEXTURAS_ZIP = {"ambientcg/Paper001_1K-JPG.zip": "papel.jpg", "ambientcg/Cardboard002_1K-JPG.zip": "carton.jpg"}

def descargar(url, destino):
    os.makedirs(os.path.dirname(destino), exist_ok=True)
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=180) as r, open(destino + ".part", "wb") as f:
        shutil.copyfileobj(r, f)
    os.replace(destino + ".part", destino)

def modo_materiales(op):
    dd = CP.DESCARGAS; tex = os.path.join(CP.BIBLIOTECA, "texturas"); os.makedirs(tex, exist_ok=True)
    log("[materiales] descargas")
    for rel, url, lic, autor in DESCARGAS:
        dst = os.path.join(dd, rel)
        if os.path.exists(dst) and not op.forzar: log(f"  ya esta   {rel}"); continue
        try:
            descargar(url, dst); log(f"  bajado    {rel}  ({os.path.getsize(dst) // 1024} KB, {lic})")
        except Exception as e:
            log(f"  FALLO     {rel}: {e}")
    for rel, nombre in TEXTURAS_ZIP.items():   # del zip solo se extrae la imagen de color; nada se ejecuta
        z = os.path.join(dd, rel)
        if not os.path.exists(z): continue
        with zipfile.ZipFile(z) as zf:
            color = [n for n in zf.namelist() if n.lower().endswith(("_color.jpg", "_color.png"))]
            if color:
                with zf.open(color[0]) as src, open(os.path.join(tex, nombre), "wb") as out: shutil.copyfileobj(src, out)
                log(f"  textura   {nombre} <- {color[0]}")
    leeme = ["# Recursos descargados por el agente de comic", "",
             f"Descargados el {datetime.date.today().isoformat()} por `agente_comic.py materiales`. De los zip solo se extrae la imagen de color.", "",
             "| Archivo | Licencia | Autoria | Fuente |", "|---|---|---|---|"]
    for rel, url, lic, autor in DESCARGAS:
        leeme.append(f"| `{rel}` | {lic} | {autor} | {url} |")
    leeme += ["", "- Los materiales de la demo *Bike Ride* (CC-BY-SA) van en un archivo aparte, "
              "`biblioteca/Materiales_GP_bike_CC-BY-SA.blend`: si los usas, atribuye a Dedouze y comparte igual.",
              "- Packs gratuitos que piden correo (p. ej. los materiales de Line Art de Sophie Jantak en Gumroad): "
              "deja su `.blend` en `descargas/manual/` y vuelve a ejecutar el modo materiales; se anaden con su nombre como prefijo.",
              "- Las tramas Ben-Day (`biblioteca/texturas/semitono_*.png`, `puntos_blancos.png`) las genera el propio agente."]
    with open(os.path.join(dd, "LEEME.md"), "w", encoding="utf-8") as f: f.write("\n".join(leeme) + "\n")
    os.makedirs(os.path.join(dd, "manual"), exist_ok=True)
    log("[materiales] Blender: biblioteca de materiales GP")
    inf = blender("b_materiales.py", ["--descargas", dd, "--salida", CP.MATERIALES_BLEND,
                                      "--salida_bike", os.path.join(CP.BIBLIOTECA, "Materiales_GP_bike_CC-BY-SA.blend"),
                                      "--muestrario", os.path.join(CP.BIBLIOTECA, "muestrario_materiales.png")])
    log(f"  {inf}")
    log(f"  -> {CP.MATERIALES_BLEND}\n  -> {os.path.join(CP.BIBLIOTECA, 'muestrario_materiales.png')}")

def modo_biblioteca(op):
    log("[biblioteca] Blender: escenografia y personajes reutilizables con rig")
    inf = blender("b_biblioteca.py", ["--salida", CP.ESCENOGRAFIA_BLEND])
    log(f"  {inf}\n  -> {CP.ESCENOGRAFIA_BLEND}")

# ================================================================ MODO modelo (modelos prediseñados -> estilo tecnico)
def hoja_partes(pr, datos, carpeta):
    """Vista general + cada parte resaltada, con su id, en una sola imagen para Gemini."""
    fuente = CP.FUENTE_TECNICA if os.path.exists(CP.FUENTE_TECNICA) else CP.FUENTE_TITULOS
    imgs = [("general", os.path.join(carpeta, "vista_general.png"))] + [(q["id"], os.path.join(carpeta, f"parte_{q['id']}.png")) for q in datos["partes"]]
    imgs = [(e, r) for e, r in imgs if os.path.exists(r)]
    cols = 4; ent, fil = [], []
    for k, (e, r) in enumerate(imgs):
        ent += ["-i", r]
        fil.append(f"[{k}:v]scale=300:300,drawtext=fontfile='{fuente}':text='{e}':x=8:y=6:fontsize=30:fontcolor=black[t{k}]")
    lay = "|".join(f"{(k % cols) * 300}_{(k // cols) * 300}" for k in range(len(imgs)))
    hoja = os.path.join(carpeta, "hoja_partes.png")
    subprocess.run(["ffmpeg", "-v", "error", "-y"] + ent + ["-filter_complex", ";".join(fil) + ";" + "".join(f"[t{k}]" for k in range(len(imgs))) +
                    f"xstack=inputs={len(imgs)}:layout={lay}:fill=white", "-frames:v", "1", hoja], check=True, capture_output=True)
    return hoja

def modo_modelo(op, pr=None):
    pr = pr or abrir_o_crear(op, crear=True)
    if not es_tecnico(pr): raise SystemExit("Los modelos prediseñados son para el estilo tecnico: usa --estilo tecnico")
    spec = op.modelo_3d or pr.d.get("modelo_3d") or "auto"
    licencias = [x.strip() for x in (op.licencias or "cc0,cc-by").split(",") if x.strip()]
    carpeta = ruta_nueva(pr.p("modelo"))
    if spec == "auto":
        log(f"[modelo] busco un modelo prediseñado para: {pr.d['descripcion'][:80]}")
        cand, info = M3.elegir(op, pr.d["descripcion"], log, licencias, carpeta=os.path.join(carpeta, "busqueda"))
        registrar_ia(pr, "modelo_busqueda", {}, terminos=info.get("terminos"), elegido=info.get("elegido"), motivo=info.get("motivo"),
                     candidatos=[f"{c['fuente']}:{c['id']} {c['nombre']} ({c['licencia']})" for c in info.get("candidatos", [])])
        if not cand:
            raise SystemExit("No encontre un modelo adecuado (sigue con primitivas quitando --modelo-3d, o da uno con --modelo-3d <url|id|archivo>)")
        log(f"    elegido: {cand['nombre']} [{cand['fuente']}, {cand['licencia']}] — {info.get('motivo', '')[:140]}")
        if info.get("hoja"): log(f"    candidatos: {info['hoja']}")
    else:
        cand, _ = M3.resolver(spec); log(f"[modelo] {cand['nombre']} [{cand['fuente']}, {cand['licencia']}]")
    log("    descargando…")
    ruta = M3.descargar(cand)
    log("[modelo] Blender: partes, simplificacion, colores y vistas")
    inf = blender("b_modelo.py", ["--entrada", ruta, "--salida", os.path.join(carpeta, "partes.json"), "--hojas", carpeta])
    datos = leer(os.path.join(carpeta, "partes.json"))
    hoja = hoja_partes(pr, datos, carpeta)
    pr.d["modelo_3d"] = spec; pr.d["modelo_3d_info"] = dict(cand, credito=M3.credito(cand), archivo=ruta)
    pr.registrar("modelo", os.path.join(carpeta, "partes.json"), informe=inf, hoja=os.path.relpath(hoja, pr.dir))
    log(f"    {inf['partes']} partes, {inf['caras']} caras (de {inf['caras_originales']}), {inf['alto']} m de alto\n    -> {hoja}")
    return datos

def tiene_modelo(pr):
    a = pr.archivo("modelo"); return bool(a and os.path.exists(a) and es_tecnico(pr))

# ================================================================ MODO 0 guion
SISTEMA_GUION = """Eres guionista y director de animacion de comic para un generador automatico en Blender con
Grease Pencil. No dibujas: escribes un guion JSON que el generador convierte en una animacion de comic con colores
muy vivos y brillantes, tinta negra, tramas de puntos, bocadillos y onomatopeyas.

EL MUNDO
- Cada escenario es un decorado. X va de izquierda (-) a derecha (+) en unidades de ~1 m; el decorado util esta entre
  x=-20 y x=20. Un personaje mide ~1.8. Elementos de cielo (sol, luna, nube, planeta) se colocan solos arriba.
- Filas de profundidad (de cerca a lejos): delante (puede tapar parcialmente a los personajes), personajes (justo
  detras de ellos), medio, fondo, lejos. Un buen escenario lleva 8-14 elementos: 2-4 grandes en fondo/lejos
  (edificios, montanas, casas), 2-4 en medio (arboles, tiendas), 1-3 en personajes (farola, banco, senal), 0-2 delante
  (flores, arbustos) y 1-3 de cielo. Reparte las x; no pongas dos elementos grandes en la misma x y fila.
- Personajes normalmente entre x=-8 y x=8; separalos al menos 2 cuando comparten plano.

LAS ESCENAS
- presentes: quien esta y donde empieza (x relativa al escenario) y hacia donde mira (camara, izquierda, derecha).
  Dos personajes que conversan suelen mirarse (el de la izquierda 'derecha', el otro 'izquierda').
  Si en la escena anterior alguien camino hasta destino_x, empieza la siguiente en esa x.
- lineas: narracion ('narrador') o dialogo (id del personaje). Frases cortas (maximo 18 palabras), vivas y naturales,
  en el idioma pedido. La duracion de cada escena la marca el audio de sus lineas.
- acciones: inicio y fin son fracciones 0-1 de la escena. caminar/correr/entrar/salir necesitan destino_x (salir puede
  usar hacia). No solapes dos acciones del mismo actor. Los objetos tambien actuan (aparecer, rebotar, conducir...).
- efectos: momento 0-1 y duracion en segundos. Onomatopeyas en golpes, saltos y sorpresas; iconos (exclamacion,
  interrogacion, idea, corazones, sudor) en reacciones; lineas_foco en momentos dramaticos; confeti en celebraciones.
- camara: varia los planos (general para situar, conjunto para dialogos, medio y primer_plano para emociones,
  detalle para objetos). objetivo = id de personaje o 'escena'. temblor en impactos.

REGLAS
- Usa solo los valores del vocabulario. ids en minusculas, sin espacios ni tildes.
- Colores muy vivos y contrastados: personajes vecinos con ropa de colores distintos; escenografia variada.
- Cada personaje con una voz distinta acorde a su caracter; el narrador no es un personaje.
- Historia con inicio, conflicto y final claro, apta para todos los publicos.
- MODERACION EN REDES: nunca uses palabras ni metaforas que los algoritmos de redes sociales penalizan o desmonetizan
  (suicidio, matar, muerte, morir, sangre, cadaver, autolesion, terrorismo, asesinar, secuestro, narcotrafico)."""

SISTEMA_TECNICO = """Eres guionista de videos de divulgacion del tipo 'asi funciona X'. No dibujas: describes el objeto como
piezas primitivas (formas del vocabulario) y escribes la explicacion narrada. Un generador en Blender lo dibuja con
Grease Pencil en vista isometrica, con papel de fondo, paleta apagada, sombra azul plana y rayos X.

DIRECCION ARTISTICA: el resultado debe ser una ilustracion tecnica isometrica profesional, moderna y colorida: formas
low-poly limpias con esquinas suavemente biseladas, contorno uniforme azul marino, caras laterales visibles, paneles
empotrados y detalles mecanicos precisos. La luz viene de arriba a la izquierda; usa volumen, reflejos controlados,
sombra de contacto y colores tecnicos vivos (azul/cian, verde/turquesa, morado, naranja, rojo y metal). Un componente
debe parecer parte del mismo sistema visual que los demas: misma escala de detalle, perspectiva paralela y lenguaje de
iconos sobrio. Evita texturas ruidosas, trazos temblorosos, decoracion aleatoria y cualquier apariencia fotorrealista.

COORDENADAS (metros): el objeto se apoya en el suelo z=0, centrado en x=0, y=0; su frente mira a -Y (hacia la camara).
- x, y, z de una pieza son su BASE (centro de la cara inferior) en el mundo; la forma crece hacia +Z desde la base.
  rot_x/rot_y/rot_z en grados (rot_y=90 tumba un cilindro hacia X). Para manguera, 'camino' son puntos del mundo.
- Proporciones reales y piezas apoyadas (nada flota ni se atraviesa sin motivo): la base de una pieza que va encima
  de otra es la z del techo de la de abajo. Tamano total entre 0.4 y 2.5 m (la maqueta de un sistema, hasta 5 m de
  ancho). Usa 6-18 piezas (hasta 40 en la maqueta de un sistema).
- SEPARACION VISUAL OBLIGATORIA: dos piezas independientes nunca se atraviesan, ni comparten exactamente una cara.
  Deja al menos 0.03 m de aire entre ellas; si una va encima de otra, deja un hueco vertical de 0.02 m y desplaza las
  fichas apiladas tambien un poco en X/Y para que cada una se lea. Las fichas dentro de un tubo transparente van en
  fila, separadas, y el tubo solo contiene fichas: ninguna manguera ni conector lo cruza. Las mangueras empiezan y
  terminan justo fuera de los bordes de los componentes (separadas al menos su 'radio' + 0.01 m de cualquier pared lateral),
  nunca atravesando ni rozando sus cascaras.
- Da SIEMPRE todas las medidas de la forma (caja: ancho, fondo y alto; panel: ancho, alto y grosor; cilindro, tubo,
  disco y varilla: radio y alto; cono: radio, radio2 y alto; esfera: radio). Si falta una se pone 0.6 m y una pieza
  pequena sale enorme. ancho, fondo, alto y radio van siempre: 0 en las que la forma no usa. camino es [] salvo en
  las mangueras, que necesitan al menos 2 puntos.
- padre: la pieza se mueve con su padre (el agua dentro de un deposito tiene padre = deposito).
- material 'transparente' para cristal/plastico, 'liquido' para agua o cafe; las carcasas opacas que tapan el
  mecanismo se ven por dentro con rayos_x en las escenas que lo necesiten.
- Paleta apagada (tema clasico): un color principal para la carcasa (menta, verde_agua, blanco_hueso...), metal y gris
  para los mecanismos, y 'lima' solo como acento puntual. Con el TEMA ICONOS (lo dice COLORES del vocabulario) usa solo
  sus colores: cuerpos 'blanco', detalles y lo activo 'lima', 'azul_claro' para lo secundario, 'negro' para piezas
  pequenas oscuras y 'rojo' solo para fallos y alertas. Accesorios del entorno: 1-3, alrededor (|x| o |y| > 1); 0-1 en
  la maqueta de un sistema (ninguno con el tema iconos).

MODELADO: reproduce las partes reconocibles del objeto real con varias primitivas por parte (un inodoro: taza
= cono con radio arriba mayor + pie de caja + asiento anillo; la cisterna es una caja apoyada sobre la parte trasera de
la taza). Las piezas finas y alargadas que no son verticales (palancas, brazos, ejes, cadenas) se tumban con rot_y=90
o rot_x=90. Conecta los mecanismos: si el flotador mueve una valvula, pon el brazo (varilla tumbada) que los une.

SISTEMAS Y PROCESOS (software, redes, logistica...): no hay un objeto fisico, asi que se construye una MAQUETA sobre el
suelo. Cada componente es un objeto reconocible de 1-4 primitivas (servidor = caja con rejilla; base de datos =
cilindro; cola = tubo o cilindro transparente tumbado con cajitas dentro; funcion = caja pequena con tapa en bisagra;
control de acceso = garita con barrera; antena = varilla con esfera; pantalla = panel). Reparte los componentes en el
plano siguiendo el recorrido de izquierda (-X) a derecha (+X), con hueco entre ellos para que se vean las conexiones, y
unelos con mangueras (tubos o cables) cuyo 'camino' va de un componente al siguiente, pegado al suelo o en arco.
OBJETOS-ICONO: la forma 'icono' dibuja un objeto prefabricado ya detallado del 'modelo' elegido (robot = el agente,
orbe = el LLM, base_datos, reloj_arena = TTL, embudo = correlar, campana = alerta, diana = acierto...), con 'alto' = su
TAMANO (dimension mayor, 0.3-0.8 m en una maqueta) y su base en x, y, z. Sus proporciones por tamano 1 vienen en MODELOS
DE ICONO: con ellas calcula donde acaban (p. ej. un servidor de tamano 0.6 mide 0.33 x 0.38 x 0.6). Usalos para los
componentes que tengan icono y completa con primitivas lo que no lo tenga (colas, cajitas de datos, soportes).
Los mensajes viajan con los efectos flujo (ida) y flujo_vuelta (respuesta) sobre la manguera que los lleva; aprobado y
rechazo marcan decisiones; reloj, esperas y tiempos limite; ondas, senales y telemetria; alerta, avisos e incidentes;
rayo, respuestas instantaneas (acierto de cache, respuesta reutilizada). Lo que hay dentro de un
componente (un grafo = esferas unidas por mangueras finas) se ve con rayos_x de su carcasa. Sigue el recorrido con
'resaltar' y con la camara ('objetivos' = las piezas de la zona de la que se habla). La narracion usa los nombres
tecnicos reales.

ESCENAS (4-8 en videos cortos; en los largos, las que pida la duracion objetivo): el objeto se construye por orden logico, problema por problema: cada escena anade 1-4 piezas
(aparecen) y explica para que sirven. 'resaltar' = piezas de las que se habla (en TODAS las escenas); 'rayos_x' =
piezas opacas que hay que atravesar para ver el interior; 'animaciones' muestran como funciona (girar, llenar, abrir...);
'efectos' para agua, vapor, flechas, llamas... La ultima escena muestra el objeto completo funcionando.
LO QUE SE CUENTA SE VE: cada escena tiene al menos un cambio visible que ilustra su frase. Si algo se acumula o se
guarda, crea piezas pequenas (fichas, bloques) que aparecen en su sitio una a una en escenas sucesivas (apiladas o en
fila); si algo viaja o se mueve de sitio, usa un flujo por su manguera o desplaza la pieza (desplazar_x, desplazar_y,
subir) hasta su destino y 'volver' despues, por un camino libre (coloca origen y destino uno al lado del otro, sin otra
pieza en medio). No repitas la misma imagen en dos escenas seguidas.
TIEMPOS: inicio y fin (animaciones) y momento (efectos) son fracciones de la escena con decimales (0.1, 0.35, 0.6...).
Reparte la accion a lo largo de la escena siguiendo lo que dice la narracion. Con momento o inicio 1 empieza cuando la
escena ya acaba y no se ve: lo mas tarde, 0.7. La 'duracion' de un efecto va en SEGUNDOS (2-6; un flujo, 2-4).
Narracion: 1-2 frases por escena, cortas (maximo 20 palabras), tono divulgativo cercano, en el idioma pedido.
GANCHO (salvo que GANCHO diga 'ninguno'): el video abre con UNA pregunta que deja pensando al espectador y le hace querer
ver el resto. Es la PRIMERA linea del narrador en la escena 1 y se repite identica en 'gancho.pregunta': 8-14 palabras,
en segunda persona, sin tecnicismos ni siglas, concreta (con el caso y, si cabe, un numero) y que el video responde al
final. 'gancho.texto_pantalla' es su version para leer sin sonido (3-7 palabras, con '?'), porque en redes el video
arranca en silencio. Sin saludos ni presentaciones antes. La escena 1 ya ensena el problema del caso; la ultima escena
responde a la pregunta (cierra el circulo con el resultado del caso).
CASO CONCRETO (sistemas, procesos y conceptos abstractos): elige UN ejemplo real y cotidiano para el publico (una empresa
tipo, una decision, un numero: 'una empresa que recibe 2.000 solicitudes al mes y decide cuales atender primero') y
siguelo de principio a fin; la industria la fija el bloque CASO de las instrucciones. Escribelo en 'caso' (nombrando la
industria). Cada componente de la maqueta, cada flujo y cada efecto representan algo de ESE
caso (en el ejemplo: estado = solicitudes pendientes y plazo; accion = priorizar o rechazar; limite = capacidad
minima y maxima; recompensa = coste ahorrado por solicitud), y la narracion lo nombra con sus cosas y sus numeros. Nada de
abstracciones sin aterrizar ('reglas de negocio', 'operaciones', 'datos'): si un componente no se puede contar con el
caso, sobra. Los carteles de los componentes (detalles) usan iconos o siglas del caso.
WORKFLOW VISIBLE (procesos y sistemas; como los mejores shorts de divulgacion): que se VEA como trabaja, no solo que se diga.
- DATOS VIVOS ('datos' de cada escena, 0-2): etiquetas con un numero DEL CASO junto a un componente, que cambian de escena
  en escena para que se vea que entra, que decide y que sale: estado ('Pendientes' 120), accion ('Prioridad' 'Alta'),
  resultado ('Ingreso' '+16.800 €'). 'etiqueta' de 1-3 palabras; 'valor' corto con su unidad, el que se ve al empezar la
  escena; si dentro de la escena el numero cambia (un contador), 'hasta' es el valor final y se anima (si no, vacio).
  color: lima = bueno, rojo = problema o bloqueado, azul = espera o referencia, blanco = neutro. Mismos numeros que la
  narracion. Un dato que sigue en la escena siguiente con la misma etiqueta y pieza se actualiza en su sitio.
- CICLO ('ciclo' y el 'paso' de cada escena): si el proceso es un bucle o una cadena de pasos, enumera 3-6 pasos en orden,
  cada uno sobre su componente ('pieza') con 1-2 palabras (Observa, Decide, Filtra, Premia, Aprende). El 'paso' de una
  escena es el numero del paso que explica (0 si ninguno): su insignia se enciende. En la escena en que el proceso se
  repite muchas veces (entrenamiento, miles de iteraciones) pon 'ciclo_rapido': true: los pasos se encienden en bucle
  cada vez mas rapido; anade en esa escena un dato contador ('Casos simulados', valor '1', hasta '10.000').
- COMPARATIVA ('comparativa'): en la escena del resultado (la ultima o la penultima), dos barras: antes (a) y despues (b),
  con valores comparables (indice 100 frente a 115, o la cifra real), 'resultado' ('+15 %') y 'titulo' con la unidad
  ('Ahorro por solicitud'); 'curva_titulo' para la curva que sube con las iteraciones ('Ahorro por caso simulado').
  escena = id de esa escena (0 si no hay un resultado medible). Las cifras de ejemplo se dicen como ejemplo.
Camara: general para situar, medio para el objeto, detalle para piezas pequenas (objetivo = id de pieza u 'objeto';
'objetivos' opcional = lista de ids para encuadrar una zona o un grupo de piezas).
TERMINOLOGIA: usa terminos estandar de la industria en ingles cuando corresponda: usa siempre 'Firewall' en lugar de 'cortafuegos'.
MODERACION EN REDES: NUNCA uses palabras ni metaforas que los algoritmos de redes sociales (LinkedIn, TikTok, Reels, YouTube)
penalizan o desmonetizan: 'suicidio' (ni 'suicidio financiero'), 'matar', 'muerte', 'morir', 'sangre', 'cadaver', 'autolesion',
'terrorismo', 'bomba' (salvo bombas hidraulicas o mecanicas reales), 'asesinar', 'secuestro', 'narcotrafico'. Para riesgos de
negocio usa siempre metaforas limpias ('quemar el dinero', 'desastre financiero', 'ruina operativa', 'firmar un cheque en blanco').
Usa solo valores del vocabulario; ids en minusculas sin espacios ni tildes."""

SISTEMA_MODELO = SISTEMA_TECNICO.split("COORDENADAS")[0] + """LAS PIEZAS YA EXISTEN: son las partes de un modelo 3D prediseñado (descargado), ya colocado en su sitio.
No hay coordenadas ni dimensiones que decidir. La imagen muestra la vista general y cada parte resaltada en naranja
con su id. Tu trabajo:
- Agrupa las partes en piezas con nombre propio de lo que son (cada parte en una sola pieza; tornillos y detalles
  pequenos van con la pieza a la que pertenecen). Si alguna parte no se identifica, puede ir en una pieza 'carcasa' o
  'estructura'. Si la geometria trae varias cosas fundidas en una parte, nombra la pieza por lo principal.
- material: metal, solido o transparente (piezas de cristal); padre (lo que se mueve con otra) y bisagra si se abre.
- Recolorea con la paleta apagada para que se distingan: carcasa o cuerpo en un color principal (menta, verde_agua,
  blanco_hueso...), mecanismos en metal/gris, y 'lima' solo como acento puntual.

ESCENAS (4-8): se monta por orden logico (lo que va abajo o dentro primero) y se explica que hace cada pieza;
'resaltar' = piezas de las que se habla; 'rayos_x' = piezas opacas (carcasas) que tapan lo que se explica;
'animaciones' para mostrar como funciona (girar, oscilar, subir, abrir...); 'efectos' cuando ayuden. La ultima escena
muestra el objeto completo funcionando. Narracion: 1-2 frases por escena, maximo 20 palabras, tono divulgativo cercano,
en el idioma pedido. Camara: general, medio o detalle (objetivo = id de pieza u 'objeto').
Usa solo valores del vocabulario; ids de pieza en minusculas sin espacios ni tildes."""

SISTEMA_REVISION_MODELO = SISTEMA_MODELO + """

AHORA ERES TAMBIEN EL REVISOR: recibes el guion aplicado y un fotograma (al 60 %) de cada escena. Si algo no se ve o no
se entiende (pieza tapada sin rayos_x, encuadre, colores que no distinguen piezas, orden de montaje raro), devuelve en
'guion' el guion COMPLETO corregido con cambios minimos. Conserva el texto de la narracion salvo que sea incorrecto.
Si todo esta bien, cumple=true y no devuelvas guion."""

SISTEMA_REVISION_TECNICO = SISTEMA_TECNICO + """

AHORA ERES TAMBIEN EL REVISOR. Recibes el guion aplicado y un fotograma clave (al 60 %) de cada escena. Evalua:
que el objeto se reconozca, que las piezas encajen (nada flotando ni atravesado), que el interior se vea cuando
se explica (rayos_x), el encuadre y que cada imagen cuente su escena. Si algo falla devuelve en 'guion' el guion
COMPLETO corregido con cambios minimos (dimensiones y posiciones de piezas, rayos_x, planos de camara, efectos).
Conserva ids y el texto de la narracion salvo que sea incorrecto. Si todo esta bien, cumple=true y no devuelvas guion."""

def es_tecnico(pr): return pr.params.get("estilo") == "tecnico"

INTERNOS = {"guion": ("estilo", "tema", "personajes", "escenarios"), "escena": ("acciones", "presentes"), "linea": ("quien",)}
def guion_para_revision(g):
    """El guion validado sin los campos internos que el validador anade (la revision los tomaba por errores de esquema)."""
    if g.get("estilo") != "tecnico": return g
    g = {k: v for k, v in g.items() if k not in INTERNOS["guion"]}
    g["escenas"] = [dict({k: v for k, v in e.items() if k not in INTERNOS["escena"]},
                         lineas=[{k: v for k, v in l.items() if k not in INTERNOS["linea"]} for l in e["lineas"]]) for e in g["escenas"]]
    return g

def validador(pr):
    if tiene_modelo(pr):
        dm = datos_modelo(pr); return lambda g, p: CP.validar_guion_modelo(g, dm, p)
    return CP.validar_guion_tecnico if es_tecnico(pr) else CP.validar_guion

def casos_previos(pr, n=15):
    """Casos ('caso' del guion) de los videos anteriores, del mas reciente al mas antiguo, sin el proyecto actual."""
    out = []
    for gj in sorted(glob.glob(os.path.join(PROYECTOS, "*", "guion.json")), reverse=True):
        if pr is not None and os.path.dirname(os.path.abspath(gj)) == pr.dir: continue
        try: c = re.sub(r"\s+", " ", str(leer(gj).get("caso") or "")).strip()
        except (OSError, ValueError, AttributeError): continue
        if c and c not in out: out.append(c[:160])
        if len(out) >= n: break
    return out

def instrucciones_caso(p, previos=None):
    """Bloque CASO del prompt (estilo tecnico): la industria que manda --caso; en 'auto', las ya usadas (previos=lista)
    para que el guion nuevo cambie de sector, o (previos=None) conservar el caso de un guion que ya existe."""
    c = CP.caso_fijado(p)
    if c:
        return (f"CASO OBLIGATORIO (parametro --caso): «{c}». Si es solo una industria o sector, inventa dentro de ella UN caso "
                "concreto (una empresa tipo, una decision, un numero); si ya es un caso concreto, usalo tal cual. Escribelo en "
                "'caso' nombrando esa industria. TODO el video es de ese caso: componentes de la maqueta y sus carteles, datos "
                "vivos, ciclo, comparativa, gancho y narracion. No cambies de industria aunque la descripcion traiga otro ejemplo.")
    if previos is None:              # revision o enriquecer de un guion que ya existe: el caso no se toca
        return "CASO: conserva el caso y la industria del guion actual."
    txt = ("CASO: elige tu la industria del caso concreto, la que mejor ensene el tema a este publico (si la DESCRIPCION DEL "
           "USUARIO ya fija una industria o un caso, usa ese).")
    if previos:
        txt += (" Varia de sector: NO uses la industria de ninguno de estos videos anteriores:\n" +
                "\n".join(f"- {x}" for x in previos))
    return txt

def instrucciones_formato(p, previos=None):
    tec = p.get("estilo") == "tecnico"
    n = max(2, round(p["duracion"] / (7.0 if tec else 5.5)))
    f = ("2d: decorado plano visto de frente con camara ortografica; no uses 'orbita'." if p["formato"] == "2d" else
         "3d: decorado con volumen y camara en perspectiva; puedes usar 'orbita' y los angulos picado/contrapicado.")
    o = ("vertical 9:16: cuadro alto y estrecho, como maximo 2 personajes por plano, abunda en planos medios y primeros planos."
         if p["orientacion"] == "vertical" else "horizontal 16:9.")
    gancho = {"dolor": "pregunta sobre un DOLOR del publico: algo que hoy le cuesta dinero, tiempo o riesgo",
              "contraintuitiva": "pregunta CONTRAINTUITIVA: rompe una creencia del publico sobre el tema",
              "reto": "RETO directo al espectador: le interpela sobre su empresa o su trabajo",
              "auto": "el tipo de pregunta que mejor enganche a este publico (dolor, contraintuitiva o reto)",
              "ninguno": "ninguno (sin pregunta de apertura; deja 'gancho' vacio)"}.get(p.get("gancho", "dolor"))
    return (f"Formato {f}\nOrientacion {o}\nDuracion objetivo: unos {p['duracion']:.0f} s, alrededor de {n} escenas de {'5-9' if tec else '3-7'} s.\n"
            f"Idioma de lineas: {p['idioma']}." + (f"\nGANCHO: {gancho}.\n{instrucciones_caso(p, previos)}" if tec else ""))

def modo_guion(op, pr=None):
    pr = pr or abrir_o_crear(op, crear=True)
    p = pr.params
    tec = p.get("estilo") == "tecnico"
    validar = CP.validar_guion_tecnico if tec else CP.validar_guion
    if tec and (getattr(op, "modelo_3d", None) and not tiene_modelo(pr)):
        modo_modelo(op, pr)
    if tiene_modelo(pr) and not op.ejemplo:
        return guion_modelo(op, pr)
    if op.ejemplo:
        g, av = validar(CP.guion_ejemplo_tecnico() if tec else CP.guion_ejemplo(), p)
        log("[0 guion] guion de ejemplo (sin IA)")
    else:
        desc = op.descripcion or pr.d["descripcion"]
        vocab = CP.vocabulario_tecnico(p) if tec else CP.vocabulario_texto()
        partes = [f"VOCABULARIO PERMITIDO\n{vocab}\n\n{instrucciones_formato(p, casos_previos(pr) if tec else None)}\n\nDESCRIPCION DEL USUARIO:\n{desc}"]
        if op.audio:
            log("[0 guion] transcribiendo tu audio para escribir el guion sobre el")
            wav = pr.p("audio/audio_propio.wav"); os.makedirs(os.path.dirname(wav), exist_ok=True)
            if not os.path.exists(wav): AU.a_wav_mono(op.audio, wav)
            segs, meta = IA.transcribir(op, wav, p["idioma"])
            m, rate = AU.wav_leer(wav)
            escribir(pr.p("audio/transcripcion.json"), dict(segmentos=segs, meta=meta, tramos_voz=AU.tramos_voz(m, rate)))
            pr.d["audio_propio"] = os.path.abspath(op.audio); pr.guardar()
            partes.append("AUDIO PROPIO: la narracion ya esta grabada. Las lineas del guion deben ser EXACTAMENTE estos "
                          "segmentos, en este orden y sin cambiar el texto (uno por linea), repartidos en escenas; decide "
                          "quien dice cada uno (narrador o personaje):\n" +
                          "\n".join(f"{i + 1}. [{s['inicio']:.1f}-{s['fin']:.1f} s] {s['texto']}" for i, s in enumerate(segs)))
        log(f"[0 guion] {op.modelo} escribe el guion…")
        t0 = time.time()
        bruto, meta = IA.llamar(op, [{"text": "\n\n".join(partes)}], SISTEMA_TECNICO if tec else SISTEMA_GUION,
                                CP.esquema_guion_tecnico() if tec else CP.esquema_guion(), 0.7 if tec else 0.8)
        g, av = validar(bruto, p)
        registrar_ia(pr, "guion", meta, avisos=av)
        geo = (CP.medidas_faltantes(bruto) + CP.revisar_geometria(g)) if tec else []
        if geo:                      # una pasada de reparacion antes de gastar renders
            log(f"    {len(geo)} problemas de geometria: " + " | ".join(geo[:4]))
            log("    Gemini corrige la geometria…")
            bruto, meta = IA.llamar(op, [{"text": "\n\n".join(partes) + f"\n\nGUION PROPUESTO:\n{json.dumps(g, ensure_ascii=False)}\n\n"
                                                  "PROBLEMAS DE GEOMETRIA DETECTADOS (corrigelos con cambios minimos y devuelve el guion completo):\n- " + "\n- ".join(geo)}],
                                    SISTEMA_TECNICO, CP.esquema_guion_tecnico(), 0.4)
            g, av2 = validar(bruto, p); av += av2
            quedan = CP.medidas_faltantes(bruto) + CP.revisar_geometria(g)
            registrar_ia(pr, "guion_geometria", meta, problemas=geo, quedan=quedan)
            for q in quedan: log(f"    queda: {q}")
        log(f"    {meta['segundos']} s, {meta.get('tokens_entrada')} tokens de entrada")
    for a in av: log(f"    aviso: {a}")
    archivar(pr.dir, "guion.json"); escribir(pr.p("guion.json"), g)
    pr.registrar("guion", pr.p("guion.json"), escenas=len(g["escenas"]), avisos=av)
    resumen_guion(g)
    return pr

def modo_enriquecer(op, pr=None):
    """Anade al guion actual el workflow visible (datos vivos, pasos del ciclo y comparativa) sin tocar lo demas: Gemini
    propone el guion completo y de el solo se toman esos campos."""
    pr = pr or abrir_o_crear(op); pr.necesita("guion"); p = pr.params
    if p.get("estilo") != "tecnico": raise SystemExit("enriquecer es para el estilo tecnico")
    g = leer(pr.p("guion.json"))
    partes = [{"text": f"VOCABULARIO PERMITIDO\n{CP.vocabulario_tecnico(p)}\n\n{instrucciones_formato(p)}\n\n"
                       f"DESCRIPCION DEL USUARIO:\n{pr.d['descripcion']}\n\nGUION ACTUAL:\n{json.dumps(guion_para_revision(g), ensure_ascii=False)}\n\n"
                       "TAREA: anade el WORKFLOW VISIBLE a este guion: 'ciclo', 'comparativa' y, en cada escena, 'datos', 'paso' y "
                       "'ciclo_rapido', siguiendo las reglas. Usa SOLO piezas que existen y los numeros que ya dice la narracion. "
                       "Copia todo lo demas EXACTAMENTE igual (piezas, lineas, camaras, efectos)."}]
    log(f"[enriquecer] {op.modelo} anade datos vivos, pasos del ciclo y comparativa…")
    bruto, meta = IA.llamar(op, partes, SISTEMA_TECNICO, CP.esquema_guion_tecnico(), 0.4)
    nuevo, _ = validador(pr)(bruto, p)
    g2 = copy.deepcopy(g); g2["ciclo"] = nuevo.get("ciclo") or []; g2["comparativa"] = nuevo.get("comparativa")
    por_id = {e["id"]: e for e in nuevo["escenas"]}
    for e in g2["escenas"]:
        n = por_id.get(e["id"], {}); e["datos"] = n.get("datos", []); e["paso"] = n.get("paso", 0); e["ciclo_rapido"] = n.get("ciclo_rapido", False)
    g2, av = validador(pr)(g2, p)
    registrar_ia(pr, "enriquecer", meta, avisos=av)
    archivar(pr.dir, "guion.json"); escribir(pr.p("guion.json"), g2)
    pr.registrar("guion", pr.p("guion.json"), origen="enriquecer: datos vivos, pasos del ciclo y comparativa", avisos=av)
    log(f"    ciclo: {' > '.join(c['texto'] for c in g2['ciclo'])}")
    for e in g2["escenas"]:
        marcas = ([f"paso {e['paso']}"] if e.get("paso") else []) + (["ciclo rapido"] if e.get("ciclo_rapido") else []) + \
                 [f"{d['etiqueta']}: {d['valor']}" + (f" -> {d['hasta']}" if d.get("hasta") else "") for d in e.get("datos", [])]
        if marcas: log(f"    E{e['id']}: " + " | ".join(marcas))
    if g2.get("comparativa"): c = g2["comparativa"]; log(f"    comparativa (E{c['escena']}): {c['a_etiqueta']} {c['a_valor']:g} / {c['b_etiqueta']} {c['b_valor']:g} -> {c['resultado']}")
    return pr

def datos_modelo(pr):
    return leer(pr.archivo("modelo"))

def texto_partes(datos):
    return "\n".join(f"{q['id']}: '{q['nombre_original']}' (materiales: {q['materiales'] or '-'}), color {q['color']}, "
                     f"tamano {q['bbox'][1][0] - q['bbox'][0][0]:.2f}x{q['bbox'][1][1] - q['bbox'][0][1]:.2f}x{q['bbox'][1][2] - q['bbox'][0][2]:.2f} m, "
                     f"altura {q['bbox'][0][2]:.2f}-{q['bbox'][1][2]:.2f} m" for q in datos["partes"])

def guion_modelo(op, pr):
    p = pr.params; datos = datos_modelo(pr); info = pr.d.get("modelo_3d_info", {})
    desc = op.descripcion or pr.d["descripcion"]
    hojas = [h.get("hoja") for h in pr.d["historial"] if h["etapa"] == "modelo" and h.get("hoja")]
    texto = (f"VOCABULARIO PERMITIDO\n{CP.vocabulario_tecnico(p)}\n\n{instrucciones_formato(p, casos_previos(pr))}\n\nDESCRIPCION DEL USUARIO:\n{desc}\n\n"
             f"MODELO: «{info.get('nombre', '')}» ({info.get('fuente', '')}), {datos['alto']:.2f} m de alto.\nPARTES:\n{texto_partes(datos)}")
    partes = [{"text": texto}] + ([IA.imagen(pr.p(hojas[-1]))] if hojas else [])
    log(f"[0 guion] {op.modelo} agrupa las {len(datos['partes'])} partes del modelo y escribe la explicacion…")
    bruto, meta = IA.llamar(op, partes, SISTEMA_MODELO, CP.esquema_guion_modelo([q["id"] for q in datos["partes"]]), 0.6)
    g, av = CP.validar_guion_modelo(bruto, datos, p)
    registrar_ia(pr, "guion_modelo", meta, avisos=av)
    log(f"    {meta['segundos']} s, {meta.get('tokens_entrada')} tokens de entrada")
    for a in av: log(f"    aviso: {a}")
    archivar(pr.dir, "guion.json"); escribir(pr.p("guion.json"), g)
    pr.registrar("guion", pr.p("guion.json"), escenas=len(g["escenas"]), avisos=av, modelo=True)
    resumen_guion(g)
    return pr

def resumen_guion(g):
    log(f"    «{g['titulo']}» — {g['sinopsis']}")
    if g.get("estilo") == "tecnico":
        log(f"    objeto: {g['objeto']['nombre']} ({len(g['piezas'])} piezas: " + ", ".join(p['id'] for p in g['piezas']) + ")")
        for e in g["escenas"]:
            log(f"    E{e['id']} [{e['camara']['plano']}/{e['camara']['movimiento']}] +{','.join(e['aparecen']) or '-'}  {e['descripcion'][:60]}")
        return
    log(f"    personajes: " + ", ".join(f"{p['nombre']} ({p['tipo']}, voz {p['voz']})" for p in g["personajes"]))
    for e in g["escenas"]:
        log(f"    E{e['id']} [{e['camara']['plano']}/{e['camara']['movimiento']}] {e['descripcion'][:70]}")

# ================================================================ MODOS 1, 2, 4 y efectos (Blender)
def etapa_blender(pr, etapa, script, entrada, nombre, extra=()):
    salida = ruta_nueva(pr.p(nombre))
    if es_tecnico(pr) and etapa in ("objetos", "rig", "animacion", "efectos"):
        script, extra = "b_tecnico.py", ["--etapa", etapa] + list(extra)
    inf = blender(script, ["--proyecto", pr.dir, "--salida", salida] + list(extra), blend=entrada)
    pr.registrar(etapa, salida, informe=inf)
    log(f"    {json.dumps(inf, ensure_ascii=False)[:400]}\n    -> {salida}")
    return inf

def ajustar_maqueta(pr):
    """Estilo tecnico: aplica CP.ajustar_maqueta al guion vigente (mangueras con flujo de al menos largo_flujo, separando las
    peanas, y mangueras que no aparecen antes que lo que unen). Si cambia algo, archiva el guion y escribe el nuevo."""
    if not es_tecnico(pr) or tiene_modelo(pr): return []
    g = leer(pr.p("guion.json")); nuevo, av = CP.ajustar_maqueta(g, pr.params)
    if nuevo != g:
        archivar(pr.dir, "guion.json"); escribir(pr.p("guion.json"), nuevo)
        pr.registrar("guion", pr.p("guion.json"), origen="ajuste de maqueta", avisos=av)
        for a in av: log(f"    maqueta: {a}")
    return av

def textura_ambientcg(id_, res="2K"):
    """Textura PBR de ambientCG (CC0) en descargas/ambientcg/<id>/, una sola vez. Sin red, el tema sigue con su material de reserva."""
    d = os.path.join(CP.DESCARGAS, "ambientcg", id_)
    if glob.glob(os.path.join(d, "*_NormalGL.jpg")): return d
    z = os.path.join(CP.DESCARGAS, "ambientcg", f"{id_}_{res}-JPG.zip")
    try:
        if not os.path.exists(z): descargar(f"https://ambientcg.com/get?file={id_}_{res}-JPG.zip", z)
        os.makedirs(d, exist_ok=True)
        with zipfile.ZipFile(z) as f:
            for n in f.namelist():
                if n.lower().endswith(".jpg") and os.path.basename(n) == n: f.extract(n, d)
        log(f"    ambientCG {id_} (CC0) en {os.path.relpath(d, CP.DESCARGAS)}")
    except (OSError, zipfile.BadZipFile) as e: log(f"    aviso: sin la textura {id_} ({e}); material procedural")
    return d

def modo_objetos(op, pr=None, previa=None):
    pr = pr or abrir_o_crear(op); pr.necesita("guion")
    ajustar_maqueta(pr)
    tema = pr.params.get("tema")
    if es_tecnico(pr) and (CP.TEMAS_TECNICOS.get(tema) or {}).get("blenderkit"):
        import blenderkit as BK                   # materiales de BlenderKit del tema (cobalto): se bajan una vez
        for k, v in BK.bajar_tema(tema).items(): log(f"    BlenderKit {k}: {os.path.relpath(v, CP.DESCARGAS)}")
    for k in ("hormigon_pbr", "normal"):              # texturas con mapa de normales del tema (CC0): se bajan una vez
        tx = es_tecnico(pr) and (CP.TEMAS_TECNICOS.get(tema) or {}).get(k)
        if tx: textura_ambientcg(tx["id"], tx["res"])
    log("[1 objetos] " +("dibujando las piezas, sus versiones de rayos X y el entorno" if es_tecnico(pr) else "dibujando escenarios, elementos y personajes con Grease Pencil"))
    inf = etapa_blender(pr, "objetos", "b_objetos.py", None, "01_objetos.blend", extra=["--previa", previa, "--frames", "1"] if previa else ())
    for a in inf.get("avisos_adornos") or []: log(f"    aviso: {a}")
    return inf

# ================================================================ MODO detalles (estilo tecnico): adornos sobre las piezas
SISTEMA_DETALLES = """Eres el ilustrador de detalles de un video tecnico isometrico dibujado con Grease Pencil. Las piezas ya
estan modeladas con primitivas lisas. Tu trabajo es anadir ADORNOS que las hagan reconocibles y ricas, como una
ilustracion isometrica detallada: pantallas encendidas con iconos, luces LED, rejillas, bahias de rack, tiradores,
tornillos, placas, teclados, franjas de color, carteles con icono encima...

DONDE: cada adorno va en una cara de una pieza. La camara mira desde delante a la izquierda y desde arriba: en cajas y
paneles se ven 'frente' (la mas visible), 'izquierda' y 'arriba'; 'derecha' y 'atras' NO se ven. En cilindros, tubos y
conos, 'lado' (la parte que mira a camara) o 'arriba'; en esferas, 'lado'. u y v son el centro del adorno en la cara
(0-1: u de izquierda a derecha, v de abajo arriba; en 'arriba', v va hacia el fondo); ancho y alto son la fraccion de la
cara que ocupa (0-1). Que no se salga de la cara ni se solape con otro adorno de la misma cara; deja aire alrededor.
Un 'cartel' va siempre en 'arriba' y se levanta sobre la pieza mirando a camara: usalo solo en 3-5 componentes
clave y con el simbolo de lo que es el componente (lambda en una funcion, base_datos en una base de datos...). Una
pantalla con piezas del guion delante (barras, indicadores) lleva icono 'ninguno'.

QUE: el adorno cuenta que es cada pieza (un servidor: ranuras de rack + leds + rejilla + pantalla pequena; una base de
datos: franjas + leds + icono base_datos; una funcion o herramienta: icono o cartel con su simbolo; un control de acceso:
pantalla + boton + cartel con candado o escudo; un portatil: pantalla con icono + teclado; una pantalla de monitorizacion:
pantalla grande con icono 'traza' o 'barras'). Componentes principales: los que pida la densidad; piezas pequenas,
internas o de detalle: 0-2; liquidos, transparentes, mangueras y varillas: ninguno (las mangueras llevan conectores
solos). Las piezas que estan DENTRO de una carcasa solo se ven con rayos X: adornalas poco.
COLOR: de la paleta. Luces y pantallas en lima, menta, cielo, amarillo o rojo (brillan); placas y franjas en un tono que
contraste con la pieza; iconos claros (blanco_hueso) sobre piezas oscuras y oscuros (gris_oscuro) sobre claras.
Si hay IMAGEN DE REFERENCIA, imita su nivel de detalle y el tipo de adornos de cada componente (no su estilo de dibujo:
el dibujo sigue siendo plano con tinta)."""

def piezas_para_detalles(g):
    filas = []
    for p in g["piezas"]:
        med = ", ".join(f"{k}={p[k]:.2f}" for k in CP.MEDIDAS_FORMA.get(p["forma"], ()) if isinstance(p.get(k), (int, float)))
        if p["forma"] == "icono":           # ya viene detallado: solo como contexto
            filas.append(f"- {p['id']}: {p['nombre']} (objeto-icono {p['modelo']} ya detallado, tamano {p['alto']:.2f}; "
                         f"en x={p['x']:.2f} y={p['y']:.2f}; NO admite adornos)"); continue
        caras = ", ".join(CP.CARAS_FORMA.get(p["forma"], [])[:3]) or "ninguna"
        filas.append(f"- {p['id']}: {p['nombre']} ({p['forma']}, {med}; en x={p['x']:.2f} y={p['y']:.2f} z={p['z']:.2f}; "
                     f"{p['color']}, {p['material']}{', dentro de ' + p['padre'] if p.get('padre') else ''}; caras visibles: {caras})")
    return "\n".join(filas)

def adornables(g):
    return [p["id"] for p in g["piezas"] if CP.CARAS_FORMA.get(p["forma"]) and p["material"] not in ("liquido", "transparente")]

def modo_detalles(op, pr=None, completar=None):
    """Adornos con Gemini. completar=True: conserva los que hay y solo pide los de piezas sin adornos (las que anade una revision)."""
    pr = pr or abrir_o_crear(op)
    if not es_tecnico(pr): raise SystemExit("El modo detalles es para el estilo tecnico (--estilo tecnico)")
    pr.necesita("guion"); g = leer(pr.p("guion.json"))
    completar = getattr(op, "completar", False) if completar is None else completar
    datos = leer(pr.archivo("detalles")) if (completar and pr.archivo("detalles") and os.path.exists(pr.archivo("detalles"))) else {}
    previos = datos.get("adornos", []); vistas = set(datos.get("consideradas", [])) | {a["pieza"] for a in previos}
    ids = {p["id"] for p in g["piezas"]}
    conservar = [a for a in previos if a["pieza"] in ids and a["tipo"] != "conector"]
    objetivo = [i for i in adornables(g) if i not in vistas] if completar else adornables(g)    # vistas: ya se pidieron (con o sin adornos)
    if completar and not objetivo:
        log("[detalles] todas las piezas tienen ya sus adornos"); return modo_objetos(op, pr)
    carpeta = ruta_nueva(pr.p("detalles")); os.makedirs(carpeta)
    hay = pr.archivo("detalles") and os.path.exists(pr.archivo("detalles"))
    densidad = getattr(op, "densidad", None) or (leer(pr.archivo("detalles")).get("densidad") if hay else None) or "media"
    densidad = densidad if densidad in CP.DENSIDADES else "media"
    ref = getattr(op, "referencia", None) or pr.d.get("referencia_detalles")
    log(f"[detalles] adornos {'para ' + ', '.join(objetivo) if completar else 'sobre las piezas'} (densidad {densidad}"
        f"{', referencia ' + os.path.basename(ref) if ref else ''})")
    lisas = os.path.join(carpeta, "antes.png")
    blender("b_tecnico.py", ["--etapa", "objetos"] + ([] if completar else ["--sin-adornos", "1"]) + ["--proyecto", pr.dir,
                             "--salida", os.path.join(carpeta, "lisas.blend"), "--previa", lisas.replace("antes", "antes_#"), "--frames", "1"])
    shutil.move(lisas.replace("antes", "antes_1"), lisas); os.remove(os.path.join(carpeta, "lisas.blend"))
    texto = (f"VOCABULARIO PERMITIDO\n{CP.vocabulario_adornos(pr.params)}\n\nDENSIDAD: {densidad} = {CP.DENSIDADES[densidad]}\n\n"
             f"DE QUE TRATA EL VIDEO: {pr.d['descripcion'][:1500]}\n\nPIEZAS (id: nombre, forma y medidas en metros):\n"
             f"{piezas_para_detalles(g)}\n\nLa primera imagen es la maqueta tal como esta ahora"
             + (" (ya con adornos en casi todas las piezas)." if completar else " (piezas lisas)."))
    if CP.tema_tecnico(pr.params)["carteles"] == "todos":
        texto += ("\n\nTEMA: como en la referencia, CADA componente principal (los que estan sobre una peana) lleva su "
                  "'cartel' con el simbolo de lo que es, ademas de sus otros adornos. Las peanas no llevan adornos.")
    if completar:
        texto += ("\n\nCOMPLETAR: las demas piezas ya tienen adornos (abajo). Anade adornos SOLO a estas piezas: "
                  f"{', '.join(objetivo)}. Que sean coherentes con los de piezas parecidas (mismo tipo de cartel, iconos y colores).\n"
                  "ADORNOS EXISTENTES:\n" + "\n".join(f"- {a['pieza']}: {a['tipo']} en {a['cara']}, {a['color']}" + (f", icono {a['icono']}" if a.get("icono") else "")
                                                         for a in conservar))
    partes = [{"text": texto}, IA.imagen(lisas)]
    if ref:
        ext = os.path.splitext(ref)[1].lower(); mime = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp"}.get(ext, "image/png")
        copia = os.path.join(carpeta, "referencia" + ext); shutil.copy2(ref, copia)
        pr.d["referencia_detalles"] = os.path.abspath(ref); pr.guardar()
        partes += [{"text": "IMAGEN DE REFERENCIA: el nivel de detalle y el tipo de adornos que se buscan."}, IA.imagen(copia, mime)]
    if op.ejemplo:
        bruto = {"adornos": []}; log("    (--ejemplo: sin IA, solo conectores)")
    else:
        log(f"    {op.modelo} decide los adornos…")
        bruto, meta = IA.llamar(op, partes, SISTEMA_DETALLES, CP.esquema_adornos(), 0.5)
    lista, av = CP.validar_adornos(bruto, g, params=pr.params)
    if completar:      # se conservan los de antes; de lo nuevo, solo lo de las piezas pedidas (+ conectores de todas las mangueras)
        lista = conservar + [a for a in lista if a["tipo"] == "conector" or (a["pieza"] in objetivo)]
    if not op.ejemplo: registrar_ia(pr, "detalles", meta, avisos=av, adornos=len(lista))
    for a in av[:8]: log(f"    aviso: {a}")
    archivar(pr.dir, "adornos.json")
    escribir(pr.p("adornos.json"), dict(adornos=lista, densidad=densidad, referencia=pr.d.get("referencia_detalles"),
                                        consideradas=sorted((vistas if completar else set()) | set(objetivo))))
    por_tipo = {}
    for a in lista: por_tipo[a["tipo"]] = por_tipo.get(a["tipo"], 0) + 1
    pr.registrar("detalles", pr.p("adornos.json"), adornos=len(lista), por_tipo=por_tipo, carpeta=os.path.relpath(carpeta, pr.dir))
    log(f"    {len(lista)} adornos: " + ", ".join(f"{k} {v}" for k, v in sorted(por_tipo.items(), key=lambda kv: -kv[1])))
    despues = os.path.join(carpeta, "despues_#.png")
    modo_objetos(op, pr, previa=despues)
    despues = despues.replace("#", "1")
    try:
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", lisas, "-i", despues, "-filter_complex",
                        "[0:v]scale=960:-2[a];[1:v]scale=960:-2[b];[a][b]vstack=inputs=2", os.path.join(carpeta, "comparativa.png")],
                       check=True, capture_output=True)
        log(f"    -> {os.path.join(carpeta, 'comparativa.png')}")
    except Exception as e:
        log(f"    (sin comparativa: {e})")
    return lista

def _corto(e):
    """Error de Vertex en una linea: el mensaje, sin el JSON."""
    m = re.search(r'"message": "([^"]+)"', str(e)); return (m.group(1) if m else str(e)).split(". ")[0][:180]

def modo_arte(op, pr=None, rehacer=True):
    """Director de arte (dioramas): modelo 3D de cada pieza y plano de cada escena -> arte.json. Con --sin-ia o --ejemplo, por reglas."""
    pr = pr or abrir_o_crear(op); pr.necesita("guion")
    if not DA.activo(pr.params): raise SystemExit("El modo arte es para los temas de maqueta fotografiada: " + ", ".join(k for k, t in CP.TEMAS_TECNICOS.items() if t.get("foto")))
    g = leer(pr.p("guion.json")); ad = leer(pr.archivo("detalles")).get("adornos", []) if pr.archivo("detalles") and os.path.exists(pr.archivo("detalles")) else []
    base = DA.por_reglas(g, ad)
    if op.ejemplo or getattr(op, "sin_ia", False): datos, av = DA.validar({}, g, base); origen = "reglas"
    else:
        log(f"[arte] {op.modelo} elige el modelo de cada pieza y el plano de cada escena")
        try:
            bruto, meta = IA.llamar(op, [{"text": f"TEMA: {CP.tema_tecnico(pr.params)['desc']}\nFORMATO: {pr.params['orientacion']}\n\n{DA.texto(g, ad)}"}], DA.SISTEMA, DA.esquema(g), 0.4)
            datos, av = DA.validar(bruto, g, base); origen = "ia"; registrar_ia(pr, "arte", meta, avisos=av)
        except IA.ErrorIA as e:
            log(f"    (Gemini fallo: {_corto(e)}; arte por reglas)"); datos, av = DA.validar({}, g, base); origen = "reglas"
    for a in av[:8]: log(f"    aviso: {a}")
    guardar_arte(pr, datos, origen)
    por = {}
    for c in datos["componentes"]: por.setdefault(c["modelo"], []).append(c["pieza"])
    log("    modelos: " + "; ".join(f"{k} ({len(v)})" for k, v in por.items()))
    for e in datos["escenas"]: log(f"    {e['id']:2d}. {e.get('plano', '-'):8s} {e.get('objetivo', '-'):20s} {e.get('movimiento', '-'):8s} {e.get('intencion', '')[:80]}")
    if rehacer: modo_objetos(op, pr)
    return datos

def guardar_arte(pr, datos, origen):
    archivar(pr.dir, "arte.json"); escribir(pr.p("arte.json"), datos); pr.registrar("arte", pr.p("arte.json"), origen=origen, componentes=len(datos["componentes"]), escenas=len(datos["escenas"]))

def modo_rig(op, pr=None):
    pr = pr or abrir_o_crear(op); ent = pr.necesita("objetos")
    log("[2 rig] esqueletos para personajes y elementos")
    inf = etapa_blender(pr, "rig", "b_rig.py", ent, "02_rig.blend")
    if inf.get("desvio_max", 0) > 1e-3: log(f"    AVISO: el rig movio trazos en reposo: {inf.get('desviados')}")
    return inf

def modo_audio(op, pr=None):
    pr = pr or abrir_o_crear(op); pr.necesita("guion")
    g = leer(pr.p("guion.json")); p = pr.params
    audio = op.audio or pr.d.get("audio_propio")
    if audio:
        log(f"[3 audio] sincronizando con tu audio: {audio}")
        pr.d["audio_propio"] = os.path.abspath(audio); pr.guardar()
        t = AU.usar_audio_propio(op, g, p, pr.dir, audio, log=log)
    else:
        log(f"[3 audio] voces {'(silencio, sin red)' if p['voz_narrador'] == CP.VOZ_SILENCIO else 'Gemini TTS ' + p['modelo_tts']}")
        t = AU.generar_tts(op, g, p, pr.dir, log=log)
    archivar(pr.dir, "tiempos.json"); escribir(pr.p("tiempos.json"), t)
    pr.registrar("audio", pr.p("tiempos.json"), duracion=t["duracion"], fotogramas=t["frame_fin"], fuente=t["fuente"])
    log(f"    {t['duracion']:.1f} s, {t['frame_fin']} fotogramas a {t['fps']} fps")
    for e in t["escenas"]: log(f"    E{e['id']}: {e['t0']:.1f}-{e['t1']:.1f} s, {len(e['lineas'])} lineas")
    return t

# ================================================================ paneles con Motion Canvas (estilo tecnico)
SISTEMA_PANELES = """Eres el grafista de un video tecnico vertical para redes. Encima de la maqueta isometrica hay una FRANJA
de datos (fondo oscuro) que explica el workflow con el caso concreto, al estilo de los shorts de divulgacion de las imagenes
de referencia: titulares en MAYUSCULAS muy gruesas que salen palabra a palabra con la voz, la palabra clave en color, y un
visual sencillo con los numeros del caso (contadores monoespaciados, dos cifras enormes enfrentadas, barras que crecen,
lineas punto a punto, rejillas de puntos 'N de cada 100', fichas numeradas de pasos, tarjetas de ventana con un registro de
ejemplo, medidores). Disenas UN panel por cada escena de la lista.

REGLAS
- titular.texto: 2-6 palabras, y SIEMPRE palabras que dice la voz en esa escena (en el mismo orden): asi salen sincronizadas.
  Mejor las del principio de la frase y la idea clave ('SE TRABA', 'SOBRA NECTAR', 'VENDES DEMASIADO BARATO').
  titular.clave: 1-2 de esas palabras, las que llevan el color. titular.color: bueno (lima: mejora, acierto), problema (rojo:
  perdida, fallo, bloqueo), espera (azul: estado, referencia, en curso), neutro. bloque=true solo para un golpe fuerte
  (un bloqueo, un fallo), como mucho en 2 escenas.
- visual: el que mejor ensena los DATOS de la escena (los del guion: datos, caso, comparativa, ciclo). NUNCA inventes cifras:
  cada numero que pongas tiene que estar en el guion (si no, el panel se descarta). Las curvas de 'linea' son la forma de
  una tendencia (sus puntos no se muestran como cifras).
  * contador: un dato que cambia (valor -> hasta) o uno solo muy importante.
  * cifras: dos datos que se comparan (minimo/maximo, antes/despues, quedan/faltan).
  * tarjeta: el EJEMPLO concreto del caso como un registro (titulo tipo nombre de archivo 'registro-0042.json'; 2-4 lineas
    'clave: valor' con valores del guion). Usala cuando la escena presenta el caso o un estado que no es un numero.
  * pasos: escenas que explican un paso del ciclo o el ciclo rapido (no rellenes nada: sale del guion).
  * barras: la comparativa final (ya viene del guion), u otra comparacion de 2-4 cantidades del guion.
  * unidades, medidor, cola, linea: cuando el dato es una proporcion, un porcentaje, una cola o una tendencia.
  * ninguno: solo titular (el gancho, frases sin datos).
- Varia los visuales: no repitas el mismo tipo en mas de 3 escenas seguidas.
- pieza: el id de la pieza de la maqueta de la que habla el panel (se resalta abajo).
- color de items y visual: misma semantica que el titular.
- Textos cortos: etiquetas de 1-3 palabras, titulos de 2-5.
Devuelve solo el JSON del esquema."""

def texto_para_paneles(g, t, ids):
    filas = []
    tes = {te["id"]: te for te in t["escenas"]}
    for e in g["escenas"]:
        if e["id"] not in ids: continue
        voz = " ".join(l["texto"] for l in (tes.get(e["id"]) or e).get("lineas", []))
        datos = "; ".join(f"{d['etiqueta']}={d['valor']}" + (f" -> {d['hasta']}" if d.get("hasta") else "") + f" ({d['color']}, en {d['pieza']})"
                          for d in e.get("datos") or [])
        extra = (f" | paso del ciclo {e['paso']}" if e.get("paso") else "") + (" | CICLO RAPIDO" if e.get("ciclo_rapido") else "")
        filas.append(f"- escena {e['id']}: VOZ: «{voz}» | DATOS: {datos or 'ninguno'}{extra} | resalta: {', '.join(e.get('resaltar') or [])}")
    c = g.get("comparativa")
    return (f"CASO: {g.get('caso', '')}\nGANCHO (escena 1, el titular es su texto de pantalla): {json.dumps(g.get('gancho'), ensure_ascii=False)}\n"
            f"CICLO: {' > '.join(str(i) + '. ' + x['texto'] for i, x in enumerate(g.get('ciclo') or [], 1)) or 'no hay'}\n"
            f"COMPARATIVA: {json.dumps(c, ensure_ascii=False) if c else 'no hay'}\n"
            f"PIEZAS: {', '.join(p['id'] + ' (' + p['nombre'] + ')' for p in g['piezas'])}\n\n"
            f"ESCENAS CON PANEL:\n" + "\n".join(filas) +
            f"\n\nCATALOGO DE VISUALES: " + "; ".join(f"{k}: {v}" for k, v in CP.TIPOS_VISUAL.items()))

REFERENCIAS_PANELES = [os.path.join(COMIC, "referencias", d, "hoja_1.png") for d in ("yt_pNu03D7n4jQ", "yt_HkNCz3d31To")]

def modo_paneles(op, pr=None):
    """Paneles de datos con Motion Canvas: diseno (Gemini o reglas) -> paneles.json -> motion.json -> PNG con alfa."""
    pr = pr or abrir_o_crear(op)
    if not es_tecnico(pr) or not CP.paneles_activos(pr.params):
        log("[paneles] solo para el estilo tecnico con --paneles-mc 1"); return None
    pr.necesita("guion"); pr.necesita("audio")
    g = leer(pr.p("guion.json")); t = leer(pr.p("tiempos.json"))
    ids = CP.escenas_con_panel(g, pr.params)
    if not ids:
        log("[paneles] ninguna escena con datos: sin paneles"); return None
    solo_render = getattr(op, "solo_render", False) and os.path.exists(pr.p("paneles.json"))
    if solo_render:
        diseno = leer(pr.p("paneles.json")); paneles, av = CP.validar_paneles(diseno, g, pr.params); origen = diseno.get("origen", "?")
        log(f"[paneles] reutilizo paneles.json ({len(paneles)} paneles)")
    elif op.ejemplo or getattr(op, "sin_ia", False):
        paneles, av, origen = CP.paneles_por_reglas(g, pr.params), [], "reglas"
        log(f"[paneles] {len(paneles)} paneles por reglas (sin IA)")
    else:
        log(f"[paneles] {op.modelo} disena {len(ids)} paneles…")
        partes = [{"text": texto_para_paneles(g, t, ids)}]
        for r in REFERENCIAS_PANELES:
            if os.path.exists(r): partes += [{"text": "REFERENCIA DE ESTILO (hoja de fotogramas de un short):"}, IA.imagen(r)]
        try:
            bruto, meta = IA.llamar(op, partes, SISTEMA_PANELES, CP.esquema_paneles(), 0.6)
            paneles, av = CP.validar_paneles(bruto, g, pr.params); origen = "gemini"
            registrar_ia(pr, "paneles", meta, avisos=av, paneles=len(paneles))
        except IA.ErrorIA as e:
            log(f"    (Gemini fallo: {e}; paneles por reglas)")
            paneles, av, origen = CP.paneles_por_reglas(g, pr.params), [], "reglas"
    for a in av[:10]: log(f"    aviso: {a}")
    if not solo_render:
        archivar(pr.dir, "paneles.json"); escribir(pr.p("paneles.json"), dict(origen=origen, paneles=paneles))
    for p in paneles: log(f"    E{p['escena']}: {p['visual']['tipo']:9s} «{p['titular']['texto']}»")
    carpeta = ruta_nueva(pr.p("paneles/fotogramas")); os.makedirs(carpeta)
    motion = PM.construir_motion(g, t, paneles, pr.params)
    ruta_m = os.path.join(carpeta, "motion.json"); escribir(ruta_m, motion)
    log(f"    Motion Canvas: {motion['frames']} fotogramas {motion['ancho']}x{motion['alto']} (banda {motion['banda']['w']}x{motion['banda']['h']})")
    inf = PM.renderizar(ruta_m, carpeta, log=log)
    pr.registrar("paneles", carpeta, paneles=len(paneles), origen=origen, fotogramas=inf["fotogramas"], segundos=inf["segundos"])
    log(f"    {inf['fotogramas']} PNG en {inf['segundos']} s -> {carpeta}")
    return carpeta

def modo_subtitulos(op, pr=None):
    """Subtitulos con Motion Canvas: bloques de 3-6 palabras desde tiempos.json -> motion.json -> PNG con alfa, y .srt."""
    pr = pr or abrir_o_crear(op)
    if not CP.subtitulos_activos(pr.params):
        log("[subtitulos] desactivados (--subtitulos 0)"); return None
    pr.necesita("audio")
    t = leer(pr.p("tiempos.json"))
    bl = SM.bloques(t, pr.params)
    if not bl:
        log("[subtitulos] el audio no tiene lineas: sin subtitulos"); return None
    carpeta = ruta_nueva(pr.p("subtitulos/fotogramas")); os.makedirs(carpeta)
    escribir(os.path.join(carpeta, "bloques.json"), dict(fps=t["fps"], bloques=bl))
    with open(os.path.join(carpeta, "subtitulos.srt"), "w", encoding="utf-8") as f: f.write(SM.srt(bl, t["fps"]))
    motion = SM.construir_motion(t, pr.params, bl)
    ruta_m = os.path.join(carpeta, "motion.json"); escribir(ruta_m, motion)
    z = motion["subtitulos"]
    log(f"[subtitulos] {len(bl)} bloques, letra {z['fs']} px, centro en y={z['y']} de {motion['alto']} (Motion Canvas)")
    inf = PM.renderizar(ruta_m, carpeta, log=log)
    pr.registrar("subtitulos", carpeta, bloques=len(bl), fotogramas=inf["fotogramas"], segundos=inf["segundos"])
    log(f"    {inf['fotogramas']} PNG en {inf['segundos']} s -> {carpeta}")
    return carpeta

def subtitulos_vigentes(pr):
    """Carpeta de PNG de los subtitulos si el proyecto los usa (parametro y etapa hecha), o None."""
    if not CP.usa_subtitulos(pr.d, pr.params): return None
    a = pr.archivo("subtitulos")
    return a if a and os.path.isdir(a) else None

def paneles_vigentes(pr):
    """Carpeta de PNG de los paneles si el proyecto los usa (parametro y etapa hecha), o None."""
    if not (es_tecnico(pr) and CP.usa_paneles(pr.d, pr.params)): return None
    a = pr.archivo("paneles")
    return a if a and os.path.isdir(a) else None

def modo_animacion(op, pr=None):
    pr = pr or abrir_o_crear(op); ent = pr.necesita("rig"); pr.necesita("audio")
    log("[4 animacion] personajes, escenografia y camara al ritmo del audio")
    return etapa_blender(pr, "animacion", "b_animacion.py", ent, "04_animacion.blend")

def modo_efectos(op, pr=None):
    pr = pr or abrir_o_crear(op); ent = pr.necesita("animacion")
    log("[efectos] bocadillos, cartelas, onomatopeyas y lineas de accion")
    return etapa_blender(pr, "efectos", "b_efectos.py", ent, "04b_efectos.blend")

# ================================================================ previa + revision
SISTEMA_REVISION = SISTEMA_GUION + """

AHORA ERES TAMBIEN EL REVISOR. Recibes el guion aplicado y un fotograma clave (al 60 %) de cada escena, en orden.
Evalua: que los personajes se vean bien (encuadre, que nada los tape, que no queden fuera de cuadro), que la
composicion y el color funcionen, que bocadillos y efectos no tapen lo importante, y que cada imagen cuente lo que
dice su escena. Si algo falla, devuelve en 'guion' el guion COMPLETO corregido con cambios minimos (x de personajes y
elementos, filas de profundidad, planos y objetivos de camara, acciones, efectos, colores). Conserva ids y el texto de
las lineas salvo que sea incoherente (cambiar texto obliga a regenerar voces). Si todo esta bien, cumple=true y no
devuelvas guion."""

def esquema_revision(tec=False):
    return {"type": "OBJECT", "properties": {
        "problemas": {"type": "ARRAY", "items": {"type": "STRING"}}, "puntuacion": {"type": "INTEGER", "minimum": 0, "maximum": 10},
        "cumple": {"type": "BOOLEAN"}, "guion": CP.esquema_guion_tecnico() if tec else CP.esquema_guion()},
        "required": ["problemas", "puntuacion", "cumple"], "propertyOrdering": ["problemas", "puntuacion", "cumple", "guion"]}

def render_previa(pr, n):
    ent = pr.necesita("efectos"); carpeta = pr.p(f"previa/iter_{n}")
    if os.path.exists(carpeta): carpeta = ruta_nueva(carpeta)
    inf = blender("b_render.py", ["--proyecto", pr.dir, "--fotogramas", "auto", "--carpeta", carpeta, "--calidad", "previa"] + (["--metricas", "1"] if DA.activo(pr.params) else []), blend=ent)
    hoja = os.path.join(carpeta, "hoja.png")
    imgs = [i["png"] for i in inf.get("imagenes", [])]
    capas = [c for c in (paneles_vigentes(pr), subtitulos_vigentes(pr)) if c]
    if capas:                     # paneles y subtitulos de Motion Canvas encima de cada fotograma (como saldran en el video)
        con = []
        for i in inf.get("imagenes", []):
            img = i["png"]; destino = i["png"].replace(".png", "_mc.png")
            for c in capas:                # ffmpeg no puede escribir encima de su entrada: pasa por un temporal
                png = PM.fotograma_png(c, i["fotograma"])
                if png:
                    PM.superponer(img, png, destino + ".tmp.png"); os.replace(destino + ".tmp.png", destino); img = destino
            con.append(img)
        imgs = con
    try:
        cols = 3 if len(imgs) > 4 else 2
        filtro = "".join(f"[{i}:v]scale=640:-2[v{i}];" for i in range(len(imgs)))
        filas = (len(imgs) + cols - 1) // cols
        lay = "|".join(f"{'+'.join(['w0'] * (i % cols)) or '0'}_{'+'.join(['h0'] * (i // cols)) or '0'}" for i in range(len(imgs)))
        if len(imgs) > 1:
            subprocess.run(["ffmpeg", "-v", "error", "-y"] + sum([["-i", i] for i in imgs], []) +
                           ["-filter_complex", f"{filtro}{''.join(f'[v{i}]' for i in range(len(imgs)))}xstack=inputs={len(imgs)}:layout={lay}:fill=white", hoja],
                           check=True, capture_output=True)
    except Exception as e:
        log(f"    (sin hoja de contactos: {e})")
    escribir(os.path.join(carpeta, "imagenes.json"), inf.get("imagenes", []))
    return imgs, carpeta, hoja

def medir_previa(pr, carpeta):
    """Fallos medidos de la previa: (graves, leves) como [(escena, texto)], sin contar paneles ni subtitulos en los pixeles."""
    g = leer(pr.p("guion.json")); arte = {e["id"]: e for e in (leer(pr.archivo("arte")) if pr.archivo("arte") else {}).get("escenas", [])}; G, L = [], []
    vert = pr.params.get("orientacion") == "vertical"; con = set(CP.escenas_con_panel(g, pr.params)) if paneles_vigentes(pr) else set(); esc = {e["id"]: e for e in g["escenas"]}
    z = CP.zona_subtitulos(pr.params) if subtitulos_vigentes(pr) else None; h = CP.resolucion(pr.params)[1]
    for i in leer(os.path.join(carpeta, "imagenes.json")):
        if "metricas" not in i: continue
        e = esc[i["escena"]]; e = dict(e, camara=dict(e["camara"], **{k: v for k, v in arte.get(e["id"], {}).items() if k in ("plano", "objetivo", "objetivos")}))
        zonas = dict(panel=CP.tam_panel(pr.params) if vert and e["id"] in con else 0.0)
        if z: zonas["subtitulos"] = (1 - (z["y"] + z["alto"] / 2) / h, 1 - (z["y"] - z["alto"] / 2) / h)
        gr, le = DA.fallos(e, i["metricas"], DA.pixeles(i["png"]), zonas); G += [(e["id"], t) for t in gr]; L += [(e["id"], t) for t in le]
    return G, L

def previa_arte(op, pr):
    """Previa de los dioramas: mide cada fotograma, Gemini puntua con rubrica y referencia, y se corrige arte.json (camara y
    modelos), no el guion. La nota tiene el techo de los fallos medidos; una correccion que empeora se deshace."""
    iteraciones = max(1, op.iteraciones); mejor = None
    for n in range(1, iteraciones + 1):
        log(f"[previa] iteracion {n}: un fotograma por escena, con medidas"); imgs, carpeta, hoja = render_previa(pr, n); pr.registrar("previa", carpeta, imagenes=len(imgs))
        g = leer(pr.p("guion.json")); G, L = medir_previa(pr, carpeta); ns = len(g["escenas"])
        log(f"    {len(imgs)} imagenes en {carpeta}  (hoja: {hoja})\n    medidas: {len(G)} fallos graves y {len(L)} leves (techo de nota {DA.techo(G, L, ns)})")
        for i, t in (G + L)[:14]: log(f"      - escena {i}: {t}")
        arte = leer(pr.archivo("arte")) if pr.archivo("arte") else DA.validar({}, g, DA.por_reglas(g))[0]
        if op.sin_revision or op.ejemplo:
            escribir(os.path.join(carpeta, "revision.json"), dict(graves=G, leves=L, techo=DA.techo(G, L, ns))); return
        ref = CP.tema_tecnico(pr.params).get("referencia_revision"); ref = os.path.join(COMIC, "referencias", ref) if ref else None
        medidos = "\n".join(f"- escena {i} [{'GRAVE' if (i, t) in G else 'leve'}]: {t}" for i, t in G + L) or "- ninguno"
        partes = [{"text": f"TEMA: {CP.tema_tecnico(pr.params)['desc']}\n\n{DA.texto(g)}\n\nARTE APLICADO\n{json.dumps(arte, ensure_ascii=False)}\n\nRUBRICA\n"
                           + "\n".join(f"- {k}: {v}" for k, v in DA.RUBRICA.items()) + f"\n\nFALLOS MEDIDOS\n{medidos}\n\n"
                           + ("La franja de datos de arriba y los subtitulos son capas de Motion Canvas: su texto no sale de aqui.\n" if paneles_vigentes(pr) else "")
                           + ("La PRIMERA imagen es la REFERENCIA de acabado (no es una escena: compara nivel, no contenido). " if ref else "") + f"Siguen {len(imgs)} imagenes, una por escena y en orden."}]
        if ref and os.path.exists(ref): partes.append(IA.imagen(ref, "image/png" if ref.endswith("png") else "image/jpeg"))
        log(f"    revision de {op.modelo}…")
        try: rev, meta = IA.llamar(op, partes + [IA.imagen(i) for i in imgs], DA.SISTEMA_REVISION, DA.esquema_revision(g), 0.2)
        except IA.ErrorIA as e:                              # sin Gemini siguen valiendo las medidas: se corrigen los fallos graves por reglas
            log(f"    (Gemini fallo: {_corto(e)}; sin nota, solo medidas)"); escribir(os.path.join(carpeta, "revision.json"), dict(graves=G, leves=L, techo=DA.techo(G, L, ns), error=_corto(e)))
            nuevo = DA.validar(dict(escenas=DA.arreglo_por_reglas(g, arte, G)), g, arte)[0] if G else arte
            if nuevo == arte or n == iteraciones: return
            guardar_arte(pr, nuevo, f"medidas {n}"); reconstruir_imagen(op, pr); continue
        fin = DA.nota_final(rev, G, L, ns); rev.update(fin, graves=G, leves=L); escribir(os.path.join(carpeta, "revision.json"), rev)
        registrar_ia(pr, "revision", meta, iteracion=n, problemas=rev.get("problemas"), notas=rev.get("notas"), puntuacion=fin["nota"])
        log(f"    nota {fin['nota']}/10 (techo {fin['techo']}), cumple={fin['cumple']}: " + ", ".join(f"{k} {v:g}" for k, v in rev["notas"].items()))
        for p in rev.get("problemas", [])[:10]: log(f"      - escena {p['escena']} ({p['gravedad']}): {p['defecto']} -> {p['arreglo']}")
        if rev.get("cambio_guion"): log(f"    propuesta para el guion (no se aplica sola): {rev['cambio_guion']}")
        if mejor and fin["nota"] < mejor[0]:
            log(f"    la correccion empeoro ({fin['nota']} < {mejor[0]}): vuelvo al arte anterior"); guardar_arte(pr, mejor[1], "restaurado"); reconstruir_imagen(op, pr); return
        mejor = (fin["nota"], arte)
        if fin["cumple"]: return
        cambio = rev.get("arte") or {}; tocadas = {e.get("id") for e in cambio.get("escenas") or []}
        cambio["escenas"] = (cambio.get("escenas") or []) + [e for e in DA.arreglo_por_reglas(g, arte, G) if e["id"] not in tocadas]
        nuevo, av = DA.validar(cambio, g, arte)
        for a in av[:6]: log(f"    aviso: {a}")
        if nuevo == arte: log("    sin cambios de arte que aplicar"); return
        if n == iteraciones:
            escribir(os.path.join(carpeta, "arte_propuesto.json"), nuevo); log(f"    (ultima iteracion: la propuesta queda en {carpeta}/arte_propuesto.json sin aplicar)"); return
        guardar_arte(pr, nuevo, f"revision {n}"); log("    aplicado el arte corregido; rehago la imagen (voces, paneles y subtitulos no cambian)"); reconstruir_imagen(op, pr)

def reconstruir_imagen(op, pr):
    modo_objetos(op, pr); modo_rig(op, pr); modo_animacion(op, pr); modo_efectos(op, pr)

def reconstruir(op, pr):
    if es_tecnico(pr) and pr.archivo("detalles") and not op.ejemplo and not getattr(op, "sin_detalles", False):
        modo_detalles(op, pr, completar=True)      # adornos para las piezas que haya anadido la revision (y objetos)
    else: modo_objetos(op, pr)
    modo_rig(op, pr)
    modo_audio(op, pr)            # las voces sin cambios salen de la cache (no se vuelven a pagar)
    if es_tecnico(pr) and CP.paneles_activos(pr.params): modo_paneles(op, pr)     # los paneles siguen al guion y al audio
    if CP.subtitulos_activos(pr.params): modo_subtitulos(op, pr)
    modo_animacion(op, pr); modo_efectos(op, pr)

def modo_previa(op, pr=None):
    pr = pr or abrir_o_crear(op)
    if es_tecnico(pr) and DA.activo(pr.params) and not tiene_modelo(pr): return previa_arte(op, pr)
    iteraciones = max(1, op.iteraciones)
    mejor = None                  # (puntuacion, guion): una correccion que empeora se deshace
    for n in range(1, iteraciones + 1):
        log(f"[previa] iteracion {n}: un fotograma por escena")
        imgs, carpeta, hoja = render_previa(pr, n)
        log(f"    {len(imgs)} imagenes en {carpeta}" + (f"  (hoja: {hoja})" if os.path.exists(hoja) else ""))
        pr.registrar("previa", carpeta, imagenes=len(imgs))
        if op.sin_revision or op.ejemplo: return
        g = leer(pr.p("guion.json"))
        log(f"    revision de {op.modelo}…")
        partes = [{"text": f"VOCABULARIO PERMITIDO\n{CP.vocabulario_tecnico(pr.params) if es_tecnico(pr) else CP.vocabulario_texto()}\n\n{instrucciones_formato(pr.params)}\n\n"
                           f"DESCRIPCION ORIGINAL: {pr.d['descripcion']}\n\nGUION APLICADO (ya validado: sin las medidas que cada forma no usa "
                           f"y sin campos internos; no lo cuentes como fallo):\n{json.dumps(guion_para_revision(g), ensure_ascii=False)}\n\n"
                           + (("COMPROBACIONES AUTOMATICAS DE GEOMETRIA:\n- " + "\n- ".join(CP.revisar_geometria(g)) + "\n\n") if es_tecnico(pr) and CP.revisar_geometria(g) else "")
                           + ("LA FRANJA DE DATOS (arriba en vertical, columna izquierda en horizontal) es el panel de Motion Canvas: "
                              "revisa que se lea y no tape la maqueta, pero sus textos salen de paneles.json, no del guion.\n\n"
                              if paneles_vigentes(pr) else "")
                           + f"Siguen {len(imgs)} imagenes: la imagen i es la escena i."}] + [IA.imagen(i) for i in imgs]
        if tiene_modelo(pr):
            dm = datos_modelo(pr)
            partes[0]["text"] += f"\n\nPARTES DEL MODELO:\n{texto_partes(dm)}"
            esq = esquema_revision(True); esq["properties"]["guion"] = CP.esquema_guion_modelo([q["id"] for q in dm["partes"]])
            rev, meta = IA.llamar(op, partes, SISTEMA_REVISION_MODELO, esq, 0.3)
        else:
            rev, meta = IA.llamar(op, partes, SISTEMA_REVISION_TECNICO if es_tecnico(pr) else SISTEMA_REVISION, esquema_revision(es_tecnico(pr)), 0.3)
        registrar_ia(pr, "revision", meta, iteracion=n, problemas=rev.get("problemas"), puntuacion=rev.get("puntuacion"))
        log(f"    puntuacion {rev.get('puntuacion')}/10, cumple={rev.get('cumple')}")
        for pb in rev.get("problemas", [])[:8]: log(f"      - {pb}")
        escribir(os.path.join(carpeta, "revision.json"), rev)
        punt = rev.get("puntuacion") or 0
        if mejor is not None and punt < mejor[0]:
            log(f"    la correccion empeoro ({punt} < {mejor[0]}): vuelvo al guion de {mejor[0]}/10 y lo reconstruyo")
            archivar(pr.dir, "guion.json"); escribir(pr.p("guion.json"), mejor[1])
            pr.registrar("guion", pr.p("guion.json"), origen=f"restaurado (mejor puntuacion {mejor[0]})")
            reconstruir(op, pr)
            return
        mejor = (punt, g)
        if rev.get("cumple") or not rev.get("guion") or n == iteraciones:
            if not rev.get("cumple") and rev.get("guion") and n == iteraciones:
                escribir(os.path.join(carpeta, "guion_propuesto.json"), validador(pr)(rev["guion"], pr.params)[0])
                log(f"    (ultima iteracion: la propuesta queda en {carpeta}/guion_propuesto.json sin aplicar)")
            return
        nuevo, av = validador(pr)(rev["guion"], pr.params)
        cambia_audio = [[(l["quien"], l["texto"], l["emocion"]) for l in e["lineas"]] for e in nuevo["escenas"]] != \
                       [[(l["quien"], l["texto"], l["emocion"]) for l in e["lineas"]] for e in g["escenas"]]
        archivar(pr.dir, "guion.json"); escribir(pr.p("guion.json"), nuevo)
        pr.registrar("guion", pr.p("guion.json"), origen=f"revision {n}", avisos=av)
        log(f"    aplicado el guion corregido ({'con' if cambia_audio else 'sin'} cambios de audio); rehaciendo 1-4")
        reconstruir(op, pr)

# ================================================================ MODO 5 render y montaje
def modo_render(op, pr=None):
    pr = pr or abrir_o_crear(op); ent = pr.necesita("efectos")
    w, h, pct = CP.resolucion(pr.params)
    motor = (CP.tema_tecnico(pr.params).get("motor") if es_tecnico(pr) else None) or pr.params.get("motor", "eevee")
    log(f"[5 render] {'Cycles (GPU)' if motor == 'cycles' else 'EEVEE'} {w * pct // 100}x{h * pct // 100}, {pr.params['fps']} fps")
    video = ruta_nueva(pr.p("render/animacion.mp4")); vin = ruta_nueva(pr.p("render/vinetas"))
    # sin limite de tiempo: un video largo en Cycles pasa de 2 h (el limite de las demas llamadas a Blender) y, si se corta,
    # el MP4 a medias no se puede leer (le falta el indice) y se pierde todo
    inf = blender("b_render.py", ["--proyecto", pr.dir, "--video", video, "--vinetas", vin], blend=ent, timeout=None)
    pr.registrar("render", video, vinetas=os.path.relpath(vin, pr.dir), informe=inf)
    pr.d["vinetas"] = os.path.relpath(vin, pr.dir); pr.guardar()
    log(f"    {inf.get('fotogramas')} fotogramas en {inf['_segundos']} s\n    -> {video}")
    return video

def modo_montaje(op, pr=None):
    pr = pr or abrir_o_crear(op); video = pr.necesita("render")
    vin = pr.p(pr.d.get("vinetas", "render/vinetas"))
    final = ruta_nueva(pr.p("final/final.mp4")); pagina = ruta_nueva(pr.p("final/pagina_comic.png"))
    log("[montaje] cartelas, video final y pagina de comic")
    pan = paneles_vigentes(pr); sub = subtitulos_vigentes(pr)
    marca_args = []
    if MA.activa(pr.params):            # logo en la esquina y cierre de marca (reglas de la guia del kit)
        t = leer(pr.p("tiempos.json")); p_ = pr.params
        creditos = " · ".join(x for x in ["Blender 5.2" + (" · Cycles" if (CP.tema_tecnico(p_).get("motor") if es_tecnico(pr) else p_.get("motor")) == "cycles" else ""),
                                            "Archivo Black (OFL)", "Motion Canvas (MIT)" if (pan or sub) else "",
                                            "Voces Gemini TTS" if t.get("fuente") == "tts" else ""] if x)
        capa = MA.capa_esquina(p_, ruta_nueva(pr.p("marca/logo_esquina.png")))
        cierre = MA.cartela_cierre(p_, ruta_nueva(pr.p("marca/cierre.png")), web=p_.get("web_marca", ""), creditos=creditos)
        marca_args = ["--logo", capa["ruta"], "--cierre", cierre]
        log(f"    marca: logo {capa['ancho']}x{capa['alto']} px abajo a la derecha y cierre con {p_.get('web_marca', '')}")
    if pan: log(f"    paneles de Motion Canvas: {os.path.relpath(pan, pr.dir)}")
    if sub: log(f"    subtitulos de Motion Canvas: {os.path.relpath(sub, pr.dir)}")
    inf = blender("b_montaje.py", ["--proyecto", pr.dir, "--video", video, "--vinetas", vin, "--salida", ruta_nueva(pr.p("06_montaje.blend")),
                                   "--final", final, "--pagina", pagina] + (["--paneles", pan] if pan else []) + (["--subtitulos", sub] if sub else []) + marca_args)
    srt = None
    if sub and os.path.exists(os.path.join(sub, "bloques.json")):    # .srt con el mismo nombre que el video (desfase de la cartela)
        b = leer(os.path.join(sub, "bloques.json")); srt = os.path.splitext(final)[0] + ".srt"
        with open(srt, "w", encoding="utf-8") as f: f.write(SM.srt(b["bloques"], b["fps"], int(inf.get("inicio_video", 1)) - 1))
        inf["srt"] = srt
    gif = ruta_nueva(pr.p("final/animacion.gif"))
    if (pan or sub) and os.path.exists(final): video = final  # el GIF con paneles y subtitulos (animacion.mp4 no los lleva)
    ancho = 480 if pr.params["orientacion"] == "horizontal" else 270
    try:
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", video, "-vf",
                        f"fps=12,scale={ancho}:-2:flags=lanczos,split[a][b];[a]palettegen=max_colors=128[p];[b][p]paletteuse=dither=bayer",
                        gif], check=True, capture_output=True)
        inf["gif"] = gif
    except Exception as e:
        log(f"    (sin GIF: {e})")
    pr.registrar("montaje", final, pagina=os.path.relpath(pagina, pr.dir), gif=os.path.relpath(gif, pr.dir) if inf.get("gif") else None,
                 srt=os.path.relpath(srt, pr.dir) if srt else None)
    log(f"    -> {final}\n    -> {pagina}" + (f"\n    -> {gif}" if inf.get("gif") else "") + (f"\n    -> {srt}" if srt else ""))
    return inf

# ================================================================ MODOS miniatura y publicacion (difusion en redes)
SISTEMA_MINIATURA = """Eres el disenador de miniaturas (thumbnails) de videos cortos de divulgacion para managers y directivos
(LinkedIn, YouTube Shorts, Reels, TikTok, YouTube). La miniatura se ve en un movil, pequena, entre muchas otras: tiene que
parar el pulgar en un segundo. Va sobre un render de la maqueta del video: tu solo escribes el TEXTO.
Disena 3 VARIANTES con enfoques distintos:
- 'dolor': lo que pierde o arriesga el espectador (dinero, tiempo, clientes);
- 'cifra': el resultado medible del caso;
- 'curiosidad': una pregunta o un contraste que pide el clic.
REGLAS
- titular: 2-4 palabras (5 como mucho), en espanol, directas, que se lean de lejos. Sin hashtags ni emojis.
- clave: 1-2 palabras del titular (tal cual aparecen) que van en color.
- cifra: UNA cifra que este en el guion, con su signo y unidad tal como se dice ('+15 %', '180', '400 €'), o vacia. NUNCA
  inventes cifras: si no esta en la lista de cifras permitidas, deja la cifra vacia.
- etiqueta: 1-3 palabras que explican la cifra ('mas ingresos'); vacia si no hay cifra.
- color: 'bueno' (mejora, ganancia), 'problema' (perdida, riesgo) o 'espera' (pregunta, estado).
- Nada de clickbait enganoso: lo que promete la miniatura lo cuenta el video.
Devuelve solo el JSON del esquema."""

SISTEMA_RANKING_MINIATURAS = """Eres analista de rendimiento de contenido en redes (LinkedIn y video corto vertical) para una audiencia de
managers y directivos. Recibes 3 miniaturas del mismo video (la imagen i es la variante i). Ordenalas por la probabilidad de
que el publico objetivo haga clic (CTR) viendolas pequenas en el movil, y explica en una frase por que, con una mejora
concreta para cada una. Devuelve solo el JSON del esquema."""

def esquema_miniaturas():
    var = {"type": "OBJECT", "properties": {
        "enfoque": {"type": "STRING", "enum": ["dolor", "cifra", "curiosidad"]}, "titular": {"type": "STRING"},
        "clave": {"type": "ARRAY", "items": {"type": "STRING"}}, "cifra": {"type": "STRING"}, "etiqueta": {"type": "STRING"},
        "color": {"type": "STRING", "enum": ["bueno", "problema", "espera"]}},
        "required": ["enfoque", "titular", "clave", "cifra", "etiqueta", "color"]}
    return {"type": "OBJECT", "properties": {"variantes": {"type": "ARRAY", "items": var, "minItems": 3, "maxItems": 3}},
            "required": ["variantes"]}

def esquema_ranking():
    nota = {"type": "OBJECT", "properties": {"variante": {"type": "INTEGER"}, "puntuacion": {"type": "INTEGER", "minimum": 0, "maximum": 10},
                                             "motivo": {"type": "STRING"}, "mejora": {"type": "STRING"}},
            "required": ["variante", "puntuacion", "motivo", "mejora"]}
    return {"type": "OBJECT", "properties": {"orden": {"type": "ARRAY", "items": {"type": "INTEGER"}},
                                             "notas": {"type": "ARRAY", "items": nota}}, "required": ["orden", "notas"]}

def cifra_valida(cifra, g):
    n = CP.numero_texto(cifra or "")
    return bool(n) and abs(n[1]) in CP.numeros_guion(g)

def miniaturas_por_reglas(g):
    """Sin IA: el texto de pantalla del gancho (dolor), el resultado de la comparativa (cifra) y el titulo (curiosidad)."""
    c = g.get("comparativa") or {}; gan = g.get("gancho") or {}
    res = str(c.get("resultado") or "").strip()
    def corto(t, n=4): return " ".join(str(t or "").replace("¿", "").replace("?", "").split()[:n])
    return [dict(enfoque="dolor", titular=corto(gan.get("texto_pantalla") or g.get("titulo")), clave=[], cifra="", etiqueta="", color="problema"),
            dict(enfoque="cifra", titular=corto(c.get("titulo") or g.get("titulo")), clave=[], cifra=res if cifra_valida(res, g) else "",
                 etiqueta="resultado" if res else "", color="bueno"),
            dict(enfoque="curiosidad", titular=corto(g.get("titulo")), clave=[], cifra="", etiqueta="", color="espera")]

def validar_miniaturas(bruto, g):
    av, out = [], []
    for i, v in enumerate((bruto or {}).get("variantes") or []):
        tit = " ".join(str(v.get("titular") or "").split()[:5])[:34]
        if not tit: av.append(f"variante {i + 1}: sin titular"); continue
        cifra = str(v.get("cifra") or "").strip()
        if cifra and not cifra_valida(cifra, g): av.append(f"variante {i + 1}: cifra '{cifra}' que no esta en el guion: quitada"); cifra = ""
        palabras = {w.lower().strip("¿?¡!.,") for w in tit.split()}
        clave = [c for c in (v.get("clave") or []) if c.lower().strip("¿?¡!.,") in palabras][:2]
        out.append(dict(enfoque=v.get("enfoque") if v.get("enfoque") in ("dolor", "cifra", "curiosidad") else "dolor", titular=tit,
                        clave=clave, cifra=cifra, etiqueta=" ".join(str(v.get("etiqueta") or "").split()[:3]) if cifra else "",
                        color=v.get("color") if v.get("color") in ("bueno", "problema", "espera") else "neutro"))
    if len(out) < 3:
        av.append("menos de 3 variantes validas: completo con las reglas"); out += miniaturas_por_reglas(g)[len(out):3]
    return out[:3], av

def texto_guion_difusion(pr, g):
    lineas = " ".join(l["texto"] for e in g["escenas"] for l in e["lineas"])
    cifras = ", ".join(sorted({f"{x:g}" for x in CP.numeros_guion(g)}, key=lambda t: float(t)))
    web = pr.params.get("web_marca") or ""
    marca_ = f"MARCA: {web.split('.')[0].capitalize()} ({web})\n" if web else ""
    return (marca_ + f"DESCRIPCION DEL PROYECTO: {pr.d['descripcion'][:1500]}\nTITULO: {g.get('titulo')}\nCASO: {g.get('caso')}\n"
            f"GANCHO: {json.dumps(g.get('gancho'), ensure_ascii=False)}\nCOMPARATIVA: {json.dumps(g.get('comparativa'), ensure_ascii=False)}\n"
            f"NARRACION COMPLETA: {lineas}\nCIFRAS PERMITIDAS (las unicas que puedes usar): {cifras}")

def modo_miniatura(op, pr=None):
    """Miniaturas: Gemini escribe 3 variantes (dolor, cifra, curiosidad) -> Blender renderiza la maqueta montada (Cycles,
    GPU) -> Motion Canvas compone titular y cifra en 1080x1920 (LinkedIn, Shorts, Reels, TikTok) y 1920x1080 (LinkedIn) y
    1280x720 (YouTube) -> Gemini las ordena por probabilidad de clic."""
    pr = pr or abrir_o_crear(op)
    if not es_tecnico(pr): log("[miniatura] solo para el estilo tecnico"); return None
    ent = pr.necesita("efectos"); g = leer(pr.p("guion.json"))
    previa_ = pr.archivo("miniatura"); previo = None
    if getattr(op, "solo_render", False) and previa_ and os.path.exists(os.path.join(previa_, "miniaturas.json")):
        previo = leer(os.path.join(previa_, "miniaturas.json"))       # mismas variantes y mismo orden: solo se recompone
    carpeta = ruta_nueva(pr.p("miniaturas/miniaturas")); os.makedirs(carpeta)
    if previo:
        variantes, av, origen = previo["variantes"], [], previo.get("origen", "?")
        log(f"[miniatura] reutilizo las variantes de {os.path.relpath(previa_, pr.dir)} (--solo-render)")
    elif op.ejemplo or getattr(op, "sin_ia", False):
        variantes, av, origen = miniaturas_por_reglas(g), [], "reglas"
    else:
        log(f"[miniatura] {op.modelo} disena 3 variantes…")
        try:
            bruto, meta = IA.llamar(op, [{"text": texto_guion_difusion(pr, g)}], SISTEMA_MINIATURA, esquema_miniaturas(), 0.8)
            variantes, av = validar_miniaturas(bruto, g); origen = "gemini"; registrar_ia(pr, "miniatura", meta, avisos=av)
        except IA.ErrorIA as e:
            log(f"    (Gemini fallo: {e}; variantes por reglas)"); variantes, av, origen = miniaturas_por_reglas(g), [], "reglas"
    for a in av: log(f"    aviso: {a}")
    for i, v in enumerate(variantes, 1): log(f"    {i}. {v['enfoque']:10s} «{v['titular']}»" + (f"  [{v['cifra']} {v['etiqueta']}]" if v["cifra"] else ""))
    log("    fondos: la maqueta montada (Blender)…")
    inf = blender("b_miniatura.py", ["--proyecto", pr.dir, "--carpeta", carpeta], blend=ent, timeout=3600)
    tema = pr.params.get("tema") or "clasico"; archivos = {}
    logo = None
    if MA.activa(pr.params):            # el logo, junto a su motion.json (Vite solo sirve esa carpeta)
        logo = os.path.join(carpeta, "logo.png"); shutil.copy2(MA.logo_para(pr.params, MA.escena_clara(pr.params)), logo)
    for fmt, (w, h) in (("vertical", (1080, 1920)), ("horizontal", (1920, 1080))):
        motion = dict(tipo="miniatura", ancho=w, alto=h, fps=24, frames=len(variantes), orientacion=fmt,
                      paleta=CP.PALETA_PANELES.get(tema, CP.PALETA_PANELES["cyberpunk"]), icono_flujo=pr.params.get("icono_flujo", "sobre"),
                      banda=dict(x=0, y=0, w=0, h=0), tramos=[], paneles=[],
                      miniaturas=dict(fondo="/@fs" + inf["imagenes"][fmt], variantes=variantes, logo=("/@fs" + logo) if logo else ""))
        ruta_m = os.path.join(carpeta, f"motion_{fmt}.json"); escribir(ruta_m, motion)
        tmp = os.path.join(carpeta, f"_{fmt}")
        PM.renderizar(ruta_m, tmp, desde=0, hasta=len(variantes) - 1, log=log)
        for i in range(len(variantes)):
            dst = os.path.join(carpeta, f"variante_{i + 1}_{'vertical' if fmt == 'vertical' else 'linkedin'}.png")
            shutil.move(os.path.join(tmp, f"{i:06d}.png"), dst); archivos.setdefault(i + 1, []).append(dst)
            if fmt == "horizontal":
                yt = os.path.join(carpeta, f"variante_{i + 1}_youtube.png")
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", dst, "-vf", "scale=1280:720:flags=lanczos", yt], check=True)
                archivos[i + 1].append(yt)
        shutil.rmtree(tmp, ignore_errors=True)
    ranking = previo.get("ranking") if previo else None
    if origen == "gemini" and not previo:
        try:
            partes = [{"text": f"Video: {g.get('titulo')}. Publico: managers y directivos. Siguen las 3 miniaturas verticales."}] + \
                     [IA.imagen(os.path.join(carpeta, f"variante_{i}_vertical.png")) for i in (1, 2, 3)]
            ranking, meta = IA.llamar(op, partes, SISTEMA_RANKING_MINIATURAS, esquema_ranking(), 0.2)
            registrar_ia(pr, "miniatura_ranking", meta)
        except IA.ErrorIA as e:
            log(f"    (sin ranking: {e})")
    orden = [i for i in (ranking or {}).get("orden") or [] if i in (1, 2, 3)]
    orden = list(dict.fromkeys(orden + [1, 2, 3]))
    for sufijo in ("vertical", "linkedin", "youtube"):        # la mejor, con nombre fijo para subirla sin buscar
        shutil.copy2(os.path.join(carpeta, f"variante_{orden[0]}_{sufijo}.png"), os.path.join(carpeta, f"mejor_{sufijo}.png"))
    escribir(os.path.join(carpeta, "miniaturas.json"), dict(origen=origen, variantes=variantes, ranking=ranking, orden=orden, avisos=av,
                                                          fondos=inf["imagenes"], dispositivo=inf.get("dispositivo")))
    for n in (ranking or {}).get("notas") or []:
        log(f"    variante {n.get('variante')}: {n.get('puntuacion')}/10 — {n.get('motivo')}")
    pr.registrar("miniatura", carpeta, origen=origen, orden=orden)
    log(f"    -> {carpeta} (mejor: variante {orden[0]})")
    return carpeta

SISTEMA_PUBLICACION = """Eres el estratega de contenido en LinkedIn de un divulgador de IA. Con el guion del video, sus
primeros 3 segundos (fotogramas, en orden) y su mejor miniatura, preparas la publicacion y revisas el video.
PUBLICO REAL: el de AUDIENCIA (es quien ve el perfil, no el sector del caso). El caso del guion es solo el ejemplo; el
angulo es el de ese publico: que datos ve la IA, quien aprueba lo que hace, que se audita, que riesgo se corre.
REGLAS
- Espanol. Tono ejecutivo y claro, sin exageraciones ni promesas que el video no cumple. Sin emojis salvo 1-2 en Shorts.
- MODERACION EN REDES: nunca uses palabras que los algoritmos penalizan ('suicidio', 'matar', 'muerte', 'morir', 'sangre',
  'terrorismo', 'bomba', 'asesinar', 'secuestro'); usa metaforas de negocio ('quemar el dinero', 'desastre financiero').
- NUNCA uses cifras que no esten en CIFRAS PERMITIDAS. Nunca pongas 'por ejemplo' delante de una cifra: si el guion dice
  que son ilustrativas, dilo UNA vez en el texto ('en una simulacion', 'en un caso tipo') y da la cifra sin titubeo.
- LinkedIn, perfil personal ('linkedin_perfil', LA PUBLICACION PRINCIPAL): primera persona del singular, con POSTURA (una
  opinion que alguien del publico podria discutir), sin inventar experiencias concretas, clientes ni nombres.
  * 'primera_linea': 140 caracteres como mucho (lo que se ve antes de 'ver mas'): la postura o la pregunta incomoda para
    ese publico, no el titulo del video.
  * 'texto': 3-5 frases cortas en lineas separadas con el PORQUE de tu opinion. NO resumas el video ni enumeres sus pasos:
    el video cuenta el como; el texto da motivos para verlo. Menciona la empresa una vez con '@' + marca.
  * 'cta': una pregunta concreta que se pueda contestar en un comentario desde su experiencia.
  * 'hashtags': 3 como mucho.
  * SIN enlaces ni web en primera_linea, texto ni cta (LinkedIn reparte menos lo que saca de la red).
  * 'primer_comentario': lo que el autor pone como primer comentario justo al publicar: 1-2 frases con la web de la marca
    o una idea extra del video.
- 'linkedin_empresa': la PAGINA de la empresa (solo comparte la publicacion del perfil): voz de marca en primera persona
  del plural, 2-3 frases, mismas reglas de enlaces (la web, en 'primer_comentario'), 3 hashtags como mucho.
- Shorts/Reels/TikTok: 'titulo' de 60 caracteres como mucho; 'descripcion' de 1-2 frases; 4-8 hashtags.
- YouTube: 'titulo' de 70 caracteres como mucho con la palabra clave al principio; 'descripcion' de 2-4 frases (aqui si
  puede ir la web); 3-5 hashtags.
- 'titulos_alternativos': 5 ganchos distintos para ese publico (pregunta, cifra, contraste, error comun, riesgo).
- 'corte': ids de las escenas (de ESCENAS, en orden) para el corte de LinkedIn de unos DURACION DEL CORTE segundos (sin
  contar los 4 s del cierre de marca): la 1 (gancho), las que mejor cuentan el caso y la de la COMPARATIVA (la cifra).
  Que se entienda solo, sin las escenas que quitas.
- 'carrusel': 5-7 ids de escenas para un carrusel PDF de LinkedIn (una lamina por escena, el fotograma con su panel): la
  1, las que traen un dato y la de la comparativa, en orden.
- 'revision': puntua de 0 a 10 el gancho (si los 3 primeros segundos paran el pulgar), la claridad (se entiende sin sonido,
  con los subtitulos), la retencion (ritmo, si promete algo que se paga al final; en LinkedIn la media mira 20-35 s) y la
  miniatura; 'fortalezas' breves y 'cambios' CONCRETOS y aplicables (que cambiar, en que escena o segundo). No reescribas
  el guion.
Devuelve solo el JSON del esquema."""

def esquema_publicacion():
    S, A = {"type": "STRING"}, {"type": "ARRAY", "items": {"type": "STRING"}}
    I = {"type": "INTEGER", "minimum": 0, "maximum": 10}
    return {"type": "OBJECT", "properties": {
        "linkedin_empresa": {"type": "OBJECT", "properties": {"primera_linea": S, "texto": S, "cta": S, "hashtags": A, "primer_comentario": S},
                             "required": ["primera_linea", "texto", "cta", "hashtags", "primer_comentario"]},
        "linkedin_perfil": {"type": "OBJECT", "properties": {"primera_linea": S, "texto": S, "cta": S, "hashtags": A, "primer_comentario": S},
                            "required": ["primera_linea", "texto", "cta", "hashtags", "primer_comentario"]},
        "corte": {"type": "ARRAY", "items": {"type": "INTEGER"}}, "carrusel": {"type": "ARRAY", "items": {"type": "INTEGER"}},
        "shorts": {"type": "OBJECT", "properties": {"titulo": S, "descripcion": S, "hashtags": A}, "required": ["titulo", "descripcion", "hashtags"]},
        "youtube": {"type": "OBJECT", "properties": {"titulo": S, "descripcion": S, "hashtags": A}, "required": ["titulo", "descripcion", "hashtags"]},
        "titulos_alternativos": A,
        "revision": {"type": "OBJECT", "properties": {
            "puntuaciones": {"type": "OBJECT", "properties": {"gancho": I, "claridad": I, "retencion": I, "miniatura": I},
                             "required": ["gancho", "claridad", "retencion", "miniatura"]},
            "fortalezas": A, "cambios": A}, "required": ["puntuaciones", "fortalezas", "cambios"]}},
        "required": ["linkedin_empresa", "linkedin_perfil", "shorts", "youtube", "titulos_alternativos", "corte", "carrusel", "revision"]}

def publicacion_md(p, g, mini, corte=None, carrusel=None):
    Le, Lp = p["linkedin_empresa"], p["linkedin_perfil"]; Sh = p["shorts"]; Y = p["youtube"]; R = p["revision"]; pu = R["puntuaciones"]
    def tags(t): return " ".join("#" + x.lstrip("#").replace(" ", "") for x in t)
    out = [f"# Publicación: {g.get('titulo')}", ""]
    if mini: out += [f"Miniatura recomendada: `{mini}`", ""]
    if corte: out += [f"Vídeo para LinkedIn: `{corte['archivo']}` ({corte['duracion']:.0f} s, escenas {', '.join(map(str, corte['escenas']))})", ""]
    if carrusel: out += [f"Carrusel PDF para LinkedIn: `{carrusel['archivo']}` ({carrusel['laminas']} láminas)", ""]
    out += ["**Cómo publicarlo:** desde el perfil personal, martes a jueves por la mañana y nunca dos el mismo día; el primer "
            "comentario, justo al publicar; contesta cada comentario en la primera hora. La página de la empresa solo comparte.", "",
            "## LinkedIn · perfil personal (principal)", "", Lp["primera_linea"], "", Lp["texto"], "", Lp["cta"], "", tags(Lp["hashtags"]), "",
            "**Primer comentario:** " + Lp["primer_comentario"], "",
            "## LinkedIn · página de la empresa (comparte la del perfil)", "", Le["primera_linea"], "", Le["texto"], "", Le["cta"], "",
            tags(Le["hashtags"]), "", "**Primer comentario:** " + Le["primer_comentario"], "",
            "## Shorts, Reels y TikTok", "", f"**{Sh['titulo']}**", "", Sh["descripcion"], "", tags(Sh["hashtags"]), "",
            "## YouTube", "", f"**{Y['titulo']}**", "", Y["descripcion"], "", tags(Y["hashtags"]), "",
            "## Títulos alternativos", ""] + [f"{i}. {t}" for i, t in enumerate(p["titulos_alternativos"], 1)] + \
          ["", "## Revisión para redes", "",
           f"Gancho {pu['gancho']}/10 · Claridad {pu['claridad']}/10 · Retención {pu['retencion']}/10 · Miniatura {pu['miniatura']}/10", "",
           "**Fortalezas**", ""] + [f"- {x}" for x in R["fortalezas"]] + ["", "**Cambios propuestos (no aplicados)**", ""] + \
          [f"- {x}" for x in R["cambios"]] + [""]
    return "\n".join(out)

def _duracion(ruta):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", ruta], capture_output=True, text=True)
    return float(r.stdout.strip())

def _tiene_audio(ruta):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index", "-of", "csv=p=0", ruta],
                       capture_output=True, text=True)
    return bool(r.stdout.strip())

CIERRE_S = 4.0            # el montaje cierra con 4 s de cartela de marca (o «¡FIN!») tras la pelicula

def escenas_en_final(pr, final):
    """{id: (t0, t1, fin_voz)} en segundos DEL VIDEO FINAL. La pelicula empieza tras la cartela de titulo, si la hay
    (el desfase se deduce de la duracion: final = titulo + pelicula + cierre)."""
    t = leer(pr.p("tiempos.json")); dur = _duracion(final)
    off = max(0.0, round(dur - t["duracion"] - CIERRE_S, 3))
    out = {}
    for e in t["escenas"]:
        fin_voz = max([l["t1"] for l in e.get("lineas") or []] or [e["t1"]])
        out[e["id"]] = (e["t0"] + off, e["t1"] + off, fin_voz + off)
    return out, dur

def escenas_para_ia(pr, g):
    t = leer(pr.p("tiempos.json"))
    return "\n".join(f"  {e['id']}: {e['t1'] - e['t0']:.1f} s — " + " ".join(l["texto"] for l in e.get("lineas") or [])[:160]
                     for e in t["escenas"])

def elegir_corte(ids, esc, comp, objetivo):
    """Escenas del corte: las de Gemini que existen, siempre la 1 y la de la comparativa, y un total de objetivo +-5 s
    (sin el cierre). Si sobra, quita las mas largas no imprescindibles; si falta, anade las primeras que no estan."""
    fijas = {1} | ({comp} if comp in esc else set())
    sel = sorted({i for i in ids if i in esc} | fijas)
    dur = lambda xs: sum(esc[i][1] - esc[i][0] for i in xs)
    while dur(sel) > objetivo + 5:
        quitables = [i for i in sel if i not in fijas]
        if not quitables: break
        sel.remove(max(quitables, key=lambda i: esc[i][1] - esc[i][0]))
    for i in sorted(esc):
        if dur(sel) >= objetivo - 5: break
        if i not in sel and dur(sel) + esc[i][1] - esc[i][0] <= objetivo + 5: sel = sorted(sel + [i])
    return sel

def corte_linkedin(final, esc, ids, dur_final, destino):
    """Corte con ffmpeg: las escenas elegidas (con sus paneles y subtitulos, ya quemados en el final) y el cierre de marca;
    cortes secos de imagen y 40/80 ms de fundido en el audio para que no chasque."""
    segs = [(esc[i][0], esc[i][1]) for i in ids] + [(max(0.0, dur_final - CIERRE_S), dur_final)]
    audio = _tiene_audio(final); fc = []; ent = ""
    for k, (a, b) in enumerate(segs):
        fc.append(f"[0:v]trim=start={a:.3f}:end={b:.3f},setpts=PTS-STARTPTS[v{k}]")
        if audio:
            fc.append(f"[0:a]atrim=start={a:.3f}:end={b:.3f},asetpts=PTS-STARTPTS,afade=t=in:d=0.04,"
                      f"afade=t=out:st={max(0.0, b - a - 0.08):.3f}:d=0.08[a{k}]")
        ent += f"[v{k}]" + (f"[a{k}]" if audio else "")
    fc.append(f"{ent}concat=n={len(segs)}:v=1:a={1 if audio else 0}[v]" + ("[a]" if audio else ""))
    cmd = ["ffmpeg", "-v", "error", "-y", "-i", final, "-filter_complex", ";".join(fc), "-map", "[v]"] + \
          (["-map", "[a]", "-c:a", "aac", "-b:a", "192k"] if audio else []) + \
          ["-c:v", "libx264", "-crf", "18", "-preset", "medium", "-pix_fmt", "yuv420p", "-movflags", "+faststart", destino]
    subprocess.run(cmd, check=True)
    return sum(b - a for a, b in segs)

def carrusel_pdf(final, esc, ids, dur_final, mini, carpeta):
    """Carrusel PDF de LinkedIn: portada (la mejor miniatura), una lamina por escena (el fotograma de cuando acaba la voz,
    con su panel ya completo y sin subtitulo a medias) y el cierre de marca."""
    from PIL import Image
    fotos = []
    for k, i in enumerate(ids):
        t0, t1, fin_voz = esc[i]; t = min(t1 - 0.1, max(t0 + 0.5, fin_voz + 0.35))
        dst = os.path.join(carpeta, f"carrusel_{k + 1:02d}.png")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.3f}", "-i", final, "-frames:v", "1", dst], check=True)
        fotos.append(dst)
    cierre = os.path.join(carpeta, "carrusel_cierre.png")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{max(0.0, dur_final - 1.0):.3f}", "-i", final, "-frames:v", "1", cierre], check=True)
    paginas = ([mini] if mini else []) + fotos + [cierre]
    ims = [Image.open(f).convert("RGB") for f in paginas]
    w, h = ims[-1].size; ims = [im if im.size == (w, h) else im.resize((w, h), Image.LANCZOS) for im in ims]
    pdf = os.path.join(carpeta, "carrusel_linkedin.pdf")
    ims[0].save(pdf, save_all=True, append_images=ims[1:], resolution=150)
    for f in fotos + [cierre]: os.remove(f)
    return pdf, len(ims)

def avisos_copy(p, web):
    """Lo que el copy de LinkedIn no debe llevar: enlaces en el texto, 'por ejemplo' delante de una cifra, >3 hashtags."""
    av = []
    enlace = re.compile(r"https?://|www\.|\b[\w-]+\.(?:com|es|co|io|ai|net|org)\b" + (f"|{re.escape(web)}" if web else ""), re.I)
    for k in ("linkedin_perfil", "linkedin_empresa"):
        L = p[k]
        for c in ("primera_linea", "texto", "cta"):
            if enlace.search(L[c]): av.append(f"{k}.{c} lleva un enlace (va en el primer comentario)")
            if re.search(r"por ejemplo,?\s+(?:\S+\s+){0,3}\d", L[c], re.I): av.append(f"{k}.{c}: 'por ejemplo' delante de una cifra")
        if len(L["hashtags"]) > 3: av.append(f"{k}: {len(L['hashtags'])} hashtags, recortados a 3"); L["hashtags"] = L["hashtags"][:3]
        if len(L["primera_linea"]) > 140: av.append(f"la primera linea de {k} pasa de 140 caracteres")
    return av

def modo_publicacion(op, pr=None):
    """Publicacion para LinkedIn (el perfil personal es la principal; la pagina solo comparte), Shorts y YouTube, con el
    angulo de 'audiencia_redes'; corte de ~'corte_redes' s para LinkedIn, carrusel PDF y revision para redes (los 3 primeros
    segundos del video final y la mejor miniatura). Gemini elige las escenas; queda todo en publicacion/publicacion.vN/."""
    pr = pr or abrir_o_crear(op); final = pr.necesita("montaje"); g = leer(pr.p("guion.json"))
    carpeta = ruta_nueva(pr.p("publicacion/publicacion")); os.makedirs(carpeta)
    fotos = []
    for k, t in enumerate((0.0, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0)):
        dst = os.path.join(carpeta, f"inicio_{k}.png")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(t), "-i", final, "-frames:v", "1", "-vf", "scale=540:-2", dst], check=True)
        fotos.append(dst)
    mini_dir = pr.archivo("miniatura"); mini = os.path.join(mini_dir, "mejor_vertical.png") if mini_dir else None
    if mini and not os.path.exists(mini): mini = None
    P_ = {**CP.params_por_defecto(), **pr.params}
    objetivo = float(P_.get("corte_redes") or 0); web = P_.get("web_marca") or ""
    log(f"[publicacion] {op.modelo} escribe la publicacion y revisa el video…")
    contexto = (texto_guion_difusion(pr, g) + f"\nAUDIENCIA: {P_.get('audiencia_redes')}\nDURACION DEL CORTE: {objetivo:.0f} s"
                f"\nESCENAS (id: duracion — voz):\n{escenas_para_ia(pr, g)}")
    partes = [{"text": contexto + "\n\nSiguen 7 fotogramas de los 3 primeros segundos (0 a 3 s, cada 0,5 s)" +
                       (" y la miniatura recomendada." if mini else ".")}] + [IA.imagen(f) for f in fotos] + ([IA.imagen(mini)] if mini else [])
    p, meta = IA.llamar(op, partes, SISTEMA_PUBLICACION, esquema_publicacion(), 0.7)
    textos = [p[k][c] for k in ("linkedin_empresa", "linkedin_perfil") for c in ("primera_linea", "texto", "cta", "primer_comentario")] + \
             [p["shorts"]["titulo"], p["shorts"]["descripcion"], p["youtube"]["titulo"], p["youtube"]["descripcion"]] + p["titulos_alternativos"]
    permitidas = CP.numeros_guion(g); av = []
    for t in textos:
        for m in re.finditer(r"\d[\d.]*(?:,\d+)?", t):
            n = CP.numero_texto(m.group())
            if n and abs(n[1]) not in permitidas: av.append(f"cifra '{m.group()}' que no esta en el guion, en: {t[:80]}")
    av += avisos_copy(p, web)
    # corte y carrusel de LinkedIn (si fallan, la publicacion sigue)
    corte = carr = None
    try:
        esc, dur_final = escenas_en_final(pr, final)
        comp = (g.get("comparativa") or {}).get("escena")
        if objetivo > 0:
            ids = elegir_corte(p.get("corte") or [], esc, comp, objetivo)
            ruta_c = os.path.join(carpeta, "corte_linkedin.mp4")
            d = corte_linkedin(final, esc, ids, dur_final, ruta_c)
            corte = dict(archivo=os.path.relpath(ruta_c, pr.dir), escenas=ids, duracion=d)
            log(f"    corte LinkedIn: escenas {ids} + cierre = {d:.1f} s")
        ids_c = [i for i in dict.fromkeys(p.get("carrusel") or []) if i in esc]
        for i in [1] + CP.escenas_con_panel(g, P_) + ([comp] if comp in esc else []):
            if len(ids_c) >= 5: break
            if i in esc and i not in ids_c: ids_c.append(i)
        if comp in esc and comp not in ids_c: ids_c.append(comp)
        ids_c = sorted(ids_c)[:7]
        if comp in esc and comp not in ids_c: ids_c[-1] = comp
        pdf, n = carrusel_pdf(final, esc, ids_c, dur_final, mini, carpeta)
        carr = dict(archivo=os.path.relpath(pdf, pr.dir), escenas=ids_c, laminas=n)
        log(f"    carrusel: {n} laminas (escenas {ids_c})")
    except (subprocess.CalledProcessError, OSError, KeyError, ValueError) as e:
        av.append(f"corte o carrusel sin hacer: {e}")
    registrar_ia(pr, "publicacion", meta, avisos=av)
    escribir(os.path.join(carpeta, "publicacion.json"), dict(p, avisos=av, miniatura=mini, corte_linkedin=corte, carrusel_linkedin=carr))
    md = os.path.join(carpeta, "publicacion.md")
    with open(md, "w", encoding="utf-8") as f:
        f.write(publicacion_md(p, g, os.path.relpath(mini, pr.dir) if mini else None, corte, carr))
    # el copy de cada plataforma en texto plano, listo para pegar (sin Markdown); el primer comentario, aparte
    def tags(t): return " ".join("#" + x.lstrip("#").replace(" ", "") for x in t)
    Sh, Y = p["shorts"], p["youtube"]
    def li(L): return f"{L['primera_linea']}\n\n{L['texto']}\n\n{L['cta']}\n\n{tags(L['hashtags'])}\n"
    for nombre, texto in (("copy_linkedin_perfil.txt", li(p["linkedin_perfil"])),
                          ("copy_linkedin_perfil_comentario.txt", p["linkedin_perfil"]["primer_comentario"] + "\n"),
                          ("copy_linkedin_empresa.txt", li(p["linkedin_empresa"])),
                          ("copy_linkedin_empresa_comentario.txt", p["linkedin_empresa"]["primer_comentario"] + "\n"),
                          ("copy_shorts.txt", f"{Sh['titulo']}\n\n{Sh['descripcion']}\n\n{tags(Sh['hashtags'])}\n"),
                          ("copy_youtube.txt", f"{Y['titulo']}\n\n{Y['descripcion']}\n\n{tags(Y['hashtags'])}\n")):
        with open(os.path.join(carpeta, nombre), "w", encoding="utf-8") as f: f.write(texto)
    for a in av: log(f"    aviso: {a}")
    pu = p["revision"]["puntuaciones"]
    log(f"    revision: gancho {pu['gancho']}/10, claridad {pu['claridad']}/10, retencion {pu['retencion']}/10, miniatura {pu['miniatura']}/10")
    pr.registrar("publicacion", md, avisos=av)
    log(f"    -> {md}")
    return md

def modo_todo(op):
    pr = abrir_o_crear(op, crear=True)
    if es_tecnico(pr) and getattr(op, "modelo_3d", None) and not tiene_modelo(pr): modo_modelo(op, pr)
    pr = modo_guion(op, pr)
    if es_tecnico(pr) and not getattr(op, "sin_detalles", False): modo_detalles(op, pr)     # adornos + objetos
    elif not DA.activo(pr.params): modo_objetos(op, pr)
    if DA.activo(pr.params): modo_arte(op, pr)                                             # modelos y planos + objetos
    modo_rig(op, pr); modo_audio(op, pr)
    if es_tecnico(pr) and CP.paneles_activos(pr.params): modo_paneles(op, pr)
    if CP.subtitulos_activos(pr.params): modo_subtitulos(op, pr)
    modo_animacion(op, pr); modo_efectos(op, pr)
    modo_previa(op, pr)
    modo_render(op, pr); modo_montaje(op, pr)
    if es_tecnico(pr): modo_miniatura(op, pr)
    modo_publicacion(op, pr)
    log(f"\nListo: {pr.dir}")

def modo_estado(op):
    pr = abrir_o_crear(op)
    log(f"Proyecto {pr.dir}\n  {pr.d['descripcion']}\n  parametros: {json.dumps(pr.params, ensure_ascii=False)}")
    for e in ETAPAS:
        a = pr.archivo(e)
        log(f"  {e:10s} {'OK  ' + os.path.relpath(a, pr.dir) if a and os.path.exists(a) else '--'}")

# ================================================================ ESTILO ANUNCIO (anuncio.py + blender/b_anuncio.py)
# productos -> guion -> musica -> objetos (escena) -> animacion -> textos -> previa -> render -> montaje -> publicacion
def es_anuncio(pr): return pr.params.get("estilo") == "anuncio"

def anuncio_productos(op, pr=None):
    pr = pr or abrir_o_crear(op, crear=True); p = pr.params
    fotos = os.path.abspath(os.path.expanduser(p.get("fotos") or ""))
    if not os.path.exists(fotos): raise SystemExit(f"No encuentro las fotos de los productos: {fotos} (usa --fotos)")
    if fotos != p.get("fotos"): pr.d["parametros"]["fotos"] = fotos; pr.guardar()
    log(f"[productos] analizo las fotos de {fotos} (biblioteca: {os.path.relpath(AN.PRODUCTOS, COMIC)}/)")
    lista = AN.productos_proyecto(op, fotos, log=log, forzar=op.forzar)
    if not lista: raise SystemExit(f"No hay fotos (jpg, png o webp) en {fotos}")
    archivar(pr.dir, "productos.json"); escribir(pr.p("productos.json"), dict(productos=lista))
    pr.registrar("productos", pr.p("productos.json"), productos=[x["id"] for x in lista])
    return lista

def anuncio_recursos(pr):
    for k, v in AN.recursos(pr.params, log=log).items(): pass

def anuncio_guion(op, pr=None):
    pr = pr or abrir_o_crear(op, crear=True)
    if not pr.archivo("productos") or not os.path.exists(pr.archivo("productos")): anuncio_productos(op, pr)
    prods = leer(pr.p("productos.json"))["productos"]
    log(f"[0 guion] anuncio de {len(prods)} producto(s), {pr.params['duracion']:.0f} s, tema {pr.params['tema']}")
    g, av, meta = AN.escribir_guion(op, op.descripcion or pr.d["descripcion"], prods, pr.params, log=log)
    registrar_ia(pr, "guion", meta, avisos=av)
    for a in av: log(f"    aviso: {a}")
    archivar(pr.dir, "guion.json"); escribir(pr.p("guion.json"), g)
    pr.registrar("guion", pr.p("guion.json"), escenas=len(g["escenas"]), avisos=av)
    AN.resumen_guion(g, log)
    return g

def anuncio_musica(op, pr=None):
    """Con --musica <archivo|url>: la pista (p. ej. generada en Higgsfield con ElevenLabs Music) se baja, se analiza su
    pulso y los cortes caen en el compas. Sin ella: el prompt para generarla y los tiempos del guion (sin musica)."""
    pr = pr or abrir_o_crear(op); pr.necesita("guion"); g = leer(pr.p("guion.json")); p = pr.params
    dur = sum(e["duracion"] for e in g["escenas"]) + 1.0          # un segundo de mas: el montaje la recorta con fundido
    prompt = AN.prompt_musica(g, p, dur)
    os.makedirs(pr.p("musica"), exist_ok=True)
    with open(pr.p("musica/prompt.txt"), "w", encoding="utf-8") as f: f.write(prompt + "\n")
    origen = getattr(op, "musica", None) or pr.d.get("musica_origen")
    musica = None
    if origen:
        carpeta = ruta_nueva(pr.p("musica/pista"))
        log(f"[musica] pista: {origen}")
        musica = AN.importar_musica(origen, carpeta, g["musica"]["bpm"], log=log)
        escribir(os.path.join(carpeta, "musica.json"), musica)
        pr.d["musica_origen"] = origen; pr.d["musica"] = os.path.relpath(os.path.join(carpeta, musica["archivo"]), pr.dir); pr.guardar()
    else:
        log("[musica] sin pista todavia: los tiempos salen del guion. Genera la musica en Higgsfield (ElevenLabs Music v2.5,\n"
            f"    instrumental, {dur:.0f} s) con este prompt (tambien en musica/prompt.txt):\n\n    {prompt}\n\n"
            "    y vuelve a ejecutar:  python3 agente_comic.py musica --proyecto <dir> --musica <archivo o URL>")
    t = AN.tiempos(g, p, musica)
    archivar(pr.dir, "tiempos.json"); escribir(pr.p("tiempos.json"), t)
    pr.registrar("audio", pr.p("tiempos.json"), duracion=t["duracion"], fotogramas=t["frame_fin"], fuente=t["fuente"])
    log(f"    {t['duracion']:.1f} s, {t['frame_fin']} fotogramas a {t['fps']} fps ({'cortes en el pulso, ' + str(t['bpm']) + ' BPM' if musica else 'sin musica'})")
    for e in t["escenas"]: log(f"    E{e['id']}: {e['t0']:.2f}-{e['t1']:.2f} s")
    return t

def anuncio_objetos(op, pr=None):
    pr = pr or abrir_o_crear(op); pr.necesita("guion")
    log("[1 objetos] recursos del tema, productos 3D y bodegon")
    anuncio_recursos(pr)
    salida = ruta_nueva(pr.p("01_escena.blend")); previa = os.path.splitext(salida)[0] + ".png"
    inf = blender("b_anuncio.py", ["--etapa", "escena", "--proyecto", pr.dir, "--salida", salida, "--previa", previa, "--calidad", "previa"])
    pr.registrar("objetos", salida, informe=inf)
    log(f"    {inf.get('productos')} + {inf.get('decorado')} piezas de decorado ({inf['_segundos']} s)\n    -> {salida}\n    -> {previa}")
    return inf

def anuncio_animacion(op, pr=None):
    pr = pr or abrir_o_crear(op); ent = pr.necesita("objetos"); pr.necesita("audio")
    log("[4 animacion] camara, enfoque y efectos de cada escena")
    salida = ruta_nueva(pr.p("04_animacion.blend"))
    inf = blender("b_anuncio.py", ["--etapa", "animacion", "--proyecto", pr.dir, "--salida", salida], blend=ent)
    pr.registrar("animacion", salida, informe=inf)
    for e in inf.get("escenas", []): log(f"    E{e['id']}: {e['plano']}/{e['mov']}, azimut {e['az']} grados, a {e['dist']:.2f} m")
    log(f"    -> {salida}")
    return inf

def anuncio_textos(op, pr=None):
    pr = pr or abrir_o_crear(op); pr.necesita("guion"); pr.necesita("audio")
    g = leer(pr.p("guion.json")); t = leer(pr.p("tiempos.json"))
    carpeta = ruta_nueva(pr.p("textos/fotogramas")); os.makedirs(carpeta)
    motion = AN.motion_textos(g, t, pr.params); ruta_m = os.path.join(carpeta, "motion.json"); escribir(ruta_m, motion)
    log(f"[textos] {len(motion['anuncio']['textos'])} titulares y la cartela de {motion['anuncio']['cierre']['firma']} (Motion Canvas)")
    inf = PM.renderizar(ruta_m, carpeta, log=log)
    pr.registrar("textos", carpeta, fotogramas=inf["fotogramas"], segundos=inf["segundos"])
    log(f"    {inf['fotogramas']} PNG en {inf['segundos']} s -> {carpeta}")
    return carpeta

def anuncio_previa(op, pr=None):
    """Un fotograma por escena (al 60 %) a media resolucion, con los textos encima, y la hoja de contactos."""
    pr = pr or abrir_o_crear(op); ent = pr.necesita("animacion")
    carpeta = ruta_nueva(pr.p("previa/previa"))
    log("[previa] un fotograma por escena (Cycles, GPU)")
    inf = blender("b_render.py", ["--proyecto", pr.dir, "--fotogramas", "auto", "--carpeta", carpeta, "--calidad", "previa"], blend=ent)
    textos = pr.archivo("textos"); imgs = []
    for i in inf.get("imagenes", []):
        img = i["png"]
        png = PM.fotograma_png(textos, i["fotograma"]) if textos and os.path.isdir(textos) else None
        if png:
            dst = img.replace(".png", "_textos.png"); PM.superponer(img, png, dst); img = dst
        imgs.append(img)
    hoja = os.path.join(carpeta, "hoja.png")
    if imgs:
        filtro = "".join(f"[{k}:v]scale=360:-2[v{k}];" for k in range(len(imgs)))
        subprocess.run(["ffmpeg", "-v", "error", "-y"] + sum([["-i", x] for x in imgs], []) +
                       ["-filter_complex", filtro + "".join(f"[v{k}]" for k in range(len(imgs))) + f"hstack=inputs={len(imgs)}" if len(imgs) > 1 else filtro + "[v0]null",
                        hoja], check=True, capture_output=True)
    pr.registrar("previa", carpeta, imagenes=len(imgs))
    log(f"    {len(imgs)} fotogramas en {inf.get('segundos')} s -> {hoja}")
    return hoja

def anuncio_render(op, pr=None):
    pr = pr or abrir_o_crear(op); ent = pr.necesita("animacion")
    w, h, pct = CP.resolucion(pr.params)
    log(f"[5 render] Cycles (GPU) {w * pct // 100}x{h * pct // 100}, {pr.params['fps']} fps")
    video = ruta_nueva(pr.p("render/animacion.mp4"))
    inf = blender("b_render.py", ["--proyecto", pr.dir, "--video", video], blend=ent, timeout=None)
    pr.registrar("render", video, informe=inf)
    log(f"    {inf.get('fotogramas')} fotogramas en {inf['_segundos']} s ({inf.get('dispositivo')})\n    -> {video}")
    return video

def anuncio_montaje(op, pr=None):
    pr = pr or abrir_o_crear(op); video = pr.necesita("render"); t = leer(pr.p("tiempos.json")); g = leer(pr.p("guion.json"))
    textos = pr.archivo("textos"); musica = pr.p(pr.d["musica"]) if pr.d.get("musica") else None
    final = ruta_nueva(pr.p("final/final.mp4"))
    log("[montaje] pelicula + textos + musica")
    if not musica: log("    aviso: sin musica (genera la pista y ejecuta el modo musica con --musica)")
    AN.montaje(video, textos if textos and os.path.isdir(textos) else None, musica, final, t, log=log)
    port = AN.portada(final, t, g, os.path.splitext(final)[0] + "_portada.jpg")
    pr.registrar("montaje", final, portada=os.path.relpath(port, pr.dir), musica=bool(musica))
    log(f"    -> {final}\n    -> {port}")
    return final

def anuncio_publicacion(op, pr=None):
    pr = pr or abrir_o_crear(op); final = pr.necesita("montaje"); g = leer(pr.p("guion.json"))
    prods = leer(pr.p("productos.json"))["productos"]; p = pr.params
    port = pr.p([h for h in pr.d["historial"] if h["etapa"] == "montaje"][-1].get("portada") or "")
    carpeta = ruta_nueva(pr.p("publicacion/publicacion")); os.makedirs(carpeta)
    texto = (f"FIRMA: {p.get('firma')}\nWEB: {p.get('web_marca')}\nDESCRIPCION: {pr.d['descripcion']}\n\nPRODUCTOS:\n{AN.texto_productos(prods)}\n\n"
             f"GUION: {json.dumps({k: g[k] for k in ('titulo', 'protagonista', 'escenas', 'cierre')}, ensure_ascii=False)}\n\nSigue la portada del video.")
    log(f"[publicacion] {op.modelo} escribe el copy para Instagram, TikTok, Facebook y WhatsApp…")
    partes = [{"text": texto}] + ([IA.imagen(port, "image/jpeg")] if os.path.isfile(port) else [])
    pub, meta = IA.llamar(op, partes, AN.SISTEMA_PUBLICACION, AN.esquema_publicacion(), 0.7)
    registrar_ia(pr, "publicacion", meta)
    escribir(os.path.join(carpeta, "publicacion.json"), pub)
    md = os.path.join(carpeta, "publicacion.md")
    with open(md, "w", encoding="utf-8") as f: f.write(AN.publicacion_md(pub, g, os.path.relpath(port, pr.dir), os.path.relpath(final, pr.dir)))
    tags = lambda t: " ".join("#" + x.lstrip("#").replace(" ", "") for x in t)
    for red in ("instagram", "tiktok", "facebook"):
        with open(os.path.join(carpeta, f"copy_{red}.txt"), "w", encoding="utf-8") as f: f.write(f"{pub[red]['texto']}\n\n{tags(pub[red]['hashtags'])}\n")
    with open(os.path.join(carpeta, "copy_whatsapp_estado.txt"), "w", encoding="utf-8") as f: f.write(pub["whatsapp"]["texto"] + "\n")
    with open(os.path.join(carpeta, "copy_whatsapp_mensaje.txt"), "w", encoding="utf-8") as f: f.write(pub["whatsapp"]["mensaje"] + "\n")
    R = pub["revision"]
    log(f"    revision: gancho {R['gancho']}/10, claridad {R['claridad']}/10, cierre {R['cierre']}/10")
    pr.registrar("publicacion", md)
    log(f"    -> {md}")
    return md

def anuncio_todo(op):
    pr = abrir_o_crear(op, crear=True)
    anuncio_productos(op, pr); anuncio_guion(op, pr); anuncio_musica(op, pr)
    anuncio_objetos(op, pr); anuncio_animacion(op, pr); anuncio_textos(op, pr); anuncio_previa(op, pr)
    anuncio_render(op, pr); anuncio_montaje(op, pr); anuncio_publicacion(op, pr)
    log(f"\nListo: {pr.dir}")

def anuncio_estado(op):
    pr = abrir_o_crear(op)
    log(f"Proyecto {pr.dir}\n  {pr.d['descripcion']}\n  parametros: {json.dumps(pr.params, ensure_ascii=False)}")
    for e in ETAPAS_ANUNCIO:
        a = pr.archivo(e)
        log(f"  {e:11s} {'OK  ' + os.path.relpath(a, pr.dir) if a and os.path.exists(a) else '--'}")

ETAPAS_ANUNCIO = ["productos", "guion", "audio", "objetos", "animacion", "textos", "previa", "render", "montaje", "publicacion"]
MODOS_ANUNCIO = {"productos": anuncio_productos, "guion": anuncio_guion, "musica": anuncio_musica, "audio": anuncio_musica,
                 "objetos": anuncio_objetos, "animacion": anuncio_animacion, "textos": anuncio_textos, "previa": anuncio_previa,
                 "render": anuncio_render, "montaje": anuncio_montaje, "publicacion": anuncio_publicacion, "todo": anuncio_todo,
                 "estado": anuncio_estado}

# ================================================================ ESTILO PARABOLA (parabola.py, blender/b_parabola.py)
def es_parabola(pr): return pr.params.get("estilo") == "parabola"

def parabola_catalogo(op, pr=None):
    PA.citas_plantilla()
    log(f"Parabolas del catalogo ({os.path.relpath(PA.CATALOGO, COMIC)}); 'listo' = hay decorados para rodarla:\n{PA.texto_catalogo()}")
    log(f"\nCitas NVI: {os.path.relpath(PA.CITAS, COMIC)} (copia el texto y pon verificado: true; sin eso va la RV1909)")

def parabola_guion(op, pr=None, indicaciones=""):
    if pr is None and not op.proyecto: op.estilo = "parabola"           # un guion nuevo de este estilo es una parabola
    pr = pr or abrir_o_crear(op, crear=True); p = pr.params; pid = p["parabola"]
    if op.ejemplo:
        log("[0 guion] guion de ejemplo (sin IA): La oveja perdida"); g, av = PA.guion_ejemplo(p); meta = None
    else:
        log(f"[0 guion] {PA.parabola(pid)['titulo']}, {p['duracion']:.0f} s, narrador {p['voz_narrador']}")
        desc = " ".join(x for x in (op.descripcion or "", indicaciones) if x)
        g, av, meta, bruto = PA.escribir_guion(op, pid, p, desc, log=log)
        escribir(pr.p("historial/guion_bruto.json"), bruto); registrar_ia(pr, "guion", meta, avisos=av)
    for a in av: log(f"    aviso: {a}")
    archivar(pr.dir, "guion.json"); escribir(pr.p("guion.json"), g)
    pr.registrar("guion", pr.p("guion.json"), escenas=len(g["escenas"]), avisos=av)
    PA.resumen_guion(g, log)
    return g

def parabola_cita(op, pr=None):
    """Cambia solo la cita del guion por el texto vigente de citas_nvi.json (la NVI cuando la verifiques), sin Gemini, y
    rehace lo que depende de ella: voz, animacion, subtitulos y textos. La previa, despues."""
    pr = pr or abrir_o_crear(op); pr.necesita("guion"); g = leer(pr.p("guion.json"))
    cambio, cita = PA.actualizar_cita(g, pr.params["parabola"])
    log(f"[cita] {cita['ref']} ({cita['version']}): «{cita['texto'][:90]}»")
    if not cita["verificado"]: log(f"    aviso: sin NVI verificada en citas_nvi.json: sigue la RV1909")
    if not cambio: log("    el guion ya tiene esta cita: nada que rehacer"); return g
    archivar(pr.dir, "guion.json"); escribir(pr.p("guion.json"), g)
    pr.registrar("guion", pr.p("guion.json"), escenas=len(g["escenas"]), avisos=[f"cita cambiada a {cita['version']}"])
    for f in (parabola_audio, parabola_animacion, parabola_subtitulos, parabola_textos): f(op, pr)
    log(f"\nCita cambiada. Revisa la previa:  python3 agente_comic.py previa --proyecto {pr.dir}")
    return g

def parabola_fidelidad(op, pr=None):
    pr = pr or abrir_o_crear(op); pr.necesita("guion"); g = leer(pr.p("guion.json"))
    log("[fidelidad] el guion frente al texto (RV1909)")
    r, meta = PA.revisar_fidelidad(op, g, log=log); registrar_ia(pr, "fidelidad", meta)
    archivar(pr.dir, "fidelidad.json"); escribir(pr.p("fidelidad.json"), r)
    pr.registrar("fidelidad", pr.p("fidelidad.json"), veredicto=r["veredicto"], cuenta=r["cuenta"])
    log(f"    veredicto: {r['veredicto']} — " + ", ".join(f"{k} {v}" for k, v in sorted(r["cuenta"].items())))
    for a in r["afirmaciones"]:
        if a["tipo"] in ("contradiccion", "invencion_narrativa"): log(f"    E{a['escena']} {a['tipo']}: {a['afirmacion']} ({a['nota']})")
    for c in r["cambios"]: log(f"    cambio: {c}")
    return r

def parabola_personajes(op, pr=None):
    pr = pr or abrir_o_crear(op); pr.necesita("guion"); g = leer(pr.p("guion.json"))
    carpeta = ruta_nueva(pr.p("personajes/fichas")); os.makedirs(carpeta)
    log(f"[personajes] {len(g['personajes'])} minifiguras con piezas LDraw: fichas y expresiones")
    inf = blender("b_parabola.py", ["--etapa", "personajes", "--proyecto", pr.dir, "--carpeta", carpeta])
    filas = []
    for k, fch in enumerate(inf["fichas"]):
        fila = os.path.join(carpeta, f"_{fch['id']}_fila.png"); caras = fch["caras"]
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", fch["ficha"]] + sum([["-i", c] for c in caras], []) + ["-filter_complex",
                        "".join(f"[{i + 1}:v]scale=240:240[c{i}];" for i in range(6)) + "[c0][c1][c2]hstack=3[u];[c3][c4][c5]hstack=3[d];"
                        "[u][d]vstack[cc];[0:v]scale=-2:480[f];[f][cc]hstack", fila], check=True)
        filas.append(fila)
    hoja = os.path.join(carpeta, "hoja_personajes.png")
    subprocess.run(["ffmpeg", "-v", "error", "-y"] + sum([["-i", f] for f in filas], []) + ["-filter_complex",
                    ("".join(f"[{i}:v]" for i in range(len(filas))) + f"vstack={len(filas)}") if len(filas) > 1 else "[0:v]null", hoja], check=True)
    pr.registrar("personajes", hoja, fichas=len(filas))
    log(f"    {len(filas)} fichas en {inf['_segundos']} s ({inf.get('dispositivo')}) -> {hoja}")
    return hoja

def parabola_audio(op, pr=None):
    pr = pr or abrir_o_crear(op); pr.necesita("guion"); g = leer(pr.p("guion.json")); p = pr.params
    log(f"[3 audio] voces {p['modelo_tts']}: narrador {p['voz_narrador']}, " + ", ".join(f"{x['id']} {x['voz']}" for x in g["personajes"]))
    t = PA.tiempos_voz(op, g, p, pr.dir, log=log)
    for m in (PA.revisar_ritmo(t) if p["voz_narrador"] != CP.VOZ_SILENCIO else []): log(f"    aviso de ritmo: {m}")
    if p["voz_narrador"] != CP.VOZ_SILENCIO and not getattr(op, "sin_transcripcion", False):
        log("    transcribo cada linea para comprobar lo que dice la voz…")
        for m in PA.comprobar_transcripcion(op, t, pr.dir, log=log):
            log(f"    aviso: {m} -> prueba otra toma: audio --toma-voz {int(p.get('toma_voz', 0)) + 1}")
    if p.get("lipsync", True): _visemas_de_lineas(t, pr)
    archivar(pr.dir, "tiempos.json"); escribir(pr.p("tiempos.json"), t)
    pr.registrar("audio", pr.p("tiempos.json"), duracion=t["duracion"], fotogramas=t["frame_fin"], fuente=t["fuente"])
    log(f"    {t['duracion']:.1f} s, {t['frame_fin']} fotogramas a {t['fps']} fps (escenas en fotograma impar)")
    for e in t["escenas"]: log(f"    E{e['id']}: {e['t0']:.2f}-{e['t1']:.2f} s (f{e['inicio']}), {len(e['lineas'])} lineas")
    if not 45 <= t["duracion"] <= 60: log(f"    aviso: {t['duracion']:.0f} s, fuera de 45-60 s (acorta o alarga el guion)")
    return t

def _visemas_de_lineas(t, pr):
    lineas = [ln for e in t["escenas"] for ln in e["lineas"] if ln["quien"] != "narrador"]
    if not lineas: return 0
    log(f"    bocas: visemas de {len(lineas)} lineas de personajes con LipSync LEGO (Vosk offline + texto del guion)…")
    n = PA.visemas_lineas(t, pr.dir, log=log)
    for ln in lineas:
        if ln.get("lipsync"):
            ls = ln["lipsync"]; extra = f", fuera de vocabulario: {', '.join(ls['oov'])}" if ls["oov"] else ""
            log(f"      {ln['quien']} f{ln['inicio']}: {ls['fuente']}, {len(ln['visemas'])} muestras{extra}")
    if n < len(lineas): log(f"    aviso: {len(lineas) - n} lineas sin visemas: su boca sigue la envolvente")
    return n

def parabola_visemas(op, pr=None):
    """Anade los visemas a un tiempos.json ya hecho (sin volver a sintetizar ni transcribir)."""
    pr = pr or abrir_o_crear(op); pr.necesita("audio"); t = leer(pr.p("tiempos.json"))
    log("[visemas] bocas con LipSync LEGO")
    n = _visemas_de_lineas(t, pr)
    archivar(pr.dir, "tiempos.json"); escribir(pr.p("tiempos.json"), t)
    pr.registrar("visemas", pr.p("tiempos.json"), lineas=n)
    return n

def parabola_efectos(op, pr=None):
    pr = pr or abrir_o_crear(op); pr.necesita("audio")
    if not pr.params.get("efectos_sonido", True): log("[efectos] desactivados (--efectos-sonido 0)"); return None
    g = leer(pr.p("guion.json")); t = leer(pr.p("tiempos.json"))
    log("[efectos] ambientes y efectos CC0 de Freesound")
    r = PA.efectos(g, t, pr.dir, log=log)
    if r:
        pr.registrar("efectos", pr.p(r["wav"]), pistas=len(r["pistas"]))
        for x in r["pistas"]: log(f"    E{x['escena']} {x['tipo']}: «{x['nombre']}» de {x['autor']} ({x['url']})")
    return r

def parabola_musica(op, pr=None):
    pr = pr or abrir_o_crear(op); pr.necesita("audio"); g = leer(pr.p("guion.json")); t = leer(pr.p("tiempos.json"))
    prompt = PA.prompt_musica(g, t); os.makedirs(pr.p("musica"), exist_ok=True)
    with open(pr.p("musica/prompt.txt"), "w", encoding="utf-8") as f: f.write(prompt + "\n")
    origen = getattr(op, "musica", None) or pr.d.get("musica_origen")
    if origen:
        carpeta = ruta_nueva(pr.p("musica/pista")); log(f"[musica] pista: {origen}")
        m = AN.importar_musica(origen, carpeta, None, log=log); escribir(os.path.join(carpeta, "musica.json"), m)
        pr.d["musica_origen"] = origen; pr.d["musica"] = os.path.relpath(os.path.join(carpeta, m["archivo"]), pr.dir); pr.guardar()
        if m["duracion"] < t["duracion"]: log(f"    aviso: la pista dura {m['duracion']:.0f} s y el video {t['duracion']:.0f} s")
    else:
        log("[musica] sin pista: genera la musica en Higgsfield (ElevenLabs Music, instrumental, "
            f"{t['duracion'] + 1:.0f} s) con este prompt (tambien en musica/prompt.txt):\n\n    {prompt}\n\n"
            "    y luego:  python3 agente_comic.py musica --proyecto <dir> --musica <archivo o URL>")
    return prompt

def parabola_escena(op, pr=None):
    pr = pr or abrir_o_crear(op); pr.necesita("guion"); g = leer(pr.p("guion.json"))
    usados = sorted({e["escenario"] for e in g["escenas"]})
    log(f"[escena] escenarios {', '.join(usados)}, {len(g['personajes'])} minifiguras y "
        + ", ".join(f"{a['cantidad']} {a['tipo']}" for a in g["animales"]))
    salida = ruta_nueva(pr.p("02_escena.blend")); previa = ruta_nueva(pr.p("previa/escenarios"))
    inf = blender("b_parabola.py", ["--etapa", "escena", "--proyecto", pr.dir, "--salida", salida, "--previa", previa])
    pr.registrar("escena", salida, informe=inf)
    for n, d in inf["escenarios"].items(): log(f"    {n}: {d['objetos']} objetos de piezas; sitios {', '.join(d['sitios'])}")
    log(f"    {inf['construccion_s']} s ({inf.get('dispositivo')}) -> {salida}")
    for x in inf.get("previas", []): log(f"    -> {x}")
    return salida

def parabola_animacion(op, pr=None):
    pr = pr or abrir_o_crear(op); ent = pr.necesita("escena"); pr.necesita("audio")
    log("[4 animacion] posiciones, acciones, caras con la voz y camara (en dos)")
    salida = ruta_nueva(pr.p("04_animacion.blend"))
    inf = blender("b_parabola.py", ["--etapa", "animacion", "--proyecto", pr.dir, "--salida", salida], blend=ent)
    pr.registrar("animacion", salida, informe=inf)
    for e in inf["escenas"]: log(f"    E{e['id']} {e['escenario']}: {e['plano']}, azimut {e['az']}, f{e['f0']}-{e['f1']}; {', '.join(e['presentes'])}")
    log(f"    {inf['claves']} claves, {inf['claves_en_pares']} en fotogramas pares (deben ser 0) -> {salida}")
    if inf["claves_en_pares"]: log("    aviso: hay claves en fotogramas pares: la animacion no va del todo en dos")
    return salida

def tiempos_cita_entre_comillas(t):
    """La cita va en los subtitulos (misma letra y resalte que el resto, pedido el 2026-12-11), entre comillas latinas."""
    t2 = copy.deepcopy(t)
    for e in t2["escenas"]:
        for ln in e["lineas"]:
            if ln.get("tipo") == "cita": ln["texto"] = f"«{ln['texto'].strip()}»"
    return t2

def parabola_subtitulos(op, pr=None):
    pr = pr or abrir_o_crear(op)
    if not CP.subtitulos_activos(pr.params): log("[subtitulos] desactivados"); return None
    pr.necesita("audio"); t = tiempos_cita_entre_comillas(leer(pr.p("tiempos.json")))
    bl = SM.bloques(t, pr.params)
    carpeta = ruta_nueva(pr.p("subtitulos/fotogramas")); os.makedirs(carpeta)
    escribir(os.path.join(carpeta, "bloques.json"), dict(fps=t["fps"], bloques=bl))
    with open(os.path.join(carpeta, "subtitulos.srt"), "w", encoding="utf-8") as f: f.write(SM.srt(bl, t["fps"]))
    motion = SM.construir_motion(t, pr.params, bl); ruta_m = os.path.join(carpeta, "motion.json"); escribir(ruta_m, motion)
    log(f"[subtitulos] {len(bl)} bloques (con la cita), centro en y={motion['subtitulos']['y']} (Motion Canvas)")
    inf = PM.renderizar(ruta_m, carpeta, log=log)
    pr.registrar("subtitulos", carpeta, bloques=len(bl), fotogramas=inf["fotogramas"], segundos=inf["segundos"])
    log(f"    {inf['fotogramas']} PNG en {inf['segundos']} s -> {carpeta}")
    return carpeta

def parabola_textos(op, pr=None):
    pr = pr or abrir_o_crear(op); pr.necesita("audio"); g = leer(pr.p("guion.json")); t = leer(pr.p("tiempos.json"))
    carpeta = ruta_nueva(pr.p("textos/fotogramas")); os.makedirs(carpeta)
    motion = PA.motion_textos(g, t, pr.params); ruta_m = os.path.join(carpeta, "motion.json"); escribir(ruta_m, motion)
    c = motion["parabola"]["cita"]
    log(f"[textos] gancho «{g['gancho']['texto_pantalla']}», cita {c['ref'] if c else '-'} ({c['version'] if c else ''}) y «{g['cta']}» (Motion Canvas)")
    inf = PM.renderizar(ruta_m, carpeta, log=log)
    pr.registrar("textos", carpeta, fotogramas=inf["fotogramas"], segundos=inf["segundos"])
    log(f"    {inf['fotogramas']} PNG en {inf['segundos']} s -> {carpeta}")
    return carpeta

def capas_logo(pr, g, t):
    """Logo arriba a la izquierda: a color de dia y la version para fondo oscuro en las escenas de noche."""
    if not MA.activa(pr.params): return []
    os.makedirs(pr.p("final"), exist_ok=True)
    ar = float(pr.params.get("logo_ancho", 0.26))
    claro = MA.capa_esquina(pr.params, pr.p("final/capa_logo.png"), posicion="arriba_izquierda", ancho_rel=ar)["ruta"]
    noche = [(te["t0"], te["t1"]) for e, te in zip(g["escenas"], t["escenas"]) if e["momento"] == "noche"]
    if not noche: return [(claro, None)]
    p2 = dict(pr.params, estilo="tecnico", tema="cyberpunk")                  # escena oscura: version para fondo oscuro
    oscuro = MA.capa_esquina(p2, pr.p("final/capa_logo_noche.png"), posicion="arriba_izquierda", ancho_rel=ar)["ruta"]
    dia = []; t0 = 0.0
    for a, b in noche:
        if a > t0: dia.append((t0, a))
        t0 = b
    dia.append((t0, t["duracion"] + 1))
    return [(claro, dia), (oscuro, noche)]

def parabola_previa(op, pr=None):
    """Un fotograma por escena con textos, subtitulos y logo encima, la hoja, las zonas seguras y la revision de Gemini.
    Con --medir N, mide el render final en N fotogramas y estima el total."""
    pr = pr or abrir_o_crear(op); ent = pr.necesita("animacion"); g = leer(pr.p("guion.json")); t = leer(pr.p("tiempos.json"))
    carpeta = ruta_nueva(pr.p("previa/previa"))
    log(f"[previa] un fotograma por escena (Cycles en la {'CPU (COMIC_CPU_ONLY)' if os.environ.get('COMIC_CPU_ONLY') else 'GPU'}, 50 %)")
    inf = blender("b_render.py", ["--proyecto", pr.dir, "--fotogramas", "auto", "--carpeta", carpeta, "--calidad", "previa",
                                  "--muestras", "48"], blend=ent)
    textos = pr.archivo("textos"); subs = subtitulos_vigentes(pr) if CP.subtitulos_activos(pr.params) else None
    logos = capas_logo(pr, g, t); imgs = []
    for i in inf.get("imagenes", []):
        f = i["fotograma"]; tt = (f - 1) / t["fps"]
        capas = [PM.fotograma_png(c, f) if c and os.path.isdir(c) else None for c in (textos, subs)]   # subtitulos encima
        capas += [png for png, cuando in logos if not cuando or any(a <= tt < b for a, b in cuando)]
        dst = i["png"].replace(".png", "_capas.png"); PA.superponer(i["png"], capas, dst); imgs.append(dst)
    hoja = os.path.join(carpeta, "hoja.png")
    if imgs:
        filtro = "".join(f"[{k}:v]scale=300:-2[v{k}];" for k in range(len(imgs)))
        subprocess.run(["ffmpeg", "-v", "error", "-y"] + sum([["-i", x] for x in imgs], []) + ["-filter_complex",
                        filtro + "".join(f"[v{k}]" for k in range(len(imgs))) + f"hstack=inputs={len(imgs)}" if len(imgs) > 1 else filtro + "[v0]null",
                        hoja], check=True, capture_output=True)
    # zonas seguras: el gancho y la escena de la cita
    zonas = []
    cita_id = next((e["id"] for e in t["escenas"] for ln in e["lineas"] if ln.get("tipo") == "cita"), None)
    for k, i in enumerate(inf.get("imagenes", [])):
        if k == 0 or i["escena"] == cita_id:
            z = os.path.join(carpeta, f"zonas_seguras_E{i['escena']}.png"); PA.zonas_seguras(imgs[k], z); zonas.append(z)
    res = dict(imagenes=len(imgs), hoja=hoja, zonas=zonas)
    if getattr(op, "medir", None):
        log(f"[previa] mido el render final en {op.medir} fotogramas…")
        m = blender("b_render.py", ["--proyecto", pr.dir, "--secuencia", os.path.join(carpeta, "medida"), "--paso",
                                    "2" if pr.params.get("render_en_dos", True) else "1", "--medir", str(op.medir),
                                    "--formato", pr.params.get("formato_render", "exr"), "--muestras", str(pr.params["muestras"])],
                    blend=ent)
        res["medida"] = m
        log(f"    {m['s_por_fotograma']} s por fotograma ({m['dispositivo']}); {m['renders_total']} renders: unos {m['estimado_min']} min")
    if not getattr(op, "sin_revision", False) and imgs:
        log(f"    {op.modelo} revisa la previa…")
        resumen = [dict(id=e["id"], proposito=e["proposito"], escenario=e["escenario"], plano=e["plano"], objetivo=e["objetivo"],
                        acciones=[f"{a['actor']} {a['accion']}" for a in e["acciones"]], descripcion=e["descripcion"]) for e in g["escenas"]]
        r, meta = IA.llamar(op, [{"text": json.dumps(resumen, ensure_ascii=False)}, IA.imagen(hoja)], PA.SISTEMA_PREVIA, PA.esquema_previa(), 0.3)
        registrar_ia(pr, "previa", meta); escribir(os.path.join(carpeta, "revision.json"), r); res["revision"] = r
        log(f"    gancho {r['gancho']}/10; {r['global']}")
        for e in r["escenas"]: log(f"    E{e['id']} {e['nota']}/10: {e['problema']} -> {e['cambio']}")
    pr.registrar("previa", carpeta, **{k: v for k, v in res.items() if k != "revision"})
    log(f"    -> {hoja}" + "".join(f"\n    -> {z}" for z in zonas))
    return res

def disco_render(pr):
    """La carpeta de los archivos pesados (params['carpeta_render'], por defecto el HDD). Si esta en un disco extraible sin
    montar (/run/media/<usuario>/<uuid>/…), lo monta con udisksctl. None: dentro del proyecto."""
    base = (pr.params.get("carpeta_render") or "").strip()
    if not base: return None
    m = re.match(r"(/run/media/[^/]+/([^/]+))", base)
    if m and not os.path.ismount(m.group(1)):
        dev = f"/dev/disk/by-uuid/{m.group(2)}"
        if os.path.exists(dev):
            log(f"    monto el disco {dev} (udisksctl)…")
            subprocess.run(["udisksctl", "mount", "-b", dev, "--no-user-interaction"], capture_output=True, text=True, timeout=60)
        if not os.path.ismount(m.group(1)):
            raise SystemExit(f"El disco de {base} no esta montado. Montalo (! udisksctl mount -b {dev}) o cambia "
                             f"--param carpeta_render=<carpeta>.")
    os.makedirs(base, exist_ok=True)
    return base

def carpeta_pesada(pr, rel):
    """Carpeta nueva para archivos pesados: <carpeta_render>/<proyecto>/<rel>[.vN], con un enlace simbolico en el proyecto
    (pr.p(rel)[.vN]), de modo que el resto de etapas la ven como siempre. Sin carpeta_render, dentro del proyecto."""
    base = disco_render(pr); raiz = pr.p(rel)
    nombre = lambda n: raiz if n == 1 else f"{raiz}.v{n}"
    real = lambda local: os.path.join(base, os.path.basename(pr.dir), os.path.relpath(local, pr.dir))
    n = 1
    while os.path.lexists(nombre(n)) or (base and os.path.exists(real(nombre(n)))): n += 1
    local = nombre(n)
    if base:
        os.makedirs(real(local)); os.makedirs(os.path.dirname(local), exist_ok=True); os.symlink(real(local), local)
    else:
        os.makedirs(local)
    return local

def firma_render(pr, ent):
    w, h, pct = CP.resolucion(dict(pr.params, calidad="final")); p = pr.params
    return dict(animacion=os.path.relpath(ent, pr.dir), animacion_mtime=int(os.path.getmtime(ent)), resolucion=f"{w}x{h}",
                formato=p.get("formato_render", "exr"), muestras=int(p["muestras"]), paso=2 if p.get("render_en_dos", True) else 1)

def parabola_render(op, pr=None):
    pr = pr or abrir_o_crear(op); ent = pr.necesita("animacion"); disco_render(pr)
    firma = firma_render(pr, ent); prev = pr.archivo("render")
    if prev and os.path.isfile(os.path.join(prev, "render.json")) and \
            {k: v for k, v in leer(os.path.join(prev, "render.json")).items() if k in firma} == firma:
        carpeta = prev; log("    retomo el render anterior (misma animacion, resolucion, formato y muestras)")
    else:
        carpeta = carpeta_pesada(pr, "render/fotogramas"); escribir(os.path.join(carpeta, "render.json"), firma)
    log(f"[5 render] Cycles (GPU) {firma['resolucion']}, {firma['muestras']} muestras, "
        f"{'EXR multicapa + PNG 16 bits' if firma['formato'] == 'exr' else 'PNG 16 bits'}, "
        f"{'en dos (impares + enlaces en los pares)' if firma['paso'] == 2 else 'todos los fotogramas'} -> "
        f"{os.path.realpath(carpeta)}")
    inf = blender("b_render.py", ["--proyecto", pr.dir, "--secuencia", carpeta, "--paso", str(firma["paso"]),
                                  "--formato", firma["formato"], "--muestras", str(firma["muestras"])], blend=ent, timeout=None)
    escribir(os.path.join(carpeta, "render.json"), dict(firma, **{k: inf.get(k) for k in
             ("dispositivo", "transformada", "s_por_fotograma", "mb_por_fotograma", "renders_total", "enlaces")}))
    pr.registrar("render", carpeta, informe=inf)
    log(f"    {inf['renders']} de {inf['renders_total']} fotogramas en {inf['_segundos']} s ({inf.get('dispositivo')}); "
        f"{inf.get('enlaces', 0)} enlaces")
    return carpeta

def parabola_montaje(op, pr=None):
    pr = pr or abrir_o_crear(op); disco_render(pr)
    fot = pr.necesita("render"); t = leer(pr.p("tiempos.json")); g = leer(pr.p("guion.json")); p = pr.params
    musica = pr.p(pr.d["musica"]) if pr.d.get("musica") else None
    efx = pr.archivo("efectos")
    final = ruta_nueva(pr.p("final/final.mp4"))
    log("[montaje] pelicula + subtitulos + textos + logo a "
        f"{PA.SALIDA_REDES[0]}x{PA.SALIDA_REDES[1]}; voz + efectos + musica (ducking, {p['lufs']:.0f} LUFS)")
    post = carpeta_pesada(pr, "post/paquete"); mezcla_wav = os.path.join(post, "audio", "mezcla.wav")
    if not musica: log("    aviso: sin musica (genera la pista y ejecuta el modo musica con --musica)")
    subs = subtitulos_vigentes(pr) if CP.subtitulos_activos(p) else None
    voz = pr.p(t["mezcla"]) if t.get("mezcla") else None; efx = efx if efx and os.path.exists(efx) else None
    logos = capas_logo(pr, g, t)
    PA.montaje(fot, final, t, p, subtitulos=subs, textos=pr.archivo("textos"), logo=logos, voz=voz, efectos_wav=efx,
               musica=musica, en_dos=p.get("render_en_dos", True), mezcla_wav=mezcla_wav, log=log)
    m = PA.medir(final); log(f"    {m}")
    srt = None
    if subs:
        bl = leer(os.path.join(subs, "bloques.json"))["bloques"]; srt = os.path.splitext(final)[0] + ".srt"
        with open(srt, "w", encoding="utf-8") as f: f.write(SM.srt(bl, t["fps"]))
    log(f"[post] paquete de postproduccion -> {os.path.realpath(post)}")
    paq = PA.paquete_post(post, os.path.realpath(fot), t, g, p, final=final, mezcla_wav=mezcla_wav, srt=srt, subtitulos=subs,
                          textos=pr.archivo("textos"), logos=logos, voz=voz, efectos_wav=efx, musica=musica, log=log)
    pr.registrar("post", post, pistas_video=paq["pistas_video"], pistas_audio=paq["pistas_audio"])
    log(f"    pistas de video: {', '.join(paq['pistas_video'])}; de audio: {', '.join(paq['pistas_audio']) or 'ninguna'}")
    _, te = PA.escena_portada(g, t); tp = (te["t0"] + te["t1"]) / 2          # el logo de dia o de noche, segun esa escena
    logo = next((png for png, cuando in capas_logo(pr, g, t) if not cuando or any(a <= tp < b for a, b in cuando)), None)
    port = PA.portada(fot, t, g, os.path.splitext(final)[0] + "_portada_base.jpg", logo)
    port2 = PA.portada_con_gancho(port, g, os.path.splitext(final)[0] + "_portada.jpg", CP.FUENTE_TECNICA)
    pr.registrar("montaje", final, portada=os.path.relpath(port2, pr.dir), medida=m, musica=bool(musica))
    log(f"    -> {final}\n    -> {port2}")
    return final

def parabola_publicacion(op, pr=None):
    pr = pr or abrir_o_crear(op); final = pr.necesita("montaje"); g = leer(pr.p("guion.json")); p = pr.params
    port = pr.p([h for h in pr.d["historial"] if h["etapa"] == "montaje"][-1].get("portada") or "")
    carpeta = ruta_nueva(pr.p("publicacion/publicacion")); os.makedirs(carpeta)
    cita = PA.cita_del_guion(g)                        # la que sale en el video (NVI), no la del primer guion
    cred = PA.creditos(g, pr.archivo("efectos") and pr.p("audio/efectos.json"),
                       "generada con ElevenLabs Music (Higgsfield)" if pr.d.get("musica") else None)
    texto = (f"PARABOLA: {PA.parabola(g['parabola'])['titulo']} ({', '.join(PA.parabola(g['parabola'])['pasaje'])})\n"
             f"CITA: {PA.ref_corta(cita['ref'])} ({cita['version']}): {cita['texto']}\n"
             f"GUION: {json.dumps(dict(titulo=g['titulo'], gancho=g['gancho'], escenas=PA.guion_para_fidelidad(g), cta=g['cta']), ensure_ascii=False)}\n"
             f"MARCA: Vervux ({p.get('web_marca')})\nSigue la portada del video.")
    log(f"[publicacion] {op.modelo} escribe el copy para YouTube Shorts, Reels y TikTok…")
    partes = [{"text": texto}] + ([IA.imagen(port, "image/jpeg")] if os.path.isfile(port) else [])
    pub, meta = IA.llamar(op, partes, PA.SISTEMA_PUBLICACION, PA.esquema_publicacion(), 0.7)
    registrar_ia(pr, "publicacion", meta); escribir(os.path.join(carpeta, "publicacion.json"), pub)
    tags = lambda tt: " ".join("#" + x.lstrip("#").replace(" ", "") for x in tt)
    with open(os.path.join(carpeta, "creditos.txt"), "w", encoding="utf-8") as f: f.write(cred)
    with open(os.path.join(carpeta, "copy_youtube.txt"), "w", encoding="utf-8") as f:
        f.write(f"{pub['youtube']['titulo']}\n\n{pub['youtube']['texto']}\n\n{tags(pub['youtube']['hashtags'])}\n\n{cred}")
    for red in ("instagram", "tiktok"):
        with open(os.path.join(carpeta, f"copy_{red}.txt"), "w", encoding="utf-8") as f:
            f.write(f"{pub[red]['texto']}\n\n{tags(pub[red]['hashtags'])}\n" + (f"\n{cred}" if red == "instagram" else ""))
    md = os.path.join(carpeta, "publicacion.md")
    with open(md, "w", encoding="utf-8") as f: f.write(PA.publicacion_md(pub, g, os.path.relpath(port, pr.dir), os.path.relpath(final, pr.dir), cred))
    R = pub["revision"]; log(f"    revision: gancho {R['gancho']}/10, claridad {R['claridad']}/10, bucle {R['bucle']}/10")
    pr.registrar("publicacion", md); log(f"    -> {md}")
    return md

def parabola_todo(op):
    """guion -> fidelidad (rehace el guion una vez si hay contradicciones) -> personajes -> audio -> efectos -> musica ->
    escena -> animacion -> subtitulos -> textos -> previa. Se detiene en la previa: el render, cuando lo pidas."""
    if not op.proyecto: op.estilo = "parabola"
    pr = abrir_o_crear(op, crear=True)
    PA.citas_plantilla()
    parabola_guion(op, pr)
    if not op.ejemplo:
        r = parabola_fidelidad(op, pr)
        if r["veredicto"] == "rehacer":
            log("    el guion contradice el texto: lo reescribo una vez con los cambios")
            parabola_guion(op, pr, "CORRIGE ESTO (revision de fidelidad): " + " | ".join(r["cambios"]))
            r = parabola_fidelidad(op, pr)
            if r["veredicto"] == "rehacer" and not op.forzar:
                raise SystemExit("El guion sigue contradiciendo el texto. Revisa fidelidad.json o usa --forzar.")
    parabola_personajes(op, pr); parabola_audio(op, pr); parabola_efectos(op, pr); parabola_musica(op, pr)
    parabola_escena(op, pr); parabola_animacion(op, pr); parabola_subtitulos(op, pr); parabola_textos(op, pr)
    parabola_previa(op, pr)
    log(f"\nPrevia lista: {pr.dir}\nCuando la apruebes:  python3 agente_comic.py render --proyecto {pr.dir}  (y montaje, publicacion)")

def parabola_estado(op):
    pr = abrir_o_crear(op)
    log(f"Proyecto {pr.dir}\n  {pr.d['descripcion']}\n  parabola {pr.params['parabola']}, {pr.params['duracion']:.0f} s")
    for e in ETAPAS_PARABOLA:
        a = pr.archivo(e)
        log(f"  {e:11s} {'OK  ' + os.path.relpath(a, pr.dir) if a and os.path.exists(a) else '--'}")

ETAPAS_PARABOLA = ["guion", "fidelidad", "personajes", "audio", "efectos", "escena", "animacion", "subtitulos", "textos", "previa",
                   "render", "montaje", "publicacion"]
MODOS_PARABOLA = {"catalogo": parabola_catalogo, "guion": parabola_guion, "cita": parabola_cita, "fidelidad": parabola_fidelidad,
                  "personajes": parabola_personajes, "audio": parabola_audio, "visemas": parabola_visemas, "efectos": parabola_efectos, "musica": parabola_musica,
                  "escena": parabola_escena, "objetos": parabola_escena, "animacion": parabola_animacion,
                  "subtitulos": parabola_subtitulos, "textos": parabola_textos, "previa": parabola_previa, "render": parabola_render,
                  "montaje": parabola_montaje, "publicacion": parabola_publicacion, "todo": parabola_todo, "estado": parabola_estado}

# ================================================================ ESTILO REMAKE
def remake_referencia(op, pr=None):
    if pr is None and not op.proyecto: op.estilo = "remake"
    pr = pr or abrir_o_crear(op, crear=not op.proyecto); p = pr.params
    t0, t1 = RM.tramo(p)
    log(f"[referencia] {p['video']} [{p['tramo']}]: planos, clips, audio original y dialogo")
    ref = RM.referencia(p["video"], t0, t1, pr.dir, int(p["fps"]), float(p["umbral_cortes"]), log=log)
    archivar(pr.dir, "referencia.json"); escribir(pr.p("referencia.json"), ref)
    hoja = RM.hoja_planos(ref, pr.dir, ruta_nueva(pr.p("referencia/hoja_planos.png")))
    pr.registrar("referencia", pr.p("referencia.json"), planos=len(ref["planos"]), duracion=ref["duracion"],
                 frases=len(ref["frases"]), hoja=hoja)
    log(f"    {len(ref['frases'])} frases ({len(ref['palabras'])} palabras de los subtitulos automaticos), "
        f"{ref['frame_fin']} fotogramas a {ref['fps']} fps -> {hoja}")
    return ref

def remake_reparto(op, pr=None):
    pr = pr or abrir_o_crear(op); pr.necesita("referencia"); p = pr.params; ref = leer(pr.p("referencia.json"))
    if getattr(op, "asignar", None):                     # cambios a mano: id=Figura (o id=ldraw), sin Gemini
        pr.necesita("reparto"); rep = leer(pr.p("reparto.json")); ids = {x["id"]: x for x in rep["personajes"]}
        for par in op.asignar.split(","):
            pid, fig = (x.strip() for x in par.split("="))
            if pid not in ids: raise SystemExit(f"--asignar: no hay personaje {pid} ({', '.join(ids)})")
            if fig not in RM.FIGURAS_MECABRICKS + ["ldraw"]: raise SystemExit(f"--asignar: figura {fig} desconocida")
            for x in rep["personajes"]:
                if fig != "ldraw" and x["figura"] == fig and x["id"] != pid: x["figura"] = "ldraw"; log(f"    {x['id']} deja {fig}: LDraw")
            ids[pid]["figura"] = fig; ids[pid]["motivo"] = "asignada a mano"
            log(f"    {pid} -> {fig}")
        archivar(pr.dir, "reparto.json"); escribir(pr.p("reparto.json"), rep)
        pr.registrar("reparto", pr.p("reparto.json"), personajes=len(rep["personajes"]), a_mano=op.asignar)
        if os.path.exists(pr.p("planos.json")):
            hoja = RM.hoja_reparto(ref, rep, leer(pr.p("planos.json"))["planos"], pr.dir, ruta_nueva(pr.p("reparto/hoja_reparto.png")))
            log(f"    hoja -> {hoja}")
        return rep
    fig_blend = os.path.expanduser(p["figuras_mecabricks"])
    log(f"[reparto] figuras de Mecabricks de {fig_blend} y personajes del video")
    inf = blender("b_remake.py", ["--etapa", "fichas", "--salida", pr.p("reparto/figuras")], blend=fig_blend)
    rep, meta, av = RM.reparto(op, ref, pr.dir, inf["fichas"], log=log)
    rep["fichas"] = {k: os.path.relpath(v, pr.dir) for k, v in inf["fichas"].items()}
    registrar_ia(pr, "reparto", meta, avisos=av)
    archivar(pr.dir, "reparto.json"); escribir(pr.p("reparto.json"), rep)
    pr.registrar("reparto", pr.p("reparto.json"), personajes=len(rep["personajes"]), avisos=av)
    for x in rep["personajes"]:
        log(f"    {x['id']:24s} {x['papel']:10s} {x['figura']:12s} planos {x['planos'][:12]}{'…' if len(x['planos']) > 12 else ''}  {x['descripcion'][:70]}")
    for a in av: log(f"    aviso: {a}")
    return rep

def remake_planos(op, pr=None, hilos=4):
    """Cada plano a Gemini (clip con audio + 3 cuadros): encuadre, camara, personajes con la caja de su cara, acciones y
    quien dice cada frase. Guarda cada plano en analisis/ (si se corta, sigue donde iba) y junta planos.json y dialogo.json."""
    import concurrent.futures as CF
    pr = pr or abrir_o_crear(op); pr.necesita("reparto"); ref = leer(pr.p("referencia.json")); rep = leer(pr.p("reparto.json"))
    huella = RM.huella_reparto(rep)
    carpeta = pr.p("analisis"); os.makedirs(carpeta, exist_ok=True)
    def uno(pl):
        ruta = os.path.join(carpeta, f"plano_{pl['n']:02d}.json")
        if os.path.exists(ruta):
            d = leer(ruta)
            if d.get("_reparto") == huella: return d, None
        r, meta = RM.analizar_plano(op, ref, pl, rep, pr.dir); r["_reparto"] = huella
        escribir(ruta, r); return r, meta
    log(f"[planos] {len(ref['planos'])} planos a {getattr(op, 'modelo', IA.MODELO)} ({hilos} a la vez)…")
    res = {}
    with CF.ThreadPoolExecutor(hilos) as ex:
        futuros = {ex.submit(uno, pl): pl["n"] for pl in ref["planos"]}
        for f in CF.as_completed(futuros):
            n = futuros[f]; r, meta = f.result(); res[n] = r
            if meta: registrar_ia(pr, f"plano_{n:02d}", meta)
            log(f"    plano {n:2d}: {r['tipo']}, {r['movimiento']}, {', '.join(x['id'] for x in r['personajes']) or '—'}")
    planos = [res[pl["n"]] for pl in ref["planos"]]
    dialogo = RM.quien_dice(planos, ref)
    archivar(pr.dir, "planos.json"); escribir(pr.p("planos.json"), dict(planos=planos))
    archivar(pr.dir, "dialogo.json"); escribir(pr.p("dialogo.json"), dict(frases=dialogo))
    hoja = RM.hoja_reparto(ref, rep, planos, pr.dir, ruta_nueva(pr.p("reparto/hoja_reparto.png")))
    pr.registrar("planos", pr.p("planos.json"), planos=len(planos), frases=len(dialogo), hoja_reparto=hoja)
    quien = {}
    for f in dialogo: quien[f["quien"]] = quien.get(f["quien"], 0) + 1
    log(f"    frases por personaje: {quien} -> {hoja}")
    return planos

def remake_audio(op, pr=None):
    """Turnos de voz de cada personaje (frases seguidas) con su boca: LipSync LEGO sobre el audio original con el texto
    de los subtitulos. La multitud no lleva boca. -> voces.json"""
    pr = pr or abrir_o_crear(op); pr.necesita("planos"); ref = leer(pr.p("referencia.json")); rep = leer(pr.p("reparto.json"))
    dialogo = leer(pr.p("dialogo.json"))["frases"]
    ids = {x["id"] for x in rep["personajes"]}
    ts = RM.turnos(dialogo, ids, duracion=ref["duracion"])
    log(f"[audio] {len(ts)} turnos de voz de {len({t['quien'] for t in ts})} personajes: bocas con LipSync LEGO…")
    n = RM.visemas_turnos(ts, pr.dir, int(ref["fps"]), pr.p(ref["audio"]["original"]), log=log)
    sin = [t for t in ts if not t.get("visemas")]
    fuentes = {}
    for t in ts:
        if t.get("lipsync"): fuentes[t["lipsync"]["fuente"]] = fuentes.get(t["lipsync"]["fuente"], 0) + 1
    archivar(pr.dir, "voces.json"); escribir(pr.p("voces.json"), dict(fps=ref["fps"], turnos=ts))
    pr.registrar("audio", pr.p("voces.json"), turnos=len(ts), con_visemas=n, fuentes=fuentes)
    log(f"    {n}/{len(ts)} turnos con visemas; fuentes {fuentes}" + (f"; sin visemas: {[t['texto'][:30] for t in sin][:5]}" if sin else ""))
    return ts

def remake_escena(op, pr=None):
    """Planta comun (Gemini, puesta.json), atrio LDraw, personajes (Mecabricks o LDraw) y multitud -> 02_escena.blend, y
    fotos de revision de la escena sin animar."""
    pr = pr or abrir_o_crear(op); pr.necesita("planos"); ref = leer(pr.p("referencia.json")); rep = leer(pr.p("reparto.json"))
    planos = leer(pr.p("planos.json"))["planos"]
    huella = RM.huella_reparto(rep)
    pu = leer(pr.p("puesta.json")) if os.path.exists(pr.p("puesta.json")) else None
    if not pu or pu.get("_reparto") != huella or getattr(op, "forzar", False):
        log("[escena] planta de la escena (donde esta cada personaje)")
        pu, meta = RM.puesta(op, ref, rep, planos, pr.dir, log=log); pu["_reparto"] = huella
        registrar_ia(pr, "puesta", meta); archivar(pr.dir, "puesta.json"); escribir(pr.p("puesta.json"), pu)
    for q in pu["personajes"]: log(f"    {q['id']:24s} ({q['x']:6.1f}, {q['y']:6.1f}) mira {q['mira']}")
    salida = ruta_nueva(pr.p("02_escena.blend"))
    log("[escena] atrio, personajes y multitud (Blender)")
    inf = blender("b_remake.py", ["--etapa", "escena", "--proyecto", pr.dir, "--guardar", salida])
    log(f"    {inf['piezas_decorado']} piezas de decorado, {inf['multitud']['personas']} personas en la multitud "
        f"({inf['multitud']['variantes']} variantes), {len(inf['personajes'])} personajes -> {salida}")
    carpeta = ruta_nueva(pr.p("escena/vistas")); vis = blender("b_remake.py", ["--etapa", "vistas", "--salida", carpeta], blend=salida)
    pr.registrar("escena", salida, informe=inf, vistas=vis["vistas"])
    log(f"    vistas -> {carpeta}")
    return salida

def remake_animacion(op, pr=None):
    """Camaras, recolocacion por plano, gestos y bocas sobre la escena vigente -> 04_animacion.blend."""
    pr = pr or abrir_o_crear(op); ent = pr.necesita("escena"); pr.necesita("audio")
    salida = ruta_nueva(pr.p("04_animacion.blend"))
    log("[animacion] plano a plano: camara, personajes, multitud, gestos y bocas")
    args = ["--etapa", "animacion", "--proyecto", pr.dir, "--guardar", salida]
    if getattr(op, "planos", None): args += ["--planos", op.planos]
    inf = blender("b_remake.py", args, blend=ent)
    for p in inf["planos"]:
        log(f"    plano {p['n']:2d} {p['mov']:16s} {p['principal']:22s} lente {p['lente']:5.1f}  otros {len(p['otros'])}  "
            f"escondidos {len(p['escondidos'])}  multitud oculta {p['multitud_oculta']}")
    archivar(pr.dir, "animacion_planos.json"); escribir(pr.p("animacion_planos.json"), inf["planos"])
    pr.registrar("animacion", salida, claves=inf["claves"], segundos=inf["_segundos"])
    log(f"    {inf['claves']} claves -> {salida}")
    return salida

def remake_previa(op, pr=None):
    """Un fotograma por plano (el instante del cuadro b) y hojas original | LEGO para revisar."""
    pr = pr or abrir_o_crear(op); ent = pr.necesita("animacion"); ref = leer(pr.p("referencia.json"))
    carpeta = ruta_nueva(pr.p("previa"))
    log("[previa] un fotograma por plano (Cycles, 50 %, 32 muestras)")
    args = ["--etapa", "previa", "--proyecto", pr.dir, "--salida", carpeta]
    if getattr(op, "planos", None): args += ["--planos", op.planos]
    inf = blender("b_remake.py", args, blend=ent)
    hojas = RM.hojas_comparar(ref, pr.dir, carpeta)
    pr.registrar("previa", carpeta, fotos=len(inf["fotos"]), hojas=[os.path.relpath(h, pr.dir) for h in hojas])
    for h in hojas: log(f"    {h}")
    return carpeta

def remake_estado(op):
    pr = abrir_o_crear(op)
    log(f"Proyecto {pr.dir}\n  {pr.d['descripcion']}\n  {pr.params['video']} [{pr.params['tramo']}]")
    for e in ETAPAS_REMAKE:
        a = pr.archivo(e)
        log(f"  {e:11s} {'OK  ' + os.path.relpath(a, pr.dir) if a and os.path.exists(a) else '--'}")

ETAPAS_REMAKE = ["referencia", "reparto", "planos", "audio", "escena", "animacion", "previa", "render", "montaje"]
MODOS_REMAKE = {"referencia": remake_referencia, "reparto": remake_reparto, "planos": remake_planos, "audio": remake_audio,
                "escena": remake_escena, "animacion": remake_animacion, "previa": remake_previa, "estado": remake_estado}

def estilo_de(op, modo):
    """Estilo del proyecto sobre el que actua el modo: el de --estilo al crear, o el del proyecto (el ultimo si no hay --proyecto)."""
    nuevo = (op.descripcion or modo in ("datos", "productos", "todo", "catalogo") or (op.estilo == "parabola" and modo == "guion")
             or (op.estilo == "remake" and modo == "referencia"))
    if getattr(op, "estilo", None) and nuevo and not op.proyecto: return op.estilo
    ruta = op.proyecto or (os.path.dirname(sorted(glob.glob(os.path.join(PROYECTOS, "*", "proyecto.json")))[-1])
                           if glob.glob(os.path.join(PROYECTOS, "*", "proyecto.json")) else None)
    if ruta and os.path.exists(os.path.join(ruta, "proyecto.json")):
        return leer(os.path.join(ruta, "proyecto.json")).get("parametros", {}).get("estilo")
    return getattr(op, "estilo", None)

# ================================================================ CLI
ETAPAS_RUTA = ["datos", "mapa", "guion", "escena", "animacion", "previa", "render", "render"]


def ruta_datos(op):
    pr = abrir_o_crear(op, crear=True)
    salida = ruta_nueva(pr.p("mapa/datos.json"))
    os.makedirs(os.path.dirname(salida), exist_ok=True)
    cmd = [sys.executable, "-I", os.path.join(COMIC, "ruta.py"), pr.ruta, salida]
    if subprocess.run(cmd).returncode:
        raise SystemExit("No se pudo preparar la cartografía")
    pr.registrar("datos", salida)
    return pr


def ruta_mapa(op, pr=None):
    pr = pr or abrir_o_crear(op)
    salida = ruta_nueva(pr.p("mapa/mapa.blend"))
    inf = blender("b_ruta.py", ["--etapa", "mapa", "--datos", pr.necesita("datos"), "--salida", salida])
    pr.registrar("mapa", salida, informe=inf)
    log(f"{salida} {inf}")


def ruta_guion(op):
    import ruta
    pr = abrir_o_crear(op)
    if not op.ejemplo:
        raise SystemExit("Para revisar la maqueta sin IA usa guion --ejemplo")
    datos = leer(pr.necesita("datos"))
    guion = ruta.guion_ejemplo(datos,pr.params)
    ruta.validar_guion(guion,datos)
    salida = ruta_nueva(pr.p("guion.json"))
    escribir(salida,guion)
    pr.registrar("guion",salida)
    log(salida)


def ruta_blender(op):
    import ruta
    pr = abrir_o_crear(op)
    etapa = op.modo
    ent = {"escena":None,"animacion":"escena","previa":"animacion","render":"animacion"}[etapa]
    salida = ruta_nueva(pr.p("render/ruta.mp4" if etapa=="render" else "previa/ruta.png" if etapa=="previa" else f"escena/{etapa}.blend"))
    os.makedirs(os.path.dirname(salida),exist_ok=True)
    args = ["--etapa",etapa,"--datos",pr.necesita("datos"),"--salida",salida,
            "--mapa",pr.necesita("mapa"),"--guion",pr.necesita("guion"),"--proyecto",pr.ruta]
    if etapa=="animacion":
        km = ruta_nueva(pr.p("escena/km_por_fotograma.json"))
        args.extend(["--km",km])
    inf = blender("b_ruta.py",args,blend=pr.necesita(ent) if ent else None)
    if etapa=="animacion":
        pr.registrar("km_por_fotograma",km)
    if etapa=="render":
        escribir(pr.p("render/informe.json"),inf)
    if etapa=="render":
        escribir(pr.p("render/informe.json"),inf)
    if etapa=="previa":
        ruta.hoja_previa(inf["fotos"],salida,MA.fuente(pr.params))
    pr.registrar(etapa,salida,informe=inf)
    log(f"{salida} {inf}")


def ruta_estado(op):
    pr = abrir_o_crear(op)
    for etapa in ETAPAS_RUTA:
        log(f"{etapa}: {pr.archivo(etapa) or 'pendiente'}")


MODOS_RUTA = dict(datos=ruta_datos, mapa=ruta_mapa, estado=ruta_estado, guion=ruta_guion,
                  escena=ruta_blender, animacion=ruta_blender, previa=ruta_blender, render=ruta_blender)


def main():
    ap = argparse.ArgumentParser(description="Agente de animacion de comic con Grease Pencil (Blender + Gemini)",
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("modo", help="materiales, biblioteca, modelo, guion(0), detalles, arte, enriquecer, objetos(1), rig(2), audio(3), paneles, subtitulos, animacion(4), efectos, previa, render(5), montaje, miniatura, publicacion, todo, estado. "
                    "Estilo anuncio: productos, guion, musica, objetos, animacion, textos, previa, render, montaje, publicacion, todo, estado. "
                    "Estilo parabola: catalogo, guion, cita (cambia solo la cita: NVI), fidelidad, personajes, audio, efectos, musica, escena, animacion, subtitulos, textos, "
                    "previa, render, montaje, publicacion, todo (hasta la previa), estado")
    ap.add_argument("--proyecto", help="carpeta del proyecto (por defecto, el ultimo)")
    ap.add_argument("--descripcion", help="la historia que quieres, en lenguaje natural")
    ap.add_argument("--ejemplo", action="store_true", help="usa el guion de ejemplo (sin IA)")
    ap.add_argument("--audio", help="audio propio (wav/mp3/...) con la narracion; se transcribe y manda en los tiempos")
    ap.add_argument("--iteraciones", type=int, default=2, help="vueltas de previa + revision (por defecto 2)")
    ap.add_argument("--sin-revision", action="store_true", help="la previa solo renderiza, sin Gemini")
    ap.add_argument("--planos", help="remake: solo estos planos (p. ej. 3,6,7)")
    ap.add_argument("--forzar", action="store_true", help="materiales: vuelve a descargar aunque ya existan")
    ap.add_argument("--param", action="append", help="cualquier parametro clave=valor (ver comic_parametros.PARAMS)")
    ap.add_argument("--modelo-3d", dest="modelo_3d", help="estilo tecnico: 'auto' (busca en Poly Haven/Sketchfab y Gemini elige), "
                    "polyhaven:<id>, URL de Poly Haven o Sketchfab, uid de Sketchfab, o un archivo .glb/.gltf/.obj/.fbx/.stl/.blend")
    ap.add_argument("--referencia", help="detalles (estilo tecnico): imagen de referencia del nivel de detalle y los adornos que se buscan")
    ap.add_argument("--densidad", choices=list(CP.DENSIDADES), help="detalles: cuantos adornos por componente (por defecto media)")
    ap.add_argument("--sin-detalles", dest="sin_detalles", action="store_true", help="todo (estilo tecnico): no anade adornos")
    ap.add_argument("--completar", action="store_true", help="detalles: conserva los adornos y solo anade los de piezas sin ellos")
    ap.add_argument("--sin-ia", dest="sin_ia", action="store_true", help="paneles: diseno por reglas fijas, sin Gemini")
    ap.add_argument("--solo-render", dest="solo_render", action="store_true", help="paneles: reutiliza paneles.json (p. ej. editado a mano); miniatura: reutiliza las variantes y el orden de la version vigente")
    ap.add_argument("--musica", help="estilo anuncio y parabola, modo musica: pista de musica (archivo o URL, p. ej. la de Higgsfield)")
    ap.add_argument("--medir", type=int, help="estilo parabola, previa: mide el render final en N fotogramas y estima el total")
    ap.add_argument("--sin-transcripcion", dest="sin_transcripcion", action="store_true",
                    help="estilo parabola, audio: no transcribe las voces para compararlas con el guion")
    ap.add_argument("--asignar", help="estilo remake, modo reparto: figuras a mano sin Gemini, 'id=Figura,id2=ldraw'")
    ap.add_argument("--licencias", default="cc0,cc-by", help="licencias aceptadas de Sketchfab: cc0, cc-by, cc-by-sa (por defecto cc0,cc-by)")
    for k, tipo, dflt, opc, desc in CP.PARAMS:
        flag = "--" + k.replace("_", "-"); desc = f"{desc} (por defecto {dflt})".replace("%", "%%")
        if tipo == "BOOL": ap.add_argument(flag, dest=k, type=lambda s: s.lower() in ("1", "true", "si", "sí", "yes"), help=desc)
        elif tipo == "INT": ap.add_argument(flag, dest=k, type=int, help=desc)
        elif tipo == "FLOAT": ap.add_argument(flag, dest=k, type=float, help=desc)
        else: ap.add_argument(flag, dest=k, choices=opc if opc else None, help=desc)
    ap.add_argument("--modelo", default=IA.MODELO, help=f"modelo Gemini (por defecto {IA.MODELO}; rapido: {IA.MODELO_RAPIDO})")
    ap.add_argument("--cuenta", default=IA.CUENTA); ap.add_argument("--proyecto-gcp", dest="proyecto_gcp", default=IA.PROYECTO)
    ap.add_argument("--region", default=IA.REGION)
    op = ap.parse_args()
    modo = NUMEROS.get(op.modo, op.modo)
    funciones = {"materiales": modo_materiales, "biblioteca": modo_biblioteca, "modelo": modo_modelo, "guion": modo_guion, "objetos": modo_objetos,
                 "detalles": modo_detalles, "arte": modo_arte, "enriquecer": modo_enriquecer, "rig": modo_rig, "audio": modo_audio, "paneles": modo_paneles, "subtitulos": modo_subtitulos, "animacion": modo_animacion, "efectos": modo_efectos,
                 "previa": modo_previa, "render": modo_render, "montaje": modo_montaje, "miniatura": modo_miniatura, "publicacion": modo_publicacion, "todo": modo_todo, "estado": modo_estado}
    if modo == "catalogo": return parabola_catalogo(op)
    if modo not in ("materiales", "biblioteca") and estilo_de(op, modo) == "ruta":
        if modo not in MODOS_RUTA:
            ap.error(f"Modos de ruta disponibles: {', '.join(MODOS_RUTA)}")
        return MODOS_RUTA[modo](op)
    if modo not in ("materiales", "biblioteca") and estilo_de(op, modo) == "parabola":
        if modo not in MODOS_PARABOLA: ap.error(f"el estilo parabola no tiene el modo {modo}: {', '.join(MODOS_PARABOLA)}")
        funciones[modo] = MODOS_PARABOLA[modo]
    if modo not in ("materiales", "biblioteca") and estilo_de(op, modo) == "remake":
        if modo not in MODOS_REMAKE: ap.error(f"el estilo remake no tiene el modo {modo}: {', '.join(MODOS_REMAKE)}")
        funciones[modo] = MODOS_REMAKE[modo]
    if modo not in ("materiales", "biblioteca") and estilo_de(op, modo) == "anuncio":
        if modo not in MODOS_ANUNCIO: ap.error(f"el estilo anuncio no tiene el modo {modo}: {', '.join(MODOS_ANUNCIO)}")
        funciones[modo] = MODOS_ANUNCIO[modo]
    if modo not in funciones: ap.error(f"modo desconocido: {op.modo}")
    if not os.path.exists(CP.FUENTE_TITULOS) and modo not in ("materiales", "estado"):
        log("Faltan las fuentes descargadas: ejecuto antes el modo materiales")
        modo_materiales(op)
    try:
        funciones[modo](op)
    except IA.ErrorIA as e:
        raise SystemExit(f"Error de Vertex AI: {e}")

if __name__ == "__main__":
    main()
