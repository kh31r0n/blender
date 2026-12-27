"""Láminas de un personaje: vistas, cara, poses, caminata y comparación con las referencias.

    blender -b --factory-startup X.blend -P hoja_personaje.py -- --carpeta T --parte vistas|poses|andar|caras|hojas   (renders)
    python3 -I hoja_personaje.py hoja|comparacion|poses|reutilizacion T[,T2] salida.jpg                        (montaje, con PIL)
"""
import math, os, sys
AQUI = os.path.dirname(os.path.abspath(__file__)); FONDO, TINTA = "#c3cad0", "#1c2126"
GESTOS = [("Media sonrisa", dict(media_sonrisa=1, cejas_arriba=.3)), ("Furia", dict(entrecejo=1, cejas_firmes=1, boca_E=.9)), ("Sorpresa", dict(ojos_abiertos=1, cejas_arriba=1, boca_O=.7)), ("Mirada de lado", dict(mirada_x=-1, media_sonrisa=.5))]
POSES = ["De pie", "Mano en la solapa", "Brazos cruzados", "Señalar"]


def renders():
    sys.path.insert(0, AQUI); import bpy; from mathutils import Vector; import lamina as L, movimientos as MV, base as B, craneo as CR, personaje as PE
    a = sys.argv[sys.argv.index("--") + 1:]; arg = lambda k: a[a.index("--" + k) + 1]; T, parte = arg("carpeta"), arg("parte"); sc = bpy.context.scene; r = next(o for o in bpy.data.objects if o.type == "ARMATURE"); sc.render.film_transparent = True; sc.eevee.taa_render_samples = 32; sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGBA"
    c = L.camara("F"); sc.render.resolution_percentage = 100
    def foto(n, grados, centro, alto, w, h): d = Vector((-math.sin(math.radians(grados)), -math.cos(math.radians(grados)), 0)); c.location = Vector(centro) + d * 4; c.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler(); c.data.ortho_scale = alto * max(w, h) / h; sc.render.resolution_x, sc.render.resolution_y = w, h; sc.render.filepath = os.path.join(T, n + ".png"); bpy.ops.render.render(write_still=True)
    cara = (0, -.03, CR.CARA_Z - 20 * CR.U * PE.ESCALA); q = 560 * CR.U * PE.ESCALA
    if parte == "vistas":
        MV.poner(r, "Lámina")
        for v in "FPD": k = list(L.CAJA[v]); k[1] = 270; L.camara(v, k, 3); sc.render.filepath = os.path.join(T, f"l_{v}.png"); bpy.ops.render.render(write_still=True)
        for i, g in enumerate((0, 40, 90, 180)): foto(f"v_{i}", g, (0, 0, .865), 1.86, 700, 1500)
    if parte == "caras":
        MV.poner(r, "Lámina"); foto("c_F", 0, cara, q, 1000, 1000); foto("c_T", 45, cara, q, 1000, 1000)
        for i, (_, e) in enumerate(GESTOS): PE.expresion(r, **e); foto(f"g_{i}", 20, cara, q * .92, 600, 600)
    if parte == "hojas":
        MV.poner(r, "Lámina")
        for g in (0, 40, 180): e = .14 * q * (g == 40); foto(f"x_{g}", g, (e * math.cos(math.radians(g)), -e * math.sin(math.radians(g)), cara[2]), q, 1000, 1000)
    if parte == "poses":
        for i, n in enumerate(POSES):
            MV.poner(r, n)
            for k, g in enumerate((0, 40 if n != "Señalar" else -42)): foto(f"p_{i}_{k}", g, (-.12, -.11, .865) if n == "Señalar" and k else (0, 0, .865), 1.86, 760, 1300)
        MV.poner(r, "Mano en la solapa"); foto("cuerpo", 0, (-.008, 0, .869), 1.93, 864, 1152)
    if parte == "andar":
        for i in range(8): B.posar(r, MV.paso_caminando(i / 8)); foto(f"a_{i}", 60, (0, 0, .865), 1.80, 760, 1000)


def montaje():
    from PIL import Image, ImageDraw, ImageFont
    que, T, sal = sys.argv[1:4]; T = T.split(","); ref = os.path.join(AQUI, "referencia"); fu = lambda t, b=False: ImageFont.truetype(f"/usr/share/fonts/truetype/dejavu/DejaVuSans{'-Bold' if b else ''}.ttf", t)
    def pega(o, f, x, y, w, h): m = Image.open(f).convert("RGBA").resize((w, h), Image.LANCZOS); o.paste(m, (x, y), m)
    def nuevo(w, h): o = Image.new("RGB", (w, h), FONDO); return o, ImageDraw.Draw(o)
    def rot(d, x, y, t, k=30): d.text((x, y), t, font=fu(k, True), fill=TINTA, anchor="mm")
    P = lambda n, i=0: os.path.join(T[i], n + ".png")
    if que == "hoja":
        o, d = nuevo(3400, 1640)
        for i, n in enumerate(("Frente", "Tres cuartos", "Perfil", "Espalda")): pega(o, P(f"v_{i}"), 20 + i * 520, 90, 630, 1350); rot(d, 20 + i * 520 + 315, 1500, n)
        pega(o, P("c_F"), 2240, 40, 720, 720); pega(o, P("c_T"), 2780, 40, 720, 720)
        for i, (n, _) in enumerate(GESTOS): x = 2260 + (i % 2) * 560; y = 790 + (i // 2) * 420; pega(o, P(f"g_{i}"), x + 80, y, 380, 380); rot(d, x + 270, y + 398, n, 24)
    if que == "comparacion":   # T: carpeta del personaje, carpeta del calvo. Las cabezas van en píxeles de cara; el cuerpo, en los de la lámina
        im = lambda n: Image.open(os.path.join(ref, n)).convert("RGB"); ca, pe, tr = im("antagonista_calvo.jpeg"), im("antagonista_pelo.png"), im("antagonista_traje.png"); k, l, n = 394 / 1900, 520, 5; o, d = nuevo(n * l + 40, 2 * l + 1440); rot(d, o.width // 2, 32, "Arriba, tus hojas; debajo, el modelo 3D", 30)
        for i, (nom, (x, y, e), f, t) in enumerate((("Sin pelo", (908 + 543 * k, 442 + 578 * k, 2.163 * k), "x_0", 1), ("", (908 + 1530 * k, 442 + 585 * k, 2.163 * k), "x_40", 1), ("Con pelo y barba", (908 + 539 * k, 76 + 640 * k, 2.11 * k), "x_0", 0), ("", (908 + 1555 * k, 76 + 650 * k, 2.11 * k), "x_40", 0))):
            q = 560 / l; o.paste(ca.transform((l, l), Image.AFFINE, (q * e, 0, x - 280 * e, 0, q * e, y - 260 * e), Image.BICUBIC), (i * (l + 10), 60)); pega(o, P(f, t), i * (l + 10), 70 + l, l, l)
        X = 4 * (l + 10); o.paste(pe.crop((390, 586, 692, 888)).resize((l, l), Image.LANCZOS), (X, 60)); m = Image.open(P("x_180")).convert("RGBA"); z = m.width / 560; m = m.crop([round(v * z) for v in (84, 5, 476, 397)]).resize((l, l), Image.LANCZOS); o.paste(m, (X, 70 + l), m)
        y0, al = 2 * l + 130, 1220; rot(d, 620, y0 - 24, "El traje: tu hoja", 30); rot(d, 1340 + 620, y0 - 24, "El traje: modelo 3D", 30); x = 0
        for v, (a, b, dx, dy) in {"F": (20, 250, 5, -239), "P": (474, 616, -3, -241), "D": (615, 845, -4, -239)}.items():
            w = (b - a) * 2; o.paste(tr.crop((a + dx, 365 + dy, b + dx, 975 + dy)).resize((w, al), Image.LANCZOS), (x + 18, y0)); m = Image.open(P(f"l_{v}")).convert("RGBA"); z = m.width / (b - a); m = m.crop((0, round(95 * z), m.width, m.height)).resize((w, al), Image.LANCZOS); o.paste(m, (x + 1358, y0), m); x += w
        o = o.crop((0, 0, o.width, y0 + al + 20))
    if que == "poses":
        o, d = nuevo(3560, 1750)
        for i, n in enumerate(POSES):
            for j in (0, 1): pega(o, P(f"p_{i}_{j}"), i * 850 - 60 + j * (400 if i < 3 else 500), 20, 570, 975)
            rot(d, i * 850 + 425, 1030, n)
        for i in range(8): pega(o, P(f"a_{i}"), i * 445 - 25, 1070, 475, 625)
        rot(d, 1780, 1715, "Caminar: un ciclo en ocho momentos")
    if que == "reutilizacion":
        o, d = nuevo(3300, 1500)
        for i in range(len(T)):
            pega(o, P("c_T", i), i * 1650 - 10, 60, 640, 640); pega(o, P("c_F", i), i * 1650 - 10, 740, 640, 640)
            for j, n in enumerate((1, 2)): pega(o, P(f"p_{n}_0", i), i * 1650 + 480 + j * 520, 60, 760, 1300)
        rot(d, 825, 1440, "Antagonista"); rot(d, 2475, 1440, "Ejemplo: mismas piezas, otra ficha")
    o.save(sal, quality=92); print("LÁMINA", os.path.basename(sal), o.size)


if __name__ == "__main__": renders() if "bpy" in sys.modules or "--" in sys.argv else montaje()
