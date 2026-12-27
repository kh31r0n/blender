"""Objetos del taller de la referencia y plano 30 con su mismo encuadre: Valle_del_olivo_carpinteria_ref_v2.blend.

    blender -b --factory-startup legacy/Valle_del_olivo_carpinteria.blend --python-exit-code 1 -P carpinteria_taller.py -- --ver 30,22,27

La cámara 30 se resolvió con puntos de la captura (postes, banco y pared). Sus fondo, muro y olivo solo se ven en ese plano.
"""
import sys, argparse
from math import sin, cos, atan, pi, tau
from random import Random
from pathlib import Path
import bpy, bmesh
from mathutils import Vector as V, Matrix
AQUI = Path(__file__).resolve().parent
sys.path[:0] = [str(AQUI), str(AQUI.parent), str(AQUI.parent / "templo")]
import carpinteria_ref as REF
sys.modules.setdefault("carpinteria_taller", sys.modules[__name__])
import relieve as R
import olivar as O
import tema_anime as T
from canteria import Obra, M
from nodos import lin

CA = REF.CA
BASE = V((CA.X, CA.Y, CA.Z))
CAM = dict(pos=V((-5.30, -9.08, 1.756)), giro=.264, f=1647.2, horizonte=427.7, ancho=1923, alto=1081)
r = Random(30)


def punto(px, dist, z):
    """Lugar (local) que cae en la columna px de la captura a esa distancia en planta."""
    a = CAM["giro"] + atan((px - CAM["ancho"] / 2) / CAM["f"])
    return V((CAM["pos"].x + dist * sin(a), CAM["pos"].y + dist * cos(a), z))


def claves():
    for k in REF.PALETA:
        M[k] = bpy.data.materials.get("Referencia · " + k) or REF.pintado("Referencia · " + k, k)


def montar(a, nombre, col, linea=.005):
    o = a.montar(nombre, col, BASE)
    if linea:
        T.linea(o, "Castaño", linea)
    return o


def cuerda(nombre, puntos, grosor, clave, col):
    c = bpy.data.curves.new(nombre, "CURVE")
    c.dimensions, c.bevel_depth, c.bevel_resolution = "3D", grosor, 2
    s = c.splines.new("POLY")
    s.points.add(len(puntos) - 1)
    for p, q in zip(s.points, puntos):
        p.co = (*q, 1)
    c.materials.append(M[clave])
    o = R.objeto(nombre, c, col, BASE)
    return o


def rollo(nombre, x, y, z, radio, vueltas, col, clave="lino"):
    """Soga enrollada que cuelga de una clavija, con su cabo."""
    pts = []
    for i in range(vueltas * 24 + 1):
        t = i / 24 * tau
        k = radio * (1 + r.uniform(-.05, .05))
        pts.append((x + k * .55 * sin(t), y + .006 * sin(t * .37), z - k * 1.5 * (1 - cos(t))))
    cuerda(nombre, pts, .011, clave, col)
    cuerda(nombre + " · cabo", [(x, y, z), (x + .02, y - .01, z - radio * 3.6), (x + .05, y - .01, z - radio * 4.4)], .011, clave, col)


def objetos(col):
    a = Obra()     # listón con clavijas, poyo de piedra y cesto
    a.bloque(-5.05, 2.34, 2.02, 1.35, .09, .12, "cedro")
    for i in range(5):
        a.bloque(-5.62 + i * .28, 2.26, 2.04, .05, .14, .05, "viga")
    for i in range(9):
        a.bloque(-5.9 + i * .72, 2.22, 0, .70, .36, .56 + r.uniform(-.03, .02), "muro")
        a.bloque(-5.9 + i * .72, 2.20, .56, .73, .42, .09, "cal")
    a.torno(-2.6, 2.2, .65, [(0, .11), (.07, .17), (.14, .19), (.155, .165)], "canna", 14)
    montar(a, "Listón, poyo y cesto", col)
    # tela azul con pliegues
    v, f = [], []
    n, m = 14, 16
    for j in range(m + 1):
        h = j / m
        for i in range(n + 1):
            u = i / n - .5
            ancho = .12 + .26 * h ** .5
            v.append((-4.78 + u * ancho + .03 * sin(h * 4), 2.21 - .045 * sin(u * 19 + h * 2) * h, 2.08 - h * 1.02 - .07 * h * cos(u * 8)))
            if i and j:
                k = j * (n + 1) + i
                f.append((k - n - 2, k - n - 1, k, k - 1))
    a = Obra()
    a.caras(v, f, "azul")
    montar(a, "Tela colgada", col, .004)
    a = Obra()     # correas y herramientas de cuero
    for i, x in enumerate((-5.62, -5.53, -5.34, -5.28)):
        largo = r.uniform(.55, .92)
        a.bloque(x, 2.23, 2.04 - largo, .035, .02, largo, "nogal")
        a.bloque(x, 2.22, 2.04 - largo - .14, .07, .03, .16, "viga")
    montar(a, "Correas", col, .003)
    for x, y, z, radio in [(-1.82, 2.2, 2.42, .15), (-2.08, 2.22, 2.35, .11), (-3.9, -.72, 2.52, .10), (-6.0, 1.9, 2.3, .13)]:
        rollo(f"Soga {x}", x, y, z, radio, 5, col)
        cuerda(f"Atadura {x}", [(x, y, z), (x, y, z + .5)], .012, "lino", col)
    a = Obra()     # vigas escuadradas junto al poste delantero, tablas apoyadas y leños
    for piso in range(4):
        cruz = piso % 2
        for i in range(3 - piso // 2):
            d = i * .27 + r.uniform(-.03, .03)
            if cruz:
                a.bloque(-6.62 + d, -4.35, piso * .19, .22, 1.05 + r.uniform(-.1, .1), .18, "tabla")
            else:
                a.bloque(-6.28, -4.72 + d, piso * .19, 1.05 + r.uniform(-.1, .1), .22, .18, "cedro")
    for i in range(9):
        x, y = -.55 + i * .085, 1.95 + r.uniform(-.1, .12)
        i0 = len(a.v)
        a.bloque(0, 0, 0, .075, .05, r.uniform(1.6, 2.5), r.choice(["tabla", "cedro", "nogal"]))
        giro = Matrix.Rotation(r.uniform(-.2, -.08), 3, "X") @ Matrix.Rotation(r.uniform(-.13, .13), 3, "Y")
        a.v[i0:] = [giro @ V(p) + V((x, y, 0)) for p in a.v[i0:]]
    for i in range(16):
        a.bloque(-.35 + r.uniform(-.2, .2), .15 + (i % 4) * .17, (i // 4) * .09, .75 + r.uniform(-.15, .2), .13, .085, r.choice(["tabla", "nogal"]))
    montar(a, "Vigas, tablas y tacos", col, .006)
    a = Obra()     # virutas rizadas en el suelo y sobre los bancos
    def viruta(x, y, z):
        ancho, radio, g0 = r.uniform(.012, .03), r.uniform(.008, .022), r.uniform(0, tau)
        d, l = V((cos(g0), sin(g0), 0)), V((-sin(g0), cos(g0), 0))
        v = []
        for k in range(7):
            t = k / 6 * r.uniform(3.6, 5.2)
            c = V((x, y, z + radio)) + d * radio * sin(t) - V((0, 0, radio * cos(t))) + d * k * .004
            v += [c - l * ancho / 2, c + l * ancho / 2]
        a.caras(v, [(k, k + 1, k + 3, k + 2) for k in range(0, 12, 2)], "viruta")
    for _ in range(1100):
        x, y = r.gauss(-3.3, 1.3), r.gauss(-2.0, .8)
        if -6.3 < x < .1 and -4.4 < y < 2:
            viruta(x, y, .008)
    for cx, cy, z, n in [(-2.6, -1.62, .815, 45), (-4.6, -1.62, .815, 20), (-1.7, .99, .885, 60)]:
        for _ in range(n):
            viruta(r.gauss(cx, .22), r.gauss(cy, .12), z)
    montar(a, "Virutas", col, 0)


def plano_mate(nombre, color):
    m = bpy.data.materials.new(nombre)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    e, o, n = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = .12
    n.inputs["Detail"].default_value = 4
    g = nt.nodes.new("ShaderNodeNewGeometry")
    nt.links.new(g.outputs["Position"], n.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "CONSTANT"
    base = lin(color)
    for i, (p, k) in enumerate([(0, .86), (.47, 1), (.56, 1.12)]):
        el = ramp.color_ramp.elements[i] if i < 2 else ramp.color_ramp.elements.new(p)
        el.position = p
        el.color = (base[0] * k, base[1] * k, base[2] * k, 1)
    nt.links.new(n.outputs["Fac"], ramp.inputs[0])
    nt.links.new(ramp.outputs[0], e.inputs[0])
    nt.links.new(e.outputs[0], o.inputs[0])
    return m


def piedra_suelta(bm, c, ancho, alto, fondo):
    res = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=.5)
    for v in res["verts"]:
        p = v.co
        # entre esfera y cubo, para que asienten como mampuestos
        q = V([max(-.36, min(.36, k)) * 1.3 for k in p]) * r.uniform(.9, 1.08)
        v.co = c + V((q.x * ancho, q.y * fondo, q.z * alto))


def fondo(col, patio=True):
    def muro(nombre, p0, p1, z0, h0, h1):
        bm = bmesh.new()
        largo = (p1 - p0).length
        z = 0.
        fila = 0
        while z < max(h0, h1):
            t = r.uniform(0, .2)
            while t < largo:
                w = r.uniform(.24, .55)
                k = t / largo
                if z < h0 + (h1 - h0) * k + r.uniform(-.15, .15):
                    piedra_suelta(bm, p0.lerp(p1, k) + V((0, r.uniform(-.03, .03), z0 + z + .11)), w, r.uniform(.2, .28), .34)
                t += w * .93
            z += .21
            fila += 1
        me = bpy.data.meshes.new(nombre)
        bm.to_mesh(me)
        bm.free()
        me.materials.append(M["cal"])
        o = R.objeto(nombre, me, col, BASE)
        T.linea(o, "Castaño", .008)
    if patio:
        muro("Muro de mampostería", V((.3, 2.75, 0)), V((3.2, 3.2, 0)), -.3, 2.6, 1.1)
        O.plantar(col, bpy.data.collections["Olivo viejo · Raíz, cruz y copa"], "Olivo tras el taller", BASE.x + 1.7, BASE.y + 4.6, .82, 2.3, BASE.z - .2)
    a = Obra()     # casas de azotea en la ladera
    for px, d, w, h in [(1690, 22, 3.4, 2.1), (1935, 27, 3.0, 1.7), (1690, 48, 3.0, 2.0)]:
        p = punto(px, d, -1.1)
        a.bloque(p.x, p.y, p.z, w, 2.6, h, "cal")
        a.bloque(p.x, p.y, p.z + h, w + .14, 2.74, .16, "cal")
        a.bloque(p.x - w * .2, p.y - 1.31, p.z, .5, .05, 1.2, "viga")
    montar(a, "Casas de la ladera", col, .012)
    cip = plano_mate("Referencia · ciprés", "#59693f")
    for px, d, h in [(1845, 34, 4.6), (1893, 38, 3.6), (1808, 52, 4.0), (1560, 55, 4.2), (1760, 44, 2.6)]:
        bm = bmesh.new()
        p = punto(px, d, -2)
        res = bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1)
        for v in res["verts"]:
            k = 1 + r.uniform(-.14, .14)
            v.co = p + V((v.co.x * .38 * k, v.co.y * .38 * k, (v.co.z + 1) * h / 2 * (1 + .1 * r.random())))
        me = bpy.data.meshes.new("Ciprés")
        bm.to_mesh(me)
        bm.free()
        me.materials.append(cip)
        R.objeto("Ciprés", me, col, BASE)
    # Colinas en tres planos, del oliva cercano al azul de la distancia: la altura sale de la columna y la fila de la captura.
    for d, color, perfil in [
            (62, "#8b9160", [(900, 520), (1400, 500), (1600, 470), (1750, 505), (1900, 455), (2300, 500)]),
            (100, "#94a58c", [(900, 430), (1400, 420), (1580, 375), (1700, 420), (1860, 345), (2300, 390)]),
            (160, "#a6b8b8", [(900, 340), (1420, 330), (1600, 290), (1700, 315), (1820, 292), (1960, 330), (2300, 300)])]:
        v, f = [], []
        for i in range(161):
            px = 900 + i * 1400 / 160
            k = next(j for j in range(1, len(perfil)) if perfil[j][0] >= px - 1e-6)
            (x0, y0), (x1, y1) = perfil[k - 1], perfil[k]
            u = (px - x0) / (x1 - x0)
            fila = y0 + (y1 - y0) * u * u * (3 - 2 * u) + 7 * sin(px * .021 + d) + 4 * sin(px * .057)
            alto = CAM["pos"].z + (CAM["horizonte"] - fila) / CAM["f"] * d
            p = punto(px, d, alto)
            v += [p, V((p.x, p.y, -30))]
            if i:
                f.append((2 * i - 2, 2 * i - 1, 2 * i + 1, 2 * i))
        me = bpy.data.meshes.new(f"Colina {d}")
        me.from_pydata(v, [], f)
        me.materials.append(plano_mate(f"Referencia · colina {d}", color))
        o = R.objeto(f"Colina {d}", me, col, BASE)
        o.visible_shadow = False


def excluir(sc, nombres):
    def baja(lc):
        for h in lc.children:
            if h.collection.name in nombres:
                h.exclude = True
            else:
                baja(h)
    for vl in sc.view_layers:
        baja(vl.layer_collection)


def construir():
    escenas = CA.montar()
    claves()
    casa = bpy.data.collections["16   Carpintería y patio"]
    util = R.coleccion("07 · Objetos de la referencia", casa)
    objetos(util)
    # La ladera florida, en el verde apagado de las colinas de la captura.
    for o in bpy.data.objects:
        if o.name.startswith("Ladera florida"):
            o.data.materials.clear()
            o.data.materials.append(plano_mate("Referencia · ladera", "#8b9160"))
    for o in bpy.data.collections["16   Carpintería y patio"].all_objects:
        for m in o.modifiers:
            if m.type == "SOLIDIFY" and m.name.startswith("Línea"):
                m.thickness *= 1.6
    # Plano 30: decorado propio (escenario_ref.py); del patio solo quedan las cámaras y las luces.
    import escenario_ref
    s = escenas[22].copy()
    s.name, s.use_fake_user = "30  Como la referencia", True
    s.collection.objects.unlink(escenas[22].camera)
    escenas[30] = s
    excluir(s, {c.name for c in casa.children} | {"06 · Huerto y olivar"})
    # El terreno y las sierras lejanas del valle asoman en verde sobre las colinas pintadas.
    def lejanas(o):
        return o.name.startswith(("Sendero y cuenca", "Sierra", "Mesa", "Cornisa", "Último paso", "Ladera florida", "Río", "Destellos"))
    fuera = {c.name for c in bpy.data.collections if any(lejanas(o) for o in c.objects)}
    print("FUERA", fuera)
    excluir(s, fuera)
    col, viejas = escenario_ref.construir(s)
    for o in viejas:
        o2 = [c for c in o.users_collection]
        if s.collection in o2:
            s.collection.objects.unlink(o)
    print("LUCES", [(o.name, o.data.type, [c.name for c in o.users_collection]) for o in s.objects if o.type == "LIGHT"])
    return escenas


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--ver", default="30")
    p.add_argument("--ancho", type=int, default=1920)
    a = p.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    bpy.context.preferences.filepaths.save_version = 0
    escenas = construir()
    cm = escenas[25].view_settings.curve_mapping
    for ch, v in enumerate((.28, .40, .72)):
        cm.curves[ch].points[-1].location = (1, v)
    cm.update()
    escenas[24].view_settings.use_curve_mapping = True
    bpy.context.window.scene = escenas[30]
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(AQUI / "legacy" / "Valle_del_olivo_carpinteria_ref_v2.blend"), compress=True)
    for n in map(int, a.ver.split(",")):
        s = escenas[n]
        s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = a.ancho, round(a.ancho * (1081 / 1923 if n == 30 else 9 / 16)), 100
        s.eevee.taa_render_samples = 32
        s.render.filepath = str(AQUI / "planos" / f"taller_ref_v2_{n}.png")
        bpy.ops.render.render(scene=s.name, write_still=True)
