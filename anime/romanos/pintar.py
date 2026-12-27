"""Pintura de los romanos: lleva el tono y la tinta de las hojas calcadas (calcar.py) a la UV de la piel y de cada prenda, y hace sus materiales.

Cada textura guarda en rojo el tono (0 sombra, 1 claro), en verde la tinta y en azul la parte del segundo color. Los colores los pone la ficha con nombres de la gama, así que la misma
textura vale para otra piel u otra tela. Donde una vista no ve la superficie, o la ve de canto, mandan las otras; lo que no ve ninguna se rellena con lo de alrededor.
"""
import os
import papel as L
import bpy, bmesh
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import acabado as A, tema_anime as T, colores_romanos as CO
from tema_anime import G
from cabeza import paso
from filtros import gauss, muestra, rellena

RAMPA = (.06, .36, .68, .97); TINTA = "Tinta romana"
LUZ = np.array([.30, .59, .11])


# ---- geometría --------------------------------------------------------------------------------------------------------------
def evaluada(o, uv="UV", atr=()):
    """Malla tal como se ve (con sus modificadores): puntos, normales, triángulos y UV de cada esquina; con atr, también esos atributos por vértice."""
    dg = bpy.context.evaluated_depsgraph_get(); dg.update(); e = o.evaluated_get(dg); me = e.to_mesh(); me.calc_loop_triangles(); n = len(me.vertices); P, N = np.empty(n * 3), np.empty(n * 3); me.vertices.foreach_get("co", P); me.vertex_normals.foreach_get("vector", N); t = len(me.loop_triangles); tv, tl = np.empty(t * 3, int), np.empty(t * 3, int); me.loop_triangles.foreach_get("vertices", tv); me.loop_triangles.foreach_get("loops", tl)
    q = None
    if uv and uv in me.uv_layers: q = np.empty(len(me.loops) * 2, np.float32); me.uv_layers[uv].data.foreach_get("uv", q); q = q.reshape(-1, 2)[tl].reshape(-1, 3, 2)
    X = np.zeros((n, len(atr)))
    for i, k in enumerate(atr): x = np.empty(n, np.float32); me.attributes[k].data.foreach_get("value", x); X[:, i] = x
    e.to_mesh_clear(); r = (P.reshape(-1, 3), N.reshape(-1, 3), tv.reshape(-1, 3), q); return (*r, X) if atr else r


def tapa(*mallas):
    """Árbol de lo que tapa la vista: [(puntos, caras)]."""
    V, F, k = [], [], 0
    for v, f in mallas: V.append(np.asarray(v)); F += [tuple(int(i) + k for i in q) for q in f]; k += len(v)
    return BVHTree.FromPolygons([Vector(v) for v in np.concatenate(V)], F)


def trama(tri, uv, at, h, w):
    """Interpola los atributos por vértice at (n, k) en la imagen de la UV: (h, w, k) y dónde hay malla. La V crece igual que las filas."""
    sal, hay = np.zeros((h, w, at.shape[1]), np.float32), np.zeros((h, w), bool); X, Y = uv[..., 0] * w - .5, uv[..., 1] * h - .5; x0, x1, y0, y1 = (np.clip(q, 0, m).astype(int) for q, m in ((np.floor(X.min(1) - .3), w - 1), (np.ceil(X.max(1) + .3), w - 1), (np.floor(Y.min(1) - .3), h - 1), (np.ceil(Y.max(1) + .3), h - 1))); D = (X[:, 1] - X[:, 0]) * (Y[:, 2] - Y[:, 0]) - (X[:, 2] - X[:, 0]) * (Y[:, 1] - Y[:, 0]); C = at[tri]; gX, gY = np.meshgrid(np.arange(w), np.arange(h))
    for k in np.flatnonzero(np.abs(D) > 1e-9):
        s = np.s_[y0[k]:y1[k] + 1, x0[k]:x1[k] + 1]; gx, gy = gX[s], gY[s]; x, y = X[k], Y[k]; b = ((gx - x[0]) * (y[2] - y[0]) - (x[2] - x[0]) * (gy - y[0])) / D[k]; c = ((x[1] - x[0]) * (gy - y[0]) - (gx - x[0]) * (y[1] - y[0])) / D[k]; d = (b > -.03) & (c > -.03) & (b + c < 1.03)
        if d.any(): c0 = C[k]; sal[s][d] = c0[0] + b[d][:, None] * (c0[1] - c0[0]) + c[d][:, None] * (c0[2] - c0[0]); hay[s] |= d
    return sal, hay


# ---- lo que se lee de las hojas -----------------------------------------------------------------------------------------------
class Dibujo:
    """Una hoja calcada: tono, tinta y silueta de sus vistas."""
    def __init__(s, nombre, H, vistas=None, borde=7):
        s.H, s.v = H, {}
        for v in vistas or H.caja:
            d = np.load(os.path.join(L.CONS, f"hoja_{nombre}_{v}.npz")); e = int(d["esc"]); de = gauss(d["dentro"].astype(float), borde * e / 2); s.v[v] = dict(esc=e, tono=d["tono"].astype(np.float32) / 255, tinta=d["tinta"].astype(np.float32) / 255, color=d["color"].astype(np.float32) / 255, dentro=paso(de, .80, .985).astype(np.float32), orig=d["orig"])
    def lee(s, v, campo, Q):
        c, d = s.H.caja[v], s.v[v]; return muestra(d[campo], (Q[..., 0] - c[0]) * d["esc"] - .5, (Q[..., 1] - c[1]) * d["esc"] - .5)


def ve(P, N, d, t, sal=.006):
    """Qué puntos se ven desde la dirección d (por vértice)."""
    fr = N @ d; q = np.zeros(len(P)); dv = Vector(d)
    for i in np.flatnonzero(fr > .04): q[i] = t.ray_cast(Vector(P[i] + N[i] * sal + d * .004), dv, 4)[0] is None
    return q


def suave(q, tri, vueltas=1):
    """Media de cada vértice con sus vecinos."""
    e = np.concatenate([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]]); e = np.concatenate([e, e[:, ::-1]]); n = np.bincount(e[:, 0], minlength=len(q)) + 1e-9
    for _ in range(vueltas): q = .5 * q + .5 * np.bincount(e[:, 0], q[e[:, 1]], len(q)) / n
    return q


def proyectar(P, N, tri, uv, D, t, h, w, vistas="FPD", sirve=None, espejo="PT", gana=None, X=None, canto=(.28, .72)):
    """Lleva la hoja D a la UV: luminosidad, tinta y confianza en (h, w). sirve(v, Q, P, X): parte de cada vista que vale (X: atributos por vértice). espejo: vistas del lado derecho que también valen, dadas la vuelta, para el izquierdo."""
    M = [(v, m) for v in vistas for m in ((1, -1) if v in espejo else (1,))]; vis = [suave(ve(P, N, D.H.ejes(v)[0] * [m, 1, 1], t), tri) for v, m in M]; k0 = 6 + len(M); at, hay = trama(tri, uv, np.concatenate([P, N, np.stack(vis, 1)] + ([X] if X is not None else []), 1), h, w); q = np.argwhere(hay); at = at[hay]; p, n = at[:, :3], at[:, 3:6]; n = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9); num, den, nti, dti = np.zeros(len(p)), np.full(len(p), 1e-9), np.zeros(len(p)), np.full(len(p), 1e-7)
    for k, (v, m) in enumerate(M):
        d = D.H.ejes(v)[0]; e = np.array([m, 1, 1]); fr = (n * e) @ d; Q = D.H.ver(p * e, v); g = (gana or {}).get(v, 1.0); x = paso(fr, *canto) * paso(at[:, 6 + k], .55, .98) * D.lee(v, "dentro", Q) * (sirve(v, Q, p * e, at[:, k0:].T) if sirve else 1.0) * g; a = x ** 3; num += D.lee(v, "tono", Q) * a; den += a; b = (x * paso(fr, .30, .60)) ** 7; nti += D.lee(v, "tinta", Q) * b; dti += b   # la tinta, casi de una sola vista: dos dibujos a medias se emborronan
    sal = np.zeros((h, w, 3)); sal[hay] = np.stack([num / den, nti / dti * paso(dti, 1e-6, 1e-3), paso(den, 2e-6, 4e-3)], 1); return sal, hay, (at, q)


def lum(color):
    """Luminosidad de los cuatro tonos con los que está pintado un material de la hoja (colores_romanos.HOJA)."""
    return [float(np.array([int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)]) @ LUZ) for c in CO.HOJA[color]]


def cerrar(s, hay, color, resto=.6, fuerza=1.0):
    """De luminosidad a tono según el color con que está pintada la hoja; los huecos, con lo de alrededor."""
    to = rellena(np.interp(s[..., 0], lum(color), RAMPA), s[..., 2] * hay, resto, (2, 4, 8, 16, 32)); return np.dstack([np.clip(to, 0, 1), np.clip(s[..., 1] * s[..., 2] * fuerza, 0, 1), np.zeros_like(to)])


# ---- cortar una malla por una línea ---------------------------------------------------------------------------------------------
def cortar(o, s, nombre="corte"):
    """Se queda con la parte de la malla donde s (por vértice) es positivo; el corte pasa justo por s = 0."""
    bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table(); la = bm.verts.layers.float.new(nombre)
    for v, x in zip(bm.verts, s): v[la] = float(x) if abs(x) > 1e-5 else 1e-5
    for e in [e for e in bm.edges if e.verts[0][la] * e.verts[1][la] < 0]:
        a, b = e.verts; f = a[la] / (a[la] - b[la])
        if f < .06: a[la] = 0.0; continue
        if f > .94: b[la] = 0.0; continue
        _, v = bmesh.utils.edge_split(e, a, f); v[la] = 0.0
    for f in list(bm.faces):
        c = [v for v in f.verts if v[la] == 0.0]
        if len(c) == 2 and not any(e.other_vert(c[0]) is c[1] for e in c[0].link_edges if f in e.link_faces) and {v[la] > 0 for v in f.verts if v[la] != 0} == {True, False}: bmesh.utils.face_split(f, c[0], c[1])
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if sum(v[la] for v in f.verts) <= 0], context="FACES"); bm.verts.layers.float.remove(bm.verts.layers.float[nombre]); bm.to_mesh(o.data); bm.free(); o.data.update()


# ---- texturas y materiales --------------------------------------------------------------------------------------------------------
def imagen(nombre, a):
    """Guarda la textura en construido/uv y la vuelve a cargar: generada y empaquetada sin pasar por disco se pierde."""
    h, w = a.shape[:2]; im = bpy.data.images.new(nombre, w, h, alpha=False); im.colorspace_settings.name = "Non-Color"; im.pixels.foreach_set(np.dstack([np.clip(a, 0, 1), np.ones((h, w))]).astype(np.float32).ravel()); r = os.path.join(L.CONS, "uv", nombre + ".png"); os.makedirs(os.path.dirname(r), exist_ok=True); im.filepath_raw = r + f".{os.getpid()}"; im.file_format = "PNG"; im.save(); os.replace(im.filepath_raw, r); bpy.data.images.remove(im); im = bpy.data.images.load(r); im.name = nombre; im.colorspace_settings.name = "Non-Color"; return im


def tela(nombre, color, im, trama=.0, viva=.24, uv="UV", tinta=.94, segundo=None, repite=False, color_tinta=TINTA, extra=None):
    """Superficie pintada: tono, tinta y, en el azul, el segundo color; más la diferencia entre la luz de la escena y la del dibujo."""
    m = bpy.data.materials.new(nombre); g = G(arbol=m.node_tree); t = g.n("ShaderNodeTexImage", image=im, extension="REPEAT" if repite else "EXTEND", interpolation="Cubic"); g.con(g.n("ShaderNodeUVMap", uv_map=uv).outputs[0], t.inputs[0]); r, v, b = g.rgb(t.outputs[0]); to = g.suma(r, A.luz_viva(g, viva)); c = A.rampa(g, to, color, RAMPA)
    if segundo: c = g.mezcla(b, c, A.rampa(g, to, segundo, RAMPA)); m["gama 2"] = segundo
    if extra: c = extra(g, c, to)
    if trama: c = A.tejido(g, c, trama, 700.0)
    T._sale(g, g.mezcla(g.por(v, tinta), c, T.tono(color_tinta, "Sombra"))); m["gama"] = color; m.diffuse_color = T.lin_de(color); return m


def liso(nombre, color, tono=.62, trama=.0, viva=.24, dentro=False):
    m = bpy.data.materials.get(nombre)
    if m: return m
    m = bpy.data.materials.new(nombre); g = G(arbol=m.node_tree); v = g.n("ShaderNodeValue"); v.outputs[0].default_value = tono; t = v.outputs[0] if dentro else g.suma(v.outputs[0], A.luz_viva(g, viva)); c = A.rampa(g, t, color, RAMPA, .80 if dentro else 1.0); T._sale(g, A.tejido(g, c, trama) if trama else c); m["gama"] = color; m.diffuse_color = T.lin_de(color); return m


def grosor(o, g=.0025, reves=None):
    """Da cuerpo a una tela de una sola cara: así la línea exterior también rodea el borde."""
    m = o.modifiers.new("Grosor", "SOLIDIFY"); m.thickness = g; m.offset = 1
    if reves: o.data.materials.append(reves); m.material_offset = len(o.data.materials) - 1
    return m


def contorno(o, grosor=.0016, color=TINTA, grupo=None):
    """Línea exterior: el propio objeto, algo más gordo y del revés."""
    return T.linea(o, color, grosor, 1.0, grupo)
