# ESTILO PARABOLA en Blender (agente_comic.py, estilo 'parabola'). Imprime «INFORME {json}» como las demas etapas.
#   personajes: blender -b --factory-startup -P b_parabola.py -- --etapa personajes --proyecto DIR --carpeta DIR/personajes
#               una ficha por personaje (frente, tres cuartos y perfil) y sus 6 expresiones, con minifig.py
#   escena:     blender -b --factory-startup -P b_parabola.py -- --etapa escena --proyecto DIR --salida DIR/02_escena.blend [--previa DIR]
#               los escenarios del guion (decorados_biblicos.py, cada uno en su sitio del mundo), las minifiguras, los
#               animales, la luz animable, la camara y el render (Cycles en la GPU); textos 'sitios.json' y 'terrenos.json'
#   animacion:  blender -b DIR/02_escena.blend -P b_parabola.py -- --etapa animacion --proyecto DIR --salida DIR/04_animacion.blend
#               por escena: que decorado y quien se ve, la luz del momento, posiciones en los sitios, acciones, caras (boca
#               con la voz, parpadeo, emocion) y camara; todo en fotogramas impares (en dos) con claves CONSTANT
import json, math, os, random, sys, time
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI); sys.path.insert(0, os.path.dirname(AQUI))
import bpy
from mathutils import Vector, Matrix
import gp_base as GB
import comic_parametros as CP
import minifig as MF
import animar_minifig as AM
import decorados_biblicos as DB
import camara_minifig as CM

R = math.radians
COLOR_OBJETO = {"cayado": 370, "baston": 70, "pan": 28, "copa": 82, "taza": 19, "cesta": 70, "antorcha": 70}
VERTICALES = {"cayado", "baston"}
UMBRAL_BOCA = (0.18, 0.6)

def leer(ruta):
    with open(ruta, encoding="utf-8") as f: return json.load(f)

# ================================================================ personajes y animales
def spec_de(p):
    """Personaje del guion -> especificacion de minifig.crear_minifig."""
    obj = p.get("objeto") or "ninguno"
    s = dict(piel=CP.PIELES_LDRAW[p["piel"]], torso=CP.COLORES_ROPA[p["ropa"]], brazos=None, manos=None,
             piernas="tunica" if p["piernas"] == "tunica" else "piernas", color_piernas=CP.COLORES_ROPA[p["color_piernas"]],
             cadera=None, pelo=CP.PELOS_LDRAW.get(p["pelo"]), color_pelo=CP.COLORES_PELO[p["color_pelo"]],
             tocado=CP.TOCADOS_LDRAW.get(p["tocado"]), color_tocado=CP.COLORES_ROPA[p["color_tocado"]],
             cuello=CP.MANTOS_LDRAW.get(p["manto"]), color_cuello=CP.COLORES_ROPA[p["color_manto"]],
             mano_R=CP.OBJETOS_MANO.get(obj), color_mano_R=COLOR_OBJETO.get(obj, 70), mano_L=None, color_mano_L=None,
             cara=dict(base=p["cara"]))
    if obj in VERTICALES: s["agarre_R"] = dict(vertical=True, holgura=3)          # el palo llega al suelo
    elif obj != "ninguno": s["agarre_R"] = dict(vertical=True, altura=0.0)        # recto en la mano (copa, pan, cesta...)
    return s

def piezas_de(g):
    pz = set(MF.PIEZA.values())
    for p in g["personajes"]:
        s = spec_de(p); pz |= {v for v in (s["pelo"], s["tocado"], s["cuello"], s["mano_R"]) if v}
    for a in g["animales"]:
        t = CP.ANIMALES_LDRAW[a["tipo"]]; pz |= {t["pieza"]} | ({t["lana"]} if t.get("lana") else set())
    return pz

def crear_animal(nombre, tipo, col):
    t = CP.ANIMALES_LDRAW[tipo]
    if t["pieza"] == MF.CORDERO:
        return MF.crear_oveja(nombre, lana=bool(t.get("lana")), coleccion=col)
    ob = bpy.data.objects.new(nombre, MF.malla(t["pieza"])); col.objects.link(ob)
    ob.material_slots[0].link = 'OBJECT'; ob.material_slots[0].material = MF.material_color(15 if tipo != "cabra" else 15)
    return ob

def coleccion(nombre, padre=None):
    c = bpy.data.collections.get(nombre) or bpy.data.collections.new(nombre)
    padre = padre or bpy.context.scene.collection
    if c.name not in padre.children: padre.children.link(c)
    return c

def objetos_de(rig):
    return [o for o in bpy.data.objects if o.parent == rig]

# ================================================================ etapa personajes (fichas)
def etapa_personajes(a, g, params):
    carpeta = a["carpeta"]; os.makedirs(carpeta, exist_ok=True); inf = dict(fichas=[])
    MF.asegurar_piezas(piezas_de(g))
    for p in g["personajes"]:
        bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
        disp = MF.estudio(sc, tam=(960, 720), muestras=40)
        for k, (x, yaw) in enumerate([(-2.6, 0), (0.0, -35), (2.6, -90)]):
            rig = MF.crear_minifig(f"{p['id']}_{k}", spec_de(p)); rig.location = (x, 0, 0); rig.rotation_euler.z = R(yaw)
            MF.poner_cara(MF.cara_de(rig), "neutral" if k != 1 else "alegre", 0 if k != 1 else 1)
            if p.get("objeto") in VERTICALES: bv, mv = MF.agarre_vertical("R"); MF.posar(rig, brazo_R=bv, mano_R=mv)
            elif (p.get("objeto") or "ninguno") != "ninguno": MF.posar(rig, brazo_R=-30)      # como en la animacion
        ficha = os.path.join(carpeta, f"{p['id']}_ficha.png")
        MF.render(sc, MF.camara(sc, "Cam", 0, 3.2, objetivo=(0, 0, 2.3), lente=50, distancia=16.5), ficha)
        # expresiones: la cara de cerca en 6 fotogramas con claves
        bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
        rig = MF.crear_minifig(p["id"], dict(spec_de(p), mano_R=None)); mat = MF.cara_de(rig)     # sin el objeto delante
        exp = [("neutral", 0, False), ("alegre", 2, False), ("triste", 0, False), ("sorprendido", 2, False),
               ("enfadado", 1, False), ("alegre", 0, True)]
        for f, (e, ap, pp) in enumerate(exp, 1): MF.poner_cara(mat, e, ap, pp, fotograma=f)
        MF.estudio(sc, tam=(360, 360), muestras=32)
        cam = MF.camara(sc, "CamCara", -12, 3.45, objetivo=(0, 0, 3.4), lente=100, distancia=7.0)
        sc.camera = cam; sc.frame_start, sc.frame_end = 1, len(exp)
        sc.render.filepath = os.path.join(carpeta, f"{p['id']}_cara_")
        sc.render.image_settings.file_format = 'PNG'; bpy.ops.render.render(animation=True)
        inf["fichas"].append(dict(id=p["id"], ficha=ficha, caras=[os.path.join(carpeta, f"{p['id']}_cara_{f:04d}.png") for f in range(1, 7)]))
        inf["dispositivo"] = disp
    return inf

# ================================================================ etapa escena
def ajustes_render(sc, params, muestras=None, gpu=True):
    """Cycles con denoise y muestras adaptativas. El dispositivo vive en las preferencias de cada proceso: las etapas que
    no renderizan (animacion) no lo exigen; b_render lo pone antes de renderizar."""
    sc.render.engine = 'CYCLES'; disp = GB.gpu_cycles(sc, obligatorio=gpu)
    sc.cycles.samples = int(muestras or params.get("muestras", 128)); sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.025; sc.cycles.use_denoising = True
    w, h, pct = CP.resolucion(params)
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = w, h, pct
    sc.render.fps = int(params.get("fps", 24)); sc.render.use_persistent_data = True; sc.render.film_transparent = False
    sc.render.use_motion_blur = False
    return disp

def modo_carga(params, e):
    """'brazos' u 'hombros'. Con 'auto', sobre el hombro si el texto de la escena lo dice (Lc 15:5: la imagen y la voz,
    de acuerdo)."""
    m = params.get("carga_cordero", "auto")
    if m != "auto": return m
    texto = " ".join([e.get("descripcion", "")] + [ln.get("texto", "") for ln in e["lineas"]]).lower()
    return "hombros" if "hombro" in texto else "brazos"

def etapa_escena(a, g, params):
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; t0 = time.time()
    usados = sorted({e["escenario"] for e in g["escenas"]}, key=list(DB.ESCENARIOS).index)
    MF.asegurar_piezas(set(DB.PIEZAS_ESCENARIOS) | piezas_de(g))
    sitios, terrenos, inf = {}, {}, dict(escenarios={})
    for n in usados:
        d = DB.ESCENARIOS[n](DB.ORIGENES[n]); ter = d["terreno"]
        sitios[n] = dict(sitios=d["sitios"], sol=d["sol"], coleccion=d["coleccion"].name, obstaculos=d["obstaculos"])
        terrenos[n] = dict(o=list(ter.o), n=ter.n, m=ter.m, H=ter.H)
        inf["escenarios"][n] = dict(objetos=len(d["coleccion"].objects), sitios=list(d["sitios"]))
    for nombre, datos in (("sitios.json", sitios), ("terrenos.json", terrenos)):
        tx = bpy.data.texts.get(nombre) or bpy.data.texts.new(nombre); tx.clear(); tx.write(json.dumps(datos))
    # minifiguras (en el origen; la animacion las coloca) y animales
    act = coleccion("Actores")
    for p in g["personajes"]:
        rig = MF.crear_minifig(p["id"], spec_de(p)); rig["actor"] = p["id"]
        c = rig.users_collection[0]
        if c.name not in act.children: sc.collection.children.unlink(c); act.children.link(c)
    for an in g["animales"]:
        col = coleccion(f"AN {an['id']}", act)
        for k in range(an["cantidad"]):
            ob = crear_animal(f"AN_{an['id']}_{k:02d}", an["tipo"], col); ob["animal"] = an["id"]; ob.location = (0, 0, -50)
    # lo que se carga: una copia del animal en el torso del que lo carga (se ve desde que lo levanta)
    for e in g["escenas"]:
        for ac in e["acciones"]:
            if ac["accion"] != "cargar" or not ac["hacia"]: continue
            modo = modo_carga(params, e)
            an = next((x for x in g["animales"] if x["id"] == ac["hacia"]), None); rig = bpy.data.objects.get(f"RIG_{ac['actor']}")
            if not an or not rig or bpy.data.objects.get(f"CARGA_{an['id']}"): continue
            ob = crear_animal(f"CARGA_{an['id']}", "cordero" if an["tipo"] == "oveja" else an["tipo"], act)
            if "animal" in ob: del ob["animal"]
            pose = AM.cargar_cordero(rig, ob, modo); rig["pose_carga"] = json.dumps(pose); ob["carga_de"] = ac["actor"]
            rig["modo_carga"] = modo; inf.setdefault("cargas", {})[an["id"]] = modo
            for ch in ob.children: ch.hide_render = True        # sin lana en brazos: se ve el cordero
    # camara, relleno, farol y luz
    cam = CM.preparar(bpy.data.objects.new("Camara", bpy.data.cameras.new("Camara"))); sc.collection.objects.link(cam); sc.camera = cam
    ld = bpy.data.lights.new("Relleno", 'AREA'); ld.size = 6.0; ld.energy = 0.0; ld.color = (1.0, 0.94, 0.86)
    rel = bpy.data.objects.new("Relleno", ld); sc.collection.objects.link(rel); rel.parent = cam
    rel.location = (-3.5, 2.2, 0.5); rel.rotation_euler = (R(-8), R(-14), 0); rel.visible_camera = False
    lf = bpy.data.lights.new("Farol", 'POINT'); lf.energy = 0.0; lf.color = (1.0, 0.62, 0.30); lf.shadow_soft_size = 0.25
    far = bpy.data.objects.new("Farol", lf); sc.collection.objects.link(far)
    DB.Luz(sc)
    inf["dispositivo"] = ajustes_render(sc, params)
    sc["parabola"] = json.dumps(dict(escenarios=usados))
    # previa: un plano general de cada escenario desde su sitio principal
    if a.get("previa"):
        os.makedirs(a["previa"], exist_ok=True); inf["previas"] = []
        luz = DB.Luz.__new__(DB.Luz); luz.w = sc.world; luz.sol = bpy.data.objects["Sol"]; luz.sky = None
        actores = [o for o in bpy.data.collections["Actores"].all_objects]
        for o in actores: o.hide_render = True                 # la previa es del decorado: las figuras aun estan en el origen
        for n in usados:
            for o in bpy.data.collections[sitios[n]["coleccion"]].objects: o.hide_render = False
            for m in usados:
                if m != n:
                    for o in bpy.data.collections[sitios[m]["coleccion"]].objects: o.hide_render = True
            s0 = next(iter(sitios[n]["sitios"].values()))
            pos, mira, lente = CM.pose((s0["x"], s0["y"]), s0["z"], "general", s0["vista"], mult=0.7)
            cam.location = pos; cam.rotation_euler = CM.euler_hacia(pos, mira); cam.data.lens = lente
            cam.data.dof.focus_distance = (pos - mira).length; cam.data.dof.aperture_fstop = 0.4
            v = luz.valores("dorada" if n != "pedregal" else "dia", sitios[n]["sol"])
            nt = sc.world.node_tree; nt.nodes["Cielo"].sun_elevation = v["elev"]; nt.nodes["Cielo"].sun_rotation = v["rot"]
            nt.nodes["Cielo"].aerosol_density = v["bruma"]; nt.nodes["Fondo cielo"].inputs[1].default_value = v["cielo"]
            nt.nodes["Noche"].inputs[0].default_value = 0.0
            luz.sol.data.energy = v["energia"]; luz.sol.data.color = v["color"]; luz.sol.rotation_euler = (v["rx"], 0, v["rz"])
            ruta = os.path.join(a["previa"], f"escenario_{n}.png")
            sc.render.resolution_percentage = 50; sc.cycles.samples = 48
            GB.render_fotograma(ruta, 1, sc); inf["previas"].append(ruta)
        for n in usados:
            for o in bpy.data.collections[sitios[n]["coleccion"]].objects: o.hide_render = False
        for o in actores: o.hide_render = False
        for o in bpy.data.objects:
            if o.name.startswith("CARGA_") or o.get("animal"):
                for ch in o.children: ch.hide_render = o.name.startswith("CARGA_")
        ajustes_render(sc, params)
    inf["construccion_s"] = round(time.time() - t0, 1)
    return inf

# ================================================================ etapa animacion
class Mundo:
    """Sitios y alturas del terreno de cada escenario (de los textos que guardo la etapa escena)."""
    def __init__(self):
        self.sitios = json.loads(bpy.data.texts["sitios.json"].as_string())
        self.ter = json.loads(bpy.data.texts["terrenos.json"].as_string())
    def altura(self, x, y):
        for t in self.ter.values():
            ox, oy = t["o"]; i, j = int((x - ox) // DB.STUD), int((y - oy) // DB.STUD)
            if -4 <= i <= t["n"] + 3 and -4 <= j <= t["m"] + 3:
                i = min(t["n"] - 1, max(0, i)); j = min(t["m"] - 1, max(0, j)); return t["H"][i][j] * DB.PLACA
        return 0.0
    def tapado(self, esc, a, b, muestras=24):
        """Fraccion del segmento a -> b (camara -> cabeza del objetivo) que tapan el terreno o los obstaculos del escenario
        (sin contar los que contienen el objetivo, como el redil cuando el objetivo esta dentro)."""
        obs = [o for o in self.sitios[esc].get("obstaculos", []) if not self._dentro(o, b, 0.3)]
        n = 0
        for k in range(1, muestras):
            t = k / muestras; p = a.lerp(b, t)
            if t < 0.97 and self.altura(p.x, p.y) > p.z - 0.05: n += 1; continue
            if any(self._dentro(o, p, 0.0) for o in obs): n += 1
        return n / (muestras - 1)
    @staticmethod
    def _dentro(o, p, m):
        if not (o["z0"] - m <= p.z <= o["z1"] + m): return False
        if "r" in o: return math.hypot(p.x - o["x"], p.y - o["y"]) < o["r"] + m
        return o["x0"] - m <= p.x <= o["x1"] + m and o["y0"] - m <= p.y <= o["y1"] + m
    def sitio(self, esc, nombre):
        s = self.sitios[esc]["sitios"].get(nombre)
        return s or next(iter(self.sitios[esc]["sitios"].values()))

def yaw_hacia(x0, y0, x1, y1): return math.degrees(math.atan2(x1 - x0, -(y1 - y0)))

def angulo(a): return (a + 180.0) % 360.0 - 180.0

OFFSETS = [(0.0, 0.0), (-1.8, 0.5), (1.8, 0.5), (-0.9, 1.8), (0.9, 1.8), (-3.0, 1.6), (3.0, 1.6)]

class Escena:
    """Una escena del guion con sus tiempos: coloca a los presentes y simula sus acciones fotograma a fotograma."""
    def __init__(self, e, te, mundo, g, estado):
        self.e, self.te, self.M, self.g, self.st = e, te, mundo, g, estado
        self.f0, self.f1 = te["inicio"], te["fin"] - 1
        self.esc = e["escenario"]; self.animales = {a["id"]: a for a in g["animales"]}
        self.personas = {p["id"]: p for p in g["personajes"]}

    def frac(self, f): return (f - self.f0) / max(1, self.f1 - self.f0)
    def libre_de_camara(self, x, y, m=1.6):
        """Fuera del pasillo entre la camara y su objetivo (que nada tape ni pase borroso por delante)."""
        if not getattr(self, "pasillo", None): return True
        (ax, ay), (bx, by) = self.pasillo
        dx, dy = bx - ax, by - ay; t = max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / max(1e-6, dx * dx + dy * dy)))
        return t >= 0.97 or math.hypot(x - ax - dx * t, y - ay - dy * t) > m
    def fr(self, u): return int(round(self.f0 + u * (self.f1 - self.f0)))

    def punto(self, nombre, x0=None, y0=None):
        """Un sitio del escenario o la posicion de un actor (a 1,3 BU si se va hacia el)."""
        if nombre in self.pos:
            x, y = self.pos[nombre]
            if x0 is None: return x, y
            d = math.hypot(x - x0, y - y0)
            return (x, y) if d < 1e-3 else (x - (x - x0) / d * 1.3, y - (y - y0) / d * 1.3)
        s = self.M.sitio(self.esc, nombre); return s["x"], s["y"]

    def colocar(self):
        """Posicion inicial de cada presente en su sitio (varios en el mismo sitio, en corro hacia el foco)."""
        self.pos = {}; grupos = {}
        for q in self.e["presentes"]: grupos.setdefault(q["sitio"], []).append(q["actor"])
        for sitio, actores in grupos.items():
            s = self.M.sitio(self.esc, sitio)
            personas = [x for x in actores if x in self.personas]; bichos = [x for x in actores if x not in self.personas]
            foco = s.get("foco")
            giro = R(yaw_hacia(s["x"], s["y"], *foco)) if foco else R(s.get("vista", 0.0))
            for k, actor in enumerate(personas):
                ox, oy = OFFSETS[k % len(OFFSETS)]
                c, sn = math.cos(giro), math.sin(giro)              # el corro mira al foco o a la camara del sitio:
                self.pos[actor] = (s["x"] + ox * c - oy * sn, s["y"] + ox * sn + oy * c)   # ox de lado, oy hacia atras
            for k, actor in enumerate(bichos):
                if self.animales[actor]["cantidad"] > 1: self.pos[actor] = (s["x"], s["y"]); continue
                if personas: self.pos[actor] = (s["x"] + 1.2 + 0.5 * k, s["y"] - 0.4)
                else: self.pos[actor] = (s["x"] + 0.6 * k, s["y"])

# ---------------------------------------------------------------- acciones de minifigura: canales sobre la pose base
def accion_minifig(tipo, u, f, fps, hacia_yaw=None, objeto=False):
    """Canales (grados) de una accion en su fase u (0..1); el brazo libre es el izquierdo si la derecha sujeta algo."""
    t = u; s = math.sin; pi = math.pi; c = {}
    lado = "L" if objeto else "R"
    if tipo == "senalar": c[f"brazo_{lado}"] = -95 * AM.suave(min(1, t * 4)); c[f"mano_{lado}"] = 0
    elif tipo == "buscar":     # sin brazo: delante de la cara (o de la camara) tapa; mira a un lado y a otro
        c["torso_x"] = 8
        c["cabeza_y"] = 14 + 24 * s(2 * pi * t * 1.3); c["torso_y"] = 8 * s(2 * pi * t * 1.3)
    elif tipo == "llamar":
        c[f"brazo_{lado}"] = -70 * AM.suave(min(1, t * 5)); c["cabeza_x"] = -14; c["torso_x"] = -6
    elif tipo == "contar":
        c[f"brazo_{lado}"] = -80 + 8 * s(2 * pi * f / fps * 1.4); c["torso_y"] = 7 * s(2 * pi * f / fps * 1.4)
    elif tipo == "abrazar":
        k = AM.suave(min(1, t * 3)); c["brazo_R"] = -85 * k; c["brazo_L"] = -85 * k; c["mano_R"] = -40 * k; c["mano_L"] = 40 * k
    elif tipo == "celebrar":
        k = AM.suave(min(1, t * 4)); c["brazo_R"] = -165 * k; c["brazo_L"] = -165 * k
        c["alto"] = 0.22 * abs(s(2 * pi * f / fps * 2.2)) * k
    elif tipo == "saltar": c["alto"] = 0.6 * AM.campana(t); c["brazo_R"] = -40 * AM.campana(t); c["brazo_L"] = -40 * AM.campana(t)
    elif tipo == "sentarse":
        k = AM.suave(min(1, t * 3)); c["pierna_R"] = -90 * k; c["pierna_L"] = -90 * k; c["alto"] = -1.05 * k
    elif tipo == "reverencia": c["torso_x"] = 28 * AM.campana(min(1, t * 1.2)); c["cabeza_x"] = 10 * AM.campana(min(1, t * 1.2))
    elif tipo == "triste": c["cabeza_x"] = 16; c["torso_x"] = 6; c["brazo_R"] = 4; c["brazo_L"] = 4
    elif tipo == "sorpresa":
        k = AM.campana(min(1, t * 2.0)); c["brazo_R"] = -110 * k; c["brazo_L"] = -110 * k; c["cabeza_x"] = -10 * k; c["alto"] = 0.25 * k
    elif tipo == "pensar": c[f"brazo_{lado}"] = -118; c[f"mano_{lado}"] = 50 if lado == "L" else -50; c["cabeza_x"] = 6
    elif tipo == "murmurar": c["torso_x"] = 10; c["cabeza_x"] = 4
    elif tipo == "comer": c[f"brazo_{'R' if objeto else lado}"] = -100 - 25 * max(0, s(2 * pi * f / fps * 0.8))
    elif tipo == "brindar": c["brazo_R"] = -150 * AM.suave(min(1, t * 4))
    if objeto and tipo in ("celebrar", "abrazar", "saltar", "sorpresa"):   # la derecha sujeta algo: no se levanta
        c.pop("brazo_R", None); c.pop("mano_R", None)
    return c

class Animador:
    def __init__(self, g, t, params, mundo):
        self.g, self.t, self.p, self.M = g, t, params, mundo
        self.cl = AM.Claves(); self.fps = t["fps"]; self.sc = bpy.context.scene
        self.rigs = {p["id"]: bpy.data.objects[f"RIG_{p['id']}"] for p in g["personajes"]}
        self.caras = {k: MF.cara_de(r) for k, r in self.rigs.items()}
        self.animales = {a["id"]: sorted((o for o in bpy.data.objects if o.get("animal") == a["id"]), key=lambda o: o.name)
                         for a in g["animales"]}
        self.cargas = {o["carga_de"]: o for o in bpy.data.objects if o.get("carga_de")}
        self.cam = self.sc.camera; self.rel = bpy.data.objects["Relleno"]; self.farol = bpy.data.objects["Farol"]
        self.luz = DB.Luz.__new__(DB.Luz); self.luz.w = self.sc.world; self.luz.sol = bpy.data.objects["Sol"]
        self.estado = {p["id"]: dict(carga=None) for p in g["personajes"]}
        self.rnd = random.Random(7); self.parpadeo = {k: self.rnd.uniform(1.0, 3.0) for k in self.rigs}
        self.objeto = {p["id"]: p.get("objeto") or "ninguno" for p in g["personajes"]}
        self.base = {}
        for p in g["personajes"]:
            b = {}
            if self.objeto[p["id"]] in VERTICALES: bv, mv = MF.agarre_vertical("R"); b.update(brazo_R=bv, mano_R=mv)
            elif self.objeto[p["id"]] != "ninguno": b.update(brazo_R=-30, mano_R=0)    # copa, pan...: bajo, no tapa caras
            b.setdefault("brazo_L", -8); self.base[p["id"]] = b
        self.euler_prev = None; self.info = []
        # bocas con visemas y catalogo v2 (LipSync LEGO)
        self.lipsync = any(ln.get("visemas") for e in t["escenas"] for ln in e["lineas"])
        self.filas_visema = []; self.mapa_visema = {}
        ad = MF.lipsync_adaptador(); atlas_v = os.path.join(MF.CARAS, "visemas.png")
        if ad is not None and hasattr(ad, "asegurar_capas_cara"):
            for m in self.caras.values():
                ad.asegurar_capas_cara(m, MF.CARAS, atlas_v if os.path.exists(atlas_v) else None, ldu=MF.LDU)
        if self.lipsync:
            if ad is None or not os.path.exists(atlas_v):
                print("b_parabola: tiempos.json trae visemas pero no encuentro LipSync LEGO: bocas con la envolvente")
                self.lipsync = False
            else:
                meta_v = json.load(open(os.path.splitext(atlas_v)[0] + ".json"))
                self.filas_visema = meta_v["emociones"]
                self.mapa_visema = meta_v.get("mapa_expresiones") or {}
                self.visemas = meta_v["visemas"]

    # -------------------------------------------------------- visibilidad
    def ver(self, ob, f, visible):
        self.cl.put(ob, "hide_render", 0, f, 0.0 if visible else 1.0)
        for ch in ob.children:
            if ch.get("minifig_pieza") or ch.name.endswith("_lana") or ch.type == 'MESH':
                if ob.name.startswith("CARGA_") and ch.name.endswith("_lana"): continue
                self.cl.put(ch, "hide_render", 0, f, 0.0 if visible else 1.0)

    def visibilidad(self, E, f):
        for n, d in self.M.sitios.items():
            vis = n == E.esc
            for o in bpy.data.collections[d["coleccion"]].objects: self.cl.put(o, "hide_render", 0, f, 0.0 if vis else 1.0)
        presentes = {q["actor"] for q in E.e["presentes"]}
        for k, rig in self.rigs.items():
            for o in [x for x in bpy.data.objects if x.parent == rig and x.get("minifig_pieza")]:
                vis = k in presentes
                if o["minifig_pieza"] == "objeto_R" and self.estado[k]["carga"]: vis = False     # suelta el cayado al cargar
                self.cl.put(o, "hide_render", 0, f, 0.0 if vis else 1.0)
        cargados = {st["carga"] for st in self.estado.values() if st["carga"]}
        for aid, obs in self.animales.items():
            vis = aid in presentes and aid not in cargados
            for o in obs: self.ver(o, f, vis)
        for quien, ob in self.cargas.items():
            vis = quien in presentes and self.estado[quien]["carga"] is not None
            self.cl.put(ob, "hide_render", 0, f, 0.0 if vis else 1.0)

    # -------------------------------------------------------- camara
    def camara(self, E, idx, tray=None):
        e = E.e; P = CM.PLANOS[e["plano"]]
        presentes = [q["actor"] for q in e["presentes"]]
        if e["plano"] == "subjetivo":                 # desde los ojos del que cuenta la parabola (que no se ve)
            m = self.M.sitio(E.esc, "maestro"); o = self.M.sitio(E.esc, "oyentes")
            pts = [E.pos[a] for a in presentes if a in E.pos and a in self.rigs] or [E.pos[a] for a in presentes if a in E.pos] \
                or [(o["x"], o["y"])]
            ojo = Vector((m["x"], m["y"], m["z"] + CM.OJOS + 0.3))
            # el abanico de direcciones (con el ancho del cuerpo de cada uno) centrado en el cuadro; la lente, la que lo abarca
            rumbos = [(math.atan2(py - m["y"], px - m["x"]), math.hypot(px - m["x"], py - m["y"])) for px, py in pts]
            r0 = rumbos[0][0]; rel = [(angulo(math.degrees(r - r0)), d) for r, d in rumbos]
            lo = min(a - math.degrees(math.atan2(0.8, d)) for a, d in rel); hi = max(a + math.degrees(math.atan2(0.8, d)) for a, d in rel)
            medio = R(math.degrees(r0) + (lo + hi) / 2); dist = max(d for _, d in rumbos)
            mitad = max(8.0, (hi - lo) / 2 + 1.5)
            lente = max(24.0, min(55.0, (CM.SENSOR * 9 / 32) / math.tan(R(mitad))))
            mx, my = m["x"] + dist * math.cos(medio), m["y"] + dist * math.sin(medio)
            mira = Vector((mx, my, self.M.altura(mx, my) + 2.8))
            dfoco = sum(d for _, d in rumbos) / len(rumbos); foco = ojo + (mira - ojo).normalized() * dfoco
            return dict(fijo=(ojo, mira), lente=round(lente, 1), fstop=P["fstop"], foco=foco,
                        az=yaw_hacia(m["x"], m["y"], mx, my) + 180, maestro=(m["x"], m["y"]))
        obj = e["objetivo"]
        if e["plano"] in ("conjunto", "general"):       # de conjunto: todas las personas presentes en el cuadro
            pts = [E.pos[a] for a in presentes if a in E.pos and a in self.rigs] or [E.pos[a] for a in presentes if a in E.pos]
        elif obj in E.pos: pts = [E.pos[obj]]
        elif obj == "grupo" or not presentes: pts = [E.pos[a] for a in presentes if a in E.pos]
        else: pts = [E.pos[a] for a in presentes if a in E.pos][:1]
        if not pts:
            s = next(iter(self.M.sitios[E.esc]["sitios"].values())); pts = [(s["x"], s["y"])]
        cx = sum(p[0] for p in pts) / len(pts); cy = sum(p[1] for p in pts) / len(pts)
        sitio = next((q["sitio"] for q in e["presentes"] if q["actor"] == obj), e["presentes"][0]["sitio"] if e["presentes"] else None)
        vista = self.M.sitio(E.esc, sitio)["vista"] if sitio else 0.0
        az = vista + [0.0, 16.0, -14.0, 9.0, -18.0, 12.0][idx % 6]
        if obj in (tray or {}):        # quien camina, de frente: la camara delante, de tres cuartos desde su izquierda
            ac, (x0, y0), (x1, y1) = tray[obj]
            az = yaw_hacia(x0, y0, x1, y1) + (40 if self.objeto.get(obj) in VERTICALES else 28)
        if e["proposito"] == "cierre" and self.az_gancho is not None: az = self.az_gancho
        alto = P["alto"]
        if len(pts) > 1:
            ancho = max(math.dist(p, q) for p in pts for q in pts) + 2.0
            alto = min(max(alto, ancho / 0.8 * 16 / 9), 10.0 if e["plano"] == "conjunto" else 40.0)
        carga = obj in self.rigs and (self.estado[obj]["carga"] or any(ac["actor"] == obj and ac["accion"] == "cargar" for ac in e["acciones"]))
        hombros = carga and self.rigs[obj].get("modo_carga") == "hombros"
        if carga and e["plano"] in ("medio", "primer_plano"):        # el animal que carga tambien entra en el cuadro
            alto = max(alto, 3.8)
            if hombros: a_ = R(az); cx, cy = cx - 0.45 * math.cos(a_), cy - 0.45 * math.sin(a_)
        mira_z = P["mira_z"]
        if obj in self.animales and e["plano"] in ("detalle", "medio"): mira_z = 0.9 if e["plano"] == "detalle" else 1.3
        if carga and e["plano"] in ("medio", "primer_plano") and not hombros: mira_z = 2.6
        if hombros and e["plano"] in ("conjunto", "general"): mira_z += 0.3      # el cordero sobre la cabeza, dentro
        if e["proposito"] in ("gancho", "cierre") and e["plano"] in ("conjunto", "medio"):
            mira_z += 0.09 * alto                                     # el texto del gancho va arriba: la cabeza, debajo
        cita = any(ln.get("tipo") == "cita" for ln in self.t_lineas(e["id"]))
        if cita and e["plano"] in ("conjunto", "general", "medio"):  # la tarjeta de la cita va abajo: las caras, arriba
            mira_z -= 0.13 * alto
        cam = dict(centro=(cx, cy), alto=alto, az=az, mira_z=mira_z, lente=P["lente"], fstop=P["fstop"])
        if not (e["proposito"] == "cierre" and self.az_gancho is not None):   # el cierre repite el gancho tal cual
            mejor = None
            for daz in (0, 15, -15, 30, -30, 45, -45, 60, -60):              # el primer azimut que no tapa nada
                cam["az"] = az + daz
                pos, mira, _, _, foco = self.pose_camara(E, cam, (E.f0 + E.f1) // 2)
                tap = max(self.M.tapado(E.esc, pos, Vector((px, py, self.M.altura(px, py) + z))) for px, py in pts
                          for z in (mira_z, CM.OJOS))
                if mejor is None or tap < mejor[0] - 1e-6: mejor = (tap, az + daz)
                if tap == 0: break
            cam["az"] = mejor[1]
        if len(pts) == 1 and obj in self.rigs and self.objeto.get(obj) in VERTICALES and not self.estado[obj]["carga"] \
                and e["plano"] in ("conjunto", "medio"):  # con cayado, el centro algo hacia su mano derecha: el palo no al borde
            psi = R(cam["az"] - 40)                       # su giro de frente (de tres cuartos, con la camara a su izquierda)
            cam["centro"] = (cx - 0.35 * math.cos(psi), cy - 0.35 * math.sin(psi))
        return cam

    def pose_camara(self, E, cam, f, objetivo_xy=None):
        u = E.frac(f); e = E.e
        if "fijo" in cam:
            pos, mira = cam["fijo"]; m = CM.movimiento(e["movimiento"], u, 1.0)
            pos = mira + (pos - mira) * m["mult"]
            return pos, mira, cam["lente"], cam["fstop"], cam.get("foco", mira)
        cx, cy = objetivo_xy or cam["centro"]; zs = self.M.altura(cx, cy)
        d = CM.distancia(cam["alto"], cam["lente"]); m = CM.movimiento(e["movimiento"], u, d)
        pos, mira, lente = CM.pose((cx, cy), zs, e["plano"], cam["az"] + m["daz"], alto=cam["alto"], suelo=self.M.altura,
                                   extra_alto=m["sube"], mult=m["mult"], mira_z=cam["mira_z"])
        foco = Vector((cx, cy, zs + (CM.OJOS if e["plano"] not in ("detalle",) else cam["mira_z"])))
        foco = foco + (pos - foco).normalized() * 0.45            # la cara, no el centro de la cabeza (con f/0.06 importa)
        return pos, mira, lente, cam["fstop"], foco

    # -------------------------------------------------------- una escena
    def escena(self, E, idx):
        e, fps, cl = E.e, self.fps, self.cl
        E.colocar(); f0, f1 = E.f0, E.f1
        presentes_ = {q["actor"] for q in e["presentes"]}
        for st in self.estado.values():                 # sigue cargandolo solo si el animal esta en la escena; el cierre
            if st["carga"] and (e["proposito"] == "cierre" or st["carga"] not in presentes_): st["carga"] = None   # = gancho
        self.visibilidad(E, f0)
        self.luz.poner(cl, f0, e["momento"], self.M.sitios[E.esc]["sol"])
        acciones = {}
        for ac in e["acciones"]: acciones.setdefault(ac["actor"], []).append(ac)
        tray = {}                     # caminos: posicion por fotograma de quien camina, corre o anda
        for a, acs in acciones.items():
            for ac in acs:
                if ac["accion"] in ("caminar", "correr", "andar") and ac["hacia"] and a in E.pos:
                    x0, y0 = E.pos[a]; x1, y1 = E.punto(ac["hacia"], x0, y0)
                    tray[a] = (ac, (x0, y0), (x1, y1))
        cam = self.camara(E, idx, tray)
        if e["proposito"] == "gancho": self.az_gancho = cam.get("az")
        p0, _, _, _, _ = self.pose_camara(E, cam, E.f0); E.pasillo = ((p0.x, p0.y), cam.get("centro") or (cam["foco"].x, cam["foco"].y))
        az_cam = cam.get("az", 0.0)
        # orientacion inicial: hacia 'mira' (actor, sitio o la camara, de tres cuartos desde su izquierda)
        yaw = {}
        for q in e["presentes"]:
            a = q["actor"]
            if a not in E.pos: continue
            x, y = E.pos[a]
            palo = a in self.rigs and self.objeto[a] in VERTICALES      # el cayado, mas de lado: que no cruce la cara
            hombro = a in self.rigs and self.rigs[a].get("modo_carga") == "hombros" and (
                self.estado[a]["carga"] or any(ac["actor"] == a and ac["accion"] == "cargar" for ac in e["acciones"]))
            frente = (az_cam - (40 if palo else 25)) if a in self.rigs else az_cam - 60
            # giro del cuerpo respecto a la camara (0 = de frente; negativo = la camara le ve el lado izquierdo)
            lo, hi = ((-60.0, -12.0) if palo else (-55.0, 30.0)) if a in self.rigs else (-110.0, 110.0)
            if hombro: frente, lo, hi = az_cam + 4, -6.0, 12.0            # a hombros: casi de frente, el cordero junto a la cabeza
            if e["plano"] == "subjetivo" and q["mira"] in ("maestro", "camara") and cam.get("maestro"):
                yaw[a] = yaw_hacia(x, y, *cam["maestro"]) - (0 if a in self.rigs else 40)     # a los ojos del espectador
            elif q["mira"] == "camara" or e["plano"] == "subjetivo" and q["mira"] == "maestro": yaw[a] = frente
            else:                    # "trampa a camara": mira hacia su objetivo, pero el cuerpo nunca a mas de 55 grados
                tx, ty = E.punto(q["mira"])
                obj_yaw = yaw_hacia(x, y, tx, ty) if math.hypot(tx - x, ty - y) > 0.2 else frente
                yaw[a] = az_cam + max(lo, min(hi, angulo(obj_yaw - az_cam)))
        lineas = [ln for ln in self.t_lineas(e["id"]) if ln["quien"] in self.rigs]
        emo = {q["actor"]: q["emocion"] for q in e["presentes"]}
        # carga: el animal pasa a hombros en la mitad de la accion
        for a, acs in acciones.items():
            for ac in acs:
                if ac["accion"] == "cargar" and ac["hacia"] in self.animales and a in self.cargas:
                    fm = AM.impar(E.fr(ac["inicio"] + 0.45 * (ac["fin"] - ac["inicio"])))
                    E.cambio_carga = (a, ac["hacia"], fm)
        frames = list(range(AM.impar(f0), f1 + 1, 2))
        recorrido = {a: 0.0 for a in self.rigs}; prev = None
        sigue = e["objetivo"] if e["objetivo"] in tray and "centro" in cam else None
        for f in frames:
            u = E.frac(f); objetivo_xy = None
            if sigue:                 # la camara acompana a quien camina (travelling): el centro se mueve con el
                ac, (x0, y0), (x1, y1) = tray[sigue]
                k = min(1.0, max(0.0, (u - ac["inicio"]) / max(0.05, ac["fin"] - ac["inicio"])))   # como su paso
                objetivo_xy = (cam["centro"][0] + (x1 - x0) * k, cam["centro"][1] + (y1 - y0) * k)
            if getattr(E, "cambio_carga", None) and f == E.cambio_carga[2]:
                a, an, _ = E.cambio_carga; self.estado[a]["carga"] = an; self.visibilidad(E, f)
            for a in [q["actor"] for q in e["presentes"]]:
                if a not in E.pos: continue
                x, y = E.pos[a]; yw = yaw.get(a, 0.0); canales = {}
                if a in tray:
                    ac, (x0, y0), (x1, y1) = tray[a]
                    k = min(1.0, max(0.0, (u - ac["inicio"]) / max(0.05, ac["fin"] - ac["inicio"])))
                    x, y = x0 + (x1 - x0) * k, y0 + (y1 - y0) * k
                    if 0.0 < k < 1.0 or (k == 1.0 and u <= ac["fin"] + 0.02):
                        yw = yaw_hacia(x0, y0, x1, y1)
                        if a in self.rigs:
                            canales.update(AM.Minifig.paso(math.hypot(x1 - x0, y1 - y0) * k, 45.0 if ac["accion"] == "correr" else 30.0))
                    elif k >= 1.0: yw = yaw_hacia(x0, y0, x1, y1)
                if a in self.rigs: self.minifig(E, a, f, u, x, y, yw, canales, acciones.get(a, []), emo.get(a, "neutral"), lineas)
                else: self.animal(E, a, f, u, x, y, yw, acciones.get(a, []))
            pos, mira, lente, fstop, foco = self.pose_camara(E, cam, f, objetivo_xy)
            prev = CM.claves_camara(cl, self.cam, f, pos, mira, lente, fstop, foco, prev)
            noche = e["momento"] == "noche"
            cl.put(self.rel.data, "energy", 0, f, CM.RELLENO.get(e["plano"], 200.0) * (0.7 if noche else 1.0))
            self.farol_en(E, f, noche, cam)
        self.info.append(dict(id=e["id"], escenario=E.esc, plano=e["plano"], az=round(cam.get("az", 0.0), 1),
                              f0=f0, f1=f1, presentes=list(E.pos)))

    def t_lineas(self, eid):
        return next(x for x in self.t["escenas"] if x["id"] == eid)["lineas"]

    def farol_en(self, E, f, noche, cam):
        obj = E.e["objetivo"] if E.e["objetivo"] in self.rigs else next((a for a in E.pos if a in self.rigs), None)
        if not noche or not obj:
            self.cl.put(self.farol.data, "energy", 0, f, 0.0); return
        rig = self.rigs[obj]; x, y = rig.location.x, rig.location.y
        fc = self.cl.c.get((rig, "location", 0), {}); x = fc.get(f, x); y = self.cl.c.get((rig, "location", 1), {}).get(f, y)
        a = R(cam.get("az", 0.0) - 40)
        px, py = x + 1.3 * math.sin(a), y - 1.3 * math.cos(a)
        for i, v in enumerate((px, py, self.M.altura(x, y) + 3.6)): self.cl.put(self.farol, "location", i, f, v)
        self.cl.put(self.farol.data, "energy", 0, f, 85.0)

    def minifig(self, E, a, f, u, x, y, yw, canales, acs, emocion, lineas):
        rig = self.rigs[a]; c = dict(self.base[a])
        if self.estado[a]["carga"]: c.update(json.loads(rig.get("pose_carga", "{}")))
        for ac in acs:
            if ac["accion"] in ("caminar", "correr", "andar", "mirar", "girar", "quieto"): continue
            if ac["accion"] == "cargar":
                k = (u - ac["inicio"]) / max(0.05, ac["fin"] - ac["inicio"])
                if 0.0 <= k <= 0.45: c.update(torso_x=30 * AM.suave(k / 0.45), brazo_L=-60, brazo_R=-60)
                elif 0.45 < k < 1.0: c["torso_x"] = 30 * (1 - AM.suave((k - 0.45) / 0.55))
                continue
            if ac["inicio"] <= u <= ac["fin"] + 1e-6:
                k = (u - ac["inicio"]) / max(0.05, ac["fin"] - ac["inicio"])
                c.update(accion_minifig(ac["accion"], k, f, self.fps, objeto=self.objeto[a] != "ninguno" or bool(self.estado[a]["carga"])))
                if ac["accion"] in ("murmurar", "senalar", "llamar") and ac["hacia"]:     # la cabeza, hacia el otro
                    tx, ty = E.punto(ac["hacia"])
                    if math.hypot(tx - x, ty - y) > 0.2:
                        c["cabeza_y"] = max(-40.0, min(40.0, angulo(yaw_hacia(x, y, tx, ty) - yw))) * AM.suave(min(1, k * 4))
        for ac in acs:                                              # mirar / girar: gira hacia 'hacia'
            if ac["accion"] in ("mirar", "girar") and ac["hacia"] and u >= ac["inicio"]:
                tx, ty = E.punto(ac["hacia"]); dest = yaw_hacia(x, y, tx, ty)
                k = AM.suave((u - ac["inicio"]) / max(0.05, ac["fin"] - ac["inicio"]))
                if ac["accion"] == "girar": yw = yw + angulo(dest - yw) * k
                else: yw = yw + angulo(dest - yw) * k * 0.7; c["cabeza_y"] = c.get("cabeza_y", 0) + angulo(dest - yw) * k
        if canales and self.estado[a]["carga"]:                  # cargando: los brazos no se balancean al andar
            canales = {k: v for k, v in canales.items() if not k.startswith("brazo")}
        elif canales and self.objeto[a] in VERTICALES:         # con cayado: el brazo que lo lleva apenas se mueve
            canales = dict(canales, brazo_R=c.get("brazo_R", 0) + 0.25 * canales.get("brazo_R", 0))
        c.update(canales)
        c.update(x=x, y=y, yaw=yw)
        mf = AM.Minifig.__new__(AM.Minifig); mf.rig = rig; mf.cl = self.cl; mf.base = {}; mf.x, mf.y = x, y; mf.yaw = yw
        mf.poner(f, c)
        self.cl.put(rig, "location", 2, f, self.M.altura(x, y))
        # cara: emocion de la escena o de su linea; boca con los visemas de su voz (LipSync LEGO) o, sin ellos, con la
        # envolvente (3 aperturas); parpadeo cada 2,5-4,5 s
        ap = 0; em = emocion; visema = None
        for ln in lineas:
            vis = ln.get("visemas") if self.lipsync else None
            if ln["quien"] != a: continue
            if vis and vis[0][0] <= f <= vis[-1][0]:                # la pista puede empezar en el impar anterior
                visema = next(v for fr, v in reversed(vis) if fr <= f)
                em = ln["emocion"] if ln["emocion"] not in ("susurro", "misterioso") else em
            elif not vis and ln["inicio"] <= f < ln["fin"]:
                env = ln.get("envolvente") or []; i = f - ln["inicio"]
                v = max(env[i] if i < len(env) else 0.0, env[i + 1] if i + 1 < len(env) else 0.0)
                ap = 2 if v > UMBRAL_BOCA[1] else 1 if v > UMBRAL_BOCA[0] else 0
                em = ln["emocion"] if ln["emocion"] not in ("susurro", "misterioso") else em
        t = f / self.fps; pp = False
        if t >= self.parpadeo[a]:
            pp = True; self.parpadeo[a] = t + self.rnd.uniform(2.5, 4.5)
        nt = self.caras[a].node_tree; N = nt.nodes
        r_cara = MF.rasgos_cara(em, ap, pp)
        for nombre in ("idx_cejas", "idx_ceja_der", "idx_ojos", "idx_ojo_der", "idx_bocas", "idx_extra", "mirada", "mirada_y"):
            if nombre in N:
                self.cl.put(nt, f'nodes["{nombre}"].outputs[0].default_value', 0, f, r_cara[nombre])
        if self.lipsync:
            fam = em if em in self.filas_visema else self.mapa_visema.get(em, "neutral")
            fila = self.filas_visema.index(fam) if fam in self.filas_visema else self.filas_visema.index("neutral")
            self.cl.put(nt, 'nodes["lipsync_activo"].outputs[0].default_value', 0, f, 1.0 if visema else 0.0)
            self.cl.put(nt, 'nodes["idx_visema"].outputs[0].default_value', 0, f, float(self.visemas.index(visema or "reposo")))
            self.cl.put(nt, 'nodes["idx_emocion_boca"].outputs[0].default_value', 0, f, float(fila))

    def animal(self, E, a, f, u, x, y, yw, acs):
        obs = self.animales[a]; info = E.animales[a]; cl = self.cl
        if info["cantidad"] > 1: return self.rebano(E, a, f, u, acs)
        ob = obs[0]; z = self.M.altura(x, y); cab = 0.0; dx = 0.0; salto = 0.0
        for ac in acs:
            if not (ac["inicio"] <= u <= ac["fin"] + 1e-6): continue
            k = (u - ac["inicio"]) / max(0.05, ac["fin"] - ac["inicio"])
            if ac["accion"] == "temblar": dx = 0.025 * (1 if (f // 2) % 2 else -1)
            elif ac["accion"] == "pastar": cab = -14 * AM.suave(0.5 + 0.5 * math.sin(2 * math.pi * f / self.fps / 2.6))
            elif ac["accion"] == "balar": cab = 14 * AM.campana(min(1, k * 2.5))
            elif ac["accion"] in ("andar", "correr"):
                salto = (0.14 if ac["accion"] == "correr" else 0.09) * abs(math.sin(2 * math.pi * f / self.fps * 2.2))
                cab = 4 * math.cos(2 * math.pi * f / self.fps * 2.2)
        a_ = R(yw); cx, cy = x + dx * math.cos(a_), y + dx * math.sin(a_)
        for i, v in enumerate((cx, cy, z + salto)): cl.put(ob, "location", i, f, v)
        cl.put(ob, "rotation_euler", 0, f, R(cab)); cl.put(ob, "rotation_euler", 2, f, R(yw))

    def rebano(self, E, a, f, u, acs):
        """Rebano: esparcido por su sitio (o dentro del redil); 'desfilar' hace pasar unas ovejas en fila por 'hacia'."""
        obs = self.animales[a]; cl = self.cl; s = self.M.sitio(E.esc, next(q["sitio"] for q in E.e["presentes"] if q["actor"] == a))
        if not hasattr(E, "rebano"): E.rebano = {}
        if a not in E.rebano:
            rnd = random.Random(E.e["id"] * 31); pos = []
            dentro = self.M.sitios[E.esc]["sitios"].get("dentro_redil")
            for k, ob in enumerate(obs):
                for _ in range(40):
                    if dentro and (k % 3 or s is dentro):
                        x0, y0, x1, y1 = dentro["caja"]; x, y = rnd.uniform(x0, x1), rnd.uniform(y0, y1)
                    else:
                        r = 1.2 * math.sqrt(len(obs)) * 0.55; x, y = s["x"] + rnd.uniform(-r, r), s["y"] + rnd.uniform(-r * 0.6, r)
                    if all(math.dist((x, y), p[:2]) > 1.05 for p in pos) and all(math.dist((x, y), q) > 1.3 for k2, q in E.pos.items() if k2 != a) \
                            and E.libre_de_camara(x, y, 2.4):
                        break
                pos.append((x, y, rnd.uniform(-180, 180), rnd.random()))
            des = next((ac for ac in acs if ac["accion"] == "desfilar"), None)
            E.rebano[a] = dict(pos=pos, desfile=None)
            if des and des["hacia"]:
                h = self.M.sitio(E.esc, des["hacia"]); px, py = h.get("paso", (h["x"], h["y"]))
                dentro = self.M.sitios[E.esc]["sitios"].get("dentro_redil")
                ruta = [(px - 1.0, py - 8.0), (px, py - 1.6), (px, py + 1.2)] + ([(dentro["x"] + 1.0, dentro["y"])] if dentro else [])
                E.rebano[a]["desfile"] = dict(ruta=ruta, n=min(8, len(obs)), ac=des)
            dsf = E.rebano[a]["desfile"]
            for k, ob in enumerate(obs):                     # los quietos: una clave por escena
                if dsf and k < dsf["n"]: continue
                x, y, yw, _ = pos[k]; z = self.M.altura(x, y)
                for i, v in enumerate((x, y, z)): cl.put(ob, "location", i, E.f0, v)
                cl.put(ob, "rotation_euler", 0, E.f0, R(-10 if pos[k][3] < 0.4 else 0)); cl.put(ob, "rotation_euler", 2, E.f0, R(yw))
        dsf = E.rebano[a]["desfile"]
        pastan = any(ac["accion"] == "pastar" for ac in acs)
        if pastan:                                           # unas pocas pastan de verdad (las demas, con la cabeza baja)
            for k, ob in enumerate(obs[:12]):
                if dsf and k < dsf["n"]: continue
                x, y, yw, fase = E.rebano[a]["pos"][k]
                cl.put(ob, "rotation_euler", 0, f, R(-14 * AM.suave(0.5 + 0.5 * math.sin(2 * math.pi * (f / self.fps / 2.6 + fase)))))
        if dsf:
            d = dsf; ruta = d["ruta"]; L = [0.0]
            for p, q in zip(ruta, ruta[1:]): L.append(L[-1] + math.dist(p, q))
            k_u = (u - d["ac"]["inicio"]) / max(0.05, d["ac"]["fin"] - d["ac"]["inicio"])
            vel = (L[-1] + 1.4 * d["n"]) / 1.0
            for k, ob in enumerate(obs[:d["n"]]):
                sdist = max(0.0, min(L[-1], k_u * vel - 1.4 * k))
                j = max(0, min(len(ruta) - 2, next((i for i in range(len(L) - 1) if L[i] <= sdist <= L[i + 1]), len(L) - 2)))
                tt = (sdist - L[j]) / max(1e-6, L[j + 1] - L[j]); (x0, y0), (x1, y1) = ruta[j], ruta[j + 1]
                x, y = x0 + (x1 - x0) * tt, y0 + (y1 - y0) * tt; yw = yaw_hacia(x0, y0, x1, y1)
                mov = 0 < sdist < L[-1]
                z = self.M.altura(x, y) + (0.09 * abs(math.sin(2 * math.pi * f / self.fps * 2.2 + k)) if mov else 0.0)
                for i, v in enumerate((x, y, z)): cl.put(ob, "location", i, f, v)
                cl.put(ob, "rotation_euler", 2, f, R(yw)); cl.put(ob, "rotation_euler", 0, f, R(4 * math.cos(2 * math.pi * f / self.fps * 2.2 + k) if mov else 0))

    # -------------------------------------------------------- todo
    def animar(self):
        self.az_gancho = None
        for idx, e in enumerate(self.g["escenas"]):
            te = next(x for x in self.t["escenas"] if x["id"] == e["id"])
            E = Escena(e, te, self.M, self.g, self.estado)
            self.escena(E, idx)
        self.sc.frame_start = 1; self.sc.frame_end = self.t["frame_fin"]; self.sc.render.fps = self.fps
        n = self.cl.escribir()
        return dict(claves=n, escenas=self.info, fotogramas=self.t["frame_fin"])

def etapa_animacion(a, g, params):
    dirp = a["proyecto"]; t = leer(os.path.join(dirp, "tiempos.json"))
    M = Mundo(); an = Animador(g, t, params, M)
    inf = an.animar()
    # en dos: ninguna clave en fotogramas pares (comprobacion)
    pares = 0
    for ob in list(bpy.data.objects) + list(bpy.data.materials):
        idb = ob.node_tree if isinstance(ob, bpy.types.Material) and ob.node_tree else ob
        ad = getattr(idb, "animation_data", None)
        if not ad or not ad.action: continue
        for fc in GB.channelbag(idb).fcurves:
            pares += sum(1 for k in fc.keyframe_points if int(k.co.x) % 2 == 0 and int(k.co.x) > 1)
    inf["claves_en_pares"] = pares
    ajustes_render(bpy.context.scene, params, gpu=False)
    return inf

def main():
    a = GB.argumentos(); dirp = a["proyecto"]
    proy, params = GB.proyecto(dirp)
    g = leer(os.path.join(dirp, "guion.json")); etapa = a["etapa"]; t0 = time.time()
    if etapa == "personajes": inf = etapa_personajes(a, g, params)
    elif etapa == "escena": inf = etapa_escena(a, g, params)
    elif etapa == "animacion": inf = etapa_animacion(a, g, params)
    else: raise SystemExit(f"etapa desconocida: {etapa}")
    if a.get("salida"):
        bpy.context.preferences.filepaths.save_version = 0
        GB.guardar(a["salida"])
    inf["segundos_blender"] = round(time.time() - t0, 1)
    print("INFORME " + json.dumps(inf, ensure_ascii=False))

if __name__ == "__main__":
    main()
