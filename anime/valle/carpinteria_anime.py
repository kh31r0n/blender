"""Carpintería con colores de anime y la higuera en el patio, en una copia: Valle_del_olivo_carpinteria_higuera.blend.

    blender -b --factory-startup legacy/Valle_del_olivo_carpinteria.blend --python-exit-code 1 -P carpinteria_anime.py -- --ver 22,29

Usa el motor de fondo pintado del Templo v2. No cambia el archivo de la carpintería.
"""
import sys, argparse
from pathlib import Path
import bpy
from mathutils import Vector
AQUI = Path(__file__).resolve().parent
sys.path[:0] = [str(AQUI), str(AQUI.parent), str(AQUI.parent / "templo")]
import tema_anime as T
import pinceles as K
import pintura as P
import higuera as H
from pintura import G, t, mix, mat

X, Y, Z = 101, 47, 7.36       # centro del patio (carpinteria.py)


def sombra(base, f=.5, tono="Medio"):
    """Sombra honda con el color propio, virada a violeta: contraste de anime, sin velo pastel."""
    return mix(mix(t(base, "Medio"), t("Castaño"), .26), t("Violeta tarde", "Medio"), f * .28)


def recetas():
    cal, tapia = t("Crema casa"), t("Crema tapia")
    piedra = lambda a, b: (mix(a, b, .5), sombra("Crema cálida", .55), t("Crema tapia", "Claro"), dict(Variación=.10))
    madera = lambda base, f=.34, **aj: (t(base), mix(t(base, "Medio"), t("Violeta tarde", "Sombra"), f), t(base, "Claro"), dict(Escala=2.4, Filo=1.4, Radio=.3, **aj))
    liso = lambda base, f=.45, **aj: (t(base), sombra(base, f), t(base, "Claro"), dict(**aj))
    R = {str(i): piedra(a, b) for i, (a, b) in enumerate([
        (tapia, cal), (cal, t("Teja miel")), (tapia, t("Piedra rosada")), (cal, t("Piel trigueña")), (t("Piedra rosada"), cal), (tapia, cal)])}
    R.update({
        "Adobe": liso("Piel trigueña", .55), "Tierra": (mix(t("Teja miel"), cal, .55), sombra("Teja miel", .5), t("Crema casa"), dict(Filo=0.)),
        "Cal": liso("Crema tapia"), "Sombra": liso("Tinta sepia", .3),
        "Cal blanca": (mix(t("Crema tapia"), t("Flor crema", "Claro"), .40), mix(t("Crema casa", "Sombra"), t("Lavanda", "Sombra"), .55), t("Flor crema", "Claro"), dict(Variación=.04, Pincel=.8)),
        "Tinaja": liso("Naranja teja", .35, Filo=1.3), "Paño": liso("Coral", .35), "Lino": liso("Lino crudo", .45),
        "Parra": liso("Follaje fresco", .3, Filo=0.), "Vid": liso("Follaje bosque", .3, Filo=0.), "Uva": liso("Violeta tarde", .2),
        "Cedro": madera("Tronco rojizo"), "Viga": (t("Tronco rojizo", "Medio"), mix(t("Tronco rojizo", "Sombra"), t("Violeta noche"), .4), t("Tronco rojizo"), dict(Escala=2.4, Filo=1.6, Radio=.3)),
        "Nogal": madera("Tronco rojizo", .28), "Pino": madera("Madera dorada"), "Olmo": madera("Teja miel"),
        "Caña": madera("Concha dorada", .42), "Mimbre": madera("Madera dorada", .42), "Cuero": madera("Teja vieja"),
        "Azul": (mix(t("Cielo alpino"), t("Azul cobalto"), .35), mix(t("Azul cobalto", "Medio"), t("Violeta tarde"), .3), t("Cielo alpino", "Claro"), dict(Filo=1.5)),
        "Hierro": liso("Teja pizarra", .3, Filo=1.8), "Agua": liso("Azul cobalto", .25),
    })
    return R


def pintar():
    hechos = {}
    for clave, (sol, som, alto, aj) in recetas().items():
        m, g = mat("Anime · " + clave, "Crema casa")
        m.diffuse_color = sol
        aj = dict(dict(Rebote=1.6), **aj)
        o = g.grupo(K.manana(), Sol=sol, Sombra=som, Luz_alta=alto, Honda=mix(mix(t("Violeta noche", "Sombra"), t("Castaño", "Medio"), .5), som, .35),
                    Matiz_cálido=mix((1, 1, 1, 1), t("Durazno", "Claro"), .55), Matiz_frío=mix((1, 1, 1, 1), t("Lavanda clara", "Claro"), .7), **aj)
        T._sale(g, o["Color"])
        hechos[clave] = m
    n = 0
    for datos in (bpy.data.meshes, bpy.data.curves):
        for d in datos:
            for i, m in enumerate(d.materials):
                if m and m.name.startswith("Carpintería · "):
                    nuevo = hechos.get(m.name.split(" · ", 1)[1].split(".")[0])
                    if nuevo:
                        d.materials[i] = nuevo
                        n += 1
    print("Materiales repintados:", n)


def revelar_valle():
    """Todo el valle pasa por la perspectiva aérea: ahí se aclaran las sombras hacia el violeta y se aviva el color."""
    arbol = bpy.data.node_groups["Valle · Perspectiva aérea"]
    salida = next(n for n in arbol.nodes if n.type == "GROUP_OUTPUT")
    origen = salida.inputs[0].links[0].from_socket
    g = G.__new__(G)
    g.t = arbol
    N, L = arbol.nodes.new, arbol.links.new
    gris = N("ShaderNodeRGBToBW")
    L(origen, gris.inputs[0])
    peso = N("ShaderNodeMapRange")
    peso.inputs["From Min"].default_value, peso.inputs["From Max"].default_value = .02, .30
    peso.inputs["To Min"].default_value, peso.inputs["To Max"].default_value = .20, 0
    L(gris.outputs[0], peso.inputs["Value"])
    mez = N("ShaderNodeMix")
    mez.data_type = "RGBA"
    L(peso.outputs[0], mez.inputs[0])
    L(origen, mez.inputs[6])
    mez.inputs[7].default_value = mix(t("Lavanda", "Sombra"), t("Violeta tarde"), .35)
    vivo = N("ShaderNodeHueSaturation")
    vivo.inputs["Saturation"].default_value, vivo.inputs["Value"].default_value = 1.30, 1.12
    L(mez.outputs[2], vivo.inputs["Color"])
    L(vivo.outputs[0], salida.inputs[0])


def cielo(nombre, noche=False):
    w = bpy.data.worlds.new(nombre)
    g = G(arbol=w.node_tree)
    x, y, h = g.xyz(g.n("ShaderNodeTexCoord").outputs["Generated"])
    c = K.cielo_color(g, x, y, h)
    bg = g.n("ShaderNodeBackground")
    g.con(c, bg.inputs[0])
    g.con(g.n("ShaderNodeLightPath").outputs["Is Camera Ray"], bg.inputs[1])
    g.con(bg.outputs[0], g.n("ShaderNodeOutputWorld").inputs[0])
    return w


def montar():
    revelar_valle()
    pintar()
    viejo = bpy.data.objects["Olivo del taller"]
    sitio, grupos = viejo.location.copy(), list(viejo.users_collection)
    bpy.data.objects.remove(viejo)
    modelo = H.higuera(H.materiales())
    o = bpy.data.objects.new("Higuera del taller", None)
    o.instance_type, o.instance_collection = "COLLECTION", modelo
    o.location, o.scale = sitio, (.86,) * 3
    for c in grupos:
        c.objects.link(o)
    escenas = {int(s.name[:2]): s for s in bpy.data.scenes if s.name[:2] in ("22", "23", "24", "25", "26", "27", "28")}
    # Plano nuevo: bajo la higuera, con la puerta y el alero detrás, como en el video.
    s = escenas[22].copy()
    s.name, s.use_fake_user = "29  Bajo la higuera", True
    s.collection.objects.unlink(escenas[22].camera)
    d = bpy.data.cameras.new(s.name)
    d.lens, d.clip_start, d.clip_end = 34, .05, 1600
    cam = bpy.data.objects.new("Cámara " + s.name, d)
    s.collection.objects.link(cam)
    pos, mira = Vector((.5, -5.9, 1.45)), Vector((4.0, -1.0, 1.95))
    cam.location = Vector((X, Y, Z)) + pos
    cam.rotation_euler = (mira - pos).to_track_quat("-Z", "Y").to_euler()
    s.camera = cam
    escenas[29] = s
    dia = cielo("Carpintería · cielo anime")
    for n, sc in escenas.items():
        sc.world = dia
        luz = next((ob for ob in sc.collection.objects if ob.type == "LIGHT"), None)
        if luz:
            luz.data = luz.data.copy()
            luz.data.color = (1, 1, 1)
        if n in (24, 25):      # noche de anime: azul y legible, en vez de casi negra
            cm = sc.view_settings.curve_mapping
            for ch, v in enumerate((.34, .44, .86) if n == 24 else (.20, .30, .72)):
                p = cm.curves[ch].points[-1]
                p.location = (1, v)
            cm.update()
            sc.view_settings.exposure = -.25
    return escenas


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--ver", default="22,23,24,25,26,27,29")
    p.add_argument("--ancho", type=int, default=960)
    a = p.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    bpy.context.preferences.filepaths.save_version = 0
    escenas = montar()
    bpy.context.window.scene = escenas[29]
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(AQUI / "legacy" / "Valle_del_olivo_carpinteria_higuera.blend"), compress=True)
    for n in map(int, a.ver.split(",")):
        s = escenas[n]
        s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = a.ancho, a.ancho * 9 // 16, 100
        s.eevee.taa_render_samples = 16
        s.render.filepath = str(AQUI / "planos" / f"taller_anime_{n}.png")
        bpy.ops.render.render(scene=s.name, write_still=True)
