"""Dónde va cada cosa en una doble página (480 × 240, suelo en y = 0). La misma cuenta está en Kontari (`place2` en vida/cuentos.py)."""
SITIOS = {"medio": (1.10, -8, 95, {1: (0,), 2: (-46, 46), 3: (-84, 0, 84)}), "cerca": (1.75, -106, 100, {1: (0,), 2: (-60, 60)}), "lejos": (.66, -4, 40, {1: (0,), 2: (-30, 30), 3: (-56, 0, 56)})}


def coloca(escenario, gente, objeto=None, plano="medio", lado="izquierda"):
    """gente: [(quien, pose), …], con el protagonista primero."""
    if plano == "cerca" and (len(gente) > 2 or objeto == "cometa" or any(q in ("perro", "pajarita") for q, _ in gente)): plano = "medio"
    if plano == "lejos" and escenario in ("cuarto", "cocina", "panaderia"): plano = "medio"
    if plano == "lejos": lado = "arriba"
    k, y, c, xs = SITIOS[plano]; c *= -1 if lado == "derecha" else 1; n = len(gente)
    act = [dict(quien=q, pose=p, x=c + xs[n][i], y=y, k=k, espejo=(i == n - 1 and i > 0 and not (p == "camina" == gente[0][1])) or (n == 1 and lado == "izquierda")) for i, (q, p) in enumerate(gente)]
    ob = None
    if objeto == "cometa": ob = dict(id=objeto, x=c + 26 * k, y=126 * k, k=k)
    elif objeto: ob = dict(id=objeto, x=c + (0 if n == 2 else (46 if n == 1 else 42) * k * (-1 if n == 1 and lado == "izquierda" else 1)), y={"medio": -24, "cerca": -30, "lejos": -14}[plano], k=k * (1.0 if plano != "cerca" else 1.1))
    return dict(escenario=escenario, plano=plano, lado=lado, actores=act, objeto=ob)
