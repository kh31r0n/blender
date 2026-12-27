# LipSync & Catálogo de Expresiones (v0.3.0)

Extensión (*add-on*) de **Blender 5.2** que combina **sincronización labial automática sin conexión** a partir de audio pregrabado en español (**Vosk** + conversión G2P del español latino + **10 visemas × 16 familias emocionales**) con un **catálogo amplio de 31 expresiones faciales** y actuación facial completa (con o sin audio: cejas y ojos asimétricos, mirada 2D, detalles como lágrimas/rubor/sudor, parpadeo automático y mirada viva).

Cubre de forma nativa las cuatro familias de personajes del proyecto y conserva los cuatro adaptadores genéricos de boca:

1. **Personajes 3D anime** (`anime/Jesus_anime_v*.blend`, `anime/personajes/Antagonista*.blend`, `Ejemplo_marino.blend` y variantes): controla las propiedades faciales del hueso `cabeza` (`boca_A/E/O/U`, `sonrisa`, `media_sonrisa`, `tristeza`, `parpadeo`, `ojos_alegres`, `ojos_abiertos`, `mirada_x/y`, `cejas_arriba/compasion/firmes`, `entrecejo`).
2. **Minifiguras LEGO LDraw** (`comic/blender/minifig.py`: estilo parábola y multitud de remake).
3. **Minifiguras LEGO Mecabricks** (`anim/Minifigures_rig.blend` y protagonistas de `comic/remake.py`), con limpieza híbrida por componentes conexas que preserva barbas, barba de tres días, patillas, arrugas y cicatrices.
4. **Personajes ilustrados de Cuentos Kontari** (`cuentos/rostro_catalogo.py`: los 7 estilos de `pintar.py`, protagonistas, secundarios y animales).
5. **Personajes genéricos** (`propiedad`, `shape_keys`, `imagen` y `objetos`).

---

## Estructura del paquete

```text
lipsync_lego/
├── README.md
├── dist/
│   └── lipsync_lego-0.2.0.zip          # Paquete instalable offline (incluye wheels y atlas)
├── lipsync_lego/
│   ├── blender_manifest.toml           # Manifiesto de extensión de Blender 5.2
│   ├── __init__.py                     # Registro de propiedades, operadores, paneles y CLI
│   ├── servicio.py                     # API de alto nivel (audio, expresiones, actuación y puente Kontari)
│   ├── claves.py                       # Escritura no destructiva por tramos en channelbags CONSTANT (Blender 5)
│   ├── propiedades.py                  # Estado en escena (scene.lipsync.pistas y scene.lipsync.facial)
│   ├── operadores.py                   # Operadores lipsync.* (funcionan con interfaz y con -b)
│   ├── ui.py                           # Paneles en Vista 3D > Barra lateral > pestaña LipSync
│   ├── cli.py                          # Subcomandos blender -c lipsync ...
│   ├── assets/                         # Atlas RGBA (cejas, ojos, bocas, extras, visemas) + JSON
│   ├── wheels/                         # Wheels cp313 linux-x64 (vosk, cffi, pycparser, srt, tqdm)
│   ├── nucleo/                         # Motor puro Python (sin bpy)
│   │   ├── catalogo.py                 # Catálogo canónico: 31 presets, rasgos, parpadeos y mirada viva
│   │   ├── audio.py                    # Lectura PCM mono 16 kHz, energía RMS y detección de voz
│   │   ├── reconocer.py                # Reconocimiento Vosk con gramática guiada y casado difflib
│   │   ├── fonetica_es.py              # Normalización de números/texto y G2P del español latino
│   │   ├── alinear.py                  # Reparto temporal de fonemas y ajuste de cierres M/B/P
│   │   └── visemas.py                  # Segmentos y muestreo «en dos» con anticipación y retoques
│   └── adaptadores/
│       ├── __init__.py                 # Clase base Adaptador, detección automática y evaluación facial
│       ├── kontari.py                  # Personajes ilustrados de Cuentos Kontari (modulares y animales)
│       ├── minifig_ldraw.py            # Cabeza LDraw 3626c («MF cara …» v1/v2)
│       ├── mecabricks.py               # Cabeza Mecabricks 3626v2 híbrida (cara completa o solo boca)
│       ├── propiedad.py                # Ruta de datos numérica (drivers/rigs propios)
│       ├── shape_keys.py               # Shape keys (propias, Preston Blair u Oculus/ARKit)
│       ├── imagen.py                   # Secuencia de imágenes / vídeo (frame_offset)
│       ├── objetos.py                  # Objetos de recambio boca_<visema>
│       └── nodos.py                    # Constructor auxiliar de nodos de shader
└── tests/                              # Pruebas unitarias, de operadores y renders de verificación EEVEE
```

---

## Instalación y regeneración de atlas

```bash
cd ~/blender/lipsync_lego
blender --command extension build --source-dir lipsync_lego --output-dir dist
blender --command extension install-file -r user_default --enable dist/lipsync_lego-0.2.0.zip

# Comprobar o descargar el modelo de Vosk en español (39 MB, Apache 2.0)
blender -c lipsync modelo
blender --online-mode -c lipsync modelo --descargar
```

- **Sin conexión:** todas las dependencias de Python van empaquetadas en `lipsync_lego/wheels/`.
- **Ruta del modelo Vosk:** `~/.config/blender/5.2/extensions/.user/user_default/lipsync_lego/modelos/vosk-model-small-es-0.42` (configurable en las preferencias del add-on o con la variable de entorno `LIPSYNC_MODELO`).
- **Regenerar los atlas LEGO** tras editar `comic/caras.py` o `nucleo/catalogo.py` (sincroniza automáticamente los PNG y JSON a `lipsync_lego/assets/`, tras lo cual conviene reinstalar el `.zip`):

```bash
python3 ~/blender/comic/caras.py
```

---

## Catálogo de 31 expresiones faciales

Los primeros 9 presets conservan exactamente los nombres e índices originales para compatibilidad total con proyectos previos.

| # | ID | Categoría | Cejas (Izq / Der) | Ojos (Izq / Der) | Boca reposo / habla | Familia visema | Detalle (`extra`) | Mirada `(X, Y)` |
|---|---|---|---|---|---|---|---|---|
| 1 | `neutral` | `basicas` | `neutras` | `normales` | `neutral_cerrada` / `abierta` | `neutral` | `ninguno` | `(0, 0)` |
| 2 | `alegre` | `basicas` | `alegres` | `normales` | `sonrisa_cerrada` / `abierta` | `alegre` | `ninguno` | `(0, 0)` |
| 3 | `triste` | `basicas` | `tristes` | `normales` | `triste_cerrada` / `abierta` | `triste` | `ninguno` | `(0, 0)` |
| 4 | `enfadado` | `basicas` | `enfadadas` | `normales` | `enfado_cerrada` / `abierta` | `enfadado` | `ninguno` | `(0, 0)` |
| 5 | `sorprendido` | `basicas` | `sorprendidas` | `grandes` | `o_pequena` / `o_grande` | `sorprendido` | `ninguno` | `(0, 0)` |
| 6 | `asustado` | `basicas` | `preocupadas` | `grandes` | `triste_cerrada` / `o_grande` | `asustado` | `ninguno` | `(0, 0)` |
| 7 | `emocionado` | `basicas` | `alegres` | `felices` | `sonrisa_cerrada` / `abierta` | `emocionado` | `rubor` | `(0, 0)` |
| 8 | `susurro` | `basicas` | `neutras` | `entornados` | `neutral_cerrada` / `media` | `susurro` | `ninguno` | `(0.22, 0)` |
| 9 | `misterioso` | `basicas` | `neutras` / `sorprendidas` | `entornados` | `sonrisa_ladeada` / `abierta` | `misterioso` | `ninguno` | `(0, 0)` |
| 10 | `risa` | `alegria` | `alegres` | `apretados` | `sonrisa_abierta` / `risa_abierta` | `risa` | `ninguno` | `(0, 0)` |
| 11 | `guino` | `alegria` | `alegres` / `sorprendidas` | `guino` / `normales` | `sonrisa_cerrada` / `abierta` | `alegre` | `ninguno` | `(0, 0)` |
| 12 | `guino_complice` | `alegria` | `sorprendidas` / `alegres` | `normales` / `guino` | `sonrisa_ladeada` / `abierta` | `misterioso` | `ninguno` | `(0, 0)` |
| 13 | `ternura` | `alegria` | `altas_suaves` | `brillantes` | `sonrisa_tierna` / `abierta` | `ternura` | `rubor` | `(0, 0)` |
| 14 | `timido` | `alegria` | `preocupadas` | `medio` | `sonrisa_tierna` / `sonrisa_media` | `ternura` | `rubor_intenso` | `(-0.32, -0.22)` |
| 15 | `orgulloso` | `alegria` | `altas_suaves` | `felices` | `sonrisa_ladeada` / `abierta` | `alegre` | `ninguno` | `(0, 0)` |
| 16 | `picaro` | `alegria` | `bajas_serias` / `alegres` | `entornados` | `lengua_fuera` / `sonrisa_abierta` | `alegre` | `ninguno` | `(0.25, 0)` |
| 17 | `llanto` | `tristeza_miedo` | `contraidas` | `apretados` | `puchero` / `llanto_abierto` | `llanto` | `llanto` | `(0, 0)` |
| 18 | `suplica` | `tristeza_miedo` | `tristes` | `brillantes` | `puchero` / `triste_abierta` | `triste` | `lagrimas` | `(0, 0.18)` |
| 19 | `panico` | `tristeza_miedo` | `sorprendidas` | `pequenos` | `ondulada` / `llanto_abierto` | `asustado` | `sudor` | `(0, 0)` |
| 20 | `dolor` | `tristeza_miedo` | `contraidas` | `apretados` | `dientes_apretados` / `llanto_abierto` | `llanto` | `sudor` | `(0, 0)` |
| 21 | `furia` | `enfado_tension` | `furia` | `furia` | `dientes_apretados` / `enfado_abierta` | `furia` | `furia_marca` | `(0, 0)` |
| 22 | `asco` | `enfado_tension` | `contraidas` / `enfadadas` | `entornados` / `medio` | `mueca_asco` / `triste_abierta` | `asco` | `ninguno` | `(0, 0)` |
| 23 | `serio` | `enfado_tension` | `bajas_serias` | `normales` | `recta_seria` / `neutral_abierta` | `serio` | `ninguno` | `(0, 0)` |
| 24 | `concentrado` | `enfado_tension` | `bajas_serias` | `entornados` | `recta_seria` / `enfado_media` | `serio` | `ninguno` | `(0, 0)` |
| 25 | `duda` | `duda_ironia` | `bajas_serias` / `sorprendidas` | `entornados` / `normales` | `sonrisa_izquierda` / `neutral_abierta` | `misterioso` | `ninguno` | `(0.35, 0.12)` |
| 26 | `sarcasmo` | `duda_ironia` | `neutras` / `altas_suaves` | `cansados` | `sonrisa_ladeada` / `sonrisa_media` | `misterioso` | `ninguno` | `(0.28, 0.08)` |
| 27 | `confundido` | `duda_ironia` | `enfadadas` / `sorprendidas` | `medio` / `grandes` | `ondulada` / `o_media` | `asustado` | `ninguno` | `(-0.22, 0.25)` |
| 28 | `curioso` | `duda_ironia` | `neutras` / `sorprendidas` | `grandes` | `o_pequena` / `neutral_abierta` | `sorprendido` | `ninguno` | `(0.18, 0.12)` |
| 29 | `cansado` | `estado` | `tristes` | `cansados` | `suspiro` / `o_media` | `cansado` | `ojeras` | `(0, -0.18)` |
| 30 | `dormido` | `estado` | `altas_suaves` | `cerrados` | `suspiro` / `neutral_cerrada` | `cansado` | `ninguno` | `(0, 0)` |
| 31 | `aliviado` | `estado` | `altas_suaves` | `cerrados` | `sonrisa_tierna` / `sonrisa_media` | `ternura` | `sudor` | `(0, 0)` |

### Rasgos sueltos combinables (*overrides*)

Cualquier preset puede personalizarse rasgo por rasgo en la interfaz, la CLI o Python (`CAT.resolver(...)`):

- **Cejas (`CEJAS`, 11 estilos; controlables por separado en izquierda y derecha → 121 combinaciones):**
  `neutras`, `alegres`, `tristes`, `enfadadas`, `sorprendidas`, `preocupadas`, `escepticas`, `furia`, `bajas_serias`, `altas_suaves`, `contraidas`.
- **Ojos (`OJOS`, 12 estilos; controlables por separado en izquierdo y derecho → 144 combinaciones):**
  `normales`, `cerrados`, `felices`, `grandes`, `entornados`, `medio`, `cansados`, `apretados`, `brillantes`, `pequenos`, `guino`, `furia`.
- **Bocas estáticas (`BOCAS`, 27 estilos):**
  `neutral_cerrada`, `neutral_media`, `neutral_abierta`, `sonrisa_cerrada`, `sonrisa_media`, `sonrisa_abierta`, `triste_cerrada`, `triste_media`, `triste_abierta`, `enfado_cerrada`, `enfado_media`, `enfado_abierta`, `o_pequena`, `o_media`, `o_grande`, `sonrisa_ladeada`, `ondulada`, `risa_abierta`, `dientes_apretados`, `puchero`, `llanto_abierto`, `mueca_asco`, `recta_seria`, `suspiro`, `sonrisa_tierna`, `sonrisa_izquierda`, `lengua_fuera`.
- **Detalles superpuestos (`EXTRAS`, 8 capas):**
  `ninguno`, `rubor`, `rubor_intenso`, `lagrimas`, `llanto`, `sudor`, `ojeras`, `furia_marca`.
- **Mirada 2D:** `mirada_x` (`-1..+1`, negativo = izquierda del espectador, positivo = derecha) y `mirada_y` (`-1..+1`, negativo = abajo, positivo = arriba).

---

## Visemas y análisis de voz (español latino con seseo)

| Visema | Fonemas | Forma de la boca |
|---|---|---|
| `reposo` | silencio / pausa ≥ 150 ms | Boca cerrada propia de la emoción activa |
| `MBP` | m, b, v, p | Labios apretados (garantizado si dura ≥ 30 ms) |
| `FV` | f | Dientes superiores apoyados sobre el labio inferior |
| `A` | a | Muy abierta, con dientes superiores y lengua |
| `E` | e | Abierta media y ancha, dientes superiores |
| `I` | i, y vocálica | Ancha y estrecha, dientes juntos |
| `O` | o | Redonda media |
| `U` | u, w, hu | Redonda pequeña (morros) |
| `L` | l, n, ñ, t, d, r, rr | Entreabierta, punta de la lengua tras dientes superiores |
| `C` | s, z, c, ch, y/ll, j, g, k, x | Dientes casi juntos |

- **Atlas de visemas:** `assets/visemas.png` (`3840 × 4096 px`, 10 columnas × 16 familias emocionales: `neutral`, `alegre`, `triste`, `enfadado`, `sorprendido`, `asustado`, `emocionado`, `susurro`, `misterioso`, `risa`, `llanto`, `furia`, `cansado`, `ternura`, `asco`, `serio`).
- **Tubería de alineación:**
  1. Audio convertido a mono 16 kHz y RMS cada 10 ms.
  2. Reconocimiento Vosk (gramática restringida al guion + `[unk]` cuando se da texto; emparejado con `difflib` y reparto proporcional por sílabas para palabras fuera de vocabulario).
  3. Recorte de bordes en silencio, conversión G2P (`nucleo/fonetica_es.py`, incluye números a letras), límite de 110 ms por grupo consonántico y ajuste de cierres `MBP` al mínimo local de energía (±40 ms).
  4. Muestreo «en dos» (fotogramas impares por defecto), anticipación de 40 ms y duración mínima de 2 fotogramas por boca.
- **Persistencia:** el análisis se guarda en caché de usuario y dentro del `.blend` como bloque de texto `LipSync · <pista>`. Los retoques manuales por fotograma sobreviven al reanalizar el mismo audio.

---

## Adaptadores por tipo de personaje

Se detectan automáticamente en este orden (`AD.ORDEN`):

| ID | Personaje detectado | Qué prepara y qué claves escribe |
|---|---|---|
| `anime` | Esqueleto (o malla hija) con hueso `cabeza` y propiedades faciales anime (`boca_A/E/O/U`, `parpadeo`, `mirada_x`…) | Claves `CONSTANT` no destructivas en `pose.bones["cabeza"]["…"]` para los 10 visemas, las 31 expresiones, parpadeo automático y mirada 2D, conservando intactas las claves de pose/caminata del cuerpo. |
| `kontari` | Objeto o hijo con `["kontari_personaje"]` (`cuentos/rostro_catalogo.py`) | Visibilidad `CONSTANT` (`hide_render`, `hide_viewport`) en variantes modulares `ojoI_*`, `ojoD_*`, `cejaI_*`, `cejaD_*`, `boca_*`, `visema_*`, `extra_*`, más `location` X/Z del pivote de mirada. En los 5 amigos gigantes (`no_habla = True`) aplica todas las expresiones y parpadeo, pero ante audio solo abre/cierra por gesto/sonido sin articular fonemas humanos. |
| `minifig_ldraw` | Rig o cabeza 3626c con material `MF cara …` (`comic/blender/minifig.py`) | Actualiza materiales v1 o v2 con proyección cilíndrica y nodos `idx_cejas`, `idx_ceja_der`, `idx_ojos`, `idx_ojo_der`, `idx_extra`, `mirada`, `mirada_y` (con clamp `[0.002, 0.998]` sin sangrado entre filas), `idx_bocas`, `idx_visema`, `idx_emocion_boca` y `lipsync_activo`. |
| `mecabricks` | Rig o cabeza 3626v2 de Mecabricks con decal UV (`mb_mix_shader`) | Limpieza híbrida (abajo) generando `<decal>_sin_boca.png` y `<decal>_sin_cara.png` empaquetados; escribe los mismos nodos faciales más `cara_activa` y `usar_cara_completa`. |
| `propiedad` | Objeto con `["lipsync_visema"]` (u otra ruta configurada) | Índice numérico del visema (`0..9`) para rigs controlados por drivers. |
| `shape_keys` | Malla con ≥ 4 shape keys reconocibles | Peso `0..1` por visema (nombres propios, Preston Blair u Oculus/ARKit `viseme_*`), con transición lineal opcional (`suave`). |
| `imagen` | Material con `Image Texture` en secuencia o vídeo | `image_user.frame_offset` (`0..9`). |
| `objetos` | Hijos o colección con objetos `boca_<visema>` | `hide_render` y `hide_viewport` del objeto activo. |

Todas las claves se escriben de forma no destructiva solo en el tramo `[f0, f1]`: las claves previas y posteriores se conservan y el estado anterior se restaura en `f1 + 1`.

### Algoritmo híbrido en cabezas de Mecabricks

1. **Detección 3D de componentes en el hemisferio frontal (`localizar_cara`):**
   - Lleva los píxeles opacos del decal a milímetros reales `(arco, y)` sobre el cilindro 3D de la cabeza `3626v2` y localiza el par de ojos del rostro frontal (descartando caras secundarias impresas en la nuca).
   - Distingue por posición, tamaño físico y cromaticidad RGB la tinta de **ojos, pestañas, cejas y boca** (incluidos labios rosas) frente a **barbas completas, puntos de barba de tres días, patillas, arrugas y cicatrices bronceadas** (`_es_marca_piel`).
2. **Doble decal limpio sin tocar el original:**
   - `<base>_sin_boca.png`: borra únicamente la componente conexa de la boca con dilatación suave de 2 px (no muerde puntos de bigote/barba vecinos).
   - `<base>_sin_cara.png`: borra además las componentes exactas de ojos y cejas, dejando intactas barbas y cicatrices.
3. **Proyección de doble anclaje físico:**
   - El tercio superior (`extras`, `cejas`, `ojos`) se ancla a la altura física real de los ojos `ye` y a su separación `sep_ojos_mm`.
   - El tercio inferior (`bocas` y `visemas`) se ancla a la altura física real de la boca `y_boca`, encajando con precisión dentro del hueco de barbas y bigotes.
   - El nodo `usar_cara_completa` (`1` = `completa`, `0` = `solo_boca`) permite alternar en cualquier momento entre animar toda la expresión o conservar los ojos y cejas originales del decal.

---

## Paneles en la interfaz de Blender

En la barra lateral (`N`) de la Vista 3D, pestaña **LipSync**:

1. **LipSync (Audio → Voz):**
   - Lista de pistas de audio por personaje, selector de modo Mecabricks (`Cara completa` o `Conservar ojos originales`), fotograma inicial, texto o bloque de texto, expresión base (las 31 del catálogo) y lista de cambios de expresión a lo largo del diálogo.
   - Interruptores **Animar expresión completa**, **Parpadeo** y **Mirada** integrados con el habla.
   - Botones **Analizar**, **Aplicar**, **Oír** (añade la tira al VSE), **Quitar** y **Preparar cara** (con opción *Boca en el cursor* para casos manuales).
   - Sección **Retoque** con los 10 visemas en el fotograma actual.
2. **Catálogo y Actuación Facial (funciona con o sin audio):**
   - Selector de categoría (`Todas`, `Básicas`, `Alegría y afecto`, `Tristeza y miedo`, `Enfado y tensión`, `Duda e ironía`, `Estado físico`) y rejilla de botones con las **31 expresiones** para previsualizar al instante o insertar clave `CONSTANT` (`Clave`).
   - Desplegable **Rasgos sueltos**: `Ceja I`, `Ceja D`, `Ojo I`, `Ojo D`, `Boca`, `Detalle` y `Mirada manual (X, Y)`.
   - **Línea de tiempo facial**: rango `[Inicio, Fin]`, lista de tramos `[fotograma, expresión, detalle, mirada]`, **Parpadeo automático**, **Mirada viva**, **En dos** y botones **Aplicar actuación** / **Quitar**.
   - **Cuentos Kontari**: selector de los 7 estilos (`anime`, `papel`, `acuarela`, `cuaderno`, `tinta`, `gouache`, `hojas`) y campo `Personaje` (ID como `abuela`, `oso`, `rana`, `perro` o JSON de protagonista) para construir el actor en la escena actual.

---

## Línea de órdenes (`blender -c lipsync`)

> **Regla de seguridad:** `aplicar`, `preparar`, `expresion` y `crear-kontari` nunca sobrescriben archivos existentes; `--salida` siempre debe ser una ruta nueva. Cada orden emite una línea `LIPSYNC {json}`.

```bash
# 1. Consultar el catálogo completo (31 expresiones, rasgos y visemas) en JSON
blender -c lipsync catalogo

# 2. Analizar un audio (o un lote en un solo proceso)
blender -c lipsync analizar voz.wav --texto "¿Dónde está la oveja?" --fps 24 --inicio 1 --salida voz.json
blender -c lipsync lote lote.json

# 3. Aplicar lipsync + actuación facial completa desde audio o JSON
blender -c lipsync aplicar --blend escena.blend --salida escena_ls.blend --objeto RIG_pastor \
        --json voz.json --emocion suplica --emociones '[[1,"suplica"],[49,"aliviado"]]' --mirada-auto

# 4. Mecabricks conservando ojos originales impresos (--modo-cara solo_boca)
blender -c lipsync aplicar --blend Minifigures_rig.blend --salida out_mb.blend --objeto RIG_Cicatriz \
        --audio voz.wav --texto "Mirad esto" --modo-cara solo_boca

# 5. Actuación facial SIN audio (expresión puntual, rasgos sueltos o línea de tiempo con parpadeo)
blender -c lipsync expresion --blend Minifigures_rig.blend --salida out_act.blend --objeto RIG_Cicatriz \
        --tramos '[[1,"serio"],[25,"duda"],[49,"risa"]]' --inicio 1 --fin 73 --mirada-auto

blender -c lipsync expresion --blend escena.blend --salida out_rasgos.blend --objeto RIG_pastor \
        --expresion neutral --ceja-izq enfadadas --ceja-der sorprendidas \
        --ojo-izq entornados --ojo-der grandes --extra sudor --mirada 0.4 0.2 --fotograma 1

# 6. Crear y animar un personaje ilustrado de Cuentos Kontari en un .blend nuevo
blender -c lipsync crear-kontari --salida nina_hojas.blend --estilo hojas \
        --quien '{"genero":"nina","piel":"trigueña","peinado":"trenzas","ropa":"vestido"}' \
        --tramos '[[1,"curioso"],[25,"ternura"],[49,"risa"]]' --inicio 1 --fin 73
```

---

## API Python (para scripts y agentes)

```python
from lipsync_lego import servicio as SV
from lipsync_lego.nucleo import catalogo as CAT

# Resolver índices y rasgos de cualquier preset + overrides (sin bpy)
rasgos = CAT.resolver("duda", extra="sudor", mirada_x=0.3)

# Aplicar una expresión puntual (o clave en fotograma=15) a LDraw, Mecabricks o Kontari
SV.poner_expresion(rig, expresion="ternura", fotograma=15, overrides={"mirada_x": -0.2})

# Hornear actuación facial completa sin audio en [1, 96] con parpadeo y mirada viva
SV.aplicar_actuacion(
    rig, f0=1, f1=96,
    tramos=[(1, "curioso"), (33, "sorprendido"), (65, {"expresion": "risa", "extra": "lagrimas"})],
    parpadeo=True, mirada_auto=True, ajustes={"modo_cara": "completa"},
)

# Construir un personaje de Cuentos Kontari listo para animar
actor = SV.crear_personaje_kontari("oso", estilo="hojas", pose="quieto", preparar_escena=True)
SV.poner_expresion(actor, expresion="ternura")
```

---

## Pruebas

```bash
# Unidad del núcleo (G2P, números, casado, visemas y reglas «en dos»)
python3 tests/prueba_nucleo.py

# Verificación integral EEVEE de las 3 familias (LDraw, 5 figuras Mecabricks y Cuentos Kontari)
python3 tests/prueba_catalogo_completo.py /tmp/verificacion_lipsync

# Operadores de Blender con la extensión instalada
blender -b -P tests/prueba_operadores.py -- AUDIO.wav "Texto de prueba"

# Pruebas específicas previas
blender -b --factory-startup -P tests/prueba_minifig.py -- PISTA.json CARPETA
blender -b --factory-startup ~/blender/anim/Minifigures_rig.blend -P tests/prueba_mecabricks.py -- OUT.blend CARPETA Barbudo Cicatriz
blender -b --factory-startup -P tests/prueba_genericos.py -- PISTA.json CARPETA
```

---

## Límites conocidos

- **Idioma del G2P:** español (con seseo latino). Palabras extranjeras pueden requerir retoque manual en el panel.
- **Pistas de audio:** una pista por hablante (no separa voces superpuestas en el mismo archivo).
- **Mecabricks sin dos ojos detectables:** si un casco o antifaz cubre los ojos en el decal, cae automáticamente en la estimación geométrica o en la posición indicada con *Boca en el cursor* (`--uv U V`).
- **Amigos gigantes de Kontari (`oso`, `rana`, `caracol`, `zorro`, `gato`) y `mariposa`:** llevan `no_habla = True` por diseño editorial de Kontari; usan todo el catálogo de expresiones y parpadeo, pero no articulan fonemas humanos.
