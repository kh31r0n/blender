# Proyecto anime · Estado al 26 de diciembre de 2026

Para continuar el trabajo, elige el archivo según la toma. [Catálogo de las 57 vistas del valle y Jerusalén](CAMARAS.md) · [Personajes y materiales](README.md) · [Guía del montaje](tramo_2113/README.md)

| Trabajo | Archivo de Blender | Al abrirlo |
|---|---|---|
| Reconstrucción de 21:13 a 23:34 | [Escenarios_v2.blend](tramo_2113/Escenarios_v2.blend) | Una escena con 37 cámaras y 79 intervalos |
| Valle, lago, casa y taller | [Valle_del_olivo_carpinteria.blend](valle/legacy/Valle_del_olivo_carpinteria.blend) | Escena 22 de 28, banco de trabajo |
| Jerusalén, templo y olivar oriental | [Jerusalen_olivar.blend](templo/interiores/Jerusalen_olivar.blend) | Escena 22 de 29, vista hacia la ciudad |
| Higuera del tramo 04:01–04:05 | [Valle_con_higuera.blend](valle/legacy/Valle_con_higuera.blend) | Variante del valle inicial con las escenas 01–04, 06 y 07 |

Usa Blender 5.2.2 con EEVEE. Selecciona una escena en la barra superior y pulsa **F12** para ver el acabado pintado. Los decorados se prepararon a 1920 × 1080, 24 fps y un metro por unidad. La numeración pertenece a cada archivo. Para identificar una toma, anota el archivo y el número de escena.

> **Valle:** la única versión vigente es [Valle_del_olivo.blend](valle/Valle_del_olivo.blend); las versiones por etapas están en [valle/legacy/](valle/legacy/LEEME.md).

## Video y desglose temporal

El [video de referencia](https://youtu.be/j0Un-8IeHfM) está [guardado completo](descargas/Jesus_anime_j0Un-8IeHfM.mp4). Dura aproximadamente 3 h 10 min 57 s. Tanto el archivo completo como el [recorte de 141 segundos](tramo_2113/referencia.mp4) contienen imagen H.264 a 1280 × 720 y 24 fps, **sin pista de audio**.

El desglose cubre únicamente **21:13–23:34**. El primer fotograma de Blender corresponde a 21:13:00 y el 3384 a 23:33:23. El último par de dígitos indica fotogramas. El [índice por fotograma](tramo_2113/fotogramas.csv) permite buscar el tiempo original, el decorado y la cámara. La [lista de planos](tramo_2113/planos.csv) usa extremos inclusivos.

1. Abre el montaje v2 y busca el fotograma en la línea de tiempo. Los marcadores cambian la cámara automáticamente.
2. Usa la columna de origen X del CSV al trasladar personajes entre decorados. Los seis fondos son desierto diurno, nocturno y al ocaso, terraza de Jerusalén, cumbre y carro. Hay una pausa en negro de diez fotogramas.
3. Antes de animar una cámara compartida, duplícala y asigna la copia al marcador de esa toma. Revisa los barridos y las disoluciones, especialmente alrededor de los fotogramas 2886 y 3318.

Se conserva el [montaje inicial](tramo_2113/Escenarios.blend). La [comparativa](tramo_2113/Antes_y_ahora.jpg) y las [37 cámaras pintadas](tramo_2113/Camaras_v2.jpg) muestran el cambio de acabado. La terraza de este montaje tiene su propia escala de encuadre y posición. Consulta el archivo de Jerusalén para trabajar en el recinto completo.

## Valle del olivo

Cada fila añade escenas a la versión anterior. Los archivos previos permiten volver a una etapa concreta. La [guía del valle](valle/README.md) explica el modelo inicial y las variantes con personajes.

| Escenas | Versión | Qué incorpora |
|---|---|---|
| 01–04 | [Base](valle/legacy/Valle_del_olivo_inicial.blend) | Sendero, olivos, paso por la garganta y vista del valle |
| 05–10 | [Río y lago](valle/legacy/Valle_del_olivo_rio.blend) | Cuatro brazos en el delta, juncales, grava y dos aldeas con 30 casas. [Vistas iniciales](valle/Vistas_del_rio.jpg) |
| 11–13 | [Pradera](valle/legacy/Valle_del_olivo_pradera.blend) | Lago ampliado hasta unos 209 m de ancho, sendero, amapolas, margaritas y colinas verdes. [Guía](valle/PRADERA.md) |
| 14–16 | [Playa](valle/legacy/Valle_del_olivo_playa.blend) | Cantos oscuros y esparto dorado en la orilla sureste, lejos de la desembocadura. [Vista elevada](valle/planos/playa_HD_15.png) |
| 17–21 | [Casa](valle/legacy/Valle_del_olivo_casa.blend) | Patio enlosado, porche, olivos, viñas y camino. [Guía y coordenadas](valle/CASA.md) |
| 22–28 | [Carpintería](valle/legacy/Valle_del_olivo_carpinteria.blend) | Taller, vivienda de puerta azul, patio y pozo. [Guía](valle/CARPINTERIA.md) · [Galería](valle/Carpinteria.jpg) |

En el valle ampliado, 06 y 07 muestran el agua y los meandros. En la [variante de la higuera](valle/README.md#la-higuera) muestran [la copa](valle/planos/higuera_06.png) y [el árbol entero](valle/planos/higuera_07.png). La higuera se conserva en su archivo independiente y tiene un ciclo de brisa de cinco segundos.

## Jerusalén

La [guía del templo](templo/README.md) explica la versión pintada. El [PDF de cámaras](templo/Guia_del_templo.pdf) cubre las primeras 21 tomas. Para controlar el velo, situar personajes o identificar el nivel del suelo consulta la [guía de interiores](templo/interiores/README.md).

- **01–05** recorren la ciudad, la puerta oriental, el santuario, la explanada y el pórtico.
- **06–21** abarcan el santuario, las dependencias y el pórtico de Salomón. Se conserva la [base pintada v2](templo/interiores/Jerusalen_interiores_v2.blend).
- **22–29** añaden el [olivar oriental](templo/interiores/OLIVAR.md), con cinco bancales, entrada de piedra, gradas, barranco y muralla. Comparten el templo con las tomas anteriores y usan una variante del terreno exterior. La sección ilustrada solo aparece en la escena 29. [Galería del olivar](templo/interiores/Olivar.jpg)

## Personajes y trabajo pendiente

[Jesús v7](Jesus_anime_v7.blend) conserva la geometría de la v5 y añade pintura en ropa, manos, pies, cuerda y sandalias. [Comparación](jesus_v7_pintado.jpg) · [Giro](jesus_v7_giro.jpg) · [Personajes de traje](personajes/README.md)

El montaje temporal contiene fondos y encuadres aproximados. Queda incorporar la actuación y ajustar movimientos de cámara, transiciones, efectos y objetos de acción. El agua del valle y sus reflejos son estáticos. Las viviendas de la finca y del taller están preparadas para exteriores. Falta la pista de audio para trabajar la sincronización sonora.

## Reconstrucción y comprobaciones

Guarda las ediciones manuales en otra copia antes de regenerar. Los scripts escriben en las rutas de salida del proyecto. Para consultar o renderizar los archivos ya preparados basta con abrirlos.

- **Montaje**. En `anime/tramo_2113`, consulta la [secuencia de regeneración](tramo_2113/README.md#regeneración). `sh render.sh --todas` parte del archivo inicial y genera la versión pintada con todas las vistas.
- **Valle**. En `anime/valle`, ejecuta Blender sobre la [base](valle/legacy/Valle_del_olivo_inicial.blend) con [rio.py](valle/rio.py), luego `bash pradera.sh`. Ejecuta [playa.py](valle/playa.py) sobre la versión de la pradera. Continúa con `bash casa.sh` y `bash taller.sh`. Cada etapa lee el archivo precedente.
- **Templo**. En `anime/templo/interiores`, `bash olivar.sh` genera la ampliación desde la v2. [verificar_olivar.py](templo/interiores/verificar_olivar.py) compara las 21 escenas de partida y renderiza las ocho nuevas. `bash lamina_olivar.sh` reúne las vistas en una lámina.

Para revisar la carpintería sin volver a renderizar, desde `anime/valle` ejecuta

```sh
blender -b --factory-startup Valle_del_olivo_casa.blend --python-exit-code 1 -P verificar_taller.py -- --solo-comprobar
```
