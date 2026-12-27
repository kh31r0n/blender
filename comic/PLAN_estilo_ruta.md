# Plan: estilo `ruta` (trayectos por carretera sobre un mapa de maqueta)

## Contexto

El usuario quiere vídeos que expliquen **viajes por carretera entre ciudades** (road trips, turismo) sobre un mapa 3D
con el estilo de las tres referencias de `~/Pictures/` (934dc9b1…, 016cdbc1…, 21d8e9d5…): diorama de plástico blanco
satinado, campos en verde menta, montañas blancas facetadas, agua en azul cobalto con orillas blancas, pueblos de
maqueta, árboles low-poly y etiquetas de cristal flotantes.

Decisiones tomadas (2026-12-16):
- **Geografía real:** origen y destino (y paradas opcionales) → OSM + relieve real + ruta de un enrutador.
- **Escala:** entre ciudades, de decenas a cientos de km.
- **Paleta mezclada:** base blanca, campos menta (img 1), agua cobalto (img 3), tarjetas de cristal (img 2).
- **Recorrido:** coche de maqueta que avanza por la carretera, más pines y tarjetas en las paradas. No lleva línea de luz ni comparativa.
- **Estilo nuevo `--estilo ruta`** (como parábola y anuncio), con voz TTS, datos vivos (km, horas, altitud) y subtítulos.
- **Bordes:** el terreno sigue hasta el horizonte y se funde en blanco con niebla y DOF (img 1).
- **Uso:** viajes y turismo. **Paradas:** Gemini elige 2-4 entre las candidatas reales de OSM; `--paradas` fija las que quiera el usuario.
- **Formato:** vertical 1080×1920, 45-60 s. **Vehículo por defecto:** coche blanco con acento cobalto.

Ejemplo de uso: `python3 agente_comic.py todo --estilo ruta --origen "Bogotá" --destino "Villa de Leyva"`.

## Arquitectura

Sigue el patrón de parábola: la lógica fuera de Blender va en `comic/ruta.py` y Blender en `comic/blender/b_ruta.py`.
El aspecto va en un módulo de tema aparte.

| Archivo | Qué hace |
|---|---|
| `comic/ruta.py` (nuevo) | Datos (geocodificación, ruta, relieve y OSM), proyección, candidatas, prompt, esquema y validación del guion, tiempos de voz, `motion.json` del HUD y textos, y revisión de la previa |
| `comic/blender/mapa_3d.py` (nuevo) | Geometría a partir de los datos: terreno con corredores tallados, agua, carreteras, campos, distribución de árboles y pueblos |
| `comic/blender/tema_mapa.py` (nuevo) | Aspecto del tema `menta`: materiales, coche, pines, tarjetas, luces, niebla y render |
| `comic/blender/b_ruta.py` (nuevo) | Etapas en Blender: `mapa`, `escena`, `animacion`, `previa` y `render` |
| `comic/motion/src/escenas/ruta.tsx` + `.meta` (nuevos) | HUD: odómetro, reloj, altitud con perfil y nombre de la carretera |
| `comic/comic_parametros.py` | `ESTILOS.append("ruta")`, PARAMS, `DEFAULTS_RUTA`, `TEMAS_RUTA["menta"]`, `es_ruta` |
| `comic/agente_comic.py` | `ETAPAS_RUTA`, `MODOS_RUTA`, `--origen/--destino/--paradas/--vehiculo` y el reparto por estilo |
| `comic/motion/src/project.ts`, `tipos.ts` | Registrar la escena `ruta` y sus tipos |
| `comic/README.md` («Estilo ruta»), `CLAUDE.md` | Documentación |
| `comic/referencias/ruta/` | Copia de las 3 imágenes de referencia |

**Etapas** (`ETAPAS_RUTA`): `datos` → `mapa` → `guion` → `audio` → `musica` (opcional, `--musica`) → `escena` →
`animacion` → `hud` → `subtitulos` → `textos` → `previa` → `render` → `montaje` → `publicacion`. `todo` se para en la
`previa`: el render solo se hace cuando el usuario lo pide. Como en el resto del agente, cada etapa versiona (`.v2`, `.v3`) y
`proyecto.json` apunta a la versión vigente.

## 1. Datos (`ruta.py`, etapa `datos`; sin IA)

Servicios libres y sin clave. Todo va a la caché `comic/descargas/mapas/<hash>/` y no se vuelve a pedir (como
`serpapi_mercado.py`). El User-Agent es genérico (`agente-comic-blender/1.0`), sin correo. Los JSON de fuera se leen con `python3 -I`.

1. **Geocodificación:** Nominatim (`/search`, 1 petición por segundo, `countrycodes` opcional). Si un nombre es ambiguo, se toma el de más importancia y se avisa.
2. **Ruta:** servidor demo de OSRM (`/route/v1/driving/…?overview=full&geometries=geojson&steps=true`). Da la polilínea, la distancia
   y la duración por tramo (`legs`) y los nombres y referencias de las vías (`steps`), que sirven para el HUD («Autopista Norte»).
   Por encima de 600 km avisa: el mapa sale demasiado grande.
3. **Caja del mapa:** bbox de la ruta + 15 %, y un **anillo lejano** del doble de tamaño para el horizonte con niebla.
4. **Relieve:** Terrain Tiles de AWS (Terrarium PNG, `elevation-tiles-prod/terrarium/{z}/{x}/{y}.png`). El zoom se elige por tamaño
   (~z10-12 en la caja y z8-9 en el anillo). Se decodifican con numpy + PIL fuera de Blender (`(R·256 + G + B/256) − 32768`),
   y una rejilla de ≤ 512×512 en metros locales se guarda en `mapa/relieve.vN.npy`.
5. **OSM:** una consulta Overpass por mapa.
   - **Caja:** vías motorway, trunk y primary; ríos (`waterway=river`); agua (`natural=water`, embalses) y `place=city|town|village` con población.
   - **Corredor de ~10 km alrededor de la ruta** (`poly:`): secondary y tertiary; `landuse=farmland|meadow|orchard|forest`
     y `natural=wood`; `tourism=viewpoint|attraction|museum`, `historic=*` y `natural=peak`.
   - Las geometrías se simplifican con Douglas-Peucker.
6. **Proyección:** equirectangular local centrada en la caja (sin pyproj). El lado mayor del mapa mide `ancho_mapa` (10 m de Blender).
   La exageración vertical es `auto`: el desnivel máximo queda en ~7 % del ancho.
7. **Derivados** (`mapa/datos.vN.json`):
   - Perfil de altitud por km de la ruta.
   - Candidatas a parada: pueblos y POI a menos de 3 km de la ruta, con su km, nombre y tipo.
   - Hora estimada en cada punto.
   - Mar: celdas del DEM ≤ 0 (Terrarium trae batimetría).
8. **Créditos:** «© colaboradores de OpenStreetMap (ODbL)», Terrain Tiles (Mapzen/AWS Open Data) y OSRM. Van en
   `creditos.txt`, en la cartela de cierre y en el copy de publicación.

## 2. Mapa 3D (`mapa_3d.py` + `tema_mapa.py`, etapa `mapa`)

Solo depende de `datos`, así que se construye una vez y se guarda en `mapa/mapa.vN.blend`. La escena la enlaza.

- **Terreno:** una malla triangulada desde la rejilla, con sombreado plano. Salen facetas en las montañas (img 1) y lo llano queda liso.
  - **Tallado de corredores** en la rejilla, antes de mallar:
    - Carreteras: perfil suavizado con pendiente máxima (desmonte y terraplén).
    - Ríos: un poco hundidos.
    - Lagos y mar: planos a su nivel.
  - **Material:** el plástico blanco de BlenderKit (`TA.material_arcilla`/`blenderkit_mat`), con un tinte menta muy pálido en
    las zonas bajas y llanas y blanco puro en laderas y cumbres.
  - **Anillo lejano:** a menos resolución, sin detalle de OSM, solo blanco.
- **Agua:** ríos en cinta (ancho según el tipo) y lagos/mar en polígonos de plástico azul cobalto brillante (`brillante` de BlenderKit),
  con orilla blanca redondeada (img 3).
- **Carreteras:** cintas blancas un poco elevadas sobre el corredor tallado, de ancho por categoría.
  - Puentes: donde la vía cruza agua, tablero recto entre los dos extremos.
  - Túneles: si OSRM o OSM lo indican, no hay cinta, se ponen bocas y el coche se oculta.
- **Campos (img 1):** los polígonos `landuse` de OSM y, donde OSM no tiene datos (frecuente en Colombia), parcelas procedurales en zonas
  llanas cerca de carreteras y pueblos, orientadas por la vía más cercana.
  - Son placas de 2-4 mm en 3-4 tonos menta, con surcos de cultivo en el shader (onda orientada por un atributo de giro de cada parcela).
  - Ninguna toca agua, carreteras ni pueblos.
- **Árboles (img 1 y 2):** Geometry Nodes (`Distribute Points on Faces` con un atributo de densidad + `Instance on Points`).
  - La densidad sale de bosque OSM, laderas y ruido, con máscara fuera de vías, agua, campos y pueblos.
  - Tres prototipos low-poly: conífera blanca, copa redonda lima y arbusto menta.
  - Se aplican las notas de `CLAUDE.md` sobre entradas del modificador e instancias evaluadas.
- **Pueblos y ciudades:** grupos de bloques blancos redondeados (`_caja_redonda` y `_objeto` de `tema_cobalto`) en una pequeña trama de
  calles orientada por la vía. El tamaño y la altura dependen de la población, y la ciudad grande lleva un hito.
  Nunca van sobre vías o agua (se comprueba contra las polilíneas).
- **Tema `menta`** (`CP.TEMAS_RUTA`, con la misma forma que `TEMAS_TECNICOS` para que `T.TEMA`, `material_arcilla` y `blenderkit_mat`
  funcionen al hacer `T.TEMA.update(...)` + `CP.PALETA_TECNICA.update(paleta)`).
  - **Paleta:** blanco `#F4F6F8`, nieve `#FBFCFD`, menta pálido `#E3F1EC`, menta `#A9DCC0`, campo `#8CCB8E`, lima `#7ED957`,
    cobalto `#1F5FE0`, azul `#2F7BEA`, hielo `#BBD3FF`, grafito `#1B2232`.
  - **BlenderKit:** los mismos materiales ya descargados del tema cobalto (`plastic_white_material`, `blue_plastic_glossy`,
    `frosted_glass_02`, `neon`, HDRI `studio_small_03`).

## 3. Guion (`ruta.py`, etapa `guion`; Gemini con `ia_vertex.llamar`)

- **Entrada:** el resumen de `datos` (km, horas, perfil, nombres de vías, candidatas con su km).
- **Esquema:**
  - `titulo`, `sinopsis` y `gancho {pregunta, texto_pantalla}`.
  - `paradas` (solo ids de candidatas; con `--paradas`, esas van fijas).
  - `escenas[]`, cada una con:
    - `tipo`: `panorama`, `tramo`, `parada` o `cierre`.
    - Ámbito: `desde_km` y `hasta_km`, o `parada`.
    - `lineas`: voz con emoción.
    - `camara`: `general`, `seguimiento`, `parada` o `aereo`, con su movimiento.
    - `tarjeta`: nombre y dato corto.
  - `datos`: cifras que el HUD resalta.
- **Validador:**
  - Las paradas existen y siguen el orden de la ruta, y los km de las escenas son monótonos y cubren la ruta.
  - Duración 45-60 s.
  - **Toda cifra de la voz o de las tarjetas sale de `datos`** (km, horas, altitudes, con tolerancia de redondeo; se reutiliza
    `CP.numero_texto`/`numeros_guion`).
  - Nombres de lugares solo de OSM. Con avisos como en los demás estilos.
- Prompt de guionista de shorts de viaje: gancho a los 0-3 s, caso concreto y cierre con `web_marca`. `guion_ejemplo()` sin IA para pruebas.

## 4. Escena y animación (`b_ruta.py` + `tema_mapa.py`)

- **Coche de maqueta** procedural: carrocería redondeada blanca con franja cobalto, cabina de cristal (`vidrio`) y ruedas que giran.
  `--vehiculo coche|moto|bus|camper`. Es más grande que a escala real (~0,1 m en un mapa de 10 m), como en la img 2.
  - Va por la polilínea de la carretera (altura del corredor + grosor de la cinta), orientado por la tangente y la normal del terreno.
  - Cada escena convierte su tramo de km en fotogramas: avanza a velocidad constante dentro de la escena y con suavizado al
    llegar a las paradas. Los saltos largos se hacen en plano general.
- **Pines:**
  - Origen, paradas y destino: alfiler cobalto con aro blanco y un **anillo de luz** en el suelo que late (img 2; `material_pulso`).
  - Tarjeta de **cristal esmerilado en píldora** (img 2): círculo con icono + nombre + «km 87 · 1 h 25». Texto 3D con la fuente
    de la marca (`marca.fuente`), siempre de cara a la cámara (`DAMPED_TRACK`/`LIMIT_ROTATION`).
  - Aparece con escala y fundido cuando llega el coche. Origen y destino quedan visibles en los planos generales.
- **Cámara** (`camara_minifig.suave`, `euler_hacia`, `claves_camara`):
  - `general`: ruta entera, oblicua a ~40°.
  - `seguimiento`: detrás o al lado del coche, baja, con tilt-shift (DOF corto sobre el coche, img 1).
  - `parada`: órbita lenta alrededor del pin.
  - `aereo`: picado sobre un tramo.
  - Transiciones suaves. La cámara se mantiene siempre por encima del terreno (muestreo de la rejilla + margen).
  - Encuadre vertical respetando las zonas seguras (`parabola.SEGURO`).
- **Luz y render:**
  - `TA.luces_estudio` (estudio high-key, sombras suaves, sin plataforma) + HDRI `BKM.mundo_hdri`.
  - `TA.render`: Cycles en la GPU con `gp_base.gpu_cycles`, Khronos PBR Neutral y denoise.
  - **Niebla:** pase Mist mezclado con blanco en el compositor (se amplía `mallas.brillo` con un `Mix` por el Mist).
    El inicio y la profundidad van por plano, según la distancia de la cámara.
- **Exportación para el HUD:** `escena/km_por_fotograma.json` (km, altitud, hora y vía por fotograma clave).

## 5. Voz, HUD, subtítulos, textos y montaje (se reutiliza lo que ya hay)

- **Audio:** se adapta `parabola.tiempos_voz` (solo narrador) con `audio_comic.voz_con_ritmo` y `gemini-2.5-pro-tts`, revisando
  `silabas_s` (memoria «voz con ritmo»). Música opcional con `--musica`, como en la parábola.
- **HUD (Motion Canvas, `ruta.tsx`):** franja superior de cristal blanco con odómetro, reloj de viaje, altitud con el perfil completo
  (el tramo hecho se rellena en cobalto y un punto avanza) y el nombre de la vía. Se alimenta de `km_por_fotograma.json` y se
  renderiza con `paneles_mc.renderizar` (`node render.mjs`).
- **Subtítulos** con `subtitulos_mc`. **Textos** (gancho y cierre) siguiendo `parabola.motion_textos`.
  **Marca:** `marca.capa_esquina`/`cartela_cierre`, con los créditos de OSM.
- **Montaje:** `parabola.montaje` y `pistas_audio` (película + subtítulos + textos + HUD + logo, normalizado a −14 LUFS). Se añade
  el HUD como capa más. **Publicación:** se adapta `parabola_publicacion`.

## 6. Fases con puntos de revisión (se enseñan imágenes y se espera el visto bueno)

1. **Datos + mapa estático:** `datos` y `mapa` con una ruta de prueba (Bogotá → Villa de Leyva, ~170 km, con relieve, embalse y pueblos).
   Renders fijos (general, cerca de una vía con río y pueblo) comparados con las 3 referencias. **Primera revisión del aspecto.**
2. **Coche, pines, tarjetas, cámara, niebla y DOF:** `guion_ejemplo` sin IA, y la hoja de previa.
3. **Guion de Gemini + voz + HUD + subtítulos + textos + montaje + publicación:** `todo` hasta la previa.
4. **Documentación:** README, `CLAUDE.md` y una memoria `ruta-mapas` (viajes y turismo, decisiones de arriba).

## Verificación

- `python3 -I comic/ruta.py --prueba`, sin red. Comprueba la proyección y su inversa, la decodificación de Terrarium con una
  tesela de muestra, Douglas-Peucker, el tallado del corredor (la vía nunca supera la pendiente máxima) y el validador del guion
  (rechaza una cifra inventada y una parada que no existe).
- `agente_comic.py datos --estilo ruta --origen … --destino …`: distancia y duración razonables y la caché llena. Una segunda
  ejecución no hace peticiones (lo dice el registro).
- Comprobaciones de la etapa `mapa`, en el informe:
  - Altura de la cinta frente al terreno a lo largo de la ruta (ni flota ni se hunde > 2 mm).
  - 0 árboles o edificios sobre vías o agua.
  - Número de instancias y tiempo de render de un fotograma.
- Comprobaciones de la animación:
  - Distancia del coche a la polilínea < 5 mm en cada fotograma y km monótono.
  - La cámara nunca queda bajo el terreno.
  - Las tarjetas salen dentro de las zonas seguras.
- GPU: `grep libnvoptix /proc/PID/maps` durante el render de la previa.
- Mirar los PNG de cada fase (Read) antes de enseñarlos. `todo` se para en la previa y no se renderiza hasta que el usuario diga «renderízalo».
