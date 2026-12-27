"""Pintura de los hombres del pueblo: lleva el tono y la tinta de la hoja (calcado.py) a la UV de cada prenda y de la piel, y hace sus materiales y objetos.

Cada textura guarda en rojo el tono (0 sombra, 1 claro) y en verde la tinta; el color lo pone la ficha con un nombre de la gama. Donde una vista no ve la prenda, o la ve de canto, mandan las
otras; lo que no ve ninguna se rellena con lo de alrededor.
"""
import os
import papel as L, colores_pueblo
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import acabado as A, base as B, tema_anime as T
import gama
from tema_anime import G
from cabeza import paso
from filtros import muestra, rellena, gauss

AQUI = os.path.dirname(os.path.abspath(__file__)); CONS = os.path.join(AQUI, "construido"); TINTA = "Tinta parda"
HOJA = {"tunica": "Lino ocre", "faja": "Faja parda", "calzon": "Calzón de lana", "venda": "Cuero crudo", "piel": "Piel curtida"}   # colores con los que está pintada la hoja
RAMPA = (.06, .36, .68, .97)


def hoja():
    """Tono y tinta de las tres vistas y sus puntos por píxel."""
    sal = {}
    for v in "FPD":
        d = np.load(os.path.join(CONS, f"hoja_{v}.npz")); sal[v] = np.dstack([d["tono"], d["tinta"]]).astype(np.float32) / 255
        bra = gauss((d["material"] == 2).astype(np.float32), 9.0); y = np.arange(len(bra))[:, None] / 2 + L.CAJA[v][1]; lejos = 1 - paso(bra, .01, .10) * paso(y, 384, 394) * paso(-y, -562, -552)   # junto a los brazos, la túnica tiene su sombra pintada: al moverlos sería una mancha
        for i in (1, 2, 3): m = (d["material"] == i).astype(np.float32) * (lejos if i == 1 else 1); sal[v, i] = np.dstack([paso(gauss(m, 2.0), .78, .97), paso(gauss(m, 4.0), .86, .985)])   # dentro de ese material: para el tono, a un píxel del borde; para la tinta, a tres
    return sal, sal["F"].shape[0] / (L.CAJA["F"][3] - L.CAJA["F"][1])


DE = {"tunica": 1, "faja": 3, "venda": 3, "piel": 2, "calzon": 3}   # número de cada material en la hoja (calcado.materiales)


def escala(mat):
    """Luminosidad de los cuatro tonos con los que se pintó ese material en la hoja."""
    return [int(c[1:3], 16) / 255 * .30 + int(c[3:5], 16) / 255 * .59 + int(c[5:7], 16) / 255 * .11 for c in gama.GAMA[HOJA[mat]][2]]


def proyectar(P, N, mat, H, tapa, sirve=None, sal=.007, mapa=True):
    """Tono, tinta y confianza de una nube de puntos en rejilla (h, w, 3) del mundo con sus normales."""
    img, k = H; num, den = np.zeros(P.shape[:2]), np.full(P.shape[:2], 1e-6); nti, dti = num.copy(), den.copy(); le = escala(mat); pf = paso(np.abs(N[..., 1]), .45, .80)
    for v in "FPD":
        d = np.array(L.DIR[v], float); D = [d, -d] if v == "P" else [d]   # el perfil derecho vale, en espejo, para el izquierdo
        for dd in D:
            fr = N @ dd; ok = fr > .12; w = paso(fr, .15, .60) * ((1 - .96 * pf) if v == "P" else 1.0)
            Q = L.ver(P, v); c = L.CAJA[v]; de = muestra(img[v, DE[mat]], (Q[..., 0] - c[0]) * 2 - .5, (Q[..., 1] - c[1]) * 2 - .5) if mapa else np.ones((*fr.shape, 2)); w = w * (sirve(v, Q, P) if sirve else 1.0) * de[..., 0]; ii = np.argwhere(ok & (w > .01))
            if not len(ii): continue
            pa = 4; m = np.zeros(P.shape[:2]); g = np.zeros((-(-P.shape[0] // pa), -(-P.shape[1] // pa)))   # la visibilidad, a menos resolución: un rayo cada cuatro puntos
            for a in range(g.shape[0]):
                for b in range(g.shape[1]):
                    i, j = min(a * pa + 1, P.shape[0] - 1), min(b * pa + 1, P.shape[1] - 1)
                    if w[i, j] > .005: g[a, b] = tapa.ray_cast(Vector(P[i, j] + N[i, j] * sal + dd * .004), Vector(dd), 3)[0] is None
            yy, xx = np.meshgrid(np.arange(P.shape[0]), np.arange(P.shape[1]), indexing="ij"); m = muestra(np.pad(g, 1, mode="edge"), (xx - 1) / pa + 1, (yy - 1) / pa + 1); w = w * paso(m, .55, .98)
            t = muestra(img[v], (Q[..., 0] - c[0]) * k - .5, (Q[..., 1] - c[1]) * k - .5); w3 = w ** 3; num += t[..., 0] * w3; den += w3; q = (w * paso(fr, .40, .62)) ** 5; dti += q; q = q * de[..., 1]; nti += t[..., 1] * q   # la tinta, solo de donde se ve de frente: así no entra la línea del contorno
    return np.interp(num / den, le, RAMPA), nti / dti * paso(dti, .001, .02), paso(den, .004, .08)


def remate(to, ti, co, cierra, resto=.62):
    """Rellena lo que no se vio y deja la tinta solo donde es segura."""
    if cierra: p = to.shape[1] // 3; e = lambda a: np.concatenate([a[:, -p:], a, a[:, :p]], 1); r = lambda a: a[:, p:-p]
    else: e = r = lambda a: a
    to = r(rellena(e(to), e(co), resto)); return np.dstack([np.clip(to, 0, 1), np.clip(ti * co, 0, 1), np.zeros_like(to)])


def rejilla(p):
    """Puntos y normales de la rejilla de la pieza, por fuera."""
    nu, nv = p.op["nuv"]; V = p.V[:nu * nv].reshape(nu, nv, 3); ci = bool(p.op.get("tubo")); V = np.concatenate([V, V[:, :1]], 1) if ci else V; N = np.cross(np.gradient(V, axis=1), np.gradient(V, axis=0)); N = A.suaviza(N / np.maximum(np.linalg.norm(N, axis=-1, keepdims=True), 1e-9), ci); N /= np.maximum(np.linalg.norm(N, axis=-1, keepdims=True), 1e-9); f = np.array([g for g in p.F if max(g) < nu * nv]); n = np.cross(p.V[f[:, 1]] - p.V[f[:, 0]], p.V[f[:, 2]] - p.V[f[:, 1]]); s = np.sign((n * N[:, :nv].reshape(-1, 3)[f[:, 0]]).sum()); return V, N * (s or 1), ci


def valido(p):
    """Partes de la hoja que no son de esta prenda aunque caigan encima."""
    if p.nombre == "Túnica":
        def f(v, Q, P):
            x, y = Q[..., 0], Q[..., 1]; ok = np.ones(x.shape)
            if v == "F": ok *= 1 - (paso(x, 192, 197) * paso(-x, -243, -240) * paso(y, 434, 438) * paso(-y, -541, -537)); ok *= 1 - paso(-np.abs(x - 183), -14, -11) * paso(-y, -313, -309)   # nudo, cabos y cordón
            if v == "P": ok *= 1 - paso(x, 671, 674) * paso(y, 432, 436) * paso(-y, -533, -528)
            ok *= 1 - paso(y, 414, 416) * paso(-y, -438, -436)   # faja
            return ok
        return f
    if p.nombre.startswith("Calzón"): return lambda v, Q, P: paso(Q[..., 1], 612, 622)
    if p.nombre == "Faja": return lambda v, Q, P: (1 - paso(Q[..., 0], 203, 206) * paso(-Q[..., 0], -230, -227)) if v == "F" else np.ones(Q.shape[:2])
    return None


def hornear(piezas, H, tapa, ppx=5.0, tope=2600):
    """Una textura por prenda, a ppx puntos por píxel de la hoja."""
    sal = {}
    for p in piezas:
        if p.op.get("pintado") is not None: sal[p.nombre] = p.op["pintado"]; continue
        if p.mat not in HOJA or "nuv" not in p.op: continue
        V, N, ci = rejilla(p); la = max(np.linalg.norm(np.diff(V, axis=1), axis=2).sum(1).max(), 1e-3) / L.MM; al = np.linalg.norm(np.diff(V, axis=0), axis=2).sum(0).max() / L.MM; h, w = int(min(tope, max(al * ppx, 48))), int(min(tope, max(la * ppx, 48))); gy, gx = np.meshgrid(np.linspace(0, V.shape[0] - 1, h), np.linspace(0, V.shape[1] - 1, w), indexing="ij"); P, M = muestra(V, gx, gy), muestra(N, gx, gy); M /= np.maximum(np.linalg.norm(M, axis=-1, keepdims=True), 1e-9)
        to, ti, co = proyectar(P, M, p.mat, H, tapa, valido(p), mapa=not p.nombre.startswith(("Cabo", "Nudo"))); sal[p.nombre] = remate(to, ti, co, ci); print(f"  pintado {p.nombre}: {w}×{h}, visto {co.mean():.0%}", flush=True)
    return sal


def imagen(nombre, a):
    """Guarda la textura en disco y la vuelve a cargar: generada y empaquetada sin pasar por disco se pierde. a: filas de arriba abajo del papel; la V de la UV crece igual que las filas."""
    h, w = a.shape[:2]; im = bpy.data.images.new(nombre, w, h, alpha=False); im.colorspace_settings.name = "Non-Color"; im.pixels.foreach_set(np.dstack([a, np.ones((h, w))]).astype(np.float32).ravel()); r = os.path.join(CONS, "uv", nombre + ".png"); os.makedirs(os.path.dirname(r), exist_ok=True); im.filepath_raw = r + f".{os.getpid()}"; im.file_format = "PNG"; im.save(); os.replace(im.filepath_raw, r); bpy.data.images.remove(im); im = bpy.data.images.load(r); im.name = nombre; im.colorspace_settings.name = "Non-Color"; return im


def vueltas(w, h, lineas, tono=.62, grueso=2.0):
    """Dibujo de una banda enrollada: líneas casi horizontales que se cruzan, cada una con su sombra debajo. lineas: (altura 0-1, onda, fase, trozo) con trozo 1 si da toda la vuelta."""
    u, v = np.meshgrid((np.arange(w) + .5) / w, (np.arange(h) + .5) / h); ti, to = np.zeros((h, w)), np.full((h, w), tono); to -= .16 * paso(v, .80, 1.0); to += .10 * paso(-v, -.22, -.02)
    for b0, am, fa, an in lineas: d = v - (b0 + am * np.sin(2 * np.pi * u + fa) + am * .45 * np.sin(6 * np.pi * u + 2 * fa)); f = 1.0 if an >= 1 else paso(np.sin(2 * np.pi * u * 2 + fa * 2), 1 - 2 * an, 1.4 - 2 * an); ti = np.maximum(ti, np.clip(1.3 - np.abs(d) * h / grueso, 0, 1) * f * (1 if an >= 1 else .75)); to -= .22 * f * paso(d, 0, .02) * paso(-d, -.16, -.02)
    return np.dstack([np.clip(to, .05, 1), ti, 0 * to])


# ---- materiales -----------------------------------------------------------------------------------------------------------
def tela(nombre, color, im, trama=.10, viva=.24, uv="UV", hilo=700.0, tinta=1.0):
    """Tela o piel pintada: tono y tinta de la textura, más la luz de la escena."""
    m = bpy.data.materials.new(nombre); g = G(arbol=m.node_tree); t = g.n("ShaderNodeTexImage", image=im, extension="EXTEND", interpolation="Cubic"); g.con(g.n("ShaderNodeUVMap", uv_map=uv).outputs[0], t.inputs[0]); r, v, _ = g.rgb(t.outputs[0]); to = g.suma(r, A.luz_viva(g, viva)); c = A.rampa(g, to, color, RAMPA); c = A.tejido(g, c, trama, hilo) if trama else c
    T._sale(g, g.mezcla(g.por(v, .94 * tinta), c, T.tono(TINTA, "Sombra"))); m["gama"] = color; m.diffuse_color = T.lin_de(color); return m


def liso(nombre, color, tono=.62, trama=.10, viva=.24, dentro=False):
    m = bpy.data.materials.new(nombre); g = G(arbol=m.node_tree); v = g.n("ShaderNodeValue"); v.outputs[0].default_value = 0.0 if dentro else tono; t = v.outputs[0] if dentro else g.suma(v.outputs[0], A.luz_viva(g, viva)); T._sale(g, A.tejido(g, A.rampa(g, t, color, RAMPA, .80 if dentro else 1.0), trama)); m["gama"] = color; m.diffuse_color = T.lin_de(color); return m


COLOR = {"tunica": "tunica", "faja": "faja", "calzon": "calzon", "cordel": "cordel", "venda": "sandalias", "cuero": "sandalias", "suela": "sandalias"}


def vestir(piezas, r, c, tapa, H, trama=.11):
    """Todas las piezas como objetos en reposo. c: colores de la ficha. El esqueleto tiene que estar en la postura de la hoja."""
    ho = hornear(piezas, H, tapa); gs = [b.name for b in r.data.bones]; M = dict(zip(gs, B.matrices(r, gs))); T.plano("Línea", TINTA, "Sombra"); A.linea(); hechos = {}; os_ = []
    def uno(n, f): hechos[n] = hechos.get(n) or f(); return hechos[n]
    for p in piezas:
        col = c[COLOR[p.mat]]
        if p.nombre in ho: ma = tela(p.nombre, col, imagen(p.nombre, ho[p.nombre]), trama={"piel": 0, "tunica": trama}.get(p.mat, .11))
        elif p.mat == "suela": ma = uno("Suela", lambda: liso("Suela", col, .42, .05))
        else: ma = uno(p.mat, lambda: liso({"cordel": "Cordón", "cuero": "Correas"}.get(p.mat, p.mat), col, .60, .06))
        os_.append(A.objeto(p, r, M, [ma] + ([uno("revés " + p.mat, lambda: liso(f"Revés {p.mat}", col, dentro=True))] if p.op.get("reves") else []), None))
    return os_


def arbol(piezas, extra=()):
    """Lo que tapa a lo demás al proyectar. extra: [(puntos, caras)]."""
    V, F, k = [], [], 0
    for v, f in [(p.V, p.F) for p in piezas if p.op.get("sombra") is not False] + list(extra): V.append(v); F += [tuple(i + k for i in q) for q in f]; k += len(v)
    return BVHTree.FromPolygons([Vector(v) for v in np.concatenate(V)], F)


# ---- piel ------------------------------------------------------------------------------------------------------------------
def trama_uv(P, N, tri, uv, h, w):
    """Mapa de puntos y normales en la UV: (h, w, 3), (h, w, 3) y dónde hay malla."""
    MP, MN, hay = np.zeros((h, w, 3)), np.zeros((h, w, 3)), np.zeros((h, w), bool); X, Y = uv[..., 0] * w - .5, uv[..., 1] * h - .5
    for k in range(len(tri)):
        x, y = X[k], Y[k]; x0, x1, y0, y1 = max(int(np.floor(x.min() - .5)), 0), min(int(np.ceil(x.max() + .5)), w - 1), max(int(np.floor(y.min() - .5)), 0), min(int(np.ceil(y.max() + .5)), h - 1); de = (x[1] - x[0]) * (y[2] - y[0]) - (x[2] - x[0]) * (y[1] - y[0])
        if x1 < x0 or y1 < y0 or abs(de) < 1e-9: continue
        gx, gy = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1)); b = ((gx - x[0]) * (y[2] - y[0]) - (x[2] - x[0]) * (gy - y[0])) / de; c = ((x[1] - x[0]) * (gy - y[0]) - (gx - x[0]) * (y[1] - y[0])) / de; a = 1 - b - c; e = -.02; d = (a > e) & (b > e) & (c > e)
        if d.any(): q = np.stack([a[d], b[d], c[d]], 1); i, j = gy[d], gx[d]; MP[i, j] = q @ P[tri[k]]; MN[i, j] = q @ N[tri[k]]; hay[i, j] = True
    MN /= np.maximum(np.linalg.norm(MN, axis=-1, keepdims=True), 1e-9); return MP, MN, hay


ZONAS = {"brazos": (328, 500, 700, 860), "piernas": (640, 775, 700, 680), "cuello": (222, 330, 1500, 620)}   # alturas del papel y tamaño de cada carta


def cartas(o, P, W, n, J):
    """Reparte las caras del cuerpo en cartas cilíndricas (brazos, piernas y cuello) y escribe su UV «Pintura». Devuelve la zona de cada cara, sus triángulos y su UV."""
    me = o.data; do = np.array([g.split(".")[0].rstrip("123") for g in n])[np.argmax(W, 1)]; y = L.alto(P[:, 2]); capa = me.uv_layers.new(name="Pintura"); zona = np.full(len(me.polygons), -1); T_ = {k: ([], []) for k in ZONAS}
    ejes = {}
    for la, s in (("L", 1), ("R", -1)): a, b = J[f"antebrazo.{la}"]; ejes["brazos", s] = (a, (b - a) / np.linalg.norm(b - a)); a, b = J[f"pierna.{la}"]; ejes["piernas", s] = (a, (b - a) / np.linalg.norm(b - a))
    for f in me.polygons:
        vs = list(f.vertices); d = [do[v] for v in vs]; m = y[vs].mean(); s = 1 if P[vs, 0].mean() > 0 else -1; z = "brazos" if any(q in ("brazo", "antebrazo") for q in d) and m > 322 and "mano" not in d else "piernas" if any(q in ("pierna", "pie") for q in d) and m < 772 and "dedos" not in d and m > 634 else "cuello" if m < 326 and abs(P[vs, 0]).max() < .17 else None
        if not z: continue
        y0, y1, _, _ = ZONAS[z]
        if z == "cuello": c = np.array([0, L.py_(614)]); u = np.arctan2(P[vs, 0], -(P[vs, 1] - c[1])) / (2 * np.pi) + .5
        else: a, e = ejes[z, s]; R = P[vs] - a; R = R - np.outer(R @ e, e); u = (np.arctan2(s * R[:, 0], -R[:, 1]) / (2 * np.pi) + .75) % 1.0   # la costura, hacia el cuerpo
        if u.max() - u.min() > .5: u = np.where(u < .5, u + 1, u)
        u = .02 + u * .90; u = u if z == "cuello" else (u * .5 + (.5 if s < 0 else 0)); v = np.clip((y[vs] - y0) / (y1 - y0), -.05, 1.05); uv = np.stack([u, v], 1); zona[f.index] = list(ZONAS).index(z)
        for li, q in zip(f.loop_indices, uv): capa.data[li].uv = q
        for k in range(1, len(vs) - 1): T_[z][0].append((vs[0], vs[k], vs[k + 1])); T_[z][1].append((uv[0], uv[k], uv[k + 1]))
    return zona, {k: (np.array(a), np.array(b)) for k, (a, b) in T_.items()}


def _sirve_piel(z):
    def f(v, Q, P):
        x, y = Q[..., 0], Q[..., 1]
        if z == "cuello":
            if v == "F": return paso(y, 262 - ((x - 183) / 28) ** 2 * 13, 265 - ((x - 183) / 28) ** 2 * 13) * paso(-y, -322, -318) * paso(-np.abs(x - 183), -46, -40)
            if v == "P": return paso(y - np.interp(x, [590, 600, 615, 625, 632, 640, 650, 660], [243, 241, 235, 230, 237, 249, 259, 261]), 0, 3)
            return paso(y, 243, 247)
        if z == "piernas": return paso(-y, {"F": -711, "P": -718, "D": -714}[v], {"F": -707, "P": -714, "D": -710}[v])
        return np.ones(x.shape)
    return f


def piel(o, P, N, W, n, J, color, interior, H, tapa, cubre):
    """Pinta el cuerpo: materiales por zona y, donde lo tapa la ropa (cubre: por vértice), la tela de debajo."""
    zona, T_ = cartas(o, P, W, n, J); me = o.data; me.materials.clear(); me.materials.append(liso("Piel", color, .68, 0, .30))
    for z, (y0, y1, w, h) in ZONAS.items():
        MP, MN, hay = trama_uv(P, N, *T_[z], h, w); to, ti, co = proyectar(MP, MN, "piel", H, tapa, _sirve_piel(z)); co = co * hay; mu = paso(L.alto(MP[..., 2]), *{"brazos": (468, 487), "piernas": (698, 716), "cuello": (400, 401)}[z]); to = to * (1 - mu) + .68 * mu; ti = ti * (1 - mu); a = remate(to, ti, co, False, .68); me.materials.append(tela(f"Piel: {z}", color, imagen(f"Piel {z}", a), trama=0, viva=.30, uv="Pintura", tinta=.9)); print(f"  pintada piel {z}: visto {co[hay].mean():.0%}", flush=True)
    me.materials.append(liso("Paño interior", interior, .40)); cu = np.array([all(cubre[v] for v in f.vertices) for f in me.polygons]); me.polygons.foreach_set("material_index", np.where(cu, 4, np.where(zona >= 0, zona + 1, 0)).astype(np.int32)); me.update(); return T_
