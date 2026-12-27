#!/bin/bash
# Construye todo: biblioteca, retratos en paralelo, muestrario y miniaturas. ./construir.sh [procesos]
# Escribe Materiales_pintados.blend, blender_assets.cats.txt y muestrario.jpg en esta carpeta, y los retratos en renders/retratos/.
set -e; A="$(dirname "$(readlink -f "$0")")"; cd "$A"; N="${1:-11}"; L="$A/Materiales_pintados.blend"; R="$A/renders/retratos"
[ -f texturas/medidas.json ] || { python3 -I preparar_texturas.py; python3 -I alturas.py; }
blender -b --factory-startup --python-exit-code 1 -P crear_materiales.py -- --salida "$L" | grep LISTO
./muestrario.sh "$L" "$R" "$A/muestrario.jpg" "$N" --res 320 --pincelada 0,1,def
blender -b --factory-startup --python-exit-code 1 "$L" -P miniaturas.py -- "$R" | grep MINIATURAS
