# Carpintería del Valle del olivo

Abre [Valle_del_olivo_carpinteria.blend](legacy/Valle_del_olivo_carpinteria.blend) con Blender 5.2 y EEVEE. El archivo se abre en la escena 22. El patio está centrado cerca de X 101, Y 47 y Z 7,36 metros. El cursor de las escenas nuevas está entre los dos bancos, sobre el piso. La colección **16 Carpintería y patio** agrupa las piezas del taller, la vivienda, el olivar y el camino. Los personajes se pueden incorporar después.

| Escena | Vista |
|---|---|
| 22 | [Banco de trabajo durante el día](planos/taller_HD_22.png) |
| 23 | [Conjunto visto desde arriba](planos/taller_HD_23.png) |
| 24 | [Patio al anochecer](planos/taller_HD_24.png) |
| 25 | [Taller de noche](planos/taller_HD_25.png) |
| 26 | [Herramientas y banco de ensamblaje](planos/taller_HD_26.png) |
| 27 | [Desde el camino](planos/taller_HD_27.png) |
| 28 | [Planta ortográfica](planos/taller_HD_28.png) |

Las escenas 24 y 25 tienen ajustes de color propios. Las siete cámaras comparten el mismo modelo. La vivienda está preparada para tomas exteriores.

Para reconstruir la copia y sus previsualizaciones ejecuta `bash taller.sh` desde este directorio. El proceso sobrescribe la copia de la carpintería. Conserva aparte cualquier cambio manual. Para comparar con la versión de la casa y generar los renders a 1920 × 1080 usa `blender -b --factory-startup Valle_del_olivo_casa.blend --python-exit-code 1 -P verificar_taller.py`.

## Versión anime con la higuera

`Valle_del_olivo_carpinteria_higuera.blend` es una copia con los materiales del patio rehechos con el motor de fondo pintado del Templo v2, el valle con color más vivo, cielo anime, noches azules y la higuera (con brisa) en el alcorque, en lugar del olivo. Añade la escena «29  Bajo la higuera». La genera `carpinteria_anime.py`; los renders están en `planos/taller_anime_*.png` y la comparación en [Carpinteria_antes_y_ahora.jpg](Carpinteria_antes_y_ahora.jpg).

```sh
blender -b --factory-startup Valle_del_olivo_carpinteria.blend --python-exit-code 1 -P carpinteria_anime.py
```

## Versión con los colores de referencia

`Valle_del_olivo_carpinteria_ref.blend` (la vigente) usa los tonos medidos de la captura del taller de José: madera parda dorada, sombras cafés, piedra ocre, higuera verde salvia y cielo crema. La genera `carpinteria_ref.py`; renders en `planos/taller_ref_*.png` y comparación en [Carpinteria_referencia.jpg](Carpinteria_referencia.jpg) (referencia, plano 22 y plano 27).

### Plano 30: el encuadre de la captura

`Valle_del_olivo_carpinteria_ref_v2.blend` (la vigente) añade cuerdas, tela, correas, muro de mampostería, olivo, vigas, tablas y virutas, y la escena «30  Como la referencia». El plano 30 tiene su propio decorado (`escenario_ref.py`, cada pieza colocada por su píxel en la captura): el cobertizo del patio tiene otras proporciones. Se genera con `carpinteria_taller.py -- --ver 30`; comparación en [Taller_referencia.jpg](Taller_referencia.jpg).
