"""Acabado de los personajes: sombras de la lámina en la UV de cada prenda, materiales a tinta y objetos de Blender en reposo, con sus pesos.

El tono (0 sombra, 1 claro) va en una textura gris por prenda; el color lo pone la ficha con un nombre de la gama. La luz de la escena suma o quita tono sobre
la que ya trae el dibujo («Luz viva» del material: 0 = fija).
"""
import math, os
import bpy, bmesh
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import lamina as L, base as B, colores, tema_anime as T
from tema_anime import G
from cabeza import paso
from filtros import muestra, rellena

AQUI = os.path.dirname(os.path.abspath(__file__)); CONS = os.path.join(AQUI, "construido")
SOL_REF = Vector((-.62, -.66, .52)).normalized(); K = 4
VISTA = {"traje": "pano", "corbata": "seda", "camisa": "blanco", "panuelo": "blanco"}


# ---- sombras del dibujo en la UV -------------------------------------------------------------------------------------
def leer(p): im = bpy.data.images.load(p); im.colorspace_settings.name = "Non-Color"; w, h = im.size; a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im); return a.reshape(h, w, 4)[::-1].astype(float)


def rejillas(p):
    """Partes de la pieza que son rejilla: [(V nu×nv×3, tramo de u, cerrada)]."""
    nuv = p.op.get("nuv")
    if p.nombre == "Pantalón": return p.op["perneras"]
    if not nuv: return []
    if "mitades" in p.op: return [(V, None, False) for V in p.op["mitades"]]
    nu, nv = nuv; return [(p.V[:nu * nv].reshape(nu, nv, 3), (0, 1), bool(p.op.get("tubo")))]


def suaviza(a, cer, n=2):
    """Media de vecinos en la rejilla."""
    a = np.asarray(a, float)
    for _ in range(n):
        b = np.concatenate([a[:1], a, a[-1:]], 0); a = (b[:-2] + 2 * a + b[2:]) / 4; b = np.concatenate([a[:, -2:-1], a, a[:, 1:2]], 1) if cer else np.concatenate([a[:, :1], a, a[:, -1:]], 1); a = (b[:, :-2] + 2 * a + b[:, 2:]) / 4
    return a


def valido(p, v, q):
    """Qué parte de cada vista sirve para esta prenda: lo que en el dibujo tapa otra cosa no vale. q: píxeles de la hoja."""
    x, y = q[..., 0], q[..., 1]; ok = np.ones(x.shape, bool); a = np.abs(x - L.EJE_F)
    if p.nombre == "Pantalón":
        if v == "F": from traje import FILO, curva; ok &= (y > 645) | (a < curva(FILO, np.minimum(y, 643)) - 2) & (y > 585) & (y < 640)
        if v == "D": ok &= y > 655
        if v == "P": ok &= y > 650
    if p.nombre == "Chaqueta":
        if v == "P": ok &= (x > 546) & (y > 500) & (y < 638) | (x > 548) & (y > 440) & (y <= 500)
        if v == "F": ok &= (y < 636)
        if v == "D": ok &= (y < 633)
    if p.nombre.startswith("Manga") and v != "P": ok &= y < 616
    return ok


def hornear(piezas, tonos, tapa, esc=6, tope=1400):
    """Una textura de tono por prenda, proyectando cada vista donde se ve de frente."""
    sal = {}
    for p in piezas:
        if p.mat not in VISTA or p.op.get("liso") or p.nombre.startswith(("Puño", "Pretina")): continue
        Rj = rejillas(p)
        if not Rj: continue
        nu, nv = Rj[0][0].shape[:2]; H, W = min(tope, nu * esc), min(tope, nv * esc); tiras = []
        for V, tramo, cer in Rj:
            Vc = np.concatenate([V, V[:, :1]], 1) if cer else V; N = np.cross(np.gradient(Vc, axis=1), np.gradient(Vc, axis=0)); N /= np.maximum(np.linalg.norm(N, axis=-1, keepdims=True), 1e-9); f = p.F[len(p.F) // 2]; n = np.cross(p.V[f[1]] - p.V[f[0]], p.V[f[2]] - p.V[f[1]])
            ce = V.mean((0, 1)); s = np.sign(((Vc - V.mean(1, keepdims=True)) * N).sum()) if cer or p.nombre == "Chaqueta" else np.sign((N * [0, -1, .0]).sum() + 1e-9); N = N * (s or 1); m = Vc.shape[1]; N = suaviza(N, cer); N /= np.maximum(np.linalg.norm(N, axis=-1, keepdims=True), 1e-9); pf = np.maximum(paso(-N[..., 1], .28, .62), paso(N[..., 1], .28, .62)); gy, gx = np.meshgrid(np.linspace(0, nu - 1, H), np.linspace(0, m - 1, W), indexing="ij"); num, den = np.zeros((H, W)), np.full((H, W), 1e-6)
            for v in "FPD":
                a = tonos[v, VISTA[p.mat]]; d = np.array(L.DIR[v], float); esp = v == "P" and V[..., 0].mean() > .02   # el perfil derecho vale, en espejo, para el izquierdo
                D = [d] if v != "P" else ([-d] if esp else ([d, -d] if p.nombre in ("Chaqueta",) else [d]))
                for dd in D:
                    fr = N @ dd; vis = np.array([[fr[i, j] > .05 and tapa.ray_cast(Vector(Vc[i, j] + N[i, j] * .006 + dd * .006), Vector(dd), 3)[0] is None for j in range(m)] for i in range(nu)], float) if p.nombre in ("Chaqueta", "Pantalón") or p.nombre.startswith("Manga") else (fr > .05).astype(float)
                    q = L.ver(Vc, v); k = (paso(fr, .18, .50) if v != 'P' else paso(fr, .15, .55) * (1 - .97 * pf)) * suaviza(vis * valido(p, v, q), cer, 1) * vis; k = muestra(k, gx, gy); X, Y = muestra(q[..., 0], gx, gy), muestra(q[..., 1], gx, gy); c = L.CAJA[v]; t = muestra(a[..., :1], (X - c[0]) * K - .5, (Y - c[1]) * K - .5)[..., 0]; co = muestra(a[..., 3:], (X - c[0]) * K - .5, (Y - c[1]) * K - .5)[..., 0]; k = k * (.004 + co); num += t * k; den += k
            co = paso(den, .003, .12); t = num / den; e = 3 * esc // 2
            if cer: P_ = W // 3; t2, c2 = np.concatenate([t[:, -P_ - 1:-1], t, t[:, 1:P_ + 1]], 1), np.concatenate([co[:, -P_ - 1:-1], co, co[:, 1:P_ + 1]], 1); t = rellena(t2, c2, .45)[:, P_:P_ + W]
            else: t = rellena(t, co, .55)
            tiras.append(t)
        if p.nombre == "Chaqueta":   # bajo la hoja del cuello, por delante, el paño lleva su mismo tono: donde se tocan no se nota el corte
            V = Rj[0][0]; h, w = tiras[0].shape; gy, gx = np.meshgrid(np.linspace(0, V.shape[0] - 1, h), np.linspace(0, V.shape[1] - 1, w), indexing="ij"); Y = L.SUELO - muestra(V[..., 2], gx, gy) / L.MM; X = np.abs(muestra(V[..., 0], gx, gy)) / L.MM; k = paso(-Y, -421, -411) * paso(-X, -58, -46) * paso(-muestra(V[..., 1], gx, gy), -.045, -.020); tiras[0] = tiras[0] * (1 - k) + .58 * k
        t = np.concatenate(tiras, 0 if 'mitades' in p.op else 1); sal[p.nombre] = np.clip(t, 0, 1)
    return sal


def imagen(nombre, t):
    H, W = t.shape; im = bpy.data.images.new(nombre, W, H, alpha=False); im.colorspace_settings.name = "Non-Color"; im.pixels.foreach_set(np.dstack([t, t, t, np.ones_like(t)]).astype(np.float32).ravel()); r = os.path.join(CONS, "uv", nombre + ".png"); os.makedirs(os.path.dirname(r), exist_ok=True); im.filepath_raw = r + f".{os.getpid()}"; im.file_format = "PNG"; im.save(); os.replace(im.filepath_raw, r); bpy.data.images.remove(im); im = bpy.data.images.load(r); im.name = nombre; im.colorspace_settings.name = "Non-Color"; return im   # generada y empaquetada sin pasar por disco se pierde


# ---- materiales --------------------------------------------------------------------------------------------------------
def rampa(g, t, color, pos=(.06, .36, .68, .97), oscuro=1.0):
    r = g.n("ShaderNodeValToRGB"); e = r.color_ramp.elements
    while len(e) < 4: e.new(.5)
    for q, x, n in zip(e, pos, ("Sombra", "Medio", "Sol", "Claro")): q.position = x; q.color = T.tono(color, n, oscuro)
    g.con(t, r.inputs[0]); return r.outputs[0]


def luz_viva(g, fuerza):
    """Diferencia entre la luz de la escena y la que tenía el dibujo."""
    c = g.n("ShaderNodeValue", name="Luz viva", label="Luz viva"); c.outputs[0].default_value = 1.0; d = g.n("ShaderNodeBsdfDiffuse"); d.inputs[0].default_value = (1, 1, 1, 1); s = g.n("ShaderNodeShaderToRGB"); g.con(d.outputs[0], s.inputs[0]); viva = g.rgb(s.outputs[0])[0]; nor = g.n("ShaderNodeNewGeometry").outputs["Normal"]
    e = lambda x: g.rampa(x, .10, .42); ref = g.por(g.m("MAXIMUM", g.vm("DOT_PRODUCT", nor, tuple(SOL_REF)), 0), T.SOL / math.pi); return g.por(g.por(g.resta(e(viva), e(ref)), c.outputs[0]), fuerza)


def tejido(g, c, fuerza, hilo=900.0):
    """Trama fina de la tela, en metros del objeto."""
    x, y, z = g.xyz(g.n("ShaderNodeTexCoord").outputs["Object"]); a = g.ruido(g.vec(g.por(g.suma(x, y), hilo), g.por(z, hilo * .10), 0), 1); b = g.ruido(g.vec(g.por(g.suma(x, y), hilo * .10), g.por(z, hilo), 4), 1); return g.vm("SCALE", c, esc=g.suma(1, g.por(g.resta(g.suma(a, b), 1.0), fuerza)))


def tela(nombre, color, im, dentro=False, trama=.10, viva=.26, tono=.70):
    m = bpy.data.materials.new(nombre); g = G(arbol=m.node_tree)
    if im: t = g.n("ShaderNodeTexImage", image=im, extension="EXTEND", interpolation="Cubic"); g.con(g.n("ShaderNodeUVMap", uv_map="UV").outputs[0], t.inputs[0]); t = g.rgb(t.outputs[0])[0]
    else: v = g.n("ShaderNodeValue"); v.outputs[0].default_value = .0 if dentro else tono; t = v.outputs[0]
    if not dentro: t = g.suma(t, luz_viva(g, viva))
    T._sale(g, tejido(g, rampa(g, t, color, oscuro=.62 if dentro else 1.0), trama)); m["gama"] = color; m.diffuse_color = T.lin_de(color); return m


def linea(color="Tinta negra"):
    m = bpy.data.materials.get("Línea")
    if not m: m = T.plano("Línea", color, "Sombra")
    m.use_backface_culling = m.use_backface_culling_shadow = m.use_backface_culling_lightprobe_volume = True
    return m


def cuero(nombre, color):
    """Cuero lustrado: base casi negra con el reflejo alargado de la puntera y del empeine (UV del zapato)."""
    m = bpy.data.materials.new(nombre); g = G(arbol=m.node_tree); u, v, _ = g.xyz(g.n("ShaderNodeUVMap", uv_map="UV").outputs[0]); d = g.n("ShaderNodeBsdfDiffuse"); d.inputs[0].default_value = (1, 1, 1, 1); s = g.n("ShaderNodeShaderToRGB"); g.con(d.outputs[0], s.inputs[0]); l = g.rgb(s.outputs[0])[0]; t = g.suma(.27, g.por(g.rampa(l, .12, .24), .25))
    def mancha(cu, cv, ru, rv, f): q = g.vm("LENGTH", g.vec(g.m("DIVIDE", g.resta(u, cu), ru), g.m("DIVIDE", g.resta(v, cv), rv), 0)); return g.por(g.rampa(q, 1.0, .72), f)
    # u: 0 por fuera del pie, .5 en la cresta, 1 por dentro; v: 0 talón, 1 punta. Brillos con su halo, y el paño del talón algo más claro
    for q in ((.26, .16, .15, .13, .07), (.74, .16, .15, .13, .07), (.30, .845, .060, .105, .16), (.30, .850, .026, .080, .52), (.71, .84, .045, .085, .10), (.71, .845, .018, .060, .30), (.24, .60, .050, .120, .12), (.245, .605, .020, .090, .36), (.76, .60, .016, .080, .20), (.29, .060, .034, .036, .34), (.71, .060, .034, .036, .24), (.30, .30, .022, .055, .20), (.70, .30, .022, .055, .14)): t = g.suma(t, mancha(*q))
    T._sale(g, rampa(g, t, color, (.05, .30, .58, .98))); m["gama"] = color; m.diffuse_color = T.lin_de(color); return m


def metal(nombre, color):
    """Chapa pulida: canto y puntas oscuros, franja clara a lo largo y un destello suave."""
    m = bpy.data.materials.new(nombre); g = G(arbol=m.node_tree); u, v, _ = g.xyz(g.n("ShaderNodeUVMap", uv_map="UV").outputs[0]); c = g.mezcla(g.rampa(v, .70, .82), T.tono(color, "Sol"), T.tono(color, "Medio")); c = g.mezcla(g.por(g.rampa(v, .16, .26), g.rampa(v, .62, .50)), c, T.tono(color, "Claro")); d = g.suma(u, g.por(v, -.10)); c = g.mezcla(g.por(g.rampa(g.m("ABSOLUTE", g.resta(d, .34)), .16, .10), .55), c, (1, 1, 1, 1)); c = g.mezcla(g.por(g.rampa(g.m("ABSOLUTE", g.resta(u, .5)), .42, .48), .8), c, T.tono(color, "Medio")); T._sale(g, c); m["gama"] = color; m.diffuse_color = T.lin_de(color); return m


def boton(nombre, color):
    m = bpy.data.materials.new(nombre); g = G(arbol=m.node_tree); u, v, _ = g.xyz(g.n("ShaderNodeUVMap", uv_map="UV").outputs[0]); x, y = g.resta(u, .5), g.resta(v, .5); r = g.vm("LENGTH", g.vec(x, y, 0)); c = g.mezcla(g.rampa(r, .33, .37), T.tono(color, "Sombra", 1.0), T.tono(color, "Sombra", .55)); c = g.mezcla(g.por(g.rampa(r, .40, .43), g.rampa(g.suma(y, g.por(x, -.6)), .15, .35)), c, T.tono(color, "Medio")); a = g.vm("LENGTH", g.vec(g.resta(g.m("ABSOLUTE", x), .11), g.resta(g.m("ABSOLUTE", y), .11), 0)); c = g.mezcla(g.rampa(a, .065, .045), c, T.tono("Tinta negra", "Sombra")); T._sale(g, c); m["gama"] = color; m.diffuse_color = T.lin_de(color); return m


# ---- objetos -----------------------------------------------------------------------------------------------------------
def pesos_a(o, W):
    for n, w in W.items():
        i = np.nonzero(w > 1e-4)[0]
        if len(i):
            g = o.vertex_groups.new(name=n)
            for k in i: g.add([int(k)], float(w[k]), "REPLACE")


def objeto(p, r, M, mats, tinta):
    """Pieza -> objeto en reposo con esqueleto, grosor y contorno. M: {hueso: matriz de reposo a lámina}."""
    gs = list(p.W); W = np.stack([p.W[g] for g in gs], 1); W /= np.maximum(W.sum(1, keepdims=True), 1e-9); p.W = dict(zip(gs, W.T)); V = B.desposar(p.V, W, np.array([M[g] for g in gs])); me = bpy.data.meshes.new(p.nombre); me.from_pydata(V.tolist(), [], p.F); me.polygons.foreach_set("use_smooth", [not p.op.get("duro")] * len(p.F)); o = bpy.data.objects.new(p.nombre, me); bpy.context.scene.collection.objects.link(o); uv = me.uv_layers.new(name="UV"); li = np.empty(len(me.loops), int); me.loops.foreach_get("vertex_index", li); q = p.uv[li].copy(); k = 0; salto = p.op.get("salto", 1.0)
    for f in p.F:
        c = q[k:k + len(f), 0]
        if c.max() - c.min() > .5 * salto: c[c < c.max() - .5 * salto] += salto
        k += len(f)
    uv.data.foreach_set("uv", q.astype(np.float32).ravel()); pesos_a(o, p.W); me.materials.append(mats[0]); o.parent = r; a = o.modifiers.new("Esqueleto", "ARMATURE"); a.object = r; a.use_deform_preserve_volume = True; me.update()
    canto = {}
    for f in p.F:
        for a_, b_ in zip(f, f[1:] + f[:1]): e = (min(a_, b_), max(a_, b_)); canto[e] = canto.get(e, 0) + 1
    me.attributes.new("sharp_edge", "BOOLEAN", "EDGE").data.foreach_set("value", [canto.get((min(*e.vertices), max(*e.vertices)), 0) == 1 for e in me.edges])
    if p.op.get("grosor"):
        m = o.modifiers.new("Grosor", "SOLIDIFY"); m.thickness = p.op["grosor"]; m.offset = 1
        if len(mats) > 1: me.materials.append(mats[1]); m.material_offset = 1; m.material_offset_rim = 0
    if p.op.get("contorno"): me.materials.append(linea()); m = o.modifiers.new("Línea", "SOLIDIFY"); m.thickness = p.op["contorno"]; m.offset = 1; m.use_flip_normals = True; m.use_rim = False; m.use_quality_normals = True; m.material_offset = len(me.materials) - 1
    if p.op.get("sin_linea") is not None and p.op.get("contorno"): g = o.vertex_groups.new(name="Contorno"); [g.add([int(i)], float(v), "REPLACE") for i, v in enumerate(1 - p.op["sin_linea"])]; m.vertex_group = "Contorno"   # donde dos telas se tocan, sin contorno: asomaría por la otra
    if p.op.get("sombra") is False: o.visible_shadow = False
    return o


def vestir(piezas, r, colores_, reusar=False):
    """Todas las piezas de ropa como objetos. colores_: {material: color de la gama}. El esqueleto tiene que estar en base.LAMINA."""
    tonos = {(v, n): leer(os.path.join(CONS, f"tono_{v}_{n}.png")) for v in "FPD" for n in ("pano", "blanco", "seda")}; V, F, k = [], [], 0
    for p in piezas:
        if p.op.get("sombra") is False: continue
        V.append(p.V); F += [tuple(i + k for i in f) for f in p.F]; k += len(p.V)
    tapa = BVHTree.FromPolygons([Vector(v) for v in np.concatenate(V)], F); ho = {**hornear(piezas, tonos, tapa), **{p.nombre: p.op["pintado"] for p in piezas if p.op.get("pintado") is not None}}; gs = [b.name for b in r.data.bones]; M = dict(zip(gs, B.matrices(r, gs))); os_ = []; c = colores_; tinta = T.plano("Tinta", "Tinta negra", "Sombra"); linea()
    reves = tela("Forro", c["traje"], None, True); sueltos = {"cuero": lambda: cuero("Cuero", c["cuero"]), "suela": lambda: T.plano("Suela", c["cuero"], "Sol", .80), "cordon": lambda: T.plano("Cordón", c["cuero"], "Claro", .45), "boton": lambda: boton("Botón", c.get("boton", c["traje"])), "metal": lambda: metal("Metal", c["metal"]), "tinta": lambda: tinta}; hechos = {}
    for p in piezas:
        if p.mat in sueltos: hechos.setdefault(p.mat, None); hechos[p.mat] = hechos[p.mat] or sueltos[p.mat](); mats = [hechos[p.mat]]
        else:
            im = imagen(p.nombre, ho[p.nombre]) if p.nombre in ho else None; n = {"traje": "Paño", "camisa": "Camisa", "corbata": "Corbata", "panuelo": "Pañuelo"}[p.mat]; ma = tela(f"{n}: {p.nombre}" if im else f"{n}{p.op.get('tono', '')}", c[p.mat], im, trama={"traje": .13, "corbata": .06}.get(p.mat, .03), viva={"traje": .26, "corbata": .20}.get(p.mat, .22), tono=p.op.get('tono', .70)) if im or f"{n}{p.op.get('tono', '')}" not in bpy.data.materials else bpy.data.materials[f"{n}{p.op.get('tono', '')}"]; mats = [ma] + ([reves] if p.op.get("reves") else [])
        os_.append(objeto(p, r, M, mats, tinta))
    return os_
