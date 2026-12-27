# Plan: agente de parábolas de Jesús con LEGO (estilo `parabola` del agente de cómic)

## Contexto

El usuario quiere un agente que produzca **shorts verticales** (YouTube Shorts, Instagram Reels y TikTok) con **minifiguras LEGO animadas** que cuenten las parábolas de Jesús. Ya existe casi todo el pipeline en `comic/agente_comic.py`:

- guion con Gemini;
- voz TTS con control de ritmo;
- subtítulos con Motion Canvas;
- previa revisada por Gemini;
- render con Cycles en la GPU;
- montaje, marca, portada y copy.

También hay recursos LEGO repartidos por el repositorio:

- el rig de minifiguras de `anim/`;
- el shader «LEGO realista» y el importador LDraw de `buildings/`;
- el desierto con Geometry Nodes de `desert/`.

Lo que falta es unirlo todo en un **estilo nuevo, `--estilo parabola`**, con la plantilla del estilo `anuncio`, que es el último que se añadió y tiene su propia tabla de etapas. También hay que construir lo que no existe todavía:

- minifiguras armadas a partir de piezas LDraw;
- caras animadas;
- decorados bíblicos;
- animación de minifiguras y animales.

## Decisiones del usuario (2026-12-10)

| Tema | Decisión |
|---|---|
| Idioma | Español latino |
| Duración | 45–60 s, vertical 1080×1920 |
| Público | General: un gancho de curiosidad y la parábola contada como historia con giro, sin dar la fe por supuesta |
| Narración | Narrador en off y frases cortas de los personajes, cada uno con su voz (Gemini TTS) |
| Jesús | **No aparece** como minifigura. Solo hablan el narrador y los personajes de la parábola |
| Personajes | Minifiguras **armadas por el agente con piezas LDraw**, con diseños propios. Las figuras de *The Chosen* de `anim/Minifigures.blend` solo sirven de referencia del rig |
| Piel | Tonos naturales (nougat, medium nougat, reddish brown) |
| Caras | **Animadas**: textura propia sobre la cabeza lisa 3626c, con la boca sincronizada con la voz, parpadeo y emociones |
| Cita final | **NVI**, con el aviso de copyright en la descripción |
| Marca | **Vervux** (el kit actual, `~/Pictures/logo/vervux`) |
| Sonido | Voz, música (la genera el usuario en Higgsfield; el agente solo escribe el prompt) y **efectos CC0 de Freesound** |
| Piloto | **La oveja perdida** (Lc 15:3-7; Mt 18:12-14) |
| Publicación | Solo archivos y copy (vídeo, portada y textos para Shorts, Reels y TikTok). Sube el usuario |

Reglas de las memorias que se aplican:
- los renders largos solo cuando el usuario diga «renderízalo»;
- voz con `gemini-2.5-pro-tts` y revisión de `silabas_s`;
- no descargar nada de Higgsfield;
- no sobrescribir nunca los `.blend` del usuario.

## Enfoque: un estilo nuevo dentro de `agente_comic.py`

Se sigue el patrón del anuncio:

| Pieza del anuncio | Equivalente en la parábola |
|---|---|
| `anuncio.py` | `parabola.py` |
| `blender/b_anuncio.py` | `blender/b_parabola.py` |
| `ETAPAS_ANUNCIO` y `MODOS_ANUNCIO` | `ETAPAS_PARABOLA` y `MODOS_PARABOLA` |
| Parámetros añadidos al final de `comic_parametros.py` | Los de la parábola, en el mismo sitio |

### Archivos nuevos (`comic/`)

| Archivo | Qué hace |
|---|---|
| `parabola.py` | Fuera de Blender: catálogo, guion (prompt, esquema, validación), revisión de fidelidad, prompt de música, efectos de Freesound, `motion_parabola()`, montaje ffmpeg con *ducking*, portada, copy y créditos |
| `parabolas.json` | Catálogo de unas 40 parábolas: `{id, titulo, refs[], pasaje_principal, contexto_ref, personajes_tipo[], animales[], escenarios[], cita_clave_ref, riesgo_redes, notas}`. `riesgo_redes` marca violencia o castigo (labradores malvados, rico y Lázaro…) para dejarlas para más adelante |
| `citas_nvi.json` | **Lo rellena el usuario**: `{id: {ref, texto, verificado, aviso}}`. El agente solo crea plantillas vacías. Gemini nunca genera el texto NVI |
| `referencias/biblia_rv1909/` | Texto de dominio público (Reina-Valera 1909) para comprobar la fidelidad, descargado una vez (por ejemplo, el USFM de eBible.org) |
| `caras.py` | PIL: atlas de bocas (4×4), ojos y cejas, más `caras.json` (emoción → celdas; 9 `CP.EMOCIONES`). Celdas de 1024 px con margen transparente de 16 px |
| `blender/minifig.py` | Fábrica de minifiguras: escribe el `.ldr`, lo importa, hornea las mallas, crea el rig con los nombres de `rig_minifigs.py` y aplica los materiales `lego_realista` |
| `blender/cara_minifig.py` | Material de la cabeza: proyección cilíndrica en el shader con coordenadas de objeto (sin UV) y celdas del atlas elegidas con nodos `Attribute` (OBJECT) que leen `cara_boca`, `cara_ojos` y `cara_cejas` con claves CONSTANT |
| `blender/decorados_biblicos.py` | Piezas prefabricadas (redil, casa de adobe, pozo, olivo, palmera, cerca de piedra, camino de *tiles*, rocas), colinas de placas sobre baseplates y `luz(sc, momento)` (amanecer, día, hora dorada, noche) |
| `blender/animar_minifig.py` | Clases `Minifig`, `Animal` y `Rebano`: port de `Personaje.simular` de `blender/b_animacion.py` al rig de la minifigura, con poses en fotogramas impares («en dos») |
| `blender/camara_minifig.py` | Planos a escala de minifigura, con profundidad de campo macro y cámara también en dos |
| `blender/b_parabola.py` | `--etapa personajes\|escena\|animacion`. Imprime una línea `INFORME {json}` |
| `motion/src/escenas/parabola.tsx` | Texto del gancho, tarjeta del versículo, CTA y firma (respetando las zonas seguras) |

### Cambios en archivos existentes (solo se añade código)

- **`comic_parametros.py`** (al final, como en el anuncio, líneas 1856-1982):
  - `ESTILOS.append("parabola")` y la tupla `estilo` nueva.
  - Parámetros nuevos con `PARAMS += [...]`: `parabola`, `piel_minifig`, `cita_version`, `render_en_dos`, `camara_en_dos`, `muestras`, `ducking_db`, `lufs` y `efectos_sonido`.
  - **Reconstruir `PARAMS_POR_CLAVE`.** `limitar_params` descarta las claves que no están en el diccionario.
  - `DEFAULTS_PARABOLA`: vertical, subtítulos, 52 s, `gemini-2.5-pro-tts`, marca Vervux.
  - Vocabularios: `ACCIONES_MINIFIG`, `ACCIONES_ANIMAL`, `PLANOS_MINIFIG`, `LUCES`, `PREFABS`, `PIELES_LDRAW`, `PELOS_LDRAW`, `TOCADOS_LDRAW`, `BARBAS`, `CAPAS` y `OBJETOS_MANO`.
  - Rama `shorts` en `zona_subtitulos()` (línea 1830): centro en y ≈ 0,70·H y desplazado a la izquierda, x ≈ 0,465·W, para no quedar bajo los botones.
- **`agente_comic.py`:**
  - `import parabola as PA`.
  - Rama `parabola` en `abrir_o_crear` (146-178).
  - `estilo_de` (1719) tiene que reconocer `--parabola` al crear un proyecto.
  - Envoltorios `parabola_*` junto a los `anuncio_*` (1539-1711).
  - `MODOS_PARABOLA` en `main()` (1766), como el anuncio.
- **`ia_vertex.tts` y `audio_comic.voz_con_ritmo`/`generar_tts`:** parámetro opcional `papel="personaje"`, para que la indicación del TTS sea «personaje de un corto animado» en lugar de «narrador documental». Solo cambia la clave de caché en el estilo `parabola`, así que las cachés que ya existen siguen valiendo.
- **`blender/b_render.py`:** modo `--secuencia DIR --paso 2 [--medir N]`. Escribe PNG en dos con `use_overwrite=False` y `use_placeholder=True`, así que un render cortado se puede retomar. Activa `persistent_data` y llama a `GB.gpu_cycles(sc)`.
- **`marca.py`:** `capa_esquina(params, salida, posicion=…)`. En los shorts, el logo va **arriba a la izquierda, por debajo del 12 % superior**. Abajo a la derecha quedaría bajo los botones de TikTok, Reels y Shorts.
- **`comic/README.md` y `CLAUDE.md`:** sección «Estilo parábola».

## Etapas del estilo `parabola`

`catalogo`, `guion`, `fidelidad`, `personajes`, `audio`, `efectos`, `musica`, `escena`, `animacion`, `subtitulos`, `textos`, `previa`, `render`, `montaje`, `publicacion`, `todo` y `estado`.

1. **guion** (Gemini, con el pasaje RV1909, el contexto, el catálogo y los vocabularios):
   - Estructura: gancho (0–3 s, empieza con una acción y un texto de 2–6 palabras en pantalla), contexto, historia (pérdida, búsqueda, hallazgo, fiesta), giro, enseñanza y versículo, y un CTA con final en bucle.
   - Límites: 6–8 escenas, como mucho 3 personajes con voz más el narrador, voces distintas y un máximo de unas 2,6 palabras/s.
   - Como Jesús no aparece, el **contexto** (Lc 15:1-3) se cuenta sobre los oyentes: fariseos que murmuran y recaudadores, en un plano subjetivo desde el sitio de Jesús.
2. **fidelidad** (segunda llamada a Gemini, temperatura 0,2):
   - Clasifica cada afirmación del guion frente al pasaje: `del_texto`, `contexto_correcto`, `adorno_visual`, `invencion_narrativa`, `interpretacion` o `contradiccion`.
   - Si hay alguna contradicción, se rehace el guion una vez; si sigue, se detiene (salvo con `--forzar`).
   - Además, `CP.aviso_redes` comprueba la moderación de las redes.
   - Todo queda en `fidelidad.json`.
3. **cita:** el validador pone siempre el texto de `citas_nvi.json` con `verificado: true`. Si falta, usa RV1909 y avisa.
4. **personajes:** el atlas de caras (si falta), los estampados de los torsos y `b_parabola --etapa personajes`, que genera `01_personajes.blend` y una ficha por personaje (frente, 3/4, perfil y 6 expresiones).
5. **audio:**
   - Se reutiliza `modo_audio`, es decir, `audio_comic.generar_tts` con `voz_con_ritmo`.
   - El inicio de cada escena se ajusta a un fotograma impar.
   - Se comprueba `silabas_s` entre 4,7 y 6,7.
   - Se transcribe `narracion.wav` con `IA.transcribir` y se compara con el guion: si la similitud de una línea es menor de 0,85, se avisa y se propone `--toma-voz`.
   - La voz del narrador se elige escuchando 3 muestras (Charon, Orus, Iapetus…).
6. **efectos** (nuevo):
   - Gemini propone pistas de ambiente y efectos por escena (balidos, viento, pasos, gente, grillos de noche).
   - `parabola.py` los busca en la API de Freesound con el filtro `license:"Creative Commons 0"`. El token va en `~/.config/agente_comic/freesound_token`, como el de Sketchfab.
   - Baja las previsualizaciones HQ a `comic/descargas/freesound/`. Las descargas se tratan como datos y se leen con `python3 -I`.
   - Genera `audio/efectos.json` y `efectos.wav`, colocados en los tiempos de las acciones.
7. **musica:** `PA.prompt_musica` describe un ambiente acústico de Oriente Medio (oud, duduk, percusión de marco), sin voces y con los segundos reales de cada parte. Con `--musica`, se usan `AN.importar_musica` y `AN.pulso`. Manda la voz: los cortes no se mueven al compás.
8. **escena:** `02_escena.blend` con el decorado, los personajes, los animales y la luz.
9. **animacion:** `04_animacion.blend`, con tiras de sonido para comprobar la sincronía.
10. **subtitulos:** `modo_subtitulos` sin las líneas de tipo `cita`, porque la cita ya sale en la tarjeta.
11. **textos:** `PA.motion_parabola` y `PM.renderizar`.
12. **previa:**
    - Un fotograma por escena con los textos encima, más `hoja.png`.
    - `zonas_seguras.png`: las máscaras de la interfaz de las tres apps sobre el gancho y el versículo.
    - Revisión de Gemini: si la acción se lee, si la expresión se ve, si hay anacronismos y cómo de fuerte es el gancho.
    - `--medir 3`, que estima el tiempo de render.
    - **`todo` termina aquí.**
13. **render:** solo cuando el usuario lo pide. Secuencia de PNG en dos (unos 660 renders para 55 s).
14. **montaje** (ffmpeg):
    - Fotogramas a 12 fps sacados a 24, con subtítulos, textos y la capa de marca encima.
    - Audio: voz, efectos y música, con *sidechain ducking* y `loudnorm` a −14 LUFS.
    - Final en bucle: sin fundido a negro y con el último plano como espejo del primero.
    - Comprobación con `ffprobe` y `ebur128`.
    - Portada de 1080×1920, con el texto dentro del recorte central de 4:5 que se ve en la cuadrícula.
    - Salidas: `final/final.vN.mp4` y su `.srt`.
15. **publicacion:**
    - Gemini escribe `copy_youtube.txt` (título de ≤100 caracteres con #Shorts), `copy_instagram.txt`, `copy_tiktok.txt`, títulos alternativos y `publicacion.md` con una revisión.
    - `creditos.txt` tiene textos fijos, que no escribe Gemini:
      - el aviso de la NVI (Biblica);
      - «LEGO® es una marca del Grupo LEGO, que no patrocina, autoriza ni respalda este vídeo»;
      - «Piezas: biblioteca LDraw.org, CC BY 4.0»;
      - los créditos de los efectos CC0 y de la música.

## Minifiguras LDraw (`blender/minifig.py`)

### Piezas

Todas están en `~/ldraw/parts`:

| Parte | Piezas |
|---|---|
| Cuerpo | cabeza lisa 3626c, torso 973, cadera 3815, piernas 3816 y 3817, brazos 3818 y 3819, manos 3820 |
| Túnica larga | 36036 |
| Tocados | capuchas 30381 y 30287, tela 18927 |
| Barbas | 10052 y 15501 |
| Capas | 50231, 99464 y 20551 |
| Objetos | cayado 95049, pan 25386 |

### Ensamblaje

- Se toman las posiciones en LDU que dan los atajos oficiales (`76382p8l.dat` para torso, brazos y manos, y `3815c01.dat` para cadera y piernas) y `loadldraw/parents.txt` del importador:

  | Pieza | Posición (LDU) | Detalle |
  |---|---|---|
  | Cabeza | (0, −24, 0) | |
  | Brazos | (∓15.552, 9, 0) | Rz ±9.78° |
  | Cadera | (0, 32, 0) | |
  | Piernas | (0, 44, 0) | |

- La matriz de conversión de ejes del importador **se mide** importando una pieza suelta, porque tiene una reflexión.
- Se importa en un archivo limpio, con `realScale`, `defaultColour`, `useLogoStuds=False` y `bevelEdges` siempre explícitos. Después se borra `LegoGroundPlane` y se vuelve a poner el motor.
- Las mallas se hornean como en `buildings/scripts/ciudad_realista.importar` (1 LDU = 0,04 BU).

### Rig

- Huesos: `raiz`, `cuerpo`, `torso`, `cabeza`, `brazo.L/R`, `mano.L/R`, `agarre.L/R` y `pierna.L/R`.
- Las piezas se emparentan a la cola de cada hueso. `matrix_basis` y `matrix_parent_inverse` se calculan directamente (CLAUDE.md).

### Materiales

`buildings/scripts/lego_realista.aplicar_ldraw(...)`. La cabeza y el torso estampado llevan su propio material, basado en el grupo «LEGO realista».

### Comprobación

- Matrices evaluadas frente a los atajos oficiales: menos de 0,05 LDU y menos de 0,1°.
- Alto de 4,0 BU.
- Prueba de muñeca: girar la mano y comprobar que el centro del agarre no se mueve.
- Stills con EEVEE de frente, 3/4 y perfil.

### Cara animada

- **Capas:** base del personaje (barba pintada, mejillas), cejas, ojos y boca.
- **Boca:** se elige por la envolvente de `tiempos.json`, con los umbrales del cómic (0,18 y 0,6).
- **Expresión:** parpadeos y emoción según el campo `emocion` de la línea o del personaje presente.
- **Respaldo:** si Cycles no actualizara el atributo de objeto en cada fotograma, se ponen claves en nodos Value del material de cada cabeza.

## Decorados, animales y luz

- **Terreno del piloto:** colinas de placas verde oliva y tan sobre baseplates, con caminos de *tiles* donde se camina para que los pasos no den saltos.
- **Colinas lejanas:** el Geometry Nodes «Desierto LEGO» (añadido con *append*; su `.blend` no se toca), con Dimensión de unos 200 para que el stud mida 0,8 BU.
- **Animales LDraw:**

  | Animal | Pieza |
  |---|---|
  | Cordero | 1569 |
  | Lana | 1570 (el encaje está por comprobar) |
  | Cabra | 95341 |
  | Cerdo | 87621 |
  | Camello | 88291 |
  | Caballo | 4493c00 (en lugar del burro, que LDraw no tiene) |

  - Acciones: pastar, andar a saltitos, correr, balar, temblar, seguir y cargada.
  - El rebaño de 99 se hace con instancias de Geometry Nodes, con pastar procedural cuantizado en dos.
- **Luz:** el HDRI CC0 de `buildings/descargas/cc0`, un sol según el momento (la búsqueda se hace al atardecer o de noche) y la iluminación de `lego_realista.iluminacion` adaptada a Cycles.

## Animación y cámara

- **Vocabulario de minifigura:**
  - quieto, hablar (automático), caminar (fase por distancia, sin patinar), correr, mirar, girar, señalar;
  - buscar (mano de visera), llamar, contar;
  - cargar con `agarre`, **cargar a hombros** (Child Of al torso: la imagen de Lc 15:5);
  - abrazar, celebrar, saltar, sentarse;
  - reverencia (en lugar de arrodillarse), triste, sorpresa, pensar, entregar/recibir, dormir.
- **En dos:** las poses, la cámara, las luces y el rebaño solo cambian en fotogramas impares. Se renderiza la mitad de fotogramas y cada uno se duplica, con el mismo resultado. `comprobar_en_dos()` avisa si hay claves en fotogramas pares. Sin desenfoque de movimiento.
- **Planos:**

  | Plano | Alto visible (BU) | Lente |
  |---|---|---|
  | general | 40 | 35 mm |
  | conjunto | 9 | 50 mm |
  | medio | 4,2 | 85 mm |
  | primer plano | 2,2 | 100 mm |
  | detalle | 1,1 | 100 mm |
  | macro | 0,6 | 100 mm |

  - Profundidad de campo de foto macro: f-stop real / 100, porque la escena está 100 veces a escala. **Hay que comprobarlo en el piloto.**
  - El foco va en la cabeza del actor objetivo.

## Fases de implementación

- **A. Recursos.** Sin proyecto; stills pequeños que aprueba el usuario.
  1. `minifig.py`: el pastor (medium nougat, túnica 36036, capucha 30381, cayado 95049), comparado con los atajos oficiales.
  2. `caras.py`: hoja de contactos con todas las bocas, ojos y cejas.
  3. Prueba de la cara animada: 6 fotogramas con el índice cambiando, en Cycles en la GPU.
  4. Poses: ciclo de paso en dos, la oveja a hombros y la prueba de profundidad de campo.
  5. Decorado: colinas, redil, olivo y rocas a la hora dorada, midiendo s/fotograma.
- **B. Integración.** Parámetros, envoltorios, `parabola.py`, `b_parabola.py`, `parabola.tsx`, los cambios de TTS, render, marca y subtítulos, el catálogo y las plantillas de `citas_nvi.json`.
- **C. Piloto, *La oveja perdida*.**

  ```
  python3 agente_comic.py todo --estilo parabola --parabola oveja_perdida
  ```

  Llega hasta la previa. Guion propuesto:

  | Escena | Contenido |
  |---|---|
  | E1 | El pastor cuenta en la puerta del redil («…98, 99»); en pantalla, «¿99 o 1?» |
  | E2 | Contexto de Lc 15:1-3 sobre los oyentes |
  | E3 | Falta una |
  | E4 | Búsqueda de noche; la oveja tiembla entre las rocas |
  | E5 | La lleva sobre los hombros |
  | E6 | Fiesta con los vecinos (Lc 15:6) |
  | E7 | Giro y Lc 15:7 en la tarjeta NVI |
  | E8 | CTA y plano espejo de E1 |

  Se espera a que el usuario diga «renderízalo», y después vienen el render, el montaje y la publicación.
- **D. Serie.** El plan de producción va en `comic/plan_parabolas.md`, ordenado por `riesgo_redes` y por los recursos que ya existan. Hacen falta prefabricados nuevos para cada parábola: el burro, el campo de trigo con semillas y pájaros, y la mesa del banquete.

## Verificación

- **Recursos:** las comparaciones numéricas van en el `INFORME` de cada script, y los stills se revisan uno por uno.
- **Guion:** `fidelidad.json` sin contradicciones, la cita con `verificado: true` y `CP.aviso_redes` limpio.
- **Audio:** `silabas_s` entre 4,7 y 6,7 en `tiempos.json`, y la transcripción comparada con el guion.
- **Imagen:** la hoja de la previa y `zonas_seguras.png`, revisadas por Gemini y por el usuario. `comprobar_en_dos()` limpio.
- **GPU:** `grep libnvoptix /proc/PID/maps` en el proceso que renderiza, y la estimación de `--medir 3`.
- **Final:** `ffprobe` (1080×1920, 24 fps, 45–60 s), −14 LUFS con `ebur128`, una transcripción del vídeo final y la portada con su recorte 4:5.

## Riesgos

| Riesgo | Cómo se resuelve |
|---|---|
| El atributo de objeto en Cycles fotograma a fotograma | Prueba A3; si falla, claves en nodos Value |
| Ejes y reflexión del importador | Se miden, no se suponen |
| Eje de la muñeca de 3820 | Prueba de giro |
| Encaje de 1569 con 1570 | Se comprueba en la fase A |
| Tiempo de render (biseles y studs) | `useLogoStuds=False`, instancias y `persistent_data` |
| Voces que derivan al acento de España | Se revisan a oído y se cambia la toma |
| El texto NVI y su aviso | Los confirma el usuario; el agente no los inventa |
| LEGO Fair Play | Nada de «LEGO» en el nombre del canal; se lleva el descargo en el copy |
| YouTube: «contenido para niños» y TikTok: etiqueta de contenido con IA | Se marcan en `publicacion.md` como decisiones del usuario al subir |
| Tener que crear la cuenta de Freesound | El usuario la crea y pasa el token |
