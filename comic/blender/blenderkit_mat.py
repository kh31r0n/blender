# Materiales de BlenderKit en los dioramas (tema cobalto): TEMA["blenderkit"] = {clave: dict(id, carpeta, material,
# color, ...)}. comic/blenderkit.py los descarga (python3 blenderkit.py tema cobalto); aqui se cargan del .blend con
# bpy.data.libraries.load (solo datos) y se adaptan a la paleta:
#   - color: la entrada 'color' (de un grupo de nodos o del Principled) recibe el color de la paleta. Si ya llega una
#     textura, se multiplica por el color con 'ganancia' (para que el blanco de la textura de el color de la paleta).
#   - coordenadas: las piezas no tienen UV: las texturas pasan a coordenadas de objeto con proyeccion de caja y
#     'escala' repeticiones por metro.
#   - encima, lo que el tema necesita: acento en la cara de arriba, sombra de contacto (AO), rejilla en el suelo,
#     resalte (borde que se enciende con la propiedad de objeto 'resalte'), brillo propio y alfa (rayos X).
# Sin la descarga hecha, material() devuelve None y el tema usa su plastico propio.
import math, os
import bpy
import comic_parametros as CP
import tecnico as T

def _lineal(nombre):
    c = T.colt(nombre)
    return (c[0], c[1], c[2])

def clave_de(tipo, color):
    """Que material de BlenderKit usa una superficie: 'brillante' para los colores vivos del tema (cobalto), y si no
    el del tipo (plastico, acrilico, vidrio)."""
    bk = T.TEMA.get("blenderkit") or {}
    if tipo == "plastico" and color in (T.TEMA.get("colores_brillantes") or ()) and "brillante" in bk: return "brillante"
    return tipo if tipo in bk else None

def ruta(cfg):
    d = os.path.join(CP.DESCARGAS, "blenderkit", cfg["carpeta"])
    if not os.path.isdir(d): return None
    bl = [f for f in os.listdir(d) if f.endswith(".blend")]
    return os.path.join(d, bl[0]) if bl else None

def base(clave):
    """El material original de BlenderKit (cargado una vez, sin usuarios: solo se copia)."""
    cfg = T.TEMA["blenderkit"][clave]; nombre = f"BK base {clave}"
    m = bpy.data.materials.get(nombre)
    if m: return m
    p = ruta(cfg)
    if not p:
        print(f"aviso: falta el material de BlenderKit '{clave}' ({cfg['carpeta']}): python3 blenderkit.py tema <tema>")
        return None
    with bpy.data.libraries.load(p, link=False) as (src, dst):
        dst.materials = [n for n in src.materials if n == cfg.get("material")] or src.materials[:1]
    m = dst.materials[0]; m.name = nombre; m.use_fake_user = True
    return m

def _principled(nt):
    return next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)

def _entrada_color(nt, cfg):
    """El socket que recibe el color: la entrada cfg['color'] de un grupo o del Principled."""
    nombre = cfg.get("color", "Base Color")
    for n in nt.nodes:
        if n.type == 'GROUP' and nombre in n.inputs: return n.inputs[nombre]
    b = _principled(nt)
    return b.inputs[nombre] if b and nombre in b.inputs else None

def _coordenadas(nt, cfg):
    """Texturas por coordenadas de objeto con proyeccion de caja (las piezas no tienen UV)."""
    e = float(cfg.get("escala", 4.0))
    for n in nt.nodes:
        if n.type == 'TEX_COORD':
            for dst in [l.to_socket for l in list(n.outputs["UV"].links) + list(n.outputs["Generated"].links)]:
                nt.links.new(n.outputs["Object"], dst)          # reemplaza el enlace anterior
        elif n.type == 'MAPPING':
            n.inputs["Scale"].default_value = (e, e, e)
        elif n.type == 'TEX_IMAGE':
            n.projection = 'BOX'; n.projection_blend = 0.3
            if not n.inputs["Vector"].is_linked:
                tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping")
                mp.inputs["Scale"].default_value = (e, e, e)
                nt.links.new(tc.outputs["Object"], mp.inputs["Vector"]); nt.links.new(mp.outputs["Vector"], n.inputs["Vector"])

def _relieve(nt, cfg, liso, relieve):
    """Fuerza del relieve (mapa de normales y desplazamiento) por la propiedad de escena 'grano' (la animacion la baja
    en los planos de detalle). liso: sin relieve (peanas)."""
    k = 0.0 if liso else float(cfg.get("relieve", 1.0)) * (relieve.get("relieve", 1.0) if isinstance(relieve, dict) else (relieve or 1.0))
    for n in nt.nodes:
        if n.type not in ('NORMAL_MAP', 'BUMP', 'DISPLACEMENT'): continue
        s = n.inputs["Strength"] if n.type in ('NORMAL_MAP', 'BUMP') else n.inputs["Scale"]
        if s.is_linked: continue
        g = nt.nodes.new("ShaderNodeAttribute"); g.attribute_type = 'VIEW_LAYER'; g.attribute_name = "grano"
        mul = nt.nodes.new("ShaderNodeMath"); mul.operation = 'MULTIPLY'; mul.inputs[1].default_value = s.default_value * k
        nt.links.new(g.outputs["Fac"], mul.inputs[0]); nt.links.new(mul.outputs[0], s)

def _color(nt, color, acento, ao, rejilla):
    """Salida de color de la paleta: el color (o el acento arriba), con rejilla y sombra de contacto si se piden."""
    import tema_arcilla as TA
    N, L = nt.nodes, nt.links
    if acento:
        geo = N.new("ShaderNodeNewGeometry"); sep = N.new("ShaderNodeSeparateXYZ"); L.new(geo.outputs["Normal"], sep.inputs[0])
        arriba = N.new("ShaderNodeMapRange"); arriba.clamp = True
        arriba.inputs["From Min"].default_value = 0.55; arriba.inputs["From Max"].default_value = 0.75
        L.new(sep.outputs["Z"], arriba.inputs["Value"])
        mix = N.new("ShaderNodeMix"); mix.data_type = 'RGBA'
        mix.inputs["A"].default_value = (*_lineal(color), 1); mix.inputs["B"].default_value = (*_lineal(acento), 1)
        tinte = N.new("ShaderNodeMapRange"); tinte.clamp = True; tinte.inputs["To Min"].default_value = 0.08
        L.new(arriba.outputs["Result"], tinte.inputs["Value"]); L.new(tinte.outputs["Result"], mix.inputs["Factor"])
        out = mix.outputs["Result"]
    elif rejilla:
        out = TA.color_rejilla(N, L, _lineal(color), rejilla)
    else:
        rgb = N.new("ShaderNodeRGB"); rgb.outputs[0].default_value = (*_lineal(color), 1); out = rgb.outputs[0]
    if ao: out = TA.oclusion(N, L, out, ao[0], ao[1])
    return out

def _poner_color(nt, cfg, out):
    s = _entrada_color(nt, cfg)
    if s is None: return
    if s.is_linked:                   # textura de color: multiplicada por el color de la paleta (con ganancia)
        src = s.links[0].from_socket
        mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'
        mix.inputs["Factor"].default_value = 1.0
        nt.links.new(src, mix.inputs["A"]); nt.links.new(out, mix.inputs["B"])
        g = nt.nodes.new("ShaderNodeVectorMath"); g.operation = 'SCALE'; g.inputs["Scale"].default_value = float(cfg.get("ganancia", 1.0))
        nt.links.new(mix.outputs["Result"], g.inputs[0]); nt.links.new(g.outputs[0], s)
    else:
        nt.links.new(out, s)

def _superficie(nt):
    out = next((n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL' and n.is_active_output), None) or \
          next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
    return out, (out.inputs["Surface"].links[0].from_socket if out.inputs["Surface"].is_linked else None)

def material(color, tipo, acento=None, alfa=1.0, brillo=0.0, rugosidad=None, ao=None, rejilla=None, liso=False, relieve=None):
    """Material del diorama hecho con el de BlenderKit (o None si el tema no lo tiene o falta la descarga)."""
    clave = clave_de(tipo, color)
    if clave is None: return None
    nombre = f"BK {clave} {color}" + (f" {acento}" if acento else "") + (f" a{alfa:.2f}" if alfa < 1 else "") + \
             (f" e{brillo:g}" if brillo else "") + (f" r{rugosidad:g}" if rugosidad is not None else "") + \
             (f" ao{ao[0]:g}-{ao[1]:g}" if ao else "") + (f" rej{rejilla['paso']:g}" if rejilla else "") + (" liso" if liso else "") + \
             (f" g{relieve if not isinstance(relieve, dict) else relieve.get('relieve', 1):g}" if relieve else "")
    m = bpy.data.materials.get(nombre)
    if m: return m
    b0 = base(clave)
    if b0 is None: return None
    cfg = T.TEMA["blenderkit"][clave]
    m = b0.copy(); m.name = nombre; m.use_fake_user = False
    nt = m.node_tree; N, L = nt.nodes, nt.links
    _coordenadas(nt, cfg); _relieve(nt, cfg, liso, relieve)
    _poner_color(nt, cfg, _color(nt, color, acento, ao, rejilla))
    for k in cfg.get("sueltos") or ():                    # entradas que no deben leer su textura (el metallic del plastico)
        for n in N:
            if n.type == 'BSDF_PRINCIPLED' and k in n.inputs:
                for l in list(n.inputs[k].links): nt.links.remove(l)
    for k, v in (cfg.get("fijos") or {}).items():         # otras entradas del grupo o del Principled (reflejo, IOR...)
        for n in N:
            if n.type in ('GROUP', 'BSDF_PRINCIPLED') and k in n.inputs and not n.inputs[k].is_linked:
                n.inputs[k].default_value = (*_lineal(v), 1) if isinstance(v, str) else v
    b = _principled(nt)
    if rugosidad is not None and b and not b.inputs["Roughness"].is_linked: b.inputs["Roughness"].default_value = rugosidad
    out, surf = _superficie(nt)
    if surf is None: return None
    # emision anadida: brillo propio (fichas, filos) o el resalte (borde que se enciende con la propiedad 'resalte')
    emi = N.new("ShaderNodeEmission")
    if brillo:
        emi.inputs["Color"].default_value = (*_lineal(color), 1); emi.inputs["Strength"].default_value = brillo
    else:
        res = N.new("ShaderNodeAttribute"); res.attribute_type = 'OBJECT'; res.attribute_name = "resalte"
        lw = N.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.35
        borde = N.new("ShaderNodeMath"); borde.operation = 'MULTIPLY_ADD'
        L.new(lw.outputs["Facing"], borde.inputs[0]); borde.inputs[1].default_value = 3.0; borde.inputs[2].default_value = 0.25
        fz = N.new("ShaderNodeMath"); fz.operation = 'MULTIPLY'; L.new(res.outputs["Fac"], fz.inputs[0]); L.new(borde.outputs[0], fz.inputs[1])
        # el borde del resalte es del color del tema; en las piezas de color calido (rojo, naranja), de su propio color:
        # el azul sumado al rojo se veia rosa
        propio = acento or color
        calido = propio in (T.TEMA.get("resalte_propio") or ())
        c_res = propio if calido else T.TEMA.get("color_resalte", "turquesa")
        if calido:                     # de su color: solo el filo (sin base en toda la cara, que lo aclaraba a salmon)
            borde.inputs[1].default_value = 2.0; borde.inputs[2].default_value = 0.0
        emi.inputs["Color"].default_value = (*_lineal(c_res), 1); L.new(fz.outputs[0], emi.inputs["Strength"])
    suma = N.new("ShaderNodeAddShader"); L.new(surf, suma.inputs[0]); L.new(emi.outputs[0], suma.inputs[1]); surf = suma.outputs[0]
    if alfa < 1:
        tr = N.new("ShaderNodeBsdfTransparent"); mx = N.new("ShaderNodeMixShader"); mx.inputs["Fac"].default_value = alfa
        L.new(tr.outputs[0], mx.inputs[1]); L.new(surf, mx.inputs[2]); surf = mx.outputs[0]
    L.new(surf, out.inputs["Surface"])
    return m


def emisivo(color, nombre, fuerza=None):
    """Material emisivo de BlenderKit (TEMA["blenderkit"]["emision"], p. ej. 'Neon'): copia propia con el color de la
    paleta en su nodo de color y, si se da, la fuerza. Devuelve (material, nodo Emission) o (None, None) sin descarga.
    El nodo Emission se devuelve para animarlo (la chispa se apaga) o enlazarle un pulso (lineas de luz)."""
    if "emision" not in (T.TEMA.get("blenderkit") or {}): return None, None
    b0 = base("emision")
    if b0 is None: return None, None
    m = b0.copy(); m.name = nombre; m.use_fake_user = False
    nt = m.node_tree
    emi = next((n for n in nt.nodes if n.type == 'EMISSION' and n.outputs[0].is_linked), None)
    if emi is None: return None, None
    c = emi.inputs["Color"]
    src = c.links[0].from_node if c.is_linked else None
    if src is not None and src.type == 'RGB': src.outputs[0].default_value = (*_lineal(color), 1)
    else: c.default_value = (*_lineal(color), 1); [nt.links.remove(l) for l in list(c.links)]
    for n in nt.nodes:                   # el resto de colores del material (reflejo, difuso), del mismo color
        if n.type in ('BSDF_GLOSSY', 'BSDF_DIFFUSE') and not n.inputs["Color"].is_linked:
            n.inputs["Color"].default_value = (*_lineal(color), 1)
    if fuerza is not None: emi.inputs["Strength"].default_value = fuerza
    return m, emi

def mundo_hdri(sc):
    """Fondo e iluminacion ambiente con el HDRI de BlenderKit (TEMA["blenderkit"]["hdri"]). False si no esta."""
    cfg = (T.TEMA.get("blenderkit") or {}).get("hdri")
    if not cfg: return False
    d = os.path.join(CP.DESCARGAS, "blenderkit", cfg["carpeta"])
    img = [f for f in os.listdir(d) if f.endswith((".exr", ".hdr"))] if os.path.isdir(d) else []
    if not img:
        print(f"aviso: falta el HDRI de BlenderKit ({cfg['carpeta']}): python3 blenderkit.py tema <tema>"); return False
    if not sc.world: sc.world = bpy.data.worlds.new("Mundo")
    w = sc.world; w.use_nodes = True; N = w.node_tree.nodes; L = w.node_tree.links
    for n in list(N): N.remove(n)
    out = N.new("ShaderNodeOutputWorld"); bg = N.new("ShaderNodeBackground"); env = N.new("ShaderNodeTexEnvironment")
    env.image = bpy.data.images.load(os.path.join(d, img[0]), check_existing=True)
    tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping"); mp.inputs["Rotation"].default_value[2] = math.radians(cfg.get("giro", 0.0))
    L.new(tc.outputs["Generated"], mp.inputs["Vector"]); L.new(mp.outputs["Vector"], env.inputs["Vector"])
    L.new(env.outputs["Color"], bg.inputs["Color"]); bg.inputs["Strength"].default_value = cfg.get("fuerza", 0.5)
    L.new(bg.outputs["Background"], out.inputs["Surface"])
    return True
