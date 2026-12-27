"""Láminas de una mujer: comparación con las hojas, vistas, caras, poses y caminata.

    blender -b --factory-startup X.blend -P hoja_mujer.py -- --carpeta T --parte lam_m|lam_s|cabezas|vistas|caras|poses_m|poses_s|andar_m|andar_s       (renders)
    python3 -I hoja_mujer.py comparacion|hoja|poses|reutilizacion T[,T2] salida.jpg                                                                      (montaje, con PIL)
"""
import math, os, sys
AQUI = os.path.dirname(os.path.abspath(__file__)); FONDO, TINTA = "#cfd2d4", "#1c2126"
GESTOS = [("Sonrisa", dict(sonrisa=.9, cejas_arriba=.25)), ("Pena", dict(cejas_compasion=1, tristeza=.8, mirada_y=-.5)), ("Ojos cerrados", dict(parpadeo=1, sonrisa=.35)), ("Hablar", dict(boca_A=.6, cejas_arriba=.3)), ("Sorpresa", dict(ojos_abiertos=1, cejas_arriba=1, boca_O=.7)), ("Mirada de lado", dict(mirada_x=-1, sonrisa=.3))]
POSES = ["De pie", "Manos al corazón", "Orar", "Tender la mano"]
CARA_U = .0006   # metros por píxel de cara


def renders():
    sys.path.insert(0, AQUI); import bpy; from mathutils import Vector; import hojas as H, movimientos_mujer as MM, cuerpo_mujer as CM, mujer as MU, rostro_mujer as RM
    a = sys.argv[sys.argv.index("--") + 1:]; arg = lambda k: a[a.index("--" + k) + 1]; T, parte = arg("carpeta"), arg("parte"); sc = bpy.context.scene; r = next(o for o in bpy.data.objects if o.type == "ARMATURE"); sc.render.film_transparent = True; sc.eevee.taa_render_samples = 24; sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGBA"; c = H.camara("F"); sc.render.resolution_percentage = 100; q = parte[-1]
    def foto(n, grados, centro, alto, w, h): d = Vector((-math.sin(math.radians(grados)), -math.cos(math.radians(grados)), 0)); c.location = Vector(centro) + d * 4; c.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler(); c.data.ortho_scale = alto * max(w, h) / h; sc.render.resolution_x, sc.render.resolution_y = w, h; sc.render.filepath = os.path.join(T, n + ".png"); bpy.ops.render.render(write_still=True)
    if parte in ("lam_m", "lam_s"):
        MU.con_manto(r, q == "m"); MM.poner(r, "Lámina")
        for v in "FPD": H.camara(v, None, 3); sc.render.filepath = os.path.join(T, f"l{q}_{v}.png"); bpy.ops.render.render(write_still=True)
    if parte == "cabezas":   # el mismo encuadre que referencia/maria_pelo_cejas.jpeg: 260 × 460 píxeles de la hoja
        MU.con_manto(r, 0); MM.poner(r, "Lámina"); u = CARA_U * 1.911; y0, z = RM.ORIGEN[1], RM.ORIGEN[2] - ((185 + 230 - 400) * 1.911 + 180) * CARA_U
        for n, g, y in (("F", 0, 0), ("T", -32, y0 + .075), ("P", -90, y0 + CARA_U * 160), ("D", 180, 0), ("TD", 148, y0 + .09)): foto(f"h_{n}", g, (0, y, z), 460 * u, 520, 920)
    if parte == "vistas":
        MM.poner(r, "Lámina")
        for m in (1, 0):
            MU.con_manto(r, m)
            for i, g in enumerate((0, -40, -90, 180)): foto(f"v{'sm'[m]}_{i}", g, (0, 0, .82), 1.76, 700, 1300)
    if parte == "caras":
        MU.con_manto(r, 0); MM.poner(r, "Lámina"); foto("c_F", 0, (0, -.03, 1.475), .40, 900, 900); foto("c_T", -38, (0, -.03, 1.475), .40, 900, 900)
        for i, (_, e) in enumerate(GESTOS): MU.con_manto(r, i % 2); MU.expresion(r, **e); foto(f"g_{i}", -18, (0, -.03, 1.49), .33, 560, 560)
    if parte in ("poses_m", "poses_s"):
        MU.con_manto(r, q == "m")
        for i, n in enumerate(POSES):
            MM.poner(r, n, **({"parpadeo": .85} if n == "Orar" else {"sonrisa": .4}))
            for k, g in enumerate((0, -42)): foto(f"p{q}_{i}_{k}", g, (0, -.04 * (k and n == "Tender la mano") * 2, .82), 1.76, 640, 1000)
    if parte in ("andar_m", "andar_s"):
        MU.con_manto(r, q == "m"); m = MM.medidas(r)
        for i in range(8): CM.posar(r, MM.paso_caminando(i / 8, m)); foto(f"a{q}_{i}", -62 if q == "m" else -90, (0, 0, .82), 1.76, 640, 1000)


def montaje():
    from PIL import Image, ImageDraw, ImageFont
    que, T, sal = sys.argv[1:4]; T = T.split(","); fu = lambda t: ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", t); P = lambda n, i=0: os.path.join(T[i], n + ".png"); ref = lambda n: Image.open(os.path.join(AQUI, "referencia", n + ".jpeg")).convert("RGB")
    def nuevo(w, h): o = Image.new("RGB", (w, h), FONDO); return o, ImageDraw.Draw(o)
    def pega(o, f, x, y, w, h): m = Image.open(f).convert("RGBA").resize((w, h), Image.LANCZOS); o.paste(m, (x, y), m)
    def rot(d, x, y, t, k=30): d.text((x, y), t, font=fu(k), fill=TINTA, anchor="mm")
    if que == "comparacion":
        CAJA = {"F": (80, 100, 300, 712), "P": (600, 100, 765, 712), "D": (800, 100, 1015, 712)}; k = 1.9; al = round(612 * k); o, d = nuevo(2400, 60 + al + 70 + 2 * 816 + 90); ma = ref("maria_manto"); x = 20
        for v, c in CAJA.items():
            w = round((c[2] - c[0]) * k)
            for j in (0, 1):
                if j: pega(o, P(f"lm_{v}"), x, 60, w, al)
                else: o.paste(ma.crop(c).resize((w, al), Image.LANCZOS), (x, 60))
                rot(d, x + w // 2, 32, "Modelo 3D" if j else "Tu hoja", 24); x += w + (24 if j else 6)
        pe = ref("maria_pelo_cejas"); y = 60 + al + 60; w, h = 461, 816; rot(d, 1190, y - 26, "El pelo: arriba, tu hoja; debajo, el modelo 3D", 28)
        for i, (n, cx) in enumerate((("F", 161), ("T", 425), ("P", 680), ("D", 928), ("TD", 1180))): o.paste(pe.crop((round(cx - 130), 185, round(cx + 130), 645)).resize((w, h), Image.LANCZOS), (20 + i * (w + 8), y)); pega(o, P(f"h_{n}"), 20 + i * (w + 8), y + h + 10, w, h)
        o = o.crop((0, 0, max(x, 20 + 5 * (w + 8)) + 10, y + 2 * h + 30))
    if que == "hoja":
        o, d = nuevo(3500, 1560)
        for j, q in enumerate("ms"):
            for i in range(4): pega(o, P(f"v{q}_{i}"), 10 + i * 460, 10 + j * 760, 392, 728)
        for i, n in enumerate(("Frente", "Tres cuartos", "Perfil", "Espalda")): rot(d, 206 + i * 460, 1530, n, 26)
        pega(o, P("c_F"), 1880, 20, 760, 760); pega(o, P("c_T"), 2680, 20, 760, 760)
        for i, (n, _) in enumerate(GESTOS): x, y = 1880 + (i % 3) * 540, 800 + (i // 3) * 380; pega(o, P(f"g_{i}"), x + 70, y, 340, 340); rot(d, x + 240, y + 356, n, 22)
    if que == "poses":
        o, d = nuevo(3400, 2360)
        for j, q in enumerate("ms"):
            for i, n in enumerate(POSES):
                for k in (0, 1): pega(o, P(f"p{q}_{i}_{k}"), 10 + i * 850 + k * 400, 10 + j * 620, 390, 609)
                if j: rot(d, 425 + i * 850, 1256, n)
        for j, q in enumerate("ms"):
            for i in range(8): pega(o, P(f"a{q}_{i}"), 10 + i * 424, 1290 + j * 500, 320, 500)
        rot(d, 1700, 2330, "Caminar: un ciclo en ocho momentos, con manto y sin él")
    if que == "reutilizacion":
        o, d = nuevo(3300, 1460)
        for i, n in enumerate(("María", "Ejemplo: mismas piezas, otra ficha")):
            X = i * 1650; pega(o, P("c_F", i), X + 10, 40, 620, 620); pega(o, P("c_T", i), X + 10, 720, 620, 620); pega(o, P("pm_1_0", i), X + 490, 50, 832, 1300); pega(o, P("ps_0_1", i), X + 890, 50, 832, 1300); rot(d, X + 825, 1420, n)
    o.save(sal, quality=92); print("LÁMINA", os.path.basename(sal), o.size)


if __name__ == "__main__": renders() if "bpy" in sys.modules or "--" in sys.argv else montaje()
