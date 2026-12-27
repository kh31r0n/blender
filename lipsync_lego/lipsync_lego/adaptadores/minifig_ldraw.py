# MINIFIGURAS LDraw (comic/blender/minifig.py): cabeza 3626c con material «MF cara …» proyectado en cilindro.
# Soporta lipsync (10 visemas x 16 familias emocionales) y actuacion facial completa:
#   - 31 expresiones del catalogo
#   - cejas asimetricas (idx_cejas + idx_ceja_der, -1 = simetrica)
#   - ojos asimetricos (idx_ojos + idx_ojo_der, -1 = simetrico)
#   - mirada 2D (mirada = X, mirada_y = Y, sin sangrado entre filas)
#   - capa de detalles/extras (idx_extra: rubor, lagrimas, llanto, sudor, ojeras, furia_marca)
# Actualiza de forma transparente materiales «MF cara …» antiguos (v1) al nuevo atlas v2.
import json, math, os
from . import Adaptador, VISEMAS, atlas, atlas_caras, emocion_en, fila_visema_de, evaluar_actuacion
from .nodos import Nodos, imagen, entrada_enlazada
from .. import claves as CL
from ..nucleo import catalogo as CAT

LDU = 0.04                     # unidades de Blender por LDU en minifig.py
NODOS_CARA = ("idx_cejas", "idx_ceja_der", "idx_ojos", "idx_ojo_der", "idx_extra", "mirada", "mirada_y")
NODOS_BOCA = ("idx_bocas",)
NODOS_LIPSYNC = ("idx_visema", "idx_emocion_boca", "lipsync_activo")

def P(nombre): return f'nodes["{nombre}"].outputs[0].default_value'

def cabeza(ob):
    if ob is None: return None
    if ob.type == 'ARMATURE':
        for o in ob.children:
            if o.get("minifig_pieza") == "cabeza": return o
        return None
    return ob if ob.type == 'MESH' else None

def material_cara(ob):
    cb = cabeza(ob)
    if cb is None: return None
    for s in cb.material_slots:
        m = s.material
        if m and m.node_tree and "tex_bocas" in m.node_tree.nodes and "idx_bocas" in m.node_tree.nodes: return m
    return None

def _indice_efectivo(s, u_sock, idx_izq, idx_der):
    """Si idx_der >= 0 y u > 0.5 usa idx_der; en caso contrario usa idx_izq."""
    es_der = s.m('GREATER_THAN', u_sock, 0.5)
    usa_der = s.m('GREATER_THAN', idx_der, -0.5)
    sel = s.m('MULTIPLY', es_der, usa_der)
    return s.m('ADD', idx_izq, s.m('MULTIPLY', sel, s.m('SUBTRACT', idx_der, idx_izq)))

def asegurar_capas_cara(mat, carpeta_caras=None, ruta_atlas=None, ldu=None):
    """Asegura que un material «MF cara …» (nuevo o antiguo v1) tenga los atlas v2, cejas/ojos asimetricos,
    mirada 2D, capa de extras y capa de visemas. Devuelve True si reconstruyo o anadio capas."""
    nt = mat.node_tree; N = nt.nodes
    carpeta, meta = atlas_caras(carpeta_caras)
    if ldu is None:
        try: ldu = float(json.loads(mat.get("cara_proyeccion", "{}")).get("ldu", LDU))
        except (TypeError, ValueError): ldu = LDU

    # Si ya es v2, solo refrescamos las imagenes por si el atlas se regenero
    if mat.get("cara_version") == 2 and all(k in N for k in (*NODOS_CARA, "idx_bocas", "idx_visema")):
        for capa in ("cejas", "ojos", "bocas", "extras"):
            tn = N.get(f"tex_{capa}")
            if tn: tn.image = imagen(os.path.join(carpeta, f"{capa}.png"))
        ruta_v, _ = atlas(ruta_atlas)
        if "tex_visemas" in N: N["tex_visemas"].image = imagen(ruta_v)
        return False

    # Conservamos valores actuales y el grupo shader plastico ("LEGO realista" o Principled) + color piel y base
    valores_previos = {}
    for k in (*NODOS_CARA, *NODOS_BOCA, *NODOS_LIPSYNC):
        if k in N: valores_previos[k] = float(N[k].outputs[0].default_value)

    color_piel = tuple(mat.diffuse_color[:4]) if len(mat.diffuse_color) >= 4 else (0.8, 0.6, 0.4, 1.0)
    for nd in N:
        if nd.type == 'RGB': color_piel = tuple(nd.outputs[0].default_value); break

    base_nombre = "vacia"
    try: base_nombre = json.loads(mat.get("caras", "{}")).get("bases", "vacia")
    except (TypeError, ValueError): pass
    img_base = N["tex_base"].image if ("tex_base" in N and N["tex_base"].image) else None
    ruta_base = os.path.join(carpeta, f"base_{base_nombre}.png")
    if img_base is None and os.path.exists(ruta_base): img_base = imagen(ruta_base)

    # Localizamos el nodo de sombreado final (grupo LEGO realista o BSDF) y el Output
    out = next((n for n in N if n.type == 'OUTPUT_MATERIAL'), None)
    sh_final = next((n for n in N if n.type == 'GROUP' and "Color" in n.inputs), None)
    if sh_final is None:
        sh_final = next((n for n in N if n.type == 'BSDF_PRINCIPLED'), None)

    # Borramos todos los nodos excepto sh_final y out para reconstruir un grafo limpio v2
    conservados = {n for n in (out, sh_final) if n is not None}
    for nd in list(N):
        if nd not in conservados: N.remove(nd)
    if out is None: out = nt.nodes.new('ShaderNodeOutputMaterial'); out.location = (1700, 0)
    if sh_final is None:
        sh_final = nt.nodes.new('ShaderNodeBsdfPrincipled'); sh_final.location = (1400, 0)
        nt.links.new(sh_final.outputs[0], out.inputs["Surface"])
    elif not out.inputs["Surface"].is_linked:
        nt.links.new(sh_final.outputs[0], out.inputs["Surface"])
    sock_color_destino = sh_final.inputs["Color"] if "Color" in sh_final.inputs else sh_final.inputs["Base Color"]

    s = Nodos(nt, -1600, 0)
    tc = s.n('ShaderNodeTexCoord', -1600, 0)
    sep = s.n('ShaderNodeSeparateXYZ', -1400, 0); s.L(tc.outputs["Object"], sep.inputs[0])
    s.x, s.y = -1200, 0
    theta = s.m('ARCTAN2', sep.outputs["X"], s.m('MULTIPLY', sep.outputs["Y"], -1.0))     # 0 = frente (-Y)
    u = s.m('ADD', s.m('DIVIDE', theta, math.pi), 0.5)
    y_ldu = s.m('DIVIDE', sep.outputs["Z"], -ldu)
    v = s.m('SUBTRACT', 1.0, s.m('DIVIDE', s.m('SUBTRACT', y_ldu, meta["y0_ldu"]), meta["alto_ldu"]))
    dentro = s.m('MULTIPLY', s.m('MULTIPLY', s.m('GREATER_THAN', u, 0.0), s.m('LESS_THAN', u, 1.0)),
                 s.m('MULTIPLY', s.m('GREATER_THAN', v, 0.0), s.m('LESS_THAN', v, 1.0)))

    rgb = s.n('ShaderNodeRGB', -300, 500); rgb.outputs[0].default_value = color_piel
    actual = rgb.outputs[0]

    # Controles Value
    idx_cejas = s.valor("idx_cejas", valores_previos.get("idx_cejas", 0.0), -1500, -350)
    idx_ceja_der = s.valor("idx_ceja_der", valores_previos.get("idx_ceja_der", -1.0), -1500, -430)
    idx_ojos = s.valor("idx_ojos", valores_previos.get("idx_ojos", 0.0), -1500, -530)
    idx_ojo_der = s.valor("idx_ojo_der", valores_previos.get("idx_ojo_der", -1.0), -1500, -610)
    mirada = s.valor("mirada", valores_previos.get("mirada", 0.0), -1500, -710)
    mirada_y = s.valor("mirada_y", valores_previos.get("mirada_y", 0.0), -1500, -790)
    idx_extra = s.valor("idx_extra", valores_previos.get("idx_extra", 0.0), -1500, -890)
    idx_bocas = s.valor("idx_bocas", valores_previos.get("idx_bocas", 0.0), -1500, -990)
    activo = s.valor("lipsync_activo", valores_previos.get("lipsync_activo", 0.0), -1500, -1120)

    # 1. Capa base (barba, arrugas)
    if img_base is not None:
        cb0 = s.n('ShaderNodeCombineXYZ', -650, 260); s.L(u, cb0.inputs[0]); s.L(v, cb0.inputs[1])
        tb0 = s.n('ShaderNodeTexImage', -420, 260, image=img_base, extension='EXTEND', interpolation='Linear', name="tex_base")
        s.L(cb0.outputs[0], tb0.inputs["Vector"])
        mx0 = s.n('ShaderNodeMix', 120, 320, data_type='RGBA')
        s.L(s.m('MULTIPLY', tb0.outputs["Alpha"], dentro), mx0.inputs["Factor"])
        s.L(actual, mx0.inputs["A"]); s.L(tb0.outputs["Color"], mx0.inputs["B"])
        actual = mx0.outputs["Result"]

    # 2. Extras (rubor, lagrimas, sudor, ojeras...) + Cejas + Ojos + Bocas
    definiciones = [
        ("extras", len(meta["extras"]), idx_extra, None, False),
        ("cejas", len(meta["cejas"]), idx_cejas, idx_ceja_der, False),
        ("ojos", len(meta["ojos"]), idx_ojos, idx_ojo_der, True),
        ("bocas", len(meta["bocas"]), idx_bocas, None, False),
    ]
    for k, (capa, n_filas, idx_i, idx_d, usa_mirada) in enumerate(definiciones):
        y0 = -280 * k
        s.x, s.y = -1050, y0
        idx_eff = _indice_efectivo(s, u, idx_i, idx_d) if idx_d is not None else idx_i
        if usa_mirada:
            ua = s.m('SUBTRACT', u, s.m('MULTIPLY', mirada, 0.035))
            v_desp = s.m('SUBTRACT', v, s.m('MULTIPLY', mirada_y, 0.045))
            v_base = s.m('MINIMUM', s.m('MAXIMUM', v_desp, 0.002), 0.998)
        else:
            ua = u; v_base = v
        fila = s.m('SUBTRACT', float(n_filas - 1), idx_eff)
        va = s.m('DIVIDE', s.m('ADD', fila, v_base), float(n_filas))
        comb = s.n('ShaderNodeCombineXYZ', -620, y0); s.L(ua, comb.inputs[0]); s.L(va, comb.inputs[1])
        tex = s.n('ShaderNodeTexImage', -400, y0, image=imagen(os.path.join(carpeta, f"{capa}.png")),
                  extension='CLIP', interpolation='Linear', name=f"tex_{capa}", label=f"tex_{capa}")
        s.L(comb.outputs[0], tex.inputs["Vector"])
        fac = s.m('MULTIPLY', tex.outputs["Alpha"], dentro)
        if capa == "bocas":
            fac = s.m('MULTIPLY', fac, s.m('SUBTRACT', 1.0, activo))
        mx = s.n('ShaderNodeMix', 240 + 130 * k, 220 - 65 * k, data_type='RGBA', name=f"mix_{capa}")
        s.L(fac, mx.inputs["Factor"]); s.L(actual, mx.inputs["A"]); s.L(tex.outputs["Color"], mx.inputs["B"])
        actual = mx.outputs["Result"]

    s.L(actual, sock_color_destino)
    mat["cara_version"] = 2
    mat["lipsync"] = "minifig_ldraw"

    # 3. Capa de visemas (10 x 16)
    capa_visemas(mat, ruta_atlas, ldu=ldu, valores_previos=valores_previos)
    return True

def capa_visemas(mat, ruta_atlas=None, ldu=None, valores_previos=None):
    """Anade (o actualiza) la capa de visemas al material de cara."""
    nt = mat.node_tree; N = nt.nodes
    if mat.get("cara_version") != 2 and valores_previos is None:
        return asegurar_capas_cara(mat, ruta_atlas=ruta_atlas, ldu=ldu)
    ruta, meta = atlas(ruta_atlas)
    if "idx_visema" in N and "tex_visemas" in N:
        N["tex_visemas"].image = imagen(ruta); return False
    if ldu is None:
        try: ldu = float(json.loads(mat.get("cara_proyeccion", "{}")).get("ldu", LDU))
        except (TypeError, ValueError): ldu = LDU
    vp = valores_previos or {}
    rc = meta["recorte_ldu"]; ncol, nfil = meta["rejilla"]; R = meta["r_cabeza_ldu"]
    s = Nodos(nt, -1400, -1450)
    idx_v = s.valor("idx_visema", vp.get("idx_visema", 0.0), -1500, -1220)
    idx_e = s.valor("idx_emocion_boca", vp.get("idx_emocion_boca", 0.0), -1500, -1300)
    activo = s.valor("lipsync_activo", vp.get("lipsync_activo", 0.0), -1500, -1120)
    tc = s.n('ShaderNodeTexCoord', -1400, -1450)
    sep = s.n('ShaderNodeSeparateXYZ', -1200, -1450); s.L(tc.outputs["Object"], sep.inputs[0])
    s.x, s.y = -1000, -1450
    theta = s.m('ARCTAN2', sep.outputs["X"], s.m('MULTIPLY', sep.outputs["Y"], -1.0))
    x_ldu = s.m('MULTIPLY', theta, R)
    y_ldu = s.m('DIVIDE', sep.outputs["Z"], -ldu)
    cu = s.m('DIVIDE', s.m('SUBTRACT', x_ldu, rc["x0"]), rc["x1"] - rc["x0"])
    cv = s.m('SUBTRACT', 1.0, s.m('DIVIDE', s.m('SUBTRACT', y_ldu, rc["y0"]), rc["y1"] - rc["y0"]))
    dentro = s.m('MULTIPLY', s.m('MULTIPLY', s.m('GREATER_THAN', cu, 0.0), s.m('LESS_THAN', cu, 1.0)),
                 s.m('MULTIPLY', s.m('GREATER_THAN', cv, 0.0), s.m('LESS_THAN', cv, 1.0)))
    U = s.m('DIVIDE', s.m('ADD', idx_v, cu), float(ncol))
    V = s.m('DIVIDE', s.m('ADD', s.m('SUBTRACT', float(nfil - 1), idx_e), cv), float(nfil))
    comb = s.n('ShaderNodeCombineXYZ', -200, -1450); s.L(U, comb.inputs[0]); s.L(V, comb.inputs[1])
    tex = s.n('ShaderNodeTexImage', 0, -1450, image=imagen(ruta), extension='CLIP', interpolation='Linear',
              name="tex_visemas", label="tex_visemas")
    s.L(comb.outputs[0], tex.inputs["Vector"])
    s.x, s.y = 300, -1450
    fac = s.m('MULTIPLY', s.m('MULTIPLY', tex.outputs["Alpha"], dentro), activo)
    sh_final = next((n for n in N if n.type == 'GROUP' and "Color" in n.inputs and n.inputs["Color"].is_linked), None)
    if sh_final is None:
        sh_final = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    sock_dest = sh_final.inputs["Color"] if "Color" in sh_final.inputs else sh_final.inputs["Base Color"]
    previo = entrada_enlazada(sock_dest)
    mix = s.n('ShaderNodeMix', sh_final.location.x - 220, sh_final.location.y + 240, data_type='RGBA', name="mix_visemas")
    s.L(fac, mix.inputs["Factor"]); s.L(previo, mix.inputs["A"]); s.L(tex.outputs["Color"], mix.inputs["B"])
    s.L(mix.outputs["Result"], sock_dest)
    mat["lipsync"] = "minifig_ldraw"
    return True

class MinifigLDraw(Adaptador):
    id = "minifig_ldraw"
    etiqueta = "Minifigura LDraw (cara completa animada)"
    usa_emocion = True
    usa_expresion = True

    @classmethod
    def detectar(cls, ob): return material_cara(ob) is not None

    def material(self):
        m = material_cara(self.ob)
        if m is None: raise ValueError(f"{self.ob.name}: no tiene la cara de minifig.py (nodos tex_bocas/idx_bocas)")
        return m

    def preparar(self):
        m = self.material()
        nueva = asegurar_capas_cara(m, self.aj.get("carpeta_caras"), self.aj.get("atlas"))
        return dict(material=m.name, actualizado_v2=nueva)

    def poner_expresion(self, rasgos, fotograma=None, tocar_boca=True):
        m = self.material(); self.preparar(); nt = m.node_tree
        pares = [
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
        return dict(material=m.name, expresion=rasgos["expresion"])

    def aplicar_actuacion(self, muestras, f0, f1, tocar_boca=True):
        m = self.material(); self.preparar(); nt = m.node_tree
        if not muestras: return dict(claves=0)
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
        return dict(claves=total, muestras=len(muestras))

    def quitar_actuacion(self, f0=None, f1=None, tocar_boca=True):
        m = material_cara(self.ob)
        if m is None or not m.node_tree: return
        nt = m.node_tree
        nodos = list(NODOS_CARA) + (list(NODOS_BOCA) if tocar_boca else [])
        for n in nodos:
            if n not in nt.nodes: continue
            if f0 is None: CL.quitar_curva(nt, P(n))
            else: CL.quitar_tramo(nt, P(n), 0, f0, f1)

    def aplicar(self, pista, emociones, f0, f1):
        m = self.material(); self.preparar(); nt = m.node_tree
        _, meta = atlas(self.aj.get("atlas"))
        defecto = self.aj.get("emocion", "neutral")
        vis = [(f, VISEMAS.index(v)) for f, v in pista]
        emo = [(f, fila_visema_de(emocion_en(emociones, f, defecto), meta)) for f, _ in pista]
        CL.poner_tramo(nt, P("idx_visema"), 0, vis, f0, f1)
        CL.poner_tramo(nt, P("idx_emocion_boca"), 0, emo, f0, f1)
        if self.aj.get("fuera", "original") == "original":
            CL.poner_tramo(nt, P("lipsync_activo"), 0, [(f0, 1.0)], f0, f1, defecto=0.0)
        else:
            CL.quitar_curva(nt, P("lipsync_activo")); nt.nodes["lipsync_activo"].outputs[0].default_value = 1.0
        inf = dict(claves=len(vis))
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
        m = material_cara(self.ob)
        if m is None or "idx_visema" not in m.node_tree.nodes: return
        nt = m.node_tree
        for n in NODOS_LIPSYNC:
            if n not in nt.nodes: continue
            if f0 is None: CL.quitar_curva(nt, P(n))
            else: CL.quitar_tramo(nt, P(n), 0, f0, f1)
        if f0 is None: nt.nodes["lipsync_activo"].outputs[0].default_value = 0.0
        if self.aj.get("animar_cara", True):
            self.quitar_actuacion(f0, f1, tocar_boca=False)
