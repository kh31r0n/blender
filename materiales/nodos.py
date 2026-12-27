"""Motor común de los materiales pintados (EEVEE): proyección, trazos superpuestos, recoloreado y luz de anime.

Todos los grupos llevan el prefijo «MP». Unidades: metros reales (se compensa la escala del objeto).
"""
import json, math, os
import bpy

AQUI = os.path.dirname(os.path.abspath(__file__)); TEX = os.path.join(AQUI, "texturas")
MEDIDAS = json.load(open(os.path.join(TEX, "medidas.json")))
TIPOS = {"F": "NodeSocketFloat", "V": "NodeSocketVector", "C": "NodeSocketColor", "S": "NodeSocketShader"}


def lin(h):
    """'#RRGGBB' (sRGB) -> RGBA lineal."""
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return (*[v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in c], 1.0)


def imagen(n):
    ruta = os.path.join(TEX, n); im = bpy.data.images.get(n) or bpy.data.images.load(ruta); im.name = n
    if n.endswith(".png"): im.colorspace_settings.name = "Non-Color"
    return im


class G:
    """Constructor breve de árboles de nodos: cada método devuelve un socket y acepta sockets o constantes."""
    def __init__(s, nombre=None, arbol=None):
        s.t = arbol or bpy.data.node_groups.new(nombre, "ShaderNodeTree"); s.x = 0; s.paneles = {}
        if arbol: s.t.nodes.clear()
        else: s.ent = s.n("NodeGroupInput"); s.sal = None

    def n(s, tipo, **kw):
        nd = s.t.nodes.new(tipo); s.x += 1; nd.location = (s.x % 12 * 190, -(s.x // 12) * 260)
        for k, v in kw.items(): setattr(nd, k, v)
        return nd

    def con(s, v, sk):
        if isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, sk)
        elif v is not None:
            if sk.type == "RGBA" and isinstance(v, str): v = lin(v)
            if sk.type == "VECTOR" and isinstance(v, (int, float)): v = (v,) * 3
            sk.default_value = v

    def entra(s, nombre, tipo="F", val=None, lo=None, hi=None, panel=None, desc="", factor=False):
        p = None
        if panel: p = s.paneles.get(panel) or s.paneles.setdefault(panel, s.t.interface.new_panel(panel, default_closed=panel not in ("Color",)))
        k = s.t.interface.new_socket(nombre, in_out="INPUT", socket_type=TIPOS[tipo], parent=p)
        if desc: k.description = desc
        if factor: k.subtype = "FACTOR"; lo, hi = (0 if lo is None else lo), (1 if hi is None else hi)
        if lo is not None: k.min_value = lo
        if hi is not None: k.max_value = hi
        if val is not None: k.default_value = lin(val) if isinstance(val, str) else val
        return s.ent.outputs[nombre]

    def sale(s, **socks):
        if not s.sal: s.sal = s.n("NodeGroupOutput")
        for nombre, (tipo, v) in socks.items():
            nombre = nombre.replace("_", " "); s.t.interface.new_socket(nombre, in_out="OUTPUT", socket_type=TIPOS[tipo]); s.con(v, s.sal.inputs[nombre])

    def m(s, op, a, b=None, c=None, clamp=False):
        nd = s.n("ShaderNodeMath", operation=op, use_clamp=clamp)
        for v, k in zip((a, b, c), nd.inputs): s.con(v, k)
        return nd.outputs[0]

    def suma(s, a, b): return s.m("ADD", a, b)
    def resta(s, a, b): return s.m("SUBTRACT", a, b)
    def por(s, a, b): return s.m("MULTIPLY", a, b)

    def vm(s, op, a, b=None, esc=None):
        nd = s.n("ShaderNodeVectorMath", operation=op); s.con(a, nd.inputs[0])
        if b is not None: s.con(b, nd.inputs[1])
        if esc is not None: s.con(esc, nd.inputs["Scale"])
        return nd.outputs["Value" if op in ("LENGTH", "DOT_PRODUCT", "DISTANCE") else "Vector"]

    def xyz(s, v):
        nd = s.n("ShaderNodeSeparateXYZ"); s.con(v, nd.inputs[0]); return nd.outputs
    def rgb(s, v):
        nd = s.n("ShaderNodeSeparateColor"); s.con(v, nd.inputs[0]); return nd.outputs
    def vec(s, x=0, y=0, z=0):
        nd = s.n("ShaderNodeCombineXYZ")
        for v, k in zip((x, y, z), nd.inputs): s.con(v, k)
        return nd.outputs[0]

    def mezcla(s, f, a, b, tipo="RGBA", modo="MIX"):
        nd = s.n("ShaderNodeMix", data_type=tipo)
        if tipo == "RGBA": nd.blend_type = modo
        i = {"FLOAT": 2, "VECTOR": 4, "RGBA": 6}[tipo]; o = {"FLOAT": 0, "VECTOR": 1, "RGBA": 2}[tipo]
        s.con(f, nd.inputs[0]); s.con(a, nd.inputs[i]); s.con(b, nd.inputs[i + 1]); return nd.outputs[o]

    def rampa(s, v, a, b, c=0, d=1, suave=True):
        nd = s.n("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP" if suave else "LINEAR")
        for x, k in zip((v, a, b, c, d), nd.inputs): s.con(x, k)
        return nd.outputs[0]

    def gira(s, v, a):
        nd = s.n("ShaderNodeVectorRotate", rotation_type="Z_AXIS"); s.con(v, nd.inputs["Vector"]); s.con(a, nd.inputs["Angle"]); return nd.outputs[0]

    def ruido(s, v, esc, color=False):
        """Ruido leído de una textura (16 rasgos por vuelta): compila mucho antes que el nodo Noise."""
        c, _ = s.tex("ruido.png", s.vm("SCALE", v, esc=esc / 16)); return c if color else s.rgb(c)[0]

    def azar(s, v, w):
        nd = s.n("ShaderNodeTexWhiteNoise", noise_dimensions="4D"); s.con(v, nd.inputs["Vector"]); s.con(w, nd.inputs["W"]); return nd.outputs["Color"], nd.outputs["Value"]

    def tex(s, n, v, ext="REPEAT", inter="Linear"):
        nd = s.n("ShaderNodeTexImage", image=imagen(n), extension=ext, interpolation=inter); s.con(v, nd.inputs[0]); return nd.outputs["Color"], nd.outputs["Alpha"]

    def hsv(s, c, h=.5, sat=1, v=1):
        nd = s.n("ShaderNodeHueSaturation")
        for k, x in (("Hue", h), ("Saturation", sat), ("Value", v), ("Color", c)): s.con(x, nd.inputs[k])
        return nd.outputs[0]

    def grupo(s, gr, **v):
        nd = s.n("ShaderNodeGroup", node_tree=gr)
        for k, x in v.items(): s.con(x, nd.inputs[k.replace("_", " ")])
        return nd.outputs


def comunes():
    """Crea los grupos base y devuelve un diccionario."""
    B = {}
    # --- un solo sitio para mandar sobre todos los materiales del archivo
    g = G("MP Control global"); v = g.n("ShaderNodeValue", label="Pincelada global (-1 a 1)", name="Pincelada global"); v.outputs[0].default_value = 0
    b = g.n("ShaderNodeValue", label="Brillo global", name="Brillo global"); b.outputs[0].default_value = 1
    g.sale(Pincelada=("F", v.outputs[0]), Brillo=("F", b.outputs[0])); B["global"] = g.t

    # --- proyección en caja en metros reales, o el UV de la malla
    g = G("MP Proyección"); esc = g.entra("Escala", val=1); giro = g.entra("Giro"); uso = g.entra("Usar UV", val=0)
    co = g.n("ShaderNodeTexCoord")
    ejes = []
    for e in ((1, 0, 0), (0, 1, 0), (0, 0, 1)):
        tr = g.n("ShaderNodeVectorTransform", vector_type="VECTOR", convert_from="OBJECT", convert_to="WORLD"); g.con(e, tr.inputs[0]); ejes.append(g.vm("LENGTH", tr.outputs[0]))
    p = g.vm("SCALE", g.vm("MULTIPLY", co.outputs["Object"], g.vec(*ejes)), esc=esc)
    # el ruido en la normal hace irregular la frontera entre caras, para que no se vea una línea recta en las curvas
    # normal geométrica: con la suavizada, una cara plana de borde vivo podía elegir el eje equivocado y salir a rayas
    ge = g.n("ShaderNodeNewGeometry"); tn = g.n("ShaderNodeVectorTransform", vector_type="NORMAL", convert_from="WORLD", convert_to="OBJECT"); g.con(ge.outputs["True Normal"], tn.inputs[0])
    nor = g.vm("ADD", g.vm("ABSOLUTE", tn.outputs[0]), g.vm("SCALE", g.vm("SUBTRACT", g.ruido(g.vec(g.suma(g.xyz(p)[0], g.por(g.xyz(p)[2], .73)), g.suma(g.xyz(p)[1], g.por(g.xyz(p)[2], .61)), 0), 2.5, color=True), .5), esc=.35))
    n, q = g.xyz(nor), g.xyz(p)
    esx = g.m("MULTIPLY", g.m("GREATER_THAN", n[0], n[1]), g.m("GREATER_THAN", n[0], n[2]))
    esz = g.m("MULTIPLY", g.m("GREATER_THAN", n[2], n[0]), g.m("GREATER_THAN", n[2], n[1]))
    uv = g.mezcla(esx, g.vec(q[0], q[2], 0), g.vec(g.suma(q[1], 5.3), q[2], 1), "VECTOR")
    uv = g.mezcla(esz, uv, g.vec(q[0], g.suma(q[1], 2.7), 2), "VECTOR")
    uv = g.mezcla(uso, uv, g.vm("SCALE", co.outputs["UV"], esc=esc), "VECTOR")
    g.sale(UV=("V", g.gira(uv, giro)), Posición=("V", p)); B["proy"] = g.t

    # --- una capa de trazos: rejilla girada con un trazo del atlas por celda
    g = G("MP Capa de trazos")
    UV = g.entra("UV", "V"); tam = g.entra("Tamaño", val=.2); ang = g.entra("Ángulo"); var = g.entra("Variación", val=.1)
    pro = g.entra("Proporción", val=2.5); cob = g.entra("Cobertura", val=1); fila = g.entra("Fila"); nf = g.entra("Filas", val=2); sem = g.entra("Semilla", val=1)
    C0 = g.entra("Centro", "V"); H0 = g.entra("Altura"); A0 = g.entra("Azar", val=.5); M0 = g.entra("Máscara"); D0 = g.entra("Detalle"); L0 = g.entra("Local", "V")
    f = g.m("DIVIDE", .92, tam); v = g.por(var, math.pi)
    # alto de celda: el justo para que el trazo quepa con su giro
    ca = g.m("MAXIMUM", 1, g.m("DIVIDE", .92, g.suma(g.por(.92, g.m("SINE", g.m("MINIMUM", g.suma(v, .3), math.pi / 2))), g.m("DIVIDE", .92, pro))))
    th = g.suma(ang, g.por(g.resta(g.m("FRACT", g.por(sem, .618034)), .5), .6)); menos_th = g.por(th, -1)
    fv = g.vec(f, g.por(f, ca), 1); des = g.vec(g.por(sem, 3.17), g.por(sem, 7.31), .5)
    ce = g.vm("ADD", g.vm("FLOOR", g.vm("ADD", g.vm("MULTIPLY", g.gira(UV, menos_th), fv), des)), (.5, .5, 0))
    cen = g.gira(g.vm("DIVIDE", g.vm("SUBTRACT", ce, des), fv), th)
    r1, _ = g.azar(ce, sem); r2, val = g.azar(ce, g.suma(sem, 41.3)); r1, r2 = g.rgb(r1), g.rgb(r2)
    a = g.suma(ang, g.por(g.resta(r1[2], .5), g.por(2, v)))
    lo = g.vm("MULTIPLY", g.gira(g.vm("SUBTRACT", UV, cen), g.por(a, -1)), g.vec(g.m("DIVIDE", f, .92), g.por(g.m("DIVIDE", f, .92), pro), 0))
    l = g.xyz(lo); dentro = g.por(g.m("LESS_THAN", g.m("ABSOLUTE", l[0]), .5), g.m("LESS_THAN", g.m("ABSOLUTE", l[1]), .5))
    u = g.m("DIVIDE", g.suma(g.suma(l[0], .5), g.m("FLOOR", g.por(r2[0], 7.999))), 8)
    w = g.m("DIVIDE", g.suma(l[1], g.resta(3.5, g.suma(fila, g.m("FLOOR", g.por(r2[1], g.resta(nf, .001)))))), 4)
    c, _ = g.tex("atlas_trazos.png", g.vec(u, w, 0)); c = g.rgb(c)
    k = g.por(g.por(dentro, g.m("GREATER_THAN", c[1], .5)), g.m("LESS_THAN", r2[2], cob))
    g.sale(Centro=("V", g.mezcla(k, C0, g.vec(g.xyz(cen)[0], g.xyz(cen)[1], g.xyz(UV)[2]), "VECTOR")), Altura=("F", g.mezcla(k, H0, c[0], "FLOAT")),
           Azar=("F", g.mezcla(k, A0, val, "FLOAT")), Máscara=("F", g.m("MAXIMUM", M0, k)), Detalle=("F", g.mezcla(k, D0, c[2], "FLOAT")), Local=("V", g.mezcla(k, L0, lo, "VECTOR")))
    B["capa"] = g.t

    def capas(nombre, escalas, semilla):
        g = G(nombre); e = {k: g.entra(k, t, val=x) for k, t, x in (("UV", "V", None), ("Tamaño", "F", .2), ("Ángulo", "F", 0), ("Variación", "F", .1),
                                                                 ("Proporción", "F", 2.5), ("Cobertura", "F", 1), ("Fila", "F", 0), ("Filas", "F", 2))}
        ant = {"Centro": e["UV"], "Altura": 0.0, "Azar": .5, "Máscara": 0.0, "Detalle": 0.0}
        for i, x in enumerate(escalas):
            o = g.grupo(B["capa"], **{**e, "Tamaño": g.por(e["Tamaño"], x), "Semilla": semilla + i, **ant}); ant = {k: o[k] for k in ("Centro", "Altura", "Azar", "Máscara", "Detalle", "Local")}
        g.sale(**{k: ("V" if k in ("Centro", "Local") else "F", v) for k, v in ant.items()}); return g.t
    # de trazos grandes (fondo) a pequeños (encima)
    B["trazos"] = capas("MP Trazos", (1.6, 1.3, 1.1, .95, .8, .62), 1)
    B["hojas"] = capas("MP Hojas dispersas", (1.0, .8), 21)

    # --- sol entre hojas: 1 donde una rama tapa el sol
    g = G("MP Sol entre hojas"); uv = g.entra("UV", "V"); tam = g.entra("Tamaño", val=.5)
    o = g.grupo(B["hojas"], UV=uv, Tamaño=tam, Variación=1, Proporción=1, Cobertura=.95, Fila=2, Filas=1)
    nube = g.rampa(g.ruido(uv, .9), .42, .5)
    fondo = g.rampa(g.ruido(uv, 5), .56, .6)
    g.sale(Sombra=("F", g.por(nube, g.m("MAXIMUM", o["Máscara"], fondo)))); B["motas"] = g.t

    # --- la textura pasa a ser una paleta de tres colores (o conserva la suya)
    g = G("MP Recolorear"); c = g.entra("Textura", "C"); lo = g.entra("Mínimo"); hi = g.entra("Máximo", val=1)
    cl, me, os_ = g.entra("Claro", "C"), g.entra("Medio", "C"), g.entra("Oscuro", "C"); ori = g.entra("Color original", val=0); az = g.entra("Azar", val=.5); pin = g.entra("Pincelada")
    vr = g.entra("Variación"); uv = g.entra("UV", "V"); viv = g.entra("Viveza", val=1); cla = g.entra("Claridad", val=1); at = g.entra("Altura del trazo", val=.5); base = g.entra("Textura sin trazos", "C"); vel = g.entra("Veladura", val=.75)
    bw = g.n("ShaderNodeRGBToBW"); g.con(c, bw.inputs[0]); t = g.rampa(g.m("POWER", bw.outputs[0], 1 / 2.2), lo, hi, suave=False)
    pal = g.mezcla(g.rampa(t, .5, 1, suave=False), g.mezcla(g.rampa(t, 0, .5, suave=False), os_, me), cl)
    col = g.mezcla(ori, pal, c)
    grande = g.resta(g.ruido(uv, .55), .5); az0 = g.resta(az, .5)
    az2 = g.resta(g.m("FRACT", g.por(az, 37.7)), .5); ace = g.por(g.m("GREATER_THAN", az, .93), pin)   # uno de cada catorce trazos es un acento
    col = g.hsv(col, g.suma(g.suma(.5, g.por(grande, g.por(vr, .16))), g.por(pin, g.suma(g.por(az2, .03), g.por(ace, .03)))), viv,
                g.por(cla, g.suma(g.suma(1, g.por(grande, g.por(vr, .9))), g.por(pin, g.suma(g.suma(g.por(az0, .2), g.por(ace, .06)), g.por(g.resta(at, .5), .28))))))
    # la textura sin trazos se transparenta un poco: así se siguen leyendo tejas, juntas y vetas
    b2 = g.n("ShaderNodeRGBToBW"); g.con(base, b2.inputs[0]); tb = g.rampa(g.m("POWER", b2.outputs[0], 1 / 2.2), lo, hi, suave=False)
    col = g.vm("SCALE", col, esc=g.mezcla(g.por(pin, vel), 1.0, g.rampa(tb, 0, .7, .45, 1.08, suave=False), "FLOAT"))
    g.sale(Color=("C", col), Valor=("F", t)); B["color"] = g.t

    # --- luz de anime: corte luz/sombra con sombra de color, y relieve de óleo
    g = G("MP Luz pintada")
    c = g.entra("Color", "C", val="#D9553A"); ts = g.entra("Color de sombra", "C", val="#A39FD6"); som = g.entra("Sombra", val=1); um = g.entra("Umbral", val=.42); su = g.entra("Suavidad", val=.05)
    al = g.entra("Altura"); re = g.entra("Relieve", val=.3); az = g.entra("Azar", val=.5); at = g.entra("Altura del trazo"); pin = g.entra("Pincelada"); mo = g.entra("Motas")
    br = g.entra("Brillo"); tl = g.entra("Luz entre hojas"); esc = g.entra("Escala", val=1)
    ge = g.n("ShaderNodeNewGeometry"); wn, _ = g.azar(g.vec(az, 0, 0), 3.3)
    nor = g.vm("NORMALIZE", g.vm("ADD", ge.outputs["Normal"], g.vm("SCALE", g.vm("SUBTRACT", wn, .5), esc=g.por(pin, .4))))
    # la distancia se divide por la Escala: el relieve encoge con el dibujo
    bp = g.n("ShaderNodeBump"); g.con(re, bp.inputs["Strength"]); g.con(g.m("DIVIDE", .02, esc), bp.inputs["Distance"]); g.con(al, bp.inputs["Height"]); g.con(nor, bp.inputs["Normal"])
    di = g.n("ShaderNodeBsdfDiffuse"); g.con((1, 1, 1, 1), di.inputs["Color"]); g.con(bp.outputs[0], di.inputs["Normal"])
    sr = g.n("ShaderNodeShaderToRGB"); g.con(di.outputs[0], sr.inputs[0]); lr = g.rgb(sr.outputs[0])
    L = g.m("MAXIMUM", g.m("MAXIMUM", lr[0], lr[1]), lr[2])
    luz = g.vm("SCALE", sr.outputs[0], esc=g.m("DIVIDE", 1, g.m("MAXIMUM", L, .001)))
    L = g.por(L, g.resta(1, g.por(mo, .85)))
    Lp = g.suma(L, g.por(pin, g.suma(g.por(g.resta(az, .5), .4), g.por(g.resta(at, .5), .25))))
    t = g.rampa(Lp, g.resta(um, su), g.suma(um, su))
    # sombra: multiplica por violeta azulado y gana algo de saturación, como en las referencias
    so = g.mezcla(som, c, g.vm("ADD", g.vm("SCALE", g.mezcla(1.0, c, ts, modo="MULTIPLY"), esc=.98), g.vm("SCALE", ts, esc=.05)))
    so = g.vm("SCALE", so, esc=g.rampa(L, 0, um, .82, 1.08))
    cal = g.mezcla(.5, (1, 1, 1, 1), luz)
    li = g.vm("SCALE", g.mezcla(1.0, c, cal, modo="MULTIPLY"), esc=g.rampa(L, um, 1.6, .96, 1.14))
    col = g.mezcla(t, so, li)
    # contraluz en hojas y nubes: borde claro donde la superficie se pone de perfil
    lw = g.n("ShaderNodeLayerWeight"); g.con(.35, lw.inputs[0]); g.con(bp.outputs[0], lw.inputs["Normal"])
    col = g.mezcla(g.por(tl, g.rampa(lw.outputs["Facing"], .45, .8)), col, li)
    gl = g.n("ShaderNodeBsdfGlossy"); g.con((1, 1, 1, 1), gl.inputs["Color"]); g.con(.22, gl.inputs["Roughness"]); g.con(bp.outputs[0], gl.inputs["Normal"])
    s2 = g.n("ShaderNodeShaderToRGB"); g.con(gl.outputs[0], s2.inputs[0]); bw = g.n("ShaderNodeRGBToBW"); g.con(s2.outputs[0], bw.inputs[0])
    col = g.mezcla(g.por(g.por(br, t), g.rampa(bw.outputs[0], 1.1, 1.7)), col, (1, .99, .94, 1))
    gg = g.grupo(B["global"])
    em = g.n("ShaderNodeEmission"); g.con(col, em.inputs[0]); g.con(gg["Brillo"], em.inputs[1])
    g.sale(Sombreado=("S", em.outputs[0]), Color=("C", col), Luz=("F", t), Normal=("V", bp.outputs[0])); B["luz"] = g.t
    return B
