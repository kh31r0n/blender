"""Cabeza anime de adulto: cráneo por perfiles, rasgos proyectados sobre la cara, barba y pelo por mechones.

Coordenadas del reposo del esqueleto, en metros; la cara mira a -Y. «h» es la altura relativa: 0 en el mentón y 1 en la coronilla.
Los rasgos son mallas finas pegadas a la cara, con claves de forma que mandan las propiedades del hueso «cabeza» (ver EXPRESIONES).
"""
import math, random
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
import tema_anime as T
from tema_anime import G, R

Z0, H, YC = 1.448, .247, -.012   # mentón, alto de la cabeza y centro en Y
NUCA, CABEZA = Vector((0, .0, 1.470)), 1.06   # la cabeza crece un poco desde la nuca: proporción de película
OJO, HOJO, IRIS = .0325, .452, (.0092, .0112)   # separación del centro, altura y radios del iris
_t = lambda *p: (np.array([a for a, _ in p], float), np.array([b for _, b in p], float))
ANCHO = _t((-.03, 0), (-.018, .012), (0, .0195), (.03, .0265), (.07, .0350), (.12, .0440), (.18, .0535), (.24, .0612), (.32, .0678), (.42, .0722), (.52, .0742), (.62, .0752), (.72, .0742), (.80, .0705), (.88, .0600), (.94, .0445), (.98, .0265), (1, 0))
FRENTE = _t((-.03, .0700), (-.018, .0830), (0, .0880), (.03, .0905), (.07, .0905), (.11, .0880), (.16, .0885), (.22, .0905), (.30, .0905), (.40, .0895), (.47, .0905), (.54, .0945), (.62, .0955), (.72, .0935), (.80, .0860), (.88, .0690), (.94, .0490), (.98, .0270), (1, .000))
ATRAS = _t((-.03, -.0650), (-.018, -.050), (0, -.040), (.03, -.026), (.07, -.010), (.12, .008), (.18, .028), (.24, .050), (.32, .078), (.42, .096), (.52, .104), (.62, .107), (.72, .104), (.80, .095), (.88, .074), (.94, .051), (.98, .028), (1, .000))
NARIZ = _t((.24, 0), (.272, .0), (.284, .0035), (.300, .0150), (.318, .0205), (.335, .0205), (.36, .0165), (.40, .0110), (.45, .0062), (.50, .0030), (.56, 0), (.60, 0))
NARIZ_A = _t((.24, .012), (.30, .0125), (.33, .0110), (.38, .0080), (.45, .0072), (.56, .010))
BARBA = _t((0, .238), (.004, .252), (.012, .262), (.022, .246), (.030, .214), (.036, .192), (.046, .182), (.058, .198), (.072, .240), (.086, .310), (.098, .42), (.11, .56), (.30, .60))
LINEA_PELO = _t((0, .848), (.015, .845), (.035, .815), (.052, .752), (.064, .660), (.072, .580), (.080, .50), (.090, .43), (.105, .34), (.13, .20), (.30, .05))


def curva(t, x):
    """Interpolación suave y monótona (PCHIP)."""
    X, Y = t; x = np.clip(np.asarray(x, float), X[0], X[-1]); h = np.diff(X); d = np.diff(Y) / h; m = np.zeros_like(Y); m[0], m[-1] = d[0], d[-1]
    for i in range(1, len(X) - 1): m[i] = 0 if d[i - 1] * d[i] <= 0 else 3 * (h[i - 1] + h[i]) / ((2 * h[i] + h[i - 1]) / d[i - 1] + (h[i] + 2 * h[i - 1]) / d[i])
    i = np.clip(np.searchsorted(X, x) - 1, 0, len(h) - 1); s = (x - X[i]) / h[i]
    return (2 * s ** 3 - 3 * s ** 2 + 1) * Y[i] + (s ** 3 - 2 * s ** 2 + s) * h[i] * m[i] + (-2 * s ** 3 + 3 * s ** 2) * Y[i + 1] + (s ** 3 - s ** 2) * h[i] * m[i + 1]


def paso(x, a, b): s = np.clip((x - a) / (b - a), 0, 1); return s * s * (3 - 2 * s)
def campana(x, c, s): return np.exp(-((x - c) / s) ** 2)


def craneo(nc=168, nf=150):
    """Malla de la cabeza con los campos barba, pelo y rubor en atributos (metros o 0-1)."""
    f = np.linspace(0, 1, nf); h = -.03 + 1.03 * (.72 * f + .28 * (1 - np.cos(math.pi * f)) / 2); u = np.linspace(-1, 1, nc, endpoint=False); th = math.pi * (.62 * u + .38 * u ** 3)   # más densa delante; 0 = frente
    Hh, TT = np.meshgrid(h, th, indexing="ij"); w, fr, at = curva(ANCHO, Hh), curva(FRENTE, Hh), curva(ATRAS, Hh); c, s = np.cos(TT), np.sin(TT); cy, ry = (at - fr) / 2, (fr + at) / 2
    n = 2.25 + .35 * paso(Hh, .30, .10); sg = lambda a, e: np.sign(a) * np.abs(a) ** (2 / e); x = w * sg(s, n); y = cy - ry * sg(c, n); delante = paso(c, .15, .55); arco = np.abs(TT) * .076
    # rasgos en relieve: solo empujan hacia delante o hacia dentro
    y -= delante * curva(NARIZ, Hh) * np.exp(-np.abs(x / curva(NARIZ_A, Hh)) ** 2.2); y -= delante * .0030 * campana(np.abs(x), .0098, .0050) * campana(Hh, .305, .022)   # nariz y aletas
    y += delante * .0062 * campana(np.abs(x), OJO, .0165) * campana(Hh, .447, .050); y -= delante * .0022 * campana(np.abs(x), .030, .022) * campana(Hh, .545, .035); y -= delante * .0022 * campana(np.abs(x), .042, .016) * campana(Hh, .345, .06)
    y -= delante * .0024 * campana(x, 0, .017) * campana(Hh, .192, .030); y += delante * .0022 * campana(x, 0, .014) * campana(Hh, .128, .020)
    hueco = (np.sqrt((np.abs(TT) * .076 / .0225) ** 2 + ((Hh - .1735) / .0285) ** 2) - 1) * .0080; barba = np.minimum((curva(BARBA, arco) - Hh) * H, hueco); pelo = (Hh - curva(LINEA_PELO, arco)) * H
    z = Z0 + Hh * H; P = np.stack([x, y + YC, z], -1)
    # normales por diferencias para dar volumen a la barba y al casco de pelo
    du = np.roll(P, -1, 1) - np.roll(P, 1, 1); dv = np.gradient(P, axis=0); N = np.cross(du, dv); N /= np.maximum(np.linalg.norm(N, axis=-1, keepdims=True), 1e-9)
    vol = .0058 * paso(barba, 0, .011) * (1 + .9 * paso(c, .5, .95) * paso(Hh, .13, .0)) * paso(Hh, .62, .30) + .0075 * paso(pelo, 0, .016) + .0085 * paso(pelo, 0, .010) * paso(Hh, .78, .93) * (1 - .55 * campana(x, 0, .0045)); P = P + N * vol[..., None]
    v = P.reshape(-1, 3); k = np.arange(nf * nc).reshape(nf, nc); q = np.stack([k[:-1], np.roll(k, -1, 1)[:-1], np.roll(k, -1, 1)[1:], k[1:]], -1).reshape(-1, 4)
    me = bpy.data.meshes.new("Cabeza"); me.from_pydata(v.tolist(), [], q.tolist() + [k[0][::-1].tolist(), k[-1].tolist()]); me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    rub = campana(np.abs(x), .043, .013) * campana(Hh, .335, .045) * delante + .55 * campana(x, 0, .011) * campana(Hh, .315, .025) * delante
    for n_, a in (("barba", barba), ("pelo", pelo), ("rubor", rub), ("arco", TT * .076), ("alto", Hh)): me.attributes.new(n_, "FLOAT", "POINT").data.foreach_set("value", a.ravel().astype(np.float32))
    o = bpy.data.objects.new("Cabeza", me); bpy.context.scene.collection.objects.link(o); return o


def material_cara(piel="Durazno", pelo="Caoba"):
    """Piel, barba y casco de pelo en un material: los bordes salen de los campos de la malla, rotos en hebras."""
    m = bpy.data.materials.new("Cara"); g = G(arbol=m.node_tree); at = lambda n: g.n("ShaderNodeAttribute", attribute_name=n).outputs["Fac"]
    p = T.nodo_figura(g, piel, **AJ_PIEL)["Color"]; p = g.mezcla(g.por(at("rubor"), .15), p, T.tono("Coral"), modo="MULTIPLY"); b = T.nodo_figura(g, pelo, **AJ_BARBA)["Color"]
    he = g.resta(g.ruido(g.vec(g.por(at("arco"), 260), g.por(at("alto"), 9), 0), 16), .5); ba = g.suma(at("barba"), g.por(he, .0050)); pe = g.suma(at("pelo"), g.por(he, .0060))
    som = g.por(g.rampa(ba, -.0065, .0005), .55); c = g.mezcla(som, p, T.tono(piel, "Medio"), modo="MULTIPLY"); c = g.mezcla(g.rampa(g.m("MAXIMUM", ba, pe), -.0003, .0003), c, b); T._sale(g, c); m["gama"] = f"{piel}, {pelo}, Coral"; m.diffuse_color = T.lin_de(piel); return m


AJ_PIEL = dict(Umbral=.21, Suavidad=.030, Pincel=.05, Mancha=.03, Contacto=.45, Radio=.05, Brillo_alto=1.08, Fuerza_del_brillo=.35, Rebote=.10, Escala=16.0)
AJ_BARBA = dict(Umbral=.30, Suavidad=.05, Pincel=.35, Mancha=.12, Contacto=.35, Radio=.03, Brillo_alto=1.0, Fuerza_del_brillo=.18, Escala=60.0)
AJ_PELO = dict(Umbral=.34, Suavidad=.030, Pincel=.06, Mancha=.06, Contacto=.55, Radio=.03, Brillo_alto=.98, Fuerza_del_brillo=.42, Escala=22.0)


def material_pelo(nombre, color, vetas=.34, **aj):
    """Pelo pintado: las vetas siguen cada mechón (UV) y rompen el corte de luz en trazos."""
    m = bpy.data.materials.new(nombre); g = G(arbol=m.node_tree); u, v, _ = g.xyz(g.n("ShaderNodeUVMap").outputs[0]); p = g.xyz(g.n("ShaderNodeTexCoord").outputs["Object"]); az = g.suma(g.por(p[0], 7), g.por(p[1], 5))
    r = g.suma(g.por(g.resta(g.ruido(g.vec(g.suma(g.por(u, 26), az), g.por(v, 2.2), 0), 1), .5), .7), g.por(g.resta(g.ruido(g.vec(g.suma(g.por(u, 61), az), g.por(v, 4.0), 0), 1), .5), .3)); o = T.nodo_figura(g, color, **aj); n = o["Color"].node; g.con(g.por(r, vetas * 2), n.inputs["Luz extra"]); T._sale(g, o["Color"]); m.diffuse_color = T.lin_de(color); m["gama"] = color; return m


# ---- rasgos pegados a la cara -----------------------------------------------------------------------------------
class Cara:
    """Proyecta de frente puntos (x, h) sobre la cara."""
    def __init__(s, o): s.b = BVHTree.FromPolygons([v.co for v in o.data.vertices], [p.vertices for p in o.data.polygons]); s.r = None
    def __call__(s, x, h, sal=.0008):
        z = Z0 + h * H; p, n, _, _ = s.b.ray_cast(Vector((x, -.5, z)), Vector((0, 1, 0))); return p + Vector((0, -1, 0)) * sal if p else Vector((x, YC, z))


def tira(nombre, cara, curvas, mat, sal=.0008, filas=2, lado=1, claves=None):
    """Banda entre una curva superior y otra inferior: listas de (x, h). claves: {nombre: (superior, inferior)}."""
    def pts(c): a, b = c; return [cara(lado * (p[0] + (q[0] - p[0]) * j / filas), p[1] + (q[1] - p[1]) * j / filas, sal) for p, q in zip(a, b) for j in range(filas + 1)]
    n = len(curvas[0]); w = filas + 1; f = [(i * w + j, i * w + j + 1, (i + 1) * w + j + 1, (i + 1) * w + j)[::lado] for i in range(n - 1) for j in range(filas)]
    me = bpy.data.meshes.new(nombre); me.from_pydata([tuple(p) for p in pts(curvas)], [], f); uv = me.uv_layers.new(name="UV")
    for p in me.polygons:
        p.use_smooth = True
        for li, vi in zip(p.loop_indices, p.vertices): uv.data[li].uv = ((vi // w) / (n - 1), 1 - (vi % w) / filas)
    o = bpy.data.objects.new(nombre, me); bpy.context.scene.collection.objects.link(o); me.materials.append(mat); o.visible_shadow = False
    if claves:
        o.shape_key_add(name="Base")
        for k, c in claves.items():
            q = o.shape_key_add(name=k); q.value = 0
            for d, p in zip(q.data, pts(c)): d.co = p
    return o


def _parpado(ab_s=1.0, ab_i=1.0, alegre=0.0, n=19):
    """Curvas del ojo izquierdo (x, h): superior e inferior. ab_s y ab_i abren cada párpado; alegre los curva en arco."""
    s = np.linspace(-1, 1, n); x = OJO + .0175 * s; esq = -.0030 + .0012 * s; a = 1 - np.abs(s) ** 2.3; sup = esq + a * (.0092 * ab_s) * (1 - .10 * s) + a * (.0108 * alegre); inf = esq - a * (.0072 * ab_i) * (1 + .16 * s) + a * .0108 * alegre
    if ab_s <= .1: inf = np.minimum(inf, sup - .0001)
    return [(a_, HOJO + b_ / H) for a_, b_ in zip(x, sup)], [(a_, HOJO + b_ / H) for a_, b_ in zip(x, inf)]


def _pestana(sup, k=1.0):
    n = len(sup); s = np.linspace(-1, 1, n); g = (.0012 + .0022 * paso(s, -1, .35)) * k * (1 - .55 * paso(s, .75, 1)); cola = .0030 * paso(s, .72, 1); a = [(x + c, h + (q + .35 * c) / H) for (x, h), q, c in zip(sup, g, cola)]; b = [(x + c * .9, h - (.0004 + .25 * c) / H) for (x, h), c in zip(sup, cola)]; return a, b


def _linea(p, g): return [(x, h + t / H) for (x, h), t in zip(p, g)], [(x, h - t / H) for (x, h), t in zip(p, g)]


def _ceja(sube=0.0, dentro=0.0, n=27):
    s = np.linspace(0, 1, n); x = .0125 + .0445 * s; h = .5340 + .028 * np.sin(math.pi * np.clip(s * .80 + .02, 0, 1)) - .018 * s + sube / H + dentro * (1 - s) ** 1.4 / H; g = (.0036 * (1 - s) ** .55 + .0004) * np.sqrt(np.clip(s / .10, .02, 1)); return [(a, b + c / H) for a, b, c in zip(x, h, g)], [(a, b - c * 1.05 / H) for a, b, c in zip(x, h, g)]


def _boca(abre=0.0, ancho=1.0, sonrie=.0016, n=17, redonda=0.0):
    s = np.linspace(-1, 1, n); x = .0185 * ancho * s; c = 1 - np.abs(s) ** (2.4 - .4 * redonda); base = sonrie * np.abs(s) ** 1.8 - .0004 * campana(s, 0, .3); sup = base + c * abre * .22 + .0008 * (1 - .70 * np.abs(s)); inf = base - c * abre * .78 - .0006 * (1 - .75 * np.abs(s)); return [(a, .186 + b / H) for a, b in zip(x, sup)], [(a, .186 + b / H) for a, b in zip(x, inf)]


def material_ojo(lado, iris="Barro viejo"):
    """Blanco del ojo con iris, pupila, brillo y sombra del párpado. El iris sigue a «mirada_x» y «mirada_y» (-1 a 1)."""
    m = bpy.data.materials.new(f"Ojo {'L' if lado > 0 else 'R'}"); g = G(arbol=m.node_tree); x, _, z = g.xyz(g.n("ShaderNodeTexCoord").outputs["Object"]); ob = lambda n: g.n("ShaderNodeAttribute", attribute_type="OBJECT", attribute_name=n).outputs["Fac"]
    ex, ez = g.resta(x, g.suma(lado * OJO * .985, g.por(ob("mirada_x"), .0070))), g.resta(z, g.suma(Z0 + H * HOJO + .0006, g.por(ob("mirada_y"), .0045))); v = g.xyz(g.n("ShaderNodeUVMap").outputs[0])[1]
    r = lambda cx, cz, rx, rz: g.vm("LENGTH", g.vec(g.m("DIVIDE", g.resta(ex, cx), rx), g.m("DIVIDE", g.resta(ez, cz), rz), 0)); dentro = lambda q, b=.05: g.rampa(q, 1 + b, 1 - b)
    c = g.mezcla(g.rampa(v, .45, .80), T.tono("Crema cálida"), T.tono("Lavanda clara", "Medio")); q = r(0, 0, *IRIS); arriba = g.rampa(ez, -.006, .007)
    ir = g.mezcla(arriba, T.tono("Barro viejo"), T.tono("Barro viejo", "Sombra")); ir = g.mezcla(g.rampa(g.m("ABSOLUTE", g.resta(q, .92)), .13, .05), ir, T.tono("Caoba", "Sombra")); ir = g.mezcla(dentro(r(0, -.0056, .0048, .0032), .35), ir, T.tono("Barro")); ir = g.mezcla(dentro(r(0, .0004, .0040, .0050), .10), ir, T.tono("Caoba", "Sombra", .55)); ir = g.mezcla(g.por(g.rampa(v, .70, .92), .55), ir, T.tono("Caoba", "Sombra", .5))
    c = g.mezcla(dentro(q), c, ir); c = g.mezcla(dentro(r(-.0034, .0042, .0026, .0030), .10), c, T.tono("Nieve lila")); c = g.mezcla(g.por(dentro(r(.0036, -.0048, .0014, .0015), .2), .75), c, T.tono("Crema cálida")); T._sale(g, c); m["gama"] = "Crema cálida, Lavanda clara, Barro, Barro viejo, Caoba, Nieve lila"; return m


def material_boca():
    m = bpy.data.materials.new("Boca"); g = G(arbol=m.node_tree); u, v, _ = g.xyz(g.n("ShaderNodeUVMap").outputs[0]); ab = g.rampa(g.n("ShaderNodeAttribute", attribute_type="OBJECT", attribute_name="abierta").outputs["Fac"], .10, .35); c = T.tono("Granate", "Sombra", .55)
    c = g.mezcla(g.por(ab, g.rampa(v, .36, .26)), c, T.tono("Granate", "Medio")); c = g.mezcla(g.por(ab, g.por(g.rampa(v, .70, .74), g.rampa(g.m("ABSOLUTE", g.resta(u, .5)), .40, .36))), c, T.tono("Crema cálida")); bo = g.m("MINIMUM", v, g.resta(1, v)); c = g.mezcla(g.m("MAXIMUM", g.rampa(bo, .10, .05), g.resta(1, ab)), c, T.tono("Tronco rojizo", "Sombra", .7)); T._sale(g, c); m["gama"] = "Granate, Crema cálida, Tronco rojizo"; return m


EXPRESIONES = {   # propiedad del hueso «cabeza» -> (mínimo, máximo, descripción)
    "parpadeo": (0, 1, "Cierra los ojos"), "ojos_alegres": (0, 1, "Ojos en arco, sonriendo"), "ojos_abiertos": (0, 1, "Sorpresa"), "mirada_x": (-1, 1, "Mirada a los lados (+ hacia la izquierda del personaje)"), "mirada_y": (-1, 1, "Mirada arriba y abajo"),
    "cejas_arriba": (0, 1, "Cejas altas"), "cejas_compasion": (0, 1, "Sube el interior de las cejas"), "cejas_firmes": (0, 1, "Baja el interior de las cejas"), "sonrisa": (0, 1, "Sonrisa"), "tristeza": (0, 1, "Comisuras hacia abajo"),
    "boca_A": (0, 1, "Boca abierta"), "boca_E": (0, 1, "Boca ancha"), "boca_O": (0, 1, "Boca redonda"), "boca_U": (0, 1, "Labios juntos")}


def rasgos(cab):
    cara = Cara(cab); os_ = []; linea = T.plano("Trazo de la cara", "Caoba", "Sombra", .75); suave = T.plano("Trazo suave", "Tronco rojizo", "Medio"); pelo = T.plano("Cejas", "Caoba", "Medio", .85)
    ojo = {"Base": _parpado(), "parpadeo": _parpado(-.42, .60), "ojos_alegres": _parpado(-.55, .72, .95), "ojos_abiertos": _parpado(1.16, 1.10)}; op = {k: v for k, v in ojo.items() if k != "Base"}
    for L, s in (("L", 1), ("R", -1)):
        os_ += [tira(f"Ojo.{L}", cara, ojo["Base"], material_ojo(s), .0010, 4, s, op), tira(f"Pestaña.{L}", cara, _pestana(ojo["Base"][0]), linea, .0022, 2, s, {k: _pestana(v[0]) for k, v in op.items()})]
        def pliegue(sup, d=.0046): q = [(x + .0008, h + (d - .0012 * abs(i / (len(sup) - 1) - .55)) / H) for i, (x, h) in enumerate(sup)][3:-1]; return _linea(q, .00042 * np.sin(np.linspace(.15, 3.0, len(q))) + .00004)
        def bajo(inf): q = inf[7:-1]; return _linea(q, .00050 * np.sin(np.linspace(.1, 2.6, len(q))) + .00004)
        os_ += [tira(f"Pliegue del ojo.{L}", cara, pliegue(ojo["Base"][0]), suave, .0010, 1, s, {k: pliegue(v[0], .0046 if k != "parpadeo" else .0095) for k, v in op.items()}), tira(f"Párpado inferior.{L}", cara, bajo(ojo["Base"][1]), linea, .0016, 1, s, {k: bajo(v[1]) for k, v in op.items()})]
        os_.append(tira(f"Ceja.{L}", cara, _ceja(), pelo, .0016, 2, s, {"cejas_arriba": _ceja(.0058, .0), "cejas_compasion": _ceja(.0012, .0052), "cejas_firmes": _ceja(-.0026, -.0040)}))
        q = [(.0036 + .0066 * t, .2835 + .010 * math.sin(math.pi * min(1, t * 1.15)) - .003 * t) for t in np.linspace(0, 1, 7)]; os_.append(tira(f"Nariz.{L}", cara, _linea(q, .00065 * np.sin(np.linspace(.3, 2.9, 7))), suave, .0012, 1, s))
    os_.append(tira("Boca", cara, _boca(), material_boca(), .0016, 6, 1, {"sonrisa": _boca(.0024, 1.30, .0078), "tristeza": _boca(0, .92, -.0024), "boca_A": _boca(.0150, .95, .0010), "boca_E": _boca(.0072, 1.12, .0026), "boca_O": _boca(.0125, .58, .0, redonda=1), "boca_U": _boca(.0042, .42, .0, redonda=1)}))
    q = [(.0088 * t, .1475 - .003 * (1 - t * t)) for t in np.linspace(-1, 1, 9)]; os_.append(tira("Labio inferior", cara, _linea(q, .00055 * np.sin(np.linspace(.25, 2.9, 9))), suave, .0012, 1, 1)); return os_


def controlar(r, os_):
    """Propiedades del hueso «cabeza» -> claves de forma y mirada."""
    hb = r.pose.bones["cabeza"]
    for k, (a, b, d) in EXPRESIONES.items(): hb[k] = 0.0; hb.id_properties_ui(k).update(min=a, max=b, soft_min=a, soft_max=b, description=d)
    def manda(dr, k, e="v"): dr = dr.driver; dr.type = "SCRIPTED"; v = dr.variables.new(); v.name = "v"; v.targets[0].id = r; v.targets[0].data_path = f'pose.bones["cabeza"]["{k}"]'; dr.expression = e
    for o in os_:
        ks = o.data.shape_keys
        if ks:
            for q in ks.key_blocks[1:]: manda(q.driver_add("value"), q.name)
        if o.name.startswith("Ojo"):
            for k in ("mirada_x", "mirada_y"): o[k] = 0.0; manda(o.driver_add(f'["{k}"]'), k)
        if o.name == "Boca":
            o["abierta"] = 0.0; dr = o.driver_add('["abierta"]').driver; dr.type = "SCRIPTED"
            for n in "AEO": v = dr.variables.new(); v.name = n; v.targets[0].id = r; v.targets[0].data_path = f'pose.bones["cabeza"]["boca_{n}"]'
            dr.expression = "A + E + O"


# ---- pelo -------------------------------------------------------------------------------------------------------
class Mechones:
    def __init__(s): s.v = []; s.f = []; s.uv = []; s.g = []
    def pon(s, pts, ancho, grosor, fuera, n=16, sec=8, giro=0.0, punta=.55):
        """Mechón con sección de lente por una curva; fuera(p) es la normal de la cabeza en p. Acaba en punta."""
        P = catmull(pts, n); k = len(s.v)
        for i, p in enumerate(P):
            t = i / n; d = (P[min(i + 1, n)] - P[max(i - 1, 0)]).normalized(); nr = fuera(p); nr = (nr - d * nr.dot(d)).normalized(); la = d.cross(nr); a = giro * t; nr, la = nr * math.cos(a) + la * math.sin(a), la * math.cos(a) - nr * math.sin(a)
            w = (.45 + .55 * float(paso(t, 0, .22))) * (1 - max(0.0, (t - punta) / (1 - punta)) ** 1.7); w = max(w, .004); al = ancho * w / 2; gr = grosor * w ** .6 / 2
            for j in range(sec): b = 2 * math.pi * j / sec; c, e = math.cos(b), math.sin(b); s.v.append(p + la * al * c + nr * (gr * e * (1.0 if e > 0 else .6) - .10 * al * c * c)); s.g.append(w)
            if i:
                for j in range(sec): q = (j + 1) % sec; s.f.append((k + (i - 1) * sec + j, k + (i - 1) * sec + q, k + i * sec + q, k + i * sec + j)); s.uv += [(j / sec, (i - 1) / n), ((j + 1) / sec, (i - 1) / n), ((j + 1) / sec, t), (j / sec, t)]
        for fin, inv in ((k, True), (k + n * sec, False)): s.f.append(tuple(range(fin, fin + sec))[::-1 if inv else 1]); s.uv += [(.5, 0 if inv else 1)] * sec
    def hecho(s, nombre, mat):
        me = bpy.data.meshes.new(nombre); me.from_pydata([tuple(v) for v in s.v], [], s.f); me.polygons.foreach_set("use_smooth", [True] * len(s.f)); me.uv_layers.new(name="UV").data.foreach_set("uv", [c for q in s.uv for c in q]); o = bpy.data.objects.new(nombre, me); bpy.context.scene.collection.objects.link(o); me.materials.append(mat); g = o.vertex_groups.new(name="linea")
        for i, w in enumerate(s.g): g.add([i], min(1, .25 + w), "REPLACE")
        import bmesh; b = bmesh.new(); b.from_mesh(me); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(me); b.free(); return o


def catmull(pts, n):
    p = [Vector(q) for q in pts]; p = [p[0] * 2 - p[1]] + p + [p[-1] * 2 - p[-2]]; m = len(p) - 3; out = []
    for i in range(n + 1):
        x = min(i / n * m, m - 1e-6); k = int(x); t = x - k; a, b, c, d = p[k:k + 4]; out.append(.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return out


def sup(az, h, sal=0.0):
    """Punto del cráneo en el azimut az (0 = frente, + izquierda del personaje) y altura h, separado «sal» metros."""
    w, f, a = (float(curva(t, h)) for t in (ANCHO, FRENTE, ATRAS)); cy, ry = (a - f) / 2, (a + f) / 2; w += sal; ry += sal; q = lambda v: math.copysign(abs(v) ** (2 / 2.25), v); return Vector((w * q(math.sin(az)), YC + cy - ry * q(math.cos(az)), Z0 + h * H + sal * float(paso(h, .7, 1.0))))


def fuera(p): c = Vector((0, YC + .010, max(min(p.z, Z0 + .60 * H), Z0 - .1))); return (p - c).normalized()


def raya(t, sal=.006):
    """Raya en medio: de la línea del pelo (t = 0) a la coronilla y un poco hacia atrás (t = 1)."""
    return sup(0, .838 + .162 * min(1, t / .55), sal) if t < .55 else sup(math.pi, 1 - .10 * (t - .55) / .45, sal)


def pelo(mat, semilla=4):
    """Melena ondulada con raya en medio hasta los hombros: mechones anchos que salen de la raya, cubren las orejas y caen."""
    rr = random.Random(semilla); M = Mechones(); u = rr.uniform; suelo = Z0 - .072
    def cae(s, t, az, sal, an, gr, fin, onda, fase, abre=0.0, punta=.55, giro=0.0, n=34):
        fr = float(paso(t, .25, 0)); ra = raya(min(1, t * 1.2), sal - .0060); ra.x = s * .0020; a = s * az; g = lambda q, h, e=0.0: sup(a * q, h, sal + e)
        pts = [ra, g(.50 + .42 * t, .955 - .082 * fr, .003), g(.84 + .13 * t, .84 - .045 * fr, .004), g(1.0, .66, .003), g(1.02, .48, .002), g(1.02, .34, .000)]
        b = pts[-1].copy(); ab = Vector((b.x, (b.y - YC - .02), 0)).normalized(); onda *= 1 - .45 * fr; la = Vector((-ab.y, ab.x, 0)) * s
        for i, z in enumerate((Z0 + .20 * H, Z0 + .06 * H, Z0 - .06 * H, fin)):
            w = onda * (.5 + .5 * i / 3) * math.sin(fase + i * 1.75); pts.append(Vector((b.x, b.y, z)) + la * w + ab * ((-.002, -.004, .000, .013)[i] + abre * i / 3 + w * .3))
        M.pon(pts, an * (1 - .15 * fr), gr, fuera, n, 12, giro, punta)
    for sal, cuantos, an, gr, corto in ((.0045, 9, .054, .014, 0), (.0095, 8, .047, .014, .012), (.0140, 6, .030, .011, .020)):
        for s in (1, -1):
            for i in range(cuantos):
                t = (i + (.0 if sal != .0095 else .45) + u(-.10, .10)) / (cuantos - .55); t = max(0, min(1, t)); cae(s, t, R(61 + 115 * t), sal + u(-.0008, .0008), an * u(.88, 1.15), gr, suelo - .016 * t + corto + u(-.018, .014), .0115, 1.1 + 2.2 * t + u(-.4, .4), u(-.002, .006), u(.50, .62), s * u(-.2, .2))
    # hebras sueltas, que dan aire a la silueta
    for s, t, sal, fin in ((1, .02, .0150, .010), (-1, .04, .0155, .004), (1, .30, .0185, -.012), (-1, .34, .0185, -.004), (1, .62, .0180, -.02), (-1, .66, .0185, -.012), (1, .9, .0180, -.02), (-1, .92, .0180, -.026)): cae(s, t, R(61 + 115 * t), sal, .013, .007, suelo + fin, .014, 1.6 + 2 * t, .006, .4)
    for s, az, h1 in ((1, 45, .50), (-1, 47, .44)):   # dos mechones finos en las sienes
        a = R(az) * s; ra = raya(.0, .006); ra.x = -s * .006; M.pon([ra, sup(a * .55, .905, .011), sup(a * .95, .80, .011), sup(a * 1.18, .64, .009), sup(a * 1.22, h1, .009), sup(a * 1.10, h1 - .12, .011)], .0105, .006, fuera, 20, 8, 0, .35)
    return M.hecho("Pelo", mat)


def barba(mat, cab, semilla=9):
    """Puntas de la barba y bigote: mechones cortos que rompen la silueta."""
    rr = random.Random(semilla); M = Mechones(); u = rr.uniform
    for fila, (h, n, lar, an) in enumerate(((.030, 13, .021, .0125), (.002, 9, .025, .0135))):
        for i in range(n):
            t = (i + .5 * (fila % 2)) / (n - 1) * 2 - 1; az = t * R(74 - 16 * fila); hh = h + .15 * abs(t) ** 2.2 * (1 - .3 * fila); p = sup(az, max(hh, -.012), .0045); d = Vector((-p.x * .28, .16 * abs(t) - .10, -1)).normalized(); l = lar * (1 - .45 * abs(t)) * u(.85, 1.15); fu = Vector((p.x, p.y - YC, 0)).normalized(); M.pon([p + Vector((0, 0, .012)) - fu * .0045, p - fu * .0010, p + d * l * .6 + fu * .0004, p + d * l], an * u(.9, 1.1), .0062, fuera, 8, 8, 0, .30)
    cara = Cara(cab)
    for s in (1, -1):
        for a, b, c, e, an in (((-.0045, .243), (.0085, .250), (.0215, .224), (.0310, .166), .0100), ((-.0040, .232), (.007, .235), (.0180, .214), (.0270, .176), .0080)):
            M.pon([cara(s * x, h, .0022 + .0010 * (i == 1)) for i, (x, h) in enumerate((a, b, c, e))], an, .0042, lambda p: Vector((p.x * 6, -1, 0)).normalized(), 12, 8, 0, .45)
    return M.hecho("Barba", mat)


def construir(r=None, piel="Durazno", color_pelo="Caoba"):
    c = craneo(); c.data.materials.append(material_cara(piel, color_pelo)); T.linea(c, "Tronco rojizo", .0011, .7); os_ = rasgos(c); mp = material_pelo("Pelo", color_pelo, **AJ_PELO); mb = material_pelo("Barba", color_pelo, .18, **AJ_BARBA); p = pelo(mp); b = barba(mb, c)
    for o in (p, b): m = o.modifiers.new("Suave", "SUBSURF"); m.levels = m.render_levels = 1; T.linea(o, "Caoba", .0009 if o is p else .0005, .62, "linea")
    todo = [c, p, b, *os_]
    if r:
        controlar(r, os_); M = r.matrix_world @ r.data.bones["cabeza"].matrix_local @ Matrix.Translation((0, r.data.bones["cabeza"].length, 0))
        for o in todo: o.parent = r; o.parent_type = "BONE"; o.parent_bone = "cabeza"; o.matrix_parent_inverse = M.inverted(); o.matrix_basis = Matrix.Translation(NUCA) @ Matrix.Scale(CABEZA, 4) @ Matrix.Translation(-NUCA)
    return todo
