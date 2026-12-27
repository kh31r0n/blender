"""Pinta la ropa de las mujeres: lleva el tono y la tinta de las láminas (calcado_mujer.py) a la UV de cada prenda y hace sus materiales y objetos.

Cada textura guarda en rojo el tono (0 sombra, 1 claro) y en verde la tinta; el color lo pone la ficha con un nombre de la gama. Donde una vista no ve la prenda, o la ve de canto, mandan las otras;
lo que no ve ninguna se rellena con lo de alrededor. Mismo método que pueblo/pintura.py, con seis vistas de dos hojas.
"""
import os
import hojas as H, colores_mujer
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import acabado as A, base as B, tema_anime as T
from tema_anime import G
from cabeza import paso
from filtros import muestra, rellena, gauss
from hojas import CONS, K

TINTA = "Tinta oscura"; RAMPA = (.06, .36, .68, .97)
MATERIAL = {"manto": 1, "faja": 2, "tunica": 3, "piel": 4}
# luminosidad de sombra, medio, sol y claro con los que está pintado cada material en su hoja
ESCALA = {("tunica", "F"): (.44, .60, .82, 1.02), ("tunica", "N"): (.46, .64, .845, 1.10), ("faja", "F"): (.13, .22, .37, .46), ("faja", "N"): (.14, .24, .355, .46), ("manto", "F"): (.12, .245, .365, .47),
          ("tunica", "S"): (.46, .625, .872, 1.02), ("faja", "S"): (.17, .24, .375, .47), ("manto", "S"): (.16, .245, .378, .47)}   # S: la hoja repintada
VISTAS = {"tunica": ("SF", "ST", "SP", "SD"), "faja": ("SF", "SP", "SD"), "cabo": ("SF",), "nudo": ("SF",), "manto": ("MF", "MT", "MP", "MD")}


def hojas():
    """Tono, tinta y máscaras de material de las seis vistas."""
    sal = {}
    for v in [q for q in H.FOTOS if q[0] != "C"]:
        d = np.load(os.path.join(CONS, f"hoja_{v}.npz")); sal[v] = np.dstack([d["tono"], d["tinta"]]).astype(np.float32) / 255; e = K[v] / 5
        for i in (1, 2, 3, 4): m = (d["material"] == i).astype(np.float32); sal[v, i] = np.dstack([paso(gauss(m, 1.7), .70, .95), paso(gauss(m, 2.6), .84, .98)])
    return sal


def proyectar(P, N, clase, mat, HO, tapa, sirve=None, sal=.007):
    """Tono, tinta y confianza de una rejilla (h, w, 3) de puntos del mundo con sus normales."""
    num, den = np.zeros(P.shape[:2]), np.full(P.shape[:2], 1e-6); nti, dti = num.copy(), den.copy(); nm = MATERIAL[mat]; vs = VISTAS[clase]; canto = paso(np.abs(N[..., 1]), .45, .80)
    for v in vs:
        d = np.array(H.VISTAS[v][2], float); c = H.VISTAS[v][1]; k = K[v]; lado = v[-1] in "PQT"
        for e in ((1, -1) if lado else (1,)):   # un perfil o un tres cuartos vale, en espejo, para el otro lado
            dd = d * [e, 1, 1]; fr = N @ dd; w = paso(fr, .15, .60) * (.62 if v[-1] == "T" else (1 - .96 * canto) if lado else 1.0); Q = H.ver(P * [e if v[-1] == "T" else 1, 1, 1], v); de = muestra(HO[v, nm], (Q[..., 0] - c[0]) * 2 - .5, (Q[..., 1] - c[1]) * 2 - .5); w = w * de[..., 0] * (sirve(v, Q, P) if sirve else 1.0)
            if not (w > .01).any(): continue
            pa = 4; g = np.zeros((-(-P.shape[0] // pa), -(-P.shape[1] // pa)))   # la visibilidad, a menos resolución
            for a in range(g.shape[0]):
                for b in range(g.shape[1]):
                    i, j = min(a * pa + 1, P.shape[0] - 1), min(b * pa + 1, P.shape[1] - 1)
                    if w[i, j] > .005: g[a, b] = tapa.ray_cast(Vector(P[i, j] + N[i, j] * sal + dd * .004), Vector(dd), 3)[0] is None
            yy, xx = np.meshgrid(np.arange(P.shape[0]), np.arange(P.shape[1]), indexing="ij"); w = w * paso(muestra(np.pad(g, 1, mode="edge"), (xx - 1) / pa + 1, (yy - 1) / pa + 1), .55, .98)
            t = muestra(HO[v], (Q[..., 0] - c[0]) * k - .5, (Q[..., 1] - c[1]) * k - .5); to = np.interp(t[..., 0], ESCALA[mat, v[0] if v[0] == "N" else "S" if v in H.FOTOS else "F"], RAMPA); to = np.where((to > RAMPA[1]) & (to < RAMPA[2]), RAMPA[1] + (RAMPA[2] - RAMPA[1]) * paso(to, RAMPA[1] + .11, RAMPA[2] - .12), to);   # borde limpio entre luz y sombra, como en la lámina
            w3 = w ** 3; num += to * w3; den += w3; q = (w * paso(fr, .40, .62)) ** 5; dti += q; nti += t[..., 1] * q * de[..., 1]   # la tinta, solo de donde se ve de frente: así no entra la línea del contorno
    return num / den, nti / dti * paso(dti, .001, .02), paso(den, .004, .08)


def remate(to, ti, co, cierra, resto=.66):
    if cierra: p = to.shape[1] // 3; e = lambda a: np.concatenate([a[:, -p:], a, a[:, :p]], 1); r = lambda a: a[:, p:-p]
    else: e = r = lambda a: a
    return np.dstack([np.clip(r(rellena(e(to), e(co), resto)), 0, 1), np.clip(ti * co, 0, 1), np.zeros_like(to)])


def rejilla(p):
    """Puntos y normales de la rejilla de la pieza, por fuera."""
    nu, nv = p.op["nuv"]; V = p.V[:nu * nv].reshape(nu, nv, 3); ci = bool(p.op.get("tubo")); V = np.concatenate([V, V[:, :1]], 1) if ci else V; N = np.cross(np.gradient(V, axis=1), np.gradient(V, axis=0)); N = A.suaviza(N / np.maximum(np.linalg.norm(N, axis=-1, keepdims=True), 1e-9), ci); N /= np.maximum(np.linalg.norm(N, axis=-1, keepdims=True), 1e-9); f = np.array([g for g in p.F if max(g) < nu * nv]); n = np.cross(p.V[f[:, 1]] - p.V[f[:, 0]], p.V[f[:, 2]] - p.V[f[:, 1]]); s = np.sign((n * N[:, :nv].reshape(-1, 3)[f[:, 0]]).sum()); return V, N * (s or 1), ci


def valido(p):
    """Partes de la hoja que no son de esta prenda aunque caigan encima (la manga sobre la túnica, el nudo sobre la faja…)."""
    x, y = (lambda P: P[..., 0] / H.MM), (lambda P: H.alto(P[..., 2]))
    if p.nombre == "Túnica": return lambda v, Q, P: ((1 - paso(x(P), 1, 4) * paso(-x(P), -66, -62) * paso(y(P), 344, 350) * paso(-y(P), -508, -500)) * (1 - paso(x(P), 1, 4) * paso(-x(P), -52, -48) * paso(y(P), 344, 350) * paso(-y(P), -540, -530)) if v in ("NF", "SF") else 1 - paso(-y(P), -490, -478) * paso(H.perfil(P[..., 1]), 634, 640) if v in ("NQ", "SP") else np.ones(P.shape[:2])) * (1 - paso(y(P), 324, 327) * paso(-y(P), -356, -352)) * paso(y(P), 236, 242) * (1 - paso(np.abs(x(P)), 38, 44) * paso(y(P), 238, 246) * paso(-y(P), -326, -318) * paso(H.perfil(P[..., 1]), 632, 640) * paso(-H.perfil(P[..., 1]), -728, -720)) * (1 - paso(np.abs(x(P)), 42, 48) * paso(y(P), 350, 356) * paso(-y(P), -420, -400) * paso(H.perfil(P[..., 1]), 650, 658) * paso(-H.perfil(P[..., 1]), -722, -714))   # el costado, que en la hoja tapa la manga, se rellena liso
    if p.nombre.startswith("Manga"): return lambda v, Q, P: 1 - .9 * paso(-y(P), -262, -240) * (v in ("NQ", "SP"))
    if p.nombre == "Faja": return lambda v, Q, P: (1 - paso(x(P), 10, 13) * paso(-x(P), -42, -39) if v in ("NF", "SF") else 1 - paso(-H.perfil(P[..., 1]), -652, -648) if v in ("NQ", "SP") else np.ones(P.shape[:2]))
    return None


def hornear(piezas, HO, tapa, tope=2400):
    """Una textura por prenda."""
    sal = {}
    for p in piezas:
        cl = "cabo" if p.nombre.startswith("Cabo") else "nudo" if p.nombre.startswith("Nudo") else p.mat
        if cl not in VISTAS or "nuv" not in p.op: continue
        V, N, ci = rejilla(p); la = max(np.linalg.norm(np.diff(V, axis=1), axis=2).sum(1).max(), 1e-3) / H.MM; al = np.linalg.norm(np.diff(V, axis=0), axis=2).sum(0).max() / H.MM; h, w = int(min(tope, max(al * 5, 48))), int(min(tope, max(la * 5, 48))); gy, gx = np.meshgrid(np.linspace(0, V.shape[0] - 1, h), np.linspace(0, V.shape[1] - 1, w), indexing="ij"); P, M = muestra(V, gx, gy), muestra(N, gx, gy); M /= np.maximum(np.linalg.norm(M, axis=-1, keepdims=True), 1e-9)
        to, ti, co = proyectar(P, M, cl, p.mat, HO, tapa, valido(p))
        if p.nombre == "Túnica":   # junto a la orilla, el contorno del dibujo ensucia: siguen los pliegues de más arriba
            f = H.alto(P[..., 2]) > 634; i = np.where(f.any(0), f.argmax(0), h); q = np.minimum(np.arange(h)[:, None], i[None] - 1); j = np.arange(w)[None]; to, ti, co = to[q, j], ti[q, j] * ~f, co[q, j]
        q = remate(to, ti, co, ci, .70 if p.mat == "tunica" else .66); t = q[..., 0]; e = (t > RAMPA[1]) & (t < RAMPA[2]) & (p.mat != "manto"); q[..., 0] = np.where(e, RAMPA[1] + (RAMPA[2] - RAMPA[1]) * paso(t, RAMPA[1] + .08, RAMPA[2] - .10), t); sal[p.nombre] = q; print(f"  pintado {p.nombre}: {w}×{h}, visto {co.mean():.0%}", flush=True)
    return sal


def cargar(nombre, r): im = bpy.data.images.load(r); im.name = nombre; im.colorspace_settings.name = "Non-Color"; return im


def imagen(nombre, a):
    """Guarda la textura en disco y la vuelve a cargar: generada y empaquetada sin pasar por disco se pierde."""
    h, w = a.shape[:2]; im = bpy.data.images.new(nombre, w, h, alpha=False); im.colorspace_settings.name = "Non-Color"; im.pixels.foreach_set(np.dstack([a, np.ones((h, w))]).astype(np.float32).ravel()); r = os.path.join(CONS, "uv", nombre + ".png"); os.makedirs(os.path.dirname(r), exist_ok=True); im.filepath_raw = r + f".{os.getpid()}"; im.file_format = "PNG"; im.save(); os.replace(im.filepath_raw, r); bpy.data.images.remove(im); im = bpy.data.images.load(r); im.name = nombre; im.colorspace_settings.name = "Non-Color"; return im


def tela(nombre, color, im, trama=.10, viva=.16, hilo=700.0, tinta=1.0):
    """Tela pintada: tono y tinta de la textura, más algo de la luz de la escena."""
    m = bpy.data.materials.new(nombre); g = G(arbol=m.node_tree); t = g.n("ShaderNodeTexImage", image=im, extension="EXTEND", interpolation="Cubic"); g.con(g.n("ShaderNodeUVMap", uv_map="UV").outputs[0], t.inputs[0]); r, v, _ = g.rgb(t.outputs[0]); c = A.rampa(g, g.suma(r, A.luz_viva(g, viva)), color, RAMPA); c = A.tejido(g, c, trama, hilo) if trama else c; T._sale(g, g.mezcla(g.por(v, .94 * tinta), c, T.tono(TINTA, "Sombra"))); m["gama"] = color; m.diffuse_color = T.lin_de(color); return m


def liso(nombre, color, tono=.62, trama=.10, viva=.16, dentro=False):
    m = bpy.data.materials.new(nombre); g = G(arbol=m.node_tree); v = g.n("ShaderNodeValue"); v.outputs[0].default_value = tono; t = v.outputs[0] if dentro else g.suma(v.outputs[0], A.luz_viva(g, viva)); c = A.rampa(g, t, color, RAMPA); T._sale(g, A.tejido(g, c, trama) if trama else c); m["gama"] = color; m.diffuse_color = T.lin_de(color); return m


def arbol(piezas, extra=()):
    """Lo que tapa a lo demás al proyectar. extra: [(puntos, caras)]."""
    V, F, k = [], [], 0
    for v, f in [(p.V, p.F) for p in piezas] + list(extra): V.append(v); F += [tuple(i + k for i in q) for q in f]; k += len(v)
    return BVHTree.FromPolygons([Vector(v) for v in np.concatenate(V)], F)


def pintar(piezas, solo=None, extra=()):
    """Hornea y guarda las texturas de las prendas (o solo de las que se nombran, para repartir el trabajo entre procesos)."""
    HO = hojas(); sin = [p for p in piezas if p.nombre != "Manto"]; vale = lambda p: solo is None or p.nombre in solo; a, b = [p for p in sin if vale(p)], [p for p in piezas if p.nombre == "Manto" and vale(p)]
    for l, t in ((a, sin), (b, piezas)):
        if l: [imagen(n, q) for n, q in hornear(l, HO, arbol(t, extra)).items()]


def vestir(piezas, r, c, extra=(), reusar=False):
    """Todas las prendas como objetos en reposo. c: colores de la ficha. El esqueleto tiene que estar en la postura de la lámina."""
    ya = {p.nombre: os.path.join(CONS, "uv", p.nombre + ".png") for p in piezas}; reusar = reusar and all(os.path.exists(q) for q in ya.values())   # reusar: para pruebas de forma, con las texturas ya hechas
    if not reusar: pintar(piezas, None, extra)
    gs = [b.name for b in r.data.bones]; M = dict(zip(gs, B.matrices(r, gs))); T.plano("Línea", TINTA, "Sombra"); A.linea(); hechos = {}; os_ = {}
    for p in piezas:
        ma = tela(p.nombre, c[p.mat], cargar(p.nombre, ya[p.nombre])); re = []
        if p.op.get("reves"): hechos[p.mat] = hechos.get(p.mat) or liso(f"Revés de {p.mat}", c[p.mat], .32, dentro=True); re = [hechos[p.mat]]
        os_[p.nombre] = A.objeto(p, r, M, [ma] + re, None)
    return os_
