"""Jesús agachado a la orilla del lago al atardecer: la composición de la referencia, en el tema anime.

    blender -b Jesus_anime.blend -P escena_lago.py -- --salida jesus_lago.png [--blend Jesus_lago.blend] [--ancho 1410] [--muestras 64] [--sin cielo,agua,rocas]

La cámara sale de los píxeles de la referencia (470 × 776): horizonte en 388, pies a 3,2 m y ojo a 0,56 m. Todos los colores son de la Paleta pintada.
"""
import math, os, random, sys
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [AQUI] if AQUI not in sys.path else []
import tema_anime as T
import comun
comun.camara(470, 776, 1965, 235, 388, .56)
from comun import Malla, P, bpy, bmesh, Matrix, Vector
from nodos import G, lin
import jesus as J, gama

A = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def arg(k, d=None): return A[A.index("--" + k) + 1] if "--" + k in A else d
R = math.radians; F = comun.F; PIES = 3.2; AGUA = -.17
t = lambda n, c="Sol", o=1.0: T.tono(n, c, o)


def objeto(nombre, v, f, mat, uv=None):
    me = bpy.data.meshes.new(nombre); me.from_pydata([tuple(q) for q in v], [], f)
    if uv: u = me.uv_layers.new(name="UV"); [setattr(u.data[li], "uv", uv[me.loops[li].vertex_index]) for li in range(len(me.loops))]
    o = bpy.data.objects.new(nombre, me); bpy.context.scene.collection.objects.link(o); me.materials.append(mat); o.visible_shadow = False; return o


# ---- cielo ------------------------------------------------------------------------------------------------------
def cielo():
    """Degradado de tarde y cúmulos pintados: la forma sale de cielo.jpg y el color, de la paleta."""
    W, H, D, m = comun.AN, comun.AL, 300, 80; e = [P(x, y, D) for x, y in ((-m, H * .62), (W + m, H * .62), (W + m, -m), (-m, -m))]; uv = [(-m / W, .62), (1 + m / W, .62), (1 + m / W, -m / H), (-m / W, -m / H)]
    mt = bpy.data.materials.new("Cielo de tarde"); g = G(arbol=mt.node_tree); x, y, _ = g.xyz(g.n("ShaderNodeUVMap").outputs[0]); c = t("Cielo de mañana")
    for a, b, col in ((.00, .16, t("Bruma azul")), (.14, .30, t("Lavanda clara")), (.27, .39, t("Rosa palo")), (.37, .50, t("Luz de vela"))): c = g.mezcla(g.rampa(y, a, b), c, col)
    # cúmulos: (x, y, ancho, alto en px; recorte u0, u1, v0, v1; giro; fuerza; dónde empieza a fundirse arriba)
    for cx, cy, an, al, u0, u1, v0, v1, gi, fu, te in ((372, 40, 330, 60, .55, .70, .60, .82, .06, .7, .80), (70, 118, 250, 150, .115, .42, .27, .76, .0, .95, .97), (408, 168, 250, 150, .74, .96, .24, .62, .0, .97, .97), (170, 268, 480, 70, .12, .46, .05, .26, .0, .75, .55), (420, 296, 300, 60, .50, .72, .08, .26, .0, .8, .55), (232, 205, 150, 26, .38, .47, .40, .47, .0, .6, .7)):
        p = g.gira(g.vec(g.por(g.resta(x, cx / W), W / H), g.resta(cy / H, y)), gi); a, b, _ = g.xyz(p); a = g.suma(g.m("DIVIDE", a, an / H), .5); b = g.suma(g.m("DIVIDE", b, al / H), .5)
        q = g.rgb(g.tex("cielo.jpg", g.vec(g.suma(u0, g.por(a, u1 - u0)), g.suma(v0, g.por(b, v1 - v0))), ext="EXTEND")[0]); r = q[0]; w = g.por(g.por(g.rampa(a, 0, .22), g.rampa(a, 1, .78)), g.por(g.rampa(b, 0, .30), g.rampa(b, 1, te)))
        n = g.mezcla(g.rampa(r, .22, .62), t("Lavanda"), t("Rosa palo")); n = g.mezcla(g.rampa(r, .62, .82), n, t("Luz de vela")); n = g.mezcla(g.rampa(r, .84, .98), n, t("Crema cálida")); c = g.mezcla(g.por(g.por(g.rampa(r, .06, .26), w), fu), c, n)
    T._sale(g, c); return objeto("Cielo", e, [(0, 1, 2, 3)], mt, uv)


def montes():
    """Cerros de la otra orilla: tres siluetas, de la bruma al violeta, con luz de tarde en las laderas que miran al sol."""
    rr = random.Random(7); hz = comun.HOR
    for k, (D, base, picos, a, b, lu) in enumerate(((240, 62, ((-40, 52), (60, 70), (150, 58), (230, 40), (330, 60), (430, 96), (520, 84)), t("Lavanda"), t("Lavanda clara"), t("Rosa palo")), (190, 40, ((-40, 88), (30, 82), (90, 60), (170, 34), (250, 26), (330, 42), (400, 66), (470, 86), (530, 92)), t("Violeta tarde"), t("Lavanda"), t("Lavanda clara")), (150, 14, ((-40, 40), (40, 34), (110, 20), (200, 10), (300, 12), (380, 26), (450, 44), (530, 52)), t("Violeta tarde", "Medio"), t("Violeta tarde"), t("Lavanda")))):
        n = 150; v, f, uv = [], [], []
        for i in range(n + 1):
            x = -50 + 570 * i / n; j = max(q for q in range(len(picos) - 1) if picos[q][0] <= x or q == 0); (x0, h0), (x1, h1) = picos[j], picos[j + 1]; s = max(0, min(1, (x - x0) / (x1 - x0))); s = s * s * (3 - 2 * s); h = h0 + (h1 - h0) * s + 3.2 * math.sin(x * .11 + k * 2) + 1.6 * math.sin(x * .29 + k) + rr.uniform(-.5, .5) * (1 + k * .5)
            if k: h += (2.6 if k == 2 else 1.8) * max(0, math.sin(x * .83 + k) * math.sin(x * .37 + 1.3 * k)) ** 2 * 2.2   # arbolado
            v += [P(x, hz + 9, D), P(x, hz - h, D)]; uv += [(x / 470, 0), (x / 470, h / 100)]
            if i: q = 2 * i; f.append((q - 2, q, q + 1, q - 1))
        m = bpy.data.materials.new(f"Monte {k + 1}"); g = G(arbol=m.node_tree); x, y, _ = g.xyz(g.n("ShaderNodeUVMap").outputs[0]); r1 = g.ruido(g.vec(g.suma(g.por(x, 9), g.por(y, 5)), g.por(y, 7), 0), 1.3); r2 = g.ruido(g.vec(g.suma(g.por(x, 60), g.por(y, 34)), g.por(y, 30), 0), 1.0)
        c = g.mezcla(g.rampa(y, .55, .0), a, b); c = g.mezcla(g.por(g.rampa(g.suma(r1, g.por(g.resta(r2, .5), .16)), .48, .60), (.60, .42, .30)[k]), c, lu); T._sale(g, c); objeto(f"Monte {k + 1}", v, f, m, uv)


def agua():
    """Lago en calma: franjas de cielo y brillos horizontales que se cierran hacia el horizonte. «Fase» lo mueve."""
    m = bpy.data.materials.new("Lago de tarde"); g = G(arbol=m.node_tree); x, y, _ = g.xyz(g.n("ShaderNodeNewGeometry").outputs["Position"]); fa = g.n("ShaderNodeValue", name="Fase", label="Fase (0,15 por segundo)"); fa.outputs[0].default_value = 0; fa = fa.outputs[0]
    prof = g.m("DIVIDE", 1, g.m("MAXIMUM", y, 1.0)); s = g.por(g.m("LOGARITHM", g.m("MAXIMUM", y, 1.0), 2.718), 1.0)   # en logaritmo de la distancia, las ondas miden parecido en pantalla
    px = g.por(x, prof); r = lambda ax, ay, e, d: g.ruido(g.vec(g.suma(g.por(px, ax), g.por(fa, d)), g.suma(g.por(s, ay), g.por(fa, .3)), 0), e)
    a, b, c_ = r(11, 26, 1.0, .5), r(30, 80, 1.0, -.7), r(6, 9, 1.0, .2); on = g.suma(g.por(a, .66), g.por(b, .34)); le = g.rampa(y, 5, 40)
    base = g.mezcla(le, t("Bruma azul", "Medio"), t("Lavanda")); c = g.mezcla(g.rampa(g.suma(c_, g.por(g.resta(on, .5), .5)), .40, .60), base, g.mezcla(le, t("Lavanda"), t("Rosa palo"))); c = g.mezcla(g.por(g.rampa(on, .455, .425), .80), c, g.mezcla(le, t("Azul de sombra"), t("Violeta tarde")))
    c = g.mezcla(g.por(g.rampa(on, .565, .590), .80), c, g.mezcla(le, t("Rosa palo"), t("Luz de vela")))
    c = g.mezcla(g.rampa(on, .625, .645), c, t("Crema cálida")); c = g.mezcla(g.por(g.rampa(y, 60, 110), .75), c, t("Lavanda")); c = g.mezcla(g.rampa(y, 150, 165), c, t("Lavanda clara")); T._sale(g, c); return objeto("Lago", [(-120, 3.0, AGUA), (120, 3.0, AGUA), (200, 290, AGUA), (-200, 290, AGUA)], [(0, 1, 2, 3)], m)


# ---- orilla de losas --------------------------------------------------------------------------------------------
def recorta(pol, a, n):
    """Parte de un polígono convexo al lado de la recta por a con normal n (se queda con (p - a)·n <= 0)."""
    out = []
    for p, q in zip(pol, pol[1:] + pol[:1]):
        dp, dq = (p - a).dot(n), (q - a).dot(n)
        if dp <= 0: out.append(p)
        if dp * dq < 0: out.append(p + (q - p) * (dp / (dp - dq)))
    return out


def rocas():
    """Losas de roca con grietas: celdas de Voronoi con el canto roto y biselado, cada una con su tono y su altura."""
    rr = random.Random(12); V2 = lambda x, y: Vector((x, y)); pts = [V2(-2.4 + .50 * i + rr.uniform(-.22, .22) + .25 * (j % 2), 1.50 + .33 * j + rr.uniform(-.14, .14)) for j in range(10) for i in range(10)]; roca = [T.figura(n, c, Escala=7.0, Mancha=.32, Pincel=.40, Umbral=.24, Contacto=.8, Radio=.12, Fuerza_del_brillo=.5, Rebote=.14, Suavidad=.06) for n, c in (("Roca rosada", "Piedra rosada"), ("Roca dorada", "Madera dorada"), ("Roca cálida", "Melocotón"))]
    hond = T.figura("Fondo de grieta", "Madera de portón", Luz_extra=-1.0, Contacto=.9); objeto("Fondo de las losas", [(-4, 1.0, -.075), (4, 1.0, -.075), (4, 4.2, -.075), (-4, 4.2, -.075)], [(0, 1, 2, 3)], hond)
    orilla = lambda x: 4.42 + .10 * math.sin(x * 1.9 + .6) + .05 * math.sin(x * 5.1); bm = bmesh.new(); tono = bm.verts.layers.float.new("tono")
    for i, c in enumerate(pts):
        pol = [c + V2(a, b) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        for q in pts:
            if q is not c and (q - c).length < 2: pol = recorta(pol, (c + q) / 2, (q - c).normalized())
        o = V2(c.x, orilla(c.x)); pol = recorta(pol, o, V2(.10 * math.cos(c.x * 1.9), 1).normalized())
        if len(pol) < 3: continue
        g = .009 + .006 * rr.random(); cen = sum(pol, V2(0, 0)) / len(pol); borde = []
        if (max((p - cen).length for p in pol)) < .10: continue
        for p, q in zip(pol, pol[1:] + pol[:1]):
            L = (q - p).length; n = max(1, int(L / .055)); no = V2(q.y - p.y, p.x - q.x).normalized()
            for k in range(n): w = p.lerp(q, k / n); borde.append(w - no * (g + (rr.uniform(-.006, .009) if k else .012)))
        cerca = max(0, 1 - ((cen - V2(-.02, PIES + .02)).length / 1.0)); z = -.013 + rr.uniform(-.016, .012) * (1 - min(1, cerca * 2)); inc = V2(rr.uniform(-.02, .02), rr.uniform(-.02, .02)) * (1 - min(1, cerca * 2)); tt = rr.random(); mi = rr.choice((0, 0, 1, 2, 1))
        alto = lambda p: z + (p - cen).dot(inc); ar = []
        for baja, mete in ((.13, -.012), (.022, 0.0), (.006, .005), (0, .018)): ar.append([bm.verts.new((*(p - (p - cen).normalized() * mete), alto(p) - baja)) for p in borde])
        for a, b in zip(ar, ar[1:]):
            for k in range(len(a)): f = bm.faces.new((a[k], a[(k + 1) % len(a)], b[(k + 1) % len(b)], b[k])); f.material_index = mi; f.smooth = True
        f = bm.faces.new(ar[-1]); f.material_index = mi; f.smooth = True
        for a in ar:
            for q in a: q[tono] = tt
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4]); me = bpy.data.meshes.new("Losas de la orilla"); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(me.name, me); bpy.context.scene.collection.objects.link(o); [me.materials.append(m) for m in roca]; T.linea(o, "Tronco rojizo", .0022, .8)
    # cantos en el borde del agua
    bm = bmesh.new()
    for x in [-1.9 + .23 * i for i in range(18)]:
        if rr.random() < .30: continue
        x += rr.uniform(-.08, .08); r = rr.uniform(.05, .13); M = Matrix.Translation((x, orilla(x) + rr.uniform(.05, .22), AGUA + r * .25)) @ Matrix.Rotation(rr.uniform(0, 6), 4, "Z") @ Matrix.Diagonal((r * rr.uniform(1.0, 1.7), r * rr.uniform(.8, 1.2), r * rr.uniform(.5, .8), 1)); k = bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1, matrix=M); mi = rr.choice((0, 1))
        for v in k["verts"]: d = (v.co - M.translation); v.co += d * (.10 * math.sin(d.x * 40 + x * 9) * math.cos(d.y * 34) + .07 * math.sin(d.z * 60 + x))
        for f in {f for v in k["verts"] for f in v.link_faces}: f.material_index = mi; f.smooth = True
    me = bpy.data.meshes.new("Cantos"); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new("Cantos", me); bpy.context.scene.collection.objects.link(o); [me.materials.append(m) for m in roca]; T.linea(o, "Tronco rojizo", .0022, .8)


def hierbas():
    rr = random.Random(21); m = Malla("Hierba de las grietas")
    for x, y, k, col in ((-.72, 3.30, 1.0, "Prado dorado"), (-.66, 3.36, .7, "Follaje olivo"), (.74, 3.62, 1.0, "Follaje olivo"), (.67, 3.55, .7, "Prado dorado"), (-.50, 4.30, .8, "Follaje olivo"), (.42, 4.36, .8, "Prado dorado"), (.55, 2.62, .8, "Prado dorado"), (-.42, 2.55, .6, "Follaje olivo")):
        for _ in range(int(15 * k)): a = rr.uniform(0, 6.28); d = Vector((math.cos(a) * .55, math.sin(a) * .55, 1)); m.hoja(Vector((x + rr.gauss(0, .022), y + rr.gauss(0, .016), -.03)), d, (-d.y, d.x, .3), rr.uniform(.07, .16) * k, .009, col, "cinta", rr.uniform(.4, 1.1), .3, rr.random(), 6, 1)
    return m.hecho()


def main():
    sc = bpy.context.scene; sin = (arg("sin") or "").split(","); r = bpy.data.objects["Esqueleto de Jesús"]; [bpy.data.objects.remove(o) for o in list(bpy.data.objects) if o.type in ("LIGHT", "CAMERA")]
    J.poner(r, "Agachado", sonrisa=.95, cejas_compasion=.35, mirada_x=-.45, mirada_y=-.22); r.location = (-.02, PIES + .30, 0); r.rotation_euler.z = R(float(arg("giro", "0")))
    for n, f in (("cielo", cielo), ("montes", montes), ("agua", agua), ("rocas", rocas), ("hierbas", hierbas)):
        if n not in sin: f()
    T.sol((-.78, -.46, .44), blando=1.2); an = int(arg("ancho", "1410")); T.render(sc, an, round(an * 776 / 470), int(arg("muestras", "64")))
    c = bpy.data.objects.new("Cámara", bpy.data.cameras.new("Cámara")); d = c.data; d.sensor_fit = "HORIZONTAL"; d.sensor_width = 36; d.lens = 36 * F / comun.AN; d.shift_y = (comun.HOR - comun.CY) / comun.AN; d.clip_end = 1000; c.location = (0, 0, comun.ALTO); c.rotation_euler = (R(90), 0, 0); sc.collection.objects.link(c); sc.camera = c
    if arg("salida"): sc.render.filepath = os.path.abspath(arg("salida")); bpy.ops.render.render(write_still=True)
    if arg("blend"): bpy.ops.file.pack_all(); bpy.context.preferences.filepaths.save_version = 0; bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(arg("blend")), compress=True)


if __name__ == "__main__": main()
