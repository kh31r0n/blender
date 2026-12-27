# CABEZAS DE MECABRICKS (3626v2): adaptador HIBRIDO de cara completa + lipsync.
# Modos ('modo_cara'):
#   - 'completa' (por defecto): localiza y borra ojos, cejas y boca del decal frontal en '<decal>_sin_cara.png'
#     respetando barbas, puntos de barba de tres dias, patillas, arrugas, cicatrices y caras traseras; proyecta
#     encima las capas animadas del catalogo (extras, cejas asimetricas, ojos asimetricos con mirada X/Y y parpadeo,
#     bocas de expresion y visemas de habla) ancladas a la altura fisica exacta de los ojos y la boca de cada figura.
#   - 'solo_boca': usa '<decal>_sin_boca.png' para conservar los ojos y cejas originales impresos y animar solo la boca
#     (y opcionalmente detalles como rubor/sudor/lagrimas).
# Como el shader incluye ambas texturas y el interruptor 'usar_cara_completa', se puede alternar entre cara completa y
# conservar ojos originales en cualquier momento sin perder el decal limpio.
import json, math, os
import bpy
import numpy as np
from mathutils import Vector
from . import Adaptador, VISEMAS, atlas, atlas_caras, emocion_en, fila_visema_de, evaluar_actuacion
from .nodos import Nodos, imagen
from .. import claves as CL

MM_LDU = 0.4                       # mm por LDU
ALTO_CILINDRO = 9.6                # mm del cuello a lo alto de la cabeza (sin el stud), ejes de Mecabricks (Y arriba)

NODOS_CARA = ("idx_cejas", "idx_ceja_der", "idx_ojos", "idx_ojo_der", "idx_extra", "mirada", "mirada_y", "usar_cara_completa", "cara_activa")
NODOS_BOCA = ("idx_bocas",)
NODOS_LIPSYNC = ("idx_visema", "idx_emocion_boca", "lipsync_activo")

def P(nombre): return f'nodes["{nombre}"].outputs[0].default_value'

def cabeza(ob):
    if ob is None: return None
    if ob.type == 'ARMATURE':
        for o in ob.children:
            if o.type == 'MESH' and (o.name.endswith("_cabeza") or o.data.name.startswith("3626")): return o
        return None
    return ob if ob.type == 'MESH' else None

def buscar_decal(mat):
    """(nodo grupo, nodo imagen original, nodo UV) del decal de un material de Mecabricks, o None."""
    if not mat or not mat.node_tree: return None
    for n in mat.node_tree.nodes:
        if n.type != 'GROUP' or not n.node_tree: continue
        for t in n.node_tree.nodes:
            if t.type == 'TEX_IMAGE' and t.image and t.inputs["Vector"].is_linked:
                uvn = t.inputs["Vector"].links[0].from_node
                if uvn.type == 'UVMAP' and not t.name.startswith("LS "): return n, t, uvn
    return None

def material_original(ob):
    cb = cabeza(ob)
    if cb is None: return None, None
    for s in cb.material_slots:
        m = s.material
        if m and (m.name.startswith("mb:") or m.get("lipsync") == "mecabricks") and buscar_decal(m): return cb, s
    return cb, None

# ------------------------------------------------------------------ geometria UV <-> 3D
class Malla:
    def __init__(self, ob, uv_nombre):
        me = ob.data; me.calc_loop_triangles(); uvd = me.uv_layers[uv_nombre].data
        self.T = np.array([[uvd[l].uv[:] for l in t.loops] for t in me.loop_triangles], np.float64)
        self.V = np.array([[me.vertices[v].co[:] for v in t.vertices] for t in me.loop_triangles], np.float64)
        a = self.T[:, 0]; self.e1 = self.T[:, 1] - a; self.e2 = self.T[:, 2] - a
        self.det = self.e1[:, 0] * self.e2[:, 1] - self.e1[:, 1] * self.e2[:, 0]

    def a_3d(self, uv):
        out = np.full((len(uv), 3), np.nan); tri = np.full((len(uv),), -1)
        ok = np.abs(self.det) > 1e-14; det = np.where(ok, self.det, 1.0); a = self.T[:, 0]
        for i0 in range(0, len(uv), 1500):
            p = uv[i0:i0 + 1500][:, None, :] - a[None]
            s = (p[..., 0] * self.e2[None, :, 1] - p[..., 1] * self.e2[None, :, 0]) / det[None]
            t = (self.e1[None, :, 0] * p[..., 1] - self.e1[None, :, 1] * p[..., 0]) / det[None]
            dentro = (s >= -1e-7) & (t >= -1e-7) & (s + t <= 1 + 1e-7) & ok[None]
            hay = dentro.any(axis=1); k = dentro.argmax(axis=1); ii = np.arange(len(k))
            ss, tt = s[ii, k], t[ii, k]
            Pt = self.V[k, 0] + ss[:, None] * (self.V[k, 1] - self.V[k, 0]) + tt[:, None] * (self.V[k, 2] - self.V[k, 0])
            Pt[~hay] = np.nan; out[i0:i0 + 1500] = Pt; tri[i0:i0 + 1500] = np.where(hay, k, -1)
        return out, tri

    def jacobiano(self, k):
        D = np.array([self.e1[k], self.e2[k]]).T
        E = np.array([self.V[k, 1] - self.V[k, 0], self.V[k, 2] - self.V[k, 0]]).T
        return E @ np.linalg.inv(D)

    def uv_de_punto(self, ob, p_local):
        ok, loc, nor, idx = ob.closest_point_on_mesh(Vector(p_local))
        if not ok: return None
        me = ob.data
        for k, t in enumerate(me.loop_triangles):
            if t.polygon_index != idx: continue
            A, B, C = (Vector(self.V[k, i]) for i in range(3))
            v0, v1, v2 = B - A, C - A, loc - A
            d00, d01, d11, d20, d21 = v0.dot(v0), v0.dot(v1), v1.dot(v1), v2.dot(v0), v2.dot(v1)
            den = d00 * d11 - d01 * d01
            if abs(den) < 1e-14: continue
            b1 = (d11 * d20 - d01 * d21) / den; b2 = (d00 * d21 - d01 * d20) / den
            if b1 >= -1e-4 and b2 >= -1e-4 and b1 + b2 <= 1 + 1e-4:
                return tuple(self.T[k, 0] + b1 * self.e1[k] + b2 * self.e2[k])
        return None

def _angulo(P): return np.degrees(np.arctan2(P[:, 0], P[:, 2]))
def _dif(a, b): return (a - b + 180.0) % 360.0 - 180.0

def _componentes(mask):
    h, w = mask.shape; lab = np.zeros((h, w), np.int32); n = 0
    for y0, x0 in zip(*np.nonzero(mask)):
        if lab[y0, x0]: continue
        n += 1; pila = [(y0, x0)]; lab[y0, x0] = n
        while pila:
            y, x = pila.pop()
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    yy, xx = y + dy, x + dx
                    if 0 <= yy < h and 0 <= xx < w and mask[yy, xx] and not lab[yy, xx]:
                        lab[yy, xx] = n; pila.append((yy, xx))
    return lab, n

def _medir_componentes(r, c, arco, y, idx_global, px=None):
    if not len(r): return []
    r0, c0 = r.min(), c.min(); sub = np.zeros((r.max() - r0 + 1, c.max() - c0 + 1), bool); sub[r - r0, c - c0] = True
    lab, n = _componentes(sub)
    etiqueta = lab[r - r0, c - c0]; out = []
    for k in range(1, n + 1):
        sel = np.nonzero(etiqueta == k)[0]
        if len(sel) < 12: continue
        rgb = px[r[sel], c[sel], :3].mean(axis=0).tolist() if px is not None else [0.0, 0.0, 0.0]
        out.append(dict(
            ii=idx_global[sel], n=len(sel),
            arco=float(arco[sel].mean()), arco_min=float(arco[sel].min()), arco_max=float(arco[sel].max()),
            y=float(y[sel].mean()), y_min=float(y[sel].min()), y_max=float(y[sel].max()),
            w=float(arco[sel].max() - arco[sel].min()), h=float(y[sel].max() - y[sel].min()),
            rgb=rgb,
        ))
    return out

def _es_marca_piel(rgb):
    """True si el color es un trazo calido de arruga o cicatriz (bronceado/marron claro), no tinta de ceja/ojo ni labios rosas."""
    r, g, b = rgb
    return r > 0.48 and g > 0.34 and (r - b) > 0.24 and r > b * 1.65

def _par_de_ojos(comps):
    """Par de manchas oscuras simetricas (incluye ojos con pestanas o ceja tocando el ojo, como Barbudo)."""
    ojo = [k for k in comps
           if 0.4 <= k["w"] <= 2.35 and 0.4 <= k["h"] <= 2.15
           and 0.42 <= k["w"] / max(k["h"], 1e-6) <= 2.25
           and sum(k["rgb"]) / 3.0 < 0.35]
    mejor = None; y_ref = ALTO_CILINDRO - 8.7 * MM_LDU
    for i in range(len(ojo)):
        for j in range(i + 1, len(ojo)):
            a, b = ojo[i], ojo[j]
            # Si una ceja toca el ojo, su y_min sigue coincidiendo con el otro ojo aunque su y_max suba
            if abs(a["y_min"] - b["y_min"]) > 0.42 and abs(a["y"] - b["y"]) > 0.48: continue
            if not (2.0 <= abs(a["arco"] - b["arco"]) <= 5.5): continue
            if not (0.42 <= a["n"] / b["n"] <= 2.4): continue
            ym = 0.5 * (min(a["y"], b["y"]) + 0.5 * (a["y_min"] + b["y_min"]) + 0.65)
            nota = abs(0.5 * (a["y_min"] + b["y_min"]) + 0.62 - y_ref) + 0.25 * abs(0.5 * (a["arco"] + b["arco"]))
            if mejor is None or nota < mejor[0]: mejor = (nota, a, b)
    return (mejor[1], mejor[2]) if mejor else None

def frente_local(ob):
    cands = []
    if ob.parent:
        cands = [o for o in ob.parent.children if o != ob and "torso" in o.name.lower()]
    nombre = ob.name.replace("cabeza", "torso")
    if not cands and nombre in bpy.data.objects: cands = [bpy.data.objects[nombre]]
    inv = ob.matrix_world.to_3x3().inverted()
    if cands:
        return (inv @ (cands[0].matrix_world.to_3x3() @ Vector((0, 0, 1)))).normalized(), "torso"
    cam = bpy.context.scene.camera if bpy.context.scene else None
    if cam:
        return (inv @ (cam.matrix_world.translation - ob.matrix_world.translation)).normalized(), "camara"
    return Vector((0, 0, 1)), "local"

def localizar_cara(ob, img, uv_nombre, centro_uv=None):
    """Analiza el decal completo: devuelve geometria de la cara frontal, mascara de boca y mascara de ojos+cejas."""
    w, h = img.size
    px = np.empty(w * h * 4, np.float32); img.pixels.foreach_get(px); px = px.reshape(h, w, 4)
    M = Malla(ob, uv_nombre)

    op = px[..., 3] > 0.15
    r_all, c_all = np.nonzero(op)
    if not len(r_all): raise ValueError(f"{img.name}: el decal esta vacio")
    Pk_all, _ = M.a_3d(np.stack([(c_all + 0.5) / w, (r_all + 0.5) / h], 1))
    ok = ~np.isnan(Pk_all[:, 0])
    r, c, Pk = r_all[ok], c_all[ok], Pk_all[ok]
    ang = _angulo(Pk); y = Pk[:, 1]
    R = float(np.median(np.hypot(Pk[:, 0], Pk[:, 2]))) if len(Pk) else 5.07
    fw, fuente = frente_local(ob); a_fw = math.degrees(math.atan2(fw.x, fw.z))

    hemi = np.abs(_dif(ang, a_fw)) < 95
    rh, ch, yh, angh = r[hemi], c[hemi], y[hemi], ang[hemi]
    arco_fw = np.radians(_dif(angh, a_fw)) * R
    comps = _medir_componentes(rh, ch, arco_fw, yh, np.arange(len(rh)), px=px)
    ojos = _par_de_ojos(comps)

    if ojos:
        tc = a_fw + math.degrees(0.5 * (ojos[0]["arco"] + ojos[1]["arco"]) / R)
        # Altura real del centro de los ojos (robusta aunque una ceja toque un ojo, como en Barbudo)
        ye = 0.5 * (ojos[0]["y_min"] + ojos[1]["y_min"]) + 0.64
        sep_ojos = abs(ojos[0]["arco"] - ojos[1]["arco"])
    else:
        tc = a_fw; ye = ALTO_CILINDRO - 8.7 * MM_LDU; sep_ojos = 2.88
        for _ in range(4):
            sel = (yh > ye - 1.1) & (yh < ye + 1.3) & (np.abs(_dif(angh, tc)) < 75)
            if not sel.any(): break
            rad = np.radians(angh[sel]); tc = math.degrees(math.atan2(np.sin(rad).mean(), np.cos(rad).mean()))

    # Re-centramos arco respecto al verdadero centro tc de la cara
    arco = np.radians(_dif(angh, tc)) * R
    for k in comps:
        ii = k["ii"]
        k["arco_rel"] = float(arco[ii].mean())
        k["arco_rmin"] = float(arco[ii].min())
        k["arco_rmax"] = float(arco[ii].max())

    mask_ojos_cejas = np.zeros((h, w), bool)
    ids_ojos = {id(o) for o in (ojos or [])}
    alturas_cejas = []
    for k in comps:
        ii = k["ii"]
        if id(k) in ids_ojos:
            mask_ojos_cejas[rh[ii], ch[ii]] = True
            continue
        # Cejas: oscuras (no cicatriz bronceada), sobre los ojos, centradas en la cara (no patillas laterales)
        if _es_marca_piel(k["rgb"]): continue
        if k["n"] >= 110 and 0.9 <= k["w"] <= 3.7 and 0.25 <= k["h"] <= 2.0:
            if abs(k["arco_rel"]) <= 3.05 and (ye + 0.40 <= k["y"] <= ye + 2.45) and k["y_min"] >= ye - 0.25:
                mask_ojos_cejas[rh[ii], ch[ii]] = True
                alturas_cejas.append(k["y"])
        # Pestanas o parpados sueltos pegados al ojo
        elif sum(k["rgb"]) / 3.0 < 0.35 and abs(k["arco_rel"]) <= 2.8 and (ye - 0.85 <= k["y"] <= ye + 0.85) and k["w"] <= 2.4 and k["h"] <= 1.8:
            if k["y_min"] >= ye - 1.1:
                mask_ojos_cejas[rh[ii], ch[ii]] = True

    y_boca_def = ye - 5.0 * MM_LDU
    mask_boca = np.zeros((h, w), bool)
    caja = None

    if centro_uv is not None:
        uvc = np.array([centro_uv]); Pc, tri = M.a_3d(uvc)
        if tri[0] < 0: raise ValueError("el punto elegido no cae en el decal")
        y_boca = float(Pc[0, 1])
        info = dict(metodo="manual", ancho_mm=1.9, alto_mm=0.9, frente=fuente, angulo_cara=round(tc, 2),
                    ojos=bool(ojos), altura_ojos=round(ye, 3), altura_boca=round(y_boca, 3), radio_mm=round(R, 3),
                    sep_ojos_mm=round(sep_ojos, 3))
    else:
        cands_boca = []
        for k in comps:
            if id(k) in ids_ojos or _es_marca_piel(k["rgb"]): continue
            if abs(k["arco_rel"]) > 1.95 or not (ye - 3.45 < k["y"] < ye - 0.85): continue
            if k["w"] < 0.78 or k["w"] > 4.6 or k["h"] > 2.3 or k["n"] < 95: continue
            cands_boca.append((k["n"], k["ii"]))
        if cands_boca:
            cands_boca.sort(key=lambda t: -t[0]); ii0 = cands_boca[0][1]
            ya0, ya1 = yh[ii0].min() - 0.45, yh[ii0].max() + 0.45
            aa0, aa1 = arco[ii0].min() - 0.45, arco[ii0].max() + 0.45
            todos = list(ii0)
            for _, ii2 in cands_boca[1:]:
                if yh[ii2].min() < ya1 and yh[ii2].max() > ya0 and arco[ii2].min() < aa1 and arco[ii2].max() > aa0:
                    todos += list(ii2)
            todos = np.array(todos)
            mask_boca[rh[todos], ch[todos]] = True
            caja = (int(rh[todos].min()), int(rh[todos].max()), int(ch[todos].min()), int(ch[todos].max()))
            ancho_mm = round(float(arco[todos].max() - arco[todos].min()), 2)
            alto_mm = round(float(yh[todos].max() - yh[todos].min()), 2)
            y_boca = float(0.5 * (yh[todos].min() + yh[todos].max()))
            metodo = "tinta"
        else:
            ancho_mm, alto_mm, y_boca, metodo = 1.9, 0.9, y_boca_def, "geometria"

        if caja is not None:
            uvc = np.array([[((caja[2] + caja[3]) / 2 + 0.5) / w, ((caja[0] + caja[1]) / 2 + 0.5) / h]])
        else:
            t_rad = math.radians(tc)
            p_est = np.array([math.sin(t_rad) * (R + 0.5), y_boca, math.cos(t_rad) * (R + 0.5)])
            uv = M.uv_de_punto(ob, p_est)
            if uv is None: raise ValueError("no encuentro la zona de la boca en el decal")
            uvc = np.array([uv])
        Pc, tri = M.a_3d(uvc)
        if tri[0] < 0: raise ValueError("el centro de la boca no cae en el decal")
        info = dict(
            metodo=metodo, ancho_mm=ancho_mm, alto_mm=alto_mm, frente=fuente, angulo_cara=round(tc, 2),
            ojos=bool(ojos), altura_ojos=round(ye, 3), altura_boca=round(y_boca, 3), radio_mm=round(R, 3),
            sep_ojos_mm=round(sep_ojos, 3),
            altura_cejas=round(float(np.mean(alturas_cejas)), 3) if alturas_cejas else round(ye + 1.25, 3),
        )

    J = M.jacobiano(int(tri[0])); p = Pc[0]
    n = np.array([p[0], 0.0, p[2]]); n /= np.linalg.norm(n) or 1.0
    up = np.array([0.0, 1.0, 0.0]); derecha = np.cross(-n, up); derecha /= np.linalg.norm(derecha)
    arriba = up - n * up.dot(n); arriba /= np.linalg.norm(arriba)
    A = [[float(derecha @ J[:, 0]), float(derecha @ J[:, 1])], [float(arriba @ J[:, 0]), float(arriba @ J[:, 1])]]
    info.update(uv=[float(uvc[0, 0]), float(uvc[0, 1])], A=A, caja_px=caja, punto=[round(float(x), 3) for x in p])
    return info, px, mask_boca, mask_ojos_cejas

def localizar_boca(ob, img, uv_nombre, centro_uv=None):
    """Compatibilidad con scripts existentes (b_remake.py, tests): devuelve (info, px)."""
    info, px, _, _ = localizar_cara(ob, img, uv_nombre, centro_uv)
    return info, px

def _dilatar_suave(mask, radio_duro=2, pluma=2):
    """Convierte una mascara booleana de rasgos a factor de conservacion [0..1] (0 dentro del rasgo, 1 fuera),
    con dilatacion exacta sin tocar puntos de barba vecinos."""
    if not mask.any(): return np.ones(mask.shape, np.float32)
    m = mask.copy()
    for _ in range(radio_duro):
        p = np.pad(m, 1, mode='constant')
        m = (p[:-2, :-2] | p[:-2, 1:-1] | p[:-2, 2:] |
             p[1:-1, :-2] | p[1:-1, 1:-1] | p[1:-1, 2:] |
             p[2:, :-2] | p[2:, 1:-1] | p[2:, 2:])
    alpha = (~m).astype(np.float32)
    for _ in range(pluma):
        p = np.pad(alpha, 1, mode='edge')
        alpha = np.minimum(alpha, (p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:] + 4.0 * p[1:-1, 1:-1]) / 8.0)
    return alpha

def borrar_boca(px, info, w, h, mask_boca=None, margen=(1.35, 1.6), extra_mm=(0.3, 0.35)):
    """Borra la boca: por componente exacta si existe mask_boca (no muerde puntos de barba), o por elipse suave."""
    out = px.copy()
    if mask_boca is not None and mask_boca.any():
        k = _dilatar_suave(mask_boca, radio_duro=2, pluma=2)
        out[..., 3] *= k
        info["borrado_boca"] = "componente"
        return out
    A = np.array(info["A"])
    semi_mm = np.array([info["ancho_mm"] / 2 * margen[0] + extra_mm[0], max(info["alto_mm"], 0.6) / 2 * margen[1] + extra_mm[1]])
    uc, vc = info["uv"]
    yy, xx = np.mgrid[0:h, 0:w]
    du = (xx + 0.5) / w - uc; dv = (yy + 0.5) / h - vc
    der = A[0, 0] * du + A[0, 1] * dv; arr = A[1, 0] * du + A[1, 1] * dv
    d = np.sqrt((der / semi_mm[0]) ** 2 + (arr / semi_mm[1]) ** 2)
    k = np.clip((d - 0.85) / 0.15, 0.0, 1.0)
    out[..., 3] *= k
    info["borrado_mm"] = [round(float(x), 2) for x in semi_mm * 2]
    return out

def borrar_cara_completa(px_sin_boca, mask_ojos_cejas):
    """Parte del decal sin boca y borra tambien ojos y cejas por componente exacta (preserva barba y cicatrices)."""
    out = px_sin_boca.copy()
    if mask_ojos_cejas is not None and mask_ojos_cejas.any():
        out[..., 3] *= _dilatar_suave(mask_ojos_cejas, radio_duro=2, pluma=2)
    return out

def guardar_png(px, nombre, ruta):
    h, w = px.shape[:2]
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    im = bpy.data.images.new("LS_tmp_" + nombre, w, h, alpha=True)
    im.pixels.foreach_set(px.ravel()); im.filepath_raw = ruta; im.file_format = 'PNG'; im.save()
    bpy.data.images.remove(im)
    nuevo = bpy.data.images.load(ruta, check_existing=False); nuevo.name = nombre
    return nuevo

# ------------------------------------------------------------------ material hibrido completo
def _indice_efectivo(s, u_sock, idx_izq, idx_der):
    es_der = s.m('GREATER_THAN', u_sock, 0.5)
    usa_der = s.m('GREATER_THAN', idx_der, -0.5)
    sel = s.m('MULTIPLY', es_der, usa_der)
    return s.m('ADD', idx_izq, s.m('MULTIPLY', sel, s.m('SUBTRACT', idx_der, idx_izq)))

def _capa_shader(grupo_nodo, tex, uvn, info, carpeta_caras, ruta_atlas, img_sb, img_sc):
    nt = grupo_nodo.node_tree; N = nt.nodes
    carpeta, meta_c = atlas_caras(carpeta_caras)
    ruta_v, meta_v = atlas(ruta_atlas)

    enchufes = (
        "LS visema", "LS emocion", "LS activo",
        "LS cara_activa", "LS cara_completa",
        "LS cejas", "LS ceja_der", "LS ojos", "LS ojo_der",
        "LS extra", "LS bocas", "LS mirada", "LS mirada_y",
    )
    existentes = {s.name for s in nt.interface.items_tree}
    for nombre in enchufes:
        if nombre not in existentes:
            nt.interface.new_socket(nombre, in_out='INPUT', socket_type='NodeSocketFloat')
    gi = next(n for n in N if n.type == 'GROUP_INPUT')

    s = Nodos(nt, tex.location.x, tex.location.y - 450)
    sb = s.n('ShaderNodeTexImage', tex.location.x, tex.location.y - 300, image=img_sb,
             name="LS sin boca", label="LS sin boca", interpolation=tex.interpolation, extension=tex.extension)
    sc_tex = s.n('ShaderNodeTexImage', tex.location.x, tex.location.y - 560, image=img_sc,
                 name="LS sin cara", label="LS sin cara", interpolation=tex.interpolation, extension=tex.extension)
    s.L(uvn.outputs["UV"], sb.inputs["Vector"])
    s.L(uvn.outputs["UV"], sc_tex.inputs["Vector"])

    cara_act = gi.outputs["LS cara_activa"]
    cara_comp = gi.outputs["LS cara_completa"]
    ls_act = gi.outputs["LS activo"]

    # Base del decal: entre sin_boca y sin_cara segun cara_completa, y entre original y limpio segun cara_activa
    c_limpio = s.n('ShaderNodeMix', data_type='RGBA'); s.L(cara_comp, c_limpio.inputs["Factor"])
    s.L(sb.outputs["Color"], c_limpio.inputs["A"]); s.L(sc_tex.outputs["Color"], c_limpio.inputs["B"])
    a_limpio = s.n('ShaderNodeMix', data_type='FLOAT'); s.L(cara_comp, a_limpio.inputs["Factor"])
    s.L(sb.outputs["Alpha"], a_limpio.inputs["A"]); s.L(sc_tex.outputs["Alpha"], a_limpio.inputs["B"])

    col_cur = s.n('ShaderNodeMix', data_type='RGBA'); s.L(cara_act, col_cur.inputs["Factor"])
    s.L(tex.outputs["Color"], col_cur.inputs["A"]); s.L(c_limpio.outputs["Result"], col_cur.inputs["B"])
    alf_cur = s.n('ShaderNodeMix', data_type='FLOAT'); s.L(cara_act, alf_cur.inputs["Factor"])
    s.L(tex.outputs["Alpha"], alf_cur.inputs["A"]); s.L(a_limpio.outputs["Result"], alf_cur.inputs["B"])
    cur_c, cur_a = col_cur.outputs["Result"], alf_cur.outputs["Result"]

    # Coordenadas cilindricas 3D locales (X, Y arriba, Z) centradas en angulo_cara, ye e y_boca
    tc_rad = math.radians(info.get("angulo_cara", 0.0))
    cos_t, sin_t = math.cos(tc_rad), math.sin(tc_rad)
    R_mm = float(info.get("radio_mm", 5.07))
    ye_mm = float(info.get("altura_ojos", 5.6))
    yb_mm = float(info.get("altura_boca", ye_mm - 2.1))
    sep_mm = float(info.get("sep_ojos_mm", 2.88))

    esc_x = max(0.76, min(1.15, sep_mm / (2.0 * meta_c["ojo_x_ldu"] * MM_LDU)))
    dy_ceja = float(info.get("altura_cejas", ye_mm + 1.25)) - ye_mm
    esc_y_sup = max(0.82, min(1.22, dy_ceja / ((meta_c["ojo_y_ldu"] - meta_c["ceja_y_ldu"]) * MM_LDU)))
    esc_boca = max(0.76, min(1.15, float(info.get("ancho_mm", 2.4)) / 2.6))

    tcoord = s.n('ShaderNodeTexCoord', tex.location.x - 1500, tex.location.y - 900)
    sep3 = s.n('ShaderNodeSeparateXYZ', tex.location.x - 1300, tex.location.y - 900)
    s.L(tcoord.outputs["Object"], sep3.inputs[0])
    s.x, s.y = tex.location.x - 1100, tex.location.y - 900
    # xp = X*cos(tc) - Z*sin(tc) (+ hacia la derecha del espectador); zp = X*sin(tc) + Z*cos(tc) (+ hacia el frente)
    xp = s.m('SUBTRACT', s.m('MULTIPLY', sep3.outputs["X"], cos_t), s.m('MULTIPLY', sep3.outputs["Z"], sin_t))
    zp = s.m('ADD', s.m('MULTIPLY', sep3.outputs["X"], sin_t), s.m('MULTIPLY', sep3.outputs["Z"], cos_t))
    dtheta = s.m('ARCTAN2', xp, zp)
    arco_mm = s.m('MULTIPLY', dtheta, R_mm)

    # Coordenadas superiores (extras, cejas, ojos) en espacio de caras.py
    x_ldu_sup = s.m('DIVIDE', arco_mm, MM_LDU * esc_x)
    y_ldu_sup = s.m('SUBTRACT', meta_c["ojo_y_ldu"], s.m('DIVIDE', s.m('SUBTRACT', sep3.outputs["Y"], ye_mm), MM_LDU * esc_y_sup))
    u_sup = s.m('ADD', s.m('DIVIDE', x_ldu_sup, meta_c["ancho_ldu"]), 0.5)
    v_sup = s.m('SUBTRACT', 1.0, s.m('DIVIDE', s.m('SUBTRACT', y_ldu_sup, meta_c["y0_ldu"]), meta_c["alto_ldu"]))
    dentro_sup = s.m('MULTIPLY', s.m('MULTIPLY', s.m('GREATER_THAN', u_sup, 0.0), s.m('LESS_THAN', u_sup, 1.0)),
                     s.m('MULTIPLY', s.m('GREATER_THAN', v_sup, 0.0), s.m('LESS_THAN', v_sup, 1.0)))

    # Coordenadas inferiores (bocas estaticas y visemas) ancladas en yb_mm
    x_ldu_inf = s.m('DIVIDE', arco_mm, MM_LDU * esc_boca)
    y_ldu_inf = s.m('SUBTRACT', meta_c["boca_y_ldu"], s.m('DIVIDE', s.m('SUBTRACT', sep3.outputs["Y"], yb_mm), MM_LDU * esc_boca))
    u_inf = s.m('ADD', s.m('DIVIDE', x_ldu_inf, meta_c["ancho_ldu"]), 0.5)
    v_inf = s.m('SUBTRACT', 1.0, s.m('DIVIDE', s.m('SUBTRACT', y_ldu_inf, meta_c["y0_ldu"]), meta_c["alto_ldu"]))
    dentro_inf = s.m('MULTIPLY', s.m('MULTIPLY', s.m('GREATER_THAN', u_inf, 0.0), s.m('LESS_THAN', u_inf, 1.0)),
                     s.m('MULTIPLY', s.m('GREATER_THAN', v_inf, 0.0), s.m('LESS_THAN', v_inf, 1.0)))

    def superponer(tex_out_c, tex_out_a, mascara, peso, nombre_mix):
        nonlocal cur_c, cur_a
        fac = s.m('MULTIPLY', s.m('MULTIPLY', tex_out_a, mascara), peso)
        mx = s.n('ShaderNodeMix', data_type='RGBA', name=nombre_mix, label=nombre_mix)
        s.L(fac, mx.inputs["Factor"]); s.L(cur_c, mx.inputs["A"]); s.L(tex_out_c, mx.inputs["B"])
        cur_c = mx.outputs["Result"]
        cur_a = s.m('MAXIMUM', cur_a, fac)

    # 1. Extras (se ven siempre que cara_activa = 1, incluso en modo solo_boca si se pide rubor/sudor)
    CapasSup = [
        ("extras", len(meta_c["extras"]), gi.outputs["LS extra"], None, False, cara_act),
        ("cejas", len(meta_c["cejas"]), gi.outputs["LS cejas"], gi.outputs["LS ceja_der"], False, s.m('MULTIPLY', cara_act, cara_comp)),
        ("ojos", len(meta_c["ojos"]), gi.outputs["LS ojos"], gi.outputs["LS ojo_der"], True, s.m('MULTIPLY', cara_act, cara_comp)),
    ]
    for k, (capa, n_filas, idx_i, idx_d, usa_mir, peso) in enumerate(CapasSup):
        idx_eff = _indice_efectivo(s, u_sup, idx_i, idx_d) if idx_d is not None else idx_i
        if usa_mir:
            ua = s.m('SUBTRACT', u_sup, s.m('MULTIPLY', gi.outputs["LS mirada"], 0.035))
            vd = s.m('SUBTRACT', v_sup, s.m('MULTIPLY', gi.outputs["LS mirada_y"], 0.045))
            vb = s.m('MINIMUM', s.m('MAXIMUM', vd, 0.002), 0.998)
        else:
            ua, vb = u_sup, v_sup
        fila = s.m('SUBTRACT', float(n_filas - 1), idx_eff)
        va = s.m('DIVIDE', s.m('ADD', fila, vb), float(n_filas))
        cb_uv = s.n('ShaderNodeCombineXYZ'); s.L(ua, cb_uv.inputs[0]); s.L(va, cb_uv.inputs[1])
        tx = s.n('ShaderNodeTexImage', image=imagen(os.path.join(carpeta, f"{capa}.png")),
                 extension='CLIP', interpolation='Linear', name=f"LS tex_{capa}", label=f"LS tex_{capa}")
        s.L(cb_uv.outputs[0], tx.inputs["Vector"])
        superponer(tx.outputs["Color"], tx.outputs["Alpha"], dentro_sup, peso, f"LS mix_{capa}")

    # 2. Boca estatica del catalogo (activa cuando cara_activa = 1 y lipsync_activo = 0)
    nb = len(meta_c["bocas"])
    vb_boca = s.m('DIVIDE', s.m('ADD', s.m('SUBTRACT', float(nb - 1), gi.outputs["LS bocas"]), v_inf), float(nb))
    cb_b = s.n('ShaderNodeCombineXYZ'); s.L(u_inf, cb_b.inputs[0]); s.L(vb_boca, cb_b.inputs[1])
    tx_b = s.n('ShaderNodeTexImage', image=imagen(os.path.join(carpeta, "bocas.png")),
               extension='CLIP', interpolation='Linear', name="LS tex_bocas", label="LS tex_bocas")
    s.L(cb_b.outputs[0], tx_b.inputs["Vector"])
    peso_boca = s.m('MULTIPLY', cara_act, s.m('SUBTRACT', 1.0, ls_act))
    superponer(tx_b.outputs["Color"], tx_b.outputs["Alpha"], dentro_inf, peso_boca, "LS mix_bocas")

    # 3. Visemas de habla (10 x 16, activos cuando cara_activa = 1 y lipsync_activo = 1)
    rc = meta_v["recorte_ldu"]; ncol, nfil = meta_v["rejilla"]
    cu = s.m('DIVIDE', s.m('SUBTRACT', x_ldu_inf, rc["x0"]), rc["x1"] - rc["x0"])
    cv = s.m('SUBTRACT', 1.0, s.m('DIVIDE', s.m('SUBTRACT', y_ldu_inf, rc["y0"]), rc["y1"] - rc["y0"]))
    dentro_v = s.m('MULTIPLY', s.m('MULTIPLY', s.m('GREATER_THAN', cu, 0.0), s.m('LESS_THAN', cu, 1.0)),
                   s.m('MULTIPLY', s.m('GREATER_THAN', cv, 0.0), s.m('LESS_THAN', cv, 1.0)))
    Uv = s.m('DIVIDE', s.m('ADD', gi.outputs["LS visema"], cu), float(ncol))
    Vv = s.m('DIVIDE', s.m('ADD', s.m('SUBTRACT', float(nfil - 1), gi.outputs["LS emocion"]), cv), float(nfil))
    cb_v = s.n('ShaderNodeCombineXYZ'); s.L(Uv, cb_v.inputs[0]); s.L(Vv, cb_v.inputs[1])
    tx_v = s.n('ShaderNodeTexImage', image=imagen(ruta_v), extension='CLIP', interpolation='Linear',
               name="LS visemas", label="LS visemas")
    s.L(cb_v.outputs[0], tx_v.inputs["Vector"])
    peso_vis = s.m('MULTIPLY', cara_act, ls_act)
    superponer(tx_v.outputs["Color"], tx_v.outputs["Alpha"], dentro_v, peso_vis, "LS color")

    excluir_c = {c_limpio, col_cur}
    excluir_a = {a_limpio, alf_cur}
    for l in list(tex.outputs["Color"].links):
        if l.to_node not in excluir_c: nt.links.new(cur_c, l.to_socket)
    for l in list(tex.outputs["Alpha"].links):
        if l.to_node not in excluir_a: nt.links.new(cur_a, l.to_socket)

def preparar_material(ob_cabeza, slot, info, img_sb, img_sc, carpeta_caras, ruta_atlas, modo_cara="completa"):
    m0 = slot.material
    m = m0.copy(); m.name = (m0.name + " lipsync")[:63]
    gn, tex, uvn = buscar_decal(m)
    gn.node_tree = gn.node_tree.copy(); gn.node_tree.name = (gn.node_tree.name + " lipsync")[:63]
    gn, tex, uvn = buscar_decal(m)
    _capa_shader(gn, tex, uvn, info, carpeta_caras, ruta_atlas, img_sb, img_sc)
    s = Nodos(m.node_tree, gn.location.x - 360, gn.location.y - 300)
    controles = [
        ("idx_visema", "LS visema", 0.0),
        ("idx_emocion_boca", "LS emocion", 0.0),
        ("lipsync_activo", "LS activo", 1.0),
        ("cara_activa", "LS cara_activa", 1.0),
        ("usar_cara_completa", "LS cara_completa", 0.0 if modo_cara == "solo_boca" else 1.0),
        ("idx_cejas", "LS cejas", 0.0),
        ("idx_ceja_der", "LS ceja_der", -1.0),
        ("idx_ojos", "LS ojos", 0.0),
        ("idx_ojo_der", "LS ojo_der", -1.0),
        ("idx_extra", "LS extra", 0.0),
        ("idx_bocas", "LS bocas", 0.0),
        ("mirada", "LS mirada", 0.0),
        ("mirada_y", "LS mirada_y", 0.0),
    ]
    for k, (nombre, enchufe, val) in enumerate(controles):
        v = s.valor(nombre, val, gn.location.x - 360, gn.location.y - 220 - 75 * k)
        m.node_tree.links.new(v, gn.inputs[enchufe])
    m["lipsync"] = "mecabricks"
    m["cara_version"] = 2
    m["lipsync_original"] = m0.name
    slot.link = 'OBJECT'; slot.material = m
    return m

class Mecabricks(Adaptador):
    id = "mecabricks"
    etiqueta = "Cabeza de Mecabricks (híbrida: cara completa o solo boca)"
    usa_emocion = True
    usa_expresion = True

    @classmethod
    def detectar(cls, ob):
        cb, slot = material_original(ob)
        return slot is not None

    def preparado(self):
        cb = cabeza(self.ob)
        if cb is None: return None
        for s in cb.material_slots:
            if s.material and s.material.get("lipsync") == "mecabricks": return s.material
        return None

    def modo_cara(self):
        return self.aj.get("modo_cara", "completa")

    def preparar(self, centro_uv=None, rehacer=False):
        m = self.preparado()
        modo = self.modo_cara()
        if m is not None and m.get("cara_version") == 2 and not rehacer and centro_uv is None:
            if "usar_cara_completa" in m.node_tree.nodes and "modo_cara" in self.aj:
                m.node_tree.nodes["usar_cara_completa"].outputs[0].default_value = 0.0 if modo == "solo_boca" else 1.0
            return json.loads(m.get("lipsync_info", "{}"))
        cb, slot = material_original(self.ob)
        if slot is None: raise ValueError(f"{self.ob.name}: no es una cabeza de Mecabricks con decal")
        if m is not None:
            orig = bpy.data.materials.get(m.get("lipsync_original", ""))
            if orig: slot.material = orig
        gn, tex, uvn = buscar_decal(slot.material)
        img = tex.image; w, h = img.size
        info, px, mask_boca, mask_oc = localizar_cara(cb, img, uvn.uv_map, centro_uv)
        sb = borrar_boca(px, info, w, h, mask_boca=mask_boca)
        sc_px = borrar_cara_completa(sb, mask_oc)
        carpeta = self.aj.get("carpeta") or (bpy.path.abspath("//lipsync") if bpy.data.filepath else
                                             os.path.join(bpy.app.tempdir, "lipsync"))
        base = bpy.path.clean_name(os.path.splitext(img.name)[0])
        img_sb = guardar_png(sb, f"{base}_sin_boca", os.path.join(carpeta, f"{base}_sin_boca.png"))
        img_sc = guardar_png(sc_px, f"{base}_sin_cara", os.path.join(carpeta, f"{base}_sin_cara.png"))
        for im_nueva in (img_sb, img_sc):
            im_nueva.alpha_mode = img.alpha_mode
            im_nueva.colorspace_settings.name = img.colorspace_settings.name
            if self.aj.get("empaquetar", True): im_nueva.pack()
        info["modo_cara"] = modo
        m = preparar_material(cb, slot, info, img_sb, img_sc, self.aj.get("carpeta_caras"), self.aj.get("atlas"), modo_cara=modo)
        m["lipsync_info"] = json.dumps(info)
        return info

    def poner_expresion(self, rasgos, fotograma=None, tocar_boca=True):
        self.preparar(); m = self.preparado(); nt = m.node_tree
        modo = self.modo_cara()
        pares = [
            ("cara_activa", 1.0),
            ("usar_cara_completa", 0.0 if modo == "solo_boca" else 1.0),
            ("idx_cejas", rasgos["idx_cejas"]),
            ("idx_ceja_der", rasgos["idx_ceja_der"]),
            ("idx_ojos", rasgos["idx_ojos"]),
            ("idx_ojo_der", rasgos["idx_ojo_der"]),
            ("idx_extra", rasgos["idx_extra"]),
            ("mirada", rasgos["mirada_x"]),
            ("mirada_y", rasgos["mirada_y"]),
        ]
        if tocar_boca:
            pares += [("idx_bocas", rasgos["idx_bocas"]), ("lipsync_activo", 0.0),
                      ("idx_emocion_boca", rasgos["idx_familia_visema"])]
        for nombre, val in pares:
            sock = nt.nodes[nombre].outputs[0]; sock.default_value = float(val)
            if fotograma is not None:
                CL.poner_tramo(nt, P(nombre), 0, [(fotograma, float(val))], fotograma, fotograma, restaurar=False)
        return dict(material=m.name, expresion=rasgos["expresion"], modo_cara=modo)

    def aplicar_actuacion(self, muestras, f0, f1, tocar_boca=True):
        self.preparar(); m = self.preparado(); nt = m.node_tree
        if not muestras: return dict(claves=0)
        modo = self.modo_cara()
        nt.nodes["cara_activa"].outputs[0].default_value = 1.0
        nt.nodes["usar_cara_completa"].outputs[0].default_value = 0.0 if modo == "solo_boca" else 1.0
        series = {
            "idx_cejas": [(f, r["idx_cejas"]) for f, r in muestras],
            "idx_ceja_der": [(f, r["idx_ceja_der"]) for f, r in muestras],
            "idx_ojos": [(f, r["idx_ojos"]) for f, r in muestras],
            "idx_ojo_der": [(f, r["idx_ojo_der"]) for f, r in muestras],
            "idx_extra": [(f, r["idx_extra"]) for f, r in muestras],
            "mirada": [(f, r["mirada_x"]) for f, r in muestras],
            "mirada_y": [(f, r["mirada_y"]) for f, r in muestras],
        }
        if tocar_boca:
            series["idx_bocas"] = [(f, r["idx_bocas"]) for f, r in muestras]
            series["lipsync_activo"] = [(f0, 0.0)]
        total = 0
        for nombre, cl in series.items():
            defecto = -1.0 if nombre in ("idx_ceja_der", "idx_ojo_der") else 0.0
            fc = CL.poner_tramo(nt, P(nombre), 0, cl, f0, f1, defecto=defecto)
            total += len(fc.keyframe_points)
        return dict(claves=total, muestras=len(muestras), modo_cara=modo)

    def quitar_actuacion(self, f0=None, f1=None, tocar_boca=True):
        m = self.preparado()
        if m is None: return
        nt = m.node_tree
        nodos = ["idx_cejas", "idx_ceja_der", "idx_ojos", "idx_ojo_der", "idx_extra", "mirada", "mirada_y"]
        if tocar_boca: nodos.append("idx_bocas")
        for n in nodos:
            if n not in nt.nodes: continue
            if f0 is None: CL.quitar_curva(nt, P(n))
            else: CL.quitar_tramo(nt, P(n), 0, f0, f1)

    def aplicar(self, pista, emociones, f0, f1):
        self.preparar(); m = self.preparado(); nt = m.node_tree
        _, meta = atlas(self.aj.get("atlas"))
        defecto = self.aj.get("emocion", "neutral")
        modo = self.modo_cara()
        nt.nodes["usar_cara_completa"].outputs[0].default_value = 0.0 if modo == "solo_boca" else 1.0
        vis = [(f, VISEMAS.index(v)) for f, v in pista]
        emo = [(f, fila_visema_de(emocion_en(emociones, f, defecto), meta)) for f, _ in pista]
        CL.poner_tramo(nt, P("idx_visema"), 0, vis, f0, f1)
        CL.poner_tramo(nt, P("idx_emocion_boca"), 0, emo, f0, f1)
        if self.aj.get("fuera", "visemas") == "original":
            CL.poner_tramo(nt, P("cara_activa"), 0, [(f0, 1.0)], f0, f1, defecto=0.0)
            CL.poner_tramo(nt, P("lipsync_activo"), 0, [(f0, 1.0)], f0, f1, defecto=0.0)
        else:
            CL.quitar_curva(nt, P("cara_activa")); nt.nodes["cara_activa"].outputs[0].default_value = 1.0
            CL.quitar_curva(nt, P("lipsync_activo")); nt.nodes["lipsync_activo"].outputs[0].default_value = 1.0
        inf = dict(claves=len(vis), modo_cara=modo)
        if self.aj.get("animar_cara", True):
            tramos = [(f0, defecto)] + list(emociones or [])
            muestras = evaluar_actuacion(
                f0, f1, tramos=tramos, defecto=defecto, fps=float(self.aj.get("fps", 24.0)),
                en_dos=bool(self.aj.get("en_dos", True)), paridad=self.aj.get("paridad", "impar"),
                parpadeo=bool(self.aj.get("parpadeo", True)), mirada_auto=bool(self.aj.get("mirada_auto", False)),
                semilla=abs(hash(self.ob.name)) % 10000, overrides=self.aj.get("overrides"),
            )
            self.aplicar_actuacion(muestras, f0, f1, tocar_boca=False)
            inf["expresion_animada"] = True
        return inf

    def quitar(self, f0=None, f1=None):
        m = self.preparado()
        if m is None: return
        nt = m.node_tree
        for n in ("idx_visema", "idx_emocion_boca", "lipsync_activo", "cara_activa"):
            if n not in nt.nodes: continue
            if f0 is None: CL.quitar_curva(nt, P(n))
            else: CL.quitar_tramo(nt, P(n), 0, f0, f1)
        if self.aj.get("animar_cara", True):
            self.quitar_actuacion(f0, f1, tocar_boca=False)

    def restaurar(self):
        m = self.preparado(); cb = cabeza(self.ob)
        if m is None: return
        for s in cb.material_slots:
            if s.material == m:
                s.material = None; s.link = 'DATA'
