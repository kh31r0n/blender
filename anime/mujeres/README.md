# María y mujeres del tema anime

María, la madre de Jesús, en 3D con acabado de anime a tinta (EEVEE), hecha con las siete hojas de `referencia/`. El cuerpo, el esqueleto y la ropa son una base común: otra mujer es una ficha JSON. Pedida el 2026-12-26; **pendiente del visto bueno del usuario**. Solo está la versión normal, con y sin manto; la embarazada se dejó fuera a petición suya.

[Comparación con las hojas](maria_comparacion.jpg) · [Hoja del personaje](maria_hoja.jpg) · [Poses y caminata](maria_poses.jpg) · [Otra mujer con la misma base](reutilizacion.jpg)

| Archivo | Qué es |
|---|---|
| `Maria.blend` | María. La colección «María», las poses y la caminata están marcadas como assets |
| `Ejemplo_vecina.blend` | Prueba de reutilización: otra cara y otros colores (`fichas/ejemplo_vecina.json`) |

## Usarla

- **Manto:** en el hueso `raiz`, propiedad `manto`: 1 con manto, 0 sin él. Cambia también el pelo (con manto se recoge en la capucha; sin él sale la melena).
- **Poses:** «Lámina», «De pie», «Manos al corazón», «Orar» y «Tender la mano», más la acción «Caminar».
- **Cara:** 16 propiedades en el hueso `cabeza` (*N > Item > Properties*): `parpadeo`, `ojos_alegres`, `ojos_abiertos`, `mirada_x`, `mirada_y`, `cejas_arriba`, `cejas_compasion`, `cejas_firmes`, `sonrisa`, `media_sonrisa`, `tristeza`, `entrecejo`, `boca_A`, `boca_E`, `boca_O`, `boca_U`.
- **Manos y pies:** `ik_brazo_L`, `ik_pierna_R`… a 1 en `raiz`, y se mueven los huesos `ctrl mano`, `ctrl codo`, `ctrl pie` y `ctrl rodilla`.
- **Desde un script:** `import movimientos_mujer as MM, mujer as MU`; `MM.poner(r, "Orar", parpadeo=1)`; `MU.con_manto(r, 0)`; `MM.caminar(r, inicio=1, pasos=4, avanza=True)` (zancada de 0,50 m, 0,54 s por paso).
- **Escena:** EEVEE, vista `Standard` y el sol de `tema_anime`. En Cycles no funciona (el material usa *Shader to RGB*).

## Otra mujer

1. Copia `fichas/maria.json` y cambia `nombre`, `cara`, `manto` y `colores`. En `sin` van las prendas que no lleva, por ejemplo `["Manto"]`.
2. Los colores salen de `colores_mujer.py` o de la gama (`../../materiales/paletas/gama.py`). Hay mantos grana, oliva y arena; lino tostado; fajas ocre y azul; pelo castaño rojizo y canoso; piel oliva.
3. Para otra cara, añade una entrada a `CARAS` en `rostro_mujer.py` con `variante(MARIA, …)`, como `VECINA`. Para otro peinado, copia `LARGO` en `cabello_mujer.py`.
4. `blender -b --factory-startup -P mujer.py -- --ficha fichas/otra.json --blend Otra.blend --reusar`

## Construir

`./construir.sh` pinta la ropa, monta las dos mujeres, las mide y saca las láminas (unos 2 min). Con `REUSAR=1` no vuelve a pintar la ropa, que solo hace falta si cambia su forma (1 min y medio). Con `SAL=/otra/carpeta` deja la salida aparte.

| Archivo | Qué hace |
|---|---|
| `hojas.py`, `calcado_mujer.py` | Medidas de las hojas, y su separación en tono, tinta y material |
| `cuerpo_mujer.py`, `craneo_mujer.py`, `rostro_mujer.py` | Cuerpo y esqueleto de 60 huesos, cabeza y cara |
| `prendas_mujer.py`, `pintura_mujer.py` | Túnica, mangas, faja y manto; las sombras y la tinta de las hojas, pintadas sobre la tela |
| `apartar.py` | «Por fuera»: Geometry Nodes que aparta la tela del brazo o de la pierna que la empuja y deja colgar el manto desde ahí |
| `cabello_mujer.py`, `calzado_mujer.py` | Pelo en piezas y sandalias |
| `mujer.py`, `movimientos_mujer.py` | Montaje desde la ficha; poses y caminata |
| `hoja_mujer.py`, `comprobar_mujer.py` | Láminas y medidas |

`comprobar_mujer.py` sale con error si la ropa se mueve en la postura de la lámina, un pie se separa del suelo, se hunde o patina, la pierna asoma por la túnica, la manga atraviesa el manto o un control de la cara no hace nada.

## Límites

- **El manto por detrás** es algo más ancho que en la hoja: las vistas de frente y de espalda no coinciden entre sí, y manda la de frente.
- **El pelo:** las puntas se curvan menos que en el dibujo y el pico oscuro de la espalda es más pequeño. No tiene física: sigue a la cabeza, el cuello y el pecho.
- **Sentarse o arrodillarse** necesita otra forma de la túnica y del manto. Los brazos por encima de los hombros no están probados con el manto.
- No se importa nada de `../pueblo/`; de `../personajes/` se usan la cara, las uñas y las expresiones.
