# Templo de Jerusalén

Para ver las **29 escenas**, abre [Jerusalén con olivar](interiores/Jerusalen_olivar.blend). Las escenas 22 a 29 tienen su propia [guía de la ladera oriental](interiores/OLIVAR.md). [Catálogo de cámaras](../CAMARAS.md#jerusalén) · [Estado del proyecto](../ESTADO.md)

Para consultar la versión original de 21 escenas, abre **[Jerusalen_interiores.blend](interiores/Jerusalen_interiores.blend)**. Elige una escena en la barra superior de Blender y pulsa **F12**. La primera vista es el Lugar Santo.

[Guía visual de las 21 tomas en PDF](Guia_del_templo.pdf) · [Índice de cámaras y control del velo](interiores/README.md) · [Criterios bíblicos](interiores/README.md#criterios-bíblicos) · [Proyecto de anime](../README.md)

## Versión 2 · fondo pintado (aprobada)

![Antes y ahora de las tomas 03, 06, 13 y 20](Antes_y_ahora.jpg)

La versión 2 cambia los materiales, el cielo, la luz y las piezas toscas para que el decorado parezca un fondo pintado de película anime. La arquitectura y las cámaras son las mismas. Está en archivos aparte, [Jerusalen_interiores_v2.blend](interiores/Jerusalen_interiores_v2.blend) (escenas 01–21) y [Templo_de_Jerusalen_v2.blend](Templo_de_Jerusalen_v2.blend) (01–05).

- **Estado al 2026-12-26:** el usuario aprobó el acabado con las tomas 03, 06, 13 y 20 ([renders](planos_v2/)) y pidió dejarlo así. Las demás ya usan los materiales nuevos, sin pulir ni renderizar en grande. Si las pide, queda por retocar: túnicas y arpas (17–19), agua (15 y 16), ventanas (10, 14, 17 y 18) y luz de la 08 y la 12.
- **Los scripts de esta carpeta generan la versión 2.** Los de la original están en [v1/](v1/), y sus dos `.blend` no han cambiado.
- **Controles:** cada material `Templo · …` o `Interior · …` lleva un grupo con los colores de sombra y luz, la variación entre sillares, el filo, el pincel y el contacto. Los colores salen de la gama del proyecto.

## Elegir el archivo

| Archivo | Escenas | Uso |
| --- | --- | --- |
| [Jerusalen_interiores.blend](interiores/Jerusalen_interiores.blend) | 01–21 | Rodar exteriores e interiores del mismo decorado. Incluye el santuario abierto al atrio, la cisterna bajo la explanada, las dependencias laterales y el pórtico oriental cubierto. |
| [Templo_de_Jerusalen.blend](Templo_de_Jerusalen.blend) | 01–05 | Recuperar la primera versión o reconstruir los interiores. El santuario tiene la fachada cerrada. Los [alzados y la planta](Alzados_y_planta.jpg) corresponden a esta versión. |

Los archivos son independientes y llevan las texturas empaquetadas. En el editor de texto de Blender, **LEER · Jerusalén** contiene las notas guardadas al construir cada archivo. Los README de esta carpeta reúnen las instrucciones actualizadas.

![Jerusalén y el recinto desde la cámara 01 del modelo completo](interiores/planos/toma_01.png)

## Elegir el encuadre

| Para mostrar | Escenas del modelo completo |
| --- | --- |
| El acceso al templo | [01 Ciudad](interiores/planos/toma_01.png) · [02 Puerta oriental](interiores/planos/toma_02.png) · [03 Fachada desde el atrio](interiores/planos/toma_03.png) |
| La organización del recinto | [04 Planta con el norte arriba](interiores/planos/toma_04.png) |
| Las galerías | [05 Basílica del sur](interiores/planos/toma_05.png) · [20 Pórtico de Salomón al este](interiores/planos/toma_20.png) |
| El santuario y sus objetos | [06 Lugar Santo](interiores/planos/toma_06.png) · [07 Candelabro](interiores/planos/toma_07.png) · [08 Santísimo](interiores/planos/toma_08.png) · [09 Panes](interiores/planos/toma_09.png) · [21 Altar del incienso](interiores/planos/toma_21.png) |
| El consejo, el tesoro y los oficios | [10–19 en la lámina de interiores](interiores/Interiores.jpg) |

## Trabajar con el decorado

- El proyecto usa **Blender 5.2, EEVEE, 1920 × 1080 y 24 fps**. El acabado pintado depende de *Shader to RGB*. Una unidad equivale a un metro. El eje +X apunta al norte, +Y al oeste y +Z hacia arriba.
- Cada escena tiene su cámara y un cursor 3D colocado sobre el suelo. Las escenas de un mismo archivo comparten la colección **JERUSALÉN · Decorado**. Para que una figura aparezca en un único plano, añádela a una colección propia de esa escena.
- Las colecciones 01–05 contienen la arquitectura exterior, 06–08 el paisaje, la ciudad y la vegetación, 09 los peregrinos estáticos y 10 el humo y las brasas del altar exterior. En la versión completa, 11–19 agrupan el santuario y las dependencias. El [índice de tomas](interiores/README.md#tomas) relaciona cámaras y colecciones.
- Para despejar el patio, excluye 09 en la capa de vista de la escena. Haz lo mismo con 10 para retirar el humo y las brasas exteriores. El incienso del santuario pertenece a 11.
- En los exteriores se tomó la perspectiva de las ilustraciones para situar la basílica de tejas y la fortaleza, que aparecían en posiciones distintas en la planta. Las casas se modelaron para vistas de calle. Las medidas son las del decorado artístico.

## Verificar y reconstruir

Desde la raíz del repositorio, comprueba los archivos ya guardados. Estos comandos leen el contenido sin guardarlo de nuevo. Cada versión se comprueba con sus propios scripts.

```sh
cd anime/templo
# Versión 2
blender -b --factory-startup Templo_de_Jerusalen_v2.blend --python-exit-code 1 -P comprobar.py
blender -b --factory-startup interiores/Jerusalen_interiores_v2.blend --python-exit-code 1 -P interiores/comprobar_interiores.py
# Versión original
blender -b --factory-startup Templo_de_Jerusalen.blend --python-exit-code 1 -P v1/comprobar.py
blender -b --factory-startup interiores/Jerusalen_interiores.blend --python-exit-code 1 -P v1/interiores/comprobar_interiores.py
```

Para reconstruir **el exterior y el modelo completo** de la versión 2 desde `anime/templo`, usa un directorio de salida nuevo. Para la original, usa los mismos comandos con los scripts de `v1/`. El segundo generador recibe el exterior creado en el paso anterior. Los generadores rechazan nombres de archivo ya existentes.

```sh
salida="$(mktemp -d)"
printf '%s\n' "$salida"
blender -b --factory-startup --python-exit-code 1 -P templo.py -- --blend "$salida/exterior.blend"
blender -b --factory-startup "$salida/exterior.blend" --python-exit-code 1 -P comprobar.py
blender -b --factory-startup "$salida/exterior.blend" --python-exit-code 1 -P interiores/interiores.py -- --blend "$salida/completo.blend"
blender -b --factory-startup "$salida/completo.blend" --python-exit-code 1 -P interiores/comprobar_interiores.py
```

Para obtener imágenes del exterior base, añade `-- --planos --alzados` al comando de `comprobar.py`. Escribe en `planos/` y `alzados/` junto al archivo que se verifica. Puedes cambiar la carpeta con `--destino`. Consulta las [opciones de render del modelo completo](interiores/README.md#render-y-verificación).

## Archivos fuente

| Archivo | Responsabilidad |
| --- | --- |
| [templo.py](templo.py) | Ensambla el exterior, orienta las cámaras y guarda la base. |
| [canteria.py](canteria.py) y [recinto.py](recinto.py) | Generan piezas de piedra, murallas, galerías, atrios y fachada del santuario. |
| [ciudad.py](ciudad.py), [ambiente.py](ambiente.py) y [pigmentos.py](pigmentos.py) | Construyen el entorno, la figuración, el humo, el cielo y los materiales. |
| [pinceles.py](pinceles.py) | Motor del fondo pintado (versión 2): sol y sombra, sillares, filo, oro, cielo y bruma. |
| [ornamentos.py](ornamentos.py) | Dibuja el bordado del velo y los relieves de oro en `texturas/`. Se ejecuta con `python3 ornamentos.py`. |
| [comprobar.py](comprobar.py) y [lamina.sh](lamina.sh) | Verifican el exterior y componen la lámina de alzados. El montaje usa las imágenes de `alzados/` de esta carpeta. |
| [interiores/](interiores/README.md#archivos-fuente) | Abre la nave, incorpora las dependencias y añade los planos 06–21. |
| [guia.py](guia.py) | Compone el PDF, la planta con enlaces y las fichas de cámara. |

Para regenerar las mallas y materiales se usan [tema_anime.py](../tema_anime.py), los módulos de [valle](../valle/), la [paleta](../../materiales/paletas/gama.py) y las texturas [cielo.jpg](../../materiales/texturas/cielo.jpg) y [ruido.png](../../materiales/texturas/ruido.png). Las ilustraciones de Descargas sirvieron de referencia visual. Los scripts funcionan sin ellas.

## Actualizar la guía visual

Desde `anime/templo`, ejecuta `python3 guia.py` para generar de nuevo [Guia_del_templo.pdf](Guia_del_templo.pdf). El script usa las 21 tomas y `velo_rasgado.png` de `interiores/planos/`. Requiere Python 3 con Pycairo, ImageMagick (`convert`), Ghostscript (`gs`) y las fuentes Lato y STIX Two Text.

Si cambias las cámaras o desplazas una sala, revisa las focales de `TOMAS` y los centros en metros de `ZONAS` en el script. La planta usa la proyección ortográfica de la escena 04. Las letras marcan lugares del decorado y enlazan con las páginas de sus vistas.
