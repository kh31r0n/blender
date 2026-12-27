#!/usr/bin/env bash
# ./biblioteca.sh [salida]   ESTILOS="anime papel" para limitar el trabajo.
# El sello por lote evita saltar carpetas completas de la versión anterior: súbelo cuando cambien los dibujos o el movimiento.
set -euo pipefail
cd "$(dirname "$0")"
SAL=${1:-biblioteca}; TMP=$(mktemp -d); trap 'rm -rf "$TMP"' EXIT
lote() {
  local estilo=$1 tipo=$2 pose=$3 ruta="$SAL/$1/$2" tmp="$TMP/$1-$2-$3"
  case $tipo in
    fondos) if [[ -f "$ruta/$pose.webp" ]]; then return; fi ;;
    objetos) ;;
    *) ruta="$ruta/$pose" ;;
  esac
  local sello="$ruta/.movimientos-2"
  if [[ "$tipo" != fondos && -f "$sello" && $(find "$ruta" -name '*.webp' | wc -l) -ge $4 ]]; then return; fi
  blender -b --factory-startup --python-exit-code 1 -P biblioteca.py -- "$estilo" "$tipo" "$pose" "$tmp" 2>&1 | grep -E "HECHO|Error|Traceback"
  if [[ -n ${REC:-} ]]; then wait "$REC"; fi
  (
    if [[ -d "$tmp/grupo-000" ]]; then
      for grupo in "$tmp"/grupo-*; do python3 recortar.py "$grupo" "$SAL"; done
    else
      python3 recortar.py "$tmp" "$SAL"
    fi
    if [[ "$tipo" != fondos ]]; then touch "$sello"; fi
  ) & REC=$!
}
for e in ${ESTILOS:-anime papel acuarela cuaderno tinta gouache hojas}; do
  ultima=duerme; fondos="jardin bosque rio colina pueblo cuarto cocina panaderia"
  chicos=6; objetos=16
  case $e in
    cuaderno) fondos="$(for f in $fondos; do echo $f-izquierda $f-derecha; done) $(for f in jardin bosque rio colina pueblo; do echo $f-arriba; done)" ;;
    tinta|gouache) objetos=18; ultima="enojo calma"; fondos="$(for f in $fondos; do echo $f-izquierda $f-derecha; done) $(for f in jardin bosque rio colina pueblo; do echo $f-arriba; done)" ;;
    hojas) objetos=10; ultima="duerme monta hoja monta_hoja"; chicos=3; fondos="$(for f in selva estanque claro trigal copa noche; do echo $f-izquierda $f-derecha $f-arriba; done)" ;;
  esac
  lote "$e" objetos todos "$objetos"
  if [[ $e == hojas ]]; then
    for p in camina feliz quieto triste sonido duerme curioso; do lote "$e" amigos "$p" 5; done
  fi
  for f in $fondos; do lote "$e" fondos "$f" 1; done
  for p in camina feliz habla ofrece piensa quieto triste $ultima; do
    lote "$e" secundarios "$p" "$chicos"
    lote "$e" protagonistas "$p" 160
  done
done
if [[ -n ${REC:-} ]]; then wait "$REC"; fi
echo "TOTAL $(find "$SAL" -name '*.webp' | wc -l) bucles"
