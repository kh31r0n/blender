#!/bin/bash
# Jesús completo (v5) con todas las láminas pintadas de la v7 (ropa en 4 vistas, manos y pies, cuerda y sandalias):
# genera Jesus_anime_v7.blend, jesus_v7_hoja.jpg, jesus_v7_comparacion.jpg, jesus_v7_pintado.jpg y jesus_v7_giro.jpg,
# y ejecuta las 5 partes de comprobar_union.py más medir_pintado.py. SAL=/otra/carpeta deja una copia aparte.
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONDONTWRITEBYTECODE=1
sha256sum --check --quiet capas/aprobados.sha256

BLENDER_BIN="${BLENDER:-$HOME/.local/opt/blender/blender}"
if [ ! -x "$BLENDER_BIN" ]; then BLENDER_BIN="blender"; fi
b=("$BLENDER_BIN" -b --factory-startup -noaudio --python-exit-code 1)

LAM_DIR="construido/laminas_v7"
CAMPOS_DIR="construido/aux_pintado_v7/campos"
mkdir -p "$LAM_DIR"

# Si falta alguna de las 24 láminas (o se pasa --regenerar), generarlas todas de forma reproducible:
n_lam=$(find "$LAM_DIR" -maxdepth 1 -name '*.png' | wc -l)
if [ "${1:-}" = "--regenerar" ] || [ "$n_lam" -lt 24 ]; then
    if [ ! -f "$CAMPOS_DIR/suela_derecha.png" ] || [ "${1:-}" = "--regenerar" ]; then
        "${b[@]}" Jesus_anime_v5.blend -P capas/campos_v7.py -- --salida "$CAMPOS_DIR" | grep -aE "^CAMPOS"
    fi
    python3 capas/mejorar_ropa_frente.py --carpeta "$LAM_DIR" --blend Jesus_anime_v5.blend
    python3 capas/pintar_piel_v7.py --carpeta "$LAM_DIR" --campos "$CAMPOS_DIR" --blend Jesus_anime_v5.blend
    python3 capas/pintar_lados_v7.py --carpeta "$LAM_DIR" --campos "$CAMPOS_DIR" --blend Jesus_anime_v5.blend
    python3 capas/pintar_accesorios_v7.py --carpeta "$LAM_DIR" --campos "$CAMPOS_DIR" --blend Jesus_anime_v5.blend
fi

s=$(realpath "${SAL:-.}")
mkdir -p "$s"
v="$s/Jesus_anime_v7.blend"
t=$(mktemp -d)
trap 'rm -rf "$t"' EXIT

"${b[@]}" -P capas/pintar_v7.py -- --blend "$v" --laminas "$LAM_DIR" | grep -aE "^PINTA|^LAMINAS"

# Renders de hoja.py y comprobaciones geométricas/expresiones en paralelo:
p=()
for x in vistas caras comparar; do "${b[@]}" "$v" -P hoja.py -- --carpeta "$t" --parte "$x" >/dev/null & p+=($!); done
for x in cabeza cuerpo poses1 poses2 expresiones; do "${b[@]}" -P capas/comprobar_union.py -- "$v" "$x" > "$t/$x.log" 2>&1 & p+=($!); done
e=0
for i in "${p[@]}"; do wait "$i" || e=1; done

# Medidas del pintado (render vs dibujo y tiempo frente a la v5):
"${b[@]}" -P medidas/medir_pintado.py -- "$v" --comparar-tiempo Jesus_anime_v5.blend > "$t/pintado.log" 2>&1 || e=1

cat "$t"/*.log | grep -aE "^(BIEN|MAL|RESULTADO|TIEMPO)|Error|line [0-9]" || true
python3 -I hoja.py "$t" "$s/jesus_v7_hoja.jpg" "$s/jesus_v7_comparacion.jpg"
BLENDER="$BLENDER_BIN" python3 capas/hojas_v7.py --blend "$v" --pintado "$s/jesus_v7_pintado.jpg" --giro "$s/jesus_v7_giro.jpg"

grep -aqE "^MAL" "$t"/*.log && e=1
sha256sum --check --quiet capas/aprobados.sha256
exit $e
