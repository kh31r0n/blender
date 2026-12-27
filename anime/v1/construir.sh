#!/bin/bash
# Primera versión de Jesús (2026-12-26): personaje, escena del lago, hoja y comparación. Escribe en la carpeta de arriba o en la que diga SAL. Con «tela», repite antes la simulación de la ropa.
set -e; cd "$(dirname "$0")"; B="blender -b --factory-startup"; REF="../referencia/jesus_lago.png"; C=../construido; SAL="${SAL:-..}"; mkdir -p "$C" "$SAL"
corre() { "$@" 2>&1 | grep -iE "error|traceback|line [0-9]|JESÚS|TELA|CUERPO" || true; }
if [ "$1" = tela ] || [ ! -f $C/tela_Agachado.npz ] || [ ! -f $C/tela_De_pie.npz ]; then
  corre $B --python-expr "import sys; sys.path.insert(0, '.'); import bpy, cuerpo, os; bpy.ops.wm.read_factory_settings(use_empty=True); cuerpo.construir(); bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath('$C/cuerpo.blend'))"
  for p in "Agachado" "De pie"; do corre blender -b $C/cuerpo.blend --factory-startup -P ropa.py -- --pose "$p" --salida "$C/tela_${p// /_}.npz" & done; wait
fi
corre $B -P jesus.py -- --blend "$SAL/Jesus_anime.blend"
corre blender -b "$SAL/Jesus_anime.blend" --factory-startup -P escena_lago.py -- --salida "$SAL/jesus_lago.png" --blend "$SAL/Jesus_lago.blend" &
corre blender -b "$SAL/Jesus_anime.blend" --factory-startup -P hoja.py -- --carpeta "$SAL/hoja_v1" &
(blender -b "$SAL/Jesus_anime.blend" --factory-startup -P comprobar.py 2>&1 | grep -E "MAL|RESULTADO|Error" || true) & wait
python3 hoja.py "$SAL/hoja_v1" "$SAL/jesus_hoja.jpg"
convert "$REF" -resize 1410x2328! "$SAL/jesus_lago.png" +append -resize 50% -quality 92 "$SAL/jesus_comparacion.jpg"
