"""Gama de colores pintados con un solo selector por material (EEVEE).

    blender -b --factory-startup -P gama.py -- --salida ../Paleta_pintada.blend --lamina ../paleta_pintada.png

Cada material recibe un color (el que se ve al sol) y calcula sombra, medio, claro y trasluz con la regla de regla.json.
Los colores medidos en las referencias llevan su propia corrección, así que salen con sus tonos exactos.
"""
import json, os, sys, uuid
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(os.path.dirname(AQUI), "calle"))
from comun import *
import comun, nodos

J = json.load(open(os.path.join(AQUI, "regla.json"))); REGLA = J["regla"]
REGLA["hoja"]["sombra"]["k"][2] = .42; REGLA["hoja"]["medio"]["k"][2] = .62   # los verdes medidos casi no tienen azul y no lo fijan bien
BLANCO = {"obra": "#FFF3DC", "hoja": "#FCFABE", "flor": "#FFF8F0"}   # el claro es el color mezclado con este blanco
MED = J["medidas"]
_P = comun.PALETA; _H = comun.HOJAS; med = lambda n: tuple(MED[n])
# nombre: (color al sol) si es derivado, o (sombra, medio, sol, claro) si está medido
OBRA = {"Rojo colonial": _P["Muro rojo"][:4], "Amarillo sol": _P["Muro amarillo"][:4], "Blanco cal": _P["Cal"][:4], "Verde puerta": _P["Puerta verde"][:4], "Verde salvia": _P["Muro verde"][:4], "Naranja teja": _P["Muro naranja"][:4], "Crema casa": ("#A98A68", "#C9A67C", "#F3D7A9", "#FBE6C4"), "Crema tapia": med("Tapia"), "Rojo zócalo": med("Rojo zócalo"),
        "Barro": _P["Terracota"][:4], "Barro viejo": med("Barro viejo"), "Caoba": ("#2B1709", "#402C20", "#7E4C2D", "#BF8461"), "Madera de portón": med("Portón"), "Corteza cálida": ("#2C2210", "#5A4024", "#A9804A", "#E8C078"), "Corteza gris": ("#292517", "#4F432E", "#927A54", "#EFCC88"), "Piedra rosada": _P["Piedra del umbral"][:4],
        "Rosa buganvilla": "#F2709C", "Rosa palo": "#F6BFB2", "Coral": "#FF7D68", "Granate": "#B8404A", "Mostaza": "#E0A52F", "Melocotón": "#FFC08A", "Verde menta": "#A9DEC2", "Verde oliva": "#A3A650", "Turquesa": "#45C3B9", "Verde mar": "#2F9C93", "Azul cielo": "#86C5EE", "Azul cobalto": "#2F74D6", "Añil": "#4B5FC4", "Lila": "#BFA6E6", "Violeta": "#8D66C8", "Gris piedra": "#B9B4AC", "Carbón": "#4A4C58"}
# Medidos en el cuento de reference/monsterlab_dinh_phuong_anh (cielos, atardecer, noche lavanda y maderas); sus sombras salen de la regla.
OBRA.update({"Cielo alpino": "#219CCB", "Cielo de mañana": "#98C7DF", "Bruma azul": "#C5DCE6", "Azul de sombra": "#5E8EA8", "Noche azul": "#3F557C", "Niebla": "#A7ACB1", "Atardecer": "#D47C5E", "Trigo": "#D5B732", "Durazno": "#E79D72", "Luz de vela": "#F0C2A1", "Crema cálida": "#F7E2C9", "Madera dorada": "#B09176",
             "Lavanda clara": "#C6C2DC", "Lavanda": "#ADA4CB", "Violeta tarde": "#766DAC", "Violeta noche": "#645097", "Nieve lila": "#FAF7FA"})
TEJAS_ = {"Teja roja": TEJAS["Teja"], "Teja vieja": ("#4A281A", "#7F4B32", "#D1805B", "#F6AF88"), "Teja miel": "#EBAE66", "Teja verde vidriada": "#4FA36C", "Teja azul vidriada": "#3F7FCB", "Teja pizarra": "#8790A3"}
HOJAS_ = {"Follaje lima": ("#6E8C1F", "#A0B72C", "#EEF25B", "#FBFD90"), "Follaje fresco": med("Verde fresco"), "Follaje bosque": ("#2C4F12", "#436B1E", "#8CAA3C", "#D2E57A"), "Follaje banano": med("Banano"), "Follaje cocotero": med("Cocotero"), "Follaje lejano": med("Copa lejana"), "Follaje en sombra": ("#1E3904", "#33560A", "#7F9A16", "#C4CF4A"), "Musgo": med("Musgo"),
          "Arce naranja": med("Naranja arce"), "Arce rojo": ("#5E321D", "#983D17", "#D0592A", "#F18D43"), "Otoño amarillo": med("Amarillo otoño"), "Hoja seca": med("Hoja seca"), "Follaje granate": "#C2454A", "Follaje ciruelo": "#9A5A8E", "Follaje eucalipto": "#8FC4AE", "Follaje olivo": "#B4BE92",
          "Prado alpino": "#95BB50", "Prado dorado": "#D9CE43", "Abeto": "#347F58", "Abeto profundo": "#2A4C3B", "Salvia pálida": "#C3C993"}
# Medidos en cinco ilustraciones de naturaleza que dejó el usuario el 2026-12-23 (selva, estanque, claro, trigal y caracol): hojas en capas, de la luz amarilla del centro al verde azulado del marco.
HOJAS_.update({"Selva sol": ("#9DBA54", "#C6D264", "#E9F08A", "#FEFDDB"), "Selva tierna": ("#5D8A3E", "#7EA84A", "#A9C85C", "#E0EC94"), "Selva hoja": ("#2F5D40", "#4F8048", "#689A49", "#B8D063"), "Selva jade": ("#14533F", "#2D7A5C", "#4FA27E", "#B1D9A0"),
               "Selva turquesa": ("#12504F", "#256B62", "#40A99A", "#A8E0B4"), "Selva honda": ("#0C2E2C", "#184F4B", "#256B55", "#6FA86A"), "Selva noche": ("#061F24", "#0B3543", "#154E5B", "#3F8A86"), "Menta de claro": ("#54A0A0", "#75C2A2", "#ABEDC3", "#E4FBE0"), "Trigo tierno": ("#7EA057", "#AEC77A", "#D1DE92", "#F0F1D3")})
OBRA.update({"Luz de claro": ("#CEC981", "#E4DC90", "#F4EFAE", "#FEFDDB"), "Tronco rojizo": ("#4A2118", "#6A3322", "#A35A34", "#D9925C"), "Índigo de selva": ("#3B3A66", "#54558A", "#7C7FC0", "#B4B9EA"), "Naranja rana": ("#B5641C", "#D9822A", "#F6A63A", "#FFD98A"), "Amarillo caracol": ("#7D5A1F", "#B07F2E", "#DDB64C", "#F8E58A"),
             "Concha dorada": ("#6B3F18", "#A0662A", "#D8973A", "#FAD76A"), "Pardo oso": ("#4A2B1C", "#6B4028", "#96633E", "#D09A68"), "Zorro": ("#8E3A18", "#C05A24", "#EE7E35", "#FFBE80"), "Gris luna": ("#3E4A66", "#5D6C8C", "#8FA0BE", "#D5DEEE")})
# Medidos en las dos imágenes de Jesús que dejó el usuario el 2026-12-26 (anime/referencia; las zonas, en anime/medidas/medir_colores.py): piel, pelo, barba, telas, cuerda, cuero, tinta e iris.
OBRA.update({"Piel trigueña": ("#9C644E", "#AF7559", "#EAB68E", "#ECC09D"), "Castaño": ("#42281F", "#4A3128", "#7D553D", "#94684E"), "Brillo castaño": ("#4A3128", "#7D553D", "#94684E", "#AE7C5D"), "Castaño barba": ("#412B20", "#4A3225", "#6C4936", "#724D38"), "Lino crudo": ("#9A8671", "#BBA588", "#D5C3A5", "#E8D8BC"), "Manto teja": ("#573026", "#7D4836", "#9F5F44", "#B26F50"), "Brillo manto": ("#573026", "#7D4836", "#9F5F44", "#BA7654"),
             "Cuerda de yute": ("#6C4D31", "#917151", "#B89771", "#E2CDAE"), "Cuero curtido": ("#472F1F", "#593D2B", "#77533B", "#856147"), "Tinta sepia": ("#260F06", "#43291C", "#603E2D", "#7D553D"), "Miel de iris": ("#290E01", "#6C3E21", "#AC6840", "#B47649")})
FLORES = {"Flor de cerezo": med("Rosa cerezo"), "Flor rosa pálido": med("Rosa pálido"), "Flor blanca": med("Blanco flor"), "Flor de hibisco": med("Hibisco"), "Flor coral": med("Coral"), "Rosa nenúfar": ("#B8566A", "#DC7C84", "#F5A7A0", "#FFE0D4"), "Flor de buganvilla": "#EE4F9A", "Flor fucsia": "#D83A8C", "Flor de jacaranda": "#A48BEA", "Flor de lavanda": "#C3B2F2", "Flor de hortensia": "#7FA8F0", "Flor de guayacán": "#FFD63A", "Flor de flamboyán": "#FF6A32", "Flor melocotón": "#FFC9A0", "Flor crema": "#FFF0C2"}
FAM = {"Obra": (OBRA, "obra"), "Tejas": (TEJAS_, "obra"), "Hojas": (HOJAS_, "hoja"), "Flores": (FLORES, "flor")}
GAMA = {n: (f, r, v) for f, (d, r) in FAM.items() for n, v in d.items()}
_c = {}


def tono(sol, k, p): return tuple(max(0, min(1, k[i] * sol[i] ** p)) for i in range(3))


def grupo_tonos():
    """Color al sol -> sombra, medio, claro y trasluz (k · color^p por canal, en lineal)."""
    if "t" in _c: return _c["t"]
    g = G("MC Tonos"); c = g.entra("Color", "C", "#FB8762"); x = g.rgb(c); out = {}
    for n in ("Sombra", "Medio"):
        k = g.xyz(g.entra("k " + n, "V", (.5, .5, .5), panel="Regla")); p = g.entra("p " + n, val=1.0, panel="Regla"); s = g.n("ShaderNodeCombineColor")
        for i in range(3): g.con(g.m("MINIMUM", g.por(k[i], g.m("POWER", g.m("MAXIMUM", x[i], .002), p)), 1), s.inputs[i])
        out[n] = s.outputs[0]
    cl = g.mezcla(g.entra("Brillo", val=.35, lo=0, hi=1, panel="Regla"), c, g.entra("Blanco", "C", "#FFF3DC", panel="Regla"))
    g.sale(Sombra=("C", out["Sombra"]), Medio=("C", out["Medio"]), Claro=("C", cl), Trasluz=("C", g.mezcla(.5, out["Medio"], c))); _c["t"] = g.t; return g.t


def grupo_hoja():
    """Hoja o pétalo: luz directa, trasluz, nervios por UV y tono propio de cada hoja (atributo «tono»)."""
    if "h" in _c: return _c["h"]
    g = G("MC Hoja pintada"); s, me, so, cl, tr = [g.entra(n, "C", "#80C040") for n in ("Sombra", "Medio", "Sol", "Claro", "Trasluz")]; ne = g.entra("Nervios", val=.5, lo=0, hi=1); ft = g.entra("Fuerza del trasluz", val=.6, lo=0, hi=1); vt = g.entra("Variacion", val=.4, lo=0, hi=1); ex = g.entra("Luz extra", val=0.0, lo=0, hi=1)
    at = g.n("ShaderNodeAttribute", attribute_name="tono").outputs["Fac"]
    def luz(t): d = g.n(t); d.inputs[0].default_value = (1, 1, 1, 1); q = g.n("ShaderNodeShaderToRGB"); g.con(d.outputs[0], q.inputs[0]); return g.rgb(q.outputs[0])[0]
    v, b = g.suma(luz("ShaderNodeBsdfDiffuse"), ex), luz("ShaderNodeBsdfTranslucent"); c = g.mezcla(g.rampa(v, .02, .36), s, me); c = g.mezcla(g.por(g.rampa(b, .12, .7), ft), c, tr); c = g.mezcla(g.por(g.rampa(b, .5, 1.0), g.rampa(ft, .6, 1.0)), c, so); c = g.mezcla(g.rampa(v, .25, .62), c, so); c = g.mezcla(g.rampa(v, .72, 1.08), c, cl)
    x, y, _ = g.xyz(g.n("ShaderNodeUVMap").outputs[0]); q = g.m("ABSOLUTE", g.resta(x, .5)); n = g.rampa(q, .06, .015); la = g.rampa(g.m("PINGPONG", g.suma(g.por(y, 7), g.por(q, -3)), .5), .10, .02)
    c = g.vm("SCALE", c, esc=g.suma(1, g.por(g.m("MAXIMUM", n, g.por(la, .4)), ne))); c = g.vm("SCALE", c, esc=g.suma(g.resta(1, g.por(vt, .5)), g.por(at, vt))); g.sale(Color=("C", g.hsv(c, g.suma(.488, g.por(at, .024))))); _c["h"] = g.t; return g.t


def grupo_final(fam):
    """El grupo que ve el usuario: un color, y la regla plegada."""
    if fam in _c: return _c[fam]
    g = G({"Obra": "Pintado: obra", "Tejas": "Pintado: teja", "Hojas": "Pintado: hoja", "Flores": "Pintado: flor"}[fam]); c = g.entra("Color", "C", "#FB8762", desc="Color de la superficie al sol; los demás tonos se calculan"); kw = {"Color": c}
    ob = fam in ("Obra", "Tejas"); aj = {"Obra": (("Variacion", .10), ("Escala", 1.2), ("Estuco", .4), ("Luz extra", 0.0)), "Tejas": (("Variacion", .14), ("Escala", 2.0)), "Hojas": (("Nervios", .5), ("Fuerza del trasluz", .6), ("Variacion", .4), ("Luz extra", 0.0)), "Flores": (("Nervios", .0), ("Fuerza del trasluz", 1.0), ("Variacion", .22), ("Luz extra", 0.0))}[fam]; e = {n: g.entra(n, val=v, lo=0, hi=20 if n == "Escala" else 1, panel="Acabado") for n, v in aj}
    kw["Brillo"] = g.entra("Brillo", val=.35, lo=0, hi=1, panel="Regla"); kw["Blanco"] = g.entra("Blanco", "C", "#FFF3DC", panel="Regla")
    for n in ("Sombra", "Medio"): kw["k " + n] = g.entra("k " + n, "V", (.5, .5, .5), panel="Regla"); kw["p " + n] = g.entra("p " + n, val=1.0, panel="Regla")
    t = g.grupo(grupo_tonos(), **kw); q = dict(Sombra=t["Sombra"], Medio=t["Medio"], Sol=c, Claro=t["Claro"], **e)
    if fam == "Tejas": at = g.n("ShaderNodeAttribute", attribute_name="tono", attribute_type="INSTANCER").outputs["Fac"]; o = g.grupo(comun.grupo_color(), Tono=at, Variacion_de_tono=.5, Contacto=.6, **q); col = g.hsv(o[0], g.suma(.485, g.por(at, .03)), g.suma(.85, g.por(at, .25)))
    elif ob: at = g.n("ShaderNodeAttribute", attribute_name="tono").outputs["Fac"]; col = g.grupo(comun.grupo_color(), Tono=at, Variacion_de_tono=.10, **q)[0]
    else: col = g.grupo(grupo_hoja(), Trasluz=t["Trasluz"], **q)[0]
    em = g.n("ShaderNodeEmission"); g.con(col, em.inputs[0]); g.sale(Shader=("S", em.outputs[0])); _c[fam] = g.t; return g.t


def material(n, color=None, base=None, **ajustes):
    """Material de la gama. Con «base» y «color» crea uno nuevo que hereda el carácter de otro."""
    m = bpy.data.materials.get(n)
    if m: return m
    fam, reg, v = GAMA[base or n]; m = bpy.data.materials.new(n); g = G(arbol=m.node_tree); nd = g.n("ShaderNodeGroup", node_tree=grupo_final(fam), name="Pintado", width=260); I = nd.inputs; sol = color or (v if isinstance(v, str) else v[2]); I["Color"].default_value = lin(sol)
    bl, so = lin(BLANCO[reg])[:3], lin(sol)[:3]; I["Blanco"].default_value = lin(BLANCO[reg])
    if not isinstance(v, str): a, b = lin(v[3])[:3], lin(v[2])[:3]; d = [bl[j] - b[j] for j in range(3)]; I["Brillo"].default_value = max(.05, min(.8, sum((a[j] - b[j]) * d[j] for j in range(3)) / max(1e-4, sum(x * x for x in d))))
    for t, i in (("Sombra", 0), ("Medio", 1)):
        r = REGLA[reg][t.lower()]; p, k = r["p"], r["k"]
        if not isinstance(v, str): a, b = lin(v[i])[:3], lin(v[2])[:3]; k = [min(4, a[j] / max(b[j], .002) ** p) for j in range(3)]   # corrección: con su color da el tono medido
        I["k " + t].default_value = k; I["p " + t].default_value = p
    for k, x in ajustes.items(): I[k.replace("_", " ")].default_value = x
    o = g.n("ShaderNodeOutputMaterial"); g.con(nd.outputs[0], o.inputs[0]); m.diffuse_color = lin(sol); return m


for _n in GAMA: comun.EXTRA[_n] = material


def flor(m, p, eje, r, mt, petalos=5, centro="Flor de guayacán", ancho=.8, copa=.35, giro=0.0, tono_=.5, forma="corazon", n=4):
    """Flor de pétalos sueltos sobre el punto p, abierta hacia «eje»."""
    e = Vector(eje).normalized(); a = e.orthogonal().normalized(); b = e.cross(a)
    for i in range(petalos): t = giro + 2 * math.pi * i / petalos; d = a * math.cos(t) + b * math.sin(t); m.hoja(p, d + e * copa, e - d * copa, r, r * ancho, mt, forma, .35, .12, max(0, min(1, tono_ + .12 * (i % 3 - 1))), n, 1)
    if centro: m.hoja(Vector(p) + e * r * .02, e, a, r * .30, r * .16, centro, "oval", 0, .2, .6, 3, 1)


def muestra(n, fam, M):
    """Objeto de muestra de un metro, centrado en el origen de M."""
    import plantas as pl, arquitectura as ar
    rr = __import__("random").Random(n)
    if fam == "Obra": m = Malla(n); m.caja((-.42, -.1, -.42), (.42, .3, .42), n); m.torno([(.001, -.42), (.16, -.42), (.16, .1), (.13, .2), (.001, .2)], n, (.12, -.32, 0)); o = m.hecho(None, .03); o.matrix_world = M; return
    if fam == "Tejas": o = ar.tejado(n, M @ Matrix.Translation((-.46, -.1, -.40)) @ Matrix.Rotation(R(52), 4, "X"), .80, .55, n, (.19, .33), tabla=False); return
    m = Malla(n)
    for _ in range(150 if fam == "Hojas" else 34):
        d = Vector((rr.gauss(0, 1), rr.gauss(-.3, 1), rr.gauss(.1, 1))).normalized(); p = d * rr.uniform(.22, .40)
        if fam == "Hojas": m.hoja(p, d * .6 + pl.pol(rr.uniform(0, 6.3), rr.uniform(-.6, .3)), d + Vector((.2, -.6, .7)), .26 * rr.uniform(.7, 1.1), .15, n, "oval", .7, .25, rr.random(), 6, 2)
        else: flor(m, p, d + Vector((.1, -.7, .3)), .17 * rr.uniform(.8, 1.1), n, giro=rr.random() * 6, tono_=rr.random(), centro="Flor de guayacán" if n != "Flor de guayacán" else "Flor de flamboyán")
    m.hecho().matrix_world = M


def main():
    A = sys.argv[sys.argv.index("--") + 1:]; arg = lambda k, d=None: A[A.index("--" + k) + 1] if "--" + k in A else d
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.preferences.filepaths.save_version = 0; sc = bpy.context.scene; NC = 12; cel = 1.12; pos = {}; fila = 0
    for f, (d, _) in FAM.items():
        for i, n in enumerate(d): pos[n] = (i % NC, fila + i // NC); muestra(n, f, Matrix.Translation(((i % NC) * cel, 0, -(fila + i // NC) * cel)))
        fila += (len(d) - 1) // NC + 1
    s = bpy.data.objects.new("Sol", bpy.data.lights.new("Sol", "SUN")); s.data.energy = 3.75; s.data.angle = .01; s.rotation_euler = Vector((-.62, .62, -.62)).to_track_quat("-Z", "Y").to_euler(); sc.collection.objects.link(s); w = bpy.data.worlds.new("w"); w.node_tree.nodes["Background"].inputs[1].default_value = 0; sc.world = w
    c = bpy.data.objects.new("c", bpy.data.cameras.new("c")); c.data.type = "ORTHO"; W, H = NC * cel, fila * cel; c.data.ortho_scale = max(W, H); c.location = ((NC - 1) * cel / 2, -20, -(fila - 1) * cel / 2); c.rotation_euler = (R(90), 0, 0); sc.collection.objects.link(c); sc.camera = c; px = 200
    sc.render.engine = "BLENDER_EEVEE"; sc.eevee.taa_render_samples = 32; sc.view_settings.view_transform = "Standard"; sc.render.film_transparent = True; sc.render.resolution_x, sc.render.resolution_y = NC * px, fila * px; sc.render.filepath = os.path.abspath(arg("lamina")); bpy.ops.render.render(write_still=True)
    import numpy as np
    im = bpy.data.images.load(sc.render.filepath); a = np.empty(NC * px * fila * px * 4, np.float32); im.pixels.foreach_get(a); a = a.reshape(fila * px, NC * px, 4); bpy.data.images.remove(im)
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    cat = lambda f: str(uuid.uuid5(uuid.NAMESPACE_URL, "paleta-pintada/" + f)); k = 0
    for n, (f, _, v) in GAMA.items():
        m = material(n); m.asset_mark(); m.asset_data.catalog_id = cat(f); m.asset_data.description = ("Medido en las referencias. " if not isinstance(v, str) else "Derivado de la gama. ") + "Cambia «Color» y los demás tonos se calculan"; x, y = pos[n]; q = a[(fila - 1 - y) * px:(fila - y) * px, x * px:(x + 1) * px]; pv = m.preview_ensure(); pv.image_size = (px, px); pv.image_pixels_float.foreach_set(q.ravel()); k += 1
    bpy.data.orphans_purge(do_recursive=True); bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(arg("salida")), compress=True); json.dump(pos, open(os.path.join(AQUI, "posiciones.json"), "w"), ensure_ascii=False); print("GAMA", k, {f: len(d) for f, (d, _) in FAM.items()})


if __name__ == "__main__": main()
