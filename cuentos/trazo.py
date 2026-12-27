"""Dibujo con contornos curvos para los personajes de 7 a 10 años, y el esqueleto que los dobla. Python puro: lo usan la definición, la vista previa y Blender.

Una forma es {"p": [[x, y], …], "c": color, "m": modo}. Modos: None con volumen; 0–3 un solo tono; "tinta" trazo; "rubor" mancha suave.
"""
import math


def curva(pts, n=6, cerrada=True):
    """Catmull-Rom por los puntos. Un punto con tercer valor 1 es una esquina."""
    pts = [p for i, p in enumerate(pts) if i == 0 or math.dist(p[:2], pts[i - 1][:2]) > 1e-3]; P = [tuple(p[:2]) for p in pts]; E = [len(p) > 2 and p[2] for p in pts]; N = len(P); out = []
    for i in range(N if cerrada else N - 1):
        a, b = P[i], P[(i + 1) % N]; z, c = P[i - 1] if cerrada or i else a, P[(i + 2) % N] if cerrada or i + 2 < N else b
        if E[i]: z = a
        if E[(i + 1) % N]: c = b
        d = math.dist(a, b); d0, d1 = math.dist(z, a) or d, math.dist(b, c) or d
        ta = [(b[k] - z[k]) * d / (d + d0) if not E[i] else (b[k] - a[k]) for k in (0, 1)]; tb = [(c[k] - a[k]) * d / (d + d1) if not E[(i + 1) % N] else (b[k] - a[k]) for k in (0, 1)]
        m = max(2, min(n * 2, round(n * (.5 + d / 9))))
        for j in range(m): t = j / m; h = (2 * t ** 3 - 3 * t * t + 1, t ** 3 - 2 * t * t + t, -2 * t ** 3 + 3 * t * t, t ** 3 - t * t); out.append(tuple(h[0] * a[k] + h[1] * ta[k] + h[2] * b[k] + h[3] * tb[k] for k in (0, 1)))
    if not cerrada: out.append(P[-1])
    return out


def red(p): return [[round(x, 2), round(y, 2)] for x, y in p]
def F(pts, c, m=None, n=6): return {"p": red(curva(pts, n)), "c": c, **({} if m is None else {"m": m})}
def O(x, y, rx, ry, c, m=None, g=0, n=16):
    """Elipse girada g grados."""
    a = math.radians(g); return {"p": red([(x + rx * math.cos(t) * math.cos(a) - ry * math.sin(t) * math.sin(a), y + rx * math.cos(t) * math.sin(a) + ry * math.sin(t) * math.cos(a)) for t in [2 * math.pi * i / n for i in range(n)]]), "c": c, **({} if m is None else {"m": m})}


def T(pts, c="tinta", w=.45, m="tinta", ini=.15, fin=.1, n=5):
    """Trazo a pluma: grueso en el centro y afilado en las puntas (ini y fin, parte del grosor)."""
    q = curva(pts, n, False); L = [0]
    for a, b in zip(q, q[1:]): L.append(L[-1] + math.dist(a, b))
    izq, der = [], []
    for i, (x, y) in enumerate(q):
        a, b = q[max(0, i - 1)], q[min(len(q) - 1, i + 1)]; d = math.dist(a, b) or 1; nx, ny = -(b[1] - a[1]) / d, (b[0] - a[0]) / d; u = L[i] / (L[-1] or 1)
        k = w / 2 * ((ini + (1 - ini) * math.sin(math.pi * min(u, .5))) if u < .5 else (fin + (1 - fin) * math.sin(math.pi * min(1 - u, .5)))); izq.append((x + nx * k, y + ny * k)); der.append((x - nx * k, y - ny * k))
    return {"p": red(izq + der[::-1]), "c": c, "m": m}


def recorta(q, dentro):
    """La parte de q que cae dentro de un contorno convexo (el iris dentro del ojo)."""
    p = q["p"]; D = dentro["p"]; area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(D, D[1:] + D[:1])); D = D if area > 0 else D[::-1]
    for a, b in zip(D, D[1:] + D[:1]):
        s = lambda r: (b[0] - a[0]) * (r[1] - a[1]) - (b[1] - a[1]) * (r[0] - a[0]); out = []
        for u, v in zip(p, p[1:] + p[:1]):
            su, sv = s(u), s(v)
            if su >= 0: out.append(u)
            if su * sv < 0: k = su / (su - sv); out.append([u[0] + (v[0] - u[0]) * k, u[1] + (v[1] - u[1]) * k])
        p = out
        if not p: break
    return {**q, "p": red(p)}


def mueve(q, dx=0, dy=0, kx=1, ky=1, ox=0, oy=0, g=0):
    a = math.radians(g); f = lambda x, y: (ox + (x - ox) * kx * math.cos(a) - (y - oy) * ky * math.sin(a) + dx, oy + (x - ox) * kx * math.sin(a) + (y - oy) * ky * math.cos(a) + dy)
    return {**q, "p": red([f(*p) for p in q["p"]])}
def grupo(qs, **k): return [mueve(q, **k) for q in qs]


def tubo(eje, anchos, c, m=None, n=5, tapa=False, **k):
    """Una forma alrededor de un eje: brazos, mangas, perneras, mechones. tapa redondea el principio (el hombro)."""
    q = curva(eje, n, False); L = [0]
    for a, b in zip(q, q[1:]): L.append(L[-1] + math.dist(a, b))
    izq, der = [], []
    for i, (x, y) in enumerate(q):
        a, b = q[max(0, i - 1)], q[min(len(q) - 1, i + 1)]; d = math.dist(a, b) or 1; nx, ny = -(b[1] - a[1]) / d, (b[0] - a[0]) / d; u = L[i] / L[-1] * (len(anchos) - 1); j = min(int(u), len(anchos) - 2); f = u - j; f = f * f * (3 - 2 * f); w = (anchos[j] * (1 - f) + anchos[j + 1] * f) / 2
        izq.append((x + nx * w, y + ny * w)); der.append((x - nx * w, y - ny * w))
    if tapa:
        (x, y), R = q[0], anchos[0] / 2; a = math.atan2(der[0][1] - y, der[0][0] - x); s = 1 if (math.cos(a + math.pi / 2) * (q[1][0] - x) + math.sin(a + math.pi / 2) * (q[1][1] - y)) < 0 else -1; der = der[::-1] + [(x + R * math.cos(a + s * t), y + .8 * R * math.sin(a + s * t)) for t in (.5, 1.05, 1.57, 2.1, 2.64)]
    else: der = der[::-1]
    return {"p": red(izq + der), "c": c, **({} if m is None else {"m": m}), **k}


def junta(*ds):
    out = {}
    for d in ds:
        for k, v in d.items(): out.setdefault(k, []).extend(v)
    return out
def lados(f): return {"I": f(0), "D": f(1)}
def sinl(q): return {**q, "l": 0}


# ---------- Esqueleto ----------
def rotar(r): a = math.radians(r); return (math.cos(a), -math.sin(a), 0.0, math.sin(a), math.cos(a), 0.0)
def por(A, B): a, b, c, d, e, f = A; g, h, i, j, k, l = B; return (a * g + b * j, a * h + b * k, a * i + b * l + c, d * g + e * j, d * h + e * k, d * i + e * l + f)
def pt(A, x, y): return A[0] * x + A[1] * y + A[2], A[3] * x + A[4] * y + A[5]


def matrices(D, huesos, pose, t, vaiven=True):
    """Matriz de cada hueso en el instante t (0–1), en el espacio del personaje. Un hueso gira sobre su articulación."""
    mem = {}
    def m(h):
        if h in mem: return mem[h]
        q = pose.get(h, {}); w = math.sin(2 * math.pi * (q.get("n", 1) * t + q.get("d", 0))) if vaiven else 0; x, y = huesos[h]
        r = q.get("r", 0) + q.get("ra", 0) * w; dx, dy = q.get("x", 0) + q.get("xa", 0) * w, q.get("y", 0) + q.get("ya", 0) * w; sy = q.get("sy", 1) + q.get("sya", 0) * w
        L = por((1, 0, x + dx, 0, 1, y + dy), por(rotar(r), (1, 0, -x, 0, sy, -y * sy))); pa = D["padres"][h]; mem[h] = por(m(pa), L) if pa else L; return mem[h]
    for h in huesos: m(h)
    return mem


def peso(y, corte, ancho):
    """Cuánto manda el segundo hueso (antebrazo o pantorrilla) a la altura y."""
    u = min(1, max(0, (corte + ancho - y) / (2 * ancho))); return u * u * (3 - 2 * u)


def dobla(M, capa, x, y):
    """Un punto de la capa en su sitio: rígido con un hueso, o mezclado entre dos en el codo y la rodilla."""
    h = capa["h"]; a = pt(M[h], x, y)
    if "h2" not in capa: return a
    w = peso(y, capa["corte"], capa["ancho"])
    if w <= 0: return a
    b = pt(M[capa["h2"]], x, y); return a[0] + (b[0] - a[0]) * w, a[1] + (b[1] - a[1]) * w
