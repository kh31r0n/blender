"""Telón de cielo pintado: degradado medido y nubes recortadas de cielo.jpg, recoloreadas y colocadas por píxeles de la referencia."""
import comun
from comun import G, P, R, bpy


def cielo(grad, nubes, colores=("#98CEF8", "#CFE6F8", "#FDFCFA"), cortes=((.42, .84), (.78, .98)), D=300, m=60, P=P):
    """grad: [(y en px, color)] de arriba abajo. nubes: dicts con x, y, an, al en px, u, v (recorte de cielo.jpg), giro, borde y fuerza. D ≤ 300: el espejo plano de EEVEE pierde lo que está más lejos."""
    W, H = comun.AN, comun.AL; e = [P(x, y, D) for x, y in ((-m, H + m), (W + m, H + m), (W + m, -m), (-m, -m))]; me = bpy.data.meshes.new("Cielo"); me.from_pydata([tuple(v) for v in e], [], [(0, 1, 2, 3)]); u = me.uv_layers.new(name="UV"); u.data.foreach_set("uv", [-m / W, 1 + m / H, 1 + m / W, 1 + m / H, 1 + m / W, -m / H, -m / W, -m / H])
    o = bpy.data.objects.new("Cielo", me); bpy.context.scene.collection.objects.link(o); mt = bpy.data.materials.new("Cielo medido"); g = G(arbol=mt.node_tree); x, y, _ = g.xyz(g.n("ShaderNodeUVMap").outputs[0]); c = grad[0][1]   # UV: x a la derecha, y hacia abajo, en fracción de la imagen
    for (y0, _), (y1, col) in zip(grad, grad[1:]): c = g.mezcla(g.rampa(y, y0 / H, y1 / H), c, col)
    for q in nubes:
        k = W / H; p = g.gira(g.vec(g.por(g.resta(x, q["x"] / W), k), g.resta(q["y"] / H, y)), q.get("giro", 0)); a, b, _ = g.xyz(p); a = g.suma(g.m("DIVIDE", a, q["an"] / H), .5); b = g.suma(g.m("DIVIDE", b, q["al"] / H), .5); (u0, u1), (v0, v1), bo = q["u"], q["v"], q.get("borde", .12)
        r = g.rgb(g.tex("cielo.jpg", g.vec(g.suma(u0, g.por(a, u1 - u0)), g.suma(v0, g.por(b, v1 - v0))), ext="EXTEND")[0])[0]; w = g.por(g.por(g.rampa(a, 0, bo), g.rampa(a, 1, 1 - bo)), g.por(g.rampa(b, 0, q.get("base", .16)), g.rampa(b, 1, .93)))
        n = g.mezcla(g.rampa(r, *cortes[0]), colores[0], colores[1]); n = g.mezcla(g.rampa(r, *cortes[1]), n, colores[2]); c = g.mezcla(g.por(g.por(g.rampa(r, *q.get("umbral", (.05, .30))), w), q.get("fuerza", 1.0)), c, n, modo="LIGHTEN")
    e = g.n("ShaderNodeEmission"); g.con(c, e.inputs[0]); s = g.n("ShaderNodeOutputMaterial"); g.con(e.outputs[0], s.inputs[0]); me.materials.append(mt); o.visible_shadow = False; return o
