# Guía para la IA que siga con los cuentos infantiles de Kontari

Estado al 2026-12-24. Léela entera antes de tocar nada: el proyecto vive en tres repositorios y casi todo sale de tres definiciones, una por libro. Responde siempre en español.

## 1. Qué es y en qué punto está

Una familia elige el libro, un protagonista dibujado en CSS, un cuento (seis ya escritos por libro, o una idea propia con un valor) y un estilo. Recibe un cuento animado con voz, en español o inglés:

- **3 a 6 años:** ocho páginas 4:3 en `anime`, `papel` y `acuarela`, u ocho páginas dobles en `cuaderno`.
- **Amigos gigantes (3 a 6 años):** ocho páginas dobles 2:1 de unas 15 palabras, en la naturaleza y con un animal enorme que elige la familia. Un solo estilo, `hojas`, así que no hay paso de estilo.
- **7 a 10 años:** diez páginas dobles 2:1 de unas 50 palabras, con un dilema de verdad y el texto dentro del dibujo, sobre una zona lisa. Estilos `tinta` (tinta y grafito) y `gouache` (el de un *Heidi* ilustrado que dejó el usuario).

 Leer y compartir es gratis; el PDF y la versión HD se pagan.

| Parte | Estado |
|---|---|
| Dibujo, biblioteca y render local, los tres libros | Hecho y comprobado |
| Texto y voces con Gemini | Hecho y probado con el servicio real. El usuario las escuchó y solo pidió más pausa entre ellas |
| Web, lector, compra simulada y PDF | Hecho y probado en Chrome (escritorio y móvil). Sin probar en Safari ni con una pasarela real |
| Render HD en Google (GPU) | **Probado en Google el 2026-12-24:** OpenGL en la NVIDIA L4, dibujo idéntico al local. Unos 31 s por página: 6 min y 0,11 USD un cuento de 8 páginas, 9 min y 0,16 USD uno de 14 (calculado con 3 páginas por libro). El trabajo definitivo es `cuentos-render` |
| Publicación en kontari.co | **Publicado el 2026-12-24 lo gratuito** (el usuario lo pidió). La venta del PDF y la HD se encendió ese mismo día en Latinoamérica. Revisiones, vuelta atrás y trampas en `docs/KONTARI_CUENTOS.md`. Sin commits en ningún repositorio |

## 2. Lo que decidió el usuario (no lo cambies sin preguntar)

- El dibujo usa siempre la paleta de `materiales/paletas/` y tres estilos: anime pintado, papel recortado y acuarela.
- Los personajes de la interfaz son solo HTML y CSS; los del cuento, de Blender. **Todas las combinaciones están predefinidas en los dos lados** (160 por libro, y por cinco animales en «Amigos gigantes»).
- La enseñanza es cristiana, pero **solo con valores**: nunca se nombra a Dios ni la religión, ni siquiera si la idea lo hace.
- Los pasos, los mínimos. Con todo preseleccionado, un cuento sale con un toque.
- La versión en línea está animada en bucle, con texto y audio: un narrador y una voz por personaje.
- Gratis en línea con límite diario; PDF y HD, de pago. **Los gratis se renderizan en la GPU de su equipo y los pagados en Google.**
- **Cámara quieta.** El 2026-12-23 dijo que el acercar y alejar da mareo: ni zoom ni vaivén de cámara en los bucles.
- **Los dibujos tienen profundidad**, que es la razón de hacerlos en Blender: volumen, sombras entre piezas, sombra en el suelo, aire en lo lejano, fondo desenfocado y un primer término. No los vuelvas a aplanar.
- **Lo que se mueve en el fondo, poco, grande y lento.** Las motas pequeñas y rápidas de antes «parecían moscas».
- **Pausa clara entre voces.** Con 0,38 s le parecía que se pisaban.
- **La edad decide** (2026-12-23): se elige primero y cambia personajes, cuentos y estilos a la vez. No mezcles estilos de una edad con la otra.
- **Los de 7 a 10** se hicieron «menos infantiles, con mayores detalles»: personajes nuevos de 8 a 10 años con las mismas 160 combinaciones, tinta como en *The Night Gardener* de los Fan Brothers, y el gouache de la referencia `~/blender/reference/monsterlab_dinh_phuong_anh`.
- **Amigos gigantes** (2026-12-23, a partir de cinco ilustraciones que dejó en `~/Pictures`): un solo estilo; de 3 a 6 años; doble página; un mundo aparte con seis cuentos propios; la familia elige entre oso, rana, caracol, zorro y gato; **los animales no hablan**, solo hacen sonidos y gestos; de secundarios, mariposa, ratón y pajarito, nunca la abuela ni Nico. Una de las imágenes recuerda a *El libro de la selva*: se tomó la técnica (hojas en capas, pincel seco, claro de luz en el centro), nunca los personajes, porque esto se vende.
- **Los niños siguen las proporciones de sus referencias.** El 2026-12-23 dijo que los de «Amigos gigantes» «se ven algo inquietantes» y dejó ocho ilustraciones en `~/Pictures`. Las medidas están en la sección 6 («Dibujar un niño»); respétalas al añadir peinados, ropa o poses.
- **Una sola familia de dibujo en los tres libros** (2026-12-23, después de ver los niños nuevos de «Amigos gigantes»: «corrige las proporciones de todos los personajes de los libros»). De 3 a 6, el mismo niño que en «Amigos gigantes». De 7 a 10, un niño de 8 a 10 años de casi cuatro cabezas. Los adultos, de la misma familia: cabeza algo grande y rasgos suaves, la abuela bajita y redonda y el panadero ancho.
- **Zonas unicolor limpias para el texto.** El texto va dentro del dibujo, nunca en un recuadro. En el móvil, la zona pasa debajo del dibujo con el mismo color.
- **Letra artística, una pareja por estilo**, y texto bien repartido: alineado a la izquierda, primera letra grande y el nombre de quien habla en la letra del título.

| Estilo | Título y nombres | Texto |
|---|---|---|
| `anime`, `acuarela` | Macondo Swash Caps («Kontari Fabula») | Alegreya |
| `cuaderno` | Caveat Brush («Kontari Pincel») | Itim («Kontari Redonda») |
| `papel` | Fraunces cursiva | Literata |
| `gouache` | Caveat Brush («Kontari Pincel») | Mali |
| `tinta` | Almendra negrita («Kontari Grabado») | Alegreya |
| `hojas` | Kavoon («Kontari Hojas») | Itim («Kontari Redonda») |

- **Precio del PDF y la HD: 4 USD**, igual para los tres libros (decidido el 2026-12-24).

Reglas de trabajo: no publiques, no crees recursos en la nube, no actives cobros y no hagas commits sin su visto bueno. Nada de minifiguras LEGO en productos comerciales. Las voces no deben arrastrarse.

### Cuaderno de acuarela (2026-12-24)

La cuarta opción de 3 a 6 años conserva las 160 combinaciones del pueblo y sus movimientos. En el selector usa el fotograma inicial de Blender. El lector ofrece la lectura con voz y el álbum continuo (`&album=1`). El álbum abre la lámina elegida con `&pagina=N`.

`cuentos_cuaderno.py` define el trazo, la ropa y los rasgos. `cuentos_laminas.py` define las reservas de texto, los paisajes y las tarjetas. Se copian a Kontari con `sincronizar.sh`. Se usa `PAGINAS_DOBLES` para los fondos y el vídeo, y `DOBLES` para distinguir las figuras de mayores y gigantes. `place_notebook` en Kontari coloca las figuras. El corte entre columnas se decide antes de enviar el texto a voces. El papel sin paisaje corresponde a `plano=vineta`.

Para regenerar, ejecutar `ESTILOS=cuaderno ./biblioteca.sh` y después, en Kontari, `bash scripts/cuentos_retratos.sh`. La ayuda de `miniaturas.py` explica cómo regenerar las tarjetas con la selección `menores`. **En producción desde el 2026-12-24** (revisión `-09`): 1365 WebP en el almacén, imagen del trabajador HD `20261224-03` y web con el servicio. Tras otro cambio, repite los tres pasos en ese orden.

## 3. Mapa

```
rostro.py (cara, orejas y manos de los niños: común a los tres libros) · trazo.py (curvas, `tubo`, `junta`)

3 a 6 años
gigantes.py (el niño) + mayores_mas.py (adultos y animales) ─► pueblo.py ─► cuentos.json ─┬─► web/personajes.js ─► creador (CSS)
definicion.py (los 16 objetos) ──────────────────────────────────┘                        └─► construir.py + pintar.py + decorados.py ─► biblioteca/ y cuento.py

7 a 10 años
mayores.py + mayores_mas.py ─► mayores.json ─┬─► web/personajes.js ─► creador (CSS)
zonas.json (color de la zona del texto) ─────┘└─► pintar.py + paisajes.py ─► biblioteca/ y cuento.py

Amigos gigantes
gigantes.py + gigantes_mas.py ─► gigantes.json ─┬─► web/personajes.js ─► creador (CSS)
zonas.json ─────────────────────────┘           └─► pintar.py + selvas.py ─► biblioteca/ y cuento.py
sitio_gigantes.py ─► copia exacta en Kontari (cuentos_sitio.py)

navegador ─► Kontari (vida/cuentos.py ─► vida/agente/cuentos.py) ─► Gemini
                    │  cola «cuentos:cola»
                    └◄── trabajador.py (GPU local: gratis · Cloud Run con GPU: hd)
```

**`~/blender/cuentos`** (rama `agente-comic-arcilla-difusion`; la carpeta está sin añadir a git)
- `rostro.py`: la cara (ojos, cejas, boca, expresiones), la oreja y las manos de todos los niños, en las medidas del de «Amigos gigantes». Un cambio aquí toca los tres libros.
- `pueblo.py`: los personajes de 3 a 6. Toma el niño de `gigantes.py`, le pone la ropa del pueblo cambiando colores (`_ropa`), y saca los adultos, el perro y la pajarita de `mayores_mas.py`, a su talla. Genera `cuentos.json`.
- `definicion.py`: los 16 objetos de 3 a 6, que siguen siendo cajas redondeadas.
- `construir.py`: los tres materiales de 3 a 6, `Capa` (cajas a malla, para objetos y decorados), `escena`, `camara` y `enfoque` (desenfoque del fondo).
- `decorados.py`: los ocho escenarios. `cuento.py`: las páginas de un cuento, con `CALIDAD`.
- `trazo.py`: las curvas, los tubos y las matrices de los huesos. `mayores.py`: el patrón de 7 a 10 (cara, cabello, ropa y poses) y las **tallas** (`Talla`, `talla()`), que llevan el patrón a las proporciones de cada personaje. `mayores_mas.py`: secundarios y objetos.
- `pintar.py`: materiales de `tinta`, `gouache` y `hojas`, `Capa2` (curvas a malla) y `PersonajeM`, que dibuja a los personajes de los seis estilos; `Objeto` (articulado), `escena2` y luces. `paisajes.py`: `Paisaje` con los ocho escenarios anchos en `ESCENAS2`, `encuadre2` y `enfoque2`.
- `gigantes.py`: el niño de este mundo (cabeza grande, 160 combinaciones, poses de montar y de la hoja paraguas), `CELDAS` y la exportación a `gigantes.json`. `gigantes_mas.py`: los cinco animales (`AMIGOS`), los tres pequeños y los objetos. `selvas.py`: los seis escenarios (selva, estanque, claro, trigal, copa, noche).
- `sitio_gigantes.py`: la colocación de «Amigos gigantes». **El original es este**; `sincronizar.sh` lo copia a Kontari.
- `sitio.py`: la misma colocación que Kontari (`place_wide`), para miniaturas y pruebas.
- `cuentos_movimientos.py`: el esqueleto articulado (rodilla, tobillo, codo) y los ciclos de personajes y objetos. Lo usan los tres libros al generar su JSON, y `evaluar` da la postura de cada instante a Blender.
- `biblioteca.py`, `recortar.py`, `biblioteca.sh`: todo prerenderizado. `miniaturas.py`: portadas y miniaturas de la web.
- `rostro_catalogo.py`: construye cualquier protagonista, secundario o animal en cualquiera de los 7 estilos de `pintar.py` (`anime`, `papel`, `acuarela`, `cuaderno`, `tinta`, `gouache`, `hojas`) como actor de Blender (`CU_<nombre>`) con 31 expresiones faciales, cejas/ojos independientes, mirada 2D, extras y 10 visemas en español para la extensión `~/blender/lipsync_lego` (adaptador `kontari`, CLI `blender -c lipsync crear-kontari`). No modifica `cuentos.json`, `mayores.json` ni `gigantes.json`, pone `visible_shadow = False` en cejas/detalles para no manchar la frente, usa línea `Caoba` en los estilos de 2,8 cabezas y marca `no_habla = True` en los 5 amigos gigantes y la mariposa.
- `trabajador.py`, `trabajador.service`, `nube/`: render de la cola. `sincronizar.sh`: copia la definición a la web.
- `pruebas/`: el servicio completo en local y los guiones de comprobación. `muestras/`: páginas y PDF de ejemplo.

**`~/vervux-campus-kontari`** (rama `feature/kontari`)
- `services/agents/src/agents/vida/cuentos.py`: todo el servicio. `cuentos_datos.py` (3 a 6): `VALUES`, `CATALOG` y `READY`. `cuentos_mayores.py` (7 a 10): `CATALOG`, `ZONES` y `READY`. `cuentos_gigantes.py`: lo mismo, leído de `gigantes.json`, más `FRIENDS`, `SMALL_ONES` y `fill()`. `cuentos_sitio.py`: copia de `sitio_gigantes.py`. `plantillas/cuento.typ` y `cuento_doble.typ`: los PDF. `vida/fonts/`: las letras, con su licencia en `OFL-cuentos.txt`.
- `web/vida/cuentos/`: `cuentos.js` (creador y lector), `cuentos.css` y las copias de `cuentos.json`, `mayores.json`, `gigantes.json` y `personajes.*` (las de los otros dos libros solo se bajan al elegirlos; `drawing()` en `api.py` las manda comprimidas, a la cuarta parte). La página inglesa es `web/vida/en/stories/index.html`.
- `services/agents/tests/test_kontari_cuentos.py`, `docs/KONTARI_CUENTOS.md` (variables y pasos para publicar).
- Tocado lo mínimo en `api.py`, `billing.py` y `settings.py`.
- **Ese repositorio tiene muchos cambios del usuario sin guardar.** No hagas `checkout`, `stash` ni `reset`; edita solo lo tuyo.

**El agente** está en el mismo repositorio desde el 2026-12-24 (el usuario quiso todo Kontari en un solo servicio)
- `services/agents/src/agents/vida/agente/cuentos.py`: el guion (`write`, `review`) y las voces (`voice_page`). `tests/test_agente_cuentos.py`.
- `agente/api.py` valida cada tarea, `llm.py` llama a Gemini y `config.py` fija los modelos. En `yorchio-agent-kontari` queda una copia anterior que ya no se usa: no la edites.

## 4. Contratos que no se pueden romper

**Unidades.** El niño de 3 a 6 y el de «Amigos gigantes» miden 103; el de 7 a 10, 113 (su patrón se dibuja sobre 120). La página mide 320 × 240 y el suelo está a 34 del borde inferior. `x` crece a la derecha desde el centro; `y = 0` es el suelo.

**Página doble (7 a 10).** Mide 480 × 240, `x` de −240 a 240, con el mismo suelo a 34 del borde. `lado` es el lado del **texto**: `izquierda` en las páginas impares, `derecha` en las pares y `arriba` en el plano `lejos`. Planos: `lejos` (figuras a 0,66, solo exteriores), `medio` (1,10) y `cerca` (1,75, dos personas como mucho y sin animales pequeños). El plano lo elige el texto; `place_wide` corrige lo que no cabe.

**Zonas.** `zonas.json`, `mayores.json["zonas"]` y `ZONES` en Kontari dicen lo mismo: `[fondo, tinta, acento]` por escenario y estilo. Una prueba los compara. El fondo del dibujo y el de la web tienen que ser idénticos, o se ve el corte en el móvil.

**Amigos gigantes.** El libro va en el campo `edad` del cuento, con el valor `"gigantes"`, y el animal en `amigo`. En el guion el animal se llama `gigante`; al colocarlo pasa a ser `oso`, `rana`… Así un mismo cuento sirve para los cinco. En el texto: `{n}` nombre, `{o|a}` género del niño, `{g}` nombre del animal, `{el}` «el oso», `{s}` su sonido y `{o/a}` género del animal. `gigantes.json` trae por animal `mide` (izquierda, derecha y alto de cada pose), `asiento` (dónde se sienta el niño), `cama` (dónde se acuesta) y `perfil` (el caracol, siempre de lado). La colocación usa esas medidas: si cambias un dibujo, regenera el JSON antes de renderizar. Página: texto a la izquierda en las impares, a la derecha en las pares y arriba en `lejos`.

**Una forma de personaje:** `{p: [[x, y]…], c, m?, l?}`: un contorno cerrado, su color y su modo (sin `m`, con volumen; 0–3, un tono; `tinta`, `rubor`).

**Una forma de objeto de 3 a 6:** `{x, y, w, h, c, r[8], g?, p?}`. Es una caja con el `border-radius` de CSS (cuatro radios horizontales y cuatro verticales, en %), giro antihorario `g` y color `c` por su nombre en la paleta. `p` pinta un tono plano (0 sombra … 3 claro). En el color, `-` al final baja un tono (cabello) y `~` suaviza las sombras (piel).

**Una pose** se escribe por hueso, `r`/`ra` giro fijo y vaivén, `x y xa ya` desplazamiento, `sy sya` estiramiento, `n` vueltas por bucle y `d` fase. `n` tiene que ser entero para que el bucle de 2 s cierre.

**El movimiento** sale de esos parámetros. Al generar cada libro, `cuentos_movimientos.preparar` añade las articulaciones, los sets `movimientos[actor.set][pose]` y el `esqueleto` de cada objeto. `pistas` contiene valores locales constantes o 48 muestras por canal (`x`, `y`, `r`, `sy`) por bucle de 2 s, sin duplicar el extremo. Blender interpola con `evaluar`. La web genera los mismos fotogramas con `web/movimientos.js`. La marcha y el salto fijan la suela por cinemática inversa. En las capas con tres huesos se dobla primero el tobillo y después la rodilla. Para objetos se conserva el orden de las formas, agrupadas por articulación. Las piezas rígidas en reposo permanecen apoyadas. Una pierna girada más de 45° (sentado, `duerme`) no se fija al suelo.

**Para probar movimientos** abre `/cuentos/movimientos.html` en la demo de Kontari. Permite cambiar de libro, personaje, pose y objeto, detener el ciclo e inspeccionar los 48 fotogramas. `sincronizar.sh` copia también el módulo a `scripts/cuentos_movimientos.py` en Kontari. Si cambia el movimiento, sube la versión del sello de `biblioteca.sh` y el parámetro de la biblioteca en `cuentos.js`. Los fondos se conservan. El render no toca los vídeos ya entregados.

**Identificadores.** Están repetidos en `cuentos.json`, en `CATALOG` y `LOOK` de Kontari y en `VOICES` del agente. Una prueba comprueba los dos primeros; `VOICES`, no.

**Biblioteca** (24 fotogramas, 2 s, 4 px por unidad):
- `<estilo>/fondos/<escenario>.webp`
- `<estilo>/protagonistas/<pose>/<genero>-<piel>-<peinado>-<ropa>.webp`: de 3 a 6, celda de 112 × 136 unidades con los pies a 12 del borde.
- `<estilo>/secundarios/<pose>/<id>.webp`: de 3 a 6, celda de 150 × 172 con los pies a 12.
- `<estilo>/objetos/<id>.webp`: WebP de 72 × 60 con su sombra y las piezas móviles cuando corresponda, con el origen a 8.
- Esas medidas salen de `cuentos.json["celdas"]` (`CELDAS` en `pueblo.py`); las leen `biblioteca.py` y `capa()` en `cuentos.js`.
- Estilos de 7 a 10: `fondos/<escenario>-<lado>.webp` (21 por estilo, 1600 × 800), protagonistas en celda de 116 × 146 y secundarios en 160 × 180, con nueve poses. Los usa `capa2()`.

- `hojas`: celdas en `gigantes.json["celdas"]` = ancho, alto, distancia del origen al borde de abajo y píxeles por unidad. `amigos/<pose>/<animal>.webp` (7 poses), `protagonistas` y `secundarios` (11 poses), 18 fondos.

**Colocación.** La calcula solo `place()` en Kontari, y la usan igual la web y Blender. Protagonista a la izquierda; una, dos o tres personas en `ROW`; el último, en espejo.

**Cuento guardado** (`cuento:<id>`): `owner, llave, edad, estado, titulo, look, hero, estilo, lang, valor, paginas[], render{gratis,hd}, pagado, expires`. `estado` pasa por `escribiendo → voz → listo`, o acaba en `sin_voz` o `error`. La idea de la familia no se guarda.

**Cola de render.** Los trabajadores usan `X-Render-Key`: `tomar`, luego un `PUT` por archivo y al final `listo`. El plazo es de 20 minutos, con tres intentos. No reciben el texto ni el nombre del niño.

**Llave.** Al crear se devuelve una `llave` que guarda el navegador. Si la persona entra después con una cuenta que ya existía, `/reclamar` le pasa sus cuentos. Sin eso, no podría comprar el suyo.

## 5. Cómo probar

```bash
cd ~/blender/cuentos/pruebas
./local.sh                 # demo sin coste: http://127.0.0.1:8768/cuentos/
./local.sh --real          # texto y voces de Gemini (se pagan)
./crear.py --estilo acuarela --valor perdon --idea "…"     # un cuento por la API, con tiempos
./crear.py --edad gigantes --estilo hojas --amigo zorro --valor valentia --idea "…"
node navegador.mjs /ruta/capturas                          # recorre la web y compra en modo de prueba
node navegador.mjs /ruta/capturas http://127.0.0.1:8768 gigantes   # solo «Amigos gigantes»
```

- Con `--real`, `navegador.mjs` crea dos cuentos de verdad.
- **Dibujo:** `blender -b --factory-startup -P prueba.py -- <estilo> <salida>` (personajes) y lo mismo con `prueba_fondos.py -- <estilo> <salida> [escenarios]`. Mira siempre la imagen. Personajes en CSS: `python3 -m http.server` en `cuentos/` y abre `web/hoja.html` (`?libro=cuentos|gigantes|mayores`, `?v=poses`).
- **Otro puerto:** `PUERTO=8778 DATOS=/otra/carpeta ./local.sh --sin-gpu` levanta una segunda copia sin tocar la que el usuario tenga abierta. El agente no se recarga solo: tras cambiar `cuentos.py` hay que reiniciar.
- **Kontari** (en `services/agents`): `VIDA_DEMO=1 AGENTS_LLM=fake .venv/bin/python -m pytest -q tests/test_kontari_cuentos.py tests/test_kontari.py tests/test_vida.py`.
- **Agente:** `.venv/bin/python -m pytest -q tests/test_kontari_cuentos.py tests/test_kontari.py tests/test_kontari_editor.py`.
- No abras la interfaz de Blender: saldría en la pantalla del usuario.

## 6. Recetas

**Añadir un peinado, ropa, piel, secundario, objeto o pose**
1. Edita la definición del libro: `pueblo.py` (3 a 6), `gigantes*.py` o `mayores*.py`; un objeto de 3 a 6, `definicion.py`. El de 3 a 6 hereda peinados, ropa y poses de `gigantes.py`: lo que añadas allí aparece aquí si lo nombras en `pueblo.py`. Si cambia el número de protagonistas, actualiza el `assert n == 160`.
2. `./sincronizar.sh`, y sube `?v=` en `cuentos.js` y en los dos `index.html`.
3. En Kontari: `LOOK` en `cuentos.py`, `CATALOG` en `cuentos_datos.py` y los nombres en inglés de `cuentos.js` (`PIEZAS_EN`, `NOMBRES`). Un secundario nuevo va también en `PEOPLE` (PDF) y en `VOICES` del agente.
4. `./biblioteca.sh` genera actores y objetos. Salta los lotes con el sello de versión (`.movimientos-2`) y el recuento esperados: al cambiar un dibujo o un movimiento, borra el sello de lo que cambió o sube su número, y sube también `?v=mov2` en `lib()` de `cuentos.js`. Después, `miniaturas.py` solo genera portadas y miniaturas.

**Añadir un escenario:** función en `decorados.py`, entrada en `ESCENARIOS`, lista de `biblioteca.sh` y `CATALOG["escenarios"]`.

**Añadir algo a los de 7 a 10:** el dibujo se cambia en `mayores.py` o `mayores_mas.py` y el escenario en `paisajes.py`. Después, `./sincronizar.sh`; en Kontari, `CATALOG` y `ZONES` de `cuentos_mayores.py`. Un escenario nuevo necesita su color en `zonas.json`, y sus fondos, en `biblioteca.sh`.

**Cambiar una letra:** el `.ttf` del PDF está en `services/agents/src/agents/vida/fonts/` y el `.woff2` de la web, en `web/vida/fonts/`. Las familias se llaman «Kontari …» porque la licencia de algunas reserva el nombre original si se recorta. Mira las tildes, la eñe, «¿¡» y la raya en las dos salidas.

**Añadir un cuento ya escrito (7 a 10):** entrada en `READY` de `cuentos_mayores.py`, con diez páginas `(escenario, plano, [(quien, pose)], objeto, [(quien, es, en)])`: unas 50 palabras por página y 25 a 35 en `lejos`. Su miniatura va en `mayores()` de `miniaturas.py`.

**Añadir algo a «Amigos gigantes»:** el niño se cambia en `gigantes.py`, los animales y objetos en `gigantes_mas.py`, los escenarios en `selvas.py` y la colocación en `sitio_gigantes.py`. Después `./sincronizar.sh` y sube `?v=`. Un animal nuevo es una entrada de `AMIGOS` con sus siete poses, `asiento` y la frase inglesa en `ENGLISH` de `cuentos_gigantes.py`; la web y el agente lo toman solos. Prueba siempre las doce situaciones de colocación con él (sentado, montado, dormido, de cerca, con ratón…).

**Añadir un cuento de «Amigos gigantes»:** entrada en `READY` de `cuentos_gigantes.py`, con ocho páginas y sin nada que solo valga para un animal («sus patas», «su cola»). La miniatura, en `gigantes()` de `miniaturas.py`.

**Añadir un cuento ya escrito (3 a 6):** entrada en `READY`, con ocho páginas `(escenario, [(quien, pose)], objeto, [(quien, es, en)])`. Usa `{n}` para el nombre y `{o|a}` para el género. Añade su miniatura en `miniaturas.py` (`img/listo-<id>.webp`). Las pruebas revisan longitud, reparto y contenido.

**Dibujar un niño** (medido en las ocho referencias; la cara y las manos están en `rostro.py` y el cuerpo, en `gigantes.py`)
- Cuerpo: unas 2,8 cabezas de alto, contando el cabello. Brazo de 0,65 cabezas, que se afina de 5,6 a 3,8 hacia la muñeca; pierna de 9,4 a 4,3 hacia el tobillo, con las rodillas un poco separadas.
- Cara: más ancha que alta, con las mejillas en lo más ancho a la altura de la boca y la barbilla corta y redonda.
- Ojos: al 60–63 % de la cabeza, separados entre 0,41 y 0,51 del ancho de la cara. El iris es grande y oscuro, **va de párpado a párpado y se corre hacia donde mira**; el blanco solo asoma por detrás. Con blanco todo alrededor, la mirada queda fija y asusta. El párpado de arriba es la línea más gruesa de la cara. Un brillo grande en el mismo lado en los dos ojos. Cejas curvas y afiladas, no bloques. Pestañas, solo en las niñas (`cara(e, chica)`).
- Boca de una curva suave, en castaño (`LINEA`), nunca en tinta negra. Nariz mínima y surco de la oreja en el tono oscuro de la piel, no en castaño. Rubor grande, bajo y difuso. Oreja grande, a la altura de la nariz.
- Manos: `rostro.mano(tipo)`, con pulgar y dedos de tono suave: `suelta`, `abierta` o `puno`. Cada pose elige las suyas en `MANOS`; van en `extra` y se dibujan antes que la ropa, para que el puño de la manga tape la muñeca.
- La manga nace de la línea del hombro, sin bola. Los pies no se pisan.
- El cabello y la ropa se dibujaron sobre la cabeza y el torso anteriores: `_ajusta`, `_crece` y el `dy=4.6` de `viste` los llevan a los nuevos. Una pieza nueva se dibuja en las medidas antiguas.

**Cambiar las proporciones de un personaje de 7 a 10, o de un adulto**
- Todo se dibuja sobre un patrón (cuello en 95,5 y cadera en 58) y `Talla(ancho, piernas, torso, cabeza, hunde, mano)` lo lleva a su tamaño. Está en `TALLAS` (el niño), en cada `persona(…)` de `mayores_mas.py` y en `ABUELA` y `PANADERO` de `pueblo.py`. No cambies los puntos del dibujo para eso.
- `talla()` no aplasta el pie (`PIE`), los botones ni las manos. La cabeza crece desde el cuello y se hunde `hunde` en los hombros: con el cuello largo, la cabeza parece despegada.
- El niño de 8 a 10 mide unas 3,8 cabezas: menos cabeza y más pierna que el de 3 a 6, con la misma cara.
- Los ojos ocupan menos cara con la edad (`ojo_`): 0,97 × 0,90 en los niños mayores, 0,86 × 0,78 en la abuela y 0,82 × 0,74 en el panadero. Con ojos de niño, un adulto parece asustado.
- Pierna con forma: muslo lleno, rodilla marcada, gemelo por detrás y tobillo fino. En los animales, pecho hondo, vientre recogido, muslo y corvejón: un cuerpo de caja con cuatro tubos parece una mesa.
- Bajo una falda larga solo se dibuja el final de la pierna (`larga` en `persona`): entera, la rodilla asoma por un lado al andar.
- Tras tocar una talla o una pose, comprueba que cabe en su celda antes de renderizar la biblioteca.

**Tocar la profundidad**
- Entre piezas de un personaje: `SEP2` (separación por estilo) y `PEGA2` (parte de esa separación que usa cada capa). La sombra cae tan lejos como separadas estén las piezas; lo pintado encima, como ojos y boca, va pegado.
- Volumen: los umbrales de `material()`, más `oclusion` (rincones entre piezas) y `rebote` (luz azulada en el borde en sombra).
- Suelo: `sombra()` para personajes y objetos, `penumbra()` para los rincones de los interiores.
- Distancia: propiedad `bruma` de cada capa del decorado, según su `fondo`; `FOCO` y la apertura de `enfoque`, y `delante()` para las esquinas.
- Hojas que caen: `hojarasca()`. Cinco copias se reparten un solo camino y cada una acaba donde empezó la siguiente; así la caída dura 10 s dentro de un bucle de 2 s, sin saltos.

**Cambiar la pausa entre voces:** `GAP` (cambia quien habla), `SAME` (misma voz) y `TAIL` (cola de la última sílaba) en `cuentos.py` del agente. Entre páginas, el `setTimeout(avanza, …)` del final de cada voz en `cuentos.js`.

**Cambiar un estilo:** `material()` en `construir.py`. Después hay que rehacer la biblioteca de ese estilo: unos 10 minutos.

**Cambiar cómo se escribe:** `SYSTEM` (3 a 6) y `SYSTEM_OLDER` (7 a 10) en el agente, en los dos idiomas; los límites de longitud, en `SIZES`. Prueba con ideas normales, con una que mencione la oración y con una violenta, que debe dar 422.

## 7. Cosas que ya costaron tiempo

- **No edites los `.py` de dibujo con `biblioteca.sh` en marcha:** cada proceso de Blender los vuelve a leer y mezclarías versiones. Prueba en una copia.
- **Volumen:** las formas son casi planas; la luz usa la normal falsa `vol`. Con más relieve real, las capas se tragan los detalles de la cara. Una caja muy ancha se ilumina como un cojín: por eso el piso de los interiores lleva `plano=2`.
- **Texturas:** van con `dib` (posición de reposo). Con la posición real, la pintura se queda quieta mientras el personaje se mueve.
- **Ruido:** sale de `recursos/ruido.png`, porque el nodo Noise alarga mucho la compilación en EEVEE.
- **Sombras:** en `cuento.py`, cada personaje y el objeto tienen su propio sol (`soles`). Con uno común, la sombra de cada uno caería sobre el vecino y se alargaría por el fondo.
- **Sombras lejos de su pieza:** con todas las capas a la misma distancia, el flequillo quedaba a 9 unidades de la cara y su sombra salía en la mejilla. Por eso existe `PEGA2`.
- **Manchas en la pared:** en los interiores, lo que cuelga va a `z` 170–179, pegado a la pared (182). Más lejos, su sombra cae suelta y parece suciedad.
- **Bucles con caída:** devolver algo al principio de golpe se ve como un parpadeo. Usa el reparto de `hojarasca()`.
- **La imagen de `nube/` lleva copia de los `.py`:** reconstrúyela tras tocar el dibujo.
- **Archivos rehechos:** el navegador los guarda un día. `ver` añade `?v=` a los enlaces de voz y de dibujo; si cambias cómo se guardan, mantenlo.
- **Voces, error 429:** Google limita por minuto. `take()` espera y repite, y Kontari vuelve a pedir las páginas que falten. No subas `_speaking` (8) sin medir.
- **Primera página muda:** el lector espera su voz hasta 25 s. En Safari hay que hacer sonar un silencio dentro del toque.
- **`AbortError` al pasar de página** no es un bloqueo del navegador: solo `NotAllowedError` para la lectura.
- **Vídeo en Safari:** necesita `Range`; lo sirve `media_file`.
- **`ruff --fix`** borró un `as error` que se usaba dentro de una lambda. Revisa el diff y pasa las pruebas.
- **Playwright** desplaza la página al hacer clic: no confundas eso con un fallo de la web.
- **Por CPU no sirve:** una página pasa de 100 s.
- **«sin» no es pecado:** el filtro de palabras religiosas mezclaba los dos idiomas y tomaba la preposición española por el *sin* inglés. Casi todos los cuentos se escribían dos o tres veces. `religious(texto, idioma)` los separa.
- **Acotaciones en el diálogo:** «—Ven —dijo Nico» lo leía entero la voz de Nico. El prompt lo prohíbe y `only_speech` quita lo que se cuele.
- **Zona del texto manchada** (7 a 10): la sombra de árboles y muebles caía sobre el piso liso. El piso tiene su propia colección de luz, y las figuras llevan sombra de contacto (`apoya`).
- **Plano `lejos`:** el decorado se encoge con las figuras (`s.f`); si no, los árboles salen cortados.
- **Piel oscura con manchas** (`hojas`): el contraste del pincel dejaba la cara sucia. Los colores con `~` comprimen las sombras en `material()`.
- **Rayas entre los ojos** (`hojas`): eran la sombra de las cejas, que estaban en su propia capa. Lo que se pinta sobre la cara va en la capa `cabeza`.
- **Niños inquietantes** (`hojas`): ojos con blanco alrededor del iris, juntos y sobre una cara estrecha; boca en «U» negra; manos con dos cortes; brazos de salchicha colgados de una bola. La suma daba miedo, aunque cada pieza por separado pareciera correcta. Compara siempre con las referencias, en grande.
- **Manchas en la frente:** era la sombra de los rizos. El pelo va más pegado a la cabeza en `hojas` y en los tres de 3 a 6 (`CERCA` en `pintar.py`).
- **Mancha en la boca de la piel más oscura** (2026-12-24): en `anime`, `papel`, `acuarela` y `gouache` la sombra de la cara era casi negra, tapaba la boca y parecía barba. En la piel oscura, los tonos de sombra se acercan al de luz (`material` en `construir.py`, `material2` en `pintar.py`). Mírala siempre a tamaño de página, con cara triste. `SOLO=oscura` rehace solo esos personajes.
- **Piel morada o gris** (las más oscuras): el reflejo azul del cielo, la sombra violeta de `gouache` y el papel que asoma en `tinta` enfriaban la piel, y en una cara grande se nota mucho. Los colores con `~` llevan sombra y reflejo cálidos, menos contraste y casi nada de grano; en `tinta` guardan el 95 % de su color. Prueba siempre los cuatro tonos de piel, de cerca y en los seis estilos.
- **Cabello más claro que la cara** (`tinta`): el papel aclaraba el negro y las cejas quedaban canosas. Los colores muy oscuros (`oscuro` en `tintes`) ya no se aclaran, y los rasgos en castaño van a lápiz.
- **Ojos con motas** (`acuarela`): era el grano del papel sobre un iris oscuro. En los tonos planos casi no se aplica.
- **Tonos de piel de la web:** cada libro tiene los suyos (`T.pieles` en `cuentos.js`); antes se enseñaban los del libro de 3 a 6 en los tres.
- **Animales muy anchos:** el caracol mide el doble que los demás. De cerca se dibuja algo más pequeño y más hacia el borde; si no, el cabello rizado le tapa la boca.
- **Dibujo que se sale de su celda:** al recortar la rejilla, lo que sobra aparece en la celda vecina como una raya suelta. Pasó con los pies al ir montado y con la cola del zorro dormido. Tras cambiar una pose, busca píxeles opacos en los bordes de los WebP; el sitio de cada celda está en `CELDAS`.
- **Peso de los animales:** 400–830 KB por bucle. Bajar la calidad de 56 a 34 solo ahorra un 15 %; no compensa.
- **Hojas de la orilla:** entran más que en los otros estilos; el texto de `hojas` lleva más margen en la web y en el PDF, y el número de página, un círculo detrás.
- **Raya de Mali:** es larguísima. En `gouache`, la web y el PDF usan la semirraya.

## 8. Medidas

| Qué | Medido |
|---|---|
| Biblioteca completa | 4 056 archivos, 959 MB, 30 min en la RTX 4060, con los tres estilos a la vez (`ESTILOS=…`; llena la memoria de la tarjeta: 7,6 de 8 GB) |
| Cuento gratis (8 páginas) | 38 s con la GPU libre; 53–104 s si a la vez renderiza un HD |
| Página HD con la GPU libre | 30 s; unos 4 min por cuento |
| Cuento inventado | texto en 17–47 s; en la prueba completa, voces listas a los 55 s |
| Cuento ya escrito | se lee en 0,1 s; primera voz a los 8 s; todas en 19–32 s |
| Voz de un cuento | 42–91 s de audio: 0,02–0,05 USD a 20 USD por millón de tokens, más las tomas repetidas |
| Biblioteca de 7 a 10 | 3 066 archivos (1 533 por estilo), 780 MB, unos 40 min con los dos estilos a la vez |
| Cuento gratis de 7 a 10 (10 páginas) | unos 5–6 s por página con la GPU libre, alrededor de un minuto |
| Página HD de 7 a 10 (2560 × 1280, 24 fps, lámina de 4000 px) | 22 s con la GPU libre; unos 4 min por cuento |
| Cuento inventado de 7 a 10 | texto en 30–45 s; 3 min 4 s de voz en la prueba completa |
| Biblioteca de «Amigos gigantes» | 1 856 archivos, 418 MB; unos 25 min con la GPU libre (75–90 s por cada pose de los 160 niños, más el recorte) |
| Cuento gratis de «Amigos gigantes» (8 páginas) | 56 s con la biblioteca renderizándose a la vez |
| Cuento inventado de «Amigos gigantes» | texto en 20 s, voces a los 50 s, 52–63 s de audio |
| HD en Google | **Estimado, sin medir:** 0,0175 USD por minuto con L4, 4 CPU y 16 GB; unos 0,07–0,13 USD por cuento |

## 9. Qué falta y por dónde refinar

**Venta del PDF y la HD: encendida el 2026-12-24** a 4 USD, con el visto bueno del usuario (detalles en `docs/KONTARI_CUENTOS.md`, «Venta»).
- Cobra dLocal Go en Latinoamérica. España, Estados Unidos y el resto esperan el producto de Polar, que tiene que crear el usuario.
- Los pagados los dibuja el trabajo `cuentos-render` de Google (imagen `20261224-03`), que repite una vez un cuento que falle. **Si cambias un dibujo o una definición, reconstruye esa imagen con `nube/Dockerfile` y actualiza el trabajo.**
- Falta una compra real de punta a punta. Los términos ya mencionan el cuento (devolución en 14 días si no se descargó el PDF).

**Para mejorar lo publicado**
- La entrada en la portada de Kontari es la franja `section.tales` (pedida el 2026-12-24). Está dos veces: en `index.html` y `en/index.html`, y en `talesBand()` de `app.js`, que redibuja la portada al cargar. Cambia las dos. El dibujo, `img/portada.webp`, sale de `gigantes()` en `miniaturas.py`.
- No hay tope diario global, solo por familia (3) y por conexión (12). Cada cuento cuesta 0,02–0,05 USD de voces.
- **Publicar un cambio:** `nube/publicar_kontari.sh <etiqueta>` construye la imagen sobre la que está en producción, le pone encima solo los archivos de los cuentos y del agente (el repositorio de Kontari tiene cambios del usuario sin publicar), la despliega sin visitas en la etiqueta `cuentos` y escribe la orden para abrirla. Solo con el visto bueno del usuario.
- Si una familia borra su cuento mientras se dibuja, `trabajador.py` lo salta (`BORRADO`).
- Al cambiar un dibujo, sube la biblioteca al bucket `vervux-prod-kontari-cuentos` y después despliega la web con el `?v=` nuevo. Los archivos llevan un año de caché.

**Límites que conozco del resultado**
- El objeto se dibuja en el suelo, delante de los personajes, aunque el texto diga que alguien lo sostiene. Es la mejora más visible: colgarlo de una mano en `ofrece`.
- `duerme` (3 a 6): los niños, sentados en el suelo; el perro, echado; los adultos, cabeceando de pie. Nadie se acuesta en la cama de `cuarto`. Los de 7 a 10 no tienen `duerme`: llevan `enojo` y `calma`.
- Las posiciones son siempre las mismas (`ROW`) y nadie cruza la escena: `camina` anda en el sitio.
- El audio de 3 a 6 es más corto de lo acordado (unos 2 min): 42–45 s en los cuentos ya escritos y 75–91 s en los inventados. Se alarga con más texto por página (`SYSTEM`, `SIZES` y `READY`).
- La voz no mueve la boca a su ritmo; `habla` es un bucle.
- El texto generado solo lo revisan reglas automáticas (`review`), no otra IA.
- No hay música ni efectos. Tampoco diversidad corporal o accesorios (gafas, silla de ruedas).

## 10. Antes de dar algo por terminado

1. Pasan las pruebas de los dos servicios.
2. Has mirado un render de los siete estilos y las capturas de `navegador.mjs`.
3. `cuentos.json`, `mayores.json`, `gigantes.json` y `sitio_gigantes.py` son iguales en los dos repositorios.
4. Esta guía y `docs/KONTARI_CUENTOS.md` dicen la verdad.
