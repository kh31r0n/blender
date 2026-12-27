#!/bin/bash
# Jesús completo (v5) con las sombras y los brillos pintados de la ropa: Jesus_anime_v6.blend y sus dos láminas. SAL=/otra/carpeta deja una copia aparte. No toca ninguna versión anterior.
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONDONTWRITEBYTECODE=1
sha256sum --check --quiet capas/aprobados.sha256
s=$(realpath "${SAL:-.}"); v="$s/Jesus_anime_v6.blend"; t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
b=(blender -b --factory-startup -noaudio --python-exit-code 1)
"${b[@]}" -P capas/pintar_ropa.py -- --blend "$v" | grep -aE "^PINTA|^LAMINAS"
p=()
for x in vistas caras comparar; do "${b[@]}" "$v" -P hoja.py -- --carpeta "$t" --parte $x >/dev/null & p+=($!); done
for x in cabeza cuerpo poses1 poses2 expresiones; do "${b[@]}" -P capas/comprobar_union.py -- "$v" $x > "$t/$x.log" 2>&1 & p+=($!); done
e=0; for i in "${p[@]}"; do wait "$i" || e=1; done
cat "$t"/*.log | grep -aE "^(BIEN|MAL|RESULTADO)|Error|line [0-9]" || true
python3 -I hoja.py "$t" "$s/jesus_v6_hoja.jpg" "$s/jesus_v6_comparacion.jpg"
grep -aqE "^MAL" "$t"/*.log && e=1
exit $e
