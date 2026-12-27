# Jesús v3 · Ajustes y verificación

[Comparación con los dibujos](../jesus_v3_comparacion.jpg) · [Hoja de modelo](../jesus_v3_hoja.jpg) · [Personaje de Blender](../Jesus_anime_v3.blend) · [Controles y poses](../README.md#usar-a-jesús)

La v3 se verificó el 26 de diciembre de 2026 con Blender 5.2.2 LTS y EEVEE. Cumple las tolerancias del [plan de correcciones](../PROMPT_correcciones_v3.md). En la vista A queda una franja de mejilla detrás de la nariz. De perfil, la punta conserva el relieve.

## Reconstruir una copia

Ejecuta los comandos desde `~/blender/anime`. El argumento **`v3`** selecciona los scripts de esta carpeta. Sin argumentos, el constructor ejecuta la v4 en desarrollo.

```bash
cd ~/blender/anime
salida=$(mktemp -d)
SAL="$salida" ./construir.sh v3
cat "$salida/construido/hoja_v3/comprobacion.log"
printf 'Archivos en %s\n' "$salida"
```

Para regenerar los archivos de `anime/` en su ubicación habitual, ejecuta `./construir.sh v3` sin definir `SAL`. Esto reemplaza las salidas de la v3. El [constructor principal](../construir.sh) prepara una carpeta temporal con los scripts de `v3/`, los dibujos de `referencia/`, la malla de `descargas/` y los materiales de `../materiales/`. Ejecuta Blender en segundo plano y usa Python 3 con Pillow para montar las láminas.

El modelo y los dos JPG se copian al destino cuando terminan las pruebas. En `construido/` quedan `cuerpo_v3.blend`, `ropa_v3.npz` y los PNG de `hoja_v3/`. Si algo falla, revisa la salida de la terminal y el registro antes de abrir un JPG de una ejecución anterior.

## Resultados frente a la v2

F es la vista frontal. A y B son los tres cuartos del centro y de la derecha en el [dibujo de la cara](../referencia/jesus_cara_tres_vistas.jpg). Los píxeles corresponden al dibujo original. En la cara, 1 px equivale a 0,6 mm. En el plano del [cuerpo](../referencia/jesus_cuerpo.jpg) equivale a 1,66 mm. Izquierda y derecha corresponden a la imagen.

| Medida | v2 | v3 | Criterio |
|---|---:|---:|---:|
| Punta de la nariz A, diferencia en x | +8,0 px | −0,4 px | ±2 px |
| Punta de la nariz B, diferencia en x | −5,1 px | +0,6 px | ±2 px |
| Mejilla lejana A / B, error máximo | 9,3 / 5,1 px | 1,5 / 2,3 px | ≤3 px |
| Coincidencia de silueta F / A / B | 93,7 / 95,6 / 95,2 % | 96,8 / 96,6 / 96,8 % | Igualar o superar cada vista |
| Pelo, percentil 97 de luminancia | 113,0 | 131,8 | 126–136 |
| Mano, error máximo en las dos poses | 15,7 px | 3,3 px | ≤4 px |
| Bordes del manto / manga, error máximo | 16,1 / 17,3 px | 2,6 / 3,3 px | ≤5 px en cada fila |
| Puntos de tinta hundidos en el manto | 168 de 861 | 0 de 1338 | <10 |
| Puntos de tinta hundidos en la túnica | 29 de 350 | 0 de 1759 | <10 |

La diferencia en x se calcula restando la posición del dibujo a la del modelo. En A la punta queda en 926,5 px frente a 926,9 px. En B queda en 1250,2 px frente a 1249,6 px. La silueta mide el área común de las dos máscaras dividida por su unión. Puede dar una coincidencia alta aunque un rasgo interior esté desplazado.

## Cómo comprobar un cambio

1. **Modelo y poses.** El [registro de la v3](../construido/hoja_v3/comprobacion.log) debe terminar con `RESULTADO todo bien` y no contener líneas `MAL`. [comprobar.py](comprobar.py) prueba la biblioteca de poses, los controles de manos y pies, la ropa, las expresiones, los materiales y las siluetas. El registro guarda un resumen.
2. **Medidas locales.** Ejecuta el primer comando del bloque siguiente y compara las líneas `DIF` con la tabla. Estas medidas se revisan por separado. El programa calcula la cara desde `cabeza.py`, los bordes y la tinta desde el archivo de ropa, y el color desde los PNG frontales.
3. **Revisión visual.** Los dos últimos comandos generan ampliaciones con el dibujo, el render y el contorno superpuesto en azul. En la hoja revisa también el perfil, la espalda, el brazo al saludar y las seis expresiones.

```bash
cd ~/blender/anime
blender -b --factory-startup -P medidas/medir_diferencias.py
blender -b --factory-startup -P medidas/comparar_cara.py -- /tmp/cara_v3.png F,A,B --blend Jesus_anime_v3.blend
blender -b --factory-startup Jesus_anime_v3.blend -P medidas/comparar_cuerpo.py -- /tmp/mano_v3.png --zona 390,410,200,130 --esc 4
```

Estos comandos examinan la versión de `anime/`. Para revisar una copia de prueba, usa `"$salida/Jesus_anime_v3.blend"` en ambas comparaciones. En el medidor, la opción `--ropa` cambia únicamente la ropa.

Para medir la cabeza, la ropa y el color de **la misma copia** creada en el primer bloque, conserva la variable `salida` y ejecuta lo siguiente antes de editar los scripts. El medidor omitirá la fila de color de la v2 si la carpeta de prueba solo tiene renders de la v3.

```bash
cd ~/blender/anime
prueba=$(mktemp -d)
cp -R v3 "$prueba/anime"
ln -s "$PWD/../materiales" "$prueba/materiales"
ln -s "${salida:?Falta la ruta de la copia}/construido" "$prueba/anime/construido"
blender -b --factory-startup --python-exit-code 1 -P "$prueba/anime/medidas/medir_diferencias.py"
```

## Ajustes que conviene conservar

| Zona | Decisión y motivo |
|---|---|
| Nariz y mejilla | En [cabeza.py](cabeza.py), el relieve del caballete usa un factor de 0,84. El pómulo gana volumen hacia delante alrededor de x = ±69, y = 51. Así se conserva el ancho frontal. Al modificarlo, revisa también las aletas y el bigote. |
| Orejas, pelo y barba | El mechón de la sien pasa detrás de la oreja, que lleva dos trazos. Los brillos siguen las coordenadas UV de cada mechón. La raya se interrumpe y el borde de la barba se forma con pelos cortos. |
| Piel y ojos | El atributo `reflejo` aclara la mejilla sin cambiar el sol de la ropa. La mediana de la muestra derecha pasó de RGB (175, 117, 89) a (224, 172, 134). El blanco del ojo y la sombra gris usan mezclas de la [gama existente](../../materiales/paletas/gama.py). |
| Agarre | Las dos poses de [poses.py](poses.py) comparten `_MANO` y `_AGARRE`. La caja objetivo va de (420, 431) a (517, 495). En ambas poses se verificaron cero cruces de los dedos con las prendas, incluido su grosor. |
| Hombro y tinta | En [ropa.py](ropa.py), `CAIDA` define el quiebro del hombro cerca de (566, 268). `asentar_tinta` ajusta cada trazo a los pliegues y al grosor de la tela. El muestreo más denso explica el aumento del total de puntos. |
| Saludo | El corte del puño elimina la tira que seguía al muslo. Los pesos de la axila se suavizan por encima del cíngulo para que la túnica no lo tape. La arista máxima mide 12,1 mm en «Con el manto» y 24,4 mm en «Saludo». El límite es 25 mm. |
| Sandalias | [jesus.py](jesus.py) reduce la suela de 14 a 9 mm y proyecta cinco uñas sobre cada pie suavizado en reposo. |

**Límite conocido.** En «Con el manto», el 0,8 % de los puntos muestreados del manto entra más de 1 mm en la túnica. En «Saludo» se midió un 0,0 %. La prueba toma uno de cada cuatro vértices y exige menos del 2 %. La ropa se diseñó para estas dos poses. Desplazar mucho la mano que sostiene el manto puede estirar los pliegues.

## Verificar los originales

Los scripts de la v2 se conservan en [v2/](../v2/). El [registro SHA-256](originales.sha256) recoge 22 archivos previos a la corrección, incluidos los modelos y las láminas de las versiones 1 y 2, los dibujos de referencia y los scripts de la v1. Los 22 coincidieron tras la verificación.

```bash
cd ~/blender/anime
sha256sum --check v3/originales.sha256
```
