# Personajes de traje (tema anime)

El antagonista y las piezas con las que se montan otros hombres del mismo físico. Lo pidió el usuario el 2026-12-26 a partir de sus dibujos (`referencia/`: cuerpo, hoja de modelo y, para la corrección del mismo día, las hojas de cabeza con y sin pelo, de pelo y barba y de solo el traje), con el estilo de Jesús. Ese mismo día pidió «píntale los detalles»: los pliegues, las sombras y los brillos salen ahora de la hoja del traje. **Pendiente de su visto bueno**, y sin conectar al agente de cómic.

| Salida | Qué es |
|---|---|
| `Antagonista.blend` | El personaje: colección, cinco poses y el ciclo «Caminar», marcados como assets. Texturas dentro |
| `Antagonista_v2.blend` | Versión con detalles pintados adicionales sobre `Antagonista.blend` (costuras/pespuntes y pliegues del traje, hoyuelo y brillo de seda en la corbata, sombreado 3D y AO en manos/cara, corona trasera del pelo y costuras/canto de zapatos y pisacorbatas). **Pendiente de visto bueno** |
| `Antagonista_calvo.blend` | El mismo, sin pelo ni barba, como en la segunda fila de la hoja de cabeza |
| `antagonista_comparacion.jpg` | Las tres hojas de la corrección junto al modelo: cabeza con y sin pelo, pelo por detrás y traje |
| `antagonista_hoja.jpg`, `antagonista_poses.jpg` | Vistas, cara, gestos, poses y caminata |
| `antagonista_v2_hoja.jpg`, `antagonista_v2_poses.jpg`, `antagonista_v2_comparacion.jpg` | Láminas y comparación de `Antagonista_v2.blend` |
| `Ejemplo_marino.blend`, `reutilizacion.jpg` | Prueba de reutilización: las mismas piezas con otra cara, otro pelo y otros colores |
| `v1/` | La versión anterior a los detalles pintados (scripts, `.blend` y láminas), con `originales.sha256` |

## Usarlo

Añade la colección desde la biblioteca de assets o con `bpy.data.libraries.load`. Lleva su esqueleto; asigna una acción (`De pie`, `Mano en la solapa`, `Brazos cruzados`, `Señalar`, `Lámina` o `Caminar`) y, desde un script, también la ranura: `ad.action_slot = ad.action_suitable_slots[0]`. Pon la vista en `Standard` y un sol de fuerza 3-5.

Los gestos son propiedades del hueso `cabeza`, de 0 a 1 (las miradas, de -1 a 1): `parpadeo`, `ojos_alegres`, `ojos_abiertos`, `mirada_x`, `mirada_y`, `cejas_arriba`, `cejas_compasion`, `cejas_firmes`, `entrecejo`, `sonrisa`, `media_sonrisa`, `tristeza`, `boca_A`, `boca_E`, `boca_O` y `boca_U`.

```python
import movimientos as MV
MV.poner(r, "Brazos cruzados", media_sonrisa=1)       # pose y gesto
MV.caminar(r, inicio=1, pasos=6, avanza=True)         # 64 cm por paso, hacia -Y
```

## Hacer otro personaje

1. Copia `fichas/ejemplo_marino.json` y cambia `nombre`, `cara`, `peinado`, `barba`, `colores` y `sin` (piezas que no lleva, por el principio o una parte de su nombre: `"Pañuelo"`, `"Pisacorbatas"`…).
2. `blender -b --factory-startup -P personaje.py -- --ficha fichas/otro.json --blend Otro.blend` (10 s).
3. `blender -b --factory-startup -P comprobar_personaje.py -- Antagonista.blend Otro.blend`.

- **Caras:** `antagonista` y `sereno`. Una nueva es `variante(ANTAGONISTA, …)` en `rostro.py`, con lo que cambie (anchos, perfil, ojos, cejas, boca, trazos o sombras), más su entrada en `CARAS` de `personaje.py`. Todo va en píxeles de cara (0,6 mm) medidos desde el iris.
- **Peinados:** `atras`, `raso` (al rape) y `calvo`, en `cabello.py`; entrada en `PEINADOS`.
- **Colores:** solo nombres de la gama. Los de estos personajes están en `colores.py`; ya hay paño marino, gris y negro, y pelo ceniza y rubio.
- **Talla:** todos comparten cuerpo y esqueleto. Otra estatura o complexión pide volver a medir el traje.

## Construir

`./construir.sh` (50 s) genera los tres `.blend` y las cuatro láminas, y mide el resultado. Con `SAL=/tmp/prueba ./construir.sh` deja una copia aparte.

`./construir_v2.sh` (30 s) aplica `pintar_detalles_v2.py` sobre `Antagonista.blend` sin modificarlo, genera `Antagonista_v2.blend` con sus texturas en `construido/uv_v2/` empaquetadas, verifica con `comprobar_personaje.py` y renderiza `antagonista_v2_{hoja,poses,comparacion}.jpg`.

| Script | Qué hace |
|---|---|
| `lamina.py` | Relaciona cada píxel de la hoja de modelo con el mundo (1 px = 2,56 mm) |
| `base.py` | Cuerpo y esqueleto de Jesús, la postura de la hoja y la colocación de los dedos |
| `traje.py`, `calzado.py` | Las 115 piezas, medidas en la hoja |
| `tonos_lamina.py`, `acabado.py` | Sacan de la hoja del traje los pliegues y las sombras y los llevan a la tela; el color lo pone la ficha. Tras cambiar `tonos_lamina.py`, ejecuta `python3 -I tonos_lamina.py`: el constructor solo lo hace si faltan los tonos |
| `craneo.py`, `rostro.py`, `orejas.py`, `cabello.py` | Cabeza (la calva de Jesús deformada a la hoja), rasgos, barba, orejas y pelo |
| `movimientos.py` | Poses y caminata |
| `personaje.py`, `fichas/` | Montaje |
| `hoja_personaje.py`, `comprobar_personaje.py` | Láminas y medidas |

`comprobar_personaje.py` mide que la ropa vuelva a la postura de la hoja (0,04 mm), que los pies pisen el suelo, que el pie apoyado no patine (3 mm) y que las manos no atraviesen la ropa.

## Notas

- **La ropa se mide en la postura de la hoja y se lleva al reposo.** Usa «Preserve Volume» en el esqueleto, y `base.desposar` hace la cuenta inversa: si cambias uno, cambia el otro.
- **Axila:** la manga nace dentro de la chaqueta, a la altura de la axila real, y su boca se mueve con el pecho. Si naciera donde se ve en el dibujo, al levantar el brazo quedaría un hueco.
- **Orejas:** son piezas propias, calcadas de la hoja sin pelo. `craneo.sin_orejas` borra las de la malla de partida, que salían con muescas y manchas. Tamaño y sitio, en `oreja=dict(…)` de cada cara.
- **Líneas de la cara:** «Borde de la cara» solo se ve de frente y se borra a unos 7° de giro; «Mandíbula» baja con la boca, con las claves de `JAW`.
- **Pelo por detrás:** es una masa lisa con el dibujo encima (`detras` y `nuca` en `ATRAS`), en píxeles vistos desde atrás.
- **Solapa:** el primer plano de la hoja de cabeza dibuja una solapa de muesca; las figuras enteras y la hoja del traje, de pico. El modelo lleva la de pico.
- **Tonos de la tela:** la hoja del traje no está a la misma altura que la lámina de cuerpo con la que se midieron las piezas; `MUEVE` y `BAJA` (`tonos_lamina.py`) la corrigen por franjas. Los niveles están calibrados con la luminosidad del paño y de la seda de `colores.py`.
- **Pintado a mano:** una pieza con `pintado` lleva su propia imagen de tono en vez de la del dibujo (el cuello de la camisa).
- **Uñas:** son láminas propias, con la luz de la piel, y siguen a la última falange.
- **Nombres:** `traje.construir` da error si dos piezas se llaman igual, porque Blender las renombraría y las medidas compararían la que no es.
- **Contorno:** `sin_linea` lo quita donde dos telas se tocan (entrepierna y hombro), porque asomaría por la otra.
- **Cuerpo oculto:** sigue bajo el traje, tapado con una máscara, por si otro personaje enseña más piel. Al medir las manos hay que usar el grupo «a la vista».
- **Límites:** poses de pie. Sentado, con los brazos por encima de la cabeza o con la chaqueta abrochada, la ropa necesita otra forma. No hay simulación de tela.
