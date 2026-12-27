"""Los seis escenarios del mundo «Amigos gigantes»: hojas enormes en capas que enmarcan una luz en el centro. Doble página de 480 × 240, como en paisajes.py.

    d = Paisaje("selva", "hojas", "izquierda"); d.pose(t)

Tres planos de hojas: al fondo, claras y casi planas; en medio, vivas; delante, oscuras y desenfocadas. El texto va en la luz.
"""
from paisajes import *
from gigantes import pelaje, flor, dentro


# ---------- Hojas ----------
def lamina(x, y, L, g, c, k=.30, cu=0.0, perfil=((0, 0), (.10, .55), (.35, 1), (.65, .86), (.88, .42)), venas=6, cortes=(), oscura=1, claro=3, trazos=0, semilla=1, abajo=-1):
    """Una hoja de L de largo hacia g grados, que se curva cu grados. Cada mitad con su tono, nervios claros y cortes. abajo: lado en sombra."""
    a0 = math.radians(g); N = 24; eje = [(x, y)]
    for i in range(N): a = a0 + math.radians(cu) * (i + .5) / N; eje.append((eje[-1][0] + math.cos(a) * L / N, eje[-1][1] + math.sin(a) * L / N))
    def P(u, v): i = min(N, max(0, u * N)); j = min(int(i), N - 1); f = i - j; a = a0 + math.radians(cu) * u; X, Y = eje[j][0] + (eje[j + 1][0] - eje[j][0]) * f, eje[j][1] + (eje[j + 1][1] - eje[j][1]) * f; return (X - math.sin(a) * v * L * k, Y + math.cos(a) * v * L * k)
    U = [p[0] for p in perfil] + [1]; V = [p[1] for p in perfil] + [0]; an = lambda u: float(np.interp(u, U, V))
    def lado(s):
        q = [P(0, 0)]; cor = sorted(cortes)
        for u, v in perfil[1:]: q.append((u, v))
        q = [(0, 0)] + [(u, v) for u, v in perfil[1:]]; out = []
        for u, v in q: out.append((*P(u, v * s), 0))
        for u, h in cor:
            i = next((i for i, z in enumerate(q) if z[0] > u), len(q)); w = an(u); out_ = [(*P(u - .012, w * s * 1.02), 1), (*P(u - .05, w * s * (1 - h)), 1), (*P(u + .022, w * s * 1.0), 1)]; q.insert(i, (u, w)); out[i:i] = [out_]
        plano = []
        for z in out: plano += z if isinstance(z, list) else [z]
        return plano
    A, B = lado(1), lado(-1); punta = (*P(1, 0), 1); todo = F([(*P(0, 0), 1), *A[1:], punta, *B[1:][::-1]], c, n=4); mitad = B if abajo < 0 else A
    q = [todo, F([(*P(0, 0), 1), *[(*P(u, 0),) for u in (.3, .6, .9)], punta, *mitad[1:][::-1]], c, oscura, n=4), T([P(0, 0), P(.35, .0), P(.7, 0), P(.97, 0)], c, L * .030, claro, .9, .2)]
    for i in range(venas):
        u = .10 + .72 * i / max(1, venas - 1)
        for s in (-1, 1): w = an(min(.96, u + .10)) * .82; q.append(T([P(u, 0), P(u + .05, s * w * .55), P(u + .12, s * w)], c, L * .013, claro if s != abajo else max(claro - 1, 2), .8, .1, 3))
    return q + (pelaje(todo["p"], trazos, c, g + cu / 2, L * .10, L * .010, (3, 0, 1), semilla) if trazos else [])
def platano(x, y, L, g, c, cu=-30, k=.17, semilla=1, **o):
    """Hoja larga de banano, rasgada por el viento."""
    r = random.Random(semilla); return lamina(x, y, L, g, c, k, cu, ((0, 0), (.06, .5), (.18, .95), (.5, 1), (.8, .8), (.93, .42)), 13, [(u + r.uniform(-.03, .03), r.uniform(.35, .75)) for u in (.24, .41, .58, .76)], semilla=semilla, **o)
def monstera(x, y, L, g, c, cu=-14, **o): return lamina(x, y, L, g, c, .44, cu, ((0, 0), (.02, .55), (.12, .92), (.35, 1), (.62, .82), (.85, .42)), 6, [(u, .62) for u in (.22, .38, .54, .70)], **o)
def palma(x, y, R, g, c, n=9, abre=150, tallo=None):
    """Abanico de palmera."""
    q = [tubo([tallo, (x, y)], [R * .06, R * .05], c)] if tallo else []
    for i in sorted(range(n), key=lambda i: -abs(i - (n - 1) / 2)): u = i / (n - 1) - .5; q += lamina(x, y, R * (1 - .45 * abs(u) ** 1.4), g + u * abre, c, .13, u * 46, ((0, 0), (.2, .6), (.55, 1), (.85, .5)), 0, oscura=0 if i % 2 else 1)
    return q
def helecho(x, y, L, g, c, cu=-60, n=11):
    a0 = math.radians(g); X, Y, q, eje = x, y, [], [(x, y)]
    for i in range(n): a = a0 + math.radians(cu) * i / n; X += math.cos(a) * L / n; Y += math.sin(a) * L / n; eje.append((X, Y)); l = L * .30 * math.sin(math.pi * (.16 + .80 * i / n)); q += [z for s in (-1, 1) for z in (F([(X, Y), (X + math.cos(a + s * .75) * l * .5 - math.sin(a + s * .75) * l * .16, Y + math.sin(a + s * .75) * l * .5 + math.cos(a + s * .75) * l * .16), (X + math.cos(a + s * .95) * l, Y + math.sin(a + s * .95) * l, 1), (X + math.cos(a + s * 1.0) * l * .45, Y + math.sin(a + s * 1.0) * l * .45)], c, None if s > 0 else 1, n=3),)]
    return q + [T(eje[::2] + [eje[-1]], c, L * .022, 3, 1, .3)]
def ramito(x, y, L, g, c, cu=-20, n=6, k=.42):
    """Tallo con hojas ovaladas a los dos lados."""
    a0 = math.radians(g); X, Y, q, eje = x, y, [], [(x, y)]
    for i in range(n): a = a0 + math.radians(cu) * i / n; X += math.cos(a) * L / n; Y += math.sin(a) * L / n; eje.append((X, Y)); q += [z for s in (-1, 1) for z in lamina(X, Y, L * .30 * (1 - .35 * i / n), math.degrees(a) + s * 52, c, k, 0, venas=0)]
    return [T(eje[::2] + [eje[-1]], c, L * .024, 1, 1, .4)] + q + lamina(X, Y, L * .26, math.degrees(a), c, k, 0, venas=0)
def loto(x, y, rx, ry, c, corte=200):
    """Hoja de nenúfar tendida en el agua."""
    P = lambda a, k=1.0: (x + rx * k * math.cos(math.radians(a)), y + ry * k * math.sin(math.radians(a))); q = [F([(*P(corte - 7), 1), *[P(corte - 7 - i * 346 / 22) for i in range(1, 22)], (*P(corte + 7), 1), (*P(corte, .22), 1)], c)]
    return q + [T([P(corte, .16), P(a, .5), P(a, .90)], c, .5 + ry * .07, 3, .7, .1, 3) for a in range(corte - 150, corte + 160, 34) if abs(a - corte) > 16] + [T([P(200, .97), P(250, .99), P(300, .98), P(345, .96)], c, .8 + ry * .05, 0, .3, .3)]


class Selva(Paisaje):
    # ---------- piezas comunes ----------
    def X(s, x): return x
    def halo(s, x, y, rx, ry, c="Luz de claro", z=250): s.capa([O(x, y, rx, ry, c, "rubor", 0, 40)], z, sombra=False)
    def lejanas(s, L, z, c, giro=.35):
        """Hojas del fondo: un solo tono suave, sin nervios, que la bruma aclara."""
        for i, (x, y, l, g, cu) in enumerate(L): s.capa([lamina(x, y, l * s.f, g, c, .34, cu, venas=0)[0], *lamina(x, y, l * s.f, g, c, .34, cu, venas=5, oscura=2, claro=3)[1:3]], z - i * .8, (x, y), linea=0, sombra=False, ra=giro, d=i * .13)
    def hojas(s, L, z, giro=.7, sombra=True, paso=1.4):
        """L: (función, x, y, largo, giro, color, opciones). Cada una se mece desde su base."""
        for i, (f, x, y, l, g, c, *o) in enumerate(L): s.capa(f(x, y, l, g, c, **(o[0] if o else {})), z - i * paso, (x, y), linea=.10, ra=giro, d=i * .17, sombra=sombra, dz=.03)
    def liana(s, pts, z, c="Selva honda", w=3.0, hojas=5):
        q = [tubo(pts, [w, w * .8, w * .7], c)]; C = curva(pts, 8, False)
        for i in range(hojas): x, y = C[int(len(C) * (i + .7) / (hojas + .6))]; q += lamina(x, y, 13, -90 + (38 if i % 2 else -38), "Selva jade" if i % 2 else c, .36, 0, venas=0)
        s.capa(q, z, pts[0], ra=.8, d=s.r.random(), dz=.03)
    def rama(s, pts, w, z, c="Tronco rojizo", vetas=16, **m):
        """Tronco o rama con la corteza a trazos a lo largo."""
        b = tubo(pts, w, c); X, Y = pts[0], pts[-1]; C = curva(pts, 8, False)
        def giro(x, y): i = min(range(len(C) - 1), key=lambda i: math.dist(C[i], (x, y))); return math.degrees(math.atan2(C[i + 1][1] - C[i][1], C[i + 1][0] - C[i][0]))
        s.capa([b, *pelaje(b["p"], vetas, c, giro, max(w) * .8, max(w) * .035, (0, 0, 3, 1), 7), T([(x, y) for x, y in C[2:-2:3]], c, max(w) * .05, 0, .3, .1)], z, **m)
    def matas(s, xs, y, c, z, alto=(16, 30), n=7):
        """Penachos de hojas largas que salen del suelo."""
        for i, x in enumerate(xs):
            q = [w for j in range(n) for w in lamina(x + (j - n / 2) * 2.2, y, s.r.uniform(*alto) * (1.15 - .35 * abs(j / (n - 1) - .5) * 2), 90 - (j / (n - 1) - .5) * 116 + s.r.uniform(-8, 8), c if j % 3 else "Selva tierna", .13, -(j / (n - 1) - .5) * 60, venas=0)]; s.capa(q, z - i * .9, (x, y), linea=0, ra=1.0, d=s.r.random(), dz=.03)
    def florecitas(s, L, z, c, k=1.0, tallo="Selva hoja"):
        for i, (x, y, h) in enumerate(L): s.capa([T([(x, y), (x + 1.4, y + h * .5), (x + .4, y + h)], tallo, 1.1 * k, 1, 1, .6), *flor(x + .4, y + h, 3.4 * k, c)], z - i * .6, (x, y), ra=1.4, d=s.r.random(), dz=.02)
    def verde(s, pts, c, claros, z=30, n=1500, alto=(3.5, 9), manchas=70):
        """Suelo de hierba corta con manchas de luz."""
        s.suelo(pts, c, claros, n, alto, z); par = s.trazos(z - 1.1); x = s.np.uniform(-245, 245, manchas); u = s.np.uniform(0, 1, manchas); y = np.interp(x, s.X, s.Y) - 2 - 32 * u; M = np.stack([x, y, s.np.uniform(5, 17, manchas), s.np.uniform(1.0, 2.6, manchas), np.zeros(manchas)], 1)
        for i, (cc, mm) in enumerate(claros[-3:]): par[0].manchas(M[i::3], cc, mm, i * .05, 12)
        s.abajo(s.cierra, par)
    def luces(s, n, zona, r=(1.6, 3.0), c="Flor de guayacán", z=-12):
        """Luciérnagas: pocas, grandes y lentas; laten y derivan un poco."""
        for i in range(n):
            x, y = s.r.uniform(*zona[0]), s.r.uniform(*zona[1]); q = s.r.uniform(*r); s.capa([O(x, y, q * 4.4, q * 4.4, c, "rubor", 0, 24), O(x, y, q, q, "Luz de claro", 3, 0, 14)], z + s.r.uniform(-30, 60), (x, y), sombra=False, xa=s.r.uniform(2, 5), ya=s.r.uniform(2, 4), sxa=.22, sya=.22, d=s.r.random())
    def lluvia(s, n=15, z=-60, c="Flor blanca"):
        """Gotas largas que cruzan la página en un bucle: pocas y tranquilas."""
        par = Capa2(s.e, 1.0); par.forma(T([(0, 0), (-1.1, 13), (-2.4, 28)], c, .72, 3, 1, .1), c); o, *_ = par.hecho("Gota", s.col); L = []
        for i in range(n): h = o if not i else o.copy(); (s.col.objects.link(h) if i else None); L.append((h, -235 + 470 * (i + s.r.uniform(.2, .8)) / n, s.r.random(), s.r.uniform(.8, 1.25), z + s.r.uniform(-40, 70)))
        base = s.pose
        def pose(t):
            base(t)
            for h, x, d, k, zz in L: u = (d + t) % 1; h.matrix_world = s.esp @ Matrix.Translation((x - 14 * u, zz, 216 - 250 * u)) @ Matrix.Scale(k, 4)
        s.pose = pose
    def ondas(s, L, z=26):
        """Círculos que se abren en el agua y se borran."""
        O_ = []
        for i, (x, y, r) in enumerate(L):
            par = Capa2(s.e, 1.0); par.forma(T([(r * math.cos(a), r * .20 * math.sin(a)) for a in [math.radians(12 + 350 * j / 20) for j in range(21)]], "Flor blanca", 1.0, 3, .6, .6), "Flor blanca"); o, *_ = par.hecho(f"Onda {i}", s.col); O_.append((o, x, y, s.r.random()))
        base = s.pose
        def pose(t):
            base(t)
            for o, x, y, d in O_: u = (d + t) % 1; k = .15 + .85 * u; o.matrix_world = s.esp @ Matrix.Translation((x, z, y)) @ Matrix.Scale(k, 4) @ Matrix.Diagonal((1, 1, max(.02, 1 - u ** 3), 1)); o["bruma"] = (*lin(s.agua)[:3], u ** 1.5)
        s.pose = pose
    def marco(s, izq, der, z=24):
        """Las hojas grandes de las esquinas, delante de la zona del texto. En «arriba» solo quedan las de los lados."""
        s.hojas(izq, z, sombra=True); s.hojas(der, z - 8, sombra=True)
    def primero(s, L, z=-150):
        """Hojas casi negras pegadas a la cámara: salen desenfocadas."""
        for i, (f, x, y, l, g, c, *o) in enumerate(L): s.capa(f(x, y, l, g, c, **(o[0] if o else {})), z - i * 12, (x, y), linea=0, ra=.8, d=i * .3, sombra=False, luzx=-.35)


# ---------- Los seis ----------
def selva(s):
    A = s.lado == "arriba"; s.cielo("#D9DC8C", s.zona["fondo"], "#FBF3C8", 0, 200); s.halo(70, 110, 130, 100); s.halo(20, 60, 90, 60)
    s.lejanas([(236, 40, 120, 150, 20), (250, 120, 130, 170, 30), (120, 214, 90, -100, 20), (30, 216, 70, -80, -20), (190, 216, 110, -110, 24), (-60, 30, 80, 60, 30), (-230, 60, 110, 40, -30), (-150, 212, 80, -70, 20)], 236, "Selva sol")
    s.lejanas([(250, 70, 110, 140, 30), (244, 10, 120, 120, 26), (160, 218, 84, -84, -24), (96, 14, 60, 74, 20), (40, 12, 50, 104, -24), (-120, 14, 60, 96, 20)], 205, "Selva tierna"); par = s.trazos(222)
    for x in ((60, 104, 150) if not A else (-140, -60, 70, 160)): par[0].manchas([(x + s.r.uniform(-5, 5), y, s.r.uniform(3, 5), 26, 0) for y in range(10, 210, 22)], "Trigo tierno", 1, 0, 12)
    s.cierra(par); f = s.f
    s.rama([(226, -20), (214, 40 * f), (222, 96 * f), (204, 150 * f), (150, 196 * f + 10)], [46 * f, 36 * f, 32 * f, 26 * f, 20 * f], 150, vetas=40); s.rama([(212, 118 * f), (176, 128 * f), (138, 150 * f), (96, 158 * f)], [22 * f, 17 * f, 12 * f, 2], 148, vetas=18); s.rama([(236, 60 * f), (252, 100), (262, 160)], [22, 16, 12], 147, vetas=10)
    for x, y, l in ((128, 154, 74), (166, 136, 52), (104, 158, 40)): s.liana([(x, y * f), (x - 5, (y - l * .5) * f), (x + 2, (y - l) * f)], 140, "Selva honda", 2.4 * f, 4)
    s.hojas([(platano, 250, 30, 100 * f, 152, "Selva jade", dict(cu=-54)), (monstera, 252, 84 * f, 78 * f, 160, "Selva hoja"), (platano, 214, -4, 92 * f, 112, "Selva hoja", dict(cu=40, semilla=3)), (lamina, 252, 140 * f, 84 * f, 196, "Selva turquesa", dict(cu=24, trazos=16)), (helecho, 176, 4, 60 * f, 124, "Selva tierna"), (lamina, 20, 2, 46 * f, 66, "Selva tierna", dict(cu=-40)), (lamina, 8, 2, 40 * f, 118, "Selva jade", dict(cu=40))], 126)
    s.verde([(-260, 4), (-120, 1), (0, 3), (110, 1), (260, 6)], "Selva hoja", (("Selva jade", 1), ("Selva hoja", 2), ("Selva tierna", 2), ("Follaje lima", 1), ("Selva tierna", 3))); s.matas((14, 196, 226), 0, "Selva hoja", 27, (18, 34)); s.matas((-40, -140) if not A else (-190, -120, 110), -4, "Selva jade", 22, (10, 20))
    s.florecitas(((30, -4, 20), (38, -9, 14), (214, -8, 26), (222, -12, 18), (206, -14, 14)), 12, "Flor de buganvilla", 1.1); s.florecitas(((-168, -14, 13), (-158, -18, 9)), 10, "Flor de flamboyán")
    izq = [(platano, -262, 178, 118, -22, "Selva hoja", dict(cu=-44, trazos=18)), (monstera, -258, 214, 104, -38, "Selva jade", dict(trazos=14)), (palma, -246, 212, 62, -58, "Selva honda", dict(n=9))] if not A else [(platano, -262, 120, 96, -12, "Selva hoja", dict(cu=-54, trazos=16)), (lamina, -256, 70, 74, 26, "Selva jade", dict(cu=-40, trazos=10))]
    der = [(monstera, 256, 208, 116, 216, "Selva turquesa", dict(cu=22, trazos=16)), (lamina, 196, 222, 74, 254, "Selva hoja", dict(cu=20, trazos=10)), (palma, 254, 176, 70, 200, "Selva honda", dict(n=9))] if not A else [(lamina, 258, 118, 84, 196, "Selva turquesa", dict(cu=40, trazos=12))]
    s.marco(izq, der); s.primero([(platano, -256, -44, 104, 62, "Selva noche", dict(cu=-50)), (lamina, -250, -40, 78, 22, "Selva honda", dict(cu=-16)), (platano, 254, -46, 96, 124, "Selva noche", dict(cu=46)), (lamina, 246, -42, 70, 160, "Selva honda", dict(cu=14))])


def estanque(s):
    A = s.lado == "arriba"; s.agua = "#7FB98A"; s.cielo("#DDEB6A", s.zona["fondo"], "#FEFDDB", 10, 200); s.halo(90, 130, 130, 90); s.halo(30, 50, 100, 50, "Follaje lima")
    s.lejanas([(246, 60, 120, 140, 34), (252, 130, 110, 176, 30), (140, 218, 100, -96, 20), (60, 220, 80, -74, -20), (210, 220, 110, -116, 24), (30, 22, 80, 70, 40), (-210, 30, 90, 60, -30)], 236, "Selva sol")
    s.lejanas([(240, 20, 96, 118, 30), (180, 22, 70, 82, -30), (120, 24, 56, 110, 24), (66, 22, 60, 80, 24)], 206, "Selva tierna"); f = s.f
    # hojas de loto en alto, como sombrillas
    def sombrilla(x, y, w, c, z, base=0, inc=0): h = w * .30; s.capa([tubo([(x + inc, base), (x + inc * .4 + 4, y * .5), (x, y)], [3.2 * f, 2.6 * f, 2.6 * f], "Selva hoja"), F([(x - w, y - h * .1), (x - w * .7, y + h * .7), (x - w * .1, y + h), (x + w * .6, y + h * .74), (x + w, y - h * .1, 1), (x + w * .5, y - h * .18), (x - w * .4, y - h * .2)], c), F([(x - w, y - h * .1), (x - w * .4, y - h * .2), (x + w * .5, y - h * .18), (x + w, y - h * .1, 1), (x + w * .5, y - h * .62), (x - w * .1, y - h * .50), (x - w * .6, y - h * .58)], c, 0), *[T([(x, y - h * .1), (x + a * w * .5, y + h * .40), (x + a * w * .88, y + h * (.72 - .5 * abs(a)))], c, w * .02, 3, .6, .1) for a in (-.9, -.5, -.05, .45, .85)]], z, (x + inc, base), ra=.8, d=s.r.random(), dz=.04)
    for x, y, w, c, z, i in ((210, 150, 62, "Selva hoja", 150, 14), (52, 128, 44, "Selva tierna", 160, -10), (150, 176, 50, "Selva tierna", 172, 8), (232, 92, 46, "Selva jade", 140, 6)): sombrilla(x, y * f, w * f, c, z, 20, i)
    s._plano(110, pintura(f"Agua {s.k}", s.e, "#2F6E5C", "#5FA583", "#CFE58E", -34, 34), (-300, -60, 300, 30)); s.partes[-1][0]["bruma"] = (0, 0, 0, 0); s.abajo(s._plano, 31.5, pintura(f"Agua cerca {s.k}", s.e, "#235C50", "#5FA583", "#A9D08A", -34, 26, ("y", 14, 27)), (-300, -60, 300, 40))
    for i, (c, m, n, d) in enumerate((("Selva honda", 1, 34, 0), ("Selva jade", 3, 44, .3), ("Follaje lima", 2, 38, .55), ("Menta de claro", 3, 26, .8))): par = s.trazos(30.6 - i * .4, xa=2.6 if i % 2 else -2.2, d=d); y = s.np.uniform(-33, 18, n); par[0].manchas(np.stack([s.np.uniform(-245, 245, n), y, s.np.uniform(6, 24, n) * (1.2 - y / 60), np.full(n, .75), np.zeros(n)], 1), c, m, 0, 14); s.abajo(s.cierra, par)
    x0 = 0 if A else 118; s.abajo(s.capa, [O(x0 - 6, -15, 142, 11, "Añil", "sombra", 0, 40)], 30.2, sombra=False); s.abajo(s.capa, loto(x0, -8, 138, 15, "Selva hoja", 168), 28, linea=.2)
    for x, y, rx, c in ((-60, 8, 26, "Selva tierna"), (-150, -14, 40, "Selva jade"), (-204, 6, 24, "Selva hoja"), (6, 16, 18, "Selva tierna"), (234, 14, 24, "Selva jade")) if not A else ((-196, -10, 34, "Selva jade"), (-206, 14, 20, "Selva tierna"), (206, -12, 36, "Selva hoja"), (196, 15, 18, "Selva tierna")): s.abajo(s.capa, loto(x, y, rx, rx * .17, c, s.r.choice((20, 160, 200, 340))), 27, linea=.2)
    for x, y, k in ((-126, -8, 1.2), (-44, 10, .8), (232, -16, 1.4)) if not A else ((-172, -8, 1.1), (190, -8, 1.2)): s.capa([F([(x, y), (x + dx * .5 * k - 3.6 * k, y + dy * .6 * k), (x + dx * k, y + dy * k, 1), (x + dx * .5 * k + 3.6 * k, y + dy * .6 * k)], "Rosa nenúfar") for dx, dy in ((-15, 7), (15, 7), (-10, 13), (10, 13), (-4, 17), (5, 17))] + [O(x, y + 4 * k, 4 * k, 3 * k, "Flor de guayacán", 2)], 25, (x, y), ra=.6, d=s.r.random())
    s.ondas(((-90, -20, 26), (-190, -22, 20), (-20, -26, 22), (180, -28, 24), (60, -30, 20)))
    izq = [(lamina, -262, 196, 120, -20, "Selva hoja", dict(cu=-40, k=.40, trazos=18)), (lamina, -256, 150, 74, -34, "Selva jade", dict(cu=-24, k=.36, trazos=10)), (lamina, -170, 226, 72, -58, "Selva tierna", dict(cu=30, k=.42))] if not A else [(lamina, -262, 130, 92, -20, "Selva hoja", dict(cu=-40, k=.40, trazos=14))]
    der = [(lamina, 262, 214, 122, 206, "Selva hoja", dict(cu=30, k=.40, trazos=18, abajo=1)), (lamina, 262, 170, 70, 214, "Selva honda", dict(cu=20, k=.36, trazos=8, abajo=1))] if not A else [(lamina, 262, 130, 88, 200, "Selva jade", dict(cu=40, k=.40, trazos=12, abajo=1))]
    s.marco(izq, der); s.lluvia(16); s.primero([(lamina, -262, -30, 90, 40, "Selva noche", dict(cu=-50, k=.36)), (platano, -244, -48, 84, 84, "Selva honda", dict(cu=-50)), (lamina, 262, -40, 82, 136, "Selva noche", dict(cu=40, k=.36))])


def _arco(s, c1, c2, c3, luz_):
    """Árboles a los lados y copas que cierran por arriba: un marco oscuro con la luz dentro."""
    A = s.lado == "arriba"; T_ = lambda pts, w, z, c, v=24: s.rama(pts, w, z, c, v)
    T_([(-232, -40), (-226, 40), (-234, 110), (-214, 170), (-170, 214)], [50, 34, 30, 30, 26], 22, c1); T_([(-228, 96), (-196, 146), (-150, 176)], [16, 10, 1], 21, c1, 10); T_([(236, -40), (228, 40), (236, 110), (212, 168), (160, 214)], [54, 38, 32, 32, 26], 22, c1); T_([(230, 92), (194, 140), (146, 168)], [18, 11, 1], 21, c1, 10)
    y0 = 196; B = [(x, y0 + (abs(x) / 240) ** 2 * -30 + s.r.uniform(-4, 6), s.r.uniform(17, 25)) for x in range(-236, 240, 20)]
    s.copa([(x, y + 20, r * 1.2) for x, y, r in B], c2, 1300, 18, 5.0, (0, 220), None, .2); s.copa([(x, y + 34, r * 1.15) for x, y, r in B], c3, 900, 4, 5.4, (0, 230), None, .5)
def claro(s):
    A = s.lado == "arriba"; f = s.f; s.cielo("#8FDDB6", s.zona["fondo"], "#E4FBE0", 0, 190); s.halo(60, 100, 150, 90, "Menta de claro")
    par = s.trazos(232)
    for x in range(-220 if A else -30, 240, 27): w = s.r.uniform(3, 6); par[0].manchas([(x + s.r.uniform(-1, 1), y, w, 22, 0) for y in range(12, 210, 18)], "Menta de claro", s.r.choice((0, 1)), 0, 12)
    s.cierra(par); s.copa([(x, 22 * f + s.r.uniform(-4, 6), s.r.uniform(16, 24) * f) for x in range(-250 if A else -40, 262, 24)], "Menta de claro", 700, 212, 4.4); s.copa([(x, 12 * f + s.r.uniform(-4, 4), s.r.uniform(13, 20) * f) for x in range(-250 if A else 0, 262, 26)], "Selva turquesa", 700, 176, 4.0)
    s.verde([(-260, 6), (-120, 2), (0, 4), (110, 2), (260, 8)], "Selva tierna", (("Selva jade", 1), ("Selva tierna", 1), ("Selva tierna", 2), ("Follaje lima", 2), ("Follaje lima", 1)), n=1700)
    for x, y, h, r in ((24, -2, 17, 5.4), (36, -8, 12, 4.4), (196, -6, 20, 6), (208, -12, 13, 4.6), (-40, -10, 14, 4.8), (-60, -14, 9, 3.8), (-176, -8, 16, 5.4), (-160, -14, 10, 4.2), (90, -24, 12, 4.8), (150, -27, 9, 4)): s.capa([T([(x, y), (x + 1, y + h * .5), (x, y + h)], "Selva jade", 1.2, 1, 1, .6), O(x, y + h, r * 1.7, r * 1.7, "Flor blanca", "rubor", 0, 20), *[T([(x + math.cos(a) * r * .2, y + h + math.sin(a) * r * .2), (x + math.cos(a) * r, y + h + math.sin(a) * r)], "Flor blanca", .9, 3, .5, 1, 2) for a in [i * 2 * math.pi / 13 for i in range(13)]], O(x, y + h, r * .55, r * .55, "Nieve lila", 3)], 10 - y * .4, (x, y), ra=1.6, d=s.r.random(), dz=.02)
    _arco(s, "Selva noche", "Selva honda", "Selva noche", None); s.hojas([(ramito, 206, 60, 40, 128, "Follaje lima", dict(cu=30)), (ramito, -214, 34, 36, 44, "Selva tierna", dict(cu=-30))], 14); s.matas((-214, 212, 226), -10, "Selva honda", 6, (16, 30)); s.luces(9, ((20, 200), (60, 160)) if not A else ((-190, 190), (30, 110)), (1.1, 2.0))
    s.primero([(ramito, -238, -48, 84, 66, "Selva noche", dict(cu=-30)), (ramito, 240, -48, 78, 112, "Selva noche", dict(cu=30))])


def espiga(x, y, h, inc, c="Trigo tierno", k=1.0):
    """Una espiga de trigo grande, con sus barbas."""
    P = lambda u: (x + inc * u ** 1.8, y + h * u - abs(inc) * .10 * u ** 3); q = [T([P(0), P(.3), P(.6), P(.78)], c, 1.7 * k, 1, 1, .7)]; X0, Y0 = P(.72); X1, Y1 = P(1.0); a = math.atan2(Y1 - Y0, X1 - X0); L = 26 * k
    for i in range(8):
        u = i / 8; bx, by = X0 + math.cos(a) * L * u, Y0 + math.sin(a) * L * u
        for s in (-1, 1): b = a + s * .55; q += [T([(bx, by), (bx + math.cos(a + s * .22) * 17 * k, by + math.sin(a + s * .22) * 17 * k)], c, .55 * k, 0 if s < 0 else 1, .9, .1, 2), O(bx + math.cos(b) * 3.3 * k, by + math.sin(b) * 3.3 * k, 3.9 * k, 1.9 * k, c, None if s > 0 else 0, math.degrees(a + s * .3), 10)]
    return q + [O(X0 + math.cos(a) * L * 1.04, Y0 + math.sin(a) * L * 1.04, 3.8 * k, 1.7 * k, c, 3, math.degrees(a), 10)]
def trigal(s):
    A = s.lado == "arriba"; f = s.f; s.cielo("#D6E6C4", s.zona["fondo"], "#F8F3DC", 20, 200); s.halo(130, 130, 90, 40, "Flor melocotón"); s.halo(210, 96, 60, 36, "Rosa nenúfar"); s.halo(40, 160, 70, 30, "Menta de claro"); s.nube(150, 176, 1.2, "Flor crema"); s.nube(40, 188, .8, "Flor crema", .4)
    s.monte([(-260, 40), (-100, 52), (30, 44), (140, 62), (260, 50)], "Menta de claro", 226, 160, (("Trigo tierno", 2), ("Selva sol", 2))); s.monte([(-260, 28), (-60, 30), (80, 40), (200, 30), (260, 38)], "Trigo tierno", 204, 300, (("Selva sol", 2), ("Selva tierna", 2), ("Trigo tierno", 3)))
    def fila(xs, y, h, z, c, inc, k):
        for i, x in enumerate(xs): s.capa(espiga(x + s.r.uniform(-4, 4), y + s.r.uniform(-3, 3), h * s.r.uniform(.85, 1.12), inc * s.r.uniform(.7, 1.3), c, k), z - i * .3, (x, y), linea=0, ra=1.5, d=.12 * (x / 60) % 1, dz=.02, sombra=False)
    s.monte([(-260, 14), (0, 16), (120, 20), (260, 16)], "Selva sol", 180, 380, (("Trigo tierno", 2), ("Selva tierna", 1), ("Selva sol", 3))); fila(range(-20 if not A else -240, 250, 15), 10, 46 * f, 172, "Trigo tierno", 16, .62); fila(range(4 if not A else -236, 250, 22), 2, 70 * f, 130, "Selva tierna", 24, .85)
    s.verde([(-260, 5), (-100, 1), (40, 3), (150, 1), (260, 5)], "Selva tierna", (("Selva tierna", 1), ("Selva sol", 1), ("Trigo tierno", 2), ("Selva sol", 2), ("Selva sol", 3)), n=2100, alto=(6, 16)); s.florecitas(((26, -8, 13), (36, -13, 9), (204, -10, 15), (-120, -14, 11), (-134, -18, 8), (-60, -16, 10)), 12, "Flor de hibisco", 1.0); s.florecitas(((214, -14, 11), (-150, -12, 13), (60, -20, 8)), 11, "Flor de hortensia", 1.0)
    fila((214, 232, 246), -8, 128 * (f if A else 1), 14, "Trigo tierno", -34, 1.35); fila((-246, -232, -216), -10, 122 * (f if A else 1), 14, "Trigo tierno", 36, 1.35)
    if not A: s.marco([(lamina, -262, 206, 74, -26, "Selva tierna", dict(cu=-30, k=.24)), (lamina, -262, 180, 60, -10, "Trigo tierno", dict(cu=-40, k=.18))], [(lamina, 262, 210, 88, 206, "Selva tierna", dict(cu=30, k=.22)), (lamina, 262, 190, 70, 192, "Trigo tierno", dict(cu=40, k=.18))])
    for i, (x, h, inc) in enumerate(((-236, 112, 44), (-206, 78, 34), (256, 122, -30), (236, 60, -22))): s.capa(espiga(x, -56, h, inc, "Selva hoja", 1.9), -150 - i * 12, (x, -56), linea=0, ra=1.4, d=i * .2, sombra=False)


def copa(s):
    A = s.lado == "arriba"; f = s.f; s.cielo("#F4C79A", s.zona["fondo"], "#FFF6D8", 0, 200); s.astro(150, 112 * f, 20, "Luz de claro", "Flor de guayacán"); s.halo(130, 100, 120, 80); s.nube(210, 150, 1.4, "Flor crema"); s.nube(60, 172, 1.0, "Flor melocotón", .4); s.nube(116, 40, 1.5, "Flor crema", .7, 232); s.nube(220, 58, 1.2, "Flor crema", .2, 232)
    s.copa([(x, 4 + s.r.uniform(-8, 10), s.r.uniform(18, 28)) for x in range(-250 if A else -40, 262, 28)], "Menta de claro", 900, 214, 4.6); s.copa([(x, -14 + s.r.uniform(-6, 8), s.r.uniform(18, 26)) for x in range(-250 if A else -30, 262, 28)], "Selva jade", 900, 186, 4.6)
    s.rama([(262, 60 * f), (214, 120 * f), (150, 158 * f), (70, 176 * f)], [40 * f, 28 * f, 18 * f, 2], 128, vetas=30); s.rama([(224, 112 * f), (228, 160), (212, 214)], [22, 16, 12], 126, vetas=12)
    s.hojas([(lamina, 80, 176 * f, 40 * f, 200, "Selva tierna", dict(cu=30, k=.36)), (lamina, 96, 172 * f, 44 * f, 250, "Selva hoja", dict(cu=20, k=.36)), (lamina, 130, 164 * f, 46 * f, 284, "Selva tierna", dict(cu=-20, k=.36)), (lamina, 118, 170 * f, 44 * f, 80, "Follaje lima", dict(cu=30, k=.36)), (lamina, 160, 156 * f, 48 * f, 100, "Selva hoja", dict(cu=-20, k=.36)), (lamina, 196, 134 * f, 46 * f, 260, "Selva jade", dict(cu=20, k=.36))], 118)
    # la rama donde se pisa
    s.abajo(s.rama, [(-280, -26), (-120, -20), (20, -17), (150, -19), (290, -10)], [22, 30, 38, 44, 56], 30, "Tronco rojizo", 70); s.abajo(s.capa, [O(x, y, w, 2.4, c, 2, g, 18) for x, y, w, c, g in ((40, -1, 26, "Musgo", 1), (120, 1, 34, "Selva tierna", 0), (196, 4, 24, "Musgo", 3), (-60, -5, 22, "Selva tierna", 2), (-170, -10, 20, "Musgo", 3))], 29, linea=0)
    s.matas((22, 210, 224), 0, "Selva tierna", 26, (10, 19)); s.matas((-90, -180), -8, "Selva hoja", 26, (9, 16)); s.florecitas(((32, -3, 11), (204, 0, 13), (-104, -8, 10), (-196, -10, 11)), 22, "Flor blanca", 1.0); s.hojas([(lamina, -36, -18, 44, -64, "Selva hoja", dict(cu=20, k=.34)), (lamina, -140, -22, 40, -110, "Selva jade", dict(cu=-20, k=.34)), (lamina, 84, -30, 42, -76, "Selva hoja", dict(cu=20, k=.34))], 20)
    izq = [(lamina, -262, 200, 112, -24, "Selva hoja", dict(cu=-40, k=.34, trazos=16)), (lamina, -262, 160, 76, -36, "Selva tierna", dict(cu=-20, k=.34)), (lamina, -196, 226, 78, -62, "Selva jade", dict(cu=30, k=.36))] if not A else [(lamina, -262, 116, 80, -14, "Selva hoja", dict(cu=-50, k=.34, trazos=10))]
    der = [(lamina, 262, 212, 96, 210, "Selva hoja", dict(cu=30, k=.34, trazos=14, abajo=1)), (lamina, 240, 226, 80, 244, "Selva jade", dict(cu=20, k=.34, abajo=1))] if not A else []
    s.marco(izq, der); s.primero([(lamina, -262, -36, 92, 34, "Selva honda", dict(cu=-50, k=.32)), (lamina, 262, -44, 88, 140, "Selva honda", dict(cu=50, k=.32))])


def noche(s):
    A = s.lado == "arriba"; f = s.f; s.cielo("#0A2E40", s.zona["fondo"], "#2C7C78", 0, 200); s.capa([O(144, 142 * f + (6 if A else 0), 62, 62, "Menta de claro", "rubor", 0, 40), O(144, 142 * f + (6 if A else 0), 24 * (f + .2), 24 * (f + .2), "Luz de claro", 3, 0, 40)], 254, sombra=False)
    s.capa([w for x, y in ((40, 176), (78, 150), (106, 186), (196, 176), (218, 140), (30, 128), (226, 196)) for w in (O(x, y * (f + .1 if A else 1), 1.1, 1.1, "Luz de claro", 3),)], 252, (130, 150), sxa=.01, sombra=False)
    par = s.trazos(230)
    for x in range(-220 if A else -20, 240, 31): w = s.r.uniform(3, 6); par[0].manchas([(x + s.r.uniform(-1, 1), y, w, 22, 0) for y in range(12, 210, 18)], "Selva turquesa", 1, 0, 12)
    s.cierra(par); s.copa([(x, 20 * f + s.r.uniform(-4, 6), s.r.uniform(16, 24) * f) for x in range(-250 if A else -40, 262, 24)], "Selva turquesa", 800, 208, 4.4); s.copa([(x, 9 * f + s.r.uniform(-4, 4), s.r.uniform(13, 20) * f) for x in range(-250 if A else 0, 262, 26)], "Selva honda", 700, 174, 4.0)
    s.verde([(-260, 6), (-120, 2), (0, 4), (110, 2), (260, 8)], "Selva honda", (("Selva noche", 1), ("Selva honda", 1), ("Selva honda", 2), ("Selva turquesa", 1), ("Selva honda", 3)), n=1700); s.florecitas(((26, -4, 18), (36, -10, 12), (200, -8, 20), (-52, -12, 13), (-176, -10, 14), (-164, -16, 9)), 12, "Flor de hortensia", 1.2, "Selva turquesa")
    izq = [(platano, -262, 190, 116, -26, "Selva honda", dict(cu=-40, trazos=16)), (monstera, -254, 216, 92, -44, "Selva turquesa", dict(trazos=12)), (lamina, -262, 40, 60, 40, "Selva honda", dict(cu=-30))] if not A else [(platano, -262, 116, 88, -16, "Selva honda", dict(cu=-50, trazos=12))]
    der = [(monstera, 258, 208, 108, 214, "Selva honda", dict(cu=22, trazos=14, abajo=1)), (lamina, 204, 224, 70, 252, "Selva turquesa", dict(cu=20, trazos=8)), (platano, 262, 60, 84, 150, "Selva honda", dict(cu=-40))] if not A else [(lamina, 262, 116, 84, 196, "Selva honda", dict(cu=40, trazos=10, abajo=1))]
    s.marco(izq, der); s.matas((206, 226, -210), -8, "Selva honda", 8, (16, 30)); s.luces(13, ((14, 214), (30, 170)) if not A else ((-200, 200), (24, 110)), (1.8, 3.4)); s.primero([(platano, -256, -46, 100, 60, "Selva noche", dict(cu=-50)), (lamina, 252, -44, 86, 140, "Selva noche", dict(cu=40))])


SELVAS = {"selva": selva, "estanque": estanque, "claro": claro, "trigal": trigal, "copa": copa, "noche": noche}
ESCENAS2.update(SELVAS)
def paisaje(nombre, estilo, *a, **k):
    if estilo == "cuaderno":
        from cuentos_laminas import Cuaderno
        return Cuaderno(nombre, estilo, *a, **k)
    return (Selva if nombre in SELVAS else Paisaje)(nombre, estilo, *a, **k)
