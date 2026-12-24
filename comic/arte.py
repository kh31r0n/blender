# DIRECTOR DE ARTE y REVISOR del estilo tecnico (dioramas: temas con 'foto' y 'lente' en CP.TEMAS_TECNICOS).
#   arte.json = {"componentes": [{pieza, modelo, motivo}], "escenas": [{id, plano, objetivo, objetivos, movimiento, [azimut, elevacion], intencion}]}
# El guion manda en QUE se cuenta; arte.json, en COMO se ve. Por eso una correccion visual cambia arte.json y no el guion: no
# se rehacen ni las voces ni los paneles, y el texto que ya estaba bien no se toca.
# La nota de la previa no la pone Gemini sola: los FALLOS MEDIBLES (blender/metricas.py y los pixeles) le ponen techo.
import json, os
import comic_parametros as CP
import componentes_cat as CC

AZIMUT, ELEVACION = (8, 55), (24, 52)
MOVIMIENTOS = ["fijo", "acercar", "alejar", "rodear"]
PLANOS = ["general", "medio", "detalle"]

def activo(params):
    t = CP.tema_tecnico(params); return (params or {}).get("estilo") == "tecnico" and bool(t.get("foto") and t.get("lente"))

# ---------------------------------------------------------------- director de arte
SISTEMA = """Eres el director de arte de un video explicativo en 3D con aspecto de maqueta fotografiada (acabado de anuncio de
producto). Recibes el guion ya cerrado: NO cambias lo que se cuenta. Decides dos cosas.

1. COMPONENTES: que modelo 3D detallado representa cada pieza. Elige del catalogo por SIGNIFICADO, no por la forma. Un
espectador sin conocimientos tecnicos tiene que reconocer el objeto sin leer. Piezas del mismo tipo llevan el mismo modelo, y
sistemas distintos, modelos distintos: si todo son servidores, nada se distingue. 'ninguno' deja la primitiva: usalo solo en
piezas que son una parte de otra.

2. PLANOS, uno por escena, pensados como una secuencia:
- Cada escena tiene UN protagonista: aquello de lo que habla la voz. 'objetivo' es el protagonista; 'objetivos', el grupo que
  hace falta para entenderlo (origen y destino si algo viaja entre ellos). Encuadra la PEANA cuando interese el conjunto.
- Alterna tamanos: tras un general, un medio o un detalle. No mas de dos generales seguidos. El general se reserva para
  abrir, para mostrar el flujo completo y para cerrar. 'detalle' solo para un componente suelto.
- El movimiento tiene motivo: 'acercar' para insistir, 'alejar' para revelar lo que lo rodea, 'rodear' para presentar un objeto,
  'fijo' cuando ya hay movimiento en la imagen (un flujo). No repitas el mismo movimiento mas de dos veces seguidas.
- azimut y elevacion: dejalos en null (el agente busca el angulo que mejor llena el cuadro) salvo que un angulo cuente algo.
La intencion es una frase: que debe entender el espectador al ver ese plano."""

def esquema(g):
    ids = [p["id"] for p in g["piezas"]]
    return {"type": "OBJECT", "properties": {
        "componentes": {"type": "ARRAY", "items": {"type": "OBJECT", "properties": {
            "pieza": {"type": "STRING", "enum": ids}, "modelo": {"type": "STRING", "enum": list(CC.CATALOGO) + ["ninguno"]}, "motivo": {"type": "STRING"}},
            "required": ["pieza", "modelo"], "propertyOrdering": ["pieza", "motivo", "modelo"]}},
        "escenas": {"type": "ARRAY", "items": _esquema_escena(g)}}, "required": ["componentes", "escenas"]}

def _esquema_escena(g):
    ids = [p["id"] for p in g["piezas"]]
    return {"type": "OBJECT", "properties": {
        "id": {"type": "INTEGER"}, "intencion": {"type": "STRING"}, "plano": {"type": "STRING", "enum": PLANOS}, "objetivo": {"type": "STRING", "enum": ids},
        "objetivos": {"type": "ARRAY", "items": {"type": "STRING", "enum": ids}}, "movimiento": {"type": "STRING", "enum": MOVIMIENTOS},
        "azimut": {"type": "NUMBER", "nullable": True}, "elevacion": {"type": "NUMBER", "nullable": True}},
        "required": ["id", "plano", "objetivo", "movimiento"], "propertyOrdering": ["id", "intencion", "objetivo", "objetivos", "plano", "movimiento", "azimut", "elevacion"]}

def texto(g, adornos=()):
    """Guion resumido para el director: piezas con su medida y su sitio, y escenas con la voz y lo que ocurre."""
    carteles = {a["pieza"]: a.get("texto") or a.get("icono") for a in adornos if a["tipo"] == "cartel"}
    P = [f"- {p['id']}: {p.get('nombre', '')} ({p['forma']}{', cartel ' + repr(carteles[p['id']]) if carteles.get(p['id']) else ''}; x={p['x']:.2f} y={p['y']:.2f}"
         f"{'' if CC.admite(p) else '; NO admite modelo'})" for p in g["piezas"]]
    E = []
    for e in g["escenas"]:
        c = e["camara"]; voz = " ".join(l["texto"] for l in e.get("lineas", []))
        E.append(f"{e['id']}. {e.get('descripcion', '')}\n   VOZ: {voz}\n   aparecen: {', '.join(e['aparecen']) or '-'}; resalta: {', '.join(e['resaltar']) or '-'}; "
                 f"efectos: {', '.join(x['tipo'] + ' en ' + x['pieza'] for x in e['efectos']) or '-'}; camara del guion: {c['plano']} a {c['objetivo']}, {c['movimiento']}")
    return "CATALOGO DE MODELOS\n" + CC.vocabulario() + "\n\nPIEZAS (y crece hacia el fondo; las peanas y mangueras no llevan modelo)\n" + "\n".join(P) + "\n\nESCENAS\n" + "\n".join(E)

def validar(bruto, g, base=None):
    """arte.json limpio: ids que existen, objetivos que ya estan montados en su escena y angulos en rango. base: arte previo que se completa."""
    piezas = {p["id"]: p for p in g["piezas"]}; av = []; base = base or {}
    comp = {c["pieza"]: c for c in base.get("componentes", []) if c["pieza"] in piezas}
    for c in bruto.get("componentes") or []:
        if c.get("pieza") not in piezas or not CC.admite(piezas[c["pieza"]]): continue
        if c.get("modelo") in CC.CATALOGO or c.get("modelo") == "ninguno": comp[c["pieza"]] = dict(pieza=c["pieza"], modelo=c["modelo"], motivo=(c.get("motivo") or "")[:160])
    montadas = {}; hay = set()
    for e in g["escenas"]: hay |= set(e["aparecen"]); montadas[e["id"]] = set(hay); hay -= set(e["desaparecen"])
    todas = set().union(*[set(e["aparecen"]) for e in g["escenas"]]) if g["escenas"] else set(); fijas = set(piezas) - todas        # las que estan desde el principio
    esc = {e["id"]: e for e in base.get("escenas", []) if e["id"] in montadas}
    for e in bruto.get("escenas") or []:
        i = e.get("id")
        if i not in montadas: continue
        ok = lambda q: q in piezas and (q in montadas[i] or q in fijas) and piezas[q]["forma"] != "manguera"
        d = dict(esc.get(i, {}), id=i)
        if e.get("plano") in PLANOS: d["plano"] = e["plano"]
        if e.get("movimiento") in MOVIMIENTOS: d["movimiento"] = e["movimiento"]
        if ok(e.get("objetivo")): d["objetivo"] = e["objetivo"]
        elif e.get("objetivo"): av.append(f"escena {i}: {e['objetivo']} aun no esta en la maqueta; se queda la camara del guion")
        obs = [q for q in dict.fromkeys(e.get("objetivos") or []) if ok(q)]
        if obs: d["objetivos"] = list(dict.fromkeys(([d["objetivo"]] if d.get("objetivo") else []) + obs)) if len(obs) > 1 or obs[0] != d.get("objetivo") else None
        elif "objetivos" in e: d["objetivos"] = None
        for k, (lo, hi) in (("azimut", AZIMUT), ("elevacion", ELEVACION)):
            if isinstance(e.get(k), (int, float)): d[k] = max(lo, min(hi, float(e[k])))
            elif k in e: d.pop(k, None)
        if e.get("intencion"): d["intencion"] = e["intencion"][:200]
        esc[i] = {k: v for k, v in d.items() if v not in (None, [])}
    return dict(componentes=list(comp.values()), escenas=[esc[k] for k in sorted(esc)]), av

def por_reglas(g, adornos=()):
    """Arte sin IA: componentes por palabras clave; los planos, los del guion."""
    pistas = {a["pieza"]: f"{a.get('texto') or ''} {a.get('icono') or ''}" for a in adornos if a["tipo"] == "cartel"}
    comp = [dict(pieza=p["id"], modelo=CC.sugerir(p, pistas.get(p["id"], "")) or "ninguno", motivo="reglas") for p in g["piezas"] if CC.admite(p)]
    return dict(componentes=comp, escenas=_ritmo(g))

def _ritmo(g):
    """Sin IA: tras dos planos generales seguidos, el siguiente se acerca a lo que la escena resalta y a lo que une su flujo."""
    P = {p["id"]: p for p in g["piezas"]}; out = []; seguidos = 0; peana = lambda q: P[q]["padre"] if P[q].get("padre") in P else q
    for i, e in enumerate(g["escenas"]):
        c = e["camara"]
        if c["plano"] != "general": seguidos = 0; continue
        seguidos += 1
        if seguidos < 2 or i == len(g["escenas"]) - 1: continue
        grupo = [q for q in list(e["resaltar"]) + [x["pieza"] for x in e["efectos"]] if q in P]
        for q in [q for q in grupo if P[q]["forma"] == "manguera"]: grupo += [x for x in (P[q].get("desde"), P[q].get("hasta")) if x in P]
        grupo = list(dict.fromkeys(q for q in grupo if P[q]["forma"] != "manguera"))
        if grupo: out.append(dict(id=e["id"], plano="medio", objetivo=grupo[0], objetivos=grupo, movimiento=c["movimiento"])); seguidos = 0
    return out

# ---------------------------------------------------------------- fallos medibles
def pixeles(png):
    """Luminosidad del fotograma (sin paneles ni subtitulos): media, contraste y parte quemada o empastada."""
    from PIL import Image, ImageStat
    im = Image.open(png).convert("L"); im.thumbnail((480, 480)); st = ImageStat.Stat(im); h = im.histogram(); n = sum(h)
    return dict(media=round(st.mean[0] / 255, 3), desv=round(st.stddev[0] / 255, 3), blanco=round(sum(h[238:]) / n, 3), negro=round(sum(h[:30]) / n, 3))

LIMITES = dict(foco_min=0.30, foco_detalle=0.31, cartel_min=0.017, vista_min=0.45, blanco=0.30, negro=0.45, desv=0.075)

def fallos(e, m, px, zonas):
    """Fallos del plano que se pueden medir. zonas: partes ocupadas del cuadro {panel: alto arriba, subtitulos: (y0, y1)}. (graves, leves)"""
    G, L = [], []; P = m["piezas"]; foco = set(m["foco"])
    for pid, v in P.items():
        if v["forma"] == "manguera": continue
        if v["dentro"] < 0.94 and (pid in foco or v["dentro"] > 0.10): (G if pid in foco else L).append(f"{pid} queda cortado por el borde ({v['dentro'] * 100:.0f} % en cuadro)")
        c = v.get("cartel")
        if c and pid in foco and c["dentro"] < 0.97: G.append(f"el cartel de {pid} queda cortado")
        elif c and pid in foco and (c["caja"][3] - c["caja"][1]) < LIMITES["cartel_min"]: L.append(f"el cartel de {pid} no se lee en un movil ({(c['caja'][3] - c['caja'][1]) * 100:.1f} % del alto)")
        if v.get("vista") is not None and v["vista"] < LIMITES["vista_min"] and pid in foco: G.append(f"{pid} esta tapado por otras piezas (se ve el {v['vista'] * 100:.0f} %)")
    if zonas.get("panel"):                                    # la franja no tiene fondo propio: lo que haya detras estorba la lectura
        y0 = 1 - zonas["panel"]; tras = {q: max(0.0, min(v["caja"][2], 1) - max(v["caja"][0], 0)) * max(0.0, min(v["caja"][3], 1) - max(v["caja"][1], y0)) for q, v in P.items() if v["forma"] != "manguera"}
        t = sum(tras.values()) / zonas["panel"]
        if t > 0.05: (G if t > 0.14 else L).append(f"piezas detras del titular ({t * 100:.0f} % de la franja): " + ", ".join(sorted((q for q in tras if tras[q] > 0.002), key=lambda q: -tras[q])[:3]))
    c = m["caja_foco"]
    if c:
        ancho, alto = min(c[2], 1) - max(c[0], 0), min(c[3], 1) - max(c[1], 0); libre = 1 - zonas.get("panel", 0) - (zonas["subtitulos"][1] if zonas.get("subtitulos") else 0)
        lado = max(ancho, alto / max(0.2, libre)); pide = LIMITES["foco_detalle"] if e["camara"]["plano"] == "detalle" else LIMITES["foco_min"]
        if lado < pide: G.append(f"el protagonista es pequeno: ocupa el {lado * 100:.0f} % del hueco libre (minimo {pide * 100:.0f} %)")
        if zonas.get("panel") and c[3] > 1 - zonas["panel"] + 0.01: G.append("el panel de datos tapa al protagonista")
        s = zonas.get("subtitulos")
        if s and c[1] < s[1] - 0.012 and c[3] > s[0]: (G if s[1] - c[1] > 0.05 else L).append("los subtitulos pisan al protagonista")
    elif foco or e["camara"].get("objetivo"): G.append("el protagonista no se ve en el cuadro")
    if px["blanco"] > LIMITES["blanco"]: G.append(f"imagen quemada: {px['blanco'] * 100:.0f} % casi blanca")
    if px["negro"] > LIMITES["negro"]: L.append(f"imagen empastada: {px['negro'] * 100:.0f} % casi negra")
    if px["desv"] < LIMITES["desv"]: L.append(f"imagen plana, sin contraste (desviacion {px['desv']:.2f})")
    return G, L

def techo(graves, leves, n):
    """Nota maxima posible con esos fallos en n escenas: un video con planos rotos no puede sacar un 10."""
    esc = len({i for i, _ in graves}); t = 10 - min(5.0, 9.0 * esc / max(1, n)) - min(1.5, 0.12 * len(leves)); return round(max(2.0, t), 1)

# ---------------------------------------------------------------- revision con Gemini
RUBRICA = {"composicion": "protagonista claro, grande y centrado en el hueco libre; nada importante cortado ni tapado; sin grandes vacios",
           "legibilidad": "se entiende en un movil en 2 segundos: carteles, panel y subtitulos se leen y no se pisan",
           "narrativa": "cada imagen muestra lo que dice la voz en ese momento; el modelo 3D de cada pieza se reconoce",
           "luz_y_color": "volumen y sombras de contacto, contraste entre figura y fondo, paleta contenida con un solo acento",
           "variedad": "los planos alternan tamano, angulo y movimiento; la secuencia tiene ritmo",
           "acabado": "parece un anuncio de producto profesional, al nivel de la imagen de referencia"}
SISTEMA_REVISION = """Eres un director creativo exigente de un estudio de animacion 3D. Revisas la previa de un video: una imagen
por escena. Se vende a clientes, y tu firma va en el resultado. No felicites: busca lo que un cliente senalaria.

COMO PUNTUAR cada criterio de 0 a 10: 10 = publicable en la portada de un estudio de referencia; 8 = profesional, con detalles
menores; 6 = correcto pero se nota que es automatico; 4 = tiene un defecto que un cliente devolveria; 2 = roto. Un 9 o un 10 hay
que justificarlo con algo concreto que se ve. Si dudas entre dos notas, pon la mas baja. Los FALLOS MEDIDOS vienen de un programa
que proyecta las piezas en pantalla: son ciertos aunque a simple vista no los notes.

COMO CORREGIR: cada problema lleva su escena, que se ve mal y el cambio exacto. Corrige con 'arte' (planos y modelos), que es barato:
incluye SOLO las escenas y componentes que cambian. Con 'cambio_guion' describe en una frase un cambio del guion y solo si el
problema no se arregla con camara o modelos (una pieza que falta, un efecto en la pieza equivocada, piezas que se atraviesan)."""

def esquema_revision(g):
    ar = esquema(g); ar["required"] = []
    return {"type": "OBJECT", "properties": {
        "escenas": {"type": "ARRAY", "items": {"type": "OBJECT", "properties": {"id": {"type": "INTEGER"}, "que_se_ve": {"type": "STRING"}, "nota": {"type": "NUMBER"}},
                                                "required": ["id", "que_se_ve", "nota"], "propertyOrdering": ["id", "que_se_ve", "nota"]}},
        "problemas": {"type": "ARRAY", "items": {"type": "OBJECT", "properties": {"escena": {"type": "INTEGER"}, "defecto": {"type": "STRING"}, "arreglo": {"type": "STRING"},
                      "gravedad": {"type": "STRING", "enum": ["grave", "leve"]}}, "required": ["escena", "defecto", "arreglo", "gravedad"]}},
        "notas": {"type": "OBJECT", "properties": {k: {"type": "NUMBER"} for k in RUBRICA}, "required": list(RUBRICA)},
        "arte": ar, "cambio_guion": {"type": "STRING", "nullable": True}},
        "required": ["escenas", "problemas", "notas", "arte"], "propertyOrdering": ["escenas", "problemas", "notas", "arte", "cambio_guion"]}

def nota_final(rev, graves, leves, n):
    """Media de la rubrica, con el techo de los fallos medidos y sin pasar de la peor nota + 2. Cumple con 8 y ningun fallo grave."""
    ns = [max(0.0, min(10.0, float(rev.get("notas", {}).get(k, 0)))) for k in RUBRICA]; t = techo(graves, leves, n); nota = round(min(sum(ns) / len(ns), min(ns) + 2, t), 1)
    grave_ia = any(p.get("gravedad") == "grave" for p in rev.get("problemas", []))
    return dict(nota=nota, techo=t, cumple=nota >= 8 and not graves and not grave_ia)

def arreglo_por_reglas(g, arte, graves):
    """Correcciones de camara sin IA para los fallos medidos (se aplican si Gemini no toca esa escena)."""
    esc = {e["id"]: e for e in g["escenas"]}; ya = {e["id"]: e for e in (arte or {}).get("escenas", [])}; out = []
    por = {}
    for i, t in graves: por.setdefault(i, []).append(t)
    for i, ts in por.items():
        c = dict(esc[i]["camara"], **ya.get(i, {})); d = dict(id=i); tx = " ".join(ts)
        if "pequeno" in tx: d["plano"] = {"general": "medio", "medio": "detalle"}.get(c["plano"], "detalle")
        elif "cortado" in tx: d["plano"] = {"detalle": "medio", "medio": "general"}.get(c["plano"], "general")
        elif "tapado" in tx or "detras del titular" in tx: d["elevacion"] = min(ELEVACION[1], (ya.get(i, {}).get("elevacion") or 34) + 10)
        if len(d) > 1: out.append(d)
    return out
