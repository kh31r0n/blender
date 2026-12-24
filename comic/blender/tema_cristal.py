# Tema CRISTAL del estilo tecnico (TEMA["piezas"] = "cristal"): la maqueta del tema neon con piezas de cristal
# translucido con bordes de luz (Line Art azul claro), lineas de luz finas con nodos, suelo de circuito y render Cycles
# en la GPU. Lo comun a los temas de mallas esta en mallas.py.
import math, os, random
import bpy
import bmesh
from mathutils import Vector, Matrix
import comic_parametros as CP
import tecnico as T
from mallas import *
from mallas import _lineal, _malla

def material_cristal(color, alfa=0.2, borde=0.6, fuerza=0.8):
    """Cristal estilizado de las referencias: translucido, mas opaco y brillante en los bordes (Fresnel por 'Facing'),
    tenido del color de la pieza, con un reflejo suave (en Cycles recoge los neones). El resalte es la propiedad de
    objeto 'resalte' (0-1, animable): sube la opacidad, aclara el color y aviva el brillo. Funciona en Cycles y EEVEE."""
    nombre = f"CP cristal {color} {alfa:.2f}"
    m = bpy.data.materials.get(nombre)
    if m: return m
    m = bpy.data.materials.new(nombre); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links
    for n in list(N): N.remove(n)
    out = N.new("ShaderNodeOutputMaterial")
    lw = N.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.35
    rango = N.new("ShaderNodeMapRange"); rango.inputs["To Min"].default_value = alfa; rango.inputs["To Max"].default_value = borde
    L.new(lw.outputs["Facing"], rango.inputs["Value"])
    res = N.new("ShaderNodeAttribute"); res.attribute_type = 'OBJECT'; res.attribute_name = "resalte"
    sube = N.new("ShaderNodeMath"); sube.operation = 'MULTIPLY_ADD'; sube.use_clamp = True
    L.new(res.outputs["Fac"], sube.inputs[0]); sube.inputs[1].default_value = 0.15; L.new(rango.outputs["Result"], sube.inputs[2])
    tinte = N.new("ShaderNodeMix"); tinte.data_type = 'RGBA'
    tinte.inputs["A"].default_value = (*_lineal(color), 1); tinte.inputs["B"].default_value = (1, 1, 1, 1)
    claro = N.new("ShaderNodeMath"); claro.operation = 'MULTIPLY'; claro.inputs[1].default_value = 0.12
    L.new(res.outputs["Fac"], claro.inputs[0]); L.new(claro.outputs[0], tinte.inputs["Factor"])
    vivo = N.new("ShaderNodeMath"); vivo.operation = 'MULTIPLY_ADD'
    L.new(res.outputs["Fac"], vivo.inputs[0]); vivo.inputs[1].default_value = 0.9; vivo.inputs[2].default_value = fuerza
    emi = N.new("ShaderNodeEmission"); L.new(tinte.outputs["Result"], emi.inputs["Color"]); L.new(vivo.outputs[0], emi.inputs["Strength"])
    brillo_ = N.new("ShaderNodeBsdfGlossy"); brillo_.inputs["Roughness"].default_value = 0.12
    refl = N.new("ShaderNodeMixShader"); refl.inputs["Fac"].default_value = 0.18
    L.new(emi.outputs[0], refl.inputs[1]); L.new(brillo_.outputs[0], refl.inputs[2])
    tr = N.new("ShaderNodeBsdfTransparent"); final = N.new("ShaderNodeMixShader")
    L.new(sube.outputs[0], final.inputs["Fac"]); L.new(tr.outputs[0], final.inputs[1]); L.new(refl.outputs[0], final.inputs[2])
    L.new(final.outputs[0], out.inputs["Surface"])
    m.surface_render_method = 'BLENDED'; m.use_backface_culling = False; m.use_transparency_overlap = True
    return m

def pieza(p, col_, params, rx=False, col_neon=None):
    """Pieza de cristal tintado (o su version de rayos X). Las mangueras son lineas de luz finas con un nodo brillante
    en cada esquina y en los extremos."""
    col_neon = col_neon or col_
    M = T.matriz_pieza(p); f = p["forma"]; c = p["color"]
    trans = rx or p["material"] in ("transparente", "liquido")
    nombre = p["id"] + ("_rx" if rx else "")
    if f == "manguera":
        pts = T.suave3([Vector(v) for v in p["camino"]])
        ob = tubo_camino(nombre, pts, min(p["radio"] * 0.35, 0.008), material_neon("azul_neon", 3.5 if not rx else 1.2), col_neon)
        if not rx: hijo(nodos(p["id"] + "_nodos", [Vector(v) for v in p["camino"]], 0.018, col_neon), ob)
        return ob
    if f == "biohazard":
        ob = biohazard_pieza(p, nombre, col_, params); ob.lineart.usage = 'OCCLUSION_ONLY'
        return ob
    me = _malla(nombre, caras_pieza(p, M), suave_grados=85.0 if f == "cerebro" else 35.0)
    if f == "peana": mat_ = material_cristal("azul_base", alfa=0.55, borde=0.85, fuerza=0.6)
    else: mat_ = material_cristal(c, alfa=0.1 if rx else (0.12 if trans else 0.2), borde=0.35 if rx else 0.6)
    me.materials.append(mat_)
    ob = bpy.data.objects.new(nombre, me); col_.objects.link(ob)
    if f == "peana" and not rx:
        aro_peana(p, M, 0.97, 0.002, 0.0045, material_neon("cian", 4.0), col_neon, ob, "_neon")
    return ob

def material_adorno(nombre_gp): return material_plano_emisivo(nombre_gp)

def suelo_circuito(col_, centro, tam, semilla=11):
    """Suelo azul marino con pistas de circuito finas y apagadas (la placa de la referencia de los cubos del LLM):
    trazos rectos que giran 45 grados, con una pastilla redonda en cada extremo; algunas pastillas en magenta."""
    W = max(10.0, tam * 2.2)
    bm = bmesh.new()
    vs = [bm.verts.new((centro.x + x, centro.y + y, 0)) for x, y in ((-W, -W), (W, -W), (W, W), (-W, W))]
    bm.faces.new(vs); me = bpy.data.meshes.new("Suelo"); bm.to_mesh(me); bm.free()
    me.materials.append(material_suelo("#070D22")); suelo = bpy.data.objects.new("Suelo", me); col_.objects.link(suelo)
    rnd = random.Random(semilla); bm = bmesh.new(); r = 0.0045; z = 0.003
    def cinta(a, b, mi):
        t = (b - a); lado = Vector((-t.y, t.x, 0)).normalized() * r
        f = bm.faces.new([bm.verts.new(v) for v in (a - lado, b - lado, b + lado, a + lado)]); f.material_index = mi
    def pastilla(c, mi, rr=0.016):
        f = bm.faces.new([bm.verts.new(c + Vector((rr * math.cos(2 * math.pi * i / 10), rr * math.sin(2 * math.pi * i / 10), 0.001)))
                          for i in range(10)]); f.material_index = mi
    for _ in range(int(60 * (W / 10.0) ** 2)):
        p = Vector((centro.x + rnd.uniform(-W, W), centro.y + rnd.uniform(-W, W), z)); ang = rnd.choice((0, 90, 180, 270))
        inicio = p.copy()
        for _ in range(rnd.randint(2, 5)):
            L = rnd.uniform(0.15, 0.9); q = p + Vector((math.cos(math.radians(ang)), math.sin(math.radians(ang)), 0)) * L
            cinta(p, q, 0); p = q
            ang += rnd.choice((0, 0, 45, -45))
        pastilla(inicio, 1 if rnd.random() > 0.2 else 2); pastilla(p, 1 if rnd.random() > 0.2 else 2)
    me = bpy.data.meshes.new("Circuito"); bm.to_mesh(me); bm.free()
    for mt in (material_neon("azul_base", 2.6), material_neon("azul_neon", 1.3), material_neon("rojo", 0.9)): me.materials.append(mt)
    pistas = bpy.data.objects.new("Circuito", me); col_.objects.link(pistas)
    return suelo

def suelo(col_, centro, tam, caja=None): return suelo_circuito(col_, centro, tam)

def render(sc, params):
    """Cycles en la GPU, con rebotes de transparencia de sobra (capas de cristal) y fondo azul marino."""
    import gp_base as GB
    sc.render.engine = 'CYCLES'; GB.gpu_cycles(sc)
    cy = sc.cycles; cy.samples = 32; cy.use_denoising = True; cy.use_adaptive_sampling = True
    cy.max_bounces = 8; cy.transparent_max_bounces = 24; cy.transmission_bounces = 8
    cy.caustics_reflective = False; cy.caustics_refractive = False; cy.sample_clamp_indirect = 4.0
    sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'Medium High Contrast'
    mundo(sc, CP.color_lineal("#050A1A"), "Cristal")
    brillo(sc, T.TEMA.get("bloom") or "nitido")
