# Tema COBALTO del estilo tecnico (TEMA["piezas"] = "cobalto"; referencias en comic/referencias/cobalto/): diorama
# isometrico blanco satinado con acentos azul cobalto, cristal esmerilado azulado y suelo claro con rejilla. Deriva del
# tema arcilla (tema_arcilla.py: todo malla, Cycles, luz de estudio, plataforma) y cambia:
#   - materiales de BlenderKit (TEMA["blenderkit"], blenderkit_mat.py): plastico blanco texturizado, plastico azul
#     brillante para los colores vivos, cristal esmerilado para lo translucido y cristal claro para el vidrio;
#   - mangueras: con flujo, TUBOS DE CRISTAL por los que ruedan bolas azules y blancas (referencia 4); sin flujo,
#     LINEAS DE LUZ incrustadas en la plataforma con un pulso que avanza (referencias 3 y 4);
#   - tarjetas flotantes: PANELES DE DATOS de cristal con barras y una curva (referencias 1, 2 y 5);
#   - suelo y plataforma con rejilla fina; alrededor de la plataforma, edificios blancos, depositos y esferas cobalto,
#     arboles y personas de cristal azulado (referencias 1, 2 y 6), bajos delante de la camara para no tapar.
import math, random
import bpy, bmesh
from mathutils import Vector, Matrix
import tecnico as T
from tema_arcilla import *
from tema_arcilla import _lineal, _remuestrear
import tema_arcilla as TA

def _tubo():
    return T.TEMA.get("tubo") or dict(radio=0.04)

# ---------------------------------------------------------------- mangueras
def pieza(p, col_, params, rx=False, col_neon=None):
    if p["forma"] == "manguera":
        nombre = p["id"] + ("_rx" if rx else "")
        if p.get("_flujo"): return tubo_cristal(nombre, p["camino"], col_neon or col_, rx)
        return linea_luz(nombre, p["camino"], col_neon or col_, rx)
    return TA.pieza(p, col_, params, rx=rx, col_neon=col_neon)

def _curva(nombre, pts, col_, radio, material, resolucion=6):
    cu = bpy.data.curves.new(nombre, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = radio; cu.bevel_resolution = resolucion
    cu.use_fill_caps = True; cu.bevel_factor_mapping_end = 'SPLINE'
    sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
    for i, q in enumerate(pts): sp.points[i].co = (q.x, q.y, q.z, 1)
    ob = bpy.data.objects.new(nombre, cu); col_.objects.link(ob); cu.materials.append(material)
    return ob

def tubo_cristal(nombre, camino, col_, rx=False):
    """Tubo de cristal esmerilado por el camino (eje a la altura de TEMA["cinta"]["z"]), con abrazaderas blancas que lo
    sujetan a la plataforma cada ~0,3 m. Las bolas del flujo ruedan por dentro (fichas_flujo)."""
    R = _tubo()["radio"]
    pts = _remuestrear(T.suave3([Vector(v) for v in camino]), 0.01)
    if rx: return _curva(nombre, pts, col_, R, material_arcilla("gris_claro", alfa=0.25))
    ob = _curva(nombre, pts, col_, R, material_arcilla(T.TEMA.get("manguera", "hielo"), tipo="vidrio"))
    # tubo HUECO de pared fina: una curva con bisel es una barra maciza, que deformaba las bolas como una lente
    ob.data.use_fill_caps = False
    so = ob.modifiers.new("Pared", 'SOLIDIFY'); so.thickness = 0.003; so.offset = -1.0; so.use_even_offset = True
    largo = sum((b - a).length for a, b in zip(pts, pts[1:]))
    bm = bmesh.new(); acu = 0.0; prox = 0.15
    for a, b in zip(pts, pts[1:]):
        d = (b - a).length
        while prox <= acu + d and prox < largo - 0.1:
            q = a.lerp(b, (prox - acu) / max(d, 1e-6)); t = (b - a).normalized()
            rot = t.to_track_quat('Z', 'Y').to_matrix().to_4x4()
            bmesh.ops.create_cone(bm, cap_ends=True, segments=24, radius1=R * 1.18, radius2=R * 1.18, depth=0.018,
                                  matrix=Matrix.Translation(q) @ rot)                       # aro alrededor del tubo
            bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((q.x, q.y, (q.z - R) / 2)) @
                                  Matrix.Diagonal((0.03, 0.03, max(0.004, q.z - R), 1)))    # pie hasta la plataforma
            prox += 0.3
        acu += d
    if bm.verts:
        me = bpy.data.meshes.new(nombre + "_abrazaderas"); bm.to_mesh(me)
        for pl in me.polygons: pl.use_smooth = True
        me.materials.append(material_arcilla("blanco"))
        a = bpy.data.objects.new(nombre + "_abrazaderas", me); col_.objects.link(a); hijo(a, ob)
    bm.free()
    return ob

def material_pulso(nombre, largo, color, paso=0.6, velocidad=0.5):
    """Linea de luz: emision tenue del color con un pulso brillante que avanza del origen al destino. La emision es la
    del material de BlenderKit (TEMA["blenderkit"]["emision"]); sin descarga, una emision propia."""
    import blenderkit_mat as BKM
    m, emi = BKM.emisivo(color, nombre)
    if m is None:
        m = bpy.data.materials.new(nombre); m.use_nodes = True
        for n in list(m.node_tree.nodes): m.node_tree.nodes.remove(n)
        out = m.node_tree.nodes.new("ShaderNodeOutputMaterial"); emi = m.node_tree.nodes.new("ShaderNodeEmission")
        emi.inputs["Color"].default_value = (*_lineal(color), 1); m.node_tree.links.new(emi.outputs[0], out.inputs["Surface"])
    nt = m.node_tree; N = nt.nodes; L = nt.links
    uv = N.new("ShaderNodeUVMap"); sep = N.new("ShaderNodeSeparateXYZ"); L.new(uv.outputs["UV"], sep.inputs[0])
    esc = N.new("ShaderNodeMath"); esc.operation = 'MULTIPLY'; esc.inputs[1].default_value = largo / paso
    L.new(sep.outputs["X"], esc.inputs[0])
    avance = N.new("ShaderNodeValue")
    d = avance.outputs[0].driver_add("default_value").driver; d.type = 'SCRIPTED'
    d.expression = f"frame*{velocidad / paso / 24.0:.5f}"
    resta = N.new("ShaderNodeMath"); resta.operation = 'SUBTRACT'; L.new(esc.outputs[0], resta.inputs[0]); L.new(avance.outputs[0], resta.inputs[1])
    fr = N.new("ShaderNodeMath"); fr.operation = 'FRACT'; L.new(resta.outputs[0], fr.inputs[0])
    curva = N.new("ShaderNodeFloatCurve")          # pulso: sube rapido y se apaga despacio (cola)
    c = curva.mapping.curves[0]; c.points[0].location = (0, 0); c.points[1].location = (1, 0)
    c.points.new(0.88, 1.0); c.points.new(0.45, 0.05); curva.mapping.update()
    L.new(fr.outputs[0], curva.inputs["Value"])
    fz = N.new("ShaderNodeMapRange"); fz.inputs["To Min"].default_value = 1.2; fz.inputs["To Max"].default_value = 7.0
    L.new(curva.outputs[0], fz.inputs["Value"]); L.new(fz.outputs["Result"], emi.inputs["Strength"])
    return m

def linea_luz(nombre, camino, col_, rx=False):
    """Linea de luz incrustada en la plataforma por el camino de la manguera (aplanado a z=0), con un pulso que avanza."""
    pts = _remuestrear(T.suave3([Vector((v[0], v[1], 0.0015)) for v in camino]), 0.01)
    largo = sum((b - a).length for a, b in zip(pts, pts[1:]))
    r = (T.TEMA.get("linea_luz") or {}).get("radio", 0.007)
    if rx: return _curva(nombre, pts, col_, r, material_arcilla("gris_claro", alfa=0.25), 2)
    ob = _curva(nombre, pts, col_, r, material_pulso(f"CB pulso {nombre}", largo, T.TEMA.get("color_linea", "azul")), 2)
    ob.visible_shadow = False
    return ob

# ---------------------------------------------------------------- fichas y chispa
def fichas_flujo(tipo):
    """Bolas que ruedan por dentro del tubo (eje del camino): azul cobalto y blancas; las de vuelta, cian y blancas."""
    R = _tubo()["radio"] * 0.62
    viva = "cian" if tipo == "flujo_vuelta" else "cobalto"
    return Vector((0, 0, -_tubo()["radio"] + R + 0.004)), (lambda j: ("bola", viva if j % 3 != 2 else "blanco", round(R, 4)))

def ficha(clave):
    _, color, r = clave
    nombre = f"CB bola {color} {r:.4f}"
    me = bpy.data.meshes.get(nombre)
    if me: return me
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=14, radius=r)
    me = bpy.data.meshes.new(nombre); bm.to_mesh(me); bm.free()
    for pl in me.polygons: pl.use_smooth = True
    me.materials.append(material_arcilla(color, brillo=0.6 if color != "blanco" else 0.0))
    return me

def chispa_manguera(nombre, col_):
    """Chispa de la punta de un tubo que se dibuja: la bola de mallas.chispa con el material emisivo de BlenderKit.
    Devuelve (objeto, nodo Emission), que la animacion apaga."""
    import blenderkit_mat as BKM
    ob, emi = chispa(nombre, 0.02, col_, color=T.TEMA.get("chispa", "cian"), fuerza=12.0)
    m, emi_bk = BKM.emisivo(T.TEMA.get("chispa", "cian"), nombre, 12.0)
    if m is None: return ob, emi
    viejo = ob.data.materials[0]; ob.data.materials[0] = m; bpy.data.materials.remove(viejo); m.name = nombre
    return ob, emi_bk

# ---------------------------------------------------------------- paneles de datos de cristal
def tarjeta(nombre, tipo, centro, vista, ancho, col_):
    """Panel de datos flotante de cristal esmerilado, de cara a la camara: cabecera cobalto y, segun 'tipo', barras
    con degradado de azules y una curva ('grafica'), filas de datos ('mensaje') o un anillo de progreso ('estado')."""
    n = Vector((vista.x, vista.y, 0)).normalized(); r = (-vista).cross(Vector((0, 0, 1))).normalized(); up = Vector((0, 0, 1))
    w = ancho * 1.25; h = w * 0.68; e = w * 0.035
    bm = bmesh.new(); mats = []
    def mi(mat):
        if mat not in mats: mats.append(mat)
        return mats.index(mat)
    def caja(cx, cy, bw, bh, prof, dz, mat):
        res = bmesh.ops.create_cube(bm, size=1.0)
        for v in res["verts"]: v.co = centro + r * (cx + v.co.x * bw) + up * (cy + v.co.z * bh) + n * (dz + v.co.y * prof)
        for fc in {fc for v in res["verts"] for fc in v.link_faces}: fc.material_index = mi(mat)
    caja(0, 0, w, h, e, 0, "panel")
    caja(0, h * 0.4, w * 0.92, h * 0.07, e * 0.4, e * 0.7, "cobalto")                      # cabecera
    caja(-w * 0.3, h * 0.4, w * 0.18, h * 0.025, e * 0.3, e * 1.0, "blanco")
    z0 = -h * 0.36; alto_util = h * 0.62
    if tipo == "grafica":
        vals = (0.45, 0.7, 0.55, 0.9, 0.65, 1.0)
        for i, v in enumerate(vals):
            bh = alto_util * v * 0.8; col = ("cian", "azul", "cobalto")[min(2, i // 2)]
            caja(-w * 0.38 + i * w * 0.095, z0 + bh / 2, w * 0.06, bh, e * 0.5, e * 0.7, col)
        # curva de tendencia a la derecha (cilindros finos encadenados)
        pts = [(w * 0.2 + k * w * 0.045, z0 + alto_util * (0.25 + 0.5 * (0.5 + 0.5 * math.sin(k * 1.3)) * (k / 5))) for k in range(6)]
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            L_ = math.hypot(x1 - x0, y1 - y0); a = math.atan2(y1 - y0, x1 - x0)
            res = bmesh.ops.create_cube(bm, size=1.0)
            for v in res["verts"]:
                lx, ly = v.co.x * L_, v.co.z * h * 0.018
                v.co = centro + r * ((x0 + x1) / 2 + lx * math.cos(a) - ly * math.sin(a)) + up * ((y0 + y1) / 2 + lx * math.sin(a) + ly * math.cos(a)) + n * (e * 0.7 + v.co.y * e * 0.3)
            for fc in {fc for v in res["verts"] for fc in v.link_faces}: fc.material_index = mi("cobalto")
    elif tipo == "mensaje":
        for j, lw in enumerate((0.8, 0.6, 0.72, 0.45)):
            y = h * 0.2 - j * h * 0.17
            caja(-w * 0.36, y, h * 0.09, h * 0.09, e * 0.5, e * 0.7, "cobalto" if j == 0 else "cian")
            caja(-w * 0.36 + h * 0.09 + w * lw * 0.35, y, w * lw * 0.62, h * 0.045, e * 0.4, e * 0.7, "azul" if j == 0 else "hielo")
    else:
        cx, cy = -w * 0.18, -h * 0.05
        r_in, r_out = h * 0.19, h * 0.27
        z_a, z_b = e * 0.7 - e * 0.25, e * 0.7 + e * 0.25
        n_seg = 48
        for k in range(n_seg):                                  # anillo continuo (3/4 en cobalto, el resto hielo)
            a0 = math.pi / 2 - 2 * math.pi * k / n_seg
            a1 = math.pi / 2 - 2 * math.pi * (k + 1) / n_seg
            c0, s0 = math.cos(a0), math.sin(a0)
            c1, s1 = math.cos(a1), math.sin(a1)
            pts = [
                (cx + c0 * r_in, cy + s0 * r_in, z_a),
                (cx + c0 * r_out, cy + s0 * r_out, z_a),
                (cx + c1 * r_out, cy + s1 * r_out, z_a),
                (cx + c1 * r_in, cy + s1 * r_in, z_a),
                (cx + c0 * r_in, cy + s0 * r_in, z_b),
                (cx + c0 * r_out, cy + s0 * r_out, z_b),
                (cx + c1 * r_out, cy + s1 * r_out, z_b),
                (cx + c1 * r_in, cy + s1 * r_in, z_b),
            ]
            vs = [bm.verts.new(centro + r * x + up * y + n * z) for x, y, z in pts]
            idx = mi("cobalto" if k < 36 else "hielo")
            for quad in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (2, 3, 7, 6), (1, 2, 6, 5), (3, 0, 4, 7)):
                fc = bm.faces.new([vs[i] for i in quad])
                fc.material_index = idx
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        for j, lw in enumerate((0.3, 0.22)):
            caja(w * 0.22, h * 0.02 - j * h * 0.16, w * lw, h * 0.05, e * 0.4, e * 0.7, "azul" if j == 0 else "cian")
    me = bpy.data.meshes.new(nombre); bm.to_mesh(me); bm.free()
    for mat in mats:
        me.materials.append(material_arcilla(T.TEMA.get("panel", "hielo"), tipo="acrilico") if mat == "panel" else material_arcilla(mat, brillo=0.25 if mat != "blanco" else 0.0))
    ob = bpy.data.objects.new(nombre, me); col_.objects.link(ob)
    redondear(ob, min(0.005, e * 0.45), 2)
    ob["comic_tarjeta"] = 1
    ob.visible_shadow = False
    return ob

# ---------------------------------------------------------------- suelo, plataforma y entorno
def suelo(col_, centro, tam, caja=None):
    """Suelo blanco con rejilla fina, la plataforma (tambien con rejilla, mas tupida) y el entorno alrededor."""
    rj = T.TEMA.get("rejilla") or dict(paso=0.25, grosor=0.004, color="gris_claro")
    W = max(14.0, tam * 4); z = -TA.PLATAFORMA["alto"] if caja else 0.0
    bm = bmesh.new()
    bm.faces.new([bm.verts.new((centro.x + x, centro.y + y, z)) for x, y in ((-W, -W), (W, -W), (W, W), (-W, W))])
    me = bpy.data.meshes.new("Suelo"); bm.to_mesh(me); bm.free()
    color = (T.TEMA.get("habitacion") or {}).get("color", "suelo_estudio") if caja else "suelo_estudio"
    me.materials.append(material_arcilla(color, ao=(0.25, 0.5), rejilla=dict(rj, paso=rj["paso"] * 2), relieve=0.5))
    ob = bpy.data.objects.new("Suelo", me); col_.objects.link(ob)
    _CUARTO.clear()
    if caja:
        _CUARTO.update(caja=caja, z0=z)
        if T.TEMA.get("habitacion"): paredes(col_, centro, tam, caja, z)
        pl = TA.plataforma(col_, caja)
        pl.data.materials[0] = material_arcilla("plataforma", ao=(0.08, 0.55), rejilla=rj, relieve=0.4)
        if T.TEMA.get("entorno", True): entorno(col_, centro, tam, caja, z)
    return ob

def _caja_redonda(bm, c, dx, dy, dz):
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation(c) @ Matrix.Diagonal((dx, dy, dz, 1)))

def _objeto(nombre, bm, material, col_, bisel=None):
    me = bpy.data.meshes.new(nombre); bm.to_mesh(me); bm.free()
    for pl in me.polygons: pl.use_smooth = True
    me.materials.append(material)
    ob = bpy.data.objects.new(nombre, me); col_.objects.link(ob)
    if bisel: redondear(ob, bisel, 3)
    return ob

def entorno(col_, centro, tam, caja, z0, semilla=5):
    """Ciudad de maqueta alrededor de la plataforma (nunca encima): detras, edificios blancos altos; delante de la
    camara solo cosas bajas (personas, esferas, arboles pequenos), para no tapar el workflow."""
    rnd = random.Random(semilla)
    vista = T.dir_camara({}); cam = Vector((vista.x, vista.y, 0)).normalized()
    x0, y0, x1, y1 = caja; m_ = TA.PLATAFORMA["margen"] + 0.25
    x0, y0, x1, y1 = x0 - m_, y0 - m_, x1 + m_, y1 + m_
    puestos = []; k = max(1.0, tam / 3.0)
    def libre(p, rad):
        if x0 - rad < p.x < x1 + rad and y0 - rad < p.y < y1 + rad: return False
        if "pared_x" in _CUARTO:                  # dentro de la habitacion, sin tocar las paredes ni su media cana
            hb = T.TEMA["habitacion"]; holgura = rad + hb["media_cana"] * k + 0.1
            if _CUARTO["sx"] * (p.x - _CUARTO["pared_x"]) > -holgura or _CUARTO["sy"] * (p.y - _CUARTO["pared_y"]) > -holgura:
                return False
        return all((p - q).length > rad + rq for q, rq in puestos)
    def sitio(rad, delante_ok, dist=(0.2, 3.5)):
        for _ in range(60):
            a = rnd.uniform(0, 2 * math.pi); d = Vector((math.cos(a), math.sin(a), 0))
            # punto del borde de la caja en esa direccion + distancia
            sx = (x1 - centro.x) if d.x > 0 else (centro.x - x0); sy = (y1 - centro.y) if d.y > 0 else (centro.y - y0)
            t = min(sx / max(abs(d.x), 1e-6), sy / max(abs(d.y), 1e-6)) + rnd.uniform(*dist) + rad
            p = Vector((centro.x, centro.y, z0)) + d * t
            if not delante_ok and d.dot(cam) > -0.15: continue
            if libre(p, rad): puestos.append((p, rad)); return p
        return None
    k = max(1.0, tam / 3.0)
    blanco = material_arcilla("blanco"); cob = material_arcilla("cobalto")
    vidrio = material_arcilla(T.TEMA.get("arbol", "hielo"), tipo="acrilico")
    # edificios (detras)
    for i in range(int(9 * k)):
        dx, dy, dz = rnd.uniform(0.35, 0.9), rnd.uniform(0.35, 0.9), rnd.uniform(0.25, 1.0) * k ** 0.5
        p = sitio(max(dx, dy) * 0.7, False, (0.3, 4.0))
        if p is None: continue
        bm = bmesh.new(); _caja_redonda(bm, p + Vector((0, 0, dz / 2)), dx, dy, dz)
        if rnd.random() < 0.5:                 # cuerpo superior retranqueado
            _caja_redonda(bm, p + Vector((0, 0, dz + dz * 0.15)), dx * 0.6, dy * 0.6, dz * 0.3)
        _objeto(f"Entorno edificio {i}", bm, blanco, col_, 0.012)
    # depositos cobalto (botellas de la referencia 1), en grupos de 1-2; los de delante, bajos
    for i in range(int(7 * k)):
        delante = i % 2 == 0; rr = rnd.uniform(0.06, 0.1) * (0.8 if delante else 1.2)
        p = sitio(rr * 2.6, delante, (0.15, 2.0))
        if p is None: continue
        bm = bmesh.new()
        for j in range(1 if rnd.random() < 0.6 else 2):
            c = p + Vector((j * rr * 2.3, 0, 0)); hb = rr * rnd.uniform(2.2, 3.2)
            bmesh.ops.create_cone(bm, cap_ends=True, segments=28, radius1=rr, radius2=rr, depth=hb, matrix=Matrix.Translation(c + Vector((0, 0, hb / 2))))
            bmesh.ops.create_cone(bm, cap_ends=True, segments=28, radius1=rr, radius2=rr * 0.55, depth=rr * 0.5, matrix=Matrix.Translation(c + Vector((0, 0, hb + rr * 0.25))))
            bmesh.ops.create_cone(bm, cap_ends=True, segments=24, radius1=rr * 0.6, radius2=rr * 0.6, depth=rr * 0.35, matrix=Matrix.Translation(c + Vector((0, 0, hb + rr * 0.5 + rr * 0.17))))
        _objeto(f"Entorno deposito {i}", bm, cob, col_, 0.006)
    # esferas cobalto en grupos de 2-3 de tamanos distintos, cerca de los depositos (como en la referencia 1)
    for i in range(int(3 * k)):
        p = sitio(0.14, True, (0.1, 1.5))
        if p is None: continue
        bm = bmesh.new()
        for j in range(rnd.randint(2, 3)):
            rr = (0.065, 0.045, 0.03)[j]; a = rnd.uniform(0, 6.28) if j else 0.0; dd = 0.0 if j == 0 else 0.065 + rr + 0.01
            c = p + Vector((math.cos(a) * dd, math.sin(a) * dd, rr))
            bmesh.ops.create_uvsphere(bm, u_segments=28, v_segments=16, radius=rr, matrix=Matrix.Translation(c))
        _objeto(f"Entorno esferas {i}", bm, cob, col_)
    # arboles de cristal (copa de esferas esmeriladas sobre un tronco blanco fino)
    for i in range(int(8 * k)):
        delante = i % 3 != 0; ht = rnd.uniform(0.18, 0.3) * (0.7 if delante else 1.2)
        p = sitio(ht * 0.45, delante, (0.1, 2.5))
        if p is None: continue
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=0.006, radius2=0.004, depth=ht * 0.55, matrix=Matrix.Translation(p + Vector((0, 0, ht * 0.275))))
        tronco = _objeto(f"Entorno arbol tronco {i}", bm, blanco, col_)
        # copa: UNA malla cerrada y abollada (varias esferas solapadas se oscurecen: cada capa de cristal absorbe)
        bm = bmesh.new(); rc = ht * 0.3
        bmesh.ops.create_icosphere(bm, subdivisions=3, radius=rc, matrix=Matrix.Translation(p + Vector((0, 0, ht * 0.78))) @
                                   Matrix.Diagonal((1.0, 1.0, 1.25, 1)))
        fase = [rnd.uniform(0, 6.28) for _ in range(3)]
        for v in bm.verts:
            d = (v.co - (p + Vector((0, 0, ht * 0.78)))).normalized()
            v.co += d * rc * 0.12 * (math.sin(5 * d.x + fase[0]) + math.sin(5 * d.y + fase[1]) + math.sin(5 * d.z + fase[2])) / 3
        _objeto(f"Entorno arbol copa {i}", bm, vidrio, col_)
    # personas (capsula y cabeza) en corrillos de 2-4, mirando al centro del grupo (referencia 2), cerca de la plataforma
    for i in range(int(4 * k)):
        p = sitio(0.09, True, (0.05, 0.9))
        if p is None: continue
        bm = bmesh.new(); bm_b = bmesh.new(); n = rnd.randint(2, 4); a0 = rnd.uniform(0, 6.28)
        for j in range(n):
            a = a0 + 2 * math.pi * j / n; c = p + Vector((math.cos(a), math.sin(a), 0)) * 0.045; hb = rnd.uniform(0.075, 0.09)
            dst = bm if rnd.random() < 0.75 else bm_b
            bmesh.ops.create_cone(dst, cap_ends=True, segments=14, radius1=0.014, radius2=0.017, depth=hb, matrix=Matrix.Translation(c + Vector((0, 0, hb / 2))))
            bmesh.ops.create_uvsphere(dst, u_segments=14, v_segments=8, radius=0.013, matrix=Matrix.Translation(c + Vector((0, 0, hb + 0.016))))
        _objeto(f"Entorno personas {i}", bm, cob, col_)
        if bm_b.verts: _objeto(f"Entorno personas {i} b", bm_b, blanco, col_)
        else: bm_b.free()

# ---------------------------------------------------------------- habitacion: paredes y ventana con arbol
# Interior (referencia pin_1102044971367872971): dos paredes blancas en rincon detras de la maqueta, unidas al piso
# con media cana; el sol entra por una ventana del lado de la camara (no se ve: solo su sombra, con parteluz y
# travesano) y fuera hay arboles cuyas hojas se mecen. Ni la ventana ni las hojas dan sombra a menos de
# TEMA["margen_plantas"] del borde de la plataforma, y el sol solo da al piso y a las paredes (luces_estudio).
_CUARTO = {}

def paredes(col_, centro, tam, caja, z0):
    """Dos paredes en rincon, en los lados opuestos a la camara, a TEMA["habitacion"]["fondo"] de la plataforma: perfil
    con media cana (radio 'media_cana') barrido por una planta en L con la esquina redonda (radio 'esquina')."""
    hb = T.TEMA["habitacion"]; k = max(1.0, tam / 3.0)
    vista = T.dir_camara({}); sx = 1 if vista.x < 0 else -1; sy = 1 if vista.y < 0 else -1
    x0, y0, x1, y1 = caja; m_ = TA.PLATAFORMA["margen"] + hb["fondo"] * k
    xw = (x1 + m_) if sx > 0 else (x0 - m_); yw = (y1 + m_) if sy > 0 else (y0 - m_)
    _CUARTO.update(pared_x=xw, pared_y=yw, sx=sx, sy=sy)
    Rv, Rc, H, L = hb["media_cana"] * k, hb["esquina"] * k, hb["alto"] * k, hb["largo"] * k
    # planta: (punto, normal hacia dentro), de la punta de la pared A (y = yw) a la de la pared B (x = xw)
    planta = []
    for t in range(9):
        planta.append((Vector((xw - sx * (L - (L - Rc) * t / 8), yw, 0)), Vector((0, -sy, 0))))
    cc = Vector((xw - sx * Rc, yw - sy * Rc, 0))
    for i in range(1, 16):
        f = math.radians(90 * i / 16); q = cc + Vector((sx * math.sin(f), sy * math.cos(f), 0)) * Rc
        planta.append((q, (cc - q).normalized()))
    for t in range(9):
        planta.append((Vector((xw, yw - sy * (Rc + (L - Rc) * t / 8), 0)), Vector((-sx, 0, 0))))
    # perfil: (distancia hacia dentro, altura) del piso a lo alto, pasando por la media cana
    perfil = [(Rv - Rv * math.sin(math.radians(a)), Rv - Rv * math.cos(math.radians(a))) for a in range(0, 91, 6)]
    perfil += [(0.0, Rv + (H - Rv) * j / 6) for j in range(1, 7)]
    bm = bmesh.new(); filas = []
    for q, n in planta:
        filas.append([bm.verts.new(q + n * o + Vector((0, 0, z0 + 0.0005 + h))) for o, h in perfil])
    for a, b in zip(filas, filas[1:]):
        for j in range(len(perfil) - 1):
            bm.faces.new((a[j], b[j], b[j + 1], a[j + 1]))
    bm.normal_update(); bm.faces.ensure_lookup_table()
    q0, n0 = planta[len(planta) // 2]
    if bm.faces[len(bm.faces) // 2].normal.dot(n0) < 0: bmesh.ops.reverse_faces(bm, faces=list(bm.faces))
    me = bpy.data.meshes.new("Paredes"); bm.to_mesh(me); bm.free()
    for pl in me.polygons: pl.use_smooth = True
    me.materials.append(material_arcilla(hb.get("color", "suelo_estudio"), ao=(0.3, 0.6), relieve=0.3))
    ob = bpy.data.objects.new("Paredes", me); col_.objects.link(ob)
    return ob

def _rect_plataforma():
    x0, y0, x1, y1 = _CUARTO["caja"]; m_ = TA.PLATAFORMA["margen"]
    return x0 - m_, y0 - m_, x1 + m_, y1 + m_

def _dist_plataforma(p):
    """Distancia en planta de p al rectangulo de la plataforma (0 si esta encima)."""
    x0, y0, x1, y1 = _rect_plataforma()
    return math.hypot(max(x0 - p.x, 0, p.x - x1), max(y0 - p.y, 0, p.y - y1))

def sombras_ventana(centro, tam, col_, hacia, semilla=11):
    """Ventana (marco con parteluz y travesano, solo sombra) en un plano vertical perpendicular al sol, mas alla de la
    maqueta del lado de la camara, y fuera, copas de arbol que se mecen. Todo se calcula en 'coordenadas de piso': el
    rayo de sol que llega a un punto P del piso cruza el plano de la ventana a la altura z0 + d(P)*tan(e), con d(P)
    la distancia horizontal de P al plano. Asi la mancha de sol, el parteluz y el travesano caen donde se decide, y
    ninguna sombra se acerca a la plataforma a menos de 'margen_plantas'. Devuelve los objetos (las luces de estudio
    los ignoran)."""
    v = T.TEMA["ventana"]; k = max(1.0, tam / 3.0); marg = T.TEMA.get("margen_plantas", 0.5)
    rnd = random.Random(semilla); z0 = _CUARTO.get("z0", 0.0)
    hz = Vector((hacia.x, hacia.y, 0)).normalized(); e = math.asin(hacia.z); te = math.tan(e)
    uv = Vector((-hz.y, hz.x, 0)); c = Vector((centro.x, centro.y, 0))
    x0, y0, x1, y1 = _rect_plataforma()
    prot = [Vector((x, y, 0)) for x in (x0 - marg, x1 + marg) for y in (y0 - marg, y1 + marg)]
    Dv = max((q - c).dot(hz) for q in prot) + v["distancia"] * k          # plano de la ventana
    d_ = lambda q: Dv - (q - c).dot(hz); u_ = lambda q: (q - c).dot(uv)
    dmin, dmax = min(map(d_, prot)), max(map(d_, prot)); umin, umax = min(map(u_, prot)), max(map(u_, prot))
    esquina = Vector((_CUARTO.get("pared_x", c.x + 3), _CUARTO.get("pared_y", c.y + 3), 0))
    d_near = dmin - v["antes"] * k                                       # borde de la mancha del lado de la ventana
    d_far = max(dmax + 1.0, d_(esquina)) + v["subida"] * k / te          # la luz sube 'subida' m por el rincon
    d_tr = dmax + v["travesano"] * k                                     # travesano: detras de la maqueta
    lado, pl_ = v["lado"] * k, v["parteluz"] * k
    hojas_u = [(umin - lado, umax + lado), (umax + lado + pl_, umax + lado + pl_ + v["hoja2"] * k)]
    if v.get("hoja2_izquierda"):
        hojas_u[1] = (umin - lado - pl_ - v["hoja2"] * k, umin - lado - pl_)
    zz = lambda d: z0 + d * te
    tramos_z = [(zz(d_near), zz(d_tr)), (zz(d_tr + v["grosor_travesano"] * k), zz(d_far))]
    # marco: rejilla de rectangulos en el plano (u, z) menos los huecos
    M = v["margen"] * k
    bordes_u = [b for h in hojas_u for b in h]
    us = sorted({min(bordes_u) - M, max(bordes_u) + M, *bordes_u})
    zs = sorted({z0 - 0.05, zz(d_far) + M, *[b for t in tramos_z for b in t]})
    def hueco(u, z): return any(a < u < b for a, b in hojas_u) and any(a < z < b for a, b in tramos_z)
    bm = bmesh.new(); base = c + hz * Dv
    for ua, ub in zip(us, us[1:]):
        for za, zb in zip(zs, zs[1:]):
            if hueco((ua + ub) / 2, (za + zb) / 2): continue
            bm.faces.new([bm.verts.new(base + uv * u + Vector((0, 0, z))) for u, z in ((ua, za), (ub, za), (ub, zb), (ua, zb))])
    me = bpy.data.meshes.new("Ventana sombra"); bm.to_mesh(me); bm.free(); me.materials.append(TA.material_hoja())
    ven = bpy.data.objects.new("Ventana sombra", me); col_.objects.link(ven)
    ven.visible_camera = ven.visible_diffuse = ven.visible_glossy = ven.visible_transmission = False
    obs = [ven]
    # arboles de fuera: copas cuya sombra cae dentro de la mancha de sol (piso o paredes), lejos de la plataforma
    m = TA.material_hoja(); u_lo = min(h[0] for h in hojas_u); u_hi = max(h[1] for h in hojas_u)
    puestas = 0
    en_paredes = "pared_x" in _CUARTO
    def en_mancha(q):
        return d_near < d_(q) < d_far and any(a < u_(q) < b for a, b in hojas_u)
    def mas_alla_de_las_paredes(q):
        return _CUARTO["sx"] * (q.x - _CUARTO["pared_x"]) > 0 or _CUARTO["sy"] * (q.y - _CUARTO["pared_y"]) > 0
    x0p, y0p, x1p, y1p = _rect_plataforma(); cx, cy = (x0p + x1p) / 2, (y0p + y1p) / 2
    for intento in range(v["copas"] * 40):
        if puestas >= v["copas"]: break
        cr = k * rnd.uniform(*v["copa"])
        if puestas % 2 == 0 or not en_paredes:    # anillo alrededor de la plataforma (piso), fuera de la zona protegida
            a = rnd.uniform(0, 2 * math.pi); r_ = marg + cr + rnd.uniform(0, v.get("anillo", 2.5) * k)
            P = Vector((cx + math.cos(a) * (r_ + (x1p - x0p) / 2), cy + math.sin(a) * (r_ + (y1p - y0p) / 2), 0))
        else:                                     # su sombra cae en las paredes: punto de piso al otro lado
            P = c + hz * (Dv - rnd.uniform(d_near, d_far)) + uv * rnd.uniform(u_lo, u_hi)
            if not mas_alla_de_las_paredes(P): continue
        if not en_mancha(P) or _dist_plataforma(P) < marg + cr: continue
        puestas += 1; extra = k * rnd.uniform(*v.get("fuera", (0.2, 1.2))); nf = rnd.randint(5, 8); a_f = rnd.uniform(0, 6.28)
        for i in range(nf):
            r_ = cr * 0.35 * math.sqrt(rnd.random()); a = rnd.uniform(0, 6.28)
            Po = P + Vector((math.cos(a), math.sin(a), 0)) * r_; largo = cr * rnd.uniform(0.5, 1.0)
            if _dist_plataforma(Po) < marg + largo * 1.5: continue
            ob = TA.rama_hojas(rnd, largo, k, m, f"Sombra arbol {puestas}.{i + 1}", col_)
            alcance = max(v_.co.length for v_ in ob.data.vertices)    # la hoja de la punta pasa de 'largo'
            if _dist_plataforma(Po) < marg + alcance * 1.08 + 0.03:     # la rama entera, con su vaiven
                me_ = ob.data; bpy.data.objects.remove(ob); bpy.data.meshes.remove(me_); continue
            ob.location = Po + Vector((0, 0, z0)) + hacia * (d_(Po) / math.cos(e) + extra)
            TA.mecer(ob, rnd, a_f + 2 * math.pi * (i + rnd.uniform(-0.3, 0.3)) / nf)
            obs.append(ob)
    return obs

def luces(centro, tam, col_):
    """Luces del diorama (tema_arcilla); con TEMA["ventana"], el sol entra por la ventana del lado de la camara
    ('azimut': grados hacia la izquierda del cuadro) y da al piso y a las paredes."""
    v = T.TEMA.get("ventana")
    if not v: return TA.luces_estudio(centro, tam, col_)
    vista = T.dir_camara({}); cam = Vector((vista.x, vista.y, 0)).normalized()
    dere = (-vista).cross(Vector((0, 0, 1))); dere = Vector((dere.x, dere.y, 0)).normalized()
    a = math.radians(v.get("azimut", 35))
    return TA.luces_estudio(centro, tam, col_, sol_dir=cam * math.cos(a) - dere * math.sin(a), sombras=sombras_ventana)

# ---------------------------------------------------------------- render
def render(sc, params):
    """El render del diorama (tema_arcilla) con el fondo y la luz ambiente del HDRI de BlenderKit."""
    import blenderkit_mat as BKM
    TA.render(sc, params)
    BKM.mundo_hdri(sc)
