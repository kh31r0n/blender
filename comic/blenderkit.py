"""Materiales de BlenderKit (https://www.blenderkit.com) para los temas del agente de comic.

Busca por la API web publica y descarga el .blend de un asset gratuito a descargas/blenderkit/<carpeta>/, con
'asset.json' (nombre, autoria, licencia, id) para los creditos de descargas/LEEME.md. Los gratuitos no necesitan
cuenta; si existe ~/.config/agente_comic/blenderkit_token (clave de API), se envia (necesaria para los de pago).

Uso:  python3 blenderkit.py buscar "frosted glass" [--n 10]
      python3 blenderkit.py bajar <assetBaseId> [carpeta]
      python3 blenderkit.py tema cobalto          # baja los materiales que pide TEMAS_TECNICOS[tema]["blenderkit"]
Los .blend descargados son datos: Blender los lee con bpy.data.libraries.load (sin ejecutar sus scripts)."""
import json, os, re, sys, uuid, urllib.parse, urllib.request

AQUI = os.path.dirname(os.path.abspath(__file__))
CARPETA = os.path.join(AQUI, "descargas", "blenderkit")
API = "https://www.blenderkit.com/api/v1"
TOKEN = os.path.expanduser("~/.config/agente_comic/blenderkit_token")

def _cabeceras():
    h = {"User-Agent": "agente-comic/1.0"}
    if os.path.exists(TOKEN):
        clave = open(TOKEN).read().strip()
        if clave: h["Authorization"] = "Bearer " + clave
    return h

def _json(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=_cabeceras()), timeout=60) as r:
        return json.load(r)

def buscar(texto, n=10, tipo="material", gratis=True):
    """Lista de assets (dicts de la API) ordenados por puntuacion."""
    q = f"{texto} asset_type:{tipo}" + (" is_free:true" if gratis else "") + " order:-score"
    return _json(f"{API}/search/?query={urllib.parse.quote_plus(q)}&page_size={int(n)}")["results"]

def asset(base_id):
    r = _json(f"{API}/search/?query={urllib.parse.quote_plus('asset_base_id:' + base_id)}&page_size=1")["results"]
    if not r: raise SystemExit(f"BlenderKit: no existe el asset {base_id}")
    return r[0]

def slug(nombre):
    s = re.sub(r"[^a-z0-9]+", "_", nombre.lower()).strip("_")
    return s or "asset"

def ruta_blend(carpeta):
    """El .blend descargado en descargas/blenderkit/<carpeta>/ (None si no esta)."""
    d = os.path.join(CARPETA, carpeta)
    if not os.path.isdir(d): return None
    bl = [f for f in os.listdir(d) if f.endswith(".blend")]
    return os.path.join(d, bl[0]) if bl else None

def ruta_archivo(carpeta, archivo):
    """Archivo de una resolucion ya descargado (<slug>_<archivo>.<ext>) en descargas/blenderkit/<carpeta>/."""
    d = os.path.join(CARPETA, carpeta)
    if not os.path.isdir(d): return None
    hay = [f for f in os.listdir(d) if ("_" + archivo + ".") in f and not f.endswith(".part")]
    return os.path.join(d, hay[0]) if hay else None

def bajar(base_id, carpeta=None, forzar=False, archivo="blend"):
    """Descarga un archivo del asset y devuelve su ruta: 'blend' (el original) o una resolucion ('resolution_1K'...;
    en los HDRI, la imagen .hdr/.exr)."""
    if carpeta and not forzar:
        hecho = ruta_blend(carpeta) if archivo == "blend" else ruta_archivo(carpeta, archivo)
        if hecho: return hecho
    a = asset(base_id); carpeta = carpeta or slug(a["name"])
    hecho = ruta_blend(carpeta) if archivo == "blend" else ruta_archivo(carpeta, archivo)
    if hecho and not forzar: return hecho
    f = next((f for f in a.get("files", []) if f.get("fileType") == archivo), None)
    if f is None: raise SystemExit(f"BlenderKit: {a['name']} no tiene '{archivo}'")
    info = _json(f["downloadUrl"] + "?scene_uuid=" + str(uuid.uuid4()))
    url = info.get("filePath")
    if not url: raise SystemExit(f"BlenderKit: sin permiso para bajar {a['name']} (de pago: hace falta la clave de API)")
    d = os.path.join(CARPETA, carpeta); os.makedirs(d, exist_ok=True)
    ext = ".blend" if archivo == "blend" else os.path.splitext(urllib.parse.urlparse(url).path)[1]
    destino = os.path.join(d, slug(a["name"]) + ("" if archivo == "blend" else "_" + archivo) + ext)
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "agente-comic/1.0"}), timeout=300) as r, \
            open(destino + ".part", "wb") as o:
        while True:
            b = r.read(1 << 16)
            if not b: break
            o.write(b)
    os.replace(destino + ".part", destino)
    meta = dict(nombre=a["name"], id=a["assetBaseId"], licencia=a.get("license"), autoria=(a.get("author") or {}).get("fullName"),
                url=f"https://www.blenderkit.com/get-blenderkit/{a['assetBaseId']}/", archivo=os.path.basename(destino))
    json.dump(meta, open(os.path.join(d, "asset.json"), "w"), ensure_ascii=False, indent=1)
    return destino

def bajar_tema(tema):
    """Baja los materiales que declara el tema: TEMAS_TECNICOS[tema]["blenderkit"] = {tipo: dict(id=..., ...)}.
    Devuelve {tipo: ruta}. Los que fallan se avisan y el tema usa su material propio."""
    sys.path.insert(0, AQUI)
    import comic_parametros as CP
    out = {}
    for tipo, cfg in (CP.TEMAS_TECNICOS.get(tema, {}).get("blenderkit") or {}).items():
        try: out[tipo] = bajar(cfg["id"], cfg.get("carpeta"), archivo=cfg.get("archivo", "blend"))
        except Exception as e: print(f"aviso: BlenderKit {tipo} ({cfg.get('id')}): {e}", file=sys.stderr)
    return out

if __name__ == "__main__":
    a = sys.argv[1:]
    if not a: raise SystemExit(__doc__)
    if a[0] == "buscar":
        n = int(a[a.index("--n") + 1]) if "--n" in a else 10
        for r in buscar(a[1], n):
            print(f'{r["assetBaseId"]}  {r["name"][:44]:44}  {r.get("license")}  {(r.get("author") or {}).get("fullName")}')
    elif a[0] == "bajar": print(bajar(a[1], a[2] if len(a) > 2 else None, archivo=a[3] if len(a) > 3 else "blend"))
    elif a[0] == "tema":
        for k, v in bajar_tema(a[1]).items(): print(k, v)
