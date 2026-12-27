"""Esqueletos y ciclos de Kontari. El mismo muestreo alimenta CSS, WebP y vídeo.

Se aplica una vez a los datos de dibujo al exportarlos. Las coordenadas son
locales, en unidades de dibujo, con Y hacia arriba y ángulos en grados.
"""

import math
from itertools import groupby

N = 48  # dos segundos a 24 fps. El último punto vuelve a ser el primero.
LADOS = ("I", "D")
AVES = ("pajarita", "pajarito", "mariposa")
ANIMALES = (*AVES, "perro", "raton")


def onda(t):
    return math.sin(math.tau * t)


def suave(u):
    u = min(1, max(0, u))
    return u * u * (3 - 2 * u)


def gesto(t, inicio, cima, fin):
    """Entrada y salida con distinta duración y velocidad nula en los extremos."""
    return suave((t - inicio) / (cima - inicio)) * suave((fin - t) / (fin - cima))


def pistas(muestras):
    """Solo canales que cambian, o constantes distintas de la identidad."""
    resultado = {}
    for h in sorted(set().union(*muestras)):
        canales = {}
        for c, base in (("x", 0), ("y", 0), ("r", 0), ("sy", 1)):
            valores = [
                round(m.get(h, {}).get(c, base), 4 if c == "sy" else 3)
                for m in muestras
            ]
            if min(valores) != max(valores):
                canales[c] = valores
            elif valores[0] != base:
                canales[c] = valores[0]
        if canales:
            resultado[h] = canales
    return resultado


def evaluar(clip, t):
    """Interpolación circular para Blender, incluso con desfases entre actores."""
    f = (t % 1) * N
    i = int(f)

    def valor(v):
        if not isinstance(v, list):
            return v
        return v[i] + (v[(i + 1) % N] - v[i]) * (f - i)

    return {h: {c: valor(v) for c, v in canales.items()} for h, canales in clip.items()}


def articulaciones(d, q):
    """Rodilla, tobillo y codo. En los dibujos de cajas cada tramo tiene su capa."""
    h = q["huesos"]
    for lado, signo in zip(LADOS, (-1, 1)):
        pierna, rodilla, pie = ("pierna" + lado, "rodilla" + lado, "pie" + lado)
        brazo, codo = "brazo" + lado, "codo" + lado
        x, alto = h[pierna]
        d["padres"][pie] = rodilla
        if "capas" in q:
            h[pie] = [h[rodilla][0], round(alto * 0.135, 2)]
            for capa in q["capas"]:
                if capa["h"] == pierna:
                    capa["h3"] = pie
            continue
        grande = alto > 30
        h[rodilla] = [x, 19 if grande else 13]
        h[pie] = [x, 5 if grande else 4]
        h[codo] = [
            h[brazo][0] + signo * (3.5 if grande else 3.2),
            h[brazo][1] - (15 if grande else 10),
        ]
        d["padres"].update({rodilla: pierna, codo: brazo})
        for padre, hijos in ((pierna, [rodilla, pie]), (brazo, [codo])):
            if [hijos[0], hijos[0]] not in d["capas"]:
                i = next(i for i, (n, _) in enumerate(d["capas"]) if n == padre) + 1
                d["capas"][i:i] = [[b, b] for b in hijos]
            for grupo in [
                q["base"],
                *(r["piezas"] for r in q.get("ropas", {}).values()),
            ]:
                for f in grupo.pop(padre, []):

                    def pon(b, forma, grupo=grupo, padre=padre):
                        grupo.setdefault(b, []).append(
                            {
                                **forma,
                                "x": round(forma["x"] + h[padre][0] - h[b][0], 3),
                                "y": round(forma["y"] + h[padre][1] - h[b][1], 3),
                            }
                        )

                    corte = h[hijos[0]][1] - h[padre][1]
                    if padre == pierna and f["y"] < corte and f["w"] > f["h"]:
                        pon(pie, f)
                    elif f["y"] + f["h"] / 2 <= corte + 2:
                        pon(hijos[0], f)
                    elif f["y"] - f["h"] / 2 >= corte - 2:
                        pon(padre, f)
                    else:
                        # Dos cápsulas solapadas por el radio, incluso con la manga girada.
                        a = math.radians(f.get("g", 0))
                        medio = (corte - f["y"]) / math.cos(a)
                        for b, signo_y in ((padre, 1), (hijos[0], -1)):
                            largo = (f["h"] + f["w"]) / 2 - signo_y * medio
                            dy = signo_y * (f["h"] - largo) / 2
                            pon(
                                b,
                                {
                                    **f,
                                    "x": f["x"] - dy * math.sin(a),
                                    "y": f["y"] + dy * math.cos(a),
                                    "h": round(largo, 3),
                                    "r": [50] * 4
                                    + [round(min(50, 50 * f["w"] / largo), 2)] * 4,
                                },
                            )


def apoyar(m, h, lado, x, y, punta=0):
    """Cinemática inversa de dos segmentos. La suela compensa ambos giros."""
    muslo, tibia, pie = "pierna" + lado, "rodilla" + lado, "pie" + lado
    a, b, c = h[muslo], h[tibia], h[pie]
    l1, l2 = math.dist(a, b), math.dist(b, c)
    dx = c[0] + x - a[0] - m["raiz"].get("x", 0)
    dy = c[1] + y - a[1] - m["raiz"]["y"]
    distancia = math.hypot(dx, dy)
    flexion = math.acos(max(-1, min(1, (distancia**2 - l1**2 - l2**2) / (2 * l1 * l2))))
    angulo = math.atan2(dx, -dy) + math.atan2(
        l2 * math.sin(flexion), l1 + l2 * math.cos(flexion)
    )
    superior = math.degrees(angulo - math.atan2(b[0] - a[0], a[1] - b[1]))
    inferior = math.degrees(angulo - flexion - math.atan2(c[0] - b[0], b[1] - c[1]))
    m[muslo] = {"r": superior}
    m[tibia] = {"r": inferior - superior}
    m[pie] = {"r": punta - inferior}


def paso(m, h, t):
    # Marcha en el sitio con doble apoyo al cambiar el peso.
    u = (2 * t) % 1
    largo = h["piernaI"][1]
    m["raiz"] = {
        "x": -0.041 * largo * onda(u),
        "y": -largo * (0.012 + 0.03 * onda(u + 0.25) ** 2),
    }
    for i, lado in enumerate(LADOS):
        fase = (u + 0.5 * i) % 1
        v = max(0, (fase - 0.55) / 0.45)
        alza = math.sin(math.pi * v) ** 2
        avance = -0.145 * onda(v) * math.sqrt(alza)
        apoyar(m, h, lado, avance * largo, 0.145 * largo * alza, -12 * onda(v) * alza)
        m["brazo" + lado] = {"r": (-6 if i == 0 else 6) + 17 * onda(fase - 0.045)}
        m["codo" + lado] = {"r": (18 if "coleta" in h else 6) + 6 * onda(fase + 0.05)}
    m["cuerpo"] = {"r": -2 + 1.5 * onda(u - 0.12)}
    m["cabeza"] = {"r": 2 - 1.1 * onda(u - 0.19)}
    if "coleta" in h:
        m["coleta"] = {"r": -4 + 3 * onda(2 * u - 0.2)}


def salto(m, h, t, adulto):
    # Un impulso, vuelo balístico, flexión al aterrizar y recuperación más lenta.
    altura = 3 if adulto else 7
    duracion = 0.125 if adulto else 0.1875
    inicio = 0.25
    vuelo = (t - inicio) / duracion
    aire = max(0, 4 * vuelo * (1 - vuelo))
    amortigua = gesto(t, 0.04, 0.195, inicio) + gesto(
        t, inicio + duracion, inicio + duracion + 0.055, 0.76
    )
    largo = h["piernaI"][1]
    m["raiz"] = {"y": altura * aire - largo * (0.006 + 0.088 * amortigua)}
    for i, lado in enumerate(LADOS):
        signo = 2 * i - 1
        apoyar(
            m,
            h,
            lado,
            signo * 0.08 * largo * aire,
            (altura + 0.038 * largo) * aire,
            -9 * aire,
        )
        # Los brazos cortos del libro de cajas se abren para librar la cara.
        base = 113 if "coleta" not in h else abs(m["brazo" + lado]["r"])
        m["brazo" + lado]["r"] = signo * (base + 9 * aire - 23 * amortigua)
        m["codo" + lado] = {"r": signo * (7 + 14 * amortigua)}
    m["cuerpo"] = {"r": -5 * amortigua + 2 * aire}
    m["cabeza"] = {"r": 3 * gesto(t, 0.19, 0.33, 0.49) - 3 * gesto(t, 0.48, 0.54, 0.75)}
    if "coleta" in h:
        m["coleta"] = {
            "r": -4 - 10 * gesto(t, 0.22, 0.3, 0.4) + 12 * gesto(t, 0.4, 0.48, 0.64)
        }


def asiento(t):
    return -0.6 + 0.6 * onda(2 * t - 0.25)


def animal(m, h, nombre, pose, t, gigante):
    if nombre in AVES and (nombre == "mariposa" or pose in ("camina", "feliz")):
        # El cuerpo responde después del golpe de ala.
        raiz = m.setdefault("raiz", {})
        raiz["y"] = raiz.get("y", 0) + 0.85 * onda(4 * t - 0.16)
        if nombre == "pajarita" and "rodillaI" not in h:
            raiz["y"] = 8 + 3 * onda(t) + 0.75 * onda(4 * t - 0.14)
            for i, lado in enumerate(LADOS):
                m["brazo" + lado] = {"r": (2 * i - 1) * (64 + 25 * onda(4 * t))}
        raiz["x"] = (1.8 if nombre == "mariposa" else 3) * onda(t + 0.24)
        return "vuelo"
    if pose == "feliz":
        # Un animal sentado alza la cabeza sin perder contacto con el suelo.
        m["raiz"] = {}
        m["cuerpo"] = {
            "sy": 1
            + 0.028 * gesto(t, 0.19, 0.34, 0.65)
            - 0.022 * gesto(t, 0, 0.15, 0.28)
        }
        return "alegria"
    if pose != "camina":
        return "reposo"
    if gigante:
        m["raiz"] = {}
        if nombre == "caracol":
            m["pataI"] = {"y": asiento(t)}
            m["cabeza"]["x"] = 2.2 * onda(t - 0.15)
            return "deslizamiento"
        # La espalda baja lo mismo que el asiento. Las patas se mueven por pares diagonales.
        m["cuerpo"] = {"y": asiento(t)}
        if nombre == "rana":
            return "flexion"
    else:
        m["raiz"] = {}
    patas = ("pata", "trasera") if gigante else ("pierna", "brazo")
    for j, grupo in enumerate(patas):
        for i, lado in enumerate(LADOS):
            b = grupo + lado
            if b not in h or (grupo == "brazo" and "codoI" not in h):
                continue
            fase = ((1 if gigante else 2) * t + 0.5 * (i + j)) % 1
            v = max(0, (fase - 0.56) / 0.44)
            alza = math.sin(math.pi * v) ** 2
            m[b] = {"r": -7 * onda(v) * alza, "y": h[b][1] * 0.075 * alza}
            if grupo == "pierna" and "rodilla" + lado in h:
                m["rodilla" + lado] = {"r": -10 * alza}
            if grupo == "brazo":
                m["codo" + lado] = {"r": -9 * alza}
    return "cuadrupedo" if gigante or nombre == "perro" else "pasos"


def fotograma(q, nombre, pose, p, t, gigante):
    h = q["huesos"]
    mov = q.get("poses", {}).get(pose, p["huesos"])
    m = {}
    # La dirección artística fija de cada pose se conserva. El pelo y las
    # extremidades siguen al torso con retardo, en lugar de oscilar al unísono.
    for b in h:
        v = mov.get(b, {})
        demora = {
            "coleta": 0.13,
            "cabeza": 0.055,
            "brazoD": 0.07,
            "brazoI": 0.09,
            "cola": 0.12,
        }.get(b, 0)
        w = onda(v.get("n", 1) * t + v.get("d", 0) - demora)
        m[b] = {
            k: v.get(k, base) + v.get(k + "a", 0) * w * 0.62
            for k, base in (("x", 0), ("y", 0), ("r", 0), ("sy", 1))
        }
        if b.startswith("brazo"):
            m[b]["r"] *= q.get("brazo", 1)
    if p["cara"] in ("normal", "triste", "habla", "sorpresa", "firme", "curiosa"):
        m["ojos"]["sy"] *= 1 - 0.94 * gesto(t, 0.8, 0.833, 0.895)
    if nombre == "perro" and "cola" not in mov and pose != "duerme":
        m["cola"]["r"] = 10 * onda(3 * t) * (0.7 + 0.3 * onda(t))
    if gigante or nombre in ANIMALES:
        tipo = animal(m, h, nombre, pose, t, gigante)
    elif pose == "camina":
        paso(m, h, t)
        tipo = "marcha"
    elif pose == "feliz":
        salto(m, h, t, nombre in ("abuela", "panadero"))
        tipo = "salto"
    elif pose.startswith("monta"):
        m["raiz"]["y"] = -34 + asiento(t)
        tipo = "montura"
    else:
        tipo = "respiracion"
        # Plantar la suela también en las poses de pie con las piernas separadas.
        if not m["raiz"]["r"]:
            for lado in LADOS:
                angulo = m["pierna" + lado]["r"]
                if abs(angulo) > 45:  # sentado: la pierna descansa en el suelo
                    continue
                largo = h["pierna" + lado][1] - h["pie" + lado][1]
                lateral = h["pie" + lado][0] - h["pierna" + lado][0]
                a = math.radians(angulo)
                m["pierna" + lado]["y"] = largo * (
                    math.cos(a) - 1
                ) - lateral * math.sin(a)
                m["pie" + lado]["r"] = -angulo
        m["cuerpo"]["sy"] += (0.009 if pose in ("calma", "duerme") else 0.005) * onda(
            t - 0.08
        )
        # Las cajas del libro pequeño solo traían ángulos de hombro.
        # El antebrazo completa el gesto después del hombro.
        if "coleta" not in h:
            for lado, signo in zip(LADOS, (-1, 1)):
                m["codo" + lado]["r"] = signo * (-6 + 1.4 * onda(t - 0.16))
            if pose == "ofrece":
                for lado, signo in zip(LADOS, (-1, 1)):
                    m["brazo" + lado]["r"] = signo * (
                        28 + 10 * gesto(t, 0.08, 0.35, 0.85)
                    )
                    m["codo" + lado]["r"] = signo * (
                        55 - 18 * gesto(t, 0.17, 0.48, 0.95)
                    )
            if pose == "habla":
                m["brazoD"]["r"] = 42 + 6 * gesto(t, 0.09, 0.26, 0.51)
                m["codoD"]["r"] = (
                    56
                    + 12 * gesto(t, 0.19, 0.32, 0.59)
                    - 9 * gesto(t, 0.63, 0.74, 0.94)
                )
            if pose == "piensa":
                m["brazoD"]["r"] = 84 + 4 * gesto(t, 0.12, 0.34, 0.75)
                m["codoD"]["r"] = 73 + 6 * gesto(t, 0.2, 0.42, 0.86)
        if pose == "habla":
            tipo = "conversacion"
            m["boca"]["sy"] = 0.52 + 0.44 * sum(
                gesto(t, a, b, c)
                for a, b, c in (
                    (0.02, 0.09, 0.17),
                    (0.16, 0.21, 0.31),
                    (0.3, 0.37, 0.46),
                    (0.57, 0.67, 0.76),
                    (0.75, 0.8, 0.91),
                )
            )
            m["cabeza"]["r"] -= 3 * gesto(t, 0.1, 0.24, 0.45)
            m["brazoD"]["r"] += 6 * gesto(t, 0.08, 0.23, 0.54)
        if pose == "ofrece":
            tipo = "entrega"
            m["cuerpo"]["r"] -= 2.4 * gesto(t, 0.08, 0.37, 0.92)
            for lado in LADOS:
                m["brazo" + lado]["r"] += (
                    5 if lado == "D" or "coleta" in h else -5
                ) * gesto(t, 0.14, 0.46, 0.96)
        if pose == "piensa":
            tipo = "reflexion"
            m["cabeza"]["r"] += 3 * gesto(t, 0.18, 0.42, 0.85)
    return tipo, m


def objeto(nombre, o):
    """El índice de cada pieza conserva el orden de pintura, incluso entre huesos."""
    huesos = {"raiz": [0, 0]}
    padres = {"raiz": None}
    piezas = ["raiz"] * len(o["formas"])
    canales = {}
    tipo = "apoyo"

    def parte(h, pivote, indices, canal, padre="raiz"):
        huesos[h] = pivote
        padres[h] = padre
        canales[h] = canal
        for i in indices:
            piezas[i] = h

    # La hoja descansa en su borde inferior, que queda por debajo del tallo.
    # La boca del florero oculta el extremo de los tallos al encajarlos.
    formas = o["formas"]
    if nombre == "hoja":
        suelo, contacto = min((y, x) for f in formas for x, y in f["p"])
        for forma in formas:
            forma["p"] = [[x, round(y - suelo, 2)] for x, y in forma["p"]]
    if nombre == "florero" and "w" in formas[0]:
        for forma in formas[:21]:
            forma["y"] = round(forma["y"] - 1, 2)

    if nombre == "cometa":
        tipo = "viento"
        huesos["raiz"] = [0, 30]
        canales["raiz"] = lambda t: {
            "x": 3.5 * onda(t),
            "y": 0.5 + 1.35 * onda(2 * t - 0.12),
            "r": 6 * onda(t - 0.1),
        }
        for i in range(3):
            parte(
                f"lazo{i}",
                [0, 10 - 5 * i],
                [5 + i],
                lambda t, i=i: {"r": (9 - 2 * i) * onda(t - 0.19 - 0.07 * i)},
                f"lazo{i - 1}" if i else "raiz",
            )
    elif nombre in (
        "planta",
        "flores",
        "florero",
        "brote",
        "flor",
        "hoja",
        "manzana",
        "hongo",
    ):
        tipo = "brisa"
        base, indices = {
            "planta": (13, range(3)),
            "flores": (10, range(21)),
            "florero": (25, range(21)),
            "brote": (3, range(1, 24)),
            "flor": (0, range(19)),
            "hoja": (3, range(11)),
            "manzana": (17, [1, 2]),
            "hongo": (12, range(1, 6)),
        }[nombre]
        parte(
            "tallo",
            [contacto, 0] if nombre == "hoja" else [0, base],
            indices,
            lambda t: {
                "r": (1.6 if nombre == "hoja" else 3.2) * onda(t)
                + 0.6 * onda(2 * t - 0.12)
            },
        )
        if nombre in ("brote", "planta"):
            for i, lado in enumerate(LADOS):
                seleccion = (
                    range(2 + i * 11, 13 + i * 11) if nombre == "brote" else [1 + i]
                )
                parte(
                    "hoja" + lado,
                    [0, 19 if nombre == "brote" else 23],
                    seleccion,
                    lambda t, i=i: {"r": 4 * onda(t - 0.12 - 0.09 * i)},
                    "tallo",
                )
    elif nombre == "pelota":
        tipo = "rebote"

        # Tras el impacto pierde energía. El reposo separa impulsos sucesivos.
        def rebote(t):
            for inicio, duracion, alto in (
                (0.125, 0.208333, 18),
                (1 / 3, 0.125, 6.48),
                (11 / 24, 1 / 12, 2.88),
            ):
                if inicio <= t < inicio + duracion:
                    u = (t - inicio) / duracion
                    return {"y": 4 * alto * u * (1 - u)}
            return {}

        canales["raiz"] = rebote
    elif nombre == "juguete":
        tipo = "rodadura"
        canales["raiz"] = lambda t: {"x": 7 * onda(t) ** 3}
        for i, lado in enumerate(LADOS):
            parte(
                "rueda" + lado,
                [-10 + 20 * i, 5.5],
                [4 + i, 6 + i],
                lambda t: {"r": -math.degrees(7 * onda(t) ** 3 / 5.5)},
            )
    elif nombre == "barco":
        tipo = "vela"
        madera = o["formas"][0]["c"] == "Caoba"
        parte(
            "vela",
            [1, 13],
            [1, 2, 3] if madera else [6, 7],
            lambda t: {"r": 2 * onda(t - 0.13)},
        )
    elif nombre == "farol":
        tipo = "luz"
        if len(piezas) == 9:
            parte(
                "llama",
                [0, 9],
                [3, 4],
                lambda t: {
                    "r": 4 * onda(3 * t) + 2 * onda(5 * t),
                    "sy": 1 + 0.09 * onda(4 * t),
                },
            )
        else:
            for i in range(3):
                parte(
                    f"luz{i}",
                    [0, 0],
                    [3 + i, 6 + i],
                    lambda t, i=i: {
                        "x": onda(t + i * 0.32),
                        "y": 1.6 * onda(2 * t - i * 0.26),
                    },
                )
    elif nombre == "regalo":
        tipo = "lazo"
        for i, lado in enumerate(LADOS):
            parte(
                "cinta" + lado,
                [0, 26],
                [3 + i],
                lambda t, i=i: {"r": 4 * onda(t - 0.11 * i)},
            )
    # mayores_mas._caja convierte las piezas del primer libro a escala 0,84.
    if "w" not in formas[0] and nombre in (
        "cometa",
        "planta",
        "flores",
        "florero",
        "manzana",
        "regalo",
    ):
        huesos = {b: [round(v * 0.84, 2) for v in punto] for b, punto in huesos.items()}
    o["esqueleto"] = {
        "tipo": tipo,
        "huesos": huesos,
        "padres": padres,
        "capas": [[b, len(list(g))] for b, g in groupby(piezas)],
        "pistas": pistas(
            [{b: fn(i / N) for b, fn in canales.items()} for i in range(N)]
        ),
    }


def preparar(d):
    """Vincula cada dibujo a un set. Se comparte entre pieles, peinados y trajes."""
    sets = {}
    for familia in ("protagonista", "secundarios", "amigos"):
        for nombre, dibujo in d.get(familia, {}).items():
            gigante = familia == "amigos"
            if not gigante and nombre not in ANIMALES:
                articulaciones(d, dibujo)
            clave = "protagonista" if familia == "protagonista" else nombre
            dibujo["set"] = clave
            if clave in sets:
                continue
            clips = sets[clave] = {}
            for pose, p in (dibujo if gigante else d)["poses"].items():
                q = dibujo["cuerpos"][p["cuerpo"]] if gigante else dibujo
                frames = [
                    fotograma(q, nombre, pose, p, i / N, gigante) for i in range(N)
                ]
                clips[pose] = {
                    "tipo": frames[0][0],
                    "pistas": pistas([m for _, m in frames]),
                }
    d["movimientos"] = sets
    for nombre, o in d["objetos"].items():
        objeto(nombre, o)
