#!/bin/bash
# Construye a María y a la mujer de ejemplo, las mide y monta sus láminas.
#   SAL=/otra/carpeta  deja los .blend y las láminas aparte.   REUSAR=1  no vuelve a pintar la ropa (si no cambió su forma).
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
s=$(realpath -m "${SAL:-.}"); mkdir -p "$s"; t=$(mktemp -d); trap 'rm -rf "$t"' EXIT; mkdir -p "$t/m" "$t/e"
b=(blender -b --factory-startup -noaudio --python-exit-code 1); MAX=6; p=(); e=0
lanza() { local r=$1; shift; while [ "$(jobs -rp | wc -l)" -ge $MAX ]; do sleep .1; done; "$@" > "$t/$r.log" 2>&1 & p+=($!); }
espera() { local f=0 i; for i in "${p[@]}"; do wait "$i" || f=1; done; p=(); return $f; }
falla() { cat "$t"/$1*.log | grep -aE "Error|line [0-9]" || true; exit 1; }
[ -f construido/hoja_F.npz ] || python3 calcado_mujer.py
if [ -z "${REUSAR:-}" ]; then
  i=0; for x in "Túnica" "Manto" "Manga.L,Manga.R" "Faja,Cabo de la faja 1,Cabo de la faja 2,Nudo de la faja"; do i=$((i+1)); lanza p$i "${b[@]}" -P mujer.py -- --pintar "$x"; done
  espera || falla p
fi
lanza b1 "${b[@]}" -P mujer.py -- --ficha fichas/maria.json --blend "$s/Maria.blend" --reusar
lanza b2 "${b[@]}" -P mujer.py -- --ficha fichas/ejemplo_vecina.json --blend "$s/Ejemplo_vecina.blend" --reusar
espera || falla b
grep -ah "^MUJER" "$t"/b[12].log
for x in lam_m lam_s cabezas vistas caras poses_m poses_s andar_m andar_s; do lanza r_$x "${b[@]}" "$s/Maria.blend" -P hoja_mujer.py -- --carpeta "$t/m" --parte $x; done
for x in caras poses_m poses_s; do lanza r_e$x "${b[@]}" "$s/Ejemplo_vecina.blend" -P hoja_mujer.py -- --carpeta "$t/e" --parte $x; done
espera || falla r_
for x in Maria Ejemplo_vecina; do lanza c_${x}_p "${b[@]}" -P comprobar_mujer.py -- "$s/$x.blend" --parte poses; for m in 0 1; do lanza c_${x}_a$m "${b[@]}" -P comprobar_mujer.py -- "$s/$x.blend" --parte andar --mitad $m; done; done
espera || e=1
grep -ah "^COMPROBAR\|Error\|line [0-9]" "$t"/c_*.log | grep -v POLO || true
for x in comparacion hoja poses; do python3 -I hoja_mujer.py $x "$t/m" "$s/maria_$x.jpg"; done
python3 -I hoja_mujer.py reutilizacion "$t/m,$t/e" "$s/reutilizacion.jpg"
exit $e
