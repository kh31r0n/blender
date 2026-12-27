"""Genera las láminas de comprobación visual de la v7:
- `jesus_v7_pintado.jpg`: dibujo | v5 | v6 | v7, de cuerpo entero.
- `jesus_v7_giro.jpg`: 24 imágenes del giro completo (cada 15°, de 0° a 345°).
- `--soles <salida.jpg>`: prueba de los 4 soles de la Etapa 9 (actual, otro lado, frente alto y contraluz).

Uso en dos pasos (Blender sin PIL -> montaje en Python del sistema), o directo desde Python (llama a Blender):
    python3 capas/hojas_v7.py --blend Jesus_anime_v7.blend --pintado jesus_v7_pintado.jpg --giro jesus_v7_giro.jpg [--soles /tmp/soles_v7.jpg]
"""
import argparse, math, os, subprocess, sys, tempfile
AQUI = os.path.dirname(os.path.abspath(__file__))
ANIME = os.path.dirname(AQUI)


def _letra(tam):
    from PIL import ImageFont
    for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/dejavu/DejaVuSans.ttf"):
        if os.path.exists(p):
            return ImageFont.truetype(p, tam)
    return ImageFont.load_default()


def _blender():
    b = os.environ.get("BLENDER") or os.path.expanduser("~/.local/opt/blender/blender")
    return b if os.path.exists(b) else "blender"


def _render_cuerpo_entero(blend_path, out_png, esc=1.5):
    cod = f"""
import os, sys, bpy
sys.path[:0] = [{ANIME!r}, {os.path.join(ANIME, 'medidas')!r}]
import jesus as J, ropa, tema_anime as T, comparar_cuerpo as CU
r = bpy.data.objects['Esqueleto de Jesús']
J.poner(r, ropa.POSE)
bpy.context.view_layer.update()
sc = bpy.context.scene
T.render(sc, 100, 100, 32)
sc.render.film_transparent = True
CU.camara(180, 40, 520, 1100, {float(esc)})
sc.render.filepath = {out_png!r}
bpy.ops.render.render(write_still=True)
"""
    subprocess.run([_blender(), "-b", blend_path, "--factory-startup", "-noaudio", "--python-exit-code", "1", "--python-expr", cod],
                   check=True, stdout=subprocess.DEVNULL)


def _render_giro_y_soles(blend_path, carpeta_tmp, hacer_giro=True, hacer_soles=False):
    cod = f"""
import math, os, sys, bpy
from mathutils import Vector
sys.path[:0] = [{ANIME!r}, {os.path.join(ANIME, 'medidas')!r}]
import jesus as J, ropa, tema_anime as T, comparar_cuerpo as CU

r = bpy.data.objects['Esqueleto de Jesús']
J.poner(r, ropa.POSE)
bpy.context.view_layer.update()
sc = bpy.context.scene
sc.render.film_transparent = True

c = bpy.data.objects.get('cámara') or bpy.data.objects.new('cámara', bpy.data.cameras.new('c'))
if not c.users_collection: sc.collection.objects.link(c)
sc.camera = c

if {bool(hacer_giro)!r}:
    T.render(sc, 400, 800, 24)
    sc.render.film_transparent = True
    c.data.type = 'PERSP'
    c.data.lens = 118
    cen = Vector((0.0, 0.02, 0.86))
    dist = 6.35
    for i in range(24):
        ang = math.radians(i * 15.0)
        # 0° = frente (0, -1), 90° = izquierda de la imagen (-1, 0), 180° = espalda (0, +1), 270° = derecha (+1, 0)
        d = Vector((-math.sin(ang), -math.cos(ang), 0.08)).normalized()
        c.location = cen + d * dist
        c.rotation_euler = (cen - c.location).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = os.path.join({carpeta_tmp!r}, f'giro_{{i:02d}}.png')
        bpy.ops.render.render(write_still=True)

if {bool(hacer_soles)!r}:
    sol = bpy.data.objects['Sol']
    rot_orig = sol.rotation_euler.copy()
    T.render(sc, 520, 1100, 32)
    sc.render.film_transparent = True
    soles = [
        ('actual',      (-0.62, -0.66, 0.52)),
        ('otro_lado',   ( 0.62, -0.66, 0.52)),
        ('frente_alto', ( 0.00, -0.55, 0.83)),
        ('contraluz',   ( 0.30,  0.85, 0.45)),
    ]
    for idx, (nom, direc) in enumerate(soles):
        sol.rotation_euler = Vector(direc).to_track_quat('Z', 'Y').to_euler()
        CU.camara(180, 40, 520, 1100, 1.0)
        sc.render.filepath = os.path.join({carpeta_tmp!r}, f'sol_{{idx}}_{{nom}}.png')
        bpy.ops.render.render(write_still=True)
    sol.rotation_euler = rot_orig
"""
    subprocess.run([_blender(), "-b", blend_path, "--factory-startup", "-noaudio", "--python-exit-code", "1", "--python-expr", cod],
                   check=True, stdout=subprocess.DEVNULL)


def montar_pintado(blend_v7, ruta_salida, blend_v5=None, blend_v6=None):
    from PIL import Image, ImageDraw
    blend_v5 = blend_v5 or os.path.join(ANIME, "Jesus_anime_v5.blend")
    blend_v6 = blend_v6 or os.path.join(ANIME, "Jesus_anime_v6.blend")

    W_p, H_p = 650, 1375
    ref = Image.open(os.path.join(ANIME, "referencia", "jesus_cuerpo.jpg")).convert("RGB").crop((180, 40, 700, 1140)).resize((W_p, H_p), Image.LANCZOS)

    with tempfile.TemporaryDirectory() as tmp:
        paneles = [("Tu imagen", ref)]
        for etiq, bp, tag in (
            ("v5: sin pintar", blend_v5, "v5"),
            ("v6: ropa frontal", blend_v6, "v6"),
            ("v7: pintado completo", blend_v7, "v7"),
        ):
            p_png = os.path.join(tmp, f"{tag}.png")
            _render_cuerpo_entero(bp, p_png, esc=1.25)
            im = Image.open(p_png).convert("RGBA").resize((W_p, H_p), Image.LANCZOS)
            fondo = Image.new("RGBA", (W_p, H_p), "#14110F")
            paneles.append((etiq, Image.alpha_composite(fondo, im).convert("RGB")))

    pad = 14
    alto_pie = 44
    W_tot = len(paneles) * W_p + (len(paneles) + 1) * pad
    H_tot = H_p + 2 * pad + alto_pie
    hoja = Image.new("RGB", (W_tot, H_tot), "#EFE6D6")
    dr = ImageDraw.Draw(hoja)
    fnt = _letra(22)
    for i, (etiq, im) in enumerate(paneles):
        x = pad + i * (W_p + pad)
        hoja.paste(im, (x, pad))
        dr.text((x + W_p // 2, pad + H_p + 24), etiq, fill="#43291C", font=fnt, anchor="mm")
    hoja.save(ruta_salida, quality=93)
    print("HOJA_V7 pintado:", ruta_salida)


def montar_giro_y_soles(blend_v7, ruta_giro=None, ruta_soles=None):
    from PIL import Image, ImageDraw
    with tempfile.TemporaryDirectory() as tmp:
        _render_giro_y_soles(blend_v7, tmp, hacer_giro=bool(ruta_giro), hacer_soles=bool(ruta_soles))

        if ruta_giro:
            cols, filas = 8, 3
            wf, hf = 380, 760
            pad, pie = 10, 32
            W_tot = cols * wf + (cols + 1) * pad
            H_tot = filas * (hf + pie) + (filas + 1) * pad
            hoja = Image.new("RGB", (W_tot, H_tot), "#EFE6D6")
            dr = ImageDraw.Draw(hoja)
            fnt = _letra(18)
            for i in range(24):
                c_i, f_i = i % cols, i // cols
                im = Image.open(os.path.join(tmp, f"giro_{i:02d}.png")).convert("RGBA").resize((wf, hf), Image.LANCZOS)
                celda = Image.alpha_composite(Image.new("RGBA", (wf, hf), "#E4D8C3"), im).convert("RGB")
                x = pad + c_i * (wf + pad)
                y = pad + f_i * (hf + pie + pad)
                hoja.paste(celda, (x, y))
                dr.text((x + wf // 2, y + hf + 16), f"{i * 15}°", fill="#43291C", font=fnt, anchor="mm")
            hoja.save(ruta_giro, quality=92)
            print("HOJA_V7 giro 24:", ruta_giro)

        if ruta_soles:
            etiqs = [
                ("Sol actual (-.62, -.66, .52)", "sol_0_actual.png"),
                ("Otro lado (.62, -.66, .52)",   "sol_1_otro_lado.png"),
                ("Frente alto (0, -.55, .83)",   "sol_2_frente_alto.png"),
                ("Contraluz (.3, .85, .45)",     "sol_3_contraluz.png"),
            ]
            wp, hp = 520, 1100
            pad, pie = 14, 42
            hoja = Image.new("RGB", (4 * wp + 5 * pad, hp + 2 * pad + pie), "#EFE6D6")
            dr = ImageDraw.Draw(hoja)
            fnt = _letra(20)
            for i, (et, fn) in enumerate(etiqs):
                im = Image.open(os.path.join(tmp, fn)).convert("RGBA")
                celda = Image.alpha_composite(Image.new("RGBA", im.size, "#1C1815"), im).convert("RGB")
                x = pad + i * (wp + pad)
                hoja.paste(celda, (x, pad))
                dr.text((x + wp // 2, pad + hp + 22), et, fill="#43291C", font=fnt, anchor="mm")
            hoja.save(ruta_soles, quality=93)
            print("HOJA_V7 4 soles:", ruta_soles)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--blend", required=True)
    ap.add_argument("--pintado", default=None)
    ap.add_argument("--giro", default=None)
    ap.add_argument("--soles", default=None)
    args = ap.parse_args()
    b7 = os.path.abspath(args.blend)
    if args.pintado:
        montar_pintado(b7, os.path.abspath(args.pintado))
    if args.giro or args.soles:
        montar_giro_y_soles(b7, os.path.abspath(args.giro) if args.giro else None, os.path.abspath(args.soles) if args.soles else None)
