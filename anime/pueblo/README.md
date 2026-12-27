# Pescador y hombres del pueblo

Personajes 3D con acabado de dibujo anime a tinta (EEVEE), pedidos el 2026-12-26 a partir de la hoja «FISHERMAN – TURNAROUND» del usuario. Comparten un cuerpo robusto, un esqueleto, unas prendas y unas poses. Cada personaje es una ficha JSON. **Pendiente de su visto bueno.**

| Archivo | Qué es |
|---|---|
| `Pescador.blend` | El de la hoja, con red, remos y banco |
| `Pastor.blend` | Mayor, pelo y barba canos; cabeza calcada de `referencia/pastor_cabeza.jpeg` |
| `Campesino.blend` | Joven, sin barba y descalzo; cabeza calcada de `referencia/campesino_cabeza.jpeg` |
| `pescador_comparacion.jpg`, `cabezas_comparacion.jpg` | Hojas del usuario frente al modelo |
| `pescador_hoja.jpg`, `pastor_hoja.jpg`, `campesino_hoja.jpg` | Vistas, cara y gestos |
| `pescador_poses.jpg`, `pescador_faenas.jpg`, `reutilizacion.jpg` | Poses y caminata, red y remo, y los tres juntos |

## Usarlo

- **En otra escena:** añade la colección con el nombre del personaje (está marcada como asset). Dentro va una colección por pieza: `Cabeza`, `Pelo`, `Cuerpo`, `Túnica`, `Faja`, `Calzón` y `Sandalias`. Para quitar una prenda, oculta su colección. La red, los remos y el banco van aparte, en `Utensilios`.
- **Poses:** 14 en la biblioteca (`Lámina`, `De pie`, `Saludar`, `Señalar`, `Mano en la faja`, `Echar la red: impulso`, `Echar la red`, `Recoger la red`, `Sentado`, `Remando: delante`, `Remando: atrás`, `Rezar de rodillas`, `Remendar la red`, `Agachado`) y 4 animaciones: `Caminar`, `Remar`, `Recoger la red (ciclo)` y `Echar la red (lance)`.
- **Desde un script:** `import papel, faenas` y `faenas.poner(esqueleto, "Sentado", media_sonrisa=1)`. También `caminar`, `remar`, `recoger` y `echar`.
- **Cara:** propiedades del hueso `cabeza` (`parpadeo`, `boca_A`, `sonrisa`, `cejas_arriba`, `mirada_x`…).
- **Falda y mangas:** al sentarse, arrodillarse, agacharse o alzar los brazos cambian de forma con las propiedades `caida …` del hueso `raiz`. Las poses ya las llevan.
- **Suelo:** está en z = 0. El personaje calzado lleva `delta_location.z` = 10,4 mm, lo que mide la suela.

## Hacer otro personaje

Copia una ficha de `fichas/` y constrúyela:

```bash
blender -b --factory-startup -P aldeano.py -- --ficha fichas/nuevo.json --blend Nuevo.blend
```

| Campo | Valores |
|---|---|
| `cara` | `pescador` o `pastor` (`rostros.py`; otra se saca con `RO.variante`) |
| `peinado` | `rizado`, `corto`, `revuelto` o `calvo` (`rizos.py`) |
| `barba` | `true` o `false` |
| `dibujo` | Opcional: hoja de cabeza que lleva pintada (`pastor` o `campesino`). Los colores los sigue poniendo la ficha |
| `colores` | Nombres de la gama; los del pueblo, en `colores_pueblo.py` |
| `sin` | Piezas que no lleva: `Sandalias`, `Faja`, `Cordón`… |
| `escote_roto`, `trama` | Opcionales: escote deshilachado y cuánto se nota el tejido |

**Con una hoja de cabeza nueva** (cuatro vistas en fila: frente, tres cuartos, perfil y espalda):

1. Guárdala en `referencia/<nombre>_cabeza.jpeg` y construye la ficha sin `dibujo`.
2. `blender -b --factory-startup X.blend -P cabeza_vistas.py -- <nombre> T`
3. `python3 -I calco_cabeza.py <nombre> T`. La diferencia que imprime debe quedar por debajo de 0,05. En `separar` hay dos maneras de distinguir pelo y piel: por gris (canas) o por oscuro.
4. Añade sus colores a `HOJAS` en `dibujo_cabeza.py` y pon `"dibujo": "<nombre>"` en la ficha.

Funciona si la hoja está dibujada sobre un render del modelo, como las dos que hay: el registro solo mueve y escala.

## Construir

`./construir.sh` construye los tres, los mide y monta las láminas. `./construir.sh caidas` simula antes la tela; solo hace falta si cambian la túnica, el cuerpo o las poses. Con `SAL=/otra/carpeta` deja una copia aparte.

| Script | Qué hace |
|---|---|
| `papel.py` | Escala de la hoja y cámaras. Se importa siempre el primero |
| `calcado.py`, `calco_cabeza.py`, `cabeza_vistas.py` | Separan las hojas en tono, tinta y material |
| `cuerpo_robusto.py`, `prendas.py`, `sandalias.py` | Cuerpo y ropa |
| `rostros.py`, `rizos.py`, `cabezas.py`, `dibujo_cabeza.py` | Cara, pelo y barba, y el dibujo de la hoja sobre ellos |
| `pintura.py`, `colores_pueblo.py` | Pintado de la ropa y la piel, y colores |
| `faenas.py`, `caidas.py`, `utensilios.py` | Poses y animaciones, tela y utensilios |
| `aldeano.py` | Monta un personaje por su ficha |
| `hoja_aldeano.py`, `comprobar_aldeano.py` | Láminas y medidas |

Usa módulos de `anime/personajes/` y `anime/`, y no los cambia.

## Límites

- La cara del pescador sale del recuadro pequeño de su hoja y tiene menos dibujo que las otras dos. Con una hoja de cabeza como las del pastor y el campesino llegaría al mismo detalle.
- El dibujo de la cabeza se proyecta de frente, de perfil y de espalda. Entre una vista y otra, en las sienes, la tinta se suaviza; vista desde arriba, la coronilla sale estirada.
- El perfil es el mismo en los dos lados, en espejo.
- Las manos no llevan dibujados los nudillos.
- La falda tiene forma para las poses de la biblioteca. Una pose muy distinta puede necesitar otra simulación (`FORMAS` en `caidas.py`).
