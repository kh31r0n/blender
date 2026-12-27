# Proyecto: animación LEGO en Blender

El usuario escribe en español: responde en español. Antes de tareas grandes suele pedir "hazme preguntas", así que haz una ronda corta de preguntas con opciones.

## Entorno

- **Blender 5.2.2:** instalado solo para el usuario en `~/.local/opt/blender`. El ejecutable es `~/.local/bin/blender`. La carpeta `~/blender/blender-5.2.2-linux-x64` es el tarball original y ya no se usa.
- **Modo sin interfaz:** trabaja siempre así: `blender -b archivo.blend -P script.py`, o `--python-expr`. No abras la interfaz gráfica, porque saldría en la pantalla del usuario.
- **GPU:** RTX 4060 (hay también una Intel UHD 770 integrada). EEVEE (`BLENDER_EEVEE`) y Cycles funcionan con `-b`. Desde el 2026-11-08 el usuario pide **Cycles en la GPU** para el agente de cómic (`gp_base.configurar_escena`, parámetro `motor`, por defecto `cycles`).
- **Node 24 y Motion Canvas:** Node está en `~/.local/bin/node`. El proyecto de los paneles es `comic/motion` (instalar con `npm ci`; versiones exactas, Motion Canvas 3.17.2). Se renderiza sin interfaz con `node render.mjs`, que abre `/usr/bin/google-chrome` con `playwright-core` (no descarga navegadores).
- **LDraw:** la biblioteca está en `~/ldraw`. El add-on ImportLDraw v1.3.0 está activado (módulo `io_scene_importldraw`). Se usa así: `bpy.ops.import_scene.importldraw(filepath=..., ldrawPath="/home/kheiron/ldraw")`. Crea un objeto `LegoGroundPlane` que hay que borrar, y su escala es 1 LDU = 0.0004 m (un ladrillo 2×4 mide 0.032 m).
  - **Guarda las últimas opciones usadas** en `ImportLDrawPreferences.ini`. Pasa siempre `realScale`, `defaultColour`, `useLogoStuds` y `bevelEdges` de forma explícita.
  - **Cambia el motor de la escena a Cycles** (CPU, 4 096 muestras). Después de importar, vuelve a poner `scene.render.engine = 'BLENDER_EEVEE'`.
  - **Al importar un `.dat` suelto**, el color "16" sale con `defaultColour`, que por defecto es "4" (rojo).
  - **Reutiliza mallas y materiales por nombre**, incluso de bibliotecas enlazadas. Importa en un archivo limpio y añade las mallas desde ahí.

## Estructura (`~/blender/anim`)

- `Minifigures.blend` es la importación de Mecabricks de `_The Chosen_ Custom Minifigures.zmbx`: 5 figuras y 65 piezas. **No lo sobrescribas.**
- `Minifigures_rig.blend` es la salida de `scripts/rig_minifigs.py`. El uso, el diccionario `FIGS` y los controles están en `scripts/README.md`.
- Otros archivos del proyecto: `ladrillo.*`, `ola_geonodes.*` y `edificio_lego.*` (ejemplos con LDraw y Geometry Nodes).

## Estructura (`~/blender/buildings`)

- `Nitro.blend` es la importación de Mecabricks de `Nitrody City! IV.zmbx`: unos 6 edificios y 10 463 piezas. La torre-hotel blanca y negra ocupa x∈[-140, -50] y z∈[-444, -138] mm. **No lo sobrescribas.**
- `Edificios_GN_marquesina_v2.blend` es la salida actual de `scripts/edificios_gn.py`: el grupo Geometry Nodes "Edificio LEGO", hecho con piezas LDraw y materiales de Mecabricks, con la marquesina del hotel. Los parámetros y la estructura están en `scripts/README.md`. `Edificios_GN.blend` y `Edificios_GN_marquesina.blend` son versiones anteriores que se conservan.
- `Ciudad_realista.blend` es la ciudad completa en "plástico LEGO fotografiado" para EEVEE. La genera `scripts/ciudad_realista.py`, que también crea `Nitro_realista.blend`, `Modulares_OMR_realista.blend` y `Piezas_realista.blend`. El shader común está en `scripts/lego_realista.py` y los recursos CC0, en `descargas/cc0/` (créditos en `LEEME.md`). Los detalles están en el README.
- La marquesina de la entrada de Nitro (sobre el porche, en la cara -X del hotel) está en x≈-136 y z∈[-304, -240] mm, a y=60.8: pendientes 3037/3045, placa 3666 con verja 3633 y pináculos 59900 + 78258.

## Estructura (`~/blender/desert`)

- `Desert1.blend` (= `Desert Arch.zmbx`), `Desert Hill.blend` y `Desert landscape.blend` son las referencias de Mecabricks. **No las sobrescribas.** Los `crear_desierto_*gn*.py` v1/v2 y sus `.blend` son intentos anteriores que se conservan.
- `Desierto_LEGO_GN_v3.blend` es la salida de `crear_desierto_lego_gn_v3.py`: el grupo Geometry Nodes "Desierto LEGO", con las piezas construidas dentro del grupo y todo en instancias.
- Los parámetros están en `desierto_parametros.py`. Las previsualizaciones y comprobaciones se hacen con `previa_desierto_v3.py -- --comprobar`.
- `agente_desierto_gemini.py` es el agente Gemini: Vertex AI, cuenta `jjimenez@neosecure.com` y proyecto `project-b62861f4-f767-4aff-9f5`; no cambia la cuenta activa de gcloud.
- Los detalles están en `desert/README.md`.

## Estructura (`~/blender/comic`)

- `agente_comic.py` es el agente de animación. Sus estilos principales son tres: `--estilo comic` (historias con personajes y colores vivos), `--estilo tecnico` (explicativo isométrico de un objeto, a partir del vídeo de `referencias/yt_88DXBq8baS4`) y `--estilo anuncio` (anuncios de belleza sin voz; abajo). Más abajo están también `parabola` y `remake`.
  - Temas del técnico (los tres últimos de la lista, `arcilla`, `cobalto` y `hormigon`, son de maqueta fotografiada):
    - `--tema clasico`: papel y paleta apagada.
    - `--tema iconos`: set de iconos isométricos de `referencias/iconos/` (blanco, lateral azul claro, lima, contorno negro grueso).
    - `--tema neon`: maqueta de infraestructura de `referencias/maqueta_neon/`, con peanas luminosas, mangueras de neón y colores vivos.
    - `--tema cyberpunk`: como `escenes/Cyberpunk_fixed.blend`, con mallas 3D, material toon, Line Art y EEVEE (lo impone el tema). Lo dibuja `comic/blender/tema_cyberpunk.py`.
  - Gancho (`--gancho dolor|contraintuitiva|reto|auto|ninguno`): el vídeo técnico abre con una pregunta en voz y en pantalla (sin cartela de título delante) y sigue un caso concreto (`caso`) de principio a fin.
  - Workflow visible (`datos_vivos`, `pasos_ciclo`, `comparativa`; modo `enriquecer` para un guion existente): datos con números que cambian junto a los componentes, pasos numerados del ciclo que se encienden y gráfica comparativa final en el montaje.
  - Reglas comunes del estilo técnico: las piezas nuevas aparecen en dos tandas como mucho por escena, el resalte sale con fundido y a la vez en todas, los carteles se recolocan para no chocar ni tapar, y las fichas de un contenedor llegan por su manguera. Con `--icono-flujo biohazard`, las alertas que viajan por las mangueras son biohazards de colores.
    - `--tema cristal`: piezas de cristal con bordes de luz, líneas finas con nodos, circuito y paleta azul con acentos por función; render con Cycles en la GPU.
    - `--tema arcilla`: diorama de ingeniería futurista (referencias en `comic/referencias/arcilla/`), **todo malla, sin Grease Pencil ni Line Art** (tampoco efectos ni cartelas). Un solo plástico con mapa de normales (`Plastic004` de ambientCG) para todo lo opaco, en el que solo cambia el color; acrílico solo en lo transparente (cintas, filos, tarjetas, fichas); piso claro mate con plataforma gris; la plataforma y las piezas, con luz de estudio (principal detrás a la derecha a 68°, más relleno, cenital, contra y frontal sin sombra), que no da al piso; el piso, solo con un sol de ventana a 38° y sombras de hojas de árbol que se mecen (`sombras_plantas`, mallas ocultas a la cámara; reparto por light linking en `tema_arcilla.luces_estudio`); marcos moldeados y líneas continuas en los adornos; Khronos PBR Neutral, teleobjetivo con perspectiva y ángulo elegido por plano, profundidad de campo y órbita lenta; Cycles en la GPU.
    - `--tema cobalto`: diorama isométrico blanco y azul cobalto (referencias en `comic/referencias/cobalto/`). Deriva de arcilla y usa sus superficies de maqueta fotografiada, con plástico lacado para los azules. De BlenderKit quedan el neón de lo que emite (chispas, líneas de luz) y el HDRI de estudio del fondo: los descarga `comic/blenderkit.py` (API pública, sin cuenta para los gratuitos) a `comic/descargas/blenderkit/` y los adapta `blender/blenderkit_mat.py`. Hasta el 2026-12-24 todos sus materiales eran de BlenderKit; falta que el usuario diga si los prefiere. Mangueras con flujo: tubos de cristal con bolas (`fichas_sep`); sin flujo: líneas de luz con pulso. Paneles de datos de cristal, suelo y plataforma con rejilla, y una ciudad de maqueta alrededor (edificios, depósitos, esferas, árboles y personas). Interior de habitación (referencia `comic/referencias/pin_1102044971367872971/`): paredes curvas en rincón detrás de la maqueta y sol por una ventana con parteluz y árboles fuera que se mecen; ninguna sombra de la ventana ni de las hojas a menos de 0,5 m de la plataforma (`margen_plantas`), y el sol de la ventana no ilumina la maqueta (light linking, solo piso y paredes). Lo dibuja `comic/blender/tema_cobalto.py`.
    - `--tema hormigon`: estudio de hormigón gris (referencias en `comic/referencias/tema_nuevo_20261224/`, pedido el 2026-12-24): losas grafito que flotan, componentes blancos y naranjas, cintas naranjas planas con galones y titulares azul muy oscuro sobre el gris. Deriva de arcilla. Lo dibuja `comic/blender/tema_hormigon.py`.
  - **Maqueta fotografiada** (`TEMA["foto"]`: arcilla, cobalto y hormigon; pedido el 2026-12-24, memoria `temas-maqueta-fotografiada`): superficies propias con mapas de normales CC0 (`blender/superficies.py`), que sustituyen a los plásticos y cristales de BlenderKit de cobalto y al Leather039 de arcilla; 28 componentes detallados (`componentes_cat.py`, `blender/componentes.py`); etapa `arte` (director de arte, `arte.py`); revisor que mide cada plano (`blender/metricas.py`) antes de que opine Gemini, y paneles y subtítulos de diseño editorial (`CP.editorial`). 48 muestras, ≤ 5-6 s por fotograma a 1080×1920. **Sin probar con Gemini real** (facturación de Vertex desactivada, 2026-12-26). Detalles, estado y cómo probarlo en `comic/README.md` («Dirección de arte y maqueta fotografiada»).
  - Tiene objetos-icono prefabricados (forma `icono` + `modelo`) en `comic/iconos_3d.py`.
- **Estilo anuncio** (`--estilo anuncio --fotos <carpeta>`; `comic/anuncio.py` y `comic/blender/b_anuncio.py`): anuncios verticales de 15-20 s de productos Mary Kay para Reels, TikTok y WhatsApp de la consultora **maritbar** (`--firma maritbar`, `--web-marca maritbar.com`, `--pie-firma`). Sin voz: música y textos en pantalla. El usuario lo pidió el 2026-11-22.
  - Etapas: productos, guion, musica, objetos, animacion, textos, previa, render, montaje y publicacion.
  - Los productos se modelan desde las fotos del usuario (`blender/producto_3d.py`, con la foto proyectada de frente) y se guardan en la biblioteca `comic/productos/`.
  - La música la genera el usuario en Higgsfield (ElevenLabs Music v2.5): la conexión MCP de Higgsfield solo lee y su API pública no tiene audio. El modo `musica` escribe el prompt y, con `--musica <archivo|URL>`, baja la pista y corta las escenas en el pulso. No descargues nada de Higgsfield por tu cuenta (lo pidió el usuario el 2026-11-22): la pista o el archivo te los pasa él.
  - Tema `playa` (agua y sol, `blender/tema_playa.py`): arena rosada bajo una lámina de agua turquesa. Las cáusticas las dibuja la superficie del agua solo para los rayos de sombra, y los reflejos del agua ven un cielo turquesa en vez del HDRI. Lleva conchas y piedras.
  - Agua en movimiento (el usuario la pidió el 2026-11-22 «con las físicas de Blender»): oleaje con el modificador Ocean y ondas con una zona de simulación de Geometry Nodes que se hornea a disco (ver la API abajo).
  - Lo que el usuario pidió después: «olas del mar con espuma», en concreto una ola que rompe contra los productos (efecto `ola`, Mantaflow con partículas de espuma). Sin cáusticas, porque «parecen venas de la piel». Arena del fondo con ondulaciones (Poly Haven *Aerial Beach 01*), rosa claro y con las crestas paralelas a la orilla y a las olas.
  - Detalles en `comic/README.md` («Estilo anuncio»).
- **Estilo parábola** (`--estilo parabola --parabola <id>`; `comic/parabola.py` y `comic/blender/b_parabola.py`): shorts verticales de 45-60 s de las parábolas de Jesús con minifiguras LEGO de piezas LDraw (`blender/minifig.py`, biblioteca `comic/lego/piezas_minifig.blend`), caras animadas (`caras.py`), decorados de ladrillos (`blender/decorados_biblicos.py`: campo, pedregal y aldea, con sus sitios) y animación en dos (`blender/animar_minifig.py`, `blender/camara_minifig.py`). Lo pidió el usuario el 2026-12-10 (memoria `parabolas-lego`).
  - **Jesús no aparece** (el validador lo impide). Catálogo en `comic/parabolas.json`; la fidelidad se comprueba contra la RV1909 (dominio público). El texto NVI de la cita lo pone el usuario en `comic/citas_nvi.json` (`verificado: true`); Gemini nunca lo escribe.
  - Etapas: catalogo, guion, fidelidad, personajes, audio, efectos (Freesound CC0, token en `~/.config/agente_comic/freesound_token`), musica, escena, animacion, subtitulos, textos, previa, render, montaje y publicacion. `todo` se para en la previa: el render, solo cuando el usuario lo pida.
  - Render para postproducción (lo pidió el usuario el 2026-12-11):
    - Imagen por imagen a 1440×2560 con 256 muestras: EXR multicapa (PIZ, con profundidad, normales y Cryptomatte) más PNG de 16 bits.
    - Se renderizan los impares; los pares son enlaces duros.
    - Va en el **HDD** (`carpeta_render`, `sdb2` montado con `udisksctl`), y el proyecto guarda un enlace simbólico.
    - El montaje saca el MP4 a 1080×1920 y un paquete de postproducción: capas con alfa, audio por pistas, mezcla, `.srt` y línea de tiempo `.otio` para DaVinci Resolve.
    - El versículo va en los subtítulos, con la misma letra.
  - Limitaciones de minifigura: los brazos solo giran hacia delante y atrás; las capas de tela de LDraw son planas. Detalles en `comic/README.md` («Estilo parábola»).
  - Bocas con visemas (parámetro `lipsync`; modo `visemas` para un `tiempos.json` ya hecho): la etapa `audio` analiza las líneas de los personajes con LipSync LEGO (abajo) y `b_parabola.py` usa los `visemas` de cada línea. Sin ellos, la boca sigue la envolvente.
- **Estilo remake** (`--estilo remake --video URL --tramo mm:ss-mm:ss`; `comic/remake.py`, `comic/blender/b_remake.py`, `remake_anim.py` y `decorado_templo.py`): rehace plano a plano un tramo de vídeo con minifiguras (Mecabricks + LDraw) y el audio original. Lo pidió el usuario el 2026-12-12 con *The Chosen* (memoria `remake-the-chosen`); en este remake Jesús sí sale en cuadro.
  - Etapas: referencia, reparto (`--asignar`), planos, audio, escena, animacion y previa (hojas original | LEGO); faltan render y montaje.
  - Cámara por plano a partir de las cajas de cara de Gemini; los demás personajes se recolocan en cada plano; la multitud que tapa se oculta con claves por plano. Detalles en `comic/README.md` («Estilo remake»).
- Modos: materiales, biblioteca, 0 guion, detalles (estilo técnico: adornos decididos por Gemini, con `--referencia` de imagen), arte (temas de maqueta: cámara y componentes por escena), 1 objetos, 2 rig, 3 audio, paneles, subtitulos, 4 animacion, efectos, previa (con revisión de Gemini), 5 render, montaje, miniatura, publicacion, todo y estado. Los detalles están en `comic/README.md`.
- La tabla única de parámetros, la paleta, el vocabulario, los esquemas y la validación están en `comic_parametros.py`. Gemini (texto, TTS y transcripción) va en `ia_vertex.py`, con la misma cuenta que el agente del desierto. El audio y los tiempos están en `audio_comic.py`.
- Los scripts de Blender están en `comic/blender/`:
  - `gp_base.py`: utilidades GP.
  - `escenografia.py` y `personajes.py`: estilo cómic.
  - `tecnico.py` y `b_tecnico.py`: estilo técnico.
  - `mallas.py`: lo común a los temas de mallas y el reparto por `TEMA["piezas"]` a un módulo por tema: `tema_cyberpunk.py`, `tema_cristal.py`, `tema_arcilla.py`, `tema_cobalto.py` y `tema_hormigon.py`; los dos últimos derivan de arcilla con `from tema_arcilla import *`. Un tema nuevo de mallas es un módulo nuevo más su entrada en `mallas.MODULOS`.
  - `b_*.py`: etapas.
- **Paneles de datos con Motion Canvas** (estilo técnico, modo `paneles`, parámetro `paneles_mc`): los datos del caso, los pasos del ciclo, el gancho y la comparativa van en una franja arriba (vertical, `tam_panel` = 40 %) o una columna a la izquierda (horizontal), solo en las escenas con datos (`CP.escenas_con_panel`). Gemini diseña `paneles.json` (titular palabra a palabra con la voz + un visual de `CP.TIPOS_VISUAL`, sin cifras que no estén en el guion); `paneles_mc.py` lo pasa a `motion.json` y `comic/motion/render.mjs` lo renderiza en PNG con alfa (`paneles/fotogramas.vN/`), que el montaje pone encima de la película. Sin la etapa `paneles` hecha, Blender sigue dibujando los datos en 3D. Detalles en `comic/README.md`.
- **Subtítulos con Motion Canvas** (modo `subtitulos`, parámetro `subtitulos`, activo salvo en el estilo cómic): `subtitulos_mc.py` parte la voz de `tiempos.json` en bloques de 3–6 palabras (tiempos por sílabas, como los titulares) y el mismo proyecto `comic/motion` los dibuja (`src/escenas/subtitulos.tsx`, elegido por `tipo` en `motion.json`): mayúsculas con contorno y la palabra que suena en lima, en el tercio inferior. El montaje los pone en el canal 4 y escribe `final/final.vN.srt`; la cámara técnica deja libre esa franja (`hueco_abajo`).
- **Maqueta técnica** (`CP.ajustar_maqueta`, al validar el guion y en `objetos`): las mangueras con flujo miden al menos `largo_flujo` (1 m; separa las peanas con cortes por pasillos libres) y ninguna manguera aparece antes que los componentes que une. En los temas con mallas las mangueras no caen: se dibujan en 0,6 s con una chispa en la punta. En escenas con flujo, la cámara encuadra la manguera entera. `audio --toma-voz N` vuelve a sintetizar todas las voces.
- **Marca** (parámetro `marca`, por defecto el kit `~/Pictures/logo/vervux`; `marca.py`): logo pequeño abajo a la derecha todo el vídeo (por encima de los subtítulos), cartela de cierre con el logo y `web_marca` en lugar de «¡FIN!», y logo en las miniaturas, según la guía del kit (versión por fondo, área de protección, sin efectos). Va en el montaje: no hace falta volver a renderizar.
- **Difusión** (modos `miniatura` y `publicacion`, al final de `todo`): 3 miniaturas con titular y cifra del guion sobre un render de la maqueta (Blender + Motion Canvas; 1080×1920, 1920×1080 y 1280×720) ordenadas por Gemini según su probabilidad de clic, y el copy por plataforma (`copy_*.txt`), títulos alternativos y una revisión para redes sin aplicar (`publicacion.md`). LinkedIn: copy del perfil personal con el ángulo de `audiencia_redes` (red de ciberseguridad y TI) y la web en el primer comentario, `corte_linkedin.mp4` de ~`corte_redes` s (40) cortado del final y `carrusel_linkedin.pdf`.
- **Modelos prediseñados** (estilo técnico, modo `modelo` o `--modelo-3d auto|polyhaven:<id>|<url de Sketchfab>|<archivo>`): `modelos_3d.py` busca en Poly Haven (CC0) y en Sketchfab, que necesita token en `~/.config/agente_comic/sketchfab_token`. Gemini elige el modelo, `blender/b_modelo.py` lo convierte en partes y se dibuja con GP (`forma: malla`). Lo descargado va en `comic/descargas/modelos/`.
- Cada proyecto vive en `comic/proyectos/<fecha>_<descripción>/`. Las etapas nunca sobrescriben: crean `.v2`, `.v3`, y `proyecto.json` apunta a la versión vigente. `biblioteca/` se regenera con los modos materiales y biblioteca.

## Extensión LipSync LEGO (`~/blender/lipsync_lego`, v0.2.0)

- **Qué hace:** lipsync con un audio pregrabado (Vosk sin conexión `vosk-model-small-es-0.42`, G2P del español latino y 10 visemas `reposo`, `MBP`, `FV`, `A`, `E`, `I`, `O`, `U`, `L` y `C` por 16 familias emocionales) **más catálogo amplio de 31 expresiones faciales** y actuación facial completa (con o sin audio: cejas/ojos asimétricos, mirada 2D X/Y, detalles `rubor`, `rubor_intenso`, `lagrimas`, `llanto`, `sudor`, `ojeras`, `furia_marca`, parpadeo automático y mirada viva). El catálogo canónico está en `lipsync_lego/nucleo/catalogo.py`; los atlas LEGO los genera `comic/caras.py` y los sincroniza a `lipsync_lego/assets/`.
- **Adaptadores:**
  - `minifig_ldraw`: cara completa v2 en el material `MF cara` (`idx_cejas`, `idx_ceja_der`, `idx_ojos`, `idx_ojo_der`, `idx_extra`, `mirada`, `mirada_y`, `idx_bocas`, `idx_visema`, `idx_emocion_boca`, `lipsync_activo`).
  - `mecabricks`: modo **híbrido** (`completa` por defecto o `solo_boca`). Borra por componente exacta ojos, cejas y boca en `<decal>_sin_cara.png` (respetando barbas, barba de tres días, patillas, arrugas y cicatrices) o solo la boca en `<decal>_sin_boca.png`, y proyecta todas las capas animadas del catálogo a altura física real.
  - `kontari`: personajes ilustrados de Cuentos Kontari (`cuentos/rostro_catalogo.py`, los 7 estilos de `pintar.py`: `anime`, `papel`, `acuarela`, `cuaderno`, `tinta`, `gouache` y `hojas`, incluidos secundarios y animales; los 5 amigos gigantes llevan `no_habla = True`).
  - `propiedad`, `shape_keys` (nombres propios, Preston Blair u Oculus), `imagen` y `objetos`.
- **Instalación:** `blender --command extension build --source-dir lipsync_lego --output-dir dist` y después `install-file -r user_default --enable dist/lipsync_lego-0.2.0.zip`. Reinstala tras cada cambio. Las wheels van en `lipsync_lego/wheels/`.
- **Uso sin interfaz:** `blender -c lipsync analizar|lote|aplicar|preparar|expresion|crear-kontari|catalogo|modelo`. `aplicar`, `preparar`, `expresion` y `crear-kontari` siempre escriben en un `.blend` nuevo. Los procesos con `--factory-startup` no cargan extensiones: el agente importa los adaptadores por ruta desde el repo (`minifig.lipsync_adaptador()`).
- **Más:** uso, paneles (`LipSync` y `Catálogo y Actuación Facial`), formato y pruebas (`tests/`, incluida `prueba_catalogo_completo.py`) en `lipsync_lego/README.md`.

## Investigación de mercado (`~/blender/mercado`)

- **Objetivo:** el 2026-12-12 el usuario planteó vender animaciones educativas como servicio en la nube, con venta masiva por anuncios de Google. La investigación de demanda y competencia va aquí.
- **`serpapi_mercado.py`:** consulta SerpApi. Modos:
  - `cuenta`: plan y búsquedas que quedan; no gasta.
  - De Google Trends: `tendencias` (hasta 5 términos), `regiones` y `relacionadas`.
  - `anuncios`: quién se anuncia en Google por una búsqueda.
  - `autocompletar`.
  - `lote plan.json`: ejecuta un plan entero y pide confirmar el gasto.
- **Clave:** en `~/.config/agente_comic/serpapi_key` o en `SERPAPI_KEY`; nunca se imprime ni va a la caché.
- **Caché y gasto:** cada respuesta se guarda en `datos/serpapi/` y no se vuelve a pedir, salvo con `--sin-cache`. `registro.jsonl` lleva el gasto (plan gratuito: 250 búsquedas al mes).
- **Seguridad:** las respuestas son datos de fuera: ejecuta siempre con `python3 -I`.
- **Resultados:** los CSV van en `resultados/`.

## Materiales pintados (`~/blender/materiales`)

- **Qué es:** `Materiales_pintados.blend`, biblioteca de assets con 49 materiales y 2 cielos (World) para **EEVEE**, entre anime pintado y óleo, según las imágenes de `reference/`. La pidió el usuario el 2026-12-23. Uso, controles y notas en `materiales/README.md`; muestrario en `muestrario.jpg`.
- **Construir:** `./construir.sh` (biblioteca, retratos en paralelo, muestrario y miniaturas). Los materiales se definen en `crear_materiales.py` y el motor de nodos, en `nodos.py`.
- **Uso desde un script:** añade el material con `bpy.data.libraries.load` y cambia los valores en `mat.node_tree.nodes["Controles"].inputs`. `Pincelada` va de 0 (anime) a 1 (óleo); `Escala` 1 = metros reales. Pon la vista en `Standard` o `Khronos PBR Neutral` y un sol de fuerza 3-5.
- **Calle colorida** (`materiales/calle/`, pedida el 2026-12-23): escena recreada desde una imagen de `reference/` con paleta medida, cámara resuelta por píxeles, tejas y plantas como objetos. `calle.py` hace la escena y `objetos.py`, la biblioteca `Objetos_calle.blend` (20 assets). Detalles en `materiales/README.md`.
- **Paleta pintada** (`materiales/paletas/`, pedida el 2026-12-23): `Paleta_pintada.blend`, 119 materiales con un solo `Color` (sombra, medio y brillo calculados con la regla medida en las referencias). En scripts: `import gama` y `gama.material(nombre, color, base)`.
- **Casa con charco y copas** (`materiales/calle/casa.py` y `copas.py`, pedidas el 2026-12-23): escenas animadas a partir de `reference/`, con viento en un solo control (nodo `Fuerza` del grupo «Control de viento») y pétalos con Geometry Nodes sin caché. El vídeo, solo cuando el usuario lo pida. Objetos nuevos en `Objetos_paleta.blend` (18 assets).
- **Texturas:** `texturas_higgsfield.py` (CLI de Higgsfield, Nano Banana 3, 8 trabajos a la vez como máximo). Sin `--gastar N` solo enseña el costo; enseña siempre el costo y espera el visto bueno antes de gastar.

## Tema anime (`~/blender/anime`)

- **Qué es:** personajes 3D con acabado de ilustración anime a tinta, en EEVEE y con los colores de la Paleta pintada (`materiales/paletas/gama.py`). Lo pidió el usuario el 2026-12-26, empezando por Jesús. Todavía no está conectado al agente de cómic. Uso, controles y notas en `anime/README.md`.
- **Versión 3 vigente.** Desde `anime/`, ejecuta `./construir.sh v3` para generar `Jesus_anime_v3.blend`, `jesus_v3_hoja.jpg` y `jesus_v3_comparacion.jpg` con los scripts de `anime/v3/`. Con `SAL=/tmp/prueba-jesus ./construir.sh v3` se genera una copia aparte. Sin argumentos, el constructor sigue generando la v4.
- **Verificación de la v3.** Consulta [anime/v3/README.md](anime/v3/README.md) para ver las medidas frente a la v2 y los límites de las dos poses. El constructor comprueba el agarre, la manga y las siluetas. Desde `anime/`, ejecuta `blender -b --factory-startup -P medidas/medir_diferencias.py` para revisar aparte la nariz, la mejilla, los bordes, el brillo y la tinta. Comprueba los originales de las versiones anteriores con `sha256sum --check v3/originales.sha256`.
- **Versión 4 (pintado), a medias:** otra IA (Antigravity) hizo las etapas 0 a 5 de 10 de `anime/PLAN_pintado.md`, sobre la cabeza vieja. No sigas desde `Jesus_anime_v4.blend`: parte de `Jesus_anime_v6.blend` y lee antes el «Estado» del plan. Son `pintado/`, `Jesus_anime_v4.blend` y los cambios de `construir.sh`, `ropa.py`, `jesus.py` y `tema_anime.py`. Los scripts de la v3 están en `anime/v3/`.
- **Cabeza por capas** (`anime/capas/`, pedida el 2026-12-26): el usuario quiere el busto calvo primero y, con su visto bueno, el pelo, la barba y las cejas como piezas aparte. `./capas/construir.sh` genera `Jesus_calvo.blend` (aprobado: no lo cambies). `./capas/construir_pelo.sh` le pone el pelo, la barba y las cejas en un archivo nuevo, `Jesus_cabeza_v2.blend`, con `jesus_cabeza_v2_comparacion.jpg` y el control `pelo_en_frente` (cuánto baja el pelo sobre la frente; `Jesus_cabeza.blend` es la versión anterior). El usuario aprobó `Jesus_cabeza_v2.blend` el 2026-12-26: no lo cambies. `./capas/construir_union.sh` la une al cuerpo y la ropa de la v3 en `Jesus_anime_v5.blend` (con `jesus_v5_hoja.jpg`, `jesus_v5_comparacion.jpg` y comprobaciones); falta su visto bueno. `./capas/construir_ropa_pintada.sh` pone sobre la v5 las sombras y los brillos pintados de la túnica y el manto, sin cambiar la geometría, en `Jesus_anime_v6.blend`; falta también su visto bueno. `./capas/construir_pintado.sh` completa las etapas 6 a 10 sobre la v5 en `Jesus_anime_v7.blend` (24 láminas en `construido/laminas_v7/` para túnica, manto, manos/pies, cuerda y sandalias, sin tocar cabeza ni geometría, con `jesus_v7_hoja.jpg`, `jesus_v7_comparacion.jpg`, `jesus_v7_pintado.jpg`, `jesus_v7_giro.jpg`, `comprobar_union.py` y `medidas/medir_pintado.py`); **la v7 está pendiente del visto bueno del usuario**. `sha256sum --check capas/aprobados.sha256` comprueba que nada de lo anterior cambió. Detalles en `anime/README.md`.
- **Versión 2 conservada.** `Jesus_anime_v2.blend` y sus láminas siguen en `anime/`. Los scripts y las medidas originales están en `anime/v2/`.
- **Versión 1:** `Jesus_anime.blend` y `Jesus_lago.blend` se conservan. Sus scripts están en `anime/v1/`.
- **Valle del olivo** (`anime/valle/`): la única versión vigente es `Valle_del_olivo.blend` (31 planos, pedido el 2026-12-26: «solo quiero una»); la genera `unificar.py`. Lo demás está en `valle/legacy/`. No crees variantes `.blend` nuevas en `valle/`. Detalles en `anime/valle/README.md`.
- **[Templo de Jerusalén](anime/templo/README.md)**. El modelo completo es `anime/templo/interiores/Jerusalen_interiores.blend` (21 escenas). La base de cinco exteriores es `anime/templo/Templo_de_Jerusalen.blend`. El usuario pidió priorizar la Biblia sobre las ilustraciones para el Segundo Templo en tiempos de Jesús. Consulta los [criterios y controles](anime/templo/interiores/README.md) y la [guía visual](anime/templo/Guia_del_templo.pdf). **Versión 2 («fondo pintado»), aprobada el 2026-12-26 (no la cambies):** `Jerusalen_interiores_v2.blend` y `Templo_de_Jerusalen_v2.blend`, con las tomas 03, 06, 13 y 20 en `Antes_y_ahora.jpg`; las demás llevan los materiales nuevos y solo se pulen si el usuario lo pide. Los scripts de `anime/templo/` generan la v2 y los de `anime/templo/v1/`, la original, cuyos `.blend` no se tocan.
- **Antagonista y personajes de traje** (`anime/personajes/`, pedido el 2026-12-26 a partir de dos dibujos del usuario): `Antagonista.blend`, con cinco poses, la caminata y 16 controles de cara, y `Antagonista_calvo.blend`, sin pelo ni barba. Corregido el mismo día con tres hojas nuevas del usuario (orejas, pelo por detrás y traje) y después con los detalles pintados que pidió (pliegues, sombras y brillos; la versión anterior está en `v1/`). Pendiente de su visto bueno. Otro hombre del mismo físico es una ficha JSON (cara, peinado, barba, colores y piezas que no lleva) que monta `personaje.py`; `Ejemplo_marino.blend` lo demuestra. `./personajes/construir.sh` construye, mide y saca las láminas en 50 s. No cambia nada de Jesús. Detalles y límites en `anime/personajes/README.md`.
- **Pescador y hombres del pueblo** (`anime/pueblo/`, pedido el 2026-12-26 a partir de una hoja del usuario y de dos hojas de cabeza): `Pescador.blend`, `Pastor.blend` y `Campesino.blend`, sobre un cuerpo robusto común, con 14 poses, 4 animaciones (caminar, remar, echar y recoger la red) y las prendas en colecciones que se ocultan. Pendiente de su visto bueno. Otro hombre del pueblo es una ficha JSON que monta `aldeano.py`; una hoja de cabeza nueva se pinta sobre el modelo con `cabeza_vistas.py` y `calco_cabeza.py`. `./pueblo/construir.sh` construye, mide y saca las láminas (3 min; con `caidas`, que simula antes la tela, 5 min). No cambia nada de Jesús ni de `personajes/`. Detalles y límites en `anime/pueblo/README.md`.
- **María y mujeres** (`anime/mujeres/`, pedido el 2026-12-26 a partir de siete hojas del usuario): `Maria.blend`, la madre de Jesús, con el manto que se pone y se quita (`manto` en el hueso `raiz`), cinco poses, la caminata y 16 controles de cara. Pendiente de su visto bueno. La versión embarazada no está hecha: el usuario pidió solo la normal. Otra mujer es una ficha JSON que monta `mujer.py`; `Ejemplo_vecina.blend` lo demuestra. `./mujeres/construir.sh` construye, mide y saca las láminas en 2 min. No cambia nada de Jesús, `personajes/` ni `pueblo/`. Detalles y límites en `anime/mujeres/README.md`.
- **Retocar el diseño:** todo va en píxeles de las imágenes, con sus cámaras resueltas. Tras cada cambio, mira `medidas/comparar_cara.py` y `medidas/comparar_cuerpo.py`.
- **Tema:** `tema_anime.py` (`figura`, `tela`, `linea`, `plano`, `sol`, `render`). Solo usa colores de la gama; no metas valores sueltos.
- **Poses:** en números en `poses.py`. La ropa de la v3 está modelada en «Con el manto». Las poses de sentado o arrodillado necesitan otra forma de la ropa.

## Cuentos infantiles de Kontari (`~/blender/cuentos`)

- **Qué es:** el dibujo de los cuentos de `kontari.co/cuentos/`, pedido el 2026-12-23 (memoria `cuentos-kontari`). `pueblo.py` → `cuentos.json` (3 a 6 años; sus objetos, en `definicion.py`) y `mayores*.py` → `mayores.json` (7 a 10) y `gigantes*.py` → `gigantes.json` («Amigos gigantes», 3 a 6, con un animal enorme a elegir entre cinco) describen 160 protagonistas por libro, secundarios, objetos y poses; los leen la web (HTML y CSS) y Blender. La cara y las manos son comunes (`rostro.py`) y el esqueleto con los ciclos de movimiento sale de `cuentos_movimientos.py`. Uso en `cuentos/README.md`.
- **Antes de tocar nada, lee `cuentos/GUIA_IA.md`:** estado, decisiones, contratos entre los tres repositorios, recetas, errores ya resueltos y pendientes. Mantenla al día.
- **Siete estilos** con la gama de `materiales/paletas/`. El libro decide: `anime`, `papel` y `acuarela` (3 a 6, páginas 4:3) y `cuaderno` (3 a 6, doble página, con vista de álbum); `hojas` («Amigos gigantes», doble página); `tinta` y `gouache` (7 a 10, doble página con zona lisa para el texto). Cada estilo tiene su pareja de letras.
- **Probar:** `cuentos/pruebas/local.sh` (sin coste; `--real` usa Gemini). Tras cambiar una definición o `sitio_gigantes.py`, `cuentos/sincronizar.sh`.
- **Render:** `biblioteca.sh` (todo prerenderizado), `cuento.py` (un cuento) y `trabajador.py` (cola de Kontari). Los gratis van en la GPU local; los pagados, en Google (`nube/`).
- **Servicio:** `~/vervux-campus-kontari` (`vida/cuentos.py`, `web/vida/cuentos/`, `docs/KONTARI_CUENTOS.md`) con el agente dentro (`vida/agente/`), todo en un solo Cloud Run (`vida-en-colores`). En línea desde el 2026-12-24 en `kontari.co/cuentos/`, con el PDF y la HD a 4 USD (en Latinoamérica; fuera falta el producto de Polar). Publicar, solo con el visto bueno del usuario.

## Reglas de trabajo

- **Archivos del usuario:** genera siempre un archivo nuevo y no modifiques los `.blend` del usuario.
- **Comprobación:** verifica con renders EEVEE y míralos. En los rigs, compara además las matrices evaluadas de las piezas con las del archivo original.
- **Archivos descargados** (`.zmbx`, `.zip`): léelos sin ejecutarlos. Un `.zmbx` es un zip con `scene.mbx` (JSON); léelo con `zipfile` y `python3 -I`.

## Convenciones de Mecabricks

- **Orden y nombres:** las piezas se importan como `part`, `part.001`, … en el mismo orden que la lista `parts` del `scene.mbx`. Cada entrada trae `configuration` (ID LEGO) y `matrix` (fila mayor, en mm, con Y hacia arriba). La posición en Blender es `(m[3], -m[11], m[7]) / 10`.
- **Unidades:** todas las piezas cuelgan de un `Empty` con escala 0.1, y sus ejes locales son los de Mecabricks (X = izquierda de la figura, Y = arriba, Z = frente). Así, 1 unidad local = 1 mm y 1 unidad de Blender = 10 mm.
- **Mallas compartidas:** varias piezas usan la misma malla (por ejemplo, todas las manos). No identifiques piezas por `obj.data.name`.
- **Puntos de articulación** (mm, en el espacio local de la pieza):
  - Hombro en el torso: `(±6.265, 8.99, 0)`, con 10.1° de caída fija en Z.
  - Muñeca: `(±2, -3.3, 7.7)` en el brazo y `(0, 1.119, -3.706)` en la mano, con 15.06° de inclinación en X. La mano gira sobre el eje Z del brazo.
  - Cadera a pierna: `(±4, -4.8, 0)`.
  - Cuello: `(0, 12.8, 0)`.
  - Parte superior de la cabeza: `(0, 9.6, 0)`.
  - Suelo: `(0, -16, 0)` desde la cintura.
  - Agarre de la mano: hueco de radio 1.6 mm a lo largo de la Y local, con el centro en Y≈2.2.
- **Brazos:** el giro 0 en Mecabricks deja el antebrazo al frente. Con +45° en X el brazo cuelga, y esa es la pose neutra.
- **Cabezas:** la cara de cada cabeza está impresa con un giro distinto. Como neutra se toma la dirección actual de la cabeza (solo la guiñada).

## Particularidades de la API de Blender 5.x

- **Vídeo:** pon `scene.render.image_settings.media_type = 'VIDEO'` antes de `file_format = 'FFMPEG'`.
- **`obj.matrix_world = M`:** no actualiza `matrix_world` hasta la siguiente evaluación del depsgraph. Para encadenar cálculos, calcula `matrix_basis` y `matrix_parent_inverse` directamente.
- **Emparentar a un hueso:** el espacio padre es la **cola** del hueso: `rig.matrix_world @ bone.matrix_local @ Translation((0, bone.length, 0))`.
- **`EditBone.matrix`:** asigna la posición de la cabeza, la dirección y el roll, y conserva la longitud. Pon `eb.length` después.
- **Pose Library:** una acción con un fotograma clave a la que se le aplica `action.asset_mark()` y se quita del rig (`animation_data.action = None`).
- **Entradas del modificador Geometry Nodes:** `mod["Socket_N"]` ya no existe. Usa `getattr(mod.properties.inputs, "Socket_N").value = v`; los menús se asignan por el nombre del elemento. Después llama a `ob.update_tag()` para que el depsgraph lo vuelva a evaluar.
- **Entradas múltiples** (Geometry to Instance, Join): toman primero el enlace con `multi_input_sort_id` mayor. Para fijar un orden con Pick Instance, enlaza en orden inverso.
- **Entradas con campo implícito** (`Instance Index`, el `ID` de Random Value): sin enlazar, usan el índice, y poner `default_value` no tiene efecto. Enlaza un valor.
- **Instancias evaluadas:** se leen con `ob.evaluated_get(dg).evaluated_geometry().instances_pointcloud()` (`instance_transform` y atributos). Conserva la referencia al `GeometrySet`. `.reference_index` se compacta, así que identifica los prototipos con un atributo propio.
- **Grid:** el nodo `Grid` ordena los vértices con X por fuera: `índice = i · VérticesY + j`.
- **Acciones:** `action.fcurves` ya no existe. Usa `bpy_extras.anim_utils.action_ensure_channelbag_for_slot(action, slot)` y `.fcurves`. El `id_type` de los datos GP es `GREASEPENCIL_V3`.
- **Render de otra escena:** `bpy.ops.render.render(write_still=True, scene=sc.name)`. Sin `scene=` renderiza la del contexto. `ortho_scale` se aplica a la dimensión mayor del cuadro.
- **Dynamic Paint no funciona sin interfaz** (comprobado el 2026-11-22 en 5.2.2): con `-b`, la superficie no se inicializa. Las cachés salen de 59 bytes por fotograma, sin datos, incluso en el caso básico de un plano y una esfera. Para ondas, usa una zona de simulación de Geometry Nodes.
- **Mantaflow sin interfaz:** sí funciona. Se hornea con `bpy.ops.fluid.bake_all()` dentro de `temp_override(object=dominio)` y con el `.blend` ya guardado, porque `cache_directory` es relativa a él; otro proceso lo lee. Al activar `use_spray/foam/bubble_particles` se crean sistemas de partículas llamados `Spray`, `Foam` y `Bubbles`, que se renderizan instanciando un objeto (`render_type = 'OBJECT'`).
- **Zonas de simulación (Geometry Nodes):**
  - Horneado sin interfaz: `mod.bake_target = 'DISK'`, `mod.bake_directory = "//…/"`, guardar el `.blend` y `bpy.ops.object.simulation_nodes_cache_bake(selected=True)` con `temp_override(object=…, selected_objects=[…])`. Otro proceso lo lee.
  - Sockets: en el nodo de salida, `inputs[0]` es `Skip`, y en el de entrada, `outputs[0]` es `Delta Time`; conecta por nombre (`"Geometry"`).
  - Si en un paso se guardan varios atributos que dependen entre sí, guarda primero el valor nuevo en un atributo temporal: cada Store evalúa su campo sobre la geometría que ya trae los atributos anteriores.
- **Sin GPU** (driver NVIDIA sin cargar): `COMIC_CPU_ONLY=1` (y `COMIC_CPU_THREADS`) deja a `gp_base.gpu_cycles` usar la CPU a propósito, solo para pruebas pequeñas.
- **Cycles en la GPU:** el dispositivo de cómputo (OptiX/CUDA) vive en las preferencias de Blender, no en el `.blend`. Hay que activarlo en cada proceso que renderiza, porque si no Cycles cae en silencio a la CPU: en el vídeo SOC fueron 5,2 s por fotograma frente a 0,5 con OptiX. Lo hace `gp_base.gpu_cycles(sc)`, que da error si no hay GPU. Para verificarlo, el proceso que renderiza tiene que tener cargadas `libcuda`/`libnvoptix` (`grep libnvoptix /proc/PID/maps`).
- **EEVEE, transparencia y desplazamiento:** si el alfa depende de `Geometry > Normal` y el material desplaza, la normal cambia entre la pasada de profundidad y la de color y salen huecos negros. Usa `True Normal`.
- **EEVEE, espejo plano** (`lightprobe` `PLANE`): necesita `use_raytracing`, ir ~1 cm por encima del plano (a la misma altura sale negro) y tener el fondo a menos de ~300 m. Si la normal del material no coincide con la del plano, el cielo sale negro: inclina plano y sonda juntos. `visibility_collection` no tuvo efecto; `ob.hide_probe_plane` sí (en instancias, ponlo en la pieza). Los objetos con `visible_camera = False` sí se reflejan.
- **EEVEE, compilación:** el nodo Noise y Voronoi `SMOOTH_F1` alargan mucho la compilación del shader. En materiales grandes, lee el ruido de una textura.

## Particularidades de Motion Canvas 3.17

- **Sin CLI de render:** el plugin de Vite admite `editor: <ruta a main.js>`, un «editor» propio que recibe el proyecto. El de `comic/motion/renderizador` renderiza al abrir la página con `new Renderer(project).render({..., size: new Vector2(w, h), background: null, exporter: {name: '@motion-canvas/core/image-sequence', ...}})`; el plugin escribe los PNG en su `output`. Con `name: '.'` van directos a esa carpeta (`000000.png`…).
- **El plugin es CommonJS:** en un paquete `"type": "module"`, `import motionCanvas from '@motion-canvas/vite-plugin'` da el módulo envuelto; usa `.default`.
- **Fuentes:** decláralas con `@font-face` en la página del editor y espera a `document.fonts.load(...)` antes de renderizar; si no, el canvas usa la de reserva.
- **Tramo:** `range` va en segundos e incluye el último fotograma: `[0, (N-1)/fps]` da N PNG.
- **Tiempos absolutos:** para sincronizar con `tiempos.json`, espera con `while (usePlayback().frame < f) yield;` en vez de acumular `waitFor`.
- **Tipos:** `src/` necesita `/// <reference types="@motion-canvas/core/project" />` (define `Callback` y los módulos `*?scene`).

## Particularidades de Grease Pencil v3 en Blender 5.2

- **API:** `bpy.data.grease_pencils.new()`; el tipo de objeto es `GREASEPENCIL`. `gp.layers.new(nombre, layer_group=grupo)`, `L.frames.new(n).drawing` y `drawing.add_strokes([n_puntos, …])`. Cada punto tiene `position`, `radius` (en unidades de mundo) y `opacity`.
- **Rellenos:** solo se pintan si `stroke.fill_id ≠ 0`. Los trazos con el mismo `fill_id` se rellenan juntos y forman agujeros (letras con «O»).
- **Colores planos:** pon `layer.use_lights = False`. Activado (es el valor por defecto) y sin luces, oscurece los colores al 25 %.
- **Ocultar capas:** usa claves en `layer.hide`. Una opacidad animada a 0 sigue escribiendo profundidad y deja huecos blancos en 3D.
- **Texturas de relleno:** son transparentes entre los motivos. Para que no se vea el fondo, dibuja debajo un relleno con el color base.
  - Una imagen generada por código y empaquetada con `pack()` pierde los píxeles. Guárdala como PNG y cárgala.
  - Las UV dependen del tamaño del trazo: en formas grandes la trama sale enorme.
- **Profundidad entre objetos:**
  - Comprobado el 2026-11-08 con EEVEE: un trazo GP situado detrás de un cubo de malla sale por encima, tanto en orden 3D como en 2D. Lo que deba quedar tapado por mallas tiene que ser malla. Line Art sí funciona, porque calcula qué líneas se ven.
  - Dos objetos GP en orden `2D` con el origen a la misma profundidad se mezclan mal (se pierden rellenos). Sepáralos.
  - Un objeto GP se dibuja encima de las mallas aunque esté detrás, también en orden `3D`. Un fondo bajo mallas tiene que ser una malla.
- **Emparentar capas:** `layer.parent = rig` y `layer.parent_bone = "hueso"`. El `matrix_parent_inverse` se fija al asignar. Una vez emparentadas, las capas ignoran la transformación del objeto GP.
- **Modificadores y efectos:** `GREASE_PENCIL_NOISE` con `step` hace la línea temblorosa, `GREASE_PENCIL_THICKNESS` compensa el grosor por plano y `FX_GLOW` da brillo. `MaterialGPencilStyle.show_stroke` y `.show_fill` funcionan, pero avisan de que desaparecerán en Blender 6.
- **Sonido:** un secuenciador con solo tiras de sonido no sustituye a la cámara. El render sale con la imagen 3D y el audio mezclado.
