# Tema anime (EEVEE)

[Estado del proyecto](ESTADO.md) · [Catálogo de 57 vistas](CAMARAS.md) · [Montaje de 21:13 a 23:34](tramo_2113/README.md)

Personajes 3D con acabado de ilustración anime a tinta: sombras planas, contorno oscuro, líneas de pliegue, trama de tela y los colores de la Paleta pintada (`../materiales/paletas/gama.py`). La versión 3 de Jesús ajusta el modelo a los dos dibujos de `referencia/`, con prioridad en las proporciones de la cara.

[Ver la comparación](jesus_v3_comparacion.jpg) · [Abrir la hoja del personaje](jesus_v3_hoja.jpg) · [Consultar las medidas, los cambios y los límites de la v3](v3/README.md)

| Salida | Qué es |
|---|---|
| `Jesus_anime_v3.blend` | Jesús con esqueleto, expresiones y dos poses. La colección «Jesús» y las poses están marcadas como assets |
| `jesus_v3_comparacion.jpg` | Las dos imágenes de referencia junto al modelo, con las mismas cámaras |
| `jesus_v3_hoja.jpg` | Hoja de modelo: vistas, seis expresiones y colores |
| `Jesus_anime_v5.blend`, `jesus_v5_hoja.jpg`, `jesus_v5_comparacion.jpg` | **Jesús completo con la cabeza nueva** (2026-12-26): la cabeza aprobada sobre el cuerpo y la ropa de la v3. Pendiente del visto bueno del usuario; ver «Unir la cabeza al cuerpo» |
| `Jesus_cabeza_v2.blend`, `jesus_cabeza_v2_comparacion.jpg`, `jesus_cabeza_v2_antes_y_ahora.jpg` | Busto con pelo, barba y cejas en piezas separadas, con el pelo más bajo sobre la frente. Aprobado por el usuario el 2026-12-26: no lo cambies; ver «Cabeza por capas» |
| `Jesus_cabeza.blend`, `jesus_cabeza_comparacion.jpg` | Versión anterior, con la frente como en el dibujo. Se conserva |
| `Jesus_calvo.blend`, `jesus_calvo_comparacion.jpg` | Busto calvo, aprobado por el usuario el 2026-12-26. Es la base de `Jesus_cabeza.blend`: no lo cambies |
| `Jesus_anime_v7.blend`, `jesus_v7_hoja.jpg`, `jesus_v7_comparacion.jpg`, `jesus_v7_pintado.jpg`, `jesus_v7_giro.jpg` | **Jesús completo pintado** (2026-12-26): la v5 con las 24 láminas de `construido/laminas_v7/` (túnica y manto en las 4 vistas, manos y pies, cuerda y sandalias), sin tocar la cabeza ni la geometría. Pendiente del visto bueno del usuario; ver «Pintar la ropa y el cuerpo (v7)» |
| `Jesus_anime_v6.blend`, `jesus_v6_hoja.jpg`, `jesus_v6_comparacion.jpg`, `jesus_v6_pintado.jpg` | La v5 con las sombras y los brillos pintados de la túnica y el manto (2026-12-26). Pendiente del visto bueno del usuario |
| `Jesus_anime_v4.blend`, `jesus_v4_*.jpg`, `pintado/` | Versión 4 (pintado): etapas 0 a 5 de 10 de `PLAN_pintado.md`. El `.blend` lleva la cabeza vieja y no incluye las láminas; para seguir, parte de la v6 |
| `Jesus_anime_v2.blend`, `jesus_v2_comparacion.jpg`, `jesus_v2_hoja.jpg` | Versión 2 conservada. La copia de sus scripts y medidas está en `v2/` |
| `Jesus_anime.blend`, `Jesus_lago.blend`, `jesus_lago.png`, `jesus_hoja.jpg`, `jesus_comparacion.jpg` | Versión 1: otro diseño, con la escena del lago y la pose «Agachado». Sus scripts están en `v1/` |

> **Valle:** la única versión vigente es [Valle_del_olivo.blend](valle/Valle_del_olivo.blend); las versiones por etapas están en [valle/legacy/](valle/legacy/LEEME.md).

## Escenarios

- [Valle del olivo con carpintería](valle/legacy/Valle_del_olivo_carpinteria.blend) reúne 28 escenas. La [guía del valle](valle/README.md) distingue el decorado ampliado de las variantes con Jesús o con la higuera.
- [Jerusalén con olivar](templo/interiores/Jerusalen_olivar.blend) reúne 29 escenas. Consulta la [guía del templo](templo/README.md) y la [guía del olivar oriental](templo/interiores/OLIVAR.md).
- [Escenarios del tramo 21:13–23:34](tramo_2113/Escenarios_v2.blend) contiene 37 cámaras en una línea de tiempo. [Índice por fotograma](tramo_2113/fotogramas.csv)

Los decorados usan `tema_anime.py`. Conserva sus funciones al modificar el tema.

## Otros personajes

**[Personajes de traje](personajes/README.md)**: el antagonista (`personajes/Antagonista.blend`) y las piezas para montar otros hombres del mismo físico con una ficha. Pendiente del visto bueno del usuario.

**[María y mujeres](mujeres/README.md)**: María, la madre de Jesús (`mujeres/Maria.blend`), con y sin manto, con poses, expresiones y caminata, y la base para montar otras mujeres con una ficha. Pendiente del visto bueno del usuario.

## Usar a Jesús

1. Abre `Jesus_anime_v3.blend`, o añade la carpeta `~/blender/anime` como biblioteca de assets y arrastra la colección «Jesús».
2. **Pose:** selecciona el esqueleto y entra en *Pose Mode*. «Con el manto» (la de la imagen) y «Saludo» están en el Asset Browser.
3. **Expresión:** selecciona el hueso `cabeza`; los controles salen en la barra lateral (*N > Item > Properties*).
4. **Manos y pies:** en el hueso `raiz`, pon `ik_brazo_L`, `ik_pierna_R`… a 1 y mueve los huesos `ctrl mano`, `ctrl codo`, `ctrl pie` y `ctrl rodilla`.

| Expresión | Propiedades del hueso `cabeza` |
|---|---|
| Ojos | `parpadeo`, `ojos_alegres`, `ojos_abiertos`, `mirada_x`, `mirada_y` |
| Cejas | `cejas_arriba`, `cejas_compasion`, `cejas_firmes` |
| Boca | `sonrisa`, `tristeza`, `boca_A`, `boca_E`, `boca_O`, `boca_U` |

Desde un script: `import jesus as J; J.poner(r, "Con el manto", sonrisa=.5, mirada_x=-.4)`.

**Ajustes de la escena:** motor EEVEE, vista en `Standard`, un sol de fuerza 3,75 y el mundo sin luz (lo pone `tema_anime.render`). En Cycles no funciona, porque el corte de luz usa *Shader to RGB*.

**Límites:** la ropa está modelada en la pose «Con el manto». El brazo derecho se mueve libre; el izquierdo sujeta el manto, y si lo mueves mucho el manto se estira. Sentarse, arrodillarse o caminar necesita otra forma de la ropa, que está por hacer.

## Construir

```
cd ~/blender/anime
./construir.sh v3                             # personaje, hoja, comparación y comprobaciones de la v3
SAL=/tmp/prueba-jesus ./construir.sh v3       # reconstrucción aparte, incluidos los intermedios
blender -b --factory-startup -P medidas/medir_diferencias.py
blender -b --factory-startup -P medidas/comparar_cara.py -- /tmp/cara_v3.png F,A,B --blend Jesus_anime_v3.blend
blender -b --factory-startup Jesus_anime_v3.blend -P medidas/comparar_cuerpo.py -- /tmp/mano_v3.png --zona 390,410,200,130 --esc 4
SAL=/otra/carpeta v1/construir.sh             # la versión 1; sin SAL escribe aquí
```

Usa el argumento `v3` para reconstruir la versión de esta hoja. El constructor ejecuta los scripts de `v3/` en una carpeta temporal con acceso a las referencias, la malla base y los materiales compartidos. Sin argumentos, `./construir.sh` sigue ejecutando la v4 en desarrollo. La [guía de la v3](v3/README.md#cómo-comprobar-un-cambio) explica cómo medir una copia generada con `SAL`.

Para retocar la v3, busca los archivos de la tabla dentro de [v3/](v3/). Los scripts de la raíz de `anime/` incluyen cambios posteriores de la v4.

| Archivo | Qué hace |
|---|---|
| `medidas/resolver_cara.py` | Saca de la lámina de tres vistas los puntos de la cara en 3D y la cámara de cada vista (`cara.json`) |
| `medidas/medir_colores.py` | Mide los colores de las imágenes (`colores.json`) |
| `medidas/comparar_cara.py`, `comparar_cuerpo.py` | Dibujo, 3D y contornos del dibujo encima del 3D. Es la prueba para retocar el diseño |
| `medidas/medir_diferencias.py` | Nariz y mejilla en tres cuartos, bordes de la ropa y tinta hundida. También mide el brillo del pelo y la mejilla en los renders frontales |
| `tema_anime.py` | Materiales (`figura`, `tela`, `plano`), línea, sol y ajustes de render |
| `cuerpo.py` | Cuerpo sin cabeza, 60 huesos con dedos, pesos, IK y anchura de hombros |
| `cabeza.py` | Cráneo por perfiles, rasgos con claves de forma, barba, patillas, orejas y pelo por mechones |
| `ropa.py` | Túnica, manto, cíngulo y líneas de tinta, sobre los píxeles de la imagen |
| `poses.py` | Las poses, en números |
| `jesus.py` | Junta todo, hace las sandalias y guarda el `.blend` |
| `hoja.py`, `comprobar.py` | Láminas y comprobaciones |

## Cabeza por capas (`capas/`)

La cabeza nueva se hace por piezas: primero el busto calvo y después el pelo, la barba y las cejas. Referencias en `referencia/`: `capa_calva.jpg`, `capa_pelo.jpg`, `perfil_y_espalda.jpg` y `espalda_tres_cuartos.jpg`. Las dos primeras encajan al píxel con las cámaras de `medidas/cara.json`.

`./capas/construir.sh` (unos 20 segundos) genera `construido/calva.npz`, `Jesus_calvo.blend` y `jesus_calvo_comparacion.jpg`:

| Script | Qué hace |
|---|---|
| `contornos.py` | Saca los contornos de los dibujos (`contornos.json`). Solo hace falta si cambia una referencia |
| `calva.py` | Deforma la malla anatómica hasta que sus contornos caen sobre los dibujos (frente, dos tres cuartos y perfil) |
| `laminas.py` | Separa cada dibujo en tono de piel y tinta (`laminas/`) |
| `pintar.py` | Proyecta el tono y la tinta sobre la malla y añade ojos, boca, contorno y el hueso `cabeza` |
| `hoja.py` | Lámina de comparación |

- **Error medio del contorno** (píxeles del dibujo, de 0,6 mm): 1,3 de frente, 0,9 en los tres cuartos y 1,0 de perfil.
- **Los dibujos no coinciden entre sí:** la coronilla del frente está 9,4 px más baja que la de los tres cuartos, y las orejas difieren unos 7 px. El modelo reparte la diferencia de la coronilla a medias.
- **Hombros:** solo se ajustan de frente. En los tres cuartos, el hombro lejano del dibujo cae antes que el del modelo.
- **Luz:** el tono pintado es el del dibujo con su sol. Con otro sol, cambia lo que diga el nodo «Luz viva» del material (1 por defecto, 0 = fijo).
- **En el busto suelto** la mandíbula no baja al abrir la boca. En `Jesus_anime_v5.blend`, sí.

### Pelo, barba y cejas

`./capas/construir_pelo.sh` (unos 50 segundos) lee `Jesus_calvo.blend` sin tocarlo y genera `construido/melena.npz`, `Jesus_cabeza_v2.blend` y `jesus_cabeza_v2_comparacion.jpg` (siete vistas). Con `SAL=/otra/carpeta` deja una copia aparte.

| Script | Qué hace |
|---|---|
| `vistas.py` | Las siete vistas dibujadas y sus cámaras |
| `laminas_pelo.py` | Separa los dibujos del pelo en tono, tinta y distancia a los bordes (`laminas/pelo_*.png`) |
| `melena.py` | Ajusta la superficie del pelo a los contornos de todas las vistas |
| `peinar.py` | Mechones sueltos: tablas `DELANTE`, `LADO` y `DETRAS`, en píxeles del dibujo |
| `barba.py` | Barba, bigote y cejas, recortadas con las máscaras de los dibujos |
| `pelo.py` | Monta las piezas, las pinta y las cuelga de `Control` |
| `hoja_pelo.py` | Lámina de comparación |

- **Piezas:** `Melena`, `Mechones`, `Pelo de debajo`, `Barba`, `Ceja.R` y `Ceja.L`. Las cejas obedecen a `cejas_arriba`, `cejas_compasion` y `cejas_firmes` del hueso `cabeza`.
- **Frente:** la propiedad `pelo_en_frente` del hueso `cabeza` baja el pelo sobre la frente (0 = como en el dibujo, 1 = valor actual, 1,5 = máximo). Es una clave de forma de `Melena`, `Mechones` y `Pelo de debajo`; la cara no cambia. Las medidas están en `BAJA` y `CIERRA`, y la función es `tapa_frente`, en `pelo.py`. A 0 sale idéntico a `Jesus_cabeza.blend`.
- **Mover el busto:** todo cuelga del objeto `Control`. Girar el hueso `cabeza` no mueve nada: solo guarda las expresiones.
- **Error medio del contorno de la melena** (px del dibujo, con `pelo_en_frente` a 0): 1,6 de frente, 1,0 y 1,2 en los tres cuartos, 1,7 de espaldas, 4,4 y 3,4 en los tres cuartos de espalda y 3,6 de perfil. La barba queda a 0,9 de frente, 1,7 y 1,3 en los tres cuartos y 8,0 de perfil.
- **Los dibujos no coinciden entre sí:** la raya está unos 2 cm más atrás en el perfil que en los tres cuartos, y las puntas de atrás tienen distinto largo en cada hoja. Mandan el frente y sus tres cuartos.
- **Diferencias que quedan:** en los tres cuartos de espalda el pelo tapa unas tres cuartas partes de la mitad baja de la oreja (en el dibujo se ve entera), y de perfil la barba es más redonda y las puntas de atrás se abren menos.

### Unir la cabeza al cuerpo

`./capas/construir_union.sh` (unos 25 segundos) lee `Jesus_cabeza_v2.blend` y `Jesus_anime_v3.blend` sin tocarlos y genera `Jesus_anime_v5.blend`, sus dos láminas y las comprobaciones. Con `SAL=/otra/carpeta` deja una copia aparte.

| Script | Qué hace |
|---|---|
| `unir.py` | Quita la cabeza de la v3, cuelga la nueva del hueso `cabeza` y une cuello, escote y pelo |
| `comprobar_union.py` | Compara la cabeza con la aprobada y el cuerpo con la v3, y busca cruces y huecos en seis posturas. Partes: `cabeza`, `cuerpo`, `poses1`, `poses2`, `expresiones` |

- **Cabeza:** no se mueve ni se escala; los ojos ya caían en su sitio de la imagen de cuerpo entero. Los controles son los de siempre, en el hueso `cabeza` del esqueleto, más `pelo_en_frente`.
- **Cuello y escote:** son los del busto pintado; los del cuerpo de la v3 quedan ocultos. `amoldar` baja las clavículas 15 mm y los hombros, y mete la piel por dentro de la túnica.
- **Nodo «Cuello»** (Geometry Nodes, en `Busto`, `Melena` y `Mechones`): mezcla el giro de la cabeza con el del cuello y el pecho. No uses un modificador Armature: la pintura elige el dibujo según el espacio del objeto, y por eso el busto cuelga del hueso. Necesita los objetos ocultos `Guía del cuello` y `Guía del pecho`.
- **Mandíbula:** baja con `boca_A`, `boca_E` y `boca_O` (`K.JAW`), con la barba.
- **Túnica:** cambia solo junto al cuello. `ESCOTE` lleva el borde al del dibujo, en píxeles de la imagen, y la orilla sigue solo al pecho: con el peso del brazo se hundía en la piel al saludar.
- **`Sombra de la cabeza`:** volumen que no se ve y solo da sombra a la ropa, porque la cara y el pelo no la proyectan.
- **Probado:** giros de 30° a los lados, 18° hacia abajo y 15° hacia arriba, repartidos entre `cuello` (35 %) y `cabeza` (65 %).
- **Falta:** la ropa y el cuerpo siguen con el acabado de la v3, más plano que la cara pintada.

### Pintar la ropa y el cuerpo (v7)

`./capas/construir_pintado.sh` comprueba `capas/aprobados.sha256`, genera (si faltan) las 24 láminas de `construido/laminas_v7/` (`campos_v7.py`, `mejorar_ropa_frente.py`, `pintar_piel_v7.py`, `pintar_lados_v7.py`, `pintar_accesorios_v7.py`), las proyecta y empaqueta sobre `Jesus_anime_v5.blend` sin mover ningún vértice (`capas/pintar_v7.py`), ejecuta las cinco partes de `capas/comprobar_union.py` y `medidas/medir_pintado.py`, y genera `Jesus_anime_v7.blend`, `jesus_v7_hoja.jpg`, `jesus_v7_comparacion.jpg`, `jesus_v7_pintado.jpg` y `jesus_v7_giro.jpg` (24 ángulos). Admite `SAL=/otra/carpeta`. **Pendiente del visto bueno del usuario.**

- **Controles** (hueso `raiz`): `tinta`, `sombra_pintada` y `brillo_pintado`, los tres a 1 por defecto y activos sobre todas las piezas nuevas.
- **Paleta:** añade «Brillo manto» (`#BA7654`) en `../materiales/paletas/gama.py` (con copia previa `Paleta_pintada_previa_v7.blend`) para los lomos iluminados del manto.
- **Compatibilidad:** `capas/construir_ropa_pintada.sh` (v6) sigue funcionando igual.

### Pintar la ropa (v6)

`./capas/construir_ropa_pintada.sh` lee `Jesus_anime_v5.blend` sin tocarlo, le pone las láminas de la túnica y el manto (`construido/laminas_v4/`) y genera `Jesus_anime_v6.blend`, su hoja, su comparación y las mismas comprobaciones que la v5. No cambia la geometría. Con `SAL=/otra/carpeta` deja una copia aparte.

- **Controles** (hueso `raiz`): `sombra_pintada` y `brillo_pintado`. `tinta` está a 0 porque los pliegues usan las líneas de la v3.
- **Con la tinta de las láminas:** `capas/pintar_ropa.py -- --blend otro.blend --tinta lamina`. `jesus_v6_pintado.jpg` compara las dos.
- **Protección:** el constructor empieza por `sha256sum --check capas/aprobados.sha256`, con las sumas del calvo, la cabeza v2, la v3, la v5, sus láminas y los scripts de `v3/`. Si regeneras alguno a propósito, actualiza su suma.

## Retocar el diseño

- **Cabeza:** se diseña en píxeles del dibujo de frente (`cabeza.mundo` los pasa a metros). Los perfiles están en `ANCHO`, `FRENTE`, `ATRAS` y `NARIZ`; las líneas, en `TRAZOS`; el pelo, en `GUIAS`.
- **Ropa:** `ropa.px(x, y, p)` lleva un píxel de la imagen de cuerpo entero al mundo, a `p` metros por delante del cuerpo. La caída del manto son columnas de puntos (`CAIDA`, `VUELTA`) y los pliegues, líneas del dibujo (`PLIEGUES`, `PLIEGUES_MANTO`) con ancho de sombra, hondura y grosor de tinta.
- **Otro personaje u objeto:** `T.figura("Lana", "Manto teja")`, `T.tela("Lino", "Lino crudo")`, `T.linea(objeto, "Tinta sepia", .0016)` y `T.plano("Trazo", "Tinta sepia", "Sombra")`. Solo colores de la gama.

## Ajustes y comprobaciones de la v3

La punta de la nariz quedó a 0,4 px del dibujo en A y a 0,6 px en B. Las siluetas coincidieron en un 96,8 % de frente, un 96,6 % en A y un 96,8 % en B. La [tabla de resultados](v3/README.md#resultados-frente-a-la-v2) recoge los valores de partida y las tolerancias. Para verificar los originales desde `anime/`, ejecuta `sha256sum --check v3/originales.sha256`.

- La nariz tiene menos relieve y el pómulo gana volumen hacia delante para que se vea la mejilla lejana sin ensanchar la cara de frente. El pelo rodea la oreja, que lleva dos trazos interiores. Los brillos siguen las coordenadas UV de cada mechón. El reflejo bajo los ojos se controla con el atributo `reflejo`.
- Las dos poses comparten el agarre de `poses._AGARRE`. Los cuatro valores de cada dedo son las tres flexiones y el giro lateral de la base, en grados. El pulgar usa la misma convención. Las uñas están proyectadas sobre el pie suavizado en reposo.
- El manto se dobla sobre el hombro y pasa detrás del puño. `ropa.asentar_tinta` ajusta los trazos al relieve después de formar los pliegues. La túnica tiene 3 mm de grosor y el manto 4,2 mm.
- **Axila:** `ropa.pesos_tunica` suaviza los pesos entre manga y tronco solo por encima de la cuerda; más abajo, la túnica tapaba el cíngulo en «Saludo».
- **Hombro y cadera:** `ropa.tunica` suaviza la unión de la manga con el hombro, `ropa.alisar_picos` quita los picos sueltos de la malla y la vuelta del manto ya no se separa de la manga derecha, que la empujaba y dejaba marcas negras.
- **Bordes de la tela:** `jesus.prenda` los marca como arista viva (`sharp_edge`). Sin eso, la luz del canto dibuja dientes en el puño.
- **Pelo:** `jesus.pelo_apoyado` lo apoya primero en la piel y después en la ropa, sin empujar lo que cae dentro del escote. El forro interior no lleva contorno.
- **Cuello:** `jesus.contorno_cuello` afina el contorno del cuerpo arriba del cuello, donde asomaba como rayitas.
- `./construir.sh v3` escribe los intermedios en `construido/cuerpo_v3.blend`, `construido/ropa_v3.npz` y `construido/hoja_v3/`. El registro `comprobacion.log` incluye las pruebas de agarre y silueta. El proceso falla si Blender devuelve un error o aparece una comprobación `MAL`.
- `comprobar.py` verifica que los dedos no crucen la tela con su grosor y que la mano visible quede a 4 px o menos de la caja del dibujo en ambas poses. Para detectar si la manga se estira al saludar, comprueba que las aristas de la túnica midan menos de 25 mm. Los mínimos de coincidencia de silueta son 93,7 % en F, 95,6 % en A y 95,2 % en B.
- `medidas/medir_diferencias.py` mide el percentil 97 de luminancia de la coronilla en los píxeles opacos del render frontal (x de 125 a 429, y de 60 a 163 del dibujo). La muestra de piel va de x 344 a 360 e y 318 a 343. Las tolerancias y referencias están en `PROMPT_correcciones_v3.md`.

## Notas técnicas

- **Cámaras del dibujo:** las tres vistas de la cara son consistentes entre sí (error medio de 1,9 píxeles). La de cuerpo entero está a 1,55 m de alto y 5,8 m de distancia, según las suelas de las sandalias.
- **Ropa sin simulación:** la túnica es un volumen unido con un remallado, y el manto, dos superficies por puntos, separadas de la túnica por fuera. Se guarda en reposo deshaciendo la pose con los pesos (`jesus.desposar`).
- **Sombra de los pliegues:** es un atributo («sombra») que guarda una distancia, con el borde en 0,5; por eso sale limpia aunque la malla sea gruesa. La trama usa «hilo_u» e «hilo_v», en metros.
- Las mangas siguen los brazos. En la axila derecha, `ropa.pesos_tunica` reparte el movimiento entre la manga y el costado. El manto queda libre del movimiento del brazo derecho.
- **Pelo:** no da sombra; la da una superficie lisa que la cámara no ve («Sombra del pelo»). Así los mechones no se manchan entre sí.
- **Piel tapada:** la oculta un modificador Mask (grupo «a la vista»).
- **Cuerpo:** *Human Base Meshes* v1.4.1 de Blender Studio (CC0), en `descargas/human_base_meshes/`.
