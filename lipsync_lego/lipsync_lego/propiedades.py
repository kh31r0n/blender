# PROPIEDADES: pistas de lipsync con audio, actuacion facial independiente (sin audio) y preferencias de la extension.
import bpy
from bpy.props import (BoolProperty, CollectionProperty, EnumProperty, FloatProperty, IntProperty, PointerProperty,
                       StringProperty)
from . import adaptadores as AD
from .nucleo import catalogo as CAT

EMOCIONES = list(CAT.NOMBRES_EXPRESION)
ITEMS_EMOCION = [(k, f"{d['etiqueta']} ({k})" if d['etiqueta'].lower() != k else d['etiqueta'], "")
                 for k, d in CAT.EXPRESIONES.items()]
ITEMS_ADAPTADOR = [("AUTO", "Automático", "El primero que reconozca el objeto")] + \
                  [(a.id, a.etiqueta, "") for a in AD.ORDEN]
ITEMS_MODO_CARA = [
    ("completa", "Cara completa (ojos, cejas y boca)",
     "Mecabricks: borra ojos, cejas y boca impresos (conservando barba/cicatrices) para animar toda la expresión"),
    ("solo_boca", "Conservar ojos originales (solo boca)",
     "Mecabricks: mantiene los ojos y cejas impresos del decal y anima solo la boca"),
]

ITEMS_CEJA_IZQ = [("PRESET", "Del preset", "")] + [(c, c.replace("_", " ").capitalize(), "") for c in CAT.CEJAS]
ITEMS_CEJA_DER = [("PRESET", "Del preset", ""), ("IGUAL", "Simétrica a izquierda", "")] + \
                 [(c, c.replace("_", " ").capitalize(), "") for c in CAT.CEJAS]
ITEMS_OJO_IZQ = [("PRESET", "Del preset", "")] + [(o, o.replace("_", " ").capitalize(), "") for o in CAT.OJOS]
ITEMS_OJO_DER = [("PRESET", "Del preset", ""), ("IGUAL", "Simétrico a izquierdo", "")] + \
                [(o, o.replace("_", " ").capitalize(), "") for o in CAT.OJOS]
ITEMS_BOCA = [("PRESET", "Del preset", "")] + [(b, b.replace("_", " ").capitalize(), "") for b in CAT.BOCAS]
ITEMS_EXTRA = [("PRESET", "Del preset", "")] + [(e, e.replace("_", " ").capitalize(), "") for e in CAT.EXTRAS]

class LIPSYNC_PG_emocion(bpy.types.PropertyGroup):
    fotograma: IntProperty(name="Fotograma", default=1)
    emocion: EnumProperty(name="Expresión", items=ITEMS_EMOCION, default="neutral")

class LIPSYNC_PG_pista(bpy.types.PropertyGroup):
    nombre: StringProperty(name="Nombre", default="Pista")
    audio: StringProperty(name="Audio", subtype='FILE_PATH', description="Audio pregrabado de un personaje")
    objeto: PointerProperty(name="Personaje", type=bpy.types.Object,
                            description="Rig o cabeza de minifigura (LDraw/Mecabricks), personaje Kontari u objeto con bocas")
    adaptador: EnumProperty(name="Adaptador", items=ITEMS_ADAPTADOR, default="AUTO")
    modo_cara: EnumProperty(name="Modo Mecabricks", items=ITEMS_MODO_CARA, default="completa")
    fotograma: IntProperty(name="Fotograma inicial", default=1, description="Fotograma donde empieza el audio")
    texto: StringProperty(name="Texto", description="Lo que se dice (opcional): mejora la alineación")
    texto_bloque: PointerProperty(name="Bloque de texto", type=bpy.types.Text,
                                  description="Texto largo en un bloque de texto de Blender (tiene prioridad)")
    emocion: EnumProperty(name="Expresión base", items=ITEMS_EMOCION, default="neutral")
    emociones: CollectionProperty(type=LIPSYNC_PG_emocion)
    emocion_activa: IntProperty(default=0)
    datos: PointerProperty(name="Análisis", type=bpy.types.Text, description="lipsync.json guardado en el .blend")
    # actuacion integrada con el audio
    animar_cara: BoolProperty(name="Animar expresión completa", default=True,
                              description="Anima también cejas, ojos, parpadeo y detalles además de los visemas")
    parpadeo: BoolProperty(name="Parpadeo automático", default=True,
                           description="Inserta parpadeos naturales cada 2,6–4,4 s")
    mirada_auto: BoolProperty(name="Mirada viva", default=False,
                              description="Añade micro-sacadas naturales de mirada durante la pista")
    usar_volumen: BoolProperty(name="Abrir según volumen", default=True,
                               description="Modula la apertura de la boca según el volumen del audio (susurro → pequeña, grito → muy abierta)")
    intensidad: FloatProperty(name="Intensidad / grito", default=1.0, min=0.4, max=1.5, subtype='FACTOR',
                              description="Multiplicador de apertura de boca (1.0 normal, > 1.2 grito)")
    # ajustes
    en_dos: BoolProperty(name="En dos", default=True, description="Una muestra cada dos fotogramas (estilo stop motion)")
    paridad: EnumProperty(name="Paridad", items=[("impar", "Impares", ""), ("par", "Pares", "")], default="impar")
    anticipacion: IntProperty(name="Anticipación (ms)", default=40, min=-200, max=300,
                              description="La boca va por delante del sonido")
    minimo: IntProperty(name="Mínimo (fotogramas)", default=2, min=1, max=8)
    fuera: EnumProperty(name="Fuera del habla", items=[
        ("AUTO", "Según el tipo", "Minifigura LDraw: su boca de expresión; Mecabricks: bocas del catálogo"),
        ("original", "Cara/boca anterior", "Fuera de la pista se conserva el estado anterior"),
        ("visemas", "Bocas del atlas", "Siempre activo con reposo fuera del habla")], default="AUTO")
    suave: IntProperty(name="Transición (fotogramas)", default=0, min=0, max=4, description="Solo shape keys")
    mapa: StringProperty(name="Mapa", description='JSON {visema: nombre o valor}, p. ej. {"A": "boca_abierta"}')
    coleccion: PointerProperty(name="Colección", type=bpy.types.Collection, description="Objetos de recambio")
    prop_ruta: StringProperty(name="Ruta", default='["lipsync_visema"]', description="Adaptador Propiedad")
    retoque_visible: BoolProperty(default=False)
    avanzado_visible: BoolProperty(default=False)

    def texto_final(self):
        if self.texto_bloque: return self.texto_bloque.as_string().strip()
        return self.texto.strip()

class LIPSYNC_PG_tramo_facial(bpy.types.PropertyGroup):
    fotograma: IntProperty(name="Fotograma", default=1)
    expresion: EnumProperty(name="Expresión", items=ITEMS_EMOCION, default="neutral")
    extra: EnumProperty(name="Detalle", items=ITEMS_EXTRA, default="PRESET")
    usar_mirada: BoolProperty(name="Fijar mirada", default=False)
    mirada_x: FloatProperty(name="Mirada X", default=0.0, min=-1.0, max=1.0)
    mirada_y: FloatProperty(name="Mirada Y", default=0.0, min=-1.0, max=1.0)

class LIPSYNC_PG_facial(bpy.types.PropertyGroup):
    """Catalogo de expresiones y actuacion facial independiente (funciona con o sin audio)."""
    objeto: PointerProperty(name="Personaje", type=bpy.types.Object,
                            description="Personaje a expresar (vacío = objeto activo de la escena)")
    adaptador: EnumProperty(name="Adaptador", items=ITEMS_ADAPTADOR, default="AUTO")
    modo_cara: EnumProperty(name="Modo Mecabricks", items=ITEMS_MODO_CARA, default="completa")
    categoria: EnumProperty(name="Categoría", items=CAT.CATEGORIAS, default="TODAS")
    expresion: EnumProperty(name="Expresión", items=ITEMS_EMOCION, default="neutral")
    apertura: IntProperty(name="Apertura boca", default=0, min=0, max=2,
                          description="0 = cerrada, 1 = media, 2 = abierta (cuando no habla por lipsync)")
    insertar_clave: BoolProperty(name="Insertar clave al pulsar", default=False,
                                 description="Al elegir una expresión del catálogo, inserta clave CONSTANT en el fotograma actual")
    tocar_boca: BoolProperty(name="Controlar también la boca", default=True,
                             description="Desactívalo si la boca ya está animada por una pista de audio en ese tramo")
    # Rasgos sueltos (overrides)
    rasgos_visibles: BoolProperty(default=False)
    ceja_izq: EnumProperty(name="Ceja izq.", items=ITEMS_CEJA_IZQ, default="PRESET")
    ceja_der: EnumProperty(name="Ceja der.", items=ITEMS_CEJA_DER, default="PRESET")
    ojo_izq: EnumProperty(name="Ojo izq.", items=ITEMS_OJO_IZQ, default="PRESET")
    ojo_der: EnumProperty(name="Ojo der.", items=ITEMS_OJO_DER, default="PRESET")
    boca: EnumProperty(name="Boca", items=ITEMS_BOCA, default="PRESET")
    extra: EnumProperty(name="Detalle", items=ITEMS_EXTRA, default="PRESET")
    usar_mirada: BoolProperty(name="Mirada manual", default=False)
    mirada_x: FloatProperty(name="Mirada X", default=0.0, min=-1.0, max=1.0, subtype='FACTOR')
    mirada_y: FloatProperty(name="Mirada Y", default=0.0, min=-1.0, max=1.0, subtype='FACTOR')
    # Linea de tiempo facial
    pista_visible: BoolProperty(default=True)
    f_inicio: IntProperty(name="Inicio", default=1, min=0)
    f_fin: IntProperty(name="Fin", default=120, min=1)
    en_dos: BoolProperty(name="En dos", default=True)
    paridad: EnumProperty(name="Paridad", items=[("impar", "Impares", ""), ("par", "Pares", "")], default="impar")
    parpadeo: BoolProperty(name="Parpadeo automático", default=True)
    mirada_auto: BoolProperty(name="Mirada viva", default=False)
    tramos: CollectionProperty(type=LIPSYNC_PG_tramo_facial)
    tramo_activo: IntProperty(default=0)
    # Constructor rapido de personajes Kontari
    kontari_visible: BoolProperty(default=False)
    kontari_estilo: EnumProperty(name="Estilo", items=[
        ("anime", "Anime (3-6)", ""), ("papel", "Papel (3-6)", ""), ("acuarela", "Acuarela (3-6)", ""),
        ("cuaderno", "Cuaderno (3-6)", ""), ("tinta", "Tinta (7-10)", ""), ("gouache", "Gouache (7-10)", ""),
        ("hojas", "Amigos gigantes (hojas)", ""),
    ], default="hojas")
    kontari_quien: StringProperty(
        name="Personaje",
        default='{"genero":"nina","piel":"trigueña","peinado":"trenzas","ropa":"vestido"}',
        description='ID de secundario/animal (p. ej. abuela, oso, rana, perro) o JSON de protagonista',
    )

    def overrides_dict(self):
        ov = {"apertura": self.apertura}
        if self.ceja_izq != "PRESET": ov["ceja_izq"] = self.ceja_izq
        if self.ceja_der == "IGUAL":
            ov["ceja_der"] = self.ceja_izq if self.ceja_izq != "PRESET" else CAT.EXPRESIONES[self.expresion]["cejas"]
        elif self.ceja_der != "PRESET":
            ov["ceja_der"] = self.ceja_der
        if self.ojo_izq != "PRESET": ov["ojo_izq"] = self.ojo_izq
        if self.ojo_der == "IGUAL":
            ov["ojo_der"] = self.ojo_izq if self.ojo_izq != "PRESET" else CAT.EXPRESIONES[self.expresion]["ojos"]
        elif self.ojo_der != "PRESET":
            ov["ojo_der"] = self.ojo_der
        if self.boca != "PRESET": ov["boca"] = self.boca
        if self.extra != "PRESET": ov["extra"] = self.extra
        if self.usar_mirada:
            ov["mirada_x"] = self.mirada_x; ov["mirada_y"] = self.mirada_y
        return ov

class LIPSYNC_PG_escena(bpy.types.PropertyGroup):
    pistas: CollectionProperty(type=LIPSYNC_PG_pista)
    activa: IntProperty(default=0)
    facial: PointerProperty(type=LIPSYNC_PG_facial)

class LIPSYNC_AP_preferencias(bpy.types.AddonPreferences):
    bl_idname = __package__
    modelo: StringProperty(name="Modelo de Vosk", subtype='DIR_PATH',
                           description="Carpeta del modelo (vacío: el de la carpeta de datos de la extensión)")

    def draw(self, context):
        from . import servicio as SV
        import os
        col = self.layout.column()
        col.prop(self, "modelo")
        ruta = SV.ruta_modelo()
        col.label(text=("Modelo listo: " if os.path.isdir(ruta) else "Falta el modelo: ") + ruta,
                  icon='CHECKMARK' if os.path.isdir(ruta) else 'ERROR')
        fila = col.row(); fila.operator("lipsync.descargar_modelo", icon='IMPORT')
        if not bpy.app.online_access: col.label(text="Activa «Permitir acceso en línea» para descargarlo", icon='INFO')

CLASES = (
    LIPSYNC_PG_emocion,
    LIPSYNC_PG_pista,
    LIPSYNC_PG_tramo_facial,
    LIPSYNC_PG_facial,
    LIPSYNC_PG_escena,
    LIPSYNC_AP_preferencias,
)

def register():
    for c in CLASES: bpy.utils.register_class(c)
    bpy.types.Scene.lipsync = PointerProperty(type=LIPSYNC_PG_escena)

def unregister():
    del bpy.types.Scene.lipsync
    for c in reversed(CLASES): bpy.utils.unregister_class(c)
