"""Etapa 6 (v7): Láminas `piel_{frente,izquierda,espalda,derecha}.png` para manos, antebrazos, tobillos y pies.

- No toca la cabeza ni el cuello (`Busto` ya trae su pintura aprobada). Solo pinta sobre `Cuerpo`.
- Puño izquierdo (`mano.L`): calca del dibujo nudillos, separaciones de dedos, tendones y sombra dorsal/muñeca,
  sustituyendo limpiamente los trazos que oculta «Tinta del cuello».
- Mano derecha que cuelga (`mano.R`) y pies (`pie.L`, `pie.R`): pintados sobre la guía 3D exacta del modelo en las
  4 vistas (sin desplazar respecto a la malla). Respeta `Uñas.L` y `Uñas.R` (geometría existente: no pinta uñas encima)
  y deja `A = 0` en la palma interior de `mano.R` para que en «Saludo» no salgan trazos estirados.

Uso:
    python3 capas/pintar_piel_v7.py --carpeta construido/laminas_v7 --campos construido/aux_pintado_v7/campos
"""
import argparse, math, os, sys
AQUI = os.path.dirname(os.path.abspath(__file__))
ANIME = os.path.dirname(AQUI)
if ANIME not in sys.path:
    sys.path.insert(0, ANIME)

import numpy as np
from PIL import Image, ImageDraw
from pintado import laminas as L, entintado as N
from capas.mejorar_ropa_frente import cinta_pliegue_4x


def _leer_campo_4x(ruta):
    im = Image.open(ruta)
    a = np.asarray(im, np.float32)
    a /= 65535.0 if a.max() > 255.0 else 255.0
    al = a[..., 3:4]
    neutro = np.array([1.0, 0.5, 0.0], np.float32)
    rgb = np.where(al > 0.08, np.clip(a[..., :3] / np.maximum(al, 1e-4), 0.0, 1.0), neutro)
    return np.concatenate([rgb, al], -1)


def _mascara_poligono_4x(w4, h4, pts_1x, esc=4):
    im = Image.new("L", (w4, h4), 0)
    ImageDraw.Draw(im).polygon([(float(x) * esc, float(y) * esc) for x, y in pts_1x], fill=255)
    return np.asarray(im) > 127


def _mascara_unas_4x(blend_path, vista, w4, h4, esc=4):
    """Proyecta los vértices de `Uñas.L` y `Uñas.R` en `vista` y devuelve una máscara dilatada para no pintar encima."""
    import subprocess, tempfile
    with tempfile.NamedTemporaryFile(suffix=".npy", delete=False) as tf:
        tmp_npy = tf.name
    bl = os.environ.get("BLENDER") or (os.path.expanduser("~/.local/opt/blender/blender") if os.path.exists(os.path.expanduser("~/.local/opt/blender/blender")) else "blender")
    cod = f"""
import sys, bpy, numpy as np
sys.path[:0] = [{ANIME!r}, {os.path.join(ANIME, 'medidas')!r}]
import jesus as J, ropa
from pintado import laminas as L
r = bpy.data.objects['Esqueleto de Jesús']
J.poner(r, ropa.POSE); bpy.context.view_layer.update()
pts = []
for n in ('Uñas.L', 'Uñas.R'):
    P, _ = L.puntos_exterior_posados(bpy.data.objects[n], 'cuerpo')
    pts.append(P)
np.save({tmp_npy!r}, np.concatenate(pts, 0))
"""
    subprocess.run([bl, "-b", blend_path, "--factory-startup", "-noaudio", "--python-exit-code", "1", "--python-expr", cod],
                   check=True, stdout=subprocess.DEVNULL)
    P = np.load(tmp_npy)
    os.remove(tmp_npy)
    xy = L.proyectar(P, vista)
    m1 = np.zeros((h4 // esc, w4 // esc), bool)
    xi = np.clip(np.round(xy[:, 0]).astype(int), 0, m1.shape[1] - 1)
    yi = np.clip(np.round(xy[:, 1]).astype(int), 0, m1.shape[0] - 1)
    m1[yi, xi] = True
    m1 = N.dilatar(m1, 2.5)
    return np.asarray(Image.fromarray((m1.astype(np.uint8) * 255)).resize((w4, h4), Image.NEAREST)) > 127


# ---- Trazos y volúmenes manuales a 4× sobre las coordenadas 1× del modelo v5 ------------------------------------

# 1. Puño izquierdo en FRENTE (coincide con el dibujo a ≤ 2 px):
TINTA_PUNO_FRENTE = [
    # Pliegue pulgar-índice y contorno interno del pulgar
    ([(437.5, 444.5), (449.0, 445.0), (460.5, 446.5)], 1.15),
    # Tres separaciones entre los dedos cerrados (sustituyen y completan «Tinta del cuello»)
    ([(424.5, 460.5), (432.5, 459.0), (441.0, 458.2), (448.5, 458.4)], 1.35),
    ([(427.5, 472.0), (437.0, 471.2), (445.5, 470.8), (451.5, 470.4)], 1.30),
    ([(433.5, 482.3), (443.5, 483.0), (451.0, 482.8), (457.0, 481.8)], 1.25),
    # Nudillos y tendón dorsal (solo donde el dibujo lleva trazo de tinta; los demás tendones van en sombra G)
    ([(446.5, 450.8), (453.5, 450.1), (458.5, 451.8)], 1.00),
    ([(449.0, 458.2), (454.5, 456.8), (459.0, 457.4)], 0.90),
    ([(464.5, 468.2), (472.5, 467.5), (479.0, 468.2)], 0.85),
]

SOMBRAS_PUNO_FRENTE = [
    # Sombra inferior de cada dedo cerrado y nudillos
    ([(430, 442), (446, 443), (462, 445)],               -2.2,  5.5, 0.72, "huso"),
    ([(423, 458), (436, 457), (451, 457)],               -2.8,  6.5, 0.86, "huso"),
    ([(426, 470), (439, 469), (454, 469)],               -2.8,  6.5, 0.88, "huso"),
    ([(432, 481), (445, 481), (459, 480)],               -2.8,  6.5, 0.88, "huso"),
    ([(437, 490), (456, 492), (478, 490), (498, 485)],   -3.5,  9.5, 0.92, "huso"),
    # Surcos entre tendones del dorso y sombra cálida de la muñeca al entrar en la manga
    ([(452, 454), (472, 455), (494, 456)],                0.0,  7.0, 0.68, "huso"),
    ([(454, 466), (476, 466), (498, 465)],                0.0,  7.5, 0.76, "huso"),
    ([(456, 478), (478, 478), (502, 475)],                0.0,  8.5, 0.84, "huso"),
    ([(496, 442), (505, 462), (512, 484)],                4.0, 16.0, 0.88, "huso"),
]

BRILLOS_PUNO_FRENTE = [
    # Lomo superior del pulgar, falanges iluminadas y tendones dorsales
    ([(432, 436), (450, 436), (470, 441)],                0.0,  6.0, 0.85, "huso"),
    ([(423, 452), (438, 451), (454, 451)],                0.0,  5.5, 0.75, "huso"),
    ([(458, 448), (478, 449), (494, 451)],                0.0,  5.2, 0.72, "huso"),
    ([(456, 461), (476, 461), (492, 461)],                0.0,  4.8, 0.68, "huso"),
    ([(458, 473), (476, 472), (490, 472)],                0.0,  4.4, 0.60, "huso"),
]

# 2. Mano derecha que cuelga (`mano.R`), pintada sobre la guía exacta del modelo v5:
# En FRENTE: pulgar en (285..294, 592..621), dedos curvados detrás en (270..305, 624..666)
TINTA_MANODER_FRENTE = [
    # Pliegue articular del pulgar y arco fino de la uña del pulgar
    ([(286.2, 605.2), (289.2, 604.6), (291.8, 605.2)], 0.95),
    ([(289.2, 614.5), (289.5, 618.8), (292.2, 619.6), (293.4, 615.5)], 0.80),
    # Separación suave entre índice y dedo medio en la cara exterior visible
    ([(274.5, 636.0), (278.0, 648.5), (284.5, 657.5)], 1.00),
]

SOMBRAS_MANODER_FRENTE = [
    # Hueco de la palma y dedos interiores tras el pulgar
    ([(282, 594), (283, 618), (286, 642), (294, 660)],  4.5, 12.0, 0.86, "huso"),
    ([(275, 560), (282, 576), (288, 590)],              3.0,  9.0, 0.55, "cae"),
]

BRILLOS_MANODER_FRENTE = [
    # Filo radial iluminado de la muñeca, índice exterior y dorso del pulgar
    ([(268, 575), (263, 608), (266, 640)],              0.0,  7.0, 0.78, "huso"),
    ([(286, 592), (288, 606), (290, 616)],              0.0,  4.8, 0.72, "huso"),
]

# En IZQUIERDA (dorso completo de `mano.R` mirando a cámara en x=456..533, y=568..660, más dedos cerrados de `mano.L` en x=546..584, y=426..475):
TINTA_PIEL_IZQUIERDA = [
    # Tendones suaves del dorso de `mano.R` y pliegue de muñeca/pulgar
    ([(476.0, 584.0), (488.0, 602.0), (500.0, 618.0)], 0.90),
    ([(470.0, 586.0), (477.0, 605.0), (483.0, 622.0)], 0.90),
    ([(464.0, 588.0), (467.0, 606.0), (469.0, 622.0)], 0.85),
    ([(510.0, 595.0), (513.5, 597.5), (516.5, 596.5)], 0.85),
    # Separación de falanges de `mano.L` vistas de perfil
    ([(552.0, 448.5), (562.0, 447.8), (572.0, 448.5)], 1.05),
    ([(556.0, 458.5), (566.0, 458.2), (576.0, 459.0)], 1.05),
    ([(560.0, 468.5), (570.0, 468.8), (579.0, 469.5)], 1.00),
]

SOMBRAS_PIEL_IZQUIERDA = [
    # Sombra cubital del dorso de `mano.R` y valles entre tendones
    ([(460, 574), (458, 606), (458, 642)],             -2.5,  8.5, 0.78, "huso"),
    ([(473, 586), (483, 608), (492, 626)],              0.0,  5.5, 0.55, "huso"),
    ([(467, 588), (472, 610), (476, 628)],              0.0,  5.5, 0.58, "huso"),
    # Sombra inferior de dedos de `mano.L`
    ([(552, 447), (566, 447), (580, 448)],             -2.0,  5.0, 0.75, "huso"),
    ([(556, 457), (570, 457), (582, 458)],             -2.0,  5.0, 0.78, "huso"),
    ([(560, 467), (572, 468), (583, 469)],             -2.0,  5.5, 0.80, "huso"),
    # Maléolo externo y tendón de Aquiles en los tobillos vistos desde `izquierda`
    ([(326, 998), (324, 1022), (328, 1042)],           -3.5,  9.0, 0.75, "huso"),
    ([(392, 998), (390, 1022), (395, 1042)],           -3.5,  9.0, 0.72, "huso"),
]

BRILLOS_PIEL_IZQUIERDA = [
    ([(482, 578), (496, 598), (510, 614)],              0.0,  7.5, 0.76, "huso"),
    ([(496, 620), (506, 638), (514, 650)],              0.0,  4.5, 0.70, "huso"),
    ([(344, 1002), (358, 1030), (376, 1054)],           0.0,  7.0, 0.68, "huso"),
    ([(412, 1002), (432, 1032), (456, 1056)],           0.0,  7.5, 0.70, "huso"),
]

# 3. Pies y tobillos en FRENTE (sobre la guía exacta del modelo v5: `pie.R` en x=304..382, `pie.L` en x=494..552):
SOMBRAS_PIES_FRENTE = [
    # Tobillo y tendones del empeine de `pie.R` (izquierda de la imagen)
    ([(368, 996), (362, 1018), (352, 1036)],            4.0, 10.0, 0.72, "huso"),
    ([(334, 1036), (324, 1050), (314, 1062)],           0.0,  5.5, 0.58, "huso"),
    # Tobillo y tendones del empeine de `pie.L` (derecha de la imagen)
    ([(504, 1002), (504, 1026), (506, 1048)],          -3.5,  9.0, 0.70, "huso"),
    ([(534, 1004), (536, 1028), (538, 1052)],           3.5,  9.0, 0.75, "huso"),
    ([(518, 1056), (518, 1072), (517, 1084)],           0.0,  5.0, 0.55, "huso"),
    ([(528, 1056), (529, 1072), (530, 1084)],           0.0,  5.0, 0.58, "huso"),
]

BRILLOS_PIES_FRENTE = [
    ([(354, 1002), (344, 1024), (332, 1044)],           0.0,  7.0, 0.72, "huso"),
    ([(514, 1008), (515, 1034), (515, 1058)],           0.0,  7.5, 0.74, "huso"),
    ([(524, 1060), (524, 1074), (523, 1084)],           0.0,  4.5, 0.68, "huso"),
]


def generar_piel_v7(carpeta_salida, carpeta_campos, blend_path):
    os.makedirs(carpeta_salida, exist_ok=True)
    W1, H1 = L.ANCHO_CUERPO, L.ALTO_CUERPO
    esc = L.ESC
    W4, H4 = W1 * esc, H1 * esc

    for vista in L.VISTAS_CUERPO:
        c4 = _leer_campo_4x(os.path.join(carpeta_campos, f"piel_{vista}.png"))
        z4 = _leer_campo_4x(os.path.join(carpeta_campos, f"piel_zonas_{vista}.png"))
        ao, curv, dom = c4[..., 0], c4[..., 1], c4[..., 3] > 0.5
        z_puno, z_manoder, z_pies = z4[..., 0], z4[..., 1], z4[..., 2]

        # Evitar pintar tinta sobre las uñas geométricas 3D (`Uñas.L` y `Uñas.R`) ni sobre la silueta exterior:
        unas_4x = _mascara_unas_4x(blend_path, vista, W4, H4, esc=esc)
        dom_1x = dom.reshape(H1, esc, W1, esc).mean(axis=(1, 3)) > 0.5
        int_1x = N.erosionar(dom_1x, 2.5)
        int_4x = np.asarray(Image.fromarray((int_1x.astype(np.uint8) * 255)).resize((W4, H4), Image.BILINEAR), np.float32) / 255.0

        # Base común guiada por la propia geometría 3D en los pies y manos (separación exacta de los dedos del pie y pliegues):
        # En los pies (`z_pies > 0.3`), las hendiduras entre dedos tienen `curv > 0.62` y `ao < 0.72`.
        hendidura_pies = np.clip((curv - 0.60) / 0.14, 0.0, 1.0) * np.clip((0.76 - ao) / 0.24, 0.0, 1.0) * z_pies * int_4x
        hendidura_pies *= (~unas_4x).astype(np.float32)
        # Esqueletizar las hendiduras entre dedos del pie a 1× -> pycairo 4× para que sean trazos limpios, no manchas:
        hend_1x = hendidura_pies.reshape(H1, esc, W1, esc).mean(axis=(1, 3))
        trazos_pies = N.extraer_trazos_tinta(hend_1x, (1.0 - hend_1x) * 200.0, esc_analisis=2, min_largo=4.0, max_hueco=2.0, min_grosor=0.85, max_grosor=1.45)
        r_ch = N.dibujar_trazos_4x(trazos_pies, W1, H1, esc=esc, punta_px=5.0).astype(np.float32)

        # Sombra y brillo anatómicos suaves de base en pies y manos a partir de AO y curvatura 3D (empalman sin costura entre las 4 vistas):
        g_ch = (np.clip((0.82 - ao) / 0.32, 0.0, 1.0) * 0.62 + np.clip((curv - 0.56) / 0.18, 0.0, 1.0) * 0.38) * np.clip(z_pies + 0.65 * z_manoder, 0.0, 1.0)
        b_ch = np.clip((0.46 - curv) / 0.16, 0.0, 1.0) * np.clip((ao - 0.86) / 0.12, 0.0, 1.0) * 0.55 * np.clip(z_pies + z_manoder, 0.0, 1.0)

        if vista == "frente":
            r_man = N.dibujar_trazos_4x(TINTA_PUNO_FRENTE + TINTA_MANODER_FRENTE, W1, H1, esc=esc, punta_px=6.0).astype(np.float32)
            r_ch = np.maximum(r_ch, r_man)
            g_dedos = N.blur_np(cinta_pliegue_4x(SOMBRAS_PUNO_FRENTE[:5] + SOMBRAS_MANODER_FRENTE + SOMBRAS_PIES_FRENTE, W1, H1, esc=esc), 2.2).astype(np.float32)
            g_tend = N.blur_np(cinta_pliegue_4x(SOMBRAS_PUNO_FRENTE[5:], W1, H1, esc=esc), 4.5).astype(np.float32)
            g_man = np.maximum(g_dedos, g_tend)
            b_man = N.blur_np(cinta_pliegue_4x(BRILLOS_PUNO_FRENTE + BRILLOS_MANODER_FRENTE + BRILLOS_PIES_FRENTE, W1, H1, esc=esc), 3.0).astype(np.float32)
            g_ch = np.maximum(g_ch, g_man)
            b_ch = np.maximum(b_ch, b_man)
        elif vista == "izquierda":
            r_man = N.dibujar_trazos_4x(TINTA_PIEL_IZQUIERDA, W1, H1, esc=esc, punta_px=6.0).astype(np.float32)
            r_ch = np.maximum(r_ch, r_man)
            g_man = N.blur_np(cinta_pliegue_4x(SOMBRAS_PIEL_IZQUIERDA, W1, H1, esc=esc), 2.2).astype(np.float32)
            b_man = N.blur_np(cinta_pliegue_4x(BRILLOS_PIEL_IZQUIERDA, W1, H1, esc=esc), 2.4).astype(np.float32)
            g_ch = np.maximum(g_ch, g_man)
            b_ch = np.maximum(b_ch, b_man)
        elif vista in ("espalda", "derecha"):
            # En espalda y derecha se ven talones, maléolos y cantos de los pies: reforzar sombra de tobillo/tendón de Aquiles
            g_ch = np.clip(g_ch * 1.15, 0.0, 1.0)

        r_ch *= int_4x * (~unas_4x).astype(np.float32)
        g_ch = np.clip(g_ch, 0.0, 1.0)
        b_ch = np.clip(b_ch * np.clip(1.0 - 1.2 * g_ch, 0.0, 1.0), 0.0, 1.0)

        # Cobertura A: 1 en manos, antebrazos y pies visibles; 0 en la zona alta del cuello de Cuerpo (oculta) y en la palma derecha vista de canto:
        cob_1x = N.dilatar(dom_1x, 5.0).astype(float)
        cob_1x[:340, :] = 0.0  # nada cerca del cuello/cabeza
        if vista == "derecha":
            # Desde la derecha del personaje (+X), la palma derecha está tapada por el cuerpo; dejar A=0 en esa mitad superior
            cob_1x[:750, :] = 0.0
        a_ch = np.asarray(Image.fromarray((N.blur_np(cob_1x, 0.9) * 255).astype(np.uint8)).resize((W4, H4), Image.BILINEAR), np.float32) / 255.0

        rgba = np.stack([r_ch, g_ch, b_ch, a_ch], -1)
        ruta = os.path.join(carpeta_salida, f"piel_{vista}.png")
        Image.fromarray(np.clip(np.round(rgba * 255.0), 0, 255).astype(np.uint8), "RGBA").save(ruta)
        print(f"PIEL_V7 {vista:9s}: guardada (R>0.2={(r_ch>0.2).sum():5d} px, G>0.2={(g_ch>0.2).sum():6d} px, B>0.2={(b_ch>0.2).sum():6d} px)")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--carpeta", default=os.path.join(ANIME, "construido", "laminas_v7"))
    ap.add_argument("--campos", default=os.path.join(ANIME, "construido", "aux_pintado_v7", "campos"))
    ap.add_argument("--blend", default=os.path.join(ANIME, "Jesus_anime_v5.blend"))
    args = ap.parse_args()
    generar_piel_v7(os.path.abspath(args.carpeta), os.path.abspath(args.campos), os.path.abspath(args.blend))
