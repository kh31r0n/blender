"""Etapa 7 (v7): Láminas `tunica_*` y `manto_*` en `izquierda`, `espalda` y `derecha`.

Diseña la espalda y los costados de la túnica y el manto directamente como pliegues 3D sobre la superficie posada de
`Jesus_anime_v5.blend`, proyectados con las cámaras exactas de cada vista a 4× (pycairo):
- Separa en 3D con oclusión real las dos piezas del manto (`CAIDA` de hombro a espalda y `VUELTA` curva de la cadera
  derecha), de modo que las curvas horizontales de la cadera nunca se proyecten sobre el paño vertical de la espalda
  ni viceversa.
- Todo pliegue que cruza de una vista a otra comparte la misma curva 3D, continuando en tinta, sombra y brillo sin
  costuras ni saltos en las 24 imágenes del giro completo.
- En la túnica mantiene el mismo gradiente vertical de claridad (`z` de 0,55 a 1,12 m) que en `tunica_frente.png`.

Uso:
    python3 capas/pintar_lados_v7.py --carpeta construido/laminas_v7 --campos construido/aux_pintado_v7/campos
"""
import argparse, math, os, subprocess, sys
AQUI = os.path.dirname(os.path.abspath(__file__))
ANIME = os.path.dirname(AQUI)
if ANIME not in sys.path:
    sys.path.insert(0, ANIME)

import numpy as np
from PIL import Image
from pintado import laminas as L, entintado as N
from capas.mejorar_ropa_frente import cinta_pliegue_4x

VISTAS_LADOS = ("izquierda", "espalda", "derecha")


def _leer_campo_4x(ruta):
    im = Image.open(ruta)
    a = np.asarray(im, np.float32)
    a /= 65535.0 if a.max() > 255.0 else 255.0
    al = a[..., 3:4]
    neutro = np.array([1.0, 0.5, 0.0], np.float32)
    rgb = np.where(al > 0.08, np.clip(a[..., :3] / np.maximum(al, 1e-4), 0.0, 1.0), neutro)
    return np.concatenate([rgb, al], -1)


def _extraer_curvas_y_subpiezas_3d(blend_path, carpeta_aux):
    """Extrae las curvas 3D adheridas a `CAIDA`, `VUELTA` y `Túnica`, y renderiza a 1× qué subpieza del manto
    (`CAIDA`=rojo, `VUELTA`=verde) es visible en primer plano en `izquierda`, `espalda` y `derecha`.
    """
    os.makedirs(carpeta_aux, exist_ok=True)
    cache_npz = os.path.join(carpeta_aux, "curvas_lados_v7_sub.npz")
    sub_pngs = {v: os.path.join(carpeta_aux, f"manto_sub_{v}.png") for v in VISTAS_LADOS}
    t_ref = max(os.path.getmtime(blend_path), os.path.getmtime(__file__))
    if os.path.exists(cache_npz) and os.path.getmtime(cache_npz) >= t_ref and all(os.path.exists(p) and os.path.getmtime(p) >= t_ref for p in sub_pngs.values()):
        return dict(np.load(cache_npz, allow_pickle=False)), sub_pngs

    bl = os.environ.get("BLENDER") or (os.path.expanduser("~/.local/opt/blender/blender") if os.path.exists(os.path.expanduser("~/.local/opt/blender/blender")) else "blender")
    cod = f"""
import os, sys, bpy, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
sys.path[:0] = [{ANIME!r}, {os.path.join(ANIME, 'medidas')!r}]
import jesus as J, ropa, tema_anime as T
from pintado import laminas as L

r = bpy.data.objects['Esqueleto de Jesús']
J.poner(r, ropa.POSE)
bpy.context.view_layer.update()

ob_m = bpy.data.objects['Manto']
Pm, Fm = L.puntos_exterior_posados(ob_m, 'cuerpo')
# Separar componentes conexas de Manto: VUELTA (~14 300 vértices) vs CAIDA (~53 736 vértices)
adj = [[] for _ in range(len(Pm))]
for f in Fm:
    for a, b in zip(f, f[1:] + f[:1]):
        adj[a].append(b); adj[b].append(a)
comp = np.full(len(Pm), -1, np.int32)
cid = 0
sizes = []
for i in range(len(Pm)):
    if comp[i] >= 0: continue
    st = [i]; comp[i] = cid; cnt = 0
    while st:
        u = st.pop(); cnt += 1
        for w in adj[u]:
            if comp[w] < 0: comp[w] = cid; st.append(w)
    sizes.append((cnt, cid)); cid += 1
sizes.sort()
id_vuelta = sizes[0][1]
id_caida = sizes[-1][1]
es_vuelta = (comp == id_vuelta)
es_caida = (comp == id_caida)

Fv = [f for f in Fm if all(es_vuelta[v] for v in f)]
Fc = [f for f in Fm if all(es_caida[v] for v in f)]
bv_vuelta = BVHTree.FromPolygons([Vector(p) for p in Pm], Fv)
bv_caida = BVHTree.FromPolygons([Vector(p) for p in Pm], Fc)

Pt, Ft = L.puntos_exterior_posados(bpy.data.objects['Túnica'], 'cuerpo')
bt = BVHTree.FromPolygons([Vector(p) for p in Pt], Ft)
Pct, _ = L.puntos_exterior_posados(bpy.data.objects['Tinta de la túnica'], 'cuerpo')
Pcm, _ = L.puntos_exterior_posados(bpy.data.objects['Tinta del manto'], 'cuerpo')

# Determinar qué puntos de «Tinta del manto» se conservan (frente de CAIDA + toda VUELTA):
kd_v = KDTree(int(es_vuelta.sum()))
for idx_v, p in enumerate(Pm[es_vuelta]):
    kd_v.insert(Vector(p), idx_v)
kd_v.balance()
keep_m = np.array([(kd_v.find(Vector(p))[2] < 0.011) or (p[1] <= 0.015) for p in Pcm], bool)

def pegar_curva(bvh, pts_guia, pasos=56):
    G = ropa.catmull(pts_guia, pasos)
    C, Nn = [], []
    for p in G:
        q, n, _, _ = bvh.find_nearest(Vector(p), 0.16)
        if q is not None:
            C.append(np.array(q)); Nn.append(np.array(n))
    if len(C) < 8:
        return np.zeros((0, 3), np.float32), np.zeros((0, 3), np.float32)
    C, Nn = np.array(C, np.float32), np.array(Nn, np.float32)
    for _ in range(3):
        C[1:-1] = 0.25 * C[:-2] + 0.5 * C[1:-1] + 0.25 * C[2:]
        Nn[1:-1] = 0.25 * Nn[:-2] + 0.5 * Nn[1:-1] + 0.25 * Nn[2:]
    Nn /= np.maximum(np.linalg.norm(Nn, axis=1, keepdims=True), 1e-8)
    return C, Nn

# (pts, grosor_tinta, ancho_sombra, signo, fuerza, con_tinta, subpieza: 1=CAIDA, 2=VUELTA)
ESPECS_MANTO = [
    # Costado izquierdo sobre CAIDA (`derecha` <-> `espalda`)
    ([(0.135, -0.015, 1.385), (0.205, -0.010, 1.240), (0.245, -0.005, 1.070)],                        1.45,  9.5,  1, 0.85, 1, 1),
    ([(0.132,  0.005, 1.382), (0.215,  0.035, 1.190), (0.255,  0.040, 0.960), (0.245, 0.025, 0.750)], 1.65, 13.5, -1, 0.90, 1, 1),
    ([(0.125,  0.025, 1.375), (0.205,  0.085, 1.150), (0.235,  0.110, 0.860), (0.220, 0.095, 0.540)], 1.75, 16.0,  1, 0.92, 1, 1),
    ([(0.220, -0.045, 0.840), (0.235, -0.030, 0.670), (0.215, -0.020, 0.510)],                        1.35, 10.0, -1, 0.82, 1, 1),

    # Espalda de CAIDA: pliegues que salen del hombro izquierdo con ancho y largo variados + caída curva hacia la derecha
    ([(0.112,  0.045, 1.375), (0.155,  0.135, 1.160), (0.175,  0.195, 0.860), (0.165, 0.230, 0.500)], 1.80, 19.0,  1, 0.94, 1, 1),
    ([(0.098,  0.055, 1.372), (0.118,  0.145, 1.210), (0.126,  0.178, 1.030)],                        1.35,  9.5, -1, 0.80, 1, 1),
    ([(0.086,  0.062, 1.368), (0.082,  0.165, 1.120), (0.068,  0.215, 0.810), (0.052, 0.248, 0.480)], 1.75, 16.5,  1, 0.92, 1, 1),
    ([(0.095,  0.195, 0.940), (0.105,  0.228, 0.720), (0.102,  0.245, 0.495)],                        1.40, 11.5, -1, 0.84, 1, 1),
    ([(0.070,  0.068, 1.362), (0.022,  0.162, 1.110), (-0.028, 0.205, 0.800), (-0.058, 0.225, 0.500)], 1.75, 17.5, 1, 0.92, 1, 1),
    ([(0.054,  0.070, 1.355), (-0.025, 0.152, 1.130), (-0.095, 0.178, 0.880), (-0.142, 0.155, 0.560)], 1.60, 14.5, 1, 0.88, 1, 1),
    ([(0.036,  0.065, 1.345), (-0.058, 0.132, 1.140), (-0.138, 0.125, 0.920)],                        1.45, 12.0,  1, 0.85, 1, 1),

    # Vuelta curva de la cadera derecha EXCLUSIVAMENTE sobre VUELTA (`subpieza=2`, `con_tinta=0` para conservar sus cintas 3D)
    ([(-0.075, 0.125, 0.930), (-0.175, 0.080, 0.905), (-0.218, -0.005, 0.875), (-0.185, -0.105, 0.868)], 0.0, 10.5, -1, 0.88, 0, 2),
    ([(-0.075, 0.135, 0.860), (-0.188, 0.090, 0.835), (-0.226, -0.005, 0.802), (-0.192, -0.112, 0.790)], 0.0, 11.5, -1, 0.90, 0, 2),
    ([(-0.075, 0.145, 0.780), (-0.196, 0.096, 0.755), (-0.232, -0.005, 0.722), (-0.198, -0.118, 0.706)], 0.0, 11.5, -1, 0.90, 0, 2),
    ([(-0.075, 0.155, 0.700), (-0.202, 0.100, 0.675), (-0.236, -0.005, 0.642), (-0.202, -0.122, 0.620)], 0.0, 11.0, -1, 0.88, 0, 2),
    ([(-0.075, 0.165, 0.625), (-0.198, 0.105, 0.605), (-0.228, -0.005, 0.585), (-0.196, -0.115, 0.590)], 0.0, 10.0, -1, 0.84, 0, 2),
]

ESPECS_TUNICA = [
    ([(-0.045, 0.075, 1.355), (-0.075, 0.125, 1.235), (-0.095, 0.145, 1.105)], 1.20,  9.5, -1, 0.72, 1, 0),
    ([(-0.105, 0.065, 1.335), (-0.138, 0.118, 1.190), (-0.148, 0.132, 1.035)], 1.30, 11.0, -1, 0.78, 1, 0),
    ([(-0.165, 0.055, 1.285), (-0.182, 0.095, 1.140), (-0.172, 0.105, 1.010)], 1.35, 11.5,  1, 0.80, 1, 0),
    ([(-0.215,  0.015, 1.255), (-0.255,  0.035, 1.115), (-0.275,  0.030, 0.965)], 1.25, 10.5,  1, 0.76, 1, 0),
    ([(-0.235, -0.025, 1.075), (-0.268, -0.005, 0.985), (-0.285,  0.015, 0.895)], 1.30, 10.0, -1, 0.80, 1, 0),
    ([(-0.265,  0.055, 1.035), (-0.288,  0.050, 0.915), (-0.295,  0.030, 0.795)], 1.20, 11.0,  1, 0.75, 1, 0),
    ([(-0.228, -0.045, 0.925), (-0.242, -0.055, 0.825)],                          1.15,  8.5,  1, 0.72, 1, 0),
    ([(-0.205, -0.065, 0.565), (-0.222, -0.072, 0.395), (-0.235, -0.078, 0.215)], 1.35, 11.5,  1, 0.80, 1, 0),
    ([(-0.212,  0.005, 0.575), (-0.230,  0.008, 0.395), (-0.244,  0.010, 0.205)], 1.40, 12.5, -1, 0.84, 1, 0),
    ([(-0.198,  0.082, 0.565), (-0.216,  0.092, 0.390), (-0.228,  0.100, 0.210)], 1.30, 11.0,  1, 0.78, 1, 0),
    ([( 0.205, -0.055, 0.495), ( 0.222, -0.060, 0.345), ( 0.234, -0.064, 0.205)], 1.35, 11.5, -1, 0.80, 1, 0),
    ([( 0.210,  0.025, 0.465), ( 0.226,  0.030, 0.325), ( 0.238,  0.034, 0.200)], 1.35, 12.0,  1, 0.82, 1, 0),
    ([(-0.105, 0.175, 0.520), (-0.128, 0.205, 0.360), (-0.145, 0.225, 0.205)],    0.0,  12.5,  1, 0.82, 0, 0),
    ([(-0.025, 0.185, 0.520), (-0.032, 0.215, 0.360), (-0.038, 0.235, 0.205)],    0.0,  13.0, -1, 0.84, 0, 0),
    ([( 0.062, 0.185, 0.500), ( 0.072, 0.215, 0.350), ( 0.080, 0.235, 0.205)],    0.0,  12.5,  1, 0.82, 0, 0),
    ([( 0.115, 0.175, 0.480), ( 0.132, 0.205, 0.340), ( 0.146, 0.225, 0.205)],    0.0,  12.0,  1, 0.80, 0, 0),
]

out = dict(cinta_tunica=Pct.astype(np.float32), cinta_manto=Pcm[keep_m].astype(np.float32))
for pref, lista in (('manto', ESPECS_MANTO), ('tunica', ESPECS_TUNICA)):
    out[f'n_{{pref}}'] = np.array(len(lista), np.int32)
    for idx, (pts, gr, an, sg, fz, ct, sub) in enumerate(lista):
        bvh = bt if pref == 'tunica' else (bv_vuelta if sub == 2 else bv_caida)
        C, Nn = pegar_curva(bvh, pts)
        out[f'{{pref}}_c_{{idx}}'] = C
        out[f'{{pref}}_n_{{idx}}'] = Nn
        out[f'{{pref}}_p_{{idx}}'] = np.array([gr, an, sg, fz, ct, sub], np.float32)

np.savez_compressed({cache_npz!r}, **out)

# Renderizar máscara 1× con oclusión real de CAIDA (rojo) vs VUELTA (verde) en Manto:
me_m = ob_m.data
at_v = me_m.attributes.new('v7_es_vuelta', 'FLOAT', 'POINT')
at_v.data.foreach_set('value', es_vuelta.astype(np.float32))
m_sub = bpy.data.materials.new('v7_sub_manto')
m_sub.node_tree.nodes.clear()
nn, ln = m_sub.node_tree.nodes, m_sub.node_tree.links
nd_a = nn.new('ShaderNodeAttribute'); nd_a.attribute_name = 'v7_es_vuelta'
nd_r = nn.new('ShaderNodeMath'); nd_r.operation = 'SUBTRACT'; nd_r.inputs[0].default_value = 1.0; ln.new(nd_a.outputs['Fac'], nd_r.inputs[1])
cc = nn.new('ShaderNodeCombineColor'); ln.new(nd_r.outputs[0], cc.inputs[0]); ln.new(nd_a.outputs['Fac'], cc.inputs[1])
em = nn.new('ShaderNodeEmission'); ln.new(cc.outputs[0], em.inputs[0])
ou = nn.new('ShaderNodeOutputMaterial'); ln.new(em.outputs[0], ou.inputs[0])

m_hueco = bpy.data.materials.new('v7_h'); m_hueco.node_tree.nodes.clear()
tr = m_hueco.node_tree.nodes.new('ShaderNodeBsdfTransparent')
oh = m_hueco.node_tree.nodes.new('ShaderNodeOutputMaterial'); m_hueco.node_tree.links.new(tr.outputs[0], oh.inputs[0])

for o in bpy.data.objects:
    if o.type == 'MESH':
        o.visible_camera = (o == ob_m)
        for mod in o.modifiers:
            if mod.name == 'Línea': mod.show_render = False
for i, sl in enumerate(ob_m.material_slots):
    sl.material = m_sub if i == 0 else m_hueco

sc = bpy.context.scene
T.render(sc, 864, 1152, 1)
sc.render.film_transparent = True
sc.render.filter_size = 0.01
for v, p_out in {sub_pngs!r}.items():
    L.camara_vista(sc, v, 1)
    sc.render.filepath = p_out
    bpy.ops.render.render(write_still=True)
"""
    subprocess.run([bl, "-b", blend_path, "--factory-startup", "-noaudio", "--python-exit-code", "1", "--python-expr", cod],
                   check=True, stdout=subprocess.DEVNULL)
    return dict(np.load(cache_npz, allow_pickle=False)), sub_pngs


def _segmentos_visibles_en_vista(C, Nn, vista):
    if len(C) < 4:
        return []
    dv = L.direccion_vista(C, vista)
    vis = (Nn * dv).sum(1) > -0.05
    xy = L.proyectar(C, vista)
    tramos, ini = [], None
    for i, ok in enumerate(vis):
        if ok and ini is None:
            ini = i
        elif not ok and ini is not None:
            if i - ini >= 5:
                tramos.append(xy[ini:i])
            ini = None
    if ini is not None and len(C) - ini >= 5:
        tramos.append(xy[ini:])
    return tramos


def generar_lados_v7(carpeta_salida, carpeta_campos, blend_path):
    os.makedirs(carpeta_salida, exist_ok=True)
    aux_dir = os.path.dirname(carpeta_campos)
    D, sub_pngs = _extraer_curvas_y_subpiezas_3d(blend_path, aux_dir)

    W1, H1 = L.ANCHO_CUERPO, L.ALTO_CUERPO
    esc = L.ESC
    W4, H4 = W1 * esc, H1 * esc

    for clave in ("tunica", "manto"):
        n_curvas = int(D[f"n_{clave}"])
        Pc = D["cinta_" + clave]

        for vista in VISTAS_LADOS:
            c4 = _leer_campo_4x(os.path.join(carpeta_campos, f"{clave}_{vista}.png"))
            ao, dom4 = c4[..., 0], c4[..., 3] > 0.5
            dom_1x = dom4.reshape(H1, esc, W1, esc).mean(axis=(1, 3)) > 0.5
            int_1x = N.erosionar(dom_1x, 4.0)
            int_4x = np.asarray(Image.fromarray((int_1x.astype(np.uint8) * 255)).resize((W4, H4), Image.BILINEAR), np.float32) / 255.0

            # En Manto, separar estrictamente los píxeles visibles de CAIDA frente a VUELTA para que jamás se crucen:
            if clave == "manto":
                sub_im = np.asarray(Image.open(sub_pngs[vista]).convert("RGBA"), np.float32) / 255.0
                m_caida_1x = (sub_im[..., 0] > 0.5) & (sub_im[..., 3] > 0.5)
                m_vuelta_1x = (sub_im[..., 1] > 0.5) & (sub_im[..., 3] > 0.5)
                # Suavizar 0.8 px sin invadir la otra pieza:
                m_caida_4x = np.asarray(Image.fromarray((N.erosionar(m_caida_1x, 1.0).astype(np.uint8) * 255)).resize((W4, H4), Image.BILINEAR), np.float32) / 255.0
                m_vuelta_4x = np.asarray(Image.fromarray((N.dilatar(m_vuelta_1x, 1.0).astype(np.uint8) * 255)).resize((W4, H4), Image.BILINEAR), np.float32) / 255.0
                m_caida_4x *= (1.0 - m_vuelta_4x)

            # Margen alrededor de las cintas 3D conservadas vistas desde esta cámara:
            if vista == "espalda":
                vis_c = Pc[:, 1] > -0.02
            elif vista == "izquierda":
                vis_c = Pc[:, 0] < 0.02
            else:
                vis_c = Pc[:, 0] > -0.02
            xy_c = L.proyectar(Pc[vis_c], vista)
            cerca_cinta_1x = np.zeros((H1, W1), bool)
            if len(xy_c):
                xi = np.clip(np.round(xy_c[:, 0]).astype(int), 0, W1 - 1)
                yi = np.clip(np.round(xy_c[:, 1]).astype(int), 0, H1 - 1)
                cerca_cinta_1x[yi, xi] = True
                cerca_cinta_1x = N.dilatar(cerca_cinta_1x, 7.0)
            libre_tinta_4x = np.asarray(Image.fromarray(((~cerca_cinta_1x).astype(np.uint8) * 255)).resize((W4, H4), Image.BILINEAR), np.float32) / 255.0

            grupos = (1, 2) if clave == "manto" else (0,)
            r_ch = np.zeros((H4, W4), np.float32)
            g_pl = np.zeros((H4, W4), np.float32)
            b_pl = np.zeros((H4, W4), np.float32)
            n_trazos_tot = 0

            for grp in grupos:
                trazos_tinta, pl_som, pl_bri = [], [], []
                for idx in range(n_curvas):
                    gr, an, sg, fz, ct, sub = [float(x) for x in D[f"{clave}_p_{idx}"]]
                    if int(round(sub)) != grp:
                        continue
                    C = D[f"{clave}_c_{idx}"]
                    Nn = D[f"{clave}_n_{idx}"]
                    for seg in _segmentos_visibles_en_vista(C, Nn, vista):
                        if ct > 0.5 and gr > 0.1:
                            trazos_tinta.append((seg, gr))
                        pl_som.append((seg, sg * 0.44 * an, an, fz, "huso"))
                        an_b = 5.8 if clave == "manto" else 11.0
                        fz_b = 0.96 if clave == "manto" else 0.65
                        pl_bri.append((seg, -sg * (0.35 * an + 0.4 * an_b), an_b, fz_b, "huso"))

                n_trazos_tot += len(trazos_tinta)
                mask_g = (m_caida_4x if grp == 1 else m_vuelta_4x) if clave == "manto" else 1.0
                if trazos_tinta:
                    rg = N.dibujar_trazos_4x(trazos_tinta, W1, H1, esc=esc, punta_px=10.0).astype(np.float32) * mask_g
                    r_ch = np.maximum(r_ch, rg)
                if pl_som:
                    gg = N.blur_np(cinta_pliegue_4x(pl_som, W1, H1, esc=esc), 1.9).astype(np.float32) * mask_g
                    g_pl = np.maximum(g_pl, gg)
                if pl_bri:
                    bb = N.blur_np(cinta_pliegue_4x(pl_bri, W1, H1, esc=esc), 0.9 if clave == "manto" else 2.8).astype(np.float32) * mask_g
                    b_pl = np.maximum(b_pl, bb)

            if clave == "tunica":
                r_ch *= 0.85
            r_ch *= int_4x * libre_tinta_4x

            g_ao = np.clip((0.76 - ao) / 0.34, 0.0, 1.0) * 0.48 * int_4x
            g_ch = np.clip(np.maximum(g_pl, g_ao), 0.0, 1.0)

            b_ch = b_pl
            if clave == "tunica":
                yy4 = np.linspace(0.0, float(H1), H4, dtype=np.float32)[:, None]
                grad_claro = np.clip((756.0 - yy4) / (756.0 - 414.0), 0.0, 1.0)
                grad_claro = grad_claro * grad_claro * (3.0 - 2.0 * grad_claro) * 0.72
                b_ch = np.maximum(b_ch, grad_claro)
            b_ch *= np.clip(1.0 - 1.25 * g_ch, 0.0, 1.0)

            cob_1x = N.dilatar(dom_1x, 6.0).astype(float)
            a_ch = np.asarray(Image.fromarray((N.blur_np(cob_1x, 0.8) * 255).astype(np.uint8)).resize((W4, H4), Image.BILINEAR), np.float32) / 255.0

            rgba = np.stack([r_ch, g_ch, b_ch, a_ch], -1)
            ruta = os.path.join(carpeta_salida, f"{clave}_{vista}.png")
            Image.fromarray(np.clip(np.round(rgba * 255.0), 0, 255).astype(np.uint8), "RGBA").save(ruta)
            print(f"LADOS_V7 {clave:6s}_{vista:9s}: guardada (trazos={n_trazos_tot:2d}, R>0.2={(r_ch>0.2).sum():5d}, G>0.2={(g_ch>0.2).sum():6d})")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--carpeta", default=os.path.join(ANIME, "construido", "laminas_v7"))
    ap.add_argument("--campos", default=os.path.join(ANIME, "construido", "aux_pintado_v7", "campos"))
    ap.add_argument("--blend", default=os.path.join(ANIME, "Jesus_anime_v5.blend"))
    args = ap.parse_args()
    generar_lados_v7(os.path.abspath(args.carpeta), os.path.abspath(args.campos), os.path.abspath(args.blend))
