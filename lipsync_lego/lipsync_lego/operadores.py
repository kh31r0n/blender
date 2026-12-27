# OPERADORES lipsync.*: analisis y sincronia con audio + catalogo de expresiones y actuacion facial sin audio.
import json, os
import bpy
from bpy.props import BoolProperty, EnumProperty, IntProperty, StringProperty
from . import servicio as SV
from . import nucleo as N
from . import adaptadores as AD
from .adaptadores import mecabricks as MB
from .nucleo import catalogo as CAT

ITEMS_VISEMA = [(v, v, "") for v in N.VISEMAS]
ITEMS_EXPR = [(k, d["etiqueta"], "") for k, d in CAT.EXPRESIONES.items()]

def pista_activa(context):
    ls = context.scene.lipsync
    return ls.pistas[ls.activa] if 0 <= ls.activa < len(ls.pistas) else None

def objeto_facial(context):
    fc = context.scene.lipsync.facial
    return fc.objeto or context.object

def fps(context):
    r = context.scene.render; return r.fps / r.fps_base

def ajustes_de(p):
    aj = {
        "modo_cara": p.modo_cara,
        "animar_cara": p.animar_cara,
        "parpadeo": p.parpadeo,
        "mirada_auto": p.mirada_auto,
        "usar_volumen": p.usar_volumen,
        "intensidad": p.intensidad,
    }
    if p.fuera != "AUTO": aj["fuera"] = p.fuera
    if p.suave: aj["suave"] = p.suave
    if p.mapa.strip(): aj["mapa"] = json.loads(p.mapa)
    if p.coleccion: aj["coleccion"] = p.coleccion.name
    if p.prop_ruta.strip() and p.prop_ruta != '["lipsync_visema"]': aj["ruta"] = p.prop_ruta
    return aj

def emociones_de(p): return [(e.fotograma, e.emocion) for e in p.emociones]

def nombre_datos(p): return f"LipSync · {p.nombre}"

def parametros(p, context):
    return dict(fps=fps(context), f_inicio=p.fotograma, en_dos=p.en_dos, paridad=p.paridad,
                anticipacion=p.anticipacion / 1000.0, minimo=p.minimo)

def analizar_pista(p, context, log=print):
    if not p.audio: raise ValueError(f"{p.nombre}: falta el audio")
    previos = SV.leer_de_blend(p.datos) or {}
    datos = SV.analizar(p.audio, p.texto_final() or None, log=log)
    datos["retoques"] = previos.get("retoques", {}) if previos.get("audio", {}).get("huella") == datos["audio"]["huella"] else {}
    p.datos = SV.guardar_en_blend(datos, nombre_datos(p))
    return datos

def aplicar_pista(p, context, log=print):
    if p.objeto is None: raise ValueError(f"{p.nombre}: falta el personaje")
    datos = SV.leer_de_blend(p.datos) or analizar_pista(p, context, log)
    pr = parametros(p, context)
    return SV.aplicar(p.objeto, datos, pr["f_inicio"], pr["fps"], p.adaptador, p.emocion, emociones_de(p), pr["en_dos"],
                      pr["paridad"], pr["anticipacion"], pr["minimo"], ajustes_de(p))

def pistas_objetivo(context, indice, todas):
    ls = context.scene.lipsync
    if todas: return list(ls.pistas)
    i = ls.activa if indice < 0 else indice
    return [ls.pistas[i]] if 0 <= i < len(ls.pistas) else []

class _ConPista:
    indice: IntProperty(name="Pista", default=-1, description="-1 = la activa")
    todas: BoolProperty(name="Todas", default=False)

class LIPSYNC_OT_analizar(_ConPista, bpy.types.Operator):
    """Analiza el audio de la pista: palabras, fonemas y bocas"""
    bl_idname = "lipsync.analizar"; bl_label = "Analizar"; bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        for p in pistas_objetivo(context, self.indice, self.todas):
            try: d = analizar_pista(p, context, log=lambda m: self.report({'INFO'}, m))
            except Exception as e: self.report({'ERROR'}, f"{p.nombre}: {e}"); return {'CANCELLED'}
            oov = f", fuera de vocabulario: {', '.join(d['oov'])}" if d["oov"] else ""
            self.report({'INFO'}, f"{p.nombre}: {d['fuente']}, {len(d['palabras'])} palabras{oov}")
        return {'FINISHED'}

class LIPSYNC_OT_aplicar(_ConPista, bpy.types.Operator):
    """Escribe las claves de la boca y la expresión del personaje (analiza antes si hace falta)"""
    bl_idname = "lipsync.aplicar"; bl_label = "Aplicar"; bl_options = {'REGISTER', 'UNDO'}
    reanalizar: BoolProperty(name="Analizar de nuevo", default=False)

    def execute(self, context):
        for p in pistas_objetivo(context, self.indice, self.todas):
            try:
                if self.reanalizar or p.datos is None: analizar_pista(p, context)
                inf = aplicar_pista(p, context)
            except Exception as e: self.report({'ERROR'}, f"{p.nombre}: {e}"); return {'CANCELLED'}
            self.report({'INFO'}, f"{p.nombre}: {inf['adaptador']}, fotogramas {inf['f0']}-{inf['f1']}, {inf['cambios']} cambios de boca")
        return {'FINISHED'}

class LIPSYNC_OT_quitar(_ConPista, bpy.types.Operator):
    """Quita las claves de lipsync de la pista (solo su tramo)"""
    bl_idname = "lipsync.quitar"; bl_label = "Quitar"; bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        for p in pistas_objetivo(context, self.indice, self.todas):
            d = SV.leer_de_blend(p.datos)
            if not d or not p.objeto: continue
            pr = parametros(p, context); pista = N.pista(d, **pr)
            if pista: SV.quitar(p.objeto, p.adaptador, pista[0][0], pista[-1][0] + 1, ajustes_de(p))
        return {'FINISHED'}

class LIPSYNC_OT_oir(bpy.types.Operator):
    """Pone el audio de la pista en el secuenciador, en su fotograma inicial, para oírlo al reproducir"""
    bl_idname = "lipsync.oir"; bl_label = "Oír"; bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        p = pista_activa(context)
        if not p or not p.audio: self.report({'ERROR'}, "La pista no tiene audio"); return {'CANCELLED'}
        sc = context.scene; se = sc.sequence_editor or sc.sequence_editor_create()
        nombre = f"LipSync {p.nombre}"
        viejo = se.strips.get(nombre)
        if viejo: se.strips.remove(viejo)
        canal = 1 + max([s.channel for s in se.strips_all] or [0])
        se.strips.new_sound(nombre, bpy.path.abspath(p.audio), canal, p.fotograma)
        return {'FINISHED'}

def _muestra(f, p):
    if not p.en_dos: return f
    quiere = 1 if p.paridad == "impar" else 0
    return f if f % 2 == quiere else f - 1

class LIPSYNC_OT_retoque(bpy.types.Operator):
    """Cambia la boca en el fotograma actual (el retoque sobrevive a un nuevo análisis del mismo audio)"""
    bl_idname = "lipsync.retoque"; bl_label = "Retocar boca"; bl_options = {'REGISTER', 'UNDO'}
    visema: EnumProperty(name="Visema", items=ITEMS_VISEMA)
    borrar: BoolProperty(name="Borrar retoque", default=False)

    def execute(self, context):
        p = pista_activa(context); d = SV.leer_de_blend(p.datos) if p else None
        if not d: self.report({'ERROR'}, "Analiza la pista primero"); return {'CANCELLED'}
        rel = str(_muestra(context.scene.frame_current, p) - p.fotograma)
        r = d.setdefault("retoques", {})
        if self.borrar: r.pop(rel, None)
        else: r[rel] = self.visema
        p.datos = SV.guardar_en_blend(d, nombre_datos(p))
        try: aplicar_pista(p, context)
        except Exception as e: self.report({'ERROR'}, str(e)); return {'CANCELLED'}
        return {'FINISHED'}

class LIPSYNC_OT_preparar_cara(bpy.types.Operator):
    """Prepara la cara del personaje (Mecabricks: limpia ojos/cejas/boca del decal y activa el catálogo; LDraw: actualiza a v2)"""
    bl_idname = "lipsync.preparar_cara"; bl_label = "Preparar cara"; bl_options = {'REGISTER', 'UNDO'}
    usar_cursor: BoolProperty(name="Boca en el cursor 3D", default=False,
                              description="Mecabricks: el centro de la boca es el punto de la cabeza más cercano al cursor 3D")
    rehacer: BoolProperty(name="Rehacer", default=False)
    desde_facial: BoolProperty(default=False)

    def execute(self, context):
        fc = context.scene.lipsync.facial
        p = pista_activa(context)
        if self.desde_facial:
            ob = objeto_facial(context); adapt = fc.adaptador; aj = {"modo_cara": fc.modo_cara}
        else:
            ob = p.objeto if p else objeto_facial(context)
            adapt = p.adaptador if p else fc.adaptador
            aj = ajustes_de(p) if p else {"modo_cara": fc.modo_cara}
        if ob is None: self.report({'ERROR'}, "Elige un personaje"); return {'CANCELLED'}
        aid = AD.detectar(ob) if adapt == "AUTO" else adapt
        if aid is None: self.report({'ERROR'}, f"{ob.name}: tipo de personaje desconocido"); return {'CANCELLED'}
        ad = AD.crear(aid, ob, aj)
        try:
            if aid == "mecabricks":
                uv = None
                if self.usar_cursor:
                    cb, slot = MB.material_original(ob); gn, tex, uvn = MB.buscar_decal(ad.preparado() or slot.material)
                    M = MB.Malla(cb, uvn.uv_map); loc = cb.matrix_world.inverted() @ context.scene.cursor.location
                    uv = M.uv_de_punto(cb, loc)
                    if uv is None: raise ValueError("el cursor 3D no está sobre la cara")
                inf = ad.preparar(centro_uv=uv, rehacer=self.rehacer or uv is not None)
            else:
                inf = ad.preparar()
        except Exception as e: self.report({'ERROR'}, str(e)); return {'CANCELLED'}
        self.report({'INFO'}, f"{ob.name}: {aid} {json.dumps(inf, ensure_ascii=False)[:160]}")
        return {'FINISHED'}

class LIPSYNC_OT_pista_nueva(bpy.types.Operator):
    """Añade una pista (un audio para un personaje)"""
    bl_idname = "lipsync.pista_nueva"; bl_label = "Nueva pista"; bl_options = {'REGISTER', 'UNDO'}
    audio: StringProperty(subtype='FILE_PATH', default="")

    def execute(self, context):
        ls = context.scene.lipsync; p = ls.pistas.add()
        p.nombre = f"Pista {len(ls.pistas)}"; p.fotograma = context.scene.frame_current
        if context.object: p.objeto = context.object
        if self.audio: p.audio = self.audio; p.nombre = os.path.splitext(os.path.basename(self.audio))[0]
        ls.activa = len(ls.pistas) - 1
        return {'FINISHED'}

class LIPSYNC_OT_pista_quitar(bpy.types.Operator):
    """Quita la pista de la lista"""
    bl_idname = "lipsync.pista_quitar"; bl_label = "Quitar pista"; bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        ls = context.scene.lipsync
        if 0 <= ls.activa < len(ls.pistas): ls.pistas.remove(ls.activa); ls.activa = max(0, ls.activa - 1)
        return {'FINISHED'}

class LIPSYNC_OT_emocion(bpy.types.Operator):
    """Añade (o quita) un cambio de expresión en el fotograma actual de la pista de audio"""
    bl_idname = "lipsync.emocion"; bl_label = "Cambio de expresión"; bl_options = {'REGISTER', 'UNDO'}
    quitar: BoolProperty(default=False)

    def execute(self, context):
        p = pista_activa(context)
        if not p: return {'CANCELLED'}
        if self.quitar:
            if 0 <= p.emocion_activa < len(p.emociones): p.emociones.remove(p.emocion_activa)
        else:
            e = p.emociones.add(); e.fotograma = context.scene.frame_current; e.emocion = p.emocion
            p.emocion_activa = len(p.emociones) - 1
        return {'FINISHED'}

# ------------------------------------------------------------------ operadores de catalogo facial y actuacion sin audio
class LIPSYNC_OT_poner_expresion(bpy.types.Operator):
    """Aplica al instante una expresión del catálogo (con sus rasgos personalizados) y opcionalmente inserta clave"""
    bl_idname = "lipsync.poner_expresion"; bl_label = "Poner expresión"; bl_options = {'REGISTER', 'UNDO'}
    expresion: StringProperty(default="")
    forzar_clave: BoolProperty(default=False)

    def execute(self, context):
        fc = context.scene.lipsync.facial
        ob = objeto_facial(context)
        if ob is None: self.report({'ERROR'}, "Selecciona un personaje"); return {'CANCELLED'}
        if self.expresion and self.expresion in CAT.EXPRESIONES:
            fc.expresion = self.expresion
        fot = context.scene.frame_current if (self.forzar_clave or fc.insertar_clave) else None
        try:
            inf = SV.poner_expresion(
                ob, expresion=fc.expresion, fotograma=fot, adaptador=fc.adaptador,
                overrides=fc.overrides_dict(), tocar_boca=fc.tocar_boca,
                ajustes={"modo_cara": fc.modo_cara},
            )
        except Exception as e:
            self.report({'ERROR'}, str(e)); return {'CANCELLED'}
        msg_k = f" (clave en f{fot})" if fot is not None else ""
        self.report({'INFO'}, f"{ob.name}: {fc.expresion} [{inf['adaptador']}]{msg_k}")
        return {'FINISHED'}

class LIPSYNC_OT_limpiar_rasgos(bpy.types.Operator):
    """Restablece los rasgos sueltos a los valores por defecto del preset elegido"""
    bl_idname = "lipsync.limpiar_rasgos"; bl_label = "Restablecer rasgos al preset"; bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        fc = context.scene.lipsync.facial
        fc.ceja_izq = "PRESET"; fc.ceja_der = "PRESET"
        fc.ojo_izq = "PRESET"; fc.ojo_der = "PRESET"
        fc.boca = "PRESET"; fc.extra = "PRESET"
        fc.usar_mirada = False; fc.mirada_x = 0.0; fc.mirada_y = 0.0
        fc.apertura = 0
        return {'FINISHED'}

class LIPSYNC_OT_tramo_facial(bpy.types.Operator):
    """Añade o quita un cambio de expresión en la línea de tiempo facial (sin audio)"""
    bl_idname = "lipsync.tramo_facial"; bl_label = "Cambio facial"; bl_options = {'REGISTER', 'UNDO'}
    quitar: BoolProperty(default=False)

    def execute(self, context):
        fc = context.scene.lipsync.facial
        if self.quitar:
            if 0 <= fc.tramo_activo < len(fc.tramos):
                fc.tramos.remove(fc.tramo_activo); fc.tramo_activo = max(0, fc.tramo_activo - 1)
        else:
            t = fc.tramos.add()
            t.fotograma = context.scene.frame_current
            t.expresion = fc.expresion
            t.extra = fc.extra
            t.usar_mirada = fc.usar_mirada
            t.mirada_x = fc.mirada_x; t.mirada_y = fc.mirada_y
            fc.tramo_activo = len(fc.tramos) - 1
        return {'FINISHED'}

class LIPSYNC_OT_aplicar_actuacion(bpy.types.Operator):
    """Hornea las claves de la línea de tiempo facial (expresiones + parpadeo automático + mirada viva) en [Inicio, Fin]"""
    bl_idname = "lipsync.aplicar_actuacion"; bl_label = "Aplicar actuación"; bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        fc = context.scene.lipsync.facial
        ob = objeto_facial(context)
        if ob is None: self.report({'ERROR'}, "Selecciona un personaje"); return {'CANCELLED'}
        if fc.f_fin < fc.f_inicio:
            self.report({'ERROR'}, "El fotograma final debe ser mayor o igual al inicial"); return {'CANCELLED'}
        tramos = []
        for t in fc.tramos:
            d = {"expresion": t.expresion}
            if t.extra != "PRESET": d["extra"] = t.extra
            if t.usar_mirada:
                d["mirada_x"] = t.mirada_x; d["mirada_y"] = t.mirada_y
            tramos.append((t.fotograma, d))
        try:
            inf = SV.aplicar_actuacion(
                ob, fc.f_inicio, fc.f_fin, tramos=tramos, defecto=fc.expresion, fps=fps(context),
                adaptador=fc.adaptador, en_dos=fc.en_dos, paridad=fc.paridad, parpadeo=fc.parpadeo,
                mirada_auto=fc.mirada_auto, tocar_boca=fc.tocar_boca, overrides=fc.overrides_dict(),
                ajustes={"modo_cara": fc.modo_cara},
            )
        except Exception as e:
            self.report({'ERROR'}, str(e)); return {'CANCELLED'}
        self.report({'INFO'}, f"{ob.name}: actuación {inf['adaptador']} f{fc.f_inicio}-{fc.f_fin} ({inf.get('claves', 0)} claves)")
        return {'FINISHED'}

class LIPSYNC_OT_quitar_actuacion(bpy.types.Operator):
    """Quita las claves de actuación facial del personaje en el tramo [Inicio, Fin]"""
    bl_idname = "lipsync.quitar_actuacion"; bl_label = "Quitar actuación"; bl_options = {'REGISTER', 'UNDO'}
    todo: BoolProperty(name="Toda la línea de tiempo", default=False)

    def execute(self, context):
        fc = context.scene.lipsync.facial
        ob = objeto_facial(context)
        if ob is None: return {'CANCELLED'}
        f0 = None if self.todo else fc.f_inicio
        f1 = None if self.todo else fc.f_fin
        SV.quitar_actuacion(ob, fc.adaptador, f0, f1, tocar_boca=fc.tocar_boca, ajustes={"modo_cara": fc.modo_cara})
        return {'FINISHED'}

class LIPSYNC_OT_crear_kontari(bpy.types.Operator):
    """Crea en la escena un personaje ilustrado de Cuentos Kontari con todas sus expresiones y visemas"""
    bl_idname = "lipsync.crear_kontari"; bl_label = "Crear personaje Kontari"; bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        fc = context.scene.lipsync.facial
        raw = fc.kontari_quien.strip()
        try:
            quien = json.loads(raw) if raw.startswith("{") else raw
            ob = SV.crear_personaje_kontari(quien, estilo=fc.kontari_estilo)
            fc.objeto = ob
            context.view_layer.objects.active = ob
        except Exception as e:
            self.report({'ERROR'}, f"Kontari: {e}"); return {'CANCELLED'}
        self.report({'INFO'}, f"Creado {ob.name} ({fc.kontari_estilo})")
        return {'FINISHED'}

class LIPSYNC_OT_descargar_modelo(bpy.types.Operator):
    """Descarga el modelo pequeño de Vosk en español (39 MB, Apache 2.0)"""
    bl_idname = "lipsync.descargar_modelo"; bl_label = "Descargar modelo de Vosk"

    def execute(self, context):
        try: r = SV.descargar_modelo(log=lambda m: self.report({'INFO'}, m))
        except Exception as e: self.report({'ERROR'}, str(e)); return {'CANCELLED'}
        self.report({'INFO'}, f"Modelo en {r}")
        return {'FINISHED'}

CLASES = (
    LIPSYNC_OT_analizar,
    LIPSYNC_OT_aplicar,
    LIPSYNC_OT_quitar,
    LIPSYNC_OT_oir,
    LIPSYNC_OT_retoque,
    LIPSYNC_OT_preparar_cara,
    LIPSYNC_OT_pista_nueva,
    LIPSYNC_OT_pista_quitar,
    LIPSYNC_OT_emocion,
    LIPSYNC_OT_poner_expresion,
    LIPSYNC_OT_limpiar_rasgos,
    LIPSYNC_OT_tramo_facial,
    LIPSYNC_OT_aplicar_actuacion,
    LIPSYNC_OT_quitar_actuacion,
    LIPSYNC_OT_crear_kontari,
    LIPSYNC_OT_descargar_modelo,
)

def register():
    for c in CLASES: bpy.utils.register_class(c)

def unregister():
    for c in reversed(CLASES): bpy.utils.unregister_class(c)
