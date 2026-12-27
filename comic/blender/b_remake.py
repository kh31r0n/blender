# ESTILO REMAKE, lado Blender. Etapas:
#   fichas  (con el .blend de Mecabricks abierto): retrato de frente de cada figura -> PNG (para el reparto de Gemini)
#   blender -b FIGURAS.blend -P b_remake.py -- --etapa fichas --salida CARPETA [--figuras A,B,...]
import json, math, os, random, sys, time
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI); sys.path.insert(0, os.path.dirname(AQUI))
import bpy
from mathutils import Vector

REPO_LIPSYNC = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "lipsync_lego")

def args():
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    d = {}
    for i, x in enumerate(a):
        if x.startswith("--"): d[x[2:]] = a[i + 1] if i + 1 < len(a) and not a[i + 1].startswith("--") else True
    return d

def mecabricks():
    """Modulo del adaptador mecabricks de LipSync LEGO (desde el repo)."""
    import importlib
    if REPO_LIPSYNC not in sys.path: sys.path.insert(0, REPO_LIPSYNC)
    return importlib.import_module("lipsync_lego.adaptadores.mecabricks")

def frente_cara(cabeza):
    """Direccion horizontal (mundo) hacia la que mira la cara impresa de una cabeza de Mecabricks: la de la boca (o la de
    la boca que pone LipSync), por la tinta del decal. Si no se encuentra, el eje Z local (frente de Mecabricks)."""
    MB = mecabricks()
    try:
        m = MB.Mecabricks(cabeza).preparado()
        if m is not None: p = Vector(json.loads(m["lipsync_info"])["punto"])
        else:
            _, slot = MB.material_original(cabeza)
            gn, tex, uvn = MB.buscar_decal(slot.material)
            info, _ = MB.localizar_boca(cabeza, tex.image, uvn.uv_map)
            p = Vector(info["punto"])
        n = Vector((p.x, 0.0, p.z))
    except Exception as e:
        print("b_remake: sin cara para", cabeza.name, e); n = Vector((0, 0, 1))
    w = cabeza.matrix_world.to_3x3() @ n; w.z = 0.0
    return w.normalized() if w.length > 1e-6 else Vector((0, -1, 0))

def piezas_de(fig):
    return [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith(fig + "_")]

def caja(obs):
    pts = [o.matrix_world @ Vector(c) for o in obs for c in o.bound_box]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return lo, hi

def mirar(ob, objetivo):
    ob.rotation_euler = (Vector(objetivo) - ob.location).to_track_quat('-Z', 'Y').to_euler()

def etapa_fichas(a):
    salida = a["salida"]; os.makedirs(salida, exist_ok=True)
    figs = a.get("figuras", "Barbudo,Chaleco,Cicatriz,Panuelo,TunicaBlanca").split(",")
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_EEVEE'; sc.render.resolution_x, sc.render.resolution_y = 480, 720
    sc.render.film_transparent = False
    w = sc.world or bpy.data.worlds.new("Mundo"); sc.world = w
    bg = next((n for n in w.node_tree.nodes if n.type == 'BACKGROUND'), None) if w.node_tree else None
    if bg: bg.inputs["Color"].default_value = (0.55, 0.55, 0.55, 1); bg.inputs["Strength"].default_value = 0.6
    cd = bpy.data.cameras.new("F_cam"); cd.lens = 85; cam = bpy.data.objects.new("F_cam", cd); sc.collection.objects.link(cam); sc.camera = cam
    luces = []
    for nombre, e in (("F_principal", 90), ("F_relleno", 35)):
        ld = bpy.data.lights.new(nombre, 'AREA'); ld.energy = e; ld.size = 3
        o = bpy.data.objects.new(nombre, ld); sc.collection.objects.link(o); luces.append(o)
    todas = {f: piezas_de(f) for f in figs}
    out = {}
    for f in figs:
        for g, obs in todas.items():
            for o in obs: o.hide_render = g != f
        lo, hi = caja(todas[f]); c = (lo + hi) / 2; alto = hi.z - lo.z
        n = frente_cara(bpy.data.objects[f"{f}_cabeza"])
        lado = Vector((n.y, -n.x, 0))
        cam.location = c + n * alto * 3.3 + Vector((0, 0, alto * 0.08)); mirar(cam, c)
        luces[0].location = c + n * alto * 2 + lado * alto * 1.2 + Vector((0, 0, alto * 1.6)); mirar(luces[0], c)
        luces[1].location = c + n * alto * 2 - lado * alto * 1.5 + Vector((0, 0, alto * 0.5)); mirar(luces[1], c)
        ruta = os.path.join(salida, f"figura_{f}.png"); sc.render.filepath = ruta
        bpy.ops.render.render(write_still=True); out[f] = ruta
    return dict(fichas=out)

# ------------------------------------------------------------------ escena: atrio, personajes y multitud
def leer(ruta):
    with open(ruta, encoding="utf-8") as f: return json.load(f)

def yaw_hacia(x0, y0, x1, y1): return math.degrees(math.atan2(x1 - x0, -(y1 - y0)))     # yaw 0 = mirando a -Y

def traer_mecabricks(blend, fig, coleccion):
    """Anade (append) el rig y las piezas de una figura del .blend de Mecabricks; pose neutra. El archivo no se toca."""
    with bpy.data.libraries.load(blend, link=False) as (src, dst):
        dst.objects = [n for n in src.objects if n == f"RIG_{fig}" or n.startswith(fig + "_")]
    obs = [o for o in dst.objects if o is not None]
    for o in obs:
        if o.name not in coleccion.objects: coleccion.objects.link(o)
    rig = next(o for o in obs if o.type == 'ARMATURE')
    for pb in rig.pose.bones:
        pb.location = (0, 0, 0); pb.rotation_quaternion = (1, 0, 0, 0); pb.rotation_euler = (0, 0, 0); pb.scale = (1, 1, 1)
    rig["figura_mecabricks"] = fig
    return rig

def spec_ldraw(L):
    import b_parabola as BP
    d = dict(L); d.setdefault("manto", "ninguno"); d.setdefault("color_manto", "tan"); d.setdefault("objeto", "ninguno")
    return BP.spec_de(d)

def variante_multitud(rnd):
    import comic_parametros as CP
    edad = rnd.choice(["joven", "adulto", "adulto", "mayor"]); mujer = rnd.random() < 0.45
    pieles = list(CP.PIELES_LDRAW)
    ropa = rnd.choice(["tan", "tan_oscuro", "marron_rojizo", "marron_oscuro", "blanco", "gris_claro", "verde_arena", "azul_arena",
                       "verde_oliva", "rojo_oscuro", "azul_oscuro", "naranja_oscuro", "amarillo_claro"])
    tocado = rnd.choice(["tela", "capucha", "ninguno", "tela"] if mujer else ["ninguno", "ninguno", "tela", "capucha"])
    pelo = "ninguno" if tocado != "ninguno" else rnd.choice(["corto", "despeinado", "largo_liso", "media_melena", "rizos_largos"])
    cara = "vacia" if mujer else {"joven": rnd.choice(["vacia", "barba_corta"]), "adulto": rnd.choice(["barba_corta", "barba_oscura"]),
                                  "mayor": rnd.choice(["barba_gris", "barba_blanca", "arrugas"])}[edad]
    if tocado == "capucha": pieles = [p for p in pieles if p != "marron_rojizo"]      # la capucha oscurece: sin piel muy oscura
    return dict(edad=edad, piel=rnd.choice(pieles), ropa=ropa, piernas="tunica" if rnd.random() < 0.7 else "piernas",
                color_piernas=rnd.choice([ropa, "tan", "marron_oscuro", "tan_oscuro"]), tocado=tocado,
                color_tocado=rnd.choice(["blanco", "tan", "rojo_oscuro", "azul_arena", "naranja_oscuro", "marron_rojizo", "gris_claro"]),
                pelo=pelo, color_pelo=rnd.choice(["negro", "marron_oscuro", "negro", "gris"] if edad != "mayor" else ["gris", "blanco"]),
                cara=cara)

def multitud(puesta, atrio, rnd, n_variantes=16, maximo=700, sep=1.75, radio_max=24.0):
    """Variantes LDraw (coleccion excluida del render) e instancias de coleccion mirando al centro."""
    import minifig as MF
    sc = bpy.context.scene
    raiz = bpy.data.collections.new("Multitud prototipos"); sc.collection.children.link(raiz)
    variantes = []
    for k in range(n_variantes):
        col = bpy.data.collections.new(f"Multitud {k:02d}"); raiz.children.link(col)
        rig = MF.crear_minifig(f"multitud_{k:02d}", spec_ldraw(variante_multitud(rnd)), coleccion=col)
        MF.posar(rig, brazo_R=rnd.uniform(-14, 6), brazo_L=rnd.uniform(-14, 6), cabeza_y=rnd.uniform(-12, 12))
        MF.poner_cara(MF.cara_de(rig), rnd.choice(["neutral", "neutral", "alegre", "sorprendido", "triste"]), 0)
        variantes.append(col)
    bpy.context.view_layer.layer_collection.children[raiz.name].exclude = True
    pj = puesta["personajes"]; m = puesta["multitud"]; jes = pj[0]
    lim = atrio["limites"]; out = bpy.data.collections.new("Multitud"); sc.collection.children.link(out)
    cand = []
    paso_y = sep * math.sqrt(3) / 2
    for j in range(-40, 41):
        for i in range(-40, 41):
            x = (i + 0.5 * (j % 2)) * sep + rnd.uniform(-0.3, 0.3); y = j * paso_y + rnd.uniform(-0.3, 0.3)
            r = math.hypot(x - jes["x"], y - jes["y"])
            if r < m["radio_min"] or r > max(m["radio_max"], radio_max): continue
            if not (lim["x0"] + 3 < x < lim["x1"] - 7 and lim["y0"] + 3 < y < atrio["fachada_y"] - 1): continue
            if any(math.hypot(x - q["x"], y - q["y"]) < 2.0 for q in pj): continue
            if True:                                              # pasillo entre Jesus y cada personaje (eje de miradas)
                libre = False
                for q in pj[1:]:
                    vx, vy = q["x"] - jes["x"], q["y"] - jes["y"]; L2 = vx * vx + vy * vy
                    if L2 < 1e-6 or L2 > 120: continue
                    u = max(0.0, min(1.0, ((x - jes["x"]) * vx + (y - jes["y"]) * vy) / L2))
                    if math.hypot(x - (jes["x"] + u * vx), y - (jes["y"] + u * vy)) < 1.7: libre = True; break
                if libre: continue
            cand.append((r, x, y))
    cand.sort(); cand = cand[:maximo]
    for k, (r, x, y) in enumerate(cand):
        e = bpy.data.objects.new(f"gente_{k:03d}", None); out.objects.link(e)
        e.instance_type = 'COLLECTION'; e.instance_collection = rnd.choice(variantes)
        e.location = (x, y, atrio["suelo"])
        e.rotation_euler = (0, 0, math.radians(yaw_hacia(x, y, jes["x"], jes["y"]) + rnd.uniform(-25, 25)))
        e.empty_display_size = 0.5
    return dict(personas=len(cand), variantes=n_variantes)

def etapa_escena(a):
    import minifig as MF, decorado_templo as DT, decorados_biblicos as DB, gp_base as GB
    dirp = a["proyecto"]; rep = leer(os.path.join(dirp, "reparto.json")); pu = leer(os.path.join(dirp, "puesta.json"))
    ref = leer(os.path.join(dirp, "referencia.json")); _, params = GB.proyecto(dirp)
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
    rnd = random.Random(int(a.get("semilla", 12)))
    atrio = DT.escenario_atrio()
    DB.LUCES["templo"] = (30, (1.0, 0.80, 0.60), 5.2, 0.24, 2.5)            # tarde calida, como el original
    luz = DB.Luz(sc); v = luz.valores(a.get("luz", "templo"), float(a.get("sol", -35.0))); nt = luz.w.node_tree
    nt.nodes["Cielo"].sun_elevation = v["elev"]; nt.nodes["Cielo"].sun_rotation = v["rot"]
    nt.nodes["Fondo cielo"].inputs[1].default_value = v["cielo"]; nt.nodes["Noche"].inputs[0].default_value = 0.0
    luz.sol.data.energy = v["energia"]; luz.sol.data.color = v["color"]; luz.sol.rotation_euler = (v["rx"], 0, v["rz"])
    rel = bpy.data.lights.new("Relleno", 'SUN'); rel.energy = 1.3; rel.angle = math.radians(40); rel.color = (1.0, 0.93, 0.85)
    rel.use_shadow = False; ob_rel = bpy.data.objects.new("Relleno", rel); sc.collection.objects.link(ob_rel)
    ob_rel.rotation_euler = (math.radians(62), 0, math.radians(float(a.get("sol", -35.0)) + 180))   # del lado contrario al sol
    por_id = {x["id"]: x for x in rep["personajes"]}; sitio = {q["id"]: q for q in pu["personajes"]}
    blend_fig = os.path.expanduser(params["figuras_mecabricks"])
    personajes = {}
    for q in pu["personajes"]:
        x = por_id[q["id"]]
        col = bpy.data.collections.new(f"PJ {q['id']}"); sc.collection.children.link(col)
        if x["figura"] != "ldraw": rig = traer_mecabricks(blend_fig, x["figura"], col)
        else: rig = MF.crear_minifig(q["id"], spec_ldraw(x["ldraw"]), coleccion=col)
        rig.name = f"RIG_{q['id']}"; rig["personaje"] = q["id"]; rig["tipo_figura"] = "mecabricks" if x["figura"] != "ldraw" else "ldraw"
        mira = sitio.get(q["mira"]) or dict(x=0.0, y=0.0)
        if q["mira"] == "centro": mira = dict(x=0.0, y=4.0) if q["id"] == pu["personajes"][0]["id"] else dict(x=0.0, y=0.0)
        yaw = yaw_hacia(q["x"], q["y"], mira["x"], mira["y"])
        rig.location = (q["x"], q["y"], atrio["suelo"]); rig.rotation_euler = (0, 0, math.radians(yaw))
        personajes[q["id"]] = dict(rig=rig.name, x=q["x"], y=q["y"], yaw=round(yaw, 1), figura=x["figura"])
    gente = multitud(pu, atrio, rnd)
    # render: Cycles GPU, resolucion del remake, fps del proyecto; audio original en el secuenciador (para revisar)
    w, h = (int(v) for v in params["resolucion_remake"].split("x"))
    sc.render.resolution_x, sc.render.resolution_y = w, h; sc.render.resolution_percentage = 100
    sc.render.fps = int(ref["fps"]); sc.frame_start = 1; sc.frame_end = ref["frame_fin"]
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 128; sc.cycles.use_denoising = True
    try: sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
    except TypeError: pass
    cd = bpy.data.cameras.new("Camara"); cd.sensor_fit = 'HORIZONTAL'; cd.sensor_width = 36.0
    cam = bpy.data.objects.new("Camara", cd); sc.collection.objects.link(cam); sc.camera = cam
    sc.sequence_editor_create()
    s_ = sc.sequence_editor.strips.new_sound("Audio original", os.path.join(dirp, ref["audio"]["original"]), 1, 1)
    bpy.context.view_layer.update()
    for pid, d in personajes.items():                                       # alto real de cada figura (pies en el suelo)
        rig = bpy.data.objects[d["rig"]]; zs = []
        for o in rig.children_recursive:
            if o.type == 'MESH': zs += [(o.matrix_world @ Vector(c)).z for c in o.bound_box]
        d["pies"] = round(min(zs) - atrio["suelo"], 3) if zs else None; d["alto"] = round(max(zs) - min(zs), 2) if zs else None
    zona = dict(x0=-atrio["portico_x"] + 1.5, x1=atrio["portico_x"] - 1.5, y0=atrio["muro_sur_y"] + 2.6, y1=atrio["fachada_y"] - 1.0)
    sc["remake"] = json.dumps(dict(personajes=personajes, suelo=atrio["suelo"], limites=atrio["limites"], zona_camara=zona))
    return dict(personajes=personajes, multitud=gente, piezas_decorado=atrio["piezas"])

def despejar(sc, cam, objetivos, radio=1.0, coleccion="Multitud"):
    """Oculta (hide_render y viewport) a la gente de la multitud que tapa algun objetivo desde la camara: cerca del
    segmento camara-objetivo (en planta) y por delante del objetivo. Devuelve los nombres ocultados."""
    col = bpy.data.collections.get(coleccion); fuera = []
    if not col: return fuera
    c = Vector((cam[0], cam[1]))
    for e in col.objects:
        p = Vector((e.location.x, e.location.y)); tapa = (p - c).length < 1.4          # pegado a la camara
        for o in ([] if tapa else objetivos):
            t = Vector((o[0], o[1])); v = t - c; L = v.length
            if L < 1e-6: continue
            u = (p - c).dot(v) / (L * L)
            if 0.0 < u < 1.0 and (p - (c + v * u)).length < radio + 0.5 * u: tapa = True; break
        e.hide_render = tapa; e.hide_viewport = tapa
        if tapa: fuera.append(e.name)
    return fuera

def etapa_vistas(a):
    """Fotos de la escena (sin animar) para revisarla: varias camaras alrededor de los personajes. No guarda."""
    import gp_base as GB
    sc = bpy.context.scene; salida = a["salida"]; os.makedirs(salida, exist_ok=True)
    info = json.loads(sc["remake"]); pj = info["personajes"]
    GB.gpu_cycles(sc); sc.cycles.samples = int(a.get("muestras", 64))
    sc.render.resolution_percentage = int(a.get("pct", 50))
    cam = sc.camera; out = []
    def foto(nombre, pos, obj, lente, objetivos=()):
        despejar(sc, pos, list(objetivos) + [obj])
        cam.location = pos; cam.rotation_euler = (Vector(obj) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler()
        cam.data.lens = lente; sc.render.filepath = os.path.join(salida, f"{nombre}.png"); bpy.ops.render.render(write_still=True)
        out.append(sc.render.filepath)
    j = pj.get("jesus") or next(iter(pj.values()))
    otros = [(q["x"], q["y"]) for k, q in pj.items() if q is not j and math.hypot(q["x"] - j["x"], q["y"] - j["y"]) < 11]
    cy = sum(y for _, y in otros) / max(1, len(otros))                      # centro del grupo de enfrente
    foto("general", (j["x"] - 15, j["y"] - 17, 15), (j["x"], j["y"] + 4, 1.5), 24)
    foto("contraplano_fariseos", (j["x"] + 1.6, j["y"] - 4.5, 3.6), (j["x"], cy, 3.0), 35, otros)
    foto("jesus_desde_fariseos", (j["x"] - 1.6, j["y"] + cy + 5.0, 3.6), (j["x"], j["y"], 3.0), 40)
    foto("lateral", (j["x"] + 15, j["y"] + cy / 2, 3.6), (j["x"], j["y"] + cy / 2, 2.6), 28, [(j["x"], j["y"])] + otros)
    return dict(vistas=out)

def etapa_animacion(a):
    """Anima el 02_escena abierto plano a plano (remake_anim) y deja el informe de camaras."""
    import remake_anim as RA
    dirp = a["proyecto"]; sc = bpy.context.scene
    ref = leer(os.path.join(dirp, "referencia.json")); planos = leer(os.path.join(dirp, "planos.json"))["planos"]
    voces = leer(os.path.join(dirp, "voces.json")); pu = leer(os.path.join(dirp, "puesta.json"))
    carpeta = os.path.join(dirp, "escena", "lipsync")
    rm = RA.Remake(sc, dirp, ref, planos, voces, pu, carpeta, mecabricks())
    solo = {int(x) for x in str(a["planos"]).split(",")} if a.get("planos") else None
    n = rm.todo(solo)
    return dict(claves=n, planos=rm.informe)

def etapa_previa(a):
    """Un fotograma por plano (el del cuadro b del original) para compararlo con el original."""
    import gp_base as GB
    dirp = a["proyecto"]; sc = bpy.context.scene; salida = a["salida"]; os.makedirs(salida, exist_ok=True)
    ref = leer(os.path.join(dirp, "referencia.json"))
    GB.gpu_cycles(sc); sc.cycles.samples = int(a.get("muestras", 32)); sc.cycles.use_denoising = True
    sc.render.resolution_percentage = int(a.get("pct", 50))
    solo = {int(x) for x in str(a["planos"]).split(",")} if a.get("planos") else None
    out = []
    for p in ref["planos"]:
        if solo and p["n"] not in solo: continue
        f = min(p["f1"], 1 + 2 * round((p["f0"] - 1 + p["t_b"] * ref["fps"]) / 2))
        sc.frame_set(f); sc.render.filepath = os.path.join(salida, f"plano_{p['n']:02d}.png")
        bpy.ops.render.render(write_still=True); out.append(dict(n=p["n"], f=f, png=sc.render.filepath))
    return dict(fotos=out)

def main():
    a = args(); t0 = time.time()
    etapa = a.get("etapa")
    if etapa == "fichas": inf = etapa_fichas(a)
    elif etapa == "escena": inf = etapa_escena(a)
    elif etapa == "vistas": inf = etapa_vistas(a)
    elif etapa == "animacion": inf = etapa_animacion(a)
    elif etapa == "previa": inf = etapa_previa(a)
    else: raise SystemExit(f"etapa desconocida: {etapa}")
    if a.get("guardar"):
        bpy.context.preferences.filepaths.save_version = 0
        os.makedirs(os.path.dirname(a["guardar"]), exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=a["guardar"], compress=True)
    inf["segundos_blender"] = round(time.time() - t0, 1)
    print("INFORME " + json.dumps(inf, ensure_ascii=False))

if __name__ == "__main__":
    main()
