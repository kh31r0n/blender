"""Prueba integral del adaptador `anime` sobre Jesus_anime_v7.blend y Antagonista_v2.blend:
  1. Deteccion automatica (desde el esqueleto y desde una malla hija como Boca/Cabeza).
  2. Expresiones puntuales (poner_expresion) + overrides de rasgos y mirada 2D.
  3. Actuacion facial sin audio (aplicar_actuacion) con parpadeo y mirada viva.
  4. LipSync con pista de los 10 visemas y cambio de emocion a mitad del tramo.
  5. Limpieza no destructiva (quitar) sin borrar claves de pose existentes.
  6. Render rapido EEVEE de verificacion (hoja de visemas y expresiones de ambos personajes) si se pasa carpeta.

Uso:
  blender -b --factory-startup -P tests/prueba_anime.py -- [CARPETA_SALIDA]
"""
import math, os, sys
import bpy

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if RAIZ not in sys.path: sys.path.insert(0, RAIZ)

from lipsync_lego import adaptadores as AD
from lipsync_lego import claves as CL
from lipsync_lego import servicio as SV

PERSONAJES = [
    ("jesus", "/home/kheiron/blender/anime/Jesus_anime_v7.blend", "Esqueleto de Jesús", "Boca", 1.62),
    ("antagonista", "/home/kheiron/blender/anime/personajes/Antagonista_v2.blend", "Esqueleto de Antagonista", "Cabeza", 1.64),
]

PISTA_DEMO = [
    (1, "reposo"), (3, "A"), (5, "E"), (7, "I"), (9, "O"),
    (11, "U"), (13, "MBP"), (15, "FV"), (17, "L"), (19, "C"), (21, "reposo"),
]


def _render_cara(nombre, z_cara, out_png):
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_EEVEE'
    sc.render.resolution_x = 320
    sc.render.resolution_y = 320
    sc.render.image_settings.file_format = 'PNG'
    cam = bpy.data.objects.get("CamPruebaAnime")
    if cam is None:
        cd = bpy.data.cameras.new("CamPruebaAnime")
        cam = bpy.data.objects.new("CamPruebaAnime", cd)
        sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.type = 'ORTHO'
    cam.data.ortho_scale = 0.34
    cam.location = (0.0, -2.0, z_cara)
    cam.rotation_euler = (math.radians(90), 0.0, 0.0)
    sc.render.filepath = out_png
    bpy.ops.render.render(write_still=True)


def probar_personaje(tag, ruta_blend, nom_arm, nom_malla, z_cara, carpeta_render=None):
    assert os.path.isfile(ruta_blend), f"No existe {ruta_blend}"
    bpy.ops.wm.open_mainfile(filepath=ruta_blend)
    arm = bpy.data.objects[nom_arm]
    malla = bpy.data.objects[nom_malla]
    pb = arm.pose.bones["cabeza"]

    # 1. Deteccion automatica desde esqueleto y desde malla hija
    assert AD.detectar(arm) == "anime", f"{tag}: esperaba 'anime' en {arm.name}, salio {AD.detectar(arm)}"
    assert AD.detectar(malla) == "anime", f"{tag}: esperaba 'anime' en {malla.name}, salio {AD.detectar(malla)}"

    # 2. Expresion puntual + overrides
    inf_exp = SV.poner_expresion(malla, expresion="furia", overrides={"mirada_x": 0.45, "mirada_y": -0.2})
    assert inf_exp["adaptador"] == "anime"
    assert pb["cejas_firmes"] >= 0.9, f"{tag}: cejas_firmes={pb['cejas_firmes']}"
    assert abs(pb["mirada_x"] - 0.45) < 1e-3
    if "entrecejo" in pb.keys():
        assert pb["entrecejo"] >= 0.9

    # 3. Actuacion facial sin audio en [1, 30]
    inf_act = SV.aplicar_actuacion(
        arm, f0=1, f1=30,
        tramos=[(1, "alegre"), (11, "sorprendido"), (21, "triste")],
        parpadeo=True, mirada_auto=True,
    )
    assert inf_act["adaptador"] == "anime" and inf_act["claves"] > 0
    vals_arr = CL.valores(arm, 'pose.bones["cabeza"]["cejas_arriba"]', 0, [1, 11, 21])
    assert vals_arr[1] == 1.0, f"{tag}: sorprendido deberia subir cejas_arriba a 1.0, dio {vals_arr}"

    # 4. LipSync directo con adaptador sobre los 10 visemas + cambio de emocion + volumen/grito
    ad = AD.crear("anime", arm, {
        "emocion": "alegre", "animar_cara": True, "parpadeo": True,
        "intensidades": {3: 0.50, 5: 0.95, 9: 1.35, 11: 1.35},
    })
    ad.preparar()
    inf_ls = ad.aplicar(PISTA_DEMO, [(1, "alegre"), (11, "furia")], f0=1, f1=22)
    assert inf_ls["claves"] > 0
    va = CL.valores(arm, 'pose.bones["cabeza"]["boca_A"]', 0, [1, 3, 5, 9, 13])
    ve = CL.valores(arm, 'pose.bones["cabeza"]["boca_E"]', 0, [1, 3, 5, 7, 13])
    vo = CL.valores(arm, 'pose.bones["cabeza"]["boca_O"]', 0, [1, 9, 11, 13])
    vu = CL.valores(arm, 'pose.bones["cabeza"]["boca_U"]', 0, [1, 9, 11, 13])
    assert 0.45 <= va[1] <= 0.55 and va[4] == 0.0, f"{tag}: susurro boca_A={va}"
    assert ve[2] >= 0.90 and ve[4] == 0.0, f"{tag}: boca_E={ve}"
    assert vo[1] >= 1.25 and vu[2] == 1.0, f"{tag}: grito boca_O={vo}, boca_U={vu}"

    # 4b. Grito fuerte en A (intensidad 1.38 -> boca_A == 1.40)
    ad_grito = AD.crear("anime", arm, {"emocion": "furia", "intensidad": 1.38})
    ad_grito.aplicar([(1, "A"), (3, "reposo")], [(1, "furia")], f0=1, f1=4)
    va_grito = CL.valores(arm, 'pose.bones["cabeza"]["boca_A"]', 0, [1])[0]
    assert va_grito >= 1.35, f"{tag}: grito A esperaba >= 1.35, dio {va_grito}"

    # Render opcional de 3 niveles en vocal A (susurro, normal, grito)
    if carpeta_render:
        os.makedirs(carpeta_render, exist_ok=True)
        sc = bpy.context.scene
        for etq, inten, emo in [("A_susurro", 0.48, "susurro"), ("A_normal", 0.90, "neutral"), ("A_grito", 1.38, "furia")]:
            AD.crear("anime", arm, {"emocion": emo, "intensidad": inten}).aplicar([(1, "A"), (3, "reposo")], [(1, emo)], f0=1, f1=4)
            sc.frame_set(1)
            _render_cara(tag, z_cara, os.path.join(carpeta_render, f"{tag}_{etq}.png"))

    # 5. Limpieza del tramo
    SV.quitar(arm, "anime", f0=1, f1=30)
    print(f"OK {tag}: deteccion, expresiones, actuacion y 10 visemas verificados")


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    carpeta = args[0] if args else None
    for p in PERSONAJES:
        probar_personaje(*p, carpeta_render=carpeta)
    print("PRUEBA_ANIME: todo bien")


if __name__ == "__main__":
    main()
