# Tema anime (EEVEE)

Personajes y escenas 3D con acabado de película de anime pintada: sombras planas de corte limpio, línea de color y los 110 colores de la Paleta pintada (`../materiales/paletas/gama.py`). Lo pidió el usuario el 2026-12-26, empezando por Jesús.

| Salida | Qué es |
|---|---|
| `Jesus_anime.blend` | Jesús con esqueleto, expresiones y poses. La colección «Jesús» y las poses están marcadas como assets |
| `Jesus_lago.blend`, `jesus_lago.png` | Escena de la referencia: rodilla en tierra a la orilla del lago, al atardecer |
| `jesus_hoja.jpg` | Hoja de modelo: cuatro vistas, seis expresiones y colores |
| `jesus_comparacion.jpg` | Referencia y resultado, lado a lado |

## Usar a Jesús

1. Abre `Jesus_anime.blend`, o añade la carpeta `~/blender/anime` como biblioteca de assets y arrastra la colección «Jesús».
2. **Pose:** selecciona el esqueleto y entra en *Pose Mode*. Las poses «De pie», «Agachado» y «Saludo» están en el Asset Browser.
3. **Expresión:** selecciona el hueso `cabeza`; los controles salen en la barra lateral (*N > Item > Properties*).
4. **Manos y pies:** en el hueso `raiz`, pon `ik_brazo_L`, `ik_pierna_R`… a 1 y mueve los huesos `ctrl mano`, `ctrl codo`, `ctrl pie` y `ctrl rodilla`.
5. **Ropa:** `ropa_agachado` (hueso `raiz`) pasa de la caída de pie (0) a la de rodilla en tierra (1).

| Expresión | Propiedades del hueso `cabeza` |
|---|---|
| Ojos | `parpadeo`, `ojos_alegres`, `ojos_abiertos`, `mirada_x`, `mirada_y` |
| Cejas | `cejas_arriba`, `cejas_compasion`, `cejas_firmes` |
| Boca | `sonrisa`, `tristeza`, `boca_A`, `boca_E`, `boca_O`, `boca_U` |

Desde un script: `import jesus as J; J.poner(r, "Agachado", sonrisa=.5, mirada_x=-.4)`.

**Ajustes de la escena:** motor EEVEE, vista en `Standard`, un sol de fuerza 3,75 y el mundo sin luz (lo pone `tema_anime.render`). En Cycles no funciona, porque el corte de luz usa *Shader to RGB*.

## Hacer otro personaje u objeto con el tema

- `T.figura("Lana", "Tronco rojizo")` crea un material con un color de la gama. Los controles están en el grupo «Anime: figura»: `Umbral`, `Suavidad`, `Pincel` (borde irregular), `Contacto` (sombra honda), `Rebote` (luz del cielo), `Brillo alto` y `Contraluz`.
- `T.linea(objeto, "Caoba", .0016)` añade la línea de contorno (casco invertido). El grosor va en metros.
- `T.plano("Trazo", "Caoba", "Sombra")` es un color liso, para rasgos y trazos.
- `cabeza.construir(r, piel, pelo)` cambia piel y pelo. Los perfiles de la cara están en las tablas `ANCHO`, `FRENTE`, `NARIZ`, `BARBA` y `LINEA_PELO`.

## Construir

```
cd ~/blender/anime && ./construir.sh          # personaje, escena, hoja y comparación
./construir.sh tela                           # además, repite la simulación de la ropa (unos 3 minutos)
```

| Archivo | Qué hace |
|---|---|
| `tema_anime.py` | Materiales, línea, sol y ajustes de render |
| `cuerpo.py` | Cuerpo sin cabeza, 60 huesos con dedos, pesos e IK |
| `cabeza.py` | Cráneo por perfiles, rasgos con claves de forma, barba y pelo por mechones |
| `ropa.py` | Patrones de túnica y manto, y su caída con la simulación de tela |
| `poses.py` | Las poses, en números |
| `jesus.py` | Junta todo, hace las sandalias y guarda el `.blend` |
| `escena_lago.py` | Cielo, cerros, lago, losas y cámara de la referencia |
| `hoja.py` | Hoja de modelo |
| `comprobar.py` | Comprueba poses, IK, ropa, piel que falta o que atraviesa la tela, expresiones y colores. Lo ejecuta `construir.sh` |

**Pose nueva con ropa propia:** añádela a `poses.py`, simúlala con `ropa.py -- --pose Nombre --salida construido/tela_Nombre.npz` y súmala como otra clave en `jesus.claves` (sirve para la túnica, el manto y el pelo). Las poses de pie no lo necesitan: la ropa sigue a los huesos.

## Notas técnicas

- **Cuerpo:** *Human Base Meshes* v1.4.1 de Blender Studio (CC0), en `descargas/human_base_meshes/`. Se le corta la cabeza bajo la mandíbula. Lo que tapa la ropa va oculto con un modificador Mask (grupo «a la vista»). `jesus.ajustar_piel` lo corrige para las dos caídas de la ropa: enseña la piel que haría falta y oculta la que atravesaría la tela. En una pose nueva muy distinta puede asomar piel: mírala desde varios ángulos.
- **Ropa:** cada pose se simula aparte y se guarda como clave de forma en la posición de reposo (se deshace el efecto de los huesos vértice a vértice), así que la misma malla sirve para todas las poses.
- **Pelo:** va pegado al hueso `cabeza` y descansa sobre el manto con una clave de forma por caída de la ropa (`jesus.pelo_apoyado`). No tiene huesos propios: con un giro grande de la cabeza, las puntas pueden meterse en el manto.
- **Barba y línea del pelo:** son campos numéricos en la malla de la cabeza; el sombreador corta donde valen 0. Por eso el borde es nítido y sale roto en hebras.
- **Iris:** se dibuja en el sombreador con las coordenadas del objeto y los párpados lo recortan. Si la cabeza se deforma con huesos en lugar de ir pegada al hueso `cabeza`, deja de cuadrar.
- **Agua:** se mueve animando el nodo `Fase` del material «Lago de tarde» (0,15 por segundo).
