"""Piel del cuerpo y taparrabos de los romanos: la hoja «cuerpo» llevada al atlas del cuerpo, y el paño recortado de la propia malla por la línea del dibujo."""
import papel as L
import bpy
import numpy as np
import pintar as P, cuerpo_atletico as CU, colores_romanos as CO, tema_anime as T
from cabeza import paso
from filtros import gauss, muestra

W, H_ = 3840, 2560; LINEA = .0026


def hoja(): return P.Dibujo("cuerpo", L.CUERPO)


def pano(D):
    """Dónde hay paño en cada vista (0 a 1): es mucho menos naranja que la piel."""
    for v, d in D.v.items():
        c = d["color"]; s = (c.max(-1) - c.min(-1)) / np.maximum(c.max(-1), .01); y = np.arange(len(c))[:, None] + D.H.caja[v][1]; d["pano"] = (paso(-gauss(s, 2.0), -.30, -.235) * ((y > 836) & (y < 1040))).astype(np.float32)


def taparrabos(o, D):
    """El paño: caras del cuerpo dentro de la línea del dibujo, algo por fuera de la piel."""
    n = o.copy(); n.data = o.data.copy(); n.name = n.data.name = "Taparrabos"; bpy.context.scene.collection.objects.link(n); n.modifiers.clear(); n.modifiers.new("Suave", "SUBSURF").levels = 1; bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(n.evaluated_get(bpy.context.evaluated_depsgraph_get()), preserve_all_data_layers=True, depsgraph=bpy.context.evaluated_depsgraph_get()); n.modifiers.clear(); n.data = me; me.name = "Taparrabos"; Q, N, tri, _ = P.evaluada(n, None); q = np.zeros(len(Q)); de = np.full(len(Q), 1e-6)
    for v in "FD":
        x = paso(N @ L.ejes(v)[0], -.05, .5) + 1e-4
        for m in (1, -1): q += x * D.lee(v, "pano", D.H.ver(Q * [m, 1, 1], v)); de += x   # simétrico
    s = q / de; f = D.H.fila(Q[:, 2]); dentro = (np.abs(Q[:, 0]) < .19) & (f > 780) & (f < 1100); s = np.where(dentro, s, 0); s = np.where((f > 985) & (np.abs(Q[:, 0]) < .045) & dentro, np.maximum(s, 1 - paso(f, 1024, 1040)), s)   # entre las piernas no se ve en la hoja
    P.cortar(n, P.suave(s, tri, 4) - .5); Q = CU.leer(n); me = n.data; N = np.empty(len(me.vertices) * 3); me.vertex_normals.foreach_get("vector", N); CU.poner(n, Q + N.reshape(-1, 3) * .0035); return n


def partes(o):
    """Atributos por vértice: cuánto es brazo, mano o dedos del pie."""
    W_, n = CU.pesos(o); b = np.array([CU.base_de(x) for x in n])
    for k, q in (("p_brazo", CU.BRAZO), ("p_mano", CU.BRAZO[2:]), ("p_dedos", ("dedos",))): a = o.data.attributes.get(k) or o.data.attributes.new(k, "FLOAT", "POINT"); a.data.foreach_set("value", W_[:, np.isin(b, q)].sum(1).astype(np.float32))


def _piel(D):
    def f(v, q, p, X):
        br, ma, de = X; y = q[..., 1]; k = (1 - paso(D.lee(v, "pano", q), .02, .10)) * (1 - paso(ma, .35, .85)) * (1 - .97 * paso(de, .3, .8))
        if v == "P": k = k * (1 - (1 - paso(br, .3, .7)) * paso(y, 700, 740) * paso(-y, -1075, -1055))   # a esas alturas, el brazo tapa la cadera y el muslo
        if v == "P": k = k * (1 - .8 * (1 - paso(br, .3, .7)) * paso(-y, -1100, -1075))
        return k
    return f


def pintar(o, n, D, piel="Piel soldado", tela="Paño crudo", cara=None):
    """Texturas y materiales de la piel (o) y del taparrabos (n)."""
    partes(o)
    m = o.modifiers.new("Suave", "SUBSURF"); m.levels = m.render_levels = 1
    Q, N, tri, uv, X = P.evaluada(o, "UV", ("p_brazo", "p_mano", "p_dedos")); t = P.tapa((Q, tri)); s, hay, _ = P.proyectar(Q, N, tri, uv, D, t, H_, W, "FPD", _piel(D), X=X); a = P.cerrar(s, hay, "piel cuerpo", .62)
    if cara:   # el cuello, con la hoja de la cabeza: es más detallada y trae la sombra de la mandíbula
        import cabeza_romana as CA; DC = P.Dibujo("cabeza", L.CABEZA, "FPD", 5); V, F = CA.en_el_cuerpo(cara); j = (Q[tri][:, :, 2].max(1) > 1.47) & (np.abs(Q[tri][:, :, 0]).max(1) < .16); s2, h2, (pt, q2) = P.proyectar(Q, N, tri[j], uv[j], DC, P.tapa((Q, tri), (V, F)), H_, W, "FPD", CA.solo_cuello(cara), canto=(.15, .6)); a2 = P.cerrar(s2, h2, "piel cabeza", .62); k = np.zeros((H_, W)); k[h2] = paso(pt[:, 2], 1.527, 1.549) * np.clip(s2[..., 2][h2] + paso(pt[:, 2], 1.585, 1.60), 0, 1); a = a * (1 - k[..., None]) + a2 * k[..., None]
    ma, _ = P.trama(tri, uv, X[:, 1:], H_, W); k = np.maximum(paso(ma[..., 0], .35, .85), paso(ma[..., 1], .3, .9)); a[..., 0] = a[..., 0] * (1 - k) + .64 * k   # manos y dedos de los pies: tono liso; la forma la ponen la línea y la luz
    o.data.materials.clear(); o.data.materials.append(P.tela("Piel", piel, P.imagen("Piel cuerpo", a), viva=.26, tinta=.90)); print(f"PIEL visto {s[..., 2][hay].mean():.0%}", flush=True)
    Q, N, tri, uv = P.evaluada(n); s, hay, _ = P.proyectar(Q, N, tri, uv, D, t, H_ // 2, W // 2, "FPD", lambda v, q, p, X: paso(D.lee(v, "pano", q), .5, .95) * paso(np.abs(p[:, 0]), -1, 0) * (1 if v != "P" else .5), canto=(.42, .8)); a = P.cerrar(s, hay, "paño", .66); n.data.materials.clear(); n.data.materials.append(P.tela("Taparrabos", tela, P.imagen("Taparrabos", a), trama=.05, viva=.22))
    P.grosor(n); P.contorno(o, LINEA); P.contorno(n, LINEA)
