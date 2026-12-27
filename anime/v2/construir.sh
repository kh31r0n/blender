#!/bin/bash
# Construye el personaje, la hoja de modelo y la comparación con las referencias. La primera versión (y la escena del lago) está en v1/.
set -e; cd "$(dirname "$0")"; B="blender -b --factory-startup"; V=Jesus_anime_v2.blend; mkdir -p construido
corre() { "$@" 2>&1 | grep -E "Error|Traceback|line [0-9]|JESÚS|ROPA|CUERPO|MAL|RESULTADO" || true; }
corre $B --python-expr "import sys; sys.path.insert(0, '.'); import bpy, cuerpo, os; bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.preferences.filepaths.save_version = 0; cuerpo.construir(); bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath('construido/cuerpo_v2.blend'))"
corre blender -b construido/cuerpo_v2.blend --factory-startup -P ropa.py -- --salida construido/ropa.npz
corre $B -P jesus.py -- --blend $V
for p in vistas caras comparar; do corre blender -b $V --factory-startup -P hoja.py -- --carpeta construido/hoja_v2 --parte $p & done
corre blender -b $V --factory-startup -P comprobar.py & wait
python3 hoja.py construido/hoja_v2 jesus_v2_hoja.jpg jesus_v2_comparacion.jpg
