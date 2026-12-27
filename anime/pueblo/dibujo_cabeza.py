"""Lleva el dibujo de una hoja de cabeza (calco_cabeza.py) a la cara, la barba, el pelo, las cejas y el cuello del modelo.

La hoja se proyecta de frente, de perfil (el otro lado, en espejo) y de espalda. Cada punto de la malla guarda en atributos su sitio en las tres vistas y cuánto le toca de cada una,
así que el dibujo va pegado a la piel y la sigue al hablar o gesticular. Los ojos, las cejas, la boca y el ceño siguen siendo piezas animadas: lo dibujado debajo se borra.
Los colores los pone la ficha: aquí solo se guarda tono, tinta y dónde hay pelo.
"""
import os
import cuerpo_robusto as CU, colores_pueblo
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
import acabado as A, craneo as CR, gama, pintura as PT, tema_anime as T
from cabeza import curva, paso
from filtros import gauss, muestra, rellena
from tema_anime import G

HOJAS = {"pastor": {"piel": "Piel morena", "pelo": "Pelo cano"}, "campesino": {"piel": "Piel aceituna", "pelo": "Pelo pardo"}}   # colores con los que está pintada cada hoja
VISTAS = {"F": 0, "P": 2, "D": 3}; DIR = {"F": (0, -1, 0), "P": (-1, 0, 0), "D": (0, 1, 0)}; CZ, CY, ANCHO, LADO = 1.57, -.03, .44, 640   # la cámara con la que se registró la hoja
_hecho = {}


def en_vista(P, v):
    """Puntos del mundo -> píxeles de la vista del modelo."""
    k = LADO / ANCHO; x = {"F": P[..., 0], "P": -(P[..., 1] - CY), "D": -P[..., 0]}[v]; return LADO / 2 + x * k, LADO / 2 - (P[..., 2] - CZ) * k


def escala(color): return [int(c[1:3], 16) / 255 * .30 + int(c[3:5], 16) / 255 * .59 + int(c[5:7], 16) / 255 * .11 for c in gama.GAMA[color][2]]


def _maximo(a, r):
    """Máximo en un cuadrado de lado 2r + 1."""
    for e in (0, 1): a = np.max([np.roll(a, k, e) for k in range(-r, r + 1)], 0)
    return a


def zonas_animadas(cara, x, y, v):
    """Píxeles de la hoja que tapan los ojos y las cejas, la boca y el ceño (1 = borrar). x, y: píxeles de la cara; de perfil, x es la profundidad."""
    y1 = 107 if cara.get("barba") else 99
    if v == "P": return np.maximum(paso(x, -14, -8) * paso(y, -20, -16) * paso(-y, -18, -14), paso(x, -52, -44) * paso(y, -44, -40) * paso(-y, 6, 10)), paso(x, -18, -12) * paso(y, y1 - 3, y1) * paso(-y, -126, -122), 0 * x
    a = np.abs(x); o, (ct, cb) = cara["ojo"], cara["ceja"]; en = lambda t, b, x0, x1, ar, ab: paso(a, x0 - 3, x0) * paso(-a, -x1 - 3, -x1) * paso(y, curva(t, a) - ar - 2, curva(t, a) - ar) * paso(-y, -curva(b, a) - ab - 2, -curva(b, a) - ab)
    return np.maximum.reduce([en(o["sup"], o["inf"], o["sup"][0][0] - 4, o["sup"][0][-1] + 10, 6.5, 3.5), en(ct, cb, ct[0][0] - 4, ct[0][-1] + 9, 8.5, 5), en(cb, o["sup"], 38, 112, 2, 2)]), paso(-a, -56, -51) * paso(y, y1 - 3, y1) * paso(-y, -126, -122), paso(a, 3, 5) * paso(-a, -27, -24) * paso(y, -54, -50) * paso(-y, 7, 10)


def doble(a):
    """Al doble de puntos, para que los bordes de la tinta salgan limpios."""
    h, w = a.shape; y, x = np.meshgrid((np.arange(2 * h) + .5) / 2 - .5, (np.arange(2 * w) + .5) / 2 - .5, indexing="ij"); return muestra(a, x, y)


def laminas(n, cara, ca, M):
    """Imágenes de la hoja por vista: «piel» (tono, tinta y pelo), «pelo» (tono, tinta y dónde hay pelo) y «oreja». ca: objeto de la cara; M: de su espacio al mundo."""
    if n in _hecho: return _hecho[n]
    d = np.load(os.path.join(PT.CONS, f"cabeza_{n}.npz")); eP, eC = (escala(HOJAS[n][k]) for k in ("piel", "pelo")); sal = {}; q0 = np.array([(0, 0, 0), (100, 100, 100)], float); m0 = CR.mundo(q0) @ M[:3, :3].T + M[:3, 3]; Q = CR.a_q(CU.leer(ca)); yy = np.arange(56, Q[:, 1].max(), 3.0); an = np.array([np.abs(Q[np.abs(Q[:, 1] - k) < 3, 0]).max(initial=0) for k in yy]); ba = Q[np.abs(Q[:, 0]) < 60, 1].max()
    for v, i in VISTAS.items():
        to, ti, q, de = d[f"tono{i}"] / 255.0, d[f"tinta{i}"] / 255.0, d[f"material{i}"].astype(int), d[f"dentro{i}"]; ti = np.clip(ti * 1.35 + .8 * (ti - gauss(ti, 1.6)), 0, 1); s, tx, ty = d[f"tr{i}"]; h, w = to.shape; X, Y = np.meshgrid((np.arange(w) - tx) / s, (np.arange(h) - ty) / s); u, z = en_vista(m0, v); fx, fy = (X - u[0]) / ((u[1] - u[0]) / 100), (Y - z[0]) / ((z[1] - z[0]) / 100)
        co = d[f"color{i}"] / 255.0; sat = (co.max(-1) - co.min(-1)) / np.maximum(co.max(-1), .01); arriba = Y < 470; q = np.where((q == 1) & arriba, np.where(gauss(sat, 1.5) > .27, 2, 3), q); q = np.where((q == 0) & de & arriba, 2, q)
        pel = -_maximo(-_maximo((q == 3).astype(float), 3), 3) > .5; q = np.where(pel & (q == 2) & (fy < 60), 3, q)   # los brillos del pelo, que por su color parecen piel
        oj, bo, ce = zonas_animadas(cara, fx, fy, v) if v != "D" else (0 * fx,) * 3; oreja = paso(-np.hypot((X - 319 + .10 * (Y - 338)) / 29, (Y - 340) / 53), -1.06, -.98) if v == "P" else 0 * fx; can = paso(gauss(de.astype(float), 4.0), .93, .99)
        cu = np.ones_like(fx)   # sin el cuello, que empieza en el canto de la mandíbula
        if v == "F": cu = np.where(fy > 60, paso(np.interp(fy, yy, an) - np.abs(fx), 5, 12) * paso(ba - fy, 4, 10), 1.0)
        if v == "P": cu = np.where((fy > 66) & (fx > -134), paso(fx - np.interp(fy, *cara["quijada"]), 9, 17), 1.0)
        pe, pi = (q == 3).astype(float), (q == 2).astype(float); quita = np.maximum(np.maximum(oj, bo), oreja)
        wp = paso(gauss(pi, 1.6), .80, .97) * can * (1 - quita) * cu; wc = paso(gauss(pe, 1.6), .80, .97) * can * cu; tp = rellena(np.interp(to, eP, PT.RAMPA), wp, .68); tc = rellena(np.interp(to, eC, PT.RAMPA), wc * (1 - oreja), .68)
        b = gauss(pe, .8); wb = (de & (q != 1)) * (1 - np.maximum(oj, oreja)) * cu; b = rellena(b, np.clip(gauss(wb, 1.0), 0, 1) * wb, 0.0); im = lambda k, *c: PT.imagen(f"Cabeza {n} {k} {v}", np.dstack([np.clip(e, 0, 1) for e in c])[::-1]); T2, C2, B2 = doble(tp), doble(tc), paso(doble(b), .35, .65); I2 = paso(doble(ti), .22, .80); m = lambda a: doble(a) * I2
        sal[v] = dict(tr=(s, tx, ty, w, h), np=(rellena(np.interp(to, eP, PT.RAMPA), paso(gauss(pi, 1.6), .80, .97) * can, .62), paso(ti, .22, .80), pi), piel=im("piel", T2 * (1 - B2) + C2 * B2, m(can * cu * (1 - np.maximum(quita, ce))), B2), pelo=im("pelo", C2, m(can * paso(gauss(pe, 2.5), .12, .30) * (1 - oreja)), paso(doble(gauss(np.maximum(pe, paso(ti, .5, .9) * paso(gauss(pe, 2.0), .10, .25) * (fy < -58)), 1.0)), .28, .60)))
        sal[v]["oreja"] = im("oreja", doble(rellena(np.interp(to, eP, PT.RAMPA), paso(gauss(pi, 1.6), .80, .97) * can, .55)), m(can * paso(gauss(pi, 1.5), .35, .6)), 0 * T2) if v != "D" else sal[v]["piel"]
    _hecho[n] = sal; return sal


def pegar(o, Lm, M, modo, casco=None):
    """Atributos del dibujo: sitio en cada vista (hF, hP, hD), reparto (hW), cuánta tinta (hT), lo que mira al suelo (hB) y lo que se recorta por el dibujo (hR). modo: «piel» mira hacia dónde está vuelta la malla;
    «pelo», hacia dónde lo está el casco (puntos y normales del mundo) en ese sitio; «frente», solo la vista de frente."""
    n = len(o.data.vertices); V, N = np.empty(n * 3), np.empty(n * 3); (o.data.shape_keys.key_blocks[0].data if o.data.shape_keys else o.data.vertices).foreach_get("co", V); o.data.vertices.foreach_get("normal", N); V, N = V.reshape(-1, 3), N.reshape(-1, 3); P = V @ M[:3, :3].T + M[:3, 3]; N = N @ M[:3, :3].T; N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9); Q = CR.a_q(V)
    if modo == "pelo":
        if casco: k = KDTree(len(casco[0])); [k.insert(p, i) for i, p in enumerate(casco[0])]; k.balance(); N = casco[1][[k.find(p)[1] for p in P]]
        e = P - np.array([0, CY - .012, 0]); e[:, 2] = 0; e /= np.maximum(np.linalg.norm(e, axis=1, keepdims=True), 1e-9); N = N * [1, 1, .3] + .6 * e; N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
    f = {v: np.abs(N[:, 0]) if v == "P" else np.maximum(N @ np.array(DIR[v], float), 0) for v in VISTAS}; w = np.stack([np.maximum(f[v] * (1.32 if v == "F" else 1), .02) ** 12 for v in VISTAS], 1); ti, bajo, rec, na = np.ones(n), np.zeros(n), np.zeros(n), np.zeros(n)
    if modo == "piel":
        ti = paso(np.maximum.reduce([f[v] for v in VISTAS]), .22, .45); bajo = paso(Q[:, 1], 100, 130) * paso(-N[:, 2], .78, .96); ti *= 1 - bajo
        if len(P) > 4000: w /= w.sum(1, keepdims=True); k = (paso(-np.abs(Q[:, 0]), -42, -33) * paso(Q[:, 1], 42, 54) * paso(-Q[:, 1], -108, -100))[:, None]; w = w * (1 - k) + k * np.array([1.0, 0, 0]); na = k[:, 0]   # la nariz, entera de frente
    if modo == "pelo" and casco: rec = paso(Q[:, 2], -50, -36) * paso(-np.abs(Q[:, 0]), -122, -112) * paso(Q[:, 1], -128, -118); w = w * (1 - rec[:, None]) + rec[:, None] * np.array([w.max() + 1e-6, 0, 0])
    if modo == "pelo": ti = paso(w.max(1) / w.sum(1), .55, .85)   # donde se reparten dos vistas, sin tinta: saldría doble
    if modo == "frente": w[:] = (1, 0, 0)
    w /= w.sum(1, keepdims=True); at = lambda k, tipo, c, a: o.data.attributes.new(k, tipo, "POINT").data.foreach_set(c, np.asarray(a, np.float32).ravel())
    for v in VISTAS: x, y_ = en_vista(P, v); s, tx, ty, W, H = Lm[v]["tr"]; at("h" + v, "FLOAT_VECTOR", "vector", np.stack([(s * x + tx + .5) / W, 1 - (s * y_ + ty + .5) / H, 0 * x], 1))
    at("hW", "FLOAT_VECTOR", "vector", w); [at(k, "FLOAT", "value", a) for k, a in (("hT", ti), ("hB", bajo), ("hR", rec), ("hN", na))]


def _mezcla_vistas(g, Lm, cual):
    """Tono, tinta y pelo ya repartidos entre las vistas."""
    at = lambda n: g.n("ShaderNodeAttribute", attribute_name=n); W = at("hW").outputs["Vector"]; s = None
    if cual == "piel": vt = g.n("ShaderNodeVectorTransform", vector_type="VECTOR", convert_from="WORLD", convert_to="OBJECT"); g.con(g.n("ShaderNodeNewGeometry").outputs["Incoming"], vt.inputs[0]); lado = g.m("ABSOLUTE", g.xyz(g.vm("NORMALIZE", vt.outputs[0]))[0]); W = g.mezcla(g.por(at("hN").outputs["Fac"], g.rampa(lado, .80, .90)), W, (0, 1, 0), "VECTOR")   # la nariz: de lado, con el dibujo de perfil
    W = g.xyz(W)
    for v, w in zip(VISTAS, W): t = g.n("ShaderNodeTexImage", image=Lm[v][cual], extension="EXTEND", interpolation="Linear"); g.con(at("h" + v).outputs["Vector"], t.inputs[0]); q = g.vm("SCALE", t.outputs[0], esc=w); s = q if s is None else g.vm("ADD", s, q)
    r, v, a = g.xyz(s); return r, g.por(v, at("hT").outputs["Fac"]), a, at


def material_piel(Lm, piel, barba, pelo):
    m = bpy.data.materials.new("Piel dibujada"); g = G(arbol=m.node_tree); to, ti, pe, at = _mezcla_vistas(g, Lm, "piel"); vi = A.luz_viva(g, .26); ba = at("hB").outputs["Fac"]; tp = g.suma(g.suma(g.por(to, g.resta(1, ba)), g.por(ba, .30)), vi); tb = g.suma(g.por(to, g.resta(1, g.por(ba, .5))), g.por(vi, .6))
    c = g.mezcla(g.rampa(at("alto").outputs["Fac"], 40, 60), A.rampa(g, tb, pelo, PT.RAMPA), A.rampa(g, tb, barba, PT.RAMPA)); c = g.mezcla(g.rampa(pe, .38, .62), A.rampa(g, tp, piel, PT.RAMPA), c); T._sale(g, g.mezcla(g.por(ti, .94), c, T.tono(PT.TINTA, "Sombra"))); m["gama"] = f"{piel}, {barba}, {pelo}"; m.diffuse_color = T.lin_de(piel); return m


def material_oreja(Lm, piel):
    m = bpy.data.materials.new("Oreja dibujada"); g = G(arbol=m.node_tree); to, ti, _, _ = _mezcla_vistas(g, Lm, "oreja"); T._sale(g, g.mezcla(g.por(ti, .94), A.rampa(g, g.suma(to, A.luz_viva(g, .26)), piel, PT.RAMPA), T.tono(PT.TINTA, "Sombra"))); m["gama"] = piel; m.diffuse_color = T.lin_de(piel); return m


def material_pelo(Lm, color, nombre="Pelo dibujado", linea=False):
    """linea: el mismo dibujo en el casco de contorno, y tinta donde la superficie se ve de canto."""
    m = bpy.data.materials.new(nombre); g = G(arbol=m.node_tree); to, ti, pe, at = _mezcla_vistas(g, Lm, "pelo"); c = g.mezcla(g.por(ti, .92), A.rampa(g, g.suma(to, g.por(A.luz_viva(g, .26), .6)), color, PT.RAMPA), T.tono(PT.TINTA, "Sombra"))
    if linea:
        vt = g.n("ShaderNodeVectorTransform", vector_type="NORMAL", convert_from="OBJECT", convert_to="WORLD"); g.con(at("guia").outputs["Vector"], vt.inputs[0]); f = g.m("ABSOLUTE", g.vm("DOT_PRODUCT", vt.outputs[0], g.n("ShaderNodeNewGeometry").outputs["Incoming"])); c = g.mezcla(g.rampa(f, .34, .58), T.tono(PT.TINTA, "Sombra"), c); m.use_backface_culling = m.use_backface_culling_shadow = m.use_backface_culling_lightprobe_volume = True
    T._sale(g, c); sa = next(n for n in m.node_tree.nodes if n.type == "OUTPUT_MATERIAL"); de = sa.inputs[0].links[0].from_socket; mx = g.n("ShaderNodeMixShader"); g.con(at("hR").outputs["Fac"] if linea else g.por(at("hR").outputs["Fac"], g.resta(1, pe)), mx.inputs[0]); g.con(de, mx.inputs[1]); g.con(g.n("ShaderNodeBsdfTransparent").outputs[0], mx.inputs[2]); g.con(mx.outputs[0], sa.inputs[0])   # el flequillo, con el corte de la hoja
    m["gama"] = color; m.diffuse_color = T.lin_de(color); return m


FUERA = ("Pómulo", "Mejilla", "Frente", "Bolsa", "Pata de gallo", "Surco", "Caballete", "Labio", "Aleta", "Narina", "Pliegue de oreja", "Brillos del pelo")   # líneas que ya trae el dibujo


def aplicar(n, cara, D, c):
    """D: {"cabeza": objetos, "pelo": objetos} ya colgados del esqueleto, que está en la postura de la hoja. Quita las líneas repetidas y pone el dibujo."""
    bpy.context.view_layer.update(); ca = next(o for o in D["cabeza"] if o.name == "Cabeza"); M = np.array(ca.matrix_world); Lm = laminas(n, cara, ca, M); mundo = lambda o, k: (lambda a: (o.data.vertices.foreach_get(k, a), a.reshape(-1, 3) @ M[:3, :3].T + (M[:3, 3] if k == "co" else 0))[1])(np.empty(len(o.data.vertices) * 3)); ho = next((o for o in D["pelo"] if o.name.startswith("Casco")), None); casco = (mundo(ho, "co"), mundo(ho, "normal")) if ho else None
    fuera = FUERA + (("Mandíbula",) if cara.get("puntas_barba") else ())
    for k in D:
        for o in [o for o in D[k] if o.name.startswith(fuera)]: D[k].remove(o); bpy.data.objects.remove(o)
    mp = material_piel(Lm, c["piel"], c.get("barba", c["pelo"]), c["pelo"]); mc = material_pelo(Lm, c["pelo"]); ml = material_pelo(Lm, c["pelo"], "Línea de rizos dibujada", True); mb = material_pelo(Lm, c.get("barba", c["pelo"]), "Barba dibujada")
    pegar(ca, Lm, M, "piel"); ca.data.materials[0] = mp; mo = material_oreja(Lm, c["piel"])
    for o in D["cabeza"] + D["pelo"]:   # contorno del grueso de la hoja
        q = o.modifiers.get("Línea")
        if q and not o.name.startswith("Puntas"): q.thickness *= 1.45
    for o in D["cabeza"]:
        if o.name.startswith("Ceja"): pegar(o, Lm, M, "frente"); o.data.materials[0] = mb
        if o.name.startswith("Oreja"): pegar(o, Lm, M, "piel"); o.data.materials[0] = mo
        if o.name.startswith("Puntas de la barba"): pegar(o, Lm, M, "pelo"); o.data.attributes["hT"].data.foreach_set("value", np.full(len(o.data.vertices), .25, np.float32)); o.data.materials[0] = mb
    for o in D["pelo"]:
        pegar(o, Lm, M, "pelo", casco); o.data.materials[0] = mc
        if o.name.startswith("Rizos"): o.data.materials[1] = ml
    return Lm


def cuello(Lm, cu, P, N, T_, D, tapa_v, color):
    """Vuelve a pintar el cuello con la hoja de la cabeza. P, N: el cuerpo en la postura de la hoja; T_: triángulos y UV del cuello; tapa_v: [(puntos, caras)] de lo que lo tapa."""
    _, _, w, h = PT.ZONAS["cuello"]; MP, MN, hay = PT.trama_uv(P, N, *T_, h, w); ca = next(o for o in D["cabeza"] if o.name == "Cabeza"); M = np.array(ca.matrix_world); V = CU.leer(ca) @ M[:3, :3].T + M[:3, 3]; Vs, Fs, k = [], [], 0
    for v, f in [*tapa_v, (V, [tuple(p.vertices) for p in ca.data.polygons])]: Vs.append(v); Fs += [tuple(i + k for i in q) for q in f]; k += len(v)
    b = BVHTree.FromPolygons([Vector(v) for v in np.concatenate(Vs)], Fs); num, den, nti, dti = (np.zeros((h, w)) for _ in range(4)); pa = 5
    for v in VISTAS:
        for sg in ((1, -1) if v == "P" else (1,)):
            d = np.array(DIR[v], float) * sg; fr = MN @ d; wv = paso(fr, .12, .55) * hay; x, y = en_vista(MP, v); s, tx, ty, W, H = Lm[v]["tr"]; X, Y = s * x + tx, s * y + ty; to, ti, pi = Lm[v]["np"]; wv = wv * muestra(paso(gauss(pi, 2.0), .75, .96), X, Y)
            g_ = np.zeros((-(-h // pa), -(-w // pa)))
            for a in range(g_.shape[0]):
                for e in range(g_.shape[1]):
                    i, j = min(a * pa + 2, h - 1), min(e * pa + 2, w - 1)
                    if wv[i, j] > .01: g_[a, e] = b.ray_cast(Vector(MP[i, j] + MN[i, j] * .003 + d * .003), Vector(d), 2)[0] is None
            yy, xx = np.meshgrid(np.arange(h), np.arange(w), indexing="ij"); wv = wv * paso(muestra(np.pad(g_, 1, mode="edge"), (xx - 2) / pa + 1, (yy - 2) / pa + 1), .55, .98); w3 = wv ** 4; num += muestra(to, X, Y) * w3; den += w3; q = (wv * paso(fr, .35, .6)) ** 6; nti += muestra(ti, X, Y) * q; dti += q
    con = paso(den, .002, .05); to = rellena(num / np.maximum(den, 1e-9), con, .62); ti = nti / np.maximum(dti, 1e-9) * paso(dti, .0005, .02); print(f"  cuello de la hoja: visto {con[hay].mean():.0%}", flush=True)
    m = next(m for m in cu.data.materials if m and m.name.startswith("Piel: cuello")); t = next(q for q in m.node_tree.nodes if q.type == "TEX_IMAGE"); t.image = PT.imagen("Piel cuello de la hoja", np.dstack([np.clip(to, 0, 1), np.clip(ti, 0, 1), 0 * to]))
