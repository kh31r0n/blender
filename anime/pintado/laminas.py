"""Proyección de láminas planas por vista sobre las mallas de Jesús y mezcla de luz mixta en EEVEE.

Cada lámina es un PNG RGBA de 8 bits en espacio Non-Color a 4× el tamaño del dibujo:
    R = tinta, G = sombra pintada, B = brillo, A = cobertura (1 donde manda la lámina, 0 donde manda el material base).

Uso:
    blender -b Jesus_anime_v4.blend --factory-startup -P pintado/laminas.py -- --probar-cuadricula /tmp/cuadricula_v4
"""
import json, math, os, sys
AQUI = os.path.dirname(os.path.abspath(__file__))
ANIME = os.path.dirname(AQUI)
if ANIME not in sys.path: sys.path.insert(0, ANIME)
if os.path.join(ANIME, "medidas") not in sys.path: sys.path.insert(0, os.path.join(ANIME, "medidas"))

import numpy as np

ESC = 4   # resolución de las láminas respecto al dibujo (4×)
MM, EJE, SUELO, DC, ZC = .00166, 433.0, 1088.0, 5.8, 1.55
ANCHO_CUERPO, ALTO_CUERPO = 864, 1152

VISTAS_CUERPO = ("frente", "derecha", "espalda", "izquierda")
VISTAS_PELO = ("F", "A", "B", "nuca")
VISTAS_CARA = ("F", "A", "B")

# Recortes por vista de la hoja de tres vistas (1617 × 608) y de la nuca ortográfica.
CORTES_CARA = {
    "F": (0, 0, 540, 608),
    "A": (540, 0, 538, 608),
    "B": (1078, 0, 539, 608),
    "nuca": (0, 0, 540, 608),
}

with open(os.path.join(ANIME, "medidas", "cara.json")) as _f:
    CAM_CARA = json.load(_f)["camaras"]

# Configuración de cada pieza que recibe láminas:
# (clave_archivo, objetos, nombre_material, vistas, modo_espacio)
PIEZAS_LAMINAS = (
    ("tunica", ("Túnica",), "Lino", VISTAS_CUERPO, "cuerpo"),
    ("manto", ("Manto",), "Lana", VISTAS_CUERPO, "cuerpo"),
    ("cuerda", ("Cíngulo",), "Cuerda", VISTAS_CUERPO, "cuerda"),
    ("piel", ("Cuerpo",), "Piel", VISTAS_CUERPO, "cuerpo"),
    ("correas", ("Correas.L", "Correas.R"), "Cuero", VISTAS_CUERPO, "cuerpo"),
    ("suela", ("Suela.L", "Suela.R"), "Suela", VISTAS_CUERPO, "cuerpo"),
    ("pelo", ("Pelo",), "Pelo", VISTAS_PELO, "pelo"),
    ("cara", ("Cabeza",), "Cara", VISTAS_CARA, "cara"),
)


def giro_cara(yaw, pit, rol):
    a, b, c = yaw, pit, rol
    Y = np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]])
    X = np.array([[1, 0, 0], [0, np.cos(b), -np.sin(b)], [0, np.sin(b), np.cos(b)]])
    Z = np.array([[np.cos(c), -np.sin(c), 0], [np.sin(c), np.cos(c), 0], [0, 0, 1]])
    return Z @ X @ Y


def tamano_vista(vista, esc=1):
    """Tamaño (ancho, alto) de la vista a escala `esc` (1 = dibujo, 4 = lámina)."""
    if vista in VISTAS_CUERPO:
        return int(round(ANCHO_CUERPO * esc)), int(round(ALTO_CUERPO * esc))
    _, _, w, h = CORTES_CARA[vista]
    return int(round(w * esc)), int(round(h * esc))


def mundo_a_cabeza(P):
    """Pasa coordenadas del mundo en reposo (metros) a píxeles frontales de cabeza.py."""
    import cabeza as K
    P = np.asarray(P, float)
    return np.stack([P[..., 0] / K.U, (K.OJO_Z - P[..., 2]) / K.U, (K.OJO_Y - P[..., 1]) / K.U], -1)


def proyectar(P, vista, espacio="cuerpo"):
    """Devuelve coordenadas (x, y) en píxeles 1× del recorte de esa vista."""
    P = np.asarray(P, float)
    if vista in VISTAS_CUERPO:
        if vista == "frente":
            k = 1.0 + P[:, 1] / DC
            x = P[:, 0] / k / MM + EJE
            y = SUELO - (ZC + (P[:, 2] - ZC) / k) / MM
        elif vista == "espalda":
            x = EJE - P[:, 0] / MM
            y = SUELO - P[:, 2] / MM
        elif vista == "izquierda":   # lado izquierdo de la imagen frontal (-X del mundo, derecha del personaje)
            x = EJE - P[:, 1] / MM
            y = SUELO - P[:, 2] / MM
        elif vista == "derecha":     # lado derecho de la imagen frontal (+X del mundo, izquierda del personaje)
            x = EJE + P[:, 1] / MM
            y = SUELO - P[:, 2] / MM
        else:
            raise ValueError(vista)
        return np.stack([x, y], 1)

    q = mundo_a_cabeza(P) if espacio != "cabeza_px" else P
    x0, y0, _, _ = CORTES_CARA[vista]
    if vista == "nuca":
        x = 270.0 - q[:, 0]
        y = 299.0 + q[:, 1]
        return np.stack([x - x0, y - y0], 1)
    s, yaw, pit, rol, tx, ty = CAM_CARA[vista]
    M = giro_cara(yaw, pit, rol)
    W = (q @ M.T) * s + np.array([tx, ty, 0.0])
    return np.stack([W[:, 0] - x0, W[:, 1] - y0], 1)


def direccion_vista(P, vista):
    """Vector unitario desde cada punto P hacia la cámara de `vista` (en el mismo espacio que P: mundo para cuerpo/cabeza)."""
    P = np.asarray(P, float)
    if vista == "frente":
        d = np.array([0.0, -DC, ZC]) - P
        return d / np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-12)
    if vista == "espalda":
        return np.broadcast_to(np.array([[0.0, 1.0, 0.0]]), P.shape).copy()
    if vista == "izquierda":
        return np.broadcast_to(np.array([[-1.0, 0.0, 0.0]]), P.shape).copy()
    if vista == "derecha":
        return np.broadcast_to(np.array([[1.0, 0.0, 0.0]]), P.shape).copy()
    if vista == "nuca":
        # En coordenadas del mundo, la nuca mira hacia +Y (la cara mira hacia -Y).
        return np.broadcast_to(np.array([[0.0, 1.0, 0.0]]), P.shape).copy()
    _, yaw, pit, rol, _, _ = CAM_CARA[vista]
    M = giro_cara(yaw, pit, rol)
    dq = M.T @ np.array([0.0, 0.0, 1.0])   # en ejes de cabeza (x, y_abajo, z_frente)
    dw = np.array([dq[0], -dq[2], -dq[1]], float)
    dw /= np.linalg.norm(dw)
    return np.broadcast_to(dw[None, :], P.shape).copy()


def deformar_xy(xy, pares, radio=32.0):
    """Deforma suavemente coordenadas (x, y) 1× llevando `p_modelo` -> `p_dibujo` (interpolación RBF gaussiana regularizada).

    `pares`: secuencia de ((x_mod, y_mod), (x_dib, y_dib)).
    Como la lámina lleva el dibujo en sus píxeles originales y queremos que el punto del modelo lea el píxel del dibujo,
    en el punto `p_mod` la UV debe muestrear `p_dib`: `xy_nuevo(p_mod) = p_dib`.
    """
    if not pares:
        return xy
    src = np.array([a for a, _ in pares], float)
    dst = np.array([b for _, b in pares], float)
    despl = dst - src
    diff_cc = src[:, None, :] - src[None, :, :]
    K = np.exp(-np.sum(diff_cc ** 2, axis=-1) / (2.0 * radio ** 2))
    pesos = np.linalg.solve(K + 0.008 * np.eye(len(src)), despl)
    # Evaluar por bloques para no gastar memoria en mallas de 100k vértices.
    out = xy.copy()
    paso_b = 8192
    for i in range(0, len(xy), paso_b):
        bloque = xy[i:i + paso_b]
        d2 = np.sum((bloque[:, None, :] - src[None, :, :]) ** 2, axis=-1)
        out[i:i + paso_b] += np.exp(-d2 / (2.0 * radio ** 2)) @ pesos
    return out


def xy_a_uv(xy, vista):
    """Convierte coordenadas (x, y) 1× del recorte a UV de Blender (0..1)."""
    w, h = tamano_vista(vista, 1)
    return np.stack([xy[:, 0] / w, 1.0 - xy[:, 1] / h], 1)


# ---- extracción de posiciones, normales y visibilidad en Blender ------------------------------------------------
def puntos_exterior_posados(o, modo):
    """Posiciones (N, 3) y caras de la superficie exterior visible de `o` en la pose actual («Con el manto»).

    Para prendas con modificador «Grosor» (SOLIDIFY con offset=1), Blender desplaza los primeros N vértices a la cara
    exterior que ve la cámara: tomamos esos primeros N vértices evaluados para que la proyección coincida al subpíxel.
    Para pelo y cabeza, los vértices locales ya están en el espacio de reposo de `cara.json`.
    """
    import bpy
    n = len(o.data.vertices)
    F = [tuple(p.vertices) for p in o.data.polygons]
    if modo in ("pelo", "cara"):
        v = np.empty(n * 3, np.float32)
        o.data.vertices.foreach_get("co", v)
        return v.reshape(-1, 3).astype(float), F

    guardar = []
    for m in o.modifiers:
        usa = m.type == "ARMATURE" or (m.type == "SOLIDIFY" and m.name == "Grosor")
        if m.show_viewport != usa:
            guardar.append((m, m.show_viewport))
            m.show_viewport = usa
    bpy.context.view_layer.update()
    ev = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    v = np.empty(len(ev.vertices) * 3, np.float32)
    ev.vertices.foreach_get("co", v)
    v = v.reshape(-1, 3)[:n].astype(float)
    for m, val in guardar:
        m.show_viewport = val
    bpy.context.view_layer.update()
    return v, F


def caras_visibles(o, F):
    """En el cuerpo, ignora las caras ocultas por el modificador Mask («a la vista») al lanzar rayos de visibilidad."""
    vg = o.vertex_groups.get("a la vista")
    if not vg:
        return F
    gi = vg.index
    vis = {v.index for v in o.data.vertices if any(g.group == gi and g.weight > .5 for g in v.groups)}
    return [f for f in F if all(i in vis for i in f)]


def direcciones_superficie(P, F, modo):
    """Dirección saliente suave por vértice para repartir los pesos de las cámaras."""
    import ropa, cabeza as K
    if modo == "pelo":
        q = mundo_a_cabeza(P)
        # Centro volumétrico de la melena (q_z = -165): así toda la cortina y los laterales vistos en F, A y B quedan en su sector real.
        d_px = (q - np.array([0.0, 0.0, -165.0])) * np.array([1.0, 0.12, 1.0])
        dw = np.stack([d_px[:, 0], -d_px[:, 2], -d_px[:, 1]], 1)
        return dw / np.maximum(np.linalg.norm(dw, axis=1, keepdims=True), 1e-12)

    N = ropa.normales(P, F)
    if modo == "cuerda":
        # Cada cabo tiene 4 mm de radio: usamos la dirección macroscópica del cíngulo alrededor de la cintura
        # y hacia delante en el nudo y las caídas, con un toque suave de la normal local.
        rad = np.stack([P[:, 0], P[:, 1] - 0.010, np.zeros(len(P))], 1)
        rad /= np.maximum(np.linalg.norm(rad, axis=1, keepdims=True), 1e-12)
        caida = K.paso(1.01 - P[:, 2], 0.0, 0.05)[:, None]
        macro = (1.0 - 0.55 * caida) * rad + 0.55 * caida * np.array([[0.0, -1.0, 0.0]])
        D = 0.85 * macro + 0.15 * N
        return D / np.maximum(np.linalg.norm(D, axis=1, keepdims=True), 1e-12)

    pasadas = 36 if len(P) > 15000 else 14
    V = ropa.Vecinos(len(P), F)
    Ns = V.suave(N, pasadas)
    return Ns / np.maximum(np.linalg.norm(Ns, axis=1, keepdims=True), 1e-12)


def visibilidad_vista(P, F_bvh, F_suave, vista, modo):
    """Visibilidad suave [0..1] de cada vértice desde la cámara de `vista` frente a su propia malla."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    import ropa

    if modo == "cara":
        # El cráneo es convexo salvo la nariz, cuyas vistas F/A/B ya se reparten por ángulo.
        return np.ones(len(P), float)

    bvh = BVHTree.FromPolygons([Vector(p) for p in P], F_bvh)
    D = direccion_vista(P, vista)
    eps = 0.025 if modo == "pelo" else (0.018 if modo == "cuerda" else 0.012)
    dist = 4.5 if vista != "frente" else 5.5
    vis = np.empty(len(P), float)
    for i in range(len(P)):
        p = P[i]
        u = D[i]
        hit = bvh.ray_cast(Vector(p + u * eps), Vector(u), dist)[0]
        vis[i] = 1.0 if hit is None else 0.0
    if F_suave and modo != "cuerda":
        pasadas = 22 if modo == "pelo" else 16
        vis = ropa.Vecinos(len(P), F_suave).suave(vis, pasadas)
    return np.clip(vis, 0.0, 1.0)


def calcular_pesos_vistas(P, F, F_bvh, vistas, modo):
    """Reparte las vistas de una pieza con transición suave, sin marañas en solapes y sin zonas vacías (suma = 1)."""
    import cabeza as K
    N = direcciones_superficie(P, F, modo)
    if modo in ("pelo", "cara"):
        # Ángulo horizontal alrededor de la cabeza/melena: 0° = frente (-Y mundo), - = lado A (-X mundo), + = lado B (+X mundo).
        az = np.degrees(np.arctan2(N[:, 0], -N[:, 1]))
        # F cubre el frente; A y B cubren todas las sienes y laterales visibles en tres cuartos; nuca solo el dorso trasero real.
        pF = K.paso(az, -34.0, -24.0) * K.paso(az, 30.0, 21.0)
        if "nuca" in vistas:
            # A está a yaw=+39° y B a yaw=-30°: pasamos a nuca hacia ±100..116° antes del horizonte rasante de A/B.
            pA = K.paso(az, -24.0, -34.0) * K.paso(az, -118.0, -104.0)
            pB = K.paso(az, 21.0, 30.0) * K.paso(az, 110.0, 96.0)
            pN = K.paso(az, -104.0, -118.0) + K.paso(az, 96.0, 110.0)
            mapa = {"F": pF, "A": pA, "B": pB, "nuca": pN}
        else:
            pA = K.paso(az, -27.0, -36.0) * K.paso(az, -155.0, -130.0)
            pB = K.paso(az, 24.0, 33.0) * K.paso(az, 155.0, 130.0)
            mapa = {"F": pF, "A": pA, "B": pB}
        A = np.stack([np.maximum(mapa[v], 1e-5) for v in vistas], 0)
        return A / np.maximum(A.sum(0, keepdims=True), 1e-18)

    exp = 8.0
    sesgo = 0.20
    afinidad = []
    visib = []
    for v in vistas:
        dv = direccion_vista(P, v)
        c = (N * dv).sum(1)
        a = np.clip(c + sesgo, 0.0, None) ** exp
        afinidad.append(a)
        visib.append(visibilidad_vista(P, F_bvh, F, v, modo))
    A = np.stack(afinidad, 0)
    V = np.stack(visib, 0)
    raw = A * (V + 1e-3)
    suma = np.maximum(raw.sum(0, keepdims=True), 1e-18)
    return raw / suma


def asignar_atributos_objeto(o, vistas, modo, encajes=None):
    """Calcula y guarda en la malla de `o` una capa UV (`UV_<vista>`) y un atributo `peso_<vista>` por vista."""
    P, F = puntos_exterior_posados(o, modo)
    Fb = caras_visibles(o, F)
    W = calcular_pesos_vistas(P, F, Fb, vistas, modo)
    me = o.data
    if modo == "pelo" and "tono" in me.attributes:
        # El forro interior (tono == 0) queda en sombra profunda bajo las cortinas y no debe recibir trazos proyectados.
        tono = np.empty(len(P), np.float32)
        me.attributes["tono"].data.foreach_get("value", tono)
        W = W * (tono >= 0.05)[None, :].astype(float)
    lv = np.empty(len(me.loops), int)
    me.loops.foreach_get("vertex_index", lv)

    for idx, v in enumerate(vistas):
        xy = proyectar(P, v, modo)
        if encajes and v in encajes:
            xy = deformar_xy(xy, encajes[v])
        uv = xy_a_uv(xy, v)
        nom_uv = f"UV_{v}"
        capa = me.uv_layers.get(nom_uv) or me.uv_layers.new(name=nom_uv)
        capa.data.foreach_set("uv", uv[lv].astype(np.float32).ravel())

        nom_p = f"peso_{v}"
        if nom_p in me.attributes:
            me.attributes.remove(me.attributes[nom_p])
        me.attributes.new(nom_p, "FLOAT", "POINT").data.foreach_set("value", W[idx].astype(np.float32))
    me.update()
    return P, W


def _limpiar_nodos_pintado(nt):
    """Retira los nodos de láminas anteriores si se vuelve a ejecutar sobre el mismo material, restaurando Emission."""
    em = next((x for x in nt.nodes if x.type == "EMISSION"), None)
    marcados = [x for x in nt.nodes if x.name.startswith("LP_")]
    if not marcados:
        return
    # Si guardamos el enlace previo en LP_mezcla_final, reconectarlo a Emission antes de borrar.
    fin = nt.nodes.get("LP_mezcla_final")
    if fin and em:
        s_rgba = [i for i in fin.inputs if i.type == "RGBA"]
        if s_rgba and s_rgba[0].links:
            nt.links.new(s_rgba[0].links[0].from_socket, em.inputs[0])
    for x in marcados:
        nt.nodes.remove(x)


def conectar_material_laminas(mat, clave, vistas, carpeta_laminas, color_brillo=None, tono_tinta="Sombra", dominancia_tinta=False, base_previa=False):
    """Conecta las láminas `carpeta_laminas/<clave>_<vista>.png` al material con la mezcla de luz mixta de 5 capas.

    base_previa=True (opción de la v7; por defecto no cambia nada): el paso 1 parte del color que ya daba el material
    (sombras de pliegue, contacto, tono claro y mancha; en las telas, antes de la trama) en vez de Sol/Medio planos,
    así la lámina solo añade pintura encima."""
    import bpy, tema_anime as T
    nt = mat.node_tree
    _limpiar_nodos_pintado(nt)
    nn, ln = nt.nodes, nt.links

    archivos = [(v, os.path.join(carpeta_laminas, f"{clave}_{v}.png")) for v in vistas]
    existentes = [(v, r) for v, r in archivos if os.path.exists(r)]
    if not existentes:
        return False

    em = next(x for x in nn if x.type == "EMISSION")
    viejo_socket = em.inputs[0].links[0].from_socket

    # Detectar si el material es de tela (el nodo que alimenta Emission es un VectorMath SCALE de la trama).
    trama_socket = None
    previo_socket = viejo_socket
    nd_prev = viejo_socket.node
    if nd_prev.type == "VECT_MATH" and nd_prev.operation == "SCALE" and nd_prev.inputs["Scale"].links:
        trama_socket = nd_prev.inputs["Scale"].links[0].from_socket
        if nd_prev.inputs[0].links:
            previo_socket = nd_prev.inputs[0].links[0].from_socket

    # Localizar el grupo «Anime: figura» principal (en Cara hay varios: el primero es la piel, los otros barba).
    figs = [x for x in nn if x.type == "GROUP" and x.node_tree and x.node_tree.name.startswith("Anime: figura")]
    fig = figs[0]
    if clave == "pelo" and "Luz extra" in fig.inputs and fig.inputs["Luz extra"].links:
        for lk in list(fig.inputs["Luz extra"].links):
            ln.remove(lk)
        fig.inputs["Luz extra"].default_value = 0.0
    luz = fig.outputs["Luz"]

    def entrada_fig(nombre):
        inp = fig.inputs[nombre]
        return inp.links[0].from_socket if inp.links else tuple(inp.default_value)

    def nuevo(tipo, nombre, **kw):
        x = nn.new(tipo)
        x.name = "LP_" + nombre
        for a, b in kw.items():
            setattr(x, a, b)
        return x

    def mat_op(op, a, b=None, clamp=False):
        x = nuevo("ShaderNodeMath", f"m_{len(nn)}", operation=op, use_clamp=clamp)
        if hasattr(a, "is_output"): ln.new(a, x.inputs[0])
        else: x.inputs[0].default_value = float(a)
        if b is not None:
            if hasattr(b, "is_output"): ln.new(b, x.inputs[1])
            else: x.inputs[1].default_value = float(b)
        return x.outputs[0]

    def vec_op(op, a, b=None, esc=None):
        x = nuevo("ShaderNodeVectorMath", f"vm_{len(nn)}", operation=op)
        if hasattr(a, "is_output"): ln.new(a, x.inputs[0])
        else: x.inputs[0].default_value = a[:3]
        if b is not None:
            if hasattr(b, "is_output"): ln.new(b, x.inputs[1])
            else: x.inputs[1].default_value = b[:3]
        if esc is not None:
            if hasattr(esc, "is_output"): ln.new(esc, x.inputs["Scale"])
            else: x.inputs["Scale"].default_value = float(esc)
        return x.outputs["Vector"]

    def mezcla_rgba(fac, a, b, nombre=None):
        x = nuevo("ShaderNodeMix", nombre or f"mix_{len(nn)}", data_type="RGBA")
        s = [i for i in x.inputs if i.type == "RGBA"]
        for sk, v in ((x.inputs[0], fac), (s[0], a), (s[1], b)):
            if hasattr(v, "is_output"): ln.new(v, sk)
            else: sk.default_value = v
        return next(o for o in x.outputs if o.type == "RGBA")

    # Acumular las vistas ponderadas por q_v = peso_v * A_v.
    # Con dominancia_tinta=True (pelo), en zonas de transición una sola vista gobierna la tinta R para evitar marañas.
    acc_rgb = None
    acc_a = None
    acc_r_dom = None
    acc_w_dom = None
    for v, ruta in existentes:
        nom_img = f"lamina_{clave}_{v}.png"
        img = bpy.data.images.get(nom_img)
        if img:
            img.filepath = ruta
            img.reload()
        else:
            img = bpy.data.images.load(ruta)
            img.name = nom_img
        img.colorspace_settings.name = "Non-Color"
        img.alpha_mode = "CHANNEL_PACKED"

        uv = nuevo("ShaderNodeUVMap", f"uv_{v}", uv_map=f"UV_{v}")
        tx = nuevo("ShaderNodeTexImage", f"tex_{v}", image=img, extension="CLIP", interpolation="Cubic")
        ln.new(uv.outputs[0], tx.inputs[0])
        at = nuevo("ShaderNodeAttribute", f"peso_{v}", attribute_name=f"peso_{v}")
        qv = mat_op("MULTIPLY", at.outputs["Fac"], tx.outputs["Alpha"])
        rgb_v = vec_op("SCALE", tx.outputs["Color"], esc=qv)
        acc_rgb = rgb_v if acc_rgb is None else vec_op("ADD", acc_rgb, rgb_v)
        acc_a = qv if acc_a is None else mat_op("ADD", acc_a, qv)
        if dominancia_tinta:
            sp_v = nuevo("ShaderNodeSeparateColor", f"sep_{v}")
            ln.new(tx.outputs["Color"], sp_v.inputs[0])
            wd = mat_op("MULTIPLY", mat_op("SUBTRACT", qv, 0.36), 1.0 / 0.28, clamp=True)
            rd = mat_op("MULTIPLY", sp_v.outputs["Red"], wd)
            acc_r_dom = rd if acc_r_dom is None else mat_op("ADD", acc_r_dom, rd)
            acc_w_dom = wd if acc_w_dom is None else mat_op("ADD", acc_w_dom, wd)

    inv_a = mat_op("DIVIDE", 1.0, mat_op("MAXIMUM", acc_a, 1e-4))
    rgb_norm = vec_op("SCALE", acc_rgb, esc=inv_a)
    sp = nuevo("ShaderNodeSeparateColor", "sep_canales")
    ln.new(rgb_norm, sp.inputs[0])
    canal_r = mat_op("DIVIDE", acc_r_dom, mat_op("MAXIMUM", acc_w_dom, 1e-4)) if dominancia_tinta else sp.outputs["Red"]
    cobertura = mat_op("MINIMUM", acc_a, 1.0, clamp=True)

    ctrl = nuevo("ShaderNodeGroup", "controles", node_tree=T.grupo_controles_pintado())

    # Mezcla de luz mixta de 5 pasos:
    # 1. Base: Sol con luz, Medio sin luz.
    c = previo_socket if base_previa else mezcla_rgba(luz, entrada_fig("Medio"), entrada_fig("Sol"))
    # 2. Brillo (B): pasa a Claro, solo donde hay luz.
    tono_claro = T.tono(color_brillo, "Claro") if isinstance(color_brillo, str) else (color_brillo or entrada_fig("Claro"))
    f_brillo = mat_op("MULTIPLY", mat_op("MULTIPLY", sp.outputs["Blue"], ctrl.outputs["Brillo"]), luz, clamp=True)
    c = mezcla_rgba(f_brillo, c, tono_claro)
    # 3. Sombra pintada (G): baja un tono, a Medio con luz y a Sombra sin luz.
    f_sombra = mat_op("MULTIPLY", sp.outputs["Green"], ctrl.outputs["Sombra"], clamp=True)
    c = mezcla_rgba(f_sombra, c, mezcla_rgba(luz, entrada_fig("Sombra"), entrada_fig("Medio")))
    # 4. Trama de la tela: multiplica lo anterior antes de la tinta.
    if trama_socket is not None:
        c = vec_op("SCALE", c, esc=trama_socket)
    # 5. Tinta (R): «Tinta sepia», igual con sol y en sombra.
    f_tinta = mat_op("MULTIPLY", canal_r, ctrl.outputs["Tinta"], clamp=True)
    c = mezcla_rgba(f_tinta, c, T.tono("Tinta sepia", tono_tinta))

    final = mezcla_rgba(cobertura, viejo_socket, c, nombre="mezcla_final")
    ln.new(final, em.inputs[0])

    # Registrar en mat["gama"] cualquier color añadido (p. ej. «Brillo castaño» o «Tinta sepia») para comprobar.py.
    actuales = [x.strip() for x in (mat.get("gama") or "").split(",") if x.strip()]
    for extra in ("Tinta sepia", color_brillo if isinstance(color_brillo, str) else None):
        if extra and extra not in actuales:
            actuales.append(extra)
    mat["gama"] = ", ".join(actuales)
    return True


OPCIONES_DEFECTO = {
    "tunica": {"tono_tinta": "Claro"},
    "pelo": {"color_brillo": "Brillo castaño", "dominancia_tinta": True},
}


def retirar_cintas_sustituidas(rig, carpeta_laminas):
    """Retira de las cintas 3D («Tinta de la túnica», «Tinta del manto», «Tinta del cuello») únicamente las caras
    donde una lámina activa ya sustituye la tinta; conserva las vistas que aún no tengan lámina.
    """
    import bpy, bmesh, jesus as J, ropa
    from mathutils import Vector
    from mathutils.kdtree import KDTree

    J.poner(rig, ropa.POSE)
    correspondencias = (
        ("Tinta de la túnica", "Túnica", "tunica", VISTAS_CUERPO),
        ("Tinta del manto", "Manto", "manto", VISTAS_CUERPO),
        ("Tinta del cuello", "Cuerpo", "piel", VISTAS_CUERPO),
    )
    for nom_cinta, nom_base, clave, vistas in correspondencias:
        ob_c = bpy.data.objects.get(nom_cinta)
        ob_b = bpy.data.objects.get(nom_base)
        if ob_c is None or ob_b is None:
            continue
        activas = [v for v in vistas if os.path.exists(os.path.join(carpeta_laminas, f"{clave}_{v}.png"))]
        if not activas:
            continue
        if len(activas) == len(vistas):
            ob_c.hide_render = True
            ob_c.hide_viewport = True
            continue

        Pb, _ = puntos_exterior_posados(ob_b, "cuerpo")
        pesos_act = np.zeros(len(Pb), float)
        for v in activas:
            at = ob_b.data.attributes.get(f"peso_{v}")
            if at:
                buf = np.empty(len(Pb), np.float32)
                at.data.foreach_get("value", buf)
                pesos_act += buf

        kd = KDTree(len(Pb))
        for i, p in enumerate(Pb):
            kd.insert(Vector(p), i)
        kd.balance()

        Pc, _ = puntos_exterior_posados(ob_c, "cuerpo")
        # Añadir un modificador Mask para ocultar de forma no destructiva los vértices cubiertos por láminas activas
        vg = ob_c.vertex_groups.get("sin_lamina") or ob_c.vertex_groups.new(name="sin_lamina")
        keep = [i for i, p in enumerate(Pc) if pesos_act[kd.find(Vector(p))[1]] < 0.35]
        vg.remove(list(range(len(Pc))))
        if keep:
            vg.add(keep, 1.0, "REPLACE")
        mod = ob_c.modifiers.get("Sustituido por lámina") or ob_c.modifiers.new("Sustituido por lámina", "MASK")
        mod.vertex_group = vg.name
        ob_c.hide_render = (len(keep) == 0)
        ob_c.hide_viewport = (len(keep) == 0)


def proyectar_todo(rig, carpeta_laminas, encajes_por_pieza=None, opciones_mat=None):
    """Pone a Jesús en «Con el manto», asigna UV y pesos a todas las piezas y conecta las láminas disponibles."""
    import bpy, jesus as J, ropa, tema_anime as T
    from pintado import encaje as E
    J.poner(rig, ropa.POSE)
    T.conectar_controles_pintado(rig)
    if encajes_por_pieza is None:
        encajes_por_pieza = E.encajes_por_pieza()
    opts = dict(OPCIONES_DEFECTO)
    if opciones_mat:
        opts.update(opciones_mat)
    conectadas = []
    for clave, nombres_ob, nom_mat, vistas, modo in PIEZAS_LAMINAS:
        for nob in nombres_ob:
            o = bpy.data.objects.get(nob)
            if o is not None:
                asignar_atributos_objeto(o, vistas, modo, encajes_por_pieza.get(clave))
        mat = bpy.data.materials.get(nom_mat)
        if mat and os.path.isdir(carpeta_laminas):
            kw = opts.get(clave, {})
            if conectar_material_laminas(mat, clave, vistas, carpeta_laminas, **kw):
                conectadas.append(clave)
    if os.path.isdir(carpeta_laminas):
        retirar_cintas_sustituidas(rig, carpeta_laminas)
    print("LAMINAS proyectadas; materiales conectados:", conectadas)
    return conectadas


def camara_vista(sc, vista, esc=1.0, rig=None):
    """Coloca la cámara de `sc` en cualquiera de las vistas de lámina (`frente`, `derecha`, `espalda`, `izquierda`, `F`, `A`, `B`, `nuca`)."""
    import bpy
    from mathutils import Matrix, Vector
    import cabeza as K, comparar_cuerpo as CU, comparar_cara as CC

    if vista == "frente":
        CU.camara(0, 0, ANCHO_CUERPO, ALTO_CUERPO, esc)
        return sc.camera
    if vista in ("espalda", "izquierda", "derecha"):
        c = bpy.data.objects.get("cámara") or bpy.data.objects.new("cámara", bpy.data.cameras.new("c"))
        if not c.users_collection: sc.collection.objects.link(c)
        c.data.type = "ORTHO"
        c.data.shift_x = 0.0
        c.data.shift_y = 0.0
        c.data.ortho_scale = max(ANCHO_CUERPO, ALTO_CUERPO) * MM
        cx = (ANCHO_CUERPO / 2.0 - EJE) * MM
        cz = (SUELO - ALTO_CUERPO / 2.0) * MM
        if vista == "espalda":
            # +x_img -> -X_mundo, +y_img -> -Z_mundo, cámara mira hacia -Y_mundo (desde +Y)
            ex, ey, ez = Vector((-1, 0, 0)), Vector((0, 0, 1)), Vector((0, 1, 0))
            pos = Vector((-cx, 4.0, cz))
        elif vista == "izquierda":
            # +x_img -> -Y_mundo, cámara en -X mirando a +X
            ex, ey, ez = Vector((0, -1, 0)), Vector((0, 0, 1)), Vector((-1, 0, 0))
            pos = Vector((-4.0, -cx, cz))
        else:
            # derecha: +x_img -> +Y_mundo, cámara en +X mirando a -X
            ex, ey, ez = Vector((0, 1, 0)), Vector((0, 0, 1)), Vector((1, 0, 0))
            pos = Vector((4.0, cx, cz))
        c.matrix_world = Matrix((ex, ey, ez)).transposed().to_4x4()
        c.matrix_world.translation = pos
        sc.camera = c
        sc.render.resolution_x = int(round(ANCHO_CUERPO * esc))
        sc.render.resolution_y = int(round(ALTO_CUERPO * esc))
        sc.render.resolution_percentage = 100
        return c

    # Vistas de cabeza/pelo: F, A, B, nuca, sobre los recortes CORTES_CARA.
    x0, y0, w, h = CORTES_CARA[vista]
    c = bpy.data.objects.get("cámara") or bpy.data.objects.new("cámara", bpy.data.cameras.new("c"))
    if not c.users_collection: sc.collection.objects.link(c)
    c.data.type = "ORTHO"
    c.data.shift_x = 0.0
    c.data.shift_y = 0.0
    if vista == "nuca":
        # x_px = 270 - q_x, y_px = 299 + q_y -> centro (w/2, h/2) corresponde a q = (270 - w/2, h/2 - 299, 0)
        qc = np.array([270.0 - (x0 + w / 2.0), (y0 + h / 2.0) - 299.0, 0.0])
        ex, ey, ez = Vector((-1, 0, 0)), Vector((0, 0, 1)), Vector((0, 1, 0))
        c.data.ortho_scale = max(w, h) * K.U
        c.matrix_world = Matrix((ex, ey, ez)).transposed().to_4x4()
        c.matrix_world.translation = Vector(K.mundo(qc)) + ez * 2.0
    else:
        s, yaw, pit, rol, tx, ty = CAM_CARA[vista]
        M = giro_cara(yaw, pit, rol)
        W = lambda q: Vector((q[0], -q[2], -q[1]))
        qc = M.T @ np.array([(x0 + w / 2.0 - tx) / s, (y0 + h / 2.0 - ty) / s, 0.0])
        ex, ey, ez = W(M[0]), -W(M[1]), W(M[2])
        c.data.ortho_scale = max(w, h) / s * K.U
        c.matrix_world = Matrix((ex, ey, ez)).transposed().to_4x4()
        c.matrix_world.translation = Vector(K.mundo(qc)) + ez * 2.0
    sc.camera = c
    sc.render.resolution_x = int(round(w * esc))
    sc.render.resolution_y = int(round(h * esc))
    sc.render.resolution_percentage = 100
    if rig is not None:
        bpy.context.view_layer.update()
        b = rig.pose.bones["cabeza"]
        c.matrix_world = b.matrix @ b.bone.matrix_local.inverted() @ c.matrix_world
    else:
        CC.acompana()
    return c


# ---- comprobación Etapa 1: cuadrícula de cruces cada 50 px ------------------------------------------------------
def hacer_lamina_cuadricula(ruta, w1, h1, paso_px=50, esc=ESC):
    """Genera un PNG RGBA 4× con fondo blanco, cuadrícula gris suave y cruces rojas centradas cada `paso_px` (en 1×)."""
    try:
        import cairo
        from PIL import Image
    except ImportError:
        import subprocess
        subprocess.run(["python3", os.path.abspath(__file__), "--hacer-grid", ruta, str(w1), str(h1), str(paso_px), str(esc)], check=True)
        return
    W, H = w1 * esc, h1 * esc
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    ctx = cairo.Context(surf)
    ctx.set_antialias(cairo.ANTIALIAS_NONE)
    ctx.set_source_rgba(1.0, 1.0, 1.0, 1.0)
    ctx.paint()

    ctx.set_source_rgba(0.85, 0.90, 0.95, 1.0)
    ctx.set_line_width(1.0)
    for x in range(paso_px, w1, paso_px):
        ctx.move_to(x * esc, 0); ctx.line_to(x * esc, H); ctx.stroke()
    for y in range(paso_px, h1, paso_px):
        ctx.move_to(0, y * esc); ctx.line_to(W, y * esc); ctx.stroke()

    ctx.set_antialias(cairo.ANTIALIAS_DEFAULT)
    ctx.set_source_rgba(0.95, 0.15, 0.15, 1.0)
    ctx.set_line_width(1.25 * esc)
    brazo = 4.0 * esc
    for x in range(paso_px, w1, paso_px):
        for y in range(paso_px, h1, paso_px):
            cx, cy = x * esc, y * esc
            ctx.move_to(cx - brazo, cy); ctx.line_to(cx + brazo, cy); ctx.stroke()
            ctx.move_to(cx, cy - brazo); ctx.line_to(cx, cy + brazo); ctx.stroke()
    # Punto central puro en canal verde (radio 0.9 px en 1×) en la intersección exacta de cada cruz para medir sin sesgo si una prenda tapa un brazo.
    ctx.set_source_rgba(0.0, 1.0, 0.0, 1.0)
    for x in range(paso_px, w1, paso_px):
        for y in range(paso_px, h1, paso_px):
            ctx.arc(x * esc, y * esc, 0.9 * esc, 0, 2 * math.pi)
            ctx.fill()

    buf = np.frombuffer(surf.get_data(), dtype=np.uint8).reshape(H, W, 4)
    rgba = buf[:, :, [2, 1, 0, 3]].copy()
    Image.fromarray(rgba, "RGBA").save(ruta)


def _leer_rgba_blender(ruta):
    import bpy
    im = bpy.data.images.load(ruta)
    w, h = im.size
    a = np.empty(w * h * 4, np.float32)
    im.pixels.foreach_get(a)
    bpy.data.images.remove(im)
    return a.reshape(h, w, 4)[::-1]


def probar_cuadricula(carpeta_salida, paso_px=50):
    """Proyecta la cuadrícula de cruces cada 50 px, renderiza desde las cámaras del dibujo y mide el error en píxeles 1×."""
    import bpy, jesus as J, ropa, tema_anime as T

    os.makedirs(carpeta_salida, exist_ok=True)
    rig = bpy.data.objects["Esqueleto de Jesús"]
    J.poner(rig, ropa.POSE)

    for _, nombres_ob, _, vistas, modo in PIEZAS_LAMINAS:
        for nob in nombres_ob:
            o = bpy.data.objects.get(nob)
            if o is not None:
                asignar_atributos_objeto(o, vistas, modo)

    ocultos_mod = []
    for o in bpy.data.objects:
        if o.type == "MESH":
            for m in o.modifiers:
                if m.name == "Línea" and m.show_render:
                    ocultos_mod.append((m, True))
                    m.show_render = False
                    m.show_viewport = False
    ocultos_ob = []
    for nob in ("Tinta de la túnica", "Tinta del manto", "Tinta del cuello"):
        o = bpy.data.objects.get(nob)
        if o and not o.hide_render:
            ocultos_ob.append(o)
            o.hide_render = True

    sc = bpy.context.scene
    esc_render = 2
    T.render(sc, 100, 100, 16)
    sc.render.film_transparent = True
    sc.render.filter_size = 1.0

    resultados = {}
    pruebas = [
        ("frente", ("Túnica", "Manto", "Cíngulo", "Cuerpo", "Correas.L", "Correas.R", "Suela.L", "Suela.R")),
        ("F", ("Pelo", "Cabeza")),
        ("A", ("Pelo", "Cabeza")),
        ("B", ("Pelo", "Cabeza")),
    ]

    for vista, objetos_vista in pruebas:
        w1, h1 = tamano_vista(vista, 1)
        ruta_grid = os.path.join(carpeta_salida, f"grid_{vista}.png")
        hacer_lamina_cuadricula(ruta_grid, w1, h1, paso_px, ESC)
        img_bl = bpy.data.images.load(ruta_grid)
        img_bl.colorspace_settings.name = "Non-Color"

        # En la prueba geométrica de proyección, pintar uniforme donde la cara mira a cámara (sin sesgar el centroide con un gradiente).
        mat_g = bpy.data.materials.new(f"MatGrid_{vista}")
        nt = mat_g.node_tree
        nt.nodes.clear()
        uv = nt.nodes.new("ShaderNodeUVMap"); uv.uv_map = f"UV_{vista}"
        tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = img_bl; tx.interpolation = "Linear"; tx.extension = "CLIP"
        ge = nt.nodes.new("ShaderNodeNewGeometry")
        mx_n = nt.nodes.new("ShaderNodeMix"); mx_n.data_type = "RGBA"
        s_rgba = [i for i in mx_n.inputs if i.type == "RGBA"]
        s_rgba[1].default_value = (1.0, 1.0, 1.0, 1.0)
        em = nt.nodes.new("ShaderNodeEmission")
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        nt.links.new(uv.outputs[0], tx.inputs[0])
        nt.links.new(ge.outputs["Backfacing"], mx_n.inputs[0])
        nt.links.new(tx.outputs[0], s_rgba[0])
        nt.links.new(next(o_s for o_s in mx_n.outputs if o_s.type == "RGBA"), em.inputs[0])
        nt.links.new(em.outputs[0], out.inputs[0])

        mat_bl = bpy.data.materials.get("MatGrid_Blanco")
        if not mat_bl:
            mat_bl = bpy.data.materials.new("MatGrid_Blanco")
            mat_bl.node_tree.nodes.clear()
            eb = mat_bl.node_tree.nodes.new("ShaderNodeEmission"); eb.inputs[0].default_value = (1, 1, 1, 1)
            ob_out = mat_bl.node_tree.nodes.new("ShaderNodeOutputMaterial")
            mat_bl.node_tree.links.new(eb.outputs[0], ob_out.inputs[0])

        prev_mats = {}
        prev_hide = {}
        conjunto = set(objetos_vista)
        for o in bpy.data.objects:
            if o.type != "MESH":
                continue
            prev_hide[o.name] = o.hide_render
            if o.name in conjunto:
                o.hide_render = False
                prev_mats[o.name] = [m for m in o.data.materials]
                o.data.materials.clear()
                o.data.materials.append(mat_g)
                for _ in prev_mats[o.name][1:]:
                    o.data.materials.append(mat_bl)
            else:
                o.hide_render = True

        camara_vista(sc, vista, esc_render, rig)
        ruta_ren = os.path.join(carpeta_salida, f"render_grid_{vista}.png")
        sc.render.filepath = ruta_ren
        bpy.ops.render.render(write_still=True)

        for o in bpy.data.objects:
            if o.type != "MESH":
                continue
            o.hide_render = prev_hide[o.name]
            if o.name in prev_mats:
                o.data.materials.clear()
                for m in prev_mats[o.name]:
                    o.data.materials.append(m)

        arr = _leer_rgba_blender(ruta_ren)
        errores = []
        rad = int(3 * esc_render)
        area_esp = math.pi * (0.9 * esc_render) ** 2
        for x in range(paso_px, w1, paso_px):
            for y in range(paso_px, h1, paso_px):
                cx, cy = int(round(x * esc_render)), int(round(y * esc_render))
                if cy - rad < 0 or cy + rad >= arr.shape[0] or cx - rad < 0 or cx + rad >= arr.shape[1]:
                    continue
                parche = arr[cy - rad:cy + rad + 1, cx - rad:cx + rad + 1]
                if parche[..., 3].min() < 0.99:
                    continue
                verde = np.clip(parche[..., 1] - np.maximum(parche[..., 0], parche[..., 2]), 0.0, None)
                # Un centro entero suma ~5.2 tras el antialiasing de cámara; < 3.6 indica que una arista/revés tapa parte del centro.
                if verde.sum() < 0.90 * esc_render ** 2:
                    continue
                yy, xx = np.mgrid[cy - rad:cy + rad + 1, cx - rad:cx + rad + 1]
                mx = (float((xx * verde).sum() / verde.sum()) + 0.5) / esc_render
                my = (float((yy * verde).sum() / verde.sum()) + 0.5) / esc_render
                err = math.hypot(mx - x, my - y)
                errores.append((err, x, y, mx, my))
        errs = np.array([e[0] for e in errores]) if errores else np.array([999.0])
        resultados[vista] = (len(errores), float(np.median(errs)), float(np.percentile(errs, 95)), float(errs.max()))
        peor = max(errores, key=lambda t: t[0]) if errores else None
        print(f"LAMINAS cuadrícula {vista:8s}: {len(errores):3d} cruces, mediana {resultados[vista][1]:.3f} px, P95 {resultados[vista][2]:.3f} px, máx {resultados[vista][3]:.3f} px" + (f" en ({peor[1]},{peor[2]})" if peor else ""))

    for m, val in ocultos_mod:
        m.show_render = val
        m.show_viewport = val
    for o in ocultos_ob:
        o.hide_render = False
    return resultados


if __name__ == "__main__":
    if "--hacer-grid" in sys.argv:
        i = sys.argv.index("--hacer-grid")
        hacer_lamina_cuadricula(sys.argv[i + 1], int(sys.argv[i + 2]), int(sys.argv[i + 3]), int(sys.argv[i + 4]), int(sys.argv[i + 5]))
        sys.exit(0)
    if "--" in sys.argv:
        A = sys.argv[sys.argv.index("--") + 1:]
        if "--probar-cuadricula" in A:
            carp = os.path.abspath(A[A.index("--probar-cuadricula") + 1])
            res = probar_cuadricula(carp)
            fallo = any(mx > 1.0 or n < 5 for n, _, _, mx in res.values())
            print("RESULTADO_CUADRICULA", "MAL" if fallo else "BIEN", res)
            sys.exit(1 if fallo else 0)
