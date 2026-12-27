"""Lo que manejan los hombres del pueblo: red de lanzar con su cabo, banco de la barca y remos.

La red es una sola malla con una forma por faena (FORMAS) y los hilos dibujados por el material, así que puede pasar de una forma a otra al animar. Los remos siguen a las manos y giran en su
tolete. faenas.poner() enseña solo lo que usa cada pose.
"""
import math
import papel as L, pintura as PT
import bpy, bmesh
import numpy as np
from mathutils import Vector
import acabado as A, tema_anime as T
from tema_anime import G
from traje import Pieza, caras
from cabeza import catmull, curva, paso

NV, NU, PLOMOS = 144, 56, 36   # puntos alrededor, del centro a la orilla, y piedras de la orilla


def _colgada(camino, radios, pliegue, giro=0.0):
    """Red en aros horizontales por un camino (x, y, z) con su medio ancho en x e y; pliegue: hondura de los pliegues en metros, por tramo."""
    n = len(camino); t = np.linspace(0, 1, NU); C = catmull(np.array(camino, float), t=t); R = catmull(np.array(radios, float), t=t); h = np.interp(t, np.linspace(0, 1, n), pliegue); u = 2 * np.pi * np.arange(NV) / NV; on = np.sin(9 * u + 1.2) * .6 + np.sin(14 * u + .4) * .4; f = 1 + (h / np.maximum(R.mean(1), .01))[:, None] * on
    x, y = R[:, :1] * f * np.cos(u), R[:, 1:] * f * np.sin(u); c, s = math.cos(giro), math.sin(giro); z = C[:, 2:] + .35 * h[:, None] * np.sin(5 * u + 2 + 4 * t[:, None]); return np.stack([C[:, :1] + x * c - y * s, C[:, 1:2] + x * s + y * c, np.maximum(z, .012 + .010 * (1 + on) * paso(-C[:, 2:], -.30, -.05))], -1)


def _abierta(centro=(.05, -1.95, 1.46), radio=1.02, hondo=.40, inclina=-24):
    u = 2 * np.pi * np.arange(NV) / NV; t = np.linspace(0, 1, NU)[:, None]; r = radio * t ** .92 * (1 + .035 * np.sin(6 * u + 1) * t); x, y = r * np.cos(u) * 1.12, r * np.sin(u); z = -hondo * t ** 1.7 + .060 * np.sin(8 * u) * t ** 3 + .04 * np.sin(3 * u + 1) * t; q = math.radians(inclina); return np.stack([centro[0] + x, centro[1] + y * math.cos(q) - z * math.sin(q), centro[2] + y * math.sin(q) + z * math.cos(q)], -1)


def formas():
    return {"en las manos": _colgada([(-.375, -.150, 1.045), (-.375, -.150, .985), (-.385, -.165, .80), (-.395, -.175, .58), (-.400, -.180, .36)], [(.05, .20), (.07, .24), (.11, .26), (.15, .28), (.17, .30)], [.004, .016, .030, .042, .050], .55),
            "en el aire": _abierta(),
            "recogida": _colgada([(.100, -.440, .900), (.010, -.530, .790), (-.060, -.640, .600), (-.070, -.820, .300), (-.060, -1.060, .060), (-.050, -1.300, .020)], [(.030, .026), (.036, .030), (.060, .050), (.120, .110), (.330, .300), (.560, .520)], [.004, .008, .016, .030, .050, .050]),
            "en el suelo": _colgada([(.020, -.425, .665), (.015, -.450, .600), (-.010, -.490, .420), (-.090, -.560, .220), (-.170, -.660, .050), (-.215, -.700, .018)], [(.100, .030), (.110, .045), (.110, .075), (.150, .115), (.250, .210), (.330, .300)], [.006, .014, .026, .036, .050, .045])}


def material(color="Red de cáñamo", nu=52, nv=30, w=.085):
    """Hilos en rombos sobre la UV y lo demás, transparente; la orilla es una cuerda."""
    m = bpy.data.materials.new("Red"); g = G(arbol=m.node_tree); u, v, _ = g.xyz(g.n("ShaderNodeUVMap", uv_map="UV").outputs[0]); fr = lambda x: g.m("ABSOLUTE", g.resta(g.m("FRACT", x), .5)); a, b = g.suma(g.por(u, nu), g.por(v, nv)), g.resta(g.por(u, nu), g.por(v, nv)); hilo = g.m("MAXIMUM", g.rampa(fr(a), .5 - w, .5 - w * .6), g.rampa(fr(b), .5 - w, .5 - w * .6)); hilo = g.m("MAXIMUM", hilo, g.rampa(v, .972, .976)); nudo = g.por(g.rampa(fr(a), .36, .42), g.rampa(fr(b), .36, .42)); T._sale(g, g.mezcla(nudo, T.tono(color), T.tono(color, "Sombra")))
    sal = next(n for n in m.node_tree.nodes if n.type == "OUTPUT_MATERIAL"); em = sal.inputs[0].links[0].from_socket; mx, tr = g.n("ShaderNodeMixShader"), g.n("ShaderNodeBsdfTransparent"); g.con(hilo, mx.inputs[0]); g.con(tr.outputs[0], mx.inputs[1]); g.con(em, mx.inputs[2]); g.con(mx.outputs[0], sal.inputs[0]); m.surface_render_method = "DITHERED"; m.use_transparent_shadow = True; m.diffuse_color = T.lin_de(color); return m


def _objeto(nombre, V, F, uv, mats, claves=None):
    me = bpy.data.meshes.new(nombre); me.from_pydata(np.asarray(V).tolist(), [], F); me.polygons.foreach_set("use_smooth", [True] * len(F)); o = bpy.data.objects.new(nombre, me); bpy.context.scene.collection.objects.link(o); [me.materials.append(m) for m in mats]
    if uv is not None:
        c = me.uv_layers.new(name="UV"); q = np.array([uv[v] for f in F for v in f]); k = 0
        for f in F:
            s = q[k:k + len(f), 0]
            if s.max() - s.min() > .5: s[s < .5] += 1
            k += len(f)
        c.data.foreach_set("uv", q.astype(np.float32).ravel())
    if claves:
        o.shape_key_add(name="Reposo", from_mix=False)
        for n, P in claves.items(): k = o.shape_key_add(name=n, from_mix=False); k.data.foreach_set("co", np.asarray(P, np.float32).ravel())
    return o


def red(color="Red de cáñamo"):
    """Red y cabo. Las piedras de la orilla van en la misma malla, para que la sigan en todas las formas."""
    fo = formas(); th = np.linspace(0, np.pi, 6); fi = 2 * np.pi * np.arange(8) / 8; bola = np.array([(math.sin(a) * math.cos(b), math.sin(a) * math.sin(b), math.cos(a)) for a in th for b in fi]) * .017; fb = caras(6, 8, True); js = np.round(np.arange(PLOMOS) * NV / PLOMOS).astype(int)
    con = lambda G_: np.concatenate([G_.reshape(-1, 3)] + [bola + G_[-1, j] for j in js]); F = caras(NU, NV, True); F += [tuple(NU * NV + k * len(bola) + v for v in f) for k in range(PLOMOS) for f in fb]; uv = np.concatenate([np.stack(np.meshgrid(np.arange(NV) / NV, np.linspace(0, 1, NU)), -1).reshape(-1, 2)] + [np.tile([.2, 1.0], (len(bola), 1))] * PLOMOS)
    claves = {n: con(g) for n, g in fo.items()}; o = _objeto("Red", next(iter(claves.values())), F, uv, [material(color)], claves)
    # cabo: del centro de la red a la mano derecha
    ca = {"en las manos": [(-.500, .080, 1.03), (-.47, .02, 1.05), (-.42, -.07, 1.05), (-.375, -.15, 1.045)], "en el aire": [(-.170, -.640, 1.50), (-.16, -.95, 1.40), (-.05, -1.45, 1.42), (.05, -1.95, 1.46)], "recogida": [(.30, -.05, .06), (.24, -.16, .40), (.16, -.33, .82), (.100, -.440, .900)], "en el suelo": [(-.42, -.62, .015), (-.30, -.72, .015), (-.14, -.55, .30), (.02, -.425, .665)]}
    import prendas as PR; tubo = {n: PR.cano("c", catmull(np.array(p, float), 40), .0045, "cordel") for n, p in ca.items()}; p = next(iter(tubo.values())); c = _objeto("Cabo de la red", p.V, p.F, p.uv, [PT.liso("Cabo de la red", color, .62, 0)], {n: q.V for n, q in tubo.items()}); T.linea(c, PT.TINTA, .0014, 1); return [o, c]


def _caja(nombre, x, y, z, mats, bisel=.008):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts: v.co = Vector([(a[0] + a[1]) / 2 + c * (a[1] - a[0]) for a, c in zip((x, y, z), v.co)])
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bisel, segments=2, affect="EDGES"); me = bpy.data.meshes.new(nombre); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(nombre, me); bpy.context.scene.collection.objects.link(o); [me.materials.append(m) for m in mats]; return o


ASIENTO = .370   # alto del banco: lo que mide el asiento en la pose «Sentado» (caidas.py lo imprime)
TOLETE = (.700, -.300, .770)   # donde gira cada remo


def madera(color="Cuero crudo"):
    m = bpy.data.materials.new("Madera"); g = G(arbol=m.node_tree); x, y, z = g.xyz(g.n("ShaderNodeTexCoord").outputs["Object"]); v = g.ruido(g.vec(g.por(x, 3), g.por(y, 60), 0), 1); t = g.suma(g.suma(.52, g.por(g.resta(v, .5), .8)), A.luz_viva(g, .25)); T._sale(g, A.rampa(g, t, color, PT.RAMPA)); m["gama"] = color; m.diffuse_color = T.lin_de(color); return m


def banco_y_remos(r):
    ma = madera(); AS = ASIENTO + r.delta_location.z; b = _caja("Banco", (-.46, .46), (.010, .275), (AS - .045, AS), [ma]); pa = [_caja(f"Pata del banco {i + 1}", (x - .03, x + .03), (.035, .25), (0, AS - .044), [ma]) for i, x in enumerate((-.38, .38))]; sal = [b, *pa]
    for o in sal: T.linea(o, PT.TINTA, .0032, 1)
    for la, s in (("L", 1), ("R", -1)):
        t = bpy.data.objects.new(f"Tolete.{la}", None); t.location = (s * TOLETE[0], *TOLETE[1:]); t.empty_display_size = .05; bpy.context.scene.collection.objects.link(t); y = np.array([-.10, -.095, 0, .10, 1.55, 1.70, 1.80, 2.02, 2.06]); a = np.array([.013, .018, .018, .019, .022, .030, .070, .078, .060]); g_ = np.array([.013, .018, .018, .019, .022, .018, .011, .008, .006]); n = 14; u = 2 * np.pi * np.arange(n) / n   # mango, caña y pala
        V = np.stack([a[:, None] * np.cos(u), np.repeat(y[:, None], n, 1), g_[:, None] * np.sin(u)], -1).reshape(-1, 3); F = [f[::-1] for f in caras(len(y), n, True)] + [tuple(range(n)), tuple(range((len(y) - 1) * n, len(y) * n))[::-1]]; o = _objeto(f"Remo.{la}", V, F, None, [ma]); bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free(); T.linea(o, PT.TINTA, .0030, 1)
        c = o.constraints.new("COPY_LOCATION"); c.target = r; c.subtarget = f"corazon1.{la}"; c.head_tail = .75; c = o.constraints.new("DAMPED_TRACK"); c.target = t; c.track_axis = "TRACK_Y"; sal += [o, t]
    return sal


QUE = {"Red": ("Red", "Cabo de la red"), "Banco": ("Banco", "Pata del banco"), "Remos": ("Remo", "Tolete")}


def construir(r):
    os_ = red() + banco_y_remos(r); c = bpy.data.collections.new("Utensilios"); bpy.context.scene.collection.children.link(c)
    for o in os_:
        for w in list(o.users_collection): w.objects.unlink(o)
        c.objects.link(o)
    enseñar(()); return c


def enseñar(cosas):
    """Deja a la vista solo los utensilios de la pose: ("Red: en el aire", "Banco"…)."""
    c = bpy.data.collections.get("Utensilios")
    if not c: return
    ve = [n for q in cosas for n in QUE[q.split(":")[0]]]; forma = next((q.split(": ")[1] for q in cosas if q.startswith("Red")), None)
    for o in c.objects:
        o.hide_render = o.hide_viewport = not any(o.name.startswith(n) and not (n == "Red" and o.name != "Red") for n in ve)
        if forma and o.type == "MESH" and o.data.shape_keys:
            for k in o.data.shape_keys.key_blocks[1:]: k.value = float(k.name == forma)
