"""Carpintería con los colores de la captura de referencia (taller de José), en Valle_del_olivo_carpinteria_ref.blend.

    blender -b --factory-startup legacy/Valle_del_olivo_carpinteria.blend --python-exit-code 1 -P carpinteria_ref.py -- --ver 22,29

Los tonos salen medidos de la imagen (sombra, medio y luz). Reutiliza el montaje de carpinteria_anime.py.
"""
import sys, argparse
from pathlib import Path
import bpy
AQUI = Path(__file__).resolve().parent
sys.path[:0] = [str(AQUI), str(AQUI.parent)]
import carpinteria_anime as CA
import pintura as P
import tema_anime as T
from nodos import G, lin

BRUMA = None
# (sombra, medio, luz), veta: estirado de la pincelada (1 = mancha de piedra; >1 = veta de madera)
PALETA = {
    "muro": ("#593f2c", "#8a6238", "#d4a571", 1), "cal": ("#7a6450", "#a88e6b", "#e8c48c", 1),
    "suelo": ("#60412f", "#cb955a", "#f2c17c", 1), "suelo2": ("#59392a", "#bd8850", "#e9b673", 1),
    "viga": ("#21150e", "#3d230f", "#7a4a22", 6), "cedro": ("#3a2414", "#6e421f", "#a66c3a", 6),
    "nogal": ("#4c341d", "#7e4c28", "#ab7043", 6), "tabla": ("#5e3c23", "#9a6436", "#d79b5a", 6),
    "canna": ("#2c1a0c", "#5a3417", "#9c6a34", 8), "teja": ("#4a2616", "#85502c", "#b9743f", 1),
    "azul": ("#2d3540", "#4a5e6c", "#7f96a0", 3), "hierro": ("#35302c", "#625a52", "#9a9084", 1),
    "agua": ("#27343c", "#47606a", "#8aa6ac", 1), "lino": ("#7a5c40", "#b8966c", "#e8cc9c", 1),
    "pano": ("#2d2b30", "#46465a", "#6f7488", 1), "viruta": ("#714c2a", "#c59355", "#f2c782", 4),
    "oscuro": ("#140c08", "#24160e", "#3a261a", 1), "verde": ("#3c4228", "#636449", "#8f8c5c", 1),
}
CLAVES = {"0": "muro", "1": "muro", "2": "muro", "3": "muro", "4": "muro", "5": "muro", "Adobe": "muro", "Cal blanca": "cal", "Cal": "cal",
          "Tierra": "suelo", "Sombra": "oscuro", "Tinaja": "teja", "Cuero": "teja", "Paño": "pano", "Lino": "lino", "Parra": "verde", "Vid": "verde",
          "Uva": "pano", "Cedro": "cedro", "Viga": "viga", "Nogal": "nogal", "Pino": "tabla", "Olmo": "tabla", "Caña": "canna", "Mimbre": "canna",
          "Azul": "azul", "Hierro": "hierro", "Agua": "agua"}


def pintado(nombre, clave):
    """Tres planos de color con borde de pincel: sin velo violeta, la sombra es parda como en la referencia."""
    som, med, sol, veta = PALETA[clave]
    m, g = P.mat(nombre, "Crema casa")
    m.diffuse_color = lin(med)
    p = g.n("ShaderNodeNewGeometry").outputs["Position"]
    x, y, z = g.xyz(p)
    u, v = g.suma(x, g.por(y, .56)), g.suma(z, g.por(y, .91))
    mancha = P.toque(g, g.vec(u, v, 0), 2.2 if veta == 1 else .7, veta * 1.3)
    grano = P.toque(g, g.vec(u, v, 0), 9, veta * 2)
    luz = g.suma(P.luz(g), g.por(g.resta(mancha, .5), .30))
    c = g.mezcla(g.rampa(luz, .10, .16), lin(som), lin(med))
    c = g.mezcla(g.rampa(luz, .42, .52), c, lin(sol))
    c = P.escala(g, c, g.suma(g.rampa(mancha, .30, .70, .84, 1.13), g.por(g.resta(grano, .5), .30 if veta > 1 else .18)))
    eje = {"cedro": (16, 16, .9), "tabla": (.9, 16, 16), "nogal": (.9, 16, 16), "viga": (16, .9, 16), "canna": (16, .9, 16)}.get(clave)
    if eje:        # vetas y grietas dibujadas a lo largo de la pieza
        q = g.vm("MULTIPLY", p, eje)
        xx, yy, zz = g.xyz(q)
        n = g.ruido(g.vec(g.suma(xx, g.por(zz, .37)), g.suma(yy, g.por(zz, .61)), 0), 1.0)
        c = g.mezcla(g.rampa(n, .60, .66, 0, .75), c, lin(som))
        c = g.mezcla(g.rampa(n, .36, .31, 0, .30), c, lin(sol))
    c = P.sombra(g, c, .22, .55)
    d = g.n("ShaderNodeCameraData").outputs["View Distance"]
    c = g.mezcla(g.rampa(d, 30, 200, 0, .30), c, lin("#a2afa9"))
    T._sale(g, c)
    return m


def pintar():
    hechos = {k: pintado("Referencia · " + k, k) for k in PALETA}
    for me in bpy.data.meshes:
        suelo = me.name.startswith("Plaza enlosada")
        for i, m in enumerate(me.materials):
            if not m:
                continue
            if m.name.startswith("Carpintería · "):
                clave = m.name.split(" · ", 1)[1].split(".")[0]
                if clave in CLAVES:
                    k = CLAVES[clave]
                    if suelo:
                        k = "suelo2" if clave in ("2", "4", "Adobe") else "suelo"
                    elif k == "muro" and me.name.startswith("Brocal"):
                        k = "cal"
                    me.materials[i] = hechos[k]


def valle_calido():
    """El resto del valle: luz dorada, verdes salvia y colinas que se van al gris azulado."""
    arbol = bpy.data.node_groups["Valle · Perspectiva aérea"]
    salida = next(n for n in arbol.nodes if n.type == "GROUP_OUTPUT")
    origen = salida.inputs[0].links[0].from_socket
    N, L = arbol.nodes.new, arbol.links.new
    tinte = N("ShaderNodeVectorMath")
    tinte.operation = "MULTIPLY"
    L(origen, tinte.inputs[0])
    tinte.inputs[1].default_value = (1.08, .95, .78)
    d = N("ShaderNodeCameraData").outputs["View Distance"]
    lejos = N("ShaderNodeMapRange")
    for k, v in (("From Min", 45), ("From Max", 320), ("To Min", 0), ("To Max", .55)):
        lejos.inputs[k].default_value = v
    L(d, lejos.inputs["Value"])
    mez = N("ShaderNodeMix")
    mez.data_type = "RGBA"
    L(lejos.outputs[0], mez.inputs[0])
    L(tinte.outputs[0], mez.inputs[6])
    mez.inputs[7].default_value = lin("#9fb0ae")
    L(mez.outputs[2], salida.inputs[0])


def cielo(nombre, noche=False):
    w = bpy.data.worlds.new("Carpintería · cielo de tarde dorada")
    g = G(arbol=w.node_tree)
    x, y, h = g.xyz(g.n("ShaderNodeTexCoord").outputs["Generated"])
    a = g.m("ARCTAN2", x, y)
    r = g.rgb(g.tex("cielo.jpg", g.vec(g.m("PINGPONG", g.suma(.5, g.por(a, .7)), 1), g.suma(.08, g.por(h, 1.9)), 0), ext="EXTEND")[0])[0]
    c = g.mezcla(g.rampa(h, .0, .10), lin("#f0e5c9"), lin("#c8d5d4"))
    c = g.mezcla(g.rampa(h, .08, .24), c, lin("#b3d0dd"))
    c = g.mezcla(g.rampa(h, .24, .70), c, lin("#86aec8"))
    nube = g.por(g.por(g.rampa(r, .08, .40), g.rampa(h, .01, .06)), g.rampa(h, .25, .45, .85, 0))
    c = g.mezcla(nube, c, lin("#f5e8c8"))
    bg = g.n("ShaderNodeBackground")
    g.con(c, bg.inputs[0])
    g.con(g.n("ShaderNodeLightPath").outputs["Is Camera Ray"], bg.inputs[1])
    g.con(bg.outputs[0], g.n("ShaderNodeOutputWorld").inputs[0])
    return w


def materiales_higuera():
    """Higuera en los verdes salvia del olivo de la referencia, con corteza del color de los postes."""
    P.BRUMA = bpy.data.node_groups["Valle · Perspectiva aérea"]
    m, g = P.mat("Higuera · Hoja", "Follaje olivo")
    v = g.suma(g.por(P.luz(g), .34), P.atributo(g))
    c = P.banda(g, v, [(.24, lin("#2f3820")), (.42, lin("#48522f")), (.58, lin("#636449")),
                       (.74, lin("#807e48")), (.92, lin("#b3a457"))])
    T._sale(g, c)
    return dict(hoja=m, corteza=pintado("Higuera · Corteza", "cedro"))


CA.revelar_valle, CA.pintar, CA.cielo, CA.H.materiales = valle_calido, pintar, cielo, materiales_higuera

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--ver", default="22,23,24,25,26,27,29")
    p.add_argument("--ancho", type=int, default=960)
    a = p.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    bpy.context.preferences.filepaths.save_version = 0
    escenas = CA.montar()
    for n, niveles in ((24, (.34, .45, .72)), (25, (.22, .31, .60))):
        cm = escenas[n].view_settings.curve_mapping
        for ch, v in enumerate(niveles):
            cm.curves[ch].points[-1].location = (1, v)
        cm.update()
    bpy.context.window.scene = escenas[22]
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(AQUI / "legacy" / "Valle_del_olivo_carpinteria_ref.blend"), compress=True)
    for n in map(int, a.ver.split(",")):
        s = escenas[n]
        s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = a.ancho, a.ancho * 9 // 16, 100
        s.eevee.taa_render_samples = 16
        s.render.filepath = str(AQUI / "planos" / f"taller_ref_{n}.png")
        bpy.ops.render.render(scene=s.name, write_still=True)
