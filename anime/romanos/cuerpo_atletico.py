"""Cuerpo musculado de los romanos: la malla CC0 y los 60 huesos comunes (anime/cuerpo.py), llevados a la postura y a los contornos de referencia/centurion_cuerpo.jpeg.

    import cuerpo_atletico as CU; cu, r = CU.construir()

El reposo ES la postura de la hoja: brazos caídos y pies abiertos. Por eso la ropa se modela directamente encima, sin deshacer ninguna pose. Los contornos se miden en la hoja calcada
(calcar.py), fila a fila: brazos, tronco y piernas de frente, y el fondo del tronco en la vista lateral.
"""
import math
import papel as L
import bpy, bmesh
import numpy as np
from mathutils import Matrix, Vector
import cuerpo as C
from cabeza import curva, paso

H = L.CUERPO; MM = H.mm; ESC = 1.085   # de la malla de partida a la estatura de la hoja
t_ = lambda *p: (np.array([a for a, _ in p], float), np.array([b for _, b in p], float))
# articulaciones del lado izquierdo en la postura de la hoja (metros)
J = {"hombro": (.196, .050, 1.450), "codo": (.2755, .050, 1.172), "muneca": (.2985, -.017, .941), "cadera": (.098, .004, .905), "rodilla": (.1305, .004, .541), "tobillo": (.1665, .044, .103)}
MANO_DIR, MANO_DORSO, PIE_GIRO, MANO, PIE = (.07, -.16, -1), (1, -.12, .07), 2.0, 1.12, 1.02
BRAZO, PIERNA = ("brazo", "antebrazo", "mano", "pulgar", "indice", "corazon", "anular", "menique"), ("muslo", "pierna", "pie", "dedos")
base_de = lambda n: n.split(".")[0].rstrip("123")


def leer(o): P = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get("co", P); return P.reshape(-1, 3)
def poner(o, P): o.data.vertices.foreach_set("co", np.asarray(P, np.float32).ravel()); o.data.update()


def pesos(o, quita=()):
    """Matriz de pesos por vértice y los nombres de sus grupos."""
    n = [g.name for g in o.vertex_groups if g.name not in quita]; ix = {o.vertex_groups[k].index: i for i, k in enumerate(n)}; W = np.zeros((len(o.data.vertices), len(n)))
    for v in o.data.vertices:
        for g in v.groups:
            if g.group in ix: W[v.index, ix[g.group]] = g.weight
    return W / np.maximum(W.sum(1, keepdims=True), 1e-9), n


def _marco(y, z): y = np.asarray(y, float); y = y / np.linalg.norm(y); z = np.asarray(z, float); z = z - y * (z @ y); z /= np.linalg.norm(z); return np.stack([np.cross(y, z), y, z], 1)
def _gira(a, b): return np.array(Vector(a).rotation_difference(Vector(b)).to_matrix())


def a_la_hoja(o, r):
    """Lleva la malla y los huesos a la postura de la hoja: cada hueso, con su giro y su largo; la malla, con la mezcla de sus pesos."""
    k = Matrix.Scale(ESC, 4); k.translation = (0, 0, -min(v.co.z for v in o.data.vertices) * ESC); o.data.transform(k); r.data.transform(k); P = leer(o); W, n = pesos(o); b = r.data.bones; h = {x.name: (np.array(x.head_local), np.array(x.tail_local)) for x in b}; A = {}
    for la, s in (("L", 1), ("R", -1)):
        j = {q: np.array(v) * [s, 1, 1] for q, v in J.items()}; q = lambda x: f"{x}.{la}"
        def hueso(x, a, c):
            p, t = h[q(x)]; R = _gira(t - p, c - a); d = (t - p) / np.linalg.norm(t - p); e = np.linalg.norm(c - a) / np.linalg.norm(t - p); A[q(x)] = (R @ (np.eye(3) + (e - 1) * np.outer(d, d)), p, a)
        hueso("brazo", j["hombro"], j["codo"]); hueso("antebrazo", j["codo"], j["muneca"]); hueso("muslo", j["cadera"], j["rodilla"]); hueso("pierna", j["rodilla"], j["tobillo"])
        p = h[q("mano")][0]; z = np.array(b[q("mano")].matrix_local.to_3x3() @ Vector((0, 0, 1))); R = _marco(np.array(MANO_DIR) * [s, 1, 1], np.array(MANO_DORSO) * [s, 1, 1]) @ _marco(h[q("corazon1")][0] - p, z).T * MANO
        for x in b:
            if x.name.endswith("." + la) and base_de(x.name) in BRAZO[2:]: A[x.name] = (R, p, j["muneca"])
        p = h[q("pie")][0]; g = math.radians(PIE_GIRO * s); R = np.array(Matrix.Rotation(g, 3, "Z")) * PIE
        for x in ("pie", "dedos"): A[q(x)] = (R, p, j["tobillo"])
        A[q("clavicula")] = (np.eye(3), h[q("brazo")][0], h[q("brazo")][0] + (j["hombro"] - h[q("brazo")][0]) * [.6, .6, 1])
    Q = np.zeros_like(P); T = np.zeros(len(P))
    for i, x in enumerate(n):
        if x in A: R, p, a = A[x]; Q += W[:, i:i + 1] * ((P - p) @ R.T + a)
        else: Q += W[:, i:i + 1] * P
    z0 = Q[:, 2].min(); pie = np.isin([base_de(x) for x in n], ("pie", "dedos")); Q[:, 2] -= z0 * W[:, pie].sum(1); poner(o, Q)
    bpy.context.view_layer.objects.active = r; bpy.ops.object.mode_set(mode="EDIT"); E = r.data.edit_bones; de = {}
    for x, (R, p, a) in A.items(): de[x] = [R @ (v - p) + a for v in h[x]]
    for la, s in (("L", 1), ("R", -1)):   # la rodilla, algo por delante de la línea entre cadera y tobillo: así dobla al frente
        c = f"clavicula.{la}"; de[c] = [h[c][0], de[f"brazo.{la}"][0] + np.array([-.012 * s, 0, .028])]
    rot = {x: E[x].matrix.to_3x3() for x in A}
    for x, (a, c) in de.items():
        e = E[x]; z = Vector((A[x][0] @ np.array(rot[x] @ Vector((0, 0, 1)))).tolist()); e.head, e.tail = Vector(a.tolist()), Vector(c.tolist()); e.align_roll(z)
    for la, s in (("L", 1), ("R", -1)):
        for c, x in (("ctrl mano", "mano"), ("ctrl pie", "pie")): e = E[f"{c}.{la}"]; e.matrix = E[f"{x}.{la}"].matrix.copy(); e.length = .12
        for x in ("muslo", "pierna"): E[f"{x}.{la}"].align_roll(Vector((0, -1, 0)))
        k = E[f"brazo.{la}"].tail; e = E[f"ctrl codo.{la}"]; e.head, e.tail = k + Vector((.10 * s, .55, 0)), k + Vector((.10 * s, .62, 0)); k = E[f"muslo.{la}"].tail; e = E[f"ctrl rodilla.{la}"]; e.head, e.tail = k + Vector((.06 * s, -.60, 0)), k + Vector((.06 * s, -.67, 0))
    bpy.ops.object.mode_set(mode="OBJECT")


# ---- contornos de la hoja ---------------------------------------------------------------------------------------------------
def tramos(v, fila):
    """Tramos de la silueta en una fila de la hoja, en metros hacia la derecha del papel."""
    m = _dentro(v)[int(round(fila)) - H.caja[v][1]]; d = np.diff(np.r_[0, m.astype(int), 0]); return [(H.h(a + H.caja[v][0], v), H.h(b + H.caja[v][0], v)) for a, b in zip(np.flatnonzero(d == 1), np.flatnonzero(d == -1)) if b - a > 10]


_d = {}
def _dentro(v): _d[v] = _d.get(v) if v in _d else np.load(L.os.path.join(L.CONS, f"hoja_cuerpo_{v}.npz"))["dentro"]; return _d[v]


def medidas():
    """Medio ancho por fila de cada parte, con los dos lados y las vistas de frente y espalda promediados: {parte: (filas, dentro, fuera)}. La línea del dibujo queda por fuera."""
    sal = {"brazo": [], "pierna": [], "tronco": []}; g = 2.5 * MM
    for y in range(500, 1500, 10):
        T = {v: tramos(v, y) for v in "FD"}; f = lambda i, j: np.mean([(abs(t[i][j]) + abs(t[-1 - i][1 - j])) / 2 for t in T.values()])   # borde j del tramo i, y su espejo
        if min(len(t) for t in T.values()) < 1: continue
        n = {len(t) for t in T.values()}
        if y < 712: sal["tronco"].append((y, 0, f(0, 0) - g))
        elif y < 940 and n == {3}: sal["brazo"].append((y, f(0, 1) + g, f(0, 0) - g)); sal["tronco"].append((y, 0, f(1, 0) - g))
        elif 1050 < y < 1500 and n == {2}: sal["pierna"].append((y, f(0, 1) + g, f(0, 0) - g))
        elif 940 <= y <= 1050:   # el tramo del centro: los de fuera son las manos
            q = [[a for a in t if a[1] - a[0] > .12] for t in T.values()]; sal["tronco"].append((y, 0, np.mean([(abs(t[0][0]) + abs(t[-1][1])) / 2 for t in q]) - g))
    return {k: np.array(v).T for k, v in sal.items()}


def cortes(P, E, z):
    """Puntos donde las aristas E (pares) cruzan la altura z, y la arista de cada uno."""
    a, b = P[E[:, 0]], P[E[:, 1]]; q = (a[:, 2] - z) * (b[:, 2] - z) < 0; a, b = a[q], b[q]; t = ((z - a[:, 2]) / (b[:, 2] - a[:, 2]))[:, None]; return a + (b - a) * t, np.flatnonzero(q)


def ceñir(o, vueltas=4):
    """Ajusta la malla a los contornos: brazos y piernas engordan por igual en ancho y fondo alrededor de su eje; el tronco, de ancho con el frente y de fondo con la vista lateral."""
    P = leer(o); W, n = pesos(o); b = np.array([base_de(x) for x in n]); br, pi = W[:, np.isin(b, BRAZO)].sum(1), W[:, np.isin(b, PIERNA)].sum(1); E = np.empty(len(o.data.edges) * 2, int); o.data.edges.foreach_get("vertices", E); E = E.reshape(-1, 2); M = medidas(); dentro = {"brazo": br > .5, "pierna": (pi > .5)}; suave = lambda v, k=2: np.convolve(np.pad(v, k, mode="edge"), np.ones(2 * k + 1) / (2 * k + 1), "valid")
    Rr, Rt = L.ejes("P")[1], L.ejes(75)[1]   # las piernas y el tronco de la vista lateral no están girados igual
    for _ in range(vueltas):
        for parte in ("brazo", "pierna"):
            y, di, fu = M[parte]; z = H.z(y); de = dentro[parte]; q = E[de[E].all(1) & (P[E[:, 0], 0] > 0)]; c0, a0, py = [], [], []
            for zz in z: X, _i = cortes(P, q, zz); c0.append((X[:, 0].min() + X[:, 0].max()) / 2); a0.append((X[:, 0].max() - X[:, 0].min()) / 2); py.append((X[:, 1].min() + X[:, 1].max()) / 2)
            c0, a0, py = map(np.array, (c0, a0, py)); c1, a1 = (di + fu) / 2, (fu - di) / 2; o_ = np.argsort(z); I = lambda v: np.interp(P[:, 2], z[o_], suave(v)[o_]); s = np.sign(P[:, 0]); k = I(a1 / a0); w = (br if parte == "brazo" else pi) ** 1.5; lim = paso(P[:, 2], z.min() - .05, z.min()) if parte == "brazo" else np.ones(len(P)); up = paso(-P[:, 2], -z.max() - .10, -z.max()); w = w * (.25 + .75 * lim if parte == "brazo" else 1) * up
            x = np.abs(P[:, 0]); P[:, 0] += w * s * (I(c1) + (x - I(c0)) * k - x); P[:, 1] += w * (P[:, 1] - I(py)) * (k - 1)
        y, _q, fu = M["tronco"]; z = H.z(y); a0 = np.array([np.abs(cortes(P, E[(P[E[:, 0], 0] > 0) & ((br[E] < .5).all(1) | (yy < 712))], zz)[0][:, 0]).max() for zz, yy in zip(z, y)]); o_ = np.argsort(z); d = np.interp(P[:, 2], z[o_], suave(fu - a0)[o_]); A = np.interp(P[:, 2], z[o_], a0[o_]); x = np.abs(P[:, 0]); alto = P[:, 2] > H.z(712); w = paso(x / A, .25, 1.0) * paso(P[:, 2], H.z(1090), H.z(1010)) * np.where(alto, 1, 1 - br) * paso(-P[:, 2], -H.z(500) - .02, -H.z(520)); P[:, 0] += np.sign(P[:, 0]) * d * w
        # fondo de las piernas: en la vista lateral, la de cerca da el borde de atrás y la de lejos, el de delante
        yy = np.arange(1050, 1490, 10); z = H.z(yy); q = pi > .5; ei, ed = (E[q[E].all(1) & (P[E[:, 0], 0] * s > 0)] for s in (1, -1)); t = [tramos("P", k) for k in yy]; b1, f1 = np.array([k[0][0] for k in t]) + 2.5 * MM, np.array([k[-1][1] for k in t]) - 2.5 * MM; b0 = np.array([(cortes(P, ed, zz)[0] @ Rr).min() for zz in z]); f0 = np.array([(cortes(P, ei, zz)[0] @ Rr).max() for zz in z]); py = np.array([(lambda X: (X.min() + X.max()) / 2)(cortes(P, ei, zz)[0][:, 1]) for zz in z]); o_ = np.argsort(z); I = lambda v: np.interp(P[:, 2], z[o_], suave(v, 3)[o_])
        w = pi ** 1.5 * paso(P[:, 2], H.z(1500), H.z(1440)); P[:, 1] += w * (-I((b1 + f1 - b0 - f0) / 2) / .92 + (P[:, 1] - I(py)) * (np.clip(I((f1 - b1) / (f0 - b0)), .85, 1.15) - 1))
        # fondo del tronco: lo que asoma por delante en la vista lateral
        yy = np.arange(530, 860, 10); z = H.z(yy); q = E[(br[E] < .12).all(1) & (np.abs(P[E[:, 0], 0]) < .17)]; hp = np.array([tramos("P", k)[-1][1] for k in yy]) - 2.5 * MM; h0 = np.array([(cortes(P, q, zz)[0] @ Rt).max() for zz in z]); o_ = np.argsort(z); d = np.interp(P[:, 2], z[o_], suave(hp - h0)[o_]) * paso(P[:, 2], H.z(960), H.z(860)) * paso(-P[:, 2], -H.z(500), -H.z(530)); P[:, 1] -= d / .966 * paso(-P[:, 1], -.05, .06) * (1 - br) * paso(-np.abs(P[:, 0]), -.24, -.15)
    print("CEÑIR brazos, piernas y fondo del tronco: resto máximo", *(f"{k * 1000:.1f}" for k in (np.abs(a1 - a0[:len(a1)]).max() if len(a1) == len(a0) else 0, np.abs(hp - h0).max())), "mm"); poner(o, P)


def cuello(o):
    """El cuello de la hoja: medio ancho y fondo por fila; sube por dentro de la cabeza."""
    P = leer(o); y = H.fila(P[:, 2]); an = curva(t_((420, 39), (450, 40), (480, 41), (492, 43), (502, 48), (512, 62)), y) * MM; de = curva(t_((420, -.040), (455, -.046), (480, -.050), (500, -.049), (520, -.041), (535, -.044)), y); at = curva(t_((420, .066), (450, .066), (470, .069), (480, .074), (490, .080), (500, .087), (520, .101)), y); m, f = (de + at) / 2, (at - de) / 2; ro = np.hypot(P[:, 0] / an, (P[:, 1] - m) / f); w = paso(-y, -524, -490) * (np.abs(P[:, 0]) < .13); k = 1 + (1 / np.maximum(ro, .2) - 1) * w; P[:, 0] *= k; P[:, 1] = m + (P[:, 1] - m) * k; f = H.fila(P[:, 2]); E = np.empty(len(o.data.edges) * 2, int); o.data.edges.foreach_get("vertices", E); E = E.reshape(-1, 2); E = np.concatenate([E, E[:, ::-1]]); n = np.bincount(E[:, 0], minlength=len(P))[:, None]; w = (paso(f, 482, 500) * paso(-f, -585, -545) * paso(-np.abs(P[:, 0]), -.16, -.11) * paso(P[:, 1], -.02, .02) * .5)[:, None]
    for _ in range(40): P = P + w * (np.stack([np.bincount(E[:, 0], P[E[:, 1], c], len(P)) for c in range(3)], 1) / n - P)   # la nuca entra en los hombros sin escalón
    poner(o, P)


def subir(o, r):
    """Alarga el cuello hacia dentro de la cabeza."""
    bm = bmesh.new(); bm.from_mesh(o.data); top = max((f for f in bm.faces if f.calc_center_median().z > 1.5), key=lambda f: len(f.verts)); 
    for dz in (.018, .018):
        g = bmesh.ops.extrude_face_region(bm, geom=[top]); vs = [v for v in g["geom"] if isinstance(v, bmesh.types.BMVert)]; bmesh.ops.delete(bm, geom=[top], context="FACES_ONLY"); ce = sum((v.co for v in vs), Vector()) / len(vs)
        for v in vs: v.co = ce + (v.co - ce) * .95 + Vector((0, 0, dz))
        top = next(f for f in g["geom"] if isinstance(f, bmesh.types.BMFace))
    bm.to_mesh(o.data); bm.free()


def hombros(o, vueltas=26):
    """Alisa el paso del cuello al deltoides y la axila, que con la postura de la hoja quedan con aristas."""
    P = leer(o); E = np.empty(len(o.data.edges) * 2, int); o.data.edges.foreach_get("vertices", E); E = E.reshape(-1, 2); E = np.concatenate([E, E[:, ::-1]]); n = np.bincount(E[:, 0], minlength=len(P))[:, None]; f = H.fila(P[:, 2]); x = np.abs(P[:, 0]); w = (paso(x, .085, .13) * paso(f, 508, 530) * paso(-f, -665, -625) * .5)[:, None]
    for _ in range(vueltas):
        for k in (.6, -.62): P = P + w * k * (np.stack([np.bincount(E[:, 0], P[E[:, 1], c], len(P)) for c in range(3)], 1) / n - P)   # alisado que no encoge
    poner(o, P)


CELDAS = [(0, 0), (0, 1), (1, 1), (2, 0), (2, 1), (3, 0), (4, 0), (5, 0), (6, 0), (7, 0), (8, 0)]   # baldosas de la UV original que tienen malla, por lado


def atlas(o):
    """La UV «UV»: las 22 baldosas de la malla de partida, juntas en 6 × 4."""
    me = o.data; q = np.empty(len(me.loops) * 2, np.float32); me.uv_layers[0].data.foreach_get("uv", q); q = q.reshape(-1, 2); s = np.zeros_like(q); de = {}
    for i, c in enumerate([(a, b + 2 * l) for l in (0, 1) for a, b in CELDAS]): de[c] = (i % 6, i // 6)
    for p in me.polygons:
        k = list(p.loop_indices); u = q[k]; c = tuple(np.floor(np.median(u, 0)).astype(int)); f = np.clip(u - c, .004, .996); a = de.get(c)
        s[k] = [(1 - 1 / 600, 1 - 1 / 600)] * len(k) if a is None or np.ptp(u, 0).max() > .5 else (f + a) / (6, 4)   # las tapas de dentro del cuello, a un rincón
    Q = leer(o)   # el cuello, desarrollado en las dos celdas que sobran: en la malla de partida casi no tiene sitio
    for p in me.polygons:
        v = Q[list(p.vertices)]
        if v[:, 2].mean() < 1.500 or np.abs(v[:, 0]).max() > .118: continue
        u = np.arctan2(v[:, 0], -(v[:, 1] - .015)) / (2 * np.pi) + .5; u = np.where(u < .5, u + 1, u) if np.ptp(u) > .5 else u; s[list(p.loop_indices)] = np.stack([(4 + 2 * (.04 + .90 * u)) / 6, (3 + np.clip((v[:, 2] - 1.485) / .20, .01, .99)) / 4], 1)
    me.uv_layers[0].name = "UV"; me.uv_layers["UV"].data.foreach_set("uv", s.ravel()); me.update()


def construir():
    o = C.malla(); r = C.esqueleto(o); C.pesos(o, r); a_la_hoja(o, r); ceñir(o); hombros(o); subir(o, r); cuello(o); atlas(o); r.name = r.data.name = "Esqueleto"; bpy.context.view_layer.update(); C.cinematica(r); C.ajustar_polos(r); next(m for m in o.modifiers if m.type == "ARMATURE").use_deform_preserve_volume = True
    for p in o.data.polygons: p.use_smooth = True
    return o, r
