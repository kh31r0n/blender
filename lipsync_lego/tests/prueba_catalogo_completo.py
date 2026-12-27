#!/usr/bin/env python3
"""Prueba integral sin interfaz (EEVEE) del catalogo de 31 expresiones y los 3 adaptadores de personajes:
  1. Minifigura LEGO LDraw (pastor de minifig.py)
  2. Las 5 minifiguras LEGO de Mecabricks (anim/Minifigures_rig.blend, sin tocar el original): modo cara completa + hibrido solo_boca
  3. Personajes ilustrados de Cuentos Kontari (3-6 anime, 7-10 gouache, Amigos gigantes hojas + oso gigante no_habla)

Uso:
  python3 lipsync_lego/tests/prueba_catalogo_completo.py /ruta/carpeta_salida
"""
import json, os, subprocess, sys
from PIL import Image, ImageDraw, ImageFont

TESTS = os.path.dirname(os.path.abspath(__file__))
REPO_LS = os.path.dirname(TESTS)
ROOT = os.path.dirname(REPO_LS)
BLENDER = os.path.expanduser("~/.local/bin/blender")

SCRIPT_LDRAW = r"""
import bpy, os, sys
sys.path.insert(0, os.path.join(os.environ["ROOT"], "comic", "blender"))
sys.path.insert(0, os.environ["REPO_LS"])
import minifig as MF
from lipsync_lego import servicio as SV

sal = os.environ["SAL"]
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
rig = MF.crear_minifig("pastor", MF.PASTOR)
sc.render.engine = 'BLENDER_EEVEE'
sc.eevee.taa_render_samples = 16
sc.render.resolution_x, sc.render.resolution_y = 360, 360
sc.render.film_transparent = False
w = bpy.data.worlds.new("Mundo"); sc.world = w
w.node_tree.nodes["Background"].inputs[0].default_value = (0.35, 0.34, 0.32, 1.0)
w.node_tree.nodes["Background"].inputs[1].default_value = 0.85
for nom, pos, en in (("Key", (-2.2, -3.5, 4.8), 110.0), ("Fill", (2.6, -3.2, 3.4), 45.0)):
    ld = bpy.data.lights.new(nom, 'AREA'); ld.energy = en; ld.size = 2.5
    lo = bpy.data.objects.new(nom, ld); sc.collection.objects.link(lo); lo.location = pos
    lo.rotation_euler = ((0.0 - pos[0]), (0.0 - pos[1]), (3.5 - pos[2]))
    from mathutils import Vector
    lo.rotation_euler = (Vector((0, 0, 3.55)) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler()
cd = bpy.data.cameras.new("Cam"); cd.lens = 85
cam = bpy.data.objects.new("Cam", cd); sc.collection.objects.link(cam); sc.camera = cam
from mathutils import Vector
cam.location = (0.0, -4.6, 3.62)
cam.rotation_euler = (Vector((0.0, 0.0, 3.54)) - cam.location).to_track_quat('-Z', 'Y').to_euler()

muestras = [
    ("neutral", {}), ("risa", {}), ("guino", {}), ("ternura", {}),
    ("llanto", {}), ("furia", {}), ("duda", {}), ("panico", {}),
    ("cansado", {}), ("picaro", {}),
    ("asimetrico", {"expresion": "neutral", "ceja_izq": "enfadadas", "ceja_der": "sorprendidas",
                    "ojo_izq": "entornados", "ojo_der": "grandes", "boca": "sonrisa_ladeada",
                    "extra": "sudor", "mirada_x": 0.45, "mirada_y": 0.2}),
]
for et, ov in muestras:
    exp = ov.pop("expresion", et)
    SV.poner_expresion(rig, expresion=exp, overrides=ov)
    sc.render.filepath = os.path.join(sal, f"ldraw_{et}.png")
    bpy.ops.render.render(write_still=True)

# Comprobar tambien aplicar_actuacion en linea de tiempo con parpadeo y mirada viva
inf = SV.aplicar_actuacion(rig, 1, 73, tramos=[(1, "neutral"), (25, "sorprendido"), (49, "risa")],
                           parpadeo=True, mirada_auto=True)
assert inf["adaptador"] == "minifig_ldraw" and inf["claves"] > 8, inf
print("OK_LDRAW", inf)
"""

SCRIPT_MECABRICKS = r"""
import bpy, os, sys
from mathutils import Vector
sys.path.insert(0, os.environ["REPO_LS"])
from lipsync_lego import servicio as SV
from lipsync_lego.adaptadores import mecabricks as MB

sal = os.environ["SAL"]
sc = bpy.context.scene
sc.render.engine = 'BLENDER_EEVEE'
sc.eevee.taa_render_samples = 16
sc.render.resolution_x, sc.render.resolution_y = 320, 320
sc.render.film_transparent = False
w = sc.world or bpy.data.worlds.new("Mundo"); sc.world = w
bg = next((n for n in w.node_tree.nodes if n.type == 'BACKGROUND'), None)
if bg: bg.inputs[0].default_value = (0.45, 0.44, 0.42, 1.0); bg.inputs[1].default_value = 0.75

cd = bpy.data.cameras.new("Cam_MB"); cd.lens = 90
cam = bpy.data.objects.new("Cam_MB", cd); sc.collection.objects.link(cam); sc.camera = cam
luces = []
for nom, en in (("MB_Key", 55.0), ("MB_Fill", 25.0)):
    ld = bpy.data.lights.new(nom, 'AREA'); ld.energy = en; ld.size = 1.8
    lo = bpy.data.objects.new(nom, ld); sc.collection.objects.link(lo); luces.append(lo)

figs = ["Barbudo", "Chaleco", "Cicatriz", "Panuelo", "TunicaBlanca"]
expresiones = ["neutral", "risa", "furia", "duda", "llanto", "guino"]
todas = {f: [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith(f + "_")] for f in figs}

for f in figs:
    for g, obs in todas.items():
        for o in obs: o.hide_render = (g != f)
    rig = bpy.data.objects[f"RIG_{f}"]
    cb = bpy.data.objects[f"{f}_cabeza"]
    for pb in rig.pose.bones:
        pb.location = (0, 0, 0); pb.rotation_quaternion = (1, 0, 0, 0); pb.rotation_euler = (0, 0, 0)
    bpy.context.view_layer.update()
    ad = MB.Mecabricks(rig, {"carpeta": os.path.join(sal, "decals"), "modo_cara": "completa"})
    info = ad.preparar()
    p = Vector(info["punto"]); n = Vector((p.x, 0.0, p.z))
    fw = cb.matrix_world.to_3x3() @ n; fw.z = 0.0; fw.normalize()
    lado = Vector((fw.y, -fw.x, 0.0))
    pts = [cb.matrix_world @ Vector(c) for c in cb.bound_box]
    centro = sum(pts, Vector()) / 8.0
    cam.location = centro + fw * 3.1 + Vector((0, 0, 0.05))
    cam.rotation_euler = (centro - cam.location).to_track_quat('-Z', 'Y').to_euler()
    luces[0].location = centro + fw * 2.2 + lado * 1.4 + Vector((0, 0, 1.3))
    luces[0].rotation_euler = (centro - luces[0].location).to_track_quat('-Z', 'Y').to_euler()
    luces[1].location = centro + fw * 2.2 - lado * 1.4 + Vector((0, 0, 0.3))
    luces[1].rotation_euler = (centro - luces[1].location).to_track_quat('-Z', 'Y').to_euler()

    for exp in expresiones:
        SV.poner_expresion(rig, expresion=exp, ajustes={"carpeta": os.path.join(sal, "decals"), "modo_cara": "completa"})
        sc.render.filepath = os.path.join(sal, f"mb_{f}_{exp}.png")
        bpy.ops.render.render(write_still=True)

    # Modo hibrido solo_boca (conservar ojos impresos originales + boca risa)
    SV.poner_expresion(rig, expresion="risa", ajustes={"carpeta": os.path.join(sal, "decals"), "modo_cara": "solo_boca"})
    sc.render.filepath = os.path.join(sal, f"mb_{f}_soloboca.png")
    bpy.ops.render.render(write_still=True)

print("OK_MECABRICKS")
"""

SCRIPT_KONTARI = r"""
import bpy, os, sys
sys.path.insert(0, os.environ["REPO_LS"])
sys.path.insert(0, os.path.join(os.environ["ROOT"], "cuentos"))
from lipsync_lego import servicio as SV
import construir as CO, pintar as PI

sal = os.environ["SAL"]

casos = [
    ("hojas_nina", "hojas", {"genero": "nina", "piel": "trigueña", "peinado": "trenzas", "ropa": "vestido"}, (5, 76), 56),
    ("anime_nino", "anime", {"genero": "nino", "piel": "clara", "peinado": "rizado", "ropa": "overol"}, (5, 75), 56),
    ("gouache_abuela", "gouache", "abuela", (2, 103), 64),
    ("hojas_oso", "hojas", "oso", (0, 148), 125),
]
expresiones = ["neutral", "ternura", "risa", "duda", "llanto", "dormido"]

for tag, estilo, quien, centro, escala_cam in casos:
    ob = SV.crear_personaje_kontari(quien, estilo=estilo, preparar_escena=True)
    sc = bpy.context.scene
    sc.render.film_transparent = False
    sc.world.node_tree.nodes["Background"].inputs[0].default_value = (0.94, 0.91, 0.85, 1.0)
    sc.world.node_tree.nodes["Background"].inputs[1].default_value = 1.0
    CO.camara(sc, escala_cam, centro)
    sc.render.resolution_x, sc.render.resolution_y = 320, 320
    for exp in expresiones:
        SV.poner_expresion(ob, expresion=exp)
        sc.render.filepath = os.path.join(sal, f"ku_{tag}_{exp}.png")
        bpy.ops.render.render(write_still=True)

    # Comprobar pista de actuacion y adaptador automatico
    inf = SV.aplicar_actuacion(ob, 1, 49, tramos=[(1, "curioso"), (25, "risa")], parpadeo=True)
    assert inf["adaptador"] == "kontari", inf

print("OK_KONTARI")
"""

def montar_hoja(filas, cols, patron, ruta_salida, titulo):
    w, h = 220, 220
    margen_x, margen_y = 165, 58
    im = Image.new("RGB", (margen_x + len(cols) * (w + 8) + 12, margen_y + len(filas) * (h + 8) + 12), (236, 233, 226))
    d = ImageDraw.Draw(im)
    try:
        f_tit = ImageFont.truetype("DejaVuSans-Bold.ttf", 20)
        f_lbl = ImageFont.truetype("DejaVuSans.ttf", 17)
    except OSError:
        f_tit = f_lbl = ImageFont.load_default()
    d.text((14, 14), titulo, fill=(30, 30, 30), font=f_tit)
    for j, c in enumerate(cols):
        d.text((margen_x + j * (w + 8) + 8, 32), c, fill=(50, 50, 50), font=f_lbl)
    for i, fl in enumerate(filas):
        y = margen_y + i * (h + 8)
        d.text((12, y + h // 2 - 10), fl, fill=(30, 30, 30), font=f_lbl)
        for j, c in enumerate(cols):
            p = patron(fl, c)
            if os.path.exists(p):
                cel = Image.open(p).convert("RGB").resize((w, h), Image.LANCZOS)
                im.paste(cel, (margen_x + j * (w + 8), y))
    im.save(ruta_salida)
    return ruta_salida

def main():
    sal = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "/tmp/prueba_catalogo_lipsync")
    os.makedirs(sal, exist_ok=True)
    env = dict(os.environ, ROOT=ROOT, REPO_LS=REPO_LS, SAL=sal)

    print("1/3 Renderizando LDraw...")
    r1 = subprocess.run([BLENDER, "-b", "--factory-startup", "--python-expr", SCRIPT_LDRAW], env=env, text=True, capture_output=True)
    if r1.returncode != 0 or "OK_LDRAW" not in r1.stdout:
        print(r1.stdout, r1.stderr); raise SystemExit(1)

    print("2/3 Renderizando las 5 figuras de Mecabricks...")
    blend_mb = os.path.join(ROOT, "anim", "Minifigures_rig.blend")
    r2 = subprocess.run([BLENDER, "-b", "--factory-startup", blend_mb, "--python-expr", SCRIPT_MECABRICKS], env=env, text=True, capture_output=True)
    if r2.returncode != 0 or "OK_MECABRICKS" not in r2.stdout:
        print(r2.stdout, r2.stderr); raise SystemExit(1)

    print("3/3 Renderizando personajes de Cuentos Kontari...")
    r3 = subprocess.run([BLENDER, "-b", "--factory-startup", "--python-expr", SCRIPT_KONTARI], env=env, text=True, capture_output=True)
    if r3.returncode != 0 or "OK_KONTARI" not in r3.stdout:
        print(r3.stdout, r3.stderr); raise SystemExit(1)

    h_ld = montar_hoja(
        ["pastor_ldraw"],
        ["neutral", "risa", "guino", "ternura", "llanto", "furia", "duda", "panico", "cansado", "picaro", "asimetrico"],
        lambda _, c: os.path.join(sal, f"ldraw_{c}.png"),
        os.path.join(sal, "hoja_verificacion_ldraw.png"),
        "LDraw (3626c + barba)"
    )
    h_mb = montar_hoja(
        ["Barbudo", "Chaleco", "Cicatriz", "Panuelo", "TunicaBlanca"],
        ["neutral", "risa", "furia", "duda", "llanto", "guino", "soloboca"],
        lambda f, c: os.path.join(sal, f"mb_{f}_{c}.png"),
        os.path.join(sal, "hoja_verificacion_mecabricks.png"),
        "Mecabricks Hibrido (6 completas + solo_boca)"
    )
    h_ku = montar_hoja(
        ["hojas_nina", "anime_nino", "gouache_abuela", "hojas_oso"],
        ["neutral", "ternura", "risa", "duda", "llanto", "dormido"],
        lambda f, c: os.path.join(sal, f"ku_{f}_{c}.png"),
        os.path.join(sal, "hoja_verificacion_kontari.png"),
        "Cuentos Kontari (hojas, anime, gouache y amigo gigante)"
    )
    print(json.dumps(dict(ldraw=h_ld, mecabricks=h_mb, kontari=h_ku), ensure_ascii=False))

if __name__ == "__main__":
    main()
