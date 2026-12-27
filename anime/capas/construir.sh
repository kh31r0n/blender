#!/usr/bin/env bash
# Cabeza calva: ajusta la malla, separa las láminas del dibujo, pinta el busto y hace la comparación. Tarda menos de un minuto.
set -euo pipefail
cd "$(dirname "$0")/.."; export PYTHONDONTWRITEBYTECODE=1; b=(blender -b --factory-startup --python-exit-code 1 -P); t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
python3 -I capas/laminas.py & l=$!
"${b[@]}" capas/calva.py -- --salida construido/calva.npz | grep -a '^CALVA \(16\|guardada\)'
wait $l
"${b[@]}" capas/pintar.py -- --malla construido/calva.npz --blend Jesus_calvo.blend | grep -a '^PINTA guardado'
"${b[@]}" capas/hoja.py -- Jesus_calvo.blend "$t" >/dev/null
python3 -I capas/hoja.py "$t" jesus_calvo_comparacion.jpg
