#!/bin/bash
# Une la cabeza aprobada con el cuerpo y la ropa de la v3: Jesus_anime_v5.blend y sus dos láminas. SAL=/otra/carpeta deja una copia aparte.
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONDONTWRITEBYTECODE=1
s=$(realpath "${SAL:-.}"); v="$s/Jesus_anime_v5.blend"; t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
b=(blender -b --factory-startup -noaudio --python-exit-code 1)
"${b[@]}" -P capas/unir.py -- --blend "$v" | grep -a "^UNE"
p=()
for x in vistas caras comparar; do "${b[@]}" "$v" -P hoja.py -- --carpeta "$t" --parte $x >/dev/null & p+=($!); done
for x in cabeza cuerpo poses1 poses2 expresiones; do "${b[@]}" -P capas/comprobar_union.py -- "$v" $x > "$t/$x.log" 2>&1 & p+=($!); done
e=0; for i in "${p[@]}"; do wait "$i" || e=1; done
cat "$t"/*.log | grep -aE "^(BIEN|MAL|RESULTADO)|Error|line [0-9]" || true
python3 -I hoja.py "$t" "$s/jesus_v5_hoja.jpg" "$s/jesus_v5_comparacion.jpg"
grep -aqE "^MAL" "$t"/*.log && e=1
exit $e
