set -e
cd "$(dirname "$0")"
blender -b --factory-startup legacy/Valle_del_olivo_rio.blend --python-exit-code 1 -P pradera.py -P vistas_pradera.py -- 11 12 13 5 4 8 9 7 10 6
