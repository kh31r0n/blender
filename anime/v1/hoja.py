"""Hoja de modelo de Jesús: cuatro vistas, seis expresiones y los colores que usa.

    blender -b Jesus_anime.blend -P hoja.py -- --carpeta construido/hoja      (renders, en Blender)
    python3 hoja.py construido/hoja jesus_hoja.jpg                            (montaje, fuera de Blender)
"""
import math, os, sys
VISTAS = {"frente": (0, -1), "tres cuartos": (-.72, -.70), "perfil": (-1, .02), "espalda": (.25, .97)}
CARAS = {"Sereno": dict(sonrisa=.25), "Compasión": dict(cejas_compasion=1, sonrisa=.6, mirada_y=-.4, ojos_abiertos=.1), "Alegría": dict(ojos_alegres=1, sonrisa=1, boca_E=.7), "Hablando": dict(boca_A=.8, cejas_arriba=.4), "Firmeza": dict(cejas_firmes=1, tristeza=.5), "Oración": dict(parpadeo=1, cejas_compasion=.4)}
COLORES = (("Piel", "Durazno"), ("Pelo y barba", "Caoba"), ("Túnica", "Crema casa"), ("Manto", "Tronco rojizo"), ("Correas", "Barro viejo"), ("Suela", "Madera de portón"), ("Rebote", "Lavanda"))


def renders(car):
    import bpy; from mathutils import Vector; sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]; import json, jesus as J, tema_anime as T
    os.makedirs(car, exist_ok=True); sc = bpy.context.scene; r = bpy.data.objects["Esqueleto de Jesús"]; c = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(c); sc.camera = c; T.render(sc, 520, 1000, 32); sc.render.film_transparent = True
    def toma(n, d, cen, dist, lente): c.data.lens = lente; c.location = Vector(cen) + Vector((d[0], d[1], .06)).normalized() * dist; c.rotation_euler = (Vector(cen) - c.location).to_track_quat("-Z", "Y").to_euler(); sc.render.filepath = os.path.join(car, n + ".png"); bpy.ops.render.render(write_still=True)
    J.poner(r, "De pie", sonrisa=.3, cejas_compasion=.2); [toma("v " + n, d, (0, -.02, .87), 6.4, 118) for n, d in VISTAS.items()]; sc.render.resolution_x = sc.render.resolution_y = 420
    for n, k in CARAS.items(): J.poner(r, "De pie", **k); toma("c " + n, (-.22, -1), (0, -.01, 1.59), 1.9, 150)
    h = lambda c: "#" + "".join(f"{round(255 * min(1, 12.92 * x if x <= .0031308 else 1.055 * x ** (1 / 2.4) - .055)):02X}" for x in c[:3]); json.dump({n: [h(T.tono(g, q)) for q in ("Sombra", "Medio", "Sol")] for _, g in COLORES for n in (g,)}, open(os.path.join(car, "colores.json"), "w"), ensure_ascii=False)


def montaje(car, sal):
    import json; from PIL import Image, ImageDraw, ImageFont
    def f(t):
        for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/dejavu/DejaVuSans.ttf"):
            if os.path.exists(p): return ImageFont.truetype(p, t)
        return ImageFont.load_default(t)
    W, H = 2100, 1720; im = Image.new("RGB", (W, H), "#F7E2C9"); d = ImageDraw.Draw(im); tx = "#4A2118"; a = lambda n: Image.open(os.path.join(car, n + ".png")).convert("RGBA")
    d.rectangle((0, 1010, W, H), fill="#EBD3B6")
    for i, n in enumerate(VISTAS): q = a("v " + n); im.paste(q, (5 + i * 522, 0), q); d.text((265 + i * 522, 990), n.capitalize(), fill=tx, font=f(22), anchor="mm")
    for i, n in enumerate(CARAS): q = a("c " + n).resize((345, 345), Image.LANCZOS); im.paste(q, (8 + i * 348, 1035), q); d.text((180 + i * 348, 1405), n, fill=tx, font=f(22), anchor="mm")
    co = json.load(open(os.path.join(car, "colores.json")))
    for i, (u, g) in enumerate(COLORES):
        x = 60 + i * 285
        for j, h in enumerate(co[g]): d.rectangle((x + j * 78, 1470, x + j * 78 + 78, 1570), fill=h)
        d.text((x, 1592), u, fill=tx, font=f(22)); d.text((x, 1622), g, fill="#7E4C2D", font=f(18))
    im.save(sal, quality=92)


if __name__ == "__main__":
    if "--carpeta" in sys.argv: renders(os.path.abspath(sys.argv[sys.argv.index("--carpeta") + 1]))
    else: montaje(sys.argv[1], sys.argv[2])
