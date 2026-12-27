#!/bin/sh
# Comprueba la GPU y vacía la cola HD. La clave llega en KONTARI_RENDER_KEY y la dirección, en KONTARI_URL.
set -eu
"$BLENDER" -b --factory-startup --python-exit-code 3 -P comprobar.py
exec python3 trabajador.py --calidad "${CALIDAD:-hd}" --vaciar
