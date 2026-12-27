"""Zapato de cordones con puntera, y manos. Se modela sobre el pie del cuerpo en la postura de la lámina."""
import math
import numpy as np
from cabeza import catmull, curva, paso
from traje import Pieza, caras, t_, tira, orienta

LARGO = .272
# s: fracción del largo desde el talón
MEDIO = t_((0, .001), (.012, .016), (.04, .0255), (.10, .0325), (.22, .0345), (.38, .0345), (.50, .0395), (.62, .0455), (.72, .0475), (.80, .0455), (.88, .0368), (.94, .0275), (.98, .0165), (1.0, .001))   # medio ancho
ALTO = t_((0, .030), (.02, .056), (.06, .072), (.14, .084), (.24, .091), (.34, .088), (.42, .078), (.52, .064), (.62, .0525), (.72, .0445), (.80, .0392), (.88, .0338), (.94, .0265), (.98, .0168), (1.0, .006))   # alto de la pala sobre la suela
PISO = t_((0, .0225), (.25, .0225), (.34, .0205), (.48, .0125), (.62, .0100), (.80, .0112), (.90, .0140), (1.0, .0190))   # alto de la suela por arriba
EJE_ = t_((0, 0), (.35, .0), (.6, .003), (.8, .0055), (1.0, .0025))   # curva hacia dentro (+ = hacia el dedo gordo)


class Horma:
    """Lleva (s, lateral, alto) al mundo para el pie de un lado."""
    def __init__(s, r_joint, lado):
        to, bo, pu = r_joint; e = np.array([pu[0] - to[0], pu[1] - to[1], 0]); s.e = e / np.linalg.norm(e); s.la = np.array([-s.e[1], s.e[0], 0]) * lado; s.la = s.la if s.la[0] * lado < 0 else -s.la   # hacia el pie de al lado
        s.o = np.array([to[0], to[1], 0]) - s.e * .062; s.lado = lado; s.bola = float((np.array(bo) - s.o) @ s.e) / LARGO
    def __call__(s, k, y, z): k, y, z = np.broadcast_arrays(k, y, z); return s.o + s.e * (np.asarray(k) * LARGO)[..., None] + s.la * np.asarray(y)[..., None] + np.array([0, 0, 1.]) * np.asarray(z)[..., None]
    def pala(s, k, f, d=0.0):
        """Superficie de la pala: f de -1 (fuera) a 1 (dentro)."""
        k, f = np.broadcast_arrays(np.asarray(k, float), np.asarray(f, float)); m, h, z = curva(MEDIO, k) + d, curva(ALTO, k) + d, curva(PISO, k); a = (f + 1) * math.pi / 2; n = 2.35 - .25 * paso(k, .3, .6); c, q = np.cos(a), np.sin(a); y = -np.sign(c) * np.abs(c) ** (2 / n) * m; al = np.abs(q) ** (2 / (n + .15)) * h; cresta = 1 - .22 * paso(k, .35, .5) * paso(k, .8, .6) * np.abs(y / m) ** 1.5; al = al * cresta; y = y * (1 - .13 * paso(al, .040, .088)); return s(k, y + curva(EJE_, k), z + al)


def zapato(h, la):
    nu, nv = 70, 41; k = .5 - .5 * np.cos(np.linspace(0, math.pi, nu)); f = np.linspace(-1, 1, nv); V = h.pala(k[:, None], f[None]).reshape(-1, 3); F = caras(nu, nv); s = -1 if h.lado > 0 else 1; F = orient_fuera(V, F); uv = np.stack(np.meshgrid(np.linspace(0, 1, nv), k), -1).reshape(-1, 2)
    P = [Pieza(f"Zapato.{la}", V, F, uv, None, "cuero", contorno=.0024)]
    # suela y tacón
    m = 60; k2 = np.r_[np.linspace(0, .262, 24), .264, np.linspace(.27, 1, m)]; B = []; n = len(k2); mw = curva(MEDIO, k2) + .0014 * paso(k2, .0, .02) * paso(k2, 1.0, .98); ej = curva(EJE_, k2); z1 = curva(PISO, k2) + .0012; z0 = np.where(k2 < .2635, 0, z1 - .0095 + .0012); z0 = np.where((k2 > .2635) & (k2 < .5), z0 + 0, z0); z0 = np.where(k2 >= .5, np.maximum(z1 - .0112, 0) * paso(k2, .45, .55) + 0, z0); z0 = np.where(k2 > .74, .0095 * ((k2 - .74) / .26) ** 2 + .0045 * paso(k2, .955, 1), z0); z0 = np.where((k2 >= .2635) & (k2 < .56), np.maximum(z0, (z1 - .0085) * paso(k2, .56, .50)), z0)
    kk = np.where(k2 < .5, k2 - .007 * paso(k2, .03, 0), k2 + .009 * paso(k2, .96, 1)); fil = [h(kk, ej - mw, z1), h(kk, ej - mw, z0), h(kk, ej + mw, z0), h(kk, ej + mw, z1)]; V = np.concatenate(fil); F = [(a * n + i, a * n + i + 1, b * n + i + 1, b * n + i) for a, b in ((0, 1), (1, 2), (2, 3), (3, 0)) for i in range(n - 1)] + [(0, n, 2 * n, 3 * n), (n - 1, 4 * n - 1, 3 * n - 1, 2 * n - 1)]; P.append(Pieza(f"Suela.{la}", V, orient_fuera(V, F), np.zeros((len(V), 2)), None, "suela", contorno=.0022, duro=True))
    # costuras: puntera, pala, y cordones
    def linea(n_, pts, g, forma="igual", sal=.0005): q = catmull(pts, 46); C = h.pala(q[:, 0], q[:, 1], .0004); D = h.pala(q[:, 0], q[:, 1], .0044); N = D - C; N /= np.linalg.norm(N, axis=1, keepdims=True); P.append(tira(f"{n_}.{la}", C, N, g, None, forma, sal))
    linea("Puntera", [(.735, -.80), (.752, -.5), (.760, 0), (.752, .5), (.735, .80)], .0022); linea("Puntera 2", [(.722, -.80), (.739, -.5), (.747, 0), (.739, .5), (.722, .80)], .0010)
    linea("Pala fuera", [(.235, -.99), (.245, -.90), (.275, -.79), (.335, -.70), (.42, -.65), (.49, -.56), (.535, -.38), (.555, -.18), (.558, 0)], .0026); linea("Pala dentro", [(.235, .99), (.245, .90), (.275, .79), (.335, .70), (.42, .65), (.49, .56), (.535, .38), (.555, .18), (.558, 0)], .0026); linea("Boca", [(.565, 0), (.50, .02), (.42, .0), (.34, .0)], .0022, "fino")
    linea("Talón", [(.17, -.98), (.16, -.6), (.10, -.35), (.02, -.12)], .0016, "fino")
    for i, a in enumerate((.385, .425, .465, .505, .54)):   # cada cordón, ancho y negro, con su lomo claro encima
        w = .30 - .016 * i; q = [(a + .006, -w), (a - .004, 0), (a + .006, w)]; linea(f"Cordón {i + 1}", q, .0062, "igual", .0014); linea(f"Cordón {i + 1}, lomo", q, .0022, "fino", .0022); P[-1].mat = "cordon"
    # cerco: la línea entre el cuero y la suela
    for n_, s_ in (("fuera", -1), ("dentro", 1)):
        for z_, g_, o_, m_ in ((.0004, .0028, .0, "tinta"),): k_ = .5 - .5 * np.cos(np.linspace(0, math.pi, 160)); fu = paso(k_, 0, .012) * paso(k_, 1, .985); kk_ = np.where(k_ < .5, k_ - .007 * paso(k_, .03, 0), k_ + .009 * paso(k_, .96, 1)) + .0014 / LARGO * (1 - fu) * np.sign(k_ - .5); y_ = curva(EJE_, k_) + s_ * (curva(MEDIO, k_) + .0014 * paso(k_, .0, .02) * paso(k_, 1.0, .98) + .0012 * fu - .0012 * (1 - fu) + o_); C = h(kk_, y_, curva(PISO, k_) + .0012 + z_); d = np.gradient(C, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True); N = np.cross(d, [0, 0, 1.0]); N *= np.where(np.einsum('ij,ij->i', N, C - h(.5, 0, 0)) < 0, -1, 1)[:, None]; P.append(tira(f"Cerco {n_}.{la}", C, N, g_, None, "igual", .0002)); P[-1].mat = m_
    for p in P:
        k_ = ((p.V - h.o) @ h.e) / LARGO; w = paso(k_, h.bola - .07, h.bola + .07); p.W = {f"pie.{la}": 1 - w, f"dedos.{la}": w}
    return P


def orient_fuera(V, F):
    c = V.mean(0); s = 0
    for f in F[:: max(1, len(F) // 200)]: a, b, d = V[f[0]], V[f[1]], V[f[2]]; s += np.cross(b - a, d - b) @ (a - c)
    return F if s > 0 else [q[::-1] for q in F]


def construir(J):
    P = []
    for la, lado in (("R", -1), ("L", 1)): h = Horma((J[f"pie.{la}"][0], J[f"dedos.{la}"][0], J[f"dedos.{la}"][1]), lado); P += zapato(h, la)
    return P
