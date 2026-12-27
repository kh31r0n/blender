"""Láminas de Cuaderno. Fondo continuo de 480 × 240 con reservas para el texto.

Los planos se dibujan en coordenadas del libro. Al invertir la página se refleja
el paisaje completo alrededor del pliegue central. Arriba se reservan dos columnas.
"""

import random

import numpy as np
from cuentos_cuaderno import PAPEL
from mathutils import Matrix
from paisajes import ESCENAS2, Paisaje, lin, pintura
from trazo import F, O, T


class Cuaderno(Paisaje):
    def __init__(self, nombre, estilo, lado, col, piso):
        self.e, self.lado, self.col, self.piso = estilo, lado, col, piso
        self.r = random.Random(nombre)
        self.np = np.random.default_rng(sum(map(ord, nombre)))
        self.esp = Matrix.Diagonal((-1 if lado == "derecha" else 1, 1, 1, 1))
        self.dentro = nombre in ("cuarto", "panaderia", "cocina")
        self.zona = {"fondo": PAPEL}
        self.aire = PAPEL
        self.partes, self.k, self.sat = [], 0, 1
        self.f = 0.69 if lado == "arriba" else 1
        self._plano(270, pintura("Papel", estilo, PAPEL, PAPEL, PAPEL, 0, 200))
        if lado == "vineta":
            return
        if self.dentro:
            ESCENAS2[nombre](self)
            self._plano(
                12,
                pintura(
                    "Margen interior",
                    estilo,
                    PAPEL,
                    PAPEL,
                    PAPEL,
                    0,
                    200,
                    ("x", -34, 44),
                ),
            )
        else:
            self.campo(nombre)

    def _pon(self, o, z, *args, **kwargs):
        o = super()._pon(o, z, *args, **kwargs)
        # El papel se asoma entre las capas, con más aire al fondo.
        if z > 0:
            o["bruma"] = (*lin(PAPEL)[:3], 0.12 + min(0.48, max(0, z - 35) * 0.0026))
        return o

    def ramita(self, x, y, h, direccion, semilla):
        """Tallo arqueado con nervaduras, hojas a ambos lados y pequeños frutos."""
        d = direccion
        tallo = lambda t: (d * h * (0.62 * t - 0.35 * t * t), h * t)
        formas = [
            T([tallo(t) for t in (0, 0.31, 0.65, 1)], "Verde oliva", 0.9, 1, 0.95)
        ]
        for j in range(6):
            a, b = tallo(0.16 + j * 0.14)
            s = d * (-1 if j % 2 else 1)
            l = h * (0.32 - 0.016 * j)
            c = "Follaje eucalipto" if j % 3 else "Follaje olivo"
            formas.extend(
                [
                    F(
                        [
                            (a, b, 1),
                            (a + s * l * 0.43, b + l * 0.50),
                            (a + s * l, b + l * 0.64, 1),
                            (a + s * l * 0.55, b + l * 0.18),
                        ],
                        c,
                        2,
                    ),
                    T(
                        [
                            (a, b),
                            (a + s * l * 0.4, b + l * 0.29),
                            (a + s * l * 0.88, b + l * 0.58),
                        ],
                        c,
                        0.43,
                        0,
                    ),
                ]
            )
        a, b = tallo(1)
        formas.extend(
            [
                O(a, b, 2.45, 2.75, "Flor de guayacán"),
                O(a + 0.5, b + 0.45, 0.9, 0.8, "Flor crema", 3),
            ]
        )
        self.capa(formas, 4, (0, 0), linea=0.18, sombra=False, ra=1.5, d=semilla)
        o, z, _, mov = self.partes[-1]
        self.partes[-1] = (o, z, (x, y), mov)

    def campo(self, nombre):
        bosque = nombre == "bosque"
        pueblo = nombre == "pueblo"
        tarde = nombre == "colina"
        ancho = self.lado == "arriba"
        # Tres lomas de perfiles distintos. La primera cruza el pliegue del libro.
        if tarde:
            self.astro(188, 64, 21, "Flor de guayacán", "Luz de vela")
        self.monte(
            [(-252, 25), (-147, 32), (-73, 24), (44, 39), (155, 35), (248, 52)],
            "Salvia pálida" if not tarde else "Lavanda clara",
            208,
            linea=0,
        )
        self.monte(
            [(-252, 6), (-104, 15), (43, 27), (133, 17), (248, 34)],
            "Follaje lejano" if not tarde else "Prado dorado",
            166,
            linea=0,
        )
        if nombre == "rio":
            self.monte(
                [(-250, 17), (-65, 27), (110, 11), (249, 28)],
                "Cielo de mañana",
                115,
                linea=0,
            )
            self.capa(
                [
                    T([(x, y), (x + 8, y + 0.6), (x + 23, y)], "Flor blanca", 0.8, 3)
                    for x, y in [
                        (-178, 9),
                        (-150, 15),
                        (-55, 12),
                        (3, 10),
                        (148, 10),
                        (190, 14),
                    ]
                ],
                110,
                xa=2,
            )
        if nombre in ("jardin", "pueblo", "colina"):
            self.casa(173, 22, 69, 47, "Crema tapia", "Teja roja", 135)
            if pueblo:
                self.casa(115, 18, 47, 59, "Piedra rosada", "Teja vieja", 119)
                self.casa(-199, 14, 49, 33, "Flor crema", "Teja roja", 121)
            if nombre == "jardin":
                self.capa(
                    [
                        self.caja(x, 1, x + 2.6, 18, "Flor crema")
                        for x in range(-254, 244, 15)
                    ]
                    + [self.caja(-254, y, 250, y + 2.4, "Flor crema") for y in (6, 13)],
                    75,
                    linea=0.2,
                )
        if bosque:
            for j, x in enumerate((-236, -207, 190, 228)):
                self.arbol(
                    x,
                    6,
                    1.32 + j * 0.09,
                    "Follaje eucalipto",
                    115 - j * 6,
                    850,
                    "Follaje olivo",
                    d=j * 0.2,
                )
            self.rocas([(-165, 4, 24), (180, -4, 37)], 16)
        else:
            self.arbol(
                228,
                8,
                1.12 if not ancho else 0.9,
                "Arce naranja" if tarde else "Follaje olivo",
                96,
                880,
                "Otoño amarillo" if tarde else "Follaje fresco",
            )
        for j, x in enumerate((-225, -188, 21, 145, 206, 234)):
            self.arbusto(
                x,
                4,
                1 + j * 0.058,
                "Follaje eucalipto",
                59 - j * 3,
                160,
                None,
                j * 0.19,
            )
        self.suelo(
            [(-260, -8), (-186, 5), (-78, 2), (23, 1), (134, 8), (260, -3)],
            "Follaje olivo" if not tarde else "Trigo",
            (("Follaje bosque", 1), ("Follaje lejano", 3)),
            200,
            (2.1, 5.6),
            flores=(("Flor blanca", 10, 2.6), ("Flor de guayacán", 8, 2.9)),
        )
        for j, (x, h, d) in enumerate(
            [(-240, 63, 1), (-206, 36, -1), (204, 30, 1), (235, 62, -1)]
        ):
            self.ramita(x, -34, h, d, j * 0.25)


def miniatura(web, guarda):
    """Las tarjetas muestran el mismo trazo y encuadre que el cuento elegido."""
    from cuento import pagina2

    lucia = {
        "genero": "nina",
        "piel": "clara",
        "peinado": "coletas",
        "ropa": "jardinera",
    }
    luz = {"genero": "nina", "piel": "oscura", "peinado": "afro", "ropa": "sueter"}
    leo = {
        "genero": "nino",
        "piel": "clara",
        "peinado": "flequillo",
        "ropa": "camiseta",
    }

    def tarjeta(nombre, prota, fondo, pose, amigo, gesto, objeto=None):
        escala = 1.31 if amigo in ("abuela", "panadero") or objeto == "cometa" else 1.53
        page = {
            "escenario": fondo,
            "lado": "izquierda",
            "plano": "medio",
            "actores": [
                {"quien": "protagonista", "pose": pose, "x": 63, "y": -10, "k": escala},
                {
                    "quien": amigo,
                    "pose": gesto,
                    "x": 170,
                    "y": -10,
                    "k": escala,
                    "espejo": True,
                },
            ],
        }
        if objeto:
            page["objeto"] = {
                "id": objeto,
                "x": 115,
                "y": 125 if objeto == "cometa" else -19,
                "k": 1.22,
            }
        sc, pon = pagina2(page, prota, "cuaderno", "gratis")
        pon(0.12)
        sc.camera.data.ortho_scale = 262
        sc.camera.location.x, sc.camera.location.z = 115, 73
        sc.render.resolution_x, sc.render.resolution_y = 640, 480
        guarda(sc, f"{web}/{nombre}.webp", 88)

    tarjeta("estilo-cuaderno", lucia, "jardin", "quieto", "perro", "feliz")
    tarjeta(
        "cuaderno-ultimo-pan", luz, "panaderia", "ofrece", "panadero", "feliz", "pan"
    )
    tarjeta(
        "cuaderno-florero-azul", lucia, "cocina", "piensa", "perro", "triste", "pedazos"
    )
    tarjeta(
        "cuaderno-cometa-de-nico", leo, "colina", "feliz", "amigo", "feliz", "cometa"
    )
    tarjeta("cuaderno-pia-no-vuela", luz, "bosque", "ofrece", "pajarita", "piensa")
    tarjeta(
        "cuaderno-la-semilla", lucia, "jardin", "piensa", "abuela", "habla", "planta"
    )
    tarjeta(
        "cuaderno-gracias-canasta",
        leo,
        "cuarto",
        "quieto",
        "abuela",
        "ofrece",
        "canasta",
    )
