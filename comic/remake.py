# ESTILO REMAKE: rehace PLANO A PLANO un tramo de un video (YouTube o archivo) con minifiguras LEGO y su audio original.
#   referencia: descarga el tramo (yt-dlp, a comic/referencias/yt_<id>/), corta los planos (cambio de escena de ffmpeg),
#               saca un clip pequeno y tres cuadros por plano, el audio original y las palabras con tiempo de los
#               subtitulos automaticos (VTT de YouTube) -> referencia.json
#   analisis:   Gemini mira todos los planos y las figuras de Mecabricks -> reparto.json (quien es quien y que figura lo
#               hace); despues cada plano (clip con audio + 3 cuadros) -> planos.json (encuadre, camara, quien esta y
#               donde, cajas de las caras, acciones y quien dice cada frase)
# El video es solo referencia local: no se publica nada de el salvo el audio en el montaje final, si el usuario lo decide.
import glob, json, math, os, re, subprocess, time
import comic_parametros as CP

RAIZ = os.path.dirname(os.path.abspath(__file__))
REFERENCIAS = os.path.join(RAIZ, "referencias")
YTDLP = os.path.expanduser("~/.local/bin/yt-dlp")
NODE = os.path.expanduser("~/.local/bin/node")
FIGURAS_MECABRICKS = ["Barbudo", "Chaleco", "Cicatriz", "Panuelo", "TunicaBlanca"]

def _log(m): print(m, flush=True)

def leer(ruta):
    with open(ruta, encoding="utf-8") as f: return json.load(f)

def escribir(ruta, datos):
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    with open(ruta, "w", encoding="utf-8") as f: json.dump(datos, f, indent=2, ensure_ascii=False)

# ---------------------------------------------------------------- tiempos
def segundos(txt):
    """'12:26' -> 746.0; '1:02:03.5' -> 3723.5; 746 -> 746.0"""
    if isinstance(txt, (int, float)): return float(txt)
    s = 0.0
    for parte in str(txt).strip().split(":"): s = s * 60 + float(parte)
    return s

def tramo(params):
    a, b = str(params.get("tramo") or "").split("-")
    t0, t1 = segundos(a), segundos(b)
    if t1 <= t0: raise SystemExit(f"tramo {params.get('tramo')}: el final va antes del principio")
    return t0, t1

def mmss(t): return f"{int(t) // 60:02d}{int(t) % 60:02d}"

def id_youtube(url):
    m = re.search(r"(?:v=|youtu\.be/|shorts/)([A-Za-z0-9_-]{11})", url or "")
    return m.group(1) if m else None

# ---------------------------------------------------------------- descarga
def descargar(fuente, t0, t1, log=_log):
    """Baja (o corta, si es un archivo) el tramo. Reutiliza lo ya bajado. Devuelve dict(video, vtt, info, carpeta)."""
    yid = id_youtube(fuente)
    if yid:
        carpeta = os.path.join(REFERENCIAS, f"yt_{yid}"); os.makedirs(carpeta, exist_ok=True)
        base = os.path.join(carpeta, f"{yid}_{mmss(t0)}-{mmss(t1)}")
        if not os.path.exists(base + ".mp4"):
            log(f"    descargo {fuente} [{t0:.0f}-{t1:.0f} s] -> {carpeta}")
            r = subprocess.run([YTDLP, "--js-runtimes", f"node:{NODE}", "--download-sections",
                                f"*{t0:.3f}-{t1:.3f}", "--force-keyframes-at-cuts",
                                "-f", "bv*[height<=1080][ext=mp4]+ba[ext=m4a]/b[ext=mp4]", "--merge-output-format", "mp4",
                                "--write-info-json", "--write-auto-subs", "--sub-langs", "es,es-419", "--sub-format", "vtt",
                                "-o", base + ".%(ext)s", fuente], capture_output=True, text=True)
            if r.returncode != 0 or not os.path.exists(base + ".mp4"):
                raise SystemExit("yt-dlp fallo:\n" + (r.stdout + r.stderr)[-1500:])
        vtt = next(iter(sorted(glob.glob(base + ".*.vtt"))), None)
        info = base + ".info.json"
        return dict(video=base + ".mp4", vtt=vtt, info=info if os.path.exists(info) else None, carpeta=carpeta, youtube=yid,
                    desfase_vtt=t0)            # el VTT de YouTube va en tiempos del video entero
    ruta = os.path.abspath(os.path.expanduser(fuente))
    if not os.path.exists(ruta): raise SystemExit(f"no encuentro el video {fuente}")
    import hashlib
    h = hashlib.sha1(f"{ruta}|{os.path.getsize(ruta)}".encode()).hexdigest()[:10]
    carpeta = os.path.join(REFERENCIAS, f"archivo_{h}"); os.makedirs(carpeta, exist_ok=True)
    salida = os.path.join(carpeta, f"{os.path.splitext(os.path.basename(ruta))[0]}_{mmss(t0)}-{mmss(t1)}.mp4")
    if not os.path.exists(salida):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t0:.3f}", "-to", f"{t1:.3f}", "-i", ruta, "-c:v", "libx264",
                        "-crf", "16", "-c:a", "aac", "-b:a", "256k", salida], check=True)
    return dict(video=salida, vtt=None, info=None, carpeta=carpeta, youtube=None, desfase_vtt=0.0)

def medir(video):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=width,height,r_frame_rate:format=duration", "-of", "json", video],
                       capture_output=True, text=True, check=True)
    d = json.loads(r.stdout); s = d["streams"][0]; num, den = s["r_frame_rate"].split("/")
    return dict(ancho=s["width"], alto=s["height"], fps=float(num) / float(den), duracion=float(d["format"]["duration"]))

# ---------------------------------------------------------------- planos
def cortes(video, umbral=0.30):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", video, "-vf", f"scale=480:-2,select='gt(scene,{umbral})',showinfo",
                        "-an", "-f", "null", "-"], capture_output=True, text=True)
    return [float(x) for x in re.findall(r"pts_time:([0-9.]+)", r.stderr)]

def planos_de(tcortes, duracion, fps, minimo=0.2):
    """Planos con su tramo en segundos y en fotogramas del remake. Cada plano empieza en un fotograma impar (la animacion
    va en dos): el corte se mueve como mucho un fotograma."""
    ts = [0.0] + [t for t in tcortes if minimo <= t <= duracion - minimo]
    limpios = [ts[0]]
    for t in ts[1:]:
        if t - limpios[-1] >= minimo: limpios.append(t)
    planos = []
    for i, a in enumerate(limpios):
        b = limpios[i + 1] if i + 1 < len(limpios) else duracion
        f0 = 1 + 2 * int(round(a * fps / 2.0))
        planos.append(dict(n=i + 1, t0=round(a, 3), t1=round(b, 3), f0=f0))
    fin = 1 + int(round(duracion * fps))
    for i, p in enumerate(planos):
        p["f1"] = (planos[i + 1]["f0"] - 1) if i + 1 < len(planos) else fin
        p["duracion"] = round(p["t1"] - p["t0"], 3)
    return planos

def clips(video, planos, carpeta, base, ancho_clip=640, ancho_cuadro=960, log=_log):
    """Por plano: clip_NN.mp4 (pequeno, con audio, para Gemini) y tres cuadros (inicio, mitad y final); rutas relativas a
    'base' (la carpeta del proyecto)."""
    os.makedirs(carpeta, exist_ok=True)
    for p in planos:
        n = p["n"]; clip = os.path.join(carpeta, f"clip_{n:02d}.mp4")
        if not os.path.exists(clip):
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{p['t0']:.3f}", "-t", f"{p['duracion']:.3f}", "-i", video,
                            "-vf", f"scale={ancho_clip}:-2", "-c:v", "libx264", "-crf", "30", "-preset", "veryfast",
                            "-c:a", "aac", "-ac", "1", "-b:a", "64k", clip], check=True)
        margen = min(0.12, p["duracion"] / 4)
        cuadros = {}
        for k, t in (("a", p["t0"] + margen), ("b", (p["t0"] + p["t1"]) / 2), ("c", p["t1"] - margen)):
            ruta = os.path.join(carpeta, f"p{n:02d}_{k}.png"); cuadros[k] = os.path.relpath(ruta, base)
            if not os.path.exists(ruta):
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.3f}", "-i", video, "-frames:v", "1",
                                "-vf", f"scale={ancho_cuadro}:-2", ruta], check=True)
            p[f"t_{k}"] = round(t - p["t0"], 3)
        p["clip"] = os.path.relpath(clip, base); p["cuadros"] = cuadros
    return planos

def audio(video, carpeta):
    """original.wav: la mezcla del video tal cual (48 kHz estereo, va al montaje); voz16k.wav: mono 16 kHz para analizar."""
    os.makedirs(carpeta, exist_ok=True)
    orig = os.path.join(carpeta, "original.wav"); v16 = os.path.join(carpeta, "voz16k.wav")
    if not os.path.exists(orig):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", video, "-vn", "-ac", "2", "-ar", "48000", "-c:a", "pcm_s16le", orig], check=True)
    if not os.path.exists(v16):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", orig, "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", v16], check=True)
    return orig, v16

# ---------------------------------------------------------------- subtitulos automaticos de YouTube
def _seg(t):
    h, m, s = t.split(":"); return int(h) * 3600 + int(m) * 60 + float(s)

def palabras_vtt(vtt, t0, t1, desfase=0.0):
    """Palabras con tiempo de un VTT de YouTube (cada linea nueva trae <hh:mm:ss.mmm><c> palabra</c>; la primera palabra
    va en el inicio del bloque). Tiempos relativos al tramo [t0, t1] del video entero (desfase = inicio del tramo)."""
    if not vtt or not os.path.exists(vtt): return []
    txt = open(vtt, encoding="utf-8").read()
    out = []; ultima = None
    for bloque in txt.split("\n\n"):
        m = re.search(r"(\d+:\d+:\d+\.\d+) --> (\d+:\d+:\d+\.\d+)", bloque)
        if not m: continue
        a, b = _seg(m.group(1)), _seg(m.group(2))
        lineas = [l for l in bloque.split("\n")[1:] if l.strip()]
        if not lineas or b - a < 0.05: continue
        nueva = lineas[-1]; limpia = re.sub(r"<[^>]+>", "", nueva).strip()
        if not limpia or limpia == ultima: continue
        ultima = limpia
        if "<c>" in nueva:
            trozos = re.split(r"<(\d+:\d+:\d+\.\d+)>", nueva)
            palabras = [(a, re.sub(r"<[^>]+>", "", trozos[0]).strip())]
            for i in range(1, len(trozos), 2):
                palabras.append((_seg(trozos[i]), re.sub(r"<[^>]+>", "", trozos[i + 1]).strip()))
        else:
            ws = limpia.split(); palabras = [(a + (b - a) * k / max(1, len(ws)), w) for k, w in enumerate(ws)]
        for t, w in palabras:
            for w2 in w.split():
                if t0 - 0.05 <= t <= t1: out.append(dict(t=round(max(0.0, t - t0), 3), w=w2))
    out.sort(key=lambda x: x["t"])
    return out

def frases(palabras, duracion, pausa=0.55, maximo=9.0):
    """Agrupa las palabras en frases (pausa larga, punto, interrogacion o exclamacion final, o 'maximo' segundos)."""
    out = []; act = []
    def cerrar(t_fin):
        if act:
            out.append(dict(i=len(out), t0=act[0]["t"], t1=round(min(t_fin, duracion), 3), texto=" ".join(x["w"] for x in act)))
    for k, p in enumerate(palabras):
        sig = palabras[k + 1]["t"] if k + 1 < len(palabras) else min(duracion, p["t"] + 0.6)
        act.append(p)
        fin_frase = p["w"].endswith((".", "?", "!", "…")) or p["w"].startswith("[")
        if sig - p["t"] > pausa or fin_frase or p["t"] - act[0]["t"] > maximo:
            cerrar(min(sig, p["t"] + 0.7) if sig - p["t"] > pausa else sig); act = []
    cerrar(min(duracion, (palabras[-1]["t"] + 0.6) if palabras else 0))
    return out

def referencia(fuente, t0, t1, dir_proy, fps, umbral=0.30, log=_log):
    d = descargar(fuente, t0, t1, log=log)
    m = medir(d["video"]); dur = m["duracion"]
    tc = cortes(d["video"], umbral)
    planos = planos_de(tc, dur, fps)
    log(f"    {len(planos)} planos en {dur:.1f} s ({m['ancho']}x{m['alto']} a {m['fps']:g} fps)")
    clips(d["video"], planos, os.path.join(dir_proy, "referencia", "planos"), dir_proy, log=log)
    orig, v16 = audio(d["video"], os.path.join(dir_proy, "referencia", "audio"))
    pal = palabras_vtt(d["vtt"], t0, t1, desfase=d["desfase_vtt"] or 0.0) if d["vtt"] else []
    fr = frases(pal, dur)
    for p in planos:
        p["frases"] = [f["i"] for f in fr if f["t0"] < p["t1"] - 0.05 and f["t1"] > p["t0"] + 0.05]
    return dict(fuente=fuente, tramo=[t0, t1], video=d["video"], vtt=d["vtt"], youtube=d["youtube"], medidas=m, fps=fps,
                umbral_cortes=umbral, duracion=dur, frame_fin=planos[-1]["f1"], planos=planos,
                audio=dict(original=os.path.relpath(orig, dir_proy), voz16k=os.path.relpath(v16, dir_proy)),
                palabras=pal, frases=fr)

def hoja_planos(ref, dir_proy, destino, columnas=4, ancho=384):
    """Hoja con el cuadro del medio de cada plano, su numero y su duracion."""
    from PIL import Image, ImageDraw, ImageFont
    try: fuente = ImageFont.truetype("DejaVuSans-Bold.ttf", 18)
    except OSError: fuente = ImageFont.load_default()
    ims = []
    for p in ref["planos"]:
        im = Image.open(os.path.join(dir_proy, p["cuadros"]["b"])).convert("RGB")
        im = im.resize((ancho, int(im.height * ancho / im.width)), Image.LANCZOS); ims.append((p, im))
    h = ims[0][1].height; filas = math.ceil(len(ims) / columnas)
    hoja = Image.new("RGB", (columnas * (ancho + 4) + 4, filas * (h + 4) + 4), (255, 255, 255)); dr = ImageDraw.Draw(hoja)
    for k, (p, im) in enumerate(ims):
        x = 4 + (k % columnas) * (ancho + 4); y = 4 + (k // columnas) * (h + 4); hoja.paste(im, (x, y))
        t = f"{p['n']}  f{p['f0']}  {p['duracion']:.1f}s"
        dr.rectangle((x, y, x + 12 + 10 * len(t), y + 26), fill=(0, 0, 0)); dr.text((x + 6, y + 3), t, fill=(255, 230, 0), font=fuente)
    hoja.save(destino); return destino

# ---------------------------------------------------------------- analisis con Gemini
TIPOS_PLANO = {"gran_general": "el lugar entero, la gente diminuta", "general": "el grupo y el lugar, de cuerpo entero",
               "conjunto": "varios personajes de cuerpo entero o de rodillas arriba", "medio": "de la cintura arriba",
               "medio_corto": "del pecho arriba", "primer_plano": "la cara y los hombros", "primerisimo_plano": "solo la cara",
               "detalle": "una mano o un objeto"}
ANGULOS = ["normal", "picado", "contrapicado", "cenital"]
ALTURAS_CAMARA = ["suelo", "cintura", "pecho", "ojos", "por_encima"]
LENTES = {"angular": "deforma, mucho fondo", "normal": "como el ojo", "tele": "fondo comprimido y desenfocado"}
MOVIMIENTOS = ["fijo", "paneo_izquierda", "paneo_derecha", "travelling_izquierda", "travelling_derecha", "acercar", "alejar",
               "subir", "bajar", "seguir", "en_mano"]
ORIENTACIONES = ["frente", "tres_cuartos_izquierda", "perfil_izquierda", "tres_cuartos_derecha", "perfil_derecha", "espaldas"]
CUERPO_VISIBLE = ["cabeza", "busto", "cintura", "rodillas", "entero"]
FONDOS = ["muro", "columnas", "escalinata", "puerta", "ventanas", "cielo", "multitud", "puestos", "antorchas", "tejados"]
ACCIONES_REMAKE = dict(CP.ACCIONES_MINIFIG, **{
    "hablar": "habla moviendo un poco las manos", "gesticular": "habla con gestos amplios de los brazos",
    "brazos_abiertos": "abre los brazos a los lados", "mano_alzada": "levanta una mano a media altura (explica, pide calma)",
    "asentir": "mueve la cabeza que si", "negar": "mueve la cabeza que no", "reir": "rie, hombros arriba y abajo",
    "cruzar_brazos": "brazos cruzados delante", "levantar_brazos": "los dos brazos arriba (aclama)",
    "escuchar": "quieto, mira al que habla", "avanzar": "da unos pasos hacia 'hacia'", "retroceder": "da unos pasos atras",
    "volverse": "se gira hacia 'hacia'", "tocar_hombro": "pone la mano en el hombro de 'hacia'"})

def _tipos():
    S, N, I, B = {"type": "STRING"}, {"type": "NUMBER"}, {"type": "INTEGER"}, {"type": "BOOLEAN"}
    E = lambda vals: {"type": "STRING", "enum": list(vals)}
    A = lambda it: {"type": "ARRAY", "items": it}
    def obj(props, opcionales=()):
        return {"type": "OBJECT", "properties": props, "required": [k for k in props if k not in opcionales],
                "propertyOrdering": list(props)}
    return S, N, I, B, E, A, obj

def esquema_reparto():
    S, N, I, B, E, A, obj = _tipos()
    ldraw = obj(dict(edad=E(CP.EDADES), piel=E(CP.PIELES_LDRAW), ropa=E(CP.COLORES_ROPA), piernas=E(["piernas", "tunica"]),
                     color_piernas=E(CP.COLORES_ROPA), tocado=E(CP.TOCADOS_LDRAW), color_tocado=E(CP.COLORES_ROPA),
                     pelo=E(CP.PELOS_LDRAW), color_pelo=E(CP.COLORES_PELO), cara=E(CP.BASES_CARA)))
    personaje = obj(dict(id=S, nombre=S, descripcion=S, papel=E(["principal", "secundario", "multitud"]), habla=B,
                         planos=A(I), figura=E(FIGURAS_MECABRICKS + ["ldraw"]), motivo=S, ldraw=ldraw))
    return obj(dict(personajes=A(personaje), lugar=S, multitud=obj(dict(cuantos=I, ropa=A(E(CP.COLORES_ROPA)), descripcion=S)),
                    avisos=A(S)))

SISTEMA_REPARTO = """Eres el director de casting de un remake con minifiguras LEGO de una escena de una serie. Ves el cuadro
del medio de cada plano (numerado) y las figuras LEGO de Mecabricks disponibles. Identifica a los personajes que se
repiten entre planos y dales un id corto en snake_case que describa su aspecto o su papel (jesus, fariseo_barba_gris,
joven_chaleco_amarillo...). Pon 'nombre' solo si es inequivoco por el dialogo o por ser muy conocido (Jesus); si no,
deja ''. Los figurantes sin papel van todos en 'multitud' (no los listes uno a uno).
Asigna figuras de Mecabricks solo a personajes principales o secundarios que se parezcan de verdad (pelo, barba, ropa,
sexo); cada figura de Mecabricks como mucho a un personaje. El resto, 'ldraw', con su vestuario LDraw lo mas parecido
posible (tunicas: piernas 'tunica'; pelo y barba segun se ve). Escribe todo en espanol."""

def reparto(op, ref, dir_proy, fichas, log=_log):
    """fichas: {figura_mecabricks: png} retratos de las figuras disponibles."""
    import ia_vertex as IA
    partes = [{"text": f"Escena de {ref['duracion']:.0f} s en {len(ref['planos'])} planos. Dialogo (subtitulos "
                       f"automaticos): {' '.join(f['texto'] for f in ref['frases'])[:5000]}"}]
    for p in ref["planos"]:
        partes += [{"text": f"Plano {p['n']} ({p['duracion']:.1f} s):"}, IA.imagen(os.path.join(dir_proy, p["cuadros"]["b"]))]
    for fig, png in fichas.items():
        partes += [{"text": f"Figura de Mecabricks '{fig}':"}, IA.imagen(png)]
    log(f"    {getattr(op, 'modelo', IA.MODELO)} hace el reparto con {len(ref['planos'])} cuadros y {len(fichas)} figuras…")
    r, meta = IA.llamar(op, partes, SISTEMA_REPARTO, esquema_reparto(), 0.3)
    usadas = set(); av = list(r.get("avisos") or [])
    for p in r["personajes"]:
        p["id"] = CP.slug(p["id"], 30).replace("-", "_") or "personaje"
        if p["figura"] != "ldraw":
            if p["figura"] in usadas: av.append(f"{p['id']}: la figura {p['figura']} ya estaba asignada; va en LDraw"); p["figura"] = "ldraw"
            usadas.add(p["figura"])
    return r, meta, av

def esquema_plano():
    S, N, I, B, E, A, obj = _tipos()
    caja = A(I)
    accion = obj(dict(accion=E(sorted(ACCIONES_REMAKE)), inicio=N, fin=N, hacia=S))
    personaje = obj(dict(id=S, en_foco=B, cara_inicio=caja, cara_mitad=caja, cara_final=caja, cuerpo_visible=E(CUERPO_VISIBLE),
                         orientacion=E(ORIENTACIONES), mira=S, emocion=E(CP.EMOCIONES), acciones=A(accion)))
    frase = obj(dict(i=I, quien=S, emocion=E(CP.EMOCIONES)))
    return obj(dict(n=I, tipo=E(TIPOS_PLANO), angulo=E(ANGULOS), altura=E(ALTURAS_CAMARA), lente=E(LENTES),
                    movimiento=E(MOVIMIENTOS), intensidad=E(["nula", "leve", "marcada"]),
                    profundidad_campo=E(["corta", "media", "larga"]), contra_hombro=S, multitud=E(["ninguna", "poca", "media", "densa"]),
                    fondo=A(E(FONDOS)), personajes=A(personaje), frases=A(frase), descripcion=S))

SISTEMA_PLANO = """Eres el director de fotografia de un remake con minifiguras LEGO que copia PLANO A PLANO una escena de una
serie. Te doy un plano: el clip (con su audio), tres cuadros (inicio, mitad y final), el reparto con los ids y las frases
del dialogo que suenan en el plano. Describe el plano para poder rehacerlo igual:
- tipo de plano, angulo, altura de la camara, lente aparente, movimiento de camara y su intensidad, profundidad de campo.
- contra_hombro: id del personaje que tapa en primer termino (desenfocado, de espaldas) o ''.
- personajes que se ven (ids del reparto; los figurantes no se listan, se resumen en 'multitud'):
  caja de la CARA de cada uno en cada cuadro como [ymin, xmin, ymax, xmax] de 0 a 1000 sobre el cuadro ([] si no se ve
  en ese cuadro), si esta enfocado, cuanto cuerpo se ve, hacia donde esta girado respecto a la camara, a quien o donde
  mira ('camara', un id, 'izquierda', 'derecha', 'abajo', 'arriba'), su emocion y sus acciones con tiempos en segundos
  desde el principio del plano (solo las del vocabulario; 'hablar' mientras habla si no hace otra cosa).
- frases: para CADA frase que te doy, quien la dice (un id del reparto, 'multitud' para murmullos y risas, o
  'fuera_de_cuadro_<id>' no: usa el id aunque no se vea) y con que emocion. Usa el audio: la voz y el movimiento de labios.
- descripcion: una o dos frases de lo que pasa, para el animador.
Escribe en espanol."""

def analizar_plano(op, ref, p, rep, dir_proy):
    import ia_vertex as IA
    ids = [x["id"] for x in rep["personajes"]]
    frs = [ref["frases"][i] for i in p["frases"]]
    txt = (f"Plano {p['n']} de {len(ref['planos'])}: {p['duracion']:.2f} s (del {p['t0']:.2f} al {p['t1']:.2f} de la escena). "
           f"Cuadros en t={p['t_a']:.2f}, {p['t_b']:.2f} y {p['t_c']:.2f} s del plano.\n"
           f"Reparto: " + "; ".join(f"{x['id']}: {x['descripcion']}" for x in rep["personajes"]) +
           f"\nIds validos: {', '.join(ids + ['multitud'])}.\n"
           "Frases (i, desde, hasta, en segundos desde el principio del plano):\n" +
           "\n".join(f"  {f['i']}: [{max(0.0, f['t0'] - p['t0']):.2f}-{min(p['duracion'], f['t1'] - p['t0']):.2f}] «{f['texto']}»"
                     for f in frs) + ("" if frs else "  (ninguna)"))
    with open(os.path.join(dir_proy, p["clip"]), "rb") as f:
        import base64
        clip = {"inlineData": {"mimeType": "video/mp4", "data": base64.b64encode(f.read()).decode()}}
    partes = [{"text": txt}, clip]
    for k, nombre in (("a", "inicio"), ("b", "mitad"), ("c", "final")):
        partes += [{"text": f"Cuadro {nombre}:"}, IA.imagen(os.path.join(dir_proy, p["cuadros"][k]))]
    r, meta = IA.llamar(op, partes, SISTEMA_PLANO, esquema_plano(), 0.2)
    return validar_plano(r, p, ids, frs), meta

def validar_plano(r, p, ids, frs):
    validos = set(ids) | {"multitud"}
    r["n"] = p["n"]
    pers = []
    for x in r.get("personajes") or []:
        if x["id"] not in ids: continue
        for k in ("cara_inicio", "cara_mitad", "cara_final"):
            c = x.get(k) or []
            x[k] = [max(0, min(1000, int(v))) for v in c] if len(c) == 4 and c[2] > c[0] and c[3] > c[1] else []
        for a in x.get("acciones") or []:
            a["inicio"] = max(0.0, min(p["duracion"], float(a["inicio"]))); a["fin"] = max(a["inicio"], min(p["duracion"], float(a["fin"])))
        pers.append(x)
    r["personajes"] = pers
    if r.get("contra_hombro") not in ids: r["contra_hombro"] = ""
    dadas = {f["i"] for f in frs}
    r["frases"] = [f for f in (r.get("frases") or []) if f["i"] in dadas and f["quien"] in validos]
    return r

def quien_dice(planos_ia, ref):
    """Cada frase con su hablante: el que le asigna el plano donde mas dura (las frases pueden cruzar cortes)."""
    votos = {}
    for pa, p in zip(planos_ia, ref["planos"]):
        for f in pa["frases"]:
            fr = ref["frases"][f["i"]]
            dur = max(0.0, min(fr["t1"], p["t1"]) - max(fr["t0"], p["t0"]))
            votos.setdefault(f["i"], []).append((dur, f["quien"], f["emocion"]))
    out = []
    for fr in ref["frases"]:
        v = sorted(votos.get(fr["i"], []), reverse=True)
        out.append(dict(fr, quien=v[0][1] if v else "multitud", emocion=v[0][2] if v else "neutral"))
    return out

def huella_reparto(rep):
    import hashlib
    return hashlib.sha1(json.dumps(sorted((x["id"], x["descripcion"]) for x in rep["personajes"]),
                                   ensure_ascii=False).encode()).hexdigest()[:12]

def mejor_cara(pid, planos_ia):
    """(plano, cuadro, caja) donde la cara del personaje se ve mas grande y enfocada."""
    mejor = None
    for pa in planos_ia:
        for x in pa["personajes"]:
            if x["id"] != pid: continue
            for k, clave in (("a", "cara_inicio"), ("b", "cara_mitad"), ("c", "cara_final")):
                c = x.get(clave) or []
                if len(c) != 4: continue
                area = (c[2] - c[0]) * (c[3] - c[1]) * (1.0 if x.get("en_foco") else 0.4)
                if mejor is None or area > mejor[0]: mejor = (area, pa["n"], k, c)
    return mejor[1:] if mejor else None

def hoja_reparto(ref, rep, planos_ia, dir_proy, destino, lado=220):
    """Una fila por personaje: su cara en el video (el plano donde mas se ve), la figura que lo hace y sus datos."""
    from PIL import Image, ImageDraw, ImageFont
    try: f1 = ImageFont.truetype("DejaVuSans-Bold.ttf", 20); f2 = ImageFont.truetype("DejaVuSans.ttf", 16)
    except OSError: f1 = f2 = ImageFont.load_default()
    por_n = {p["n"]: p for p in ref["planos"]}
    filas = [x for x in rep["personajes"] if x["papel"] != "multitud"]
    hoja = Image.new("RGB", (lado * 2 + 760, len(filas) * (lado + 10) + 10), (240, 236, 228)); dr = ImageDraw.Draw(hoja)
    for k, x in enumerate(filas):
        y = 10 + k * (lado + 10)
        m = mejor_cara(x["id"], planos_ia)
        if m:
            n, cuadro, c = m; im = Image.open(os.path.join(dir_proy, por_n[n]["cuadros"][cuadro])).convert("RGB")
            W, H = im.size; cy, cx = (c[0] + c[2]) / 2000 * H, (c[1] + c[3]) / 2000 * W
            r = max((c[2] - c[0]) / 1000 * H, (c[3] - c[1]) / 1000 * W) * 1.25
            hoja.paste(im.crop((int(cx - r), int(cy - r), int(cx + r), int(cy + r))).resize((lado, lado), Image.LANCZOS), (10, y))
            dr.text((14, y + lado - 22), f"plano {n}", fill=(255, 255, 0), font=f2)
        if x["figura"] != "ldraw" and x["figura"] in rep.get("fichas", {}):
            fi = Image.open(os.path.join(dir_proy, rep["fichas"][x["figura"]])).convert("RGB")
            fi = fi.crop((0, 0, fi.width, int(fi.width * 1.0))).resize((lado, lado), Image.LANCZOS); hoja.paste(fi, (lado + 20, y))
        else:
            dr.rectangle((lado + 20, y, 2 * lado + 20, y + lado), fill=(205, 200, 190))
            dr.text((lado + 40, y + lado // 2 - 10), "LDraw", fill=(60, 60, 60), font=f1)
        tx = 2 * lado + 40
        dr.text((tx, y + 4), f"{x['id']}  ({x['papel']}{', ' + x['nombre'] if x.get('nombre') else ''})", fill=(20, 20, 20), font=f1)
        dr.text((tx, y + 34), f"figura: {x['figura']}   planos: {len(x['planos'])}", fill=(40, 40, 40), font=f2)
        import textwrap
        for j, l in enumerate(textwrap.wrap(x["descripcion"], 80)[:5]):
            dr.text((tx, y + 62 + 20 * j), l, fill=(40, 40, 40), font=f2)
        if x["figura"] == "ldraw":
            L = x["ldraw"]; t = f"LDraw: {L['edad']}, piel {L['piel']}, ropa {L['ropa']}, {L['piernas']} {L['color_piernas']}, "\
                               f"tocado {L['tocado']} {L['color_tocado']}, pelo {L['pelo']} {L['color_pelo']}, {L['cara']}"
            for j, l in enumerate(textwrap.wrap(t, 80)[:2]): dr.text((tx, y + 170 + 20 * j), l, fill=(90, 50, 20), font=f2)
    hoja.save(destino); return destino

# ---------------------------------------------------------------- voces: turnos de dialogo y visemas (LipSync LEGO)
def turnos(dialogo, ids, pausa=0.45, margen=(0.12, 0.25), duracion=None):
    """Junta las frases seguidas de un mismo personaje (con huecos de menos de 'pausa' s) en turnos de voz. La multitud
    no tiene boca. Cada turno lleva su tramo de audio con un margen antes y despues."""
    out = []
    for f in dialogo:
        if f["quien"] not in ids: continue
        if out and out[-1]["quien"] == f["quien"] and f["t0"] - out[-1]["t1"] < pausa:
            t = out[-1]; t["t1"] = f["t1"]; t["texto"] += " " + f["texto"]; t["frases"].append(f["i"]); continue
        out.append(dict(quien=f["quien"], t0=f["t0"], t1=f["t1"], texto=f["texto"], emocion=f["emocion"], frases=[f["i"]]))
    for t in out:
        t["a0"] = round(max(0.0, t["t0"] - margen[0]), 3)
        t["a1"] = round(min(duracion or 1e9, t["t1"] + margen[1]), 3)
        t["texto"] = re.sub(r"\[[^\]]*\]", "", t["texto"]).strip()       # [risas], [musica]: no se dicen
    return [t for t in out if t["texto"]]

def visemas_turnos(ts, dir_proy, fps, wav_origen, log=_log):
    """Corta el audio de cada turno y lo analiza con LipSync LEGO (blender -c lipsync lote, via parabola.visemas_lineas).
    Anade a cada turno 'wav', 'inicio', 'visemas' y 'lipsync'."""
    import hashlib, parabola as PA
    carpeta = os.path.join(dir_proy, "audio", "turnos"); os.makedirs(carpeta, exist_ok=True)
    for t in ts:
        clave = hashlib.sha1(f"{t['quien']}|{t['texto']}|{t['a0']}|{t['a1']}".encode()).hexdigest()[:12]
        rel = f"audio/turnos/linea_{clave}.wav"; ruta = os.path.join(dir_proy, rel)
        if not os.path.exists(ruta):
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t['a0']:.3f}", "-t", f"{t['a1'] - t['a0']:.3f}", "-i", wav_origen,
                            "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", ruta], check=True)
        t["wav"] = rel; t["inicio"] = 1 + int(round(t["a0"] * fps)); t["fin"] = 1 + int(round(t["a1"] * fps))
    falso = dict(fps=fps, escenas=[dict(lineas=ts)])
    n = PA.visemas_lineas(falso, dir_proy, log=log)
    return n

# ---------------------------------------------------------------- puesta en escena (planta comun a todos los planos)
BU_POR_METRO = 3.0          # minifiguras: 1 m de la escena real = 3 BU (una figura de 4 BU ocupa ~1,7 BU de ancho)

def esquema_puesta():
    S, N, I, B, E, A, obj = _tipos()
    pj = obj(dict(id=S, x=N, y=N, mira=S, notas=S))
    return obj(dict(personajes=A(pj), multitud=obj(dict(radio_min=N, radio_max=N, delante_de_jesus=B, notas=S)), notas=S))

SISTEMA_PUESTA = """Eres el director de un remake con minifiguras LEGO. A partir de los planos de una escena, dibuja la PLANTA
comun (donde esta cada personaje), para que todos los planos se puedan rehacer con la misma geografia: en metros, Jesus
(o el personaje central) en el origen (0, 0) mirando hacia +Y; vista desde arriba, +Y hacia arriba y +X a la derecha (que
es tambien la derecha de Jesus). Usa los planos generales y de conjunto, el eje de miradas (quien mira a quien y desde
que lado aparece en cuadro) y la regla de los 180 grados. 'mira': id del personaje al que mira la mayor parte del tiempo,
o 'centro'. La multitud rodea la escena entre radio_min y radio_max (m) alrededor del origen; delante_de_jesus indica si
tambien hay gente entre Jesus y quienes le hablan."""

def puesta(op, ref, rep, planos_ia, dir_proy, log=_log):
    import ia_vertex as IA
    ids = [x["id"] for x in rep["personajes"] if x["papel"] != "multitud"]
    resumen = "\n".join(f"Plano {pa['n']} ({pa['tipo']}, {pa['movimiento']}): {pa['descripcion']} Se ven: " +
                        ", ".join(f"{x['id']} ({x['orientacion']}, mira {x['mira']}, cara en x={(x['cara_mitad'] or x['cara_inicio'] or [0,0,0,0])[1] / 10:.0f}-{(x['cara_mitad'] or x['cara_inicio'] or [0,0,0,1000])[3] / 10:.0f}%)"
                                  for x in pa["personajes"]) for pa in planos_ia)
    generales = [pa["n"] for pa in planos_ia if pa["tipo"] in ("gran_general", "general", "conjunto")][:10]
    partes = [{"text": f"Personajes: {', '.join(ids)}.\nPlanos:\n{resumen}\nCuadros de los planos generales y de conjunto:"}]
    por_n = {p["n"]: p for p in ref["planos"]}
    for n in generales: partes += [{"text": f"Plano {n}:"}, IA.imagen(os.path.join(dir_proy, por_n[n]["cuadros"]["b"]))]
    log(f"    {getattr(op, 'modelo', IA.MODELO)} dibuja la planta con {len(generales)} planos generales…")
    r, meta = IA.llamar(op, partes, SISTEMA_PUESTA, esquema_puesta(), 0.3)
    return validar_puesta(r, ids), meta

def validar_puesta(r, ids, sep=1.9):
    """Pasa a BU, quita ids desconocidos, anade los que falten y separa a los que se pisan."""
    pos = {}
    for p in r.get("personajes") or []:
        if p["id"] in ids and p["id"] not in pos:
            pos[p["id"]] = dict(id=p["id"], x=float(p["x"]) * BU_POR_METRO, y=float(p["y"]) * BU_POR_METRO,
                                mira=p.get("mira") or "centro", notas=p.get("notas", ""))
    for k, pid in enumerate(i for i in ids if i not in pos):
        a = 2.4 + 0.5 * k; pos[pid] = dict(id=pid, x=6.0 * math.cos(a), y=6.0 * math.sin(a), mira="centro", notas="(sin sitio: puesto a mano)")
    lista = sorted(pos.values(), key=lambda q: ids.index(q["id"]))      # el central (Jesus) primero
    for _ in range(60):                                       # separar
        mov = False
        for i, a in enumerate(lista):
            for b in lista[i + 1:]:
                dx, dy = b["x"] - a["x"], b["y"] - a["y"]; d = math.hypot(dx, dy)
                if d < sep:
                    if d < 1e-6: dx, dy, d = 1.0, 0.0, 1.0
                    e = (sep - d) / 2 + 0.01
                    for q, s in ((a, -1), (b, 1)):
                        if q["id"] == ids[0] and s == -1: continue
                        q["x"] += s * dx / d * e; q["y"] += s * dy / d * e
                    mov = True
        if not mov: break
    for q in lista:
        if q["mira"] not in pos and q["mira"] != "centro": q["mira"] = "centro"
    m = r.get("multitud") or {}
    multitud = dict(radio_min=max(3.0, float(m.get("radio_min", 4)) * BU_POR_METRO * 0.6),
                    radio_max=min(36.0, max(12.0, float(m.get("radio_max", 12)) * BU_POR_METRO * 0.6)),
                    delante_de_jesus=bool(m.get("delante_de_jesus", False)), notas=m.get("notas", ""))
    return dict(personajes=lista, multitud=multitud, notas=r.get("notas", ""), bu_por_metro=BU_POR_METRO)

# ---------------------------------------------------------------- previa: original frente a LEGO
def hojas_comparar(ref, dir_proy, carpeta, por_hoja=11, ancho=640):
    """Hojas con el cuadro b del original (izquierda) y el fotograma LEGO del mismo instante (derecha), plano a plano."""
    from PIL import Image, ImageDraw, ImageFont
    try: fuente = ImageFont.truetype("DejaVuSans-Bold.ttf", 20)
    except OSError: fuente = ImageFont.load_default()
    filas = []
    for p in ref["planos"]:
        lego = os.path.join(carpeta, f"plano_{p['n']:02d}.png")
        if not os.path.exists(lego): continue
        a = Image.open(os.path.join(dir_proy, p["cuadros"]["b"])).convert("RGB"); a = a.resize((ancho, int(a.height * ancho / a.width)))
        b = Image.open(lego).convert("RGB"); b = b.resize((ancho, int(b.height * ancho / b.width)))
        im = Image.new("RGB", (2 * ancho + 6, max(a.height, b.height)), "white"); im.paste(a, (0, 0)); im.paste(b, (ancho + 6, 0))
        ImageDraw.Draw(im).text((8, 6), f"{p['n']}  {mmss(p['t0'])}", fill="yellow", font=fuente, stroke_width=2, stroke_fill="black")
        filas.append(im)
    hojas = []
    for k in range(0, len(filas), por_hoja):
        grupo = filas[k:k + por_hoja]; H = sum(i.height + 6 for i in grupo)
        hoja = Image.new("RGB", (2 * ancho + 6, H), "white"); y = 0
        for i in grupo: hoja.paste(i, (0, y)); y += i.height + 6
        ruta = os.path.join(carpeta, f"comparar_{k // por_hoja + 1}.png"); hoja.save(ruta); hojas.append(ruta)
    return hojas
