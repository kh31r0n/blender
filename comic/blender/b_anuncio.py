# ESTILO ANUNCIO en Blender (agente_comic.py, estilo 'anuncio'):
#   escena:    blender -b --factory-startup -P b_anuncio.py -- --etapa escena --proyecto DIR --salida DIR/01_escena.blend [--previa PNG]
#              ambiente del tema (tema_<tema>.py), los productos de productos.json (producto_3d.py) en bodegon, decorado
#   animacion: blender -b DIR/01_escena.blend -P b_anuncio.py -- --etapa animacion --proyecto DIR --salida DIR/04_animacion.blend
#              camara por escena (plano, movimiento, objetivo, enfoque) al ritmo de tiempos.json y efectos (posar, gota,
#              ondas, destellos, girar)
# Imprime «INFORME {json}» como las demas etapas.
import importlib, json, math, os, random, sys
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI); sys.path.insert(0, os.path.dirname(AQUI))
import bpy
from mathutils import Vector, Matrix, Euler
import gp_base as GB
import comic_parametros as CP
import producto_3d as P3

COMIC = os.path.dirname(AQUI)

def tema_mod(params):
    return importlib.import_module("tema_" + (params.get("tema") or "playa"))

def leer(ruta):
    with open(ruta, encoding="utf-8") as f: return json.load(f)

# ---------------------------------------------------------------- bodegon
def bodegon(prods, protagonista=None, semilla=5):
    """Posiciones (x, y, giro) de los productos: el protagonista delante en el centro; los demas en piramide por
    alturas detras y a los lados, en arco hacia la camara (-Y). prods = [(id, info)]; info de producto_3d.construir."""
    rnd = random.Random(semilla)
    if not prods: return {}
    info = dict(prods)
    hero = protagonista if protagonista in info else prods[0][0]
    if len(prods) == 1: return {hero: (0.0, 0.0, math.radians(rnd.uniform(-6, 6)))}
    resto = sorted([p for p in info if p != hero], key=lambda p: -info[p]["alto"])
    # piramide: el mas alto en el centro, luego alternando izquierda y derecha
    fila = [resto[0]]
    for i, p in enumerate(resto[1:]):
        if i % 2 == 0: fila.insert(0, p)
        else: fila.append(p)
    hueco = 0.012 + 0.12 * sum(info[p]["ancho"] for p in info) / len(info)
    anchos = [info[p]["ancho"] for p in fila]; total = sum(anchos) + hueco * (len(fila) - 1)
    pos = {}; x = -total / 2; centro = (len(fila) - 1) / 2
    prof_hero = info[hero]["fondo"]
    for i, p in enumerate(fila):
        cx = x + anchos[i] / 2; x += anchos[i] + hueco
        d = abs(i - centro)
        y = prof_hero * 0.55 + max(info[q]["fondo"] for q in fila) * 0.5 + 0.01 - 0.018 * d * d
        giro = -math.copysign(math.radians(9 * min(d, 2)), i - centro) if d else 0.0
        pos[p] = (cx, y, giro + math.radians(rnd.uniform(-4, 4)))
    pos[hero] = (0.0, -0.012, math.radians(rnd.uniform(-5, 5)))
    return pos

def huecos_decorado(pos, info, n=7, semilla=9):
    """Sitios libres para conchas y piedras alrededor del bodegon: delante a los lados (sin tapar al protagonista),
    a los lados y detras. Devuelve [(x, y, radio_libre, rol)]."""
    rnd = random.Random(semilla)
    xs = [p[0] for p in pos.values()]; ys = [p[1] for p in pos.values()]
    r = {k: max(info[k]["ancho"], info[k]["fondo"]) / 2 for k in pos}
    x0 = min(pos[k][0] - r[k] for k in pos); x1 = max(pos[k][0] + r[k] for k in pos)
    y0 = min(pos[k][1] - r[k] for k in pos); y1 = max(pos[k][1] + r[k] for k in pos)
    w = x1 - x0; esc = max(0.06, max(info[k]["alto"] for k in pos))
    cx = (x0 + x1) / 2
    cand = [(x0 + 0.05 * w, y0 - 0.32 * esc, "delante"), (x1 - 0.02 * w, y0 - 0.22 * esc, "delante"),
            (x0 - 0.12 * esc, y1 - 0.25 * esc, "lado"), (x1 + 0.14 * esc, y1 - 0.12 * esc, "lado"),
            (cx - 0.3 * w, y1 + 0.3 * esc, "detras"), (cx + 0.25 * w, y1 + 0.45 * esc, "detras"),
            (cx + 0.12 * w, y0 - 0.62 * esc, "delante")]
    out = []
    for x, y, rol in cand[:n]:
        x += rnd.uniform(-0.04, 0.04) * esc; y += rnd.uniform(-0.04, 0.04) * esc
        libre = min([math.hypot(x - pos[k][0], y - pos[k][1]) - r[k] for k in pos] + [0.06])
        if libre > 0.008: out.append((x, y, libre, rol))
    return out

def construir_escena(dirp, params, previa=None):
    import anuncio as AN
    T = tema_mod(params)
    GB.limpiar_escena()
    sc = bpy.context.scene; GB.configurar_escena(params, sc)
    col = bpy.data.collections.new("Anuncio"); sc.collection.children.link(col)
    rutas = AN.rutas(params)
    T.mundo(sc, rutas.get("hdri"), rutas.get("cielo"))
    T.arena(col, rutas.get("arena")); agua = T.agua(col); T.sol(col)
    if getattr(T, "fisica_activa", lambda: False)(): T.oleaje(agua)
    lista = leer(os.path.join(dirp, "productos.json"))["productos"]
    g = leer(os.path.join(dirp, "guion.json")) if os.path.exists(os.path.join(dirp, "guion.json")) else {}
    usados = g.get("productos") or [p["id"] for p in lista]
    prods = []; raices = {}
    for p in lista:
        if p["id"] not in usados: continue
        carpeta = os.path.join(COMIC, p["carpeta"]); f = leer(os.path.join(carpeta, "producto.json"))
        f = dict(f, id=p["id"])
        raiz, info = P3.construir(f, carpeta, col, nombre=p["id"])
        prods.append((p["id"], info)); raices[p["id"]] = raiz
    pos = bodegon(prods, g.get("protagonista"))
    info = dict(prods)
    for k, (x, y, giro) in pos.items():
        raices[k].location = (x, y, 0.0); raices[k].rotation_euler = (0, 0, giro)
        raices[k]["base"] = [x, y, 0.0]; raices[k]["giro"] = giro
    deco = T.decorado(col, rutas, huecos_decorado(pos, info)) if pos else []
    if hasattr(T, "fondo"): deco += T.fondo(col, rutas)
    # camara por defecto: plano general del bodegon
    cd = bpy.data.cameras.new("Camara"); cam = bpy.data.objects.new("Camara", cd); col.objects.link(cam); sc.camera = cam
    cd.lens = 50; cd.sensor_width = 36; cd.clip_start = 0.005; cd.clip_end = 200
    caja = caja_bodegon(raices, info)
    cj, centro, _ = objetivo_de("set", {k: dict(info[k], pos=list(pos[k])) for k in pos}, caja)
    v = vista(cj, centro, "general", params)
    cam.location = v["loc"]; cam.rotation_euler = (v["mira"] - v["loc"]).to_track_quat('-Z', 'Y').to_euler()
    cd.lens = v["lente"]; cd.dof.use_dof = True; cd.dof.focus_distance = v["dist"]; cd.dof.aperture_fstop = v["fstop"]
    T.render(sc, params.get("calidad", "final"))
    sc["anuncio"] = json.dumps(dict(productos={k: dict(info[k], pos=list(pos[k])) for k in pos}, caja=caja))
    informe = dict(productos=list(pos), decorado=len(deco), ondas=T.N_ONDAS)
    if previa:
        sc.frame_set(1); GB.render_fotograma(previa, 1, sc); informe["previa"] = previa
    return informe

def caja_bodegon(raices, info):
    pts = []
    for k, r in raices.items():
        x, y, _ = r.location; a = info[k]
        pts += [(x - a["ancho"] / 2, y - a["fondo"] / 2, 0), (x + a["ancho"] / 2, y + a["fondo"] / 2, a["alto"])]
    mn = [min(p[i] for p in pts) for i in range(3)]; mx = [max(p[i] for p in pts) for i in range(3)]
    return dict(min=mn, max=mx)

# ---------------------------------------------------------------- camara
PLANOS = {   # plano: (fraccion del alto del cuadro que ocupa el objetivo, elevacion en grados, lente mm, f-stop)
    "macro": (0.92, 7.0, 100, 2.8), "detalle": (0.74, 11.0, 85, 2.8), "medio": (0.75, 14.0, 65, 4.0),
    "general": (0.85, 20.0, 50, 5.6), "cenital": (0.72, 76.0, 50, 6.3)}
# movimiento: (azimut ini, fin) en grados, (elevacion +ini, +fin), (distancia x ini, x fin), deslizamiento lateral (ini, fin)
# en fracciones del ancho del objetivo
MOVIMIENTOS = {
    "acercar": ((0, 0), (0, -1), (1.2, 0.93), (0, 0)), "alejar": ((0, 0), (-1, 1), (0.93, 1.2), (0, 0)),
    "orbita": ((-20, 20), (0, 0), (1.0, 1.0), (0, 0)), "deslizar": ((0, 0), (0, 0), (1.0, 1.0), (-0.35, 0.35)),
    "elevar": ((0, 0), (-6, 12), (1.02, 1.0), (0, 0)), "revelar": ((0, 0), (0, 0), (1.06, 0.97), (0, 0)),
    "fijo": ((0, 0), (0, 0), (1.0, 0.985), (0, 0))}

def objetivo_de(obj, prods, caja, protagonista=None):
    """Caja {min, max}, punto de mira y punto de enfoque del objetivo de la escena: un producto, el bodegon ('set') o el
    agua de delante del protagonista (el producto entero al fondo, desenfocado, y el enfoque en el agua)."""
    if obj in prods:
        p = prods[obj]; x, y, _ = p["pos"]; a, f, h = p["ancho"], p["fondo"], p["alto"]
        c = dict(min=[x - a / 2, y - f / 2, 0.0], max=[x + a / 2, y + f / 2, h])
        return c, Vector((x, y, h * 0.5)), Vector((x, y, h * 0.5))
    if obj == "agua":
        k = protagonista if protagonista in prods else next(iter(prods))
        p = prods[k]; x, y, _ = p["pos"]; a, f, h = p["ancho"], p["fondo"], p["alto"]
        yf = y - f / 2 - max(0.03, h * 0.35)
        c = dict(min=[x - a / 2, yf, 0.0], max=[x + a / 2, y + f / 2, h])
        return c, Vector((x, y - f * 0.6, h * 0.32)), Vector((x + a * 0.2, yf, 0.004))
    mn, mx = Vector(caja["min"]), Vector(caja["max"])
    m = Vector(((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, (mx.z - mn.z) * 0.42))
    return caja, m, m

def vista(caja, mira, plano, params, az=0.0, elev_extra=0.0, mult=1.0, lateral=0.0, frac=None):
    """Posicion de la camara, punto de mira, lente, distancia y f-stop para encuadrar la caja con el plano dado."""
    fr0, e, lente, fst = PLANOS[plano]; frac = frac or fr0
    if plano == "cenital": elev_extra = max(-10.0, min(4.0, elev_extra))     # no pasar de la vertical
    mn, mx = Vector(caja["min"]), Vector(caja["max"])
    w, h, _ = CP.resolucion(params); asp = h / w                       # > 1 en vertical
    alto, ancho, hondo = mx.z - mn.z, mx.x - mn.x, mx.y - mn.y
    # productos pequenos en vertical: se encuadra por el alto; el ancho del set solo cuenta a medias (puede salirse un
    # poco por los lados) para que los productos se vean GRANDES
    tam = max(hondo, ancho * asp) if plano == "cenital" else max(alto, ancho * asp * 0.5)
    sensor = 36.0
    visible = tam / frac                                             # alto visible del cuadro (m)
    mayor = visible if asp >= 1 else visible / asp
    dist = mayor * lente / sensor * mult
    el = math.radians(e + elev_extra); a = math.radians(az)
    dirc = Vector((math.sin(a) * math.cos(el), -math.cos(a) * math.cos(el), math.sin(el)))
    derecha = Vector((math.cos(a), math.sin(a), 0.0))
    m = mira + derecha * (lateral * max(ancho, 0.03))
    loc = m + dirc * dist
    nivel = CP.tema_anuncio(params)["agua"]["nivel"] if "agua" in CP.tema_anuncio(params) else 0.0
    if loc.z < nivel + 0.012: loc.z = nivel + 0.012                  # nunca bajo el agua
    return dict(loc=loc, mira=m, lente=lente, dist=(loc - m).length, fstop=fst)

def _corta(a, b, cajas, margen=0.004):
    """True si el segmento a-b atraviesa alguna caja (AABB) de la lista."""
    for c in cajas:
        t0, t1 = 0.0, 1.0; d = b - a; ok = True
        for i in range(3):
            lo, hi = c["min"][i] - margen, c["max"][i] + margen
            if abs(d[i]) < 1e-9:
                if a[i] < lo or a[i] > hi: ok = False; break
                continue
            u0, u1 = (lo - a[i]) / d[i], (hi - a[i]) / d[i]
            if u0 > u1: u0, u1 = u1, u0
            t0, t1 = max(t0, u0), min(t1, u1)
            if t0 > t1: ok = False; break
        if ok: return True
    return False

def _cajas_prods(prods, excluir=()):
    out = []
    for k, p in prods.items():
        if k in excluir: continue
        x, y, _ = p["pos"]; out.append(dict(min=[x - p["ancho"] / 2, y - p["fondo"] / 2, 0.0], max=[x + p["ancho"] / 2, y + p["fondo"] / 2, p["alto"]]))
    return out

def claves(fc_dict, f, valores, corte=False):
    """Acumula claves: fc_dict[(ruta, indice)] = [(frame, valor, 'BEZIER'|'CONSTANT')]."""
    for (ruta, i), v in valores.items():
        fc_dict.setdefault((ruta, i), []).append((f, v, 'CONSTANT' if corte else 'BEZIER'))

def aplicar_claves(id_, fc_dict, suavidad=0.4):
    """Crea las curvas y pone manijas de entrada y salida suaves dentro de cada escena (sin sobrepasar)."""
    for (ruta, i), cl in fc_dict.items():
        fc = GB.curva(id_, ruta, i, cl)
        kp = fc.keyframe_points
        for k in range(len(kp) - 1):
            a, b = kp[k], kp[k + 1]
            if a.interpolation != 'BEZIER': continue
            df = (b.co.x - a.co.x) / 3; dv = (b.co.y - a.co.y) * suavidad / 3
            a.handle_right_type = 'FREE'; b.handle_left_type = 'FREE'
            a.handle_right = (a.co.x + df, a.co.y + dv); b.handle_left = (b.co.x - df, b.co.y - dv)
        fc.update()

def animar(dirp, params, sc, nombre_blend="04_animacion"):
    """Camara, enfoque y efectos de cada escena del guion al ritmo de tiempos.json."""
    T = tema_mod(params)
    g = leer(os.path.join(dirp, "guion.json")); t = leer(os.path.join(dirp, "tiempos.json"))
    info = json.loads(sc["anuncio"]); prods, caja = info["productos"], info["caja"]
    sc.frame_start = 1; sc.frame_end = t["frame_fin"]; sc.render.fps = t["fps"]
    cam = sc.camera; cd = cam.data; col = bpy.data.collections["Anuncio"]
    mira = bpy.data.objects.new("Mira", None); col.objects.link(mira)
    foco = bpy.data.objects.new("Foco", None); col.objects.link(foco)
    for c in list(cam.constraints): cam.constraints.remove(c)
    tr = cam.constraints.new('TRACK_TO'); tr.target = mira; tr.track_axis = 'TRACK_NEGATIVE_Z'; tr.up_axis = 'UP_Y'
    cd.dof.use_dof = True; cd.dof.focus_object = foco
    agua = bpy.data.objects.get("Agua"); onda = [0]
    rnd = random.Random(11)
    k_cam, k_mira, k_foco, k_lente = {}, {}, {}, {}
    escenas = {e["id"]: e for e in g["escenas"]}
    deco = [o for o in col.objects if o.name.startswith("Decorado") or o.name.startswith("Piedra")]
    az_prev = None; inf_esc = []
    for te in t["escenas"]:
        e = escenas[te["id"]]; f0, f1 = te["inicio"], te["fin"] - 1
        obj = "set" if e["plano"] == "cenital" else e["objetivo"]        # el cenital de un solo frasco es un disco
        cj, centro, punto_foco = objetivo_de(obj, prods, caja, g.get("protagonista"))
        fr = 0.82 if obj == "agua" else None                              # el protagonista entero, al fondo
        f_agua = 3.5 if obj == "agua" else None                           # y reconocible (menos desenfoque)
        (a0, a1), (e0, e1), (m0, m1), (l0, l1) = MOVIMIENTOS[e["movimiento"]]
        # azimut base: variado entre escenas seguidas y con la linea de vista libre (ningun otro producto delante)
        # azimut: distinto del de la escena anterior (al menos 14 grados) y con la vista libre
        cand = [rnd.uniform(-28, 28) for _ in range(6)] + [s * d for d in (36, 50) for s in (1, -1)]
        if az_prev is not None: cand = [x for x in cand if abs(x - az_prev) >= 14] or cand
        cajas = _cajas_prods(prods, excluir=(obj,)) if obj in prods else []
        base = cand[0]
        for az in cand:
            v = vista(cj, centro, e["plano"], params, az + (a0 + a1) / 2, (e0 + e1) / 2, (m0 + m1) / 2, frac=fr)
            if not _corta(v["loc"], centro, cajas): base = az; break
        az_prev = base
        v0 = vista(cj, centro, e["plano"], params, base + a0, e0, m0, l0, frac=fr)
        v1 = vista(cj, centro, e["plano"], params, base + a1, e1, m1, l1, frac=fr)
        # el texto arriba baja el objetivo en el cuadro (shift_y > 0) y abajo lo sube; la cartela del cierre va abajo
        desplaza = -0.08 if e["proposito"] == "cierre" else ({"arriba": 0.1, "abajo": -0.07}.get(e["posicion"], 0.0) if e["titular"] else 0.0)
        for f, v, corte in ((f0, v0, False), (f1, v1, True)):
            claves(k_cam, f, {("location", i): v["loc"][i] for i in range(3)}, corte)
            claves(k_mira, f, {("location", i): v["mira"][i] for i in range(3)}, corte)
            claves(k_lente, f, {("lens", 0): v["lente"], ("dof.aperture_fstop", 0): f_agua or v["fstop"], ("shift_y", 0): desplaza}, True)
        # enfoque: al objetivo; 'revelar' empieza en el decorado mas cercano a la camara y pasa al objetivo
        lat0, lat1 = v0["mira"] - centro, v1["mira"] - centro
        fo0, fo1 = punto_foco + lat0, punto_foco + lat1
        if e["movimiento"] == "revelar" and deco:
            cerca = min(deco, key=lambda o: (o.location - v0["loc"]).length)
            if (cerca.location - v0["loc"]).length < (v0["mira"] - v0["loc"]).length * 0.8: fo0 = cerca.location.copy()
        rev_foco = fo0
        claves(k_foco, f0, {("location", i): fo0[i] for i in range(3)})
        if e["movimiento"] == "revelar":
            claves(k_foco, f0 + int((f1 - f0) * 0.15), {("location", i): rev_foco[i] for i in range(3)})
            claves(k_foco, f0 + int((f1 - f0) * 0.55), {("location", i): (punto_foco + lat0)[i] for i in range(3)})
        claves(k_foco, f1, {("location", i): fo1[i] for i in range(3)}, True)
        inf_esc.append(dict(id=e["id"], plano=e["plano"], mov=e["movimiento"], az=round(base, 1), dist=round(v0["dist"], 3)))
        for ef in e["efectos"]:
            efecto(ef, e, te, prods, sc, agua, onda, col)
    if agua and T.fisica_activa():
        inf_ondas = fisica_ondas(T, agua, prods, col, nombre_blend)
    if OLAS and hasattr(T, "ola_mantaflow"):
        llega, fin = OLAS[0]; antes = int((T.TEMA.get("ola") or {}).get("antes", 8))
        efectores = []
        for k in prods:
            raiz = bpy.data.objects.get(k)
            for ob in (raiz.children if raiz else []):
                if ob.type == 'MESH' and not ob.name.endswith(("liquido", "pipeta", "boquilla")): efectores.append(ob)
        T.ola_mantaflow(col, efectores, caja, max(1, llega - antes), fin + 2, nombre_blend)
    aplicar_claves(cam, k_cam); aplicar_claves(mira, k_mira); aplicar_claves(foco, k_foco)
    aplicar_claves(cd, k_lente)
    # pulso de mano: un temblor minimo en la mira (vida, sin marear)
    for i in range(3):
        fc = GB.channelbag(mira).fcurves.find("location", index=i)
        if fc:
            mod = fc.modifiers.new('NOISE'); mod.scale = 38.0; mod.strength = 0.0016; mod.phase = 7.0 * i
    return dict(escenas=inf_esc, ondas=onda[0], fotogramas=t["frame_fin"],
                ondas_fisicas=dict(zip(("impulsos", "obstaculos"), inf_ondas)) if agua and T.fisica_activa() else None)

IMPULSOS = []          # los rellena efecto(): gotas y toques (los productos que se posan, en fisica_ondas)
OLAS = []              # efecto 'ola': (fotograma de llegada a los productos, ultimo fotograma de la escena)

def fisica_ondas(T, agua, prods, col, nombre_blend):
    """Ondas fisicas (zona de simulacion de Geometry Nodes): impulsos de gotas, toques y productos que se posan (anillo
    del tamano de su huella), y los productos como obstaculos (desde que tocan el agua)."""
    o = T.TEMA["agua"].get("ondas") or {}
    imp = [dict(d, amp=o.get(d["tipo"], -0.0015), dur=o.get("dur_gota", 8), periodo=o.get("periodo_gota", 4)) for d in IMPULSOS]
    obs = []
    for k, p in prods.items():
        x, y, _ = p["pos"]; r = max(p["ancho"], p["fondo"]) / 2
        raiz = bpy.data.objects.get(k); posa = raiz.get("posa") if raiz else None
        obs.append(dict(pos=(x, y, 0.0), radio=r * 0.92, desde=float(posa) if posa else 0.0))
        if posa: imp.append(dict(pos=(x, y, 0.0), f=float(posa), amp=o.get("posar", -0.0025), radio=r * 1.05, ancho=0.006,
                                 dur=o.get("dur_posar", 14), periodo=o.get("periodo_posar", 5)))
    T.ondas_fisicas(agua, col, imp, obs, nombre_blend)
    return len(imp), len(obs)

def efecto(ef, e, te, prods, sc, agua, onda, col):
    """Efectos del anuncio sobre el producto ef['producto'] en el momento ef['momento'] de la escena."""
    import tema_playa as TP
    fps = sc.render.fps; f0, f1 = te["inicio"], te["fin"] - 1
    fm = int(round(f0 + (f1 - f0) * ef["momento"]))
    p = prods.get(ef["producto"]); raiz = bpy.data.objects.get(ef["producto"])
    if not p or not raiz: return
    x, y, giro = p["pos"]
    fisica = TP.fisica_activa()
    def ondas_en(xx, yy, f, amp):
        if fisica: return                                          # las abre la simulacion de ondas (IMPULSOS)
        if agua and TP.poner_onda(agua, onda[0], xx, yy, f, amp): onda[0] += 1
    if ef["tipo"] == "posar":
        fc_ = max(fm, f0 + int(0.45 * fps))
        GB.curva(raiz, "location", 2, [(f0 - 1, 0.0, 'CONSTANT'), (f0, p["alto"] * 0.4, 'BEZIER'), (fc_, 0.0, 'BEZIER')], reemplazar=False)
        raiz["posa"] = fc_                                            # se posa en fc_: impulso de ondas y obstaculo desde ahi
        ondas_en(x, y, fc_ - 1, 1.3)
    elif ef["tipo"] == "girar":
        GB.curva(raiz, "rotation_euler", 2, [(f0, giro, 'BEZIER'), (f1, giro + math.radians(32), 'CONSTANT'), (f1 + 1, giro, 'CONSTANT')], reemplazar=False)
    elif ef["tipo"] == "ondas":
        ondas_en(x, y, fm, 1.0)
        if fisica: IMPULSOS.append(dict(pos=(x + p["ancho"] * 0.7, y - p["fondo"] * 0.6, 0.0), f=fm, tipo="toque", radio=0.0, ancho=0.006))
    elif ef["tipo"] == "gota":
        xg, yg = x + p["ancho"] * 0.62, y - p["fondo"] * 0.75
        nivel = CP.tema_anuncio({}).get("agua", {}).get("nivel", 0.0)
        caida = 0.24; tf = math.sqrt(2 * caida / 9.8); nf = max(3, int(round(tf * fps)))
        fc_ = max(fm, f0 + nf + 2)
        import bmesh
        bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=16, radius=0.0024)
        me = bpy.data.meshes.new("Gota"); bm.to_mesh(me); bm.free(); me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
        gota = bpy.data.objects.new(f"Gota {e['id']}", me); col.objects.link(gota); gota.scale = (1, 1, 1.35)
        me.materials.append(bpy.data.materials.get("Playa agua"))
        gota.location = (xg, yg, nivel + caida)
        pasos = [(fc_ - nf + k, nivel + caida * (1 - (k / nf) ** 2)) for k in range(nf + 1)]
        GB.curva(gota, "location", 2, [(f, z, 'LINEAR') for f, z in pasos])
        if fisica: IMPULSOS.append(dict(pos=(xg, yg, 0.0), f=fc_, tipo="gota", radio=0.0, ancho=0.004))
        GB.curva(gota, "hide_render", 0, [(1, 1, 'CONSTANT'), (fc_ - nf, 0, 'CONSTANT'), (fc_ + 1, 1, 'CONSTANT')])
        ondas_en(xg, yg, fc_, 1.5)
    elif ef["tipo"] == "ola":
        OLAS.append((max(f0 + 4, fm), f1))
    elif ef["tipo"] == "destellos":
        m = bpy.data.materials.get("Playa agua")
        bump = next((n for n in m.node_tree.nodes if n.type == 'BUMP'), None) if m else None
        if bump:
            s = bump.inputs["Strength"]
            GB.curva(m.node_tree, f'nodes["{bump.name}"].inputs[0].default_value', 0,
                     [(f0 - 1, 0.6, 'CONSTANT'), (f0, 0.6, 'BEZIER'), (fm + int(0.6 * fps), 1.6, 'BEZIER'), (f1, 1.6, 'CONSTANT'), (f1 + 1, 0.6, 'CONSTANT')], reemplazar=False)

def limpiar_cache_ola(blend):
    """La simulacion de la ola guarda tambien su estado (rejillas y particulas FLIP: la mayor parte de la cache); el
    render solo lee la malla y las particulas de espuma, asi que el estado se borra."""
    import shutil
    d = os.path.join(os.path.dirname(blend), f"blendcache_{os.path.splitext(os.path.basename(blend))[0]}", "ola", "data")
    if os.path.isdir(d) and os.environ.get("COMIC_OLA_CONSERVAR_DATOS") != "1": shutil.rmtree(d)

# ---------------------------------------------------------------- main
def main():
    a = GB.argumentos(); dirp = a["proyecto"]
    proy, params = GB.proyecto(dirp)
    if a.get("calidad"): params["calidad"] = a["calidad"]
    if a.get("etapa") == "escena":
        inf = construir_escena(dirp, params, a.get("previa"))
    elif a.get("etapa") == "animacion":
        sc = bpy.context.scene; T = tema_mod(params)
        nombre = os.path.splitext(os.path.basename(a.get("salida") or "04_animacion.blend"))[0]
        IMPULSOS.clear(); OLAS.clear()
        inf = animar(dirp, params, sc, nombre)
        T.render(sc, params.get("calidad", "final"))
        agua = bpy.data.objects.get("Agua")
        if getattr(T, "fisica_activa", lambda: False)() and a.get("salida") and agua:
            GB.guardar(a["salida"])                    # el horneado va junto al .blend (ruta relativa): primero se guarda
            import time as _t; t0 = _t.time()
            inf["horneado"] = str(T.hornear(sc, agua)); inf["horneado_s"] = round(_t.time() - t0, 1)
        dom = bpy.data.objects.get("Ola dominio")
        if dom and a.get("salida"):
            GB.guardar(a["salida"])
            import time as _t; t0 = _t.time()
            inf["ola"] = str(T.hornear_ola(sc, dom)); inf["ola_s"] = round(_t.time() - t0, 1)
            limpiar_cache_ola(a["salida"])
    else:
        raise SystemExit(f"etapa desconocida: {a.get('etapa')}")
    if a.get("salida"): GB.guardar(a["salida"])
    print("INFORME " + json.dumps(inf, ensure_ascii=False))

if __name__ == "__main__":
    main()
