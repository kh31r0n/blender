#!/bin/bash
# Construye al pescador, al pastor y al campesino, los mide y monta sus láminas.
#   ./construir.sh            los tres, sus comprobaciones y sus láminas
#   ./construir.sh caidas     antes, vuelve a simular la tela de la falda y las mangas (solo si cambia la túnica, el cuerpo o las poses)
# SAL=/otra/carpeta deja una copia aparte.
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
s=$(realpath "${SAL:-.}"); t=$(mktemp -d); trap 'rm -rf "$t"' EXIT; mkdir -p "$t/pescador" "$t/pastor" "$t/campesino" "$s"
b=(blender -b --factory-startup -noaudio --python-exit-code 1); p=()
espera() { local e=0 i; for i in "${p[@]}"; do wait "$i" || e=1; done; p=(); return $e; }
falla() { cat "$t"/*.log | grep -aE "Error|line [0-9]"; exit 1; }
personaje() { "${b[@]}" -P aldeano.py -- --ficha "fichas/$1.json" --blend "$s/${1^}.blend" > "$t/$1.log" 2>&1; }
lamina() { "${b[@]}" "$s/${1^}.blend" -P hoja_aldeano.py -- --carpeta "$t/$1" --parte "$2" > "$t/r_$1_$2.log" 2>&1; }
[ -f construido/hoja_F.npz ] || python3 -I calcado.py F P D

if [ "${1:-}" = caidas ]; then
  personaje pescador || falla
  caida() { "${b[@]}" "$s/Pescador.blend" -P caidas.py -- "$1" > "$t/c_${1// /_}.log" 2>&1; }
  (caida "Sentado" && caida "Agachado") & p+=($!); (caida "De rodillas" && caida "Manga alzada.L") & p+=($!); (caida "Rodilla en tierra" && caida "Manga alzada.R") & p+=($!)
  espera || falla
fi

for x in pescador pastor campesino; do personaje $x & p+=($!); done
espera || falla
grep -ah "^ALDEANO.*objetos" "$t"/{pescador,pastor,campesino}.log
e=0   # tres procesos a la vez como mucho
(lamina pescador vistas && lamina pescador caras && lamina pescador faenas && lamina pescador poses1 && lamina pescador poses2 && lamina pescador andar) & p+=($!)
(lamina pastor vistas && lamina pastor caras && lamina pastor cabeza && lamina campesino vistas && lamina campesino caras && lamina campesino cabeza) & p+=($!)
"${b[@]}" -P comprobar_aldeano.py -- "$s/Pescador.blend" "$s/Pastor.blend" "$s/Campesino.blend" > "$t/medidas.txt" 2>&1 & c=$!
espera || falla
wait $c || e=1
grep -ah "^COMPROBAR\|Error\|line [0-9]" "$t/medidas.txt" || true
m() { python3 -I hoja_aldeano.py "$1" "$2" "$s/$3"; }
m comparacion "$t/pescador" pescador_comparacion.jpg; m poses "$t/pescador" pescador_poses.jpg; m faenas "$t/pescador" pescador_faenas.jpg; m cabezas "$t/pastor,$t/campesino" cabezas_comparacion.jpg; m reutilizacion "$t/pescador,$t/pastor,$t/campesino" reutilizacion.jpg
for x in pescador pastor campesino; do m hoja "$t/$x" ${x}_hoja.jpg; done
exit $e
