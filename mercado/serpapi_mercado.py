#!/usr/bin/env python3
"""Investigacion de mercado con SerpApi (https://serpapi.com): Google Trends, anuncios de Google y autocompletado.

Clave: ~/.config/agente_comic/serpapi_key (una linea) o la variable SERPAPI_KEY. Nunca se imprime ni se guarda en la cache.
Las respuestas son datos de fuera: solo se leen como JSON (ejecutar con python3 -I).

  python3 -I serpapi_mercado.py cuenta                          # plan y busquedas que quedan (no gasta)
  python3 -I serpapi_mercado.py tendencias "video animado,animación 3d" --geo CO [--fecha "today 5-y"] [--gprop youtube]
  python3 -I serpapi_mercado.py regiones "video animado" --geo CO
  python3 -I serpapi_mercado.py relacionadas "video animado" --geo CO
  python3 -I serpapi_mercado.py anuncios "video animado para empresas" --pais co
  python3 -I serpapi_mercado.py autocompletar "video animado para" --pais co
  python3 -I serpapi_mercado.py transparencia wideo.co --pais co  # anuncios de un anunciante o dominio (Ads Transparency)
  python3 -I serpapi_mercado.py lote plan_inicial.json          # todas las consultas del plan (pide confirmar el gasto)

Cada consulta se guarda en datos/serpapi/ y no se repite (no gasta) salvo con --sin-cache. registro.jsonl lleva el gasto.
"""
import argparse, csv, hashlib, json, os, sys, time, urllib.error, urllib.parse, urllib.request

AQUI = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(AQUI, "datos", "serpapi")
RESULTADOS = os.path.join(AQUI, "resultados")
CLAVE = os.path.expanduser("~/.config/agente_comic/serpapi_key")
UBICACIONES = {"co": "Bogota,Bogota,Colombia", "mx": "Mexico City,Mexico City,Mexico"}     # nombres de serpapi.com/locations.json
DOMINIOS = {"co": "google.com.co", "mx": "google.com.mx", "ar": "google.com.ar", "cl": "google.cl", "pe": "google.com.pe",
            "ec": "google.com.ec", "es": "google.es", "us": "google.com"}


def clave():
    k = os.environ.get("SERPAPI_KEY", "").strip()
    if not k and os.path.exists(CLAVE):
        with open(CLAVE, encoding="utf-8") as f: k = f.read().strip()
    if not k: sys.exit(f"Falta la clave de SerpApi: guardala en {CLAVE} (una linea) o en SERPAPI_KEY.")
    return k


def _get(url, params):
    """GET con la clave; los errores se muestran sin la clave."""
    q = urllib.parse.urlencode(dict(params, api_key=clave()))
    try:
        with urllib.request.urlopen(f"{url}?{q}", timeout=90) as r: d = json.load(r)
    except urllib.error.HTTPError as e:
        try: d = json.load(e)
        except Exception: d = {"error": f"HTTP {e.code}"}
    if not isinstance(d, dict): sys.exit("Respuesta inesperada de SerpApi")
    return d


def ruta_cache(params):
    firma = json.dumps(params, sort_keys=True, ensure_ascii=False)
    return os.path.join(CACHE, f"{params['engine']}_{hashlib.sha1(firma.encode()).hexdigest()[:12]}.json")


def buscar(params, sin_cache=False):
    """Una busqueda de SerpApi con cache local (la clave no entra en el nombre ni en el archivo)."""
    os.makedirs(CACHE, exist_ok=True)
    ruta = ruta_cache(params)
    if os.path.exists(ruta) and not sin_cache:
        with open(ruta, encoding="utf-8") as f: return json.load(f)
    d = _get("https://serpapi.com/search.json", params)
    meta = d.get("search_metadata") or {}
    with open(os.path.join(CACHE, "registro.jsonl"), "a", encoding="utf-8") as f:
        f.write(json.dumps(dict(t=time.strftime("%Y-%m-%d %H:%M:%S"), params=params, estado=meta.get("status"),
                                error=d.get("error")), ensure_ascii=False) + "\n")
    if "error" in d:
        print(f"    SerpApi: {d['error']}")
        return d
    d["_params"] = params
    with open(ruta, "w", encoding="utf-8") as f: json.dump(d, f, ensure_ascii=False, indent=1)
    return d


def guardar_csv(nombre, filas, campos):
    os.makedirs(RESULTADOS, exist_ok=True)
    ruta = os.path.join(RESULTADOS, nombre)
    with open(ruta, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=campos); w.writeheader(); w.writerows(filas)
    return ruta


def _nombre(*partes):
    s = "_".join(p for p in partes if p)
    return "".join(c if c.isalnum() else "_" for c in s.lower())[:90].strip("_")


# ------------------------------------------------------------------ consultas
def cuenta(_a=None):
    d = _get("https://serpapi.com/account.json", {})
    if "error" in d: sys.exit(f"SerpApi: {d['error']}")
    campos = ("plan_name", "searches_per_month", "this_month_usage", "plan_searches_left", "total_searches_left")
    print("  " + " · ".join(f"{c}: {d.get(c)}" for c in campos if c in d))
    return d


# parametros de cada tipo de consulta (lote los usa para saber cuales ya estan en la cache)
def p_tendencias(q, geo="", fecha="today 5-y", gprop=""):
    p = dict(engine="google_trends", q=q, geo=geo, date=fecha, hl="es", data_type="TIMESERIES")
    if gprop: p["gprop"] = gprop
    return p

def p_regiones(q, geo="CO", fecha="today 5-y"):
    return dict(engine="google_trends", q=q, geo=geo, date=fecha, hl="es", data_type="GEO_MAP_0")

def p_relacionadas(q, geo="CO", fecha="today 5-y"):
    return dict(engine="google_trends", q=q, geo=geo, date=fecha, hl="es", data_type="RELATED_QUERIES")

def p_anuncios(q, pais="co"):
    """Con ubicacion: sin ella Google no muestra los anuncios segmentados al pais (la primera tanda salio sin ninguno)."""
    p = dict(engine="google", q=q, gl=pais, hl="es", google_domain=DOMINIOS.get(pais, "google.com"), num=10)
    if pais in UBICACIONES: p["location"] = UBICACIONES[pais]
    return p

REGIONES = {"co": 2170, "mx": 2484, "es": 2724, "us": 2840, "ar": 2032, "cl": 2152, "pe": 2604}    # codigos de pais de Google Ads

def p_transparencia(q, pais="co"):
    return dict(engine="google_ads_transparency_center", text=q, region=REGIONES.get(pais, 2170))

def p_autocompletar(q, pais="co"):
    return dict(engine="google_autocomplete", q=q, gl=pais, hl="es")


def tendencias(q, geo="", fecha="today 5-y", gprop="", sin_cache=False):
    d = buscar(p_tendencias(q, geo, fecha, gprop), sin_cache)
    tl = (d.get("interest_over_time") or {}).get("timeline_data") or []
    if not tl: print(f"  [tendencias] {q} ({geo or 'mundo'}): sin datos"); return d
    terminos = [v["query"] for v in tl[0]["values"]]
    filas = []
    for it in tl:
        fila = dict(fecha=it.get("date") or it["values"][0].get("date"))
        for v in it["values"]: fila[v["query"]] = v.get("extracted_value", 0)
        filas.append(fila)
    ruta = guardar_csv(f"tendencias_{_nombre(geo or 'mundo', fecha, gprop, q)}.csv", filas, ["fecha"] + terminos)
    n = 52 if len(filas) > 100 else 12                    # semanas (5 años) o meses
    print(f"  [tendencias] {geo or 'mundo'} · {fecha}{' · ' + gprop if gprop else ''}  ->  {os.path.relpath(ruta, AQUI)}")
    for t in terminos:
        serie = [f[t] for f in filas]
        media = sum(serie) / len(serie)
        ult, ant = serie[-n:], serie[-2 * n:-n]
        cambio = (sum(ult) / len(ult)) / (sum(ant) / len(ant)) - 1 if ant and sum(ant) else None
        print(f"    {t:<38} media {media:5.1f}   último año {sum(ult) / len(ult):5.1f}"
              + (f"   frente al anterior {cambio:+.0%}" if cambio is not None else ""))
    return d


def regiones(q, geo="CO", fecha="today 5-y", sin_cache=False):
    d = buscar(p_regiones(q, geo, fecha), sin_cache)
    filas = [dict(region=r.get("location"), valor=r.get("extracted_value", 0)) for r in d.get("interest_by_region") or []]
    filas = [f for f in filas if f["valor"]]
    if not filas: print(f"  [regiones] «{q}» en {geo}: sin datos"); return d
    print(f"  [regiones] «{q}» en {geo}: " + ", ".join(f"{f['region']} {f['valor']}" for f in filas[:10]))
    guardar_csv(f"regiones_{_nombre(geo, q)}.csv", filas, ["region", "valor"])
    return d


def relacionadas(q, geo="CO", fecha="today 5-y", sin_cache=False):
    d = buscar(p_relacionadas(q, geo, fecha), sin_cache)
    rq = d.get("related_queries") or {}
    filas = []
    for tipo in ("top", "rising"):
        for r in rq.get(tipo) or []: filas.append(dict(tipo=tipo, consulta=r.get("query"), valor=r.get("value")))
    print(f"  [relacionadas] «{q}» en {geo}")
    print("    más buscadas: " + "; ".join(f"{f['consulta']} ({f['valor']})" for f in filas if f["tipo"] == "top")[:600])
    print("    en alza:      " + "; ".join(f"{f['consulta']} ({f['valor']})" for f in filas if f["tipo"] == "rising")[:600])
    guardar_csv(f"relacionadas_{_nombre(geo, q)}.csv", filas, ["tipo", "consulta", "valor"])
    return d


def anuncios(q, pais="co", sin_cache=False):
    d = buscar(p_anuncios(q, pais), sin_cache)
    ads = d.get("ads") or []
    filas = [dict(posicion=a.get("position"), bloque=a.get("block_position"), anunciante=a.get("displayed_link") or a.get("link"),
                  titulo=a.get("title"), descripcion=(a.get("description") or "")[:200]) for a in ads]
    print(f"  [anuncios] «{q}» en {pais}: {len(ads)} anuncios")
    for f in filas: print(f"    {f['bloque'] or ''} {f['posicion']}. {f['anunciante']} — {f['titulo']}")
    guardar_csv(f"anuncios_{_nombre(pais, q)}.csv", filas, ["posicion", "bloque", "anunciante", "titulo", "descripcion"])
    return d


def transparencia(q, pais="co", sin_cache=False):
    """Anuncios de un anunciante o dominio en el Centro de transparencia de anuncios de Google (la busqueda normal de
    SerpApi no recibe anuncios: ni «seguro de carro» en Bogota los mostro)."""
    d = buscar(p_transparencia(q, pais), sin_cache)
    ads = d.get("ad_creatives") or []
    tot = (d.get("search_information") or {}).get("total_results")
    if not ads: print(f"  [transparencia] {q} en {pais}: sin anuncios"); return d
    import collections
    fmt = collections.Counter(a.get("format") for a in ads)
    anun = collections.Counter(a.get("advertiser") for a in ads)
    ult = max((a.get("last_shown") or 0) for a in ads); pri = min((a.get("first_shown") or 9e12) for a in ads)
    fecha = lambda t: time.strftime("%Y-%m-%d", time.gmtime(t)) if t and t < 9e12 else "?"
    dias = max((a.get("total_days_shown") or 0) for a in ads)
    print(f"  [transparencia] {q} en {pais}: {tot or len(ads)} anuncios ({', '.join(f'{k} {v}' for k, v in fmt.items())}); "
          f"anunciante: {', '.join(str(k) for k in list(anun)[:3])}; del {fecha(pri)} al {fecha(ult)}; hasta {dias} días")
    filas = [dict(anunciante=a.get("advertiser"), formato=a.get("format"), dominio=a.get("target_domain"), dias=a.get("total_days_shown"),
                  primero=fecha(a.get("first_shown")), ultimo=fecha(a.get("last_shown")), enlace=a.get("details_link")) for a in ads]
    guardar_csv(f"transparencia_{_nombre(pais, q)}.csv", filas, list(filas[0]))
    return d


def autocompletar(q, pais="co", sin_cache=False):
    d = buscar(p_autocompletar(q, pais), sin_cache)
    sug = [s.get("value") for s in d.get("suggestions") or []]
    print(f"  [autocompletar] «{q}» en {pais}: " + "; ".join(sug))
    return d


PARAMS = {"tendencias": p_tendencias, "regiones": p_regiones, "relacionadas": p_relacionadas, "anuncios": p_anuncios,
          "autocompletar": p_autocompletar, "transparencia": p_transparencia}
TIPOS = {"tendencias": tendencias, "regiones": regiones, "relacionadas": relacionadas, "anuncios": anuncios,
         "autocompletar": autocompletar, "transparencia": transparencia}


def lote(ruta, sin_cache=False, si=False):
    """Ejecuta un plan JSON: {"consultas": [{"tipo": "tendencias", "q": "...", "geo": "CO", ...}, ...]}."""
    with open(ruta, encoding="utf-8") as f: plan = json.load(f)
    cons = plan["consultas"]
    nuevas = 0 if not sin_cache else len(cons)
    if not sin_cache:                                       # solo gastan las que no estan en la cache
        for c in cons:
            p = PARAMS[c["tipo"]](**{k: v for k, v in c.items() if k != "tipo"})
            nuevas += not os.path.exists(ruta_cache(p))
    print(f"  plan: {len(cons)} consultas, {nuevas} nuevas (las demás ya están en la cache y no gastan)")
    if not nuevas: si = True
    else:
        quedan = cuenta().get("total_searches_left")
        if quedan is not None and nuevas > quedan: sys.exit(f"No alcanzan las búsquedas: hacen falta {nuevas}, quedan {quedan}.")
    if not si and input("  ¿Ejecutar? [s/N] ").strip().lower() != "s": return
    for c in cons:
        c = dict(c); tipo = c.pop("tipo")
        TIPOS[tipo](sin_cache=sin_cache, **c)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("modo", choices=["cuenta", "lote"] + list(TIPOS))
    ap.add_argument("q", nargs="?", help="consulta (en tendencias, hasta 5 separadas por comas) o el plan JSON en lote")
    ap.add_argument("--geo", default=None, help="país para Trends (CO, MX, AR, CL, PE, ES, US; vacío = mundo)")
    ap.add_argument("--pais", default="co", help="país para anuncios y autocompletar (co, mx, ar, cl, pe, es, us)")
    ap.add_argument("--fecha", default="today 5-y", help="periodo de Trends: today 12-m, today 5-y, all…")
    ap.add_argument("--gprop", default="", help="Trends en youtube, news, images o froogle (vacío = búsqueda web)")
    ap.add_argument("--sin-cache", action="store_true", help="vuelve a consultar aunque esté en la cache (gasta)")
    ap.add_argument("--si", action="store_true", help="en lote, no pide confirmación")
    a = ap.parse_args()
    if a.modo == "cuenta": return cuenta()
    if not a.q: ap.error("falta la consulta")
    if a.modo == "lote": return lote(a.q, a.sin_cache, a.si)
    if a.modo == "tendencias": return tendencias(a.q, a.geo or "", a.fecha, a.gprop, a.sin_cache)
    if a.modo in ("regiones", "relacionadas"): return TIPOS[a.modo](a.q, a.geo or "CO", a.fecha, sin_cache=a.sin_cache)
    return TIPOS[a.modo](a.q, a.pais, sin_cache=a.sin_cache)


if __name__ == "__main__":
    main()
