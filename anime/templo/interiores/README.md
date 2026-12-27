# Jerusalén · el templo en tiempos de Jesús

[Archivo ampliado con 29 escenas](Jerusalen_olivar.blend) · [Olivar oriental, escenas 22–29](OLIVAR.md) · [Estado del proyecto](../../ESTADO.md)

[Modelo completo](Jerusalen_interiores.blend) · [Guía visual en PDF](../Guia_del_templo.pdf) · [Lámina de interiores](Interiores.jpg) · [Exterior original y reconstrucción](../README.md)

> Hay una [versión 2 con acabado de fondo pintado](../README.md#versión-2--fondo-pintado-aprobada), aprobada el 2026-12-26: **Jerusalen_interiores_v2.blend**. Tiene las mismas escenas, cámaras y control del velo. Las imágenes de esta página son de la original.

Abre **Jerusalen_interiores.blend** con Blender 5.2. El archivo arranca en **06 El Lugar Santo**. Cambia de escena en la barra superior y pulsa **F12** para renderizar. Usa EEVEE, 1920 × 1080 y 24 fps. El cielo y la textura de ruido están incluidos.

## Tomas

Los números de escena y colección son distintos. Pulsa sobre cada toma para consultar su encuadre. La última columna indica la altura del cursor 3D en metros sobre el origen mundial. En la escena 15 el cursor está en el andén junto al agua.

| Escena y vista | Uso | Colección | Z del cursor |
| --- | --- | --- | ---: |
| [01–05 · Exteriores](../README.md#elegir-el-encuadre) | Ciudad, puerta, fachada, planta y pórtico sur | 01–10 | Variable |
| [06 · El Lugar Santo](planos/toma_06.png) | Eje de la nave y velo completo en su anchura | 11 | 11,26 |
| [07 · Las siete lámparas](planos/toma_07.png) | Candelabro en primer término | 11 | 11,26 |
| [08 · Tras el velo](planos/toma_08.png) | Interior del Lugar Santísimo | 11 | 11,26 |
| [09 · Panes de la Presencia](planos/toma_09.png) | Mesa con dos grupos de seis panes | 11 | 11,26 |
| [10 · El consejo](planos/toma_10.png) | Gradas de piedra, estrado y mesas de escribas | 12 | 7,26 |
| [11 · Cámara del tesoro](planos/toma_11.png) | Depósito de vasos y otros bienes | 13 | 7,26 |
| [12 · El arca de la ofrenda](planos/toma_12.png) | Ofrenda pública en la galería | 14 | 7,64 |
| [13 · La sala del fuego](planos/toma_13.png) | Hogar central, cúpula y lechos | 15 | 7,26 |
| [14 · La panadería](planos/toma_14.png) | Hornos, molino, artesas y granero | 16 | 7,26 |
| [15 · Cisterna](planos/toma_15.png) | Agua y escalera bajo la explanada | 17 | 2,102 |
| [16 · Pozo y pilas](planos/toma_16.png) | Acceso al agua desde la superficie | 17 | 7,20 |
| [17 · Músicos levitas](planos/toma_17.png) | Sala de ensayo y bancos | 18 | 7,26 |
| [18 · Vestuario](planos/toma_18.png) | Túnicas, lino y arcas detrás de la sala | 18 | 7,26 |
| [19 · Instrumentos](planos/toma_19.png) | Detalle de arpas, liras, trompetas y címbalos | 18 | 7,26 |
| [20 · Pórtico de Salomón](planos/toma_20.png) | Galería junto a la puerta oriental | 19 | 7,64 |
| [21 · Ante el altar del incienso](planos/toma_21.png) | Encuadre para el relato de Zacarías | 11 | 11,26 |

## Montar un personaje

1. Guarda una copia de trabajo y elige la escena. Para una conversación en el pórtico oriental usa **20**. La **05** corresponde a la galería del sur.
2. En el listado de objetos crea una colección para los actores directamente bajo la raíz de esa escena. Así quedará fuera de **JERUSALÉN · Decorado**, que las 21 escenas comparten.
3. Para usar la [figura del proyecto](../../README.md#usar-a-jesús), incorpora la colección «Jesús» desde [Jesus_anime_v3.blend](../../Jesus_anime_v3.blend). En modo Objeto selecciona solo «Esqueleto de Jesús» y usa **Mayús + S → Selección al cursor**. Activa las superposiciones si necesitas ver el cursor.
4. Revisa los pies y el encuadre. El cursor marca el suelo, pero cada personaje tiene un volumen distinto. Comprueba la ropa, los peldaños y el mobiliario antes de animar.

En la nave, +X apunta al norte, +Y al oeste y +Z hacia arriba. Al mirar desde la entrada hacia el velo, el candelabro queda a la izquierda y la mesa a la derecha. El altar está en el centro, delante del velo.

## Animar el velo

[Ver el velo intacto](planos/toma_06.png) · [Ver el rasgado completo](planos/velo_rasgado.png)

1. Abre la toma 06. En la colección **11 Lugar Santo y Lugar Santísimo** selecciona el objeto **Velo · control de rasgado**.
2. En **Propiedades del objeto → Propiedades personalizadas** busca **Rasgado**. El valor 0 mantiene el velo intacto. En 0,5 se abren los tres tramos superiores de cada mitad. En 1 se separan los seis.
3. Para una prueba de un segundo a 24 fps, en el fotograma 1 asigna **0** e inserta una clave en la propiedad. En el fotograma 25 asigna **1** e inserta otra. Reproduce la toma 06 y comprueba el movimiento de arriba abajo.
4. Las dos mitades responden al mismo control en todas las escenas. Antes de renderizar una escena anterior al rasgado, comprueba que **Rasgado** valga 0 en ese fotograma. Si quieres conservar simultáneamente dos versiones con estados diferentes, trabaja en copias separadas.

El archivo se entrega con el velo cerrado y el control sin animación. El fuego, el agua, el humo y los figurantes del exterior son estáticos. Los vanos de luz, algunos nichos y las puertas cerradas funcionan como fondos de decorado.

## Criterios bíblicos

Se dio prioridad a los pasajes bíblicos sobre las ilustraciones. La ambientación corresponde al **Segundo Templo en tiempos de Jesús**. Las siguientes distinciones ayudan a mantener la continuidad entre escenas.

| Toma | Fuente | Aplicación al decorado |
| --- | --- | --- |
| 06, 21 | [Lucas 1,8–11](https://www.biblegateway.com/passage/?search=Lucas%201%3A8-11&version=RVR1960) | Zacarías ofrece incienso. El ángel aparece a la derecha del altar y la multitud ora fuera. El decorado deja libre el lugar para los personajes. |
| 12 | [Marcos 12,41–44](https://www.biblegateway.com/passage/?search=Marcos%2012%3A41-44&version=RVR1960) | La escena de la viuda se plantea junto al arca de las ofrendas. La cámara 11 muestra el depósito. La ubicación concreta de ambos espacios es artística. |
| 20 | [Juan 10,22–23](https://www.biblegateway.com/passage/?search=Juan%2010%3A22-23&version=RVR1960) | Jesús camina por el pórtico de Salomón. La cubierta y el artesonado siguen la ilustración. |
| 06, 08 | [Mateo 27,50–51](https://www.biblegateway.com/passage/?search=Mateo%2027%3A50-51&version=RVR1960) | El relato da la dirección del rasgado. Aplicarlo al velo interior y fijar su duración son decisiones de puesta en escena. |
| 10 | [Mateo 26,57–58](https://www.biblegateway.com/passage/?search=Mateo%2026%3A57-58&version=RVR1960) | Para la comparecencia ante Caifás, distingue la casa del sumo sacerdote y su patio de esta sala del consejo. |

### Santuario y objetos

- **Candelabro y mesa.** [Éxodo 25,23–40](https://www.biblegateway.com/passage/?search=%C3%89xodo%2025%3A23-40&version=RVR1960) y [26,31–35](https://www.biblegateway.com/passage/?search=%C3%89xodo%2026%3A31-35&version=RVR1960) sirven de modelo para los utensilios y su orientación. Se dispuso una mesa al norte y un candelabro de siete luces al sur. Las dos pilas de seis panes con incienso interpretan [Levítico 24,5–9](https://www.biblegateway.com/passage/?search=Lev%C3%ADtico%2024%3A5-9&version=RVR1960).
- **Altar.** El altar cuadrado de oro con cuatro cuernos se sitúa ante el velo siguiendo [Éxodo 30,1–10](https://www.biblegateway.com/passage/?search=%C3%89xodo%2030%3A1-10&version=RVR1960). El altar exterior del patio es otra pieza.
- **Velo y revestimiento.** El azul, la púrpura, el carmesí y los querubines se inspiran en [Éxodo 26,31–33](https://www.biblegateway.com/passage/?search=%C3%89xodo%2026%3A31-33&version=RVR1960). El cedro, las palmeras y las flores remiten al templo de Salomón en [1 Reyes 6](https://www.biblegateway.com/passage/?search=1%20Reyes%206&version=RVR1960). Su aspecto en este decorado es una interpretación.
- **Santísimo vacío.** [Hebreos 9,1–7](https://www.biblegateway.com/passage/?search=Hebreos%209%3A1-7&version=RVR1960) describe el tabernáculo. Para el templo del siglo I se tomó como testimonio histórico complementario a [Flavio Josefo, Guerra de los judíos, V, 5, 5](https://earlyjewishwritings.com/text/josephus/war5.html). De allí proceden la sala interior vacía y la división en cuarenta y veinte codos. El modelo adopta medio metro por codo para encajar la nave. Se omitieron el arca del pacto, la piedra elevada de la ilustración y los candiles suspendidos del santuario.

### Salas auxiliares

[1 Crónicas 9,31–33](https://www.biblegateway.com/passage/?search=1+Cr%C3%B3nicas+9%3A31-33&version=RVR1960) orienta la preparación del pan y el servicio de los cantores. [Nehemías 12,27](https://www.biblegateway.com/passage/?search=Nehem%C3%ADas%2012%3A27&version=RVR1960) inspira la selección de instrumentos. Las ilustraciones orientaron el diseño de las gradas, los hornos, la cúpula, los lechos, la cisterna y la columnata. Sus ubicaciones y medidas se eligieron para adaptar las salas al escenario 3D.

## Render y verificación

Ejecuta desde `anime/templo/interiores`. El primer comando comprueba el archivo guardado sin generar imágenes ni modificarlo.

```sh
blender -b --factory-startup Jerusalen_interiores.blend --python-exit-code 1 -P comprobar_interiores.py
```

El verificador espera el archivo de entrega con 21 cámaras distintas, 19 colecciones bajo el decorado, dos texturas empaquetadas, la escena 06 activa y el velo cerrado. Revisa el motor y formato de render, el compositor de las nuevas tomas, el suelo bajo los cursores y los valores 0, 0,5 y 1 del velo. Vuelve a 0 al finalizar. Las copias editadas para rodaje pueden cambiar estas condiciones.

Para reconstruir a partir del exterior y generar los planos en una carpeta independiente, usa los siguientes comandos.

```sh
salida="$(mktemp -d)"
printf '%s\n' "$salida"
blender -b --factory-startup ../Templo_de_Jerusalen.blend --python-exit-code 1 -P interiores.py -- --blend "$salida/completo.blend"
blender -b --factory-startup "$salida/completo.blend" --python-exit-code 1 -P comprobar_interiores.py -- --planos --todos
```

| Opción o comando | Resultado |
| --- | --- |
| `--planos` | Genera `planos/toma_06.png` a `toma_21.png` y `planos/velo_rasgado.png` junto al archivo abierto. |
| `--planos --todos` | Incluye además las tomas 01–05 del modelo completo. Vuelve a escribir los PNG del mismo nombre. |
| `bash galeria.sh` | Compone `Interiores.jpg` a partir de las tomas 06–21 situadas en `planos/` junto al script. Requiere ImageMagick y las fuentes Lato Medium y Semibold. |

Para probar solo algunos encuadres durante la construcción, este ejemplo genera tres PNG de 960 píxeles de ancho en una carpeta temporal. Omite `--blend` para trabajar únicamente en memoria.

```sh
prueba="$(mktemp -d)"
blender -b --factory-startup ../Templo_de_Jerusalen.blend --python-exit-code 1 -P interiores.py -- --ver 06,20,21 --ancho 960 --muestras 6 --prefijo "$prueba/toma_"
```

## Archivos fuente

| Módulo | Qué modificar |
| --- | --- |
| [interiores.py](interiores.py) | Ensamblaje sobre el exterior, escenas, compositor y guardado. |
| [taller.py](taller.py) y [color.py](color.py) | Piezas, mobiliario, transformaciones locales, luces y materiales. |
| [santuario.py](santuario.py) | Portada, revestimientos, objetos de culto, velo y sus doce claves de forma. |
| [salas.py](salas.py) | Consejo, tesoro, arca de ofrendas y sala del fuego. |
| [oficios.py](oficios.py) | Panadería, cisterna, pozo y pilas. |
| [levitas.py](levitas.py) y [portico.py](portico.py) | Sala de músicos, vestuario, instrumentos y galería oriental. |
| [comprobar_interiores.py](comprobar_interiores.py) y [galeria.sh](galeria.sh) | Validación del modelo, renders y montaje de la lámina. |

Los encuadres se declaran con `s.camara(nombre, posición, objetivo, focal_mm, suelo, desplazamiento)` en el módulo de cada estancia. La posición, el objetivo y el punto de suelo se expresan en coordenadas locales de la sala. El último argumento es opcional. La [guía del templo](../README.md#verificar-y-reconstruir) explica cómo regenerar también la base exterior.
