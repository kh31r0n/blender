set -e
cd "$(dirname "$0")"
blender -b --factory-startup Jerusalen_interiores_v2.blend --python-exit-code 1 -P olivar_oriental.py -P vistas_olivar.py
