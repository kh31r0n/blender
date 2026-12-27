"""Hoja de modelo y comparación con las referencias.

    blender -b Jesus_anime_v3.blend --factory-startup -P hoja.py -- --carpeta construido/hoja_v3 [--parte vistas|caras|comparar]   (renders, en Blender)
    python3 hoja.py construido/hoja_v3 jesus_v3_hoja.jpg jesus_v3_comparacion.jpg                                                     (montaje, fuera de Blender)
"""
import json, os, sys
AQUI = os.path.dirname(os.path.abspath(__file__))
VISTAS = {"frente": (0, -1), "tres cuartos": (-.72, -.70), "perfil": (-1, .02), "espalda": (.25, .97), "saludo": (0, -1)}
CARAS = {"Sereno": dict(sonrisa=.25), "Compasión": dict(cejas_compasion=1, sonrisa=.6, mirada_y=-.4, ojos_abiertos=.1), "Alegría": dict(ojos_alegres=1, sonrisa=1, boca_E=.7), "Hablando": dict(boca_A=.8, cejas_arriba=.4), "Firmeza": dict(cejas_firmes=1, tristeza=.5), "Oración": dict(parpadeo=1, cejas_compasion=.4)}
COLORES = (("Piel", "Piel trigueña"), ("Pelo", "Castaño"), ("Barba", "Castaño barba"), ("Túnica", "Lino crudo"), ("Manto", "Manto teja"), ("Cuerda", "Cuerda de yute"), ("Cuero", "Cuero curtido"), ("Tinta", "Tinta sepia"), ("Iris", "Miel de iris"))
TONOS = ("Sombra", "Medio", "Sol", "Claro")


def renders(car, parte):
    sys.path[:0] = [AQUI, os.path.join(AQUI, "medidas")]; import bpy; from mathutils import Vector; import jesus as J, tema_anime as T, comparar_cara as CC, comparar_cuerpo as CU
    os.makedirs(car, exist_ok=True); sc = bpy.context.scene; r = bpy.data.objects["Esqueleto de Jesús"]; T.render(sc, 520, 1000, 32); sc.render.film_transparent = True; c = bpy.data.objects.new("cámara", bpy.data.cameras.new("c")); sc.collection.objects.link(c); sc.camera = c
    def guarda(n): sc.render.filepath = os.path.join(car, n + ".png"); bpy.ops.render.render(write_still=True)
    def toma(n, d, cen, dist, lente): c.data.lens = lente; c.location = Vector(cen) + Vector((d[0], d[1], .08)).normalized() * dist; c.rotation_euler = (Vector(cen) - c.location).to_track_quat("-Z", "Y").to_euler(); guarda(n)
    if parte in (None, "vistas"):
        for n, d in VISTAS.items(): J.poner(r, "Saludo" if n == "saludo" else "Con el manto", sonrisa=.25 if n == "saludo" else 0); toma("v " + n, d, (0, .02, .86), 6.4, 118)
    if parte in (None, "caras"):
        sc.render.resolution_x = sc.render.resolution_y = 560
        for n, k in CARAS.items(): J.poner(r, "Con el manto", **k); toma("c " + n, (-.30, -1), (0, 0, 1.56), 1.9, 142)
    if parte in (None, "comparar"):
        J.poner(r, "Con el manto"); CU.camara(180, 40, 520, 1100, 1.5); guarda("k cuerpo"); b = r.pose.bones["cabeza"]; D = b.matrix @ b.bone.matrix_local.inverted()
        c.data.shift_x = c.data.shift_y = 0
        for v in "FAB": CC.camara(v, 2); bpy.context.view_layer.update(); c.matrix_world = D @ c.matrix_world; guarda("k " + v)
    h = lambda c: "#" + "".join(f"{round(255 * min(1, 12.92 * x if x <= .0031308 else 1.055 * x ** (1 / 2.4) - .055)):02X}" for x in c[:3]); json.dump({g: [h(T.tono(g, q)) for q in TONOS] for _, g in COLORES}, open(os.path.join(car, f"colores.{parte}.json"), "w"), ensure_ascii=False)


def letra(t):
    from PIL import ImageFont
    for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/dejavu/DejaVuSans.ttf"):
        if os.path.exists(p): return ImageFont.truetype(p, t)
    return ImageFont.load_default(t)


def montaje(car, sal, comp):
    from PIL import Image, ImageDraw; a = lambda n: Image.open(os.path.join(car, n + ".png")).convert("RGBA"); tx = "#43291C"
    W, H = 2500, 1690; im = Image.new("RGB", (W, H), "#EFE6D6"); d = ImageDraw.Draw(im); d.rectangle((0, 1010, W, H), fill="#DCCFB8")
    for i, n in enumerate(VISTAS): q = a("v " + n); im.paste(q, (-10 + i * 500, 0), q); d.text((250 + i * 500, 985), n.capitalize(), fill=tx, font=letra(22), anchor="mm")
    for i, n in enumerate(CARAS): q = a("c " + n).resize((410, 410), Image.LANCZOS); im.paste(q, (8 + i * 414, 1012), q); d.rectangle((8 + i * 414, 1422, 418 + i * 414, 1462), fill="#DCCFB8"); d.text((213 + i * 414, 1443), n, fill=tx, font=letra(22), anchor="mm")
    co = json.load(open(os.path.join(car, "colores.vistas.json")))
    for i, (u, g) in enumerate(COLORES):
        x = 30 + i * 273
        for j, h in enumerate(co[g]): d.rectangle((x + j * 60, 1490, x + j * 60 + 60, 1580), fill=h)
        d.text((x, 1594), u, fill=tx, font=letra(22)); d.text((x, 1626), g, fill="#7D553D", font=letra(18))
    im.save(sal, quality=92)
    # comparación: cada referencia junto a la misma vista en 3D
    b = lambda q, f: Image.alpha_composite(Image.new("RGBA", q.size, f), q).convert("RGB"); cu = Image.open(os.path.join(AQUI, "referencia/jesus_cuerpo.jpg")).convert("RGB").crop((180, 40, 700, 1140)).resize((780, 1650), Image.LANCZOS); tr = Image.open(os.path.join(AQUI, "referencia/jesus_cara_tres_vistas.jpg")).convert("RGB"); w = 1614
    ca = Image.new("RGB", (w, 604), "#EFE6D6")
    for v, (x0, y0, an, al) in {"F": (3, 0, 533, 604), "A": (543, 0, 510, 604), "B": (1082, 0, 531, 604)}.items(): ca.paste(b(a("k " + v), "#CCDEED").resize((an, al), Image.LANCZOS), (x0 - 3, 0))
    k = 1.32; tr = tr.crop((3, 0, 3 + w, 604)).resize((round(w * k), round(604 * k)), Image.LANCZOS); ca = ca.resize(tr.size, Image.LANCZOS); im = Image.new("RGB", (780 * 2 + 20 + 20 + tr.width, 1700), "#EFE6D6"); d = ImageDraw.Draw(im); cu3 = b(a("k cuerpo"), "#9ECCED"); im.paste(cu, (0, 50)); im.paste(cu3.resize((780, 1650), Image.LANCZOS), (790, 50)); im.paste(tr, (1600, 50)); im.paste(ca, (1600, 50 + tr.height + 50))
    for x, y, t in ((390, 26, "Tu imagen"), (1180, 26, "Modelo 3D"), (1600 + tr.width // 2, 26, "Tu imagen"), (1600 + tr.width // 2, 50 + tr.height + 26, "Modelo 3D, con las mismas cámaras")): d.text((x, y), t, fill=tx, font=letra(26), anchor="mm")
    im.save(comp, quality=92)


if __name__ == "__main__":
    if "--carpeta" in sys.argv: renders(os.path.abspath(sys.argv[sys.argv.index("--carpeta") + 1]), sys.argv[sys.argv.index("--parte") + 1] if "--parte" in sys.argv else None)
    else: montaje(*sys.argv[1:4])
