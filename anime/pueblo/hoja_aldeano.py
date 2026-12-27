"""Láminas de un hombre del pueblo: comparación con la hoja, vistas, gestos, poses y faenas.

    blender -b --factory-startup X.blend -P hoja_aldeano.py -- --carpeta T --parte vistas|caras|cabeza|poses1|poses2|andar|faenas   (renders)
    python3 -I hoja_aldeano.py comparacion|hoja|poses|faenas|cabezas|reutilizacion T[,T2,…] salida.jpg   (montaje, con PIL; «cabezas» lleva las carpetas del pastor y del campesino)
"""
import math, os, sys
AQUI = os.path.dirname(os.path.abspath(__file__)); FONDO, TINTA = "#f1f0ea", "#2a211b"
GESTOS = [("Media sonrisa", dict(media_sonrisa=1, cejas_arriba=.3)), ("Preocupado", dict(cejas_compasion=1, tristeza=.5)), ("Asombro", dict(ojos_abiertos=1, cejas_arriba=1, boca_O=.7)), ("Llamando a voces", dict(boca_A=1, cejas_arriba=.4))]
# pose: (giro de cámara, centro x, y, z, alto del encuadre)
POSES = {"De pie": (-32, 0, 0, .88, 1.90), "Saludar": (-28, -.06, 0, .90, 1.90), "Señalar": (-52, -.04, -.18, .88, 1.90), "Mano en la faja": (30, .02, 0, .88, 1.90), "Sentado": (-38, .02, -.10, .70, 1.62), "Rezar de rodillas": (-58, 0, .05, .66, 1.55), "Remendar la red": (-48, -.10, -.30, .70, 1.85), "Agachado": (-48, 0, -.10, .60, 1.50)}
FAENAS = {"Echar la red: impulso": (-30, -.12, -.06, .90, 2.0), "Echar la red": (-62, 0, -1.12, 1.00, 2.75), "Recoger la red": (-60, 0, -.60, .78, 2.0), "Remando: delante": (-42, 0, -.20, .80, 2.35), "Remando: atrás": (-42, 0, -.20, .80, 2.35)}


def renders():
    sys.path.insert(0, AQUI); import papel as L; import bpy; from mathutils import Vector; import base as B, faenas as FA, utensilios as UT, cuerpo_robusto as CU, personaje as PE
    a = sys.argv[sys.argv.index("--") + 1:]; arg = lambda k: a[a.index("--" + k) + 1]; T, parte = arg("carpeta"), arg("parte"); sc = bpy.context.scene; r = next(o for o in bpy.data.objects if o.type == "ARMATURE"); sc.render.film_transparent = True; sc.render.image_settings.color_mode = "RGBA"; sc.eevee.taa_render_samples = 24; FA.poner(r, "Lámina")
    c = L.camara("F"); sc.render.resolution_percentage = 100
    def foto(n, g, centro, alto, w, h): d = Vector((-math.sin(math.radians(g)), -math.cos(math.radians(g)), 0)); c.location = Vector(centro) + d * 6; c.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler(); c.data.ortho_scale = alto * max(w, h) / h; sc.render.resolution_x, sc.render.resolution_y = w, h; sc.render.filepath = os.path.join(T, n + ".png"); bpy.ops.render.render(write_still=True)
    if parte in ("vistas", "cabeza"): r.delta_location.z = 0   # a la altura de la hoja
    if parte == "cabeza":
        for i, g in enumerate((0, -38, 90, 180)): foto(f"k_{i}", g, (0, -.03, 1.57), .44, 1240, 1240)
    if parte == "vistas":
        for v in "FPD": L.camara(v, None, 4); sc.render.filepath = os.path.join(T, f"l_{v}.png"); bpy.ops.render.render(write_still=True)
        e = 660 * L.MM; foto("l_T", -40, (0, 0, float(L.z(470))), e, 976, 2640)
    if parte == "caras":
        foto("c_F", 0, (0, -.03, 1.585), .40, 900, 900); foto("c_T", -42, (0, -.03, 1.585), .40, 900, 900)
        for i, (_, e) in enumerate(GESTOS): PE.expresion(r, **e); foto(f"g_{i}", -20, (0, -.03, 1.585), .37, 520, 520)
    if parte in ("poses1", "poses2"):
        for i, (n, (g, x, y, z, al)) in enumerate(POSES.items()):
            if (i < 4) == (parte == "poses1"): FA.poner(r, n); foto(f"p_{i}", g, (x, y, z), al, 860, 1000)
    if parte == "andar":
        UT.enseñar(())
        for i in range(8): FA.posar(r, FA.paso_caminando(i / 8)); foto(f"a_{i}", -62, (0, 0, .885), 1.86, 640, 860)
    if parte == "faenas":
        for i, (n, (g, x, y, z, al)) in enumerate(FAENAS.items()): FA.poner(r, n); foto(f"f_{i}", g, (x, y, z), al, (1000, 1400, 1000, 1700, 1700)[i], 1000)


def montaje():
    from PIL import Image, ImageDraw, ImageFont
    que, T, sal = sys.argv[1:4]; T = T.split(","); fu = lambda t, b=False: ImageFont.truetype(f"/usr/share/fonts/truetype/dejavu/DejaVuSans{'-Bold' if b else ''}.ttf", t)
    def pega(o, f, x, y, w, h): m = Image.open(f).convert("RGBA").resize((w, h), Image.LANCZOS); o.paste(m, (x, y), m)
    def nuevo(w, h): o = Image.new("RGB", (w, h), FONDO); return o, ImageDraw.Draw(o)
    def rot(d, x, y, t, k=28): d.text((x, y), t, font=fu(k, True), fill=TINTA, anchor="mm")
    P = lambda n, i=0: os.path.join(T[i], n + ".png")
    if que == "comparacion":
        ho = Image.open(os.path.join(AQUI, "referencia", "pescador_lamina.jpeg")).convert("RGB"); C = {"F": (62, 140, 306, 800), "T": (312, 140, 556, 800), "P": (552, 140, 706, 800), "D": (722, 140, 966, 800)}; k = 2.2; al = int(660 * k); an = sum(int((c[2] - c[0]) * k) for c in C.values()); o, d = nuevo(an * 2 + 60, al + 80); x = 0
        for v, c in C.items(): w = int((c[2] - c[0]) * k); o.paste(ho.crop(c).resize((w, al), Image.LANCZOS), (x, 70)); pega(o, P(f"l_{v}"), an + 60 + x, 70, w, al); x += w
        rot(d, an // 2, 36, "Tu hoja", 32); rot(d, an + 60 + an // 2, 36, "Modelo 3D", 32)
    if que == "hoja":
        o, d = nuevo(3500, 1560)
        for i, (v, n) in enumerate((("F", "Frente"), ("T", "Tres cuartos"), ("P", "Perfil"), ("D", "Espalda"))): w = 329 if v == "P" else 521; pega(o, P(f"l_{v}"), 20 + i * 530 + (521 - w) // 2, 50, w, 1410); rot(d, 20 + i * 530 + 260, 1505, n)
        pega(o, P("c_F"), 2160, 30, 660, 660); pega(o, P("c_T"), 2820, 30, 660, 660)
        for i, (n, _) in enumerate(GESTOS): x = 2170 + i * 330; pega(o, P(f"g_{i}"), x, 860, 330, 330); rot(d, x + 165, 1225, n, 22)
        rot(d, 2820, 800, "Gestos de la cara")
    if que == "poses":
        o, d = nuevo(3440, 2900)
        for i, n in enumerate(POSES): x, y = i % 4 * 860, i // 4 * 1050; pega(o, P(f"p_{i}"), x, y + 10, 860, 1000); rot(d, x + 430, y + 1030, n)
        for i in range(8): pega(o, P(f"a_{i}"), i * 430 - 60, 2180, 500, 672)
        rot(d, 1720, 2130, "Caminar: un ciclo en ocho momentos")
    if que == "faenas":
        o, d = nuevo(3400, 2140); xs = ((0, 0), (1000, 0), (2400, 0), (0, 1080), (1700, 1080))
        for i, n in enumerate(FAENAS): x, y = xs[i]; w = (1000, 1400, 1000, 1700, 1700)[i]; pega(o, P(f"f_{i}"), x, y, w, 1000); rot(d, x + w // 2, y + 1030, n)
    if que == "cabezas":
        import numpy as np; o, d = nuevo(3200, 3180)
        for j, n in enumerate(("pastor", "campesino")):
            h = np.load(os.path.join(AQUI, "construido", f"cabeza_{n}.npz"))
            for i in range(4):
                s_, tx, ty = h[f"tr{i}"]; k = s_ * 640 / 800; f = Image.fromarray(h[f"color{i}"]).transform((800, 700), Image.AFFINE, (k, 0, tx, 0, k, ty + 85 * k), Image.BICUBIC, fillcolor=(244, 244, 239)); y = j * 1590 + 60; o.paste(f, (800 * i, y)); m = Image.open(P(f"k_{i}", j)).convert("RGBA").resize((800, 800), Image.LANCZOS).crop((0, 85, 800, 785)); o.paste(m, (800 * i, y + 790), m)
            rot(d, 1600, y - 28, f"{n.capitalize()}: tu hoja", 32); rot(d, 1600, y + 748, f"{n.capitalize()}: modelo 3D", 32)
    if que == "reutilizacion":
        nom = ("Pescador", "Pastor", "Campesino"); o, d = nuevo(1200 * len(T), 1560)
        for i in range(len(T)): pega(o, P("l_T", i), i * 1200 - 10, 60, 521, 1410); pega(o, P("c_T", i), i * 1200 + 500, 60, 640, 640); pega(o, P("c_F", i), i * 1200 + 500, 720, 640, 640); rot(d, i * 1200 + 600, 1510, nom[i] if i < 3 else "")
    o.save(sal, quality=92); print("LÁMINA", os.path.basename(sal), o.size)


if __name__ == "__main__": renders() if "bpy" in sys.modules or "--" in sys.argv else montaje()
