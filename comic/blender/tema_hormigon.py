# Tema HORMIGON del estilo tecnico (TEMA["piezas"] = "hormigon"; referencias en comic/referencias/tema_nuevo_20261224/, los
# cuatro pines que paso el usuario el 2026-12-24): estudio de hormigon gris claro con luz de ventana suave, LOSAS GRAFITO
# QUE FLOTAN sobre el piso, ventanas de interfaz oscuras y de cristal, y CINTAS NARANJAS planas con punta de flecha y
# galones blancos que avanzan. Deriva de arcilla (todo malla, Cycles) y cambia:
#   - no hay plataforma: el piso baja TEMA["flota"] m, asi todo flota sin mover ninguna pieza y echa su sombra debajo;
#   - mangueras con flujo: cinta naranja; sin flujo: cinta de cristal. Las que van en diagonal hacen una ese suave;
#   - luz: una principal grande detras a la derecha, relleno tenue y manchas de sol de ventana solo en el piso y los bloques;
#   - escenografia de bloques y un muro curvo de hormigon detras; delante solo hay cosas bajas, que no tapan.
# Medido en las referencias: media 0,51-0,61, desviacion 0,13-0,19 y nada por encima de 0,92 (el revisor lo comprueba).
import glob, math, os, random
import bpy, bmesh
from mathutils import Vector, Matrix
import comic_parametros as CP
import tecnico as T
import superficies as SF
from tema_arcilla import *
from tema_arcilla import _lineal, _remuestrear, _perfil, _redondear_perfil
import tema_arcilla as TA
import componentes as CO

def _cinta(): return T.TEMA["cinta"]
def _flota(): return T.TEMA.get("flota", 0.15)

# ---------------------------------------------------------------- piezas
def pieza(p, col_, params, rx=False, col_neon=None):
    nombre = p["id"] + ("_rx" if rx else "")
    if p["forma"] == "manguera": return cinta_plana(nombre, p, col_neon or col_, rx)
    if p["forma"] == "peana" and not rx: return losa(p, nombre, col_)
    return TA.pieza(p, col_, params, rx=rx, col_neon=col_neon)

def losa(p, nombre, col_):
    """Losa flotante de grafito: canto fino redondeado, un rebaje perimetral y el reves mas estrecho (parece mas ligera)."""
    q = CO.Maqueta(); W, D, H = p["ancho"], p["fondo"], p["alto"]; g = min(H, 0.022); rc = min(0.045, min(W, D) * 0.16)
    q.placa(CO.arriba(0, 0, H - g), 0, 0, W, D, g, "losa", 0.004, rc=rc)
    q.placa(CO.arriba(0, 0, H - g - 0.007), 0, 0, W * 0.86, D * 0.86, 0.008, "oscuro", 0.0, rc=rc * 0.8)
    q.trazo(CO.arriba(0, 0, H), CO._rect_red(0, 0, W - 0.022, D - 0.022, rc * 0.8), 0.0016, "filo_losa", 0.0005, 0.0, cerrado=True)
    return q.objeto(nombre, T.TEMA["acento"], T.matriz_pieza(p), col_)

# ---------------------------------------------------------------- cintas
def camino_ese(a, b, n=18):
    """Tramo en diagonal: una ese que sale y llega perpendicular a las losas (la cinta no corta en angulo)."""
    a, b = Vector(a), Vector(b); d = b - a
    if min(abs(d.x), abs(d.y)) < 0.02: return [a, b]
    eje = Vector((math.copysign(1, d.x), 0, 0)) if abs(d.x) > abs(d.y) else Vector((0, math.copysign(1, d.y), 0))
    t = eje * max(abs(d.x), abs(d.y)) * 0.55
    return [a * (1 - u) ** 3 + (a + t) * 3 * u * (1 - u) ** 2 + (b - t) * 3 * u * u * (1 - u) + b * u ** 3 for u in [i / n for i in range(n + 1)]]

def esquinas_redondas(pts, r=0.13, n=8):
    """Polilinea con las esquinas en curva de radio r (menos si el tramo es corto)."""
    out = [pts[0]]
    for i in range(1, len(pts) - 1):
        u, v = pts[i - 1] - pts[i], pts[i + 1] - pts[i]; q = min(r, u.length * 0.49, v.length * 0.49)
        if q < 1e-4 or abs(u.normalized().dot(v.normalized())) > 0.999: out.append(pts[i]); continue
        a, b = pts[i] + u.normalized() * q, pts[i] + v.normalized() * q
        out += [a * (1 - t) ** 2 + pts[i] * 2 * t * (1 - t) + b * t * t for t in [k / n for k in range(n + 1)]]
    return out + [pts[-1]]

def rutas(piezas):
    """Prepara las mangueras (b_tecnico.etapa_objetos): entran 'monta' m sobre la losa mas cercana por su canto, a la altura de
    la cinta, en ese o con las esquinas redondas, y con un ancho que no pisa a sus vecinas."""
    ci = _cinta(); mangs = [p for p in piezas if p["forma"] == "manguera"]; losas = [p for p in piezas if p["forma"] == "peana"]; out = {}
    def dentro(v):
        """Punto sobre la losa mas cercana, metido 'monta' m desde el canto por el que llega la cinta."""
        mejor = None
        for q in losas:
            mx, my = q["ancho"] / 2, q["fondo"] / 2; m = min(ci["monta"], mx * 0.6, my * 0.6); dx, dy = v.x - q["x"], v.y - q["y"]
            d = Vector((max(0, abs(dx) - mx), max(0, abs(dy) - my), 0)).length
            if mejor is None or d < mejor[0]:
                por_x = abs(dx) - mx > abs(dy) - my
                w = Vector((q["x"] + math.copysign(mx - m, dx) if por_x else q["x"] + max(-mx + 0.03, min(mx - 0.03, dx)),
                            q["y"] + math.copysign(my - m, dy) if not por_x else q["y"] + max(-my + 0.03, min(my - 0.03, dy)), ci["z"])); mejor = (d, w)
        return mejor[1] if mejor and mejor[0] < 0.12 else None
    for p in mangs:
        puntas = [Vector(q["camino"][k][:2]) for q in mangs if q is not p for k in (0, -1)]
        cerca = min([(Vector(p["camino"][k][:2]) - v).length for v in puntas for k in (0, -1)] or [1.0])
        c = [Vector((v[0], v[1], ci["z"])) for v in p["camino"]]
        medio = camino_ese(c[0], c[1]) if len(c) == 2 else c
        a, b = dentro(c[0]), dentro(c[-1]); medio = ([a] if a else []) + list(medio) + ([b] if b else [])
        medio = [v for i, v in enumerate(medio) if i == 0 or (v - medio[i - 1]).length > 1e-4]
        out[p["id"]] = dict(p, camino=[list(v) for v in esquinas_redondas(medio)], _ancho=max(0.026, min(ci["ancho"], cerca * 0.66)))
    return [out.get(p["id"], p) for p in piezas]

def _mat_cinta(nombre, largo, ancho, perim, alto, paso=0.24, velocidad=0.16):
    """Plastico naranja satinado con galones blancos que avanzan hacia el destino (UV: U a lo largo, V alrededor del perfil)."""
    base = SF.material("plastico", T.TEMA["acento"], rugosidad=0.36); m = base.copy(); m.name = nombre
    nt = m.node_tree; N, L = nt.nodes, nt.links; b = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    M = lambda op, a, b_=None, c=None: SF._mate(N, L, op, a, b_, c)
    uv = N.new("ShaderNodeUVMap"); sep = N.new("ShaderNodeSeparateXYZ"); L.new(uv.outputs["UV"], sep.inputs[0])
    s = M('MULTIPLY', sep.outputs["X"], largo); lado = M('ABSOLUTE', M('SUBTRACT', M('MULTIPLY', sep.outputs["Y"], perim), 1.5 * ancho + alto))
    reloj = N.new("ShaderNodeValue"); d = reloj.outputs[0].driver_add("default_value").driver; d.type = 'SCRIPTED'; d.expression = f"frame*{velocidad / 24.0:.6f}"
    x = M('SUBTRACT', M('ADD', s, lado), reloj.outputs[0])
    fr = M('MULTIPLY', M('FRACT', M('DIVIDE', x, paso)), paso); g = ancho * 0.11
    dos = M('MAXIMUM', M('COMPARE', fr, ancho * 0.5, g), M('COMPARE', fr, ancho * 0.92, g))
    en = M('MULTIPLY', dos, M('LESS_THAN', lado, ancho * 0.27))
    mix = N.new("ShaderNodeMix"); mix.data_type = 'RGBA'; L.new(en, mix.inputs["Factor"])
    mix.inputs["A"].default_value = (*_lineal(T.TEMA["acento"]), 1); mix.inputs["B"].default_value = (*_lineal("blanco"), 1)
    for l in list(b.inputs["Base Color"].links): L.remove(l)
    L.new(mix.outputs["Result"], b.inputs["Base Color"]); return m

def cinta_plana(nombre, p, col_, rx=False):
    """Cinta plana que se posa sobre el canto de las losas de sus extremos. Con flujo, naranja y con punta de flecha."""
    ci = _cinta(); A, h = p.get("_ancho", ci["ancho"]), ci["alto"]; con = p.get("_flujo") and not rx; punta = A * 1.45 if con else 0.0
    pts = _remuestrear([Vector(v) for v in p["camino"]], 0.01); fin = pts[-1].copy()
    while len(pts) > 6 and (pts[-1] - fin).length < punta: pts.pop()          # la punta de flecha ocupa el final del recorrido
    largo = sum((b - a).length for a, b in zip(pts, pts[1:]))
    cols = bpy.context.scene.collection.children; cp = bpy.data.collections.get("Perfiles") or bpy.data.collections.new("Perfiles")
    if cp.name not in [c.name for c in cols]: cols.link(cp)
    # perfil con puntos a distancias iguales (la V de la curva avanza por punto) desde la esquina de abajo a la izquierda
    esq = [Vector((-A / 2, -h / 2)), Vector((A / 2, -h / 2)), Vector((A / 2, h / 2)), Vector((-A / 2, h / 2)), Vector((-A / 2, -h / 2))]
    per = 2 * (A + h); paso = per / 72; pf = [(v.x, v.y) for v in _remuestrear([v.to_3d() for v in esq], paso)][:72]
    perfil = _perfil(f"Perfil cinta {A:.3f}", pf, cp)
    if rx: mat = material_arcilla("gris_claro", alfa=0.25)
    elif con: mat = _mat_cinta(f"HO cinta {nombre}", largo, A, per, h)
    else: mat = SF.material("cristal", "blanco")
    cu = bpy.data.curves.new(nombre, 'CURVE'); cu.dimensions = '3D'; cu.bevel_mode = 'OBJECT'; cu.bevel_object = perfil
    cu.twist_mode = 'Z_UP'; cu.use_fill_caps = True; cu.bevel_factor_mapping_end = 'SPLINE'
    sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
    for i, v in enumerate(pts): sp.points[i].co = (*v, 1)
    cu.materials.append(mat); ob = bpy.data.objects.new(nombre, cu); col_.objects.link(ob)
    if con:                                                          # punta de flecha: aparece cuando la cinta ha llegado
        t = ((fin - pts[-1]) if (fin - pts[-1]).length > 1e-4 else (pts[-1] - pts[-2])).normalized(); q = CO.Maqueta(); pl = CO.Plano(pts[-1] - Vector((0, 0, h / 2)), t, Vector((0, 0, 1)).cross(t))
        q.prisma(pl, _redondear_perfil([(-0.001, -A * 0.98), (punta, 0), (-0.001, A * 0.98)], A * 0.09), h * 1.12, "acento", 0.0012)
        hijo(q.objeto(nombre + "_punta", T.TEMA["acento"], Matrix(), col_), ob)
    return ob

def fichas_flujo(tipo):
    """Paquetes que viajan sobre la cinta: grafito con la tapa clara los de ida; blancos con la tapa azul los de vuelta."""
    ci = _cinta(); vuelta = tipo == "flujo_vuelta"
    return Vector((0, 0, ci["alto"] / 2 + 0.0008)), (lambda j: ("paquete", "vuelta" if vuelta else ("ida", "ida_b", "ida")[j % 3], 0.046))

def ficha(clave):
    _, tipo, s = clave; nombre = f"HO ficha {tipo} {s:.3f}"; me = bpy.data.meshes.get(nombre)
    if me: return me
    q = CO.Maqueta(); osc = tipo != "vuelta"; q.caja((0, 0, 0), (s, s, s * 0.80), "losa" if osc else "cuerpo", s * 0.13, 4)
    t = CO.arriba(0, 0, s * 0.80); q.placa(t, 0, 0, s * 0.62, s * 0.62, 0.0010, {"ida": "cuerpo", "ida_b": "acento", "vuelta": "luz2"}[tipo], 0.0)
    q.placa(CO.frente(0, -s / 2, s * 0.42), -s * 0.14, 0, s * 0.40, s * 0.09, 0.0008, "luz_blanca" if osc else "oscuro", 0.0)
    ob = q.objeto(nombre, T.TEMA["acento"], Matrix(), bpy.context.scene.collection); me = ob.data; bpy.data.objects.remove(ob); me.name = nombre
    return me

def chispa_manguera(nombre, col_): return chispa(nombre, 0.012, col_, color="blanco", fuerza=6.0)
def rotulo(nombre, texto, pos, altura, col_, color="gris", rot_z=0.0): return TA.rotulo(nombre, texto, pos, altura * 0.62, col_, "gris_claro", rot_z)

def tarjeta(nombre, tipo, centro, vista, ancho, col_):
    """Tarjeta de cristal que flota junto al componente, de frente como las ventanas: grafica, lista o estado."""
    q = CO.Maqueta(); w = ancho * 0.92; h = w * 0.72
    CO.ventana(q, CO.frente(0, 0, 0), w, h, {"grafica": "barras", "mensaje": "lista", "estado": "ok"}[tipo], claro=True, lateral=False)
    ob = q.objeto(nombre, T.TEMA["acento"], Matrix.Translation(centro), col_); ob["comic_tarjeta"] = 1; ob.visible_shadow = False
    # el origen en el centro: la animacion la sube y la baja sobre su propia posicion
    ob.data.transform(Matrix.Translation(-centro)); ob.location = centro; bpy.context.view_layer.update(); return ob

# ---------------------------------------------------------------- escenografia
def hormigon_foto(N, L, b, color, claro):
    """Hormigon fotografiado (TEMA['hormigon_pbr'], ambientCG, CC0): color llevado al tono de la paleta, rugosidad y MAPA DE NORMALES,
    con proyeccion en caja en metros. False si no esta descargado."""
    tx = T.TEMA.get("hormigon_pbr") or {}; d = os.path.join(CP.DESCARGAS, "ambientcg", tx.get("id", "-")); ruta = lambda k: next(iter(glob.glob(os.path.join(d, f"*_{k}.jpg"))), None)
    if not all(ruta(k) for k in ("Color", "Roughness", "NormalGL")): return False
    M = lambda op, a, b_=None, c=None: SF._mate(N, L, op, a, b_, c)
    foto = bpy.data.images.load(ruta("Color"), check_existing=True); e = 1.0 / tx.get("metros", 2.4); prop = foto.size[0] / max(1, foto.size[1])      # metros: ancho de la foto; el alto, en su proporcion (2:1)
    tc = N.new("ShaderNodeTexCoord"); gi = N.new("ShaderNodeMapping"); gi.inputs["Rotation"].default_value = (0, 0, 0.35); L.new(tc.outputs["Object"], gi.inputs["Vector"])      # primero girar y despues escalar: al reves se deforma
    mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (e, e * prop, e * prop); L.new(gi.outputs[0], mp.inputs["Vector"])
    def im(k):
        n = N.new("ShaderNodeTexImage"); n.image = bpy.data.images.load(ruta(k), check_existing=True); n.projection = 'BOX'; n.projection_blend = 0.2
        if k != "Color": n.image.colorspace_settings.name = 'Non-Color'
        L.new(mp.outputs[0], n.inputs["Vector"]); return n.outputs["Color"]
    # luminancia de la foto alrededor de su media (tx['media']): manchas y poros sobre el gris del tema, con nubes grandes para que no se vea la repeticion
    bw = N.new("ShaderNodeRGBToBW"); L.new(im("Color"), bw.inputs[0]); nubes = SF._ruido(N, L, 0.9, 5.0)
    v = M('MULTIPLY', M('MULTIPLY_ADD', M('DIVIDE', bw.outputs[0], tx.get("media", 0.55)), tx.get("contraste", 0.55), 1 - tx.get("contraste", 0.55)), M('MULTIPLY_ADD', nubes, 0.30, 0.95 * claro))
    mul = N.new("ShaderNodeVectorMath"); mul.operation = 'SCALE'; mul.inputs[0].default_value = _lineal(color); L.new(v, mul.inputs["Scale"]); L.new(mul.outputs[0], b.inputs["Base Color"])
    L.new(M('MULTIPLY_ADD', im("Roughness"), 0.55, 0.22), b.inputs["Roughness"]); b.inputs["Specular IOR Level"].default_value = 0.4
    L.new(SF.mapa_normal(N, L, im("NormalGL"), tx.get("normal", 0.8)), b.inputs["Normal"]); return True

def material_hormigon(nombre, color, claro=1.0):
    """Hormigon pulido: nubes grandes de tono, grano fino, poros sueltos y un brillo muy tendido (rugosidad variable)."""
    m = bpy.data.materials.get(nombre)
    if m: return m
    m = bpy.data.materials.new(nombre); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; N.clear()
    out = N.new("ShaderNodeOutputMaterial"); b = N.new("ShaderNodeBsdfPrincipled"); L.new(b.outputs[0], out.inputs["Surface"])
    if hormigon_foto(N, L, b, color, claro): return m
    M = lambda op, a, b_=None, c=None: SF._mate(N, L, op, a, b_, c)
    nubes, grano = SF._ruido(N, L, 1.1, 6.0), SF._ruido(N, L, 55.0, 3.0)
    tc = N.new("ShaderNodeTexCoord"); vo = N.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = 9.0; L.new(tc.outputs["Object"], vo.inputs["Vector"])
    poro = M('LESS_THAN', vo.outputs["Distance"], 0.022)
    v = M('ADD', M('MULTIPLY_ADD', nubes, 0.34, 0.83), M('MULTIPLY_ADD', grano, 0.08, -0.04)); v = M('MULTIPLY', v, M('MULTIPLY_ADD', poro, -0.30, claro))
    mul = N.new("ShaderNodeVectorMath"); mul.operation = 'SCALE'; mul.inputs[0].default_value = _lineal(color); L.new(v, mul.inputs["Scale"])
    L.new(mul.outputs[0], b.inputs["Base Color"]); L.new(M('MULTIPLY_ADD', nubes, 0.30, 0.36), b.inputs["Roughness"]); b.inputs["Specular IOR Level"].default_value = 0.35
    bu = N.new("ShaderNodeBump"); bu.inputs["Distance"].default_value = 0.002; bu.inputs["Strength"].default_value = 0.18
    L.new(M('SUBTRACT', grano, poro), bu.inputs["Height"]); L.new(bu.outputs[0], b.inputs["Normal"]); return m

def suelo(col_, centro, tam, caja=None):
    """Piso de hormigon por debajo de la maqueta (que asi flota) y, alrededor, bloques, un muro curvo y juntas grabadas."""
    z0 = -_flota(); k = max(1.0, tam / 3.0); W = max(16.0, tam * 5); piso_m = material_hormigon("HO piso", "suelo_estudio"); muro_m = material_hormigon("HO muro", "suelo_estudio", 1.04)
    bm = bmesh.new(); bm.faces.new([bm.verts.new((centro.x + x, centro.y + y, z0)) for x, y in ((-W, -W), (W, -W), (W, W), (-W, W))])
    me = bpy.data.meshes.new("Suelo"); bm.to_mesh(me); bm.free(); me.materials.append(piso_m); piso = bpy.data.objects.new("Suelo", me); col_.objects.link(piso)
    if not caja: return piso
    vista = T.dir_camara({}); cam = Vector((vista.x, vista.y, 0)).normalized(); dere = (-vista).cross(Vector((0, 0, 1))); dere = Vector((dere.x, dere.y, 0)).normalized()
    x0, y0, x1, y1 = caja; esq = [Vector((x, y, 0)) for x in (x0, x1) for y in (y0, y1)]; c = Vector(((x0 + x1) / 2, (y0 + y1) / 2, 0))
    atras, delante = max((e - c).dot(-cam) for e in esq), max((e - c).dot(cam) for e in esq); lado = max(abs((e - c).dot(dere)) for e in esq)
    def en(d, f, z=0.0): return c + dere * d + (-cam) * f + Vector((0, 0, z0 + z))            # d: a la derecha del cuadro; f: hacia el fondo
    giro = math.atan2(dere.y, dere.x)
    def bloque(nom, d, f, w, p_, h, rc=0.12, bisel=0.02, dg=0.0):
        q = CO.Maqueta(); q.placa(CO.arriba(0, 0, 0), 0, 0, w, p_, h, "cuerpo", bisel, rc=rc)
        ob = q.objeto(nom, "blanco", Matrix.Translation(en(d, f)) @ Matrix.Rotation(giro + math.radians(dg), 4, 'Z'), col_); ob.data.materials.clear(); ob.data.materials.append(muro_m)
        ob["escenografia"] = 1; return ob
    # detras: grada baja, bloque alto y muro curvo; a los lados, un bloque; delante, solo losetas a ras de piso
    bloque("Bloque grada", -lado * 0.9, atras + 1.35 * k, 3.6 * k, 1.5 * k, 0.16 * k, 0.10 * k); bloque("Bloque alto", lado + 1.1 * k, atras + 1.9 * k, 2.4 * k, 1.8 * k, 0.55 * k, 0.16 * k)
    bloque("Bloque lado", -lado - 1.6 * k, -0.2 * k, 1.5 * k, 2.4 * k, 0.30 * k, 0.12 * k); bloque("Loseta delante", lado * 0.8 + 0.5 * k, -delante - 1.15 * k, 1.7 * k, 1.1 * k, 0.05, 0.16 * k, 0.012)
    bloque("Loseta delante 2", -lado * 0.7 - 0.3 * k, -delante - 1.9 * k, 2.2 * k, 1.0 * k, 0.03, 0.20 * k, 0.010)
    R = 5.2 * k; H = 3.2 * k; ce = en(-0.6 * k, atras + 3.1 * k - R); bm = bmesh.new(); filas = []; n = 64; rv = 0.55 * k
    perfil = [(rv - rv * math.sin(math.radians(a)), rv - rv * math.cos(math.radians(a))) for a in range(0, 91, 9)] + [(0.0, H * j / 4) for j in range(1, 5)]
    for i in range(n + 1):
        a = giro + math.radians(-20 + 220 * i / n); u = Vector((math.cos(a), math.sin(a), 0)); filas.append([bm.verts.new(ce + u * (R - o) + Vector((0, 0, h_ + 0.0004))) for o, h_ in perfil])
    for A, B in zip(filas, filas[1:]):
        for j in range(len(perfil) - 1): bm.faces.new((A[j], A[j + 1], B[j + 1], B[j]))
    me = bpy.data.meshes.new("Paredes"); bm.to_mesh(me); bm.free(); me.materials.append(muro_m); [setattr(f, "use_smooth", True) for f in me.polygons]
    col_.objects.link(bpy.data.objects.new("Paredes", me))
    q = CO.Maqueta(); t = CO.arriba(0, 0, 0)                                                   # juntas grabadas del piso y un arco
    for d in (-1.0, 0.0, 1.0): q.trazo(t, [(d * 2.1 * k + 0.4 * k, -7 * k), (d * 2.1 * k + 0.4 * k, 7 * k)], 0.007 * k, "oscuro", 0.0006)
    for f in (-1.3, 0.6): q.trazo(t, [(-7 * k, f * 1.9 * k), (7 * k, f * 1.9 * k)], 0.007 * k, "oscuro", 0.0006)
    ju = q.objeto("Juntas", "blanco", Matrix.Translation(en(0, 0)) @ Matrix.Rotation(giro, 4, 'Z'), col_); ju.data.materials.clear(); ju.data.materials.append(SF.material("plastico", "junta")); ju.visible_shadow = False
    return piso

# ---------------------------------------------------------------- luz
def luces(centro, tam, col_):
    """Principal grande detras a la derecha (la sombra de las losas cae en el piso hacia el espectador), relleno tenue desde la
    camara y sol de ventana en bandas, muy difuso, solo en el piso y la escenografia: la maqueta conserva su luz de estudio."""
    k = max(1.0, tam / 3.0); E = T.TEMA["estudio"]; vista = T.dir_camara({}); cam = Vector((vista.x, vista.y, 0)).normalized()
    dere = (-vista).cross(Vector((0, 0, 1))); dere = Vector((dere.x, dere.y, 0)).normalized(); z = Vector((0, 0, 1))
    def area(nombre, color, vatios, direccion, elev, dist, lado):
        d = bpy.data.lights.new(nombre, 'AREA'); d.color = color; d.energy = vatios * k * k; d.size = lado * k; ob = bpy.data.objects.new(nombre, d); col_.objects.link(ob)
        e = math.radians(elev); ob.location = centro + (direccion.normalized() * math.cos(e) + z * math.sin(e)) * dist * k
        ob.rotation_euler = (centro - ob.location).to_track_quat('-Z', 'Y').to_euler(); return ob
    area("Luz principal", (1.0, 0.965, 0.92), E["principal"], -cam + dere * 0.75, 56, 7.0, E.get("tam_principal", 2.0)); area("Relleno", (0.90, 0.95, 1.0), E["relleno"], cam - dere * 0.5, 34, 7.0, 6.0)
    area("Contra", (0.92, 0.96, 1.0), E["contra"], -cam - dere * 1.1, 26, 7.0, 1.6)
    v = T.TEMA.get("ventana_suave")
    if not v: return
    hz = (-cam * 0.55 - dere).normalized(); e = math.radians(v["elevacion"]); hacia = hz * math.cos(e) + z * math.sin(e)
    d = bpy.data.lights.new("Sol ventana", 'SUN'); d.color = (1.0, 0.97, 0.93); d.energy = v["fuerza"]; d.angle = math.radians(v["blandura"])
    sol = bpy.data.objects.new("Sol ventana", d); col_.objects.link(sol); sol.location = centro + hacia * 9 * k; sol.rotation_euler = (-hacia).to_track_quat('-Z', 'Y').to_euler()
    recibe = bpy.data.collections.new("Sol ventana: piso y muros")
    for o in col_.objects:
        if o.type == 'MESH' and (o.name in ("Suelo", "Paredes", "Juntas") or o.get("escenografia")): recibe.objects.link(o)
    for co in recibe.collection_objects: co.light_linking.link_state = 'INCLUDE'
    sol.light_linking.receiver_collection = recibe
    # plantilla horizontal a la altura Z: cada hueco cae en el piso donde se dibuja, desplazado por la direccion del sol
    Z = 4.2 * k; desp = hacia * (Z / hacia.z); ax = (dere * 0.86 - cam * 0.5).normalized(); ay = z.cross(ax); bm = bmesh.new(); L_ = 11 * k
    ys = [-L_] + [s * k for h in v["bandas"] for s in h] + [L_]; xs = [-L_] + [s * k for h in v["huecos"] for s in h] + [L_]
    for j, (ya, yb) in enumerate(zip(ys, ys[1:])):
        for i, (xa, xb) in enumerate(zip(xs, xs[1:])):
            if j % 2 and i % 2: continue                                # hueco: pasa el sol
            bm.faces.new([bm.verts.new(Vector((centro.x, centro.y, 0)) + ax * x + ay * y + desp) for x, y in ((xa, ya), (xb, ya), (xb, yb), (xa, yb))])
    me = bpy.data.meshes.new("Plantilla ventana"); bm.to_mesh(me); bm.free(); me.materials.append(TA.material_hoja()); g = bpy.data.objects.new("Plantilla ventana", me); col_.objects.link(g)
    g.visible_camera = g.visible_diffuse = g.visible_glossy = g.visible_transmission = False
    sin = bpy.data.collections.new("Estudio: sin plantilla"); sin.objects.link(g)
    for co in sin.collection_objects: co.light_linking.link_state = 'EXCLUDE'
    for o in col_.objects:
        if o.type == 'LIGHT' and o is not sol: o.light_linking.blocker_collection = sin

def render(sc, params): TA.render(sc, params)
