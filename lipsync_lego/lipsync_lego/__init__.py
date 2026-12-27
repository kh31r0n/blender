# LIPSYNC LEGO: bocas sincronizadas con un audio pregrabado para personajes LEGO (minifiguras LDraw, cabezas de
# Mecabricks) y cualquier personaje con shape keys, imagenes, objetos de recambio o una propiedad.
# El nucleo (lipsync_lego.nucleo) no depende de bpy: se puede importar fuera de Blender.
try:
    import bpy  # noqa: F401
except ImportError:          # fuera de Blender: solo el nucleo
    bpy = None

_MODULOS = ("propiedades", "operadores", "ui", "cli")

def register():
    import importlib
    for n in _MODULOS:
        importlib.import_module(f".{n}", __package__).register()

def unregister():
    import importlib
    for n in reversed(_MODULOS):
        importlib.import_module(f".{n}", __package__).unregister()
