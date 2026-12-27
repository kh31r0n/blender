# Plan: pintar las líneas de detalle y la luz de Jesús (tema anime)

Este plan es para una IA con terminal en este equipo que además pueda ver imágenes. Trabaja en `~/blender/anime` y responde siempre en español.

La v3 (`PROMPT_correcciones_v3.md`) ya está terminada. Antes de empezar, asegúrate de que nadie más esté editando los scripts. Este trabajo sale como v4.

## Estado (actualizado el 2026-12-26)

- **Etapas 0 a 5:** hechas en `v4` (sobre la cabeza vieja) y parcialmente trasladadas a `v6` (`capas/pintar_ropa.py`).
- **Etapas 6 a 10 (v7, siguiendo `PROMPT_pintado_6_a_10.md`):** completadas en `Jesus_anime_v7.blend` a partir de `Jesus_anime_v5.blend`, sin mover ningún vértice ni tocar la cabeza aprobada. Incluye las 24 láminas en `construido/laminas_v7/` (túnica y manto en las 4 vistas sin manchas flotantes ni franjas regulares en la espalda, manos/antebrazos/pies respetando `Uñas.L/R` y la palma en «Saludo», cuerda con hebras en las borlas, correas con pespunte vectorial y suela con línea en el canto), `medidas/medir_pintado.py`, `capas/construir_pintado.sh`, `jesus_v7_hoja.jpg`, `jesus_v7_comparacion.jpg`, `jesus_v7_pintado.jpg` y `jesus_v7_giro.jpg`. **Pendiente del visto bueno del usuario.**
- Todas las verificaciones (`comprobar_union.py` en sus cinco partes, `medir_pintado.py`, giro de 24 ángulos, cuatro soles, `capas/aprobados.sha256` y reconstrucción de la v6) pasan. Aviso de rendimiento: `1,438 s/img` en la v7 frente a `0,606 s/img` en la v5 (`2,37×`).

## Lo que decidió el usuario

| Tema | Decisión |
|---|---|
| Técnica | Texturas pintadas pegadas al modelo; el contorno sigue siendo geometría. Vale para imagen fija y vídeo |
| Alcance | Solo Jesús: cara, pelo, manos, túnica, manto, cuerda y sandalias |
| Luz | Mixta: pliegues y brillos del pelo pintados fijos; la sombra grande de cara y cuerpo sigue al sol de la escena |
| Detalle | La misma cantidad y grosor de línea que sus dos imágenes (`referencia/`) |

## El método: láminas

En vez de desplegar la malla, se pintan **láminas planas vistas desde una cámara conocida** y cada vértice guarda qué punto de la lámina le toca. Como la lámina va fija a la malla, las líneas no parpadean ni resbalan al moverse el personaje.

Ya está probado con la v2: mira `pintado/prueba/prueba.jpg` y los cuatro scripts de esa carpeta (cada uno explica su uso en la cabecera). La prueba aguanta el giro a ±32° y el cambio de sol. Es una demostración: reutiliza la idea, no el código tal cual.

**Cada lámina guarda máscaras, no colores.** El sombreador pone los colores de la gama; por eso la luz puede ser mixta.

| Canal | Contenido |
|---|---|
| R | Tinta |
| G | Sombra pintada |
| B | Brillo |
| A | Cobertura: 1 donde la lámina tiene información; 0 donde manda el material actual |

| Láminas | Cámara | Origen |
|---|---|---|
| Ropa, piel del cuerpo, cuerda y sandalias: frente | La de `jesus_cuerpo.jpg` (`ropa.ver`; 864 × 1152 px) | Calco del dibujo |
| Lo mismo: espalda, lado izquierdo y lado derecho | Ortográficas, a 1,66 mm por píxel | Las diseñas tú, no hay dibujo |
| Pelo y piel de la cabeza: F, A y B | Las de `medidas/cara.json` (`resolver_cara.giro`; 1617 × 608 px) | Calco de la lámina de tres vistas |
| Pelo: nuca | Ortográfica | La diseñas tú |

Una lámina por prenda y vista, en PNG de 8 bits y espacio *Non-Color*, a 4 veces el tamaño del dibujo.

**Mezcla de luz**, de abajo arriba. `luz` es la salida `Luz` del grupo «Anime: figura»:

1. Base: `Sol` con luz, `Medio` sin luz.
2. Brillo (B): pasa a `Claro`, solo donde hay luz.
3. Sombra pintada (G): baja un tono, a `Medio` con luz y a `Sombra` sin luz.
4. Trama de la tela: multiplica lo anterior. En la prueba se perdió; hay que conservarla.
5. Tinta (R): «Tinta sepia», igual con sol y en sombra.

**Qué sigue siendo geometría:** contorno, ojos, pestañas, párpados, cejas, boca y los trazos de la cara (`cabeza.TRAZOS`). Se mueven con las expresiones o ya salen nítidos. Las cintas «Tinta del manto», «Tinta de la túnica» y «Tinta del cuello» se retiran solo donde una lámina las sustituya.

## Reglas

- Trabaja sin interfaz (`blender -b`) y corrige los scripts, no el `.blend` a mano: todo sale de `./construir.sh`.
- Antes de tocar nada, copia `*.py`, `construir.sh` y `medidas/` a `v3/`. No sobrescribas ninguna salida ni carpeta anterior (`v1/`, `v2/`, `valle/`, `templo/`, `referencia/`, `pintado/prueba/`).
- El código nuevo va en `pintado/`. En `tema_anime.py` solo añade funciones: otros escenarios usan las que ya hay.
- Solo colores de `../materiales/paletas/gama.py`. Si falta uno, mídelo en el dibujo y añádelo sin cambiar los demás, con copia previa de `Paleta_pintada.blend`.
- Usa lo instalado: NumPy, Pillow y pycairo en el Python del sistema. No hay SciPy, OpenCV ni scikit-image.
- Quedan fuera: escenas, poses nuevas, vídeos, la conexión con el agente de cómic y cualquier servicio de pago. No hagas commits ni publiques nada.

## Etapas

Termina cada una con su comprobación antes de pasar a la siguiente.

### 0. Partir de la v3 terminada

La v3 quedó cerrada el 2026-12-26 a las 11:53: `./construir.sh` acaba en «RESULTADO todo bien» y las dos láminas corresponden al `.blend`. Los seis restos de la revisión están corregidos. Antes de pintar:

- Ejecuta `./construir.sh` y `medidas/medir_diferencias.py`, y guarda los números: son la base para comprobar que la pintura no mueve nada.
- No deshagas estos arreglos al tocar los scripts; el README explica cada uno («Ajustes y comprobaciones de la v3»).
- La manga en «Saludo» queda en 24,4 mm con un límite de 25: hay poco margen. Si cambias la malla o los pesos de la túnica, vuelve a comprobarlo.

### 1. Proyección (`pintado/laminas.py`)

- Guarda en cada malla un mapa UV por vista y un peso por vista. Calcula las posiciones en la pose «Con el manto» (las de `construido/ropa_v3.npz`), no en reposo.
- El peso depende de hacia dónde mira la superficie y de si se ve desde esa cámara. Reparte las vistas con transición suave y sin zonas vacías.
- Usa normales suavizadas para el peso. En el pelo, usa la dirección desde el centro de la cabeza: las normales de los mechones cambian demasiado.
- **Comprobación:** proyecta una lámina de cuadrícula con cruces cada 50 px. Desde la cámara del dibujo, cada cruz debe caer a ±1 px de su sitio.

### 2. Encaje del dibujo con el modelo

- El dibujo y el modelo no coinciden del todo, y eso duplica líneas. La punta de la V del cuello sigue en la v3 unos 10 px a la derecha y 8 por encima de la del dibujo. El manto ya está a 3 px o menos y la manga, a 5.
- Marca parejas de puntos (dibujo y modelo) en cuello, V, hombros, mangas, puños, cíngulo, bordes del manto y bajo. Deforma con ellas las UV de forma suave.
- Si un punto se separa más de 8 px, corrige la malla en `ropa.py` en vez de estirar el dibujo.
- **Comprobación:** los bordes de cada prenda quedan a ±2 px del dibujo ya encajado.

### 3. Calco del frente, prenda a prenda

- Separa las prendas en el dibujo por color y a mano donde se confundan. En la lámina de una prenda **no puede quedar nada de otra**: en la prueba salieron dedos dibujados en la túnica, hacia (432, 452), y rastros de la cuerda y del borde del manto.
- Quita también las líneas de silueta: ya las pone la geometría.
- Completa a mano lo que el dibujo tapa (túnica bajo la mano, el manto y la cuerda) continuando los pliegues vecinos. Esas zonas se ven al girar o en «Saludo».
- Umbrales de luminancia que funcionaron: túnica, sol ≈ 205 y sombra ≈ 150; manto, 115 y 70; pelo, sombra < 52-72 y brillo > 102-122.
- **Comprobación:** mira cada lámina sola, a tamaño completo.

### 4. Entintado limpio

- El dibujo es pequeño y, ampliado, la línea sale borrosa. Vuelve a trazarla: esqueleto de la máscara de tinta (Zhang-Suen en NumPy), curvas suavizadas y grosor medido a cada paso, dibujadas con pycairo a 4×.
- Acaba los trazos en punta. Elimina los de menos de 6 px y une los que se cortan por menos de 3.
- Las sombras y los brillos, como formas cerradas con borde limpio. Deja degradado solo donde el dibujo lo tiene.
- **Comprobación:** superpuesto al dibujo, el 90 % de la tinta está a 2 px o menos, y no falta ningún pliegue principal.

### 5. Brillos y mechas del pelo

- Calca F, A y B y mézclalas por dirección. Donde dos vistas pinten líneas distintas en el mismo sitio, deja mandar a una: en la prueba salió una maraña en la sien.
- El brillo del dibujo ronda RGB (170, 121, 91). Comprueba si el tono `Claro` de «Castaño» llega; si no, añade el color medido.
- El brillo no debe aparecer en el lado en sombra. En la nuca, continúa el mismo ritmo de mechas.
- Si la v3 no resolvió las manchas junto a las orejas, corrígelas en la malla antes de pintar.

**Pausa: enseña al usuario el frente de la ropa y el pelo, junto a su imagen, y espera su visto bueno antes de seguir.**

### 6. Piel

- En la cara, pinta fijo solo lo que no depende del sol: cuenca de los ojos, bajo la nariz, bajo el labio, hueco de la mejilla y un rubor leve. La sombra grande de un lado de la cara la pone el sol.
- Deja fuera (canal A a 0) ojos, cejas, boca y barba.
- Cuello, manos y pies: tendones, nudillos, pliegues de los dedos y uñas.
- **Comprobación:** las 14 expresiones, sin sombras ni líneas que se queden atrás.

### 7. Espalda y lados

- Exporta del modelo una guía de cada vista con volumen y líneas actuales, y pinta encima con el mismo lenguaje: pliegues largos en la espalda del manto y curvas en la cadera.
- Los pliegues que cruzan de una vista a otra tienen que continuar. Empieza por esos.
- Punto difícil: la cadera derecha del personaje. En la prueba quedaron óvalos sin sentido donde se junta lo pintado con lo calculado.
- **Comprobación:** 24 imágenes girando 15° cada vez, sin costuras, saltos de tono ni texturas estiradas.

### 8. Cuerda y sandalias

- Sombra entre los cabos de la cuerda, hebras en las borlas, borde y costura en las correas, y suela con línea de canto.

### 9. Ajuste de la luz

- Renderiza con cuatro soles: el de `jesus.py`, desde el otro lado, de frente y alto, y a contraluz.
- Una sombra pintada y otra del sol en el mismo sitio no deben bajar más de un tono. Los pliegues tienen que leerse también en el lado oscuro.
- Añade en el hueso `raiz` tres controles: `tinta`, `sombra_pintada` y `brillo_pintado`, de 0 a 1.

### 10. Integración

- `construir.sh` genera láminas, `Jesus_anime_v4.blend` (con las láminas empaquetadas), `jesus_v4_hoja.jpg` y `jesus_v4_comparacion.jpg`.
- Escribe `medidas/medir_pintado.py` con las medidas de abajo y añádelo a `comprobar.py`.
- Actualiza `README.md` y la sección «Tema anime» de `../CLAUDE.md`.

## Cuándo está terminado

| Qué | Objetivo |
|---|---|
| Cuadrícula de prueba | Error de 1 px o menos |
| Tinta del render frente a la del dibujo, dentro de cada prenda | Mediana ≤ 2 px; 90 % ≤ 5 px |
| Restos de otras prendas en una lámina | Ninguno, mirado prenda a prenda |
| Luminancia por zona frente al dibujo (pecho, manga, falda, manto, pelo, frente) | ±8 |
| Giro completo, 24 imágenes | Sin costuras ni saltos |
| Cuatro soles | Volumen legible y sin sombras dobles |
| «Con el manto», «Saludo» y 14 expresiones | Nada resbala ni queda atrás |
| `comprobar.py` | `RESULTADO todo bien`, sin rebajar sus límites |
| Tiempo de render por imagen | Medido antes y después; si pasa de 1,5 veces, avisa |
| Versiones anteriores | Misma suma `sha256sum` que al empezar |

Los números no bastan: amplía cada zona y mírala junto al dibujo antes de darla por buena. Si no llegas a un objetivo, entrega lo mejor que tengas y di cuánto falta.

## Entrega

Un resumen corto en español: qué se pintó, una tabla con las medidas y sus objetivos, lo que no se consiguió y la ruta de `jesus_v4_comparacion.jpg`.
