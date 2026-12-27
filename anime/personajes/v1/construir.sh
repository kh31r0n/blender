#!/bin/bash
# Construye el antagonista (con pelo y calvo) y el personaje de ejemplo, los mide y monta sus láminas. SAL=/otra/carpeta deja una copia aparte.
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
s=$(realpath "${SAL:-.}"); t=$(mktemp -d); trap 'rm -rf "$t"' EXIT; mkdir -p "$t/a" "$t/m" "$t/c"
b=(blender -b --factory-startup -noaudio --python-exit-code 1)
[ -f construido/tono_F_pano.png ] || python3 -I tonos_lamina.py
espera() { local e=0 i; for i in "${p[@]}"; do wait "$i" || e=1; done; p=(); return $e; }
p=()
"${b[@]}" -P personaje.py -- --ficha fichas/antagonista.json --blend "$s/Antagonista.blend" > "$t/1.log" 2>&1 & p+=($!)
"${b[@]}" -P personaje.py -- --ficha fichas/ejemplo_marino.json --blend "$s/Ejemplo_marino.blend" > "$t/2.log" 2>&1 & p+=($!)
"${b[@]}" -P personaje.py -- --ficha fichas/antagonista_calvo.json --blend "$s/Antagonista_calvo.blend" > "$t/3.log" 2>&1 & p+=($!)
espera || { cat "$t"/[123].log | grep -aE "Error|line [0-9]"; exit 1; }
grep -ah "^PERSONAJE" "$t"/[123].log
for x in vistas poses andar caras hojas; do "${b[@]}" "$s/Antagonista.blend" -P hoja_personaje.py -- --carpeta "$t/a" --parte $x > "$t/r$x.log" 2>&1 & p+=($!); done
espera || { cat "$t"/r*.log | grep -aE "Error|line [0-9]"; exit 1; }
for x in poses caras; do "${b[@]}" "$s/Ejemplo_marino.blend" -P hoja_personaje.py -- --carpeta "$t/m" --parte $x > "$t/r$x.log" 2>&1 & p+=($!); done
"${b[@]}" "$s/Antagonista_calvo.blend" -P hoja_personaje.py -- --carpeta "$t/c" --parte hojas > "$t/rhojas.log" 2>&1 & p+=($!)
"${b[@]}" -P comprobar_personaje.py -- "$s/Antagonista.blend" "$s/Ejemplo_marino.blend" > "$t/c1.log" 2>&1 & p+=($!)
"${b[@]}" -P comprobar_personaje.py -- "$s/Antagonista_calvo.blend" > "$t/c2.log" 2>&1 & p+=($!)
e=0; espera || e=1
grep -ah "^COMPROBAR\|Error\|line [0-9]" "$t"/c[12].log || true
for x in hoja poses; do python3 -I hoja_personaje.py $x "$t/a" "$s/antagonista_$x.jpg"; done
python3 -I hoja_personaje.py comparacion "$t/a,$t/c" "$s/antagonista_comparacion.jpg"
python3 -I hoja_personaje.py reutilizacion "$t/a,$t/m" "$s/reutilizacion.jpg"
exit $e
