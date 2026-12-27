"""Proporciones de la cara a partir de la hoja de tres vistas: puntos marcados a mano en cada vista -> posición 3D de cada rasgo y cámara de cada dibujo.

    python3 resolver_cara.py        (escribe cara.json)

Un punto lateral se marca en los dos lados (I = izquierda del dibujo de frente) y comparte |x|, y, z. Ejes del resultado, en píxeles del dibujo
de frente: x hacia la derecha del dibujo, y hacia abajo desde el centro del iris, z hacia quien mira. Cámara ortográfica con escala, giro, picado y ladeo.
"""
import json, os
import numpy as np

EJE = 279.4
# nombre: {vista: {lado: (x, y)}}; C = centro. Vistas: F frente, A = mira a la derecha del dibujo, B = mira a la izquierda
P = {
 "ojo fuera": {"F": {"I": (192, 296), "D": (365.5, 296)}, "A": {"I": (809.5, 321.4), "D": (940.9, 292.6)}, "B": {"D": (1367.7, 302.8), "I": (1222.3, 291.7)}},
 "ojo dentro": {"F": {"I": (247, 302), "D": (311, 302)}, "A": {"I": (864.2, 320.5), "D": (910.5, 313.2)}, "B": {"D": (1310.5, 307.4), "I": (1259.5, 303.7)}},
 "iris": {"F": {"I": (225, 299), "D": (334, 299)}, "A": {"I": (844.2, 321.4), "D": (924.2, 305)}, "B": {"D": (1333.2, 303.7), "I": (1242.6, 298.3)}},
 "ceja fuera": {"F": {"I": (177, 273), "D": (379, 272)}, "A": {"I": (791.8, 301.7)}, "B": {"D": (1384, 279.2)}},
 "ceja pico": {"F": {"I": (200, 256), "D": (358, 256)}, "A": {"I": (824.5, 281.9)}, "B": {"D": (1352.8, 262.3), "I": (1216.8, 253.7)}},
 "ceja dentro": {"F": {"I": (250, 265), "D": (307, 265)}, "A": {"I": (887.8, 284), "D": (923, 274)}, "B": {"D": (1289, 270.8), "I": (1251.7, 267.7)}},
 "punta nariz": {"F": {"C": (279.5, 366)}, "A": {"C": (926.9, 378.6)}, "B": {"C": (1249.5, 365.5)}},
 "base nariz": {"F": {"C": (280, 383)}, "A": {"C": (906, 391.9)}, "B": {"C": (1268.6, 381.4)}},
 "aleta": {"F": {"I": (251.5, 364), "D": (307.5, 364)}, "A": {"I": (874.9, 379.5)}, "B": {"D": (1301.9, 366.8)}},
 "comisura": {"F": {"I": (236, 411), "D": (323.5, 410.5)}, "A": {"I": (854.5, 426.3), "D": (917.3, 412.3)}, "B": {"D": (1324.5, 414.6), "I": (1250.8, 408.3)}},
 "boca": {"F": {"C": (280, 414)}, "A": {"C": (901.8, 419.9)}, "B": {"C": (1273.5, 413.2)}},
 "bigote": {"F": {"C": (280, 400)}, "A": {"C": (907.3, 407.4)}, "B": {"C": (1271.4, 398.6)}},
 "mosca": {"F": {"I": (265, 430), "D": (294.5, 430)}, "A": {"I": (885, 439), "D": (910, 432)}, "B": {"D": (1292.3, 430), "I": (1264, 427.4)}},
 "union barba": {"F": {"I": (212, 417), "D": (347, 419)}, "A": {"I": (825, 433.2)}, "B": {"D": (1352.3, 426)}},
 "punta barba": {"F": {"C": (280, 520)}, "A": {"C": (903.6, 519.2)}, "B": {"C": (1274.5, 518.6)}},
 "raya": {"F": {"C": (280, 170)}, "A": {"C": (895.8, 185.9)}, "B": {"C": (1280.9, 172)}},
 "arco pelo": {"F": {"I": (240, 136.5), "D": (326, 135)}, "A": {"I": (862.9, 157), "D": (934, 146.8)}, "B": {"D": (1319, 137.4), "I": (1240.6, 137.4)}},
 "lobulo": {"F": {"I": (168, 353), "D": (384, 353)}, "A": {"I": (735, 369)}, "B": {"D": (1430.3, 358)}},
 "oreja": {"F": {"I": (145, 304), "D": (412, 304)}, "A": {"I": (701, 336.8)}, "B": {"D": (1466, 322)}},
 "pomulo arriba": {"F": {"I": (177, 333), "D": (380, 331)}, "A": {"I": (776.9, 350)}, "B": {"D": (1396.8, 338.6)}},
 "pomulo abajo": {"F": {"I": (201, 365), "D": (359, 365)}, "A": {"I": (808.2, 379.5)}, "B": {"D": (1371, 362.3)}},
}
N = list(P); obs = [(i, v, l, *xy) for i, n in enumerate(N) for v, d in P[n].items() for l, xy in d.items()]; central = np.array(["C" in P[n]["F"] for n in N])


def giro(yaw, pit, rol):
    a, b, c = yaw, pit, rol; Y = np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]]); X = np.array([[1, 0, 0], [0, np.cos(b), -np.sin(b)], [0, np.sin(b), np.cos(b)]]); Z = np.array([[np.cos(c), -np.sin(c), 0], [np.sin(c), np.cos(c), 0], [0, 0, 1]]); return Z @ X @ Y


def abrir(p):
    q = p[:3 * len(N)].reshape(-1, 3); c = p[3 * len(N):]; return q, {"F": (1, 0, c[0], 0, c[1], c[2]), "A": tuple(c[3:9]), "B": tuple(c[9:15])}


def proyecta(q, cam, l):
    s, yaw, pit, rol, tx, ty = cam; v = q * np.array([{"I": -1, "D": 1, "C": 0}[l], 1, 1]); u = giro(yaw, pit, rol) @ v; return s * u[0] + tx, s * u[1] + ty


def resto(p):
    q, cs = abrir(p); r = []
    for i, v, l, x, y in obs: a, b = proyecta(q[i], cs[v], l); r += [a - x, b - y]
    return np.array(r + [.02 * (q[:, 2].mean()), .5 * cs["F"][2] * 50, *(.03 * (q[:, 2] + .0035 * q[:, 0] ** 2))])   # poca fuerza: cara curva, y frente sin picado


def resuelve():
    p = np.zeros(3 * len(N) + 15)
    for i, n in enumerate(N): f = P[n]["F"]; xy = list(f.values()); p[3 * i] = 0 if "C" in f else (f["D"][0] - f["I"][0]) / 2; p[3 * i + 1] = np.mean([a[1] for a in xy]) - 299; p[3 * i + 2] = -.0035 * p[3 * i] ** 2
    k = 3 * len(N); p[k + 1:k + 3] = EJE, 299; p[k + 3:k + 9] = 1, .65, .2, 0, 880, 310; p[k + 9:k + 15] = 1, -.6, .05, 0, 1300, 300; lam = 1e-2; r = resto(p)
    for _ in range(400):
        J = np.stack([(resto(p + d) - r) / 1e-5 for d in np.eye(len(p)) * 1e-5], 1); A = J.T @ J; paso = np.linalg.solve(A + lam * np.diag(np.diag(A) + 1e-6), -J.T @ r); r2 = resto(p + paso)
        if r2 @ r2 < r @ r: mejora = r @ r - r2 @ r2; p, r, lam = p + paso, r2, lam / 3
        else: lam *= 4; continue
        if mejora < 1e-7: break
    return p, r


if __name__ == "__main__":
    p, r = resuelve(); q, cs = abrir(p); e = r[:2 * len(obs)].reshape(-1, 2); print(f"error medio {np.sqrt((e ** 2).sum(1)).mean():.1f} px, máximo {np.sqrt((e ** 2).sum(1)).max():.1f} px")
    for v, c in cs.items(): print(v, "escala %.3f giro %.1f picado %.1f ladeo %.1f  t (%.1f, %.1f)" % (c[0], *np.degrees(c[1:4]), *c[4:]))
    for n, a in zip(N, q): m = [np.hypot(*e[k]) for k, o in enumerate(obs) if N[o[0]] == n]; print(f"{n:15s} x {a[0]:6.1f}  y {a[1]:6.1f}  z {a[2]:6.1f}   error {max(m):.1f}")
    json.dump({"puntos": {n: [round(float(x), 2) for x in a] for n, a in zip(N, q)}, "camaras": {v: [float(x) for x in c] for v, c in cs.items()}}, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "cara.json"), "w"), ensure_ascii=False, indent=1)
