"""Crea la biblioteca de materiales pintados (EEVEE) a partir de las texturas preparadas.

    blender -b --factory-startup -P crear_materiales.py -- [--salida Materiales_pintados.blend]

Cada superficie es un grupo de nodos «MP · …» con los mismos controles; cada material es ese grupo con otra paleta.
"""
import math, os, sys, uuid
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from nodos import G, MEDIDAS, comunes, imagen, lin

AQUI = os.path.dirname(os.path.abspath(__file__))
FAMILIAS = ("Naturaleza", "Arquitectura", "Agua y cielo", "Playa y objetos")
RAIZ = "Materiales pintados"
R = math.radians
B = {}
MUESTRA = {}   # material -> forma con la que se retrata


def comun(g, *, trazo=(.22, 0, .12, 2.6), relieve=.35, sombra="#A39FD6", brillo=0.0, tl=0.0, vr=.25, colores=None, original=0.0, giro=0.0, viv=1.0, cla=1.0, vel=.75):
    """Entradas iguales en todos los grupos, con sus valores de partida."""
    e = {}
    e["P"] = g.entra("Pincelada", val=0, factor=True, desc="0 = anime limpio; 1 = óleo con trazos y relieve")
    e["Escala"] = g.entra("Escala", val=1, lo=.001, hi=1000, desc="Repeticiones del dibujo. 1 = tamaño real en metros; súbela en objetos pequeños")
    if colores:
        for k, v in zip(("Claro", "Medio", "Oscuro"), colores): e[k] = g.entra("Color " + k.lower(), "C", val=v, panel="Color")
        e["Ori"] = g.entra("Color original", val=original, factor=True, panel="Color", desc="1 = colores de la textura pintada; 0 = la paleta de arriba")
    e["Var"] = g.entra("Variación de color", val=vr, factor=True, panel="Color", desc="Manchas grandes de tono, para que no se note la repetición")
    e["Viv"] = g.entra("Viveza", val=viv, lo=0, hi=3, panel="Color", desc="Saturación"); e["Cla"] = g.entra("Claridad", val=cla, lo=0, hi=4, panel="Color")
    e["CS"] = g.entra("Color de sombra", "C", val=sombra, panel="Luz", desc="Multiplica el color en la zona sin sol")
    e["Som"] = g.entra("Sombra", val=1, factor=True, panel="Luz")
    e["Um"] = g.entra("Umbral", val=.42, lo=0, hi=5, panel="Luz", desc="Luz a partir de la cual se considera al sol. Súbelo si todo sale iluminado y bájalo si todo sale en sombra")
    e["Su"] = g.entra("Suavidad", val=.05, lo=.001, hi=1, panel="Luz", desc="0,05 = corte nítido de dibujo; más = degradado")
    e["Mo"] = g.entra("Sol entre hojas", val=0, factor=True, panel="Luz", desc="Sombra moteada de ramas sobre la superficie")
    e["TM"] = g.entra("Tamaño de las hojas", val=.4, lo=.01, hi=100, panel="Luz")
    e["Br"] = g.entra("Brillo", val=brillo, factor=True, panel="Luz")
    e["TL"] = tl; e["Vel"] = vel
    e["TT"] = g.entra("Tamaño del trazo", val=trazo[0] * .62, lo=.005, hi=100, panel="Trazos", desc="Largo en metros")
    e["TA"] = g.entra("Ángulo", val=R(trazo[1]), panel="Trazos", desc="Dirección de la pincelada, en radianes")
    e["TV"] = g.entra("Variación de ángulo", val=trazo[2], factor=True, panel="Trazos")
    e["TP"] = trazo[3]
    e["Re"] = g.entra("Relieve", val=relieve, lo=0, hi=3, panel="Trazos")
    e["Giro"] = g.entra("Giro del dibujo", val=R(giro), panel="Proyección", desc="En radianes; pi/2 pone las tablas en vertical")
    e["UVm"] = g.entra("Usar UV", val=0, factor=True, panel="Proyección", desc="0 = proyección automática en metros; 1 = el UV de la malla")
    gg = g.grupo(B["global"]); e["Pe"] = g.m("ADD", e["P"], gg["Pincelada"], clamp=True)
    p = g.grupo(B["proy"], Escala=e["Escala"], Giro=e["Giro"], Usar_UV=e["UVm"]); e["UV"], e["Pos"] = p["UV"], p["Posición"]
    t = g.grupo(B["trazos"], UV=e["UV"], Tamaño=e["TT"], Ángulo=e["TA"], Variación=e["TV"], Proporción=e["TP"], Cobertura=e["Pe"], Fila=0, Filas=2)
    e.update(C=t["Centro"], Az=t["Azar"], At=t["Altura"], Ma=t["Máscara"])
    return e


def muestrea(g, e, tex, tam, uv=None, med=None):
    """Textura leída en el centro de cada trazo: cada pincelada queda de un solo color."""
    c, _ = g.tex(tex + ".jpg", g.vm("SCALE", uv or e["C"], esc=1 / tam))
    med = med or (MEDIDAS[tex]["p3"], MEDIDAS[tex]["p97"]); ba, _ = g.tex(tex + ".jpg", g.vm("SCALE", e["UV"], esc=1 / tam))
    r = g.grupo(B["color"], Textura=c, Mínimo=med[0], Máximo=med[1], Claro=e.get("Claro", "#FFFFFF"), Medio=e.get("Medio", "#999999"), Oscuro=e.get("Oscuro", "#222222"),
                Color_original=e.get("Ori", 1.0), Azar=e["Az"], Pincelada=e["Pe"], Variación=e["Var"], UV=e["C"], Viveza=e["Viv"], Claridad=e["Cla"], Altura_del_trazo=g.mezcla(e["Ma"], .5, e["At"], "FLOAT"), Textura_sin_trazos=c if uv else ba, Veladura=e["Vel"])
    return r["Color"], r["Valor"]


def ilumina(g, e, color, valor, rt=.6, forma=None):
    """Luz común. rt = cuánto relieve da lo claro y oscuro de la textura; forma = (mapa de altura, metros), que no cambia con los trazos."""
    alt = g.suma(g.por(valor, g.por(rt, g.resta(1, g.por(e["Pe"], .55)))), g.por(g.por(e["At"], e["Ma"]), 1.1))
    if forma: alt = g.suma(alt, g.por(forma[0], forma[1] / .02))
    mo = g.grupo(B["motas"], UV=e["UV"], Tamaño=e["TM"])
    return g.grupo(B["luz"], Color=color, Color_de_sombra=e["CS"], Sombra=e["Som"], Umbral=e["Um"], Suavidad=e["Su"], Altura=alt, Relieve=e["Re"], Azar=e["Az"],
                   Altura_del_trazo=g.mezcla(e["Ma"], .5, e["At"], "FLOAT"), Pincelada=e["Pe"], Motas=g.por(mo["Sombra"], e["Mo"]), Brillo=e["Br"], Luz_entre_hojas=e["TL"], Escala=e["Escala"])


def superficie(nombre, tex, tam, colores, *, rt=.6, volumen=None, hojas=False, med=None, altura=None, **kw):
    """Tipo general: textura + paleta + trazos + luz. volumen = desplazamiento real; hojas = borde recortado con hojas;
    altura = metros de relieve del mapa <tex>_altura.png."""
    g = G("MP · " + nombre); e = comun(g, colores=colores, **kw)
    c, v = muestrea(g, e, tex, tam, med=med); h = g.rgb(g.tex(tex + "_altura.png", g.vm("SCALE", e["UV"], esc=1 / tam), inter="Cubic")[0])[0] if altura else None
    l = ilumina(g, e, c, v, .15 if altura else rt, (h, altura) if altura else None); sh = l["Sombreado"]
    if hojas:
        bo = g.entra("Borde de hojas", val=.5, factor=True, panel="Volumen", desc="Recorta el contorno con hojas sueltas")
        h = g.grupo(B["hojas"], UV=e["UV"], Tamaño=.34, Variación=1, Proporción=1, Cobertura=1, Fila=2, Filas=1)
        # normal geométrica: la suavizada cambia con el desplazamiento entre pasadas y dejaba huecos negros
        ge = g.n("ShaderNodeNewGeometry"); cara = g.m("ABSOLUTE", g.vm("DOT_PRODUCT", ge.outputs["True Normal"], ge.outputs["Incoming"]))
        a = g.m("MAXIMUM", h["Máscara"], g.m("GREATER_THAN", cara, g.por(bo, .44)))
        tr = g.n("ShaderNodeBsdfTransparent"); mx = g.n("ShaderNodeMixShader"); g.con(a, mx.inputs[0]); g.con(tr.outputs[0], mx.inputs[1]); g.con(sh, mx.inputs[2]); sh = mx.outputs[0]
    g.sale(Superficie=("S", sh))
    if volumen: g.sale(Desplazamiento=("V", bultos(g, e, *volumen)))
    return g.t


def bultos(g, e, cant, esc):
    """Desplazamiento de bolas redondas (nubes, copas): Voronoi suave a dos tamaños. Pide malla densa."""
    k = g.entra("Volumen", val=cant, lo=0, hi=10, panel="Volumen", desc="Desplazamiento en metros con Escala 1; crece al bajar la Escala. Necesita una malla subdividida")
    h = 0.0
    for s, a in ((esc, .65), (esc * 2.3, .35)):
        vo = g.n("ShaderNodeTexVoronoi", feature="F1"); g.con(e["Pos"], vo.inputs["Vector"]); g.con(s, vo.inputs["Scale"]);
        d = vo.outputs["Distance"]; h = g.suma(h, g.por(g.resta(.75, g.por(d, d)), a))
    dp = g.n("ShaderNodeDisplacement"); g.con(h, dp.inputs["Height"]); g.con(.45, dp.inputs["Midlevel"]); g.con(g.m("DIVIDE", k, e["Escala"]), dp.inputs["Scale"]); return dp.outputs[0]


def con_alfa(g, sh, a):
    tr = g.n("ShaderNodeBsdfTransparent"); mx = g.n("ShaderNodeMixShader"); g.con(a, mx.inputs[0]); g.con(tr.outputs[0], mx.inputs[1]); g.con(sh, mx.inputs[2]); return mx.outputs[0]


# ------------------------------------------------------------------ tipos especiales
def t_madera_pintada():
    """Tablas con pintura gastada: donde la veta es oscura o hay desconchones asoma la madera."""
    g = G("MP · Madera pintada"); e = comun(g, colores=("#3F8FE0", "#1F66C1", "#0E3673"), trazo=(.3, 0, .05, 3.4), relieve=.45, vr=.15)
    des = g.entra("Desgaste", val=.35, factor=True, panel="Color", desc="Cuánta madera se ve bajo la pintura"); mad = g.entra("Color de la madera", "C", val="#C79A6B", panel="Color")
    c, v = muestrea(g, e, "tablas", 1.15)
    n = g.suma(g.ruido(g.vm("MULTIPLY", e["C"], (2.2, 14, 1)), 1.6), g.por(g.ruido(e["C"], 1.3), .5))
    k = g.por(g.rampa(n, g.resta(1.02, g.por(des, .42)), g.resta(1.05, g.por(des, .42))), g.rampa(v, .15, .3))
    c = g.mezcla(k, c, g.vm("SCALE", mad, esc=g.rampa(v, 0, 1, .5, 1.1)))
    g.sale(Superficie=("S", ilumina(g, e, c, g.resta(v, g.por(k, .25)), .9)["Sombreado"])); return g.t


def t_rayas():
    g = G("MP · Toldo a rayas"); e = comun(g, trazo=(.2, 90, .06, 3), relieve=.2, vr=.1)
    a = g.entra("Color A", "C", val="#FFC21F", panel="Color"); b = g.entra("Color B", "C", val="#FFF6E2", panel="Color"); an = g.entra("Ancho de raya", val=.16, lo=.005, hi=10, panel="Color")
    x = g.xyz(e["C"]); k = g.m("GREATER_THAN", g.m("FRACT", g.m("DIVIDE", x[0], g.por(an, 2))), .5)
    t, _ = g.tex("yeso.jpg", g.vm("SCALE", e["C"], esc=.8)); bw = g.n("ShaderNodeRGBToBW"); g.con(t, bw.inputs[0])
    tela = g.suma(1, g.por(g.m("SINE", g.por(g.xyz(e["UV"])[1], 420)), .02))
    c = g.vm("SCALE", g.mezcla(k, a, b), esc=g.por(tela, g.rampa(bw.outputs[0], .6, .84, .86, 1.03)))
    c = g.hsv(c, g.suma(.5, g.por(g.resta(e["Az"], .5), g.por(e["Pe"], .04))), 1, g.suma(1, g.por(g.resta(e["Az"], .5), g.por(e["Pe"], .3))))
    g.sale(Superficie=("S", ilumina(g, e, c, k, .15)["Sombreado"])); return g.t


def t_gajos():
    g = G("MP · Pelota de playa"); e = comun(g, trazo=(.12, 0, .2, 2.4), relieve=.2, brillo=.9, vr=0)
    cs = [g.entra(f"Gajo {i + 1}", "C", val=c, panel="Color") for i, c in enumerate(("#FF4B3E", "#FFF8EC", "#1FA8E0", "#FFC928", "#FFF8EC", "#2BC4A4"))]
    co = g.n("ShaderNodeTexCoord"); p = g.xyz(g.vm("SUBTRACT", co.outputs["Generated"], .5))
    j = g.por(g.por(g.resta(e["Az"], .5), e["Pe"]), .25)
    s = g.por(g.m("FRACT", g.suma(g.m("DIVIDE", g.suma(g.m("ARCTAN2", p[1], p[0]), j), 2 * math.pi), 1)), 6); c = cs[0]
    for i in range(1, 6): c = g.mezcla(g.m("GREATER_THAN", s, i), c, cs[i])
    borde = g.m("ABSOLUTE", g.resta(g.m("FRACT", s), .5)); c = g.vm("SCALE", c, esc=g.rampa(borde, .475, .49, 1, .72))
    rad = g.m("SQRT", g.suma(g.por(p[0], p[0]), g.por(p[1], p[1]))); c = g.mezcla(g.por(g.m("LESS_THAN", rad, .085), 1), c, cs[1])
    g.sale(Superficie=("S", ilumina(g, e, c, .5, 0)["Sombreado"])); return g.t


def t_surf():
    g = G("MP · Tabla de surf"); e = comun(g, trazo=(.16, 0, .25, 2.4), relieve=.25, brillo=.8, vr=0)
    a, b, f, r = (g.entra(n, "C", val=c, panel="Color") for n, c in (("Color de arriba", "#19B7C9"), ("Color de abajo", "#FFC93C"), ("Color de la flor", "#FFFDF4"), ("Color de la raya", "#FF6B4A")))
    co = g.n("ShaderNodeTexCoord"); gn = g.xyz(co.outputs["Generated"]); ju = g.por(g.resta(e["Az"], .5), g.por(e["Pe"], .12))
    y = g.suma(g.suma(gn[2], g.por(g.resta(g.ruido(e["C"], 2.2), .5), .14)), ju)
    c = g.mezcla(g.rampa(y, .30, .32), b, r); c = g.mezcla(g.rampa(y, .37, .39), c, (1, .98, .9, 1)); c = g.mezcla(g.rampa(y, .42, .44), c, a)
    # flor grande del atlas (fila 3, columna 3), en metros sobre el centro de la tabla
    q = g.xyz(e["Pos"]); lx, ly = g.m("DIVIDE", q[0], .42), g.m("DIVIDE", g.resta(q[2], .22), .42)
    d = g.por(g.m("LESS_THAN", g.m("ABSOLUTE", lx), .5), g.m("LESS_THAN", g.m("ABSOLUTE", ly), .5))
    t, _ = g.tex("atlas_trazos.png", g.vec(g.m("DIVIDE", g.suma(lx, 3.5), 8), g.m("DIVIDE", g.suma(ly, .5), 4), 0)); t = g.rgb(t)
    c = g.mezcla(g.por(d, g.rampa(t[1], .4, .6)), c, g.mezcla(t[2], g.vm("SCALE", f, esc=g.rampa(t[0], 0, 1, .8, 1.02)), "#FFB81F"))
    g.sale(Superficie=("S", ilumina(g, e, c, .5, 0)["Sombreado"])); return g.t


def t_pizarra():
    g = G("MP · Pizarra"); e = comun(g, colores=("#3D6E9E", "#1F4470", "#142C4D"), trazo=(.25, 8, .06, 3.2), relieve=.15, vr=.2)
    ti = g.entra("Polvo de tiza", val=.4, factor=True, panel="Color"); c, v = muestrea(g, e, "yeso", 1.4, med=(.6, 1.1))
    p = g.ruido(g.vm("MULTIPLY", g.gira(e["UV"], .35), (1.5, 9, 1)), 1.5); c = g.mezcla(g.por(g.rampa(p, .5, .75), g.por(ti, .45)), c, "#E9F1F5")
    g.sale(Superficie=("S", ilumina(g, e, c, v, .2)["Sombreado"])); return g.t


def t_liso(nombre, colores, **kw):
    """Superficies sin dibujo propio (hierro, esmalte, terracota): la textura de yeso da solo una variación leve."""
    return superficie(nombre, "yeso", kw.pop("tam", 1.2), colores, rt=kw.pop("rt", .15), med=kw.pop("med", (.55, 1.15)), **kw)


def t_tarjeta(nombre, fila, colores, centro="#FFC21F"):
    """Plano con una hoja o flor recortada; cada objeto o instancia recibe otra forma y otro tono."""
    g = G("MP · " + nombre); e = comun(g, colores=colores, trazo=(.08, 40, .5, 2), relieve=.25, tl=.5, vr=.3)
    dif = g.entra("Diferencia entre copias", val=.6, factor=True, panel="Color"); cc = g.entra("Color del centro", "C", val=centro, panel="Color") if fila == 3 else None
    oi = g.n("ShaderNodeObjectInfo"); r, val = g.azar(g.vec(oi.outputs["Random"], 0, 0), 7.7); r = g.rgb(r)
    co = g.n("ShaderNodeTexCoord"); q = g.xyz(co.outputs["UV"])
    t, _ = g.tex("atlas_trazos.png", g.vec(g.m("DIVIDE", g.suma(q[0], g.m("FLOOR", g.por(oi.outputs["Random"], 7.99))), 8), g.m("DIVIDE", g.suma(q[1], 3 - fila), 4), 0)); t = g.rgb(t)
    v = g.suma(t[0], g.por(g.por(g.resta(e["Az"], .5), e["Pe"]), .7)); c = g.mezcla(g.rampa(v, .5, .95, suave=False), g.mezcla(g.rampa(v, 0, .5, suave=False), e["Oscuro"], e["Medio"]), e["Claro"])
    if cc: c = g.mezcla(t[2], c, cc)
    c = g.hsv(c, g.suma(.5, g.por(g.resta(r[1], .5), g.por(dif, .12))), 1, g.suma(1, g.por(g.resta(r[2], .5), g.por(dif, .5))))
    g.sale(Superficie=("S", con_alfa(g, ilumina(g, e, c, t[0], .4)["Sombreado"], g.m("GREATER_THAN", t[1], .5)))); return g.t


def t_mar():
    """Agua pintada: dos capas de la textura que se cruzan, reflejo del cielo y destellos de sol. «Fase» la mueve."""
    g = G("MP · Mar"); e = comun(g, colores=("#EFFFFA", "#22B9CF", "#0B62C4"), original=.55, trazo=(.45, 0, .06, 3.4), relieve=.35, sombra="#8FA3E8", vr=.45)
    fa = g.entra("Fase", val=0, panel="Agua", desc="Anímala para mover el agua: unas 0,15 por segundo"); es = g.entra("Espuma", val=.6, factor=True, panel="Agua")
    rf = g.entra("Reflejo", val=.28, factor=True, panel="Agua"); de = g.entra("Destellos", val=.6, factor=True, panel="Agua")
    u1 = g.vm("ADD", e["C"], g.vec(fa, g.por(fa, .35), 0)); w = g.vm("SCALE", g.vm("SUBTRACT", g.ruido(u1, .7, color=True), .5), esc=.35)
    c, v = muestrea(g, e, "mar", 3.2, uv=g.vm("ADD", u1, w))
    t2, _ = g.tex("mar.jpg", g.vm("SCALE", g.gira(g.vm("ADD", e["C"], g.vec(g.por(fa, -.6), g.por(fa, .5), 0)), 1.1), esc=1 / 5.1)); r2 = g.rgb(t2)
    fondo = g.mezcla(g.rampa(g.ruido(e["C"], .28), .4, .62), e["Medio"], e["Oscuro"]); c = g.mezcla(g.por(g.resta(1, g.rampa(v, .45, .8)), .45), c, fondo)
    esp = g.m("MAXIMUM", g.rampa(v, .72, .9), g.por(g.rampa(r2[0], .42, .66), .6)); c = g.mezcla(g.por(esp, es), c, e["Claro"])
    l = ilumina(g, e, c, v, .7)
    on = g.n("ShaderNodeBump"); g.con(.35, on.inputs["Strength"]); g.con(g.m("DIVIDE", .06, e["Escala"]), on.inputs["Distance"])
    g.con(g.suma(g.ruido(g.vm("MULTIPLY", u1, (1, 2.4, 1)), 2.6), g.por(e["At"], g.por(e["Pe"], .5))), on.inputs["Height"])
    fr = g.n("ShaderNodeFresnel"); g.con(1.33, fr.inputs[0]); g.con(on.outputs[0], fr.inputs["Normal"])
    gl = g.n("ShaderNodeBsdfGlossy"); g.con(.08, gl.inputs["Roughness"]); g.con(on.outputs[0], gl.inputs["Normal"]); g.con((.8, .93, 1, 1), gl.inputs["Color"])
    mx = g.n("ShaderNodeMixShader"); g.con(g.por(g.m("MINIMUM", fr.outputs[0], .6), g.por(rf, 1.6)), mx.inputs[0]); g.con(l["Sombreado"], mx.inputs[1]); g.con(gl.outputs[0], mx.inputs[2])
    # destellos: estrellas pequeñas y repartidas, solo al sol
    vo = g.n("ShaderNodeTexVoronoi"); g.con(g.vm("ADD", g.vm("MULTIPLY", e["UV"], (1, 1.9, 1)), g.vec(g.por(fa, .5), 0, 0)), vo.inputs["Vector"]); g.con(9, vo.inputs["Scale"])
    ch = g.por(g.m("LESS_THAN", vo.outputs["Distance"], g.por(.13, g.rampa(g.ruido(e["UV"], 1.1), .45, .7))), g.por(l["Luz"], de))
    em = g.n("ShaderNodeEmission"); g.con((1, 1, .96, 1), em.inputs[0]); m2 = g.n("ShaderNodeMixShader"); g.con(ch, m2.inputs[0]); g.con(mx.outputs[0], m2.inputs[1]); g.con(em.outputs[0], m2.inputs[2])
    g.sale(Superficie=("S", m2.outputs[0])); return g.t


def t_charco():
    """Asfalto mojado: charcos con forma irregular que reflejan la escena."""
    g = G("MP · Charco en asfalto"); e = comun(g, colores=("#D8B9AE", "#7C7A98", "#3C4066"), original=.35, trazo=(.3, 0, .1, 3), relieve=.4, sombra="#98A2E4", vr=.3, viv=1.25, cla=1.25)
    ag = g.entra("Cantidad de agua", val=.5, factor=True, panel="Agua"); fo = g.entra("Color del agua", "C", val="#2E5FA8", panel="Agua")
    c, v = muestrea(g, e, "asfalto", 1.6); n = g.suma(g.ruido(e["UV"], .55), g.por(g.resta(g.ruido(e["C"], 5), .5), .07)); u = g.rampa(ag, 0, 1, .75, .3, suave=False)
    moj = g.rampa(n, g.resta(u, .05), u); k = g.m("GREATER_THAN", n, u); c = g.vm("SCALE", c, esc=g.rampa(moj, 0, 1, 1, .55))
    l = ilumina(g, e, c, v, .8); on = g.n("ShaderNodeBump"); g.con(.05, on.inputs["Strength"]); g.con(g.ruido(e["UV"], 5), on.inputs["Height"]); g.con(g.m("DIVIDE", .05, e["Escala"]), on.inputs["Distance"])
    gl = g.n("ShaderNodeBsdfGlossy"); g.con(.02, gl.inputs["Roughness"]); g.con(on.outputs[0], gl.inputs["Normal"]); g.con((.86, .93, 1, 1), gl.inputs["Color"])
    em = g.n("ShaderNodeEmission"); g.con(g.mezcla(.5, c, fo), em.inputs[0]); a = g.n("ShaderNodeMixShader"); g.con(.78, a.inputs[0]); g.con(em.outputs[0], a.inputs[1]); g.con(gl.outputs[0], a.inputs[2])
    mx = g.n("ShaderNodeMixShader"); g.con(k, mx.inputs[0]); g.con(l["Sombreado"], mx.inputs[1]); g.con(a.outputs[0], mx.inputs[2]); g.sale(Superficie=("S", mx.outputs[0])); return g.t


def cielo_color(g, az, el, P):
    """Color del cielo pintado para un acimut (vueltas) y una elevación (0 horizonte, 1 cenit)."""
    cen, hor = g.entra("Azul de arriba", "C", val="#0A4FC4"), g.entra("Azul del horizonte", "C", val="#8FDDF5"); nu, sn = g.entra("Color de las nubes", "C", val="#FFFFFF"), g.entra("Sombra de las nubes", "C", val="#A9C3EE")
    cn = g.entra("Nubes", val=1, factor=True); pas = g.entra("Manchas de color", val=0, factor=True, desc="Rosa, lila y amarillo dentro de las nubes, como en el molino")
    gg = g.grupo(B["global"]); pe = g.m("ADD", P, gg["Pincelada"], clamp=True)
    t = g.grupo(B["trazos"], UV=g.vec(g.por(az, 6), g.por(el, 1.6), 0), Tamaño=.1, Ángulo=.12, Variación=.22, Proporción=2.4, Cobertura=pe, Fila=0, Filas=2)
    p = g.xyz(t["Centro"]); a, h = g.m("DIVIDE", p[0], 6), g.m("DIVIDE", p[1], 1.6)
    # la foto cubre media vuelta y se repite en espejo; recorta su base, donde las nubes tocan el horizonte
    u = g.m("PINGPONG", g.por(a, 2), 1); vv = g.suma(.10, g.por(h, 1.35))
    c, _ = g.tex("cielo.jpg", g.vec(u, g.m("MINIMUM", g.m("MAXIMUM", vv, .02), .985), 0), "EXTEND"); q = g.rgb(c)
    gr = g.mezcla(g.rampa(h, -.03, .46), hor, cen); bl = g.m("DIVIDE", q[0], g.m("MAXIMUM", q[2], .01))
    k = g.por(g.por(g.rampa(bl, .16, .42), g.por(g.rampa(vv, .985, .85), g.rampa(h, .0, .07))), cn)
    lum = g.n("ShaderNodeRGBToBW"); g.con(c, lum.inputs[0]); nube = g.mezcla(g.rampa(lum.outputs[0], .42, .82), sn, nu)
    n = g.ruido(g.vec(g.por(a, 30), g.por(h, 9), 0), .8, color=True); n = g.rgb(n)
    ca = g.mezcla(g.rampa(n[0], .48, .56), "#FFB7B0", "#C9A6F5"); ca = g.mezcla(g.rampa(n[1], .54, .6), ca, "#FFE27A"); ca = g.mezcla(g.rampa(n[2], .58, .64), ca, "#8FE9DA")
    nube = g.mezcla(g.por(pas, g.rampa(g.m("ABSOLUTE", g.resta(n[1], .5)), .02, .1, .25, .8)), nube, g.mezcla(.35, ca, nube)); c = g.mezcla(k, gr, nube)
    az_ = g.por(g.resta(t["Azar"], .5), pe); c = g.hsv(c, g.suma(.5, g.por(az_, .03)), 1, g.suma(1, g.por(az_, .18)))
    return g.vm("SCALE", c, esc=g.suma(1, g.por(g.por(g.resta(t["Altura"], .55), t["Máscara"]), .16)))


def t_telon():
    g = G("MP · Telón de cielo"); P = g.entra("Pincelada", val=0, factor=True); co = g.n("ShaderNodeTexCoord"); q = g.xyz(co.outputs["UV"])
    c = cielo_color(g, g.por(q[0], .5), g.por(q[1], .66), P); em = g.n("ShaderNodeEmission"); g.con(c, em.inputs[0]); g.sale(Superficie=("S", em.outputs[0])); return g.t


def t_cinta():
    """Pincelada suelta de colores (las del cielo del molino): sirve sobre una cinta de malla con UV a lo largo."""
    g = G("MP · Cinta de viento"); P = g.entra("Pincelada", val=1, factor=True); cs = [g.entra(f"Color {i + 1}", "C", val=c) for i, c in enumerate(("#FF4F7B", "#FF9E8A", "#FFD95A", "#6FE3CF"))]
    co = g.n("ShaderNodeTexCoord"); uv = co.outputs["UV"]; q = g.xyz(uv); n = g.ruido(g.vm("MULTIPLY", uv, (3, 26, 1)), 1.2)
    x = g.suma(q[0], g.por(g.resta(n, .5), g.por(P, .3))); c = cs[0]
    for i, b in enumerate((.25, .5, .75)): c = g.mezcla(g.rampa(x, b - .06, b + .06), c, cs[i + 1])
    c = g.hsv(c, .5, 1, g.suma(1, g.por(g.resta(n, .5), g.por(P, .7)))); bor = g.por(g.por(q[0], g.resta(1, q[0])), 4); an = g.por(g.por(q[1], g.resta(1, q[1])), 4)
    a = g.m("GREATER_THAN", g.por(g.m("POWER", bor, .4), g.m("POWER", an, .45)), g.suma(.22, g.por(g.por(n, P), .75)))
    em = g.n("ShaderNodeEmission"); g.con(c, em.inputs[0]); g.sale(Superficie=("S", con_alfa(g, em.outputs[0], a))); return g.t


def mundo(nombre, desc, cat, **v):
    """Cielo para toda la escena. La cámara y los reflejos ven el cielo; la luz ambiente se regula aparte."""
    gr = bpy.data.node_groups.get("MP · Cielo")
    if not gr:
        g = G("MP · Cielo"); P = g.entra("Pincelada", val=0, factor=True); am = g.entra("Luz ambiente", val=.12, lo=0, hi=5, desc="Baja para que el corte luz/sombra quede limpio"); gi = g.entra("Giro", val=0, desc="Vueltas: 0,5 = media vuelta")
        co = g.n("ShaderNodeTexCoord"); q = g.xyz(co.outputs["Generated"]); az = g.suma(g.suma(g.m("DIVIDE", g.m("ARCTAN2", q[1], q[0]), 2 * math.pi), .5), gi)
        c = cielo_color(g, az, g.m("DIVIDE", g.m("ARCSINE", q[2]), math.pi / 2), P)
        lp = g.n("ShaderNodeLightPath"); ve = g.m("MAXIMUM", lp.outputs["Is Camera Ray"], lp.outputs["Is Glossy Ray"])
        bg = g.n("ShaderNodeBackground"); g.con(c, bg.inputs[0]); g.con(g.mezcla(ve, am, 1.0, "FLOAT"), bg.inputs[1]); g.sale(Fondo=("S", bg.outputs[0])); gr = g.t
    w = bpy.data.worlds.new(nombre); w.use_nodes = True; k = G(arbol=w.node_tree); nd = k.n("ShaderNodeGroup", node_tree=gr, name="Controles"); o = k.n("ShaderNodeOutputWorld"); k.t.links.new(nd.outputs[0], o.inputs[0])
    nd.location = (0, 0); nd.width = 260; o.location = (340, 0); poner(nd, v); marca(w, desc, cat); return w


def poner(nd, valores):
    for k, x in valores.items():
        s = nd.inputs[k.replace("_", " ")]; s.default_value = lin(x) if isinstance(x, str) else x


def marca(ob, desc, cat):
    ob.asset_mark(); a = ob.asset_data; a.description = desc; a.catalog_id = CATS[cat]; a.author = "materiales pintados"
    for t in ("pintado", "anime", "óleo", "EEVEE"): a.tags.new(t)


def material(nombre, grupo, cat, desc, forma="cubo", color=None, **v):
    m = bpy.data.materials.new(nombre); m.use_nodes = True; k = G(arbol=m.node_tree); nd = k.n("ShaderNodeGroup", node_tree=grupo, name="Controles", label=nombre); o = k.n("ShaderNodeOutputMaterial")
    nd.location = (0, 0); nd.width = 280; o.location = (380, 0); k.t.links.new(nd.outputs[0], o.inputs["Surface"])
    if "Desplazamiento" in nd.outputs: k.t.links.new(nd.outputs["Desplazamiento"], o.inputs["Displacement"]); m.displacement_method = "BOTH"
    poner(nd, v); m.surface_render_method = "DITHERED"; m.diffuse_color = lin(color or v.get("Color_medio") or v.get("Color_A") or "#888888"); m["forma"] = forma; m.use_backface_culling = "Borde de hojas" in nd.inputs; marca(m, desc, cat); return m


def pal(cl, me, os_): return {"Color_claro": cl, "Color_medio": me, "Color_oscuro": os_}


def catalogos(carpeta):
    ids = {f: str(uuid.uuid5(uuid.NAMESPACE_URL, "materiales-pintados/" + f)) for f in FAMILIAS + ("Cielos (World)",)}
    with open(os.path.join(carpeta, "blender_assets.cats.txt"), "w") as f:
        f.write("VERSION 1\n\n" + "".join(f"{u}:{RAIZ}/{n}:{RAIZ}-{n}\n" for n, u in ids.items())
                + "".join(f"{uuid.uuid5(uuid.NAMESPACE_URL, 'objetos-calle/' + n)}:Objetos de calle/{n}:Objetos de calle-{n}\n" for n in ("Plantas", "Árboles", "Tejas", "Arquitectura"))
                + "".join(f"{uuid.uuid5(uuid.NAMESPACE_URL, 'paleta-pintada/' + n)}:Paleta pintada/{n}:Paleta pintada-{n}\n" for n in ("Obra", "Tejas", "Hojas", "Flores")))
    return ids


def crear():
    B.update(comunes()); N, A, W, P = FAMILIAS
    # --- naturaleza
    fo = superficie("Follaje", "follaje", 1.5, ("#D9F23C", "#5FB52E", "#0F5A4B"), original=.15, trazo=(.2, 60, .8, 1.9), relieve=.5, tl=.35, vr=.55, volumen=(.22, 1.5), hojas=True)
    for n, d, c, x in (("Follaje lima", "Copa a pleno sol, lima y verde fresco", ("#E3F63E", "#86CC2B", "#1E7A48"), {}),
                       ("Follaje verde profundo", "Copa densa de verde con huecos azulados", ("#A6DC3A", "#2F8F3A", "#0B4A50"), {}),
                       ("Follaje naranja", "Arce de otoño", ("#FFA62E", "#F4591A", "#9C2412"), {"Color_original": 0, "Color_de_sombra": "#B58AC4"}),
                       ("Follaje dorado", "Copa amarilla de otoño", ("#FFE94D", "#FFB61E", "#C9661A"), {"Color_original": 0, "Color_de_sombra": "#C09AC0"})):
        material(n, fo, N, d, "copa", **pal(*c), **x)
    fl = superficie("Copa en flor", "floracion", 1.3, ("#FFFFFF", "#F6EFE6", "#A9A6CC"), original=.2, trazo=(.16, 30, .9, 1.7), relieve=.45, sombra="#B3B8E8", tl=.4, vr=.2, volumen=(.22, 1.6), hojas=True, vel=.4)
    material("Copa en flor blanca", fl, N, "Árbol de flores blancas con sombras lavanda", "copa", **pal("#FFFFFF", "#FAF3E4", "#A9B0DC"))
    material("Copa en flor rosa", fl, N, "Cerezo rosa", "copa", **pal("#FFE3E6", "#FFA3B4", "#C4628F"), Color_original=0, Color_de_sombra="#C39BDC")
    en = superficie("Enredadera", "enredadera", 1.6, ("#D9F23C", "#5FB52E", "#0F5A4B"), original=1, trazo=(.15, 60, .8, 1.8), relieve=.55, tl=.2, vr=.45)
    material("Enredadera florida", en, N, "Muro de hiedra con flores rosas", color="#5FB52E")
    hi = superficie("Hierba", "hierba", 1.8, ("#F0EE8C", "#7DBE2E", "#0E5560"), original=.45, trazo=(.3, 78, .1, 3.4), relieve=.7, vr=.5, rt=1)
    material("Hierba al óleo", hi, N, "Ladera de hierba con pinceladas hacia arriba", "suelo", color="#7DBE2E", Pincelada=.6)
    pr = superficie("Pradera", "pradera", 2.4, ("#F0EE8C", "#7DBE2E", "#0E5560"), original=1, trazo=(.2, 70, .35, 2.2), relieve=.5, vr=.4, viv=1.25, cla=1.08)
    material("Pradera de flores", pr, N, "Campo de flores silvestres multicolor", "suelo", color="#B5D336", Pincelada=.35)
    co = superficie("Corteza", "corteza", 1.1, ("#F2B45E", "#A8662F", "#3A1F2E"), original=.35, trazo=(.3, 88, .06, 3.4), relieve=1, altura=.075, rt=1)
    material("Corteza soleada", co, N, "Tronco caramelo con grietas ciruela y sol entre hojas", "tronco", **pal("#F2B45E", "#A8662F", "#3A1F2E"), Sol_entre_hojas=1)
    ro = superficie("Roca con musgo", "roca_musgo", 1.7, ("#E9E2D0", "#8F86A0", "#2C3350"), original=.85, trazo=(.24, 20, .4, 2), relieve=1, altura=.14, rt=1, viv=1.45, cla=1.3)
    material("Roca con musgo", ro, N, "Piedra vieja con musgo lima", color="#8F8A7A")
    material("Roca de acantilado", ro, N, "Roca azul y violeta con verdes, a espátula", **pal("#C9D6A8", "#5E6FA8", "#16264F"), Color_original=.15, Pincelada=.8)
    material("Hojas sueltas", t_tarjeta("Hojas sueltas", 2, ("#DDF542", "#7CC92E", "#1F7A46")), N, "Tarjeta con un ramillete recortado: repártela para hacer árboles; cada copia cambia", "tarjetas", **pal("#DDF542", "#7CC92E", "#1F7A46"))
    material("Flores sueltas", t_tarjeta("Flores sueltas", 3, ("#FFF1F4", "#FF9CC0", "#D9487F")), N, "Tarjeta con una flor recortada; cada copia cambia de forma y tono", "tarjetas", **pal("#FFF1F4", "#FF8FB8", "#D9487F"), Diferencia_entre_copias=1.0)
    # --- arquitectura
    ye = superficie("Yeso", "yeso", 2.2, ("#EE7257", "#D9492F", "#A62F2C"), med=(.78, .97), trazo=(.32, 15, .3, 2.2), relieve=.3, vr=.2, rt=.35)
    for n, d, c, s in (("Yeso rojo teja", "Fachada roja de la calle colonial", ("#EE6F52", "#DB4B31", "#A8302B"), "#9C82CC"), ("Yeso amarillo sol", "Fachada amarilla", ("#FFD24A", "#F8B51E", "#D98A17"), "#B39AC0"),
                       ("Yeso crema", "Muro crema envejecido", ("#FFF1D0", "#F6DFB2", "#C9A878"), "#9FA3D8"), ("Yeso cal blanca", "Pared encalada con sombras azules", ("#FFFDF5", "#FAF3E3", "#D8CDBB"), "#93A6E0"),
                       ("Yeso turquesa", "Fachada marinera", ("#5FD6C4", "#27B0A6", "#137A83"), "#8E8FD6")):
        material(n, ye, A, d, **pal(*c), Color_de_sombra=s, Sol_entre_hojas=.8 if n in ("Yeso rojo teja", "Yeso cal blanca") else 0)
    te = superficie("Teja", "teja", 1.6, ("#FF9A5C", "#E0522B", "#5B1E2C"), original=1, trazo=(.16, 90, .06, 2.6), relieve=1, altura=.12, sombra="#9C82CC", vr=.2, rt=1, viv=1.12, cla=1.15)
    material("Teja de barro", te, A, "Tejado mediterráneo naranja y salmón", color="#E0522B", Pincelada=0)
    material("Teja azul", te, A, "Tejado azul de la casa del puerto", **pal("#7FB2F2", "#2F62C4", "#14244F"), Color_original=0)
    mp = t_madera_pintada()
    for n, d, c, x in (("Madera pintada azul", "Puertas y contraventanas azules", ("#4C9BEE", "#1E68C8", "#0C2F6B"), {"Giro_del_dibujo": R(90)}),
                       ("Madera pintada roja", "Puerta roja", ("#F4634A", "#D22F27", "#701420"), {"Giro_del_dibujo": R(90)}),
                       ("Madera pintada verde", "Portón verde oscuro", ("#3F9A6C", "#16694A", "#07322F"), {"Giro_del_dibujo": R(90), "Desgaste": .2}),
                       ("Madera pintada turquesa", "Tablas horizontales de la tienda de playa", ("#4FC7BC", "#1F958F", "#0C4C58"), {"Desgaste": .3})):
        material(n, mp, A, d, **pal(*c), **x)
    ta = superficie("Tablas", "tablas", 1.15, ("#F4C68C", "#C08650", "#54303A"), original=.1, trazo=(.34, 0, .04, 3.6), relieve=.6, vr=.3, rt=1)
    material("Madera oscura", ta, A, "Vigas y columnas de madera noble", **pal("#A5613A", "#66331F", "#2A1220"), Color_original=0, Brillo=.35)
    ad = superficie("Adoquín", "adoquin", 1.9, ("#F4DFC0", "#A79CB0", "#3D3550"), original=.8, trazo=(.2, 0, .3, 2), relieve=1, altura=.065, vr=.35, rt=1, viv=1.6, cla=1.35)
    material("Adoquín", ad, A, "Bloques de piedra arena, violeta y azul", "suelo", color="#B7A48E", Sol_entre_hojas=.6)
    asf = superficie("Asfalto", "asfalto", 1.5, ("#F0C9B4", "#8E88A6", "#444A72"), original=.25, trazo=(.32, 0, .1, 3), relieve=.4, sombra="#98A2E4", vr=.3, viv=1.25, cla=1.25)
    material("Asfalto soleado", asf, A, "Calle violeta y melocotón con sombras de árbol", "suelo", **pal("#EFC7B2", "#A0939F", "#555A80"), Sol_entre_hojas=1)
    material("Hierro forjado", t_liso("Hierro forjado", ("#4A5270", "#262B40", "#10121F"), trazo=(.1, 0, .3, 2.4), relieve=.3, brillo=.7), A, "Rejas y farolas: casi negro con reflejo azulado", **pal("#4A5270", "#262B40", "#10121F"))
    # --- agua y cielo
    ma = t_mar()
    material("Mar turquesa", ma, W, "Agua tropical con espuma, reflejo y destellos", "agua", **pal("#F2FFFB", "#22CFCB", "#1187D8"))
    material("Mar profundo", ma, W, "Mar abierto azul cobalto", "agua", **pal("#DDF3FF", "#1E7FD6", "#0A3C9C"), Color_original=.1, Espuma=.35, Pincelada=.5)
    material("Charco en asfalto", t_charco(), W, "Calle mojada que refleja la escena (activa Raytracing en EEVEE)", "suelo", color="#5E77A8")
    nu = superficie("Nube", "nube", 2.0, ("#FFFFFF", "#F4F4FB", "#A9BFEE"), original=.1, trazo=(.34, 20, .5, 2), relieve=.35, sombra="#A6BCF2", tl=.6, vr=.08, volumen=(.42, 1.15), rt=.4, vel=.25)
    material("Nube cúmulo", nu, W, "Nube blanca con volumen y sombra azul", "nube", **pal("#FFFFFF", "#F8F9FF", "#C3D3F6"), Color_de_sombra="#A4BEF4")
    material("Nube pastel", nu, W, "Nube de gouache con rosa, lila y amarillo", "nube", **pal("#FFF8DC", "#FFC9C2", "#B79CF0"), Pincelada=.9, Variación_de_color=1.0, Color_de_sombra="#C2B2F2")
    material("Telón de cielo", t_telon(), W, "Fondo para un plano con UV: cielo azul con cúmulos", "telon", color="#2C86E0")
    material("Cinta de viento", t_cinta(), W, "Pincelada de colores suelta en el aire; UV a lo largo", "cinta", color="#FF8FA0")
    # --- playa y objetos
    ar = superficie("Arena", "arena", 1.7, ("#FFEFC4", "#F6CE86", "#D09A5E"), original=.4, trazo=(.3, 12, .1, 3.2), relieve=.45, sombra="#B9A2D8", vr=.2)
    material("Arena dorada", ar, P, "Arena de playa con ondas de viento", "suelo", **pal("#FFF0C8", "#F8D28A", "#D9A062"))
    material("Tablas de muelle", ta, P, "Entarimado cálido del paseo marítimo", "suelo", **pal("#F6CB94", "#C98F58", "#5A3340"), Sol_entre_hojas=.35)
    ry = t_rayas()
    for n, d, c in (("Toldo amarillo", "Rayas amarillas y blancas", "#FFBE1A"), ("Toldo rojo", "Rayas rojas y blancas", "#EF3E36"), ("Toldo turquesa", "Rayas turquesa y blancas", "#17A9B8")):
        material(n, ry, P, d, "toldo", Color_A=c)
    material("Letrero pintado", mp, P, "Letrero lila azulado con pintura gastada", **pal("#A9B9F2", "#7086CF", "#39447E"), Desgaste=.6)
    material("Pizarra", t_pizarra(), P, "Pizarra azul con polvo de tiza", **pal("#3D6E9E", "#1F4470", "#142C4D"))
    li = t_liso("Barro cocido", ("#F2935A", "#CF6236", "#7A3029"), trazo=(.14, 0, .1, 3), relieve=.35, sombra="#A886C8", vr=.35)
    material("Terracota", li, P, "Macetas de barro", "maceta", **pal("#F59A62", "#D2673A", "#83352B"))
    material("Tabla de surf", t_surf(), P, "Turquesa, coral y amarillo con una flor", "surf", color="#19B7C9")
    material("Pelota de playa", t_gajos(), P, "Seis gajos de colores", "pelota", color="#FF4B3E")
    es = t_liso("Esmalte", ("#FF9CC4", "#F9558F", "#B92B70"), trazo=(.12, 20, .3, 2.2), relieve=.2, brillo=1.0, vr=.05, sombra="#B08AE0")
    for n, c in (("Esmalte rosa", ("#FF9CC4", "#F9558F", "#B92B70")), ("Esmalte lima", ("#E2F75A", "#A5D82A", "#4C9A33")), ("Esmalte coral", ("#FFA184", "#FF6242", "#BE2F3A"))):
        material(n, es, P, "Plástico o esmalte brillante para juguetes, chanclas y boyas", "pelota", **pal(*c))
    C = "Cielos (World)"
    mundo("Cielo de verano", "Azul cobalto con cúmulos blancos", C)
    mundo("Cielo de gouache", "Cielo pintado con nubes rosa, lila y amarillo", C, Pincelada=1.0, Manchas_de_color=1.0, Azul_de_arriba="#1E7BE0", Azul_del_horizonte="#BFE6F7", Sombra_de_las_nubes="#CDB9F2")


def main():
    global CATS
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []; sal = os.path.abspath(a[a.index("--salida") + 1]) if "--salida" in a else os.path.join(AQUI, "Materiales_pintados.blend")
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.preferences.filepaths.save_version = 0
    CATS = catalogos(os.path.dirname(sal)); crear()
    for im in bpy.data.images:
        if im.filepath: im.pack()
    for m in bpy.data.materials: m.use_fake_user = True
    bpy.ops.wm.save_as_mainfile(filepath=sal, compress=True)
    print(f"LISTO {len(bpy.data.materials)} materiales, {len(bpy.data.worlds)} cielos, {len(bpy.data.node_groups)} grupos -> {sal}")


main()
