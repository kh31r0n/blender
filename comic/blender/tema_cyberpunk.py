# Tema CYBERPUNK del estilo tecnico (TEMA["piezas"] = "toon"): las piezas son MALLAS con el material toon de
# escenes/Cyberpunk_fixed.blend, contornos con Line Art (Grease Pencil) y render con EEVEE (Shader to RGB, que da las
# bandas, es solo de EEVEE). Lo comun a los temas de mallas esta en mallas.py.
#
# El material toon (copiado nodo a nodo de la referencia) no depende del color de la luz, sino de dos canales:
#   R / 1.9 -> rampa de 4 bandas constantes del color de la pieza  (luz ROJA = luz principal)
#   B / 2.6 -> rampa calida (negro, naranja, melocoton)             (luz AZUL = contraluz)
# Cada rampa se suma como color (Mix con 0.1, factor 0.817) y como Emission; las dos ramas se mezclan al 50 %.
# Por eso las luces de la escena son rojas y azules: son datos para el shader, no el color final.
import math, os, random
import bpy
import bmesh
from mathutils import Vector, Matrix
import comic_parametros as CP
import tecnico as T
from mallas import *
from mallas import _lineal, _malla

RAMPA_POS = (0.0, 0.109, 0.47, 0.95)                 # posiciones de la referencia
RAMPA_FACT = (0.06, 0.16, 0.42, 0.62)                # bandas: de casi negro al color (la mezcla luego lo realza x1.7)
RAMPA_CALIDA = ((0.0, (0.0, 0.0, 0.0)), (0.395, (0.47, 0.078, 0.037)), (0.516, (0.738, 0.212, 0.139)), (0.909, (0.855, 0.617, 0.371)))

def material_toon(color, nombre=None, emision=6.1, alfa=1.0, contraluz="calida"):
    """Material toon de la referencia (Material.002 de Cyberpunk_fixed.blend) con las bandas del color de la pieza.
    contraluz 'calida': la rampa naranja de la referencia; 'fria': la misma rampa en tonos del propio color (en piezas
    muy rugosas, como el cerebro, la calida salia como vetas rosadas en cada grieta)."""
    nombre = nombre or f"CP toon {color}" + (f" a{alfa:.2f}" if alfa < 1 else "") + (" fria" if contraluz == "fria" else "")
    m = bpy.data.materials.get(nombre)
    if m: return m
    m = bpy.data.materials.new(nombre); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links
    for n in list(N): N.remove(n)
    out = N.new("ShaderNodeOutputMaterial"); bsdf = N.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.8, 0.8, 0.8, 1); bsdf.inputs["Roughness"].default_value = 0.5
    s2r = N.new("ShaderNodeShaderToRGB"); sep = N.new("ShaderNodeSeparateColor")
    L.new(bsdf.outputs["BSDF"], s2r.inputs["Shader"]); L.new(s2r.outputs["Color"], sep.inputs["Color"])
    base = _lineal(color); ramas = []
    calida = list(RAMPA_CALIDA) if contraluz != "fria" else [
        (0.0, (0.0, 0.0, 0.0)), (0.395, tuple(c * 0.35 for c in base)), (0.516, tuple(c * 0.6 for c in base)),
        (0.909, tuple(c * 0.6 + 0.4 * 0.55 for c in base))]
    for canal, div, stops, fuerza in (("Red", 1.9, [(p, tuple(c * f for c in base)) for p, f in zip(RAMPA_POS, RAMPA_FACT)], emision),
                                      ("Blue", 2.6, calida, 4.5)):
        div_ = N.new("ShaderNodeMath"); div_.operation = 'DIVIDE'; div_.inputs[1].default_value = div
        L.new(sep.outputs[canal], div_.inputs[0])
        rampa = N.new("ShaderNodeValToRGB"); rampa.color_ramp.interpolation = 'CONSTANT'
        els = rampa.color_ramp.elements
        while len(els) < len(stops): els.new(0.5)
        for e, (pos, col) in zip(els, stops): e.position = pos; e.color = (*col, 1.0)
        L.new(div_.outputs[0], rampa.inputs["Fac"])
        emi = N.new("ShaderNodeEmission"); emi.inputs["Strength"].default_value = fuerza
        L.new(rampa.outputs["Color"], emi.inputs["Color"])
        mix = N.new("ShaderNodeMix"); mix.data_type = 'RGBA'; mix.inputs["Factor"].default_value = 0.817
        mix.inputs["A"].default_value = (0.1, 0.1, 0.1, 1.0); L.new(rampa.outputs["Color"], mix.inputs["B"])
        ms = N.new("ShaderNodeMixShader"); ms.inputs["Fac"].default_value = 0.5
        L.new(mix.outputs["Result"], ms.inputs[1]); L.new(emi.outputs["Emission"], ms.inputs[2])
        ramas.append(ms)
    final = N.new("ShaderNodeMixShader"); final.inputs["Fac"].default_value = 0.5
    L.new(ramas[0].outputs[0], final.inputs[1]); L.new(ramas[1].outputs[0], final.inputs[2])
    if alfa < 1:                                         # rayos X y cristal: el toon mezclado con transparencia
        tr = N.new("ShaderNodeBsdfTransparent"); mt = N.new("ShaderNodeMixShader"); mt.inputs["Fac"].default_value = alfa
        L.new(tr.outputs[0], mt.inputs[1]); L.new(final.outputs[0], mt.inputs[2]); final = mt
        m.surface_render_method = 'BLENDED'; m.use_transparency_overlap = False
    L.new(final.outputs[0], out.inputs["Surface"])
    return m

def pieza(p, col_, params, rx=False, col_neon=None):
    """Malla toon de una pieza (o su version de rayos X, translucida). Las mangueras son tubos de neon."""
    col_neon = col_neon or col_
    M = T.matriz_pieza(p); f = p["forma"]; c = p["color"]
    trans = rx or p["material"] in ("transparente", "liquido")
    nombre = p["id"] + ("_rx" if rx else "")
    if f == "manguera":
        pts = T.suave3([Vector(v) for v in p["camino"]])
        return tubo_camino(nombre, pts, p["radio"], material_neon("azul_neon", 9.0 if not rx else 3.0), col_neon)
    if f == "biohazard":
        ob = biohazard_pieza(p, nombre, col_, params); ob.lineart.usage = 'OCCLUSION_ONLY'      # su contorno ya es tinta
        return ob
    me = _malla(nombre, caras_pieza(p, M), suave_grados=85.0 if f == "cerebro" else 35.0)   # circunvoluciones lisas
    me.materials.append(material_toon(c, alfa=0.25 if trans else 1.0, contraluz="fria" if f == "cerebro" else "calida"))
    ob = bpy.data.objects.new(nombre, me); col_.objects.link(ob)
    if f == "peana" and not rx:                          # borde luminoso: un aro emisivo por encima del canto
        aro_peana(p, M, 0.97, 0.002, 0.008, material_neon("cian", 12.0), col_neon, ob, "_neon")
    return ob

def material_adorno(nombre_gp): return material_plano_emisivo(nombre_gp)

def suelo_y_rejilla(col_, centro, tam, paso=0.85):
    """Suelo oscuro (emision plana) con una rejilla de neon tenue, todo malla."""
    W = max(12.0, tam * 3)
    bm = bmesh.new()
    vs = [bm.verts.new((centro.x + x, centro.y + y, 0)) for x, y in ((-W, -W), (W, -W), (W, W), (-W, W))]
    bm.faces.new(vs); me = bpy.data.meshes.new("Suelo"); bm.to_mesh(me); bm.free()
    me.materials.append(material_suelo()); suelo = bpy.data.objects.new("Suelo", me); col_.objects.link(suelo)
    bm = bmesh.new(); r = 0.006; n = int(2 * W / paso)
    for k in range(n + 1):
        u = -W + k * paso
        for (x0, y0, x1, y1) in ((centro.x + u - r, centro.y - W, centro.x + u + r, centro.y + W),
                                 (centro.x - W, centro.y + u - r, centro.x + W, centro.y + u + r)):
            bm.faces.new([bm.verts.new(v) for v in ((x0, y0, 0.002), (x1, y0, 0.002), (x1, y1, 0.002), (x0, y1, 0.002))])
    me = bpy.data.meshes.new("Rejilla"); bm.to_mesh(me); bm.free()
    me.materials.append(material_neon("azul", 0.35)); rej = bpy.data.objects.new("Rejilla", me); col_.objects.link(rej)
    return suelo

def suelo(col_, centro, tam, caja=None): return suelo_y_rejilla(col_, centro, tam)

def luces(centro, tam, col_):
    """Luces de datos para el toon, como en la referencia: roja = principal (arriba, delante a la derecha),
    azul = contraluz (detras a la izquierda), blancas debiles de relleno. Escaladas al tamano de la maqueta."""
    k = max(1.0, tam / 3.0)
    def area(nombre, color, energia, desde, tamano):
        d = bpy.data.lights.new(nombre, 'AREA'); d.color = color; d.energy = energia * k * k; d.size = tamano * k
        ob = bpy.data.objects.new(nombre, d); col_.objects.link(ob)
        ob.location = centro + Vector(desde) * k
        ob.rotation_euler = (centro - ob.location).to_track_quat('-Z', 'Y').to_euler()
        return ob
    area("Luz principal (R)", (1, 0, 0), 900, (2.5, -4.0, 5.5), 3.0)
    area("Contraluz (B)", (0, 0, 1), 700, (-4.0, 5.0, 0.6), 3.0)        # detras y bajo: solo perfila los bordes
    area("Relleno (R)", (1, 0, 0), 120, (-4.5, -3.0, 2.0), 2.5)          # sube la cara izquierda una banda


def render(sc, params):
    """EEVEE como la referencia (raytracing por pantalla, sombras, Medium Contrast, fondo casi negro)."""
    sc.render.engine = 'BLENDER_EEVEE'
    e = sc.eevee; e.taa_render_samples = 32; e.use_shadows = True; e.use_raytracing = True
    e.ray_tracing_method = 'SCREEN'; e.use_fast_gi = True; e.shadow_resolution_scale = 1.0
    sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'Medium Contrast'
    mundo(sc, (0.051, 0.051, 0.051, 1), "Cyberpunk")
    brillo(sc, T.TEMA.get("bloom") or "normal")
