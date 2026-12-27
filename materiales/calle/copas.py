"""Recrea las copas de colores vistas desde abajo (reference/f4a09874….jpg): hojas y flores 3D con los tonos medidos, viento y pétalos.

    python3 -I copas_medir.py    (una vez: dónde hay hojas y en qué tono)
    blender -b --factory-startup -P copas.py -- --salida copas.png [--blend Copas_de_colores.blend] [--ancho 1472] [--muestras 64] [--cuadro 1] [--sin petalos,ramas]
"""
import json, math, os, random, sys
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [AQUI, os.path.join(os.path.dirname(AQUI), "paletas")]
import comun
CENIT = (400, 430); comun.camara(736, 1104, 720, 368, 552, 0)
from comun import *
import gama
from cielo import cielo
from plantas import camino
from viento import viento, pon_grupo, grupo_petalos

A = sys.argv[sys.argv.index("--") + 1:]
def arg(k, d=None): return A[A.index("--" + k) + 1] if "--" + k in A else d
SIN = (arg("sin") or "").split(","); D = json.load(open(os.path.join(AQUI, "copas_muestras.json"))); OJO = 1.5


def Q(x, y, h, _=None):
    """Píxel de la referencia y altura sobre la cámara -> mundo. La cámara mira al cenit: X a la derecha, Y hacia abajo del cuadro."""
    return Vector(((x - CENIT[0]) / F * h, (y - CENIT[1]) / F * h, h + OJO))


def forma(n):
    """Contornos de radio 1 (ángulo en grados, radio)."""
    if n == "arce": p = [(90, 1), (72, .52), (52, .60), (38, .92), (20, .50), (0, .52), (-22, .66), (-50, .34), (-90, .30), (-130, .34), (-158, .66), (180, .52), (160, .50), (142, .92), (128, .60), (108, .52)]
    elif n == "trebol": p = [(90, 1), (68, .82), (52, .50), (34, .80), (15, .92), (-6, .74), (-32, .40), (-90, .34), (-148, .40), (186, .74), (165, .92), (146, .80), (128, .50), (112, .82)]
    elif n == "flor": p = [(90 + 72 * i + a, r) for i in range(5) for a, r in ((-20, .86), (0, .98), (20, .86), (36, .40))]
    return [(math.cos(R(a)) * r, math.sin(R(a)) * r) for a, r in p]
FORMAS = {n: forma(n) for n in ("arce", "trebol", "flor")}


def plana(m, p, r, giro, nor, f, mt, tono, copa=.18):
    """Hoja lobulada o flor de una pieza: abanico alrededor del centro, algo cóncavo."""
    n = Vector(nor).normalized(); a = n.orthogonal().normalized(); b = n.cross(a); c, s = math.cos(giro), math.sin(giro); u, v = a * c + b * s, b * c - a * s; i = m._m(mt); k = len(m.v); L = FORMAS[f]; m.v.append(Vector(p)); m.t.append(tono); m.fx[k] = .7
    for j, (x, y) in enumerate(L): m.fx[len(m.v)] = 1.0; m.v.append(p + (u * x + v * y) * r + n * r * copa * (x * x + y * y)); m.t.append(tono)
    N = len(L)
    for j in range(N): q = (j + 1) % N; m.cara([k, k + 1 + j, k + 1 + q], i, [(.5, .5), (.5 + L[j][0] / 2, .5 + L[j][1] / 2), (.5 + L[q][0] / 2, .5 + L[q][1] / 2)])


BASE = {"verde": "Follaje lima", "naranja": "Arce naranja", "blanco": "Flor blanca", "rosa": "Flor de cerezo", "amarillo": "Otoño amarillo", "cerca": "Follaje fresco"}; NOMBRE = {"verde": "Verde", "naranja": "Arce", "blanco": "Blanco", "rosa": "Rosa", "amarillo": "Amarillo", "cerca": "Hoja cercana"}
ALT = {"verde": 10.5, "naranja": 9.0, "blanco": 11.0, "rosa": 13.0, "amarillo": 14.0, "cerca": 3.6}


def tonos(fam):
    """Un material de la gama por cada tono medido de la familia."""
    o = []
    for i, c in enumerate(D["familias"][fam]["colores"]): n = f"{NOMBRE[fam]} tono {i + 1}"; comun.EXTRA[n] = gama.material; gama.material(n, c, BASE[fam], Fuerza_del_trasluz=0.0, Variacion=.16 if fam == "blanco" else .24, Nervios=.35 if fam == "cerca" else 0.0, Brillo=.10); o.append(n)
    return o


def altura(fam, x, y):
    """Los árboles de la izquierda y el verde oscuro están más bajos que la copa lima central."""
    h = ALT[fam]
    if fam == "verde": h = 8.2 if (y < 575 and x < 260) else 6.6 if (x < 120 and 575 < y < 1000) else 6.2 if y < 340 else 15 if (y > 965 and x > 105) else h
    if fam == "blanco" and y < 165: h = 13.0
    return h


def hojas():
    for fam, d in D["familias"].items():
        mt = tonos(fam); rr = random.Random(len(fam)); g = {}; k = len(mt) - 1
        for x, y, t, lv, capa in d["hojas"]:
            h = altura(fam, x, y); z = h - .35 * capa - .25 * lv / max(1, k) + rr.uniform(-.25, .25); m = g.setdefault(round(h, 1), Malla(f"{NOMBRE[fam]} copa {h:g} m")); r = t / F * z * .56 * rr.uniform(.82, 1.18); p = Q(x, y, z); lv = max(0, min(k, lv + (rr.random() < .10) - (rr.random() < .10)))
            if fam == "cerca": a = R(90) + rr.gauss(0, .55); v = Vector((math.cos(a), math.sin(a), rr.uniform(-.25, .1))); m.hoja(p - v * r, v, Vector((rr.gauss(0, .3), rr.gauss(0, .3), -1)), r * 2.1, r * 1.45, mt[lv], "corazon", rr.uniform(-.2, .6), .18, rr.random(), 7, 2); continue
            nor = Vector((rr.gauss(0, .30), rr.gauss(0, .30), -1)); f = "arce" if fam == "naranja" else "trebol" if fam in ("verde", "amarillo") else "flor"; plana(m, p, r, rr.uniform(0, 6.3), nor, f, mt[lv], rr.random())
        for m in g.values(): o = m.hecho(); viento(o, .16, .08 if fam != "cerca" else .06, 11.0)


# --- madera: trazos (x, y, ancho en px) sobre la referencia; se suavizan y se llevan a su altura
TRONCOS = [("Tronco del árbol lima", 9.7, 4.2, [(4, 1175, 106), (52, 1080, 92), (90, 1000, 80), (116, 940, 66), (133, 900, 58), (150, 860, 52), (173, 800, 42), (196, 757, 37), (222, 722, 34), (244, 698, 31), (272, 670, 21), (291, 645, 15)]),
           ("Tronco izquierdo", 7.4, 5.6, [(-30, 610, 62), (20, 514, 46), (30, 457, 38), (48, 411, 33), (68, 389, 29), (84, 381, 20)]), ("Tronco izquierdo bajo", 7.3, 6.0, [(10, 560, 40), (45, 528, 30), (72, 500, 26), (90, 470, 21), (92, 448, 16), (85, 405, 9)]),
           ("Tronco pálido", 5.6, 4.6, [(-40, 62, 58), (30, 62, 46), (75, 78, 43), (120, 108, 38), (170, 145, 34), (215, 180, 27), (260, 188, 17), (312, 186, 10)]), ("Tronco pálido alto", 5.0, 4.8, [(-20, -5, 24), (25, 18, 23), (58, 52, 22)]),
           ("Tronco del árbol blanco", 9.9, 5.0, [(860, 433, 124), (790, 431, 106), (736, 430, 94), (690, 428, 74), (650, 427, 62), (600, 424, 50), (566, 418, 40)])]
OSC = [(9.5, [[(291, 652, 16), (294, 600, 10), (302, 560, 7), (314, 526, 3)], [(286, 648, 9), (262, 610, 6), (250, 570, 4), (238, 542, 2)], [(295, 652, 11), (330, 630, 8), (365, 600, 5), (396, 578, 2)], [(280, 656, 10), (302, 665, 10), (340, 680, 7), (390, 690, 5), (432, 700, 2)], [(276, 672, 9), (300, 700, 6), (312, 728, 2)], [(246, 682, 10), (264, 692, 11), (300, 735, 8), (345, 750, 5), (398, 766, 2)], [(238, 692, 13), (205, 685, 10), (180, 670, 8), (140, 665, 6), (92, 668, 2)], [(205, 690, 7), (203, 715, 5), (199, 742, 2)],
               [(196, 742, 10), (220, 758, 12), (245, 790, 10), (262, 820, 9), (262, 850, 9), (240, 865, 9), (205, 876, 10), (172, 905, 13), (146, 912, 14)], [(262, 852, 9), (310, 870, 7), (350, 900, 5), (388, 932, 2)], [(250, 868, 7), (290, 900, 5), (330, 930, 4), (368, 952, 2)], [(190, 760, 10), (150, 775, 7), (110, 785, 5), (66, 796, 2)], [(172, 790, 8), (140, 790, 6), (95, 815, 4), (56, 812, 2)], [(345, 750, 5), (372, 735, 3), (402, 742, 1.5)], [(294, 600, 5), (276, 580, 3), (262, 552, 1.5)], [(330, 630, 5), (352, 640, 3), (380, 634, 1.5)]]),
       (6.0, [[(166, 800, 18), (138, 814, 20), (100, 845, 17), (60, 880, 17), (20, 915, 17), (-15, 945, 17)], [(122, 862, 12), (95, 862, 10), (70, 874, 6)]]),
       (7.2, [[(66, 396, 16), (78, 382, 16), (90, 360, 13), (80, 330, 12), (50, 290, 11), (20, 250, 10), (-10, 222, 10)], [(84, 383, 15), (120, 365, 11), (165, 350, 7), (200, 335, 5), (244, 318, 2)], [(46, 396, 9), (25, 365, 7), (5, 330, 6), (-10, 296, 5)], [(92, 480, 13), (130, 485, 9), (165, 490, 7), (188, 488, 2)], [(115, 480, 6), (135, 465, 4), (152, 453, 2)], [(88, 445, 10), (65, 450, 8), (54, 453, 6)], [(24, 426, 7), (-10, 428, 5)]]),
       (12.0, [[(120, 345, 6), (121, 310, 5), (125, 270, 4), (135, 240, 3), (168, 208, 1.5)], [(124, 308, 4), (105, 290, 3), (88, 284, 1.5)], [(130, 300, 5), (170, 270, 4), (190, 250, 3), (202, 212, 1.5)], [(160, 352, 5), (195, 330, 4), (235, 320, 3), (258, 309, 1.5)], [(150, 280, 3), (152, 240, 2), (146, 215, 1.5)], [(180, 330, 4), (215, 350, 3), (245, 352, 1.5)]]),
       (5.4, [[(114, 104, 11), (122, 80, 11), (135, 55, 9), (155, 30, 6), (170, 5, 4)], [(135, 55, 6), (120, 30, 4), (118, 5, 2)], [(200, 168, 8), (214, 144, 7), (250, 125, 5), (292, 107, 2)], [(306, 187, 7), (340, 165, 5), (362, 138, 2)], [(312, 188, 8), (335, 215, 7), (365, 240, 5), (388, 256, 2)], [(272, 194, 9), (295, 225, 7), (316, 262, 3)], [(335, 215, 4), (350, 235, 3), (352, 262, 1.5)]]),
       (9.6, [[(250, -10, 9), (290, 40, 9), (335, 75, 8), (375, 105, 6), (420, 140, 5), (472, 166, 2)], [(296, -14, 11), (350, 25, 10), (400, 55, 8), (450, 85, 6), (505, 112, 3)], [(350, 88, 5), (378, 130, 4), (396, 176, 2)], [(290, 40, 5), (300, 80, 4), (330, 108, 2)], [(480, 10, 5), (520, 25, 3), (560, 20, 2)]]),
       (9.8, [[(562, 408, 17), (530, 365, 12), (490, 330, 9), (445, 311, 7), (426, 304, 3)], [(560, 402, 11), (520, 388, 8), (470, 370, 6), (408, 349, 2)], [(566, 402, 12), (570, 350, 9), (568, 310, 7), (575, 270, 5), (592, 238, 2)], [(568, 322, 5), (545, 285, 4), (528, 256, 2)], [(600, 408, 9), (612, 370, 6), (605, 345, 4), (628, 332, 2)], [(584, 406, 8), (592, 375, 5), (590, 336, 2)], [(560, 430, 14), (520, 450, 10), (470, 470, 7), (430, 495, 5), (406, 501, 2)], [(563, 438, 12), (545, 475, 9), (520, 505, 6), (498, 548, 2)], [(584, 444, 13), (592, 490, 10), (608, 530, 8), (620, 565, 6), (643, 592, 2)], [(596, 515, 5), (580, 560, 4), (571, 594, 2)], [(632, 455, 10), (645, 490, 7), (642, 532, 3)], [(640, 468, 8), (670, 500, 6), (700, 520, 4), (738, 542, 2)], [(556, 428, 8), (520, 425, 6), (480, 430, 4), (436, 446, 2)], [(490, 330, 5), (470, 345, 3), (440, 340, 1.5)], [(520, 450, 5), (505, 430, 3), (478, 412, 1.5)], [(590, 480, 5), (560, 500, 3), (548, 530, 1.5)]]),
       (7.9, [[(760, 912, 36), (740, 885, 32), (715, 845, 24), (680, 805, 15), (645, 775, 10), (600, 770, 6), (552, 765, 2)], [(755, 912, 24), (700, 885, 16), (650, 870, 11), (600, 858, 7), (555, 850, 2)], [(708, 842, 16), (695, 790, 11), (680, 750, 8), (640, 705, 5), (622, 676, 2)], [(713, 836, 12), (712, 770, 8), (727, 732, 3)], [(765, 1085, 34), (736, 1050, 30), (705, 1010, 22), (665, 975, 15), (620, 950, 9), (580, 935, 6), (556, 924, 2)], [(712, 1015, 14), (700, 960, 9), (690, 930, 3)], [(760, 1092, 18), (690, 1065, 11), (640, 1050, 8), (588, 1024, 2)], [(645, 775, 6), (625, 750, 4), (598, 742, 2)], [(650, 870, 6), (640, 842, 4), (612, 826, 2)], [(665, 975, 7), (628, 985, 4), (590, 978, 2)]]),
       (13.5, [[(395, 1115, 6), (395, 1060, 5), (398, 1018, 2)], [(395, 1078, 4), (430, 1050, 2)], [(395, 1090, 4), (362, 1062, 2)]])]
AZUL = [[(256, 1120, 20), (252, 1060, 15), (250, 1000, 9), (249, 962, 3)], [(250, 1070, 11), (215, 1040, 8), (180, 1015, 5), (148, 998, 2)], [(260, 1058, 11), (280, 1010, 7), (300, 970, 4), (322, 958, 2)], [(250, 990, 6), (268, 950, 4), (264, 926, 2)], [(215, 1040, 4), (205, 1010, 3), (190, 985, 1.5)], [(284, 1002, 4), (276, 965, 2), (292, 938, 1.5)]]


def trazo(m, pts, h0, h1, mt, seg=8, ruido=0.0, r=1, n=8):
    """Tubo que sigue un trazo en píxeles; la altura va de h0 (inicio) a h1 (fin)."""
    c = camino([(x, y, w) for x, y, w in pts], n); N = len(c) - 1; rr = random.Random(r); P3, ra = [], []
    for i, q in enumerate(c): h = h0 + (h1 - h0) * i / N; P3.append(Q(q.x, q.y, h)); ra.append(max(.3, q.z) / F * h / 2 * (1 + rr.uniform(-ruido, ruido)))
    m.tubo(P3, ra, mt, seg, .5)


def corteza(n, sombra, medio, sol, claro):
    """Corteza a manchas: placas alargadas a lo largo del tronco y sol moteado."""
    m = bpy.data.materials.new(n); g = G(arbol=m.node_tree); p = g.n("ShaderNodeNewGeometry").outputs["Position"]; r = g.ruido(p, 2.6); f = g.ruido(p, 9); q = g.n("ShaderNodeBsdfDiffuse"); q.inputs[0].default_value = (1, 1, 1, 1); s = g.n("ShaderNodeShaderToRGB"); g.con(q.outputs[0], s.inputs[0]); v = g.suma(g.rgb(s.outputs[0])[0], g.por(g.resta(f, .5), .7))
    c = g.mezcla(g.rampa(v, .05, .22), sombra, medio); c = g.mezcla(g.rampa(v, .30, .42), c, sol); c = g.mezcla(g.rampa(v, .66, .80), c, claro); c = g.mezcla(g.por(g.rampa(f, .40, .30), .6), c, "#2E2214"); c = g.mezcla(g.por(g.rampa(r, .60, .72), .35), c, medio); e = g.n("ShaderNodeEmission"); g.con(c, e.inputs[0]); o = g.n("ShaderNodeOutputMaterial"); g.con(e.outputs[0], o.inputs[0]); return m


def madera():
    T = {"Tronco del árbol lima": ("#4A3820", "#6E5230", "#C48C48", "#E9BE74"), "Tronco del árbol blanco": ("#3D2F20", "#6A4F34", "#A07A50", "#C79F6C")}; pal = ("#7D664C", "#A78963", "#D8B484", "#F2D9A8")
    for n, h0, h1, pts in TRONCOS: mt = "Corteza: " + n.lower(); comun.EXTRA[mt] = lambda k, q=T.get(n, ("#6A543E", "#8E7152", "#BE9B70", "#E4C592") if n.startswith("Tronco pálido") else pal): corteza(k, *q); m = Malla(n); trazo(m, pts, h1, h0, mt, 20, .05, len(n)); viento(m.hecho(), .16, 0, 11.0)
    comun.EXTRA["Rama oscura"] = lambda n: gama.material(n, "#40301F", "Corteza gris", Variacion=.4, Escala=3); comun.EXTRA["Rama a la luz"] = lambda n: gama.material(n, "#7A5C3C", "Corteza cálida", Variacion=.4, Escala=3); comun.EXTRA["Rama azul"] = lambda n: gama.material(n, "#3E5A68", "Gris piedra", Variacion=.25)
    if "ramas" in SIN: return
    for h, L in OSC:
        m = Malla(f"Ramas {h:g} m")
        rr = random.Random(int(h * 10)); fino = []
        for p in L:
            c = camino([(x, y, w * .85) for x, y, w in p], 8); N = len(c) - 1; lar = sum((c[i + 1].xy - c[i].xy).length for i in range(N))
            for k in range(int(lar / 13)):
                i = rr.randrange(int(N * .25), N); d = (c[min(N, i + 1)].xy - c[max(0, i - 1)].xy).normalized(); a = math.atan2(d.y, d.x) + rr.choice((-1, 1)) * R(rr.uniform(25, 62)); l = rr.uniform(14, 40); w = min(2.4, c[i].z * .5); q = c[i].xy; e = a + rr.uniform(-.5, .5); f = q + Vector((math.cos(a), math.sin(a))) * l * .5; z = f + Vector((math.cos(e), math.sin(e))) * l * .5; fino.append([(q.x, q.y, w), (f.x, f.y, w * .7), (z.x, z.y, .7)])
                if rr.random() < .6: e = a + rr.choice((-1, 1)) * R(40); z = f + Vector((math.cos(e), math.sin(e))) * l * .45; fino.append([(f.x, f.y, w * .6), ((f.x + z.x) / 2 + 1, (f.y + z.y) / 2, w * .5), (z.x, z.y, .6)])
        for i, p in enumerate(fino): trazo(m, p, h + .1, h + .15, "Rama oscura", 4, 0, i, 3)
        for i, p in enumerate([[(x, y, w * .85) for x, y, w in p] for p in L]): trazo(m, p, h, h + .25, "Rama a la luz" if h == 6.0 and p[0][2] > 10 else "Rama oscura", 7, .12, i)
        viento(m.hecho(), .16, 0, 11.0)
    m = Malla("Ramas del árbol azul"); [trazo(m, p, 15.6, 15.8, "Rama azul", 7, .1, i) for i, p in enumerate(AZUL)]; viento(m.hecho(), .16, 0, 11.0)


def adornos():
    comun.EXTRA["Luna"] = lambda n: gama.material(n, "#BFE0F8", "Flor blanca"); m = Malla("Luna"); h = 280; pts = [(math.cos(a), math.sin(a)) for a in [R(-78 + 156 * i / 24) for i in range(25)]]; k = len(m.v)
    for j, (c, s) in enumerate(pts): t = abs(j / 12 - 1); w = 8.5 * (1 - t ** 2.2); m.v += [Q(496 + 33 * c, 677 + 37 * s, h), Q(496 + (33 - w) * c, 677 + 37 * s, h)]; m.t += [.5] * 2
    for j in range(24): m.cara([k + 2 * j, k + 2 * j + 1, k + 2 * j + 3, k + 2 * j + 2], m._m("Luna"))
    m.hecho()
    if "petalos" in SIN: return
    for i, (n, col, cant, caja, f) in enumerate((("Pétalo rosa", tonos("rosa")[3], 26, (7, 8, 7), "corazon"), ("Pétalo blanco", tonos("blanco")[4], 26, (7, 8, 7), "corazon"), ("Hoja de arce que cae", tonos("naranja")[2], 6, (6, 7, 6), "arce"))):
        m = Malla(n); (m.hoja((-.02, 0, 0), (1, 0, 0), (0, 0, 1), .040, .032, col, "corazon", .6, .25, .6, 5, 1) if f == "corazon" else plana(m, Vector((0, 0, 0)), .045, 0, (0, 0, 1), "arce", col, .5, .3)); o = m.hecho(); o.hide_render = True; o.location = (0, 0, -20)
        q = bpy.data.objects.new(n + ": lluvia", bpy.data.meshes.new(n)); bpy.context.scene.collection.objects.link(q); q.location = (0, .6, 6.2); pon_grupo(q, grupo_petalos(), Pieza=o, Cantidad=cant, Caja=caja, Caída=.55, Semilla=i * 10, Tamaño=1.0)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.preferences.filepaths.save_version = 0; sc = bpy.context.scene; ob = bpy.data.objects
    nub = lambda x, y, an, al, u=(.44, .62), v=(.08, .24), **k: dict(x=x, y=y, an=an, al=al, u=u, v=v, borde=.38, base=.38, umbral=(.28, .55), **k)
    cielo([(0, "#4A8FE4"), (180, "#4C95EA"), (420, "#489CEE"), (620, "#55A9F1"), (860, "#63B2F5"), (1104, "#69B5F5")], [nub(702, 112, 150, 120, (.14, .34), (.16, .46), fuerza=.95), nub(112, 588, 130, 60), nub(195, 562, 90, 60), nub(702, 640, 120, 60), nub(405, 800, 150, 70, (.14, .40), (.40, .72)), nub(305, 812, 90, 40), nub(300, 1000, 150, 60, (.62, .90), (.12, .30), fuerza=.8), nub(440, 1002, 40, 14), nub(492, 1048, 110, 50, (.14, .40), (.40, .72)), nub(282, 1058, 60, 45), nub(566, 1094, 130, 36), nub(252, 482, 50, 26, fuerza=.6), nub(520, 650, 130, 30, (.62, .90), (.12, .30), fuerza=.6)], ("#A9D4F8", "#D6E8F8", "#FDFBF4"), D=300, P=Q)
    hojas(); madera(); adornos()
    # sombra moteada de los troncos: hojas invisibles a la cámara
    rr = random.Random(5); LT = Vector((.25, -.60, -.75)).normalized(); m = Malla("Hojas que dan sombra")
    for n, h0, h1, pts in TRONCOS:
        c = camino([(x, y, w) for x, y, w in pts], 10)
        for i, q in enumerate(c):
            if i % 3: continue
            h = h1 + (h0 - h1) * i / len(c); w = q.z / F * h
            for _ in range(2):
                p = Q(q.x, q.y, h) + LT * 1.2 + Vector([rr.gauss(0, w * .5) for _ in range(3)])
                for _ in range(4): plana(m, p + Vector([rr.gauss(0, w * .16) for _ in range(3)]), w * rr.uniform(.18, .34), rr.uniform(0, 6), LT, "trebol", "Rama oscura", .5)
    o = m.hecho(); o.visible_camera = False; viento(o, .16, .06, 11.0)
    def col(n, q): c = bpy.data.collections.new(n); [c.objects.link(o) for o in ob if o.type == "MESH" and q(o)]; return c
    def sol(n, v, e, rec, blo): l = ob.new(n, bpy.data.lights.new(n, "SUN")); l.data.energy = e; l.data.angle = .01; l.data.shadow_maximum_resolution = .008; l.rotation_euler = (-v.normalized()).to_track_quat("-Z", "Y").to_euler(); sc.collection.objects.link(l); l.light_linking.receiver_collection = rec; l.data.use_shadow = blo is not None; l.light_linking.blocker_collection = blo
    tr = lambda o: o.name.startswith("Tronco"); ho = lambda o: o.name.startswith("Hojas que dan"); sol("Sol de los troncos", LT, 3.4, col("Recibe troncos", tr), col("Tapa troncos", ho)); sol("Luz de las copas", Vector((.30, -.25, -1)), 2.25, col("Recibe copas", lambda o: not tr(o) and not ho(o) and o.name != "Cielo"), None)
    w = bpy.data.worlds.new("Sin luz ambiente"); w.node_tree.nodes["Background"].inputs[1].default_value = 0; sc.world = w; c = ob.new("Cámara", bpy.data.cameras.new("Cámara")); c.data.sensor_fit = "HORIZONTAL"; c.data.sensor_width = 36; c.data.lens = 36 * F / AN; c.data.shift_x = (CX - CENIT[0]) / AN; c.data.shift_y = (CENIT[1] - CY) / AN; c.data.clip_end = 4000; c.location = (0, 0, OJO); c.rotation_euler = (R(180), 0, 0); sc.collection.objects.link(c); sc.camera = c
    sc.render.engine = "BLENDER_EEVEE"; sc.eevee.taa_render_samples = int(arg("muestras", "64")); sc.view_settings.view_transform = "Standard"; an = int(arg("ancho", "1472")); sc.render.resolution_x, sc.render.resolution_y = an, round(an * AL / AN); sc.render.fps = 24; sc.frame_start, sc.frame_end = 1, 192; sc.frame_set(int(arg("cuadro", "1")))
    if arg("blend"): bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(arg("blend")), compress=True)
    sc.render.filepath = os.path.abspath(arg("salida")); bpy.ops.render.render(write_still=True); print("COPAS", sc.render.filepath, len(sc.objects), sum(len(o.data.polygons) for o in ob if o.type == "MESH"))


if __name__ == "__main__": main()
