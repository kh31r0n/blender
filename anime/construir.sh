#!/bin/bash
# Sin argumentos construye la v4. Con «v3» usa la copia de v3/ y las referencias compartidas.
set -euo pipefail
cd "$(dirname "$0")"
if [[ ${1:-} == v3 ]]; then
    # Los scripts guardados esperan la disposición original de anime/ y ../materiales.
    # Aislar sus importaciones de la v4 y copiar el personaje solo si pasa las pruebas.
    exec python3 - <<'PY'
from pathlib import Path
import os, shutil, subprocess, tempfile

base = Path.cwd()
salida = Path(os.environ.get("SAL") or base).resolve()
(salida / "construido").mkdir(parents=True, exist_ok=True)
with tempfile.TemporaryDirectory(prefix="anime-v3-") as carpeta:
    trabajo = Path(carpeta) / "anime"
    shutil.copytree(base / "v3", trabajo, ignore=shutil.ignore_patterns("__pycache__"))
    (trabajo.parent / "materiales").symlink_to(base.parent / "materiales")
    for nombre in ("descargas", "referencia"):
        (trabajo / nombre).symlink_to(base / nombre)
    (trabajo / "construido").symlink_to(salida / "construido")
    subprocess.run(["./construir.sh"], cwd=trabajo, check=True)
    for nombre in ("Jesus_anime_v3.blend", "jesus_v3_comparacion.jpg", "jesus_v3_hoja.jpg"):
        shutil.copy2(trabajo / nombre, salida / nombre)
PY
fi
V=Jesus_anime_v4.blend
H=construido/hoja_v4
mkdir -p "$H"
corre() {
    blender -b --factory-startup -noaudio --python-exit-code 1 "$@" 2>&1 |
        awk '/Error|Traceback|line [0-9]|JESÚS|ROPA|CUERPO|LAMINAS|PINTADO|MAL|mano del manto|cruces|sin picos|silueta de la cabeza|RESULTADO/ {print} /^MAL/ {fallo=1} END {exit fallo+0}'
}
corre --python-expr "import sys; sys.path.insert(0, '.'); import bpy, cuerpo, os; bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.preferences.filepaths.save_version = 0; cuerpo.construir(); bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath('construido/cuerpo_v4.blend'))"
corre construido/cuerpo_v4.blend -P ropa.py -- --salida construido/ropa_v4.npz
corre -P jesus.py -- --blend "$V"
procesos=()
for p in vistas caras comparar; do
    corre "$V" -P hoja.py -- --carpeta "$H" --parte "$p" &
    procesos+=("$!")
done
corre "$V" -P comprobar.py > "$H/comprobacion.log" &
prueba=$!
estado=0
for pid in "${procesos[@]}" "$prueba"; do wait "$pid" || estado=1; done
if (( estado == 0 )); then python3 hoja.py "$H" jesus_v4_hoja.jpg jesus_v4_comparacion.jpg; fi
cat "$H/comprobacion.log"
exit "$estado"
