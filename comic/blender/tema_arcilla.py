# Tema ARCILLA del estilo tecnico (TEMA["piezas"] = "arcilla"): todo malla, Cycles, sin Grease Pencil.
# Lo comun a los temas de mallas esta en mallas.py; el tema cobalto (tema_cobalto.py) deriva de este.
import math, os, random
import bpy
import bmesh
from mathutils import Vector, Matrix
import comic_parametros as CP
import tecnico as T
from mallas import *
from mallas import _lineal, _malla
from mallas import _filete
# Referencias en comic/referencias/arcilla y pin_945052303052175320: maquetas de arcilla blanca mate, el color solo en
# los acentos (turquesa el sistema, naranja los datos), cintas transportadoras con fichas brillantes, luz de estudio suave
# y fondo claro. Sin contornos: las formas se leen por la luz, la oclusion y las esquinas redondeadas (Bevel).
CLAROS_ARCILLA = ("blanco", "blanco_hueso", "gris_claro", "azul_claro", "papel", "baldosa", "metal", "azul_base")

# Superficies del diorama (PBR): rugosidad, capa (coat) y su rugosidad, subsurface (peso; escala en m, de maqueta),
# transmision. Primarias: polimero blanco mate, plastico gris satinado, ceramica blanca calida. Secundarias: acrilico
# (translucido esmerilado), vidrio (claro), polimero brillante (acentos de color), goma (bandas).
SUPERFICIES = {
    # UN SOLO material para todo lo opaco (el usuario: "el mismo material y solo cambiarle el color"): plastico mate
    # texturizado. Los demas tipos opacos se tratan como este; solo el acrilico y el vidrio (transparentes) son otros.
    "plastico": dict(rug=0.45, coat=0.12, coat_rug=0.22, sss=0.08, trans=0.0, spec=0.45),
    "polimero": dict(rug=0.52, coat=0.0, coat_rug=0.3, sss=0.12, trans=0.0, spec=0.42),
    "satinado": dict(rug=0.34, coat=0.15, coat_rug=0.25, sss=0.05, trans=0.0, spec=0.5),
    "ceramica": dict(rug=0.3, coat=0.35, coat_rug=0.18, sss=0.1, trans=0.0, spec=0.5),
    "brillante": dict(rug=0.2, coat=0.5, coat_rug=0.08, sss=0.06, trans=0.0, spec=0.55),
    "acrilico": dict(rug=0.2, coat=0.3, coat_rug=0.05, sss=0.0, trans=1.0, spec=0.5),
    "vidrio": dict(rug=0.03, coat=0.0, coat_rug=0.0, sss=0.0, trans=1.0, spec=0.5),
    "goma": dict(rug=0.72, coat=0.0, coat_rug=0.3, sss=0.0, trans=0.0, spec=0.3),
}

def textura_plastico(N, L, b, tx, rug, con_rugosidad=True):
    """Textura descargada de plastico (ambientCG, CC0; tema: 'textura') en un material del diorama: su relieve
    (Displacement por Bump) y su rugosidad; el color sigue siendo el de la paleta. Proyeccion de caja en coordenadas
    de objeto (las piezas no tienen UV). Sin la descarga hecha, no hace nada."""
    carpeta = os.path.join(CP.DESCARGAS, "ambientcg", tx["id"])
    disp = os.path.join(carpeta, f'{tx["id"]}_1K-JPG_Displacement.jpg'); rugo = os.path.join(carpeta, f'{tx["id"]}_1K-JPG_Roughness.jpg')
    if not os.path.exists(disp): return
    tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping"); e = float(tx.get("escala", 3.0))
    mp.inputs["Scale"].default_value = (e, e, e); L.new(tc.outputs["Object"], mp.inputs["Vector"])
    def imagen(ruta):
        im = bpy.data.images.load(ruta, check_existing=True); im.colorspace_settings.name = 'Non-Color'
        n = N.new("ShaderNodeTexImage"); n.image = im; n.projection = 'BOX'; n.projection_blend = 0.3; n.interpolation = 'Cubic'
        L.new(mp.outputs["Vector"], n.inputs["Vector"]); return n
    bump = N.new("ShaderNodeBump"); bump.inputs["Distance"].default_value = tx.get("distancia", 0.002)
    # fuerza = relieve x 'grano' de la escena (propiedad que la animacion baja en los planos de detalle, donde el grano
    # se ve aumentado): atributo de capa de vista, que busca en la capa, la escena y el mundo
    grano = N.new("ShaderNodeAttribute"); grano.attribute_type = 'VIEW_LAYER'; grano.attribute_name = "grano"
    fz = N.new("ShaderNodeMath"); fz.operation = 'MULTIPLY'; fz.inputs[1].default_value = tx.get("relieve", 0.35)
    L.new(grano.outputs["Fac"], fz.inputs[0]); L.new(fz.outputs[0], bump.inputs["Strength"])
    L.new(imagen(disp).outputs["Color"], bump.inputs["Height"]); L.new(bump.outputs["Normal"], b.inputs["Normal"])
    if con_rugosidad and os.path.exists(rugo):
        mr = N.new("ShaderNodeMapRange"); d = tx.get("rug", 0.12)
        mr.inputs["To Min"].default_value = max(0.03, rug - d); mr.inputs["To Max"].default_value = min(1.0, rug + d)
        L.new(imagen(rugo).outputs["Color"], mr.inputs["Value"]); L.new(mr.outputs["Result"], b.inputs["Roughness"])

def material_arcilla(color, acento=None, alfa=1.0, brillo=0.0, vidrio=False, rugosidad=None, tipo=None, liso=False, ao=False, relieve=None,
                     rejilla=None):
    """Material PBR del diorama. relieve: fuerza del grano de la textura (por defecto la del tema; suelo, base y peanas
    la suben, con el grano mas fino, para que se lea en las superficies grandes y claras). tipo: una de SUPERFICIES (por defecto polimero; vidrio=True equivale a 'vidrio').
    Con 'acento', las caras que miran arriba (normal z > 0.6) son polimero brillante de ese color (mas lisas y con capa)
    y los lados conservan el cuerpo con un 8 % del acento. El resalte (propiedad de objeto 'resalte', 0-1, animable)
    enciende un borde turquesa (Fresnel). alfa < 1: rayos X. brillo: emision propia (fichas, filos, LEDs).
    ao: sombra de contacto (True o (distancia, minimo)). rejilla: lineas finas en el plano XY (dict paso, grosor, color).
    Con TEMA["blenderkit"] (tema cobalto), la superficie es el material descargado de BlenderKit (blenderkit_mat.py)."""
    tipo = "vidrio" if vidrio else (tipo or "plastico")
    if tipo in ("polimero", "satinado", "ceramica", "brillante", "goma"): tipo = "plastico"      # un unico plastico
    if ao is True: ao = (0.06, 0.78)
    if T.TEMA.get("foto"):                  # maqueta fotografiada: superficies propias (superficies.py)
        import superficies as SF
        return SF.material(tipo, color, acento, alfa, brillo, rugosidad, ao or None, rejilla, liso, relieve)
    if T.TEMA.get("blenderkit"):
        import blenderkit_mat as BKM
        m = BKM.material(color, tipo, acento=acento, alfa=alfa, brillo=brillo, rugosidad=rugosidad, ao=ao or None,
                         rejilla=rejilla, liso=liso, relieve=relieve)
        if m is not None: return m
    S = SUPERFICIES[tipo]
    rug = S["rug"] if rugosidad is None else rugosidad
    nombre = f"AR {color}" + (f" {acento}" if acento else "") + (f" a{alfa:.2f}" if alfa < 1 else "") + \
             (f" e{brillo:g}" if brillo else "") + ("" if tipo == "plastico" else f" {tipo}") + (" ao" if ao else "") + \
             (f" r{rugosidad:g}" if rugosidad is not None else "") + (" liso" if liso else "") + (f" g{relieve if not isinstance(relieve, dict) else relieve.get('relieve', 1):g}" if relieve else "") + \
             (f" ao{ao[0]:g}-{ao[1]:g}" if ao and ao != (0.06, 0.78) else "") + (f" rej{rejilla['paso']:g}" if rejilla else "")
    m = bpy.data.materials.get(nombre)
    if m: return m
    m = bpy.data.materials.new(nombre); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links
    for n in list(N): N.remove(n)
    out = N.new("ShaderNodeOutputMaterial"); b = N.new("ShaderNodeBsdfPrincipled")
    def pon(nombre_in, valor):
        if nombre_in in b.inputs: b.inputs[nombre_in].default_value = valor
    pon("Roughness", rug); pon("Specular IOR Level", S["spec"]); pon("Coat Weight", S["coat"]); pon("Coat Roughness", S["coat_rug"])
    pon("Subsurface Weight", S["sss"]); pon("Subsurface Scale", 0.004)
    pon("Transmission Weight", S["trans"]); pon("IOR", 1.49 if tipo == "acrilico" else 1.45)
    if S["sss"]: pon("Subsurface Radius", (1.0, 0.8, 0.65))
    if acento:
        geo = N.new("ShaderNodeNewGeometry"); sep = N.new("ShaderNodeSeparateXYZ"); L.new(geo.outputs["Normal"], sep.inputs[0])
        arriba = N.new("ShaderNodeMapRange"); arriba.clamp = True
        arriba.inputs["From Min"].default_value = 0.55; arriba.inputs["From Max"].default_value = 0.75
        L.new(sep.outputs["Z"], arriba.inputs["Value"])
        mix = N.new("ShaderNodeMix"); mix.data_type = 'RGBA'
        mix.inputs["A"].default_value = (*_lineal(color), 1); mix.inputs["B"].default_value = (*_lineal(acento), 1)
        tinte = N.new("ShaderNodeMapRange"); tinte.clamp = True; tinte.inputs["To Min"].default_value = 0.08
        L.new(arriba.outputs["Result"], tinte.inputs["Value"])
        L.new(tinte.outputs["Result"], mix.inputs["Factor"]); L.new(mix.outputs["Result"], b.inputs["Base Color"])
    elif ao:                                # sombra de contacto: el color se oscurece donde algo se apoya (AO de Cycles)
        L.new(oclusion(N, L, _lineal(color), ao[0], ao[1], rejilla), b.inputs["Base Color"])
    elif rejilla:
        L.new(color_rejilla(N, L, _lineal(color), rejilla), b.inputs["Base Color"])
    else:
        b.inputs["Base Color"].default_value = (*_lineal(color), 1)
    if brillo:
        b.inputs["Emission Color"].default_value = (*_lineal(color), 1); b.inputs["Emission Strength"].default_value = brillo
    else:                                   # resalte: borde turquesa por Fresnel, con la propiedad de objeto 'resalte'
        res = N.new("ShaderNodeAttribute"); res.attribute_type = 'OBJECT'; res.attribute_name = "resalte"
        lw = N.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.35
        borde = N.new("ShaderNodeMath"); borde.operation = 'MULTIPLY_ADD'
        L.new(lw.outputs["Facing"], borde.inputs[0]); borde.inputs[1].default_value = 3.0; borde.inputs[2].default_value = 0.25
        fuerza = N.new("ShaderNodeMath"); fuerza.operation = 'MULTIPLY'
        L.new(res.outputs["Fac"], fuerza.inputs[0]); L.new(borde.outputs[0], fuerza.inputs[1])
        b.inputs["Emission Color"].default_value = (*_lineal("turquesa"), 1); L.new(fuerza.outputs[0], b.inputs["Emission Strength"])
    if alfa < 1: b.inputs["Alpha"].default_value = alfa
    tx = T.TEMA.get("textura")
    if tx and not liso and alfa >= 1 and tipo == "plastico":
        textura_plastico(N, L, b, {**tx, "escala": 3.0, "distancia": 0.006, **(relieve if isinstance(relieve, dict) else {"relieve": relieve})} if relieve else tx, rug)
    L.new(b.outputs["BSDF"], out.inputs["Surface"])
    return m

def color_rejilla(N, L, color, rejilla):
    """Color con una rejilla de lineas finas en el plano XY del mundo (suelos de las referencias del tema cobalto):
    rejilla = dict(paso (m), grosor (m), color (de la paleta)). Devuelve la salida de color."""
    tc = N.new("ShaderNodeTexCoord"); sep = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Object"], sep.inputs[0])
    paso, g = rejilla["paso"], rejilla.get("grosor", 0.004)
    lineas = []
    for eje in ("X", "Y"):              # distancia a la linea mas cercana: |fract(u/paso + 0.5) - 0.5| * paso < g/2
        d = N.new("ShaderNodeMath"); d.operation = 'DIVIDE'; d.inputs[1].default_value = paso; L.new(sep.outputs[eje], d.inputs[0])
        a = N.new("ShaderNodeMath"); a.operation = 'ADD'; a.inputs[1].default_value = 0.5; L.new(d.outputs[0], a.inputs[0])
        fr = N.new("ShaderNodeMath"); fr.operation = 'FRACT'; L.new(a.outputs[0], fr.inputs[0])
        s = N.new("ShaderNodeMath"); s.operation = 'SUBTRACT'; s.inputs[1].default_value = 0.5; L.new(fr.outputs[0], s.inputs[0])
        ab = N.new("ShaderNodeMath"); ab.operation = 'ABSOLUTE'; L.new(s.outputs[0], ab.inputs[0])
        lt = N.new("ShaderNodeMath"); lt.operation = 'LESS_THAN'; lt.inputs[1].default_value = g / 2 / paso; L.new(ab.outputs[0], lt.inputs[0])
        lineas.append(lt)
    mx = N.new("ShaderNodeMath"); mx.operation = 'MAXIMUM'; L.new(lineas[0].outputs[0], mx.inputs[0]); L.new(lineas[1].outputs[0], mx.inputs[1])
    fz = N.new("ShaderNodeMath"); fz.operation = 'MULTIPLY'; fz.inputs[1].default_value = rejilla.get("fuerza", 1.0); L.new(mx.outputs[0], fz.inputs[0])
    mix = N.new("ShaderNodeMix"); mix.data_type = 'RGBA'
    mix.inputs["A"].default_value = (*color, 1); mix.inputs["B"].default_value = (*_lineal(rejilla.get("color", "gris_claro")), 1)
    L.new(fz.outputs[0], mix.inputs["Factor"])
    return mix.outputs["Result"]

def oclusion(N, L, color, distancia, minimo, rejilla=None):
    """Color multiplicado por la oclusion ambiental de Cycles (nodo AO): 'minimo' en los rincones, 1 al aire libre.
    Da la sombra de contacto blanda bajo cada pieza sin oscurecer la escena. Devuelve la salida de color.
    'color' puede ser una tupla RGB o una salida de color (rejilla)."""
    ao = N.new("ShaderNodeAmbientOcclusion"); ao.samples = 4 if T.TEMA.get("foto") else 16; ao.inputs["Distance"].default_value = distancia
    rango = N.new("ShaderNodeMapRange"); rango.inputs["To Min"].default_value = minimo
    L.new(ao.outputs["AO"], rango.inputs["Value"])
    mix = N.new("ShaderNodeMix"); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'; mix.inputs["Factor"].default_value = 1.0
    if rejilla: L.new(color_rejilla(N, L, color, rejilla), mix.inputs["A"])
    elif isinstance(color, tuple): mix.inputs["A"].default_value = (*color, 1)
    else: L.new(color, mix.inputs["A"])
    comb = N.new("ShaderNodeCombineColor"); L.new(rango.outputs["Result"], comb.inputs[0]); L.new(rango.outputs["Result"], comb.inputs[1])
    L.new(rango.outputs["Result"], comb.inputs[2]); L.new(comb.outputs[0], mix.inputs["B"])
    return mix.outputs["Result"]

def material_adorno(nombre_gp):
    """Adornos y efectos en el diorama: el MISMO plastico que las piezas, solo cambia el color (sin emision)."""
    m = bpy.data.materials.get("ARm " + nombre_gp)
    if m: return m
    partes = nombre_gp.split(" "); alfa = 1.0
    if nombre_gp.startswith("T tinta"): color = "negro" if nombre_gp == "T tinta" else "gris_oscuro"
    elif partes[1] in ("plano", "trazo"): color = partes[2]; alfa = float(partes[3]) if len(partes) > 3 else 1.0
    else: color = partes[1]
    m = material_arcilla(color, alfa=alfa).copy(); m.name = "ARm " + nombre_gp
    return m

def redondear(ob, ancho=0.006, segmentos=4):
    """Esquinas redondeadas de plastico fabricado (Bevel por angulo, sin solapes, normales endurecidas: caras limpias)."""
    mod = ob.modifiers.new("Redondeo", 'BEVEL'); mod.width = ancho; mod.segments = segmentos
    mod.limit_method = 'ANGLE'; mod.angle_limit = math.radians(40); mod.use_clamp_overlap = True
    try: mod.harden_normals = True
    except (AttributeError, TypeError): pass
    return mod

def _redondear_perfil(pts, r, n=3):
    """Esquinas redondeadas (arco de n tramos y radio r) en un poligono 2D cerrado: perfiles de las cintas."""
    out = []
    for i, p in enumerate(pts):
        a, c = Vector(pts[i - 1]), Vector(pts[(i + 1) % len(pts)]); p = Vector(p)
        u, v = (a - p), (c - p); rr = min(r, u.length / 2.2, v.length / 2.2)
        if rr < 1e-5: out.append((p.x, p.y)); continue
        p0, p1 = p + u.normalized() * rr, p + v.normalized() * rr
        for k in range(n + 1):                          # Bezier cuadratica con control en la esquina
            t = k / n; q = p0 * (1 - t) ** 2 + p * 2 * t * (1 - t) + p1 * t * t; out.append((q.x, q.y))
    return out

def _remuestrear(pts, paso=0.01):
    """Puntos a distancias iguales por el poligono: las UV de una curva avanzan por punto, asi siguen la longitud."""
    out = [pts[0]]; resto = 0.0
    for a, b in zip(pts, pts[1:]):
        d = (b - a).length; t = paso - resto
        while t <= d:
            out.append(a.lerp(b, t / d)); t += paso
        resto = d - (t - paso)
    if (out[-1] - pts[-1]).length > 1e-6: out.append(pts[-1])
    return out

def _perfil(nombre, pts, col_):
    """Curva 2D cerrada para biselar por objeto: X es el lateral de la cinta e Y la altura (twist Z_UP)."""
    ob = bpy.data.objects.get(nombre)
    if ob: return ob
    cu = bpy.data.curves.new(nombre, 'CURVE'); cu.dimensions = '2D'; cu.fill_mode = 'NONE'
    sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
    for i, (x, y) in enumerate(pts): sp.points[i].co = (x, y, 0, 1)
    sp.use_cyclic_u = True
    ob = bpy.data.objects.new(nombre, cu); col_.objects.link(ob)       # sin bisel ni relleno: no se renderiza
    return ob

def material_banda(nombre, largo, paso=0.035, velocidad=0.22):
    """Banda de la cinta: grafito con lamas claras que avanzan del origen al destino (driver sobre el fotograma)."""
    m = bpy.data.materials.new(nombre); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links
    for n in list(N): N.remove(n)
    out = N.new("ShaderNodeOutputMaterial"); b = N.new("ShaderNodeBsdfPrincipled"); b.inputs["Roughness"].default_value = 0.62
    if "Specular IOR Level" in b.inputs: b.inputs["Specular IOR Level"].default_value = 0.3
    uv = N.new("ShaderNodeUVMap"); sep = N.new("ShaderNodeSeparateXYZ"); L.new(uv.outputs["UV"], sep.inputs[0])
    esc = N.new("ShaderNodeMath"); esc.operation = 'MULTIPLY'; esc.inputs[1].default_value = largo / paso
    L.new(sep.outputs["X"], esc.inputs[0])
    avance = N.new("ShaderNodeValue"); avance.name = "Avance"
    d = avance.outputs[0].driver_add("default_value").driver; d.type = 'SCRIPTED'
    d.expression = f"frame*{velocidad / paso / 24.0:.5f}"
    resta = N.new("ShaderNodeMath"); resta.operation = 'SUBTRACT'
    L.new(esc.outputs[0], resta.inputs[0]); L.new(avance.outputs[0], resta.inputs[1])
    fr = N.new("ShaderNodeMath"); fr.operation = 'FRACT'; L.new(resta.outputs[0], fr.inputs[0])
    lama = N.new("ShaderNodeMath"); lama.operation = 'LESS_THAN'; lama.inputs[1].default_value = 0.16
    L.new(fr.outputs[0], lama.inputs[0])
    mix = N.new("ShaderNodeMix"); mix.data_type = 'RGBA'
    mix.inputs["A"].default_value = (*_lineal("gris_oscuro"), 1); mix.inputs["B"].default_value = (*_lineal("gris"), 1)
    L.new(lama.outputs[0], mix.inputs["Factor"]); L.new(mix.outputs["Result"], b.inputs["Base Color"])
    L.new(b.outputs["BSDF"], out.inputs["Surface"])
    return m

def cinta(nombre, camino, col_, rx=False):
    """Cinta transportadora por el camino (eje a la altura del tema): canal en U de arcilla gris claro, banda grafito con
    lamas que avanzan dentro del canal y patas hasta el suelo. Devuelve el canal (curva: la animacion la revela con
    bevel_factor_end); la banda (curva) y las patas (malla) son sus hijas."""
    c = T.TEMA.get("cinta") or dict(z=0.085, ancho=0.105, alto=0.03)
    W, H = c["ancho"], c["alto"]; t = 0.011; suelo_c = 0.011
    pts = _remuestrear(T.suave3([Vector(v) for v in camino]), 0.01)
    largo = sum((b - a).length for a, b in zip(pts, pts[1:]))
    col_p = bpy.data.collections.get("Perfiles") or bpy.data.collections.new("Perfiles")
    if col_p.name not in [ch.name for ch in bpy.context.scene.collection.children]: bpy.context.scene.collection.children.link(col_p)
    canal = _perfil("Perfil cinta canal", _redondear_perfil([(-W / 2, -H / 2), (W / 2, -H / 2), (W / 2, H / 2), (W / 2 - t, H / 2),
                                           (W / 2 - t, -H / 2 + suelo_c), (-W / 2 + t, -H / 2 + suelo_c), (-W / 2 + t, H / 2),
                                           (-W / 2, H / 2)], 0.0035), col_p)
    banda = _perfil("Perfil cinta banda", [(-W / 2 + t + 0.002, -H / 2 + suelo_c), (W / 2 - t - 0.002, -H / 2 + suelo_c),
                                           (W / 2 - t - 0.002, -H / 2 + suelo_c + 0.006), (-W / 2 + t + 0.002, -H / 2 + suelo_c + 0.006)], col_p)
    def curva(nom, perfil, material):
        cu = bpy.data.curves.new(nom, 'CURVE'); cu.dimensions = '3D'; cu.bevel_mode = 'OBJECT'; cu.bevel_object = perfil
        cu.twist_mode = 'Z_UP'; cu.use_fill_caps = True; cu.bevel_factor_mapping_end = 'SPLINE'
        sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
        for i, p in enumerate(pts): sp.points[i].co = (p.x, p.y, p.z, 1)
        ob = bpy.data.objects.new(nom, cu); col_.objects.link(ob); cu.materials.append(material)
        return ob
    if rx:
        return curva(nombre, canal, material_arcilla("gris_claro", alfa=0.25))
    # canal de acrilico turquesa translucido (la banda se ve a traves), como los tubos de la referencia 1
    ob = curva(nombre, canal, material_arcilla(T.TEMA.get("manguera") or "turquesa", tipo="acrilico", rugosidad=0.16))
    hijo(curva(nombre + "_banda", banda, material_banda(f"AR banda {nombre}", largo)), ob)
    # patas cada ~0.24 m (no en los extremos, que entran en las peanas), con un pie redondo
    bm = bmesh.new(); z0 = pts[0].z - H / 2; acu = 0.0; prox = 0.12
    for a, b in zip(pts, pts[1:]):
        d = (b - a).length
        while prox <= acu + d and prox < largo - 0.1:
            q = a.lerp(b, (prox - acu) / max(d, 1e-6))
            bmesh.ops.create_cone(bm, cap_ends=True, segments=12, radius1=0.008, radius2=0.008, depth=z0,
                                  matrix=Matrix.Translation((q.x, q.y, z0 / 2)))
            bmesh.ops.create_cone(bm, cap_ends=True, segments=16, radius1=0.022, radius2=0.018, depth=0.006,
                                  matrix=Matrix.Translation((q.x, q.y, 0.003)))
            prox += 0.24
        acu += d
    if bm.verts:
        me = bpy.data.meshes.new(nombre + "_patas"); bm.to_mesh(me)
        for pl in me.polygons: pl.use_smooth = True
        me.materials.append(material_arcilla("gris_claro"))
        patas = bpy.data.objects.new(nombre + "_patas", me); col_.objects.link(patas); hijo(patas, ob)
    bm.free()
    return ob

def pieza(p, col_, params, rx=False, col_neon=None):
    """Pieza del tema arcilla: malla con esquinas redondeadas; el color de la pieza va en la cara de arriba (las piezas
    pequenas y las de color claro, enteras). Las mangueras son cintas transportadoras; las peanas, losas blancas con un
    filo turquesa."""
    M = T.matriz_pieza(p); f = p["forma"]; c = p["color"]
    trans = p["material"] in ("transparente", "liquido")
    nombre = p["id"] + ("_rx" if rx else "")
    if f == "manguera":
        return cinta(nombre, p["camino"], col_neon or col_, rx=rx)
    if p.get("_componente") and not rx:                  # componente detallado: ocupa la caja de la pieza
        import componentes as CO
        return CO.construir(p, p["_componente"], nombre, col_, p.get("_adornos") or ())
    if f == "biohazard": return biohazard_pieza(p, nombre, col_, params)
    me = _malla(nombre, caras_pieza(p, M), suave_grados=85.0 if f == "cerebro" else 35.0)
    tam = max((p.get(k) or 0) for k in ("ancho", "fondo", "alto", "radio"))
    if rx: mat_ = material_arcilla(c if c not in CLAROS_ARCILLA else "cian", alfa=0.22, tipo="acrilico")
    elif trans: mat_ = material_arcilla(c if c not in CLAROS_ARCILLA else "cian", tipo="acrilico" if p["material"] == "transparente" else "vidrio")
    elif f == "peana": mat_ = material_arcilla("blanco_hueso", ao=True, liso=not T.TEMA.get("normal"))                       # sombra de contacto
    elif c in CLAROS_ARCILLA or tam < 0.13 or f in T.TEMA.get("enteras", ()): mat_ = material_arcilla(c)   # entero de su color
    else: mat_ = material_arcilla("blanco", acento=c)
    me.materials.append(mat_)
    ob = bpy.data.objects.new(nombre, me); col_.objects.link(ob)
    if not rx and not trans and f not in ("cerebro", "malla"): redondear(ob, 0.012 if f == "peana" else 0.006)
    if f == "peana" and not rx:                          # filo de acrilico por encima del canto (como la referencia 1)
        aro_peana(p, M, 0.985, 0.001, 0.0042, material_arcilla(T.TEMA.get("filo", "cian"), tipo="acrilico", brillo=0.1), col_neon or col_, ob)
    return ob

def fichas_flujo(tipo):
    """Fichas de un flujo por una cinta: (desplazamiento desde el eje, clave de la ficha j). Cubos que brillan encima
    de la banda: naranja los datos, turquesa las respuestas (flujo_vuelta)."""
    ci = T.TEMA.get("cinta") or dict(alto=0.03); lado = 0.042
    col_f = "turquesa" if tipo == "flujo_vuelta" else "naranja"
    return Vector((0, 0, -ci["alto"] / 2 + 0.017 + lado / 2 + 0.001)), (lambda j: ("cubo", col_f, lado))

def ficha(clave):
    """Malla de una ficha del flujo en la cinta: clave = ("cubo", color, lado)."""
    return ficha_cubo(clave[2], clave[1])

def chispa_manguera(nombre, col_):
    """Chispa de la punta de una cinta que se esta dibujando."""
    return chispa(nombre, 0.022, col_, color=T.TEMA.get("chispa", "turquesa"), fuerza=12.0)

def ficha_cubo(lado, color):
    """Ficha del flujo en una cinta: cubo redondeado que brilla (naranja los datos, turquesa las respuestas)."""
    nombre = f"AR ficha {color} {lado:.3f}"
    me = bpy.data.meshes.get(nombre)
    if me: return me
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=lado)
    bmesh.ops.bevel(bm, geom=list(bm.edges) + list(bm.verts), offset=lado * 0.18, segments=3, affect='EDGES')
    me = bpy.data.meshes.new(nombre); bm.to_mesh(me); bm.free()
    for pl in me.polygons: pl.use_smooth = True
    me.materials.append(material_arcilla(color, brillo=2.2, tipo="acrilico", rugosidad=0.12))
    return me

def rotulo(nombre, texto, pos, altura, col_, color="gris", rot_z=0.0):
    """Rotulo numerado ('01.') tumbado sobre una peana, como malla (texto convertido): sin Grease Pencil."""
    fnt = bpy.data.fonts.get("AR rotulos")
    if fnt is None:
        ruta = CP.FUENTE_TECNICA if os.path.exists(CP.FUENTE_TECNICA) else CP.FUENTE_TITULOS
        fnt = bpy.data.fonts.load(ruta); fnt.name = "AR rotulos"
    cu = bpy.data.curves.new(nombre, 'FONT'); cu.body = texto; cu.font = fnt; cu.size = altura
    cu.extrude = 0.0012; cu.align_x = 'LEFT'; cu.align_y = 'BOTTOM'
    tmp = bpy.data.objects.new(nombre + "_tmp", cu); col_.objects.link(tmp)
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(tmp.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(tmp); bpy.data.curves.remove(cu)
    me.materials.clear(); me.materials.append(material_arcilla(color))
    ob = bpy.data.objects.new(nombre, me); col_.objects.link(ob)
    ob.location = pos; ob.rotation_euler = (0, 0, rot_z)
    return ob

def tarjeta(nombre, tipo, centro, vista, ancho, col_):
    """Tarjeta de interfaz flotante (referencias 1 y 3), toda malla y de cara a la camara: 'mensaje' (naranja con un
    circulo y dos lineas blancas), 'grafica' (blanca con tres barras turquesa) o 'estado' (turquesa con un circulo y una
    linea). Devuelve el objeto (centrado en 'centro')."""
    n = Vector((vista.x, vista.y, 0)).normalized(); r = (-vista).cross(Vector((0, 0, 1))).normalized(); up = Vector((0, 0, 1))
    w, h, e = ancho, ancho * 0.62, ancho * 0.09
    bm = bmesh.new(); mats = []
    def caja(cx, cy, bw, bh, prof, dz, mat):
        if mat not in mats: mats.append(mat)
        res = bmesh.ops.create_cube(bm, size=1.0)
        for v in res["verts"]:
            v.co = (centro + r * (cx + v.co.x * bw) + up * (cy + v.co.z * bh) + n * (dz + v.co.y * prof))
        for fc in {fc for v in res["verts"] for fc in v.link_faces}: fc.material_index = mats.index(mat)
    fondo = {"mensaje": "naranja", "grafica": "blanco", "estado": "turquesa"}[tipo]
    tinta = "blanco" if tipo != "grafica" else "turquesa"
    caja(0, 0, w, h, e, 0, fondo)
    if tipo == "grafica":
        for i, hb in enumerate((0.35, 0.6, 0.85)):
            bh = h * 0.6 * hb; caja(-w * 0.25 + i * w * 0.25, -h * 0.3 + bh / 2, w * 0.16, bh, e * 0.5, e * 0.6, tinta)
        caja(0, -h * 0.32, w * 0.8, h * 0.03, e * 0.5, e * 0.6, "gris")
    else:
        caja(-w * 0.3, 0, h * 0.42, h * 0.42, e * 0.5, e * 0.6, tinta)
        for j, lw in enumerate((0.42, 0.3) if tipo == "mensaje" else (0.42,)):
            caja(w * 0.12 - (0.42 - lw) * w / 2, (h * 0.12 if tipo == "mensaje" else 0) - j * h * 0.24, w * lw, h * 0.1, e * 0.5, e * 0.6, tinta)
    me = bpy.data.meshes.new(nombre); bm.to_mesh(me); bm.free()
    for k, mat in enumerate(mats):                    # el panel (el primero) es acrilico esmerilado; el contenido, polimero
        me.materials.append(material_arcilla(mat, tipo="acrilico", rugosidad=0.35) if k == 0 else material_arcilla(mat))
    ob = bpy.data.objects.new(nombre, me); col_.objects.link(ob)
    redondear(ob, min(0.006, e * 0.45), 2)
    ob["comic_tarjeta"] = 1
    ob.visible_shadow = False             # flota: su sombra en la plataforma se leia como una mancha
    return ob

PLATAFORMA = dict(margen=0.3, radio=0.2, alto=0.07, bisel=0.016)   # m: la base gris del diorama bajo el workflow

def _material_ao(nombre, color, tipo, distancia, minimo, liso=False, relieve=1.6):
    """Copia de un material del diorama con la oclusion ambiental en el color (sombra de contacto)."""
    if T.TEMA.get("blenderkit") or T.TEMA.get("foto"):      # el material ya lleva la oclusion por dentro
        m = material_arcilla(color, tipo=tipo, liso=liso, relieve=relieve, ao=(distancia, minimo)).copy(); m.name = nombre
        return m
    m = material_arcilla(color, tipo=tipo, liso=liso, relieve=relieve).copy(); m.name = nombre
    N = m.node_tree.nodes; b = N["Principled BSDF"]
    if "Subsurface Weight" in b.inputs: b.inputs["Subsurface Weight"].default_value = 0.0
    m.node_tree.links.new(oclusion(N, m.node_tree.links, _lineal(color), distancia, minimo), b.inputs["Base Color"])
    return m

def plataforma(col_, caja):
    """Base del diorama: losa gris claro neutro con las esquinas y el canto redondeados, con la cara de arriba en z=0
    (las piezas no se mueven) y el canto hacia abajo hasta el suelo blanco. Cubre el workflow con un margen."""
    x0, y0, x1, y1 = caja; m_, R, h = PLATAFORMA["margen"], PLATAFORMA["radio"], PLATAFORMA["alto"]
    x0, y0, x1, y1 = x0 - m_, y0 - m_, x1 + m_, y1 + m_
    perfil = []
    for cx, cy, a0 in ((x1 - R, y0 + R, -90), (x1 - R, y1 - R, 0), (x0 + R, y1 - R, 90), (x0 + R, y0 + R, 180)):
        for k in range(9):
            a = math.radians(a0 + 90 * k / 8); perfil.append((cx + R * math.cos(a), cy + R * math.sin(a)))
    bm = bmesh.new()
    arriba = bm.faces.new([bm.verts.new((x, y, 0.0)) for x, y in perfil])
    r = bmesh.ops.extrude_face_region(bm, geom=[arriba])
    bmesh.ops.translate(bm, verts=[v for v in r["geom"] if isinstance(v, bmesh.types.BMVert)], vec=(0, 0, -h))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("Plataforma"); bm.to_mesh(me); bm.free()
    tx_plat = T.TEMA.get("textura_plataforma", dict(id="Plastic013A", relieve=0.25, escala=4.0, distancia=0.001, rug=0.05))
    me.materials.append(_material_ao("AR plataforma", "plataforma", "satinado", 0.08, 0.55, relieve=tx_plat))
    ob = bpy.data.objects.new("Plataforma", me); col_.objects.link(ob)
    redondear(ob, PLATAFORMA["bisel"], 5)
    return ob

def suelo_claro(col_, centro, tam, caja=None):
    """Suelo de estudio blanco puro (sin tinte), con oclusion para la sombra de contacto. Con 'caja' (x0, y0, x1, y1 del
    workflow) pone debajo la plataforma gris del diorama y baja el suelo a la base de su canto."""
    W = max(14.0, tam * 4); z = -PLATAFORMA["alto"] if caja else 0.0
    bm = bmesh.new()
    vs = [bm.verts.new((centro.x + x, centro.y + y, z)) for x, y in ((-W, -W), (W, -W), (W, W), (-W, W))]
    bm.faces.new(vs); me = bpy.data.meshes.new("Suelo"); bm.to_mesh(me); bm.free()
    me.materials.append(_material_ao("AR suelo", "suelo_estudio", "polimero", 0.25, 0.5,
                                     relieve=dict(relieve=0.6, escala=7.0, distancia=0.003)))   # mesa blanca mate, grano muy fino)
    ob = bpy.data.objects.new("Suelo", me); col_.objects.link(ob)
    if caja: plataforma(col_, caja)
    return ob

def luces_estudio(centro, tam, col_, sol_dir=None, sombras=None):
    """Estudio para que la sombra se vea desde la camara: la principal va DETRAS a la derecha (enfrente de la camara,
    girada hacia la derecha del cuadro) a ~68 grados (sombras cortas), de tamano medio (sombra suave pero con la forma reconocible), asi
    la sombra de cada pieza viene hacia el espectador en diagonal. Un relleno grande y suave desde el lado de la camara
    aclara las caras que la miran (mas oscuras que las de arriba: volumen) y una cenital tenue levanta el conjunto."""
    k = max(1.0, tam / 3.0)
    vista = T.dir_camara({})
    cam = Vector((vista.x, vista.y, 0)).normalized()                  # hacia la camara, en el suelo
    dere = (-vista).cross(Vector((0, 0, 1))); dere = Vector((dere.x, dere.y, 0)).normalized()
    def area(nombre, color, energia, direccion, elev, dist, tamano):
        d = bpy.data.lights.new(nombre, 'AREA'); d.color = color; d.energy = energia * k * k; d.size = tamano * k
        ob = bpy.data.objects.new(nombre, d); col_.objects.link(ob)
        e = math.radians(elev); ob.location = centro + (direccion.normalized() * math.cos(e) + Vector((0, 0, math.sin(e)))) * dist * k
        ob.rotation_euler = (centro - ob.location).to_track_quat('-Z', 'Y').to_euler()
        return ob
    W_ = dict(principal=1700, relleno=240, cenital=100, contra=520, frontal=260, tam_principal=2.2, **{}) | (T.TEMA.get("estudio") or {})
    pr = area("Luz principal", (1.0, 0.95, 0.88), W_["principal"], -cam + dere * 0.55, 68, 7.4, W_["tam_principal"])     # alta: sombras cortas y suaves; calida
    estudio = [pr, area("Relleno", (0.88, 0.94, 1.0), W_["relleno"], cam, 28, 7.0, 6.0),                        # frio: sombras azuladas, mas volumen
               area("Cenital", (1.0, 1.0, 1.0), W_["cenital"], Vector((0.001, 0, 0)), 89, 7.0, 9.0),
               area("Contra", (0.85, 0.93, 1.0), W_["contra"], -cam - dere * 0.9, 32, 7.2, 2.2)]            # rasante detras-izquierda: filo de luz en los cantos
    # SOL por la ventana: detras a la derecha y bajo (sombras largas hacia el espectador), casi duro
    # (sol_dir: direccion horizontal hacia el sol, si el tema la cambia; sombras: funcion que pone lo que da sombra
    # con el sol, por defecto sombras_plantas; devuelve los objetos, que no dan sombra con las luces de estudio)
    sol_ = dict(SOL, **(T.TEMA.get("sol") or {}))
    e = math.radians(sol_["elevacion"])
    hz = (sol_dir if sol_dir is not None else (-cam + dere * 0.9)).normalized()
    hacia = hz * math.cos(e) + Vector((0, 0, math.sin(e)))            # del centro hacia el sol
    def sol(nombre):
        d = bpy.data.lights.new(nombre, 'SUN'); d.color = (1.0, 0.94, 0.85); d.energy = sol_["fuerza"]; d.angle = math.radians(sol_["angulo"])
        ob = bpy.data.objects.new(nombre, d); col_.objects.link(ob)
        ob.location = centro + hacia * 9 * k; ob.rotation_euler = (-hacia).to_track_quat('-Z', 'Y').to_euler()
        return ob
    # frontal sin sombra, desde la camara y baja: aclara un poco la sombra que las piezas echan hacia el espectador
    fr = area("Frontal", (1.0, 0.98, 0.95), W_["frontal"], cam, 14, 7.0, 4.0); fr.data.use_shadow = False
    if sombras is None and T.TEMA.get("sombras_plantas", True): sombras = sombras_plantas
    hojas = sombras(centro, tam, col_, hacia) if sombras else []
    piso = bpy.data.objects.get("Suelo")
    # superficies del cuarto (paredes del tema cobalto): se tratan como el piso (sol de ventana, cielo, sin estudio)
    cuarto = [piso] + [o for o in (bpy.data.objects.get("Paredes"),) if o] if piso else []
    if piso:
        # light linking de Cycles: el SOL (con la sombra de la planta) solo ilumina el PISO; la plataforma y lo que
        # lleva encima conservan la luz de estudio. La principal de estudio no da al piso (lo quemaria junto al sol)
        def grupo(nombre, obs, estado):
            c = bpy.data.collections.new(nombre)
            for o in obs: c.objects.link(o)
            for co in c.collection_objects: co.light_linking.link_state = estado
            return c
        sol("Sol piso").light_linking.receiver_collection = grupo("Sol piso: piso", cuarto, 'INCLUDE')
        # las luces de estudio (las de la plataforma) no dan al piso: no aclaran ni deforman la sombra de las hojas.
        # El piso lleva, ademas del sol, un 'cielo' cenital sin sombra y uniforme que deja la sombra gris, no negra
        sin_piso = grupo("Estudio: sin piso", cuarto, 'EXCLUDE')
        for o in estudio + [fr]: o.light_linking.receiver_collection = sin_piso
        d = bpy.data.lights.new("Cielo piso", 'SUN'); d.color = (0.9, 0.95, 1.0); d.energy = sol_["cielo"]; d.use_shadow = False
        ci = bpy.data.objects.new("Cielo piso", d); col_.objects.link(ci); ci.location = centro + Vector((0, 0, 9 * k))
        ci.light_linking.receiver_collection = grupo("Cielo piso: piso", cuarto, 'INCLUDE')
        if len(cuarto) > 1 and sol_.get("pared"):  # las paredes son verticales: el cielo cenital no les da; un relleno
            d = bpy.data.lights.new("Cielo paredes", 'SUN'); d.color = (0.92, 0.95, 1.0); d.energy = sol_["pared"]; d.use_shadow = False
            cp = bpy.data.objects.new("Cielo paredes", d); col_.objects.link(cp); cp.location = centro + hz * 9 * k
            cp.rotation_euler = (-(cam * 0.7 + Vector((0, 0, 0.7)))).to_track_quat('-Z', 'Y').to_euler()
            cp.light_linking.receiver_collection = grupo("Cielo paredes: paredes", cuarto[1:], 'INCLUDE')
        if hojas:                                   # las hojas solo dan sombra con el sol, no con las luces de estudio
            sin = grupo("Estudio: sin hojas", hojas, 'EXCLUDE')
            for o in estudio: o.light_linking.blocker_collection = sin

SOL = dict(fuerza=5.6, angulo=0.9, elevacion=38, cielo=3.2)       # W/m2, diametro angular (grados: blandura de la sombra) y altura

def sombras_plantas(centro, tam, col_, hacia, plantas=10, lejanas=14, semilla=7):
    """Sombras de una planta que esta FUERA de la ventana, proyectadas por el sol en el piso, alrededor de la plataforma (nunca sobre ella):
    ramas con pocas hojas grandes y anchas, lejos, en la direccion del sol; la camara no las ve (solo dan sombra). El
    borde sale algo blando por el tamano del sol y la distancia. Se mecen despacio (drivers con 'frame': no dependen de
    la duracion del video)."""
    import random
    rnd = random.Random(semilla); k = max(1.0, tam / 3.0)
    m = material_hoja(); obs = []
    z0 = -PLATAFORMA["alto"]; libre = tam * 0.5 + PLATAFORMA["margen"] + T.TEMA.get("margen_plantas", 0.5)      # lado de la plataforma + margen extra
    for ip in range(plantas + lejanas):
        # nada cruza la base. Frondas horizontales a la altura H: su sombra en el piso es su misma forma, desplazada
        # Cada planta es la COPA de un arbol lejano: frondas en todas direcciones, a distinta altura (cuanto mas
        # lejos, mas blanda la sombra), que llega hasta el borde de la plataforma (el sol solo da al piso: la sombra
        # nunca se pinta sobre la base, pasa por debajo) para que se vea tambien en los planos cerrados
        if ip < plantas:                  # anillo junto a la plataforma: copas ralas, con claros de sol
            a = 2 * math.pi * (ip + rnd.uniform(-0.3, 0.3)) / plantas + 0.6; copa = k * rnd.uniform(1.4, 2.2)
            Rc = libre + copa * rnd.uniform(0.45, 0.95); nf = rnd.randint(5, 7)
        else:                             # segundo anillo, lejos: copas mayores y mas frondosas que llenan el piso
            a = 2 * math.pi * (ip + rnd.uniform(-0.3, 0.3)) / lejanas; copa = k * rnd.uniform(2.2, 3.4)
            Rc = libre + k * rnd.uniform(3.2, 6.5); nf = rnd.randint(8, 11)
        a_f = rnd.uniform(0, 6.28)
        pie = Vector((centro.x + math.cos(a) * Rc, centro.y + math.sin(a) * Rc, z0))
        for i in range(nf):
            H = k * rnd.uniform(2.0, 4.2)
            largo = copa * rnd.uniform(0.5, 1.0)
            ob = rama_hojas(rnd, largo, k, m, f"Sombra planta {ip + 1}.{i + 1}", col_)
            giro = a_f + 2 * math.pi * (i + rnd.uniform(-0.3, 0.3)) / nf       # copa: en todas direcciones
            ob.location = pie + hacia * (H / hacia.z); mecer(ob, rnd, giro)
            obs.append(ob)
    return obs

def material_hoja():
    """Material de las hojas que solo dan sombra: transparente oscuro (casi opaco)."""
    m = bpy.data.materials.get("AR sombra planta")
    if not m:
        m = bpy.data.materials.new("AR sombra planta"); m.use_nodes = True; N = m.node_tree.nodes
        for nd in list(N): N.remove(nd)
        out = N.new("ShaderNodeOutputMaterial"); tr = N.new("ShaderNodeBsdfTransparent")
        tr.inputs["Color"].default_value = (0.15, 0.17, 0.15, 1)          # hoja: casi opaca
        m.node_tree.links.new(tr.outputs[0], out.inputs["Surface"])
    return m

def rama_hojas(rnd, largo, k, m, nombre, col_):
    """Rama horizontal (en el plano XY local, de x=0 a x=largo) con pocas hojas GRANDES y anchas (tipo ficus), alternas,
    y una en la punta. Solo da sombra: la camara y los rebotes no la ven."""
    bm = bmesh.new(); nh = rnd.randint(2, 4)
    for j in range(nh + 1):
        t = (j + 0.8) / (nh + 0.8); x = largo * t * 0.7; lf = largo * rnd.uniform(0.42, 0.58) * (1 - 0.2 * t); an = lf * 0.3
        sg = 0 if j == nh else (1 if j % 2 else -1)
        ang = math.radians(rnd.uniform(40, 70)) * sg; c, s_ = math.cos(ang), math.sin(ang); pe = lf * 0.12   # peciolo
        pts = [(pe + lf * (0.5 - 0.5 * math.cos(q)), an * math.sin(q) * (1.0 - 0.25 * math.cos(q))) for q in
               [2 * math.pi * n_ / 10 for n_ in range(10)]]
        bm.faces.new([bm.verts.new((x + q * c - v * s_, q * s_ + v * c, 0)) for q, v in pts])
    g = 0.018 * k
    bm.faces.new([bm.verts.new(q) for q in ((0, -g, 0), (largo, -g, 0), (largo, g, 0), (0, g, 0))])
    me = bpy.data.meshes.new("Sombra planta"); bm.to_mesh(me); bm.free(); me.materials.append(m)
    ob = bpy.data.objects.new(nombre, me); col_.objects.link(ob)
    ob.visible_camera = ob.visible_diffuse = ob.visible_glossy = ob.visible_transmission = False
    return ob

def mecer(ob, rnd, giro):
    """Vaiven lento y desfasado (drivers con 'frame': no dependen de la duracion del video) alrededor del giro 'giro'."""
    ob.rotation_euler = (0, 0, giro)
    for eje, b0, amp in ((2, giro, 0.05), (0, 0.0, 0.06), (1, 0.0, 0.04)):
        dr = ob.driver_add("rotation_euler", eje).driver; fase = rnd.uniform(0, 6.28); per = rnd.uniform(30, 50)
        dr.expression = f"{b0:.4f}+{amp:.3f}*sin(frame/{per:.1f}+{fase:.2f})+{amp * 0.4:.3f}*sin(frame/{per * 0.37:.1f}+{fase * 2:.2f})"

def render(sc, params):
    """Cycles en la GPU: iluminacion global con rebotes suficientes para el acrilico y la sombra de contacto, 96 muestras
    adaptativas con denoise, filtro de 1,5 px; 'Khronos PBR Neutral' (la transformada de visualizacion de producto:
    conserva los colores base y no quema los blancos; con AgX los acentos de las caras iluminadas salian en pastel);
    mundo claro uniforme; bloom solo para lo que emite (fichas, chispa)."""
    import gp_base as GB
    sc.render.engine = 'CYCLES'; GB.gpu_cycles(sc)
    cy = sc.cycles; cy.samples = 96; cy.adaptive_threshold = 0.02; cy.use_denoising = True; cy.use_adaptive_sampling = True
    if T.TEMA.get("foto"):       # medido a 1080x1920 (RTX 4060): sin arbol de luces (son 8) y con umbral 0,05, igual imagen en un 40 % del tiempo
        cy.samples = T.TEMA.get("muestras_foto", 48); cy.adaptive_threshold = T.TEMA.get("umbral_foto", 0.06); cy.use_light_tree = False
    cy.max_bounces = 8; cy.diffuse_bounces = 4; cy.glossy_bounces = 4; cy.transmission_bounces = 8
    cy.transparent_max_bounces = 16; cy.caustics_reflective = False; cy.caustics_refractive = False
    cy.sample_clamp_indirect = 5.0; cy.filter_width = 1.5
    try: sc.view_settings.view_transform = 'Khronos PBR Neutral'; sc.view_settings.look = 'None'
    except TypeError: sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.view_settings.exposure = T.TEMA.get("exposicion", -0.75)     # gris claro, no blanco quemado: se lee el grano
    mundo(sc, (*_lineal(T.TEMA.get("mundo", "suelo_estudio")), 1), "Arcilla", T.TEMA.get("mundo_fuerza", 0.22))
    sc["grano"] = 1.0                      # fuerza de la textura (la animacion la baja en los planos de detalle)
    brillo(sc, T.TEMA.get("bloom") or "arcilla")

def suelo(col_, centro, tam, caja=None): return suelo_claro(col_, centro, tam, caja)
def luces(centro, tam, col_): return luces_estudio(centro, tam, col_)
