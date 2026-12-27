# TEMA PLAYA del estilo anuncio (agua y sol; referencia comic/referencias/pinterest_20261122/pin_1136525656054791423.jpg):
# arena rosada bajo una lamina de agua clara que se hace turquesa al alejarse, causticas de sol que tiemblan en la arena
# (las dibuja la propia superficie del agua para los rayos de sombra: solo bajo el agua), destellos del sol en las olas,
# conchas (Poly Haven / BlenderKit) y cantos rodados alrededor, y al fondo el HDRI 'Pool' (agua y palmeras) desenfocado.
# Escala real (m): los productos miden 5-20 cm; la arena de junto a ellos esta en z=0 y el agua a TEMA['agua']['nivel'].
import math, os, random
import bpy
from mathutils import Vector, Matrix
import comic_parametros as CP

TEMA = CP.TEMAS_ANUNCIO["playa"]

def _lin(hexa):
    h = hexa.lstrip("#"); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)

def _arbol(m):
    m.use_nodes = True; nt = m.node_tree
    for nd in list(nt.nodes): nt.nodes.remove(nd)
    return nt.nodes, nt.links

def _valor_frame(N, nombre="frame"):
    """Value con un driver al fotograma (las texturas animadas no dependen de claves ni de la duracion)."""
    v = N.new("ShaderNodeValue"); v.label = nombre
    d = v.outputs[0].driver_add("default_value").driver; d.expression = "frame"
    return v

# ---------------------------------------------------------------- mundo
def mundo(sc, ruta_hdri, ruta_cielo=None):
    h = TEMA["hdri"]
    if not sc.world: sc.world = bpy.data.worlds.new("Playa")
    w = sc.world; w.use_nodes = True; N, L = w.node_tree.nodes, w.node_tree.links
    for n in list(N): N.remove(n)
    out = N.new("ShaderNodeOutputWorld"); bg = N.new("ShaderNodeBackground")
    if ruta_hdri and os.path.exists(ruta_hdri):
        env = N.new("ShaderNodeTexEnvironment"); env.image = bpy.data.images.load(ruta_hdri, check_existing=True)
        tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping"); mp.inputs["Rotation"].default_value[2] = math.radians(h.get("giro", 0))
        L.new(tc.outputs["Generated"], mp.inputs["Vector"]); L.new(mp.outputs["Vector"], env.inputs["Vector"]); L.new(env.outputs["Color"], bg.inputs["Color"])
    else:
        bg.inputs["Color"].default_value = (*_lin("#BFE8EE"), 1)
    bg.inputs["Strength"].default_value = h.get("fuerza", 0.8)
    # los REFLEJOS (rayos glossy: el agua) ven un cielo turquesa claro y no los arboles del HDRI: el agua sale turquesa
    # como en la referencia. La camara y la iluminacion siguen viendo el HDRI (palmeras, luz del dia)
    # degradado por altura con una franja clara (como un panel de estudio) a ~25 grados: las ondas inclinan la superficie,
    # reflejan otra altura del degradado y los anillos se leen (con un color uniforme no se veian)
    cielo = N.new("ShaderNodeBackground"); cielo.inputs["Strength"].default_value = h.get("fuerza_reflejo", 1.1)
    tcw = N.new("ShaderNodeTexCoord"); sep = N.new("ShaderNodeSeparateXYZ"); L.new(tcw.outputs["Generated"], sep.inputs[0])
    rampa = N.new("ShaderNodeValToRGB"); cr = rampa.color_ramp; base = _lin(h.get("reflejo", "#9FE6EC"))
    hondo = tuple(c * 0.55 for c in base); claro = tuple(min(1.0, c * 1.6 + 0.25) for c in base)
    # horizonte claro y blanquecino (lo que refleja el agua con la camara baja), franja clara a ~25 grados y cenit
    # algo mas hondo: con el horizonte oscuro el agua salia como un espejo gris en los planos rasantes
    # horizonte AZUL (el mar del fondo es casi todo reflejo: con el horizonte blanquecino salia verde palido) pero no
    # oscuro (salia un espejo gris); franja clara a ~25 grados (los anillos de las ondas se leen) y cenit algo mas hondo
    horiz = tuple(min(1.0, c * 1.15 + 0.03) for c in base)
    cr.elements[0].position = 0.0; cr.elements[0].color = (*horiz, 1)
    cr.elements[1].position = 1.0; cr.elements[1].color = (*tuple(c * 0.8 for c in base), 1)
    for pos, col in ((0.12, horiz), (0.22, base), (0.34, claro), (0.48, claro), (0.62, base)):
        e = cr.elements.new(pos); e.color = (*col, 1)
    L.new(sep.outputs["Z"], rampa.inputs[0]); L.new(rampa.outputs["Color"], cielo.inputs["Color"])
    lp = N.new("ShaderNodeLightPath"); mx = N.new("ShaderNodeMixShader")
    L.new(lp.outputs["Is Glossy Ray"], mx.inputs["Fac"]); L.new(bg.outputs[0], mx.inputs[1]); L.new(cielo.outputs[0], mx.inputs[2])
    sale = mx.outputs[0]
    c = h.get("cielo")
    if c and ruta_cielo and os.path.exists(ruta_cielo):
        # la CAMARA ve el cielo azul con nubes (las palmeras se recortan contra el); luz y reflejos, como antes
        env2 = N.new("ShaderNodeTexEnvironment"); env2.image = bpy.data.images.load(ruta_cielo, check_existing=True)
        tc2 = N.new("ShaderNodeTexCoord"); mp2 = N.new("ShaderNodeMapping"); mp2.inputs["Rotation"].default_value[2] = math.radians(c.get("giro", 0))
        L.new(tc2.outputs["Generated"], mp2.inputs["Vector"]); L.new(mp2.outputs["Vector"], env2.inputs["Vector"])
        bg2 = N.new("ShaderNodeBackground"); bg2.inputs["Strength"].default_value = c.get("fuerza", 1.0); L.new(env2.outputs["Color"], bg2.inputs["Color"])
        mc = N.new("ShaderNodeMixShader"); L.new(lp.outputs["Is Camera Ray"], mc.inputs["Fac"]); L.new(sale, mc.inputs[1]); L.new(bg2.outputs[0], mc.inputs[2])
        sale = mc.outputs[0]
    L.new(sale, out.inputs["Surface"])

# ---------------------------------------------------------------- arena
def altura_arena(x, y):
    """Playa en suave pendiente: llana (z=0) junto al bodegon y delante; cae hacia el fondo (+Y) y los lados."""
    a = TEMA["agua"]; d = y + 0.35 * abs(x)
    def suave(e0, e1, v): t = max(0.0, min(1.0, (v - e0) / (e1 - e0))); return t * t * (3 - 2 * t)
    return -a["hondo"] * suave(0.28, 1.5, d) - 0.5 * suave(1.6, 7.0, d)

def material_arena(carpeta):
    """Arena del fondo: la textura descargada (Poly Haven: *_diff_*, *_nor_gl_*, *_rough_*, *_disp_*; ambientCG:
    *_Color, *_NormalGL, *_Roughness, *_Displacement) con su luminancia por el tono de la paleta, su mapa de normales y su
    desplazamiento como relieve."""
    a = TEMA["arena"]; m = bpy.data.materials.new("Playa arena"); N, L = _arbol(m)
    out = N.new("ShaderNodeOutputMaterial"); b = N.new("ShaderNodeBsdfPrincipled")
    tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping"); e = a["escala"]; mp.inputs["Scale"].default_value = (e, e, e)
    # en la textura las crestas van a lo largo de X (comprobado con sus gradientes): giro 0 = crestas paralelas a la
    # orilla y a las olas, que llegan desde +Y hacia la camara
    mp.inputs["Rotation"].default_value[2] = math.radians(a.get("giro", 0.0))
    L.new(tc.outputs["Object"], mp.inputs["Vector"])
    archivos = os.listdir(carpeta) if carpeta and os.path.isdir(carpeta) else []
    def tex(claves, no_color=True):
        r = [f for f in archivos if any(c in f for c in claves) and f.lower().endswith((".jpg", ".png"))]
        if not r: return None
        t = N.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(os.path.join(carpeta, r[0]), check_existing=True)
        if no_color: t.image.colorspace_settings.name = 'Non-Color'
        L.new(mp.outputs["Vector"], t.inputs["Vector"]); return t
    tinte = N.new("ShaderNodeRGB"); tinte.outputs[0].default_value = (*_lin(a["color"]), 1)
    col = tex(("_Color.", "_diff_"), False)
    if col:     # la textura da el grano y las ondulaciones (su luminancia) y la paleta da el color
        bw = N.new("ShaderNodeRGBToBW"); L.new(col.outputs["Color"], bw.inputs[0])
        k = N.new("ShaderNodeMapRange"); k.inputs["From Min"].default_value = 0.12; k.inputs["From Max"].default_value = 0.55
        k.inputs["To Min"].default_value = 0.62; k.inputs["To Max"].default_value = 1.15; L.new(bw.outputs[0], k.inputs[0])
        mul = N.new("ShaderNodeMix"); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs["Factor"].default_value = 1.0
        L.new(tinte.outputs[0], mul.inputs["A"]); L.new(k.outputs[0], mul.inputs["B"]); L.new(mul.outputs["Result"], b.inputs["Base Color"])
    else:
        L.new(tinte.outputs[0], b.inputs["Base Color"])
    rug = tex(("_Roughness.", "_rough_2k", "_rough_1k", "_rough_4k"))
    if rug:
        rr = N.new("ShaderNodeMapRange"); rr.inputs["To Min"].default_value = a["rug"] * 0.7; rr.inputs["To Max"].default_value = min(1.0, a["rug"] * 1.3)
        L.new(rug.outputs["Color"], rr.inputs[0]); L.new(rr.outputs[0], b.inputs["Roughness"])
    else: b.inputs["Roughness"].default_value = a["rug"]
    nrm = tex(("_NormalGL.", "_nor_gl_")); dsp = tex(("_Displacement.", "_disp_"))
    normal = None
    if nrm:
        nm = N.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = a["relieve"]; L.new(nrm.outputs["Color"], nm.inputs["Color"])
        normal = nm.outputs["Normal"]
    if dsp:   # el desplazamiento como relieve: las crestas de las ondulaciones se marcan con la luz rasante
        bump = N.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = a.get("bump", 0.5)
        bump.inputs["Distance"].default_value = 0.004 / max(0.1, e)
        L.new(dsp.outputs["Color"], bump.inputs["Height"])
        if normal: L.new(normal, bump.inputs["Normal"])
        normal = bump.outputs["Normal"]
    if normal: L.new(normal, b.inputs["Normal"])
    L.new(b.outputs[0], out.inputs["Surface"])
    return m

def arena(col_, carpeta, x=(-3.0, 3.0), y=(-2.0, 7.0), paso=0.03):
    nx = int((x[1] - x[0]) / paso) + 1; ny = int((y[1] - y[0]) / paso) + 1
    verts = []
    for j in range(ny):
        yy = y[0] + (y[1] - y[0]) * j / (ny - 1)
        for i in range(nx):
            xx = x[0] + (x[1] - x[0]) * i / (nx - 1); verts.append((xx, yy, altura_arena(xx, yy)))
    caras = [(j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i) for j in range(ny - 1) for i in range(nx - 1)]
    me = bpy.data.meshes.new("Arena"); me.from_pydata(verts, [], caras); me.update()
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    ob = bpy.data.objects.new("Arena", me); col_.objects.link(ob); me.materials.append(material_arena(carpeta))
    return ob

# ---------------------------------------------------------------- agua
N_ONDAS = 8          # anillos de ondas que la animacion puede encender (gotas, productos que se posan)

def material_agua():
    """Superficie del agua: para la camara, agua (transmision IOR 1,333) con olas suaves y los anillos de ondas; para
    los rayos de sombra, transparente con el dibujo de las causticas (asi solo lo que esta bajo el agua las recibe).
    Volumen: absorcion turquesa (lo hondo se vuelve turquesa). Los anillos: propiedades 'onda<k>' del objeto Agua
    (x, y, fotograma de inicio, amplitud) que la animacion rellena."""
    a = TEMA["agua"]; c = TEMA["causticas"]
    m = bpy.data.materials.new("Playa agua"); N, L = _arbol(m)
    out = N.new("ShaderNodeOutputMaterial")
    fr = _valor_frame(N)
    fps = bpy.context.scene.render.fps or 24
    t = N.new("ShaderNodeMath"); t.operation = 'DIVIDE'; t.inputs[1].default_value = fps; L.new(fr.outputs[0], t.inputs[0])
    geo = N.new("ShaderNodeNewGeometry"); pos = geo.outputs["Position"]
    # olas: ruido 4D lento
    ola = N.new("ShaderNodeTexNoise"); ola.noise_dimensions = '4D'; ola.inputs["Scale"].default_value = 22.0
    ola.inputs["Detail"].default_value = 3.0; ola.inputs["Roughness"].default_value = 0.55
    tw = N.new("ShaderNodeMath"); tw.operation = 'MULTIPLY'; tw.inputs[1].default_value = 0.35; L.new(t.outputs[0], tw.inputs[0])
    L.new(pos, ola.inputs["Vector"]); L.new(tw.outputs[0], ola.inputs["W"])
    alto = N.new("ShaderNodeMath"); alto.operation = 'MULTIPLY'; alto.inputs[1].default_value = a.get("olas", 1.0)
    L.new(ola.outputs["Fac"], alto.inputs[0]); suma = alto.outputs[0]
    # anillos de ondas: sum_k amp_k * sin(freq*(r - v*edad)) * exp(-((r - v*edad)/ancho)^2) * exp(-edad*amort), edad > 0
    sep = N.new("ShaderNodeSeparateXYZ"); L.new(pos, sep.inputs[0])
    for k in range(N_ONDAS):
        at = lambda campo: _atributo(N, f"onda{k}_{campo}")
        dx = N.new("ShaderNodeMath"); dx.operation = 'SUBTRACT'; L.new(sep.outputs["X"], dx.inputs[0]); L.new(at("x"), dx.inputs[1])
        dy = N.new("ShaderNodeMath"); dy.operation = 'SUBTRACT'; L.new(sep.outputs["Y"], dy.inputs[0]); L.new(at("y"), dy.inputs[1])
        r = N.new("ShaderNodeVectorMath"); r.operation = 'LENGTH'
        cxy = N.new("ShaderNodeCombineXYZ"); L.new(dx.outputs[0], cxy.inputs[0]); L.new(dy.outputs[0], cxy.inputs[1]); L.new(cxy.outputs[0], r.inputs[0])
        edad = N.new("ShaderNodeMath"); edad.operation = 'SUBTRACT'; L.new(fr.outputs[0], edad.inputs[0]); L.new(at("f"), edad.inputs[1])
        eds = N.new("ShaderNodeMath"); eds.operation = 'DIVIDE'; eds.inputs[1].default_value = fps; L.new(edad.outputs[0], eds.inputs[0])
        vivo = N.new("ShaderNodeMath"); vivo.operation = 'GREATER_THAN'; vivo.inputs[1].default_value = 0.0; L.new(eds.outputs[0], vivo.inputs[0])
        # la edad se recorta a [0, 30] s: un anillo apagado (fotograma 1e6) daria exp(+inf) y NaN en la normal
        eds0 = N.new("ShaderNodeClamp"); eds0.inputs["Min"].default_value = 0.0; eds0.inputs["Max"].default_value = 30.0
        L.new(eds.outputs[0], eds0.inputs["Value"]); eds = eds0
        frente = N.new("ShaderNodeMath"); frente.operation = 'MULTIPLY_ADD'; frente.inputs[1].default_value = -0.09   # 9 cm/s
        L.new(eds.outputs[0], frente.inputs[0]); L.new(r.outputs["Value"], frente.inputs[2])                       # r - v*edad
        sen = N.new("ShaderNodeMath"); sen.operation = 'MULTIPLY'; sen.inputs[1].default_value = 2 * math.pi / 0.012     # 1,2 cm
        L.new(frente.outputs[0], sen.inputs[0]); sn = N.new("ShaderNodeMath"); sn.operation = 'SINE'; L.new(sen.outputs[0], sn.inputs[0])
        env = N.new("ShaderNodeMath"); env.operation = 'DIVIDE'; env.inputs[1].default_value = 0.03; L.new(frente.outputs[0], env.inputs[0])
        e2 = N.new("ShaderNodeMath"); e2.operation = 'MULTIPLY'; L.new(env.outputs[0], e2.inputs[0]); L.new(env.outputs[0], e2.inputs[1])
        e3 = N.new("ShaderNodeMath"); e3.operation = 'MULTIPLY'; e3.inputs[1].default_value = -1.0; L.new(e2.outputs[0], e3.inputs[0])
        ex = N.new("ShaderNodeMath"); ex.operation = 'EXPONENT'; L.new(e3.outputs[0], ex.inputs[0])
        am = N.new("ShaderNodeMath"); am.operation = 'MULTIPLY'; am.inputs[1].default_value = -1.1; L.new(eds.outputs[0], am.inputs[0])
        ea = N.new("ShaderNodeMath"); ea.operation = 'EXPONENT'; L.new(am.outputs[0], ea.inputs[0])
        prod = N.new("ShaderNodeMath"); prod.operation = 'MULTIPLY'; L.new(sn.outputs[0], prod.inputs[0]); L.new(ex.outputs[0], prod.inputs[1])
        p2 = N.new("ShaderNodeMath"); p2.operation = 'MULTIPLY'; L.new(prod.outputs[0], p2.inputs[0]); L.new(ea.outputs[0], p2.inputs[1])
        p3 = N.new("ShaderNodeMath"); p3.operation = 'MULTIPLY'; L.new(p2.outputs[0], p3.inputs[0]); L.new(vivo.outputs[0], p3.inputs[1])
        p4 = N.new("ShaderNodeMath"); p4.operation = 'MULTIPLY'; L.new(p3.outputs[0], p4.inputs[0]); L.new(at("amp"), p4.inputs[1])
        s2 = N.new("ShaderNodeMath"); s2.operation = 'ADD'; L.new(suma, s2.inputs[0]); L.new(p4.outputs[0], s2.inputs[1]); suma = s2.outputs[0]
    bump = N.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.6; bump.inputs["Distance"].default_value = 0.0025
    L.new(suma, bump.inputs["Height"])
    vidrio = N.new("ShaderNodeBsdfPrincipled"); vidrio.inputs["Base Color"].default_value = (1, 1, 1, 1)
    vidrio.inputs["Transmission Weight"].default_value = 1.0; vidrio.inputs["Roughness"].default_value = 0.0
    vidrio.inputs["IOR"].default_value = 1.333; L.new(bump.outputs["Normal"], vidrio.inputs["Normal"])
    # causticas: red de lineas brillantes (Voronoi, distancia al borde) con coordenadas torcidas por ruido, que tiembla
    ws = N.new("ShaderNodeMath"); ws.operation = 'MULTIPLY'; ws.inputs[1].default_value = c["velocidad"]; L.new(t.outputs[0], ws.inputs[0])
    tor = N.new("ShaderNodeTexNoise"); tor.noise_dimensions = '4D'; tor.inputs["Scale"].default_value = 14.0; tor.inputs["Detail"].default_value = 1.0
    L.new(pos, tor.inputs["Vector"]); L.new(ws.outputs[0], tor.inputs["W"])
    mezcla = N.new("ShaderNodeMix"); mezcla.data_type = 'VECTOR'; mezcla.inputs["Factor"].default_value = 0.06
    L.new(pos, mezcla.inputs["A"]); L.new(tor.outputs["Color"], mezcla.inputs["B"])
    # segunda torsion, fina (del tamano de una celda): curva los bordes rectos de las celdas -> filamentos ondulados
    tor2 = N.new("ShaderNodeTexNoise"); tor2.noise_dimensions = '4D'; tor2.inputs["Scale"].default_value = c["escala"] * 1.3
    tor2.inputs["Detail"].default_value = 0.0; L.new(pos, tor2.inputs["Vector"]); L.new(ws.outputs[0], tor2.inputs["W"])
    cen = N.new("ShaderNodeVectorMath"); cen.operation = 'SUBTRACT'; cen.inputs[1].default_value = (0.5, 0.5, 0.5)
    L.new(tor2.outputs["Color"], cen.inputs[0])
    am2 = N.new("ShaderNodeVectorMath"); am2.operation = 'SCALE'; am2.inputs["Scale"].default_value = 0.55 / c["escala"]
    L.new(cen.outputs[0], am2.inputs[0])
    m2 = N.new("ShaderNodeVectorMath"); m2.operation = 'ADD'; L.new(mezcla.outputs["Result"], m2.inputs[0]); L.new(am2.outputs[0], m2.inputs[1])
    mezcla = m2
    capas = []
    for esc, w0 in ((c["escala"], 0.0), (c["escala"] * 1.7, 3.3)):
        vo = N.new("ShaderNodeTexVoronoi"); vo.voronoi_dimensions = '4D'; vo.feature = 'DISTANCE_TO_EDGE'; vo.inputs["Scale"].default_value = esc
        wv = N.new("ShaderNodeMath"); wv.operation = 'ADD'; wv.inputs[1].default_value = w0; L.new(ws.outputs[0], wv.inputs[0])
        L.new(mezcla.outputs[0], vo.inputs["Vector"]); L.new(wv.outputs[0], vo.inputs["W"])
        lin = N.new("ShaderNodeMapRange"); lin.inputs["From Min"].default_value = 0.0; lin.inputs["From Max"].default_value = 0.07
        lin.interpolation_type = 'SMOOTHSTEP'
        lin.inputs["To Min"].default_value = 1.0; lin.inputs["To Max"].default_value = 0.0; L.new(vo.outputs["Distance"], lin.inputs[0])
        capas.append(lin.outputs[0])
    mx = N.new("ShaderNodeMath"); mx.operation = 'MAXIMUM'; L.new(capas[0], mx.inputs[0]); L.new(capas[1], mx.inputs[1])
    var = N.new("ShaderNodeMapRange"); var.inputs["To Min"].default_value = 0.35; var.inputs["To Max"].default_value = 1.15
    L.new(tor.outputs["Fac"], var.inputs[0])
    mv = N.new("ShaderNodeMath"); mv.operation = 'MULTIPLY'; mv.use_clamp = True; L.new(mx.outputs[0], mv.inputs[0]); L.new(var.outputs[0], mv.inputs[1])
    pw = N.new("ShaderNodeMath"); pw.operation = 'POWER'; pw.inputs[1].default_value = 1.3; L.new(mv.outputs[0], pw.inputs[0])
    luz = N.new("ShaderNodeMapRange"); luz.inputs["To Min"].default_value = c.get("minimo", 0.5); luz.inputs["To Max"].default_value = 1.0
    L.new(pw.outputs[0], luz.inputs[0])
    # las ondas fisicas (atributo 'h' de la simulacion) enfocan la luz: crestas mas claras, valles mas oscuros -> anillos
    # de luz que avanzan por la arena (asi se ve una onda en agua tan somera, sobre todo desde arriba)
    ha = N.new("ShaderNodeAttribute"); ha.attribute_type = 'GEOMETRY'; ha.attribute_name = "h"
    foco = N.new("ShaderNodeMath"); foco.operation = 'MULTIPLY_ADD'; foco.inputs[1].default_value = a.get("enfoque_ondas", 320.0)
    foco.inputs[2].default_value = 1.0; L.new(ha.outputs["Fac"], foco.inputs[0])
    fc = N.new("ShaderNodeClamp"); fc.inputs["Min"].default_value = 0.4; fc.inputs["Max"].default_value = 1.6; L.new(foco.outputs[0], fc.inputs["Value"])
    luz2 = N.new("ShaderNodeMath"); luz2.operation = 'MULTIPLY'; L.new(luz.outputs[0], luz2.inputs[0]); L.new(fc.outputs[0], luz2.inputs[1])
    tr = N.new("ShaderNodeBsdfTransparent")
    if c.get("activas", True): L.new(luz2.outputs[0], tr.inputs["Color"])
    else:                     # sin causticas: el sol pasa entero (solo lo enfocan las ondas fisicas, si las hay)
        L.new(fc.outputs[0], tr.inputs["Color"])
    lp = N.new("ShaderNodeLightPath"); sh = N.new("ShaderNodeMixShader")
    L.new(lp.outputs["Is Shadow Ray"], sh.inputs["Fac"]); L.new(vidrio.outputs[0], sh.inputs[1]); L.new(tr.outputs[0], sh.inputs[2])
    L.new(sh.outputs[0], out.inputs["Surface"])
    vol = N.new("ShaderNodeVolumeAbsorption"); vol.inputs["Color"].default_value = (*_lin(a["color"]), 1)
    vol.inputs["Density"].default_value = a["absorcion"]; L.new(vol.outputs[0], out.inputs["Volume"])
    return m

def _atributo(N, nombre):
    at = N.new("ShaderNodeAttribute"); at.attribute_type = 'OBJECT'; at.attribute_name = nombre
    return at.outputs["Fac"]

def malla_agua(nombre, z1, fondo, fino=((-0.32, 0.32), (-0.32, 0.45)), paso=0.004,
               anillos=(1.06, 1.13, 1.22, 1.33, 1.47, 1.65, 1.9, 2.3, 3.0, 4.2, 6.5, 11.0, 22.0, 50.0, 100.0)):
    """Losa de agua cerrada: rejilla fina y uniforme (paso m) alrededor del bodegon, donde el oleaje y las ondas fisicas
    son geometria real; anillos cada vez mas gruesos hasta el horizonte; faldon y fondo para cerrar el volumen."""
    import bmesh
    (x0, x1), (y0, y1) = fino
    nx = int(round((x1 - x0) / paso)) + 1; ny = int(round((y1 - y0) / paso)) + 1
    bm = bmesh.new(); V = bm.verts.new
    rej = [[V((x0 + (x1 - x0) * i / (nx - 1), y0 + (y1 - y0) * j / (ny - 1), z1)) for i in range(nx)] for j in range(ny)]
    for j in range(ny - 1):
        for i in range(nx - 1): bm.faces.new((rej[j][i], rej[j][i + 1], rej[j + 1][i + 1], rej[j + 1][i]))
    borde = [rej[0][i] for i in range(nx)] + [rej[j][nx - 1] for j in range(1, ny)] + \
            [rej[ny - 1][i] for i in range(nx - 2, -1, -1)] + [rej[j][0] for j in range(ny - 2, 0, -1)]
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; prev = borde
    for s in anillos:                       # anillos: el borde escalado desde el centro (mismo numero de vertices)
        ani = [V((cx + (v.co.x - cx) * s, cy + (v.co.y - cy) * s, z1)) for v in borde]
        n = len(ani)
        for k in range(n): bm.faces.new((prev[k], prev[(k + 1) % n], ani[(k + 1) % n], ani[k]))
        prev = ani
    abajo = [V((v.co.x, v.co.y, fondo)) for v in prev]; n = len(abajo)
    for k in range(n): bm.faces.new((prev[k], abajo[k], abajo[(k + 1) % n], prev[(k + 1) % n]))
    c = V((cx, cy, fondo))
    for k in range(n): bm.faces.new((abajo[(k + 1) % n], abajo[k], c))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(nombre); bm.to_mesh(me); bm.free()
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    # atributos de la simulacion de ondas: 'fino' (la rejilla: los primeros nx*ny vertices) y 'esponja' (0 dentro, 1 en
    # el borde de la rejilla: absorbe las ondas en vez de reflejarlas)
    n = len(me.vertices); nf = nx * ny; borde = 0.06
    fino_v = [1.0] * nf + [0.0] * (n - nf); esp = [1.0] * n
    for k in range(nf):
        j, i = divmod(k, nx); x = x0 + (x1 - x0) * i / (nx - 1); y = y0 + (y1 - y0) * j / (ny - 1)
        d = min(x - x0, x1 - x, y - y0, y1 - y); esp[k] = max(0.0, 1.0 - d / borde)
    me.attributes.new("fino", 'FLOAT', 'POINT').data.foreach_set("value", fino_v)
    me.attributes.new("esponja", 'FLOAT', 'POINT').data.foreach_set("value", esp)
    return me

def agua(col_, fondo=-4.0):
    """Agua: losa cerrada con la superficie a la altura 'nivel' (el volumen absorbe: lo hondo es turquesa)."""
    z1 = TEMA["agua"]["nivel"]
    me = malla_agua("Agua", z1, fondo, paso=TEMA["agua"].get("paso", 0.004))
    ob = bpy.data.objects.new("Agua", me); col_.objects.link(ob); me.materials.append(material_agua())
    for k in range(N_ONDAS):
        ob[f"onda{k}_x"] = 0.0; ob[f"onda{k}_y"] = 0.0; ob[f"onda{k}_f"] = 1e6; ob[f"onda{k}_amp"] = 0.0
    return ob

# ---------------------------------------------------------------- agua en movimiento (fisicas de Blender)
def fisica_activa(): return bool(TEMA["agua"].get("fisica"))

def oleaje(agua_ob):
    """Oleaje continuo: modificador Ocean (simulacion espectral de Tessendorf) en modo desplazar, a escala de la lamina
    de agua junto a la orilla: olas cortas de pocos milimetros que llegan desde el fondo hacia la camara."""
    o = TEMA["agua"].get("oleaje") or {}
    m = agua_ob.modifiers.new("Oleaje", 'OCEAN'); m.geometry_mode = 'DISPLACE'
    m.spectrum = o.get("espectro", 'TEXEL_MARSEN_ARSLOE'); m.depth = o.get("hondo", 0.25)
    m.spatial_size = int(o.get("tam", 3)); m.resolution = int(o.get("resolucion", 12)); m.viewport_resolution = 6
    m.wind_velocity = o.get("viento", 2.2); m.wave_scale = o.get("escala", 0.6); m.wave_scale_min = o.get("ola_min", 0.004)
    m.choppiness = o.get("cresta", 0.9); m.damping = 0.6
    m.wave_alignment = o.get("alineacion", 0.45); m.wave_direction = math.radians(o.get("direccion", -90.0))
    m.random_seed = int(o.get("semilla", 3)); m.use_normals = False
    d = m.driver_add("time").driver; d.expression = f"frame / {bpy.context.scene.render.fps or 24}"
    return m

# Ondas fisicas: ecuacion de onda en una ZONA DE SIMULACION de Geometry Nodes sobre la rejilla fina del agua (Dynamic
# Paint no inicializa su superficie en Blender 5.2 sin interfaz: su cache sale vacia). Estado: altura 'h' y velocidad 'v'
# por vertice; en cada subpaso v += c*(media de vecinos - h) + impulso, v *= amortiguacion, h += v. Los impulsos (gotas,
# productos que se posan, toques) son puntos con su fotograma, y los productos son obstaculos (h = v = 0 dentro de su
# huella: las ondas rebotan en ellos). Se hornea a disco junto al .blend (blendcache_<nombre>/ondas/).
def _nodo(N, tipo, **props):
    n = N.new(tipo)
    for k, v in props.items(): setattr(n, k, v)
    return n

def _mate(N, L, op, a, b=None, valor=None):
    m = _nodo(N, "ShaderNodeMath", operation=op)
    for k, x in enumerate((a, b)):
        if x is None: continue
        if isinstance(x, (int, float)): m.inputs[k].default_value = x
        else: L.new(x, m.inputs[k])
    if valor is not None: m.inputs[1].default_value = valor
    return m.outputs[0]

def _atrib(N, nombre, tipo='FLOAT'):
    n = _nodo(N, "GeometryNodeInputNamedAttribute", data_type=tipo); n.inputs["Name"].default_value = nombre
    return n.outputs["Attribute"]

def _xy(N, L, v):
    m = _nodo(N, "ShaderNodeVectorMath", operation='MULTIPLY'); L.new(v, m.inputs[0]); m.inputs[1].default_value = (1, 1, 0)
    return m.outputs[0]

def _activos(N, L, ob, frame, campo, op):
    """Puntos del objeto 'ob' activos en este fotograma: impulsos (|f - frame| <= 0.5) u obstaculos (desde <= frame)."""
    oi = _nodo(N, "GeometryNodeObjectInfo", transform_space='RELATIVE'); oi.inputs["Object"].default_value = ob
    d = _nodo(N, "GeometryNodeDeleteGeometry", domain='POINT')
    L.new(oi.outputs["Geometry"], d.inputs["Geometry"])
    if op == "impulso":       # activo mientras 0 <= frame - f < dur
        edad = _mate(N, L, 'SUBTRACT', frame, _atrib(N, campo))
        fuera = _mate(N, L, 'MAXIMUM', _mate(N, L, 'LESS_THAN', edad, -0.5), _mate(N, L, 'GREATER_THAN', edad, _mate(N, L, 'SUBTRACT', _atrib(N, "dur"), 0.5)))
        L.new(fuera, d.inputs["Selection"])
    else:
        L.new(_mate(N, L, 'GREATER_THAN', _atrib(N, campo), frame), d.inputs["Selection"])
    return d.outputs["Geometry"]

def _muestra(N, L, geo, campo, indice, tipo='FLOAT'):
    s = _nodo(N, "GeometryNodeSampleIndex", data_type=tipo, domain='POINT')
    L.new(geo, s.inputs["Geometry"]); L.new(indice, s.inputs["Index"])
    L.new(_nodo(N, "GeometryNodeInputPosition").outputs[0] if campo == "posicion" else _atrib(N, campo), s.inputs["Value"])
    return s.outputs["Value"]

def _guarda(N, L, geo, nombre, campo):
    st = _nodo(N, "GeometryNodeStoreNamedAttribute", data_type='FLOAT', domain='POINT'); st.inputs["Name"].default_value = nombre
    L.new(geo, st.inputs["Geometry"]); L.new(campo, st.inputs["Value"])
    return st.outputs["Geometry"]

def grupo_ondas(impulsos, obstaculos, o):
    """Grupo de nodos 'Ondas fisicas' (zona de simulacion)."""
    ng = bpy.data.node_groups.new("Ondas fisicas", 'GeometryNodeTree')
    ng.interface.new_socket("Geometry", in_out='INPUT', socket_type='NodeSocketGeometry')
    ng.interface.new_socket("Geometry", in_out='OUTPUT', socket_type='NodeSocketGeometry')
    N, L = ng.nodes, ng.links
    gi = N.new("NodeGroupInput"); go = N.new("NodeGroupOutput")
    si = N.new("GeometryNodeSimulationInput"); so = N.new("GeometryNodeSimulationOutput"); si.pair_with_output(so)
    L.new(gi.outputs[0], si.inputs["Geometry"])
    frame = _nodo(N, "GeometryNodeInputSceneTime").outputs["Frame"]
    pos = _xy(N, L, _nodo(N, "GeometryNodeInputPosition").outputs[0])
    # impulsos activos: anillo gaussiano amp * exp(-((r - radio) / ancho)^2) alrededor de cada punto
    imp = _activos(N, L, impulsos, frame, "f", "impulso")
    cerca = _nodo(N, "GeometryNodeSampleNearest", domain='POINT'); L.new(imp, cerca.inputs["Geometry"]); L.new(pos, cerca.inputs["Sample Position"])
    ci = _xy(N, L, _muestra(N, L, imp, "posicion", cerca.outputs["Index"], 'FLOAT_VECTOR'))
    dist = _nodo(N, "ShaderNodeVectorMath", operation='DISTANCE'); L.new(pos, dist.inputs[0]); L.new(ci, dist.inputs[1])
    u = _mate(N, L, 'DIVIDE', _mate(N, L, 'SUBTRACT', dist.outputs["Value"], _muestra(N, L, imp, "radio", cerca.outputs["Index"])),
              _mate(N, L, 'MAXIMUM', _muestra(N, L, imp, "ancho", cerca.outputs["Index"]), 1e-4))
    gauss = _mate(N, L, 'EXPONENT', _mate(N, L, 'MULTIPLY', _mate(N, L, 'MULTIPLY', u, u), -1.0))
    # el impulso oscila durante 'dur' fotogramas con periodo 'periodo' y se apaga: emite un tren de anillos concentricos
    # (como en la referencia de LANEIGE) en vez de un solo frente
    idx = cerca.outputs["Index"]
    edad = _mate(N, L, 'SUBTRACT', frame, _muestra(N, L, imp, "f", idx))
    fase = _mate(N, L, 'SINE', _mate(N, L, 'MULTIPLY', _mate(N, L, 'DIVIDE', edad, _mate(N, L, 'MAXIMUM', _muestra(N, L, imp, "periodo", idx), 1.0)), 2 * math.pi))
    apaga = _mate(N, L, 'SUBTRACT', 1.0, _mate(N, L, 'DIVIDE', edad, _mate(N, L, 'MAXIMUM', _muestra(N, L, imp, "dur", idx), 1.0)))
    osc = _mate(N, L, 'MULTIPLY', fase, apaga)
    # el primer fotograma siempre empuja (sen(0) = 0 no haria nada): coseno desplazado
    osc = _mate(N, L, 'ADD', osc, _mate(N, L, 'MULTIPLY', _mate(N, L, 'LESS_THAN', edad, 0.5), 1.0))
    impulso = _mate(N, L, 'MULTIPLY', _mate(N, L, 'MULTIPLY', gauss, _muestra(N, L, imp, "amp", idx)), osc)
    # obstaculos activos: dentro de la huella (circulo de 'radio') de un producto
    obs = _activos(N, L, obstaculos, frame, "desde", "obstaculo")
    co = _nodo(N, "GeometryNodeSampleNearest", domain='POINT'); L.new(obs, co.inputs["Geometry"]); L.new(pos, co.inputs["Sample Position"])
    cobs = _xy(N, L, _muestra(N, L, obs, "posicion", co.outputs["Index"], 'FLOAT_VECTOR'))
    do = _nodo(N, "ShaderNodeVectorMath", operation='DISTANCE'); L.new(pos, do.inputs[0]); L.new(cobs, do.inputs[1])
    dentro = _mate(N, L, 'LESS_THAN', do.outputs["Value"], _muestra(N, L, obs, "radio", co.outputs["Index"]))
    hay = _nodo(N, "GeometryNodeAttributeDomainSize", component='MESH')
    L.new(obs, hay.inputs["Geometry"])
    dentro = _mate(N, L, 'MULTIPLY', dentro, _mate(N, L, 'GREATER_THAN', hay.outputs["Point Count"], 0.5))
    libre = _mate(N, L, 'MULTIPLY', _atrib(N, "fino"), _mate(N, L, 'SUBTRACT', 1.0, dentro))
    sub = int(o.get("subpasos", 3)); c = o.get("velocidad", 1.2); amort = 1.0 - o.get("amortiguacion", 0.015)
    geo = si.outputs["Geometry"]
    for k in range(sub):
        h, v = _atrib(N, "h"), _atrib(N, "v")
        blur = _nodo(N, "GeometryNodeBlurAttribute", data_type='FLOAT'); blur.inputs["Iterations"].default_value = 1
        L.new(h, blur.inputs["Value"])
        lap = _mate(N, L, 'SUBTRACT', blur.outputs["Value"], h)
        v1 = _mate(N, L, 'ADD', _mate(N, L, 'ADD', _mate(N, L, 'MULTIPLY', lap, c), v), _mate(N, L, 'DIVIDE', impulso, float(sub)))
        esp = _mate(N, L, 'SUBTRACT', 1.0, _mate(N, L, 'MULTIPLY', _atrib(N, "esponja"), 0.25))
        v1 = _mate(N, L, 'MULTIPLY', _mate(N, L, 'MULTIPLY', v1, amort), esp)
        v1 = _mate(N, L, 'MULTIPLY', v1, libre)
        # orden: la velocidad nueva se guarda aparte ('vn') con h y v viejas; luego h = h + vn; luego v = vn (si v se
        # guardara antes, el campo de h leeria la v ya nueva y la sumaria dos veces: la simulacion diverge)
        geo = _guarda(N, L, geo, "vn", v1)
        geo = _guarda(N, L, geo, "h", _mate(N, L, 'MULTIPLY', _mate(N, L, 'ADD', _atrib(N, "h"), _atrib(N, "vn")), libre))
        geo = _guarda(N, L, geo, "v", _atrib(N, "vn"))
    qa = _nodo(N, "GeometryNodeRemoveAttribute"); qa.inputs["Name"].default_value = "vn"
    L.new(geo, qa.inputs["Geometry"]); geo = qa.outputs["Geometry"]
    L.new(geo, so.inputs["Geometry"])
    # fuera de la simulacion: la altura desplaza la superficie (el oleaje se suma despues, en el modificador Ocean)
    off = _nodo(N, "ShaderNodeCombineXYZ"); L.new(_atrib(N, "h"), off.inputs["Z"])
    sp = _nodo(N, "GeometryNodeSetPosition"); L.new(so.outputs["Geometry"], sp.inputs["Geometry"]); L.new(off.outputs[0], sp.inputs["Offset"])
    L.new(sp.outputs["Geometry"], go.inputs[0])
    return ng

def nube(col_, nombre, puntos, campos):
    """Objeto de solo vertices (no se renderiza) con atributos por punto: los impulsos o los obstaculos de las ondas."""
    me = bpy.data.meshes.new(nombre); me.from_pydata([p["pos"] for p in puntos] or [(0, 0, -50)], [], []); me.update()
    for c in campos:
        a = me.attributes.new(c, 'FLOAT', 'POINT')
        a.data.foreach_set("value", [float(p[c]) for p in puntos] if puntos else [1e6 if c in ("f", "desde") else 1.0 if c in ("dur", "periodo") else 0.0])
    ob = bpy.data.objects.new(nombre, me); col_.objects.link(ob); ob.hide_render = True
    return ob

def ondas_fisicas(agua_ob, col_, impulsos, obstaculos, nombre_blend):
    """Modificador 'Ondas' (antes del oleaje): impulsos = [dict(pos, f, amp, radio, ancho)], obstaculos = [dict(pos,
    radio, desde)]. Devuelve el modificador; se hornea con hornear()."""
    o = TEMA["agua"].get("ondas") or {}
    for d in impulsos: d.setdefault("dur", 1.0); d.setdefault("periodo", 4.0)
    imp = nube(col_, "Ondas impulsos", impulsos, ("f", "amp", "radio", "ancho", "dur", "periodo"))
    obs = nube(col_, "Ondas obstaculos", obstaculos, ("radio", "desde"))
    m = agua_ob.modifiers.new("Ondas", 'NODES'); m.node_group = grupo_ondas(imp, obs, o)
    agua_ob.modifiers.move(agua_ob.modifiers.find("Ondas"), 0)          # antes del oleaje
    m.bake_target = 'DISK'; m.bake_directory = f"//blendcache_{nombre_blend}/ondas/"
    return m

def hornear(sc, agua_ob):
    """Hornea la simulacion de ondas a disco (el .blend tiene que estar guardado: la ruta es relativa a el)."""
    with bpy.context.temp_override(scene=sc, object=agua_ob, active_object=agua_ob, selected_objects=[agua_ob]):
        return bpy.ops.object.simulation_nodes_cache_bake(selected=True)

def poner_onda(agua_ob, k, x, y, f0, amp=1.0):
    """Enciende el anillo k: centro (x, y), empieza en el fotograma f0."""
    if k >= N_ONDAS: return False
    agua_ob[f"onda{k}_x"] = float(x); agua_ob[f"onda{k}_y"] = float(y); agua_ob[f"onda{k}_f"] = float(f0); agua_ob[f"onda{k}_amp"] = float(amp)
    return True

# ---------------------------------------------------------------- sol
def sol(col_):
    s = TEMA["sol"]; d = bpy.data.lights.new("Sol", 'SUN'); d.energy = s["fuerza"]; d.angle = math.radians(s["angulo"])
    d.color = _lin(s["color"])
    ob = bpy.data.objects.new("Sol", d); col_.objects.link(ob)
    e, a = math.radians(s["elevacion"]), math.radians(s["azimut"])
    hacia = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))     # 0 = desde la camara (-Y)
    ob.rotation_euler = (-hacia).to_track_quat('-Z', 'Y').to_euler()
    return ob

# ---------------------------------------------------------------- piedras y conchas
def material_piedra(nombre, color, rnd):
    m = bpy.data.materials.new(nombre); N, L = _arbol(m)
    out = N.new("ShaderNodeOutputMaterial"); b = N.new("ShaderNodeBsdfPrincipled")
    tc = N.new("ShaderNodeTexCoord")
    vo = N.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = 260.0; vo.inputs["Randomness"].default_value = 1.0
    L.new(tc.outputs["Object"], vo.inputs["Vector"])
    ru = N.new("ShaderNodeTexNoise"); ru.inputs["Scale"].default_value = 90.0; ru.inputs["Detail"].default_value = 6.0
    L.new(tc.outputs["Object"], ru.inputs["Vector"])
    base = _lin(color); claro = tuple(min(1, x * 1.9 + 0.05) for x in base); oscuro = tuple(x * 0.45 for x in base)
    cr = N.new("ShaderNodeValToRGB"); cr.color_ramp.elements[0].color = (*oscuro, 1); cr.color_ramp.elements[1].color = (*claro, 1)
    cr.color_ramp.elements[0].position = 0.35; cr.color_ramp.elements[1].position = 0.65
    L.new(ru.outputs["Fac"], cr.inputs[0])
    mo = N.new("ShaderNodeMath"); mo.operation = 'LESS_THAN'; mo.inputs[1].default_value = 0.14; L.new(vo.outputs["Distance"], mo.inputs[0])
    motas = N.new("ShaderNodeMix"); motas.data_type = 'RGBA'; motas.inputs["B"].default_value = (*oscuro, 1)
    L.new(mo.outputs[0], motas.inputs["Factor"]); L.new(cr.outputs["Color"], motas.inputs["A"])
    L.new(motas.outputs["Result"], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.3
    bump = N.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.15; L.new(ru.outputs["Fac"], bump.inputs["Height"])
    L.new(bump.outputs["Normal"], b.inputs["Normal"]); L.new(b.outputs[0], out.inputs["Surface"])
    return m

def piedra(col_, nombre, pos, tam, color, rnd):
    import bmesh
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=4, radius=1.0)
    sx, sy, sz = 1.0, rnd.uniform(0.65, 0.9), rnd.uniform(0.38, 0.55)
    fa = [rnd.uniform(0, 6.28) for _ in range(6)]
    for v in bm.verts:
        x, y, z = v.co
        bulto = 1 + 0.07 * math.sin(3 * x + fa[0]) * math.cos(2 * y + fa[1]) + 0.05 * math.sin(4 * z + fa[2] + 2 * x)
        v.co = Vector((x * sx * bulto, y * sy * bulto, z * sz * bulto)) * tam / 2
    me = bpy.data.meshes.new(nombre); bm.to_mesh(me); bm.free()
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    ob = bpy.data.objects.new(nombre, me); col_.objects.link(ob)
    ob.location = (pos[0], pos[1], -tam * sz * 0.18); ob.rotation_euler = (rnd.uniform(-0.15, 0.15), rnd.uniform(-0.15, 0.15), rnd.uniform(0, 6.28))
    me.materials.append(material_piedra(f"Piedra {color}", color, rnd))
    return ob

def importar_decorado(clave, ruta, col_):
    """El modelo del decorado (gltf de Poly Haven o .blend de BlenderKit), unido en un objeto, base en z=0 y centrado."""
    antes = set(bpy.data.objects)
    if ruta.endswith(".gltf") or ruta.endswith(".glb"):
        bpy.ops.import_scene.gltf(filepath=ruta)
    else:
        with bpy.data.libraries.load(ruta, link=False) as (src, dst): dst.objects = list(src.objects)
        for o in dst.objects:
            if o: bpy.context.scene.collection.objects.link(o)
    nuevos = [o for o in bpy.data.objects if o not in antes and o.type == 'MESH']
    for o in [o for o in bpy.data.objects if o not in antes and o.type != 'MESH']: bpy.data.objects.remove(o)
    if not nuevos: return None
    for o in nuevos:          # sin padres ni transformaciones: todo aplicado al mundo
        mw = o.matrix_world.copy(); o.parent = None; o.data = o.data.copy(); o.data.transform(mw); o.matrix_world = Matrix()
    base = nuevos[0]
    if len(nuevos) > 1:
        with bpy.context.temp_override(active_object=base, selected_editable_objects=nuevos, object=base):
            bpy.ops.object.join()
    for c in list(base.users_collection): c.objects.unlink(base)
    col_.objects.link(base); base.name = f"Decorado {clave}"
    bb = [Vector(v) for v in base.bound_box]
    mn = Vector([min(v[i] for v in bb) for i in range(3)]); mx = Vector([max(v[i] for v in bb) for i in range(3)])
    base.data.transform(Matrix.Translation(Vector(((mn.x + mx.x) / -2, (mn.y + mx.y) / -2, -mn.z))))
    base["tam"] = max(mx.x - mn.x, mx.y - mn.y, mx.z - mn.z)
    return base

def decorado(col_, rutas, huecos, semilla=3):
    """Conchas y piedras en los 'huecos' [(x, y, radio_libre, rol)] que deja el bodegon (rol: delante, lado, detras)."""
    rnd = random.Random(semilla); obs = []
    cfg = TEMA.get("decorado", {}); pz = TEMA.get("piedras", {})
    modelos = {}
    for k, c in cfg.items():
        if rutas.get(k): modelos[k] = (c, rutas[k])
    orden = [k for k in ("caracola", "berberecho") if k in modelos]
    for i, (x, y, libre, rol) in enumerate(huecos):
        if orden and rol in ("delante", "lado") and i < len(orden) * 2:
            k = orden[i % len(orden)]; c, ruta = modelos[k]
            ob = importar_decorado(k, ruta, col_)
            if ob:
                esc = min(c["alto"], max(libre * 2.2, c["alto"] * 0.6)) / max(1e-6, ob["tam"]); ob.scale = (esc, esc, esc)
                ob.location = (x, y, -0.001); ob.rotation_euler = (0, 0, rnd.uniform(0, 6.28)); obs.append(ob); continue
        tam = min(rnd.uniform(*pz.get("tam", (0.018, 0.04))), libre * 1.5)
        obs.append(piedra(col_, f"Piedra {i + 1}", (x, y), tam, rnd.choice(pz.get("colores", ("#6E5646",))), rnd))
    return obs

# ---------------------------------------------------------------- fondo: orilla con palmeras
def borde_orilla(y):
    """x del borde del agua a la distancia y: linea de costa ondulada e irregular (tres ondas de distinto tamano que
    crecen con la distancia), no recta."""
    o = (TEMA.get("fondo") or {}).get("orilla") or {}
    base = o.get("x0", 2.2) + o.get("pendiente", 0.1) * max(0.0, y)
    k = o.get("ondulacion", 1.0) * (0.25 + 0.03 * max(0.0, y))
    return base + k * (math.sin(y * 0.21 + 0.7) + 0.55 * math.sin(y * 0.53 + 2.1) + 0.3 * math.sin(y * 1.37 + 4.0))

def material_orilla(m_arena):
    """Arena de la orilla: la misma, con una franja de ARENA HUMEDA junto al agua (mas oscura y brillante, como recien
    mojada) que se seca al subir por la playa ('humeda' m de altura sobre el agua)."""
    o = (TEMA.get("fondo") or {}).get("orilla") or {}
    m = m_arena.copy(); m.name = "Playa arena orilla"
    N, L = m.node_tree.nodes, m.node_tree.links
    b = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    geo = N.new("ShaderNodeNewGeometry"); sep = N.new("ShaderNodeSeparateXYZ"); L.new(geo.outputs["Position"], sep.inputs[0])
    ru = N.new("ShaderNodeTexNoise"); ru.inputs["Scale"].default_value = 0.6; ru.inputs["Detail"].default_value = 3.0
    L.new(geo.outputs["Position"], ru.inputs["Vector"])
    irr = N.new("ShaderNodeMath"); irr.operation = 'MULTIPLY_ADD'; irr.inputs[1].default_value = o.get("humeda", 0.14) * 0.6
    L.new(ru.outputs["Fac"], irr.inputs[0]); L.new(sep.outputs["Z"], irr.inputs[2])           # borde irregular de lo mojado
    moja = N.new("ShaderNodeMapRange"); moja.inputs["From Min"].default_value = TEMA["agua"]["nivel"] + o.get("humeda", 0.14)
    moja.inputs["From Max"].default_value = TEMA["agua"]["nivel"]; L.new(irr.outputs[0], moja.inputs[0])
    col = b.inputs["Base Color"]
    if col.is_linked:
        src = col.links[0].from_socket
        osc = N.new("ShaderNodeMix"); osc.data_type = 'RGBA'; osc.blend_type = 'MULTIPLY'
        osc.inputs["B"].default_value = (*_lin(o.get("color_humeda", "#B98C80")), 1)
        L.new(moja.outputs[0], osc.inputs["Factor"]); L.new(src, osc.inputs["A"]); L.new(osc.outputs["Result"], col)
    rug = N.new("ShaderNodeMapRange"); rug.inputs["To Min"].default_value = TEMA["arena"]["rug"]; rug.inputs["To Max"].default_value = 0.12
    L.new(moja.outputs[0], rug.inputs[0])
    if b.inputs["Roughness"].is_linked:
        for l in list(b.inputs["Roughness"].links): m.node_tree.links.remove(l)
    L.new(rug.outputs[0], b.inputs["Roughness"])
    co = N.new("ShaderNodeMath"); co.operation = 'MULTIPLY'; co.inputs[1].default_value = 0.6; L.new(moja.outputs[0], co.inputs[0])
    L.new(co.outputs[0], b.inputs["Coat Weight"]); b.inputs["Coat Roughness"].default_value = 0.05
    return m

def fondo(col_, rutas, mat_arena=None):
    """Orilla de arena a la derecha (entra en el agua: sube desde bajo el agua hasta 'alto' m) y palmeras de tamano real
    sobre ella, inclinadas hacia la playa."""
    cfg = TEMA.get("fondo") or {}
    if not cfg: return []
    o = cfg.get("orilla") or {}; alto = o.get("alto", 0.45)
    nx, ny = 140, 220; verts = []
    xs = [-0.5 + o.get("ancho", 60.0) * (i / (nx - 1)) ** 1.6 for i in range(nx)]
    ys = [-3.0 + o.get("largo", 93.0) * (j / (ny - 1)) ** 1.4 for j in range(ny)]
    for y in ys:
        b = borde_orilla(y)
        for x in xs:
            t = max(0.0, min(1.0, (x - b + 0.8) / 3.5)); z = -0.12 + (alto + 0.12) * t * t * (3 - 2 * t)
            z += 0.05 * math.sin(0.7 * x + 0.3 * y) * t
            verts.append((x, y, z))
    caras = [(j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i) for j in range(ny - 1) for i in range(nx - 1)]
    me = bpy.data.meshes.new("Orilla"); me.from_pydata(verts, [], caras); me.update()
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    orilla = bpy.data.objects.new("Orilla", me); col_.objects.link(orilla)
    m = mat_arena or bpy.data.materials.get("Playa arena")
    if m: me.materials.append(material_orilla(m))
    obs = [orilla]
    for k, p in enumerate(cfg.get("palmeras") or []):
        ruta = rutas.get(p["modelo"])
        if not ruta: continue
        ob = importar_decorado(f"palmera {k + 1}", ruta, col_)
        if not ob: continue
        esc = p.get("alto", 11.0) / max(1e-6, ob["tam"]); ob.scale = (esc,) * 3
        x = borde_orilla(p["y"]) + p.get("dentro", 2.0)
        ob.location = (x, p["y"], alto - 0.05); ob.rotation_euler = (0, 0, math.radians(p.get("giro", 0.0)))
        obs.append(ob)
    # el agua refleja el cielo turquesa (como antes), no la orilla ni las palmeras: si no, a ras de agua el reflejo de la
    # orilla volvia el agua un espejo gris
    for ob in obs: ob.visible_glossy = False
    return obs

# ---------------------------------------------------------------- render
def render(sc, calidad="final"):
    """Cycles en la GPU; AgX con contraste medio-alto (sol de playa), compositor con brillo suave y destellos en estrella
    en los reflejos del sol."""
    import gp_base as GB
    sc.render.engine = 'CYCLES'; GB.gpu_cycles(sc)
    cy = sc.cycles; cy.samples = {"borrador": 32, "previa": 64}.get(calidad, 160); cy.use_adaptive_sampling = True
    cy.adaptive_threshold = 0.015; cy.use_denoising = True
    cy.max_bounces = 16; cy.diffuse_bounces = 3; cy.glossy_bounces = 6; cy.transmission_bounces = 14; cy.volume_bounces = 0
    cy.transparent_max_bounces = 24; cy.caustics_reflective = False; cy.caustics_refractive = False
    cy.sample_clamp_indirect = 8.0; cy.filter_width = 1.5
    sc.view_settings.view_transform = 'AgX'
    try: sc.view_settings.look = 'AgX - Medium High Contrast'
    except TypeError: pass
    sc.view_settings.exposure = TEMA.get("exposicion", 0.3)
    sc.render.use_motion_blur = bool(TEMA.get("desenfoque_movimiento", 0.0)); sc.render.motion_blur_shutter = TEMA.get("desenfoque_movimiento", 0.0) or 0.5
    try:
        grupo = bpy.data.node_groups.new("Playa compositor", 'CompositorNodeTree'); sc.compositing_node_group = grupo
    except (AttributeError, TypeError):
        sc.use_nodes = True; grupo = sc.node_tree
    N, L = grupo.nodes, grupo.links
    for n in list(N): N.remove(n)
    rl = N.new("CompositorNodeRLayers"); ent = rl.outputs["Image"]
    for tipo, umbral, fuerza, tam in (("Bloom", 1.6, 0.22, 0.5), ("Streaks", 6.0, 0.35, None)):
        g = N.new("CompositorNodeGlare")
        if hasattr(g, "glare_type"): g.glare_type = tipo.upper()
        else: g.inputs["Type"].default_value = tipo
        for nombre, valor in (("Threshold", umbral), ("Strength", fuerza), ("Size", tam), ("Quality", 'High'), ("Streaks", 4),
                              ("Streak Length", 0.35), ("Fade", 0.85)):
            if valor is not None and nombre in g.inputs:
                try: g.inputs[nombre].default_value = valor
                except (TypeError, ValueError): pass
        L.new(ent, g.inputs["Image"]); ent = g.outputs["Image"]
    if hasattr(grupo, "interface") and not any(i.in_out == 'OUTPUT' for i in grupo.interface.items_tree):
        grupo.interface.new_socket("Image", in_out='OUTPUT', socket_type='NodeSocketColor')
    out = N.new("NodeGroupOutput") if hasattr(grupo, "interface") else N.new("CompositorNodeComposite")
    L.new(ent, out.inputs[0])

# ---------------------------------------------------------------- ola que rompe contra los productos (Mantaflow)
# Simulacion de fluidos de Blender: un muro de agua detras del bodegon se suelta con velocidad hacia la camara, se
# desploma, rompe contra los productos (efectores) y sale por delante. Espuma: particulas secundarias de Mantaflow
# (espuma, spray, burbujas) y, en la malla, blanco donde el agua va rapida (atributo 'velocity'). Se hornea a disco en
# la etapa de animacion (blendcache_<nombre>/ola/).
def material_ola():
    """Agua de la ola: transmision (IOR 1,333) que se vuelve espuma blanca donde corre deprisa, con encaje de burbujas."""
    a = TEMA["agua"]; o = TEMA.get("ola") or {}
    m = bpy.data.materials.get("Playa ola")
    if m: return m
    m = bpy.data.materials.new("Playa ola"); N, L = _arbol(m)
    out = N.new("ShaderNodeOutputMaterial")
    agua = N.new("ShaderNodeBsdfPrincipled"); agua.inputs["Transmission Weight"].default_value = 1.0
    agua.inputs["Roughness"].default_value = 0.02; agua.inputs["IOR"].default_value = 1.333
    esp = N.new("ShaderNodeBsdfPrincipled"); esp.inputs["Base Color"].default_value = (*_lin("#F7F6F1"), 1)
    esp.inputs["Roughness"].default_value = 0.75; esp.inputs["Subsurface Weight"].default_value = 0.3
    esp.inputs["Subsurface Radius"].default_value = (0.002, 0.002, 0.002)
    vel = N.new("ShaderNodeAttribute"); vel.attribute_type = 'GEOMETRY'; vel.attribute_name = "velocity"
    lv = N.new("ShaderNodeVectorMath"); lv.operation = 'LENGTH'; L.new(vel.outputs["Vector"], lv.inputs[0])
    rv = N.new("ShaderNodeMapRange"); rv.inputs["From Min"].default_value = o.get("espuma_desde", 0.25)
    rv.inputs["From Max"].default_value = o.get("espuma_hasta", 0.8); L.new(lv.outputs["Value"], rv.inputs[0])
    # encaje de espuma: celdas de burbujas (Voronoi) con huecos (ruido)
    tc = N.new("ShaderNodeTexCoord")
    vo = N.new("ShaderNodeTexVoronoi"); vo.feature = 'DISTANCE_TO_EDGE'; vo.inputs["Scale"].default_value = 260.0
    L.new(tc.outputs["Object"], vo.inputs["Vector"])
    bord = N.new("ShaderNodeMapRange"); bord.inputs["From Min"].default_value = 0.0; bord.inputs["From Max"].default_value = 0.12
    bord.inputs["To Min"].default_value = 1.0; bord.inputs["To Max"].default_value = 0.45; L.new(vo.outputs["Distance"], bord.inputs[0])
    ru = N.new("ShaderNodeTexNoise"); ru.inputs["Scale"].default_value = 45.0; ru.inputs["Detail"].default_value = 4.0
    L.new(tc.outputs["Object"], ru.inputs["Vector"])
    hue = N.new("ShaderNodeMapRange"); hue.inputs["From Min"].default_value = 0.38; hue.inputs["From Max"].default_value = 0.6
    L.new(ru.outputs["Fac"], hue.inputs[0])
    enc = N.new("ShaderNodeMath"); enc.operation = 'MULTIPLY'; L.new(bord.outputs[0], enc.inputs[0]); L.new(hue.outputs[0], enc.inputs[1])
    f = N.new("ShaderNodeMath"); f.operation = 'MULTIPLY'; f.use_clamp = True; L.new(rv.outputs[0], f.inputs[0]); L.new(enc.outputs[0], f.inputs[1])
    f2 = N.new("ShaderNodeMath"); f2.operation = 'MULTIPLY'; f2.use_clamp = True; f2.inputs[1].default_value = 1.6; L.new(f.outputs[0], f2.inputs[0])
    mx = N.new("ShaderNodeMixShader"); L.new(f2.outputs[0], mx.inputs["Fac"]); L.new(agua.outputs[0], mx.inputs[1]); L.new(esp.outputs[0], mx.inputs[2])
    # sombra: el agua deja pasar el sol (la espuma, menos)
    lp = N.new("ShaderNodeLightPath"); tr = N.new("ShaderNodeBsdfTransparent")
    inv = N.new("ShaderNodeMath"); inv.operation = 'MULTIPLY_ADD'; inv.inputs[1].default_value = -0.6; inv.inputs[2].default_value = 0.95
    L.new(f2.outputs[0], inv.inputs[0]); comb = N.new("ShaderNodeCombineColor")
    for k in range(3): L.new(inv.outputs[0], comb.inputs[k])
    L.new(comb.outputs[0], tr.inputs["Color"])
    sh = N.new("ShaderNodeMixShader"); L.new(lp.outputs["Is Shadow Ray"], sh.inputs["Fac"]); L.new(mx.outputs[0], sh.inputs[1]); L.new(tr.outputs[0], sh.inputs[2])
    L.new(sh.outputs[0], out.inputs["Surface"])
    vol = N.new("ShaderNodeVolumeAbsorption"); vol.inputs["Color"].default_value = (*_lin(a["color"]), 1)
    vol.inputs["Density"].default_value = a["absorcion"] * o.get("absorcion", 3.0); L.new(vol.outputs[0], out.inputs["Volume"])
    return m

def _material_particula(nombre, color, vidrio=False):
    m = bpy.data.materials.get(nombre)
    if m: return m
    m = bpy.data.materials.new(nombre); N, L = _arbol(m)
    out = N.new("ShaderNodeOutputMaterial"); b = N.new("ShaderNodeBsdfPrincipled")
    b.inputs["Base Color"].default_value = (*_lin(color), 1)
    if vidrio: b.inputs["Transmission Weight"].default_value = 1.0; b.inputs["Roughness"].default_value = 0.0; b.inputs["IOR"].default_value = 1.333
    else:      # espuma: blanca y algo luminosa (si no, a contraluz sale gris como sal)
        b.inputs["Roughness"].default_value = 0.6; b.inputs["Subsurface Weight"].default_value = 0.5; b.inputs["Subsurface Radius"].default_value = (0.002,) * 3
        b.inputs["Emission Color"].default_value = (*_lin(color), 1); b.inputs["Emission Strength"].default_value = 0.18
    L.new(b.outputs[0], out.inputs["Surface"])
    return m

REF_OLA = os.path.join(CP.COMIC, "referencias", "agua_movimiento", "drive_1KBZIngTx7ZR1rh7PViekU4d-ikoYykAg",
                       "beach-reddit-flip-fluids.blend")

def material_ref(nombre):
    """Material de la escena de referencia de FLIP Fluids (solo datos: se cargan los nodos, no se ejecuta nada).
    None si no esta la referencia."""
    m = bpy.data.materials.get("Ref " + nombre)
    if m: return m
    if not os.path.exists(REF_OLA): return None
    with bpy.data.libraries.load(REF_OLA, link=False) as (src, dst):
        if nombre not in src.materials: return None
        dst.materials = [nombre]
    m = dst.materials[0]; m.name = "Ref " + nombre
    return m

def material_espuma_jabonosa(N, L):
    """Shader de espuma jabonosa (referencia del usuario: referencias/agua_movimiento/espuma_jabonosa_usuario.jpg): capa
    blanca lechosa de burbujas diminutas (relieve de cupulas a dos tamanos), brillo humedo y huecos irregulares por los
    que se ve el agua. Devuelve (shader, factor de cobertura 0-1)."""
    o = TEMA.get("ola") or {}
    tc = N.new("ShaderNodeTexCoord")
    def burbujas(escala):
        vo = N.new("ShaderNodeTexVoronoi"); vo.feature = 'SMOOTH_F1'; vo.inputs["Scale"].default_value = escala
        vo.inputs["Smoothness"].default_value = 0.6; L.new(tc.outputs["Object"], vo.inputs["Vector"])
        return vo.outputs["Distance"]
    b0 = burbujas(o.get("burbuja_micro", 1800.0))
    b1, b2 = burbujas(o.get("burbuja_fina", 900.0)), burbujas(o.get("burbuja_gruesa", 320.0))
    alto = N.new("ShaderNodeMath"); alto.operation = 'MULTIPLY_ADD'; alto.inputs[1].default_value = 0.6
    L.new(b1, alto.inputs[0]); L.new(b2, alto.inputs[2])
    alto2 = N.new("ShaderNodeMath"); alto2.operation = 'MULTIPLY_ADD'; alto2.inputs[1].default_value = 0.35
    L.new(b0, alto2.inputs[0]); L.new(alto.outputs[0], alto2.inputs[2])
    bump = N.new("ShaderNodeBump"); bump.invert = True; bump.inputs["Strength"].default_value = o.get("relieve_espuma", 1.0)
    bump.inputs["Distance"].default_value = o.get("hondo_espuma", 0.0015); L.new(alto2.outputs[0], bump.inputs["Height"])
    # paredes entre burbujas algo mas oscuras (cada burbujita se lee) y blanco algo gris (no quemado)
    pared = N.new("ShaderNodeMapRange"); pared.inputs["From Min"].default_value = 0.0; pared.inputs["From Max"].default_value = 0.35
    pared.inputs["To Min"].default_value = o.get("pared_espuma", 0.72); pared.inputs["To Max"].default_value = 1.0
    L.new(b1, pared.inputs[0])
    tono = N.new("ShaderNodeMix"); tono.data_type = 'RGBA'; tono.blend_type = 'MULTIPLY'; tono.inputs["Factor"].default_value = 1.0
    tono.inputs["A"].default_value = (*_lin(o.get("color_espuma", "#ECECE6")), 1); L.new(pared.outputs[0], tono.inputs["B"])
    esp = N.new("ShaderNodeBsdfPrincipled"); L.new(tono.outputs["Result"], esp.inputs["Base Color"])
    esp.inputs["Transmission Weight"].default_value = o.get("transparencia_espuma", 0.15)
    esp.inputs["Roughness"].default_value = 0.25; esp.inputs["Subsurface Weight"].default_value = 0.6
    esp.inputs["Subsurface Radius"].default_value = (0.003, 0.003, 0.003); esp.inputs["Coat Weight"].default_value = 0.5
    esp.inputs["Coat Roughness"].default_value = 0.05; L.new(bump.outputs["Normal"], esp.inputs["Normal"])
    L.new(bump.outputs["Normal"], esp.inputs["Coat Normal"])
    # BURBUJAS GRANDES sueltas (algunas, no todas: 'burbujas_grandes' de las celdas): cupulas transparentes con
    # pelicula fina iridiscente que asoman sobre la espuma fina
    vg = N.new("ShaderNodeTexVoronoi"); vg.feature = 'F1'; vg.inputs["Scale"].default_value = o.get("escala_burbuja_grande", 75.0)
    vg.inputs["Randomness"].default_value = 1.0; L.new(tc.outputs["Object"], vg.inputs["Vector"])
    azar = N.new("ShaderNodeSeparateColor"); L.new(vg.outputs["Color"], azar.inputs[0])
    elegida = N.new("ShaderNodeMath"); elegida.operation = 'LESS_THAN'; elegida.inputs[1].default_value = o.get("burbujas_grandes", 0.12)
    L.new(azar.outputs[0], elegida.inputs[0])
    radio = N.new("ShaderNodeMapRange"); radio.inputs["To Min"].default_value = 0.18; radio.inputs["To Max"].default_value = 0.42
    L.new(azar.outputs[1], radio.inputs[0])                      # radio de cada burbuja (fraccion de la celda), al azar
    dentro = N.new("ShaderNodeMath"); dentro.operation = 'LESS_THAN'; L.new(vg.outputs["Distance"], dentro.inputs[0]); L.new(radio.outputs[0], dentro.inputs[1])
    gb0 = N.new("ShaderNodeMath"); gb0.operation = 'MULTIPLY'; L.new(elegida.outputs[0], gb0.inputs[0]); L.new(dentro.outputs[0], gb0.inputs[1])
    # solo en el FRENTE de la espuma: la lamina fina que avanza sobre la arena (superficie a pocos mm del suelo)
    pz = N.new("ShaderNodeNewGeometry"); sz = N.new("ShaderNodeSeparateXYZ"); L.new(pz.outputs["Position"], sz.inputs[0])
    fino = N.new("ShaderNodeMapRange"); fino.inputs["From Min"].default_value = o.get("frente_hasta", 0.012)
    fino.inputs["From Max"].default_value = o.get("frente_desde", 0.004); L.new(sz.outputs["Z"], fino.inputs[0])
    gb = N.new("ShaderNodeMath"); gb.operation = 'MULTIPLY'; L.new(gb0.outputs[0], gb.inputs[0]); L.new(fino.outputs[0], gb.inputs[1])
    cup = N.new("ShaderNodeMath"); cup.operation = 'DIVIDE'; L.new(vg.outputs["Distance"], cup.inputs[0]); L.new(radio.outputs[0], cup.inputs[1])
    cup2 = N.new("ShaderNodeMath"); cup2.operation = 'MULTIPLY'; L.new(cup.outputs[0], cup2.inputs[0]); L.new(cup.outputs[0], cup2.inputs[1])
    cup3 = N.new("ShaderNodeMath"); cup3.operation = 'SUBTRACT'; cup3.use_clamp = True; cup3.inputs[0].default_value = 1.0; L.new(cup2.outputs[0], cup3.inputs[1])
    cupula = N.new("ShaderNodeMath"); cupula.operation = 'SQRT'; L.new(cup3.outputs[0], cupula.inputs[0])
    hb = N.new("ShaderNodeMath"); hb.operation = 'MULTIPLY'; L.new(cupula.outputs[0], hb.inputs[0]); L.new(gb.outputs[0], hb.inputs[1])
    bb = N.new("ShaderNodeBump"); bb.inputs["Strength"].default_value = 1.0; bb.inputs["Distance"].default_value = o.get("alto_burbuja_frente", 0.008)
    L.new(hb.outputs[0], bb.inputs["Height"])
    grande = N.new("ShaderNodeBsdfPrincipled"); grande.inputs["Transmission Weight"].default_value = 1.0
    grande.inputs["Roughness"].default_value = 0.0; grande.inputs["IOR"].default_value = 1.1
    grande.inputs["Thin Film Thickness"].default_value = 520.0; grande.inputs["Thin Film IOR"].default_value = 1.33
    L.new(bb.outputs["Normal"], grande.inputs["Normal"])
    # aro blanco brillante en el borde de cada burbuja (como en la foto de referencia)
    aro = N.new("ShaderNodeMapRange"); aro.inputs["From Min"].default_value = 0.6; aro.inputs["From Max"].default_value = 0.95
    aro.inputs["To Max"].default_value = o.get("borde_burbuja", 0.9); L.new(cup.outputs[0], aro.inputs[0])
    blanco = N.new("ShaderNodeBsdfPrincipled"); blanco.inputs["Base Color"].default_value = (1, 1, 1, 1)
    blanco.inputs["Roughness"].default_value = 0.1; blanco.inputs["Emission Color"].default_value = (1, 1, 1, 1)
    blanco.inputs["Emission Strength"].default_value = o.get("brillo_borde", 0.8)
    # sombra interior: un anillo algo oscuro justo dentro del aro (da volumen, como en la foto)
    so = N.new("ShaderNodeMapRange"); so.inputs["From Min"].default_value = 0.45; so.inputs["From Max"].default_value = 0.75
    so.inputs["To Max"].default_value = 0.35; L.new(cup.outputs[0], so.inputs[0])
    gris = N.new("ShaderNodeBsdfPrincipled"); gris.inputs["Base Color"].default_value = (*_lin("#8E9A9C"), 1); gris.inputs["Roughness"].default_value = 0.2
    consombra = N.new("ShaderNodeMixShader"); L.new(so.outputs[0], consombra.inputs["Fac"]); L.new(grande.outputs[0], consombra.inputs[1]); L.new(gris.outputs[0], consombra.inputs[2])
    conaro = N.new("ShaderNodeMixShader"); L.new(aro.outputs[0], conaro.inputs["Fac"]); L.new(consombra.outputs[0], conaro.inputs[1]); L.new(blanco.outputs[0], conaro.inputs[2])
    mxb = N.new("ShaderNodeMixShader"); L.new(gb.outputs[0], mxb.inputs["Fac"]); L.new(esp.outputs[0], mxb.inputs[1]); L.new(conaro.outputs[0], mxb.inputs[2])
    # huecos: ruido grande con umbral (por ellos se ve el agua y la arena) + borde de burbujas sueltas
    ru = N.new("ShaderNodeTexNoise"); ru.inputs["Scale"].default_value = o.get("escala_huecos", 28.0); ru.inputs["Detail"].default_value = 6.0
    ru.inputs["Roughness"].default_value = 0.6; L.new(tc.outputs["Object"], ru.inputs["Vector"])
    hu = N.new("ShaderNodeMapRange"); hu.inputs["From Min"].default_value = o.get("huecos", 0.4); hu.inputs["From Max"].default_value = o.get("huecos", 0.4) + 0.06
    L.new(ru.outputs["Fac"], hu.inputs[0])
    # solo en lo que mira hacia arriba (la cara de la ola que cae y el agua fina que corre por la arena)
    geo = N.new("ShaderNodeNewGeometry"); sep = N.new("ShaderNodeSeparateXYZ"); L.new(geo.outputs["Normal"], sep.inputs[0])
    arriba = N.new("ShaderNodeMapRange"); arriba.inputs["From Min"].default_value = 0.15; arriba.inputs["From Max"].default_value = 0.6
    L.new(sep.outputs["Z"], arriba.inputs[0])
    f0 = N.new("ShaderNodeMath"); f0.operation = 'MULTIPLY'; f0.use_clamp = True; L.new(hu.outputs[0], f0.inputs[0]); L.new(arriba.outputs[0], f0.inputs[1])
    # la espuma solo donde el agua CORRE (atributo 'velocity' de Mantaflow) o en el FRENTE fino; el cuerpo de la ola
    # queda turquesa y transparente (antes cubria todo como una alfombra)
    vel = N.new("ShaderNodeAttribute"); vel.attribute_type = 'GEOMETRY'; vel.attribute_name = "velocity"
    lv = N.new("ShaderNodeVectorMath"); lv.operation = 'LENGTH'; L.new(vel.outputs["Vector"], lv.inputs[0])
    rv = N.new("ShaderNodeMapRange"); rv.inputs["From Min"].default_value = o.get("espuma_desde", 0.25)
    rv.inputs["From Max"].default_value = o.get("espuma_hasta", 0.8); L.new(lv.outputs["Value"], rv.inputs[0])
    pz2 = N.new("ShaderNodeNewGeometry"); sz2 = N.new("ShaderNodeSeparateXYZ"); L.new(pz2.outputs["Position"], sz2.inputs[0])
    fr2 = N.new("ShaderNodeMapRange"); fr2.inputs["From Min"].default_value = o.get("frente_hasta", 0.009) + 0.004
    fr2.inputs["From Max"].default_value = o.get("frente_hasta", 0.009); L.new(sz2.outputs["Z"], fr2.inputs[0])
    donde = N.new("ShaderNodeMath"); donde.operation = 'MAXIMUM'; L.new(rv.outputs[0], donde.inputs[0]); L.new(fr2.outputs[0], donde.inputs[1])
    f = N.new("ShaderNodeMath"); f.operation = 'MULTIPLY'; f.use_clamp = True; L.new(f0.outputs[0], f.inputs[0]); L.new(donde.outputs[0], f.inputs[1])
    return mxb.outputs[0], f.outputs[0]

def material_agua_ola():
    """Agua de la ola: la de la referencia (vidrio con absorcion y dispersion de volumen verde azulado), con el volumen
    mas denso porque la ola mide centimetros (la referencia, metros); si falta, la propia."""
    o = TEMA.get("ola") or {}
    m = material_ref("FF Water (ocean volumetric).001")
    if not m: return material_ola()
    for n in m.node_tree.nodes:
        if n.type in ('VOLUME_ABSORPTION', 'VOLUME_SCATTER') and not n.inputs["Density"].is_linked:
            n.inputs["Density"].default_value *= o.get("densidad_agua", 12.0)
    # encima del agua de la referencia, la capa de espuma jabonosa
    N, L = m.node_tree.nodes, m.node_tree.links
    out = next(n for n in N if n.type == 'OUTPUT_MATERIAL' and n.is_active_output)
    if out.inputs["Surface"].is_linked:
        agua = out.inputs["Surface"].links[0].from_socket
        esp, f = material_espuma_jabonosa(N, L)
        lp = N.new("ShaderNodeLightPath"); no_sombra = N.new("ShaderNodeMath"); no_sombra.operation = 'SUBTRACT'
        no_sombra.inputs[0].default_value = 1.0; L.new(lp.outputs["Is Shadow Ray"], no_sombra.inputs[1])
        fc = N.new("ShaderNodeMath"); fc.operation = 'MULTIPLY'; L.new(f, fc.inputs[0]); L.new(no_sombra.outputs[0], fc.inputs[1])
        mx = N.new("ShaderNodeMixShader"); L.new(fc.outputs[0], mx.inputs["Fac"]); L.new(agua, mx.inputs[1]); L.new(esp, mx.inputs[2])
        L.new(mx.outputs[0], out.inputs["Surface"])
    return m

def _material_bk(cfg, nombre):
    """Primer material del .blend de BlenderKit de cfg (o None si no esta la descarga)."""
    if not cfg: return None
    m = bpy.data.materials.get(nombre)
    if m: return m
    ruta = os.path.join(CP.DESCARGAS, "blenderkit", cfg.get("carpeta", ""))
    bl = [f for f in os.listdir(ruta) if f.endswith(".blend")] if os.path.isdir(ruta) else []
    if not bl: return None
    with bpy.data.libraries.load(os.path.join(ruta, bl[0]), link=False) as (src, dst): dst.materials = src.materials[:1]
    m = dst.materials[0]; m.name = nombre
    return m

def material_gota():
    """Gotas del spray: agua transparente (Water 08 de BlenderKit); antes, blancas translucidas: parecian granizo."""
    return _material_bk((TEMA.get("ola") or {}).get("gota"), "Ola gota agua") or material_ref("FF Spray") or _material_particula("Ola spray", "#FFFFFF", True)

def material_burbuja_borde():
    """Burbuja grande con el borde marcado (aro blanco brillante en el contorno, como en la referencia del usuario)
    sobre el material iridiscente."""
    o = TEMA.get("ola") or {}
    m = bpy.data.materials.get("Ola burbuja borde")
    if m: return m
    m = material_burbuja().copy(); m.name = "Ola burbuja borde"
    N, L = m.node_tree.nodes, m.node_tree.links
    out = next(n for n in N if n.type == 'OUTPUT_MATERIAL' and n.is_active_output)
    if not out.inputs["Surface"].is_linked: return m
    base = out.inputs["Surface"].links[0].from_socket
    lw = N.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.15
    aro = N.new("ShaderNodeMapRange"); aro.inputs["From Min"].default_value = 0.55; aro.inputs["From Max"].default_value = 0.95
    aro.inputs["To Max"].default_value = o.get("borde_burbuja", 0.7); L.new(lw.outputs["Facing"], aro.inputs[0])
    blanco = N.new("ShaderNodeBsdfPrincipled"); blanco.inputs["Base Color"].default_value = (1, 1, 1, 1)
    blanco.inputs["Roughness"].default_value = 0.15; blanco.inputs["Emission Color"].default_value = (1, 1, 1, 1)
    blanco.inputs["Emission Strength"].default_value = o.get("brillo_borde", 0.4)
    mx = N.new("ShaderNodeMixShader"); L.new(aro.outputs[0], mx.inputs["Fac"]); L.new(base, mx.inputs[1]); L.new(blanco.outputs[0], mx.inputs[2])
    L.new(mx.outputs[0], out.inputs["Surface"])
    return m

def material_burbuja():
    """Material de las burbujas de la espuma: el de BlenderKit de TEMA['ola']['burbuja'] (o uno propio con pelicula fina
    iridiscente si falta la descarga)."""
    cfg = (TEMA.get("ola") or {}).get("burbuja") or {}
    m = bpy.data.materials.get("Ola burbuja")
    if m: return m
    ruta = os.path.join(CP.DESCARGAS, "blenderkit", cfg.get("carpeta", ""))
    bl = [f for f in os.listdir(ruta) if f.endswith(".blend")] if os.path.isdir(ruta) else []
    if bl:
        with bpy.data.libraries.load(os.path.join(ruta, bl[0]), link=False) as (src, dst): dst.materials = src.materials[:1]
        m = dst.materials[0]; m.name = "Ola burbuja"; return m
    m = bpy.data.materials.new("Ola burbuja"); N, L = _arbol(m)
    out = N.new("ShaderNodeOutputMaterial"); b = N.new("ShaderNodeBsdfPrincipled")
    b.inputs["Transmission Weight"].default_value = 1.0; b.inputs["Roughness"].default_value = 0.0; b.inputs["IOR"].default_value = 1.05
    b.inputs["Thin Film Thickness"].default_value = 450.0; b.inputs["Thin Film IOR"].default_value = 1.33
    L.new(b.outputs[0], out.inputs["Surface"])
    return m

def _caja_mesh(nombre, x0, x1, y0, y1, z0, z1, col_):
    v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    me = bpy.data.meshes.new(nombre); me.from_pydata(v, [], f); me.update()
    ob = bpy.data.objects.new(nombre, me); col_.objects.link(ob)
    return ob

def ola_mantaflow(col_, efectores, caja, f0, f1, nombre_blend):
    """Dominio de Mantaflow alrededor del bodegon (caja {min, max}), muro de agua detras que sale hacia la camara en f0,
    efectores (las piezas de los productos que tocan el agua + la arena) y particulas de espuma. Devuelve el dominio."""
    o = TEMA.get("ola") or {}
    mn, mx = caja["min"], caja["max"]; cx = (mn[0] + mx[0]) / 2
    hx = max(o.get("medio_ancho", 0.26), (mx[0] - mn[0]) / 2 + 0.14)
    y0, y1 = mn[1] - o.get("delante", 0.2), mx[1] + o.get("detras", 0.34)
    z0, z1 = -0.04, o.get("alto_dominio", 0.17)
    dom = _caja_mesh("Ola dominio", cx - hx, cx + hx, y0, y1, z0, z1, col_)
    mod = dom.modifiers.new("Ola", 'FLUID'); mod.fluid_type = 'DOMAIN'; ds = mod.domain_settings
    ds.domain_type = 'LIQUID'; ds.resolution_max = int(o.get("resolucion", 160))
    ds.use_adaptive_timesteps = True; ds.cfl_condition = 3.0; ds.timesteps_max = 8; ds.timesteps_min = 1
    for lado, v in (("front", False), ("back", True), ("left", False), ("right", False), ("top", False), ("bottom", True)):
        setattr(ds, f"use_collision_border_{lado}", v)
    ds.flip_ratio = 0.97; ds.particle_radius = 1.0
    ds.use_mesh = True; ds.mesh_scale = int(o.get("malla_escala", 2)); ds.mesh_smoothen_pos = 2; ds.mesh_smoothen_neg = 2
    ds.mesh_particle_radius = 1.6; ds.use_speed_vectors = True
    ds.use_spray_particles = True; ds.use_foam_particles = True; ds.use_bubble_particles = True
    ds.sndparticle_potential_min_wavecrest = 2.0; ds.sndparticle_potential_max_wavecrest = 8.0
    ds.sndparticle_potential_min_trappedair = 2.0; ds.sndparticle_potential_max_trappedair = 8.0
    ds.sndparticle_potential_min_energy = 0.5; ds.sndparticle_potential_max_energy = 5.0
    ds.sndparticle_sampling_wavecrest = int(o.get("espuma_cresta", 60)); ds.sndparticle_sampling_trappedair = int(o.get("espuma_aire", 30))
    ds.sndparticle_life_min = 6.0; ds.sndparticle_life_max = 30.0
    ds.cache_type = 'ALL'; ds.cache_directory = f"//blendcache_{nombre_blend}/ola/"
    ds.cache_frame_start = int(f0); ds.cache_frame_end = int(f1)
    dom.data.materials.append(material_agua_ola())
    # ESPUMA DOBLE: nube blanca de puntos diminutos (material de espuma de la referencia) mezclada con burbujas
    # iridiscentes mas grandes (el material que eligio el usuario); spray de gotas finas y burbujas bajo el agua
    import bmesh
    def esfera(nombre, material, escala=1.0, seg=(16, 8)):
        bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=seg[0], v_segments=seg[1], radius=1.0)
        me = bpy.data.meshes.new(nombre); bm.to_mesh(me); bm.free(); me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
        if material: me.materials.append(material)
        ob = bpy.data.objects.new(nombre, me); ob.scale = (escala,) * 3; ob.location = (0, 0, -20); ob.hide_render = True
        return ob
    blanca = material_ref("FF Foam") or _material_particula("Ola espuma", "#FFFFFF")
    pb = next((n for n in blanca.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if pb:     # algo de luz propia: en sombra o a contraluz la espuma seguia blanca y no gris
        pb.inputs["Emission Color"].default_value = (1, 1, 1, 1); pb.inputs["Emission Strength"].default_value = o.get("brillo_espuma", 0.35)
    # la coleccion NO va en la escena (si no, se veria) y sus objetos NO se ocultan en el render: Blender no instancia
    # los objetos ocultos de una coleccion (las particulas de espuma no salian)
    mezcla = bpy.data.collections.new("Ola espuma mezcla"); mezcla.use_fake_user = True
    n_blancas = int(o.get("blancas_por_burbuja", 4))
    for k in range(n_blancas):
        e = esfera(f"Ola espuma {k}", blanca, 1.0, (8, 6)); e.hide_render = False; e.location = (0, 0, 0); mezcla.objects.link(e)
    if o.get("burbujas_en_particulas", False):      # por defecto las burbujas grandes van solo en el frente (shader)
        e = esfera("Ola burbuja grande", material_burbuja_borde(), o.get("escala_burbuja", 3.5), (24, 12)); e.hide_render = False
        e.location = (0, 0, 0); mezcla.objects.link(e)
    for ps in dom.particle_systems:
        st = ps.settings; st.display_method = 'DOT'
        if ps.name == "Foam":
            st.render_type = 'COLLECTION'; st.instance_collection = mezcla; st.use_collection_pick_random = True
            st.particle_size = o.get("tam_espuma", 0.0006); st.size_random = o.get("variacion_burbuja", 0.85)
        elif ps.name == "Spray":
            e = esfera("Ola gota spray", material_gota(), 1.0, (12, 8))
            col_.objects.link(e); st.render_type = 'OBJECT'; st.instance_object = e; st.particle_size = o.get("tam_spray", 0.0005); st.size_random = 0.7
        elif ps.name == "Bubbles":
            e = esfera("Ola burbuja agua", material_ref("FF Bubble") or material_burbuja(), 1.0, (12, 8))
            col_.objects.link(e); st.render_type = 'OBJECT' if o.get("burbujas", True) else 'NONE'; st.instance_object = e
            st.particle_size = o.get("tam_burbuja_agua", 0.0006); st.size_random = 0.8
    liq = next((p for p in dom.particle_systems if p.name == "Liquid"), None)
    if liq: liq.settings.render_type = 'NONE'          # las particulas internas de la simulacion no se ven
    # GENERADOR DE OLAS (como el WaveMaker de la referencia): agua quieta en la zona honda de detras y una pala que la
    # empuja hacia la camara; la ola crece al subir por la pendiente de la arena y rompe contra los productos
    alto = o.get("alto", 0.05); fondo = o.get("fondo_muro", 0.3); fondo_agua = altura_arena(cx, y1 - fondo) - 0.01
    reserva = _caja_mesh("Ola agua quieta", cx - hx + 0.002, cx + hx - 0.002, y1 - fondo, y1 - 0.012, min(z0 + 0.002, fondo_agua), alto, col_)
    fm = reserva.modifiers.new("Ola", 'FLUID'); fm.fluid_type = 'FLOW'; fs = fm.flow_settings
    fs.flow_type = 'LIQUID'; fs.flow_behavior = 'GEOMETRY'; fs.flow_source = 'MESH'
    if o.get("velocidad", 0.0):
        fs.use_initial_velocity = True; fs.velocity_coord = (0.0, -o["velocidad"], 0.0)
    reserva.hide_render = True; reserva.display_type = 'WIRE'
    pala = _caja_mesh("Ola pala", cx - hx - 0.01, cx + hx + 0.01, y1 - 0.011, y1 - 0.001, z0, z1 * 0.8, col_)
    pala.hide_render = True; pala.display_type = 'WIRE'
    import gp_base as GB
    carrera = o.get("carrera", 0.16); dur = max(3, int(o.get("empuje_s", 0.35) * (bpy.context.scene.render.fps or 24)))
    GB.curva(pala, "location", 1, [(f0, 0.0, 'BEZIER'), (f0 + dur, -carrera, 'BEZIER'), (f0 + dur * 3, 0.0, 'BEZIER')])
    pe = pala.modifiers.new("Ola", 'FLUID'); pe.fluid_type = 'EFFECTOR'; pe.effector_settings.effector_type = 'COLLISION'
    pe.effector_settings.subframes = 2
    # efectores: arena (losa con su forma) y las piezas de los productos
    nx, ny = 40, 50; verts = []
    for j in range(ny):
        for i in range(nx):
            x = cx - hx + 2 * hx * i / (nx - 1); y = y0 + (y1 - y0) * j / (ny - 1); verts.append((x, y, altura_arena(x, y)))
    caras = [(j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i) for j in range(ny - 1) for i in range(nx - 1)]
    me = bpy.data.meshes.new("Ola arena"); me.from_pydata(verts, [], caras); me.update()
    suelo = bpy.data.objects.new("Ola arena", me); col_.objects.link(suelo); suelo.hide_render = True; suelo.display_type = 'WIRE'
    so = suelo.modifiers.new("Grosor", 'SOLIDIFY'); so.thickness = 0.05; so.offset = -1
    for ob in [suelo] + list(efectores):
        e = ob.modifiers.new("Ola efector", 'FLUID'); e.fluid_type = 'EFFECTOR'
        e.effector_settings.effector_type = 'COLLISION'; e.effector_settings.subframes = 1
    # el dominio solo se ve mientras dura la ola
    import gp_base as GB
    GB.curva(dom, "hide_render", 0, [(1, 1, 'CONSTANT'), (f0, 0, 'CONSTANT'), (f1 + 1, 1, 'CONSTANT')])
    # mientras dura la ola, el agua quieta baja (queda bajo la arena junto al bodegon): el agua es la de la ola, y el
    # frente fino de espuma y sus burbujas (a 3-6 mm del suelo) no quedan tapados por la lamina de 6 mm
    agua = bpy.data.objects.get("Agua")
    if agua:
        baja = o.get("nivel_agua_ola", 0.002) - TEMA["agua"]["nivel"]       # la lamina queda a 2 mm: arena mojada
        GB.curva(agua, "location", 2, [(1, 0.0, 'CONSTANT'), (f0, baja, 'CONSTANT'), (f1 + 1, 0.0, 'CONSTANT')], reemplazar=False)
    return dom

def tamanos_particulas(dom):
    """Tamanos de la espuma, el spray y las burbujas. Mantaflow impone su propio tamano de particula al hornear y al
    renderizar (particle_size no le hace caso), asi que se escalan los OBJETOS que se instancian: escala = tamano
    deseado / tamano de Mantaflow."""
    o = TEMA.get("ola") or {}
    for ps in dom.particle_systems:
        st = ps.settings; base = max(1e-6, st.particle_size)
        if ps.name == "Foam" and st.instance_collection:
            st.size_random = o.get("variacion_burbuja", 0.85)
            for ob in st.instance_collection.objects:
                t = o.get("tam_burbuja_grande", 0.006) if "burbuja" in ob.name else o.get("tam_espuma", 0.00035)
                ob.scale = (t / base,) * 3
        elif ps.name in ("Spray", "Bubbles") and st.instance_object:
            t = o.get("tam_spray", 0.0005) if ps.name == "Spray" else o.get("tam_burbuja_agua", 0.0006)
            st.instance_object.scale = (t / base,) * 3

def hornear_ola(sc, dom):
    with bpy.context.temp_override(scene=sc, object=dom, active_object=dom, selected_objects=[dom]):
        r = bpy.ops.fluid.bake_all()
    tamanos_particulas(dom)
    return r
