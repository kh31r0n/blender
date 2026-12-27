"""Etapas 3 y 4: Calco frontal prenda a prenda (túnica y manto) con aislamiento estricto, eliminación de silueta,
descomposición de luz mixta, completado manual de zonas tapadas y entintado limpio a 4× con pycairo.

Uso:
    python3 pintado/calco_frente.py --carpeta construido/laminas_v4
"""
import argparse, math, os, subprocess, sys
AQUI = os.path.dirname(os.path.abspath(__file__))
ANIME = os.path.dirname(AQUI)
if ANIME not in sys.path: sys.path.insert(0, ANIME)

import numpy as np
from PIL import Image, ImageDraw
from pintado import laminas as L, encaje as E, entintado as N


def _poligono_mask(w, h, pts):
    im = Image.new("L", (w, h), 0)
    ImageDraw.Draw(im).polygon([tuple(p) for p in pts], fill=255)
    return np.asarray(im) > 127


def _linea_mask(w, h, polilineas, ancho):
    im = Image.new("L", (w, h), 0)
    dr = ImageDraw.Draw(im)
    for pts in polilineas:
        dr.line([tuple(p) for p in pts], fill=255, width=int(round(ancho)), joint="curve")
    return np.asarray(im) > 127


def renderizar_auxiliares_frente(blend_path, carpeta_aux):
    """Renderiza desde Blender a 1× (864×1152) el mapa ID por objeto y la luz solar 3D por separado para túnica y manto."""
    os.makedirs(carpeta_aux, exist_ok=True)
    id_p = os.path.join(carpeta_aux, "aux_id.png")
    lt_p = os.path.join(carpeta_aux, "aux_luz_tunica.png")
    lm_p = os.path.join(carpeta_aux, "aux_luz_manto.png")

    # Si ya existen y son más recientes que el .blend, reutilizarlos.
    if all(os.path.exists(p) and os.path.getmtime(p) >= os.path.getmtime(blend_path) for p in (id_p, lt_p, lm_p)):
        return id_p, lt_p, lm_p

    codigo = f"""
import os, sys
sys.path[:0] = [{ANIME!r}, {os.path.join(ANIME, 'medidas')!r}]
import bpy, jesus as J, tema_anime as T, comparar_cuerpo as CU

r = bpy.data.objects['Esqueleto de Jesús']
J.poner(r, 'Con el manto')
sc = bpy.context.scene
T.render(sc, 864, 1152, 8)
sc.render.film_transparent = True
CU.camara(0, 0, 864, 1152, 1)

for o in bpy.data.objects:
    if o.type == 'MESH':
        for m in o.modifiers:
            if m.name == 'Línea': m.show_render = False
for n in ('Tinta de la túnica', 'Tinta del manto', 'Tinta del cuello'):
    if n in bpy.data.objects: bpy.data.objects[n].hide_render = True

# 1. Luz solar 3D de la Túnica sola (sin que el Manto o la mano la oculten a cámara, pero conservando las sombras arrojadas!)
for m in bpy.data.materials:
    if not m.node_tree: continue
    nn, ln = m.node_tree.nodes, m.node_tree.links
    em = next((x for x in nn if x.type == 'EMISSION'), None)
    figs = [x for x in nn if x.type == 'GROUP' and x.node_tree and x.node_tree.name.startswith('Anime: figura')]
    if em and figs:
        ln.new(figs[0].outputs['Luz'], em.inputs[0])

ob_manto = bpy.data.objects['Manto']
ob_tunica = bpy.data.objects['Túnica']
# Mostrar a cámara solo la prenda cuya luz y dominio completo medimos (los demás objetos siguen dando sombra solar 3D!):
todos_mesh = [o for o in bpy.data.objects if o.type == 'MESH']
for o in todos_mesh:
    o.visible_camera = (o == ob_manto)
sc.render.filepath = {lm_p!r}
bpy.ops.render.render(write_still=True)

for o in todos_mesh:
    o.visible_camera = (o == ob_tunica)
sc.render.filepath = {lt_p!r}
bpy.ops.render.render(write_still=True)

for o in todos_mesh:
    o.visible_camera = True

# 2. Mapa ID nítido sin filtro
sc.eevee.taa_render_samples = 1
sc.render.filter_size = 0.01
colores = {{'Túnica':(1,0,0,1), 'Manto':(0,1,0,1), 'Cíngulo':(0,0,1,1), 'Cuerpo':(1,1,0,1), 'Pelo':(1,0,1,1), 'Barba':(0,1,1,1), 'Cabeza':(0,1,1,1)}}
for o in bpy.data.objects:
    if o.type != 'MESH': continue
    k = next((c for c in colores if o.name == c or o.name.startswith(c + '.')), None)
    m = bpy.data.materials.new('ID_' + o.name)
    m.node_tree.nodes.clear()
    e = m.node_tree.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value = colores.get(k, (.5,.5,.5,1))
    ou = m.node_tree.nodes.new('ShaderNodeOutputMaterial')
    m.node_tree.links.new(e.outputs[0], ou.inputs[0])
    o.data.materials.clear(); o.data.materials.append(m)
sc.render.filepath = {id_p!r}
bpy.ops.render.render(write_still=True)
"""
    bl = os.environ.get("BLENDER") or (os.path.expanduser("~/.local/opt/blender/blender") if os.path.exists(os.path.expanduser("~/.local/opt/blender/blender")) else "blender")
    subprocess.run([bl, "-b", blend_path, "--factory-startup", "-noaudio", "--python-exit-code", "1", "--python-expr", codigo], check=True)
    return id_p, lt_p, lm_p


def _deformar_mascara_modelo_a_dibujo(arr_mod, pares):
    """Pasa un mapa (H, W) del espacio del modelo al espacio del dibujo (donde viven las láminas)."""
    if not pares:
        return arr_mod
    H, W = arr_mod.shape[:2]
    # Queremos saber en cada píxel del dibujo (xd, yd) qué valor tenía el modelo en (xm, ym): pares invertidos!
    pares_inv = [(b, a) for a, b in pares]
    yy, xx = np.mgrid[0:H, 0:W]
    pts = np.stack([xx.ravel() + 0.5, yy.ravel() + 0.5], 1)
    src_xy = L.deformar_xy(pts, pares_inv)
    xi = np.clip(np.floor(src_xy[:, 0]).astype(int), 0, W - 1)
    yi = np.clip(np.floor(src_xy[:, 1]).astype(int), 0, H - 1)
    return arr_mod[yi, xi].reshape(arr_mod.shape)


def _catmull_2d(pts, pasos=32):
    P = np.asarray(pts, float)
    if len(P) < 3:
        t = np.linspace(0.0, 1.0, pasos)[:, None]
        return P[0] * (1.0 - t) + P[-1] * t
    P = np.concatenate([2 * P[:1] - P[1:2], P, 2 * P[-1:] - P[-2:-1]], 0)
    m = len(P) - 3
    x = np.linspace(0.0, 1.0, pasos) * m
    k = np.minimum(x.astype(int), m - 1)
    f = (x - k)[:, None]
    a, b, c, d = P[k], P[k + 1], P[k + 2], P[k + 3]
    return 0.5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f * f + (3 * b - a - 3 * c + d) * f ** 3)


# ---- Pliegues manuales suaves para completar zonas tapadas (mano, cuerda, manto) --------------------------------
# Cada entrada: (puntos_control_xy_1x, grosor_tinta_1x, desplazamiento_sombra_xy, ancho_sombra_1x, fuerza_sombra)
COMPLETAR_TUNICA = [
    # Continuación orgánica de los frunces de la cintura bajo el cíngulo (y = 468..532)
    ([(324, 468), (322, 496), (319, 526)], 1.25, (4.0, 0.0), 6.5, 0.65),
    ([(346, 470), (343, 498), (339, 530)], 1.20, (4.0, 0.0), 6.0, 0.60),
    ([(373, 472), (372, 504), (371, 540)], 1.25, (-4.0, 0.0), 6.5, 0.65),
    ([(402, 462), (408, 512), (415, 590)], 1.30, (-5.0, 0.0), 7.5, 0.65),
    # Pliegues suaves de caída natural bajo la mano y el manto (visibles solo al girar o en «Saludo»)
    ([(446, 315), (439, 385), (431, 455), (427, 525)], 1.20, (-4.5, 0.0), 7.0, 0.55),
    ([(474, 340), (468, 445), (461, 585), (455, 745)], 1.25, (5.0, 0.0), 8.0, 0.55),
    ([(504, 545), (502, 665), (503, 815)], 1.20, (5.5, 0.0), 8.0, 0.55),
    # Continuación de dos pliegues de la falda bajo la vuelta diagonal del manto
    ([(330, 555), (329, 650), (327, 748)], 1.35, (4.5, 0.0), 7.5, 0.65),
    ([(368, 560), (369, 635), (371, 705)], 1.35, (-4.5, 0.0), 7.5, 0.65),
]

COMPLETAR_MANTO = [
    # Continuación curva de los pliegues diagonales de la vuelta por detrás de los dos cabos colgantes y borlas
    ([(322, 578), (355, 558), (392, 530), (424, 498)], 1.65, (2.0, 4.5), 7.5, 0.85),
    ([(316, 624), (354, 598), (396, 560), (432, 514)], 1.75, (2.0, 5.0), 8.5, 0.88),
    ([(314, 676), (355, 645), (398, 598), (438, 535)], 1.75, (2.0, 5.0), 8.5, 0.88),
    ([(315, 725), (356, 690), (402, 636)], 1.65, (2.0, 4.5), 7.5, 0.82),
    # Pliegues recogidos bajo los dedos de la mano izquierda
    ([(458, 418), (453, 458), (457, 504)], 1.50, (4.0, 0.0), 6.5, 0.80),
    ([(478, 418), (472, 460), (471, 504)], 1.45, (-4.0, 0.0), 6.5, 0.80),
    ([(504, 415), (496, 462), (498, 518)], 1.35, (4.0, 0.0), 6.5, 0.75),
]


def _pintar_sombra_manual_4x(lista_comp, mask_zona_oculta_1x, w1, h1, esc=4):
    """Pinta bandas de sombra afinadas en sus extremos a 4× únicamente dentro de `mask_zona_oculta_1x`."""
    trazos_sombra = [(_catmull_2d(pts, 40) + np.array([dx, dy]), ancho_s) for pts, _, (dx, dy), ancho_s, _ in lista_comp]
    pesos = [fuerza for *_, fuerza in lista_comp]
    if not trazos_sombra:
        return np.zeros((h1 * esc, w1 * esc), float)
    s4 = np.zeros((h1 * esc, w1 * esc), float)
    for tr, fz in zip(trazos_sombra, pesos):
        s4 = np.maximum(s4, N.dibujar_trazos_4x([tr], w1, h1, esc=esc, punta_px=16.0) * fz)
    z4 = np.asarray(
        Image.fromarray((N.blur_np(mask_zona_oculta_1x.astype(float), 3.0) * 255).astype(np.uint8)).resize((w1 * esc, h1 * esc), Image.BILINEAR),
        float,
    ) / 255.0
    return s4 * z4


def _recortar_trazos_a_mascara(lista_comp, mask_oculta_1x):
    """Recorta las curvas Catmull-Rom de completado manual para que solo actúen en la zona oculta (+1.5 px de unión)."""
    m_ext = N.dilatar(mask_oculta_1x, 1.5)
    H, W = m_ext.shape
    out = []
    for pts, g, *_ in lista_comp:
        C = _catmull_2d(pts, 80)
        xs, ys = C[:, 0], C[:, 1]
        adentro = m_ext[np.clip(ys.astype(int), 0, H - 1), np.clip(xs.astype(int), 0, W - 1)]
        ini = None
        for k, ok in enumerate(adentro):
            if ok and ini is None:
                ini = k
            elif not ok and ini is not None:
                if k - ini >= 5:
                    tr = np.stack([xs[ini:k], ys[ini:k]], 1)
                    out.append((tr, np.full(len(tr), g)))
                ini = None
        if ini is not None and len(C) - ini >= 5:
            tr = np.stack([xs[ini:], ys[ini:]], 1)
            out.append((tr, np.full(len(tr), g)))
    return out


def construir_laminas_ropa_frente(carpeta_salida, blend_path=None, carpeta_diag=None):
    """Genera `tunica_frente.png` y `manto_frente.png` (3456 × 4608 RGBA 8-bit Non-Color) y comprueba la precisión."""
    os.makedirs(carpeta_salida, exist_ok=True)
    blend_path = blend_path or os.path.join(ANIME, "Jesus_anime_v4.blend")
    aux_dir = carpeta_diag or os.path.join(ANIME, "construido", "aux_pintado")
    id_p, lt_p, lm_p = renderizar_auxiliares_frente(blend_path, aux_dir)

    ref = np.asarray(Image.open(os.path.join(ANIME, "referencia", "jesus_cuerpo.jpg")).convert("RGB"), float)
    H1, W1 = ref.shape[:2]
    lum = ref @ np.array([0.299, 0.587, 0.114])
    r_b = ref[..., 0] - ref[..., 2]

    idm = np.asarray(Image.open(id_p).convert("RGBA"), float) / 255.0
    pares = E.encajes_por_pieza()

    # Máscaras geométricas 3D deformadas al espacio exacto del dibujo 1× (precisión ≤ 0.86 px!):
    tun_3d = _deformar_mascara_modelo_a_dibujo((idm[..., 0] > 0.7) & (idm[..., 1] < 0.3) & (idm[..., 2] < 0.3) & (idm[..., 3] > 0.5), pares["tunica"]["frente"])
    man_3d = _deformar_mascara_modelo_a_dibujo((idm[..., 1] > 0.7) & (idm[..., 0] < 0.3) & (idm[..., 2] < 0.3) & (idm[..., 3] > 0.5), pares["manto"]["frente"])
    cue_3d = (idm[..., 2] > 0.7) & (idm[..., 0] < 0.3) & (idm[..., 1] < 0.3) & (idm[..., 3] > 0.5)
    pie_3d = (idm[..., 0] > 0.7) & (idm[..., 1] > 0.7) & (idm[..., 2] < 0.3) & (idm[..., 3] > 0.5)
    pel_3d = (idm[..., 0] > 0.7) & (idm[..., 2] > 0.7) & (idm[..., 1] < 0.3) & (idm[..., 3] > 0.5)
    cab_3d = (idm[..., 1] > 0.7) & (idm[..., 2] > 0.7) & (idm[..., 0] < 0.3) & (idm[..., 3] > 0.5)

    lt_rgba = _deformar_mascara_modelo_a_dibujo(np.asarray(Image.open(lt_p).convert("RGBA"), float) / 255.0, pares["tunica"]["frente"])
    lm_rgba = _deformar_mascara_modelo_a_dibujo(np.asarray(Image.open(lm_p).convert("RGBA"), float) / 255.0, pares["manto"]["frente"])
    luz_tun, dom_tun_completo = lt_rgba[..., 0], lt_rgba[..., 3] > 0.5
    luz_man, dom_man_completo = lm_rgba[..., 0], lm_rgba[..., 3] > 0.5

    # Máscaras explícitas de elementos que se superponen en el dibujo (mano, cuerda con borlas, puño de lino, pelo):
    mano_izq_dib = _poligono_mask(W1, H1, [
        (417, 444), (425, 432), (455, 431), (484, 441), (496, 444),
        (498, 481), (476, 493), (446, 496), (427, 489), (418, 470),
    ]) | (pie_3d & _poligono_mask(W1, H1, [(410, 425), (522, 425), (522, 502), (410, 502)]))

    mano_der_dib = _poligono_mask(W1, H1, [(248, 560), (313, 571), (313, 680), (248, 680)])
    cuello_piel_dib = _poligono_mask(W1, H1, [
        (366, 220), (492, 220), (482, 257), (466, 268), (450, 276),
        (434, 282), (425, 302), (416, 322), (411, 304), (406, 281), (390, 274), (378, 264),
    ]) | (pie_3d & _poligono_mask(W1, H1, [(355, 210), (505, 210), (505, 330), (355, 330)]))

    cuerda_dib = cue_3d | _poligono_mask(W1, H1, [(333, 473), (422, 476), (403, 498), (334, 495)]) | \
                 _linea_mask(W1, H1, [[(354, 490), (346, 525), (341, 585), (339, 648)], [(368, 492), (366, 550), (365, 608), (364, 672)]], 15) | \
                 _poligono_mask(W1, H1, [(329, 610), (350, 610), (351, 658), (328, 658)]) | \
                 _poligono_mask(W1, H1, [(353, 630), (376, 630), (377, 680), (352, 680)])

    pelo_dib = pel_3d | cab_3d | ((lum < 95) & (r_b > 16) & _poligono_mask(W1, H1, [(352, 200), (518, 200), (515, 288), (470, 262), (395, 262), (358, 288)]))

    puno_lino_dib = _poligono_mask(W1, H1, [(484, 431), (534, 434), (561, 498), (543, 540), (524, 555), (502, 526), (492, 490), (497, 478), (495, 444)])
    puno_lino_int = _poligono_mask(W1, H1, [(487, 478), (501, 442), (526, 480), (524, 536), (503, 522)])
    reves_manto_dib = _poligono_mask(W1, H1, [(588, 560), (620, 635), (622, 695), (615, 760), (595, 798), (576, 818), (566, 790), (575, 725), (585, 650)]) & (lum < 64)

    # Dominio frontal del manto: man_3d ya oculta la espalda del manto tras el tronco; solo rellenamos mano y cabos de cuerda!
    relleno_mano_man = mano_izq_dib & _poligono_mask(W1, H1, [(424, 428), (496, 428), (496, 498), (424, 498)])
    relleno_cuerda_man = cuerda_dib & _poligono_mask(W1, H1, [(326, 494), (415, 494), (382, 682), (326, 682)])
    tira_trasera_man = _poligono_mask(W1, H1, [(280, 440), (344, 440), (336, 548), (280, 548)])
    dom_manto = N.abrir_bin(N.cerrar_bin((man_3d | relleno_mano_man | relleno_cuerda_man) & (~puno_lino_dib) & (~puno_lino_int) & (~tira_trasera_man), 3.0), 1.5)
    dom_tunica = N.abrir_bin(N.cerrar_bin(dom_tun_completo, 2.5), 1.5) & (~N.erosionar(cuello_piel_dib, 1.0))

    # =========================================================================
    # 1. TÚNICA (frente)
    # =========================================================================
    borde_puno_izq = N.dilatar(puno_lino_dib, 2.5) & (~N.erosionar(puno_lino_dib, 5.5))
    # Excluir también la franja de sombra arrojada bajo la vuelta y bajo la lengua del manto (la sombra 3D ya la pone luz_tun):
    bajo_manto_extra = N.dilatar(dom_manto & (np.arange(H1)[:, None] > 560), 15.0)
    tapa_tunica = (
        N.dilatar(mano_izq_dib | mano_der_dib | cuerda_dib | pelo_dib | cuello_piel_dib | puno_lino_int, 5.5)
        | N.dilatar(dom_manto & (~N.erosionar(puno_lino_dib, 4.0)), 7.5)
        | bajo_manto_extra
        | N.dilatar(borde_puno_izq, 3.0)
    )
    interior_dom_tun = N.erosionar(dom_tunica, 4.5) & (~(N.dilatar(~dom_tunica, 15.0) & (np.arange(H1)[:, None] > 952)))
    # Rechazar cualquier píxel rojizo/terracota (incluso tinta negra-rojiza del borde del manto como RGB [39,6,0]!):
    es_lino_o_tinta = (ref[..., 0] < np.maximum(ref[..., 1], 1.0) * 1.38) & (r_b < 54)
    vis_tunica = N.abrir_bin(interior_dom_tun & (~tapa_tunica) & es_lino_o_tinta, 1.5)

    lum_tun = N.difundir_interior(lum, vis_tunica)

    # Tinta de pliegues internos de la túnica (solo hendiduras nítidas reales, sin convertir bordes suaves de sombra en rayas oscuras):
    md_t = N.blur_np(lum_tun, 3.0)
    fn_t = N.blur_np(lum_tun, 0.45)
    contraste_t = md_t - fn_t
    yy_grid = np.arange(H1)[:, None]
    umbral_c = np.where(yy_grid > 560, 7.6, 7.2)
    tope_lum = np.where((yy_grid >= 310) & (yy_grid <= 485), 156.0, 145.0)
    mask_tinta_tun = np.clip((contraste_t - umbral_c) / 7.0, 0.0, 1.0) * np.clip((tope_lum - fn_t) / 30.0, 0.0, 1.0)
    mask_tinta_tun *= N.erosionar(vis_tunica, 2.0).astype(float)

    trazos_tun = N.extraer_trazos_tinta(mask_tinta_tun, lum_tun, esc_analisis=2, min_largo=8.0, max_hueco=3.0, min_grosor=0.90, max_grosor=2.15)
    oculta_tun = dom_tunica & (~vis_tunica) & (~N.dilatar(cuello_piel_dib, 1.5))
    trazos_tun_comp = _recortar_trazos_a_mascara(COMPLETAR_TUNICA, oculta_tun)
    # Modular la fuerza del trazo según la profundidad real del pliegue en el lino (trazos suaves en pecho/manga, más firmes en cintura/bajo):
    fuerza_tun_1x = np.clip((166.0 - N.blur_np(lum_tun, 0.8)) / 62.0, 0.42, 1.0)
    fuerza_tun_4x = np.asarray(Image.fromarray((fuerza_tun_1x * 255).astype(np.uint8)).resize((W1 * L.ESC, H1 * L.ESC), Image.BILINEAR), float) / 255.0
    tinta_tun_vis_4x = N.dibujar_trazos_4x(trazos_tun, W1, H1, esc=L.ESC) * fuerza_tun_4x
    tinta_tun_comp_4x = N.dibujar_trazos_4x(trazos_tun_comp, W1, H1, esc=L.ESC) * 0.62
    tinta_tun_4x = np.maximum(tinta_tun_vis_4x, tinta_tun_comp_4x)

    # Umbrales de túnica (sol ≈ 205, sombra ≈ 150) con envolvente amplia para pliegues largos limpios sin motas:
    lum_tun_sin_tinta = N.blur_np(N.difundir_interior(lum_tun, vis_tunica & (mask_tinta_tun < 0.25), escalas=(6.0, 3.0, 1.2)), 2.8)
    lum_tun_env = N.blur_np(lum_tun_sin_tinta, 30.0)
    umbral_som_tun = luz_tun * 197.0 + (1.0 - luz_tun) * 149.0
    peso_vis_t = N.blur_np(vis_tunica.astype(float), 2.5)
    som_abs_t = np.clip((umbral_som_tun - lum_tun_sin_tinta) / 16.0, 0.0, 1.0)
    som_rel_t = np.clip(((lum_tun_env - lum_tun_sin_tinta) - 8.2) / 8.0, 0.0, 1.0) * luz_tun
    campo_som_tun = N.blur_np(np.maximum(som_abs_t, som_rel_t) * peso_vis_t, 1.1)
    sombra_tun_4x = N.forma_limpia_4x(campo_som_tun, lum_tun_sin_tinta, esc=L.ESC)
    sombra_tun_4x = np.maximum(sombra_tun_4x, _pintar_sombra_manual_4x(COMPLETAR_TUNICA, oculta_tun, W1, H1, esc=L.ESC))

    campo_bri_tun = np.clip((lum_tun_sin_tinta - 212.0) / 13.0, 0.0, 1.0) * peso_vis_t
    brillo_tun_4x = N.forma_limpia_4x(campo_bri_tun, lum_tun_sin_tinta, esc=L.ESC)

    cob_tun_1x = N.dilatar(dom_tunica, 6.0).astype(float)
    cob_tun_4x = np.asarray(Image.fromarray((N.blur_np(cob_tun_1x, 0.8) * 255).astype(np.uint8)).resize((W1 * L.ESC, H1 * L.ESC), Image.BILINEAR), float) / 255.0

    # =========================================================================
    # 2. MANTO (frente)
    # =========================================================================
    tapa_manto = N.dilatar(mano_izq_dib | mano_der_dib | cuerda_dib | puno_lino_dib | puno_lino_int | pelo_dib | reves_manto_dib, 4.5)
    interior_dom_man = N.erosionar(dom_manto, 4.5)
    es_color_manto_o_tinta = ((r_b > 34) & (ref[..., 0] > ref[..., 1] * 1.26)) | (lum < 72)
    vis_manto = N.abrir_bin(interior_dom_man & (~tapa_manto) & es_color_manto_o_tinta, 1.5)

    lum_man = N.difundir_interior(lum, vis_manto)

    md_m = N.blur_np(lum_man, 3.2)
    fn_m = N.blur_np(lum_man, 0.40)
    contraste_m = md_m - fn_m
    mask_tinta_man = np.clip((contraste_m - 7.8) / 8.0, 0.0, 1.0) * np.clip((78.0 - fn_m) / 22.0, 0.0, 1.0)
    mask_tinta_man *= N.erosionar(vis_manto, 1.0).astype(float)

    trazos_man = N.extraer_trazos_tinta(mask_tinta_man, lum_man, esc_analisis=2, min_largo=6.0, max_hueco=3.0, min_grosor=1.0, max_grosor=2.9)
    oculta_man = dom_manto & (~vis_manto) & (~reves_manto_dib)
    trazos_man_comp = _recortar_trazos_a_mascara(COMPLETAR_MANTO, oculta_man)
    tinta_man_vis_4x = N.dibujar_trazos_4x(trazos_man, W1, H1, esc=L.ESC)
    tinta_man_4x = N.dibujar_trazos_4x(trazos_man + trazos_man_comp, W1, H1, esc=L.ESC)

    lum_man_sin_tinta = N.blur_np(N.difundir_interior(lum_man, vis_manto & (mask_tinta_man < 0.25), escalas=(6.0, 3.0, 1.2)), 2.0)
    lum_man_env = N.blur_np(lum_man_sin_tinta, 22.0)
    umbral_som_man = luz_man * 101.0 + (1.0 - luz_man) * 71.0
    peso_vis_m = N.blur_np(vis_manto.astype(float), 2.5)
    som_abs_m = np.clip((umbral_som_man - lum_man_sin_tinta) / 14.0, 0.0, 1.0)
    som_rel_m = np.clip(((lum_man_env - lum_man_sin_tinta) - 5.0) / 7.0, 0.0, 1.0) * luz_man
    campo_som_man = np.maximum(som_abs_m, som_rel_m) * peso_vis_m
    sombra_man_4x = N.forma_limpia_4x(campo_som_man, lum_man_sin_tinta, esc=L.ESC)
    sombra_man_4x = np.maximum(sombra_man_4x, _pintar_sombra_manual_4x(COMPLETAR_MANTO, oculta_man, W1, H1, esc=L.ESC))

    campo_bri_man = np.clip((lum_man_sin_tinta - 114.0) / 11.0, 0.0, 1.0) * peso_vis_m
    brillo_man_4x = N.forma_limpia_4x(campo_bri_man, lum_man_sin_tinta, esc=L.ESC)

    cob_man_1x = N.dilatar(dom_manto, 6.0).astype(float)
    cob_man_4x = np.asarray(Image.fromarray((N.blur_np(cob_man_1x, 0.8) * 255).astype(np.uint8)).resize((W1 * L.ESC, H1 * L.ESC), Image.BILINEAR), float) / 255.0

    # Guardar láminas 4× RGBA de 8 bits
    for nombre, r_ch, g_ch, b_ch, a_ch in (
        ("tunica_frente.png", tinta_tun_4x, sombra_tun_4x, brillo_tun_4x, cob_tun_4x),
        ("manto_frente.png", tinta_man_4x, sombra_man_4x, brillo_man_4x, cob_man_4x),
    ):
        rgba = np.stack([r_ch, g_ch, b_ch, a_ch], -1)
        Image.fromarray(np.clip(np.round(rgba * 255.0), 0, 255).astype(np.uint8), "RGBA").save(os.path.join(carpeta_salida, nombre))

    # =========================================================================
    # Comprobación cuantitativa Etapa 3 y Etapa 4 (sobre la zona visible del dibujo)
    # =========================================================================
    metricas = {}
    for clave, t4_vis, mask_ref_1x, vis_1x, trs in (
        ("tunica", tinta_tun_vis_4x, mask_tinta_tun >= 0.40, vis_tunica, trazos_tun),
        ("manto", tinta_man_vis_4x, mask_tinta_man >= 0.40, vis_manto, trazos_man),
    ):
        t1_vis = (t4_vis.reshape(H1, L.ESC, W1, L.ESC).mean(axis=(1, 3)) >= 0.25) & vis_1x
        d_a_dib = N.edt_2d(mask_ref_1x)[t1_vis]
        d_a_lam = N.edt_2d(t1_vis)[mask_ref_1x]
        p90_prec = float(np.percentile(d_a_dib, 90)) if len(d_a_dib) else 0.0
        med_prec = float(np.median(d_a_dib)) if len(d_a_dib) else 0.0
        pct_2px = float((d_a_dib <= 2.0).mean() * 100.0) if len(d_a_dib) else 100.0
        p90_cob = float(np.percentile(d_a_lam, 90)) if len(d_a_lam) else 0.0
        metricas[clave] = dict(trazos=len(trs), med_px=med_prec, p90_px=p90_prec, pct_2px=pct_2px, p90_cobertura_px=p90_cob)
        print(f"PINTADO {clave:7s} frente: {len(trs):2d} trazos | mediana {med_prec:.2f} px | P90 {p90_prec:.2f} px | ≤2px: {pct_2px:.1f}% | cobertura pliegues P90 {p90_cob:.2f} px")

    # Comprobar contaminación cruzada en zonas prohibidas (dedos (432,452) en túnica, cuerda en túnica/manto):
    t_tun_1x = tinta_tun_4x.reshape(H1, L.ESC, W1, L.ESC).mean(axis=(1, 3))
    dedos_en_tun = float(t_tun_1x[mano_izq_dib & (~_linea_mask(W1, H1, [c[0] for c in COMPLETAR_TUNICA], 5))].max())
    print(f"PINTADO restos de mano en túnica (fuera de pliegues continuados): máx={dedos_en_tun:.3f}")

    # Guardar previsualizaciones legibles de cada lámina sola para inspección visual a tamaño completo:
    if carpeta_diag:
        for clave, r_ch, g_ch, b_ch, a_ch, col_sol, col_med, col_som, col_cla in (
            ("tunica", tinta_tun_4x, sombra_tun_4x, brillo_tun_4x, cob_tun_4x, (213, 195, 165), (187, 165, 136), (154, 134, 113), (232, 216, 188)),
            ("manto", tinta_man_4x, sombra_man_4x, brillo_man_4x, cob_man_4x, (159, 95, 68), (125, 72, 54), (87, 48, 38), (178, 111, 80)),
        ):
            # Vista 1: lámina simulada sobre los tonos reales de su prenda (fondo gris neutro fuera de A)
            c = np.full((H1 * L.ESC, W1 * L.ESC, 3), 235.0)
            base = np.array(col_sol, float)[None, None, :]
            base = base * (1.0 - b_ch[..., None]) + np.array(col_cla, float)[None, None, :] * b_ch[..., None]
            base = base * (1.0 - g_ch[..., None]) + np.array(col_med, float)[None, None, :] * g_ch[..., None]
            base = base * (1.0 - r_ch[..., None]) + np.array([38.0, 15.0, 6.0])[None, None, :] * r_ch[..., None]
            c = c * (1.0 - a_ch[..., None]) + base * a_ch[..., None]
            # Guardar a 2× (1728 × 2304) para inspección nítida a tamaño completo
            vis_im = Image.fromarray(np.clip(c, 0, 255).astype(np.uint8)).resize((W1 * 2, H1 * 2), Image.LANCZOS)
            vis_im.save(os.path.join(carpeta_diag, f"vista_sola_{clave}_frente.png"))
    return metricas


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--carpeta", default=os.path.join(ANIME, "construido", "laminas_v4"))
    ap.add_argument("--blend", default=os.path.join(ANIME, "Jesus_anime_v4.blend"))
    ap.add_argument("--diag", default=None)
    args = ap.parse_args()
    construir_laminas_ropa_frente(os.path.abspath(args.carpeta), os.path.abspath(args.blend), os.path.abspath(args.diag) if args.diag else None)
