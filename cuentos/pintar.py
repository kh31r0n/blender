"""Los estilos de doble página, incluido Cuaderno, en Blender (EEVEE): «tinta» (tinta y grafito) y «gouache» (pintura luminosa), de 7 a 10 años, y «hojas» (pincel seco y luz de selva), el del mundo «Amigos gigantes».

Las formas son los contornos de mayores.json y gigantes.json (ver trazo.py). Cada una se vuelve una malla casi plana con la normal de un volumen
en «vol», la distancia al borde en «borde» y su posición de reposo en «dib», para que la textura viaje pegada a la forma.
"""
from functools import lru_cache
import numpy as np
import construir as CO
from construir import *
from mathutils.geometry import delaunay_2d_cdt
import trazo as TZ

DM, DG = [json.load(open(os.path.join(AQUI, f + ".json"))) for f in ("mayores", "gigantes")]
MAYORES = ("tinta", "gouache")
GIGANTES = ("hojas",)
DOBLES = MAYORES + GIGANTES   # figuras del catálogo de mayores y gigantes
SEP2 = {"tinta": 1.7, "gouache": 2.2, "hojas": 2.2, "anime": 2.2, "papel": 2.6, "acuarela": 1.9, "cuaderno": 1.35}   # distancia entre capas: de ella sale la sombra que cada pieza deja en la de atrás
PAGINAS_DOBLES = DOBLES + ("cuaderno",)  # Cuaderno usa los personajes y los objetos del pueblo
CERCA = GIGANTES + ESTILOS   # los niños de frente ancha: el pelo va más pegado para no manchar la cara de sombra
MANO = {"papel": .005, "acuarela": .014, "cuaderno": .006}   # lo que tiembla el corte de la tijera o el borde de la aguada
PAPEL = "#F4ECDD"
GRAFITO = "#2C2724"
_m = {}


@lru_cache(maxsize=1)
def dibujo_cuaderno(): return cuaderno.dibujar(D)

def datos(estilo): return dibujo_cuaderno() if estilo == "cuaderno" else DG if estilo in GIGANTES else D if estilo in ESTILOS else DM
def tonos2(c): return DM["colores"].get(c) or DG["colores"].get(c) or PALETA[c]
def mezcla(a, b, k): return tuple(x + (y - x) * k for x, y in zip(a, b))
def tintes(color, estilo, sat):
    """Los cuatro tonos ya preparados para el estilo: en tinta, casi todo se acerca al gris cálido y solo lo importante guarda su color."""
    T = [lin(h) for h in tonos2(color)]; piel = color.endswith("~"); sat = max(sat, .95) if piel else sat   # la piel conserva su calor: agrisada, parece enferma
    if estilo != "tinta": return T
    out = []; oscuro = sum(T[2][:3]) < .25   # el cabello negro y castaño no se aclara con el papel: quedaría más claro que la cara
    for i, t in enumerate(T):
        L = .2126 * t[0] + .7152 * t[1] + .0722 * t[2]; gris = tuple(L * k for k in (1.10, 1.0, .84)); q = mezcla(gris, t[:3], sat); out.append((*mezcla(q, lin(PAPEL)[:3], (0, .01, .04, .14)[i] if oscuro else (.02 + .03 * i if piel else .10 + .06 * i) if sat > .4 else (.0, .02, .10, .26)[i]), 1))
    return out


# ---------- Materiales ----------
def trama(g, pos, ang, paso, grueso, semilla):
    """Líneas de lápiz: 1 sobre la línea. grueso (0–1) las engorda; tiemblan, se cortan y cambian de presión."""
    c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang)); x = g.n("ShaderNodeSeparateXYZ"); g.con(pos, x.inputs[0])
    u = g.m("ADD", g.m("MULTIPLY", x.outputs[0], c), g.m("MULTIPLY", x.outputs[1], s)); u = g.m("ADD", u, g.m("MULTIPLY", g.ruido(.0022, pos, semilla % 3), 7.0)); q = g.m("DIVIDE", g.m("PINGPONG", u, paso / 2), paso / 2)
    corte = g.rampa(g.ruido(.034, pos, (semilla + 1) % 3), .30, .52, .55, 1); return g.m("MULTIPLY", g.rampa(g.m("SUBTRACT", q, grueso), .20, -.20), corte)


def pincel(g, pos, ang, esc, largo=5.0, canal=0):
    """Ruido estirado en la dirección de la pincelada."""
    mp = g.n("ShaderNodeMapping", vector_type="TEXTURE"); mp.inputs["Rotation"].default_value = (0, 0, math.radians(ang)); mp.inputs["Scale"].default_value = (largo, 1, 1); g.con(pos, mp.inputs[0]); return g.ruido(esc, mp.outputs[0], canal)


def material2(color, estilo, modo=None, sat=1.0, paso=1.15, luzx=0.0):
    """modo: None volumen, 0–3 un tono, «tinta» trazo, «rubor», «linea» contorno, «sombra» en el suelo."""
    if estilo == "cuaderno": return material(color, estilo, modo)
    if estilo in ESTILOS: return material(color, estilo, 0 if modo in ("tinta", "linea") else modo)   # los tres de 3 a 6 años, en construir.py
    nom = f"MY {estilo} {color} {modo} {sat:.2f} {paso} {luzx}"; m = bpy.data.materials.get(nom)
    if m: return m
    m = bpy.data.materials.new(nom); g = Nodos(m.node_tree); g.t.nodes.clear(); T = tintes(color, estilo, sat); som, med, sol, cla = T; m.diffuse_color = sol
    if modo is None and estilo == "gouache" and color.endswith("~") and sum(sol[:3]) < .4: som, med = mezcla(som, sol, .52), mezcla(med, sol, .45)   # como en construir.py: la sombra no puede tapar la boca
    pos = g.attr("dib", "Vector"); alfa = None; tinta = lin(GRAFITO)
    vol = g.n("ShaderNodeSeparateXYZ"); g.con(g.attr("vol", "Vector"), vol.inputs[0])
    if modo in ("tinta", "linea"):
        c = tinta if estilo == "tinta" else (mezcla(som, lin("#2A1B3A"), .38) if modo == "linea" else mezcla(som, (.012, .008, .02, 1), .35)) if estilo == "gouache" else (som if modo == "linea" else mezcla(som, lin("#1A120C"), .72))
        if estilo == "tinta": c = g.mez(g.rampa(g.ruido(.12, pos, 1), .42, .78, 0, .42), c, lin("#8A7F72"))   # el lápiz no cubre del todo
    elif isinstance(modo, int):
        c = T[modo]; v = g.m("ADD", luz(g), luzx)
        if estilo == "tinta": c = g.mez(g.m("MULTIPLY", g.rampa(v, .42, .05), g.m("MULTIPLY", trama(g, pos, 42, paso, .42, 1), .8)), c, tinta)
        else: c = g.mez(g.rampa(pincel(g, pos, 35, .06), .35, .75, 0, .22), c, T[max(0, modo - 1)]); c = g.mez(g.rampa(v, .45, .05, 0, .5), c, g.mez(1, c, lin("#8A80C0" if estilo == "gouache" else "#D9A794" if color.endswith("~") else "#5E9490"), "MULTIPLY"))
    elif estilo == "tinta":
        hueco = oclusion(g); n = g.ruido(.016, pos); v = g.m("ADD", g.m("ADD", luz(g), luzx), g.m("MULTIPLY", g.m("SUBTRACT", n, .5), .26)); v = g.m("SUBTRACT", v, g.m("MULTIPLY", hueco, .30))
        c = g.mez(g.rampa(v, .10, .50), med, sol); c = g.mez(g.rampa(v, .62, 1.05), c, cla); c = g.mez(g.rampa(g.ruido(.006, pos, 1), .38, .70, 0, .30), c, cla)   # aguada irregular
        piel = color.endswith("~"); fu = .24 if piel else .80   # en la cara, el lápiz apenas toca
        h = trama(g, pos, 48, paso, g.rampa(v, .60, .12, .02, .36), 1); c = g.mez(g.m("MULTIPLY", h, g.rampa(v, *((.34, .12) if piel else (.56, .36)), 0, fu)), c, tinta)
        h = trama(g, pos, -36, paso * 1.08, g.rampa(v, .24, .0, .04, .34), 2); c = g.mez(g.m("MULTIPLY", h, g.rampa(v, .18, .03, 0, 0 if piel else .68)), c, tinta)
        c = g.mez(g.m("MULTIPLY", g.rampa(g.ruido(.16, pos, 2), .42, .80), g.rampa(v, .95, .25, .04, .34)), c, tinta)   # grano del grafito
    elif estilo == "hojas":
        # Pincel seco: pocos tonos, muy planos, con el paso de uno a otro hecho de grano y cerdas. La luz amarillea y la sombra se va al verde azulado.
        piel = color.endswith("~"); hueco = oclusion(g); cer = pincel(g, pos, 64, .085, 9); gra = g.ruido(.42, pos, 1); man = g.ruido(.011, pos, 2); roto = g.m("ADD", g.m("MULTIPLY", g.m("SUBTRACT", cer, .5), .12 if piel else .46), g.m("MULTIPLY", g.m("SUBTRACT", gra, .5), .20 if piel else .42))
        v = g.m("SUBTRACT", g.m("ADD", g.m("ADD", luz(g), luzx + (.20 if piel else 0)), roto), g.m("MULTIPLY", hueco, .12 if piel else .30)); fria = mezcla(som[:3], lin("#0B3A40")[:3], .0 if piel else .22); hoja = sol[1] > sol[0] * .95 and sol[1] > sol[2] * 1.05; alta = mezcla(cla[:3], lin("#F9F3A6" if hoja else "#FFE9B0")[:3], .30)
        if piel: med, fria, alta = (*mezcla(med[:3], sol[:3], .45), 1), mezcla(som[:3], med[:3], .55), mezcla(sol[:3], cla[:3], .55)   # la piel, casi de un tono: con más contraste, la luz parece una mancha en las pieles oscuras
        c = g.mez(g.rampa(v, *((-.05, .22) if piel else (.05, .16))), (*fria, 1), med); c = g.mez(g.rampa(v, *((.14, .40) if piel else (.28, .42))), c, sol); c = g.mez(g.rampa(v, .88, 1.02, 0, .85), c, (*alta, 1)); c = g.mez(g.rampa(man, .40, .80, 0, .06 if piel else .26), c, med)
        c = g.mez(g.m("MULTIPLY", g.rampa(man, .56, .20, 0, .10 if piel else .24), g.rampa(v, .2, .5)), c, (*alta, 1)); c = c if piel else g.mez(g.m("MULTIPLY", g.rampa(cer, .60, .72, 0, .34), g.rampa(gra, .40, .56)), c, g.mez(g.rampa(v, .3, .6), (*fria, 1), (*mezcla(sol[:3], alta, .55), 1)))   # cerdas que dejan ver el tono vecino
        filo = g.m("MULTIPLY", g.rampa(g.attr("borde"), .15, .03), g.rampa(g.m("MULTIPLY", g.m("ADD", vol.outputs[0], vol.outputs[2]), .707), .35, .75)); c = g.mez(g.m("MULTIPLY", g.m("MULTIPLY", filo, g.rampa(v, .25, .6)), .60), c, (*alta, 1))
    else:
        piel = color.endswith("~"); hueco = oclusion(g); a = pincel(g, pos, 28, .034, 4.5); b = pincel(g, pos, 62, .075, 5, 1); v = g.m("ADD", g.m("ADD", luz(g), luzx + (.10 if piel else 0)), g.m("ADD", g.m("MULTIPLY", g.m("SUBTRACT", a, .5), .15 if piel else .34), g.m("MULTIPLY", g.m("SUBTRACT", b, .5), .08 if piel else .16))); v = g.m("SUBTRACT", v, g.m("MULTIPLY", hueco, .12 if piel else .26))
        fria = (*(x * k + a for x, k, a in zip(som, (.84, .80, 1.18), (.004, .002, .014))), 1)   # la sombra, hacia el violeta
        if piel: fria = (*mezcla([x * k for x, k in zip(som, (1.12, .90, .92))], med[:3], .35), 1)   # en la piel, hacia el rojo: el violeta y el azul la enfrían, y las más oscuras se ven moradas
        alta = g.mez(.45, sol, cla) if piel else g.mez(.34, sol, lin("#FFEFCB")); c = g.mez(g.rampa(v, .05, .20), fria, med); c = g.mez(g.rampa(v, .30, .52), c, sol); c = g.mez(g.rampa(v, .86, 1.06), c, alta)
        c = g.mez(g.rampa(g.ruido(.009, pos, 2), .40, .72, 0, .22), c, med); c = g.mez(g.m("MULTIPLY", rebote(g, vol), .16 if piel else .34), c, mezcla(sol, lin("#FFB48A"), .15) if piel else g.mez(.35, med, lin("#8EA2F0")) if sum(sol[:3]) > .5 else mezcla(med, lin("#7F8FD8"), .16))
        filo = g.m("MULTIPLY", g.rampa(g.attr("borde"), .20, .04), g.rampa(g.m("MULTIPLY", g.m("ADD", vol.outputs[0], vol.outputs[2]), .707), .45, .8)); c = g.mez(g.m("MULTIPLY", g.m("MULTIPLY", filo, g.rampa(v, .3, .6)), .30 if piel else .55), c, g.mez(.2 if piel else .5, cla, lin("#FFE2B0")))   # contraluz
    br = g.n("ShaderNodeAttribute", attribute_name="bruma", attribute_type="OBJECT"); c = g.mez(br.outputs["Alpha"], c, br.outputs["Color"])
    if modo == "rubor": alfa = g.m("MULTIPLY", g.rampa(g.attr("borde"), .0, .7), {"tinta": .34, "gouache": .46, "hojas": .62}[estilo]); c = T[2]
    if modo == "rubor" and estilo == "hojas": alfa = g.m("MULTIPLY", alfa, g.rampa(g.ruido(.30, pos, 1), .34, .58, .45, 1))   # moflete a grano de pincel
    if modo == "sombra":
        alfa = g.m("MULTIPLY", g.rampa(g.attr("borde"), .0, .6), .56); c = lin({"gouache": "#2F2A5E", "hojas": "#0B3A34"}.get(estilo, GRAFITO))
        if estilo == "tinta": alfa = g.m("MULTIPLY", g.rampa(g.attr("borde"), .0, .35), g.m("ADD", g.m("MULTIPLY", trama(g, pos, 84, 1.1, .42, 1), .60), .16))
    em = g.n("ShaderNodeEmission"); g.con(c, em.inputs[0]); sal = g.n("ShaderNodeOutputMaterial")
    if alfa is not None:
        t = g.n("ShaderNodeBsdfTransparent"); x = g.n("ShaderNodeMixShader"); g.con(alfa, x.inputs[0]); g.con(t.outputs[0], x.inputs[1]); g.con(em.outputs[0], x.inputs[2]); g.con(x.outputs[0], sal.inputs[0]); m.surface_render_method = "BLENDED"
    else: g.con(em.outputs[0], sal.inputs[0])
    return m


# ---------- Mallas ----------
def _dist(P, C):
    """Distancia de los puntos P al contorno C y la dirección hacia él."""
    A = C; B = np.roll(C, -1, 0); d = B - A; L = np.maximum((d ** 2).sum(1), 1e-9); t = np.clip(((P[:, None] - A) * d).sum(2) / L, 0, 1); Q = A + d * t[..., None]; D = np.linalg.norm(P[:, None] - Q, axis=2); i = D.argmin(1); q = Q[np.arange(len(P)), i]; D = D[np.arange(len(P)), i]; return D, q - P
def _dentro(P, C):
    x, y = P[:, 0:1], P[:, 1:2]; X, Y = C[:, 0], C[:, 1]; X2, Y2 = np.roll(X, -1), np.roll(Y, -1); return (((Y > y) != (Y2 > y)) & (x < (X2 - X) * (y - Y) / np.where(Y2 == Y, 1e-9, Y2 - Y) + X)).sum(1) % 2 == 1


_corte = {}
def rellena(p, volumen):
    """Triangula el contorno. Con volumen, añade puntos por dentro y calcula la normal de un cojín suave."""
    k = (tuple(map(tuple, p)), volumen)
    if k in _corte: return _corte[k]
    C = np.array(p, float); C = C[np.linalg.norm(C - np.roll(C, 1, 0), axis=1) > 1e-3]; n = len(C); pts = C; lo, hi = C.min(0), C.max(0)
    if volumen:
        w = min(hi - lo); s = max(.45, min(w / 7, 5)); gx, gy = np.meshgrid(np.arange(lo[0] + s / 2, hi[0], s), np.arange(lo[1] + s / 2, hi[1], s)); G = np.stack([gx.ravel(), gy.ravel()], 1); G = G[_dentro(G, C)] if len(G) else G
        if len(G): d, _ = _dist(G, C); G = G[d > s * .35]; pts = np.vstack([C, G]) if len(G) else C
    r = delaunay_2d_cdt([Vector(v) for v in pts.tolist()], [(i, (i + 1) % n) for i in range(n)], [], 1, 1e-4); V = np.array([v[:] for v in r[0]]); F = [f[:] for f in r[2]]; N = np.zeros((len(V), 3)); N[:, 2] = 1; b = np.ones(len(V))
    if volumen and len(V):
        d, q = _dist(V, C); R = max(d.max(), 1e-3); R = min(R, max(3.0, R * .8)); e = np.clip(1 - d / R, 0, 1); L = np.linalg.norm(q, axis=1); o = np.where(L[:, None] > 1e-3, q / np.maximum(L, 1e-9)[:, None], 0)
        t = np.roll(C, -1, 0) - np.roll(C, 1, 0); no = np.stack([t[:, 1], -t[:, 0]], 1); no /= np.maximum(np.linalg.norm(no, axis=1), 1e-9)[:, None]; area = (C[:, 0] * np.roll(C[:, 1], -1) - np.roll(C[:, 0], -1) * C[:, 1]).sum(); no *= 1 if area > 0 else -1
        for i in np.where(L <= 1e-3)[0]: o[i] = no[np.linalg.norm(C - V[i], axis=1).argmin()]
        N = np.stack([o[:, 0] * e, o[:, 1] * e, np.sqrt(np.maximum(0, 1 - e * e)) + .02], 1); ar = np.array([(f[i], f[(i + 1) % 3]) for f in F for i in range(3)]); gr = np.bincount(ar[:, 0], minlength=len(V)).clip(1)[:, None]; fijo = (d < 1e-3)[:, None]
        for _ in range(4): S = np.zeros_like(N); np.add.at(S, ar[:, 0], N[ar[:, 1]]); N = np.where(fijo, N, N * .4 + S / gr * .6)
        N /= np.linalg.norm(N, axis=1)[:, None]; b = np.minimum(d / max(d.max(), 1e-3), 1)
    _corte[k] = (V, F, N, b); return _corte[k]


class Capa2:
    """Junta formas en una malla. Los puntos se guardan en 2D para poder doblar brazos y piernas."""
    def __init__(s, estilo, sat=1.0, paso=1.15, linea=None, luzx=0.0, z=.055): s.e, s.sat, s.pt, s.lx, s.dz = estilo, sat, paso, luzx, z; s.li = {"tinta": .46, "gouache": .26, "hojas": .16, "cuaderno": .51}.get(estilo, 0) if linea is None else linea; s.v, s.f, s.n, s.b, s.d, s.mi, s.mats, s.z, s.nv = [], [], [], [], [], [], [], 0.0, 0
    def mat(s, c, m, sat=None):
        k = (c, m, s.sat if sat is None else sat)
        if k not in s.mats: s.mats.append(k)
        return s.mats.index(k)
    def pon(s, V, F, N, b, mi, z, off=(0, 0)): k = s.nv; V = np.asarray(V, float); s.v.append(np.column_stack([V[:, 0], np.full(len(V), -z), V[:, 1]])); s.n.append(np.column_stack([N[:, 0], -N[:, 2], N[:, 1]])); s.b.append(b); s.d.append(np.column_stack([V[:, 0] + off[0], V[:, 1] + off[1], np.zeros(len(V))])); s.f += [tuple(k + i for i in f) for f in F]; s.mi += [mi] * len(F); s.nv += len(V)
    def forma(s, q, color, semilla=0, sat=None):
        m = q.get("m"); m = "tinta" if s.e == "tinta" and m == 0 and color == "Caoba" else m; rr = random.Random(semilla); off = (rr.uniform(0, 80), rr.uniform(0, 80)); s.z += s.dz; V, F, N, b = rellena(q["p"], m is None or m in ("rubor", "sombra"))
        if s.e == "papel" and m is None: s.z += .26; N = N * (.5, .5, 1); N /= np.linalg.norm(N, axis=1)[:, None]   # cartulina: cada pieza tiene su grueso y va apenas abombada
        if s.e in MANO and m is None and len(V):
            a = MANO[s.e] * min(V.max(0) - V.min(0)); k = 5.5 / max(min(V.max(0) - V.min(0)), .5); u, w = V[:, 0] * k + off[0], V[:, 1] * k + off[1]; V = V + a * np.stack([np.sin(u + 1.7 * w) + .6 * np.sin(2.3 * u - 1.1 * w), np.sin(w - 1.4 * u) + .6 * np.sin(2.1 * w + 1.3 * u)], 1) * np.clip(1.6 - 2 * b, 0, 1)[:, None]
        if len(F): s.pon(V, F, N, b, s.mat(color, m, sat), s.z, off)
        l = q.get("l", 1) * s.li if m is None else 0
        if l: s.contorno(q["p"], l, s.mat(color, "linea", sat), rr, off)
    def contorno(s, p, l, mi, rr, off):
        """Una línea a pluma alrededor de la forma, más gruesa abajo a la izquierda, donde cae la sombra."""
        C = np.array(p, float); C = C[np.linalg.norm(C - np.roll(C, 1, 0), axis=1) > 1e-3]; n = len(C); t = np.roll(C, -1, 0) - np.roll(C, 1, 0); no = np.stack([t[:, 1], -t[:, 0]], 1); no /= np.maximum(np.linalg.norm(no, axis=1), 1e-9)[:, None]
        if (C[:, 0] * np.roll(C[:, 1], -1) - np.roll(C[:, 0], -1) * C[:, 1]).sum() < 0: no = -no
        L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]); a, bb = rr.uniform(0, 6), rr.uniform(0, 6); tam = min(C.max(0) - C.min(0)); l = min(l, .10 * tam + .06); som = -(no @ np.array([.707, .707])); w = l * (.62 + .30 * som + .22 * np.sin(L * .55 + a) + .14 * np.sin(L * 1.7 + bb)); w = np.maximum(w, l * .12)
        V = np.vstack([C + no * (w * .5)[:, None], C - no * (w * .5)[:, None]]); F = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]; N = np.tile([0, 0, 1.0], (2 * n, 1)); s.pon(V, F, N, np.full(2 * n, .5), mi, s.z + s.dz * .45, off)
    # ---------- atajos para miles de pinceladas ----------
    def manchas(s, M, color, modo, z, n=7, sat=None):
        """M: filas (x, y, rx, ry, giro en radianes). Pinceladas planas de un tono."""
        M = np.asarray(M, float)
        if not len(M): return
        t = np.linspace(0, 2 * np.pi, n, endpoint=False); X, Y = np.cos(t), np.sin(t); c, g = np.cos(M[:, 4:5]), np.sin(M[:, 4:5]); x = M[:, 0:1] + M[:, 2:3] * X * c - M[:, 3:4] * Y * g; y = M[:, 1:2] + M[:, 2:3] * X * g + M[:, 3:4] * Y * c; k = len(M); V = np.stack([x.ravel(), y.ravel()], 1)
        s.pon(V, [tuple(range(i * n, i * n + n)) for i in range(k)], np.tile([0, 0, 1.0], (k * n, 1)), np.full(k * n, .5), s.mat(color, modo, sat), z)
    def briznas(s, B, color, modo, z, sat=None):
        """B: filas (x, y, alto, ancho, inclinación). Hierba: cada brizna es una hoja curva y afilada."""
        B = np.asarray(B, float)
        if not len(B): return
        x, y, h, w, i = B.T; V = np.stack([np.stack([x - w / 2, y], 1), np.stack([x + w / 2, y], 1), np.stack([x + w * .42 + i * .35, y + h * .5], 1), np.stack([x + i, y + h], 1), np.stack([x - w * .42 + i * .35, y + h * .5], 1)], 1).reshape(-1, 2); k = len(B); s.pon(V, [tuple(range(j * 5, j * 5 + 5)) for j in range(k)], np.tile([0, 0, 1.0], (k * 5, 1)), np.full(k * 5, .5), s.mat(color, modo, sat), z)
    def hecho(s, nombre, col):
        me = bpy.data.meshes.new(nombre); V = np.concatenate(s.v); me.from_pydata(V.tolist(), [], s.f); N = np.concatenate(s.n)
        for n, v in (("vol", N), ("dib", np.concatenate(s.d))): me.attributes.new(n, "FLOAT_VECTOR", "POINT").data.foreach_set("vector", v.astype(np.float32).ravel())
        me.attributes.new("borde", "FLOAT", "POINT").data.foreach_set("value", np.concatenate(s.b).astype(np.float32)); me.polygons.foreach_set("material_index", s.mi); me.polygons.foreach_set("use_smooth", [True] * len(s.f))
        for c, m, sat in s.mats: me.materials.append(material2(c, s.e, m, sat, s.pt, s.lx))
        o = bpy.data.objects.new(nombre, me); col.objects.link(o); o["grueso"] = s.z; return o, V, N


def mancha_suelo(estilo, an, col, nombre):
    c = Capa2(estilo)
    for x, y, w, h, g in ((-an * .42, an * .05, an * 1.05, an * .13, 3), (0, 0, an * .62, an * .09, 0)): c.forma(TZ.O(x, y, w, h, "Añil", "sombra", g, 24), "Añil", 3)
    o, *_ = c.hecho(nombre, col); o.visible_shadow = False; return o


# ---------- Personajes ----------
_capas = MALLAS
PEGA2 = {"piernaI": .5, "torso": .9, "cabeza": .8, "ojos": .12, "boca": .1, "pelo": .5, "frente": .12, "delante": .5, "brazoI": 1.0}


class PersonajeM:
    """Un personaje de 7 a 10. `pose(M, t)` lo coloca en el instante t del bucle."""
    def __init__(s, quien, pose, estilo, col=None, sat=None):
        col = col or bpy.context.scene.collection; s.e = estilo; s.D = D = datos(estilo); amigo = D.get("amigos", {}).get(quien) if isinstance(quien, str) else None; s.P = (amigo or D)["poses"][pose]; sat = {"tinta": .62}.get(estilo, 1.0) if sat is None else sat
        if amigo: q = amigo["cuerpos"][s.P["cuerpo"]]; roles = {}; grupos = [q["piezas"], q["caras"][s.P["cara"]]]; s.clave = quien
        elif isinstance(quien, str): q = D["secundarios"][quien]; roles = {"piel": q["piel"], "pelo": q["pelo"]}; grupos = [q.get("base", {}), q.get("extra", {}).get(pose, {}), q["piezas"], q["caras"][s.P["cara"]]]; s.clave = quien
        else: q = D["protagonista"][quien["genero"]]; pe = q["peinados"][quien["peinado"]]; roles = {"piel": D["pieles"][quien["piel"]]["color"], "pelo": pe["colores"][quien["piel"]]}; grupos = [q["base"], s.P.get("extra", {}), q["ropas"][quien["ropa"]]["piezas"], q["caras"][s.P["cara"]], pe["piezas"]]; s.clave = "-".join(quien[k] for k in ("genero", "piel", "peinado", "ropa"))
        s.clip = D["movimientos"][(amigo or q)["set"]][pose]["pistas"]
        s.h = q["huesos"]; s.capas = []; fondo = 0.0; an = {"perro": 34, "pajarita": 15, "panadero": 30, "abuela": 26, "hermanita": 16, "oso": 92, "rana": 86, "caracol": 104, "zorro": 74, "gato": 72, "raton": 16, "pajarito": 15, "mariposa": 12}.get(s.clave, 20); s.asiento = q.get("asiento"); s.sombra = mancha_suelo(estilo, an, col, f"Sombra {s.clave}"); s.sombra.hide_render = pose.startswith("monta")   # montado no pisa el suelo
        for i, cp in enumerate(q["capas"]):
            formas = [f for g in grupos for f in g.get(cp["n"], [])]
            if not formas: continue
            dob = pose if "h2" in cp else ""; k = json.dumps([estilo, sat, cp["n"], dob, id(q["huesos"]), [(f, roles.get(f["c"], f["c"])) for f in formas]], sort_keys=True)
            if k in _capas: me, V, N, gr = _capas[k]; o = bpy.data.objects.new(f"{s.clave} {cp['n']}", me); col.objects.link(o)
            else:
                c = Capa2(estilo, sat)
                for j, f in enumerate(formas): c.forma(f, roles.get(f["c"], f["c"]), i * 100 + j)
                o, V, N = c.hecho(f"{s.clave} {cp['n']}", col); gr = c.z; _capas[k] = (o.data, V, N, gr)
            if "h2" in cp:
                # Solo se comparte una malla animada si coincide también la fase.
                # La rejilla de biblioteca usa una fase común. En escena cada actor es independiente.
                if col != bpy.context.scene.collection:
                    o.data = o.data.copy()
                s._dobla(cp, o.data, V, N, evaluar(s.clip, 0))
            if s.capas: fondo += SEP2[estilo] * PEGA2.get(cp["n"], 1) * (.4 if estilo in CERCA and cp["n"] == "pelo" else 1)
            s.capas.append((o, cp, V, N, fondo)); fondo += gr
        s.grueso = fondo
    def _dobla(s, cp, me, V, N, mov):
        """Mezcla hasta tres huesos. Cada pasada parte de la malla de reposo."""
        W = V.copy()
        angulo = np.zeros(len(V))
        for b in [cp.get("h3"), cp["h2"]]:
            if not b or not mov.get(b, {}).get("r"):
                continue
            px, py = s.h[b]
            corte, ancho = (py, py * .42) if b == cp.get("h3") else (cp["corte"], cp["ancho"])
            u = np.clip((corte + ancho - V[:, 2]) / (2 * ancho), 0, 1)
            w = u * u * (3 - 2 * u)
            a = math.radians(mov[b]["r"])
            angulo += a * w
            x, y = W[:, 0] - px, W[:, 2] - py
            W[:, 0] += ((math.cos(a)-1)*x - math.sin(a)*y) * w
            W[:, 2] += (math.sin(a)*x + (math.cos(a)-1)*y) * w
        c, q = np.cos(angulo), np.sin(angulo)
        M = N.copy()
        M[:, 0] = N[:, 0] * c - N[:, 2] * q
        M[:, 2] = N[:, 0] * q + N[:, 2] * c
        me.vertices.foreach_set("co", W.astype(np.float32).ravel())
        me.attributes["vol"].data.foreach_set("vector", M.astype(np.float32).ravel())
        me.update()

    def ambiente(s, color, k):
        """Tiñe el personaje con la luz del sitio (la noche, por ejemplo)."""
        for o, *_ in s.capas: o["bruma"] = (*lin(color)[:3], k)
    def pose(s, M, t, desfase=0.0):
        mov = evaluar(s.clip, t + desfase)
        B = TZ.matrices(s.D, s.h, mov, t); y = max(0, B["raiz"][5]); q = max(.45, 1 - y / 44); s.sombra.matrix_world = Matrix.Translation(M.to_3x3() @ Vector((0, 1.0, 0))) @ M @ Matrix.Translation((0, 0, 1.0)) @ Matrix.Diagonal((q, 1, q, 1))
        for o, cp, V, N, z in s.capas:
            a, b, c, d, e, f = B[cp["h"]]; o.matrix_world = Matrix.Translation(M.to_3x3() @ Vector((0, -z, 0))) @ M @ Matrix(((a, 0, b, c), (0, 1, 0, 0), (d, 0, e, f), (0, 0, 0, 1)))
            if "h2" in cp and any(isinstance(s.clip.get(cp.get(key), {}).get("r"), list) for key in ("h2", "h3")):
                s._dobla(cp, o.data, V, N, mov)



class Objeto:
    """Un esqueleto por objeto, una malla por tramo contiguo de pintura."""
    def __init__(s, nombre, estilo, col=None):
        col = col or bpy.context.scene.collection
        doble = estilo in DOBLES
        obj = (datos(estilo) if doble else D)["objetos"][nombre]
        s.rig = obj["esqueleto"]
        formas = obj["formas"]
        s.capas = []
        indice, fondo = 0, 0
        for h, n in s.rig["capas"]:
            c = Capa2(estilo) if doble else Capa(estilo)
            for j in range(indice, indice+n):
                c.forma(formas[j], formas[j]["c"], semilla=900+j)
            hecho = c.hecho(f"{nombre} {h}", col)
            s.capas.append((hecho[0] if doble else hecho, h, fondo))
            fondo += c.z
            indice += n
        s.som = None
        if nombre != "cometa":
            if doble:
                an = max(abs(x) for q in formas for x, _ in q["p"])
                s.som = mancha_suelo(estilo, min(an * 1.05, 22), col, "Sombra " + nombre)
            else:
                an = max(q["x"] + q["w"] / 2 for q in formas)
                s.som = sombra(estilo, an * 1.7).hecho("Sombra " + nombre, col)
                s.som.visible_shadow = False

    def pose(s, x, y, z, t, k=1.0):
        mov = evaluar(s.rig["pistas"], t)
        B = TZ.matrices(s.rig, s.rig["huesos"], mov, 0)
        base = Matrix.Translation((x, z, y)) @ Matrix.Scale(k, 4)
        if s.som:
            raiz = mov.get("raiz", {})
            q = max(.45, 1 - raiz.get("y", 0)/34)
            s.som.matrix_world = base @ Matrix.Translation((raiz.get("x", 0), 1.2, 1)) @ Matrix.Diagonal((q, 1, q, 1))
        for o, h, fondo in s.capas:
            a,b,c,d,e,f = B[h]
            o.matrix_world = base @ Matrix(((a,0,b,c), (0,1,0,-fondo), (d,0,e,f), (0,0,0,1)))


ObjetoM = Objeto


def escena2(estilo, ancho, alto, muestras=16, transparente=True):
    _capas.clear(); _corte.clear(); bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.engine = "BLENDER_EEVEE"; sc.eevee.taa_render_samples = muestras
    sc.view_settings.view_transform = "Standard"; sc.render.film_transparent = transparente; sc.render.resolution_x, sc.render.resolution_y = ancho, alto; sc.render.resolution_percentage = 100
    w = bpy.data.worlds.new("Mundo"); w.node_tree.nodes["Background"].inputs[1].default_value = 0; sc.world = w; l = bpy.data.lights.new("Sol", "SUN"); l.energy = 3.75; l.angle = .10; o = bpy.data.objects.new("Sol", l); o.rotation_euler = SOL.to_track_quat("-Z", "Y").to_euler(); sc.collection.objects.link(o); return sc
