# Materiales pintados (EEVEE)

Biblioteca de 49 materiales y 2 cielos muy coloridos, entre anime pintado y óleo, a partir de las imágenes de `~/blender/reference`.
El muestrario está en `muestrario.jpg`: cada material con Pincelada 0 (izquierda) y 1 (derecha).

## Uso

1. En Blender: *Preferences > File Paths > Asset Libraries*, añade esta carpeta (`~/blender/materiales`).
2. En el Asset Browser, elige la biblioteca y arrastra el material al objeto. Los cielos (World) se arrastran a la vista 3D.
3. Los controles salen en la pestaña *Material* (o en *World*).

Ajustes de la escena:

- **Motor:** EEVEE. En Cycles no funcionan, porque el corte luz/sombra usa *Shader to RGB*.
- **View Transform:** `Standard` o `Khronos PBR Neutral`. AgX apaga los colores.
- **Luz:** un sol de fuerza 3-5. Con otra intensidad, ajusta `Umbral`.
- **Raytracing** activado para que el charco y el mar reflejen la escena.
- **Primera vez:** cada tipo de superficie tarda unos 10-15 s en compilar; después queda en la caché del driver.

## Controles

| Control | Qué hace |
|---|---|
| Pincelada | 0 = anime limpio, 1 = óleo con trazos superpuestos y relieve |
| Escala | 1 = tamaño real en metros. Súbela en objetos pequeños (una pieza LEGO a tamaño real pide unos 50-100) |
| Color claro / medio / oscuro, Color original | La paleta; con Color original a 1 manda la textura pintada |
| Viveza, Claridad, Variación de color | Saturación, luminosidad y manchas grandes de tono |
| Color de sombra, Sombra, Umbral, Suavidad | El corte entre sol y sombra |
| Sol entre hojas, Tamaño de las hojas | Sombra moteada de ramas |
| Tamaño del trazo, Ángulo, Variación de ángulo, Relieve | La pincelada |
| Giro del dibujo, Usar UV | Orientación; por defecto se proyecta en caja y no hace falta UV |
| Volumen, Borde de hojas | Copas y nubes: desplazamiento real (malla densa) y contorno recortado |
| Fase, Espuma, Reflejo, Destellos | Mar. Anima `Fase` para moverlo (unas 0,15 por segundo) |

**Todos a la vez:** el grupo `MP Control global` tiene `Pincelada global` (se suma a la de cada material) y `Brillo global`.

**Necesitan UV:** Telón de cielo, Cinta de viento, Hojas sueltas y Flores sueltas (planos con una hoja o flor recortada, para repartir con Geometry Nodes; cada copia cambia de forma y tono).

## Archivos

| Archivo | Qué es |
|---|---|
| `Materiales_pintados.blend` | La biblioteca, con las texturas empaquetadas |
| `texturas_higgsfield.py` | Genera las texturas con la CLI de Higgsfield. Sin `--gastar N` solo enseña el costo |
| `preparar_texturas.py` | Las hace repetibles y monta el atlas de trazos, hojas y flores |
| `alturas.py` | Mapas de altura de teja, adoquín, corteza y roca con musgo (`texturas/*_altura.png`, 16 bits) |
| `nodos.py`, `crear_materiales.py` | Motor de nodos y definición de cada material |
| `retratos.py`, `muestrario.sh`, `hoja.py`, `miniaturas.py` | Muestrario y miniaturas |
| `escena_ejemplo.py` | Escena de ejemplo con los materiales de relieve: `ejemplo_escena_relieve.jpg` y `Ejemplo_escena.blend` |
| `construir.sh` | Lo hace todo, menos generar texturas |

Las texturas son de Nano Banana 3 (19 imágenes, 14,25 créditos el 2026-12-23); prompts y trabajos en `texturas/higgsfield.json`.

## Notas técnicas

- **Trazos:** seis rejillas giradas, con un trazo del atlas por celda. La textura se lee en el centro de cada trazo, así que cada pincelada tiene un solo color.
- **Relieve:** nodo Bump, sin normal maps. La altura es la luminosidad de la textura, salvo en teja, adoquín, corteza y roca con musgo, que tienen un mapa propio sacado de su estructura (`altura=` en metros en `crear_materiales.py`). Se nota más con luz rasante. El relieve se divide por `Escala`, para que un objeto pequeño no salga sucio.
- **Ruido:** se lee de `ruido.png` en lugar del nodo Noise, que alargaba mucho la compilación.
- **Recorte de hojas:** usa la normal geométrica. La suavizada cambia con el desplazamiento entre la pasada de profundidad y la de color, y salían huecos negros.

## Calle colorida (`calle/`)

Recreación en 3D de `reference/3e2c5e333adc4ca62c748caf159eb11b.jpg` con los colores medidos en la imagen. Salidas: `Calle_colorida.blend`, `calle_colorida.png` (2614×1472) y `calle_comparacion.jpg` (referencia | render).

| Archivo | Qué hace |
|---|---|
| `calle/comun.py` | Cámara calculada desde la referencia (focal 1300 px, horizonte 562, fuga 1165), paso de píxel a mundo, `PALETA`, `TEJAS` y `HOJAS` (sombra, medio, sol, claro) y ayudas de malla |
| `calle/plantas.py` | Plantas modeladas hoja a hoja |
| `calle/arquitectura.py` | Grupo Geometry Nodes «Tejado de tejas», ventanas, portal, balcón, farol, bajantes y aceras |
| `calle/calle.py` | Monta y renderiza la escena: `blender -b --factory-startup -P calle.py -- --salida X.png [--blend X.blend] [--ancho 2614] [--muestras 64]` |
| `calle/objetos.py` | Construye `Objetos_calle.blend`: 20 objetos marcados como assets, en el catálogo «Objetos de calle» |

- **Color:** el material solo mira cuánto sol recibe cada punto y elige entre cuatro colores medidos, así que el resultado no depende de la exposición. Necesita un sol de fuerza ~3,75, el mundo sin luz y la vista en `Standard`. Para cambiar un color, edita la paleta en `comun.py` o las entradas del nodo de grupo.
- **Soles con light linking:** las ramas, las macetas y el fondo tienen su propio sol (`Recibe…` / `Tapa…`), porque en la pintura la luz no es única. Hay objetos ocultos a la cámara que solo dan sombra.
- **Tejado:** en el modificador, `Ancho`, `Faldón`, `Paso ancho`, `Paso largo`, `Desorden` y los cortes para limatesas.

## Paleta pintada (`paletas/`)

Gama de 119 colores sacada de tres imágenes de `reference/`: las copas (`f4a09874….jpg`) y la casa con charco (`ca15869e….jpg`), más la calle, el libro de `monsterlab` y las cinco ilustraciones de naturaleza de «Amigos gigantes» (19 colores «Selva …», «Naranja rana», «Pardo oso»…) y las dos imágenes de Jesús de `../anime/referencia/` (9 colores: «Piel trigueña», «Castaño», «Castaño barba», «Lino crudo», «Manto teja», «Cuerda de yute», «Cuero curtido», «Tinta sepia» y «Miel de iris»). Muestrario en `paleta_pintada.jpg`; medidas en `paletas/paleta_referencias.jpg`.

- **Uso:** en el Asset Browser, catálogo «Paleta pintada» (Obra, Tejas, Hojas y Flores). Cada material tiene **un solo `Color`**: el de la superficie al sol. La sombra, el medio y el brillo se calculan como en las referencias. En `Acabado` están la variación, el estuco, los nervios y el trasluz.
- **Un color nuevo:** duplica el material de la familia que se parezca y cambia `Color`.
- **Escena:** sol de fuerza ~3,75, mundo sin luz y vista en `Standard`, como en la calle.
- **Desde un script:** `import gama` y usa los nombres (`"Crema casa"`, `"Follaje lima"`…) en `Malla`, o `gama.material("Nombre", "#RRGGBB", "Crema casa")` para derivar otro.

| Archivo | Qué hace |
|---|---|
| `paletas/medir_referencias.py`, `ajustar_regla.py` | Miden las imágenes y ajustan la regla sombra/medio por familia (`regla.json`) |
| `paletas/gama.py` | Los 119 colores y los grupos «Pintado: obra, teja, hoja y flor». Construye `Paleta_pintada.blend` |
| `paletas/rotular.py` | Pone los nombres al muestrario |

## Casa con charco y copas de colores (`calle/casa.py`, `calle/copas.py`)

| Escena | Archivo | Render | Comparativa |
|---|---|---|---|
| Casa con porche y charco | `Casa_charco.blend` | `casa_charco.png` (2614×1472) | `casa_comparacion.jpg` |
| Copas vistas desde abajo | `Copas_de_colores.blend` | `copas_colores.png` (1472×2208) | `copas_comparacion.jpg` |

`blender -b --factory-startup -P casa.py -- --salida X.png [--blend X.blend] [--ancho N] [--muestras N] [--cuadro N]`, y lo mismo con `copas.py`.

**Vídeo:** los dos archivos ya están animados, a 24 fps y 192 fotogramas (se puede alargar sin tocar nada: todo se calcula en función del tiempo, sin simulación ni caché).

- **Viento:** un solo control para toda la escena, el nodo `Fuerza` del grupo «Control de viento» (0 = quieto; admite claves). Cada planta tiene además su modificador `Viento` (`Vaivén`, `Aleteo`, `Altura`, `Velocidad` y `Dirección`).
- **Pétalos y hojas que caen** (copas): modificador «Pétalos que caen» (`Cantidad`, `Caja`, `Caída`, `Deriva`, `Tamaño`).
- **Charco:** ondas en el material «Agua del charco», nodo `Ondas` (`Strength`). Se mueven aunque el viento esté a 0.

Notas:

- **El charco usa una sonda de luz plana** y Raytracing. La sonda va 1 cm por encima del agua (a la misma altura sale negro) y pierde lo que está a más de ~300 m, por eso el telón del cielo está a 300 m.
- **El reflejo está retocado, como en la pintura:** el plano del agua se inclina 1,5° para enseñar más cielo, la casa lejana y los árboles no se reflejan (`hide_probe_plane`) y hay una palmera que solo existe en el reflejo. Está pensado para la cámara fija de la escena.
- **Las copas** colocan unas 20 000 hojas y flores 3D donde las tiene la referencia (`copas_medir.py` → `copas_muestras.json`), con los tonos medidos. También son para esa cámara; para árboles completos usa la biblioteca.
- `calle/cielo.py` y `calle/viento.py` son los módulos comunes. `comun.camara(...)` fija la cámara de cada referencia.

**Biblioteca `Objetos_paleta.blend`** (`calle/objetos_paleta.py`, muestrario en `objetos_paleta.jpg`): 18 objetos en el catálogo «Objetos de calle». Cinco árboles (cerezo, flor blanca, arce, lima y amarillo), tres lluvias de pétalos u hojas, banano, hibisco, arbusto coral, cocotero, columna, silla, portón, pilar, tapia y muro con musgo. Las plantas llevan el viento puesto.
