# ESTILO ANUNCIO del agente de comic: anuncios cortos de producto (belleza) SIN VOZ, con musica y textos en pantalla.
#   productos  fotos (--fotos) -> Gemini las analiza (envase, colores, partes, etiqueta, texto) -> comic/productos/<id>/
#              (producto.json + recortes) -> productos.json del proyecto
#   guion      Gemini escribe el anuncio (escenas con plano, movimiento, efectos y textos de pantalla) -> guion.json
#   musica     prompt para generar la pista (Higgsfield: ElevenLabs Music) y, con --musica <archivo|url>, la pista: se
#              analiza el pulso y los cortes de escena caen en el compas -> tiempos.json (sin --musica: tiempos del guion)
#   textos     titulares y cartela final con Motion Canvas (PNG con alfa) -> textos/fotogramas.vN/
#   montaje    pelicula + textos + musica con ffmpeg -> final/final.vN.mp4
#   publicacion copy para Instagram, TikTok, Facebook y estados de WhatsApp -> publicacion/
# La escena 3D la construye y anima blender/b_anuncio.py (productos: blender/producto_3d.py; ambiente: tema_<tema>.py).
import base64, colorsys, copy, glob, hashlib, json, math, os, re, shutil, subprocess, sys, time, urllib.parse, urllib.request, zipfile

COMIC = os.path.dirname(os.path.abspath(__file__))
if COMIC not in sys.path: sys.path.insert(0, COMIC)
import comic_parametros as CP

UA = {"User-Agent": "agente-comic-blender/1.0"}
PRODUCTOS = os.path.join(COMIC, "productos")          # biblioteca de productos analizados (se reutilizan entre videos)
FUENTES = {   # (archivo en descargas/fuentes, url) - Google Fonts, OFL 1.1
    "PlayfairDisplay-Variable.ttf": "https://github.com/google/fonts/raw/main/ofl/playfairdisplay/PlayfairDisplay%5Bwght%5D.ttf",
    "PlayfairDisplay-Italic-Variable.ttf": "https://github.com/google/fonts/raw/main/ofl/playfairdisplay/PlayfairDisplay-Italic%5Bwght%5D.ttf",
    "OFL-PlayfairDisplay.txt": "https://github.com/google/fonts/raw/main/ofl/playfairdisplay/OFL.txt",
    "Montserrat-Variable.ttf": "https://github.com/google/fonts/raw/main/ofl/montserrat/Montserrat%5Bwght%5D.ttf",
    "OFL-Montserrat.txt": "https://github.com/google/fonts/raw/main/ofl/montserrat/OFL.txt",
}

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

# ================================================================ recursos del tema (descargas, una vez)
def ruta_hdri(tema, clave=None):
    h = tema["hdri"] if clave is None else tema["hdri"].get(clave)
    return os.path.join(CP.DESCARGAS, "polyhaven", "hdris", f"{h['id']}_{h['res']}.hdr") if h else None

def ruta_arena(tema):
    a = tema["arena"]
    if a.get("fuente") == "polyhaven": return os.path.join(CP.DESCARGAS, "polyhaven", "texturas", a["id"])
    return os.path.join(CP.DESCARGAS, "ambientcg", a["id"])

def ruta_decorado(cfg):
    """Archivo del decorado descargado (.gltf de Poly Haven o .blend de BlenderKit), o None."""
    if cfg["fuente"] == "polyhaven":
        r = os.path.join(CP.DESCARGAS, "modelos", f"polyhaven_{cfg['id']}", f"{cfg['id']}.gltf")
        return r if os.path.exists(r) else None
    import blenderkit as BK
    return BK.ruta_blend(cfg["carpeta"])

def rutas(params):
    """Rutas de los recursos ya descargados del tema (sin descargar nada): hdri, arena y cada decorado."""
    tema = CP.tema_anuncio(params); out = {}
    if os.path.exists(ruta_hdri(tema)): out["hdri"] = ruta_hdri(tema)
    if tema["hdri"].get("cielo") and os.path.exists(ruta_hdri(tema, "cielo")): out["cielo"] = ruta_hdri(tema, "cielo")
    if os.path.isdir(ruta_arena(tema)): out["arena"] = ruta_arena(tema)
    for k, cfg in tema.get("decorado", {}).items():
        r = ruta_decorado(cfg)
        if r: out[k] = r
    import blenderkit as BK
    for k, cfg in ((tema.get("fondo") or {}).get("modelos") or {}).items():
        if BK.ruta_blend(cfg["carpeta"]): out[k] = BK.ruta_blend(cfg["carpeta"])
    return out

def recursos(params, log=_log):
    """Descarga lo que pide el tema (HDRI, arena, decorado) y las fuentes de los textos. Devuelve {clave: ruta}."""
    tema = CP.tema_anuncio(params); out = {}
    for nombre, url in FUENTES.items():
        dst = os.path.join(CP.DESCARGAS, "fuentes", nombre)
        if not os.path.exists(dst): _bajar(url, dst); log(f"    fuente {nombre}")
        out[nombre] = dst
    dst = ruta_hdri(tema)
    if not os.path.exists(dst):
        h = tema["hdri"]
        files = json.loads(urllib.request.urlopen(urllib.request.Request(f"https://api.polyhaven.com/files/{h['id']}", headers=UA), timeout=60).read())
        _bajar(files["hdri"][h["res"]]["hdr"]["url"], dst); log(f"    HDRI {h['id']} ({h['res']}, Poly Haven CC0)")
    out["hdri"] = dst
    c = tema["hdri"].get("cielo")
    if c and not os.path.exists(ruta_hdri(tema, "cielo")):
        files = json.loads(urllib.request.urlopen(urllib.request.Request(f"https://api.polyhaven.com/files/{c['id']}", headers=UA), timeout=60).read())
        _bajar(files["hdri"][c["res"]]["hdr"]["url"], ruta_hdri(tema, "cielo")); log(f"    cielo {c['id']} ({c['res']}, Poly Haven CC0)")
    if c: out["cielo"] = ruta_hdri(tema, "cielo")
    a = tema["arena"]; carpeta = ruta_arena(tema)
    if a.get("fuente") == "polyhaven":
        if not glob.glob(os.path.join(carpeta, "*_diff_*.jpg")):
            files = json.loads(urllib.request.urlopen(urllib.request.Request(f"https://api.polyhaven.com/files/{a['id']}", headers=UA), timeout=60).read())
            for mapa in ("Diffuse", "nor_gl", "Rough", "Displacement"):
                url = files[mapa][a["res"]]["jpg"]["url"]; _bajar(url, os.path.join(carpeta, os.path.basename(url)))
            log(f"    arena {a['id']} ({a['res']}, Poly Haven CC0)")
    elif not glob.glob(os.path.join(carpeta, "*_Color.jpg")):
        z = os.path.join(CP.DESCARGAS, "ambientcg", f"{a['id']}_{a['res']}-JPG.zip")
        if not os.path.exists(z): _bajar(f"https://ambientcg.com/get?file={a['id']}_{a['res']}-JPG.zip", z)
        os.makedirs(carpeta, exist_ok=True)
        with zipfile.ZipFile(z) as zf:     # solo las imagenes que se usan; nada se ejecuta
            for n in zf.namelist():
                if re.search(r"_(Color|NormalGL|Roughness|Displacement|AmbientOcclusion)\.jpg$", n):
                    with zf.open(n) as src, open(os.path.join(carpeta, os.path.basename(n)), "wb") as o: shutil.copyfileobj(src, o)
        log(f"    arena {a['id']} ({a['res']}, ambientCG CC0)")
    out["arena"] = carpeta
    for clave in ("burbuja", "gota"):
        b = (tema.get("ola") or {}).get(clave)
        if not b: continue
        import blenderkit as BK
        if not BK.ruta_blend(b["carpeta"]): BK.bajar(b["id"], b["carpeta"]); log(f"    {clave} {b['nombre']} (BlenderKit)")
        out[clave] = BK.ruta_blend(b["carpeta"])
    for k, cfg in ((tema.get("fondo") or {}).get("modelos") or {}).items():
        import blenderkit as BK
        if not BK.ruta_blend(cfg["carpeta"]): BK.bajar(cfg["id"], cfg["carpeta"]); log(f"    fondo {cfg['nombre']} (BlenderKit)")
        out[k] = BK.ruta_blend(cfg["carpeta"])
    for k, cfg in tema.get("decorado", {}).items():
        r = ruta_decorado(cfg)
        if not r:
            try:
                if cfg["fuente"] == "polyhaven":
                    import modelos_3d as M3
                    r = M3.descargar_polyhaven(cfg["id"], "2k")
                else:
                    import blenderkit as BK
                    r = BK.bajar(cfg["id"], cfg["carpeta"])
                log(f"    decorado {k}: {os.path.relpath(r, CP.DESCARGAS)}")
            except Exception as e:
                log(f"    aviso: decorado {k} sin descargar ({e})"); continue
        out[k] = r
    return out

# ================================================================ productos: foto -> ficha (Gemini) -> silueta y recortes
SISTEMA_PRODUCTO = """Eres modelador 3D de packaging de cosmetica. Recibes la foto de UN producto (si salen varios, describe
solo el principal: el mas grande y centrado). Devuelves la ficha con la que un generador en Blender lo reconstruye en 3D y
con la que se escribe un anuncio sin inventar nada.
CAJAS: [ymin, xmin, ymax, xmax] en milesimas de la imagen (0-1000, y hacia abajo). 'caja' = el producto entero, sin
sombra ni reflejo; 'tapa.caja' = la tapa, el gotero, la bomba o el atomizador; 'cuerpo.caja' = el envase sin la tapa;
'etiqueta.caja' = la zona impresa del frente (logo y textos), [0, 0, 0, 0] si no hay. Ajustalas al borde del objeto.
ENVASE: el tipo del vocabulario. Un tubo de crema es 'tubo' (si esta de pie sobre su tapa, la tapa sale abajo). forma
del cuerpo: redondo (seccion circular), ovalado o rectangular; 'fondo' = profundidad / ancho (1 en los redondos; 0.3-0.7
en frascos planos, tubos y polveras).
MATERIAL y COLOR (hex) de la tapa y del cuerpo tal como se ven. Si el cuerpo es transparente: liquido_color (vacio si no
se ve liquido) y liquido_nivel (0-1 del alto del cuerpo).
PERFIL: 16 numeros 0-1 = ancho de la silueta (tapa incluida) respecto a su ancho maximo, de ABAJO a ARRIBA y a alturas
iguales: hombros, cuello y tapa (un gotero: cuerpo ancho, cuello estrecho, collar y bulbo redondeado). Sin la boquilla
lateral de una bomba (solo el cuerpo y el cabezal).
alto_mm: alto real aproximado del producto entero (un serum de 30 ml con gotero ~ 95 mm; un labial ~ 80; una crema en
tubo ~ 150; un perfume de 50 ml ~ 110).
vista: frente (la etiqueta se lee de frente), tres_cuartos o lado.
TEXTOS: 'textos_envase' copia LITERAL lo impreso (nombre, linea, claims, contenido). 'beneficios': SOLO lo que dice el
envase o se deduce sin duda del nombre (p. ej. 'hidratante', 'protector solar FPS 30'), en espanol y de 1-4 palabras cada
uno; nada inventado. 'nombre': el nombre comercial tal como se lee; 'marca': la impresa; 'linea': la linea o coleccion."""

def esquema_producto():
    S, N = {"type": "STRING"}, {"type": "NUMBER"}
    caja = {"type": "ARRAY", "items": {"type": "INTEGER"}}
    E = lambda vals: {"type": "STRING", "enum": list(vals)}
    return {"type": "OBJECT", "properties": {
        "nombre": S, "marca": S, "linea": S, "categoria": E(CP.CATEGORIAS_PRODUCTO), "envase": E(CP.ENVASES),
        "vista": E(["frente", "tres_cuartos", "lado"]), "caja": caja, "alto_mm": N,
        "tapa": {"type": "OBJECT", "properties": {
            "caja": caja, "tipo": E(["gotero", "bomba", "rosca", "tapon", "plana", "aplicador", "atomizador", "ninguna"]),
            "color": S, "material": E(CP.MATERIALES_ENVASE)}, "required": ["caja", "tipo", "color", "material"]},
        "cuerpo": {"type": "OBJECT", "properties": {
            "caja": caja, "forma": E(CP.FORMAS_CUERPO), "fondo": N, "color": S, "material": E(CP.MATERIALES_ENVASE),
            "liquido_color": S, "liquido_nivel": N}, "required": ["caja", "forma", "fondo", "color", "material", "liquido_color", "liquido_nivel"]},
        "etiqueta": {"type": "OBJECT", "properties": {"caja": caja, "texto": S}, "required": ["caja", "texto"]},
        "perfil": {"type": "ARRAY", "items": N}, "textos_envase": S, "beneficios": {"type": "ARRAY", "items": S}},
        "required": ["nombre", "marca", "linea", "categoria", "envase", "vista", "caja", "alto_mm", "tapa", "cuerpo", "etiqueta",
                     "perfil", "textos_envase", "beneficios"]}

def _hex_ok(c, defecto="#FFFFFF"):
    c = str(c or "").strip()
    return c.upper() if re.fullmatch(r"#[0-9A-Fa-f]{6}", c) else defecto

def _caja(c, defecto=(0, 0, 1000, 1000)):
    """[ymin, xmin, ymax, xmax] (0-1000) limpia; None si esta vacia."""
    try: y0, x0, y1, x1 = [max(0, min(1000, int(v))) for v in list(c)[:4]]
    except (TypeError, ValueError): return list(defecto) if defecto else None
    if y1 - y0 < 5 or x1 - x0 < 5: return list(defecto) if defecto else None
    return [y0, x0, y1, x1]

def validar_producto(b):
    """Ficha de Gemini -> ficha limpia (valores en rango, cajas dentro de la del producto)."""
    av = []
    f = dict(nombre=re.sub(r"\s+", " ", str(b.get("nombre") or "producto")).strip()[:60], marca=str(b.get("marca") or "").strip()[:40],
             linea=str(b.get("linea") or "").strip()[:40],
             categoria=b.get("categoria") if b.get("categoria") in CP.CATEGORIAS_PRODUCTO else "cuidado_piel",
             envase=b.get("envase") if b.get("envase") in CP.ENVASES else "botella",
             vista=b.get("vista") if b.get("vista") in ("frente", "tres_cuartos", "lado") else "frente",
             textos_envase=str(b.get("textos_envase") or "")[:600],
             beneficios=[re.sub(r"\s+", " ", str(x)).strip()[:40] for x in (b.get("beneficios") or []) if str(x).strip()][:6])
    f["caja"] = _caja(b.get("caja"))
    try: f["alto_mm"] = max(20.0, min(300.0, float(b.get("alto_mm") or 100)))
    except (TypeError, ValueError): f["alto_mm"] = 100.0; av.append("alto_mm no valido: 100")
    t = b.get("tapa") or {}; c = b.get("cuerpo") or {}
    f["tapa"] = dict(caja=_caja(t.get("caja"), None), tipo=t.get("tipo") or "ninguna", color=_hex_ok(t.get("color"), "#FFFFFF"),
                     material=t.get("material") if t.get("material") in CP.MATERIALES_ENVASE else "plastico_brillante")
    if f["tapa"]["tipo"] == "ninguna": f["tapa"]["caja"] = None
    try: fondo = max(0.15, min(1.0, float(c.get("fondo") or 1)))
    except (TypeError, ValueError): fondo = 1.0
    try: nivel = max(0.0, min(1.0, float(c.get("liquido_nivel") or 0)))
    except (TypeError, ValueError): nivel = 0.0
    forma = c.get("forma") if c.get("forma") in CP.FORMAS_CUERPO else "redondo"
    f["cuerpo"] = dict(caja=_caja(c.get("caja"), f["caja"]), forma=forma, fondo=1.0 if forma == "redondo" else fondo,
                       color=_hex_ok(c.get("color"), "#FFFFFF"),
                       material=c.get("material") if c.get("material") in CP.MATERIALES_ENVASE else "plastico_brillante",
                       liquido_color=_hex_ok(c.get("liquido_color"), "") if str(c.get("liquido_color") or "").strip() else "",
                       liquido_nivel=nivel)
    e = b.get("etiqueta") or {}
    f["etiqueta"] = dict(caja=_caja(e.get("caja"), None), texto=str(e.get("texto") or "")[:300])
    per = [float(x) for x in (b.get("perfil") or []) if isinstance(x, (int, float))]
    if len(per) < 4: per = [1.0] * 16; av.append("perfil vacio: cilindro")
    f["perfil"] = [max(0.02, min(1.0, x)) for x in per[:24]]
    return f, av

def _px(caja, w, h):
    y0, x0, y1, x1 = caja
    return (round(x0 * w / 1000), round(y0 * h / 1000), round(x1 * w / 1000), round(y1 * h / 1000))

def mascara_fondo(img, tolerancia=34):
    """Mascara del objeto (array bool) si el fondo es liso (catalogo, estudio): relleno por inundacion desde el borde.
    None si el fondo tiene textura (foto en escena): entonces la silueta sale del perfil de Gemini."""
    import numpy as np
    from PIL import ImageDraw, ImageFilter
    im = img.convert("RGB"); a = np.asarray(im).astype(np.int16)
    borde = np.concatenate([a[0], a[-1], a[:, 0], a[:, -1]])
    if borde.std(axis=0).mean() > 20: return None
    marca = (3, 251, 7)
    im2 = im.copy(); w, h = im2.size; paso = max(8, min(w, h) // 40); med = np.median(borde, axis=0)
    for x in range(0, w, paso):
        for y in (0, h - 1):
            if np.abs(a[y, x] - med).max() < tolerancia: ImageDraw.floodfill(im2, (x, y), marca, thresh=tolerancia)
    for y in range(0, h, paso):
        for x in (0, w - 1):
            if np.abs(a[y, x] - med).max() < tolerancia: ImageDraw.floodfill(im2, (x, y), marca, thresh=tolerancia)
    fondo = (np.asarray(im2) == np.array(marca)).all(axis=2)
    from PIL import Image
    m = Image.fromarray((~fondo).astype(np.uint8) * 255).filter(ImageFilter.MinFilter(3)).filter(ImageFilter.MaxFilter(3))
    return np.asarray(m) > 127

def silueta(mascara, caja_px, n=96):
    """Media anchura simetrica de la silueta (respecto al alto de la caja) en n alturas de abajo arriba, y el eje (fraccion
    del ancho de la caja). Simetrica = el lado mas corto (asi la boquilla lateral de una bomba no ensancha el giro)."""
    import numpy as np
    x0, y0, x1, y1 = caja_px; H = max(1, y1 - y0); W = max(1, x1 - x0)
    sub = mascara[y0:y1, x0:x1]
    filas = []
    for i in range(sub.shape[0]):
        xs = np.flatnonzero(sub[i])
        filas.append((xs[0], xs[-1]) if len(xs) else None)
    centros = [(a + b) / 2 for f in filas if f for a, b in [f]]
    if len(centros) < 5: return None
    eje = float(np.median(centros))
    mitad = []
    for k in range(n):
        y = int((1 - (k + 0.5) / n) * (len(filas) - 1))      # de abajo arriba
        f = filas[y]
        mitad.append(0.0 if not f else max(0.0, min(eje - f[0], f[1] - eje)) / H)
    m = np.array(mitad); suave = m.copy()
    for k in range(1, n - 1): suave[k] = np.median(m[k - 1:k + 2])
    return dict(mitad=[round(float(x), 5) for x in suave], eje=round(eje / W, 4))

def z_rel(caja, prod):
    """[ymin, xmin, ymax, xmax] de una parte -> (t0, t1): alturas relativas (0 abajo, 1 arriba) en la caja del producto."""
    h = max(1, prod[2] - prod[0])
    return max(0.0, (prod[2] - caja[2]) / h), min(1.0, (prod[2] - caja[0]) / h)

def _filas_de(t0, t1, n):
    return [k for k in range(n) if t0 <= (k + 0.5) / n <= t1]

def silueta_perfil(ficha, w, h, n=96):
    """Silueta del perfil de Gemini (16 anchos relativos de abajo arriba), con el ancho de cada parte sacado de su caja
    (las cajas son mas fiables que el perfil; el perfil da la forma: hombros, cuello, bulbo)."""
    cp = _px(ficha["caja"], w, h); Hpx = max(1, cp[3] - cp[1]); Wpx = max(1, cp[2] - cp[0])
    per = ficha["perfil"]; m = len(per); base = []
    for k in range(n):
        t = (k + 0.5) / n * (m - 1); i = min(m - 2, int(t)); f = t - i
        base.append((per[i] * (1 - f) + per[i + 1] * f) * Wpx / 2 / Hpx)
    out = list(base)
    for clave in ("tapa", "cuerpo"):
        cj = (ficha.get(clave) or {}).get("caja")
        if not cj: continue
        idx = _filas_de(*z_rel(cj, ficha["caja"]), n)
        if not idx: continue
        mx = max(base[k] for k in idx) or 1e-6; ancho = (cj[3] - cj[1]) * w / 1000 / Hpx / 2
        for k in idx: out[k] = base[k] / mx * ancho
    cj = ficha["cuerpo"]["caja"]; c = ficha["caja"]
    eje = ((cj[1] + cj[3]) / 2 - c[1]) / max(1, c[3] - c[1])
    return [round(x, 5) for x in out], round(eje, 4)

CONTORNO_SISTEMA = ("Eres un segmentador preciso. Devuelve el CONTORNO EXTERIOR del producto principal de la foto (envase con "
                    "su tapa, gotero o bomba incluidos), sin sombra ni reflejo, como un poligono cerrado de 80-200 puntos [y, x] "
                    "en milesimas de la imagen (0-1000), en orden a lo largo del borde, siguiendo exactamente el borde visible "
                    "(hombros, cuello, tapa).")

def contorno_gemini(op, ruta, w, h):
    """Mascara del producto desde el contorno poligonal de Gemini Flash (fotos con fondo de escena). None si falla."""
    import numpy as np, ia_vertex as IA
    from PIL import Image, ImageDraw
    esq = {"type": "OBJECT", "properties": {"contorno": {"type": "ARRAY", "items": {"type": "ARRAY", "items": {"type": "INTEGER"}}}},
           "required": ["contorno"]}
    try:
        r, _ = IA.llamar(op, [IA.imagen(ruta), {"text": "Contorno del producto principal."}], CONTORNO_SISTEMA, esq, 0.0, modelo=IA.MODELO_RAPIDO)
    except IA.ErrorIA: return None
    pts = [(p[1] * w / 1000, p[0] * h / 1000) for p in (r.get("contorno") or []) if isinstance(p, list) and len(p) >= 2]
    if len(pts) < 12: return None
    m = Image.new("L", (w, h), 0); ImageDraw.Draw(m).polygon(pts, fill=255)
    return np.asarray(m) > 127

def silueta_final(ficha, masc, w, h, n=96):
    """Silueta con la que se modela: la de la mascara (fondo liso o contorno de Gemini) en las partes cuyo ancho cuadra
    con su caja (+-15 %), y el perfil ajustado a la caja en las demas. Devuelve dict(mitad, eje, fuentes)."""
    per, eje_p = silueta_perfil(ficha, w, h, n)
    sm = silueta(masc, _px(ficha["caja"], w, h), n) if masc is not None else None
    partes = [(k, ficha[k]["caja"]) for k in ("tapa", "cuerpo") if (ficha.get(k) or {}).get("caja")]
    if sm is None: return dict(mitad=per, eje=eje_p, fuentes={k: "perfil" for k, _ in partes})
    out = list(sm["mitad"]); fuentes = {}
    for k, cj in partes:
        idx = _filas_de(*z_rel(cj, ficha["caja"]), n)
        if not idx: continue
        r = max(sm["mitad"][i] for i in idx) / (max(per[i] for i in idx) or 1e-6)
        if 0.85 <= r <= 1.15: fuentes[k] = "mascara"
        else:
            fuentes[k] = f"perfil (la mascara da {r:.2f} veces su caja)"
            for i in idx: out[i] = per[i]
    return dict(mitad=out, eje=sm["eje"], fuentes=fuentes)

def alfa_modelo(sil, tam, encoge=0.95):
    """Alfa (L) del tamano del recorte del producto: dentro de la silueta modelada (algo encogida), para que la foto
    proyectada nunca lleve fondo a los bordes del modelo."""
    import numpy as np
    from PIL import Image
    Wc, Hc = tam; m = sil["mitad"]; n = len(m); a = np.zeros((Hc, Wc), np.uint8)
    xs = np.arange(Wc) + 0.5; cx = sil["eje"] * Wc
    for y in range(Hc):
        t = 1 - (y + 0.5) / Hc; x = t * n - 0.5; i = max(0, min(n - 2, int(x))); f = max(0.0, min(1.0, x - i))
        mitad = (m[i] * (1 - f) + m[i + 1] * f) * Hc * encoge - 1.0
        a[y, np.abs(xs - cx) <= mitad] = 255
    return Image.fromarray(a)

def recortes(img, ficha, mascara, carpeta):
    """producto.png: el producto recortado (alfa = silueta modelada y, si la hay, la mascara) que se proyecta de frente
    sobre el modelo; impresion.png: solo lo impreso de la etiqueta (alfa por contraste con el color de fondo de la
    etiqueta), para envases transparentes; vista.png: la foto con las cajas y la silueta (para revisar el analisis)."""
    import numpy as np
    from PIL import Image, ImageChops, ImageDraw, ImageFilter
    w, h = img.size; rgb = img.convert("RGB")
    cp = _px(ficha["caja"], w, h); tam = (cp[2] - cp[0], cp[3] - cp[1])
    alfa = alfa_modelo(ficha["silueta"], tam)
    if mascara is not None:
        alfa = ImageChops.multiply(alfa, Image.fromarray((mascara * 255).astype(np.uint8)).crop(cp).filter(ImageFilter.MinFilter(5)))
    prod = rgb.crop(cp); prod.putalpha(alfa.filter(ImageFilter.GaussianBlur(1.2)))
    prod.save(os.path.join(carpeta, "producto.png"))
    out = {"producto": "producto.png"}
    et = ficha["etiqueta"]["caja"]
    if et and ficha["cuerpo"]["material"] in ("vidrio", "acrilico", "vidrio_esmerilado"):
        ep = _px(et, w, h); zona = np.asarray(rgb.crop(ep)).astype(np.float32)
        med = np.median(zona.reshape(-1, 3), axis=0)
        a = np.clip((np.abs(zona - med).max(axis=2) - 22) / 38, 0, 1)
        lienzo = np.zeros((tam[1], tam[0]), np.float32)                  # en el marco de producto.png
        ox, oy = ep[0] - cp[0], ep[1] - cp[1]
        ys, xs = slice(max(0, oy), max(0, oy) + a.shape[0]), slice(max(0, ox), max(0, ox) + a.shape[1])
        lienzo[ys, xs] = a[:lienzo[ys, xs].shape[0], :lienzo[ys, xs].shape[1]]
        imp = rgb.crop(cp)
        ai = Image.fromarray((lienzo * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(0.6))
        imp.putalpha(ImageChops.multiply(ai, alfa)); imp.save(os.path.join(carpeta, "impresion.png")); out["impresion"] = "impresion.png"
    v = rgb.copy(); d = ImageDraw.Draw(v); g = max(2, w // 300)
    for c, col in ((ficha["caja"], "#FF2D8A"), (ficha["tapa"]["caja"], "#FFB000"), (ficha["cuerpo"]["caja"], "#00B8FF"), (et, "#22CC66")):
        if c: d.rectangle(_px(c, w, h), outline=col, width=g)
    borde = alfa.filter(ImageFilter.FIND_EDGES).point(lambda x: 255 if x > 40 else 0)
    v.paste((60, 255, 60), (cp[0], cp[1]), borde)
    v.thumbnail((900, 900)); v.save(os.path.join(carpeta, "vista.png")); out["vista"] = "vista.png"
    return out

def analizar_foto(op, foto, log=_log, forzar=False):
    """Una foto -> carpeta de la biblioteca (productos/<id>/) con producto.json y recortes. Si la foto ya se analizo
    (mismo contenido), se reutiliza sin llamar a Gemini. Devuelve (ficha, carpeta)."""
    import ia_vertex as IA
    from PIL import Image, ImageOps
    datos = open(foto, "rb").read(); huella = hashlib.sha1(datos).hexdigest()[:10]
    for pj in glob.glob(os.path.join(PRODUCTOS, "*", "producto.json")):
        f = leer(pj)
        if f.get("huella") == huella and not forzar: return f, os.path.dirname(pj)
    img = ImageOps.exif_transpose(Image.open(foto)); img.load()
    if max(img.size) > 2000: img.thumbnail((2000, 2000), Image.LANCZOS)
    tmp = os.path.join(PRODUCTOS, f"_tmp_{huella}.png"); os.makedirs(PRODUCTOS, exist_ok=True); img.convert("RGB").save(tmp)
    log(f"    Gemini analiza {os.path.basename(foto)}…")
    try:
        bruto, meta = IA.llamar(op, [{"text": "Ficha 3D de este producto. VOCABULARIO: envase " + "; ".join(f"{k}: {v}" for k, v in CP.ENVASES.items())},
                                     IA.imagen(tmp)], SISTEMA_PRODUCTO, esquema_producto(), 0.2)
        ficha, av = validar_producto(bruto)
        w, h = img.size
        masc = mascara_fondo(img); fuente = "fondo liso"
        if masc is None: masc = contorno_gemini(op, tmp, w, h); fuente = "contorno de Gemini"
    finally:
        if os.path.exists(tmp): os.remove(tmp)
    pid = CP.slug(ficha["nombre"], 28) or "producto"
    carpeta = os.path.join(PRODUCTOS, f"{pid}-{huella[:6]}"); os.makedirs(carpeta, exist_ok=True)
    ext = os.path.splitext(foto)[1].lower() or ".jpg"; shutil.copy2(foto, os.path.join(carpeta, "foto" + ext))
    sil = silueta_final(ficha, masc, w, h)
    fuentes = ", ".join(f"{k}: {v}" for k, v in sil["fuentes"].items())
    ficha.update(id=pid, huella=huella, foto="foto" + ext, tamano_foto=[w, h], silueta=sil,
                 fuente_silueta=(fuente + "; " + fuentes) if masc is not None else "perfil de Gemini")
    ficha.update(recortes=recortes(img, ficha, masc, carpeta), avisos=av, analisis=dict(meta, fecha=time.strftime("%Y-%m-%d %H:%M")))
    escribir(os.path.join(carpeta, "producto.json"), ficha)
    return ficha, carpeta

def fotos_de(ruta):
    if os.path.isfile(ruta): return [ruta]
    return sorted(f for f in glob.glob(os.path.join(ruta, "*")) if f.lower().endswith((".jpg", ".jpeg", ".png", ".webp")))

def productos_proyecto(op, fotos, log=_log, forzar=False):
    """Todas las fotos -> lista de productos del proyecto (ids unicos) con la ruta de su carpeta en la biblioteca. El id
    es el nombre del archivo de la foto (los envases a veces solo dicen la marca); si la carpeta tiene nombres.json
    ({nombre_de_archivo: {nombre, descripcion}}), de ahi salen el nombre comercial y la descripcion."""
    lista, ids = [], set()
    dirf = fotos if os.path.isdir(fotos) else os.path.dirname(fotos)
    nombres = leer(os.path.join(dirf, "nombres.json")) if os.path.exists(os.path.join(dirf, "nombres.json")) else {}
    for foto in fotos_de(fotos):
        f, carpeta = analizar_foto(op, foto, log, forzar)
        tallo = os.path.splitext(os.path.basename(foto))[0]
        extra = nombres.get(tallo) or {}
        f = dict(f, id=CP.slug(tallo, 40) or f["id"], nombre=extra.get("nombre") or f["nombre"])
        if extra.get("descripcion"): f["textos_envase"] = (f.get("textos_envase") or "") + " | " + extra["descripcion"]
        pid = f["id"]; n = 2
        while pid in ids: pid = f"{f['id']}_{n}"; n += 1
        ids.add(pid)
        lista.append(dict(id=pid, carpeta=os.path.relpath(carpeta, COMIC), nombre=f["nombre"], marca=f["marca"], linea=f["linea"],
                          categoria=f["categoria"], envase=f["envase"], beneficios=f["beneficios"], alto_mm=f["alto_mm"],
                          textos_envase=f["textos_envase"], silueta=f["fuente_silueta"], foto=os.path.abspath(foto)))
        log(f"    {pid}: {f['nombre']} ({f['marca']}) — {f['envase']}, {f['cuerpo']['material']}, {f['alto_mm']:.0f} mm, "
            f"silueta por {f['fuente_silueta']}; beneficios: {', '.join(f['beneficios']) or '-'}")
    return lista

# ================================================================ guion del anuncio
SISTEMA_GUION = """Eres director creativo de anuncios cortos de belleza para Reels, TikTok y estados de WhatsApp. El video NO
tiene voz: lo cuentan la imagen, la musica y textos breves en pantalla (el 85 % de la gente lo ve sin sonido). Un
generador en Blender rueda un bodegon 3D realista con los productos (modelados desde sus fotos) en el AMBIENTE del tema.
Tu escribes el guion JSON: escenas con plano, movimiento de camara, efectos y el texto de pantalla.

ESTRUCTURA (la duracion objetivo la fija DURACION; 5-7 escenas de 1,8-3,5 s):
1. gancho (1,5-2,5 s): para el pulgar. Texto de 2-5 palabras: una pregunta o una promesa concreta para la clienta
   ('¿Piel sedienta?', 'Tu glow de verano'). Plano macro o detalle con movimiento; si el producto se presenta aqui,
   efecto 'posar'.
2. producto: el protagonista entero y su nombre (titular = nombre corto del producto tal como se lee en su envase).
3-5. beneficio / textura / rutina: UN beneficio por escena, solo de los BENEFICIOS o TEXTOS DEL ENVASE de cada producto o
   de la DESCRIPCION DEL USUARIO. Nada inventado: ni ingredientes, ni porcentajes, ni resultados que no esten ahi.
   Cosmetica, no medicina: nada de 'cura', 'trata', 'elimina' ni promesas de resultados medicos.
   Con varios productos, una escena 'rutina' con el set (objetivo 'set') y el orden de uso si lo dice el envase.
6. cierre (2,5-3,5 s): plano general o medio, movimiento lento; titular vacio (encima va la cartela de la FIRMA) y
   en 'cta' una llamada a la accion de 2-5 palabras que invite a pedirlo ('Pidelo hoy', 'Escribenos y te lo llevamos').

TEXTO DE PANTALLA: espanol de Colombia, tuteando, calido y elegante; titular de 2-5 palabras; 'apoyo' opcional de 3-8
palabras (o vacio); 'clave' = 1-2 palabras del titular que van en color. 'posicion': arriba, centro o abajo, en la zona
que no tapa al objetivo del plano (en un plano de detalle de un frasco alto: arriba o abajo; el centro solo en el gancho o
en planos de agua). No repitas la misma posicion mas de 2 escenas seguidas. Sin emojis ni hashtags.
PRODUCTOS PEQUENOS (labiales, delineadores, rimel): para que se vean GRANDES en el reel usa sobre todo macro, detalle y
medio sobre un producto; el plano general solo en el cierre.
CAMARA: varia los planos (no el mismo dos escenas seguidas) y los movimientos; 'objetivo' = id de producto, 'set' (todo
el bodegon) o 'agua' (el agua y la arena delante del bodegon, para gotas y ondas). Movimientos lentos y elegantes.
EFECTOS (0-2 por escena; 'momento' 0-0.7 = fraccion de la escena): posar (el producto baja y se posa en el agua: solo en
la primera escena en que aparece), gota (una gota cae al agua junto al producto: serums, tonicos, aguas), ondas, destellos
(sol en el agua), girar (el producto gira despacio y ensena su etiqueta), ola (una ola de mar rompe contra los productos
con espuma: el momento mas espectacular del anuncio; UNA como mucho, en una escena de 2,5-3,5 s con plano medio o general
del set o del protagonista, momento 0.2-0.4). 'producto' = id del producto del efecto.
MUSICA: 'prompt' en INGLES para un generador de musica instrumental (ElevenLabs Music): genero, instrumentos, ambiente,
'bpm' (90-122) y estructura con los segundos de la duracion total (intro suave en el gancho, entrada del ritmo al
presentar el producto, cierre limpio al final; usa los segundos de TUS escenas), sin voces. Que encaje con el AMBIENTE del tema.
MODERACION EN REDES: nada de palabras que penalizan los algoritmos (muerte, sangre, matar...). Usa solo ids que existen."""

def esquema_guion(ids):
    S, N, I = {"type": "STRING"}, {"type": "NUMBER"}, {"type": "INTEGER"}
    E = lambda vals: {"type": "STRING", "enum": list(vals)}
    obj = E(list(ids) + ["set", "agua"])
    efecto = {"type": "OBJECT", "properties": {"tipo": E(CP.EFECTOS_ANUNCIO), "producto": E(ids), "momento": N},
              "required": ["tipo", "producto", "momento"]}
    escena = {"type": "OBJECT", "properties": {
        "id": I, "proposito": E(CP.PROPOSITOS_ANUNCIO), "duracion": N, "plano": E(CP.PLANOS_ANUNCIO),
        "movimiento": E(CP.MOVIMIENTOS_ANUNCIO), "objetivo": obj, "titular": S, "apoyo": S,
        "clave": {"type": "ARRAY", "items": S}, "posicion": E(CP.POSICIONES_TEXTO),
        "efectos": {"type": "ARRAY", "items": efecto}, "descripcion": S},
        "required": ["id", "proposito", "duracion", "plano", "movimiento", "objetivo", "titular", "apoyo", "clave", "posicion", "efectos", "descripcion"],
        "propertyOrdering": ["id", "proposito", "duracion", "plano", "movimiento", "objetivo", "titular", "apoyo", "clave", "posicion", "efectos", "descripcion"]}
    return {"type": "OBJECT", "properties": {
        "titulo": S, "protagonista": E(ids), "productos": {"type": "ARRAY", "items": E(ids)}, "escenas": {"type": "ARRAY", "items": escena},
        "cierre": {"type": "OBJECT", "properties": {"cta": S}, "required": ["cta"]},
        "musica": {"type": "OBJECT", "properties": {"prompt": S, "bpm": I, "ambiente": S}, "required": ["prompt", "bpm", "ambiente"]}},
        "required": ["titulo", "protagonista", "productos", "escenas", "cierre", "musica"],
        "propertyOrdering": ["titulo", "protagonista", "productos", "escenas", "cierre", "musica"]}

def _palabras(t, n): return " ".join(re.sub(r"\s+", " ", str(t or "")).strip().split()[:n])

def validar_guion(g, productos, params):
    """Guion de Gemini -> guion limpio: ids existentes, 5-8 escenas, gancho primero y cierre al final, duraciones
    escaladas a la duracion objetivo, textos cortos, efectos validos (posar solo la primera vez que sale el producto)."""
    av = []; ids = [p["id"] for p in productos]
    prot = g.get("protagonista") if g.get("protagonista") in ids else ids[0]
    usados = [i for i in dict.fromkeys([prot] + list(g.get("productos") or [])) if i in ids]
    escenas = []
    for k, e in enumerate((g.get("escenas") or [])[:8]):
        prop = e.get("proposito") if e.get("proposito") in CP.PROPOSITOS_ANUNCIO else "beneficio"
        obj = e.get("objetivo") if e.get("objetivo") in ids + ["set", "agua"] else prot
        if obj in ids and obj not in usados: usados.append(obj)
        try: dur = max(1.2, min(5.0, float(e.get("duracion") or 2.5)))
        except (TypeError, ValueError): dur = 2.5
        tit = _palabras(e.get("titular"), 6); apoyo = _palabras(e.get("apoyo"), 9)
        pal = {w.lower().strip("¿?¡!.,") for w in tit.split()}
        clave = [c for c in (e.get("clave") or []) if str(c).lower().strip("¿?¡!.,") in pal][:2]
        efs = []
        for ef in (e.get("efectos") or [])[:2]:
            if ef.get("tipo") not in CP.EFECTOS_ANUNCIO: continue
            pid = ef.get("producto") if ef.get("producto") in ids else (obj if obj in ids else prot)
            try: m = max(0.0, min(0.7, float(ef.get("momento") or 0.2)))
            except (TypeError, ValueError): m = 0.2
            efs.append(dict(tipo=ef["tipo"], producto=pid, momento=round(m, 2)))
        escenas.append(dict(id=k + 1, proposito=prop, duracion=dur, plano=e.get("plano") if e.get("plano") in CP.PLANOS_ANUNCIO else "medio",
                            movimiento=e.get("movimiento") if e.get("movimiento") in CP.MOVIMIENTOS_ANUNCIO else "acercar",
                            objetivo=obj, titular=tit, apoyo=apoyo, clave=clave,
                            posicion=e.get("posicion") if e.get("posicion") in CP.POSICIONES_TEXTO else "arriba",
                            efectos=efs, descripcion=str(e.get("descripcion") or "")[:300]))
    if len(escenas) < 3: raise ValueError("el guion tiene menos de 3 escenas")
    if escenas[0]["proposito"] != "gancho": av.append("la primera escena pasa a ser el gancho"); escenas[0]["proposito"] = "gancho"
    if escenas[-1]["proposito"] != "cierre":
        av.append("la ultima escena pasa a ser el cierre"); escenas[-1]["proposito"] = "cierre"
    escenas[-1]["titular"] = ""; escenas[-1]["apoyo"] = ""; escenas[-1]["clave"] = []
    modo_textos = params.get("textos", "todos")          # gancho: solo el texto de la primera escena; ninguno: ninguno
    for k, e in enumerate(escenas):
        if modo_textos == "ninguno" or (modo_textos == "gancho" and k > 0):
            e["titular"] = ""; e["apoyo"] = ""; e["clave"] = []
    escenas[-1]["duracion"] = max(2.6, escenas[-1]["duracion"])
    olas = [(e, ef) for e in escenas for ef in e["efectos"] if ef["tipo"] == "ola"]
    for e, ef in olas[1:]:          # una sola ola por anuncio (la simulacion de fluidos es cara)
        e["efectos"].remove(ef); av.append(f"escena {e['id']}: segunda 'ola' quitada (una por anuncio)")
    for e, ef in olas[:1]:
        if e["plano"] in ("macro", "cenital"): e["plano"] = "medio"; av.append(f"escena {e['id']}: la ola pide plano medio")
        e["duracion"] = max(e["duracion"], 2.6)
    vistos = set()                  # 'posar' solo la primera vez que sale el producto (si no, salta al cortar)
    for e in escenas:
        for ef in list(e["efectos"]):
            if ef["tipo"] == "posar" and ef["producto"] in vistos:
                e["efectos"].remove(ef); av.append(f"escena {e['id']}: 'posar' de {ef['producto']} que ya salio: quitado")
        if e["objetivo"] == "set" or e["plano"] in ("general", "cenital"): vistos |= set(usados)
        elif e["objetivo"] in ids: vistos.add(e["objetivo"])          # un plano del agua no ensena los productos
    objetivo = float(params.get("duracion") or 18.0)
    total = sum(e["duracion"] for e in escenas)
    if abs(total - objetivo) > 1.0:
        k = objetivo / total
        for e in escenas: e["duracion"] = round(max(1.2, e["duracion"] * k), 2)
        av.append(f"duraciones escaladas de {total:.1f} a {sum(e['duracion'] for e in escenas):.1f} s")
    m = g.get("musica") or {}
    try: bpm = int(max(80, min(128, int(m.get("bpm") or 104))))
    except (TypeError, ValueError): bpm = 104
    out = dict(estilo="anuncio", tema=params.get("tema") or "playa", titulo=_palabras(g.get("titulo"), 12) or "Anuncio",
               protagonista=prot, productos=usados, escenas=escenas,
               cierre=dict(cta=_palabras((g.get("cierre") or {}).get("cta"), 6) or "Pídelo hoy"),
               musica=dict(prompt=str(m.get("prompt") or "")[:900], bpm=bpm, ambiente=str(m.get("ambiente") or "")[:120]))
    malas = [w for w in CP.RAICES_PENALIZADAS_REDES if any(w in CP._ascii(" ".join([e["titular"], e["apoyo"]]).lower()) for e in escenas)]
    if malas: av.append(f"palabras penalizadas en redes: {', '.join(malas)}")
    return out, av

def texto_productos(productos):
    filas = []
    for p in productos:
        filas.append(f"- {p['id']}: «{p['nombre']}» ({p['marca']}{', linea ' + p['linea'] if p.get('linea') else ''}), {p['categoria']}, "
                     f"envase {p['envase']} de {p['alto_mm']:.0f} mm. BENEFICIOS: {', '.join(p['beneficios']) or 'ninguno impreso'}. "
                     f"TEXTOS DEL ENVASE: {p['textos_envase'][:300]!r}")
    return "\n".join(filas)

def escribir_guion(op, descripcion, productos, params, log=_log):
    import ia_vertex as IA
    tema = CP.tema_anuncio(params)
    texto = (f"DESCRIPCION DEL USUARIO: {descripcion}\n\nPRODUCTOS (ids):\n{texto_productos(productos)}\n\n"
             f"AMBIENTE DEL TEMA '{params.get('tema') or 'playa'}': {tema['desc']}. {tema['guia']}\n"
             f"MUSICA DEL TEMA (base): {tema['musica']}\n"
             f"DURACION: {params.get('duracion', 18):.0f} s en total (con el cierre).\nFIRMA de la cartela final: {params.get('firma')} "
             f"({params.get('web_marca')}).\nVOCABULARIO: planos {CP.PLANOS_ANUNCIO}; movimientos {CP.MOVIMIENTOS_ANUNCIO}; "
             f"efectos {CP.EFECTOS_ANUNCIO}; propositos {CP.PROPOSITOS_ANUNCIO}")
    ids = [p["id"] for p in productos]
    log(f"    {getattr(op, 'modelo', '')} escribe el anuncio…")
    bruto, meta = IA.llamar(op, [{"text": texto}], SISTEMA_GUION, esquema_guion(ids), 0.8)
    g, av = validar_guion(bruto, productos, params)
    return g, av, meta

def resumen_guion(g, log=_log):
    log(f"    «{g['titulo']}» — protagonista {g['protagonista']}; productos: {', '.join(g['productos'])}")
    for e in g["escenas"]:
        efs = ", ".join(f"{x['tipo']}@{x['momento']}" for x in e["efectos"])
        log(f"    E{e['id']} {e['duracion']:.1f} s [{e['proposito']}: {e['plano']}/{e['movimiento']} -> {e['objetivo']}] "
            f"«{e['titular']}»" + (f" + «{e['apoyo']}»" if e["apoyo"] else "") + (f" ({e['posicion']})" if e["titular"] else "") + (f"  {efs}" if efs else ""))
    log(f"    cierre: «{g['cierre']['cta']}»; musica {g['musica']['bpm']} bpm — {g['musica']['ambiente']}")

# ================================================================ musica y tiempos
def prompt_musica(g, params, duracion):
    tema = CP.tema_anuncio(params); m = g.get("musica") or {}
    base = m.get("prompt") or tema["musica"]
    return (f"{base.rstrip('.')}. Around {m.get('bpm', 104)} BPM. Exactly {duracion:.0f} seconds long: the last scene starts at "
            f"{duracion - 1 - g['escenas'][-1]['duracion']:.0f} s and the track ends cleanly at {duracion:.0f} s (no fade-in at the "
            f"start). Instrumental only, no vocals, no lyrics.")

def a_wav(origen, destino, rate=48000):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", origen, "-ac", "2", "-ar", str(rate), destino], check=True)
    return destino

def pulso(wav, bpm_guion=None):
    """Tempo y tiempos de los pulsos (s) de una pista: envolvente de ataques (flujo espectral) -> autocorrelacion en
    70-160 BPM (cerca del bpm del guion si es ambiguo) -> fase que mas ataques recoge."""
    import numpy as np
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", wav, "-ac", "1", "-ar", "22050", "-f", "f32le", "-"], capture_output=True, check=True)
    x = np.frombuffer(r.stdout, np.float32)
    if len(x) < 22050: return dict(bpm=float(bpm_guion or 100), pulsos=[], duracion=len(x) / 22050)
    hop, n = 512, 2048; sr = 22050
    marcos = np.lib.stride_tricks.sliding_window_view(x, n)[::hop] * np.hanning(n)
    esp = np.log1p(np.abs(np.fft.rfft(marcos, axis=1)) * 10)
    flujo = np.maximum(0, np.diff(esp, axis=0)).sum(axis=1); flujo = np.concatenate([[0], flujo])
    flujo = flujo - np.convolve(flujo, np.ones(16) / 16, mode="same"); flujo = np.maximum(flujo, 0)
    fr = sr / hop
    ac = np.correlate(flujo, flujo, mode="full")[len(flujo) - 1:]
    lags = np.arange(len(ac)); bpms = 60 * fr / np.maximum(lags, 1)
    ok = (bpms >= 70) & (bpms <= 160)
    peso = ac * ok
    if bpm_guion:     # preferencia suave por el tempo pedido (o su doble/mitad)
        cerca = np.exp(-0.5 * (np.minimum.reduce([np.abs(bpms - bpm_guion), np.abs(bpms - 2 * bpm_guion), np.abs(bpms - bpm_guion / 2)]) / 12) ** 2)
        peso = peso * (0.6 + 0.4 * cerca)
    lag = int(np.argmax(peso)); bpm = 60 * fr / max(1, lag); periodo = lag
    fases = [flujo[f::periodo].sum() for f in range(periodo)]
    f0 = int(np.argmax(fases))
    pulsos = [round((f0 + k * periodo) / fr, 3) for k in range(int((len(flujo) - f0) / periodo) + 1)]
    return dict(bpm=round(float(bpm), 1), pulsos=pulsos, duracion=round(len(x) / sr, 3))

def tiempos(g, params, musica=None):
    """tiempos.json del anuncio: cada escena con t0/t1 (s) e inicio/fin (fotogramas, como los del audio de voz). Con
    musica, los cortes caen en el pulso mas cercano (escenas de 1,2 s como minimo) y el cierre llega al final de la pista
    (como mucho 4 s mas que el guion)."""
    fps = int(params.get("fps", 24)); escenas = g["escenas"]
    lim = [0.0]
    for e in escenas: lim.append(lim[-1] + e["duracion"])
    fuente = "guion"
    if musica and musica.get("pulsos"):
        p = musica["pulsos"]; nuevos = [0.0]
        for i, t in enumerate(lim[1:-1], 1):
            cand = min(p, key=lambda b: abs(b - t))
            if cand - nuevos[-1] < 1.2: cand = next((b for b in p if b - nuevos[-1] >= 1.2), t)
            nuevos.append(round(cand, 3))
        fin = min(musica["duracion"], lim[-1] + 4.0)
        if fin - nuevos[-1] < 2.4: fin = nuevos[-1] + 2.6
        nuevos.append(round(fin, 3)); lim = nuevos; fuente = "musica"
    f = lambda t: int(round(t * fps)) + 1
    out = []
    for e, t0, t1 in zip(escenas, lim, lim[1:]):
        out.append(dict(id=e["id"], t0=round(t0, 3), t1=round(t1, 3), inicio=f(t0), fin=f(t1), lineas=[]))
    return dict(fuente=fuente, fps=fps, frame_inicio=1, frame_fin=out[-1]["fin"] - 1, duracion=round(lim[-1], 3),
                bpm=(musica or {}).get("bpm"), escenas=out)

def importar_musica(origen, carpeta, bpm=None, log=_log):
    """Pista de musica (archivo local o URL, p. ej. la de Higgsfield) -> carpeta/pista.wav (48 kHz) + pulso.
    Devuelve dict(archivo, origen, bpm, pulsos, duracion)."""
    os.makedirs(carpeta, exist_ok=True)
    if re.match(r"https?://", origen):
        ext = os.path.splitext(urllib.parse.urlparse(origen).path)[1] or ".mp3"
        bruto = os.path.join(carpeta, "original" + ext); _bajar(origen, bruto); log(f"    descargada {origen[:90]}")
    else:
        bruto = os.path.join(carpeta, "original" + os.path.splitext(origen)[1]); shutil.copy2(origen, bruto)
    wav = a_wav(bruto, os.path.join(carpeta, "pista.wav"))
    p = pulso(wav, bpm)
    log(f"    pista de {p['duracion']:.1f} s, {p['bpm']:.0f} BPM ({len(p['pulsos'])} pulsos)")
    return dict(archivo=os.path.basename(wav), origen=origen, **p)

# ================================================================ textos (Motion Canvas)
SEGURO = dict(arriba=0.11, abajo=0.17)       # fraccion del alto que tapan las interfaces de Reels/TikTok arriba y abajo

def motion_textos(g, t, params):
    """motion.json de los textos del anuncio (Motion Canvas, src/escenas/anuncio.tsx). Fotogramas 0-based (f + 1 de
    Blender); cada titular entra un poco despues del corte y se va antes del siguiente."""
    p = dict(params, calidad="final"); w, h, _ = CP.resolucion(p); fps = t["fps"]
    esc = {e["id"]: e for e in g["escenas"]}; textos = []
    for te in t["escenas"]:
        e = esc[te["id"]]
        if not e["titular"]: continue
        textos.append(dict(inicio=te["inicio"] - 1 + int(0.12 * fps), fin=te["fin"] - 1, titular=e["titular"], apoyo=e["apoyo"],
                           clave=e["clave"], posicion=e["posicion"], proposito=e["proposito"]))
    ult = t["escenas"][-1]
    cierre = dict(inicio=ult["inicio"] - 1 + int(0.3 * fps), fin=ult["fin"] - 1, cta=g["cierre"]["cta"],
                  firma=params.get("firma") or "", web=params.get("web_marca") or "", pie=params.get("pie_firma") or "")
    return dict(tipo="anuncio", ancho=w, alto=h, fps=fps, frames=t["frame_fin"], orientacion=params.get("orientacion", "vertical"),
                banda=dict(x=0, y=0, w=0, h=0), paleta=CP.PALETA_PANELES["arcilla"], icono_flujo="", tramos=[], paneles=[],
                anuncio=dict(textos=textos, cierre=cierre, colores=CP.tema_anuncio(params)["paleta"], seguro=SEGURO))

# ================================================================ montaje (ffmpeg)
def montaje(video, textos, musica, destino, t, log=_log):
    """Pelicula + textos (PNG con alfa, cuadro completo) + musica recortada a la pelicula con fundido final."""
    dur = t["frame_fin"] / t["fps"]
    ent = ["-i", video]
    fc = []
    if textos:
        ent += ["-framerate", str(t["fps"]), "-i", os.path.join(textos, "%06d.png")]
        fc.append("[1:v][0:v]scale2ref=flags=lanczos[t][b];[b][t]overlay=0:0:format=auto:shortest=1,format=yuv420p[v]")
    else:
        fc.append("[0:v]format=yuv420p[v]")
    mapa = ["-map", "[v]"]
    if musica:
        k = 2 if textos else 1; ent += ["-i", musica]
        fc.append(f"[{k}:a]atrim=0:{dur:.3f},asetpts=PTS-STARTPTS,afade=t=in:d=0.05,afade=t=out:st={max(0.0, dur - 1.4):.3f}:d=1.4[a]")
        mapa += ["-map", "[a]", "-c:a", "aac", "-b:a", "192k"]
    os.makedirs(os.path.dirname(destino), exist_ok=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y"] + ent + ["-filter_complex", ";".join(fc)] + mapa +
                   ["-c:v", "libx264", "-crf", "17", "-preset", "slow", "-r", str(t["fps"]), "-movflags", "+faststart", "-t", f"{dur:.3f}", destino],
                   check=True)
    return destino

def portada(final, t, g, destino):
    """Portada para Reels/TikTok: el fotograma de la escena del producto (o la 2.a) cuando su titular ya esta completo."""
    e = next((x for x in g["escenas"] if x["proposito"] == "producto"), g["escenas"][min(1, len(g["escenas"]) - 1)])
    te = next(x for x in t["escenas"] if x["id"] == e["id"])
    tt = te["t0"] + (te["t1"] - te["t0"]) * 0.7
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{tt:.3f}", "-i", final, "-frames:v", "1", "-q:v", "2", destino], check=True)
    return destino

# ================================================================ publicacion
SISTEMA_PUBLICACION = """Eres community manager de una consultora de belleza independiente que vende productos Mary Kay en
Colombia por WhatsApp y su web. Con el guion del anuncio, los productos y la portada, escribes el copy de cada red.
REGLAS
- Espanol de Colombia, tuteando, calido y cercano; frases cortas. 1-3 emojis como mucho por texto, nada de cadenas de emojis.
- Solo beneficios que esten en los PRODUCTOS (beneficios y textos del envase) o en la DESCRIPCION; nada de promesas medicas
  ('cura', 'elimina', 'trata'), ni precios, ni ingredientes o porcentajes que no esten ahi. Nombra los productos tal cual.
- La firma es FIRMA y la web WEB; la llamada a la accion invita a escribir por WhatsApp o a pedir en la web.
- instagram: 'texto' con gancho en la primera linea (lo que se ve antes de 'mas'), 2-4 lineas y la llamada a la accion;
  6-10 hashtags en espanol (marca, producto, tipo de producto, belleza Colombia), sin repetir.
- tiktok: 'texto' de 1-2 lineas y 3-6 hashtags.
- facebook: 'texto' de 3-5 lineas, puede llevar la web.
- whatsapp: 'texto' para el estado (1-2 lineas con la web) y 'mensaje' listo para reenviar a clientas (3-4 lineas).
- 'titulos_alternativos': 4 ganchos de texto de pantalla alternativos (2-5 palabras).
- 'revision': puntua de 0 a 10 el gancho (los 2 primeros segundos), la claridad sin sonido y el cierre; y 'cambios'
  concretos y aplicables (que cambiar y en que escena). No reescribas el guion.
Devuelve solo el JSON del esquema."""

def esquema_publicacion():
    S, A = {"type": "STRING"}, {"type": "ARRAY", "items": {"type": "STRING"}}
    I = {"type": "INTEGER", "minimum": 0, "maximum": 10}
    red = lambda *extra: {"type": "OBJECT", "properties": dict({"texto": S, "hashtags": A}, **{k: S for k in extra}),
                          "required": ["texto", "hashtags", *extra]}
    return {"type": "OBJECT", "properties": {
        "instagram": red(), "tiktok": red(), "facebook": red(),
        "whatsapp": {"type": "OBJECT", "properties": {"texto": S, "mensaje": S}, "required": ["texto", "mensaje"]},
        "titulos_alternativos": A,
        "revision": {"type": "OBJECT", "properties": {"gancho": I, "claridad": I, "cierre": I, "cambios": A},
                     "required": ["gancho", "claridad", "cierre", "cambios"]}},
        "required": ["instagram", "tiktok", "facebook", "whatsapp", "titulos_alternativos", "revision"]}

def publicacion_md(p, g, portada_rel, final_rel):
    tags = lambda t: " ".join("#" + x.lstrip("#").replace(" ", "") for x in t)
    R = p["revision"]
    out = [f"# Publicación: {g['titulo']}", "", f"Vídeo: `{final_rel}` · portada: `{portada_rel}`", "",
           "## Instagram (Reels)", "", p["instagram"]["texto"], "", tags(p["instagram"]["hashtags"]), "",
           "## TikTok", "", p["tiktok"]["texto"], "", tags(p["tiktok"]["hashtags"]), "",
           "## Facebook", "", p["facebook"]["texto"], "", tags(p["facebook"]["hashtags"]), "",
           "## WhatsApp", "", "**Estado:** " + p["whatsapp"]["texto"], "", "**Mensaje para reenviar:**", "", p["whatsapp"]["mensaje"], "",
           "## Textos de pantalla alternativos", ""] + [f"{i}. {x}" for i, x in enumerate(p["titulos_alternativos"], 1)] + \
          ["", "## Revisión", "", f"Gancho {R['gancho']}/10 · Claridad sin sonido {R['claridad']}/10 · Cierre {R['cierre']}/10", "",
           "**Cambios propuestos (no aplicados)**", ""] + [f"- {x}" for x in R["cambios"]] + [""]
    return "\n".join(out)

def op_por_defecto(**kw):
    import types, ia_vertex as IA
    return types.SimpleNamespace(**dict(dict(modelo=IA.MODELO, cuenta=IA.CUENTA, proyecto_gcp=IA.PROYECTO, region=IA.REGION), **kw))

if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["recursos"]:
        for k, v in recursos({"estilo": "anuncio", "tema": a[1] if len(a) > 1 else "playa"}).items(): print(k, v)
    elif a[:1] == ["productos"]:          # prueba: python3 anuncio.py productos <foto|carpeta> [--forzar]
        for p in productos_proyecto(op_por_defecto(), a[1], forzar="--forzar" in a): print(json.dumps(p, ensure_ascii=False))
