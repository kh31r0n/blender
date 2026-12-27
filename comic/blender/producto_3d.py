# Productos del estilo anuncio en 3D a partir de su ficha (comic/productos/<id>/producto.json, anuncio.analizar_foto):
#   - silueta: media anchura de abajo arriba (de la mascara de la foto o del perfil de Gemini, ajustado a las cajas de
#     tapa y cuerpo) -> malla por secciones (redonda, ovalada o rectangular redondeada; el tubo se aplana hasta el sellado)
#   - la FOTO se proyecta de frente (producto.png: el recorte con la silueta en alfa) sobre las caras que miran a -Y: el
#     producto se ve como en la foto y por detras lleva el color de su ficha. En los envases transparentes solo se
#     proyecta lo impreso (impresion.png) sobre el vidrio, con paredes de grosor real y el liquido dentro.
#   - extras por envase: pipeta de cristal en el gotero, boquilla en la bomba.
# El producto queda de pie con la base en z=0, el eje en x=y=0 y el frente mirando a -Y (la camara por defecto).
import math, os
import bpy
from mathutils import Vector

def _lineal(hexa):
    h = hexa.lstrip("#"); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)

# ---------------------------------------------------------------- silueta
def _interp(vals, t):
    """vals en alturas uniformes de 0 a 1 (centros de fila) -> valor en t (0-1)."""
    n = len(vals); x = t * n - 0.5
    if x <= 0: return vals[0]
    if x >= n - 1: return vals[-1]
    i = int(x); f = x - i
    return vals[i] * (1 - f) + vals[i + 1] * f

def _z_de_caja(caja, prod):
    """[ymin, xmin, ymax, xmax] -> (z0, z1) en fraccion del alto del producto (0 abajo)."""
    py0, py1 = prod[0], prod[2]; h = max(1, py1 - py0)
    return max(0.0, (py1 - caja[2]) / h), min(1.0, (py1 - caja[0]) / h)

def medidas(f):
    """Alto, ancho de la caja (m) y la funcion media anchura(t) en m, t = altura relativa 0-1."""
    H = f["alto_mm"] / 1000.0
    w, h = f["tamano_foto"]; c = f["caja"]
    Wpx = (c[3] - c[1]) * w / 1000; Hpx = (c[2] - c[0]) * h / 1000
    W = H * Wpx / max(1, Hpx)
    mitad = f["silueta"]["mitad"]           # ya ajustada en anuncio.silueta_final (mascara o perfil por partes)
    return H, W, (lambda t: _interp(mitad, t) * H)

def _seccion(forma, rx, ry, n):
    """Puntos de la seccion (en sentido antihorario, empezando en +X) de media anchura rx y media profundidad ry."""
    pts = []
    if forma == "rectangular":
        rc = 0.32 * min(rx, ry); ax, ay = rx - rc, ry - rc
        for k in range(n):
            a = 2 * math.pi * k / n; c, s = math.cos(a), math.sin(a)
            # esquina redondeada: el punto del rectangulo redondeado en la direccion a (superelipse suave)
            p = 6.0; den = (abs(c) ** p + abs(s) ** p) ** (1 / p)
            pts.append((rx * c / den if den else 0, ry * s / den if den else 0))
        return pts
    return [(rx * math.cos(2 * math.pi * k / n), ry * math.sin(2 * math.pi * k / n)) for k in range(n)]

def _filete(r, d, rho):
    """Media anchura r a la distancia d (m) del extremo de una parte, con el canto redondeado de radio rho (m)."""
    if d >= rho: return r
    return max(0.0, r - (rho - math.sqrt(max(0.0, rho * rho - (rho - d) ** 2))))

def malla_seccion(nombre, filas, forma, n=64, cerrar=(True, True)):
    """filas = [(z, rx, ry)] de abajo arriba -> malla cerrada por secciones."""
    verts, caras = [], []
    for z, rx, ry in filas:
        for x, y in _seccion(forma, max(rx, 1e-5), max(ry, 1e-5), n): verts.append((x, y, z))
    for i in range(len(filas) - 1):
        a, b = i * n, (i + 1) * n
        for k in range(n):
            k2 = (k + 1) % n; caras.append((a + k, a + k2, b + k2, b + k))
    if cerrar[0]:
        verts.append((0, 0, filas[0][0])); c = len(verts) - 1
        for k in range(n): caras.append((c, (k + 1) % n, k))
    if cerrar[1]:
        verts.append((0, 0, filas[-1][0])); c = len(verts) - 1; b = (len(filas) - 1) * n
        for k in range(n): caras.append((c, b + k, b + (k + 1) % n))
    me = bpy.data.meshes.new(nombre); me.from_pydata(verts, [], caras); me.validate(); me.update()
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    try: me.set_sharp_from_angle(angle=math.radians(50))
    except Exception: pass
    return me

def malla_tubo(nombre, z0, z1, ancho, fondo, n=64, sellado=0.06):
    """Tubo de crema de pie sobre su tapa: seccion eliptica abajo (junto a la tapa) que se aplana hasta el sellado arriba;
    ancho(t) es la media anchura en m (t 0-1 del tubo). El sellado (ultimo 'sellado' del alto) es una tira plana."""
    filas = []; m = 48
    for i in range(m + 1):
        t = i / m; z = z0 + (z1 - z0) * t
        rx = ancho(t)
        aplana = max(0.0, (t - 0.0) / (1 - sellado)) if t < 1 - sellado else 1.0
        ry = max(0.0012, rx * fondo * (1 - aplana ** 1.7) + 0.0012 * aplana)
        if t < 0.05: rx *= 0.97 + 0.6 * t; ry *= 0.97 + 0.6 * t
        filas.append((z, rx, min(ry, rx)))
    return malla_seccion(nombre, filas, "ovalado", n)

# ---------------------------------------------------------------- materiales
def _arbol(m):
    m.use_nodes = True; nt = m.node_tree
    for nd in list(nt.nodes): nt.nodes.remove(nd)
    return nt, nt.nodes, nt.links

def _proyeccion(N, L, img, W, H, eje):
    """Image Texture de la foto proyectada de frente: u = eje + x/W, v = z/H (coordenadas de objeto) y factor de frente
    (las caras que miran a -Y la llevan; a los lados se funde con el color de base)."""
    tc = N.new("ShaderNodeTexCoord"); sep = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Object"], sep.inputs[0])
    u = N.new("ShaderNodeMath"); u.operation = 'MULTIPLY_ADD'; u.inputs[1].default_value = 1.0 / W; u.inputs[2].default_value = eje
    L.new(sep.outputs["X"], u.inputs[0])
    v = N.new("ShaderNodeMath"); v.operation = 'MULTIPLY'; v.inputs[1].default_value = 1.0 / H; L.new(sep.outputs["Z"], v.inputs[0])
    uv = N.new("ShaderNodeCombineXYZ"); L.new(u.outputs[0], uv.inputs["X"]); L.new(v.outputs[0], uv.inputs["Y"])
    tx = N.new("ShaderNodeTexImage"); tx.image = img; tx.extension = 'CLIP'; tx.interpolation = 'Cubic'
    L.new(uv.outputs[0], tx.inputs["Vector"])
    ns = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Normal"], ns.inputs[0])
    fr = N.new("ShaderNodeMapRange"); fr.clamp = True
    fr.inputs["From Min"].default_value = -0.12; fr.inputs["From Max"].default_value = -0.45      # -n.y: de lado a de frente
    L.new(ns.outputs["Y"], fr.inputs["Value"])
    fac = N.new("ShaderNodeMath"); fac.operation = 'MULTIPLY'; L.new(tx.outputs["Alpha"], fac.inputs[0]); L.new(fr.outputs["Result"], fac.inputs[1])
    return tx.outputs["Color"], fac.outputs[0]

def _principled(N, material, color):
    b = N.new("ShaderNodeBsdfPrincipled"); b.inputs["Base Color"].default_value = (*_lineal(color), 1)
    rug = {"plastico_brillante": 0.18, "plastico_mate": 0.5, "metal": 0.22, "vidrio_esmerilado": 0.4}.get(material, 0.3)
    b.inputs["Roughness"].default_value = rug
    if material == "metal": b.inputs["Metallic"].default_value = 1.0
    if material == "plastico_brillante":
        b.inputs["Coat Weight"].default_value = 0.35; b.inputs["Coat Roughness"].default_value = 0.08
    return b

def material_opaco(nombre, material, color, img, W, H, eje):
    m = bpy.data.materials.new(nombre); nt, N, L = _arbol(m)
    out = N.new("ShaderNodeOutputMaterial"); b = _principled(N, material, color)
    if img:
        col, fac = _proyeccion(N, L, img, W, H, eje)
        mx = N.new("ShaderNodeMix"); mx.data_type = 'RGBA'; mx.inputs["A"].default_value = (*_lineal(color), 1)
        L.new(fac, mx.inputs["Factor"]); L.new(col, mx.inputs["B"]); L.new(mx.outputs["Result"], b.inputs["Base Color"])
    L.new(b.outputs[0], out.inputs["Surface"])
    return m

def material_vidrio(nombre, material, color, img, W, H, eje):
    """Vidrio (o plastico transparente) con lo impreso de la etiqueta encima (opaco donde hay tinta)."""
    m = bpy.data.materials.new(nombre); nt, N, L = _arbol(m)
    out = N.new("ShaderNodeOutputMaterial")
    g = N.new("ShaderNodeBsdfPrincipled"); tinte = _lineal(color)
    g.inputs["Base Color"].default_value = (*[0.85 + 0.15 * c for c in tinte], 1)
    g.inputs["Transmission Weight"].default_value = 1.0
    g.inputs["Roughness"].default_value = 0.32 if material == "vidrio_esmerilado" else 0.02
    g.inputs["IOR"].default_value = 1.49 if material == "acrilico" else 1.5
    sup = g.outputs[0]
    if img:
        col, fac = _proyeccion(N, L, img, W, H, eje)
        # solo la cara exterior delantera: ni la pared de atras (vista a traves del vidrio, con las letras del reves) ni
        # las caras interiores llevan la etiqueta
        geo = N.new("ShaderNodeNewGeometry"); tc = N.new("ShaderNodeTexCoord"); sp = N.new("ShaderNodeSeparateXYZ")
        L.new(tc.outputs["Object"], sp.inputs[0])
        dl = N.new("ShaderNodeMath"); dl.operation = 'LESS_THAN'; dl.inputs[1].default_value = 0.0; L.new(sp.outputs["Y"], dl.inputs[0])
        fr = N.new("ShaderNodeMath"); fr.operation = 'SUBTRACT'; fr.inputs[0].default_value = 1.0; L.new(geo.outputs["Backfacing"], fr.inputs[1])
        m1 = N.new("ShaderNodeMath"); m1.operation = 'MULTIPLY'; L.new(fac, m1.inputs[0]); L.new(dl.outputs[0], m1.inputs[1])
        m2 = N.new("ShaderNodeMath"); m2.operation = 'MULTIPLY'; L.new(m1.outputs[0], m2.inputs[0]); L.new(fr.outputs[0], m2.inputs[1])
        fac = m2.outputs[0]
        tinta = N.new("ShaderNodeBsdfPrincipled"); L.new(col, tinta.inputs["Base Color"]); tinta.inputs["Roughness"].default_value = 0.35
        mx = N.new("ShaderNodeMixShader"); L.new(fac, mx.inputs["Fac"]); L.new(sup, mx.inputs[1]); L.new(tinta.outputs[0], mx.inputs[2])
        sup = mx.outputs[0]
    L.new(_sombra_color(N, L, sup, (0.9, 0.9, 0.9)), out.inputs["Surface"])
    return m

def _sombra_color(N, L, sup, color):
    """Los rayos de sombra atraviesan el vidrio y el liquido tenidos (sombra clara y de color, como las causticas de un
    frasco al sol) en vez de pararse en negro."""
    lp = N.new("ShaderNodeLightPath"); tr = N.new("ShaderNodeBsdfTransparent"); tr.inputs["Color"].default_value = (*color, 1)
    mx = N.new("ShaderNodeMixShader"); L.new(lp.outputs["Is Shadow Ray"], mx.inputs["Fac"]); L.new(sup, mx.inputs[1]); L.new(tr.outputs[0], mx.inputs[2])
    return mx.outputs[0]

def material_liquido(nombre, color):
    m = bpy.data.materials.new(nombre); nt, N, L = _arbol(m)
    out = N.new("ShaderNodeOutputMaterial"); b = N.new("ShaderNodeBsdfPrincipled")
    c = _lineal(color); b.inputs["Base Color"].default_value = (*c, 1)
    b.inputs["Transmission Weight"].default_value = 1.0; b.inputs["Roughness"].default_value = 0.0; b.inputs["IOR"].default_value = 1.34
    vol = N.new("ShaderNodeVolumeAbsorption"); vol.inputs["Color"].default_value = (*c, 1); vol.inputs["Density"].default_value = 3.0
    L.new(_sombra_color(N, L, b.outputs[0], tuple(0.35 + 0.65 * x for x in c)), out.inputs["Surface"]); L.new(vol.outputs[0], out.inputs["Volume"])
    return m

def _imagen(carpeta, archivo):
    r = os.path.join(carpeta, archivo or "")
    return bpy.data.images.load(r, check_existing=True) if archivo and os.path.exists(r) else None

# ---------------------------------------------------------------- producto
TRANSPARENTES = ("vidrio", "acrilico", "vidrio_esmerilado")

def construir(f, carpeta, col_, nombre=None, n=64):
    """Producto de la ficha f (carpeta = la de sus recortes). Devuelve (raiz, info): la raiz es un Empty en la base;
    info = alto, ancho, fondo (m), partes y la altura del hombro (para gotas y encuadres)."""
    nombre = nombre or f["id"]
    H, W, mitad = medidas(f)
    c = f["caja"]; cu = f["cuerpo"]; ta = f.get("tapa") or {}
    eje = f["silueta"].get("eje", 0.5)
    zc0, zc1 = _z_de_caja(cu["caja"], c) if cu.get("caja") else (0.0, 1.0)
    zt = _z_de_caja(ta["caja"], c) if ta.get("caja") else None
    if zt and abs(zt[0] - zc1) < 0.06: zc1 = zt[0]                     # la tapa empieza donde acaba el cuerpo
    if zt and abs(zt[1] - zc0) < 0.06: zc0 = zt[1]                     # tubo de pie sobre su tapa
    fondo = cu.get("fondo", 1.0) if cu.get("forma") != "redondo" else 1.0
    raiz = bpy.data.objects.new(nombre, None); col_.objects.link(raiz); raiz.empty_display_size = H * 0.4
    raiz["producto"] = f["id"]
    img = _imagen(carpeta, f["recortes"].get("producto")); imp = _imagen(carpeta, f["recortes"].get("impresion"))
    transparente = cu["material"] in TRANSPARENTES
    obs = {}

    def filas_parte(t0, t1, forma_ry, m=56, b=None):
        """Secciones de la parte entre las alturas relativas t0 y t1, con los cantos de arriba y abajo redondeados (radio
        en m: ~1,5 mm + 4 % de la media anchura, nunca mas de un 30 % del alto de la parte); filas densas en los cantos."""
        z0, z1 = t0 * H, t1 * H
        rho = min(0.0015 + 0.04 * mitad((t0 + t1) / 2), 0.3 * (z1 - z0)) if b is None else b
        zs = sorted(set([z0 + (z1 - z0) * i / m for i in range(m + 1)] +
                        [z0 + rho * (1 - math.cos(math.pi / 2 * i / 6)) for i in range(7)] +
                        [z1 - rho * (1 - math.cos(math.pi / 2 * i / 6)) for i in range(7)]))
        out = []
        for z in zs:
            r = _filete(mitad(z / H), min(z - z0, z1 - z), rho)
            out.append((z, r, r * forma_ry))
        return out

    # cuerpo
    if f["envase"] == "tubo":
        me = malla_tubo(f"{nombre} cuerpo", zc0 * H, zc1 * H, lambda t: mitad(zc0 + (zc1 - zc0) * t), max(0.3, fondo))
    else:
        me = malla_seccion(f"{nombre} cuerpo", filas_parte(zc0, zc1, fondo), "rectangular" if cu["forma"] == "rectangular" else "ovalado", n)
    ob = bpy.data.objects.new(f"{nombre} cuerpo", me); col_.objects.link(ob); ob.parent = raiz; obs["cuerpo"] = ob
    if transparente:
        ob.data.materials.append(material_vidrio(f"{nombre} vidrio", cu["material"], cu["color"], imp, W, H, eje))
        sol = ob.modifiers.new("Pared", 'SOLIDIFY'); sol.thickness = max(0.0012, 0.035 * mitad((zc0 + zc1) / 2)); sol.offset = -1
        sol.use_even_offset = True
        if cu.get("liquido_color") and cu.get("liquido_nivel", 0) > 0.05:
            pared = sol.thickness + 0.0003
            zl1 = zc0 + (zc1 - zc0) * min(0.97, cu["liquido_nivel"])
            filas = []
            for z, rx, ry in filas_parte(zc0, zl1, fondo, b=0.002):
                filas.append((max(z, zc0 * H + pared * 2.5), max(1e-4, rx - pared), max(1e-4, ry - pared * fondo)))
            ml = malla_seccion(f"{nombre} liquido", filas, "rectangular" if cu["forma"] == "rectangular" else "ovalado", n)
            ol = bpy.data.objects.new(f"{nombre} liquido", ml); col_.objects.link(ol); ol.parent = raiz
            ol.data.materials.append(material_liquido(f"{nombre} liquido", cu["liquido_color"])); obs["liquido"] = ol
    else:
        ob.data.materials.append(material_opaco(f"{nombre} cuerpo", cu["material"], cu["color"], img, W, H, eje))
    # tapa
    if zt:
        forma_t = "rectangular" if (cu["forma"] == "rectangular" and ta.get("tipo") in ("tapon", "plana", "rosca")) else "ovalado"
        ft = fondo if forma_t == "rectangular" else 1.0
        mt = malla_seccion(f"{nombre} tapa", filas_parte(zt[0], zt[1], ft), forma_t, n)
        ot = bpy.data.objects.new(f"{nombre} tapa", mt); col_.objects.link(ot); ot.parent = raiz; obs["tapa"] = ot
        if ta.get("material") in TRANSPARENTES:
            ot.data.materials.append(material_vidrio(f"{nombre} tapa", ta["material"], ta["color"], None, W, H, eje))
        else:
            ot.data.materials.append(material_opaco(f"{nombre} tapa", ta.get("material", "plastico_brillante"), ta.get("color", "#FFFFFF"), img, W, H, eje))
        if ta.get("tipo") == "gotero" and transparente:                 # pipeta de cristal dentro del frasco
            r = max(0.0012, mitad((zc0 + zc1) / 2) * 0.09)
            zp0 = (zc0 + (zc1 - zc0) * 0.12) * H; zp1 = zt[0] * H
            filas = [(zp0, r * 0.35, r * 0.35), (zp0 + r * 2.5, r, r), (zp1, r, r)]
            mp = malla_seccion(f"{nombre} pipeta", filas, "ovalado", 24)
            op = bpy.data.objects.new(f"{nombre} pipeta", mp); col_.objects.link(op); op.parent = raiz
            op.data.materials.append(material_vidrio(f"{nombre} pipeta", "vidrio", "#FFFFFF", None, W, H, eje)); obs["pipeta"] = op
        if f["envase"] == "bomba":                                     # boquilla lateral del cabezal
            zb = (zt[0] + (zt[1] - zt[0]) * 0.78) * H; rb = mitad(zt[0] + (zt[1] - zt[0]) * 0.78)
            larg = max(0.008, rb * 0.9); g = max(0.0015, rb * 0.16)
            bpy_me = malla_seccion(f"{nombre} boquilla", [(0, g, g), (larg, g, g)], "ovalado", 16)
            obq = bpy.data.objects.new(f"{nombre} boquilla", bpy_me); col_.objects.link(obq); obq.parent = raiz
            obq.location = (rb * 0.7, 0, zb); obq.rotation_euler = (0, math.radians(90), 0)
            obq.data.materials.append(ot.data.materials[0]); obs["boquilla"] = obq
    D = 2 * max(mitad(t) for t in [i / 40 for i in range(41)]) * fondo
    info = dict(alto=H, ancho=W, fondo=D, partes=list(obs), hombro=zc1 * H, tapa=(zt[0] * H, zt[1] * H) if zt else None,
                transparente=transparente)
    raiz["alto"] = H; raiz["ancho"] = W; raiz["fondo"] = D
    return raiz, info
