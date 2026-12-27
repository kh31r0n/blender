# Valle del olivo

**La única versión vigente es [Valle_del_olivo.blend](Valle_del_olivo.blend)** (31 planos: camino, río, lago, pradera, playa, casa, carpintería, higuera, 30 = encuadre de la referencia, 31 = Jesús de cerca; Jesús sale en 01, 02 y 31). Sale de `unificar.py`. Las anteriores están en [legacy/](legacy/LEEME.md); lo que sigue describe cómo se construyeron.

[Versiones y orden de construcción](../ESTADO.md#valle-del-olivo) · [Vistas por escena](../CAMARAS.md#valle-del-olivo)

Las ampliaciones incluyen el [río y el lago](Vistas_del_rio.jpg), la [pradera](PRADERA.md), la [playa pedregosa](planos/playa_HD_14.png), la [casa con viñas](CASA.md) y la [carpintería](CARPINTERIA.md). La [higuera](legacy/Valle_con_higuera.blend) ya está en el archivo vigente.

## Base de cuatro escenas

Abre `legacy/Valle_del_olivo_inicial.blend` en Blender 5.2 con EEVEE. El archivo contiene las mallas, los materiales y las dos texturas que usa. Pulsa F12 para ver el acabado de anime en 1920 × 1080. Los sombreadores usan *Shader to RGB*, específico de EEVEE.

## Elegir el plano

Usa el selector de escenas de la barra superior. Las cámaras son fijas. La escala es de un metro por unidad y el proyecto está ajustado a 24 fps.

| Escena | Encuadre |
| --- | --- |
| 01 | Camino a la altura de los ojos, olivo a la derecha |
| 02 | Mismo encuadre, olivo a la izquierda y peña al otro lado |
| 03 | Paso entre paredes de roca con un acebuche a la izquierda |
| 04 | Vista elevada de las curvas del valle |

La colección VALLE comparte el terreno, las plantas, los escarpes, las sierras y el sol en los cuatro planos. Los cambios en esa colección se reflejan en todos. El olivo principal y los detalles que cambian entre 01 y 02 están en la raíz de su respectiva escena. Las nubes forman parte del mundo. El decorado está pensado para rodar hacia +Y.

## Montar un personaje

El cursor 3D de cada escena está sobre el eje del camino. Añade el personaje a la raíz de la escena y sitúa su origen a la altura de los pies. Para usar el personaje del proyecto, añade la colección «Jesús» de `../Jesus_anime_v5.blend` y mueve su esqueleto al cursor. En los planos 01 y 02 también se puede usar (0, 6, 0) para un plano entero más próximo.

En «01   Sendero» está la curva «Guía de pasos». Activa su ojo en el listado de objetos y las superposiciones de la vista 3D para verla. Sigue el terreno durante los primeros 160 m en Y. Sirve como referencia de posición o como objetivo de *Follow Path*. El escenario se entrega sin personajes ni movimiento programado.

## Con Jesús

`Valle_con_Jesus_v5_cerca.blend` es una copia del valle con Jesús (v5, con la cabeza nueva) en el camino, a 6,25 m de la cámara, en los planos 01 y 02, y con un plano más, «05  Jesús de cerca», de medio cuerpo y con el olivo detrás. Los tres comparten el mismo personaje: si lo mueves en uno, se mueve en los otros. Los planos 03 y 04 siguen vacíos. Los renders están en `planos/jesus_v5_01.png`, `planos/jesus_v5_02.png` y `planos/jesus_v5_05.png`. `Valle_con_Jesus_v5.blend` es el mismo montaje sin el plano 05. `Valle_con_Jesus.blend`, `planos/jesus_01.png` y `planos/jesus_02.png` son la versión anterior, con la v3.

Para cambiarlo de sitio, mueve «Esqueleto de Jesús». Las poses «Con el manto» y «Saludo» están en el navegador de recursos y la expresión, en el hueso `cabeza`.

`poner_jesus.py` lo vuelve a montar en un archivo nuevo, con el sitio, el giro y la expresión al principio del script. Comprueba que las suelas toquen el suelo, que nada del decorado atraviese la figura y que salga entera en el plano. El contorno va 1,9 veces más grueso que en la hoja de modelo en los planos 01 y 02, para que se vea a esa distancia, y 1,15 en el 05: cada escena lo lee de su propiedad «linea» (*Scene Properties > Custom Properties*). El encuadre del 05 está en `CERCA`; el fondo va algo desenfocado (*Depth of Field* de la cámara, f/8). El modificador «Pecho liso» de la túnica quita un hueco que con el sol de lado dejaba una mancha. Con `--personaje ../Jesus_anime_v3.blend` se monta otra versión.

Tiempos medidos el 2026-12-26 a 1920 × 1080 y 32 muestras, con otro render ocupando la GPU: 18 s para montar, comprobar, guardar y sacar los dos planos; unos 2,4 s por fotograma, 3 s el primero.

```sh
blender -b --factory-startup --python-exit-code 1 -P poner_jesus.py -- --blend otro.blend --ver 01,02 --prefijo prueba_ --pose Saludo
```

## Reutilizar objetos

El navegador de recursos incluye el olivo viejo, el lentisco, la caliza y las espigas. Las plantas repetidas usan instancias o mallas compartidas. Para editar solo un olivo, selecciona su instancia y usa *Object > Apply > Make Instances Real*, luego independiza los datos de malla antes de modificarlos.

## Reconstruir desde el repositorio

Desde `anime/valle` ejecuta este comando con un nombre de salida nuevo.

```sh
blender -b --factory-startup --python-exit-code 1 -P valle.py -- --blend prueba.blend --ver 1,2,3,4 --ancho 1920 --muestras 32 --prefijo prueba_
```

El generador usa `../tema_anime.py`, la gama de `../../materiales/paletas` y las texturas del proyecto `cielo.jpg` y `ruido.png`. Las referencias se usaron como guía visual para construir la geometría. No hace falta conservarlas en Descargas para abrir o reconstruir el escenario.

## La higuera

`Valle_con_higuera.blend` añade al valle una higuera como la del video de referencia (4:01 a 4:05), con dos planos: «06  Bajo la higuera», con la copa colgando como en el video, y «07  La higuera», con el árbol entero. Los renders están en `planos/higuera_06.png` y `planos/higuera_07.png`. El árbol es la colección «Higuera», marcada como recurso. Para reconstruirlo:

```sh
blender -b --factory-startup --python-exit-code 1 -P higuera.py -- --blend Valle_con_higuera.blend
```

La higuera se mueve con una brisa hecha con Geometry Nodes (sin caché) que se repite cada 5 s: balanceo de las ramas y aleteo de cada hoja. La fuerza es `BRISA` en `higuera.py`. El video del plano 06 es `planos/higuera_06.mp4`; `--video <carpeta>` saca sus fotogramas.
