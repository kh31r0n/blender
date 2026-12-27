"""«Por fuera»: modificador de Geometry Nodes que deja cada tela por fuera de lo que cubre, en cualquier pose y sin simulación.

Va detrás del esqueleto. Para cada punto mira, desde atrás o desde delante (atributo «empuje»: +1 espalda, -1 frente, 0 no se toca), dónde está la superficie que hay que cubrir y, si la tela
queda por dentro, la saca lo justo; el empujón se reparte por los vecinos para que caiga suave.

    manto      por detrás de las mangas y de la falda          túnica     por fuera de las pantorrillas          mangas     por delante del cuerpo y de la faja
"""
import hojas as H
import bpy
import numpy as np
from cabeza import paso

GRUPO, CABEN, LARGO = "Por fuera", 5, .34   # LARGO: metros en los que se apaga el empujón hacia abajo


def grupo():
    t = bpy.data.node_groups.get(GRUPO)
    if t: return t
    t = bpy.data.node_groups.new(GRUPO, "GeometryNodeTree"); t.is_modifier = True; I = t.interface; I.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry"); I.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    for i in range(CABEN): I.new_socket(f"Cubre {i + 1}", in_out="INPUT", socket_type="NodeSocketObject")
    for n, v, a, b, d in (("Margen", .006, 0, .05, "Separación con lo que cubre, en metros"), ("Tope", 1.0, 0, 1, "Si está más hondo que esto, no se toca"), ("Desde", -10, -10, 10, "Solo actúa más allá de esta distancia del eje, hacia el lado del empuje")): s = I.new_socket(n, in_out="INPUT", socket_type="NodeSocketFloat"); s.default_value, s.min_value, s.max_value, s.description = v, a, b, d
    s = I.new_socket("Alisado", in_out="INPUT", socket_type="NodeSocketInt"); s.default_value, s.min_value, s.max_value = 14, 0, 60
    N, L = t.nodes, t.links; n = lambda k, **a: [setattr(q := N.new(k), x, v) for x, v in a.items()] and q or N.new(k); con = lambda a, b: L.new(a, b)
    def m(op, a, b=None, c=None):
        q = N.new("ShaderNodeMath"); q.operation = op
        for x, i in zip((a, b, c), q.inputs):
            if x is None: continue
            if isinstance(x, (int, float)): i.default_value = x
            else: con(x, i)
        return q.outputs[0]
    E = N.new("NodeGroupInput").outputs; S = N.new("NodeGroupOutput"); re = N.new("GeometryNodeJoinGeometry")   # objetos sueltos: una colección fuera de la escena llega vacía
    for i in range(CABEN): q = N.new("GeometryNodeObjectInfo"); q.transform_space = "RELATIVE"; con(E[f"Cubre {i + 1}"], q.inputs["Object"]); con(q.outputs["Geometry"], re.inputs[0])
    at = N.new("GeometryNodeInputNamedAttribute"); at.data_type = "FLOAT"; at.inputs["Name"].default_value = "empuje"; e = at.outputs["Attribute"]; sg = m("SIGN", e); po = N.new("GeometryNodeInputPosition"); se = N.new("ShaderNodeSeparateXYZ"); con(po.outputs[0], se.inputs[0]); x, y, z = se.outputs
    def vec(a, b, c):
        q = N.new("ShaderNodeCombineXYZ")
        for v, i in zip((a, b, c), q.inputs):
            if isinstance(v, (int, float)): i.default_value = v
            else: con(v, i)
        return q.outputs[0]
    rc = N.new("GeometryNodeRaycast"); con(re.outputs[0], rc.inputs["Target Geometry"]); con(vec(x, m("MULTIPLY", sg, 2.0), z), rc.inputs["Source Position"]); con(vec(0, m("MULTIPLY", sg, -1.0), 0), rc.inputs["Ray Direction"]); rc.inputs["Ray Length"].default_value = 4.0; hp = N.new("ShaderNodeSeparateXYZ"); con(rc.outputs["Hit Position"], hp.inputs[0])
    d = m("MULTIPLY", m("MAXIMUM", m("MULTIPLY_ADD", sg, m("SUBTRACT", hp.outputs[1], y), E["Margen"]), 0.0), rc.outputs["Is Hit"]); d = m("MULTIPLY", d, m("LESS_THAN", d, E["Tope"])); d = m("MULTIPLY", d, m("GREATER_THAN", m("MULTIPLY", sg, y), E["Desde"])); d = m("MULTIPLY", d, e)   # con signo
    def atr(nombre, tipo="FLOAT"): q = N.new("GeometryNodeInputNamedAttribute"); q.data_type = tipo; q.inputs["Name"].default_value = nombre; return next(o for o in q.outputs if o.enabled and o.name == "Attribute")
    ac = N.new("GeometryNodeAccumulateField"); ac.data_type = "FLOAT"; ac.domain = "POINT"; con(m("MULTIPLY", d, atr("cae")), next(q for q in ac.inputs if q.enabled and q.name == "Value")); con(atr("hilo", "INT"), ac.inputs["Group ID"]); a = m("MULTIPLY", next(o for o in ac.outputs if o.enabled and o.name == "Leading"), atr("sube")); mm = N.new("GeometryNodeFieldMinAndMax"); mm.data_type = "FLOAT"; mm.domain = "POINT"; con(m("ABSOLUTE", d), next(q for q in mm.inputs if q.enabled and q.name == "Value")); con(atr("hilo", "INT"), mm.inputs["Group ID"]); a = m("MINIMUM", m("ABSOLUTE", a), next(o for o in mm.outputs if o.enabled and o.name == "Max"))   # por cada hilo, de arriba abajo: la tela cuelga desde donde la empujan
    d = m("MULTIPLY", sg, m("MAXIMUM", m("ABSOLUTE", d), a))
    bl = N.new("GeometryNodeBlurAttribute"); bl.data_type = "FLOAT"; con(d, bl.inputs["Value"]); con(E["Alisado"], bl.inputs["Iterations"]); b = bl.outputs[0]; k = m("GREATER_THAN", m("ABSOLUTE", d), m("ABSOLUTE", b)); q = m("MULTIPLY_ADD", m("SUBTRACT", d, b), k, b)
    sp = N.new("GeometryNodeSetPosition"); con(E["Geometry"], sp.inputs["Geometry"]); con(vec(0, q, 0), sp.inputs["Offset"]); con(sp.outputs[0], S.inputs[0]); return t


def poner(o, empuje, cubre, margen=.006, tope=1.0, alisado=14, desde=-10.0, caida=None):
    """Añade el modificador a la prenda o, detrás del esqueleto. empuje: valor por vértice; cubre: objetos que quedan debajo; caida: (alturas en metros, columnas) de una rejilla que cuelga."""
    if caida is not None: h, nv = caida; H_ = np.asarray(h).reshape(-1, nv); dz = np.maximum(-np.gradient(H_, axis=0), 0); at = o.data.attributes; at.new("cae", "FLOAT", "POINT").data.foreach_set("value", (4.0 * np.exp(-H_ / LARGO) * dz / LARGO).astype(np.float32).ravel()); at.new("sube", "FLOAT", "POINT").data.foreach_set("value", np.exp(H_ / LARGO).astype(np.float32).ravel()); at.new("hilo", "INT", "POINT").data.foreach_set("value", np.tile(np.arange(nv, dtype=np.int32), len(H_)))
    o.data.attributes.new("empuje", "FLOAT", "POINT").data.foreach_set("value", np.asarray(empuje, np.float32)); m = o.modifiers.new(GRUPO, "NODES"); m.node_group = grupo(); id_ = {s.name: s.identifier for s in m.node_group.interface.items_tree if s.item_type == "SOCKET" and s.in_out == "INPUT"}
    for n, v in (*((f"Cubre {i + 1}", q) for i, q in enumerate(cubre)), ("Margen", margen), ("Tope", tope), ("Alisado", alisado), ("Desde", desde)): getattr(m.properties.inputs, id_[n]).value = v
    o.modifiers.move(len(o.modifiers) - 1, 1); o.update_tag(); return m


def montar(ropa, piezas, manos, pies):
    """ropa: {nombre: objeto}; piezas: las Pieza medidas en la lámina, de donde salen las zonas de empuje; manos, pies: su piel."""
    P = {p.nombre: p.V for p in piezas}; me = lambda V: (V[:, 0] / H.MM, H.alto(V[:, 2]), H.perfil(V[:, 1])); tr = [ropa[n] for n in ropa if n in ("Túnica", "Faja") or n.startswith(("Cabo", "Nudo"))]
    if "Túnica" in ropa: x, y, p = me(P["Túnica"]); poner(ropa["Túnica"], np.sign(p - 684) * paso(np.abs(p - 684), 3, 14) * paso(y, 470, 520), [pies], .014)
    for la in "LR":
        n = f"Manga.{la}"
        if n in ropa and tr: x, y, p = me(P[n]); poner(ropa[n], -paso(y, 300, 340), tr, .004, .070, 10, .055)
    if "Manto" in ropa: x, y, p = me(P["Manto"]); poner(ropa["Manto"], paso(p, 700, 711) * paso(y, 252, 284), [ropa[n] for n in ropa if n == "Túnica" or n.startswith("Manga")] + [manos], .012, 1.0, 34, caida=(P["Manto"][:, 2], next(q for q in piezas if q.nombre == "Manto").op["nuv"][1]))
