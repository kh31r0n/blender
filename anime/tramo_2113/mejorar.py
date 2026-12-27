"""Escenarios con el acabado «fondo pintado» del Templo v2, sobre una copia: Escenarios_v2.blend.

Uso: blender -b --factory-startup Escenarios.blend -P mejorar.py -- [--muestra | --todas] [--sin-guardar]
Cada decorado lleva sus colores de la Paleta pintada según la hora; las cámaras y los cortes no cambian.
"""
import sys
from math import tau, sin, cos
from random import Random
from pathlib import Path
import bpy, bmesh
from mathutils import Vector as V, Matrix

D = Path(__file__).resolve().parent
A = D.parent
sys.path[:0] = [str(A), str(A / "templo"), str(A / "valle")]
import tema_anime as T
import pinceles as K
import olivar as O
from pintura import G, t, mix, mat

S = bpy.context.scene
NOMBRES = ["Desierto solar", "Desierto lunar", "Jerusalén", "Cumbre", "Desierto al ocaso", "Carro", "Negro"]

# El aire del templo es de mañana: aquí se deja pasar y cada hora pone el suyo.
g = G("Templo · Aire de la mañana")
g.sale(Color=("C", g.entra("Pigmento", "C")))
K._g["aire"] = g.t

# Cómo tiñe cada hora: (color, cuánto) para la luz, la sombra, y la bruma (color, máximo, desde, hasta).
def dia():
    return dict(luz=None, som=None, aire=(mix(t("Bruma azul"), t("Nieve lila"), .4), .50, 18, 190))
HORAS = {
    0: dia(),
    1: dict(luz=(.11, .25, .80), som=(.07, .09, .46), aire=(mix(t("Noche azul"), t("Teja pizarra"), .35), .55, 25, 190)),
    2: dict(luz=None, som=None, aire=(mix(t("Bruma azul"), t("Durazno", "Claro"), .45), .40, 25, 160)),
    3: dict(luz=(.86, .40, .38), som=(.34, .17, .42), aire=(mix(t("Coral"), t("Violeta tarde"), .50), .42, 30, 190)),
    4: dict(luz=(.94, .55, .45), som=(.46, .27, .50), aire=(mix(t("Coral"), t("Lavanda"), .45), .40, 22, 180)),
    5: dict(luz=(.80, .50, .34), som=(.42, .25, .34), aire=(t("Barro", "Medio"), .30, 3, 14)),
}


def tenir(c, tinte):
    return c if tinte is None else (c[0] * tinte[0], c[1] * tinte[1], c[2] * tinte[2], 1.0)


def sombra_de(base, f=.5, tono="Medio"):
    return mix(mix(t(base, tono), t("Lavanda", tono), f), t("Violeta tarde"), .17)


# Polvo en suspensión por decorado: (color, cuánto a lo lejos, vetas a ras de suelo). El carro ya tiene el suyo.
POLVO = {
    0: (mix(t("Teja miel"), t("Durazno", "Claro"), .50), .68, .85),
    1: (mix(t("Teja pizarra"), t("Bruma azul"), .25), .50, .35),
    2: (mix(t("Crema casa"), t("Durazno", "Claro"), .55), .42, 0.),
    3: (mix(t("Durazno"), t("Rosa palo"), .45), .22, 0.),
    4: (mix(t("Durazno"), t("Coral"), .35), .66, .80),
}
FUERZA_POLVO = 0.5   # 0 lo quita


def polvo(g, c, k):
    """Calima: crece con la distancia, se posa abajo y corre a vetas sobre la arena."""
    if k not in POLVO:
        return c
    color, lejos, vetas = POLVO[k]
    x, y, z = g.xyz(g.n("ShaderNodeNewGeometry").outputs["Position"])
    d = K.distancia(g)
    nube = g.ruido(g.vec(g.por(x, .09), g.por(y, .16)), 1.)
    desde, hasta = (45, 230) if k == 3 else (6, 70)
    f = g.por(g.rampa(d, desde, hasta, 0, lejos), g.rampa(nube, .35, .68, .65, 1.3))
    if k in (0, 1, 4):
        f = g.por(f, g.rampa(z, .3, 9, 1.15, .45))
        hilo = g.ruido(g.vec(g.suma(g.por(x, .22), g.por(y, .06)), g.por(y, 1.1)), 1.)
        ras = g.por(g.por(g.rampa(hilo, .44, .66), g.rampa(z, .05, .8, vetas, 0)), g.rampa(d, 5, 16))
        f = g.suma(f, ras)
    return g.mezcla(g.m("MINIMUM", g.por(f, FUERZA_POLVO), .85), c, color)


# base: (sol, sombra, luz alta, sillares, ajustes). Los colores son de día; la hora los tiñe.
def recetas():
    cal, tapia = t("Crema casa"), t("Crema tapia")
    piedra = lambda b, f, tam=None, **aj: (mix(t(b), cal, .25), sombra_de(b, f), t(b, "Claro"), tam, aj)
    return {
        "arena": (mix(tapia, cal, .30), sombra_de("Crema casa", .52), t("Crema casa", "Claro"), None, dict(Pincel=1.25, Filo=0., Contacto=.5, Escala=.55)),
        "roca": (mix(t("Piedra rosada"), t("Teja miel"), .22), sombra_de("Piedra rosada", .55), t("Crema tapia", "Claro"), None, dict(Pincel=1.5, Filo=1.6, Contacto=.8, Escala=1.3)),
        "cascajo": (mix(t("Piedra rosada"), t("Piel trigueña"), .45), sombra_de("Piel trigueña", .48), t("Piedra rosada", "Claro"), None, dict(Filo=1.2, Radio=.3)),
        "huella": (mix(t("Piel trigueña"), cal, .35), sombra_de("Piel trigueña", .5), t("Crema casa"), None, dict(Filo=0.)),
        "sierra0": (mix(t("Piedra rosada"), cal, .55), sombra_de("Piedra rosada", .60), t("Crema casa", "Claro"), None, dict(Pincel=1.6, Escala=.10, Contacto=.3, Radio=3.)),
        "sierra1": (mix(t("Piedra rosada"), t("Piel trigueña"), .35), sombra_de("Piel trigueña", .60), t("Crema casa"), None, dict(Pincel=1.6, Escala=.08, Contacto=.2, Radio=3.)),
        "sierra2": (mix(t("Piedra rosada"), t("Nieve lila"), .35), sombra_de("Piedra rosada", .72), t("Crema casa"), None, dict(Pincel=1.4, Escala=.05, Contacto=0.)),
        "sierra3": (mix(t("Nieve lila"), t("Bruma azul"), .45), mix(t("Bruma azul"), t("Lavanda"), .45), t("Nieve lila"), None, dict(Pincel=1.2, Escala=.04, Contacto=0.)),
        "cal0": (mix(tapia, cal, .4), sombra_de("Crema cálida", .52), t("Crema tapia", "Claro"), (.62, .48, .012, .3), dict(Variación=.15)),
        "cal1": (mix(tapia, t("Piedra rosada"), .14), sombra_de("Crema cálida", .58), t("Crema tapia", "Claro"), (.79, .48, .012, .3), dict(Variación=.17)),
        "cal2": (mix(tapia, t("Blanco cal"), .25), sombra_de("Crema cálida", .50), t("Flor crema", "Claro"), (.62, .48, .012, .3), dict(Variación=.12)),
        "cal3": (mix(tapia, t("Piedra rosada"), .24), sombra_de("Crema cálida", .55), t("Crema tapia", "Claro"), (.79, .48, .012, .3), dict(Variación=.15)),
        "cedro": (t("Tronco rojizo"), mix(t("Tronco rojizo", "Medio"), t("Violeta tarde", "Sombra"), .38), t("Tronco rojizo", "Claro"), None, dict(Escala=2.2, Filo=1.3, Radio=.3)),
        "cipres": (mix(t("Abeto"), t("Selva hoja"), .45), mix(t("Abeto", "Medio"), t("Noche azul", "Medio"), .3), t("Follaje cocotero"), None, dict(Filo=0., Pincel=1.4, Escala=2.)),
        "oliva": (mix(t("Follaje olivo"), cal, .30), sombra_de("Follaje olivo", .35), t("Follaje olivo", "Claro"), None, dict(Filo=0., Pincel=1.8, Escala=.25, Contacto=.3)),
        "cima": (mix(t("Piedra rosada"), t("Teja miel"), .3), sombra_de("Piel trigueña", .66, "Sombra"), t("Piedra rosada", "Claro"), None, dict(Filo=1.5)),
        "campo0": (mix(t("Verde oliva"), cal, .45), sombra_de("Verde oliva", .5), t("Follaje olivo", "Claro"), None, dict(Filo=0., Escala=.12, Contacto=0.)),
        "campo1": (mix(t("Teja miel"), cal, .50), sombra_de("Teja miel", .5), t("Crema casa"), None, dict(Filo=0., Escala=.12, Contacto=0.)),
        "campo2": (mix(cal, t("Cuerda de yute"), .35), sombra_de("Cuerda de yute", .5), t("Crema casa", "Claro"), None, dict(Filo=0., Escala=.12, Contacto=0.)),
        "campo3": (mix(t("Follaje olivo"), t("Cuerda de yute"), .45), sombra_de("Follaje olivo", .45), t("Follaje olivo", "Claro"), None, dict(Filo=0., Escala=.12, Contacto=0.)),
        "rio": (mix(t("Azul cielo"), t("Bruma azul"), .4), t("Teja pizarra"), t("Nieve lila"), None, dict(Filo=0., Pincel=.6, Contacto=0.)),
        "monte0": (mix(t("Piedra rosada"), t("Lavanda"), .25), sombra_de("Piel trigueña", .7), t("Piedra rosada", "Claro"), None, dict(Escala=.08, Contacto=0., Pincel=1.5)),
        "arenisca": (mix(t("Durazno"), cal, .35), sombra_de("Teja miel", .5), t("Flor de guayacán", "Claro"), (3.4, 1.1, .05, .7), dict(Filo=1.6, Contacto=.2)),
        "nube0": (mix(t("Lavanda"), t("Violeta tarde"), .25), mix(t("Violeta tarde"), t("Violeta noche"), .3), t("Nieve lila", "Claro"), None, dict(Filo=0., Pincel=.7, Escala=.3, Contacto=0.)),
        "nube1": (mix(t("Nieve lila"), t("Flor crema", "Claro"), .4), t("Lavanda clara"), t("Flor crema", "Claro"), None, dict(Filo=0., Pincel=.7, Escala=.3, Contacto=0.)),
        "carro": (t("Tronco rojizo"), mix(t("Tronco rojizo", "Sombra"), t("Violeta noche", "Sombra"), .35), t("Tronco rojizo", "Claro"), None, dict(Escala=3., Filo=1.8, Radio=.2)),
        "camino": (mix(t("Barro"), cal, .40), sombra_de("Barro", .35), t("Crema casa"), None, dict(Filo=0., Pincel=1.4)),
        "fondo": (mix(t("Barro"), t("Naranja teja"), .4), mix(t("Barro", "Sombra"), t("Violeta tarde"), .34), t("Barro", "Claro"), None, dict(Filo=0., Pincel=1.8, Escala=.8)),
    }


R = recetas()
CACHE = {}


def material(clave, k):
    if (clave, k) in CACHE:
        return CACHE[clave, k]
    sol, som, alto, tam, aj = R[clave]
    h = HORAS[k]
    sol, alto, som = tenir(sol, h["luz"]), tenir(alto, h["luz"]), tenir(som, h["som"])
    hon = mix(tenir(mix(t("Violeta noche", "Sombra"), t("Castaño", "Medio"), .55), h["som"]), som, .25)
    m, g = mat(f"{NOMBRES[k]} · {clave}", "Crema casa")
    m.diffuse_color = sol
    kw = {}
    if tam:
        an, al, j, reg = tam
        q = g.grupo(K.trazado())
        s = g.grupo(K.sillares(), UV=q["UV"], Ancho=an, Alto=al, Junta=j, Regular=reg)
        kw = {n: s[n] for n in ("Junta", "Canto", "Umbría", "Valor", "Matiz")}
    o = g.grupo(K.manana(), Sol=sol, Sombra=som, Luz_alta=alto, Honda=hon,
                Matiz_cálido=mix((1, 1, 1, 1), t("Durazno", "Claro"), .55), Matiz_frío=mix((1, 1, 1, 1), t("Lavanda clara", "Claro"), .7), **kw, **aj)
    color, tope, desde, hasta = h["aire"]
    d = K.distancia(g)
    c = g.mezcla(g.rampa(d, desde, hasta, 0, tope), o["Color"], color)
    T._sale(g, polvo(g, c, k))
    CACHE[clave, k] = m
    return m


def clave_de(nombre, color):
    n = nombre.split(".")[0]
    directos = {"Caliza pulverizada": "arena", "Caliza estriada": "cascajo", "Pisada": "huella", "Ocre": "cascajo", "Cedro": "cedro",
                "Ciprés": "cipres", "Oliva": "oliva", "Cima": "cima", "Bruma": "monte0", "Arenisca": "arenisca", "Camino": "camino"}
    if n in directos:
        return directos[n]
    hexa = "".join("%02x" % round(max(x, 0) ** (1 / 2.2) * 255) for x in color[:3])
    if n == "Estrato 0" or n.startswith("Estrato "):
        return "sierra" + n[-1]
    if n == "Sillar":
        return "cal%d" % ["efd6ac", "e4bc93", "ffe0b4", "dec5a7"].index(hexa)
    if n == "Campiña":
        return "campo%d" % (["a95d60", "b9715d", "ad715b", "957054", "8d5773"].index(hexa) % 4)
    if n == "Nube":
        return "nube1" if hexa == "e8969a" else "nube0"
    if n == "Carro":
        return "carro"
    return None


# ---------- cielos ----------
CIELOS = {
    # (altura, color) de abajo arriba; nubes: (sombra, luz, cuánto cubren)
    0: ([(-.02, mix(t("Bruma azul"), t("Nieve lila"), .5)), (.07, t("Azul cielo")), (.17, mix(t("Cielo alpino"), t("Azul cielo"), .25)), (.45, mix(t("Azul cobalto", "Medio"), t("Cielo alpino", "Medio"), .35))],
        (mix(t("Bruma azul"), t("Lavanda clara"), .4), t("Flor crema", "Claro"), 1.)),
    1: ([(-.02, t("Teja pizarra")), (.08, mix(t("Noche azul"), t("Teja pizarra"), .45)), (.22, t("Noche azul", "Medio")), (.5, t("Noche azul", "Sombra"))],
        (mix(t("Noche azul"), t("Violeta noche"), .3), mix(t("Teja pizarra"), t("Azul cobalto"), .35), .55)),
    2: ([(-.02, mix(t("Durazno", "Claro"), t("Nieve lila"), .35)), (.08, mix(t("Azul cielo"), t("Durazno", "Claro"), .28)), (.19, t("Azul cielo")), (.45, t("Cielo alpino", "Medio"))],
        (mix(t("Lavanda clara"), t("Durazno"), .35), t("Flor crema", "Claro"), .9)),
    3: ([(-.02, mix(t("Coral"), t("Violeta tarde"), .25)), (.035, t("Durazno")), (.08, t("Coral")), (.14, mix(t("Coral"), t("Violeta tarde"), .55)), (.30, t("Violeta tarde", "Medio")), (.55, t("Violeta noche"))],
        (mix(t("Violeta tarde"), t("Lavanda", "Medio"), .4), mix(t("Durazno"), t("Flor de guayacán", "Claro"), .3), .85)),
    4: ([(-.02, t("Durazno")), (.07, mix(t("Coral"), t("Rosa palo"), .4)), (.18, mix(t("Lavanda"), t("Violeta tarde"), .45)), (.45, t("Violeta tarde", "Sombra"))],
        (mix(t("Violeta tarde"), t("Rosa palo", "Medio"), .5), mix(t("Durazno", "Claro"), t("Coral"), .25), .9)),
}


def cielo(k):
    colores, (nsom, nluz, cubre) = CIELOS[k]
    m, g = mat(f"{NOMBRES[k]} · cielo pintado", "Azul cielo")
    x, y, h = g.xyz(g.vm("SCALE", g.n("ShaderNodeNewGeometry").outputs["Incoming"], esc=-1))
    a = g.m("ARCTAN2", x, y)
    el = g.m("ARCSINE", g.m("MINIMUM", g.m("MAXIMUM", h, -1), 1))
    u = g.m("PINGPONG", g.suma(.50, g.por(a, .80)), 1)
    v = g.suma(.12, g.por(el, 2.3))
    lam = g.tex("cielo.jpg", g.vec(u, g.m("MINIMUM", g.m("MAXIMUM", v, .004), .985)), ext="EXTEND")[0]
    r = g.rgb(lam)[0]
    c = colores[0][1]
    ant = colores[0][0]
    for alt, col in colores[1:]:
        c = g.mezcla(g.rampa(el, ant, alt), c, col)
        ant = alt
    nube = g.mezcla(g.rampa(r, .22, .70), nsom, nluz)
    f = g.por(g.rampa(r, .075, .24), g.rampa(el, .005, .05))
    f = g.por(g.por(f, g.rampa(v, .92, .72)), cubre)
    c = g.mezcla(f, c, nube)
    if k in POLVO:
        color, lejos, _ = POLVO[k]
        nubarron = g.ruido(g.vec(g.por(a, 3.), g.por(el, 14.)), 1.)
        velo = g.por(g.rampa(el, .0, .20, 1, 0), g.rampa(nubarron, .32, .70, .65, 1.25))
        c = g.mezcla(g.m("MINIMUM", g.por(velo, min(.9, lejos * 1.3) * FUERZA_POLVO), .9), c, color)
    T._sale(g, c)
    return m


# ---------- geometría ----------
def pertenece(o):
    return int(round((o.matrix_world.translation.x) / 800))


def lineas(o, k, grosor):
    base = K.linea_tinta()
    n = f"Línea {NOMBRES[k]}"
    m = bpy.data.materials.get(n)
    if not m:
        m = base.copy()
        m.name = n
        h = HORAS[k]
        gg = G(arbol=m.node_tree)
        c = gg.mezcla(0., tenir(mix(t("Castaño", "Sombra"), t("Violeta noche", "Medio"), .38), h["som"]), (0, 0, 0, 1))
        T._sale(gg, polvo(gg, c, k))
    me = o.data
    if m.name not in [x.name for x in me.materials if x]:
        me.materials.append(m)
    q = o.modifiers.new("Línea", "SOLIDIFY")
    q.thickness, q.offset, q.use_flip_normals, q.use_rim = grosor, 1, True, False
    q.material_offset = q.material_offset_rim = list(me.materials).index(m)


def nubes(o, k, matl, semilla):
    """Mar de nubes: cúmulos redondos fundidos, en vez de rocas infladas."""
    r = Random(semilla)
    bm = bmesh.new()
    capa = semilla % 3
    for i in range(90):
        x = r.uniform(-66, 66)
        y = 31 + sin(x * .12) * 5 + r.uniform(-5, 5) - 3 * capa
        z = -10.5 - capa * .25
        g = r.uniform(1.5, 2.9)
        for dx, dy, dz, s in [(0, 0, 0, 1), (-.9, -.2, -.25, .68), (.95, .1, -.2, .72), (.25, -.3, .55, .62)]:
            bmesh.ops.create_icosphere(bm, subdivisions=3, radius=g * s,
                                       matrix=Matrix.Translation((x + dx * g, y + dy * g, z + dz * g * .8)) @ Matrix.Diagonal((1.25, 1, .72, 1)))
    me = bpy.data.meshes.new("Cúmulos pintados")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(matl)
    me.shade_smooth()
    o.modifiers.clear()
    o.data = me
    q = o.modifiers.new("Fundir", "REMESH")
    q.mode, q.voxel_size, q.use_smooth_shade = "VOXEL", .28, True


def flora(k, col):
    """Lentiscos y esparto del Valle, repartidos lejos de la zona de acción."""
    h = HORAS[k]
    def plano_hoja(nombre, oscuro, claro):
        m, g = mat(f"{NOMBRES[k]} · {nombre}", "Follaje olivo")
        d = g.n("ShaderNodeBsdfDiffuse")
        d.inputs[0].default_value = (1, 1, 1, 1)
        s = g.n("ShaderNodeShaderToRGB")
        g.con(d.outputs[0], s.inputs[0])
        v = g.suma(g.por(g.rgb(s.outputs[0])[0], .42), g.n("ShaderNodeAttribute", attribute_name="tono").outputs["Fac"])
        sombra, luz = tenir(oscuro, h["som"]), tenir(claro, h["luz"])
        c = g.mezcla(g.rampa(v, .30, .40), sombra, mix(sombra, luz, .55))
        c = g.mezcla(g.rampa(v, .62, .72), c, luz)
        color, tope, desde, hasta = h["aire"]
        T._sale(g, polvo(g, g.mezcla(g.rampa(K.distancia(g), desde, hasta, 0, tope), c, color), k))
        return m
    mt = {"tronco": material("cedro", k),
          "Mata": plano_hoja("lentisco", mix(t("Abeto"), t("Violeta tarde"), .22), t("Follaje olivo")),
          "Esparto": plano_hoja("esparto", mix(t("Cuerda de yute", "Medio"), t("Violeta tarde"), .2), mix(t("Cuerda de yute"), t("Crema casa"), .35))}
    matas = [O.lentisco(mt, s, 1) for s in (27, 28, 29)]
    pajas = [O.mata(mt, s, True) for s in (10, 11, 12, 13)]
    r = Random(907)
    origen = V((800 * k, 0, 0))
    def libre(x, y):
        return not (abs(x) < 3.4 and y < 3.2) and not (abs(x) < 2.2 and y < 6)
    n = 0
    while n < 46:
        x, y = r.uniform(-13, 13), r.uniform(-1, 13)
        if not libre(x, y) or (y < 2 and abs(x) < 6):
            continue
        O.plantar(col, r.choice(matas), "Lentisco", origen.x + x, y, r.uniform(.30, .72), r.random() * tau, z=0)
        n += 1
    n = 0
    while n < 260:
        x, y = r.uniform(-10, 10), r.uniform(-4, 11)
        if not libre(x, y):
            continue
        o = bpy.data.objects.new("Manojo", r.choice(pajas))
        col.objects.link(o)
        o.location = origen + V((x, y, .02))
        o.rotation_euler.z = r.random() * tau
        o.scale = (r.uniform(.16, .36),) * 3
        n += 1


def aplicar():
    cielos = {k: cielo(k) for k in CIELOS}
    casas = set()
    objetos = [o for o in S.objects if o.type == "MESH"]
    nuevos = {}
    for o in objetos:
        k = pertenece(o)
        base = o.name.split(".")[0]
        if base == "Celaje":
            o.data.materials[0] = cielos[k]
            continue
        if k > 5:
            continue
        if base == "Barrio":
            casas.add(o.data.name)
        clave = o.data.name, k
        if clave in nuevos:
            continue
        nuevos[clave] = True
        me = o.data
        for i, m in enumerate(me.materials):
            c = clave_de(m.name, m.diffuse_color) if m else None
            if c:
                me.materials[i] = material(c, k)
    for o in objetos:
        k = pertenece(o)
        base = o.name.split(".")[0]
        if base in ("Celaje", "Pausa") or k > 5:
            continue
        if base == "Mar de nubes":
            capa = int(o.name.split(".")[1]) if "." in o.name else 0
            nubes(o, k, material("nube1" if capa == 2 else "nube0", k), capa)
            continue
        if base == "Roca de abrigo":
            for q in list(o.modifiers):
                if q.type == "BEVEL":
                    o.modifiers.remove(q)
            dg = bpy.context.evaluated_depsgraph_get()
            me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
            o.modifiers.clear()
            o.data = me
            d = o.modifiers.new("Facetas", "DECIMATE")
            d.ratio = .045
            dg = bpy.context.evaluated_depsgraph_get()
            me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
            o.modifiers.clear()
            o.data = me
            me.shade_flat()
            o.data.materials[0] = material("roca", k)
            lineas(o, k, .009)
            continue
        if base == "Impresión":
            continue
        # Aristas vivas pintadas en lugar de biseles.
        for q in list(o.modifiers):
            if q.type == "BEVEL":
                o.modifiers.remove(q)
        if base in ("Cascajo y lajas", "Enlosado", "Aparejo", "Pretil", "Torre", "Poste", "Dintel", "Tornapunta", "Alero", "Tablón", "Aro", "Radios", "Eje", "Pirámide", "Cresta", "Piedra suelta"):
            if not o.data.attributes.get("filo"):
                K.aristas(o.data)
        grosor = {"Poste": .010, "Dintel": .010, "Tornapunta": .008, "Alero": .012, "Pretil": .006, "Aro": .006, "Radios": .005, "Eje": .007,
                  "Tablón": .007, "Cresta": .005, "Piedra suelta": .001, "Pirámide": .10, "Cascajo y lajas": .004}.get(base)
        if grosor and o.data.users == 1:
            lineas(o, k, grosor)
        elif grosor:
            o.data = o.data.copy()
            lineas(o, k, grosor)
    for k in (0, 1, 4):
        col = bpy.data.collections.new(f"Flora · {NOMBRES[k]}")
        S.collection.children.link(col)
        flora(k, col)
    # El color sale de los materiales: el mundo no alumbra y el sol es blanco, como en el templo.
    if not bpy.data.images["cielo.jpg"].packed_file:
        bpy.data.images["cielo.jpg"].pack()
    w = S.world = bpy.data.worlds.new("Sin relleno")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0, 0, 0, 1)
    sol = next(o for o in S.objects if o.type == "LIGHT").data
    sol.color, sol.energy, sol.angle = (1, 1, 1), T.SOL, .02
    S.view_settings.view_transform = "Standard"
    S.eevee.taa_render_samples = 32
    esparto = [o for o in S.objects if o.name.split(".")[0] == "Esparto"]
    for o in esparto:
        bpy.data.objects.remove(o)


def render(frames, carpeta):
    carpeta.mkdir(exist_ok=True)
    for f in frames:
        S.frame_set(f)
        S.render.filepath = str(carpeta / f"{f:04}.png")
        bpy.ops.render.render(write_still=True)


args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
aplicar()
if "--sin-guardar" not in args:
    S.render.filepath = "//salida/"
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(D / "Escenarios_v2.blend"), compress=True)
if "--muestra" in args:
    render([48, 241, 1324, 2331], D / "previas_v2")
if "--todas" in args:
    render(sorted(int(p.stem) for p in (D / "previas").glob("*.png")), D / "previas_v2")
