"""Higuera del valle (como la de 4:01-4:05 del video de referencia) en un archivo nuevo, con dos planos.

    blender -b --factory-startup --python-exit-code 1 -P higuera.py -- --blend Valle_con_higuera.blend

Lee Valle_del_olivo.blend sin cambiarlo. Plano 06: bajo la copa, como en el video. Plano 07: el árbol entero.
"""
import sys, argparse
from math import cos, sin, tau, pi
from random import Random
from pathlib import Path
import bpy
from mathutils import Vector as V
AQUI = Path(__file__).resolve().parent
sys.path[:0] = [str(AQUI), str(AQUI.parent)]
import tema_anime as T
import pintura as P
import relieve as R
import olivar as O

Z = V((0, 0, 1))
SITIO = (2.9, 10.2)     # x, y junto al camino, a la derecha
# Contorno de una hoja de higuera (largo 1, a lo largo de x): cinco lóbulos.
MEDIO = [(.01, .03), (.07, .21), (.09, .36), (.17, .45), (.29, .45), (.37, .34), (.43, .23), (.50, .29), (.57, .40), (.67, .43), (.75, .37), (.75, .25),
         (.70, .16), (.76, .14), (.87, .15), (.96, .09), (1.0, .0)]
CONTORNO = MEDIO + [(x, -y) for x, y in MEDIO[-2::-1]]


def hoja(m, r, p, eje, normal, largo, tono):
    a = normal.cross(eje).normalized()
    n = eje.cross(a).normalized()
    centro = m.punto(p + eje * largo * .42, tono + .05)
    ids = []
    for x, y in CONTORNO:
        # pliegue en el nervio y punta caída
        q = p + eje * (x * largo) + a * (y * largo * .95) + n * (abs(y) * largo * .22 - x * x * largo * .16)
        ids.append(m.punto(q, tono + (.05 if y > 0 else -.05) + r.uniform(-.015, .015)))
    m.caras.extend((centro, ids[i - 1], ids[i]) for i in range(len(ids)))


def ramillete(hojas, leno, r, p, direccion, cuantas, tono):
    """Brote corto con hojas anchas alrededor de la punta."""
    fin = p + (direccion * .6 + O.brote(r) * .5).normalized() * r.uniform(.16, .34)
    O.vara(leno, r, p, fin, .0055, .12, 4)
    for i in range(cuantas):
        inicio = p.lerp(fin, r.uniform(.15, 1.05))
        fuera = O.polar(tau * r.random(), r.uniform(-.75, .25)).normalized()
        base = inicio + fuera * r.uniform(.04, .12)
        normal = (Z + O.brote(r) * .75).normalized()
        eje = (fuera - normal * fuera.dot(normal)).normalized()
        hoja(hojas, r, base, eje, normal, r.uniform(.15, .26), tono + r.uniform(-.17, .17))


def higuera(mt):
    r = Random(241)
    leno = R.Malla("tono", "anillo", "altura")
    tronco = R.Malla("tono", "anillo", "altura")
    hojas = R.Malla()
    c = R.coleccion("Higuera")
    O.rama(tronco, r, [(0, 0, -.35, .34), (.02, 0, .12, .25), (-.03, .03, .62, .21), (-.02, .02, 1.05, .23)], 20, 4)
    for i in range(7):   # raíces
        e = O.polar(i * tau / 7 + r.uniform(-.2, .2))
        O.rama(tronco, r, [(*(e * .1 + Z * .34), .11), (*(e * .42 + Z * .04), .085), (*(e * r.uniform(.8, 1.15) - Z * .18), .02)], 9, 3)
    # Ramas principales: la primera (hacia -X) es la que cruza el plano del video.
    ramas = [
        [(-.02, 0, .95, .17), (-.55, -.15, 1.75, .13), (-1.25, -.35, 2.25, .09), (-2.05, -.5, 2.45, .055), (-2.9, -.7, 2.35, .015)],
        [(0, .02, .9, .16), (-.45, .5, 1.8, .12), (-1.1, .95, 2.7, .08), (-1.9, 1.3, 3.0, .045), (-2.6, 1.7, 2.8, .012)],
        [(0, 0, 1.0, .18), (.05, -.3, 2.0, .13), (-.35, -.75, 2.9, .085), (-.95, -1.25, 3.25, .045), (-1.55, -1.75, 3.0, .012)],
        [(.02, 0, .95, .17), (.6, -.1, 1.8, .12), (1.3, -.45, 2.5, .08), (2.1, -.65, 2.7, .045), (2.8, -.95, 2.45, .012)],
        [(0, .02, 1.0, .16), (.45, .55, 2.0, .11), (.9, 1.2, 2.9, .07), (1.5, 1.8, 3.1, .035), (2.1, 2.3, 2.8, .01)],
        [(0, 0, 1.0, .17), (.05, .1, 2.2, .12), (-.2, .15, 3.2, .075), (.15, -.1, 4.0, .035), (.0, .0, 4.5, .01)],
        [(-.02, 0, .98, .13), (-.3, -.55, 1.9, .085), (-.9, -1.1, 2.3, .05), (-1.6, -1.45, 2.25, .012)],
    ]
    for pts in ramas:
        O.rama(tronco, r, pts, 14, 4)
        curva = O.suave([p[:3] for p in pts], 6)
        for k in range(5, len(curva), 1):
            p = curva[k]
            avance = k / len(curva)
            for _ in range(2 if avance > .35 else 1):
                e = (O.brote(r) + Z * .15).normalized()
                q = p + e * r.uniform(.35, 1.0)
                q.z -= (q - p).length * r.uniform(.0, .45)      # las puntas cuelgan
                medio = O.vara(leno, r, p, q, .017 * (1.15 - avance), .2, 5)
                tono = .46 + (q.z - 2.4) * .12 - q.x * .025 + r.uniform(-.14, .12)
                ramillete(hojas, leno, r, q, (q - medio).normalized(), r.randint(10, 15), tono)
                ramillete(hojas, leno, r, medio, e, r.randint(7, 10), tono - .10)
                ramillete(hojas, leno, r, p.lerp(medio, .5), O.brote(r), r.randint(3, 6), tono - .16)
    o = tronco.crear("Higuera · tronco y ramas", c, mt["corteza"], suave=True)
    T.linea(o, "Castaño", .006, .79)
    leno.crear("Higuera · ramillas", c, mt["corteza"], suave=True)
    hojas.crear("Higuera · hojas", c, mt["hoja"])
    for ob in c.objects:
        viento(ob, ob.name.startswith("Higuera · hojas"))
    c.asset_mark()
    c.asset_data.description = "Higuera de copa ancha y colgante, con hojas lobuladas. Origen en el cuello de la raíz."
    return c


def materiales():
    P.BRUMA = bpy.data.node_groups["Valle · Perspectiva aérea"]
    t, mix = P.t, P.mix
    m, g = P.mat("Higuera · Hoja", "Follaje olivo")
    a = P.atributo(g)
    v = g.suma(g.por(P.luz(g), .34), a)
    c = P.banda(g, v, [     # verdes de anime: sombra azulada, luz amarillo limón
        (.26, mix(t("Abeto"), t("Violeta tarde"), .28)),
        (.44, mix(t("Abeto"), t("Follaje bosque"), .55)),
        (.60, t("Follaje fresco", "Medio")),
        (.78, t("Follaje fresco")),
        (.98, mix(t("Follaje fresco", "Claro"), t("Flor de guayacán", "Claro"), .45))])
    P.termina(m, g, c)
    # Corteza lisa, gris cálida, más clara que la del olivo.
    b, g = P.mat("Higuera · Corteza", "Corteza gris")
    q = P.toque(g, g.vec(P.atributo(g, "anillo"), P.atributo(g, "altura"), 0), 3.2, .5)
    izq = g.vm("DOT_PRODUCT", g.n("ShaderNodeNewGeometry").outputs["Normal"], (-.84, -.44, .32))
    v = g.suma(g.suma(g.por(izq, .30), g.por(P.luz(g), .45)), g.por(g.resta(q, .5), .55))
    c = P.banda(g, v, [(-.1, mix(t("Carbón", "Medio"), t("Castaño", "Sombra"), .5)), (.14, mix(t("Castaño"), t("Corteza gris", "Medio"), .5)),
                       (.34, t("Corteza gris", "Medio")), (.55, mix(t("Corteza gris"), t("Madera dorada"), .35)), (.80, mix(t("Lino crudo"), t("Madera dorada"), .25))])
    P.termina(b, g, c)
    return dict(hoja=m, corteza=b)


CICLO = 5.0       # segundos; la brisa se repite sin salto
BRISA = 1.0       # fuerza del viento: 0 lo detiene


def viento(o, hojas=False):
    """Brisa con Geometry Nodes: las ramas se mecen más cuanto más lejos del tronco y cada hoja aletea sobre su tallo."""
    if hojas:
        me = o.data
        n = len(CONTORNO) + 1      # vértices por hoja; el primero del contorno es el tallo
        r = Random(17)
        piv = me.attributes.new("pivote", "FLOAT_VECTOR", "POINT")
        fase = me.attributes.new("fase", "FLOAT", "POINT")
        for i in range(0, len(me.vertices), n):
            p, f = me.vertices[i + 1].co.copy(), r.uniform(0, tau)
            for k in range(i, i + n):
                piv.data[k].vector = p
                fase.data[k].value = f
    g = bpy.data.node_groups.new("Higuera · brisa" + (" en las hojas" if hojas else ""), "GeometryNodeTree")
    g.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    g.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N, L = g.nodes.new, g.links.new

    def con(v, sk):
        if isinstance(v, bpy.types.NodeSocket):
            L(v, sk)
        else:
            sk.default_value = v

    def op(tipo, a, b=None):
        q = N("ShaderNodeMath")
        q.operation = tipo
        con(a, q.inputs[0])
        if b is not None:
            con(b, q.inputs[1])
        return q.outputs[0]

    def vec(x, y, z):
        q = N("ShaderNodeCombineXYZ")
        for v, sk in zip((x, y, z), q.inputs):
            con(v, sk)
        return q.outputs[0]

    def atr(nombre, tipo):
        q = N("GeometryNodeInputNamedAttribute")
        q.data_type = tipo
        q.inputs["Name"].default_value = nombre
        return q.outputs["Attribute"]

    t = N("GeometryNodeInputSceneTime").outputs["Seconds"]

    def onda(ciclos, fase):
        return op("SINE", op("ADD", op("MULTIPLY", t, tau * ciclos / CICLO), fase))

    pos = N("GeometryNodeInputPosition").outputs[0]
    ancla = atr("pivote", "FLOAT_VECTOR") if hojas else pos
    xyz = N("ShaderNodeSeparateXYZ")
    L(ancla, xyz.inputs[0])
    x, y, z = xyz.outputs
    lejos = op("SQRT", op("ADD", op("MULTIPLY", x, x), op("MULTIPLY", y, y)))
    flex = op("ADD", op("POWER", op("DIVIDE", lejos, 2.8), 1.6), op("MULTIPLY", op("MAXIMUM", op("SUBTRACT", z, 1.4), 0), .12))
    flex = op("MULTIPLY", op("MINIMUM", flex, 1.4), BRISA)
    paso = op("ADD", op("MULTIPLY", x, -.9), op("MULTIPLY", y, -.6))
    racha = op("ADD", onda(1, paso), op("MULTIPLY", onda(3, op("ADD", op("MULTIPLY", paso, 2.2), op("MULTIPLY", z, 1.7))), .35))
    vaiven = op("MULTIPLY", flex, racha)
    sube = op("MULTIPLY", flex, onda(2, op("ADD", paso, 1.3)))
    mueve = vec(op("MULTIPLY", vaiven, .030), op("MULTIPLY", vaiven, .013), op("MULTIPLY", sube, .020))
    entra = N("NodeGroupInput").outputs[0]
    pon = N("GeometryNodeSetPosition")
    L(entra, pon.inputs["Geometry"])
    if hojas:
        f = atr("fase", "FLOAT")
        giro = N("ShaderNodeVectorRotate")
        giro.rotation_type = "AXIS_ANGLE"
        L(pos, giro.inputs["Vector"])
        L(ancla, giro.inputs["Center"])
        L(vec(op("COSINE", f), op("SINE", f), .35), giro.inputs["Axis"])
        ang = op("ADD", op("MULTIPLY", onda(6, f), .075), op("MULTIPLY", onda(9, op("MULTIPLY", f, 3.0)), .025))
        con(op("MULTIPLY", ang, op("MULTIPLY", op("ADD", .75, op("MULTIPLY", onda(1, paso), .25)), BRISA)), giro.inputs["Angle"])
        L(giro.outputs[0], pon.inputs["Position"])
    L(mueve, pon.inputs["Offset"])
    L(pon.outputs[0], N("NodeGroupOutput").inputs[0])
    m = o.modifiers.new("Brisa", "NODES")
    m.node_group = g
    o.modifiers.move(len(o.modifiers) - 1, 0)      # antes del contorno


def camara(s, c, nombre, pos, mira, lente):
    d = bpy.data.cameras.new(nombre)
    d.lens, d.sensor_width, d.clip_start, d.clip_end = lente, 36, .05, 1600
    o = R.objeto(nombre, d, c, pos)
    o.rotation_euler = (V(mira) - V(pos)).to_track_quat("-Z", "Y").to_euler()
    s.camera = o
    return o


def main(a):
    salida = Path(a.blend).resolve()
    if salida.name == "Valle_del_olivo.blend":
        raise SystemExit("No se sobrescribe el valle original")
    bpy.ops.wm.open_mainfile(filepath=str(AQUI / "legacy" / "Valle_del_olivo_inicial.blend"))
    bpy.context.preferences.filepaths.save_version = 0
    s1 = next(s for s in bpy.data.scenes if s.name.startswith("01"))
    base = next(c for c in s1.collection.children if c.name.startswith("VALLE"))
    modelo = higuera(materiales())
    x, y = SITIO
    z = R.cota(x, y)
    escenas = []
    for nombre, pos, mira, lente in [
            ("06  Bajo la higuera", (x - 2.7, y - 6.2, z + 1.55), (x - 1.45, y - .5, z + 2.0), 55),
            ("07  La higuera", (x - 4.6, y - 10.5, z + 1.9), (x - .4, y, z + 2.0), 38)]:
        s = bpy.data.scenes.new(nombre)
        s.collection.children.link(base)
        T.render(s, 1920, 1080, 32)
        s.world = s1.world
        s.render.fps, s.frame_end = 24, round(24 * CICLO)
        O.plantar(s.collection, modelo, "Higuera", x, y, 1.0, 0, z=z)
        camara(s, s.collection, "Cámara " + nombre, pos, mira, lente)
        escenas.append(s)
    bpy.context.window.scene = escenas[0]
    bpy.ops.wm.save_as_mainfile(filepath=str(salida), compress=True)
    for s in escenas:
        s.render.filepath = str(AQUI / "planos" / f"higuera_{s.name[:2]}.png")
        bpy.ops.render.render(scene=s.name, write_still=True)
    if a.video:      # secuencia PNG del plano 06, para montar el MP4 con ffmpeg
        s = escenas[0]
        s.render.resolution_x, s.render.resolution_y = 1280, 720
        s.render.filepath = str(Path(a.video).resolve() / "f_")
        bpy.ops.render.render(scene=s.name, animation=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--blend", default="legacy/Valle_con_higuera.blend")
    p.add_argument("--video", help="carpeta para los fotogramas del plano 06")
    main(p.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []))
