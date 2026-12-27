#!/bin/bash
set -e
cd "$(dirname "$0")"
blender -b --factory-startup --python-exit-code 1 -P crear.py
blender -b --factory-startup Escenarios.blend --python-exit-code 1 -P verificar.py -P previas.py
