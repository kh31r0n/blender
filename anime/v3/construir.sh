#!/bin/bash
# Construye la v3 en segundo plano. Las versiones anteriores se conservan en v1/ y v2/.
set -euo pipefail
cd "$(dirname "$0")"
V=Jesus_anime_v3.blend
H=construido/hoja_v3
mkdir -p "$H"
corre() {
    blender -b --factory-startup -noaudio --python-exit-code 1 "$@" 2>&1 |
        awk '/Error|Traceback|line [0-9]|JESÚS|ROPA|CUERPO|MAL|mano del manto|cruces|sin picos|silueta de la cabeza|RESULTADO/ {print} /^MAL/ {fallo=1} END {exit fallo+0}'
}
corre --python-expr "import sys; sys.path.insert(0, '.'); import bpy, cuerpo, os; bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.preferences.filepaths.save_version = 0; cuerpo.construir(); bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath('construido/cuerpo_v3.blend'))"
corre construido/cuerpo_v3.blend -P ropa.py -- --salida construido/ropa_v3.npz
corre -P jesus.py -- --blend "$V"
procesos=()
for p in vistas caras comparar; do
    corre "$V" -P hoja.py -- --carpeta "$H" --parte "$p" &
    procesos+=("$!")
done
corre "$V" -P comprobar.py > "$H/comprobacion.log" &
prueba=$!
estado=0
for pid in "${procesos[@]}" "$prueba"; do wait "$pid" || estado=1; done
if (( estado == 0 )); then python3 hoja.py "$H" jesus_v3_hoja.jpg jesus_v3_comparacion.jpg; fi
cat "$H/comprobacion.log"
exit "$estado"
