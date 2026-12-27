# FABRICA DE MINIFIGURAS LEGO con piezas LDraw (estilo parabola), para Blender 5.2 sin interfaz.
#
# - Biblioteca de piezas (comic/lego/piezas_minifig.blend): cada pieza LDraw se importa UNA vez, en un proceso de Blender
#   aparte y en un archivo limpio (ImportLDraw reutiliza mallas por nombre y guarda sus ultimas opciones: aqui todas van
#   explicitas), y se guarda horneada como malla "LD_<pieza>" con el origen LDraw, 1 LDU = 0.04 (escala de minifigura de
#   ciudad_realista.py) y los ejes del importador: LDraw (-Y arriba, frente -Z) -> Blender (+Z arriba, frente -Y).
# - Ensamblaje: posiciones del atajo oficial 76382p8l (torso + brazos + manos) y de 3815b/3816c/3817c (cadera y piernas),
#   en LDU relativas al origen del torso (su cara de arriba); la planta de los pies queda a 72 LDU y el stud de la cabeza a
#   100 LDU (4.0 de Blender).
# - Rig con los nombres de anim/scripts/rig_minifigs.py: raiz, cuerpo, torso, cabeza, brazo.L/R, mano.L/R, agarre.L/R,
#   pierna.L/R. Cada pieza es rigida y cuelga de la cola de su hueso. Ejes de giro (todos en el X o el Y local del hueso):
#     brazo.S  X = eje del hombro (0 = brazo caido, -90 = brazo al frente, -180 = arriba)
#     mano.S   Y = eje de la muneca (giro de la mano)
#     pierna.S X = eje de la cadera (negativo = pierna adelante)
#     cabeza   Y = girar (guinada), X = asentir; torso igual; raiz Y = orientacion de la figura
# - Materiales: grupo "LEGO realista" (buildings/scripts/lego_realista.py) con el color de la paleta Mecabricks, sin
#   logos de stud. La cabeza lleva la cara animada: atlas de comic/caras.py proyectados en cilindro con las coordenadas
#   de objeto (sin UV) y tres nodos Value con clave (cejas, ojos, boca) + mirada.
#
# Uso como modulo (dentro de Blender):  sys.path.insert(0, comic/blender); import minifig as MF
#   rig = MF.crear_minifig("pastor", MF.PASTOR)        # pide a la biblioteca las piezas que falten
# Uso como script:
#   blender -b --factory-startup -P minifig.py -- --importar 3626c 973 ...      (solo biblioteca)
#   blender -b --factory-startup -P minifig.py -- --prueba pastor --salida DIR    (fichas de frente, 3/4, perfil y pose)
#   blender -b --factory-startup -P minifig.py -- --prueba cara --salida DIR      (6 fotogramas con la cara animada)
import bpy, os, sys, math, json, subprocess, time, re
from mathutils import Matrix, Vector

AQUI = os.path.dirname(os.path.abspath(__file__)); COMIC = os.path.dirname(AQUI)
if AQUI not in sys.path: sys.path.insert(0, AQUI)
LEGO = os.path.join(COMIC, "lego")
BIBLIOTECA = os.path.join(LEGO, "piezas_minifig.blend")
CARAS = os.path.join(LEGO, "caras")
LDRAW = os.path.expanduser("~/ldraw")
BLENDER = os.path.expanduser("~/.local/bin/blender")
_LR = os.path.expanduser("~/blender/buildings/scripts")
if _LR not in sys.path: sys.path.insert(0, _LR)
import lego_realista as LR

LDU = 0.04                                        # unidades de Blender por LDU
C = Matrix.Rotation(-math.pi / 2, 4, 'X')         # LDraw -> Blender (comprobado con la pieza 49492 en la prueba)
C3 = C.to_3x3()
SUELO_LDU = 72.0                                  # del origen del torso a la planta de los pies
R = math.radians

# ------------------------------------------------------------------ piezas y posiciones (LDraw, LDU)
def Mld(t=(0, 0, 0), rot=None):
    M = (rot.to_3x3() if rot is not None else Matrix.Identity(3)).to_4x4(); M.translation = Vector(t); return M

def Rx(g): return Matrix.Rotation(R(g), 4, 'X')
def Ry(g): return Matrix.Rotation(R(g), 4, 'Y')
def Rz(g): return Matrix.Rotation(R(g), 4, 'Z')

INCL_HOMBRO = 9.782                               # caida del eje del hombro (atajo 76382: 0.985 / 0.17)
BRAZO = {"R": Mld((-15.552, 9, 0), Rz(INCL_HOMBRO)), "L": Mld((15.552, 9, 0), Rz(-INCL_HOMBRO))}
MANO_REL = {"R": Mld((-4.995, 18.89, -9.898), Rx(45)), "L": Mld((4.995, 18.89, -9.898), Rx(45))}   # en el brazo
AGARRE = Vector((0.0, -0.8229, -9.8948))          # centro del agarre en la mano (!HELP de 3820)
EJE_AGARRE = Vector((0.0, math.cos(R(14.5)), math.sin(R(14.5))))   # eje del hueco de la mano (hacia abajo-atras)
CABEZA = Mld((0, -24, 0))
CADERA = Mld((0, 32, 0))
PIERNA = Mld((0, 44, 0))                          # eje del pasador de la cadera (3815b: cilindro a y = 12)
PIEZA = dict(cabeza="3626c", torso="973", cadera="3815b", pierna_R="3816c", pierna_L="3817c", brazo_R="3818",
             brazo_L="3819", mano="3820", tunica="36036")

def B(M):
    """Matriz LDraw (LDU, relativa al torso) -> matriz de objeto en Blender (figura con los pies en z = 0)."""
    M = M.copy(); M.translation = M.translation * LDU
    return Matrix.Translation((0, 0, SUELO_LDU * LDU)) @ C @ M @ C.inverted()

def punto(M, p=(0, 0, 0)): return B(M) @ (C3 @ (Vector(p) * LDU))
def eje(M, e): return (B(M).to_3x3() @ (C3 @ Vector(e))).normalized()

def marco(origen, x, y):
    y = y.normalized(); z = x.cross(y).normalized(); x = y.cross(z).normalized()
    M = Matrix((x, y, z)).transposed().to_4x4(); M.translation = origen; return M

# ------------------------------------------------------------------ biblioteca de piezas
OPCIONES_IMPORT = dict(ldrawPath=LDRAW, realScale=1.0, resPrims='High', smoothParts=True, look='normal',
                       colourScheme='lgeo', defaultColour='15', addGaps=False, curvedWalls=True, importCameras=False,
                       linkParts=False, numberNodes=False, positionOnGround=False, flatten=False,
                       submodelCollections=False, animateSteps=False, expandSubmodels=True, minifigHierarchy=False,
                       useUnofficialParts=True, useTextures=False, packEmbeddedImages=False, useLogoStuds=False,
                       instanceStuds=False, resolveNormals='guess', bevelEdges=True, bevelWidth=0.5, bakeBevels=True,
                       addEnvironment=False, positionCamera=False)

VERSION_BIBLIOTECA = 5          # subirla al cambiar la importacion: la biblioteca se rehace entera
COLOR_PRINCIPAL = "383"         # color 16 al importar: uno que no use ningun estampado, para separar el color de la pieza
SIN_BISEL = {"49492", "95049", "95050", "87994", "30374", "63965", "99784"}   # palos y barras: el bisel marca los tramos
ANGULO_ARISTA = 48              # aristas mas agudas que esto, duras (los biseles de 45 grados quedan suaves)
ORGANICAS = {"1569", "1569p01", "1570", "95341p02", "30381", "30287", "18927", "95341", "87621", "1410", "64452", "88291", "4493c00", "95342",
             "48812", "6649", "10052", "15501", "2676", "3177", "50231", "99464", "20551"}   # animales, telas y barbas
ANGULO_ORGANICO = 75

def importar_pieza(pid):
    """Importa una pieza .dat en la escena actual y devuelve su malla horneada 'LD_<pid>' (origen LDraw, sin materiales):
    vertices soldados, todo suave y aristas duras por angulo (las curvas organicas, como capuchas y pelos, salen lisas).
    Ranura 0 = color de la pieza; las demas, colores fijos de su estampado (ojos, cuernos...), en me["colores"]."""
    import bmesh, re
    antes = set(bpy.data.objects)
    opciones = dict(OPCIONES_IMPORT, bevelEdges=pid not in SIN_BISEL, defaultColour=COLOR_PRINCIPAL)
    bpy.ops.import_scene.importldraw(filepath=f"{LDRAW}/parts/{pid}.dat", **opciones)
    nuevos = [o for o in bpy.data.objects if o not in antes]
    dg = bpy.context.evaluated_depsgraph_get()
    bm = bmesh.new()
    escala = Matrix.Scale(LDU / 0.0004, 4)
    colores = ["16"]
    for o in nuevos:
        if o.type != 'MESH' or o.name.startswith("LegoGroundPlane"): continue
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
        me.transform(escala @ o.matrix_world)
        ranura = []
        for m in me.materials:
            c = re.match(r"Material_(\d+)_", m.name if m else "")
            c = c.group(1) if c and c.group(1) != COLOR_PRINCIPAL else "16"
            if c not in colores: colores.append(c)
            ranura.append(colores.index(c))
        if ranura: me.polygons.foreach_set("material_index", [ranura[p.material_index] for p in me.polygons])
        else: me.polygons.foreach_set("material_index", [0] * len(me.polygons))
        bm.from_mesh(me); bpy.data.meshes.remove(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.002 * LDU)
    out = bpy.data.meshes.new("LD_" + pid); bm.to_mesh(out); bm.free()
    idx = [0] * len(out.polygons); out.polygons.foreach_get("material_index", idx)
    out.materials.clear()                                   # (clear() pone todos los indices a 0: se restauran despues)
    for _ in colores: out.materials.append(None)
    out.polygons.foreach_set("material_index", idx)
    out["colores"] = colores
    out.shade_smooth(); out.set_sharp_from_angle(angle=R(ANGULO_ORGANICO if pid in ORGANICAS else ANGULO_ARISTA))
    out["ldraw"] = pid; out.use_fake_user = True
    for o in nuevos: bpy.data.objects.remove(o)
    bpy.context.scene.render.engine = 'BLENDER_EEVEE'        # ImportLDraw cambia el motor a Cycles
    return out

_REHACER = set()          # piezas de una biblioteca antigua: se vuelven a importar todas en la primera llamada
def piezas_en_biblioteca():
    if not os.path.exists(BIBLIOTECA): return set()
    with bpy.data.libraries.load(BIBLIOTECA) as (src, dst):
        piezas = {n[3:] for n in src.meshes if n.startswith("LD_")}
        version = [n for n in src.texts if n.startswith("version_")]
    if version != [f"version_{VERSION_BIBLIOTECA}"]:          # biblioteca de una version anterior: se rehace
        _REHACER.update(piezas); os.remove(BIBLIOTECA); return set()
    return piezas

def asegurar_piezas(pids):
    """Importa en un proceso aparte las piezas que falten en la biblioteca."""
    hay = piezas_en_biblioteca()                              # primero: puede llenar _REHACER
    faltan = sorted((set(pids) | _REHACER) - hay); _REHACER.clear()
    if not faltan: return []
    os.makedirs(LEGO, exist_ok=True)
    r = subprocess.run([BLENDER, "-b", "--factory-startup", "-P", os.path.abspath(__file__), "--", "--importar"] + faltan,
                       capture_output=True, text=True, timeout=1800)
    if r.returncode != 0 or "Traceback" in r.stderr + r.stdout or "BIBLIOTECA_OK" not in r.stdout:
        raise RuntimeError(f"no pude importar {faltan}:\n{(r.stdout + r.stderr)[-3000:]}")
    return faltan

def malla(pid):
    """Malla 'LD_<pid>' en el archivo actual (anadida desde la biblioteca la primera vez)."""
    me = bpy.data.meshes.get("LD_" + pid)
    if me: return me
    asegurar_piezas([pid])
    with bpy.data.libraries.load(BIBLIOTECA, link=False) as (src, dst): dst.meshes = ["LD_" + pid]
    me = dst.meshes[0]
    for i, c in enumerate(list(me.get("colores", []))[1:], 1):     # estampado: colores fijos en la malla
        me.materials[i] = material_color(int(c))
    return me

def construir_biblioteca(pids):
    import addon_utils
    if os.path.exists(BIBLIOTECA): bpy.ops.wm.open_mainfile(filepath=BIBLIOTECA)
    else: bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("io_scene_importldraw", default_set=False)
    hechas = []
    for pid in pids:
        if bpy.data.meshes.get("LD_" + pid): continue
        me = importar_pieza(pid)
        hechas.append((pid, len(me.vertices), [round(v, 3) for v in caja(me)]))
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    for m in list(bpy.data.materials): bpy.data.materials.remove(m)
    for t in list(bpy.data.texts): bpy.data.texts.remove(t)
    bpy.data.texts.new(f"version_{VERSION_BIBLIOTECA}").use_fake_user = True
    bpy.ops.outliner.orphans_purge(do_recursive=True) if bpy.context.area else None
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=BIBLIOTECA)
    print("BIBLIOTECA_OK", json.dumps(hechas))

def caja(me):
    xs = [v.co.x for v in me.vertices]; ys = [v.co.y for v in me.vertices]; zs = [v.co.z for v in me.vertices]
    return (min(xs), min(ys), min(zs), max(xs), max(ys), max(zs))

# ------------------------------------------------------------------ colores y materiales
_PAL = {}
def color_ldraw(code):
    """Color lineal (RGBA) de un codigo LDraw: paleta Mecabricks del proyecto; si falta, el hex de LDConfig."""
    if not _PAL:
        _PAL["paleta"] = {int(k): v for k, v in json.load(open(LR.PALETA)).items()}
        _PAL["cod"] = LR.leer_ldconfig()
        _PAL["hex"] = {}
        for l in open(LR.LDCONFIG, encoding="utf-8", errors="replace"):
            m = re.match(r"0\s+!COLOUR\s+\S+\s+CODE\s+(\d+)\s+VALUE\s+#([0-9A-Fa-f]{6})", l)
            if m: _PAL["hex"][int(m.group(1))] = m.group(2)
    lid = _PAL["cod"].get(int(code))
    if lid in _PAL["paleta"]: return tuple(_PAL["paleta"][lid])
    h = _PAL["hex"][int(code)]
    lin = lambda c: c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return tuple(lin(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4)) + (1.0,)

def _realista(nt, x=200, y=0):
    sol, _ = LR.crear_realista()
    g = nt.nodes.new('ShaderNodeGroup'); g.node_tree = sol; g.location = (x, y)
    g.inputs["Logos"].default_value = 0.0; g.inputs["Unidad"].default_value = 1.0
    geo = nt.nodes.new('ShaderNodeNewGeometry'); geo.location = (x - 250, y - 300)
    nt.links.new(geo.outputs["Normal"], g.inputs["Normal"])
    out = nt.nodes.new('ShaderNodeOutputMaterial'); out.location = (x + 300, y)
    nt.links.new(g.outputs["Shader"], out.inputs["Surface"])
    return g

RUGOSIDAD = {"tela": 0.34, "pelo": 0.22, "plastico": None, "mate": 0.5}    # None: la del grupo (ABS brillante, 0.10)

def material_color(code, acabado="plastico"):
    nombre = f"MF {int(code)}" + ("" if acabado == "plastico" else f" {acabado}")
    m = bpy.data.materials.get(nombre)
    if m: return m
    m = bpy.data.materials.new(nombre); nt = m.node_tree if m.node_tree else None
    if nt is None: m.use_nodes = True; nt = m.node_tree
    nt.nodes.clear()
    col = color_ldraw(code)
    g = _realista(nt); g.inputs["Color"].default_value = col
    if RUGOSIDAD.get(acabado) is not None: g.inputs["Rugosidad"].default_value = RUGOSIDAD[acabado]
    m.diffuse_color = col
    return m

def _imagen(ruta):
    im = bpy.data.images.load(ruta, check_existing=True)
    im.colorspace_settings.name = 'sRGB'; im.alpha_mode = 'STRAIGHT'
    return im

LIPSYNC_REPO = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "lipsync_lego")

def lipsync_adaptador():
    """Modulo del adaptador minifig_ldraw de la extension LipSync LEGO (desde el repo: los procesos con
    --factory-startup no cargan extensiones), o None si no esta."""
    import sys, importlib
    if not os.path.isdir(os.path.join(LIPSYNC_REPO, "lipsync_lego")): return None
    if LIPSYNC_REPO not in sys.path: sys.path.insert(0, LIPSYNC_REPO)
    try: return importlib.import_module("lipsync_lego.adaptadores.minifig_ldraw")
    except ImportError as e:
        print("minifig: sin LipSync LEGO:", e); return None

def material_cara(nombre, piel, base="vacia", visemas=True):
    """Cara animada sobre la cabeza 3626c: piel + base del personaje + cejas + ojos + boca (atlas de caras.py).
    Con visemas (y LipSync LEGO en el repo), lleva ya la capa de visemas, apagada (lipsync_activo = 0)."""
    meta = json.load(open(os.path.join(CARAS, "caras.json")))
    m = bpy.data.materials.new(f"MF cara {nombre}"); nt = m.node_tree if m.node_tree else None
    if nt is None: m.use_nodes = True; nt = m.node_tree
    nt.nodes.clear(); s = LR.S(nt)
    g = _realista(nt, 1400, 0)
    tc = s.n('ShaderNodeTexCoord', -1400, 0)
    sep = s.n('ShaderNodeSeparateXYZ', -1200, 0); s.L(tc.outputs["Object"], sep.inputs[0])
    theta = s.m('ARCTAN2', sep.outputs["X"], s.m('MULTIPLY', sep.outputs["Y"], -1.0))     # 0 = frente (-Y)
    u = s.m('ADD', s.m('DIVIDE', theta, math.pi), 0.5)
    y_ldu = s.m('DIVIDE', sep.outputs["Z"], -LDU)                                         # LDU bajo lo alto de la cabeza
    v = s.m('SUBTRACT', 1.0, s.m('DIVIDE', s.m('SUBTRACT', y_ldu, meta["y0_ldu"]), meta["alto_ldu"]))
    dentro = s.m('MULTIPLY', s.m('MULTIPLY', s.m('GREATER_THAN', u, 0.0), s.m('LESS_THAN', u, 1.0)),
                 s.m('MULTIPLY', s.m('GREATER_THAN', v, 0.0), s.m('LESS_THAN', v, 1.0)))
    color = color_ldraw(piel)
    rgb = s.n('ShaderNodeRGB', -200, 400); rgb.outputs[0].default_value = color; actual = rgb.outputs[0]
    mirada = s.n('ShaderNodeValue', -1200, -400, label="mirada", name="mirada"); mirada.outputs[0].default_value = 0.0
    capas = [("base", f"base_{base}.png", 1, None)] + [(c, f"{c}.png", len(meta[c]), c) for c in ("cejas", "ojos", "bocas")]
    for k, (capa, archivo, n, idx_nombre) in enumerate(capas):
        y0 = -300 * k
        if idx_nombre:
            idx = s.n('ShaderNodeValue', -1200, y0 - 120, label=f"idx_{capa}", name=f"idx_{capa}"); idx.outputs[0].default_value = 0.0
            fila = s.m('SUBTRACT', float(n - 1), idx.outputs[0])
            va = s.m('DIVIDE', s.m('ADD', fila, v), float(n))
        else:
            va = v
        ua = s.m('SUBTRACT', u, s.m('MULTIPLY', mirada.outputs[0], 0.035)) if capa == "ojos" else u
        comb = s.n('ShaderNodeCombineXYZ', -600, y0); s.L(ua, comb.inputs[0]); s.L(va, comb.inputs[1])
        tex = s.n('ShaderNodeTexImage', -400, y0, image=_imagen(os.path.join(CARAS, archivo)), extension='EXTEND',
                  interpolation='Linear', name=f"tex_{capa}")
        s.L(comb.outputs[0], tex.inputs["Vector"])
        mix = s.n('ShaderNodeMix', 200 + 120 * k, 300 - 60 * k, data_type='RGBA')
        s.L(s.m('MULTIPLY', tex.outputs["Alpha"], dentro), mix.inputs["Factor"])
        s.L(actual, mix.inputs["A"]); s.L(tex.outputs["Color"], mix.inputs["B"]); actual = mix.outputs["Result"]
    s.L(actual, g.inputs["Color"])
    m.diffuse_color = color
    m["caras"] = json.dumps({"bases": base})
    m["cara_proyeccion"] = json.dumps({"ldu": LDU, "frente": "-Y", "origen": "lo alto de la cabeza", "tipo": "cilindro"})
    ad = lipsync_adaptador()
    atlas_v = os.path.join(CARAS, "visemas.png")
    if ad is not None and hasattr(ad, "asegurar_capas_cara"):
        ad.asegurar_capas_cara(m, CARAS, atlas_v if (visemas and os.path.exists(atlas_v)) else None, ldu=LDU)
    elif visemas and ad is not None and os.path.exists(atlas_v):
        ad.capa_visemas(m, atlas_v)
    return m

CARAS_META = {}
def _meta():
    if not CARAS_META: CARAS_META.update(json.load(open(os.path.join(CARAS, "caras.json"))))
    return CARAS_META

def rasgos_cara(emocion="neutral", apertura=0, parpadeo=False, mirada=None, mirada_y=None):
    """Diccionario completo v2 de indices y mirada para una expresion de las 31 de caras.json."""
    me = _meta(); e = me["emociones"].get(emocion) or me["emociones"]["neutral"]
    ci = e["cejas"]; cd = e.get("ceja_der", ci)
    oi = me["parpadeo"] if parpadeo else e["ojos"]
    od = me["parpadeo"] if parpadeo else e.get("ojo_der", oi)
    bc = e["bocas"][max(0, min(2, apertura))]
    ex = e.get("extra", "ninguno")
    m_def = e.get("mirada", [0.0, 0.0])
    mx = float(m_def[0] if mirada is None else mirada)
    my = float(m_def[1] if mirada_y is None else mirada_y)
    fams = me.get("familias_visema") or list(me["emociones"])
    fam = e.get("familia_visema", emocion if emocion in fams else "neutral")
    extras = me.get("extras") or ["ninguno"]
    return dict(
        idx_cejas=me["cejas"].index(ci),
        idx_ceja_der=-1 if cd == ci else me["cejas"].index(cd),
        idx_ojos=me["ojos"].index(oi),
        idx_ojo_der=-1 if od == oi else me["ojos"].index(od),
        idx_bocas=me["bocas"].index(bc),
        idx_extra=extras.index(ex) if ex in extras else 0,
        mirada=mx,
        mirada_y=my,
        idx_familia_visema=fams.index(fam) if fam in fams else 0,
    )

def indices_cara(emocion="neutral", apertura=0, parpadeo=False):
    """(cejas, ojos, boca) para compatibilidad; apertura 0 cerrada, 1 media, 2 abierta."""
    r = rasgos_cara(emocion, apertura, parpadeo)
    return (r["idx_cejas"], r["idx_ojos"], r["idx_bocas"])

def poner_cara(mat, emocion="neutral", apertura=0, parpadeo=False, mirada=None, fotograma=None, mirada_y=None):
    """Pone (y, con fotograma, fija con clave CONSTANT) la expresion completa del material de cara."""
    nt = mat.node_tree; N = nt.nodes
    r = rasgos_cara(emocion, apertura, parpadeo, mirada=mirada, mirada_y=mirada_y)
    for nombre in ("idx_cejas", "idx_ceja_der", "idx_ojos", "idx_ojo_der", "idx_bocas", "idx_extra", "mirada", "mirada_y"):
        if nombre not in N: continue
        sock = N[nombre].outputs[0]; sock.default_value = float(r[nombre])
        if fotograma is not None: sock.keyframe_insert("default_value", frame=fotograma)
    if fotograma is not None: constantes(nt)

def constantes(idblock):
    """Interpolacion CONSTANT en todas las curvas de un ID (API de acciones por ranuras de Blender 5)."""
    from bpy_extras import anim_utils
    ad = idblock.animation_data
    if not ad or not ad.action: return
    cb = anim_utils.action_ensure_channelbag_for_slot(ad.action, ad.action_slot)
    for fc in cb.fcurves:
        for k in fc.keyframe_points: k.interpolation = 'CONSTANT'

# ------------------------------------------------------------------ personajes
PASTOR = dict(piel=84, torso=19, brazos=None, manos=None, piernas="piernas", color_piernas=28, cadera=None,
              pelo=None, color_pelo=None, tocado="30381", color_tocado=70, cuello=None, color_cuello=None,
              mano_R="49492", color_mano_R=370, agarre_R=dict(vertical=True, holgura=3),
              mano_L=None, color_mano_L=None, cara=dict(base="barba_corta"))
PASTOR_TELA = dict(PASTOR, tocado="18927", color_tocado=19, torso=28, color_piernas=70)   # tela en la cabeza: hombros libres

# ------------------------------------------------------------------ animales
CORDERO = "1569p01"                                  # cordero con ojos negros estampados
LANA = dict(pieza="1570", alto=40.0, atras=12.0)     # la lana 1570 cubre el cordero 1569: cara de arriba a 40 LDU del suelo

def crear_oveja(nombre, lana=True, color=15, color_lana=15, coleccion=None):
    """Oveja: cordero 1569 (origen en el suelo, cabeza hacia -Y) y, si lana, la lana 1570 hija suya."""
    sc = bpy.context.scene; col = coleccion or sc.collection
    asegurar_piezas([CORDERO] + (["1570"] if lana else []))
    ob = bpy.data.objects.new(nombre, malla(CORDERO)); col.objects.link(ob)
    ob.material_slots[0].link = 'OBJECT'; ob.material_slots[0].material = material_color(color)
    if lana:
        ln = bpy.data.objects.new(nombre + "_lana", malla(LANA["pieza"])); col.objects.link(ln)
        ln.material_slots[0].link = 'OBJECT'; ln.material_slots[0].material = material_color(color_lana, "tela")
        ln.parent = ob; ln.location = (0, LANA["atras"] * LDU, LANA["alto"] * LDU)
    ob["animal"] = "oveja" if lana else "cordero"
    return ob

def mano_en(lado, brazo=0.0, mano=0.0):
    """Matriz LDraw de la mano con el hueso brazo.S girado 'brazo' grados (X) y mano.S 'mano' grados (Y = -Z de la mano)."""
    return BRAZO[lado] @ Rx(brazo) @ MANO_REL[lado] @ Rz(-mano)

def altura_agarre(lado, brazo=-59.5, mano=0.0, ld_y_suelo=SUELO_LDU):
    """Cuanto sobresale (LDU) el objeto por debajo del agarre para tocar el suelo con esa pose del brazo y la mano."""
    H = mano_en(lado, brazo, mano)
    g = H @ AGARRE; d = (H.to_3x3() @ EJE_AGARRE).normalized()
    return (ld_y_suelo - g.y) / d.y if abs(d.y) > 1e-3 else 0.0

_VERTICAL = {}
def agarre_vertical(lado):
    """(brazo, mano) en grados que dejan vertical lo que sostiene la mano (un baston, un cayado): busqueda en dos
    pasadas sobre el desvio horizontal del eje del agarre."""
    if lado in _VERTICAL: return _VERTICAL[lado]
    def desvio(b, m):
        d = (mano_en(lado, b, m).to_3x3() @ EJE_AGARRE).normalized(); return d.x * d.x + d.z * d.z
    mejor = min(((desvio(b, m), b, m) for b in range(-110, -9, 2) for m in range(-90, 91, 3)))
    _, b0, m0 = mejor
    mejor = min(((desvio(b0 + i * 0.1, m0 + j * 0.15), b0 + i * 0.1, m0 + j * 0.15) for i in range(-20, 21) for j in range(-20, 21)))
    _VERTICAL[lado] = (round(mejor[1], 2), round(mejor[2], 2)); return _VERTICAL[lado]

def crear_minifig(nombre, spec, coleccion=None):
    """Crea la minifigura 'nombre' (armature RIG_<nombre> + piezas rigidas) en el origen, mirando a -Y."""
    sc = bpy.context.scene
    col = coleccion or bpy.data.collections.new(f"MF {nombre}")
    if col.name not in sc.collection.children and coleccion is None: sc.collection.children.link(col)
    tunica = spec.get("piernas") == "tunica"
    piel = spec["piel"]; c_torso = spec["torso"]; c_brazos = spec.get("brazos") or c_torso
    c_manos = spec.get("manos") or piel; c_piernas = spec.get("color_piernas") or c_torso
    c_cadera = spec.get("cadera") or c_piernas
    # piezas: clave -> (pieza, color, matriz LDraw en reposo, hueso)
    piezas = {"torso": (PIEZA["torso"], c_torso, Matrix.Identity(4), "torso"),
              "cabeza": (PIEZA["cabeza"], piel, CABEZA, "cabeza")}
    for s in ("R", "L"):
        piezas[f"brazo_{s}"] = (PIEZA[f"brazo_{s}"], c_brazos, BRAZO[s], f"brazo.{s}")
        piezas[f"mano_{s}"] = (PIEZA["mano"], c_manos, BRAZO[s] @ MANO_REL[s], f"mano.{s}")
        if not tunica: piezas[f"pierna_{s}"] = (PIEZA[f"pierna_{s}"], c_piernas, PIERNA, f"pierna.{s}")
    piezas["cadera"] = (PIEZA["tunica"] if tunica else PIEZA["cadera"], c_cadera, CADERA, "cuerpo")
    for k in ("pelo", "tocado"):
        if spec.get(k): piezas[k] = (spec[k], spec.get(f"color_{k}") or 0, CABEZA, "cabeza")
    if spec.get("cuello"): piezas["cuello"] = (spec["cuello"], spec.get("color_cuello") or c_torso, Matrix.Identity(4), "torso")
    for s in ("R", "L"):
        if spec.get(f"mano_{s}"):
            ag = spec.get(f"agarre_{s}") or {}
            b, m = agarre_vertical(s) if ag.get("vertical") else (ag.get("brazo", -59.5), ag.get("mano", 0.0))
            h = ag.get("altura", altura_agarre(s, b, m) - ag.get("holgura", 0.0))
            M = BRAZO[s] @ MANO_REL[s] @ Matrix.Translation(AGARRE) @ Rx(14.5) @ Matrix.Translation((0, h, 0))
            piezas[f"objeto_{s}"] = (spec[f"mano_{s}"], spec.get(f"color_mano_{s}") or 0, M, f"agarre.{s}")
    asegurar_piezas({p for p, *_ in piezas.values()})

    # ---- armature
    arm = bpy.data.armatures.new(f"RIG_{nombre}"); rig = bpy.data.objects.new(f"RIG_{nombre}", arm)
    col.objects.link(rig); arm.display_type = 'STICK'; rig.show_in_front = True
    bpy.context.view_layer.objects.active = rig
    for o in bpy.context.view_layer.objects: o.select_set(False)
    rig.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    X, Z = Vector((1, 0, 0)), Vector((0, 0, 1))
    def hueso(n, padre, M, largo):
        eb = arm.edit_bones.new(n); eb.head = (0, 0, 0); eb.tail = (0, 1, 0)
        eb.matrix = M; eb.length = largo; eb.use_deform = False
        if padre: eb.parent = arm.edit_bones[padre]
    hueso("raiz", None, marco(Vector((0, 0, 0)), X, Z), 0.8)
    hueso("cuerpo", "raiz", marco(punto(CADERA), X, Z), 0.4)
    hueso("torso", "cuerpo", marco(punto(CADERA), X, Z), 32 * LDU)
    hueso("cabeza", "torso", marco(punto(Matrix.Identity(4)), X, Z), 24 * LDU)
    for s in ("R", "L"):
        A = BRAZO[s]; H = A @ MANO_REL[s]
        hueso(f"brazo.{s}", "torso", marco(punto(A), eje(A, (1, 0, 0)), eje(A, (0, 1, 0))), 0.5)
        hueso(f"mano.{s}", f"brazo.{s}", marco(punto(H), eje(H, (1, 0, 0)), eje(H, (0, 0, -1))), 0.4)
        hueso(f"agarre.{s}", f"mano.{s}", marco(punto(H, AGARRE), eje(H, (1, 0, 0)), eje(H, EJE_AGARRE)), 0.3)
        hueso(f"pierna.{s}", "cuerpo", marco(punto(PIERNA), X, eje(PIERNA, (0, 1, 0))), 0.9)
    bpy.ops.object.mode_set(mode='OBJECT')
    for pb in rig.pose.bones: pb.rotation_mode = 'XYZ'

    # ---- piezas rigidas colgadas de la cola de su hueso
    objetos = {}
    for k, (pid, color, M, hb) in piezas.items():
        ob = bpy.data.objects.new(f"{nombre}_{k}", malla(pid)); col.objects.link(ob)
        ob.material_slots[0].link = 'OBJECT'
        if k == "cabeza":
            ob.material_slots[0].material = material_cara(nombre, piel, (spec.get("cara") or {}).get("base", "vacia"))
        else:
            acabado = spec.get(f"acabado_{k}") or {"tocado": "tela", "pelo": "pelo", "cuello": "tela"}.get(k, "plastico")
            ob.material_slots[0].material = material_color(color, acabado)
        b = arm.bones[hb]
        cola = b.matrix_local @ Matrix.Translation((0, b.length, 0))
        ob.parent = rig; ob.parent_type = 'BONE'; ob.parent_bone = hb
        ob.matrix_parent_inverse = Matrix.Identity(4)
        ob.matrix_basis = cola.inverted() @ B(M)
        ob["minifig_pieza"] = k
        objetos[k] = ob
    rig["minifig"] = json.dumps(dict(nombre=nombre, spec=spec), ensure_ascii=False)
    return rig

def cara_de(rig):
    """Material de cara de una minifigura."""
    for o in rig.children:
        if o.get("minifig_pieza") == "cabeza": return o.material_slots[0].material

def posar(rig, **giros):
    """posar(rig, brazo_R=-60, mano_R=90, pierna_L=-30, cabeza_y=20, raiz_y=45...): grados en el eje de cada hueso."""
    ejes = {"brazo": 0, "mano": 1, "pierna": 0, "cabeza": 1, "torso": 1, "raiz": 1, "cuerpo": 0}
    for k, g in giros.items():
        base, _, suf = k.partition("_")
        if suf in ("R", "L"): pb = rig.pose.bones[f"{base}.{suf}"]; i = ejes[base]
        else: pb = rig.pose.bones[base]; i = {"x": 0, "y": 1, "z": 2}.get(suf, ejes.get(base, 1))
        e = pb.rotation_euler.copy(); e[i] = R(g); pb.rotation_euler = e

# ------------------------------------------------------------------ escena de prueba (ficha de personaje)
def estudio(sc, tam=(720, 960), muestras=96):
    import gp_base as GB
    sc.render.engine = 'CYCLES'; dispositivo = GB.gpu_cycles(sc)
    sc.cycles.samples = muestras; sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = tam; sc.render.resolution_percentage = 100
    sc.render.film_transparent = False
    w = LR.iluminacion(sc, fuerza=0.7, giro=R(200))
    nt = w.node_tree; bg = next(n for n in nt.nodes if n.type == 'BACKGROUND'); out = next(n for n in nt.nodes if n.type == 'OUTPUT_WORLD')
    lp = nt.nodes.new('ShaderNodeLightPath'); gris = nt.nodes.new('ShaderNodeBackground'); mx = nt.nodes.new('ShaderNodeMixShader')
    gris.inputs["Color"].default_value = (0.42, 0.40, 0.37, 1)
    nt.links.new(lp.outputs["Is Camera Ray"], mx.inputs[0]); nt.links.new(bg.outputs[0], mx.inputs[1])
    nt.links.new(gris.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs["Surface"])
    # suelo y fondo curvo (ciclorama) en gris calido mate
    bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 12, 0)); suelo = bpy.context.object; suelo.name = "Suelo"
    m = bpy.data.materials.new("Ciclorama"); bs = m.node_tree.nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value = (0.62, 0.58, 0.52, 1); bs.inputs["Roughness"].default_value = 0.65
    suelo.data.materials.append(m)
    bpy.ops.mesh.primitive_cylinder_add(radius=14, depth=60, location=(0, 26, 14), rotation=(0, R(90), 0), vertices=96)
    fondo = bpy.context.object; fondo.name = "Fondo"; fondo.data.materials.append(m)
    # luz principal suave (izquierda-arriba) y contra
    def area(nombre, pos, energia, tam):
        ld = bpy.data.lights.new(nombre, 'AREA'); ld.energy = energia; ld.size = tam
        ob = bpy.data.objects.new(nombre, ld); sc.collection.objects.link(ob); ob.location = pos
        d = Vector((0, 0, 2.2)) - Vector(pos); ob.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    area("Principal", (-7, -9, 9), 2000, 9)
    area("Contra", (6, 8, 7), 900, 5)
    return dispositivo

def camara(sc, nombre, azimut, alto, objetivo=(0, 0, 2.3), lente=85, distancia=16.0):
    cd = bpy.data.cameras.new(nombre); cd.lens = lente
    ob = bpy.data.objects.new(nombre, cd); sc.collection.objects.link(ob)
    a = R(azimut); ob.location = (distancia * math.sin(a), -distancia * math.cos(a), alto)
    ob.rotation_euler = (Vector(objetivo) - ob.location).to_track_quat('-Z', 'Y').to_euler()
    return ob

def render(sc, cam, ruta):
    sc.camera = cam; sc.render.filepath = ruta
    t = time.time(); bpy.ops.render.render(write_still=True); return round(time.time() - t, 2)

def prueba_pastor(salida):
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
    os.makedirs(salida, exist_ok=True)
    rig = crear_minifig("pastor", PASTOR)
    inf = {}
    # comprobacion 1: brazos y manos en reposo frente a las lineas del atajo oficial 76382p8l
    dif = 0.0
    for l in open(os.path.join(LDRAW, "parts", "76382p8l.dat")):
        t = l.split()
        if len(t) < 15 or t[0] != "1" or t[14] not in ("3818.dat", "3819.dat", "3820.dat"): continue
        x, y, z, a, b_, c, d, e, f, g, h, i = map(float, t[2:14])
        Mref = Matrix(((a, b_, c, x), (d, e, f, y), (g, h, i, z), (0, 0, 0, 1)))
        lado = "R" if x < 0 else "L"
        Mn = BRAZO[lado] if t[14] != "3820.dat" else BRAZO[lado] @ MANO_REL[lado]
        dif = max(dif, max(abs(Mref[r][k] - Mn[r][k]) for r in range(3) for k in range(4)))
    inf["atajo_76382_dif_max"] = round(dif, 4)        # el atajo trae los cosenos con 3 decimales
    inf["agarre_vertical_R"] = agarre_vertical("R")
    asegurar_piezas(["49492"])
    def caja_mundo(obs):
        pts = [o.matrix_world @ Vector(c) for o in obs for c in o.bound_box]
        return [min(p[i] for p in pts) for i in range(3)] + [max(p[i] for p in pts) for i in range(3)]
    bpy.context.view_layer.update()
    # comprobacion 2: ejes del importador (cayado 49492: palo hacia +Z, gancho hacia +Y)
    cb = caja(malla("49492")); inf["cayado_caja"] = [round(v / LDU, 1) for v in cb]
    # comprobacion 3: alturas (planta de los pies y stud de la cabeza)
    cuerpo = [o for o in rig.children if o.get("minifig_pieza") in ("cabeza", "torso", "cadera", "pierna_R", "pierna_L")]
    cm = caja_mundo(cuerpo); inf["pies_z"] = round(cm[2], 4); inf["cabeza_z"] = round(cm[5], 4)
    # comprobacion 4: la mano gira sobre su eje (el pasador sigue en el hueco del brazo)
    pb = rig.pose.bones["mano.R"]; mano = next(o for o in rig.children if o.get("minifig_pieza") == "mano_R")
    brazo = next(o for o in rig.children if o.get("minifig_pieza") == "brazo_R")
    def pasador():   # extremo del pasador de la mano (0,0,13) y su base (0,0,0) en el espacio del brazo
        bpy.context.view_layer.update()
        Mi = brazo.matrix_world.inverted() @ mano.matrix_world
        return [Mi @ (C3 @ Vector((0, 0, z * LDU))) for z in (0, 13)]
    p0 = pasador(); desv = 0.0
    for g in (45, 90, 180, 270):
        pb.rotation_euler = (0, R(g), 0); p = pasador(); desv = max(desv, (p[0] - p0[0]).length, (p[1] - p0[1]).length)
    pb.rotation_euler = (0, 0, 0)
    inf["muneca_desvio_ldu"] = round(desv / LDU, 4)
    # pose de reposo con el cayado (brazo y muneca girados para que el palo quede vertical)
    bv, mv = agarre_vertical("R")
    posar(rig, brazo_R=bv, mano_R=mv, brazo_L=-8, cabeza_y=0)
    inf["dispositivo"] = estudio(sc)
    vistas = {"frente": (0, 3.2), "tres_cuartos": (-35, 3.6), "perfil": (-90, 3.2)}
    inf["renders"] = {}
    for n, (az, alto) in vistas.items():
        inf["renders"][n] = render(sc, camara(sc, f"Cam_{n}", az, alto), os.path.join(salida, f"pastor_{n}.png"))
    # pose de prueba: camina, mira a un lado, levanta el brazo izquierdo, sonrie
    posar(rig, brazo_R=bv, mano_R=mv, brazo_L=-105, mano_L=60, pierna_R=-28, pierna_L=24, cabeza_y=-25, torso_y=8, raiz_y=20)
    poner_cara(cara_de(rig), "alegre", 2)
    inf["renders"]["pose"] = render(sc, camara(sc, "Cam_pose", -20, 3.4), os.path.join(salida, "pastor_pose.png"))
    # primer plano de la cara
    posar(rig, cabeza_y=0, raiz_y=0, torso_y=0)
    poner_cara(cara_de(rig), "neutral", 0)
    inf["renders"]["cara"] = render(sc, camara(sc, "Cam_cara", -15, 3.5, objetivo=(0, 0, 3.3), lente=100, distancia=7.5),
                                    os.path.join(salida, "pastor_cara.png"))
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(salida, "pastor.blend"))
    return inf

def prueba_cara(salida):
    """6 fotogramas con claves en los indices de la cara (Cycles en la GPU, render de animacion): comprueba que el
    material cambia en cada fotograma."""
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
    os.makedirs(salida, exist_ok=True)
    rig = crear_minifig("pastor", PASTOR)
    bv, mv = agarre_vertical("R"); posar(rig, brazo_R=bv, mano_R=mv, brazo_L=-8)
    mat = cara_de(rig)
    secuencia = [("neutral", 0, False, 0), ("neutral", 2, False, 0), ("alegre", 1, False, 0.0),
                 ("alegre", 2, True, 0), ("sorprendido", 2, False, -1), ("enfadado", 1, False, 1)]
    for f, (emo, ap, parp, mir) in enumerate(secuencia, start=1): poner_cara(mat, emo, ap, parp, mir, fotograma=f)
    dispositivo = estudio(sc, tam=(540, 540), muestras=48)
    sc.camera = camara(sc, "Cam_cara", -10, 3.45, objetivo=(0, 0, 3.3), lente=100, distancia=7.0)
    sc.frame_start, sc.frame_end = 1, len(secuencia)
    sc.render.filepath = os.path.join(salida, "cara_")
    t = time.time(); bpy.ops.render.render(animation=True)
    return dict(dispositivo=dispositivo, fotogramas=len(secuencia), segundos=round(time.time() - t, 1),
                secuencia=[f"{e}/{a}{' parpadeo' if p else ''}" for e, a, p, _ in secuencia])

if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if argv and argv[0] == "--importar":
        construir_biblioteca(argv[1:])
    elif argv and argv[0] == "--prueba":
        que = argv[1]; salida = argv[argv.index("--salida") + 1] if "--salida" in argv else os.path.join(LEGO, "pruebas")
        t = time.time()
        inf = prueba_pastor(salida) if que == "pastor" else prueba_cara(salida)
        inf["_segundos"] = round(time.time() - t, 1)
        print("INFORME " + json.dumps(inf, ensure_ascii=False))
