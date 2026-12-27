"""Escena de ejemplo con los materiales de relieve (teja, adoquín, corteza y roca) y sol de tarde de lado.

    blender -b --factory-startup -P escena_ejemplo.py -- --lib Materiales_pintados.blend --salida ejemplo_escena_relieve.jpg
        [--blend Ejemplo_escena.blend] [--ancho 1080] [--muestras 64] [--pincelada 0]
"""
import math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh
from mathutils import Vector
from retratos import arg, caja, esferas, tira, torno, malla

R = math.radians; r = random.Random(5)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.preferences.filepaths.save_version = 0
    with bpy.data.libraries.load(os.path.abspath(arg("lib")), link=False) as (a, b): b.materials = a.materials; b.worlds = ["Cielo de verano"]
    M, sc = bpy.data.materials, bpy.context.scene

    def variante(m, nombre, **v):
        """Copia de un material con otros valores; el original de la biblioteca no se toca."""
        c = M[m].copy(); c.name = nombre
        if c.asset_data: c.asset_clear()
        for k, x in v.items(): c.node_tree.nodes["Controles"].inputs[k.replace("_", " ")].default_value = x
        return nombre

    def pon(o, m, loc=(0, 0, 0), rot=(0, 0, 0)):
        if not o.data.materials: o.data.materials.append(M[m])
        o.location = loc; o.rotation_euler = [R(x) for x in rot]; return o

    calle = variante("Adoquín", "Adoquín de la calle", Sol_entre_hojas=.25); pared = variante("Yeso cal blanca", "Cal con poca rama", Sol_entre_hojas=.0)
    tronco = variante("Corteza soleada", "Corteza limpia", Sol_entre_hojas=.2); hueco = variante("Pizarra", "Interior oscuro", Polvo_de_tiza=0.0, Claridad=.35)
    monte = variante("Roca de acantilado", "Acantilado lejano", Escala=.22); ladera = variante("Hierba al óleo", "Hierba lejana", Escala=.3); viga = variante("Madera oscura", "Madera de viga", Giro_del_dibujo=R(90), Escala=.5)
    # suelo, mar y acantilado
    pon(caja("calle", 26, 14.6, .2, 0), calle, (0, -6.2, -.1)); pon(caja("escalon", 5.4, .55, .16, .03), "Tablas de muelle", (-3.0, .85, .08))
    pon(tira("mar", lambda u, v: ((u - .5) * 160, v * 120, 0), 2, 2), "Mar turquesa", (10, 1.2, -.7))
    pon(esferas("acantilado", [(0, 0, 0, 7), (7, 2, 1, 8), (-6, -1, -2.5, 4.5), (15, 3, 2, 9)], .35), monte, (24, 62, 0)); pon(esferas("cima", [(0, 0, 0, 6.6), (7, 2, 1.2, 7.6), (15, 3, 2.2, 8.7)], .35), ladera, (24, 61.6, 1.1))
    # muro de piedra con musgo
    pon(caja("muro", 9.5, .5, 1.0, .07), "Roca con musgo", (4.7, 1.0, .5)); pon(caja("albardilla", 9.7, .66, .12, .04), "Yeso crema", (4.7, 1.0, 1.06))
    # casa blanca
    pon(caja("casa", 5.2, 3.6, 4.3, .02), pared, (-3.0, 2.9, 2.15)); pon(caja("tejado", 5.9, 3.0, .12, .03), "Teja de barro", (-3.0, 2.0, 5.02), (33, 0, 0)); pon(caja("porche", 5.6, 1.5, .1, .03), "Teja de barro", (-3.0, .55, 2.72), (30, 0, 0))
    for x in (-5.6, -.4): pon(caja("viga", .14, .14, 2.35, .02), viga, (x, .0, 1.17))
    pon(caja("dintel", 5.5, .14, .16, .02), "Madera oscura", (-3.0, .0, 2.33))
    for x, m, w in ((-1.55, "Madera pintada roja", .56), (-.98, "Madera pintada roja", .56), (-4.35, "Madera pintada azul", 1.3)): pon(caja("puerta", w, .1, 2.0, .01), m, (x, 1.08, 1.12))
    for x in (-4.3, -1.6):
        pon(caja("hueco", .62, .05, 1.0, 0), hueco, (x, 1.09, 3.5)); pon(caja("alfeizar", 1.0, .2, .08, .02), "Yeso crema", (x, 1.05, 2.96))
        for d in (-.53, .53): pon(caja("contraventana", .44, .08, 1.02, .01), "Madera pintada azul", (x + d, 1.05, 3.5))
    # casa amarilla con teja azul
    pon(caja("casa2", 5.4, 3.6, 8, .02), "Yeso amarillo sol", (-5.6, 9.2, 4)); pon(caja("tejado2", 6.0, 3.2, .12, .03), "Teja azul", (-5.6, 8.2, 8.55), (33, 0, 0)); pon(caja("ventana2", 1.1, .08, 1.1, .01), "Madera pintada verde", (-4.3, 7.38, 7.0))
    # tarjetas de hojas y flores
    base = {}
    def mata(x, y, z, rad, n, mat, t, ach=1.0):
        if mat not in base: base[mat] = tira("base " + mat, lambda u, v: (u - .5, v - .5, 0), 1, 1); base[mat].data.materials.append(M[mat]); base[mat].hide_render = True
        for _ in range(n):
            d = Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 1))).normalized(); o = bpy.data.objects.new("hoja", base[mat].data); sc.collection.objects.link(o); o.location = Vector((x, y, z)) + Vector((d.x, d.y, d.z * ach)) * rad * r.uniform(.6, 1)
            o.rotation_euler = (d + Vector((r.gauss(0, .4), r.gauss(0, .4), r.gauss(0, .4)))).to_track_quat("Z", "Y").to_euler(); o.scale = (t * r.uniform(.7, 1.2),) * 3
    pot = [(0.001, 0), (.18, 0), (.27, .4), (.33, .4), (.33, .51), (.27, .51), (.25, .42), (.001, .4)]
    for x, y, fl in ((-2.55, .75, 40), (-5.25, .7, 40), (.3, .35, 30)):
        z = .16 if y > .5 else 0; pon(torno("maceta", pot), "Terracota", (x, y, z)); mata(x, y, z + .78, .36, 75, "Hojas sueltas", .26); mata(x, y, z + .82, .39, fl, "Flores sueltas", .17)
    for i in range(6): mata(-5.7 + i * .32, .2 + .1 * math.sin(i * 2), 2.62 + .05 * i, .3, 34, "Hojas sueltas", .28); mata(-5.7 + i * .32, .05, 2.62 + .05 * i, .33, 11, "Flores sueltas", .17)
    # árbol cerca de la cámara
    def rad(z): return .36 - .03 * z + .32 * max(0, .8 - z) ** 1.6
    pon(torno("tronco", [(rad(z * .1), z * .1) for z in range(58)], 96), tronco, (2.75, -.9, 0), (2, 4, 0))
    pon(torno("rama", [(.17 - .03 * z * .1, z * .1) for z in range(24)]), tronco, (2.95, -.95, 3.6), (0, 48, 10)); pon(torno("rama2", [(.15 - .03 * z * .1, z * .1) for z in range(22)]), tronco, (2.9, -.9, 3.9), (0, -46, 0))
    pon(esferas("copa", [(0, 0, 0, 1.45), (1.6, .1, -.4, 1.15), (-1.5, -.1, -.3, 1.1), (.4, -.5, .9, 1.1), (-.8, .3, 1.0, 1.0), (2.6, .1, -.9, .8)], .06), "Follaje lima", (3.2, -.8, 6.2))
    for _ in range(170):
        d = Vector((r.gauss(0, 1), r.gauss(0, .6), r.gauss(0, 1))).normalized(); mata(3.4 + d.x * 2.6, -.8 + d.y * 1.4, 6.05 + d.z * 1.55, .3, 5, "Hojas sueltas", .42)
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=64, v_segments=32, radius=.3); pon(malla("pelota", bm), "Pelota de playa", (1.0, -1.9, .3), (32, 20, 30))
    # sol de tarde, de lado: es lo que descubre el relieve
    s = bpy.data.objects.new("Sol", bpy.data.lights.new("Sol", "SUN")); s.data.energy = 4.6; s.data.angle = .009; s.data.color = (1, .93, .8); s.rotation_euler = Vector((-.64, .60, -.48)).to_track_quat("-Z", "Y").to_euler(); sc.collection.objects.link(s)
    c = bpy.data.objects.new("Camara", bpy.data.cameras.new("Camara")); c.data.sensor_fit = "VERTICAL"; c.data.sensor_height = 36; c.data.lens = 23.5; c.location = (-.55, -8.4, 1.95); c.rotation_euler = (R(95), 0, R(1.5)); sc.collection.objects.link(c); sc.camera = c
    sc.world = bpy.data.worlds["Cielo de verano"]; sc.render.engine = "BLENDER_EEVEE"; sc.eevee.taa_render_samples = int(arg("muestras", "64")); sc.eevee.use_raytracing = True; sc.view_settings.view_transform = "Standard"
    w = int(arg("ancho", "1080")); sc.render.resolution_x, sc.render.resolution_y = w, round(w * 1.48); sc.render.image_settings.file_format = "JPEG"; sc.render.image_settings.quality = 93
    bpy.data.node_groups["MP Control global"].nodes["Pincelada global"].outputs[0].default_value = float(arg("pincelada", "0"))
    if arg("blend"): bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(arg("blend")), compress=True)
    sc.render.filepath = os.path.abspath(arg("salida")); bpy.ops.render.render(write_still=True); print("ESCENA", sc.render.filepath)


if __name__ == "__main__": main()
