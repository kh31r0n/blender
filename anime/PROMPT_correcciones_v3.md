# Prompt: terminar de ajustar a Jesús (tema anime) a sus dos imágenes

Copia desde aquí hasta el final y dáselo a una IA con terminal en este equipo que además pueda ver imágenes.

---

Trabajas en `~/blender/anime`. Hay un personaje 3D de Jesús hecho con scripts de Python para Blender 5.2, en EEVEE, con acabado de ilustración a tinta. Tu tarea es corregir las diferencias que le quedan con dos dibujos. **Lo más importante para el usuario son las proporciones de la cara.** Responde siempre en español.

## Antes de empezar

1. Lee `README.md` (cómo está hecho) y, en `../CLAUDE.md`, las secciones «Tema anime» y «Particularidades de la API de Blender 5.x».
2. Mira los dibujos: `referencia/jesus_cara_tres_vistas.jpg` (frente F y tres cuartos A y B) y `referencia/jesus_cuerpo.jpg`.
3. Mira el estado actual: `jesus_v2_comparacion.jpg` y `jesus_v2_hoja.jpg`.
4. La carpeta no está en git. Copia `*.py`, `construir.sh` y `medidas/` a `v2/` como respaldo antes de tocar nada.

## Reglas

- Trabaja sin interfaz (`blender -b`). No abras la ventana de Blender.
- No sobrescribas ni borres `Jesus_anime.blend`, `Jesus_lago.blend`, `Jesus_anime_v2.blend`, las imágenes `jesus_*.jpg` y `jesus_lago.png`, `v1/`, `valle/` ni `referencia/`. En `construir.sh`, cambia las salidas a `Jesus_anime_v3.blend`, `jesus_v3_hoja.jpg`, `jesus_v3_comparacion.jpg` y `construido/hoja_v3`.
- Corrige los scripts, no el `.blend` a mano: todo tiene que salir de `./construir.sh`.
- Usa solo colores de `../materiales/paletas/gama.py`. Si falta un tono, mídelo en el dibujo y añádelo sin cambiar los existentes. Guarda copia de `Paleta_pintada.blend` antes de regenerarla.
- `valle/` usa `tema_anime.py`: no quites ni renombres sus funciones.
- Quedan fuera: escenas, poses nuevas, vídeos y la conexión con el agente de cómic. No hagas commits, no publiques nada y no uses servicios de pago.

## Cómo medir

Coordenadas: la cabeza se diseña en píxeles del dibujo de frente (x hacia la derecha de la imagen, y hacia abajo, z hacia la cámara; 1 px = 0,6 mm). La ropa se diseña en píxeles de `jesus_cuerpo.jpg` (1 px = 1,66 mm). «Izquierda» y «derecha» son las de la imagen.

```
./construir.sh                                                             # todo, alrededor de un minuto
blender -b --factory-startup -P medidas/medir_diferencias.py               # nariz, mejilla, bordes de la ropa y tinta hundida (2 s)
blender -b --factory-startup -P medidas/comparar_cara.py -- cara.png F,A,B --blend Jesus_anime_v3.blend
blender -b Jesus_anime_v3.blend --factory-startup -P medidas/comparar_cuerpo.py -- cuerpo.png --zona 390,410,200,130 --esc 4
```

Las dos comparaciones dan dibujo | 3D | contornos del dibujo sobre el 3D. Escribe las imágenes de prueba en una carpeta temporal. Amplía cada zona y mírala: `comprobar.py` da un 94-96 % de coincidencia en la silueta de la cabeza y aun así no detecta los fallos 1 y 2.

## Correcciones, por prioridad

### 1. Nariz y mejilla en tres cuartos

- **Fallo:** en A, la punta de la nariz sale 8 px más allá del dibujo (x 934,9; debe ser 926,9) y sobrepasa la mejilla lejana. En el dibujo la nariz queda **dentro** de la cara, con una franja de mejilla visible detrás. En B sobresale 5 px (x 1244,5; debe ser 1249,6). La mejilla lejana se queda corta: entre 5 y 9 px en A (filas 320-380) y 5 px en B (fila 340).
- **Dónde:** `cabeza.py`, tablas `NARIZ` (lo que sobresale el caballete), `ANCHO`, `FRENTE` y `CURVA`.
- **Punto de partida, probado solo sobre la malla, sin render:** `NARIZ` × 0,70 deja la punta en 927,2 (A) y 1250,0 (B). Sumar 10 a `ANCHO` alrededor de y = 55, con caída lineal hasta 0 en ±60, deja la mejilla de A entre 2 y 5 px corta, pero en B se pasa unos 5 px en las filas 360 y 380. Busca un reparto que sirva a las dos vistas; quizá convenga cambiar la forma de la sección (`CURVA`, `FRENTE`) y no solo el ancho.
- **Cuidado:** la vista F no debe empeorar. Aletas, líneas de la nariz, bigote y ojos se apoyan en esa superficie: revísalos después.
- **Listo cuando:** la punta esté a ±2 px y la mejilla a ±3 px en A y B, y en el render de A se vea mejilla detrás de la nariz.

### 2. Oreja y pelo de la sien

- **Fallo:** hay una mancha oscura de bordes angulosos junto a cada oreja; en F está hacia x = ±150, y = 5 a 40. Además, la patilla y los mechones tapan casi toda la oreja, que sale clara y sin dibujo interior.
- **Causa:** la mancha es el forro del pelo (`tono` 0), que asoma entre los mechones a z ≈ -93 a -108. Es el primer `mechon(...)` de cada lado en `cabeza.pelo`, con altura -7.
- **Qué hacer:** hunde o recorta el forro en esa zona, sin abrir huecos por los que se vea el cráneo o el fondo. En el dibujo, el mechón de la sien pasa **por encima y por detrás** de la oreja, que se ve entera, en un tono de piel más oscuro y con dos o tres líneas interiores. Detrás hay pelo en sombra, con borde curvo y limpio.
- **Listo cuando:** no quede ninguna mancha angulosa en F, A y B y la oreja se lea como en el dibujo.

### 3. Brillos y líneas del pelo

- **Fallo:** el pelo sale casi plano. Los brillos del dibujo rondan RGB (170, 121, 91); en la zona alta del pelo, el percentil 97 de luminancia es 131 en el dibujo y 113 en el modelo. La raya es una línea negra continua, y en el dibujo son trazos cortos.
- **Dónde:** `cabeza.material_pelo` (variable `banda`), `AJ_PELO` y `cabeza.pelo`.
- **Qué hacer:** mechas de brillo alargadas, con puntas en diente, que sigan el pelo y se concentren en la curva alta de cada lado; líneas de tinta más finas entre mechones; la raya, partida en trazos.
- **Listo cuando:** ese percentil quede entre 126 y 136 y los brillos tengan forma de mecha, no de ruido.

### 4. Mano que sujeta el manto

- **Fallo:** los dedos están separados, el meñique sobresale y el pulgar apunta hacia arriba. En el dibujo es un puño relajado: cuatro dedos juntos, doblados hacia la tela, y el pulgar tumbado encima.
- **Medidas del dibujo (`jesus_cuerpo.jpg`):** la mano va de x = 420 a la muñeca en x ≈ 517, y de y = 431 a 495. La punta del pulgar está hacia (427-446, 435-444) y el nudillo del índice, hacia (421, 450).
- **Dónde:** `poses.py` (`_MANO`, y `dedos` y `pulgar` de `CON_MANTO` y `SALUDO_MANTO`: cámbialos en las dos poses). Si hace falta cerrar la separación lateral de los dedos, añade ese giro en `poses.aplicar`. Las líneas de la mano están en `ropa.CUELLO`: recolócalas si mueves los dedos.
- **Listo cuando:** la mano ocupe esa caja con ±4 px, sin huecos entre dedos y sin que atraviesen la tela.

### 5. Hombro del manto y anchura de la ropa

- **Fallo:** el manto cae redondo como una capa. En el dibujo hay una banda de tela doblada sobre el hombro; su borde baja desde (506, 235) hasta un quiebro marcado en (566, 268), y desde ahí la tela cae más recta. El borde derecho del manto está entre 5 y 16 px demasiado fuera (filas 245-450) y la manga izquierda, entre 13 y 17 px en las filas 360-450.
- **Dónde:** `ropa.py`: `CAIDA` (columnas del manto), `PLIEGUES_MANTO` y los tubos de las mangas en `tunica()`. El brazo queda debajo: si al estrechar asoma piel o túnica, estrecha también la manga tapada o ajusta `ctrl codo.L`, sin mover la mano.
- **Listo cuando:** los bordes estén a ±5 px en todas las filas que mide `medir_diferencias.py` y se vean la banda doblada y el quiebro en la silueta.

### 6. Líneas de tinta que no se ven

- **Fallo:** 168 de los 861 puntos de línea del manto y 29 de los 350 de la túnica quedan bajo el grosor de la tela. Faltan líneas en el paño de la cadera y en el hombro, por ejemplo en (565, 268), (540, 295) y (526, 346).
- **Dónde:** `ropa.tinta_en` y `ropa.tira_tinta`, parámetro `sal`; se calcula antes de que `jesus.prenda` dé grosor a la tela.
- **Listo cuando:** el script cuente menos de 10 puntos hundidos en cada prenda y las líneas no parezcan flotar de perfil.

### 7. Luz y ojos

- En F, la sombra del lado derecho de la cara es una mancha grande, oscura y de corte duro. En el dibujo es más clara y ocupa menos: sien, hueco de la mejilla y lado de la nariz. Mide los dos tonos y ajusta `AJ_PIEL` en `cabeza.py`; el sol de `jesus.py` afecta también a la ropa.
- El blanco del ojo sale crema con sombra azulada; en el dibujo es casi blanco con sombra gris (`cabeza.material_ojo`).

### 8. Si queda tiempo

- El borde de la barba tiene una línea negra dentada; en el dibujo son pelos cortos sin contorno.
- Las suelas de las sandalias son más gruesas que en el dibujo y faltan las uñas de los pies.

## Forma de trabajar

Haz una corrección cada vez: cambia, reconstruye, mide y mira la zona ampliada junto al dibujo antes de seguir. Si un cambio mejora una vista y empeora otra, no lo des por bueno. Si no llegas a un objetivo, deja el mejor resultado y di cuánto falta; no relajes las comprobaciones para que pasen.

## Comprobación final

- `./construir.sh` termina con `RESULTADO todo bien`, sin líneas `MAL`.
- La silueta de la cabeza no baja de F 93,7 %, A 95,6 % y B 95,2 %.
- Has mirado a tamaño completo `jesus_v3_comparacion.jpg` y `jesus_v3_hoja.jpg`: frente, tres cuartos, perfil, espalda, saludo y las seis expresiones. Presta atención al perfil: la nariz no debe quedar chata.
- `Jesus_anime_v2.blend` y las salidas de la v1 siguen iguales (compara su suma `sha256sum` de antes y de después).
- `README.md` y la sección «Tema anime» de `../CLAUDE.md` describen la v3.

## Entrega

Un resumen corto en español con una tabla (corrección, medida antes, medida después, objetivo), lo que no se consiguió y la ruta de `jesus_v3_comparacion.jpg`.
