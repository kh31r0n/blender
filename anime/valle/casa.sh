set -e
cd "$(dirname "$0")"
blender -b --factory-startup legacy/Valle_del_olivo_playa.blend --python-exit-code 1 -P casa.py -P vistas_casa.py -- 17 18 19 20 21
