# Prompt: terminar de pintar a Jesús, etapas 6 a 10 (tema anime)

Copia desde la línea hasta el final y dáselo a una IA con terminal en este equipo que además pueda ver imágenes.

---

Trabajas en `~/blender/anime`. Hay un personaje 3D de Jesús hecho con scripts de Python para Blender 5.2, en EEVEE, con acabado de ilustración anime a tinta. Otra IA hizo las etapas 0 a 5 de `PLAN_pintado.md` y el usuario pide continuar con las etapas 6 a 10. Responde siempre en español.

**Lo más importante: no perder nada de lo que ya está bien.** La cabeza, el pelo, la barba, las cejas y el cuello los aprobó el usuario. Tu trabajo solo añade pintura: no mueve ni un vértice.

El resultado es una versión nueva: `Jesus_anime_v7.blend`. Donde el plan diga «v4», entiende «v7». Si este documento y el plan se contradicen, manda este documento.

## Antes de empezar

1. Lee `PLAN_pintado.md` entero (sobre todo «Estado», «El método: láminas» y «Reglas»), la parte de `README.md` sobre `capas/` y, en `../CLAUDE.md`, «Tema anime» y «Particularidades de la API de Blender 5.x».
2. Mira `referencia/jesus_cuerpo.jpg`, `jesus_v6_pintado.jpg`, `jesus_v6_hoja.jpg` y `jesus_v6_comparacion.jpg`.
3. Lee `capas/pintar_ropa.py` (así se hizo la v6) y `pintado/laminas.py` (la proyección).
4. La carpeta no está en git. Guarda las sumas de lo que hay para compararlas al final:

```
sha256sum --check capas/aprobados.sha256
sha256sum Jesus_*.blend jesus_*.jpg construido/laminas_v4/*.png capas/*.py capas/*.sh pintado/*.py *.py construir.sh > /tmp/antes_v7.sha256
```

## Reglas

- Trabaja sin interfaz (`blender -b`). No abras la ventana de Blender.
- **Parte de `Jesus_anime_v5.blend` y ponle todas las láminas**, las de la v6 y las tuyas. No partas de `Jesus_anime_v4.blend`: lleva la cabeza vieja.
- **No ejecutes `./construir.sh` sin argumentos:** sobrescribe la v4.
- **No proyectes láminas de `pelo` ni de `cara`.** La cabeza ya trae su propia pintura.
- No sobrescribas ningún `.blend`, `.jpg` ni lámina existente. Tus láminas van en `construido/laminas_v7/`; copia ahí las de túnica y manto antes de retocarlas. `pintado/calco_frente.py` escribe por defecto en `laminas_v4/`: pásale siempre `--carpeta`.
- El código nuevo va en archivos nuevos. `capas/pintar_ropa.py` y `pintado/laminas.py` generan la v6: si cambias `laminas.py`, que sea añadiendo opciones que por defecto no cambien nada.
- Solo colores de `../materiales/paletas/gama.py`. Si falta uno, mídelo en el dibujo y añádelo sin cambiar los demás, con copia previa de `Paleta_pintada.blend`.
- No toques `valle/`, `templo/`, `referencia/`, `v1/`, `v2/` ni `v3/`. No cierres procesos que no hayas abierto tú: puede haber otros renders en la GPU.
- Quedan fuera: escenas, poses nuevas, vídeos, el agente de cómic y los servicios de pago. No hagas commits ni publiques nada.
- No pidas permiso entre etapas. Termina cada una con su comprobación y entrega al final.

## Lo que ya está comprobado

Se probó sobre la v6 con láminas de cuadrícula:

- `laminas.proyectar_todo` funciona con `tunica`, `manto`, `cuerda`, `piel`, `correas` y `suela`, en las vistas `frente`, `izquierda`, `espalda` y `derecha`. Basta con que exista `<pieza>_<vista>.png`.
- `izquierda` y `derecha` son las de la imagen de frente. `izquierda` es el lado derecho del personaje.
- Las láminas miden 3456 × 4608 (4×). Las UV van de 0 a 1, así que una pieza pequeña admite una lámina de 2× con las mismas proporciones y ahorra memoria.
- `laminas.camara_vista(sc, vista, esc)` pone la cámara exacta de cada lámina.

## Trampas conocidas

1. **`tinta` está a 0 en la v6 y vale para todas las piezas.** Si lo dejas así, ninguna línea nueva se verá. En la v7 tiene que estar a 1, y el canal R de `tunica_frente` y `manto_frente`, limpio o vacío (ver «Primero»).
2. **Las líneas buenas de la ropa son cintas** («Tinta de la túnica» y «Tinta del manto»). Cuando existen las cuatro vistas de una prenda, `retirar_cintas_sustituidas` las oculta enteras. Déjalas visibles donde manda el frente y ocúltalas solo donde tus láminas nuevas pongan tinta. Que no haya líneas dobles.
3. **«Tinta del cuello» contiene las líneas de las manos.** En cuanto existe `piel_frente.png`, se oculta la parte que cubre esa vista: vuelve a dibujar en tu lámina las que falten.
4. **Dos vistas pueden pintar tinta en el mismo sitio.** En el pelo se resolvió con `dominancia_tinta`; úsalo también en la ropa.
5. **Los scripts de calco buscan los objetos `Pelo` y `Cabeza`, que en la v5 y la v6 no existen.** Ahora son `Melena`, `Mechones`, `Pelo de debajo` y `Busto`. Por eso `laminas.py -- --probar-cuadricula` da 999 en F, A y B: solo cuenta la vista `frente` (mediana 0,02 px; una cruz, en (500, 500), se va a 1,7).
6. **No todo se puede calcar.** El puño que sujeta el manto coincide con el dibujo a pocos píxeles. La mano que cuelga está a unos 9 px y el pie de la izquierda de la imagen, a unos 18. Como la malla no se toca, ahí pinta sobre una guía del modelo y toma del dibujo solo el estilo.

## Cómo medir

Coordenadas en píxeles de `jesus_cuerpo.jpg` (864 × 1152; 1 px = 1,66 mm). Escribe las pruebas en una carpeta temporal.

```
# dibujo | 3D | contornos del dibujo sobre el 3D
blender -b Jesus_anime_v7.blend --factory-startup -P medidas/comparar_cuerpo.py -- /tmp/puno.png --zona 405,410,150,110 --esc 4   # puño
blender -b Jesus_anime_v7.blend --factory-startup -P medidas/comparar_cuerpo.py -- /tmp/mano.png --zona 240,540,80,150 --esc 4    # mano que cuelga
blender -b Jesus_anime_v7.blend --factory-startup -P medidas/comparar_cuerpo.py -- /tmp/pies.png --zona 270,990,320,130 --esc 3   # pies

# comprobaciones de la v5, que tienen que seguir pasando: cabeza, cuerpo, poses1, poses2 y expresiones
blender -b --factory-startup -P capas/comprobar_union.py -- Jesus_anime_v7.blend cabeza
```

Escribe `medidas/medir_pintado.py` **antes de pintar** y pásalo a la v5 y a la v6: esos números son tu punto de partida. Compara el **render** con el dibujo, no la lámina con su propio calco. La etapa 4 se midió de esa segunda forma y dio 0,00 px con las líneas mal.

## Primero: arreglar lo pintado en la ropa

- **Tinta en escalera.** Sale de adelgazar la máscara píxel a píxel. Dibuja los pliegues como curvas suaves con pycairo, a 4× y con puntas afinadas. En la túnica solo hay 11 trazos; la v3 tiene entre 30 y 39. Si tus líneas no quedan claramente mejor que las cintas, deja el canal R vacío y conserva las cintas.
- **Manchas sueltas en la túnica** (por ejemplo, hacia (372, 918), (393, 448) y el bloque de (469, 900)). Cada sombra tiene que nacer de un pliegue y acabar en punta. Quita las que floten.
- **Brillos grisáceos en el manto.** Mide en el dibujo el tono de los lomos iluminados y compáralo con el `Claro` de «Manto teja». Los brillos deben ser cálidos, finos y seguir el pliegue.
- **Listo cuando:** la túnica y el manto se vean mejor que en la v5, puestos uno al lado del otro.

## Etapa 6. Manos, antebrazos y pies

La cara y el cuello ya están pintados: no los toques. Solo queda el objeto `Cuerpo` (láminas `piel_*`).

- **Puño:** calca los nudillos, las separaciones de los dedos, los tendones y la sombra de la muñeca.
- **Mano que cuelga y pies:** píntalos sobre la guía del modelo. Sombra en la palma y entre los dedos, tendones suaves, tobillo y separación de los dedos del pie.
- Las uñas son geometría (`Uñas.L` y `Uñas.R`): no las pintes encima.
- En «Saludo» se ve la palma derecha, que en la pose de las láminas queda de lado. Donde ninguna vista la vea bien, deja el canal A a 0.
- **Listo cuando:** las dos manos y los pies se lean como en el dibujo en «Con el manto» y en «Saludo», sin líneas dobles ni estiradas.

## Etapa 7. Espalda y lados

Láminas `tunica_*` y `manto_*` en `izquierda`, `espalda` y `derecha`. No hay dibujo de la ropa por detrás: la diseñas tú.

- Exporta una guía de cada vista:

```python
# blender -b Jesus_anime_v6.blend --factory-startup -P guia.py     (desde ~/blender/anime)
import os, sys; sys.path[:0] = [os.getcwd(), os.path.join(os.getcwd(), "medidas")]
import bpy, jesus as J, tema_anime as T
from pintado import laminas as L
sc = bpy.context.scene; J.poner(bpy.data.objects["Esqueleto de Jesús"], "Con el manto"); T.render(sc, 864, 1152, 16)
for v in ("izquierda", "espalda", "derecha"):
    L.camara_vista(sc, v, 2); sc.render.filepath = f"/tmp/guia_{v}.png"; bpy.ops.render.render(write_still=True)
```

- Empieza por los pliegues que cruzan de una vista a otra: tienen que continuar en tinta, sombra y tono.
- En la espalda del manto, pliegues largos que salen del hombro. Ahora son franjas regulares: varía el ancho y el largo. En la cadera, curvas.
- Punto difícil: la cadera derecha del personaje (vista `izquierda`), donde se juntan el frente calcado y el lado inventado.
- **Listo cuando:** 24 imágenes, una cada 15°, no tengan costuras, saltos de tono ni texturas estiradas. Mira las 24.

## Etapa 8. Cuerda y sandalias

Láminas `cuerda_*`, `correas_*` y `suela_*`.

- Sombra entre los cabos de la cuerda y hebras en las borlas. El trenzado ya es geometría: no dibujes otro encima.
- En las correas, borde y costura. En la suela, una línea en el canto.
- El pie izquierdo de la imagen no coincide con el dibujo: usa la guía del modelo.

## Etapa 9. Luz

Los controles `tinta`, `sombra_pintada` y `brillo_pintado` ya existen en el hueso `raiz`. Comprueba que los tres actúan sobre las piezas nuevas.

- Renderiza con cuatro soles, girando el objeto `Sol` (la dirección apunta hacia el sol): el actual (-.62, -.66, .52); el otro lado (.62, -.66, .52); de frente y alto (0, -.55, .83); y a contraluz (.3, .85, .45).
- Donde coincidan una sombra pintada y la del sol, no bajes más de un tono. Los pliegues tienen que leerse también en el lado oscuro.
- Deja el archivo final con el sol original.

## Etapa 10. Integración

- `capas/construir_pintado.sh`, con el esquema de `capas/construir_ropa_pintada.sh`: comprueba `aprobados.sha256`, une la v5 con `construido/laminas_v7/`, empaqueta las imágenes y genera `Jesus_anime_v7.blend`, `jesus_v7_hoja.jpg` y `jesus_v7_comparacion.jpg`. Ejecuta las cinco partes de `comprobar_union.py` y `medir_pintado.py`, admite `SAL=/otra/carpeta` y falla si algo falla.
- `jesus_v7_pintado.jpg`: dibujo | v5 | v6 | v7, de cuerpo entero. `jesus_v7_giro.jpg`: las 24 imágenes del giro.
- Actualiza `README.md`, el «Estado» de `PLAN_pintado.md` y la sección «Tema anime» de `../CLAUDE.md`. Di que la v7 está pendiente del visto bueno del usuario.

## Cuándo está terminado

| Qué | Objetivo |
|---|---|
| Cabeza, cuerpo, poses y expresiones | `comprobar_union.py`: «todo bien» en las cinco partes, sin rebajar sus límites |
| Geometría | Los mismos vértices que la v5 |
| Tinta del render frente a la del dibujo (túnica, manto y puño) | Mediana ≤ 2 px; 90 % ≤ 5 px |
| Luminancia por zona frente al dibujo (pecho, manga, falda, manto, puño) | ±8 |
| Giro de 24 imágenes | Sin costuras ni saltos |
| Cuatro soles | Volumen legible, sin sombras dobles |
| «Con el manto» y «Saludo» | Nada resbala ni se queda atrás |
| Tiempo de render por imagen | Mide la v5 y la v7 seguidas; si pasa de 1,5 veces, avisa |
| `sha256sum --check capas/aprobados.sha256` | Todo correcto |
| `sha256sum --check /tmp/antes_v7.sha256` | Solo cambian los scripts que hayas ampliado a propósito; di cuáles |
| La v6 | `SAL=/tmp/v6 ./capas/construir_ropa_pintada.sh` (crea antes la carpeta) sigue acabando bien |

Los números no bastan: amplía cada zona y mírala junto al dibujo y a la v5. Si una zona pintada queda peor que en la v5, no la entregues pintada: deja su canal A a 0 y dilo.

## Entrega

Un resumen corto en español: qué se pintó, una tabla con cada medida y su objetivo, lo que no se consiguió y cuánto falta, y las rutas de `jesus_v7_pintado.jpg`, `jesus_v7_giro.jpg` y `Jesus_anime_v7.blend`.
