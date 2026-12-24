# ESTILO PARABOLA del agente de comic: shorts verticales (45-60 s) que cuentan las parabolas de Jesus con minifiguras LEGO
# (piezas LDraw), caras animadas, narrador en off y frases cortas de los personajes. Jesus NO aparece. Sin bpy.
#   catalogo   comic/parabolas.json (pasaje, contexto, cita, personajes, escenarios, riesgo en redes)
#   guion      Gemini escribe el guion JSON con los vocabularios de comic_parametros (personajes LDraw, sitios del
#              decorado, acciones, planos) -> guion.json. La cita la pone el validador (citas_nvi.json; Gemini no la escribe)
#   fidelidad  segunda llamada: cada afirmacion del guion frente al pasaje de la RV1909 (dominio publico) -> fidelidad.json
#   audio      voces Gemini TTS por personaje (papel 'narrador' o 'personaje'), con control de ritmo; las escenas empiezan
#              en fotograma impar (animacion en dos) -> tiempos.json + audio/narracion.wav
#   efectos    ambientes y efectos CC0 de Freesound colocados en sus escenas -> audio/efectos.json + efectos.wav
#   musica     el prompt para Higgsfield (ElevenLabs Music) y, con --musica, la pista (anuncio.importar_musica)
#   textos     gancho, tarjeta de la cita y llamada final con Motion Canvas (src/escenas/parabola.tsx)
#   montaje    fotogramas en dos + subtitulos + textos + logo; voz + efectos + musica con ducking y -14 LUFS
#   publicacion copy de YouTube Shorts, Reels y TikTok, titulos alternativos, revision y creditos fijos
# La escena 3D la construye y anima blender/b_parabola.py.
import array, glob, hashlib, json, math, os, re, shutil, subprocess, sys, time, urllib.parse, urllib.request, zipfile

COMIC = os.path.dirname(os.path.abspath(__file__))
if COMIC not in sys.path: sys.path.insert(0, COMIC)
import comic_parametros as CP

CATALOGO = os.path.join(COMIC, "parabolas.json")
CITAS = os.path.join(COMIC, "citas_nvi.json")
RV1909_ZIP = os.path.join(CP.DESCARGAS, "biblia", "spaRV1909_usfm.zip")
RV1909_URL = "https://ebible.org/Scriptures/spaRV1909_usfm.zip"
RV1909 = os.path.join(COMIC, "referencias", "biblia_rv1909", "evangelios.json")
FREESOUND_TOKEN = os.path.expanduser("~/.config/agente_comic/freesound_token")
FREESOUND = os.path.join(CP.DESCARGAS, "freesound")
UA = {"User-Agent": "agente-comic-blender/1.0"}
LIBROS = {"mateo": "MAT", "marcos": "MRK", "lucas": "LUK", "juan": "JHN"}
NOMBRE_LIBRO = {"MAT": "Mateo", "MRK": "Marcos", "LUK": "Lucas", "JHN": "Juan"}
MARCA_CITA = "[CITA]"
AVISO_NVI = ("Texto bíblico tomado de la Santa Biblia, Nueva Versión Internacional® NVI® © 1999, 2015, 2022 por Biblica, "
             "Inc.® Usado con permiso de Biblica, Inc.® Reservados todos los derechos en todo el mundo.")
CREDITOS_FIJOS = [
    "LEGO® es una marca registrada del Grupo LEGO, que no patrocina, autoriza ni respalda este video.",
    "Piezas: biblioteca LDraw.org (CC BY 4.0). Minifiguras, caras y decorados: Vervux.",
    "Voces sintetizadas con Gemini TTS (Google).",
]

def _log(m): print(m, flush=True)

def leer(ruta):
    with open(ruta, encoding="utf-8") as f: return json.load(f)

def escribir(ruta, datos):
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    with open(ruta, "w", encoding="utf-8") as f: json.dump(datos, f, indent=2, ensure_ascii=False)

def _bajar(url, destino, timeout=300):
    os.makedirs(os.path.dirname(destino), exist_ok=True)
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r, open(destino + ".part", "wb") as f:
        shutil.copyfileobj(r, f)
    os.replace(destino + ".part", destino)
    return destino

# ================================================================ catalogo
def catalogo():
    return leer(CATALOGO)["parabolas"]

def parabola(pid):
    for p in catalogo():
        if p["id"] == pid: return p
    raise SystemExit(f"no hay la parabola '{pid}' en {os.path.relpath(CATALOGO, COMIC)} (modo catalogo para verlas)")

def texto_catalogo():
    filas = []
    for p in catalogo():
        hay = all(e in CP.ESCENARIOS_PARABOLA for e in p["escenarios"]) and p["escenarios"] and not p["faltan"]
        filas.append(f"  {p['id']:22s} {p['titulo'][:34]:34s} {', '.join(p['pasaje'])[:26]:26s} riesgo {p['riesgo_redes']:5s} "
                     f"{'listo' if hay else 'faltan: ' + '; '.join(p['faltan'] or ['escenario'])[:60]}")
    return "\n".join(filas)

# ================================================================ Biblia: RV1909 (dominio publico) para comprobar fidelidad
def _usfm_a_versos(texto):
    """USFM de eBible -> {cap: {vers: texto}}: sin marcas de Strong (\\w palabra|strong="..."\\w*), notas ni titulos."""
    t = re.sub(r"\\f .*?\\f\*", "", texto, flags=re.S)
    t = re.sub(r"\\w ([^|\\]*)\|[^\\]*\\w\*", r"\1", t)
    caps, cap, ver = {}, None, None
    for linea in t.splitlines():
        m = re.match(r"\\c (\d+)", linea)
        if m: cap = int(m.group(1)); caps[cap] = {}; ver = None; continue
        if cap is None: continue
        for trozo in re.split(r"(?=\\v \d+)", linea):
            mv = re.match(r"\\v (\d+)\s*(.*)", trozo)
            if mv: ver = int(mv.group(1)); caps[cap][ver] = mv.group(2)
            elif ver and not re.match(r"\\(s\d?|ms|mt|h|toc|id|r|d)\b", trozo.strip()):
                caps[cap][ver] += " " + re.sub(r"\\[a-z0-9]+\*?", " ", trozo)
    for c in caps.values():
        for v in list(c): c[v] = re.sub(r"\s+", " ", re.sub(r"\\[a-z0-9]+\*?", " ", c[v])).replace(" ,", ",").replace(" .", ".").strip()
    return caps

def asegurar_rv1909(log=_log):
    """Descarga una vez la RV1909 (eBible.org, dominio publico) y guarda los cuatro evangelios en referencias/."""
    if os.path.exists(RV1909): return RV1909
    if not os.path.exists(RV1909_ZIP):
        log("    descargo la Reina-Valera 1909 (dominio publico, eBible.org)…"); _bajar(RV1909_URL, RV1909_ZIP)
    out = {}
    with zipfile.ZipFile(RV1909_ZIP) as z:          # solo se leen los .usfm de texto; nada se ejecuta
        for n in z.namelist():
            libro = next((c for c in LIBROS.values() if re.search(rf"\d+-{c}spa", n)), None)
            if libro: out[libro] = _usfm_a_versos(z.read(n).decode("utf-8", "replace"))
    escribir(RV1909, dict(fuente="Reina-Valera 1909 (dominio publico), eBible.org " + RV1909_URL, libros=out))
    return RV1909

def _ref(ref):
    """'Lucas 15:3-7' -> ('LUK', 15, 3, 7)."""
    m = re.match(r"\s*([A-Za-záéíóú]+)\s+(\d+):(\d+)(?:-(\d+))?", ref)
    if not m: raise ValueError(f"referencia no valida: {ref}")
    libro = LIBROS.get(CP._ascii(m.group(1)).lower())
    if not libro: raise ValueError(f"libro no soportado: {ref}")
    return libro, int(m.group(2)), int(m.group(3)), int(m.group(4) or m.group(3))

def texto_rv1909(refs):
    """Texto de una o varias referencias ('Lucas 15:3-7'), con el numero de cada versiculo."""
    libros = leer(asegurar_rv1909())["libros"]; out = []
    for ref in ([refs] if isinstance(refs, str) else refs):
        libro, c, v0, v1 = _ref(ref)
        cap = libros[libro][str(c)]
        out.append(f"{ref}: " + " ".join(f"[{v}] {cap[str(v)]}" for v in range(v0, v1 + 1) if str(v) in cap))
    return "\n".join(out)

# ================================================================ cita final (NVI: la pone el usuario)
def citas_plantilla():
    """Crea o completa comic/citas_nvi.json con una entrada vacia por parabola (texto lo copia el usuario de la NVI)."""
    d = leer(CITAS) if os.path.exists(CITAS) else {"_como": "Copia en 'texto' el versiculo de la NVI tal cual (Biblica) "
            "y pon 'verificado': true. Mientras no este verificado, el video usa la RV1909 (dominio publico) y lo avisa. "
            "'aviso' es el texto de copyright que va en la descripcion.", "citas": {}}
    nuevas = 0
    for p in catalogo():
        if p["id"] not in d["citas"]:
            d["citas"][p["id"]] = dict(ref=p["cita"], texto="", verificado=False, aviso=AVISO_NVI); nuevas += 1
    if nuevas or not os.path.exists(CITAS): escribir(CITAS, d)
    return d

def cita_para(pid):
    """La cita de la tarjeta: la NVI verificada por el usuario o, si falta, la RV1909 (con aviso)."""
    c = citas_plantilla()["citas"].get(pid) or {}
    ref = c.get("ref") or parabola(pid)["cita"]
    if c.get("verificado") and str(c.get("texto") or "").strip():
        return dict(ref=ref, texto=c["texto"].strip(), version="NVI", verificado=True, aviso=c.get("aviso") or AVISO_NVI)
    rv = texto_rv1909(ref).split(": ", 1)[1]
    rv = re.sub(r"\[\d+\]\s*", "", rv).strip()
    return dict(ref=ref, texto=rv, version="RV1909", verificado=False, aviso="Reina-Valera 1909 (dominio público).")

def actualizar_cita(g, pid):
    """Pone en la linea de la cita (tipo «cita») el texto vigente de citas_nvi.json (o la RV1909). Devuelve (cambio, cita)."""
    cita = cita_para(pid)
    ln = next((ln for e in g["escenas"] for ln in e["lineas"] if ln.get("tipo") == "cita"), None)
    if ln is None: raise SystemExit("El guion no tiene linea de cita (tipo «cita»): rehaz el guion.")
    antes = (ln["texto"], ln.get("version"), ln.get("ref"), g.get("cita"))
    ln.update(texto=cita["texto"], ref=cita["ref"], version=cita["version"])
    g["cita"] = cita                                   # los creditos y el copy leen g["cita"]: que no se quede en la anterior
    return antes != (ln["texto"], ln["version"], ln["ref"], g["cita"]), cita

def cita_del_guion(g):
    """La cita que sale en el video (la linea «cita»), con su aviso. En guiones de antes del arreglo, `cita` cambiaba la
    linea pero no g["cita"], y los creditos decian RV1909 bajo un video con la NVI."""
    c = dict(g.get("cita") or {})
    ln = next((ln for e in g["escenas"] for ln in e["lineas"] if ln.get("tipo") == "cita"), None)
    if ln is None or (ln.get("version"), ln["texto"]) == (c.get("version"), c.get("texto")): return c
    v = cita_para(g["parabola"])
    if (v["version"], v["texto"]) == (ln.get("version"), ln["texto"]): return v
    nvi = ln.get("version") == "NVI"
    return dict(ref=ln.get("ref") or c.get("ref"), texto=ln["texto"], version=ln.get("version") or c.get("version"),
                verificado=nvi, aviso=AVISO_NVI if nvi else "Reina-Valera 1909 (dominio público).")

def ref_corta(ref):
    libro, c, v0, v1 = _ref(ref)
    return f"{NOMBRE_LIBRO[libro]} {c}:{v0}" + (f"-{v1}" if v1 != v0 else "")

# ================================================================ guion
SISTEMA_GUION = """Eres guionista y director de shorts verticales (YouTube Shorts, Reels, TikTok) de animacion LEGO que
cuentan las parabolas de Jesus a un PUBLICO GENERAL: gente curiosa que no da la fe por supuesta. Un generador en Blender
rueda el guion con minifiguras armadas con piezas LEGO reales (caras animadas: boca, parpadeo y emociones), decorados de
ladrillos y animacion 'en dos' (stop motion). Tu escribes el guion JSON.

REGLAS DE CONTENIDO (obligatorias)
- JESUS NO APARECE NUNCA como personaje ni habla con voz propia. Se le nombra en tercera persona ('Jesus conto...').
  Para el contexto (a quien y por que lo conto) se muestra a los OYENTES (sitio 'oyentes' de la aldea), con plano
  'subjetivo' desde el sitio 'maestro', que siempre queda vacio.
- Fiel al PASAJE (RV1909 de referencia): la historia, el orden y lo que hacen los personajes salen del texto. Puedes
  anadir detalles visuales (luz, paisaje, gestos) y frases cortas de los personajes que digan lo mismo que el texto con
  otras palabras; nada que lo contradiga ni nuevas ensenanzas. La interpretacion, breve y sobria.
- La CITA: en la escena 'ensenanza', UNA linea del narrador con el texto exacto "[CITA]" (el generador pone ahi el
  versiculo de la NVI; tu no lo escribas). Esa linea va sola o con una frase corta antes.
- Espanol latino neutro (ustedes, nada de vosotros), frases cortas y orales. Sin emojis.
- MODERACION EN REDES: nada de palabras que penalizan los algoritmos (muerte, morir, matar, sangre, suicidio...): usa
  'perdido', 'lejos', 'en peligro'.

ESTRUCTURA (6-8 escenas; DURACION objetivo en segundos; maximo unas 2,5 palabras por segundo en total):
1. gancho (2-4 s): empieza con una ACCION ya en marcha (nada de presentaciones) y 'gancho.texto_pantalla' de 2-6
   palabras: una pregunta que intrigue ('¿99 o 1?'). Una linea corta, de un personaje o del narrador.
2. contexto: a quien se la conto y por que (CONTEXTO del catalogo), con los oyentes.
3-5. historia (y un 'giro'): la parabola como historia con tension y giro, con el narrador y 1-2 frases de personajes.
6. ensenanza: la cita ([CITA]) y, si hace falta, una frase sobria que la conecte con la vida de hoy.
7. cierre (2-4 s): una frase final breve y una llamada a la accion en 'cta' (texto de pantalla, 3-7 palabras, p. ej.
   'Sigue la serie: una parabola cada semana'). MISMO escenario, sitio y plano que el gancho (el video vuelve al
   principio y se ve en bucle).

PERSONAJES: como mucho 3 con voz (mas el narrador) y 6 en total; cada uno con 'voz' distinta entre si y distinta de la
del NARRADOR (las femeninas para mujeres). Vestuario de la Palestina del siglo I con los vocabularios (tunicas, mantos,
telas en la cabeza; nada moderno). Piel en tonos naturales de los PIELES. 'pelo' y 'tocado' no van juntos (si hay
tocado, pelo 'ninguno'). Los animales en 'animales' (un rebano grande es UN animal con 'cantidad').
ESCENAS: 'escenario' y 'sitio' de los ESCENARIOS (los sitios son marcas del decorado: no inventes otros);
'presentes' = quien esta en la escena, en que sitio, a quien mira ('camara', un actor o un sitio) y con que emocion;
'acciones' de los vocabularios, con 'hacia' (sitio o actor) e 'inicio'/'fin' como fraccion de la escena (0-1).
'objetivo' de la camara: un actor, 'grupo' (los presentes) o 'paisaje'. Varia planos y no repitas el mismo dos veces
seguidas (salvo el cierre, que repite el del gancho). 'duracion' = segundos minimos que necesita la escena (caminar
lejos o una accion larga); la voz manda. 'sonidos': 'ambiente' (busqueda en INGLES para Freesound, p. ej. 'sheep field
birds', 'night crickets wind', 'village crowd murmur') y 0-3 'efectos' (busqueda en ingles + momento 0-1, p. ej.
'sheep bleat', 'footsteps gravel', 'cheering small group').
MUSICA: 'prompt' en INGLES para un generador instrumental (ElevenLabs Music): ambiente de Oriente Medio antiguo (oud,
duduk, ney, percusion de marco suave), con los segundos de cada parte (calma, busqueda tensa, alegria, cierre) y sin voces."""

def esquema_guion():
    S, N, I = {"type": "STRING"}, {"type": "NUMBER"}, {"type": "INTEGER"}
    E = lambda vals: {"type": "STRING", "enum": list(vals)}
    A = lambda it: {"type": "ARRAY", "items": it}
    def obj(props, orden=None):
        return {"type": "OBJECT", "properties": props, "required": list(props), "propertyOrdering": orden or list(props)}
    personaje = obj(dict(id=S, papel=S, nombre=S, voz=E(CP.VOCES), edad=E(CP.EDADES), piel=E(CP.PIELES_LDRAW),
                         ropa=E(CP.COLORES_ROPA), piernas=E(["piernas", "tunica"]), color_piernas=E(CP.COLORES_ROPA),
                         tocado=E(CP.TOCADOS_LDRAW), color_tocado=E(CP.COLORES_ROPA), pelo=E(CP.PELOS_LDRAW),
                         color_pelo=E(CP.COLORES_PELO), manto=E(CP.MANTOS_LDRAW), color_manto=E(CP.COLORES_ROPA),
                         cara=E(CP.BASES_CARA), objeto=E(CP.OBJETOS_MANO)))
    animal = obj(dict(id=S, tipo=E(CP.ANIMALES_LDRAW), cantidad=I))
    presente = obj(dict(actor=S, sitio=S, mira=S, emocion=E(CP.EMOCIONES)))
    accion = obj(dict(actor=S, accion=E(sorted(set(CP.ACCIONES_MINIFIG) | set(CP.ACCIONES_ANIMAL))), hacia=S, inicio=N, fin=N))
    linea = obj(dict(quien=S, texto=S, emocion=E(CP.EMOCIONES)))
    sonidos = obj(dict(ambiente=S, efectos=A(obj(dict(busqueda=S, momento=N)))))
    escena = obj(dict(id=I, proposito=E(CP.PROPOSITOS_PARABOLA), escenario=E(CP.ESCENARIOS_PARABOLA), momento=E(CP.MOMENTOS_LUZ),
                      plano=E(CP.PLANOS_MINIFIG), movimiento=E(CP.MOVIMIENTOS_MINIFIG), objetivo=S, duracion=N,
                      presentes=A(presente), acciones=A(accion), lineas=A(linea), sonidos=sonidos, descripcion=S))
    return obj(dict(titulo=S, gancho=obj(dict(texto_pantalla=S, clave=A(S))), personajes=A(personaje), animales=A(animal),
                    escenas=A(escena), ensenanza=S, cta=S, musica=obj(dict(prompt=S, ambiente=S))))

def vocabulario_parabola():
    sitios = "; ".join(f"{k} ({v['desc']}): " + ", ".join(f"{s} = {d}" for s, d in v["sitios"].items())
                       for k, v in CP.ESCENARIOS_PARABOLA.items())
    return (f"ESCENARIOS Y SITIOS: {sitios}\nMOMENTOS: {CP.MOMENTOS_LUZ}\nPLANOS: {CP.PLANOS_MINIFIG}\n"
            f"MOVIMIENTOS: {CP.MOVIMIENTOS_MINIFIG}\nACCIONES DE PERSONAJE: {CP.ACCIONES_MINIFIG}\n"
            f"ACCIONES DE ANIMAL: {CP.ACCIONES_ANIMAL}\nPROPOSITOS: {CP.PROPOSITOS_PARABOLA}\n"
            f"VOCES: {CP.VOCES}\nPIELES: {list(CP.PIELES_LDRAW)}; ROPA (colores): {list(CP.COLORES_ROPA)}; PELO (colores): "
            f"{list(CP.COLORES_PELO)}\nTOCADOS: {list(CP.TOCADOS_LDRAW)}; PELOS: {list(CP.PELOS_LDRAW)}; MANTOS: "
            f"{list(CP.MANTOS_LDRAW)}; CARAS (barba pintada): {CP.BASES_CARA}; OBJETOS EN LA MANO: {list(CP.OBJETOS_MANO)}\n"
            f"PAPELES (pistas de vestuario): {CP.PAPELES_PARABOLA}\nEMOCIONES: {CP.EMOCIONES}\nANIMALES: {list(CP.ANIMALES_LDRAW)}")

def _limpio(t, n=60): return re.sub(r"\s+", " ", str(t or "")).strip()[:n * 8]
def _pal(t, n): return " ".join(re.sub(r"\s+", " ", str(t or "")).strip().split()[:n])
def _num(v, d, lo, hi):
    try: return max(lo, min(hi, float(v)))
    except (TypeError, ValueError): return d
def _id(t, defecto): return CP.slug(str(t or ""), 24).replace("-", "_") or defecto

JESUS = re.compile(r"\bjes[uú]s\b|\bcristo\b|\bmaestro\b|\bsenor jesus\b", re.I)

def validar_guion(g, pid, params):
    """Guion de Gemini -> guion limpio y coherente con los vocabularios. Devuelve (guion, avisos). Lanza ValueError si
    no se puede rodar (sin escenas, Jesus como personaje...)."""
    av = []; cat = parabola(pid)
    voz_n = params.get("voz_narrador", "Charon")
    # ---- personajes
    pers, ids, voces = [], set(), {voz_n}
    for k, p in enumerate((g.get("personajes") or [])[:6]):
        pid_ = _id(p.get("id"), f"p{k + 1}")
        while pid_ in ids: pid_ += "_b"
        if JESUS.search(f"{p.get('papel')} {p.get('nombre')} {p.get('id')}"):
            raise ValueError(f"el guion pone a Jesus como personaje ({p.get('nombre')}); Jesus no aparece")
        voz = p.get("voz") if p.get("voz") in CP.VOCES else "Puck"
        if voz in voces:
            libre = next((v for v, d in CP.VOCES.items() if v not in voces and d.split(",")[0] == CP.VOCES[voz].split(",")[0]), None)
            if libre: av.append(f"{pid_}: voz {voz} repetida -> {libre}"); voz = libre
        voces.add(voz)
        tocado = p.get("tocado") if p.get("tocado") in CP.TOCADOS_LDRAW else "ninguno"
        pelo = p.get("pelo") if p.get("pelo") in CP.PELOS_LDRAW else "ninguno"
        if tocado != "ninguno" and pelo != "ninguno": pelo = "ninguno"
        e = lambda k, voc, d: p.get(k) if p.get(k) in voc else d
        pers.append(dict(id=pid_, papel=_pal(p.get("papel"), 3) or "vecino", nombre=_pal(p.get("nombre"), 3), voz=voz,
                         edad=e("edad", CP.EDADES, "adulto"), piel=e("piel", CP.PIELES_LDRAW, "nougat"),
                         ropa=e("ropa", CP.COLORES_ROPA, "tan"), piernas=e("piernas", ("piernas", "tunica"), "piernas"),
                         color_piernas=e("color_piernas", CP.COLORES_ROPA, "tan_oscuro"), tocado=tocado,
                         color_tocado=e("color_tocado", CP.COLORES_ROPA, "tan"), pelo=pelo,
                         color_pelo=e("color_pelo", CP.COLORES_PELO, "marron_oscuro"), manto=e("manto", CP.MANTOS_LDRAW, "ninguno"),
                         color_manto=e("color_manto", CP.COLORES_ROPA, "marron_rojizo"), cara=e("cara", CP.BASES_CARA, "vacia"),
                         objeto=e("objeto", CP.OBJETOS_MANO, "ninguno")))
        ids.add(pid_)
    if not pers: raise ValueError("el guion no tiene personajes")
    # ---- animales
    anim = []
    for k, a in enumerate((g.get("animales") or [])[:4]):
        aid = _id(a.get("id"), f"a{k + 1}")
        while aid in ids: aid += "_b"
        anim.append(dict(id=aid, tipo=a.get("tipo") if a.get("tipo") in CP.ANIMALES_LDRAW else "oveja",
                         cantidad=int(_num(a.get("cantidad"), 1, 1, 99)))); ids.add(aid)
    es_animal = {a["id"] for a in anim}; personas = {p["id"] for p in pers}
    # ---- escenas
    escenas = []
    for k, e in enumerate((g.get("escenas") or [])[:9]):
        esc = e.get("escenario") if e.get("escenario") in CP.ESCENARIOS_PARABOLA else "campo"
        sitios = CP.ESCENARIOS_PARABOLA[esc]["sitios"]
        def sitio(s, defecto=None):
            if s in sitios and s != "maestro": return s
            return defecto or next(iter(sitios))
        presentes, vistos = [], set()
        for q in e.get("presentes") or []:
            a = q.get("actor")
            if a not in ids or a in vistos: continue
            vistos.add(a)
            mira = q.get("mira") if (q.get("mira") in ids or q.get("mira") in sitios or q.get("mira") == "camara") else "camara"
            presentes.append(dict(actor=a, sitio=sitio(q.get("sitio")), mira=mira,
                                  emocion=q.get("emocion") if q.get("emocion") in CP.EMOCIONES else "neutral"))
        acciones = []
        for ac in (e.get("acciones") or [])[:8]:
            a = ac.get("actor"); tipo = ac.get("accion")
            if a not in ids: continue
            voc = CP.ACCIONES_ANIMAL if a in es_animal else CP.ACCIONES_MINIFIG
            if tipo not in voc: av.append(f"escena {k + 1}: accion {tipo} no vale para {a}"); continue
            if a not in vistos:                                 # quien actua tiene que estar presente
                presentes.append(dict(actor=a, sitio=next(iter(sitios)), mira="camara", emocion="neutral")); vistos.add(a)
            hacia = ac.get("hacia") if (ac.get("hacia") in ids or ac.get("hacia") in sitios) else ""
            i0 = _num(ac.get("inicio"), 0.0, 0.0, 0.95); i1 = _num(ac.get("fin"), 1.0, i0 + 0.05, 1.0)
            acciones.append(dict(actor=a, accion=tipo, hacia=hacia, inicio=round(i0, 2), fin=round(i1, 2)))
        lineas = []
        for ln in (e.get("lineas") or [])[:5]:
            q = ln.get("quien") if ln.get("quien") in personas else "narrador"
            texto = MARCA_CITA if MARCA_CITA in str(ln.get("texto") or "") else _pal(ln.get("texto"), 40)
            if not texto: continue
            if q != "narrador" and q not in vistos:
                presentes.append(dict(actor=q, sitio=next(iter(sitios)), mira="camara", emocion="neutral")); vistos.add(q)
            lineas.append(dict(quien=q, texto=texto, emocion=ln.get("emocion") if ln.get("emocion") in CP.EMOCIONES else "neutral"))
        obj = e.get("objetivo") if (e.get("objetivo") in vistos or e.get("objetivo") in ("grupo", "paisaje")) else \
            (presentes[0]["actor"] if presentes else "paisaje")
        plano = e.get("plano") if e.get("plano") in CP.PLANOS_MINIFIG else "medio"
        if plano == "subjetivo" and esc != "aldea": plano = "conjunto"; av.append(f"escena {k + 1}: 'subjetivo' solo en la aldea")
        son = e.get("sonidos") or {}
        efs = [dict(busqueda=_pal(x.get("busqueda"), 6), momento=round(_num(x.get("momento"), 0.3, 0.0, 0.95), 2))
               for x in (son.get("efectos") or [])[:3] if _pal(x.get("busqueda"), 6)]
        escenas.append(dict(id=k + 1, proposito=e.get("proposito") if e.get("proposito") in CP.PROPOSITOS_PARABOLA else "historia",
                            escenario=esc, momento=e.get("momento") if e.get("momento") in CP.MOMENTOS_LUZ else "dorada",
                            plano=plano, movimiento=e.get("movimiento") if e.get("movimiento") in CP.MOVIMIENTOS_MINIFIG else "fijo",
                            objetivo=obj, duracion=round(_num(e.get("duracion"), 3.0, 1.5, 12.0), 1), presentes=presentes,
                            acciones=acciones, lineas=lineas,
                            sonidos=dict(ambiente=_pal(son.get("ambiente"), 6), efectos=efs), descripcion=_limpio(e.get("descripcion"), 50)))
    if len(escenas) < 4: raise ValueError(f"el guion tiene {len(escenas)} escenas (minimo 4)")
    if escenas[0]["proposito"] != "gancho": escenas[0]["proposito"] = "gancho"; av.append("la primera escena pasa a ser el gancho")
    if escenas[-1]["proposito"] != "cierre": escenas[-1]["proposito"] = "cierre"; av.append("la ultima escena pasa a ser el cierre")
    # el texto del gancho va arriba (12-34 % del alto): en plano medio o mas cerrado taparia la cara -> conjunto
    g0, gf = escenas[0], escenas[-1]
    if g0["plano"] in ("medio", "primer_plano", "detalle"):
        av.append(f"gancho: plano conjunto en vez de {g0['plano']} (el texto del gancho, arriba, taparia la cara)")
        g0["plano"] = "conjunto"
    # cierre en bucle: mismo escenario y plano que el gancho
    if (gf["escenario"], gf["plano"]) != (g0["escenario"], g0["plano"]):
        av.append(f"cierre: escenario y plano como el gancho ({g0['escenario']}, {g0['plano']}) para el bucle")
        gf["escenario"], gf["plano"] = g0["escenario"], g0["plano"]
        sit = CP.ESCENARIOS_PARABOLA[g0["escenario"]]["sitios"]
        for q in gf["presentes"]:
            if q["sitio"] not in sit: q["sitio"] = next(iter(sit))
    # ---- la cita: una linea [CITA] del narrador en la ensenanza (si no la hay, se anade)
    cita = cita_para(pid)
    con = [(e, ln) for e in escenas for ln in e["lineas"] if ln["texto"] == MARCA_CITA]
    if not con:
        ens = next((e for e in escenas if e["proposito"] == "ensenanza"), escenas[-2])
        ens["proposito"] = "ensenanza"; ens["lineas"].append(dict(quien="narrador", texto=MARCA_CITA, emocion="neutral"))
        con = [(ens, ens["lineas"][-1])]; av.append(f"escena {ens['id']}: anadida la linea de la cita")
    for e, ln in con[1:]: e["lineas"].remove(ln)
    e, ln = con[0]
    ln.update(quien="narrador", texto=cita["texto"], tipo="cita", ref=cita["ref"], version=cita["version"])
    if not cita["verificado"]:
        av.append(f"la cita {cita['ref']} va en RV1909: copia el texto NVI en {os.path.relpath(CITAS, COMIC)} y pon verificado: true")
    # ---- ritmo: palabras totales frente a la duracion
    dur = float(params.get("duracion") or 52)
    palabras = sum(len(l["texto"].split()) for e in escenas for l in e["lineas"])
    if palabras / dur > 2.7: av.append(f"{palabras} palabras para {dur:.0f} s ({palabras / dur:.1f}/s): el video saldra mas largo")
    out = dict(estilo="parabola", parabola=pid, titulo=_pal(g.get("titulo"), 12) or cat["titulo"],
               gancho=dict(texto_pantalla=_pal((g.get("gancho") or {}).get("texto_pantalla"), 6),
                           clave=[_pal(c, 2) for c in ((g.get("gancho") or {}).get("clave") or [])][:2]),
               personajes=pers, animales=anim, escenas=escenas, cita=cita,
               ensenanza=_pal(g.get("ensenanza"), 30), cta=_pal(g.get("cta"), 8) or "Sigue la serie: una parábola cada semana",
               musica=dict(prompt=str((g.get("musica") or {}).get("prompt") or "")[:900], ambiente=_pal((g.get("musica") or {}).get("ambiente"), 12)))
    malas = CP.aviso_redes(dict(titulo=out["titulo"], escenas=[dict(lineas=[l for l in e["lineas"] if l.get("tipo") != "cita"]) for e in escenas]))
    if malas: av.append(malas)
    return out, av

def texto_para_guion(pid, params, descripcion=""):
    p = parabola(pid)
    return (f"PARABOLA: {p['titulo']} ({', '.join(p['pasaje'])}; paralelos {', '.join(p['paralelos']) or '-'})\n"
            f"PASAJE (RV1909, referencia de fidelidad):\n{texto_rv1909(p['pasaje'])}\n"
            f"CONTEXTO:\n{texto_rv1909(p['contexto']) if p['contexto'] else '(sin contexto inmediato)'}\n"
            f"CITA de la tarjeta final: {p['cita']} (la pone el generador en la linea [CITA])\n"
            f"NOTAS DEL CATALOGO: {p['notas']}\nPERSONAJES TIPICOS: {', '.join(p['personajes'])}; ANIMALES: "
            f"{', '.join(p['animales']) or '-'}; ESCENARIOS DISPONIBLES: {', '.join(p['escenarios']) or 'campo, pedregal, aldea'}\n"
            f"NARRADOR: voz {params.get('voz_narrador', 'Charon')} ({CP.VOCES.get(params.get('voz_narrador', 'Charon'), '')})\n"
            f"DURACION: {params.get('duracion', 52):.0f} s\n" + (f"INDICACIONES DEL USUARIO: {descripcion}\n" if descripcion else "") +
            "\n" + vocabulario_parabola())

def escribir_guion(op, pid, params, descripcion="", log=_log):
    import ia_vertex as IA
    log(f"    {getattr(op, 'modelo', '')} escribe el guion de «{parabola(pid)['titulo']}»…")
    bruto, meta = IA.llamar(op, [{"text": texto_para_guion(pid, params, descripcion)}], SISTEMA_GUION, esquema_guion(), 0.8)
    g, av = validar_guion(bruto, pid, params)
    return g, av, meta, bruto

def resumen_guion(g, log=_log):
    log(f"    «{g['titulo']}» — gancho «{g['gancho']['texto_pantalla']}»; cita {g['cita']['ref']} ({g['cita']['version']})")
    log("    personajes: " + ", ".join(f"{p['id']} ({p['papel']}, {p['voz']})" for p in g["personajes"]) +
        "; animales: " + ", ".join(f"{a['id']} ({a['tipo']} x{a['cantidad']})" for a in g["animales"]))
    for e in g["escenas"]:
        acc = ", ".join(f"{a['actor']}:{a['accion']}" + (f"->{a['hacia']}" if a["hacia"] else "") for a in e["acciones"])
        log(f"    E{e['id']} [{e['proposito']}] {e['escenario']}/{e['momento']} {e['plano']}/{e['movimiento']} -> {e['objetivo']}"
            + (f"  {acc}" if acc else ""))
        for ln in e["lineas"]:
            log(f"        {ln['quien']} ({ln['emocion']}): {ln['texto'][:110]}")
    log(f"    cta: «{g['cta']}»")

# ---------------------------------------------------------------- guion de ejemplo (sin IA): el piloto, La oveja perdida
def guion_ejemplo(params=None):
    P = lambda actor, sitio, mira="camara", emocion="neutral": dict(actor=actor, sitio=sitio, mira=mira, emocion=emocion)
    A = lambda actor, accion, hacia="", i=0.0, f=1.0: dict(actor=actor, accion=accion, hacia=hacia, inicio=i, fin=f)
    L = lambda quien, texto, emocion="neutral": dict(quien=quien, texto=texto, emocion=emocion)
    S = lambda amb, *efs: dict(ambiente=amb, efectos=[dict(busqueda=b, momento=m) for b, m in efs])
    bruto = dict(
        titulo="La oveja perdida", gancho=dict(texto_pantalla="¿99 o 1?", clave=["1"]),
        personajes=[
            dict(id="pastor", papel="pastor", nombre="Eliab", voz="Iapetus", edad="adulto", piel="nougat_medio", ropa="tan_oscuro",
                 piernas="piernas", color_piernas="marron_rojizo", tocado="tela", color_tocado="tan", pelo="ninguno",
                 color_pelo="negro", manto="ninguno", color_manto="marron_rojizo", cara="barba_corta", objeto="cayado"),
            dict(id="fariseo", papel="fariseo", nombre="Simon", voz="Enceladus", edad="mayor", piel="nougat", ropa="blanco",
                 piernas="tunica", color_piernas="blanco", tocado="tela", color_tocado="azul_arena", pelo="ninguno",
                 color_pelo="gris", manto="ninguno", color_manto="azul_oscuro", cara="barba_gris", objeto="ninguno"),
            dict(id="recaudador", papel="recaudador", nombre="Levi", voz="Puck", edad="adulto", piel="nougat_claro", ropa="rojo_oscuro",
                 piernas="piernas", color_piernas="marron_oscuro", tocado="ninguno", color_tocado="tan", pelo="corto",
                 color_pelo="negro", manto="ninguno", color_manto="tan", cara="vacia", objeto="copa"),
            dict(id="vecina", papel="vecina", nombre="Rut", voz="Laomedeia", edad="adulto", piel="nougat_medio", ropa="azul_arena",
                 piernas="tunica", color_piernas="tan", tocado="capucha", color_tocado="verde_arena", pelo="ninguno",
                 color_pelo="negro", manto="ninguno", color_manto="tan", cara="vacia", objeto="ninguno"),
            dict(id="vecino", papel="vecino", nombre="Joel", voz="Achird", edad="joven", piel="marron_rojizo", ropa="verde_oliva",
                 piernas="piernas", color_piernas="tan_oscuro", tocado="ninguno", color_tocado="tan", pelo="despeinado",
                 color_pelo="negro", manto="ninguno", color_manto="tan", cara="barba_oscura", objeto="pan")],
        animales=[dict(id="rebano", tipo="oveja", cantidad=99), dict(id="perdida", tipo="cordero", cantidad=1)],
        escenas=[
            dict(id=1, proposito="gancho", escenario="campo", momento="dorada", plano="conjunto", movimiento="acercar", objetivo="pastor",
                 duracion=3.0, presentes=[P("pastor", "puerta_redil", "rebano"), P("rebano", "prado")],
                 acciones=[A("rebano", "desfilar", "puerta_redil", 0.0, 1.0), A("pastor", "contar", "rebano", 0.0, 1.0)],
                 lineas=[L("pastor", "Noventa y siete… noventa y ocho… noventa y nueve.")],
                 sonidos=S("sheep field birds evening", ("sheep bleat", 0.5)), descripcion="El pastor cuenta las ovejas que entran al redil."),
            dict(id=2, proposito="contexto", escenario="aldea", momento="dia", plano="subjetivo", movimiento="fijo", objetivo="grupo",
                 duracion=4.0, presentes=[P("fariseo", "oyentes", "recaudador", "enfadado"), P("recaudador", "oyentes", "maestro", "alegre"),
                                          P("vecino", "oyentes", "maestro", "neutral")],
                 acciones=[A("fariseo", "murmurar", "recaudador", 0.35, 1.0), A("recaudador", "comer", "", 0.0, 0.5)],
                 lineas=[L("narrador", "Jesús comía con gente de mala fama, y algunos no lo soportaban."),
                         L("fariseo", "Este recibe a los pecadores… ¡y come con ellos!", "enfadado"),
                         L("narrador", "Entonces les contó esta historia.")],
                 sonidos=S("village crowd murmur", ("cup clink", 0.2)), descripcion="Los oyentes, vistos desde el sitio de Jesus."),
            dict(id=3, proposito="historia", escenario="campo", momento="dorada", plano="primer_plano", movimiento="fijo", objetivo="pastor",
                 duracion=3.0, presentes=[P("pastor", "puerta_redil", "lejos", "sorprendido")],
                 acciones=[A("pastor", "buscar", "", 0.25, 1.0)],
                 lineas=[L("narrador", "Un pastor tenía cien ovejas. Al contarlas…"), L("pastor", "¡Falta una!", "sorprendido")],
                 sonidos=S("wind field evening", ("sheep bleat distant", 0.6)), descripcion="Se da cuenta de que falta una."),
            dict(id=4, proposito="historia", escenario="pedregal", momento="noche", plano="general", movimiento="paneo", objetivo="pastor",
                 duracion=5.0, presentes=[P("pastor", "sendero", "rocas", "asustado"), P("perdida", "grieta", "camara", "asustado")],
                 acciones=[A("pastor", "caminar", "rocas", 0.0, 0.75), A("pastor", "llamar", "", 0.75, 1.0), A("perdida", "temblar", "", 0.0, 1.0)],
                 lineas=[L("narrador", "Dejó a las noventa y nueve en el campo y salió a buscarla."),
                         L("pastor", "¿Dónde estás, pequeña?", "asustado")],
                 sonidos=S("night crickets wind", ("footsteps gravel", 0.2), ("lamb bleat", 0.85)), descripcion="La busca de noche entre las rocas."),
            dict(id=5, proposito="giro", escenario="pedregal", momento="noche", plano="medio", movimiento="acercar", objetivo="pastor",
                 duracion=4.0, presentes=[P("pastor", "grieta", "perdida", "alegre"), P("perdida", "grieta", "pastor", "neutral")],
                 acciones=[A("pastor", "cargar", "perdida", 0.2, 0.6)],
                 lineas=[L("narrador", "Cuando la encontró, no la regañó: la cargó en los hombros, feliz.")],
                 sonidos=S("night crickets", ("lamb bleat", 0.4)), descripcion="La encuentra y la carga."),
            dict(id=6, proposito="historia", escenario="aldea", momento="atardecer", plano="conjunto", movimiento="alejar", objetivo="pastor",
                 duracion=4.0, presentes=[P("pastor", "plaza", "camara", "emocionado"), P("vecina", "mesa", "pastor", "alegre"),
                                          P("vecino", "mesa", "pastor", "alegre")],
                 acciones=[A("vecina", "celebrar", "", 0.4, 1.0), A("vecino", "celebrar", "", 0.45, 1.0)],
                 lineas=[L("pastor", "¡Alégrense conmigo! ¡Encontré a mi oveja perdida!", "emocionado")],
                 sonidos=S("village evening crowd", ("cheering small group", 0.5)), descripcion="Reune a amigos y vecinos."),
            dict(id=7, proposito="ensenanza", escenario="campo", momento="atardecer", plano="medio", movimiento="grua", objetivo="pastor",
                 duracion=6.0, presentes=[P("pastor", "colina", "camara", "alegre")], acciones=[],
                 lineas=[L("narrador", "[CITA]")], sonidos=S("wind field evening birds"), descripcion="La cita, con el pastor y la oveja al atardecer."),
            dict(id=8, proposito="cierre", escenario="campo", momento="dorada", plano="conjunto", movimiento="fijo", objetivo="pastor",
                 duracion=3.0, presentes=[P("pastor", "puerta_redil", "camara", "alegre"), P("rebano", "prado")],
                 acciones=[A("rebano", "pastar", "", 0.0, 1.0)],
                 lineas=[L("narrador", "Para Dios, nadie es solo un número.")],
                 sonidos=S("sheep field birds evening"), descripcion="El mismo plano del principio, ahora con la oveja en los hombros.")],
        ensenanza="Dios busca a cada persona y se alegra cuando vuelve.", cta="Sigue la serie: una parábola cada semana",
        musica=dict(prompt="Gentle ancient Middle Eastern folk underscore for a short animated film: solo oud and soft frame drum, "
                           "warm and pastoral at 0-8 s, a tense searching ney melody with low duduk drone from 15 to 30 s, a joyful "
                           "lift with light hand claps from 30 to 42 s, calm and hopeful resolution until the end. No vocals.",
                    ambiente="pastoral, busqueda tensa, alegria"))
    return validar_guion(bruto, "oveja_perdida", dict(CP.params_por_defecto(), **(params or {})))

# ================================================================ fidelidad
SISTEMA_FIDELIDAD = """Eres biblista y revisor de guiones. Recibes el PASAJE (RV1909) y su CONTEXTO, y el GUION de un short
que cuenta la parabola. Separa el guion en afirmaciones (lo que dicen el narrador y los personajes y lo que se ve que
pasa) y clasifica cada una: del_texto (lo dice el pasaje, aunque sea con otras palabras), contexto_correcto (lo dice el
contexto), adorno_visual (detalle de imagen o ambiente que no cambia el sentido), invencion_narrativa (algo que el texto
no dice: una frase de un personaje, un hecho), interpretacion (lectura o aplicacion) o contradiccion (va contra el texto
o le cambia el sentido). Para cada una: 'escena', 'afirmacion' (breve), 'tipo', 'ref' (versiculo si lo hay) y 'nota'.
Despues 'veredicto': fiel, aceptable (sin contradicciones, con invenciones menores) o rehacer (alguna contradiccion), y
'cambios' concretos para las contradicciones y las invenciones que convenga quitar. Se riguroso pero no pedante: un
narrador puede resumir y un personaje puede decir con sus palabras lo que el texto cuenta que dijo."""

def esquema_fidelidad():
    S = {"type": "STRING"}
    item = {"type": "OBJECT", "properties": {"escena": {"type": "INTEGER"}, "afirmacion": S, "ref": S, "nota": S,
            "tipo": {"type": "STRING", "enum": ["del_texto", "contexto_correcto", "adorno_visual", "invencion_narrativa",
                                                 "interpretacion", "contradiccion"]}},
            "required": ["escena", "afirmacion", "tipo", "ref", "nota"]}
    return {"type": "OBJECT", "properties": {"afirmaciones": {"type": "ARRAY", "items": item},
            "veredicto": {"type": "STRING", "enum": ["fiel", "aceptable", "rehacer"]}, "cambios": {"type": "ARRAY", "items": S}},
            "required": ["afirmaciones", "veredicto", "cambios"]}

def guion_para_fidelidad(g):
    return [dict(escena=e["id"], proposito=e["proposito"], escenario=e["escenario"], descripcion=e["descripcion"],
                 acciones=[f"{a['actor']} {a['accion']} {a['hacia']}".strip() for a in e["acciones"]],
                 lineas=[f"{l['quien']}: {l['texto']}" for l in e["lineas"] if l.get("tipo") != "cita"]) for e in g["escenas"]]

def revisar_fidelidad(op, g, log=_log):
    import ia_vertex as IA
    p = parabola(g["parabola"])
    texto = (f"PASAJE:\n{texto_rv1909(p['pasaje'])}\n\nCONTEXTO:\n{texto_rv1909(p['contexto']) if p['contexto'] else '-'}\n\n"
             f"GUION:\n{json.dumps(guion_para_fidelidad(g), ensure_ascii=False, indent=1)}")
    log(f"    {getattr(op, 'modelo', '')} revisa la fidelidad frente a {', '.join(p['pasaje'])} (RV1909)…")
    r, meta = IA.llamar(op, [{"text": texto}], SISTEMA_FIDELIDAD, esquema_fidelidad(), 0.2)
    cuenta = {}
    for a in r.get("afirmaciones") or []: cuenta[a["tipo"]] = cuenta.get(a["tipo"], 0) + 1
    r["cuenta"] = cuenta
    return r, meta

# ================================================================ voces y tiempos (escenas en fotograma impar)
PRE, HUECO, POST = 0.35, 0.30, 0.6
MIN_ESCENA = {"gancho": 2.4, "cierre": 2.6}

def tiempos_voz(op, g, params, dir_proy, log=_log):
    """Sintetiza cada linea (cache por contenido, papel narrador o personaje) y devuelve tiempos.json. Cada escena
    empieza en un fotograma impar (la animacion va en dos)."""
    import audio_comic as AU
    fps = int(params["fps"]); voces = {p["id"]: p["voz"] for p in g["personajes"]}
    adir = os.path.join(dir_proy, "audio"); os.makedirs(adir, exist_ok=True)
    t = 0.0; escenas = []; todas = []
    for esc in g["escenas"]:
        lineas = []; tl = t + PRE
        for ln in esc["lineas"]:
            narr = ln["quien"] == "narrador"
            voz = params["voz_narrador"] if narr else voces.get(ln["quien"], "Puck")
            papel = "narrador" if narr else "personaje"
            if params.get("voz_narrador") == CP.VOZ_SILENCIO: voz = CP.VOZ_SILENCIO
            toma = int(params.get("toma_voz", 0) or 0)
            clave = hashlib.sha1((f"{params['modelo_tts']}|{voz}|{ln['emocion']}|{ln['texto']}|ritmo{params.get('ritmo_voz', 2.5)}"
                                  f"|{papel}" + (f"|toma{toma}" if toma else "")).encode()).hexdigest()[:16]
            rel = f"audio/linea_{clave}.wav"; ruta = os.path.join(dir_proy, rel)
            if not os.path.exists(ruta):
                if voz == CP.VOZ_SILENCIO:
                    rate = 24000; m = array.array("h", bytes(2 * int(AU.estimar_duracion(ln["texto"]) * rate)))
                    for i in range(len(m)): m[i] = int(3000 * math.sin(i * 0.05) * (0.5 + 0.5 * math.sin(i / rate * 2 * math.pi * 4)))
                else:
                    log(f"    voz {voz} [{papel}] ({ln['emocion']}): {ln['texto'][:70]}")
                    m, rate, _ = AU.voz_con_ritmo(op, ln["texto"], voz, params, ln["emocion"], log, papel=papel)
                AU.wav_escribir(ruta, m, rate)
            m, rate = AU.wav_leer(ruta); dur = len(m) / rate
            d = dict(quien=ln["quien"], texto=ln["texto"], emocion=ln["emocion"], t0=round(tl, 3), t1=round(tl + dur, 3),
                     wav=rel, offset=0.0, voz=voz, papel=papel, envolvente=AU.envolvente(m, rate, fps),
                     silabas_s=round(AU.ritmo_linea(ln["texto"], m, rate)[0], 2))
            if ln.get("tipo"): d.update(tipo=ln["tipo"], ref=ln.get("ref"), version=ln.get("version"))
            lineas.append(d); todas.append(d); tl += dur + HUECO
        fin_lineas = (tl - HUECO + POST) if lineas else t
        dur_esc = max(fin_lineas - t, float(esc.get("duracion") or 0) * 0.8, MIN_ESCENA.get(esc["proposito"], 1.6))
        n = math.ceil((t + dur_esc) * fps - 1e-6)
        if n % 2: n += 1                       # la siguiente escena empieza en fotograma impar (1 + n)
        escenas.append(dict(id=esc["id"], t0=round(t, 4), t1=round(n / fps, 4), lineas=lineas))
        t = n / fps
    tt = AU._a_fotogramas(dict(fuente="tts", duracion=round(t, 3), escenas=escenas), fps, dir_proy, todas)
    for e in tt["escenas"]:                    # los redondeos de _a_fotogramas no pueden mover el corte a un par
        e["inicio"] = 1 + round(e["t0"] * fps); e["fin"] = 1 + round(e["t1"] * fps)
    tt["frame_fin"] = tt["escenas"][-1]["fin"] - 1
    return tt

BLENDER = os.path.expanduser("~/.local/bin/blender")

def visemas_lineas(t, dir_proy, log=_log, blender=BLENDER, timeout=1800):
    """Bocas de las lineas de los personajes con la extension LipSync LEGO (Vosk offline + texto del guion), en un solo
    proceso (blender -c lipsync lote). Anade a cada linea 'visemas' ([[fotograma, visema]], en impares desde su
    inicio) y 'lipsync' (json, fuente, oov). El analisis va en audio/lipsync_<linea>_f<inicio>.json (por contenido: si
    ya esta, no se repite). Las lineas sin analisis (narrador, voz de silencio, extension no instalada) se quedan con la
    envolvente. Devuelve cuantas lineas tienen visemas."""
    fps = float(t["fps"]); lote = []; destino = []
    for e in t["escenas"]:
        for ln in e["lineas"]:
            ln.pop("visemas", None); ln.pop("lipsync", None)
            if ln["quien"] == "narrador" or ln.get("voz") == CP.VOZ_SILENCIO: continue
            clave = os.path.splitext(os.path.basename(ln["wav"]))[0].replace("linea_", "")
            rel = f"audio/lipsync_{clave}_f{ln['inicio']}.json"; ruta = os.path.join(dir_proy, rel)
            destino.append((ln, rel, ruta))
            if not os.path.exists(ruta):
                lote.append(dict(audio=os.path.join(dir_proy, ln["wav"]), texto=ln["texto"], salida=ruta, fps=fps,
                                 inicio=int(ln["inicio"]), en_dos=True, paridad="impar"))
    if lote:
        ruta_lote = os.path.join(dir_proy, "audio", "lipsync_lote.json"); escribir(ruta_lote, lote)
        try:
            r = subprocess.run([blender, "-c", "lipsync", "lote", ruta_lote], capture_output=True, text=True, timeout=timeout)
            salida = r.stdout + r.stderr
        except (OSError, subprocess.TimeoutExpired) as e:
            salida = str(e); r = None
        finally:
            if os.path.exists(ruta_lote): os.remove(ruta_lote)
        for linea in salida.splitlines():
            if linea.startswith("LIPSYNC ") and '"error"' in linea: log(f"    lipsync: {linea[8:]}")
        if r is None or "LIPSYNC " not in salida:
            log("    aviso: LipSync LEGO no respondio (¿extension instalada? ver lipsync_lego/README.md); "
                "las bocas siguen la envolvente\n      " + salida.strip()[-600:].replace("\n", "\n      "))
    n = 0
    for ln, rel, ruta in destino:
        if not os.path.exists(ruta): continue
        d = leer(ruta)
        ln["visemas"] = d["pista"]; ln["lipsync"] = dict(json=rel, fuente=d["fuente"], oov=d.get("oov", [])); n += 1
    return n

def revisar_ritmo(t, lo=4.7, hi=6.7):
    """Lineas con silabas/s fuera de [lo, hi] (la cita puede ir algo mas lenta)."""
    malas = []
    for e in t["escenas"]:
        for ln in e["lineas"]:
            s = ln.get("silabas_s") or 0
            if s and not (lo * (0.9 if ln.get("tipo") == "cita" else 1) <= s <= hi):
                malas.append(f"E{e['id']} {ln['quien']}: {s} silabas/s «{ln['texto'][:50]}»")
    return malas

_UNID = "cero uno dos tres cuatro cinco seis siete ocho nueve diez once doce trece catorce quince dieciseis diecisiete dieciocho diecinueve veinte".split()
_DECE = {2: "veinti", 3: "treinta", 4: "cuarenta", 5: "cincuenta", 6: "sesenta", 7: "setenta", 8: "ochenta", 9: "noventa"}
_CENT = {1: "ciento", 2: "doscientos", 3: "trescientos", 4: "cuatrocientos", 5: "quinientos", 6: "seiscientos", 7: "setecientos",
         8: "ochocientos", 9: "novecientos"}

def _num_es(n):
    """Numero 0-999 en palabras (sin tildes), para comparar «99» con «noventa y nueve»."""
    if n <= 20: return _UNID[n]
    if n < 30: return "veinti" + _UNID[n - 20]
    if n < 100: return _DECE[n // 10] + ("" if n % 10 == 0 else " y " + _UNID[n % 10])
    if n == 100: return "cien"
    return _CENT[n // 100] + ("" if n % 100 == 0 else " " + _num_es(n % 100))

def _norm(t):
    t = re.sub(r"\d+", lambda m: _num_es(int(m.group())) if int(m.group()) < 1000 else m.group(), str(t))
    return re.sub(r"[^a-z0-9ñ ]", "", CP._ascii(t).lower())

def similitud(a, b):
    """Parecido 0-1 entre dos textos (palabras en comun y orden), sin tildes ni signos."""
    import difflib
    return difflib.SequenceMatcher(None, _norm(a).split(), _norm(b).split()).ratio()

def comprobar_transcripcion(op, t, dir_proy, log=_log):
    """Transcribe cada linea con Gemini y la compara con el guion (palabras cambiadas, acento, cortes)."""
    import ia_vertex as IA
    malas = []
    for e in t["escenas"]:
        for ln in e["lineas"]:
            if ln["voz"] == CP.VOZ_SILENCIO: continue
            segs, _ = IA.transcribir(op, os.path.join(dir_proy, ln["wav"]), "es")
            oido = " ".join(s.get("texto", "") for s in segs)
            s = similitud(ln["texto"], oido); ln["transcripcion"] = oido; ln["similitud"] = round(s, 2)
            if s < 0.85: malas.append(f"E{e['id']} {ln['quien']} ({s:.2f}): dice «{oido[:60]}»")
    return malas

# ================================================================ efectos de sonido (Freesound, CC0)
def token_freesound():
    return open(FREESOUND_TOKEN).read().strip() if os.path.exists(FREESOUND_TOKEN) else None

def buscar_freesound(consulta, token, duracion=(0.5, 30.0), n=8):
    q = urllib.parse.urlencode(dict(query=consulta, token=token, page_size=n, sort="score",
                                    filter=f'license:"Creative Commons 0" duration:[{duracion[0]} TO {duracion[1]}]',
                                    fields="id,name,username,license,duration,previews,avg_rating,num_downloads"))
    with urllib.request.urlopen(urllib.request.Request(f"https://freesound.org/apiv2/search/text/?{q}", headers=UA), timeout=60) as r:
        return json.loads(r.read()).get("results", [])

def sonido(consulta, token, ambiente=False, log=_log):
    """El mejor sonido CC0 para la busqueda (cache en descargas/freesound). Devuelve dict(id, archivo, nombre, autor, ...)."""
    cache = os.path.join(FREESOUND, "busquedas.json"); c = leer(cache) if os.path.exists(cache) else {}
    k = ("amb|" if ambiente else "fx|") + consulta.lower().strip()
    if k in c and os.path.exists(c[k]["archivo"]): return c[k]
    res = buscar_freesound(consulta, token, (8.0, 120.0) if ambiente else (0.3, 8.0))
    res = [r for r in res if r.get("license", "").endswith("/zero/1.0/") or "Creative Commons 0" in r.get("license", "")
           or "publicdomain/zero" in r.get("license", "")]
    if not res: log(f"      sin resultados CC0 para «{consulta}»"); return None
    r = max(res[:6], key=lambda x: (x.get("avg_rating") or 0) * 2 + math.log1p(x.get("num_downloads") or 0))
    url = r["previews"].get("preview-hq-mp3") or r["previews"].get("preview-lq-mp3")
    destino = os.path.join(FREESOUND, f"{r['id']}.mp3")
    if not os.path.exists(destino): _bajar(url, destino)
    c[k] = dict(id=r["id"], archivo=destino, nombre=r["name"], autor=r["username"], licencia=r["license"],
                duracion=r["duracion"] if "duracion" in r else r.get("duration"), url=f"https://freesound.org/s/{r['id']}/")
    escribir(cache, c)
    return c[k]

def efectos(g, t, dir_proy, log=_log):
    """Ambientes y efectos de cada escena -> audio/efectos.json y audio/efectos.wav (48 kHz estereo). None sin token."""
    token = token_freesound()
    if not token:
        log(f"    sin token de Freesound ({FREESOUND_TOKEN}): el video va sin efectos"); return None
    pistas = []
    te = {e["id"]: e for e in t["escenas"]}
    for e in g["escenas"]:
        s = e.get("sonidos") or {}; x = te[e["id"]]; dur = x["t1"] - x["t0"]
        if s.get("ambiente"):
            a = sonido(s["ambiente"], token, True, log)
            if a: pistas.append(dict(tipo="ambiente", escena=e["id"], t0=x["t0"], dur=dur, vol=0.32, **a))
        for ef in s.get("efectos") or []:
            a = sonido(ef["busqueda"], token, False, log)
            if a: pistas.append(dict(tipo="efecto", escena=e["id"], t0=x["t0"] + dur * ef["momento"], dur=None, vol=0.7, **a))
    if not pistas: return None
    salida = os.path.join(dir_proy, "audio", "efectos.wav")
    entradas, filtros = [], []
    for i, p in enumerate(pistas):
        if p["tipo"] == "ambiente":
            entradas += ["-stream_loop", "-1", "-i", p["archivo"]]
            filtros.append(f"[{i}:a]atrim=0:{p['dur'] + 0.4:.3f},asetpts=PTS-STARTPTS,afade=t=in:d=0.25,"
                           f"afade=t=out:st={max(0.0, p['dur'] + 0.1):.3f}:d=0.3,volume={p['vol']},aresample=48000,"
                           f"aformat=channel_layouts=stereo,adelay={int(p['t0'] * 1000)}:all=1[p{i}]")
        else:
            entradas += ["-i", p["archivo"]]
            filtros.append(f"[{i}:a]atrim=0:6,asetpts=PTS-STARTPTS,afade=t=out:st=5.4:d=0.6,volume={p['vol']},aresample=48000,"
                           f"aformat=channel_layouts=stereo,adelay={int(p['t0'] * 1000)}:all=1[p{i}]")
    filtros.append("".join(f"[p{i}]" for i in range(len(pistas))) + f"amix=inputs={len(pistas)}:normalize=0:duration=longest,"
                   f"atrim=0:{t['duracion'] + 0.5:.3f}[a]")
    subprocess.run(["ffmpeg", "-v", "error", "-y"] + entradas + ["-filter_complex", ";".join(filtros), "-map", "[a]",
                                                                  "-ar", "48000", "-ac", "2", salida], check=True)
    escribir(os.path.join(dir_proy, "audio", "efectos.json"), dict(pistas=pistas, wav="audio/efectos.wav"))
    return dict(pistas=pistas, wav="audio/efectos.wav")

# ================================================================ musica
def prompt_musica(g, t):
    dur = t["duracion"]; partes = []
    for e in t["escenas"]:
        pr = next(x["proposito"] for x in g["escenas"] if x["id"] == e["id"])
        partes.append(f"{e['t0']:.0f}-{e['t1']:.0f} s {pr}")
    base = (g.get("musica") or {}).get("prompt") or ("Gentle ancient Middle Eastern folk underscore: oud, ney and soft frame drum, "
                                                     "warm and hopeful, for a short animated parable.")
    return (f"{base.rstrip('.')}. Scene timing: {'; '.join(partes)}. Exactly {dur + 1:.0f} seconds long, low and unobtrusive "
            f"under narration (no melody competing with the voice), ends cleanly at {dur + 1:.0f} s so it can loop. "
            "Instrumental only, no vocals, no lyrics.")

# ================================================================ textos (Motion Canvas)
SEGURO = dict(arriba=0.12, abajo=0.20, derecha=0.16)     # lo que tapan las interfaces de Shorts, Reels y TikTok

def motion_textos(g, t, params):
    """motion.json de los textos de la parabola (src/escenas/parabola.tsx): gancho, la referencia de la cita (el versiculo
    va en los subtitulos) con su degradado, y llamada final.
    Fotogramas 0-based (f de Blender - 1)."""
    p = dict(params, calidad="final"); w, h, _ = CP.resolucion(p); fps = t["fps"]; z = CP.zona_subtitulos(p)
    e0 = t["escenas"][0]; ult = t["escenas"][-1]
    gancho = dict(inicio=e0["inicio"] - 1 + 2, fin=max(e0["fin"] - 1, e0["inicio"] - 1 + int(2.6 * fps)),
                  texto=g["gancho"]["texto_pantalla"], clave=g["gancho"]["clave"])
    cita = None
    for e in t["escenas"]:
        for ln in e["lineas"]:
            if ln.get("tipo") == "cita":
                cita = dict(inicio=ln["inicio"] - 1 - 4, fin=min(e["fin"] - 1, ln["fin"] - 1 + int(1.2 * fps)), texto=ln["texto"],
                            ref=ref_corta(ln["ref"]), version=ln.get("version") or "NVI",
                            x=z["x"], y=z["y"], alto=z["alto"], fs=z["fs"])     # el versiculo va en los subtitulos
    cta = dict(inicio=ult["inicio"] - 1 + int(0.4 * fps), fin=ult["fin"] - 1, texto=g["cta"])
    colores = dict(texto="#FFFFFF", clave="#F6C445", sombra="rgba(20,12,4,0.85)", tarjeta="rgba(20,12,4,0.78)",
                   tarjeta_borde="rgba(246,196,69,0.55)", ref="#F6C445")
    return dict(tipo="parabola", ancho=w, alto=h, fps=fps, frames=t["frame_fin"], orientacion="vertical",
                banda=dict(x=0, y=0, w=0, h=0), paleta=CP.PALETA_PANELES["arcilla"], icono_flujo="", tramos=[], paneles=[],
                parabola=dict(gancho=gancho, cita=cita, cta=cta, colores=colores, seguro=SEGURO))

# ================================================================ zonas seguras (previa)
def zonas_seguras(imagen, destino):
    """La imagen con lo que tapan las apps (arriba, abajo y la columna de botones) en rojo translucido."""
    from PIL import Image, ImageDraw
    im = Image.open(imagen).convert("RGBA"); w, h = im.size
    capa = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(capa)
    rojo = (230, 40, 40, 90)
    d.rectangle([0, 0, w, int(h * SEGURO["arriba"])], fill=rojo)
    d.rectangle([0, int(h * (1 - SEGURO["abajo"])), w, h], fill=rojo)
    d.rectangle([int(w * (1 - SEGURO["derecha"])), int(h * 0.42), w, int(h * (1 - SEGURO["abajo"]))], fill=rojo)
    Image.alpha_composite(im, capa).convert("RGB").save(destino)
    return destino

def superponer(base, capas, destino):
    """La imagen de Blender con varias capas PNG del cuadro entero encima (textos, subtitulos, logo), escaladas a ella."""
    capas = [c for c in capas if c and os.path.exists(c)]
    if not capas: shutil.copy2(base, destino); return destino
    ent = ["-i", base] + sum([["-i", c] for c in capas], []); fc = []; ult = "0:v"
    for k in range(1, len(capas) + 1):
        fc.append(f"[{k}:v][{ult}]scale2ref[c{k}][f{k}];[f{k}][c{k}]overlay=0:0:format=auto[b{k}]"); ult = f"b{k}"
    subprocess.run(["ffmpeg", "-v", "error", "-y"] + ent + ["-filter_complex", ";".join(fc), "-map", f"[{ult}]", "-frames:v", "1",
                    destino], check=True, capture_output=True)
    return destino

SISTEMA_PREVIA = """Eres director de animacion stop motion con LEGO y editor de shorts verticales. Recibes una hoja con un
fotograma por escena (en orden, con los textos y subtitulos encima) y el guion. Revisa si cada plano cuenta lo que pide su
escena: si la accion se lee sin sonido, si se ve la expresion de quien habla, si el encuadre deja ver al objetivo (no
tapado por decorado, ni cortado, ni pequeno), si hay algo anacronico o fuera de lugar para la Palestina del siglo I, si
algun texto tapa algo importante, y la fuerza del gancho (la primera imagen para el pulgar). Puntua de 0 a 10 cada
escena y da 'cambios' concretos que el generador pueda aplicar (plano, movimiento, sitio, accion, emocion, momento de luz)."""

def esquema_previa():
    S = {"type": "STRING"}; I = {"type": "INTEGER", "minimum": 0, "maximum": 10}
    esc = {"type": "OBJECT", "properties": {"id": {"type": "INTEGER"}, "nota": I, "problema": S, "cambio": S},
           "required": ["id", "nota", "problema", "cambio"]}
    return {"type": "OBJECT", "properties": {"escenas": {"type": "ARRAY", "items": esc}, "gancho": I, "global": S,
            "cambios": {"type": "ARRAY", "items": S}}, "required": ["escenas", "gancho", "global", "cambios"]}

# ================================================================ montaje (ffmpeg)
SALIDA_REDES = (1080, 1920)          # el MP4 para Shorts, Reels y TikTok; el render y las capas pueden ir a mas resolucion

def placa(fotogramas):
    """Carpeta de los PNG del render: <render>/png (render para postproduccion) o el propio <render> (renders antiguos)."""
    sub = os.path.join(fotogramas, "png")
    return sub if os.path.isdir(sub) else fotogramas

def montaje(fotogramas, destino, t, params, subtitulos=None, textos=None, logo=None, voz=None, efectos_wav=None, musica=None,
            en_dos=True, mezcla_wav=None, log=_log):
    """Pelicula + subtitulos + textos (PNG con alfa a 24 fps) + logo (PNG del cuadro entero), escalada a SALIDA_REDES, y
    audio: voz + efectos + musica (con ducking bajo la voz) normalizado a params['lufs'] (y en 'mezcla_wav', en WAV).
    La pelicula es la secuencia completa fNNNN.png (los pares, enlaces al impar) o, en renders antiguos, solo los impares
    (en_dos: cada PNG dura dos fotogramas)."""
    fps = t["fps"]; dur = t["frame_fin"] / fps; fot = placa(fotogramas)
    pngs = sorted(glob.glob(os.path.join(fot, "f[0-9][0-9][0-9][0-9].png")))
    if not pngs: raise SystemExit(f"no hay fotogramas en {fot}")
    os.makedirs(os.path.dirname(destino), exist_ok=True)
    lista = None
    if len(pngs) >= t["frame_fin"]:                   # secuencia completa: se lee tal cual
        ent = ["-framerate", str(fps), "-start_number", "1", "-i", os.path.join(fot, "f%04d.png")]
        fc = ["[0:v]format=rgba[b0]"]
    else:
        lista = os.path.join(os.path.dirname(destino), "_fotogramas.txt"); paso = 2 if en_dos else 1
        with open(lista, "w") as f:                   # cada PNG dura 'paso' fotogramas (en dos: el impar y el par siguiente)
            for p in pngs: f.write(f"file '{os.path.abspath(p)}'\nduration {paso / fps:.6f}\n")
            f.write(f"file '{os.path.abspath(pngs[-1])}'\n")
        ent = ["-f", "concat", "-safe", "0", "-i", lista]; fc = [f"[0:v]fps={fps},format=rgba[b0]"]
    k = 1; ult = "b0"
    for capa in (textos, subtitulos):                 # los subtitulos encima: el degradado de la cita va debajo de ellos
        if capa and os.path.isdir(capa):
            ent += ["-framerate", str(fps), "-i", os.path.join(capa, "%06d.png")]
            fc.append(f"[{k}:v][{ult}]scale2ref=flags=lanczos[c{k}][f{k}];[f{k}][c{k}]overlay=0:0:format=auto:eof_action=pass[b{k}]")
            ult = f"b{k}"; k += 1
    for png, cuando in (logo if isinstance(logo, list) else [(logo, None)]):   # [(png, intervalos | None)]
        if not png or not os.path.exists(png): continue
        en = "" if not cuando else ":enable='" + "+".join(f"between(t,{a:.3f},{b:.3f})" for a, b in cuando) + "'"
        ent += ["-loop", "1", "-i", png]
        fc.append(f"[{k}:v][{ult}]scale2ref[c{k}][f{k}];[f{k}][c{k}]overlay=0:0:format=auto:shortest=1{en}[b{k}]"); ult = f"b{k}"; k += 1
    fc.append(f"[{ult}]scale={SALIDA_REDES[0]}:{SALIDA_REDES[1]}:flags=lanczos,format=yuv420p[v]")
    # audio
    a_in = []
    for ruta in (voz, efectos_wav, musica):
        if ruta and os.path.exists(ruta): ent += ["-i", ruta]; a_in.append(k); k += 1
        else: a_in.append(None)
    iv, ie, im = a_in; mezcla = []
    if iv is not None:
        fc.append(f"[{iv}:a]aresample=48000,aformat=channel_layouts=stereo,asplit=2[voz][llave]"); mezcla.append("[voz]")
    if ie is not None:
        fc.append(f"[{ie}:a]aresample=48000,aformat=channel_layouts=stereo[efx]"); mezcla.append("[efx]")
    if im is not None:
        fc.append(f"[{im}:a]aresample=48000,aformat=channel_layouts=stereo,atrim=0:{dur:.3f},asetpts=PTS-STARTPTS,volume=0.55,"
                  f"afade=t=in:d=0.3,afade=t=out:st={max(0.0, dur - 1.2):.3f}:d=1.2[mus0]")
        if iv is not None:
            ratio = max(2.0, min(20.0, 10 ** (float(params.get("ducking_db", 12)) / 20) * 2))
            fc.append(f"[mus0][llave]sidechaincompress=threshold=0.02:ratio={ratio:.1f}:attack=60:release=450[mus]"); mezcla.append("[mus]")
        else: mezcla.append("[mus0]")
    elif iv is not None:
        fc.append("[llave]anullsink")
    mapa = ["-map", "[v]"]; extra = []
    if mezcla:
        fc.append("".join(mezcla) + f"amix=inputs={len(mezcla)}:normalize=0:duration=longest,atrim=0:{dur:.3f},"
                  f"loudnorm=I={float(params.get('lufs', -14)):.1f}:TP=-1.5:LRA=11,aresample=48000" +
                  (",asplit=2[a][awav]" if mezcla_wav else "[a]"))
        mapa += ["-map", "[a]", "-c:a", "aac", "-b:a", "192k", "-ar", "48000"]
        if mezcla_wav:                                # la misma mezcla, sin comprimir, para el paquete de postproduccion
            os.makedirs(os.path.dirname(mezcla_wav), exist_ok=True)
            extra = ["-map", "[awav]", "-c:a", "pcm_s24le", "-ar", "48000", "-t", f"{dur:.3f}", mezcla_wav]
    subprocess.run(["ffmpeg", "-v", "error", "-y"] + ent + ["-filter_complex", ";".join(fc)] + mapa +
                   ["-c:v", "libx264", "-crf", "17", "-preset", "slow", "-r", str(fps), "-movflags", "+faststart", "-t", f"{dur:.3f}",
                    destino] + extra, check=True)
    if lista: os.remove(lista)
    return destino

# ---------------------------------------------------------------- paquete de postproduccion
def pistas_audio(carpeta, t, params, voz=None, efectos_wav=None, musica=None):
    """Voz, efectos y musica por separado (WAV 48 kHz, 24 bits, estereo), cada una con la duracion exacta del video y
    empezando en el fotograma 1. La musica lleva el mismo recorte, volumen y fundidos que en la mezcla, sin el ducking;
    ninguna esta normalizada (la mezcla.wav si: params['lufs'])."""
    dur = t["frame_fin"] / t["fps"]; os.makedirs(carpeta, exist_ok=True); out = {}
    for nombre, ruta in (("voz", voz), ("efectos", efectos_wav), ("musica", musica)):
        if not ruta or not os.path.exists(ruta): continue
        filtro = "aresample=48000,aformat=channel_layouts=stereo"
        if nombre == "musica":
            filtro += f",atrim=0:{dur:.3f},asetpts=PTS-STARTPTS,volume=0.55,afade=t=in:d=0.3,afade=t=out:st={max(0.0, dur - 1.2):.3f}:d=1.2"
        filtro += f",apad,atrim=0:{dur:.3f}"
        dst = os.path.join(carpeta, f"{nombre}.wav")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", ruta, "-af", filtro, "-c:a", "pcm_s24le", "-ar", "48000", dst], check=True)
        out[nombre] = dst
    return out

def secuencia_capa(origen, destino, n):
    """Copia los PNG de Motion Canvas (000000.png = fotograma 1) como fNNNN.png, la numeracion del render."""
    os.makedirs(destino, exist_ok=True); hechos = 0
    for f in range(1, n + 1):
        src = os.path.join(origen, f"{f - 1:06d}.png")
        if os.path.exists(src): shutil.copyfile(src, os.path.join(destino, f"f{f:04d}.png")); hechos += 1
    return hechos

def secuencia_logo(logos, destino, t, tam):
    """El logo como secuencia fNNNN.png: enlaces duros a la version de dia o de noche (o a un cuadro transparente)."""
    from PIL import Image
    os.makedirs(destino, exist_ok=True); fuentes = os.path.join(destino, "_fuentes"); os.makedirs(fuentes, exist_ok=True)
    vacio = os.path.join(fuentes, "vacio.png"); Image.new("RGBA", tam, (0, 0, 0, 0)).save(vacio)
    copias = []
    for i, (png, cuando) in enumerate(logos):
        if png and os.path.exists(png):
            dst = os.path.join(fuentes, f"logo_{i}.png"); shutil.copyfile(png, dst); copias.append((dst, cuando))
    for f in range(1, t["frame_fin"] + 1):
        tt = (f - 1) / t["fps"]
        src = next((p for p, cuando in reversed(copias) if not cuando or any(a <= tt < b for a, b in cuando)), vacio)
        dst = os.path.join(destino, f"f{f:04d}.png")
        if os.path.lexists(dst): os.remove(dst)
        os.link(src, dst)
    return destino

def _rt(v, fps): return {"OTIO_SCHEMA": "RationalTime.1", "rate": float(fps), "value": float(v)}
def _tr(ini, dur, fps): return {"OTIO_SCHEMA": "TimeRange.1", "start_time": _rt(ini, fps), "duration": _rt(dur, fps)}

def _clip_otio(nombre, ref, n, fps, marcadores=()):
    return {"OTIO_SCHEMA": "Clip.1", "name": nombre, "metadata": {}, "source_range": _tr(0, n, fps), "effects": [],
            "markers": list(marcadores), "enabled": True, "media_reference": ref}

def _secuencia_otio(carpeta, ext, n, fps):
    url = "file://" + urllib.parse.quote(os.path.abspath(carpeta).rstrip("/") + "/")
    return {"OTIO_SCHEMA": "ImageSequenceReference.1", "name": os.path.basename(os.path.normpath(carpeta)), "metadata": {},
            "available_range": _tr(0, n, fps), "available_image_bounds": None, "target_url_base": url,
            "name_prefix": "f", "name_suffix": ext, "start_frame": 1, "frame_step": 1, "rate": float(fps),
            "frame_zero_padding": 4, "missing_frame_policy": "error"}

def _externa_otio(ruta, n, fps):
    return {"OTIO_SCHEMA": "ExternalReference.1", "name": os.path.basename(ruta), "metadata": {},
            "available_range": _tr(0, n, fps), "available_image_bounds": None,
            "target_url": "file://" + urllib.parse.quote(os.path.abspath(ruta))}

def _pista_otio(nombre, tipo, clips, activa=True):
    return {"OTIO_SCHEMA": "Track.1", "name": nombre, "metadata": {}, "source_range": None, "effects": [], "markers": [],
            "enabled": activa, "children": clips, "kind": tipo}

def linea_de_tiempo(destino, titulo, t, video, audio):
    """OpenTimelineIO (.otio, JSON) con las pistas de video (de abajo arriba) y de audio y un marcador por escena. Lo
    importan DaVinci Resolve (Archivo > Importar > Linea de tiempo) y Kdenlive. video: [(nombre, carpeta, ext, activa)];
    audio: [(nombre, wav)]. Las rutas son absolutas (file://)."""
    fps = t["fps"]; n = t["frame_fin"]
    marcas = [{"OTIO_SCHEMA": "Marker.1", "name": f"E{e['id']}", "metadata": {}, "color": "RED",   # .1: lo leen OTIO viejos
               "marked_range": _tr(e["inicio"] - 1, 0, fps)} for e in t["escenas"]]
    pistas = []
    for i, (nombre, carpeta, ext, activa) in enumerate(video):
        pistas.append(_pista_otio(f"V{i + 1} {nombre}", "Video",
                                  [_clip_otio(nombre, _secuencia_otio(carpeta, ext, n, fps), n, fps, marcas if i == 0 else ())], activa))
    for i, (nombre, wav) in enumerate(audio):
        pistas.append(_pista_otio(f"A{i + 1} {nombre}", "Audio", [_clip_otio(nombre, _externa_otio(wav, n, fps), n, fps)]))
    tl = {"OTIO_SCHEMA": "Timeline.1", "name": titulo, "metadata": {}, "global_start_time": _rt(0, fps),
          "tracks": {"OTIO_SCHEMA": "Stack.1", "name": "tracks", "metadata": {}, "source_range": None, "effects": [],
                     "markers": [], "enabled": True, "children": pistas}}
    with open(destino, "w", encoding="utf-8") as f: json.dump(tl, f, ensure_ascii=False, indent=2)
    return destino

def paquete_post(carpeta, render, t, g, params, final=None, mezcla_wav=None, srt=None, subtitulos=None, textos=None,
                 logos=(), voz=None, efectos_wav=None, musica=None, log=_log):
    """Paquete de postproduccion junto al render: capas con alfa como secuencias (textos, subtitulos, logo), audio por
    pistas, la mezcla, el MP4 final, los subtitulos .srt, la linea de tiempo .otio y un LEEME.txt."""
    n = t["frame_fin"]; fps = t["fps"]; w, h, _ = CP.resolucion(dict(params, calidad="final"))
    os.makedirs(carpeta, exist_ok=True); capas = os.path.join(carpeta, "capas"); video = []
    info = leer(os.path.join(render, "render.json")) if os.path.exists(os.path.join(render, "render.json")) else {}
    if os.path.isdir(os.path.join(render, "png")): video.append(("render", os.path.join(render, "png"), ".png", True))
    if os.path.isdir(os.path.join(render, "exr")): video.append(("render EXR lineal", os.path.join(render, "exr"), ".exr", False))
    for nombre, origen in (("textos", textos), ("subtitulos", subtitulos)):
        if origen and os.path.isdir(origen):
            k = secuencia_capa(origen, os.path.join(capas, nombre), n); video.append((nombre, os.path.join(capas, nombre), ".png", True))
            log(f"    capa {nombre}: {k} PNG")
    if logos:
        secuencia_logo(logos, os.path.join(capas, "logo"), t, (w, h)); video.append(("logo", os.path.join(capas, "logo"), ".png", True))
    pistas = pistas_audio(os.path.join(carpeta, "audio"), t, params, voz, efectos_wav, musica)
    audio = [(k, v) for k, v in pistas.items()]
    if mezcla_wav and os.path.exists(mezcla_wav):
        dst = os.path.join(carpeta, "audio", "mezcla.wav")
        if os.path.abspath(mezcla_wav) != os.path.abspath(dst): shutil.copyfile(mezcla_wav, dst)
    for ruta, nombre in ((final, "final.mp4"), (srt, "subtitulos.srt")):
        if ruta and os.path.exists(ruta): shutil.copyfile(ruta, os.path.join(carpeta, nombre))
    otio = linea_de_tiempo(os.path.join(carpeta, "linea_de_tiempo.otio"), g.get("titulo") or "parabola", t, video, audio)
    escenas = "\n".join(f"  E{e['id']}: fotograma {e['inicio']} ({(e['inicio'] - 1) / fps:.2f} s)" for e in t["escenas"])
    leeme = f"""PAQUETE DE POSTPRODUCCION — {g.get('titulo', '')}
{w}x{h}, {fps} fps, {n} fotogramas ({n / fps:.2f} s). Numeracion fNNNN desde f0001 (= segundo 0).

RENDER ({render})
  png/  PNG de 16 bits, RGB, con la transformada de vista de Blender ({info.get('transformada', '?')}): se ve igual que el
        video final. Es la capa que usa el montaje; para editar sin gestion de color.
  exr/  OpenEXR multicapa, lineal (espacio de trabajo de Blender: Linear Rec.709), compresion PIZ sin perdida. Capas:
        ViewLayer.Combined (imagen, half), Noisy Image (sin denoise), Depth (Z), Normal y Cryptomatte de objeto y de
        material (float). Para etalonar o componer: aplica la transformada de vista (AgX) o trabaja en ACES.
  Muestras: {info.get('muestras', '?')} (Cycles, adaptativas, con denoise). La animacion va "en dos" (12 poses por segundo):
  los fotogramas pares son enlaces duros al impar anterior (mismo contenido, no ocupan disco). Copiar la carpeta a otro
  disco los convierte en archivos normales.

CAPAS CON ALFA (capas/, PNG RGBA del cuadro entero, {w}x{h})
  textos/      gancho, referencia de la cita con su degradado y llamada final.
  subtitulos/  subtitulos (incluido el versiculo). Van encima de textos.
  logo/        logo Vervux (version de dia o de noche segun la escena).
  Orden de abajo arriba: render, textos, subtitulos, logo.

AUDIO (audio/, WAV 48 kHz, 24 bits, estereo, todas desde el segundo 0 y con la duracion del video)
  voz.wav (narrador y personajes), efectos.wav, musica.wav (con recorte y fundidos, sin ducking): sin normalizar.
  mezcla.wav: la mezcla del video final (ducking de {float(params.get('ducking_db', 12)):.0f} dB, {float(params.get('lufs', -14)):.0f} LUFS).

final.mp4        el video montado para las redes ({SALIDA_REDES[0]}x{SALIDA_REDES[1]}, H.264, AAC).
subtitulos.srt   los subtitulos en texto.
linea_de_tiempo.otio  OpenTimelineIO con todas las pistas y un marcador por escena. DaVinci Resolve: Archivo > Importar >
  Linea de tiempo (elige el .otio). Las rutas son absolutas: si mueves las carpetas, vuelve a enlazar los medios.
  La pista del EXR va desactivada (encima del PNG): activala para etalonar desde el EXR.

ESCENAS
{escenas}
"""
    with open(os.path.join(carpeta, "LEEME.txt"), "w", encoding="utf-8") as f: f.write(leeme)
    return dict(carpeta=carpeta, otio=otio, pistas_video=[v[0] for v in video], pistas_audio=[a[0] for a in audio])

def medir(final):
    """Duracion, tamano, fps y sonoridad integrada (ebur128) del video final."""
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height,r_frame_rate:format=duration",
                        "-of", "json", final], capture_output=True, text=True, check=True)
    d = json.loads(r.stdout); v = next(s for s in d["streams"] if s["codec_type"] == "video")
    out = dict(duracion=round(float(d["format"]["duration"]), 2), ancho=v["width"], alto=v["height"], fps=v["r_frame_rate"])
    r = subprocess.run(["ffmpeg", "-nostats", "-i", final, "-filter_complex", "ebur128", "-f", "null", "-"], capture_output=True, text=True)
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", r.stderr)
    if m: out["lufs"] = float(m[-1])
    return out

def escena_portada(g, t):
    e = next((x for x in g["escenas"] if x["proposito"] == "giro"), g["escenas"][min(3, len(g["escenas"]) - 1)])
    return e, next(x for x in t["escenas"] if x["id"] == e["id"])

def portada(fotogramas, t, g, destino, logo=None):
    """Portada 1080x1920 sin subtitulos ni textos: el fotograma limpio del giro (o de la 4.a escena) con el logo."""
    e, te = escena_portada(g, t); f = int(te["inicio"] + (te["fin"] - 1 - te["inicio"]) * 0.6)
    f -= (f % 2 == 0)                                    # en dos: el impar de ese par
    fotogramas = placa(fotogramas)
    png = os.path.join(fotogramas, f"f{f:04d}.png")
    if not os.path.exists(png): png = sorted(glob.glob(os.path.join(fotogramas, "f*.png")))[len(glob.glob(os.path.join(fotogramas, "f*.png"))) // 2]
    tmp = destino + ".png"; superponer(png, [logo] if logo else [], tmp)
    from PIL import Image
    im = Image.open(tmp).convert("RGB")
    if im.size != SALIDA_REDES: im = im.resize(SALIDA_REDES, Image.LANCZOS)
    im.save(destino, quality=92); os.remove(tmp)
    return destino

def portada_con_gancho(imagen, g, destino, fuente):
    """Pone el texto del gancho (la palabra clave en oro) dentro del recorte central 4:5 que se ve en la cuadricula."""
    from PIL import Image, ImageDraw, ImageFont
    im = Image.open(imagen).convert("RGB"); w, h = im.size; d = ImageDraw.Draw(im)
    palabras = g["gancho"]["texto_pantalla"].upper().split(); claves = {re.sub(r"[¿?¡!.,]", "", c.upper()) for c in g["gancho"]["clave"]}
    alto45 = w * 5 / 4; y0 = (h - alto45) / 2; fs = int(w * 0.14)
    while fs > 40:
        f = ImageFont.truetype(fuente, fs); sw = int(fs * 0.08); esp = fs * 0.25
        anchos = [d.textbbox((0, 0), x, font=f, stroke_width=sw)[2] for x in palabras]
        if sum(anchos) + esp * (len(palabras) - 1) < w * 0.86: break
        fs -= 4
    x = (w - (sum(anchos) + esp * (len(palabras) - 1))) / 2; y = y0 + alto45 * 0.80 - fs   # abajo: las caras van arriba
    for pal, an in zip(palabras, anchos):
        col = (246, 196, 69) if re.sub(r"[¿?¡!.,]", "", pal) in claves else (255, 255, 255)
        d.text((x, y), pal, font=f, fill=col, stroke_width=sw, stroke_fill=(30, 20, 8)); x += an + esp
    im.save(destino, quality=92)
    return destino

# ================================================================ publicacion
SISTEMA_PUBLICACION = """Eres el estratega de redes de una serie de shorts de animacion LEGO que cuenta las parabolas de Jesus a un
publico general (curiosos, familias, creyentes y no creyentes). Con el guion, la cita y la portada, escribes el copy.
REGLAS
- Espanol latino, cercano, sin sermon ni tono de iglesia; 1-2 emojis como mucho por texto. Nada que no este en el guion.
- No digas que es LEGO oficial: es animacion hecha con piezas tipo LEGO por Vervux; no uses LEGO en titulos ni hashtags.
- youtube: 'titulo' (maximo 90 caracteres, gancho + nombre de la parabola, termina en #Shorts) y 'texto' (2-4 lineas con
  la referencia biblica y una pregunta para comentar).
- instagram: 'texto' con gancho en la primera linea (antes de 'mas'), 3-5 lineas, la referencia y una pregunta; 6-10
  hashtags en espanol (parabolas, biblia, fe, animacion, stopmotion...).
- tiktok: 'texto' de 1-2 lineas y 3-6 hashtags.
- 'titulos_alternativos': 4 ganchos de pantalla alternativos (2-6 palabras).
- 'revision': de 0 a 10 el gancho (2 primeros segundos), la claridad de la historia y el cierre en bucle; 'cambios'
  concretos (que y en que escena). No reescribas el guion.
- 'decisiones': lo que el usuario debe marcar al subir (YouTube: contenido para ninos si/no y por que; TikTok: etiqueta de
  contenido generado con IA por las voces sinteticas)."""

def esquema_publicacion():
    S, A = {"type": "STRING"}, {"type": "ARRAY", "items": {"type": "STRING"}}
    I = {"type": "INTEGER", "minimum": 0, "maximum": 10}
    red = lambda *extra: {"type": "OBJECT", "properties": dict({"texto": S, "hashtags": A}, **{k: S for k in extra}),
                          "required": ["texto", "hashtags", *extra]}
    return {"type": "OBJECT", "properties": {
        "youtube": red("titulo"), "instagram": red(), "tiktok": red(), "titulos_alternativos": A,
        "revision": {"type": "OBJECT", "properties": {"gancho": I, "claridad": I, "bucle": I, "cambios": A},
                     "required": ["gancho", "claridad", "bucle", "cambios"]}, "decisiones": A},
        "required": ["youtube", "instagram", "tiktok", "titulos_alternativos", "revision", "decisiones"]}

def creditos(g, efectos_json=None, musica=None):
    c = cita_del_guion(g)
    lineas = [f"Cita: {ref_corta(c['ref'])} ({c['version']}). {c['aviso']}"] + CREDITOS_FIJOS
    if musica: lineas.append(f"Música: {musica}.")
    if efectos_json and os.path.exists(efectos_json):
        vistos = {}
        for p in leer(efectos_json)["pistas"]: vistos[p["id"]] = p
        if vistos:
            lineas.append("Sonidos (Freesound, CC0): " + "; ".join(f"«{p['nombre']}» de {p['autor']}" for p in vistos.values()) + ".")
    return "\n".join(lineas) + "\n"

def publicacion_md(p, g, portada_rel, final_rel, cred):
    tags = lambda t: " ".join("#" + x.lstrip("#").replace(" ", "") for x in t)
    R = p["revision"]
    out = [f"# Publicación: {g['titulo']}", "", f"Vídeo: `{final_rel}` · portada: `{portada_rel}`", "",
           "## YouTube Shorts", "", f"**{p['youtube']['titulo']}**", "", p["youtube"]["texto"], "", tags(p["youtube"]["hashtags"]), "",
           "## Instagram (Reels)", "", p["instagram"]["texto"], "", tags(p["instagram"]["hashtags"]), "",
           "## TikTok", "", p["tiktok"]["texto"], "", tags(p["tiktok"]["hashtags"]), "",
           "## Créditos (pegar en la descripción)", "", cred, "## Textos de pantalla alternativos", ""] + \
          [f"{i}. {x}" for i, x in enumerate(p["titulos_alternativos"], 1)] + \
          ["", "## Al subir (decisiones tuyas)", ""] + [f"- {x}" for x in p["decisiones"]] + \
          ["", "## Revisión", "", f"Gancho {R['gancho']}/10 · Claridad {R['claridad']}/10 · Bucle {R['bucle']}/10", "",
           "**Cambios propuestos (no aplicados)**", ""] + [f"- {x}" for x in R["cambios"]] + [""]
    return "\n".join(out)

if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["catalogo"]: print(texto_catalogo())
    elif a[:1] == ["rv1909"]: print(texto_rv1909(a[1:] or ["Lucas 15:3-7"]))
    elif a[:1] == ["cita"]: print(json.dumps(cita_para(a[1] if len(a) > 1 else "oveja_perdida"), ensure_ascii=False, indent=1))
    elif a[:1] == ["ejemplo"]:
        g, av = guion_ejemplo(); print(json.dumps(av, ensure_ascii=False)); resumen_guion(g)
