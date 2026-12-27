"""Calle colorida: cámara calculada desde la referencia, materiales de paleta medida y ayudas de malla.

Mundo en metros: Y = calle adelante, X = hacia la derecha, Z = 0 en la acera. La cámara está en (0, 0, 1.15).
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bpy, bmesh
from mathutils import Matrix, Vector
from nodos import G, lin

R = math.radians
AN, AL, F, CX, CY, PF, HOR, ALTO = 1307, 736, 1300.0, 653.5, 368.0, 1165.0, 562.0, 1.15   # referencia en px y altura del ojo
GIRO = math.atan((PF - CX) / F); CA, SA = math.cos(GIRO), math.sin(GIRO)
MURO, BORD_I, BORD_D, MURO_D, CALZADA = -6.8, -5.3, -.6, .95, -.13
SOL = Vector((1, .62, 2.2)).normalized()   # hacia el sol: de la sombra del alero sobre la casa amarilla


# ---- de píxel a mundo -------------------------------------------------------------------------------------------
def camara(an, al, f, pf, hor, alto):
    """Cambia la cámara de referencia. Llamar antes de importar arquitectura y plantas."""
    global AN, AL, F, CX, CY, PF, HOR, ALTO, GIRO, CA, SA
    AN, AL, F, CX, CY, PF, HOR, ALTO = an, al, f, an / 2, al / 2, pf, hor, alto; GIRO = math.atan((PF - CX) / F); CA, SA = math.cos(GIRO), math.sin(GIRO)
def rayo(x, y):
    a, b = (x - CX) / F, (HOR - y) / F; return Vector((a * CA - SA, a * SA + CA, b))
def P(x, y, prof): return Vector((0, 0, ALTO)) + rayo(x, y) * prof
def en_x(x, y, X):
    r = rayo(x, y); return Vector((0, 0, ALTO)) + r * (X / r.x)
def W(x, y, X=MURO):
    p = en_x(x, y, X); return p.y, p.z
def suelo(x, y, z=0.0):
    r = rayo(x, y); return Vector((0, 0, ALTO)) + r * ((z - ALTO) / r.z)
def px(p):
    p = Vector(p); X, Z = p.x * CA + p.y * SA, -p.x * SA + p.y * CA; return CX + F * X / Z, HOR - F * (p.z - ALTO) / Z


# ---- materiales de paleta medida --------------------------------------------------------------------------------
# sombra, medio, sol, claro: colores tomados de la imagen (k-medias por zonas)
PALETA = {
    "Muro rojo": ("#A8432D", "#C9583C", "#FB8762", "#FCA47C", .10), "Muro amarillo": ("#BD8322", "#D9A233", "#FED04C", "#FED45C", .06),
    "Cal": ("#C6B9B4", "#DCCFC6", "#FDF0E1", "#FEF6E9", .05), "Puerta verde": ("#11493C", "#205A4A", "#4C885C", "#5E9A68", .16),
    "Madera oscura": ("#4A281A", "#64361F", "#8A5238", "#B07B58", .24), "Madera ventana": ("#84542B", "#9A6636", "#B7854B", "#D2A064", .18),
    "Losa de acera": ("#94867F", "#B99A7E", "#EBCBA6", "#F8DCBB", .13), "Losa en sombra": ("#74798C", "#8B8C9C", "#DED3CC", "#E9DFD6", .10), "Bordillo": ("#77695C", "#A68E81", "#DDBB98", "#F2D6B4", .14),
    "Asfalto": ("#31557C", "#787E8D", "#B6A19C", "#B6A19C", .09), "Terracota": ("#76411F", "#8F4E28", "#C4662F", "#EE9150", .15), "Terracota en sombra": ("#6B3B27", "#7E452D", "#B8653A", "#D98A55", .12),
    "Hierro": ("#1C1B20", "#26262E", "#3F4450", "#7C8494", .10), "Canalón": ("#3A2A26", "#4B3834", "#6E564E", "#A08A80", .10), "Latón": ("#6A5236", "#8E7450", "#C8AC80", "#F0DDB8", .1),
    "Muro amarillo en sombra": ("#D79C24", "#DDA32C", "#FED04C", "#FED45C", .07), "Cal en sombra": ("#D2C6C4", "#DCCFC6", "#FDF0E1", "#FEF6E9", .05),
    "Muro verde": ("#3D6E5D", "#688F7C", "#86A892", "#B4CBA8", .08), "Muro naranja": ("#B5583C", "#D87451", "#F08A62", "#F6A27C", .08), "Muro celeste": ("#C0C9CF", "#D3D6D6", "#F3EAE1", "#F8EBE0", .05),
    "Piedra del umbral": ("#A07A62", "#BE9276", "#EBC09A", "#F6D4B0", .14), "Tierra": ("#2A1A10", "#3A2417", "#5A3A24", "#6E4A30", .3), "Tronco": ("#4A3018", "#6B4524", "#A06E3C", "#C8965A", .25), "Tronco palmera": ("#5E5A60", "#7C7068", "#A89684", "#CBB9A2", .2),
}
TEJAS = {"Teja": ("#63301F", "#A0553A", "#E08F6C", "#F2BFA0"), "Teja lejana": ("#6E4335", "#9E6A50", "#DA9C7E", "#F0CDB6"), "Teja en sombra": ("#6E3A28", "#8A4A33", "#B06A4C", "#C98A6A")}
HOJAS = {   # sombra, medio, sol, claro, trasluz
    "Hoja rama": ("#1F3F0B", "#356010", "#BCC42C", "#EDF0A0", "#8CA818"), "Hoja rama derecha": ("#1C421D", "#2E642A", "#B9B642", "#E6E08C", "#7D9A2E"),
    "Hoja areca": ("#25502A", "#6B8422", "#D2CA3C", "#E8E784", "#AEB42C"), "Hoja arbusto": ("#33480F", "#66751C", "#C2C24A", "#E9E88A", "#9BA62E"), "Hoja arbolito": ("#28400E", "#4F6A1C", "#BDBB38", "#E6E068", "#8E9A28"),
    "Hoja grande": ("#1F4418", "#2F5F26", "#8FA03A", "#D8DC84", "#5F7F24"), "Hoja enredadera": ("#3A4C12", "#74802A", "#D0CF42", "#E6E26C", "#B0B632"), "Hoja palmera": ("#235A52", "#477A5C", "#A3B673", "#D2D89A", "#6F9660"),
    "Hoja árbol": ("#19574A", "#3F6E40", "#B4BE5E", "#D8DC8C", "#6E9148"), "Hoja monte": ("#146069", "#2F7468", "#92B064", "#C8D47C", "#4F8A6A"),
}
_g = {}


def grupo_color():
    """Luz del sol (con sombras) -> cuatro colores medidos; el ruido y el contacto solo los matizan."""
    if "c" in _g: return _g["c"]
    g = G("MC Paleta medida"); co = [g.entra(n, "C", v) for n, v in (("Sombra", "#A8432D"), ("Medio", "#C9583C"), ("Sol", "#FB8762"), ("Claro", "#FCA47C"))]
    var = g.entra("Variacion", val=.08, lo=0, hi=1); esc = g.entra("Escala", val=1.0, lo=.01, hi=50); tono = g.entra("Tono", val=.5, lo=0, hi=1); vt = g.entra("Variacion de tono", val=0.0, lo=0, hi=1); luz = g.entra("Luz extra", val=0.0); ao = g.entra("Contacto", val=.45, lo=0, hi=1)
    geo = g.n("ShaderNodeNewGeometry"); d = g.n("ShaderNodeBsdfDiffuse"); d.inputs[0].default_value = (1, 1, 1, 1)
    def rd(e):
        nd = g.n("ShaderNodeTexImage", image=__import__("nodos").imagen("ruido.png"), projection="BOX", projection_blend=.25); g.con(g.vm("SCALE", geo.outputs["Position"], esc=g.por(esc, e)), nd.inputs[0]); return g.rgb(nd.outputs[0])
    gr, fi = rd(.05), rd(.45)
    bp = g.n("ShaderNodeBump"); bp.inputs["Strength"].default_value = .25; bp.inputs["Distance"].default_value = .012; g.con(fi[0], bp.inputs["Height"]); g.con(bp.outputs[0], d.inputs["Normal"])
    s = g.n("ShaderNodeShaderToRGB"); g.con(d.outputs[0], s.inputs[0]); v = g.suma(g.rgb(s.outputs[0])[0], luz)
    c = g.mezcla(g.rampa(v, .0, .14), co[0], co[1]); c = g.mezcla(g.rampa(v, .10, .30), c, co[2]); c = g.mezcla(g.rampa(v, .62, 1.0), c, co[3])
    n = g.suma(g.por(g.resta(gr[0], .5), 1.3), g.por(g.resta(fi[1], .5), .8)); k = g.suma(1, g.por(n, g.por(var, 2))); k = g.por(k, g.suma(1, g.por(g.resta(tono, .5), vt)))
    a = g.n("ShaderNodeAmbientOcclusion"); a.inputs["Distance"].default_value = .22; k = g.por(k, g.suma(g.resta(1, ao), g.por(ao, g.rampa(a.outputs["AO"], .15, .8, suave=False))))
    c = g.vm("SCALE", c, esc=k); es = g.entra("Estuco", val=0.0, lo=0, hi=1); nd = g.n("ShaderNodeTexImage", image=__import__("nodos").imagen("yeso.jpg"), projection="BOX", projection_blend=.25); g.con(g.vm("SCALE", geo.outputs["Position"], esc=.27), nd.inputs[0]); lu = g.vm("DOT_PRODUCT", nd.outputs[0], (.3, .59, .11))
    c = g.vm("SCALE", c, esc=g.suma(1, g.por(es, g.m("MULTIPLY", g.resta(lu, .76), 1.6)))); g.sale(Color=("C", c), Luz=("F", v)); _g["c"] = g.t; return g.t


def _sale(g, c, alfa=None):
    e = g.n("ShaderNodeEmission"); g.con(c, e.inputs[0]); o = g.n("ShaderNodeOutputMaterial"); g.con(e.outputs[0], o.inputs[0])


EXTRA = {}   # nombre -> constructor: lo rellena paletas/gama.py


def mat(n):
    m = bpy.data.materials.get(n)
    if m: return m
    if n in EXTRA: return EXTRA[n](n)
    m = bpy.data.materials.new(n); m.use_nodes = True; g = G(arbol=m.node_tree)
    if n in HOJAS:
        s, me, so, cl, tr = HOJAS[n]; uv = g.n("ShaderNodeUVMap").outputs[0]; at = g.n("ShaderNodeAttribute", attribute_name="tono").outputs["Fac"]
        def luz(t):
            d = g.n(t); d.inputs[0].default_value = (1, 1, 1, 1); q = g.n("ShaderNodeShaderToRGB"); g.con(d.outputs[0], q.inputs[0]); return g.rgb(q.outputs[0])[0]
        v, b = luz("ShaderNodeBsdfDiffuse"), luz("ShaderNodeBsdfTranslucent")
        c = g.mezcla(g.rampa(v, .02, .36), s, me); c = g.mezcla(g.por(g.rampa(b, .15, .8), .6), c, tr); c = g.mezcla(g.rampa(v, .25, .62), c, so); c = g.mezcla(g.rampa(v, .72, 1.08), c, cl)
        x, y, _ = g.xyz(uv); nervio = g.rampa(g.m("ABSOLUTE", g.resta(x, .5)), .06, .015); lat = g.rampa(g.m("PINGPONG", g.suma(g.por(y, 7), g.por(g.m("ABSOLUTE", g.resta(x, .5)), -3)), .5), .10, .02)
        c = g.vm("SCALE", c, esc=g.suma(1, g.por(g.m("MAXIMUM", nervio, g.por(lat, .4)), .0 if n in ("Hoja palmera", "Hoja areca", "Hoja monte") else .55)))
        c = g.vm("SCALE", c, esc=g.suma(.80, g.por(at, .40))); c = g.hsv(c, g.suma(.488, g.por(at, .022))); _sale(g, c)
    elif n in TEJAS:
        s, me, so, cl = TEJAS[n]; at = g.n("ShaderNodeAttribute", attribute_name="tono", attribute_type="INSTANCER").outputs["Fac"]
        o = g.grupo(grupo_color(), Sombra=s, Medio=me, Sol=so, Claro=cl, Variacion=.14, Escala=2.0, Tono=at, Variacion_de_tono=.5, Contacto=.6); _sale(g, g.hsv(o[0], g.suma(.485, g.por(at, .03)), g.suma(.85, g.por(at, .25))))
    elif n == "Vidrio":
        geo = g.n("ShaderNodeNewGeometry"); r = g.ruido(g.vec(*[g.por(c, 1) for c in (g.xyz(geo.outputs["Position"])[1], g.xyz(geo.outputs["Position"])[2])]), 2.2)
        c = g.mezcla(g.rampa(r, .35, .5), "#22261F", "#3E4A3A"); c = g.mezcla(g.rampa(r, .52, .62), c, "#5E92B8"); _sale(g, c)
    elif n == "Vidrio farol": _sale(g, g.mezcla(g.rampa(g.ruido(g.n("ShaderNodeTexCoord").outputs["Object"], 3), .3, .7), "#C99B7E", "#F4DCC4"))
    else:
        s, me, so, cl, va = PALETA[n]; o = g.grupo(grupo_color(), Sombra=s, Medio=me, Sol=so, Claro=cl, Variacion=va, Escala=.8 if n.startswith(("Muro", "Cal")) else 1.6)
        if n.startswith(("Losa", "Bordillo", "Piedra")): g.con(g.n("ShaderNodeAttribute", attribute_name="tono").outputs["Fac"], o[0].node.inputs["Tono"]); o[0].node.inputs["Variacion de tono"].default_value = .22
        if n.startswith(("Muro", "Cal")): o[0].node.inputs["Estuco"].default_value = .8 if n.startswith("Muro") else .5
        if n == "Muro rojo": z = g.xyz(g.n("ShaderNodeNewGeometry").outputs["Position"])[2]; g.con(g.mezcla(g.rampa(z, 4.1, 5.5), s, "#80301F"), o[0].node.inputs["Sombra"])
        if n.startswith("Terracota"): o[0].node.inputs["Luz extra"].default_value = .045
        _sale(g, o[0])
    return m


# ---- mallas -----------------------------------------------------------------------------------------------------
class Malla:
    """Acumula cajas, tubos y hojas en una sola malla con UV, tono por pieza y varios materiales."""
    def __init__(s, nombre): s.n = nombre; s.v = []; s.f = []; s.uv = []; s.t = []; s.mi = []; s.sm = []; s.mats = []; s.fx = {}
    def _m(s, m):
        if m not in s.mats: s.mats.append(m)
        return s.mats.index(m)
    def cara(s, idx, m, uv=None, suave=True): s.f.append(idx); s.mi.append(m); s.sm.append(suave); s.uv.extend(uv or [(.5, .5)] * len(idx))
    def caja(s, a, b, m, M=None, tono=.5):
        k = len(s.v); m = s._m(m); a, b = Vector(a), Vector(b); M = M or Matrix()
        for z in (a.z, b.z):
            for x, y in ((a.x, a.y), (b.x, a.y), (b.x, b.y), (a.x, b.y)): s.v.append(M @ Vector((x, y, z))); s.t.append(tono)
        for q in ((3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)): s.cara([k + i for i in q], m, suave=False)
    def tubo(s, pts, r, m, seg=8, tono=.5, tapa=True):
        m = s._m(m); pts = [Vector(p) for p in pts]; k = len(s.v); r = r if isinstance(r, (list, tuple)) else [r] * len(pts); ref = None
        for i, p in enumerate(pts):
            d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
            if ref is None: ref = d.orthogonal().normalized()
            ref = (ref - d * ref.dot(d)).normalized(); b = d.cross(ref)
            for j in range(seg): a = 2 * math.pi * j / seg; s.v.append(p + (ref * math.cos(a) + b * math.sin(a)) * r[i]); s.t.append(tono)
        for i in range(len(pts) - 1):
            for j in range(seg): q = (j + 1) % seg; s.cara([k + i * seg + j, k + i * seg + q, k + (i + 1) * seg + q, k + (i + 1) * seg + j], m)
        if tapa: s.cara([k + j for j in range(seg)][::-1], m); s.cara([k + (len(pts) - 1) * seg + j for j in range(seg)], m)
    def torno(s, perfil, m, centro=(0, 0, 0), seg=40, tono=.5):
        m = s._m(m); k = len(s.v); c = Vector(centro)
        for r, z in perfil:
            for j in range(seg): a = 2 * math.pi * j / seg; s.v.append(c + Vector((r * math.cos(a), r * math.sin(a), z))); s.t.append(tono)
        for i in range(len(perfil) - 1):
            for j in range(seg): q = (j + 1) % seg; s.cara([k + i * seg + j, k + i * seg + q, k + (i + 1) * seg + q, k + (i + 1) * seg + j], m)
    def hoja(s, p, dr, arriba, largo, ancho, m, forma="oval", caida=.5, pliegue=.25, tono=.5, n=6, cruz=2):
        """Hoja curva con nervio: nace en p, crece hacia dr y mira hacia arriba; caida en radianes a lo largo."""
        m = s._m(m); p = Vector(p); d = Vector(dr).normalized(); lado = d.cross(Vector(arriba))
        if lado.length < 1e-3: lado = d.orthogonal()
        lado.normalize(); nor = lado.cross(d).normalized(); k = len(s.v); w = cruz * 2 + 1
        for i in range(n + 1):
            t = i / n; g = {"oval": 1.62 * t ** .62 * (1 - t) ** .78, "lanza": 1.75 * t ** .75 * (1 - t) ** .85, "cinta": min(1, 5 * t + .25) * (1 - t ** 3), "banano": min(1, 3.2 * t + .12) * (1 - t ** 7), "corazon": 1.75 * (t + .02) ** .42 * (1 - t) ** .95}[forma]; g = min(1, g) if i < n else .0
            if forma == "banano" and 2 < i < n - 1 and (i * 7 + k // 7) % 6 == 0: g *= .90   # rasgaduras
            for j in range(w): q = (j - cruz) / cruz; x = q * g * ancho / 2; s.fx[len(s.v)] = t; s.v.append(p + lado * x + nor * (abs(x) * pliegue)); s.t.append(tono)
            if i < n: a = caida / n; p = p + d * (largo / n); d, nor = (d * math.cos(a) - nor * math.sin(a)).normalized(), (nor * math.cos(a) + d * math.sin(a)).normalized()
        for i in range(n):
            for j in range(w - 1):
                q = [k + i * w + j, k + i * w + j + 1, k + (i + 1) * w + j + 1, k + (i + 1) * w + j]; s.cara(q, m, [(jj / (w - 1), ii / n) for ii, jj in ((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j))])
    def hecho(s, col=None, bisel=0.0):
        me = bpy.data.meshes.new(s.n); me.from_pydata([tuple(v) for v in s.v], [], s.f); u = me.uv_layers.new(name="UV"); u.data.foreach_set("uv", [c for q in s.uv for c in q])
        me.attributes.new("tono", "FLOAT", "POINT").data.foreach_set("value", s.t); me.attributes.new("flex", "FLOAT", "POINT").data.foreach_set("value", [s.fx.get(i, 0.0) for i in range(len(s.v))]); me.polygons.foreach_set("material_index", s.mi); me.polygons.foreach_set("use_smooth", s.sm)
        for m in s.mats: me.materials.append(mat(m))
        o = bpy.data.objects.new(s.n, me); (col or bpy.context.scene.collection).objects.link(o)
        if bisel: b = o.modifiers.new("Bisel", "BEVEL"); b.width = bisel; b.segments = 2; b.limit_method = "ANGLE"; b.harden_normals = False
        return o


def marco(X=MURO, lado=1):
    """Matriz de un muro paralelo a la calle: (s, z, hacia fuera) -> mundo."""
    return Matrix(((0, 0, lado, X), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))


def placa(nombre, contornos, g0, g1, m, M, col=None, bisel=0.0):
    """Placa plana recortada: el primer contorno es el borde y los demás son huecos. Ocupa de g0 a g1 hacia fuera del muro."""
    cu = bpy.data.curves.new(nombre, "CURVE"); cu.dimensions = "2D"; cu.fill_mode = "BOTH"; cu.extrude = max(1e-4, (g1 - g0) / 2 - bisel); cu.bevel_depth = bisel; cu.offset = -bisel; cu.bevel_resolution = 1
    for c in contornos:
        sp = cu.splines.new("POLY"); sp.points.add(len(c) - 1); sp.use_cyclic_u = True
        for q, (a, b) in zip(sp.points, c): q.co = (a, b, 0, 1)
    t = bpy.data.objects.new("_t", cu); bpy.context.scene.collection.objects.link(t); bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(t.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(t); bpy.data.curves.remove(cu)
    T = M @ Matrix.Translation((0, 0, (g0 + g1) / 2)); me.transform(T)
    if T.determinant() < 0: me.flip_normals()
    me.name = nombre; me.materials.clear(); me.materials.append(mat(m)); o = bpy.data.objects.new(nombre, me); (col or bpy.context.scene.collection).objects.link(o); return o


def rect(a, b, c, d): return [(a, c), (b, c), (b, d), (a, d)]
def arco(a, b, z0, z1, flecha, n=16):
    """Hueco con dintel en arco rebajado: flecha = (b-a)/2 da medio punto. z1 es la clave."""
    w = (b - a) / 2; r = (w * w + flecha * flecha) / (2 * flecha); cz = z1 - r; t = math.asin(min(1, w / r)); return [(a, z0), (b, z0)] + [((a + b) / 2 + r * math.sin(t - 2 * t * i / n), cz + r * math.cos(t - 2 * t * i / n)) for i in range(n + 1)]
