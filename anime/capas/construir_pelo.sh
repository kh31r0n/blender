#!/usr/bin/env bash
# Pelo, barba y cejas sobre la cabeza calva (que solo se lee). Tarda alrededor de un minuto. SAL=carpeta deja una copia aparte.
set -euo pipefail
cd "$(dirname "$0")/.."; export PYTHONDONTWRITEBYTECODE=1; b=(blender -b --factory-startup --python-exit-code 1 -P); t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
s=${SAL:-.}; mkdir -p "$s/construido"
python3 capas/laminas_pelo.py
"${b[@]}" capas/melena.py -- --salida "$s/construido/melena.npz" | grep -a '^MELENA \(13\|guardada\)'
"${b[@]}" capas/pelo.py -- --calva Jesus_calvo.blend --melena "$s/construido/melena.npz" --blend "$s/Jesus_cabeza_v2.blend" | grep -a '^PELO \(montado\|guardado\)'
p=(); for v in FA BC NDP; do "${b[@]}" capas/hoja_pelo.py -- "$s/Jesus_cabeza_v2.blend" "$t" $v >/dev/null & p+=($!); done; for i in "${p[@]}"; do wait "$i"; done
python3 -I capas/hoja_pelo.py "$t" "$s/jesus_cabeza_v2_comparacion.jpg"
