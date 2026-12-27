"""Segunda biblioteca de objetos, con materiales de la gama y viento: árboles en flor y de otoño, banano, hibisco, porche y tapias.

    blender -b --factory-startup -P objetos_paleta.py -- --salida ../Objetos_paleta.blend --dir DIR_MINIATURAS
"""
import math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import casa as K, copas as C
from comun import *
import comun, gama, objetos as O, plantas as pl
from viento import viento, pon_grupo, grupo_petalos
TONOS = {"Cerezo": ("Flor de cerezo", "flor", "#D6928A", "#EFBBB2", "#FDE8E1"), "Flor blanca": ("Flor blanca", "flor", "#BCC0A6", "#E6E4CE", "#FDFCF4"), "Arce": ("Arce naranja", "arce", "#9F3B13", "#E46211", "#F8B753"), "Lima": ("Follaje lima", "trebol", "#557428", "#ADBB2D", "#EAED53"), "Amarillo": ("Otoño amarillo", "trebol", "#D98818", "#F0B838", "#FBD84F")}


def tres(k):
    b, f, *c = TONOS[k]; o = []
    for n, x in zip(("sombra", "medio", "sol"), c): q = f"{k} {n}"; gama.material(q, x, b, Fuerza_del_trasluz=.25, Variacion=.22, Nervios=0.0, Brillo=.15); comun.EXTRA[q] = gama.material; o.append(q)
    return f, tuple(o)


def arbol(nombre, k, alto=6.5, copa=2.6, r=1, hoja=.12, corteza="Corteza gris", n=26):
    """Árbol completo: tronco, ramas que se abren y ramilletes de hojas o flores en las puntas."""
    f, mt = tres(k); rr = random.Random(r); m = Malla(nombre); h = alto - copa * 1.25; tr = pl.camino([(0, 0, 0), (.08, .04, h * .5), (-.04, 0, h), (.05, .05, h + copa * .5)], 8); m.tubo(tr, [.20 * (1 - .62 * i / (len(tr) - 1)) * (1.35 if i == 0 else 1) for i in range(len(tr))], corteza, 12, .5); ce = Vector((0, 0, h + copa * .62)); G_ = []
    for i in range(n):
        a = i * 2.399 + rr.uniform(-.3, .3); z = 1 - 2 * (i + .5) / n; q = math.sqrt(max(0, 1 - z * z)); p = ce + Vector((q * math.cos(a) * copa, q * math.sin(a) * copa, z * copa * .78 + .1)) * rr.uniform(.62, .95); b = tr[min(len(tr) - 1, int(len(tr) * rr.uniform(.62, .98)))]; me = b.lerp(p, .5) + Vector((rr.gauss(0, .12), rr.gauss(0, .12), -.14 * copa * q)); c = pl.camino([b, me, p], 6); m.tubo(c, [.055 * (1 - .82 * j / (len(c) - 1)) for j in range(len(c))], corteza, 6, .4); G_.append((p, copa * rr.uniform(.26, .40)))
        for _ in range(2): v = c[rr.randrange(5, len(c))]; w = v + Vector((rr.gauss(0, .4), rr.gauss(0, .4), rr.gauss(.1, .3))) * copa * .32; m.tubo([v, v.lerp(w, .5) + Vector((0, 0, .05)), w], [.018, .012, .005], corteza, 5, .4); G_.append((w, copa * rr.uniform(.18, .27)))
    for p, e in G_:
        for _ in range(int(e * e * 26 / hoja / hoja * .085)):
            d = Vector((rr.gauss(0, 1), rr.gauss(0, 1), rr.gauss(.1, .9))).normalized(); q = p + d * e * rr.uniform(.5, 1.05); C.plana(m, q, hoja * rr.uniform(.8, 1.2), rr.uniform(0, 6.3), d + Vector((rr.gauss(0, .35), rr.gauss(0, .35), .35)), f, pl.elige(mt, d * .7 + (q - ce).normalized() * .6, rr), rr.random())
    o = m.hecho(); viento(o, .10, .05, alto); return o


def tapia(m, mt, x0, x1, h=1.7): m.caja((x0, 0, 0), (x1, .25, h), mt); m.caja((x0, -.05, h), (x1, .30, h + .09), mt); m.caja((x0, -.05, 0), (x1, .25, .62), mt)


def pilar(m, mt, x, h=2.0, cap=None):
    m.caja((x - .24, -.10, 0), (x + .24, .38, h), mt); m.caja((x - .30, -.16, h), (x + .30, .44, h + .10), cap or mt); k = len(m.v); i = m._m(cap or mt); m.v += [Vector(p) for p in ((x - .28, -.14, h + .1), (x + .28, -.14, h + .1), (x + .28, .42, h + .1), (x - .28, .42, h + .1), (x, .14, h + .32))]; m.t += [.5] * 5; [m.cara([k + j, k + (j + 1) % 4, k + 4], i, suave=False) for j in range(4)]


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.preferences.filepaths.save_version = 0; sc = bpy.context.scene; T = []
    def mas(o, c, d): o.name = o.data.name = o.name.split(".")[0]; o.asset_mark(); o.asset_data.description = d; o.asset_data.catalog_id = O.cat(c); o.asset_data.author = "Paleta pintada"; T.append(o); return o
    A_, P_, Q_ = "Árboles", "Plantas", "Arquitectura"; vi = " Lleva el modificador Viento."
    mas(arbol("Cerezo en flor", "Cerezo", 6.2, 2.7, 3, .11), A_, "Cerezo rosa, 6 m." + vi); mas(arbol("Árbol de flor blanca", "Flor blanca", 7.0, 2.9, 5, .12), A_, "Árbol de flor blanca, 7 m." + vi); mas(arbol("Arce naranja", "Arce", 6.8, 2.7, 7, .15), A_, "Arce de otoño, 7 m." + vi)
    mas(arbol("Árbol lima", "Lima", 7.6, 3.0, 9, .14, "Corteza cálida"), A_, "Árbol de hoja lima, 7,6 m." + vi); mas(arbol("Árbol amarillo de otoño", "Amarillo", 5.6, 2.2, 11, .12), A_, "Árbol amarillo, 5,6 m." + vi)
    comun.EXTRA["Hoja de banano"] = lambda n: gama.material(n, "#86B53E", "Follaje banano", Brillo=.30, Nervios=.55, Variacion=.65); g = R
    o = K.banano("Banano", [(g(120), R(83), 2.35, .22), (g(66), R(70), 1.9, .45), (g(30), R(50), 2.4, .55), (g(-8), R(34), 2.6, 1.1), (g(-60), R(24), 2.3, 1.1), (g(168), R(44), 2.4, 1.2), (g(215), R(22), 2.1, 1.0), (g(255), R(48), 1.9, .9)], 3, 2.2).hecho(); viento(o, .10, .05, 3.0); mas(o, P_, "Banano de 4,4 m." + vi)
    mc = K.con_musgo("Maceta con musgo", "Barro", .60, -.1, .45, "#8E8A22", Color=lin("#DC8E62"), Luz_extra=.32, Variacion=.5, Escala=6); hb = "Hibisco rojo"; comun.EXTRA[hb] = lambda n: gama.material(n, "#F0503C", "Flor de hibisco", Variacion=.75, Nervios=.35); m = pl.arbusto("Hibisco en maceta", 1.02, .62, 13, 9, .19, .125, "oval", K.FO("Follaje en sombra", "Follaje bosque", "Follaje fresco"), ("cono", .245, .42), 4, .7, .18, 4, mc)
    for p, e in (((-.20, -.55, 1.12), (-.2, -1, .3)), ((.24, -.50, .92), (.25, -1, .25)), ((.10, -.36, 1.40), (.1, -.8, .6))): e = Vector(e).normalized(); gama.flor(m, p, e, .105, hb, 5, None, .92, .34, .4, .45, n=5); gama.flor(m, Vector(p) + e * .012, e, .044, "Arce rojo", 5, None, .5, .34, .4, .3, "lanza", n=3)
    o = m.hecho(); viento(o, .05, .02, 1.2); mas(o, P_, "Hibisco rojo en maceta, 1,5 m." + vi)
    fc = "Coral suave"; comun.EXTRA[fc] = lambda n: gama.material(n, "#F09A72", "Flor coral"); rr = random.Random(8); m = Malla("Arbusto de flor coral"); c = [((-.6, 0, .5), .42), ((0, 0, .62), .5), ((.6, 0, .5), .42), ((.2, -.2, .25), .34), ((-.3, -.15, .2), .32)]; pl.mata(m, [(*p, r) for p, r in c], 85, 5, .20, .10, K.FO())
    for _ in range(60): p, r = rr.choice(c); e = Vector((rr.gauss(0, .8), rr.gauss(-.6, .6), rr.gauss(.4, .6))).normalized(); gama.flor(m, Vector(p) + e * r * rr.uniform(.95, 1.15), e, .085, fc if rr.random() < .8 else "Flor coral", 5, None, .7, .3, rr.random() * 6, rr.random(), "lanza", 3)
    o = m.hecho(); viento(o, .03, .02, 1.2); mas(o, P_, "Arbusto de flor coral para tapias." + vi)
    comun.EXTRA["Hoja palmera"] = lambda n: gama.material(n, "#9CBE5E", "Follaje cocotero", Brillo=.30); o = pl.cocotero("Cocotero al sol", 8.0, 3.0, 19, 3, -.9).hecho(); viento(o, .16, .09, 8); mas(o, P_, "Cocotero inclinado." + vi)
    for i, (n, k, f, cj, ct) in enumerate((("Pétalos de cerezo que caen", "Cerezo", 0, (4, 4, 4), 60), ("Pétalos blancos que caen", "Flor blanca", 0, (4, 4, 4), 60), ("Hojas de arce que caen", "Arce", 1, (4, 4, 4), 40))):
        mt = tres(k)[1][2 - f]; m = Malla("Pieza: " + n.lower()); (C.plana(m, Vector((0, 0, 0)), .09, 0, (0, 0, 1), "arce", mt, .5, .3) if f else m.hoja((-.03, 0, 0), (1, 0, 0), (0, 0, 1), .06, .05, mt, "corazon", .6, .25, .6, 5, 1)); s = m.hecho(); s.hide_render = True; s.location = (0, 0, -20)
        q = bpy.data.objects.new(n, bpy.data.meshes.new(n)); sc.collection.objects.link(q); q.data.materials.append(bpy.data.materials[mt]); pon_grupo(q, grupo_petalos(), Pieza=s, Cantidad=ct, Caja=cj, Caída=.55, Semilla=i * 10, Tamaño=1.0); mas(q, A_, "Lluvia sin fin, sin caché. En el modificador: Cantidad, Caja, Caída, Deriva y Tamaño")
    m = Malla("Columna de porche"); K.columna(m, (0, 0), 0, 2.2); mas(m.hecho(None, .008), Q_, "Columna torneada de madera, 2,2 m"); o = K.silla(Vector((0, 0, 0)), 0); mas(o, Q_, "Silla de madera y rejilla")
    ta = K.con_musgo("Tapia con musgo", "Crema tapia", .22, .66, .75); pi = K.con_musgo("Piedra con musgo", "Gris piedra", .80, -.55, .85, "#7F7C1E", Color=lin("#74633F"), Variacion=.7, Escala=5.0, Estuco=.9); m = Malla("Tapia con musgo"); tapia(m, ta, -2, 2); mas(m.hecho(None, .015), Q_, "Tramo de tapia de 4 m; se repite en X"); m = Malla("Pilar de tapia"); pilar(m, ta, 0); mas(m.hecho(None, .012), Q_, "Pilar con remate, 2,3 m")
    m = Malla("Portón de madera"); pilar(m, ta, -.95, 2.0); pilar(m, ta, .95, 2.0); n = 10
    for i in range(n): a = -.69 + 1.38 * i / n; m.caja((a + .006, .10, .06), (a + 1.38 / n - .006, .14, 1.86 + .10 * math.sin(math.pi * (i + .5) / n)), "Madera de portón", Matrix(), (i * .37) % 1)
    for z in (.35, 1.45): m.caja((-.70, .14, z), (.70, .18, z + .12), "Madera de portón")
    mas(m.hecho(None, .01), Q_, "Portón con dos pilares"); m = Malla("Muro de piedra con musgo"); m.caja((-1.5, 0, 0), (1.5, .5, .5), pi); o = m.hecho(None, .05); q = o.modifiers.new("Dividir", "SUBSURF"); q.subdivision_type = "SIMPLE"; q.levels = q.render_levels = 5; tx = bpy.data.textures.new("Piedra", "CLOUDS"); tx.noise_scale = .22; tx.noise_depth = 3; q = o.modifiers.new("Relieve", "DISPLACE"); q.texture = tx; q.strength = .09; q.texture_coords = "GLOBAL"; mas(o, Q_, "Muro bajo e irregular, 3 m")
    O.cierra(T, sc)


if __name__ == "__main__": main()
