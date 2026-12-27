# PANELES «LipSync» y «Catálogo de Expresiones» en la barra lateral de la vista 3D.
import os
import bpy
from . import servicio as SV
from . import nucleo as N
from . import adaptadores as AD
from .nucleo import catalogo as CAT
from .operadores import pista_activa, objeto_facial, parametros

_CACHE = {}

def pista_cacheada(p, context):
    if p.datos is None: return None, None
    pr = parametros(p, context); txt = p.datos.as_string()
    clave = (p.datos.name, hash(txt), tuple(sorted(pr.items())))
    if clave not in _CACHE:
        d = SV.leer_de_blend(p.datos)
        if not d: return None, None
        _CACHE.clear(); _CACHE[clave] = (d, N.pista(d, **pr))
    return _CACHE[clave]

class LIPSYNC_UL_pistas(bpy.types.UIList):
    def draw_item(self, context, layout, data, item, icon, active_data, active_propname, index):
        fila = layout.row(align=True)
        fila.prop(item, "nombre", text="", emboss=False, icon='SPEAKER')
        fila.label(text=item.objeto.name if item.objeto else "—")
        fila.label(text=f"f{item.fotograma}")

class LIPSYNC_UL_emociones(bpy.types.UIList):
    def draw_item(self, context, layout, data, item, icon, active_data, active_propname, index):
        fila = layout.row(align=True); fila.prop(item, "fotograma", text=""); fila.prop(item, "emocion", text="")

class LIPSYNC_UL_tramos_faciales(bpy.types.UIList):
    def draw_item(self, context, layout, data, item, icon, active_data, active_propname, index):
        fila = layout.row(align=True)
        fila.prop(item, "fotograma", text="f")
        fila.prop(item, "expresion", text="")
        if item.extra != "PRESET":
            fila.label(text=item.extra, icon='SPARKLES')

class LIPSYNC_PT_principal(bpy.types.Panel):
    bl_label = "LipSync (Audio → Voz)"; bl_idname = "LIPSYNC_PT_principal"
    bl_space_type = 'VIEW_3D'; bl_region_type = 'UI'; bl_category = "LipSync"

    def draw(self, context):
        lay = self.layout; ls = context.scene.lipsync
        fila = lay.row()
        fila.template_list("LIPSYNC_UL_pistas", "", ls, "pistas", ls, "activa", rows=3)
        col = fila.column(align=True)
        col.operator("lipsync.pista_nueva", text="", icon='ADD')
        col.operator("lipsync.pista_quitar", text="", icon='REMOVE')
        p = pista_activa(context)
        if p is None:
            lay.label(text="Añade una pista de audio, o usa el Catálogo abajo sin audio", icon='INFO'); return
        col = lay.column()
        col.prop(p, "audio"); col.prop(p, "objeto")
        fila = col.row(); fila.prop(p, "adaptador")
        aid = (AD.detectar(p.objeto) if p.adaptador == "AUTO" else p.adaptador) if p.objeto else None
        if p.objeto and p.adaptador == "AUTO":
            col.label(text=f"Detectado: {AD.POR_ID[aid].etiqueta if aid else 'ninguno (elige uno)'}",
                      icon='CHECKMARK' if aid else 'ERROR')
        if aid == "mecabricks":
            col.prop(p, "modo_cara")
        col.prop(p, "fotograma"); col.prop(p, "texto"); col.prop(p, "texto_bloque")
        col.prop(p, "emocion")
        if aid in ("anime", "mecabricks", "minifig_ldraw", "kontari"):
            f_act = col.row(align=True)
            f_act.prop(p, "animar_cara", toggle=True)
            sub_p = f_act.row(align=True); sub_p.enabled = p.animar_cara
            sub_p.prop(p, "parpadeo", text="Parpadeo", toggle=True)
            sub_p.prop(p, "mirada_auto", text="Mirada", toggle=True)
        if aid == "anime":
            f_vol = col.row(align=True)
            f_vol.prop(p, "usar_volumen", text="Volumen", toggle=True)
            f_vol.prop(p, "intensidad", text="Intensidad")
        fila = lay.row(align=True)
        fila.operator("lipsync.analizar", icon='VIEWZOOM')
        fila.operator("lipsync.aplicar", icon='KEYINGSET')
        fila.operator("lipsync.oir", icon='PLAY_SOUND')
        fila.operator("lipsync.quitar", icon='X')
        if aid in ("mecabricks", "minifig_ldraw", "kontari"):
            fila = lay.row(align=True)
            op0 = fila.operator("lipsync.preparar_cara", icon='USER'); op0.desde_facial = False
            if aid == "mecabricks":
                op = fila.operator("lipsync.preparar_cara", text="Boca en el cursor", icon='PIVOT_CURSOR')
                op.usar_cursor = True; op.desde_facial = False
        d, pista = pista_cacheada(p, context)
        caja = lay.box()
        if d is None:
            caja.label(text="Sin analizar", icon='INFO')
        else:
            caja.label(text=f"{d['fuente']} · {len(d['palabras'])} palabras · {d['audio']['duracion']:.2f} s")
            if d.get("oov"): caja.label(text="Fuera de vocabulario: " + ", ".join(d["oov"]), icon='ERROR')
            if not d.get("texto") and d.get("transcripcion"):
                caja.label(text="Oído: " + d["transcripcion"][:80], icon='OUTLINER_DATA_SPEAKER')
            if not os.path.isdir(SV.ruta_modelo()): caja.label(text="Sin modelo de Vosk (ver Preferencias)", icon='ERROR')
        caja = lay.box(); caja.label(text="Cambios de expresión en el audio", icon='MONKEY')
        fila = caja.row(); fila.template_list("LIPSYNC_UL_emociones", "", p, "emociones", p, "emocion_activa", rows=2)
        c2 = fila.column(align=True)
        c2.operator("lipsync.emocion", text="", icon='ADD')
        op = c2.operator("lipsync.emocion", text="", icon='REMOVE'); op.quitar = True
        caja = lay.box()
        caja.prop(p, "retoque_visible", text="Retoque de visema en el fotograma actual",
                  icon='TRIA_DOWN' if p.retoque_visible else 'TRIA_RIGHT', emboss=False)
        if p.retoque_visible and d is not None and pista:
            f = context.scene.frame_current
            actual = next((v for ff, v in reversed(pista) if ff <= f), "reposo") if pista and f >= pista[0][0] else "—"
            palabra = N.palabra_en(d, parametros(p, context)["fps"], p.fotograma, f)
            caja.label(text=f"Fotograma {f}: {actual}  «{palabra}»")
            rej = caja.grid_flow(columns=5, align=True)
            for v in N.VISEMAS:
                op = rej.operator("lipsync.retoque", text=v, depress=(v == actual)); op.visema = v
            op = caja.operator("lipsync.retoque", text="Borrar retoque", icon='LOOP_BACK'); op.borrar = True
            if d.get("retoques"): caja.label(text=f"{len(d['retoques'])} retoques")
        caja = lay.box()
        caja.prop(p, "avanzado_visible", text="Avanzado", icon='TRIA_DOWN' if p.avanzado_visible else 'TRIA_RIGHT', emboss=False)
        if p.avanzado_visible:
            c = caja.column()
            c.prop(p, "en_dos"); sub = c.row(); sub.enabled = p.en_dos; sub.prop(p, "paridad")
            c.prop(p, "anticipacion"); c.prop(p, "minimo"); c.prop(p, "fuera")
            c.prop(p, "suave"); c.prop(p, "mapa"); c.prop(p, "coleccion"); c.prop(p, "prop_ruta")

class LIPSYNC_PT_catalogo(bpy.types.Panel):
    bl_label = "Catálogo y Actuación Facial"; bl_idname = "LIPSYNC_PT_catalogo"
    bl_space_type = 'VIEW_3D'; bl_region_type = 'UI'; bl_category = "LipSync"

    def draw(self, context):
        lay = self.layout; fc = context.scene.lipsync.facial
        ob = objeto_facial(context)
        col = lay.column()
        col.prop(fc, "objeto")
        aid = (AD.detectar(ob) if fc.adaptador == "AUTO" else fc.adaptador) if ob else None
        if ob:
            col.label(text=f"{ob.name} → {AD.POR_ID[aid].etiqueta if aid else 'no reconocido'}",
                      icon='USER' if aid else 'ERROR')
        if aid == "mecabricks":
            fila_m = col.row(align=True)
            fila_m.prop(fc, "modo_cara", text="Cara")
            op_p = fila_m.operator("lipsync.preparar_cara", text="", icon='FILE_REFRESH')
            op_p.desde_facial = True; op_p.rehacer = True

        # Rejilla del catalogo de 31 expresiones filtrable por categoria
        caja = lay.box()
        cab = caja.row(align=True)
        cab.prop(fc, "categoria", text="")
        cab.prop(fc, "insertar_clave", text="Clave", icon='KEY_HLT', toggle=True)
        cab.prop(fc, "tocar_boca", text="Boca", toggle=True)

        rej = caja.grid_flow(columns=3, align=True)
        for k, d in CAT.EXPRESIONES.items():
            if fc.categoria != "TODAS" and d["categoria"] != fc.categoria:
                continue
            op = rej.operator("lipsync.poner_expresion", text=d["etiqueta"], depress=(fc.expresion == k))
            op.expresion = k; op.forzar_clave = False

        f_ap = caja.row(align=True)
        f_ap.prop(fc, "apertura", slider=True)
        op_k = f_ap.operator("lipsync.poner_expresion", text="Fijar clave aquí", icon='KEYINGSET')
        op_k.expresion = fc.expresion; op_k.forzar_clave = True

        # Rasgos sueltos (cejas asimetricas, ojos, mirada X/Y, boca, extras)
        caja_r = lay.box()
        caja_r.prop(fc, "rasgos_visibles", text="Rasgos sueltos (cejas, ojos, mirada y detalles)",
                    icon='TRIA_DOWN' if fc.rasgos_visibles else 'TRIA_RIGHT', emboss=False)
        if fc.rasgos_visibles:
            cr = caja_r.column(align=True)
            r1 = cr.row(align=True); r1.prop(fc, "ceja_izq", text="Ceja I"); r1.prop(fc, "ceja_der", text="Ceja D")
            r2 = cr.row(align=True); r2.prop(fc, "ojo_izq", text="Ojo I"); r2.prop(fc, "ojo_der", text="Ojo D")
            cr.prop(fc, "boca"); cr.prop(fc, "extra")
            cr.prop(fc, "usar_mirada")
            if fc.usar_mirada:
                rm = cr.row(align=True); rm.prop(fc, "mirada_x", text="X"); rm.prop(fc, "mirada_y", text="Y")
            rb = cr.row(align=True)
            op_a = rb.operator("lipsync.poner_expresion", text="Probar rasgos", icon='HIDE_OFF')
            op_a.expresion = fc.expresion; op_a.forzar_clave = False
            rb.operator("lipsync.limpiar_rasgos", text="Reset", icon='LOOP_BACK')

        # Linea de tiempo facial sin audio (parpadeo + mirada viva + tramos)
        caja_t = lay.box()
        caja_t.prop(fc, "pista_visible", text="Línea de tiempo facial (con o sin audio)",
                    icon='TRIA_DOWN' if fc.pista_visible else 'TRIA_RIGHT', emboss=False)
        if fc.pista_visible:
            ct = caja_t.column()
            rt = ct.row(align=True); rt.prop(fc, "f_inicio"); rt.prop(fc, "f_fin")
            ro = ct.row(align=True)
            ro.prop(fc, "parpadeo", toggle=True)
            ro.prop(fc, "mirada_auto", toggle=True)
            ro.prop(fc, "en_dos", toggle=True)
            ft = ct.row()
            ft.template_list("LIPSYNC_UL_tramos_faciales", "", fc, "tramos", fc, "tramo_activo", rows=3)
            bt = ft.column(align=True)
            bt.operator("lipsync.tramo_facial", text="", icon='ADD').quitar = False
            bt.operator("lipsync.tramo_facial", text="", icon='REMOVE').quitar = True
            ra = ct.row(align=True)
            ra.operator("lipsync.aplicar_actuacion", icon='ACTION')
            op_q = ra.operator("lipsync.quitar_actuacion", text="Quitar", icon='X'); op_q.todo = False

        # Creador de personajes Kontari
        caja_k = lay.box()
        caja_k.prop(fc, "kontari_visible", text="Cuentos Kontari: traer personaje a la escena",
                    icon='TRIA_DOWN' if fc.kontari_visible else 'TRIA_RIGHT', emboss=False)
        if fc.kontari_visible:
            ck = caja_k.column()
            ck.prop(fc, "kontari_estilo")
            ck.prop(fc, "kontari_quien")
            ck.operator("lipsync.crear_kontari", icon='OUTLINER_OB_ARMATURE')

CLASES = (
    LIPSYNC_UL_pistas,
    LIPSYNC_UL_emociones,
    LIPSYNC_UL_tramos_faciales,
    LIPSYNC_PT_principal,
    LIPSYNC_PT_catalogo,
)

def register():
    for c in CLASES: bpy.utils.register_class(c)

def unregister():
    for c in reversed(CLASES): bpy.utils.unregister_class(c)
