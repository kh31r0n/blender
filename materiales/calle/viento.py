"""Viento y pétalos con Geometry Nodes, sin simulación: cualquier fotograma se calcula solo.

La fuerza se cambia en un único sitio: el nodo «Fuerza» del grupo «Control de viento» (0 = quieto; admite claves).
"""
from comun import bpy, Vector


class N:
    """Constructor breve para Geometry Nodes."""
    def __init__(s, nombre, mod=True): s.g = bpy.data.node_groups.new(nombre, "GeometryNodeTree"); s.g.is_modifier = mod; s.k = 0
    def soc(s, n, t, d=None, io="INPUT"):
        k = s.g.interface.new_socket(n, in_out=io, socket_type="NodeSocket" + t)
        if d is not None: k.default_value = d
    def n(s, t, **kw):
        q = s.g.nodes.new(t); q.location = (s.k % 9 * 190, -(s.k // 9) * 240); s.k += 1
        for a, b in kw.items(): setattr(q, a, b)
        return q
    def con(s, v, k):
        if v is None: return
        if isinstance(v, bpy.types.NodeSocket): s.g.links.new(v, k)
        else: k.default_value = v
    def m(s, op, a, b=None): q = s.n("ShaderNodeMath", operation=op); s.con(a, q.inputs[0]); s.con(b, q.inputs[1]); return q.outputs[0]
    def v(s, op, a, b=None, esc=None):
        q = s.n("ShaderNodeVectorMath", operation=op); s.con(a, q.inputs[0]); s.con(b, q.inputs[1])
        if esc is not None: s.con(esc, q.inputs["Scale"])
        return q.outputs["Value" if op in ("DOT_PRODUCT", "LENGTH") else "Vector"]
    def xyz(s, x=0, y=0, z=0): q = s.n("ShaderNodeCombineXYZ"); s.con(x, q.inputs[0]); s.con(y, q.inputs[1]); s.con(z, q.inputs[2]); return q.outputs[0]


def _fuerza():
    g = bpy.data.node_groups.get("Control de viento")
    if g: return g
    a = N("Control de viento", False); a.soc("Fuerza", "Float", io="OUTPUT"); v = a.n("ShaderNodeValue"); v.name = v.label = "Fuerza"; v.outputs[0].default_value = 1.0; o = a.n("NodeGroupOutput"); a.con(v.outputs[0], o.inputs[0]); return a.g


def grupo_viento():
    g = bpy.data.node_groups.get("Viento")
    if g: return g
    a = N("Viento"); a.soc("Geometry", "Geometry", io="OUTPUT"); a.soc("Geometry", "Geometry"); a.soc("Vaivén", "Float", .06); a.soc("Aleteo", "Float", .03); a.soc("Altura", "Float", 1.0); a.soc("Velocidad", "Float", 1.0); a.soc("Dirección", "Vector", (-.8, -.5, 0)); e = a.n("NodeGroupInput").outputs; f = a.n("GeometryNodeGroup", node_tree=_fuerza()).outputs[0]
    t = a.m("MULTIPLY", a.n("GeometryNodeInputSceneTime").outputs["Seconds"], e["Velocidad"]); p = a.n("GeometryNodeInputPosition").outputs[0]; ob = a.n("GeometryNodeObjectInfo"); se = a.n("GeometryNodeSelfObject"); a.con(se.outputs[0], ob.inputs["Object"]); w = a.v("ADD", p, ob.outputs["Location"])
    z = a.n("ShaderNodeSeparateXYZ"); a.con(p, z.inputs[0]); q = a.n("ShaderNodeClamp"); a.con(a.m("DIVIDE", z.outputs[2], e["Altura"]), q.inputs[0]); pe = a.m("POWER", q.outputs[0], 1.6); fa = a.v("DOT_PRODUCT", w, (.55, .35, .12)); s = a.m("ADD", a.m("MULTIPLY", a.m("SINE", a.m("ADD", a.m("MULTIPLY", t, 1.25), fa)), .6), a.m("MULTIPLY", a.m("SINE", a.m("ADD", a.m("MULTIPLY", t, 2.35), a.m("MULTIPLY", fa, 2.3))), .4)); s = a.m("ADD", s, .35)
    of = a.v("SCALE", e["Dirección"], esc=a.m("MULTIPLY", a.m("MULTIPLY", s, pe), a.m("MULTIPLY", e["Vaivén"], f))); no = a.n("ShaderNodeTexNoise", noise_dimensions="4D"); a.con(w, no.inputs["Vector"]); a.con(a.m("MULTIPLY", t, .42), no.inputs["W"]); no.inputs["Scale"].default_value = 3.0; no.inputs["Detail"].default_value = 0
    fx = a.n("GeometryNodeInputNamedAttribute", data_type="FLOAT"); fx.inputs["Name"].default_value = "flex"; al = a.v("SCALE", a.v("SUBTRACT", no.outputs["Color"], (.5, .5, .5)), esc=a.m("MULTIPLY", a.m("MULTIPLY", fx.outputs[0], 2), a.m("MULTIPLY", e["Aleteo"], f)))
    sp = a.n("GeometryNodeSetPosition"); a.con(e["Geometry"], sp.inputs["Geometry"]); a.con(a.v("ADD", of, al), sp.inputs["Offset"]); o = a.n("NodeGroupOutput"); a.con(sp.outputs[0], o.inputs[0]); return a.g


def pon_grupo(o, g, **v):
    m = o.modifiers.new(g.name, "NODES"); m.node_group = g; ids = {i.name: i.identifier for i in g.interface.items_tree if i.in_out == "INPUT"}
    for k, x in v.items(): getattr(m.properties.inputs, ids[k.replace("_", " ")]).value = x
    return m


def viento(o, vaiven=.06, aleteo=.03, altura=1.0, velocidad=1.0): return pon_grupo(o, grupo_viento(), Vaivén=vaiven, Aleteo=aleteo, Altura=altura, Velocidad=velocidad)


def grupo_petalos():
    """Pétalos u hojas que caen dentro de una caja; al llegar abajo vuelven arriba. Sin claves ni caché."""
    g = bpy.data.node_groups.get("Pétalos que caen")
    if g: return g
    a = N("Pétalos que caen"); a.soc("Geometry", "Geometry", io="OUTPUT"); a.soc("Geometry", "Geometry"); a.soc("Pieza", "Object"); a.soc("Cantidad", "Int", 60); a.soc("Caja", "Vector", (4, 4, 6)); a.soc("Caída", "Float", .5); a.soc("Deriva", "Vector", (-.25, -.1, 0)); a.soc("Tamaño", "Float", 1.0); a.soc("Semilla", "Int", 0); e = a.n("NodeGroupInput").outputs; t = a.n("GeometryNodeInputSceneTime").outputs["Seconds"]; f = a.n("GeometryNodeGroup", node_tree=_fuerza()).outputs[0]
    def az(lo, hi, s, tipo="FLOAT_VECTOR"):
        q = a.n("FunctionNodeRandomValue", data_type=tipo); I = [k for k in q.inputs if k.enabled]; a.con(lo, I[0]); a.con(hi, I[1]); a.con(a.m("ADD", e["Semilla"], s), [k for k in q.inputs if k.name == "Seed"][0]); return [k for k in q.outputs if k.enabled][0]
    p0 = az((0, 0, 0), (1, 1, 1), 1); vel = az(.7, 1.3, 2, "FLOAT"); fa = az(0.0, 6.28, 3, "FLOAT"); cz = a.n("ShaderNodeSeparateXYZ"); a.con(e["Caja"], cz.inputs[0]); caida = a.m("DIVIDE", a.m("MULTIPLY", a.m("MULTIPLY", t, vel), e["Caída"]), cz.outputs[2]); q = a.v("SUBTRACT", p0, a.xyz(0, 0, caida)); q = a.v("ADD", q, a.v("SCALE", a.v("DIVIDE", e["Deriva"], e["Caja"]), esc=a.m("MULTIPLY", t, f))); q = a.v("SUBTRACT", a.v("FRACTION", q), (.5, .5, .5)); q = a.v("MULTIPLY", q, e["Caja"])
    osc = a.xyz(a.m("MULTIPLY", a.m("SINE", a.m("ADD", a.m("MULTIPLY", t, 1.7), fa)), .16), a.m("MULTIPLY", a.m("COSINE", a.m("ADD", a.m("MULTIPLY", t, 1.3), fa)), .12), 0); q = a.v("ADD", q, osc); pt = a.n("GeometryNodePoints"); a.con(e["Cantidad"], pt.inputs["Count"]); a.con(q, pt.inputs["Position"]); ob = a.n("GeometryNodeObjectInfo"); a.con(e["Pieza"], ob.inputs["Object"]); ob.inputs["As Instance"].default_value = True
    ip = a.n("GeometryNodeInstanceOnPoints"); a.con(pt.outputs[0], ip.inputs["Points"]); a.con(ob.outputs["Geometry"], ip.inputs["Instance"]); a.con(a.v("ADD", az((0, 0, 0), (6.28, 6.28, 6.28), 4), a.v("SCALE", az((-1.6, -1.6, -1.6), (1.6, 1.6, 1.6), 5), esc=t)), ip.inputs["Rotation"]); a.con(a.m("MULTIPLY", az(.7, 1.3, 6, "FLOAT"), e["Tamaño"]), ip.inputs["Scale"]); o = a.n("NodeGroupOutput"); a.con(ip.outputs[0], o.inputs[0]); return a.g
