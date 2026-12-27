#!/usr/bin/env bash
# Regenera cuentos.json (3 a 6 años), mayores.json (7 a 10) y gigantes.json («Amigos gigantes») y los copia, con los personajes en CSS, a la web de Kontari.
# También copia sitio_gigantes.py, que coloca a los personajes, al servicio.
# Ejecutar tras tocar rostro.py, pueblo.py, definicion.py, cuentos_movimientos.py, mayores*.py, gigantes*.py, sitio_gigantes.py, zonas.json o web/*. Las zonas van también en vida/cuentos_mayores.py (una prueba lo comprueba).
set -eu
cd "$(dirname "$0")"; W=${KONTARI_WEB:-$HOME/vervux-campus-kontari/web/vida/cuentos}
cp cuentos_movimientos.py cuentos_cuaderno.py cuentos_laminas.py "$W/../../../scripts/"
python3 pueblo.py && python3 mayores.py && python3 gigantes.py && cp sitio_gigantes.py "$W/../../../services/agents/src/agents/vida/cuentos_sitio.py" && cp cuentos.json mayores.json gigantes.json web/personajes.js web/movimientos.js web/personajes.css "$W/" && echo "Copiado a $W. Sube el número de ?v= en cuentos.js y en los dos index.html."
