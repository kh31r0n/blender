"""Piezas de la calle: tejas y tejado (Geometry Nodes), ventanas, portal, balcón, farol, bajantes y aceras."""
import math, random
from comun import *


class Fachada:
    """Plano vertical de una casa: origen en el suelo y dirección hacia el punto de fuga x = pf. lado = -1 mira hacia -X."""
    def __init__(s, origen, pf=PF, lado=1):
        s.o = Vector((origen[0], origen[1], 0)); a = math.atan((pf - CX) / F) - GIRO; s.u = Vector((math.sin(a), math.cos(a), 0)); s.n = Vector((math.cos(a), -math.sin(a), 0)) * lado; s.lado = lado
        s.M = Matrix(((s.u.x, 0, s.n.x, s.o.x), (s.u.y, 0, s.n.y, s.o.y), (0, 1, 0, 0), (0, 0, 0, 1)))
        s.C = Matrix(((s.u.x, s.n.x, 0, s.o.x), (s.u.y, s.n.y, 0, s.o.y), (0, 0, 1, 0), (0, 0, 0, 1)))   # (s, fuera, z) -> mundo
    def px(s, x, y, fuera=0.0):
        r = rayo(x, y); o = s.o + s.n * fuera; d = (o.x * s.n.x + o.y * s.n.y) / (r.x * s.n.x + r.y * s.n.y); p = r * d + Vector((0, 0, ALTO)); return (p - o).dot(s.u), p.z
    def p(s, a, fuera, z): return s.C @ Vector((a, fuera, z))
    def caja(s, m, a, b, f0, f1, z0, z1, mt, tono=.5): m.caja((a, f0, z0), (b, f1, z1), mt, s.C, tono)


def arco2(a, b, z0, z1, fl, n=20):
    """Contorno de hueco; con flecha mayor que medio ancho usa un arco peraltado (elipse)."""
    w = (b - a) / 2
    if fl <= 0: return rect(a, b, z0, z1)
    if fl < w * .98: return arco(a, b, z0, z1, fl, n)
    return [(a, z0), (b, z0)] + [((a + b) / 2 + w * math.cos(math.pi * i / n), z1 - fl + fl * math.sin(math.pi * i / n)) for i in range(n + 1)]


def anillo(A, B, Z, a, b, z1, zi):
    """Arco macizo entre dos medios puntos que arrancan en zi, en un solo contorno."""
    return arco2(A, B, zi, Z, Z - zi)[2:] + arco2(a, b, zi, z1, z1 - zi)[2:][::-1]


# ---- tejado de piezas -------------------------------------------------------------------------------------------
def teja(nombre, m, largo=.42, r0=.098, r1=.078, gr=.014, arriba=True):
    """Teja árabe: media caña cónica con grosor. Boca ancha abajo si es cobija, estrecha si es canal."""
    M = Malla(nombre); mi = M._m(m); N, S = 8, 3; an, bn = (r0, r1) if arriba else (r1, r0); sg = 1 if arriba else -1
    for capa in (0, 1):
        for i in range(S + 1):
            t = i / S; r = an + (bn - an) * t - capa * gr
            for j in range(N + 1): a = math.pi * j / N; M.v.append(Vector((r * math.cos(a), largo * t, sg * r * .82 * math.sin(a)))); M.t.append(.5)
    I = lambda c, i, j: c * (S + 1) * (N + 1) + i * (N + 1) + j
    def q(*k): M.cara(list(k) if arriba else list(k)[::-1], mi)
    for i in range(S):
        for j in range(N): q(I(0, i, j), I(0, i, j + 1), I(0, i + 1, j + 1), I(0, i + 1, j)); q(I(1, i, j), I(1, i + 1, j), I(1, i + 1, j + 1), I(1, i, j + 1))
        for j, k in ((0, 1), (N, 0)): x = (I(0, i, j), I(0, i + 1, j), I(1, i + 1, j), I(1, i, j)); q(*(x if k else x[::-1]))
    for j in range(N):
        for i, k in ((0, 1), (S, 0)): x = (I(0, i, j), I(1, i, j), I(1, i, j + 1), I(0, i, j + 1)); q(*(x if k else x[::-1]))
    return M.hecho()


def grupo_tejado():
    g = bpy.data.node_groups.get("Tejado de tejas")
    if g: return g
    g = bpy.data.node_groups.new("Tejado de tejas", "GeometryNodeTree"); g.is_modifier = True; I = g.interface; N = g.nodes; K = g.links
    def soc(n, t, d=None, io="INPUT", lo=None, hi=None):
        k = I.new_socket(n, in_out=io, socket_type=t)
        if d is not None: k.default_value = d
        if lo is not None: k.min_value = lo
        if hi is not None: k.max_value = hi
    soc("Geometry", "NodeSocketGeometry", io="OUTPUT"); soc("Geometry", "NodeSocketGeometry")
    for n, d in (("Ancho", 4.0), ("Faldón", 2.4), ("Paso ancho", .19), ("Paso largo", .33), ("Desorden", .035), ("Corte izquierdo", 0.0), ("Corte derecho", 0.0)): soc(n, "NodeSocketFloat", d, lo=-5 if "Corte" in n else 0)
    soc("Cobija", "NodeSocketObject"); soc("Canal", "NodeSocketObject"); soc("Semilla", "NodeSocketInt", 0)
    e = N.new("NodeGroupInput").outputs; sal = N.new("NodeGroupOutput")
    def mt(op, a, b=None):
        n = N.new("ShaderNodeMath"); n.operation = op
        for v, k in zip((a, b), n.inputs):
            if v is None: continue
            if isinstance(v, (int, float)): k.default_value = v
            else: K.new(v, k)
        return n.outputs[0]
    def vec(x=0, y=0, z=0):
        n = N.new("ShaderNodeCombineXYZ")
        for v, k in zip((x, y, z), n.inputs):
            if isinstance(v, (int, float)): k.default_value = v
            else: K.new(v, k)
        return n.outputs[0]
    nx, ny = mt("ADD", mt("FLOOR", mt("DIVIDE", e["Ancho"], e["Paso ancho"])), 1), mt("ADD", mt("FLOOR", mt("DIVIDE", e["Faldón"], e["Paso largo"])), 1)
    gr = N.new("GeometryNodeMeshGrid"); sx, sy = mt("MULTIPLY", mt("SUBTRACT", nx, 1), e["Paso ancho"]), mt("MULTIPLY", mt("SUBTRACT", ny, 1), e["Paso largo"])
    for v, k in ((sx, "Size X"), (sy, "Size Y"), (nx, "Vertices X"), (ny, "Vertices Y")): K.new(v, gr.inputs[k])
    tr = N.new("GeometryNodeSetPosition"); K.new(gr.outputs[0], tr.inputs["Geometry"]); K.new(vec(mt("DIVIDE", sx, 2), mt("DIVIDE", sy, 2)), tr.inputs["Offset"])
    ps = N.new("GeometryNodeInputPosition"); sp = N.new("ShaderNodeSeparateXYZ"); K.new(ps.outputs[0], sp.inputs[0])
    f = mt("MAXIMUM", mt("LESS_THAN", sp.outputs[0], mt("SUBTRACT", mt("MULTIPLY", sp.outputs[1], e["Corte izquierdo"]), .001)), mt("GREATER_THAN", sp.outputs[0], mt("SUBTRACT", e["Ancho"], mt("MULTIPLY", sp.outputs[1], e["Corte derecho"]))))
    de = N.new("GeometryNodeDeleteGeometry"); K.new(tr.outputs[0], de.inputs["Geometry"]); K.new(f, de.inputs["Selection"]); jo = N.new("GeometryNodeJoinGeometry")
    for i, (o, dx, dz) in enumerate((("Canal", .5, .066), ("Cobija", 0, .072))):
        ob = N.new("GeometryNodeObjectInfo"); K.new(e[o], ob.inputs["Object"]); ob.inputs["As Instance"].default_value = True
        def az(a, b, sem):
            r = N.new("FunctionNodeRandomValue"); r.data_type = "FLOAT_VECTOR"; K.new(a, r.inputs[0]); K.new(b, r.inputs[1]); K.new(mt("ADD", e["Semilla"], sem + 10 * i), r.inputs["Seed"]); return r.outputs[0]
        d = e["Desorden"]; md = mt("MULTIPLY", d, -1); ro = az(vec(mt("ADD", mt("MULTIPLY", md, .5), -.045), md, md), vec(mt("ADD", mt("MULTIPLY", d, .5), -.045), d, d), 1)
        s2 = N.new("GeometryNodeSetPosition"); K.new(de.outputs[0], s2.inputs["Geometry"]); of = N.new("ShaderNodeVectorMath"); K.new(vec(mt("MULTIPLY", e["Paso ancho"], dx), 0, dz), of.inputs[0]); K.new(az(vec(0, md, 0), vec(0, d, mt("MULTIPLY", d, .3)), 2), of.inputs[1]); K.new(of.outputs[0], s2.inputs["Offset"])
        ip = N.new("GeometryNodeInstanceOnPoints"); K.new(s2.outputs[0], ip.inputs["Points"]); K.new(ob.outputs["Geometry"], ip.inputs["Instance"]); K.new(ro, ip.inputs["Rotation"]); es = mt("DIVIDE", e["Paso ancho"], .19); K.new(vec(es, mt("DIVIDE", e["Paso largo"], .33), es), ip.inputs["Scale"])
        st = N.new("GeometryNodeStoreNamedAttribute"); st.data_type = "FLOAT"; st.domain = "INSTANCE"; st.inputs["Name"].default_value = "tono"; r = N.new("FunctionNodeRandomValue"); r.data_type = "FLOAT"; K.new(mt("ADD", e["Semilla"], 5 + 10 * i), [k for k in r.inputs if k.name == "Seed"][0]); K.new([k for k in r.outputs if k.enabled][0], st.inputs["Value"]); K.new(ip.outputs[0], st.inputs["Geometry"]); K.new(st.outputs[0], jo.inputs[0])
    K.new(jo.outputs[0], sal.inputs[0])
    for i, n in enumerate(N): n.location = (i % 9 * 190, -(i // 9) * 240)
    return g


def piezas_teja(m="Teja"):
    n = f"{m} cobija"
    if n not in bpy.data.objects:
        for a, k in ((True, "cobija"), (False, "canal")): o = teja(f"{m} {k}", m, arriba=a); o.hide_render = True; o.location = (0, 0, -50)
    return bpy.data.objects[n], bpy.data.objects[f"{m} canal"]


def tejado(nombre, M, ancho, faldon, mt="Teja", paso=(.19, .33), desorden=.035, cortes=(0, 0), semilla=1, tabla=True):
    """M lleva X al alero, Y hacia la cumbrera y Z fuera del faldón."""
    co, ca = piezas_teja(mt); me = bpy.data.meshes.new(nombre); o = bpy.data.objects.new(nombre, me); bpy.context.scene.collection.objects.link(o); o.matrix_world = M; md = o.modifiers.new("Tejado", "NODES"); md.node_group = grupo_tejado(); ids = {i.name: i.identifier for i in md.node_group.interface.items_tree if i.in_out == "INPUT"}
    for k, v in {"Ancho": ancho, "Faldón": faldon, "Paso ancho": paso[0], "Paso largo": paso[1], "Desorden": desorden, "Corte izquierdo": cortes[0], "Corte derecho": cortes[1], "Cobija": co, "Canal": ca, "Semilla": semilla}.items(): getattr(md.properties.inputs, ids[k]).value = v
    if tabla:
        t = Malla(nombre + " tabla"); k = t._m("Madera oscura"); y = faldon + .1
        for z in (-.035, .0):
            for a, b in ((0, .03), (ancho, .03), (ancho - y * cortes[1], y), (y * cortes[0], y)): t.v.append(M @ Vector((a, b, z))); t.t.append(.5)
        for q in ((3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)): t.cara(list(q), k, suave=False)
        t.hecho()
    return o


def faldon(Fr, a, b, vuelo, z, pend):
    """Matriz de un faldón que baja hacia la calle: alero en (a..b, vuelo, z)."""
    X = Fr.u * Fr.lado; Y = -Fr.n * math.cos(pend) + Vector((0, 0, math.sin(pend))); Z = X.cross(Y); o = Fr.p(a if Fr.lado > 0 else b, vuelo, z); return Matrix((X, Y, Z)).transposed().to_4x4() if False else Matrix(((X.x, Y.x, Z.x, o.x), (X.y, Y.y, Z.y, o.y), (X.z, Y.z, Z.z, o.z), (0, 0, 0, 1)))


def alero(Fr, a, b, vuelo, z, pend, paso=.55, canto=(.10, .13), canalon=False, mt="Madera oscura"):
    """Canecillos que asoman bajo el tejado, con la punta rebajada, y canalón opcional."""
    m = Malla("Alero"); n = max(2, int((b - a) / paso)); t = math.tan(pend)
    for i in range(n + 1):
        s = a + (b - a) * i / n; w, h = canto
        for f0, f1, dz in ((-.3, vuelo * .62, 0), (vuelo * .62, vuelo * .96, h * .35)):
            z0, z1 = z + (vuelo - f0) * t - .04, z + (vuelo - f1) * t - .04; k = len(m.v); mi = m._m(mt)
            for f, zz in ((f0, z0), (f1, z1)):
                for ds, up in ((-w / 2, 0), (w / 2, 0), (w / 2, 1), (-w / 2, 1)): m.v.append(Fr.p(s + ds, f, zz - h * (1 - up) + (dz if not up else 0))); m.t.append(.5)
            for q in ((0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)): m.cara([k + j for j in (q if Fr.lado > 0 else q[::-1])], mi, suave=False)
    Fr.caja(m, a - .1, b + .1, vuelo - .05, vuelo, z - .10, z - .01, mt)
    if canalon: m.tubo([Fr.p(a - .05, vuelo + .06, z - .03), Fr.p(b + .05, vuelo + .06, z - .05)], .062, "Canalón", 10)
    return m.hecho()


# ---- vanos ------------------------------------------------------------------------------------------------------
def ventana(Fr, a, b, z0, z1, fl=.18, borde=.2, tipo="reja", mc="Cal", mm="Madera ventana", hondo=.22, col=None, clave=True, alfeizar=0):
    """Vano con marco de cal, clave, derrame, carpintería y reja. (a, b, z0, z1) es el hueco. Devuelve el contorno para recortar el muro."""
    M = Fr.M; h = arco2(a, b, z0, z1, fl); puerta = tipo.startswith("puerta"); e = borde; ext = arco2(a - e, b + e, z0 - (0 if puerta else e), z1 + e * .95, fl + (.02 if fl else 0)); obs = [placa("Marco", [ext, h], .0, .055, mc, M, col, .008), placa("Derrame", [arco2(a - .05, b + .05, z0 - .05, z1 + .05, fl), h], -hondo, .0, mc, M, col)]
    if clave: c = (a + b) / 2; k = max(.07, (b - a) * .10); obs.append(placa("Clave", [[(c - k * .8, z1 - .01), (c + k * .8, z1 - .01), (c + k, z1 + e * 1.18), (c - k, z1 + e * 1.18)]], .0, .085, mc, M, col, .008))
    m = Malla("Carpintería"); g = -hondo; w = b - a; f = .055
    if tipo in ("reja", "vidriera", "puerta vidriera"):
        obs.append(placa("Vidrio", [arco2(a, b, z0, z1, fl)], g, g + .01, "Vidrio", M, col)); obs.append(placa("Bastidor", [h, arco2(a + f, b - f, z0 + f, z1 - f, fl)], g + .01, g + .07, mm, M, col, .004)); c = (a + b) / 2; Fr.caja(m, c - .05, c + .05, g + .01, g + .075, z0, z1 - .03, mm)
        for q in (a + w * .25, b - w * .25): Fr.caja(m, q - .012, q + .012, g + .01, g + .045, z0, z1 - .05 - fl * .3, mm, .6)
        n = max(2, round((z1 - z0) / .42))
        for i in range(1, n): z = z0 + (z1 - z0) * i / n; Fr.caja(m, a, b, g + .01, g + .05, z - .016, z + .016, mm, .6)
    elif tipo == "persiana":
        obs.append(placa("Fondo", [h], g, g + .02, "Madera oscura", M, col)); obs.append(placa("Bastidor", [h, arco2(a + f, b - f, z0 + f, z1 - f, fl)], g + .02, g + .08, "Madera oscura", M, col, .004)); c = (a + b) / 2; Fr.caja(m, c - .04, c + .04, g + .02, g + .09, z0, z1 - .03, "Madera oscura"); n = int((z1 - z0) / .075)
        for i in range(1, n): z = z0 + (z1 - z0) * i / n; k = len(m.v); m.caja((a + f, 0, -.004), (b - f, .06, .004), "Madera oscura", Fr.C @ Matrix.Translation((0, g + .02, z)) @ Matrix.Rotation(R(-38), 4, "X"), .5)
    else:
        obs.append(placa("Hoja", [h], g, g + .04, mm, M, col)); c = (a + b) / 2; Fr.caja(m, c - .012, c + .012, g + .04, g + .06, z0, z1, mm)
        for q0, q1 in ((a + .07, c - .06), (c + .06, b - .07)):
            for u0, u1 in ((.05, .40), (.46, .92)): obs.append(placa("Panel", [rect(q0, q1, z0 + (z1 - z0) * u0, z0 + (z1 - z0) * u1)], g + .04, g + .065, mm, M, col, .012))
    if tipo == "reja":
        r = .0125; n = max(4, round(w / .15)); q = .0
        for i in range(1, n): s = a + w * i / n; x = abs((s - (a + b) / 2) / (w / 2)); m.tubo([Fr.p(s, q, z0), Fr.p(s, q, z1 - fl * x * x)], r, "Hierro", 6)
        k = max(3, round((z1 - z0) / .33))
        for i in range(k): z = z0 + .12 + (z1 - z0 - .3) * i / (k - 1); m.tubo([Fr.p(a, q + .012, z), Fr.p(b, q + .012, z)], r * 1.1, "Hierro", 6)
    obs.append(m.hecho(col)); return arco2(a - .03, b + .03, z0 - (0 if puerta else .03), z1 + .03, fl)


def portal(Fr, a, b, z0, zi, z1, A, B, Z, col=None):
    """Portal de medio punto: hueco (a, b), imposta zi, clave z1; exterior (A, B) y Z. Con pilastras, puerta de cuarterones y abanico."""
    M = Fr.M; hueco = arco2(a, b, 0, z1, z1 - zi); g = -.32; sal = .07
    placa("Arco", [anillo(A + .06, B - .06, Z, a, b, z1, zi)], 0, sal, "Cal", M, col, .012); placa("Moldura del arco", [anillo(A + .02, B - .02, Z + .04, A + .13, B - .13, Z - .06, zi)], 0, sal + .035, "Cal", M, col, .01)
    placa("Derrame del portal", [arco2(a - .1, b + .1, -.05, z1 + .1, z1 + .1 - zi), hueco], g, .0, "Cal", M, col); c = (a + b) / 2; placa("Clave del portal", [[(c - .10, z1 - .05), (c + .10, z1 - .05), (c + .15, Z + .14), (c - .15, Z + .14)]], 0, sal + .10, "Cal", M, col, .015)
    m = Malla("Pilastras")
    for p, q in ((A + .08, a), (b, B - .08)):
        Fr.caja(m, p, q, -.3, sal, 0, zi, "Cal"); Fr.caja(m, p - .06, q + (.03 if q == a else .06), -.3, sal + .07, 0, .78, "Cal"); Fr.caja(m, p - .03, q + .02, -.3, sal + .04, .78, .84, "Cal")
        for z, h, e in ((zi - .40, .05, .03), (zi - .22, .07, .04), (zi - .15, .06, .08), (zi - .09, .09, .12)): Fr.caja(m, p - e, q + min(e, .06), -.3, sal + e, z, z + h, "Cal")
    m.hecho(col, .012); m = Malla("Puerta"); v = "Puerta verde"; zd = zi - .12; Fr.caja(m, a, b, g - .03, g, z0, zd, v)
    for p, q in ((a, c - .006), (c + .006, b)):
        for u0, u1 in ((p, p + .075), (q - .075, q)): Fr.caja(m, u0, u1, g, g + .05, z0, zd, v)
        for z, h in ((z0, .16), (z0 + (zd - z0) * .40, .12), (zd - .14, .14)): Fr.caja(m, p, q, g, g + .048, z, z + h, v)
        for y0, y1 in ((z0 + .24, z0 + (zd - z0) * .40 - .07), (z0 + (zd - z0) * .40 + .19, zd - .21)): Fr.caja(m, p + .13, q - .13, g, g + .035, y0, y1, v, .6)
    Fr.caja(m, a, b, g, g + .11, zd, zd + .14, v); Fr.caja(m, a, b, g, g + .14, zd + .11, zd + .15, v); zf = zd + .15; ra, rh = (b - a) / 2, z1 - zf; pt = lambda t, k, f=.05: Fr.p(c + ra * k * math.cos(t), g + f, zf + rh * k * math.sin(t))
    for i in range(1, 9): m.tubo([pt(math.pi * i / 9, .12), pt(math.pi * i / 9, .97)], .012, v, 6)
    for k, r in ((.16, .03), (.55, .014), (.95, .035)): m.tubo([pt(math.pi * i / 24, k) for i in range(25)], r, v, 6)
    for s in (c - .05, c + .05): Fr.caja(m, s - .018, s + .018, g + .05, g + .062, z0 + .95, z0 + 1.17, "Hierro")
    m.tubo([Fr.p(c + .05, g + .06, z0 + 1.10), Fr.p(c + .05, g + .12, z0 + 1.10), Fr.p(c + .14, g + .12, z0 + 1.09)], .011, "Latón", 8); m.hecho(col, .008)
    placa("Vidrio del abanico", [arco2(a, b, zd, z1, z1 - zi)], g - .03, g - .01, "Vidrio", M, col); m = Malla("Umbral"); Fr.caja(m, a - .02, b + .02, g - .1, .30, 0, z0 - .06, "Piedra del umbral"); Fr.caja(m, a - .04, b + .04, g - .1, .34, z0 - .06, z0, "Piedra del umbral", .7); m.hecho(col, .012); return arco2(a - .05, b + .05, 0, z1 + .05, z1 + .05 - zi)


def espiral(c, ex, ey, r, v=1.6, fase=0.0, n=26, sg=1):
    """Voluta de forja en el plano (ex, ey)."""
    return [c + (ex * math.cos(fase + sg * 2 * math.pi * v * i / n) + ey * math.sin(fase + sg * 2 * math.pi * v * i / n)) * r * (1 - .82 * i / n) for i in range(n + 1)]


def baranda(m, p, q, alto, paso=.17, r=.0095):
    """Paño de forja entre p y q: barrotes, aros arriba y abajo y volutas en S."""
    p, q = Vector(p), Vector(q); d = q - p; L = d.length; d.normalize(); u = Vector((0, 0, 1)); h = "Hierro"; n = max(2, round(L / paso)); w = L / n
    for z, k in ((0, 1.5), (.16, 1), (alto - .16, 1), (alto, 2.2)): m.tubo([p + u * z, q + u * z], r * k, h, 6)
    for i in range(n + 1): m.tubo([p + d * w * i, p + d * w * i + u * alto], r * (1.9 if i in (0, n) else 1), h, 6)
    for i in range(n):
        c = p + d * w * (i + .5)
        for z in (.08, alto - .08): m.tubo([c + u * z + (d * math.cos(t) + u * math.sin(t)) * w * .40 for t in [2 * math.pi * k / 14 for k in range(15)]], r * .7, h, 5, tapa=False)
        z0, z1 = .16, alto - .16; H = z1 - z0; s = 1 if i % 2 else -1; e = w * .30
        m.tubo(espiral(c + u * (z0 + H * .76), d, u, e, 1.5, -math.pi / 2, sg=s), r * .7, h, 5); m.tubo(espiral(c + u * (z0 + H * .24), d, u, e, 1.5, math.pi / 2, sg=s), r * .7, h, 5); m.tubo([c + u * (z0 + H * .5 + H * .13 * k) + d * e * .5 * s * math.sin(k * math.pi) for k in [-1 + .2 * j for j in range(11)]], r * .7, h, 5)


def balcon(Fr, a, b, vuelo, z0, z1, alto=.98, col=None):
    m = Malla("Losa del balcón"); Fr.caja(m, a, b, -.05, vuelo, z0, z1, "Cal"); Fr.caja(m, a + .04, b - .04, 0, vuelo - .04, z0 - .03, z0, "Cal")
    for i in range(3): s = a + .35 + (b - a - .7) * i / 2; Fr.caja(m, s - .09, s + .09, -.05, vuelo * .62, z0 - .15, z0 - .03, "Madera oscura"); Fr.caja(m, s - .09, s + .09, -.05, vuelo * .34, z0 - .20, z0 - .15, "Madera oscura")
    m.hecho(col, .012); m = Malla("Baranda del balcón"); f = vuelo - .07; z = z1 + .05; A, B = a + .08, b - .06; baranda(m, Fr.p(A, .02, z), Fr.p(A, f, z), alto, .20); baranda(m, Fr.p(A, f, z), Fr.p(B, f, z), alto, .175); baranda(m, Fr.p(B, f, z), Fr.p(B, .02, z), alto, .20)
    for s in (A, B): m.tubo([Fr.p(s, f, z1), Fr.p(s, f, z + alto + .03)], .02, "Hierro", 8); m.torno([(.001, .0), (.03, .02), (.03, .045), (.001, .07)], "Hierro", Fr.p(s, f, z + alto + .02), 10)
    return m.hecho(col)


def farol(Fr, s, z, vuelo=.52, k=1.0, col=None):
    """Farol de forja con brazo; z es la altura del brazo."""
    m = Malla("Farol de pared"); h = "Hierro"; Fr.caja(m, s - .035, s + .035, 0, .03, z - .33 * k, z + .13 * k, h); m.tubo([Fr.p(s, .02, z), Fr.p(s, vuelo, z)], .016, h, 8); m.tubo(espiral(Fr.p(s, .17, z - .10 * k), Fr.n, Vector((0, 0, 1)), .10 * k, 1.3, math.pi / 2, sg=-1), .009, h, 6)
    m.tubo([Fr.p(s, .02, z - .28 * k), Fr.p(s, .14, z - .20 * k), Fr.p(s, .30, z - .05 * k), Fr.p(s, .40, z)], .011, h, 6); c = Fr.p(s, vuelo, z)
    m.torno([(.001, -.10 * k), (.022, -.07 * k), (.012, -.03 * k), (.03, 0), (.018, .04 * k), (.045, .08 * k), (.03, .11 * k), (.085, .15 * k), (.09, .17 * k), (.001, .17 * k)], h, c, 12)
    def cuad(r, zz): return [c + Vector((x * r, y * r, zz * k)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    lo, hi = cuad(.075 * k, .17), cuad(.135 * k, .50); mi = m._m("Vidrio farol"); q = len(m.v); m.v += lo + hi; m.t += [.5] * 8
    for i in range(4): j = (i + 1) % 4; m.cara([q + i, q + j, q + 4 + j, q + 4 + i], mi, suave=False); m.tubo([lo[i], hi[i]], .011 * k, h, 6); m.tubo([hi[i], hi[j]], .013 * k, h, 6); m.tubo([lo[i], lo[j]], .010 * k, h, 6)
    n = len(m.v); mi = m._m(h); te = cuad(.165 * k, .50) + cuad(.10 * k, .60) + cuad(.045 * k, .68); m.v += te; m.t += [.5] * 12
    for r in (0, 4):
        for i in range(4): j = (i + 1) % 4; m.cara([n + r + i, n + r + j, n + r + 4 + j, n + r + 4 + i], mi, suave=False)
    m.cara([n + 3, n + 2, n + 1, n], mi, suave=False); m.torno([(.045 * k, .68 * k), (.05 * k, .70 * k), (.02 * k, .73 * k), (.035 * k, .77 * k), (.012 * k, .81 * k), (.001, .86 * k)], h, c, 10); return m.hecho(col, .004)


def bajante(Fr, s, zt, vuelo, z0=.05, mt="Canalón", r=.05):
    m = Malla("Bajante"); f = .09; m.tubo([Fr.p(s + .55, vuelo, zt), Fr.p(s + .55, vuelo, zt - .14), Fr.p(s + .45, vuelo * .85, zt - .24), Fr.p(s + .1, f + .06, zt - .52), Fr.p(s, f, zt - .66), Fr.p(s, f, z0 + .1), Fr.p(s, f + .12, z0)], r, mt, 10)
    for z in (zt - .9, (zt + z0) / 2, z0 + .5): m.torno([(r * 1.25, -.03), (r * 1.25, .03)], mt, Fr.p(s, f, z), 10)
    return m.hecho()


def losas(nombre, M, L, A, filas, largo, mt, bord=None, alto=.13, r=1, y0=0.0):
    """Acera de losas sueltas (X a lo largo, Y hacia la calzada) con bordillo de piedra."""
    rr = random.Random(r); m = Malla(nombre); w = A / filas; m.caja((y0, 0, -.2), (L, A, -.045), "Bordillo", M)
    for f in range(filas):
        x = y0 - rr.random() * largo
        while x < L: d = largo * rr.uniform(.8, 1.25); h = rr.uniform(-.008, .004); m.caja((max(x, y0), f * w + .008, -.06), (min(L, x + d - .014), (f + 1) * w - .008, h), mt, M, rr.random()); x += d
    if bord:
        x = y0
        while x < L: d = rr.uniform(.6, 1.0); m.caja((x, A + .01, -.2), (min(L, x + d - .015), A + .19, rr.uniform(-.012, .008)), bord, M, rr.random()); x += d
    return m.hecho(None, .012)
