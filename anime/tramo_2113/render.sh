#!/bin/sh
cd "$(dirname "$0")" && blender -b --factory-startup Escenarios.blend -P mejorar.py -- "${1:---muestra}" > "${TMPDIR:-/tmp}/mejorar_2113.log" 2>&1
grep -A8 -i traceback "${TMPDIR:-/tmp}/mejorar_2113.log"; python3 comparar.py
