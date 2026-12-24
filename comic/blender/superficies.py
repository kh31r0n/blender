# Superficies «maqueta fotografiada» de los dioramas (temas con TEMA["foto"]): PBR propio, en Cycles.
#   plastico     satinado con micrograno y huellas (la rugosidad varia); el color, plano o con acento en la cara de arriba
#   brillante    plastico lacado: los acentos de color
#   metal        cepillado (vetas finas a lo largo de X); 'dorado' con el color de la paleta
#   goma         negro mate de patas, juntas y rejillas
#   cristal      grueso y transparente, con el color en la masa; su sombra deja pasar la luz tenida
#   esmerilado   acrilico translucido: difunde lo que tiene detras
#   pantalla     vidrio negro pulido: encima van los graficos emisivos
#   luz          emision (LED, filos, graficos), con el nucleo mas claro que el borde
# Sin causticas, un cristal da una sombra negra: _sombra_clara cambia el material por un transparente tenido SOLO para
# los rayos de sombra. Es lo que hace que los tubos y las cupulas se vean luminosos sin coste de muestras.
# Todas leen la propiedad de objeto 'resalte' (0-1, animable) y la de escena 'grano' (la animacion la baja de cerca).
import glob, os
import bpy
import comic_parametros as CP
import tecnico as T

TIPOS = {
    "plastico": dict(rug=0.42, coat=0.10, coat_rug=0.25, sss=0.05, spec=0.45, grano=0.10, huella=0.10),
    "brillante": dict(rug=0.24, coat=0.55, coat_rug=0.07, sss=0.04, spec=0.5, grano=0.03, huella=0.07),
    "metal": dict(rug=0.30, coat=0.0, coat_rug=0.2, sss=0.0, spec=0.5, grano=0.0, huella=0.06),
    "goma": dict(rug=0.62, coat=0.0, coat_rug=0.3, sss=0.0, spec=0.35, grano=0.12, huella=0.08),
    "pantalla": dict(rug=0.10, coat=0.6, coat_rug=0.03, sss=0.0, spec=0.5, grano=0.0, huella=0.05),
    "cristal": dict(rug=0.02, ior=1.45),
    "esmerilado": dict(rug=0.34, ior=1.38),
}
ALIAS = {"polimero": "plastico", "satinado": "plastico", "ceramica": "plastico", "acrilico": "esmerilado", "vidrio": "cristal"}

def lineal(nombre):
    c = T.colt(nombre); return (c[0], c[1], c[2])

def _mate(N, L, op, a, b=None, c=None):
    n = N.new("ShaderNodeMath"); n.operation = op
    for i, v in enumerate((a, b, c)):
        if v is None: continue
        if isinstance(v, (int, float)): n.inputs[i].default_value = v
        else: L.new(v, n.inputs[i])
    return n.outputs[0]

def _ruido(N, L, escala, detalle=3.0, estira=None):
    """Ruido en coordenadas de objeto (metros). estira: escala por eje (vetas del metal cepillado)."""
    tc = N.new("ShaderNodeTexCoord"); src = tc.outputs["Object"]
    if estira:
        mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = estira
        L.new(src, mp.inputs["Vector"]); src = mp.outputs["Vector"]
    n = N.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = escala; n.inputs["Detail"].default_value = detalle
    L.new(src, n.inputs["Vector"]); return n.outputs["Fac"]

def _grano(N):
    g = N.new("ShaderNodeAttribute"); g.attribute_type = 'VIEW_LAYER'; g.attribute_name = "grano"; return g.outputs["Fac"]

def mapa_normal(N, L, color, fuerza):
    """Normal de la cara con un MAPA DE NORMALES (formato GL) leido con proyeccion en caja: su (x, y) se suma a la normal (mezcla
    UDN) en vez de usar tangentes, asi que las mallas generadas no necesitan UV. fuerza: numero o salida de un nodo."""
    sp = N.new("ShaderNodeSeparateColor"); L.new(color, sp.inputs[0]); k = _mate(N, L, 'MULTIPLY', fuerza, 2.0)
    x, y = (_mate(N, L, 'MULTIPLY', _mate(N, L, 'SUBTRACT', sp.outputs[i], 0.5), k) for i in (0, 1))
    co = N.new("ShaderNodeCombineXYZ"); L.new(x, co.inputs[0]); L.new(y, co.inputs[1]); L.new(_mate(N, L, 'MULTIPLY', _mate(N, L, 'ADD', x, y), 0.5), co.inputs[2])
    geo = N.new("ShaderNodeNewGeometry"); su = N.new("ShaderNodeVectorMath"); su.operation = 'ADD'; L.new(geo.outputs["Normal"], su.inputs[0]); L.new(co.outputs[0], su.inputs[1])
    no = N.new("ShaderNodeVectorMath"); no.operation = 'NORMALIZE'; L.new(su.outputs[0], no.inputs[0]); return no.outputs[0]

def _textura_normal(N, L):
    """Salida de color del mapa de normales del tema (TEMA['normal']: id de ambientCG, metros por repeticion) o None si no esta."""
    tx = T.TEMA.get("normal") or {}; r = glob.glob(os.path.join(CP.DESCARGAS, "ambientcg", tx.get("id", "-"), "*_NormalGL.jpg"))
    if not r: return None, 0.0
    tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping"); e = 1.0 / tx.get("metros", 0.5); mp.inputs["Scale"].default_value = (e, e, e); L.new(tc.outputs["Object"], mp.inputs["Vector"])
    n = N.new("ShaderNodeTexImage"); n.image = bpy.data.images.load(r[0], check_existing=True); n.image.colorspace_settings.name = 'Non-Color'; n.projection = 'BOX'; n.projection_blend = 0.25
    L.new(mp.outputs[0], n.inputs["Vector"]); return n.outputs["Color"], tx.get("fuerza", 0.4)

def _sombra_clara(N, L, surf, color, paso=0.82):
    """El mismo shader para la camara y los rebotes, y un transparente tenido para los rayos de sombra."""
    lp = N.new("ShaderNodeLightPath"); tr = N.new("ShaderNodeBsdfTransparent"); mx = N.new("ShaderNodeMixShader")
    tr.inputs["Color"].default_value = (*[paso * (0.72 + 0.28 * c) for c in color], 1)      # sombra clara, apenas tenida
    L.new(lp.outputs["Is Shadow Ray"], mx.inputs["Fac"]); L.new(surf, mx.inputs[1]); L.new(tr.outputs[0], mx.inputs[2])
    return mx.outputs[0]

def _resalte(N, L, color_propio):
    """(color, salida de fuerza) del borde que se enciende con la propiedad 'resalte' del objeto."""
    calido = color_propio in (T.TEMA.get("resalte_propio") or ())
    res = N.new("ShaderNodeAttribute"); res.attribute_type = 'OBJECT'; res.attribute_name = "resalte"
    lw = N.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.5
    filo = _mate(N, L, 'POWER', lw.outputs["Facing"], 3.0)                             # solo el contorno: el material se sigue viendo
    borde = _mate(N, L, 'MULTIPLY_ADD', filo, 2.0 if calido else 2.4, 0.0 if calido else 0.045)
    return lineal(color_propio if calido else T.TEMA.get("color_resalte", "turquesa")), _mate(N, L, 'MULTIPLY', res.outputs["Fac"], borde)

def _color(N, L, color, acento, ao, rejilla):
    """Salida de color: liso, acento en las caras que miran arriba, rejilla de lineas y sombra de contacto."""
    import tema_arcilla as TA
    if acento:
        geo = N.new("ShaderNodeNewGeometry"); sep = N.new("ShaderNodeSeparateXYZ"); L.new(geo.outputs["Normal"], sep.inputs[0])
        r = N.new("ShaderNodeMapRange"); r.inputs["From Min"].default_value = 0.6; r.inputs["From Max"].default_value = 0.8
        L.new(sep.outputs["Z"], r.inputs["Value"])
        mix = N.new("ShaderNodeMix"); mix.data_type = 'RGBA'; L.new(r.outputs["Result"], mix.inputs["Factor"])
        mix.inputs["A"].default_value = (*lineal(color), 1); mix.inputs["B"].default_value = (*lineal(acento), 1)
        out = mix.outputs["Result"]
    elif rejilla: out = TA.color_rejilla(N, L, lineal(color), rejilla)
    else:
        rgb = N.new("ShaderNodeRGB"); rgb.outputs[0].default_value = (*lineal(color), 1); out = rgb.outputs[0]
    return TA.oclusion(N, L, out, ao[0], ao[1]) if ao else out

def luz(color, fuerza=3.0, nombre=None):
    """Emision con volumen: de frente, el nucleo casi blanco; hacia el borde, el color saturado (como un LED con difusor)."""
    nombre = nombre or f"SF luz {color} {fuerza:g}"
    m = bpy.data.materials.get(nombre)
    if m: return m
    m = bpy.data.materials.new(nombre); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links
    N.clear(); c = lineal(color)
    out = N.new("ShaderNodeOutputMaterial"); emi = N.new("ShaderNodeEmission"); lw = N.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.4; mix = N.new("ShaderNodeMix"); mix.data_type = 'RGBA'
    mix.inputs["A"].default_value = (*[x + (1 - x) * 0.18 for x in c], 1); mix.inputs["B"].default_value = (*c, 1)
    L.new(lw.outputs["Facing"], mix.inputs["Factor"]); L.new(mix.outputs["Result"], emi.inputs["Color"])
    emi.inputs["Strength"].default_value = fuerza; L.new(emi.outputs[0], out.inputs["Surface"])
    return m

def material(tipo, color, acento=None, alfa=1.0, brillo=0.0, rugosidad=None, ao=None, rejilla=None, liso=False, relieve=None):
    """Material de la superficie 'tipo' (ver TIPOS; admite los nombres antiguos de tema_arcilla.SUPERFICIES)."""
    if tipo == "luz": return luz(color, brillo or 3.0)
    tipo = ALIAS.get(tipo, tipo)
    if tipo == "plastico" and color in (T.TEMA.get("colores_brillantes") or ()): tipo = "brillante"
    nombre = " ".join(["SF", tipo, color] + ([f"+{acento}"] if acento else []) + ([f"a{alfa:.2f}"] if alfa < 1 else []) +
                      ([f"e{brillo:g}"] if brillo else []) + ([f"r{rugosidad:g}"] if rugosidad is not None else []) +
                      ([f"ao{ao[0]:g}-{ao[1]:g}"] if ao else []) + ([f"rej{rejilla['paso']:g}"] if rejilla else []) + (["liso"] if liso else []))
    m = bpy.data.materials.get(nombre)
    if m: return m
    S = TIPOS[tipo]; rug = S["rug"] if rugosidad is None else rugosidad; c = lineal(color)
    m = bpy.data.materials.new(nombre); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links
    N.clear(); out = N.new("ShaderNodeOutputMaterial"); b = N.new("ShaderNodeBsdfPrincipled")
    pon = lambda k, v: k in b.inputs and setattr(b.inputs[k], "default_value", v)
    if tipo in ("cristal", "esmerilado"):
        # el color se aplica en cada cara que cruza la luz: aclarado, para que dos paredes no lo ennegrezcan
        k = 0.45 if tipo == "cristal" else 0.30
        b.inputs["Base Color"].default_value = (*[x + (1 - x) * k for x in c], 1)
        pon("Transmission Weight", 1.0 if tipo == "cristal" else 0.82); pon("IOR", S["ior"]); pon("Roughness", rug)
        pon("Specular IOR Level", 0.5); pon("Coat Weight", 0.0 if tipo == "cristal" else 0.25); pon("Coat Roughness", 0.06)
    else:
        L.new(_color(N, L, color, acento, ao, rejilla), b.inputs["Base Color"])
        pon("Specular IOR Level", S["spec"]); pon("Coat Weight", S["coat"]); pon("Coat Roughness", S["coat_rug"])
        pon("Subsurface Weight", 0.0 if ao else S["sss"]); pon("Subsurface Scale", 0.003); pon("Subsurface Radius", (1.0, 0.85, 0.7))
        if tipo == "metal": pon("Metallic", 1.0)
        # huellas: manchas grandes y suaves en la rugosidad (la superficie deja de parecer de ordenador)
        mr = N.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = 0.3; mr.inputs["From Max"].default_value = 0.7
        mr.inputs["To Min"].default_value = max(0.03, rug - S["huella"]); mr.inputs["To Max"].default_value = min(1.0, rug + S["huella"])
        vetas = tipo == "metal"
        L.new(_ruido(N, L, 1.0, 2.0, (6.0, 420.0, 420.0)) if vetas else _ruido(N, L, 9.0), mr.inputs["Value"])
        L.new(mr.outputs["Result"], b.inputs["Roughness"])
        color_n, fuerza_n = _textura_normal(N, L) if tipo == "plastico" and not liso and alfa >= 1 else (None, 0.0)
        if color_n:
            f = fuerza_n * (relieve if isinstance(relieve, (int, float)) else 1.0 if relieve or ao else 0.4)      # superficies grandes; en los componentes, mas suave
            L.new(mapa_normal(N, L, color_n, _mate(N, L, 'MULTIPLY', _mate(N, L, 'MULTIPLY_ADD', _grano(N), 0.6, 0.4), f)), b.inputs["Normal"])
        elif S["grano"] and not liso and alfa >= 1:
            bump = N.new("ShaderNodeBump"); bump.inputs["Distance"].default_value = 0.0006
            L.new(_ruido(N, L, 520.0, 1.0), bump.inputs["Height"])
            L.new(_mate(N, L, 'MULTIPLY', _grano(N), S["grano"] * (relieve if isinstance(relieve, (int, float)) else 1.0) * 2.0), bump.inputs["Strength"])
            L.new(bump.outputs["Normal"], b.inputs["Normal"])
    if brillo:
        pon("Emission Color", (*c, 1)); pon("Emission Strength", brillo)
    else:
        cr, fz = _resalte(N, L, acento or color); pon("Emission Color", (*cr, 1)); L.new(fz, b.inputs["Emission Strength"])
    surf = b.outputs["BSDF"]
    if tipo in ("cristal", "esmerilado"): surf = _sombra_clara(N, L, surf, c, 0.9 if tipo == "cristal" else 0.7)
    if alfa < 1: pon("Alpha", alfa)
    L.new(surf, out.inputs["Surface"])
    return m
