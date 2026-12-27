# Jerusalén y el olivar oriental

Abre [Jerusalen_olivar.blend](Jerusalen_olivar.blend) en Blender 5.2 con EEVEE. La escena inicial es la 22. Pulsa F12 para ver la pintura, la luz y la bruma.

Las escenas 01 a 21 conservan el decorado original. Las ocho nuevas comparten el templo y el santuario con las primeras. Usan una variante de las afueras para dejar sitio al barranco y los bancales. Los cambios en la colección **20 Olivar oriental** se ven en las escenas 22 a 29. El cursor está en el sendero central, cerca de X −72, Y −348. Una unidad equivale a un metro. El trazado es una interpretación artística de las referencias.

| Escena | Cámara |
|---|---|
| 22 | [El olivar frente a Jerusalén](planos/olivar_HD_22.png) |
| 23 | [Entrada de piedra](planos/olivar_HD_23.png) |
| 24 | [Camino entre olivos](planos/olivar_HD_24.png) |
| 25 | [Barranco y muralla](planos/olivar_HD_25.png) |
| 26 | [Planta ortográfica](planos/olivar_HD_26.png) |
| 27 | [Alzado de los bancales](planos/olivar_HD_27.png) |
| 28 | [Vista aérea](planos/olivar_HD_28.png) |
| 29 | [Sección lateral](planos/olivar_HD_29.png) |

La sección 29 usa el recorte de la cámara y una cara de corte ilustrada con estratos. Esa cara solo aparece en esta escena. El resto del modelo queda entero.

Para regenerar el archivo y las pruebas usa `bash olivar.sh`. Para comparar las escenas y generar las ocho vistas a 1920 × 1080 usa `blender -b --factory-startup Jerusalen_interiores_v2.blend --python-exit-code 1 -P verificar_olivar.py`. Los scripts sobrescriben sus salidas. Guarda las modificaciones manuales en una copia antes de reconstruir.
