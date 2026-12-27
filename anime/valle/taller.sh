set -e
cd "$(dirname "$0")"
blender -b --factory-startup legacy/Valle_del_olivo_casa.blend --python-exit-code 1 -P carpinteria.py -P vistas_taller.py -- 22 23 24 25 26 27 28
