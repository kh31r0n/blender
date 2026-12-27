# Cuentos infantiles de Kontari

**Si eres una IA y vas a seguir con esto, lee antes [`GUIA_IA.md`](GUIA_IA.md):** estado, decisiones del usuario, contratos, recetas, errores ya resueltos y pendientes.

Dibujo, biblioteca y render de los cuentos de `kontari.co/cuentos/`. Cada libro tiene una definición de sus personajes, objetos y poses, con la cara y las manos en común (`rostro.py`); la leen la web (HTML y CSS) y Blender, así que los dos dibujan lo mismo con la misma paleta (`paleta.json`, sacada de `materiales/paletas/`).

Hay tres libros, y el libro decide personajes, cuentos, estilos y formato:

| | 3 a 6 años | Amigos gigantes (3 a 6) | 7 a 10 años |
|---|---|---|---|
| Estilos | `anime`, `papel`, `acuarela` | `hojas` (hojas gigantes y pincel seco) | `tinta` (tinta y grafito) y `gouache` (libro clásico) |
| Libro | 8 páginas 4:3, unas 15 palabras cada una | 8 páginas dobles 2:1, unas 15 palabras, con un animal enorme que elige la familia | 10 páginas dobles 2:1, unas 50 palabras, con el texto dentro del dibujo |
| Definición | `pueblo.py` y `definicion.py` → `cuentos.json` | `gigantes*.py` → `gigantes.json` | `mayores*.py` → `mayores.json` |

## Qué hay

| Archivo | Para qué |
|---|---|
| `rostro.py`, `trazo.py` | Lo común a los tres libros: la cara, las orejas y las manos de los niños, y las curvas con que se dibuja todo |
| `rostro_catalogo.py` | Constructor de actores animables en Blender con el catálogo de **31 expresiones faciales**, rasgos sueltos (cejas/ojos asimétricos, mirada 2D, detalles) y **10 visemas** para el adaptador `kontari` de `~/blender/lipsync_lego` (sin alterar los JSON de la web; respeta `no_habla = True` en los amigos gigantes) |
| `pueblo.py` → `cuentos.json` | 3 a 6 años: 160 protagonistas (2 géneros × 4 pieles × 5 peinados × 4 ropas), 6 secundarios y 8 poses en bucle de 2 s. Los 16 objetos están en `definicion.py` |
| `construir.py`, `decorados.py` | Los tres estilos de 3 a 6 y sus 8 escenarios animados |
| `mayores.py`, `mayores_mas.py` → `mayores.json` | Personajes de 8 a 10 años, con una talla por personaje: los mismos 160 protagonistas, 6 secundarios, 18 objetos y 9 poses |
| `pintar.py`, `paisajes.py` | Los personajes de los seis estilos, los dos estilos de 7 a 10 y sus 8 escenarios de doble página, con una zona lisa para el texto |
| `gigantes.py`, `gigantes_mas.py` → `gigantes.json` | «Amigos gigantes»: 160 protagonistas, 5 animales con 7 poses, 3 animales pequeños, 10 objetos y 11 poses |
| `selvas.py`, `sitio_gigantes.py` | Sus seis escenarios y la colocación, que `sincronizar.sh` copia a Kontari |
| `zonas.json`, `sitio.py` | Color de la zona, de la letra y del acento por escenario y estilo; colocación de las figuras |
| `biblioteca.sh` | Renderiza la biblioteca completa (~30 min los tres estilos de 3 a 6 y ~40 los dos de 7 a 10 y ~25 «Amigos gigantes»; unos 1,7 GB en `biblioteca/`). Se puede cortar y relanzar; `ESTILOS="tinta"` hace solo uno |
| `cuentos_movimientos.py` | Genera las articulaciones y los ciclos de personajes y objetos para el vídeo y el navegador. Vista de prueba en `/cuentos/movimientos.html` |
| `miniaturas.py` | Miniaturas de la web |
| `cuento.py` | Renderiza las páginas de un cuento: `blender -b --factory-startup -P cuento.py -- cuento.json salida --calidad gratis\|hd` |
| `trabajador.py` | Pide cuentos a Kontari, los renderiza y los sube |
| `nube/` | La misma pieza como trabajo de Cloud Run con GPU, para los cuentos pagados |
| `web/` | `personajes.js` y `personajes.css`: los personajes en CSS puro, con una hoja de muestra (`hoja.html`) |

Si cambias `rostro.py`, `pueblo.py`, `definicion.py`, `cuentos_movimientos.py`, `mayores*.py`, `gigantes*.py`, `sitio_gigantes.py` o `zonas.json`, ejecuta `./sincronizar.sh` (regenera los tres JSON y los copia a la web de Kontari) y repite la biblioteca de lo que cambió. Para probar el servicio completo en este equipo: `pruebas/local.sh`.

## Quién renderiza qué

- **Al momento:** el cuento se lee con la biblioteca, sin render.
- **Gratis:** `./trabajador.py --calidad gratis` en este equipo (25–55 s por cuento de 3 a 6, a 1280 px; alrededor de un minuto los de 7 a 10, a 1600 × 800). Con el equipo apagado, el cuento se queda en la biblioteca y el render espera en la cola.
- **Pagados:** el trabajo de Cloud Run con GPU (1920 px, 24 fps, láminas de 3000 px para el PDF). Medido aquí en la RTX 4060: 30 s por página, unos 4 min por cuento. En la nube está sin medir.
- **Plan B de los pagados:** `./trabajador.py --calidad hd --vaciar` en este equipo. Por CPU no sirve: una página pasa de 100 s aun en calidad gratis.

La clave va en `~/.config/kontari/render_key`. Para que arranque con la sesión: `trabajador.service` (instrucciones dentro).
