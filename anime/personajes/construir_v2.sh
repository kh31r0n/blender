#!/bin/bash
# Genera Antagonista_v2.blend a partir de Antagonista.blend (sin tocar el original), comprueba geometría/poses/caminata
# y renderiza las láminas antagonista_v2_hoja.jpg, antagonista_v2_comparacion.jpg, antagonista_v2_poses.jpg y antes/ahora.
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1

BLENDER_BIN="${BLENDER:-$HOME/.local/opt/blender/blender}"
if [ ! -x "$BLENDER_BIN" ]; then BLENDER_BIN="blender"; fi
b=("$BLENDER_BIN" -b --factory-startup -noaudio --python-exit-code 1)

s=$(realpath "${SAL:-.}")
mkdir -p "$s"
v="$s/Antagonista_v2.blend"
t=$(mktemp -d)
trap 'rm -rf "$t"' EXIT
mkdir -p "$t/a" "$t/c" "$t/v1"

"${b[@]}" -P pintar_detalles_v2.py -- --base Antagonista.blend --blend "$v" | grep -aE "^ANTAGONISTA_V2|Error|line [0-9]"

p=()
for x in vistas poses andar caras hojas; do "${b[@]}" "$v" -P hoja_personaje.py -- --carpeta "$t/a" --parte "$x" > "$t/r$x.log" 2>&1 & p+=($!); done
"${b[@]}" Antagonista_calvo.blend -P hoja_personaje.py -- --carpeta "$t/c" --parte hojas > "$t/rc.log" 2>&1 & p+=($!)
"${b[@]}" -P comprobar_personaje.py -- Antagonista.blend "$v" > "$t/comp.log" 2>&1 & p+=($!)
e=0; for i in "${p[@]}"; do wait "$i" || e=1; done
grep -ah "^COMPROBAR\|Error\|line [0-9]" "$t/comp.log" "$t"/r*.log || true

for x in hoja poses; do python3 -I hoja_personaje.py "$x" "$t/a" "$s/antagonista_v2_$x.jpg"; done
python3 -I hoja_personaje.py comparacion "$t/a,$t/c" "$s/antagonista_v2_comparacion.jpg"
exit $e
