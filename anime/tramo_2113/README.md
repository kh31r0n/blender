# Escenarios · 21:13 a 23:34

Para trabajar con el acabado pintado abre [Escenarios_v2.blend](Escenarios_v2.blend). [Cámaras v2](Camaras_v2.jpg) · [Video completo sin audio](../descargas/Jesus_anime_j0Un-8IeHfM.mp4) · [Estado del proyecto](../ESTADO.md)

Para consultar la versión inicial abre [Escenarios.blend](Escenarios.blend) con Blender 5.2.2. Usa la vista de cámara y F12 para ver los materiales y los cielos en EEVEE. El archivo incluye las texturas. La escena mide un metro por unidad y se renderiza a 1920 × 1080.

[Seis vistas](Escenarios.jpg) · [37 cámaras](Camaras.jpg) · [Lista de planos](planos.csv) · [Índice por fotograma](fotogramas.csv) · [Tramo de referencia sin sonido](referencia.mp4)

## Montaje

El fotograma 1 corresponde a 21:13:00 del [video](https://youtu.be/j0Un-8IeHfM?t=1273). El último es 23:33:23 a 24 fps. Los límites del CSV son inclusivos. El tiempo original se expresa en minutos, segundos y fotogramas. Para comparar el metraje en Blender se puede añadir referencia.mp4 a un editor de vídeo vacío desde el fotograma 1, en un archivo aparte.

Los 79 intervalos son una propuesta para trabajar los fondos. Los marcadores con cámara cambian la vista automáticamente. Las cámaras son aproximadas y fijas. Si se cambia una cámara reutilizada se afectan todas sus tomas. Para animar una toma por separado, duplica la cámara y vincúlala al marcador correspondiente. Los barridos y fundidos están señalados y se representan con cortes. Los cambios a 2886 y 3318 caen dentro de las disoluciones.

| Decorado | X de referencia en metros | Segundos acumulados | Zona para acción |
|---|---:|---:|---|
| Desierto de día | 0 | 54,21 | Z 0, frente a la roca |
| Desierto de noche | 800 | 3,71 | Misma distribución |
| Jerusalén | 1600 | 27,83 | Suelo Z 0, pretil Z 0,743 |
| Cumbre | 2400 | 34,54 | Cresta irregular, ajustar pies al terreno |
| Carro | 4000 | 2,29 | Suelo Z 0 |
| Desierto al ocaso | 3200 | 18,00 | Misma distribución del valle |
| Negro | 4800 | 0,42 | Pausa de 10 fotogramas |

El eje de mirada principal es +Y. Las coordenadas X separan los decorados. Para situar un personaje en otro decorado aplica la diferencia entre sus orígenes X. Las casas proceden de las 14 mallas de azoteas del templo v2. Las rocas usan el generador del Valle del olivo. Los cielos son fondos pintados por procedimiento y las ciudades distantes están simplificadas para las cámaras previstas. Las variantes de luz usan paletas distintas con un sol común. Faltan los personajes, la acción, los efectos y los objetos que cambian durante la acción, como la transformación de la piedra en pan.

## Regeneración

Desde este directorio, ejecuta `python3 analizar.py` para medir los cambios del clip y obtener candidatos. Los intervalos revisados están en `crear.py`. Para rehacer los cielos usa `python3 cielos.py`. Ejecuta `bash prueba.sh` para reconstruir el archivo, validar los límites y renderizar una imagen por cámara. Ejecuta `python3 lamina.py` para preparar las hojas de vistas. Se necesitan Blender, FFmpeg, NumPy, Pillow, DejaVu Sans y las carpetas originales de anime. La regeneración sobrescribe los archivos de salida locales.

## Versión 2, acabado «fondo pintado» (las 37 cámaras)

`sh render.sh` genera [Escenarios_v2.blend](Escenarios_v2.blend) desde el original, sin modificarlo, con cuatro vistas en `previas_v2/`; la lámina de todas es [Camaras_v2.jpg](Camaras_v2.jpg) y [Antes_y_ahora.jpg](Antes_y_ahora.jpg). `sh render.sh --todas` renderiza las 37 cámaras. Usa el motor de materiales y el cielo del Templo v2, la Paleta pintada teñida según la hora y las matas del Valle del olivo (`mejorar.py`). El polvo en suspensión se regula con `FUERZA_POLVO` en `mejorar.py` (0 lo quita).
