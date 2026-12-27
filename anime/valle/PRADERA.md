# Valle del olivo con pradera

Abre [Valle_del_olivo_pradera.blend](legacy/Valle_del_olivo_pradera.blend) en Blender 5.2 con EEVEE. El archivo arranca en la escena 11. Pulsa F12 para ver el acabado pintado.

| Escena | Encuadre |
|---|---|
| 01 a 03 | El olivo y la garganta |
| 04 a 06 | Llegada al lago, vista elevada y orilla |
| 07 a 10 | Meandros, delta, planta y ribera del río |
| 11 | Camino diagonal en la pradera |
| 12 | Ascenso entre las flores |
| 13 | Vista aérea del lago |

La colección 12 contiene la ladera y las plantas. La 13 agrupa las casas y la vegetación de la nueva orilla. Las cámaras comparten las colecciones del paisaje. La superficie del agua y los reflejos son estáticos.

El cursor de las tres escenas nuevas está en el camino de la ladera, cerca de X −146 e Y 220. La altura en metros la calcula la función `loma` de `pradera.py`. La función `camino` devuelve X a partir de Y a lo largo del sendero. Para seguir la subida en la toma 11 avanza hacia Y positivo. La curva de pasos de la garganta sigue llegando a la playa original.

Para regenerar la variante desde este directorio, `bash pradera.sh` lee el archivo anterior y vuelve a escribir la copia de la pradera y sus vistas previas. Guarda cualquier ajuste manual en otra copia antes de regenerar.
