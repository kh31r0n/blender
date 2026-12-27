# La casa del olivo

Abre [Valle_del_olivo_casa.blend](legacy/Valle_del_olivo_casa.blend) en Blender 5.2. Usa el selector de escenas y F12 en EEVEE. Las cinco cámaras de la casa comparten el terreno y los elementos anteriores con la versión diurna. La luz y el cielo de la tarde se usan en las escenas 17 a 21.

| Escena | Vista |
|---|---|
| 17 | [Patio desde la entrada](planos/casa_HD_17.png) |
| 18 | [Casa y bancales](planos/casa_HD_18.png) |
| 19 | [Porche](planos/casa_HD_19.png) |
| 20 | [Fachada desde las viñas](planos/casa_HD_20.png) |
| 21 | [Planta ortográfica](planos/casa_HD_21.png) |

La colección **15 Casa del olivo y viñas** reúne la finca. El cursor de las escenas nuevas está en el patio en (113, 86, 7.18) m. El umbral del porche queda medio metro por encima del suelo del patio. Los dos bancales están a 0,83 y 1,77 m por debajo. La casa está preparada para planos exteriores.

Para reconstruir desde la versión de la playa ejecuta `bash casa.sh`. Esto sobrescribe la copia de la casa y las vistas previas. Guarda los cambios manuales en otra copia antes de regenerarla. Para comparar los objetos y cámaras de partida y renderizar en Full HD usa `blender -b --factory-startup Valle_del_olivo_playa.blend --python-exit-code 1 -P verificar_casa.py`.
