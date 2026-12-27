"""Tema anime (película pintada) para EEVEE: materiales de figura, línea de contorno, luz y render.

Todos los colores salen de la Paleta pintada (materiales/paletas/gama.py): aquí solo cambia cómo se reparte la luz, con
corte limpio entre sol y sombra en lugar del degradado de los muros. Uso: import tema_anime as T; T.figura("Piel", "Durazno").
"""
import math, os, sys
AQUI = os.path.dirname(os.path.abspath(__file__)); MAT = os.path.join(os.path.dirname(AQUI), "materiales")
sys.path[:0] = [p for p in (os.path.join(MAT, "paletas"), os.path.join(MAT, "calle"), MAT) if p not in sys.path]
import bpy
from mathutils import Vector
import gama
from nodos import G, lin

R = math.radians
SOL = 3.75   # fuerza del sol con la que está medida la paleta
_c = {}


def tonos(nombre):
    """Color de la gama -> valores de su regla: Color, Brillo, Blanco y los k y p de sombra y medio."""
    I = gama.material(nombre).node_tree.nodes["Pintado"].inputs
    return {i.name: (tuple(i.default_value) if hasattr(i.default_value, "__len__") else i.default_value) for i in I if i.name in ("Color", "Brillo", "Blanco") or i.name[:2] in ("k ", "p ")}


def tono(nombre, cual="Sol", oscuro=1.0):
    """Un tono suelto (Sombra, Medio, Sol, Claro) en RGBA lineal."""
    v = gama.GAMA[nombre][2]
    if cual == "Claro" and not isinstance(v, str): return (*[x * oscuro for x in lin(v[3])[:3]], 1.0)
    t = tonos(nombre); c = t["Color"][:3]
    if cual == "Claro": c = [a + (b - a) * t["Brillo"] for a, b in zip(c, t["Blanco"][:3])]
    elif cual != "Sol": c = gama.tono([max(x, .002) for x in c], t["k " + cual], t["p " + cual])
    return (*[x * oscuro for x in c], 1.0)


def grupo_figura():
    """Luz -> tres tonos planos: sol, sombra y sombra honda (contacto), más brillo y contraluz."""
    if "f" in _c: return _c["f"]
    g = G("Anime: figura"); co = [g.entra(n, "C", v) for n, v in (("Sombra", "#6A3322"), ("Medio", "#A35A34"), ("Sol", "#D9925C"), ("Claro", "#FFE0C0"))]
    e = {n: g.entra(n, val=v, lo=lo, hi=hi, panel=p, desc=d) for n, v, lo, hi, p, d in (
        ("Umbral", .20, 0, 1.2, "Luz", "Cuánta luz hace falta para pasar de sombra a sol"), ("Suavidad", .035, .001, .5, "Luz", "Ancho del borde entre sombra y sol"), ("Pincel", .10, 0, 1, "Luz", "Irregularidad pintada del borde"),
        ("Luz extra", 0.0, -1, 1, "Luz", ""), ("Brillo alto", .95, 0, 2, "Luz", "Luz a partir de la que aparece el tono claro"), ("Fuerza del brillo", .55, 0, 1, "Luz", ""), ("Contacto", .55, 0, 1, "Sombra", "Sombra honda en pliegues y rincones"),
        ("Radio", .10, .005, 1, "Sombra", "Distancia del contacto en metros"), ("Rebote", .18, 0, 1, "Sombra", "Luz del cielo en la sombra"), ("Contraluz", .0, 0, 1, "Luz", "Filo de luz en la silueta"), ("Escala", 9.0, .1, 80, "Acabado", "Tamaño de la mancha de pincel"), ("Mancha", .05, 0, 1, "Acabado", "Variación de tono pintada"))}
    cr = g.entra("Color de rebote", "C", "#ADA4CB", panel="Sombra"); nor = g.entra("Normal", "V", panel="Acabado"); g.t.interface.items_tree["Normal"].hide_value = True
    pos = g.n("ShaderNodeTexCoord").outputs["Object"]; pe = g.vm("SCALE", pos, esc=e["Escala"]); pe = g.vec(g.suma(g.xyz(pe)[0], g.por(g.xyz(pe)[1], .71)), g.suma(g.xyz(pe)[2], g.por(g.xyz(pe)[1], .43)), 0); r1 = g.resta(g.ruido(pe, 1), .5); r2 = g.resta(g.ruido(g.gira(pe, .8), 3.1), .5); ru = g.suma(r1, g.por(r2, .5))
    d = g.n("ShaderNodeBsdfDiffuse"); d.inputs[0].default_value = (1, 1, 1, 1); g.con(nor, d.inputs["Normal"]); s = g.n("ShaderNodeShaderToRGB"); g.con(d.outputs[0], s.inputs[0]); v = g.suma(g.rgb(s.outputs[0])[0], e["Luz extra"])
    vb = g.suma(v, g.por(ru, e["Pincel"])); luz = g.rampa(vb, g.resta(e["Umbral"], e["Suavidad"]), g.suma(e["Umbral"], e["Suavidad"]))
    ao = g.n("ShaderNodeAmbientOcclusion"); g.con(e["Radio"], ao.inputs["Distance"]); g.con(nor, ao.inputs["Normal"]); honda = g.por(g.rampa(g.suma(ao.outputs["AO"], g.por(ru, .25)), .62, .40), e["Contacto"])
    nz = g.xyz(g.n("ShaderNodeNewGeometry").outputs["Normal"])[2]; som = g.mezcla(g.por(g.rampa(nz, -.1, .9), e["Rebote"]), co[1], cr); som = g.mezcla(honda, som, co[0])
    c = g.mezcla(luz, som, co[2]); c = g.mezcla(g.por(g.rampa(vb, g.resta(e["Brillo alto"], .10), g.suma(e["Brillo alto"], .10)), e["Fuerza del brillo"]), c, co[3])
    fr = g.n("ShaderNodeLayerWeight"); fr.inputs[0].default_value = .5; g.con(nor, fr.inputs["Normal"]); c = g.mezcla(g.por(g.por(g.rampa(fr.outputs["Facing"], .70, .80), g.rampa(nz, -.2, .5)), e["Contraluz"]), c, co[3])
    c = g.vm("SCALE", c, esc=g.suma(1, g.por(ru, e["Mancha"]))); g.sale(Color=("C", c), Luz=("F", luz)); _c["f"] = g.t; return g.t


def nodo_figura(g, color, **aj):
    """Pone en el árbol g un color de la gama con luz de figura; devuelve las salidas (Color, Luz)."""
    t = tonos(color); s = g.grupo(gama.grupo_tonos(), **t); q = dict(Sombra=s["Sombra"], Medio=s["Medio"], Sol=t["Color"], Claro=s["Claro"]); q.update(aj); return g.grupo(grupo_figura(), **q)


def _sale(g, c): e = g.n("ShaderNodeEmission"); g.con(c, e.inputs[0]); o = g.n("ShaderNodeOutputMaterial"); g.con(e.outputs[0], o.inputs[0])


def figura(nombre, color, **aj):
    """Material de figura con un color de la gama. Los ajustes van con guion bajo: Fuerza_del_brillo=.3"""
    m = bpy.data.materials.get(nombre)
    if m: return m
    m = bpy.data.materials.new(nombre); g = G(arbol=m.node_tree); o = nodo_figura(g, color, **aj); _sale(g, o["Color"]); m.diffuse_color = lin_de(color); m["gama"] = color; return m


def plano(nombre, color, cual="Sol", oscuro=1.0):
    """Color liso, sin luz: líneas, pestañas, boca."""
    m = bpy.data.materials.get(nombre)
    if m: return m
    m = bpy.data.materials.new(nombre); g = G(arbol=m.node_tree); _sale(g, tono(color, cual, oscuro)); m.diffuse_color = tono(color, cual, oscuro); m["gama"] = color; return m


def tela(nombre, color, trama=.0024, fuerza=.10, dentro=None, claro=None, blando=.06, tinta=None, **aj):
    """Tela a tinta: tonos planos, sombra pintada de los pliegues (atributo «sombra») y trama de hilos (atributos «hilo_u» y «hilo_v», en metros). Con «dentro» sale el revés en penumbra: esa parte de la sombra, sin luz directa. «claro» = (v0, v1): entre esas alturas de «hilo_v» el sol pasa al tono claro. «blando»: medio ancho del borde de la sombra pintada. «tinta»: color de los surcos, en vez de la sombra."""
    m = bpy.data.materials.get(nombre)
    if m: return m
    m = bpy.data.materials.new(nombre); g = G(arbol=m.node_tree); at = lambda n: g.n("ShaderNodeAttribute", attribute_name=n).outputs["Fac"]; o = nodo_figura(g, color, **aj); u, v = at("hilo_u"), at("hilo_v"); f = 1 / trama
    base = g.mezcla(g.por(g.rampa(v, *claro), o["Luz"]), o["Color"], tono(color, "Claro")) if claro else o["Color"]
    c = g.mezcla(g.por(g.rampa(at("sombra"), .5 - blando, .5 + blando), .92), base, tono(tinta, "Sombra") if tinta else g.mezcla(o["Luz"], tono(color, "Sombra"), tono(color, "Medio"))); h1 = g.ruido(g.vec(g.por(u, f * .06), g.por(v, f), 0), 1); h2 = g.ruido(g.vec(g.por(u, f), g.por(v, f * .06), 5), 1); gr = g.ruido(g.vec(g.por(u, f * .5), g.por(v, f * .5), 9), 1)
    if dentro: c = g.mezcla(g.por(g.rampa(at("sombra"), .3, .7), .6), g.vm("SCALE", tono(color, "Sombra")[:3], esc=dentro * 1.25), g.vm("SCALE", tono(color, "Sombra")[:3], esc=dentro * .8))
    k = g.suma(g.suma(g.por(g.rampa(h1, .36, .64), 1), g.por(g.rampa(h2, .36, .64), 1)), g.por(gr, .8)); c = g.vm("SCALE", c, esc=g.suma(1, g.por(g.resta(k, 1.1), fuerza))); _sale(g, c); m.diffuse_color = lin_de(color); m["gama"] = color; return m


def lin_de(color): return tonos(color)["Color"]


def linea(o, color="Caoba", grosor=.0016, oscuro=.8, grupo=None):
    """Línea de contorno: casco invertido del propio objeto, del color oscuro de su material (línea de color, como en el cine)."""
    n = f"Línea {color}"; m = bpy.data.materials.get(n) or plano(n, color, "Sombra", oscuro); m.use_backface_culling = True; m.use_backface_culling_shadow = True; m.use_backface_culling_lightprobe_volume = True
    if m.name not in [x.name for x in o.data.materials if x]: o.data.materials.append(m)
    q = o.modifiers.new("Línea", "SOLIDIFY"); q.thickness = grosor; q.offset = 1; q.use_flip_normals = True; q.use_rim = False; q.use_quality_normals = True; q.material_offset = len(o.data.materials) - 1
    if grupo: q.vertex_group = grupo; q.thickness_vertex_group = .15
    return q


def sol(direccion=(-.55, -.62, .56), fuerza=SOL, blando=1.0):
    """Sol; «direccion» apunta hacia él. blando = grados de penumbra."""
    s = bpy.data.objects.new("Sol", bpy.data.lights.new("Sol", "SUN")); s.data.energy = fuerza; s.data.angle = R(blando); s.rotation_euler = Vector(direccion).to_track_quat("Z", "Y").to_euler(); bpy.context.scene.collection.objects.link(s); return s


def render(sc, ancho=1080, alto=1920, muestras=64):
    sc.render.engine = "BLENDER_EEVEE"; sc.eevee.taa_render_samples = muestras; sc.view_settings.view_transform = "Standard"; sc.view_settings.look = "None"; sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = ancho, alto, 100
    if not sc.world: sc.world = bpy.data.worlds.new("Mundo anime")
    sc.world.node_tree.nodes["Background"].inputs[1].default_value = 0; sc.render.image_settings.file_format = "PNG"; sc.render.filter_size = 1.2


def grupo_controles_pintado():
    """Tres multiplicadores por objeto (0..1) para tinta, sombra pintada y brillo pintado, gobernados desde el hueso «raiz»."""
    ombres = ("tinta", "sombra_pintada", "brillo_pintado")
    t = bpy.data.node_groups.get("Anime: controles pintado")
    if t and all(t.nodes.get(n) and t.nodes[n].type == "ATTRIBUTE" for n in ombres):
        _c["cp"] = t
        return t
    if t is not None:
        t.animation_data_clear()
        bpy.data.node_groups.remove(t)
    g = G("Anime: controles pintado")
    vals = {}
    for i, n in enumerate(ombres):
        v = g.n("ShaderNodeAttribute", name=n, label=n, attribute_type="OBJECT", attribute_name=n)
        v.location = (-220, -90 * i)
        vals[n] = v.outputs["Fac"]
    g.sale(Tinta=("F", vals["tinta"]), Sombra=("F", vals["sombra_pintada"]), Brillo=("F", vals["brillo_pintado"]))
    _c["cp"] = g.t
    return g.t


def conectar_controles_pintado(rig, objetos=None):
    """Añade en el hueso «raiz» las propiedades tinta, sombra_pintada y brillo_pintado (0 a 1) y las enlaza a los objetos."""
    gt = grupo_controles_pintado()
    rb = rig.pose.bones["raiz"]
    desc = {
        "tinta": "Intensidad de las líneas de tinta pintadas en láminas",
        "sombra_pintada": "Intensidad de las sombras de pliegues y volumen fijo en láminas",
        "brillo_pintado": "Intensidad de los brillos pintados en láminas",
    }
    for n, d in desc.items():
        if n not in rb: rb[n] = 1.0
        else: rb[n] = float(rb[n])
        rb.id_properties_ui(n).update(min=0.0, max=1.0, soft_min=0.0, soft_max=1.0, description=d)
    if objetos is None:
        objetos = [o for o in bpy.data.objects if o.type == "MESH"]
    for o in objetos:
        if o.animation_data:
            for fc in list(o.animation_data.drivers):
                if fc.data_path in ('["tinta"]', '["sombra_pintada"]', '["brillo_pintado"]'):
                    o.animation_data.drivers.remove(fc)
        for n in desc:
            o[n] = float(rb[n])
            dr = o.driver_add(f'["{n}"]').driver
            dr.type = "AVERAGE"
            var = dr.variables.new()
            var.name = "v"
            var.targets[0].id = rig
            var.targets[0].data_path = f'pose.bones["raiz"]["{n}"]'
        o.update_tag()
    rig.update_tag()
    return gt
