"""Lámina de comparación de la cabeza calva: el dibujo arriba, el modelo debajo y otras vistas.

    blender -b --factory-startup -P capas/hoja.py -- Jesus_calvo.blend carpeta
    python3 -I capas/hoja.py carpeta jesus_calvo_comparacion.jpg
"""
import math, os, sys
AQUI = os.path.dirname(os.path.abspath(__file__)); ANIME = os.path.dirname(AQUI)
OTRAS = (("Perfil derecho", -90), ("Perfil izquierdo", 90), ("Espalda", 180), ("Tres cuartos por detrás", -140), ("Giro de 20°", 20)); FONDO = (204, 222, 237)


def renders(blend, sal):
    sys.path[:0] = [ANIME, os.path.join(ANIME, "medidas")]; import bpy, comparar_cara as CC; from mathutils import Matrix, Vector
    bpy.ops.wm.open_mainfile(filepath=os.path.abspath(blend)); sc = bpy.context.scene; sc.render.film_transparent = True; sc.eevee.taa_render_samples = 32
    def foto(n): bpy.context.view_layer.update(); sc.render.filepath = os.path.join(os.path.abspath(sal), n + ".png"); bpy.ops.render.render(write_still=True)
    for v in "FAB": CC.camara(v, 3); foto(v)
    c = sc.camera; c.data.ortho_scale = .40; sc.render.resolution_x = sc.render.resolution_y = 1200
    for i, (_, az) in enumerate(OTRAS): a = math.radians(az); d = Vector((math.sin(a), -math.cos(a), 0)); c.matrix_world = Matrix.Translation(Vector((0, -.03, 1.51)) + d * 3) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4(); foto(f"v{i}")


def componer(sal, jpg):
    from PIL import Image, ImageDraw, ImageFont
    V = {"F": (3, 0, 533, 604), "A": (543, 0, 510, 604), "B": (1082, 0, 531, 604)}; ref = Image.open(os.path.join(ANIME, "referencia/capa_calva.jpg")).convert("RGB"); f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 34); o = Image.new("RGB", (3190, 1220 * 2 + 860), FONDO); d = ImageDraw.Draw(o); x = 0
    for v in "FAB":
        x0, y0, w, h = V[v]; o.paste(ref.crop((x0, y0, x0 + w, y0 + h)).resize((w * 2, h * 2), 3), (x, 0)); im = Image.open(os.path.join(sal, v + ".png")).convert("RGBA").resize((w * 2, h * 2), 3); o.paste(im, (x, 1220), im); x += w * 2 + 10
    d.text((24, 20), "Tu dibujo", font=f, fill=(60, 32, 20)); d.text((24, 1240), "Modelo 3D", font=f, fill=(60, 32, 20))
    for i, (t, _) in enumerate(OTRAS): im = Image.open(os.path.join(sal, f"v{i}.png")).convert("RGBA").resize((800, 800), 3).crop((82, 0, 718, 800)); o.paste(im, (636 * i, 2500), im); d.text((636 * i + 24, 2450), t, font=f, fill=(60, 32, 20))
    o.save(jpg, quality=93); print("HOJA", jpg, o.size)


if __name__ == "__main__":
    if "--" in sys.argv: renders(*sys.argv[sys.argv.index("--") + 1:][:2])
    else: componer(*sys.argv[1:3])
