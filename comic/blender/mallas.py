# Piezas de MALLA del estilo tecnico (temas con TEMA["mallas"]): lo comun a todos los temas de mallas y el reparto
# por tema. Cada tema esta en su modulo (TEMA["piezas"] -> MODULOS):
#   tema_cyberpunk.py  'toon'     mallas toon con Line Art, EEVEE (escenes/Cyberpunk_fixed.blend)
#   tema_cristal.py    'cristal'  cristal con bordes de luz, Cycles
#   tema_arcilla.py    'arcilla'  diorama de arcilla blanca, todo malla, Cycles
#   tema_cobalto.py    'cobalto'  diorama blanco y azul cobalto con materiales de BlenderKit (deriva de arcilla)
#   tema_hormigon.py   'hormigon' estudio de hormigon con losas grafito flotantes y cintas naranjas (deriva de arcilla)
# Los temas 'diorama' (arcilla y cobalto) no usan Grease Pencil: PincelMalla dibuja los adornos como placas con relieve.
import math, os, random
import bpy
import bmesh
from mathutils import Vector, Matrix
import comic_parametros as CP
import tecnico as T

MODULOS = {"toon": "tema_cyberpunk", "cristal": "tema_cristal", "arcilla": "tema_arcilla", "cobalto": "tema_cobalto",
           "hormigon": "tema_hormigon"}
DIORAMAS = ("arcilla", "cobalto", "hormigon")

def estilo():
    """Valor de TEMA["piezas"]: 'toon' (cyberpunk), 'cristal', 'arcilla' o 'cobalto'."""
    return T.TEMA.get("piezas") or "toon"

def diorama():
    """Tema diorama (arcilla y los que derivan de el): todo malla, plastico PBR, Cycles, sin Grease Pencil."""
    return estilo() in DIORAMAS

def _tema():
    import importlib
    return importlib.import_module(MODULOS[estilo()])

def _del_tema(nombre):
    """Funcion propia del modulo del tema (None si no la tiene: los temas importan 'from mallas import *' y heredan
    tambien estas funciones de reparto, que no cuentan)."""
    f = getattr(_tema(), nombre, None)
    return None if f is None or f is globals().get(nombre) else f

# ---------------------------------------------------------------- reparto por tema
def pieza(p, col_, params, rx=False, col_neon=None):
    """Malla de una pieza del guion (o su version de rayos X, translucida), en el tema actual.
    col_neon: coleccion para lo que brilla (mangueras, aros de las peanas), fuera de la que contornea Line Art."""
    return _tema().pieza(p, col_, params, rx=rx, col_neon=col_neon or col_)

def suelo(col_, centro, tam, caja=None): return _tema().suelo(col_, centro, tam, caja)
def luces(centro, tam, col_):
    f = _del_tema("luces")
    return f(centro, tam, col_) if f else None          # el cristal es emisivo: sin luces
def render(sc, params): return _tema().render(sc, params)
# dioramas: rotulos, tarjetas flotantes y fichas del flujo
def rotulo(*a, **k): return _tema().rotulo(*a, **k)
def tarjeta(*a, **k): return _tema().tarjeta(*a, **k)
def ficha(clave): return _tema().ficha(clave)
def fichas_flujo(tipo): return _tema().fichas_flujo(tipo)
def chispa_manguera(nombre, col_): return _tema().chispa_manguera(nombre, col_)

# ---------------------------------------------------------------- materiales comunes
def _lineal(nombre):
    c = T.colt(nombre)
    return (c[0], c[1], c[2])

def material_neon(color, fuerza=8.0):
    """Neon: emision pura (los tubos, los bordes de las peanas, los LEDs)."""
    nombre = f"CP neon {color} {fuerza:g}"
    m = bpy.data.materials.get(nombre)
    if m: return m
    m = bpy.data.materials.new(nombre); m.use_nodes = True
    N = m.node_tree.nodes
    for n in list(N): N.remove(n)
    out = N.new("ShaderNodeOutputMaterial"); emi = N.new("ShaderNodeEmission")
    emi.inputs["Color"].default_value = (*_lineal(color), 1); emi.inputs["Strength"].default_value = fuerza
    m.node_tree.links.new(emi.outputs[0], out.inputs["Surface"])
    return m

def material_suelo(color="#0B0F1A", fuerza=1.0):
    """Suelo: emision plana oscura. Con el toon, la caida de la luz roja pintaba bandas enormes sobre el suelo."""
    m = bpy.data.materials.get(f"CP suelo {color}")
    if m: return m
    m = bpy.data.materials.new(f"CP suelo {color}"); m.use_nodes = True
    N = m.node_tree.nodes
    for n in list(N): N.remove(n)
    out = N.new("ShaderNodeOutputMaterial"); emi = N.new("ShaderNodeEmission")
    emi.inputs["Color"].default_value = CP.color_lineal(color); emi.inputs["Strength"].default_value = fuerza
    m.node_tree.links.new(emi.outputs[0], out.inputs["Surface"])
    return m

def material_resalte():
    """Casco invertido lima del resalte: solo se ven sus caras traseras, alrededor de la silueta. Su opacidad y su brillo
    siguen la propiedad de objeto 'resalte' (0-1): la animacion la sube y la baja con un fundido (entra y sale suave)."""
    m = bpy.data.materials.get("CP resalte")
    if m: return m
    m = bpy.data.materials.new("CP resalte"); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links
    for n in list(N): N.remove(n)
    out = N.new("ShaderNodeOutputMaterial"); emi = N.new("ShaderNodeEmission")
    emi.inputs["Color"].default_value = (*_lineal("lima"), 1); emi.inputs["Strength"].default_value = 3.0
    res = N.new("ShaderNodeAttribute"); res.attribute_type = 'OBJECT'; res.attribute_name = "resalte"
    tr = N.new("ShaderNodeBsdfTransparent"); mix = N.new("ShaderNodeMixShader")
    L.new(res.outputs["Fac"], mix.inputs["Fac"]); L.new(tr.outputs[0], mix.inputs[1]); L.new(emi.outputs[0], mix.inputs[2])
    L.new(mix.outputs[0], out.inputs["Surface"])
    # DITHERED y no BLENDED: escribe profundidad, asi se ve dentro de piezas translucidas (las fichas del tubo SQS);
    # BLENDED se ordena por objeto y el tubo lo tapaba. Con las muestras de TAA el fundido sale liso.
    m.use_backface_culling = True; m.surface_render_method = 'DITHERED'
    return m

# ---------------------------------------------------------------- mallas
def _malla(nombre, caras, suave_grados=35.0):
    """Malla a partir de poligonos (mundo). Suelda vertices y sombrea suave por angulo."""
    bm = bmesh.new()
    for pts in caras:
        vs = [bm.verts.new(p) for p in pts]
        try: bm.faces.new(vs)
        except ValueError: pass
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(nombre); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    try: me.set_sharp_from_angle(angle=math.radians(suave_grados))
    except AttributeError: pass
    return me

def caras_mundo(q, M):
    caras, _ = T.caras_forma(q)
    return [[M @ v for v in pts] for pts, nor, tipo in caras if tipo not in ("dentro", "fondo") or q["forma"] == "tubo"]

def tubo_camino(nombre, pts, radio, material, col_):
    """Manguera: curva con bisel por el camino suavizado."""
    cu = bpy.data.curves.new(nombre, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = radio; cu.bevel_resolution = 4
    sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts): sp.points[i].co = (p.x, p.y, p.z, 1)
    cu.use_fill_caps = True
    ob = bpy.data.objects.new(nombre, cu); col_.objects.link(ob); cu.materials.append(material)
    return ob

def caras_pieza(p, M):
    f = p["forma"]
    if f == "malla":                                     # modelo descargado: sus caras ya estan en el mundo
        V = p["_malla"]["vertices"]; return [[Vector(V[i]) for i in cara] for cara in p["_malla"]["caras"] if len(cara) >= 3]
    if f == "varilla": return caras_mundo(dict(p, forma="cilindro"), M)
    if f == "icono": return [cm for q in T.partes_icono(p) for cm in caras_mundo(q, M @ T.matriz_pieza(q))]
    return caras_mundo(p, M)

def nodos(nombre, pts, radio, col_, color="cian", fuerza=5.0):
    """Puntos brillantes en las uniones de una linea de luz (los nodos de las referencias)."""
    bm = bmesh.new()
    for c in pts:
        bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=8, radius=radio, matrix=Matrix.Translation(c))
    me = bpy.data.meshes.new(nombre); bm.to_mesh(me); bm.free()
    for pl in me.polygons: pl.use_smooth = True
    me.materials.append(material_neon(color, fuerza))
    ob = bpy.data.objects.new(nombre, me); col_.objects.link(ob)
    return ob

def chispa(nombre, radio, col_, color="blanco", fuerza=30.0):
    """Bola de luz de la punta de una manguera que se esta dibujando. Material propio (la animacion apaga su emision) y
    fuera de Line Art (va en la coleccion del neon). Devuelve (objeto, nodo de emision)."""
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=10, radius=radio)
    me = bpy.data.meshes.new(nombre); bm.to_mesh(me); bm.free()
    for pl in me.polygons: pl.use_smooth = True
    m = bpy.data.materials.new(nombre); m.use_nodes = True
    N = m.node_tree.nodes
    for n in list(N): N.remove(n)
    out = N.new("ShaderNodeOutputMaterial"); emi = N.new("ShaderNodeEmission")
    emi.inputs["Color"].default_value = (*_lineal(color), 1); emi.inputs["Strength"].default_value = fuerza
    m.node_tree.links.new(emi.outputs[0], out.inputs["Surface"])
    me.materials.append(m)
    ob = bpy.data.objects.new(nombre, me); col_.objects.link(ob)
    ob.hide_render = True; ob.hide_viewport = True; ob.visible_shadow = False
    return ob, emi

def hijo(ob, padre):
    """Emparenta conservando la posicion de mundo (las piezas se construyen en coordenadas de mundo)."""
    ob.parent = padre; ob.matrix_parent_inverse = padre.matrix_world.inverted()
    return ob

def biohazard_pieza(p, nombre, col_, params):
    """Alerta como pieza: el simbolo de las fichas del flujo, de cara a la camara (PincelMalla)."""
    M = T.matriz_pieza(p); vista = T.dir_camara(params)
    dere = (-vista).cross(Vector((0, 0, 1))).normalized(); arr = dere.cross(-vista).normalized()
    cen = M @ Vector((0, 0, p["alto"] / 2))
    def pl(c0, x, y, k=0): return c0 + dere * x + arr * y + vista * (0.003 * k)
    pin = PincelMalla(nombre, vista); T.dibujar_biohazard(pin, pl, cen, p["alto"], p["color"])
    return pin.objeto(col_)

def aro_peana(p, M, encoge, sobre, radio, material, col_, padre, sufijo="_filo"):
    """Borde de una peana: tubo por el perfil redondeado, un poco hacia dentro y por encima del canto, hijo de la peana."""
    perfil = T.perfil_redondeado(p); h = p["alto"]
    aro = [M @ Vector((x * encoge, y * encoge, h + sobre)) for x, y in perfil]
    return hijo(tubo_camino(p["id"] + sufijo, aro + aro[:1], radio, material, col_), padre)

def mundo(sc, color, nombre="Mundo", fuerza=1.0):
    """Fondo uniforme de la escena."""
    if not sc.world: sc.world = bpy.data.worlds.new(nombre)
    sc.world.use_nodes = True
    bg = sc.world.node_tree.nodes.get("Background")
    if bg: bg.inputs[0].default_value = color; bg.inputs[1].default_value = fuerza

RESALTE = "Resalte"                                       # nombre del modificador (la animacion lo enciende y apaga)

def casco_resalte(ob, p=None, grosor=0.012):
    """Resalte lima: casco invertido en la PROPIA pieza (Solidify hacia fuera, normales giradas, material lima con la
    cara trasera oculta): solo asoma alrededor de la silueta. En la pieza y no en una copia, porque una copia repetiria
    sus caras a la misma profundidad (z-fighting). Es malla: respeta la profundidad, que el GP no respeta.
    Apagado por defecto; la animacion lo enciende con modifiers["Resalte"].show_render."""
    if ob.type != 'MESH': return None
    if p and (p["material"] in ("transparente", "liquido") or p["forma"] in ("tubo", "biohazard")):
        return None            # piezas abiertas o translucidas: el casco se ve entero (un tubo lima relleno)
    ob.data.materials.append(material_resalte())
    mod = ob.modifiers.new(RESALTE, 'SOLIDIFY'); mod.thickness = grosor; mod.offset = 1.0
    mod.use_flip_normals = True; mod.material_offset = len(ob.data.materials) - 1; mod.use_rim = False
    mod.show_render = False; mod.show_viewport = False
    ob["resalte"] = 0.0                                   # opacidad del casco (fundido); el material la lee
    return mod

# ---------------------------------------------------------------- pincel de mallas: el dibujo de adornos sin GP
def _material_plano(nombre_gp):
    """Material de malla para un nombre de material GP del estilo tecnico ('T plano lima 0.3', 'T tinta', 'T verde b2'...):
    el del tema (los dioramas, su plastico PBR) o, por defecto, una emision plana del color."""
    f = _del_tema("material_adorno")
    return f(nombre_gp) if f else material_plano_emisivo(nombre_gp)

def material_plano_emisivo(nombre_gp):
    """Emision plana del color del material GP (temas cyberpunk y cristal)."""
    m = bpy.data.materials.get("CPm " + nombre_gp)
    if m: return m
    partes = nombre_gp.split(" "); alfa = 1.0; valor = 1.0
    if nombre_gp.startswith("T tinta"): color = "negro" if nombre_gp == "T tinta" else "gris_oscuro"   # arcilla: grafito
    elif partes[1] in ("plano", "trazo"):
        color = partes[2]; alfa = float(partes[3]) if len(partes) > 3 else 1.0
    else:
        color = partes[1]; b = partes[2] if len(partes) > 2 else "b1"
        valor = T.BANDAS[int(b[1])] if b.startswith("b") and b[1:2].isdigit() else 1.0
    m = bpy.data.materials.new("CPm " + nombre_gp); m.use_nodes = True
    N = m.node_tree.nodes
    for n in list(N): N.remove(n)
    out = N.new("ShaderNodeOutputMaterial"); emi = N.new("ShaderNodeEmission")
    col = T.colt(color, valor=valor); emi.inputs["Color"].default_value = (col[0], col[1], col[2], 1)
    emi.inputs["Strength"].default_value = 1.6 if color not in ("negro", "gris_oscuro") else 1.0
    final = emi
    if alfa < 1:
        tr = N.new("ShaderNodeBsdfTransparent"); mx = N.new("ShaderNodeMixShader"); mx.inputs["Fac"].default_value = alfa
        m.node_tree.links.new(tr.outputs[0], mx.inputs[1]); m.node_tree.links.new(emi.outputs[0], mx.inputs[2]); final = mx
        m.surface_render_method = 'BLENDED'
    m.node_tree.links.new(final.outputs[0], out.inputs["Surface"])
    return m

def _filete(q, rad, n=4):
    """Poligono 3D cerrado con las esquinas redondeadas (Bezier cuadratica de n tramos y radio hasta 'rad')."""
    out = []
    for i, p in enumerate(q):
        a, c = q[i - 1], q[(i + 1) % len(q)]; u, v = a - p, c - p
        if u.length < 1e-9 or v.length < 1e-9 or u.normalized().dot(v.normalized()) < -0.985: out.append(p); continue
        rr = min(rad, u.length / 2.2, v.length / 2.2)
        p0, p1 = p + u.normalized() * rr, p + v.normalized() * rr
        for k in range(n + 1):
            t = k / n; out.append(p0 * (1 - t) ** 2 + p * 2 * t * (1 - t) + p1 * t * t)
    return out

class PincelMalla:
    """Misma interfaz que tecnico.Pincel (cara, linea), pero escribe poligonos en una malla: los adornos se dibujan con
    el codigo de siempre (tecnico.dibujar_adornos) y quedan ocultos por las piezas de delante, que el GP no respeta.
    Las lineas son cintas perpendiculares a la direccion de vista (la camara isometrica no cambia de angulo)."""
    ADELANTE_LINEA = 0.0015
    CAPA = 0.0003          # diorama: cada cara, un poco por delante de la anterior (el orden de dibujo, como en GP)
    RELIEVE = 0.0018       # diorama: grosor de las placas (pantallas, rejillas, carteles) hacia la camara
    def __init__(self, nombre, vista):
        self.nombre = nombre; self.vista = vista.normalized(); self.bm = bmesh.new(); self.mats = []
        self.empuje = None; self.lp = self; self.n_caras = 0
    def _mi(self, nombre):
        if nombre not in self.mats: self.mats.append(nombre)
        return self.mats.index(nombre)
    def _capa(self):
        """Diorama: desplazamiento (por la vista) de la siguiente cara: una capa mas por cada llamada a cara()."""
        d = self.vista * self.CAPA * min(self.n_caras, 30); self.n_caras += 1
        return d
    def _cara(self, pts, mi, d=None):
        if len(pts) < 3: return
        if diorama():                     # capas sin z-fighting (el punto de la exclamacion sobre el triangulo)
            pts = [p + (self._capa() if d is None else d) for p in pts]
        try:
            f = self.bm.faces.new([self.bm.verts.new(p) for p in pts]); f.material_index = mi; f.smooth = False
        except ValueError: return
        if diorama():                     # placa con grosor: la cara se adelanta y deja cantos (recoge luz y sombra)
            r = bmesh.ops.extrude_face_region(self.bm, geom=[f])
            nuevos = [v for v in r["geom"] if isinstance(v, bmesh.types.BMVert)]
            bmesh.ops.translate(self.bm, verts=nuevos, vec=self.vista * self.RELIEVE)
            for g in r["geom"]:
                if isinstance(g, bmesh.types.BMFace): g.material_index = mi
    def cara(self, pts, nombre, radio=0.0004):
        if nombre.startswith("T resalte"): return
        rej = getattr(pts, "rejilla", None)
        if rej:                       # relleno sobre cara curva: cuadrilateros que siguen la superficie (sin z-fighting)
            mi = self._mi(nombre); d = self._capa() if diorama() else None     # toda la rejilla en la misma capa
            for A, B in zip(rej, rej[1:]):
                for i in range(len(A) - 1): self._cara([Vector(A[i]), Vector(A[i + 1]), Vector(B[i + 1]), Vector(B[i])], mi, d)
            return
        self._cara([Vector(p) for p in pts], self._mi(nombre))
    def linea(self, pts, nombre="T tinta", radio=None, cerrado=False, afilar=False):
        if nombre.startswith("T resalte"): return
        r = T.R_TINTA if radio is None else radio
        nor = getattr(pts, "normales", None); pts = [Vector(p) for p in pts]
        if nor and len(nor) != len(pts): nor = None
        if cerrado and len(pts) > 2: pts = pts + pts[:1]; nor = (nor + nor[:1]) if nor else None
        mi = self._mi(nombre)
        if diorama(): return self._linea_continua(pts, nor, r, mi, nombre)
        for i, (a, b) in enumerate(zip(pts, pts[1:])):
            t = b - a
            if t.length < 1e-7: continue
            n = (Vector(nor[i]) + Vector(nor[i + 1])) if nor else None
            # sobre una cara curva la cinta va pegada a la superficie; si no, perpendicular a la vista
            lado = t.cross(n) if n is not None and n.length > 1e-6 else t.cross(self.vista)
            # la linea, 1.5 mm por delante de su sitio: en GP manda el orden de dibujo, en malla la profundidad, y una
            # linea en el mismo plano que el relleno que bordea parpadea (z-fighting en carteles y pantallas)
            sube = (n.normalized() if n is not None and n.length > 1e-6 else self.vista) * self.ADELANTE_LINEA
            a, b = a + sube, b + sube
            if lado.length < 1e-7: continue
            lado = lado.normalized() * r; ext = t.normalized() * r * 0.5      # un poco de solape: sin huecos en los codos
            self._cara([a - ext - lado, b + ext - lado, b + ext + lado, a - ext + lado], mi)
    def _linea_continua(self, pts, nor, r, mi, nombre):
        """Diorama: la linea es UNA tira con los vertices compartidos y las esquinas a inglete (sin solapes que se vean
        como pliegues). Un contorno cerrado grande de tinta (cartel, alerta, reloj, pantalla) es un marco moldeado."""
        q, nq = [pts[0]], ([nor[0]] if nor else None)
        for i, p in enumerate(pts[1:], 1):
            if (p - q[-1]).length > 1e-6:
                q.append(p)
                if nq is not None: nq.append(nor[i])
        if len(q) < 2: return
        cerrada = len(q) > 3 and (q[0] - q[-1]).length < 1e-5
        if cerrada: q = q[:-1]; nq = nq[:-1] if nq else None
        n = len(q); segs = n if cerrada else n - 1
        perimetro = sum((q[(i + 1) % n] - q[i]).length for i in range(segs))
        if cerrada and nombre.startswith("T tinta") and nq is None and perimetro >= 0.25:
            return self._marco(q, r, mi)
        def normal(i):
            if nq is not None and Vector(nq[i]).length > 1e-6: return Vector(nq[i]).normalized()
            return self.vista
        lados = []
        for i in range(segs):
            a, b = q[i], q[(i + 1) % n]; N = normal(i) + normal((i + 1) % n)
            l = (b - a).cross(N.normalized() if N.length > 1e-6 else self.vista)
            lados.append(l.normalized() if l.length > 1e-9 else None)
        for i in range(segs):                              # tramos degenerados: el lado del vecino
            if lados[i] is None: lados[i] = next((l for l in lados if l is not None), Vector((1, 0, 0)))
        # por delante de las placas ya dibujadas (que tienen relieve): si no, la barra de la exclamacion queda tapada
        delante = self.ADELANTE_LINEA + (self.RELIEVE + self.CAPA * min(self.n_caras, 30) if self.n_caras else 0.0)
        izq, der = [], []
        for i in range(n):
            if cerrada: lp, ln = lados[i - 1], lados[i % segs]
            else: lp, ln = lados[max(0, i - 1)], lados[min(segs - 1, i)]
            m = lp + ln; m = m.normalized() if m.length > 1e-6 else ln
            esc = min(2.5, 1.0 / max(0.4, m.dot(ln)))     # inglete, con tope en los picos muy agudos
            # adelantar SIEMPRE por la vista: con la camara ortografica no mueve nada en pantalla. Por la normal de una cara
            # lateral, el aro de un LED se separaba de su disco (que se adelanta por la vista) y se veia doble y borroso
            c = q[i] + self.vista * delante
            izq.append(self.bm.verts.new(c + m * r * esc)); der.append(self.bm.verts.new(c - m * r * esc))
        for i in range(segs):
            j = (i + 1) % n
            try:
                f = self.bm.faces.new([izq[i], izq[j], der[j], der[i]]); f.material_index = mi; f.smooth = False
            except ValueError: pass

    def _marco(self, q, r, mi, lados=10):
        """Marco moldeado: tubo redondeado de una pieza por el contorno (esquinas redondeadas), medio hundido en la placa."""
        R = max(r * 1.15, 0.006)
        pts = _filete(q, R * 1.4); n = len(pts); N0 = self.vista      # radio <= 1,4 R: el tubo tapa la esquina de la placa
        anillos = []
        for i in range(n):
            t = pts[(i + 1) % n] - pts[i - 1]
            t = t.normalized() if t.length > 1e-9 else Vector((1, 0, 0))
            u = t.cross(N0); u = u.normalized() if u.length > 1e-9 else Vector((0, 0, 1)); v = u.cross(t).normalized()
            if v.dot(N0) < 0: v = -v
            c = pts[i] + N0 * (self.ADELANTE_LINEA + self.RELIEVE + R * 0.3)
            anillos.append([self.bm.verts.new(c + (u * math.cos(a) + v * math.sin(a)) * R)
                            for a in [2 * math.pi * k / lados for k in range(lados)]])
        for i in range(n):
            A, B = anillos[i], anillos[(i + 1) % n]
            for k in range(lados):
                try:
                    f = self.bm.faces.new([A[k], A[(k + 1) % lados], B[(k + 1) % lados], B[k]]); f.material_index = mi; f.smooth = True
                except ValueError: pass

    def objeto(self, col_):
        if not self.bm.faces: self.bm.free(); return None
        me = bpy.data.meshes.new(self.nombre); self.bm.normal_update(); self.bm.to_mesh(me); self.bm.free()
        for n in self.mats: me.materials.append(_material_plano(n))
        ob = bpy.data.objects.new(self.nombre, me); col_.objects.link(ob)
        return ob

def letrero(p, ad, M, vista, col_):
    """Letrero de los dioramas (componentes.cartel) en el sitio del adorno 'cartel'. Devuelve (objeto, puntos que ocupa)."""
    import componentes as CO
    sup, W, H, N = T.cara_local(p, ad["cara"], vista, M); xc, yc = (ad["u"] - 0.5) * W, (ad["v"] - 0.5) * H
    top, P0, s, dere, arr = T._cartel(sup, xc, yc, ad["ancho"] * W, ad["alto"] * H, vista, ad.get("poste", 0.0))
    s *= 0.92
    ob = CO.cartel(p["id"] + "_cartel", P0, top, s, dere, arr, vista, CO.acento_de(dict(p, color=ad["color"] if ad["color"] != T.TEMA.get("secundario") else p["color"])), col_, ad.get("icono"), ad.get("texto"))
    return ob, [P0 + dere * (s * x) + arr * (s * y) for x in (-0.6, 0.6) for y in (-0.5, 0.5)]

def adornos_pieza(p, ob, col_, params):
    """Adornos (o el detalle generico) de la pieza como malla hija de la pieza. Devuelve puntos extra (carteles).
    Los carteles van en un objeto hijo aparte con LIMIT_ROTATION en espacio de mundo para quedar estaticos si la pieza gira."""
    if diorama() and p["forma"] == "manguera": return []          # las cintas no llevan los conectores de las mangueras
    vista = T.dir_camara(params); M = T.matriz_pieza(p)
    ads = p.get("_adornos") or []
    sup_ads = [a for a in ads if a.get("tipo") != "cartel"]
    carteles = [a for a in ads if a.get("tipo") == "cartel"]
    if p.get("_componente"): sup_ads = []                         # el modelo ya trae su detalle
    pin = PincelMalla(p["id"] + "_adornos", vista); extra = []
    if p.get("_componente"): pass
    elif ads:
        extra += T.dibujar_adornos(dict(p, _adornos=sup_ads), M, pin, vista, p["color"], surcos=True) or []
    elif p["forma"] not in ("manguera", "varilla", "muelle", "peana", "icono") and p["material"] not in ("transparente", "liquido"):
        T.detalles(p, M, pin, vista)
    a = pin.objeto(col_)
    if a is not None:
        hijo(a, ob)
    if carteles:
        if T.TEMA.get("foto") and diorama(): ac, ext = letrero(p, carteles[0], M, vista, col_); extra += ext
        else:
            pin_c = PincelMalla(p["id"] + "_cartel", vista)
            extra += T.dibujar_adornos(dict(p, _adornos=carteles), M, pin_c, vista, p["color"], surcos=False) or []
            ac = pin_c.objeto(col_)
        if ac is not None:
            piv = Vector((p["x"], p["y"], p["z"]))
            ac.data.transform(Matrix.Translation(-piv))
            ac.location = piv
            hijo(ac, ob)
            lim = ac.constraints.new('LIMIT_ROTATION'); lim.owner_space = 'WORLD'
            lim.use_limit_x = lim.use_limit_y = lim.use_limit_z = True
    return extra

# ---------------------------------------------------------------- escena
def contornos(col_piezas, col_, radio=None, color=None, nombre="Contornos"):
    """Line Art sobre la coleccion de piezas, adelantado hacia la camara (stroke_depth_offset) como la referencia.
    Toon: tinta negra. Cristal: bordes de luz azul claro, finos y nitidos. 'color' (de la paleta del tema): trazo plano
    de ese color, sin brillo (el cerebro: sus surcos en neon). Las piezas de otras colecciones tambien ocultan lineas."""
    cristal = estilo() == "cristal"; radio = radio or (0.0035 if cristal else 0.006)
    gp = bpy.data.grease_pencils.new(nombre); ob = bpy.data.objects.new(nombre, gp); col_.objects.link(ob)
    L = gp.layers.new("lineas"); L.frames.new(1); L.use_lights = False
    mt = bpy.data.materials.new("CP linea" + (f" {color}" if color else "")); bpy.data.materials.create_gpencil_data(mt)
    if color: color = (*_lineal(color), 1.0)
    else: color = CP.color_lineal("#A8DCFF") if cristal else (0.0, 0.0, 0.0, 1.0)
    mt.grease_pencil.show_stroke = True; mt.grease_pencil.show_fill = False; mt.grease_pencil.color = color
    # sin FX Glow: con pocas muestras granulaba los bordes y los emborronaba (las referencias tienen la linea nitida)
    gp.materials.append(mt)
    mod = ob.modifiers.new("Line Art", 'LINEART')
    mod.source_type = 'COLLECTION'; mod.source_collection = col_piezas
    mod.target_layer = "lineas"; mod.target_material = mt
    mod.radius = radio; mod.stroke_depth_offset = 0.05; mod.use_intersection = True; mod.use_crease = True
    return ob

# Glare del compositor por tema: (umbral, intensidad, tamano). 'minimo' (cyberpunk): solo lo mas intenso (aros de las
# peanas y mangueras) y casi sin halo; 'nitido' (cristal): brillo corto pegado a las lineas; 'normal': el de antes.
BLOOM = {"normal": (1.2, 0.4, 0.45), "nitido": (1.5, 0.22, 0.22), "minimo": (3.0, 0.06, 0.08),
         "arcilla": (2.6, 0.05, 0.12)}          # arcilla: un halo minimo solo en lo que emite (fichas, chispa)

def brillo(sc, nivel="normal"):
    """Glare (bloom) en el compositor: el neon brilla, con la intensidad del tema (BLOOM)."""
    try:
        grupo = bpy.data.node_groups.new("CP compositor", 'CompositorNodeTree')
        sc.compositing_node_group = grupo
    except (AttributeError, TypeError):
        sc.use_nodes = True; grupo = sc.node_tree
    N = grupo.nodes; Lk = grupo.links
    for n in list(N): N.remove(n)
    rl = N.new("CompositorNodeRLayers"); gl = N.new("CompositorNodeGlare")
    if hasattr(gl, "glare_type"): gl.glare_type = 'BLOOM'            # Blender 4.x
    else: gl.inputs["Type"].default_value = 'Bloom'                   # 5.x: el tipo es una entrada (menu)
    umbral, fuerza, tam = BLOOM.get(nivel, BLOOM["normal"])
    for nombre, valor in (("Threshold", umbral), ("Strength", fuerza), ("Size", tam), ("Quality", 'High')):
        if nombre in gl.inputs: gl.inputs[nombre].default_value = valor
    if hasattr(grupo, "interface") and not any(i.in_out == 'OUTPUT' for i in grupo.interface.items_tree):
        grupo.interface.new_socket("Image", in_out='OUTPUT', socket_type='NodeSocketColor')
    out = N.new("NodeGroupOutput") if hasattr(grupo, "interface") else N.new("CompositorNodeComposite")
    Lk.new(rl.outputs["Image"], gl.inputs["Image"]); Lk.new(gl.outputs["Image"], out.inputs[0])

