"""Mejora las láminas frontales de ropa (`tunica_frente.png` y `manto_frente.png`) en `construido/laminas_v7/` para la v7.

Corrige los tres defectos señalados tras la v6 sin tocar ni un vértice de `Jesus_anime_v5.blend`:
1. Canal R vacío (0) en el frente: conserva intactas las cintas 3D de la v5 («Tinta de la túnica» y «Tinta del manto»),
   sin escaleras y con sus 35+ trazos limpios cuando `raiz.tinta = 1`.
2. Túnica sin manchas flotantes (ni en (372, 918), ni en (393, 448), ni el bloque de (469, 900)): cada sombra nace de un
   pliegue real en pycairo a 4×, acompaña al surco por su lado en sombra y acaba en punta.
3. Manto con brillos finos y siguiendo el lomo iluminado de cada pliegue (para proyectarse con el tono cálido `Claro`
   de «Manto teja», `#B26F50`, en lugar del grisáceo de mezcla blanca).

Trabaja en el espacio de cámara directo de `Jesus_anime_v5.blend` (`encajes_por_pieza={}`), de modo que las sombras y
brillos encajan a 0,0 px con las cintas 3D y empalman sin salto con las vistas laterales.

Uso:
    python3 capas/mejorar_ropa_frente.py --carpeta construido/laminas_v7 --blend Jesus_anime_v5.blend
"""
import argparse, math, os, subprocess, sys
AQUI = os.path.dirname(os.path.abspath(__file__))
ANIME = os.path.dirname(AQUI)
if ANIME not in sys.path:
    sys.path.insert(0, ANIME)

import cairo
import numpy as np
from PIL import Image
from pintado import laminas as L, entintado as N


def catmull_2d(pts, pasos=48):
    P = np.asarray(pts, float)
    if len(P) < 2:
        return P
    if len(P) == 2:
        t = np.linspace(0.0, 1.0, pasos)[:, None]
        return P[0] * (1.0 - t) + P[1] * t
    P = np.concatenate([2 * P[:1] - P[1:2], P, 2 * P[-1:] - P[-2:-1]], 0)
    m = len(P) - 3
    x = np.linspace(0.0, 1.0, pasos) * m
    k = np.minimum(x.astype(int), m - 1)
    f = (x - k)[:, None]
    a, b, c, d = P[k], P[k + 1], P[k + 2], P[k + 3]
    return 0.5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f * f + (3 * b - a - 3 * c + d) * f ** 3)


def cinta_pliegue_4x(lista_pliegues, w1, h1, esc=4):
    """Dibuja cuñas/bandas de sombra o brillo en pycairo a 4× que nacen de un pliegue y acaban en punta en ambos extremos.

    Cada elemento de `lista_pliegues`:
        (puntos_xy_1x, desplazamiento_normal_px, ancho_max_1x, fuerza, asimetria_punta)
    `desplazamiento_normal_px`: desplaza la banda hacia un lado de la línea del pliegue (+ = derecha al bajar, - = izquierda al bajar),
    dejando un borde limpio junto al surco de tinta y afinándose en ambos extremos.
    """
    W, H = int(w1 * esc), int(h1 * esc)
    acc = np.zeros((H, W), np.float32)

    for item in lista_pliegues:
        pts, despl, ancho_max, fuerza = item[:4]
        forma = item[4] if len(item) > 4 else "huso"
        C = catmull_2d(pts, pasos=max(36, int(len(pts) * 16))) * float(esc)
        if len(C) < 4:
            continue
        tang = np.gradient(C, axis=0)
        ln = np.maximum(np.linalg.norm(tang, axis=1, keepdims=True), 1e-8)
        tang /= ln
        # Normal hacia +X cuando el trazo baja (+Y):
        # tang = (0, 1) -> normal_der = (1, 0) => (tang_y, -tang_x)
        n_der = np.stack([tang[:, 1], -tang[:, 0]], 1)

        t = np.linspace(0.0, 1.0, len(C))
        if forma == "cae":       # nace ancho arriba (p. ej. bajo cintura o manto) y acaba en punta abajo
            perfil = (np.sin(math.pi * np.clip(t, 0.0, 1.0) ** 0.72) ** 0.75) * np.clip(t / 0.10, 0.15, 1.0) * ((1.0 - t) ** 0.45)
            perfil /= max(float(perfil.max()), 1e-6)
        elif forma == "sube":    # nace en punta arriba y ensancha hacia abajo (p. ej. hacia la cintura o el bajo)
            tr = 1.0 - t
            perfil = (np.sin(math.pi * np.clip(tr, 0.0, 1.0) ** 0.72) ** 0.75) * np.clip(tr / 0.10, 0.15, 1.0) * ((1.0 - tr) ** 0.45)
            perfil /= max(float(perfil.max()), 1e-6)
        else:                    # huso simétrico terminado en punta limpia en ambos extremos
            perfil = np.sin(math.pi * t) ** 0.78

        w_half = 0.5 * float(ancho_max) * float(esc) * perfil
        off = float(despl) * float(esc) * (0.35 + 0.65 * perfil)
        centro = C + n_der * off[:, None]
        izq = centro - n_der * w_half[:, None]
        der = centro + n_der * w_half[:, None]

        surf = cairo.ImageSurface(cairo.FORMAT_A8, W, H)
        ctx = cairo.Context(surf)
        ctx.set_antialias(cairo.ANTIALIAS_BEST)
        ctx.set_source_rgba(0, 0, 0, float(np.clip(fuerza, 0.0, 1.0)))
        ctx.move_to(float(C[0, 0]), float(C[0, 1]))
        for p in der[1:-1]:
            ctx.line_to(float(p[0]), float(p[1]))
        ctx.line_to(float(C[-1, 0]), float(C[-1, 1]))
        for p in izq[-2:0:-1]:
            ctx.line_to(float(p[0]), float(p[1]))
        ctx.close_path()
        ctx.fill()

        stride = surf.get_stride()
        buf = np.frombuffer(surf.get_data(), dtype=np.uint8).reshape(H, stride)[:, :W].astype(np.float32) / 255.0
        acc = np.maximum(acc, buf)
    return acc


def renderizar_dominios_frente(blend_path, carpeta_aux):
    """Renderiza desde `Jesus_anime_v5.blend` a 1× las máscaras de cobertura y luz solar de Túnica y Manto."""
    os.makedirs(carpeta_aux, exist_ok=True)
    lt_p = os.path.join(carpeta_aux, "v7_luz_tunica_frente.png")
    lm_p = os.path.join(carpeta_aux, "v7_luz_manto_frente.png")
    id_p = os.path.join(carpeta_aux, "v7_id_frente.png")
    if all(os.path.exists(p) and os.path.getmtime(p) >= os.path.getmtime(blend_path) for p in (lt_p, lm_p, id_p)):
        return lt_p, lm_p, id_p

    bl = os.environ.get("BLENDER") or (os.path.expanduser("~/.local/opt/blender/blender") if os.path.exists(os.path.expanduser("~/.local/opt/blender/blender")) else "blender")
    codigo = f"""
import os, sys, bpy
sys.path[:0] = [{ANIME!r}, {os.path.join(ANIME, 'medidas')!r}]
import jesus as J, tema_anime as T, comparar_cuerpo as CU

r = bpy.data.objects['Esqueleto de Jesús']
J.poner(r, 'Con el manto')
bpy.context.view_layer.update()
sc = bpy.context.scene
T.render(sc, 864, 1152, 8)
sc.render.film_transparent = True
CU.camara(0, 0, 864, 1152, 1)

for n in ('Tinta de la túnica', 'Tinta del manto', 'Tinta del cuello'):
    if n in bpy.data.objects: bpy.data.objects[n].hide_render = True
for o in bpy.data.objects:
    if o.type == 'MESH':
        for m in o.modifiers:
            if m.name == 'Línea': m.show_render = False

for m in bpy.data.materials:
    if not m.node_tree: continue
    nn, ln = m.node_tree.nodes, m.node_tree.links
    em = next((x for x in nn if x.type == 'EMISSION'), None)
    figs = [x for x in nn if x.type == 'GROUP' and x.node_tree and x.node_tree.name.startswith('Anime: figura')]
    if em and figs:
        ln.new(figs[0].outputs['Luz'], em.inputs[0])

todos = [o for o in bpy.data.objects if o.type == 'MESH' and o.name != 'Sombra de la cabeza']
for p_out, target in [({lt_p!r}, bpy.data.objects['Túnica']), ({lm_p!r}, bpy.data.objects['Manto'])]:
    for o in todos: o.visible_camera = (o == target)
    sc.render.filepath = p_out
    bpy.ops.render.render(write_still=True)
for o in todos: o.visible_camera = True

sc.eevee.taa_render_samples = 1
sc.render.filter_size = 0.01
def mk(n, c):
    m = bpy.data.materials.new(n); m.node_tree.nodes.clear()
    e = m.node_tree.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value = c
    ou = m.node_tree.nodes.new('ShaderNodeOutputMaterial'); m.node_tree.links.new(e.outputs[0], ou.inputs[0])
    return m
mt_tun, mt_man, mt_rev, mt_otr = mk('it',(1,0,0,1)), mk('im',(0,1,0,1)), mk('ir',(0,0,1,1)), mk('io',(1,1,0,1))
for o in todos:
    if o.name == 'Túnica': o.data.materials.clear(); o.data.materials.append(mt_tun)
    elif o.name == 'Manto':
        ns = max(len(o.data.materials), 2); o.data.materials.clear(); o.data.materials.append(mt_man)
        for _ in range(ns - 1): o.data.materials.append(mt_rev)
    else: o.data.materials.clear(); o.data.materials.append(mt_otr)
sc.render.filepath = {id_p!r}
bpy.ops.render.render(write_still=True)
"""
    subprocess.run([bl, "-b", blend_path, "--factory-startup", "-noaudio", "--python-exit-code", "1", "--python-expr", codigo], check=True)
    return lt_p, lm_p, id_p


# ---- Pliegues limpios de la túnica frontal (anclados a las cintas 3D de la v5 y a los pliegues del dibujo) -------
# (puntos_xy_1x, desplazamiento_normal_px, ancho_max_1x, fuerza, forma)
SOMBRAS_TUNICA_FRENTE = [
    # Escote y clavículas (nacen del borde del cuello y mueren en punta sobre el pecho alto)
    ([(372, 252), (366, 274), (360, 300)],  3.2,  7.5, 0.55, "cae"),
    ([(392, 258), (399, 286), (406, 316)],  3.5,  8.0, 0.62, "cae"),
    ([(464, 266), (455, 286), (446, 308)], -3.8,  8.5, 0.72, "cae"),
    ([(424, 315), (423, 338), (421, 362)],  3.0,  6.5, 0.52, "cae"),

    # Pecho hacia los frunces del cíngulo (sin manchas sueltas: todos llegan al cinturón y acaban en punta arriba)
    ([(328, 300), (325, 335), (331, 385), (334, 425), (328, 464)], -6.5, 14.5, 0.92, "huso"),
    ([(341, 362), (343, 405), (341, 445), (338, 474)],              3.8,  8.5, 0.68, "sube"),
    ([(356, 374), (364, 412), (380, 446), (394, 475)],              4.8, 10.5, 0.74, "sube"),
    ([(396, 352), (403, 390), (416, 424), (424, 452)],              4.8, 10.5, 0.66, "huso"),
    ([(431, 415), (420, 436), (406, 453), (396, 473)],              4.2,  9.5, 0.85, "sube"),
    ([(345, 454), (357, 462), (367, 474), (377, 482)],              3.2,  7.5, 0.88, "sube"),
    ([(372, 481), (385, 476), (400, 470)],                         -2.8,  6.5, 0.82, "huso"),
    # Continuación bajo el cíngulo y la mano (para giros y «Saludo»)
    ([(326, 472), (322, 502), (319, 535)],  3.5,  7.5, 0.72, "cae"),
    ([(342, 476), (339, 508), (336, 536)],  3.5,  7.5, 0.75, "cae"),
    ([(356, 482), (355, 512), (357, 538)],  3.2,  7.0, 0.68, "cae"),
    ([(448, 325), (441, 395), (433, 465), (428, 535)], -4.2,  9.0, 0.60, "huso"),
    ([(476, 345), (469, 450), (462, 585), (456, 720)],  4.8, 10.0, 0.58, "huso"),

    # Manga derecha (lado izquierdo de la imagen): axila, sangría del codo y caída interior del puño
    ([(314, 317), (319, 345), (329, 372), (334, 394)],  4.2,  9.5, 0.88, "huso"),
    ([(308, 362), (313, 398), (326, 434)],              4.2,  9.5, 0.86, "huso"),
    ([(294, 430), (305, 456), (322, 476)],              4.5, 10.0, 0.88, "huso"),
    ([(296, 365), (297, 398)],                          2.4,  5.5, 0.68, "huso"),
    ([(283, 418), (282, 444)],                          2.4,  5.5, 0.68, "huso"),
    ([(301, 458), (312, 500), (317, 542), (315, 576)],  6.2, 13.5, 0.86, "sube"),

    # Puño acampanado izquierdo (junto al puño que sujeta el manto)
    ([(500, 462), (514, 496), (528, 536)],  4.8, 11.0, 0.78, "sube"),
    ([(524, 448), (538, 488), (546, 528)],  3.8,  8.5, 0.58, "huso"),

    # Falda (y = 560..1035): columnas largas y limpias que nacen bajo el manto y terminan en punta — cero manchas flotantes
    ([(327, 735), (326, 805), (321, 888), (317, 965)],  4.5, 10.0, 0.88, "cae"),
    ([(350, 738), (352, 855), (348, 955), (345, 1018)], 4.0,  9.0, 0.66, "huso"),
    ([(370, 694), (374, 758), (381, 820), (389, 892)], -5.2, 11.5, 0.92, "cae"),
    ([(395, 692), (401, 762), (409, 835), (413, 895)],  5.2, 11.5, 0.62, "cae"),
    ([(420, 634), (418, 720), (413, 805), (414, 902)], -6.0, 13.5, 0.90, "cae"),
    ([(452, 795), (455, 885), (455, 960), (452, 1018)], 5.5, 12.5, 0.68, "huso"),
    # Valles profundos dentro del lado derecho en sombra (se leen como Sombra de Lino sobre Medio, sin bloques cuadrados):
    ([(500, 852), (508, 930), (520, 1008)],             5.5, 12.0, 0.88, "sube"),
    ([(541, 842), (549, 920), (556, 998)],              5.8, 12.5, 0.90, "sube"),
    ([(541, 560), (548, 680), (558, 804)],              4.2,  9.5, 0.80, "huso"),
]

BRILLOS_TUNICA_FRENTE = [
    # Hombro derecho y canto exterior iluminado de la manga derecha
    ([(364, 244), (332, 255), (304, 276)],              0.0, 13.0, 0.80, "huso"),
    ([(298, 282), (284, 355), (272, 445), (261, 540)],  0.0, 12.5, 0.78, "huso"),
    # Lomos iluminados del pecho alto
    ([(354, 282), (350, 338), (348, 398)],              0.0, 16.0, 0.62, "huso"),
    ([(380, 292), (382, 348), (388, 405)],              0.0, 18.0, 0.65, "huso"),
    ([(412, 325), (414, 368), (418, 406)],              0.0, 13.0, 0.52, "huso"),
    # Canto superior iluminado del puño acampanado izquierdo
    ([(492, 434), (516, 436), (538, 446)],              0.0,  7.0, 0.82, "huso"),
    # Lomos largos iluminados entre los valles de la falda
    ([(312, 745), (307, 865), (302, 995)],              0.0, 11.0, 0.70, "huso"),
    ([(338, 730), (337, 855), (333, 990)],              0.0, 11.5, 0.68, "huso"),
    ([(361, 715), (363, 845), (362, 985)],              0.0, 11.0, 0.65, "huso"),
    ([(388, 675), (394, 790), (398, 935)],              0.0, 12.0, 0.68, "huso"),
    ([(434, 650), (434, 790), (435, 955)],              0.0, 13.0, 0.58, "huso"),
]


# ---- Pliegues y lomos finos de brillo cálido en el manto frontal ------------------------------------------------
SOMBRAS_MANTO_FRENTE = [
    # Caída desde el hombro izquierdo y brazo
    ([(506, 239), (528, 250), (552, 260), (565, 269)],                              4.2,  9.5, 0.82, "huso"),
    ([(565, 269), (549, 277), (534, 310), (526, 350), (520, 392), (518, 426)],     -5.8, 12.5, 0.95, "huso"),
    ([(526, 248), (508, 276), (488, 308), (470, 342)],                             -5.2, 11.5, 0.88, "huso"),
    ([(540, 255), (524, 292), (504, 338), (487, 378), (478, 422)],                 -5.2, 11.5, 0.90, "huso"),
    ([(494, 348), (473, 384), (461, 411), (457, 424)],                              4.2,  9.5, 0.88, "sube"),
    ([(548, 284), (556, 312), (553, 344)],                                          3.8,  8.5, 0.72, "huso"),
    ([(560, 350), (545, 372), (531, 395), (524, 416)],                              5.2, 11.5, 0.85, "sube"),
    ([(572, 324), (588, 362), (601, 400)],                                         -4.2,  9.5, 0.75, "huso"),
    ([(597, 380), (575, 401), (545, 414), (529, 424)],                              5.2, 11.5, 0.94, "huso"),
    ([(524, 434), (550, 420), (576, 416), (598, 424), (616, 441)],                 -4.6, 10.5, 0.94, "huso"),
    ([(608, 468), (620, 505), (626, 544)],                                         -4.0,  9.0, 0.82, "huso"),

    # Vuelta diagonal por la cadera derecha (continúa limpia bajo los dos cordones y borlas del cíngulo)
    ([(322, 553), (365, 531), (405, 499), (440, 472)],                              4.2,  9.5, 0.88, "huso"),
    ([(316, 601), (366, 572), (410, 523), (444, 479)],                              4.8, 10.5, 0.92, "huso"),
    ([(311, 653), (365, 621), (414, 549), (448, 484)],                              4.8, 10.5, 0.92, "huso"),
    ([(308, 704), (365, 665), (418, 577), (451, 490)],                              4.8, 10.5, 0.90, "huso"),
    ([(308, 744), (363, 699), (424, 600), (454, 496)],                              4.4,  9.5, 0.86, "huso"),

    # Caída vertical delantera bajo el puño izquierdo (pliegues de cuchillo largos y afilados)
    ([(444, 505), (443, 620), (440, 738)],                                          3.0,  7.0, 0.72, "huso"),
    ([(457, 500), (459, 534), (461, 568)],                                          3.2,  7.0, 0.85, "cae"),
    ([(459, 572), (463, 673), (467, 762)],                                          4.5, 10.0, 0.82, "huso"),
    ([(470, 498), (472, 575), (477, 673), (482, 755), (487, 790)],                 -4.8, 10.5, 0.92, "huso"),
    ([(498, 522), (497, 605), (500, 698)],                                          3.8,  8.5, 0.78, "huso"),
    ([(510, 532), (512, 580), (506, 645), (500, 718)],                              4.2,  9.5, 0.82, "huso"),
    ([(527, 555), (523, 640), (527, 740), (531, 818)],                             -4.8, 10.5, 0.92, "huso"),
    ([(538, 585), (547, 707), (553, 790)],                                          4.0,  9.0, 0.84, "huso"),
]

# Brillos del manto: FINOS, cálidos y pegados al lomo iluminado de cada pliegue (nunca parches anchos):
BRILLOS_MANTO_FRENTE = [
    # Lomos iluminados del hombro izquierdo hacia el pecho/mano
    ([(495, 244), (479, 286), (461, 342), (447, 412)],  0.0, 6.4, 1.00, "huso"),
    ([(515, 247), (498, 288), (478, 344), (463, 412)],  0.0, 6.0, 0.98, "huso"),
    ([(533, 252), (515, 296), (496, 352), (483, 410)],  0.0, 5.8, 0.96, "huso"),
    ([(553, 268), (541, 304), (532, 350), (525, 404)],  0.0, 5.6, 0.94, "huso"),
    # Lomos finos iluminados sobre el antebrazo/codo izquierdo
    ([(566, 274), (584, 326), (597, 376)],              0.0, 6.2, 1.00, "huso"),
    ([(588, 382), (566, 398), (538, 411)],              0.0, 5.6, 0.98, "huso"),
    ([(534, 428), (562, 415), (590, 416), (610, 430)],  0.0, 6.0, 1.00, "huso"),
    # Lomos finos a lo largo de las crestas diagonales de la vuelta en la cadera derecha
    ([(316, 544), (358, 524), (402, 492), (434, 468)],  0.0, 6.0, 1.00, "huso"),
    ([(311, 591), (358, 565), (405, 518), (438, 476)],  0.0, 6.4, 1.00, "huso"),
    ([(306, 641), (357, 613), (407, 546), (442, 483)],  0.0, 6.2, 1.00, "huso"),
    ([(304, 691), (356, 657), (410, 574)],              0.0, 5.8, 0.96, "huso"),
    ([(305, 733), (354, 693), (408, 608)],              0.0, 5.4, 0.90, "huso"),
    # Dos aristas verticales finas en el pliegue de cuchillo iluminado de la caída delantera
    ([(439, 496), (436, 615), (433, 752)],              0.0, 5.8, 0.98, "huso"),
    ([(483, 528), (487, 645), (491, 778)],              0.0, 6.2, 1.00, "huso"),
]


def generar_ropa_frente_v7(carpeta_salida, blend_path):
    os.makedirs(carpeta_salida, exist_ok=True)
    aux_dir = os.path.join(ANIME, "construido", "aux_pintado_v7")
    lt_p, lm_p, _ = renderizar_dominios_frente(blend_path, aux_dir)

    lt = np.asarray(Image.open(lt_p).convert("RGBA"), float) / 255.0
    lm = np.asarray(Image.open(lm_p).convert("RGBA"), float) / 255.0
    H1, W1 = lt.shape[:2]
    esc = L.ESC
    W4, H4 = W1 * esc, H1 * esc

    dom_tun = lt[..., 3] > 0.5
    dom_man = lm[..., 3] > 0.5

    # Cobertura A suave dilatada 6 px fuera de la silueta 3D de cada prenda para que ningún borde quede sin cubrir:
    cob_tun_4x = np.asarray(
        Image.fromarray((N.blur_np(N.dilatar(dom_tun, 6.0).astype(float), 0.8) * 255).astype(np.uint8)).resize((W4, H4), Image.BILINEAR),
        np.float32,
    ) / 255.0
    cob_man_4x = np.asarray(
        Image.fromarray((N.blur_np(N.dilatar(dom_man, 6.0).astype(float), 0.8) * 255).astype(np.uint8)).resize((W4, H4), Image.BILINEAR),
        np.float32,
    ) / 255.0

    # 1. Túnica frente: R = 0 (conserva cintas 3D de la v5), G = pliegues limpios sin manchas,
    # B = gradiente vertical suave de claro en pecho/hombros (como claro=(.55, 1.12) de la v5) + lomos iluminados:
    r_tun = np.zeros((H4, W4), np.float32)
    g_tun = cinta_pliegue_4x(SOMBRAS_TUNICA_FRENTE, W1, H1, esc=esc)
    g_tun = N.blur_np(g_tun, 1.8).astype(np.float32)
    yy4 = np.linspace(0.0, float(H1), H4, dtype=np.float32)[:, None]
    grad_claro_pecho = np.clip((756.0 - yy4) / (756.0 - 414.0), 0.0, 1.0)
    grad_claro_pecho = grad_claro_pecho * grad_claro_pecho * (3.0 - 2.0 * grad_claro_pecho) * 0.72
    b_lomos = N.blur_np(cinta_pliegue_4x(BRILLOS_TUNICA_FRENTE, W1, H1, esc=esc), 2.8).astype(np.float32)
    b_tun = np.maximum(b_lomos, grad_claro_pecho) * np.clip(1.0 - 1.35 * g_tun, 0.0, 1.0)

    # 2. Manto frente: R = 0 (conserva cintas 3D de la v5), G = pliegues limpios, B = lomos finos cálidos
    r_man = np.zeros((H4, W4), np.float32)
    g_man = N.blur_np(cinta_pliegue_4x(SOMBRAS_MANTO_FRENTE, W1, H1, esc=esc), 1.8).astype(np.float32)
    b_man = N.blur_np(cinta_pliegue_4x(BRILLOS_MANTO_FRENTE, W1, H1, esc=esc), 0.8).astype(np.float32)
    b_man *= np.clip(1.0 - 1.15 * g_man, 0.0, 1.0)

    for nom, r_c, g_c, b_c, a_c in (
        ("tunica_frente.png", r_tun, g_tun, b_tun, cob_tun_4x),
        ("manto_frente.png",  r_man, g_man, b_man, cob_man_4x),
    ):
        rgba = np.stack([r_c, g_c, b_c, a_c], -1)
        ruta = os.path.join(carpeta_salida, nom)
        Image.fromarray(np.clip(np.round(rgba * 255.0), 0, 255).astype(np.uint8), "RGBA").save(ruta)
        print(f"ROPA_FRENTE_V7 guardada: {ruta} (R_max={r_c.max():.2f}, G>0.2={(g_c>0.2).mean():.4f}, B>0.2={(b_c>0.2).mean():.4f})")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--carpeta", default=os.path.join(ANIME, "construido", "laminas_v7"))
    ap.add_argument("--blend", default=os.path.join(ANIME, "Jesus_anime_v5.blend"))
    args = ap.parse_args()
    generar_ropa_frente_v7(os.path.abspath(args.carpeta), os.path.abspath(args.blend))
