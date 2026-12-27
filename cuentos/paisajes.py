"""Los ocho escenarios de los cuentos de 7 a 10 años, en doble página: 480 × 240, con el suelo en y = 0 y una zona lisa para el texto.
Los del mundo «Amigos gigantes» están en selvas.py, con esta misma clase.

    d = Paisaje("bosque", "gouache", "izquierda"); d.pose(t)

Se dibujan con lo interesante a la derecha y el texto a la izquierda; «derecha» es el reflejo y «arriba» deja libre el cielo.
"""
from pintar import *
from trazo import F, O, T, curva
from mayores import tubo

ANCHO2, ALTO2, PISO2 = 480, 240, 34
# color de la zona del texto, de la letra y del acento (quien habla). La web y el PDF leen esto de mayores.json.
ZONAS = json.load(open(os.path.join(AQUI, "zonas.json")))
LADOS = ("izquierda", "derecha", "arriba")


def pintura(nombre, estilo, c1, c2, c3, y1, y2, alfa=None):
    """Material de un campo grande: tres colores en vertical, con pincelada ancha. alfa = («x», a, b) o («y», a, b): se desvanece con borde pintado."""
    m = bpy.data.materials.new(nombre); g = Nodos(m.node_tree); g.t.nodes.clear(); pos = g.attr("dib", "Vector"); x = g.n("ShaderNodeSeparateXYZ"); g.con(pos, x.inputs[0]); a = pincel(g, pos, 6, .010, 6); y = g.m("ADD", x.outputs[1], g.m("MULTIPLY", g.m("SUBTRACT", a, .5), 46 if estilo != "tinta" else 24))
    q = [lin(c) if isinstance(c, str) else c for c in (c1, c2, c3)]; c = g.mez(g.rampa(y, y1, (y1 + y2) / 2), q[0], q[1]); c = g.mez(g.rampa(y, (y1 + y2) / 2, y2), c, q[2])
    em = g.n("ShaderNodeEmission"); sal = g.n("ShaderNodeOutputMaterial")
    if alfa:
        e, a0, a1 = alfa; b = pincel(g, pos, 74 if e == "x" else 8, .022, 4, 1); f = g.ruido(.09, pos, 2); v = g.m("ADD", x.outputs[0 if e == "x" else 1], g.m("ADD", g.m("MULTIPLY", g.m("SUBTRACT", b, .5), 70 if e == "x" else 34), g.m("MULTIPLY", g.m("SUBTRACT", f, .5), 12))); al = g.rampa(v, a1, a0)
        g.con(c, em.inputs[0]); t = g.n("ShaderNodeBsdfTransparent"); s = g.n("ShaderNodeMixShader"); g.con(al, s.inputs[0]); g.con(t.outputs[0], s.inputs[1]); g.con(em.outputs[0], s.inputs[2]); g.con(s.outputs[0], sal.inputs[0]); m.surface_render_method = "BLENDED"
    else:
        if estilo == "tinta": c = g.mez(g.m("MULTIPLY", g.rampa(g.ruido(.10, pos, 2), .50, .86), .16), c, lin("#8A7F72"))
        g.con(c, em.inputs[0]); g.con(em.outputs[0], sal.inputs[0])
    return m


class Paisaje:
    def __init__(s, nombre, estilo, lado="izquierda", col=None, piso=None):
        """piso: colección del suelo, que lleva su propio sol para que árboles y muebles no lo manchen con sombras sueltas."""
        s.e, s.lado, s.col = estilo, lado, col or bpy.context.scene.collection; s.piso = piso or s.col; s.r = random.Random(nombre); s.np = np.random.default_rng(abs(hash(nombre)) % 1 + sum(map(ord, nombre))); s.partes, s.k = [], 0; s.zona = ZONAS[nombre][estilo]; s.esp = Matrix.Diagonal((-1 if lado == "derecha" else 1, 1, 1, 1)); s.f = .64 if lado == "arriba" else 1.0; s.sat = {"tinta": .20}.get(estilo, 1.0); s.dentro = nombre in ("cuarto", "cocina", "panaderia"); s.aire = None
        ESCENAS2[nombre](s); s._zona()

    # ---------- capas ----------
    def _pon(s, o, z, piv=(0, 0), sombra=True, **mov):
        s.partes.append((o, z, piv, mov)); o.visible_shadow = sombra; s.k += 1
        if s.aire and 60 < z < 250: u = min(1, (z - 60) / 170); o["bruma"] = (*lin(s.aire)[:3], {"gouache": .52, "tinta": .50}.get(s.e, .34) * u * u * (3 - 2 * u))
        return o
    def capa(s, formas, z, piv=(0, 0), sat=None, linea=None, paso=1.15, luzx=0.0, sombra=True, dz=.05, **mov):
        c = Capa2(s.e, s.sat if sat is None else sat, paso, linea, luzx, dz)
        for i, q in enumerate(formas): c.forma({**q, "p": [[x - piv[0], y - piv[1]] for x, y in q["p"]]}, q["c"], s.k * 1000 + i)
        return s._pon(c.hecho(f"Fondo {s.k}", s.col)[0], z, piv, sombra, **mov)
    def trazos(s, z, piv=(0, 0), sat=None, sombra=False, **mov):
        """Capa vacía para miles de pinceladas; se cierra con `s.cierra`."""
        c = Capa2(s.e, s.sat if sat is None else sat); return c, (z, piv, sombra, mov)
    def cierra(s, par): c, (z, piv, sombra, mov) = par; return s._pon(c.hecho(f"Trazos {s.k}", s.col)[0], z, piv, sombra, **mov) if c.v else None
    def pose(s, t):
        for o, z, p, m in s.partes:
            w = math.sin(2 * math.pi * (m.get("n", 1) * t + m.get("d", 0))); o.matrix_world = s.esp @ Matrix.Translation((p[0] + m.get("xa", 0) * w, z, p[1] + m.get("ya", 0) * w)) @ Matrix.Rotation(-math.radians(m.get("ra", 0) * w), 4, "Y") @ Matrix.Diagonal((1 + m.get("sxa", 0) * w, 1, 1 + m.get("sya", 0) * w, 1))
    def _plano(s, z, m, caja=(-300, -80, 300, 260)):
        me = bpy.data.meshes.new("Campo"); a, b, c, d = caja; me.from_pydata([(a, 0, b), (c, 0, b), (c, 0, d), (a, 0, d)], [], [(0, 1, 2, 3)]); me.attributes.new("dib", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", [a, b, 0, c, b, 0, c, d, 0, a, d, 0]); me.materials.append(m); o = bpy.data.objects.new(f"Campo {s.k}", me); s.col.objects.link(o); return s._pon(o, z, sombra=False)
    def _zona(s):
        """El velo que limpia el sitio del texto. Va detrás del suelo cercano, así que la hierba sigue de lado a lado."""
        z = s.zona["fondo"]; c = (z, z, z); al = ("x", -62, 4) if s.lado != "arriba" else ("y", 128, 92)
        if s.lado == "arriba": al = ("y", 124, 98)
        s._plano(171.5 if s.dentro else 33, pintura(f"Zona {s.k}", s.e, *c, 0, 200, al)); s.partes[-1][0]["bruma"] = (0, 0, 0, 0)

    def abajo(s, f, *a, **k):
        """Llama a f dibujando en la colección del suelo."""
        c, s.col = s.col, s.piso
        try: return f(*a, **k)
        finally: s.col = c
    def apoya(s, x0, x1, y, z, h=4.5): s.abajo(s.capa, [O((x0 + x1) / 2 - 5, y, (x1 - x0) * .60 + 4, h, "Añil", "sombra", 0, 26)], z, sombra=False)

    # ---------- cielo y lejos ----------
    def cielo(s, alto, medio, bajo, y1=10, y2=190): s.aire = medio; s._plano(262, pintura(f"Cielo {s.k}", s.e, bajo, medio, alto, y1, y2))
    def astro(s, x, y, r, c, halo): s.capa([O(x, y, r * 2.3, r * 2.3, halo, "rubor", 0, 30), O(x, y, r, r, c, 3, 0, 30)], 256, sombra=False)
    def nube(s, x, y, k, c="Nieve lila", d=0.0, z=238):
        q = []
        for i in range(26): a = s.r.uniform(-1, 1); h = (1 - a * a) ** .6; r = s.r.uniform(5, 11) * (.55 + .6 * h) * k; q.append((s.r.uniform(-.2, 1) * h, O(x + a * 38 * k, y + s.r.uniform(0, .8) * h * 21 * k + r * .25, r * 1.25, r, c, None, s.r.uniform(-15, 15), 14)))
        q = [w for _, w in sorted(q, key=lambda t: -t[0])] + [O(x + a * k, y - 1 * k, 11 * k, 3.6 * k, c, None, 0, 14) for a in (-30, -14, 4, 20, 33)]; s.capa(q, z, linea=0 if s.e != "tinta" else .42, luzx=.30 if s.e != "tinta" else .22, sombra=False, xa=3.2, d=d)
    def monte(s, pts, c, z, matas=0, colores=(), linea=None):
        """Una loma con su textura: pinceladas que siguen la ladera."""
        P = curva(pts, 8, False); P = [(x, y + s.r.uniform(-.5, .5)) for x, y in P]; s.capa([{"p": [list(p) for p in P] + [[P[-1][0], -60], [P[0][0], -60]], "c": c}], z, linea=linea, sombra=False); X, Y = np.array(P).T
        if matas:
            par = s.trazos(z - 1.5); x = s.np.uniform(X.min(), X.max(), matas); top = np.interp(x, X, Y); y = top - s.np.uniform(1, 46, matas) ** 1.0; pend = np.interp(x + 4, X, Y) - np.interp(x - 4, X, Y); w = s.np.uniform(2.5, 8, matas); M = np.stack([x, y, w, w * .20, np.arctan2(pend, 8) + s.np.normal(0, .12, matas)], 1)
            for i, (cc, mm) in enumerate(colores): par[0].manchas(M[i::len(colores)], cc, mm, i * .05)
            s.cierra(par)
        return X, Y
    def abetos(s, xs, base, alto, z, c="Abeto"):
        """Un bosque de coníferas a lo lejos, a golpes de pincel."""
        par = s.trazos(z); B = [[] for _ in range(4)]; Tr = []
        for x in xs:
            h = alto * s.r.uniform(.7, 1.15); y0 = base(x) if callable(base) else base; Tr.append((x, y0 + h * .06, .5, h * .10, 0))
            for j in range(9):
                u = j / 8; w = h * .23 * (1 - u) + .6
                for q in (-1, 0, 1): B[(2 if q > 0 else 1 if q == 0 else 0) if s.r.random() < .8 else s.r.randrange(4)].append((x + q * w * .5 + s.r.uniform(-.4, .4), y0 + h * (.10 + .86 * u) - abs(q) * h * .035, w * .62, h * .040, -q * .5))
        par[0].manchas(Tr, "Caoba", 0, 0)
        for i in range(4): par[0].manchas(B[i], c, i, .05 + i * .05)
        s.cierra(par)

    # ---------- cerca ----------
    def suelo(s, pts, c, hierba, n=1500, alto=(5, 13), z=30, flores=(), camino=None):
        """El suelo donde se pisa y su hierba, brizna a brizna: más clara y corta al fondo, más larga y oscura delante."""
        c0, s.col = s.col, s.piso; P = curva(pts, 8, False); s.capa([{"p": [list(p) for p in P] + [[P[-1][0], -70], [P[0][0], -70]], "c": c}], z, linea=0); X, Y = np.array(P).T
        if camino: s.capa(camino, z - 1.2, linea=0 if s.e != "tinta" else .3)
        filas = 12
        for f in range(filas):
            u = f / (filas - 1); m = int(n / filas); x = s.np.uniform(-245, 245, m); y = np.interp(x, X, Y) * (1 - u) - 36 * u + s.np.normal(0, 1.4, m) - 1.5; h = s.np.uniform(*alto, m) * (.55 + .75 * u); par = s.trazos(z - 2 - f * 1.9, (0, -20), xa=.35 + .4 * u, d=f * .07)
            if camino: q = _dentro(np.stack([x, y], 1), np.array(camino[0]["p"])); x, y, h = x[~q], y[~q], h[~q]; m = len(x)
            B = np.stack([x, y + 20, h, s.np.uniform(.7, 1.3, m) * (.7 + .5 * u), s.np.normal(1.2, 2.4, m) * (.6 + u)], 1); k = len(hierba)
            for i, (cc, mm) in enumerate(hierba): par[0].briznas(B[i::k], cc, mm, i * .05)
            s.cierra(par)
        s.X, s.Y = X, Y
        for cc, cuantas, tam in flores: s.flores(cuantas, cc, tam, z)
        s.col = c0
    def flores(s, n, c, tam, z=30, zona=(-240, 240)):
        """Flores sueltas entre la hierba, en tres profundidades."""
        for f in range(3):
            u = f / 2; q = []
            for _ in range(n // 3):
                x = s.r.uniform(*zona); y = (np.interp(x, s.X, s.Y) - 3) * (1 - u) - 26 * u + s.r.uniform(-4, 4); t = tam * s.r.uniform(.75, 1.2) * (.62 + .5 * u); h = s.r.uniform(6, 12) * (.7 + .5 * u); i = s.r.uniform(-2.4, 2.4); q.append(T([(x, y), (x + i * .3, y + h * .5), (x + i, y + h)], "Follaje bosque", .5, 1, .8, .5)); a0 = s.r.uniform(0, 6.28); inc = s.r.uniform(.6, 1)
                q += [O(x + i + math.cos(a) * t * .52, y + h + math.sin(a) * t * .52 * inc, t * .46, t * .34, c, 2 if j % 3 else 3, math.degrees(a), 8) for j, a in enumerate([a0 + j * 1.2566 for j in range(5)])] + [O(x + i, y + h, t * .28, t * .26, "Flor de guayacán" if c != "Flor de guayacán" else "Flor de flamboyán", 2, 0, 8)]
            s.capa(q, z - 5 - f * 9, (0, -20), xa=.6, d=s.r.random(), sat=None if s.e != "tinta" else .42, dz=.012)
    def copa(s, bolas, c, n, z, L=3.0, piv=(0, 0), claros=None, d=0.0):
        """Follaje a pinceladas: cada hoja toma su tono según de dónde le llega la luz."""
        par = s.trazos(z, piv, sombra=True, ra=.5, d=d); B = np.array(bolas, float); par[0].manchas([(x - piv[0], y - piv[1], r * .97, r * .93, 0) for x, y, r in bolas], c, 0, 0, 22); w = B[:, 2] ** 2; tin = s.e == "tinta"; i = s.np.choice(len(B), n, p=w / w.sum()); a = s.np.uniform(0, 2 * np.pi, n); u = np.sqrt(s.np.random(n)) * 1.05; dx, dy = np.cos(a) * u, np.sin(a) * u
        lz = dx * .55 + dy * .72 + s.np.normal(0, .26, n) + (B[i, 1] - B[:, 1].mean()) / (np.ptp(B[:, 1]) + 1) * .45; t = np.digitize(lz, (-.42, .12, .74)); x, y = B[i, 0] + dx * B[i, 2] - piv[0], B[i, 1] + dy * B[i, 2] - piv[1]; l = s.np.uniform(.7, 1.25, n) * L; M = np.stack([x, y, l, l * .46, a + s.np.normal(0, .7, n)], 1)
        for k in range(4): q = t == k; par[0].manchas(M[q], (claros if claros and k > 1 else c), k if not claros else {2: 2, 3: 3}.get(k, k), .2 + k * .30, 6)
        if tin: q = np.where(t >= 1)[0][::3]; par[0].manchas(np.stack([M[q, 0] - .5, M[q, 1] - .6, M[q, 2] * 1.0, np.full(len(q), .20), M[q, 4]], 1), "tinta", "tinta", 1.35, 5)
        s.cierra(par)
        if tin: s.capa([T([(x + math.cos(b) * r * .8, y + math.sin(b) * r * .8) for b in (e, e + .5, e + 1.0)], "tinta", .5) for x, y, r in bolas for e in (.2, 2.4, 4.2)], z - 2, piv, ra=.5, d=d, sombra=False)
    def tronco(s, x, y, h, w, z, c="Corteza cálida", ramas=(), inc=0.0):
        q = [F([(x - w * .95, y - 3), (x - w * .52, y + h * .10), (x - w * .40 + inc * .5, y + h * .55), (x - w * .34 + inc, y + h), (x + w * .34 + inc, y + h), (x + w * .42 + inc * .5, y + h * .55), (x + w * .58, y + h * .10), (x + w * 1.05, y - 3), (x + w * .3, y - 1), (x - w * .3, y - 1.4)], c)]
        for a, l, g in ramas: r = math.radians(a); X, Y = x + inc, y + h * g; q.insert(0, tubo([(X, Y), (X + math.sin(r) * l * .5, Y + math.cos(r) * l * .55), (X + math.sin(r) * l, Y + math.cos(r) * l)], [w * .5, w * .34, w * .16], c))
        for i in range(9): b = -.36 + .09 * i + s.r.uniform(-.03, .03); q.append(T([(x + w * b, y + h * s.r.uniform(.02, .2)), (x + w * b * .9 + inc * .4, y + h * .45), (x + w * b * .8 + inc * .9, y + h * s.r.uniform(.7, .95))], c, s.r.uniform(.3, .7), 0 if i < 6 else 3))
        q.append(O(x - w * .05, y + h * .42, w * .12, w * .2, c, 0)); s.capa(q, z)
    def arbol(s, x, y, k, c, z, n=2300, claros=None, tr="Corteza cálida", d=0.0, L=3.0):
        k *= s.f; L *= max(.75, s.f)
        s.apoya(x - 34 * k, x + 24 * k, y - 2, 29.4, 5 * k); s.tronco(x, y, 66 * k, 13 * k, z, tr, ((-48, 40 * k, .62), (44, 42 * k, .70), (-20, 36 * k, .92), (24, 34 * k, .95)))
        s.copa([(x, y + 104 * k, 27 * k), (x - 28 * k, y + 88 * k, 22 * k), (x + 30 * k, y + 90 * k, 23 * k), (x - 14 * k, y + 72 * k, 17 * k), (x + 18 * k, y + 72 * k, 18 * k), (x - 44 * k, y + 70 * k, 14 * k), (x + 47 * k, y + 72 * k, 14 * k), (x + 12 * k, y + 124 * k, 18 * k), (x - 14 * k, y + 121 * k, 17 * k)], c, n, z - 9, L, (x, y + 40 * k), claros, d)
    def arbusto(s, x, y, k, c, z, n=420, flor=None, d=0.0, claros=None):
        s.copa([(x, y + 9 * k, 12 * k), (x - 13 * k, y + 5 * k, 9 * k), (x + 14 * k, y + 6 * k, 10 * k)], c, n, z, 2.2 * max(.8, k), (x, y), claros, d)
        if flor: s.capa([w for _ in range(int(13 * k)) for a, h in [(s.r.uniform(-20, 20) * k, s.r.uniform(2, 19) * k)] for w in [O(x + a + math.cos(b) * 1.5, y + h + math.sin(b) * 1.5, 1.3, 1.1, flor, 2 if i % 2 else 3, 0, 7) for i, b in enumerate((.3, 1.6, 2.8, 4.1, 5.3))] + [O(x + a, y + h, .8, .8, "Flor crema", 2, 0, 6)]], z - 6, (x, y), ra=.5, d=d, sat=None if s.e != "tinta" else .42, dz=.02)
    def rocas(s, L, z, c="Gris piedra"):
        q = []
        for x, y, w in L: h = w * s.r.uniform(.5, .66); q += [F([(x - w * .5, y), (x - w * .46, y + h * .5), (x - w * .22, y + h * .92), (x + w * .1, y + h), (x + w * .38, y + h * .7), (x + w * .52, y + h * .2), (x + w * .48, y - 1), (x, y - 2)], c), T([(x - w * .2, y + h * .86), (x - w * .08, y + h * .5), (x - w * .16, y + h * .2)], c, .5, 0), T([(x + w * .08, y + h * .5), (x + w * .26, y + h * .36)], c, .4, 0), O(x + w * .16, y + h * .8, w * .16, h * .07, "Musgo", 2, -18, 8)]
        s.capa(q, z)
    def delante(s, c, flor=None, xs=(212, 240), y=-50):
        """Hojas muy cerca de la cámara, en la esquina del dibujo: salen desenfocadas y dan profundidad."""
        for i, x in enumerate(xs):
            q = []
            for a, L in ((-52, 40), (-28, 58), (-4, 66), (20, 58), (46, 44)): r = math.radians(a + i * 6); X, Y = x + math.sin(r) * L, y + math.cos(r) * L; nx, ny = math.cos(r), -math.sin(r); mx, my = x + math.sin(r) * L * .5, y + math.cos(r) * L * .5; q += [F([(x, y), (mx - nx * 6, my - ny * 6), (X, Y, 1), (mx + nx * 6, my + ny * 6)], c), T([(x, y), (mx, my), (X, Y)], c, .7, 0)]
            if flor and not i: q += [O(x - 14 + math.cos(b) * 5, y + 60 + math.sin(b) * 5, 5, 4, flor, None, math.degrees(b), 10) for b in (.3, 1.56, 2.8, 4.07, 5.3)] + [O(x - 14, y + 60, 3, 3, "Flor de guayacán", 2)]
            s.capa(q, -150 - i * 14, (x, y), ra=.7, d=i * .3, sombra=False)
    def hojas_que_caen(s, desde, c, z=-30, n=5):
        """Pocas hojas, grandes y lentas: n copias en un solo camino, que tarda n bucles."""
        (x0, y0), (x1, y1) = desde; y0 *= s.f; par = Capa2(s.e, 1.0 if s.e != "tinta" else .7); par.forma(F([(-4.6, 0, 1), (-1.6, 2.1), (1.8, 1.8), (4.8, .3, 1), (1.6, -1.7), (-1.8, -1.7)], c), c); par.forma(T([(-4.4, 0), (0, .2), (6.2, .5)], c, .4, 0), c); o, *_ = par.hecho("Hoja", s.col); s.caen = [(o if not i else o.copy(), i / n) for i in range(n)]
        for h, _ in s.caen[1:]: s.col.objects.link(h)
        s._cae = (x0, y0, x1, y1, z, n); base = s.pose
        def pose(t):
            base(t); 
            for h, d in s.caen:
                p = (d + t / n) % 1; u = min(1, p / (1 - 1 / n)); w = 2 * math.pi * 1.6 * u; am = min(1, (1 - u) * 4); k = min(1, p * n / .8) if p < .5 else min(1, (1 - p) * n / .8); k = max(.001, k * k * (3 - 2 * k)); h.matrix_world = s.esp @ Matrix.Translation((x0 + (x1 - x0) * u + 11 * math.sin(w) * am, z, y0 + (y1 - y0) * u + 3 * math.cos(2 * w) * am * min(1, u * 6))) @ Matrix.Rotation(-math.radians(24 + 34 * math.cos(w) * am), 4, "Y") @ Matrix.Scale(k, 4)
        s.pose = pose

    # ---------- pueblo e interiores ----------
    def casa(s, x, y, w, h, muro, techo, z, puerta="Verde puerta", ventana="Azul de sombra", flor="Flor de hibisco", balcon=False):
        w, h = w * s.f, h * s.f
        q = [F([(x - w / 2, y - 4, 1), (x + w / 2, y - 4, 1), (x + w / 2, y + h, 1), (x - w / 2, y + h, 1)], muro, n=2), F([(x - w / 2 - .6, y - 4, 1), (x + w / 2 + .6, y - 4, 1), (x + w / 2 + .6, y + h * .13, 1), (x - w / 2 - .6, y + h * .12, 1)], "Rojo zócalo", n=2)]
        for _ in range(5): a, b = s.r.uniform(-.42, .42) * w, s.r.uniform(.2, .8) * h; q += [F([(x + a, y + b), (x + a + 4, y + b + 2.4), (x + a + 8, y + b + .6), (x + a + 6, y + b - 2), (x + a + 2, y + b - 1.8)], muro, 1), T([(x + a + 1.4, y + b + .4), (x + a + 6, y + b + .5)], "Barro", .7, 2, 1, 1)]
        q.append(F([(x - w / 2, y + h - 5, 1), (x + w / 2, y + h - 3.4, 1), (x + w / 2, y + h, 1), (x - w / 2, y + h, 1)], muro, 0, n=2)); pw = w * .20; px = x - w * .22
        q += [F([(px - pw * .62, y - 4, 1), (px + pw * .62, y - 4, 1), (px + pw * .62, y + h * .46), (px, y + h * .55), (px - pw * .62, y + h * .46)], "Piedra rosada", n=3), F([(px - pw / 2, y - 4, 1), (px + pw / 2, y - 4, 1), (px + pw / 2, y + h * .44), (px, y + h * .51), (px - pw / 2, y + h * .44)], puerta, n=3)] + [T([(px + pw * k, y - 3), (px + pw * k, y + h * .47)], puerta, .4, 0, 1, 1) for k in (-.26, 0, .26)] + [O(px + pw * .34, y + h * .2, .9, .9, "Mostaza", 3)]
        for vx, vy in (((.2, .56),) if not balcon else ((.2, .30), (.2, .76), (-.22, .78))):
            vw, vh = w * .24, h * (.30 if not balcon else .20); X, Y = x + vx * w, y + vy * h; q += [F([(X - vw * .62, Y - vh * .6, 1), (X + vw * .62, Y - vh * .6, 1), (X + vw * .62, Y + vh * .6, 1), (X - vw * .62, Y + vh * .6, 1)], "Madera de portón", n=2), F([(X - vw * .5, Y - vh * .5, 1), (X + vw * .5, Y - vh * .5, 1), (X + vw * .5, Y + vh * .5, 1), (X - vw * .5, Y + vh * .5, 1)], ventana, 1, n=2), F([(X - vw * .5, Y + vh * .1, 1), (X + vw * .1, Y + vh * .5, 1), (X - vw * .5, Y + vh * .5, 1)], ventana, 3, n=2), T([(X, Y - vh * .5), (X, Y + vh * .5)], "Madera de portón", 1.1, 1, 1, 1), T([(X - vw * .5, Y), (X + vw * .5, Y)], "Madera de portón", 1.1, 1, 1, 1)]
            for lado in (-1, 1): q += [F([(X + lado * vw * .64, Y - vh * .58, 1), (X + lado * vw * 1.0, Y - vh * .62, 1), (X + lado * vw * 1.0, Y + vh * .62, 1), (X + lado * vw * .64, Y + vh * .58, 1)], puerta, n=2)] + [T([(X + lado * vw * .68, Y + vh * k), (X + lado * vw * .96, Y + vh * k)], puerta, .5, 0, 1, 1) for k in (-.4, -.2, 0, .2, .4)]
            q += [F([(X - vw * .62, Y - vh * .62, 1), (X + vw * .62, Y - vh * .62, 1), (X + vw * .54, Y - vh * .86, 1), (X - vw * .54, Y - vh * .86, 1)], "Barro", n=2)] + [O(X + vw * s.r.uniform(-.58, .58), Y - vh * .6 + s.r.uniform(-1, 3), 1.5, 1.3, s.r.choice(("Follaje bosque", "Follaje fresco", flor, flor)), s.r.choice((2, 3)), 0, 7) for _ in range(22)]
        s.capa(q, z); par = s.trazos(z - 3, sombra=True); H = h * .40; filas = 7
        s.capa([F([(x - w * .60, y + h - 2, 1), (x + w * .60, y + h - 2, 1), (x + w * .44, y + h + H, 1), (x - w * .44, y + h + H, 1)], techo, 0, n=2)], z - 1.4)
        for f in range(filas):
            u = f / (filas - 1); an = w * (1.22 - .32 * u); m = max(6, int(an / 3.8)); xs = x - an / 2 + an / m * (np.arange(m) + .5); ys = np.full(m, y + h - 1 + H * u); t = s.np.choice(4, m, p=(.12, .30, .43, .15))
            for k in range(4): q = t == k; par[0].manchas(np.stack([xs[q], ys[q], np.full(q.sum(), an / m * .50), np.full(q.sum(), H / filas * .82), np.zeros(q.sum())], 1), techo, k, f * .16 + k * .02, 9)
        s.cierra(par)
    def caja(s, x0, y0, x1, y1, c, m=None): return F([(x0, y0, 1), (x1, y0, 1), (x1, y1, 1), (x0, y1, 1)], c, m, n=2)
    def vetas(s, x0, y0, x1, y1, c, n=5): return [T([(x0 + (x1 - x0) * s.r.uniform(0, .3), y := y0 + (y1 - y0) * (i + .5) / n), ((x0 + x1) / 2, y + s.r.uniform(-.5, .5)), (x0 + (x1 - x0) * s.r.uniform(.7, 1), y)], c, .32, 0) for i in range(n)]
    def interior(s, muro, piso, friso, alto_friso=34):
        """Pared lisa, zócalo de madera y suelo de tablas en perspectiva. La pared es la zona del texto."""
        z = s.zona["fondo"]; osc = "#" + "".join(f"{int(int(z[i:i + 2], 16) * .86):02X}" for i in (1, 3, 5)); s._plano(182, pintura(f"Pared {s.k}", s.e, osc, z, z, 0, 120)); q = [s.caja(-260, -2, 260, alto_friso, friso)] + [T([(x, 0), (x, alto_friso - 2)], friso, .5, 0, 1, 1) for x in range(-250, 260, 14)] + [s.caja(-260, alto_friso - 1, 260, alto_friso + 3, friso, None), s.caja(-260, -3, 260, 5, friso)]; s.capa(q, 176)
        q = [s.caja(-280, -60, 280, 0, piso)] + [T([(x * .62, 0), (x, -36)], piso, .5, 0, 1, 1) for x in range(-460, 470, 26)] + [T([(x + s.r.uniform(-8, 8), y), (x + 16, y)], piso, .4, 0, 1, 1) for y in (-6, -14, -24) for x in range(-240, 240, 44)]; s.abajo(s.capa, q, 168, linea=0); s.apoya(-260, 260, 1, 166, 9)
    def _zona_dentro(s): pass
    def ventana(s, x, y, w, h, c_fuera, noche=False, cortina="Rosa palo"):
        q = [s.caja(x - w / 2 - 5, y - h / 2 - 5, x + w / 2 + 5, y + h / 2 + 5, "Madera de portón")]; s.capa(q, 170); s._plano(168.5, pintura(f"Vidrio {s.k}", s.e, *c_fuera, y - h / 2, y + h / 2), (x - w / 2, y - h / 2, x + w / 2, y + h / 2))
        if noche: s.capa([O(x + w * .2, y + h * .2, 8, 8, "Flor crema", 3, 0, 24), O(x + w * .2 - 3.6, y + h * .2 + 1.6, 7, 7, "Violeta noche", 0, 0, 24)], 167.5, sombra=False); s.capa([O(x + a * w, y + b * h, .7, .7, "Flor crema", 3, 0, 6) for a, b in ((-.4, .36), (-.3, .1), (-.14, .3), (0, -.04), (-.38, -.16), (.38, -.1), (.06, .42), (.42, .4))], 167, (x, y), sxa=.02, sya=.02, sombra=False)
        else: s.copa([(x - w * .3, y - h * .42, 11), (x + w * .1, y - h * .46, 13), (x + w * .38, y - h * .38, 9)], "Follaje bosque", 260, 167, 2.0, (x, y - h * .5))
        q = [s.caja(x - 1.4, y - h / 2, x + 1.4, y + h / 2, "Madera de portón"), s.caja(x - w / 2, y - 1.3, x + w / 2, y + 1.3, "Madera de portón"), s.caja(x - w / 2 - 9, y - h / 2 - 10, x + w / 2 + 9, y - h / 2 - 5, "Madera de portón")]; s.capa(q, 164)
        if cortina:
            for l in (-1, 1): X = x + l * (w / 2 + 3); s.capa([F([(X - 10, y + h / 2 + 11, 1), (X + 10, y + h / 2 + 11, 1), (X + 8 + l * 3, y), (X + 9 + l * 5, y - h / 2 - 14, 1), (X - 9 + l * 5, y - h / 2 - 14, 1), (X - 8 + l * 3, y)], cortina)] + [T([(X + k, y + h / 2 + 9), (X + k * .9 + l * 3, y), (X + k + l * 5, y - h / 2 - 12)], cortina, .7, 0) for k in (-6, -2, 2.6, 6.6)], 158, (X, y + h / 2 + 11), ra=.5, d=l * .2)
            s.capa([tubo([(x - w / 2 - 19, y + h / 2 + 12), (x + w / 2 + 19, y + h / 2 + 12)], [2, 2], "Caoba")], 156)


# ---------- Los ocho ----------
def jardin(s):
    s.cielo("#7FBEDA" if s.e != "tinta" else "#DCD9CD", s.zona["fondo"], "#FBE9CF" if s.e != "tinta" else "#F4ECDD"); s.nube(120, 158, 1.25); s.nube(214, 178, .8, d=.3)
    X, Y = s.monte([(-260, 34), (-120, 46), (-20, 40), (90, 66), (180, 56), (260, 74)], "Follaje eucalipto", 214, 260, (("Follaje lejano", 2), ("Abeto", 2), ("Prado alpino", 3))); s.abetos([x for x in range(-20, 250, 9)], lambda x: np.interp(x, X, Y) - 5, 21, 205)
    s.monte([(-260, 24), (-90, 22), (40, 34), (150, 26), (260, 38)], "Prado alpino", 180, 420, (("Follaje lejano", 3), ("Prado dorado", 2), ("Follaje fresco", 2)))
    s.casa(182, 6, 92, 74, "Crema tapia", "Teja roja", 126); s.arbol(76, 2, .92, "Follaje bosque", 96, 2000, "Follaje banano"); q = []
    for x in range(-250, 262, 13): h = 27 + s.r.uniform(-1.6, 1.6); q += [F([(x - 4.4, -4, 1), (x + 4.4, -4, 1), (x + 4.2, h - 3, 1), (x, h + 2.4, 1), (x - 4.2, h - 3, 1)], "Madera dorada", n=2), T([(x - 1.6, 1), (x - 1.4, 12), (x - 1.8, h - 4)], "Madera dorada", .36, 0), O(x, 19, .55, .55, "Caoba", 0, 0, 6)]
    s.capa([tubo([(-256, y), (0, y + .8), (260, y)], [3.2, 3.4, 3.2], "Madera dorada") for y in (8.4, 19)] + q, 60)
    s.suelo([(-260, 4), (-100, 2), (40, 4), (160, 2), (260, 5)], "Follaje fresco", (("Follaje bosque", 1), ("Follaje fresco", 2), ("Follaje banano", 2), ("Follaje bosque", 2), ("Prado dorado", 2)), 2100, flores=(("Flor blanca", 26, 4.0), ("Flor de hibisco", 15, 4.6), ("Flor de jacaranda", 15, 4.2)))
    s.arbusto(222, -6, 1.3, "Follaje bosque", 6, 620, "Flor de buganvilla", .2); s.arbusto(20, 2, .8, "Follaje bosque", 26, 320, "Flor de hortensia", .6); s.delante("Follaje bosque", "Flor de hibisco"); s.hojas_que_caen(((70, 86), (20, -14)), "Follaje fresco")
def bosque(s):
    s.cielo("#B9D3A8" if s.e != "tinta" else "#D8D6C4", s.zona["fondo"], "#FFF3CF" if s.e != "tinta" else "#F6F0E2", 0, 200); X, Y = s.monte([(-260, 30), (-60, 36), (60, 44), (260, 40)], "Salvia pálida", 220, 160, (("Follaje lejano", 3), ("Follaje eucalipto", 2)))
    s.abetos([x + s.r.uniform(-4, 4) for x in range(-60 if s.f == 1 else -250, 256, 11)], 30, 74 * s.f, 212, "Follaje eucalipto"); s.abetos([x + s.r.uniform(-5, 5) for x in range(-10, 256, 17)], 20, 92 * s.f, 190, "Abeto")
    f = .5 if s.f < 1 else 1; e = lambda B: [(x, y * f, r * (.66 if f < 1 else 1)) for x, y, r in B]
    for x, h, w, z in ((8, 190, 8, 150), (48, 200, 9, 146), (112, 200, 11, 140), (168, 200, 9, 144), (234, 200, 12, 138)): s.tronco(x, 6, h * f, w * f, z, "Corteza gris", inc=s.r.uniform(-4, 4))
    s.copa(e([(x, 186 + s.r.uniform(-8, 8), s.r.uniform(20, 28)) for x in range(-10 if f < 1 else 20, 262, 18 if f < 1 else 26)]), "Follaje bosque", 2300, 132, 3.4 * max(.75, f), (120, 200 * f), "Follaje fresco"); s.tronco(206, -4, 200 * f, 26 * f, 74, "Corteza cálida", ((-58, 66 * f, .66), (-38, 58 * f, .86)), 6 * f); s.copa(e([(150, 160, 20), (172, 178, 26), (214, 172, 27), (240, 156, 24), (132, 178, 18), (240, 190, 26)]), "Follaje bosque", 2000, 62, 3.4 * max(.75, f), (210, 180 * f), "Follaje banano", .3)
    s.suelo([(-260, 6), (-100, 3), (30, 8), (130, 4), (260, 9)], "Follaje bosque", (("Follaje bosque", 1), ("Follaje fresco", 2), ("Musgo", 2), ("Follaje bosque", 2), ("Follaje banano", 2)), 2000, (4, 11), flores=(("Flor blanca", 24, 3.4), ("Flor de lavanda", 18, 3.6)))
    q = []
    for x, y, k in ((172, -8, 1.5), (184, -13, 1.0), (161, -14, .8), (26, 0, .9), (35, -3, .6)): q += [F([(x - 2 * k, y), (x - 1.5 * k, y + 7 * k), (x + 1.5 * k, y + 7 * k), (x + 2.2 * k, y), (x, y - .8)], "Flor crema"), F([(x - 6.4 * k, y + 6.6 * k), (x - 4.6 * k, y + 10.4 * k), (x, y + 12.4 * k), (x + 4.6 * k, y + 10.4 * k), (x + 6.4 * k, y + 6.6 * k), (x, y + 5.6 * k)], "Rojo colonial"), *[O(x + a * k, y + b * k, c * k, c * .8 * k, "Flor blanca", 3, 0, 8) for a, b, c in ((-3, 9, 1.0), (.6, 10.4, 1.2), (3.4, 8.2, .8))]]
    s.capa(q, 10, sat=None if s.e != "tinta" else .55); s.rocas(((226, -10, 30), (96, 3, 20)), 14); s.arbusto(238, -4, 1.1, "Follaje bosque", 8, 480, None, .4); s.delante("Abeto"); s.hojas_que_caen(((150, 118), (70, -16)), "Follaje lima")
def rio(s):
    s.cielo("#6FB4D6" if s.e != "tinta" else "#D9D8D0", s.zona["fondo"], "#FBE3CF" if s.e != "tinta" else "#F5EEE0"); s.nube(66, 176, 1.0); s.nube(182, 160, 1.4, d=.4)
    s.monte([(-260, 50), (-150, 60), (-40, 52), (40, 88), (96, 120), (140, 96), (190, 132), (236, 104), (260, 116)], "Azul de sombra", 226, 200, (("Bruma azul", 2), ("Lavanda", 2), ("Azul de sombra", 1))); X, Y = s.monte([(-260, 40), (-120, 44), (20, 56), (130, 50), (260, 70)], "Abeto", 206, 240, (("Follaje eucalipto", 1), ("Abeto", 2), ("Follaje lejano", 2))); s.abetos([x + s.r.uniform(-3, 3) for x in range(-30, 256, 8)], lambda x: np.interp(x, X, Y) - 8, 25, 200)
    s.monte([(-260, 32), (-60, 30), (100, 38), (260, 30)], "Prado alpino", 180, 340, (("Prado dorado", 2), ("Follaje fresco", 2), ("Follaje lejano", 3))); s._plano(150, pintura("Agua", s.e, *(("#2F9FB4", "#6FC3CC", "#BFE3E2") if s.e != "tinta" else ("#B9BDB6", "#CFD0C6", "#E4DFD0")), -6, 30), (-300, -40, 300, 29)); s.aire_ = 0
    for i, (c, m, n, d) in enumerate((("Turquesa", 1, 60, 0), ("Azul de sombra", 1, 46, .3), ("Bruma azul", 3, 70, .55), ("Nieve lila", 3, 60, .8))): par = s.trazos(148 - i, xa=3.4 if i % 2 else -3.0, d=d); y = s.np.uniform(2, 28, n); par[0].manchas(np.stack([s.np.uniform(-250, 250, n), y, s.np.uniform(5, 17, n) * (1.5 - y / 34), np.full(n, .55), np.zeros(n)], 1), c, m, 0); s.cierra(par)
    s.arbol(206, 8, 1.04, "Follaje bosque", 92, 2300, "Follaje banano", d=.2); s.suelo([(-260, 2), (-90, 0), (40, 3), (120, 6), (260, 10)], "Follaje fresco", (("Follaje bosque", 1), ("Follaje fresco", 2), ("Prado alpino", 2), ("Follaje banano", 2)), 1900, flores=(("Flor de lavanda", 21, 4.2), ("Flor blanca", 18, 3.6)))
    for i, x in enumerate((22, 28, 33, 39, 150, 156)): s.capa([T([(x, -6), (x + .4, 20), (x + 1.6, 44 + i % 3 * 5)], "Follaje bosque", 1.2, 2, 1, .6), tubo([(x + 1.5, 40 + i % 3 * 5), (x + 2.0, 53 + i % 3 * 5)], [2.6, 3.0], "Caoba"), F([(x, -4), (x - 5, 16), (x - 9, 32, 1), (x - 3, 14)], "Follaje fresco")], 24 - i, (x, -6), ra=1.5, d=i * .17)
    s.rocas(((62, -2, 26), (86, -6, 17), (232, -8, 34), (-20, -4, 14)), 12); s.delante("Follaje bosque")
def colina(s):
    g = s.e != "tinta"; s.cielo("#B98BB4" if g else "#D2C7B8", s.zona["fondo"], "#FFE08C" if g else "#F7EBD2", 24, 200); s.astro(120, 62, 13, "Flor de guayacán", "Flor de flamboyán"); s.nube(180, 168, 1.5, "Flor de cerezo"); s.nube(60, 184, .9, "Lavanda", .4); s.nube(222, 128, .8, "Flor de cerezo", .7)
    s.monte([(-260, 44), (-140, 58), (-30, 46), (60, 78), (130, 58), (200, 88), (260, 70)], "Violeta tarde", 226, 200, (("Lavanda", 2), ("Violeta noche", 2), ("Atardecer", 2))); X, Y = s.monte([(-260, 34), (-80, 40), (60, 50), (160, 42), (260, 58)], "Follaje ciruelo", 206, 240, (("Atardecer", 2), ("Violeta tarde", 1), ("Durazno", 2))); s.abetos([x + s.r.uniform(-4, 4) for x in range(-20, 250, 13)], lambda x: np.interp(x, X, Y) - 6, 22, 200, "Violeta noche")
    s.monte([(-260, 18), (-60, 22), (70, 36), (170, 44), (260, 40)], "Trigo", 176, 520, (("Prado dorado", 3), ("Trigo", 2), ("Mostaza", 2), ("Atardecer", 2))); s.casa(66, 32, 26, 20, "Crema tapia", "Teja vieja", 150); s.arbol(186, 14, 1.12, "Arce rojo", 90, 2600, "Otoño amarillo", "Corteza cálida", .3, 3.2)
    s.suelo([(-260, 2), (-90, 0), (40, 6), (150, 14), (260, 10)], "Trigo", (("Mostaza", 1), ("Trigo", 2), ("Prado dorado", 3), ("Follaje olivo", 1), ("Atardecer", 2)), 2300, (6, 15), flores=(("Flor de hibisco", 24, 4.4), ("Flor blanca", 18, 3.6), ("Flor de jacaranda", 12, 4.0))); s.rocas(((232, -8, 24),), 12); s.delante("Follaje olivo", "Flor de hibisco"); s.hojas_que_caen(((168, 112), (90, -14)), "Arce naranja")
def pueblo(s):
    s.cielo("#8CC4DC" if s.e != "tinta" else "#DAD8CE", s.zona["fondo"], "#FFF1D6" if s.e != "tinta" else "#F6EFE1"); s.nube(70, 186, .8); X, Y = s.monte([(-260, 40), (-100, 52), (30, 66), (130, 92), (260, 84)], "Follaje eucalipto", 222, 240, (("Follaje lejano", 2), ("Abeto", 2), ("Bruma azul", 2))); s.monte([(-260, 22), (-80, 26), (60, 34), (260, 32)], "Follaje lejano", 200, 200, (("Prado alpino", 2), ("Abeto", 2)))
    s.casa(212, 4, 84, 108, "Rosa palo", "Teja roja", 126, "Azul cobalto", balcon=True); s.casa(128, 4, 78, 84, "Amarillo sol", "Teja vieja", 132, "Verde puerta"); s.casa(50, 4, 66, 66, "Blanco cal", "Teja miel", 138, "Rojo colonial", flor="Flor de jacaranda"); s.casa(-12, 6, 48, 50, "Verde salvia", "Teja vieja", 150, "Caoba")
    s.abajo(s.capa, [s.caja(-280, -70, 280, 3, "Piedra rosada")], 31, linea=0); par = s.trazos(29)
    for f in range(9):
        u = f / 8; y = 1 - 36 * u ** 1.1; w = 6 + 7 * u; xs = np.arange(-250, 256, w * 2.05) + (f % 2) * w; t = s.np.choice(4, len(xs), p=(.14, .30, .40, .16)); c = ("Piedra rosada", "Gris piedra", "Crema casa", "Rosa palo")
        for k in range(4): q = t == k; par[0].manchas(np.stack([xs[q], y + s.np.normal(0, .3, q.sum()), np.full(q.sum(), w * .92), np.full(q.sum(), 1.5 + 1.5 * u), np.zeros(q.sum())], 1), c[(f + k) % 4], 1 + k % 3, f * .05, 10)
    s.abajo(s.cierra, par); s.apoya(188, 214, 0, 28); s.apoya(6, 28, -1, 28); A = 150 * (.72 if s.f < 1 else 1); q = [T([(-20, A), (110, A - 22), (256, A + 2)], "Caoba", .8, 1, 1, 1)]; C = ("Coral", "Flor de guayacán", "Turquesa", "Flor de buganvilla", "Bruma azul", "Verde menta")
    for i in range(15): u = i / 14; x = -14 + 266 * u; y = A - 22 * (1 - (2 * u - 1) ** 2); q += [F([(x - 5, y, 1), (x + 5, y, 1), (x + .4, y - 12, 1)], C[i % 6], n=2)]
    s.capa(q, 70, (120, A + 10), ya=.5, ra=.3, sat=None if s.e != "tinta" else .45)
    s.capa([F([(188, 0), (190, 13), (212, 13), (214, 0), (201, -2)], "Barro"), F([(187, 12), (187, 16), (215, 16), (215, 12)], "Teja roja", n=3)], 20); s.arbusto(201, 15, .8, "Follaje bosque", 16, 380, "Flor de hibisco"); s.capa([F([(6, -1), (8, 10), (26, 10), (28, -1), (17, -3)], "Barro"), F([(5, 9), (5, 13), (29, 13), (29, 9)], "Teja roja", n=3)], 20); s.arbusto(17, 12, .7, "Follaje bosque", 16, 320, "Flor de guayacán", .5); s.delante("Follaje bosque", "Flor de buganvilla")
def cuarto(s):
    n = ("#2F2560", "#4B3F86", "#7C71B4") if s.e != "tinta" else ("#3A4152", "#4D566A", "#737C8E"); s.interior("Violeta noche", "Caoba", "Violeta tarde" if s.e != "tinta" else "Noche azul", 30); s.ventana(74, 122, 62, 70, n, True, "Lavanda")
    q = [s.caja(128, 6, 238, 34, "Barro"), F([(226, -4, 1), (240, -4, 1), (240, 74), (234, 82), (226, 76)], "Barro"), s.caja(124, -4, 134, 40, "Barro"), *s.vetas(132, 8, 226, 20, "Barro", 3), F([(130, 32), (132, 46), (160, 51), (200, 50), (228, 48), (230, 32)], "Flor crema"), F([(196, 48), (200, 62), (224, 62), (229, 50), (222, 45), (204, 45)], "Nieve lila"), T([(202, 56), (212, 52), (224, 55)], "Nieve lila", .5, 0)]
    cs = ("Turquesa", "Flor de cerezo", "Mostaza", "Azul de sombra", "Atardecer", "Verde salvia"); q += [F([(130, 17), (131, 40), (140, 48), (168, 51), (196, 49), (200, 40), (199, 17)], "Azul de sombra")] + [s.caja(134 + i * 11, 19 + j * 9.6, 144 + i * 11, 27.6 + j * 9.6, cs[(i * 2 + j * 3) % 6]) for i in range(6) for j in range(3)]; s.capa(q, 110)
    q = [s.caja(8, -4, 40, 28, "Madera de portón"), s.caja(6, 27, 42, 31, "Madera de portón"), s.caja(12, 6, 36, 22, "Madera de portón"), O(24, 14, 1.4, 1.4, "Mostaza", 2), F([(18, 31), (21, 35), (22, 44), (26, 44), (27, 35), (30, 31)], "Mostaza"), F([(12, 44, 1), (36, 44, 1), (30, 62, 1), (18, 62, 1)], "Flor de guayacán")]; s.capa(q, 110); s.capa([O(24, 52, 46, 40, "Flor de guayacán", "rubor", 0, 30)], 104, sombra=False)
    q = [s.caja(146, 100, 236, 104, "Barro viejo"), s.caja(146, 134, 236, 138, "Barro viejo")]
    for y in (104, 138):
        x = 150
        while x < 228: w, h = s.r.uniform(4, 8), s.r.uniform(15, 24); c = s.r.choice(("Granate", "Azul de sombra", "Mostaza", "Verde mar", "Atardecer", "Crema casa", "Violeta")); q += [s.caja(x, y, x + w, y + h, c), T([(x + 1, y + h * .8), (x + w - 1, y + h * .8)], c, .8, 3, 1, 1), T([(x + 1, y + h * .2), (x + w - 1, y + h * .2)], c, .5, 0, 1, 1)]; x += w + (.4 if s.r.random() < .8 else 9)
    s.capa(q, 160); s.apoya(124, 240, -2, 165); s.apoya(8, 40, -3, 165); s.abajo(s.capa, [O(96, -20, 92, 11, "Atardecer"), O(96, -20, 78, 8.6, "Crema cálida"), O(96, -20, 60, 6, "Atardecer")], 60, linea=.2)
def cocina(s):
    f = ("#8FC7C0", "#BFE0D8", "#E4F0E0") if s.e != "tinta" else ("#D0D2C6", "#E0DED0", "#F0EADC"); s.interior("Crema casa", "Teja vieja", "Salvia pálida", 36); s.ventana(92, 128, 66, 62, f, False, "Coral")
    q = [s.caja(150, -4, 238, 56, "Gris piedra"), *[s.caja(152 + i * 14.4 + (j % 2) * 5, -2 + j * 11, 165 + i * 14.4 + (j % 2) * 5, 7.6 + j * 11, "Gris piedra") for j in range(5) for i in range(6 - j % 2)], F([(170, -2, 1), (170, 24), (182, 34), (206, 34), (218, 24), (218, -2, 1)], "Carbón"), s.caja(146, 55, 240, 61, "Madera de portón")]; s.capa(q, 128); s.capa([F([(180, 0), (178, 10), (184, 18), (186, 12), (193, 25), (199, 13), (204, 19), (209, 9), (207, 0)], "Flor de flamboyán", 2), F([(187, 0), (187, 7), (193, 15), (199, 7), (200, 0)], "Flor de guayacán", 3), tubo([(176, 1), (210, 3)], [5, 5], "Caoba")], 122, (194, 0), sya=.07, n=2)
    s.capa([F([(170, 61), (166, 72), (170, 80), (206, 80), (210, 72), (206, 61)], "Rojo colonial"), F([(168, 80), (170, 84), (206, 84), (208, 80)], "Granate"), O(188, 86, 2.6, 2.2, "Granate"), tubo([(166, 74), (160, 78), (164, 70)], [1.8, 1.8, 1.6], "Granate")], 122)
    for i in range(3): s.capa([T([(186 + i * 4, 90 + i * 12), (183 + i * 5, 97 + i * 12), (189 + i * 4, 104 + i * 12)], "Nieve lila", 2.6, 3, .1, .1)], 120, (188, 90), xa=1.8, ya=1.6, d=i * .33, sombra=False)
    q = [tubo([(142, 150), (238, 150)], [2.2, 2.2], "Caoba")]
    for x, r, c in ((156, 10, "Barro"), (180, 8, "Mostaza"), (202, 9, "Barro"), (224, 7.4, "Teja pizarra")): q += [T([(x, 149), (x, 132 + r)], "Carbón", 1.0, 1, 1, 1), O(x, 130, r, r, c), O(x, 130, r * .76, r * .76, c, 1)]
    s.capa(q, 150); q = [s.caja(0, 26, 122, 32, "Madera dorada"), *s.vetas(2, 27, 120, 31, "Madera dorada", 2), s.caja(6, -6, 13, 27, "Madera dorada"), s.caja(108, -6, 115, 27, "Madera dorada")]; s.capa(q, 100)
    s.capa([F([(28, 33), (24, 44), (54, 44), (50, 33)], "Azul de sombra"), *[O(x, y, 5, 5, c) for x, y, c in ((31, 46, "Flor de hibisco"), (40, 48, "Flor de guayacán"), (48, 46, "Follaje banano"), (36, 51, "Atardecer"), (45, 52, "Flor de hibisco"))], F([(72, 32), (69, 44), (72, 50), (82, 50), (85, 44), (82, 32)], "Turquesa"), *[T([(77, 49), (77 + a * .6, 58), (77 + a, 66 - abs(a) * .4)], "Follaje bosque", 1, 1, 1, .5) for a in (-12, -5, 1, 7, 13)]], 96); s.arbusto(77, 56, .62, "Follaje bosque", 94, 260, "Flor blanca"); s.apoya(150, 240, -3, 165); s.apoya(4, 16, -6, 165, 2.6); s.apoya(106, 118, -6, 165, 2.6); s.abajo(s.capa, [O(100, -21, 90, 10, "Verde salvia"), O(100, -21, 74, 7.6, "Crema cálida")], 60, linea=.2)
def panaderia(s):
    s.interior("Rosa palo", "Barro viejo", "Barro", 32); pan = lambda x, y, k=1.0, c="Mostaza": [F([(x - 11 * k, y), (x - 10 * k, y + 5 * k), (x, y + 8.4 * k), (x + 10 * k, y + 5 * k), (x + 11 * k, y), (x, y - 1)], c), *[T([(x + a * k, y + 6.4 * k), (x + (a + 2) * k, y + 3 * k)], "Crema cálida", 1.2 * k, 3) for a in (-6, -1, 4)]]
    bola = lambda x, y, k=1.0: [O(x, y + 5 * k, 7.6 * k, 5.6 * k, "Barro"), T([(x - 4 * k, y + 7 * k), (x + 3 * k, y + 8 * k)], "Crema cálida", 1.0 * k, 3), T([(x - 1 * k, y + 3 * k), (x + 1.4 * k, y + 9.6 * k)], "Crema cálida", 1.0 * k, 3)]; q = []
    for y in (92, 122, 152):
        q += [s.caja(20, y - 5, 166, y, "Madera de portón"), *s.vetas(22, y - 4.4, 164, y - .4, "Madera de portón", 1)]
        for i, x in enumerate(range(34, 162, 22)): q += pan(x, y) if (i + y // 30) % 3 else bola(x, y) if i % 2 else [tubo([(x - 9, y + 2), (x + 8, y + 17)], [5.4, 5.8], "Mostaza"), tubo([(x - 3, y + 2), (x + 11, y + 15)], [5.2, 5.4], "Barro")]
    s.capa(q, 168); q = [F([(176, -4, 1), (176, 96), (190, 120), (214, 128), (244, 122), (252, 90), (252, -4, 1)], "Piedra rosada")] + [F([(180 + (j % 2) * 6 + i * 13, 4 + j * 11, 1), (192 + (j % 2) * 6 + i * 13, 4 + j * 11, 1), (192 + (j % 2) * 6 + i * 13, 13 + j * 11, 1), (180 + (j % 2) * 6 + i * 13, 13 + j * 11, 1)], s.r.choice(("Piedra rosada", "Crema casa", "Rosa palo")), n=2) for j in range(9) for i in range(5)] + [F([(190, 34, 1), (190, 60), (202, 76), (222, 78), (238, 66), (242, 34, 1)], "Carbón")]; s.capa(q, 134)
    s.capa([F([(198, 35), (196, 48), (204, 58), (207, 48), (215, 68), (222, 50), (229, 58), (236, 46), (233, 35)], "Flor de flamboyán", 2), F([(206, 35), (206, 44), (215, 54), (224, 44), (225, 35)], "Flor de guayacán", 3)], 130, (216, 35), sya=.08, n=2); s.capa([O(216, 48, 60, 46, "Flor de flamboyán", "rubor", 0, 30)], 126, sombra=False)
    q = [s.caja(6, -5, 118, 40, "Barro"), *[x for i in range(4) for x in (s.caja(10 + i * 27, 1, 34 + i * 27, 33, "Barro"), *s.vetas(12 + i * 27, 3, 32 + i * 27, 31, "Barro", 4))], s.caja(0, 39, 124, 45, "Caoba")]; s.capa(q, 108); s.capa([*pan(26, 45, 1.2), *pan(50, 45, 1.1, "Barro"), F([(74, 45), (72, 56), (92, 56), (90, 45)], "Turquesa"), *[tubo([(76 + i * 4, 52), (74 + i * 5, 72 + (i % 2) * 4)], [3.4, 3.8], "Mostaza") for i in range(4)], F([(102, 45), (100, 55), (104, 61), (112, 61), (116, 55), (114, 45)], "Crema casa")], 102)
    s.apoya(6, 118, -4, 165); s.apoya(176, 252, -3, 165); s.apoya(156, 182, -11, 164); s.capa([F([(158, -10), (154, 6), (158, 16), (170, 18), (180, 15), (184, 5), (180, -10), (169, -12)], "Crema casa"), F([(157, 14), (163, 19), (176, 19), (181, 14), (169, 11)], "Flor blanca"), T([(159, 8), (168, 5), (180, 8)], "Crema casa", .5, 0)], 40)


ESCENAS2 = {"jardin": jardin, "bosque": bosque, "rio": rio, "colina": colina, "pueblo": pueblo, "cuarto": cuarto, "cocina": cocina, "panaderia": panaderia}


def encuadre2(sc): return camara(sc, ANCHO2, (0, ALTO2 / 2 - PISO2))
def enfoque2(sc, estilo, dentro=False, cerca=False): d = sc.camera.data.dof; d.use_dof = True; d.focus_distance = FOCO - sc.camera.location.y; d.aperture_fstop = (5.0 if dentro else 2.2) * (.62 if cerca else 1) * {"tinta": 4.2, "hojas": 2.1}.get(estilo, 1); d.aperture_blades = 0; sc.eevee.use_bokeh_jittered = False; sc.eevee.bokeh_max_size = 40
