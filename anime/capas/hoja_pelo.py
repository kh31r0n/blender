"""Lámina de comparación de la cabeza con pelo, barba y cejas: cada dibujo arriba y el modelo, desde la misma cámara, debajo.

    blender -b --factory-startup -P capas/hoja_pelo.py -- Jesus_cabeza.blend carpeta FAB
    python3 -I capas/hoja_pelo.py carpeta jesus_cabeza_comparacion.jpg
"""
import os, re, sys
AQUI = os.path.dirname(os.path.abspath(__file__)); ANIME = os.path.dirname(AQUI); FONDO = (204, 222, 237)


def renders(blend, sal, vistas):
    sys.path[:0] = [AQUI]; import bpy, vistas as V
    bpy.ops.wm.open_mainfile(filepath=os.path.abspath(blend)); sc = bpy.context.scene; sc.render.film_transparent = True; sc.eevee.taa_render_samples = 32
    for v in vistas: V.camara(v, 1 if v == "P" else 2); bpy.context.view_layer.update(); sc.render.filepath = os.path.join(os.path.abspath(sal), v + ".png"); bpy.ops.render.render(write_still=True)


def componer(sal, jpg):
    import ast; from PIL import Image, ImageDraw, ImageFont
    HOJA = ast.literal_eval(re.search(r"^HOJA = (.*)$", open(os.path.join(AQUI, "vistas.py")).read(), re.M)[1]); f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 34); filas = []
    for vs in ("FAB", "CNDP"):
        L = []
        for v in vs:
            n, (x0, y0, w, h) = HOJA[v]; im = Image.open(os.path.join(sal, v + ".png")).convert("RGBA"); ref = Image.open(os.path.join(ANIME, f"referencia/{n}.jpg")).convert("RGB").crop((x0, y0, x0 + w, y0 + h)).resize(im.size, 3); b = Image.new("RGB", im.size, FONDO); b.paste(im, (0, 0), im); L.append((ref, b))
        H = max(a.height for a, _ in L); o = Image.new("RGB", (sum(a.width + 8 for a, _ in L), 2 * H + 10), FONDO); x = 0
        for a, b in L: o.paste(a, (x, 0)); o.paste(b, (x, H + 10)); x += a.width + 8
        d = ImageDraw.Draw(o); d.text((20, 16), "Tu dibujo", font=f, fill=(60, 32, 20)); d.text((20, H + 26), "Modelo 3D", font=f, fill=(60, 32, 20)); filas.append(o)
    W = max(o.width for o in filas); filas = [o.resize((W, round(o.height * W / o.width)), 3) for o in filas]; t = Image.new("RGB", (W, sum(o.height for o in filas) + 20), FONDO); y = 0
    for o in filas: t.paste(o, (0, y)); y += o.height + 20
    t.save(jpg, quality=92); print("HOJA", jpg, t.size)


if __name__ == "__main__":
    if "--" in sys.argv: renders(*sys.argv[sys.argv.index("--") + 1:][:3])
    else: componer(*sys.argv[1:3])
