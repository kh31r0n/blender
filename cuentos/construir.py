"""Construye en Blender los personajes y decorados de cuentos.json, en cuatro estilos: anime, papel, acuarela y cuaderno (EEVEE).

Cada forma es una caja redondeada con volumen de cojín: la malla es casi plana, para que el orden de las capas se respete, y guarda
la normal del volumen completo en el atributo «vol», que es la que reciben las luces.
"""
import cuentos_cuaderno as cuaderno
import bpy, json, math, os, random
from mathutils import Matrix, Vector, noise
from cuentos_movimientos import evaluar

AQUI = os.path.dirname(os.path.abspath(__file__))
D = json.load(open(os.path.join(AQUI, "cuentos.json")))
PALETA = {n: d["tonos"] for n, d in json.load(open(os.path.join(AQUI, "paleta.json"))).items()}
RUIDO = os.path.join(AQUI, "recursos/ruido.png")
ESTILOS = ("anime", "papel", "acuarela", "cuaderno")
MALLAS = {}   # las de los personajes, para compartirlas; se vacía con cada escena
FOCO = -44   # profundidad de los personajes
SOL = Vector((-.62, .62, -.62)).normalized()   # dirección en la que viaja la luz: viene de arriba a la derecha


def lin(h): return tuple((x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4) for x in (int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))) + (1.0,)
def tonos(c): return D["colores"].get(c) or PALETA[c]


# ---------- Materiales ----------
class Nodos:
    def __init__(s, t): s.t = t
    def n(s, tipo, **k):
        x = s.t.nodes.new(tipo)
        for a, b in k.items(): setattr(x, a, b)
        return x
    def con(s, a, b):
        if isinstance(a, bpy.types.NodeSocket): s.t.links.new(a, b)
        else: b.default_value = a
    def m(s, op, a, b=None, c=None, fija=False):
        q = s.n("ShaderNodeMath", operation=op, use_clamp=fija)
        for v, i in ((a, 0), (b, 1), (c, 2)):
            if v is not None: s.con(v, q.inputs[i])
        return q.outputs[0]
    def rampa(s, v, a, b, x=0.0, y=1.0):
        q = s.n("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP")
        for i, w in enumerate((v, a, b, x, y)): s.con(w, q.inputs[i])
        return q.outputs[0]
    def mez(s, f, a, b, modo="MIX"):
        q = s.n("ShaderNodeMix", data_type="RGBA", blend_type=modo); s.con(f, q.inputs[0]); s.con(a, q.inputs[6]); s.con(b, q.inputs[7]); return q.outputs[2]
    def attr(s, n, sal="Fac"): return s.n("ShaderNodeAttribute", attribute_name=n).outputs[sal]
    def ruido(s, esc, coord, canal=0):
        if "ruido" not in bpy.data.images:
            im = bpy.data.images.load(RUIDO); im.name = "ruido"; im.colorspace_settings.name = "Non-Color"
        mp = s.n("ShaderNodeVectorMath", operation="SCALE"); s.con(coord, mp.inputs[0]); s.con(esc, mp.inputs[3])
        t = s.n("ShaderNodeTexImage", image=bpy.data.images["ruido"], interpolation="Cubic"); s.con(mp.outputs[0], t.inputs[0])
        q = s.n("ShaderNodeSeparateColor"); s.con(t.outputs[0], q.inputs[0]); return q.outputs[canal]


def luz(g):
    """Cuánto sol recibe el punto, con la normal del volumen y las sombras que caen de otras capas."""
    v = g.n("ShaderNodeVectorTransform", vector_type="NORMAL", convert_from="OBJECT", convert_to="WORLD"); g.con(g.attr("vol", "Vector"), v.inputs[0])
    d = g.n("ShaderNodeBsdfDiffuse"); d.inputs[0].default_value = (1, 1, 1, 1); g.con(v.outputs[0], d.inputs["Normal"])
    q = g.n("ShaderNodeShaderToRGB"); g.con(d.outputs[0], q.inputs[0]); c = g.n("ShaderNodeSeparateColor"); g.con(q.outputs[0], c.inputs[0]); return c.outputs[0]


def oclusion(g):
    """0–1: cuánto tapan al punto las piezas vecinas que están más cerca de la cámara."""
    q = g.n("ShaderNodeAmbientOcclusion", samples=8); q.inputs["Distance"].default_value = 9; return g.rampa(q.outputs["AO"], .95, .35)
def rebote(g, vol):
    """0–1 en el borde del lado en sombra, abajo a la izquierda."""
    l = g.m("MULTIPLY", g.m("ADD", vol.outputs[0], vol.outputs[2]), -.707); return g.rampa(l, .55, .98)


def material(color, estilo, plano=None):
    """Un material por color, estilo y acabado. plano: índice de tono sin volumen, «rubor», o None."""
    nom = f"CU {estilo} {color} {plano}"
    m = bpy.data.materials.get(nom)
    if m: return m
    m = bpy.data.materials.new(nom); g = Nodos(m.node_tree); g.t.nodes.clear(); som, med, sol, cla = [lin(h) for h in tonos(color)]; m.diffuse_color = sol
    pos = g.attr("dib", "Vector"); alfa = 1.0   # «dib»: posición de reposo, así la textura viaja pegada a la forma
    fijo = isinstance(plano, int); piel = color.endswith("~")   # la piel: menos contraste y ningún reflejo frío; con ellos, las más oscuras se ven moradas o manchadas
    if fijo: som, med, sol, cla = [[som, med, sol, cla][plano]] * 4
    elif piel and sum(sol[:3]) < .4: som, med = [tuple(x + (y - x) * k for x, y in zip(t, sol)) for t, k in ((som, .52), (med, .45))]   # la más oscura, casi de un tono: su sombra tapaba la boca y parecía barba
    vol = g.n("ShaderNodeSeparateXYZ"); g.con(g.attr("vol", "Vector"), vol.inputs[0]); hueco = oclusion(g)
    if estilo == "cuaderno":
        c = cuaderno.aguada(g, pos, (som, med, sol, cla), plano, piel, luz(g), hueco, lin)
    elif estilo == "anime":
        v = luz(g); n = g.ruido(.021, pos); v2 = g.m("ADD", v, g.m("MULTIPLY", g.m("SUBTRACT", n, .5), .30))   # borde de la sombra pintado a mano
        v2 = g.m("SUBTRACT", g.m("ADD", v2, .08 if piel else 0), g.m("MULTIPLY", hueco, .13 if piel else .24))
        c = g.mez(g.rampa(v2, .08, .30), som, med); c = g.mez(g.rampa(v2, .34, .74), c, sol); c = g.mez(g.rampa(v2, .90, 1.16), c, cla)
        c = g.mez(g.rampa(g.ruido(.05, pos, 1), .35, .75, 0, .16), c, med if not fijo else sol)
        if not fijo: c = g.mez(g.m("MULTIPLY", rebote(g, vol), .16 if piel else .28), c, g.mez(.18, sol, lin("#FFB48A")) if piel else g.mez(.35, sol, lin("#9FB8FF")))   # luz del cielo que vuelve por el lado en sombra
    elif estilo == "papel":
        v = g.m("SUBTRACT", luz(g), g.m("MULTIPLY", hueco, .22 if piel else .40)); fib = g.ruido(.09, pos, 1); man = g.ruido(.012, pos)
        c = g.mez(g.rampa(v, .06, .66), som, sol); c = g.mez(g.rampa(man, .35, .75, 0, .22), c, med); c = g.mez(g.rampa(fib, .45, .80, 0, .10 if piel else .30), c, cla)
        c = g.mez(g.m("MULTIPLY", g.rampa(g.attr("borde"), .10, .0), 0 if fijo else .55), c, cla)   # canto claro del corte
    else:
        n = g.ruido(.0042, pos); n2 = g.ruido(.013, pos, 1); gr = g.ruido(.11, pos, 2)
        l = g.m("ADD", g.m("MULTIPLY", vol.outputs[0], .5), g.m("MULTIPLY", vol.outputs[2], .55)); l = g.m("ADD", l, g.m("MULTIPLY", g.m("SUBTRACT", n2, .5), .7))
        c = g.mez(g.rampa(l, .05, -.60, 0, .80), sol, med); c = g.mez(g.rampa(n, .46, .66, 0, .50), c, cla); c = g.mez(g.rampa(l, .25, .75, 0, .60), c, cla)
        s_ = g.m("ADD", g.rampa(g.m("ADD", luz(g), g.m("MULTIPLY", g.m("SUBTRACT", n2, .5), .25)), .42, .02), g.m("MULTIPLY", hueco, .9), fija=True)
        c = g.mez(g.m("MULTIPLY", s_, .62), c, g.mez(.45, med, som))   # veladura de sombra
        b = g.m("ADD", g.attr("borde"), g.m("MULTIPLY", g.m("SUBTRACT", n2, .5), .10)); c = g.mez(g.m("MULTIPLY", g.rampa(b, .085, .01), .25 if fijo else .85), c, med)   # el pigmento se acumula en el borde
        c = g.mez(g.rampa(gr, .30, .72, .03 if fijo or piel or sum(sol[:3]) < .5 else .10, 0), c, lin("#FFF8F0"))   # grano del papel; casi nada en los rasgos de la cara
    if fijo and estilo not in ("acuarela","cuaderno"): c = g.mez(g.rampa(v, .50, .05, 0, .50), c, g.mez(1, c, lin("#8E86B8"), "MULTIPLY"))   # lo pintado de un solo tono también recibe sombra
    br = g.n("ShaderNodeAttribute", attribute_name="bruma", attribute_type="OBJECT"); c = g.mez(br.outputs["Alpha"], c, br.outputs["Color"])   # lo lejano se funde con el aire
    if plano == "rubor": alfa = g.m("MULTIPLY", g.rampa(g.attr("borde"), .0, .45), .55)
    if plano == "sombra": c = tuple(x * .45 for x in lin(tonos(color)[0])[:3]) + (1,); alfa = g.m("MULTIPLY", g.rampa(g.attr("borde"), .0, .55), {"anime": .42, "papel": .34, "acuarela": .30, "cuaderno": .24}[estilo])
    em = g.n("ShaderNodeEmission"); g.con(c, em.inputs[0]); sal = g.n("ShaderNodeOutputMaterial")
    if plano in ("rubor", "sombra"):
        t = g.n("ShaderNodeBsdfTransparent"); x = g.n("ShaderNodeMixShader"); g.con(alfa, x.inputs[0]); g.con(t.outputs[0], x.inputs[1]); g.con(em.outputs[0], x.inputs[2]); g.con(x.outputs[0], sal.inputs[0]); m.surface_render_method = "BLENDED"
    else: g.con(em.outputs[0], sal.inputs[0])
    return m


# ---------- Formas ----------
def contorno(d, n=9):
    """El contorno de la caja como lo traza el navegador con border-radius, incluida la reducción cuando los radios no caben."""
    w, h, r = d["w"], d["h"], d["r"]; rx = [w * v / 100 for v in r[:4]]; ry = [h * v / 100 for v in r[4:]]
    k = min([1.0] + [L / S for L, S in ((w, rx[0] + rx[1]), (w, rx[3] + rx[2]), (h, ry[0] + ry[3]), (h, ry[1] + ry[2])) if S > L])
    rx, ry = [x * k for x in rx], [y * k for y in ry]; W, H = w / 2, h / 2; pts = []
    for i, (sx, sy, a0) in enumerate(((-1, 1, 90), (1, 1, 0), (1, -1, -90), (-1, -1, -180))):   # ai, ad, bd, bi
        cx, cy = sx * (W - rx[i]), sy * (H - ry[i])
        for j in range(n): a = math.radians(a0 + 90 * (1 - j / (n - 1)) if i else a0 + 90 * (1 - j / (n - 1))); pts.append((cx + rx[i] * math.cos(a), cy + ry[i] * math.sin(a)))
    out = []
    for p in pts:
        if not out or math.dist(p, out[-1]) > 1e-3: out.append(p)
    return out[:-1] if math.dist(out[0], out[-1]) < 1e-3 else out


class Capa:
    """Junta las formas de una capa en una malla: x derecha, z arriba, -y hacia la cámara."""
    def __init__(s, estilo): s.e = estilo; s.v = []; s.f = []; s.vol = []; s.bor = []; s.dib = []; s.mi = []; s.mats = []; s.z = 0.0
    def _mat(s, m):
        if m not in s.mats: s.mats.append(m)
        return s.mats.index(m)
    def forma(s, d, color, semilla=0, paso=None, grosor=None):
        plano = d.get("p"); mi = s._mat((color, plano)); g = math.radians(d.get("g", 0)); cg, sg = math.cos(g), math.sin(g); k = len(s.v); m = min(d["w"], d["h"])
        paso = paso if paso is not None else (.08 if plano is not None or s.e != "papel" else .34); s.z += paso
        rr = random.Random(semilla); off = Vector((rr.uniform(0, 90), rr.uniform(0, 90), rr.uniform(0, 90))); mano = {"anime": 0, "papel": .006, "acuarela": .016, "cuaderno": .011}[s.e] * m
        def pon(x, y, z, n, b):
            if mano and b < .5: q = noise.noise_vector(Vector((x, y, 0)) * (5.5 / m) + off); x += q.x * mano; y += q.y * mano
            X, Y = x * cg - y * sg + d["x"], x * sg + y * cg + d["y"]; s.v.append((X, -z, Y)); s.dib.append((X + off.x, Y + off.y, off.z))
            nx, ny, nz = n; s.vol.append(Vector((nx * cg - ny * sg, -nz, nx * sg + ny * cg)).normalized()); s.bor.append(b)
        def anillos(filas, P):
            for i in range(len(filas) - 1):
                a, b = filas[i], filas[i + 1]
                for j in range(P): q = (j + 1) % P; s.f.append((a + j, a + q, b + q, b + j)); s.mi.append(mi)
        if "a" in d:   # arco: la media luna que deja border-top o border-bottom con border-radius
            W, H, t, N = d["w"] / 2, d["h"] / 2, 1.5, 28; filas = [k, k + N + 1]
            ang = [(math.pi * j / N if d["a"] >= 0 else math.pi + math.pi * j / N) for j in range(N + 1)] if d["a"] else [2 * math.pi * j / N for j in range(N)]
            for it in (0, 1):
                for a in ang:
                    if d["a"]: e = max(0.12, math.sin(a) * d["a"]); x, y = (W - it * t * e * .8) * math.cos(a) * .96, (H - it * t * e) * math.sin(a)
                    else: x, y = (W - it * t) * math.cos(a), (H - it * t) * math.sin(a)
                    pon(x, y, s.z, (0, 0, 1), .3)
            L = len(ang)
            for j in range(L if not d["a"] else L - 1): q = (j + 1) % L; s.f.append((k + j, k + q, k + L + q, k + L + j)); s.mi.append(mi)
            return
        co = contorno(d); P = len(co); nor = []
        for j in range(P): a, b = co[j - 1], co[(j + 1) % P]; t = Vector((b[0] - a[0], b[1] - a[1])).normalized(); nor.append((t.y, -t.x))
        if sum(co[j][0] * nor[j][0] + co[j][1] * nor[j][1] for j in range(P)) < 0: nor = [(-x, -y) for x, y in nor]
        alto = {"anime": .05, "papel": 0, "acuarela": 0, "cuaderno": 0}[s.e] * min(m, 10) if plano is None else 0; R = 7; filas = []
        if s.e == "papel" and plano is None:   # canto de la cartulina
            filas.append(len(s.v)); [pon(x, y, s.z - (grosor or .28), (*n, .25), 0) for (x, y), n in zip(co, nor)]
        for i in range(R):
            a = math.pi / 2 * i / R; e, h = math.cos(a), math.sin(a); filas.append(len(s.v))
            for (x, y), n in zip(co, nor):
                N3 = (0, 0, 1) if plano is not None else (n[0] * e * .5, n[1] * e * .5, 1) if s.e == "papel" else (n[0] * e, n[1] * e, h)   # la cartulina va apenas abombada
                pon(x * e, y * e, s.z + alto * h, N3, 1 - e if i else 0)
        c = len(s.v); pon(0, 0, s.z + alto, (0, 0, 1), 1); anillos(filas, P); s.z += alto
        for j in range(P): s.f.append((filas[-1] + j, filas[-1] + (j + 1) % P, c)); s.mi.append(mi)
    def hecho(s, nombre, col):
        me = bpy.data.meshes.new(nombre); me.from_pydata(s.v, [], s.f)
        for n, t, v in (("vol", "FLOAT_VECTOR", [c for q in s.vol for c in q]), ("dib", "FLOAT_VECTOR", [c for q in s.dib for c in q])): me.attributes.new(n, t, "POINT").data.foreach_set("vector", v)
        me.attributes.new("borde", "FLOAT", "POINT").data.foreach_set("value", s.bor); me.polygons.foreach_set("material_index", s.mi); me.polygons.foreach_set("use_smooth", [True] * len(s.f))
        for c, p in s.mats: me.materials.append(material(c, s.e, p))
        o = bpy.data.objects.new(nombre, me); col.objects.link(o); return o


def sombra(estilo, an):
    """La sombra en el suelo: una mancha larga hacia el lado contrario al sol y otra oscura justo bajo los pies."""
    c = Capa(estilo)
    for x, y, w, h, g in ((-an * .2, an * .07, an * 1.6, an * .32, -4), (-an * .03, 0, an * 1.05, an * .19, 0)): c.forma({"x": x, "y": y, "w": w, "h": h, "r": [50] * 8, "c": "Añil", "p": "sombra", "g": g}, "Añil")
    return c


# ---------- Escena ----------
def escena(estilo, ancho, alto, muestras=16, transparente=True):
    MALLAS.clear(); bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.engine = "BLENDER_EEVEE"; sc.eevee.taa_render_samples = muestras
    sc.view_settings.view_transform = "Standard"; sc.render.film_transparent = transparente; sc.render.resolution_x, sc.render.resolution_y = ancho, alto; sc.render.resolution_percentage = 100
    w = bpy.data.worlds.new("Mundo"); w.node_tree.nodes["Background"].inputs[1].default_value = 0; sc.world = w
    l = bpy.data.lights.new("Sol", "SUN"); l.energy = 3.75; l.angle = {"anime": .12, "papel": .22, "acuarela": .35, "cuaderno": .38}[estilo]; s = bpy.data.objects.new("Sol", l); s.rotation_euler = SOL.to_track_quat("-Z", "Y").to_euler(); sc.collection.objects.link(s)
    return sc


def soles(sc, grupos):
    """Un sol por grupo, que solo da y quita luz dentro de él: así la sombra de un personaje no cae sobre el vecino ni se alarga por el fondo."""
    sol = sc.objects["Sol"]
    for i, c in enumerate(grupos):
        l = sol if not i else sol.copy()
        if i: l.data = sol.data.copy(); l.name = f"Sol {c.name}"; sc.collection.objects.link(l)
        l.light_linking.receiver_collection = c; l.light_linking.blocker_collection = c


def camara(sc, ancho_u, centro):
    c = bpy.data.objects.new("Cámara", bpy.data.cameras.new("Cámara")); c.data.type = "ORTHO"; c.data.ortho_scale = ancho_u; c.data.clip_end = 5000; c.location = (centro[0], -1500, centro[1]); c.rotation_euler = (math.pi / 2, 0, 0); sc.collection.objects.link(c); sc.camera = c; return c


def enfoque(sc, estilo, dentro=False):
    """Personajes nítidos y fondo suave. En ortográfica el desenfoque crece con la distancia al plano enfocado."""
    d = sc.camera.data.dof; d.use_dof = True; d.focus_distance = FOCO - sc.camera.location.y; d.aperture_fstop = {"anime": 1.9, "papel": 1.9, "acuarela": 3.6, "cuaderno": 9.5}[estilo] * (1.5 if dentro else 1); d.aperture_blades = 0; sc.eevee.use_bokeh_jittered = False; sc.eevee.bokeh_max_size = 40
