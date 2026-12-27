"""Herramientas para hacer las prendas y los objetos de los romanos: mallas con su UV, pesos tomados del cuerpo, dibujo de pliegues y metales.

Todo se construye en el reposo del esqueleto, que es la postura de la hoja «cuerpo» (cuerpo_atletico.py). Metros; mira a -Y; su izquierda es +X.
"""
import math
import papel as L, colores_romanos
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
import acabado as A, pintar as P, tema_anime as T, cuerpo_atletico as CU
from cabeza import catmull, curva, paso, campana
from tema_anime import G

LINEA = .0024
t_ = lambda *p: (np.array([a for a, _ in p], float), np.array([b for _, b in p], float))
un = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


class Cuerpo:
    """El cuerpo desnudo en reposo: malla fina, árbol, pesos por hueso y huesos."""
    def __init__(s, o, r):
        s.o, s.r = o, r; v = [(m, m.show_viewport) for m in o.modifiers]
        for m, _ in v: m.show_viewport = m.type == "SUBSURF"
        bpy.context.view_layer.update(); s.P, s.N, s.tri, _ = P.evaluada(o, None)
        for m, k in v: m.show_viewport = k
        s.W0, s.n = CU.pesos(o); s.P0 = CU.leer(o); s.kd = KDTree(len(s.P0)); [s.kd.insert(p, i) for i, p in enumerate(s.P0)]; s.kd.balance(); s.b = np.array([CU.base_de(x) for x in s.n]); s.br0 = s.W0[:, np.isin(s.b, CU.BRAZO)].sum(1); s.J = {b.name: (np.array(b.head_local), np.array(b.tail_local)) for b in r.data.bones}; X = s.pesos(s.P, 3); s.br = X[:, np.isin(s.b, CU.BRAZO)].sum(1); q = s.br[s.tri].max(1) < .5; s.torso = BVHTree.FromPolygons([Vector(p) for p in s.P], [tuple(int(i) for i in t) for t in s.tri[q]]); s.todo = BVHTree.FromPolygons([Vector(p) for p in s.P], [tuple(int(i) for i in t) for t in s.tri])
    def pesos(s, V, k=6):
        """Pesos de los huesos en los puntos V: los de los vértices del cuerpo más cercanos."""
        W = np.zeros((len(V), len(s.n)))
        for i, p in enumerate(V):
            q = s.kd.find_n(Vector(p), k); w = np.array([1 / (d + .004) for _, _, d in q]); W[i] = (s.W0[[j for _, j, _ in q]] * w[:, None]).sum(0) / w.sum()
        return W
    def dic(s, W): return {n: W[:, i] for i, n in enumerate(s.n) if W[:, i].max() > 1e-3}


# ---- mallas ------------------------------------------------------------------------------------------------------------------
def objeto(nombre, V, F, uv=None, duro=False):
    """uv: por vértice (n, 2) o por esquina de cara (lista de listas)."""
    me = bpy.data.meshes.new(nombre); me.from_pydata(np.asarray(V, float).tolist(), [], [tuple(int(i) for i in f) for f in F]); me.polygons.foreach_set("use_smooth", [not duro] * len(F)); o = bpy.data.objects.new(nombre, me); bpy.context.scene.collection.objects.link(o)
    if uv is not None:
        c = me.uv_layers.new(name="UV"); q = np.array([x for f, a in zip(F, uv) for x in a] if isinstance(uv, list) else [uv[i] for f in F for i in f], np.float32); c.data.foreach_set("uv", q.ravel())
    me.update(); return o


def rejilla(nombre, G_, cierra=False, tapas=False, duro=False, v0=0.0, v1=1.0):
    """Superficie de una rejilla (nu, nv, 3); cierra: la última columna se une con la primera. UV: u por columnas, v por filas."""
    nu, nv = G_.shape[:2]; V = G_.reshape(-1, 3); F, U = [], []; m = nv if cierra else nv - 1; vv = v0 + (v1 - v0) * np.arange(nu) / (nu - 1)
    for i in range(nu - 1):
        for j in range(m): F.append((i * nv + j, i * nv + (j + 1) % nv, (i + 1) * nv + (j + 1) % nv, (i + 1) * nv + j)); U.append([(j / m, vv[i]), ((j + 1) / m, vv[i]), ((j + 1) / m, vv[i + 1]), (j / m, vv[i + 1])])
    if tapas: F += [tuple(range(nv))[::-1], tuple(range((nu - 1) * nv, nu * nv))]; U += [[(j / nv, vv[0]) for j in range(nv)][::-1], [(j / nv, vv[-1]) for j in range(nv)]]
    return objeto(nombre, V, F, U, duro)


def fuera(o, desde=None):
    """Orienta las caras hacia fuera de un punto o, sin él, por el volumen."""
    me = o.data; V = CU.leer(o); f = np.array([list(p.vertices)[:3] for p in me.polygons]); n = np.cross(V[f[:, 1]] - V[f[:, 0]], V[f[:, 2]] - V[f[:, 0]]); c = V[f].mean(1); d = c - (V.mean(0) if desde is None else np.asarray(desde))
    if (n * d).sum() < 0: me.flip_normals()
    return o


def pesar(o, W, r):
    """W: {hueso: peso por vértice} o el nombre de un solo hueso."""
    if isinstance(W, str): W = {W: np.ones(len(o.data.vertices))}
    for n, w in W.items():
        g = o.vertex_groups.new(name=n); w = np.broadcast_to(w, len(o.data.vertices))
        for i in np.flatnonzero(w > 1e-4): g.add([int(i)], float(w[i]), "REPLACE")
    o.parent = r; m = o.modifiers.new("Esqueleto", "ARMATURE"); m.object = r; m.use_deform_preserve_volume = True; return o


def terminar(o, mats, grosor=None, linea=LINEA, reves=None, suave=0, sombra=True):
    """Materiales, suavizado, grosor y línea exterior."""
    o.data.materials.clear(); [o.data.materials.append(m) for m in (mats if isinstance(mats, (list, tuple)) else [mats])]
    if suave: m = o.modifiers.new("Suave", "SUBSURF"); m.levels = m.render_levels = suave
    if grosor: P.grosor(o, grosor, reves)
    if linea: P.contorno(o, linea)
    o.visible_shadow = sombra; return o


def funda(c, nombre, s, sale, alisa=0, encoge=.0):
    """Prenda ceñida: copia de las caras del cuerpo donde s > 0 (por vértice de la malla fina), separada «sale» metros de la piel (número o por vértice) y alisada para que no marque los músculos."""
    V = c.P + c.N * np.broadcast_to(sale, len(c.P))[:, None]; o = objeto(nombre, V, [tuple(t) for t in _cuads(c)]); P.cortar(o, s); V = CU.leer(o); k = KDTree(len(c.P)); [k.insert(p, i) for i, p in enumerate(c.P + c.N * np.broadcast_to(sale, len(c.P))[:, None])]; k.balance()
    if alisa:
        E = np.empty(len(o.data.edges) * 2, int); o.data.edges.foreach_get("vertices", E); E = E.reshape(-1, 2); E = np.concatenate([E, E[:, ::-1]]); n = np.bincount(E[:, 0], minlength=len(V))[:, None]; V0 = V.copy()
        for _ in range(alisa): V = .5 * V + .5 * np.stack([np.bincount(E[:, 0], V[E[:, 1], i], len(V)) for i in range(3)], 1) / n
        b = c.todo   # donde el alisado se mete en la piel, vuelve a salir
        for i, p in enumerate(V):
            q, m, _, d = b.find_nearest(Vector(p)); h = (Vector(p) - q).dot(m)
            if h < encoge: V[i] = np.array(p) + np.array(m) * (encoge - h)
        CU.poner(o, V)
    return o


_q = {}
def _cuads(c):
    """Caras de la malla fina del cuerpo."""
    if "f" not in _q:
        v = [(m, m.show_viewport) for m in c.o.modifiers]
        for m, _ in v: m.show_viewport = m.type == "SUBSURF"
        bpy.context.view_layer.update(); e = c.o.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = e.to_mesh(); _q["f"] = [tuple(p.vertices) for p in me.polygons]; e.to_mesh_clear()
        for m, k in v: m.show_viewport = k
    return _q["f"]


def uv_cilindro(o, centro, eje, frente, z0, z1, nombre="UV", vueltas=1.0):
    """UV por el ángulo alrededor de un eje (0,5 = frente) y la altura a lo largo de él, de z0 (v = 0) a z1 (v = 1)."""
    V = CU.leer(o) - np.asarray(centro, float); e = un(np.asarray(eje, float)); f = np.asarray(frente, float); f = un(f - e * (f @ e)); l = np.cross(e, f); h = V @ e; a = np.arctan2(V @ l, V @ f) / (2 * np.pi) + .5; c = o.data.uv_layers.get(nombre) or o.data.uv_layers.new(name=nombre); q = np.zeros((len(o.data.loops), 2), np.float32); v = (h - z0) / (z1 - z0)
    for p in o.data.polygons: i = list(p.vertices); u = a[i]; u = np.where(u < .5, u + 1, u) if np.ptp(u) > .5 else u; q[list(p.loop_indices)] = np.stack([u * vueltas, v[i]], 1)
    c.data.foreach_set("uv", q.ravel()); o.data.update()


def cinta(nombre, C, N, ancho, grosor=.003, cierra=False, redondo=0, sal=.0):
    """Correa: banda plana de sección rectangular a lo largo de los puntos C, con la cara hacia N. ancho: número o por punto. redondo: puntos de la punta final redondeada. u a lo ancho, v a lo largo."""
    C, N = np.asarray(C, float), un(np.asarray(N, float)); d = np.gradient(C, axis=0) if not cierra else np.roll(C, -1, 0) - np.roll(C, 1, 0); d = un(d); N = un(N - d * (N * d).sum(1, keepdims=True)); la = np.cross(d, N); an = np.broadcast_to(ancho, len(C)).astype(float).copy()
    if redondo: k = np.arange(len(C)) - (len(C) - 1 - redondo); i = k > 0; an[i] *= np.sqrt(np.clip(1 - (k[i] / redondo) ** 2, .03, 1))
    p = [C + N * sal - la * an[:, None] / 2, C + N * (sal + grosor) - la * (an[:, None] / 2 - .0006), C + N * (sal + grosor * 1.12), C + N * (sal + grosor) + la * (an[:, None] / 2 - .0006), C + N * sal + la * an[:, None] / 2]; V = np.stack(p, 1); nu, nv = V.shape[:2]; F, U = [], []; u = (0, .04, .5, .96, 1); m = nu if cierra else nu - 1
    for i in range(m):
        for j in range(4): a, b = i * nv, (i + 1) % nu * nv; F.append((a + j, a + j + 1, b + j + 1, b + j)); U.append([(u[j], i / m), (u[j + 1], i / m), (u[j + 1], (i + 1) / m), (u[j], (i + 1) / m)])
    F += [((i + 1) % nu * nv, i * nv, i * nv + 4, (i + 1) % nu * nv + 4) for i in range(m)][:0]; o = objeto(nombre, V.reshape(-1, 3), F, U); f = o.data.polygons[len(o.data.polygons) // 2]
    if np.dot(f.normal, N[f.vertices[0] // nv]) < 0: o.data.flip_normals()
    return o


def giro(nombre, perfil, n=48, eje="Z", duro=False):
    """Sólido de revolución: perfil [(radio, altura)]."""
    p = np.asarray(perfil, float); a = 2 * np.pi * np.arange(n) / n; V = np.stack([p[:, :1] * np.cos(a), p[:, :1] * np.sin(a), np.repeat(p[:, 1:], n, 1)], -1); o = rejilla(nombre, V, True, True, duro); return fuera(o)


def unir(nombre, os_):
    """Junta varios objetos en uno (conserva UV y materiales)."""
    bpy.ops.object.select_all(action="DESELECT")
    for o in os_: o.select_set(True)
    bpy.context.view_layer.objects.active = os_[0]; bpy.ops.object.join(); os_[0].name = os_[0].data.name = nombre; return os_[0]


def mover(o, M): o.data.transform(Matrix(M) if not isinstance(M, Matrix) else M); o.data.update(); return o


# ---- dibujo de telas y cueros en la UV ------------------------------------------------------------------------------------------
class Lienzo:
    """Textura de una prenda (tono, tinta y segundo color). u a lo ancho y v a lo largo, de 0 a 1; cierra: la u da la vuelta."""
    def __init__(s, w, h, tono=.66, cierra=True): s.w, s.h, s.cierra = w, h, cierra; s.u, s.v = np.meshgrid((np.arange(w) + .5) / w, (np.arange(h) + .5) / h); s.t, s.i, s.b = np.full((h, w), float(tono)), np.zeros((h, w)), np.zeros((h, w))
    def du(s, c): d = s.u - c; return (d + .5) % 1 - .5 if s.cierra else d
    def linea(s, pts, g=2.0, fuerza=1.0, forma="fino"):
        """Trazo de tinta por puntos (u, v); g: grosor en puntos de imagen."""
        q = catmull(np.array(pts, float), 40); k = np.linspace(0, 1, len(q)); w = {"fino": np.sin(math.pi * np.clip(k, .02, .98)) ** .6, "igual": 0 * k + 1, "cae": (1 - k) ** .7 + .05, "sube": k ** .7 + .05}[forma] * g / 2; m = np.full(s.t.shape, 9.0)
        x0, x1, y0, y1 = q[:, 0].min() * s.w - g * 2 - 2, q[:, 0].max() * s.w + g * 2 + 2, int(max(q[:, 1].min() * s.h - g * 2 - 2, 0)), int(min(q[:, 1].max() * s.h + g * 2 + 3, s.h)); xs = np.arange(int(x0), int(x1) + 1); xs = xs if s.cierra else xs[(xs >= 0) & (xs < s.w)]
        if y1 <= y0 or not len(xs): return
        X, Y = np.meshgrid(xs + .5, np.arange(y0, y1) + .5); m = np.full(X.shape, 9.0); p = q * [s.w, s.h]
        for a, b, wa, wb in zip(p[:-1], p[1:], w[:-1], w[1:]): e = b - a; j = np.clip(((X - a[0]) * e[0] + (Y - a[1]) * e[1]) / max(e @ e, 1e-9), 0, 1); m = np.minimum(m, np.hypot(X - a[0] - j * e[0], Y - a[1] - j * e[1]) - (wa + (wb - wa) * j))
        z = np.ix_(np.arange(y0, y1), xs % s.w); s.i[z] = np.maximum(s.i[z], np.clip(.5 - m, 0, 1) * fuerza)
    def pliegue(s, pts, ancho, hondo=.30, lado=1, g=1.8, blando=.10):
        """Pliegue: una línea por puntos (u, v) y, a su lado, la sombra que se abre hasta «ancho» (en u) en el último punto."""
        q = catmull(np.array(pts, float), 60); i = np.argsort(q[:, 1]); v, u = q[i, 1], q[i, 0]; c = np.interp(s.v, v, u); k = np.interp(s.v, v, np.linspace(0, 1, len(v))[np.argsort(i)][i] if False else (np.linspace(0, 1, len(v)) if q[0, 1] < q[-1, 1] else np.linspace(1, 0, len(v)))); d = s.du(0) - ((c + .5) % 1 - .5) if False else ((s.u - c + .5) % 1 - .5 if s.cierra else s.u - c); a = ancho * k ** .75; en = (s.v >= v[0]) & (s.v <= v[-1]); x = d * lado; m = paso(x, -.0012, .0012) * paso(-x, -a - .001, -a * (1 - blando) + .001) * en * paso(k, .0, .06); s.t -= hondo * m; s.linea(pts, g, 1.0, "sube")
    def banda(s, v0, v1, g=1.6):
        """Franja del segundo color entre dos alturas, con sus dos líneas."""
        s.b = np.maximum(s.b, (s.v > v0) & (s.v < v1)); [s.linea([(-.02 if not s.cierra else 0, q), (.5, q), (1.0, q)], g, .85, "igual") for q in (v0, v1)]
    def costura(s, v=None, u=None, paso_=.012, g=1.3, fuerza=.6):
        """Puntadas a lo ancho (v fijo) o a lo largo (u fijo)."""
        if v is not None: s.i = np.maximum(s.i, (np.abs(s.v - v) * s.h < g) * ((s.u / paso_) % 1 < .6) * fuerza)
        if u is not None: s.i = np.maximum(s.i, (np.abs(s.u - u) * s.w < g) * ((s.v / paso_) % 1 < .6) * fuerza)
    def hecho(s): return np.dstack([np.clip(s.t, .03, 1), np.clip(s.i, 0, 1), np.clip(s.b, 0, 1)])


# ---- materiales que no salen de una textura ----------------------------------------------------------------------------------------
def metal(nombre, color, brillo=1.0, base=.52):
    """Metal pulido de dibujo: banda clara, borde oscuro y un reflejo bajo, según hacia dónde mira la superficie respecto a la cámara. Vale desde cualquier lado."""
    m = bpy.data.materials.get(nombre)
    if m: return m
    m = bpy.data.materials.new(nombre); g = G(arbol=m.node_tree); vt = g.n("ShaderNodeVectorTransform", vector_type="NORMAL", convert_from="WORLD", convert_to="CAMERA"); g.con(g.n("ShaderNodeNewGeometry").outputs["Normal"], vt.inputs[0]); x, y, z = g.xyz(vt.outputs[0]); d = g.suma(g.por(x, -.55), g.por(y, .83)); a = lambda c, w: g.rampa(g.m("ABSOLUTE", g.resta(d, c)), w, w * .45)
    t = g.suma(base, g.por(g.rampa(d, -.35, .55), .20)); t = g.suma(t, g.por(a(.52, .13), .42 * brillo)); t = g.resta(t, g.por(a(.16, .16), .20)); t = g.resta(t, g.por(g.rampa(d, -.30, -.62), .34)); t = g.suma(t, g.por(a(-.80, .10), .26 * brillo)); t = g.suma(t, A.luz_viva(g, .16)); T._sale(g, A.rampa(g, t, color, P.RAMPA)); m["gama"] = color; m.diffuse_color = T.lin_de(color); return m


def cuero(nombre, color, im=None, base=.58): return P.tela(nombre, color, im, trama=.05, viva=.24) if im else P.liso(nombre, color, base, .05)


_im = {}
def anillas():
    """Baldosa de la cota: dos filas de anillas al tresbolillo (tono y tinta)."""
    if "a" not in _im:
        n = 128; y, x = np.mgrid[0:n, 0:n] / n; t, i = np.full((n, n), .30), np.full((n, n), .55)
        for cx, cy in [(a / 2 + (.25 if b % 2 else 0), b / 2) for a in range(-1, 4) for b in range(-1, 4)]:
            d = np.hypot((x - cx) / .235, (y - cy) / .30); r = np.abs(d - .80); m = np.clip((.23 - r) / .05, 0, 1); ang = np.arctan2(y - cy, x - cx); luz = .58 + .34 * np.clip(np.sin(ang - .5), -1, 1); t = t * (1 - m) + luz * m; i = i * (1 - m); i = np.maximum(i, np.clip((.05 - np.abs(r - .24)) / .03, 0, 1) * .55)
        _im["a"] = P.imagen("Anillas", np.dstack([t, i, 0 * t]))
    return _im["a"]


def cota(nombre, color, lado=.021):
    """Cota de malla: la baldosa de anillas (UV «Anillas», en metros) sobre el tono de la prenda (textura de la UV «UV», si la hay, en el atributo «tono»)."""
    m = bpy.data.materials.new(nombre); g = G(arbol=m.node_tree); t = g.n("ShaderNodeTexImage", image=anillas(), extension="REPEAT", interpolation="Cubic"); g.con(g.vm("SCALE", g.n("ShaderNodeUVMap", uv_map="Anillas").outputs[0], esc=1 / lado), t.inputs[0]); r, v, _ = g.rgb(t.outputs[0]); s = g.n("ShaderNodeAttribute", attribute_name="tono").outputs["Fac"]; to = g.suma(g.suma(s, g.por(g.resta(r, .5), .55)), A.luz_viva(g, .22)); T._sale(g, g.mezcla(g.por(v, .72), A.rampa(g, to, color, P.RAMPA), T.tono(P.TINTA, "Sombra"))); m["gama"] = color; m.diffuse_color = T.lin_de(color); return m


def atributo(o, n, v): o.data.attributes.new(n, "FLOAT", "POINT").data.foreach_set("value", np.asarray(v, np.float32)); return o
