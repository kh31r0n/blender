"""Las cuatro vistas de la cabeza de un personaje (frente, tres cuartos, perfil y espalda) con la cámara que esperan calco_cabeza.py y dibujo_cabeza.py. Es el primer paso para llevar una hoja de cabeza nueva al modelo.

    blender -b --factory-startup X.blend -P cabeza_vistas.py -- nombre carpeta      -> carpeta/r_<nombre>_{0..3}.png

El personaje se construye antes sin «dibujo» en su ficha.
"""
import math, os, sys
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, AQUI)
import papel as L, faenas as FA
import bpy
from mathutils import Vector

nombre, T = sys.argv[sys.argv.index("--") + 1:][:2]; sc = bpy.context.scene; r = next(o for o in bpy.data.objects if o.type == "ARMATURE"); r.delta_location.z = 0; FA.poner(r, "Lámina"); sc.render.film_transparent = True; sc.render.image_settings.color_mode = "RGBA"; sc.eevee.taa_render_samples = 16; sc.render.resolution_x = sc.render.resolution_y = 640; sc.render.resolution_percentage = 100
c = bpy.data.objects.new("Vista de la cabeza", bpy.data.cameras.new("Vista de la cabeza")); sc.collection.objects.link(c); sc.camera = c; c.data.type = "ORTHO"; c.data.ortho_scale = .44
for i, g in enumerate((0, -38, 90, 180)): d = Vector((-math.sin(math.radians(g)), -math.cos(math.radians(g)), 0)); c.location = Vector((0, -.03, 1.57)) + d * 5; c.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler(); sc.render.filepath = os.path.join(os.path.abspath(T), f"r_{nombre}_{i}.png"); bpy.ops.render.render(write_still=True)
