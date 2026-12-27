#!/bin/bash
# Retratos en paralelo y hoja: ./muestrario.sh LIB.blend DIR HOJA.jpg [procesos] [opciones de retratos.py…]
A="$(dirname "$(readlink -f "$0")")"; L="$1"; D="$2"; H="$3"; N="${4:-10}"; shift 4 2>/dev/null
mkdir -p "$D"; fallo=0; pids=()
for i in $(seq 1 "$N"); do blender -b --factory-startup --python-exit-code 1 -P "$A/retratos.py" -- --lib "$L" --dir "$D" --parte "$i/$N" "$@" >"$D/log_$i.txt" 2>&1 & pids+=($!); done
for p in "${pids[@]}"; do wait "$p" || fallo=1; done
grep -hiE "error|traceback" "$D"/log_*.txt | sort | uniq -c
python3 -I "$A/hoja.py" "$D" "$H" 5 200; exit $fallo
