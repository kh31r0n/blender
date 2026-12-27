"""Pinta detalles de acabado anime sobre `Antagonista.blend` y guarda `Antagonista_v2.blend` sin mover ni un vértice
ni modificar `Antagonista.blend` ni `construido/uv/`.

Detalles añadidos:
1. Traje, camisa, corbata y pañuelo: pespunte sastre en solapas y bolsillos, costura central y abertura trasera de la
   chaqueta, pinzas y pliegues de codo, raya de planchado en el pantalón, hoyuelo y brillo diagonal de seda en la
   corbata, tapeta y pespunte del cuello en la camisa, y pliegue fino en el pañuelo.
2. Manos, cara y cuello: sombras anatómicas 3D (entre dedos, hueco de la palma, tendones dorsales y muñeca), nudillos
   y brillos en `Manos` (deforman sin resbalar en todas las poses y caminata), más oclusión suave en cuello y orejas.
3. Pelo trasero: nueva lámina `Pelo por detrás v2.png` (2400×2640) con corona de brillos cohesiva en zigzag y mechas
   afinadas como en la hoja de referencia.
4. Zapatos y metales: costuras de puntera y empeine en `Cuero`, línea de canto y tacón en `Suela`, destello diagonal
   en `Pisacorbatas` (`Metal`) y realce en `Botón`.

Uso:
    blender -b --factory-startup -P pintar_detalles_v2.py -- [--base Antagonista.blend] [--blend Antagonista_v2.blend]
"""
import math, os, sys
AQUI = os.path.dirname(os.path.abspath(__file__))
ANIME = os.path.dirname(AQUI)
sys.path[:0] = [AQUI, ANIME]

import bpy
import numpy as np
from mathutils import Vector
import colores, tema_anime as T
from tema_anime import G
from cabeza import paso, catmull

UV_V2 = os.path.join(AQUI, "construido", "uv_v2")


def _guardar_y_cargar_png(nombre, arr_float, es_rgba=False):
    """Guarda un array float [0..1] (H, W) o (H, W, 4) en `construido/uv_v2/` y lo carga como imagen Non-Color."""
    os.makedirs(UV_V2, exist_ok=True)
    H, W = arr_float.shape[:2]
    ruta = os.path.join(UV_V2, nombre + ".png")
    im = bpy.data.images.new(nombre + "_tmp", W, H, alpha=es_rgba)
    im.colorspace_settings.name = "Non-Color"
    if es_rgba:
        px = np.clip(arr_float, 0.0, 1.0).astype(np.float32)
    else:
        g = np.clip(arr_float, 0.0, 1.0).astype(np.float32)
        px = np.dstack([g, g, g, np.ones_like(g)])
    im.pixels.foreach_set(px.ravel())
    im.filepath_raw = ruta
    im.file_format = "PNG"
    im.save()
    bpy.data.images.remove(im)
    out = bpy.data.images.load(ruta, check_existing=False)
    out.name = nombre
    out.colorspace_settings.name = "Non-Color"
    if es_rgba:
        out.alpha_mode = "CHANNEL_PACKED"
    return out


def _leer_img_gris(im):
    w, h = im.size
    buf = np.empty(w * h * 4, np.float32)
    im.pixels.foreach_get(buf)
    return buf.reshape(h, w, 4)[..., 0].astype(float)


def _trazo_uv(arr, pts_uv, ancho_px, val, modo="set", guiones=None):
    """Dibuja una curva suave Catmull-Rom sobre un array (H, W) en coordenadas UV [0..1] (origen abajo-izquierda)."""
    H, W = arr.shape
    C = catmull(np.asarray(pts_uv, float), max(40, len(pts_uv) * 24))
    P = np.stack([C[:, 0] * (W - 1), C[:, 1] * (H - 1)], 1)
    seg_l = np.hypot(np.diff(P[:, 0]), np.diff(P[:, 1]))
    s_cum = np.concatenate([[0.0], np.cumsum(seg_l)])
    s_tot = max(float(s_cum[-1]), 1e-6)

    x0 = max(0, int(math.floor(P[:, 0].min() - ancho_px - 2)))
    x1 = min(W, int(math.ceil(P[:, 0].max() + ancho_px + 3)))
    y0 = max(0, int(math.floor(P[:, 1].min() - ancho_px - 2)))
    y1 = min(H, int(math.ceil(P[:, 1].max() + ancho_px + 3)))
    if x1 <= x0 or y1 <= y0:
        return

    yy, xx = np.mgrid[y0:y1, x0:x1]
    dmin = np.full(xx.shape, 1e9, float)
    s_near = np.zeros(xx.shape, float)
    for i in range(len(P) - 1):
        a, b = P[i], P[i + 1]
        e = b - a
        e2 = float(e[0] * e[0] + e[1] * e[1])
        if e2 < 1e-8:
            continue
        t = np.clip(((xx - a[0]) * e[0] + (yy - a[1]) * e[1]) / e2, 0.0, 1.0)
        d = np.hypot(xx - a[0] - t * e[0], yy - a[1] - t * e[1])
        m = d < dmin
        dmin[m] = d[m]
        s_near[m] = s_cum[i] + t[m] * seg_l[i]

    t_norm = s_near / s_tot
    taper = np.sin(math.pi * np.clip(t_norm, 0.02, 0.98)) ** 0.55 if modo != "pespunte" else 1.0
    rad = np.maximum(0.35, 0.5 * ancho_px * taper)
    k = np.clip((rad - dmin) * 1.15 + 0.5, 0.0, 1.0)
    if guiones is not None:
        on, off = guiones
        fase = np.mod(s_near, on + off)
        k *= np.clip((on - fase) * 1.6, 0.0, 1.0) * np.clip(fase * 1.6, 0.0, 1.0)

    sub = arr[y0:y1, x0:x1]
    if modo == "max":
        arr[y0:y1, x0:x1] = np.maximum(sub, k * val)
    elif modo == "add":
        arr[y0:y1, x0:x1] = np.clip(sub + k * val, 0.0, 1.0)
    else:
        arr[y0:y1, x0:x1] = sub * (1.0 - k) + val * k


def _conectar_tinta_en_material_tela(mat, im_tinta, fuerza_tinta=0.82, color_tinta="Tinta negra"):
    """Inserta una capa de tinta/pespunte limpia antes del nodo Emission de un material de tela de `acabado.py`."""
    nt = mat.node_tree
    nn, ln = nt.nodes, nt.links
    em = next((x for x in nn if x.type == "EMISSION"), None)
    if not em or not em.inputs[0].links:
        return
    prev = em.inputs[0].links[0].from_socket
    uv = nn.new("ShaderNodeUVMap"); uv.uv_map = "UV"
    tx = nn.new("ShaderNodeTexImage"); tx.image = im_tinta; tx.extension = "EXTEND"; tx.interpolation = "Cubic"
    ln.new(uv.outputs[0], tx.inputs[0])
    mul = nn.new("ShaderNodeMath"); mul.operation = "MULTIPLY"; mul.use_clamp = True
    ln.new(tx.outputs["Color"], mul.inputs[0])
    mul.inputs[1].default_value = float(fuerza_tinta)
    mx = nn.new("ShaderNodeMix"); mx.data_type = "RGBA"
    s = [i for i in mx.inputs if i.type == "RGBA"]
    ln.new(mul.outputs[0], mx.inputs[0])
    ln.new(prev, s[0])
    s[1].default_value = T.tono(color_tinta, "Sombra")
    ln.new(next(o for o in mx.outputs if o.type == "RGBA"), em.inputs[0])
    g = mat.get("gama") or ""
    if color_tinta not in g:
        mat["gama"] = f"{g}, {color_tinta}" if g else color_tinta


# ---- 1. TRAJE, CAMISA, CORBATA Y PAÑUELO ------------------------------------------------------------------------
def pintar_traje():
    """Refina las texturas UV del traje y añade pespuntes sastres, costuras, raya del pantalón y brillo de seda."""
    # A. Chaqueta: costura central de la espalda + abertura trasera + pinzas de entalle
    m_ch = bpy.data.materials.get("Paño: Chaqueta")
    if m_ch:
        tx_ch = next(x for x in m_ch.node_tree.nodes if x.type == "TEX_IMAGE" and x.image and x.image.name == "Chaqueta")
        t = _leer_img_gris(tx_ch.image)
        H, W = t.shape
        tinta = np.zeros((H, W), float)
        # En Chaqueta, v=0 es arriba (hombros) y v=1 es abajo (bajo); u=0.50 es el centro exacto de la espalda.
        _trazo_uv(tinta, [(0.500, 0.04), (0.500, 0.48), (0.500, 0.96)], 2.2, 0.85, "max")
        _trazo_uv(t,     [(0.506, 0.08), (0.506, 0.50), (0.506, 0.95)], 9.0, -0.10, "add")
        # Abertura trasera inferior (más marcada en el último 28% del bajo)
        _trazo_uv(tinta, [(0.500, 0.72), (0.500, 0.99)], 3.2, 1.0, "max")
        # Costuras laterales / pinzas suaves de espalda (u ≈ 0.36 y 0.64)
        for u_p, sgn in ((0.365, -1), (0.635, 1)):
            _trazo_uv(tinta, [(u_p, 0.14), (u_p + sgn * 0.010, 0.48), (u_p + sgn * 0.005, 0.84)], 1.6, 0.58, "max")
            _trazo_uv(t,     [(u_p + sgn * 0.006, 0.16), (u_p + sgn * 0.015, 0.50), (u_p + sgn * 0.010, 0.82)], 11.0, -0.09, "add")
        # Pespunte sastre sutil en las orillas delanteras de la chaqueta (u cerca de 0.02 y 0.98)
        for u_b in (0.014, 0.986):
            _trazo_uv(tinta, [(u_b, 0.24), (u_b, 0.62), (u_b, 0.94)], 1.6, 0.62, "pespunte", guiones=(4.5, 4.0))
        tx_ch.image = _guardar_y_cargar_png("Chaqueta_v2", t)
        _conectar_tinta_en_material_tela(m_ch, _guardar_y_cargar_png("Chaqueta_tinta_v2", tinta), 0.72)

    # B. Solapas y bolsillos: pespunte sastre fino paralelo a las orillas + leve brillo en el lomo
    for nom_mat, nom_im, bordes_uv in (
        ("Paño: Solapa.L", "Solapa.L", [[(0.09, 0.06), (0.09, 0.52), (0.09, 0.94)], [(0.90, 0.08), (0.90, 0.92)]]),
        ("Paño: Solapa.R", "Solapa.R", [[(0.09, 0.06), (0.09, 0.52), (0.09, 0.94)], [(0.90, 0.08), (0.90, 0.92)]]),
        ("Paño: Bolsillo del pecho", "Bolsillo del pecho", [[(0.08, 0.16), (0.92, 0.16)], [(0.08, 0.84), (0.92, 0.84)]]),
        ("Paño: Solapa de bolsillo.L", "Solapa de bolsillo.L", [[(0.08, 0.84), (0.92, 0.84)]]),
        ("Paño: Solapa de bolsillo.R", "Solapa de bolsillo.R", [[(0.08, 0.84), (0.92, 0.84)]]),
    ):
        m = bpy.data.materials.get(nom_mat)
        if not m:
            continue
        tx = next((x for x in m.node_tree.nodes if x.type == "TEX_IMAGE" and x.image and x.image.name == nom_im), None)
        if not tx:
            continue
        t = _leer_img_gris(tx.image)
        H, W = t.shape
        # Escalar a resolución limpia mínima para que el pespunte no se pixele
        tinta = np.zeros((max(H, 128), max(W, 128)), float)
        for cur in bordes_uv:
            _trazo_uv(tinta, cur, 1.8, 0.72, "pespunte", guiones=(4.0, 3.5))
        if "Solapa." in nom_mat:
            _trazo_uv(t, [(0.45, 0.12), (0.42, 0.52), (0.48, 0.88)], max(4.0, W * 0.16), 0.10, "add")
            tx.image = _guardar_y_cargar_png(nom_im + "_v2", t)
        _conectar_tinta_en_material_tela(m, _guardar_y_cargar_png(nom_im + "_tinta_v2", tinta), 0.58)

    # C. Mangas: pliegues finos en la sangría del codo y costura trasera de la manga
    for la in "LR":
        m = bpy.data.materials.get(f"Paño: Manga.{la}")
        if not m:
            continue
        tx = next(x for x in m.node_tree.nodes if x.type == "TEX_IMAGE" and x.image and x.image.name == f"Manga.{la}")
        t = _leer_img_gris(tx.image)
        H, W = t.shape
        tinta = np.zeros((H, W), float)
        # Costura longitudinal trasera de la manga (u ≈ 0.52) y tres pliegues cortos en el codo (v ≈ 0.44..0.56)
        _trazo_uv(tinta, [(0.52, 0.06), (0.52, 0.50), (0.52, 0.96)], 1.6, 0.52, "max")
        for v_c, du in ((0.44, 0.14), (0.50, 0.18), (0.56, 0.12)):
            _trazo_uv(tinta, [(0.18 - du * 0.3, v_c - 0.01), (0.24, v_c + 0.01), (0.30 + du * 0.3, v_c - 0.015)], 1.7, 0.75, "max")
            _trazo_uv(t,     [(0.18 - du * 0.3, v_c + 0.005), (0.24, v_c + 0.025), (0.30 + du * 0.3, v_c)], 7.0, -0.12, "add")
        tx.image = _guardar_y_cargar_png(f"Manga.{la}_v2", t)
        _conectar_tinta_en_material_tela(m, _guardar_y_cargar_png(f"Manga.{la}_tinta_v2", tinta), 0.65)

    # D. Pantalón: raya de planchado delantera (lomo claro + sombra fina paralela) y pliegues traseros de rodilla
    m_pa = bpy.data.materials.get("Paño: Pantalón")
    if m_pa:
        tx = next(x for x in m_pa.node_tree.nodes if x.type == "TEX_IMAGE" and x.image and x.image.name == "Pantalón")
        t = _leer_img_gris(tx.image)
        H, W = t.shape
        tinta = np.zeros((H, W), float)
        # En Pantalón (2 perneras en u: 0..0.5 y 0.5..1.0), buscar el u frontal exacto de cada pernera en la malla:
        ob_p = bpy.data.objects["Pantalón"]
        me = ob_p.data
        co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
        li = np.empty(len(me.loops), int); me.loops.foreach_get("vertex_index", li)
        uv = np.empty(len(me.loops) * 2, np.float32); me.uv_layers[0].data.foreach_get("uv", uv); uv = uv.reshape(-1, 2)
        for u_lo, u_hi in ((0.0, 0.5), (0.5, 1.0)):
            m_leg = (uv[:, 0] >= u_lo) & (uv[:, 0] < u_hi) & (uv[:, 1] > 0.25) & (uv[:, 1] < 0.85)
            # Punto más adelantado (-Y) = raya de planchado; punto más atrasado (+Y) = corva/trasero
            idx_f = np.where(m_leg)[0][np.argmin(co[li[m_leg], 1])]
            idx_b = np.where(m_leg)[0][np.argmax(co[li[m_leg], 1])]
            uf = float(uv[idx_f, 0])
            ub = float(uv[idx_b, 0])
            # Raya de planchado delantera: lomo luminoso fino + sombra sutil a un lado
            _trazo_uv(t, [(uf, 0.14), (uf, 0.52), (uf, 0.94)], 11.0,  0.14, "add")
            _trazo_uv(t, [(uf + 0.012, 0.16), (uf + 0.012, 0.54), (uf + 0.012, 0.94)], 8.0, -0.09, "add")
            # Dos pliegues cortos en la corva (detrás de la rodilla, v ≈ 0.50..0.57)
            for v_k in (0.50, 0.55):
                _trazo_uv(tinta, [(ub - 0.045, v_k - 0.008), (ub, v_k + 0.008), (ub + 0.045, v_k - 0.006)], 1.8, 0.72, "max")
                _trazo_uv(t,     [(ub - 0.045, v_k + 0.006), (ub, v_k + 0.020), (ub + 0.045, v_k + 0.008)], 8.0, -0.12, "add")
        tx.image = _guardar_y_cargar_png("Pantalón_v2", t)
        _conectar_tinta_en_material_tela(m_pa, _guardar_y_cargar_png("Pantalón_tinta_v2", tinta), 0.62)

    # E. Corbata y Nudo: hoyuelo bajo el nudo + banda diagonal de brillo de seda + sarga fina
    for nom_mat, nom_im in (("Corbata: Corbata", "Corbata"), ("Corbata: Nudo de la corbata", "Nudo de la corbata")):
        m = bpy.data.materials.get(nom_mat)
        if not m:
            continue
        tx = next(x for x in m.node_tree.nodes if x.type == "TEX_IMAGE" and x.image and x.image.name == nom_im)
        t = _leer_img_gris(tx.image)
        H, W = t.shape
        tinta = np.zeros((H, W), float)
        yy, xx = np.mgrid[0:H, 0:W]
        # Sarga diagonal sutil de seda (textura fina)
        sarga = 0.032 * np.sin((xx * 0.85 + yy * 0.65) * 1.1)
        t = np.clip(t + sarga, 0.0, 1.0)
        if nom_im == "Corbata":
            # Hoyuelo central nítido bajo el nudo (v = 0.02..0.18) y brillos diagonales de seda
            _trazo_uv(t,     [(0.50, 0.02), (0.50, 0.14)], max(5.0, W * 0.14), -0.34, "add")
            _trazo_uv(tinta, [(0.50, 0.02), (0.50, 0.11)], 1.5, 0.78, "max")
            _trazo_uv(t,     [(0.34, 0.05), (0.36, 0.15)], max(4.0, W * 0.11),  0.22, "add")
            _trazo_uv(t,     [(0.66, 0.05), (0.64, 0.15)], max(4.0, W * 0.11),  0.22, "add")
            _trazo_uv(t,     [(0.20, 0.24), (0.52, 0.34), (0.82, 0.44)], max(7.0, W * 0.18), 0.26, "add")
            _trazo_uv(t,     [(0.22, 0.60), (0.54, 0.69), (0.82, 0.78)], max(6.0, W * 0.16), 0.22, "add")
        else:
            # Sombra lateral del nudo y brillo central de seda
            _trazo_uv(t, [(0.36, 0.22), (0.48, 0.46), (0.58, 0.72)], max(6.0, W * 0.20), 0.24, "add")
            _trazo_uv(t, [(0.14, 0.20), (0.18, 0.78)], max(5.0, W * 0.16), -0.18, "add")
            _trazo_uv(t, [(0.86, 0.20), (0.82, 0.78)], max(5.0, W * 0.16), -0.18, "add")
        tx.image = _guardar_y_cargar_png(nom_im + "_v2", t)
        _conectar_tinta_en_material_tela(m, _guardar_y_cargar_png(nom_im + "_tinta_v2", tinta), 0.68)

    # F. Camisa y Cuello de la camisa: pespunte fino del cuello y tapeta central
    m_ca = bpy.data.materials.get("Camisa: Camisa")
    if m_ca:
        tx = next(x for x in m_ca.node_tree.nodes if x.type == "TEX_IMAGE" and x.image and x.image.name == "Camisa")
        t = _leer_img_gris(tx.image)
        H, W = t.shape
        tinta = np.zeros((H, W), float)
        for u_t in (0.465, 0.535):
            _trazo_uv(tinta, [(u_t, 0.08), (u_t, 0.92)], 1.3, 0.45, "max")
        tx.image = _guardar_y_cargar_png("Camisa_v2", t)
        _conectar_tinta_en_material_tela(m_ca, _guardar_y_cargar_png("Camisa_tinta_v2", tinta), 0.42)

    m_cu = bpy.data.materials.get("Camisa: Cuello de la camisa")
    if m_cu:
        tx = next(x for x in m_cu.node_tree.nodes if x.type == "TEX_IMAGE" and x.image and x.image.name == "Cuello de la camisa")
        t = _leer_img_gris(tx.image)
        H, W = t.shape
        tinta = np.zeros((H, W), float)
        _trazo_uv(tinta, [(0.04, 0.14), (0.50, 0.14), (0.96, 0.14)], 1.4, 0.55, "pespunte", guiones=(4.0, 3.5))
        _conectar_tinta_en_material_tela(m_cu, _guardar_y_cargar_png("Cuello_camisa_tinta_v2", tinta), 0.38)


# ---- 2. MANOS, CARA Y CUELLO ------------------------------------------------------------------------------------
def pintar_manos_y_piel():
    """Añade sombreado anatómico 3D y líneas finas de nudillos/palma a `Manos`, y refuerza la oclusión de `Cuello`/`Cara`."""
    r = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    ob_m = bpy.data.objects.get("Manos")
    if ob_m:
        me = ob_m.data
        P = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", P); P = P.reshape(-1, 3)
        F = [tuple(p.vertices) for p in me.polygons]
        # Calcular curvatura local y distancias a articulaciones de dedos en reposo (se deforman con el esqueleto sin resbalar!):
        import ropa
        V = ropa.Vecinos(len(P), F)
        N = ropa.normales(P, F)
        lap = V.media(P) - P
        e_len = np.linalg.norm(P[V.e[:, 0]] - P[V.e[:, 1]], axis=1).mean()
        H_curv = V.suave((lap * N).sum(1) / max(e_len, 1e-6), 2)
        curv = np.clip(0.5 + 0.5 * np.tanh(H_curv / max(np.percentile(np.abs(H_curv), 92), 1e-6)), 0.0, 1.0)

        nudillos = np.zeros(len(P), np.float32)
        sombra_palma = np.zeros(len(P), np.float32)
        brillo_dorso = np.zeros(len(P), np.float32)
        for la in "LR":
            sg = 1.0 if la == "L" else -1.0
            bm = r.data.bones[f"mano.{la}"]
            mh = np.array(bm.head_local)
            mt = np.array(bm.tail_local)
            eje_m = (mt - mh) / max(np.linalg.norm(mt - mh), 1e-6)
            # Dirección palma (hacia dentro / +Y en reposo) vs dorso (-Y / hacia fuera):
            lado = (P[:, 0] * sg) > 0.18
            # Pliegues finos en nudillos (cabezas de falanges 1 y 2)
            for ded in ("pulgar", "indice", "corazon", "anular", "menique"):
                for fal in (1, 2):
                    bn = r.data.bones.get(f"{ded}{fal}.{la}")
                    if not bn:
                        continue
                    c_j = np.array(bn.head_local)
                    d_j = (np.array(bn.tail_local) - c_j)
                    d_j /= max(np.linalg.norm(d_j), 1e-6)
                    rel = P - c_j
                    along = np.abs(rel @ d_j)
                    perp = np.linalg.norm(rel - np.outer(rel @ d_j, d_j), axis=1)
                    # Anillo fino justo sobre la articulación, más marcado en dorso y pliegue interior
                    anillo = np.exp(-((along / 0.0022) ** 2)) * np.exp(-((perp / 0.011) ** 2)) * lado
                    nudillos = np.maximum(nudillos, anillo.astype(np.float32))
            # Sombra del hueco de la palma y de la muñeca al entrar en el puño
            rel_m = P - mh
            t_m = rel_m @ eje_m
            centro_palma = mh + eje_m * 0.048 + np.array([0.0, -0.008, -0.012])
            d_palma = np.linalg.norm(P - centro_palma, axis=1)
            # En reposo, la palma mira hacia -Z / -X*sg
            es_palma = np.clip((-N[:, 2] * 0.7 - N[:, 0] * sg * 0.5 - 0.15) / 0.55, 0.0, 1.0)
            sombra_palma = np.maximum(sombra_palma, (np.exp(-((d_palma / 0.036) ** 2)) * es_palma * 0.85 * lado).astype(np.float32))
            # Sombra suave de muñeca entrando en el puño de la camisa
            muneca = np.clip((0.012 - t_m) / 0.032, 0.0, 1.0) * (np.linalg.norm(rel_m, axis=1) < 0.09) * lado
            sombra_palma = np.maximum(sombra_palma, (muneca * 0.65).astype(np.float32))
            # Brillo suave en el dorso y nudillos superiores
            es_dorso = np.clip((N[:, 2] * 0.6 + N[:, 0] * sg * 0.6 - 0.15) / 0.55, 0.0, 1.0)
            brillo_dorso = np.maximum(brillo_dorso, (es_dorso * np.clip((0.52 - curv) / 0.18, 0.0, 1.0) * lado).astype(np.float32))

        for nom_a, arr_a in (("v2_curv", curv), ("v2_nudillos", nudillos), ("v2_palma", sombra_palma), ("v2_dorso", brillo_dorso)):
            if nom_a in me.attributes:
                me.attributes.remove(me.attributes[nom_a])
            me.attributes.new(nom_a, "FLOAT", "POINT").data.foreach_set("value", np.asarray(arr_a, np.float32))

        # Reconstruir material «Piel de las manos» con AO entre dedos, palma, nudillos y brillo dorsal
        m_pm = bpy.data.materials.get("Piel de las manos")
        if m_pm:
            piel = m_pm.get("gama", "Piel clara")
            m_pm.node_tree.nodes.clear()
            g = G(arbol=m_pm.node_tree)
            import cabeza as K
            o = T.nodo_figura(g, piel, **K.AJ_PIEL)
            luz = o["Luz"]
            c = o["Color"]
            ao = g.n("ShaderNodeAmbientOcclusion"); ao.only_local = True; ao.samples = 16; ao.inputs["Distance"].default_value = 0.016
            at = lambda n: g.n("ShaderNodeAttribute", attribute_name=n).outputs["Fac"]
            # Sombra anatómica fija: entre dedos (AO + curvatura cóncava) + hueco de palma y muñeca
            entre_dedos = g.m("MAXIMUM", g.rampa(ao.outputs["AO"], 0.84, 0.44), g.por(g.rampa(at("v2_curv"), 0.56, 0.74), 0.75))
            som = g.m("MAXIMUM", entre_dedos, at("v2_palma"))
            c = g.mezcla(g.por(som, 0.82), c, g.mezcla(luz, T.tono(piel, "Sombra"), T.tono(piel, "Medio")))
            # Brillo dorsal sutil solo donde da el sol
            c = g.mezcla(g.por(g.por(at("v2_dorso"), luz), 0.65), c, T.tono(piel, "Claro"))
            # Líneas finas de nudillos y separación entre dedos en tono «Piel clara Sombra»
            linea_n = g.m("MAXIMUM", g.por(g.rampa(at("v2_nudillos"), 0.42, 0.78), 0.55), g.por(g.rampa(ao.outputs["AO"], 0.48, 0.24), 0.72))
            c = g.mezcla(linea_n, c, T.tono(piel, "Sombra", 0.85))
            T._sale(g, c)

    # Refuerzo suave de oclusión en «Piel de la cara» (orejas, bajo la nariz y tendones del cuello sin alterar la cara)
    m_pc = bpy.data.materials.get("Piel de la cara")
    if m_pc:
        nt = m_pc.node_tree
        nn, ln = nt.nodes, nt.links
        em = next((x for x in nn if x.type == "EMISSION"), None)
        if em and em.inputs[0].links:
            prev = em.inputs[0].links[0].from_socket
            ao = nn.new("ShaderNodeAmbientOcclusion"); ao.only_local = True; ao.samples = 16; ao.inputs["Distance"].default_value = 0.018
            rm = nn.new("ShaderNodeMapRange"); rm.clamp = True
            rm.inputs["From Min"].default_value = 0.72; rm.inputs["From Max"].default_value = 0.30
            rm.inputs["To Min"].default_value = 0.0; rm.inputs["To Max"].default_value = 0.38
            ln.new(ao.outputs["AO"], rm.inputs["Value"])
            mx = nn.new("ShaderNodeMix"); mx.data_type = "RGBA"
            s = [i for i in mx.inputs if i.type == "RGBA"]
            ln.new(rm.outputs["Result"], mx.inputs[0])
            ln.new(prev, s[0])
            s[1].default_value = T.tono("Piel clara", "Sombra")
            ln.new(next(o for o in mx.outputs if o.type == "RGBA"), em.inputs[0])


# ---- 3. PELO TRASERO (corona cohesiva en zigzag como la hoja de referencia) -------------------------------------
def pintar_pelo_detras():
    """Reemplaza la imagen `Pelo por detrás` por una versión 2400×2640 más limpia, con brillos cohesivos en corona."""
    m = bpy.data.materials.get("Pelo del casco")
    if not m:
        return
    tx = next((x for x in m.node_tree.nodes if x.type == "TEX_IMAGE" and x.image and "detrás" in x.image.name), None)
    if not tx:
        return
    import cabello as CB
    d = CB.ATRAS["detras"]
    esc = 5
    W, H = 400 * esc, 440 * esc
    X, Y = np.meshgrid((np.arange(W) + 0.5) / esc - 200.0, 170.0 - (np.arange(H) + 0.5) / esc)
    t = np.full((H, W), 0.58, np.float32)

    def pon(pts, w_fn, v, mezcla_suave=0.75):
        q = catmull(np.asarray(pts, float), 72)
        w = w_fn(np.linspace(0.0, 1.0, len(q)))
        x0, x1 = q[:, 0].min() - w.max() - 2, q[:, 0].max() + w.max() + 2
        y0, y1 = q[:, 1].min() - w.max() - 2, q[:, 1].max() + w.max() + 2
        i0, i1 = np.searchsorted(-Y[:, 0], (-y1, -y0))
        j0, j1 = np.searchsorted(X[0], (x0, x1))
        if i1 <= i0 or j1 <= j0:
            return
        x, y = X[i0:i1, j0:j1], Y[i0:i1, j0:j1]
        n = np.full(x.shape, -9.0, np.float32)
        for a, b, wa, wb in zip(q[:-1], q[1:], w[:-1], w[1:]):
            e = b - a
            e2 = max(float(e[0] * e[0] + e[1] * e[1]), 1e-9)
            k = np.clip(((x - a[0]) * e[0] + (y - a[1]) * e[1]) / e2, 0.0, 1.0)
            n = np.maximum(n, (wa + (wb - wa) * k) * 0.5 - np.hypot(x - a[0] - k * e[0], y - a[1] - k * e[1]))
        k = np.clip(n * esc * mezcla_suave + 0.5, 0.0, 1.0)
        t[i0:i1, j0:j1] = t[i0:i1, j0:j1] * (1.0 - k) + v * k

    # Capa inferior de nuca más oscura + cuñas y puntas afinadas
    q = catmull(np.asarray(d["corte"], float), 80)
    k = np.clip((Y - np.interp(X, q[:, 0], q[:, 1])) * esc * 0.65 + 0.5, 0.0, 1.0)
    t = t * (1.0 - k) + 0.28 * k
    for p, a in d["cunas"]:
        pon(p, lambda u, a=a: a * (u ** 0.80), 0.28)
    for p, a in d["puntas_"]:
        pon(p, lambda u, a=a: a * paso(u, 0.0, 0.45) * ((1.0 - u) ** 0.78) * 1.25, 0.58)

    # Corona de brillos cohesiva en zigzag anime orgánico (trazos finos agrupados, más sutiles y variados)
    corona_grupos = [
        # (puntos, ancho_base, brillo)
        ([(-124, -140), (-117, -162), (-109, -135), (-102, -154), (-95, -130)], 5.2, 0.78),
        ([(-78, -126), (-72, -145), (-65, -124)], 4.8, 0.76),
        ([(-36, -114), (-30, -135), (-23, -112), (-17, -126), (-12, -110)], 5.4, 0.80),
        ([(18, -112), (25, -132), (32, -110), (40, -144), (48, -108)], 5.8, 0.83),
        ([(80, -122), (87, -142), (95, -119), (104, -156), (113, -118), (122, -150), (130, -132)], 5.6, 0.82),
    ]
    for grp, ancho, brillo in corona_grupos:
        for a, b in zip(grp[:-1], grp[1:]):
            pon([a, ((a[0] + b[0]) * 0.5, (a[1] + b[1]) * 0.5 - 2.2), b],
                lambda u, an=ancho: an * (np.sin(math.pi * np.clip(u, 0.04, 0.96)) ** 0.52), brillo, 0.65)
        for p in grp[1::2]:
            pon([(p[0], p[1] - 3.0), (p[0], p[1] + 17.0)],
                lambda u, an=ancho: (an * 0.78) * ((1.0 - u) ** 0.90), min(0.86, brillo + 0.03), 0.65)

    # Líneas de separación de mechones limpias y afiladas en las puntas
    for p, a in d["lineas"]:
        pon(p, lambda u, a=a: a * (np.sin(math.pi * np.clip(u, 0.02, 0.98)) ** 0.72), 0.0)

    tx.image = _guardar_y_cargar_png("Pelo_por_detras_v2", t)


# ---- 4. ZAPATOS, SUELA Y METALES --------------------------------------------------------------------------------
def pintar_zapatos_y_metales():
    """Añade costuras de puntera/empeine en `Cuero`, línea de canto y tacón en `Suela` y destello limpio en `Metal`."""
    # A. Cuero de los zapatos: añadir costura de puntera (v ≈ 0.72) y costura de cuarto/empeine en UV
    m_cu = bpy.data.materials.get("Cuero")
    if m_cu:
        H, W = 512, 512
        tinta = np.zeros((H, W), float)
        # Costura curva de la puntera (`cap-toe`, v ≈ 0.72 de u=0.06 a 0.94)
        _trazo_uv(tinta, [(0.05, 0.71), (0.30, 0.74), (0.50, 0.75), (0.70, 0.74), (0.95, 0.71)], 2.2, 0.95, "max")
        _trazo_uv(tinta, [(0.05, 0.695), (0.30, 0.725), (0.50, 0.735), (0.70, 0.725), (0.95, 0.695)], 1.5, 0.75, "pespunte", guiones=(4.0, 3.0))
        # Costuras laterales del cuarto (derby quarters, a ambos lados del pie)
        _trazo_uv(tinta, [(0.14, 0.22), (0.22, 0.42), (0.34, 0.56)], 2.0, 0.85, "pespunte", guiones=(4.0, 3.0))
        _trazo_uv(tinta, [(0.86, 0.22), (0.78, 0.42), (0.66, 0.56)], 2.0, 0.85, "pespunte", guiones=(4.0, 3.0))
        _conectar_tinta_en_material_tela(m_cu, _guardar_y_cargar_png("Zapato_costuras_v2", tinta), 0.78)

    # B. Suela: pasar de plano a suela con línea de canto a media altura y sombreado de tacón
    m_su = bpy.data.materials.get("Suela")
    if m_su:
        m_su.node_tree.nodes.clear()
        g = G(arbol=m_su.node_tree)
        _, y, z = g.xyz(g.n("ShaderNodeTexCoord").outputs["Object"])
        d = g.n("ShaderNodeBsdfDiffuse"); d.inputs[0].default_value = (1, 1, 1, 1)
        s = g.n("ShaderNodeShaderToRGB"); g.con(d.outputs[0], s.inputs[0])
        luz = g.rampa(g.rgb(s.outputs[0])[0], 0.14, 0.28)
        c = g.mezcla(luz, T.tono("Cuero negro", "Sombra"), T.tono("Cuero negro", "Sol", 0.82))
        # Línea oscura continua a mitad de altura del canto lateral (z ≈ 0.009 m)
        canto = g.rampa(g.m("ABSOLUTE", g.resta(z, 0.0095)), 0.0024, 0.0011)
        c = g.mezcla(g.por(canto, 0.85), c, T.tono("Tinta negra", "Sombra"))
        # Filo ligeramente más claro en el borde superior del cerco
        bisel = g.por(g.rampa(z, 0.015, 0.019), luz)
        c = g.mezcla(g.por(bisel, 0.40), c, T.tono("Cuero negro", "Claro", 0.65))
        T._sale(g, c)
        m_su["gama"] = "Cuero negro, Tinta negra"

    # C. Pisacorbatas (`Metal`): reconstruir con el metal pulido base + segundo destello diagonal nítido y bisel oscuro
    m_me = bpy.data.materials.get("Metal")
    if m_me:
        color = m_me.get("gama", "Acero")
        m_me.node_tree.nodes.clear()
        g = G(arbol=m_me.node_tree)
        u, v, _ = g.xyz(g.n("ShaderNodeUVMap", uv_map="UV").outputs[0])
        c = g.mezcla(g.rampa(v, 0.70, 0.82), T.tono(color, "Sol"), T.tono(color, "Medio"))
        c = g.mezcla(g.por(g.rampa(v, 0.16, 0.26), g.rampa(v, 0.62, 0.50)), c, T.tono(color, "Claro"))
        d1 = g.suma(u, g.por(v, -0.10))
        c = g.mezcla(g.por(g.rampa(g.m("ABSOLUTE", g.resta(d1, 0.34)), 0.16, 0.09), 0.65), c, (1, 1, 1, 1))
        d2 = g.suma(u, g.por(v, -0.12))
        c = g.mezcla(g.por(g.rampa(g.m("ABSOLUTE", g.resta(d2, 0.68)), 0.07, 0.025), 0.55), c, (1, 1, 1, 1))
        c = g.mezcla(g.por(g.rampa(g.m("ABSOLUTE", g.resta(u, 0.5)), 0.43, 0.48), 0.82), c, T.tono(color, "Medio"))
        T._sale(g, c)
        m_me["gama"] = color


def main():
    A = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    op = lambda n, d: A[A.index(n) + 1] if n in A else d
    base = os.path.abspath(op("--base", os.path.join(AQUI, "Antagonista.blend")))
    sal = os.path.abspath(op("--blend", os.path.join(AQUI, "Antagonista_v2.blend")))
    assert os.path.basename(sal) != "Antagonista.blend", "No sobrescribas Antagonista.blend"

    bpy.ops.wm.open_mainfile(filepath=base)
    pintar_traje()
    pintar_manos_y_piel()
    pintar_pelo_detras()
    pintar_zapatos_y_metales()

    import movimientos as MV
    r = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    MV.poner(r, "Lámina")
    bpy.ops.file.pack_all()
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=sal, compress=True)
    print("ANTAGONISTA_V2 guardado:", sal)


if __name__ == "__main__":
    main()
